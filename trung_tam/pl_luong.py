"""Việc của Phòng phát triển hệ thống đang ở chặng nào, ai giữ, từ lúc nào (thẻ Đầu vào, pl_dau_vao.py).

Mỗi việc đúng một ngăn. Ngăn lấy từ hai nguồn, nguồn có tin mới hơn thì theo:
- Quyết định đã ghi: ngăn ở Duyệt việc và trạng thái ở Sổ yêu cầu.
- Nhịp đội báo về (pc_phien, pc_luong của phong_claude.py): luồng nhắc mã YC-<số> hoặc mã dòng sổ của việc, hoặc phiên chỉ nhận đúng một việc đó.
Không có nhịp thì không đoán: việc ghi là đang làm mà quá P.IM phút không có tin thì vẫn ở ngăn Đội đang làm nhưng `song` là sai.
Đã giao hay đã chép lệnh không có nghĩa là có người làm. Việc giao quá yc_nhan.HAN phút mà chưa từng có dấu vết nào, hoặc việc im quá BO giờ, thì sang ngăn Chưa ai làm. Dấu vết: nhịp đội báo, lúc đội đọc việc, bước ghi trong sổ, phần mã mới trên nhánh (pl_git.py)."""
import collections
import datetime as dt
import hashlib
import os
import re

from . import cau_truc, lo_trinh as LT, nen, phong_claude as P, pl_git, so_loi, so_yeu_cau as S, yc_anh, yc_duyet, yc_nhan
from .nen import bay_gio, hom_nay, lui_ngay, route, rows

# (mã, tên, chính: nằm trên dòng chảy một chiều; phụ thì đứng riêng, nhẹ hơn). Thứ tự này là thứ tự việc đi qua
NGAN = (('duyet', 'Chờ bạn duyệt', 1), ('san', 'Sẵn sàng giao', 1), ('chep', 'Đã chép lệnh', 1), ('dang', 'Đội đang làm', 1), ('vuong', 'Đang vướng', 1), ('len', 'Chờ đưa lên', 1), ('bo', 'Chưa ai làm', 0), ('sau', 'Để sau', 0), ('ma', 'Từ cấu trúc mã', 0))
CUA = {'hang': 'san', 'moi': 'duyet', 'cho_ban': 'duyet', 'ma': 'ma', 'gui': 'chep', 'dang': 'dang', 'vuong': 'vuong', 'cho_len': 'len', 'tam': 'sau'}
LAU = {'duyet': 48, 'san': 24, 'chep': 24, 'dang': 24, 'vuong': 4, 'len': 24}  # quá bấy nhiêu giờ ở một chặng là lâu
XONG_NGAY = 7
BO = 3  # việc đã giao, đang làm mà quá bấy nhiêu giờ không có phần mã hay tin mới thì coi là không ai làm
DOC_MA = 60  # phút: lần đọc kho mã gần nhất cũ hơn thì không biết có phần mã mới hay không
_MA = re.compile(r'YC-\d{1,9}(?!\d)')
_DONG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)+')
_so = [None, '']  # sổ đang giữ -> dấu của nó. Sổ chỉ đổi khi lên bản nên tính một lần


def _moc():
    """Nhịp nhận trước giờ này là đã im."""
    return (dt.datetime.now() - dt.timedelta(minutes=P.IM)).isoformat(timespec='seconds')


# ---------- Nhịp đội báo ----------
def _nhip():
    """({mã việc hoặc mã dòng sổ: [luồng]}, {mã phiên: [luồng]}, {mã phiên: phiên}). Luồng có thêm `song`: phiên của nó còn báo."""
    d, moc = nen.db(), _moc()
    phien = {p['ma']: p | {'song': p['tt'] == 'chay' and p['nhan'] >= moc} for p in rows(d.execute('SELECT ma,tt,nhan FROM pc_phien LIMIT ?', (P.GIU_PHIEN,)))}
    theo, cua = collections.defaultdict(list), collections.defaultdict(list)
    for r in rows(d.execute('SELECT phien,ma,ten,buoc,tu,luc,ghi FROM pc_luong LIMIT ?', (P.GIU_PHIEN * P.TRAN['luong'],))):
        p = phien.get(r['phien'])
        r |= {'song': bool(p and p['song']), 'nhan': p['nhan'] if p else r['luc']}
        cua[r['phien']].append(r)
        chu = f"{r['ma']} {r['ten']} {r['ghi']}"
        for m in {*_MA.findall(chu.upper()), *_DONG.findall(chu)}:
            theo[m].append(r)
    return theo, cua, phien


def _cua_viec(v, nhip, mot):
    """(các luồng của việc, phiên nhận việc). Luồng cũ hơn lần đổi ngăn gần nhất là của lượt làm trước, không tính."""
    theo, cua, phien = nhip
    p = phien.get(v['phien'].rsplit('/', 1)[-1]) if v.get('phien') else None
    ds = {(r['phien'], r['ma']): r for m in (v['ma'], *v.get('cac_ma', ()), *v.get('cac_dong', ())) for r in theo.get(m, ())}
    if p and v['phien'] in mot:
        ds |= {(r['phien'], r['ma']): r for r in cua[p['ma']]}
    tu = v['luc'][:16] if v['noi'] == 'duyet' else ''
    return [r for r in ds.values() if r['luc'][:16] >= tu], p


def _ai(r):
    from . import phong_lap_trinh as PLT  # tệp đó đọc lại tệp này
    ma, ten, suy = PLT.cua_ai(r)
    return {'buoc': r['buoc'], 'viec': ten} | ({} if suy else {'ai': ma})  # không có thẻ [mã agent] thì để trống, không đoán


def xep_ngan(v, nhip, mot=()):
    """Thêm cho việc: ngan, tu (lúc vào chặng, '' là không rõ), song (đang có tin thật), tin (lúc có tin cuối), lam: {buoc, viec, ai?}, ghi (câu đội báo khi vướng)."""
    ngan, tu = CUA[v['tt']], v.get('tu') or v['luc']
    kq = {'ngan': ngan, 'tu': tu, 'song': False, 'tin': '', 'lam': None, 'ghi': ''}
    if v['tt'] in ('moi', 'tam', 'cho_ban', 'cho_len', 'ma'):  # quyết định của người, hoặc sổ đã ghi làm xong: nhịp không đổi được
        return v | kq
    luong, p = _cua_viec(v, nhip, mot)
    song = [r for r in luong if r['buoc'] in P.LAM and r['song']]
    dung = [r for r in luong if r['buoc'] in ('loi', 'cho')]
    xong = [r for r in luong if r['buoc'] in P.XONG]
    im = [r for r in luong if r['buoc'] in P.LAM and not r['song']]
    moi = lambda ds: max(ds, key=lambda r: r['luc'])  # noqa: E731
    if song:
        r = moi(song)
        kq |= {'ngan': 'dang', 'tu': tu if ngan == 'dang' or v.get('phien') else min(x['tu'] for x in song), 'song': True, 'tin': r['nhan'], 'lam': _ai(r)}
    elif dung:
        r = moi(dung)
        kq |= {'ngan': 'vuong', 'tu': r['luc'], 'tin': r['nhan'], 'lam': _ai(r), 'ghi': r['ghi']}
    elif p and p['tt'] == 'loi':
        kq |= {'ngan': 'vuong', 'tu': p['nhan'], 'tin': p['nhan'], 'ghi': 'Phiên báo lỗi'}
    elif xong and not im and v['tt'] != 'vuong':
        r = moi(xong)
        kq |= {'ngan': 'len', 'tu': r['luc'], 'tin': r['nhan']}
    elif v['tt'] == 'gui' and (v.get('phien') or im) or v['tt'] == 'dang':
        doc = v.get('nhan', '') if v.get('nhan', '')[:1].isdigit() else ''  # lúc đúng phiên được giao đọc việc, xem yc_nhan.py
        co = [r['nhan'] for r in im] + ([p['nhan']] if p else []) + ([doc] if doc else [])
        tin = max(co + ([v['luc']] if v.get('phien') else []), default=tu)
        kq |= {'ngan': 'dang', 'tin': tin, 'vang': v['tt'] == 'gui' and not co and v.get('nhan') not in ('mo', 'la'), 'song': bool(p and p['song']) or bool(v.get('phien')) and v.get('luc_moi', v['luc']) >= _moc()}
    return v | kq


def _phan_ma():
    """{tên nhánh: giờ đẩy cuối}, hoặc None khi CRM chưa đọc được kho mã: lúc đó không biết nhánh có phần mới hay không."""
    b = pl_git.da_biet()
    if b['loi'] or b['luc'] < (dt.datetime.now() - dt.timedelta(minutes=DOC_MA)).isoformat(timespec='seconds'):
        return None
    return {t: pl_git._gio(n['luc']).isoformat(timespec='seconds') for t, n in b['nhanh'].items()} | {t: n['luc'] for t, n in b.get('phien', {}).items() if n['luc']}


def _lui(phut):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='minutes')


def bo_do(v, nhanh, ma):
    """Việc đã giao, đã chép lệnh hoặc ghi là đang làm mà không có dấu vết ai làm thì sang Chưa ai làm, kèm lần cuối có tin. nhanh: {mã dòng sổ: nhánh}; ma: _phan_ma()."""
    vang = v.pop('vang', False) and not v.get('co_chep')  # lệnh chép tay thì chờ tới BO giờ, người dán lệnh không báo về
    if v['ngan'] not in ('dang', 'chep') or v['song']:
        return v
    n = nhanh.get(v['ma'], '')
    cua_so = {nhanh[i] for i in (v['ma'], *v.get('cac_dong', ())) if nhanh.get(i)}
    ma_yc = '|'.join(m.lower() for m in {*v.get('cac_ma', ()), *([v['ma']] if v['noi'] == 'duyet' else ())})
    if ma is None and (n.startswith(('viec/', 'claude/')) or v.get('phien') and not vang):
        return v
    cua = [g[:16] for t, g in (ma or {}).items() if t in cua_so or ma_yc and re.search(rf'[/-](?:{ma_yc})(?:-|$)', t)]  # mọi mã của dòng gộp, không chỉ mã đứng đầu
    tin = max([max(v['tin'], v['tu'], v.get('luc_moi', ''))[:16], *cua])
    han = yc_nhan.HAN if vang and not cua else BO * 60
    if tin >= _lui(han):
        return v
    ghi = 'Đã giao nhưng chưa thấy đội làm gì' if vang and not cua else 'Đã chép lệnh nhưng chưa thấy ai làm' if v['ngan'] == 'chep' else f'Quá {BO} giờ không có phần mã hay tin mới'
    if v['noi'] == 'duyet' and any(t.startswith('claude/') and t != n and t not in nhanh.values() and not re.search(r'[/-]yc-\d', t) and g[:16] >= _lui(BO * 60) for t, g in (ma or {}).items()):
        ghi += '. Có phiên Claude vừa đẩy mã mà không ghi làm việc nào, mở phiên xem trước khi đưa về'
    return v | {'ngan': 'bo', 'ten_tt': 'Chưa ai làm', 'tu': tin, 'tin': tin, 'ghi': ghi}


def gan(ds):
    """Xếp ngăn cho mọi việc. Phiên chỉ nhận một việc thì mọi luồng của phiên là của việc đó."""
    nhanh, ma = {d['id']: d.get('ma') or '' for d in S.doc()}, _phan_ma()
    nhip, dem = _nhip(), collections.Counter(v['phien'] for v in ds if v.get('phien'))
    mot = {p for p, n in dem.items() if n == 1}
    return [bo_do(xep_ngan(v, nhip, mot), nhanh, ma) for v in ds]


def da_xong():
    """Số yêu cầu trong sổ giao trong XONG_NGAY ngày qua đã xong, đúng số dòng khi mở Sổ yêu cầu lọc như vậy."""
    tu = lui_ngay(XONG_NGAY - 1)[:10]
    return sum(d['tt'] == 'xong' and d['kieu'] == 'yeu_cau' and d['luc'][:10] >= tu for d in map(S.da_len, S.doc()))


# ---------- Dấu: có gì đổi không ----------
def _dau_so():
    ds = S.doc()
    if _so[0] is not ds:
        _so[:] = [ds, hashlib.blake2b(repr([(d['id'], d['tt'], d.get('duyet'), *([d.get('van_de'), d.get('giai_phap')] if d['tt'] == 'cho_ban' else ())) for d in ds]).encode(), digest_size=8).hexdigest()]
    return _so[1]


# Nối thành một chuỗi ngay trong SQLite, nhanh gấp mấy lần lấy từng dòng ra Python. Phiên còn báo thì không kể giờ báo, kẻo phút nào cũng thành có đổi
_DAU = (("SELECT group_concat(id||tt||doi||'|'||gui||'|'||phien||'|'||uu||sua||'|'||lan||luc||nhan||(tt='gui' AND gui>=?)||(tt='gui' AND gui>=?),'~') FROM (SELECT * FROM yc_muc WHERE tt IN('moi','hang','gui','tam') ORDER BY id LIMIT ?)", ('moc', 'han', LT.TOI_DA_MUC)),
        ("SELECT json_remove(gia_tri,'$.luc') FROM rieng WHERE khoa='pl_git'", ()),  # nhánh vừa có phần mã mới thì ngăn đổi theo
        ("SELECT COUNT(*)||'|'||MAX(id)||'|'||MAX(doi) FROM yc_muc", ()),
        ("SELECT group_concat(ma||'|'||tt||CASE WHEN nhan>=? THEN '' ELSE nhan END,'~') FROM (SELECT * FROM pc_phien ORDER BY ma LIMIT ?)", ('moc', P.GIU_PHIEN)),
        ("SELECT group_concat(phien||'|'||ma||'|'||ten||'|'||buoc||luc||ghi,'~') FROM (SELECT * FROM pc_luong ORDER BY phien,ma LIMIT ?)", (P.GIU_PHIEN * P.TRAN['luong'],)))


# Thẻ Duyệt việc: các ô đếm, danh sách, lần lấy tài liệu cuối, ảnh đang lấy
_DAU_DUYET = ("SELECT group_concat(id||tt||doi||'|'||gui||'|'||phien||'|'||nhan||'|'||uu||sua||'|'||lan||loai,'~') FROM (SELECT * FROM yc_muc WHERE tt IN('moi','hang','gui','tam') ORDER BY id)",
              "SELECT group_concat(k,'~') FROM (SELECT tt||COUNT(*)||'|'||MAX(id)||'|'||MAX(doi)||'|'||MAX(sua)||'|'||SUM(uu)||'|'||SUM(lan) k FROM yc_muc GROUP BY tt)",
              "SELECT group_concat(khoa||gia_tri,'~') FROM (SELECT * FROM rieng WHERE khoa GLOB 'yc_gom*' OR khoa GLOB 'yc_giao*' ORDER BY khoa)",
              "SELECT group_concat(khoa||tt||moc||duong||ly,'~') FROM (SELECT * FROM yc_tro_ly ORDER BY khoa)",
              "SELECT COUNT(*)||'|'||MAX(id)||'|'||SUM(an)||'|'||SUM(tu='doc')||'|'||SUM(rong) FROM yc_anh")


def dau_duyet():
    """Dấu của mọi thứ thẻ Duyệt việc hiện ra."""
    d, h = nen.db(), hashlib.blake2b(f'{_dau_so()}|{so_loi.BAN}|{yc_anh.tinh_trang()}'.encode(), digest_size=9)
    for cau in _DAU_DUYET:
        h.update(repr(d.execute(cau).fetchone()[0]).encode())
    return h.hexdigest()


@route('GET', '/tt/api/phong-lap-trinh/duyet/nhip', vai=('chu',))
def nhip_duyet(x):
    """-> {dau}. Thẻ Duyệt việc hỏi 3 giây một lần, dấu khác mới lấy lại danh sách."""
    yc_duyet._quyen(x)
    return {'dau': dau_duyet()}


def dau():
    """Dấu của mọi thứ màn Đầu vào hiện ra. Hai lần hỏi cùng dấu là không có gì đổi. Chỉ đọc các cột ngắn, không dựng danh sách."""
    d, moc = nen.db(), {'moc': _moc(), 'han': _lui(yc_nhan.HAN)}
    h = hashlib.blake2b(f'{_dau_so()}|{so_loi.BAN}|{bay_gio()[:13]}|'.encode(), digest_size=9)
    try:
        h.update(str(os.stat(cau_truc.TEP).st_mtime_ns).encode())
    except OSError:
        h.update(b'chua')
    for cau, ts in _DAU:
        r = d.execute(cau, [moc.get(t, t) for t in ts]).fetchone()
        h.update(repr(r and r[0]).encode())
    return h.hexdigest()
