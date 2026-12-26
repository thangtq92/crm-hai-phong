"""Kiểm gui-drive-crm với máy chủ Drive giả và dữ liệu bịa. Chạy trên Linux có openssl:
python3 kiem.py <thư mục tạm chứa gui-drive-crm và khoa-cong-khai.pem>"""
import datetime as dt
import hashlib
import http.server
import importlib.machinery
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import threading
import urllib.parse

T = os.path.abspath(sys.argv[1])
kho, loi, dem = {}, {'md5': 0, '500': 0, 'token': 0}, [0]


class Gia(http.server.BaseHTTPRequestHandler):
    def tra(self, d, ma=200, **h):
        b = json.dumps(d).encode()
        self.send_response(ma)
        for k, v in h.items():
            self.send_header(k, v)
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def xu_ly(self):
        nd = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        u = urllib.parse.urlparse(self.path)
        if u.path == '/token':
            return self.tra({'error': 'invalid_grant'}, 400) if loi['token'] else self.tra({'access_token': 'x'})
        assert self.headers['Authorization'] == 'Bearer x' or u.path.startswith('/len/')
        if loi['500']:
            loi['500'] -= 1
            return self.tra({}, 503)
        if u.path == '/upload/drive/v3/files':
            dem[0] += 1
            i = f'f{dem[0]}'
            kho[i] = dict(json.loads(nd), id=i, trashed=False, nd=None)
            return self.tra({}, Location=f'http://127.0.0.1:{CONG}/len/{i}')
        if u.path.startswith('/len/'):
            i = u.path[5:]
            kho[i]['nd'] = nd
            return self.tra({'id': i, 'size': str(len(nd)),
                             'md5Checksum': 'sai' if loi['md5'] else hashlib.md5(nd).hexdigest()})
        i = u.path.rsplit('/', 1)[1]
        if self.command == 'POST':
            kho['thumuc'] = dict(json.loads(nd), id='thumuc', trashed=False)
            return self.tra({'id': 'thumuc'})
        if self.command == 'PATCH':
            kho[i].update(json.loads(nd))
            return self.tra({})
        if i == 'files':
            return self.tra({'files': [{'id': k, 'name': v['name']} for k, v in kho.items()
                                       if k != 'thumuc' and not v['trashed']]})
        self.tra({'id': i, 'trashed': kho[i]['trashed']})

    do_GET = do_POST = do_PUT = do_PATCH = xu_ly

    def log_message(self, *a):
        pass


m = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Gia)
CONG = m.server_port
threading.Thread(target=m.serve_forever, daemon=True).start()
CH, BAN = T + '/ch', T + '/ban'
os.makedirs(CH)
os.makedirs(BAN)
MT = dict(os.environ, SL_CAU_HINH=CH, SL_BAN=BAN, SL_API=f'http://127.0.0.1:{CONG}', SL_TOKEN=f'http://127.0.0.1:{CONG}/token')
hong = 0


def chay():
    r = subprocess.run(['python3', '-I', T + '/gui-drive-crm'], env=MT, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def dat(ten, dk, them=''):
    global hong
    hong += not dk
    print('dat ' if dk else 'HONG', ten, '' if dk else them)


def con():
    return sorted(v['name'] for k, v in kho.items() if k != 'thumuc' and not v['trashed'])


r = chay()
dat('chua cap quyen thi bo qua', r[0] == 0 and not kho, r)
shutil.copy(T + '/khoa-cong-khai.pem', CH)
json.dump({'client_id': 'a', 'client_secret': 'b', 'refresh_token': 'c'}, open(CH + '/drive.json', 'w'))
r = chay()
dat('chua co ban hom nay thi bao loi', r[0] != 0 and not kho, r)

b = sqlite3.connect(T + '/thu.db')
b.execute('create table k(ten)')
b.executemany('insert into k values(?)', [(f'Khach bia {i}',) for i in range(20000)])
b.commit()
b.close()
goc = f'{BAN}/crm-{dt.date.today()}.tgz'
with tarfile.open(goc, 'w:gz') as g:
    g.add(T + '/thu.db', 'thu.db')
os.makedirs(BAN + '/anh/an-cung/ab')
open(BAN + '/anh/an-cung/ab/1.jpg', 'wb').write(os.urandom(5000))
loi['500'] = 1
r = chay()
dat('gui duoc, tu thu lai khi 503', r[0] == 0 and len(con()) == 2, r)
dat('ten thu muc', 'thumuc' in kho)
ma = next(v['nd'] for v in kho.values() if v['name'].startswith('crm-') and v.get('nd'))
dat('noi dung da ma hoa', b'Khach bia' not in ma and ma[:2] != b'\x1f\x8b')
open(T + '/ra.tgz.cms', 'wb').write(ma)
open(BAN + '/anh/an-cung/ab/2.jpg', 'wb').write(os.urandom(3000))
r = chay()
anh = [v for v in kho.values() if v['name'].startswith('anh-')]
dat('lan hai chi gui anh moi', r[0] == 0 and len(anh) == 2 and len(anh[1]['nd']) < len(anh[0]['nd']) + 9000
    and len(json.load(open(CH + '/da-gui.json'))['anh']) == 2, r)
dat('hai lan mot ngay chi giu ban moi', sum(n.startswith('crm-') for n in con()) == 1, con())
truoc = con()
for ten in ('md5', 'token'):
    loi[ten] = 1
    r = chay()
    dat('bao loi khi ' + ten, r[0] != 0 and 'LOI' in r[1], r)
    loi[ten] = 0
dat('gui hong thi khong don ban cu', set(truoc) <= set(con()), con())
kho['thumuc']['trashed'] = True
dat('thu muc trong thung rac thi bao loi', chay()[0] != 0)
dat('tep cau hinh 600', os.stat(CH + '/da-gui.json').st_mode & 0o77 == 0)

n = importlib.machinery.SourceFileLoader('g', T + '/gui-drive-crm')
g = importlib.util.module_from_spec(importlib.util.spec_from_loader('g', n))
n.exec_module(g)
d0 = dt.date(2027, 1, 1)
tep = [{'name': f'crm-{d0 + dt.timedelta(i)}_014500.tgz.cms', 'id': str(i)} for i in range(500)]
tep += [{'name': 'anh-2027-01-01_014500.tar.cms', 'id': 'anh'}, {'name': 'viec-khac.txt', 'id': 'la'}]
bo = set(g.can_bo(tep))
giu = [t['name'] for t in tep if t['id'] not in bo]
dat('giu 30 ngay + 12 thang, khong dung anh va tep la',
    len(giu) == 30 + 12 - 1 + 2 and tep[499]['name'] in giu and 'viec-khac.txt' in giu, (len(giu), giu))
print('tong:', 'DAT HET' if not hong else f'{hong} HONG')
print(hashlib.sha256(open(goc, 'rb').read()).hexdigest())
sys.exit(bool(hong))
