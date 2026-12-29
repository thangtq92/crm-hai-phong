"""Hộp thư của công ty để phần mềm tự gửi email (nay dùng cho Nhân sự nhắc nhân viên). Chủ hệ thống tự khai ở Ca làm việc > Hộp thư gửi email.
Mật khẩu ứng dụng nằm riêng ở du-lieu/trung-tam/bi-mat-thu.json (chỉ tài khoản chạy phần mềm đọc được), không bao giờ trả ra màn hình hay ghi nhật ký."""
import html
import ipaddress
import logging
import os
import re
import smtplib
import socket
import ssl
import threading
import time
from contextlib import contextmanager
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from . import kho_sao, nen
from .len_ban import can_mk
from .nen import Loi, bay_gio, chuoi, route

CHO = 15        # giây chờ máy chủ thư
MOI_GIO = 12    # lượt lưu, gửi thử mỗi giờ
KIEM = os.environ.get('HP_NS_KIEM') == '1'  # bài kiểm: cho nối máy thư giả trên máy này, không mã hóa
_dem, _khoa = [], threading.Lock()
SAI_MK = 'Hộp thư không nhận mật khẩu này. Gmail phải dùng mật khẩu ứng dụng 16 ký tự, không dùng mật khẩu đăng nhập'


def _tep():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'bi-mat-thu.json')


def _doc():
    return kho_sao.doc(_tep())


def san_sang():
    return bool(_doc().get('mk'))


def tom_tat():
    """Phần được cho xem: không có mật khẩu."""
    d = _doc()
    return {'co': bool(d.get('mk')), **{k: d.get(k) or '' for k in ('may', 'dia_chi', 'ten', 'luc', 'loi')}, 'cong': d.get('cong') or 465}


def _ghi_tt(loi=''):
    """Nhớ lần gửi gần nhất để màn cài đặt nói được hộp thư còn chạy không."""
    with _khoa:
        if d := _doc():
            kho_sao.ghi(_tep(), d | ({'loi': loi} if loi else {'luc': bay_gio(), 'loi': ''}))


# ---------- Nối và gửi ----------
@contextmanager
def noi(d=None):
    """with noi() as gui: gui(tới, tên người nhận, tiêu đề, nội dung). Mở một lần cho cả đợt thư. Hỏng thì ném Loi với câu dễ hiểu."""
    d = d or _doc()
    if not d.get('mk'):
        raise Loi('Chưa khai hộp thư gửi')
    try:
        if not KIEM and not all(ipaddress.ip_address(i[4][0]).is_global for i in socket.getaddrinfo(d['may'], d['cong'], type=socket.SOCK_STREAM)):
            raise Loi('Máy chủ thư này không dùng được')
        ctx = ssl.create_default_context()
        s = smtplib.SMTP_SSL(d['may'], d['cong'], timeout=CHO, context=ctx) if d['cong'] == 465 else smtplib.SMTP(d['may'], d['cong'], timeout=CHO)
        try:
            if d['cong'] == 587:
                s.starttls(context=ctx)
            s.login(d['dia_chi'], d['mk'])
            yield lambda toi, ten, tieu, nd: s.send_message(_thu(d, toi, ten, tieu, nd))
        finally:
            try:
                s.quit()
            except (smtplib.SMTPException, OSError):
                s.close()
    except smtplib.SMTPAuthenticationError:
        raise Loi(SAI_MK) from None
    except smtplib.SMTPRecipientsRefused:
        raise Loi('Địa chỉ nhận không tồn tại hoặc bị từ chối') from None
    except (smtplib.SMTPException, OSError) as e:
        logging.warning('Hộp thư: %s %s cổng %s', type(e).__name__, getattr(e, 'errno', None) or getattr(e, 'smtp_code', ''), d['cong'])  # chỉ loại lỗi, không ghi địa chỉ hay câu máy chủ trả về
        if d['may'] == 'smtp.gmail.com':
            raise Loi('CRM chưa nối được tới Gmail lúc này, chưa phải do mật khẩu. Chờ một phút rồi bấm lại') from None
        raise Loi('Không nối được máy chủ thư. Kiểm tra tên máy chủ, cổng rồi thử lại') from None


def _thu(d, toi, ten, tieu, nd):
    m = EmailMessage()
    m['From'], m['To'], m['Subject'] = formataddr((d['ten'], d['dia_chi'])), formataddr((ten, toi)), tieu
    m['Message-ID'], m['Auto-Submitted'] = make_msgid(domain=d['dia_chi'].split('@')[1]), 'auto-generated'
    m.set_content(nd)
    doan = ''.join(f'<p style="margin:0 0 14px">{html.escape(p).replace(chr(10), "<br>")}</p>' for p in nd.split('\n\n'))
    m.add_alternative(f'<div style="max-width:560px;font:16px/1.6 Segoe UI,Arial,sans-serif;color:#1d2b3f"><div style="height:4px;background:#1b3a6b;margin-bottom:20px"></div>{doan}</div>', subtype='html')
    return m


# ---------- Khai hộp thư ----------
def _dem_luot():
    with _khoa:
        _dem[:] = [t for t in _dem if t > time.time() - 3600]
        if len(_dem) >= MOI_GIO:
            raise Loi('Thử quá nhiều lần. Chờ một giờ rồi làm lại', 429)
        _dem.append(time.time())


def _doc_vao(b):
    may, dia, ten, cong = chuoi(b.get('may'), 100).lower(), chuoi(b.get('dia_chi'), 120).lower(), chuoi(b.get('ten'), 60), b.get('cong')
    mk = re.sub(r'\s', '', b['mk']) if isinstance(b.get('mk'), str) else ''
    if not KIEM and (not re.fullmatch(r'(?=.*[a-z])[a-z0-9-]+(\.[a-z0-9-]+)+', may) or cong not in (465, 587)):
        raise Loi('Tên máy chủ thư hoặc cổng chưa đúng. Gmail dùng smtp.gmail.com, cổng 465')
    if not re.fullmatch(r"[a-z0-9._%+'-]+@[a-z0-9-]+(\.[a-z0-9-]+)+", dia):
        raise Loi('Địa chỉ email gửi chưa đúng')
    if not ten or re.search(r'[\x00-\x1f<>"@]', ten):
        raise Loi('Tên người gửi chưa đúng')
    if len(mk) > 200 or not mk.isascii():
        raise Loi(SAI_MK)
    return dict(may=may, cong=cong, dia_chi=dia, ten=ten, mk=mk)


@route('POST', '/tt/api/thu/luu', vai=('chu',))
def luu(x):
    """{may, cong, dia_chi, ten, mk, mat_khau}. mat_khau: của người đang đăng nhập. mk trống: giữ mật khẩu cũ, chỉ khi không đổi máy chủ và địa chỉ. Đăng nhập thử được mới lưu."""
    moi, cu = _doc_vao(x.body), _doc()
    if not moi['mk']:
        if not cu.get('mk') or any(cu.get(k) != moi[k] for k in ('may', 'cong', 'dia_chi')):
            raise Loi('Dán mật khẩu ứng dụng của hộp thư')
        moi['mk'] = cu['mk']
    can_mk(x)
    _dem_luot()
    with noi(moi):
        pass
    with _khoa:
        kho_sao.ghi(_tep(), moi)
    nen.nhat_ky(x.user['id'], 'Khai hộp thư gửi email', moi['dia_chi'])
    return tom_tat()


@route('POST', '/tt/api/thu/thu', vai=('chu',))
def gui_thu(x):
    """Gửi một thư thử về chính hộp thư đó."""
    _dem_luot()
    d = _doc()
    try:
        with noi(d) as gui:
            gui(d['dia_chi'], d['ten'], 'Thư thử từ CRM', 'Hộp thư này đã nối được với CRM.\n\nTừ nay thư nhắc của bộ phận Nhân sự gửi từ địa chỉ này.')
    except Loi as e:
        _ghi_tt(e.msg)
        raise
    _ghi_tt()
    return tom_tat()


@route('POST', '/tt/api/thu/bo', vai=('chu',))
def bo(x):
    """{mat_khau}"""
    can_mk(x)
    with _khoa:
        if os.path.exists(_tep()):
            os.remove(_tep())
    nen.nhat_ky(x.user['id'], 'Bỏ hộp thư gửi email')
    return tom_tat()
