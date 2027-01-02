"""Báo cáo đơn nợ hàng: bao nhiêu đơn, từng mã nợ bao nhiêu món (theo màu, size), tổng doanh số. Chỉ đọc.

Đơn nào là nợ hàng do don_xl.phan_loai xét, ở đây không xét lại. Nợ hàng đánh dấu cho cả đơn, không ghi món nào thiếu, nên đếm mọi món bán trong đơn. Hàng tặng kèm không đếm, như ô chọn mã."""
import json

from . import don_so, hang
from .core import hom_nay

MA_TOI_DA = 300


def bao_cao(db, dk, a, nhom, tre=False):
    """dk, a, nhom: điều kiện và các nhóm đơn đang lọc (loc_don). doanh_so là tổng tiền đơn; tien của từng mã là số lượng nhân giá bán, chưa trừ giảm giá, chưa cộng phí giao."""
    dk, a = [*dk, 'o.nhom IN(SELECT value FROM json_each(?))', *(['o.han<?'] if tre else [])], [*a, json.dumps(nhom), *([hom_nay()] if tre else [])]
    don = dict(db.execute(f'SELECT o.id, o.total {don_so.bang(dk)}', a).fetchall())
    ma, co_mon = {}, set()
    for oid, m, mau, size, n, gia in db.execute("""SELECT order_id, ma, mau_sac, size, so_luong, gia FROM don_dong
            WHERE order_id IN(SELECT value FROM json_each(?)) AND tang=0 AND so_luong>0""", (json.dumps(list(don)),)):
        r = ma.setdefault(m, dict(mon=0, tien=0, don=set(), loai={}))
        r['mon'] += n
        r['tien'] += n * gia
        r['don'].add(oid)
        r['loai'][mau, size] = r['loai'].get((mau, size), 0) + n
        co_mon.add(oid)
    ten = hang.ten_sp(db)
    ds = sorted(ma.items(), key=lambda x: (-x[1]['mon'], -len(x[1]['don']), x[0]))
    return {'don': len(don), 'doanh_so': sum(don.values()), 'mon': sum(r['mon'] for r in ma.values()), 'so_ma': len(ma), 'chua_ro': len(don) - len(co_mon),
            'ds': [dict(ma=m, ten=ten.get(m) or m, gon=hang.ma_gon(m, ten.get(m)), mon=r['mon'], don=len(r['don']), tien=r['tien'],
                        loai=[dict(mau=k[0], size=k[1], mon=n) for k, n in sorted(r['loai'].items(), key=lambda x: (-x[1], x[0]))]) for m, r in ds[:MA_TOI_DA]]}
