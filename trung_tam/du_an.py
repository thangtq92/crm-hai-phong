"""Mở, trông coi và gọi sang các dự án. Mỗi dự án là một tiến trình riêng, chỉ nghe ở 127.0.0.1, chỉ tin yêu cầu có chữ ký của Trung tâm."""
import base64
import collections
import ctypes
import hashlib
import hmac
import http.client
import json
import logging
import os
import re
import secrets
import shutil
import select
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import quote

from . import goi_thue, nen
from .nen import Loi, ghi, one, rows

CAM = {'admin', 'nhan', 'toi', 'huong-dan', 'trung-tam', 'tt', 'doi-tac', 'dt', 'api', 'noi-bo', 'goi', 'img', 'js', 'css', 'da'}
MAY_CHU = os.environ.get('HP_MAY_DU_AN') or os.path.join(nen.LOI, 'server.py')  # bài kiểm trỏ sang dự án giả
CHO_LENH = 90  # giây cho một lần mở theo lệnh; lâu hơn thì coi là hỏng
GIAN = (1, 2, 5, 10, 30, 60)  # giây chờ trước khi mở lại, chết liên tục thì chờ lâu dần
_may = {}      # ma -> May
_khai = {}     # ma -> nội dung du_an.json
_khoa = threading.RLock()
_tat_het = threading.Event()


class May:
    def __init__(self, ma):
        self.ma, self.p, self.cong, self.khoa = ma, None, 0, b''
        self.muon_chay, self.trang_thai, self.loi = False, 'tat', ''
        self.kho, self.doi, self.dang = collections.deque(), 0, 0  # kết nối rảnh, lần mở thứ mấy, số yêu cầu đang chạy
        self.danh_thuc, self.san_sang, self.ngay = threading.Event(), threading.Event(), False
        self.lenh = 0  # lúc nhận lệnh mở (time.monotonic), 0: dự án tự chết rồi mở lại
        self.luong, self.thao_tac, self.dem = None, threading.RLock(), threading.Lock()


# ---------- Khai báo ----------
def quet(moi_bat=0):
    """Đọc lại du_an/*/du_an.json. Dự án mới vào bảng với bat=moi_bat."""
    kq = {}
    for t in sorted(os.listdir(nen.DU_AN)) if os.path.isdir(nen.DU_AN) else []:
        tep = os.path.join(nen.DU_AN, t, 'du_an.json')
        if not re.fullmatch(r'[a-z][a-z0-9-]{1,30}', t) or t in CAM or not os.path.isfile(tep):
            continue
        try:
            with open(tep, encoding='utf-8-sig') as f:
                d = json.load(f)
            if not isinstance(d, dict) or d.get('ma') != t or not isinstance(d.get('ten'), str) or not d['ten'].strip():
                raise ValueError('thiếu mã hoặc tên')
            kq[t] = d
        except (OSError, ValueError) as e:
            logging.warning('Khai báo dự án %s chưa đúng: %s', t, e)
    with _khoa:
        _khai.clear()
        _khai.update(kq)
        with ghi() as d:
            for ma, k in kq.items():
                d.execute("""INSERT INTO du_an(ma,ten,logo,bat) VALUES(?,?,?,?) ON CONFLICT(ma) DO UPDATE SET ten=excluded.ten, logo=excluded.logo""",
                          (ma, k['ten'].strip(), str(k.get('logo') or ''), moi_bat))
    return kq


def danh_sach():
    ds = []
    for r in rows(nen.db().execute('SELECT id,ma,ten,bat,thu_tu FROM du_an ORDER BY thu_tu,id')):
        k, m = _khai.get(r['ma']), _may.get(r['ma'])
        tt = 'thieu' if k is None else m.trang_thai if m else 'tat'
        ds.append({**r, 'mo_ta': (k or {}).get('mo_ta', ''), 'mau': (k or {}).get('mau', ''), 'logo': (k or {}).get('logo', ''),
                   'loai': (k or {}).get('loai') or 'ban_le', 'chat': 'chat' in ((k or {}).get('ket_noi') or {}), 'thu_muc': os.path.join(nen.DU_AN, r['ma']), 'trang_thai': tt, 'loi': m.loi if m else '', 'cong': m.cong if m else 0})
    return ds


def loai(ma):
    """'ban_le' hoặc 'dich_vu'."""
    return (_khai.get(ma) or {}).get('loai') or 'ban_le'


def theo_ma(ma):
    d = one(nen.db().execute('SELECT * FROM du_an WHERE ma=?', (str(ma or ''),)))
    if not d:
        raise Loi('Không có dự án này', 404)
    return d


def logo(ma):
    """(đường dẫn tệp logo) hoặc None. Chỉ nhận ảnh nằm trong thư mục dự án."""
    ten = (_khai.get(ma) or {}).get('logo') or ''
    goc = os.path.realpath(os.path.join(nen.DU_AN, ma))
    tep = os.path.realpath(os.path.join(goc, str(ten)))
    if ten and tep.startswith(goc + os.sep) and tep.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')) and os.path.isfile(tep):
        return tep


# ---------- Tiến trình ----------
def _gan_nhom():
    """Windows: Trung tâm tắt kiểu gì (kể cả bị ép tắt) thì các tiến trình con cũng tắt theo."""
    if os.name != 'nt':
        return None
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateJobObjectW.restype = ctypes.c_void_p
    k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
    k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    j = k.CreateJobObjectW(None, None)
    tt = (ctypes.c_byte * 144)()  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION bản 64 bit
    ctypes.c_uint32.from_buffer(tt, 16).value = 0x2000  # KILL_ON_JOB_CLOSE
    if not j or not k.SetInformationJobObject(j, 9, tt, 144):
        logging.warning('Không gắn được nhóm tiến trình')
        return None
    return lambda p: k.AssignProcessToJobObject(j, int(p._handle))


_vao_nhom = None
_SETPRIV = shutil.which('setpriv') if os.name != 'nt' else None  # Linux: Trung tâm chết thì hệ điều hành tắt luôn dự án
_TAT_THEO = [_SETPRIV, '--pdeathsig', 'KILL', '--'] if _SETPRIV else []


def _cong_trong():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def _tep_nhat_ky(ma):
    d = os.path.join(nen.DU_LIEU, 'trung-tam', 'nhat-ky-chay')
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, ma + '.log')


def tat_theo(p):
    """Cho tiến trình con p tắt cùng Trung tâm (Windows). Linux dùng _TAT_THEO lúc mở."""
    global _vao_nhom
    with _khoa:
        if _vao_nhom is None:
            _vao_nhom = _gan_nhom() or (lambda p: None)
    _vao_nhom(p)


def _sinh(m):
    m.cong, m.khoa = _cong_trong(), secrets.token_bytes(32)
    m.doi += 1
    _bo_kho(m)
    mt = {k: v for k, v in os.environ.items() if not k.startswith('CRM_')}
    mt |= nen.noi.don_may.MOI_TRUONG  # cách xin RAM, chỉ đặt được lúc mở chương trình
    mt.update(CRM_DU_AN=os.path.join(nen.DU_AN, m.ma), CRM_DB=os.path.join(nen.DU_LIEU, m.ma, 'crm.db'), CRM_PORT=str(m.cong), CRM_HOST='127.0.0.1',
              CRM_GOC='/' + m.ma, CRM_KHOA=m.khoa.hex(), HP_TAT_MAN=','.join(goi_thue.man_du_an_tat()))
    os.makedirs(os.path.join(nen.DU_LIEU, m.ma), exist_ok=True)
    tep = _tep_nhat_ky(m.ma)
    with open(tep, 'ab' if os.path.exists(tep) and os.path.getsize(tep) < 1_000_000 else 'wb') as f:
        m.p = subprocess.Popen([*_TAT_THEO, sys.executable, '-X', 'utf8', MAY_CHU], env=mt, cwd=os.path.dirname(MAY_CHU), stdin=subprocess.DEVNULL, stdout=f, stderr=f,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    tat_theo(m.p)


def _vi_sao(m, ma_thoat):
    if ma_thoat == 3:  # mã này là dự án tự dừng và có in lý do cho người dùng
        try:
            with open(_tep_nhat_ky(m.ma), 'rb') as f:
                f.seek(max(0, os.path.getsize(f.name) - 600))
                return f.read().decode('utf-8', 'replace').strip().splitlines()[-1][:200]
        except (OSError, IndexError):
            pass
    return f'Dự án dừng đột ngột (mã {ma_thoat}). Chi tiết ở {_tep_nhat_ky(m.ma)}'


def _trong_coi(m):
    lan = 0
    while m.muon_chay and not _tat_het.is_set():
        m.danh_thuc.clear()
        m.trang_thai, luc = 'dang_mo', time.time()
        try:
            _sinh(m)
            while m.p.poll() is None and m.muon_chay:
                try:
                    if _goi(m, 'GET', '/noi-bo/song', cho=5).get('ma') == m.ma:
                        m.trang_thai, m.loi, m.lenh = 'chay', '', 0
                        m.san_sang.set()
                        break
                except (Loi, OSError, http.client.HTTPException):
                    pass
                m.danh_thuc.wait(.1)
            ma_thoat = m.p.wait()
        except OSError as e:
            ma_thoat = e
        m.san_sang.clear()
        _bo_kho(m)
        if not m.muon_chay or _tat_het.is_set():
            break
        if m.ngay:  # mở lại theo lệnh
            m.ngay, lan = False, 0
            continue
        m.trang_thai, m.loi, m.lenh = 'loi', _vi_sao(m, ma_thoat), 0
        logging.warning('Dự án %s dừng, mã %s', m.ma, ma_thoat)
        lan = 0 if time.time() - luc > 60 else lan
        m.danh_thuc.wait(GIAN[min(lan, len(GIAN) - 1)])
        lan += 1
    m.trang_thai = 'tat'


def _lay(ma):
    with _khoa:
        return _may.setdefault(ma, May(ma))


def _chay(ma):
    m = _lay(ma)
    with m.thao_tac:
        if m.luong and m.luong.is_alive():
            m.danh_thuc.set()  # đang chờ giãn cách thì mở luôn
            return m
        m.muon_chay, m.trang_thai, m.loi, m.lenh = True, 'dang_mo', '', m.lenh or time.monotonic()  # bấm mở lại khi còn chưa chạy được thì vẫn tính hạn từ lệnh đầu
        m.luong = threading.Thread(target=_trong_coi, args=(m,), daemon=True, name='du-an-' + ma)
        m.luong.start()
        return m


def _cho_ranh(m, cho=3):
    """Chờ các yêu cầu đang chạy xong rồi mới dừng, tối đa `cho` giây."""
    het = time.time() + cho
    while m.dang > 0 and time.time() < het:
        time.sleep(.02)


def _dung(m):
    with m.thao_tac:
        m.muon_chay = False
        m.san_sang.clear()
        m.trang_thai = 'tat'
        _cho_ranh(m)
        m.danh_thuc.set()
        het = time.time() + 10
        while m.luong and m.luong.is_alive() and time.time() < het:  # lặp lại: tiến trình có thể vừa được sinh đúng lúc bấm tắt
            if m.p and m.p.poll() is None:
                m.p.terminate()
            m.luong.join(.1)
        m.trang_thai = 'tat'


def mo(ma, cho=0):
    d = theo_ma(ma)
    if ma not in _khai:
        raise Loi('Dự án thiếu thư mục hoặc khai báo hỏng')
    nen.db().execute('UPDATE du_an SET bat=1 WHERE id=?', (d['id'],))
    m = _chay(ma)
    return m.san_sang.wait(cho)


def dong(ma):
    d = theo_ma(ma)
    nen.db().execute('UPDATE du_an SET bat=0 WHERE id=?', (d['id'],))
    _dung(_lay(ma))
    _lay(ma).lenh = 0


def mo_lai(ma, cho=0):
    if not theo_ma(ma)['bat']:
        raise Loi('Dự án đang tắt. Hãy bật lên')
    if ma not in _khai:
        raise Loi('Dự án thiếu thư mục hoặc khai báo hỏng')
    m = _lay(ma)
    with m.thao_tac:
        if m.trang_thai == 'chay':
            m.san_sang.clear()
            m.trang_thai, m.ngay, m.lenh = 'dang_mo', True, time.monotonic()
            _cho_ranh(m)
            m.p.terminate()
            m.p.wait(10)
        else:
            _dung(m)
            _chay(ma)
    return m.san_sang.wait(cho)


def mo_het():
    _tat_het.clear()
    quet(moi_bat=1)
    for r in danh_sach():
        if r['bat'] and r['trang_thai'] != 'thieu':
            _chay(r['ma'])


def tat_het():
    _tat_het.set()
    ds = [threading.Thread(target=_dung, args=(m,)) for m in list(_may.values())]
    for t in ds:
        t.start()
    for t in ds:
        t.join(15)


# ---------- Gọi sang dự án ----------
def the(m, n, method, duong, ip='', tt=False, nb=False, chu=False, mk=False, cs=None):
    """Danh tính đã ký, chỉ dùng được cho đúng lệnh này trong 60 giây. chu: người gọi là Chủ hệ thống. mk: vừa gõ lại đúng mật khẩu.
    cs: mã hồ sơ của các Chủ hệ thống ở dự án này, chỉ kèm ở đường nhân viên để dự án không cho ai khác khóa, hạ vai."""
    o = {'n': n, 'm': method, 'p': duong, 'h': int(time.time()) + 60, 'ip': ip, 'tt': tt}
    if nb:
        o['nb'] = 1
    if chu:
        o['chu'] = True
    if mk:
        o['mk'] = True
    if cs is not None:
        o['cs'] = cs
    b = base64.urlsafe_b64encode(json.dumps(o, separators=(',', ':')).encode()).rstrip(b'=')
    return f'{b.decode()}.{hmac.new(m.khoa, b, hashlib.sha256).hexdigest()}'


def _bo_kho(m):
    while m.kho:
        try:
            m.kho.pop()[0].close()
        except IndexError:
            break


def _muon(m):
    while True:
        try:
            c, doi, luc = m.kho.pop()
        except IndexError:
            return None
        # Dự án tự đóng kết nối rảnh sau 30 giây; đọc được dữ liệu lúc đang rảnh nghĩa là đầu kia đã đóng
        if doi == m.doi and time.time() - luc < 20 and c.sock and not select.select([c.sock], [], [], 0)[0]:
            return c
        c.close()


def gui(m, method, duong, tieu_de, than=None, cho=10):
    """Trả (kết nối, câu trả lời). Đọc hết câu trả lời rồi gọi tra(). Chỉ tự gửi lại lệnh GET."""
    doi = m.doi
    for lan in (0, 1):
        c = _muon(m) if lan == 0 else None
        cu = c is not None
        if not cu:
            c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=cho)
        try:
            if cu:
                c.sock.settimeout(cho)
            loi_gui = None
            c.putrequest(method, duong, skip_host=True, skip_accept_encoding=True)
            for k, v in tieu_de:
                c.putheader(k, v)
            if than is not None:
                c.putheader('Content-Length', str(len(than)))
            try:
                c.endheaders(than)
            except ConnectionError as e:  # dự án từ chối giữa lúc đang gửi tệp: vẫn thử đọc câu trả lời
                if than is None:
                    raise
                loi_gui = e
                if c.sock is None:  # đứt hẳn, không còn gì để đọc
                    raise
            r = c.getresponse()
            r.hp_doi = doi
            r.hp_dong = bool(loi_gui) or r.will_close
            return c, r
        except (OSError, http.client.HTTPException) as e:
            c.close()
            # Lệnh ghi không bao giờ tự gửi lại. Dự án từ chối hẳn (đang tắt) hay trả lời quá lâu thì thử lại cũng vô ích
            if lan or method != 'GET' or isinstance(e, TimeoutError) or not cu and isinstance(e, ConnectionRefusedError):
                if m.trang_thai == 'chay':  # đang khởi động thì từ chối là chuyện thường
                    logging.warning('Nối dự án %s hỏng ở lần %d (%s): %s %s', m.ma, lan + 1, 'kết nối cũ' if cu else 'kết nối mới', type(e).__name__, getattr(e, 'winerror', None) or getattr(e, 'errno', '') or '')
                raise


def tra(m, c, r):
    if r.hp_dong or not r.isclosed() or r.hp_doi != m.doi or len(m.kho) >= 32:
        c.close()
    else:
        m.kho.append((c, r.hp_doi, time.time()))


def _goi(m, method, duong, body=None, cho=10):
    than = json.dumps(body, ensure_ascii=False).encode() if method == 'POST' else None
    td = [('Host', '127.0.0.1'), ('X-HP-Danh-Tinh', the(m, 0, method, duong, nb=True))]
    if than is not None:
        td += [('X-CRM', '1'), ('Content-Type', 'application/json')]
    c, r = gui(m, method, duong, td, than, cho)
    try:
        d = json.loads(r.read() or b'{}')
    except ValueError:
        d = {}
    finally:
        tra(m, c, r)
    if r.status != 200:
        e = Loi(d.get('loi') or f'Dự án báo lỗi {r.status}', r.status if r.status in (400, 403, 404, 409, 429) else 502)
        e.thieu = d.get('thieu') or []
        raise e
    return d


def dang_chay(ma):
    m = _may.get(ma)
    return m if m and m.trang_thai == 'chay' else None


def nghi_theo_lenh(ma):
    """Dự án không trả lời vì đang tắt hoặc đang mở lại theo lệnh, không phải vì hỏng. Mất thư mục, hỏng khai báo thì là hỏng."""
    if ma not in _khai:
        return False
    m = _may.get(ma)
    if not m:  # đang bật mà chưa mở được lần nào thì không phải do ai tắt
        return not theo_ma(ma)['bat']
    return not m.muon_chay or m.trang_thai == 'dang_mo' and 0 < m.lenh > time.monotonic() - CHO_LENH


def goi(ma, method, duong, body=None, cho=10):
    """Gọi API nội bộ của dự án, vd goi('msmile', 'GET', '/noi-bo/nguoi'). Trả dict; dự án tắt, chậm, báo lỗi thì ném Loi."""
    m = dang_chay(ma)
    ten = (_khai.get(ma) or {}).get('ten', ma)
    if not m:
        raise Loi(f'Dự án {ten} đang tắt', 503)
    try:
        return _goi(m, method, quote(duong, safe="/?&=%:-_.~"), body, cho)
    except TimeoutError:
        raise Loi(f'Dự án {ten} trả lời quá lâu', 504) from None
    except (OSError, http.client.HTTPException):
        raise Loi(f'Dự án {ten} vừa ngắt kết nối, thử lại sau ít giây', 503) from None
