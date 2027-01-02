"""Các cổng gọi AI của Trợ lý chuyên môn: Claude, OpenAI, Gemini bằng khóa của dự án; phien (Claude Code lấy việc) và chep (chép tay) không gọi ra ngoài.

Khóa nằm trong bi-mat.json qua lay_khoa/luu_khoa, không vào CSDL, không trả ra trình duyệt. Tên model của OpenAI, Gemini lấy từ chính tài khoản đó sau khi lưu khóa.
Tài liệu đã đối chiếu 29/12/2026: developers.openai.com/api (POST /v1/responses, GET /v1/models, bảng mã lỗi), ai.google.dev/api (models.list, generateContent)."""
import http.client
import json
import os
import re
import urllib.error
import urllib.request
from contextlib import nullcontext
from urllib.parse import quote, urlsplit

from . import che_lien_lac, core, dv_mkt as M, dv_tc as T, quyen
from .core import Loi, chuoi, nhat_ky
from .nguon import ai_chat, can_mk, lay_khoa, luu_khoa, nhip_api, pancake as pc
from .nguon.ai_chat import LoiAI

TEN = {'claude': 'Claude', 'gpt': 'ChatGPT', 'gemini': 'Gemini', 'phien': 'Claude đang thuê', 'chep': 'Tự chép rồi dán'}
API = ('claude', 'gpt', 'gemini')
KHOA = {'claude': ai_chat.KHOA, 'gpt': 'openai', 'gemini': 'gemini'}
DANG = {'claude': (ai_chat.DANG_KHOA, 'sk-ant-'), 'gpt': (re.compile(r'sk-(?!ant-)[\w-]{20,300}', re.A), 'sk-'), 'gemini': (re.compile(r'(?:AIza|AQ\.)[\w.-]{20,300}', re.A), 'AIza hoặc AQ.')}
MAC_CLAUDE = 'claude-opus-5-6'
RA_TOI_DA = 16_000  # token trả lời tối đa một luồng, gồm cả phần AI tự nghĩ
HAN = 240           # giây chờ một luồng
_KHONG_VIET = re.compile(r'embed|whisper|tts|dall|image|audio|realtime|moderation|transcri|sora|video|search|babbage|davinci|instruct|aqa|imagen|veo|lyria|live', re.I)
CHAN_MAU = 'Đang xem dữ liệu mẫu nên không gọi AI thật. Chọn Tự chép rồi dán để thử'


def _goc(bien, that):
    """Chỉ bài kiểm đổi được, và chỉ đổi về chính máy này."""
    g = os.environ.get(bien, '').rstrip('/')
    try:
        u = urlsplit(g)
        return g if u.scheme == 'http' and u.hostname == '127.0.0.1' and not u.username else that
    except ValueError:
        return that


GOC = {'gpt': _goc('OPENAI_GOC', 'https://api.openai.com'), 'gemini': _goc('GEMINI_GOC', 'https://generativelanguage.googleapis.com')}
_mo = {c: nhip_api.Cua(c, urllib.request.build_opener(pc._KhongChuyenHuong, *([urllib.request.ProxyHandler({})] if g.startswith('http:') else []))) for c, g in GOC.items()}


def kho_that(db):
    """False khi đang ở kho mẫu của một người: ở đó không được đụng khóa, mạng, tiền thật."""
    return isinstance(db, core.KetNoiDoc) or db is core._db


def khoa(cong):
    """Khóa đã lưu, sai dạng thì coi như chưa có: không bao giờ gửi một chuỗi lạ ra ngoài."""
    k = lay_khoa(KHOA[cong])
    return k if DANG[cong][0].fullmatch(k) else ''


# ---------- Gọi ra ngoài ----------
def _goi(cong, duong, than, k, han):
    ten, dau = TEN[cong], {'gpt': {'authorization': 'Bearer ' + k}, 'gemini': {'x-goog-api-key': k}}[cong]
    d = json.dumps(than, ensure_ascii=False).encode() if than is not None else None
    try:
        with _mo[cong].open(urllib.request.Request(GOC[cong] + duong, d, {'content-type': 'application/json', **dau}), timeout=han) as r:
            kq = json.loads(r.read(5_000_000))
            if not isinstance(kq, dict):
                raise ValueError
            return kq
    except urllib.error.HTTPError as e:
        ma, loi = e.code, {}
        try:
            loi = json.loads(e.read(50_000)).get('error') or {}
        except (ValueError, OSError, AttributeError, http.client.HTTPException):
            pass
        e.close()
        dau_loi = f"{loi.get('code')} {loi.get('type')} {loi.get('status')} {loi.get('message')}".lower() if isinstance(loi, dict) else ''
        if ma == 429 and any(t in dau_loi for t in ('insufficient_quota', 'credit_balance_exhausted', 'spend_limit_exceeded', 'usage_limit_exceeded')) or ma == 402:
            raise LoiAI(f'Tài khoản {ten} đã hết tiền hoặc chạm mức chi đặt bên đó', dung=True) from None
        if ma in (401, 403) or 'api key not valid' in dau_loi or 'api_key_invalid' in dau_loi:
            nhip_api.khoa_hong(cong)
            raise LoiAI(f'{ten} không nhận khóa này. Kiểm tra lại khóa', dung=True) from None
        if ma == 404:
            raise LoiAI(f'Tài khoản {ten} chưa dùng được model đã chọn. Chọn model khác', dung=True) from None
        if ma == 429 or ma >= 500:
            raise LoiAI(f'{ten} đang bận, thử lại sau ít phút', tam=True) from None
        raise LoiAI(f'{ten} từ chối yêu cầu (mã {ma})') from None
    except ValueError:
        raise LoiAI(f'{ten} trả về nội dung không đọc được', tam=True, mat=True) from None
    except urllib.error.URLError:  # hỏng lúc nối hoặc đang gửi: bên kia chưa nhận đủ yêu cầu nên không trừ lượt
        raise LoiAI(f'Không kết nối được tới {ten}', tam=True) from None
    except (OSError, http.client.HTTPException):
        raise LoiAI(f'Không kết nối được tới {ten}, hoặc chờ quá lâu', tam=True, mat=True) from None


def ds_model(cong, k):
    """Model tài khoản này dùng được: [{ma, ten}]. Cũng là cách thử khóa mà không tốn tiền."""
    if cong == 'gpt':
        ma = sorted({m['id'] for m in _goi(cong, '/v1/models', None, k, 20).get('data') or [] if isinstance(m, dict) and isinstance(m.get('id'), str)}, reverse=True)
        return [dict(ma=m, ten=m) for m in ma if not _KHONG_VIET.search(m)][:200]
    ra, trang = [], ''
    for _ in range(5):
        d = _goi(cong, '/v1beta/models?pageSize=200' + ('&pageToken=' + quote(trang, safe='') if trang else ''), None, k, 20)
        ra += [dict(ma=m['name'].removeprefix('models/'), ten=chuoi(m.get('displayName'), 80) or m['name']) for m in d.get('models') or [] if isinstance(m, dict) and isinstance(m.get('name'), str) and 'generateContent' in (m.get('supportedGenerationMethods') or [])]
        trang = d.get('nextPageToken') or ''
        if not trang or not isinstance(trang, str):
            break
    return [m for m in ra if not _KHONG_VIET.search(m['ma'])][:200]


def _so(u, *k):
    return sum(int(u.get(i) or 0) for i in k)


def hoi(cong, model, k, s):
    """s: {ctx, he, nd} từ dv_tc_lenh.soan. -> {chu, vao, ra, usd | None, loi}. usd None: tính theo giá quản lý nhập. loi khác '' là AI có trả lời, có tính tiền, nhưng không dùng được."""
    s = che_lien_lac.che_goi({k: s[k] for k in ('ctx', 'he', 'nd')})
    if cong == 'claude':  # bối cảnh đứng đầu và được nhớ lại, các luồng sau của cùng lượt đọc rẻ hơn
        d = ai_chat.hoi(k, model, {'max_tokens': RA_TOI_DA, 'system': [{'type': 'text', 'text': s['ctx'], 'cache_control': {'type': 'ephemeral'}}, {'type': 'text', 'text': s['he']}], 'output_config': {'effort': 'medium'}, 'messages': [{'role': 'user', 'content': s['nd']}]}, HAN)
        u = d.get('usage') or {}
        chu = ''.join(b.get('text', '') for b in d.get('content') or [] if isinstance(b, dict) and b.get('type') == 'text')
        xong, cat = d.get('stop_reason') == 'end_turn', d.get('stop_reason') == 'max_tokens'
        vao, ra, usd = _so(u, 'input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens'), _so(u, 'output_tokens'), ai_chat.tien_usd(model, u)
    elif cong == 'gpt':  # store: false để OpenAI không giữ lại câu trả lời
        d = _goi(cong, '/v1/responses', {'model': model, 'instructions': s['he'], 'input': s['ctx'] + '\n\n' + s['nd'], 'max_output_tokens': RA_TOI_DA, 'store': False}, k, HAN)
        u = d.get('usage') or {}
        chu = ''.join(c.get('text', '') for o in d.get('output') or [] if isinstance(o, dict) and o.get('type') == 'message' for c in o.get('content') or [] if isinstance(c, dict) and c.get('type') == 'output_text')
        xong, cat = d.get('status') == 'completed', (d.get('incomplete_details') or {}).get('reason') == 'max_output_tokens'
        vao, ra, usd = _so(u, 'input_tokens'), _so(u, 'output_tokens'), None
    else:
        d = _goi(cong, f"/v1beta/models/{quote(model, safe='')}:generateContent", {'systemInstruction': {'parts': [{'text': s['he']}]}, 'contents': [{'role': 'user', 'parts': [{'text': s['ctx'] + '\n\n' + s['nd']}]}], 'generationConfig': {'maxOutputTokens': RA_TOI_DA}, 'store': False}, k, HAN)
        u, c = d.get('usageMetadata') or {}, next((c for c in d.get('candidates') or [] if isinstance(c, dict)), {})
        chu = ''.join(p.get('text', '') for p in (c.get('content') or {}).get('parts') or [] if isinstance(p, dict) and not p.get('thought'))
        xong, cat = c.get('finishReason') == 'STOP', c.get('finishReason') == 'MAX_TOKENS'
        vao, ra, usd = _so(u, 'promptTokenCount'), _so(u, 'candidatesTokenCount', 'thoughtsTokenCount'), None
    loi = '' if xong and chu.strip() else 'AI viết dài quá mức cho phép nên bị cắt. Rút gọn yêu cầu rồi làm lại' if cat else 'AI không trả lời được yêu cầu này. Sửa đầu vào hoặc đổi cổng rồi làm lại'
    return dict(chu=chu, vao=vao, ra=ra, usd=usd, loi=loi)


# ---------- Tình trạng, giá ----------
def cau_hinh(db, cong):
    return {'model': '', 'ds': [], 'gia_vao': None, 'gia_ra': None} | (T.cai(db)['cong'].get(cong) or {})


def model(db, cong):
    m = cau_hinh(db, cong)['model']
    return (m if m in ai_chat.MODEL else MAC_CLAUDE) if cong == 'claude' else m


def tien(db, cong, m, vao, ra):
    """USD theo bảng giá; None khi quản lý chưa nhập giá."""
    if cong not in API:
        return 0
    c = cau_hinh(db, cong)
    gv, gr = ai_chat.MODEL[m][1:3] if cong == 'claude' else (c['gia_vao'], c['gia_ra'])
    return None if gv is None or gr is None else (vao * gv + ra * gr) / 1e6


def san(db, cong):
    """'' là dùng được, còn lại là vì sao chưa."""
    if cong in API:
        return CHAN_MAU if not kho_that(db) else f'Chưa có khóa {TEN[cong]}' if not khoa(cong) else 'Chưa chọn bản AI' if not model(db, cong) else ''
    if cong == 'phien':
        from . import dv_tc_phien
        return CHAN_MAU if not kho_that(db) else '' if dv_tc_phien.con_han(dv_tc_phien.doc(db)) else 'Chưa nối Claude đang thuê'
    return ''


def ds(db, day_du=False):
    """[{ma, ten, san, ly_do, model, ten_model}]; day_du (quản lý) thêm co_khoa, ds_model, giá."""
    ra = []
    for c in TEN:
        ly, m = san(db, c), model(db, c) if c in API else ''
        r = dict(ma=c, ten=TEN[c], san=not ly, ly_do=ly, model=m, ten_model=ai_chat.MODEL[m][0] if c == 'claude' else next((d['ten'] for d in cau_hinh(db, c)['ds'] if d['ma'] == m), m))
        if day_du and c in API:
            h = cau_hinh(db, c)
            gia = ai_chat.MODEL[m][1:3] if c == 'claude' else (h['gia_vao'], h['gia_ra'])
            r |= dict(co_khoa=kho_that(db) and bool(khoa(c)), gia_vao=gia[0], gia_ra=gia[1], ds_model=[dict(ma=k, ten=v[0]) for k, v in ai_chat.MODEL.items()] if c == 'claude' else h['ds'])
        ra.append(r)
    return ra


def mac_dinh(db):
    """Người làm dùng AI đầu tiên có khóa, người kiểm dùng AI khác nếu có từ hai khóa. Chưa có khóa nào thì chép tay."""
    co = [c for c in API if not san(db, c)] or [c for c in ('phien', 'chep') if not san(db, c)]
    return dict(lam=co[0], kiem=next((c for c in co[1:] if c in API), co[0]))


def doc_cong(db, v, vai):
    c = v or mac_dinh(db)[vai]
    M.doc_chon(c, TEN, 'Cổng')
    if ly := san(db, c):
        raise Loi(f'Cổng {TEN[c]} chưa dùng được: {ly[0].lower()}{ly[1:]}', 409)
    return c


def luu(x, b):
    """{ma, khoa?, model?, gia_vao?, gia_ra?, lam_moi?}: chỉ quản lý, có `khoa` thì chỉ Chủ hệ thống. khoa '' là xóa khóa. Hỏi thử bên AI trước khi lưu, nhả khóa ghi trong lúc chờ."""
    T.can_ql(x)
    db, c = x.db, M.doc_chon(b.get('ma'), API, 'Cổng')
    if not kho_that(db):
        raise Loi(CHAN_MAU, 403)
    h, moi = cau_hinh(db, c), b.get('khoa')
    if moi is not None:
        can_mk(x)
        moi = moi.strip() if isinstance(moi, str) else '?'
        if moi and not DANG[c][0].fullmatch(moi):
            raise Loi(f'Khóa {TEN[c]} bắt đầu bằng {DANG[c][1]}. Chép lại cả dòng khóa')
    dung = khoa(c) if moi is None else moi
    m = chuoi(b.get('model'), 120) if b.get('model') is not None else h['model']
    if c == 'claude':
        m = M.doc_chon(m or MAC_CLAUDE, ai_chat.MODEL, 'Model')
    gia = {k: M.so_thuc(b[k], 'Giá', 10_000) for k in ('gia_vao', 'gia_ra') if k in b and c != 'claude'}
    if any(v != h.get(k) for k, v in gia.items()):  # giá 0 là trần tiền hết tác dụng
        quyen.can_tien(x)
    if dung and (moi or b.get('lam_moi')):
        with core.ngoai_khoa(), nhip_api.thu_khoa_moi() if moi else nullcontext():
            try:
                if c == 'claude':
                    ai_chat.thu_khoa(dung, m)
                else:
                    h['ds'] = ds_model(c, dung)
            except LoiAI as e:
                raise Loi(e.msg) from None
    if c != 'claude' and m and m not in {d['ma'] for d in h['ds']}:
        if b.get('model'):
            raise Loi('Bản AI này không có trong tài khoản. Chọn lại trong danh sách')
        m = ''
    T.luu_cai(db, cong=T.cai(db)['cong'] | {c: h | gia | dict(model=m)})
    if moi is not None:
        luu_khoa(KHOA[c], moi)
        if moi:
            nhip_api.khoa_moi(c)
        nhat_ky(db, x.user['id'], f'Lưu khóa {TEN[c]}' if moi else f'Xóa khóa {TEN[c]}', 'Từ Trợ lý chuyên môn')
    else:
        nhat_ky(db, x.user['id'], f'Sửa cổng {TEN[c]}', m)
