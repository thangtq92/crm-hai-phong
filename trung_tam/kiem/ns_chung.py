"""Khung cho các bài kiểm Nhân sự (ns_<mảng>_kiem.py): mở Trung tâm thật trong thư mục tạm, KHÔNG có dự án, giờ giả đổi được.
    from ns_chung import May
    with May(8721) as m:            # mỗi bài một cổng riêng
        chu = m.nguoi('chu')        # đã đăng nhập; các vai có sẵn: chu, hr (nhan_su), gd (lanh_dao), tn (trưởng phòng Sale), a, b (Sale, dưới tn), c (Marketing), la (không có hồ sơ)
        m.gio('2026-12-22T08:30:00')
        ma, kq = chu.get('/tt/api/ns/dem'); m.kt('đếm được', ma == 200, kq)
        m.nv['a']                   # id nhân viên của a; m.db() là kết nối nhan-su.db để xem
    # thoát khối with: in kết quả, thoát mã 1 nếu có phép sai hoặc máy chủ có Traceback"""
import gzip
import http.client
import json
import os
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Nguoi:
    def __init__(self, cong):
        self.cong, self.ck, self.td = cong, '', {}

    def goi(self, method, d, body=None, dau=None):
        c = http.client.HTTPConnection('127.0.0.1', self.cong, timeout=30)
        h = {'Cookie': self.ck, 'Accept-Encoding': 'gzip', **(dau or {})}
        if method == 'POST':
            h['X-CRM'] = '1'
            body = json.dumps(body or {}).encode()
        c.request(method, d, body, h)
        r = c.getresponse()
        data = r.read()
        self.td = {k.lower(): v for k, v in r.getheaders()}
        moi = [v.split(';')[0] for k, v in r.getheaders() if k.lower() == 'set-cookie']
        if moi:  # giữ đủ mọi cookie như trình duyệt
            self.ck = '; '.join(f'{k}={v}' for k, v in {**dict(i.split('=', 1) for i in self.ck.split('; ') if i), **dict(i.split('=', 1) for i in moi)}.items())
        c.close()
        if self.td.get('content-encoding') == 'gzip':
            data = gzip.decompress(data)
        try:
            return r.status, json.loads(data)
        except ValueError:
            return r.status, data

    def get(self, d):
        return self.goi('GET', d)

    def post(self, d, b=None):
        return self.goi('POST', d, b)


class May:
    def __init__(self, cong):
        with socket.socket() as s:  # luôn lấy cổng trống: phiên khác chạy cùng bài kiểm cùng lúc thì không đăng nhập nhầm vào máy chủ của nhau
            s.bind(('127.0.0.1', 0))
            self.cong = s.getsockname()[1]
        self.sai, self.so = [], 0

    def kt(self, ten, dung, them=''):
        self.so += 1
        if not dung:
            self.sai.append(ten)
            print('  SAI  ', ten, str(them)[:400])

    def gio(self, s):
        t = os.path.join(self.tam, 'trung-tam', 'gio-gia.txt')
        with open(t + '.moi', 'w', encoding='ascii') as f:
            f.write(s)
        for lan in range(20):  # máy chủ đang đọc đúng lúc đó thì Windows không cho thay tệp
            try:
                return os.replace(t + '.moi', t)
            except PermissionError:
                if lan == 19:
                    raise
                time.sleep(.05)

    def db(self):
        c = sqlite3.connect(os.path.join(self.tam, 'trung-tam', 'nhan-su.db'), timeout=10)
        c.row_factory = sqlite3.Row
        return c

    def nguoi(self, ten):
        n = Nguoi(self.cong)
        ma, kq = n.post('/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': self.mk})
        assert ma == 200, kq
        return n

    def __enter__(self):
        self.tam, self.mk = tempfile.mkdtemp(prefix='ns-kiem-'), secrets.token_hex(8)
        os.makedirs(os.path.join(self.tam, 'du_an'))
        os.makedirs(os.path.join(self.tam, 'trung-tam'))
        self.gio('2026-12-22T08:30:00')
        mt = {**os.environ, 'HP_PORT': str(self.cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': self.tam, 'HP_DU_AN': os.path.join(self.tam, 'du_an'), 'HP_NS_KIEM': '1', 'NS_MK': self.mk}
        subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"""
import os,sys; sys.path.insert(0,{GOC!r})
from trung_tam import nen, ns_nen as N
nen.khoi_tao(); N.khoi_tao(); mk=nen.bam_mk(os.environ['NS_MK']); ph={{r['ten']:r['id'] for r in N.db().execute('SELECT id,ten FROM phong')}}; nv={{}}
for i,(t,v,p,ql) in enumerate([('chu','chu','Vận hành',None),('hr','nhan_su','Vận hành','chu'),('gd','lanh_dao','Vận hành','chu'),('tn','thanh_vien','Sale','gd'),('a','thanh_vien','Sale','tn'),('b','thanh_vien','Sale','tn'),('c','thanh_vien','Marketing','gd'),('la','thanh_vien',None,None)],1):
    nen.chen(nen.db(),'tai_khoan',{{'id':i,'ten':'Người '+t,'ten_dang_nhap':t if len(t)>2 else t,'mk':mk,'vai_he_thong':v,'tao':'x'}})
    if p: nv[t]=nen.chen(N.db(),'nhan_vien',{{'ma':'NV'+str(i),'ten':'Người '+t,'tai_khoan_id':i,'phong_id':ph[p],'quan_ly_id':nv.get(ql),'ngay_vao':'2025-01-01','cham':int(t!='chu')}})
N.db().execute('UPDATE phong SET truong_id=? WHERE ten=?',(nv['tn'],'Sale'))
"""], env=mt, check=True)
        self.log = open(os.path.join(self.tam, 'ra.log'), 'wb')
        self.p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'chay.py')], env=mt, stdout=self.log, stderr=self.log)
        for _ in range(100):
            try:
                if Nguoi(self.cong).get('/tt/api/toi')[0] == 200:
                    break
            except OSError:
                pass
            time.sleep(.1)
        else:
            raise SystemExit('Trung tâm không mở được, xem ' + self.tam)
        c = self.db()
        self.nv = {r['ten'].split()[-1]: r['id'] for r in c.execute('SELECT id,ten FROM nhan_vien')}
        c.close()
        return self

    def __exit__(self, kieu, loi, vet):
        self.p.kill()
        self.p.wait()
        self.log.close()
        with open(os.path.join(self.tam, 'ra.log'), encoding='utf-8', errors='replace') as f:
            log = f.read()
        self.kt('máy chủ không có lỗi lập trình', 'Traceback' not in log, log[-1500:])
        shutil.rmtree(self.tam, ignore_errors=True)
        if kieu:
            return False
        print(f'{os.path.basename(sys.argv[0])}: {self.so - len(self.sai)}/{self.so} đạt')
        sys.stdout.flush()
        os._exit(1 if self.sai else 0)
