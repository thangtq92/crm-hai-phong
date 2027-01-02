"""Khung chung của các bài kiểm nhân sự AI trò chuyện (nv_ai_noi*_kiem.py): Trung tâm tạm, máy AI giả trên máy này, không gọi thật. Nạp trước khi mở May, vì máy chủ thử đọc địa chỉ máy giả từ biến môi trường. Không phải bài kiểm, không chạy riêng."""
import json
import os
import secrets
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if os.name != 'nt':
    os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
    time.tzset()
GOI, KIEU = [], {'k': 'tot', 'cho': 0}


class Gia(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        GOI.append({'duong': self.path, 'khoa': self.headers.get('x-api-key'), 'than': b})
        k = KIEU['k']
        time.sleep(KIEU['cho'])
        if k == 'dut':
            self.close_connection = True
            return
        ma, than = (200, {'content': [{'type': 'thinking', 'thinking': ''}, {'type': 'text', 'text': KIEU.get('chu', 'Nên viết về kho trước <@all>.')}], 'stop_reason': 'end_turn', 'usage': {'input_tokens': 1000, 'output_tokens': 100}}) if k == 'tot' else (k, {'error': {'message': 'KHOABIMAT'}})
        than = json.dumps(than).encode()
        self.send_response(ma)
        if ma == 302:
            self.send_header('Location', '/khac')
        self.send_header('Content-Length', str(len(than)))
        self.end_headers()
        self.wfile.write(than)


gia = ThreadingHTTPServer(('127.0.0.1', 0), Gia)
gia.daemon_threads = True
threading.Thread(target=gia.serve_forever, daemon=True).start()
os.environ.update(HP_AI_NOI_GOC=f'http://127.0.0.1:{gia.server_port}', HP_NS_KIEM='1')
from ns_chung import GOC  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import nen, nv_ai_phong as PH  # noqa: E402

A, T, KHOA = '/tt/api/doi-ai/noi', '/tt/api/tc/', 'sk-ant-api03-' + secrets.token_hex(20)


def dung(m):
    """m: May đang chạy. -> dict các tên bài kiểm dùng. Chưa có khóa, chưa bật: gọi bat_san() nếu bài cần bật ngay."""
    kt = m.kt
    nen.DB_PATH = p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    c.execute("UPDATE tai_khoan SET ten='Vũ Minh Khôi' WHERE ten_dang_nhap='a'")
    q, a = m.nguoi('quyetthang'), m.nguoi('a')
    PH.lap('mkt')
    MK = int(c.execute("SELECT gia_tri FROM rieng WHERE khoa='ai_nhom_mkt'").fetchone()[0])
    AI = {r['ai']: r['id'] for r in c.execute("SELECT id,ai FROM tai_khoan WHERE ai<>''")}
    ia = a.get('/tt/api/toi')[1]['user']['id']
    q.post(T + 'nhom/them', {'id': MK, 'nguoi': [ia]})
    ai = f"<@{AI['mkt-bien-tap']}> "
    so = lambda s, *t: c.execute(s, t).fetchone()[0]  # noqa: E731
    tl = lambda i: [dict(r) for r in c.execute("SELECT id,tk_id,nd,goc_id FROM tc_tin WHERE khoa IN(?,?)", (f'nghe:{i}', f'ghi:{i}'))]  # noqa: E731

    def dang(u, nd, **k):
        b = {'p': MK, 'nd': nd, 'khoa': secrets.token_hex(12), **k}
        for _ in range(30):  # bài này gửi nhanh hơn người thật: chạm mức gửi nhanh thì chờ rồi gửi lại đúng tin đó
            r = u.post(T + 'gui', b)
            if r[0] != 429:
                break
            time.sleep(1)
        return r

    def noi(u, nd, doi=6.0, **k):
        r = dang(u, nd, **k)
        if r[0] != 200:
            return kt('gửi tin được', False, r)
        i, het = r[1]['tin']['id'], time.monotonic() + doi
        while time.monotonic() < het and not tl(i):
            time.sleep(.05)
        return i, tl(i)

    def dat(**k):
        return q.post(A, {'viec': 'dat', 'bat': True, 'tran': 10, 'model': 'claude-sonnet-5-6', 'mat_khau': m.mk} | k)

    def sach():
        c.execute('DELETE FROM ai_noi_so')
        GOI.clear()
        KIEU.update(k='tot', cho=0, chu='Nên viết về kho trước <@all>.')
    HOI = 'Theo bạn nên viết bài về kho hay về sản xuất trước?'
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:moc','tay','mốc','xoa','2026-01-01T08:00:00')")

    def bat_san():
        assert q.post(A, {'viec': 'luu', 'khoa': KHOA, 'mat_khau': m.mk})[0] == 200 and dat()[0] == 200
    return locals()
