"""Kiểm phần chặn gửi dồn của chat: lặp nội dung, gửi đều tay kéo dài, gọi cả nhóm, ảnh nặng, ảnh bung lớn, nhiều tệp nặng cùng lúc, tạm khóa. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/chong_don_kiem.py"""
import http.client
import importlib.util
import json
import os
import secrets
import socket
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

T = '/tt/api/tc/'
_s = importlib.util.spec_from_file_location('cd', os.path.join(GOC, 'loi', 'crm', 'chong_don.py'))
C = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C)


class Loi(Exception):
    def __init__(self, cau, ma=400):
        super().__init__(cau)
        self.ma = ma


def png(r, c):
    return b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR' + struct.pack('>II', r, c) + b'\x08\x02\0\0\0' + b'\0' * 40


def jpg(r, c, dem=b''):
    return b'\xff\xd8\xff\xe0\0\x10JFIF\0' + b'\0' * 9 + b'\xff\xc0\0\x11\x08' + struct.pack('>HH', c, r) + b'\x03' + b'x' * 20 + dem


with May(8748) as m:
    kt, gio, bao = m.kt, [1000.0], []
    # ---------- Bộ đếm, đồng hồ giả ----------
    C.time = type('G', (), {'monotonic': staticmethod(lambda: gio[0])})
    x = C.ChongDon(Loi, lambda ai, loai: bao.append((ai, loai)))

    def thu(ai, moc, n=1, nd=None, loai='tin'):
        try:
            x.qua(ai, loai, moc, n, nd)
            return 200
        except Loi as e:
            return e.ma
    M = [(10, 3, 'nhanh'), (60, 5, 'phút')]
    kt('vượt mức ngắn thì chặn, người khác không bị ảnh hưởng', [thu(1, M) for _ in range(4)] == [200] * 3 + [429] and thu(2, M) == 200)
    gio[0] += 11
    kt('hết giờ ngắn gửi tiếp được, vẫn giữ mức phút', [thu(1, M) for _ in range(3)] == [200, 200, 429])
    gio[0] += 61
    kt('lượt bị chặn không tính vào mức', [thu(1, M) for _ in range(3)] == [200] * 3)
    kt('cùng một nội dung, khác hoa thường và khoảng trắng: quá 5 lần một phút thì chặn', [thu(3, [(60, 99, '')], nd=f'Mua  NGAY{" " * i}') for i in range(6)] == [200] * 5 + [429] and thu(3, [(60, 99, '')], nd='câu khác') == 200)
    kt('tính theo dung lượng', [thu(4, [(60, 100, '')], 60) for _ in range(2)] == [200, 429] and thu(4, [(60, 100, '')], 40) == 200)
    gio[0] += 700
    ra = [thu(5, [(60, 1, '')]) for _ in range(16)]
    kt('cố gửi khi đang bị chặn: tạm khóa, báo đúng một lần', ra == [200] + [429] * 15 and bao == [(5, 'tin')] and thu(5, [(60, 99, '')], loai='anh') == 429, (ra, bao))
    gio[0] += 301
    kt('hết 5 phút thì mở lại', thu(5, [(60, 1, '')]) == 200)
    gio[0] += 100_000
    thu(9, M)
    kt('bộ nhớ tự dọn', len(x._dem) <= 3 and not x._khoa_toi, len(x._dem))
    webp = b'RIFF\0\0\0\0WEBPVP8X\x0a\0\0\0\0\0\0\0' + (1999).to_bytes(3, 'little') + (999).to_bytes(3, 'little')
    kt('đọc kích thước JPG, PNG, WebP', [C.kich_thuoc(i) for i in (jpg(640, 480), png(300, 200), webp)] == [(640, 480), (300, 200), (2000, 1000)])
    kt('tệp cụt, tệp rác không làm hỏng', [C.kich_thuoc(i) for i in (b'', b'\xff\xd8\xff', b'\xff\xd8' + b'\xff' * 500, b'\xff\xd8\xff\xe0\0\0' * 9, b'\x89PNG\r\n\x1a\n', b'RIFF0000WEBP')] == [None] * 6)

    sys.path.insert(0, GOC)
    from trung_tam import chan_don
    kt('chuyển tiếp một lượt lớn nhất vẫn qua, lượt thứ hai liền sau thì chặn', [thu(20, chan_don.MUC['chuyen'], n, loai='chuyen') for n in (200, 40)] == [200, 429])

    # ---------- Trên máy chủ thật ----------
    a, b, c, chu = (m.nguoi(t) for t in ('a', 'b', 'c', 'chu'))
    P = a.post(T + 'nhom', {'ten': 'Nhóm thử', 'nguoi': [6, 7]})[1]['phong']['id']

    def gui(u, nd):
        return u.post(T + 'gui', {'p': P, 'nd': nd, 'khoa': secrets.token_hex(8)})

    def tai(u, d, dai=None):
        h = http.client.HTTPConnection('127.0.0.1', u.cong, timeout=20)
        h.request('POST', T + 'anh', d, {'Cookie': u.ck, 'X-CRM': '1'})
        r = h.getresponse()
        kq = r.status, json.loads(r.read())
        h.close()
        return kq
    ra = [gui(a, 'Cùng một câu')[0] for _ in range(6)]
    kt('lặp một câu bị chặn, câu khác vẫn gửi được', ra == [200] * 5 + [429] and gui(a, 'Câu khác')[0] == 200, ra)
    ra = [gui(b, f'<@all> lần {i}') for i in range(11)]
    kt('gọi cả nhóm quá 10 lần một giờ bị chặn', [i[0] for i in ra] == [200] * 10 + [429] and 'cả nhóm' in ra[-1][1]['loi'], ra[-1])
    kt('ảnh nhẹ nhưng bung ra quá lớn bị chặn', [tai(a, i)[0] for i in (png(30000, 30000), jpg(12001, 10), png(0, 5), jpg(9000, 9000))] == [400] * 4 and tai(a, jpg(1200, 900))[0] == 200)
    ra = [tai(c, jpg(900, 600, secrets.token_bytes(9)))[0] for _ in range(62)]
    kt('quá 60 ảnh một phút bị chặn', ra == [200] * 60 + [429] * 2, ra[-4:])
    for i in range(45):
        ra = gui(c, f'dồn {i}')
    kt('dồn mãi thì tạm khóa 5 phút, Chủ thấy trong nhật ký', ra[0] == 429 and 'tạm ngừng' in ra[1]['loi'] and 'Tạm khóa gửi 5 phút' in json.dumps(chu.get('/tt/api/nhat-ky')[1], ensure_ascii=False), ra)
    kt('người bị khóa gửi vẫn đọc được tin, người khác vẫn gửi được', c.get(T + f'tin?p={P}')[0] == 200 and gui(a, 'vẫn chạy')[0] == 200)

    # Chín tệp nặng cùng lúc của một người: tệp thứ chín phải chờ
    def mo_lon():
        s = socket.create_connection(('127.0.0.1', a.cong), timeout=10)
        s.sendall(f'POST {T}anh HTTP/1.1\r\nHost: x\r\nCookie: {a.ck}\r\nX-CRM: 1\r\nContent-Length: 900000\r\n\r\n'.encode() + b'0' * 1000)
        return s
    ds = [mo_lon() for _ in range(8)]
    time.sleep(1)
    s9 = mo_lon()
    dau = s9.recv(200)
    kt('nhiều tệp nặng cùng lúc: tệp thứ chín được báo chờ, máy chủ vẫn trả lời', b' 429 ' in dau and b.get(T + 'phong')[0] == 200, dau[:60])
    for s in (*ds, s9):
        s.close()
    time.sleep(1)
    kt('nhả chỗ khi kết nối đứt', tai(a, jpg(800, 600, b'0' * 300_000))[0] == 200)
