"""Giao việc đã duyệt cho đội: gọi đường API của một lịch chạy trên claude.ai để mở ngay một phiên Claude Code trên cloud. Chủ dự án duyệt 29/12/2026.

Gửi ra ngoài CHỈ mã YC. Phiên kia tự đọc câu và ảnh qua khóa đọc yêu cầu (yc_tu_xa.py), nên khóa đó hết hạn thì không giao.
Địa chỉ gọi và khóa do người giao việc dán ở màn, nằm riêng ở du-lieu/trung-tam/bi-mat-giao-doi.json (chỉ tài khoản chạy phần mềm đọc được), không vào CSDL, không trả ra màn, không ghi nhật ký. Chưa dán thì phần này tắt.
Claude không có mã chống gửi trùng: mỗi lần gọi được là một phiên mới. Vì vậy việc đang gọi, hoặc gọi mà chưa rõ kết quả, thì giữ chỗ và không gọi lại."""
import http.client
import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from . import goi_thue, kho_sao, khoa_noi_dung, nen, so_yeu_cau as S, yc_duyet as Y, yc_ls_ghi as G, yc_tu_xa
from .len_ban import dung_mk
from .nen import Loi, bay_gio, ghi, nhat_ky, route, rows
from .xem_tu_xa import con_han

MAY = 'https://api.anthropic.com'
_DIA_CHI = re.compile(re.escape(MAY) + r'(/v1/claude_code/routines/trig_[A-Za-z0-9]{6,64}/fire)')
_KHOA = re.compile(r'sk-ant-[A-Za-z0-9_-]{10,400}')
_PHIEN = re.compile(r'(?:session|cse)_([A-Za-z0-9]{6,80})')  # Claude dùng cả hai đầu mã cho cùng một phiên, link luôn là session_
CHUNG = 'https://claude.ai/code'  # phiên chắc chắn đã mở nhưng không biết mã: dẫn tới danh sách phiên
MA_CHUA_RO = 424      # màn dựa vào mã này để hiện hộp vàng "chưa rõ", khác lỗi chắc chắn chưa giao
CHO, LON = 45, 65536  # giây chờ mỗi chặng (mở phiên có lúc lâu hơn 20 giây; màn chờ 60 giây); số byte trả lời tối đa
MOI_GIO = 30          # trần của Claude cho một lịch
GIU = 300             # giây giữ chỗ việc chưa rõ đã giao được chưa
_khoa, _giu, _luot = threading.Lock(), {}, []  # _giu: {số việc: (hết giữ lúc, câu báo)}
DANG = 'Việc này đang được giao, chờ một chút'
CHUA_RO = 'Chưa biết Claude đã mở phiên chưa. Việc vẫn ở Chờ đội nhận. Mở claude.ai/code xem đã có phiên mới chưa, chưa có thì 5 phút nữa giao lại'

CHUA_GHI = 'Đội đã nhận việc nhưng CRM đang bận nên chưa ghi lại được. Đừng giao lần nữa. Phiên đang làm: '


class ChuaRo(Exception):
    """Lệnh đã đi nhưng không biết Claude đã mở phiên chưa. Lời kèm theo nói vì sao, hiện cho người giao: không chép lời của Claude, khóa hay địa chỉ gọi."""


# ---------- Địa chỉ và khóa ----------
def _tep():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'bi-mat-giao-doi.json')


def _doc():
    """{dia_chi, khoa, luc}, hoặc {} khi chưa dán hay tệp hỏng. Kiểm lại địa chỉ mỗi lần đọc: tệp bị sửa tay cũng không gửi khóa đi nơi khác."""
    d = kho_sao.doc(_tep())
    return d if isinstance(d, dict) and _DIA_CHI.fullmatch(str(d.get('dia_chi'))) and _KHOA.fullmatch(str(d.get('khoa'))) else {}


def doc_duoc():
    """Khóa đọc yêu cầu còn hạn: đội mới đọc được việc."""
    return con_han(yc_tu_xa.DOC.doc())


def tinh_trang():
    d = _doc()
    return {'noi': bool(d), 'doc': doc_duoc(), 'luc': d.get('luc', ''), 'duoi': d['dia_chi'].removesuffix('/fire')[-4:] if d else '',
            'chan': khoa_noi_dung.cua(yc_tu_xa.DOC.o)['vuong']}


def luu(uid, dia_chi, khoa):
    kho_sao.ghi(_tep(), {'dia_chi': dia_chi, 'khoa': khoa, 'luc': bay_gio()})
    nhat_ky(uid, 'Sổ yêu cầu', 'Nối lịch chạy của Claude để giao việc cho đội')


def bo(uid):
    if os.path.exists(_tep()):
        os.remove(_tep())
    nhat_ky(uid, 'Sổ yêu cầu', 'Bỏ khóa giao việc cho đội')


# ---------- Gọi Claude ----------
class _KhongChuyenHuong(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None  # đi theo là đưa khóa cho máy khác


def _goc():
    """Máy chạy bài kiểm chỉ gọi về chính nó, không bao giờ gọi Claude thật: khai sai nơi giả thì gọi vào cổng không ai nghe."""
    if os.environ.get('HP_NS_KIEM') != '1':
        return MAY
    g = os.environ.get('HP_GIAO_DOI_GOC', '')
    return g if re.fullmatch(r'http://127\.0\.0\.1:\d{1,5}', g) else 'http://127.0.0.1:1'


def _cau_loi(ma, than, cho):
    """Câu cho người dùng. Không chép lời của Claude: chỉ dò xem có nhắc tới lượt dùng của gói không."""
    if ma == 401:
        return 'Claude không nhận khóa này. Khóa sai hoặc đã đổi. Tạo khóa mới ở claude.ai/code/routines rồi dán lại'
    if ma == 403:
        return 'Tài khoản Claude của lịch này không được phép mở phiên kiểu này. Kiểm tra gói Claude đang dùng'
    if ma == 404:
        return 'Không còn lịch này trên Claude. Chép lại địa chỉ gọi ở claude.ai/code/routines'
    if ma == 402 or ma == 429 and re.search(rb'usage|credit|quota', than, re.I):
        return 'Gói Claude đã hết lượt dùng. Xem ở claude.ai/settings/usage, chờ tới kỳ mới rồi giao lại'
    if ma == 429:
        lau = f'Khoảng {max(1, -(-int(cho) // 60))} phút nữa' if re.fullmatch(r'\d{1,6}', cho or '') else 'Chờ tới giờ sau'
        return f'Claude báo quá số lượt mở phiên trong giờ này. {lau} giao lại'
    if ma >= 500:
        return 'Claude đang gặp sự cố, chưa mở được phiên. Vài phút nữa giao lại'
    if 300 <= ma < 400:
        return 'Claude dẫn sang địa chỉ lạ nên CRM đã dừng để giữ an toàn cho khóa'
    return 'Claude chưa nhận lệnh. Lịch có thể đang tạm dừng, mở claude.ai/code/routines để bật lại'


def _goi(d, chu):
    """Mở một phiên, trả link phiên. Loi: chắc chắn chưa mở. ChuaRo: có thể đã mở. Không câu nào chứa khóa hay địa chỉ gọi."""
    goc = _goc()
    y = urllib.request.Request(goc + _DIA_CHI.fullmatch(d['dia_chi'])[1], json.dumps({'text': chu}).encode(), {'Content-Type': 'application/json', 'User-Agent': 'CRM', 'anthropic-version': '2023-06-01', 'anthropic-beta': 'experimental-cc-routine-2026-04-01'}, method='POST')
    y.add_unredirected_header('Authorization', 'Bearer ' + d['khoa'])
    mo = urllib.request.build_opener(_KhongChuyenHuong, *([urllib.request.ProxyHandler({})] if goc != MAY else []))
    than, het = b'', time.monotonic() + CHO + 10
    try:
        with mo.open(y, timeout=CHO) as r:
            while (b := r.read1(8192)) and len(than) <= LON:
                than += b
                if time.monotonic() > het:
                    raise ChuaRo('Claude trả lời quá chậm')
    except urllib.error.HTTPError as e:
        try:
            than = e.read(LON)
        except (OSError, http.client.HTTPException):
            pass
        cau, ma = _cau_loi(e.code, than, e.headers.get('Retry-After')), e.code
        e.close()
        if ma in (408, 502, 504, 520, 524):  # máy đứng giữa trả lời thay: lệnh có thể đã tới nơi
            raise ChuaRo(f'Máy chủ trung gian báo mã {ma}') from None
        raise Loi(cau) from None
    except urllib.error.URLError as e:  # chưa gửi xong lệnh
        raise Loi('Máy chủ CRM chưa nối được tới Claude. Kiểm tra mạng của máy chủ rồi giao lại' if not isinstance(e.reason, TimeoutError) else 'Claude chưa trả lời, mạng đang chậm. Vài phút nữa giao lại') from None
    except TimeoutError:
        raise ChuaRo(f'Claude không trả lời trong {CHO} giây') from None
    except (OSError, http.client.HTTPException):
        raise ChuaRo('Mạng đứt giữa chừng') from None
    try:
        kq = json.loads(than)
        ma, link, dung = str(kq.get('claude_code_session_id')), str(kq.get('claude_code_session_url')), kq.get('type') == 'routine_fire'
    except (ValueError, AttributeError, RecursionError):
        raise ChuaRo('Câu trả lời của Claude không đọc được') from None
    if m := _PHIEN.fullmatch(ma) or _PHIEN.fullmatch(link.removeprefix(CHUNG + '/')):
        return f'{CHUNG}/session_{m[1]}'  # tự ghép từ mã, không dùng link lạ
    if dung:  # Claude xác nhận đã chạy, chỉ là mã phiên đổi dạng: không được coi là chưa giao, kẻo giao lần hai
        return CHUNG
    raise ChuaRo('Claude trả lời mà không kèm mã phiên')


# ---------- Giao ----------
def _giu_cho(ids):
    """Giữ chỗ trước khi xem ngăn, để hai lần bấm cùng lúc chỉ một lần gọi."""
    nay = time.monotonic()
    with _khoa:
        for i in [i for i, (het, _) in _giu.items() if het <= nay]:
            del _giu[i]
        if cau := next((_giu[i][1] for i in ids if i in _giu), ''):
            raise Loi(cau, 409 if cau == DANG else MA_CHUA_RO)
        _luot[:] = [t for t in _luot if t > nay - 3600]
        if len(_luot) >= MOI_GIO:
            raise Loi(f'Đã giao {MOI_GIO} lần trong một giờ, bằng trần của Claude. Chờ thêm rồi giao tiếp', 429)
        _giu.update(dict.fromkeys(ids, (nay + GIU, DANG)))


def _tha(ids):
    with _khoa:
        for i in ids:
            _giu.pop(i, None)


def _viec(ids):
    ds, xong = Y._cac_muc(nen.db(), ids), Y._da_xong()
    if da := [Y.ma(r['id']) for r in ds if r['tt'] == 'gui' or r['id'] in xong]:
        raise Loi(f"{', '.join(da[:5])}: đã giao hoặc đã xong. Tải lại trang", 409)
    if any(r['tt'] != 'hang' for r in ds):
        raise Loi('Có việc chưa duyệt. Duyệt trước rồi mới giao đội')
    return ds


def giao(uid, ids):
    """Mở một phiên cho các việc này. Được thì chuyển sang Đã giao đội kèm link phiên, không được thì việc ở nguyên ngăn. -> {so, phien}."""
    d = _doc()
    if not d:
        raise Loi('Chưa nối với Claude. Dán địa chỉ gọi và khóa ở Duyệt việc trước', 409)
    if not doc_duoc():
        raise Loi('Chưa có khóa đọc yêu cầu còn hạn nên đội không đọc được việc. Tạo khóa ở Duyệt việc trước', 409)
    _giu_cho(ids)
    try:
        ds = _viec(ids)
        with _khoa:
            _luot.append(time.monotonic())
        nen.nha()  # không giữ kết nối dữ liệu trong lúc chờ mạng
        phien = _goi(d, ', '.join(Y.ma(r['id']) for r in ds))
    except ChuaRo as e:
        cau = f'{e}. {CHUA_RO}'
        with _khoa:
            _giu.update(dict.fromkeys(ids, (time.monotonic() + GIU, cau)))
        nhat_ky(uid, 'Sổ yêu cầu', f"Giao đội chưa rõ kết quả ({e}): {', '.join(map(Y.ma, ids))}")
        raise Loi(cau, MA_CHUA_RO) from None
    except BaseException:
        _tha(ids)
        raise
    # Từ đây phiên đã mở. Ghi hỏng thì vẫn còn giữ chỗ nên không gọi thêm phiên nữa
    try:
        _ghi_giao(uid, ids, ds, phien)
    except sqlite3.Error:  # khóa ghi quá lâu: vẫn đưa link để người giao không mở thêm phiên
        with _khoa:
            _giu.update(dict.fromkeys(ids, (time.monotonic() + GIU, CHUA_GHI + phien)))
        raise Loi(CHUA_GHI + phien, MA_CHUA_RO) from None
    _tha(ids)
    return {'so': len(ds), 'phien': phien}


def da_giao(uid, ids):
    """Người giao đã thấy phiên trên Claude: ghi là đã giao, không gọi Claude. -> {so, phien}."""
    with _khoa:
        cau = [_giu[i][1] for i in ids if i in _giu]
    if DANG in cau:
        raise Loi(DANG, 409)
    phien = next((c.removeprefix(CHUA_GHI) for c in cau if c.startswith(CHUA_GHI)), CHUNG)
    ds = _viec(ids)
    _ghi_giao(uid, ids, ds, phien)
    _tha(ids)
    return {'so': len(ds), 'phien': phien}


def _ghi_giao(uid, ids, ds, phien):
    luc, so = bay_gio(), json.dumps(ids)
    with ghi() as c:
        con = rows(c.execute("SELECT id,khoa,nguon,tt FROM yc_muc WHERE tt='hang' AND id IN(SELECT value FROM json_each(?))", (so,)))  # đổi ngăn trong lúc gọi thì theo người vừa đổi
        c.execute("UPDATE yc_muc SET tt='gui',gui=?,phien=? WHERE tt='hang' AND id IN(SELECT value FROM json_each(?))", (luc, phien, so))
        G.ghi_doi(c, con, 'gui', uid, luc)
        nhat_ky(uid, 'Sổ yêu cầu', 'Giao đội trên cloud: ' + ', '.join(Y.ma(r['id']) for r in ds))


# ---------- Đường gọi ----------
def _quyen(x):
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)
    if not S.duoc_xem(x.user):
        raise Loi('Phần này chỉ dành cho người giao việc cho Claude', 403)


@route('GET', '/tt/api/so-yeu-cau/giao-doi', vai=('chu',))
def xem(x):
    """-> {noi: đã dán khóa, doc: khóa đọc yêu cầu còn hạn, luc, duoi: 4 chữ cuối của mã lịch, chan: lần gần nhất đội bị từ chối khi đọc việc, null là không vướng}. Không bao giờ trả khóa."""
    _quyen(x)
    return tinh_trang()


@route('POST', '/tt/api/so-yeu-cau/giao-doi', vai=('chu',))
def lam(x):
    """{viec:'giao', ids} hoặc {viec:'da_giao', ids} -> {so, phien}, chưa rõ đã giao chưa thì lỗi 424; {viec:'luu', dia_chi, khoa, mat_khau}, {viec:'bo', mat_khau} -> như GET."""
    _quyen(x)
    b, viec = x.body, x.body.get('viec')
    if viec in ('giao', 'da_giao'):
        return (giao if viec == 'giao' else da_giao)(x.user['id'], Y.cac_ma(b.get('ids'), Y.MOI_LAN))
    if viec not in ('luu', 'bo'):
        raise Loi('Việc cần làm chưa đúng')
    dia_chi, khoa = (v.strip() if isinstance(v, str) else '' for v in (b.get('dia_chi'), b.get('khoa')))
    if viec == 'luu' and not _DIA_CHI.fullmatch(dia_chi):
        raise Loi('Địa chỉ gọi chưa đúng. Chép nguyên dòng Fire URL ở claude.ai/code/routines')
    if viec == 'luu' and not _KHOA.fullmatch(khoa):
        raise Loi('Khóa chưa đúng. Bấm Generate token rồi chép trọn dòng, mở đầu bằng sk-ant-')
    if not dung_mk(x):
        raise Loi('Mật khẩu chưa đúng')
    luu(x.user['id'], dia_chi, khoa) if viec == 'luu' else bo(x.user['id'])
    return tinh_trang()
