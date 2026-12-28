"""Dữ liệu mẫu phần marketing của dự án Dịch vụ: chiến dịch, bài ở mọi bước, chỉ số hai tháng, rủi ro, cuộc họp. Gọi từ mau_dich_vu.py. Dòng mẫu mang mau=1, tên có "(mẫu)"."""
from . import dv_kpi, dv_mkt as M
from .core import bay_gio, chen, cong_ngay, hom_nay

LINK = 'https://example.com/bai-mau'
# (tên, mục tiêu, kênh, bắt đầu, kết thúc, trạng thái, người thứ mấy, ngân sách, đã chi, chỉ số)
CD = [('Ra mắt website mới', 'Khách cũ và khách mới biết website mới, để lại thông tin cần tư vấn', 'web,fb,in,mail', -24, 12, 1, 0, 40_000_000, 23_500_000, [('Lượt truy cập', 'lượt', 6000, 4350), ('Khách để lại thông tin', 'khách', 80, 52)]),
      ('Chuỗi bài chuyên môn', 'Lên top tìm kiếm cho nhóm câu hỏi khách hay hỏi', 'web,in,yt', -14, 30, 1, 1, 15_000_000, 4_000_000, [('Bài lên top 10', 'bài', 6, 1), ('Lượt đọc', 'lượt', 3000, 620)]),
      ('Hội thảo khách hàng', 'Gặp trực tiếp khách doanh nghiệp', 'sk,mail,zalo', 10, 38, 0, 2, None, None, [('Khách đăng ký', 'khách', 60, None), ('Cuộc hẹn sau hội thảo', 'cuộc', 12, None)]),
      ('Khảo sát khách cũ', 'Biết khách cũ cần thêm gì', 'mail,zalo', -60, -31, 3, 0, 5_000_000, 4_200_000, [('Phiếu trả lời', 'phiếu', 100, 118)])]
# (tên, kênh, chiến dịch, ngày đăng, bước, người viết)
BAI = [('Website mới có gì hay', 'web', 0, -9, 5, 0), ('Mời xem website mới', 'fb', 0, -8, 5, 0), ('Ba câu hỏi trước khi chọn nhà cung cấp', 'web', 1, -6, 5, 1), ('Hậu trường làm website', 'fb', 0, -3, 5, 0), ('Thư báo khách cũ', 'mail', 0, -1, 4, 2),
       ('Khách hàng nói gì', 'fb', 0, 0, 4, 0), ('Cách đọc một báo giá', 'web', 1, 1, 3, 1), ('Cách đọc một báo giá', 'in', 1, 2, 3, 1), ('Video giới thiệu 60 giây', 'yt', 1, 2, 2, 2), ('Mẹo nhỏ mỗi tuần', 'fb', 0, 3, 4, 0), ('Năm lỗi hay gặp', 'web', 1, 6, 1, 1), ('Năm lỗi hay gặp', 'in', 1, 7, 1, 1),
       ('Mời dự hội thảo', 'mail', 2, 12, 0, 2), ('Mời dự hội thảo', 'zalo', 2, 13, 0, 2), ('Một ngày của đội kỹ thuật', 'tt', 0, 9, 2, 0), ('Hội thảo khách hàng', 'sk', 2, 30, 0, 2), ('Hỏi đáp cùng chuyên gia', 'yt', 1, None, 0, None)]
KPI = {'Lượt truy cập website': (6000, (1250, 1420, 1380, 1510, 300)), 'Từ khóa vào top 10': (20, (9, 11, 14, 16, 17)), 'Khách tiềm năng': (120, (22, 18, 17, 19, 4)), 'Khách tiềm năng đủ điều kiện': (40, (10, 9, 9, 10, 2)), 'Chi phí mỗi khách tiềm năng': (180_000, (165_000, 172_000, 190_000, 184_000, 180_000)),
       'Lượt tiếp cận': (50_000, (11_800, 13_200, 12_100, 12_900, 2_500)), 'Lượt tương tác': (2500, (560, 480, 455, 500, 90)), 'Bài đăng đúng hẹn': (12, ())}
# (loại, tên, khả năng, ảnh hưởng, cách xử lý, người, hạn, trạng thái, chiến dịch)
RR = [('rr', 'Khách chậm gửi hình ảnh gốc', 4, 4, 'Hẹn ngày gửi trong biên bản, có ảnh thay thế sẵn', 0, 2, 1, 0), ('rr', 'Chi phí quảng cáo tăng cuối năm', 3, 4, 'Đăng nhiều bài tự nhiên hơn, xem lại mỗi tuần', 1, 9, 0, 0), ('vd', 'Biểu mẫu website không gửi được trên điện thoại', 5, 3, 'Đội website sửa, thử lại trên ba máy', 2, 1, 1, 0),
      ('rr', 'Diễn giả hội thảo đổi lịch', 2, 4, 'Có người dự phòng', 2, 14, 0, 2), ('rr', 'Tên miền sắp hết hạn', 1, 5, 'Gia hạn sớm', 0, 20, 0, None), ('vd', 'Sai số điện thoại trên bài đã đăng', 5, 2, 'Sửa bài, thêm bước soát số liên hệ', 1, -5, 2, None)]


def tao(db, ql, nv, duyet):
    nay, luc = hom_nay(), bay_gio()
    chung = lambda n: dict(boi=ql, created=f'{cong_ngay(nay, -n)}T08:30:00', updated=f'{cong_ngay(nay, -n)}T08:30:00', mau=1)  # noqa: E731
    nhay = lambda n: cong_ngay(nay, n)  # noqa: E731
    cd = []
    for ten, muc, kenh, tu, den, tt, ai, ns, chi, kpi in CD:
        i = chen(db, 'dv_cd', dict(ten=f'{ten} (mẫu)', muc_tieu=muc, kenh=kenh, tu=nhay(tu), den=nhay(den), tt=tt, lam_id=nv[ai], ngan_sach=ns, da_chi=chi, **chung(max(5, 5 - tu))))
        for t, dv, m, th in kpi:
            chen(db, 'dv_cd_kpi', dict(cd_id=i, ten=t, don_vi=dv, muc=m, thuc=th))
        chen(db, 'dv_nk', dict(loai='cd', doi_id=i, user_id=ql, viec='Tạo chiến dịch', luc=luc))
        cd.append(i)
    dau = {}
    for ten, kenh, c, ngay, tt, ai in BAI:
        d = nhay(ngay) if ngay is not None else ''
        i = chen(db, 'dv_bai', dict(ten=f'{ten} (mẫu)', kenh=kenh, cd_id=cd[c], ngay=d, gio='09:00' if d else '', tt=tt, viet_id=None if ai is None else nv[ai], duyet_id=duyet if tt >= 3 else None, goc_id=dau.get(ten), nd='Đoạn mở đầu nêu đúng câu hỏi của khách.\n\nPhần giữa trả lời ngắn gọn, có ví dụ.\n\nCuối bài mời khách để lại thông tin.' if tt else '',
                 thiet_ke=LINK if tt in (2, 3, 4) else '', link=LINK if tt == 5 else '', dang_ngay=d if tt == 5 else '', gui_luc=f'{nhay(min(ngay or 0, 0) - 1)}T10:00:00' if tt >= 3 else '', **chung(12)))
        dau.setdefault(ten, i)
        chen(db, 'dv_nk', dict(loai='bai', doi_id=i, user_id=ql if ai is None else nv[ai], viec='Tạo bài', luc=luc))
    for lui in (1, 0):  # tháng trước đủ số, tháng này tới tuần đã qua
        th = dv_kpi.lui_thang(nay[:7], lui)
        xong = dv_kpi.tuan_xong(th, nay)
        for n, (ten, dv, cach, nguoc) in enumerate(dv_kpi.MAU):
            muc, so = KPI[ten]
            i = chen(db, 'dv_kpi', dict(thang=th, ten=ten, don_vi=dv, cach=cach, nguoc=nguoc, muc=muc, nhap_id=nv[n % 3], thu_tu=n + 1, boi=ql, updated=luc, mau=1))
            for t, s in enumerate(so, 1):
                if t <= xong:
                    chen(db, 'dv_kpi_so', dict(kpi_id=i, tuan=t, so=s if not lui else round(s * .9), boi=nv[n % 3], luc=luc))
    for loai, ten, kha, anh, cach, ai, han, tt, c in RR:
        i = chen(db, 'dv_rr', dict(loai=loai, ten=f'{ten} (mẫu)', kha=kha, anh=anh, cach=cach, xl_id=nv[ai], han=nhay(han), tt=tt, cd_id=None if c is None else cd[c], kq='Đã sửa bài và báo khách' if tt == 2 else '', xong_luc=luc if tt == 2 else '', **chung(8)))
        chen(db, 'dv_nk', dict(loai='rr', doi_id=i, user_id=ql, viec='Ghi nhận', luc=luc))
    hop = [chen(db, 'dv_hop', dict(ten=f'{t} (mẫu)', ngay=nhay(n), gio='14:00', du=du, nd=nd, quyet=q, **chung(-n))) for t, n, du, nd, q in (
        ('Họp tuần', -4, 'Đội dự án, người liên hệ phía khách', 'Rà tiến độ tuần trước.\nKhách góp ý trang chủ và bộ ảnh.', 'Chốt ngày mở website mới.\nMỗi thứ Hai gửi báo cáo tuần.'), ('Họp khởi động', -44, 'Ban giám đốc, đội dự án', 'Mục tiêu, phạm vi, cách trao đổi.', 'Một đầu mối mỗi bên.'))]
    hm = [r[0] for r in db.execute('SELECT id FROM dv_hm WHERE mau=1 ORDER BY id')]
    db.execute(f"UPDATE dv_hm SET cd_id=? WHERE id IN({','.join('?' * len(hm[4:9]))})", (cd[0], *hm[4:9]))
    db.execute(f"UPDATE dv_hm SET cd_id=? WHERE id IN({','.join('?' * len(hm[10:13]))})", (cd[1], *hm[10:13]))
    db.execute(f"UPDATE dv_hm SET hop_id=? WHERE id IN({','.join('?' * len(hm[8:11]))})", (hop[0], *hm[8:11]))


def xoa(db):
    """Gọi trước khi xóa hạng mục mẫu và người mẫu. Dòng thật đang trỏ vào dòng mẫu thì gỡ liên kết, không xóa."""
    for loai, (bang, _) in M.BANG.items():
        db.execute(f'DELETE FROM dv_nk WHERE loai=? AND doi_id IN(SELECT id FROM {bang} WHERE mau=1)', (loai,))
    db.execute('DELETE FROM dv_cd_kpi WHERE cd_id IN(SELECT id FROM dv_cd WHERE mau=1)')
    db.execute('DELETE FROM dv_kpi_so WHERE kpi_id IN(SELECT id FROM dv_kpi WHERE mau=1)')
    for bang in ('dv_hm', 'dv_bai', 'dv_rr'):
        db.execute(f'UPDATE {bang} SET cd_id=NULL WHERE cd_id IN(SELECT id FROM dv_cd WHERE mau=1)')
    db.execute('UPDATE dv_hm SET hop_id=NULL WHERE hop_id IN(SELECT id FROM dv_hop WHERE mau=1)')
    db.execute('UPDATE dv_bai SET hm_id=NULL WHERE hm_id IN(SELECT id FROM dv_hm WHERE mau=1)')
    db.execute('UPDATE dv_bai SET goc_id=NULL WHERE goc_id IN(SELECT id FROM dv_bai WHERE mau=1)')
    for bang, _ in M.BANG.values():
        db.execute(f'DELETE FROM {bang} WHERE mau=1')
    nv = '(SELECT id FROM users WHERE mau=1)'
    for bang, cot in (('dv_cd', 'lam_id'), ('dv_cd', 'boi'), ('dv_bai', 'viet_id'), ('dv_bai', 'duyet_id'), ('dv_bai', 'boi'), ('dv_kpi', 'nhap_id'), ('dv_kpi', 'boi'), ('dv_kpi_so', 'boi'), ('dv_rr', 'xl_id'), ('dv_rr', 'boi'), ('dv_hop', 'boi'), ('dv_nk', 'user_id')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN {nv}')
