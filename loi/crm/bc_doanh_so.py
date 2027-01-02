"""Báo cáo Doanh số. Doanh thu = tổng tiền đơn tạo trong kỳ, trừ đơn hủy, hoàn và đơn cũ nhập từ tệp (khớp /api/bao_cao).
Đơn đổi hàng chỉ góp tiền thu thêm (tien_doi), không đếm vào số đơn."""
import datetime as dt

from .bc_chung import _gop
from .don_so import CHO_CK, CHUA_THU, LA_CHO_RIENG
from .bc_chung import DON, Ky
from .core import bo_dau, cong_ngay, doc_int, hom_nay, route, rows
from .doanh_so import HONG, MUA_LAI, han_truoc, sql_giao, sql_thu

TUOI_NO = ((7, 'Tới 7 ngày'), (15, '8–15 ngày'), (30, '16–30 ngày'), (10**6, 'Trên 30 ngày'))
TOI_DA_DS, MOI_XUAT = 100, 1000


def _an_khach(x, ds):
    """Người chỉ được xem khách của mình: đơn mình bán nhưng khách đã giao người khác thì không hiện tên."""
    for d in ds:
        if d.pop('owner_id') != x.user['id'] and not x.co('xem_het'):
            d.update(customer_id=0, name='Khách đã chuyển người khác')
    return ds


COT = """SUM(ban) so_don, SUM(total) tien, SUM((1-ban)*total) tien_doi, SUM(giao*total) da_giao, SUM(thu*total) da_thu, SUM(lai) so_lai, SUM(lai*total) tien_lai,
    SUM(discount) giam, SUM(discount>0) don_giam, SUM(subtotal) tien_hang"""


def _tong(moc, bo):
    """moc: số của từng mốc giờ, ngày trong kỳ."""
    t = {k: sum(r[k] for r in moc) for k in ('so_don', 'tien', 'tien_doi', 'da_giao', 'da_thu', 'so_lai', 'tien_lai', 'giam', 'don_giam', 'tien_hang')}
    tien, n = t.pop('tien'), t['so_don']
    return dict(t, doanh_thu=tien, tb_don=round(tien / n) if n else 0, hoan_huy=sum(b['so'] for b in bo), tien_hoan=sum(b['tien'] for b in bo))


@route('GET', '/api/bao_cao/doanh_so', quyen='bc_doanh_so', nho_ca=True)
def doanh_so(x):
    """no_trang=N: chỉ trả trang N của các đơn chưa thu, mỗi trang MOI_XUAT đơn, để tệp xuất đủ mọi đơn mà ít lượt gọi."""
    k = Ky(x)
    if x.q.get('no_trang'):
        return {'no': _no(x, k, doc_int(x.q['no_trang'], 'Trang', 1, 10**4), MOI_XUAT)}
    s, a = k.cua('o.user_id')

    gio = k.so_ngay == 1

    def lay(truoc):
        """Đơn hiệu lực của kỳ, cộng theo mốc thời gian, nguồn, cách trả tiền. Kỳ trước chỉ tính tiền đã thu, hàng đã giao tới cùng thời điểm như hôm nay, để so công bằng."""
        w, b = k.trong('o.created', truoc)
        han = han_truoc(k.tu, k.truoc[0]) if truoc else ''
        (giao, g), (thu, t) = sql_giao(han), sql_thu(han)
        return _gop(x.db, f"""SELECT {'substr(o.created,12,2)' if gio else 'substr(o.created,1,10)'} moc, o.total, o.subtotal, o.discount, o.pay, o.loai='Bán' ban, COALESCE({MUA_LAI},0) lai,
              {giao} giao, {thu} thu, COALESCE(NULLIF(TRIM(c.source),''),'Chưa rõ') nguon
            FROM orders o LEFT JOIN customers c ON c.id=o.customer_id WHERE {DON} AND {w}{s}""", [*g, *t, *b, *a], [(n, n, COT, '') for n in ('moc', 'nguon', 'pay')])

    def bo(truoc):
        w, b = k.trong('o.closed_at', truoc)
        return rows(x.db.execute(f"""SELECT o.status tt, TRIM(COALESCE(o.reason,'')) ly_do, SUM(o.loai='Bán') so, SUM(o.total) tien FROM orders o
            WHERE {HONG} AND {w}{s} GROUP BY 1,2""", [*b, *a]))

    nay, truoc, bo_nay = lay(False), lay(True), bo(False)

    # Đường theo ngày (một ngày thì theo giờ)
    if gio:
        moc = moc_truoc = [f'{h:02d}' for h in range(24)]
    else:
        moc = k.ngay()
        so = (dt.date.fromisoformat(k.truoc[1]) - dt.date.fromisoformat(k.truoc[0])).days + 1
        moc_truoc = [cong_ngay(k.truoc[0], i) for i in range(so)]

    def duong(ds, moc):
        return [[m, ds['moc'][m]['tien'] if m in ds['moc'] else 0] for m in moc]

    def nhom(cot):
        o = {}
        for ds, ten in ((nay, 'tien'), (truoc, 'truoc')):
            for n, r in ds[cot].items():
                g = o.setdefault(n, dict(ten=n, so_don=0, tien=0, truoc=0, da_thu=0))
                g[ten] = r['tien']
                if ds is nay:
                    g['so_don'], g['da_thu'] = r['so_don'], r['da_thu']
        return sorted(o.values(), key=lambda g: (-g['tien'], -g['truoc'], g['ten']))

    thu = [dict(tien=0, so_don=0, so_ngay=0) for _ in range(7)]  # 0 = thứ Hai
    for n in k.ngay():
        thu[dt.date.fromisoformat(n).weekday()]['so_ngay'] += 1
    for n, r in nay['moc'].items():
        t = thu[dt.date.fromisoformat(k.tu if gio else n).weekday()]
        t['tien'] += r['tien']
        t['so_don'] += r['so_don']

    # Tỷ lệ hoàn hủy theo cách trả tiền: trên chính các đơn tạo trong kỳ
    w, b = k.trong('o.created')
    bo_tra = {r[0]: r[1] for r in x.db.execute(f"""SELECT o.pay, SUM(o.loai='Bán') FROM orders o WHERE {HONG}
        AND {w}{s} GROUP BY 1""", [*b, *a])}
    tra = nhom('pay')
    for r in tra:
        r['hoan_huy'] = bo_tra.get(r['ten'], 0)

    ly_do = {}
    for r in bo_nay:
        g = ly_do.setdefault(bo_dau(r['ly_do']), dict(ten=r['ly_do'] or 'Chưa ghi lý do', huy=0, hoan=0, tien=0))
        g['huy' if r['tt'] == 'Hủy đơn' else 'hoan'] += r['so']
        g['tien'] += r['tien']

    # Chọn 50 đơn trước rồi mới ghép tên khách
    lon = _an_khach(x, rows(x.db.execute(f"""SELECT o.id, o.created, o.total, o.discount, o.hang, o.loai, o.status, o.customer_id, c.name, c.owner_id, u.name nv
        FROM (SELECT o.id FROM orders o WHERE {DON} AND {w}{s} ORDER BY o.total DESC, o.id DESC LIMIT 50) m JOIN orders o ON o.id=m.id
        JOIN customers c ON c.id=o.customer_id LEFT JOIN users u ON u.id=o.user_id ORDER BY o.total DESC, o.id DESC""", [*b, *a])))

    # Phiếu xin giảm theo người xin
    w, b = k.trong('g.created')
    s2, a2 = k.cua('g.user_id')
    phieu = _an_khach(x, rows(x.db.execute(f"""SELECT g.id, g.created, g.discount, g.ly_do, g.status, g.customer_id, c.name, c.owner_id, u.name nv
        FROM xin_giam g JOIN customers c ON c.id=g.customer_id LEFT JOIN users u ON u.id=g.user_id
        WHERE g.status<>'huy' AND {w}{s2} ORDER BY g.status='cho' DESC, g.id DESC LIMIT {TOI_DA_DS}""", [*b, *a2])))
    dem = {r['status']: dict(so=r['so'], tien=r['tien']) for r in x.db.execute(
        f'SELECT g.status, COUNT(*) so, SUM(g.discount) tien FROM xin_giam g WHERE {w}{s2} GROUP BY 1', [*b, *a2])}

    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'theo_gio': gio,
            'tong': {'nay': _tong(nay['moc'].values(), bo_nay), 'truoc': _tong(truoc['moc'].values(), bo(True))},
            'duong': {'nay': duong(nay, moc), 'truoc': duong(truoc, moc_truoc)},
            'nguon': nhom('nguon'), 'tra': tra, 'thu': thu,
            'ly_do': sorted(ly_do.values(), key=lambda g: (-g['huy'] - g['hoan'], -g['tien'], g['ten'])),
            'giam': {'ds': phieu, 'dem': dem}, 'lon': lon, 'no': _no(x, k)}


def _no(x, k, trang=1, moi=TOI_DA_DS):
    """Đơn chưa thu tới hôm nay, không theo kỳ. Tuổi tính từ ngày khách nhận hàng (COD) hoặc ngày đặt (chuyển khoản).
    cho_ck {so, tien}: đơn chờ xác nhận chuyển khoản, không nằm trong các số trên; chỉ dự án để riêng đơn chờ mới có."""
    s, a = k.cua('o.user_id')
    tu = f"FROM orders o JOIN customers c ON c.id=o.customer_id WHERE {CHUA_THU}{s}"
    tuoi = "CAST(julianday(?)-julianday(CASE WHEN o.pay<>'Chuyển khoản' AND o.delivered<>'' THEN o.delivered ELSE substr(o.created,1,10) END) AS INTEGER)"
    o = [dict(ten=t, so=0, tien=0) for _, t in TUOI_NO]
    khi = ' '.join(f'WHEN tuoi<={n} THEN {i}' for i, (n, _) in enumerate(TUOI_NO))
    for r in x.db.execute(f'SELECT CASE {khi} END i, COUNT(*) so, SUM(total) tien FROM (SELECT {tuoi} tuoi, o.total {tu}) GROUP BY 1', [hom_nay(), *a]):
        o[r['i']].update(so=r['so'], tien=r['tien'])
    ds = _an_khach(x, rows(x.db.execute(f"""SELECT o.id, o.total, o.pay, o.status, {tuoi} tuoi, o.customer_id, c.name, c.owner_id,
        (SELECT name FROM users WHERE id=o.user_id) nv {tu} ORDER BY tuoi DESC, o.total DESC, o.id LIMIT ? OFFSET ?""", [hom_nay(), *a, moi, (trang - 1) * moi])))
    cho = {'cho_ck': dict(x.db.execute(f'SELECT COUNT(*) so, COALESCE(SUM(o.total),0) tien FROM orders o WHERE {CHO_CK}{s}', a).fetchone())} if LA_CHO_RIENG else {}
    return dict(nhom=o, ds=ds, so=sum(g['so'] for g in o), tien=sum(g['tien'] for g in o), **cho)
