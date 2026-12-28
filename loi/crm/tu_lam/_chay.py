"""Soạn đề xuất, đọc lại trạng thái, chạy, quét. Một việc với một đối tượng trong một đợt chỉ có một dòng, do ràng buộc UNIQUE của bảng tu_lam_dx giữ.

Kết quả (kq): cho (chờ người bấm), dang (đang chạy), giu (người chạy nguyên), sua (người sửa rồi chạy), bo (người bỏ), tu_chay (CRM tự chạy), hong (chạy lỗi), het (không còn cần).
"""
import datetime as dt
import hashlib
import json
import re
import threading
import time
from contextlib import contextmanager

from .. import core
from ..core import LOCK, Loi, bay_gio, chuan_sdt, chuoi, hom_nay, one
from . import SO, CamLam, co_dong, ghi_hong, muc, nap, rao, tat

TOI_DA = 200    # đối tượng nhiều nhất một việc xét trong một lượt quét
KET = 10        # phút: đang chạy lâu hơn thì coi là máy tắt giữa chừng
NHIP = 300      # giây giữa hai lượt quét
DA_DOI = 'Tình hình đã đổi so với lúc soạn. CRM đã soạn lại, xem lại rồi hãy chạy'
CHUA_RO = 'Đứt giữa chừng, chưa rõ đã làm xong hay chưa. Kiểm lại trước khi chạy lại'
TRUOC_HONG = 'Lần trước chạy chưa xong hoặc bị hỏng. Kiểm lại rồi hãy bấm chạy'


def _hoi(db, fn, *a):
    """Gọi hàm chỉ đọc của việc. Hàm đó lỡ ghi thì bị chặn."""
    with rao(db, chi_doc=True):
        return fn(db, *a)


def _dau(tt):
    return hashlib.md5(json.dumps(tt, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


def _che(s, dai):
    return re.sub(r'(?<!\d)0\d{9,10}(?!\d)', '(số)', chuoi(s, dai))


def _chan(db, v, doi_tuong):
    """(lý do không được liên hệ, mã khách, người phụ trách khách). Không biết số khách thì không kiểm được, nên cũng chặn."""
    if not v.khach:
        return '', None, None
    kid, sdt = _hoi(db, v.khach, doi_tuong)
    so = chuan_sdt(sdt)
    c = one(db.execute('SELECT id,phone,dnc,owner_id FROM customers WHERE id=?', (kid,)) if kid else db.execute('SELECT id,phone,dnc,owner_id FROM customers WHERE phone=?', (so,)))
    if kid and not c:
        return 'Khách không còn trong CRM', None, None
    ds = json.dumps([s for s in {so, c['phone'] if c else ''} if s])
    if ds == '[]':
        return 'Không rõ số của khách nên không kiểm được khách có chặn liên hệ hay không', None, None
    chan = c and c['dnc'] or db.execute("""SELECT 1 FROM chan_so WHERE phone IN(SELECT value FROM json_each(?1))
        UNION ALL SELECT 1 FROM customers WHERE dnc=1 AND phone IN(SELECT value FROM json_each(?1))""", (ds,)).fetchone()
    return ('Khách đã chặn liên hệ' if chan else ''), *((c['id'], c['owner_id']) if c else (None, None))


def _nay(db, v, doi_tuong):
    """Đọc tình hình mới nhất: (trạng thái hoặc None, lý do phải thôi, mã khách, dấu để so). Khách đổi người phụ trách cũng tính là đã đổi."""
    tt = _hoi(db, v.trang_thai, doi_tuong)
    if tt is None:
        return None, 'Không còn cần làm', None, ''
    chan, kid, chu = _chan(db, v, doi_tuong)
    return tt, chan, kid, _dau([tt, chu])


def lay(db, i):
    return one(db.execute('SELECT * FROM tu_lam_dx WHERE id=?', (i,)))


def _het(db, v, doi_tuong, ly_do, tru=0, lai=False):
    db.execute(f"UPDATE tu_lam_dx SET kq='het',ly_do=?,luc=? WHERE viec=? AND doi_tuong=? AND id<>? AND kq IN('cho'{",'hong'" if lai else ''})", (ly_do, bay_gio(), v.ma, doi_tuong, tru))


def soan(db, v, doi_tuong, lai=False):
    """Soạn đề xuất, hoặc soạn lại nếu tình hình đã đổi. Trả dòng của đợt này, None nếu không còn gì để làm. Gọi trong lúc giữ khóa ghi.
    Dòng đã chạy, đã bỏ trong đợt này thì giữ nguyên. lai=True: người bấm chạy lại một dòng hỏng."""
    doi_tuong = str(doi_tuong)
    tt, thoi, kid, dau = _nay(db, v, doi_tuong)
    if thoi:
        _het(db, v, doi_tuong, thoi, lai=lai)
        return None
    dot = str(_hoi(db, v.dot, doi_tuong, tt) if v.dot else hom_nay())
    khoa = 'SELECT * FROM tu_lam_dx WHERE viec=? AND doi_tuong=? AND dot=?', (v.ma, doi_tuong, dot)
    cu = one(db.execute(*khoa))
    if cu and (cu['kq'] not in ('cho', 'het', *(['hong'] if lai else [])) or cu['kq'] != 'het' and cu['dau'] == dau):
        return cu
    d = _hoi(db, v.soan, doi_tuong, tt)
    if not d:
        _het(db, v, doi_tuong, 'Không còn cần làm', lai=lai)
        return None
    o = dict(customer_id=kid, giao=d.get('giao'), ten=_che(d['ten'], 200), can_cu=_che(d['can_cu'], 500), mo_ta=_che(d['mo_ta'], 2000), lam=json.dumps(d.get('lam') or {}, ensure_ascii=False),
             duong=d['duong'] if str(d.get('duong') or '').startswith('#') else '', dau=dau, muc=muc(db, v))
    co_dong(db, v.ma)
    if cu:
        db.execute(f"UPDATE tu_lam_dx SET {','.join(k + '=?' for k in o)},kq='cho',nguoi=NULL,luc='',ly_do='',lam_sua='',lan_soan=lan_soan+1 WHERE id=?", (*o.values(), cu['id']))
    else:  # hai lượt soạn cùng lúc: lượt sau không chen được, đọc lại dòng của lượt trước
        o |= dict(viec=v.ma, doi_tuong=doi_tuong, dot=dot, tao=bay_gio())
        db.execute(f"INSERT INTO tu_lam_dx({','.join(o)}) VALUES({','.join('?' * len(o))}) ON CONFLICT(viec,doi_tuong,dot) DO NOTHING", (*o.values(),))
    r = one(db.execute(*khoa))
    _het(db, v, doi_tuong, 'Đã có đợt mới', r['id'])
    return r


def _nhan(db, v, r, uid, lam_sua=''):
    """Giữ quyền chạy dòng này. Chỉ một nơi giữ được, dù bấm hai lần hay hai máy chạy cùng lúc."""
    return db.execute("""UPDATE tu_lam_dx SET kq='dang',nguoi=?,luc=?,muc=?,lam_sua=?,ly_do='' WHERE id=? AND dau=? AND kq IN('cho','hong')
        AND NOT EXISTS(SELECT 1 FROM tu_lam_dx c WHERE c.viec=tu_lam_dx.viec AND c.doi_tuong=tu_lam_dx.doi_tuong AND c.kq='dang')""", (uid, bay_gio(), muc(db, v), lam_sua, r['id'], r['dau'])).rowcount == 1


def _doc(r):
    """Dòng đưa cho hàm của việc: lam đã là dict, lấy bản người sửa nếu có."""
    return r | {'lam': json.loads(r['lam_sua'] or r['lam'])}


def _hong(db, i, e, cau='Chạy bị lỗi, chưa làm được'):
    db.execute("UPDATE tu_lam_dx SET kq='hong',tay=1,ly_do=? WHERE id=?", (_che(e.msg if isinstance(e, Loi) else e if isinstance(e, CamLam) else cau, 300), i))


def _lam(db, v, i, kq, da_gui=None):
    """Chạy phần ghi dữ liệu của một dòng đang giữ. Lỗi thì bỏ hết phần đã ghi, chỉ còn dòng báo hỏng."""
    d = _doc(lay(db, i)) | {'da_gui': da_gui}
    db.execute('SAVEPOINT tu_lam')
    try:
        with rao(db):
            v.chay(db, d)
        db.execute('RELEASE tu_lam')
    except Exception as e:  # noqa: BLE001
        db.execute('ROLLBACK TO tu_lam')
        db.execute('RELEASE tu_lam')
        if not isinstance(e, Loi):
            ghi_hong(v.ma, e)
        _hong(db, i, e, CHUA_RO if v.gui else 'Chạy bị lỗi, chưa làm được')
        return False
    from ._do import phut_tay
    db.execute('UPDATE tu_lam_dx SET kq=?,luc=?,phut=? WHERE id=?', (kq, bay_gio(), phut_tay(db, v.ma), i))
    return True


@contextmanager
def _ghi():
    """Một lượt ghi ngắn, giữ khóa của máy chủ và khóa ghi của tệp dữ liệu từ đầu, để đọc xong rồi ghi không bị ai chen vào giữa."""
    with LOCK:
        db = core.db()
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise


def _chay_gui(v, i, kq):
    """Việc phải chờ mạng: đọc lại lần cuối, gửi khi không giữ khóa, rồi mới ghi kết quả."""
    with _ghi() as db:
        r = lay(db, i)
        if not r or r['kq'] != 'dang':
            return
        _, thoi, _, dau = _nay(db, v, r['doi_tuong'])
        if tat(db, v.ma) or thoi or dau != r['dau']:
            db.execute("UPDATE tu_lam_dx SET kq='cho',nguoi=NULL,luc='',lam_sua='' WHERE id=?", (i,))
            if not tat(db, v.ma):
                soan(db, v, r['doi_tuong'])
            return
    try:
        da_gui = v.gui(_doc(r))
    except Exception as e:  # noqa: BLE001
        ghi_hong(v.ma, e)
        with _ghi() as db:
            _hong(db, i, e, CHUA_RO)
        return
    with _ghi() as db:
        _lam(db, v, i, kq, da_gui)


def nguoi_chay(db, v, r, uid, dau, chu=None):
    """Người bấm chạy. Trả {chay, ly_do, dx}. chay=False thì chưa làm gì, dx là bản soạn lại (None nếu hết cần). Không ném lỗi sau khi đã soạn lại, để bản mới được lưu."""
    if tat(db, v.ma):
        raise Loi('Việc này đang tắt nên không chạy được', 409)
    if r['kq'] not in ('cho', 'hong'):
        raise Loi('Đề xuất này đã được xử lý rồi', 409)
    moi = soan(db, v, r['doi_tuong'], lai=True)
    if not moi:
        return {'chay': False, 'ly_do': lay(db, r['id'])['ly_do'], 'dx': None}
    if moi['id'] != r['id'] or moi['dau'] != dau:
        return {'chay': False, 'ly_do': DA_DOI, 'dx': moi['id']}
    sua = moi['lam_sua']  # chạy lại dòng hỏng: màn đang hiện chữ người đã sửa
    if chu is not None and v.sua:
        lam = json.loads(moi['lam'])
        if not (chu := chuoi(chu, 2000)):
            raise Loi('Nội dung đang trống')
        sua = json.dumps(lam | {v.sua: chu}, ensure_ascii=False) if chu != lam.get(v.sua) else ''
    if not _nhan(db, v, moi, uid, sua):
        raise Loi('Đề xuất này đang được chạy', 409)
    kq = 'sua' if sua else 'giu'
    if v.gui:  # luồng này chờ tới khi lượt ghi hiện tại lưu xong rồi mới đọc lại dòng
        threading.Thread(target=_an_toan, args=(v, lambda: _chay_gui(v, moi['id'], kq)), daemon=True, name='tu-lam-gui').start()
        return {'chay': True, 'ly_do': '', 'dx': moi['id'], 'dang': True}
    xong = _lam(db, v, moi['id'], kq)
    return {'chay': xong, 'ly_do': '' if xong else lay(db, moi['id'])['ly_do'], 'dx': moi['id']}


def nguoi_bo(db, v, r, uid, ly_do):
    if db.execute("UPDATE tu_lam_dx SET kq='bo',nguoi=?,luc=?,ly_do=? WHERE id=? AND kq IN('cho','hong')", (uid, bay_gio(), ly_do, r['id'])).rowcount != 1:
        raise Loi('Đề xuất này đã được xử lý rồi', 409)


# ---------- Quét ----------
def _an_toan(v, fn):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        ghi_hong(v.ma, e)


def _tu_chay(db, v, r):
    """Tự chạy một dòng nếu mức cho phép. Trả mã dòng khi còn phần gửi phải làm ngoài khóa."""
    m = muc(db, v)
    if r['kq'] != 'cho' or r['tay'] or m < 2:
        return None
    truoc = db.execute("SELECT kq FROM tu_lam_dx WHERE viec=? AND doi_tuong=? AND id<>? AND kq<>'het' ORDER BY id DESC LIMIT 1", (v.ma, r['doi_tuong'], r['id'])).fetchone()
    if truoc and truoc[0] in ('hong', 'dang'):  # đợt trước chưa rõ đã xong hay chưa: sang đợt mới cũng không tự làm lại
        db.execute('UPDATE tu_lam_dx SET tay=1,ly_do=? WHERE id=?', (TRUOC_HONG, r['id']))
        return None
    if m == 2 and (trong := _hoi(db, v.khung, _doc(r))) is not True:
        db.execute('UPDATE tu_lam_dx SET ly_do=? WHERE id=?', (_che(trong or 'Vượt giới hạn', 300), r['id']))
        return None
    if _nhan(db, v, r, None):
        if v.gui:
            return r['id']
        _lam(db, v, r['id'], 'tu_chay')
    return None


def mot(v, doi_tuong):
    """Soạn, và chạy nếu được, cho một đối tượng. False: việc đang tắt."""
    with _ghi() as db:
        if tat(db, v.ma):  # xét lại trước từng đối tượng: tắt giữa chừng thì dừng ngay ở đây
            return False
        r = soan(db, v, doi_tuong)
        cho_gui = _tu_chay(db, v, r) if r else None
    if cho_gui:
        _chay_gui(v, cho_gui, 'tu_chay')
    return True


def quet(v):
    """Một lượt: tìm đối tượng, soạn, tự chạy phần được phép. Dòng chờ mà đối tượng không còn trong danh sách thì xét lại."""
    if not v.tim:
        return
    with core.doc() as db:
        if tat(db, v.ma):
            return
        ds = [str(i) for i in v.tim(db)][:TOI_DA]
        cu = [r[0] for r in db.execute("SELECT DISTINCT doi_tuong FROM tu_lam_dx WHERE viec=? AND kq='cho' LIMIT ?", (v.ma, TOI_DA * 5))]
    for i in dict.fromkeys(ds + cu):
        if _an_toan(v, lambda i=i: mot(v, i)) is False:
            return
        time.sleep(.01)  # nhường người đang dùng


def quet_nen(v):
    threading.Thread(target=_an_toan, args=(v, lambda: quet(v)), daemon=True, name='tu-lam-quet').start()


def don_ket():
    """Dòng đang chạy dở vì máy tắt: không tự chạy lại, để người kiểm."""
    han = (dt.datetime.now() - dt.timedelta(minutes=KET)).isoformat(timespec='seconds')
    with _ghi() as db:
        db.execute("UPDATE tu_lam_dx SET kq='hong',tay=1,ly_do=? WHERE kq='dang' AND luc<?", (CHUA_RO, han))


def vong_lap():
    nap()
    if not SO:  # chưa có việc nào thì không giữ luồng
        return
    time.sleep(60)  # vừa mở máy thì nhường người dùng vào trước
    while True:
        try:
            don_ket()
        except Exception as e:  # noqa: BLE001
            ghi_hong('dọn việc dở', e)
        for v in list(SO.values()):
            _an_toan(v, lambda v=v: quet(v))
        time.sleep(NHIP)
