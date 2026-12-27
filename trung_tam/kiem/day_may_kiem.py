"""Kiểm báo ra màn hình khi đã đóng CRM: địa chỉ đẩy lạ bị chặn, gói không mang nội dung, chữ ký đúng, đúng người, đăng xuất thì thôi nhận.
Chạy: python -X utf8 -B trung_tam/kiem/day_may_kiem.py"""
import base64
import http.server
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))]
from ns_chung import GOC, May  # noqa: E402

GOI, TRA = [], {}


class MayDay(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        GOI.append((self.path, dict(self.headers), self.rfile.read(int(self.headers.get('Content-Length') or 0))))
        self.send_response(TRA.get(self.path, 201))
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *a):
        pass


def cho(f, giay=6):
    het = time.time() + giay
    while time.time() < het:
        if f():
            return True
        time.sleep(.05)
    return False


def ky_dung(jwt, k, tam):
    """Dùng openssl kiểm lại chữ ký bằng khóa công khai."""
    from trung_tam import kho_sao
    b = lambda s: base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))  # noqa: E731
    dau, than, ky = jwt.split('.')
    kc, ky = b(k), b(ky)
    so = lambda v: b'\x02' + bytes([len(v)]) + v  # noqa: E731
    r, s = ((lambda v: b'\0' + v if v[0] & 128 else v)(ky[i:i + 32].lstrip(b'\0')) for i in (0, 32))
    der = so(r) + so(s)
    for ten, nd in (('k.der', bytes.fromhex('3059301306072a8648ce3d020106082a8648ce3d030107034200') + kc), ('ky', b'\x30' + bytes([len(der)]) + der)):
        with open(os.path.join(tam, ten), 'wb') as f:
            f.write(nd)
    kho_sao.openssl('pkey', '-pubin', '-inform', 'DER', '-in', os.path.join(tam, 'k.der'), '-out', os.path.join(tam, 'k.pem'))
    kho_sao.openssl('dgst', '-sha256', '-verify', os.path.join(tam, 'k.pem'), '-signature', os.path.join(tam, 'ky'), vao=f'{dau}.{than}'.encode())
    return json.loads(b(dau)), json.loads(b(than)), len(kc), len(ky)


def main():
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), MayDay)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    goc = f'http://127.0.0.1:{s.server_address[1]}'
    MAY = '/tt/api/tb/may'
    with May(8762) as m:
        kt = m.kt
        chu, a, b, la = m.nguoi('chu'), m.nguoi('a'), m.nguoi('b'), None
        from ns_chung import Nguoi
        la = Nguoi(m.cong)
        kt('người lạ không lấy được gì', [la.get(MAY)[0], la.post(MAY, {'dau': goc + '/x'})[0], la.get('/tt/api/tb/day')[0]] == [401] * 3)
        k = a.get(MAY)[1]['khoa']
        kt('khóa công khai đủ 65 byte, mọi người chung một khóa', len(base64.urlsafe_b64decode(k + '=' * (-len(k) % 4))) == 65 and b.get(MAY)[1]['khoa'] == k)
        xau = ['http://fcm.googleapis.com/x', 'https://evil.vn/x', 'https://fcm.googleapis.com.evil.vn/x', 'https://a@fcm.googleapis.com/x', 'https://fcm.googleapis.com:8443/x', 'https://evilfcm.googleapis.com/x', 'https://notify.windows.com/x', 'https://169.254.169.254/x',
               'https://fcm.googleapis.com/x\r\nA: b', 'https://fcm.googleapis.com/' + 'x' * 1000, '', None, 5, ['a'], 'https://[::1]/x', 'https://[x']
        kt('địa chỉ đẩy lạ bị từ chối', [a.post(MAY, {'dau': d})[0] for d in xau] == [400] * len(xau), [a.post(MAY, {'dau': d})[0] for d in xau])
        kt('nhận địa chỉ của Chrome, Firefox, Safari, Edge', [a.post(MAY, {'dau': d})[0] for d in ('https://fcm.googleapis.com/fcm/send/a', 'https://updates.push.services.mozilla.com/wpush/v2/a', 'https://web.push.apple.com/a', 'https://sg2p.notify.windows.com/w/?token=a')] == [200] * 4)

        def lenh(q, *t):
            c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
            with c:
                kq = c.execute(q, t).fetchall()
            c.close()
            return kq
        lenh('DELETE FROM tb_may')
        a.post(MAY, {'dau': goc + '/a1'})
        b.post(MAY, {'dau': goc + '/b1'})
        i_a, i_b = (lenh('SELECT id FROM tai_khoan WHERE ten_dang_nhap=?', t)[0][0] for t in ('a', 'b'))
        gui = lambda ai, **o: chu.post('/tt/api/tb/gui', {'tieu': 'Bí mật lương thưởng', 'nd': 'Nội dung kín', 'ai': ai, **o})  # noqa: E731
        kt('gửi thử', a.post(MAY + '/thu', {})[0] == 200 and a.post(MAY + '/thu', {})[0] == 429)
        kt('đánh thức đúng máy của người nhận', cho(lambda: GOI) and [g[0] for g in GOI] == ['/a1'], GOI)
        p, h, than = GOI[0]
        kt('gói đẩy không mang nội dung', than == b'' and 'Chuông' not in str(h), (h, than))
        m_ = re.fullmatch(r'vapid t=([\w.-]+), k=([\w-]+)', h['Authorization'])
        with tempfile.TemporaryDirectory() as tam:
            dau, nd, dai_k, dai_s = ky_dung(m_[1], m_[2], tam)
        kt('chữ ký đúng chuẩn', dau == {'typ': 'JWT', 'alg': 'ES256'} and nd['aud'] == goc and 0 < nd['exp'] - time.time() <= 86400 and nd['sub'].startswith('https://') and (dai_k, dai_s) == (65, 64), nd)
        r = a.get('/tt/api/tb/day')[1]
        kt('máy tự hỏi thì thấy tin của mình, có đường mở', r['ds'][0]['tieu'] == 'Chuông thử' and r['ds'][0]['mo'].startswith('/?o=1&tb=') and '#thong-bao' in r['ds'][0]['mo'], r)
        kt('người khác không thấy', b.get('/tt/api/tb/day')[1]['ds'] == [])
        lenh("UPDATE tb_tin SET muc='biet'")
        kt('tin để biết không hiện ra màn hình', a.get('/tt/api/tb/day')[1]['ds'] == [])

        # ----- Đổi người trên cùng máy, đăng xuất, máy bỏ -----
        b.post(MAY, {'dau': goc + '/a1'})
        kt('máy đổi người dùng thì theo người mới', lenh('SELECT tai_khoan_id FROM tb_may WHERE dau=?', goc + '/a1')[0][0] == i_b)
        a.post(MAY + '/bo', {'dau': goc + '/b1'})
        kt('không gỡ được máy của người khác', len(lenh('SELECT 1 FROM tb_may WHERE dau=?', goc + '/b1')) == 1)
        b.post('/tt/api/ra')
        kt('đăng xuất thì máy thôi nhận', not lenh('SELECT 1 FROM tb_may WHERE tai_khoan_id=?', i_b))
        a.post(MAY, {'dau': goc + '/a2'})
        for i in range(10):
            a.post(MAY, {'dau': f'{goc}/n{i}'})
        kt('mỗi người tối đa 8 máy', len(lenh('SELECT 1 FROM tb_may WHERE tai_khoan_id=?', i_a)) == 8)
        lenh('DELETE FROM tb_may')
        for t in ('con', 'mat'):
            a.post(MAY, {'dau': f'{goc}/{t}'})
        TRA['/mat'] = 410
        GOI.clear()
        ma, r = chu.post('/tt/api/tc/rieng', {'nguoi': i_a})
        chu.post('/tt/api/tc/gui', {'p': r['phong']['id'], 'nd': 'Nội dung kín', 'khoa': 'k' * 12})
        kt('nhắn riêng lúc người kia không mở CRM thì báo ra máy', cho(lambda: len(GOI) == 2), GOI)
        kt('máy đã gỡ trình duyệt thì tự quên', cho(lambda: [r[0] for r in lenh('SELECT dau FROM tb_may')] == [goc + '/con']), lenh('SELECT dau FROM tb_may'))
        r = a.get('/tt/api/tb/day')[1]['ds']
        kt('tin nhắn riêng: chỉ báo tên người gửi, không lộ lời nhắn', 'nhắn tin cho bạn' in r[0]['tieu'] and 'kín' not in str(r), r)
        lenh('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', i_a)
        GOI.clear()
        lenh('UPDATE tai_khoan SET hoat_dong=1 WHERE id=?', i_a)

        # ----- Phiên, tệp chạy ngầm -----
        t0 = lenh('SELECT het_han FROM phien WHERE tai_khoan_id=?', i_a)[0][0]
        lenh("UPDATE phien SET het_han=strftime('%Y-%m-%dT%H:%M:%S','now','localtime','+2 hours') WHERE tai_khoan_id=?", i_a)
        t1 = lenh('SELECT het_han FROM phien WHERE tai_khoan_id=?', i_a)[0][0]
        a.get('/tt/api/tb/day')
        kt('máy tự hỏi không làm phiên sống mãi', t0 and lenh('SELECT het_han FROM phien WHERE tai_khoan_id=?', i_a)[0][0] == t1)
        lenh("UPDATE phien SET het_han='2020-01-01T00:00:00' WHERE tai_khoan_id=?", i_a)
        kt('phiên hết hạn thì chỉ hiện câu chung', a.get('/tt/api/tb/day')[0] == 401)
        ma, sw = la.get('/sw.js')
        kt('tệp chạy ngầm mở được ở gốc, không chặn tải trang', ma == 200 and 'addEventListener' in str(sw) and "'fetch'" not in str(sw))
        kt('có thẻ cài CRM vào điện thoại', la.get('/tt/app.webmanifest')[1].get('scope') == '/')
        kt('khóa ký không lọt ra ngoài, tệp nằm trong danh sách chặn đẩy lên GitHub', subprocess.run(['git', 'check-ignore', '-q', 'du-lieu/trung-tam/bi-mat-day.pem'], cwd=GOC, capture_output=True).returncode in (0, 127) and 'PRIVATE' not in str(sw))
    s.shutdown()


if __name__ == '__main__':
    main()
