"""Đường cho phiên Claude Code lấy việc của Trợ lý chuyên môn trong một dự án: /<mã>/api/dv/tc/tu-xa, không cần đăng nhập, dự án tự kiểm khóa hpa_.
Trung tâm chỉ mở đúng một đường này: khóa sai dạng, dự án lạ hay đang tắt đều nhận cùng một câu 401; dò nhiều thì 429; gói lớn chỉ đọc khi dự án đã nhận khóa.
Tạo, bỏ khóa phải gõ lại mật khẩu: mật khẩu nằm ở Trung tâm nên kiểm ở đây, không chuyển sang dự án, chỉ ký vào danh tính là đã kiểm."""
import http.client
import json
import re

from . import chan_don, du_an, goi_thue, nen
from .nen import Loi
from .tai_khoan import kiem_mk

DUONG, PHIEN = '/api/dv/tc/tu-xa', '/api/dv/tc/cong/phien'
# Các đường đặt, bỏ khóa trong dự án: có gửi kèm mật khẩu thì Trung tâm kiểm và ký vào danh tính. Thêm đường mới mà quên ghi ở đây thì dự án chặn, không lọt
DOI_KHOA = {PHIEN, '/api/dv/tc/cong', '/api/nguon/pancake/khoa', '/api/nguon/pancake/xoa_khoa', '/api/chat/cai/page', '/api/chat/cai/tai_khoan', '/api/chat/cai/page_doi', '/api/chat/cai/ai',
            '/api/ads/pos_fb/khoa', '/api/ads/pos_fb/xoa_khoa'}
THAN = 600_000  # byte
_DANG = re.compile(r'Bearer hpa_[\w-]{43}', re.A)
_chan = chan_don._m.ChongDon(Loi)
SAI = 'Khóa chưa đúng hoặc đã hết hạn'


def _sai(ip):
    _chan.qua(ip, 'tc_sai', [(60, 10, 'Sai khóa nhiều lần, chờ một phút rồi thử lại')])
    raise Loi(SAI, 401)


def _gui(m, h, method, duong, khoa, than):
    td = [('Host', '127.0.0.1'), ('Authorization', khoa), ('Accept', 'application/json'), ('X-HP-Danh-Tinh', du_an.the(m, 0, method, duong, h.ip()))]
    if method == 'POST':
        td += [('X-CRM', '1'), ('Content-Type', 'application/json')]
    return du_an.gui(m, method, duong, td, than, cho=60)


def _thu(m, h, khoa):
    """Hỏi dự án khóa này có đúng không, trước khi đọc gói lớn của người lạ."""
    c, r = _gui(m, h, 'GET', DUONG + '?thu=1', khoa, None)
    r.read()
    du_an.tra(m, c, r)
    return r.status == 200


def phuc_vu(h, method, ma, n):
    """h: trình xử lý của may_chu. Không đọc cookie, không biết người gọi là ai ngoài địa chỉ máy."""
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)
    khoa, than = h.headers.get('Authorization') or '', None
    if method == 'POST' and n <= 10_000:  # gói nhỏ đọc hết trước khi từ chối
        than = h.doc_het(n)
    m = du_an.dang_chay(ma) if _DANG.fullmatch(khoa) and du_an.loai(ma) == 'dich_vu' else None
    if not m:
        _sai(h.ip())
    try:
        if method == 'POST':
            if h.headers.get('X-CRM') != '1':
                raise Loi('Yêu cầu không hợp lệ', 403)
            if n > THAN:
                raise Loi('Kết quả gửi về quá dài', 413)
            if than is None:
                if not _thu(m, h, khoa):
                    _sai(h.ip())
                than = h.doc_lon(n)
        nen.nha()
        c, r = _gui(m, h, method, DUONG, khoa, than)
    except TimeoutError:
        raise Loi('Dự án trả lời quá lâu, thử lại sau', 504) from None
    except (OSError, http.client.HTTPException):
        raise Loi('Dự án chưa trả lời, thử lại sau ít giây', 503) from None
    if r.status == 401:
        r.read()
        du_an.tra(m, c, r)
        _sai(h.ip())
    h.tra_tiep(m, c, r)


def doi_mk(h, u, than):
    """Lệnh tạo, bỏ khóa: kiểm mật khẩu của người đang đăng nhập rồi bỏ nó khỏi gói. -> (gói mới, đã đúng mật khẩu)."""
    try:
        b = json.loads(than or b'{}')
        if not isinstance(b, dict):
            raise ValueError
    except (ValueError, RecursionError):
        raise Loi('Dữ liệu gửi lên chưa đúng') from None
    if 'mat_khau' not in b:  # sửa phần không phải khóa thì không hỏi, cũng không tính là một lần gõ sai
        return than, False
    luu = nen.db().execute('SELECT mk FROM tai_khoan WHERE id=?', (u['id'],)).fetchone()[0]
    dung = kiem_mk(h.ip(), u['ten_dang_nhap'], b.pop('mat_khau', None), luu, u['id'], da_vao=True)
    return json.dumps(b).encode(), bool(dung)
