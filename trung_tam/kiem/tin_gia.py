"""Máy báo giả cho bài kiểm Tin tức: trả RSS và ảnh theo tên báo ở tiêu đề Host. Mọi tin đều bịa."""
import struct
import threading
import time
import zlib
from email.utils import format_datetime
import datetime as dt
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VN = dt.timezone(dt.timedelta(hours=7))


def png(r, c, mau):
    """Ảnh PNG một màu chuyển dần, đủ để nhìn ra trên màn."""
    dong = b''.join(b'\0' + bytes(v for x in range(r) for v in (mau[0], (mau[1] + x * 90 // r) % 256, (mau[2] + y * 90 // c) % 256)) for y in range(c))
    k = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))  # noqa: E731
    return b'\x89PNG\r\n\x1a\n' + k(b'IHDR', struct.pack('>IIBBBBB', r, c, 8, 2, 0, 0, 0)) + k(b'IDAT', zlib.compress(dong)) + k(b'IEND', b'')


def gio(phut=0):
    return format_datetime(dt.datetime.now(VN) - dt.timedelta(minutes=phut))


def tin(tieu, tom='Tóm tắt ngắn của tin này.', phut=10, anh='', khac='', ma=''):
    img = f'<a href="https://ngoai.example/bai"><img src="{anh}"></a></br>' if anh else ''
    return f'<item><title>{tieu}</title><description><![CDATA[{img}{tom}]]></description><pubDate>{gio(phut)}</pubDate><link>https://ngoai.example/{ma or tieu}</link><guid>https://ngoai.example/{ma or tieu}</guid>{khac}</item>'


def rss(*ds, dau=''):
    return ('<?xml version="1.0" encoding="utf-8"?>' + dau + '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel><title>Báo giả</title><image><url>https://vtv.vn/logo.png</url></image>' + ''.join(ds) + '</channel></rss>').encode()


class Bao:
    """tra[(máy, đường dẫn)] = bytes | (mã, tiêu đề, bytes) | hàm(h). Không khai thì 404. goi: các lượt đã nhận."""
    def __init__(self):
        self.tra, self.goi = {}, []
        toi = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                toi.goi.append((self.headers['Host'], self.path))
                v = toi.tra.get((self.headers['Host'], self.path), (404, {}, b''))
                if callable(v):
                    return v(self)
                ma, td, d = v if isinstance(v, tuple) else (200, {}, v)
                try:
                    self.send_response(ma)
                    for k, w in ({'Content-Length': str(len(d))} | td).items():
                        self.send_header(k, w)
                    self.end_headers()
                    self.wfile.write(d)
                except OSError:
                    pass
        self.sv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.sv.daemon_threads = True
        self.cong = self.sv.server_address[1]
        threading.Thread(target=self.sv.serve_forever, daemon=True).start()


def nho_giot(h):
    try:
        h.send_response(200)
        h.end_headers()
        for _ in range(200):
            h.wfile.write(b' ')
            h.wfile.flush()
            time.sleep(.1)
    except OSError:
        pass
