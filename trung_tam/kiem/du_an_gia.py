"""Dự án giả để thử Trung tâm: nói đúng giao kèo (chữ ký, /noi-bo/*), không có nghiệp vụ. Người lưu ở nguoi.json cạnh CRM_DB."""
import base64
import datetime as dt
import gzip
import hashlib
import hmac
import json
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl

KHOA, MA = bytes.fromhex(os.environ['CRM_KHOA']), os.path.basename(os.environ['CRM_DU_AN'])
with open(os.path.join(os.environ['CRM_DU_AN'], 'du_an.json'), encoding='utf-8') as f:
    D = json.load(f)
TEP = os.path.join(os.path.dirname(os.environ['CRM_DB']), 'nguoi.json')
VAI = [{'id': 'quanly', 'ten': 'Quản lý', 'mo_ta': ''}, {'id': 'truong_nhom', 'ten': 'Trưởng nhóm', 'mo_ta': ''}, {'id': 'sale', 'ten': 'Sale', 'mo_ta': ''}, {'id': 'cskh', 'ten': 'CSKH', 'mo_ta': ''}]
if MA != 'cham':  # 'cham' đóng vai dự án bản cũ, chưa trả cờ
    for _v in VAI:
        _v['xem_het'] = _v['id'] in ('quanly', 'truong_nhom')
LOCK = threading.Lock()


def bam(pw):
    s = '00' * 16
    return s + '$' + hashlib.scrypt(pw.encode(), salt=bytes.fromhex(s), n=16384, r=8, p=1).hex()


if os.path.exists(TEP):
    with open(TEP, encoding='utf-8') as f:
        NGUOI = json.load(f)
else:
    NGUOI = [dict(id=1, name='Quản lý cũ', username='quanly', role='quanly', active=1, so_khach=0, pw=bam('mat-khau-cu-1')),
             dict(id=2, name='Sale cũ', username='salecu', role='sale', active=1, so_khach=7, pw=bam('mat-khau-cu-2'))]


def luu():
    with open(TEP, 'w', encoding='utf-8') as f:
        json.dump(NGUOI, f, ensure_ascii=False)


def so_ngay(tu, den):
    khoa = ['khach_moi', 'don_moi', 'doanh_so', 'don_hoan', 'lien_he'] if D.get('du_so', True) else ['khach_moi', 'lien_he']
    ngay, d = {}, dt.date.fromisoformat(max(tu, (dt.date.today() - dt.timedelta(days=120)).isoformat()))
    while d <= dt.date.fromisoformat(den):
        r = random.Random(MA + d.isoformat())
        n = r.randint(0, 14)
        ngay[d.isoformat()] = {k: {'khach_moi': r.randint(0, 30), 'don_moi': n, 'doanh_so': n * r.randint(300, 900) * 1000, 'don_hoan': r.randint(0, 2), 'lien_he': r.randint(5, 90)}[k] for k in khoa}
        d += dt.timedelta(days=1)
    return {'ngay': ngay, 'nay': {'khach_tong': 641 + len(MA) * 100, 'qua_han': 5 if D.get('du_so', True) else 0}, 'ghi_chu': {'doanh_so': 'Đơn tạo trong ngày, trừ hủy và hoàn'}, 'tu_nguon': 'thử'}


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    timeout = 30
    disable_nagle_algorithm = True
    wbufsize = 65536

    def log_message(self, *a):
        pass

    def tra(self, code, data, mime='application/json; charset=utf-8', extra=()):
        self.send_response(code)
        for k, v in [('Content-Type', mime), ('Content-Length', str(len(data))), ('Set-Cookie', 'crm=trom; Path=/'), ('X-HP-Lo', '1'), *extra]:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def json(self, o, code=200):
        d = json.dumps(o, ensure_ascii=False).encode()
        if len(d) > 2000 and 'gzip' in (self.headers.get('Accept-Encoding') or ''):
            return self.tra(code, gzip.compress(d, 1), extra=[('Content-Encoding', 'gzip')])
        self.tra(code, d)

    def ai(self):
        b, _, ky = (self.headers.get('X-HP-Danh-Tinh') or '').partition('.')
        if not hmac.compare_digest(hmac.new(KHOA, b.encode(), hashlib.sha256).hexdigest(), ky):
            return None
        o = json.loads(base64.urlsafe_b64decode(b + '=' * (-len(b) % 4)))
        return o if o['m'] == self.command and o['p'] == self.path and o['h'] > time.time() else None

    def do_GET(self):
        self.lam({})

    def do_POST(self):
        self.lam(self.rfile.read(int(self.headers.get('Content-Length') or 0)))

    def lam(self, than):
        o, (p, _, q) = self.ai(), self.path.partition('?')
        q = dict(parse_qsl(q))
        if not o:
            return self.json({'loi': 'Chữ ký sai'}, 403)
        if p.startswith('/noi-bo/'):
            if not o.get('nb'):
                return self.json({'loi': 'Không được'}, 403)
            if p == '/noi-bo/song':
                return self.json({'ma': MA, 'ten': D['ten'], 'phien_ban': 'giả'})
            if p == '/noi-bo/so-ngay':
                if (dt.date.fromisoformat(q['den']) - dt.date.fromisoformat(q['tu'])).days > 1100:
                    return self.json({'loi': 'Khoảng ngày chưa đúng'}, 400)
                time.sleep(D.get('cham', 0))
                return self.json(so_ngay(q['tu'], q['den']))
            if p == '/noi-bo/ban-do':
                return self.json({'ma': MA, 'ten': 'tên cũ trong dự án', 'tu': q['tu'], 'den': q['den'], 'cot': {'tien': [len(MA) * 1000], 'von': [500]}})
            if p == '/noi-bo/van-phong':
                return self.json({'don': [['09:00:00', 1, 700], ['08:00:00', 99, 300]], 'viec': [['10:00:00', None, 0]], 'khong_gio': [[None, 2, 50]], 'tung_nguoi': [[1, {'viec': [[2, 'goi', 3]], 'hen': ['15:00', 'goi'], 'bay': {'viec_han': 4, 'dung_hen': 2}}], [99, {'viec': [], 'hen': None, 'bay': {}}]]})
            if p == '/noi-bo/mk':
                return self.json({'pw': next(n['pw'] for n in NGUOI if n['id'] == int(q['id']))})
            if p == '/noi-bo/nguoi' and self.command == 'GET':
                return self.json({'ds': [{**{k: v for k, v in n.items() if k != 'pw'}, 'mau': 0, 'co_mk': bool(n['pw'])} for n in NGUOI], 'vai_tro': VAI})
            b = json.loads(than)
            with LOCK:
                n = next((n for n in NGUOI if n['id'] == b.get('id')), None)
                if not n:
                    n = dict(id=len(NGUOI) + 1, username='', so_khach=0, pw='')
                    NGUOI.append(n)
                if b.get('giao_cho'):
                    next(k for k in NGUOI if k['id'] == b['giao_cho'])['so_khach'] += n['so_khach']
                    n['so_khach'] = 0
                n.update(name=b['name'], role=b['role'], active=int(b['active']), **{k: b[k] for k in ('anh', 'gioi') if k in b})
                luu()
            return self.json({'id': n['id']})
        n = next((n for n in NGUOI if n['id'] == o['n'] and n['active']), None)
        if not n:
            return self.json({'loi': 'Tài khoản không có trong dự án'}, 403)
        if p == '/':
            return self.tra(200, f"<!doctype html><meta charset=utf-8><title>{D['ten']}</title><h1>{D['ten']}</h1>".encode(), 'text/html; charset=utf-8')
        if p == '/api/soi':
            return self.json({'toi': n['name'], 'danh_tinh': o, 'tieu_de': {k.lower(): v for k, v in self.headers.items() if k.lower() != 'x-hp-danh-tinh'}, 'duong': self.path})
        if p == '/api/tep':
            return self.json({'dai': len(than), 'bam': hashlib.sha256(than).hexdigest()})
        if p == '/api/tai':
            return self.tra(200, b'\x07' * int(q['n']), 'application/octet-stream')
        if p == '/api/to':
            return self.json({'ds': ['chữ có dấu'] * 1000})
        if p == '/api/cham':
            time.sleep(float(q['s']))
            return self.json({})
        if p == '/api/hong':
            return self.json({'loi': 'hỏng thật'}, 500)
        if p == '/api/dut':  # hứa 100 byte, gửi 5 byte rồi đóng
            self.send_response(200)
            self.send_header('Content-Length', '100')
            self.end_headers()
            self.wfile.write(b'12345')
            self.wfile.flush()
            self.close_connection = True
            return None
        if p == '/api/chet':
            os._exit(1)
        self.json({'loi': 'Không có'}, 404)


if __name__ == '__main__':
    s = ThreadingHTTPServer(('127.0.0.1', int(os.environ['CRM_PORT'])), H)
    s.daemon_threads = True
    s.serve_forever()
