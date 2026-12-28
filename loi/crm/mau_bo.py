"""Bộ dữ liệu mẫu đủ mọi màn cho dự án bán lẻ bất kỳ: khoảng 600 khách bịa, hơn 6 tháng, dựng theo sản phẩm, nguồn, lý do, mốc chăm và ô hồ sơ của chính dự án. Gọi qua Luat.mau.

Ngày luôn tính lùi từ hôm nay nên tạo lúc nào số cũng mới. Mọi khách có "(mẫu)" sau tên, SĐT 000000xxxx, mau=1, nên nút Xóa dữ liệu mẫu dọn sạch.
Nhật ký chỉ ghi việc của nhân viên mẫu, không ghi thay quản lý thật. Dự án muốn lời riêng thì kế thừa lớp Bo (xem du_an/an-cung/mau_day_du.py).
"""
import datetime as dt
import json
import random

from . import du_an, media_bo_mau, rules
from . import marketing as mkt
from .diem import TOI_DA, xep_loai
from .core import bay_gio, cai_dat, chen, cong_ngay, hom_nay, kich_ban, ngay_vn, rows
from .mau_khach import MUA_LAI, KhachChay, hoan_tat, luu

G1, GX, GT, B3 = (1, 0, 0), (1, 1, 0), (1, 0, 1), (1, 1, 1)  # số lượng của ba món khách hay mua
# (món thứ mấy, mức, chuyện gì, (xong cách đây, cách xử lý) hoặc None)
SU_CO_CHUNG = [(0, 'Nặng', 'Khách báo hàng lỗi, không dùng được, đã dặn ngưng dùng và chờ xử lý', None), (2, 'Nhẹ', 'Khách báo giao thiếu phụ kiện', None),
               (1, 'Nhẹ', 'Bao bì bị rách khi nhận', (22, 'Đã gửi hàng mới, khách nhận và hài lòng')), (0, 'Vừa', 'Khách thấy hàng không giống hình', (26, 'Đã gọi giải thích, gửi hình thật, khách đồng ý giữ hàng')),
               (2, 'Nhẹ', 'Khách chưa biết cách dùng', (46, 'Đã hướng dẫn lại từng bước')), (0, 'Nặng', 'Hàng hỏng sau vài ngày dùng', (55, 'Đã thu hồi, hoàn tiền cho khách')),
               (1, 'Nhẹ', 'Khách nhận thiếu một món trong đơn', (93, 'Đã gửi bù món thiếu')), (1, 'Vừa', 'Khách báo hàng bị xước, chờ đổi', None)]


# ---------- Tên, nơi ở, nguồn, lý do ----------
HO = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Huỳnh', 'Phan', 'Vũ', 'Võ', 'Đặng', 'Bùi', 'Đỗ', 'Hồ', 'Ngô', 'Dương', 'Lý', 'Đinh', 'Trịnh',
      'Lưu', 'Mai', 'Tạ', 'Hà', 'Cao', 'Lương', 'Nguyễn', 'Trần', 'Nguyễn', 'Lê', 'Phạm', 'Nguyễn', 'Trần', 'Nguyễn', 'Lê', 'Triệu', 'Nông']
NU = ['Thị Ngân', 'Thu Phương', 'Thị Hậu', 'Kim Chi', 'Thị Dung', 'Bảo Trâm', 'Thị Hường', 'Ngọc Diệp', 'Thị Lụa', 'Mỹ Duyên', 'Thị Vui', 'Thanh Trúc',
      'Thị Nụ', 'Hải Đường', 'Thị Thắm', 'Quỳnh Như', 'Thị Bưởi', 'Khánh Ly', 'Thị Tuyết', 'Tường Vi', 'Thị Gấm', 'Hồng Đào', 'Thị Xoan', 'Cẩm Tú',
      'Thị Khuyên', 'Ánh Nguyệt', 'Thị Miền', 'Bích Hợp', 'Thị Chanh', 'Thùy Dương', 'Thị Lài', 'Như Ý', 'Thị Tình', 'Phương Uyên', 'Thị Vân']
NAM = ['Văn Khoa', 'Đức Thịnh', 'Văn Tiến', 'Quang Huy', 'Văn Sáng', 'Hữu Phước', 'Văn Lộc', 'Trọng Nghĩa', 'Văn Thành']
KHU = ['Hoàn Kiếm, Hà Nội', 'Đông Anh, Hà Nội', 'Bắc Từ Liêm, Hà Nội', 'Sơn Tây, Hà Nội', 'Quận 3, TP.HCM', 'Bình Tân, TP.HCM', 'Hóc Môn, TP.HCM',
       'Phú Nhuận, TP.HCM', 'Kiến An, Hải Phòng', 'Cẩm Lệ, Đà Nẵng', 'TP. Hưng Yên', 'TP. Bắc Giang', 'TP. Thái Nguyên', 'TP. Hà Tĩnh', 'TP. Đồng Hới, Quảng Bình',
       'TP. Tam Kỳ, Quảng Nam', 'TP. Phan Thiết, Bình Thuận', 'TP. Đà Lạt, Lâm Đồng', 'TP. Thủ Dầu Một, Bình Dương', 'TP. Tân An, Long An', 'TP. Bến Tre',
       'TP. Rạch Giá, Kiên Giang', 'TP. Cà Mau', 'TP. Sóc Trăng', 'Cẩm Phả, Quảng Ninh', 'TP. Yên Bái', 'TP. Tuyên Quang', 'TP. Ninh Bình']
class Bo:
    """Gom các khách sẽ tạo. Rút ngẫu nhiên có hạt giống cố định nên lần nào cũng ra cùng một bộ."""

    LO = 'LO26'  # đầu số lô hàng ở sự cố
    LOP = KhachChay  # lớp khách; dự án muốn lời riêng thì kế thừa Bo và thay các ô dưới đây
    GHI_CHU = ['Khách thích nhắn Zalo hơn gọi điện', 'Khách hay đi công tác, gọi buổi tối', 'Khách mua cho cả nhà dùng cùng', 'Giọng khách nhỏ, cần nói chậm', 'Khách hỏi kỹ thông tin, nên gửi thêm hình', 'Nhà có con nhỏ, tránh gọi giờ trưa']
    LOI = {'ke_ky': 'Khách kể kỹ nhu cầu', 'mua_thu': 'Khách đồng ý mua thử', 'het_cu': 'Khách đang cần, đồng ý mua thử', 'gui_huong_dan': 'Gửi hình, video hướng dẫn cho khách', 'gui_hinh': 'Gửi hình sản phẩm có thông tin',
           'dang_dung': 'loại mua ở chợ', 'con_it': ('Còn khoảng 1/4', 'Sắp hết'), 'bai_quang_cao': 'Khách xem quảng cáo thấy hợp, muốn đặt luôn'}
    BAI = [('Câu chuyện thương hiệu', 0, 'Câu chuyện'), ('Một ngày của xưởng', 1, 'Hậu trường'), ('Cách chọn loại phù hợp', 2, 'Hướng dẫn'), ('Khách kể lại sau khi dùng', 3, 'Khách nói'),
           ('Ba câu hỏi hay gặp trước khi mua', 2, 'Hỏi đáp'), ('Khi nào nên mua thêm', 4, 'Nhắc dùng')]
    NGHIEN_CUU = [('Khách hàng', 'Khách hỏi gì trước khi mua', ['Hỏi giá và cách dùng nhiều nhất', 'Muốn xem người thật dùng'], 'Quay video hướng dẫn 30 giây'),
                  ('Đối thủ', 'Cách một nhãn cùng ngành nuôi kênh', ['Đăng đều hai bài mỗi ngày'], 'Giữ lịch 11:30 và 20:00')]
    QC_CHUNG = {'facebook': [('Giới thiệu sản phẩm mới', 'Ảnh sản phẩm và giá'), ('Khách cũ kể chuyện', 'Video khách chia sẻ'), ('Ưu đãi cuối tuần', 'Ảnh ưu đãi')], 'tiktok': [('Video ngắn mở hộp', 'Clip mở hộp 30 giây'), ('Livestream tối thứ Năm', 'Livestream hỏi đáp')],
                'zalo': [('Tin nhắn Zalo OA', 'Tin chăm khách cuối tuần')], 'website': [('Mẫu đăng ký tư vấn', 'Trang sản phẩm')]}

    NHAN_XET = [(f"{t['ten']}: làm tốt", f"{t['ten']}: cần luyện thêm") for t in kich_ban().get('cham_diem') or ()] or [('Nói chuyện tự nhiên', 'Cần luyện thêm')] * len(TOI_DA)  # theo thứ tự tiêu chí chấm: (điểm mạnh, góp ý)

    def __init__(self, db, ql, sale):
        self.rd, self.cd, self.nay, self.ql, self.sale = random.Random(2412), self.doc_cd(db), hom_nay(), ql, sale
        self.khai()
        # Không ghi giờ quá 17:30 dù tạo mẫu vào buổi tối
        self.gio = min(dt.datetime.fromisoformat(self.nay + 'T17:30:00'), dt.datetime.fromisoformat(bay_gio()))
        self.da_co = {r[0] for r in db.execute('SELECT name FROM customers')}
        self.ds = []
        self.nguon, self.ly, self.khu = self.bai(self.NGUON), self.bai(self.LY), self.bai(KHU)
        self.chia = self.bai([0, 0, 0, 0, 1, 1, 1, 2, 2, 2])
        self.sp = self.bai([G1, GX, GT, B3, G1, GX, GT, B3, (2, 1, 0), (0, 1, 1), (2, 2, 1), (3, 0, 0), (0, 0, 1)])
        self.tuoi_nguoi = self.bai([32, 36, 41, 45, 52, 57, 63, 70, 78, 86, 95, 110, 135])

    def khai(self):
        """Nguồn, lý do, chiến dịch theo khai báo của dự án: mục khai trước thì gặp nhiều hơn."""
        nang = lambda ds: [x for i, x in enumerate(ds) for _ in range(max(1, 8 - 2 * i))]  # noqa: E731
        self.NGUON, self.LY = nang(du_an.D['nguon']), nang(du_an.D['ly_do'])
        self.QUANG_CAO = {n: qc for n in du_an.D['nguon'] for nen, qc in self.QC_CHUNG.items() if nen in n.lower()}
        fb, tt = (next((n for n in self.QUANG_CAO if k in n.lower()), None) for k in ('facebook', 'tiktok'))
        self.CAMP = [(n, nen, so, ns) for n, nen, so, ns in ((fb, 'facebook', 0, 250000), (fb, 'facebook', 1, 150000), (tt, 'tiktok', 0, 120000)) if n]
        ten = [self.cd['ten'][m] for m in self.cd['ba']]
        self.SU_CO = [(ten[i], *con) for i, *con in SU_CO_CHUNG]
        self.DON_CU = [(40, 52, self.tien(640000), '2 món'), (40, 75, self.tien(939000), 'Bộ ba món'), (40, 44, self.tien(320000), '1 món'), (40, 130, self.tien(619000), '2 món khác loại')]

    def doc_cd(self, db):
        """Cài đặt, kèm tên, giá các món đang bán và ba món hay bán nhất. Món chưa có giá thì đơn mẫu lấy tạm một giá."""
        ds = san_pham_mau(db)
        gia = {s['ma']: s['gia'] or 200000 for s in ds}
        ba = [s['ma'] for s in ds][:12]
        return {**cai_dat(db), 'gia': gia, 'ten': {s['ma']: s['ten'] for s in ds}, 'loai': {s['ma']: {k: s[k] for k in du_an.D['bien_the'] if s[k]} for s in ds}, 'cac': ba, 'ba': [ba[i % len(ba)] for i in range(3)]}

    def cho_khach(self):
        """Cài đặt riêng cho một khách: khách này hay mua ba món nào, món khai trước bán chạy hơn."""
        cac, rd = self.cd['cac'], self.rd
        chon = sorted(range(len(cac)), key=lambda i: rd.random() * (i + 2))[:3]
        return {**self.cd, 'ba': [cac[chon[i % len(chon)]] for i in range(3)]}

    def tien(self, n):
        """Đổi một mức giảm, mức chi viết cho món 300.000đ sang mặt bằng giá của dự án."""
        gia = [self.cd['gia'][m] for m in self.cd['cac']]
        return max(1000, round(n * sum(gia) / len(gia) / 300000, -3)) // 1000 * 1000

    def co_nguon(self, ten):
        return ten if ten in du_an.D['nguon'] else None

    def rieng(self, tv):
        """Tình huống thêm. Mặc định: khách vừa nhận hàng, khách vừa được tư vấn hôm nay, để trạng thái nào cũng có người. Dự án có chuyện riêng thì thay ở đây."""
        for sp in (G1, GX):
            self.them(5, [('goi_dau', 4), ('tu_van', 4), ('dat_don', 3, *sp), ('nhan', 0)]).de_yen = True
            self.them(1, [('goi_dau', 0), ('tu_van', 0, next(self.ly))])

    def nhu_cau(self):
        """Nhu cầu chính của một khách, để lớp khách riêng của dự án dùng."""
        return ()

    def bai(self, ds):
        """Rút hết một lượt mới lặp, nên giá trị hiếm nào cũng có mặt."""
        while True:
            x = ds[:]
            self.rd.shuffle(x)
            yield from x

    def them(self, tao, buoc, nguon=None, xung_ho=None, gu=None, sale=-1, tuoi=None):
        rd = self.rd
        while True:
            nam = xung_ho in ('Anh', 'Chú', 'Ông') or (not xung_ho and rd.random() < .15)
            ten = f'{rd.choice(HO)} {rd.choice(NAM if nam else NU)}'
            if ten + ' (mẫu)' not in self.da_co:
                break
        self.da_co.add(ten + ' (mẫu)')
        gu = gu or self.nhu_cau()
        tuoi = tuoi or rd.randint(26, 61)
        xung_ho = xung_ho or (('Anh' if tuoi < 55 else 'Chú') if nam else 'Chị' if tuoi < 48 else 'Cô')
        nv = next(self.chia) if sale == -1 else sale
        ng = nguon or next(self.nguon)
        k = self.LOP(rd, self.cho_khach(), self.nay, self.gio, self.ql, None if nv is None else self.sale[nv], ten,
               xung_ho, next(self.khu), str(tuoi), ng, gu, tao, buoc)
        if ng in self.QUANG_CAO:
            k.c['campaign'], k.c['ad_content'] = rd.choice(self.QUANG_CAO[ng])
        if rd.random() < .12:
            k.c.setdefault('note', rd.choice(self.GHI_CHU))
        if ng == 'Giới thiệu' and not k.c.get('gioi_thieu'):
            cu = [x.c['name'] for x in self.ds if any(d.get('delivered') and d['delivered'] < k.c['created'][:10] for d in x.don)]
            if cu:
                k.c['gioi_thieu'] = cu[len(self.ds) % len(cu)]
        self.ds.append(k)
        return k


def rai(n, a, b):
    """n ngày rải đều từ a tới b."""
    return [a + round(i * (b - a) / max(n - 1, 1)) for i in range(n)]


def _cuoi(b):
    return 'toi', b.rd.randint(3, 8) if b.rd.random() < .08 else 0  # một ít khách bị để trễ việc


def _theo(b, d, *buoc):
    """Tư vấn cách đây d ngày, gọi lần đầu trước đó 0-2 ngày."""
    g, ly = b.rd.choice([0, 0, 0, 1]), next(b.ly)
    b.them(d + g, [('goi_dau', d + g), ('tu_van', d, ly), ('nho', ly if b.rd.random() < .8 else ''), *buoc])


# ---------- Các nhóm khách ----------
def _cac_thang_truoc(b):
    """Khách của 2 đến 6 tháng trước, tăng dần theo tháng, để so tháng, so quý và khách mua lại có số."""
    for thang, so in ((5, 14), (4, 17), (3, 20), (2, 24)):
        for i, d in enumerate(rai(so, thang * 30 + 34, thang * 30 + 6)):
            kieu = i % 10
            if kieu in (0, 3, 6):  # mua một lần rồi chăm đều
                _theo(b, d, ('chot', b.rd.choice([1, 1, 3, 3, 7]), next(b.sp), 0, {3: 'Hoàn hàng', 16: 'Hủy đơn'}.get(i, '')), _cuoi(b))
            elif kieu == 8 and d > 95:  # mua lại, một số thành khách trung thành
                lan = [d - 3, d - 45, d - 88] if i % 20 == 8 and d > 100 else [d - 3, d - 48]
                buoc = [('dat_don', lan[0], *next(b.sp)), ('nhan', lan[0] - 3)]
                for x in lan[1:]:
                    buoc += [('dat_don', x, *next(b.sp), b.rd.choice(['COD', 'Chuyển khoản'])), ('nhan', x - 3)]
                _theo(b, d, *buoc, _cuoi(b))
            elif kieu == 1:
                b.them(d, [('ngung', d, 'Sai số', 'Người nghe máy không đăng ký')])
            elif kieu == 5:
                b.them(d, [('ngung', d, 'Không nhu cầu', 'Khách chỉ hỏi cho biết', next(b.ly))])
            elif kieu == 7 and i % 20 == 7:
                _theo(b, d, ('tu_choi', 7))
            else:  # theo tới mốc 15 rồi để nguội
                _theo(b, d, ('toi', d - 16), ('nguoi',))


def _dang_theo(b):
    chot = {27: (7, 0, ''), 23: (1, 0, ''), 8: (1, 0, ''), 22: (3, 1, ''), 19: (3, 0, 'Hoàn hàng'), 17: (1, 0, ''), 24: (15, 0, ''), 12: (1, 1, ''),
            10: (7, 0, ''), 6: (3, 0, ''), 15: (3, 0, 'Hủy đơn'), 14: (1, 0, ''), 11: (3, 0, '')}
    tu_choi = {28: 7, 21: 3}
    for d in rai(42, 28, 2):
        if d in chot:
            m, sau, hoan = chot.pop(d)
            _theo(b, d, ('chot', m, next(b.sp), sau, hoan), ('toi', 0))
        elif d in tu_choi:
            _theo(b, d, ('tu_choi', tu_choi.pop(d)))
        else:
            _theo(b, d, _cuoi(b))
    for i, d in enumerate(rai(20, 58, 32)):  # tháng trước, một phần kéo sang tháng này
        if i in (2, 7, 12, 16):
            _theo(b, d, ('chot', (3, 1, 7, 3)[(2, 7, 12, 16).index(i)], next(b.sp)), ('toi', 0))
        elif i in (4, 13):
            _theo(b, d, ('tu_choi', 7, *(('Không nhu cầu', 'Khách đã mua loại khác') if i == 4 else ())))
        elif i % 3:
            _theo(b, d, ('toi', d - 16), ('nguoi',))
        else:
            _theo(b, d, _cuoi(b))


def _data_moi(b):
    for i, d in enumerate(rai(16, 23, 1) + rai(10, 52, 26)):
        b.them(d, ([('ngung', d, 'Sai số', 'Người nghe máy không đăng ký')], [('ngung', d, 'Không nhu cầu', 'Khách chỉ hỏi cho biết', next(b.ly))],
                   [('khong_nghe', d), ('toi', 0)], [('goi_dau', d, 'Khách bận, nghe sơ qua'), ('nguoi',)])[i % 4])
    for d in (15, 3, 36):
        b.them(d, [('goi_dau', d, 'Khách xem quảng cáo thấy hợp, muốn đặt luôn'), ('tu_van', d), ('mua', d, next(b.sp)), ('toi', 0)])
    for i in range(9):  # data về hôm nay và hôm qua, hai khách chưa giao cho ai
        b.them(0 if i < 7 else 1, [], sale=None if i in (3, 5) else -1)
    for d in (0, 1, 2):
        b.them(d + 1, [('goi_dau', d, b.LOI['ke_ky']), ('khai_thac', d), ('hen', 'Tư vấn bộ phù hợp', d - 1)])


def _lich_su(b, cu):
    """Các bước trước khi nguội; lần liên hệ cuối cách đây khoảng cu ngày."""
    ly = next(b.ly)
    if b.rd.random() < .5:
        return cu, [('goi_dau', cu, 'Khách nghe giới thiệu, chưa quyết'), ('nho', ly)]
    return cu + 9, [('goi_dau', cu + 8), ('tu_van', cu + 7, ly), ('nho', ly), ('toi', cu - 1)]


def _nguoi(b, d, viec, dot3=False):
    if dot3:
        g1, g2 = b.rd.randint(31, 40), b.rd.choice([38, 50, 64, 92])
        tao, buoc = _lich_su(b, d + g1 + g2)
        buoc += [('cham_lai', d + g1), ('nguoi',)]
    else:
        tao, buoc = _lich_su(b, d + next(b.tuoi_nguoi))
    b.them(tao, buoc + viec)


def _data_nguoi(b):
    for i, d in enumerate(rai(36, 22, 1)):
        if i in (5, 20, 29):  # chốt ngay trong cuộc gọi chăm lại
            v = [('cham_lai', d, 'Đã nói chuyện', b.LOI['het_cu']), ('mua', d, next(b.sp)), ('toi', 0)]
        elif i == 9:
            v = [('cham_lai', d), ('tu_van', d, 'Giá cao'), ('chot', 3, G1), ('toi', 0)]
        elif i == 2:
            v = [('cham_lai', d), ('tu_van', d, 'Muốn thử trước'), ('chot', 1, GX, 0, 'Hoàn hàng'), ('toi', 0)]
        elif i in (7, 18, 27):
            v = [('cham_lai', d, 'Từ chối liên hệ')]
        elif i in (12, 24):
            v = [('cham_lai', d, 'Không nhu cầu', 'Khách đã quen loại khác')]
        elif i % 5 == 3:
            v = [('cham_lai', d, 'Không nghe máy'), ('toi', 0)]
        elif i % 5 == 0:
            v = [('cham_lai', d, 'Đã gửi tin nhắn'), ('toi', 0)]
        else:
            v = [('cham_lai', d), ('tu_van', d, next(b.ly)), _cuoi(b)]
        _nguoi(b, d, v, i % 4 == 0)
    for i, d in enumerate(rai(22, 51, 27)):  # tháng trước
        if i in (3, 10):
            v = [('cham_lai', d, 'Đã nói chuyện', b.LOI['mua_thu']), ('mua', d, next(b.sp)), ('toi', 0)]
        elif i == 6:
            v = [('cham_lai', d, 'Từ chối liên hệ')]
        elif i % 4 == 0:
            v = [('cham_lai', d, 'Không nghe máy'), ('toi', d - 5), ('nguoi',)]
        else:
            v = [('cham_lai', d), ('tu_van', d, next(b.ly)), ('toi', d - 8), ('nguoi',)]
        _nguoi(b, d, v)
    for d in (6, 4, 2):  # tới hẹn chăm lại mà chưa ai gọi
        _nguoi(b, d, [('bo_quen', d)])


def _khach_cu(b):
    """Khách đã nhận hàng cách đây r ngày, một phần mua lại đúng mốc chăm."""
    mua_lai = {107: (90, G1), 64: (45, GT), 61: (45, G1), 41: (30, GT), 99: (90, B3), 93: (90, GX), 57: (45, B3), 54: (45, GT), 51: (45, G1),
               48: (45, GX), 39: (30, GX), 36: (30, G1), 80: (45, GX), 74: (30, B3), 70: (30, GT)}
    for r in [111, 107, 103, 99, 97, 95, 93, 92, 91, 82, 80, 77, 76, 74, 72, 70, 69] + rai(19, 66, 34) + [31, 26, 21, 17, 13, 10, 7]:
        o = r + 3
        buoc = [('goi_dau', o + 3), ('tu_van', o + 2, next(b.ly)), ('dat_don', o, *next(b.sp)), ('nhan', r)]
        gan = next((x for x in mua_lai if abs(x - r) <= 1), None)
        if gan and r >= mua_lai[gan][0]:
            m, sp = mua_lai.pop(gan)
            buoc += [('chot', m, sp, 0, 'Hủy đơn' if gan == 57 else ''), ('toi', 0)]
        elif r in (66, 103):
            buoc.append(('tu_choi', 45 if r == 66 else 90, 'Từ chối liên hệ', 'Khách nói khi cần sẽ tự gọi'))
        else:
            buoc.append(('toi', {59: 8, 97: 5}[r]) if r in (59, 97) else _cuoi(b))
        b.them(o + 4, buoc)


def _da_mua(o, sp, *sau):
    return [('goi_dau', o + 3), ('tu_van', o + 2), ('dat_don', o, *sp), ('nhan', o - 3), *sau]


def _tinh_huong(b):
    """Mỗi tính năng ít xảy ra đều có khách để bấm xem."""
    tv = lambda d, ly='Giá cao': [('goi_dau', d + 1), ('tu_van', d, ly)]
    # Xin duyệt giảm giá: chờ duyệt, đã duyệt chưa dùng, đã dùng, không duyệt
    for d, giam, ly in ((4, 50000, 'Khách mua bộ ba lần đầu, xin bớt phí giao'), (9, 90000, 'Khách rủ thêm hai người cùng mua'), (2, 150000, 'Khách so giá với loại đang dùng')):
        b.them(d + 1, [*tv(d), ('toi', 0), ('xin', 0, b.tien(giam), ly)])
    b.them(8, [*tv(7), ('toi', 0), ('xin', 1, b.tien(60000), 'Khách lấy hai bộ cho gia đình', 'duyet', 0)])
    for d, giam, sp, ly in ((12, 50000, B3, 'Khách mua bộ ba lần đầu'), (33, 90000, (2, 2, 1), 'Khách mua cho cả nhà'), (64, 60000, (2, 1, 0), 'Khách quen giới thiệu')):
        b.them(d + 4, [*tv(d + 3), ('toi', d), ('xin', d, b.tien(giam), ly, 'duyet', 0), ('don_giam', d, sp, b.tien(giam)), ('nhan', d - 3), ('toi', 0)])
    b.them(4, [*tv(3), ('toi', 1), ('xin', 1, b.tien(39000), 'Khách lấy bộ ba, xin tròn tiền', 'duyet', 0), ('don_giam', 1, B3, b.tien(39000), 'Chuyển khoản')])
    for d, giam in ((13, 300000), (26, 200000)):
        b.them(d + 4, [*tv(d + 3), ('toi', d), ('xin', d, b.tien(giam), 'Khách đòi giảm mạnh mới mua', 'tu_choi', 0), ('toi', 0)])

    # Đơn hàng: trễ giao, chờ giao, chờ chuyển khoản, đã chuyển khoản trước, giao xong chưa thu, có ghi chú
    for o, sp, pay in ((8, GX, 'COD'), (7, B3, 'COD'), (6, G1, 'Chuyển khoản')):
        b.them(o + 4, [*tv(o + 2), ('don_moi', o, sp, pay), ('di_giao', o - 1)])
    b.them(8, [*tv(7), ('don_moi', 5, GT, 'COD', 4), ('o_don', dict(note='Gọi trước khi giao 30 phút'))])
    for o, sp, note in ((0, B3, 'Giao giờ hành chính'), (0, G1, ''), (1, GX, 'Gói quà giúp khách'), (1, (2, 0, 1), '')):
        b.them(o + 3, [*tv(o + 2), ('don_moi', o, sp, 'Chuyển khoản' if note else 'COD'), ('o_don', dict(note=note))])
    b.them(6, [*tv(5), ('don_moi', 2, B3, 'Chuyển khoản', 4), ('thu', 1), ('di_giao', 1)])
    for r in (9, 13):
        b.them(r + 7, [*_da_mua(r + 3, GT), ('o_don', dict(paid_at='')), ('toi', 0)])
    for r in (1, 2, 3, 5):
        b.them(r + 7, [*_da_mua(r + 3, next(b.sp)), ('toi', 0)])
    b.them(24, [*tv(22), ('don_moi', 20, GX), ('sua_dia_chi', 19), ('nhan', 17), ('toi', 0)])

    # Sự cố: đủ ba mức, đang xử lý và đã xử lý, đủ ba sản phẩm
    for (r, ago), (sp, muc, mo_ta, xong) in zip(((12, 1), (16, 3), (25, 24), (38, 30), (52, 47), (70, 61), (96, 95)), b.SU_CO):
        su = (ago, sp, muc, mo_ta)
        b.them(r + 7, [*_da_mua(r + 3, B3), ('su_co', *su), ('lo', f'{b.LO}{r:02d}', su[0] + 1), *([('xong_su_co', *xong), ('nguoi',) if su[2] == 'Nặng' else ('toi', 0)] if xong else [])])

    # Lịch hẹn có giờ, việc tự thêm, việc bị dời nhiều lần
    for i, (d, ngay, gio) in enumerate(((1, 0, '09:30'), (2, 0, '14:00'), (1, 0, '19:30'), (0, -1, '10:15'), (3, -1, '20:00'), (0, -2, '08:45'))):
        b.them(d + 2, [('hen_gio', d, 'Gọi lại theo hẹn', ngay, gio)], sale=i % 3)
    for nv, r, ten, ngay, gio in ((0, 11, b.LOI['gui_huong_dan'], 0, '15:30'), (1, 24, 'Chúc mừng sinh nhật khách', -1, '09:00'), (2, 40, 'Hỏi địa chỉ mới của khách', -3, ''),
                              (1, 19, b.LOI['gui_hinh'], 0, '')):
        b.them(r + 7, [*_da_mua(r + 3, GX), ('toi', 0), ('viec_rieng', 1, ten, ngay, gio)], sale=nv)
    for d, lan, toi in ((8, 3, 0), (14, 2, -2)):
        b.them(d + 1, [*tv(d, 'Để suy nghĩ thêm'), ('toi', 1), ('doi_viec', 1, toi, lan)])

    b.rieng(tv)
    # Sắp hết hàng, khách giới thiệu nhau, nhiều cách xưng hô, nhiều kênh liên hệ
    for r, het in ((38, -4), (41, -9), (44, -2)):
        b.them(r + 7, [*_da_mua(r + 3, G1), ('toi', 0), ('sap_het', het)])
    chu = b.them(112, [*_da_mua(105, B3), ('dat_don', 58, *B3), ('nhan', 55), ('dat_don', 12, *(2, 2, 1)), ('nhan', 9), ('toi', 0),
                       ('ghi_chu', 8, 'Khách rất thích, đã giới thiệu cho hai người bạn'), ('ho_so', dict(note='Khách thân thiết, ưu tiên gọi trước khi hết hàng'))], xung_ho='Bà', tuoi=63)
    for d in (28, 14):
        b.them(d + 4, [*tv(d + 2), ('dat_don', d, *GX), ('nhan', d - 3), ('toi', 0), ('ho_so', dict(gioi_thieu=chu.c['name']))], nguon=b.co_nguon('Giới thiệu'))
    for xh, tuoi, d in (('Ông', 68, 5), ('Bác', 59, 9), ('Chú', 55, 3), ('Em', 22, 7), ('Cô', 50, 2)):
        b.them(d + 1, [*tv(d, next(b.ly)), ('toi', 0), ('ho_so', dict(note=b.rd.choice(b.GHI_CHU)))], xung_ho=xh, tuoi=tuoi)
    for d, kenh, note in ((4, 'Facebook', 'Khách nhắn fanpage hỏi giá, đã trả lời'), (6, 'Facebook', 'Khách bình luận dưới bài viết, đã nhắn riêng'), (8, 'Khác', 'Gặp khách ở hội chợ, đã đưa tờ giới thiệu')):
        b.them(d + 1, [('goi_dau', d), ('nhan_tin', d - 1, kenh, 'Đã nói chuyện', note), ('tu_van', d - 2, next(b.ly)), ('toi', 0)])
    b.them(9, [('khong_nghe', 9), ('khong_nghe', 8), ('khong_nghe', 7), ('het_goi', 0)])

    # Quản lý chuyển khách cho người khác, nhân viên ghi chú và sửa hồ sơ
    b.them(12, [*tv(10), ('toi', 4), ('giao_lai', 4, b.sale[1], 'Sale mẫu 2'), ('toi', 0)], sale=0)
    b.them(7, [*tv(5, 'Hỏi người nhà'), ('toi', 2), ('giao_lai', 2, b.sale[2], 'Sale mẫu 3'), ('toi', 0)], sale=1)
    for d, viec, o in ((1, 'Khu vực: (trống) → TP. Vinh, Nghệ An', dict(area='TP. Vinh, Nghệ An')), (3, 'Giờ liên hệ: Buổi sáng → Sau 19h', dict(consent_time='Sau 19h')),
                       (5, 'Tuổi: (trống) → 45', {}), (0, f"Đang dùng: (trống) → {b.LOI['dang_dung']}", dict(current_product=b.LOI['dang_dung']))):
        b.them(d + 4, [*tv(d + 2, next(b.ly)), ('nk', d, 'Sửa hồ sơ', viec), ('ho_so', o), ('ghi_chu', d, b.rd.choice(b.GHI_CHU)), ('toi', 0)], tuoi=45)

    # Khách đang tới kỳ mua lại; đơn hủy, hoàn gần đây và sự cố để bảng Tiến trình của nhân viên nào cũng đủ cột
    for i, r in enumerate(MUA_LAI + n for n in (0, 1, 1, 2, 3, 4, 0, 2)):
        b.them(r + 7, [*_da_mua(r + 3, next(b.sp)), ('toi', r - MUA_LAI), ('ho_so', dict(remaining=b.LOI['con_it'][i % 2]))], sale=i % 3)
    for nv, o, hoan in ((0, 9, 'Hủy đơn'), (1, 11, 'Hủy đơn'), (2, 8, 'Hủy đơn'), (1, 12, 'Hoàn hàng')):
        b.them(o + 4, [*tv(o + 2), ('mua', o, G1, hoan), ('toi', 0 if nv else o - 2)], sale=nv)
    b.them(18, [*_da_mua(14, GX), ('su_co', 2, *b.SU_CO[7][:3])], sale=2)

    # Khách đã mua từ trước, nhập từ tệp: không tính doanh thu
    for tao, nhan, so_tien, mua in b.DON_CU:
        b.them(tao, [('don_cu', nhan, so_tien, mua), ('toi', 0)], nguon=b.co_nguon('Khác'))


def _nguoi_cu(b):
    """Data nguội chăm lại ở quý trước và đầu quý này; vài khách theo đủ mốc 30; vài khách cũ tự đặt đơn."""
    tuoi = b.bai([33, 38, 44, 51, 62, 71, 93])
    for i, d in enumerate(rai(36, 168, 93) + rai(10, 82, 56)):
        if i in (4, 15, 27, 40):
            v = [('cham_lai', d, 'Đã nói chuyện', 'Khách đồng ý mua thử'), ('mua', d, next(b.sp)), ('toi', 0)]
        elif i in (10, 31):
            v = [('cham_lai', d, 'Từ chối liên hệ')]
        elif i % 4 == 0:
            v = [('cham_lai', d, 'Không nghe máy'), ('toi', d - 5), ('nguoi',)]
        else:
            v = [('cham_lai', d), ('tu_van', d, next(b.ly)), ('toi', d - (32 if i % 3 == 0 else 16)), ('nguoi',)]
        tao, buoc = _lich_su(b, d + next(tuoi))
        b.them(tao, buoc + v)
    for d in (52, 47, 43, 40, 37, 34):  # theo đủ năm mốc sau khi chăm lại
        tao, buoc = _lich_su(b, d + next(tuoi))
        b.them(tao, [*buoc, ('cham_lai', d), ('tu_van', d, next(b.ly)), ('toi', 0)])
    for r, d in ((82, 14), (86, 9), (84, 40)):  # tự đặt, lần nói chuyện gần nhất quá 15 ngày
        b.them(r + 7, [*_da_mua(r + 3, G1), ('toi', d), ('mua', d, GX), ('toi', 0)])


def _nen(b):
    """Khách nền các tháng trước, để so tháng, so quý tăng ở mức tin được."""
    for so, a, z in ((50, 177, 148), (46, 146, 117), (36, 115, 86), (32, 84, 56), (34, 54, 31)):
        for i, d in enumerate(rai(so, a, z)):
            kieu = i % 12
            if kieu in (0, 3, 5, 8) or kieu == 10 and not 55 < d < 85:
                _theo(b, d, ('chot', b.rd.choice([1, 1, 3, 3, 7]), next(b.sp), 0, {3: 'Hủy đơn', 15: 'Hoàn hàng'}.get(i, '')), ('toi', 0))
            elif kieu in (6, 11) and d > 115:
                _theo(b, d, ('dat_don', d - 2, *next(b.sp)), ('nhan', d - 5), ('dat_don', d - 45, *next(b.sp)), ('nhan', d - 48), ('toi', 0))
            elif kieu == 1:
                b.them(d, [('ngung', d, 'Sai số', 'Người nghe máy không đăng ký')])
            elif kieu == 7:
                b.them(d, [('ngung', d, 'Không nhu cầu', 'Khách chỉ hỏi cho biết', next(b.ly))])
            else:
                _theo(b, d, ('toi', d - 16), ('nguoi',))


def _hom_nay(b, so):
    """Vài việc hôm nay đã làm xong, để màn Việc hôm nay và Dashboard thấy tiến độ trong ngày."""
    for k in b.ds:
        v = next((v for v in k.cho() if v['due'] == b.nay and v['kind'] in ('follow', 'cskh') and not v.get('gio')), None)
        if v and not any(x['due'] < b.nay for x in k.cho()) and not k.dang_di and not k.su and not k.phieu and not k.de_yen:
            k.lam(v, 0)
            so -= 1
            if not so:
                return


def nhan_xet(p, vp, bang):
    """Nhận xét theo đúng điểm: góp ý hai tiêu chí thấp nhất, khen tiêu chí cao nhất."""
    xep = sorted(p, key=lambda j: (p[j] / TOI_DA[int(j)], int(j)))
    yeu = [j for j in xep[:2] if p[j] < TOI_DA[int(j)]]
    return dict(comments=json.dumps({j: bang[int(j)][1] for j in yeu}, ensure_ascii=False), strength=bang[int(xep[-1])][0],
                improve='Có câu hứa chắc hiệu quả, không được nói như vậy' if vp == 'Có' else bang[int(xep[0])][1])


def _cham_diem(db, b):
    """Phiếu chấm rải 4 tháng: mỗi nhân viên một mức và tiến bộ dần, có phiếu vi phạm, phiếu cần kèm lại, phiếu mới chưa xem."""
    so = 9
    for nv, (dau, cuoi) in enumerate(((13, 4), (25, 11), (34, 18))):  # số điểm bị trừ, từ phiếu đầu tới phiếu gần nhất
        lan = rai(10, 118 - nv, 2 + nv)
        for i, ago in enumerate(lan):
            mat, diem = min(round(dau + (cuoi - dau) * i / 9) + b.rd.randint(-2, 2), sum(TOI_DA) - len(TOI_DA)), list(TOI_DA)
            nang = [j for j in range(len(diem)) for _ in range(3 if j in (nv + 1, 6) else 1)]  # mỗi người có điểm yếu riêng
            while mat > 0:
                j = b.rd.choice(nang)
                if diem[j] > 1:
                    diem[j] -= 1
                    mat -= 1
            vp = 'Có' if (nv, i) in ((2, 2), (1, 4)) else 'Không'
            p = {str(j): d for j, d in enumerate(diem)}
            tong, loai = xep_loai(p, vp)
            ngay = cong_ngay(b.nay, -ago)
            chen(db, 'scores', dict(
                user_id=b.sale[nv], reviewer_id=b.ql['id'], call_code=f'MAU-{so:02d}', call_date=ngay, points=json.dumps(p), violation=vp, total=tong, rank=loai, mau=1,
                **nhan_xet(p, vp, b.NHAN_XET),
                commitment=b.rd.choice(['Nghe lại 2 cuộc gọi tốt mỗi tuần', 'Tập trả lời câu hỏi về giá với quản lý', 'Ghi sẵn 3 câu hỏi trước khi gọi']),
                ngay_kem=b.nay if (nv, i) == (2, 9) else cong_ngay(ngay, 7) if loai in ('Chưa đạt', 'Không đạt') else '', seen_at=cong_ngay(ngay, 1) + 'T08:30:00' if ago > 6 else '', created=ngay + 'T17:00:00'))
            so += 1


def _bo_lich(db, b):
    """Hai khách bị nhân viên tự hủy việc cuối, để thấy dòng nhắc và bộ lọc "Chưa có lịch"."""
    con = 2
    for k in b.ds:
        v = db.execute("SELECT id,title,due FROM tasks WHERE customer_id=? AND status IN('cho','tam_dung')", (k.id,)).fetchall()
        if k.c['status'] == 'Đang Follow' and len(v) == 1 and v[0]['title'] == 'Hỏi thăm lại' and v[0]['due'] > cong_ngay(b.nay, 3) and k.sale != b.sale[con % 3]:
            db.execute("UPDATE tasks SET status='huy' WHERE id=?", (v[0]['id'],))
            rules.ghi(db, k.id, k.sale, 'he_thong', f"Hủy việc [{v[0]['title']}] ngày {ngay_vn(v[0]['due'])}")
            db.execute('UPDATE customers SET updated=? WHERE id=?', (bay_gio(), k.id))
            con -= 1
            if not con:
                return


def _marketing(db, b):
    """Bài đăng, camp, chi phí, nghiên cứu mẫu: mau=1, tên có (mẫu), link bịa. Tên camp trùng QUANG_CAO nên khách mẫu tự khớp; cố ý chừa một chiến dịch chưa gắn."""
    luc, uid = bay_gio(), b.ql['id']
    kenh = db.execute("SELECT id,ten FROM mkt_kenh WHERE nen='facebook' ORDER BY thu_tu,id LIMIT 3").fetchall()
    for i, (cd, gd, nhanh) in enumerate(b.BAI if kenh else []):
        ngay = cong_ngay(b.nay, i // 2 - 2)
        bid = chen(db, 'mkt_bai', dict(chu_de=cd + ' (mẫu)', giai_doan=mkt.GIAI_DOAN[gd], nhanh=nhanh, link=f'https://example.com/tu-lieu-mau/{i + 1}', nguoi=uid, created=luc, updated=luc, mau=1))
        for j, k in enumerate(kenh):
            hen = f"{ngay}T{('11:30', '12:30', '13:30')[j] if i % 2 == 0 else ('18:00', '19:00', '20:00')[j]}"
            tt = 'Đã đăng' if ngay < b.nay else 'Đã duyệt' if i % 2 == 0 else 'Chờ duyệt'
            chen(db, 'mkt_dang', dict(bai_id=bid, kenh_id=k['id'], caption=f"{cd}. Bài viết mẫu cho trang {k['ten']}.", hen=hen, trang_thai=tt,
                                      **(dict(link=f'https://example.com/bai-mau/{i + 1}-{j + 1}', dang_luc=hen) if tt == 'Đã đăng' else {})))
    for i, (nguon, nen, so, ns) in enumerate(b.CAMP):
        (ten, bai), ns = b.QUANG_CAO[nguon][so], b.tien(ns)
        o = dict(san_pham=b.cd['ba'][0], muc_tieu='Nhận tin nhắn', ngan_sach=ns, bat_dau=cong_ngay(b.nay, -45), hook=bai, content='Nội dung quảng cáo mẫu', cta='Gửi tin nhắn', video=f'https://example.com/video-mau/{i + 1}',
                 khop_video=True, tai_khoan='Tài khoản mẫu', page=kenh[0]['ten'] if kenh else 'Trang mẫu')
        cid = chen(db, 'mkt_camp', dict(ten=ten + ' (mẫu)', nen=nen, trang_thai='Đang chạy', o=json.dumps(o, ensure_ascii=False), khop=json.dumps([ten], ensure_ascii=False), nguoi=uid, created=luc, updated=luc, mau=1))
        db.execute('UPDATE mkt_camp SET ma=? WHERE id=?', (f'QC{cid:03d}', cid))
        db.executemany("INSERT INTO mkt_chi(camp_id,ngay,chi,nguoi,luc) VALUES(?,?,?,?,?)", [(cid, cong_ngay(b.nay, -n), round(ns * b.rd.uniform(.7, 1.1), -3), uid, luc) for n in range(45)])
    for i, (loai, td, y, ad) in enumerate(b.NGHIEN_CUU):
        chen(db, 'mkt_nghien_cuu', dict(loai=loai, tieu_de=td + ' (mẫu)', y=json.dumps(y, ensure_ascii=False), ap_dung=ad, link=f'https://example.com/nghien-cuu-mau/{i + 1}', nguoi=uid, ngay=cong_ngay(b.nay, -i * 3), ghim=i == 0, created=luc, mau=1))


def them(db, ql, sale, ds=(), lop=None):
    """Thêm bộ mẫu đầy đủ. ql: quản lý (dict), sale: id 3 nhân viên mẫu, ds: khách mẫu dựng sẵn ghi cùng lượt. Trả số khách đã thêm."""
    b = (lop or Bo)(db, ql, sale)
    b.da_co |= {k.c['name'] for k in ds}
    for nhom in (_cac_thang_truoc, _dang_theo, _data_moi, _data_nguoi, _khach_cu, _tinh_huong, _nguoi_cu, _nen):
        nhom(b)
    _hom_nay(b, 16)
    for k in b.ds:
        # Khách để nguội có hẹn hỏi thăm lại rải trong tháng tới, như quản lý chia lịch chăm lại
        if not k.c['dnc'] and k.c['status'] not in rules.DUNG_HAN and not any(v['status'] in ('cho', 'tam_dung') for v, _, _ in k.viec):
            k.them_viec('goi', 'Hỏi thăm lại', -b.rd.randint(1, 28))
        for v, _, _ in k.viec:
            v.pop('_nho', None)
    id_don = luu(db, [*ds, *b.ds])  # ghi một lượt để số khách, số đơn tăng dần theo ngày
    for p, k in sorted(((p, k) for k in b.ds for p in k.phieu), key=lambda x: x[0]['created']):
        chen(db, 'xin_giam', {**p, 'customer_id': k.id})
    for n, don, k in sorted(((n, d, k) for k in b.ds for n, d in k.nhat_ky), key=lambda x: x[0]['created']):
        chen(db, 'nhat_ky', {**n, 'chi_tiet': n['chi_tiet'].replace('#id', f"#{id_don.get(id(don))}"), 'customer_id': k.id})
    _cham_diem(db, b)
    hoan_tat(db)
    rules.quet(db)
    _bo_lich(db, b)
    _marketing(db, b)
    media_bo_mau.tao(db, ql['id'], sale)
    return len(ds) + len(b.ds)


def san_pham_mau(db):
    """Các món đang bán. Dự án chưa khai món nào thì thêm hàng mẫu khai ở hang_mau, hoặc năm món chung, cùng một combo, một khuyến mại chỉ áp cho chúng."""
    ds = rows(db.execute('SELECT * FROM san_pham WHERE dang_ban=1 ORDER BY thu_tu,ma'))
    if not ds:
        bt = {'mau_sac': ['Đen', 'Trắng', 'Xanh'], 'size': ['M', 'L', 'XL']}
        hang = [(s['ten'], s['gia']) for s in du_an.D['hang_mau']] or [(f'Sản phẩm {i}', g) for i, g in enumerate((290000, 350000, 190000, 450000, 250000), 1)]
        ba = {f'mau-{i}': 1 for i in range(1, min(3, len(hang)) + 1)}
        for i, (ten, gia) in enumerate(hang, 1):
            chen(db, 'san_pham', dict(ma=f'mau-{i}', ten=f'{ten} (mẫu)', ngan=ten[:40] if du_an.D['hang_mau'] else f'Mẫu {i}', gia=gia, gia_duyet=1, gia_von=round(gia * .4, -3), thu_tu=i,
                                      **{k: json.dumps(bt[k], ensure_ascii=False) for k in du_an.D['bien_the']}))
        ma = json.dumps([f'mau-{i}' for i in range(1, len(hang) + 1)])
        chen(db, 'uu_dai', dict(loai='combo', ten='Bộ ba tiết kiệm (mẫu)', kieu='gia', gia_tri=round(sum(g for _, g in hang[:3]) * .9, -4), dong=json.dumps(ba), created=bay_gio()))
        chen(db, 'uu_dai', dict(loai='km', ten='Miễn phí giao từ 500.000đ (mẫu)', kieu='ship', ma=ma, tu_tien=500000, created=bay_gio()))
        ds = rows(db.execute('SELECT * FROM san_pham WHERE dang_ban=1 ORDER BY thu_tu,ma'))
    for s in ds:
        s.update({k: json.loads(s[k] or '[]') for k in ('mau_sac', 'size')}, ten=s['ten'] or s['ma'])
    return ds


def _kenh_mau(db, sale):
    """Chưa có kênh nào thì thêm ba kênh mẫu để màn Nội dung có lịch đăng."""
    if not db.execute('SELECT 1 FROM mkt_kenh').fetchone():
        for i, (ten, nen, gio) in enumerate((('Trang chính', 'facebook', '11:30, 20:00'), ('Trang bán hàng', 'facebook', '12:30, 19:00'), ('Kênh video', 'tiktok', '18:00'))):
            chen(db, 'mkt_kenh', dict(ten=f'{ten} (mẫu)', nen=nen, chi_tieu=1, gio=gio, phu_trach=sale[i], thu_tu=i))


def _goi_xac_nhan(db):
    """Đơn mới: vài đơn đã gọi xác nhận, vài đơn chưa nghe máy, để màn Đơn hàng có đủ nhãn."""
    for i, (oid, uid, luc) in enumerate(db.execute("SELECT o.id,o.user_id,o.created FROM orders o JOIN customers c ON c.id=o.customer_id WHERE c.mau=1 AND o.status='Chờ giao' ORDER BY o.id").fetchall()):
        tt, ghi = (('da_xac_nhan', 'Khách xác nhận, giao giờ hành chính'), ('khong_nghe', 'Gọi hai lần chưa nghe'), ('chua', ''))[i % 3]
        if tt != 'chua':
            chen(db, 'don_xl', dict(order_id=oid, goi_tt=tt, goi_lan=1 + i % 2, goi_luc=luc, goi_boi=uid, goi_ghi=ghi))
            chen(db, 'don_goi', dict(order_id=oid, tt=tt, ghi=ghi, user_id=uid, luc=luc))


def tao(db, ql):
    """Bộ mẫu chung. ql: người đang bấm (dict có id, name), đứng tên quản lý trong dữ liệu mẫu. Trả số khách đã tạo."""
    sale = [chen(db, 'users', dict(name=f'Sale mẫu {i}', role='sale', active=1, mau=1)) for i in (1, 2, 3)]
    _kenh_mau(db, sale)
    so = them(db, ql, sale)
    _goi_xac_nhan(db)
    return so
