"""Đường mạng hỏng theo ý muốn: đứng giữa CRM và một máy giả, chuyển nguyên gói khi thông, còn lại thì hỏng đúng một kiểu. Chỉ nghe trên máy này.

Dùng: d = DuongHong(gia.goc); đưa d.goc cho CRM thay cho gia.goc; d.dat('treo'); d.dat('') là thông lại. Chỉ dùng thư viện chuẩn để bài kiểm của Trung tâm cũng nạp được."""
import contextlib
import select
import socket
import threading
import time
from urllib.parse import urlsplit

KIEU = {'tu_choi': 'từ chối kết nối', 'treo': 'treo không trả lời', '500': 'trả lỗi 500', 'rac': 'trả rác', 'mat_dap': 'đã nhận mà mất câu trả lời'}
_RAC = b'<html>\xff\xfe khong phai du lieu {{{'
_TRA = {'500': b'HTTP/1.1 500 Loi\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}', 'rac': b'HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: %d\r\n\r\n%s' % (len(_RAC), _RAC)}


def _dong(s):
    with contextlib.suppress(OSError):
        s.shutdown(socket.SHUT_RDWR)
    s.close()


class DuongHong:
    def __init__(self, goc):
        self.toi, self.kieu, self.dem = ('127.0.0.1', urlsplit(goc).port), '', 0  # dem: số kết nối đã chạm vào kiểu hỏng hiện tại
        self._khoa, self._dang, self._nghe, self.cong = threading.Lock(), set(), None, 0
        self._mo_cua()
        self.goc = f'http://127.0.0.1:{self.cong}'

    def _mo_cua(self):
        s = socket.socket()
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('127.0.0.1', self.cong))
        s.listen(50)
        self.cong, self._nghe = s.getsockname()[1], s
        threading.Thread(target=self._nhan, args=(s,), daemon=True).start()

    def dat(self, kieu):
        """Đổi kiểu hỏng. Kết nối đang treo của kiểu trước bị cắt ngay, như lúc mạng chập lại."""
        with self._khoa:
            self.kieu, self.dem, cu, self._dang = kieu, 0, self._dang, set()
            if kieu == 'tu_choi' and self._nghe:
                _dong(self._nghe)
                self._nghe = None
            elif kieu != 'tu_choi' and not self._nghe:
                self._mo_cua()
        for s in cu:
            _dong(s)

    def _nhan(self, nghe):
        while True:
            try:
                s = nghe.accept()[0]
            except OSError:
                return
            with self._khoa:
                kieu, self.dem = self.kieu, self.dem + 1
                self._dang.add(s)
            threading.Thread(target=self._mot, args=(s, kieu), daemon=True).start()

    def _mot(self, s, kieu):
        try:
            if kieu in _TRA:
                self._doc_goi(s)
                s.sendall(_TRA[kieu])
                _dong(s)
            elif kieu == 'treo':
                while s.recv(65536):  # đọc rồi im, tới khi bên kia bỏ hoặc dat() cắt
                    pass
            elif kieu != 'tu_choi':
                self._noi(s, im=kieu == 'mat_dap')
        except (OSError, ValueError):  # ValueError: dat() vừa đóng ổ nối trong lúc đang chờ
            pass
        finally:
            with self._khoa:
                self._dang.discard(s)
            _dong(s)

    @staticmethod
    def _doc_goi(s):
        """Đọc hết gói gửi lên rồi mới trả lời, nếu không bên gửi thấy đứt mạng chứ không thấy câu trả lời."""
        s.settimeout(5)
        d = b''
        while b'\r\n\r\n' not in d and (b := s.recv(65536)):
            d += b
        dau, _, than = d.partition(b'\r\n\r\n')
        dai = next((int(h.split(b':')[1]) for h in dau.split(b'\r\n') if h.lower().startswith(b'content-length:')), 0)
        while len(than) < dai and (b := s.recv(65536)):
            than += b

    def _noi(self, s, im):
        """Chuyển hai chiều. im: nuốt câu trả lời, bên gửi chờ mãi dù bên kia đã làm xong."""
        k = socket.create_connection(self.toi, 10)
        with self._khoa:
            self._dang.add(k)
        try:
            con = [s, k]
            while s in con:
                for a in select.select(con, [], [])[0]:
                    d = a.recv(65536)
                    if not d:
                        if a is s or not im:
                            return
                        con.remove(k)
                    elif a is s:
                        k.sendall(d)
                    elif not im:
                        s.sendall(d)
        finally:
            with self._khoa:
                self._dang.discard(k)
            _dong(k)

    def tat(self):
        self.dat('tu_choi')


def kiem(t):
    """Mỗi kiểu hỏng phải hỏng đúng kiểu đó, và thông lại được."""
    import http.client

    from .chat_gia import ChatGia
    g = ChatGia()
    d = DuongHong(g.goc)

    def goi(han=1):
        c = http.client.HTTPConnection('127.0.0.1', d.cong, timeout=han)
        try:
            c.request('POST', '/v1/messages', b'{}')
            r = c.getresponse()
            return r.status, r.read()[:6]
        except (OSError, http.client.HTTPException) as e:
            return type(e).__name__, b''
        finally:
            c.close()
    thong = lambda: goi(5)[0] == 401  # máy giả từ chối vì không có khóa: gói đã tới nơi
    ok = [thong()]
    for kieu, mong in (('tu_choi', 'ConnectionRefusedError'), ('treo', 'TimeoutError'), ('500', 500), ('rac', 200), ('mat_dap', 'TimeoutError')):
        n = len(g.goi)
        d.dat(kieu)
        r = goi()
        time.sleep(.05)
        ok.append(r[0] == mong and len(g.goi) - n == (kieu == 'mat_dap') or (kieu, r))
        d.dat('')
        ok.append(thong() or f'{kieu} không thông lại')
    d.tat()
    t.ok('đường hỏng đúng kiểu, thông lại được', all(x is True for x in ok), ok)
