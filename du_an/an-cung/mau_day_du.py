"""Bộ dữ liệu mẫu đầy đủ của An Cung: khoảng 600 khách bịa, hơn 6 tháng. mau.tao gọi hàm them(). Cách dựng ở crm/mau_bo.py, ở đây chỉ có lời và tình huống riêng về tóc, da đầu."""
from crm import mau_bo
from crm.mau_bo import G1
from crm.mau_khach import KhachChay

from .luat import VIEC_KHAM
from .mau import NHAN_XET, Toc, doc_cd

NOI = {
    1: ['Khách trả lời Zalo, hỏi thêm về cách dùng', 'Khách đã xem thông tin, hỏi giá trọn bộ'],
    3: ['Đã giải đáp thành phần, khách nói để xem thêm', 'Khách hỏi về mùi thảo mộc, đã mô tả', 'Khách còn băn khoăn, đã gửi thêm hình sản phẩm'],
    7: ['Đã chia sẻ cách gội và sấy đúng, khách cảm ơn', 'Khách kể thói quen gội buổi tối, đã góp ý cách sấy'],
    15: ['Hỏi lại tình trạng tóc, khách vẫn dùng chai cũ', 'Khách nói đợt này bận, vẫn quan tâm'],
    30: ['Hỏi thăm lại, khách nói khi nào hết sẽ gọi', 'Khách nhớ An Cung, chưa có nhu cầu ngay']}
NOI_CS = {
    0: ['Đã hướng dẫn cách dùng, khách nắm được'], 7: ['Khách dùng tuần đầu thấy hợp mùi', 'Khách hỏi lượng dùng mỗi lần, đã hướng dẫn'],
    15: ['Khách dùng đều 3 lần mỗi tuần', 'Khách hay quên ủ xả, đã nhắc'], 30: ['Khách hài lòng, còn khoảng nửa chai', 'Khách dùng tiết kiệm, còn nhiều'],
    45: ['Khách sắp hết, đang cân nhắc mua thêm', 'Khách còn dùng được chừng hai tuần'], 90: ['Hỏi thăm, khách vẫn dùng đều', 'Khách vừa mua loại khác dùng xen kẽ']}
NOI_GOI = ['Hỏi thăm lại, khách vẫn nhớ An Cung', 'Khách nói đang dùng nốt chai cũ', 'Khách muốn xem lại thông tin sản phẩm', 'Khách chưa quyết, xin thêm thời gian']


class KC(Toc, KhachChay):
    def loi_noi(self, loai, m):
        return (NOI_CS if loai == 'cskh' else NOI)[m] if loai in ('follow', 'cskh') else NOI_GOI

    def sua_loi(self, note):
        return NOI_CS[15][0] if 'ủ xả' in note and not self.co_xa() else note

    def kham(self, ago, hoi):
        """Da đầu có dấu hiệu lạ: dừng bán, hẹn hỏi kết quả khám."""
        self.khai_thac(ago)
        self.c['can_kham'] = 1
        self.ghi(self.sale, 'he_thong', 'Da đầu có dấu hiệu cần khám: dừng tư vấn mua, khuyên khách khám da liễu')
        self.hen(VIEC_KHAM, hoi)

    def on_dinh(self, ago):
        self.luc(ago)
        self.lien_he(self.viec_goi(), 'Gọi điện', 'Đã nói chuyện', 'Khách đã khám, bác sĩ nói da đầu ổn, dùng dầu gội dịu nhẹ được')
        self.c['scalp_ok'] = 1
        self.ghi(self.sale, 'he_thong', 'Da đầu đã ổn định')


class BoToc(mau_bo.Bo):
    LOP, NHAN_XET, LO = KC, NHAN_XET, 'AC26'
    NGUON = ['Facebook Ads'] * 9 + ['TikTok'] * 6 + ['Zalo'] * 3 + ['Website'] * 2 + ['Giới thiệu'] * 3 + ['Khác']
    QUANG_CAO = {'Facebook Ads': [('Thảo mộc cung đình', 'Bài viết: 5 vị thảo mộc trong dầu gội'), ('Bộ ba chăm tóc', 'Ảnh bộ ba gội, xả, xịt'),
                                  ('Gội thảo mộc mỗi ngày', 'Video khách chia sẻ cách gội')],
                 'TikTok': [('Video gội đầu thảo mộc', 'Clip gội đầu 30 giây'), ('Livestream tối thứ Năm', 'Livestream hỏi đáp chăm tóc')],
                 'Zalo': [('Tin nhắn Zalo OA', 'Tin nhắc chăm tóc cuối tuần')], 'Website': [('Mẫu đăng ký tư vấn', 'Trang sản phẩm dầu gội')]}
    LY = ['Giá cao'] * 6 + ['Để suy nghĩ thêm'] * 5 + ['Đang dùng loại khác'] * 4 + ['Hỏi người nhà'] * 3 + ['Muốn thử trước'] * 3 + ['Mất niềm tin'] * 2 \
        + ['Chưa biết thương hiệu'] * 2 + ['Sợ kích ứng', 'Cần giấy tờ, nguồn gốc', 'Hỏi thành phần', 'Kỳ vọng hiệu quả nhanh', 'Muốn mọc tóc, hết bạc',
                                           'Sợ mua nhiều dùng không hết', 'Lo đổi trả', 'Khác']

    GHI_CHU = ['Khách thích nhắn Zalo hơn gọi điện', 'Khách hay đi công tác, gọi buổi tối', 'Khách mua cho cả mẹ dùng cùng', 'Giọng khách nhỏ, cần nói chậm',
               'Khách hỏi kỹ thành phần, nên gửi thêm hình nhãn chai', 'Nhà có con nhỏ, tránh gọi giờ trưa']
    CAMP = [('Facebook Ads', 'facebook', 0, 250000), ('Facebook Ads', 'facebook', 1, 150000), ('TikTok', 'tiktok', 0, 120000)]
    LOI = {**mau_bo.Bo.LOI, 'ke_ky': 'Khách kể kỹ tình trạng tóc', 'mua_thu': 'Khách đồng ý mua thử một chai', 'het_cu': 'Khách dùng hết chai cũ, đồng ý mua thử',
           'gui_huong_dan': 'Gửi video cách ủ xả cho khách', 'gui_hinh': 'Gửi hình nhãn chai có thành phần', 'dang_dung': 'dầu gội siêu thị', 'con_it': ('Còn khoảng 1/4 chai', 'Sắp hết')}
    SU_CO = [('Dầu gội', 'Nặng', 'Khách nổi mẩn đỏ ở trán và gáy sau khi gội, đã dặn ngưng dùng và đi khám', None),
             ('Xịt dưỡng', 'Nhẹ', 'Khách báo vòi xịt bị kẹt, không ra sản phẩm', None),
             ('Dầu xả', 'Nhẹ', 'Nắp chai bị nứt khi nhận, chảy ra ngoài hộp', (22, 'Đã gửi chai mới, khách nhận và hài lòng')),
             ('Dầu gội', 'Vừa', 'Khách thấy ngứa da đầu sau tuần đầu', (26, 'Khách ngưng dùng 3 ngày, hết ngứa, đã dặn nếu ngứa lại thì dừng hẳn và đi khám')),
             ('Xịt dưỡng', 'Nhẹ', 'Khách thấy tóc bết khi xịt nhiều', (46, 'Đã hướng dẫn xịt lượng ít vào thân tóc')),
             ('Dầu gội', 'Nặng', 'Khách đỏ rát da đầu, có tiền sử dị ứng thảo mộc', (55, 'Khách đã đi khám da liễu, ngưng dùng hẳn, không tư vấn mua thêm')),
             ('Dầu xả', 'Nhẹ', 'Khách nhận thiếu một chai trong đơn', (93, 'Đã gửi bù chai thiếu')),
             ('Dầu xả', 'Vừa', 'Khách thấy ngứa gáy sau khi ủ xả', None)]
    DON_CU = [(40, 52, 640000, '2 chai dầu gội'), (40, 75, 939000, 'Bộ ba gội, xả, xịt'), (40, 44, 320000, '1 chai dầu gội'), (40, 130, 619000, 'Gội và xịt')]
    BAI = [('Vườn bồ kết và chuyện nấu nước gội', 0, 'Nguồn gốc'), ('Thói quen gội đầu của mẹ và bà', 1, 'Ký ức'), ('Cách gội đúng cho tóc khô xơ', 2, 'Hướng dẫn'),
               ('Khách kể lại sau một tháng dùng', 3, 'Khách nói'), ('Dùng bộ gội, xả, xịt theo thứ tự nào', 2, 'Hướng dẫn'), ('Khi nào nên lấy chai tiếp theo', 4, 'Nhắc dùng')]
    NGHIEN_CUU = [('Khách hàng', 'Khách hỏi gì trước khi mua', ['Hỏi mùi và cách dùng nhiều nhất', 'Muốn xem người thật dùng'], 'Quay video hướng dẫn 30 giây'),
                  ('Đối thủ', 'Cách một nhãn dầu gội khác nuôi kênh', ['Đăng đều hai bài mỗi ngày'], 'Giữ lịch 11:30 và 20:00')]

    def khai(self):
        """Nguồn, lý do, chiến dịch đã viết sẵn ở trên."""

    def doc_cd(self, db):
        return doc_cd(db)

    def cho_khach(self):
        return self.cd

    def tien(self, n):
        return n

    def nhu_cau(self):
        return self.rd.choice([['rung'], ['kho'], ['bet'], ['gau'], ['bac'], ['rung', 'kho'], ['bet', 'gau'], ['bac', 'rung']])

    def rieng(self, tv):
        # Da đầu cần khám: đang chờ kết quả, đã ổn rồi mua
        self.them(6, [('goi_dau', 5, 'Khách kể da đầu nổi mụn, đau khi chạm'), ('kham', 5, -2)], gu=['viem'])
        self.them(3, [('goi_dau', 2, 'Khách có vết trầy ở da đầu'), ('kham', 2, -5)], gu=['gau'])
        self.them(48, [('goi_dau', 47), ('kham', 47, 40), ('on_dinh', 40), ('tu_van', 40), ('dat_don', 38, *G1), ('nhan', 35), ('toi', 0)], gu=['viem'])


def them(db, ql, sale, ds=()):
    return mau_bo.them(db, ql, sale, ds, BoToc)
