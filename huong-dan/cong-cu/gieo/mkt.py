"""Dữ liệu bịa cho các màn Marketing và quảng cáo. Chạy lại không chèn trùng."""
import datetime as dt
import json
import os
import sqlite3

NAY = dt.date.today()


def _ng(lui, gio=''):
    return (NAY - dt.timedelta(lui)).isoformat() + ('T' + gio if gio else '')


def _chen(c, bang_, /, **d):
    return c.execute(f"INSERT OR IGNORE INTO {bang_}({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values())).lastrowid


def _chung(c):
    """Dự án mẫu: kênh, bài đăng, nghiên cứu, camp, chi phí."""
    ten = {'facebook': ['Trang mẫu 1', 'Trang mẫu 2', 'Trang mẫu 3']}
    if not c.execute("SELECT 1 FROM mkt_kenh WHERE nen='facebook' LIMIT 1").fetchone():  # dự án không khai kenh_san thì tự thêm kênh mẫu
        for i, (t, nen, ct, gio) in enumerate([('Trang mẫu 1', 'facebook', 2, '11:30, 20:00'), ('Trang mẫu 2', 'facebook', 2, '11:30, 20:00'), ('Trang mẫu 3', 'facebook', 2, '11:30, 20:00'), ('YouTube', 'youtube', 0, ''), ('TikTok', 'tiktok', 0, '')]):
            _chen(c, 'mkt_kenh', ten=t, nen=nen, chi_tieu=ct, gio=gio, trang_thai='Đang chạy', thu_tu=i)
    for i, nen in c.execute('SELECT id,nen FROM mkt_kenh ORDER BY thu_tu,id').fetchall():
        if ten.get(nen):
            c.execute('UPDATE mkt_kenh SET ten=?, phu_trach=5 WHERE id=?', (ten[nen].pop(0), i))
    c.execute("INSERT INTO settings(key,value) VALUES('mkt_cau_cam',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (json.dumps(['cam kết 100%', 'tốt nhất', 'rẻ nhất'], ensure_ascii=False),))
    c.execute('UPDATE san_pham SET gia_von=90000 WHERE gia_von IS NULL')
    if c.execute('SELECT 1 FROM mkt_camp LIMIT 1').fetchone():
        return
    fb = [r[0] for r in c.execute("SELECT id FROM mkt_kenh WHERE nen='facebook' ORDER BY thu_tu,id")]
    for k, so in zip(fb, (12400, 8650, 3120)):
        for lui, bot in ((14, 260), (7, 130), (0, 0)):
            _chen(c, 'mkt_theo_doi', kenh_id=k, ngay=_ng(lui), so=so - bot)
    kho = 'https://drive.google.com/drive/folders/mau'
    #  chủ đề, giai đoạn, [(kênh, lùi ngày, giờ, trạng thái, caption)]
    bai = [
        ('Khách chia sẻ sau một tháng dùng', '4. Tin', [(0, 0, '11:30', 'Đã đăng', 'Một tháng dùng thử, khách nói gì?'), (1, 0, '20:00', 'Đã duyệt', 'Nghe khách kể lại một tháng đã dùng.')]),
        ('Cách chọn loại hợp với mình', '3. Biết sản phẩm', [(0, 0, '20:00', 'Đã duyệt', 'Chọn loại nào? Xem ba câu hỏi này trước.'), (2, 0, '20:30', 'Chờ duyệt', 'Ba câu hỏi giúp bạn chọn đúng loại.')]),
        ('Một ngày ở xưởng', '2. Hiểu câu chuyện', [(1, 0, '11:30', 'Chờ duyệt', 'Theo chân một ngày làm việc ở xưởng.')]),
        ('Hỏi đáp: giao hàng mấy ngày?', '5. Mua và dùng lại', [(0, -1, '11:30', 'Chờ duyệt', 'Đặt hôm nay, bao giờ nhận được?'), (1, -1, '20:00', 'Chưa đăng', '')]),
        ('Mẹo dùng tiết kiệm mà vẫn đủ', '3. Biết sản phẩm', [(0, -1, '20:00', 'Chưa đăng', 'Dùng bao nhiêu là đủ?')]),
        ('Gặp gỡ khách quen', '4. Tin', [(1, -2, '11:30', 'Chưa đăng', 'Khách quen kể chuyện.')]),
        ('Sản phẩm A có gì bên trong', '3. Biết sản phẩm', [(0, 1, '11:30', 'Đã đăng', 'Mở hộp Sản phẩm A.'), (1, 1, '20:00', 'Đã đăng', 'Trong hộp có gì?')]),
        ('Nhắc ưu đãi cuối tuần', '5. Mua và dùng lại', [(1, 1, '19:30', 'Đã duyệt', 'Ưu đãi còn tới hết Chủ nhật.')]),  # quá giờ chưa đăng: màn luôn có mục Đăng ngay, không tùy giờ chụp
        ('Vì sao chúng tôi làm nghề này', '1. Biết thương hiệu', [(0, 2, '20:00', 'Đã đăng', 'Câu chuyện ngày đầu.')]),
    ]
    for i, (chu_de, gd, ds) in enumerate(bai):
        b = _chen(c, 'mkt_bai', chu_de=chu_de, giai_doan=gd, loai='Video' if i % 2 == 0 else 'Ảnh', link='' if chu_de.startswith('Gặp gỡ') else kho, nguoi=5, created=_ng(5, '09:00:00'), updated=_ng(1, '15:00:00'))
        for k, lui, gio, tt, cap in ds:
            xong = tt in ('Đã duyệt', 'Đã đăng')
            _chen(c, 'mkt_dang', bai_id=b, kenh_id=fb[k], caption=cap, hen=_ng(lui, gio), trang_thai=tt, link='https://example.com/bai-dang' if tt == 'Đã đăng' else '',
                  dang_luc=_ng(lui, gio + ':00') if tt == 'Đã đăng' else '', nguoi_dang=5 if tt == 'Đã đăng' else None, duyet_boi=7 if xong else None, duyet_luc=_ng(max(lui, 0) + 1, '16:00:00') if xong else '')
    nc = [
        ('Khách hàng', 'Khách hỏi gì nhiều nhất trong tuần?', ['Hơn nửa khách hỏi giao mấy ngày thì tới', 'Khách sợ mua nhầm loại, muốn được chọn giúp', 'Khách mua làm quà hỏi có hộp đẹp không'], 'Làm bài hỏi đáp về giao hàng. Sale hỏi khách dùng cho ai ngay câu đầu', 1, 1),
        ('Đối thủ', 'Ba shop cùng ngành đang bán combo ra sao', ['Đều bán combo 2 món, ít shop bán lẻ', 'Video mở đầu bằng câu hỏi của khách'], 'Thử video mở đầu bằng câu khách hay hỏi', 0, 3),
        ('Xu hướng', 'Video quay bằng điện thoại được xem lâu hơn', ['Người xem dừng lại ở cảnh dùng thật', 'Video dưới 30 giây có nhiều người xem hết'], 'Quay thêm 3 video ngắn tại xưởng', 0, 5),
        ('Sản phẩm', 'Vì sao khách chọn Combo 3 món', ['Khách muốn dùng cho cả nhà', 'Khách thấy lợi hơn mua lẻ'], 'Nói rõ dùng được bao lâu khi tư vấn', 0, 8),
        ('Kênh KOC', 'Năm người có thể mời dùng thử', ['Hai người có khách xem đúng tuổi khách mình', 'Chi phí gửi mẫu thấp'], 'Gửi mẫu cho hai người đầu tiên', 0, 11),
    ]
    for loai, td, y, ap, ghim, lui in nc:
        _chen(c, 'mkt_nghien_cuu', loai=loai, tieu_de=td, y=json.dumps(y, ensure_ascii=False), ap_dung=ap, ghim=ghim, nguoi=5, ngay=_ng(lui), created=_ng(lui, '10:00:00'), link=kho)
    du = dict(san_pham='SP01', muc_tieu='Nhận tin nhắn', ngan_sach=200000, bat_dau=_ng(60), hook='Bạn đang chọn loại nào?', content='Nhắn tin để được chọn giúp.', cta='Gửi tin nhắn', video=kho, khop_video=True, tai_khoan='Tài khoản mẫu 1', page='Trang mẫu 1')
    camp = [('Video khách kể chuyện', 'facebook', 'Đang chạy', ['Quảng cáo tháng 12'], 105000, du), ('Video giới thiệu combo', 'facebook', 'Đang chạy', ['Video giới thiệu'], 195000, du),
            ('Livestream tối', 'tiktok', 'Đang chạy', ['Livestream tối thứ Năm'], 135000, du), ('Ảnh sản phẩm nền trắng', 'facebook', 'Đang chạy', [], 62000, du),
            ('Video hỏi đáp giao hàng', 'facebook', 'Đang chuẩn bị', [], 0, {**du, 'video': '', 'khop_video': False, 'tai_khoan': '', 'bat_dau': _ng(-2)})]
    for n, (ten_c, nen, tt, khop, chi, o) in enumerate(camp, 1):
        i = _chen(c, 'mkt_camp', ma=f'QC{n:03}', ten=ten_c, nen=nen, trang_thai=tt, o=json.dumps(o, ensure_ascii=False), khop=json.dumps(khop, ensure_ascii=False), nguoi=5, created=_ng(60, '09:00:00'), updated=_ng(1, '09:00:00'))
        for lui in range(1, 61) if chi else ():
            _chen(c, 'mkt_chi', camp_id=i, ngay=_ng(lui), chi=round(chi * (0.85 + lui * 7 % 11 / 33) / 1000) * 1000, nguoi=5, luc=_ng(lui - 1, '08:30:00'))


def _ads(c):
    """Dự án mẫu 2: số lấy từ Facebook, ID quảng cáo trên đơn, lịch sử nạp."""
    if not c.execute("SELECT 1 FROM nap_ads LIMIT 1").fetchone():
        for bang in ('ads', 'ds', 'vd'):
            cot = {'ads': 'ads_ngay', 'ds': 'ds_dong'}.get(bang)
            so, tu, den = c.execute(f'SELECT COUNT(*),MIN(ngay),MAX(ngay) FROM {cot}').fetchone() if cot else (1447, _ng(59), _ng(0))
            _chen(c, 'nap_ads', luc=_ng(0, '00:01:00'), user_id=1, tep='so-lieu-mau.xlsx', bang=bang, so=so, tu=tu, den=den)
    if c.execute('SELECT 1 FROM fb_qc_ngay LIMIT 1').fetchone():
        return
    ds = c.execute('SELECT DISTINCT camp,tk,ma,page FROM ads_ngay ORDER BY 1').fetchall()
    cua = {}
    for i, (camp, tk, ma, page) in enumerate(ds, 1):
        ci, gi, qi = f'9000{i:06}', f'9100{i:06}', f'9200{i:06}'
        _chen(c, 'fb_camp', id=ci, ten=camp, tk=tk, tk_id=tk[-1] * 8, ma=ma, page=page, bat=int(i % 5 != 0), ngan_sach=100000, mess=1)
        _chen(c, 'fb_nhom', id=gi, ten=camp + ' nhóm 1', camp_id=ci, ma=ma, page=page, bat=1, toi_uu='Tin nhắn')
        for s in (0, 1):
            _chen(c, 'fb_qc', id=f'{qi}{s}', ten=f'Video mẫu {s + 1}', nhom_id=gi, camp_id=ci, luc=_ng(0, '06:00:00'))
        cua.setdefault(ma, []).append(qi)
        for ngay, chi, ht, ck, tn, dfb, dt_fb in c.execute('SELECT ngay,SUM(chi),SUM(hien_thi),SUM(click),SUM(tin_nhan),SUM(don_fb),SUM(dt_fb) FROM ads_ngay WHERE camp=? AND tk=? AND page=? GROUP BY 1', (camp, tk, page)).fetchall():
            for s, p in ((0, .06), (1, .04)):
                _chen(c, 'fb_qc_ngay', ngay=ngay, qc_id=f'{qi}{s}', nhom_id=gi, camp_id=ci, chi=round(chi * p), hien_thi=round(ht * p * 2), click=round(ck * p * 2), tin_nhan=round(tn * p * 4), don_fb=0, dt_fb=0)
    moi = [q for v in cua.values() for q in v]
    for n, (o, ngay, total, ma, trang) in enumerate(c.execute("SELECT o.id,substr(o.created,1,10),o.total,(SELECT ma FROM don_dong WHERE order_id=o.id LIMIT 1),o.status FROM orders o WHERE o.loai='Bán'").fetchall()):
        chon = cua.get(ma) or moi
        qc = f'{chon[n % len(chon)]}{n % 2}' if n % 7 else ''
        _chen(c, 'don_pos', order_id=o, shop='1', ma=f'M{o:05}', tt_goc=3 if trang == 'Giao thành công' else 2)
        c.execute("UPDATE don_pos SET quang_cao=? WHERE order_id=? AND quang_cao=''", (qc, o))
        if trang != 'Hoàn hàng':
            c.execute('UPDATE fb_qc_ngay SET don_fb=don_fb+1, dt_fb=dt_fb+? WHERE ngay=? AND qc_id=?', (total, ngay, qc))
    ch = dict(luc=_ng(0, '06:00:00'), kiem_luc=_ng(0, '06:00:00'), nguon='fb', dau=_ng(59), cuoi=_ng(0), loi='', dung='', tk=[dict(id='11111111', ten='TK mẫu 1'), dict(id='22222222', ten='TK mẫu 2')])
    c.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)', ('nguon_ads_that', json.dumps(ch, ensure_ascii=False)))


def gieo(du_lieu):
    for ma, lam in (('an-cung', _chung), ('msmile', _ads)):
        c = sqlite3.connect(os.path.join(du_lieu, ma, 'crm.db'), timeout=20)
        lam(c)
        c.commit()
        c.close()
