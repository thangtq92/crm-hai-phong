"""Hạn phản hồi việc được giao: trong 30 phút giờ làm phải nhận việc, hỏi lại hoặc thả icon Đã xem, đã nhận. Quá hạn thì ghi một lần chậm, báo người làm và người giao.
Chỉ tính giờ làm trong ca của từng người, trừ nghỉ trưa, ngày nghỉ, ngày lễ, đơn nghỉ đã duyệt. Chỉ đếm cho báo cáo và KPI, không tự trừ lương. dem() là chỗ phần KPI lấy số."""
import datetime as dt
import json

from . import nen, thong_bao
from . import ns_nen as N
from .nen import Loi, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen

MAC_DINH = {'bat': True, 'phut': 30, 'lan': 3}  # lan: từ bấy nhiêu lần chậm trong tháng thì tính là nhiều lần
NHAC_TRUOC = 10  # phút
XA = 21          # tìm ca làm kế tiếp trong bấy nhiêu ngày
SCHEMA = """
-- Mỗi người được giao một việc có một dòng. loai phieu: ma là giao_viec.id; chat: ma là tc_tin.id. han: hạn phản hồi. tra: lúc phản hồi. tre=1: chậm. bo: lúc được bỏ lỗi
CREATE TABLE IF NOT EXISTS viec_phan_hoi(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, ma INTEGER NOT NULL, ai INTEGER NOT NULL, giao INTEGER NOT NULL, luc TEXT NOT NULL, han TEXT NOT NULL,
  nhac INTEGER NOT NULL DEFAULT 0, tra TEXT NOT NULL DEFAULT '', tre INTEGER NOT NULL DEFAULT 0, bo TEXT NOT NULL DEFAULT '', bo_boi INTEGER, bo_ly_do TEXT NOT NULL DEFAULT '', UNIQUE(loai, ma, ai));
CREATE INDEX IF NOT EXISTS vph_cho ON viec_phan_hoi(han) WHERE tra='' AND nhac<2;
CREATE INDEX IF NOT EXISTS vph_ai ON viec_phan_hoi(ai, luc);
"""


def khoi_tao():
    nen.db().executescript(SCHEMA)


def cai():
    r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='viec_phan_hoi'").fetchone()
    return MAC_DINH | (json.loads(r[0]) if r else {})


# ---------- Tính hạn ----------
def _buoi(n, ngay, ca, don, le):
    """[(phút đầu, phút cuối)] phải làm trong một ngày. n rỗng: tài khoản chưa có hồ sơ nhân viên, tính theo ca đầu tiên."""
    if ngay in le or n and not N.dang_lam(n, ngay):
        return []
    lich = N.lich_ngay(N.ca_cua(n, ca) if n else ca[min(ca)], ngay)
    if not lich:
        return []
    co = [i for i in don if i['tu'] <= ngay <= i['den']]
    tan = min([24 * 60, *(N.phut(i['gio_ra']) for i in co if i['loai'] == 'som' and i['gio_ra'])])
    vao = max([0, *(N.phut(i['gio_vao']) for i in co if i['loai'] == 'muon' and i['gio_vao'])])
    return [(max(a, vao), min(b, tan)) for ten, a, b, _ in N.buoi_cua(lich) if a < tan and vao < b and not any((i['loai'] == 'ngoai' or N.LOAI_DON[i['loai']].get('nghi')) and N._trung(i, ten) for i in co)]


def tinh_han(ids, luc, phut):
    """{tài khoản: hạn} sau `phut` phút giờ làm kể từ luc. Người không có buổi làm nào trong 21 ngày tới thì không có hạn."""
    d, ids = N.db(), list(ids)
    if not ids:
        return {}
    o = ','.join('?' * len(ids))
    nv = {n['tai_khoan_id']: n for n in rows(d.execute(f'SELECT * FROM nhan_vien WHERE tai_khoan_id IN({o})', ids))}
    hom, cuoi = luc.date().isoformat(), (luc.date() + dt.timedelta(days=XA)).isoformat()
    don = {}
    for r in rows(d.execute(f"SELECT * FROM don WHERE trang_thai='duyet' AND den>=? AND tu<=? AND nv_id IN(SELECT id FROM nhan_vien WHERE tai_khoan_id IN({o}))", (hom, cuoi, *ids))):
        don.setdefault(r['nv_id'], []).append(r)
    le, ca, kq = {r[0] for r in d.execute('SELECT ngay FROM ngay_le WHERE ngay BETWEEN ? AND ?', (hom, cuoi))}, N.lich_ca(), {}
    if not ca:
        return {}
    for i in ids:
        n, con = nv.get(i), phut
        for them in range(XA + 1):
            ngay = luc.date() + dt.timedelta(days=them)
            for a, b in _buoi(n, ngay.isoformat(), ca, don.get(n['id'], []) if n else [], le):
                a = max(a, luc.hour * 60 + luc.minute) if not them else a
                if b - a >= con:
                    kq[i] = (dt.datetime.combine(ngay, dt.time()) + dt.timedelta(minutes=a + con)).isoformat()
                    break
                con -= max(0, b - a)
            if i in kq:
                break
    return kq


# ---------- Ghi nhận, gọi trong khóa ghi ----------
def han_san(ai):
    """(lúc giao, {tài khoản: hạn}) tính một lượt khi giao cho nhiều người, để đưa vào them(). Đang tắt thì không ai có hạn."""
    c, luc = cai(), N.gio()
    return luc, tinh_han(ai, luc, c['phut']) if c['bat'] else {}


def them(d, loai, ma, ai, giao, san=None):
    """Bắt đầu chờ phản hồi từ những người vừa được giao. Việc tự giao cho mình thì không chờ. san: han_san() nếu đã tính."""
    ai = {i for i in ai if i != giao}
    if ai:
        luc, han = san or han_san(ai)
        d.executemany('INSERT OR IGNORE INTO viec_phan_hoi(loai,ma,ai,giao,luc,han) VALUES(?,?,?,?,?,?)', [(loai, ma, i, giao, luc.isoformat(), h) for i, h in han.items() if i in ai])


def tra(d, loai, ma, ai):
    """Người được giao vừa phản hồi: nhận việc, hỏi lại, viết, thả icon, tích bước."""
    luc = N.gio().isoformat()
    d.execute("UPDATE viec_phan_hoi SET tra=?,tre=MAX(tre,han<?) WHERE loai=? AND ma=? AND ai=? AND tra=''", (luc, luc, loai, ma, ai))


def tra_tin(d, tin, uid):
    """Thả icon hoặc trả lời một tin giao việc. Người giao đã mở phiếu cho việc này thì tính cho phiếu."""
    tra(d, 'chat', tin, uid)
    for r in d.execute('SELECT viec_id FROM tc_viec WHERE tin_id=? AND tk_id=? AND viec_id IS NOT NULL', (tin, uid)).fetchall():
        tra(d, 'phieu', r[0], uid)


def tra_loi_chat(d, uid, pid, goc):
    """Nhắn trong chủ đề của việc, hoặc nhắn tiếp trong cuộc trò chuyện riêng, đều là đã phản hồi."""
    for r in d.execute("""SELECT DISTINCT t.id,t.goc_id,p.kieu FROM viec_phan_hoi h JOIN tc_tin t ON t.id=CASE h.loai WHEN 'chat' THEN h.ma ELSE (SELECT tin_id FROM tc_viec WHERE viec_id=h.ma) END
            JOIN tc_phong p ON p.id=t.phong_id WHERE h.ai=? AND h.tra='' AND t.phong_id=?""", (uid, pid)).fetchall():
        if r['kieu'] == 'rieng' or goc and goc in (r['id'], r['goc_id']):
            tra_tin(d, r['id'], uid)


def bo_cho(d, loai, ma):
    """Việc bị hủy, tin bị thu hồi: thôi chờ. Lần chậm đã ghi thì giữ."""
    d.execute("DELETE FROM viec_phan_hoi WHERE loai=? AND ma=? AND tra='' AND tre=0", (loai, ma))


def sang_phieu(d, tin, ai, viec_id, tu_mo):
    """Việc trong chat vừa có phiếu: người làm tự mở phiếu là đã phản hồi, người giao mở thì chuyển phần đang chờ sang phiếu."""
    if tu_mo:
        return tra(d, 'chat', tin, ai)
    d.execute("UPDATE viec_phan_hoi SET loai='phieu',ma=? WHERE loai='chat' AND ma=? AND ai=? AND tra=''", (viec_id, tin, ai))


def ve_chat(d, viec_id, tin):
    """Phiếu mở từ chat vừa bị hủy: việc trong chat còn đó nên chuyển phần đang chờ về lại tin."""
    d.execute("UPDATE OR IGNORE viec_phan_hoi SET loai='chat',ma=? WHERE loai='phieu' AND ma=? AND tra=''", (tin, viec_id))


def dang_cho(ids):
    """{mã phiếu: hạn phản hồi} của những phiếu còn chờ người phụ trách phản hồi."""
    return {r[0]: r[1] for r in nen.db().execute(f"SELECT ma,han FROM viec_phan_hoi WHERE loai='phieu' AND tra='' AND ma IN({','.join('?' * len(ids))})", ids)} if ids else {}


# ---------- Nhắc, ghi chậm ----------
def _viec(r):
    """(lời việc cho người làm, lời việc cho người giao, đường mở). None: việc không còn, hoặc người làm đã khóa tài khoản, đã ra khỏi nhóm."""
    from . import trao_doi as T
    d = nen.db()
    if r['loai'] == 'phieu':
        v = d.execute('SELECT v.ten FROM giao_viec v JOIN tai_khoan k ON k.id=? AND k.hoat_dong=1 WHERE v.id=? AND v.bo=0', (r['ai'], r['ma'])).fetchone()
        return v and (v[0], v[0], f"muc-tieu?tab=toi&viec={r['ma']}")
    t = d.execute("""SELECT t.nd,t.phong_id FROM tc_tin t JOIN tc_phong p ON p.id=t.phong_id AND p.an=0 JOIN tc_tv v ON v.phong_id=p.id AND v.tk_id=? AND v.ra='' JOIN tai_khoan k ON k.id=v.tk_id AND k.hoat_dong=1
        WHERE t.id=? AND t.xoa=''""", (r['ai'], r['ma'])).fetchone()
    if not t:
        return None
    loi = T.chu_thuong(t[0])[:200]
    return loi, loi if r['giao'] in T.nguoi_trong(t[1]) else 'Việc trong một nhóm chat bạn đã rời', f"chat-nb?p={t[1]}&tin={r['ma']}"


def soi():
    """Vòng của thong_bao gọi mỗi phút: còn 10 phút thì nhắc, quá hạn thì ghi chậm và báo hai bên."""
    c = cai()
    if not c['bat']:
        return
    luc = N.gio()
    nay = luc.isoformat()
    for r in rows(nen.db().execute("SELECT * FROM viec_phan_hoi WHERE tra='' AND nhac<2 AND han<=? ORDER BY han LIMIT 300", ((luc + dt.timedelta(minutes=NHAC_TRUOC)).isoformat(),))):
        qua, v = r['han'] <= nay, _viec(r)
        if not qua and (r['nhac'] or c['phut'] <= NHAC_TRUOC):
            continue
        # tính lại: đơn nghỉ có thể vừa được duyệt, thời gian chờ có thể vừa được nới
        moi = tinh_han([r['ai']], dt.datetime.fromisoformat(r['luc']), c['phut']).get(r['ai']) if v else None
        if not moi or moi > r['han'] and moi > nay:
            with ghi() as d:
                d.execute("UPDATE viec_phan_hoi SET han=?,nhac=0 WHERE id=? AND tra=''", (moi, r['id'])) if moi else d.execute("DELETE FROM viec_phan_hoi WHERE id=? AND tra=''", (r['id'],))
            continue
        with ghi() as d:  # vừa phản hồi xong thì thôi
            doi = d.execute("UPDATE viec_phan_hoi SET nhac=?,tre=? WHERE id=? AND tra='' AND nhac<?", (2 if qua else 1, int(qua), r['id'], 2 if qua else 1)).rowcount
        if not doi:
            continue
        khoa = f"vph{2 if qua else 1}:{r['id']}"
        if not qua:
            thong_bao.bao('viec_cham', [r['ai']], f"Còn {NHAC_TRUOC} phút để phản hồi việc được giao", v[0], v[2], 'Phản hồi', 'Giao việc', khoa=khoa)
            continue
        ten = nen.db().execute('SELECT ten FROM tai_khoan WHERE id=?', (r['ai'],)).fetchone()[0]
        thong_bao.bao('viec_cham', [r['ai']], f"Bạn chưa phản hồi việc sau {c['phut']} phút", f'{v[0]}\nLần chậm này đã được ghi vào báo cáo phản hồi.', v[2], 'Phản hồi ngay', 'Giao việc', khoa=khoa)
        thong_bao.bao('viec_cham', [r['giao']], f"{ten} chưa phản hồi việc bạn giao", v[1], v[2], 'Xem việc', 'Giao việc', khoa=khoa)


# ---------- Báo cáo ----------
def dem(ids, tu, den):
    """Nền cho KPI phản hồi: {tài khoản: {giao, dung, cham, bo, cho}} trong khoảng ngày. cham không gồm lần đã bỏ lỗi."""
    ids = list(ids)
    return {r['ai']: {k: r[k] for k in ('giao', 'dung', 'cham', 'bo', 'cho')} for r in nen.db().execute(f"""SELECT ai,COUNT(*) giao,SUM(tra<>'' AND tre=0) dung,SUM(tre=1 AND bo='') cham,SUM(tre=1 AND bo<>'') bo,SUM(tra='' AND tre=0) cho
        FROM viec_phan_hoi WHERE luc BETWEEN ? AND ? AND ai IN({','.join('?' * len(ids))}) GROUP BY 1""", (tu, den + 'T99', *ids))} if ids else {}


def cua_toi(uid):
    """Số lần chậm tháng này của một người, để nhắc ngay ở Việc của tôi."""
    c, (tu, den) = cai(), N.dau_cuoi(N.nay()[:7])
    return {'cham': dem([uid], tu, den).get(uid, {}).get('cham', 0), 'lan': c['lan'], 'phut': c['phut'], 'bat': c['bat']}


def _duoc_xem(u):
    """None: mọi người."""
    from . import giao_viec as G
    return None if G.het(u) else G.duoi(u) | {u['id']}


@route('GET', '/tt/api/viec/phan-hoi')
def bao_cao(x):
    """?thang=2026-12&ai=&trang=&moi=. Trả từng người {giao, dung, cham, bo, cho, nhieu} và các lần chậm, mới nhất trước.
    Giám đốc, Chủ hệ thống xem mọi người; quản lý xem người dưới quyền; nhân viên xem của mình. Lời việc trong chat chỉ người ở trong cuộc trò chuyện đó đọc được."""
    from . import muc_tieu
    from . import trao_doi as T
    u, c, t, xem = x.user, cai(), N.thang(x.q.get('thang') or N.nay()[:7]), _duoc_xem(x.user)
    tu, den = N.dau_cuoi(t)
    ids = [r[0] for r in x.db.execute('SELECT DISTINCT ai FROM viec_phan_hoi WHERE luc BETWEEN ? AND ?', (tu, den + 'T99')) if xem is None or r[0] in xem]
    so = dem(ids, tu, den)
    ai = so_nguyen(x.q['ai'], 'Người') if x.q.get('ai') else None
    loc = [i for i in ids if ai in (None, i)]
    moi, trang = thong_bao.trang(x.q)
    o = ','.join('?' * len(loc))
    dk = f'FROM viec_phan_hoi h WHERE h.tre=1 AND h.luc BETWEEN ? AND ? AND h.ai IN({o})'
    tong = x.db.execute(f'SELECT COUNT(*) {dk}', (tu, den + 'T99', *loc)).fetchone()[0]
    ds = rows(x.db.execute(f'SELECT h.* {dk} ORDER BY h.luc DESC,h.id DESC LIMIT ? OFFSET ?', (tu, den + 'T99', *loc, moi, (trang - 1) * moi)))
    ng = muc_tieu.nguoi(set(ids) | {i for r in ds for i in (r['ai'], r['giao'], r['bo_boi'])})
    ph, ch = [r['ma'] for r in ds if r['loai'] == 'phieu'], [r['ma'] for r in ds if r['loai'] == 'chat']
    ten = {('phieu', r[0]): r[1] for r in x.db.execute(f"SELECT id,ten FROM giao_viec WHERE id IN({','.join('?' * len(ph))})", ph)}
    tin = {('chat', r[0]): (r[1], r[2]) for r in x.db.execute(f"SELECT t.id,t.nd,t.phong_id FROM tc_tin t JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' AND {T.MOI} WHERE t.xoa='' AND t.id IN({','.join('?' * len(ch))})", (u['id'], *ch))}
    kq = []
    for r in ds:
        k = (r['loai'], r['ma'])
        kq.append({c_: r[c_] for c_ in ('id', 'loai', 'ma', 'luc', 'han', 'tra', 'bo', 'bo_ly_do')} | {'ai': ng.get(r['ai']), 'giao': ng.get(r['giao']), 'bo_boi': (ng.get(r['bo_boi']) or {}).get('ten', ''),
                  'ten': ten.get(k) or (T.chu_thuong(tin[k][0])[:120] if k in tin else ''), 'p': tin[k][1] if k in tin else None, 'bo_duoc': _bo_duoc(u, r['ai'], xem)})
    nguoi = sorted(({'ai': ng.get(i), **s, 'nhieu': s['cham'] >= c['lan']} for i, s in so.items() if ng.get(i)), key=lambda r: (-r['cham'], -r['giao'], r['ai']['ten']))
    return {'thang': t, 'cai': c, 'nguoi': nguoi, 'tong': tong, 'ds': kq, 'sua': xem is None}


def _bo_duoc(u, ai, xem):
    """Quản lý bỏ lỗi cho người dưới quyền. Không ai tự bỏ lỗi của mình, trừ Chủ hệ thống."""
    return u['vai_he_thong'] == 'chu' or ai != u['id'] and (xem is None or ai in xem)


@route('POST', '/tt/api/viec/phan-hoi/bo')
def bo_loi(x):
    """{id, bo: true|false, ly_do}: bỏ một lần chậm có lý do chính đáng, hoặc tính lại."""
    u, bo, ly_do = x.user, x.body.get('bo'), chuoi(x.body.get('ly_do'), 200)
    r = one(x.db.execute('SELECT * FROM viec_phan_hoi WHERE id=? AND tre=1', (so_nguyen(x.body.get('id'), 'Lần chậm'),)))
    xem = _duoc_xem(u)
    if not r or xem is not None and r['ai'] not in xem:
        raise Loi('Không tìm thấy lần chậm này', 404)
    if not _bo_duoc(u, r['ai'], xem):
        raise Loi('Chỉ quản lý của bạn bỏ được lần chậm này', 403)
    if not isinstance(bo, bool) or bo and len(ly_do) < 3:
        raise Loi('Ghi lý do bỏ lần chậm này')
    with ghi() as d:
        d.execute('UPDATE viec_phan_hoi SET bo=?,bo_boi=?,bo_ly_do=? WHERE id=?', (N.gio().isoformat() if bo else '', u['id'] if bo else None, ly_do if bo else '', r['id']))
    nhat_ky(u['id'], 'Bỏ lần chậm phản hồi' if bo else 'Tính lại lần chậm phản hồi', ly_do)
    return {'ok': True}


@route('POST', '/tt/api/viec/phan-hoi/cai')
def dat(x):
    """{bat, phut: 5 tới 240, lan: 1 tới 30}: Giám đốc, Chủ hệ thống đặt."""
    from . import giao_viec as G
    b = x.body
    if not G.het(x.user):
        raise Loi('Chỉ Giám đốc và Chủ hệ thống đổi được', 403)
    if not isinstance(b.get('bat'), bool) or type(b.get('phut')) is not int or not 5 <= b['phut'] <= 240 or type(b.get('lan')) is not int or not 1 <= b['lan'] <= 30:
        raise Loi('Số phút từ 5 tới 240, số lần từ 1 tới 30')
    moi = {'bat': b['bat'], 'phut': b['phut'], 'lan': b['lan']}
    with ghi() as d:
        d.execute("INSERT OR REPLACE INTO rieng VALUES('viec_phan_hoi',?)", (json.dumps(moi),))
        if not moi['bat']:  # bật lại thì không ghi chậm dồn cho việc giao từ trước
            d.execute("DELETE FROM viec_phan_hoi WHERE tra='' AND tre=0")
    nhat_ky(x.user['id'], 'Đổi hạn phản hồi việc', f"{'Bật' if moi['bat'] else 'Tắt'}, {moi['phut']} phút, từ {moi['lan']} lần")
    return moi
