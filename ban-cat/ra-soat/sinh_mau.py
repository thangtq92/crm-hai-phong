"""Sinh kho dữ liệu bịa cho bộ thử tấn công, để chạy được ở nơi không có thư mục slide-crm-hai-phong (GitHub, cloud).
  python3 -X utf8 -B ban-cat/ra-soat/sinh_mau.py <thư mục mới>      rồi đặt MAU_THU=<thư mục đó> khi chạy bao_mat.py, tan_cong.py
Mở CRM trống ở 127.0.0.1, tạo tài khoản, khách, đơn qua đúng API người dùng gọi, thêm vận đơn bịa cho Msmile, rồi tắt.
Mật khẩu ngẫu nhiên mỗi lần, chỉ nằm trong thư mục đó."""
import datetime as dt
import http.client
import json
import os
import secrets
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAY = dt.date.today()
NGUOI = (('mau-a', {'an-cung': 'sale'}), ('mau-b', {'an-cung': 'cskh', 'msmile': 'cskh'}), ('mau-c', {'msmile': 'sale'}),
         ('mau-tn', {'an-cung': 'truong_nhom', 'msmile': 'truong_nhom'}), ('mau-gd', {'an-cung': 'giam_doc', 'msmile': 'giam_doc'}))
HO, TEN = ('Nguyễn', 'Trần', 'Lê', 'Phạm', 'Đỗ', 'Vũ'), ('An', 'Bình', 'Chi', 'Dung', 'Giang', 'Hà', 'Lan', 'Mai')


class Goi:
    def __init__(self, cong, ten, mk):
        self.cong, self.ck = cong, ''
        self.ck = self._('POST', '/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk})[1]

    def _(self, m, duong, than=None):
        c = http.client.HTTPConnection('127.0.0.1', self.cong, timeout=60)
        c.request(m, duong, json.dumps(than or {}).encode() if m == 'POST' else None, {'X-CRM': '1', 'Cookie': self.ck})
        r = c.getresponse()
        b, ck = r.read(), '; '.join(v.split(';')[0] for k, v in r.getheaders() if k.lower() == 'set-cookie')
        c.close()
        if r.status != 200:
            raise RuntimeError(f"{duong}: {r.status} {b[:200].decode('utf-8', 'replace')}")
        return json.loads(b), ck

    def g(self, d):
        return self._('GET', d)[0]

    def p(self, d, **b):
        return self._('POST', d, b)[0]


def ngay(n):
    return (NAY + dt.timedelta(days=n)).isoformat()


def cho(f, giay=30):
    het = time.time() + giay
    while True:
        try:
            return f()
        except (OSError, RuntimeError):
            if time.time() > het:
                raise
            time.sleep(.25)


def khach_don(ai, p, n):
    """n khách, nửa đầu có đơn."""
    meta = ai.g(p + 'meta')
    sp = next(x for x in meta['san_pham'] if x['gia'] and x['gia_duyet'])
    for i in range(n):
        sdt = f'09{secrets.randbelow(10**8):08d}'
        k = ai.p(p + 'khach/luu', name=f'{HO[i % 6]} {TEN[i % 8]} (mẫu)', phone=sdt)
        if i < n // 2:
            ai.p(p + 'don/tao', customer_id=k['id'], dong=[{'ma': sp['ma'], 'so_luong': 1 + i % 2}], ship=30000, discount=0, eta=ngay(2), checklist=[True] * len(meta['checklist']), phone=sdt, them_don=True,
                 receiver='Người Nhận', address=f'Số {i + 1} phố Bịa', pay='COD')


def van_don(tep):
    """Đơn và vận đơn bịa của Msmile: vài đơn đang hoàn để thử màn cứu hoàn."""
    c = sqlite3.connect(tep, timeout=20)
    for i in range(1, 31):
        sdt = f'03{secrets.randbelow(10**8):08d}'
        c.execute('INSERT INTO ds_dong(id,dong_so,ngay,ten,sdt,noi_dung,ma,so_luong,dt_gop,doanh_thu,chot) VALUES(?,?,?,?,?,?,?,1,500000,500000,1)', (i, i, ngay(-i // 3), f'Khách bịa {i}', sdt, 'Hàng bịa', 'BD522'))
        c.execute('INSERT INTO van_don(ma_vd,ngay,noi_dung,cod,tt_goc,ds_id,sdt,ten_nhan) VALUES(?,?,?,500000,?,?,?,?)', (f'VDBIA{i:03d}', ngay(-i // 3), f'BD522XAL {sdt}', 'Đang chuyển hoàn' if i % 3 == 0 else 'Giao thành công', i, sdt, f'Khách bịa {i}'))
    c.commit()
    c.close()


def main():
    noi = os.path.abspath(sys.argv[1])
    if os.path.exists(noi) and os.listdir(noi):
        sys.exit('Thư mục phải trống: ' + noi)
    dl, da, mk = os.path.join(noi, 'du-lieu'), os.path.join(noi, 'du_an'), secrets.token_urlsafe(12)
    os.makedirs(os.path.join(dl, 'trung-tam'))
    shutil.copytree(os.path.join(GOC, 'du_an'), da)
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
    mt = {**{k: v for k, v in os.environ.items() if not k.startswith(('HP_', 'CRM_'))}, 'HP_PORT': str(cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': dl, 'HP_DU_AN': da, 'PYTHONUTF8': '1', 'PYTHONDONTWRITEBYTECODE': '1', 'MK': mk}
    subprocess.run([sys.executable, '-X', 'utf8', '-c', "import os\nfrom trung_tam import nen\nnen.khoi_tao()\nnen.chen(nen.db(),'tai_khoan',{'ten':'Quản trị mẫu','ten_dang_nhap':'quantri','mk':nen.bam_mk(os.environ['MK']),'vai_he_thong':'chu','tao':'2026-01-01T00:00:00'})"], cwd=GOC, env=mt, check=True)
    mt.pop('MK')
    with open(os.path.join(noi, 'ra.txt'), 'w', encoding='utf-8') as ra:
        p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', 'chay.py'], cwd=GOC, env=mt, stdout=ra, stderr=ra)
        try:
            chu = cho(lambda: Goi(cong, 'quantri', mk))
            for d in ('an-cung', 'msmile'):  # tài khoản đầu tiên của hệ thống mang mã 1
                cho(lambda d=d: chu.p('/tt/api/nhan-su/du-an', id=1, ma=d, vai_tro='quanly'))
            for d in ('an-cung', 'msmile'):
                cho(lambda d=d: chu.g(f'/{d}/api/me'))
            for ten, vai in NGUOI:
                chu.p('/tt/api/nhan-su/luu', ten='Người ' + ten, ten_dang_nhap=ten + '@thu.vn', mat_khau=mk, vai_he_thong='thanh_vien', du_an=vai)
            for d in ('an-cung', 'msmile'):  # mã bịa riêng, không đụng mã thật của dự án
                chu.p(f'/{d}/api/san_pham/luu', moi=True, ma='MAU-1', ten='Hàng bịa', ngan='Bịa', gia=320000, duyet=True)
            khach_don(Goi(cong, 'mau-a@thu.vn', mk), '/an-cung/api/', 12)
            khach_don(Goi(cong, 'mau-c@thu.vn', mk), '/msmile/api/', 12)
        finally:
            p.send_signal(signal.SIGTERM)
            try:
                p.wait(30)
            except subprocess.TimeoutExpired:
                p.kill()
    c = sqlite3.connect(os.path.join(dl, 'trung-tam', 'crm.db'), timeout=20)  # bộ thử đăng nhập bằng tên ngắn, đặt từ trước khi CRM bắt dùng email
    c.execute("UPDATE tai_khoan SET ten_dang_nhap=replace(ten_dang_nhap,'@thu.vn','')")
    c.commit()
    c.close()
    van_don(os.path.join(dl, 'msmile', 'crm.db'))
    shutil.rmtree(da)
    with open(os.path.join(noi, 'mat-khau-thu.txt'), 'w', encoding='utf-8') as f:
        f.write('mật khẩu thử: ' + mk + '\n')
    print('Đã sinh dữ liệu bịa ở', noi)


if __name__ == '__main__':
    main()
