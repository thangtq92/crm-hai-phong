"""Kiểm thử Trung tâm. Chạy: python -X utf8 -B trung_tam/kiem_tra.py [cổng, mặc định 8701]
Mở một Trung tâm riêng trong thư mục tạm với dự án giả (kiem/du_an_gia.py), không đụng dữ liệu thật."""
import concurrent.futures as cf
import datetime as dt
import ctypes
import gzip
import hashlib
import http.client
import json
import os
import re
import shutil
import sqlite3
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

DAY = os.path.dirname(os.path.abspath(__file__))
def cong_trong():
    """Cổng đang trống: hai người cùng chạy bài kiểm này thì không vào nhầm máy chủ của nhau."""
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


CONG = int(sys.argv[1]) if len(sys.argv) > 1 else cong_trong()
_sai, _so = [], 0


def kt(ten, dung, them=''):
    global _so
    _so += 1
    if not dung:
        _sai.append(ten)
        print('  SAI  ', ten, them)


class Nguoi:
    """Một trình duyệt: giữ cookie, giữ kết nối."""
    def __init__(self):
        self.ck, self.c = '', http.client.HTTPConnection('127.0.0.1', CONG, timeout=30)

    def goi(self, method, duong, body=None, td=None, tho=False):
        h = {'Cookie': self.ck} if self.ck else {}
        if method == 'POST':
            h['X-CRM'] = '1'
            body = body if isinstance(body, bytes) else json.dumps(body or {}).encode()
        h.update(td or {})
        for lan in (0, 1):
            try:
                self.c.request(method, duong, body, h)
                r = self.c.getresponse()
                data = r.read()
                break
            except (http.client.RemoteDisconnected, ConnectionError):
                self.c.close()
                if lan:
                    raise
        ck = [v for k, v in r.getheaders() if k.lower() == 'set-cookie']
        self.tc = ck
        for v in ck:
            if v.startswith('hp'):
                self.ck = v.split(';')[0]
        self.td = {k.lower(): v for k, v in r.getheaders()}
        if tho:
            return r.status, data
        if self.td.get('content-encoding') == 'gzip':
            data = gzip.decompress(data)
        try:
            return r.status, json.loads(data)
        except ValueError:
            return r.status, data.decode('utf-8', 'replace')

    def get(self, d, **k):
        return self.goi('GET', d, **k)

    def post(self, d, b=None, **k):
        """Tên đăng nhập viết gọn ('sale1') tự thành email. Muốn gửi nguyên tên thì dùng goi()."""
        dn = b.get('ten_dang_nhap') if isinstance(b, dict) else None
        if isinstance(dn, str) and dn.isalnum() and not dn.isdigit():
            b = {**b, 'ten_dang_nhap': dn + '@thu.vn'}
        return self.goi('POST', d, b, **k)

    def vao(self, ten, mk):
        self.ck = ''
        return self.post('/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk})[0]


def cho(dk, giay=15):
    het = time.time() + giay
    while time.time() < het:
        if dk():
            return True
        time.sleep(.1)
    return False


def giu(pid):
    """Giữ đúng tiến trình pid, trả hàm hỏi còn sống không. Phải gọi trước khi tắt: Windows cấp lại số tiến trình rất nhanh, hỏi theo số thì có lúc trúng chương trình khác."""
    if os.name != 'nt':
        def song():
            try:
                with open(f'/proc/{pid}/stat') as f:
                    return f.read().rsplit(')', 1)[1].split()[0] != 'Z'
            except OSError:
                return False
        return song
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype, k.OpenProcess.argtypes = ctypes.c_void_p, (ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32)
    k.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    h = k.OpenProcess(0x100000, 0, pid)  # SYNCHRONIZE; bài kiểm kết thúc thì tự nhả
    if not h:
        return lambda loi=ctypes.get_last_error(): loi != 87  # 87: tiến trình này đã tắt từ trước
    return lambda: k.WaitForSingleObject(h, 0) != 0


GOI_DAU = 102  # cỡ gói đầu sau nén, nghìn byte: số đo 27/12 cộng 10%. Vượt thì chuyển bớt sang gói tải sau (SAU trong tep.py)


def cong_vao(la, nd):
    """Người chưa đăng nhập: trang đăng nhập nhỏ, không chạm được mã của các màn."""
    from trung_tam import tep
    ma, trang = la.get('/')
    vao = re.findall(r'(?:src|href)="(/tt/goi/[\w-]+\.(?:js|css))"', trang)
    chu = ''.join(la.get(d)[1] for d in vao)
    kt('Trang đăng nhập chỉ có gói riêng, dưới 12 nghìn byte', ma == 200 and len(vao) == 3 and all(d.startswith('/tt/goi/vao-') for d in vao) and tep._vao.so_lieu()['tep_dau'] < 12000, (vao, tep._vao.so_lieu()))
    kt('Trang đăng nhập không lộ tên màn, tên đường, tên tệp nào', not re.search(r"App\.page|manSau|/tt/api/(?!toi|vao|cai\b)|\.js \*/|/tt/js/(?!canh-cang)", chu), re.findall(r'/tt/(?:api|js)/[\w-]+', chu))
    le = ['/tt/js/core.js', '/tt/js/khoi-dong.js', '/tt/js/suc-khoe.js', '/tt/js/bo-nao-3d.js', '/tt/css/chung.css', '/tt/css/suc-khoe.css', '/tt/img/phong-doc.jpg', '/tt/goi/le-0.js', *nd]
    kt('Chưa đăng nhập: mọi gói, tệp mã, ảnh màn đều bị đòi đăng nhập', {la.get(d)[0] for d in le} == {401}, [(d, la.get(d)[0]) for d in le if la.get(d)[0] != 401])
    kt('Chưa đăng nhập vẫn tải được cảnh nền, logo, ảnh xem trước', [la.get(d)[0] for d in ('/tt/js/canh-cang-3d.js', '/tt/js/canh-cang.js', '/tt/css/vao.css', '/tt/img/logo-trang.png', '/tt/img/xem-chung.jpg', '/tt/app.webmanifest', '/sw.js', '/favicon.ico')] == [200] * 8)
    ma, sw = la.get('/sw.js')
    kt('Tệp lẻ cũng đã bỏ chú thích', '/*' not in sw and not re.search(r'(?m)^\s*//', sw), sw[:80])
    kt('Không gửi tiêu đề nói máy chủ chạy bằng gì', 'server' not in la.td, la.td.get('server'))


def goi_gop(la, khach):
    """Trang gửi gói gộp, nén, giữ mãi; màn ít mở ở gói tải sau. khach: người chưa đăng nhập."""
    sys.path.insert(0, os.path.dirname(DAY))
    from trung_tam import tep
    ma, trang = la.get('/')
    dau = re.findall(r'(?:src|href)="(/tt/goi/\w{16}\.(?:js|css))"', trang)
    kt('Trang chỉ còn 2 css, gói nền, gói màn và mã dự phòng', ma == 200 and [d[-3:] for d in dau] == ['css'] * 2 + ['.js'] * 3 and '<script src="/tt/js/' not in trang, dau)
    nd, lon = {}, 0
    for d in dau:
        nd[d] = la.get(d)[1]
        ma, nen = la.goi('GET', d, tho=True, td={'Accept-Encoding': 'gzip'})
        lon += len(nen)
        kt(f'{d[-7:]}: giữ lâu, nén sẵn, 304 khi không đổi', ma == 200 and 'immutable' in la.td['cache-control'] and (len(nen) < 1000 or gzip.decompress(nen).decode() == nd[d]) and la.goi('GET', d, td={'If-None-Match': la.td['etag']})[0] == 304)
    sau = sorted(set(re.findall(r"'(/tt/goi/\w+\.js)'\);", nd[dau[3]])))
    nd.update((d, la.get(d)[1]) for d in sau)
    tep.trang()
    o = {d: [f[7:-3] for _, f in tep._bo.trong[d] if f.endswith('.js')] for d in nd}
    lo = [d for d in nd if re.search(r'/tt/(?:js|css)/[\w-]+\.\w+ \*/|sourceMappingURL|^\s*(?://|/\*(?!!))', nd[d], re.M) or '© ' not in nd[d][:60]]
    kt('Gói không còn chú thích, tên tệp gốc, có dòng bản quyền', not lo, lo)
    cong_vao(khach, nd)
    that = [t for d in sau for t in o[d]]
    kt('Mọi tệp khai tải sau đều tách được, mỗi tệp một gói', sorted(that) == sorted(t for v in tep.SAU.values() for t in v if t + '.js' in tep.JS), that)
    kt('Đủ mọi tệp js', {t for v in o.values() for t in v} == {t[:-3] for t in tep.JS})
    kt('Màn chọn dự án ở gói đầu; màn của quản lý thì tải sau, trang quản trị tải sẵn Tổng quan', "App.page('chon'" in nd[dau[3]] and not any(f"App.page('{t}'" in nd[dau[3]] for t in ('tong-quan', 'nhan-vien')) and "App.pages['tong-quan']._sau" in nd[dau[3]])
    ten = [m for t in tep.JS for m in re.findall(r'^(?:const|let|class|function|async function)\s+(\w+)', tep._doc('/tt/js/' + t), re.M)]
    kt('Không trùng tên khai báo chung giữa các tệp', len(ten) == len(set(ten)), [n for n in set(ten) if ten.count(n) > 1])
    kt(f'Gói đầu {lon / 1000:.1f} nghìn byte, trần {GOI_DAU}', lon / 1000 <= GOI_DAU, 'chuyển bớt sang gói tải sau')
    kt('Tệp gốc và ảnh vẫn mở được, gói lạ thì 404', [la.get(d)[0] for d in ('/tt/js/core.js', '/tt/css/chung.css', '/tt/img/logo.png', '/tt/goi/' + '0' * 16 + '.js')] == [200, 200, 200, 404])


def dong_ket_noi():
    """Luồng xong thì kết nối dữ liệu của nó đóng ngay, không chờ dọn rác: mỗi yêu cầu để sót một cái là vài giờ sau máy hết chỗ mở tệp."""
    with tempfile.TemporaryDirectory(dir=os.environ.get('HP_TAM')) as g:
        ma = ("import gc,sqlite3,threading\ngc.disable()\nfrom trung_tam import nen, ns_nen\nnen.khoi_tao()\nk=[]\ndef v():\n k.extend((nen.db(),ns_nen.db(),nen.db()))\n k.append(k[0] is k[2])\n"
              "t=threading.Thread(target=v); t.start(); t.join()\ndef dong(c):\n try: c.execute('SELECT 1')\n except sqlite3.ProgrammingError: return True\n"
              "print(dong(k[0]),dong(k[1]),k[3],nen.db().execute('SELECT 1').fetchone()[0])\nnen.db().close()")
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma], cwd=os.path.dirname(DAY), env={**os.environ, 'HP_DU_LIEU': g}, capture_output=True, text=True, encoding='utf-8')
        kt('Luồng xong thì kết nối dữ liệu đóng ngay', r.stdout.strip() == 'True True True 1', r.stdout + r.stderr[-600:])


def main():
    nang_cap()
    dong_ket_noi()
    goc = tempfile.mkdtemp(prefix='tt-kiem-', dir=os.environ.get('HP_TAM'))
    for ma, ten, them in (('mot', 'Dự án Một', {}), ('hai', 'Dự án Hai', {'du_so': False}), ('cham', 'Dự án Chậm', {'cham': 3})):
        os.makedirs(os.path.join(goc, 'du_an', ma))
        with open(os.path.join(goc, 'du_an', ma, 'du_an.json'), 'w', encoding='utf-8') as f:
            json.dump({'ma': ma, 'ten': ten, **them}, f)
    mt = {**os.environ, 'HP_PORT': str(CONG), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': os.path.join(goc, 'dl'), 'HP_DU_AN': os.path.join(goc, 'du_an'),
          'HP_MAY_DU_AN': os.path.join(DAY, 'kiem', 'du_an_gia.py'), 'HP_NHIP_GOM': '3600'}
    nhat = open(os.path.join(goc, 'ra.log'), 'wb')
    p = subprocess.Popen([sys.executable, '-X', 'utf8', os.path.join(os.path.dirname(DAY), 'chay.py')], env=mt, stdout=nhat, stderr=nhat)
    db = sqlite3.connect(':memory:')
    try:
        la = Nguoi()

        def len_chua():
            try:
                return la.get('/tt/api/toi')[0] == 200
            except OSError:
                return False
        assert cho(len_chua), 'Trung tâm không mở được, xem ' + goc
        db = sqlite3.connect(os.path.join(goc, 'dl', 'trung-tam', 'crm.db'), timeout=10)
        chay(la, db, goc)
    finally:
        db.close()
        con = pid_con(p.pid)
        song = {i: giu(i) for i in con}
        p.kill()  # ép tắt: các dự án phải tắt theo
        p.wait()
        kt('Ép tắt Trung tâm thì mọi dự án tắt theo', len(con) >= 3 and cho(lambda: not any(f() for f in song.values()), 20), {f'{i} {LENH.get(i, "")}': f() for i, f in song.items()})
        nhat.close()
        with open(os.path.join(goc, 'ra.log'), encoding='utf-8', errors='replace') as f:
            log = f.read()
        kt('Không có lỗi lập trình trong nhật ký máy chủ', 'Traceback' not in log, log[-1500:])
        shutil.rmtree(goc, ignore_errors=True)
    print(f"{_so - len(_sai)}/{_so} phép kiểm đạt")
    return 1 if _sai else 0


def nang_cap():
    """Dữ liệu của bản trước: không ai bị đăng xuất lúc nâng cấp, nơi từng đăng nhập được nhớ, mở lần hai không đổi gì."""
    with tempfile.TemporaryDirectory(dir=os.environ.get('HP_TAM')) as g:
        tep = os.path.join(g, 'trung-tam', 'crm.db')
        os.makedirs(os.path.dirname(tep))
        c = sqlite3.connect(tep)
        c.executescript("""CREATE TABLE tai_khoan(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, ten_dang_nhap TEXT NOT NULL UNIQUE, mk TEXT, vai_he_thong TEXT NOT NULL DEFAULT 'thanh_vien',
              hoat_dong INTEGER NOT NULL DEFAULT 1, tao TEXT, vao_luc TEXT, anh TEXT NOT NULL DEFAULT '', gioi TEXT NOT NULL DEFAULT '');
            CREATE TABLE phien(ma_bam TEXT PRIMARY KEY, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), het_han TEXT NOT NULL, ip TEXT) WITHOUT ROWID;
            CREATE TABLE nhat_ky(id INTEGER PRIMARY KEY, tai_khoan_id INTEGER, du_an_id INTEGER, viec TEXT NOT NULL, chi_tiet TEXT, luc TEXT NOT NULL);
            INSERT INTO tai_khoan(id,ten,ten_dang_nhap) VALUES(1,'Chủ','chu');
            INSERT INTO nhat_ky(tai_khoan_id,viec,chi_tiet,luc) VALUES(1,'Đăng nhập','Từ máy 203.0.113.5',datetime('now','localtime')),(1,'Đăng nhập','Từ máy 203.0.113.6','2020-01-01T00:00:00');""")
        c.execute("INSERT INTO phien VALUES(?,1,'2099-01-01T00:00:00','203.0.113.5')", (hashlib.sha256(b'the').hexdigest(),))
        c.commit()
        c.close()
        ma = ("from trung_tam import nen, tai_khoan as t\nnen.khoi_tao()\na=[t.theo_phien('the')[0]['ten_dang_nhap'],nen.db().execute('SELECT vao FROM phien').fetchone()[0],nen.khoa_rieng()]\n"
              "nen.khoi_tao()\nb=[t.theo_phien('the')[0]['ten_dang_nhap'],nen.db().execute('SELECT vao FROM phien').fetchone()[0],nen.khoa_rieng()]\n"
              "print(a==b, a[1]>nen.lui_ngay(1), [t._la_quen(1,i) for i in ('203.0.113.5','203.0.113.6','203.0.113.7')], t._mang('2001:db8:1:2:3::4')==t._mang('2001:db8:1:2:9::1')!=t._mang('2001:db8:1:3::1'), "
              "'203.0.113' in str([tuple(r) for r in nen.db().execute('SELECT * FROM dia_chi_quen')]))\nnen.db().close()")
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma], cwd=os.path.dirname(DAY), env={**os.environ, 'HP_DU_LIEU': g}, capture_output=True, text=True, encoding='utf-8')
        kt('Nâng cấp dữ liệu cũ: phiên còn, nơi quen được nhớ dạng băm', r.stdout.strip() == 'True True [True, False, False] True False', r.stdout + r.stderr[-600:])


LENH = {}  # số tiến trình -> lệnh, để khi hỏng biết ngay là chương trình nào


def pid_con(cha):
    """Tiến trình các dự án. Tiến trình rút gọn mã (ra_ma.py) chạy một lượt rồi tự thôi, không phải dự án nên bỏ ra."""
    if os.name != 'nt':
        return [int(x) for x in subprocess.run(['ps', '-o', 'pid=', '--ppid', str(cha)], capture_output=True, text=True).stdout.split()]
    for lan in range(10):  # máy bận thì Windows có lúc trả về rỗng: chờ dài dần rồi hỏi lại
        r = subprocess.run(['powershell', '-NoProfile', '-Command', f'Get-CimInstance Win32_Process -Filter "ParentProcessId={cha}" | Where-Object {{ $_.CommandLine -notlike "*ra_ma.py*" }} | ForEach-Object {{ "$($_.ProcessId)|$($_.CommandLine)" }}'], capture_output=True, text=True, errors='replace')
        if con := {int(a): b[-90:] for a, _, b in (d.partition('|') for d in r.stdout.splitlines()) if a.isdigit()}:
            LENH.update(con)
            return list(con)
        print('  Chưa dò được tiến trình con, thử lại.', r.stderr[-300:])
        time.sleep(min(lan + 1, 4))
    return []


def chay(la, db, goc):
    # ---- Lần đầu
    kt('Lần đầu báo cần tạo Chủ', la.get('/tt/api/toi')[1] == {'user': None, 'can_cai': True, 'tai_may_chu': True, 'cong_ty': 'Hải Phong'})
    kt('Trang lạ trỏ tên miền về máy này không tạo được Chủ', la.post('/tt/api/cai', {'ten': 'X', 'ten_dang_nhap': 'xxx', 'mat_khau': 'x' * 12}, td={'Host': 'xau.example'})[0] == 403)
    kt('Mật khẩu Chủ dưới 10 ký tự bị từ chối', la.post('/tt/api/cai', {'ten': 'X', 'ten_dang_nhap': 'xxx', 'mat_khau': 'x' * 9})[0] == 400)
    yeu = ('12345678901', 'aaaaaaaaaaaa', 'Mat-Khau@2026', 'password2026!', 'chuhethong99', '0912345678')
    kt('Mật khẩu dễ đoán bị từ chối', [la.post('/tt/api/cai', {'ten': 'X', 'ten_dang_nhap': 'chuhethong', 'mat_khau': y})[0] for y in yeu] == [400] * len(yeu))
    chu = Nguoi()
    kt('Tạo Chủ', chu.post('/tt/api/cai', {'ten': 'Chủ', 'ten_dang_nhap': 'chu', 'mat_khau': 'mat-khau-chu'})[0] == 200)
    kt('Không tạo Chủ lần hai', la.post('/tt/api/cai', {'ten': 'X', 'ten_dang_nhap': 'xxx', 'mat_khau': 'x' * 12})[0] == 403)
    tk = chu.ck.split('=')[1]
    kt('CSDL không giữ token thật', db.execute('SELECT COUNT(*) FROM phien WHERE ma_bam=?', (hashlib.sha256(tk.encode()).hexdigest(),)).fetchone()[0] == 1)
    kt('Cookie HttpOnly, SameSite', 'HttpOnly' in chu.tc[0] and 'SameSite=Strict' in chu.tc[0])
    kt('Lệnh thiếu X-CRM bị chặn', chu.post('/tt/api/ra', td={'X-CRM': ''})[0] == 403)

    def ns():
        return chu.get('/tt/api/nhan-su')[1]
    kt('Ba dự án đều mở', cho(lambda: len([d for d in ns()['du_an'] if not d['loi']]) == 3), ns()['du_an'])

    # ---- Tạo người theo vai
    def tao(ai, ten, vai='thanh_vien', mk='mat-khau-10x'):
        m, d = ai.post('/tt/api/nhan-su/luu', {'ten': ten, 'ten_dang_nhap': ten, 'vai_he_thong': vai, 'mat_khau': mk})
        return d.get('id') if m == 200 else m
    i_ld, i_ns, i_tv, i_hai = (tao(chu, t, v) for t, v in (('lanhdao', 'lanh_dao'), ('nhansu', 'nhan_su'), ('sale1', 'thanh_vien'), ('sale2', 'thanh_vien')))
    kt('Trùng tên đăng nhập bị từ chối', tao(chu, 'sale1') == 400)
    ld, nsu, tv, hai = Nguoi(), Nguoi(), Nguoi(), Nguoi()
    kt('Bốn người đăng nhập được', [n.vao(t, 'mat-khau-10x') for n, t in ((ld, 'lanhdao'), (nsu, 'nhansu'), (tv, 'sale1'), (hai, 'sale2'))] == [200] * 4)
    them = lambda ai, i, ma, vai: ai.post('/tt/api/nhan-su/du-an', {'id': i, 'ma': ma, 'vai_tro': vai})
    kt('Nhân sự thêm người vào dự án', them(nsu, i_tv, 'mot', 'sale')[0] == 200)
    kt('Thêm hai lần không sinh hồ sơ thừa', them(nsu, i_tv, 'mot', 'cskh')[0] == 200 and db.execute('SELECT COUNT(*) FROM thanh_vien WHERE tai_khoan_id=?', (i_tv,)).fetchone()[0] == 1)
    kt('Vai trò lạ bị từ chối', them(chu, i_tv, 'mot', 'vua')[0] == 400)

    # ---- Quyền
    kt('Nhân sự không gán Quản lý dự án', them(nsu, i_tv, 'mot', 'quanly')[0] == 403)
    kt('Nhân sự không tạo Chủ, Lãnh đạo', [tao(nsu, 'abc', v) for v in ('chu', 'lanh_dao', 'nhan_su')] == [403] * 3)
    i_chu = db.execute("SELECT id FROM tai_khoan WHERE vai_he_thong='chu'").fetchone()[0]
    kt('Nhân sự không đụng được Chủ', [nsu.post('/tt/api/nhan-su/' + k, {'id': i_chu, 'mat_khau': 'x' * 12, 'ten': 'a', 'ten_dang_nhap': 'aaa'})[0] for k in ('mk', 'khoa', 'luu', 'mo')] == [403] * 4)
    kt('Nhân sự không tự thêm mình vào dự án', them(nsu, i_ns, 'mot', 'sale')[0] == 403)
    kt('Nhân sự không xem Tổng quan', nsu.get('/tt/api/tong-quan')[0] == 403)
    kt('Nhân sự không vào dữ liệu dự án', nsu.get('/mot/api/soi')[0] == 403)
    kt('Thành viên không gọi được API quản trị', [tv.get('/tt/api/' + k)[0] for k in ('nhan-su', 'nhat-ky', 'tong-quan')] == [403] * 3 and tao(tv, 'zzz') == 403)
    kt('Chưa đăng nhập: API 401', la.get('/mot/api/soi')[0] == 401 and la.get('/tt/api/nhan-su')[0] == 401)
    kt('Chưa đăng nhập: trang chuyển về đăng nhập', la.get('/mot/')[0] == 302 and la.td['location'] == '/?ve=/mot/')
    kt('Vào được dự án của mình', tv.get('/mot/api/soi')[1].get('toi') == 'sale1')
    kt('Trang tổng tải được phần bản đồ và ảnh địa hình', [tv.get(d)[0] for d in ('/tt/js/ban-do-canh.js', '/tt/js/anh-dong.js', '/tt/img/ban-do-dat.jpg', '/tt/img/ban-do-cao.png')] == [200] * 4)
    kt('Trang tổng tải được phần 3D và ảnh của Văn phòng', [tv.get(d)[0] for d in (*(f'/tt/js/vp-{t}.js' for t in ('hinh', 'do', 'thiet-bi', 'nhan-dien', 'mat-bang', 'to', 'canh', 'nguoi', 'dang', 'anh', 'luat', 'san', 'phong', 'khung', 'boi-canh', 'toa', 'toa-to', 'toa-ve', 'toa-di', 'toa-thap', 'toa-co', 'toa-cang', 'toa-dem', 'toa-ho', 'toa-doi')), '/tt/js/ten-nhanh.js', '/tt/js/canh-nho.js', *(f'/tt/img/vp-canh-{t}.jpg' for t in ('ngang', 'thap', 'co', 'cang', 'dem', 'ho', 'doi')), '/tt/css/van-phong.css', '/tt/img/vp-san.jpg', '/tt/img/vp-dinh.png', '/tt/img/vp-mau.jpg', '/tt/img/vp-logo.png')] == [200] * 39)
    kt('Gõ thẳng dự án không được cấp: 403', [tv.get(d)[0] for d in ('/hai/', '/hai/api/soi', '/hai/img/a.png')] == [403] * 3)
    kt('Dự án không có: 403 hoặc 404', tv.get('/khong-co/api/x')[0] in (403, 404))
    kt('Một dự án thì trang chính vẫn mở Trang của tôi, không nhảy thẳng vào dự án', tv.get('/')[0] == 200 and not tv.td.get('location'))
    kt('Người quản trị: trang chính để trình duyệt quyết, cua-toi báo đúng màn quản trị', [c.get('/')[0] for c in (chu, nsu, ld)] == [200] * 3 and [(d['tong_quan'], d['nhan_su']) for d in (c.get('/tt/api/cua-toi')[1] for c in (chu, nsu, ld))] == [(True, True), (False, True), (True, False)])
    kt('/admin: nhân viên bị chặn, ba vai quản trị vào được', tv.get('/admin')[0] == 403 and tv.get('/admin/')[0] == 403 and [c.get('/admin')[0] for c in (chu, nsu, ld)] == [200] * 3)
    kt('/admin: chưa đăng nhập chỉ thấy khung đăng nhập, có gạch cuối thì chuyển', la.get('/admin')[0] == 200 and la.get('/admin/')[0] == 302 and la.td['location'] == '/admin')
    kt('/admin: không gửi lệnh vào được, không đặt dự án tên admin', chu.post('/admin', {})[0] == 404 and chu.get('/admin/api/soi')[0] == 404 and "CAM = {'admin'" in open(os.path.join(DAY, 'du_an.py'), encoding='utf-8').read())
    kt('Có tham số thì ở lại Trung tâm', tv.get('/?toi=mk')[0] == 200)
    kt('Thiếu gạch cuối thì chuyển', tv.get('/mot')[0] == 302 and tv.td['location'] == '/mot/')
    kt('cua-toi', tv.get('/tt/api/cua-toi')[1] == {'ten': 'sale1', 'tong_quan': False, 'nhan_su': False, 'ns': ['cham-cong', 'don-tu', 'thu-hang', 'ho-so-toi', 'phieu-luong'], 'viec': True, 'ds': [{'ma': 'mot', 'ten': 'Dự án Một', 'logo': '', 'duong': '/mot/'}]})
    kt('Lãnh đạo chỉ xem tổng quan', them(chu, i_ld, 'mot', '')[0] == 200 and ld.get('/mot/api/soi')[0] == 403 and [d['ma'] for d in ld.get('/tt/api/tong-quan')[1]['ds']] == ['mot'])
    kt('Lãnh đạo không sửa nhân sự', ld.get('/tt/api/nhan-su')[0] == 403)
    kt('Thành viên không nhận quyền chỉ xem tổng quan', them(chu, i_hai, 'mot', '')[0] == 400)

    # ---- Danh tính, tiêu đề
    gia = {'X-HP-Danh-Tinh': 'eyJuIjoxfQ.' + 'a' * 64, 'x-hp-khac': '1', 'X-Forwarded-For': '1.2.3.4', 'Authorization': 'Basic x'}
    m, d = tv.get('/mot/api/soi?a=1&b=%C3%A1', td=gia)
    kt('Danh tính do Trung tâm ký, bỏ tiêu đề giả', m == 200 and d['toi'] == 'sale1' and d['danh_tinh']['n'] != 1 and not set(d['tieu_de']) & {'x-hp-khac', 'cookie', 'x-forwarded-for', 'authorization'}, d)
    kt('Danh tính đúng giao kèo', d['danh_tinh']['m'] == 'GET' and d['danh_tinh']['p'] == '/api/soi?a=1&b=%C3%A1' == d['duong'] and d['danh_tinh']['tt'] is False and 'nb' not in d['danh_tinh'], d['danh_tinh'])
    kt('Người không phải Chủ hệ thống thì danh tính không có cờ chủ', 'chu' not in d['danh_tinh'] and 'chu' not in tv.post('/mot/api/soi?chu=1', {'chu': True})[1].get('danh_tinh', {}))
    kt('Cookie, tiêu đề X-HP của dự án không ra ngoài', not tv.tc and 'x-hp-lo' not in tv.td)
    m_ = Nguoi()
    m_.ck = tv.ck[:-3] + 'abc'
    kt('Giả token phiên: 401', m_.get('/mot/api/soi')[0] == 401)
    la_ = ['/mot/../hai/api/soi', '/mot/%2e%2e/hai/api/soi', '/mot/%252e%252e/x', '/mot//noi-bo/nguoi', '/mot/a%5c..%5cb', '/mot/%00', '/mot/%zz', '/tt/js/../../nen.py', '/mot/.%2fnoi-bo/nguoi']
    kt('Đường dẫn lạ bị chặn', [tv.get(d)[0] for d in la_] == [400] * len(la_), [tv.get(d)[0] for d in la_])
    nb = ['/mot/noi-bo/nguoi', '/mot/noi-bo/mk?id=1', '/mot/%6eoi-bo/nguoi', '/mot/NOI-BO/nguoi', '/mot/noi%2dbo/song']
    kt('/noi-bo không mở ra ngoài', [tv.get(d)[0] for d in nb] == [404] * len(nb) and tv.post('/mot/noi-bo/nguoi', {'name': 'x'})[0] == 404, [tv.get(d)[0] for d in nb])
    kt('Mã dự án viết bằng mã hóa bị chặn', tv.get('/%6dot/api/soi')[0] == 404)
    kt('Tệp ngoài thư mục giao diện không lấy được', [tv.get(d)[0] for d in ('/tt/nen.py', '/tt/js/khong-co.js', '/tt/js/a.py')] == [404] * 3)
    con = db.execute('SELECT 1').fetchone()

    # ---- Tệp, nén, kết nối
    tep = os.urandom(11_500_000)
    m, d = tv.post('/mot/api/tep', tep, td={'Content-Type': 'application/octet-stream'})
    kt('Gửi tệp 11,5 MB nguyên vẹn', m == 200 and d['bam'] == hashlib.sha256(tep).hexdigest())
    try:
        m = tv.post('/mot/api/tep', tep + tep)[0]
    except OSError:
        m = 413  # Windows cắt kết nối khi máy chủ từ chối giữa lúc gửi
    kt('Tệp quá 12 MB bị từ chối', m == 413)
    m, d = tv.get('/mot/api/tai?n=11500000', tho=True)
    kt('Tải tệp 11,5 MB nguyên vẹn', m == 200 and d == b'\x07' * 11_500_000)
    m, d = tv.get('/mot/api/to', td={'Accept-Encoding': 'gzip'}, tho=True)
    kt('Mã nén giữ nguyên', tv.td.get('content-encoding') == 'gzip' and len(json.loads(gzip.decompress(d))['ds']) == 1000)
    kt('Lỗi của dự án trả nguyên', tv.get('/mot/api/xyz') == (404, {'loi': 'Không có'}))

    # ---- Tốc độ
    do = []
    for _ in range(300):
        t = time.perf_counter()
        tv.get('/mot/api/soi')
        do.append((time.perf_counter() - t) * 1000)
    print(f'  Chuyển tiếp cả vòng: giữa {statistics.median(do):.2f} ms, 95% dưới {sorted(do)[284]:.2f} ms')
    kt('Chuyển tiếp dưới 5 ms', statistics.median(do) < 5)

    def nhieu(_):
        n = Nguoi()
        n.ck = tv.ck
        return all(n.get('/mot/api/soi')[0] == 200 for _ in range(30))
    with cf.ThreadPoolExecutor(30) as k:
        t = time.time()
        kt('30 người cùng lúc không lỗi', all(k.map(nhieu, range(30))))
        print(f'  900 yêu cầu từ 30 người: {time.time() - t:.2f} giây')

    # ---- Tổng quan
    m, d = chu.get('/tt/api/tong-quan')
    kt('Tổng quan đủ ba dự án', m == 200 and [x['ma'] for x in d['ds']] == ['cham', 'hai', 'mot'], d)
    # Chờ lượt lấy số vừa kích hoạt xong đã: máy chậm thì nó còn dở, lần đo sau bám vào lượt cũ thay vì mở lượt mới 3 giây
    cho(lambda: all(x['luc'] and not x['dang_lay'] for x in chu.get('/tt/api/tong-quan')[1]['ds']))
    t = time.time()
    db.execute("UPDATE so_nay SET luc='2020-01-01T00:00:00'")
    db.commit()
    m, d = chu.get('/tt/api/tong-quan')
    kt('Dự án chậm không chặn trang', time.time() - t < 2 and next(x for x in d['ds'] if x['ma'] == 'cham')['dang_lay'], time.time() - t)
    kt('Gom xong số', cho(lambda: all(x['luc'] and not x['dang_lay'] for x in chu.get('/tt/api/tong-quan')[1]['ds'])))
    d = {x['ma']: x for x in chu.get('/tt/api/tong-quan')[1]['ds']}
    kt('Chỉ số không nộp thì không có khóa', 'doanh_so' not in d['hai']['ky'] and 'doanh_so' in d['mot']['ky'] and d['mot']['nay']['khach_tong'] == 941)
    kt('Tổng kỳ bằng cộng từng ngày', d['mot']['ky']['doanh_so'] == sum(d['mot']['ngay']['doanh_so']) > 0)
    kt('Ngày sai bị từ chối', chu.get('/tt/api/tong-quan?tu=2026-02-30')[0] == 400 and chu.get("/tt/api/tong-quan?tu=2021-01-01'--")[0] == 400)

    # ---- Bản đồ giao hàng: mỗi dự án tự tính, Trung tâm gom
    bd = lambda n, q='?tu=2026-01-01&den=2026-01-31': n.get('/tt/api/ban-do' + q)
    m, d = bd(chu)
    kt('Chủ thấy bản đồ của mọi dự án', m == 200 and [(x['ma'], x['cot']['tien']) for x in d['ds']] == [('cham', [4000]), ('hai', [3000]), ('mot', [3000])] and (d['tu'], d['den']) == ('2026-01-01', '2026-01-31'), d)
    kt('Tên dự án lấy ở Trung tâm', [x['ten'] for x in d['ds']] == ['Dự án Chậm', 'Dự án Hai', 'Dự án Một'], d)
    kt('Lãnh đạo chỉ thấy bản đồ dự án mình là thành viên', [x['ma'] for x in bd(ld)[1]['ds']] == ['mot'])
    kt('Giá vốn trên bản đồ tổng chỉ Chủ hệ thống thấy', [x['cot']['von'] for x in bd(ld)[1]['ds']] == [None] and all(x['cot']['von'] == [500] for x in d['ds']))
    kt('Nhân sự, thành viên, người lạ không xem được bản đồ tổng', [bd(n)[0] for n in (nsu, tv, la)] == [403, 403, 401])
    kt('Bỏ trống ngày thì lấy 90 ngày', (lambda r: (dt.date.fromisoformat(r['den']) - dt.date.fromisoformat(r['tu'])).days)(bd(chu, '')[1]) == 89)
    kt('Khoảng ngày sai bị từ chối', [bd(chu, q)[0] for q in ('?tu=2026-02-30', '?tu=2026-02-01&den=2026-01-01', '?tu=2024-01-01&den=2026-01-01', "?tu=2026-01-01'--")] == [400] * 4)
    # ---- Văn phòng: ai đang làm gì, đơn từng người
    vp = lambda n, q='': n.get('/tt/api/van-phong' + q)  # noqa: E731
    m, d = vp(chu)
    kt('Văn phòng: Chủ thấy mọi dự án, việc xếp theo giờ', m == 200 and [x['ma'] for x in d['du_an']] == ['cham', 'hai', 'mot'] and [v[0] for v in d['viec']] == sorted(v[0] for v in d['viec']) and len(d['viec']) == 9 and d['nay'], d)
    kt('Văn phòng: đơn không rõ người bán không gán bừa, đơn không có giờ để riêng', all(v[1] == -1 for v in d['viec'] if v[4] == 300 or v[2] == 'viec') and sorted(d['khong_gio']) == [[-1, i, 2, 50] for i in range(3)], d)
    kt('Văn phòng: việc đang giữ của người không có trong danh sách thì bỏ, không lẫn vào việc trong ngày', all(p['lam'] == {} for p in d['nguoi']) and 'tung_nguoi' not in {v[2] for v in d['viec']}, d['nguoi'])
    m, l = vp(ld)
    kt('Văn phòng: Lãnh đạo chỉ thấy dự án mình là thành viên, không thấy lịch sử mở màn', m == 200 and [x['ma'] for x in l['du_an']] == ['mot'] and len(l['viec']) == 3 and not any(p['man'] for p in l['nguoi']), l)
    kt('Văn phòng: nhân sự, thành viên, người lạ không xem được', [vp(n)[0] for n in (nsu, tv, la)] == [403, 403, 401])
    kt('Văn phòng: ngày cũ không có trạng thái lúc này', (lambda r: not r['nay'] and r['quan_so'] is None and not any(p['tt'] or p['dang_o'] for p in r['nguoi']))(vp(chu, '?ngay=2026-01-05')[1]))
    kt('Văn phòng: ngày sai, ngày tương lai bị từ chối', [vp(chu, '?ngay=' + q)[0] for q in ('2026-02-30', '2999-01-01', "2026-01-01'--", 'abc')] == [400] * 4)
    kt('Tắt một dự án', chu.post('/tt/api/du-an/bat', {'ma': 'hai', 'bat': False})[0] == 200)
    m, d = bd(chu, '?tu=2026-02-01&den=2026-02-28')
    d = {x['ma']: x for x in d['ds']}
    kt('Một dự án tắt thì báo riêng dự án đó, phần còn lại vẫn có số', m == 200 and 'tắt' in d['hai'].get('loi', '') and 'cot' not in d['hai'] and 'cot' in d['mot'] and 'cot' in d['cham'], d)
    kt('Mở lại dự án', chu.post('/tt/api/du-an/bat', {'ma': 'hai', 'bat': True})[0] == 200 and cho(lambda: 'cot' in {x['ma']: x for x in bd(chu, '?tu=2026-02-01&den=2026-02-28')[1]['ds']}['hai']))

    # ---- Nối tài khoản cũ
    m, d = nsu.get('/tt/api/nhan-su/cu?ma=hai')
    kt('Liệt kê hồ sơ chưa nối', m == 200 and [(k['id'], k['chi_chu']) for k in d['ds']] == [(1, True), (2, False)], d)
    kt('Nhân sự không nối hồ sơ Quản lý', nsu.post('/tt/api/nhan-su/noi', {'ma': 'hai', 'nguoi_id': 1, 'ten': 'Q', 'ten_dang_nhap': 'qqq', 'giu_mk': True})[0] == 403)
    kt('Nối và giữ mật khẩu cũ', nsu.post('/tt/api/nhan-su/noi', {'ma': 'hai', 'nguoi_id': 2, 'ten': 'Sale cũ', 'ten_dang_nhap': 'salecu', 'giu_mk': True})[0] == 200)
    scu = Nguoi()
    kt('Đăng nhập bằng mật khẩu cũ, vào đúng hồ sơ cũ', scu.vao('salecu', 'mat-khau-cu-2') == 200 and scu.get('/hai/api/soi')[1].get('danh_tinh', {}).get('n') == 2)
    kt('Không nối một hồ sơ hai lần', chu.post('/tt/api/nhan-su/noi', {'ma': 'hai', 'nguoi_id': 2, 'tai_khoan_id': i_tv})[0] == 400)
    kt('Nối vào tài khoản đã có', chu.post('/tt/api/nhan-su/noi', {'ma': 'mot', 'nguoi_id': 1, 'tai_khoan_id': i_chu})[0] == 200 and chu.get('/mot/api/soi')[1].get('danh_tinh', {}).get('n') == 1)
    kt('Danh tính của Chủ có thẻ về Trung tâm', chu.get('/mot/api/soi')[1]['danh_tinh']['tt'] is True)
    kt('Danh tính của Chủ có cờ chủ', chu.get('/mot/api/soi')[1]['danh_tinh'].get('chu') is True)
    kt('Nhân sự không đặt lại mật khẩu Quản lý dự án', them(chu, i_hai, 'cham', 'quanly')[0] == 200 and nsu.post('/tt/api/nhan-su/mk', {'id': i_hai, 'mat_khau': 'x' * 12})[0] == 403)
    kt('Băm mật khẩu không lộ qua API', not re.search(r'[0-9a-f]{64}', json.dumps(ns())))

    # ---- Khóa người
    i_scu = db.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap='salecu@thu.vn'").fetchone()[0]
    m, d = nsu.post('/tt/api/nhan-su/khoa', {'id': i_scu})
    kt('Còn khách thì nhắc trước khi khóa', m == 409 and '7 khách' in d['loi'], d)
    m, d = nsu.get(f'/tt/api/nhan-su/khach?id={i_scu}')
    kt('Có danh sách người nhận', d['ds'][0]['so_khach'] == 7 and [n['id'] for n in d['ds'][0]['nguoi']] == [1], d)
    kt('Người nhận lạ bị từ chối', nsu.post('/tt/api/nhan-su/khoa', {'id': i_scu, 'giao_cho': {'hai': 99}})[0] == 400)
    kt('Khóa và chuyển khách', nsu.post('/tt/api/nhan-su/khoa', {'id': i_scu, 'giao_cho': {'hai': 1}}) == (200, {'loi': []}))
    kt('Khóa thì mất phiên ngay', scu.get('/hai/api/soi')[0] == 401 and scu.vao('salecu', 'mat-khau-cu-2') == 401)
    with open(os.path.join(goc, 'dl', 'hai', 'nguoi.json'), encoding='utf-8') as f:
        ng = {n['id']: n for n in json.load(f)}
    kt('Hồ sơ trong dự án cũng khóa, khách sang người nhận', ng[2]['active'] == 0 and ng[1]['so_khach'] == 7)
    kt('Mở khóa trả lại quyền', nsu.post('/tt/api/nhan-su/mo', {'id': i_scu})[1] == {'loi': [], 'bao': []} and scu.vao('salecu', 'mat-khau-cu-2') == 200 and scu.get('/hai/api/soi')[0] == 200)
    kt('Không tự khóa mình, không bỏ Chủ cuối cùng', chu.post('/tt/api/nhan-su/khoa', {'id': i_chu})[0] == 400 and chu.post(
        '/tt/api/nhan-su/luu', {'id': i_chu, 'ten': 'Chủ', 'ten_dang_nhap': 'chu', 'vai_he_thong': 'thanh_vien'})[0] == 400)
    kt('Rút khỏi dự án', nsu.post('/tt/api/nhan-su/rut', {'id': i_scu, 'ma': 'hai'})[0] == 200 and scu.get('/hai/api/soi')[0] == 403)
    kt('Thêm lại dùng đúng hồ sơ cũ', them(nsu, i_scu, 'hai', 'sale')[0] == 200 and scu.get('/hai/api/soi')[1]['danh_tinh']['n'] == 2)

    # ---- Avatar
    png = b'\x89PNG\r\n\x1a\n' + b'a' * 50
    m, d = tv.post('/tt/api/anh', png)
    ma = d.get('ma', '')
    kt('Gửi avatar, bản nhỏ', m == 200 and len(ma) == 24 and tv.post('/tt/api/anh?nho=' + ma, png + b'nho')[0] == 200, d)
    kt('Xem avatar: đúng bản, giữ một năm', nsu.get(f'/tt/anh?ma={ma}&nho=1', tho=True) == (200, png + b'nho') and hai.get(f'/tt/anh?ma={ma}', tho=True) == (200, png)
       and hai.td['cache-control'] == 'private, max-age=31536000, immutable' and hai.td['content-type'] == 'image/png')
    kt('Chưa đăng nhập: không gửi, không xem được avatar', la.post('/tt/api/anh', png)[0] == 401 and la.get('/tt/anh?ma=' + ma)[0] == 401)
    kt('Ảnh sai loại, quá nặng, mã lạ bị từ chối', [tv.post('/tt/api/anh', b)[0] for b in (b'<svg onload=x>', b'', png + b'0' * 2_000_000)] == [400] * 3
       and [tv.post('/tt/api/anh?nho=' + n, png)[0] for n in ('0' * 24, '..%2F..%2Fcrm.db')] == [400] * 2 and [tv.get('/tt/anh' + q)[0] for q in ('', '?ma=' + '0' * 24, '?ma=../crm.db')] == [404] * 3)

    def hs(du_an_, ten):
        with open(os.path.join(goc, 'dl', du_an_, 'nguoi.json'), encoding='utf-8') as f:
            return next((n for n in json.load(f) if n['name'] == ten), {})
    r = [hai.post('/tt/api/anh', png + b'%d' % i)[0] for i in range(52)]
    kt('Mỗi thành viên 50 ảnh một ngày; ảnh đã có thì không tính, người khác vẫn gửi được', r == [200] * 50 + [429] * 2 and hai.post('/tt/api/anh', png + b'3')[0] == 200 and tv.post('/tt/api/anh', png + b'khac')[0] == 200, r)
    kt('Nhân sự gửi nhiều hơn', all(nsu.post('/tt/api/anh', png + b'ns%d' % i)[0] == 200 for i in range(60)))
    kt('Tự đổi avatar của mình, sang cả dự án', tv.post('/tt/api/toi/anh', {'anh': 'tt:' + ma, 'gioi': 'nu', 'ten': 'xxx', 'vai_he_thong': 'chu'}) == (200, {'loi': []})
       and (hs('mot', 'sale1').get('anh'), hs('mot', 'sale1').get('gioi')) == ('tt:' + ma, 'nu') and db.execute('SELECT ten,vai_he_thong FROM tai_khoan WHERE id=?', (i_tv,)).fetchone() == ('sale1', 'thanh_vien'))
    kt('Avatar không có trong kho, giới tính lạ bị từ chối', [tv.post('/tt/api/toi/anh', b)[0] for b in ({'anh': 'tt:' + '0' * 24}, {'anh': ma}, {'anh': 'x'}, {'gioi': 'x'}, {'gioi': ['nam']}, {})] == [400] * 6)

    # ---- Tên đăng nhập là email hoặc số điện thoại, hồ sơ cá nhân
    tho = lambda ai, dn, **k: ai.goi('POST', '/tt/api/nhan-su/luu', {'ten': 'Người Tên', 'ten_dang_nhap': dn, 'mat_khau': 'mat-khau-10x', **k})
    vao = lambda dn: Nguoi().goi('POST', '/tt/api/vao', {'ten_dang_nhap': dn, 'mat_khau': 'mat-khau-10x'})[0]
    tt = lambda ai: ai.get('/tt/api/toi/ho-so')[1]
    kt('Tên đăng nhập không phải email hay số điện thoại bị từ chối', [tho(nsu, v)[0] for v in ('nguyenvana', 'nguyen.van-a', 'a@b', '@b.vn', 'a b@c.vn', '0912', '12345678901234', '')] == [400] * 8)
    m, d = tho(nsu, '+84 912.345.678', email='Rieng@Thu.vn', ngay_sinh='1999-05-20')
    i_sdt = d.get('id')
    kt('Tạo bằng số điện thoại, đưa về một dạng', m == 200 and db.execute('SELECT ten_dang_nhap FROM tai_khoan WHERE id=?', (i_sdt,)).fetchone()[0] == '0912345678', d)
    kt('Đăng nhập gõ số kiểu nào cũng vào', [vao(v) for v in ('0912345678', '0912 345 678', '+84912345678', '84912345678', '0912345679')] == [200] * 4 + [401])
    kt('Cùng số viết kiểu khác vẫn là trùng', tho(nsu, '84912345678')[0] == 400)
    kt('Tên đăng nhập là email thì email hồ sơ tự có', tt(tv)['email'] == 'sale1@thu.vn' and tt(tv)['ten_dang_nhap'] == 'sale1@thu.vn', tt(tv))
    luu_toi = lambda ai, **k: ai.goi('POST', '/tt/api/toi/ho-so', k)
    kt('Tự sửa email, ngày sinh, giới tính', luu_toi(tv, email='moi@thu.vn', ngay_sinh='2000-01-02', gioi='nam') == (200, {'loi': []}) and (tt(tv)['email'], tt(tv)['ngay_sinh'], tt(tv)['gioi']) == ('moi@thu.vn', '2000-01-02', 'nam') and hs('mot', 'sale1').get('gioi') == 'nam', tt(tv))
    kt('Không tự đổi được tên đăng nhập, tên, vai', luu_toi(tv, ten_dang_nhap='khac@thu.vn', email='x@thu.vn')[0] == 403 and luu_toi(tv, ten='xxx', vai_he_thong='chu', email='moi@thu.vn')[0] == 200
       and db.execute('SELECT ten,ten_dang_nhap,vai_he_thong FROM tai_khoan WHERE id=?', (i_tv,)).fetchone() == ('sale1', 'sale1@thu.vn', 'thanh_vien') and tt(tv)['email'] == 'moi@thu.vn')
    kt('Email, ngày sinh sai bị từ chối', [luu_toi(tv, **k)[0] for k in ({'email': 'abc'}, {'ngay_sinh': '2024-01-01'}, {'ngay_sinh': 'x'}, {'email': ['a@b.vn']}, {})] == [400] * 5 and la.get('/tt/api/toi/ho-so')[0] == 401)
    kt('Nhân sự, Chủ không tự đổi tên đăng nhập của mình', [ai.post('/tt/api/nhan-su/luu', {'id': i, 'ten': 'x', 'ten_dang_nhap': 'khac', 'vai_he_thong': v})[0] for ai, i, v in ((nsu, i_ns, 'nhan_su'), (chu, i_chu, 'chu'))] == [403] * 2)
    c = sqlite3.connect(os.path.join(goc, 'dl', 'trung-tam', 'crm.db'), timeout=10)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='ten.cu' WHERE id=?", (i_sdt,))
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='chu.cu' WHERE id=?", (i_chu,))
    c.commit()
    ds = {t['id']: t for t in ns()['ds']}
    kt('Tên kiểu cũ vẫn vào được, có dấu nhắc đổi', vao('ten.cu') == 200 and ds[i_sdt]['kieu_cu'] and not ds[i_tv]['kieu_cu'] and (ds[i_sdt]['email'], ds[i_sdt]['ngay_sinh']) == ('Rieng@Thu.vn', '1999-05-20'), ds[i_sdt])
    kt('Sửa người có tên kiểu cũ mà không đụng tên thì được, đổi sang tên kiểu cũ khác thì không', [tho(nsu, v, id=i_sdt)[0] for v in ('ten.cu', 'ten.khac')] == [200, 400])
    kt('Đổi sang email: vào bằng tên mới, tên cũ hết dùng', tho(nsu, 'ten.moi@thu.vn', id=i_sdt)[0] == 200 and [vao(v) for v in ('ten.moi@thu.vn', 'ten.cu')] == [200, 401])
    kt('Người đó nhận thông báo tên mới', c.execute("SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id=? AND nd LIKE '%ten.moi@thu.vn%'", (i_sdt,)).fetchone()[0] == 1)
    c.close()
    kt('Chủ đổi một lần từ tên kiểu cũ, sau đó hết đổi', [chu.post('/tt/api/nhan-su/luu', {'id': i_chu, 'ten': 'Chủ', 'ten_dang_nhap': v, 'vai_he_thong': 'chu'})[0] for v in ('chu', 'chu', 'chukhac')] == [200, 200, 403])

    # ---- Lưu một lần
    def mot_lan(ai, i, ten, **k):
        return ai.post('/tt/api/nhan-su/luu', {'id': i, 'ten': ten, 'ten_dang_nhap': ten, **k})
    co = lambda i: {r[0]: r[1] for r in db.execute('SELECT d.ma,v.mo FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.tai_khoan_id=?', (i,))}
    m, d = nsu.post('/tt/api/nhan-su/luu', {'ten': 'motlan', 'ten_dang_nhap': 'motlan', 'mat_khau': 'mat-khau-10x', 'anh': 'tt:' + ma, 'gioi': 'nam', 'du_an': {'mot': 'sale', 'hai': 'cskh'}})
    i_ml = d.get('id')
    kt('Thêm người kèm avatar và nhiều dự án một lần', m == 200 and d['loi'] == [] and co(i_ml) == {'mot': 1, 'hai': 1} and hs('hai', 'motlan').get('anh') == 'tt:' + ma and hs('mot', 'motlan').get('gioi') == 'nam', d)
    kt('Sai quyền ở một dự án thì không lưu gì', mot_lan(nsu, i_ml, 'motlan9', du_an={'mot': 'cskh', 'hai': 'quanly'})[0] == 403 and hs('mot', 'motlan').get('role') == 'sale'
       and db.execute('SELECT ten FROM tai_khoan WHERE id=?', (i_ml,)).fetchone()[0] == 'motlan')
    kt('Thêm người mà sai vai trò thì không tạo tài khoản', nsu.post('/tt/api/nhan-su/luu', {'ten': 'hong', 'ten_dang_nhap': 'hong', 'mat_khau': 'mat-khau-10x', 'du_an': {'mot': 'quanly'}})[0] == 403
       and not db.execute("SELECT 1 FROM tai_khoan WHERE ten_dang_nhap='hong@thu.vn'").fetchone())
    kt('Thành viên, Lãnh đạo không gọi được', [mot_lan(ai, i_ml, 'motlan')[0] for ai in (tv, ld)] == [403] * 2)
    kt('Nhân sự không lưu gộp để nâng mình hay đụng Chủ', [mot_lan(nsu, i, 'abc', du_an={'mot': 'sale'})[0] for i in (i_ns, i_chu)] == [403] * 2 and mot_lan(nsu, i_ml, 'motlan', vai_he_thong='lanh_dao', du_an={'mot': '__xem'})[0] == 403)
    m, d = mot_lan(nsu, i_scu, 'salecu', du_an={'hai': ''})
    kt('Rút người không còn khách thì không hỏi', m == 200 and co(i_scu)['hai'] == 0 and hs('hai', 'salecu').get('active', hs('hai', 'Sale cũ').get('active')) == 0, d)
    m, d = mot_lan(chu, i_chu, 'chu', vai_he_thong='chu')
    kt('Lưu mà không đổi dự án thì giữ nguyên', m == 200 and co(i_chu) == {'mot': 1} and hs('mot', 'chu').get('role') == 'quanly', d)
    m, d = mot_lan(chu, i_ml, 'motlan2', du_an={'mot': 'truong_nhom', 'hai': ''})
    kt('Đổi tên, đổi vai, rút trong một lần', m == 200 and d['loi'] == [] and co(i_ml) == {'mot': 1, 'hai': 0} and hs('mot', 'motlan2').get('role') == 'truong_nhom' and hs('hai', 'motlan').get('active') == 0, d)
    # Người giữ vai xem được khách cả đội: nhân sự không cấp, không đụng tới; Chủ vẫn làm được hết
    hs_ml = lambda: (hs('mot', 'motlan2').get('role'), hs('mot', 'motlan2').get('active'), co(i_ml)['mot'], db.execute('SELECT ten_dang_nhap,hoat_dong FROM tai_khoan WHERE id=?', (i_ml,)).fetchone())
    truoc = hs_ml()
    r = [mot_lan(nsu, i_ml, 'motlan9')[0], mot_lan(nsu, i_ml, 'motlan2', du_an={'mot': 'sale'})[0], mot_lan(nsu, i_ml, 'motlan2', du_an={'mot': ''})[0],
         nsu.post('/tt/api/nhan-su/khoa', {'id': i_ml})[0], nsu.post('/tt/api/nhan-su/rut', {'id': i_ml, 'ma': 'mot'})[0], nsu.post('/tt/api/nhan-su/mk', {'id': i_ml, 'mat_khau': 'x' * 12})[0], them(nsu, i_ml, 'mot', 'sale')[0]]
    kt('Nhân sự không đổi tên đăng nhập, đổi vai, rút, khóa, đặt mật khẩu của Trưởng nhóm', r == [403] * 7 and hs_ml() == truoc, (r, truoc, hs_ml()))
    kt('Nhân sự không cấp vai xem được khách cả đội', them(nsu, i_scu, 'mot', 'truong_nhom')[0] == 403 and nsu.post('/tt/api/nhan-su/luu', {'ten': 'phu', 'ten_dang_nhap': 'phu', 'mat_khau': 'mat-khau-10x', 'du_an': {'mot': 'truong_nhom'}})[0] == 403)
    kt('Dự án bản cũ chưa trả cờ: nhân sự không cấp vai nào', them(nsu, i_scu, 'cham', 'sale')[0] == 403)
    d1, d2 = ({x['ma']: [v['id'] for v in x['vai_tro']] for x in a.get('/tt/api/nhan-su')[1]['du_an']} for a in (nsu, chu))
    kt('Danh sách vai trò gửi đúng người', d1['mot'] == ['sale', 'cskh'] and d1['cham'] == [] and len(d2['mot']) == len(d2['cham']) == 4, (d1, d2))
    kt('Giao diện biết ai chỉ Chủ sửa được', [[v['chi_chu'] for t_ in a.get('/tt/api/nhan-su')[1]['ds'] if t_['id'] == i_ml for v in t_['du_an'] if v['ma'] == 'mot'] for a in (nsu, chu)] == [[True], [False]])
    m, d = nsu.post('/tt/api/nhan-su/luu', {'ten': 'thuong', 'ten_dang_nhap': 'thuong', 'mat_khau': 'mat-khau-10x', 'du_an': {'mot': 'sale'}})
    i_th = d.get('id')
    kt('Nhân viên thường: nhân sự vẫn tạo, đổi tên đăng nhập, đổi vai, đặt mật khẩu, khóa, mở', [m, mot_lan(nsu, i_th, 'thuong2', du_an={'mot': 'cskh'})[0], *(nsu.post('/tt/api/nhan-su/' + k, {'id': i_th, 'mat_khau': 'dat-lai-lan-hai'})[0] for k in ('mk', 'khoa', 'mo'))] == [200] * 5)
    m, d = mot_lan(chu, i_ml, 'motlan2', vai_he_thong='lanh_dao', du_an={'hai': '__xem'})
    kt('Lên Lãnh đạo và cho xem tổng quan cùng lúc', m == 200 and co(i_ml) == {'mot': 1, 'hai': 2}, d)
    kt('Chỉ Chủ gộp được hồ sơ', nsu.post('/tt/api/nhan-su/gop', {'ma': 'hai', 'nguoi_id': 1, 'tai_khoan_id': i_ml})[0] == 403)
    kt('Gộp khi chưa có hồ sơ đang dùng thì báo', chu.post('/tt/api/nhan-su/gop', {'ma': 'hai', 'nguoi_id': 1, 'tai_khoan_id': i_ml})[0] == 400)
    nk = lambda q: chu.get('/tt/api/nhat-ky?' + q)
    nay = time.strftime('%Y-%m-%d')
    kt('Nhật ký lọc theo ngày', nk(f'tu={nay}&den={nay}')[1]['tong'] == nk('')[1]['tong'] and nk('tu=2020-01-01&den=2020-01-02')[1]['tong'] == 0 and nk('tu=abc')[0] == 400)
    tim = lambda s: nk('q=' + urllib.parse.quote(s))[1]['tong']  # noqa: E731
    kt('Nhật ký tìm không phân biệt chữ hoa có dấu, % và _ là chữ thường', tim('Đăng nhập') == tim('đăng nhập') == tim('ĐĂNG NHẬP') > 0 and tim('%') < nk('')[1]['tong'] and tim('đ_ng nhập') == 0, [tim(s) for s in ('Đăng nhập', 'đăng nhập', '%', 'đ_ng nhập')])
    kt('Nhật ký: số trang rất lớn không làm hỏng máy chủ', nk('trang=' + '9' * 25)[0] == 200)
    kt('Nhật ký: số trang quá lớn thì ra trang trống, không hỏng', nk('trang=' + '9' * 30)[0] == 200 and nk('trang=' + '9' * 30)[1]['ds'] == [])

    # ---- Dự án chết rồi sống lại
    c = tv.get('/mot/api/chet')
    kt('Dự án chết giữa chừng: báo 503', c[0] == 503, c)
    kt('Lúc dự án tắt, trang báo và tự tải lại', tv.get('/mot/')[0] in (200, 503))
    kt('Dự án tự sống lại', cho(lambda: tv.get('/mot/api/soi')[0] == 200, 20))
    from_ = {n['ma']: n for n in ns()['du_an']}
    kt('Dự án khác không bị ảnh hưởng', not from_['hai']['loi'])
    # Lượt gặp lúc dự án mở lại hay tắt theo lệnh thì đếm riêng, không tính là hỏng. Dự án tự chết thì vẫn là hỏng, không được giấu
    def dem_hong():
        d = chu.get('/tt/api/suc-khoe')[1]
        ngoai = re.search(r'(\d+) lượt gặp lúc dự án mở lại', next(k['ct'] for k in d['kiem'] if k['ten'] == 'Lượt mở bị hỏng'))
        return d['tong']['hong'], sum(g[3] for g in d['gs']['luu']), int(ngoai[1]) if ngoai else 0, sum(r['lan'] for r in d['duong'] if r['duong'] == 'GET /api/soi')

    def ban_lien(lam):
        """Chạy lam ở luồng khác, trong lúc đó cứ mở /mot/api/soi. Trả (số lượt 503, số lượt 200)."""
        lay, ket = [], []
        t = threading.Thread(target=lambda: ket.append(lam()))
        t.start()
        het = time.time() + 30
        while time.time() < het and (t.is_alive() or not lay or lay[-1] != 200):
            lay.append(tv.get('/mot/api/soi')[0])
            time.sleep(.02)
        t.join()
        return lay.count(503), lay.count(200), set(lay) - {200, 503}, ket
    tv2 = Nguoi()  # mỗi Nguoi một đường nối, hai luồng không dùng chung được
    tv2.ck = tv.ck
    ban_dau = dem_hong()
    dang_do = threading.Thread(target=lambda: tv2.get('/mot/api/cham?s=1'))  # còn việc đang chạy thì dự án chờ xong mới đóng
    dang_do.start()
    time.sleep(.2)
    r, sau = ban_lien(lambda: chu.post('/tt/api/du-an/bat', {'ma': 'mot', 'bat': True})[0]), dem_hong()
    dang_do.join()
    kt('Mở lại dự án theo lệnh: người đang mở gặp 503 nhưng không tính là hỏng', r[0] > 3 and not r[2] and sau[:2] == ban_dau[:2], (r, ban_dau, sau))
    kt('Mở lại dự án theo lệnh: vẫn đếm riêng đủ lượt, thấy được ở Sức khỏe hệ thống', sau[2] - ban_dau[2] == r[0], (r, ban_dau, sau))
    kt('Lượt 503 trả lời rất nhanh không làm đẹp số đo tốc độ', sau[3] - ban_dau[3] == r[1], (r, ban_dau, sau))
    chu.post('/tt/api/du-an/bat', {'ma': 'mot', 'bat': False})
    r = [tv.get('/mot/api/soi')[0] for _ in range(3)]
    tat_ = dem_hong()
    kt('Dự án bị tắt theo lệnh: 503, không tính là hỏng', r == [503] * 3 and tat_[:2] == sau[:2] and tat_[2] == sau[2] + 3, (r, sau, tat_))
    chu.post('/tt/api/du-an/bat', {'ma': 'mot', 'bat': True})
    assert cho(lambda: tv.get('/mot/api/soi')[0] == 200, 20)
    ban_dau = dem_hong()
    r, sau = [tv.get('/mot/api/hong')[0], tv.get('/mot/api/dut')[0]], dem_hong()
    kt('Dự án báo lỗi 500, ngắt giữa câu trả lời (502): vẫn tính là hỏng', r == [500, 502] and [b - a for a, b in zip(ban_dau, sau)][:3] == [2, 2, 0], (r, ban_dau, sau))
    ban_dau = dem_hong()
    dai, ket = threading.Thread(target=lambda: ket.append(tv2.get('/mot/api/cham?s=8')[0])), []
    dai.start()
    time.sleep(.2)
    r = ban_lien(lambda: chu.post('/tt/api/du-an/bat', {'ma': 'mot', 'bat': True})[0])
    dai.join()
    sau = dem_hong()
    kt('Mở lại theo lệnh mà cắt ngang việc đang chạy: lượt bị cắt vẫn tính là hỏng', ket == [503] and [b - a for a, b in zip(ban_dau, sau)][:3] == [1, 1, r[0]], (ket, r, ban_dau, sau))
    ban_dau = dem_hong()
    r = [tv.get('/mot/api/chet')[0]]
    het = time.time() + 30
    while r[-1] != 200 and time.time() < het:
        r.append(tv.get('/mot/api/soi')[0])
        time.sleep(.02)
    sau = dem_hong()
    kt('Dự án tự chết rồi tự mở lại: mọi lượt 503 vẫn tính là hỏng', r[-1] == 200 and r.count(503) > 3 and [b - a for a, b in zip(ban_dau, sau)][:3] == [r.count(503), r.count(503), 0], (r, ban_dau, sau))
    # Khóa người đúng lúc dự án đang chết: phiên mất ngay, hồ sơ khóa bù sau
    tv.get('/mot/api/chet')
    m, d = mot_lan(chu, i_ml, 'motlan3', vai_he_thong='lanh_dao')
    kt('Dự án tắt vẫn đổi được tên, báo sẽ gửi sau', m == 200 and d['loi'] == [] and len(d['bao']) == 1, d)
    m, d = chu.post('/tt/api/nhan-su/khoa', {'id': i_tv})
    kt('Dự án tắt vẫn khóa được người', m == 200 and tv.get('/mot/api/soi')[0] == 401, d)

    def da_khoa():
        with open(os.path.join(goc, 'dl', 'mot', 'nguoi.json'), encoding='utf-8') as f:
            chu_tep = f.read()
        try:
            return next(n for n in json.loads(chu_tep) if n['name'] == 'sale1')['active'] == 0
        except ValueError:  # dự án giả đang ghi dở tệp này: chờ lượt sau
            return False
    kt('Hồ sơ được khóa bù khi dự án mở lại', cho(da_khoa, 20))
    kt('Tên mới tự sang khi dự án mở lại', cho(lambda: hs('mot', 'motlan3'), 20))

    # ---- Phiên hết hạn, đổi mật khẩu, dò mật khẩu
    db.execute("UPDATE phien SET het_han='2020-01-01T00:00:00' WHERE tai_khoan_id=?", (i_ld,))
    db.commit()
    kt('Hết hạn phiên: 401', ld.get('/tt/api/tong-quan')[0] == 401)
    khac = Nguoi()
    khac.vao('sale2', 'mat-khau-10x')
    kt('Đổi mật khẩu: máy khác bị đăng xuất, máy này còn', hai.post('/tt/api/doi-mk', {'cu': 'mat-khau-10x', 'moi': 'mat-khau-moi-xyz'})[0] == 200 and khac.get('/tt/api/cua-toi')[0] == 401 and hai.get('/tt/api/cua-toi')[0] == 200)
    db.execute("UPDATE phien SET het_han=strftime('%Y-%m-%dT%H:%M:%S','now','localtime','+2 hours') WHERE tai_khoan_id=?", (i_hai,))
    db.commit()
    kt('Đang dùng thì phiên tự gia hạn, kể cả khi ở trong dự án', hai.get('/cham/api/soi')[0] == 200 and any(v.startswith('hp') for v in hai.tc))
    db.execute("UPDATE phien SET vao=strftime('%Y-%m-%dT%H:%M:%S','now','localtime','-7 days','+30 minutes'),het_han=strftime('%Y-%m-%dT%H:%M:%S','now','localtime','+20 minutes') WHERE tai_khoan_id=?", (i_hai,))
    db.commit()
    vao, han = hai.get('/tt/api/cua-toi')[0], db.execute("SELECT (julianday(het_han)-julianday('now','localtime'))*1440 FROM phien WHERE tai_khoan_id=?", (i_hai,)).fetchone()[0]
    kt('Gần đủ 7 ngày: vẫn dùng, chỉ gia hạn tới đúng mốc 7 ngày', vao == 200 and 28 < han < 31, (vao, han))
    db.execute("UPDATE phien SET vao=strftime('%Y-%m-%dT%H:%M:%S','now','localtime','-8 days'),het_han='2099-01-01T00:00:00' WHERE tai_khoan_id=?", (i_hai,))
    db.commit()
    kt('Quá 7 ngày từ lúc đăng nhập: phải vào lại, vào lại thì được', hai.get('/tt/api/cua-toi')[0] == 401 and hai.vao('sale2', 'mat-khau-moi-xyz') == 200 and hai.get('/tt/api/cua-toi')[0] == 200)
    kt('Đăng xuất', hai.post('/tt/api/ra')[0] == 200 and hai.get('/tt/api/cua-toi')[0] == 401)
    kt('Dò mật khẩu bị chặn sau 8 lần', [la.vao('sale2', f'sai-mat-khau-{i}') for i in range(9)] == [401] * 8 + [429] and la.vao('sale2', 'mat-khau-moi-xyz') == 429)
    la.vao('mat-khau-go-nham', 'x')
    for _ in range(9):
        la.vao('mat-khau-go-nham', 'x')
    nk_ = [r[0] for r in db.execute("SELECT chi_tiet FROM nhat_ky WHERE viec='Chặn đăng nhập sai nhiều lần' ORDER BY id")]
    kt('Bị chặn thì có một dòng nhật ký, tên lạ không chép lại', len(nk_) == 2 and nk_[0].startswith('Tài khoản sale2@thu.vn, từ máy') and 'go-nham' not in ''.join(nk_), nk_)
    kt('Người khác vẫn đăng nhập được', Nguoi().vao('nhansu', 'mat-khau-10x') == 200)
    m, d = chu.get('/tt/api/nhat-ky')
    chu_ = json.dumps(d, ensure_ascii=False)
    kt('Nhật ký đủ và không lộ mật khẩu', m == 200 and d['tong'] > 15 and 'mat-khau' not in chu_ and 'Khóa tài khoản' in chu_)
    goi_gop(chu, la)
    assert con


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
