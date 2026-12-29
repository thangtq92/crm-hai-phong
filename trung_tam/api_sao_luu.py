"""Cài đặt sao lưu: nối Google Drive, tạo khóa mở, lịch gửi hằng đêm, và xóa dữ liệu mẫu để chạy thật. Chỉ Chủ hệ thống. Việc nặng ở kho_sao.py."""
import base64
import datetime as dt
import hashlib
import json
import logging
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

from . import cai_dat_ht, du_an, gom, kho_sao as K, nen, thong_bao
from .len_ban import can_mk
from .nen import Loi, chuoi, ghi, nhat_ky, route, rows

VIEC = cai_dat_ht.VIEC
QUYEN_DRIVE = 'https://www.googleapis.com/auth/drive.file'  # chỉ thấy tệp do chính CRM tạo ra
_cho, _may, _khoa = {}, None, threading.Lock()  # lượt xin quyền đang chờ; tiến trình con đang chạy


def dang():
    return bool(_may and _may.poll() is None)


def bat_dau():
    """Mở tiến trình con. Đang chạy thì thôi, trả False."""
    global _may
    with _khoa:
        if dang():
            return False
        c = cai_dat_ht.lay()
        them = {'creationflags': 0x08004000} if os.name == 'nt' else {'preexec_fn': lambda: os.nice(15)}
        _may = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', '-m', 'trung_tam.kho_sao', str(c['sl_may']), str(c['sl_drive'])], cwd=nen.GOC, stdin=subprocess.DEVNULL, **them)
        return True


def _den_gio(nay):
    """Mỗi ngày một lần, từ giờ đã chọn. Lỗi thì hai giờ sau thử lại."""
    so = K.doc(K.SO)
    c = so.get('chay') or ''
    if nay.hour < cai_dat_ht.lay()['sl_gio']:
        return False
    return c[:10] < nay.date().isoformat() or bool(so.get('loi')) and nay - dt.datetime.fromisoformat(c) > dt.timedelta(hours=2)


def _vong():
    while True:
        nen.nghi(60)
        try:
            if _den_gio(dt.datetime.now()):
                bat_dau()
        except Exception:
            logging.exception('Lịch sao lưu')


def chay():
    threading.Thread(target=_vong, daemon=True, name='kho-sao').start()


def _doi(x, viec):
    """Nơi nhận bản sao hay khóa mở vừa đổi: ghi nhật ký và báo mọi Chủ, kể cả người bấm, để ai đó dùng phiên bỏ ngỏ thì chủ thật biết ngay."""
    nhat_ky(x.user['id'], VIEC, viec)
    thong_bao.bao('he_thong', thong_bao.vai('chu'), 'Sao lưu vừa được đổi', f"{x.user['ten']}: {viec}. Không phải người của mình làm thì vào Sao lưu ngắt ngay và đổi mật khẩu.", 'cai-dat-ht?muc=sl', 'Mở Sao lưu', 'Hệ thống')


def _ve(x):
    nha = x.host.split(':')[0] in ('localhost', '127.0.0.1')
    return f"{'http' if nha else 'https'}://{x.host}/admin"


def tinh_trang(x):
    q, so = K.doc(K.QUYEN), K.doc(K.SO)
    nang = {(s.st_dev, s.st_ino): s.st_size for _, ds in K.ban_sao() for f in ds if (s := K.xem_tep(f))}  # bản ngày và bản tuần có thể là một tệp
    return {'ung_dung': bool(q.get('client_id')), 'email': q.get('email', '') if q.get('refresh_token') else '', 'khoa': os.path.isfile(K.KHOA), 've': _ve(x), 'dang': dang(),
            'luc': so.get('luc', ''), 'chay': so.get('chay', ''), 'loi': so.get('loi', ''), 'bot': so.get('bot', 0), 'drive': so.get('drive'), 'thu_muc': so.get('thu_muc', ''),
            'may': {'so': len(nang), 'byte': sum(nang.values())}}


@route('GET', '/tt/api/sao-luu', vai=('chu',))
def xem(x):
    return tinh_trang(x)


@route('POST', '/tt/api/sao-luu/ung-dung', vai=('chu',))
def ung_dung(x):
    """{json, mat_khau}: nội dung tệp Google cho tải về khi tạo ứng dụng loại Web. Trả kèm url để sang Google nối luôn, khỏi hỏi mật khẩu lần nữa."""
    try:
        d = json.loads(chuoi(x.body.get('json'), 5000)).get('web')
        cid, sec = d['client_id'], d['client_secret']
        if not (isinstance(cid, str) and cid.endswith('.apps.googleusercontent.com') and isinstance(sec, str) and sec):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Loi('Tệp chưa đúng. Tạo ứng dụng loại “Web application” rồi tải tệp JSON về') from None
    if _ve(x) not in (ds if isinstance(ds := d.get('redirect_uris'), list) else ()):
        raise Loi(f'Ứng dụng này chưa khai địa chỉ quay về {_ve(x)}. Thêm vào “Authorized redirect URIs” rồi tải lại tệp')
    can_mk(x)
    K.ghi(K.QUYEN, {'client_id': cid, 'client_secret': sec})
    _doi(x, 'Khai ứng dụng Google cho sao lưu')
    return tinh_trang(x) | _xin(x)


@route('POST', '/tt/api/sao-luu/noi', vai=('chu',))
def noi(x):
    """{mat_khau} -> {url}. Có người vào được phiên của Chủ cũng không chuyển được bản sao sang Drive của họ."""
    if not K.doc(K.QUYEN).get('client_id'):
        raise Loi('Khai ứng dụng Google trước')
    can_mk(x)
    return _xin(x)


def _xin(x):
    q = K.doc(K.QUYEN)
    kiem, tt = secrets.token_urlsafe(64), secrets.token_urlsafe(24)
    _cho[x.user['id']] = (tt, kiem, _ve(x), time.time() + 900)
    return {'url': 'https://accounts.google.com/o/oauth2/v2/auth?' + urllib.parse.urlencode({
        'client_id': q['client_id'], 'redirect_uri': _ve(x), 'response_type': 'code', 'scope': QUYEN_DRIVE, 'access_type': 'offline', 'prompt': 'consent select_account', 'state': tt,
        'code_challenge_method': 'S256', 'code_challenge': base64.urlsafe_b64encode(hashlib.sha256(kiem.encode()).digest()).rstrip(b'=').decode()})}


@route('POST', '/tt/api/sao-luu/xong', vai=('chu',))
def xong(x):
    """Trình duyệt vừa từ Google quay về, gửi {code, state}."""
    tt, kiem, ve, han = _cho.pop(x.user['id'], ('', '', '', 0))
    if not tt or time.time() > han or not secrets.compare_digest(tt.encode(), chuoi(x.body.get('state'), 200).encode()):
        raise Loi('Lượt kết nối này đã hết hạn. Bấm Kết nối Google Drive lại')
    q, so = K.doc(K.QUYEN), K.doc(K.SO)
    try:
        t = json.loads(K.goi(K.TOKEN, urllib.parse.urlencode({'client_id': q['client_id'], 'client_secret': q['client_secret'], 'code': chuoi(x.body.get('code'), 2000), 'code_verifier': kiem,
                                                              'grant_type': 'authorization_code', 'redirect_uri': ve}).encode())[1])
        if QUYEN_DRIVE not in t.get('scope', '').split() or not t.get('refresh_token'):
            raise Loi('Google chưa cấp đủ quyền. Kết nối lại và nhớ đánh dấu ô Google Drive')
        thu = json.loads(K.goi(K.API + '/drive/v3/about?fields=user(emailAddress)', h={'Authorization': 'Bearer ' + t['access_token']})[1])['user']['emailAddress']
    except K.Hong as e:
        raise Loi(str(e)) from None
    if so.get('email') not in (None, thu):  # đổi sang Drive khác: bên đó chưa có gì, gửi lại từ đầu
        so = {}
    K.ghi(K.QUYEN, q | {'refresh_token': t['refresh_token'], 'email': thu})
    K.ghi(K.SO, so | {'email': thu, 'loi': ''})
    _doi(x, f'Nối Google Drive {thu} để sao lưu')
    return tinh_trang(x)


@route('POST', '/tt/api/sao-luu/ngat', vai=('chu',))
def ngat(x):
    """{mat_khau}"""
    can_mk(x)
    q = K.doc(K.QUYEN)
    K.ghi(K.QUYEN, {k: q[k] for k in ('client_id', 'client_secret') if k in q})
    _doi(x, 'Ngắt Google Drive khỏi sao lưu')
    return tinh_trang(x)


@route('POST', '/tt/api/sao-luu/khoa', vai=('chu',))
def khoa(x):
    """{mk_tep, mat_khau, doi}: tạo cặp khóa. mk_tep để mở tệp khóa, mat_khau là của người đang đăng nhập. Khóa mở trả về một lần cho người bấm cất, máy chủ chỉ giữ khóa công khai."""
    mk = x.body.get('mk_tep')
    if not isinstance(mk, str) or not 12 <= len(mk) <= 100 or not mk.isprintable():
        raise Loi('Mật khẩu mở bản sao cần từ 12 tới 100 ký tự')
    if os.path.isfile(K.KHOA) and x.body.get('doi') is not True:
        raise Loi('Đã có khóa. Tạo khóa mới thì bản cũ trên Drive vẫn phải mở bằng khóa cũ', 409)
    can_mk(x)
    try:
        with tempfile.TemporaryDirectory(prefix='tam-sao-', dir=os.path.dirname(K.KHOA)) as t:
            K.openssl('req', '-x509', '-newkey', 'rsa:3072', '-nodes', '-days', '7300', '-subj', '/CN=CRM sao luu', '-addext', 'keyUsage=keyEncipherment,dataEncipherment', '-keyout', t + '/k', '-out', t + '/c')
            dong = lambda *them: K.openssl('pkcs12', '-export', *them, '-inkey', t + '/k', '-in', t + '/c', '-out', t + '/p', '-passout', 'stdin', vao=mk.encode() + b'\n')
            try:
                dong('-iter', '200000')  # mặc định chỉ 2048 vòng: ai lấy được tệp khóa thì dò mật khẩu nhanh gấp trăm lần
            except K.Hong:  # OpenSSL đời cũ không có tham số này
                dong()
            with open(t + '/p', 'rb') as f:
                pfx = base64.b64encode(f.read()).decode()
            os.chmod(t + '/c', 0o600)
            os.replace(t + '/c', K.KHOA)
    except K.Hong as e:
        raise Loi(str(e)) from None
    _doi(x, 'Tạo khóa mở bản sao lưu')
    return {'ten': f'khoa-mo-sao-luu-{nen.hom_nay()}.pfx', 'tep': pfx} | tinh_trang(x)


@route('POST', '/tt/api/sao-luu/ngay', vai=('chu',))
def ngay(x):
    if not bat_dau():
        raise Loi('Đang sao lưu, chờ xong rồi bấm lại', 409)
    nhat_ky(x.user['id'], VIEC, 'Bấm sao lưu ngay')
    return tinh_trang(x)


# ---------- Dữ liệu mẫu ----------
@route('GET', '/tt/api/mau', vai=('chu',))
def mau(x):
    kq = []
    for d in du_an.danh_sach():
        r = {'ma': d['ma'], 'ten': d['ten']}
        try:
            r |= du_an.goi(d['ma'], 'GET', '/noi-bo/mau')
        except Loi as e:
            r['loi'] = e.msg
        kq.append(r)
    return {'ds': kq}


@route('POST', '/tt/api/mau/xoa', vai=('chu',))
def mau_xoa(x):
    """{ma, go}: sao lưu dự án, rồi xóa mọi dữ liệu mẫu của nó. go phải đúng chữ XÓA."""
    ma = x.body.get('ma')
    d = next((d for d in du_an.danh_sach() if d['ma'] == ma), None)
    if not d:
        raise Loi('Chọn dự án')
    if chuoi(x.body.get('go'), 10).upper() != 'XÓA':
        raise Loi('Gõ chữ XÓA để xác nhận')
    # Người có tài khoản thật đang dùng hồ sơ mẫu thì giữ hồ sơ, chỉ gỡ dấu mẫu: xóa đi là họ mất đường vào, và mã người có thể cấp lại cho người khác
    giu = [r['nguoi_id'] for r in rows(x.db.execute('SELECT nguoi_id FROM thanh_vien WHERE du_an_id=? AND nguoi_id IS NOT NULL', (d['id'],)))]
    du_an.goi(ma, 'POST', '/noi-bo/sao-luu', {}, 120)
    kq = du_an.goi(ma, 'POST', '/noi-bo/mau/xoa', {'giu': giu}, 120)
    with ghi():
        nhat_ky(x.user['id'], 'Xóa dữ liệu mẫu', f"{d['ten']}: {kq['khach']} khách, {kq['don']} đơn, {kq['nv']} nhân viên mẫu", ma)
    gom.lay(ma, gom.TU_DAU)
    return kq
