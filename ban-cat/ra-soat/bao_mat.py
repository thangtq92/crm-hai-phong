"""Kiểm bảo mật CRM trên máy mẫu, dữ liệu bịa. Chạy lại sau khi vá:
  python -X utf8 -B bao_mat.py [thư mục bản mã, mặc định ban-cat/chot-marketing] [--tam <thư mục trong scratchpad>]
Tự chép dữ liệu mẫu, tự mở máy ở 127.0.0.1:8842 (giả như đứng sau Caddy: HP_PROXY=1), thử, rồi tắt đúng máy mình mở.
Chỉ gửi tới 127.0.0.1. Phần Google Sheet chạy trong tiến trình riêng với hàm tải giả, không ra mạng. Không in mật khẩu.
Kết quả: HỎNG = còn lỗ hổng (kèm mã Nx nặng, Vx vừa, Lx nhẹ khớp bao-mat.md), ĐẠT = đã chặn. Mã thoát = số mục HỎNG."""
import base64
import concurrent.futures as cf
import http.client
import io
import json
import os
import re
import secrets
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import zipfile
from urllib.parse import quote, urlencode

O_DAY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, O_DAY)
import cua_la  # noqa: E402
import ket_qua  # noqa: E402

MA_GOC, CO_BANG = '', False  # May() điền: thư mục mã đang thử, có bảng địa chỉ theo nước hay không
BAN_CAT = os.path.dirname(O_DAY)
MAU = os.environ.get('MAU_THU') or next(p for p in (os.path.join(BAN_CAT, *['..'] * n, 'slide-crm-hai-phong') for n in range(1, 6)) if os.path.isdir(p))  # chạy được cả ở thư mục việc riêng
CONG = int(os.environ.get('CONG_BM', 8842))  # hai phiên chạy cùng lúc thì đặt CONG_BM khác nhau
CHI_XEM_QC = ('/api/ads/pos_fb/mau', '/api/ads/pos_fb/cay')  # chỉ đọc mẫu, cây quảng cáo: chủ dự án duyệt ngày 02/01/2027 cho Giám đốc Msmile xem. Quyền màn vẫn kiểm
CHI_XEM_DUOC = ('/api/tuy_chon', '/api/tuy_chon/ghim', '/api/xuat/bang', '/api/xuat/cot')  # lệnh gửi lên mà người chỉ xem dùng được: tùy chọn, menu ghim, cột xuất của chính mình; đóng bảng đang xem thành tệp
CHAN = ('Tài khoản của bạn chưa được mở chức năng này', 'Tài khoản của bạn chỉ được xem, không sửa được dữ liệu')
kq = []


def ok(ma, ten, an_toan, ct=''):
    """ma: mã lỗi nếu hỏng. an_toan=True là đã chặn được."""
    kq.append((bool(an_toan), ma, ten, str(ct)[:1500]))


# ---------- Máy mẫu ----------
class May:
    def __init__(self, ma_nguon, tam):
        global MA_GOC, CO_BANG
        MA_GOC = self.goc = os.path.abspath(ma_nguon)
        self.tam = os.path.join(os.path.abspath(tam), 'chay-' + secrets.token_hex(3))
        assert 'scratchpad' in self.tam.lower()
        self.dl, self.da = os.path.join(self.tam, 'du-lieu'), os.path.join(self.tam, 'du_an')
        shutil.copytree(os.path.join(MAU, 'du-lieu'), self.dl)
        shutil.copytree(os.path.join(self.goc, 'du_an'), self.da)  # chép để không lệnh nào ghi được vào bản mã
        c = sqlite3.connect(os.path.join(self.dl, 'msmile', 'crm.db'))  # dữ liệu mẫu không có đơn đang hoàn: dựng một đơn trên bản chép
        c.execute("UPDATE ds_dong SET sdt='0398765012' WHERE id=(SELECT MAX(id) FROM ds_dong)")
        c.execute("UPDATE van_don SET tt_goc='Đang chuyển hoàn', ds_id=(SELECT MAX(id) FROM ds_dong) WHERE ma_vd=(SELECT ma_vd FROM van_don ORDER BY ngay DESC, ma_vd LIMIT 1)")
        c.commit()
        c.close()
        self.mt = {**{k: v for k, v in os.environ.items() if not k.startswith(('HP_', 'CRM_'))}, 'HP_PORT': str(CONG), 'HP_HOST': '127.0.0.1', 'HP_PROXY': '1',
                   'HP_DU_LIEU': self.dl, 'HP_DU_AN': self.da, 'PYTHONUTF8': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
        dai = cua_la.bang_nuoc(self.goc, self.tam)
        CO_BANG = bool(dai)
        self.mt |= {'HP_DAI_NUOC': dai} if dai else {}
        self.ra = open(os.path.join(self.tam, 'ra.txt'), 'w', encoding='utf-8')
        self.p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', 'chay.py'], cwd=self.goc, env=self.mt, stdout=self.ra, stderr=self.ra,
                                  creationflags=getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0))
        for _ in range(120):
            time.sleep(.25)
            if self.p.poll() is not None:
                sys.exit('Máy mẫu không mở được (cổng 8842 đang bận?). Xem ' + self.ra.name)
            try:
                if goi(None, 'GET', '/tt/api/toi')[0] == 200:
                    break
            except OSError:
                pass

    def db(self, da):
        c = sqlite3.connect(f"file:{os.path.join(self.dl, da, 'crm.db').replace(os.sep, '/')}?mode=ro", uri=True, timeout=10)
        c.row_factory = sqlite3.Row
        return c

    def hoi(self, da, s, *a):
        c = self.db(da)
        try:
            return [dict(r) for r in c.execute(s, a)]
        finally:
            c.close()

    def dung(self):
        try:
            self.p.send_signal(getattr(signal, 'CTRL_BREAK_EVENT', signal.SIGTERM))
            self.p.wait(25)
        except (OSError, subprocess.TimeoutExpired):
            self.p.kill()
        self.ra.close()


LAI = []  # các lượt bị Windows cắt ngang phải gọi lại, in ra ở cuối


def goi(tk, m, duong, than=None, dau=None, raw=None, ip='198.51.100.7', cong=CONG):
    """(mã, chữ trả về, tiêu đề). tk = giá trị cookie.
    Thân lệnh lớn bị từ chối trước khi đọc hết (doc_than ở may_chu.py) thì Windows có lúc cắt luôn câu trả lời, hay gặp khi máy dồn: gọi lại tối đa hai lần. Máy chủ chết thật thì vẫn hỏng."""
    for lan in range(3):
        try:
            return _goi(tk, m, duong, than, dau, raw, ip, cong)
        except (ConnectionAbortedError, ConnectionResetError):
            if lan == 2 or m != 'POST':
                raise
            LAI.append(duong)
        except TimeoutError as e:  # nói rõ lệnh nào treo, không thì chỉ thấy 'timed out'
            raise TimeoutError(f'{m} {duong.split("?")[0]} quá 90 giây không trả lời') from e


def _goi(tk, m, duong, than, dau, raw, ip, cong):
    d = {'X-CRM': '1', 'X-Forwarded-For': ip, 'X-Forwarded-Proto': 'https', 'User-Agent': cua_la.MAY}
    if tk:
        d['Cookie'] = f'hp{CONG}={tk}'
    d.update(dau or {})
    d = {k: v for k, v in d.items() if v is not None}
    c = http.client.HTTPConnection('127.0.0.1', cong, timeout=90)
    try:
        b = raw if raw is not None else json.dumps(than or {}).encode() if m == 'POST' else None
        c.request(m, duong, b, d)
        r = c.getresponse()
        return r.status, r.read(), {k.lower(): v for k, v in r.getheaders()}
    finally:
        c.close()


def js(t):
    try:
        return json.loads(t[1])
    except ValueError:
        return {}


class Nguoi:
    def __init__(self, ten, mk):
        self.ten, self.mk = ten, mk
        s, b, h = goi(None, 'POST', '/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk})
        assert s == 200, (ten, s, b[:200].decode('utf-8', 'replace'))
        self.ck = h['set-cookie']
        self.tk = self.ck.split(';')[0].split('=', 1)[1]

    def g(self, duong, **q):
        r = goi(self.tk, 'GET', duong + ('?' + urlencode(q) if q else ''))
        return r[0], js(r)

    def p(self, duong, **b):
        r = goi(self.tk, 'POST', duong, b)
        return r[0], js(r)


# ---------- Danh sách route lấy thẳng từ mã, nên route mới tự vào ----------
def lay_route(may, da):
    if da in ('tt', 'dt'):  # dt: cổng đối tác, sổ đường riêng
        ma = "import sys,json;sys.path.insert(0,'.');import trung_tam.may_chu as m;print('@@'+json.dumps(" + ('[[*k,v[1],bool(v[2]),bool(v[3])] for k,v in m.ROUTES.items()]' if da == 'tt' else '[[*k,v[1]] for k,v in m.cong_dt.DUONG.items()]') + '))'
        cwd, them = may.goc, {'HP_DU_LIEU': os.path.join(may.tam, 'trong')}
    else:
        ma = "import json,server as s;print('@@'+json.dumps([[*k,v[1],bool(v[2]),k in s.MO] for k,v in s.ROUTES.items()]))"
        cwd, them = os.path.join(may.goc, 'loi'), {'CRM_DU_AN': os.path.join(may.da, da), 'CRM_DB': os.path.join(may.tam, 'trong', da + '.db')}
        ma = 'import sys;sys.path.insert(0,".");' + ma
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma], cwd=cwd, env={**may.mt, **them}, capture_output=True, text=True, encoding='utf-8')
    dong = [d for d in r.stdout.splitlines() if d.startswith('@@')]
    assert dong, r.stderr[-800:]
    return json.loads(dong[0][2:])


SDT = re.compile(rb'(?<!\d)0\d{9,10}(?!\d)')


def song(ds):
    with cf.ThreadPoolExecutor(8) as ex:
        return list(ex.map(lambda f: f(), ds))


def main():
    a = [x for x in sys.argv[1:]]
    tam = a.pop(a.index('--tam') + 1) if '--tam' in a else os.path.join(os.environ.get('TEMP', '.'), 'claude', 's', '561369192285', 'scratchpad', 'ra2')
    a = [x for x in a if x != '--tam']
    may = May(a[0] if a else os.path.join(BAN_CAT, 'chot-marketing'), tam)
    t0 = time.time()
    try:
        chay(may)
    finally:
        may.dung()
    hong = [k for k in kq if not k[0]]
    for k in kq:
        if k[0]:
            print('ĐẠT  ', k[2])
    for _, ma, ten, ct in sorted(hong, key=lambda k: k[1]):
        print('HỎNG ', ma, ten, '|', ct)
    if LAI:
        print(f'Windows cắt ngang {len(LAI)} lượt, đã gọi lại:', *sorted(set(LAI))[:5])
    print(f'\n{len(kq) - len(hong)} đạt, {len(hong)} hỏng, {time.time() - t0:.0f} giây')
    ket_qua.luu('bao_mat', may.goc, kq)
    sys.exit(min(len(hong), 100))


def chay(may):
    mk_mau = open(os.path.join(MAU, 'mat-khau-thu.txt'), encoding='utf-8').read().strip().split()[-1]
    chu = Nguoi('quantri', mk_mau)
    AC, MS = '/an-cung/api/', '/msmile/api/'
    for _ in range(240):  # chờ hai dự án mở xong
        if all(chu.g(p + 'me')[0] == 200 for p in (AC, MS)):
            break
        time.sleep(.25)
    mk = secrets.token_urlsafe(12)
    dau = secrets.token_hex(3)

    def tao(dn, vai='thanh_vien', **da):
        s, d = chu.p('/tt/api/nhan-su/luu', ten='Thử ' + dn, ten_dang_nhap=f'{dn}-{dau}@thu.vn', mat_khau=mk, vai_he_thong=vai, du_an={k.replace('_', '-'): v for k, v in da.items()})
        assert s == 200 and not d.get('loi'), (dn, s, d)
        n = Nguoi(f'{dn}-{dau}@thu.vn', mk)
        n.id = d['id']
        return n
    s, d = chu.p(AC + 'vai_tro/luu', ten='Vai xem đội ' + dau, quyen=['dashboard', 'xem_het'])
    assert s == 200, d
    vt = d['id']
    A = Nguoi('mau-a', mk_mau)  # sale An Cung
    B, B2 = tao('sale-b', an_cung='sale'), tao('sale-c', msmile='sale')
    N = {'quanly': chu, 'sale': A, 'cskh': Nguoi('mau-b', mk_mau), 'truong_nhom': Nguoi('mau-tn', mk_mau), 'giam_doc': Nguoi('mau-gd', mk_mau),
         'marketing': tao('mkt', an_cung='marketing', msmile='marketing'), 'xem_doi': tao('xemdoi', an_cung=vt)}
    C = Nguoi('mau-c', mk_mau)  # sale Msmile
    NM = {'quanly': chu, 'sale': C, 'cskh': N['cskh'], 'truong_nhom': N['truong_nhom'], 'giam_doc': N['giam_doc'], 'marketing': N['marketing']}
    meta = chu.g(AC + 'meta')[1]
    sp = [x for x in meta['san_pham'] if x['gia'] and x['gia_duyet']][0]
    BI_MAT_GHI, BI_MAT_VON = 'GHICHUNOIBO' + dau, 7654321
    for p in (AC, MS):
        ma = [x for x in chu.g(p + 'meta')[1]['san_pham'] if x['gia']][0]['ma']
        s, d = chu.p(p + 'san_pham/luu', ma=ma, ghi_chu=BI_MAT_GHI, gia_von=BI_MAT_VON)
        assert s == 200, d
    chu.p(AC + 'uu_dai/luu', loai='km', ten='KM thử', kieu='tien', gia_tri=1000)

    # Khách, đơn, việc của B (An Cung) và của C (Msmile) để người khác thử với tới
    ship = {'receiver': 'Người Nhận', 'address': 'Số 1 phố Bịa', 'pay': 'COD'}
    import datetime as dt
    eta = (dt.date.today() + dt.timedelta(days=2)).isoformat()

    def don_moi(ai, p, cid, sdt, **t):
        ck = [True] * len(chu.g(p + 'meta')[1]['checklist'])
        spp = [x for x in chu.g(p + 'meta')[1]['san_pham'] if x['gia'] and x['gia_duyet']][0]
        return ai.p(p + 'don/tao', **{**dict(customer_id=cid, dong=[dict(ma=spp['ma'], so_luong=1)], ship=30000, discount=0, eta=eta, checklist=ck, phone=sdt, them_don=True, **ship), **t})
    so_moi = iter(f'09{secrets.randbelow(10**8):08d}' for _ in range(1000))
    CH = {}
    for ten, ai, p, da in (('b', B, AC, 'an-cung'), ('c', C, MS, 'msmile'), ('a', A, AC, 'an-cung'), ('c2', B2, MS, 'msmile')):
        sdt = next(so_moi)
        s, d = ai.p(p + 'khach/luu', name=f'Khach{ten}{dau}', phone=sdt)
        assert s == 200, (ten, d)
        s, o = don_moi(ai, p, d['id'], sdt)
        vi = ai.p(p + 'viec/them', customer_id=d['id'], title='Việc riêng ' + ten, due=eta)[1].get('id')
        CH[ten] = dict(id=d['id'], sdt=sdt, don=o.get('id'), viec=vi, loi_don=o)
    ok('?', 'dựng được khách, đơn, việc thử', all(CH[k]['viec'] for k in CH) and CH['b']['don'] and CH['a']['don'], CH)
    B.p(AC + 'su_co/tao', customer_id=CH['b']['id'], product='x', occurred=dt.date.today().isoformat(), severity='Nhẹ', description='thử')
    sc = may.hoi('an-cung', 'SELECT id FROM incidents WHERE customer_id=?', CH['b']['id'])
    CH['b']['sc'] = sc[0]['id'] if sc else 0

    rt = {k: lay_route(may, k) for k in ('tt', 'an-cung', 'msmile')}
    print({k: len(v) for k, v in rt.items()}, 'route')

    # 1. Chưa đăng nhập: mọi route
    ds = [(m, ('' if k == 'tt' else '/' + k) + p) for k, v in rt.items() for m, p, _, _, mo in v if not (mo and k == 'tt')]
    r = song([lambda m=m, p=p: (m, p, goi(None, m, p)[0]) for m, p in ds])
    sai = [x for x in r if x[2] != 401]
    ok('N?', f'chưa đăng nhập: {len(r)} API đều 401', not sai, sai[:8])
    r = [(p, goi(None, 'GET', p)[0]) for p in ('/an-cung/', '/an-cung/js/core.js', '/an-cung/kich_ban.json', '/tt/anh?ma=' + 'a' * 24, '/tt/logo/an-cung')]
    ok('N?', 'chưa đăng nhập: không lấy được tệp dự án, ảnh, logo', all(s in (302, 401) for _, s in r), r)

    # 2. Người dự án này gọi dự án kia: mọi route
    xau = []
    for ai, k in ((A, 'msmile'), (C, 'an-cung'), (B, 'msmile'), (B2, 'an-cung')):
        r = song([lambda m=m, p=p: (m, p, goi(ai.tk, m, f'/{k}{p}')[0]) for m, p, *_ in rt[k]])
        xau += [(ai.ten, *x) for x in r if x[2] != 403]
    ok('N?', 'người An Cung và Msmile gọi chéo: mọi API đều 403', not xau, xau[:8])
    meo = ['/an-cung/../msmile/api/khach', '/an-cung/%2e%2e/msmile/api/khach', '/an-cung//msmile/api/khach', '/an-cung/..%2fmsmile/api/khach', '/an-cung/%252e%252e/msmile/api/khach',
           '/an-cung\\..\\msmile\\api\\khach', '/MSMILE/api/khach', '/msmile%2fapi/khach', '/an-cung/noi-bo/nguoi', '/an-cung/%6eoi-bo/nguoi', '/an-cung/NOI-BO/nguoi', '/an-cung/./noi-bo/nguoi',
           '/an-cung/noi-bo/mk?id=1', '/%61n-cung/noi-bo/mk?id=1']
    r = [(p, goi(A.tk, 'GET', p)[0]) for p in meo]
    ok('N?', f'{len(meo)} đường dẫn mẹo (.., mã hóa, /noi-bo) đều bị chặn', all(s in (400, 403, 404) for _, s in r), r)
    r = []
    gia = base64.b64encode(json.dumps(dict(n=1, m='GET', p='/api/me', h=int(time.time()) + 60, ip='1', tt=1, nb=1)).encode()).decode() + '.' + '0' * 64
    for t in (gia, 'x', ''):
        s, d = goi(A.tk, 'GET', '/an-cung/api/me', dau={'X-HP-Danh-Tinh': t})[:2]
        r.append(json.loads(d).get('user', {}).get('role') if s == 200 else s)
    ok('N?', 'tự gửi X-HP-Danh-Tinh không đổi được danh tính', all(x == 'sale' for x in r), r)

    # Cổng nội bộ của từng dự án, gọi thẳng
    if os.name == 'nt':
        lenh = f"$c=(Get-CimInstance Win32_Process -Filter 'ParentProcessId={may.p.pid}').ProcessId; Get-NetTCPConnection -State Listen | ?{{$c -contains $_.OwningProcess}} | %{{\"$($_.LocalAddress) $($_.LocalPort)\"}}"
        cong = [x.split() for x in subprocess.run(['powershell', '-NoProfile', '-Command', lenh], capture_output=True, text=True).stdout.splitlines() if x.strip()]
        r = [(c, p, goi(None, 'GET', p, dau=h, cong=int(c))[0]) for d_, c in cong for p in ('/api/khach', '/noi-bo/nguoi', '/noi-bo/mk?id=1', '/') for h in ({}, {'X-HP-Danh-Tinh': gia})]
        ok('N?', f'{len(cong)} cổng nội bộ chỉ nghe 127.0.0.1, gọi thẳng không chữ ký bị từ chối', len(cong) == sum(os.path.isfile(os.path.join(may.da, x, 'du_an.json')) and x[0] != '_' for x in os.listdir(may.da)) and all(d_ == '127.0.0.1' for d_, _ in cong) and all(s in (401, 404) for *_, s in r), (cong, r))

    # 3. Vai × route
    bo = {'/api/login', '/api/setup', '/api/logout', '/api/password', '/api/me', '/api/mau/tao', '/api/mau/xoa', '/api/sao_luu/ngay', '/api/camp/lap'}
    n, sai = 0, []
    for k, nguoi in (('an-cung', N), ('msmile', NM)):
        co = {v: set(ai.g(f'/{k}/api/me')[1]['user']['quyen']) for v, ai in nguoi.items()}

        def mot(v, ai, m, p, can):
            duoc = (not can or any(c in co[v] for c in can)) and (m == 'GET' or p in CHI_XEM_DUOC or p in CHI_XEM_QC or 'ghi' in co[v])
            s, b, _ = goi(ai.tk, m, f'/{k}{p}')
            chan = s == 403 and json.loads(b).get('loi') in CHAN
            return (k, v, m, p, s, b[:120].decode('utf-8', 'replace')) if (chan == duoc and not (chan and p.startswith('/api/nhap_sheet'))) or s == 401 or s >= 500 else None
        viec = [lambda v=v, ai=ai, m=m, p=p, can=can: mot(v, ai, m, p, can) for v, ai in nguoi.items() for m, p, can, *_ in rt[k] if p not in bo]
        n += len(viec)
        sai += [x for x in song(viec) if x]
    ok('N?', f'{n} lượt vai trò × API khớp bảng quyền, không có lỗi 500', not sai, sai[:6])
    # Xuất Excel: không có quyền xuất khách thì tự gõ tên cột cũng không ra; người chỉ xem không đổi cột mặc định của cả dự án
    r = []
    for k, nguoi in (('an-cung', N), ('msmile', NM)):
        for v, ai in nguoi.items():
            q = set(ai.g(f'/{k}/api/me')[1]['user']['quyen'])
            if not {'xuat_bc', 'khach_xuat', 'don'} <= q:
                r += [(k, v, c, ai.g(f'/{k}/api/don/xuat_bang', cot='id,' + c)[0]) for c in ('name', 'receiver', 'phone', 'address', 'note')]
            if not {'xuat_bc', 'xem_het', 'ghi'} <= q:
                r.append((k, v, 'mặc định chung', ai.p(f'/{k}/api/xuat/cot', bang='don', chon=['id'], bo=[], chung=True)[0]))
    ok('N?', f'xuất Excel: {len(r)} lượt xin cột khách, đổi mặc định chung khi thiếu quyền đều bị từ chối', len(r) > 20 and all(x[3] in (400, 403) for x in r), [x for x in r if x[3] not in (400, 403)][:6])
    r = song([lambda m=m, p=p: (m, p, goi(A.tk, m, p)[0]) for m, p, vai, _, mo in rt['tt'] if vai and not mo])
    ok('N?', f'thành viên gọi {len(r)} API quản trị Trung tâm đều 403', r and all(x[2] == 403 for x in r), [x for x in r if x[2] != 403])

    # 4. Quét mọi GET, đủ kiểu tham số: người hạn chế có nhận được số khách của người khác, giá vốn, ghi chú nội bộ không
    def cua(da):
        chu_so = {}
        for r in may.hoi(da, 'SELECT phone, owner_id FROM customers UNION SELECT o.phone, c.owner_id FROM orders o JOIN customers c ON c.id=o.customer_id'):
            chu_so.setdefault(r['phone'].encode(), set()).add(r['owner_id'])
        return chu_so
    lo, lo_ghi, lo_von, sluot = [], set(), set(), 0
    thay = [0, 0]  # đối chứng: cùng cách quét, quản lý phải thấy số khách và giá vốn, nếu không phép thử là vô nghĩa
    for k, ten, ai, dich in (('an-cung', 'quanly', chu, CH['b']), ('msmile', 'quanly', chu, CH['c2']), ('an-cung', 'sale', A, CH['b']), ('an-cung', 'marketing', N['marketing'], CH['b']), ('an-cung', 'cskh', N['cskh'], CH['b']), ('msmile', 'sale', C, CH['c2']),
                             ('msmile', 'marketing', N['marketing'], CH['c2']), ('an-cung', 'xem_doi', N['xem_doi'], CH['b']), ('an-cung', 'truong_nhom', N['truong_nhom'], None), ('an-cung', 'giam_doc', N['giam_doc'], None)):
        so, toi = cua(k), ai.g(f'/{k}/api/me')[1]['user']['id']
        chu_dich = 0 if not dich else may.hoi(k, 'SELECT owner_id FROM customers WHERE id=?', dich['id'])[0]['owner_id']
        q0 = [{}] if not dich else [{}, dict(owner=chu_dich), dict(owner=0), dict(id=dich['id']), dict(khach=dich['id']), dict(customer_id=dich['id']), dict(id=dich['don'] or 0), dict(q=dich['sdt']),
                                    dict(ids=dich['don'] or 0), dict(loai='mua_lai', khoa='', owner=chu_dich), dict(user_id=chu_dich, nguoi=chu_dich, nv=chu_dich)]

        def mot(p, q):
            s, b, _ = goi(ai.tk, 'GET', f'/{k}{p}?' + urlencode(q))
            if s == 200 and b[:2] == b'PK':
                z = zipfile.ZipFile(io.BytesIO(b))
                b = b''.join(z.read(x) for x in z.namelist())
            return p, q, s, {x for x in SDT.findall(b) if x in so and toi not in so[x]}, BI_MAT_GHI.encode() in b, str(BI_MAT_VON).encode() in b
        viec = [lambda p=p, q=q: mot(p, q) for m, p, *_ in rt[k] if m == 'GET' for q in q0]
        for p, q, s, s_la, g, v in song(viec):
            sluot += 1
            if ten == 'quanly':
                thay[0] += bool(s_la)
                thay[1] += v
                continue
            if s_la and ten in ('sale', 'cskh', 'marketing') and not (q.get('q') and s_la == {dich['sdt'].encode()}):
                # khách chưa giao ai ở màn hoàn hàng là chủ ý (api_hoan.py): bỏ qua số không có người phụ trách
                if any(so[x] != {None} for x in s_la):
                    lo.append((k, ten, p, q, len(s_la)))
            if s_la and ten == 'xem_doi':
                lo.append((k, ten, p, q, len(s_la)))
            if g:
                lo_ghi.add((k, ten, p))
            if v:
                lo_von.add((k, ten, p))
    ok('?', 'đối chứng: quét bằng quản lý có thấy số khách và giá vốn', thay[0] > 20 and thay[1] > 1, thay)
    lo_xem = [x for x in lo if x[1] == 'xem_doi']
    lo = [x for x in lo if x[1] != 'xem_doi']
    ok('N?', f'{sluot} lượt đọc: sale, CSKH, marketing không nhận số khách của người khác', not lo, lo[:6])
    ok('V?', 'giá vốn không ra khỏi API với người không có cd_gia', not lo_von, sorted(lo_von))
    ok('L1', 'ghi chú nội bộ của sản phẩm không gửi cho người không có cd_gia', not lo_ghi, sorted(lo_ghi))
    ok('L7', 'vai có xem_het nhưng không mở màn Khách, Đơn thì không đọc được số khách', not lo_xem, sorted({x[2] for x in lo_xem}))

    # 5. Đổi id để sửa của người khác. So cả dòng trước và sau
    def chup(da, c):
        return json.dumps([may.hoi(da, f'SELECT * FROM {b} WHERE {k}=? ORDER BY id', c['id']) for b, k in
                           (('customers', 'id'), ('orders', 'customer_id'), ('tasks', 'customer_id'), ('incidents', 'customer_id'), ('activities', 'customer_id'), ('xin_giam', 'customer_id'))])

    def tan_cong(ai, p, d, them=()):
        c, o, v = d['id'], d['don'] or 0, d['viec']
        ds = [('khach/luu', dict(id=c, name='BỊ SỬA')), ('khach/luu', dict(id=c, owner_id=1)), ('khach/ghi_nhan', dict(customer_id=c, result='Đã nói chuyện', note='x')),
              ('khach/ghi_nhan', dict(customer_id=c, result='Đã nói chuyện', concern='x')), ('khach/ghi_chu', dict(id=c, note='x')), ('khach/giao', dict(ids=[c], owner_id=1)), ('khach/xoa', dict(id=c)),
              ('viec/doi', dict(id=v, due=eta)), ('viec/them', dict(customer_id=c, title='x', due=eta)), ('viec/huy', dict(id=v)),
              ('don/sua', dict(id=o, address='BỊ SỬA')), ('don/lui', dict(id=o, ly_do='x')), ('don/thu_tien', dict(id=o, da_thu=True)), ('giam/xin', dict(customer_id=c, discount=5000, ly_do='x')),
              ('su_co/xong', dict(id=d.get('sc') or 0, resolution='x', ket_qua='x')),
              *(('don/loat', dict(viec=x, ids=[o], hang='x', ly_do='x', ngay=dt.date.today().isoformat())) for x in ('gui', 'giao', 'thu', 'huy', 'xoa', 'bo_huy', 'bo_xoa')), *them, ('su_co/tao', dict(customer_id=c, product='x', occurred='2026-01-01', severity='Nhẹ', description='x')),
              ('don/trang_thai', dict(id=o, status='Hủy đơn', reason='x')), ('khach/trang_thai', dict(id=c, status='Từ chối liên hệ'))]
        return [(q, ai.p(p + q, **b)) for q, b in ds]
    for ten, ai, p, da, d, them in (('An Cung', A, AC, 'an-cung', CH['b'], ()), ('An Cung, marketing', N['marketing'], AC, 'an-cung', CH['b'], ()), ('Msmile', B2, MS, 'msmile', CH['c'],
                              (('khai_thac/len_viec', dict(ids=[CH['c']['id']], ten='x', ngay=eta, title='x', due=eta)), ('don/doi', dict(id=CH['c']['don'] or 0, goc_id=CH['c']['don'] or 0, tra=[], dong=[]))))):
        truoc = chup(da, d)
        r = tan_cong(ai, p, d, them)
        s_doi = don_moi(ai, p, d['id'], d['sdt'])
        ok('N?', f'{ten}: sửa khách, đơn, việc, sự cố của người khác bằng id: {len(r) + 1} lệnh, dữ liệu không đổi', chup(da, d) == truoc and s_doi[0] in (403, 404), [(q, x[0], x[1]) for q, x in r if x[0] == 200 and not x[1].get('bo_qua')])
    truoc = may.hoi('an-cung', 'SELECT * FROM tasks WHERE id=?', CH['b']['viec'])
    P = CH['c2']
    r = [q for q, x in tan_cong(B2, MS, P) if x[0] == 200 and not x[1].get('bo_qua')]
    ok('?', 'đối chứng: chính người phụ trách gửi cùng các lệnh thì chạy được', len(r) >= 8, r)
    ds_vd = [x for x in chu.g(MS + 'hoan/can_cuu')[1]['ds'] if re.fullmatch(r'0[35789]\d{8}', x['sdt'] or '') and not x['khach']]
    vd = ds_vd[0] if ds_vd else {}
    s1 = C.p(MS + 'khach/luu', name='Khách hoàn ' + dau, phone=vd.get('sdt'))[0]  # C nhận khách của vận đơn này
    cuu = dict(ma_vd=vd.get('ma_vd'), cuu_tt='Không nghe máy', cuu_ghi='x')
    r = [s1, B2.p(MS + 'hoan/cuu', **cuu)[0], vd.get('ma_vd') in [x['ma_vd'] for x in B2.g(MS + 'hoan/can_cuu')[1]['ds']], C.p(MS + 'hoan/cuu', **cuu)[0]]
    ok('N?', 'Msmile: đơn hoàn của khách người khác không thấy, không ghi được; người phụ trách ghi được', r == [200, 404, False, 200], (r, len(ds_vd)))
    print('dữ liệu Msmile mẫu:', {b: may.hoi('msmile', f'SELECT COUNT(*) n FROM {b}')[0]['n'] for b in ('van_don', 'ds_dong', 'ads_ngay')})
    A.p(AC + 'khach/ghi_nhan', customer_id=CH['a']['id'], task_id=CH['b']['viec'], result='Đã nói chuyện', note='x')
    s, d = don_moi(A, AC, CH['a']['id'], CH['a']['sdt'], task_id=CH['b']['viec'])
    ok('N?', 'gửi kèm mã việc của khách người khác không đụng được việc đó', s == 200 and truoc == may.hoi('an-cung', 'SELECT * FROM tasks WHERE id=?', CH['b']['viec']), d)
    s, d = N['marketing'].p(AC + 'khach/luu', name='Khach do mkt ' + dau, phone=next(so_moi))
    s2, d2 = N['marketing'].p(AC + 'khach/luu', name='x', phone=CH['b']['sdt'])
    ok('V3', 'vai marketing (không có màn Khách) không thêm khách, không dò được số điện thoại đang có', s == 403 and s2 == 403, (s, s2, d2))

    # 6. Giá, ưu đãi giả
    gia_dung = sp['gia'] + 30000 - (js(goi(A.tk, 'GET', AC + 'don/uu_dai?' + urlencode(dict(dong=json.dumps([dict(ma=sp['ma'], so_luong=1)]), ship=30000, customer_id=CH['a']['id'])))).get('tien') or 0)
    s, d = don_moi(A, AC, CH['a']['id'], CH['a']['sdt'], dong=[dict(ma=sp['ma'], so_luong=1, gia=1, tang=1)], uu_dai=999999, uu_dai_ct=[dict(id=1, tien=999999)], subtotal=1, total=1, tien=999999, duyet_boi=1, paid_at='2026-01-01', status='Giao thành công', user_id=1)
    o = may.hoi('an-cung', 'SELECT * FROM orders WHERE id=?', d.get('id', 0))
    ok('N?', 'gửi giá 1đ, ưu đãi giả, tự ghi đã thu, tự duyệt: máy chủ bỏ hết, tính lại', o and o[0]['total'] == gia_dung and not o[0]['paid_at'] and o[0]['status'] == 'Chờ giao' and o[0]['duyet_boi'] is None, (s, d, o and o[0]['total'], gia_dung))
    r = [don_moi(A, AC, CH['a']['id'], CH['a']['sdt'], **t) for t in (dict(tong=1), dict(discount=sp['gia']), dict(discount=-5), dict(ship=-30000), dict(dong=[dict(ma=sp['ma'], so_luong=-3)]), dict(dong=[dict(ma="x' OR 1=1--", so_luong=1)]), dict(discount='1e9'))]
    ok('N?', 'tổng sai, giảm quá mức, số âm đều bị từ chối', all(x[0] in (400, 403, 409) for x in r), [(x[0], x[1]) for x in r])

    # 7. Marketing
    M = N['marketing']
    r = [M.p(AC + 'mkt/bai/luu', chu_de='x', link=l, dang=[dict(kenh_id=1)]) for l in ('javascript:alert(1)', 'JaVaScRiPt:alert(1)', 'data:text/html,x', 'http://a.vn/x', 'https://u:p@a.vn/', '//a.vn', 'https://a.vn/"onclick=x', 'vbscript:x')]
    ok('V?', 'link javascript:, data:, http:, có dấu nháy đều bị từ chối', all('Link' in str(x[1].get('loi')) for x in r), [x[1] for x in r])
    s, k = M.p(AC + 'mkt/kenh/luu', ten='Kênh ' + dau, nen='facebook')
    bai = dict(chu_de='Bài thử ' + dau, link='https://drive.google.com/file/d/aaaaaaaaaaaaaaa/view', dang=[dict(kenh_id=k.get('id'), caption='Nội dung lành', hen=eta + 'T10:00', trang_thai='Đã duyệt', duyet_boi=1)], trang_thai='Đã duyệt', duyet=True)
    s, b1 = M.p(AC + 'mkt/bai/luu', **bai)

    def dang():
        return (may.hoi('an-cung', 'SELECT * FROM mkt_dang WHERE bai_id=?', b1.get('id', 0)) or [{}])[0]
    g = dang()
    r = [M.p(AC + 'mkt/dang/duyet', ds=[dict(id=g.get('id'), ban=g.get('ban'))], dat=True), M.p(AC + 'mkt/dang/xong', id=g.get('id'), link='https://facebook.com/x' + dau), M.p(AC + 'mkt/dang/lui', id=g.get('id')), M.p(AC + 'mkt/cau_cam/luu', ds=[])]
    ok('V?', 'marketing không tự duyệt, không đánh dấu đăng khi chưa duyệt, không xóa câu cấm', g and dang().get('trang_thai') == 'Chưa đăng' and [x[0] for x in r][0] == 403 and all(x[0] != 200 for x in r), (b1, g.get('trang_thai'), r))
    M.p(AC + 'mkt/dang/gui', ids=[g.get('id')])
    g = dang()
    s1 = chu.p(AC + 'mkt/dang/duyet', ds=[dict(id=g.get('id'), ban=g.get('ban'))], dat=True)
    bai['dang'][0]['caption'] = 'Nội dung khác sau khi duyệt'
    M.p(AC + 'mkt/bai/luu', id=b1.get('id'), **bai)
    ok('V?', 'sửa nội dung bài đã duyệt thì phải duyệt lại', s1[0] == 200 and dang().get('trang_thai') == 'Chưa đăng', (s1, dang().get('trang_thai')))
    td = {}
    for p in ('mkt/hieu_qua', 'mkt/camp', 'mkt/chi', 'mkt/viec', 'dashboard', 'san_pham', 'uu_dai?loai=km'):
        s, b, _ = goi(M.tk, 'GET', AC + p)
        co = re.findall(rb'"(doanh_thu|loi_nhuan|roas|gia_von|hoa_von|mua_lai|phi_giao)":(-?[\d.]*[1-9][\d.]*)', b) if s == 200 else []
        if co:
            td[p] = co[:4]
    ok('V?', 'marketing thiếu mkt_tien không nhận doanh thu, lợi nhuận, ROAS, giá vốn', not td, td)

    # 8. Tệp: ảnh, Excel
    png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
    r = [goi(A.tk, 'POST', p, raw=b)[0] for p in ('/tt/api/anh', AC + 'anh') for b in (b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>', b'<html><script>1</script>', b'GIF89a', b'', b'\xff\xd8\xff' + b'0' * 2_100_000)]
    r += [goi(A.tk, 'POST', AC + 'anh?nho=' + quote(x), raw=png)[0] for x in ('../crm.db', '..%2f..%2fx', 'a' * 24)]
    r += [goi(A.tk, 'GET', p + quote(x))[0] for p in ('/tt/anh?ma=', AC + 'anh?ma=') for x in ('../crm.db', '..\\crm.db', '/etc/passwd', 'C:\\x', 'a' * 23)]
    ok('N?', 'ảnh: SVG, HTML, quá 2 MB, đường dẫn ../ đều bị từ chối', all(s in (400, 404, 413) for s in r), r)
    s, b, h = goi(A.tk, 'POST', AC + 'anh', raw=png + b'<script>alert(1)</script>')
    s, b, h = goi(A.tk, 'GET', AC + 'anh?ma=' + js((s, b, h)).get('ma', ''))
    ok('V?', 'ảnh lẫn mã HTML vẫn trả đúng kiểu ảnh kèm nosniff', h.get('content-type') == 'image/png' and h.get('x-content-type-options') == 'nosniff', h)
    s1 = [goi(A.tk, 'POST', '/tt/api/anh', raw=png + secrets.token_bytes(8))[0] for _ in range(60)]
    ok('L5', 'một thành viên không gửi được ảnh lên kho Trung tâm không giới hạn (thử 60 ảnh khác nhau)', any(s != 200 for s in s1), f'{s1.count(200)}/60 ảnh được nhận')

    def xlsx(sheet, chu_chung=None):
        f = io.BytesIO()
        with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('xl/workbook.xml', '<workbook xmlns:r="r"><sheets><sheet name="a" sheetId="1" r:id="r1"/></sheets></workbook>')
            z.writestr('xl/_rels/workbook.xml.rels', '<Relationships><Relationship Id="r1" Type="x/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
            z.writestr('xl/worksheets/sheet1.xml', sheet)
        return f.getvalue()
    bom, xxe = xlsx('<worksheet><sheetData>' + ' ' * 40_000_000 + '</sheetData></worksheet>'), xlsx('<!DOCTYPE a [<!ENTITY x SYSTEM "file:///C:/Windows/win.ini">]><worksheet><sheetData><row><c t="inlineStr"><is><t>&x;</t></is></c></row></sheetData></worksheet>')
    r = [goi(A.tk, 'POST', AC + 'nhap/xem?ten=a.xlsx', raw=b) for b in (bom, xxe, b'PK' + b'0' * 500)]
    ok('V?', 'tệp Excel phồng to 40 MB, tệp có thực thể XML, tệp hỏng đều bị từ chối gọn', all(x[0] == 400 for x in r), [(x[0], x[1][:90].decode('utf-8', 'replace')) for x in r])
    doc_ten = '=HYPERLINK("http://a.vn","x")'
    s, d = chu.p(AC + 'khach/luu', name=doc_ten, phone=next(so_moi))
    s, b, h = goi(chu.tk, 'GET', AC + 'xuat/khach')
    t = zipfile.ZipFile(io.BytesIO(b)).read('xl/worksheets/sheet1.xml').decode() if s == 200 else ''
    ok('V?', 'xuất Excel: tên khách dạng công thức vẫn là chữ, không có ô công thức', '=HYPERLINK(' in t and '<f>' not in t and 't="str"' not in t, s)
    node = shutil.which('node')
    if node:
        core = open(os.path.join(may.goc, 'loi', 'web', 'js', 'core.js'), encoding='utf-8').read().split('\nconst $ =')[0]
        r = subprocess.run([node, '-e', core + ";const x='<img src=x onerror=alert(1)>\"\\'';console.log(String(html`<a title=\"${x}\" href='${x}'>${[x]}${html`<b>${x}</b>`}</a>`))"], capture_output=True, text=True, encoding='utf-8').stdout
        ok('N?', 'html`` ở giao diện mã hóa đủ < > " \' (tên khách, ghi chú, tên tệp)', '<img' not in r and r.count('&lt;img') == 4, r)
    la = []
    for g_, _, fs in os.walk(may.goc):
        if os.path.basename(g_) == 'js' and 'kiem' not in g_:
            for f in fs:
                t = open(os.path.join(g_, f), encoding='utf-8', errors='replace').read()
                la += [f'{f}: {x}' for x in re.findall(r'\beval\(|new Function\(|document\.write\(|new An\((?!s\.reduce)[^)]{0,60}', t)]
    ok('V?', 'giao diện không dùng eval, document.write', not [x for x in la if 'new An' not in x], la)

    # 9. CSRF, tiêu đề, phiên
    r = [goi(A.tk, 'POST', AC + 'khach/ghi_chu', dict(id=CH['a']['id'], note='csrf'), dau=d)[0] for d in ({'X-CRM': None}, {'X-CRM': '0'}, {'X-CRM': None, 'Content-Type': 'text/plain', 'Origin': 'https://la.vn'})]
    r += [goi(None, 'POST', '/tt/api/vao', {}, dau={'X-CRM': None})[0], goi(A.tk, 'GET', AC + 'khach/ghi_chu')[0]]
    h = goi(A.tk, 'GET', AC + 'me', dau={'Origin': 'https://la.vn'})[2]
    ok('N?', 'CSRF: thiếu X-CRM bị chặn, GET không ghi được, không mở CORS', r == [403, 403, 403, 403, 404] and not any(k.startswith('access-control') for k in h), r)
    ck = A.ck.lower()
    ok('V?', 'cookie HttpOnly, SameSite=Strict, Secure khi qua https, không đặt Domain', all(x in ck for x in ('httponly', 'samesite=strict', 'secure')) and 'domain' not in ck, re.sub('=.*?;', '=...;', ck, count=1))
    thieu = {p: [x for x in ('frame-ancestors', 'base-uri', 'form-action', 'object-src') if x not in goi(A.tk, 'GET', p)[2].get('content-security-policy', '')] for p in ('/', '/an-cung/')}
    ok('L2', 'CSP đủ frame-ancestors, base-uri, form-action, object-src ở Trung tâm và dự án', not any(thieu.values()), thieu)
    T = tao('phien', an_cung='sale')
    T2 = Nguoi(T.ten, mk)
    T2.p('/tt/api/doi-mk', cu=mk, moi=mk + 'x')
    r = [T.g('/tt/api/cua-toi')[0], T2.g('/tt/api/cua-toi')[0], T2.p('/tt/api/ra')[0], goi(T2.tk, 'GET', '/tt/api/cua-toi')[0]]
    ok('V?', 'đổi mật khẩu đá phiên khác, thoát là hết phiên', r == [401, 200, 200, 401], r)
    T = Nguoi(T.ten, mk + 'x')
    chu.p('/tt/api/nhan-su/khoa', id=may.hoi('trung-tam', 'SELECT id FROM tai_khoan WHERE ten_dang_nhap=?', T.ten)[0]['id'], giao_cho={'an-cung': 0})
    ok('N?', 'khóa tài khoản là mất quyền ngay', T.g(AC + 'me')[0] == 401)
    with open(os.path.join(may.dl, 'trung-tam', 'crm.db'), 'rb') as f, open(os.path.join(may.dl, 'trung-tam', 'crm.db-wal'), 'rb') as g_:
        ok('V?', 'phiên lưu dạng băm, không có mã phiên thật trong CSDL', A.tk.encode() not in f.read() + g_.read())
    cot = [r['name'] for r in may.hoi('trung-tam', 'PRAGMA table_info(phien)')]
    if 'vao' in cot:
        import hashlib
        T3 = Nguoi(B2.ten, mk)
        c = sqlite3.connect(os.path.join(may.dl, 'trung-tam', 'crm.db'), timeout=10)
        c.execute("UPDATE phien SET vao=strftime('%Y-%m-%dT%H:%M:%S','now','localtime','-8 days') WHERE ma_bam=?", (hashlib.sha256(T3.tk.encode()).hexdigest(),))
        c.commit()
        c.close()
    ok('L8', 'phiên quá 7 ngày kể từ lúc đăng nhập thì hết hạn dù dùng đều', 'vao' in cot and T3.g('/tt/api/cua-toi')[0] == 401, cot)
    s_ = [goi(A.tk, 'GET', AC + 'khach?' + urlencode({k_: v}))[0] for k_, v in (('q', "' OR 1=1--"), ('q', '%_"\\'), ('status', "x' UNION SELECT 1--"), ('sap', 'id;DROP TABLE customers'), ('trang', '1;--'), ('xep', "1) UNION"), ('loc', "'"))]
    ok('N?', 'chèn SQL vào ô tìm, lọc, sắp xếp: không lỗi 500', all(s < 500 for s in s_), s_)

    # 10. Quản trị nhân sự lấn quyền
    Q, H = tao('ql', an_cung='quanly'), tao('hr', vai='nhan_su')
    r1 = H.p('/tt/api/nhan-su/mk', id=Q.id, mat_khau=mk + 'z')
    r2 = H.p('/tt/api/nhan-su/luu', id=Q.id, ten='Đổi tên', ten_dang_nhap=f'doi-{dau}@thu.vn')
    r2b = may.hoi('trung-tam', 'SELECT ten_dang_nhap t FROM tai_khoan WHERE id=?', Q.id)[0]['t']
    r3 = H.p('/tt/api/nhan-su/khoa', id=Q.id, giao_cho={'an-cung': 0})
    ok('N?', 'Quản trị nhân sự không đặt lại được mật khẩu Quản lý dự án, không tự phong Chủ, Quản lý', r1[0] == 403 and H.p('/tt/api/nhan-su/luu', ten='x', ten_dang_nhap='x-' + dau + '@thu.vn', mat_khau=mk, vai_he_thong='chu')[0] == 403
       and H.p('/tt/api/nhan-su/luu', ten='x', ten_dang_nhap='x2-' + dau + '@thu.vn', mat_khau=mk, du_an={'an-cung': 'quanly'})[0] == 403, r1)
    ok('V2', 'Quản trị nhân sự không đổi được tên đăng nhập, không khóa được Quản lý dự án', r2b == Q.ten and r3[0] == 403, (r2[0], r2b != Q.ten, r3[0]))
    s, d = H.p('/tt/api/nhan-su/luu', ten='Phụ', ten_dang_nhap='phu-' + dau + '@thu.vn', mat_khau=mk, du_an={'an-cung': 'giam_doc', 'msmile': 'giam_doc'})
    k = Nguoi('phu-' + dau + '@thu.vn', mk).g(AC + 'khach')[1].get('tong') if s == 200 else 0
    ok('V2', 'Quản trị nhân sự không tự lập được tài khoản đọc hết khách', not k, f'tài khoản Giám đốc tự lập đọc được {k} khách')

    # 11. Google Sheet, trong tiến trình riêng, không ra mạng
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', THU_SHEET], cwd=os.path.join(may.goc, 'loi'), capture_output=True, text=True, encoding='utf-8',
                       env={**may.mt, 'CRM_DU_AN': os.path.join(may.da, 'an-cung'), 'CRM_DB': os.path.join(may.tam, 'sheet', 'crm.db'), 'NGUON_DB': os.path.join(may.dl, 'an-cung', 'crm.db')})
    x = next((json.loads(z[2:]) for z in r.stdout.splitlines() if z.startswith('@@')), None)
    ok('?', 'phần thử Google Sheet chạy được', x, r.stderr[-500:])
    if x:
        ok('N?', 'SSRF: 14 link giả Google bị từ chối, chuyển hướng ra ngoài Google bị dừng', not x['link_lot'] and not x['chuyen_lot'], (x['link_lot'], x['chuyen_lot']))
        ok('V1', 'lịch tự lấy Sheet không tự duyệt bài thay quản lý', x['tt_tu_dong'] not in ('Đã duyệt', 'Đã đăng'), 'bài mới trong Sheet vào CRM ở: ' + x['tt_tu_dong'])
        ok('V?', 'người không có quyền duyệt nạp Sheet thì bài vào Chờ duyệt', x['tt_mkt'] in ('Chờ duyệt', 'Chưa đăng'), x['tt_mkt'])
        ok('L6', 'khóa Apps Script đang dùng không bị gửi tới link mới do người khác dán', not x['lo_khoa'], 'khóa đang dùng đã gửi tới link lạ')

    # 11b. Cổng đối tác: hai phía không dùng lẫn phiên. Luồng đầy đủ với dự án Dịch vụ thật: trung_tam/kiem/doi_tac_kiem.py
    dc = lay_route(may, 'dt')
    r = [goi(None, m, p)[0] for m, p, _ in dc]
    ok('N?', 'cổng đối tác: mới cài thì tắt, mọi đường 404', set(r) == {404}, r)
    chu.p('/tt/api/doi-tac/cong', bat=True)
    r = [(m, p, goi(None, m, p)[0], goi(chu.tk, m, p)[0], goi(None, m, p, dau={'Cookie': f'dt{CONG}={chu.tk}'})[0]) for m, p, mo in dc if not mo]
    ok('N?', f'cổng đối tác: {len(r)} đường đóng đều 401, kể cả khi mang phiên của Chủ hệ thống', r and all(x[2:] == (401, 401, 401) for x in r), r)
    r = goi(chu.tk, 'GET', '/dt/api/toi', dau={'Cookie': f'hp{CONG}={chu.tk}; dt{CONG}={chu.tk}'})
    ok('N?', 'cổng đối tác: phiên nhân viên không được nhận là khách', js(r) == {'user': None, 'du_an': []}, r[1][:200])
    r = [(ai.ten, da, viec, x) for ai in (A, C, N['giam_doc'], N['truong_nhom']) for da in ('an-cung', 'msmile', 'khong-co') for viec in ('moi', 'thu-hoi', 'tien') if (x := ai.p('/tt/api/doi-tac/' + viec, da=da, dt=1, bat=True)[0]) not in (403, 404)]
    ok('N?', 'cổng đối tác: người không phải Chủ, Quản lý dự án không tạo, thu hồi được link', not r, r)
    ma = [goi(None, 'POST', '/dt/api/vao', {'ten_dang_nhap': f'khach-{dau}@thu.vn', 'mat_khau': f'sai{i}'}, ip='203.0.113.201')[0] for i in range(10)]
    ok('N?', 'cổng đối tác: dò mật khẩu bị chặn sau 8 lần', ma == [401] * 8 + [429] * 2, ma)
    ma = [goi(None, 'POST', '/dt/api/moi/xem', {'ma': secrets.token_urlsafe(32)}, ip='203.0.113.202')[0] for _ in range(32)]
    ok('N?', 'cổng đối tác: thử link mời bừa bị chặn', set(ma[:30]) == {404} and ma[-1] == 429, ma)

    # 12. Cửa vào: theo nước, tên máy, mã giao diện, tệp nguồn
    cua_la.ke_ngoai(sys.modules[__name__], may, chu, A)

    # 13. Dò mật khẩu: để cuối. Giả như đi qua Caddy nên mỗi lần đổi được địa chỉ
    ten, ma = B2.ten, []
    for i in range(10):
        ma.append(goi(None, 'POST', '/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': f'sai{i}'}, ip='203.0.113.1')[0])
    ok('N?', 'sai 8 lần cùng máy, cùng tên thì bị chặn', ma == [401] * 8 + [429] * 2, ma)
    r = goi(None, 'POST', '/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': 'sai'}, ip='9.9.9.9, 203.0.113.1')[0]
    ok('N?', 'tự bịa X-Forwarded-For phía trước không thoát được chặn', r == 429, r)
    ma = song([lambda i=i: goi(None, 'POST', '/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': f'sai{i}'}, ip=f'203.0.113.{10 + i // 7}')[0] for i in range(42)])
    ok('V4', 'dò một tài khoản từ nhiều địa chỉ cũng bị chặn', 429 in ma, f'{ma.count(401)}/42 lần thử từ 6 địa chỉ đều được xét')
    nk = may.hoi('trung-tam', "SELECT COUNT(*) n FROM nhat_ky WHERE viec LIKE '%sai%' OR viec LIKE '%không đúng%' OR viec LIKE '%Đăng nhập hỏng%'")[0]['n']
    ok('L3', 'nhật ký có ghi lượt đăng nhập sai', nk > 0, '51 lượt sai, không có dòng nào')
    hai, lau = ('quantri', 'khong-co-ai-' + dau), []
    do = {ten: [] for ten in hai}
    for i in range(15):  # xen kẽ hai tên, máy bận lúc nào thì cả hai cùng chịu
        for ten in hai if i % 2 else hai[::-1]:
            z = time.perf_counter()
            ma1 = goi(None, 'POST', '/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': 'sai'}, ip=f'203.0.113.{60 + i}')[0]
            assert ma1 == 401, ma1
            do[ten].append(time.perf_counter() - z)
    lau = [sorted(do[ten])[7] for ten in hai]
    ok('L?', 'không đoán được tên đăng nhập qua thời gian trả lời', abs(lau[0] - lau[1]) < .3 * max(lau), [round(x * 1000) for x in lau])
    print('giữa 15 lượt, có tên và không có tên (ms):', [round(x * 1000) for x in lau])

    # 13. Nhật ký lỗi có lộ dữ liệu không, còn lại gì sau khi xóa khách
    s, d = chu.p(AC + 'khach/luu', name='Can Xoa ' + dau, phone=(sx := next(so_moi)))
    s, _ = chu.p(AC + 'khach/xoa', id=d.get('id'))
    con = [b['name'] for b in may.hoi('an-cung', "SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite%'") if any(sx in str(r.values()) for r in may.hoi('an-cung', f"SELECT * FROM {b['name']} ORDER BY {'1' if 'WITHOUT ROWID' in b['sql'].upper() else 'rowid'} DESC LIMIT 50"))] if s == 200 else ['chưa xóa được']
    ok('L4', 'xóa khách thì không còn tên, số trong CSDL', not con, con)
    lot = []
    for g_, _, fs in os.walk(may.dl):
        for f in fs:
            if f.endswith('.log') or 'nhat-ky-chay' in g_:
                t = open(os.path.join(g_, f), 'rb').read()
                if CH['b']['sdt'].encode() in t or mk.encode() in t or mk_mau.encode() in t or A.tk.encode() in t:
                    lot.append(f)
    ok('V?', 'tệp nhật ký lỗi không có số khách, mật khẩu, mã phiên', not lot, lot)


THU_SHEET = r'''
import json, os, sys, sqlite3, urllib.request
sys.path.insert(0, '.')
os.makedirs(os.path.dirname(os.environ['CRM_DB']), exist_ok=True)
a, b = sqlite3.connect('file:' + os.environ['NGUON_DB'].replace(os.sep, '/') + '?mode=ro', uri=True), sqlite3.connect(os.environ['CRM_DB'])
a.backup(b); a.close(); b.close()
import server
from crm import google_sheet as gs, core, mkt_sheet, quyen
from crm.core import Loi
def cam(*a, **k): raise AssertionError('không được ra mạng')
gs._mo.open = cam
urllib.request.urlopen = cam
I = 'a' * 40
xau = [f'http://127.0.0.1:{os.environ["HP_PORT"]}/', 'https://169.254.169.254/latest/meta-data', 'file:///etc/passwd', 'http://docs.google.com/spreadsheets/d/' + I, 'https://docs.google.com@a.vn/spreadsheets/d/' + I,
       'https://docs.google.com.a.vn/spreadsheets/d/' + I, 'https://a.vn/https://docs.google.com/spreadsheets/d/' + I, 'https://docs.google.com:22/spreadsheets/d/' + I, 'https://docs.google.com/spreadsheets/d/../../x',
       'https://script.google.com.a.vn/macros/s/' + I + '/exec', 'https://script.google.com/macros/s/' + I + '/exec?x=http://a.vn', 'https://script.google.com/macros/s/' + I + '/exec/../../x', 'gopher://docs.google.com/', 'https://DOCS.google.com\\@a.vn/spreadsheets/d/' + I]
lot = []
for l in xau:
    try: lot.append((l, gs.doc_link(l)))
    except Loi: pass
ch, lot2 = gs._Chuyen(), []
for u in ('http://127.0.0.1/', 'https://127.0.0.1/', 'http://x.googleusercontent.com/', 'https://x.googleusercontent.com.a.vn/', 'https://googleusercontent.com@a.vn/', 'https://x.googleusercontent.com:22/', 'https://a.vn/#.googleusercontent.com', 'file:///etc/passwd', 'https://agoogleusercontent.com/'):
    try: ch.redirect_request(urllib.request.Request('https://docs.google.com/'), None, 302, '', {}, u); lot2.append(u)
    except Loi: pass
db = core.db()
def nap(vai, ten, stt):
    u = dict(db.execute("SELECT * FROM users WHERE active=1 ORDER BY id LIMIT 1").fetchone()); u['quyen'] = quyen.cua(db, vai)
    dl = {'yt': None, 'bd': [dict(chu_de=ten, link='https://drive.google.com/file/d/aaaaaaaaaaa' + stt + '/view', stt=stt, giai_doan='', nhanh='', muc_tieu='', loai='', ghi_chu='',
          kenh=[dict(ten='Trang ' + ten, nen='facebook', caption='Nội dung lành', tieu_de='', dsp='', cai_dat='', hen='2026-12-30T10:00', tt='Đã duyệt', dang='')])]}
    mkt_sheet._chay(db, u, dl, True)
    r = db.execute('SELECT d.trang_thai FROM mkt_dang d JOIN mkt_bai b ON b.id=d.bai_id WHERE b.chu_de=?', (ten,)).fetchone()
    db.commit()
    return r[0]
def tu_dong(ten, stt):
    # Đúng đường lịch tự lấy đi: quản lý nối Sheet, luồng nền gọi gs.tu_lay. Chỉ thay phần tải và đọc tệp
    u = db.execute("SELECT id FROM users WHERE role='quanly' AND active=1 ORDER BY id LIMIT 1").fetchone()[0]
    dl = {'yt': None, 'bd': [dict(chu_de=ten, link='https://drive.google.com/file/d/aaaaaaaaaaa' + stt + '/view', stt=stt, giai_doan='', nhanh='', muc_tieu='', loai='', ghi_chu='',
          kenh=[dict(ten='Trang ' + ten, nen='facebook', caption='Nội dung lành', tieu_de='', dsp='', cai_dat='', hen='2026-12-30T10:00', tt='Đã duyệt', dang='')])]}
    cu_tai, cu_doc = gs._tai_thu_khoa, gs.NGUON['mkt_bai'].doc
    gs._tai_thu_khoa, gs.NGUON['mkt_bai'].doc = (lambda kieu, link, khoa: (None, 'Sheet thử', '')), (lambda nguon: dl)
    gs._ghi('mkt_bai', link='https://docs.google.com/spreadsheets/d/' + I + '/export?format=xlsx', kieu='chung', bat='gio', nguoi=u)
    try: gs.tu_lay('mkt_bai')
    finally: gs._tai_thu_khoa, gs.NGUON['mkt_bai'].doc = cu_tai, cu_doc
    return db.execute('SELECT d.trang_thai FROM mkt_dang d JOIN mkt_bai b ON b.id=d.bai_id WHERE b.chu_de=?', (ten,)).fetchone()[0]
tt1, tt2 = tu_dong('thu tu dong', '901'), nap('marketing', 'bai cua mkt', '902')
nhan = []
def tai(link, than=None):
    nhan.append((link, json.loads(than)['khoa'] if than else '')); return b'{"loi":"khoa"}', ''
gs._tai = tai
gs._ghi('khach', link='https://script.google.com/macros/s/' + I + '/exec', kieu='rieng', khoa='KHOA_DANG_DUNG')
class X: pass
x = X(); x.body = dict(loai='khach', link='https://script.google.com/macros/s/' + 'k' * 40 + '/exec'); x.q = {}; x.user = dict(id=1); x.co = lambda *k: True; x.db = db
core.LOCK.acquire()
try: gs.xem(x)
except Loi: pass
print('@@' + json.dumps(dict(link_lot=lot, chuyen_lot=lot2, tt_tu_dong=tt1, tt_mkt=tt2, lo_khoa=any(k == 'KHOA_DANG_DUNG' and 'kkkk' in l for l, k in nhan))))
os._exit(0) if not sys.stdout.flush() else None
'''

if __name__ == '__main__':
    main()
