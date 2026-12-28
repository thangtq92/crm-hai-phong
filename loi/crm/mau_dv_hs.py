"""Dữ liệu mẫu phần Hồ sơ dự án: Master Context, gói, kênh, mục tiêu của một doanh nghiệp bịa ra (bán máy lọc nước). Cố ý để vài chỗ hở cho thấy phần Điểm mù làm việc. Dòng mẫu mang mau=1, tên có "(mẫu)"."""
from . import dv_ht as ht
from .core import cong_ngay, chen, hom_nay, one

# khóa phần: (nội dung, nguồn, 2 đã chốt | 1 đề xuất, người phía khách xác nhận, chốt cách đây mấy ngày, bản trước)
MC = {'dn': ('Doanh nghiệp mẫu bán, lắp và bảo trì máy lọc nước cho quán ăn, trường học và gia đình trong tỉnh.\nLàm từ 2015, một kho, hai đội lắp đặt.', 'Buổi họp khởi động', 2, 'Người liên hệ mẫu', 20, ''),
      'loi': ('Không chỉ bán máy: nhận luôn việc thay lõi đúng hạn, nước lúc nào cũng đạt như ngày đầu lắp.', 'Phỏng vấn chủ doanh nghiệp', 2, 'Người liên hệ mẫu', 20, 'Bán máy tốt, giá hợp lý, bảo hành lâu.'),
      'khach': ('Doanh nghiệp: quán ăn 50 chỗ trở lên, trường học có bếp ăn.\nKhách lẻ: gia đình có con nhỏ, dùng nước giếng.\nKhông phải khách: người chỉ tìm máy rẻ nhất.', 'Danh sách khách ba năm gần nhất', 2, '', 100, ''),
      'hoi_dong': ('Trường học: hiệu trưởng ký, kế toán xem báo giá, tổ bếp dùng hằng ngày.\nQuán ăn: chủ quán tự quyết.', 'Đội bán hàng kể lại', 1, '', 0, ''),
      'van_de': ('Không biết khi nào phải thay lõi.\nMáy hỏng giữa giờ cao điểm mà không gọi được ai.', 'Nghe 12 cuộc gọi của tổng đài', 1, '', 0, ''),
      'dinh_vi': ('Khách đang tự nhớ lịch thay lõi hoặc để tới lúc nước đục. Bên mình nhắc và tới thay đúng hạn, khách không phải nhớ.', 'Nháp sau buổi họp định vị', 1, '', 0, ''),
      'thong_diep': ('Nước sạch như ngày đầu. Bạn không phải nhớ lịch thay lõi.', 'Nháp sau buổi họp định vị', 1, '', 0, ''),
      'giong': ('Xưng "chúng tôi", gọi khách là "bạn". Câu ngắn, không dùng từ kỹ thuật khi nói với gia đình.', 'Bộ nhận diện', 2, 'Người liên hệ mẫu', 20, ''),
      'chua_biet': ('Bao nhiêu khách cũ còn đang dùng máy?\nVì sao quý trước nhiều trường hỏi giá mà không mua?', 'Họp nội bộ', 1, '', 0, '')}
GOI = [dict(ten='Kiểm tra nước tại chỗ', bac='vao', mo_hinh='ca_hai', cho_ai='Quán ăn, gia đình chưa biết nước nhà mình ra sao', van_de='Không biết nước đang dùng có đạt không', gom='Lấy mẫu, đo tại chỗ, tư vấn', khong_gom='Xét nghiệm tại phòng thí nghiệm', ket_qua='Phiếu đo và gợi ý loại máy hợp', bang_chung='Mẫu phiếu đo', gia='Miễn phí trong tỉnh', tt=1),
       dict(ten='Trọn gói quán ăn', bac='chinh', mo_hinh='b2b', cho_ai='Quán ăn 50 chỗ trở lên', van_de='Máy hỏng giữa giờ cao điểm', gom='Máy, lắp đặt, thay lõi định kỳ, có mặt trong ngày khi hỏng', khong_gom='Sửa đường nước của quán', ket_qua='Nước đạt suốt năm, không phải nhớ lịch', bang_chung='', gia='', tt=1),
       dict(ten='Gói trường học', bac='cao', mo_hinh='b2b', cho_ai='Trường có bếp ăn', van_de='Cần hồ sơ nước đạt chuẩn để trình', gom='', ket_qua='', bang_chung='', gia='', tt=0)]
# người: số là thứ tự nhân viên, '' là chưa có ai giữ
KENH = [dict(ten='Website', kenh='web', mo_hinh='ca_hai', chang='quan_tam', vai_tro='Trả lời câu hỏi khách hay tìm', nhip='2 bài một tuần', do_bang='Khách để lại thông tin', chu_tk='dn', tt=1, ai=0, xet=60, dung_khi='Sau 6 tháng không có khách nào từ bài viết'),
        dict(ten='Page Facebook', kenh='fb', mo_hinh='b2c', chang='biet', vai_tro='Cho gia đình trong tỉnh biết tới', nhip='4 bài một tuần', do_bang='Tin nhắn hỏi mua', chu_tk='hp', tt=1, ai=1, xet=-3, dung_khi='Chi phí một tin nhắn gấp đôi mức đã chốt trong 4 tuần'),
        dict(ten='Đội bán hàng tới gặp trường học', kenh='khac', mo_hinh='b2b', chang='can_nhac', vai_tro='Trình bày, đo thử tại trường', nhip='5 trường một tháng', do_bang='Số buổi gặp có người ký', chu_tk='khong', tt=1, ai='', xet=None, dung_khi=''),
        dict(ten='Nhóm Zalo khách cũ', kenh='zalo', mo_hinh='b2c', chang='giu', vai_tro='Nhắc thay lõi, xin giới thiệu khách mới', nhip='1 tin một tháng', do_bang='Khách thay lõi đúng hạn', chu_tk='', tt=0, ai=2, xet=None, dung_khi='')]
# (tầm, tên, cha, số đầu, đích, hiện tại, đơn vị, người, số ngày từ lần cập nhật)
DICH = [('3nam', 'Là bên lắp máy cho nửa số trường trong tỉnh', None, 12, 150, 56, 'trường', 0, 10), ('nam', 'Có 60 trường dùng', 0, 12, 60, 56, 'trường', 0, 10), ('quy', 'Gặp và đo thử 45 trường', 1, 0, 45, 38, 'trường', 1, 4),
        ('thang', 'Đo thử 15 trường', 2, 0, 15, 14, 'trường', 1, 2), ('quy', 'Khách cũ thay lõi đúng hạn', 1, None, 80, None, '%', None, None), ('thang', 'Đăng đủ 20 bài', None, 0, 20, 13, 'bài', 2, 1)]


def tao(db, ql, nv):
    """ql: mã quản lý; nv: danh sách mã nhân viên. Chạy lại không nhân đôi. Phần Master Context đã có người viết thì để nguyên."""
    if one(db.execute('SELECT 1 FROM dv_mc WHERE mau=1 UNION ALL SELECT 1 FROM dv_goi WHERE mau=1 LIMIT 1')):
        return
    nay, luc = hom_nay(), lambda n: f'{cong_ngay(nay, -n)}T09:00:00'
    ai = lambda n: nv[n % len(nv)] if nv and isinstance(n, int) else None  # noqa: E731

    def nk(loai, i, viec, n=0, uid=ql):
        chen(db, 'dv_nk', dict(loai=loai, doi_id=i, user_id=uid, viec=viec, luc=luc(n)))
    co = {r[0] for r in db.execute('SELECT phan FROM dv_mc')}
    for k, (nd, nguon, tt, ten, lui, truoc) in MC.items():
        if k in co:
            continue
        pb, viet = 2 if truoc else 1, ai(0) or ql
        i = chen(db, 'dv_mc', dict(phan=k, nd=nd, tt=tt, nguon=nguon, giu_id=ai(0) if tt == 2 else None, chot_boi=ql if tt == 2 else None, chot_ten=ten, chot_ngay=cong_ngay(nay, -lui) if tt == 2 else '', ra_lai=cong_ngay(nay, 90 - lui) if tt == 2 else '', pb=pb, boi=viet, updated=luc(lui), mau=1))
        for p, chu in ((1, truoc), (2, nd)) if truoc else ((1, nd),):
            chen(db, 'dv_mc_pb', dict(mc_id=i, pb=p, nd=chu, tt=tt, nguon=nguon, ly_do='Khách nói rõ hơn ở buổi sau' if p == 2 else '', boi=viet, luc=luc(lui + 5 * (pb - p))))
        nk('mc', i, f'Chốt, bản {pb}' if tt == 2 else 'Viết, bản 1', lui, ql if tt == 2 else viet)
    chung = dict(boi=ql, created=luc(12), updated=luc(3), mau=1)
    for n, g in enumerate(GOI, 1):
        nk('goi', chen(db, 'dv_goi', g | chung | dict(ten=g['ten'] + ' (mẫu)', thu_tu=n)), 'Thêm', 12)
    for k in KENH:
        d = {x: v for x, v in k.items() if x != 'ai'} | chung | dict(ten=k['ten'] + ' (mẫu)', lam_id=ai(k['ai']), xet='' if k['xet'] is None else cong_ngay(nay, k['xet']))
        nk('kenh', chen(db, 'dv_kenh', d), 'Thêm', 12)
    ma = []
    for tam, ten, cha, tu, den, so, dv, n, cap in DICH:
        ky = str(int(nay[:4]) + 2) if tam == '3nam' else ht.ma_ky(tam, nay)
        ma.append(chen(db, 'dv_dich', dict(tam=tam, ky=ky, cha_id=None if cha is None else ma[cha], ten=ten + ' (mẫu)', tu_so=tu, den_so=den, nay_so=so, don_vi=dv, nay_luc='' if cap is None else cong_ngay(nay, -cap), lam_id=ai(n), tt=0, **chung)))
        nk('dich', ma[-1], 'Thêm', 12)


def xoa(db):
    """Xóa đúng dòng mẫu, kèm lịch sử và các bản cũ của chúng."""
    db.execute('DELETE FROM dv_mc_pb WHERE mc_id IN(SELECT id FROM dv_mc WHERE mau=1)')
    db.execute('UPDATE dv_dich SET cha_id=NULL WHERE mau=0 AND cha_id IN(SELECT id FROM dv_dich WHERE mau=1)')
    for loai, bang in (('mc', 'dv_mc'), ('goi', 'dv_goi'), ('kenh', 'dv_kenh'), ('dich', 'dv_dich')):
        db.execute(f'DELETE FROM dv_nk WHERE loai=? AND doi_id IN(SELECT id FROM {bang} WHERE mau=1)', (loai,))
        db.execute(f'DELETE FROM {bang} WHERE mau=1')
