"""Dữ liệu mẫu cho Kênh LinkedIn lãnh đạo: năm kênh ở bốn lớp, cơ cấu nội dung, ma trận bốn tuần, bài đã đăng có và chưa có kết quả. Tên người, tên công ty đều bịa, có "(mẫu)"."""
from . import dv_nh, dv_nh_tuan as T  # noqa: F401 - khai bảng
from .core import bay_gio, chen, cong_ngay, hom_nay

LINK = 'https://example.com/kenh-mau'
# (mã, lớp, tên, chủ kênh, chức danh, dòng tiêu đề, giọng điệu, chủ đề, rào chắn, từ, đến, thứ, giờ, trạng thái, tuyến)
KENH = [('K1', 1, 'Trang Công ty mẫu A', '', '', 'Công ty mẫu A, thiết bị cho xưởng vừa và nhỏ', 'Rõ ràng, khách quan, có số liệu đi kèm', 'Năng lực, dự án đã bàn giao, kiến thức chọn thiết bị', 'Không nêu tên khách khi chưa được phép', 2, 3, '0,2,4', '09:00', 2, (('Dự án đã làm', 50), ('Kiến thức chọn mua', 30), ('Đời sống xưởng', 20))),
        ('K2', 2, 'Giám đốc mẫu', 'Anh Giám đốc mẫu', 'Giám đốc', 'Giám đốc Công ty mẫu A, giúp xưởng nhỏ chạy ổn định', 'Điềm đạm, kể chuyện thật, ngắn', 'Góc nhìn quản trị, bài học khi làm dự án', 'Không bán hàng trực tiếp, không bình luận đối thủ', 2, 2, '1,3', '08:30', 2, (('Góc nhìn kỹ thuật', 40), ('Chuyện dự án', 30), ('Tầm nhìn', 20), ('Con người', 10))),
        ('K3', 3, 'Trưởng phòng kỹ thuật mẫu', 'Chị Kỹ thuật mẫu', 'Trưởng phòng kỹ thuật', 'Trưởng phòng kỹ thuật, chia sẻ cách vận hành an toàn', 'Chính xác, đi vào chi tiết', 'Kiểm tra định kỳ, lỗi hay gặp', 'Không đăng bản vẽ nội bộ', 1, 1, '2', '10:00', 1, (('Hướng dẫn', 60), ('Hỏi đáp', 40))),
        ('K4', 4, 'Kinh doanh mẫu', 'Anh Kinh doanh mẫu', 'Phụ trách kinh doanh', 'Tư vấn chọn thiết bị theo ngân sách', 'Gần gũi, trả lời nhanh', 'Câu hỏi khách hay hỏi', 'Không hứa giá, không hứa ngày giao', 1, 2, '3', '14:00', 0, ()),
        ('K5', 3, 'Chuyên gia mẫu', 'Cô Chuyên gia mẫu', 'Cố vấn', 'Cố vấn an toàn lao động', 'Thân thiện', 'An toàn lao động', '', 1, 1, '4', '09:30', 3, (('An toàn', 100),))]
TRUC = ('An toàn khi vận hành', 'Chi phí cả vòng đời', 'Tay nghề và kỷ luật xưởng', 'Dịch vụ sau bàn giao')
GOC = {'K1': ('Năm điểm phải kiểm trước mỗi ca', 'Bảng so chi phí ba năm', 'Một ngày ở tổ hàn', 'Quy trình tiếp nhận báo hỏng'), 'K2': ('Điều tôi học được sau một lần dừng máy', 'Rẻ lúc mua, đắt lúc chạy', 'Vì sao tôi khen người báo lỗi', ''), 'K3': ('Cách đọc phiếu kiểm định', 'Tính tuổi thọ một chi tiết', '', '')}
# (kênh, tên, lùi mấy ngày, tuyến thứ mấy, kết quả hoặc None)
DANG = [('K1', 'Bàn giao xưởng số một', 30, 0, (4200, 180, 14, 9, 60)), ('K1', 'Ba câu hỏi trước khi chọn thiết bị', 23, 1, (3100, 95, 6, 4, 41)), ('K1', 'Bữa cơm trưa ở xưởng', 16, 2, (5200, 310, 38, 12, 8)), ('K1', 'Xưởng số hai chạy thử', 9, 0, (2800, 120, 9, 5, 33)), ('K1', 'Trước và sau cải tạo', 5, 0, None),
        ('K2', 'Bài học từ dự án đầu tiên', 21, 1, (6100, 420, 55, 21, 30)), ('K2', 'Nhân viên giỏi cần gì', 14, 3, (3900, 260, 41, 8, None)), ('K2', 'Khi nào nên nói không với khách', 7, 0, None), ('K3', 'Kiểm tra dầu đúng cách', 25, 0, (900, 32, 3, 1, 12))]


def tao(db, ql, nv, duyet):
    if db.execute('SELECT 1 FROM dv_nh WHERE mau=1').fetchone():
        return
    nay, luc = hom_nay(), bay_gio()
    truoc = lambda n: f'{cong_ngay(nay, -n)}T08:20:00'  # noqa: E731
    kenh, tuyen = {}, {}
    for n, (ma, lop, ten, chu, chuc, tieu, giong, chu_de, rao, a, b, thu, gio, tt, ds) in enumerate(KENH):
        ky = dict(ky_ten=chu or 'Người đại diện mẫu', ky_ngay=cong_ngay(nay, -33), ky_nd='Xác nhận qua email (mẫu)') if tt in (2, 3) else {}
        i = kenh[ma] = chen(db, 'dv_nh', dict(ma=ma, lop=lop, ten=f'{ten} (mẫu)', chu_ten=chu, chuc=chuc, tieu_de=tieu, link=LINK, giong=giong, chu_de=chu_de, rao=rao, tu_bai=a, den_bai=b, thu=thu, gio=gio, viet_id=nv[n % 3], duyet_id=duyet, tt=tt, boi=ql, created=truoc(35), updated=luc, mau=1, **ky))
        tuyen[ma] = [chen(db, 'dv_nh_tuyen', dict(nh_id=i, ten=t, tl=tl, thu_tu=k)) for k, (t, tl) in enumerate(ds)]
        chen(db, 'dv_nk', dict(loai='nh', doi_id=i, user_id=ql, viec='Thêm kênh', luc=truoc(35)))
    dau = T.dau_tuan(nay)
    for n, truc in enumerate(TRUC):
        t = cong_ngay(dau, 7 * n)
        db.execute('INSERT OR IGNORE INTO dv_nh_tuan(tuan,truc,boi,updated,mau) VALUES(?,?,?,?,1)', (t, truc, ql, luc))
        for ma, ds in GOC.items():
            if ds[n]:
                chen(db, 'dv_nh_o', dict(tuan=t, nh_id=kenh[ma], goc=ds[n], boi=ql, updated=luc))
    viet = {k[0]: nv[n % 3] for n, k in enumerate(KENH)}
    bai = lambda ma, ten, tt, ngay, t, **k: chen(db, 'dv_bai', dict(ten=f'{ten} (mẫu)', kenh='in', nh_id=kenh[ma], tuyen_id=tuyen[ma][t], nd='Mở bài bằng một chuyện thật.\n\nNói một ý chính.\n\nKết bằng một câu hỏi.', viet_id=viet[ma], duyet_id=duyet, ngay=ngay, gio='09:00', tt=tt, boi=ql, created=truoc(34), updated=luc, mau=1, **k))  # noqa: E731
    for ma, ten, lui, t, so in DANG:
        ngay = cong_ngay(nay, -lui)
        i = bai(ma, ten, 5, ngay, t, dang_ngay=ngay, link=LINK + '/bai')
        if so:
            chen(db, 'dv_nh_so', dict(zip(T.SO, so), bai_id=i, ngay=cong_ngay(ngay, 4), boi=viet[ma], updated=luc))
    for ma, n, i in (('K1', 0, bai('K1', GOC['K1'][0], 3, max(nay, cong_ngay(dau, 4)), 1, gui_luc=truoc(1))), ('K2', 1, bai('K2', GOC['K2'][1], 1, cong_ngay(dau, 8), 0))):
        db.execute('UPDATE dv_nh_o SET bai_id=? WHERE tuan=? AND nh_id=?', (i, cong_ngay(dau, 7 * n), kenh[ma]))


def xoa(db):
    """Gọi TRƯỚC mau_dv_mkt.xoa (xóa dv_nh, dv_bai mẫu cùng lịch sử, theo dv_mkt.BANG). Bài, kênh thật đang trỏ vào dòng mẫu thì gỡ liên kết."""
    nh, bai, nv = '(SELECT id FROM dv_nh WHERE mau=1)', '(SELECT id FROM dv_bai WHERE mau=1)', '(SELECT id FROM users WHERE mau=1)'
    db.execute(f'DELETE FROM dv_nh_so WHERE bai_id IN {bai}')
    db.execute(f'UPDATE dv_nh_o SET bai_id=NULL WHERE bai_id IN {bai}')
    db.execute(f'UPDATE dv_bai SET nh_id=NULL,tuyen_id=NULL WHERE nh_id IN {nh}')
    for bang in ('dv_nh_tuyen', 'dv_nh_o'):
        db.execute(f'DELETE FROM {bang} WHERE nh_id IN {nh}')
    db.execute('DELETE FROM dv_nh_tuan WHERE mau=1')
    for bang, cot in (('dv_nh', 'chu_id'), ('dv_nh', 'viet_id'), ('dv_nh', 'duyet_id'), ('dv_nh', 'boi'), ('dv_nh_tuan', 'boi'), ('dv_nh_o', 'boi'), ('dv_nh_so', 'boi')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN {nv}')
