"""Báo cáo Chăm khách: hôm nay nên chăm ai, sáu chỉ số khách hàng, món nào nên mời kèm món nào. Cách xếp nhóm ở khach_vang.py.

Sáu chỉ số chọn từ bộ 12 chỉ số khách hàng hay dùng, chỉ giữ cái tính được từ đơn thật và dẫn tới một việc cụ thể.
Nhóm khách tính tới hôm nay, không theo kỳ đang xem. Đơn trung bình, mất đơn, lãi mỗi khách, mua nhiều món thì theo kỳ."""
import datetime as dt
import json

from . import hang, khach_vang as kv
from .bc_chung import Ky
from .bc_tuy_chinh import DU_SO, LAI, _duoc, _nap, _so, gom
from .core import Loi, cong_ngay, doc_int, hom_nay, route, rows
from .doanh_so import KHACH, MUA

QUYEN = 'bc_khach_hang'
CO_HOP, XET = 30, 90  # mua lại trong 30 ngày, xét khách mua lần đầu trong 90 ngày trước đó


def _don_theo_khach(x, k):
    """{khách: [đơn, cũ trước]} của khách còn liên hệ được, và {khách: lần liên hệ gần nhất}."""
    s, b = k.cua('c.owner_id')
    kq = {}
    for r in x.db.execute(f'SELECT {kv.COT} FROM orders o JOIN customers c ON c.id=o.customer_id WHERE {KHACH} AND c.dnc=0{s} ORDER BY o.created, o.id', b):
        kq.setdefault(r['kh'], []).append(r)
    cham = {r[0] for r in x.db.execute("SELECT DISTINCT customer_id FROM activities WHERE type='lien_he' AND created>=?", (cong_ngay(hom_nay(), 1 - kv.DA_CHAM),))}
    return kq, cham


def _cach(a, b):
    return (dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days


def _mua_lai(kh, den):
    """[khách mua lần đầu đã đủ 30 ngày, trong đó mua lại trong 30 ngày]. Đặt hai đơn cùng ngày không tính là mua lại."""
    n = lai = 0
    for don in kh.values():
        mua = [d['created'] for d in don if d['ban'] and d['con']]
        if mua and CO_HOP <= _cach(mua[0], den) < CO_HOP + XET:
            n += 1
            lai += any(0 < _cach(mua[0], m) <= CO_HOP for m in mua[1:])
    return n, lai


def _cuu(kh, tu, den):
    """[khách trong kỳ có lượt đặt đầu bị hủy hoặc chỉ để lại số, trong đó về sau vẫn mua]."""
    n = duoc = 0
    for don in kh.values():
        ban = [d for d in don if d['ban']]
        if ban and tu <= ban[0]['created'][:10] <= den and ban[0]['tt'] == 'Hủy đơn':
            n += 1
            duoc += any(d['con'] for d in ban[1:])
    return n, duoc


def _ky(x, k, truoc, von):
    ds = _nap(x, k, truoc)
    t = _so(gom(ds, von, '')[1])
    con = [d for d in ds if d['r']['ban'] and d['r']['con'] and d['dong']]
    return t, len(con), sum(len({m[0]['san_pham'] for m in d['dong']}) > 1 for d in con)


def _mon(x, k):
    """Mỗi sản phẩm: bao nhiêu khách mua lần đầu bằng món này, bao nhiêu người quay lại, món hay mua kèm."""
    s, b = k.cua('c.owner_id')
    kh, ten = {}, {r[0]: (r[1] or r[0], r[2]) for r in x.db.execute('SELECT ma, ten, dang_ban FROM san_pham')}
    for r in x.db.execute(f"""SELECT o.customer_id, o.id, substr(o.created,1,10), d.ma FROM orders o JOIN customers c ON c.id=o.customer_id JOIN don_dong d ON d.order_id=o.id
        WHERE {KHACH} AND {MUA}{s} ORDER BY o.created, o.id""", b):
        kh.setdefault(r[0], []).append(r)
    so, cap = {}, {}
    for ds in kh.values():
        dau, het, lai = {r[3] for r in ds if r[1] == ds[0][1]}, {r[3] for r in ds}, ds[-1][2] > ds[0][2]
        for m in dau:
            o = so.setdefault(m, [0, 0])
            o[0] += 1
            o[1] += lai
        for m in het:
            for q in het - {m}:
                cap.setdefault(m, {}).setdefault(q, 0)
                cap[m][q] += 1
    kq = [dict(ma=m, ten=ten.get(m, (m,))[0], khach=n, lai=l, kem=[[ten[q][0], v] for q, v in sorted(cap.get(m, {}).items(), key=lambda i: (-i[1], i[0])) if v >= kv.IT_KEM and ten.get(q, ('', 0))[1]][:2]) for m, (n, l) in so.items()]
    return sorted(kq, key=lambda r: (-r['khach'], r['ten']))


@route('GET', '/api/bao_cao/khach_vang', quyen=QUYEN)
def khach_vang(x):
    k, von = Ky(x), hang.gia_von(x.db)
    kh, cham = _don_theo_khach(x, k)
    dem = {n: [0, 0] for n in kv.NHOM}
    for cid, don in kh.items():
        n = kv.nhom(don)[0]
        if n in dem:
            dem[n][cid in cham] += 1
    lai = lambda g: round((g['tien'] - g['von'] - g['phi']) / g['khach']) if g['khach'] else None
    so = []
    for truoc in (False, True):
        t, don, nhieu = _ky(x, k, truoc, von)
        tu, den = k.truoc if truoc else (k.tu, k.den)
        n, l = _mua_lai(kh, den)
        c, d = _cuu(kh, tu, den)
        so.append(dict(khach=t['khach'], so_don=t['so_don'], gt_don=round(t['tien'] / t['so_don']) if t['so_don'] else None, len_=t['tao'] - t['huy_trung'], mat=t['huy'] - t['huy_trung'], trung=t['trung'],
                       don_mon=don, nhieu=nhieu, dau=n, lai=l, hut=c, cuu=d, **({'lai_khach': lai(t), 'thieu_von': t['thieu_von']} if _duoc(x, LAI) else {})))
    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'nhom': [dict(k=n, ten=t, lam=l, gap=g, so=dem[n][0], da=dem[n][1]) for n, (t, l, g) in kv.NHOM.items()],
            'nay': so[0], 'cu': so[1] if so[1]['len_'] >= DU_SO else None, 'mon': _mon(x, k), 'xem_ds': int(x.co('khach')), 'da_cham': kv.DA_CHAM}


@route('GET', '/api/bao_cao/khach_vang/ds', quyen=QUYEN)
def ds_nhom(x):
    """Khách của một nhóm, trừ người vừa được liên hệ trong mấy ngày qua."""
    if not x.co('khach'):
        raise Loi('Bạn chưa có quyền xem danh sách khách', 403)
    n = x.q.get('nhom')
    if n not in kv.NHOM:
        raise Loi('Không có nhóm này')
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 100)
    kh, cham = _don_theo_khach(x, Ky(x))
    ds = []
    for cid, don in kh.items():
        k, vi, ngay = kv.nhom(don)
        if k == n and cid not in cham:
            ds.append((cid, vi, ngay, sum(d['total'] for d in don if d['tt'] == 'Giao thành công')))
    # Sắp hết hạn chăm thì lên trước; khách chưa mua thì người mới để lại số lên trước; nhóm nhắn chung thì người mua nhiều lên trước
    ds.sort(key={'moi_them': lambda d: (-d[3], d[2], d[0]), 'lau': lambda d: (-d[3], d[2], d[0]), 'hoi_tham': lambda d: (-d[2], d[0])}.get(n, lambda d: (d[2], -d[0])))
    trang = max(1, min(trang, -(-len(ds) // moi)))
    mot = ds[(trang - 1) * moi:trang * moi]
    ids = json.dumps([d[0] for d in mot])
    ten = {r['id']: r for r in rows(x.db.execute('SELECT id,name,phone,xung_ho,anh FROM customers WHERE id IN(SELECT value FROM json_each(?))', (ids,)))}
    hang_cuoi = {r[0]: r[1] for r in x.db.execute("SELECT customer_id, hang, MAX(created) FROM orders WHERE hang<>'' AND customer_id IN(SELECT value FROM json_each(?)) GROUP BY 1", (ids,))}
    return {'tong': len(ds), 'trang': trang, 'ds': [dict(ten[c], vi=vi, tien=t, hang=hang_cuoi.get(c, '')) for c, vi, _, t in mot]}
