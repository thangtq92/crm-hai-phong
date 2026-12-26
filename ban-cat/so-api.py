"""So mọi API đọc giữa hai bản mã trên cùng dữ liệu mẫu: mã trả về và nội dung phải giống hệt.
Dùng: python so-api.py <bản cũ> <bản mới> <thư mục trong scratchpad>"""
import datetime as dt, glob, hashlib, http.cookiejar, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
CU, MOI, T = map(os.path.abspath, sys.argv[1:4]); assert 'scratchpad' in T.lower()
W = r'C:\Users\ADMIN\Desktop\AGENT\slide-crm-hai-phong'; mk = open(W + r'\mat-khau-thu.txt', encoding='utf-8').read().strip()
nay = dt.date.today(); KY = [(nay.replace(day=1), nay), (nay - dt.timedelta(364), nay)]
def duong(b, *noi):
    s = set()
    for n in noi:
        for f in glob.glob(os.path.join(b, n, '**', '*.py'), recursive=True):
            if 'kiem' not in f: s |= set(re.findall(r"@route\('GET',\s*'(/api/[^']+)'", open(f, encoding='utf-8').read()))
    return sorted(s)
class May:
    def __init__(s, b, cong):
        s.u = f'http://127.0.0.1:{cong}'; dl = os.path.join(T, str(cong)); shutil.rmtree(dl, ignore_errors=True); shutil.copytree(W + r'\du-lieu', dl)
        s.p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(b, 'chay.py')], cwd=b, stdout=open(os.path.join(T, f'{cong}.txt'), 'w'), stderr=subprocess.STDOUT,
            env={**os.environ, 'HP_PORT': str(cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': dl, 'HP_DU_AN': os.path.join(b, 'du_an'), 'PYTHONUTF8': '1'})
    def vao(s, ten):
        s.o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        for _ in range(100):
            try: return s.o.open(urllib.request.Request(s.u + '/tt/api/vao', json.dumps(dict(ten_dang_nhap=ten, mat_khau=mk)).encode(), {'X-CRM': '1', 'Content-Type': 'application/json'}), timeout=5).status
            except (urllib.error.URLError, ConnectionError) as e:
                if isinstance(e, urllib.error.HTTPError) and e.code < 500: raise
                time.sleep(.3)
    def lay(s, d):
        try: r = s.o.open(urllib.request.Request(s.u + d, headers={'X-CRM': '1'}), timeout=40); return r.status, r.read()
        except urllib.error.HTTPError as e: return e.code, e.read()
def sach(b): return re.sub(rb'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', b'GIO', b)
os.makedirs(T, exist_ok=True); a, b = May(CU, 8861), May(MOI, 8862); lech = n = ok = 0; cham = []
try:
    for vai in ('quantri', 'mau-a', 'mau-c'):
        a.vao(vai); b.vao(vai)
        for m in (a, b):  # Trung tâm nhận đăng nhập trước khi dự án mở xong
            for da in ('an-cung', 'msmile'):
                for _ in range(100):
                    if m.lay(f'/{da}/api/me')[0] != 503: break
                    time.sleep(.2)
        for da in ('an-cung', 'msmile'):
            if (vai, da) in (('mau-a', 'msmile'), ('mau-c', 'an-cung')): continue
            for d in duong(MOI, 'loi', r'du_an\msmile' if da == 'msmile' else r'du_an\an-cung'):
                if re.search('sao_luu|xuat|mau_nhap', d): continue
                for tu, den in KY:
                    q = f'/{da}{d}?' + urllib.parse.urlencode(dict(tu=tu, den=den)); t0 = time.time(); x = a.lay(q); t1 = time.time(); y = b.lay(q); t2 = time.time()
                    n += 1; ok += x[0] == 200
                    if (x[0], sach(x[1])) != (y[0], sach(y[1])): lech += 1; print('LỆCH', vai, q, x[0], y[0], len(x[1]), len(y[1]))
finally: a.p.terminate(); b.p.terminate()
print(f'{n} lượt, {ok} lượt có số liệu, {lech} lệch')
