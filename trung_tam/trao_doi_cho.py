"""Chat nội bộ: đường trình duyệt giữ mở để nhận tin tức thời, kèm số chưa đọc, ai đang mở CRM và lượt điểm danh đang gọi."""
import time

from . import nen
from . import trao_doi as T
from .nen import Loi, ghi, route, rows


def _da_nhan(uid, tu):
    """Trình duyệt hỏi tiếp từ số tu, tức là đã cầm mọi tin tới số đó: ghi là máy đã nhận, báo cho người gửi."""
    ds = nen.db().execute("""SELECT v.phong_id,MAX(t.id),MIN(v.nhan_den) FROM tc_tv v JOIN tc_tin t ON t.phong_id=v.phong_id AND t.id>v.nhan_den AND t.stt<=? WHERE v.tk_id=? AND v.ra='' GROUP BY 1""", (tu, uid)).fetchall()
    if not ds:
        return
    ai = set()
    with ghi() as d:
        for p, den, cu in ds:
            d.execute('UPDATE tc_tv SET nhan_den=MAX(nhan_den,?),stt=? WHERE phong_id=? AND tk_id=?', (den, T.stt(d), p, uid))
            ai |= {r[0] for r in d.execute('SELECT DISTINCT tk_id FROM tc_tin WHERE phong_id=? AND id>? AND id<=? AND tk_id IS NOT NULL', (p, cu, den))}
    T.danh_thuc(ai - {uid})


def _moi(uid, tu):
    """(số mới nhất, những gì đổi từ số tu tới đó ở các phòng của người này hoặc None)."""
    d = nen.db()
    n = d.execute('SELECT n FROM tc_dem').fetchone()[0]
    if tu < 0 or tu > n:  # lần đầu, hoặc dữ liệu vừa khôi phục từ bản sao cũ
        return n, {'lai': tu >= 0}
    if tu == n:
        return n, None
    tin = rows(d.execute("SELECT t.* FROM tc_tin t JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' WHERE t.stt>? AND t.stt<=? ORDER BY t.id LIMIT 301", (uid, tu, n)))
    tin += rows(d.execute("SELECT t.* FROM tc_an a JOIN tc_tin t ON t.id=a.tin_id JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=a.tk_id AND v.ra='' WHERE a.tk_id=? AND a.stt>? AND (t.stt<=? OR t.stt>?) LIMIT 301", (uid, tu, tu, n)))
    if len(tin) > 300:
        return n, {'lai': True}
    pid = {t['phong_id'] for t in tin} | {r[0] for r in d.execute("SELECT DISTINCT b.phong_id FROM tc_tv b JOIN tc_tv v ON v.phong_id=b.phong_id AND v.tk_id=? AND v.ra='' WHERE b.stt>?", (uid, tu))} | {
        r[0] for r in d.execute("SELECT p.id FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.tk_id=? WHERE p.stt>?", (uid, tu))}
    ra = [r[0] for r in d.execute("SELECT v.phong_id FROM tc_tv v JOIN tc_phong p ON p.id=v.phong_id WHERE v.tk_id=? AND ((v.ra<>'' AND v.stt>?) OR (p.an=1 AND p.stt>?))", (uid, tu, tu))]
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
    """?tu=<stt đang có>&lau=0: hỏi rồi về ngay. nghi: số giây nên nghỉ trước khi hỏi lại. dd: điểm danh đang gọi; ddc: mã điểm danh màn đang hiện, để hết gọi thì cũng báo ngay."""
    from .tai_khoan import theo_phien
    q, uid = x.q, x.user['id']
    try:
        tu = int(q.get('tu') or -1)
    except ValueError:
        raise Loi('Mốc tin chưa đúng') from None
    han, dai = time.monotonic() + T.CHO, q.get('lau') != '0'
    T.thay(uid)
    if tu >= 0:
        _da_nhan(uid, tu)
    nghi = 0
    while True:
        with T._co:
            truoc = T._ban.get(uid, 0)
        (n, kq), dd = _moi(uid, tu), _diem_danh(uid)
        if kq or not dai or str((dd or {}).get('id') or '') != (q.get('ddc') or '') or time.monotonic() >= han:
            break
        if not T.ngu(uid, truoc, han):
            nghi = 20
            break
        T.thay(uid)
        if not theo_phien(x.tk)[0]:  # trong lúc chờ: đăng xuất, bị khóa
            raise Loi('Hãy đăng nhập lại', 401)
    return {'stt': n, 'toi': uid, **({'cuoi': x.db.execute('SELECT COALESCE(MAX(id),0) FROM tc_tin').fetchone()[0]} if tu < 0 else {}), **(kq or {}), 'so': T.so_chua(uid), 'on': T.dang_mo(), 'dd': dd, **({'nghi': nghi} if nghi else {})}
