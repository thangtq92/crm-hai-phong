"""Giới hạn lượt, cỡ thân và lớp vỏ ngoài cùng của cổng. Đếm trong bộ nhớ nên cổng chỉ chạy một tiến trình."""
import asyncio
import json
import logging
import threading
import time
import traceback

from .loi_api import LoiApi

THAN, HAN_DOC = 10_000, 10  # byte; giây để gửi xong thân


class Dem:
    """Số lượt trong 60 giây gần nhất theo từng khóa đếm."""
    def __init__(self, nhieu_nhat=10_000):
        self._k, self._d, self._nn = threading.Lock(), {}, nhieu_nhat

    def qua(self, ai, tran):
        """Ghi một lượt. Đủ trần thì trả số giây phải chờ, chưa thì 0."""
        nay = time.monotonic()
        with self._k:
            if len(self._d) >= self._nn and ai not in self._d:
                self._d = {k: v for k, v in self._d.items() if v[-1] > nay - 60}
                if len(self._d) >= self._nn:
                    self._d.pop(next(iter(self._d)))
            ds = [t for t in self._d.get(ai, ()) if t > nay - 60]
            if len(ds) >= tran:
                self._d[ai] = ds
                return int(ds[0] + 60 - nay) + 1
            self._d[ai] = [*ds, nay]
            return 0


def tra_loi(ma, cau, cho=0):
    dau = [(b'content-type', b'application/json; charset=utf-8')]
    if cho:
        dau.append((b'retry-after', str(cho).encode()))
    than = json.dumps({'loi': cau}, ensure_ascii=False).encode()
    return dau + [(b'content-length', str(len(than)).encode())], than


class Vo:
    """Đọc hết thân trong giới hạn rồi mới cho vào trong, gắn tiêu đề an toàn, và chặn mọi lỗi lập trình lọt ra ngoài."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        bat_dau = False

        async def gui(m):
            nonlocal bat_dau
            if m['type'] == 'http.response.start':
                bat_dau = True
                m = {**m, 'headers': [*m.get('headers', []), (b'cache-control', b'no-store'), (b'x-content-type-options', b'nosniff')]}
            await send(m)

        async def bao(e):
            dau, than = tra_loi(e.ma, e.cau, e.cho)
            await gui({'type': 'http.response.start', 'status': e.ma, 'headers': [*dau, (b'connection', b'close')]})
            await gui({'type': 'http.response.body', 'body': than})
        try:
            than = await asyncio.wait_for(self._doc(scope, receive), HAN_DOC)
        except LoiApi as e:
            return await bao(e)
        except TimeoutError:
            return await bao(LoiApi(408, 'Gửi dữ liệu quá chậm'))
        if than is None:  # người gọi đã ngắt
            return
        da_dua = False

        async def nhan():
            nonlocal da_dua
            if da_dua:
                return await receive()
            da_dua = True
            return {'type': 'http.request', 'body': than, 'more_body': False}
        try:
            await self.app(scope, nhan, gui)
        except Exception as e:
            noi = traceback.extract_tb(e.__traceback__)[-1]
            logging.error('Lỗi lập trình %s ở %s:%s', type(e).__name__, noi.filename, noi.lineno)  # không ghi câu lỗi: có thể kèm dữ liệu khách
            if not bat_dau:
                await bao(LoiApi(500, 'Cổng gặp lỗi. Chờ một phút rồi gửi lại với đúng Idempotency-Key cũ'))

    @staticmethod
    async def _doc(scope, receive):
        dai = dict(scope['headers']).get(b'content-length', b'0')
        if not dai.isdigit() or int(dai) > THAN:
            raise LoiApi(413, 'Dữ liệu gửi lên quá dài, tối đa 10 KB')
        kq = b''
        while True:
            m = await receive()
            if m['type'] == 'http.disconnect':
                return None
            kq += m.get('body', b'')
            if len(kq) > THAN:  # gửi kiểu từng khúc, không khai độ dài
                raise LoiApi(413, 'Dữ liệu gửi lên quá dài, tối đa 10 KB')
            if not m.get('more_body'):
                return kq
