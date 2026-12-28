"""Tạo và sửa thiết lập dự án loại Dịch vụ (làm cho khách hàng là công ty khác): khai báo gọn hơn bán lẻ, không có sản phẩm, mốc chăm. api_du_an.py gọi vào.
Kế hoạch nhập lúc tạo chỉ nạp một lần khi dự án mở lần đầu; về sau sửa ngay trong dự án, có lịch sử từng hạng mục."""
import json

from . import du_an, nen
from .nen import Loi, chuoi, one, so_nguyen

# Khung gợi ý. Người tạo sửa thoải mái ở màn hình
KHUNG = {
    'nhom': ['Tài liệu bán hàng', 'Video', 'Website', 'Nội dung', 'Bán hàng', 'Quy trình', 'Kế hoạch'],
    'giai_doan': [{'ten': 'Khởi động', 'tu': '', 'den': ''}, {'ten': 'Triển khai', 'tu': '', 'den': ''}, {'ten': 'Nghiệm thu', 'tu': '', 'den': ''}],
}
VAI = {'pho_ql': 'Người duyệt', 'cmo': 'CMO, giám đốc marketing', 'truong_nhom': 'Trưởng nhóm chuyên môn', 'dieu_phoi': 'Điều phối dự án', 'nv': 'Nhân viên làm', 'ke_toan': 'Kế toán'}


def la(khai):
    return khai.get('loai') == 'dich_vu'


def _chung(b):
    ten, khach = chuoi(b.get('ten'), 61), chuoi(b.get('khach'), 61)
    if not 1 < len(ten) <= 60:
        raise Loi('Tên dự án từ 2 đến 60 ký tự')
    if not 1 < len(khach) <= 60:
        raise Loi('Tên khách hàng từ 2 đến 60 ký tự')
    nhom = b.get('nhom')
    if not isinstance(nhom, list) or len(nhom) > 30:
        raise Loi('Loại hạng mục: tối đa 30 dòng')
    nhom = list(dict.fromkeys(t for t in (chuoi(x, 40) for x in nhom if isinstance(x, str)) if t))
    return {'ten': ten, 'mo_ta': chuoi(b.get('mo_ta'), 120)}, {'khach': khach, 'doi_lam': chuoi(b.get('doi_lam'), 60), 'nhom': nhom}


def _dong(v, ten, toi_da):
    if v is None:
        return []
    if not isinstance(v, list) or len(v) > toi_da or not all(isinstance(x, dict) for x in v):
        raise Loi(f'{ten}: tối đa {toi_da} dòng')
    return v


def khai_moi(b, ma):
    """Khai báo của dự án mới. Ngày, giai đoạn của từng hạng mục do hàm kiểm của lõi soi tiếp."""
    chung, dv = _chung(b)
    dv['giai_doan'] = [{'ten': chuoi(g.get('ten'), 80), **{k: g[k] for k in ('tu', 'den') if g.get(k)}} for g in _dong(b.get('giai_doan'), 'Giai đoạn', 40)]
    dv['hang_muc'] = []
    for h in _dong(b.get('hang_muc'), 'Hạng mục', 300):
        o = {'ten': chuoi(h.get('ten'), 160), 'nhom': chuoi(h.get('nhom'), 40), 'khach_duyet': h.get('khach_duyet') is not False}
        if h.get('gd') is not None:
            o['gd'] = h['gd']
        if h.get('han'):
            o['han'] = h['han']
        if o['nhom'] and o['nhom'] not in dv['nhom'] and len(dv['nhom']) < 30:
            dv['nhom'].append(o['nhom'])
        dv['hang_muc'].append(o)
    dv['cau_cam'] = list(dict.fromkeys(t for t in (chuoi(x, 160) for x in (b.get('cau_cam') or [])[:200] if isinstance(x, str)) if t))
    return {'ma': ma, 'loai': 'dich_vu', **chung, 'logo': 'hinh/logo.png', 'mau': '#1b3a6b', 'dich_vu': dv}


def khai_sua(khai, b):
    chung, dv = _chung(b)
    return {**khai, **chung, 'dich_vu': {**(khai.get('dich_vu') or {}), **dv}}


def cho_man(khai):
    v = khai.get('dich_vu') or {}
    return {'loai': 'dich_vu', 'ten': khai['ten'], 'mo_ta': khai.get('mo_ta', ''), 'khach': v.get('khach', ''), 'doi_lam': v.get('doi_lam', ''), 'nhom': v.get('nhom', [])}


def khung():
    return {**KHUNG, 'loai': 'dich_vu', 'khach': '', 'doi_lam': '', 'hang_muc': [], 'cau_cam': [], 'nguoi': [], 'vai': [[k, v] for k, v in VAI.items()]}


def nguoi(db, b, quan_ly):
    """Người tham gia chọn lúc tạo: [(tài khoản, vai)]. Người quản lý không chọn lại."""
    kq, co = [], {n['id'] for n in quan_ly}
    for n in _dong(b.get('nguoi'), 'Người tham gia', 50):
        i, vai = so_nguyen(n.get('id'), 'Người tham gia'), n.get('vai')
        if vai not in VAI:
            raise Loi('Chọn vai trò cho từng người tham gia')
        if i in co:
            continue
        t = one(db.execute('SELECT id,ten,anh,gioi FROM tai_khoan WHERE id=? AND hoat_dong=1', (i,)))
        if not t:
            raise Loi('Có người tham gia không còn hoạt động, chọn lại')
        co.add(i)
        kq.append((t, vai))
    return kq


def so():
    """{mã: số tiến độ của dự án Dịch vụ} từ lần gom gần nhất."""
    return {r['ma']: json.loads(r['nay'] or '{}').get('dich_vu') or {} for r in nen.db().execute('SELECT d.ma,s.nay FROM du_an d LEFT JOIN so_nay s ON s.du_an_id=d.id') if du_an.loai(r['ma']) == 'dich_vu'}
