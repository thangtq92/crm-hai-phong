"""Bài kiểm chịu dồn: nhiều nơi cùng đăng nhập sai, gửi dữ liệu nhỏ giọt, gói hỏng. Chỉ chạy trên máy này, khoảng 25 giây.
Chạy: python -X utf8 -B trung_tam/kiem/qua_tai_kiem.py"""
import json
import os
import socket
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['HP_PROXY'] = '1'  # như máy chủ thật: địa chỉ người dùng lấy từ X-Forwarded-For
from ns_chung import May, Nguoi

with May(8728) as m:
    if os.name == 'nt':  # máy chủ thật có 2 nhân: ghim cho giống, máy nhiều nhân không lộ chỗ nghẽn
        import ctypes
        ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(int(m.p._handle)), ctypes.c_size_t(3))
    else:
        os.sched_setaffinity(m.p.pid, set(sorted(os.sched_getaffinity(0))[:2]))
    TRINH_DUYET = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0'}
    NHA = {'X-Forwarded-For': '198.51.100.7'}
    vao = lambda ten, mk, ip: Nguoi(m.cong).goi('POST', '/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk}, {'X-Forwarded-For': ip, **TRINH_DUYET})
    m.kt('nơi mới vào được lúc bình thường', vao('a', m.mk, NHA['X-Forwarded-For'])[0] == 200)
    a = m.nguoi('a')

    def do(giay, them=None):
        """Người đang làm việc bấm đều, trả thời gian chờ (ms) đã xếp."""
        het, kq = time.time() + giay, []
        while time.time() < het:
            bd = time.perf_counter()
            ma = a.get('/tt/api/ns/cong/nay?gon=1')[0]
            kq.append((time.perf_counter() - bd) * 1000)
            m.kt('người đang làm không bị từ chối', ma == 200, ma)
            time.sleep(.03)
        kq.sort()
        return kq[len(kq) // 2], kq[int(len(kq) * .95)]

    nen = do(2)

    # ---------- 40 kết nối đăng nhập sai, mỗi lần một địa chỉ, một tên ----------
    dung, so, khoa = threading.Event(), [0], threading.Lock()

    def pha():
        while not dung.is_set():
            with khoa:
                so[0] += 1
                i = so[0]
            try:
                vao(f'la{i}', 'sai-mat-khau', f'203.{i >> 16 & 255}.{i >> 8 & 255}.{i & 255}')
            except OSError:
                pass
    ds = [threading.Thread(target=pha, daemon=True) for _ in range(40)]
    for t in ds:
        t.start()
    time.sleep(1)
    luc = do(6)
    bd = time.perf_counter()
    quen = vao('a', m.mk, NHA['X-Forwarded-For'])[0], time.perf_counter() - bd
    dung.set()
    for t in ds:
        t.join(20)
    sau = do(2)
    print(f'  ms giữa/chậm nhất 5%: thường {nen[0]:.0f}/{nen[1]:.0f}, đang bị dồn {luc[0]:.0f}/{luc[1]:.0f}, sau đó {sau[0]:.0f}/{sau[1]:.0f}; nơi quen đăng nhập {quen[1] * 1000:.0f}; {so[0]} lượt sai')
    m.kt('đang bị dồn, người đang làm vẫn dùng được', luc[1] < 1000, luc)
    m.kt('đang bị dồn, nơi quen vẫn đăng nhập được', quen[0] == 200 and quen[1] < 2, quen)
    m.kt('hết dồn thì nhanh lại', sau[1] < max(200, nen[1] * 4), (nen, sau))
    m.kt('hết dồn thì nơi mới lại vào được', vao('b', m.mk, '192.0.2.99')[0] == 200)

    # ---------- Gửi thân nhỏ giọt khi chưa đăng nhập ----------
    noi = []
    for _ in range(30):
        s = socket.create_connection(('127.0.0.1', m.cong), 5)
        s.sendall(b'POST /tt/api/vao HTTP/1.1\r\nHost: x\r\nX-CRM: 1\r\nContent-Type: application/json\r\nContent-Length: 9000\r\n\r\n')
        noi.append(s)
    bd, con = time.time(), 30
    while con and time.time() - bd < 20:
        con = 0
        for s in noi:
            try:
                s.sendall(b' ')
                s.setblocking(False)
                try:
                    if s.recv(1) == b'':
                        raise ConnectionError
                except BlockingIOError:
                    pass
                s.setblocking(True)
                con += 1
            except OSError:
                pass
        time.sleep(.5)
    m.kt('kết nối nhỏ giọt bị đóng trong 20 giây', not con, con)
    for s in noi:
        s.close()

    # ---------- Gói hỏng: từ chối gọn, không ghi vết lỗi (khung kiểm báo sai nếu nhật ký có Traceback) ----------
    import http.client
    for than in (b'{hong', b'\xff\xfe', b'[' * 5000, b'[]'):
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=10)
        c.request('POST', '/tt/api/vao', than, {'X-CRM': '1'})
        r = c.getresponse()
        m.kt('gói hỏng bị từ chối', r.status == 400 and 'loi' in json.loads(r.read()), than[:10])
        c.close()
    c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
    c.request('POST', '/tt/api/so-loi/danh-dau', b' ' * 900_000 + b'{}', {'X-CRM': '1', 'Cookie': a.ck})
    m.kt('gói lớn vẫn đọc đủ, quyền vẫn kiểm', c.getresponse().status == 403)
    # Từ chối lúc gói lớn còn đang tới: câu trả lời vẫn phải tới nơi, người gửi không bị cắt nối (gọi thẳng, không gọi lại)
    toi = []
    def mot_goi(_):
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
        try:
            c.request('POST', '/tt/api/so-loi/danh-dau', b' ' * 3_000_000, {'X-CRM': '1', 'Cookie': a.ck})
            r = c.getresponse()
            toi.append(r.status == 403 and 'loi' in json.loads(r.read()))
        except OSError as e:
            toi.append(repr(e))
        c.close()
    for _ in range(5):
        ls = [threading.Thread(target=mot_goi, args=(0,)) for _ in range(6)]
        [x.start() for x in ls]
        [x.join() for x in ls]
    m.kt('30 gói lớn bị từ chối đều nhận đủ câu trả lời', toi == [True] * 30, [x for x in toi if x is not True][:3])
    s = socket.create_connection(('127.0.0.1', m.cong), timeout=20)
    s.sendall(f'POST /tt/api/so-loi/danh-dau HTTP/1.1\r\nHost: x\r\nX-CRM: 1\r\nCookie: {a.ck}\r\nContent-Length: 900000\r\n\r\n'.encode())
    luc = time.monotonic()
    while s.recv(65536):
        pass
    try:  # bị từ chối mà cứ nhỏ giọt thì không giữ chỗ được
        while time.monotonic() - luc < 12:
            s.sendall(b' ')
            time.sleep(.2)
    except OSError:
        pass
    m.kt('bị từ chối rồi nhỏ giọt tiếp thì bị đóng sau khoảng 2 giây', time.monotonic() - luc < 6, time.monotonic() - luc)
    s.close()
