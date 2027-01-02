"""Thẻ Điều phối của Phòng phát triển hệ thống: ai đang giữ việc gì, việc tới chặng nào, ai phải làm gì tiếp, việc gì đang chờ chủ dự án, và còn thiếu cài đặt nào. Chủ dự án yêu cầu 30/12/2026.

Không có số nào tự đặt: nhánh, lượt kiểm, bản chính, máy chủ thật lấy ở pl_github (đọc GitHub 15 giây một lần khi có người xem); tên việc, phiếu lấy ở dòng Sổ yêu cầu nằm trong nhánh (pl_git); máy nào đọc được việc lấy ở khoa_noi_dung.
Phần riêng ở đây chỉ có ba thứ người bấm: mức token từng tài khoản, thứ tự lên bản, phiếu giao hay chuyển việc (bảng dp_phieu). CRM không đo được token và không mở được phiên của tài khoản khác, nên nói đúng như vậy trên màn.
Phiếu đi tới coder qua đường đọc việc sẵn có (yc_tu_xa, lệnh ban-cat/doc_yeu_cau.py --cua <mã>). Không ghi gì lên GitHub."""
import datetime as dt
import hashlib
import json
import re
import statistics

from . import khoa_noi_dung, len_ban, nen, pl_git, pl_github as G, yc_duyet, yc_giao_doi, yc_ls_ghi, yc_sua, yc_tu_xa
from .nen import Loi, bay_gio, chen, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen
from .pl_dau_vao import _quyen

KHOA = 'pl_dieu_phoi'  # bảng rieng: {token: {mã: {muc, luc}}, thu_tu: [mã nhánh]}
CHANG = (('giao', 'Đã giao', 'chờ coder mở phiên nhận'), ('viet', 'Đang làm', 'coder đang viết mã'), ('kiem', 'Máy kiểm', 'GitHub thử tìm lỗi'), ('luot', 'Chờ lượt', 'mỗi lúc một bản'), ('chinh', 'Đã ghép', 'chờ đưa lên trang'), ('that', 'Đang chạy thật', 'mọi người dùng được'))
GIAO, VIET, KIEM, LUOT, CHINH, THAT = range(6)
VUNG = {'qt': 'điều phối, kiểm, đưa lên', 'lc': 'Trung tâm, landing', 'th': 'bán hàng, dự án'}  # như bảng vùng ở CACH-LAM-VIEC.md
CHU_VUNG = (('th', r'đơn|khách hàng|kho hàng|tồn|sale|bán|giá|vận chuyển|vinalift|eia|msmile|an cung|thezela'), ('lc', r'landing|chat|trung tâm|nhân sự|chấm công|lương|giao diện|văn phòng'), ('qt', r'golive|đưa lên|khóa|máy chủ|sao lưu|kiểm thử|github'))
TOKEN = {3: 'Còn nhiều token', 2: 'Còn vừa', 1: 'Sắp hết token'}
IM, CU = 180, 600  # phút không đẩy gì thì coi là đứng im; giây GitHub chưa đọc lại được thì là tin cũ
SO_PHIEU = 200


def khoi_tao():
    nen.db().executescript("""
-- Phiếu giao việc mới (yc_id: mục ở Duyệt việc) hoặc chuyển việc đang dở (nhanh: mã nhánh). sha: nhánh lúc chuyển, đổi đi là người nhận đã làm tiếp
CREATE TABLE IF NOT EXISTS dp_phieu(id INTEGER PRIMARY KEY, tk TEXT NOT NULL, tu_tk TEXT NOT NULL DEFAULT '', yc_id INTEGER, nhanh TEXT NOT NULL DEFAULT '', sha TEXT NOT NULL DEFAULT '', viec TEXT NOT NULL, xong_khi TEXT NOT NULL DEFAULT '', khong_dung TEXT NOT NULL DEFAULT '',
  tt TEXT NOT NULL DEFAULT 'cho', boi INTEGER NOT NULL, luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS dpp_tt ON dp_phieu(tt, id);""")


# ---------- Đọc ----------
def _rieng():
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA,)).fetchone()
    try:
        d = json.loads(r[0]) if r else {}
    except ValueError:
        d = {}
    d = d if isinstance(d, dict) else {}
    tk, tt = d.get('token'), d.get('thu_tu')
    return {'token': {k: v for k, v in tk.items() if isinstance(v, dict)} if isinstance(tk, dict) else {}, 'thu_tu': [m for m in tt if isinstance(m, str)] if isinstance(tt, list) else []}


def _phut(luc, nay):
    try:
        return max(0, int((nay - dt.datetime.fromisoformat(luc)).total_seconds() // 60))
    except (TypeError, ValueError):
        return 10**6


def _lau(p):
    return f'{p} phút' if p < 60 else f'{p // 60} giờ' if p < 1440 else f'{p // 1440} ngày'


def phieu_mo():
    """Phiếu còn hiệu lực. Việc mới mà mục ở Duyệt việc đã xong, đã xóa hay bị cất đi thì phiếu tự hết. Phiếu chuyển hết khi nhánh đã gộp hay không còn."""
    xong, g = yc_duyet._da_xong(), G.da_biet()
    con = lambda n: not g['ref'] or 'viec/' + n in g['ref'] and not ((s := g['so'].get('viec/' + n)) and s['sha'] == g['ref']['viec/' + n] and s['hon'] == 0)  # noqa: E731
    ds = rows(nen.db().execute("SELECT p.* FROM dp_phieu p LEFT JOIN yc_muc m ON m.id=p.yc_id WHERE p.tt='cho' AND (p.yc_id IS NULL OR m.tt IN('hang','gui')) ORDER BY p.id DESC"))
    return [p for p in ds if p['yc_id'] not in xong and (not p['nhanh'] or con(p['nhanh']))][:SO_PHIEU]


def _so_ban(chu):
    """'Bản 7.4: ...' -> (7, 4). Lời ghi không nêu số bản thì None."""
    m = re.search(r'(?:^|Bản )(\d{1,3})\.(\d{1,3})(?!\d)', chu or '')
    return (int(m[1]), int(m[2])) if m else None


def _nhanh(g, biet, ref):
    """Nhánh ở pl_github, thêm các nhánh chưa có lượt kiểm nào (đẩy với [skip ci]): giờ của chúng lấy ở lần sửa cuối, pl_git biết. Nhánh điều phối là lịch chung, không phải một việc."""
    co, moc = {n['ma'] for n in g['nhanh']}, nen.lui_ngay(G.BO)
    ra = [n for n in g['nhanh'] if not n['ma'].endswith('-dieu-phoi')]
    for t, b in biet.items():
        ma = t.removeprefix('viec/')
        if ma in co or not b.get('hon') or b['sha'] != ref.get(t) or ma.endswith('-dieu-phoi'):
            continue
        luc = pl_git._gio(b['luc']).isoformat(timespec='seconds')
        if luc >= moc:
            ra.append({'ma': ma, 'tk': ma[:2], 'tt': 'moi', 'luc': luc, 'chu': ''})
    return ra


def _viec(g, nay):
    """Mỗi nhánh còn thời sự là một việc, kèm phiếu chưa có nhánh. Chặng suy từ tình trạng thật, không ai tự khai."""
    biet, phieu, ra, ref = pl_git.da_biet()['nhanh'], phieu_mo(), [], G.da_biet()['ref']
    chuyen = {p['nhanh']: p for p in reversed(phieu) if p['nhanh']}
    tu_yc = []
    that = _so_ban(g['may']['ban'])
    for n in _nhanh(g, biet, ref):
        b = biet.get('viec/' + n['ma']) or {}
        b = b if b.get('ten') else {}
        p = _phut(n['luc'], nay)
        moi_giao = bool(b.get('giao')) and n['tt'] != 'gop'
        so = _so_ban(n['chu'])
        cd = THAT if n['tt'] == 'gop' and (g['may']['khop'] or that and so and so <= that) else CHINH if n['tt'] == 'gop' else LUOT if n['tt'] == 'dat' else KIEM if n['tt'] == 'dang' else GIAO if moi_giao else VIET
        c = chuyen.get(n['ma'])
        doi = bool(c) and cd < LUOT and c['sha'] == ref.get('viec/' + n['ma'])  # đã chuyển mà người nhận chưa đẩy gì
        hoi, khai = cd == VIET and b.get('tt') in ('cho_ban', 'vuong'), cd == VIET and b.get('tt') == 'cho_len' and n['tt'] != 'hong'
        v = {'ma': n['ma'], 'ten': b.get('ten') or re.sub(r'\s*\[[^\]]*(?:\]|$)', '', n['chu']).strip()[:120] or n['ma'][3:].replace('-', ' '), 'tk': c['tk'] if c else n['tk'], 'tu_tk': c['tu_tk'] if c else '', 'cd': cd, 'hong': n['tt'] == 'hong', 'im': cd == VIET and p >= IM and not doi and not hoi and not khai, 'hoi': hoi, 'khai': khai, 'cho_nhan': doi or cd == GIAO, 'phut': p, 'luc': n['luc'], 'phieu': b.get('phieu', ''), 'vuong': b.get('vuong', '') if cd < LUOT else '', 'id_phieu': c['id'] if c else None}
        ra.append(v)
        if m := re.search(r'-yc-(\d+)(?:-|$)', n['ma']):
            tu_yc.append((int(m[1]), v))
    for p in phieu:
        for n, v in tu_yc:  # phiếu tự sang tên người mở nhánh làm thay (pl_doi_nguoi): thẻ nói rõ chuyển từ ai
            if n == p['yc_id'] and p['tu_tk'] and v['tk'] == p['tk'] and not v['tu_tk']:
                v['tu_tk'] = p['tu_tk']
        # người khác đẩy phần của việc này sau lúc có phiếu thì việc đã có nhánh, không hiện thêm thẻ phiếu
        if p['yc_id'] and not any(n == p['yc_id'] and (v['tk'] == p['tk'] or v['luc'] >= p['luc']) for n, v in tu_yc):
            ra.append({'ma': f"p{p['id']}", 'ten': p['viec'], 'tk': p['tk'], 'tu_tk': '', 'cd': GIAO, 'hong': False, 'im': False, 'hoi': False, 'khai': False, 'cho_nhan': True, 'phut': _phut(p['luc'], nay), 'luc': p['luc'], 'phieu': '. '.join(filter(None, (p['viec'], p['xong_khi'] and 'Xong khi: ' + p['xong_khi'], p['khong_dung'] and 'Không đụng: ' + p['khong_dung']))), 'vuong': '', 'id_phieu': p['id'], 'yc': f"YC-{p['yc_id']}"})
    return ra


def _kiem_lau(chay):
    """Số phút một lượt GitHub kiểm thường mất: trung vị của các lượt đã xong gần đây. Chưa đủ ba lượt thì None, không đoán."""
    ds = []
    for c in chay.values():
        if c['kq'] in ('dat', 'hong') and c['xong'] and c['nhanh'] != 'main':
            p = (dt.datetime.fromisoformat(c['xong']) - dt.datetime.fromisoformat(c['tu'])).total_seconds() / 60
            if p > 1:
                ds.append(p)
    return round(statistics.median(ds[:12])) if len(ds) >= 3 else None


def _xep(viec, thu_tu):
    """Thứ tự lên bản: theo người xếp trước, còn lại việc đi xa hơn đứng trước. Đã ghép thì ra khỏi hàng."""
    o = {m: i for i, m in enumerate(thu_tu)}
    return [v['ma'] for v in sorted((v for v in viec if v['cd'] < CHINH), key=lambda v: (o.get(v['ma'], 10**6), -v['cd'], v['luc']))]


def _tiep(v, hang, g, lau):
    """Bước kế và ai làm: câu người đọc cần nhất ở mỗi việc."""
    if v['cho_nhan']:
        return f"{v['tk']} mở phiên để nhận {'việc chuyển sang' if v['tu_tk'] else 'phiếu'}"
    if v['hong']:
        return f"{v['tk']} sửa lỗi rồi đẩy lại"
    if v['hoi']:
        return 'Đang chờ bạn trả lời'
    if v['khai']:
        return f"{v['tk']} báo xong, đẩy lại một lần để GitHub kiểm"
    if v['cd'] == VIET:
        return f"{v['tk']} chưa đẩy gì mới {_lau(v['phut'])} rồi" if v['im'] else f"{v['tk']} viết tiếp, xong thì đẩy lên kiểm"
    if v['cd'] == KIEM:
        return 'Chờ GitHub kiểm xong' if not lau else f"Khoảng {lau - v['phut']} phút nữa kiểm xong" if v['phut'] < lau else f'Lâu hơn thường lệ, mọi khi mất {lau} phút'
    if v['cd'] == LUOT:
        return 'Chờ bản đứng trước lên xong' if hang.index(v['ma']) else f"{v['tk']} ghép vào bản chính"
    if v['cd'] == CHINH:
        return {'cho_duyet': 'Bạn bấm duyệt đưa lên', 'dang_len': 'Máy chủ đang đưa lên', 'vuong': 'Máy chủ chưa lấy được, xem lý do'}.get(g['may']['tt'], 'Chờ đưa lên trang')
    return 'Xong'


def _doc_khoa():
    """{mã tài khoản: lần gần nhất đọc được việc bằng khóa}. Chỉ tính máy đã cầm khóa thật."""
    ra = {}
    for r in khoa_noi_dung.cua(yc_tu_xa.DOC.o)['noi']:
        if r['kq'] == khoa_noi_dung.TOT and r.get('tk'):
            ra[r['tk']] = max(ra.get(r['tk'], ''), r['luc'])
    return ra


def _cai_dat(g, doc, nay):
    """Các bước phải có để thẻ này chạy đủ. xong: đo được là đã xong, không phải người khai."""
    lich, may = yc_giao_doi.tinh_trang(), len_ban.tinh_trang()
    ds = [{'k': 'github', 'ten': 'CRM đọc được GitHub', 'xong': not g['loi'] and _phut(g['doc'], nay) * 60 < CU, 'chu': g['loi'] or (f"Đọc lúc {g['doc'][11:16]}" if g['doc'] else 'Chưa đọc lần nào'), 'can': True},
          {'k': 'khoa', 'ten': 'Tạo Khóa đọc yêu cầu', 'xong': lich['doc'], 'chu': 'Khóa còn hạn' if lich['doc'] else 'Chưa có khóa còn hạn, coder không đọc được phiếu', 'can': True}]
    ds += [{'k': 'tk', 'tk': t['ma'], 'ten': f"Gắn khóa cho {t['ma']}", 'xong': t['ma'] in doc and lich['doc'], 'chu': f"Đọc được việc lúc {doc[t['ma']][11:16]} {doc[t['ma']][8:10]}/{doc[t['ma']][5:7]}" if t['ma'] in doc else 'Chưa thấy đọc việc lần nào', 'can': True} for t in g['tk'] if t['ma'] in G.TK]
    return ds + [{'k': 'may', 'ten': 'Máy chủ tự lấy bản mới', 'xong': bool(may) and not may.get('loi'), 'chu': may.get('loi') or ('Đang bật' if may else 'Máy chủ chưa cài phần này'), 'can': True},
                 {'k': 'lich', 'ten': 'Nút Giao cho đội', 'xong': lich['noi'] and lich['doc'] and not lich['chan'], 'chu': 'Đã nối lịch chạy' if lich['noi'] else 'Chưa nối lịch chạy trên Claude', 'can': False}]


def _can(g, viec, tk, cai):
    """Việc đang chờ chủ dự án, nặng trước. nut: việc bấm làm được ngay trên màn; dich: đường tới màn khác."""
    ra, m = [], g['may']
    if m['tt'] == 'vuong':
        ra.append({'muc': 'do', 'k': 'may', 'chu': 'Bản mới chưa lên được trang chính', 'phu': m['vuong'], 'nut': 'Xem lý do', 'dich': '#suc-khoe?the=golive'})
    elif m['tt'] == 'cho_duyet':
        ra.append({'muc': 'vang', 'k': 'may', 'chu': f"Bản {m['cho']} chờ bạn duyệt", 'phu': 'Đã kiểm đạt, bấm là lên trang chính', 'nut': 'Xem và duyệt', 'dich': '#suc-khoe?the=golive'})
    ra += [{'muc': 'do', 'k': 'hong', 'chu': f"Kiểm hỏng: {v['ten']}", 'phu': f"{v['tk']} phải sửa. Chưa có gì sai trên trang đang chạy", 'nut': 'Chép câu nhắc', 'tk': v['tk']} for v in viec if v['hong']]
    ra += [{'muc': 'vang', 'k': 'hoi', 'chu': f"{v['tk']} hỏi: {v['ten']}", 'phu': v['vuong'], 'nut': 'Xem việc', 'viec': v['ma']} for v in viec if v['hoi']]
    for t in tk:
        giu = [v for v in viec if v['tk'] == t['ma'] and v['cd'] in (GIAO, VIET)]
        if t['token'] == 1 and giu:
            ra.append({'muc': 'do', 'k': 'token', 'chu': f"{t['ma']} sắp hết token, đang giữ {len(giu)} việc", 'phu': 'Chuyển trước khi phiên dừng giữa chừng', 'nut': 'Chuyển việc', 'tk': t['ma']})
        elif n := sum(v['cho_nhan'] for v in giu):
            ra.append({'muc': 'xanh', 'k': 'giao', 'chu': f"{n} phiếu {t['ma']} chưa nhận", 'phu': 'Phiếu chỉ được thấy khi phiên của họ mở', 'nut': 'Chép câu mở phiên', 'tk': t['ma']})
        if im := [v for v in giu if v['im']]:
            ra.append({'muc': 'vang', 'k': 'im', 'chu': f"{t['ma']} đứng im {_lau(min(v['phut'] for v in im))}", 'phu': im[0]['ten'], 'nut': 'Chép câu nhắc', 'tk': t['ma']})
    if thieu := [c for c in cai if c['can'] and not c['xong']]:
        ra.append({'muc': 'do' if thieu[0]['k'] in ('github', 'khoa') else 'vang', 'k': 'cai', 'chu': f'Còn {len(thieu)} bước cài đặt', 'phu': ', '.join(c['ten'] for c in thieu), 'nut': 'Làm tiếp', 'tk': ''})
    return sorted(ra, key=lambda r: ('do', 'vang', 'xanh').index(r['muc']))


def tong():
    g, r, nay, doc = G.tong(), _rieng(), dt.datetime.now(), _doc_khoa()
    viec = _viec(g, nay)
    hang, lau = _xep(viec, r['thu_tu']), _kiem_lau(G.da_biet()['chay'])
    for v in viec:
        v['tiep'], v['hang'] = _tiep(v, hang, g, lau), hang.index(v['ma']) + 1 if v['ma'] in hang else 0
    tk = []
    for t in g['tk']:
        cua = [v for v in viec if v['tk'] == t['ma']]
        gan = max([v['luc'] for v in cua if not v['ma'].startswith('p') and v['cd'] != GIAO and v['ma'][:2] == t['ma']] + [doc.get(t['ma'], '')])
        o = r['token'].get(t['ma']) or {}
        tk.append({'ma': t['ma'], 'ten': t['ten'], 'vung': VUNG.get(t['ma'], ''), 'gan': gan, 'phut': _phut(gan, nay) if gan else None, 'token': o.get('muc') or 0, 'token_luc': o.get('luc', ''), 'so': sum(v['cd'] < CHINH for v in cua)})
    cai = _cai_dat(g, doc, nay)
    dem = [sum(v['cd'] == i for v in viec) for i in range(6)]
    return {'luc': bay_gio(), 'doc': g['doc'], 'loi': g['loi'], 'dau': dau(), 'kho': g['kho'], 'chang': [{'k': k, 'ten': t, 'mo': m, 'so': dem[i]} for i, (k, t, m) in enumerate(CHANG)], 'tk': tk, 'viec': viec, 'hang': hang, 'can': _can(g, viec, tk, cai), 'cai': cai,
            'may': {k: g['may'][k] for k in ('ban', 'luc', 'cho', 'tt', 'khop', 'vuong')}, 'ten_token': TOKEN, 'vua': g['vua'][:8], 'kiem_lau': lau}


def dau():
    """Đổi khi có gì đổi thật: GitHub, phiếu, mức token, khóa, máy chủ. Thêm phút hiện tại để câu "đứng im", "đọc lúc" không cũ."""
    c = nen.db().execute('SELECT COUNT(*),MAX(id),SUM(tt=?) FROM dp_phieu', ('cho',)).fetchone()
    return hashlib.sha1(json.dumps([G.dau(G.da_biet()), pl_git.da_biet()['luc'], _rieng(), list(c), khoa_noi_dung.cua(yc_tu_xa.DOC.o), yc_giao_doi.tinh_trang()['doc'], bay_gio()[:16]], sort_keys=True, default=str).encode()).hexdigest()[:16]


def goi_y(viec, tk):
    """Giao ai: đúng vùng mã trước, người sắp hết token thì bỏ qua, rồi tới người ít việc."""
    t = chuoi(viec, 2000).lower()
    vung = next((m for m, mau in CHU_VUNG if re.search(mau, t)), '')
    con = [x for x in tk if x['token'] != 1 and x['ma'] in G.TK] or [x for x in tk if x['ma'] in G.TK]
    it = min(con, key=lambda x: (x['so'], x['ma']))
    if vung and any(x['ma'] == vung for x in con):
        n = next(x['so'] for x in con if x['ma'] == vung)
        return {'tk': vung, 'vi': f"{vung} giữ vùng {VUNG[vung]}, đang có {n} việc"}
    return {'tk': it['ma'], 'vi': f"{vung} giữ vùng này nhưng sắp hết token" if vung else f"{it['ma']} đang ít việc nhất"}


def cho_coder():
    """Phần gửi kèm ở đường đọc việc: {yc: {id mục: phiếu}, chuyen: [...], thu_tu: [mã nhánh]}. Không có tên người."""
    ds = phieu_mo()
    return {'yc': {p['yc_id']: p['tk'] for p in ds if p['yc_id']}, 'chuyen': [{'tk': p['tk'], 'tu': p['tu_tk'], 'nhanh': 'viec/' + p['nhanh'], 'viec': p['viec'], 'luc': p['luc']} for p in ds if p['nhanh']], 'thu_tu': _rieng()['thu_tu']}


# ---------- Ghi ----------
def _tk(v):
    if not isinstance(v, str) or v not in G.TK:
        raise Loi('Chọn tài khoản nhận việc')
    return v


def _luu(ham):
    with ghi() as c:
        d = _rieng()
        ham(d)
        c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps(d, ensure_ascii=False)))


def giao(uid, b):
    """Việc mới: vào Duyệt việc ở ngăn đã duyệt, vì chính người duyệt viết ra, kèm phiếu ghi ai làm."""
    tk, viec = _tk(b.get('tk')), chuoi(b.get('viec'), 2000)
    if len(viec) < 5:
        raise Loi('Ghi rõ việc cần làm')
    xong, khong = chuoi(b.get('xong_khi'), 600), chuoi(b.get('khong_dung'), 600)
    hoi = '\n'.join(filter(None, (viec, xong and 'Xong khi: ' + xong, khong and 'Không đụng: ' + khong)))
    i = yc_sua.them(uid, hoi, 3, 'hang')['id']
    with ghi() as c:
        p = chen(c, 'dp_phieu', {'tk': tk, 'yc_id': i, 'viec': viec[:300], 'xong_khi': xong, 'khong_dung': khong, 'boi': uid, 'luc': bay_gio()})
        nhat_ky(uid, 'Sổ yêu cầu', f'Giao YC-{i} cho {tk}')
    return {'id': p, 'yc': f'YC-{i}', 'tk': tk}


def chuyen(uid, b):
    """{ds: [{ma, tk}]}: chuyển việc đang dở. Người nhận làm tiếp đúng nhánh cũ. Phiếu chưa có nhánh thì đổi người ngay trên phiếu."""
    ds = b.get('ds')
    if not isinstance(ds, list) or not 1 <= len(ds) <= 20 or not all(isinstance(d, dict) for d in ds):
        raise Loi('Chọn việc cần chuyển')
    co, so = {v['ma']: v for v in tong()['viec'] if v['cd'] < LUOT}, 0
    sha = G.da_biet()['ref']
    with ghi() as c:
        for d in ds:
            v, tk = co.get(d.get('ma') if isinstance(d.get('ma'), str) else ''), _tk(d.get('tk'))
            if not v:
                raise Loi('Có việc đã qua bước kiểm hoặc không còn. Tải lại trang', 409)
            if tk == v['tk']:
                continue
            if v['ma'].startswith('p') and v['ma'][1:].isdigit():
                c.execute("UPDATE dp_phieu SET tk=?,tu_tk='',luc=? WHERE id=? AND tt='cho'", (tk, bay_gio(), v['id_phieu']))
            else:
                c.execute("UPDATE dp_phieu SET tt='huy' WHERE nhanh=? AND tt='cho'", (v['ma'],))
                if m := re.search(r'-yc-(\d+)(?:-|$)', v['ma']):  # phiếu gốc đi theo nhánh, kẻo hai người cùng được giao
                    c.execute("UPDATE dp_phieu SET tk=?,tu_tk='' WHERE yc_id=? AND tt='cho'", (tk, int(m[1])))
                if tk != v['ma'][:2]:  # trả về đúng chủ nhánh thì chỉ cần bỏ phiếu chuyển
                    chen(c, 'dp_phieu', {'tk': tk, 'tu_tk': v['ma'][:2], 'nhanh': v['ma'], 'sha': sha.get('viec/' + v['ma'], ''), 'viec': f"Làm tiếp nhánh viec/{v['ma']}, đọc phiếu trong nhánh đó", 'boi': uid, 'luc': bay_gio()})
            nhat_ky(uid, 'Sổ yêu cầu', f"Chuyển {v['ma']} từ {v['tk']} sang {tk}")
            so += 1
    return {'so': so}


def thu_phieu(uid, b):
    p = one(nen.db().execute("SELECT * FROM dp_phieu WHERE id=? AND tt='cho'", (so_nguyen(b.get('id')),)))
    if not p:
        raise Loi('Phiếu này không còn', 404)
    with ghi() as c:
        c.execute("UPDATE dp_phieu SET tt='huy' WHERE id=?", (p['id'],))
        if p['yc_id']:
            cu = rows(c.execute("SELECT id,khoa,nguon,tt FROM yc_muc WHERE id=? AND tt IN('hang','gui')", (p['yc_id'],)))
            c.execute("UPDATE yc_muc SET tt='tam' WHERE id=? AND tt IN('hang','gui')", (p['yc_id'],))
            yc_ls_ghi.ghi_doi(c, cu, 'tam', uid, bay_gio())
        nhat_ky(uid, 'Sổ yêu cầu', f"Thu phiếu {p['id']} của {p['tk']}")
    return {'so': 1}


def token(uid, b):
    tk, m = _tk(b.get('tk')), b.get('muc')
    if type(m) is not int or m not in TOKEN:
        raise Loi('Chọn mức token')
    _luu(lambda d: d['token'].update({tk: {'muc': m, 'luc': bay_gio()}}))
    return {'tk': tk, 'muc': m}


def xep(uid, b):
    ds = b.get('ds')
    if not isinstance(ds, list) or len(ds) > 60 or not all(isinstance(m, str) and re.fullmatch(r'[a-z0-9-]{1,70}', m) for m in ds):
        raise Loi('Thứ tự chưa đúng')
    _luu(lambda d: d.update(thu_tu=list(dict.fromkeys(ds))))
    return {'so': len(ds)}


VIEC = {'giao': giao, 'chuyen': chuyen, 'thu': thu_phieu, 'token': token, 'xep': xep}


@route('GET', '/tt/api/phong-lap-trinh/dieu-phoi', vai=('chu',))
def xem(x):
    """-> {luc, doc, loi, dau, chang, tk, viec, hang, can, cai, may, ten_token, vua}, xem DOC.md. ?viec=<câu>: chỉ trả {tk, vi} gợi ý giao ai."""
    _quyen(x)
    if x.q.get('viec') is not None:
        return goi_y(x.q['viec'], tong()['tk'])
    G._xem[0] = G.time.monotonic()
    return tong()


@route('GET', '/tt/api/phong-lap-trinh/dieu-phoi/nhip', vai=('chu',))
def nhip(x):
    """-> {dau}. Màn hỏi 3 giây một lần; có người hỏi thì CRM mới đọc GitHub dày."""
    _quyen(x)
    G._xem[0] = G.time.monotonic()
    return {'dau': dau()}


@route('POST', '/tt/api/phong-lap-trinh/dieu-phoi', vai=('chu',))
def lam(x):
    """{viec: giao, tk, viec_lam, xong_khi?, khong_dung?} | {viec: chuyen, ds} | {viec: thu, id} | {viec: token, tk, muc} | {viec: xep, ds}."""
    _quyen(x)
    b = dict(x.body)
    k = b.get('viec')
    if not isinstance(k, str) or k not in VIEC:
        raise Loi('Việc cần làm chưa đúng')
    b['viec'] = b.get('viec_lam')
    return VIEC[k](x.user['id'], b)
