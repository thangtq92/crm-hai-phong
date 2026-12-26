"""Báo cáo. Khách và đơn tính theo người phụ trách, việc theo người được giao, cuộc gọi theo người gọi. Đơn cũ nhập từ tệp không tính doanh thu, xem doanh_so.py.

Chỉ đơn loai='Bán' là một lần mua: số đơn, chốt, đơn đầu, mua lại, số đơn hoàn hủy đều chỉ đếm loại này.
Đơn đổi hàng (loai='Đổi') chỉ góp tiền thu thêm vào doanh thu."""
import calendar
import datetime as dt

from . import don_pos, du_an, hang, quyen
from .api_don import CHUA_THU
from .core import Loi, bay_gio, cong_ngay, doc_int, doc_ngay, hom_nay, route, rows
from .doanh_so import CON_HIEU_LUC, HONG, KHACH, LUC_XONG, MUA, MUA_LAI, POS_GOC, TINH, da_giao, da_thu, han_truoc, nhap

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


def _tinh(db, ai, tu, den, so_ngay, chung, du=True, toi='', han=''):
    """Số liệu của một kỳ. Lọc bằng khoảng ngày để dùng được chỉ mục. du=False: chỉ cần tổng và theo ngày, khỏi đếm cuộc gọi. toi='T09:30:00': ngày cuối chỉ tính tới giờ đó. han: đã giao, đã thu chỉ tính trước mốc này (kỳ trước, xem doanh_so.han_truoc)."""
    ky = [tu, den + toi if toi else cong_ngay(den, 1)]
    s, a = _loc(ai, 'c.owner_id')
    khach = rows(db.execute(f"""SELECT COALESCE(c.owner_id,0) ai, substr(c.created,1,10) ngay, COALESCE(NULLIF(TRIM(c.source),''),'Chưa rõ') nguon,
          COALESCE(NULLIF(TRIM(c.campaign),''),'Chưa rõ') chien_dich, TRIM(COALESCE(c.lost_reason,'')) ly_do, c.mau, c.created,
          {_co_nhu_cau()} nhu_cau,
          (SELECT created FROM activities WHERE customer_id=c.id AND type='lien_he' ORDER BY created LIMIT 1) goi_dau,
          EXISTS(SELECT 1 FROM activities WHERE customer_id=c.id AND type='lien_he' AND (result LIKE '%: Đã nói chuyện' OR result LIKE '%: Khách hẹn gọi lại')) noi_chuyen,
          EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {MUA}) chot,
          EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {TINH} AND o.loai='Bán' AND o.status='Giao thành công') nhan
        FROM customers c WHERE {KHACH} AND c.created>=? AND c.created<?{s}""", [*ky, *a]))

    s, a = _loc(ai, 'o.user_id')
    don = rows(db.execute(f"""SELECT COALESCE(o.user_id,0) ai, substr(o.created,1,10) ngay, o.total, o.status, o.loai='Bán' ban,
          o.{CON_HIEU_LUC} con, o.paid_at, {LUC_XONG} xong, COALESCE(NULLIF(TRIM(c.source),''),'Chưa rõ') nguon,
          COALESCE(NULLIF(TRIM(c.campaign),''),'Chưa rõ') chien_dich, c.mau, {MUA_LAI} mua_lai
        FROM orders o LEFT JOIN customers c ON c.id=o.customer_id
        WHERE {TINH} AND o.created>=? AND o.created<?{s}""", [*ky, *a]))
    for d in don:
        d['da_giao'], d['da_thu'] = da_giao(d, han), da_thu(d, han)
    hoan = {r['ngay']: r for r in db.execute(f"""SELECT substr(o.closed_at,1,10) ngay, SUM(o.loai='Bán') so, COALESCE(SUM(o.total),0) tien FROM orders o
        WHERE {HONG} AND o.closed_at>=? AND o.closed_at<?{s} GROUP BY 1""", [*ky, *a])}

    s, a = _loc(ai, 'user_id')
    goi = {r['ai']: r for r in db.execute(f"""SELECT COALESCE(user_id,0) ai, COUNT(*) lien_he,
          SUM(result LIKE 'Gọi điện:%') cuoc_goi, SUM(result LIKE 'Gọi điện:%' AND result NOT LIKE '%: Không nghe máy') nghe_may
        FROM activities WHERE type='lien_he' AND created>=? AND created<?{s} GROUP BY 1""", [*ky, *a])} if du else {}

    qua_han, ten = chung['qua_han'], chung['ten']
    sale, nguon, chien_dich, ly_do = {}, {}, {}, {}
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
    for k in khach:
        for d in (d_sale(k['ai']), nhom(nguon, k['nguon']), nhom(chien_dich, k['chien_dich'])):
            d['data_moi'] += 1
            d['chot'] += k['chot']
        ngay[k['ngay']]['data_moi'] += 1
        tia['chot'][k['ngay']] += k['chot']
        if k['goi_dau']:
            sale[k['ai']]['cho_goi'].append((dt.datetime.fromisoformat(k['goi_dau']) - dt.datetime.fromisoformat(k['created'])).total_seconds() / 3600)
        if k['ly_do'] and not k['chot']:
            ly_do[k['ly_do']] = ly_do.get(k['ly_do'], 0) + 1
    con = [d for d in don if d['con']]
    for d in con:
        d_sale(d['ai'])['so_don'] += d['ban']
        for o in (sale[d['ai']], nhom(nguon, d['nguon']), nhom(chien_dich, d['chien_dich']), ngay[d['ngay']]):
            o['doanh_thu'] += d['total']
        tia['so_don'][d['ngay']] += d['ban']
        tia['da_thu'][d['ngay']] += d['total'] if d['da_thu'] else 0
        tia['da_giao'][d['ngay']] += d['total'] if d['da_giao'] else 0
        tia['mua_lai'][d['ngay']] += d['total'] if d['mua_lai'] else 0

    def tien(dk):
        return sum(d['total'] for d in con if dk(d))
    dem = {k: sum(c[k] for c in khach) for k in ('noi_chuyen', 'nhu_cau', 'chot', 'nhan')}
    dem['lien_he'] = sum(c['goi_dau'] is not None for c in khach)
    doanh_thu, cho_goi, so_don = tien(lambda d: True), [], sum(d['ban'] for d in con)
    for d in sale.values():
        g = d.pop('cho_goi')
        cho_goi += g
        d['gio_phan_hoi'] = _giua(g)
    return {
        'tong': dict(data_moi=len(khach), da_lien_he=dem['lien_he'], chot=dem['chot'], doanh_thu=doanh_thu,
                     da_giao=tien(lambda d: d['da_giao']), da_nhan_tien=tien(lambda d: d['da_thu']),
                     giao_chua_thu=tien(lambda d: d['da_giao'] and not d['da_thu']),
                     da_noi_chuyen=dem['noi_chuyen'], doanh_thu_mua_lai=tien(lambda d: d['mua_lai']),
                     hoan_trong_ky=sum(r['so'] for r in hoan.values()), tien_hoan=sum(r['tien'] for r in hoan.values()),
                     so_don=so_don, tb_don=round(doanh_thu / so_don) if so_don else 0, hoan_huy=sum(d['ban'] for d in don) - so_don,
                     khach_da_mua=chung['mua']['da_mua'], khach_mua_lai=chung['mua']['mua_lai'], viec_qua_han=sum(qua_han.values()),
                     gio_phan_hoi=_giua(cho_goi)),
        'theo_sale': sorted(sale.values(), key=lambda d: (d['id'] == 0, -d['doanh_thu'], -d['chot'], -d['data_moi'], d['name'])),
        'co_mau': any(k['mau'] for k in khach + don),
        'theo_chien_dich': sorted(chien_dich.values(), key=lambda d: (-d['data_moi'], -d['doanh_thu'], d['name'])),
        'theo_nguon': sorted(nguon.values(), key=lambda d: (-d['data_moi'], -d['doanh_thu'], d['name'])),
        'ly_do': [dict(name=k, so=v) for k, v in sorted(ly_do.items(), key=lambda t: (-t[1], t[0]))],
        'san_pham': _san_pham(db, ai, ky) if du else [],
        'theo_ngay': list(ngay.values()),
        'tia': {**{k: list(v.values()) for k, v in tia.items()}, 'hoan': [hoan[n]['so'] if n in hoan else 0 for n in cac_ngay]},
        'pheu': [dict(name=n, so=v) for n, v in (('Data mới', len(khach)), ('Đã gọi, nhắn', dem['lien_he']), ('Đã nói chuyện', dem['noi_chuyen']),
                                                 ('Có nhu cầu', dem['nhu_cau']), ('Chốt đơn', dem['chot']),
                                                 ('Đã nhận hàng', dem['nhan']))],
    }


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
    """(số kỳ này, số kỳ trước). Phần không theo kỳ chỉ tính một lần."""
    tu, den, so_ngay = _ky(x.q)
    chung = _chung(x.db, ai)
    nay = {**_tinh(x.db, ai, tu, den, so_ngay, chung), 'tu': tu, 'den': den}
    if not so_sanh:
        return nay, None
    a, b = _ky_truoc(tu, den, so_ngay)
    truoc = _tinh(x.db, ai, a, b, (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1, chung, False, han=han_truoc(tu, a))
    return nay, {'tu': a, 'den': b, 'tong': truoc['tong'], 'theo_ngay': truoc['theo_ngay']}


@route('GET', '/api/bao_cao', quyen='bc_tong_quan')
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
    chung, dau = _chung(db, ai), cong_ngay(ngay, -6)
    s, a = _loc(ai, 'o.user_id')
    gio = {n: [0] * 24 for n in (ngay, truoc)}
    for r in db.execute(f"""SELECT substr(o.created,1,10) ngay, CAST(substr(o.created,12,2) AS INTEGER) gio, SUM(o.total) tien FROM orders o
            WHERE {TINH} AND o.{CON_HIEU_LUC} AND o.created>=? AND o.created<?{s} GROUP BY 1,2""", (truoc, cong_ngay(ngay, 1), *a)):
        gio[r['ngay']][r['gio']] = r['tien']
    nen, kq = _tinh(db, ai, dau, ngay, 7, chung, False), {}
    if ngay == hom_nay():
        luc = bay_gio()[10:]
        kq = dict(cung_gio=_tinh(db, ai, truoc, truoc, 1, chung, False, luc, truoc + luc)['tong'], luc=luc[1:6])
    return dict(gio=dict(nay=gio[ngay], truoc=gio[truoc]), nen=dict(tu=dau, den=ngay, **{k: nen[k] for k in ('tong', 'theo_ngay', 'tia', 'theo_sale', 'theo_nguon', 'pheu')}), **kq)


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
    noi, a = ('', []) if ai is None else (' JOIN customers c ON c.id=o.customer_id WHERE c.owner_id=?', [ai])  # như danh sách ở màn Đơn hàng
    d = dict(x.db.execute(f"""SELECT COALESCE(SUM(thu),0) chua_thu, COALESCE(SUM(thu*total),0) tien_chua_thu, COALESCE(SUM(tre),0) don_tre, COALESCE(SUM(so_hoan),0) don_so_hoan FROM (
          SELECT o.total, ({CHUA_THU}) thu, (o.status IN('Chờ giao','Đang giao') AND o.eta<? AND NOT {nhap()}) tre, {f'({don_pos.SO_HOAN} AND NOT {nhap()})' if don_pos.co() else 0} so_hoan FROM orders o{noi}{' AND' if noi else ' WHERE'} (o.paid_at='' OR o.status IN('Chờ giao','Đang giao')))""", (hom_nay(), *a)).fetchone())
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
        nay['tong']['viec_qua_han'] = 0
        for s in [*nay.get('theo_sale', []), *(mot['nen']['theo_sale'] if mot else [])]:
            s['viec_qua_han'] = 0
    return {'phan': phan, 'rieng': True, 'pos_goc': POS_GOC, 'nay': nay, 'truoc': truoc, 'mot': mot, 'can': can}
