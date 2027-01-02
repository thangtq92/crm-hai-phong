"""Danh mục, quyền xem và hàm dùng chung của phần Kinh doanh Vinalift. API ở api_kinh_doanh.py.

Quyền: 'kinh-doanh' mở màn, 'kd_ql' thấy và chia mọi khách, 'kd_tien' thấy số tiền, 'kd_duyet' duyệt báo giá. Người chỉ có 'kinh-doanh' thấy khách mình phụ trách,
khách có cơ hội hoặc phiếu bàn giao của mình. Ai được xem cả danh sách Khách mục tiêu thì ở đây cũng xem được cả, nhưng muốn sửa vẫn phải có quyền."""
import datetime as dt
import json
import re
from types import SimpleNamespace

from crm import dv_abm as A, dv_mkt as M, quyen
from crm.core import Loi, chuoi, cong_ngay, doc_int, hom_nay, one

BUOC = ['Làm rõ nhu cầu', 'Giải pháp kỹ thuật', 'Báo giá', 'Đấu thầu, đàm phán', 'Thắng', 'Thua', 'Hoãn']
BAO_GIA, THAU, THANG, THUA, HOAN = 2, 3, 4, 5, 6  # từ THANG trở đi là đã đóng
GIAO = ['Chờ nhận', 'Đã nhận', 'Trả lại', 'Đã rút']
TRA = {'chua_nhu_cau': 'Chưa có nhu cầu thật', 'sai_nguoi': 'Chưa gặp đúng người', 'thieu_tin': 'Thiếu thông tin kỹ thuật', 'ngoai_nang_luc': 'Ngoài khả năng cung cấp', 'trung': 'Đang làm với khách này rồi', 'khac': 'Lý do khác'}
KIEU_MUA = {'truc_tiep': 'Mua trực tiếp', 'canh_tranh': 'Chào giá cạnh tranh', 'thau_rong': 'Đấu thầu rộng rãi', 'thau_han_che': 'Đấu thầu hạn chế', 'tong_thau': 'Qua tổng thầu', 'chi_dinh': 'Chỉ định'}
LY_DO = {'gia': 'Giá', 'ky_thuat': 'Giải pháp kỹ thuật', 'tien_do': 'Thời gian giao', 'chung_chi': 'Chứng chỉ, hồ sơ', 'quan_he': 'Quan hệ, lòng tin', 'dich_vu': 'Bảo hành, dịch vụ', 'du_an_dung': 'Dự án dừng', 'khac': 'Khác'}
INCOTERMS = ['EXW', 'FCA', 'FAS', 'FOB', 'CFR', 'CIF', 'CPT', 'CIP', 'DAP', 'DPU', 'DDP']  # bản 2020
TIEN_TE = ['VND', 'USD', 'EUR', 'JPY', 'CNY', 'KRW', 'SGD', 'THB', 'AUD', 'CAD', 'GBP', 'INR', 'AED', 'SAR']
BG = ['Nháp', 'Chờ duyệt', 'Đã duyệt', 'Đã gửi khách', 'Trả lại']
YC = {'datasheet': 'Bảng thông số', 'case': 'Dự án đã làm', 'catalogue': 'Catalogue, hồ sơ năng lực', 'video': 'Video, hình ảnh', 'dich': 'Bản dịch', 'so_sanh': 'Bảng so sánh', 'khac': 'Khác'}
# Tám câu phải trả lời được trước khi tin là sẽ thắng. Mức 0 chưa rõ, 1 mới nghe nói, 2 có bằng chứng
HOI = {'vd': ('Vấn đề của khách', 'Khách đang vướng gì, để lâu thì mất gì'), 'ns': ('Ngân sách', 'Đã được duyệt chưa, khoảng bao nhiêu'), 'qd': ('Người ký duyệt', 'Ai ký cuối cùng, mình đã gặp chưa'), 'tc': ('Tiêu chí chọn', 'Khách chấm nhà cung cấp theo điều gì'),
       'qt': ('Quy trình mua', 'Qua những bước, hồ sơ nào'), 'tg': ('Mốc thời gian', 'Ngày cần hàng, vì sao là ngày đó'), 'uh': ('Người ủng hộ bên trong', 'Ai nói giúp mình khi mình vắng mặt'), 'dt': ('Đối thủ', 'Khách còn xem ai, mình hơn ở đâu')}
MUC = ['Chưa rõ', 'Mới nghe nói', 'Có bằng chứng']
# Mã nước: (tên, múi giờ, tiền, ngôn ngữ làm việc, ngày nghỉ tuần 0 là Chủ nhật). Giờ do trình duyệt tính nên không cần dữ liệu múi giờ ở máy chủ
NUOC = {'VN': ('Việt Nam', 'Asia/Ho_Chi_Minh', 'VND', 'Tiếng Việt', [0, 6]), 'JP': ('Nhật Bản', 'Asia/Tokyo', 'JPY', 'Tiếng Nhật, tiếng Anh', [0, 6]), 'KR': ('Hàn Quốc', 'Asia/Seoul', 'KRW', 'Tiếng Hàn, tiếng Anh', [0, 6]),
        'CN': ('Trung Quốc', 'Asia/Shanghai', 'CNY', 'Tiếng Trung', [0, 6]), 'TH': ('Thái Lan', 'Asia/Bangkok', 'THB', 'Tiếng Thái, tiếng Anh', [0, 6]), 'SG': ('Singapore', 'Asia/Singapore', 'SGD', 'Tiếng Anh', [0, 6]),
        'MY': ('Malaysia', 'Asia/Kuala_Lumpur', 'USD', 'Tiếng Anh, tiếng Mã Lai', [0, 6]), 'ID': ('Indonesia', 'Asia/Jakarta', 'USD', 'Tiếng Indonesia, tiếng Anh', [0, 6]), 'PH': ('Philippines', 'Asia/Manila', 'USD', 'Tiếng Anh', [0, 6]),
        'IN': ('Ấn Độ', 'Asia/Kolkata', 'INR', 'Tiếng Anh', [0]), 'AE': ('Các tiểu vương quốc Ả Rập', 'Asia/Dubai', 'AED', 'Tiếng Anh, tiếng Ả Rập', [0, 6]), 'SA': ('Ả Rập Xê Út', 'Asia/Riyadh', 'SAR', 'Tiếng Anh, tiếng Ả Rập', [5, 6]),
        'QA': ('Qatar', 'Asia/Qatar', 'USD', 'Tiếng Anh, tiếng Ả Rập', [5, 6]), 'AU': ('Úc', 'Australia/Sydney', 'AUD', 'Tiếng Anh', [0, 6]), 'DE': ('Đức', 'Europe/Berlin', 'EUR', 'Tiếng Đức, tiếng Anh', [0, 6]),
        'GB': ('Anh', 'Europe/London', 'GBP', 'Tiếng Anh', [0, 6]), 'US': ('Mỹ', 'America/New_York', 'USD', 'Tiếng Anh', [0, 6]), 'CA': ('Canada', 'America/Toronto', 'CAD', 'Tiếng Anh, tiếng Pháp', [0, 6]), 'KH': ('Campuchia', 'Asia/Phnom_Penh', 'USD', 'Tiếng Khmer, tiếng Anh', [0, 6]), 'LA': ('Lào', 'Asia/Vientiane', 'USD', 'Tiếng Lào, tiếng Anh', [0, 6]), 'BR': ('Brazil', 'America/Sao_Paulo', 'USD', 'Tiếng Bồ Đào Nha', [0, 6])}
NGAY_NHAN, DUNG_LAU, IM_LANG = 2, 30, 14  # ngày làm việc kinh doanh phải trả lời phiếu bàn giao; số ngày đứng một bước, không chạm khách thì nhắc


def thay_het(x):
    return x.co('kd_ql') or A.thay_het(x)


def la_ql(x):
    return x.co('kd_ql') and x.co('ghi')


def can_ghi(x):
    if not x.co('ghi'):
        raise Loi('Bạn chỉ được xem', 403)


def vo_chu(db, cot):
    """(điều kiện, tham số): cột người giữ này chưa có ai thật sự làm được: để trống, đã nghỉ, hoặc vai trò không mở được màn Kinh doanh nên không thấy việc. Cấp quản lý phải chia lại. cot là hằng số nội bộ."""
    mo = [v for v, in db.execute('SELECT DISTINCT role FROM users WHERE active=1') if 'kinh-doanh' in quyen.cua(db, v)]
    return f'({cot} IS NULL OR {cot} NOT IN(SELECT id FROM users WHERE active=1 AND role IN(SELECT value FROM json_each(?))))', [json.dumps(mo)]


def pv_khach(x):
    """(điều kiện trên k = dv_abm, tham số)."""
    if thay_het(x):
        return 'k.bo=0', []
    u = x.user['id']
    return 'k.bo=0 AND (k.lam_id=? OR EXISTS(SELECT 1 FROM vl_ch q WHERE q.abm_id=k.id AND q.bo=0 AND q.lam_id=?) OR EXISTS(SELECT 1 FROM vl_giao q WHERE q.abm_id=k.id AND q.den_id=? AND q.tt=0))', [u, u, u]


def pv_ch(x):
    """(điều kiện trên h = vl_ch nối k = dv_abm, tham số). Người làm marketing của khách theo dõi được cơ hội mình đã bàn giao."""
    if thay_het(x):
        return 'h.bo=0 AND k.bo=0', []
    return 'h.bo=0 AND k.bo=0 AND (h.lam_id=? OR k.lam_id=?)', [x.user['id']] * 2


def lay_khach(x, id_):
    dk, a = pv_khach(x)
    k = one(x.db.execute(f'SELECT k.* FROM dv_abm k WHERE k.id=? AND {dk}', (doc_int(id_, 'Mã khách'), *a)))
    if not k:
        raise Loi('Không có khách này, hoặc bạn không được xem', 404)
    return k


def lay_ch(x, id_):
    dk, a = pv_ch(x)
    h = one(x.db.execute(f'SELECT h.*,k.ten khach,k.nuoc,k.hang,k.gd,k.lam_id mkt_id FROM vl_ch h JOIN dv_abm k ON k.id=h.abm_id WHERE h.id=? AND {dk}', (doc_int(id_, 'Mã cơ hội'), *a)))
    if not h:
        raise Loi('Không có cơ hội này, hoặc bạn không được xem', 404)
    return h


def sua_ch(x, h):
    return x.co('ghi') and (x.co('kd_ql') or h['lam_id'] == x.user['id'])


def lay_sua(x, id_):
    h = lay_ch(x, id_)
    if not sua_ch(x, h):
        raise Loi('Chỉ người phụ trách cơ hội này hoặc quản lý kinh doanh sửa được', 403)
    return h


def sua_khach(x, k):
    """Ghi thêm hồ sơ công ty, thiết bị, lần tiếp cận: người giữ khách bên marketing, người đang bán cho khách, hoặc cấp quản lý."""
    return x.co('ghi') and (x.co('kd_ql') or A.la_ql(x) or k['lam_id'] == x.user['id'] or bool(x.db.execute('SELECT 1 FROM vl_ch WHERE abm_id=? AND bo=0 AND lam_id=?', (k['id'], x.user['id'])).fetchone()))


def lay_khach_sua(x, id_):
    k = lay_khach(x, id_)
    if not sua_khach(x, k):
        raise Loi('Chỉ người đang phụ trách khách này sửa được', 403)
    return k


def nho_abm(x, body):
    """Gọi luật của Khách mục tiêu thay cho người đã được kiểm quyền ở đây. Lịch sử vẫn ghi đúng tên người làm. Chỉ dùng sau lay_khach_sua hoặc lay_sua."""
    return SimpleNamespace(db=x.db, user=x.user, body=body, q={}, co=lambda *k: True)


def len_gd(x, abm_id, gd, ly_do):
    """Đẩy khách bên marketing lên giai đoạn gd khi kinh doanh đi tới đó. Chỉ tiến, không lùi. Khách marketing đã chốt Thua, Tạm dừng thì chỉ Thắng mới đổi được. Trả True nếu có đổi."""
    nay = one(x.db.execute('SELECT gd FROM dv_abm WHERE id=?', (abm_id,)))['gd']
    if nay == A.THANG or gd != A.THANG and nay >= gd:
        return False
    A.doi_gd(nho_abm(x, {}), dict(id=abm_id, gd=gd, ngay=hom_nay(), ly_do=ly_do))
    return True


def ghi_nk(x, loai, id_, viec, nd=''):
    M.nk(x.db, loai, id_, x.user['id'], viec, nd)


def han_lam_viec(ngay, n):
    """Cộng n ngày làm việc, bỏ thứ Bảy, Chủ nhật."""
    while n:
        ngay = cong_ngay(ngay, 1)
        n -= dt.date.fromisoformat(ngay).weekday() < 5
    return ngay


def cach(a, b):
    return (dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days


def cong_thang(ngay, n):
    d = dt.date.fromisoformat(ngay)
    nam, th = divmod(d.month - 1 + n, 12)
    dau = dt.date(d.year + nam, th + 1, 1)
    cuoi = (dt.date(dau.year + (dau.month == 12), dau.month % 12 + 1, 1) - dt.timedelta(1)).day
    return dau.replace(day=min(d.day, cuoi)).isoformat()


def doc_so(v, ten, cao):
    return M.so_thuc(v, ten, cao)


def doc_tien_te(v):
    return M.doc_chon(v or 'VND', TIEN_TE, 'Loại tiền')


def doc_chon(v, ds, ten):
    return M.doc_chon(v, ds, ten) if v else ''


def doc_dong(v, n):
    return re.sub(r'\s+', ' ', chuoi(v, n))


def quy_doi(h):
    """Giá trị ra đồng, None khi chưa nhập giá hoặc chưa có tỷ giá."""
    if h['gia_tri'] is None:
        return None
    return h['gia_tri'] if h['tien_te'] == 'VND' else round(h['gia_tri'] * h['ty_gia']) if h['ty_gia'] else None
