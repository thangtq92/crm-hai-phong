"""Chat nội bộ: gắn thẻ xem trước vào tin có link. Gửi tin không phải chờ: link của CRM và link vừa có người gửi thì có thẻ ngay, link mới thì luồng nền tải rồi báo cho người trong phòng."""
import json
import logging
import queue
import threading

from . import cai_dat_ht, chan_don, nen, tai_ngoai, trao_doi_anh, xem_link
from . import trao_doi as T
from .nen import Loi, ghi, lui_ngay, route, rows

THO, HANG = 2, 200  # luồng tải; link chờ nhiều nhất, đông hơn thì link mới không có thẻ
MUC = [(60, 10, ''), (3600, 80, ''), (86400, 300, '')]  # link mới một người được nhờ máy chủ tải
_chan = chan_don.bo_dem()  # đếm riêng: vượt mức thì tin vẫn gửi, chỉ là không có thẻ
_hang, _khoa, _dang, _tho = queue.Queue(HANG), threading.Lock(), set(), []


def nhan(x, tids):
    """Gọi sau khi đã ghi tin, trước khi trả lời. Hỏng gì ở đây cũng không được làm hỏng việc gửi tin."""
    try:
        if tids and cai_dat_ht.lay()['xem_link']:
            _nhan(x.host, x.user['id'], tids)
    except Exception:
        logging.exception('Không gắn được thẻ xem trước link')


def _nhan(host, uid, tids):
    gan, co, bo = [], [], []
    for t in rows(nen.db().execute("SELECT t.id,t.nd,g.khoa cu FROM tc_tin t LEFT JOIN tc_tin_link g ON g.tin_id=t.id WHERE t.id IN(SELECT value FROM json_each(?)) AND t.kieu='tin' AND t.xoa=''", (json.dumps(list(tids)),))):
        url = xem_link.tim(t['nd'])
        minh = xem_link.cua_crm(url, host)
        if not url or not minh and not xem_link.tai_duoc(url):
            bo += [t['id']] if t['cu'] else []
            continue
        k = xem_link.khoa(url, minh)
        if k != t['cu']:
            gan.append((t['id'], k, url, minh))
    can = {k: (url, minh) for _, k, url, minh in gan}
    for k, (url, minh) in can.items():
        r = xem_link.con_han(k)
        if r is None and minh:
            xem_link.nho(k, url, xem_link.tai_cho(url))
        if minh or r and r['tieu']:
            co.append(k)
    if gan or bo:
        with ghi() as d:
            d.executemany('DELETE FROM tc_tin_link WHERE tin_id=?', [(i,) for i in bo])
            d.executemany('INSERT OR REPLACE INTO tc_tin_link VALUES(?,?)', [(i, k) for i, k, _, _ in gan])
            d.executemany('UPDATE tc_tin SET stt=? WHERE id=?', [(T.stt(d), i) for i in bo + [i for i, k, _, _ in gan if k in co]])
    for k, (url, minh) in can.items():
        if not minh and xem_link.con_han(k) is None:
            _xep(uid, k, url)


# ---------- Tải ở nền ----------
def _xep(uid, k, url):
    with _khoa:
        if k in _dang:
            return
        try:
            _chan.qua(uid, 'link', MUC)
            _hang.put_nowait((k, url))
        except (Loi, queue.Full):
            return
        _dang.add(k)
        if len(_tho) < THO:
            _tho.append(threading.Thread(target=_chay, daemon=True, name=f'chat-link-{len(_tho)}'))
            _tho[-1].start()


def _chay():
    while True:
        k, url = _hang.get()
        try:
            _lam(k, url)
        except Exception:
            logging.exception('Không tải được thẻ xem trước link')
        finally:
            with _khoa:
                _dang.discard(k)
            nen.nha()


def _lam(k, url):
    if not cai_dat_ht.lay()['xem_link']:
        return
    try:
        t, giu = xem_link.tai(url), xem_link.GIU
    except tai_ngoai.Hong as e:
        t, giu = None, xem_link.GIU_MAT if isinstance(e, tai_ngoai.MatNoi) else xem_link.GIU_HONG
    if xem_link.nho(k, url, t, giu if t is None or t['tieu'] else xem_link.GIU_HONG):
        _bao(k)


def _bao(k):
    """Các tin vừa gửi có link này: báo cho người trong phòng để thẻ hiện ra. Tin cũ hơn thì thấy thẻ ở lần mở sau."""
    with ghi() as d:
        ds = d.execute("SELECT t.id,t.phong_id FROM tc_tin_link g JOIN tc_tin t ON t.id=g.tin_id WHERE g.khoa=? AND t.xoa='' AND t.luc>? ORDER BY t.id DESC LIMIT 100", (k, lui_ngay(1 / 48))).fetchall()
        d.executemany('UPDATE tc_tin SET stt=? WHERE id=?', [(T.stt(d), r[0]) for r in ds])
    p = {r[1] for r in ds}
    T.danh_thuc({r[0] for r in nen.db().execute(f"SELECT tk_id FROM tc_tv WHERE ra='' AND phong_id IN({T.dau_hoi(p)})", list(p))})


# ---------- Ảnh, dọn ----------
def _xem_duoc(uid, ma):
    return nen.db().execute(f"""SELECT 1 FROM tc_link l JOIN tc_tin_link g ON g.khoa=l.khoa JOIN tc_tin t ON t.id=g.tin_id AND t.xoa='' JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' AND {T.MOI}
        JOIN tc_phong p ON p.id=v.phong_id AND p.an=0 WHERE l.anh=? LIMIT 1""", (uid, ma)).fetchone()


@route('GET', '/tt/api/tc/link-anh')
def anh(x):
    """?ma= : ảnh của thẻ, chỉ người đang ở trong phòng có tin mang link đó."""
    ma = x.q.get('ma') or ''
    if len(ma) != 24 or not _xem_duoc(x.user['id'], ma):
        raise Loi('Không có ảnh', 404)
    return trao_doi_anh.dua(x, xem_link.THU_MUC, ma)


def don():
    """Mỗi ngày một lần: bỏ thẻ của tin đã thu hồi, link hết hạn không còn tin nào mang, ảnh không còn thẻ nào dùng."""
    with ghi() as d:
        d.execute("DELETE FROM tc_tin_link WHERE tin_id IN(SELECT g.tin_id FROM tc_tin_link g LEFT JOIN tc_tin t ON t.id=g.tin_id WHERE t.id IS NULL OR t.xoa<>'')")
        d.execute('DELETE FROM tc_link WHERE het<? AND NOT EXISTS(SELECT 1 FROM tc_tin_link g WHERE g.khoa=tc_link.khoa)', (nen.bay_gio(),))
    return trao_doi_anh.don(xem_link.THU_MUC, lambda: {r[0] for r in nen.db().execute("SELECT DISTINCT anh FROM tc_link WHERE anh<>''")})
