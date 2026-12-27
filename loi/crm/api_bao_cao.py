"""Báo cáo. Khách và đơn tính theo người phụ trách, việc theo người được giao, cuộc gọi theo người gọi. Đơn cũ nhập từ tệp không tính doanh thu, xem doanh_so.py.

Chỉ đơn loai='Bán' là một lần mua: số đơn, chốt, đơn đầu, mua lại, số đơn hoàn hủy đều chỉ đếm loại này.
Đơn đổi hàng (loai='Đổi') chỉ góp tiền thu thêm vào doanh thu."""
import calendar
import datetime as dt

from . import don_pos, don_so, du_an, hang, quyen
from .core import Loi, bay_gio, cong_ngay, doc_int, doc_ngay, hom_nay, nho, route, rows
from .doanh_so import CON_HIEU_LUC, HONG, KHACH, MUA, MUA_LAI, POS_GOC, TINH, han_truoc, sql_giao, sql_thu

TOI_DA_NGAY = 366
TOP_SP = 8  # danh mục tới số này thì hiện đủ, nhiều hơn thì hiện mấy mã bán chạy và gộp phần còn lại


def _co_nhu_cau():
    """Khách đã nói nhu cầu: có ô chia nhóm khách của dự án (không khai thì ô hồ sơ bất kỳ), hoặc có mong muốn."""
    nk = du_an.D['nhom_khach']
    o = [nk['khoa']] if nk else [t['khoa'] for t in du_an.TRUONG if t['kieu'] in ('chu', 'dai', 'chon', 'nhieu') and not t.get('an')]
    return '(' + ' OR '.join([*(f"COALESCE(c.{k},'') NOT IN('','[]')" for k in o), "TRIM(COALESCE(c.wish,''))<>''"]) + ')'


def _ky(q):
    den = doc_ngay(q.get('den'), 'Đến ngày', False) or hom_nay()
    tu = doc_ngay(q.get('tu'), 'Từ ngày', False) or den[:8] + '01'
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    so = (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days + 1
    if so > TOI_DA_NGAY:
        raise Loi(f'Chỉ xem được tối đa {TOI_DA_NGAY} ngày mỗi lần')
    return tu, den, so


def _nguoi(x):
    """None = tất cả; 0 = chưa giao; còn lại là id nhân viên. Sale luôn chỉ là chính mình."""
    if not x.co('xem_het'):
        return x.user['id']
    if x.q.get('owner') in (None, ''):
        return None
    n = doc_int(x.q['owner'], 'Nhân viên')
    if n and not x.db.execute('SELECT 1 FROM users WHERE id=?', (n,)).fetchone():
        raise Loi('Không tìm thấy nhân viên')
    return n


def _chung(db, ai):
    """Phần không theo kỳ xem: khách mua lại từ trước tới nay, việc quá hạn, nhân viên."""
    # Không lọc người thì khỏi nối bảng khách: đơn nào cũng có khách
    noi, a = ('', []) if ai is None else (' JOIN customers c ON c.id=o.customer_id AND COALESCE(c.owner_id,0)=?', [ai])
    mua = db.execute(f"""SELECT COUNT(*) da_mua, COALESCE(SUM(n>=2),0) mua_lai FROM (
          SELECT COUNT(*) n FROM orders o{noi} WHERE o.status='Giao thành công' AND o.loai='Bán' GROUP BY o.customer_id)""", a).fetchone()
    s, a = _loc(ai, 'owner_id')
    qua_han = {r['ai']: r['n'] for r in db.execute(f"""SELECT COALESCE(owner_id,0) ai, COUNT(*) n FROM tasks
        WHERE status='cho' AND due<?{s} GROUP BY 1""", [hom_nay(), *a])}
    ten = {r['id']: r for r in db.execute('SELECT id,name,role,active FROM users')}
    return dict(mua=mua, qua_han=qua_han, ten=ten, ban={i for i, u in ten.items() if quyen.la_sale(db, u['role'])})


def _loc(ai, cot):
    return ('', []) if ai is None else (f' AND COALESCE({cot},0)=?', [ai])


def _giua(ds):
    """Trung vị số giờ từ lúc có khách tới lần gọi đầu."""
    ds = sorted(ds)
    return round(ds[len(ds) // 2], 1) if ds else None


def _gop(db, cte, tham, nhanh):
    """Đọc bảng một lần rồi cộng theo nhiều cách chia ngay trong kho dữ liệu: {cách chia: {giá trị: dòng}}. nhanh = [(cách chia, cột chia, các cột cộng, điều kiện)]."""
    cau = ' UNION ALL '.join(f"SELECT '{n}' k_, {cot} v_, {tinh} FROM d{f' WHERE {dk}' if dk else ''} GROUP BY 2" for n, cot, tinh, dk in nhanh)
    kq = {n: {} for n, *_ in nhanh}
    for r in db.execute(f'WITH d AS MATERIALIZED ({cte}) {cau}', tham):
        kq[r['k_']][r['v_']] = r
    return kq


NHAN_KHACH = """COALESCE(NULLIF(TRIM(c.source),''),'Chưa rõ') nguon, COALESCE(NULLIF(TRIM(c.campaign),''),'Chưa rõ') chien_dich"""


def _khach_ky(db, ai, ky):
    """Khách mới của kỳ, cộng theo người, ngày, nguồn, chiến dịch, lý do. gio = [(người, số giây chờ tới lần gọi đầu)], mau = có dữ liệu mẫu."""
    s, a = _loc(ai, 'c.owner_id')
    cot = 'COUNT(*) so, SUM(chot) chot, SUM(goi) lien_he, SUM(noi_chuyen) noi_chuyen, SUM(nhu_cau) nhu_cau, SUM(nhan) nhan, MAX(mau) mau'
    kq = _gop(db, f"""SELECT *, goi_dau IS NOT NULL goi FROM (SELECT COALESCE(c.owner_id,0) ai, substr(c.created,1,10) ngay, {NHAN_KHACH}, TRIM(COALESCE(c.lost_reason,'')) ly_do, COALESCE(c.mau,0) mau, c.created,
          {_co_nhu_cau()} nhu_cau,
          (SELECT created FROM activities WHERE customer_id=c.id AND type='lien_he' ORDER BY created LIMIT 1) goi_dau,
          EXISTS(SELECT 1 FROM activities WHERE customer_id=c.id AND type='lien_he' AND (result LIKE '%: Đã nói chuyện' OR result LIKE '%: Khách hẹn gọi lại')) noi_chuyen,
          EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {MUA}) chot,
          EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {TINH} AND o.loai='Bán' AND o.status='Giao thành công') nhan
        FROM customers c WHERE {KHACH} AND c.created>=? AND c.created<?{s})""", [*ky, *a],
              [('ngay', 'ngay', cot, ''), ('ai', 'ai', cot, ''), ('nguon', 'nguon', cot, ''), ('chien_dich', 'chien_dich', cot, ''), ('ly_do', 'ly_do', cot, "ly_do<>'' AND NOT chot")])
    kq['gio'] = db.execute(f"""SELECT ai, strftime('%s',goi)-strftime('%s',created) FROM (SELECT COALESCE(c.owner_id,0) ai, c.created,
          (SELECT created FROM activities WHERE customer_id=c.id AND type='lien_he' ORDER BY created LIMIT 1) goi
        FROM customers c WHERE {KHACH} AND c.created>=? AND c.created<?{s}) WHERE goi IS NOT NULL""", [*ky, *a]).fetchall()
    kq['mau'] = any(r['mau'] for r in kq['ngay'].values())
    return kq


def _don_ky(db, ai, ky, han):
    """Đơn của kỳ, cộng theo người, ngày, nguồn, chiến dịch; chỉ giữ nhóm có đơn còn hiệu lực. ban = số đơn bán kể cả hủy, hoàn; no = đã giao mà chưa thu."""
    s, a = _loc(ai, 'o.user_id')
    (giao, g), (thu, t) = sql_giao(han), sql_thu(han)
    cot = """SUM(con*ban) so_don, SUM(con*total) tien, SUM(con*thu*total) da_thu, SUM(con*giao*total) da_giao, SUM(con*lai*total) mua_lai, SUM(con*giao*(1-thu)*total) no,
          SUM(ban) ban, MAX(mau) mau, SUM(con) con"""
    kq = _gop(db, f"""SELECT COALESCE(o.user_id,0) ai, substr(o.created,1,10) ngay, o.total, o.loai='Bán' ban, o.{CON_HIEU_LUC} con, {giao} giao, {thu} thu, COALESCE({MUA_LAI},0) lai,
          {NHAN_KHACH}, COALESCE(c.mau,0) mau
        FROM orders o LEFT JOIN customers c ON c.id=o.customer_id WHERE {TINH} AND o.created>=? AND o.created<?{s}""", [*g, *t, *ky, *a],
              [(n, n, cot, '') for n in ('ngay', 'ai', 'nguon', 'chien_dich')])
    ban, mau = sum(r['ban'] for r in kq['ngay'].values()), any(r['mau'] for r in kq['ngay'].values())
    return {**{n: {k: r for k, r in v.items() if r['con']} for n, v in kq.items()}, 'ban': ban, 'mau': mau}


def _tinh(db, ai, tu, den, so_ngay, chung, du=True, toi='', han=''):
    """Số liệu của một kỳ. Lọc bằng khoảng ngày để dùng được chỉ mục. du=False: chỉ cần tổng và theo ngày, khỏi đếm cuộc gọi. toi='T09:30:00': ngày cuối chỉ tính tới giờ đó. han: đã giao, đã thu chỉ tính trước mốc này (kỳ trước, xem doanh_so.han_truoc)."""
    ky = [tu, den + toi if toi else cong_ngay(den, 1)]
    khach, don = _khach_ky(db, ai, ky), _don_ky(db, ai, ky, han)
    s, a = _loc(ai, 'o.user_id')
    hoan = {r['ngay']: r for r in db.execute(f"""SELECT substr(o.closed_at,1,10) ngay, SUM(o.loai='Bán') so, COALESCE(SUM(o.total),0) tien FROM orders o
        WHERE {HONG} AND o.closed_at>=? AND o.closed_at<?{s} GROUP BY 1""", [*ky, *a])}

    s, a = _loc(ai, 'user_id')
    goi = {r['ai']: r for r in db.execute(f"""SELECT COALESCE(user_id,0) ai, COUNT(*) lien_he,
          SUM(result LIKE 'Gọi điện:%') cuoc_goi, SUM(result LIKE 'Gọi điện:%' AND result NOT LIKE '%: Không nghe máy') nghe_may
        FROM activities WHERE type='lien_he' AND created>=? AND created<?{s} GROUP BY 1""", [*ky, *a])} if du else {}

    qua_han, ten = chung['qua_han'], chung['ten']
    sale, nguon, chien_dich = {}, {}, {}
    cac_ngay = [cong_ngay(tu, i) for i in range(so_ngay)]
    ngay = {n: dict(ngay=n, data_moi=0, doanh_thu=0) for n in cac_ngay}
    tia = {k: dict.fromkeys(cac_ngay, 0) for k in ('chot', 'so_don', 'da_thu', 'da_giao', 'mua_lai')}

    def d_sale(i):
        if i not in sale:
            g = goi.get(i)
            sale[i] = dict(id=i, name=ten[i]['name'] if i in ten else 'Chưa giao', data_moi=0, chot=0, so_don=0, doanh_thu=0,
                           viec_qua_han=qua_han.get(i, 0), cho_goi=[], **{k: (g[k] if g else 0) or 0 for k in ('lien_he', 'cuoc_goi', 'nghe_may')})
        return sale[i]

    def nhom(kho, n):
        if n not in kho:
            kho[n] = dict(name=n, data_moi=0, chot=0, doanh_thu=0)
        return kho[n]

    # Nhân viên bán hàng đang làm luôn có dòng; người khác chỉ hiện khi có số liệu
    for i, u in ten.items():
        if i == ai or (ai is None and i in chung['ban'] and u['active']):
            d_sale(i)
    for i in {*qua_han, *(k for k in goi if k)}:
        d_sale(i)
    for i, r in khach['ai'].items():
        d = d_sale(i)
        d['data_moi'], d['chot'] = r['so'], r['chot']
    for kho, ten_kho in ((nguon, 'nguon'), (chien_dich, 'chien_dich')):
        for n, r in khach[ten_kho].items():
            d = nhom(kho, n)
            d['data_moi'], d['chot'] = r['so'], r['chot']
        for n, r in don[ten_kho].items():
            nhom(kho, n)['doanh_thu'] = r['tien']
    for n, r in khach['ngay'].items():
        ngay[n]['data_moi'], tia['chot'][n] = r['so'], r['chot']
    ly_do = {n: r['so'] for n, r in khach['ly_do'].items()}
    for i, giay in khach['gio']:
        sale[i]['cho_goi'].append(giay / 3600)
    for i, r in don['ai'].items():
        d = d_sale(i)
        d['so_don'], d['doanh_thu'] = r['so_don'], r['tien']
    for n, r in don['ngay'].items():
        ngay[n]['doanh_thu'] = r['tien']
        for k in ('so_don', 'da_thu', 'da_giao', 'mua_lai'):
            tia[k][n] = r[k]

    def tong(bang, k):
        return sum(r[k] for r in bang['ngay'].values())
    dem = {k: tong(khach, k) for k in ('lien_he', 'noi_chuyen', 'nhu_cau', 'chot', 'nhan')}
    doanh_thu, cho_goi, so_don, so_khach = tong(don, 'tien'), [], tong(don, 'so_don'), tong(khach, 'so')
    for d in sale.values():
        g = d.pop('cho_goi')
        cho_goi += g
        d['gio_phan_hoi'] = _giua(g)
    return {
        'tong': dict(data_moi=so_khach, da_lien_he=dem['lien_he'], chot=dem['chot'], doanh_thu=doanh_thu,
                     da_giao=tong(don, 'da_giao'), da_nhan_tien=tong(don, 'da_thu'),
                     giao_chua_thu=tong(don, 'no'),
                     da_noi_chuyen=dem['noi_chuyen'], doanh_thu_mua_lai=tong(don, 'mua_lai'),
                     hoan_trong_ky=sum(r['so'] for r in hoan.values()), tien_hoan=sum(r['tien'] for r in hoan.values()),
                     so_don=so_don, tb_don=round(doanh_thu / so_don) if so_don else 0, hoan_huy=don['ban'] - so_don,
                     khach_da_mua=chung['mua']['da_mua'], khach_mua_lai=chung['mua']['mua_lai'], viec_qua_han=sum(qua_han.values()),
                     gio_phan_hoi=_giua(cho_goi)),
        'theo_sale': sorted(sale.values(), key=lambda d: (d['id'] == 0, -d['doanh_thu'], -d['chot'], -d['data_moi'], d['name'])),
        'co_mau': bool(khach['mau'] or don['mau']),
        'theo_chien_dich': sorted(chien_dich.values(), key=lambda d: (-d['data_moi'], -d['doanh_thu'], d['name'])),
        'theo_nguon': sorted(nguon.values(), key=lambda d: (-d['data_moi'], -d['doanh_thu'], d['name'])),
        'ly_do': [dict(name=k, so=v) for k, v in sorted(ly_do.items(), key=lambda t: (-t[1], t[0]))],
        'san_pham': _san_pham(db, ai, ky) if du else [], 'nv_pos': _nv_pos(db, ai, ky) if not (toi or han) else [],
        'theo_ngay': list(ngay.values()),
        'tia': {**{k: list(v.values()) for k, v in tia.items()}, 'hoan': [hoan[n]['so'] if n in hoan else 0 for n in cac_ngay]},
        'pheu': [dict(name=n, so=v) for n, v in (('Data mới', so_khach), ('Đã gọi, nhắn', dem['lien_he']), ('Đã nói chuyện', dem['noi_chuyen']),
                                                 ('Có nhu cầu', dem['nhu_cau']), ('Chốt đơn', dem['chot']),
                                                 ('Đã nhận hàng', dem['nhan']))],
    }


def _nv_pos(db, ai, ky):
    """Doanh thu theo người bán ghi ở nơi bán, chỉ gồm đơn chưa gắn được với tài khoản CRM nào nên không cộng trùng với theo_sale."""
    if ai is not None or not don_pos.co():
        return []
    return rows(db.execute(f"""SELECT TRIM(json_extract(n.du_lieu,'$.nv_ten')) ten, SUM(o.loai='Bán') so_don, SUM(o.total) doanh_thu
        FROM orders o JOIN don_pos p ON p.order_id=o.id JOIN nguon_cho n ON n.nguon='pancake' AND n.shop=p.shop AND n.ma_ngoai=p.ma
        WHERE {TINH} AND o.{CON_HIEU_LUC} AND o.user_id IS NULL AND o.created>=? AND o.created<? AND TRIM(COALESCE(json_extract(n.du_lieu,'$.nv_ten'),''))<>''
        GROUP BY 1 ORDER BY 3 DESC, 1 LIMIT 20""", ky))


def _san_pham(db, ai, ky):
    """[{ma, ten, so}] số món bán ra trong kỳ, đã trừ món khách đổi trả. Danh mục ít thì đủ mọi mã, nhiều thì mấy mã bán chạy và phần còn lại."""
    s, a = _loc(ai, 'o.user_id')
    so = {r[0]: r[1] for r in db.execute(f"""SELECT d.ma, SUM(d.so_luong-d.tra) FROM orders o JOIN don_dong d ON d.order_id=o.id
        WHERE {TINH} AND o.{CON_HIEU_LUC} AND o.created>=? AND o.created<?{s} GROUP BY 1""", [*ky, *a])}
    dm = hang.danh_muc(db, True)
    ten = {d['ma']: d['ten'] or d['ma'] for d in dm}
    if len(dm) <= TOP_SP:
        return [dict(ma=d['ma'], ten=ten[d['ma']], so=so.get(d['ma'], 0)) for d in dm if d['dang_ban'] or so.get(d['ma'])]
    xep = sorted((m for m in so if so[m]), key=lambda m: (-so[m], m))
    kq = [dict(ma=m, ten=ten.get(m, m), so=so[m]) for m in xep[:TOP_SP - 2]]
    return kq + ([dict(ma='', ten=f'{len(xep) - len(kq)} mã khác', so=sum(so[m] for m in xep[len(kq):]))] if len(xep) > len(kq) else [])


def _hai_ky(x, ai, so_sanh=True):
    """(số kỳ này, số kỳ trước). Phần không theo kỳ chỉ tính một lần. Kết quả được nhớ, nơi gọi không sửa thẳng vào đó."""
    tu, den, so_ngay = _ky(x.q)
    return nho(x.db, 'bc_hai_ky', (ai, tu, den, so_sanh, hom_nay()), lambda: _hai_ky_tinh(x.db, ai, tu, den, so_ngay, so_sanh), 12)


def _hai_ky_tinh(db, ai, tu, den, so_ngay, so_sanh):
    chung = nho(db, 'bc_chung', (ai, hom_nay()), lambda: _chung(db, ai), 12)
    nay = {**_tinh(db, ai, tu, den, so_ngay, chung), 'tu': tu, 'den': den}
    if not so_sanh:
        return nay, None
    a, b = _ky_truoc(tu, den, so_ngay)
    truoc = _tinh(db, ai, a, b, (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1, chung, False, han=han_truoc(tu, a))
    return nay, {'tu': a, 'den': b, 'tong': truoc['tong'], 'theo_ngay': truoc['theo_ngay']}


@route('GET', '/api/bao_cao', quyen='bc_tong_quan', nho_ca=True)
def bao_cao(x):
    """so_sanh=1: kèm `truoc` {tu, den, tong, theo_ngay} của kỳ trước."""
    nay, truoc = _hai_ky(x, _nguoi(x), bool(x.q.get('so_sanh')))
    return {**nay, 'truoc': truoc} if truoc else nay


# ---------- Dashboard ----------
def _ky_truoc(tu, den, so_ngay):
    """Kỳ để so sánh. Từ đầu tháng thì so cùng ngày của tháng (quý) trước, trọn tháng thì so trọn tháng; còn lại lùi đúng số ngày."""
    a, b = dt.date.fromisoformat(tu), dt.date.fromisoformat(den)
    if a.day != 1 or so_ngay == 1:  # một ngày, kể cả ngày 1, thì so với ngày liền trước
        return cong_ngay(tu, -so_ngay), cong_ngay(tu, -1)
    lui = (b.year - a.year) * 12 + b.month - a.month + 1
    lui = 3 if lui == 2 else lui  # tháng thứ hai của quý vẫn so với quý trước

    def truoc(d, cuoi_thang):
        n = d.year * 12 + d.month - 1 - lui
        y, m = n // 12, n % 12 + 1
        het = calendar.monthrange(y, m)[1]
        return dt.date(y, m, het if cuoi_thang else min(d.day, het)).isoformat()
    return truoc(a, False), truoc(b, b.day == calendar.monthrange(b.year, b.month)[1])


def _mot_ngay(db, ai, ngay, truoc):
    """Xem một ngày: gio = doanh thu từng giờ của ngày đó và ngày trước; nen = số 7 ngày gần nhất, để đầu ngày chưa có số vẫn có cái xem.
    Đang là hôm nay thì thêm cung_gio = số hôm qua tính tới đúng giờ này, để buổi sáng không bị so với cả ngày hôm qua."""
    chung, dau = nho(db, 'bc_chung', (ai, hom_nay()), lambda: _chung(db, ai), 12), cong_ngay(ngay, -6)
    s, a = _loc(ai, 'o.user_id')
    gio = {n: [0] * 24 for n in (ngay, truoc)}
    for r in db.execute(f"""SELECT substr(o.created,1,10) ngay, CAST(substr(o.created,12,2) AS INTEGER) gio, SUM(o.total) tien FROM orders o
            WHERE {TINH} AND o.{CON_HIEU_LUC} AND o.created>=? AND o.created<?{s} GROUP BY 1,2""", (truoc, cong_ngay(ngay, 1), *a)):
        gio[r['ngay']][r['gio']] = r['tien']
    nen, kq = nho(db, 'bc_nen', (ai, ngay, hom_nay()), lambda: _tinh(db, ai, dau, ngay, 7, chung, False), 12), {}
    if ngay == hom_nay():
        luc = bay_gio()[10:]
        kq = dict(cung_gio=_tinh(db, ai, truoc, truoc, 1, chung, False, luc, truoc + luc)['tong'], luc=luc[1:6])
    return dict(gio=dict(nay=gio[ngay], truoc=gio[truoc]), nen=dict(tu=dau, den=ngay, **{k: nen[k] for k in ('tong', 'theo_ngay', 'tia', 'theo_sale', 'nv_pos', 'theo_nguon', 'pheu')}), **kq)


CUA_KHACH = {'data_moi', 'da_lien_he', 'da_noi_chuyen', 'gio_phan_hoi'}


def _phan(x):
    """Phần số liệu được xem trên Dashboard, theo các màn người đó được mở. Xem cả đội thì đủ."""
    if x.co('xem_het'):
        return ['khach', 'don', 'viec']
    return [k for k, q in (('khach', ('khach', 'bc_khach_hang', 'bc_tong_quan')), ('don', ('don', 'bc_doanh_so', 'bc_tong_quan')), ('viec', ('viec', 'tro-ly', 'lich'))) if x.co(*q)]


def _che(ky, phan):
    """Xóa về 0 số liệu ngoài phần được xem, ngay tại máy chủ. Chốt cần cả khách lẫn đơn."""
    if ky is None or {'khach', 'don'} <= set(phan):
        return ky
    giu = CUA_KHACH if 'khach' in phan else set() if 'don' not in phan else {
        'doanh_thu', 'da_giao', 'da_nhan_tien', 'giao_chua_thu', 'doanh_thu_mua_lai', 'hoan_trong_ky', 'tien_hoan', 'so_don', 'tb_don', 'hoan_huy'}
    kq = {k: ky[k] for k in ('tu', 'den') if k in ky}
    kq['tong'] = {k: v if k in giu else 0 for k, v in ky['tong'].items()}
    kq['theo_ngay'] = [{k: v if k == 'ngay' or k in giu else 0 for k, v in n.items()} for n in ky['theo_ngay']]
    if 'tia' in ky:
        kq['tia'] = {k: v if 'don' in phan and k != 'chot' else [0] * len(v) for k, v in ky['tia'].items()}
        kq['pheu'] = [dict(p, so=p['so'] if 'khach' in phan and i < 4 else 0) for i, p in enumerate(ky['pheu'])]
        kq['theo_sale'] = kq['theo_nguon'] = []
    return kq


@route('GET', '/api/dashboard', quyen='dashboard')
def dashboard(x):
    """Số kỳ này và kỳ trước, cùng cách tính với Báo cáo nên hai màn luôn khớp; thêm các việc đang tồn. Xem một ngày thì kèm `mot` (xem _mot_ngay).
    Có xem_het: cả đội. Không có: chỉ khách, đơn, việc mình phụ trách, và chỉ phần được mở (phan)."""
    ai, phan = None if x.co('xem_het') else x.user['id'], _phan(x)
    if not phan:
        return {'phan': [], 'rieng': True}
    nay, truoc = _hai_ky(x, ai)
    mot = _mot_ngay(x.db, ai, nay['den'], truoc['den']) if nay['tu'] == nay['den'] else None
    don = don_so.cong(x.db, *((['1'], []) if ai is None else (['c.owner_id=?'], [ai])))  # như danh sách ở màn Đơn hàng
    thu, that = [g for g in don if g[0]['thu']], [g for g in don if not g[0]['nhap']]
    d = dict(chua_thu=sum(g[2] for g in thu), tien_chua_thu=sum(g[3] for g in thu), don_tre=sum(g[4] for g in that), don_so_hoan=sum(g[2] for g in that if g[0]['so_hoan']))
    qua_han = nay['tong']['viec_qua_han']
    if ai is None:
        can = {**d, **dict(x.db.execute("""SELECT (SELECT COUNT(*) FROM incidents WHERE status='Đang xử lý') su_co, (SELECT COUNT(*) FROM xin_giam WHERE status='cho') xin_giam,
              (SELECT COUNT(*) FROM customers WHERE owner_id IS NULL AND trong_kho=0) chua_giao""").fetchone()),
              'khoa': rows(x.db.execute('SELECT u.id, u.name, COUNT(*) so FROM users u JOIN customers c ON c.owner_id=u.id WHERE u.active=0 GROUP BY u.id ORDER BY so DESC'))}
        return {'phan': phan, 'rieng': False, 'pos_goc': POS_GOC, 'nay': nay, 'truoc': truoc, 'mot': mot, 'can': {'qua_han': qua_han, **can}}
    viec, don = 'viec' in phan, 'don' in phan
    can = {k: v if don else 0 for k, v in d.items()}
    can |= {'qua_han': qua_han if viec else 0, 'chua_giao': 0, 'khoa': [],
            'su_co': x.db.execute("SELECT COUNT(*) FROM incidents i JOIN customers c ON c.id=i.customer_id WHERE i.status='Đang xử lý' AND c.owner_id=?", (ai,)).fetchone()[0] if viec else 0,
            'xin_giam': x.db.execute("SELECT COUNT(*) FROM xin_giam WHERE status='cho' AND user_id=?", (ai,)).fetchone()[0] if don else 0}
    if mot:
        mot['nen'] = {**_che(mot['nen'], phan)}
        if 'cung_gio' in mot:
            mot['cung_gio'] = _che({'tong': mot['cung_gio'], 'theo_ngay': []}, phan)['tong']
        if not don:
            mot['gio'] = dict(nay=[0] * 24, truoc=[0] * 24)
    nay, truoc = _che(nay, phan), _che(truoc, phan)
    if not viec:
        def bo_viec(ky):  # chép ra rồi mới xóa: số gốc còn dùng cho người khác
            return {**ky, 'tong': {**ky['tong'], 'viec_qua_han': 0}, 'theo_sale': [{**s, 'viec_qua_han': 0} for s in ky.get('theo_sale', [])]}
        nay = bo_viec(nay)
        if mot:
            mot['nen'] = {**mot['nen'], 'theo_sale': bo_viec(mot['nen'])['theo_sale']}
    return {'phan': phan, 'rieng': True, 'pos_goc': POS_GOC, 'nay': nay, 'truoc': truoc, 'mot': mot, 'can': can}
