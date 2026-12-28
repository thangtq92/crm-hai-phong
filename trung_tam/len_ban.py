"""Duyệt đưa bản mới lên ngay trong CRM (đầu thẻ Lịch sử Golive). Chỉ người trong so_yeu_cau.NGUOI_XEM.
Trung tâm KHÔNG tự đổi mã của mình: chỉ ghi tệp yêu cầu. Chương trình quản trị trên máy chủ (ban-cat/tu-len) tự kiểm lại mọi điều kiện rồi mới làm, và ghi tình trạng cho màn này đọc."""
import datetime as dt
import json
import os
import secrets
import sqlite3

from . import goi_thue, golive, nen, thong_bao
from .ghi_dia import _ghi_tep, _ra_json
from .nen import Loi, nhat_ky, route
from .so_yeu_cau import NGUOI_XEM, duoc_xem
from .tai_khoan import kiem_mk

# Tự đưa lên có hai mức. Mức thường: bản đụng quyền, lương, giá có 'hoi' và chờ bấm duyệt. Mức tất cả (tu_het): chỉ bản có ghi chú nói rõ phải hỏi mới chờ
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
    return {'duoc': True, 'co': True, 'dang': t.get('dang') or '', 'truoc': t.get('truoc') or '', 'dang_kiem': t.get('dang_kiem') or 0, 'vuong': t.get('vuong') or '', 'tu': t.get('tu') is True, 'tu_het': t.get('tu_het') if isinstance(t.get('tu_het'), bool) else None, 'loi': t.get('loi') or '', 'xem_luc': t.get('xem_luc') or '',
            'moi': m and {k: m.get(k) for k in ('ma', 'so', 'tom', 'ghi', 'sua', 'bo', 'phep', 'kiem_luc', 'hoi')},
            'lam': {'dang': bat, 'viec': t.get('viec') or '', 'chay': t.get('chay') or '', 'ket': t.get('ket') or '', 'canh': t.get('canh') or [], 'luc': t.get('luc') or ''}}


def gui(viec, **k):
    os.makedirs(YC, exist_ok=True)
    yc = secrets.token_hex(8)
    _ghi_tep(os.path.join(YC, f'{dt.datetime.now():%Y%m%d%H%M%S}-{yc}.json'), _ra_json({'yc': yc, 'viec': viec, **k}))


def _quan_ly():
    """Tài khoản cấp quản lý: vai hệ thống Chủ, Lãnh đạo, và Quản lý, Giám đốc trong từng dự án đang mở."""
    kq = set(thong_bao.vai('chu', 'lanh_dao'))
    for d in nen.db().execute('SELECT id,ma FROM du_an WHERE bat=1').fetchall():
        f = os.path.join(nen.DU_LIEU, d['ma'], 'crm.db')
        if not os.path.isfile(f):
            continue
        c = sqlite3.connect(f'file:{f}?mode=ro', uri=True, timeout=5)
        try:
            ql = {r[0] for r in c.execute("SELECT id FROM users WHERE active=1 AND role IN('quanly','giam_doc')")}
        finally:
            c.close()
        kq |= {r['tai_khoan_id'] for r in nen.db().execute('SELECT tai_khoan_id,nguoi_id FROM thanh_vien WHERE du_an_id=? AND mo=1', (d['id'],)) if r['nguoi_id'] in ql}
    return kq


def phai_duyet(t):
    """Bản mới đang đợi người bấm duyệt, không tự lên."""
    m = t.get('moi') or {}
    return bool(m.get('ma') and (m.get('hoi') or not t.get('tu') or m['ma'] == t.get('hong_ma')))


def soi():
    """Vòng thông báo gọi mỗi lượt. Lên xong thì nhắn quản lý; bản phải duyệt hay lên hỏng thì nhắn người duyệt. Khóa tin giữ cho mỗi bản chỉ báo một lần."""
    t = tinh_trang()
    if not t or goi_thue.LA_KHACH:
        return
    m, toi, bd = t.get('moi') or {}, [r[0] for r in nen.db().execute(f"SELECT id FROM tai_khoan WHERE ten_dang_nhap IN({','.join('?' * len(NGUOI_XEM))})", NGUOI_XEM)], t.get('bat_dau') or ''
    moi_day = t.get('viec') == 'len' and bd > (dt.datetime.now() - dt.timedelta(days=1)).isoformat()  # tin cũ bị dọn sau một thời gian, không gửi lại bản lên từ lâu
    if moi_day and t.get('chay') == 'hong':
        thong_bao.bao('he_thong', toi, 'Bản mới chưa lên được', t.get('ket') or '', 'suc-khoe?the=golive', 'Xem', 'Hệ thống', khoa=f'len-hong:{bd}')
    elif moi_day and t.get('chay') == 'xong' and (p := golive.tep_nguon()):
        with open(p, encoding='utf-8') as f:
            b = next(iter(golive.doc_chu(f.read())), None)
        if b:
            thong_bao.bao('cong_ty', _quan_ly(), f"CRM đã lên bản {b['so']}", '\n'.join([b['tom'], *('- ' + d for d in b['moi'][:8])]), '', '', 'Bản mới CRM', khoa=f"golive-{b['so']}")
    if phai_duyet(t):
        thong_bao.bao('cong_ty', toi, f"Bản {m.get('so')} chờ bạn duyệt", (m.get('tom') or '') + (f". Phải hỏi vì: {m['hoi']}" if m.get('hoi') else ''), 'suc-khoe?the=golive', 'Xem và duyệt', 'Hệ thống', khoa=f"cho-duyet:{m['ma'][:12]}")


def dung_mk(x):
    """Người đang đăng nhập nhập lại đúng mật khẩu của mình. Có giới hạn số lần thử như lúc đăng nhập."""
    luu = x.db.execute('SELECT mk FROM tai_khoan WHERE id=?', (x.user['id'],)).fetchone()[0]
    return kiem_mk(x.ip, x.user['ten_dang_nhap'], x.body.get('mat_khau'), luu, x.user['id'], da_vao=True)


@route('GET', '/tt/api/len-ban', vai=('chu',))
def xem(x):
    """-> {duoc, co, dang, truoc, moi?, dang_kiem, vuong, loi, tu, lam}"""
    if goi_thue.LA_KHACH or not duoc_xem(x.user):
        return {'duoc': False}
    t = tinh_trang()
    return ra(t) if t else {'duoc': True, 'co': False}


@route('POST', '/tt/api/len-ban', vai=('chu',))
def duyet(x):
    """{viec: len|quay, ma, cu, mat_khau} -> {ok}. ma, cu là hai mã người duyệt đang nhìn thấy: khác với lúc này thì từ chối.
    {viec: tu, bat: true|false, het?: true|false, mat_khau} -> {ok}: bật, tắt tự đưa lên; het là tự lên cả bản đụng quyền, lương, gói bán, tiền quảng cáo."""
    if goi_thue.LA_KHACH or not duoc_xem(x.user):
        raise Loi('Chỉ người duyệt bản mới dùng được phần này', 403)
    viec, ma, cu, t = x.body.get('viec'), x.body.get('ma'), x.body.get('cu'), tinh_trang()
    if viec not in ('len', 'quay', 'tu') or viec == 'tu' and not isinstance(x.body.get('bat'), bool) or not t:
        raise Loi('Máy chủ chưa cài phần tự lấy bản mới' if not t else 'Yêu cầu chưa đúng', 409 if not t else 400)
    if dang_cho() or dang_lam(t):
        raise Loi('Máy chủ đang đổi bản, chờ xong rồi làm tiếp', 409)
    if viec == 'tu':
        bat, het = x.body['bat'], x.body['bat'] and x.body.get('het') is True
        if het and not isinstance(t.get('tu_het'), bool):
            raise Loi('Máy chủ chưa cài mức tự lên tất cả', 409)
        if not dung_mk(x):
            raise Loi('Mật khẩu chưa đúng')
        gui('tu', bat=bat, het=het)
        nhat_ky(x.user['id'], 'Bật tự đưa bản mới lên' if bat else 'Tắt tự đưa bản mới lên', 'Tất cả các bản' if het else '')
        return {'ok': True}
    dich = (t.get('moi') or {}).get('ma') if viec == 'len' else t.get('truoc')
    if not dich or ma != dich or cu != t.get('dang'):
        raise Loi('Bản này vừa thay đổi, mở lại màn rồi xem lại trước khi duyệt', 409)
    if not dung_mk(x):
        raise Loi('Mật khẩu chưa đúng')
    gui(viec, ma=dich, cu=cu)
    nhat_ky(x.user['id'], 'Duyệt đưa bản mới lên' if viec == 'len' else 'Quay lại bản trước', f"{(t.get('moi') or {}).get('so') or ''} {dich[:8]}".strip() if viec == 'len' else dich[:8])
    return {'ok': True}
