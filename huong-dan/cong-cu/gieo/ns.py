"""Dữ liệu bịa cho nhóm bài Nhân sự: hồ sơ, công ba tháng, đơn từ, hợp đồng, lương tròn số. Dùng lại bộ nạp trung_tam/kiem/ns_mau.py.
Tháng trước nữa đã trả lương, tháng trước chờ Giám đốc duyệt, tháng này đang làm. Thêm tài khoản mau-ns (nhân sự), mau-kt (kế toán) và vài nhân viên.

Chụp ảnh nhóm ns thì đặt HP_NS_KIEM=1 trước khi mở máy mẫu: giờ của phần Nhân sự đứng ở 15:05 ngày làm việc gần nhất, nên hôm nào chụp bảng công cũng có người.
Không đặt thì chạy theo giờ thật và tắt lời nhắc điểm danh, để không chen vào ảnh của nhóm khác."""
import datetime as dt
import os
import subprocess
import sys

KHO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
THEM = (('mau-ns', 'Quản trị nhân sự mẫu', 'nhan_su', 1), ('mau-kt', 'Kế toán mẫu', 'ke_toan', 1), ('mau-mk', 'Marketing mẫu', 'thanh_vien', 1), ('mau-cs', 'Chăm sóc khách mẫu', 'thanh_vien', 1), ('mau-md', 'Media mẫu', 'thanh_vien', 1),
        ('mau-it', 'Kỹ thuật mẫu', 'thanh_vien', 1), ('mau-tt', 'Thực tập mẫu', 'thanh_vien', 1), ('mau-nghi', 'Nhân viên đã nghỉ mẫu', 'thanh_vien', 0))


def gieo(du_lieu):
    # Chạy riêng một tiến trình: mã Trung tâm đọc thư mục dữ liệu từ biến môi trường ngay lúc nạp
    subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.abspath(__file__)], env={**os.environ, 'HP_DU_LIEU': os.path.abspath(du_lieu)}, check=True)


def main():
    gia = os.environ.get('HP_NS_KIEM') == '1'
    if gia:
        d = dt.date.today()
        while d.isoweekday() > 5:
            d -= dt.timedelta(1)
        with open(os.path.join(os.environ['HP_DU_LIEU'], 'trung-tam', 'gio-gia.txt'), 'w', encoding='ascii') as f:
            f.write(f'{d}T15:05:00')
    sys.path[:0] = [KHO, os.path.join(KHO, 'trung_tam', 'kiem')]
    import ns_mau
    from trung_tam import nen, ns_bang_cong, ns_diem_danh, ns_ho_so, ns_luong
    from trung_tam import ns_nen as N
    c = nen.db()
    if N.db().execute('SELECT 1 FROM nhan_vien').fetchone():
        return
    for dn, ten, vai, mo in THEM:
        c.execute("INSERT OR IGNORE INTO tai_khoan(ten,ten_dang_nhap,mk,vai_he_thong,hoat_dong,tao) SELECT ?,?,mk,?,?,tao FROM tai_khoan WHERE ten_dang_nhap='quantri'", (ten, dn, vai, mo))
    tk = {r['ten_dang_nhap']: r['id'] for r in c.execute('SELECT id,ten_dang_nhap FROM tai_khoan')}
    moc = {b: c.execute(f'SELECT COALESCE(MAX(id),0) FROM {b}').fetchone()[0] for b in ('nhat_ky', 'tb_tin')}
    nay = N.gio()

    def lam_gan(n):
        """Ngày làm thứ n trước hôm nay, bỏ thứ Bảy và Chủ nhật."""
        d = nay.date()
        while n:
            d -= dt.timedelta(1)
            n -= d.isoweekday() < 6
        return d.isoformat()
    ns_diem_danh.khoi_tao()
    with N.ghi() as d:
        ns_mau.nap(N, nen.chen, ns_ho_so, tk)
        ma = {r['ma']: r['id'] for r in d.execute('SELECT id,ma FROM nhan_vien')}
        d.execute("UPDATE nhan_vien SET sdt=printf('0900000%d',100+id),chuc_danh=CASE ma WHEN 'HP17' THEN 'Viết nội dung' ELSE chuc_danh END")
        # Danh sách chức danh: để lại hai tên gõ tay cho ảnh có dòng Xem và xếp
        d.execute("INSERT OR IGNORE INTO chuc_danh(ten,cap,phong_id) SELECT chuc_danh,CASE WHEN chuc_danh LIKE 'Giám đốc%' THEN 1 WHEN chuc_danh LIKE 'Trưởng%' THEN 2 ELSE 4 END,CASE WHEN chuc_danh LIKE 'Giám đốc%' OR chuc_danh LIKE 'Trưởng%' THEN NULL ELSE phong_id END FROM nhan_vien WHERE chuc_danh NOT IN('','Viết nội dung','Kỹ thuật') GROUP BY chuc_danh")
        d.execute("INSERT OR IGNORE INTO chuc_danh(ten,cap) VALUES('Trực tin nhắn',4),('Người mẫu ảnh',5)")
        d.execute("UPDATE nhan_vien SET dia_chi='Số 12 phố Mẫu',khan_ten='Người nhà mẫu, chị gái',khan_sdt='0900000199' WHERE ma IN('HP04','HP05')")
        # Nhân viên mẫu A: một ngày quên bấm lúc về để thấy khối Cần bổ sung. Quản trị mẫu đã vào ca để không bị nhắc điểm danh
        d.execute("DELETE FROM cham WHERE nv_id=? AND ngay=? AND loai='ra'", (ma['HP04'], lam_gan(3)))
        if nay.isoweekday() < 7 and nay.hour >= 9:
            nen.chen(d, 'cham', {'nv_id': ma['HP01'], 'ngay': nay.date().isoformat(), 'luc': f'{nay.date()}T08:24:10', 'loai': 'vao', 'vp': 1, 'tao': nay.isoformat()})
        # Hai lượt lỡ điểm danh: một đã giải trình chờ xem, một chưa
        for m, n, gt in (('HP04', 2, 'Đang họp với khách ở phòng họp'), ('HP05', 4, '')):
            i = lam_gan(n)
            nen.chen(d, 'diem_danh', {'nv_id': ma[m], 'ngay': i, 'hen': f'{i}T10:20:00', 'goi': f'{i}T10:20:00', 'het': f'{i}T10:30:00', 'tt': 'lo', 'giai_trinh': gt, 'gt_luc': gt and f'{i}T11:00:00'})
        if not gia:
            N.dat_cai('nhac_dd_bat', False)
    ns_mau.chot_so(nen, N, ns_bang_cong, ns_luong, tk)
    # Nhật ký, thông báo tự sinh lúc chốt lương giả: bỏ, để màn Nhật ký và Thông báo của nhóm khác không bị chen
    for b, i in moc.items():
        c.execute(f'DELETE FROM {b} WHERE id>?', (i,))
    c.commit()


if __name__ == '__main__':
    main()
