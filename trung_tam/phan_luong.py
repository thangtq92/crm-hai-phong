"""Một chỗ cho Trung tâm hỏi nhiều dự án cùng lúc. Màn nào cần số của nhiều dự án thì gọi hoi(), không tự mở luồng.

Mỗi dự án nhận tối đa MOI_DU_AN câu hỏi cùng lúc, nên một dự án chậm không kéo cả hệ thống. Nhiều người hỏi cùng một số thì chỉ tính một lần (gop)."""
import logging
import threading
import time

from .nen import Loi

MOI_DU_AN = 6
CHAM, HONG, BAN = 'Dự án trả lời quá lâu', 'Chưa đọc được số của dự án này', 'Dự án đang bận, chờ ít giây rồi xem lại'
_khoa, _cho, _chung = threading.Lock(), {}, {}  # mã dự án -> số chỗ; khóa -> lượt đang tính


class _Luot:
    def __init__(self):
        self.xong, self.kq, self.loi = threading.Event(), None, None


def gop(khoa, lam, cho=30):
    """Kết quả của lam(). Đang có người tính đúng khóa này thì chờ dùng chung, kể cả khi lượt đó báo lỗi. khoa phải gồm mọi thứ làm kết quả khác nhau."""
    with _khoa:
        l = _chung.get(khoa)
        chu = l is None
        if chu:
            l = _chung[khoa] = _Luot()
    if not chu:
        if not l.xong.wait(cho):
            raise Loi(CHAM, 504)
        if l.loi:
            raise Loi(l.loi.msg, l.loi.code) if isinstance(l.loi, Loi) else Loi(HONG, 502)
        return l.kq
    try:
        l.kq = lam()
        return l.kq
    except Exception as e:
        l.loi = e
        raise
    finally:
        with _khoa:
            _chung.pop(khoa, None)
        l.xong.set()


def hoi(cac_ma, lam, cho, ten=''):
    """{mã: lam(mã)}, hỏi cùng lúc nên lâu bằng dự án chậm nhất, nhiều nhất cho + 1 giây. Dự án hỏng thì giá trị là câu báo (chữ). ten: tên màn, để ghi sổ lỗi."""
    kq, cac_ma = {}, list(dict.fromkeys(cac_ma))
    het = time.monotonic() + cho + 1

    def mot(ma):
        with _khoa:
            cua = _cho.setdefault(ma, threading.BoundedSemaphore(MOI_DU_AN))
        if not cua.acquire(timeout=max(0, het - time.monotonic() - .1)):
            kq[ma] = BAN
            return
        try:
            kq[ma] = lam(ma)
        except Loi as e:
            kq[ma] = e.msg
        except Exception:
            logging.exception('%s, dự án %s', ten or 'Hỏi dự án', ma)
            kq[ma] = HONG
        finally:
            cua.release()
    ds = [threading.Thread(target=mot, args=(ma,), daemon=True) for ma in cac_ma]
    for t in ds:
        t.start()
    for t in ds:
        t.join(max(0, het - time.monotonic()))
    return {ma: kq.get(ma, CHAM) for ma in cac_ma}
