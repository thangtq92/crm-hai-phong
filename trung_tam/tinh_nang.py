"""Danh sách tính năng bán theo gói, một nơi duy nhất. Bàn điều hành dùng để bày bảng gói, bản của khách dùng để ẩn màn và chặn API.
Chỉ khai phần tách ra được trọn vẹn: tắt đi thì các màn còn lại vẫn chạy đủ. Khách, đơn, việc, lịch, sản phẩm, cài đặt, nhập và tải dữ liệu luôn có.
Thêm tính năng: thêm một dòng vào DS. Gói cũ không có khóa mới thì coi là chưa mua, trừ gói chưa từng chỉnh."""
import re

# khóa: (nhóm, tên, mô tả, màn trong dự án, màn ở Trung tâm, đường API, tính năng phải có kèm)
DS = {
    'bao-cao': ('Bán hàng', 'Báo cáo chi tiết', 'Doanh số, khách, sản phẩm, nhân viên theo kỳ', ('bao-cao',), (), ('/api/bao_cao',), ''),
    'cham-lai': ('Bán hàng', 'Chăm lại khách cũ', 'Khách mua lại theo tháng, hiệu quả chăm lại, chia khách cũ', ('cham-lai', 'cham-lai-khach-hang', 'chia-khach'), (), ('/api/cham_lai', '/api/cham_lai_khach_hang', '/api/chia_khach'), ''),
    'marketing': ('Bán hàng', 'Marketing', 'Nghiên cứu thị trường, lịch nội dung, chi phí quảng cáo', ('mkt-nghien-cuu', 'mkt-noi-dung', 'mkt-quang-cao'), (), ('/api/mkt',), ''),
    'media': ('Bán hàng', 'Phòng Media', 'Kho video mẫu, đề bài, kịch bản, kế hoạch và hàng đợi làm video', ('phong-media',), (), ('/api/media',), ''),
    'ban-do': ('Bán hàng', 'Bản đồ giao hàng', 'Đơn, doanh số, tỷ lệ hoàn từng tỉnh', ('ban-do',), ('ban-do',), ('/api/ban_do', '/tt/api/ban-do'), ''),
    'cham-diem': ('Bán hàng', 'Chấm điểm cuộc gọi', 'Chấm và luyện kỹ năng gọi cho từng người', ('cham-diem',), (), ('/api/diem',), ''),
    'kiem-so': ('Bán hàng', 'Kiểm tra dữ liệu', 'Tự tìm số bất thường, việc còn sót', ('kiem-so',), ('kiem-so',), ('/api/kiem_so', '/tt/api/kiem-so'), ''),
    'chat': ('Làm việc nhóm', 'Chat nội bộ', 'Nhắn riêng, nhóm, giao việc trong chat', ('chat-nb',), ('chat-nb',), ('/tt/api/tc',), ''),
    'muc-tieu': ('Làm việc nhóm', 'Mục tiêu và giao việc', 'Mục tiêu quý, giao việc, theo dõi hạn', (), ('muc-tieu',), ('/tt/api/muc-tieu', '/tt/api/viec'), ''),
    'van-phong': ('Làm việc nhóm', 'Văn phòng', 'Nhìn từng phòng, từng người đang làm gì', (), ('van-phong',), ('/tt/api/van-phong',), ''),
    'cham-cong': ('Nhân sự', 'Chấm công, đơn từ', 'Ca làm, chấm công, nghỉ phép, bảng công', (), ('cham-cong', 'don-tu', 'bang-cong', 'xep-ca', 'thu-hang'),
                  ('/tt/api/ns/cong', '/tt/api/ns/don', '/tt/api/ns/bang', '/tt/api/ns/dd', '/tt/api/ns/phep', '/tt/api/ns/le', '/tt/api/ns/kd', '/tt/api/ns/xep-ca', '/tt/api/ns/ngoai-gio', '/tt/api/ns/diem'), ''),
    'luong': ('Nhân sự', 'Bảng lương', 'Tính, duyệt, gửi phiếu lương', (), ('bang-luong', 'phieu-luong'), ('/tt/api/ns/luong',), 'cham-cong'),
}
MOI = tuple(DS)
_DU_AN = re.compile(r'/[a-z][a-z0-9-]{1,30}(/api/.*)')


def sach(ds):
    """Danh sách khóa đã lọc, đúng thứ tự khai; thiếu phần phải có kèm thì bỏ luôn."""
    co = {k for k in ds if isinstance(k, str) and k in DS} if isinstance(ds, (list, tuple, set)) else set()
    return [k for k in DS if k in co and (not DS[k][6] or DS[k][6] in co)]


def tron(goi, rieng):
    """Tính năng thật sự được dùng: theo gói, rồi áp phần chỉnh riêng {khóa: True | False} của khách."""
    co = set(sach(goi))
    for k, v in (rieng or {}).items():
        (co.add if v else co.discard)(k)
    return sach(co)


def man_tat(co):
    """(màn tắt trong dự án, màn tắt ở Trung tâm) khi khách chỉ có các tính năng co."""
    thieu = [v for k, v in DS.items() if k not in co]
    return {m for v in thieu for m in v[3]}, {m for v in thieu for m in v[4]}


def cua(d):
    """Đường API này thuộc tính năng nào, None nếu thuộc phần luôn có. d: '/tt/api/...' hoặc '/<mã dự án>/api/...'."""
    if not d.startswith('/tt/'):
        m = _DU_AN.fullmatch(d)
        if not m:
            return None
        d = m[1]
    return next((k for k, v in DS.items() if any(d == p or d.startswith(p + '/') for p in v[5])), None)


def cho_man():
    return [{'k': k, 'nhom': v[0], 'ten': v[1], 'mo_ta': v[2], 'can': v[6]} for k, v in DS.items()]
