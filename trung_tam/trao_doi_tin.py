"""Chat nội bộ: đọc, gửi, sửa, thả icon, chủ đề, chuyển tiếp, tìm. Ghim, xóa, thu hồi ở trao_doi_ghim."""
import json
import re
import secrets

from . import chan_don, nen, nv_ai_nghe, thong_bao, trao_doi_du_an, trao_doi_link, trao_doi_ngoai
from . import trao_doi as T
from . import trao_doi_bao as B
from .nen import Loi, bay_gio, chuoi, ghi, one, route, rows, so_nguyen
from .trao_doi_anh import anh_gui
from .trao_doi_chuong import bao_nhac
from .trao_doi_ghim import cac_tin

TRANG = 40
ICON = '👍 ❤️ 😂 😮 😢 🙏 👏 🎉 🔥 ✅ 👀 🙌 💯 💪 🚀 ⭐ 👌 🤝 😍 😊 😁 😅 🤔 😴 😡 👎 ❌ ❗ ❓ ⏰ 📌 📞 📦 💰 🎁 🌸 ☕ 🍻'.split()


def _qua_nhanh(uid, nd=''):
    """Chặn gửi dồn, lặp cùng một nội dung, gọi cả nhóm liên tục."""
    chan_don.qua(uid, 'tin', 1, nd or None)
    if 'all' in T.NHAC.findall(nd):
        chan_don.qua(uid, 'ca_nhom')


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
    return T.xep_tin(rows(nen.db().execute('SELECT * FROM tc_tin WHERE id=?', (tid,))), uid)[0]


# ---------- Đọc ----------
@route('GET', '/tt/api/tc/tin')
def ds(x):
    """Tin của một phòng, cũ trước mới sau. ?p=; truoc= hoặc sau=<mã tin> để xem thêm; quanh=<mã tin> để nhảy tới một tin."""
    p = T.trong_phong(x.user['id'], so_nguyen(x.q.get('p'), 'Cuộc trò chuyện'))
    if x.q.get('truoc_nap') != '1':  # truoc_nap=1: trình duyệt tải sẵn, người dùng chưa mở phòng này
        B.thay(x.user['id'], p['id'])
    dau = f'SELECT * FROM tc_tin t WHERE t.phong_id=? AND {T.CHINH} AND {T.CON_}'

    def lay(them, sap, *ts):
        return rows(x.db.execute(f'{dau} {them} ORDER BY t.id {sap} LIMIT {TRANG + 1}', (p['id'], x.user['id'], *ts)))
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
    return {'ds': T.xep_tin(ds_, x.user['id']), 'truoc': con_truoc, 'sau': con_sau}


@route('GET', '/tt/api/tc/chu-de')
def chu_de(x):
    """Một chủ đề: tin gốc và mọi trả lời. Tin gốc đã xóa ở phía mình thì chỉ còn dấu an, vẫn đọc được các trả lời."""
    uid = x.user['id']
    g, _ = T.tin_cua(uid, so_nguyen(x.q.get('goc'), 'Tin'), goc=True)
    an = x.db.execute('SELECT 1 FROM tc_an WHERE tk_id=? AND tin_id=?', (uid, g['id'])).fetchone()
    if g['goc_id'] and not an:  # tin gốc có trước lúc vào nhóm thì xep_tin tự che nội dung
        g = one(x.db.execute('SELECT * FROM tc_tin WHERE id=?', (g['goc_id'],)))
    tl = rows(x.db.execute(f'SELECT * FROM (SELECT * FROM tc_tin t WHERE goc_id=? AND {T.CON_} ORDER BY id DESC LIMIT 500) ORDER BY id', (g['id'], uid)))
    if an and not tl:
        raise Loi('Bạn đã xóa tin này ở phía mình', 404)
    return {'goc': T.xep_tin([g], uid)[0], 'ds': T.xep_tin(tl, uid)}


@route('GET', '/tt/api/tc/chu-de-cua-toi')
def chu_de_cua_toi(x):
    """Các chủ đề tôi tham gia, có trả lời mới nhất lên trước. da=<dự án đang mở>: bỏ nhóm của dự án khác."""
    uid, (_, t) = x.user['id'], thong_bao.trang(x.q)
    bo = trao_doi_du_an.o_ngoai(uid, x.q.get('da'))
    ds_ = rows(x.db.execute(f"""SELECT c.goc_id,MAX(t.id) cuoi,SUM(t.id>c.doc_den AND t.tk_id IS NOT c.tk_id AND t.xoa='') chua FROM tc_chu_de c CROSS JOIN tc_tin t ON t.goc_id=c.goc_id
        JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=c.tk_id AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
        WHERE c.tk_id=? AND {T.CON} AND p.id NOT IN({T.dau_hoi(bo)}) GROUP BY c.goc_id ORDER BY cuoi DESC LIMIT 21 OFFSET ?""", (uid, *bo, (t - 1) * 20)))
    con, ds_ = len(ds_) > 20, ds_[:20]
    ids = [r['goc_id'] for r in ds_]
    tin = {i['id']: i for i in T.xep_tin(rows(x.db.execute(f"SELECT * FROM tc_tin WHERE id IN({T.dau_hoi(ids + ids)})", ids + [r['cuoi'] for r in ds_])), uid)}
    return {'ds': [{'goc': tin[r['goc_id']], 'cuoi': tin[r['cuoi']], 'chua': r['chua']} for r in ds_], 'con': con}


@route('GET', '/tt/api/tc/tim')
def tim(x):
    """Tìm không cần dấu trong mọi cuộc trò chuyện của tôi, hoặc chỉ trong phòng p. da=<dự án đang mở>: bỏ nhóm của dự án khác."""
    q = T.bo_dau(chuoi(x.q.get('q'), 80))
    if len(q) < 2:
        return {'ds': []}
    chan_don.qua(x.user['id'], 'tim')
    pid = T.trong_phong(x.user['id'], so_nguyen(x.q['p'], 'Cuộc trò chuyện'))['id'] if x.q.get('p') else 0
    bo = [] if pid else trao_doi_du_an.o_ngoai(x.user['id'], x.q.get('da'))
    mau = '%' + re.sub(r'([\\%_])', r'\\\1', q) + '%'
    return {'ds': T.xep_tin(rows(x.db.execute(f"""SELECT t.* FROM tc_tin t JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
        WHERE t.xoa='' AND t.kieu<>'dong' AND t.tim LIKE ? ESCAPE '\\' AND {T.CON} {'AND t.phong_id=?' if pid else ''} AND p.id NOT IN({T.dau_hoi(bo)}) ORDER BY t.id DESC LIMIT 50""", (x.user['id'], mau, *([pid] if pid else []), *bo))), x.user['id'])}


@route('POST', '/tt/api/tc/xem')
def xem(x):
    """Đã xem tới tin den của phòng p; chua=true: đánh dấu chưa đọc từ tin den. {goc, den}: đã xem chủ đề."""
    b, uid, den = x.body, x.user['id'], so_nguyen(x.body.get('den'), 'Tin')
    if b.get('goc'):
        g, p = T.tin_cua(uid, so_nguyen(b['goc'], 'Tin'), goc=True)
        with ghi() as d:
            r = d.execute('SELECT doc_den FROM tc_chu_de WHERE goc_id=? AND tk_id=?', (g['id'], uid)).fetchone()
            if not r or r[0] >= den:
                return {'so': T.so_chua(uid)}
            n = T.stt(d)
            d.execute('UPDATE tc_chu_de SET doc_den=?,doc_stt=? WHERE goc_id=? AND tk_id=?', (den, n, g['id'], uid))
            d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (n, g['id']))
            ai = {r[0] for r in d.execute('SELECT DISTINCT tk_id FROM tc_tin WHERE goc_id=? AND id<=? AND tk_id IS NOT NULL', (g['id'], den))}
        B.tra_roi(x, lambda: T.danh_thuc(ai | {uid}))
        _xong_nhac(uid, p['id'])
        return {'so': T.so_chua(uid)}
    p = T.trong_phong(uid, so_nguyen(b.get('p'), 'Cuộc trò chuyện'))
    B.thay(uid, p['id'])
    chua = b.get('chua') is True
    cuoi = x.db.execute('SELECT COALESCE(MAX(id),0) FROM tc_tin WHERE phong_id=?', (p['id'],)).fetchone()[0]
    moi = min(den, cuoi) - int(chua)
    if chua or moi > p['doc_den']:
        with ghi() as d:
            n = T.stt(d)
            d.execute('UPDATE tc_tv SET doc_den=?,nhan_den=MAX(nhan_den,?),xem_stt=?,doc_stt=? WHERE phong_id=? AND tk_id=?', (moi, moi, n, n, p['id'], uid))
            ai = {r[0] for r in d.execute('SELECT DISTINCT tk_id FROM tc_tin WHERE phong_id=? AND id>? AND id<=? AND tk_id IS NOT NULL', (p['id'], min(moi, p['doc_den']), max(moi, p['doc_den'])))}
        B.tra_roi(x, lambda: T.danh_thuc(ai | {uid}, xem=n))
        if not chua:
            _xong_nhac(uid, p['id'])
    return {'so': T.so_chua(uid)}


def _xong_nhac(uid, pid):
    """Đã đọc trong chat thì tin nhắc tên trên chuông tự hết."""
    nen.db().execute("UPDATE tb_tin SET doc=? WHERE tai_khoan_id=? AND doc='' AND gop=?", (bay_gio(), uid, f'tc:{pid}'))


# ---------- Gửi ----------
def khoa_gui(v):
    """Khóa do trình duyệt sinh cho một lần gửi: mạng chậm bấm lại vẫn là một tin."""
    if not isinstance(v, str) or not re.fullmatch(r'[a-z0-9]{10,40}', v):
        raise Loi('Tin gửi lên chưa đúng, tải lại trang rồi gửi lại')
    return v


def _nguoi_nhan_con(x, p):
    if p['kieu'] == 'rieng':
        kia = [int(i) for i in p['cap'].split(':') if int(i) != x.user['id']]
        if kia and not x.db.execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (kia[0],)).fetchone():
            raise Loi('Người này không còn dùng CRM nên không nhận được tin')


def _trich(uid, p, v):
    """Mã tin được trả lời kèm trích dẫn: phải ở đúng phòng này, người gửi đang xem được, chưa thu hồi."""
    if not v:
        return None
    g, pg = T.tin_cua(uid, so_nguyen(v, 'Tin'))
    if pg['id'] != p['id'] or g['xoa'] or g['kieu'] == 'dong':
        raise Loi('Tin bạn trả lời đã thu hồi. Bỏ phần trích dẫn rồi gửi lại')
    return g['id']


@route('POST', '/tt/api/tc/gui')
def gui(x):
    """{p, nd, anh: [[mã, rộng, cao]], goc, ca_nhom, trich, khoa, khan}. khan=true: kêu ngay cả khi người nhận ngoài ca; ở nhóm phải nhắc tên. trich: tin được trả lời, hiện thành đoạn trích trên tin mới.
    khoa: chuỗi ngẫu nhiên của trình duyệt, gửi lại cùng khóa thì không thành hai tin."""
    b, uid = x.body, x.user['id']
    if b.get('tu') not in (None, uid):  # tu: người đã soạn tin. Thẻ khác vừa đăng nhập người khác thì tin chờ của người trước không thành tin của người sau
        raise Loi('Trình duyệt này đã đăng nhập tài khoản khác nên tin chưa gửi. Đăng nhập lại đúng tài khoản rồi bấm gửi lại', 409)
    p = T.trong_phong(uid, so_nguyen(b.get('p'), 'Cuộc trò chuyện'))
    khoa = khoa_gui(b.get('khoa'))
    cu = one(x.db.execute('SELECT id FROM tc_tin WHERE tk_id=? AND khoa=?', (uid, khoa)))
    if cu:
        return {'tin': _xem(uid, cu['id'])}
    _nguoi_nhan_con(x, p)
    anh_ = anh_gui(b.get('anh') or [])
    nd = _loi_tin(b.get('nd'), bool(anh_))
    goc = None
    if b.get('goc'):
        g, pg = T.tin_cua(uid, so_nguyen(b['goc'], 'Tin'), goc=True)
        if pg['id'] != p['id'] or g['xoa'] or g['kieu'] == 'dong':
            raise Loi('Tin gốc đã thu hồi nên không trả lời được')
        goc = g['goc_id'] or g['id']
    trich = _trich(uid, p, b.get('trich'))
    khan = b.get('khan') is True
    _qua_nhanh(uid, nd)
    if khan:
        chan_don.qua(uid, 'khan')
    with ghi() as d:
        if d.execute('SELECT 1 FROM tc_tin WHERE tk_id=? AND khoa=?', (uid, khoa)).fetchone():  # hai lượt gửi lại tới cùng lúc
            tid, nhac = d.execute('SELECT id FROM tc_tin WHERE tk_id=? AND khoa=?', (uid, khoa)).fetchone()[0], []
        else:
            tid, nhac = T.ghi_tin(d, p['id'], uid, nd, goc=goc, ca_nhom=goc and b.get('ca_nhom') is True, anh=anh_, khoa=khoa, trich=trich, khan=khan)
            if khan and not nhac and p['kieu'] == 'nhom':
                raise Loi('Tin khẩn trong nhóm phải nhắc tên người cần xem ngay')
        trong = T.nguoi_trong(p['id'], d)
    trao_doi_link.nhan(x, [tid])
    B.tra_roi(x, lambda: (T.danh_thuc(trong), bao_nhac(x, p, tid, nhac, khan), nhac and nv_ai_nghe.sau(tid)))
    return {'tin': _xem(uid, tid)}


@route('POST', '/tt/api/tc/sua')
def sua(x):
    from . import trao_doi_viec
    t, p = T.tin_cua(x.user['id'], so_nguyen(x.body.get('id'), 'Tin'))
    if t['tk_id'] != x.user['id'] or t['xoa'] or t['kieu'] not in ('tin', 'viec') or t['chuyen']:
        raise Loi('Chỉ sửa được tin của chính bạn, chưa thu hồi và không phải tin chuyển tiếp', 403)
    nd = _loi_tin(x.body.get('nd'), bool(x.db.execute('SELECT 1 FROM tc_anh WHERE tin_id=?', (t['id'],)).fetchone()))
    if nd != t['nd']:
        chan_don.qua(x.user['id'], 'sua')
        with ghi() as d:
            cu = {r[0] for r in d.execute('SELECT tk_id FROM tc_nhac WHERE tin_id=?', (t['id'],))}
            d.execute('UPDATE tc_tin SET nd=?,sua=?,tim=?,stt=? WHERE id=?', (nd, bay_gio(), T.bo_dau(T.chu_thuong(nd)), T.stt(d), t['id']))
            nhac = T.ghi_nhac(d, t['id'], nd, T.nguoi_trong(p['id'], d), x.user['id'], t['trich_id'])
            if t['goc_id']:
                d.executemany('INSERT OR IGNORE INTO tc_chu_de(goc_id,tk_id,doc_den) VALUES(?,?,?)', [(t['goc_id'], i, t['id'] - 1) for i in nhac])
            if t['kieu'] == 'viec':
                trao_doi_viec.doi_ten(d, t, nd)
        trao_doi_link.nhan(x, [t['id']])
        T.danh_thuc(T.nguoi_trong(p['id']))
        bao_nhac(x, p, t['id'], set(nhac) - cu, bool(t['khan']))
    return {'tin': _xem(x.user['id'], t['id'])}


@route('POST', '/tt/api/tc/icon')
def tha_icon(x):
    from . import viec_phan_hoi
    t, p = T.tin_cua(x.user['id'], so_nguyen(x.body.get('id'), 'Tin'))
    i, co = x.body.get('icon'), x.body.get('co')
    if i not in ICON or not isinstance(co, bool) or t['xoa'] or t['kieu'] == 'dong':
        raise Loi('Không thả được icon này')
    chan_don.qua(x.user['id'], 'sua')
    with ghi() as d:
        # mỗi người chỉ giữ một icon trên một tin: thả icon khác là thay icon cũ, bỏ icon là bỏ hết
        cu = {r[0] for r in d.execute('SELECT icon FROM tc_icon WHERE tin_id=? AND tk_id=?', (t['id'], x.user['id']))}
        doi = cu != {i} if co else i in cu
        if doi:
            d.execute('DELETE FROM tc_icon WHERE tin_id=? AND tk_id=?', (t['id'], x.user['id']))
            if co:
                d.execute('INSERT INTO tc_icon VALUES(?,?,?,?)', (t['id'], i, x.user['id'], bay_gio()))
            d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), t['id']))
            if co and t['kieu'] == 'viec':
                viec_phan_hoi.tra_tin(d, t['id'], x.user['id'])
    if doi:
        B.tra_roi(x, lambda: T.danh_thuc(T.nguoi_trong(p['id'])))
    return {'tin': _xem(x.user['id'], t['id'])}


@route('POST', '/tt/api/tc/chuyen')
def chuyen(x):
    """Chuyển tiếp tin id, hoặc các tin ds của một phòng (cũ trước mới sau), sang các phòng `phong` và người `nguoi`, kèm lời nhắn kem. khoa: như ở gui.
    ra_ngoai=true: người gửi đã đồng ý đưa tin nội bộ sang phòng có người ngoài công ty."""
    from .trao_doi_phong import ds_nguoi, phong_rieng
    b, uid = x.body, x.user['id']
    ds_, p = cac_tin(uid, b, 20)
    if any(t['xoa'] or t['kieu'] == 'dong' for t in ds_):
        raise Loi('Tin này không chuyển tiếp được')
    ph, ng = b.get('phong') or [], ds_nguoi(b.get('nguoi') or [], 10)
    if not isinstance(ph, list) or not 0 < len(ph) + len(ng) <= 10:
        raise Loi('Chọn từ 1 đến 10 nơi để chuyển tới')
    noi = [T.trong_phong(uid, so_nguyen(i, 'Cuộc trò chuyện')) for i in ph]
    for i in noi:
        _nguoi_nhan_con(x, i)
    trao_doi_du_an.chuyen_duoc(p, ng, noi)
    trao_doi_ngoai.chuyen_ra(p, noi, b.get('ra_ngoai') is True)
    kem = _loi_tin(b.get('kem'), True)
    khoa = khoa_gui(b['khoa']) if b.get('khoa') else secrets.token_hex(10)
    da = lambda d: [r[0] for r in d.execute('SELECT DISTINCT phong_id FROM tc_tin WHERE tk_id=? AND khoa>=? AND khoa<?', (uid, khoa + '-', khoa + '.'))]  # noqa: E731
    _qua_nhanh(uid, kem)
    chan_don.qua(uid, 'chuyen', (len(noi) + len(ng)) * len(ds_))
    ten = T.ten_nguoi({t['tk_id'] for t in ds_ if t['tk_id']} | {int(i) for t in ds_ for i in T.NHAC.findall(t['nd']) if i != 'all'})
    anh_, gui_ = {}, []
    for r in x.db.execute(f"SELECT tin_id,ma,rong,cao FROM tc_anh WHERE tin_id IN({T.dau_hoi(ds_)}) ORDER BY tin_id,so", [t['id'] for t in ds_]):
        anh_.setdefault(r[0], []).append(tuple(r)[1:])
    for t in ds_:
        tu = json.loads(t['chuyen']) if t['chuyen'] and t['kieu'] == 'tin' and '"duong"' not in t['chuyen'] else {'ten': ten.get(t['tk_id'], 'Hệ thống') if t['tk_id'] else 'Hệ thống CRM', 'noi': p['ten'] if p['kieu'] == 'nhom' else '', 'luc': t['luc']}
        gui_.append((T.chu_thuong(t['nd'], ten)[:T.DAI], json.dumps(tu, ensure_ascii=False), anh_.get(t['id'], [])))  # tên đã thành chữ, để không nhắc lại người trong nhóm cũ
    nhac, moi = [], []
    with ghi() as d:
        trao_doi_du_an.chuyen_duoc(p, ng, noi)
        ids = da(d)
        for pid in [] if ids else dict.fromkeys([i['id'] for i in noi] + [phong_rieng(d, uid, i) for i in ng]):
            for i, (nd, tu, a) in enumerate(gui_):
                moi.append(T.ghi_tin(d, pid, uid, nd, chuyen=tu, anh=a, khoa=f'{khoa}-{pid}-{i}')[0])
            if kem:
                nhac.append((pid, *T.ghi_tin(d, pid, uid, kem)))
        ids = ids or da(d)
    trao_doi_link.nhan(x, moi + [i[1] for i in nhac])
    B.tra_roi(x, lambda: T.danh_thuc({i for pid in ids for i in T.nguoi_trong(pid)}))
    for pid, tid, ai in (i for i in nhac if i[2]):
        bao_nhac(x, T.trong_phong(uid, pid), tid, ai)
    return {'phong': T.xep_phong(uid, ids)}
