"""Đẩy thông báo ra màn hình điện thoại, máy tính kể cả khi đã đóng CRM (Web Push của trình duyệt, không cần cài ứng dụng).
Gói đẩy KHÔNG mang nội dung: chỉ đánh thức máy, rồi máy tự hỏi /tt/api/tb/day bằng phiên đăng nhập của nó. Hãng trình duyệt không đọc được gì, máy đã đăng xuất thì chỉ hiện câu chung.
Phần trình duyệt: loi/web/js/sw.js và bao-may.js. Khóa ký ở du-lieu/trung-tam/bi-mat-day.pem, tự tạo lần đầu."""
import base64
import http.client
import json
import logging
import os
import re
import ssl
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from . import kho_sao, nen
from .nen import Loi, bay_gio, lui_ngay, one, route, rows

# Chỉ gửi tới đúng máy chủ đẩy tin của các trình duyệt: địa chỉ do trình duyệt nộp lên nên không được tin
HANG = re.compile(r'(fcm\.googleapis\.com|([a-z0-9-]+\.)*push\.services\.mozilla\.com|([a-z0-9-]+\.)*push\.apple\.com|([a-z0-9-]+\.)+notify\.windows\.com)')
KIEM = os.environ.get('HP_NS_KIEM') == '1'  # bài kiểm: cho gửi tới máy đẩy giả trên máy này
MOI_NGUOI, GIU, HONG = 8, 90, 10  # máy mỗi người; ngày không mở CRM thì quên máy; số lần hỏng liền nhau thì quên máy
RIENG = re.compile(r'(cham-cong|phieu-luong|ho-so-toi|thong-bao)\b|.*tab=toi')  # giống RIENG ở chuong.js
_doi, _khoa, _the = ThreadPoolExecutor(4, 'day-may'), threading.Lock(), {}
_thu_luc = {}

SCHEMA = """
-- Máy đã bật báo ra màn hình. dau: địa chỉ đẩy do trình duyệt cấp. ma_bam: phiên đã đăng ký
CREATE TABLE IF NOT EXISTS tb_may(dau TEXT PRIMARY KEY, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), ma_bam TEXT NOT NULL, may TEXT NOT NULL, goc TEXT NOT NULL, thay TEXT NOT NULL, hong INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tbm_ai ON tb_may(tai_khoan_id);
-- Đăng xuất, bị đăng xuất từ xa, đổi mật khẩu: máy đó thôi nhận. Phiên tự hết hạn thì vẫn kêu, nhưng chỉ hiện câu chung
CREATE TRIGGER IF NOT EXISTS tbm_ra AFTER DELETE ON phien WHEN OLD.het_han>=strftime('%Y-%m-%dT%H:%M:%S','now','localtime') BEGIN DELETE FROM tb_may WHERE ma_bam=OLD.ma_bam; END;
"""


def khoi_tao():
    nen.db().executescript(SCHEMA)
    nen.db().execute('DELETE FROM tb_may WHERE thay<?', (lui_ngay(GIU),))


# ---------- Khóa ký ----------
def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def _pem():
    t = os.path.join(os.path.dirname(nen.DB_PATH), 'bi-mat-day.pem')
    if not os.path.exists(t):
        with _khoa:
            if not os.path.exists(t):
                pem = kho_sao.openssl('ecparam', '-name', 'prime256v1', '-genkey', '-noout')
                with open(os.open(t + '.tam', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'wb') as f:
                    f.write(pem)
                os.replace(t + '.tam', t)
    return t


def khoa_chung():
    if 'k' not in _the:
        _the['k'] = _b64(kho_sao.openssl('ec', '-in', _pem(), '-pubout', '-outform', 'DER')[-65:])
    return _the['k']


def _tho(der):
    """Chữ ký DER của openssl -> 64 byte r||s mà chuẩn JWT đòi."""
    i, kq = 2, b''
    for _ in range(2):
        n = der[i + 1]
        kq += der[i + 2:i + 2 + n].lstrip(b'\0').rjust(32, b'\0')
        i += 2 + n
    return kq


def the_ky(hang, goc):
    """Thẻ ký cho một hãng, dùng lại trong 6 giờ."""
    cu = _the.get((hang, goc))
    if cu and cu[0] > time.time():
        return cu[1]
    than = '.'.join(_b64(json.dumps(o, separators=(',', ':')).encode()) for o in ({'typ': 'JWT', 'alg': 'ES256'}, {'aud': hang, 'exp': int(time.time()) + 12 * 3600, 'sub': goc}))
    t = f"{than}.{_b64(_tho(kho_sao.openssl('dgst', '-sha256', '-sign', _pem(), vao=than.encode())))}"
    _the[(hang, goc)] = (time.time() + 6 * 3600, t)
    return t


# ---------- Đẩy ----------
def goi(ai):
    """Đánh thức mọi máy đã bật của các tài khoản này. Chạy nền, không ném lỗi."""
    if ai:
        _doi.submit(_goi, list(ai))


def _goi(ai):
    try:
        ds = rows(nen.db().execute(f"SELECT m.dau,m.goc FROM tb_may m JOIN tai_khoan t ON t.id=m.tai_khoan_id WHERE t.hoat_dong=1 AND m.tai_khoan_id IN({','.join('?' * len(ai))})", ai))
        for r in ds:
            _doi.submit(_gui, r['dau'], r['goc'])
    except Exception:  # noqa: BLE001 - báo ra máy hỏng thì chuông trong CRM vẫn có
        logging.exception('Không đẩy được thông báo ra máy')


def _gui(dau, goc):
    try:
        ma = _post(dau, goc)
    except (OSError, http.client.HTTPException):
        ma = 0
    except Exception:  # noqa: BLE001
        logging.exception('Đẩy thông báo ra máy bị lỗi')
        return
    d = nen.db()
    if ma in (404, 410):  # người dùng đã tắt hoặc gỡ trình duyệt
        d.execute('DELETE FROM tb_may WHERE dau=?', (dau,))
    elif 200 <= ma < 300:
        d.execute('UPDATE tb_may SET hong=0 WHERE dau=? AND hong>0', (dau,))
    else:
        d.execute('UPDATE tb_may SET hong=hong+1 WHERE dau=?', (dau,))
        d.execute('DELETE FROM tb_may WHERE dau=? AND hong>=?', (dau, HONG))
        if ma:
            logging.warning('Máy chủ đẩy tin %s trả mã %s', urlsplit(dau).hostname, ma)


def _post(dau, goc):
    u = urlsplit(dau)
    td = {'TTL': '14400', 'Urgency': 'high', 'Content-Length': '0', 'Authorization': f'vapid t={the_ky(f"{u.scheme}://{u.netloc}", goc)}, k={khoa_chung()}'}
    c = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=8, context=ssl.create_default_context()) if u.scheme == 'https' else http.client.HTTPConnection(u.hostname, u.port, timeout=8)
    try:
        c.request('POST', u.path + (f'?{u.query}' if u.query else ''), headers=td)
        return c.getresponse().status
    finally:
        c.close()


# ---------- Máy đăng ký ----------
def _dia_chi(v):
    try:
        u = urlsplit(v if isinstance(v, str) and len(v) <= 1000 and v.isascii() and v.isprintable() and ' ' not in v else '')
        dung = u.scheme == 'https' and u.port in (None, 443) and not u.username and HANG.fullmatch(u.hostname or '') or KIEM and u.hostname == '127.0.0.1'
    except ValueError:
        dung = False
    if not dung:
        raise Loi('Trình duyệt này chưa hỗ trợ báo ra màn hình')
    return v


@route('GET', '/tt/api/tb/may')
def khoa(x):
    return {'khoa': khoa_chung()}


@route('POST', '/tt/api/tb/may')
def dang_ky(x):
    """{dau: địa chỉ đẩy}. Mỗi lần mở CRM trình duyệt nộp lại, nên máy đổi người dùng thì tin theo người mới."""
    from . import tai_khoan  # tai_khoan nạp thong_bao, thong_bao nạp tệp này
    dau, uid, host = _dia_chi(x.body.get('dau')), x.user['id'], x.host if re.fullmatch(r'[a-z0-9.-]+', x.host) and '.' in x.host else 'localhost'
    with nen.ghi() as d:
        d.execute('INSERT OR REPLACE INTO tb_may(dau,tai_khoan_id,ma_bam,may,goc,thay) VALUES(?,?,?,?,?,?)', (dau, uid, tai_khoan.bam_tk(x.tk), (x.may or '')[:60], f'https://{host}', bay_gio()))
        d.execute('DELETE FROM tb_may WHERE tai_khoan_id=? AND dau NOT IN(SELECT dau FROM tb_may WHERE tai_khoan_id=? ORDER BY thay DESC LIMIT ?)', (uid, uid, MOI_NGUOI))


@route('POST', '/tt/api/tb/may/bo')
def bo(x):
    x.db.execute('DELETE FROM tb_may WHERE dau=? AND tai_khoan_id=?', (str(x.body.get('dau'))[:1000], x.user['id']))


@route('POST', '/tt/api/tb/may/thu')
def thu(x):
    """Năm giây sau gửi một thông báo thử cho chính mình, đủ để khóa màn hình hoặc sang cửa sổ khác."""
    from . import thong_bao
    uid = x.user['id']
    if time.time() - _thu_luc.get(uid, 0) < 10:
        raise Loi('Vừa gửi rồi, chờ vài giây', 429)
    _thu_luc[uid] = time.time()
    t = threading.Timer(.2 if KIEM else 5, thong_bao.bao, ('cong_ty', [uid], 'Chuông thử', 'Máy này nhận được thông báo của CRM.', 'thong-bao?tab=cach', 'Mở', 'CRM'), {'muc': 'lam', 'khoa': f'thu:{int(time.time())}'})
    t.daemon = True
    t.start()


@route('GET', '/tt/api/tb/day')
def day(x):
    """Trình duyệt hỏi khi được đánh thức: tối đa 3 tin mới nhất chưa đọc, bỏ tin để im ngoài ca. mo: đường dẫn đầy đủ để bấm vào là tới đúng màn."""
    from . import thong_bao
    ds = rows(x.db.execute("SELECT id,muc,tieu,nd,duong,noi,luc FROM tb_tin WHERE tai_khoan_id=? AND doc='' AND muc<>'biet' AND im=''" + thong_bao.con_vao(x.user) + " ORDER BY luc DESC,id DESC LIMIT 3", (x.user['id'],)))
    return {'ds': [{k: r[k] for k in ('id', 'muc', 'tieu', 'noi', 'luc')} | {'nd': r['nd'][:300], 'mo': duong_day_du(r['duong'], r['id'], x.user['vai_he_thong'])} for r in ds],
            'chua': one(x.db.execute("SELECT COUNT(*) n FROM tb_tin WHERE tai_khoan_id=? AND doc=''" + thong_bao.con_vao(x.user), (x.user['id'],)))['n']}


def duong_day_du(duong, i, vai):
    """Cùng luật với App.TB.di ở chuong.js. tb=<id>: mở ra thì tin tự thành đã đọc."""
    if not duong or re.match(r'https?:', duong):
        duong = 'thong-bao'
    if duong[0] == '/':
        noi, _, man = duong.partition('#')
        return f"{noi}{'&' if '?' in noi else '?'}tb={i}" + (f'#{man}' if man else '')
    return ('/admin?' if vai != 'thanh_vien' and not RIENG.match(duong) else '/?o=1&') + f'tb={i}#{duong}'
