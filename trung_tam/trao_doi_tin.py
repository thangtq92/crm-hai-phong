"""Chat nội bộ: đọc, gửi, sửa, thu hồi, thả icon, chủ đề, chuyển tiếp, tìm, ảnh."""
import json
import os
import re
import threading
import time

from . import anh as kho
from . import nen, thong_bao
from . import trao_doi as T
from .nen import Loi, Tep, bay_gio, chuoi, ghi, one, route, rows, so_nguyen

TRANG = 40
ANH_NANG = 1024 * 1024  # 1 MB một ảnh
ANH_TIN = 6             # ảnh một tin
ANH_NGAY = 200          # ảnh một người gửi mỗi ngày
THU_MUC = os.path.join(kho.THU_MUC, 'chat')  # nằm trong kho ảnh nên bản sao lưu tự có; /tt/anh không đọc tới thư mục con
ICON = '👍 ❤️ 😂 😮 😢 🙏 👏 🎉 🔥 ✅ 👀 🙌 💯 💪 🚀 ⭐ 👌 🤝 😍 😊 😁 😅 🤔 😴 😡 👎 ❌ ❗ ❓ ⏰ 📌 📞 📦 💰 🎁 🌸 ☕ 🍻'.split()
_kho = kho._m.Kho(Loi)
_nhip, _khoa = {}, threading.Lock()


def _qua_nhanh(uid):
    """Chặn gửi dồn: 25 tin trong 10 giây."""
    nay = time.monotonic()
    with _khoa:
        ds = [t for t in _nhip.get(uid, []) if t > nay - 10]
        if len(ds) >= 25:
            raise Loi('Bạn gửi nhanh quá, chờ vài giây rồi gửi tiếp', 429)
        _nhip[uid] = ds + [nay]


def _loi_tin(v, trong_duoc=False):
    if v is not None and not isinstance(v, str):
        raise Loi('Nội dung tin chưa đúng')
    nd = chuoi((v or '').replace('\r\n', '\n').replace('\r', '\n'), T.DAI + 1)
    if len(nd) > T.DAI:
        raise Loi(f'Tin dài quá {T.DAI:,} chữ, chia làm nhiều tin'.replace(',', '.'))
    if not nd and not trong_duoc:
        raise Loi('Chưa có nội dung')
    return nd


def _xem(uid, tid):
    return T.xep_tin(rows(nen.db().execute('SELECT * FROM tc_tin WHERE id=?', (tid,))))[0]


# ---------- Đọc ----------
@route('GET', '/tt/api/tc/tin')
def ds(x):
    """Tin của một phòng, cũ trước mới sau. ?p=; truoc= hoặc sau=<mã tin> để xem thêm; quanh=<mã tin> để nhảy tới một tin."""
    p = T.trong_phong(x.user['id'], so_nguyen(x.q.get('p'), 'Cuộc trò chuyện'))
    dau = f'SELECT * FROM tc_tin t WHERE t.phong_id=? AND {T.CHINH}'

    def lay(them, sap, *ts):
        return rows(x.db.execute(f'{dau} {them} ORDER BY t.id {sap} LIMIT {TRANG + 1}', (p['id'], *ts)))
    con_truoc = con_sau = False
    if x.q.get('sau'):
        ds_ = lay('AND t.id>?', 'ASC', so_nguyen(x.q['sau'], 'Tin'))
        con_sau, ds_ = len(ds_) > TRANG, ds_[:TRANG]
    elif x.q.get('quanh'):
        i = so_nguyen(x.q['quanh'], 'Tin')
        a, b = lay('AND t.id<?', 'DESC', i), lay('AND t.id>=?', 'ASC', i)
        con_truoc, con_sau = len(a) > TRANG, len(b) > TRANG
        ds_ = a[:TRANG][::-1] + b[:TRANG]
    else:
        a = lay('AND t.id<?', 'DESC', so_nguyen(x.q['truoc'], 'Tin')) if x.q.get('truoc') else lay('', 'DESC')
        con_truoc, ds_ = len(a) > TRANG, a[:TRANG][::-1]
    return {'ds': T.xep_tin(ds_), 'truoc': con_truoc, 'sau': con_sau}


@route('GET', '/tt/api/tc/chu-de')
def chu_de(x):
    """Một chủ đề: tin gốc và mọi trả lời."""
    g, _ = T.tin_cua(x.user['id'], so_nguyen(x.q.get('goc'), 'Tin'))
    if g['goc_id']:
        g, _ = T.tin_cua(x.user['id'], g['goc_id'])
    return {'goc': T.xep_tin([g])[0], 'ds': T.xep_tin(rows(x.db.execute('SELECT * FROM (SELECT * FROM tc_tin WHERE goc_id=? ORDER BY id DESC LIMIT 500) ORDER BY id', (g['id'],))))}


@route('GET', '/tt/api/tc/chu-de-cua-toi')
def chu_de_cua_toi(x):
    """Các chủ đề tôi tham gia, có trả lời mới nhất lên trước."""
    uid, (_, t) = x.user['id'], thong_bao.trang(x.q)
    ds_ = rows(x.db.execute("""SELECT c.goc_id,MAX(t.id) cuoi,SUM(t.id>c.doc_den AND t.tk_id IS NOT c.tk_id AND t.xoa='') chua FROM tc_chu_de c JOIN tc_tin t ON t.goc_id=c.goc_id
        JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=c.tk_id AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
        WHERE c.tk_id=? GROUP BY c.goc_id ORDER BY cuoi DESC LIMIT 21 OFFSET ?""", (uid, (t - 1) * 20)))
    con, ds_ = len(ds_) > 20, ds_[:20]
    ids = [r['goc_id'] for r in ds_]
    tin = {i['id']: i for i in T.xep_tin(rows(x.db.execute(f"SELECT * FROM tc_tin WHERE id IN({T.dau_hoi(ids + ids)})", ids + [r['cuoi'] for r in ds_])))}
    return {'ds': [{'goc': tin[r['goc_id']], 'cuoi': tin[r['cuoi']], 'chua': r['chua']} for r in ds_], 'con': con}


@route('GET', '/tt/api/tc/tim')
def tim(x):
    """Tìm không cần dấu trong mọi cuộc trò chuyện của tôi, hoặc chỉ trong phòng p."""
    q = T.bo_dau(chuoi(x.q.get('q'), 80))
    if len(q) < 2:
        return {'ds': []}
    pid = T.trong_phong(x.user['id'], so_nguyen(x.q['p'], 'Cuộc trò chuyện'))['id'] if x.q.get('p') else 0
    mau = '%' + re.sub(r'([\\%_])', r'\\\1', q) + '%'
    return {'ds': T.xep_tin(rows(x.db.execute(f"""SELECT t.* FROM tc_tin t JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
        WHERE t.xoa='' AND t.kieu<>'dong' AND t.tim LIKE ? ESCAPE '\\' {'AND t.phong_id=?' if pid else ''} ORDER BY t.id DESC LIMIT 50""", (x.user['id'], mau, *([pid] if pid else [])))))}


@route('POST', '/tt/api/tc/xem')
def xem(x):
    """Đã xem tới tin den của phòng p; chua=true: đánh dấu chưa đọc từ tin den. {goc, den}: đã xem chủ đề."""
    b, uid, den = x.body, x.user['id'], so_nguyen(x.body.get('den'), 'Tin')
    if b.get('goc'):
        g, p = T.tin_cua(uid, so_nguyen(b['goc'], 'Tin'))
        with ghi() as d:
            r = d.execute('SELECT doc_den FROM tc_chu_de WHERE goc_id=? AND tk_id=?', (g['id'], uid)).fetchone()
            if not r or r[0] >= den:
                return {'so': T.so_chua(uid)}
            d.execute('UPDATE tc_chu_de SET doc_den=? WHERE goc_id=? AND tk_id=?', (den, g['id'], uid))
            d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), g['id']))
            ai = {r[0] for r in d.execute('SELECT DISTINCT tk_id FROM tc_tin WHERE goc_id=? AND id<=? AND tk_id IS NOT NULL', (g['id'], den))}
        T.danh_thuc(ai | {uid})
        _xong_nhac(uid, p['id'])
        return {'so': T.so_chua(uid)}
    p = T.trong_phong(uid, so_nguyen(b.get('p'), 'Cuộc trò chuyện'))
    chua = b.get('chua') is True
    cuoi = x.db.execute('SELECT COALESCE(MAX(id),0) FROM tc_tin WHERE phong_id=?', (p['id'],)).fetchone()[0]
    moi = min(den, cuoi) - int(chua)
    if chua or moi > p['doc_den']:
        with ghi() as d:
            d.execute('UPDATE tc_tv SET doc_den=?,nhan_den=MAX(nhan_den,?),stt=? WHERE phong_id=? AND tk_id=?', (moi, moi, T.stt(d), p['id'], uid))
            ai = {r[0] for r in d.execute('SELECT DISTINCT tk_id FROM tc_tin WHERE phong_id=? AND id>? AND id<=? AND tk_id IS NOT NULL', (p['id'], min(moi, p['doc_den']), max(moi, p['doc_den'])))}
        T.danh_thuc(ai | {uid})
        if not chua:
            _xong_nhac(uid, p['id'])
    return {'so': T.so_chua(uid)}


def _xong_nhac(uid, pid):
    """Đã đọc trong chat thì tin nhắc tên trên chuông tự hết."""
    nen.db().execute("UPDATE tb_tin SET doc=? WHERE tai_khoan_id=? AND doc='' AND gop=?", (bay_gio(), uid, f'tc:{pid}'))


# ---------- Gửi ----------
def _anh_gui(v):
    """[[mã, rộng, cao]] của ảnh đã tải lên."""
    if not isinstance(v, list) or len(v) > ANH_TIN:
        raise Loi(f'Mỗi tin tối đa {ANH_TIN} ảnh')
    kq = []
    for a in v:
        if not isinstance(a, list) or len(a) != 3 or not isinstance(a[0], str) or not kho._m.MA.fullmatch(a[0]) or any(type(i) is not int or not 0 < i < 30000 for i in a[1:]) or not os.path.isfile(os.path.join(THU_MUC, a[0])):
            raise Loi('Ảnh chưa gửi được, chọn lại ảnh')
        kq.append(tuple(a))
    return kq


def _nguoi_nhan_con(x, p):
    if p['kieu'] == 'rieng':
        kia = [int(i) for i in p['cap'].split(':') if int(i) != x.user['id']]
        if kia and not x.db.execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (kia[0],)).fetchone():
            raise Loi('Người này không còn dùng CRM nên không nhận được tin')


def bao_nhac(x, p, tid, nhac):
    """Người được nhắc tên mà đang không mở CRM thì có thêm tin ở chuông; người đang mở thì chat tự báo."""
    ai = set(nhac) - set(T.dang_mo())
    if ai:
        noi = f"nhóm {p['ten']}" if p['kieu'] == 'nhom' else 'tin nhắn riêng'
        thong_bao.bao('nhac_ten', ai, f"{x.user['ten']} nhắc tên bạn trong {noi}", '', f"chat-nb?p={p['id']}&tin={tid}", 'Mở chat', 'Chat nội bộ', gop=f"tc:{p['id']}", nhieu='{n} tin nhắc tên bạn trong ' + noi)


@route('POST', '/tt/api/tc/gui')
def gui(x):
    """{p, nd, anh: [[mã, rộng, cao]], goc, ca_nhom, khoa}. khoa: chuỗi ngẫu nhiên của trình duyệt, gửi lại cùng khóa thì không thành hai tin."""
    b, uid = x.body, x.user['id']
    p = T.trong_phong(uid, so_nguyen(b.get('p'), 'Cuộc trò chuyện'))
    khoa = b.get('khoa')
    if not isinstance(khoa, str) or not re.fullmatch(r'[a-z0-9]{10,40}', khoa):
        raise Loi('Tin gửi lên chưa đúng, tải lại trang rồi gửi lại')
    cu = one(x.db.execute('SELECT id FROM tc_tin WHERE tk_id=? AND khoa=?', (uid, khoa)))
    if cu:
        return {'tin': _xem(uid, cu['id'])}
    _nguoi_nhan_con(x, p)
    anh_ = _anh_gui(b.get('anh') or [])
    nd = _loi_tin(b.get('nd'), bool(anh_))
    goc = None
    if b.get('goc'):
        g, pg = T.tin_cua(uid, so_nguyen(b['goc'], 'Tin'))
        if pg['id'] != p['id'] or g['xoa'] or g['kieu'] == 'dong':
            raise Loi('Tin gốc đã thu hồi nên không trả lời được')
        goc = g['goc_id'] or g['id']
    _qua_nhanh(uid)
    with ghi() as d:
        if d.execute('SELECT 1 FROM tc_tin WHERE tk_id=? AND khoa=?', (uid, khoa)).fetchone():  # hai lượt gửi lại tới cùng lúc
            tid, nhac = d.execute('SELECT id FROM tc_tin WHERE tk_id=? AND khoa=?', (uid, khoa)).fetchone()[0], []
        else:
            tid, nhac = T.ghi_tin(d, p['id'], uid, nd, goc=goc, ca_nhom=goc and b.get('ca_nhom') is True, anh=anh_, khoa=khoa)
    T.danh_thuc(T.nguoi_trong(p['id']))
    bao_nhac(x, p, tid, nhac)
    return {'tin': _xem(uid, tid)}


@route('POST', '/tt/api/tc/sua')
def sua(x):
    t, p = T.tin_cua(x.user['id'], so_nguyen(x.body.get('id'), 'Tin'))
    if t['tk_id'] != x.user['id'] or t['xoa'] or t['kieu'] not in ('tin', 'viec') or t['chuyen']:
        raise Loi('Chỉ sửa được tin của chính bạn, chưa thu hồi và không phải tin chuyển tiếp', 403)
    nd = _loi_tin(x.body.get('nd'), bool(x.db.execute('SELECT 1 FROM tc_anh WHERE tin_id=?', (t['id'],)).fetchone()))
    if nd != t['nd']:
        with ghi() as d:
            cu = {r[0] for r in d.execute('SELECT tk_id FROM tc_nhac WHERE tin_id=?', (t['id'],))}
            d.execute('UPDATE tc_tin SET nd=?,sua=?,tim=?,stt=? WHERE id=?', (nd, bay_gio(), T.bo_dau(T.chu_thuong(nd)), T.stt(d), t['id']))
            nhac = T.ghi_nhac(d, t['id'], nd, T.nguoi_trong(p['id'], d), x.user['id'])
        T.danh_thuc(T.nguoi_trong(p['id']))
        bao_nhac(x, p, t['id'], set(nhac) - cu)
    return {'tin': _xem(x.user['id'], t['id'])}


@route('POST', '/tt/api/tc/thu-hoi')
def thu_hoi(x):
    """Người gửi thu hồi tin của mình; trưởng nhóm gỡ được tin của người khác trong nhóm. Ảnh cũng không xem được nữa."""
    t, p = T.tin_cua(x.user['id'], so_nguyen(x.body.get('id'), 'Tin'))
    if t['tk_id'] != x.user['id'] and not (p['kieu'] == 'nhom' and p['truong']):
        raise Loi('Chỉ người gửi hoặc trưởng nhóm thu hồi được tin này', 403)
    if t['kieu'] == 'dong':
        raise Loi('Dòng này không thu hồi được')
    with ghi() as d:
        d.execute("UPDATE tc_tin SET nd='',tim='',chuyen='',xoa=?,stt=? WHERE id=? AND xoa=''", (bay_gio(), T.stt(d), t['id']))
        for b in ('tc_anh', 'tc_icon', 'tc_nhac', 'tc_viec'):
            d.execute(f'DELETE FROM {b} WHERE tin_id=?', (t['id'],))
        if t['goc_id']:
            d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), t['goc_id']))
    T.danh_thuc(T.nguoi_trong(p['id']))
    return {'tin': _xem(x.user['id'], t['id'])}


@route('POST', '/tt/api/tc/icon')
def tha_icon(x):
    t, p = T.tin_cua(x.user['id'], so_nguyen(x.body.get('id'), 'Tin'))
    i, co = x.body.get('icon'), x.body.get('co')
    if i not in ICON or not isinstance(co, bool) or t['xoa'] or t['kieu'] == 'dong':
        raise Loi('Không thả được icon này')
    with ghi() as d:
        n = d.execute('INSERT OR IGNORE INTO tc_icon VALUES(?,?,?,?)', (t['id'], i, x.user['id'], bay_gio())) if co else d.execute('DELETE FROM tc_icon WHERE tin_id=? AND icon=? AND tk_id=?', (t['id'], i, x.user['id']))
        if n.rowcount:
            d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), t['id']))
    if n.rowcount:
        T.danh_thuc(T.nguoi_trong(p['id']))
    return {'tin': _xem(x.user['id'], t['id'])}


@route('POST', '/tt/api/tc/chuyen')
def chuyen(x):
    """Chuyển tiếp tin id sang các phòng `phong` và người `nguoi`, kèm lời nhắn kem."""
    from .trao_doi_phong import ds_nguoi, phong_rieng
    b, uid = x.body, x.user['id']
    t, p = T.tin_cua(uid, so_nguyen(b.get('id'), 'Tin'))
    if t['xoa'] or t['kieu'] == 'dong':
        raise Loi('Tin này không chuyển tiếp được')
    ph, ng = b.get('phong') or [], ds_nguoi(b.get('nguoi') or [], 10)
    if not isinstance(ph, list) or not 0 < len(ph) + len(ng) <= 10:
        raise Loi('Chọn từ 1 đến 10 nơi để chuyển tới')
    noi = [T.trong_phong(uid, so_nguyen(i, 'Cuộc trò chuyện')) for i in ph]
    for i in noi:
        _nguoi_nhan_con(x, i)
    kem = _loi_tin(b.get('kem'), True)
    _qua_nhanh(uid)
    tu = json.loads(t['chuyen']) if t['chuyen'] and t['kieu'] == 'tin' else {'ten': T.ten_nguoi([t['tk_id']]).get(t['tk_id'], 'Hệ thống') if t['tk_id'] else 'Hệ thống CRM', 'noi': p['ten'] if p['kieu'] == 'nhom' else '', 'luc': t['luc']}
    nd = T.chu_thuong(t['nd'])[:T.DAI]  # tên đã thành chữ, để không nhắc lại người trong nhóm cũ
    anh_, ids = [tuple(r) for r in x.db.execute('SELECT ma,rong,cao FROM tc_anh WHERE tin_id=? ORDER BY so', (t['id'],))], []
    with ghi() as d:
        for pid in dict.fromkeys([i['id'] for i in noi] + [phong_rieng(d, uid, i) for i in ng]):
            ids.append(pid)
            T.ghi_tin(d, pid, uid, nd, chuyen=json.dumps(tu, ensure_ascii=False), anh=anh_)
            if kem:
                T.ghi_tin(d, pid, uid, kem)
    T.danh_thuc({i for pid in ids for i in T.nguoi_trong(pid)})
    return {'phong': T.xep_phong(uid, ids)}


# ---------- Ảnh ----------
@route('POST', '/tt/api/tc/anh', raw=True)
def tai_anh(x):
    if x.raw[4:8] == b'ftyp' and x.raw[8:12] not in (b'heic', b'heix', b'mif1', b'avif') or x.raw[:4] == b'\x1aE\xdf\xa3':
        raise Loi('Chat không gửi được video. Hãy gửi link video')
    if len(x.raw) > ANH_NANG:
        raise Loi('Ảnh nặng quá 1 MB, thu nhỏ rồi gửi lại', 413)
    return {'ma': _kho.ghi_anh(THU_MUC, x.raw, x.q.get('nho', ''), x.user['id'], ANH_NGAY, ANH_NANG)}


@route('GET', '/tt/api/tc/anh')
def xem_anh(x):
    """Chỉ người ở trong phòng có tin mang ảnh này."""
    ma = x.q.get('ma') or ''
    if not x.db.execute("""SELECT 1 FROM tc_anh a JOIN tc_tin t ON t.id=a.tin_id AND t.xoa='' JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
            WHERE a.ma=? LIMIT 1""", (x.user['id'], ma)).fetchone():
        raise Loi('Không có ảnh', 404)
    d = _kho.doc_anh(THU_MUC, ma, x.q.get('nho') == '1')
    mime = kho._m.loai(d)
    f = Tep(f"anh-{ma[:8]}.{mime.split('/')[1].replace('jpeg', 'jpg')}", mime, d, xem=x.q.get('tai') != '1')
    f.giu = 'private, max-age=86400'
    return f
