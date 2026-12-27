"""Nạp nghiệp vụ mẫu vào hai CRM của bản thử (ns_mau.py gọi). Mọi thứ đi qua API bằng tài khoản đúng vai, nên bị kiểm như người dùng thật.
Chỉ dùng với dữ liệu bịa: tên có chữ (mẫu), link example.com."""
import datetime as dt
import os
import re
import sqlite3
import time

from ns_chung import GOC, Nguoi

# tên đăng nhập, tên, {dự án: vai trò}
TK_MOI = [('mau-mk', 'Marketing mẫu', {'an-cung': 'marketing'}), ('mau-cs', 'Chăm sóc khách mẫu', {'an-cung': 'cskh', 'msmile': 'cskh'}),
          ('mau-md', 'Media mẫu', {}), ('mau-it', 'Kỹ thuật mẫu', {}), ('mau-tt', 'Thực tập mẫu', {}), ('mau-nghi', 'Nhân viên đã nghỉ mẫu', {'an-cung': 'sale'})]
BAI = {'an-cung': [('Vườn bồ kết và chuyện nấu nước gội', 0), ('Cách gội đúng cho tóc khô xơ', 2), ('Khách kể lại sau một tháng dùng', 3), ('Thứ tự dùng gội, xả, xịt', 2), ('Khi nào nên lấy chai tiếp theo', 4), ('Thói quen gội đầu của mẹ và bà', 1)],
       'msmile': [('Chất lụa mặc mùa nào hợp', 2), ('Cách chọn size theo cân nặng', 2), ('Khách mặc thử tại nhà', 3), ('Ba màu dễ mặc nhất', 1), ('Giặt đồ lụa để bền màu', 4), ('Hậu trường chọn vải', 0)]}


def mat_khau():
    s = open(os.path.join(os.path.dirname(GOC), 'slide-crm-hai-phong', 'mat-khau-thu.txt'), encoding='utf-8-sig').read().strip()
    return [s, *(w for w in re.split(r'[\s:]+', s) if len(w) >= 6)]


class Nap:
    def __init__(self, cong, dl):
        self.cong, self.dl, self.nguoi, self.sai = cong, dl, {}, []

    def vao(self, ten):
        if ten not in self.nguoi:
            for mk in mat_khau():
                n = Nguoi(self.cong)
                if n.post('/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk})[0] == 200:
                    self.nguoi[ten], self.mk = n, mk
                    break
            else:
                raise SystemExit('\n'.join([f'Không đăng nhập được {ten}: {str(n.post("/tt/api/vao", {"ten_dang_nhap": ten, "mat_khau": self.mk})[1])[:200]}', *self.sai[:20]]))
        return self.nguoi[ten]

    def goi(self, ten, duong, b=None):
        n = self.vao(ten)
        ma, kq = n.post(duong, b) if b is not None else n.get(duong)
        if ma != 200:
            self.sai.append(f'{ten} {duong}: {ma} {str(kq)[:160]}')
            return {}
        return kq

    def hoi(self, ma, sql, a=()):
        c = sqlite3.connect('file:' + os.path.join(self.dl, ma, 'crm.db').replace('\\', '/') + '?mode=ro', uri=True)
        try:
            return c.execute(sql, a).fetchall()
        finally:
            c.close()


def ngay(n):
    return (dt.date.today() + dt.timedelta(n)).isoformat()


def tai_khoan(p):
    q = p.vao('quantri')
    for _ in range(120):  # trang tĩnh trả lời trước khi dự án mở xong
        if all(q.get(f'/{ma}/api/me')[0] == 200 for ma in BAI):
            break
        time.sleep(.5)
    for dn, ten, da in TK_MOI:
        p.goi('quantri', '/tt/api/nhan-su/luu', {'ten': ten, 'ten_dang_nhap': dn + '@example.com', 'vai_he_thong': 'thanh_vien', 'mat_khau': p.mk, 'du_an': da})
    c = sqlite3.connect(os.path.join(p.dl, 'trung-tam', 'crm.db'), timeout=10)  # bản mẫu gọi tên ngắn cho gọn
    c.execute("UPDATE tai_khoan SET ten_dang_nhap=replace(ten_dang_nhap,'@example.com','')")
    c.commit()
    c.close()


def san_pham(p, ma):
    api, sp = f'/{ma}/api', p.hoi(ma, 'SELECT ma,gia FROM san_pham ORDER BY thu_tu')
    for m, gia in sp:
        p.goi('quantri', api + '/san_pham/luu', {'ma': m, 'gia_von': round(gia * .38, -3)})
    m, gia = [s[0] for s in sp], dict(sp)
    le = gia[m[0]] + gia[m[1]]
    p.goi('quantri', api + '/san_pham/luu', {'moi': True, 'ma': 'MAUMOI', 'ten': 'Sản phẩm sắp bán (mẫu)', 'gia': 250000})  # chờ duyệt giá
    for u in (dict(loai='combo', ten='Combo hai món (mẫu)', kieu='gia', gia_tri=round(le * .92, -3), dong=[{'ma': m[0], 'so_luong': 1}, {'ma': m[1], 'so_luong': 1}]),
              dict(loai='combo', ten='Combo đủ bộ đang tắt (mẫu)', bat=False, kieu='pt', gia_tri=12, dong=[{'ma': i, 'so_luong': 1} for i in m[:3]]),
              dict(loai='km', ten='Giảm 5% cho khách cũ (mẫu)', kieu='pt', gia_tri=5, toi_da=50000, khach='cu', tu=ngay(-5), den=ngay(20)),
              dict(loai='km', ten='Tặng quà đơn lớn sắp chạy (mẫu)', kieu='tang', dong=[{'ma': m[2], 'so_luong': 1}], tu_tien=1500000, tu=ngay(5), den=ngay(12)),
              dict(loai='km', ten='Miễn phí giao đã hết hạn (mẫu)', kieu='ship', toi_da=30000, tu=ngay(-30), den=ngay(-10))):
        p.goi('quantri', api + '/uu_dai/luu', u)


def noi_dung(p, ma, mk):
    """Bài đăng đủ năm tình trạng: đã đăng, đã duyệt, chờ duyệt, bị trả lại, còn thiếu."""
    api = f'/{ma}/api/mkt'
    if ma == 'msmile':
        for ten, nen, ct in (('Trang mẫu 1', 'facebook', 2), ('Trang mẫu 2', 'facebook', 2), ('TikTok mẫu', 'tiktok', 1)):
            p.goi(mk, api + '/kenh/luu', {'ten': ten, 'nen': nen, 'chi_tieu': ct, 'gio': '11:30, 20:00' if ct == 2 else '19:00'})
    kenh = p.hoi(ma, "SELECT id,ten FROM mkt_kenh WHERE nen IN('facebook','tiktok') ORDER BY nen,thu_tu LIMIT 3")
    for d in (-21, -14, -7, -1):
        p.goi(mk, api + '/theo_doi/luu', {'ngay': ngay(d), 'ds': [{'kenh_id': k, 'so': 4200 + i * 900 + (d + 21) * (14 + i * 5)} for i, (k, _) in enumerate(kenh)]})
    gd = ['1. Biết thương hiệu', '2. Hiểu câu chuyện', '3. Biết sản phẩm', '4. Tin', '5. Mua và dùng lại']
    for i, (cd, g) in enumerate(BAI[ma]):
        hen, thieu = ngay((-3, -1, 0, 1, 2, 4)[i]), i == 5
        r = p.goi(mk, api + '/bai/luu', {'chu_de': cd + ' (mẫu)', 'giai_doan': gd[g], 'link': '' if thieu else f'https://example.com/tu-lieu/{i + 1}', 'gui': not thieu,
                                         'dang': [{'kenh_id': k, 'caption': f'{cd}. Bài viết mẫu cho {ten}.', 'hen': f'{hen}T{"11:30" if j % 2 else "09:00"}'} for j, (k, ten) in enumerate(kenh)]})
        ds = [{'id': a, 'ban': b} for a, b in p.hoi(ma, 'SELECT id,ban FROM mkt_dang WHERE bai_id=? ORDER BY id', (r.get('id', 0),))]
        if i < 3:
            p.goi('quantri', api + '/dang/duyet', {'ds': ds, 'dat': True})
        if i == 4:
            p.goi('quantri', api + '/dang/duyet', {'ds': ds[:1], 'dat': False, 'ly_do': 'Câu mở đầu còn chung chung, viết lại theo câu hỏi của khách'})
        for j, d in enumerate(ds if i < 2 else []):
            p.goi(mk, api + '/dang/xong', {'id': d['id'], 'link': f'https://example.com/bai/{i + 1}-{j + 1}', 'luc': f'{hen}T{"11:30" if j % 2 else "09:00"}'})
    for i, (loai, td, y, ad) in enumerate((('Khách hàng', 'Khách hỏi gì trước khi mua', ['Hỏi cách dùng nhiều nhất', 'Muốn xem người thật dùng'], 'Quay video hướng dẫn 30 giây'),
                                           ('Đối thủ', 'Cách một nhãn khác nuôi kênh', ['Đăng đều hai bài mỗi ngày'], 'Giữ lịch 11:30 và 20:00'),
                                           ('Kênh KOC', 'Ba kênh nhỏ hợp nhóm khách', ['Người xem chủ yếu là nữ trên 30 tuổi'], 'Gửi sản phẩm cho dùng thử'))):
        r = p.goi(mk, api + '/nghien_cuu/luu', {'loai': loai, 'tieu_de': td + ' (mẫu)', 'y': y, 'ap_dung': ad, 'link': f'https://example.com/nghien-cuu/{i + 1}', 'ngay': ngay(-i * 3)})
        if not i:
            p.goi(mk, api + '/nghien_cuu/ghim', {'id': r.get('id'), 'ghim': True})


def quang_cao(p):
    """Camp An Cung: hai đang chạy có chi 30 ngày, một tạm dừng, một còn thiếu. Khách tự khớp theo tên chiến dịch."""
    api = '/an-cung/api/mkt'
    ten = [r[0] for r in p.hoi('an-cung', "SELECT campaign FROM customers WHERE campaign<>'' AND source IN('Facebook Ads','TikTok') GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 3")]
    for i, t in enumerate(ten):
        nen = 'facebook' if p.hoi('an-cung', "SELECT source FROM customers WHERE campaign=? GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 1", (t,))[0][0] == 'Facebook Ads' else 'tiktok'
        ns = (250000, 180000, 120000)[i]
        r = p.goi('mau-mk', api + '/camp/luu', {'ten': t + ' (mẫu)', 'nen': nen, 'khop': [t], 'o': dict(san_pham='goi', muc_tieu='Nhận tin nhắn', ngan_sach=ns, bat_dau=ngay(-30), hook='Tóc khô xơ sau mỗi lần gội?',
                  content='Nội dung quảng cáo mẫu', cta='Gửi tin nhắn', video=f'https://example.com/video/{i + 1}', khop_video=True, tai_khoan='Tài khoản mẫu', page='Trang mẫu')})
        p.goi('mau-mk', api + '/camp/tt', {'id': r.get('id'), 'tt': 'Đang chạy'})
        for d in range(-30, 0):
            p.goi('mau-mk', api + '/chi/luu', {'ngay': ngay(d), 'ds': [{'camp_id': r.get('id'), 'chi': round(ns * (.75 + (d * 7 + i * 3) % 10 / 28), -3)}]})
        if i == 2:
            p.goi('mau-mk', api + '/camp/tt', {'id': r.get('id'), 'tt': 'Tạm dừng'})
    p.goi('mau-mk', api + '/camp/luu', {'ten': 'Camp mới chờ video (mẫu)', 'nen': 'facebook', 'o': dict(san_pham='xa', muc_tieu='Nhận tin nhắn', ngan_sach=150000)})


def msmile(p):
    """Việc gọi, kết quả cuộc gọi, sự cố, xin giảm giá, chấm cuộc gọi, kế hoạch camp."""
    api, tk = '/msmile/api', {2: 'mau-b', 3: 'mau-c'}
    for uid, ai in tk.items():
        moi = [r[0] for r in p.hoi('msmile', "SELECT id FROM customers WHERE owner_id=? AND status='Data mới' ORDER BY id DESC LIMIT 26", (uid,))]
        cu = [r[0] for r in p.hoi('msmile', "SELECT id FROM customers WHERE owner_id=? AND status='Giao hàng thành công' ORDER BY id LIMIT 30", (uid,))]
        for i, c in enumerate(moi[:16]):
            kq = ('Đã nói chuyện', 'Không nghe máy', 'Khách hẹn gọi lại', 'Đã gửi tin nhắn', 'Đã nói chuyện', 'Không nghe máy', 'Đã nói chuyện', 'Sai số')[i % 8]
            p.goi(ai, api + '/khach/ghi_nhan', {'customer_id': c, 'result': kq, 'note': 'Ghi chú cuộc gọi mẫu', **({'next_due': ngay(i % 3), 'next_gio': '15:30'} if kq == 'Khách hẹn gọi lại' else {})})
        for i, c in enumerate(moi[16:22]):
            p.goi(ai, api + '/viec/them', {'customer_id': c, 'title': 'Gọi tư vấn lần đầu', 'due': ngay(i % 2), 'gio': '10:00' if i % 3 == 0 else ''})
        p.goi(ai, api + '/khai_thac/len_viec', {'ids': cu[:18], 'title': 'Mời khách cũ xem mẫu mới', 'due': ngay(0), 'chia_ngay': 3})
        for i, (c, muc, mo) in enumerate(zip(cu[20:23], ('Nhẹ', 'Vừa', 'Nặng'), ('Khách nhận nhầm màu', 'Đường may bị bung sau lần giặt đầu', 'Khách báo giao thiếu một bộ'))):
            r = p.goi(ai, api + '/su_co/tao', {'customer_id': c, 'product': 'Bộ lụa mẫu 01', 'occurred': ngay(-i), 'severity': muc, 'description': mo})
            if not i:
                p.goi('mau-tn', api + '/su_co/xong', {'id': r.get('id'), 'resolution': 'Đã đổi đúng màu, khách nhận lại hàng'})
        for i, c in enumerate(moi[22:25]):
            p.goi(ai, api + '/giam/xin', {'customer_id': c, 'discount': (30000, 50000, 90000)[i], 'ly_do': 'Khách lấy hai bộ, xin bớt phí giao'})
            if i:
                g = p.hoi('msmile', "SELECT id FROM xin_giam WHERE customer_id=? AND status='cho'", (c,))
                p.goi('mau-tn', api + '/giam/duyet', {'id': g[0][0] if g else 0, 'ok': i == 1})
        for i, (tru, vp) in enumerate(((6, 'Không'), (13, 'Không'), (32, 'Không'), (8, 'Có'))):
            muc = [t['toi_da'] for t in p.sach]
            for j in range(tru):
                muc[(j * 3 + uid) % len(muc)] = max(0, muc[(j * 3 + uid) % len(muc)] - 1)
            p.goi('mau-tn', api + '/diem/luu', {'user_id': uid, 'call_code': f'MS-{uid}{i}', 'call_date': ngay(-6 * i - 1), 'points': {str(j): d for j, d in enumerate(muc)}, 'violation': vp,
                                                'strength': 'Chào hỏi rõ ràng', 'improve': 'Hỏi cân nặng trước khi tư vấn size', 'commitment': 'Nghe lại hai cuộc gọi tốt mỗi tuần', 'ngay_kem': ngay(2) if tru > 30 else ''})
    # Số quảng cáo mẫu đang chi sát trần nên phần mềm không tự đề xuất; thêm tay như người dùng làm
    for i in range(4):  # màn này chỉ nhận mã BD kèm số
        p.goi('quantri', api + '/san_pham/luu', {'moi': True, 'ma': f'BD90{i + 1}', 'ten': f'Bộ lụa mẫu BD90{i + 1}', 'gia': 359000 + i * 20000, 'gia_von': 140000, 'duyet': True})
        p.goi('mau-d', api + '/camp/sua', {'ngay': ngay(1), 'ma': f'BD90{i + 1}', 'tk': f'TK mẫu {i % 2 + 1}', 'page': f'Page mẫu {i % 2 + 1}', 'loai': 'CBO', 'ngan_sach': 250000, 'ly_do': 'Camp mẫu thêm tay'})
    ke = [r[0] for r in p.hoi('msmile', 'SELECT id FROM camp_ke_hoach WHERE ngay=? AND du_phong=0 ORDER BY stt', (ngay(1),))]
    if len(ke) > 1:
        p.goi('mau-d', api + '/camp/duyet', {'ids': ke[:len(ke) // 2], 'tt': 'duyet'})


def nap(cong, dl):
    p = Nap(cong, dl)
    import json
    kb = os.path.join(GOC, 'du_an', 'msmile', 'kich_ban.json')
    p.sach = (json.load(open(kb, encoding='utf-8')).get('cham_diem') if os.path.exists(kb) else None) or [{'toi_da': d} for d in (5, 15, 10, 10, 10, 10, 15, 10, 10, 5)]
    tai_khoan(p)
    for ma, mk in (('an-cung', 'mau-mk'), ('msmile', 'mau-d')):
        san_pham(p, ma)
        noi_dung(p, ma, mk)
    quang_cao(p)
    for ma, so in (('msmile', 30), ('an-cung', 60)):  # người mới nhận khách từ quản lý
        uid = p.hoi(ma, "SELECT id FROM users WHERE name='Chăm sóc khách mẫu'")
        ids = [r[0] for r in p.hoi(ma, "SELECT id FROM customers WHERE dnc=0 AND status IN('Giao hàng thành công','Đang CSKH') ORDER BY id DESC LIMIT ?", (so,))]
        p.goi('quantri', f'/{ma}/api/khach/giao', {'ids': ids, 'owner_id': uid[0][0] if uid else 0})
        if ma == 'msmile':
            p.goi('mau-cs', '/msmile/api/khai_thac/len_viec', {'ids': ids[:18], 'title': 'Hỏi thăm sau khi nhận hàng', 'due': ngay(0), 'chia_ngay': 3})
    msmile(p)
    i = p.hoi('trung-tam', "SELECT id FROM tai_khoan WHERE ten_dang_nhap='mau-nghi'")
    p.goi('quantri', '/tt/api/nhan-su/khoa', {'id': i[0][0] if i else 0})
    return p.sai
