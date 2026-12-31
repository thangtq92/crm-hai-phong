"""Quyền và vai trò có sẵn của dự án Dịch vụ (du_an.json: "loai": "dich_vu"). quyen.py dùng thay cho bộ của bán lẻ; cách tính, lưu, chỉnh vẫn ở quyen.py."""
from . import nhan

NHOM = [
    ('Màn hình', [
        ('dashboard', 'Tổng quan', 'Không xem cả dự án thì chỉ thấy phần được giao'), ('ke-hoach', 'Kế hoạch và hạng mục', ''),
        ('cho-duyet', 'Chờ duyệt', ''), ('phoi-hop', 'Phối hợp hai bên', 'Yêu cầu của khách, việc đang chờ bên nào. Không xem cả dự án thì chỉ thấy phần của mình'), ('ho-so-da', 'Hồ sơ dự án', 'Master Context, gói sản phẩm, kênh, mục tiêu'), ('nguon-luc', 'Nguồn lực', 'Năng lực từng người hai bên, đơn vị thuê ngoài. Cần quyền xem cả dự án'), ('skill', 'Skill dự án', 'Cách làm dùng lại, soạn lệnh cho AI'), ('hop-dong', 'Hợp đồng', 'Hợp đồng, phụ lục, điều khoản, cam kết từng kỳ. Cần quyền xem cả dự án'), ('chien-dich', 'Chiến dịch', 'Ngân sách chỉ người lập kế hoạch thấy'), ('lich-noi-dung', 'Lịch nội dung', 'Bài đăng theo kênh. Không xem cả dự án thì chỉ thấy bài của mình'),
        ('kpi', 'Chỉ số', 'Mục tiêu và kết quả từng tháng'), ('rui-ro', 'Rủi ro và vấn đề', ''), ('cuoc-hop', 'Cuộc họp', 'Biên bản cả dự án, cần quyền xem mọi hạng mục'), ('tri-thuc', 'Kho tri thức', 'Tài liệu, sổ số liệu, câu cấm'), ('phong-media', 'Phòng Media', 'Kho mẫu, đề bài, kịch bản video')]),
    ('Phạm vi', [
        ('xem_het', 'Xem cả dự án', 'Tắt thì chỉ thấy phần mình làm, mình duyệt'),
        ('ghi', 'Thêm và sửa dữ liệu', 'Tắt thì chỉ xem, không lưu được gì')]),
    ('Hạng mục', [
        ('hm_giao', 'Lập kế hoạch, giao người làm', 'Thêm, sửa giai đoạn, hạng mục, chiến dịch, chỉ số, biên bản họp. Thấy ngân sách'),
        ('hm_duyet', f'Duyệt phía {nhan.TEN}', 'Không tự duyệt phần mình làm'),
        ('hm_khach', 'Ghi kết quả khách duyệt', 'Phải có tên người duyệt phía khách và bằng chứng'),
        ('dt_moi', 'Quản lý người phía khách', 'Thêm người, chọn vai, chia hạng mục, tài liệu cho khách xem')]),
    ('Hợp đồng', [
        ('hd_sua', 'Thêm, sửa hợp đồng', 'Hợp đồng, phụ lục, điều khoản, ghi khối lượng đã giao'),
        ('hd_tien', 'Xem giá trị, đợt thanh toán', 'Tắt thì màn Hợp đồng không có con số tiền nào')]),
    ('Hồ sơ và nguồn lực', [
        ('hs_sua', 'Sửa hồ sơ dự án, skill', 'Ghi đề xuất cho Master Context, gói, kênh, mục tiêu, skill'),
        ('hs_chot', 'Chốt hồ sơ dự án', 'Mục đã chốt là sự thật chung cho cả đội và cho AI'),
        ('nl_sua', 'Đánh giá năng lực, đơn vị thuê ngoài', '')]),
    ('Phòng Media', [('media_ghi', 'Thêm mẫu, đề bài, kịch bản video', 'Sửa video mình tạo hoặc được giao'), ('media_duyet', 'Duyệt kịch bản, duyệt chi video', 'Sửa được mọi video')]),
    ('Kho tri thức', [('tri_sua', 'Thêm, sửa kho tri thức', '')]),
    ('Cài đặt', [
        ('cd_nhan_vien', 'Nhân viên', 'Không sửa được tài khoản quản lý'), ('cd_du_lieu', 'Sao lưu, dữ liệu mẫu', ''),
        ('cd_tien', 'Đặt trần tiền AI', 'Trần và giá tính tiền của Trợ lý chuyên môn. Ban đầu chỉ Chủ hệ thống có'), ('cd_nhat_ky', 'Nhật ký', '')]),
]
CAN = {'media_ghi': ['phong-media', 'ghi'], 'media_duyet': ['phong-media', 'ghi'], 'cuoc-hop': ['xem_het'], 'hop-dong': ['xem_het'], 'nguon-luc': ['xem_het'], 'hs_sua': ['ho-so-da', 'ghi'], 'hs_chot': ['ho-so-da', 'hs_sua', 'ghi'], 'nl_sua': ['nguon-luc', 'xem_het', 'ghi'], 'hd_sua': ['hop-dong', 'xem_het', 'ghi'], 'hd_tien': ['hop-dong', 'xem_het'], 'dt_moi': ['phoi-hop', 'xem_het', 'ghi'], 'hm_giao': ['ke-hoach', 'xem_het', 'ghi'], 'hm_duyet': ['cho-duyet', 'xem_het', 'ghi'], 'hm_khach': ['cho-duyet', 'xem_het', 'ghi'], 'tri_sua': ['tri-thuc', 'ghi'],
       'cd_nhan_vien': ['ghi'], 'cd_du_lieu': ['ghi'], 'cd_tien': ['cd_du_lieu', 'ghi']}
MKT = ['chien-dich', 'lich-noi-dung', 'kpi', 'rui-ro']  # màn marketing thêm ngày 28/12
CO_SAN = {
    'quanly': ('Quản lý dự án', 'Toàn quyền, gồm phân quyền', [k for _, ds in NHOM for k, _, _ in ds if k != 'cd_tien']),
    'pho_ql': ('Người duyệt', 'Lập kế hoạch, duyệt, ghi kết quả khách duyệt', ['dashboard', 'ke-hoach', 'cho-duyet', 'phoi-hop', 'ho-so-da', 'skill', 'hop-dong', *MKT, 'cuoc-hop', 'tri-thuc', 'xem_het', 'ghi', 'hm_giao', 'hm_duyet', 'hm_khach', 'tri_sua']),
    'cmo': ('CMO, giám đốc marketing', 'Quyết hướng, duyệt cuối phía mình, giữ chỉ số và cam kết hợp đồng', ['dashboard', 'ke-hoach', 'cho-duyet', 'phoi-hop', 'ho-so-da', 'nguon-luc', 'skill', 'hop-dong', *MKT, 'cuoc-hop', 'tri-thuc', 'xem_het', 'ghi', 'hm_giao', 'hm_duyet', 'hm_khach', 'hd_sua', 'hs_sua', 'hs_chot', 'nl_sua', 'tri_sua']),
    'truong_nhom': ('Trưởng nhóm chuyên môn', 'Chia việc trong nhóm, duyệt chất lượng trước khi gửi khách', ['dashboard', 'ke-hoach', 'cho-duyet', 'phoi-hop', 'ho-so-da', 'nguon-luc', 'skill', *MKT, 'cuoc-hop', 'tri-thuc', 'xem_het', 'ghi', 'hm_giao', 'hm_duyet', 'hs_sua', 'nl_sua', 'tri_sua']),
    'dieu_phoi': ('Điều phối dự án', 'Giữ tiến độ, nhận yêu cầu, làm việc với đầu mối của khách. Không duyệt chuyên môn', ['dashboard', 'ke-hoach', 'cho-duyet', 'phoi-hop', 'ho-so-da', 'nguon-luc', 'skill', 'hop-dong', *MKT, 'cuoc-hop', 'tri-thuc', 'xem_het', 'ghi', 'hm_giao', 'hm_khach', 'dt_moi', 'hs_sua']),
    'nv': ('Nhân viên làm', 'Chỉ thấy phần được giao, gửi duyệt', ['dashboard', 'ke-hoach', 'cho-duyet', 'phoi-hop', 'ho-so-da', 'skill', *MKT, 'tri-thuc', 'ghi']),
    'ke_toan': ('Kế toán', 'Xem tiến độ, không sửa', ['dashboard', 'ke-hoach', 'hop-dong', 'chien-dich', 'kpi', 'xem_het', 'hd_tien']),
}
# API lõi mà dự án Dịch vụ dùng. Đường khác (khách, đơn, báo cáo bán hàng...) không được đăng ký, xem core.route
DUONG = ('/api/dv/', '/api/me', '/api/setup', '/api/login', '/api/logout', '/api/password', '/api/tuy_chon', '/api/anh', '/api/nhan_vien', '/api/vai_tro', '/api/nhat_ky', '/api/sao_luu',
         '/api/nhip', '/api/viec/dem', '/api/mau/', '/api/media', '/api/nhan_dien')


def duoc_mo(duong):
    return any(duong == d or duong.startswith(d if d.endswith('/') else d + '/') for d in DUONG) or duong == '/api/meta'


def them_vai(db):
    """Một lần duy nhất: thêm ba vai trò mới vào dự án đã có từ trước. Không gán cho ai, không đụng vai trò đang dùng."""
    import json
    if not db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_dv_vai_hai_ben','1')").rowcount:
        return
    ten = {t[0].strip().lower() for t in db.execute('SELECT ten FROM vai_tro')}
    for k in ('cmo', 'truong_nhom', 'dieu_phoi'):
        t, m, q = CO_SAN[k]
        if not db.execute('SELECT 1 FROM vai_tro WHERE id=?', (k,)).fetchone():
            db.execute('INSERT INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES(?,?,?,?,(SELECT COALESCE(MAX(thu_tu),0)+1 FROM vai_tro))', (k, t + (' (có sẵn)' if t.lower() in ten else ''), m, json.dumps(q)))
