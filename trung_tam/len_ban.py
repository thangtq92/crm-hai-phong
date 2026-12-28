"""Duyệt đưa bản mới lên ngay trong CRM (đầu thẻ Lịch sử Golive). Chỉ người trong so_yeu_cau.NGUOI_XEM.
Trung tâm KHÔNG tự đổi mã của mình: chỉ ghi tệp yêu cầu. Chương trình quản trị trên máy chủ (ban-cat/tu-len) tự kiểm lại mọi điều kiện rồi mới làm, và ghi tình trạng cho màn này đọc."""
import datetime as dt
import json
import os
import secrets

from . import goi_thue, nen
from .ghi_dia import _ghi_tep, _ra_json
from .nen import Loi, nhat_ky, route
from .so_yeu_cau import duoc_xem
from .tai_khoan import kiem_mk

YC = os.environ.get('HP_LEN_YC') or os.path.join(os.path.dirname(nen.DU_LIEU), 'len-ban')
TT = os.environ.get('HP_LEN_TT') or '/var/lib/crm-tu-len/ra/tinh-trang.json'  # quyền root ghi, Trung tâm chỉ đọc
CHO = 180  # giây: yêu cầu nằm quá lâu mà máy chủ chưa nhận thì cho bấm lại


def tinh_trang():
    """Tình trạng máy chủ ghi. {} là máy chủ chưa cài phần tự lấy bản."""
    try:
        with open(TT, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def dang_cho():
    """Có yêu cầu vừa ghi mà máy chủ chưa nhận."""
    try:
        moc = dt.datetime.now().timestamp() - CHO
        return any(e.name.endswith('.json') and e.stat().st_mtime > moc for e in os.scandir(YC))
    except OSError:
        return False


def dang_lam(t):
    if t.get('chay') != 'dang':
        return False
    try:
        return dt.datetime.now() - dt.datetime.fromisoformat(t['bat_dau']) < dt.timedelta(hours=1)  # quá một giờ là đứt ngang, không khóa nút mãi
    except (KeyError, ValueError):
        return False


def ra(t):
    m, bat = t.get('moi') or None, dang_cho() or dang_lam(t)
    return {'duoc': True, 'co': True, 'dang': t.get('dang') or '', 'truoc': t.get('truoc') or '', 'dang_kiem': t.get('dang_kiem') or 0, 'vuong': t.get('vuong') or '', 'loi': t.get('loi') or '', 'xem_luc': t.get('xem_luc') or '',
            'moi': m and {k: m.get(k) for k in ('ma', 'so', 'tom', 'ghi', 'sua', 'bo', 'phep', 'kiem_luc')},
            'lam': {'dang': bat, 'viec': t.get('viec') or '', 'chay': t.get('chay') or '', 'ket': t.get('ket') or '', 'canh': t.get('canh') or [], 'luc': t.get('luc') or ''}}


def gui(viec, ma, cu):
    os.makedirs(YC, exist_ok=True)
    yc = secrets.token_hex(8)
    _ghi_tep(os.path.join(YC, f'{dt.datetime.now():%Y%m%d%H%M%S}-{yc}.json'), _ra_json({'yc': yc, 'viec': viec, 'ma': ma, 'cu': cu}))


def dung_mk(x):
    """Người đang đăng nhập nhập lại đúng mật khẩu của mình. Có giới hạn số lần thử như lúc đăng nhập."""
    luu = x.db.execute('SELECT mk FROM tai_khoan WHERE id=?', (x.user['id'],)).fetchone()[0]
    return kiem_mk(x.ip, x.user['ten_dang_nhap'], x.body.get('mat_khau'), luu, x.user['id'], da_vao=True)


@route('GET', '/tt/api/len-ban', vai=('chu',))
def xem(x):
    """-> {duoc, co, dang, truoc, moi?, dang_kiem, vuong, loi, lam}"""
    if goi_thue.LA_KHACH or not duoc_xem(x.user):
        return {'duoc': False}
    t = tinh_trang()
    return ra(t) if t else {'duoc': True, 'co': False}


@route('POST', '/tt/api/len-ban', vai=('chu',))
def duyet(x):
    """{viec: len|quay, ma, cu, mat_khau} -> {ok}. ma, cu là hai mã người duyệt đang nhìn thấy: khác với lúc này thì từ chối."""
    if goi_thue.LA_KHACH or not duoc_xem(x.user):
        raise Loi('Chỉ người duyệt bản mới dùng được phần này', 403)
    viec, ma, cu, t = x.body.get('viec'), x.body.get('ma'), x.body.get('cu'), tinh_trang()
    if viec not in ('len', 'quay') or not t:
        raise Loi('Máy chủ chưa cài phần tự lấy bản mới' if not t else 'Yêu cầu chưa đúng', 409 if not t else 400)
    if dang_cho() or dang_lam(t):
        raise Loi('Máy chủ đang đổi bản, chờ xong rồi làm tiếp', 409)
    dich = (t.get('moi') or {}).get('ma') if viec == 'len' else t.get('truoc')
    if not dich or ma != dich or cu != t.get('dang'):
        raise Loi('Bản này vừa thay đổi, mở lại màn rồi xem lại trước khi duyệt', 409)
    if not dung_mk(x):
        raise Loi('Mật khẩu chưa đúng')
    gui(viec, dich, cu)
    nhat_ky(x.user['id'], 'Duyệt đưa bản mới lên' if viec == 'len' else 'Quay lại bản trước', f"{(t.get('moi') or {}).get('so') or ''} {dich[:8]}".strip() if viec == 'len' else dich[:8])
    return {'ok': True}
