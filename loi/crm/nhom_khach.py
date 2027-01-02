"""Nhóm khách ở màn Việc hôm nay: bấm một nhóm thì chỉ còn việc của khách thuộc nhóm đó.

Dự án cần thì tự khai bằng khai(...), không khai thì màn và dữ liệu trả về như cũ. Một khách có thể nằm ở nhiều nhóm."""
from .core import Loi, hom_nay

NHOM = []  # [{ma, ten, phu, giai, mau, icon, dk, som}] theo thứ tự hiện trên màn


def khai(ma, ten, phu, giai, dk, mau='xanh', icon='nguoi', som=''):
    """dk(nay) trả điều kiện SQL trên tasks t, customers c, chỉ ghép từ hằng số trong mã. phu: dòng nhỏ trên ô, giai: lời giải thích đầy đủ.
    som: điều kiện SQL trên tasks t của việc giao hàng phải gọi liền, hiện ở Cần làm dù chưa tới ngày hẹn. Xét đúng đơn của việc đó, không kéo đơn khác của khách."""
    NHOM.append(dict(ma=ma, ten=ten, phu=phu, giai=giai, mau=mau, icon=icon, dk=dk, som=som))


def lay(ma):
    """Nhóm theo mã người dùng gửi lên, None khi không lọc."""
    if not ma:
        return None
    n = next((n for n in NHOM if n['ma'] == ma), None)
    if not n:
        raise Loi('Nhóm khách không hợp lệ')
    return n


def dk_ngay(n, muc, ngay):
    """Điều kiện ngày của mục đang xem, nới cho việc giao hàng của nhóm phải gọi sớm."""
    return f"({ngay} OR t.kind='giao' AND {n['som']})" if n['som'] and muc == 'can_lam' else ngay


def dem(db, bang, dk, a, muc, ngay, ts):
    """Số việc của từng nhóm trong mục đang xem. bang: ' FROM ... WHERE '; dk, a: phạm vi được xem; ngay, ts: điều kiện ngày của mục."""
    if not NHOM:
        return []
    nay, som = hom_nay(), any(n['som'] for n in NHOM) and muc == 'can_lam'
    # Mỗi việc xét một lần cho mọi nhóm; việc chưa tới hẹn chỉ đếm cho nhóm phải gọi sớm
    cot = ','.join(f"COALESCE(SUM(({'trong' + (f" OR som_{n['ma']}" if n['som'] else '') if som else '1'}) AND {n['ma']}),0)" for n in NHOM)
    xet = ','.join([f"({n['dk'](nay)}) {n['ma']}" for n in NHOM] + [f"(t.kind='giao' AND {n['som']}) som_{n['ma']}" for n in NHOM if n['som'] and som])
    rong = f"({ngay} OR t.kind='giao')" if som else ngay
    dau = f'({ngay})' if som else '1'
    so = db.execute(f"SELECT {cot} FROM (SELECT {dau} trong,{xet}{bang}{' AND '.join([*dk, rong])})", [*(ts if som else []), *a, *ts]).fetchone()
    return [{k: n[k] for k in ('ma', 'ten', 'phu', 'giai', 'mau', 'icon')} | {'so': so[i]} for i, n in enumerate(NHOM)]


def cot(nay):
    """Thêm vào câu lấy danh sách: các mã nhóm của khách, cách nhau dấu phẩy."""
    return ',' + '||'.join(f"CASE WHEN {n['dk'](nay)} THEN '{n['ma']},' ELSE '' END" for n in NHOM) + ' nhom_kh' if NHOM else ''
