"""Bộ dữ liệu mẫu đầy đủ: khoảng 600 khách bịa, hơn 6 tháng, đủ mọi màn và mọi tình huống. mau.tao gọi hàm them().

Ngày luôn tính lùi từ hôm nay nên tạo lúc nào số cũng mới. Mọi khách có "(mẫu)" sau tên, SĐT 000000xxxx, mau=1,
nên nút Xóa dữ liệu mẫu dọn sạch. Nhật ký chỉ ghi việc của nhân viên mẫu, không ghi thay quản lý thật.
"""
import datetime as dt
import json
import random

from crm import marketing as mkt
from crm import rules
from crm.api_diem import TOI_DA, xep_loai
from crm.core import MOC_CSKH, bay_gio, chen, cong_ngay, hom_nay, ngay_vn, tien

from .luat import VIEC_KHAM
from .mau import DUNG, K, _luu, doc_cd, hoan_tat, nhan_xet

G1, GX, GT, B3 = (1, 0, 0), (1, 1, 0), (1, 0, 1), (1, 1, 1)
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


class KC(K):
    """K có thêm: làm việc đến hạn với kết quả lẫn lộn như thật, chốt đơn tại một mốc, để nguội rồi chăm lại."""

    def __init__(self, *a):
        self.dang_di, self.phieu, self.nhat_ky = False, [], []  # đơn đang đi; phiếu xin giảm giá; dòng nhật ký
        self.co_dinh = any(b[0] in ('chot', 'tu_choi') for b in a[-1])  # có bước hẹn theo mốc thì khách không hẹn ngày khác
        super().__init__(*a)

    def cach(self, ngay):
        return (dt.date.fromisoformat(self.nay) - dt.date.fromisoformat(ngay)).days

    def cho(self):
        return [v for v, _, _ in self.viec if v['kind'] in DUNG and v['status'] == 'cho']

    def lam(self, v, ago, kq=None, note=''):
        self.luc(ago)
        m, loai, r = v['milestone'], v['kind'], self.rd.random()
        cskh = loai == 'cskh'
        if cskh and m == 45:
            self.den_ky()
        if kq is None:
            if loai == 'cskh' and m == 0:
                kq = 'Đã nói chuyện'
            elif loai == 'follow' and m == 1:
                kq = 'Đã gửi tin nhắn' if r < .6 else 'Đã nói chuyện'
            elif r < .66 or v.get('_nho', 0) >= 2:
                kq = 'Đã nói chuyện' if r < .66 else 'Đã gửi tin nhắn'
            elif r < .86:
                kq = 'Không nghe máy'
            elif r < .94 or cskh or self.co_dinh:
                kq = 'Đã gửi tin nhắn'
            else:
                kq = 'Khách hẹn gọi lại'
        kenh = 'Zalo' if kq == 'Đã gửi tin nhắn' or (kq == 'Đã nói chuyện' and m in (1, 7, 15)) else 'Gọi điện'
        note = note or {'Không nghe máy': 'Chuông đổ, không ai nghe', 'Đã gửi tin nhắn': 'Đã gửi thông tin qua Zalo, chờ khách trả lời',
                        'Khách hẹn gọi lại': 'Khách đang bận, xin gọi lại hôm khác'}.get(kq) or \
            self.rd.choice((NOI_CS if cskh else NOI)[m] if loai in ('follow', 'cskh') else NOI_GOI)
        if 'ủ xả' in note and not self.co_xa():
            note = NOI_CS[15][0]
        self.lien_he(v, kenh, kq, note)
        if kq == 'Không nghe máy':
            self.c['miss_count'] += 1
            if self.c['status'] in ('Data mới', 'Đã liên hệ'):
                self.dat('Không nghe máy')
            if loai in ('follow', 'cskh'):  # như rules._nho_may: dời mốc, không tính là xong
                v.update(status='cho', done_at=None, result='', due=self.ngay(ago - 1), _nho=v.get('_nho', 0) + 1)
            elif self.c['miss_count'] < self.cd['so_lan_goi_nho']:
                self.them_viec('goi', f"Gọi lại lần {self.c['miss_count'] + 1}", ago - 1)
            else:
                self.them_viec('goi', 'Nhắn Zalo hoặc gọi thử lại', ago - 7)
            return
        if kq != 'Đã gửi tin nhắn':
            self.c['miss_count'] = 0
            if self.c['status'] in ('Data mới', 'Không nghe máy'):
                self.dat('Đã liên hệ')
        if cskh and self.c['status'] == 'Giao hàng thành công':
            self.dat('Đang CSKH')
        if cskh and m == 45:
            self.xong_ky()
        if loai == 'follow' and self.c['status'] == 'Đã tư vấn giải pháp':
            self.dat('Đang Follow')
        if kq == 'Khách hẹn gọi lại':
            hen = ago - self.rd.randint(2, 4)
            self.huy('goi')
            for x in self.cho():
                if x['kind'] == 'follow' and x['due'] <= self.ngay(hen):
                    x['status'] = 'huy'
            self.them_viec('goi', 'Gọi lại theo hẹn', hen)
        elif not self.cho():
            self.them_viec('goi', *(('Hỏi thăm định kỳ, gợi ý mua lại', ago - 60) if cskh else ('Hỏi thăm lại', ago - 30)))

    def toi(self, ago, chua=0):
        """Làm mọi việc tới hạn trước ngày đó; thỉnh thoảng làm trễ một hai ngày, thỉnh thoảng có việc bị dời hẹn."""
        while not self.dang_di:
            ds = sorted((v for v in self.cho() if v['due'] < self.ngay(ago)), key=lambda v: v['due'])
            if not ds:
                return
            v, c = ds[0], self.cach(ds[0]['due'])
            if self.rd.random() < .07 and v.get('so_lan_doi', 0) < 1:
                v['so_lan_doi'] = 1
            lam = max(c - (self.rd.randint(1, 2) if self.rd.random() < .13 else 0), ago + 1)
            if any(x is not v and x['kind'] == v['kind'] and v['kind'] in ('follow', 'cskh') and x['due'] <= self.ngay(lam) for x in self.cho()):
                v.update(status='huy', result='Gộp vào mốc sau', tre=1)  # như rules.quet: mỗi ngày chỉ làm mốc gần nhất
                continue
            self.lam(v, lam)

    def _moc(self, m):
        v = min((v for v in self.cho() if v['milestone'] == m), key=lambda v: v['due'])
        self.toi(self.cach(v['due']))
        v = next(v for v in self.cho() if v['milestone'] == m)
        assert self.cach(v['due']) >= 0, 'mốc nằm ở tương lai'
        return v, self.cach(v['due'])

    def chot(self, m, sp, sau=0, hoan=''):
        v, c = self._moc(m)
        self.lam(v, c, 'Đã nói chuyện', 'Khách đồng ý đặt hàng' if not sau else 'Khách ưng, hẹn mai chốt số lượng')
        self.mua(max(c - sau, 0), sp, hoan)

    def mua(self, o, sp, hoan=''):
        self.dat_don(o, *sp, self.rd.choice(['COD', 'COD', 'COD', 'Chuyển khoản']))
        self.dang_di = True
        if hoan and o >= 6:
            if hoan == 'Hủy đơn':
                self.bo_don(o - 1, hoan, ('Khách đổi ý', 'Đặt trùng đơn', 'Không liên lạc được')[o % 3])
            else:
                self.di_giao(o - 1)
                self.bo_don(o - 5, hoan, ('Khách không nhận hàng', 'Không liên lạc được khi giao')[o % 2])
            self.dang_di = False
            if not self.cho():
                self.them_viec('goi', f'Hỏi lý do {hoan.lower()}, hẹn bước tiếp', self.cach(self.t.date().isoformat()) - 1)
        elif o >= 4:
            self.nhan(o - self.rd.choice([3, 4]))
            self.dang_di = False
        elif o >= 2:
            self.di_giao(o - 1)

    def tu_choi(self, m, kq='Từ chối liên hệ', note='Khách không muốn nhận thêm cuộc gọi'):
        v, c = self._moc(m)
        self._dung(v, c, kq, note)

    def _dung(self, v, ago, kq, note):
        self.luc(ago)
        self.lien_he(v, 'Gọi điện', kq, note)
        self.huy(*DUNG)
        if kq == 'Từ chối liên hệ':
            self.c.update(dnc=1, consent='Từ chối')
        else:
            self.c['tu_van_dau'] = ''
        self.dat(kq, ly_do=note)

    def nguoi(self):
        """Bỏ quên: các việc cũ bị hủy, không ai gọi cho tới đợt chăm lại."""
        self.huy(*DUNG)

    def bo_quen(self, ago):
        self.nguoi()
        self.them_viec('goi', 'Hỏi thăm lại', ago)

    def cham_lai(self, ago, kq='Đã nói chuyện', note=''):
        self.nguoi()
        self.them_viec('goi', 'Hỏi thăm lại', ago + (self.rd.randint(1, 3) if self.rd.random() < .15 else 0))
        v = self.cho()[-1]
        if kq in ('Từ chối liên hệ', 'Không nhu cầu'):
            return self._dung(v, ago, kq, note or 'Khách không muốn nhận thêm cuộc gọi')
        self.lam(v, ago, kq, note)

    def nho(self, ly):
        self.c['lost_reason'] = ly

    # ---------- Các tình huống riêng cho từng tính năng ----------
    def nhan(self, ago):
        super().nhan(ago)
        self.dang_di = False

    def ho_so(self, o):
        self.c.update(o)

    def ghi_chu(self, ago, noi_dung):
        self.luc(ago)
        self.ghi(self.sale, 'ghi_chu', noi_dung)

    def nk(self, ago, viec, chi_tiet, don=None):
        """Dòng nhật ký do nhân viên mẫu làm."""
        self.nhat_ky.append((dict(user_id=self.sale, viec=viec, chi_tiet=chi_tiet, created=self.luc(ago)), self.don[-1] if don else None))

    def sua_dia_chi(self, ago):
        d, cu = self.don[-1], self.don[-1]['address']
        d['address'] = f"Số 108 đường Mẫu, {self.c['area']}"
        mo_ta = f"Địa chỉ: {cu} → {d['address']}"
        self.nk(ago, 'Sửa đơn', f'#id: {mo_ta}', True)
        self.ghi(self.sale, 'don', f'Sửa đơn #id. {mo_ta}', d['status'], d)

    def het_goi(self, ngay):
        self.huy('goi')
        self.them_viec('goi', 'Nhắn Zalo hoặc gọi thử lại', ngay)

    def nhan_tin(self, ago, kenh, kq, note):
        """Liên hệ qua Facebook, kênh khác; không gắn việc nào."""
        self.luc(ago)
        self.lien_he(None, kenh, kq, note)

    def viec_rieng(self, ago, ten, ngay, gio=''):
        """Nhân viên tự thêm một việc, có thể kèm giờ hẹn."""
        self.luc(ago)
        self.ghi(self.sale, 'he_thong', f'Thêm việc [{ten}] ngày {ngay_vn(self.ngay(ngay))}')
        self.them_viec('khac', ten, ngay)
        self.viec[-1][0]['gio'] = gio

    def hen_gio(self, ago, ten, ngay, gio):
        """Khách hẹn gọi lại đúng ngày giờ."""
        self.luc(ago)
        self.lien_he(self.viec_goi(), 'Gọi điện', 'Khách hẹn gọi lại', 'Khách xin gọi lại đúng giờ hẹn')
        if self.c['status'] in ('Data mới', 'Không nghe máy'):
            self.dat('Đã liên hệ')
        self.hen(ten, ngay)
        self.viec[-1][0]['gio'] = gio

    def doi_viec(self, ago, toi, lan=1):
        """Dời việc gần nhất sang ngày khác; lan = tổng số lần đã dời."""
        self.luc(ago)
        v = min(self.cho(), key=lambda v: v['due'])
        self.ghi(self.sale, 'he_thong', f"Dời việc [{v['title']}]: {ngay_vn(v['due'])} → {ngay_vn(self.ngay(toi))}")
        v.update(due=self.ngay(toi), so_lan_doi=lan, tre=int(v['due'] < self.ngay(ago)))

    def giao_lai(self, ago, sale, ten):
        """Quản lý chuyển khách cho nhân viên khác."""
        self.luc(ago)
        self.ghi(self.ql['id'], 'he_thong', f'Giao cho {ten}')
        self.sale = self.c['owner_id'] = sale
        for v, _, _ in self.viec:
            if v['status'] in ('cho', 'tam_dung') and v['kind'] != 'su_co':
                v['owner_id'] = sale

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

    def xin(self, ago, giam, ly_do, kq='', sau=0):
        """Xin duyệt giảm giá. kq: '' chờ duyệt, 'duyet', 'tu_choi'. sau = số ngày tới lúc duyệt."""
        p = dict(user_id=self.sale, discount=giam, ly_do=ly_do, status=kq or 'cho', created=self.luc(ago))
        self.ghi(self.sale, 'don', f'Xin duyệt giảm {tien(giam)}: {ly_do}', 'Chờ duyệt')
        if kq:
            p.update(reviewer_id=self.ql['id'], decided_at=self.luc(ago - sau))
            chu = 'Đồng ý' if kq == 'duyet' else 'Không đồng ý'
            self.ghi(self.ql['id'], 'don', f'{chu} giảm {tien(giam)}', chu)
        self.phieu.append(p)

    def don_giam(self, ago, sp, giam, pay='COD', eta=3):
        """Đơn có giảm giá, dùng phiếu đã duyệt."""
        self.dat_don(ago, *sp, pay, eta)
        d, p = self.don[-1], next(p for p in self.phieu if p['status'] == 'duyet')
        p['status'] = 'da_dung'
        cu = tien(d['total'])
        d.update(discount=giam, total=d['total'] - giam, duyet_boi=self.ql['id'])
        for h, don, _ in self.hd:
            if don is d and h['type'] == 'don':
                h['content'] = h['content'].replace(f'tổng {cu}', f"giảm {tien(giam)}, tổng {tien(d['total'])}")
        self.dang_di = True

    def o_don(self, o):
        self.don[-1].update(o)

    def don_moi(self, ago, sp, pay='COD', eta=3):
        self.dat_don(ago, *sp, pay, eta)
        self.dang_di = True

    def thu(self, ago):
        """Ghi nhận đã thu tiền đơn gần nhất."""
        d = self.don[-1]
        d['paid_at'] = self.luc(ago)
        self.ghi(self.sale, 'don', f"Đơn #id: đã thu {tien(d['total'])}", d['status'], d)
        self.nk(ago, 'Thu tiền', '#id: đã thu', True)

    def don_cu(self, nhan, so_tien, mua):
        """Khách đã mua từ trước khi dùng phần mềm, nhập từ tệp (đơn cu=1, không tính doanh thu)."""
        self.viec, self.hd = [], []
        n = self.ngay(nhan)
        d = dict(user_id=self.sale, created_by=self.sale, subtotal=so_tien, total=so_tien, receiver=self.c['name'],
                 address=self.c['area'], pay='COD', eta=n, note=mua, status='Giao thành công', created=n + 'T00:00:00', delivered=n, paid_at=n, closed_at=n, cu=1)
        self.don.append(d)
        self.ghi(self.sale, 'he_thong', 'Nhập từ tệp, khách đã mua (đơn cũ #id)', '', d)
        self.dat('Đang CSKH')
        tao = self.c['created'][:10]
        qua = [m for m in MOC_CSKH if self.ngay(nhan - m) < tao]
        giu = [] if any(self.ngay(nhan - m) == tao for m in MOC_CSKH) else qua[-1:]  # như rules._len_lich
        for m in [*giu, *(m for m in MOC_CSKH if m not in qua)]:
            self.them_viec('cskh', MOC_CSKH[m], nhan - m if m not in qua else self.cach(tao), m, d)
        self.nk(self.cach(tao), 'Nhập khách từ tệp', '1 khách')

    def lo(self, ma, xay_ra=None):
        self.su[-1].update(lot=ma, **({'occurred': self.ngay(xay_ra)} if xay_ra is not None else {}))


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


class Bo:
    """Gom các khách sẽ tạo. Rút ngẫu nhiên có hạt giống cố định nên lần nào cũng ra cùng một bộ."""

    def __init__(self, db, ql, sale):
        self.rd, self.cd, self.nay, self.ql, self.sale = random.Random(2412), doc_cd(db), hom_nay(), ql, sale
        # Không ghi giờ quá 17:30 dù tạo mẫu vào buổi tối
        self.gio = min(dt.datetime.fromisoformat(self.nay + 'T17:30:00'), dt.datetime.fromisoformat(bay_gio()))
        self.da_co = {r[0] for r in db.execute('SELECT name FROM customers')}
        self.ds = []
        self.nguon, self.ly, self.khu = self.bai(NGUON), self.bai(LY), self.bai(KHU)
        self.chia = self.bai([0, 0, 0, 0, 1, 1, 1, 2, 2, 2])
        self.sp = self.bai([G1, GX, GT, B3, G1, GX, GT, B3, (2, 1, 0), (0, 1, 1), (2, 2, 1), (3, 0, 0), (0, 0, 1)])
        self.tuoi_nguoi = self.bai([32, 36, 41, 45, 52, 57, 63, 70, 78, 86, 95, 110, 135])

    def bai(self, ds):
        """Rút hết một lượt mới lặp, nên giá trị hiếm nào cũng có mặt."""
        while True:
            x = ds[:]
            self.rd.shuffle(x)
            yield from x

    def them(self, tao, buoc, nguon=None, xung_ho=None, toc=None, sale=-1, tuoi=None):
        rd = self.rd
        while True:
            nam = xung_ho in ('Anh', 'Chú', 'Ông') or (not xung_ho and rd.random() < .15)
            ten = f'{rd.choice(HO)} {rd.choice(NAM if nam else NU)}'
            if ten + ' (mẫu)' not in self.da_co:
                break
        self.da_co.add(ten + ' (mẫu)')
        toc = toc or rd.choice([['rung'], ['kho'], ['bet'], ['gau'], ['bac'], ['rung', 'kho'], ['bet', 'gau'], ['bac', 'rung']])
        tuoi = tuoi or rd.randint(26, 61)
        xung_ho = xung_ho or (('Anh' if tuoi < 55 else 'Chú') if nam else 'Chị' if tuoi < 48 else 'Cô')
        nv = next(self.chia) if sale == -1 else sale
        ng = nguon or next(self.nguon)
        k = KC(rd, self.cd, self.nay, self.gio, self.ql, None if nv is None else self.sale[nv], ten,
               xung_ho, next(self.khu), str(tuoi), ng, toc, tao, buoc)
        if ng in QUANG_CAO:
            k.c['campaign'], k.c['ad_content'] = rd.choice(QUANG_CAO[ng])
        if rd.random() < .12:
            k.c.setdefault('note', rd.choice(GHI_CHU))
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
        b.them(d + 1, [('goi_dau', d, 'Khách kể kỹ tình trạng tóc'), ('khai_thac', d), ('hen', 'Tư vấn bộ phù hợp', d - 1)])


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
            v = [('cham_lai', d, 'Đã nói chuyện', 'Khách dùng hết chai cũ, đồng ý mua thử'), ('mua', d, next(b.sp)), ('toi', 0)]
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
            v = [('cham_lai', d, 'Đã nói chuyện', 'Khách đồng ý mua thử một chai'), ('mua', d, next(b.sp)), ('toi', 0)]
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
        b.them(d + 1, [*tv(d), ('toi', 0), ('xin', 0, giam, ly)])
    b.them(8, [*tv(7), ('toi', 0), ('xin', 1, 60000, 'Khách lấy hai bộ cho gia đình', 'duyet', 0)])
    for d, giam, sp, ly in ((12, 50000, B3, 'Khách mua bộ ba lần đầu'), (33, 90000, (2, 2, 1), 'Khách mua cho cả nhà'), (64, 60000, (2, 1, 0), 'Khách quen giới thiệu')):
        b.them(d + 4, [*tv(d + 3), ('toi', d), ('xin', d, giam, ly, 'duyet', 0), ('don_giam', d, sp, giam), ('nhan', d - 3), ('toi', 0)])
    b.them(4, [*tv(3), ('toi', 1), ('xin', 1, 39000, 'Khách lấy bộ ba, xin tròn tiền', 'duyet', 0), ('don_giam', 1, B3, 39000, 'Chuyển khoản')])
    for d, giam in ((13, 300000), (26, 200000)):
        b.them(d + 4, [*tv(d + 3), ('toi', d), ('xin', d, giam, 'Khách đòi giảm mạnh mới mua', 'tu_choi', 0), ('toi', 0)])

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
    for r, su, xong in (
            (12, (1, 'Dầu gội', 'Nặng', 'Khách nổi mẩn đỏ ở trán và gáy sau khi gội, đã dặn ngưng dùng và đi khám'), None),
            (16, (3, 'Xịt dưỡng', 'Nhẹ', 'Khách báo vòi xịt bị kẹt, không ra sản phẩm'), None),
            (25, (24, 'Dầu xả', 'Nhẹ', 'Nắp chai bị nứt khi nhận, chảy ra ngoài hộp'), (22, 'Đã gửi chai mới, khách nhận và hài lòng')),
            (38, (30, 'Dầu gội', 'Vừa', 'Khách thấy ngứa da đầu sau tuần đầu'), (26, 'Khách ngưng dùng 3 ngày, hết ngứa, đã dặn nếu ngứa lại thì dừng hẳn và đi khám')),
            (52, (47, 'Xịt dưỡng', 'Nhẹ', 'Khách thấy tóc bết khi xịt nhiều'), (46, 'Đã hướng dẫn xịt lượng ít vào thân tóc')),
            (70, (61, 'Dầu gội', 'Nặng', 'Khách đỏ rát da đầu, có tiền sử dị ứng thảo mộc'), (55, 'Khách đã đi khám da liễu, ngưng dùng hẳn, không tư vấn mua thêm')),
            (96, (95, 'Dầu xả', 'Nhẹ', 'Khách nhận thiếu một chai trong đơn'), (93, 'Đã gửi bù chai thiếu'))):
        b.them(r + 7, [*_da_mua(r + 3, B3), ('su_co', *su), ('lo', f'AC26{r:02d}', su[0] + 1), *([('xong_su_co', *xong), ('nguoi',) if su[2] == 'Nặng' else ('toi', 0)] if xong else [])])

    # Lịch hẹn có giờ, việc tự thêm, việc bị dời nhiều lần
    for i, (d, ngay, gio) in enumerate(((1, 0, '09:30'), (2, 0, '14:00'), (1, 0, '19:30'), (0, -1, '10:15'), (3, -1, '20:00'), (0, -2, '08:45'))):
        b.them(d + 2, [('hen_gio', d, 'Gọi lại theo hẹn', ngay, gio)], sale=i % 3)
    for nv, r, ten, ngay, gio in ((0, 11, 'Gửi video cách ủ xả cho khách', 0, '15:30'), (1, 24, 'Chúc mừng sinh nhật khách', -1, '09:00'), (2, 40, 'Hỏi địa chỉ mới của khách', -3, ''),
                              (1, 19, 'Gửi hình nhãn chai có thành phần', 0, '')):
        b.them(r + 7, [*_da_mua(r + 3, GX), ('toi', 0), ('viec_rieng', 1, ten, ngay, gio)], sale=nv)
    for d, lan, toi in ((8, 3, 0), (14, 2, -2)):
        b.them(d + 1, [*tv(d, 'Để suy nghĩ thêm'), ('toi', 1), ('doi_viec', 1, toi, lan)])

    # Da đầu cần khám: đang chờ kết quả, đã ổn rồi mua
    b.them(6, [('goi_dau', 5, 'Khách kể da đầu nổi mụn, đau khi chạm'), ('kham', 5, -2)], toc=['viem'])
    b.them(3, [('goi_dau', 2, 'Khách có vết trầy ở da đầu'), ('kham', 2, -5)], toc=['gau'])
    b.them(48, [('goi_dau', 47), ('kham', 47, 40), ('on_dinh', 40), ('tu_van', 40), ('dat_don', 38, *G1), ('nhan', 35), ('toi', 0)], toc=['viem'])

    # Sắp hết hàng, khách giới thiệu nhau, nhiều cách xưng hô, nhiều kênh liên hệ
    for r, het in ((38, -4), (41, -9), (44, -2)):
        b.them(r + 7, [*_da_mua(r + 3, G1), ('toi', 0), ('sap_het', het)])
    chu = b.them(112, [*_da_mua(105, B3), ('dat_don', 58, *B3), ('nhan', 55), ('dat_don', 12, *(2, 2, 1)), ('nhan', 9), ('toi', 0),
                       ('ghi_chu', 8, 'Khách rất thích, đã giới thiệu cho hai người bạn'), ('ho_so', dict(note='Khách thân thiết, ưu tiên gọi trước khi hết hàng'))], xung_ho='Bà', tuoi=63)
    for d in (28, 14):
        b.them(d + 4, [*tv(d + 2), ('dat_don', d, *GX), ('nhan', d - 3), ('toi', 0), ('ho_so', dict(gioi_thieu=chu.c['name']))], nguon='Giới thiệu')
    for xh, tuoi, d in (('Ông', 68, 5), ('Bác', 59, 9), ('Chú', 55, 3), ('Em', 22, 7), ('Cô', 50, 2)):
        b.them(d + 1, [*tv(d, next(b.ly)), ('toi', 0), ('ho_so', dict(note=b.rd.choice(GHI_CHU)))], xung_ho=xh, tuoi=tuoi)
    for d, kenh, note in ((4, 'Facebook', 'Khách nhắn fanpage hỏi giá, đã trả lời'), (6, 'Facebook', 'Khách bình luận dưới bài viết, đã nhắn riêng'), (8, 'Khác', 'Gặp khách ở hội chợ, đã đưa tờ giới thiệu')):
        b.them(d + 1, [('goi_dau', d), ('nhan_tin', d - 1, kenh, 'Đã nói chuyện', note), ('tu_van', d - 2, next(b.ly)), ('toi', 0)])
    b.them(9, [('khong_nghe', 9), ('khong_nghe', 8), ('khong_nghe', 7), ('het_goi', 0)])

    # Quản lý chuyển khách cho người khác, nhân viên ghi chú và sửa hồ sơ
    b.them(12, [*tv(10), ('toi', 4), ('giao_lai', 4, b.sale[1], 'Sale mẫu 2'), ('toi', 0)], sale=0)
    b.them(7, [*tv(5, 'Hỏi người nhà'), ('toi', 2), ('giao_lai', 2, b.sale[2], 'Sale mẫu 3'), ('toi', 0)], sale=1)
    for d, viec, o in ((1, 'Khu vực: (trống) → TP. Vinh, Nghệ An', dict(area='TP. Vinh, Nghệ An')), (3, 'Giờ liên hệ: Buổi sáng → Sau 19h', dict(consent_time='Sau 19h')),
                       (5, 'Tuổi: (trống) → 45', {}), (0, 'Đang dùng: (trống) → dầu gội siêu thị', dict(current_product='dầu gội siêu thị'))):
        b.them(d + 4, [*tv(d + 2, next(b.ly)), ('nk', d, 'Sửa hồ sơ', viec), ('ho_so', o), ('ghi_chu', d, b.rd.choice(GHI_CHU)), ('toi', 0)], tuoi=45)

    # Khách đang tới kỳ mua lại; đơn hủy, hoàn gần đây và sự cố để bảng Tiến trình của nhân viên nào cũng đủ cột
    for i, r in enumerate((45, 46, 46, 47, 48, 49, 45, 47)):
        b.them(r + 7, [*_da_mua(r + 3, next(b.sp)), ('toi', r - 45), ('ho_so', dict(remaining=('Còn khoảng 1/4 chai', 'Sắp hết')[i % 2]))], sale=i % 3)
    for nv, o, hoan in ((0, 9, 'Hủy đơn'), (1, 11, 'Hủy đơn'), (2, 8, 'Hủy đơn'), (1, 12, 'Hoàn hàng')):
        b.them(o + 4, [*tv(o + 2), ('mua', o, G1, hoan), ('toi', 0 if nv else o - 2)], sale=nv)
    b.them(18, [*_da_mua(14, GX), ('su_co', 2, 'Dầu xả', 'Vừa', 'Khách thấy ngứa gáy sau khi ủ xả')], sale=2)

    # Khách đã mua từ trước, nhập từ tệp: không tính doanh thu
    for tao, nhan, so_tien, mua in ((40, 52, 640000, '2 chai dầu gội'), (40, 75, 939000, 'Bộ ba gội, xả, xịt'), (40, 44, 320000, '1 chai dầu gội'), (40, 130, 619000, 'Gội và xịt')):
        b.them(tao, [('don_cu', nhan, so_tien, mua), ('toi', 0)], nguon='Khác')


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
        if v and not any(x['due'] < b.nay for x in k.cho()) and not k.dang_di and not k.su and not k.phieu:
            k.lam(v, 0)
            so -= 1
            if not so:
                return


def _cham_diem(db, b):
    """Phiếu chấm rải 4 tháng: mỗi nhân viên một mức và tiến bộ dần, có phiếu vi phạm, phiếu cần kèm lại, phiếu mới chưa xem."""
    so = 9
    for nv, (dau, cuoi) in enumerate(((13, 4), (25, 11), (34, 18))):  # số điểm bị trừ, từ phiếu đầu tới phiếu gần nhất
        lan = rai(10, 118 - nv, 2 + nv)
        for i, ago in enumerate(lan):
            mat, diem = round(dau + (cuoi - dau) * i / 9) + b.rd.randint(-2, 2), list(TOI_DA)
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
                **nhan_xet(p, vp),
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


# Bài đăng mẫu: (chủ đề, giai đoạn, nhánh)
BAI_MAU = [('Vườn bồ kết và chuyện nấu nước gội', 0, 'Nguồn gốc'), ('Thói quen gội đầu của mẹ và bà', 1, 'Ký ức'), ('Cách gội đúng cho tóc khô xơ', 2, 'Hướng dẫn'),
           ('Khách kể lại sau một tháng dùng', 3, 'Khách nói'), ('Dùng bộ gội, xả, xịt theo thứ tự nào', 2, 'Hướng dẫn'), ('Khi nào nên lấy chai tiếp theo', 4, 'Nhắc dùng')]


def _marketing(db, b):
    """Bài đăng, camp, chi phí, nghiên cứu mẫu: mau=1, tên có (mẫu), link bịa. Tên camp trùng QUANG_CAO nên khách mẫu tự khớp; cố ý chừa một chiến dịch chưa gắn."""
    luc, uid = bay_gio(), b.ql['id']
    kenh = db.execute("SELECT id,ten FROM mkt_kenh WHERE nen='facebook' ORDER BY thu_tu,id LIMIT 3").fetchall()
    for i, (cd, gd, nhanh) in enumerate(BAI_MAU if kenh else []):
        ngay = cong_ngay(b.nay, i // 2 - 2)
        bid = chen(db, 'mkt_bai', dict(chu_de=cd + ' (mẫu)', giai_doan=mkt.GIAI_DOAN[gd], nhanh=nhanh, link=f'https://example.com/tu-lieu-mau/{i + 1}', nguoi=uid, created=luc, updated=luc, mau=1))
        for j, k in enumerate(kenh):
            hen = f"{ngay}T{('11:30', '12:30', '13:30')[j] if i % 2 == 0 else ('18:00', '19:00', '20:00')[j]}"
            tt = 'Đã đăng' if ngay < b.nay else 'Đã duyệt' if i % 2 == 0 else 'Chờ duyệt'
            chen(db, 'mkt_dang', dict(bai_id=bid, kenh_id=k['id'], caption=f"{cd}. Bài viết mẫu cho trang {k['ten']}.", hen=hen, trang_thai=tt,
                                      **(dict(link=f'https://example.com/bai-mau/{i + 1}-{j + 1}', dang_luc=hen) if tt == 'Đã đăng' else {})))
    for i, (nguon, nen, so, ns) in enumerate((('Facebook Ads', 'facebook', 0, 250000), ('Facebook Ads', 'facebook', 1, 150000), ('TikTok', 'tiktok', 0, 120000))):
        ten, bai = QUANG_CAO[nguon][so]
        o = dict(san_pham='goi', muc_tieu='Nhận tin nhắn', ngan_sach=ns, bat_dau=cong_ngay(b.nay, -45), hook=bai, content='Nội dung quảng cáo mẫu', cta='Gửi tin nhắn', video=f'https://example.com/video-mau/{i + 1}',
                 khop_video=True, tai_khoan='Tài khoản mẫu', page=kenh[0]['ten'] if kenh else 'Trang mẫu')
        cid = chen(db, 'mkt_camp', dict(ten=ten + ' (mẫu)', nen=nen, trang_thai='Đang chạy', o=json.dumps(o, ensure_ascii=False), khop=json.dumps([ten], ensure_ascii=False), nguoi=uid, created=luc, updated=luc, mau=1))
        db.execute('UPDATE mkt_camp SET ma=? WHERE id=?', (f'QC{cid:03d}', cid))
        db.executemany("INSERT INTO mkt_chi(camp_id,ngay,chi,nguoi,luc) VALUES(?,?,?,?,?)", [(cid, cong_ngay(b.nay, -n), round(ns * b.rd.uniform(.7, 1.1), -3), uid, luc) for n in range(45)])
    for i, (loai, td, y, ad) in enumerate((('Khách hàng', 'Khách hỏi gì trước khi mua', ['Hỏi mùi và cách dùng nhiều nhất', 'Muốn xem người thật dùng'], 'Quay video hướng dẫn 30 giây'),
                                           ('Đối thủ', 'Cách một nhãn dầu gội khác nuôi kênh', ['Đăng đều hai bài mỗi ngày'], 'Giữ lịch 11:30 và 20:00'))):
        chen(db, 'mkt_nghien_cuu', dict(loai=loai, tieu_de=td + ' (mẫu)', y=json.dumps(y, ensure_ascii=False), ap_dung=ad, link=f'https://example.com/nghien-cuu-mau/{i + 1}', nguoi=uid, ngay=cong_ngay(b.nay, -i * 3), ghim=i == 0, created=luc, mau=1))


def them(db, ql, sale, ds=()):
    """Thêm bộ mẫu đầy đủ. ql: quản lý (dict), sale: id 3 nhân viên mẫu, ds: khách mẫu dựng sẵn ghi cùng lượt. Trả số khách đã thêm."""
    b = Bo(db, ql, sale)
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
    id_don = _luu(db, [*ds, *b.ds])  # ghi một lượt để số khách, số đơn tăng dần theo ngày
    for p, k in sorted(((p, k) for k in b.ds for p in k.phieu), key=lambda x: x[0]['created']):
        chen(db, 'xin_giam', {**p, 'customer_id': k.id})
    for n, don, k in sorted(((n, d, k) for k in b.ds for n, d in k.nhat_ky), key=lambda x: x[0]['created']):
        chen(db, 'nhat_ky', {**n, 'chi_tiet': n['chi_tiet'].replace('#id', f"#{id_don.get(id(don))}"), 'customer_id': k.id})
    _cham_diem(db, b)
    hoan_tat(db)
    rules.quet(db)
    _bo_lich(db, b)
    _marketing(db, b)
    return len(ds) + len(b.ds)
