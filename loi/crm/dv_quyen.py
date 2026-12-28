"""Quyền và vai trò có sẵn của dự án Dịch vụ (du_an.json: "loai": "dich_vu"). quyen.py dùng thay cho bộ của bán lẻ; cách tính, lưu, chỉnh vẫn ở quyen.py."""
from . import nhan

NHOM = [
    ('Màn hình', [
        ('dashboard', 'Tổng quan', 'Không xem cả dự án thì chỉ thấy phần được giao'), ('ke-hoach', 'Kế hoạch và hạng mục', ''),
        ('cho-duyet', 'Chờ duyệt', ''), ('chien-dich', 'Chiến dịch', 'Ngân sách chỉ người lập kế hoạch thấy'), ('lich-noi-dung', 'Lịch nội dung', 'Bài đăng theo kênh. Không xem cả dự án thì chỉ thấy bài của mình'),
        ('kpi', 'Chỉ số', 'Mục tiêu và kết quả từng tháng'), ('rui-ro', 'Rủi ro và vấn đề', ''), ('cuoc-hop', 'Cuộc họp', 'Biên bản cả dự án, cần quyền xem mọi hạng mục'), ('tri-thuc', 'Kho tri thức', 'Tài liệu, sổ số liệu, câu cấm'), ('phong-media', 'Phòng Media', 'Kho mẫu, đề bài, kịch bản video')]),
    ('Phạm vi', [
        ('xem_het', 'Xem cả dự án', 'Tắt thì chỉ thấy phần mình làm, mình duyệt'),
        ('ghi', 'Thêm và sửa dữ liệu', 'Tắt thì chỉ xem, không lưu được gì')]),
    ('Hạng mục', [
        ('hm_giao', 'Lập kế hoạch, giao người làm', 'Thêm, sửa giai đoạn, hạng mục, chiến dịch, chỉ số, biên bản họp. Thấy ngân sách'),
        ('hm_duyet', f'Duyệt phía {nhan.TEN}', 'Không tự duyệt phần mình làm'),
        ('hm_khach', 'Ghi kết quả khách duyệt', 'Phải có tên người duyệt phía khách và bằng chứng')]),
    ('Phòng Media', [('media_ghi', 'Thêm mẫu, đề bài, kịch bản video', 'Sửa video mình tạo hoặc được giao'), ('media_duyet', 'Duyệt kịch bản, duyệt chi video', 'Sửa được mọi video')]),
    ('Kho tri thức', [('tri_sua', 'Thêm, sửa kho tri thức', '')]),
    ('Cài đặt', [
        ('cd_nhan_vien', 'Nhân viên', 'Không sửa được tài khoản quản lý'), ('cd_du_lieu', 'Sao lưu, dữ liệu mẫu', ''), ('cd_nhat_ky', 'Nhật ký', '')]),
]
CAN = {'media_ghi': ['phong-media', 'ghi'], 'media_duyet': ['phong-media', 'ghi'], 'cuoc-hop': ['xem_het'], 'hm_giao': ['ke-hoach', 'xem_het', 'ghi'], 'hm_duyet': ['cho-duyet', 'xem_het', 'ghi'], 'hm_khach': ['cho-duyet', 'xem_het', 'ghi'], 'tri_sua': ['tri-thuc', 'ghi'],
       'cd_nhan_vien': ['ghi'], 'cd_du_lieu': ['ghi']}
MKT = ['chien-dich', 'lich-noi-dung', 'kpi', 'rui-ro']  # màn marketing thêm ngày 28/12
CO_SAN = {
    'quanly': ('Quản lý dự án', 'Toàn quyền, gồm phân quyền', [k for _, ds in NHOM for k, _, _ in ds]),
    'pho_ql': ('Người duyệt', 'Lập kế hoạch, duyệt, ghi kết quả khách duyệt', ['dashboard', 'ke-hoach', 'cho-duyet', *MKT, 'cuoc-hop', 'tri-thuc', 'xem_het', 'ghi', 'hm_giao', 'hm_duyet', 'hm_khach', 'tri_sua']),
    'nv': ('Nhân viên làm', 'Chỉ thấy phần được giao, gửi duyệt', ['dashboard', 'ke-hoach', 'cho-duyet', *MKT, 'tri-thuc', 'ghi']),
    'ke_toan': ('Kế toán', 'Xem tiến độ, không sửa', ['dashboard', 'ke-hoach', 'chien-dich', 'kpi', 'xem_het']),
}
# API lõi mà dự án Dịch vụ dùng. Đường khác (khách, đơn, báo cáo bán hàng...) không được đăng ký, xem core.route
DUONG = ('/api/dv/', '/api/me', '/api/setup', '/api/login', '/api/logout', '/api/password', '/api/tuy_chon', '/api/anh', '/api/nhan_vien', '/api/vai_tro', '/api/nhat_ky', '/api/sao_luu',
         '/api/nhip', '/api/viec/dem', '/api/mau/', '/api/media')


def duoc_mo(duong):
    return any(duong == d or duong.startswith(d if d.endswith('/') else d + '/') for d in DUONG) or duong == '/api/meta'
