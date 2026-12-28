"""Dữ liệu mẫu cho chỉ số nhiều kỳ của dự án Dịch vụ: thêm bốn tháng trước hai tháng của mau_dv_mkt.py, hồ sơ chỉ số, mục tiêu quý và năm. Gọi SAU mau_dv_mkt.tao và phần mẫu hợp đồng, xóa TRƯỚC mau_dv_mkt.xoa.
Tên chỉ số phải khớp với tháng đang có nên không mang chữ "(mẫu)", nhận ra bằng mau=1."""
from . import dv_ht, dv_kpi as K
from .core import bay_gio, chen, hom_nay
from .mau_dv_mkt import KPI

# (tên, loại, công thức, nguồn, bên giữ, chia cho khách)
HS = [('Lượt truy cập website', 'muc_tieu', 'Số phiên truy cập trong tuần, bỏ lượt của người trong công ty', 'Công cụ đo lượt truy cập của website', 'hp', 1),
      ('Từ khóa vào top 10', 'cam_ket', 'Số từ khóa trong danh sách đã chốt đứng từ hạng 1 tới 10 vào ngày cuối tuần', 'Công cụ theo dõi thứ hạng', 'hp', 1),
      ('Khách tiềm năng', 'muc_tieu', 'Người để lại số điện thoại hoặc email, mỗi người tính một lần', 'Biểu mẫu website và tin nhắn', 'hp', 1),
      ('Khách tiềm năng đủ điều kiện', 'muc_tieu', 'Khách tiềm năng mà đội bán hàng của khách xác nhận đúng nhu cầu', 'Đội bán hàng phía khách gửi mỗi thứ Hai', 'khach', 0),
      ('Chi phí mỗi khách tiềm năng', 'muc_tieu', 'Tiền quảng cáo trong tuần chia cho số khách tiềm năng', '', 'hp', 0),
      ('Lượt tiếp cận', 'theo_doi', 'Số người thấy bài ít nhất một lần', 'Báo cáo của từng kênh', 'hp', 0),
      ('Bài đăng đúng hẹn', 'cam_ket', 'Bài đã đăng không trễ hơn ngày trong lịch', 'CRM tự đếm từ Lịch nội dung', 'hp', 1)]
QUY = {'Lượt truy cập website': 18_000, 'Từ khóa vào top 10': 20, 'Khách tiềm năng': 400, 'Khách tiềm năng đủ điều kiện': 120}  # khách tiềm năng cố ý lệch tổng ba tháng để thấy lời nhắc
NAM = {'Lượt truy cập website': 60_000}
DA = {2: .85, 3: .8, 4: .7, 5: .6}  # tháng càng xa thì số càng thấp


def tao(db, ql, nv):
    nay, luc = hom_nay(), bay_gio()
    for lui, he_so in DA.items():
        th = K.lui_thang(nay[:7], lui)
        if db.execute('SELECT 1 FROM dv_kpi WHERE thang=? AND bo=0 LIMIT 1', (th,)).fetchone():
            continue
        for n, (ten, dv, cach, nguoc) in enumerate(K.MAU):
            if cach in K.TU_DEM:  # bài mẫu chỉ có ở hai tháng gần đây, nên chỉ số này bắt đầu muộn hơn
                continue
            muc, so = KPI[ten]
            i = chen(db, 'dv_kpi', dict(thang=th, ten=ten, don_vi=dv, cach=cach, nguoc=nguoc, muc=muc, nhap_id=nv[n % len(nv)], thu_tu=n + 1, boi=ql, updated=luc, mau=1))
            for t, s in enumerate(so[:K.so_tuan(th)], 1):
                chen(db, 'dv_kpi_so', dict(kpi_id=i, tuan=t, so=round(s * (2 - he_so if nguoc else he_so)), boi=nv[n % len(nv)], luc=luc))
    dk = db.execute("SELECT id FROM dv_dk WHERE mau=1 AND bo=0 AND nhom IN('kpi','pham_vi') ORDER BY nhom<>'kpi',id LIMIT 1").fetchone()
    for ten, loai, cong_thuc, nguon, ben, chia in HS:
        i = chen(db, 'dv_cs', dict(ten=ten, loai=loai, cong_thuc=cong_thuc, nguon=nguon, ben=ben, dk_id=dk[0] if dk and loai == 'cam_ket' else None, chia=chia, boi=ql, created=luc, updated=luc, mau=1))
        for loai_ky, ds in (('quy', QUY), ('nam', NAM)):
            if ten in ds:
                chen(db, 'dv_cs_muc', dict(cs_id=i, ky=dv_ht.ma_ky(loai_ky, nay), muc=ds[ten], boi=ql, luc=luc))


def xoa(db):
    """Dòng thật đang trỏ vào hồ sơ mẫu thì gỡ liên kết, không xóa."""
    db.execute('DELETE FROM dv_cs_muc WHERE cs_id IN(SELECT id FROM dv_cs WHERE mau=1)')
    db.execute("DELETE FROM dv_nk WHERE loai='cs' AND doi_id IN(SELECT id FROM dv_cs WHERE mau=1)")
    db.execute('UPDATE dv_dich SET cs_id=NULL WHERE cs_id IN(SELECT id FROM dv_cs WHERE mau=1)')
    db.execute('DELETE FROM dv_cs WHERE mau=1')
    db.execute('DELETE FROM dv_kpi_so WHERE kpi_id IN(SELECT id FROM dv_kpi WHERE mau=1)')
    db.execute('DELETE FROM dv_kpi WHERE mau=1')
    for bang in ('dv_cs', 'dv_cs_muc'):
        db.execute(f'UPDATE {bang} SET boi=NULL WHERE boi IN(SELECT id FROM users WHERE mau=1)')
