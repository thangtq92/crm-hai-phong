"""Tiến trình phụ: không mở bằng preexec_fn (từng kẹt mãi, giữ cổng mạng của máy chủ), và vẫn chạy ở mức ưu tiên thấp.
Chạy: python -X utf8 -B trung_tam/kiem/uu_tien_kiem.py"""
import ast
import os
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TT = os.path.join(GOC, 'trung_tam')
sys.path.insert(0, TT)
import uu_tien  # noqa: E402

CAM = 'preexec' + '_fn'
# Chạy tệp y như Trung tâm mở nó, lúc sắp thoát thì tự báo mức ưu tiên
CHAY = '''import atexit, os, runpy, sys
atexit.register(lambda: print('MUC', os.getpriority(os.PRIO_PROCESS, 0), file=sys.stderr))
sys.argv = sys.argv[1:]
if sys.argv[0].endswith('.py'):
    sys.path[0] = os.path.dirname(sys.argv[0])
(runpy.run_path if sys.argv[0].endswith('.py') else runpy.run_module)(sys.argv[0], run_name='__main__')
'''
hong = dat = 0


def kt(ten, ok, them=''):
    global hong, dat
    dat, hong = dat + bool(ok), hong + (not ok)
    print(('  đạt   ' if ok else '  SAI   ') + ten, '' if ok else them)


def cho_cam(chu):
    """[số dòng] có dùng preexec_fn: tham số viết thẳng, hoặc khóa trong dict. Chữ trong ghi chú thì không tính."""
    return sorted({n.lineno for n in ast.walk(ast.parse(chu))
                   if isinstance(n, ast.keyword) and n.arg == CAM or isinstance(n, ast.Constant) and n.value == CAM})


def cac_tep():
    yield os.path.join(GOC, 'chay.py')
    for g in ('trung_tam', 'loi', 'ban-cat', 'du_an'):
        for d, con, ten in os.walk(os.path.join(GOC, g)):
            con[:] = [c for c in con if c != '__pycache__' and not c.startswith('.')]
            yield from (os.path.join(d, t) for t in ten if t.endswith('.py'))


kt('phép soi bắt được cả hai cách viết, bỏ qua ghi chú', cho_cam(f'"""Không dùng {CAM}"""\nPopen(a, {CAM}=f)\nb = {{"{CAM}": f}}  # {CAM}') == [2, 3])
sai, so = [], 0
for t in cac_tep():
    if os.path.isfile(t):
        with open(t, encoding='utf-8-sig') as f:
            sai += [f'{os.path.relpath(t, GOC)}:{d}' for d in cho_cam(f.read())]
        so += 1
kt(f'không tệp nào trong {so} tệp mã mở tiến trình bằng {CAM}', so > 100 and not sai, sai)

if os.name == 'nt':
    kt('Windows: mở với ưu tiên thấp, không hiện cửa sổ', uu_tien.MO == {'creationflags': 0x08004000}, uu_tien.MO)
else:
    kt('Linux: không thêm gì lúc mở', uu_tien.MO == {}, uu_tien.MO)
    nen_ = os.getpriority(os.PRIO_PROCESS, 0)
    with tempfile.TemporaryDirectory() as tam:
        ma = os.path.join(tam, 'ma')
        os.makedirs(os.path.join(tam, 'du-lieu', 'trung-tam'))
        os.makedirs(ma)
        with open(os.path.join(ma, 'a.py'), 'w', encoding='utf-8') as f:
            f.write('a = 1\n')
        for ten, lenh in (('sao lưu', ['trung_tam.kho_sao', '7', '7']), ('đọc cấu trúc mã', [os.path.join(TT, 'ct_quet.py'), ma]),
                          ('dựng chỉ mục mã', [os.path.join(TT, 'pl_nhom_quet.py')]), ('đếm chất lượng mã', [os.path.join(TT, 'ra_ma.py'), ma])):
            r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', CHAY, *lenh], cwd=GOC, stdin=subprocess.DEVNULL, capture_output=True, timeout=120,
                               env={**os.environ, 'HP_DU_LIEU': os.path.join(tam, 'du-lieu')})
            loi = r.stderr.decode('utf-8', 'replace')
            kt(f'tiến trình {ten} chạy xong, ở ưu tiên thấp', r.returncode == 0 and f'MUC {min(19, nen_ + uu_tien.MUC)}\n' in loi, (r.returncode, loi[-400:]))
    kt('Trung tâm vẫn giữ mức ưu tiên của mình', os.getpriority(os.PRIO_PROCESS, 0) == nen_)

print(f'uu_tien_kiem.py: {dat}/{dat + hong} đạt')
sys.exit(1 if hong else 0)
