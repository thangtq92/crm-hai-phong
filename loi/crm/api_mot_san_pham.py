"""API trang một sản phẩm (màn mot-san-pham): bán, tồn, hoàn, quảng cáo, lãi, khách chê. Số lấy từ các báo cáo gốc, xem mot_san_pham.py."""
from . import du_an, hang
from . import mot_san_pham as m
from .bc_chung import Ky, thieu_truoc
from .core import bo_dau, chuoi, route, rows

CO_POS = du_an.D['ket_noi'].get('pancake') is not None
LAI = ('mkt_tien', 'cd_gia')   # như bc_tuy_chinh.LAI
TON = ('cd_gia', 'don')        # như api_san_pham.XEM


def _hoan(x, k, ma):
    """Bằng dòng của mã này trong bảng sản phẩm của báo cáo Hàng hoàn, kèm lý do của riêng các đơn hoàn có mã đó."""
    from . import api_pos_hoan as ph
    (w, a), (s, b) = k.trong('o.closed_at'), k.cua('o.user_id')
    kq, ly_do = dict(don=0, hoan=0, mon=0), {}
    for r in x.db.execute(f"""SELECT o.id, ({ph.HOAN}) ca_don, SUM(t.so_luong) mon, SUM(t.tra) tra, {ph.LY_DO} ly_do {ph.BANG} JOIN don_dong t ON t.order_id=o.id
            WHERE o.status IN('Giao thành công','Hoàn hàng') AND {w}{s} AND {ph.BAN} AND t.tang=0 AND t.ma=? GROUP BY o.id""", [*a, *b, ma]):
        mon = r['mon'] if r['ca_don'] else r['tra']
        kq['don'] += 1
        if mon:
            kq['hoan'] += 1
            kq['mon'] += mon
            t = r['ly_do'] or 'Chưa ghi lý do'
            g = ly_do.setdefault(bo_dau(t), dict(ten=t, so=0))
            g['so'] += 1
    return {**kq, 'it': kq['don'] < ph.IT, 'ly_do': sorted(ly_do.values(), key=lambda r: (-r['so'], r['ten']))[:20]}


def _ton(x):
    from .api_pos_kho import ton_mot_ma
    return ton_mot_ma(x)


def _ads(x, k, ma):
    """Quảng cáo là của cả đội: đang xem riêng một người thì không có số."""
    luat = du_an.luat()
    if not x.co(*luat.quyen_ads_ma) or k.ai is not None:
        return None
    g, tien = luat.ads_ma(x.db, ma, k.tu, k.den), luat.man_ads_ma != 'mkt-quang-cao' or x.co('mkt_tien')
    kq = dict(man=luat.man_ads_ma, co=g is not None, tien=int(tien))
    if not g:
        return kq
    if not tien:
        return kq | {'don': g['don'], 'camp': [dict(ten=c['ten'], don=c['don']) for c in g['camp']]}
    return kq | g | {'roas': round(g['dt'] / g['chi'], 2) if g['chi'] else None}


def _danh_sach(db):
    return rows(db.execute('SELECT ma, ten FROM san_pham ORDER BY dang_ban DESC, thu_tu, ten, ma LIMIT 2000'))


@route('GET', '/api/bao_cao/mot_ma', quyen=('bc_san_pham', 'bc_doanh_so', *TON))
def mot_ma(x):
    """ma, tu, den, owner. Phần không có quyền thì null."""
    k, s = Ky(x), m.san_pham(x.db, chuoi(x.q.get('ma'), 40))
    ma, xem_ban = s['ma'], x.co('bc_san_pham')
    lai = CO_POS and xem_ban and x.co(*LAI)
    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'thieu': thieu_truoc(k.tu, k.den, k.truoc[0]), 'sp': s | ({'gia_von': hang.gia_von(x.db).get(ma)} if x.co('cd_gia') else {}), 'cua_toi': int(not x.co('xem_het')), 'mot_nguoi': int(k.ai is not None),
            'ban': m.ban(x, k, ma) if xem_ban else None, 'che': m.che(x, k, ma) if xem_ban else None, 'lai': m.lai(x, k, ma) if lai else None,
            'ton': _ton(x) if CO_POS and x.co(*TON) else None, 'hoan': _hoan(x, k, ma) if CO_POS and x.co('bc_doanh_so') else None, 'ads': _ads(x, k, ma)}


@route('GET', '/api/bao_cao/mot_ma/chon', quyen=('bc_san_pham', 'bc_doanh_so', *TON))
def chon(x):
    return {'ds': _danh_sach(x.db)}
