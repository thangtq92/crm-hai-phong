"""Mô hình kinh doanh của khách thuê và bộ tính năng hợp với từng mô hình, từng lĩnh vực. CHỈ để gợi ý lúc chọn gói:
không tự bật gì cho khách, không đổi gói, không đổi giá. Khóa tính năng lấy ở tinh_nang.py, khóa lĩnh vực ở linh_vuc.py."""
from . import linh_vuc, tinh_nang

# khóa: (tên, mô tả, {tính năng: vì sao cần})
DS = {
    'online': ('Bán online, chốt qua điện thoại', 'Chạy quảng cáo, nhân viên gọi chốt đơn, giao tận nơi',
               {'bao-cao': 'Biết nguồn nào, ai ra đơn', 'cham-lai': 'Gọi lại khách cũ để có đơn thêm', 'marketing': 'Theo chi phí quảng cáo và lịch đăng', 'ban-do': 'Thấy tỉnh nào hoàn nhiều', 'cham-diem': 'Nâng kỹ năng gọi của nhân viên', 'kiem-so': 'Bắt đơn sót, số lệch'}),
    'cua_hang': ('Cửa hàng tại chỗ', 'Một điểm bán, khách tới tận nơi',
                 {'bao-cao': 'Doanh số từng ngày', 'cham-lai': 'Mời khách quen quay lại', 'cham-cong': 'Chấm công theo ca'}),
    'chuoi': ('Chuỗi cửa hàng', 'Nhiều điểm bán, nhiều quản lý',
              {'bao-cao': 'So các điểm bán', 'cham-lai': 'Giữ khách quen', 'kiem-so': 'Bắt số lệch giữa các điểm', 'chat': 'Báo việc nhanh giữa các điểm', 'muc-tieu': 'Giao chỉ tiêu từng điểm', 'cham-cong': 'Chấm công theo ca', 'luong': 'Tính lương từ bảng công'}),
    'ban_si': ('Bán sỉ, đại lý', 'Ít khách, đơn lớn, mua lặp lại',
               {'bao-cao': 'Doanh số từng đại lý', 'cham-lai': 'Nhắc đại lý nhập tiếp', 'ban-do': 'Thấy vùng còn trống', 'muc-tieu': 'Giao chỉ tiêu theo vùng'}),
    'dich_vu': ('Dịch vụ theo lịch hẹn', 'Bán gói, buổi, khóa, khách quay lại nhiều lần',
                {'bao-cao': 'Gói nào bán chạy', 'cham-lai': 'Nhắc lịch, mời gói tiếp theo', 'chat': 'Báo lịch cho nhau', 'cham-cong': 'Xếp ca, chấm công'}),
    'da_kenh': ('Vừa cửa hàng vừa online', 'Bán tại chỗ, bán qua mạng, có đội riêng',
                {'bao-cao': 'So các kênh bán', 'cham-lai': 'Gọi lại khách cũ', 'marketing': 'Theo chi phí quảng cáo và lịch đăng', 'ban-do': 'Thấy tỉnh nào hoàn nhiều', 'kiem-so': 'Bắt đơn sót giữa các kênh', 'chat': 'Báo việc giữa các đội', 'muc-tieu': 'Giao chỉ tiêu từng đội', 'cham-cong': 'Chấm công theo ca'}),
}
# Lĩnh vực cần thêm gì ngoài mô hình
THEM = {
    'thoi_trang': {'media': 'Video mặc thử, phối đồ'}, 'my_pham': {'media': 'Video hướng dẫn dùng', 'cham-diem': 'Tư vấn đúng loại da, tóc'},
    'thuc_pham': {'cham-lai': 'Hàng dùng hết phải mua tiếp'}, 'me_be': {'cham-lai': 'Tã, sữa mua đều hằng tháng'}, 'suc_khoe': {'cham-diem': 'Soát lời tư vấn, tránh nói quá'},
    'lam_dep': {'cham-lai': 'Nhắc lịch buổi tới'}, 'dao_tao': {'cham-diem': 'Nâng kỹ năng tư vấn khóa học'}, 'noi_that': {'ban-do': 'Hàng cồng kềnh, xem nơi giao hay hoàn'},
    'may_tinh': {'kiem-so': 'Hàng giá trị cao, soát số kỹ'}, 'xe': {'cham-lai': 'Nhắc bảo dưỡng, thay phụ tùng'}, 'may_moc': {'muc-tieu': 'Đơn dài ngày, theo từng bước'},
}


def goi_y(lv='', mh=''):
    """{tính năng: vì sao} theo mô hình rồi thêm phần của lĩnh vực, đúng thứ tự khai ở tinh_nang.py."""
    co = {**THEM.get(lv, {}), **(DS[mh][2] if mh in DS else {})}
    return {k: co[k] for k in tinh_nang.sach(list(co))}


def cho_man():
    return [{'k': k, 'ten': v[0], 'mo_ta': v[1], 'can': v[2]} for k, v in DS.items()]


def linh_vuc_cho_man():
    return [i | {'can': THEM.get(i['k'], {})} for i in linh_vuc.cho_man()]
