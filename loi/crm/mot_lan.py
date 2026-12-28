"""Chống ghi trùng cho mọi lệnh lưu, dùng chung cho dự án và Trung tâm. Không nạp gì khác của gói crm (Trung tâm nạp riêng tệp này như chong_don.py).

Trình duyệt gửi kèm mã lượt X-Lan. Mạng rớt lúc chờ trả lời, người dùng bấm lại đúng lệnh đó thì mã giữ nguyên: lượt trước đã lưu xong thì trả lại kết quả cũ, đang chạy thì chờ, bị lỗi thì mới làm lại.
Nhớ trong bộ nhớ 10 phút, máy chủ mở lại thì quên. Không có mã, hoặc mã lạ thì chạy như thường."""
import hashlib
import re
import threading
import time
from contextlib import contextmanager

GIU, TOI_DA, LON_NHAT, CHO = 600, 400, 65536, 10  # giây nhớ; số lượt nhớ; byte một kết quả; giây chờ lượt trước


class _Luot:
    def __init__(self):
        self.xong, self.luc, self.kq = threading.Event(), time.monotonic(), None


class MotLan:
    def __init__(self, Loi):
        self.Loi, self._ds, self._khoa = Loi, {}, threading.Lock()

    @contextmanager
    def lan(self, ai, duong, ma, data):
        """with mot_lan.lan(...) as l: l.kq có sẵn thì trả luôn; không thì làm rồi gán l.kq = byte trả về. Khối báo lỗi hoặc không gán thì coi như chưa lưu."""
        if not ma or not re.fullmatch(r'[A-Za-z0-9]{8,40}', ma):
            yield _Luot()
            return
        k, het = (ai, duong, ma, hashlib.sha256(data or b'').digest()), time.monotonic() + CHO
        while True:
            with self._khoa:
                cu = self._ds.get(k)
                if cu is None:
                    l = self._ds[k] = _Luot()
                    self._don()
                    break
            if not cu.xong.wait(max(0, het - time.monotonic())):
                raise self.Loi('Lượt lưu trước vẫn đang chạy. Chờ ít giây rồi tải lại để xem', 409)
            if cu.kq is not None:
                yield cu
                return
        try:
            yield l
        except BaseException:
            l.kq = None
            raise
        finally:
            if l.kq is None or len(l.kq) > LON_NHAT:
                l.kq = None if l.kq is None else b'{"ok":true}'
            if l.kq is None:
                with self._khoa:
                    self._ds.pop(k, None)
            l.xong.set()

    def _don(self):
        """Bỏ lượt quá cũ, rồi tới lượt cũ nhất nếu vẫn đông. Lượt đang chạy thì giữ."""
        nay = time.monotonic()
        for k, l in list(self._ds.items()):
            if l.xong.is_set() and (nay - l.luc > GIU or len(self._ds) > TOI_DA):
                del self._ds[k]
