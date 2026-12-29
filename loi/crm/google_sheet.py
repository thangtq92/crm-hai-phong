"""Nạp từ Google Sheet, dùng chung cho mọi dự án: link, tải, lịch tự lấy, trạng thái. Chỉ đọc Sheet, không ghi gì vào đó.

Hai đường: link Sheet đang mở cho "bất kỳ ai có đường liên kết" (cong_khai), hoặc link Apps Script kèm khóa, Sheet vẫn riêng tư (rieng).
Mỗi nguồn (lõi: 'khach', dự án: 'du_an') gọi dang_ky() một lần và chỉ lo phần đọc cột:
  doc(nguon) -> dl                 nguon = bytes .xlsx hoặc {tên tab: [dòng]}. Việc nặng làm ở đây, không đụng dữ liệu CRM
  xem(db, user, dl, k) -> dict     đếm trước, không ghi. Có 'muc': [{ten, moi, doi, giu, bo, canh_bao}]
  nap(viet, user, dl, k) -> (muc, the)   ghi theo lô: with viet() as db: ... ; the = thứ cần nhớ cho lần sau, nhận lại ở k['the']
Link và khóa để ở ket-noi-sheet.json cạnh CSDL, không để trong settings (settings gửi xuống mọi trình duyệt)."""
import datetime as dt
import json
import logging
import os
import re
import secrets
import sys
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from types import SimpleNamespace
from urllib.parse import unquote, urlsplit

from . import core, du_an, quyen
from .core import LOCK, Loi, bay_gio, chuoi, ngoai_khoa, nhat_ky, one, route
from .nguon import nhip_api

TOI_DA, THOI_GIAN = 60_000_000, 70  # byte, giây cho một lần tải
LICH = {'': 'Tắt', 'ngay': 'Mỗi ngày', 'gio': 'Mỗi giờ'}
SHEET = re.compile(r'https://docs\.google\.com/spreadsheets/(?:u/\d+/)?d/([\w-]{20,100})(?:[/?#]\S*)?', re.A)
SCRIPT = re.compile(r'https://script\.google\.com(/(?:a/macros/[\w.-]+|macros)/s/[\w-]{20,200}/exec)', re.A)
CHUA_MO = 'Google chưa cho đọc Sheet này. Mở Sheet, bấm Chia sẻ, chọn "Bất kỳ ai có đường liên kết", hoặc dùng cách giữ Sheet riêng tư'
CHUA_MO_SCRIPT = 'Google chưa cho gọi đoạn mã. Mở lại phần triển khai, chọn "Ai có quyền truy cập" là "Bất kỳ ai"'
KHONG_QUYEN = 'Tài khoản của bạn chưa được mở chức năng này'


def _may_thu():
    """Máy chủ Google giả để kiểm: chỉ nhận 127.0.0.1, và không bao giờ có tác dụng trên dữ liệu thật."""
    v, that = os.environ.get('HP_THU_SHEET', ''), os.path.realpath(os.path.join(du_an.GOC, 'du-lieu'))
    return v if re.fullmatch(r'http://127\.0\.0\.1:\d{2,5}', v) and not os.path.realpath(core.DB_PATH).startswith(that + os.sep) else ''


THU = _may_thu()
NHIP = 2 if THU else 60  # giây giữa hai lần xem đã tới lượt chưa
NGUON = {}
_dang = threading.Lock()  # mỗi lúc chỉ một lần lấy
_khoa_tep = threading.Lock()
_san = {}  # nguồn -> (link, lúc, dl, tên Sheet, khóa): bản vừa xem trước, để bấm Nạp không phải tải lại

MA = '''// CRM %s đọc Sheet này. Chỉ đọc, không sửa gì. Đừng gửi mã cho người khác vì trong đó có khóa.
const KHOA = '%s';
const TAB = %s;  // chỉ gửi các tab này; null là mọi tab đang hiện

function doPost(e) {
  if (JSON.parse(e.postData.contents).khoa !== KHOA) return tra({ loi: 'khoa' });
  const s = SpreadsheetApp.getActiveSpreadsheet(), gon = x => x.trim().toLowerCase(), can = TAB && TAB.map(gon), ra = {};
  for (const t of s.getSheets()) {
    if (can ? !can.includes(gon(t.getName())) : t.isSheetHidden()) continue;
    ra[t.getName()] = { dong: t.getDataRange().getDisplayValues() };
  }
  return tra({ ten: s.getName(), bang: ra });
}

function tra(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
'''


# ---------- Tải ----------
class _SaiKhoa(Loi):
    pass


class _Chuyen(urllib.request.HTTPRedirectHandler):
    """Google trả tệp từ googleusercontent.com. Chuyển đi chỗ khác thì dừng, để không ai mượn CRM gọi vào mạng nội bộ."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlsplit(newurl)
        may = u.hostname or ''
        if may == 'accounts.google.com':
            raise Loi(CHUA_MO if req.data is None else CHUA_MO_SCRIPT)
        if not (THU and newurl.startswith(THU + '/')) and (
                u.scheme != 'https' or u.port not in (None, 443) or u.username is not None or not ('.' + may).endswith('.googleusercontent.com')):
            raise Loi('Link này dẫn sang địa chỉ không phải của Google nên CRM đã dừng')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_mo = nhip_api.Cua('sheet', urllib.request.build_opener(_Chuyen))


def doc_link(s):
    """Trả (kiểu, link chuẩn). Link Sheet được dựng lại từ mã, không dùng nguyên chữ người dùng dán."""
    s = chuoi(s, 500)
    m = SHEET.fullmatch(s)
    if m:
        return 'cong_khai', f'https://docs.google.com/spreadsheets/d/{m[1]}/export?format=xlsx'
    if SCRIPT.fullmatch(s):
        return 'rieng', s
    raise Loi('Link chưa đúng. Mở Google Sheet, chép cả dòng địa chỉ bắt đầu bằng https://docs.google.com/spreadsheets rồi dán vào đây')


def _tai(link, than=None):
    """Trả (nội dung, tên tệp). Có hạn dung lượng và thời gian."""
    if THU:
        u = urlsplit(link)
        link = THU + u.path + ('?' + u.query if u.query else '')
    y = urllib.request.Request(link, than, {'User-Agent': 'CRM', **({'Content-Type': 'application/json'} if than else {})})
    het, ds, n = time.monotonic() + THOI_GIAN, [], 0
    try:
        with _mo.open(y, timeout=60) as r:
            while b := r.read1(1 << 18):
                ds.append(b)
                n += len(b)
                if n > TOI_DA:
                    raise Loi('Sheet quá lớn (trên 60 MB). Tách bớt tab không dùng sang Sheet khác')
                if time.monotonic() > het:
                    raise TimeoutError
            cd = r.headers.get('Content-Disposition') or ''
            m = re.search(r"filename\*=UTF-8''([^;]+)", cd, re.I)
            ten = unquote(m[1]) if m else r.headers.get_filename() or ''
            return b''.join(ds), re.sub(r'\.xlsx$', '', ten)
    except urllib.error.HTTPError as e:
        e.close()
        if e.code in (401, 403, 404):
            raise Loi((CHUA_MO if e.code != 404 else 'Không thấy Sheet này. Kiểm tra lại link') if than is None else CHUA_MO_SCRIPT) from None
        raise Loi('Google đang bận, lát nữa thử lại' if e.code in (429, 500, 502, 503) else f'Google báo lỗi {e.code}. Kiểm tra lại link') from None
    except TimeoutError:
        raise Loi('Google trả Sheet quá lâu. Thử lại, hoặc bớt tab không dùng') from None
    except (OSError, urllib.error.URLError, ValueError) as e:
        if isinstance(getattr(e, 'reason', None), TimeoutError):
            raise Loi('Google trả Sheet quá lâu. Thử lại, hoặc bớt tab không dùng') from None
        raise Loi('Không vào được Google. Kiểm tra mạng của máy chủ') from None


def _tai_nguon(kieu, link, khoa=''):
    """Trả (nguon cho doc(), tên Sheet)."""
    if kieu == 'cong_khai':
        raw, ten = _tai(link)
        if raw[:2] != b'PK':  # Google trả trang đăng nhập thay vì tệp
            raise Loi(CHUA_MO)
        return raw, chuoi(ten, 120) or 'Google Sheet'
    raw, _ = _tai(link, json.dumps({'khoa': khoa}).encode())  # khóa nằm trong thân yêu cầu, không nằm trên link
    try:
        kq = json.loads(raw)
    except ValueError:
        raise Loi(CHUA_MO_SCRIPT) from None
    bang = kq.get('bang') if isinstance(kq, dict) else None
    if not isinstance(bang, dict):
        raise _SaiKhoa('Khóa không khớp. Chép lại đoạn mã ở bước 1, dán đè vào Apps Script rồi triển khai lại')
    tab = {str(t): [[str(o) for o in d] for d in b['dong'] if isinstance(d, list)] for t, b in bang.items() if isinstance(b, dict) and isinstance(b.get('dong'), list)}
    return tab, chuoi(kq.get('ten'), 120) or 'Google Sheet'


def _tai_thu_khoa(kieu, link, cac_khoa):
    """Vừa chép mã mới thì khóa mới đứng trước, khóa đang dùng đứng sau. Trả (nguon, tên, khóa đúng)."""
    if kieu == 'cong_khai':
        return *_tai_nguon(kieu, link), None
    ds = [k for k in cac_khoa if k]
    if not ds:
        raise Loi('Chép đoạn mã ở bước 1 trước')
    for i, k in enumerate(ds):
        try:
            return *_tai_nguon(kieu, link, k), k
        except _SaiKhoa:
            if i == len(ds) - 1:
                raise


# ---------- Trạng thái ----------
def _tep():
    return os.path.join(os.path.dirname(core.DB_PATH), 'ket-noi-sheet.json')


def _doc_het():
    try:
        with open(_tep(), encoding='utf-8') as f:
            k = json.load(f)
    except (OSError, ValueError):
        return {}
    if 'link' in k or 'khoa' in k:  # tệp kiểu cũ của Msmile: chỉ một kết nối Apps Script
        k = {'du_an': {**{c: v for c, v in k.items() if c != 'the'}, 'kieu': 'rieng', 'ten': 'Google Sheet', 'bat': 'gio' if k.get('bat') else ''} if k.get('link') else {'khoa_moi': k.get('khoa')}}
    return k


def _doc(loai):
    return _doc_het().get(loai) or {}


def _ghi(loai, xoa=False, **moi):
    """Giá trị None là bỏ mục đó."""
    with _khoa_tep:
        het = _doc_het()
        k = {} if xoa else {c: v for c, v in {**(het.get(loai) or {}), **moi}.items() if v is not None}
        het[loai] = k
        os.makedirs(os.path.dirname(_tep()), exist_ok=True)
        with open(_tep() + '.tam', 'w', encoding='utf-8') as f:
            json.dump(het, f, ensure_ascii=False)
        for lan in range(20):
            try:
                os.replace(_tep() + '.tam', _tep())
                break
            except PermissionError:  # Windows: luồng khác đang đọc tệp này
                if lan == 19:
                    raise
                time.sleep(.02)
    return k


def _tt(loai):
    """Cho giao diện. Không gửi link, không gửi khóa."""
    k = _doc(loai)
    return {'da_noi': bool(k.get('link')), 'kieu': k.get('kieu', ''), 'ten': k.get('ten', ''), 'bat': k.get('bat', ''), 'kiem_luc': k.get('kiem_luc') or '',
            'doi_luc': k.get('doi_luc') or '', 'loi': k.get('loi') or '', 'muc': k.get('muc') or []}


# ---------- Lấy và nạp ----------
def dang_ky(loai, quyen, doc, xem, nap, tab=None, quyen_lich=None):
    """quyen_lich: quyền cần để lưu kết nối, đặt lịch (trống = như quyen). tab: tên các tab mà Apps Script được gửi."""
    NGUON[loai] = SimpleNamespace(quyen=quyen, quyen_lich=quyen_lich or quyen, doc=doc, xem=xem, nap=nap, tab=tab)


@contextmanager
def _mot_lan():
    if not _dang.acquire(blocking=False):
        raise Loi('CRM đang lấy từ Sheet rồi, chờ một chút rồi thử lại')
    try:
        yield
    finally:
        _dang.release()


@contextmanager
def viet():
    """Một lô ghi. Giữa hai lô nhả khóa để người khác lưu được việc của họ."""
    with LOCK:
        db = core.db()
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
    time.sleep(.01)


def _nap(n, loai, k, user, dl):
    """Ghi vào CRM. Trả các mục để lưu vào trạng thái."""
    muc, the = n.nap(viet, user, dl, k)
    nay = bay_gio()
    kq = dict(the=the, kiem_luc=nay, loi='. '.join(m['loi'] for m in muc if m.get('loi')))
    if not k.get('muc') or any(m.get('moi') or m.get('doi') for m in muc):
        kq.update(doi_luc=nay, muc=muc)
    return muc, kq


def tu_lay(loai):
    """Một lượt tự lấy của luồng nền. Lỗi thì ghi lại để hiện trên màn, lần sau thử tiếp."""
    n, k = NGUON[loai], _doc(loai)
    if not _dang.acquire(blocking=False):
        return
    try:
        user = None
        if k.get('nguoi'):
            with core.doc() as db:
                user = one(db.execute('SELECT * FROM users WHERE id=? AND active=1', (k['nguoi'],)))
                if user:
                    # Ai sửa được Sheet cũng gõ được chữ "Đã duyệt": lấy tự động thì bài chỉ tới Chờ duyệt, duyệt phải do người bấm
                    user['quyen'] = quyen.cua(db, user['role']) - {'mkt_duyet'}
            if not user or not quyen.co(user, n.quyen_lich):
                raise Loi('Người bật tự lấy không còn quyền này. Quản lý bấm chọn lại lịch tự lấy')
        nguon, ten, _ = _tai_thu_khoa(k['kieu'], k['link'], [k.get('khoa')])
        kq = _nap(n, loai, k, user, n.doc(nguon))[1]
        if _doc(loai).get('link') == k['link']:  # trong lúc lấy có người đổi hoặc ngắt Sheet thì thôi
            _ghi(loai, ten=ten, **kq)
    except Exception as e:
        if not isinstance(e, Loi):
            logging.exception('Tự lấy từ Google Sheet')
        if _doc(loai).get('link') == k['link']:
            _ghi(loai, kiem_luc=bay_gio(), loi=e.msg if isinstance(e, Loi) else 'CRM gặp lỗi khi đọc Sheet này')
    finally:
        _dang.release()


def _khoa_thu(k, link):
    """Khóa đang dùng chỉ gửi tới đúng link đã nối. Link khác, kể cả do người có quyền nhập dán vào, chỉ thử khóa mới."""
    return [k.get('khoa_moi'), *([k.get('khoa')] if link == k.get('link') else [])]


def den_luot(k, nay=None):
    if not k.get('link') or not k.get('bat') or not k.get('kiem_luc'):
        return bool(k.get('link') and k.get('bat'))
    nay, kiem = nay or dt.datetime.now(), dt.datetime.fromisoformat(k['kiem_luc'])
    qua = (nay - kiem).total_seconds()
    if qua < 0:  # đồng hồ máy bị chỉnh lùi
        return True
    if k['bat'] == 'gio':
        return qua >= (900 if k.get('loi') else 3600)
    return qua >= 3600 if k.get('loi') else kiem.date() < nay.date() and nay.hour >= 5


def _vong_lap():
    while True:
        time.sleep(NHIP)
        for loai in list(NGUON):  # bản sao: lúc khởi động các tệp khác còn đang khai thêm nguồn
            try:
                if den_luot(_doc(loai)):
                    tu_lay(loai)
            except Exception:
                logging.exception('Lịch tự lấy Google Sheet')


# Chỉ máy chủ thật mới tự lấy; bài kiểm và lệnh lẻ nạp tệp này thì không
if os.path.basename(getattr(sys.modules.get('__main__'), '__file__', None) or '') == 'server.py':
    threading.Thread(target=_vong_lap, daemon=True, name='google-sheet').start()


# ---------- API ----------
def _nguon(x, lich=False):
    loai = chuoi((x.body or x.q).get('loai'), 20)
    n = NGUON.get(loai)
    if not n:
        raise Loi('Chưa rõ nạp vào đâu')
    if not x.co(n.quyen_lich if lich else n.quyen):
        raise Loi(KHONG_QUYEN, 403)
    return loai, n


def _lich(x):
    b = x.body.get('bat')
    if not isinstance(b, str) or b not in LICH:
        raise Loi('Chọn lịch tự lấy')
    return b


@route('GET', '/api/nhap_sheet')
def trang_thai(x):
    return _tt(_nguon(x)[0])


@route('POST', '/api/nhap_sheet/ma')
def ma(x):
    """Đoạn mã với khóa mới. Khóa đã dùng thì không bao giờ gửi lại; khóa mới chỉ thay khi link mới chạy được."""
    loai, n = _nguon(x, lich=True)
    k = _doc(loai)
    khoa = k.get('khoa_moi') or _ghi(loai, khoa_moi=secrets.token_urlsafe(32))['khoa_moi']
    return {'ma': MA % (re.sub(r'\s+', ' ', du_an.TEN), khoa, json.dumps(n.tab, ensure_ascii=False))}


@route('POST', '/api/nhap_sheet/xem')
def xem(x):
    loai, n = _nguon(x)
    kieu, link = doc_link(x.body.get('link'))
    k = _doc(loai)
    with ngoai_khoa(), _mot_lan():
        nguon, ten, khoa = _tai_thu_khoa(kieu, link, _khoa_thu(k, link))
        dl = n.doc(nguon)
        with core.doc() as db:
            kq = n.xem(db, x.user, dl, k)
        _san[loai] = link, time.monotonic(), dl, ten, khoa
    return {**kq, 'ten': ten, 'kieu': kieu}


@route('POST', '/api/nhap_sheet/nap')
def nap(x):
    """Có link: nạp Sheet vừa xem trước rồi lưu kết nối (mot_lan thì không lưu). Không có link: lấy mới ngay từ Sheet đã nối."""
    loai, n = _nguon(x)
    k, moi = _doc(loai), bool(x.body.get('link'))
    luu = moi and not x.body.get('mot_lan')
    if luu:
        _nguon(x, lich=True)
        bat = _lich(x)
    if moi:
        kieu, link = doc_link(x.body['link'])
        tuy = x.body.get('tuy') if isinstance(x.body.get('tuy'), dict) else {}
        kk = {**k, 'tuy': tuy}
        if link != k.get('link'):
            kk.pop('muc', None)
    elif k.get('link'):
        kieu, link, kk = k['kieu'], k['link'], k
    else:
        raise Loi('Chưa nối Sheet nào. Dán link rồi bấm Kiểm tra và nạp')
    with ngoai_khoa(), _mot_lan():
        try:
            s = _san.pop(loai, None)
            if moi and s and s[0] == link and time.monotonic() - s[1] < 600:
                _, _, dl, ten, khoa = s
            else:
                nguon, ten, khoa = _tai_thu_khoa(kieu, link, _khoa_thu(k, link) if moi else [k.get('khoa')])
                dl = n.doc(nguon)
            muc, kq = _nap(n, loai, kk, x.user, dl)
        except Loi as e:
            if not moi:
                _ghi(loai, kiem_luc=bay_gio(), loi=e.msg)
            raise
        if luu:
            _ghi(loai, kieu=kieu, link=link, khoa=khoa, khoa_moi=None, ten=ten, bat=bat, tuy=tuy, nguoi=x.user['id'], **{'muc': muc, 'doi_luc': kq['kiem_luc'], **kq})
        elif not moi:
            _ghi(loai, ten=ten, **kq)
    if luu:
        nhat_ky(x.db, x.user['id'], 'Nối Google Sheet', f"{ten}. Tự lấy: {LICH[bat].lower()}")
    return {**_tt(loai), 'vua_nap': muc}


@route('POST', '/api/nhap_sheet/lich')
def lich(x):
    loai, _ = _nguon(x, lich=True)
    bat = _lich(x)
    if not _doc(loai).get('link'):
        raise Loi('Chưa nối Sheet nào')
    _ghi(loai, bat=bat, nguoi=x.user['id'])
    nhat_ky(x.db, x.user['id'], 'Đổi lịch tự lấy Google Sheet', LICH[bat])
    return _tt(loai)


@route('POST', '/api/nhap_sheet/ngat')
def ngat(x):
    loai, _ = _nguon(x, lich=True)
    _ghi(loai, xoa=True)
    _san.pop(loai, None)
    nhat_ky(x.db, x.user['id'], 'Ngắt Google Sheet')
    return _tt(loai)
