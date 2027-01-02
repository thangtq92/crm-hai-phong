"""Kiểm tra toàn hệ thống qua HTTP. Mỗi nhóm chạy trên máy chủ và dữ liệu tạm riêng, không đụng dữ liệu thật.
Chạy hết: python kiem_tra.py      Chạy một nhóm: python kiem_tra.py don"""
import contextlib
import datetime as dt
import glob
import lzma
import http.client
import importlib
import io
import json
import os
import random
import re
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

ROOT = os.path.dirname(os.path.abspath(__file__))
# Dự án dùng để kiểm lõi; đổi bằng biến môi trường KIEM_DU_AN
DU_AN = os.environ.get('KIEM_DU_AN') or os.path.join(os.path.dirname(ROOT), 'du_an', 'an-cung')
if not os.path.isdir(DU_AN):  # cho phép ghi tên ngắn: KIEM_DU_AN=msmile
    DU_AN = os.path.join(os.path.dirname(ROOT), 'du_an', DU_AN)
if not os.path.isfile(os.path.join(DU_AN, 'du_an.json')):
    sys.exit(f'Không thấy dự án: {DU_AN}')
os.environ['CRM_DU_AN'] = DU_AN
with open(os.path.join(DU_AN, 'du_an.json'), encoding='utf-8') as _f:
    _KB = json.load(_f)
MOC_CU = sorted(int(m) for m in _KB.get('moc_cskh') or (7, 15, 30, 45, 90) if int(m))  # mốc chăm khách cũ của dự án, không tính mốc 0
# Ba món dùng để thử đơn hàng. Dự án không bán thì thêm vào CSDL tạm, để luồng đơn, việc, báo cáo vẫn được kiểm trên cấu hình của dự án đó
HANG_THU = [('goi', 'Dầu gội', 320000), ('xa', 'Dầu xả', 320000), ('xit', 'Xịt dưỡng', 299000)]
# Luật tạm dừng bán khi da đầu viêm chỉ có ở dự án khai lựa chọn này
TRUONG = {o['khoa']: o for o in _KB.get('truong', [])}
CO_VIEM = 'viem' in (TRUONG.get('hair', {}).get('lua_chon') or {})
_luat = os.path.join(DU_AN, 'luat.py')
CO_MAU = os.path.isfile(_luat) and 'def mau(' in open(_luat, encoding='utf-8').read()

from crm.core import _bo_dau_bang, NGOAI_LE, PIPELINE  # noqa: E402  phải sau CRM_DU_AN, vì crm đọc khai báo dự án ngay khi nạp
from crm.quy_trinh import mua_lai  # noqa: E402
MOC_SAU_BAN = [0, *MOC_CU] if '0' in _KB.get('moc_cskh', {'0': ''}) else MOC_CU  # đủ các mốc chăm sau bán của dự án
MOC_MUA_LAI = mua_lai()  # mốc mời mua lại, mỗi dự án một khác
NAY = dt.date.today()


def ng(n):
    return (NAY + dt.timedelta(days=n)).isoformat()


def lich_tre(n):
    """Lịch sau bán đúng phải có khi khách đã nhận hàng n ngày: mốc lỡ gần nhất về hôm nay, các mốc sau giữ đúng ngày."""
    gan = max(m for m in MOC_SAU_BAN if m <= n)
    return [(m, ng(max(m - n, 0))) for m in MOC_SAU_BAN if m >= gan]


class May:
    """Một máy đang dùng CRM (giữ cookie riêng)."""
    def __init__(self, port):
        self.port, self.ck, self.mk = port, '', ''

    def goi(self, m, p, body=None, raw=None, dau=None):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=60)  # tạo dữ liệu mẫu mất 2 giây lúc rảnh, quá 20 giây khi chạy chung cả chục bộ; tốc độ đo riêng ở kiem/toc_do.py
        h = {'X-CRM': '1', 'Cookie': self.ck, **(dau or {})}
        c.request(m, p, raw if raw is not None else (json.dumps(body or {}) if m == 'POST' else None), h)
        r = c.getresponse()
        d = r.read()
        if r.getheader('Set-Cookie'):
            self.ck = r.getheader('Set-Cookie').split(';')[0]
        c.close()
        try:
            return r.status, json.loads(d)
        except ValueError:
            return r.status, d

    def ma_giao_dien(self):
        """Mọi gói js mà trang đầu gửi cho người này. Gói không ghi tên tệp gốc nên bài kiểm nhận màn theo App.page, App.manSau."""
        trang = self.goi('GET', '/')[1].decode()
        return '\n'.join(self.goi('GET', d)[1].decode() for d in re.findall(r'src="(/goi/[^"]+\.js)"', trang))

    def co_man(self, ma):
        chu = self.ma_giao_dien()
        assert 'App.page(' in chu  # đọc trượt gói thì phải báo, đừng để phép "không có màn" thành đạt suông
        return re.search(rf'''App\.(?:page|manSau)\(["']{ma}["']''', chu) is not None

    def get(self, p, **q):
        return self.goi('GET', '/api/' + p + ('?' + urlencode(q) if q else ''))

    # Đặt, bỏ khóa phải gõ lại mật khẩu (nguon.can_mk): máy thử tự gõ mật khẩu của người đang vào. Phần chặn khi thiếu, sai mật khẩu: kiem/khoa_ket_noi.py
    DOI_KHOA = {'nguon/pancake/khoa', 'nguon/pancake/xoa_khoa', 'chat/cai/page', 'chat/cai/tai_khoan', 'chat/cai/page_doi', 'chat/cai/ai', 'dv/tc/cong', 'ads/pos_fb/khoa', 'ads/pos_fb/xoa_khoa'}

    def post(self, p, **b):
        if p in ('login', 'setup'):
            self.mk = b.get('password', '')
        elif p in self.DOI_KHOA:
            b.setdefault('mat_khau', self.mk)
        return self.goi('POST', '/api/' + p, b)


def cong_trong():
    """Một cổng đang trống, ngoài dải máy tự cấp cho kết nối đi (từ 32768). Trong dải đó thì lúc máy chủ thử tắt để mở lại, kết nối của bộ kiểm khác chiếm mất cổng và nó không lên được nữa."""
    while True:
        cong = random.randrange(20000, 32000)
        with socket.socket() as s:
            try:
                s.bind(('127.0.0.1', cong))
                return cong
            except OSError:
                continue


class Nhom:
    """Môi trường của một nhóm: máy chủ tạm, quản lý, hai sale, và các thao tác hay dùng."""
    def __init__(self, ten):
        self.ten, self.dat, self.hong, self.sdt = ten, 0, [], 0
        self.kb, self.truong = _KB, TRUONG  # bài kiểm tự bỏ phần dự án không khai

    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.db_path = os.path.join(self.tmp.name, 't.db')
        self.du_an = DU_AN
        if getattr(NHOM.get(self.ten), 'chep', False):  # bài kiểm có sửa du_an.json: làm trên bản chép
            self.du_an = os.path.join(self.tmp.name, os.path.basename(DU_AN))
            shutil.copytree(DU_AN, self.du_an, ignore=shutil.ignore_patterns('hinh', '__pycache__', 'lich-su'))
            if getattr(NHOM[self.ten], 'sua_khai', None):
                NHOM[self.ten].sua_khai(self.du_an)
        for _ in range(3):  # nhiều bộ kiểm chạy cùng lúc có thể giành mất cổng vừa chọn: đổi cổng, mở lại
            if self._mo_may():
                break
        else:
            self.tmp.cleanup()
            raise RuntimeError(f'Máy chủ thử không mở được, mã {self.sv.returncode}. Chạy server.py bằng tay để xem lỗi')
        try:
            self._nguoi_thu()
        except BaseException:  # hỏng lúc này thì __exit__ không chạy: tự tắt máy chủ thử, đừng để lại chạy mãi
            self.sv.kill()
            self.sv.wait()
            self.tmp.cleanup()
            raise
        return self

    def _nguoi_thu(self):
        """Tạo quản lý, hai sale và hàng mẫu."""
        self.ql, self.s1, self.s2, self.la = (May(self.port) for _ in range(4))
        self.mk = secrets.token_urlsafe(12)
        self.ql.post('setup', name='Quản lý', username='quanly', password=self.mk)
        for m, u in ((self.s1, 'sale1'), (self.s2, 'sale2')):
            self.ql.post('nhan_vien/luu', name=u, username=u, role=getattr(NHOM.get(self.ten), 'vai', 'nv' if _KB.get('loai') == 'dich_vu' else 'sale'), active=True, password=self.mk)
            m.post('login', username=u, password=self.mk)
        self.id1, self.id2 = (m.get('me')[1]['user']['id'] for m in (self.s1, self.s2))
        for ma, ten, gia in HANG_THU:
            self.sql('INSERT OR IGNORE INTO san_pham(ma,ten,ngan,gia) VALUES(?,?,?,?)', ma, ten, ten, gia)
        self.sql('UPDATE san_pham SET gia_duyet=1')

    def _mo_may(self):
        """Mở máy chủ thử, chờ tới khi chính nó trả lời và đã tạo xong bảng trong dữ liệu của nhóm này."""
        self.port = cong_trong()
        env = {**os.environ, 'CRM_DU_AN': self.du_an, 'CRM_DB': self.db_path, 'CRM_PORT': str(self.port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1', **getattr(NHOM.get(self.ten), 'moi_truong', {})}
        self.sv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'server.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        het = time.time() + 60
        while time.time() < het and self.sv.poll() is None:
            try:
                if May(self.port).get('me')[0] != 503 and self.sql("SELECT 1 FROM sqlite_master WHERE name='san_pham'"):
                    time.sleep(.05)
                    return self.sv.poll() is None  # máy mình đã tắt thì vừa rồi là máy khác trả lời
            except (OSError, http.client.HTTPException, sqlite3.OperationalError):  # cổng chưa mở: Windows có lúc nối vào chính mình
                pass
            time.sleep(.1)
        self.sv.kill()
        self.sv.wait()
        return False

    def mo_lai(self, **env):
        """Tắt rồi mở lại máy chủ thử trên cổng cũ, thêm biến môi trường env. Không lên được thì báo kèm lời máy chủ, đừng để các phép sau hỏng vì mất kết nối."""
        self.sv.terminate()
        self.sv.wait()
        ra = os.path.join(self.tmp.name, 'mo-lai.txt')
        env = {**os.environ, 'CRM_DB': self.db_path, 'CRM_PORT': str(self.port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1', **getattr(NHOM.get(self.ten), 'moi_truong', {}), **env}
        with open(ra, 'w', encoding='utf-8') as f:
            self.sv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'server.py')], env=env, stdout=f, stderr=subprocess.STDOUT)
        het = time.time() + 60
        while time.time() < het and self.sv.poll() is None:
            try:
                return self.la.get('me')
            except (OSError, http.client.HTTPException):
                time.sleep(.1)
        with open(ra, encoding='utf-8', errors='replace') as f:
            raise RuntimeError(f'Máy chủ thử không mở lại được, mã {self.sv.poll()}, cổng {self.port}: {f.read()[-1500:]}')

    def __exit__(self, *a):
        self.sv.terminate()
        self.sv.wait()
        f = os.path.join(self.tmp.name, 'loi.log')
        t = open(f, encoding='utf-8').read() if os.path.exists(f) else ''
        if 'Traceback' in t and self.ten != 'he_thong':
            self.hong.append('Máy chủ có lỗi:\n' + t[-2500:])
        self.tmp.cleanup()

    def ok(self, ten, dk, them=''):
        if dk:
            self.dat += 1
        else:
            self.hong.append(f'{ten}   {them}'[:600])

    def sql(self, s, *a):
        """Sửa thẳng dữ liệu tạm, dùng để giả lập thời gian trôi qua."""
        c = sqlite3.connect(self.db_path, timeout=10)
        if 'DROP COLUMN' in s:  # dựng lại dữ liệu đời cũ: bản cũ chưa có trigger đếm thay đổi
            _bo_dau_bang(c)
        r = c.execute(s, a).fetchall()
        c.commit()
        c.close()
        return r

    def khach(self, m=None, **k):
        self.sdt += 1
        st, d = (m or self.s1).post('khach/luu', **{'name': f'Khách {self.sdt}', 'phone': f'09000{self.sdt:05d}', **k})
        self.ok('thêm khách', st == 200, d)
        return d.get('id')

    def xem(self, cid, m=None):
        return (m or self.ql).get('khach/xem', id=cid)[1]

    def tt(self, cid):
        return self.xem(cid)['khach']['status']

    def viec(self, cid, *loai):
        return [v for v in self.xem(cid)['viec'] if not loai or v['kind'] in loai]

    def ghi(self, cid, kq, m=None, **k):
        return (m or self.s1).post('khach/ghi_nhan', customer_id=cid, result=kq, **k)

    def don(self, cid, m=None, **k):
        """Mặc định bộ ba gội, xả, xịt; đổi số lượng bằng goi=, xa=, xit=, hoặc gửi thẳng dong=[...]."""
        sl = {ma: k.pop(ma, 1) for ma in ('goi', 'xa', 'xit')}
        k.setdefault('dong', [dict(ma=ma, so_luong=n) for ma, n in sl.items()])
        return (m or self.s1).post('don/tao', **{**dict(customer_id=cid, discount=0, ship=30000, receiver='Hoa', phone='0900000001',
                                                        address='1 Phố Mẫu', pay='COD', eta=ng(3), checklist=[True] * 8), **k})

    def giao(self, oid, m=None, st='Giao thành công', **k):
        return (m or self.s1).post('don/trang_thai', id=oid, status=st, **{**({'ngay': ng(0)} if st == 'Giao thành công' else {}), **k})

    def da_mua(self, n=1, **k):
        c = self.khach(**k)
        for _ in range(n):
            self.giao(self.don(c)[1]['id'])
        return c


# ---------- Các nhóm ----------
def quyen(t):
    ok, ql, s1, s2, la = t.ok, t.ql, t.s1, t.s2, t.la
    ok('chưa đăng nhập bị chặn', la.get('khach')[0] == 401 and la.post('khach/luu', name='x')[0] == 401)
    ok('không tạo quản lý lần hai', la.post('setup', name='X', username='xxx', password=t.mk)[0] == 403)
    ok('sai mật khẩu', la.post('login', username='quanly', password='sai')[0] == 401)
    for p in ('cai_dat/luu', 'san_pham/luu', 'san_pham/duyet', 'san_pham/xep', 'san_pham/xoa', 'uu_dai/luu', 'uu_dai/bat', 'uu_dai/xoa', 'nhan_vien/luu', 'khach/giao', 'khach/xoa', 'su_co/xong', 'diem/luu', 'diem/xoa', 'mau/tao', 'mau/xoa', 'don/lui', 'giam/duyet', 'sao_luu/ngay'):
        ok('sale bị chặn ' + p, s1.post(p)[0] == 403)
    for p in ('nhan_vien', 'san_pham/ma', 'xuat/khach', 'mau/co', 'nhat_ky', 'sao_luu'):
        ok('sale bị chặn ' + p, s1.get(p)[0] == 403)
    ok('không lộ mật khẩu', '"pw"' not in json.dumps([ql.get('nhan_vien')[1], ql.get('meta')[1], ql.get('nhat_ky')[1]]))
    ok('thiếu header bị chặn', ql.goi('POST', '/api/khach/luu', {}, dau={'X-CRM': '0'})[0] == 403)
    for p in ('/..%2f..%2fserver.py', '/%2e%2e/crm/core.py', '/..%5cserver.py', '/C:%5cWindows%5cwin.ini', '/%5c%5cmay%5cchia', '/a%00b'):
        ok('không đọc tệp ngoài web ' + p, la.goi('GET', p)[0] == 404)
    a = t.khach(name='Hoa Đào', phone='+84 900.000.099', hair=['kho'], consent='Đồng ý')
    x = t.xem(a)
    ok('chuẩn hóa SĐT, sale tự phụ trách', x['khach']['phone'] == '0900000099' and x['khach']['owner_id'] == t.id1)
    st, d = s2.post('khach/luu', name='Trùng', phone='900000099')
    ok('trùng SĐT, sale khác không thấy tên', st == 400 and 'đã có' in d['loi'] and 'Hoa' not in d['loi'], d)
    ok('quản lý thấy tên khi trùng', 'Hoa' in ql.post('khach/luu', name='Trùng', phone='900000099')[1]['loi'])
    ok('sale khác không xem, không sửa, không thấy', s2.get('khach/xem', id=a)[0] == 404 and s2.post('khach/luu', id=a, name='Hack')[0] == 404
       and s2.get('khach')[1]['tong'] == 0 and s2.get('viec')[1]['ds'] == [])
    v = x['viec'][0]['id']
    ok('sale khác không đụng việc', s2.post('viec/doi', id=v, due=ng(5))[0] == 404 and s2.post('viec/huy', id=v)[0] == 404)
    ok('tìm không dấu, theo số', all(s1.get('khach', q=q)[1]['tong'] == 1 for q in ('hoa dao', '0900 000 099', '+84900000099', '900000099')))
    ok('chặn cột lạ', s1.post('khach/luu', id=a, status='Khách trung thành', dnc=1)[0] == 200 and t.tt(a) == 'Data mới' and not t.xem(a)['khach']['dnc'])
    ok('mã HTML lưu nguyên', t.xem(t.khach(name='<img src=x onerror=alert(1)>'))['khach']['name'].startswith('<img'))
    ok('SĐT sai', s1.post('khach/luu', name='X', phone='123')[0] == 400)
    # hai người sửa cùng lúc
    s1.post('khach/luu', id=a, wish='mềm tóc')
    st, d = ql.post('khach/luu', id=a, wish='bồng tóc', goc={'wish': ''})
    ok('không ghi đè bản người khác vừa sửa', st == 409 and t.xem(a)['khach']['wish'] == 'mềm tóc', d)
    ok('sửa ô khác vẫn được', ql.post('khach/luu', id=a, wish='', area='Huế', goc={'wish': '', 'area': ''})[0] == 200 and t.xem(a)['khach']['wish'] == 'mềm tóc')
    # giao khách
    ok('giao khách kèm việc', ql.post('khach/giao', ids=[a], owner_id=t.id2)[0] == 200 and {v['owner_id'] for v in t.viec(a)} == {t.id2})
    ok('sale cũ hết thấy khách và việc đã xong', s1.get('khach', q='hoa dao')[1]['tong'] == 0 and all(v['customer_id'] != a for tt in ('cho', 'xong', 'huy') for v in s1.get('viec', tt=tt)[1]['ds']))
    b = [t.khach(ql) for _ in range(4)]
    truoc = {n['id']: n['so_khach'] for n in ql.get('nhan_vien')[1]['ds']}
    ql.post('khach/giao', ids=b, chia_deu=[t.id1, t.id2])
    sau = {n['id']: n['so_khach'] for n in ql.get('nhan_vien')[1]['ds']}
    ok('chia đều: người ít khách nhận trước', sum(sau.values()) == sum(truoc.values()) + 4 and abs(sau[t.id1] - sau[t.id2]) <= max(1, abs(truoc[t.id1] - truoc[t.id2]) - 4), (truoc, sau))
    ten_x, so_x = t.sql('SELECT name,phone FROM customers WHERE id=?', b[0])[0]
    ql.post('khach/luu', id=b[0], name='Tên Riêng Xóa')
    ql.post('khach/luu', id=b[0], phone='0987111222')
    ok('xóa khách', ql.post('khach/xoa', id=b[0])[0] == 200 and ql.get('khach/xem', id=b[0])[0] == 404)
    nk = str(t.sql('SELECT viec,chi_tiet FROM nhat_ky WHERE customer_id=? OR viec=?', b[0], 'Xóa khách'))
    ok('xóa khách thì nhật ký không còn tên, số', 'Tên Riêng Xóa' not in nk and '0987111222' not in nk and f'Khách số {b[0]}, số đuôi 222' in nk, nk)
    ok('có nhật ký xóa, sửa', {'Xóa khách', 'Sửa hồ sơ', 'Đăng nhập'} <= {n['viec'] for n in ql.get('nhat_ky')[1]['ds']})
    # tài khoản
    s3 = May(t.port)
    s3.post('login', username='sale1', password=t.mk)
    moi = secrets.token_urlsafe(12)
    ok('đổi mật khẩu cần mật khẩu cũ', s1.post('password', old='sai', new=moi)[0] == 400)
    ok('đổi mật khẩu thoát phiên khác', s1.post('password', old=t.mk, new=moi)[0] == 200 and s3.get('khach')[0] == 401 and s1.get('khach')[0] == 200)
    t.sql("UPDATE sessions SET het_han='2020-01-01T00:00:00' WHERE user_id=?", t.id1)
    ok('phiên hết hạn', s1.get('khach')[0] == 401)
    ok('khóa sale kèm giao khách', ql.post('nhan_vien/luu', id=t.id2, active=False, giao_cho=t.id1)[0] == 200 and s2.get('khach')[0] == 401
       and t.xem(a)['khach']['owner_id'] == t.id1)
    qid = ql.get('me')[1]['user']['id']
    ok('không tự khóa mình', ql.post('nhan_vien/luu', id=qid, active=False)[0] == 400)
    for _ in range(9):
        st, _d = la.post('login', username='quanly', password='sai')
    ok('khóa dò mật khẩu', st == 429 and la.post('login', username='sale1', password=moi)[0] == 200)


def cham_soc(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    due = lambda c, *k: [v['due'] for v in t.viec(c, *k)]
    a = t.khach()
    ok('gọi đầu hôm nay', [(v['kind'], v['due']) for v in t.viec(a)] == [('goi', ng(0))])
    t.ghi(a, 'Đã nói chuyện', status='Đã tư vấn giải pháp', task_id=t.viec(a)[0]['id'])
    ok('follow 1-3-7-15-30', due(a) == [ng(n) for n in (1, 3, 7, 15, 30)], due(a))
    s1.post('khach/trang_thai', id=a, status='Đã khai thác nhu cầu')
    s1.post('khach/trang_thai', id=a, status='Đang Follow')
    ok('đổi qua lại không nhân đôi lịch', len(t.viec(a)) == 5)
    ok('dời lịch, có giờ', s1.post('viec/doi', id=t.viec(a)[0]['id'], due=ng(2), gio='19:30')[0] == 200 and t.viec(a)[0]['gio'] == '19:30')
    ok('không dời về quá khứ', s1.post('viec/doi', id=t.viec(a)[0]['id'], due=ng(-1))[0] == 400)
    ok('giờ sai', s1.post('viec/doi', id=t.viec(a)[0]['id'], due=ng(1), gio='25:00')[0] == 400)
    t.ghi(a, 'Khách hẹn gọi lại', next_due=ng(10), next_title='Gọi khi nhận lương')
    ok('hẹn xa: không gọi trước hẹn', due(a) == [ng(10), ng(15), ng(30)] and t.viec(a)[0]['title'] == 'Gọi khi nhận lương', due(a))
    ok('hẹn gọi lại cần ngày', t.ghi(a, 'Khách hẹn gọi lại')[0] == 400)
    ok('không chọn tay trạng thái đơn', s1.post('khach/trang_thai', id=a, status='Đã chốt đơn')[0] == 400)
    ok('chưa mua không thành trung thành', all(s1.post('khach/trang_thai', id=a, status=s)[0] == 400 for s in ('Đang CSKH', 'Khách mua lại', 'Khách trung thành')))
    # mốc quá hạn dồn lại
    b = t.khach()
    t.ghi(b, 'Đã nói chuyện', status='Đang Follow')
    t.sql('UPDATE tasks SET due=date(due,?) WHERE customer_id=?', '-8 day', b)
    s1.get('viec/hom_nay')
    ok('gộp mốc quá hạn, chỉ gọi mốc mới nhất', [v['milestone'] for v in t.viec(b)] == [7, 15, 30], t.viec(b))
    # không ai bị bỏ quên
    for kq, them in (('Đã nói chuyện', {}), ('Đã gửi tin nhắn', {}), ('Không nghe máy', {})):
        c = t.khach()
        t.ghi(c, kq, **them)
        ok(f'"{kq}" vẫn có việc tiếp', len(t.viec(c)) == 1 and t.viec(c)[0]['due'] > ng(0), t.viec(c))
    for i in range(2):
        t.ghi(c, 'Không nghe máy')
    ok('nhỡ nhiều lần trong ngày chỉ đếm một', t.xem(c)['khach']['miss_count'] == 1)
    for i in range(2):
        t.sql("UPDATE activities SET created=replace(created,?,?) WHERE customer_id=?", ng(0), ng(-1), c)
        t.ghi(c, 'Không nghe máy')
    ok('nhỡ 3 ngày: thử kênh khác sau 7 ngày', t.xem(c)['khach']['miss_count'] == 3 and due(c) == [ng(7)] and t.tt(c) == 'Không nghe máy', t.viec(c))
    d = t.khach()
    t.ghi(d, 'Đã nói chuyện', status='Đang Follow')
    f = t.viec(d)[0]['id']
    t.sql('UPDATE tasks SET due=? WHERE id=?', ng(0), f)
    t.ghi(d, 'Không nghe máy', task_id=f)
    ok('nhỡ mốc follow: dời sang mai, không mất mốc', [v['milestone'] for v in t.viec(d)] == [1, 3, 7, 15, 30] and due(d)[0] == ng(1), t.viec(d))
    t.sql("DELETE FROM tasks WHERE customer_id=? AND milestone<30", d)
    t.ghi(d, 'Đã nói chuyện', task_id=t.viec(d)[0]['id'])
    ok('xong mốc 30 vẫn có việc tiếp', due(d) == [ng(30)], t.viec(d))
    # không nhu cầu, sai số
    e = t.khach()
    ok('không nhu cầu cần lý do', t.ghi(e, 'Không nhu cầu')[0] == 400)
    e2 = t.khach()
    ok('đổi trạng thái tay vẫn lưu lý do chưa mua', s1.post('khach/trang_thai', id=e2, status='Không nhu cầu', ly_do='Giá cao', lost_reason='Giá cao')[0] == 200 and t.xem(e2)['khach']['lost_reason'] == 'Giá cao')
    ok('không nhu cầu', t.ghi(e, 'Không nhu cầu', lost_reason='Giá cao')[0] == 200 and t.viec(e) == [] and t.xem(e)['khach']['lost_reason'] == 'Giá cao')
    ok('đã dừng thì không đặt lịch', s1.post('viec/them', customer_id=e, title='x', due=ng(1))[0] == 400)
    t.ghi(e, 'Đã nói chuyện')
    ok('khách quay lại', t.tt(e) == 'Đã liên hệ' and len(t.viec(e)) == 1)
    # từ chối
    g = t.khach(phone='0911111111')
    ok('từ chối: dừng hết', t.ghi(g, 'Từ chối liên hệ', lost_reason='Khác')[0] == 200 and t.viec(g) == [] and t.tt(g) == 'Từ chối liên hệ')
    ok('không gọi, thêm việc, bán', t.ghi(g, 'Đã nói chuyện')[0] == 400 and s1.post('viec/them', customer_id=g, title='x', due=ng(1))[0] == 400 and t.don(g)[0] == 400)
    ok('sale không mở lại, không đổi số', s1.post('khach/trang_thai', id=g, status='Đã liên hệ', ly_do='x')[0] == 403
       and s1.post('khach/luu', id=g, phone='0911111112')[0] == 403 and s1.post('khach/luu', id=g, consent='Đồng ý')[0] == 400)
    ok('quản lý mở cần lý do', ql.post('khach/trang_thai', id=g, status='Đã liên hệ')[0] == 400
       and ql.post('khach/trang_thai', id=g, status='Đã liên hệ', ly_do='khách nhắn lại')[0] == 200 and len(t.viec(g)) == 1)
    t.ghi(g, 'Từ chối liên hệ', lost_reason='Khác')
    ql.post('khach/xoa', id=g)
    ok('xóa rồi thêm lại số đã từ chối: chặn', s1.post('khach/luu', name='Lại', phone='0911111111')[0] == 400)
    # da đầu
    if CO_VIEM:
        h = t.khach(hair=['viem'])
        ok('viêm: chặn bán', t.don(h)[0] == 400 and t.xem(h)['tam_dung_ban'])
        t.ghi(h, 'Đã nói chuyện', status='Đang Follow')
        ok('viêm: không lên lịch bán, hỏi kết quả khám', [v['title'] for v in t.viec(h)] == ['Hỏi kết quả khám da liễu'])
        s1.post('khach/luu', id=h, scalp_ok=True)
        ok('ổn định: nối lịch follow', len(t.viec(h, 'follow')) == 5 and len(t.viec(h)) == 5, t.viec(h))
        s1.post('khach/luu', id=h, hair=[])
        s1.post('khach/luu', id=h, hair=['viem'])
        ok('viêm lại phải xác nhận lại', t.don(h)[0] == 400 and not t.viec(h, 'follow'))
    if 'can_kham' in TRUONG:
        i = t.khach(can_kham=True)
        ok('có dấu hiệu cần khám: chặn bán', t.don(i)[0] == 400)
    # tự hủy việc thì hiện "chưa có lịch"
    j = t.khach()
    truoc = s1.get('viec/hom_nay')[1]['chua_lich']
    s1.post('viec/huy', id=t.viec(j)[0]['id'])
    ok('đếm khách chưa có lịch', s1.get('viec/hom_nay')[1]['chua_lich'] == truoc + 1 and j in [k['id'] for k in s1.get('khach', loc='khong_lich')[1]['ds']])


def don(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    due = lambda c, *k: [v['due'] for v in t.viec(c, *k)]
    a = t.khach()
    t.ghi(a, 'Đã nói chuyện', status='Đang Follow')
    for ten, k in (('thiếu mục đọc lại', {'checklist': [True] * 7 + [False]}), ('không có hàng', {'goi': 0, 'xa': 0, 'xit': 0}), ('số lượng âm', {'goi': -1}),
                   ('chưa nhập phí giao', {'ship': ''}), ('ngày giao quá xa', {'eta': ng(61)}), ('ngày giao đã qua', {'eta': ng(-1)}), ('sale tự giảm 1đ', {'discount': 1}),
                   ('sale giảm 9.999đ', {'discount': 9999}), ('thiếu địa chỉ', {'address': ''}), ('SĐT nhận sai', {'phone': '12'})):
        ok(ten, t.don(a, **k)[0] == 400)
    ok('tổng tiền lệch với lúc đọc cho khách', t.don(a, tong=1)[0] == 409)
    st, d = t.don(a, tong=969000, ma_gui='m1', consent='Đồng ý', consent_channel='Zalo', consent_time='Tối')
    o1 = d.get('id')
    ok('tạo đơn', st == 200, d)
    ok('gửi trùng không thành hai đơn', t.don(a, tong=969000, ma_gui='m1')[1].get('id') == o1 and len(t.xem(a)['don']) == 1)
    x = t.xem(a)
    ok('gửi lại nhưng đã sửa nội dung thì báo', t.don(a, tong=969000, ma_gui='m1', address='Chỗ khác')[0] == 400)
    lai = {ten: t.don(a, tong=969000, ma_gui='m1', **k)[0] for ten, k in (('người nhận', {'receiver': 'Lan'}), ('số nhận', {'phone': '0900000002'}), ('ghi chú', {'note': 'gọi trước'}),
                                                                          ('ngày giao', {'eta': ng(4)}), ('món cùng giá', {'goi': 2, 'xa': 0}), ('loại', {'dong': [dict(ma='goi', so_luong=1, size='M'), dict(ma='xa', so_luong=1), dict(ma='xit', so_luong=1)]}))
           if ten != 'loại' or 'size' in t.kb.get('bien_the', [])}
    ok('gửi lại mà sửa ô nào cũng báo, không nuốt mất phần vừa sửa', set(lai.values()) == {400} and len(t.xem(a)['don']) == 1, lai)
    ok('tiền đúng', x['don'][0]['total'] == 969000 and x['don'][0]['subtotal'] == 939000)
    ok('chốt: dừng follow, có việc giao, lưu kênh chăm sóc', x['khach']['status'] == 'Đã chốt đơn' and [v['kind'] for v in x['viec']] == ['giao'] and x['khach']['consent_channel'] == 'Zalo')
    ok('khách đang có đơn: phải xác nhận thêm đơn', t.don(a)[0] == 409)
    ok('còn đơn thì không lùi trạng thái', s1.post('khach/trang_thai', id=a, status='Đang Follow')[0] == 400)
    ok('sale khác không đụng đơn', s2.post('don/trang_thai', id=o1, status='Đang giao')[0] == 404 and s2.post('don/sua', id=o1, address='x')[0] == 404)
    ok('sửa địa chỉ, ngày giao', s1.post('don/sua', id=o1, address='2 Phố Mới', eta=ng(5))[0] == 200 and t.xem(a)['don'][0]['address'] == '2 Phố Mới' and due(a) == [ng(5)])
    ok('không hoàn khi chưa giao', t.giao(o1, st='Hoàn hàng', reason='x')[0] == 400)
    ok('đang giao', t.giao(o1, st='Đang giao')[0] == 200 and t.tt(a) == 'Đang giao hàng')
    ok('màn cũ không ghi đè', t.giao(o1, st='Giao thành công', tu_trang_thai='Chờ giao')[0] == 409)
    ok('ngày nhận tương lai', t.giao(o1, ngay=ng(1))[0] == 400)
    ok('giao xong: CSKH ' + '-'.join(map(str, MOC_SAU_BAN)), t.giao(o1)[0] == 200 and due(a) == [ng(n) for n in MOC_SAU_BAN] and t.tt(a) == 'Giao hàng thành công', due(a))
    ok('quản lý sửa bước bấm nhầm', ql.post('don/lui', id=o1)[0] == 400 and ql.post('don/lui', id=o1, ly_do='nhầm')[0] == 200 and t.tt(a) == 'Đang giao hàng' and [v['kind'] for v in t.viec(a)] == ['giao'])
    t.giao(o1)
    ok('sale khác không thu tiền; COD chưa thu', s2.post('don/thu_tien', id=o1)[0] == 404 and s1.get('don', loc='chua_thu')[1]['tong'] == 1)
    ok('ghi thu tiền', s1.post('don/thu_tien', id=o1)[0] == 200 and s1.get('don', loc='chua_thu')[1]['tong'] == 0 and s1.post('don/thu_tien', id=o1, da_thu=False)[0] == 403)
    t.ghi(a, 'Đã nói chuyện', task_id=t.viec(a)[0]['id'])
    ok('sang Đang CSKH', t.tt(a) == 'Đang CSKH')
    ok('không nhu cầu mua thêm: vẫn giữ lịch chăm', t.ghi(a, 'Không nhu cầu')[0] == 200 and len(t.viec(a, 'cskh')) == len(MOC_SAU_BAN) - 1 and t.tt(a) == 'Đang CSKH')
    ok('khách đã mua không về Đang Follow', s1.post('khach/trang_thai', id=a, status='Đang Follow')[0] == 400)
    # mốc mời mua lại
    t.sql("UPDATE tasks SET due=date('now','localtime') WHERE customer_id=? AND milestone=?", a, MOC_MUA_LAI)
    s1.get('viec/hom_nay')
    ok(f'tới mốc {MOC_MUA_LAI}: Đến kỳ Resale', t.tt(a) == 'Đến kỳ Resale')
    t.ghi(a, 'Đã nói chuyện', task_id=next(v['id'] for v in t.viec(a) if v['milestone'] == MOC_MUA_LAI))
    ok(f'gọi xong mốc {MOC_MUA_LAI} thì ra khỏi kỳ Resale', t.tt(a) == 'Đang CSKH')
    s1.post('khach/luu', id=a, runout=ng(20), remaining='nửa chai')
    ok('nhắc trước khi hết hàng 7 ngày', due(a, 'khac') == [ng(13)])
    for n, tt in ((2, 'Khách mua lại'), (3, 'Khách trung thành')):
        t.sql("UPDATE orders SET created=? WHERE id=(SELECT MAX(id) FROM orders WHERE customer_id=?)", ng(n - 4) + 'T08:00:00', a)  # mỗi lần mua một ngày khác nhau
        t.giao(t.don(a)[1].get('id'))
        ok(f'đơn {n}: {tt}, không chồng lịch', t.tt(a) == tt and len(t.viec(a)) == len(MOC_SAU_BAN) and not t.viec(a, 'khac'), (t.tt(a), len(t.viec(a))))
    tach = t.da_mua(3)
    ok('ba đơn lên cùng ngày là một lần mua, chưa thành Khách mua lại', t.tt(tach) not in ('Khách mua lại', 'Khách trung thành'), t.tt(tach))
    # nhập ngày nhận đã lâu
    b = t.khach()
    ob = t.don(b)[1]['id']
    t.sql("UPDATE orders SET created=? WHERE id=?", ng(-40) + 'T08:00:00', ob)
    t.giao(ob, ngay=ng(-20))
    ok('ghi nhận muộn: mốc cũ gần nhất đưa về hôm nay', [(v['milestone'], v['due']) for v in t.viec(b)] == lich_tre(20), t.viec(b))
    # hủy, hoàn
    c = t.khach()
    oc = t.don(c)[1]['id']
    ok('hủy cần lý do', t.giao(oc, st='Hủy đơn')[0] == 400)
    ok('hủy đơn: có việc hỏi lại', t.giao(oc, st='Hủy đơn', reason='đổi ý')[0] == 200 and t.tt(c) == 'Hủy đơn' and [v['kind'] for v in t.viec(c)] == ['goi'])
    g = t.da_mua(1)
    g1 = t.xem(g)['don'][0]['id']
    t.ghi(g, 'Đã nói chuyện', task_id=t.viec(g)[0]['id'])
    g2 = t.don(g)[1]['id']
    t.giao(g2)
    t.giao(g2, st='Hoàn hàng', reason='lỗi vỏ')
    ok('hoàn đơn 2: chăm tiếp đơn 1, không lặp mốc đã làm', t.tt(g) == 'Đang CSKH' and {v['order_id'] for v in t.viec(g)} == {g1} and [v['milestone'] for v in t.viec(g)] == MOC_SAU_BAN[1:], t.viec(g))
    ok('không xóa khách có đơn', ql.post('khach/xoa', id=a)[0] == 400)
    # giảm giá
    ql.post('cai_dat/luu', giam_toi_da_sale=20000)
    h = t.khach()
    ok('giảm trong mức', t.don(h, discount=20000)[0] == 200)
    ok('tách đơn để giảm thêm: chặn', t.don(h, discount=20000, them_don=True)[0] == 400)
    ok('xin giảm cần lý do', s1.post('giam/xin', customer_id=h, discount=50000)[0] == 400)
    p = s1.post('giam/xin', customer_id=h, discount=50000, ly_do='khách mua nhiều')[1]['id']
    ok('quản lý thấy phiếu', [g['id'] for g in ql.get('viec/hom_nay')[1]['xin_giam']] == [p] and t.don(h, discount=50000, them_don=True)[0] == 400)
    ql.post('giam/duyet', id=p, ok=True)
    st, d = t.don(h, discount=50000, them_don=True)
    ok('duyệt rồi thì được giảm, đơn vẫn của sale', st == 200 and t.xem(h)['don'][0]['user_id'] == t.id1 and t.xem(h)['don'][0]['duyet_boi'], d)
    ok('phiếu chỉ dùng một lần', t.don(h, discount=50000, them_don=True)[0] == 400)
    # giá theo cài đặt
    ok('đổi giá thì tự bỏ duyệt', ql.post('san_pham/luu', ma='goi', gia=300000)[1]['gia_duyet'] == 0)
    ql.post('san_pham/luu', ma='goi', duyet=False)  # bỏ cả dấu duyệt của giá cũ: nếu không, trong lúc chờ sale vẫn bán theo giá cũ (nhóm tu_duyet kiểm)
    k = t.khach()
    ok('giá chưa duyệt: sale chưa lên đơn', t.don(k)[0] == 400)
    ql.post('san_pham/duyet', ds=[dict(ma='goi', gia=300000)])
    t.don(k, m=ql)
    ok('đơn theo giá mới, tính cho sale phụ trách', t.xem(k)['don'][0]['total'] == 949000 and t.xem(k)['don'][0]['user_id'] == t.id1)
    # sự cố
    e = t.da_mua(1)
    sc = dict(customer_id=e, product='Xịt dưỡng', occurred=ng(0), severity='Vừa', description='ngứa')
    ok('báo kích ứng: dừng lịch, chặn bán', s1.post('su_co/tao', **sc)[0] == 200 and t.tt(e) == 'Khiếu nại' and {v['status'] for v in t.viec(e, 'cskh')} == {'tam_dung'} and t.don(e)[0] == 400)
    ok('một sự cố mỗi lần', s1.post('su_co/tao', **sc)[0] == 400)
    ok('vẫn ghi được cuộc gọi hỏi thăm', t.ghi(e, 'Đã nói chuyện', note='đỡ ngứa')[0] == 200 and t.tt(e) == 'Khiếu nại')
    t.sql('UPDATE tasks SET due=date(due,?) WHERE customer_id=? AND kind=?', '-16 day', e, 'cskh')
    ql.post('su_co/xong', id=t.xem(e)['su_co'][0]['id'], resolution='đã ổn')
    ok('xong sự cố: mốc lỡ gần nhất về hôm nay', t.tt(e) == 'Giao hàng thành công' and [(v['milestone'], v['due'], v['status']) for v in t.viec(e)][:2] == [(*v, 'cho') for v in lich_tre(16)[:2]], (t.tt(e), t.viec(e)))
    f = t.khach()
    of = t.don(f)[1]['id']
    s1.post('su_co/tao', **{**sc, 'customer_id': f})
    t.giao(of)
    ql.post('su_co/xong', id=t.xem(f)['su_co'][0]['id'], resolution='ổn')
    ok('giao xong giữa lúc có sự cố', t.tt(f) in ('Đang CSKH', 'Giao hàng thành công') and {v['status'] for v in t.viec(f)} == {'cho'} and len(t.viec(f)) == len(MOC_SAU_BAN), (t.tt(f), t.viec(f)))
    # từ chối khi đang giao
    r = t.khach()
    o_r = t.don(r)[1]['id']
    t.ghi(r, 'Từ chối liên hệ', lost_reason='Khác')
    ok('từ chối vẫn giao nốt đơn, không chăm', [v['kind'] for v in t.viec(r)] == ['giao'] and t.giao(o_r)[0] == 200 and t.viec(r) == [])
    ql.post('khach/trang_thai', id=r, status='Đã liên hệ', ly_do='khách nhắn lại')
    ok('mở lại: chăm theo đơn đã nhận', len(t.viec(r, 'cskh')) == len(MOC_SAU_BAN) and t.tt(r) == 'Đang CSKH', (t.tt(r), t.viec(r)))


def so_lieu(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    a, b = t.da_mua(2, source='TikTok', campaign='C1'), t.khach(source='Zalo')
    t.ghi(b, 'Không nhu cầu', lost_reason='Giá cao')
    c = t.khach()
    o1, o2 = t.don(c)[1]['id'], None
    t.giao(o1)
    t.giao(o1, st='Hoàn hàng', reason='lỗi')
    d = ql.get('bao_cao', tu=ng(0), den=ng(0))[1]
    tg = d['tong']
    ok('doanh thu không gồm hoàn hàng', tg['doanh_thu'] == 1938000 and tg['so_don'] == 2 and tg['hoan_huy'] == 1 and tg['hoan_trong_ky'] == 1 and tg['tien_hoan'] == 969000, tg)
    # Hai đơn lên cùng ngày là một lần mua, chưa phải quay lại (A-01, như màn Chăm lại khách hàng), nên cũng chưa có tiền mua lại
    ok('hai đơn cùng ngày chưa phải khách mua lại, chưa có tiền mua lại', (tg['khach_da_mua'], tg['khach_mua_lai'], tg['doanh_thu_mua_lai']) == (1, 0, 0), tg)
    od = t.sql('SELECT MIN(id) FROM orders WHERE customer_id=?', a)[0][0]
    luc = t.sql('SELECT created FROM orders WHERE id=?', od)[0][0]
    t.sql('UPDATE orders SET created=? WHERE id=?', ng(-1) + luc[10:], od)
    lai = ql.get('bao_cao', tu=ng(0), den=ng(0))[1]['tong']
    t.sql('UPDATE orders SET created=? WHERE id=?', luc, od)
    ok('hai đơn khác ngày là khách mua lại, tiền đơn sau là tiền mua lại', (lai['khach_mua_lai'], lai['doanh_thu_mua_lai']) == (1, 969000), lai)
    ok('đã thu tiền', tg['da_nhan_tien'] == 0 and tg['da_giao'] == 1938000, tg)
    ok('theo ngày, nguồn, chiến dịch', d['theo_ngay'] == [dict(ngay=ng(0), data_moi=3, doanh_thu=1938000)] and {n['name']: n['doanh_thu'] for n in d['theo_nguon']}['TikTok'] == 1938000
       and {n['name']: n['doanh_thu'] for n in d['theo_chien_dich']}['C1'] == 1938000, d['theo_ngay'])
    ok('lý do chưa mua', d['ly_do'] == [dict(name='Giá cao', so=1)])
    ds1 = next(s for s in d['theo_sale'] if s['id'] == t.id1)
    ok('năng suất sale', ds1['cuoc_goi'] == 3 and ds1['nghe_may'] == 3 and ds1['gio_phan_hoi'] == 0, ds1)
    b = ql.get('dashboard', tu=ng(0), den=ng(0))[1]
    ok('dashboard khớp báo cáo', b['nay']['tong'] == d['tong'] and b['nay']['theo_sale'] == d['theo_sale'], b['nay']['tong'])
    ok('dashboard: việc tồn khớp màn Đơn', (b['can']['chua_thu'], b['can']['tien_chua_thu']) == tuple(ql.get('don', loc='chua_thu')[1][k] for k in ('tong', 'tien')) and b['can']['don_tre'] == ql.get('don', loc='tre')[1]['tong'])
    ok('dashboard của sale: chỉ số của mình', all(s.get('dashboard', tu=ng(0), den=ng(0), owner=k)[1]['nay']['tong'] == s.get('bao_cao', tu=ng(0), den=ng(0))[1]['tong'] for s, k in ((s1, t.id2), (s2, t.id1))) and s2.get('dashboard', tu=ng(0), den=ng(0))[1]['nay']['tong']['doanh_thu'] == 0)
    ky = lambda a, z: tuple(ql.get('dashboard', tu=a, den=z)[1]['truoc'][k] for k in ('tu', 'den'))
    ok('kỳ so sánh', [ky('2026-12-01', '2026-12-24'), ky('2026-02-01', '2026-02-28'), ky('2026-03-01', '2026-03-30'), ky('2026-10-01', '2026-12-24'), ky('2026-01-01', '2026-02-10'), ky('2026-12-18', '2026-12-24')]
       == [('2026-11-01', '2026-11-24'), ('2026-01-01', '2026-01-31'), ('2026-02-01', '2026-02-28'), ('2026-07-01', '2026-09-24'), ('2025-10-01', '2025-11-10'), ('2026-12-11', '2026-12-17')])
    ok('sale2 không thấy số người khác', s2.get('bao_cao', tu=ng(0), den=ng(0), owner=t.id1)[1]['tong']['doanh_thu'] == 0)
    # chấm điểm
    td = [m['toi_da'] for m in ql.get('meta')[1]['kich_ban']['cham_diem']]

    def cham(tru, vp='Không', **k):
        p = dict(enumerate(td))
        for i in range(10):
            bot = min(tru, p[i])
            p[i] -= bot
            tru -= bot
        return ql.post('diem/luu', user_id=t.id1, call_date=ng(0), points={str(i): v for i, v in p.items()}, violation=vp, **k)[1]
    for tru, loai in ((0, 'Xuất sắc'), (10, 'Xuất sắc'), (11, 'Tốt'), (15, 'Tốt'), (16, 'Đạt'), (30, 'Đạt'), (31, 'Chưa đạt')):
        ok(f'{100 - tru} điểm: {loai}', cham(tru)['rank'] == loai)
    p = cham(0, 'Có')
    ok('vi phạm: không đạt', p['rank'] == 'Không đạt')
    ok('sửa phiếu', ql.post('diem/luu', id=p['id'], violation='Không', strength='tốt')[1]['rank'] == 'Xuất sắc' and next(s for s in ql.get('diem')[1]['ds'] if s['id'] == p['id'])['strength'] == 'tốt')
    ok('chưa đủ thì chưa xếp, quá điểm thì chặn', ql.post('diem/luu', user_id=t.id1, call_date=ng(0), points={'0': 5}, violation='Không')[1]['rank'] == 'Chưa chấm đủ'
       and ql.post('diem/luu', user_id=t.id1, call_date=ng(0), points={'0': 6})[0] == 400)
    ok('sale có phiếu mới', s1.get('viec/dem')[1]['diem_moi'] == 8)
    ok('sale chỉ thấy phiếu đã chấm xong của mình', len(s1.get('diem')[1]['ds']) == 8 and s2.get('diem', user_id=t.id1)[1]['ds'] == [] and s1.get('viec/dem')[1]['diem_moi'] == 0)
    d = ql.get('diem', tu=ng(0), den=ng(0), trang=1)[1]
    ok('đếm theo xếp loại cộng lại đủ phiếu trong kỳ', sum(d['xep_loai'].values()) == d['tong'] == 9 and d['xep_loai']['Chưa chấm đủ'] == 1, d['xep_loai'])
    for loai, n in d['xep_loai'].items():
        l = ql.get('diem', tu=ng(0), den=ng(0), trang=1, loai=loai)[1]
        ok(f'lọc phiếu {loai}', l['tong'] == n == len(l['ds']) and {x['rank'] for x in l['ds']} == {loai} and l['xep_loai'] == d['xep_loai'] and l['chung'] == d['chung'], l['tong'])
    ok('xếp loại lạ báo lỗi, sale không thấy phiếu chấm dở', ql.get('diem', trang=1, loai='x')[0] == 400 and s1.get('diem', trang=1, loai='Chưa chấm đủ')[1]['tong'] == 0)
    ok('xóa phiếu', ql.post('diem/xoa', id=p['id'])[0] == 200 and p['id'] not in [s['id'] for s in ql.get('diem')[1]['ds']])
    # nhập
    def xem(txt, ten='a.csv'):
        return ql.goi('POST', '/api/nhap/xem?ten=' + ten, raw=txt.encode('utf-8-sig') if isinstance(txt, str) else txt)
    t.ghi(t.khach(phone='0922222222'), 'Từ chối liên hệ', lost_reason='Khác')
    tep = ('Họ tên,SĐT,Nguồn,Trạng thái,Ngày nhận hàng,Sản phẩm,Tổng tiền,Cột lạ\nBình,912000111,TikTok,,,,,x\nTrùng,0900000001,Zalo,,,,,\nSai,12,Zalo,,,,,\nBình 2,0912000111,Zalo,,,,,\n'
           f'Cũ,01651234567,Zalo,,{ng(-10)},Bộ gội xả,640.000,\nGhét,0912000113,Zalo,Từ chối liên hệ,,,,\nMới,0912000114,Zalo,,,,,\nChặn,0922222222,Zalo,,,,,\n')
    st, d = xem(tep)
    ok('xem trước tệp', st == 200 and d['dem'] == {'moi': 4, 'trung': 3, 'loi': 1} and d['bo_cot'] == ['Cột lạ'], d.get('dem'))
    st, d = ql.post('nhap/luu', dong=d['dong'], chia_deu=[t.id2], source='', moi_ngay=1)
    ok('nhập', st == 200 and d['so'] == 4, d)
    cu = ql.get('khach', q='0351234567')[1]['ds'][0]
    ok('khách cũ: đổi đầu số, vào lịch chăm sóc', cu['status'] == 'Đang CSKH' and [v['milestone'] for v in t.viec(cu['id'])] == MOC_CU, cu)
    ok('đơn cũ không tính doanh thu', ql.get('bao_cao', tu=ng(-20), den=ng(0))[1]['tong']['doanh_thu'] == 1938000)
    ghet = ql.get('khach', q='0912000113')[1]['ds'][0]
    ok('khách từ chối trong tệp: không gọi', ghet['dnc'] and t.viec(ghet['id']) == [])
    for i in (0, 1):   # hai tệp nhập cùng ngày
        ql.post('nhap/luu', dong=[dict(name='Rải', phone=f'09120020{i}{j}') for j in range(3)], chia_deu=[t.id1], source='', moi_ngay=2)
    hen = [t.viec(ql.get('khach', q=f'09120020{i}{j}')[1]['ds'][0]['id'])[0]['due'] for i in (0, 1) for j in range(3)]
    ok('nhập hai tệp không dồn lịch', all(hen.count(n) <= 2 for n in hen), hen)
    ok('rải lịch gọi', sorted(t.viec(ql.get('khach', q=q)[1]['ds'][0]['id'])[0]['due'] for q in ('0912000111', '0912000114')) != [ng(0), ng(0)])
    ok('tệp hỏng', xem(b'khong phai excel', 'a.xlsx')[0] == 400)
    # xuất rồi nhập lại
    t.khach(name='=1+1', phone='0933333333')
    st, f = ql.get('xuat/khach')
    ok('xuất xlsx, công thức chỉ là chữ', st == 200 and f[:2] == b'PK' and b'<f>' not in zipfile.ZipFile(io.BytesIO(f)).read('xl/worksheets/sheet1.xml'))
    st, d = xem(f, 'x.xlsx')
    ok('nhập lại tệp vừa xuất: nhận đủ, đều trùng', st == 200 and d['dem']['moi'] == 0 and d['dem']['loi'] == 0 and d['dem']['trung'] == ql.get('khach')[1]['tong'], d.get('dem', d))
    # màn đọc, dữ liệu mẫu
    for p, q in (('bang', {}), ('viec', {}), ('viec/dem', {}), ('viec/hom_nay', {}), ('viec/thang', {'thang': ng(0)[:7]}), ('don', {}), ('don', {'loc': 'tre'}), ('su_co', {}), ('sao_luu', {}), ('nhat_ky', {})):
        ok('đọc ' + p, ql.get(p, **q)[0] == 200)
    ok('bảng đủ 19 cột', len(ql.get('bang')[1]['cot']) == 19)
    truoc, phieu = ql.get('khach')[1]['tong'], len(ql.get('diem')[1]['ds'])
    if CO_MAU:
        chan = ql.post('mau/tao')[0]
        ok('đã có khách thật thì không tạo mẫu lẫn vào', chan == 409 and ql.get('khach')[1]['tong'] == truoc, chan)
        t.sql('UPDATE customers SET mau=9 WHERE mau=0')  # giấu khách thật một lát để dựng cảnh kho cũ đã lẫn mẫu: xóa mẫu ở dưới phải chừa đúng khách thật
        tao = ql.post('mau/tao')
        t.sql('UPDATE customers SET mau=0 WHERE mau=9')
        ok('tạo mẫu', tao[0] == 200 and ql.get('khach')[1]['tong'] > truoc + 30 and ql.get('bao_cao')[1]['co_mau'], tao)
    if CO_MAU:
        ok('khách mẫu còn chăm đều có việc, trừ hai khách cố ý bỏ lịch', ql.get('viec/hom_nay')[1]['chua_lich'] == t.sql("SELECT COUNT(*) FROM customers c WHERE mau=0 AND dnc=0 AND status NOT IN('Sai số','Không nhu cầu') AND NOT EXISTS(SELECT 1 FROM tasks WHERE customer_id=c.id AND status IN('cho','tam_dung'))")[0][0] + 2)
    if CO_MAU:
        ok('mẫu đủ mọi trạng thái', t.sql("SELECT COUNT(DISTINCT status) FROM customers WHERE mau=1")[0][0] == len(PIPELINE + NGOAI_LE))
    sai = t.sql("""SELECT c.id,c.status FROM customers c WHERE mau=1 AND (
        (status='Đến kỳ Resale' AND NOT EXISTS(SELECT 1 FROM tasks WHERE customer_id=c.id AND milestone=45 AND status='cho'))
        OR (status IN('Hủy đơn','Hoàn hàng') AND EXISTS(SELECT 1 FROM orders WHERE customer_id=c.id AND status='Giao thành công'))
        OR (status IN('Đã chốt đơn','Đang giao hàng')) <> EXISTS(SELECT 1 FROM orders WHERE customer_id=c.id AND status IN('Chờ giao','Đang giao')))""")
    ok('trạng thái khách mẫu khớp đơn và lịch', not sai, sai[:5])
    ok('khách mẫu từ chối: hết việc, số bị chặn', t.sql("""SELECT COUNT(*) FROM customers c WHERE mau=1 AND dnc=1 AND (phone NOT IN(SELECT phone FROM chan_so)
        OR EXISTS(SELECT 1 FROM tasks WHERE customer_id=c.id AND status IN('cho','tam_dung')))""")[0][0] == 0)
    ok('mẫu không ghi gì ở tương lai', max(t.sql("SELECT MAX(created) FROM activities")[0][0], t.sql("SELECT MAX(done_at) FROM tasks")[0][0], t.sql("SELECT MAX(created) FROM orders")[0][0])[:10] <= ng(0))
    if CO_MAU:  # một khách mẫu được đổi sang số thật: giữ lại, nhưng lịch sử bịa không được thành số thật
        k = t.sql("SELECT c.id FROM customers c WHERE mau=1 AND EXISTS(SELECT 1 FROM orders WHERE customer_id=c.id AND status='Giao thành công') AND dnc=0 LIMIT 1")[0][0]
        time.sleep(1.1)
        st = ql.post('khach/luu', id=k, name='Khách nhập đè', phone='0912000777')[0]
        cho = ql.post('mau/xoa')[0]
        con = t.sql("SELECT c.mau,c.status,c.created>=date('now','localtime'),(SELECT COUNT(*) FROM orders WHERE customer_id=c.id),(SELECT COUNT(*) FROM activities WHERE customer_id=c.id AND type='lien_he'),(SELECT COUNT(*) FROM tasks WHERE customer_id=c.id AND status='cho'),(SELECT COUNT(*) FROM activities WHERE customer_id=c.id AND content LIKE 'Đổi số%') FROM customers c WHERE id=?", k)
        ok('khách mẫu đổi sang số thật: còn khách, hết đơn và lượt gọi bịa, có một việc gọi, dòng đổi số còn', (st, cho, con) == (200, 200, [(0, 'Data mới', 1, 0, 0, 1, 1)]), (st, cho, con))
        t.sql('DELETE FROM customers WHERE id=?', k), t.sql('DELETE FROM activities WHERE customer_id=?', k), t.sql('DELETE FROM tasks WHERE customer_id=?', k), t.sql('DELETE FROM nhat_ky WHERE customer_id=?', k)
    ok('xóa mẫu không đụng dữ liệu thật', ql.post('mau/xoa')[0] == 200 and ql.get('khach')[1]['tong'] == truoc and len(ql.get('diem')[1]['ds']) == phieu)
    ok('xóa mẫu: hết phiếu giảm, nhật ký, số chặn', t.sql("""SELECT (SELECT COUNT(*) FROM xin_giam WHERE customer_id NOT IN(SELECT id FROM customers))
        + (SELECT COUNT(*) FROM nhat_ky WHERE customer_id NOT IN(SELECT id FROM customers)) + (SELECT COUNT(*) FROM chan_so WHERE phone LIKE '000000%')""")[0][0] == 0)
    sot = t.sql("""SELECT (SELECT COUNT(*) FROM scores WHERE mau=1), (SELECT COUNT(*) FROM tasks WHERE customer_id NOT IN(SELECT id FROM customers)),
        (SELECT COUNT(*) FROM orders WHERE customer_id NOT IN(SELECT id FROM customers)), (SELECT COUNT(*) FROM scores WHERE user_id NOT IN(SELECT id FROM users))""")[0]
    ok('xóa mẫu không sót', not any(sot), sot)


def he_thong(t):
    ok, ql = t.ok, t.ql
    kb = ql.get('meta')[1]['kich_ban']
    with open(os.path.join(os.environ['CRM_DU_AN'], 'kich_ban.json'), encoding='utf-8') as f:
        khai = json.load(f)
    ok('kịch bản đủ', all(len(kb[k]) == len(khai[k]) for k in ('nhanh', 'tu_choi', 'chot')) and len(kb['cham_diem']) == 10)
    # Màn nào cũng phải có chỗ trong bảng thứ tự menu, để màn mới không rơi bừa xuống cuối nhóm
    goc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tep = [*glob.glob(os.path.join(goc, 'loi/web/js/*.js')), *glob.glob(os.path.join(goc, 'du_an/*/web/js/*.js'))]
    chu = {p: open(p, encoding='utf-8').read() for p in tep}
    bang = re.search(r'const NHOM_MAN = \[(.*?)\n\];', next(s for p, s in chu.items() if p.endswith('khoi-dong.js')), re.S).group(1)
    co = re.findall(r"'([a-z0-9-]+)'", bang)
    man = {m for s in chu.values() for m in re.findall(r"App\.page\('([a-z0-9-]+)'(?!, \{\s*ngoaiMenu: true)", s)}  # ngoaiMenu: màn mở từ màn khác, cố ý không lên menu
    ok('mọi màn có chỗ trong bảng thứ tự menu, không lặp', len(man) > 15 and man <= set(co) and len(co) == len(set(co)), man - set(co))
    for dau in ({'Content-Length': '-5'}, {'Content-Length': 'abc'}):
        c = http.client.HTTPConnection('127.0.0.1', t.port, timeout=10)
        c.putrequest('POST', '/api/khach/luu')
        for k, v in {'X-CRM': '1', 'Cookie': ql.ck, **dau}.items():
            c.putheader(k, v)
        c.endheaders()
        ok('độ dài sai không treo máy chủ', c.getresponse().status == 400)
        c.close()
    ok('JSON lồng quá sâu', ql.goi('POST', '/api/khach/luu', raw=b'[' * 100000)[0] == 400)
    ok('JSON hỏng', ql.goi('POST', '/api/khach/luu', raw=b'{x')[0] == 400)
    c = http.client.HTTPConnection('127.0.0.1', t.port, timeout=10)
    c.request('GET', '/')
    r = c.getresponse()
    r.read()
    the = r.getheader('ETag')
    c.request('GET', '/', headers={'If-None-Match': the})
    r2 = c.getresponse()
    r2.read()
    c.request('GET', '/')
    ok('tệp tĩnh không tải lại khi chưa đổi', r.status == 200 and r2.status == 304 and c.getresponse().status == 200)
    c.close()
    # nhiều máy ghi cùng lúc
    with ThreadPoolExecutor(8) as ex:
        kq = list(ex.map(lambda i: May.post(_nhu(t.s1), 'khach/luu', name=f'Cùng lúc {i}', phone=f'09881{i:05d}')[0], range(40)))
    ok('40 lần thêm cùng lúc', kq == [200] * 40 and t.s1.get('khach')[1]['tong'] == 40, kq)
    with ThreadPoolExecutor(6) as ex:
        kq = list(ex.map(lambda i: _nhu(t.s1).post('khach/luu', name='Trùng', phone='0977777777')[0], range(6)))
    ok('cùng một số gửi 6 lần chỉ thêm một', kq.count(200) == 1, kq)
    # sao lưu, nâng cấp, khôi phục
    st, d = ql.post('sao_luu/ngay')
    ok('sao lưu ngay', st == 200 and d['gan_nhat'] and not d['loi'], d)
    ban = [f for f in os.listdir(d['thu_muc']) if f.startswith('crm-')][0]
    ban = os.path.join(d['thu_muc'], ban)
    # dau.json là dấu của dữ liệu lúc sao (sao_luu._ghi_dau), không phải tệp sót
    ok('bản sao nén ngay, không sót tệp phụ', ban.endswith('.db.xz') and all(f.endswith('.db.xz') for f in os.listdir(d['thu_muc']) if f != 'dau.json'), os.listdir(d['thu_muc']))
    with lzma.open(ban) as a, open(os.path.join(t.tmp.name, 'mo.db'), 'wb') as b:
        shutil.copyfileobj(a, b)
    with contextlib.closing(sqlite3.connect(os.path.join(t.tmp.name, 'mo.db'))) as c:
        ok('bản sao đủ khách', c.execute('SELECT COUNT(*) FROM customers').fetchone()[0] == 41)
    kp = [sys.executable, os.path.join(ROOT, 'khoi_phuc.py'), ban]
    env = {**os.environ, 'CRM_DU_AN': DU_AN, 'CRM_DB': t.db_path, 'CRM_PORT': str(t.port), 'PYTHONUTF8': '1'}
    ok('không khôi phục khi đang mở', subprocess.run(kp, env=env, capture_output=True).returncode != 0)
    t.sv.terminate()
    t.sv.wait()
    t.sql('DELETE FROM customers')
    ok('khôi phục', subprocess.run(kp, env=env, capture_output=True).returncode == 0 and t.sql('SELECT COUNT(*) FROM customers')[0][0] == 41)
    t.sql('DROP INDEX o_khach2'); t.sql('DROP INDEX o_thu')  # chỉ mục mới, bản cũ chưa có
    t.sql('ALTER TABLE orders DROP COLUMN cu')
    t.sql('ALTER TABLE customers DROP COLUMN gioi_thieu')
    ma = ("import sys; sys.path.insert(0, sys.argv[1]); from crm import core; c = core.db(); "
          "print(c.execute('SELECT COUNT(*), MAX(gioi_thieu) FROM customers').fetchone()[0], core._cot_thieu(c))")
    r = subprocess.run([sys.executable, '-c', ma, ROOT], env=env, capture_output=True, text=True, encoding='utf-8')
    ok('dữ liệu bản cũ tự nâng cấp, có sao lưu trước', r.stdout.strip() == '41 []' and any(f.startswith('truoc-nang-cap') for f in os.listdir(d['thu_muc'])), r.stdout + r.stderr[-300:])


def tinh_huong(t):
    """Các chuỗi thao tác hiếm từng gây lệch lịch hoặc trạng thái."""
    ok, ql, s1 = t.ok, t.ql, t.s1
    SC = dict(product='Xịt', occurred=ng(0), severity='Vừa', description='ngứa')
    def ten(c):
        return sorted(v['title'] for v in t.xem(c)['viec'] if v['status'] == 'cho')

    a = t.khach(phone='0911000001')
    t.ghi(a, 'Từ chối liên hệ', lost_reason='Khác')
    ql.post('khach/luu', id=a, phone='0911000002')
    ql.post('khach/xoa', id=a)
    ok('từ chối rồi đổi số: số mới cũng bị chặn', s1.post('khach/luu', name='X', phone='0911000002')[0] == 400)

    if CO_VIEM:
        a = t.khach()
        t.ghi(a, 'Đã nói chuyện', status='Đang Follow')
        s1.post('su_co/tao', customer_id=a, **SC)
        s1.post('khach/luu', id=a, hair=['viem'])
        ql.post('su_co/xong', id=t.xem(a)['su_co'][0]['id'], resolution='ổn')
        ok('viêm trong lúc có sự cố: chỉ còn việc hỏi khám', ten(a) == ['Hỏi kết quả khám da liễu'], ten(a))
        s1.post('khach/trang_thai', id=a, status='Đã khai thác nhu cầu')
        s1.post('khach/luu', id=a, scalp_ok=True)
        ok('da đầu ổn: bỏ việc hỏi khám, vẫn có việc', ten(a) and 'Hỏi kết quả khám da liễu' not in ten(a), ten(a))

    a = t.khach()
    o = t.don(a)[1]['id']
    t.giao(o, st='Hủy đơn', reason='x')
    t.ghi(a, 'Đã nói chuyện', status='Đang Follow')
    ql.post('don/lui', id=o, ly_do='nhầm')
    ok('lùi đơn hủy: chỉ còn việc giao', [v['kind'] for v in t.xem(a)['viec'] if v['status'] == 'cho'] == ['giao'], ten(a))
    ok('mã gửi của khách khác', t.don(t.khach(), ma_gui='mg1')[0] == 200 and t.don(t.khach(), ma_gui='mg1')[0] == 409)

    a = t.khach()
    t.ghi(a, 'Sai số')
    t.ghi(a, 'Đã gửi tin nhắn', next_due=ng(2))
    ok('sai số mà có hẹn: chăm tiếp', t.xem(a)['khach']['status'] == 'Đã liên hệ' and len(ten(a)) == 1)
    ok('dừng chăm không đi cùng lịch hẹn', t.ghi(a, 'Đã gửi tin nhắn', status='Sai số', next_due=ng(2))[0] == 400)
    a = t.da_mua(1)
    t.ghi(a, 'Sai số')
    ql.post('don/sua', id=t.xem(a)['don'][0]['id'], delivered=ng(0))
    ok('khách dừng chăm không mọc lịch', not ten(a), ten(a))
    t.ghi(a, 'Không nghe máy')
    ok('khách đã mua không rơi về Không nghe máy', t.xem(a)['khach']['status'] == 'Đang CSKH' and t.viec(a, 'cskh'))

    a = t.khach()
    s1.post('khach/luu', id=a, runout=ng(20))
    s1.post('viec/huy', id=t.viec(a, 'goi')[0]['id'])
    s1.post('khach/luu', id=a, runout='')
    ok('xóa ngày hết hàng: khách vẫn có việc', len(ten(a)) == 1, ten(a))
    s1.post('giam/xin', customer_id=a, discount=50000, ly_do='x')
    t.ghi(a, 'Từ chối liên hệ', lost_reason='Khác')
    ok('từ chối thì phiếu xin giảm tự hủy', not ql.get('viec/hom_nay')[1]['xin_giam'])
    ok('ngày vô lý báo lỗi rõ', s1.post('khach/luu', id=t.khach(), runout='0001-01-02')[0] == 400 and ql.get('don', den='9999-12-31')[0] == 400)
    ok('tiền quá lớn không hỏng lần nhập', ql.post('nhap/luu', dong=[dict(phone='0912999111', name='A', delivered=ng(-3), tien='9' * 25)])[0] == 200)

    for _ in range(4):
        t.khach()
    d, het = s1.get('viec/hom_nay', lay=2)[1], s1.get('viec/hom_nay')[1]
    ok('danh sách cắt bớt, số đếm vẫn đủ', len(d['hom_nay']) == 2 and d['so'] == het['so'] and sum(het['so']['hom_nay'].values()) == len(het['hom_nay']) > 2)
    ok('lọc loại việc không đổi số đếm', s1.get('viec/hom_nay', kind='giao')[1]['so'] == het['so'])


def _cham_lai_hen(t, troi, noi, dau, cua_don):
    """Tới hạn, đúng hẹn, còn có thể ra đơn: so mức tăng của nhóm A trước và sau mỗi việc. Dọn khách của mình khi xong."""
    ok, ql, khach = t.ok, t.ql, []

    def so(c):
        """Chênh lệch của nhóm A khi có và không có khách c."""
        def doc():
            a = ql.get('cham_lai', tu=ng(-130), den=ng(0))[1]['tong']['A']
            return [a[x] for x in ('den_han', 'da_cham_han', 'viec', 'dung_hen', 'chua_du')]
        co = doc()
        t.sql("UPDATE tasks SET kind='x'||kind WHERE customer_id=?", c)
        t.sql("UPDATE activities SET type='x'||type WHERE customer_id=?", c)
        khong = doc()
        t.sql("UPDATE tasks SET kind=substr(kind,2) WHERE customer_id=?", c)
        t.sql("UPDATE activities SET type=substr(type,2) WHERE customer_id=?", c)
        return [x - y for x, y in zip(co, khong)]

    def theo(n):
        """Khách đang theo, mốc ngày 1 đã quá hạn n ngày."""
        c = t.khach()
        khach.append(c)
        noi(c, status='Đang Follow', lost_reason='Giá cao')
        troi(c, 1 + n)
        return c, t.sql("SELECT id FROM tasks WHERE customer_id=? AND kind='follow' AND milestone=1", c)[0][0]

    c, _ = theo(0)
    noi(c)
    ok('làm đúng ngày là đúng hẹn, còn có thể ra đơn', so(c) == [1, 1, 1, 1, 1], so(c))
    c, v = theo(1)
    ok('quá hạn chưa làm: tới hạn, chưa chăm', so(c) == [1, 0, 1, 0, 0], so(c))
    ql.post('viec/doi', id=v, due=ng(0))
    noi(c)
    ok('quá hạn mới dời rồi làm vẫn là trễ', so(c) == [1, 1, 1, 0, 1], so(c))
    c, v = theo(1)
    noi(c, kq='Không nghe máy')
    ok('chỉ gọi nhỡ thì chưa tính là còn có thể ra đơn', so(c)[4] == 0, so(c))
    c, v = theo(1)
    ql.post('viec/huy', id=v)
    ok('hủy việc quá hạn không làm mất lần trễ', so(c)[:4] == [1, 0, 1, 0], so(c))
    # hai việc xong trong cùng ngày, việc sau xong nhờ chốt đơn
    c, _ = theo(0)
    ql.post('viec/them', customer_id=c, title='Gọi thêm', due=ng(0))
    noi(c)
    d1 = t.don(c)[1]['id']
    nhom = [r[0] for r in t.sql("SELECT nhom FROM tasks WHERE customer_id=? AND status='xong' ORDER BY id", c)]
    ok('đã nói chuyện trong ngày rồi chốt: mọi việc đều có nhóm', None not in nhom and '' not in nhom and cua_don(d1)[0] == 'A', nhom)
    d2 = t.don(c, them_don=True)[1]['id']
    t.giao(d1, st='Hủy đơn', reason='đổi loại')
    ok('hủy đơn cũ thì đơn thay thế nhận lần chăm', cua_don(d2) == ('A', 0), cua_don(d2))
    for c in khach:
        for b in ('tasks', 'activities', 'orders'):
            t.sql(f'DELETE FROM {b} WHERE customer_id=?', c)
        t.sql('DELETE FROM customers WHERE id=?', c)


def cham_lai(t):
    """Đánh dấu nhóm, đợt, đơn thuộc lần chăm nào, và báo cáo Hiệu quả chăm lại."""
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    COT = {'activities': ('created',), 'tasks': ('created', 'due', 'done_at'), 'orders': ('created', 'eta', 'delivered', 'closed_at')}

    def troi(c, n):
        """Như thể n ngày đã trôi qua với khách này."""
        for b, cot in COT.items():
            for k in cot:
                t.sql(f"UPDATE {b} SET {k}=date(substr({k},1,10),?)||substr({k},11) WHERE customer_id=? AND {k}<>''", f'-{n} day', c)

    def bo_lich(c):
        t.sql("UPDATE tasks SET status='huy' WHERE customer_id=? AND status='cho'", c)

    def noi(c, n=0, kq='Đã nói chuyện', **k):
        troi(c, n)
        st, d = t.ghi(c, kq, **k)
        if st != 200:
            ok('ghi kết quả', False, d)

    def dau(c, cot='nhom,dot,nghi'):
        return t.sql(f"SELECT {cot} FROM activities WHERE customer_id=? AND type='lien_he' ORDER BY created,id", c)

    def cua_don(oid):
        """(nhóm, số ngày từ lần chăm tới lúc lên đơn) hoặc None nếu khách tự đặt."""
        r = t.sql('SELECT a.nhom,julianday(substr(o.created,1,10))-julianday(substr(a.created,1,10)) FROM orders o JOIN activities a ON a.id=o.cham_id WHERE o.id=?', oid)
        return r[0] if r else None

    # chuỗi mới, đang theo, nguội đợt 2, đợt 3
    k = t.khach(source='TikTok')
    noi(k, kq='Không nghe máy')
    for n in (0, 5, 29, 30, 3, 45):
        noi(k, n)
    ok('mới, đang theo tới 29 ngày, đủ 30 ngày là nguội đợt 2, rồi đợt 3', dau(k) == [('M', 0, None)] * 2 + [('A', 1, None)] * 2 + [('B', 2, 30)] * 2 + [('B', 3, 45)], dau(k))
    ls = [(a['nhom'], a['dot']) for a in t.xem(k)['lich_su'] if a['type'] == 'lien_he']
    ok('hồ sơ trả nhóm và đợt, mới nhất trước', ls == [('B', 3), ('B', 2), ('B', 2), ('A', 1), ('A', 1), ('M', 0), ('M', 0)], ls)
    m = t.khach()
    noi(m, kq='Không nghe máy')
    noi(m, 30)
    ok('gọi nhỡ rồi bỏ 30 ngày cũng là data nguội', dau(m) == [('M', 0, None), ('B', 2, 30)], dau(m))
    # khách cũ
    c = t.da_mua(1, source='Zalo')
    m1, m2 = MOC_CU[:2]
    noi(c)
    noi(c, m1)
    troi(c, m2 - m1)
    c2 = t.don(c)[1]['id']
    t.giao(c2)
    noi(c, m1)
    ok('khách cũ: mốc 0 không tính, đợt theo số đơn đã nhận', dau(c, 'nhom,dot,moc') == [('M', 0, None), ('', 0, 0), ('C', 1, m1), ('C', 1, m2), ('C', 2, m1)], dau(c, 'nhom,dot,moc'))
    ok('đơn mua lại thuộc lần chăm mốc 15', cua_don(c2) == ('C', 0), cua_don(c2))
    # đang theo, có đơn đang giao
    f = t.khach(s2, source='TikTok')
    noi(f, m=s2, status='Đang Follow', lost_reason='Giá cao')
    troi(f, 1)
    fo = t.don(f, m=s2)[1]['id']
    t.giao(fo, m=s2, st='Đang giao')
    noi(f, m=s2)
    ok('chốt ở mốc 1; gọi khi đơn đang đi không tính', dau(f, 'nhom,moc') == [('M', None), ('A', 1), ('', None)] and cua_don(fo) == ('A', 0), dau(f, 'nhom,moc'))
    # nguội rồi chốt, một đơn giao xong, một đơn hủy
    g, h = t.khach(s2), t.khach()
    noi(g, m=s2)
    troi(g, 40)
    t.giao(t.don(g, m=s2)[1]['id'], m=s2)
    noi(h)
    troi(h, 60)
    t.giao(t.don(h)[1]['id'], st='Hủy đơn', reason='đổi ý')
    ok('chốt ngay lúc chăm lại khách nguội', dau(g) == [('M', 0, None), ('B', 2, 40)] and dau(h) == [('M', 0, None), ('B', 2, 60)], (dau(g), dau(h)))
    # khách tự lên đơn sau lần nói chuyện n ngày, không có việc tới hạn
    for n, dung in ((15, ('M', 15)), (16, None)):
        p = t.khach()
        noi(p)
        bo_lich(p)
        troi(p, n)
        po = t.don(p)[1]['id']
        ok(f'đơn sau {n} ngày: {"tính" if dung else "không tính"} cho lần chăm', cua_don(po) == dung and dau(p)[-1][0] == '', (cua_don(po), dau(p)))
    q = t.khach()
    noi(q)
    noi(q, 2, 'Không nghe máy')
    troi(q, 1)
    bo_lich(q)
    qo = t.don(q)[1]['id']
    ok('đơn thuộc lần nói chuyện được, không thuộc cuộc gọi nhỡ', cua_don(qo) == ('M', 3), cua_don(qo))
    u = t.khach()
    bo_lich(u)
    uo = t.don(u)[1]['id']
    ok('khách tự đặt: không thành lần chăm', dau(u) == [('', 0, None)] and cua_don(uo) is None, dau(u))
    s = t.khach()
    s1.post('su_co/tao', customer_id=s, product='Xịt', occurred=ng(0), severity='Vừa', description='ngứa')
    noi(s)
    ok('đang có sự cố: không tính', dau(s) == [('', 0, None)], dau(s))
    r = t.khach()
    noi(r)
    noi(r, 3, 'Từ chối liên hệ', lost_reason='Khác')
    _cham_lai_hen(t, troi, noi, dau, cua_don)
    # báo cáo, số đếm tay từ các khách ở trên
    ok('chỉ quản lý xem được', s1.get('cham_lai')[0] == 403 and t.la.get('cham_lai')[0] == 401)
    st, d = ql.get('cham_lai', tu=ng(-130), den=ng(0))
    tg, ct = d['tong'], d['chi_tiet']
    so = {n: tuple(tg[n][x] for x in ('khach', 'noi', 'tu_choi', 'chot', 'lan', 'don', 'don_con', 'giao', 'dang_giao', 'doanh_thu')) for n in 'MABC'}
    ok('tổng từng nhóm', so == {'M': (10, 9, 0, 3, 11, 3, 3, 1, 2, 969000), 'A': (4, 2, 1, 1, 5, 1, 1, 0, 1, 0),
                                'B': (4, 4, 0, 1, 6, 2, 1, 1, 0, 969000), 'C': (1, 1, 0, 1, 3, 1, 1, 1, 0, 969000)}, so)
    ok('đơn tự đặt vào tu_dat', d['tu_dat'] == dict(so=2, tien=1938000), d['tu_dat'])
    tong_don = t.sql("SELECT COUNT(*),SUM(status<>'Hủy đơn') FROM orders")[0]
    ok('đơn các nhóm cộng tự đặt bằng tổng đơn', tuple(sum(v[x] for v in tg.values()) + d['tu_dat']['so'] for x in ('don', 'don_con')) == tong_don == (9, 8), tong_don)
    han = tuple(tg['C'][x] for x in ('den_han', 'da_cham_han', 'viec', 'dung_hen'))
    ok('khách cũ tới hạn: không đếm mốc 0', han == (1, 1, 3, 3), han)
    cong = ('lan', 'don', 'don_con', 'giao', 'dang_giao', 'doanh_thu')
    for b in ('theo_moc', 'theo_nguon', 'theo_nv', 'theo_ly_do', 'theo_tuoi', 'theo_dot'):
        lech = [(n, x) for n in ct if b in ct[n] for x in cong if sum(v[x] for v in ct[n][b]) != tg[n][x]]
        ok(f'bảng {b} cộng lại bằng tổng', not lech and b in ct['B'], lech)
    ok('mốc 0 không có trong bảng', [v['khoa'] for v in ct['C']['theo_moc']] == [*MOC_CU, None])
    ok('đúng dòng: lý do, nhân viên, tuổi data, đợt', {v['name']: v['don'] for v in ct['A']['theo_ly_do']} == {'Giá cao': 1, 'Khác': 0, 'Chưa ghi lý do': 0}
       and {v['name']: v['don'] for v in ct['B']['theo_nv']} == {'sale1': 1, 'sale2': 1}
       and [(v['khoa'], v['khach']) for v in ct['B']['theo_tuoi']] == [(30, 3), (60, 1), (90, 0)]
       and [(v['khoa'], v['lan']) for v in ct['B']['theo_dot']] == [(2, 5), (3, 1)], ct['B'])
    ok('kỳ tính theo ngày chăm, không theo ngày lên đơn', ql.get('cham_lai', tu=ng(-15), den=ng(-15))[1]['tong']['M']['don'] == 1)
    # dò lại từ đầu trên bản sao phải ra đúng dấu đã ghi lúc làm thật
    ban = os.path.join(t.tmp.name, 'ban-sao', 't.db')
    os.makedirs(os.path.dirname(ban))
    t.sql('VACUUM INTO ?', ban)
    ma = ("import sys; sys.path.insert(0, sys.argv[1]); from crm import cham_lai, core; c = core.db(); "
          "c.executescript(\"UPDATE activities SET nhom='',dot=0,nghi=NULL,moc=NULL; UPDATE tasks SET nhom=NULL; UPDATE orders SET cham_id=NULL; "
          "DELETE FROM settings WHERE key='da_danh_dau_cham'\"); cham_lai.nang_cap(c)")
    p = subprocess.run([sys.executable, '-c', ma, ROOT], env={**os.environ, 'CRM_DU_AN': DU_AN, 'CRM_DB': ban, 'PYTHONUTF8': '1'}, capture_output=True, text=True, encoding='utf-8')
    ok('dò lại chạy được', p.returncode == 0, p.stderr[-400:])
    cs = sqlite3.connect(ban)
    for ten, lenh in (('lần liên hệ', 'SELECT id,customer_id,nhom,dot,nghi,moc,content FROM activities ORDER BY id'), ('đơn', 'SELECT id,customer_id,cham_id FROM orders ORDER BY id'),
                      ('việc đã xong', "SELECT id,customer_id,nhom,kind,milestone,result FROM tasks WHERE status='xong' AND kind<>'giao' ORDER BY id")):
        lech = [(a, b) for a, b in zip(t.sql(lenh), cs.execute(lenh).fetchall(), strict=True) if a != b]
        ok(f'dò lại cùng dấu với ghi thật: {ten}', not lech, f'{len(lech)} dòng lệch (ghi thật, dò lại): {lech}')
    cs.close()
    r = ql.get('cham_lai', tu=ng(-130), den=ng(0))[1]
    ok('tiền, đơn theo ngày chăm cộng lại đúng bằng số của nhóm', any(r['theo_ngay'].values()) and all(
        [sum(x[k] for x in r['theo_ngay'][n]) for k in ('don_con', 'doanh_thu')] == [r['tong'][n]['don_con'], r['tong'][n]['doanh_thu']] for n in 'ABCM'), r['theo_ngay'])


def _nhu(m):
    n = May(m.port)
    n.ck = m.ck
    return n


NHOM = {f.__name__: f for f in (quyen, cham_soc, don, so_lieu, he_thong, tinh_huong, cham_lai)}
sys.path.insert(0, ROOT)
for _f in sorted(os.listdir(os.path.join(ROOT, 'kiem'))):  # mỗi tệp kiem/<tên>.py có hàm kiem(t)
    if _f.endswith('.py'):
        NHOM[_f[:-3]] = importlib.import_module('kiem.' + _f[:-3]).kiem
if _KB.get('loai') == 'dich_vu':  # các nhóm còn lại nói về khách, đơn, kho: dự án Dịch vụ không có
    NHOM = {k: f for k, f in NHOM.items() if getattr(f, 'dich_vu', False)}


def chay(ten):
    t = Nhom(ten)
    try:
        with t:
            NHOM[ten](t)
    except Exception as e:
        import traceback
        t.hong.append(f'Dừng giữa chừng: {traceback.format_exc()[-900:]}' if not isinstance(e, KeyboardInterrupt) else 'Đã dừng')
    return t


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    chon = sys.argv[1:] or list(NHOM)
    with ThreadPoolExecutor(7) as ex:
        kq = list(ex.map(chay, chon))
    for t in kq:
        for h in t.hong:
            print(f'  HỎNG [{t.ten}] {h}')
    hong = sum(len(t.hong) for t in kq)
    print(f'Đạt {sum(t.dat for t in kq)}, hỏng {hong}')
    sys.exit(1 if hong else 0)
