"""Báo cáo Doanh số. Doanh thu = tổng tiền đơn tạo trong kỳ, trừ đơn hủy, hoàn và đơn cũ nhập từ tệp (khớp /api/bao_cao).
Đơn đổi hàng chỉ góp tiền thu thêm (tien_doi), không đếm vào số đơn."""
import datetime as dt

from .api_don import CHUA_THU
from .bc_chung import DON, Ky
from .core import bo_dau, cong_ngay, hom_nay, route, rows
from .doanh_so import HONG, LUC_XONG, MUA_LAI, da_giao, da_thu, han_truoc

TUOI_NO = ((7, 'Tới 7 ngày'), (15, '8–15 ngày'), (30, '16–30 ngày'), (10**6, 'Trên 30 ngày'))
TOI_DA_DS = 100


def _an_khach(x, ds):
    """Người chỉ được xem khách của mình: đơn mình bán nhưng khách đã giao người khác thì không hiện tên."""
    for d in ds:
        if d.pop('owner_id') != x.user['id'] and not x.co('xem_het'):
            d.update(customer_id=0, name='Khách đã chuyển người khác')
    return ds


def _tong(ds, bo):
    t = sum(d['total'] for d in ds)
    lai, n = [d for d in ds if d['mua_lai']], sum(d['ban'] for d in ds)
    return dict(so_don=n, doanh_thu=t, tb_don=round(t / n) if n else 0, tien_doi=sum(d['total'] for d in ds if not d['ban']), da_giao=sum(d['total'] for d in ds if d['giao']),
                da_thu=sum(d['total'] for d in ds if d['thu']), so_lai=len(lai), tien_lai=sum(d['total'] for d in lai),
                giam=sum(d['discount'] for d in ds), don_giam=sum(d['discount'] > 0 for d in ds), tien_hang=sum(d['subtotal'] for d in ds),
                hoan_huy=sum(b['so'] for b in bo), tien_hoan=sum(b['tien'] for b in bo))


@route('GET', '/api/bao_cao/doanh_so', quyen='bc_doanh_so')
def doanh_so(x):
    k = Ky(x)
    s, a = k.cua('o.user_id')

    def lay(truoc):
        """Đơn hiệu lực của kỳ. Kỳ trước chỉ tính tiền đã thu, hàng đã giao tới cùng thời điểm như hôm nay, để so công bằng."""
        w, b = k.trong('o.created', truoc)
        ds = rows(x.db.execute(f"""SELECT o.created, o.total, o.subtotal, o.discount, o.pay, o.status, o.paid_at, o.loai='Bán' ban, {MUA_LAI} mua_lai,
              {LUC_XONG} xong, COALESCE(NULLIF(TRIM(c.source),''),'Chưa rõ') nguon
            FROM orders o LEFT JOIN customers c ON c.id=o.customer_id WHERE {DON} AND {w}{s}""", [*b, *a]))
        han = han_truoc(k.tu, k.truoc[0]) if truoc else ''
        for d in ds:
            d['thu'], d['giao'] = da_thu(d, han), da_giao(d, han)
        return ds

    def bo(truoc):
        w, b = k.trong('o.closed_at', truoc)
        return rows(x.db.execute(f"""SELECT o.status tt, TRIM(COALESCE(o.reason,'')) ly_do, SUM(o.loai='Bán') so, SUM(o.total) tien FROM orders o
            WHERE {HONG} AND {w}{s} GROUP BY 1,2""", [*b, *a]))

    nay, truoc, bo_nay = lay(False), lay(True), bo(False)

    # Đường theo ngày (một ngày thì theo giờ)
    gio = k.so_ngay == 1
    if gio:
        moc = moc_truoc = [f'{h:02d}' for h in range(24)]
    else:
        moc = k.ngay()
        so = (dt.date.fromisoformat(k.truoc[1]) - dt.date.fromisoformat(k.truoc[0])).days + 1
        moc_truoc = [cong_ngay(k.truoc[0], i) for i in range(so)]

    def duong(ds, moc):
        o = dict.fromkeys(moc, 0)
        for d in ds:
            o[d['created'][11:13] if gio else d['created'][:10]] += d['total']
        return [[m, v] for m, v in o.items()]

    def nhom(cot):
        o = {}
        for ds, ten in ((nay, 'tien'), (truoc, 'truoc')):
            for d in ds:
                g = o.setdefault(d[cot], dict(ten=d[cot], so_don=0, tien=0, truoc=0, da_thu=0))
                g[ten] += d['total']
                if ds is nay:
                    g['so_don'] += d['ban']
                    g['da_thu'] += d['total'] if d['thu'] else 0
        return sorted(o.values(), key=lambda g: (-g['tien'], -g['truoc'], g['ten']))

    thu = [dict(tien=0, so_don=0, so_ngay=0) for _ in range(7)]  # 0 = thứ Hai
    for n in k.ngay():
        thu[dt.date.fromisoformat(n).weekday()]['so_ngay'] += 1
    for d in nay:
        t = thu[dt.date.fromisoformat(d['created'][:10]).weekday()]
        t['tien'] += d['total']
        t['so_don'] += d['ban']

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

    lon = _an_khach(x, rows(x.db.execute(f"""SELECT o.id, o.created, o.total, o.discount, o.hang, o.loai, o.status, o.customer_id, c.name, c.owner_id, u.name nv
        FROM orders o JOIN customers c ON c.id=o.customer_id LEFT JOIN users u ON u.id=o.user_id
        WHERE {DON} AND {w}{s} ORDER BY o.total DESC, o.id DESC LIMIT 50""", [*b, *a])))

    # Phiếu xin giảm theo người xin
    w, b = k.trong('g.created')
    s2, a2 = k.cua('g.user_id')
    phieu = _an_khach(x, rows(x.db.execute(f"""SELECT g.id, g.created, g.discount, g.ly_do, g.status, g.customer_id, c.name, c.owner_id, u.name nv
        FROM xin_giam g JOIN customers c ON c.id=g.customer_id LEFT JOIN users u ON u.id=g.user_id
        WHERE g.status<>'huy' AND {w}{s2} ORDER BY g.status='cho' DESC, g.id DESC LIMIT {TOI_DA_DS}""", [*b, *a2])))
    dem = {r['status']: dict(so=r['so'], tien=r['tien']) for r in x.db.execute(
        f'SELECT g.status, COUNT(*) so, SUM(g.discount) tien FROM xin_giam g WHERE {w}{s2} GROUP BY 1', [*b, *a2])}

    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'theo_gio': gio,
            'tong': {'nay': _tong(nay, bo_nay), 'truoc': _tong(truoc, bo(True))},
            'duong': {'nay': duong(nay, moc), 'truoc': duong(truoc, moc_truoc)},
            'nguon': nhom('nguon'), 'tra': tra, 'thu': thu,
            'ly_do': sorted(ly_do.values(), key=lambda g: (-g['huy'] - g['hoan'], -g['tien'], g['ten'])),
            'giam': {'ds': phieu, 'dem': dem}, 'lon': lon, 'no': _no(x, k)}


def _no(x, k):
    """Đơn chưa thu tới hôm nay, không theo kỳ. Tuổi tính từ ngày khách nhận hàng (COD) hoặc ngày đặt (chuyển khoản)."""
    s, a = k.cua('o.user_id')
    tu = f"FROM orders o JOIN customers c ON c.id=o.customer_id WHERE {CHUA_THU}{s}"
    tuoi = "CAST(julianday(?)-julianday(CASE WHEN o.pay<>'Chuyển khoản' AND o.delivered<>'' THEN o.delivered ELSE substr(o.created,1,10) END) AS INTEGER)"
    o = [dict(ten=t, so=0, tien=0) for _, t in TUOI_NO]
    khi = ' '.join(f'WHEN tuoi<={n} THEN {i}' for i, (n, _) in enumerate(TUOI_NO))
    for r in x.db.execute(f'SELECT CASE {khi} END i, COUNT(*) so, SUM(total) tien FROM (SELECT {tuoi} tuoi, o.total {tu}) GROUP BY 1', [hom_nay(), *a]):
        o[r['i']].update(so=r['so'], tien=r['tien'])
    ds = _an_khach(x, rows(x.db.execute(f"""SELECT o.id, o.total, o.pay, o.status, {tuoi} tuoi, o.customer_id, c.name, c.owner_id,
        (SELECT name FROM users WHERE id=o.user_id) nv {tu} ORDER BY tuoi DESC, o.total DESC, o.id LIMIT {TOI_DA_DS}""", [hom_nay(), *a])))
    return dict(nhom=o, ds=ds, so=sum(g['so'] for g in o), tien=sum(g['tien'] for g in o))
