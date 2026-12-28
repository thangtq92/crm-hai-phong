"""Chat nội bộ, phần báo tức thời: ai đang giữ đường chờ, đánh thức đúng người, ai đang soạn tin, việc nặng làm sau khi đã trả lời người gửi.
Chỉ dùng bộ nhớ, không đụng dữ liệu. Nơi khác vẫn gọi qua trao_doi (T.danh_thuc, T.dang_mo...)."""
import logging
import queue
import threading
import time

TOI_DA_CHO = 300  # lượt chờ cùng lúc của cả máy chủ
MOI_NGUOI = 6     # mỗi tài khoản: nhiều thẻ, nhiều máy
SOAN_NHOM = 20    # nhóm đông hơn thì không báo ai đang soạn, đỡ đánh thức cả nhóm vì một người gõ
SOAN_GIAN = 2     # giây, một người trong một phòng báo lại nhanh nhất

_khoa = threading.Lock()
_ban = {}   # id tài khoản: số lần có tin mới
_cho = {}   # id tài khoản: [lượt đang chờ]
_thay = {}  # id tài khoản: lần cuối thấy máy người đó
_xem = {}   # id tài khoản: stt của dấu đã nhận, đã xem gần nhất mà người này cần biết ngay (tin của mình có người xem)
_mo = {}    # id tài khoản: phòng đang mở trên màn hình
_soan = {}  # id người nhận: {(phòng, người đang soạn)} chưa đưa tới máy họ
_soan_luc = {}  # (phòng, người soạn): lần báo gần nhất


class _Luot(threading.Event):
    """Một lượt đang chờ của một thẻ. bo=True: phải nhường chỗ cho thẻ mới hơn."""
    bo = False


def danh_thuc(ai, xem=0):
    """Chỉ gọi dậy lượt chờ của đúng những người này, người khác ngủ yên. xem: stt của dấu đã nhận, đã xem vừa ghi mà họ cần thấy ngay."""
    with _khoa:
        for i in ai:
            _ban[i] = _ban.get(i, 0) + 1
            if xem:
                _xem[i] = max(xem, _xem.get(i, 0))
        ls = [t for i in ai for t in _cho.get(i, ())]
    for t in ls:
        t.set()


def dau(uid):
    """Số lần đã được gọi, đọc TRƯỚC khi hỏi dữ liệu rồi đưa cho ngu(), để không lỡ tin tới đúng lúc đang hỏi."""
    with _khoa:
        return _ban.get(uid, 0)


def can_xem(uid, tu):
    """Từ số tu có dấu đã xem nào người này cần thấy ngay không."""
    return _xem.get(uid, 0) > tu


def thay(uid, phong=None):
    with _khoa:
        _thay[uid] = time.monotonic()
        if phong is not None:
            _mo[uid] = phong


def dang_mo():
    """Người đang mở CRM: có hỏi tin trong hơn một phút gần đây."""
    han = time.monotonic() - 75
    with _khoa:
        for i in [i for i, t in _thay.items() if t < han]:
            del _thay[i]
            _mo.pop(i, None)
        return sorted(_thay)


def ngu(uid, truoc, han):
    """Chờ tới khi có gì mới cho người này hoặc hết giờ. Trả False khi phải nhường chỗ."""
    luot = _Luot()
    with _khoa:
        if _ban.get(uid, 0) != truoc:
            return True
        ds = _cho.setdefault(uid, [])
        if sum(map(len, _cho.values())) >= TOI_DA_CHO:
            if not ds:
                del _cho[uid]
            return False
        cu = ds.pop(0) if len(ds) >= MOI_NGUOI else None
        ds.append(luot)
    if cu:
        cu.bo = True
        cu.set()
    luot.wait(max(0, han - time.monotonic()))
    with _khoa:
        if luot in ds:
            ds.remove(luot)
        if not ds and _cho.get(uid) is ds:
            del _cho[uid]
    return not luot.bo


# ---------- Đang soạn tin ----------
def soan(uid, pid, trong):
    """Người uid đang gõ ở phòng pid. Chỉ báo người trong phòng đang mở đúng phòng đó. trong: id mọi người trong phòng."""
    luc = time.monotonic()
    with _khoa:
        if len(trong) > SOAN_NHOM or luc - _soan_luc.get((pid, uid), -9) < SOAN_GIAN:
            return
        if len(_soan_luc) > 500:
            for k in [k for k, t in _soan_luc.items() if luc - t > 60]:
                del _soan_luc[k]
        _soan_luc[pid, uid] = luc
        ai = [i for i in trong if i != uid and _mo.get(i) == pid and i in _cho]
        for i in ai:
            _soan.setdefault(i, set()).add((pid, uid))
    danh_thuc(ai)


def lay_soan(uid):
    """[[phòng, người đang soạn]] vừa có cho người này, lấy xong thì hết."""
    if uid not in _soan:
        return []
    with _khoa:
        return sorted(map(list, _soan.pop(uid, ())))


# ---------- Việc nặng làm sau ----------
_viec = queue.SimpleQueue()
_tho = None


def _chay():
    while True:
        fn = _viec.get()
        try:
            fn()
        except Exception:  # một việc hỏng không được làm dừng các việc sau
            logging.exception('Chat: việc làm sau bị lỗi')


def tra_roi(x, fn):
    """Làm ngay sau khi câu trả lời đã gửi đi (may_chu chạy x.sau): đánh thức cả nhóm trước thì người gửi phải xếp hàng sau mọi người nhận."""
    ds = getattr(x, 'sau', None)
    fn() if ds is None else ds.append(fn)


def lam_sau(fn):
    """Báo chuông, đẩy ra máy: làm ở luồng riêng, đúng thứ tự, người gửi không phải chờ."""
    global _tho
    if not _tho:
        with _khoa:
            if not _tho:
                _tho = threading.Thread(target=_chay, name='chat-sau', daemon=True)
                _tho.start()
    _viec.put(fn)
