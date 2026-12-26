"""Dữ liệu mẫu của An Cung để dùng thử, gọi qua Luat.mau. Mọi dòng mẫu nhận biết qua cột mau=1 của khách, nhân viên, phiếu chấm; xóa ở crm/api_mau.py.

Mỗi khách được "chạy lại" theo thời gian bằng lớp K, đi đúng các bước của rules.py nhưng với ngày lùi.
Trong tệp này "ago" = số ngày trước hôm nay (0 = hôm nay, số âm = sắp tới).
"""
import datetime as dt
import json
import random

from crm.api_diem import TOI_DA, xep_loai
from crm.cham_lai import danh_dau_cu
from crm.core import MOC_CSKH, MOC_FOLLOW, bay_gio, cai_dat, chen, cong_ngay, hom_nay, tien
from crm.hang import mo_ta
from crm.rules import giu_lich

from .du_lieu import CU

DUNG = ('goi', 'follow', 'cskh', 'khac')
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
    return {**cai_dat(db), 'gia': {**{ma: gia for ma, _, _, gia in CU}, **{r[0]: r[1] for r in db.execute('SELECT ma,gia FROM san_pham')}}}


class K:
    """Một khách mẫu cùng mọi việc đã xảy ra. Gom trong bộ nhớ, ghi xuống DB một lần theo thứ tự thời gian."""

    def __init__(self, rd, cd, nay, gio, ql, sale, ten, xung_ho, khu, tuoi, nguon, toc, tao, buoc):
        self.rd, self.cd, self.nay, self.gio, self.ql, self.sale = rd, cd, nay, gio, ql, sale
        self.toc, self.t = toc, dt.datetime.min
        self.viec, self.don, self.su, self.hd = [], [], [], []
        self.c = dict(xung_ho=xung_ho, name=ten + ' (mẫu)', area=khu, age=tuoi, source=nguon, status='Data mới', owner_id=sale,
                      campaign={'Facebook Ads': 'Thảo mộc cung đình', 'TikTok': 'Video gội đầu thảo mộc'}.get(nguon, ''),
                      hair='[]', created=self.luc(tao), dnc=0, miss_count=0, mau=1)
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

    def co_xa(self):
        return any(d['status'] == 'Giao thành công' and any(x['ma'] == 'xa' for x in d.get('dong', ())) for d in self.don)

    def viec_goi(self):
        return next((v for v, _, _ in self.viec if v['kind'] == 'goi' and v['status'] == 'cho'), None)

    # --- các bước chăm sóc ---
    def goi_dau(self, ago, note='Khách bắt máy, đã giới thiệu An Cung', kq='Đã nói chuyện'):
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

    def khai_thac(self, ago):
        rd, toc = self.rd, self.toc
        self.luc(ago)
        self.c.update(
            hair=json.dumps(toc), hair_duration=rd.choice(['khoảng 3 tháng', 'khoảng 6 tháng', 'hơn 1 năm', '2 năm nay']),
            hair_level=rd.choice(['Nhẹ', 'Vừa', 'Nhiều']), wish=MONG_MUON[toc[0]], dye=rd.choice(['Không', 'Nhuộm 1 lần mỗi năm', 'Uốn từ năm ngoái']),
            wash_freq=rd.choice(['2 ngày một lần', '3 lần mỗi tuần', 'Hằng ngày']), drying=rd.choice(['Để khô tự nhiên', 'Sấy mát', 'Sấy nóng']),
            current_product=rd.choice(['dầu gội siêu thị', 'dầu gội bồ kết tự nấu', 'dầu gội mua ở tiệm tóc']),
            budget=rd.choice(['300.000 - 500.000đ', '500.000 - 1.000.000đ', 'Chưa nói rõ']))
        self.dat('Đã khai thác nhu cầu')

    def tu_van(self, ago, ban_khoan=''):
        if self.c['hair'] == '[]':
            self.khai_thac(ago)
        self.luc(ago)
        self.c.update(solution=GIAI_PHAP[self.toc[0]], concern=ban_khoan, consent='Đồng ý', consent_channel=('Zalo', 'Zalo', 'Gọi điện', 'Facebook')[len(self.c['name']) % 4],
                      consent_time=self.rd.choice(['Buổi sáng', 'Giờ nghỉ trưa', 'Sau 19h']))
        self.c['tu_van_dau'] = self.ngay(ago)
        self.dat('Đã tư vấn giải pháp')
        self.huy('goi')
        for m in MOC_FOLLOW:
            self.them_viec('follow', MOC_FOLLOW[m], ago - m, m)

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

    def den_ky(self):
        """Như rules.quet: tới mốc 45 ngày thì vào kỳ mua lại."""
        if self.c['status'] in ('Giao hàng thành công', 'Đang CSKH', 'Khách mua lại', 'Khách trung thành'):
            self.dat('Đến kỳ Resale', None, 'Tới mốc 45 ngày')

    def theo_don(self, chua_co='Đang CSKH'):
        """Trạng thái theo số đơn đã nhận, như rules.tt_tu_don."""
        n = sum(d['status'] == 'Giao thành công' for d in self.don)
        return chua_co if not n else 'Đang CSKH' if n < 2 else 'Khách trung thành' if n >= self.cd['so_don_trung_thanh'] else 'Khách mua lại'

    def xong_ky(self):
        """Như rules.ghi_ket_qua: làm xong mốc 45 thì hết kỳ mua lại."""
        if self.c['status'] == 'Đến kỳ Resale':
            self.dat(self.theo_don())

    # --- đơn hàng ---
    def dat_don(self, ago, goi, xa, xit, pay='COD', eta=3):
        self.toi(ago)
        if self.c['hair'] == '[]':  # chốt ngay trong cuộc gọi thì cũng đã hỏi nhu cầu và xin phép chăm sóc
            self.tu_van(ago, self.c.get('concern', ''))
        self.luc(ago)
        ship, gia = 0 if goi + xa + xit >= 3 else 30000, self.cd['gia']
        dong = [dict(ma=ma, so_luong=n, gia=gia[ma]) for ma, n in (('goi', goi), ('xa', xa), ('xit', xit)) if n]
        tam = sum(x['so_luong'] * x['gia'] for x in dong)
        d = dict(user_id=self.sale, dong=dong, so_luong=goi + xa + xit, hang=mo_ta(dong, TEN_SP),
                 subtotal=tam, discount=0, ship=ship, total=tam + ship, receiver=self.c['name'],
                 address=f"Số {self.rd.randint(1, 99)} đường Mẫu, {self.c['area']}", pay=pay, eta=self.ngay(ago - eta), created_by=self.sale,
                 status='Chờ giao', created=self.t.isoformat(timespec='seconds'))
        self.don.append(d)
        self.c['tu_van_dau'] = ''
        self.huy('goi', 'follow')
        self.ghi(self.sale, 'don', f"Tạo đơn #id: {goi} gội, {xa} xả, {xit} xịt, tổng {d['total']:_}đ".replace('_', '.'), 'Chờ giao', d)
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
        self.c.update(remaining='Còn khoảng 1/3 chai', runout=self.ngay(ago))
        self.them_viec('khac', 'Hỏi lượng còn, tư vấn bổ sung', min(ago + 7, 0))

    # --- sự cố ---
    def su_co(self, ago, sp, muc, mo_ta):
        self.toi(ago)
        self.luc(ago)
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


def _luu(db, ds):
    """Ghi xuống DB theo thứ tự thời gian để số khách, số đơn tăng dần tự nhiên."""
    co = {r['phone'] for r in db.execute("SELECT phone FROM customers WHERE phone LIKE '000000%'")}
    so = (s for s in (f'{i:010d}' for i in range(1, 10000)) if s not in co)
    for k in ds:  # đơn đã thu tiền thì lịch sử phải có dòng ghi nhận thu, như phần mềm vẫn ghi
        for d in k.don:
            if d.get('paid_at') and not d.get('cu') and not any(o is d and 'đã thu' in h['content'] for h, o, _ in k.hd):
                k.hd.append((dict(user_id=d['user_id'], type='don', content=f"Đơn #id: đã thu {tien(d['total'])}", result=d['status'], created=d['paid_at']), d, None))
    for k in sorted(ds, key=lambda k: k.c['created']):
        k.c.update(phone=next(so), updated=max(h['created'] for h, _, _ in k.hd))
        if k.don and 'viem' in k.toc:
            k.c['scalp_ok'] = 1  # khách da đầu viêm chỉ được mua khi đã ổn định
        k.id = chen(db, 'customers', k.c)
    id_ = {}
    for bang, ten in (('orders', 'don'), ('incidents', 'su')):
        for d, k in sorted(((d, k) for k in ds for d in getattr(k, ten)), key=lambda p: p[0]['created']):
            them = {'phone': k.c['phone']} if ten == 'don' else {}
            id_[id(d)] = chen(db, bang, {**{c: v for c, v in d.items() if c != 'dong'}, **them, 'customer_id': k.id})
            db.executemany('INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,?,?,?)', [(id_[id(d)], x['ma'], x['so_luong'], x['gia']) for x in d.get('dong', ())])

    def thay(s, don, su):
        return s.replace('#id', f'#{id_.get(id(don if don else su))}') if don or su else s

    for v, don, su, k in sorted(((*p, k) for k in ds for p in k.viec), key=lambda p: p[0]['created']):
        chen(db, 'tasks', {**v, 'title': thay(v['title'], don, su), 'customer_id': k.id,
                           'order_id': id_[id(don)] if don else None, 'incident_id': id_[id(su)] if su else None})
    for h, don, su, k in sorted(((*p, k) for k in ds for p in k.hd), key=lambda p: p[0]['created']):
        chen(db, 'activities', {**h, 'content': thay(h['content'], don, su), 'customer_id': k.id})
    return id_


# Theo thứ tự 10 tiêu chí chấm: (điểm mạnh, góp ý khi bị trừ điểm)
NHAN_XET = [('Chào hỏi rõ tên, xin phép trước khi nói', 'Quên xin phép khách trước khi trao đổi'), ('Hỏi kỹ tình trạng tóc', 'Nên hỏi khách bị từ khi nào, mức độ ra sao'),
            ('Hỏi rõ khách đang dùng gì, mong muốn gì', 'Chưa hỏi khách đang dùng sản phẩm gì'), ('Lắng nghe, tóm lại đúng ý khách', 'Tóm lại nhu cầu của khách trước khi tư vấn'),
            ('Phân tích đúng nhu cầu, không chẩn đoán', 'Nói rõ vì sao sản phẩm hợp với khách'), ('Giới thiệu An Cung ngắn gọn, có căn cứ', 'Giới thiệu thành phần còn dài, nói gọn hơn'),
            ('Tư vấn đúng sản phẩm khách cần', 'Giải thích từng sản phẩm và giá theo ngân sách của khách'), ('Bình tĩnh khi khách từ chối', 'Khách nói giá cao thì hỏi lý do trước khi trả lời'),
            ('Chốt đơn nhẹ nhàng, không ép khách', 'Chốt ngày hẹn cụ thể cuối cuộc gọi'), ('Xác nhận đơn và tổng tiền đầy đủ', 'Nhắc lại đơn và tổng tiền trước khi kết thúc')]


def nhan_xet(p, vp):
    """Nhận xét theo đúng điểm: góp ý hai tiêu chí thấp nhất, khen tiêu chí cao nhất."""
    xep = sorted(p, key=lambda j: (p[j] / TOI_DA[int(j)], int(j)))
    yeu = [j for j in xep[:2] if p[j] < TOI_DA[int(j)]]
    return dict(comments=json.dumps({j: NHAN_XET[int(j)][1] for j in yeu}, ensure_ascii=False), strength=NHAN_XET[int(xep[-1])][0],
                improve='Có câu hứa chắc hiệu quả, không được nói như vậy' if vp == 'Có' else NHAN_XET[int(xep[0])][1])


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
            **nhan_xet(p, vp), violation=vp, total=tong,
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


def hoan_tat(db):
    """Sau khi ghi khách mẫu: ai hết việc thì có việc tiếp theo như khách thật, số từ chối thì chặn, dò lại dấu chăm lại."""
    for r in db.execute('SELECT * FROM customers WHERE mau=1').fetchall():
        giu_lich(db, dict(r), 'Quyết định bước tiếp với khách', 1)
        if r['dnc']:
            db.execute('INSERT OR IGNORE INTO chan_so(phone,created) VALUES(?,?)', (r['phone'], r['updated']))
    danh_dau_cu(db, chi_mau=True)
