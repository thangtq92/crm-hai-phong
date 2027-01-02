"""Khóa AI cho nhân sự AI trò chuyện: giữ khóa, trần tiền mỗi tháng, sổ tiền, và một lượt gọi Claude. Phần ghép câu hỏi, trả lời trong nhóm ở nv_ai_noi.py.

Khóa do người duyệt bản dán, nằm riêng ở du-lieu/trung-tam/bi-mat-ai.json (chỉ tài khoản chạy phần mềm đọc được): không vào CSDL, bản sao lưu, nhật ký, không trả ra màn.
Mặc định tắt. Chạy khi đủ ba điều: có khóa, đã bật, trần tháng lớn hơn 0. Bản cho khách thuê không có chức năng này.
Tiền tính bằng phần triệu USD, số nguyên. Giữ chỗ mức cao nhất trong một lần ghi TRƯỚC khi gọi nên nhiều câu cùng lúc không vượt trần; có số thật thì sửa lại, không rõ kết quả thì giữ nguyên mức cao."""
import datetime as dt
import http.client
import json
import math
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.request

from . import goi_thue, kho_sao, nen, nv_ai_hong, nv_ai_loc, thong_bao, yc_bao
from .len_ban import can_mk
from .nen import Loi, bay_gio, ghi, hom_nay, lui_ngay, nhat_ky, one, route

MAY = 'https://api.anthropic.com'
O, VIEC = 'ai_noi', 'AI trò chuyện'  # dòng trong bảng rieng; tên việc trong nhật ký
DANG_KHOA = re.compile(r'sk-ant-(?!admin)[A-Za-z0-9_-]{16,300}')
# (tên, giá vào, giá ra) USD mỗi triệu token, tức là phần triệu USD mỗi token. Đối chiếu trang giá của Claude ngày 01/01/2027. Haiku đắt gấp 5 khi lệnh quá 100.000 token, ở đây mỗi câu chỉ vài nghìn
MODEL = {'claude-sonnet-5-6': ('Sonnet 5.6, cân bằng', 2, 10), 'claude-opus-5-6': ('Opus 5.6, kỹ nhất', 4, 20), 'claude-haiku-5-5': ('Haiku 5.5, rẻ nhất', .1, .5)}
GOC = {'bat': False, 'tran': 0, 'model': 'claude-sonnet-5-6', 'boi': None, 'luc': ''}
GOI_Y, CAO_NHAT = 10, 200  # USD mỗi tháng
RA, THEM = 1500, 300  # token trả lời tối đa, kể cả phần AI nghĩ; token khung lệnh cộng thêm khi ước mức cao nhất
CAU_THUONG = 2000  # byte của một câu hỏi thường, kể cả lời dẫn
MOI_NGUOI, MOI_NHOM = 20, 60  # câu mỗi người một giờ, mỗi nhóm một ngày
CHO, LON = 60, 1_000_000  # giây chờ mạng; số byte trả lời tối đa
CO_THE_DA_TINH = (408, 500, 502, 504, 520, 522, 524)  # bên kia hoặc máy đứng giữa hỏng nửa chừng: có thể đã tính tiền


class LoiAI(Exception):
    """chac: biết chắc không bị tính tiền. Lời kèm theo hiện được cho người dùng, không có khóa hay lời của Claude."""
    def __init__(self, msg, chac):
        super().__init__(msg)
        self.msg, self.chac = msg, chac


def khoi_tao():
    nen.db().executescript("""
-- Sổ tiền của AI trò chuyện. tien: phần triệu USD. tt: giu (đang gọi, giữ mức cao nhất) | xong | hong (chắc chắn không tính tiền) | chua_ro (giữ mức cao). tin: tin đã hỏi, trống là lượt thử
CREATE TABLE IF NOT EXISTS ai_noi_so(id INTEGER PRIMARY KEY, thang TEXT NOT NULL, luc TEXT NOT NULL, tk_id INTEGER, phong INTEGER, ma TEXT NOT NULL DEFAULT '', tin INTEGER UNIQUE, goc INTEGER,
  tien INTEGER NOT NULL, tt TEXT NOT NULL DEFAULT 'giu', vao INTEGER NOT NULL DEFAULT 0, ra INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS ai_noi_thang ON ai_noi_so(thang);
CREATE INDEX IF NOT EXISTS ai_noi_luc ON ai_noi_so(luc);""")


# ---------- Khóa, cài đặt ----------
def _tep():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'bi-mat-ai.json')


def _doc():
    """{khoa, luc} hoặc {} khi chưa dán, tệp hỏng, khóa sai dạng: không bao giờ gửi một chuỗi lạ ra ngoài."""
    d = kho_sao.doc(_tep())
    return d if isinstance(d, dict) and DANG_KHOA.fullmatch(str(d.get('khoa'))) else {}


def cai():
    r = one(nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (O,)))
    c = GOC | (json.loads(r['gia_tri']) if r else {})
    return c | {'model': c['model'] if c['model'] in MODEL else GOC['model']}


def _luu(c):
    nen.db().execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (O, json.dumps(c, ensure_ascii=False)))


def san():
    """Đủ ba điều để trò chuyện: có khóa, đã bật, trần lớn hơn 0."""
    if goi_thue.LA_KHACH:
        return False
    c = cai()
    return bool(c['bat'] and c['tran'] > 0 and _doc())


# ---------- Sổ tiền ----------
def muc_cao(model, *chu):
    """Mức cao nhất một lượt có thể tốn. Một token không bao giờ ngắn hơn một byte nên số byte là trần của số token vào."""
    _, vao, ra = MODEL[model]
    return math.ceil((sum(len(c.encode()) for c in chu) + THEM) * vao + RA * ra)


def da_dung(thang=''):
    return nen.db().execute('SELECT COALESCE(SUM(tien),0) FROM ai_noi_so WHERE thang=?', (thang or hom_nay()[:7],)).fetchone()[0]


def het_muc():
    """Mức còn lại không đủ cho một câu thường. Câu trong nhóm và màn cài đặt cùng hỏi hàm này, kẻo màn ghi Đang bật mà câu nào cũng bị từ chối."""
    c = cai()
    return bool(c['tran']) and da_dung() + muc_cao(c['model'], 'x' * CAU_THUONG) > c['tran']


def bao_het():
    _bao_tran(cai())


def _bao_tran(c):
    thong_bao.bao('he_thong', yc_bao.nguoi_giao(), 'AI trò chuyện sắp hết mức tiền tháng này', 'Hết mức thì nhân sự AI chỉ trả lời theo sổ việc, tới tháng sau hoặc tới khi bạn nâng mức.', 'phong-lap-trinh?the=doi-bc', 'Xem đã dùng bao nhiêu', 'Đội AI', khoa=f"ai-noi:{hom_nay()[:7]}:{c['tran']}")


def giu(uid, phong, ma, tin, goc, can, thu=False):
    """Giữ chỗ can (phần triệu USD) trong một lần ghi. -> (số dòng, ''), hoặc (None, 'tat' | 'trung' | 'luot' | 'tran')."""
    gio = (dt.datetime.now() - dt.timedelta(hours=1)).isoformat(timespec='seconds')
    with ghi() as d:
        c, het = cai(), False
        if not (c['tran'] > 0 and (thu or c['bat'])):
            return None, 'tat'
        if tin and d.execute('SELECT 1 FROM ai_noi_so WHERE tin=?', (tin,)).fetchone():
            return None, 'trung'
        if d.execute('SELECT COUNT(*) FROM ai_noi_so WHERE luc>? AND tk_id=?', (gio, uid)).fetchone()[0] >= MOI_NGUOI or phong and d.execute('SELECT COUNT(*) FROM ai_noi_so WHERE luc>=? AND phong=?', (hom_nay(), phong)).fetchone()[0] >= MOI_NHOM:
            return None, 'luot'
        het = da_dung() + can > c['tran']
        i = None if het else nen.chen(d, 'ai_noi_so', {'thang': hom_nay()[:7], 'luc': bay_gio(), 'tk_id': uid, 'phong': phong, 'ma': ma, 'tin': tin, 'goc': goc, 'tien': can})
        d.execute('DELETE FROM ai_noi_so WHERE luc<?', (lui_ngay(400),))
    if het:
        _bao_tran(c)
    return i, 'tran' if het else ''


def chot(i, tt, tien=None, vao=0, ra=0):
    """tien None: không biết tốn bao nhiêu nên để nguyên mức đã giữ."""
    with ghi() as d:
        d.execute('UPDATE ai_noi_so SET tt=?,tien=COALESCE(?,tien),vao=?,ra=? WHERE id=?', (tt, tien, vao, ra, i))
    c = cai()
    if c['tran'] and da_dung() * 5 >= c['tran'] * 4:
        _bao_tran(c)


# ---------- Gọi Claude ----------
class _KhongChuyenHuong(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None  # đi theo là đưa khóa cho máy khác


def _goc():
    """Bài kiểm chỉ gọi về chính máy này, khai sai nơi giả thì vào cổng không ai nghe. Không bao giờ gọi Claude thật."""
    if os.environ.get('HP_NS_KIEM') != '1':
        return MAY
    g = os.environ.get('HP_AI_NOI_GOC', '')
    return g if re.fullmatch(r'http://127\.0\.0\.1:\d{1,5}', g) else 'http://127.0.0.1:1'


HET_TIEN = 'Tài khoản AI đã hết tiền hoặc chạm mức chi đặt bên đó'


def _cau_loi(ma, than):
    if ma == 402 or re.search(rb'credit balance|usage limit|spend limit', than, re.I):
        return HET_TIEN
    return {401: 'Claude không nhận khóa AI này', 403: 'Khóa AI này không được phép dùng', 404: 'Tài khoản chưa dùng được loại AI đã chọn'}.get(ma) or ('AI đang bận' if ma == 429 or ma >= 500 else 'AI không nhận câu này')


def hoi(model, he, nd):
    """Một lượt hỏi, không đưa công cụ nào cho AI. -> {chu, tien, vao, ra}. Gọi NGOÀI ghi() và sau nen.nha(). Hỏng thì ném LoiAI."""
    khoa, goc = _doc().get('khoa'), _goc()
    if not khoa:
        raise LoiAI('Chưa có khóa AI', True)
    than = {'model': model, 'max_tokens': RA, 'output_config': {'effort': 'low'}, 'system': nv_ai_loc.cua(he), 'messages': [{'role': 'user', 'content': nv_ai_loc.cua(nd)}]}
    y = urllib.request.Request(goc + '/v1/messages', json.dumps(than, ensure_ascii=False).encode(), {'Content-Type': 'application/json', 'User-Agent': 'CRM', 'anthropic-version': '2026-10-21'}, method='POST')
    y.add_unredirected_header('x-api-key', khoa)
    mo, doc, han = urllib.request.build_opener(_KhongChuyenHuong, *([urllib.request.ProxyHandler({})] if goc != MAY else [])), b'', time.monotonic() + CHO + 15
    try:
        with mo.open(y, timeout=CHO) as r:
            while b := r.read1(65536):
                doc += b
                if len(doc) > LON or time.monotonic() > han:
                    raise LoiAI('AI trả lời quá lâu', False)
    except urllib.error.HTTPError as e:
        try:
            doc = e.read(LON)
        except (OSError, http.client.HTTPException):
            pass
        ma = e.code
        e.close()
        cau = _cau_loi(ma, doc)
        if ma in (401, 403) or cau == HET_TIEN:
            nv_ai_hong.nho(cau, _doc().get('luc', ''))
        raise LoiAI(cau, ma not in CO_THE_DA_TINH) from None
    except urllib.error.URLError as e:  # lỗi lúc nối hoặc lúc gửi: quá giờ thì có thể đã tới nơi
        raise LoiAI('Chưa nối được tới AI', isinstance(e.reason, (ConnectionRefusedError, socket.gaierror))) from None
    except (OSError, http.client.HTTPException):
        raise LoiAI('Mạng tới AI đứt giữa chừng hoặc AI trả lời quá lâu', False) from None
    try:
        d = json.loads(doc)
        u, vao, ra = d['usage'], 0, 0
        vao = sum(int(u.get(k) or 0) for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens'))
        ra = int(u['output_tokens'])
        chu = ''.join(b['text'] for b in d['content'] if b.get('type') == 'text').strip()
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise LoiAI('Câu trả lời của AI không đọc được', False) from None
    nv_ai_hong.nho('')
    return {'chu': chu, 'tien': math.ceil(vao * MODEL[model][1] + ra * MODEL[model][2]), 'vao': vao, 'ra': ra}


# ---------- Cho màn ----------
def tinh_trang():
    c, k, thang = cai(), _doc(), hom_nay()[:7]
    cau, ro = nen.db().execute("SELECT COUNT(*),COALESCE(SUM(tt IN('giu','chua_ro')),0) FROM ai_noi_so WHERE thang=? AND tt<>'hong'", (thang,)).fetchone()
    return {'co': bool(k), 'khoa_luc': k.get('luc', ''), 'bat': c['bat'], 'chay': san(), 'het': bool(c['bat'] and het_muc()), 'hong': nv_ai_hong.doc(k['luc']) if k else '', 'tran': c['tran'] / 1e6, 'dung': da_dung() / 1e6, 'cau': cau, 'chua_ro': ro, 'thang': thang, 'goi_y': GOI_Y, 'cao_nhat': CAO_NHAT,
            'model': c['model'], 'cac_model': [{'ma': m, 'ten': t, 'vao': v, 'ra': r} for m, (t, v, r) in MODEL.items()], 'moi_nguoi': MOI_NGUOI, 'moi_nhom': MOI_NHOM}


def quyen(x):
    """Chủ hệ thống và là người duyệt bản, như các khóa khác của đội. Bản cho thuê: coi như không có."""
    from .pl_dau_vao import _quyen
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)
    _quyen(x)


def _dat_khoa(x, khoa):
    with ghi():
        if khoa:
            kho_sao.ghi(_tep(), {'khoa': khoa, 'luc': bay_gio()})
        else:
            if os.path.exists(_tep()):
                os.remove(_tep())
            _luu(cai() | {'bat': False})
        nhat_ky(x.user['id'], VIEC, 'Dán khóa AI' if khoa else 'Bỏ khóa AI')
    thong_bao.bao('he_thong', thong_bao.vai('chu'), 'Khóa AI của nhân sự AI vừa được đổi', f"{x.user['ten']} {'dán khóa mới' if khoa else 'bỏ khóa'}. Không phải người của mình làm thì đổi lại khóa và mật khẩu ngay.", 'khoa-ket-noi', 'Mở Kết nối và khóa', 'Hệ thống')


def _dat(x):
    b = x.body
    tran, bat, model = b.get('tran'), b.get('bat'), b.get('model', GOC['model'])
    if type(tran) not in (int, float) or not 0 <= tran <= CAO_NHAT:  # NaN cũng rơi vào đây
        raise Loi(f'Mức tiền mỗi tháng từ 0 tới {CAO_NHAT} USD')
    if type(bat) is not bool or not isinstance(model, str) or model not in MODEL:
        raise Loi('Cài đặt chưa đúng')
    if bat and not (round(tran * 1e6) and _doc()):
        raise Loi('Dán khóa AI và đặt mức tiền lớn hơn 0 rồi mới bật được')
    can_mk(x)
    with ghi():
        _luu({'bat': bat, 'tran': round(tran * 1e6), 'model': model, 'boi': x.user['id'], 'luc': bay_gio()})
        nhat_ky(x.user['id'], VIEC, f"{'Bật' if bat else 'Tắt'}, mức {tran:g} USD mỗi tháng, {MODEL[model][0]}")


_thu = threading.Lock()


def thu(uid):
    """Một câu thử thật, tính vào mức tiền tháng. Chạy được khi chưa bật, để thử xong mới bật."""
    if not _doc():
        raise Loi('Dán khóa AI trước')
    m, he, nd = cai()['model'], 'Trả lời bằng đúng một câu tiếng Việt ngắn.', 'Chào bạn, bạn có nhận được câu này không?'
    if not _thu.acquire(blocking=False):
        raise Loi('Đang thử một câu, chờ một chút', 409)
    try:
        i, ly = giu(uid, None, 'thu', None, None, muc_cao(m, he, nd), thu=True)
        if not i:
            raise Loi({'tat': 'Đặt mức tiền lớn hơn 0 rồi thử lại', 'luot': f'Mỗi người hỏi tối đa {MOI_NGUOI} câu một giờ. Lát nữa thử lại'}.get(ly, 'Mức tiền tháng này không còn đủ cho một câu'), 429 if ly == 'luot' else 409)
        nen.nha()  # chờ mạng thì không giữ kết nối dữ liệu
        try:
            r = hoi(m, he, nd)
        except LoiAI as e:
            chot(i, 'hong' if e.chac else 'chua_ro', 0 if e.chac else None)
            raise Loi(e.msg, 502) from None
        chot(i, 'xong', r['tien'], r['vao'], r['ra'])
        return {'chu': r['chu'][:300] or 'AI có nhận câu nhưng không trả lời', 'usd': r['tien'] / 1e6}
    finally:
        _thu.release()


@route('GET', '/tt/api/doi-ai/noi', vai=('chu',))
def xem(x):
    """-> {co: đã dán khóa, khoa_luc, bat, chay: đủ điều kiện trò chuyện, het: đang bật mà mức còn lại không đủ cho một câu, hong: câu lỗi khi bên kia vừa từ chối khóa hay tài khoản, tran, dung: USD tháng này, cau, chua_ro: số câu chưa rõ tốn bao nhiêu nên tính mức cao, thang, goi_y, cao_nhat, model, cac_model:[{ma, ten, vao, ra}], moi_nguoi, moi_nhom}. Không bao giờ trả khóa."""
    quyen(x)
    return tinh_trang()


@route('POST', '/tt/api/doi-ai/noi', vai=('chu',))
def lam(x):
    """{viec:'luu', khoa, mat_khau} | {viec:'bo', mat_khau} | {viec:'dat', bat, tran: USD, model, mat_khau} | {viec:'tat'} -> như GET; {viec:'thu'} -> {chu, usd}. Tắt không hỏi mật khẩu để dừng được ngay."""
    quyen(x)
    viec = x.body.get('viec')
    if viec == 'thu':
        return thu(x.user['id'])
    if viec == 'luu':
        khoa = x.body.get('khoa')
        khoa = khoa.strip() if isinstance(khoa, str) else ''
        if not DANG_KHOA.fullmatch(khoa):
            raise Loi('Khóa chưa đúng. Chép trọn dòng ở Claude Console, mở đầu bằng sk-ant-')
        can_mk(x)
        _dat_khoa(x, khoa)
    elif viec == 'bo':
        can_mk(x)
        _dat_khoa(x, '')
    elif viec == 'dat':
        _dat(x)
    elif viec == 'tat':
        with ghi():
            _luu(cai() | {'bat': False})
            nhat_ky(x.user['id'], VIEC, 'Tắt')
    else:
        raise Loi('Việc cần làm chưa đúng')
    return tinh_trang()
