"""Khách mẫu: mỗi khách bịa được "chạy lại" theo thời gian, đi đúng các bước của rules.py nhưng với ngày lùi. mau_bo.py gom khách thành cả bộ; dự án muốn lời riêng thì kế thừa lớp ở đây.

Mọi dòng mẫu nhận biết qua mau=1 của khách, nhân viên, phiếu chấm; xóa ở api_mau.py. "ago" = số ngày trước hôm nay (0 = hôm nay, số âm = sắp tới)."""
import datetime as dt
import json

from . import du_an, quy_trinh
from .cham_lai import danh_dau_cu
from .core import MOC_CSKH, MOC_FOLLOW, chen, cong_ngay, ngay_vn, tien
from .hang import mo_ta
from .rules import giu_lich

MUA_LAI = quy_trinh.mua_lai()  # mốc sau mua là lúc mời mua lại
DUNG = ('goi', 'follow', 'cskh', 'khac')
MONG_MUON = ['Muốn loại dùng bền, dễ dùng', 'Tìm mua cho gia đình', 'Muốn đổi loại đang dùng', 'Mua làm quà cho người thân']
DANG_DUNG = ['loại mua ở chợ', 'loại mua ở siêu thị', 'loại mua trên mạng', 'chưa dùng loại nào']
NGAN_SACH = ['Dưới 500.000đ', '500.000 - 1.000.000đ', 'Chưa nói rõ']
# Câu theo thứ tự mốc: mốc đầu, các mốc giữa, mốc cuối
NOI = [['Khách trả lời tin nhắn, hỏi thêm về sản phẩm', 'Khách đã xem thông tin, hỏi giá'], ['Đã giải đáp băn khoăn, khách nói để xem thêm', 'Khách còn phân vân, đã gửi thêm hình sản phẩm'],
       ['Đã gợi ý loại phù hợp, khách cảm ơn', 'Khách kể nhu cầu của nhà, đã góp ý cách chọn'], ['Hỏi lại nhu cầu, khách vẫn quan tâm', 'Khách nói đợt này bận, hẹn dịp khác'],
       ['Hỏi thăm lại, khách nói khi nào cần sẽ gọi', 'Khách còn nhớ, chưa có nhu cầu ngay']]
NOI_CS = [['Đã hướng dẫn cách dùng, khách nắm được'], ['Khách dùng thấy ổn', 'Khách hỏi thêm cách dùng, đã hướng dẫn'], ['Khách hài lòng', 'Khách dùng đều, chưa cần thêm'],
          ['Khách khen, hỏi mẫu khác', 'Khách đang cân nhắc mua thêm'], ['Hỏi thăm, khách vẫn dùng đều', 'Khách nói cần sẽ gọi']]
NOI_GOI = ['Hỏi thăm lại, khách vẫn nhớ', 'Khách nói chưa cần ngay', 'Khách muốn xem lại thông tin sản phẩm', 'Khách chưa quyết, xin thêm thời gian']


def gia_tri(rd, t):
    """Giá trị bịa cho một ô hồ sơ tự khai."""
    kieu, lc, ten = t['kieu'], t.get('lua_chon'), t['ten'].lower()
    if kieu == 'chon':
        return rd.choice(lc)
    if kieu == 'nhieu':
        return json.dumps(rd.sample(list(lc), min(len(lc), rd.choice([1, 1, 2]))), ensure_ascii=False)
    if kieu == 'co':
        return rd.randint(0, 1)
    if kieu == 'so':
        return rd.randint(150, 172) if 'cao' in ten else rd.randint(45, 72) if 'nặng' in ten or 'cân' in ten else rd.randint(1, 5)
    return rd.choice(['', 'Khách sẽ báo sau', 'Đã hỏi, ghi trong cuộc gọi'])


class Khach:
    """Một khách mẫu cùng mọi việc đã xảy ra. Gom trong bộ nhớ, ghi xuống DB một lần theo thứ tự thời gian."""

    def __init__(self, rd, cd, nay, gio, ql, sale, ten, xung_ho, khu, tuoi, nguon, gu, tao, buoc):
        self.rd, self.cd, self.nay, self.gio, self.ql, self.sale = rd, cd, nay, gio, ql, sale
        self.gu, self.t = gu, dt.datetime.min
        self.viec, self.don, self.su, self.hd = [], [], [], []
        self.c = dict(xung_ho=xung_ho, name=ten + ' (mẫu)', area=khu, age=tuoi, source=nguon, status='Data mới', owner_id=sale,
                      campaign=self.CAMP.get(nguon, ''),
                      created=self.luc(tao), dnc=0, miss_count=0, mau=1, **self.O_DAU)
        self.ghi(sale or ql['id'], 'he_thong', 'Thêm khách mới')
        self.them_viec('goi', 'Gọi lần đầu', tao)
        for ham, *a in buoc:
            getattr(self, ham)(*a)

    # --- tiện ích ---
    def ngay(self, ago):
        return cong_ngay(self.nay, -ago)

    def luc(self, ago):
        """Giờ làm việc trong ngày đó, luôn sau sự kiện trước và không vượt quá hiện tại."""
        dau = dt.datetime.fromisoformat(self.ngay(ago))
        if ago > 0:
            t = dau + dt.timedelta(minutes=self.rd.randint(8 * 60 + 15, 16 * 60))
        else:
            t = max(dau, self.gio - dt.timedelta(minutes=self.rd.randint(60, 150)), min(self.gio, dau + dt.timedelta(hours=8)))
        self.t = min(max(t, self.t + dt.timedelta(minutes=self.rd.randint(4, 25)) if self.t > dau else t), self.gio)
        return self.t.isoformat(timespec='seconds')

    def ghi(self, uid, loai, noi_dung, kq='', don=None, su=None):
        """'#id' trong nội dung được thay bằng số đơn / số sự cố khi ghi xuống DB."""
        self.hd.append((dict(user_id=uid, type=loai, content=noi_dung, result=kq, created=self.t.isoformat(timespec='seconds')), don, su))

    def dat(self, moi, uid=0, ly_do='', don=None, su=None):
        if self.c['status'] != moi:
            self.ghi(self.sale if uid == 0 else uid, 'trang_thai', f"{self.c['status']} → {moi}" + (f': {ly_do}' if ly_do else ''), '', don, su)
            self.c['status'] = moi

    def them_viec(self, kind, title, ago, moc=None, don=None, su=None, owner=None):
        self.viec.append((dict(owner_id=owner or self.c['owner_id'], kind=kind, milestone=moc, title=title, due=self.ngay(ago),
                               status='cho', result='', done_at=None, created=self.t.isoformat(timespec='seconds')), don, su))

    def huy(self, *kinds):
        for v, _, _ in self.viec:
            if v['status'] in ('cho', 'tam_dung') and v['kind'] in kinds:
                v['status'] = 'huy'

    def lien_he(self, viec, kenh, kq, note):
        if viec:
            viec.update(status='xong', done_at=self.t.isoformat(timespec='seconds'), result=kq)
        self.ghi(self.sale, 'lien_he', (f"[{viec['title']}] " if viec else '') + note, f'{kenh}: {kq}')

    def viec_goi(self):
        return next((v for v, _, _ in self.viec if v['kind'] == 'goi' and v['status'] == 'cho'), None)

    # --- các bước chăm sóc ---
    def goi_dau(self, ago, note=f'Khách bắt máy, đã giới thiệu {du_an.TEN}', kq='Đã nói chuyện'):
        self.luc(ago)
        self.lien_he(self.viec_goi(), 'Gọi điện', kq, note)
        self.c['miss_count'] = 0
        self.dat('Đã liên hệ')

    def hen(self, title, ago):
        self.huy('goi')
        self.them_viec('goi', title, ago)

    def khong_nghe(self, ago):
        self.luc(ago)
        self.lien_he(self.viec_goi(), 'Gọi điện', 'Không nghe máy', 'Chuông đổ, không ai nghe')
        self.c['miss_count'] += 1
        self.dat('Không nghe máy')
        if self.c['miss_count'] < self.cd['so_lan_goi_nho']:
            self.them_viec('goi', f"Gọi lại lần {self.c['miss_count'] + 1}", ago - 1)

    def ngung(self, ago, kq, note, ly_do=''):
        """Sai số / Không nhu cầu / Từ chối liên hệ: dừng mọi lịch nhắc."""
        self.luc(ago)
        self.lien_he(self.viec_goi(), 'Gọi điện', kq, note)
        self.huy(*DUNG)
        self.c['lost_reason'] = ly_do
        if kq == 'Từ chối liên hệ':
            self.c.update(dnc=1, consent='Từ chối')
        self.dat(kq, ly_do=note)

    def cham_nguoi(self, ago, note, kq='Đã nói chuyện', ly_do=''):
        """Gọi lại khách đã lâu không ai liên hệ."""
        self.toi(ago)
        self.huy('goi')
        self.them_viec('goi', 'Hỏi thăm lại', ago)
        self.luc(ago)
        self.lien_he(self.viec_goi(), 'Gọi điện', kq, note)
        self.c['lost_reason'] = ly_do or self.c.get('lost_reason', '')

    # --- phần dự án có thể thay lời, thay ô hồ sơ ---
    CAMP, O_DAU, CON_LAI = {}, {}, 'Còn khoảng 1/3'
    de_yen = False  # True: không làm hộ việc hôm nay, để khách đứng nguyên trạng thái

    def da_khai(self):
        return 'wish' in self.c

    def giai_phap(self):
        return self.cd['ten'][self.dong_don((1, 0, 0))[0]['ma']]

    def ke_mon(self, sp, dong):
        return mo_ta(dong, self.cd['ten'])

    def dong_don(self, sp):
        """Dòng đơn từ số lượng ba món. Dự án có ít hơn ba món thì gộp lại; món có màu, size thì khách này luôn lấy một loại."""
        gop = {}
        for ma, n in zip(self.cd['ba'], sp):
            gop[ma] = gop.get(ma, 0) + n
        i = len(self.c['name'])
        return [dict(ma=ma, so_luong=n, gia=self.cd['gia'][ma], **{k: v[i % len(v)] for k, v in self.cd.get('loai', {}).get(ma, {}).items()}) for ma, n in gop.items() if n]

    def khai_thac(self, ago):
        """Hỏi nhu cầu: điền ô chung và các ô hồ sơ dự án tự khai."""
        self.luc(ago)
        self.c.update({t['khoa']: gia_tri(self.rd, t) for t in du_an.TRUONG if t['kieu'] != 'ngay'},
                      wish=self.rd.choice(MONG_MUON), current_product=self.rd.choice(DANG_DUNG), budget=self.rd.choice(NGAN_SACH))
        self.dat('Đã khai thác nhu cầu')

    def truoc_luu(self):
        """Gọi ngay trước khi ghi khách xuống DB."""

    def tu_van(self, ago, ban_khoan=''):
        if not self.da_khai():
            self.khai_thac(ago)
        self.luc(ago)
        self.c.update(solution=self.giai_phap(), concern=ban_khoan, consent='Đồng ý', consent_channel=('Zalo', 'Zalo', 'Gọi điện', 'Facebook')[len(self.c['name']) % 4],
                      consent_time=self.rd.choice(['Buổi sáng', 'Giờ nghỉ trưa', 'Sau 19h']))
        self.c['tu_van_dau'] = self.ngay(ago)
        self.dat('Đã tư vấn giải pháp')
        self.huy('goi')
        for m in MOC_FOLLOW:
            self.them_viec('follow', MOC_FOLLOW[m], ago - m, m)

    def den_ky(self):
        """Như rules.quet: tới mốc mời mua lại thì vào kỳ mua lại."""
        if self.c['status'] in ('Giao hàng thành công', 'Đang CSKH', 'Khách mua lại', 'Khách trung thành'):
            self.dat('Đến kỳ Resale', None, f'Tới mốc {MUA_LAI} ngày')

    def theo_don(self, chua_co='Đang CSKH'):
        """Trạng thái theo số đơn đã nhận, như rules.tt_tu_don."""
        n = len({d['created'][:10] for d in self.don if d['status'] == 'Giao thành công'})
        return chua_co if not n else 'Đang CSKH' if n < 2 else 'Khách trung thành' if n >= self.cd['so_don_trung_thanh'] else 'Khách mua lại'

    def xong_ky(self):
        """Như rules.ghi_ket_qua: làm xong mốc đó thì hết kỳ mua lại."""
        if self.c['status'] == 'Đến kỳ Resale':
            self.dat(self.theo_don())

    # --- đơn hàng ---
    def dat_don(self, ago, a, b, c, pay='COD', eta=3):
        """a, b, c = số lượng của ba món khách này hay mua (dong_don)."""
        self.toi(ago)
        if not self.da_khai():  # chốt ngay trong cuộc gọi thì cũng đã hỏi nhu cầu và xin phép chăm sóc
            self.tu_van(ago, self.c.get('concern', ''))
        self.luc(ago)
        ship, dong = 0 if a + b + c >= 3 else 30000, self.dong_don((a, b, c))
        tam = sum(x['so_luong'] * x['gia'] for x in dong)
        d = dict(user_id=self.sale, dong=dong, so_luong=a + b + c, hang=mo_ta(dong, self.cd['ten']),
                 subtotal=tam, discount=0, ship=ship, total=tam + ship, receiver=self.c['name'],
                 address=f"Số {self.rd.randint(1, 99)} đường Mẫu, {self.c['area']}", pay=pay, eta=self.ngay(ago - eta), created_by=self.sale,
                 status='Chờ giao', created=self.t.isoformat(timespec='seconds'))
        self.don.append(d)
        self.c['tu_van_dau'] = ''
        self.huy('goi', 'follow')
        self.ghi(self.sale, 'don', f"Tạo đơn #id: {self.ke_mon((a, b, c), dong)}, tổng {d['total']:_}đ".replace('_', '.'), 'Chờ giao', d)
        self.dat('Đã chốt đơn', ly_do='Đơn #id', don=d)
        self.them_viec('giao', 'Cập nhật giao hàng đơn #id', ago - eta, don=d)

    def di_giao(self, ago):
        self.luc(ago)
        d = self.don[-1]
        self.ghi(self.sale, 'don', 'Đơn #id: Chờ giao → Đang giao', 'Đang giao', d)
        d['status'] = 'Đang giao'
        self.dat('Đang giao hàng', ly_do='Đơn #id', don=d)

    def nhan(self, ago):
        self.di_giao(ago + 1)
        self.luc(ago)
        d = self.don[-1]
        self.ghi(self.sale, 'don', 'Đơn #id: Đang giao → Giao thành công', 'Giao thành công', d)
        d.update(status='Giao thành công', delivered=self.ngay(ago), closed_at=self.t.isoformat(timespec='seconds'),
                 paid_at=self.t.isoformat(timespec='seconds') if ago > 5 or d['pay'] != 'COD' else '')
        for v, don, _ in self.viec:
            if v['kind'] == 'giao' and don is d and v['status'] == 'cho':
                v.update(status='xong', done_at=self.t.isoformat(timespec='seconds'), result='Giao thành công')
        self.huy('cskh', 'follow', 'goi')
        n = sum(x['status'] == 'Giao thành công' for x in self.don)
        self.dat('Giao hàng thành công' if n < 2 else 'Khách trung thành' if n >= self.cd['so_don_trung_thanh'] else 'Khách mua lại',
                 ly_do='Đơn #id', don=d)
        for m in MOC_CSKH:
            self.them_viec('cskh', MOC_CSKH[m], ago - m, m, d)

    def bo_don(self, ago, moi, ly_do):
        self.luc(ago)
        d = self.don[-1]
        self.ghi(self.sale, 'don', f"Đơn #id: {d['status']} → {moi}: {ly_do}", moi, d)
        d.update(status=moi, reason=ly_do, closed_at=self.t.isoformat(timespec='seconds'))
        for v, don, _ in self.viec:  # như rules.huy_hoan: chỉ bỏ việc của đơn này, lịch chăm đơn trước vẫn chạy
            if don is d and v['status'] in ('cho', 'tam_dung'):
                v['status'] = 'huy'
        self.dat(self.theo_don(moi), ly_do=ly_do, don=d)

    def sap_het(self, ago):
        """Ngày dự kiến hết hàng (ago âm) và việc hỏi trước 7 ngày."""
        self.c.update(remaining=self.CON_LAI, runout=self.ngay(ago))
        self.them_viec('khac', 'Hỏi lượng còn, tư vấn bổ sung', min(ago + 7, 0))

    # --- sự cố ---
    def su_co(self, ago, sp, muc, mo_ta):
        self.toi(ago)
        self.luc(ago)
        mon = [self.cd['ten'][x['ma']] for x in self.don[-1].get('dong', ())] if self.don else []
        sp = sp if sp in mon or not mon else mon[0]
        s = dict(user_id=self.sale, assignee_id=self.ql['id'], product=sp, lot='MAU-01', occurred=self.ngay(ago), severity=muc, description=mo_ta,
                 status='Đang xử lý', prev_status=self.c['status'], created=self.t.isoformat(timespec='seconds'))
        self.su.append(s)
        for v, _, _ in self.viec:
            if v['status'] == 'cho' and v['kind'] in DUNG:
                v['status'] = 'tam_dung'
        self.ghi(self.sale, 'su_co', f'Báo sự cố #id ({sp}): {mo_ta}', f"{muc}, chuyển {self.ql['name']}", su=s)
        self.dat('Khiếu nại', ly_do='Sự cố #id', su=s)
        self.them_viec('su_co', f'Xử lý sự cố #id: {sp}', ago, su=s, owner=self.ql['id'])

    def xong_su_co(self, ago, cach):
        luc, s = self.luc(ago), self.su[-1]
        s.update(status='Đã xử lý', resolution=cach, resolved_at=luc)
        nay, dung = self.ngay(ago), [v for v, _, _ in self.viec if v['status'] == 'tam_dung']
        qua = [v for v in dung if v['due'] < nay]
        for v in dung:  # như rules.xong_su_co: các mốc trôi qua chỉ giữ mốc gần nhất
            v.update(status='huy' if v in qua[:-1] else 'cho', due=max(v['due'], nay))
        for v, _, _ in self.viec:
            if v['kind'] == 'su_co':
                v.update(status='xong', done_at=luc, result='Đã xử lý')
        self.ghi(self.ql['id'], 'su_co', f'Xử lý xong sự cố #id: {cach}', 'Đã xử lý', su=s)
        self.dat(s['prev_status'], self.ql['id'], 'Xong sự cố #id', su=s)


class KhachChay(Khach):
    """Khach có thêm: làm việc đến hạn với kết quả lẫn lộn như thật, chốt đơn tại một mốc, để nguội rồi chăm lại."""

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
        if cskh and m == MUA_LAI:
            self.den_ky()
        if kq is None:
            if cskh and m == min(MOC_CSKH):
                kq = 'Đã nói chuyện'
            elif loai == 'follow' and m == min(MOC_FOLLOW):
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
            self.rd.choice(self.loi_noi(loai, m))
        self.lien_he(v, kenh, kq, self.sua_loi(note))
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
        if cskh and m == MUA_LAI:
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
        """Việc ở mốc m (dự án không có mốc đó thì lấy mốc gần nhất), sau khi đã làm xong các việc trước nó. Không có mốc nào đã tới thì là một cuộc gọi hỏi thăm."""
        ds = [v for v in self.cho() if v['milestone'] is not None and (v['milestone'] == m or self.cach(v['due']) >= 0)]
        if ds:
            m = min((v['milestone'] for v in ds), key=lambda x: abs(x - m))
            self.toi(self.cach(min(v['due'] for v in ds if v['milestone'] == m)))
            v = next((v for v in self.cho() if v['milestone'] == m and self.cach(v['due']) >= 0), None)
            if v:
                return v, self.cach(v['due'])
        ago = max(self.cach(self.t.date().isoformat()) - 1, 0)
        self.huy('goi')
        self.them_viec('goi', 'Hỏi thăm lại', ago)
        return self.viec[-1][0], ago

    def loi_noi(self, loai, m):
        """Các câu ghi lại sau một lần liên hệ, theo loại việc và mốc."""
        if loai not in ('follow', 'cskh'):
            return NOI_GOI
        moc, noi = (sorted(MOC_CSKH), NOI_CS) if loai == 'cskh' else (sorted(MOC_FOLLOW), NOI)
        i = moc.index(m) if m in moc else 0
        return noi[-1] if m == moc[-1] and i else noi[min(i, len(noi) - 2)]

    def sua_loi(self, note):
        return note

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


def luu(db, ds):
    """Ghi xuống DB theo thứ tự thời gian để số khách, số đơn tăng dần tự nhiên."""
    co = {r['phone'] for r in db.execute("SELECT phone FROM customers WHERE phone LIKE '000000%'")}
    so = (s for s in (f'{i:010d}' for i in range(1, 10000)) if s not in co)
    for k in ds:  # đơn đã thu tiền thì lịch sử phải có dòng ghi nhận thu, như phần mềm vẫn ghi
        for d in k.don:
            if d.get('paid_at') and not d.get('cu') and not any(o is d and 'đã thu' in h['content'] for h, o, _ in k.hd):
                k.hd.append((dict(user_id=d['user_id'], type='don', content=f"Đơn #id: đã thu {tien(d['total'])}", result=d['status'], created=d['paid_at']), d, None))
    for k in sorted(ds, key=lambda k: k.c['created']):
        k.c.update(phone=next(so), updated=max(h['created'] for h, _, _ in k.hd))
        k.truoc_luu()
        k.id = chen(db, 'customers', k.c)
    id_ = {}
    for bang, ten in (('orders', 'don'), ('incidents', 'su')):
        for d, k in sorted(((d, k) for k in ds for d in getattr(k, ten)), key=lambda p: p[0]['created']):
            them = {'phone': k.c['phone']} if ten == 'don' else {}
            id_[id(d)] = chen(db, bang, {**{c: v for c, v in d.items() if c != 'dong'}, **them, 'customer_id': k.id})
            db.executemany('INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong,gia) VALUES(?,?,?,?,?,?)',
                           [(id_[id(d)], x['ma'], x.get('mau_sac', ''), x.get('size', ''), x['so_luong'], x['gia']) for x in d.get('dong', ())])

    def thay(s, don, su):
        return s.replace('#id', f'#{id_.get(id(don if don else su))}') if don or su else s

    for v, don, su, k in sorted(((*p, k) for k in ds for p in k.viec), key=lambda p: p[0]['created']):
        chen(db, 'tasks', {**v, 'title': thay(v['title'], don, su), 'customer_id': k.id,
                           'order_id': id_[id(don)] if don else None, 'incident_id': id_[id(su)] if su else None})
    for h, don, su, k in sorted(((*p, k) for k in ds for p in k.hd), key=lambda p: p[0]['created']):
        chen(db, 'activities', {**h, 'content': thay(h['content'], don, su), 'customer_id': k.id})
    return id_


def hoan_tat(db):
    """Sau khi ghi khách mẫu: ai hết việc thì có việc tiếp theo như khách thật, số từ chối thì chặn, dò lại dấu chăm lại."""
    for r in db.execute('SELECT * FROM customers WHERE mau=1').fetchall():
        giu_lich(db, dict(r), 'Quyết định bước tiếp với khách', 1)
        if r['dnc']:
            db.execute('INSERT OR IGNORE INTO chan_so(phone,created) VALUES(?,?)', (r['phone'], r['updated']))
    danh_dau_cu(db, chi_mau=True)
