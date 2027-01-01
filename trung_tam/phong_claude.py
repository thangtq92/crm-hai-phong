"""Phòng làm việc của Claude (màn #phong-claude): Claude đang làm gì, luồng nào tới bước nào, việc gì chờ người giao việc, bản nào sắp lên.

Hai nguồn: phần Claude tự báo (POST .../nhip, xác thực bằng Khóa báo tiến độ, chỉ ghi được tiến độ) và phần thật có sẵn trong CRM
(Sổ yêu cầu, Duyệt việc, bản đang chạy), phần sau luôn có kể cả khi Claude chưa báo gì. Chỉ người xem được Sổ yêu cầu mới xem được màn này."""
import collections
import datetime as dt
import json
import re

from . import doi_lap_trinh as DOI, goi_thue, golive, len_ban, lo_trinh, nen, phong_viec as V, so_yeu_cau as S, yc_duyet as Y
from .nen import Loi, bay_gio, chuoi, lui_ngay, route, rows
from .xem_tu_xa import Khoa, con_han

KHOA = Khoa('phong_claude_khoa', 'hpn_', 'Khóa báo tiến độ', 30, 'X-Nhip-Key')
KHOA.loi_ghi('/tt/api/phong-claude/nhip')
LON = 65_536  # byte một lần báo
TRAN = {'phien': 12, 'luong': 120, 'vua': 40, 'chay': 60}  # số dòng một lần báo, cũng là số dòng trả ra
GIU_CHAY, MA_CHAY = 90, re.compile(r'[0-9a-f]{16}')  # số ngày giữ lượt agent chạy thật, dạng mã băm của một lượt
CAN_XEM, GIU_NGAY, GIU_PHIEN, GIU_VUA, IM = 12, 7, 60, 5000, 10  # IM: quá chừng này phút không báo là cũ
TT = ('chay', 'nghi', 'xong', 'loi')
LAM, XONG = ('doc', 'viet', 'kiem', 'day', 'soat'), ('ghep', 'xong')
BUOC = (*LAM, *XONG, 'loi', 'cho')
KIEU = ('yeu_cau', 'viet', 'kiem', 'ghep', 'golive', 'loi')
O_DUYET, O_GOLIVE = '#so-yeu-cau?tab=duyet', '#suc-khoe?the=golive'


SAU = []  # việc chạy sau mỗi lần đội báo tiến độ, ở luồng riêng: nv_ai tự ghi vào đây


def khoi_tao():
    nen.db().executescript("""
CREATE TABLE IF NOT EXISTS pc_phien(ma TEXT PRIMARY KEY, ten TEXT NOT NULL, tt TEXT NOT NULL, chay INTEGER NOT NULL, xong INTEGER NOT NULL, tong INTEGER NOT NULL, luc TEXT NOT NULL, nhan TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS pc_luong(phien TEXT NOT NULL, ma TEXT NOT NULL, ten TEXT NOT NULL, buoc TEXT NOT NULL, tu TEXT NOT NULL, luc TEXT NOT NULL, ghi TEXT NOT NULL, PRIMARY KEY(phien,ma)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS pc_vua(luc TEXT NOT NULL, kieu TEXT NOT NULL, chu TEXT NOT NULL, phien TEXT NOT NULL, PRIMARY KEY(luc,kieu,chu,phien)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS pc_chay(id TEXT PRIMARY KEY, ma TEXT NOT NULL, tu TEXT NOT NULL, den TEXT NOT NULL, nhan TEXT NOT NULL) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS pc_chay_tu ON pc_chay(tu); CREATE INDEX IF NOT EXISTS pc_chay_ma ON pc_chay(ma,tu);""")


# ---------- Kiểm thân gửi ----------
def _chu(v, dai, ten, can=False):
    if v is not None and not isinstance(v, str):
        raise Loi(f'{ten} phải là chữ')
    s = ' '.join(chuoi((v or '').encode('utf-8', 'ignore').decode(), 2000).split())[:dai]
    if can and not s:
        raise Loi(f'Thiếu {ten}')
    return s


def _so(v, ten):
    if v is not None and (type(v) is not int or not 0 <= v <= 1_000_000):
        raise Loi(f'{ten} phải là số không âm')
    return v or 0


def _trong(v, ds, ten):
    if not isinstance(v, str) or v not in ds:
        raise Loi(f'{ten} chưa đúng')
    return v


def _gio(v, ten, thay=''):
    """Giờ Việt Nam tới giây. Giờ có múi thì đổi về giờ máy chủ. thay: dùng khi bỏ trống, không có thì bắt buộc phải gửi."""
    if not v and thay:
        return thay
    try:
        g = dt.datetime.fromisoformat(v)
        g = g.astimezone().replace(tzinfo=None) if g.tzinfo else g
        if g < dt.datetime.now() + dt.timedelta(minutes=5):  # chừa phần đồng hồ hai máy lệch nhau
            return g.isoformat(timespec='seconds')
    except (TypeError, ValueError, OverflowError):
        pass
    raise Loi(f'{ten} chưa đúng, cần dạng 2026-12-29T08:30:00')


def _ds(b, ten):
    ds = b.get(ten) or []
    if not isinstance(ds, list) or any(not isinstance(r, dict) for r in ds):
        raise Loi(f'{ten} phải là danh sách')
    if len(ds) > TRAN[ten]:
        raise Loi(f'{ten} tối đa {TRAN[ten]} dòng mỗi lần')
    return ds


def _o(b, ten):
    v = b.get(ten)
    if v is not None and not isinstance(v, dict):
        raise Loi(f'{ten} chưa đúng kiểu')
    return v


def _doc_chay(b, nay):
    """Lượt agent chạy thật do máy ghi (ban-cat/agent_chay.py). Mã agent lạ thì để trống là chưa rõ vai, không từ chối cả lần gửi."""
    co, kq = {v['ma'] for v in DOI.VAI}, {}
    for r in _ds(b, 'chay'):
        ma, tu, den = _chu(r.get('ma'), 30, 'mã agent'), _gio(r.get('tu'), 'Giờ agent bắt đầu'), r.get('den') and _gio(r['den'], 'Giờ agent xong') or ''
        if not isinstance(r.get('id'), str) or not MA_CHAY.fullmatch(r['id']) or den and den < tu:
            raise Loi('Lượt agent chạy chưa đúng')
        kq[r['id']] = {'id': r['id'], 'ma': ma if ma in co else '', 'tu': tu, 'den': den, 'nhan': nay}
    return list(kq.values())


def doc_than(tho):
    """Byte gửi lên -> {phien, luong, vua, chay, kiem?, ghep?} đã kiểm kiểu, cắt độ dài. Trường lạ bị bỏ."""
    try:
        b = json.loads(tho)
    except (ValueError, RecursionError):
        b = None
    if not isinstance(b, dict):
        raise Loi('Dữ liệu gửi lên chưa đúng')
    nay = bay_gio()
    phien = [{'ma': _chu(r.get('ma'), 80, 'mã phiên', True), 'ten': _chu(r.get('ten'), 80, 'tên phiên', True), 'tt': _trong(r.get('tt'), TT, 'Tình trạng phiên'),
              **{k: _so(r.get(k), k) for k in ('chay', 'xong', 'tong')}, 'luc': _gio(r.get('luc'), 'Giờ của phiên', nay)} for r in _ds(b, 'phien')]
    luong = []
    for r in _ds(b, 'luong'):
        luc = _gio(r.get('luc'), 'Giờ của luồng', nay)
        luong.append({'ma': _chu(r.get('ma'), 80, 'mã luồng', True), 'phien': _chu(r.get('phien'), 80, 'phiên của luồng', True), 'ten': _chu(r.get('ten'), 80, 'tên luồng', True),
                      'buoc': _trong(r.get('buoc'), BUOC, 'Bước của luồng'), 'tu': _gio(r.get('tu'), 'Giờ bắt đầu', luc), 'luc': luc, 'ghi': _chu(r.get('ghi'), 200, 'ghi chú')})
    ma = {r['ma'] for r in phien}
    if len(ma) != len(phien) or len({(r['phien'], r['ma']) for r in luong}) != len(luong):
        raise Loi('Có phiên hoặc luồng trùng mã')
    if any(r['phien'] not in ma for r in luong):
        raise Loi('Có luồng thuộc phiên không nằm trong lần gửi này')
    kq = {'phien': phien, 'luong': luong, 'vua': [{'luc': _gio(r.get('luc'), 'Giờ của việc vừa xong'), 'kieu': _trong(r.get('kieu'), KIEU, 'Kiểu việc'), 'chu': _chu(r.get('chu'), 200, 'nội dung', True),
                                                 'phien': _chu(r.get('phien'), 80, 'phiên')} for r in _ds(b, 'vua')], 'chay': _doc_chay(b, nay)}
    if k := _o(b, 'kiem'):
        kq['kiem'] = {t: _so(k.get(t), t) for t in ('dang', 'dat', 'hong')} | {'ghi': _chu(k.get('ghi'), 200, 'ghi chú kiểm')}
    if g := _o(b, 'ghep'):
        kq['ghep'] = {'so': _so(g.get('so'), 'số phần ghép'), 'ban': _chu(g.get('ban'), 20, 'số bản')}
    return kq


# ---------- Lưu, đọc phần Claude báo ----------
def _bao(d):
    r = d.execute("SELECT gia_tri FROM rieng WHERE khoa='phong_claude'").fetchone()
    return json.loads(r[0]) if r else {}


def luu(b):
    """Phiên có tên trong lần gửi thì thay trọn phiên và luồng của nó; vua nối thêm, dòng trùng bỏ qua. Tin chỉ có lượt chạy thì không nói gì về việc, nên giữ nguyên bao_luc."""
    nay, moc = bay_gio(), lui_ngay(GIU_NGAY)
    with nen.ghi() as d:
        d.executemany('DELETE FROM pc_luong WHERE phien=?', [(r['ma'],) for r in b['phien']])
        d.executemany('INSERT OR REPLACE INTO pc_phien(ma,ten,tt,chay,xong,tong,luc,nhan) VALUES(:ma,:ten,:tt,:chay,:xong,:tong,:luc,:nhan)', [r | {'nhan': nay} for r in b['phien']])
        d.executemany('INSERT INTO pc_luong(phien,ma,ten,buoc,tu,luc,ghi) VALUES(:phien,:ma,:ten,:buoc,:tu,:luc,:ghi)', b['luong'])
        them = sum(d.execute('INSERT OR IGNORE INTO pc_vua(luc,kieu,chu,phien) VALUES(:luc,:kieu,:chu,:phien)', r).rowcount for r in b['vua'] if r['luc'] >= moc)
        d.execute('DELETE FROM pc_vua WHERE luc<?', (moc,))
        d.execute('DELETE FROM pc_vua WHERE (luc,kieu,chu,phien) IN(SELECT luc,kieu,chu,phien FROM pc_vua ORDER BY luc DESC LIMIT -1 OFFSET ?)', (GIU_VUA,))
        d.execute('DELETE FROM pc_phien WHERE nhan<? OR ma NOT IN(SELECT ma FROM pc_phien ORDER BY nhan DESC,luc DESC LIMIT ?)', (moc, GIU_PHIEN))
        d.execute('DELETE FROM pc_luong WHERE phien NOT IN(SELECT ma FROM pc_phien)')
        d.executemany("INSERT INTO pc_chay(id,ma,tu,den,nhan) VALUES(:id,:ma,:tu,:den,:nhan) ON CONFLICT(id) DO UPDATE SET ma=CASE WHEN excluded.ma='' THEN ma ELSE excluded.ma END,den=MAX(den,excluded.den),nhan=excluded.nhan", b['chay'])
        d.execute('DELETE FROM pc_chay WHERE tu<? OR id IN(SELECT id FROM pc_chay ORDER BY tu DESC LIMIT -1 OFFSET ?)', (lui_ngay(GIU_CHAY), GIU_VUA))
        d.execute("INSERT OR REPLACE INTO rieng VALUES('phong_claude',?)", (json.dumps(_bao(d) | ({'bao_luc': nay} if b['phien'] or b['vua'] or 'kiem' in b or 'ghep' in b else {}) | {k: b[k] for k in ('kiem', 'ghep') if k in b}),))
    if SAU and b['luong']:
        from .trao_doi_bao import lam_sau
        for f in SAU:
            lam_sau(f)
    return {'ok': True, 'luc': nay, 'them': them}


def phien_luong():
    """(phiên, luồng, đếm). Phiên im quá IM phút thì không còn coi là đang chạy, luồng của nó vẫn giữ bước báo lần cuối."""
    d, im, ngay = nen.db(), (dt.datetime.now() - dt.timedelta(minutes=IM)).isoformat(timespec='seconds'), lui_ngay(1)
    ps = rows(d.execute("SELECT * FROM pc_phien ORDER BY tt='chay' AND nhan>=? DESC,nhan DESC,luc DESC,ma LIMIT ?", (im, TRAN['phien'])))
    ls = rows(d.execute('SELECT l.*,p.nhan FROM pc_luong l JOIN pc_phien p ON p.ma=l.phien ORDER BY l.buoc IN(\'xong\',\'ghep\'),l.luc DESC,l.ma LIMIT ?', (GIU_PHIEN * TRAN['luong'],)))
    song = {p['ma'] for p in ps if p['tt'] == 'chay' and p['nhan'] >= im}
    dem = {p['ma']: collections.Counter() for p in ps}
    co = {r['phien'] for r in ls}  # phiên có gửi luồng: chỉ đếm những luồng đang liệt kê, kể cả khi đó là 0
    hien = [r for r in ls if r['phien'] in dem and (r['buoc'] not in XONG or r['luc'] >= ngay)]
    for r in hien:
        dem[r['phien']][r['buoc'] in XONG and 'xong' or r['buoc'] in LAM and r['phien'] in song and 'chay' or r['buoc']] += 1
    phien = []
    for p in ps:
        n = dem[p['ma']]
        so = {'chay': n['chay'], 'xong': n['xong'], 'tong': n.total()} if p['ma'] in co else {'chay': p['chay'] if p['ma'] in song else 0, 'xong': p['xong'], 'tong': p['tong']}
        phien.append({'ma': p['ma'], 'ten': p['ten'], 'tt': p['tt'] if p['tt'] != 'chay' or p['ma'] in song else 'nghi', **so, 'luc': p['luc']})
    tom = {'phien': len(song), 'dang_lam': sum(p['chay'] for p in phien), 'xong': sum(r['buoc'] in XONG for r in hien), 'hong': sum(r['buoc'] == 'loi' for r in hien)}
    return phien, [{k: r[k] for k in ('ma', 'phien', 'ten', 'buoc', 'tu', 'luc', 'ghi')} for r in hien], tom


# ---------- Phần thật có sẵn trong CRM ----------
def viec_gap():
    """Mã các việc mức Gấp còn chờ duyệt hoặc chờ làm. Nhân viên chọn Gấp chỉ là đề nghị, duyệt rồi mới tính."""
    return {Y.ma(r['id']) for r in nen.db().execute("SELECT id FROM yc_muc WHERE uu=1 AND (tt='hang' AND khoa NOT IN(SELECT khoa FROM yc_tro_ly) OR tt='moi' AND nguon<>'nv') LIMIT ?", (lo_trinh.TOI_DA_MUC,))}


def yeu_cau():
    """{moi, duyet, gap, ban}: gap là việc gấp còn chờ duyệt hoặc chờ làm; ban là dòng Chờ bạn trong sổ chưa có ở Duyệt việc."""
    mo = lo_trinh._mo()
    dem = collections.Counter(d['tt'] for d in mo)
    gap = viec_gap()
    return {'moi': dem['moi'], 'duyet': dem['hang'], 'gap': sum(d['ma'] in gap for d in mo), 'ban': dem['cho_ban']}


def _gio_ban(luc):
    try:
        return dt.datetime.strptime(luc[:16], '%d/%m/%Y %H:%M').isoformat()
    except ValueError:
        return ''


def cac_ban():
    """Các bản đã lên, mới nhất trước: [{so, luc, tom, moi, sua}], hai số sau là số cập nhật, số lỗi đã sửa."""
    return [{'so': b['so'], 'luc': _gio_ban(b['luc']), 'tom': b['tom'], **{k: sum(v['loai'] == k for v in b['viec']) for k in ('moi', 'sua')}} for g in lo_trinh.da_lam() for b in g['ban']]


def golive_nay(ds):
    """({ban, luc, cho, tt}, câu nói vì sao vướng)."""
    t = len_ban.tinh_trang()
    cho = str((t.get('moi') or {}).get('so') or '') if len_ban.phai_duyet(t) else ''
    vuong = str(t.get('vuong') or t.get('loi') or (t.get('chay') == 'hong' and t.get('ket')) or '')
    tt = 'dang_len' if t and (len_ban.dang_cho() or len_ban.dang_lam(t)) else 'vuong' if vuong else 'cho_duyet' if cho else 'yen'
    return {'ban': ds[0]['so'] if ds else '', 'luc': ds[0]['luc'] if ds else '', 'cho': cho, 'tt': tt}, vuong


def vua_nhip(ds_ban):
    """(40 việc mới nhất, 48 số của 24 giờ qua): việc Claude báo, yêu cầu trong sổ, bản đã lên."""
    moc = lui_ngay(GIU_NGAY)
    ds = rows(nen.db().execute('SELECT luc,kieu,chu,phien FROM pc_vua WHERE luc>=? ORDER BY luc DESC LIMIT ?', (moc, GIU_VUA)))
    ds += [{'luc': d['luc'] + ':00', 'kieu': 'yeu_cau', 'chu': _chu(d['hoi'], 200, ''), 'phien': d['phien']} for d in S.doc() if d['kieu'] == 'yeu_cau' and d['luc'] >= moc]
    ds += [{'luc': b['luc'], 'kieu': 'golive', 'chu': _chu(f"Đã lên bản {b['so']}. {b['tom']}", 200, ''), 'phien': ''} for b in ds_ban if b['luc'] >= moc]
    ds.sort(key=lambda r: r['luc'], reverse=True)
    nay, nhip = dt.datetime.now(), [0] * 48
    for r in ds:
        o = 47 - max(0, int((nay - dt.datetime.fromisoformat(r['luc'])).total_seconds() // 1800))
        if o >= 0:
            nhip[o] += 1
    return ds[:TRAN['vua']], nhip


def can_xem(luong, kiem, yc, gl, vuong, cu, bao_luc):
    ds = [('do', f'Bản mới chưa lên được: {vuong}', O_GOLIVE)] if gl['tt'] == 'vuong' else []
    ds += [('do', f"{r['ten']}: {r['ghi'] or 'đang lỗi'}", '#phong-claude') for r in luong if r['buoc'] == 'loi']
    ds += [('do', f"{kiem['hong']} lượt kiểm hỏng{'. ' + kiem['ghi'] if kiem['ghi'] else ''}", '#phong-claude')] if kiem['hong'] else []
    ds += [('do', f"{yc['gap']} việc gấp chưa làm", O_DUYET)] if yc['gap'] else []
    ds += [('vang', f"Bản {gl['cho']} chờ bạn duyệt", O_GOLIVE)] if gl['cho'] else []
    ds += [('vang', f"{yc['moi']} yêu cầu chờ bạn duyệt", O_DUYET)] if yc['moi'] else []
    ds += [('vang', f"{yc['ban']} việc trong sổ chờ bạn trả lời, chưa đưa sang Duyệt việc", '#so-yeu-cau?tt=cho_ban')] if yc['ban'] else []
    ds += [('vang', f"{r['ten']}: {r['ghi'] or 'đang chờ'}", '#phong-claude') for r in luong if r['buoc'] == 'cho']
    ds += [('vang', f'Claude chưa báo gì từ {bao_luc[11:16]} ngày {bao_luc[8:10]}/{bao_luc[5:7]}', '#phong-claude')] if cu and bao_luc else []
    ds.sort(key=lambda r: r[0] != 'do')
    return [{'muc': m, 'chu': c[:200], 'dich': o} for m, c, o in ds[:CAN_XEM]]


def da_cu(bao_luc):
    return not bao_luc or bao_luc < (dt.datetime.now() - dt.timedelta(minutes=IM)).isoformat(timespec='seconds')


def tong():
    nay, bao, k = bay_gio(), _bao(nen.db()), KHOA.doc()
    bao_luc, ds_ban, yc = bao.get('bao_luc', ''), cac_ban(), yeu_cau()
    cu = da_cu(bao_luc)
    phien, luong, tom = phien_luong()
    gl, vuong = golive_nay(ds_ban)
    kiem = bao.get('kiem') or {'dang': 0, 'dat': 0, 'hong': 0, 'ghi': ''}
    vua, nhip = vua_nhip(ds_ban)
    return {'luc': nay, 'bao_luc': bao_luc, 'cu': cu, 'tom': tom | {'cho_ban': yc['moi'] + yc['ban'] + bool(gl['cho'])}, 'phien': phien, 'luong': luong[:TRAN['luong']],
            'chang': {'yeu_cau': {t: yc[t] for t in ('moi', 'duyet', 'gap')}, 'lam': {'so': tom['dang_lam'], 'luong': len(luong)}, 'kiem': kiem, 'ghep': bao.get('ghep') or {'so': 0, 'ban': ''}, 'golive': gl},
            'bien': V.so_bien(bao, cu, yc, gl, ds_ban, tom, luong), 'vua': vua, 'nhip': nhip, 'can_xem': can_xem(luong, kiem, yc, gl, vuong, cu, bao_luc), 'khoa': {'co': con_han(k), 'han': k.get('het', '')}}


def viec(bien, ma):
    """Sự vụ của một biển, tối đa V.TRAN dòng. so của phien rút từ chính phiên đó."""
    bao, ds_ban = _bao(nen.db()), cac_ban()
    bao_luc, (phien, luong, tom), (gl, vuong) = bao.get('bao_luc', ''), phien_luong(), golive_nay(ds_ban)
    ds, het = V.danh_sach(bien, ma, luong, phien, viec_gap() if bien == 'nguoi' else (), vuong, ds_ban)
    p = next((p for p in phien if p['ma'] == ma), None) if bien == 'phien' else None
    so = [V._so(k, t, p[k]) for k, t in (('chay', 'Đang chạy'), ('xong', 'Xong'), ('tong', 'Tất cả'))] if p else V.so_bien(bao, da_cu(bao_luc), yeu_cau(), gl, ds_ban, tom, luong)[bien]
    return {'luc': bay_gio(), 'bao_luc': bao_luc, 'so': so, 'ds': ds[:V.TRAN], 'tong': len(ds), 'het': het}


# ---------- Đường gọi ----------
@route('GET', '/tt/api/phong-claude', vai=('chu',))
def xem(x):
    """-> {luc, bao_luc, cu, tom, phien, luong, chang, bien, vua, nhip, can_xem, khoa, may_chu}, xem DOC.md."""
    if goi_thue.LA_KHACH or not S.duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)
    from . import nhip_song, phong_ai  # nạp trong hàm: hai tệp này cũng lấy số của Phòng Claude
    return tong() | {'may_chu': phong_ai.may_chu(nhip_song.so_lieu(True))}


@route('GET', '/tt/api/phong-claude/viec', vai=('chu',))
def xem_viec(x):
    """?bien=nguoi|api|kho|sao|may|phien&phien= -> {luc, bao_luc, so:[{k, ten, so, dich}], ds:[{chu, phu, luc, dich, muc}], tong, het}."""
    if goi_thue.LA_KHACH or not S.duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)
    if x.q.get('bien') not in V.BIEN:
        raise Loi('Biển này chưa đúng')
    return viec(x.q['bien'], chuoi(x.q.get('phien') or '', 80))


@route('GET', '/tt/api/phong-claude/khoa', vai=('chu',))
def tinh_trang(x):
    """-> {duoc, co, tao, het, dung}."""
    return KHOA.tinh_trang(x)


@route('POST', '/tt/api/phong-claude/khoa', vai=('chu',))
def dat(x):
    """{viec: tao|bo, mat_khau} -> {khoa?}."""
    return KHOA.dat(x)


@route('POST', '/tt/api/phong-claude/nhip', mo=True, raw=LON)
def nhip(x):
    """Cần dòng X-Nhip-Key: <khóa báo tiến độ>, hoặc Authorization: Bearer <khóa đó>. {phien, luong, kiem, ghep, vua, chay} -> {ok, luc, them}. Khóa này chỉ ghi được tiến độ."""
    KHOA.kiem(x)
    return luu(doc_than(x.raw))
