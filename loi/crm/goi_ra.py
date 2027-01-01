"""Gói dữ liệu khi công ty rời đi: đọc khách, đơn và món, việc, sản phẩm của một dự án, ghi thành một tệp .xlsx nhiều trang.
Trung tâm mở riêng một tiến trình cho mỗi dự án (trung_tam/goi_roi_di.py): python loi/goi_ra.py, nhận JSON {ra, nguoi, luc} ở đầu vào, trả JSON {bang: [[tên, số dòng]]}.
Chỉ mở kho dữ liệu để đọc, trong một giao dịch đọc: người khác vẫn ghi bình thường và mọi trang cùng một thời điểm. Dòng đã xóa (bo=1) không có, như trên màn.
Cột nào cũng phải khai ở đây mới ra tệp, nên khóa kết nối, mật khẩu, phiên đăng nhập, bảng cài đặt không thể lọt theo."""
import json
import re
import sqlite3
from contextlib import closing

from . import du_an, xlsx_ghi

LOAI_VIEC = {'goi': 'Gọi', 'follow': 'Chăm trước mua', 'cskh': 'Chăm sau mua', 'giao': 'Giao hàng', 'su_co': 'Sự cố', 'khac': 'Việc khác'}
TT_VIEC = {'cho': 'Chưa làm', 'tam_dung': 'Tạm dừng', 'xong': 'Đã xong', 'huy': 'Đã hủy'}
_U = lambda cot: f'(SELECT name FROM users WHERE id={cot})'  # noqa: E731
_co = lambda v: 'Có' if v else ''  # noqa: E731


def _ten(ds):
    """Đổi mã đang lưu thành chữ trên màn; mã lạ thì giữ nguyên để không mất dữ liệu."""
    d = dict(enumerate(ds)) if isinstance(ds, (list, tuple)) else ds
    return lambda v: d.get(v, v)


def _ds(v, ten=None):
    """Danh sách lưu dạng JSON thành chữ cách nhau dấu phẩy. Hỏng thì trả nguyên chữ đang lưu."""
    try:
        o = json.loads(v or '[]')
    except ValueError:
        return v
    return ', '.join(str((ten or {}).get(i, i)) if not isinstance(i, (dict, list)) else json.dumps(i, ensure_ascii=False) for i in o) if isinstance(o, list) else v


def _o_ho_so():
    """Các ô hồ sơ khách riêng của dự án."""
    for t in du_an.TRUONG:
        k, lc = t['kieu'], t.get('lua_chon')
        doi = _co if k == 'co' else (lambda v, lc=lc: _ds(v, lc)) if k == 'nhieu' else None
        yield t['ten'], k if k in ('so', 'ngay') else 'chu', f"c.{t['khoa']}", doi


def ban_le():
    """[(trang, FROM và WHERE, xếp theo, [(tên cột, dạng, lấy từ, hàm đổi)])]. Mỗi trang đếm đúng bằng số dòng của bảng chính."""
    khach = [('Khách hàng', 'chu', 'c.name'), ('Số điện thoại', 'chu', 'c.phone')]
    return [
        ('Khách hàng', 'customers c', 'c.id', [
            ('Mã khách', 'ma', 'c.id'), ('Xưng hô', 'chu', 'c.xung_ho'), ('Tên khách', 'chu', 'c.name'), ('Số điện thoại', 'chu', 'c.phone'), ('Địa chỉ', 'chu', 'c.dia_chi'), ('Khu vực', 'chu', 'c.area'), ('Tuổi', 'chu', 'c.age'),
            ('Trạng thái', 'chu', 'c.status'), ('Khách cũ chưa chăm', 'chu', 'c.trong_kho', _co), ('Người phụ trách', 'chu', _U('c.owner_id')), ('Nguồn', 'chu', 'c.source'), ('Chiến dịch', 'chu', 'c.campaign'), ('Nội dung quảng cáo', 'chu', 'c.ad_content'),
            ('Mong muốn', 'chu', 'c.wish'), ('Đang dùng', 'chu', 'c.current_product'), ('Ngân sách', 'chu', 'c.budget'), ('Giải pháp đã tư vấn', 'chu', 'c.solution'), ('Băn khoăn', 'chu', 'c.concern'), ('Lý do chưa mua', 'chu', 'c.lost_reason'),
            *_o_ho_so(), ('Lượng còn', 'chu', 'c.remaining'), ('Dự kiến hết', 'chu', 'c.runout'), ('Ghi chú', 'chu', 'c.note'), ('Người giới thiệu', 'chu', 'c.gioi_thieu'), ('Link Facebook', 'chu', 'c.link_fb'),
            ('Đồng ý liên hệ', 'chu', 'c.consent'), ('Kênh đồng ý', 'chu', 'c.consent_channel'), ('Giờ đồng ý', 'chu', 'c.consent_time'), ('Không liên hệ nữa', 'chu', 'c.dnc', _co), ('Tư vấn lần đầu', 'gio', 'c.tu_van_dau'),
            ('Ngày thêm', 'gio', 'c.created'), ('Cập nhật', 'gio', 'c.updated'), ('Dữ liệu mẫu', 'chu', 'c.mau', _co)]),
        ('Đơn hàng', 'orders o LEFT JOIN customers c ON c.id=o.customer_id', 'o.id', [
            ('Mã đơn', 'ma', 'o.id'), ('Mã khách', 'ma', 'o.customer_id'), *khach, ('Ngày lên đơn', 'gio', 'o.created'), ('Loại đơn', 'chu', 'o.loai'), ('Đơn gốc', 'ma', 'o.goc_id'), ('Trạng thái', 'chu', 'o.status'), ('Lý do hủy, hoàn', 'chu', 'o.reason'),
            ('Sản phẩm', 'chu', 'o.hang'), ('Số món', 'so', 'o.so_luong'), ('Tiền hàng', 'so', 'o.subtotal'), ('Giảm giá', 'so', 'o.discount'), ('Phí giao', 'so', 'o.ship'), ('Tổng tiền', 'so', 'o.total'), ('Thanh toán', 'chu', 'o.pay'), ('Ngày thu tiền', 'ngay', 'o.paid_at'),
            ('Người nhận', 'chu', 'o.receiver'), ('Số người nhận', 'chu', 'o.phone'), ('Địa chỉ giao', 'chu', 'o.address'), ('Hẹn giao', 'ngay', 'o.eta'), ('Đơn vị vận chuyển', 'chu', 'o.van_chuyen'), ('Mã vận đơn', 'chu', 'o.ma_vd'), ('Ngày khách nhận', 'ngay', 'o.delivered'),
            ('Ghi chú', 'chu', 'o.note'), ('Sale chốt', 'chu', _U('o.user_id')), ('Người lên đơn', 'chu', _U('o.created_by')), ('Nguồn', 'chu', 'o.nguon'), ('Mã đơn ở nơi bán', 'chu', 'o.ma_ngoai'), ('Cửa hàng', 'chu', 'o.cua_hang')]),
        ('Món trong đơn', 'don_dong d LEFT JOIN orders o ON o.id=d.order_id LEFT JOIN san_pham s ON s.ma=d.ma', 'd.id', [
            ('Mã đơn', 'ma', 'd.order_id'), ('Ngày lên đơn', 'gio', 'o.created'), ('Trạng thái đơn', 'chu', 'o.status'), ('Mã sản phẩm', 'chu', 'd.ma'), ('Tên sản phẩm', 'chu', 's.ten'), ('Màu', 'chu', 'd.mau_sac'), ('Size', 'chu', 'd.size'),
            ('Số lượng', 'so', 'd.so_luong'), ('Giá một món', 'so', 'd.gia'), ('Số trả lại', 'so', 'd.tra'), ('Hàng tặng', 'chu', 'd.tang', _co)]),
        ('Việc', 'tasks t LEFT JOIN customers c ON c.id=t.customer_id', 't.id', [
            ('Mã việc', 'ma', 't.id'), ('Mã khách', 'ma', 't.customer_id'), *khach, ('Loại việc', 'chu', 't.kind', _ten(LOAI_VIEC)), ('Việc', 'chu', 't.title'), ('Ngày hẹn', 'ngay', 't.due'), ('Giờ hẹn', 'chu', 't.gio'), ('Trạng thái', 'chu', 't.status', _ten(TT_VIEC)),
            ('Kết quả', 'chu', 't.result'), ('Làm xong lúc', 'gio', 't.done_at'), ('Người phụ trách', 'chu', _U('t.owner_id')), ('Mã đơn', 'ma', 't.order_id'), ('Tạo lúc', 'gio', 't.created')]),
        ('Sản phẩm', 'san_pham s', 's.thu_tu,s.ma', [
            ('Mã', 'chu', 's.ma'), ('Tên', 'chu', 's.ten'), ('Tên ngắn', 'chu', 's.ngan'), ('Nhóm', 'chu', 's.nhom'), ('Giá bán', 'so', 's.gia'), ('Giá đã duyệt', 'chu', 's.gia_duyet', _co), ('Giá vốn', 'so', 's.gia_von'), ('Màu', 'chu', 's.mau_sac', _ds), ('Size', 'chu', 's.size', _ds),
            ('Thuộc tính', 'chu', 's.thuoc_tinh', _ds), ('Đang bán', 'chu', 's.dang_ban', _co), ('Ngày về', 'chu', 's.ngay_ve'), ('Ghi chú', 'chu', 's.ghi_chu')]),
    ]


def dich_vu():
    """Dự án Dịch vụ: khách mục tiêu và người phía khách, hợp đồng kèm điều khoản và đợt thu, hạng mục, gói sản phẩm."""
    from . import dich_vu as D, dv_abm as A, dv_hd_ky as K, dv_ho_so as H, dv_ht
    hd = [('Mã hợp đồng', 'ma', 'd.hd_id'), ('Hợp đồng', 'chu', 'h.ten')]
    return [
        ('Khách mục tiêu', 'dv_abm k WHERE k.bo=0', 'k.id', [
            ('Mã', 'chu', 'k.ma'), ('Tên', 'chu', 'k.ten'), ('Nước', 'chu', 'k.nuoc'), ('Thị trường', 'chu', 'k.thi_truong'), ('Hạng', 'chu', 'k.hang', _ten(A.HANG)), ('Nhóm sản phẩm', 'chu', 'k.nhom'), ('Vai trò chuỗi giá trị', 'chu', 'k.vai'), ('Nhu cầu', 'chu', 'k.nhu_cau'),
            ('Tiêu chuẩn và rào cản', 'chu', 'k.tieu_chuan'), ('Danh sách nhà cung cấp', 'chu', 'k.avl', _ten(A.AVL)), ('Bằng chứng dùng được', 'chu', 'k.bang_chung'), ('Người phụ trách', 'chu', _U('k.lam_id')), ('Giai đoạn', 'chu', 'k.gd', _ten(A.GD)), ('Từ ngày', 'ngay', 'k.gd_ngay'),
            ('Lý do', 'chu', 'k.ly_do'), ('Ghi chú', 'chu', 'k.ghi_chu'), ('Ngày thêm', 'gio', 'k.created')]),
        ('Người phía khách', 'dv_dt t WHERE t.bo=0', 't.id', [
            ('Mã', 'ma', 't.id'), ('Tên', 'chu', 't.ten'), ('Chức vụ', 'chu', 't.chuc'), ('Vai', 'chu', 't.vai', _ten({k: v[0] for k, v in dv_ht.VAI.items()})), ('Phụ trách phần', 'chu', 't.phan'), ('Ngày thêm', 'gio', 't.created')]),
        ('Hợp đồng', 'dv_hd h WHERE h.bo=0', 'h.id', [
            ('Mã', 'ma', 'h.id'), ('Loại', 'chu', 'h.loai', _ten(K.LOAI)), ('Thuộc hợp đồng', 'ma', 'h.cha_id'), ('Số', 'chu', 'h.so'), ('Tên', 'chu', 'h.ten'), ('Ngày ký', 'ngay', 'h.ky'), ('Từ ngày', 'ngay', 'h.tu'), ('Đến ngày', 'ngay', 'h.den'),
            ('Tình trạng', 'chu', 'h.tt', _ten(K.TT)), ('Giá trị', 'so', 'h.tien'), ('Người phụ trách', 'chu', _U('h.lam_id')), ('Link', 'chu', 'h.link'), ('Ghi chú', 'chu', 'h.ghi_chu')]),
        ('Điều khoản', 'dv_dk d LEFT JOIN dv_hd h ON h.id=d.hd_id WHERE d.bo=0', 'd.hd_id,d.thu_tu,d.id', [
            *hd, ('Số', 'chu', 'd.so'), ('Điều khoản', 'chu', 'd.ten'), ('Nội dung', 'chu', 'd.nd'), ('Bên làm', 'chu', 'd.ben', _ten(K.BEN)), ('Người phụ trách', 'chu', _U('d.lam_id')), ('Chu kỳ', 'chu', 'd.chu_ky', _ten(dv_ht.CHU_KY)), ('Hạn', 'ngay', 'd.han'), ('Số lượng', 'so', 'd.sl'), ('Đơn vị', 'chu', 'd.don_vi')]),
        ('Đợt thanh toán', 'dv_dot d LEFT JOIN dv_hd h ON h.id=d.hd_id WHERE d.bo=0', 'd.hd_id,d.id', [
            *hd, ('Đợt', 'chu', 'd.ten'), ('Số tiền', 'so', 'd.tien'), ('Hạn', 'ngay', 'd.han'), ('Điều kiện', 'chu', 'd.can'), ('Đã thu ngày', 'ngay', 'd.xong')]),
        ('Việc', 'dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 WHERE h.bo=0', 'h.id', [
            ('Mã việc', 'ma', 'h.id'), ('Giai đoạn', 'chu', 'g.ten'), ('Việc', 'chu', 'h.ten'), ('Loại', 'chu', 'h.nhom'), ('Mô tả', 'chu', 'h.mo_ta'), ('Xong khi', 'chu', 'h.xong_khi'), ('Người làm', 'chu', _U('h.lam_id')), ('Người làm bên ngoài', 'chu', 'h.lam_ngoai'), ('Người duyệt', 'chu', _U('h.duyet_id')),
            ('Từ ngày', 'ngay', 'h.tu'), ('Hạn', 'ngay', 'h.han'), ('Mức', 'chu', 'h.uu', _ten(D.UU)), ('Trạng thái', 'chu', 'h.tt', _ten(D.TT)), ('Đang vướng', 'chu', 'h.vuong'), ('Xong lúc', 'gio', 'h.xong_luc'), ('Link', 'chu', 'h.link')]),
        ('Sản phẩm', 'dv_goi g WHERE g.bo=0', 'g.thu_tu,g.id', [
            ('Mã', 'ma', 'g.id'), ('Tên gói', 'chu', 'g.ten'), ('Dành cho ai', 'chu', 'g.cho_ai'), ('Vấn đề giải quyết', 'chu', 'g.van_de'), ('Gồm', 'chu', 'g.gom'), ('Không gồm', 'chu', 'g.khong_gom'), ('Kết quả', 'chu', 'g.ket_qua'), ('Giá được nói ra', 'chu', 'g.gia'),
            ('Bậc', 'chu', 'g.bac', _ten(H.BAC)), ('Tình trạng', 'chu', 'g.tt', _ten(H.TT_GOI)), ('Link', 'chu', 'g.link')]),
    ]


def _cau(db, tu, cot):
    """Câu đọc của một trang. Dự án tắt từ lâu, kho còn ở dạng cũ: cột chưa có thì để trống, bảng chính chưa có thì None."""
    bang = {b: a for a, b in re.findall(r'(\w+) (\w)(?= |$)', tu) if a not in ('ON', 'AND')}
    co = {k: {r[1] for r in db.execute(f'PRAGMA table_info({b})')} for k, b in bang.items()}
    if not co[tu.split()[1]]:
        return None
    lay = ','.join(c[2] if all(t in co[k] for k, t in re.findall(r'\b(\w)\.(\w+)', c[2])) else 'NULL' for c in cot)
    return f'SELECT {lay} FROM {tu}'


def _dong(db, cau, cot):
    doi = [(i, c[3]) for i, c in enumerate(cot) if len(c) > 3 and c[3]]
    for r in db.execute(cau):
        r = list(r)
        for i, ham in doi:
            r[i] = ham(r[i])
        yield r


def ghi(kho, ra, nguoi, luc):
    """Đọc kho, ghi tệp `ra`. Trả [[tên trang, số dòng]]. Số dòng ghi ra khác số dòng trong kho thì báo lỗi, không giao tệp thiếu."""
    with closing(sqlite3.connect(f"file:{kho.replace('?', '%3f').replace('#', '%23')}?mode=ro", uri=True, timeout=30, isolation_level=None)) as db:
        db.execute('PRAGMA cache_size=-8192')
        db.execute('BEGIN')  # cùng một thời điểm cho mọi trang; chỉ đọc nên không cản ai ghi
        ds = [(ten, tu, xep, cot, _cau(db, tu, cot)) for ten, tu, xep, cot in (dich_vu() if du_an.DV else ban_le())]
        can = {ten: db.execute(f'SELECT COUNT(*) FROM {tu.split()[0]} {tu.split()[1]}' + (f" WHERE {tu.split()[1]}.bo=0" if ' WHERE ' in tu else '')).fetchone()[0] if cau else 0 for ten, tu, _, _, cau in ds}

        def trang():
            for ten, _, xep, cot, cau in ds:
                yield ten, [c[:2] for c in cot], _dong(db, f'{cau} ORDER BY {xep}', cot) if cau else ()
            yield 'Nguồn tệp', [('Mục', 'chu'), ('Nội dung', 'chu')], [('Dự án', du_an.TEN), ('Người tải', nguoi), ('Lúc', luc), *((f'Số dòng trang {t}', n) for t, n in can.items())]
        dem = xlsx_ghi.ghi(ra, trang())
    if any(dem[t] != n for t, n in can.items()):
        raise RuntimeError('Số dòng ghi ra không khớp kho dữ liệu')
    return [[t, n] for t, n in can.items()]
