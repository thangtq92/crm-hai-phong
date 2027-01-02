"""Phần chi tiết của phiếu giao việc: việc cha, việc con, mô tả, các bước nhỏ, trao đổi, việc của một nhóm chat, và phiếu mở từ việc trong chat.
Quyền giao và bốn bước vẫn ở giao_viec.py. Việc con chỉ một cấp. Việc con của chính người làm việc cha thì không phải duyệt riêng, vì việc cha đã được duyệt."""
import json

from . import muc_tieu, nen, thong_bao, viec_dv, viec_nguoi, viec_phan_hoi
from . import ns_nen as N
from . import trao_doi as T
from .nen import Loi, bay_gio, chen, chuoi, ghi, route, rows, so_nguyen

CHO, LAM, DUYET, XONG = range(4)
MUC, CON, TONG_CON, LOI = 60, 10, 30, 200  # số việc cần làm, số việc con thêm một lần, tổng việc con của một việc, số lời trao đổi hiện trong phiếu
SCHEMA = """
CREATE INDEX IF NOT EXISTS gv_cha ON giao_viec(cha_id) WHERE cha_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS gv_phong ON giao_viec(phong_id) WHERE phong_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS giao_viec_muc(id INTEGER PRIMARY KEY, viec_id INTEGER NOT NULL REFERENCES giao_viec(id), nd TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '', boi INTEGER);
CREATE INDEX IF NOT EXISTS gvm ON giao_viec_muc(viec_id);
"""


def khoi_tao():
    d = nen.db()
    co = {r['name'] for r in d.execute('PRAGMA table_info(giao_viec)')}
    for cot, kieu in (('cha_id', 'INTEGER'), ('mo_ta', "TEXT NOT NULL DEFAULT ''"), ('phong_id', 'INTEGER')):
        if cot not in co:
            d.execute(f'ALTER TABLE giao_viec ADD COLUMN {cot} {kieu}')
    d.executescript(SCHEMA)
    viec_dv.khoi_tao()
    if 'ds' not in {r['name'] for r in d.execute('PRAGMA table_info(giao_viec_muc)')}:
        d.execute("ALTER TABLE giao_viec_muc ADD COLUMN ds TEXT NOT NULL DEFAULT ''")  # tên danh sách, trống là danh sách chung
    viec_nguoi.khoi_tao()
    viec_phan_hoi.khoi_tao()


def thay_them(uid):
    """Điều kiện thấy thêm: việc con của việc mình làm hoặc giao, việc cha của việc con mình làm, việc của nhóm chat mình đang ở trong (vào sau thì chỉ từ lúc vào, như tin), việc mình phối hợp hoặc được chia sẻ."""
    them, ts = viec_nguoi.thay(uid)
    return f""" OR v.cha_id IN(SELECT id FROM giao_viec WHERE (ai=? OR giao=?) AND bo=0) OR v.id IN(SELECT cha_id FROM giao_viec WHERE ai=? AND bo=0 AND cha_id IS NOT NULL)
        OR v.id IN(SELECT g.id FROM tc_tv t JOIN tc_phong p ON p.id=t.phong_id AND p.an=0 JOIN giao_viec g ON g.phong_id=t.phong_id LEFT JOIN giao_viec c ON c.id=g.cha_id WHERE t.tk_id=? AND t.ra='' AND {T.TU_LUC.format('COALESCE(c.tao,g.tao)')}){them}""", (uid,) * 4 + ts


def kem(ds, uid):
    """{mã việc: {cha, con, muc, loi, phong, phoi, ph, pt}} cho cả danh sách, mỗi loại một câu hỏi. phoi: id người phối hợp. ph: hạn phản hồi còn chờ. pt: phần trăm bước nhỏ và việc con đã xong."""
    if not ds:
        return {}
    d, ids = nen.db(), [v['id'] for v in ds]
    o = T.dau_hoi(ids)
    dem = lambda cau: {r[0]: {'tong': r[1], 'xong': r[2]} for r in d.execute(cau, ids)}  # noqa: E731
    con = dem(f'SELECT cha_id,COUNT(*),SUM(tt=3) FROM giao_viec WHERE bo=0 AND cha_id IN({o}) GROUP BY 1')
    muc = dem(f"SELECT viec_id,COUNT(*),SUM(xong<>'') FROM giao_viec_muc WHERE viec_id IN({o}) GROUP BY 1")
    loi = dict(tuple(r) for r in d.execute(f"SELECT viec_id,COUNT(*) FROM giao_viec_buoc WHERE viec IN('loi','hoi','dap') AND viec_id IN({o}) GROUP BY 1", ids))
    ch = [v['cha_id'] for v in ds if v['cha_id']]
    cha = {r[0]: {'id': r[0], 'ten': r[1]} for r in d.execute(f'SELECT id,ten FROM giao_viec WHERE bo=0 AND id IN({T.dau_hoi(ch)})', ch)} if ch else {}
    ph = {v['phong_id'] for v in ds if v['phong_id']}
    phong = {r[0]: {'id': r[0], 'ten': r[1]} for r in d.execute(f"SELECT p.id,p.ten FROM tc_phong p JOIN tc_tv t ON t.phong_id=p.id AND t.tk_id=? AND t.ra='' WHERE p.an=0 AND p.id IN({T.dau_hoi(ph)})", (uid, *ph))} if ph else {}
    phoi, ph_cho, kq = viec_nguoi.phoi_cua(ids), viec_phan_hoi.dang_cho(ids), {}
    for v in ds:
        i = v['id']
        c, m = con.get(i), muc.get(i)
        tong = sum(k['tong'] for k in (c, m) if k)
        kq[i] = {'con': c, 'muc': m, 'loi': loi.get(i, 0), 'cha': cha.get(v['cha_id']), 'phong': phong.get(v['phong_id']), 'phoi': phoi.get(i, []), 'ph': ph_cho.get(i, ''), 'pt': 100 if v['tt'] == XONG and tong else round(sum(k['xong'] for k in (c, m) if k) * 100 / tong) if tong else None}
    return kq


# ---------- Giao ----------
def _dong(v, tran, dai, loi):
    if not isinstance(v, list) or len(v) > tran:
        raise Loi(loi)
    return [t for t in (chuoi(i, dai) for i in v) if t]


def doc(x, b, cu, ai, o, giao_cho):
    """Đọc phần thêm của phiếu vào o. Trả {boi, tt, muc, con, chat, bao_phong}. giao_cho: id những người mình giao được."""
    from . import giao_viec as G
    u = x.user
    o['mo_ta'] = chuoi(b['mo_ta'], 2000) if 'mo_ta' in b else cu['mo_ta'] if cu else ''
    kq = {'boi': u['id'], 'tt': LAM if ai == u['id'] else CHO, 'muc': [], 'con': [], 'chat': None, 'bao_phong': None}
    cha = G._mot(x, b['cha_id'] if not cu else cu['cha_id']) if (cu['cha_id'] if cu else b.get('cha_id')) else None
    if cha:
        if not (cu and cu['han'] == o['han']):
            han_con(cha, o['han'])
        if ai == cha['ai']:
            o['duyet'] = 0
    if cu:
        return kq
    if cha and b.get('tin'):
        raise Loi('Yêu cầu chưa đúng')
    kq['muc'] = _dong(b.get('muc') or [], MUC, 200, f'Tối đa {MUC} việc cần làm')
    if cha:
        if cha['cha_id']:
            raise Loi('Việc con không chia nhỏ thêm được. Dùng các bước nhỏ trong phiếu')
        if cha['tt'] >= DUYET:
            raise Loi('Việc cha đã gửi duyệt hoặc đã xong', 409)
        if u['id'] != cha['ai'] and not G._sua_duoc(u, cha, G.duoi(u)):
            raise Loi('Chỉ người làm hoặc người giao việc cha thêm được việc con', 403)
        o |= {'cha_id': cha['id'], 'phong_id': cha['phong_id'], 'kq_id': o['kq_id'] or cha['kq_id']}
        if ai == cha['ai'] and ai != u['id']:
            kq['tt'] = cha['tt']
    elif b.get('tin'):
        t, p = T.tin_cua(u['id'], so_nguyen(b['tin'], 'Tin'))
        r = x.db.execute("SELECT boi,viec_id FROM tc_viec WHERE tin_id=? AND tk_id=? AND xong=''", (t['id'], ai)).fetchone()
        if not r or u['id'] not in (ai, r['boi']):
            raise Loi('Việc này trong chat đã xong hoặc không phải của bạn', 403)
        if r['viec_id']:
            raise Loi('Việc này đã có phiếu, tải lại để xem', 409)
        kq |= {'chat': t, 'boi': r['boi']}
        if ai not in giao_cho:
            o['uu'] = 0  # suất ưu tiên trong tuần chỉ người quản lý hoặc chính người làm dùng được
        o['phong_id'] = p['id'] if p['kieu'] == 'nhom' else None
    elif b.get('phong_id'):
        p = T.trong_phong(u['id'], so_nguyen(b['phong_id'], 'Nhóm'))
        if p['kieu'] != 'nhom' or ai not in T.nguoi_trong(p['id']):
            raise Loi('Người làm phải đang ở trong nhóm chat này')
        o['phong_id'] = kq['bao_phong'] = p['id']
    con = b.get('con') or []
    if con and (cha or not isinstance(con, list) or len(con) > CON):
        raise Loi(f'Mỗi lần thêm tối đa {CON} việc con')
    for c in con:
        if not isinstance(c, dict) or len(chuoi(c.get('ten'), 120)) < 3:
            raise Loi('Ghi tên cho từng việc con')
        i = so_nguyen(c.get('ai') or ai, 'Người làm việc con')
        if i != ai and i not in giao_cho:
            raise Loi('Có việc con giao cho người ngoài quyền của bạn', 403)
        kq['con'].append({'ten': chuoi(c['ten'], 120), 'xong_khi': chuoi(c.get('xong_khi'), 200), 'ai': i})
    return kq


def han_con(cha, han):
    """Hạn việc con không sau hạn việc cha. Việc cha đã trễ thì tính tới hôm nay, để vẫn chia nhỏ được."""
    if han > max(cha['han'], N.nay()):
        raise Loi(f"Hạn việc con không được sau hạn việc cha ({cha['han'][8:]}/{cha['han'][5:7]}). Lùi hạn việc cha trước")


def giu_han(d, v, han):
    """Gọi trong khóa ghi khi đổi hạn việc v: không vượt hạn việc cha, không sớm hơn hạn việc con còn mở."""
    from . import giao_viec as G
    if v['cha_id']:
        han_con(G._con(d, v['cha_id']), han)
    c = d.execute('SELECT MAX(han) FROM giao_viec WHERE cha_id=? AND bo=0 AND tt<3', (v['id'],)).fetchone()[0]
    if han < v['han'] and c and c > han:
        raise Loi(f'Còn việc con hạn {G._ngay(c)}. Đổi hạn việc con trước')


def giu_cha(d, o):
    """Gọi trong khóa ghi trước khi thêm việc con: việc cha có thể vừa gửi duyệt hoặc vừa bị hủy."""
    from . import giao_viec as G
    if not o.get('cha_id'):
        return
    if G._con(d, o['cha_id'])['tt'] >= DUYET:
        raise Loi('Việc cha vừa gửi duyệt hoặc đã xong, tải lại để xem', 409)
    if d.execute('SELECT COUNT(*) FROM giao_viec WHERE cha_id=? AND bo=0', (o['cha_id'],)).fetchone()[0] >= TONG_CON:
        raise Loi(f'Mỗi việc tối đa {TONG_CON} việc con')


def ghi_them(d, id_, ai, o, k, u):
    """Ghi bước nhỏ, việc con, nối với tin trong chat. Người chia việc con (u) là người giao việc con, kể cả khi việc cha do người khác giao trong chat. Trả [(người làm, mã, tên)] các việc con giao cho người khác."""
    from . import giao_viec as G
    d.executemany('INSERT INTO giao_viec_muc(viec_id,nd) VALUES(?,?)', [(id_, m) for m in k['muc']])
    bao = []
    for c in k['con']:
        i = chen(d, 'giao_viec', {'ten': c['ten'], 'xong_khi': c['xong_khi'], 'ai': c['ai'], 'giao': u['id'], 'cha_id': id_, 'han': o['han'], 'kq_id': o['kq_id'], 'phong_id': o.get('phong_id'), 'duyet': int(c['ai'] != ai), 'tt': LAM if c['ai'] == u['id'] else k['tt'] if c['ai'] == ai else CHO, 'tao': bay_gio()})
        G._buoc(d, i, u['id'], 'giao')
        if c['ai'] not in (ai, u['id']):
            bao.append((c['ai'], i, c['ten']))
            viec_phan_hoi.them(d, 'phieu', i, [c['ai']], u['id'])
    if k['chat']:
        if not d.execute("UPDATE tc_viec SET viec_id=? WHERE tin_id=? AND tk_id=? AND viec_id IS NULL AND xong=''", (id_, k['chat']['id'], ai)).rowcount:
            raise Loi('Việc này vừa được đánh dấu xong hoặc vừa có phiếu, tải lại để xem', 409)
        d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), k['chat']['id']))
        viec_phan_hoi.sang_phieu(d, k['chat']['id'], ai, id_, ai == u['id'])
    elif k['tt'] == CHO:
        viec_phan_hoi.them(d, 'phieu', id_, [ai], k['boi'])
    if k['bao_phong']:
        T.ghi_tin(d, k['bao_phong'], None, f"<@{k['boi']}> giao việc cho <@{ai}>, hạn {G._ngay(o['han'])}\n{o['ten']}", 'ht', chuyen=_nut(id_))
    return bao


def _nut(id_):
    return json.dumps({'duong': f'muc-tieu?tab=toi&viec={id_}', 'nut': 'Xem phiếu việc', 'noi': 'Giao việc'}, ensure_ascii=False)


# ---------- Theo bốn bước ----------
def truoc_xong(d, v):
    n = d.execute('SELECT COUNT(*) FROM giao_viec WHERE cha_id=? AND bo=0 AND tt<3', (v['id'],)).fetchone()[0]
    if n:
        raise Loi(f'Còn {n} việc con chưa xong. Xong hết việc con rồi hãy báo xong việc này', 409)


def theo_buoc(d, v, viec, het_viec, u):
    """Gọi trong khóa ghi, sau khi việc v đổi bước. Trả (người của việc con vừa bị hủy theo, phòng chat cần đánh thức)."""
    from . import giao_viec as G
    huy = []
    t = d.execute('SELECT w.tin_id,t.phong_id FROM tc_viec w JOIN tc_tin t ON t.id=w.tin_id WHERE w.viec_id=?', (v['id'],)).fetchone() if het_viec or viec == 'bo' else None
    if viec == 'nhan':
        for c in d.execute('SELECT id FROM giao_viec WHERE cha_id=? AND ai=? AND tt=? AND bo=0', (v['id'], v['ai'], CHO)).fetchall():
            d.execute('UPDATE giao_viec SET tt=? WHERE id=?', (LAM, c[0]))
            viec_phan_hoi.tra(d, 'phieu', c[0], v['ai'])
    if viec == 'bo':
        if t:
            viec_phan_hoi.ve_chat(d, v['id'], t['tin_id'])
        huy = rows(d.execute('SELECT id,ai,ten FROM giao_viec WHERE cha_id=? AND bo=0 AND tt<3', (v['id'],)))
        for c in huy:
            d.execute('UPDATE giao_viec SET bo=1 WHERE id=?', (c['id'],))
            G._buoc(d, c['id'], u['id'], 'bo', 'Hủy theo việc cha')
        for i in (v['id'], *(c['id'] for c in huy)):
            viec_phan_hoi.bo_cho(d, 'phieu', i)
    phong = None
    if t:
        d.execute("UPDATE tc_viec SET xong=?,xong_boi=?,kq=COALESCE((SELECT SUBSTR(nd,1,500) FROM giao_viec_buoc WHERE viec_id=? AND viec IN('gui','xong') ORDER BY id DESC LIMIT 1),'') WHERE viec_id=?", (bay_gio(), v['ai'], v['id'], v['id'])) if het_viec else d.execute('UPDATE tc_viec SET viec_id=NULL WHERE viec_id=?', (v['id'],))
        d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), t['tin_id']))
        phong = t['phong_id']
    return huy, phong


# ---------- Bước nhỏ, trao đổi ----------
@route('POST', '/tt/api/viec/muc')
def muc(x):
    """{id, viec: them | tich | xoa, nd?: chữ hoặc mảng, ds?, muc?, xong?}: người phụ trách, người phối hợp, người giao sửa việc cần làm khi việc chưa gửi duyệt. ds: tên danh sách."""
    from . import giao_viec as G
    b, u, viec = x.body, x.user, x.body.get('viec')
    v = G._mot(x, b.get('id'))
    if u['id'] != v['ai'] and not G._sua_duoc(u, v, G.duoi(u)) and not viec_nguoi.la_phoi(x.db, v['id'], u['id']):
        raise Loi('Chỉ người giao, người phụ trách và người phối hợp đổi được việc cần làm', 403)
    if _khuat(u, v):
        raise Loi('Bạn đã rời nhóm chat của việc này nên không đổi được việc cần làm', 403)
    with ghi() as d:
        if G._con(d, v['id'])['tt'] >= DUYET:
            raise Loi('Việc đã gửi duyệt hoặc đã xong, không đổi được việc cần làm', 409)
        viec_phan_hoi.tra(d, 'phieu', v['id'], u['id'])
        if viec == 'them':
            nds = b.get('nd') if isinstance(b.get('nd'), list) else [b.get('nd')]
            nds = [t for t in (chuoi(i, 200) for i in nds[:MUC + 1]) if t]
            if not nds:
                raise Loi('Ghi việc cần làm')
            if d.execute('SELECT COUNT(*) FROM giao_viec_muc WHERE viec_id=?', (v['id'],)).fetchone()[0] + len(nds) > MUC:
                raise Loi(f'Mỗi phiếu tối đa {MUC} việc cần làm. Dài hơn thì chia thành việc con')
            d.executemany('INSERT INTO giao_viec_muc(viec_id,nd,ds) VALUES(?,?,?)', [(v['id'], t, chuoi(b.get('ds'), 80)) for t in nds])
        elif viec == 'tich' and isinstance(b.get('xong'), bool):
            d.execute('UPDATE giao_viec_muc SET xong=?,boi=? WHERE id=? AND viec_id=?', (bay_gio() if b['xong'] else '', u['id'], so_nguyen(b.get('muc'), 'Bước'), v['id']))
        elif viec == 'xoa':
            d.execute('DELETE FROM giao_viec_muc WHERE id=? AND viec_id=?', (so_nguyen(b.get('muc'), 'Bước'), v['id']))
        else:
            raise Loi('Yêu cầu chưa đúng')
    return {'muc': cac_muc(v['id'])}


def cac_muc(id_):
    return rows(nen.db().execute('SELECT id,nd,xong,ds FROM giao_viec_muc WHERE viec_id=? ORDER BY id', (id_,)))


@route('POST', '/tt/api/viec/loi')
def loi(x):
    """{id, nd}: viết một lời vào phiếu, ai xem được phiếu cũng viết được. Người làm, người giao và người đã viết trước đó nhận chuông."""
    from . import giao_viec as G
    from .trao_doi_tin import _qua_nhanh
    u, nd = x.user, chuoi(x.body.get('nd'), 1000)
    v = G._mot(x, x.body.get('id'))
    if not nd:
        raise Loi('Viết nội dung trước đã')
    _qua_nhanh(u['id'])
    with ghi() as d:
        G._con(d, v['id'])
        i = G._buoc(d, v['id'], u['id'], 'loi', nd)
        ai = [r[0] for r in d.execute("SELECT ai FROM giao_viec_buoc WHERE viec_id=? AND viec='loi' GROUP BY 1 ORDER BY MAX(id) DESC LIMIT 20", (v['id'],))]
    # Ai đã ra khỏi nhóm của việc, kể cả người làm, người giao, hoặc hết quyền xem thì không báo, vì chuông chép nội dung
    lien = {v['ai'], v['giao'], *viec_nguoi.phoi_cua([v['id']]).get(v['id'], ())}
    con = (lien | {n for n in ai if n not in lien | {u['id'], None} and _con_thay(n, v['id'])}) - {u['id'], None} - set(da_roi(v))
    thong_bao.bao('hoi_dap', con, f"{u['ten']} viết trong việc: {v['ten']}"[:120], nd[:300], f"muc-tieu?tab=toi&viec={v['id']}", 'Mở phiếu', 'Giao việc', khoa=f'gvl:{i}')
    return {'ok': True}


def _con_thay(uid, id_):
    from . import giao_viec as G
    u = nen.one(nen.db().execute('SELECT * FROM tai_khoan WHERE id=? AND hoat_dong=1', (uid,)))
    if not u:
        return False
    dk, ts = G._loc(u)
    return bool(nen.db().execute(f'SELECT 1 FROM giao_viec v WHERE {dk} AND v.id=?', (*ts, id_)).fetchone())


def da_roi(v):
    """{tài khoản: lúc rời} của những người đã ra khỏi nhóm chat mà việc này thuộc về."""
    return dict(tuple(r) for r in nen.db().execute("SELECT tk_id,ra FROM tc_tv WHERE phong_id=? AND ra<>''", (v['phong_id'],))) if v['phong_id'] else {}


def moc_roi(u, v):
    """Lúc người xem rời nhóm của việc: nội dung từ lúc đó trở đi không đưa cho họ. Rỗng: đang ở trong nhóm, chưa từng ở, hoặc là quản lý của người làm, Giám đốc, Chủ hệ thống nên xem theo quyền quản lý."""
    from . import giao_viec as G
    ra = da_roi(v).get(u['id'], '')
    return '' if not ra or G.het(u) or v['ai'] in G.duoi(u) else ra


def khuat_ds(ds, u, cap):
    """{mã việc} mà u chỉ là người phối hợp đã rời nhóm, xem _khuat. Một câu hỏi cho cả danh sách. cap: những người u quản lý."""
    from . import giao_viec as G
    if G.het(u) or not any(v['phong_id'] for v in ds):
        return set()
    roi = {r[0] for r in nen.db().execute("SELECT phong_id FROM tc_tv WHERE tk_id=? AND ra<>''", (u['id'],))}
    return {v['id'] for v in ds if v['phong_id'] in roi and u['id'] not in (v['ai'], v['giao']) and v['ai'] not in cap}


def _khuat(u, v):
    """Người phối hợp đã rời nhóm: mô tả, thế nào là xong, việc cần làm có thể đã đổi sau lúc rời mà máy không giữ bản cũ, nên không đưa. Người làm, người giao thì vẫn cần để làm."""
    from . import giao_viec as G
    return bool(khuat_ds([v], u, G.duoi(u)))


def lich_su(d, v, u):
    """Lời trao đổi và các lần đổi, mới nhất trước. Lấy riêng hai loại để lời trao đổi không bị lịch sử đẩy mất.
    Người xem đã rời nhóm của việc: từ lúc rời chỉ còn thấy phần của chính mình; người làm, người giao còn thấy các bước của phiếu và câu hỏi lại giữa hai người, không thấy lời cả nhóm viết."""
    ra, phan = moc_roi(u, v), "viec<>'loi'" if u['id'] in (v['ai'], v['giao']) else '0'
    lay = lambda la_loi, n: rows(d.execute(f"SELECT id,ai,viec,nd,luc FROM giao_viec_buoc WHERE viec_id=? AND (viec IN('loi','hoi','dap'))=? AND (?='' OR luc<? OR ai IS ? OR {phan}) ORDER BY id DESC LIMIT ?", (v['id'], la_loi, ra, ra, u['id'], n)))  # noqa: E731
    return sorted(lay(1, LOI) + lay(0, 50), key=lambda r: -r['id'])


def chi_tiet(x, v):
    """Phần thêm của hộp xem một việc: mô tả, các bước, việc con người xem được thấy, số việc con còn lại, và quyền."""
    from . import giao_viec as G
    u, khuat = x.user, _khuat(x.user, v)
    dk, ts = G._loc(u)
    con = rows(x.db.execute(f'{G.COT} WHERE {dk} AND v.cha_id=? ORDER BY v.tt=3,v.han,v.id', (*ts, v['id'])))
    tong = x.db.execute('SELECT COUNT(*) FROM giao_viec WHERE cha_id=? AND bo=0', (v['id'],)).fetchone()[0]
    duoc = v['tt'] < DUYET and (u['id'] == v['ai'] or G._sua_duoc(u, v, G.duoi(u)))
    t = v['phong_id'] and x.db.execute('SELECT tin_id FROM tc_viec WHERE viec_id=?', (v['id'],)).fetchone()
    return {'mo_ta': '' if khuat else v['mo_ta'], 'muc': [] if khuat else cac_muc(v['id']), 'khuat': khuat, 'con': G.hien(con, u), 'con_khac': tong - len(con), 'doi_muc': duoc or v['tt'] < DUYET and not khuat and viec_nguoi.la_phoi(x.db, v['id'], u['id']), 'them_con': duoc and not v['cha_id'], 'tin': t[0] if t else None, 'roi': u['id'] in da_roi(v)} | viec_nguoi.chi_tiet(x, v)
