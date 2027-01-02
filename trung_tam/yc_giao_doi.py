"""Giao việc đã duyệt cho đội: gọi đường API của một lịch chạy trên claude.ai để mở ngay một phiên Claude Code trên cloud. Chủ dự án duyệt 29/12/2026.

Gửi ra ngoài CHỈ mã YC. Phiên kia tự đọc câu và ảnh qua khóa đọc yêu cầu (yc_tu_xa.py), nên khóa đó hết hạn thì không giao.
Địa chỉ gọi và khóa do người giao việc dán ở màn, nằm riêng ở du-lieu/trung-tam/bi-mat-giao-doi.json (chỉ tài khoản chạy phần mềm đọc được), không vào CSDL, không trả ra màn, không ghi nhật ký. Chưa dán thì phần này tắt.
Claude không có mã chống gửi trùng: mỗi lần gọi được là một phiên mới. Vì vậy việc đang gọi, hoặc gọi mà chưa rõ kết quả, thì giữ chỗ và không gọi lại.
giao() là cửa duy nhất mở phiên: màn (bấm tay) và phần tự giao (yc_tu_giao.py) đều đi qua đó, hỏng thì ném LoiGiao có loại rõ ràng."""
import datetime as dt
import http.client
import json
import logging
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from . import goi_thue, kho_sao, khoa_noi_dung, nen, so_yeu_cau as S, yc_duyet as Y, yc_ls_ghi as G, yc_phien_mo, yc_quyet as Q, yc_tl_ghi, yc_tu_xa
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
CHUA_RO = 'Chưa biết Claude đã mở phiên chưa. Việc vẫn ở ngăn cũ. Mở claude.ai/code xem đã có phiên mới chưa, chưa có thì 5 phút nữa giao lại'

CHUA_GHI = 'Đã mở phiên nhưng CRM đang bận nên chưa ghi lại được. Đừng giao lần nữa. Phiên vừa mở: '

DAU = 'yc_giao_dau'  # bảng rieng: {số việc: {doi, luc}}, ghi TRƯỚC khi gọi, chỉ gỡ khi chắc chắn mở được hoặc chắc chắn chưa mở


class LoiGiao(Loi):
    """Lỗi khi mở phiên. loai: het_luot (gói Claude hết lượt), khoa_hong (khóa, địa chỉ hoặc lịch hỏng, cần người sửa), tam (chắc chắn chưa mở, lát nữa thử lại được), chua_ro (có thể đã mở, không được gọi lại)."""
    def __init__(self, msg, loai, code=400):
        super().__init__(msg, code)
        self.loai = loai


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


def _het_luot(ma, than):
    return ma == 402 or ma == 429 and bool(re.search(rb'usage|credit|quota', than, re.I))


def _cau_loi(ma, than, cho):
    """Câu cho người dùng. Không chép lời của Claude: chỉ dò xem có nhắc tới lượt dùng của gói không."""
    if ma == 401:
        return 'Claude không nhận khóa này. Khóa sai hoặc đã đổi. Tạo khóa mới ở claude.ai/code/routines rồi dán lại'
    if ma == 403:
        return 'Tài khoản Claude của lịch này không được phép mở phiên kiểu này. Kiểm tra gói Claude đang dùng'
    if ma == 404:
        return 'Không còn lịch này trên Claude. Chép lại địa chỉ gọi ở claude.ai/code/routines'
    if _het_luot(ma, than):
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
    """Mở một phiên, trả link phiên. LoiGiao: chắc chắn chưa mở. ChuaRo: có thể đã mở. Không câu nào chứa khóa hay địa chỉ gọi."""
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
        if ma in (408, 500, 502, 504, 520, 524):  # máy đứng giữa trả lời thay: lệnh có thể đã tới nơi
            raise ChuaRo('Claude báo lỗi mã 500' if ma == 500 else f'Máy chủ trung gian báo mã {ma}') from None
        raise LoiGiao(cau, 'het_luot' if _het_luot(e.code, than) else 'tam' if ma == 429 or ma >= 500 else 'khoa_hong') from None
    except urllib.error.URLError as e:  # chưa gửi xong lệnh
        raise LoiGiao('Máy chủ CRM chưa nối được tới Claude. Kiểm tra mạng của máy chủ rồi giao lại' if not isinstance(e.reason, TimeoutError) else 'Claude chưa trả lời, mạng đang chậm. Vài phút nữa giao lại', 'tam') from None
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
            raise Loi(cau, 409) if cau == DANG else LoiGiao(cau, 'chua_ro', MA_CHUA_RO)
        _luot[:] = [t for t in _luot if t > nay - 3600]
        if len(_luot) >= MOI_GIO:
            raise LoiGiao(f'Đã giao {MOI_GIO} lần trong một giờ, bằng trần của Claude. Chờ thêm rồi giao tiếp', 'tam', 429)
        _giu.update(dict.fromkeys(ids, (nay + GIU, DANG)))


def _tha(ids):
    with _khoa:
        for i in ids:
            _giu.pop(i, None)


def _dau():
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (DAU,)).fetchone()
    return json.loads(r[0]) if r else {}


def treo():
    """{số việc: lúc gọi} của các việc đã gọi mà chưa rõ có phiên chưa, còn nguyên cả khi CRM mở lại. Người duyệt đổi ngăn việc đó thì tính là đã quyết lại."""
    d = _dau()
    con = rows(nen.db().execute("SELECT id,doi FROM yc_muc WHERE tt IN('hang','gui') AND phien='' AND id IN(SELECT value FROM json_each(?))", (json.dumps([int(i) for i in d]),))) if d else []
    return {r['id']: d[str(r['id'])]['luc'] for r in con if d[str(r['id'])]['doi'] == r['doi']}


def _dat_dau(c, them, bo=(), lai=None):
    """Ghi lại dấu trong lần ghi đang mở: giữ mọi dấu chưa rõ, kể cả của việc đã rút về, để máy không tự giao lần hai, thêm việc sắp gọi, gỡ việc đã rõ. lai: dấu cũ trả về khi lần gọi này chắc chắn chưa mở phiên."""
    cu, moc = _dau(), (dt.datetime.now() - dt.timedelta(hours=yc_phien_mo.HAN)).isoformat(timespec='seconds')
    con = {r['id'] for r in c.execute("SELECT id FROM yc_muc WHERE tt<>'xoa' AND id IN(SELECT value FROM json_each(?))", (json.dumps([int(i) for i in cu]),))}
    moi = {i: v for i, v in cu.items() if (int(i) in con or v['luc'] >= moc) and int(i) not in bo} | (lai or {}) | {str(r['id']): {'doi': r['doi'], 'luc': bay_gio()} for r in them}
    c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (DAU, json.dumps(moi)))


def _go_dau(ids, lai):
    try:
        with ghi() as c:
            _dat_dau(c, (), ids, lai)
    except sqlite3.Error:  # dấu còn lại thì chỉ là không tự giao, không mở thừa phiên
        logging.warning('Chưa gỡ được dấu đang giao', exc_info=True)


def dang_giao(ids):
    """Những việc đang được giữ chỗ: đang mở phiên, hoặc chưa rõ đã mở chưa."""
    with _khoa:
        return {i for i in ids if i in _giu and _giu[i][0] > time.monotonic()}


def _viec(ids):
    yc_tl_ghi.chan(ids)
    ds, xong = Y._cac_muc(nen.db(), ids), Y._da_xong()
    if da := [Y.ma(r['id']) for r in ds if r['phien'] or r['id'] in xong]:
        raise Loi(f"{', '.join(da[:5])}: đã giao hoặc đã xong. Tải lại trang", 409)
    if any(r['tt'] not in ('hang', 'gui') for r in ds):  # 'gui' mà chưa có phiên: mới chép lệnh, chưa ai nhận
        raise Loi('Có việc chưa duyệt. Duyệt trước rồi mới giao đội')
    return ds


def _cung_nhom(ids):
    """ids cộng các việc cùng nhóm: câu đội hỏi và các YC mà câu đó hỏi là một việc (yc_quyet.cung_viec)."""
    cung = Q.cung_viec()
    cau = {r['khoa']: r['id'] for r in nen.db().execute('SELECT id,khoa FROM yc_muc WHERE khoa IN(SELECT value FROM json_each(?))', (json.dumps(list(cung)),))}
    return set(ids).union(*(n for k, v in cung.items() if (n := v | ({cau[k]} if k in cau else set())) & set(ids)))


def _con_chay(ids):
    """Phiên cũ của các việc này, hoặc của việc cùng nhóm, còn đang giữ chỗ: nói rõ, kèm link, để người giao xem rồi mới quyết. Đã giao rồi rút về thì vẫn là cùng một việc.
    Việc cùng nhóm đã gọi mà chưa rõ kết quả cũng nói; chính việc đang giao mà chưa rõ thì giao() đã có luật riêng."""
    from . import yc_phien_song  # tệp đó đọc lại tệp này
    nhom = _cung_nhom(ids)
    for (phien, luc), ds in yc_phien_song.tim()[0].items():
        treo_ = phien == 'treo'
        if co := [r['id'] for r in ds if r['id'] in nhom and not (treo_ and r['id'] in ids)]:
            kem = '' if set(co) & set(ids) else ', cùng một việc với mục đang giao'
            raise Loi(f"{', '.join(map(Y.ma, co[:5]))}{kem}: phiên giao lúc {luc[11:16]} ngày {luc[8:10]}/{luc[5:7]} {'chưa rõ đã mở chưa' if treo_ else 'chưa báo xong'}. Mở phiên đó xem trước: {CHUNG if treo_ else phien}", 409)


def giao(uid, ids, may=False, xem_lai=None, xac_nhan=False):
    """Mở một phiên cho các việc này (danh sách số, không phải mã YC). Được thì chuyển sang Đã giao đội kèm link phiên, không được thì việc ở nguyên ngăn. -> {so, phien}.
    Loi: chưa gọi Claude, vì việc chưa giao được hoặc đang có người giao. LoiGiao: xem .loai. may: phần tự giao gọi, nhật ký ghi rõ. xem_lai: phần tự giao kiểm lại trần ngay trong lần ghi đặt dấu, không đạt thì ném Loi. xac_nhan: người giao đã biết phiên cũ còn chạy mà vẫn muốn mở phiên mới."""
    from .kd_tu_giao import DAU as TU_TAO
    d = _doc()
    if not d:
        raise LoiGiao('Chưa nối với Claude. Dán địa chỉ gọi và khóa ở Duyệt việc trước', 'khoa_hong', 409)
    if not doc_duoc():
        raise LoiGiao('Chưa có khóa đọc yêu cầu còn hạn nên đội không đọc được việc. Tạo khóa ở Duyệt việc trước', 'khoa_hong', 409)
    _giu_cho(ids)
    moi, truoc = None, _dau()  # moi: các việc vừa đặt dấu ở lượt này. truoc: dấu có từ trước
    try:
        moc = (dt.datetime.now() - dt.timedelta(seconds=GIU)).isoformat(timespec='seconds')
        with ghi() as c:  # xem ngăn và đặt dấu trong một lần ghi: lúc đổi bản có hai tiến trình cùng chạy
            ds, cu = _viec(ids), treo()
            if may and any(r['tt'] != 'hang' or r['id'] in cu for r in ds):  # vừa chép lệnh, hoặc từng gọi mà chưa rõ: để người quyết
                raise Loi('Việc vừa đổi, máy không tự giao', 409)
            tu = [Y.ma(r['id']) for r in ds if r.get('khoa', '').startswith(TU_TAO + '#')]
            if tu and len(tu) < len(ds):  # chung phiên là chung nhánh: việc đã duyệt bị giữ theo, hoặc việc chưa ai đọc lọt lên bản
                raise Loi(f"{', '.join(tu[:5])} do CRM tự tạo nên phải giao riêng. Tick riêng việc đó, hoặc chỉ tick các việc còn lại")
            if not xac_nhan:
                _con_chay(ids)
            if xem_lai:
                xem_lai()
            if any(cu.get(i, '') > moc for i in ids):  # CRM vừa mở lại nên bộ nhớ không còn giữ chỗ
                raise LoiGiao(CHUA_RO, 'chua_ro', MA_CHUA_RO)
            _dat_dau(c, ds)
        moi = [i for i in ids if i not in cu]
        with _khoa:
            _luot.append(time.monotonic())
        nen.nha()  # không giữ kết nối dữ liệu trong lúc chờ mạng
        phien = _goi(d, ', '.join(Y.ma(r['id']) for r in ds))
    except ChuaRo as e:
        cau = f'{e}. {CHUA_RO}'
        with _khoa:
            _giu.update(dict.fromkeys(ids, (time.monotonic() + GIU, cau)))
        nhat_ky(uid, 'Sổ yêu cầu', f"Giao đội chưa rõ kết quả ({e}): {', '.join(map(Y.ma, ids))}")
        raise LoiGiao(cau, 'chua_ro', MA_CHUA_RO) from None
    except BaseException as e:
        _tha(ids)
        if moi and isinstance(e, Loi):  # chắc chắn chưa mở. Lỗi khác, hay việc treo từ trước, thì để dấu lại
            _go_dau(moi, {i: v for i, v in truoc.items() if int(i) in moi})
        raise
    # Từ đây phiên đã mở. Ghi hỏng thì vẫn còn giữ chỗ nên không gọi thêm phiên nữa
    try:
        _ghi_giao(uid, ids, ds, phien, may)
    except sqlite3.Error:  # khóa ghi quá lâu: vẫn đưa link để người giao không mở thêm phiên
        with _khoa:
            _giu.update(dict.fromkeys(ids, (time.monotonic() + GIU, CHUA_GHI + phien)))
        raise LoiGiao(CHUA_GHI + phien, 'chua_ro', MA_CHUA_RO) from None
    _tha(ids)
    yc_tl_ghi.ghi_dau()  # khôi phục bản sao lưu ngay sau đó thì vẫn nhận ra là thiếu lần giao này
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


def hoi_lai(ids):
    """Màn gửi lệnh giao mà mất câu trả lời thì hỏi lại ở đây, không gọi Claude. -> {kq, so, phien}. kq: da_giao | dang (đang chờ Claude trả lời) | chua_ro | chua (chưa giao: lệnh chưa tới, hoặc chắc chắn không mở được phiên)."""
    nay = time.monotonic()
    with _khoa:  # xem chỗ giữ trước, ngăn sau: giao() ghi ngăn rồi mới thả chỗ nên không có lúc nào lọt giữa
        cau = [_giu[i][1] for i in ids if i in _giu and _giu[i][0] > nay]
    if DANG in cau:
        return {'kq': 'dang', 'so': 0, 'phien': ''}
    if link := next((c.removeprefix(CHUA_GHI) for c in cau if c.startswith(CHUA_GHI)), ''):
        return {'kq': 'chua_ro', 'so': 0, 'phien': link}
    co = [r[0] for r in nen.db().execute("SELECT phien FROM yc_muc WHERE phien<>'' AND id IN(SELECT value FROM json_each(?))", (json.dumps(ids),))]
    if co:
        return {'kq': 'da_giao', 'so': len(co), 'phien': co[0]}
    return {'kq': 'chua_ro' if cau or set(treo()) & set(ids) else 'chua', 'so': 0, 'phien': ''}


def _ghi_giao(uid, ids, ds, phien, may=False):
    luc, so = bay_gio(), json.dumps(ids)
    with ghi() as c:
        yc_phien_mo.them(phien, luc, ds)  # phiên đã mở thật, dù việc vừa bị đổi ngăn
        con = rows(c.execute("SELECT id,khoa,nguon,tt FROM yc_muc WHERE tt IN('hang','gui') AND phien='' AND id IN(SELECT value FROM json_each(?))", (so,)))  # đổi ngăn trong lúc gọi thì theo người vừa đổi
        c.execute("UPDATE yc_muc SET tt='gui',gui=?,phien=?,theo=?,nhan='' WHERE tt IN('hang','gui') AND phien='' AND id IN(SELECT value FROM json_each(?))", (luc, phien, phien, so))
        G.ghi_doi(c, con, 'gui', uid, luc)
        _dat_dau(c, (), ids)
        nhat_ky(uid, 'Sổ yêu cầu', ('Tự giao đội' if may else 'Giao đội') + ' trên cloud: ' + ', '.join(Y.ma(r['id']) for r in ds))


# ---------- Đường gọi ----------
def _quyen(x):
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)
    if not S.duoc_xem(x.user):
        raise Loi('Phần này chỉ dành cho người giao việc cho Claude', 403)


@route('GET', '/tt/api/so-yeu-cau/giao-doi', vai=('chu',))
def xem(x):
    """-> {noi: đã dán khóa, doc: khóa đọc yêu cầu còn hạn, luc, duoi: 4 chữ cuối của mã lịch, chan: lần gần nhất đội bị từ chối khi đọc việc, null là không vướng}. Không bao giờ trả khóa. ?ids=1,2 -> {kq, so, phien} của lần giao các việc đó, xem hoi_lai."""
    _quyen(x)
    if 'ids' in x.q:
        so = x.q['ids'].split(',')
        return hoi_lai(Y.cac_ma([int(i) if re.fullmatch(r'[0-9]{1,15}', i) else 0 for i in so], Y.MOI_LAN))
    return tinh_trang()


@route('POST', '/tt/api/so-yeu-cau/giao-doi', vai=('chu',))
def lam(x):
    """{viec:'giao', ids, xac_nhan?: true khi vẫn giao dù phiên cũ còn chạy, không có thì 409 kèm link phiên cũ} hoặc {viec:'da_giao', ids} -> {so, phien}, chưa rõ đã giao chưa thì lỗi 424; {viec:'luu', dia_chi, khoa, mat_khau}, {viec:'bo', mat_khau} -> như GET."""
    _quyen(x)
    b, viec = x.body, x.body.get('viec')
    if viec in ('giao', 'da_giao'):
        ids = Y.cac_ma(b.get('ids'), Y.MOI_LAN)
        return giao(x.user['id'], ids, xac_nhan=b.get('xac_nhan') is True) if viec == 'giao' else da_giao(x.user['id'], ids)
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
