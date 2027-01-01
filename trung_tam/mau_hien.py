"""Dữ liệu mẫu CHỈ để hiện ở Trang của tôi khi phần đó chưa có số thật. Nằm sẵn trong mã, không ghi vào bảng khách, đơn, công, lương nào.
Mọi chỗ dùng đều gửi kèm mau=True để màn gắn nhãn. Chủ hệ thống xóa hết bằng một nút trong Cài đặt hệ thống (khóa mau_hien trong cai_dat_ht)."""
from . import cai_dat_ht
from .nen import Loi, nhat_ky, route

NGUOI = (('Mẫu: Thu Hà', 'nu', 'Phòng Sale'), ('Mẫu: Minh Quân', 'nam', 'Phòng Sale'), ('Mẫu: Ngọc Lan', 'nu', 'Phòng Chăm sóc'), ('Mẫu: Đức Huy', 'nam', 'Phòng Marketing'), ('Mẫu: Bảo Trâm', 'nu', 'Phòng Sale'))
SO = {
    'sale': [dict(tien=t, don=d) for t, d in ((186_400_000, 214), (152_900_000, 181), (127_300_000, 156), (98_600_000, 119), (84_200_000, 103))],
    'ads': [dict(pt=p, don=d, moi_don=m) for p, d, m in ((14.2, 268, 121_000), (16.8, 203, 143_000), (18.5, 187, 158_000), (21.3, 142, 176_000), (23.9, 96, 199_000))],
    'cong': [dict(cong=c, gio=g) for c, g in ((24, 198), (24, 194), (23.5, 189), (23, 186), (23, 184))],
    'tra_loi': [dict(phut=p, luot=n) for p, n in ((1.4, 612), (2.1, 548), (2.8, 497), (3.6, 431), (4.2, 388))],
    'viec': [dict(pt=p, dung=d, tong=t) for p, d, t in ((98, 164, 167), (96, 151, 157), (94, 139, 148), (91, 126, 138), (89, 117, 131))],
}


def vinh_danh(mat):
    return [{'hang': i + 1, 'tk': None, 'ten': t, 'anh': '', 'gioi': g, 'phong': p} | so for i, ((t, g, p), so) in enumerate(zip(NGUOI, SO[mat]))]


def ca_nhan(cac_ngay):
    """Số của một ngày bán hàng bình thường, cho tài khoản chưa vào dự án nào."""
    tien = (6_200_000, 7_900_000, 5_400_000, 8_800_000, 9_600_000, 7_100_000, 8_450_000)
    return {'tien': tien[-1], 'don': 11, 'tien_truoc': tien[-2], 'khach': 14, 'khach_moi': 14, 'lien_he': 46, 'viec_nay': 18, 'qua_han': 2, 'xong': 27, 'lai': 3_200_000}, [[n, round(t / 770_000), t] for n, t in zip(cac_ngay, tien)]


@route('POST', '/tt/api/mau-hien', vai=('chu',))
def dat(x):
    """{hien: true|false}. Tắt = xóa hết dữ liệu mẫu khỏi Trang của tôi và bảng Vinh danh của mọi người."""
    hien = x.body.get('hien')
    if type(hien) is not bool:
        raise Loi('Lựa chọn chưa đúng')
    if bool(cai_dat_ht.lay()['mau_hien']) != hien:
        cai_dat_ht.dat('mau_hien', int(hien))
        nhat_ky(x.user['id'], cai_dat_ht.VIEC, 'Hiện lại dữ liệu mẫu ở Trang của tôi' if hien else 'Xóa hết dữ liệu mẫu ở Trang của tôi')
    return {'hien': hien}
