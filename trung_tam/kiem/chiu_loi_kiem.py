"""Máy đẩy tin và hộp thư hỏng đủ kiểu thì chấm công vẫn chạy và nhanh, bấm hai lần vẫn một dòng; thông lại thì tin lại tới.
Và câu việc chép sang Claude không mang số điện thoại, email. Chạy: python -X utf8 -B trung_tam/kiem/chiu_loi_kiem.py"""
import os
import sqlite3
import sys
import threading
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(GOC, 'loi', 'kiem')]
from day_may_kiem import GOI, MayDay, cho  # noqa: E402
from duong_hong import KIEU, DuongHong  # noqa: E402
from ns_chung import May  # noqa: E402
from ns_khong_dung_kiem import MK, THU, MayThu  # noqa: E402

CONG, NHANH = '/tt/api/ns/cong/', 3  # giây một thao tác; máy đẩy tin chờ 8 giây, hộp thư chờ 15 giây


def nghe(may, lop):
    s = may(('127.0.0.1', 0), lop)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, DuongHong(f'http://127.0.0.1:{s.server_address[1]}')


def cham_cong(m):
    import http.server
    import socketserver
    kt, chu, a = m.kt, m.nguoi('chu'), m.nguoi('a')
    (s1, day), (s2, thu) = nghe(http.server.ThreadingHTTPServer, MayDay), nghe(socketserver.ThreadingTCPServer, MayThu)

    def lenh(q, *t):
        c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
        try:
            with c:
                return c.execute(q, t).fetchall()
        finally:
            c.close()
    i_a = lenh("SELECT id FROM tai_khoan WHERE ten_dang_nhap='a'")[0][0]
    dat_may = lambda: a.post('/tt/api/tb/may', {'dau': day.goc + '/a1'})  # noqa: E731
    phong, lan = chu.post('/tt/api/tc/rieng', {'nguoi': i_a})[1]['phong']['id'], []

    def bao(gio):
        """Nhắn riêng lúc a trong ca mà không mở CRM: máy của a được báo."""
        m.gio(gio)
        lan.append(1)
        return chu.post('/tt/api/tc/gui', {'p': phong, 'nd': f'Nhắc việc {len(lan)}', 'khoa': f'chiuloi{len(lan):09d}'})[0]
    dat_may()
    r = chu.post('/tt/api/thu/luu', {'may': '127.0.0.1', 'cong': thu.cong, 'dia_chi': 'ns@vi-du.test', 'ten': 'Nhân sự', 'mk': MK, 'mat_khau': m.mk})
    kt('lúc mạng tốt: báo ra máy và hộp thư đều chạy', bao('2026-12-22T09:00:00') == 200 and cho(lambda: GOI) and r[0] == 200, (GOI, r))

    for i, (kieu, ten) in enumerate(KIEU.items()):
        ngay, cho_thu = f'2026-12-{22 + i}' if i < 4 else '2026-12-28', []
        day.dat(kieu)
        thu.dat(kieu)
        nen = threading.Thread(target=lambda ds=cho_thu: ds.append(chu.post('/tt/api/thu/thu', {})))
        bao(ngay + 'T09:05:00')
        nen.start()
        cham = kieu == 'tu_choi' or cho(lambda: day.dem and thu.dem)
        kq = []
        for gio, goi in (('09:06', lambda: a.post(CONG + 'cham', {'loai': 'vao'})), ('09:07', lambda: a.post(CONG + 'cham', {'loai': 'vao'})), ('10:00', lambda: a.get(CONG + 'thang')), ('17:31', lambda: a.post(CONG + 'cham', {'loai': 'ra'}))):
            m.gio(f'{ngay}T{gio}:00')
            luc = time.monotonic()
            ma = goi()[0]
            kq.append((ma, round(time.monotonic() - luc, 1)))
        c = m.db()
        dong = [tuple(r) for r in c.execute('SELECT loai,luc FROM cham WHERE nv_id=? AND ngay=? ORDER BY id', (m.nv['a'], ngay))]
        c.close()
        kt(f'{ten}: vào ca, xem lịch, ra ca vẫn chạy và nhanh', cham and all(ma == 200 and s < NHANH for ma, s in kq), (cham, kq))
        kt(f'{ten}: bấm hai lần vẫn một giờ vào, một giờ ra', dong == [('vao', f'{ngay}T09:06:00'), ('ra', f'{ngay}T17:31:00')], dong)
        if kieu == 'tu_choi':
            nen.join(20)  # từ chối thì trả lời ngay: chờ xong rồi mới mở mạng lại, không thì máy chậm lại gửi được thư
        day.dat('')
        thu.dat('')
        nen.join(20)
        kt(f'{ten}: hộp thư hỏng thì báo câu dễ hiểu', len(cho_thu) == 1 and cho_thu[0][0] == 400 and 'loi' in cho_thu[0][1], cho_thu)
        dat_may()
        GOI.clear()
        kt(f'{ten}: thông lại thì máy lại nhận tin', bao(ngay + 'T16:00:00') == 200 and cho(lambda: GOI), GOI)
    n = len(THU)
    kt('thông lại: thư gửi được, đúng một lá', chu.post('/tt/api/thu/thu', {})[0] == 200 and len(THU) == n + 1, len(THU) - n)
    for x in (day, thu):
        x.tat()
    for x in (s1, s2):
        x.shutdown()


if __name__ == '__main__':
    with May(8773) as m_:
        cham_cong(m_)
