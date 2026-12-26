"""Tạo mã hàng còn thiếu từ các đơn đã có, sau khi nạp dữ liệu cũ."""
import json
from statistics import median

from crm.core import chen, rows

from . import hang

CON_HIEU_LUC = "o.status NOT IN('Hủy đơn','Hoàn hàng')"


def _json(ds):
    return json.dumps(ds, ensure_ascii=False)


def _xep(size):
    return sorted(size, key=lambda s: (hang.SIZE.index(s) if s in hang.SIZE else 99, s))


def goi_y(db):
    """Màu, size lấy từ món từng bán, giá gợi ý là trung vị đơn cũ chỉ có 1 bộ, chờ duyệt.
    Mã đã duyệt giá thì giữ nguyên; mã chưa duyệt chỉ thêm màu, size mới và giá nếu đang trống."""
    mon = {}
    for r in db.execute(f"""SELECT d.ma, d.mau_sac, d.size, SUM(d.so_luong) n FROM don_dong d JOIN orders o ON o.id=d.order_id
        WHERE d.ma<>'' AND {CON_HIEU_LUC} GROUP BY d.ma, d.mau_sac, d.size ORDER BY n DESC"""):
        m = mon.setdefault(r['ma'], ([], set()))
        if r['mau_sac'] and r['mau_sac'] not in m[0]:  # màu bán nhiều đứng trước
            m[0].append(r['mau_sac'])
        if r['size']:
            m[1].add(r['size'])
    gia = {}
    for r in db.execute(f"""SELECT d.ma, d.gia FROM don_dong d JOIN orders o ON o.id=d.order_id
        WHERE o.cu=1 AND o.loai='Bán' AND {CON_HIEU_LUC} AND d.gia>0 AND d.so_luong=1
        AND NOT EXISTS(SELECT 1 FROM don_dong k WHERE k.order_id=o.id AND k.id<>d.id)"""):
        gia.setdefault(r['ma'], []).append(r['gia'])
    co = {s['ma']: s for s in rows(db.execute('SELECT * FROM san_pham'))}
    them = cap_nhat = 0
    for ma, (mau, sz) in mon.items():
        g = int(median(gia[ma]) / 1000 + 0.5) * 1000 if ma in gia else 0
        s = co.get(ma)
        if not s:
            chen(db, 'san_pham', dict(ma=ma, ten=ma, gia=g, gia_duyet=0, mau_sac=_json(mau), size=_json(_xep(sz)), thu_tu=len(co) + them))
            them += 1
        elif not s['gia_duyet']:
            cu_mau, cu_size = json.loads(s['mau_sac'] or '[]'), json.loads(s['size'] or '[]')
            moi = (s['gia'] or g, cu_mau + [m for m in mau if m not in cu_mau], _xep(sz | set(cu_size)))
            if moi != (s['gia'], cu_mau, _xep(cu_size)):
                db.execute('UPDATE san_pham SET gia=?, mau_sac=?, size=? WHERE ma=?', (moi[0], _json(moi[1]), _json(moi[2]), ma))
                cap_nhat += 1
    return {'them': them, 'cap_nhat': cap_nhat}
