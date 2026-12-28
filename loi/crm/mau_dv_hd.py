"""Dữ liệu mẫu phần hợp đồng của dự án Dịch vụ: hợp đồng khung, phụ lục thay điều khoản, thỏa thuận bảo mật, biên bản, cam kết ở mọi tình trạng, đợt thanh toán. Dòng mẫu mang mau=1, tên hợp đồng có "(mẫu)". Tên và số tiền đều là giả định."""
from . import dv_ht as H
from .core import bay_gio, chen, cong_ngay, hom_nay

LINK = 'https://example.com/hop-dong-mau'
# (số, tên, nhóm, bên, chu kỳ, khối lượng, đơn vị, người giữ thứ mấy, hạn sau mấy ngày, nội dung)
DK = [('1.1', 'Bài viết website', 'pham_vi', 'hp', 'thang', 8, 'bài', 0, None, 'Bài chuyên môn, đủ hình minh họa, khách duyệt trước khi đăng.'),
      ('1.2', 'Bài đăng mạng xã hội', 'pham_vi', 'hp', 'thang', 20, 'bài', 1, None, 'Đăng trên các trang của khách theo lịch đã duyệt.'),
      ('1.3', 'Video ngắn', 'pham_vi', 'hp', 'thang', 4, 'video', 1, None, 'Mỗi video dưới 60 giây, có phụ đề.'),
      ('1.4', 'Website giới thiệu công ty', 'pham_vi', 'hp', '', 1, 'website', 0, 25, 'Bàn giao kèm tài liệu hướng dẫn quản trị.'),
      ('2.1', 'Báo cáo tháng được hai bên ký', 'nghiem_thu', 'hp', 'thang', 1, 'báo cáo', 0, None, 'Khối lượng thực tế chốt theo kế hoạch từng tháng. Nghiệm thu bằng báo cáo tháng được ký.'),
      ('2.2', 'Phản hồi nghiệm thu trong 7 ngày làm việc', 'duyet', 'khach', '', None, '', None, None, 'Quá hạn mà chưa phản hồi thì bên làm nhắc lại. Không phản hồi không phải là đã nghiệm thu.'),
      ('3.1', 'Cung cấp hình ảnh, thông tin sản phẩm', 'pham_vi', 'khach', 'thang', None, '', None, None, 'Gửi trước ngày 5 hàng tháng.'),
      ('3.2', 'Bàn giao quyền quản trị tài khoản', 'tai_san', 'khach', '', None, '', None, -70, 'Tài khoản thuộc về khách, bên làm chỉ được cấp quyền dùng.'),
      ('4.1', 'Thanh toán theo từng đợt', 'thanh_toan', 'khach', '', None, '', None, None, 'Xem tab Thanh toán.'),
      ('5.1', 'Báo trước khi không gia hạn', 'cham_dut', 'hai', '', None, '', 0, None, 'Bên muốn dừng báo bằng văn bản trước ngày hết hạn.')]
# điều khoản: [(cam kết riêng, đã giao, nghiệm thu)] của các tháng cũ tới tháng trước, None là chưa ghi
KY = {'1.1': [(None, 8, 8), (None, 8, 8), (None, 8, None), (None, 7, None)], '1.2': [(None, 20, 20), (None, 22, 20), (15, 15, 15), (None, 26, 20)], '1.3': [(None, 4, 4), (0, None, None), (None, 4, 4), None],
      '2.1': [(None, 1, 1), (None, 1, 1), (None, 1, 1), (None, 1, None)], '3.1': [(None, 1, 1), (None, 1, 1), (None, 1, 1), None]}
GHI = {15: 'Chốt giảm tại kế hoạch tháng', 0: 'Hai bên thỏa thuận nghỉ quay tháng này'}


def tao(db, ql, nv):
    nay, luc = hom_nay(), bay_gio()
    chung = dict(boi=ql, created=luc, updated=luc, mau=1)
    dau = [nay[:8] + '01']
    while len(dau) < 5:
        dau.append(H.khoang(H.ma_ky('thang', cong_ngay(dau[-1], -1)))[0])
    ky = [H.ma_ky('thang', d) for d in dau[:0:-1]]  # bốn tháng đã qua, cũ trước
    dt = [i for (i,) in db.execute('SELECT id FROM dv_dt WHERE bo=0 AND mau=1 ORDER BY id LIMIT 2')] or [chen(db, 'dv_dt', dict(ten='Người phụ trách phía khách (mẫu)', chuc='Trưởng phòng', vai='duyet', phan='', **chung))]

    def hd(ten, **k):
        i = chen(db, 'dv_hd', dict(ten=f'{ten} (mẫu)', **k, **chung))
        chen(db, 'dv_nk', dict(loai='hd', doi_id=i, user_id=ql, viec='Tạo hợp đồng mẫu', luc=luc))
        return i
    goc = hd('Hợp đồng khung dịch vụ marketing', loai='hd', so='HD-01', ky=dau[4], tu=dau[4], den=cong_ngay(nay, 52), bao_truoc=30, tt=1, tien=120_000_000, link=LINK, lam_id=ql)
    pl = hd('Phụ lục tăng bài mạng xã hội', loai='pl', cha_id=goc, so='PL-01', ky=dau[0], tu=dau[0], tt=1, link=LINK, lam_id=ql)
    hd('Thỏa thuận bảo mật thông tin', loai='bm', cha_id=goc, so='BM-01', ky=dau[4], tu=dau[4], den=cong_ngay(nay, 700), tt=1, link=LINK, lam_id=ql)
    hd('Biên bản bàn giao tài khoản', loai='bb', cha_id=goc, so='BB-01', ky=dau[3], tu=dau[3], tt=1, lam_id=ql)
    hd('Phụ lục quay phim nhà máy', loai='pl', cha_id=goc, so='PL-02', tt=0, lam_id=nv[0])
    ma = {}
    for n, (so, ten, nhom, ben, ck, sl, dv, ai, han, nd) in enumerate(DK, 1):
        ma[so] = chen(db, 'dv_dk', dict(hd_id=goc, so=so, ten=ten, nd=nd, nhom=nhom, ben=ben, chu_ky=ck, sl=sl, don_vi=dv, thu_tu=n, lam_id=None if ai is None else nv[ai % len(nv)], dt_id=dt[0] if ben != 'hp' and so != '3.1' else None, han='' if han is None else cong_ngay(nay, han), **chung))
    chen(db, 'dv_dk', dict(hd_id=pl, so='PL1.1', ten='Bài đăng mạng xã hội', nd='Tăng từ 20 lên 24 bài mỗi tháng.', nhom='pham_vi', ben='hp', chu_ky='thang', sl=24, don_vi='bài', thu_tu=1, lam_id=nv[1 % len(nv)], thay_id=ma['1.2'], **chung))
    for so, ds in KY.items():
        for k, r in zip(ky, ds):
            if r:
                cam, giao, nhan = r
                ngay = min(cong_ngay(H.khoang(k)[1], 3), nay) + ' 09:00:00'
                chen(db, 'dv_dk_ky', dict(dk_id=ma[so], ky=k, cam=cam, giao=giao, nhan=nhan, bang=LINK if nhan is not None else '', ghi_chu=GHI.get(cam, ''), boi=ql, dt_id=dt[0] if nhan is not None else None, luc=ngay, nhan_luc=ngay if nhan is not None else ''))
    chen(db, 'dv_dk_ky', dict(dk_id=ma['1.1'], ky=H.ma_ky('thang', nay), giao=3, boi=ql, luc=luc))
    chen(db, 'dv_dk_ky', dict(dk_id=ma['3.2'], ky='mot', giao=1, nhan=1, bang=LINK, boi=ql, luc=luc, nhan_luc=luc))
    for ten, tien, han, can, xong in (('Đợt 1: tạm ứng', 36_000_000, dau[4], 'Sau khi ký hợp đồng', cong_ngay(dau[4], 5)), ('Đợt 2: hai tháng đầu', 20_000_000, cong_ngay(nay, -9), 'Đủ báo cáo tháng được ký', ''), ('Đợt 3: bốn tháng đầu', 22_000_000, cong_ngay(nay, 6), 'Đủ báo cáo tháng được ký của kỳ trước', ''), ('Đợt 4: quyết toán', 42_000_000, cong_ngay(nay, 60), 'Biên bản thanh lý', '')):
        i = chen(db, 'dv_dot', dict(hd_id=goc, ten=ten, tien=tien, han=han, can=can, xong=xong, **chung))
        if han < nay and not xong:
            chen(db, 'dv_nhac', dict(dot_id=i, ngay=cong_ngay(nay, -7), cach='zalo', dt_id=dt[0], hen=cong_ngay(nay, -2), ghi_chu='Đang chờ kế toán duyệt chi', boi=ql, luc=luc))
    hm = [r[0] for r in db.execute('SELECT id FROM dv_hm WHERE mau=1 AND dk_id IS NULL ORDER BY id LIMIT 12')]
    for n, i in enumerate(hm):  # để lại vài hạng mục chưa gắn cho thấy mục "ngoài hợp đồng"
        if n % 4 != 3:
            db.execute('UPDATE dv_hm SET dk_id=? WHERE id=?', (ma[('1.1', '1.4', '1.2')[n % 4]], i))
    return goc


def xoa(db):
    """Gọi trước mau_dv_mkt.xoa. Dòng thật đang trỏ vào dòng mẫu thì gỡ liên kết; điều khoản, đợt thêm vào hợp đồng mẫu thì xóa theo hợp đồng."""
    goc = '(SELECT id FROM dv_hd WHERE mau=1)'
    dk = f'(SELECT id FROM dv_dk WHERE mau=1 OR hd_id IN {goc})'
    db.execute(f'UPDATE dv_hm SET dk_id=NULL WHERE dk_id IN {dk}')
    db.execute(f'DELETE FROM dv_dk_ky WHERE dk_id IN {dk}')
    db.execute(f"DELETE FROM dv_nk WHERE loai='dk' AND doi_id IN {dk} OR loai='hd' AND doi_id IN {goc} OR loai='dot' AND doi_id IN(SELECT id FROM dv_dot WHERE mau=1 OR hd_id IN {goc})")
    db.execute(f'UPDATE dv_dk SET thay_id=NULL WHERE thay_id IN {dk}')
    db.execute(f"DELETE FROM dv_vuot WHERE loai='ky' AND doi_id IN {dk} OR loai='hm' AND doi_id IN(SELECT id FROM dv_hm WHERE mau=1)")
    db.execute(f'DELETE FROM dv_dk WHERE mau=1 OR hd_id IN {goc}')
    db.execute(f'DELETE FROM dv_nhac WHERE dot_id IN(SELECT id FROM dv_dot WHERE mau=1 OR hd_id IN {goc})')
    db.execute(f'DELETE FROM dv_dot WHERE mau=1 OR hd_id IN {goc}')
    db.execute(f'UPDATE dv_hd SET cha_id=NULL WHERE cha_id IN {goc} AND mau=0')
    db.execute('DELETE FROM dv_hd WHERE mau=1')
    db.execute("DELETE FROM dv_dt WHERE mau=1 AND ten='Người phụ trách phía khách (mẫu)'")
