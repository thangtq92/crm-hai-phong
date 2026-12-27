"""Dữ liệu mẫu của An Cung để dùng thử, gọi qua Luat.mau. Mọi dòng mẫu nhận biết qua cột mau=1 của khách, nhân viên, phiếu chấm; xóa ở crm/api_mau.py.

Cách "chạy lại" từng khách theo thời gian nằm ở crm/mau_khach.py; ở đây chỉ có lời, ô tóc và danh sách khách của An Cung.
Trong tệp này "ago" = số ngày trước hôm nay (0 = hôm nay, số âm = sắp tới).
"""
import datetime as dt
import json
import random

from crm.api_diem import TOI_DA, xep_loai
from crm.core import MOC_FOLLOW, bay_gio, cai_dat, chen, cong_ngay, hom_nay
from crm.mau_bo import nhan_xet
from crm.mau_khach import Khach

from .du_lieu import CU

TEN_SP = {ma: ten for ma, ten, _, _ in CU}

MONG_MUON = {'rung': 'tóc bớt rụng, trông dày hơn', 'kho': 'tóc mềm, dễ chải, bớt gãy', 'bet': 'da đầu sạch thoáng, tóc bồng lâu hơn',
             'gau': 'da đầu bớt ngứa, dễ chịu hơn', 'viem': 'da đầu dịu nhẹ, bớt khó chịu', 'bac': 'tóc mềm mượt, khỏe đẹp tự nhiên'}
GIAI_PHAP = {'rung': 'Gội + xịt', 'kho': 'Gội + xả', 'bet': 'Gội đơn', 'gau': 'Gội đơn', 'viem': 'Gội đơn', 'bac': 'Bộ ba'}
LOI_FOLLOW = {1: 'Đã gửi thông tin sản phẩm và cách dùng qua Zalo', 3: 'Khách hỏi thêm về thành phần, đã giải đáp',
              7: 'Đã chia sẻ cách gội và sấy đúng, khách cảm ơn', 15: 'Khách vẫn quan tâm, đang dùng nốt chai cũ',
              30: 'Hỏi thăm lại, khách hẹn khi nào hết sẽ gọi'}
LOI_CSKH = {0: 'Đã hướng dẫn cách dùng, khách nắm được', 7: 'Khách dùng tuần đầu thấy hợp mùi, không khó chịu',
            15: 'Khách dùng đều 3 lần mỗi tuần, đã nhắc ủ xả 3 phút', 30: 'Khách hài lòng, còn khoảng nửa chai',
            45: 'Khách sắp hết, đang cân nhắc mua thêm', 90: 'Hỏi thăm, khách vẫn dùng đều'}


def doc_cd(db):
    """Cài đặt, kèm giá đang bán của ba sản phẩm."""
    return {**cai_dat(db), 'gia': {**{ma: gia for ma, _, _, gia in CU}, **{r[0]: r[1] for r in db.execute('SELECT ma,gia FROM san_pham')}}, 'ten': TEN_SP, 'ba': [ma for ma, *_ in CU]}


class Toc:
    """Phần riêng của khách An Cung: tình trạng tóc, ba sản phẩm gội, xả, xịt. Ghép trước lớp khách của lõi."""
    CAMP, O_DAU = {'Facebook Ads': 'Thảo mộc cung đình', 'TikTok': 'Video gội đầu thảo mộc'}, {'hair': '[]'}
    CON_LAI = 'Còn khoảng 1/3 chai'

    def da_khai(self):
        return self.c['hair'] != '[]'

    def co_xa(self):
        return any(d['status'] == 'Giao thành công' and any(x['ma'] == 'xa' for x in d.get('dong', ())) for d in self.don)

    def giai_phap(self):
        return GIAI_PHAP[self.gu[0]]

    def ke_mon(self, sp, dong):
        return '{} gội, {} xả, {} xịt'.format(*sp)

    def truoc_luu(self):
        if self.don and 'viem' in self.gu:
            self.c['scalp_ok'] = 1  # khách da đầu viêm chỉ được mua khi đã ổn định

    def khai_thac(self, ago):
        rd, toc = self.rd, self.gu
        self.luc(ago)
        self.c.update(
            hair=json.dumps(toc), hair_duration=rd.choice(['khoảng 3 tháng', 'khoảng 6 tháng', 'hơn 1 năm', '2 năm nay']),
            hair_level=rd.choice(['Nhẹ', 'Vừa', 'Nhiều']), wish=MONG_MUON[toc[0]], dye=rd.choice(['Không', 'Nhuộm 1 lần mỗi năm', 'Uốn từ năm ngoái']),
            wash_freq=rd.choice(['2 ngày một lần', '3 lần mỗi tuần', 'Hằng ngày']), drying=rd.choice(['Để khô tự nhiên', 'Sấy mát', 'Sấy nóng']),
            current_product=rd.choice(['dầu gội siêu thị', 'dầu gội bồ kết tự nấu', 'dầu gội mua ở tiệm tóc']),
            budget=rd.choice(['300.000 - 500.000đ', '500.000 - 1.000.000đ', 'Chưa nói rõ']))
        self.dat('Đã khai thác nhu cầu')


class K(Toc, Khach):
    """Khách dựng sẵn từng bước: mọi việc tới hạn đều làm đúng ngày."""

    def toi(self, ago, chua=0):
        """Làm các việc follow/cskh tới hạn trước ngày đó. chua = số việc cuối cố ý để quá hạn."""
        ds = sorted((v for v, _, _ in self.viec if v['kind'] in ('follow', 'cskh') and v['status'] == 'cho' and v['due'] < self.ngay(ago)),
                    key=lambda v: v['due'])
        for v in ds[:len(ds) - chua]:
            m, cskh = v['milestone'], v['kind'] == 'cskh'
            cach = (dt.date.fromisoformat(self.nay) - dt.date.fromisoformat(v['due'])).days
            self.luc(cach)
            if cskh and m == 45:
                self.den_ky()
            if m == 1:
                self.lien_he(v, 'Zalo', 'Đã gửi tin nhắn', LOI_FOLLOW[m])
            else:
                loi = (LOI_CSKH if cskh else LOI_FOLLOW)[m]
                self.lien_he(v, 'Gọi điện' if m in (0, 3, 30, 45) else 'Zalo', 'Đã nói chuyện', loi if self.co_xa() else loi.replace(', đã nhắc ủ xả 3 phút', ''))
            if cskh and m == 45:
                self.xong_ky()
            if cskh and self.c['status'] == 'Giao hàng thành công':
                self.dat('Đang CSKH')
            if not cskh and self.c['status'] == 'Đã tư vấn giải pháp':
                self.dat('Đang Follow')


def _truoc_don(ago):
    """Các bước quen thuộc trước khi chốt: gọi, tư vấn (đơn chốt sau tư vấn 2 ngày)."""
    return [('goi_dau', ago + 3), ('tu_van', ago + 2)]


def _da_nhan(ago, sp, *them):
    """Đơn đầu chốt trước ngày nhận 3 ngày."""
    return [*_truoc_don(ago + 3), ('dat_don', ago + 3, *sp), ('nhan', ago), *them]


def _danh_sach(trung_thanh):
    """(tên, xưng hô, khu vực, tuổi, nguồn, tình trạng tóc, sale 0..2 hoặc None, tạo cách đây, các bước)."""
    g, gx, gt, b3 = (1, 0, 0), (1, 1, 0), (1, 0, 1), (1, 1, 1)
    lan = max(2, min(trung_thanh, 10))  # số đơn của khách trung thành, theo cài đặt

    def nhieu_don(n, cuoi):
        cach = 60 // (n - 1)
        bs = _da_nhan(cuoi + cach * (n - 1), b3)
        for i in range(n - 2, -1, -1):
            d = cuoi + cach * i
            bs += [('dat_don', d + 3, *(gx if i % 2 else b3), 'Chuyển khoản'), ('nhan', d)]
        return bs + [('toi', 0)]

    return [
        # Data mới: gọi hôm nay, vài việc quá hạn, hai khách chưa giao cho ai
        ('Nguyễn Thị Hoa', 'Chị', 'Hà Đông, Hà Nội', '35', 'Facebook Ads', ['rung'], 0, 0, []),
        ('Trần Thu Hằng', 'Chị', 'Lê Chân, Hải Phòng', '42', 'TikTok', ['kho'], 1, 0, []),
        ('Lê Thị Mai', 'Chị', 'Thủ Đức, TP.HCM', '', 'Facebook Ads', ['bet'], None, 0, []),
        ('Phạm Văn Hùng', 'Anh', 'Thanh Khê, Đà Nẵng', '', 'Website', ['gau'], None, 0, []),
        ('Vũ Ngọc Lan', 'Chị', 'Cầu Giấy, Hà Nội', '29', 'Zalo', ['bet'], 2, 1, []),
        ('Đỗ Thị Nga', 'Chị', 'TP. Vinh, Nghệ An', '51', 'Facebook Ads', ['bac'], 0, 2, []),
        # Đã liên hệ
        ('Bùi Thanh Hương', 'Chị', 'Long Biên, Hà Nội', '38', 'Facebook Ads', ['rung'], 0, 0,
         [('goi_dau', 0, 'Khách đang bận họp, xin gọi lại', 'Khách hẹn gọi lại'), ('hen', 'Gọi lại theo hẹn', -1)]),
        ('Hoàng Minh Tuấn', 'Anh', 'Ninh Kiều, Cần Thơ', '45', 'TikTok', ['rung'], 1, 3,
         [('goi_dau', 2, 'Khách quan tâm, đang đi đường', 'Khách hẹn gọi lại'), ('hen', 'Gọi lại theo hẹn', -1)]),
        ('Ngô Thị Yến', 'Chị', 'TP. Thái Bình, Thái Bình', '33', 'Giới thiệu', ['kho'], 2, 4,
         [('goi_dau', 3, 'Khách hẹn cuối tuần nói kỹ hơn', 'Khách hẹn gọi lại'), ('hen', 'Gọi lại theo hẹn', -2)]),
        # Đã khai thác nhu cầu
        ('Đặng Thu Trang', 'Chị', 'Ba Đình, Hà Nội', '31', 'Facebook Ads', ['bet', 'gau'], 0, 1,
         [('goi_dau', 0, 'Khách kể tóc nhanh bết, hay ngứa'), ('khai_thac', 0), ('hen', 'Tư vấn bộ phù hợp', 0)]),
        ('Phan Thị Hạnh', 'Chị', 'TP. Huế', '47', 'Zalo', ['bac', 'kho'], 1, 6,
         [('goi_dau', 5), ('khai_thac', 4), ('hen', 'Tư vấn bộ phù hợp', -1)]),
        ('Trịnh Hải Yến', 'Chị', 'Biên Hòa, Đồng Nai', '27', 'TikTok', ['viem'], 2, 8,
         [('goi_dau', 7, 'Da đầu nổi mụn, đã khuyên đi khám da liễu trước'), ('khai_thac', 7), ('hen', 'Hỏi kết quả khám da liễu', -4)]),
        # Đã tư vấn giải pháp
        ('Lý Thị Kim', 'Chị', 'Quận 7, TP.HCM', '40', 'Facebook Ads', ['rung', 'kho'], 0, 3, [('goi_dau', 2), ('tu_van', 0, 'Giá cao')]),
        ('Mai Phương Thảo', 'Chị', 'Hoàng Mai, Hà Nội', '36', 'Website', ['kho'], 1, 4, [('goi_dau', 2), ('tu_van', 1, 'Muốn thử trước')]),
        ('Cao Văn Đức', 'Anh', 'TP. Nam Định, Nam Định', '39', 'Facebook Ads', ['gau'], 2, 1, [('goi_dau', 0), ('tu_van', 0, 'Để suy nghĩ thêm')]),
        # Đang Follow
        ('Đinh Thị Thủy', 'Chị', 'Hồng Bàng, Hải Phòng', '44', 'Facebook Ads', ['rung'], 0, 5,
         [('goi_dau', 4), ('tu_van', 3, 'Hỏi người nhà'), ('toi', 0)]),
        ('Tạ Bích Ngọc', 'Chị', 'Thanh Xuân, Hà Nội', '32', 'TikTok', ['bet'], 1, 9,
         [('goi_dau', 8), ('tu_van', 6, 'Đang dùng loại khác'), ('toi', 0)]),
        ('Lương Thị Tâm', 'Chị', 'TP. Thanh Hóa, Thanh Hóa', '53', 'Giới thiệu', ['bac'], 2, 14,
         [('goi_dau', 12), ('tu_van', 9, 'Mất niềm tin'), ('toi', 0, 1)]),
        ('Hồ Quốc Bảo', 'Anh', 'Hải Châu, Đà Nẵng', '37', 'Facebook Ads', ['rung', 'bet'], 0, 21,
         [('goi_dau', 20), ('tu_van', 18, 'Giá cao'), ('toi', 0)]),
        ('Nguyễn Diệu Linh', 'Chị', 'TP. Bắc Ninh, Bắc Ninh', '30', 'Zalo', ['kho'], 1, 30,
         [('goi_dau', 29), ('tu_van', 27, 'Chưa biết thương hiệu'), ('toi', 0)]),
        # Đã chốt đơn
        ('Trương Thị Loan', 'Chị', 'Gò Vấp, TP.HCM', '46', 'Facebook Ads', ['rung', 'kho'], 0, 5, [*_truoc_don(1), ('dat_don', 1, *b3)]),
        ('Vương Thu Hà', 'Chị', 'Đống Đa, Hà Nội', '34', 'TikTok', ['kho'], 2, 4, [*_truoc_don(0), ('dat_don', 0, *gx, 'Chuyển khoản', 2)]),
        # Đang giao hàng
        ('Nguyễn Thị Phượng', 'Chị', 'Buôn Ma Thuột, Đắk Lắk', '49', 'Facebook Ads', ['bac', 'rung'], 1, 7,
         [*_truoc_don(3), ('dat_don', 3, *b3, 'COD', 4), ('di_giao', 2)]),
        ('Đoàn Văn Nam', 'Anh', 'TP. Việt Trì, Phú Thọ', '41', 'Website', ['gau'], 0, 9,
         [*_truoc_don(4), ('dat_don', 4, *g), ('di_giao', 3)]),
        # Giao hàng thành công, chưa gọi hướng dẫn dùng
        ('Phùng Thị Nhung', 'Chị', 'Hạ Long, Quảng Ninh', '37', 'Facebook Ads', ['rung'], 2, 8, _da_nhan(0, gt)),
        ('Lê Hoài An', 'Chị', 'Nha Trang, Khánh Hòa', '28', 'TikTok', ['bet'], 1, 8, _da_nhan(0, g)),
        # Đang CSKH
        ('Trần Thị Bích', 'Chị', 'TP. Hải Dương, Hải Dương', '43', 'Facebook Ads', ['kho', 'rung'], 0, 12, _da_nhan(4, b3, ('toi', 0))),
        ('Nguyễn Thanh Vân', 'Chị', 'Hai Bà Trưng, Hà Nội', '39', 'Zalo', ['rung'], 1, 15, _da_nhan(7, gt, ('toi', 0))),
        ('Hà Thị Liên', 'Chị', 'Bình Thạnh, TP.HCM', '55', 'Giới thiệu', ['bac'], 2, 24, _da_nhan(14, b3, ('toi', 0))),
        ('Phạm Khánh Chi', 'Chị', 'Nam Từ Liêm, Hà Nội', '26', 'TikTok', ['viem', 'bet'], 0, 30,
         _da_nhan(20, g, ('su_co', 11, 'Dầu gội', 'Nhẹ', 'Khách thấy da đầu hơi châm chích sau khi gội'),
                  ('xong_su_co', 9, 'Khách ngưng dùng 2 ngày, hết châm chích, đã dặn nếu bị lại thì dừng hẳn và đi khám'), ('toi', 0))),
        ('Đỗ Minh Quân', 'Anh', 'TP. Vũng Tàu', '48', 'Facebook Ads', ['rung'], 1, 41, _da_nhan(34, gt, ('toi', 0), ('sap_het', -9))),
        # Đến kỳ Resale
        ('Bùi Thị Xuân', 'Chị', 'Sơn Trà, Đà Nẵng', '50', 'Facebook Ads', ['kho', 'bac'], 2, 55, _da_nhan(45, b3, ('toi', 0), ('luc', 0), ('den_ky',), ('sap_het', -10))),
        ('Nguyễn Hồng Nhung', 'Chị', 'Tân Bình, TP.HCM', '35', 'TikTok', ['rung'], 0, 60, _da_nhan(47, gt, ('toi', 0, 1), ('luc', 2), ('den_ky',))),
        # Khách mua lại, khách trung thành
        ('Lâm Thị Cúc', 'Chị', 'TP. Mỹ Tho, Tiền Giang', '52', 'Facebook Ads', ['kho'], 1, 82, nhieu_don(2, 12)),
        ('Võ Thị Hồng', 'Chị', 'TP. Quy Nhơn, Bình Định', '45', 'Giới thiệu', ['bac', 'kho'], 2, 88, nhieu_don(2, 17)),
        ('Nguyễn Thị Minh', 'Chị', 'Tây Hồ, Hà Nội', '58', 'Giới thiệu', ['rung', 'bac'], 0, 98, nhieu_don(lan, 25)),
        ('Đào Thị Sen', 'Chị', 'Ngô Quyền, Hải Phòng', '49', 'Facebook Ads', ['kho', 'rung'], 1, 93, nhieu_don(lan, 18)),
        # Ngoại lệ
        ('Kiều Văn Long', 'Anh', 'TP. Lào Cai, Lào Cai', '', 'Facebook Ads', ['rung'], 2, 1, [('khong_nghe', 1)]),
        ('Tô Thị Duyên', 'Chị', 'TP. Pleiku, Gia Lai', '', 'TikTok', ['bet'], 0, 6, [('khong_nghe', 6), ('khong_nghe', 5), ('khong_nghe', 4)]),
        ('Châu Thị Ánh', 'Chị', '', '', 'Facebook Ads', ['rung'], 1, 11, [('ngung', 11, 'Sai số', 'Người nghe máy không phải khách, không đăng ký')]),
        ('Quách Thị Thơm', 'Chị', 'TP. Hòa Bình, Hòa Bình', '36', 'Khác', ['gau'], 2, 19,
         [('ngung', 18, 'Không nhu cầu', 'Khách đang dùng quen loại khác', 'Đang dùng loại khác')]),
        ('Nghiêm Thị Hiền', 'Chị', 'Gia Lâm, Hà Nội', '41', 'Facebook Ads', ['kho'], 0, 36,
         [('goi_dau', 36), ('ngung', 33, 'Từ chối liên hệ', 'Khách yêu cầu không gọi nữa', 'Khác')]),
        ('Thái Văn Phúc', 'Anh', 'TP. Biên Hòa, Đồng Nai', '44', 'TikTok', ['rung'], 1, 50,
         [('goi_dau', 49), ('tu_van', 48, 'Giá cao'), ('toi', 44), ('ngung', 44, 'Từ chối liên hệ', 'Khách không muốn nhận thêm tin', 'Giá cao')]),
        ('Dương Thị Hòa', 'Chị', 'TP. Long Xuyên, An Giang', '47', 'Facebook Ads', ['rung'], 2, 27,
         [*_truoc_don(22), ('dat_don', 22, *gt), ('bo_don', 21, 'Hủy đơn', 'Khách đổi ý, muốn hỏi lại người nhà')]),
        ('Chu Thị Oanh', 'Chị', 'TP. Phủ Lý, Hà Nam', '38', 'Website', ['kho'], 0, 45,
         [*_truoc_don(40), ('dat_don', 40, *gx), ('di_giao', 39), ('bo_don', 35, 'Hoàn hàng', 'Giao 3 lần không gặp khách')]),
        # Data nguội: lâu không ai liên hệ, nay chăm lại
        ('Mạc Thị Lành', 'Chị', 'TP. Nam Định, Nam Định', '44', 'Facebook Ads', ['rung'], 0, 88,
         [('goi_dau', 87), ('tu_van', 86, 'Giá cao'), ('cham_nguoi', 17, 'Khách đã dùng hết chai cũ, muốn đổi loại', 'Đã nói chuyện', 'Giá cao'),
          ('dat_don', 14, *gt), ('nhan', 11)]),
        ('Phó Đức Tài', 'Anh', 'TP. Vinh, Nghệ An', '39', 'TikTok', ['gau'], 1, 105,
         [('goi_dau', 104), ('tu_van', 103, 'Muốn thử trước'), ('cham_nguoi', 9, 'Khách nhớ An Cung, xin thêm thông tin', 'Đã nói chuyện', 'Muốn thử trước')]),
        ('Ninh Thị Thảo', 'Chị', 'TP. Bắc Ninh, Bắc Ninh', '31', 'Zalo', ['bet'], 2, 74,
         [('goi_dau', 73), ('cham_nguoi', 20, 'Chuông đổ, không ai nghe', 'Không nghe máy'), ('cham_nguoi', 18, 'Khách đang dùng loại khác, hẹn dịp sau', 'Đã nói chuyện', 'Đang dùng loại khác')]),
        ('Lại Văn Bình', 'Anh', 'TP. Thanh Hóa', '52', 'Facebook Ads', ['bac'], 0, 140,
         [('goi_dau', 139), ('cham_nguoi', 98, 'Khách muốn hỏi người nhà', 'Đã nói chuyện', 'Hỏi người nhà'), ('cham_nguoi', 6, 'Khách đồng ý mua thử một chai', 'Đã nói chuyện', 'Hỏi người nhà'),
          ('dat_don', 5, *g), ('di_giao', 3)]),
        ('Tống Thị Quyên', 'Chị', 'Dĩ An, Bình Dương', '33', 'Facebook Ads', ['gau', 'bet'], 1, 18,
         _da_nhan(9, g, ('su_co', 0, 'Dầu gội', 'Vừa', 'Khách báo ngứa và đỏ da đầu sau lần gội thứ ba, đã dặn ngưng dùng'))),
    ]


# Theo thứ tự 10 tiêu chí chấm: (điểm mạnh, góp ý khi bị trừ điểm)
NHAN_XET = [('Chào hỏi rõ tên, xin phép trước khi nói', 'Quên xin phép khách trước khi trao đổi'), ('Hỏi kỹ tình trạng tóc', 'Nên hỏi khách bị từ khi nào, mức độ ra sao'),
            ('Hỏi rõ khách đang dùng gì, mong muốn gì', 'Chưa hỏi khách đang dùng sản phẩm gì'), ('Lắng nghe, tóm lại đúng ý khách', 'Tóm lại nhu cầu của khách trước khi tư vấn'),
            ('Phân tích đúng nhu cầu, không chẩn đoán', 'Nói rõ vì sao sản phẩm hợp với khách'), ('Giới thiệu An Cung ngắn gọn, có căn cứ', 'Giới thiệu thành phần còn dài, nói gọn hơn'),
            ('Tư vấn đúng sản phẩm khách cần', 'Giải thích từng sản phẩm và giá theo ngân sách của khách'), ('Bình tĩnh khi khách từ chối', 'Khách nói giá cao thì hỏi lý do trước khi trả lời'),
            ('Chốt đơn nhẹ nhàng, không ép khách', 'Chốt ngày hẹn cụ thể cuối cuộc gọi'), ('Xác nhận đơn và tổng tiền đầy đủ', 'Nhắc lại đơn và tổng tiền trước khi kết thúc')]


def _cham_diem(db, rd, nay, sale, ql_id):
    """8 phiếu đủ các mức, gồm một phiếu vi phạm và một phiếu chưa chấm xong."""
    mau = [(0, 3, 4, 'Không'), (1, 6, 11, 'Không'), (2, 9, 17, 'Không'), (0, 15, 13, 'Không'),
           (1, 22, 38, 'Không'), (2, 30, 20, 'Có'), (0, 41, 24, 'Không'), (1, 1, 8, 'Chưa xác nhận')]
    for i, (s, ago, mat, vp) in enumerate(mau, 1):
        diem = list(TOI_DA)
        while mat:  # trừ dần từng điểm ở tiêu chí ngẫu nhiên
            j = rd.randrange(len(diem))
            if diem[j] > 1:
                diem[j] -= 1
                mat -= 1
        p = {str(j): d for j, d in enumerate(diem) if vp != 'Chưa xác nhận' or j < 6}
        tong, loai = xep_loai(p, vp)
        ngay = cong_ngay(nay, -ago)
        chen(db, 'scores', dict(
            user_id=sale[s], reviewer_id=ql_id, call_code=f'MAU-{i:02d}', call_date=ngay, points=json.dumps(p),
            **nhan_xet(p, vp, NHAN_XET), violation=vp, total=tong,
            rank=loai, created=ngay + 'T17:00:00', seen_at=cong_ngay(ngay, 1) + 'T08:30:00' if ago > 6 else '',
            ngay_kem=cong_ngay(ngay, 7) if loai in ('Chưa đạt', 'Không đạt') else '',
            commitment='Nghe lại 2 cuộc gọi tốt mỗi tuần', mau=1))


def tao(db, ql):
    """Trả số khách đã tạo. ql: người đang bấm, đứng tên quản lý trong dữ liệu mẫu."""
    rd, nay, cd = random.Random(2024), hom_nay(), doc_cd(db)
    gio = min(dt.datetime.fromisoformat(bay_gio()), dt.datetime.fromisoformat(nay + 'T17:30:00'))  # tạo buổi tối cũng không ghi giờ quá 17:30
    sale = [chen(db, 'users', dict(name=f'Sale mẫu {i}', role='sale', active=1, mau=1)) for i in (1, 2, 3)]
    ds = [K(rd, cd, nay, gio, ql, None if s is None else sale[s], ten, xh, khu, tuoi, nguon, toc, ago, buoc)
          for ten, xh, khu, tuoi, nguon, toc, s, ago, buoc in _danh_sach(cd['so_don_trung_thanh'])]
    _cham_diem(db, rd, nay, sale, ql['id'])
    from .mau_day_du import them  # tệp đó dùng lại lớp K ở trên nên chỉ gọi lúc chạy
    return them(db, ql, sale, ds)
