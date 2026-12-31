"""Phòng Media, nhận kết quả Claude viết: người dùng chép lệnh sang Claude rồi dán kết quả về. CRM không tự gọi AI ở màn này."""
from . import media_kb, media_lenh, media_mau
from . import media as M
from .core import Loi, one

VIEC = {'phan_tich': 'Phân tích mẫu', 'kich_ban': 'Viết kịch bản'}


def nhan(db, viec, ma, kq, uid):
    """Đưa kết quả vào đúng chỗ: kịch bản thành các bản mới, phân tích điền chỗ còn trống của mẫu."""
    if viec == 'phan_tich':
        return media_mau.ghi_phan_tich(db, ma, kq)
    v = one(db.execute('SELECT * FROM md_bai WHERE id=? AND bo=0', (ma,)))
    if not v or v['buoc'] > M.DKB:
        raise Loi('Video này không còn ở bước viết kịch bản nên chưa nhận kết quả')
    if v['buoc'] == M.DE:
        from . import media_bai
        v = media_bai.sang_kich_ban(db, v, uid)
    so = media_kb.tu_ket_qua(db, v, kq['ban'], uid)
    if not so:
        raise Loi('Video đã đủ số bản kịch bản. Xóa bớt bản nháp rồi làm lại')
    M.nk(db, v['id'], uid, f'Nhận {so} bản kịch bản từ Claude')
    return so


def dan(x, b):
    """{viec, id, chu}: người dùng chép lệnh sang Claude rồi dán kết quả về. Trả {luu_y, can_hoi}."""
    viec = M.khoa_trong(b.get('viec'), VIEC, 'Việc', rong=False)
    ma = (media_mau.lay_sua(x, b.get('id')) if viec == 'phan_tich' else M.lay_sua(x, b.get('id')))['id']
    chu = b.get('chu') if isinstance(b.get('chu'), str) else ''
    if not chu.strip():
        raise Loi('Dán nội dung Claude trả về vào ô')
    kq = media_lenh.doc_ai(viec, chu[:200_000])
    nhan(x.db, viec, ma, kq, x.user['id'])
    return {k: kq.get(k) or [] for k in ('luu_y', 'can_hoi')}
