"""Phép kiểm phân quyền và cấu hình bỏ trống trong một dự án. Cũng là danh sách việc phải làm khi mở dự án mới.

Chỉ báo chỗ trống nào làm số sai hoặc quy trình đứng. Phần của Trung tâm (Chủ hệ thống, mục tiêu tháng, hoa hồng) không nằm ở đây."""
from . import phep
from .. import khach_cu, quy_trinh, quyen
from ..core import cai_dat, rows


def _nguoi(db):
    """Người đang hoạt động, trừ quản lý, kèm bộ quyền: [(dòng users, quyền)]."""
    ds = rows(db.execute("SELECT u.id,u.name,u.role,COALESCE(v.ten,'') vai FROM users u LEFT JOIN vai_tro v ON v.id=u.role WHERE u.active=1 AND u.role<>'quanly' ORDER BY u.id"))
    q = {r: quyen.cua(db, r) for r in {u['role'] for u in ds}}
    return [(u, q[u['role']]) for u in ds]


# ---------- Phân quyền ----------
@phep('tai_duoc_ca_kho_khach', 'Người không phải quản lý tải được cả kho khách', 'quyen', 'canh', man='cai-dat', duong='#cai-dat?tab=phan-quyen',
      vi_sao='Tệp tải về có số điện thoại của mọi khách. Mất tệp là mất kho khách.', cach_sua='Bỏ quyền Xuất danh sách khách ở vai trò đó, hoặc bấm bỏ qua nếu đã cân nhắc.')
def tai_duoc_ca_kho_khach(db, ng):
    return [dict(khoa=f"nguoi:{u['id']}", ten=u['name'], ct=f"Vai trò {u['vai']}: xem được cả đội và xuất được danh sách khách", duong=f"#cai-dat?tab=phan-quyen&vai={u['role']}")
            for u, q in _nguoi(db) if {'xem_het', 'khach_xuat'} <= q]


@phep('nguoi_khong_co_quyen', 'Tài khoản đang mở mà không có quyền gì', 'quyen', 'canh', man='cai-dat', duong='#cai-dat?tab=nhan-vien',
      vi_sao='Người này vào được phần mềm nhưng không thấy màn nào, thường do vai trò bị xóa hoặc để trống.', cach_sua='Chọn lại vai trò cho tài khoản, hoặc khóa tài khoản.')
def nguoi_khong_co_quyen(db, ng):
    return [dict(khoa=f"nguoi:{u['id']}", ten=u['name'], ct=f"Vai trò {u['vai']} chưa bật quyền nào" if u['vai'] else 'Vai trò không còn trong danh sách') for u, q in _nguoi(db) if not q]


# ---------- Cấu hình ----------
@phep('thieu_nguoi_nhan_viec', 'Chưa có người nhận khách, nhận sự cố', 'cau_hinh', 'nguy', man='cai-dat', duong='#cai-dat?tab=nhan-vien',
      vi_sao='Không có người nhận thì khách mới không chia được, sự cố không gửi được.', cach_sua='Thêm tài khoản hoặc đổi vai trò cho đúng người.')
def thieu_nguoi_nhan_viec(db, ng):
    kq = []
    if not db.execute("SELECT 1 FROM users WHERE role='quanly' AND active=1").fetchone():
        kq.append(dict(khoa='quan_ly', ten='Chưa có quản lý nào đang làm', ct='Nhân viên báo sự cố sẽ bị từ chối vì không có người nhận'))
    if not khach_cu.nguoi_nhan(db):
        kq.append(dict(khoa='nhan_khach', ten='Chưa có ai được nhận khách', ct='Không vai trò nào đang dùng có quyền nhận khách'))
    return kq


@phep('chinh_sach_trong', 'Chính sách bán hàng còn trống', 'cau_hinh', 'canh', man='cai-dat', duong='#cai-dat?tab=chinh-sach',
      vi_sao='Trợ lý cuộc gọi đọc đúng ô này. Để trống thì sale phải hỏi lại hoặc hứa sai với khách.', cach_sua='Điền nội dung ở Cài đặt, mục Chính sách.')
def chinh_sach_trong(db, ng):
    from ..api_cai_dat import CHU  # nạp muộn: tệp này cần các API lõi đã sẵn sàng
    cd = cai_dat(db)
    return [dict(khoa=k, ten=t, ct='Chưa có nội dung') for k, t in CHU.items() if not str(cd.get(k) or '').strip()]


@phep('moc_khong_loi_nhan', 'Mốc chăm lại chưa có lời nhắn', 'cau_hinh', 'canh', man='cai-dat', duong='#cai-dat?tab=quy-trinh',
      vi_sao='Tới mốc này sale được nhắc gọi khách nhưng không có câu gợi ý để nói.', cach_sua='Điền lời nhắn ở Cài đặt, mục Quy trình chăm lại.')
def moc_khong_loi_nhan(db, ng):
    kq = []
    for bo, moc in quy_trinh.BO.items():
        loi = quy_trinh.loi_nhan(bo)
        kq += [dict(khoa=f'{bo}:{n}', ten=f'{quy_trinh.TEN_BO[bo]}, ngày {n}', ct=ten) for n, ten in sorted(moc.items()) if not loi.get(n, '').strip()]
    return kq


@phep('con_du_lieu_mau', 'Còn dữ liệu mẫu trộn với dữ liệu thật', 'cau_hinh', 'canh', man='cai-dat', duong='#cai-dat?tab=du-lieu',
      vi_sao='Khách và đơn mẫu được cộng vào doanh số, tỷ lệ chốt và số khách.', cach_sua='Xóa dữ liệu mẫu trước khi dùng thật.')
def con_du_lieu_mau(db, ng):
    from ..api_nguon import _so_mau  # nạp muộn: tệp này cần các API lõi đã sẵn sàng
    n = _so_mau(db)
    return [dict(khoa='khach_mau', ten='Khách mẫu', ct=f'{n} khách mẫu và các đơn của họ')] if n else []


@phep('nguoi_ban_pos_chua_noi', 'Người bán ở POS Cake chưa nối với nhân viên', 'cau_hinh', 'canh', man='ket-noi', duong='#ket-noi?tab=nv', nguon='pancake',
      vi_sao='Đơn của người này vào CRM mà không có người bán, nên bảng xếp hạng và hoa hồng thiếu số.', cach_sua='Mở Kết nối, mục Nhân viên, chọn đúng người. Các đơn đang chờ được ghi lại ngay.')
def nguoi_ban_pos_chua_noi(db, ng):
    from ..nguon import pancake as pc
    nv = pc.ds_nv(db)
    # chỉ báo người đã có đơn đang chờ: tài khoản POS không bán hàng thì để trống là đúng
    ds = rows(db.execute("SELECT json_extract(du_lieu,'$.nv') nv,MAX(json_extract(du_lieu,'$.nv_ten')) ten,COUNT(*) so FROM nguon_cho WHERE nguon=? AND COALESCE(json_extract(du_lieu,'$.nv'),'')<>'' GROUP BY 1 ORDER BY so DESC,1", (pc.NGUON,)))
    return [dict(khoa=f"nv:{r['nv']}", ten=r['ten'] or 'Không tên', ct=f"{r['so']} đơn đang thiếu người bán") for r in ds if not nv.get(r['nv'], {}).get('uid')]
