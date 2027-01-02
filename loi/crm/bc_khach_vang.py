"""Báo cáo Chăm khách: hôm nay nên chăm ai, sáu chỉ số khách hàng, món nào nên mời kèm món nào. Cách xếp nhóm ở khach_vang.py.

Sáu chỉ số chọn từ bộ 12 chỉ số khách hàng hay dùng, chỉ giữ cái tính được từ đơn thật và dẫn tới một việc cụ thể.
Nhóm khách tính tới hôm nay, không theo kỳ đang xem. Đơn trung bình, mất đơn, lãi mỗi khách, mua nhiều món thì theo kỳ."""
import json

from . import hang, khach_vang as kv, rules
from .bc_chung import Ky
from .bc_tuy_chinh import DU_SO, LAI, _duoc, _nap, _so, gom
from .core import Loi, cong_ngay, doc_int, hom_nay, route, rows
from .doanh_so import KHACH

QUYEN = 'bc_khach_hang'
CHAM = f"{KHACH} AND c.dnc=0 AND s.kv<>'' AND NOT {rules.CO_SU_CO}"  # khách đáng nhắc. Đang có sự cố thì lo sự cố trước, chưa mời mua, như khach_vang.cua_khach()
CO_HOP, XET = 30, 90  # mua lại trong 30 ngày, xét khách mua lần đầu trong 90 ngày trước đó


def _don_theo_khach(x, k, nhom):
    """{khách: [đơn, cũ trước]} của khách thuộc nhóm này, còn liên hệ được, không có sự cố đang mở và mấy ngày qua chưa ai liên hệ."""
    s, b = k.cua('c.owner_id')
    ids = [r[0] for r in x.db.execute(f"""SELECT c.id, s.kv, s.kv_moc FROM khach_so s JOIN customers c ON c.id=s.id WHERE {CHAM}{s}
        AND c.id NOT IN(SELECT customer_id FROM activities WHERE type='lien_he' AND created>=?)""", [*b, cong_ngay(hom_nay(), 1 - kv.DA_CHAM)]) if kv.xep(r[1], r[2])[0] == nhom]
    kq = {}
    for r in x.db.execute(f'SELECT {kv.COT} FROM orders o WHERE o.customer_id IN(SELECT value FROM json_each(?)) ORDER BY o.created, o.id', (json.dumps(ids),)):
        kq.setdefault(r['kh'], []).append(r)
    return kq


def _dem(x, k):
    """{nhóm: [số khách, trong đó vừa được liên hệ]} của khách còn liên hệ được, tính từ sổ khách."""
    s, b = k.cua('c.owner_id')
    dem = {n: [0, 0] for n in kv.NHOM}
    for loai, moc, da, n in x.db.execute(f"""SELECT s.kv, s.kv_moc, c.id IN(SELECT customer_id FROM activities WHERE type='lien_he' AND created>=?) da, COUNT(*)
            FROM khach_so s JOIN customers c ON c.id=s.id WHERE {CHAM}{s} GROUP BY 1,2,3""", [cong_ngay(hom_nay(), 1 - kv.DA_CHAM), *b]):
        nhom = kv.xep(loai, moc)[0]
        if nhom in dem:
            dem[nhom][da] += n
    return dem


def _mua_lai_cuu(x, k, tu, den):
    """(khách mua lần đầu đã đủ 30 ngày, trong đó mua lại trong 30 ngày, khách trong kỳ có lượt đặt đầu bị hủy hoặc chỉ để lại số, trong đó về sau vẫn mua).
    Đặt hai đơn cùng ngày không tính là mua lại."""
    s, b = k.cua('c.owner_id')
    return x.db.execute(f"""SELECT COALESCE(SUM(m),0), COALESCE(SUM(m AND s.mua_sau<>'' AND julianday(s.mua_sau)-julianday(s.mua_dau)<=?),0), COALESCE(SUM(h),0), COALESCE(SUM(h AND s.ban_sau),0)
        FROM (SELECT s.*, s.mua_dau>? AND s.mua_dau<=? m, s.ban_huy=1 AND s.ban_dau>=? AND s.ban_dau<=? h FROM khach_so s) s JOIN customers c ON c.id=s.id
        WHERE (m OR h) AND {KHACH} AND c.dnc=0{s}""", [CO_HOP, cong_ngay(den, -CO_HOP - XET), cong_ngay(den, -CO_HOP), tu, den, *b]).fetchone()


def _ky(x, k, truoc, von):
    ds = _nap(x, k, truoc)
    t = _so(gom(ds, von, '')[1])
    con = [d for d in ds if d['r']['ban'] and d['r']['con'] and d['dong']]
    return t, len(con), sum(len({m[0]['san_pham'] for m in d['dong']}) > 1 for d in con)


def _mon(x, k):
    """Mỗi sản phẩm: bao nhiêu khách mua lần đầu bằng món này, bao nhiêu người quay lại, món hay mua kèm."""
    s, b = k.cua('c.owner_id')
    ten = {r[0]: (r[1] or r[0], r[2]) for r in x.db.execute('SELECT ma, ten, dang_ban FROM san_pham')}
    so = {r[0]: (r[1], r[2]) for r in x.db.execute(f"""SELECT m.ma, COUNT(*), SUM(s.mon_lai) FROM khach_mon m JOIN khach_so s ON s.id=m.id JOIN customers c ON c.id=m.id
        WHERE m.dau=1 AND {KHACH}{s} GROUP BY 1""", b)}
    cap = {}
    for m, q, n in x.db.execute(f"""SELECT m.ma, q.ma, COUNT(*) FROM khach_mon m CROSS JOIN khach_mon q ON q.id=m.id AND q.ma<>m.ma JOIN customers c ON c.id=m.id
            WHERE {KHACH}{s} GROUP BY 1,2""", b):
        cap.setdefault(m, {})[q] = n
    kq = [dict(ma=m, ten=ten.get(m, (m,))[0], khach=n, lai=l, kem=[[ten[q][0], v] for q, v in sorted(cap.get(m, {}).items(), key=lambda i: (-i[1], i[0])) if v >= kv.IT_KEM and ten.get(q, ('', 0))[1]][:2]) for m, (n, l) in so.items()]
    return sorted(kq, key=lambda r: (-r['khach'], r['ten']))


@route('GET', '/api/bao_cao/khach_vang', quyen=QUYEN, nho_ca=True)
def khach_vang(x):
    k, von = Ky(x), hang.von_that(x.db)
    dem = _dem(x, k)
    lai = lambda g: round((g['tien'] - g['von'] - g['phi']) / g['khach']) if g['khach'] and not g['don_thieu'] else None  # đơn thiếu món, thiếu giá vốn thì không ra lãi
    so = []
    for truoc in (False, True):
        t, don, nhieu = _ky(x, k, truoc, von)
        tu, den = k.truoc if truoc else (k.tu, k.den)
        n, l, c, d = _mua_lai_cuu(x, k, tu, den)
        so.append(dict(khach=t['khach'], so_don=t['so_don'], gt_don=round(t['tien'] / t['so_don']) if t['so_don'] else None, len_=t['tao'] - t['huy_trung'], mat=t['huy'] - t['huy_trung'], trung=t['trung'],
                       don_mon=don, nhieu=nhieu, dau=n, lai=l, hut=c, cuu=d, **({'lai_khach': lai(t), 'thieu_von': t['thieu_von'], 'don_thieu': t['don_thieu']} if _duoc(x, LAI) else {})))
    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'nhom': [dict(k=n, ten=t, lam=l, gap=g, so=dem[n][0], da=dem[n][1]) for n, (t, l, g) in kv.NHOM.items()],
            'nay': so[0], 'cu': so[1] if so[1]['len_'] >= DU_SO else None, 'mon': _mon(x, k), 'xem_ds': int(x.co('khach')), 'da_cham': kv.DA_CHAM}


def _mon_cuoi(db, ids, nhom):
    """{khách: hàng của đơn đáng nói nhất}. Khách đã nhận hàng: đơn đã giao gần nhất. Nhóm khác: đơn gần nhất chưa hủy, chỉ còn đơn hủy thì lấy đơn hủy."""
    da_nhan, kq = nhom in ('hoi_tham', 'moi_them', 'lau'), {}
    for kh, mon, tt in db.execute("SELECT customer_id, hang, status FROM orders WHERE hang<>'' AND customer_id IN(SELECT value FROM json_each(?)) ORDER BY created, id", (ids,)):
        hang_uu = 2 if da_nhan and tt == 'Giao thành công' else 0 if tt == 'Hủy đơn' and nhom != 'huy' else 1
        if hang_uu >= kq.get(kh, (0, ''))[0]:
            kq[kh] = hang_uu, mon
    return {k: v[1] for k, v in kq.items()}


@route('GET', '/api/bao_cao/khach_vang/ds', quyen=QUYEN)
def ds_nhom(x):
    """Khách của một nhóm, trừ người vừa được liên hệ trong mấy ngày qua."""
    if not x.co('khach'):
        raise Loi('Bạn chưa có quyền xem danh sách khách', 403)
    n = x.q.get('nhom')
    if n not in kv.NHOM:
        raise Loi('Không có nhóm này')
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 100)
    ds = []
    for cid, don in _don_theo_khach(x, Ky(x), n).items():
        _, vi, ngay = kv.nhom(don)
        ds.append((cid, vi, ngay, sum(d['total'] for d in don if d['tt'] == 'Giao thành công')))
    # Sắp hết hạn chăm thì lên trước; khách chưa mua thì người mới để lại số lên trước; nhóm nhắn chung thì người mua nhiều lên trước
    ds.sort(key={'moi_them': lambda d: (-d[3], d[2], d[0]), 'lau': lambda d: (-d[3], d[2], d[0]), 'hoi_tham': lambda d: (-d[2], d[0])}.get(n, lambda d: (d[2], -d[0])))
    trang = max(1, min(trang, -(-len(ds) // moi)))
    mot = ds[(trang - 1) * moi:trang * moi]
    ids = json.dumps([d[0] for d in mot])
    ten = {r['id']: r for r in rows(x.db.execute('SELECT id,name,phone,xung_ho,anh FROM customers WHERE id IN(SELECT value FROM json_each(?))', (ids,)))}
    hang_cuoi = _mon_cuoi(x.db, ids, n)
    return {'tong': len(ds), 'trang': trang, 'ds': [dict(ten[c], vi=vi, tien=t, hang=hang_cuoi.get(c, '')) for c, vi, _, t in mot]}
