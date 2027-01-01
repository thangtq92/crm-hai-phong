"""Tên người của 58 nhân sự AI, mỗi mã agent một tên. Chủ dự án yêu cầu 01/01/2027. Chỉ là dữ liệu.

Tên gọi (chữ cuối) không trùng nhau kể cả khi bỏ dấu, nam nữ theo đúng gương mặt img/dt-<mã>.svg. Thêm vai mới thì thêm tên ở đây, phép kiểm ten_ai_kiem.py bắt thiếu, trùng.
Trên màn luôn đi kèm vai hoặc nhãn AI, để không ai nhầm với nhân viên. Trùng họ tên với một nhân viên đang làm thì nv_ai.them_tk tự ghi thêm vai vào sau tên.
Đổi tên, đổi vai xong thì chạy LENH_XUAT, để ô giao việc ở các dự án khớp theo."""

LENH_XUAT = 'trung_tam/xuat_nhan_su_ai.py'  # tệp chạy riêng sau khi đổi tên, đổi vai

HO_TEN = {
    # Phòng Công nghệ
    'truong': 'Nguyễn Hoàng Minh', 'pho-xay-dung': 'Trần Gia Khang', 'pho-chat-luong': 'Lê Thanh Mai', 'dieu-phoi': 'Phạm Ngọc Lan', 'phan-tich-nghiep-vu': 'Vũ Thu Hương',
    'trai-nghiem': 'Đặng Hữu Phúc', 'kien-truc': 'Bùi Anh Đức', 'thiet-ke': 'Hoàng Bảo Ngân', 'lap-trinh-may': 'Đỗ Thành Long', 'lap-trinh-man': 'Ngô Phương Thảo',
    'kiem-thu': 'Phan Trung Kiên', 'bao-mat': 'Dương Tường Vy', 'dua-len': 'Hồ Quốc Việt', 'so-cuu': 'Phùng Quang Sơn', 'canh-han-muc': 'Chu Mỹ Hạnh',
    # Phòng Marketing
    'mkt-truong': 'Lê Tuấn Dũng', 'mkt-nghien-cuu': 'Trần Cẩm Nhung', 'mkt-chien-luoc': 'Nguyễn Mạnh Cường', 'mkt-bien-tap': 'Vũ Hoài Nam', 'mkt-website': 'Phạm Như Quỳnh',
    'mkt-thiet-ke': 'Đặng Bảo Trâm', 'mkt-video': 'Hoàng Gia Huy', 'mkt-kiem-duyet': 'Bùi Đức Trung', 'mkt-cham-khach': 'Đỗ Kiều Diễm', 'mkt-quang-cao': 'Ngô Xuân Tùng', 'mkt-do-luong': 'Lý Tiến Đạt',
    'mkt-tiep-nhan': 'Lưu Hồng Vân', 'mkt-soan-tin': 'Tạ Minh Trí',
    # Phòng Media
    'media-truong': 'Trịnh Minh Châu', 'media-soi-kenh': 'Nguyễn Hà Phương', 'media-xay-kenh': 'Lê Anh Thư', 'media-bien-kich': 'Trần Nhật Lâm', 'media-dao-dien': 'Phạm Đăng Khôi', 'media-anh': 'Vũ Tố Uyên',
    'media-canh-ai': 'Đinh Gia Bảo', 'media-am-thanh': 'Hoàng Thế Vinh', 'media-dung-phim': 'Bùi Thúy Nga', 'media-kiem-hinh': 'Đỗ Kim Loan', 'media-dang-kenh': 'Ngô Đức Thịnh', 'media-qc-video': 'Dương Văn Toàn',
    'media-do-giu-chan': 'Hồ Khánh Duy', 'media-lam-anh': 'Đặng Trà My', 'media-lam-landing': 'Lý Hoàng Oanh', 'media-lam-bao-cao': 'Cao Văn Thành', 'media-lam-slide': 'Mai Ánh Tuyết',
    # Phòng Quảng cáo
    'qc-truong': 'Nguyễn Ngọc Bích', 'qc-chon-hang': 'Trần Kim Liên', 'qc-soi-mau': 'Lê Trúc Giang', 'qc-ke-hoach': 'Phạm Thu Hà', 'qc-cau-truc': 'Vũ Huy Hoàng', 'qc-mau': 'Đinh Nhật Phong', 'qc-gan-ma': 'Bùi Thái Bình',
    'qc-soat': 'Đỗ Trọng Nghĩa', 'qc-len-camp': 'Hoàng Yến Nhi', 'qc-truc-so': 'Phan Đăng Khoa', 'qc-tin-nhan': 'Ngô Việt Hùng', 'qc-lai-that': 'Đặng Quỳnh Hoa', 'qc-nhan-ban': 'Hồ Tấn Tài'}


def goi(ma):
    """Tên gọi ngắn cho chỗ hẹp: hai chữ cuối."""
    return ' '.join(HO_TEN[ma].split()[-2:])
