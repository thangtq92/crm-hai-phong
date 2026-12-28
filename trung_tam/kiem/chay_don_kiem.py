"""Bài chạy dồn: dồn hơn một nghìn lượt mở vào khoảng nửa phút, mỗi lượt một kết nối mới, rồi đếm tệp đang mở của Trung tâm.
Lỗi 28/12 (mỗi yêu cầu để sót một kết nối dữ liệu) chỉ lộ sau bốn giờ chạy thật nên bài kiểm ngắn không thấy. Phải chạy bằng đúng bản Python của máy chủ mới lộ.
Chạy: python -X utf8 -B trung_tam/kiem/chay_don_kiem.py"""
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May, Nguoi  # noqa: E402

LUOT, LUONG, TRAN = 1200, 8, 500  # tổng số lượt, số người cùng lúc, mức cao nhất được phép (đo 28/12: mã đúng 210, mã rò 3065)
DUONG = ('/tt/api/toi', '/tt/api/ns/dem', '/tt/api/trang-toi', '/tt/api/tong-quan', '/tt/api/toan-canh', '/tt/api/van-phong', '/tt/api/suc-khoe', '/tt/api/so-loi', '/tt/api/ns/cong/nay?gon=1', '/healthz')


def dem(p):
    """Số tệp đang mở (Linux) hoặc số tay nắm (Windows, gồm cả tệp)."""
    if os.name != 'nt':
        return len(os.listdir(f'/proc/{p.pid}/fd'))
    import ctypes
    n = ctypes.c_ulong()
    ctypes.windll.kernel32.GetProcessHandleCount(ctypes.c_void_p(int(p._handle)), ctypes.byref(n))
    return n.value


with May(8733) as m:
    chu, hong, khoa = m.nguoi('chu'), [], threading.Lock()

    def don(n):
        def lam(i):
            u = Nguoi(m.cong)
            u.ck = chu.ck
            for j in range(n // LUONG):
                d = DUONG[(i + j) % len(DUONG)]
                try:
                    ma = u.get(d)[0]
                except OSError as e:
                    ma = str(e)[:60]
                if ma != 200:
                    with khoa:
                        hong.append((d, ma))
        ds = [threading.Thread(target=lam, args=(i,)) for i in range(LUONG)]
        for t in ds:
            t.start()
        for t in ds:
            t.join()
        time.sleep(1)
        return dem(m.p)

    dau = don(240)  # cho đủ các luồng nền, bộ nhớ đệm
    bd = time.time()
    sau = [don(LUOT // 3) for _ in range(3)]
    print(f'  tệp đang mở: đầu {dau}, sau mỗi {LUOT // 3} lượt {sau}; {time.time() - bd:.0f} giây, Python {sys.version.split()[0]}')
    m.kt('mọi lượt đều mở được', not hong, hong[:5])
    # Lấy mức cao nhất: mã rò lên hàng nghìn rồi tụt khi dọn rác, đo trúng lúc vừa dọn thì tưởng là tốt
    m.kt('chạy dồn xong số tệp đang mở không tăng theo số lượt', max(dau, *sau) < TRAN, (dau, sau))
