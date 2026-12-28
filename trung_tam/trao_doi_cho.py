"""Chat nội bộ: đường trình duyệt giữ mở để nhận tin tức thời, kèm số chưa đọc, ai đang mở CRM và lượt điểm danh đang gọi."""
import threading
import time

from . import gio_nghi, nen
from . import trao_doi as T
from . import trao_doi_bao as B
from .nen import Loi, ghi, route, rows, so_nguyen


GOM = .3  # giây: dấu đã nhận của nhiều máy gom lại ghi một lần, để người gửi tin kế tiếp không phải xếp hàng chờ khóa ghi
_khoa = threading.Lock()
_gom = {}  # (phòng, người): máy người đó đã cầm tới tin nào, chưa ghi
_hen, _lan = False, 0.0


def _da_nhan(uid, tu):
    """Trình duyệt hỏi tiếp từ số tu, tức là đã cầm mọi tin tới số đó: ghi là máy đã nhận, báo cho người gửi. Lượt đầu ghi ngay, các lượt sát sau gom lại."""
    global _hen
    ds = nen.db().execute("""SELECT v.phong_id,MAX(t.id) FROM tc_tv v JOIN tc_tin t ON t.phong_id=v.phong_id AND t.id>v.nhan_den AND t.stt<=? WHERE v.tk_id=? AND v.ra='' GROUP BY 1""", (tu, uid)).fetchall()
    if not ds:
        return
    with _khoa:
        for p, den in ds:
            _gom[p, uid] = max(den, _gom.get((p, uid), 0))
        if _hen:
            return
        cho = _lan + GOM - time.monotonic()
        if cho > 0:
            _hen = True
            han = threading.Timer(cho, _ghi_nhan)
            han.daemon = True
            han.start()
            return
    _ghi_nhan()


def _ghi_nhan():
    """Ghi mọi dấu đã nhận đang gom trong một lượt, rồi chỉ báo những người có tin vừa được nhận. Máy chủ tắt giữa chừng cũng không mất: lần hỏi sau tự tính lại."""
    global _hen, _lan
    with _khoa:
        ds, _hen, _lan = [(p, u, den) for (p, u), den in _gom.items()], False, time.monotonic()
        _gom.clear()
    ai, n = set(), 0
    for i in range(0, len(ds), 300):
        lo = ds[i:i + 300]
        with ghi() as d:
            ai |= {r[0] for r in d.execute(f"""WITH g(p,u,den) AS (VALUES {','.join(['(?,?,?)'] * len(lo))}) SELECT DISTINCT t.tk_id FROM g JOIN tc_tv v ON v.phong_id=g.p AND v.tk_id=g.u
                JOIN tc_tin t ON t.phong_id=g.p AND t.id>v.nhan_den AND t.id<=g.den WHERE t.tk_id<>g.u""", [k for r in lo for k in r])}
            n = T.stt(d)
            d.executemany('UPDATE tc_tv SET nhan_den=MAX(nhan_den,?),xem_stt=? WHERE phong_id=? AND tk_id=?', [(den, n, p, u) for p, u, den in lo])
    if ai:
        T.danh_thuc(ai, xem=n)


def _moi(uid, tu, het=True):
    """(số mới nhất, những gì đổi từ số tu tới đó ở các phòng của người này hoặc None).
    het=False: đang chờ. Nếu chỉ có dấu đã nhận, đã xem của người khác thì chưa trả, chờ tới lần có tin hoặc hết giờ."""
    d = nen.db()
    n = d.execute('SELECT n FROM tc_dem').fetchone()[0]
    if tu < 0 or tu > n:  # lần đầu, hoặc dữ liệu vừa khôi phục từ bản sao cũ
        return n, {'lai': tu >= 0}
    if tu == n:
        return n, None
    # CROSS JOIN: bắt đi từ các tin vừa đổi (tc_tin_stt). Để SQLite tự chọn thì nó đọc lại toàn bộ tin của mọi phòng, 30 ms một lượt khi có 33 nghìn tin
    tin = rows(d.execute(f"SELECT t.* FROM tc_tin t CROSS JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' AND {T.MOI} WHERE t.stt>? AND t.stt<=? ORDER BY t.id LIMIT 301", (uid, tu, n)))
    tin += rows(d.execute(f"SELECT t.* FROM tc_an a JOIN tc_tin t ON t.id=a.tin_id JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=a.tk_id AND v.ra='' AND {T.MOI} WHERE a.tk_id=? AND a.stt>? AND (t.stt<=? OR t.stt>?) LIMIT 301", (uid, tu, tu, n)))
    if len(tin) > 300:
        return n, {'lai': True}
    pid = {t['phong_id'] for t in tin} | {r[0] for r in d.execute("SELECT DISTINCT b.phong_id FROM tc_tv b JOIN tc_tv v ON v.phong_id=b.phong_id AND v.tk_id=? AND v.ra='' WHERE b.stt>?", (uid, tu))} | {
        r[0] for r in d.execute("SELECT p.id FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.tk_id=? WHERE p.stt>?", (uid, tu))}
    ra = [r[0] for r in d.execute("SELECT v.phong_id FROM tc_tv v JOIN tc_phong p ON p.id=v.phong_id WHERE v.tk_id=? AND ((v.ra<>'' AND v.stt>?) OR (p.an=1 AND p.stt>?))", (uid, tu, tu))]
    if pid or ra or het or T.can_xem(uid, tu):  # đã trả lời thì phải kèm đủ, vì lần sau trình duyệt hỏi từ số n
        pid |= {r[0] for r in d.execute("SELECT DISTINCT b.phong_id FROM tc_tv b JOIN tc_tv v ON v.phong_id=b.phong_id AND v.tk_id=? AND v.ra='' WHERE b.xem_stt>?", (uid, tu))}
    if not pid and not ra:
        return n, None
    ten = T.ten_nguoi({t['tk_id'] for t in tin if t['tk_id']} | {int(i) for t in tin for i in T.NHAC.findall(t['nd']) if i != 'all'})
    nhac = {r[0] for r in d.execute(f"SELECT tin_id FROM tc_nhac WHERE tk_id=? AND tin_id IN({T.dau_hoi(tin)})", (uid, *(t['id'] for t in tin)))}
    return n, {'tin': [i | ({'toi': 1} if i['id'] in nhac else {}) for i in T.xep_tin(tin, uid)], 'ten': ten, 'phong': T.xep_phong(uid, list(pid)) if pid else [], 'ra': ra}


def _diem_danh(uid):
    try:
        from . import ns_diem_danh
    except ImportError:
        return None
    return ns_diem_danh.dang_goi(uid)


@route('GET', T.DUONG)
def cho(x):
    """?tu=<stt đang có>&lau=0: hỏi rồi về ngay. p: phòng đang mở trên màn, để biết báo ai đang soạn tin cho ai. nghi: số giây nên nghỉ trước khi hỏi lại.
    dd: điểm danh đang gọi; ddc: mã điểm danh màn đang hiện, để hết gọi thì cũng báo ngay. soan: [[phòng, người đang soạn]]. im: 1 khi người này đang ngoài ca, tin mới không kêu trừ tin khẩn."""
    from .tai_khoan import theo_phien
    q, uid = x.q, x.user['id']
    try:
        tu, phong = int(q.get('tu') or -1), int(q.get('p') or 0)
    except ValueError:
        raise Loi('Mốc tin chưa đúng') from None
    han, dai = time.monotonic() + T.CHO, q.get('lau') != '0'
    B.thay(uid, phong)
    if tu >= 0:
        _da_nhan(uid, tu)
    nghi = 0
    while True:
        truoc, het = B.dau(uid), not dai or time.monotonic() >= han
        (n, kq), dd, go = _moi(uid, tu, het), _diem_danh(uid), B.lay_soan(uid)
        if kq or go or het or str((dd or {}).get('id') or '') != (q.get('ddc') or ''):
            break
        nen.nha()  # chờ tới nửa phút: trả kết nối cho lượt khác, tỉnh dậy thì nen.db() mượn lại
        if not B.ngu(uid, truoc, han):
            nghi = 20
            break
        B.thay(uid)
        if not theo_phien(x.tk)[0]:  # trong lúc chờ: đăng xuất, bị khóa
            raise Loi('Hãy đăng nhập lại', 401)
    if not kq:  # chưa kèm dấu đã xem của người khác thì giữ số cũ, để lần có tin sau đó mang theo
        n = tu if tu >= 0 and tu < n and not het else n
    return {'stt': n, 'toi': uid, **({'cuoi': nen.db().execute('SELECT COALESCE(MAX(id),0) FROM tc_tin').fetchone()[0]} if tu < 0 else {}), **(kq or {}), 'so': T.so_chua(uid), 'on': T.dang_mo(), 'dd': dd, **({'im': 1} if kq and kq.get('tin') and gio_nghi.ngoai_ca([uid]) else {}), **({'soan': go} if go else {}), **({'nghi': nghi} if nghi else {})}


@route('POST', '/tt/api/tc/soan')
def soan(x):
    """{p}: tôi đang gõ ở phòng này. Chỉ nằm trong bộ nhớ, chỉ báo người trong phòng đang mở đúng phòng đó; nhóm đông thì bỏ qua."""
    p = T.trong_phong(x.user['id'], so_nguyen(x.body.get('p'), 'Cuộc trò chuyện'))
    B.soan(x.user['id'], p['id'], T.nguoi_trong(p['id']))
