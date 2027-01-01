"""Đường cho phiên Claude Code lấy việc của Trợ lý chuyên môn trong một dự án: /<mã>/api/dv/tc/tu-xa, không cần đăng nhập, dự án tự kiểm khóa hpa_.
Trung tâm chỉ mở đúng một đường này: khóa sai dạng, dự án lạ hay đang tắt đều nhận cùng một câu 401; dò nhiều thì 429; gói lớn chỉ đọc khi dự án đã nhận khóa.
Đúng khóa thì qua được cửa vào từ máy cloud ở nước ngoài (cua_vao.LOI_DU_AN), chủ dự án duyệt 01/01/2027. Máy cloud gửi khóa ở dòng X-Tro-Ly-Key vì Authorization đã mang khóa đọc yêu cầu.
Tạo, bỏ khóa phải gõ lại mật khẩu: mật khẩu nằm ở Trung tâm nên kiểm ở đây, không chuyển sang dự án, chỉ ký vào danh tính là đã kiểm."""
import hashlib
import http.client
import json
import re
import sqlite3
import threading
import time

from . import chan_don, cua_vao, du_an, goi_thue, nen
from .nen import Loi
from .tai_khoan import kiem_mk

DUONG, PHIEN, DONG = '/api/dv/tc/tu-xa', '/api/dv/tc/cong/phien', 'X-Tro-Ly-Key'
# Các đường đặt, bỏ khóa trong dự án: có gửi kèm mật khẩu thì Trung tâm kiểm và ký vào danh tính. Thêm đường mới mà quên ghi ở đây thì dự án chặn, không lọt
DOI_KHOA = {PHIEN, '/api/dv/tc/cong', '/api/nguon/pancake/khoa', '/api/nguon/pancake/xoa_khoa', '/api/chat/cai/page', '/api/chat/cai/tai_khoan', '/api/chat/cai/page_doi', '/api/chat/cai/ai',
            '/api/ads/pos_fb/khoa', '/api/ads/pos_fb/xoa_khoa', '/api/dv/web/noi', '/api/dv/web/bo', '/api/dv/web/bo-cu'}
THAN = 600_000  # byte
_DANG = re.compile(r'Bearer hpa_[\w-]{43}', re.A)
_chan = chan_don._m.ChongDon(Loi)
SAI = 'Khóa chưa đúng hoặc đã hết hạn'
MOC_SAI = [(60, 10, 'Sai khóa nhiều lần, chờ một phút rồi thử lại')]


def _sai(ip):
    _chan.qua(ip, 'tc_sai', MOC_SAI)
    raise Loi(SAI, 401)


_tung_dung, _cho_thu, QUEN = {}, threading.BoundedSemaphore(4), 3600  # {dấu băm khóa vừa đúng: lúc}; tối đa 4 khóa lạ được hỏi dự án cùng lúc


def _gui(m, h, method, duong, khoa, than, cho=60):
    td = [('Host', '127.0.0.1'), ('Authorization', khoa), ('Accept', 'application/json'), ('X-HP-Danh-Tinh', du_an.the(m, 0, method, duong, h.ip()))]
    if method == 'POST':
        td += [('X-CRM', '1'), ('Content-Type', 'application/json')]
    return du_an.gui(m, method, duong, td, than, cho=cho)


def _lay_khoa(h):
    """'Bearer <khóa>' lấy từ dòng riêng, không có thì từ Authorization. Dòng gửi lặp thì coi như không có khóa, không đoán lấy dòng nào."""
    rieng, chung = h.headers.get_all(DONG) or [], h.headers.get_all('Authorization') or []
    if len(rieng) > 1 or len(chung) > 1:
        return ''
    return 'Bearer ' + rieng[0].removeprefix('Bearer ') if rieng else chung[0] if chung else ''


def _du_an(ma, khoa):
    return du_an.dang_chay(ma) if _DANG.fullmatch(khoa) and du_an.loai(ma) == 'dich_vu' else None


def qua_cua(h, ma):
    """Cửa vào hỏi trước khi xét nước, máy quét. Lần nào cũng hỏi dự án, nên bỏ khóa là cửa đóng ngay.
    Khóa chưa từng đúng thì đếm trước khi hỏi: quá 10 lần mỗi phút là khỏi hỏi. Khóa vừa đúng thì không bị vạ lây khi máy khác chung địa chỉ dò khóa."""
    khoa = _lay_khoa(h)
    if goi_thue.LA_KHACH or not (m := _du_an(ma, khoa)):
        return False
    dau, nay = hashlib.sha256(f'{ma} {khoa}'.encode()).digest(), time.monotonic()
    la = nay - _tung_dung.get(dau, -QUEN) >= QUEN
    if la and not _cho_thu.acquire(blocking=False):
        return False
    try:
        if la:
            _chan.qua('cua ' + h.ip(), 'tc_sai', MOC_SAI)
        nen.nha()
        if _thu(m, h, khoa, 5):
            if len(_tung_dung) > 200:
                _tung_dung.clear()
            _tung_dung[dau] = nay
            return True
        _tung_dung.pop(dau, None)
    except (Loi, OSError, http.client.HTTPException):
        pass
    finally:
        if la:
            _cho_thu.release()
    return False


cua_vao.LOI_DU_AN[DUONG] = qua_cua


def _thu(m, h, khoa, cho=60):
    """Hỏi dự án khóa này có đúng không, trước khi đọc gói lớn của người lạ."""
    c, r = _gui(m, h, 'GET', DUONG + '?thu=1', khoa, None, cho)
    r.read()
    du_an.tra(m, c, r)
    return r.status == 200


def phuc_vu(h, method, ma, n, q=''):
    """h: trình xử lý của may_chu. Không đọc cookie, không biết người gọi là ai ngoài địa chỉ máy."""
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)
    khoa, than = _lay_khoa(h), None
    if method == 'POST' and n <= 10_000:  # gói nhỏ đọc hết trước khi từ chối
        than = h.doc_het(n)
    m = _du_an(ma, khoa)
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
        mot = re.fullmatch(r'luot=(\d{1,9})', q or '', re.A) if method == 'GET' else None
        if method == 'GET' and 'luot' in (q or '') and not mot:  # sai dạng mà bỏ lọc thì phiên làm nhầm việc của lượt khác
            raise Loi('Mã lượt phải là số', 400)
        c, r = _gui(m, h, method, DUONG + (f'?luot={mot[1]}' if mot else ''), khoa, than)
    except TimeoutError:
        raise Loi('Dự án trả lời quá lâu, thử lại sau', 504) from None
    except (OSError, http.client.HTTPException):
        raise Loi('Dự án chưa trả lời, thử lại sau ít giây', 503) from None
    if r.status == 401:
        r.read()
        du_an.tra(m, c, r)
        _sai(h.ip())
    h.tra_tiep(m, c, r)
    if cua_vao.la_ngoai(h.ip()) and cua_vao._lan_dau(f'tc:{ma}:{cua_vao.mang(h.ip())}:{nen.hom_nay()}'):  # mỗi nơi mỗi ngày một dòng, để thấy khi khóa bị dùng từ nơi lạ
        try:
            nen.nhat_ky(None, 'Khóa phiên trợ lý', f'Được dùng từ ngoài Việt Nam, địa chỉ {h.ip()}', ma)
        except sqlite3.Error:  # đã trả lời rồi, không báo lỗi đè lên
            pass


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
