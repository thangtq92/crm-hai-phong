"""Kiểm phần nhớ kết quả theo bài (nho_kiem.py, theo-doc/sitecustomize.py) và phần soi máy (soi_may.py). Mọi thứ nằm trong thư mục tạm.
Chạy: python -X utf8 -B ban-cat/kiem-nho-kiem.py"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import chay_kiem as CK  # noqa: E402
import nho_kiem  # noqa: E402
import ph_so  # noqa: E402
import soi_may  # noqa: E402

T = tempfile.mkdtemp(prefix='thu-nho-')
C, DEM = os.path.join(T, 'chinh'), os.path.join(T, 'dem')
kq = [0, 0]


def kt(ten, dung, ct=''):
    kq[not dung] += 1
    print(('  đạt  ' if dung else '  HỎNG ') + ten, '' if dung else '\n' + str(ct)[-1500:], flush=True)


def w(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)


DAU = f"import sys, os, subprocess\nopen(os.path.join({DEM!r}, os.path.basename(sys.argv[0])), 'w').close()\nG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nsys.path.insert(0, G)\n"
BAI = {  # tên tệp: ruột bài kiểm
    'nap': "from loi import a\nprint('1/1 đạt')\n",
    'doc': "open(os.path.join(G, 'loi', 'trang.js')).read()\nprint('2/2 đạt')\n",
    'may': "r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', 'from loi import b; print(b.x)'], cwd=G, env={**os.environ, 'Z': '1'}, capture_output=True, text=True)\nassert r.stdout.strip(), r.stderr\nprint('3/3 đạt')\n",
    'tat': "p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', '-c', 'from loi import b; print(1, flush=True); import time; time.sleep(60)'], cwd=G, stdout=subprocess.PIPE)\np.stdout.readline(); p.kill()\nprint('1/1 đạt')\n",
    'chep': "import shutil, tempfile\nt = tempfile.mkdtemp(); shutil.copytree(os.path.join(G, 'trung_tam'), os.path.join(t, 'x')); shutil.rmtree(t)\nprint('1/1 đạt')\n",
    'ngoai': "subprocess.run(['cmd', '/c', 'exit 0'])\nprint('1/1 đạt')\n",
    'tach': "subprocess.run([sys.executable, '-I', '-c', '1'])\nprint('1/1 đạt')\n",
    'la': "subprocess.run([sys.executable, '-c', '1'], env={k: v for k, v in os.environ.items() if not k.startswith('HP_')})\nprint('1/1 đạt')\n",
    'kho': "import sqlite3\nc = sqlite3.connect('file:' + os.path.join(G, 'loi', 'k.db').replace(os.sep, '/') + '?mode=rwc', uri=True); c.close()\nprint('1/1 đạt')\n",
    'hong': "from loi import c\nif c.x == 'HONG': print('HỎNG  số sai'); sys.exit(1)\nprint('4/4 đạt')\n"}
MA = {'loi/__init__.py': '', 'loi/a.py': 'x = 1\n', 'loi/b.py': 'x = 2\n', 'loi/c.py': "x = 'HONG'\n", 'loi/trang.js': 'let x = 1\n', 'trung_tam/t.py': 'x = 5\n'}


def luot(ten, bo=None, so=None, dung=False, gio=None, **doi):
    """Một lượt kiểm trên một bản mã mới chép ra, như chot.py. doi: tệp đổi. Trả (bài đã chạy thật, chữ in ra, Nho, kết quả)."""
    for k, v in doi.items():
        MA[k.replace('__', '/').replace('_dot_', '.')] = v
    b = os.path.join(C, 'ban-cat', 'chot-' + ten)
    for f, s in MA.items():
        w(os.path.join(b, f), s)
    for f, s in BAI.items():
        w(os.path.join(b, 'kiem', f + '.py'), DAU + s)
    shutil.rmtree(DEM, ignore_errors=True)  # mỗi bài đã chạy để lại một tệp mang tên nó
    os.makedirs(DEM)
    moi = CK.dich_san(os.path.join(C, 'ban-cat', '.pyc'), os.path.join(b, 'loi'))
    os.environ.update(moi)
    n = nho_kiem.Nho(os.path.join(C, 'ban-cat', 'nho.json'), b, b, C, '3.14')
    ds = [CK.Bo(t, [sys.executable, '-X', 'utf8', '-B', os.path.join(b, 'kiem', t + '.py')], b, mot_minh=t == 'nap' and gio == 'do') for t in bo or BAI]
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        r = CK.chay_va_bao(ds, so, dung_som=dung, nho=n)
    n.dong()
    return sorted(x[:-3] for x in os.listdir(DEM)), ra.getvalue(), n, r


try:
    HET, MU = sorted(BAI), ['kho', 'la', 'ngoai', 'tach']
    d, chu, n, r = luot('1')
    kt('lượt đầu: chạy hết, một bài hỏng', d == HET and r[1] == ['hong'], (d, chu))
    kt('bài gọi chương trình ngoài, python tách môi trường, đọc kho dữ liệu: ghi rõ là không nhớ', sorted(n.mu) == MU, n.mu)
    d, chu, n, r = luot('2')
    kt('mã không đổi: chỉ chạy lại bài hỏng và bài không theo dõi được', d == sorted(['hong', *MU]), d)
    d, chu, n, r = luot('3', loi__c_dot_py='x = 3\n')
    kt('sửa chỗ hỏng: chạy lại bài hỏng, không kéo theo bài khác', d == sorted(['hong', *MU]) and not r[1] and 'dùng lại kết quả' in chu, (d, chu))
    d, *_ = luot('4', loi__b_dot_py='x = 22\n')
    kt('đổi tệp mà máy thử con nạp (kể cả máy bị tắt ngang): bài mở máy đó chạy lại', d == sorted(['may', 'tat', *MU]), d)
    d, *_ = luot('5', loi__trang_dot_js='let x = 2\n')
    kt('đổi tệp js: chỉ bài đọc tệp đó', d == sorted(['doc', *MU]), d)
    d, *_ = luot('6', trung_tam__t_dot_py='x = 6\n')
    kt('bài chép cả thư mục: đổi một tệp trong đó là chạy lại', d == sorted(['chep', *MU]), d)
    BAI['nap'] += '# thêm\n'
    d, *_ = luot('7')
    kt('sửa chính bài kiểm: chạy lại bài đó', d == sorted(['nap', *MU]), d)
    d, *_ = luot('8', loi__moi_dot_py='')
    kt('thêm một tệp mã: chạy lại hết', d == HET, d)
    d, *_ = luot('9', loi__a_dot_py='x = 9\n')
    d, *_ = luot('10', loi__a_dot_py='x = 1\n')
    kt('quay về mã cũ còn nhớ: dùng lại được', d == MU, d)
    d, *_ = luot('11', gio='do')
    kt('bài đo tốc độ: không gắn theo dõi, luôn chạy lại', 'nap' in d, d)
    so = ph_so.So(os.path.join(T, 'a' * 40 + '-' + 'b' * 12 + '.json'))
    d, *_ = luot('12', bo=['doc', 'may', 'hong'], so=so)
    kt('sổ theo cây: ghi bài dùng lại kèm số phép và lúc đạt thật', d == [] and so.phep() == 9 and sorted(so.dung_lai()) == ['doc', 'hong', 'may'], (d, so.d))
    tep = os.path.join(C, 'ban-cat', 'nho.json')
    with open(tep, encoding='utf-8') as f:
        g = json.load(f)
    g['bai']['doc'][0]['phep'] = 99
    w(tep, json.dumps(g))
    d, *_ = luot('13')
    kt('sửa tay tệp nhớ: bỏ hết, chạy lại từ đầu', d == HET, d)
    that, time.time = time.time, lambda: that() + 13 * 3600
    try:
        d, *_ = luot('14', bo=['doc'])
    finally:
        time.time = that
    kt('quá 12 giờ: chạy lại', d == ['doc'], d)
    b = CK.Bo('soi', [sys.executable, '-c', "print('7/7 đạt')"], T, soi=True)
    with contextlib.redirect_stdout(io.StringIO()):
        CK.chay_va_bao([b], so)
    kt('bộ chỉ soi trước: không vào sổ, không cộng số phép', so.phep() == 9 and not so.dat('soi'), so.d)

    # ---------- Soi máy ----------
    def soi(cpu, **k):
        ra, i = [], iter(cpu)
        return soi_may.cho(ra.append, do=lambda: next(i), ke=lambda: [('python bao_mat.py (việc khac)', 41.0)], ngu=lambda s: None, **k), ra
    kt('máy rảnh: chạy luôn, không in gì', soi([20]) == (True, []))
    r = soi([85, 90, 40, 70, 30, 20])
    kt('máy bận: nói rõ ai chiếm, chờ tới khi rảnh hai lần liền', r[0] and 'python bao_mat.py (việc khac) 41%' in r[1][0] and 'Máy đã rảnh' in r[1][-1], r)
    r = soi([95] * 99, toi_da=100)
    kt('bận mãi: hết giờ chờ thì chạy và nói trước là phép đo giờ có thể hỏng oan', r[0] is False and 'Máy vẫn bận' in r[1][-1], r)
    x = soi_may.ten_goi('python', r'"C:\py\python.exe" C:\a\crm-viec\ngay-cong\ban-cat\chot.py --mat-khau abc123')
    kt('tên chương trình: có tệp, có việc, không lộ phần còn lại của dòng lệnh', x == 'python chot.py (việc ngay-cong)', x)
    kt('đo CPU thật ra số hợp lý', 0 <= soi_may.do_cpu(1) <= 100)
    kt('nhóm lõi cần soi trước', CK.nhom_doi(['loi/kiem/don_ds.py', 'loi/crm/api_viec.py', 'loi/web/js/don-ds.js', 'trung_tam/viec.py', 'loi/crm/x.py'], ['viec', 'don_ds', 'x1']) == ['don_ds', 'viec'])
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f'{kq[0]}/{sum(kq)} đạt')
sys.exit(bool(kq[1]))
