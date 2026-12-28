"""Khung sẵn theo lĩnh vực: tạo dự án chỉ cần tên và lĩnh vực là dùng được ngay. Phần không ghi ở đây lấy từ khung chung du_an/_mau.
Mọi thứ sửa lại được ở Thiết lập dự án. Thêm lĩnh vực: thêm một dòng vào DS."""

# khóa: (tên, ví dụ, đơn vị, biến thể, ô hồ sơ khách [(tên, kiểu, lựa chọn)], lý do chưa mua thêm, {mốc sau mua: việc} hoặc None để theo khung chung)
DS = {
    'may_tinh': ('Máy tính, điện tử', 'Laptop, linh kiện, điện thoại, camera', 'sản phẩm', [],
                 [('Nhu cầu dùng', 'chon', ['Văn phòng', 'Học tập', 'Chơi game', 'Đồ họa, dựng phim', 'Bán hàng', 'Khác']), ('Ngân sách', 'chu', None), ('Máy đang dùng', 'chu', None), ('Hạn bảo hành', 'ngay', None)],
                 ['Chờ so cấu hình', 'Muốn trả góp'], {0: 'Hướng dẫn cài đặt', 7: 'Hỏi máy chạy ổn không', 30: 'Nhắc quyền bảo hành', 180: 'Mời vệ sinh, nâng cấp', 365: 'Hỏi nhu cầu đổi máy'}),
    'thoi_trang': ('Thời trang', 'Quần áo, giày dép, túi, phụ kiện', 'sản phẩm', ['mau_sac', 'size'],
                   [('Chiều cao (cm)', 'so', None), ('Cân nặng (kg)', 'so', None), ('Kiểu hay mặc', 'chu', None), ('Ngày sinh', 'ngay', None)], ['Chưa rõ size', 'Chưa ưng màu'],
                   {0: 'Báo đơn, dặn cách giặt', 3: 'Hỏi vừa size không', 15: 'Gợi ý phối thêm', 45: 'Báo mẫu mới'}),
    'my_pham': ('Mỹ phẩm, chăm sóc cơ thể', 'Da, tóc, nước hoa, trang điểm', 'sản phẩm', [],
                [('Loại da, loại tóc', 'chu', None), ('Vấn đề quan tâm', 'chu', None), ('Đang dùng loại', 'chu', None), ('Từng bị kích ứng', 'co', None)], ['Sợ không hợp'],
                {0: 'Hướng dẫn dùng', 7: 'Hỏi trải nghiệm tuần đầu', 25: 'Hỏi lượng còn', 40: 'Mời mua tiếp'}),
    'thuc_pham': ('Thực phẩm, đồ uống', 'Đặc sản, trà, cà phê, đồ ăn vặt', 'phần', [],
                  [('Mua cho ai', 'chon', ['Gia đình', 'Làm quà', 'Cửa hàng', 'Khác']), ('Khẩu vị', 'chu', None), ('Cần tránh', 'chu', None)], ['Hỏi hạn dùng'],
                  {0: 'Dặn cách bảo quản', 3: 'Hỏi có ngon không', 15: 'Hỏi lượng còn', 30: 'Mời mua tiếp'}),
    'noi_that': ('Nội thất, gia dụng', 'Bàn ghế, đồ bếp, đồ điện gia dụng', 'sản phẩm', ['mau_sac'],
                 [('Dùng cho phòng', 'chu', None), ('Kích thước cần', 'chu', None), ('Ngày cần giao', 'ngay', None)], ['Chờ đo lại nhà', 'Lo phí lắp đặt'],
                 {0: 'Hẹn giao, lắp đặt', 3: 'Hỏi dùng ổn không', 30: 'Nhắc quyền bảo hành', 90: 'Gợi ý món đi cùng'}),
    'me_be': ('Mẹ và bé', 'Tã, sữa, đồ chơi, quần áo trẻ em', 'sản phẩm', ['size'],
              [('Ngày sinh của bé', 'ngay', None), ('Cân nặng của bé (kg)', 'so', None), ('Đang dùng loại', 'chu', None)], ['Sợ bé không hợp'],
              {0: 'Hướng dẫn dùng', 7: 'Hỏi bé dùng hợp không', 20: 'Hỏi lượng còn', 30: 'Mời mua tiếp'}),
    'khac': ('Lĩnh vực khác', 'Khung chung, thêm ô thông tin sau', 'sản phẩm', [], [], [], None),
}


def cho_man():
    return [{'k': k, 'ten': v[0], 'mo_ta': v[1]} for k, v in DS.items()]


def ap(khung, k):
    """Khung chung (dạng màn hình dùng) đổi theo lĩnh vực k. Lĩnh vực lạ thì giữ khung chung."""
    ten, _, don_vi, bien_the, truong, ly_do, sau = DS.get(k) or DS['khac']
    kq = {**khung, 'don_vi': don_vi, 'bien_the': bien_the, 'san_pham': [], 'combo': [], 'mo_ta': '' if k not in DS or k == 'khac' else ten, 'ly_do': [*ly_do, *khung['ly_do']],
          'truong': [{'ten': t, 'kieu': kieu, 'nhap': i < 2, 'loc': kieu == 'chon', 'lua_chon': [{'ten': c} for c in lc or []]} for i, (t, kieu, lc) in enumerate(truong)]}
    if sau:
        kq['moc_cskh'] = [{'n': n, 'ten': t} for n, t in sau.items()]
    return kq
