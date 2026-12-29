"""Dữ liệu mẫu cho Khách mục tiêu: công ty bịa ở đủ hạng, thị trường, giai đoạn, kèm hội đồng mua hàng, lần tiếp cận, hai bảng tra. Tên nào cũng có "mẫu", không có công ty thật."""
from . import dv_abm as A, dv_abm_cham as C, dv_abm_tra  # noqa: F401 - khai các bảng
from .core import bay_gio, chen, cong_ngay, hom_nay

# (tên, nước, thị trường, hạng, nhóm sản phẩm, vai trò, AVL, giai đoạn, vào giai đoạn cách đây, người phụ trách thứ mấy, điểm, các vai đã biết)
KH = [('Công ty mẫu A', 'Việt Nam', 'Việt Nam', 'A', 'Nhà máy, Cảng', 'Tổng thầu', 'nop', 2, 12, 0, (17, 21, 9, 15, 13), 'kt da ms'), ('Công ty mẫu B', 'Nhật Bản', 'Đông Nam Á & Việt Nam', 'A', 'Năng lượng', 'Tổng thầu', 'chua', 1, 40, 1, (18, 20, 8, 10, 14), 'kt'),
      ('Công ty mẫu C', 'Thái Lan', 'Đông Nam Á', 'A', 'Cảng', 'Chủ đầu tư', 'duyet', 3, 6, 0, (15, 22, 10, 17, 12), 'kt da ms cdt'), ('Công ty mẫu D', 'Ả Rập Xê Út', 'Trung Đông', 'B', 'Năng lượng, Hạ tầng', 'Tổng thầu', 'nop', 4, 9, 2, (16, 18, None, 12, 13), 'da ms cdt'),
      ('Công ty mẫu E', 'Mỹ', 'Bắc Mỹ', 'B', 'Hạ tầng', 'Tổng thầu', 'chua', 0, 20, 1, None, ''), ('Công ty mẫu F', 'Việt Nam', 'Việt Nam', 'B', 'Nhà máy', 'Chủ đầu tư', 'duyet', 5, 15, 0, (14, 23, 11, 18, 15), 'kt da ms'),
      ('Công ty mẫu G', 'Indonesia', 'Đông Nam Á', 'B', 'Nhà máy', 'Chủ đầu tư', 'tu_choi', 6, 25, 2, (12, 14, 6, 9, 10), 'ms'), ('Công ty mẫu H', 'Brazil', 'Nam Mỹ', 'C', 'Cảng', 'Khai thác cảng', 'chua', 0, 20, None, None, ''),
      ('Công ty mẫu I', 'Qatar', 'Trung Đông', 'C', 'Năng lượng', 'Chủ đầu tư', '', 0, 20, None, None, ''), ('Công ty mẫu K', 'Philippines', 'Đông Nam Á', 'C', 'Hạ tầng', 'Tổng thầu', 'chua', 7, 30, 1, None, 'da')]
LY_DO = {5: 'Khách chọn vì có dự án tương tự và giao hàng đúng hẹn', 6: 'Giá cao hơn đơn vị trong nước, khách không đổi yêu cầu', 7: 'Dự án của khách dời sang năm sau'}
CHUC = {'kt': 'Trưởng phòng kỹ thuật', 'da': 'Giám đốc dự án', 'ms': 'Trưởng phòng mua sắm', 'cdt': 'Giám đốc vận hành'}
# (khách thứ mấy, cách đây, kênh, nội dung, phản hồi, việc tiếp theo, hạn cách hôm nay)
CHAM = [(0, 30, 'mail', 'Gửi thư nêu vấn đề dừng máy khi bảo trì.', 'quan_tam', '', 0), (0, 12, 'hop', 'Họp trực tuyến, khách hỏi về thời gian giao hàng.', 'hen_gap', 'Gửi bảng tiến độ mẫu trước buổi gặp', 3), (1, 45, 'in', 'Kết nối trưởng phòng kỹ thuật.', '', 'Gửi tài liệu cùng ngành', -8),
        (2, 20, 'gap', 'Khách thăm nhà máy, xem chạy thử.', 'quan_tam', '', 0), (2, 6, 'mail', 'Nhận yêu cầu báo giá.', 'hen_gap', 'Nộp báo giá kỹ thuật', 5), (3, 9, 'hop', 'Làm rõ phạm vi gói thầu.', 'quan_tam', 'Nộp hồ sơ thầu', 7), (5, 18, 'gap', 'Ký kết.', 'quan_tam', '', 0), (6, 26, 'mail', 'Khách báo chọn đơn vị khác.', 'tu_choi', '', 0)]
TD = [('Giám đốc kỹ thuật (mẫu)', 'kt', 'Chịu trách nhiệm an toàn và thông số', 'Thiết bị nhiều hãng khó ghép với nhau', 'Thiết kế, chế tạo, chạy thử một đầu mối', 'Biên bản chạy thử', 'Hồ sơ kỹ thuật', 'Một đầu mối chịu trách nhiệm'), ('Giám đốc dự án (mẫu)', 'da', 'Bị phạt khi trễ tiến độ', 'Nhà cung cấp giao chậm', 'Lịch giao theo mốc, báo sớm khi có rủi ro', 'Bảng mốc giao của dự án trước', 'Tiến độ mẫu', 'Giữ đúng mốc bàn giao'),
      ('Trưởng phòng mua sắm (mẫu)', 'ms', 'Giữ tổng chi phí', 'Giá rẻ nhưng phát sinh về sau', 'So chi phí cả vòng đời', 'Bảng so sánh chi phí', 'Hồ sơ năng lực', 'Tính đủ chi phí trước khi chọn'), ('Giám đốc vận hành (mẫu)', 'cdt', 'Máy phải chạy liên tục', 'Dừng máy là mất doanh thu', 'Bảo trì định kỳ, phụ tùng sẵn', 'Nhật ký vận hành', 'Kế hoạch bảo trì', 'Ít dừng máy hơn')]
TC = [('Tiêu chuẩn chế tạo (mẫu)', 'Đông Nam Á', 'Chứng nhận nhà máy, truy xuất vật liệu', 'Đã có chứng nhận', 'Đánh giá lại hằng năm', 'Sẵn sàng'), ('Quy định nội địa hóa (mẫu)', 'Trung Đông', 'Tỷ lệ giá trị làm trong nước', 'Chưa có đối tác', 'Cần đối tác tại chỗ', 'Đang tìm đối tác')]


def tao(db, ql, nv):
    if db.execute('SELECT 1 FROM dv_abm WHERE mau=1').fetchone():
        return
    nay, luc = hom_nay(), bay_gio()
    truoc = lambda n: min(f'{cong_ngay(nay, -n)}T09:20:00', luc)  # noqa: E731
    chung = lambda n: dict(boi=ql, created=truoc(n), updated=truoc(0))  # noqa: E731
    cd = db.execute('SELECT id FROM dv_cd WHERE mau=1 ORDER BY id LIMIT 1').fetchone()
    ids = []
    for n, (ten, nuoc, tt, hang, nhom, vai, avl, gd, cach, ai, diem, vai_co) in enumerate(KH):
        i = chen(db, 'dv_abm', dict(ma=f'MAU-{n + 1:02d}', ten=ten, nuoc=nuoc, thi_truong=tt, hang=hang, nhom=nhom, vai=vai, nhu_cau='Thiết bị cho dự án mới (dữ liệu mẫu)', tieu_chuan='Theo tiêu chuẩn của nước sở tại', avl=avl, bang_chung='Dự án tương tự đã bàn giao (mẫu)' if n % 2 == 0 else '', lam_id=None if ai is None else nv[ai],
                                    dt_chu='Giám đốc kinh doanh (mẫu)' if hang == 'A' else '', cd_id=cd[0] if cd and hang == 'A' else None, gd=gd, gd_ngay=cong_ngay(nay, -cach), ly_do=LY_DO.get(gd, ''), **({'d_' + k: v for k, v in zip(A.TIEU_CHI, diem)} | dict(diem_boi=ql, diem_luc=truoc(15), diem_ly_do='Chấm theo thông tin mẫu') if diem else {}), mau=1, **chung(60 if gd else 20)))
        ids.append(i)
        qua = [g for g in range(gd) if g < 5] + [gd] if gd < 6 else [0, 1, gd]
        for buoc, g in enumerate(qua):
            chen(db, 'dv_abm_gd', dict(abm_id=i, gd=g, ngay=cong_ngay(nay, -(cach + 9 * (len(qua) - 1 - buoc))), ly_do=LY_DO.get(g, ''), boi=ql, luc=luc))
        for t, v in enumerate(vai_co.split()):
            chen(db, 'dv_abm_nguoi', dict(abm_id=i, ten=f'Người mẫu {n + 1}.{t + 1}', chuc=CHUC[v], vai=v, qh=min(3, gd), **chung(30)))
        chen(db, 'dv_nk', dict(loai='abm', doi_id=i, user_id=ql, viec='Thêm khách', luc=truoc(60 if gd else 20)))
    for n, cach, kenh, nd, ph, tiep, han in CHAM:
        ai = nv[KH[n][9]]
        chen(db, 'dv_abm_cham', dict(abm_id=ids[n], kh=0, ngay=cong_ngay(nay, -cach), kenh=kenh, nd=nd, phan_hoi=ph, lam_id=ai, tiep=tiep, tiep_ngay=cong_ngay(nay, han) if tiep else '', tiep_lam_id=ai if tiep else None, **chung(cach)))
    for tu, den, kenh, nd in C.CHUOI:
        chen(db, 'dv_abm_cham', dict(abm_id=ids[1], kh=1, ngay=cong_ngay(nay, tu - 5), den=cong_ngay(nay, den - 5), kenh=kenh, nd=C.MAU + nd, lam_id=nv[1], chuoi=cong_ngay(nay, -5), **chung(5)))
    for ten, vai, *o in TD:
        chen(db, 'dv_abm_td', dict(ten=ten, vai=vai, **dict(zip(('ap_luc', 'noi_dau', 'giai_phap', 'bang_chung', 'tai_lieu', 'cau_chot'), o)), mau=1, **chung(30)))
    for ten, *o in TC:
        chen(db, 'dv_abm_tc', dict(ten=ten, **dict(zip(('thi_truong', 'yeu_cau', 'nang_luc', 'dieu_kien', 'tinh_trang'), o)), mau=1, **chung(30)))


def xoa(db):
    """Gọi TRƯỚC mau_dv_mkt.xoa: hàm đó xóa dòng mẫu ở ba bảng chính theo dv_mkt.BANG, ở đây dọn bảng con và liên kết."""
    for bang in ('dv_abm_gd', 'dv_abm_nguoi', 'dv_abm_cham'):
        db.execute(f'DELETE FROM {bang} WHERE abm_id IN(SELECT id FROM dv_abm WHERE mau=1)')
    db.execute('UPDATE dv_abm SET cd_id=NULL WHERE cd_id IN(SELECT id FROM dv_cd WHERE mau=1)')
    nv = '(SELECT id FROM users WHERE mau=1)'
    for bang, cac in (('dv_abm', ('lam_id', 'diem_boi', 'boi')), ('dv_abm_gd', ('boi',)), ('dv_abm_nguoi', ('boi',)), ('dv_abm_cham', ('lam_id', 'tiep_lam_id', 'boi')), ('dv_abm_td', ('boi',)), ('dv_abm_tc', ('boi',))):
        for cot in cac:
            db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN {nv}')
