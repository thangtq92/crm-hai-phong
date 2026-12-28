"""Hàng mẫu theo lĩnh vực: tên và giá bịa để dữ liệu mẫu của dự án nói đúng ngành. Lõi tự gắn chữ "(mẫu)" sau tên và dọn sạch khi bấm Xóa dữ liệu mẫu.
Lĩnh vực không có ở đây thì lõi dùng năm món chung. Tối đa 9 món mỗi lĩnh vực."""

DS = {
    'may_tinh': (('Laptop văn phòng 14 inch', 12_900_000), ('Màn hình 24 inch', 2_890_000), ('Bàn phím không dây', 590_000), ('Ổ cứng di động 1TB', 1_450_000), ('Camera trong nhà', 690_000)),
    'thoi_trang': (('Áo thun cotton', 199_000), ('Quần jean ống đứng', 420_000), ('Váy hoa dáng dài', 480_000), ('Áo khoác gió', 550_000), ('Túi đeo chéo', 350_000)),
    'my_pham': (('Sữa rửa mặt dịu nhẹ', 185_000), ('Kem dưỡng ẩm', 320_000), ('Kem chống nắng', 290_000), ('Dầu gội thảo mộc', 240_000), ('Nước hoa mini', 390_000)),
    'thuc_pham': (('Trà sen hộp 100g', 180_000), ('Cà phê rang xay 500g', 165_000), ('Hạt điều rang muối', 145_000), ('Mật ong rừng', 260_000), ('Hộp quà đặc sản', 550_000)),
    'noi_that': (('Bàn ăn gỗ 4 ghế', 5_900_000), ('Kệ sách 5 tầng', 1_250_000), ('Đèn bàn', 380_000), ('Bộ nồi inox', 1_150_000), ('Ghế làm việc', 1_690_000)),
    'me_be': (('Tã dán size M', 285_000), ('Sữa bột số 1', 460_000), ('Bộ đồ sơ sinh', 220_000), ('Đồ chơi xếp hình', 190_000), ('Xe đẩy gấp gọn', 1_490_000)),
    'suc_khoe': (('Máy đo huyết áp', 890_000), ('Viên bổ sung vitamin C', 210_000), ('Nhiệt kế điện tử', 350_000), ('Đai lưng', 420_000), ('Gối ngủ định hình', 590_000)),
    'lam_dep': (('Gói chăm da 5 buổi', 1_750_000), ('Gội đầu dưỡng sinh', 180_000), ('Gói móng 3 lần', 450_000), ('Massage vai gáy', 350_000), ('Gói phục hồi tóc', 1_200_000)),
    'dao_tao': (('Khóa tiếng Anh giao tiếp', 3_900_000), ('Lớp kỹ năng bán hàng', 1_900_000), ('Khóa tin học văn phòng', 1_200_000), ('Buổi học thử', 99_000), ('Bộ tài liệu tự học', 250_000)),
    'xe': (('Xe điện đi phố', 16_900_000), ('Mũ bảo hiểm', 420_000), ('Lốp xe máy', 380_000), ('Ắc quy khô', 590_000), ('Camera hành trình', 1_390_000)),
    'may_moc': (('Máy khoan bàn', 4_600_000), ('Máy nén khí 50 lít', 6_200_000), ('Xe nâng tay 2 tấn', 5_400_000), ('Máy cắt sắt', 2_300_000), ('Bộ dụng cụ xưởng', 1_850_000)),
}


def cua(k):
    return [{'ten': t, 'gia': g} for t, g in DS.get(k, ())]
