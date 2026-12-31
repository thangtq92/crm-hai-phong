"""Kiểm chốt chặn gộp việc CRM tự giao: nhánh làm việc tự giao mà chủ dự án chưa cho lên bản thì lệnh gộp từ chối, kể cả khi nhánh không tự khai. Kho giả, CRM giả, không gọi mạng.
Chạy: python3 -X utf8 -B trung_tam/kiem/chan_tu_giao_kiem.py"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import urllib.error

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, 'ban-cat'))
if os.name != 'nt':
    sys.modules['msvcrt'] = types.SimpleNamespace(locking=lambda *a: None, LK_LOCK=1, LK_NBLCK=1, LK_UNLCK=0)  # viec.py viết cho Windows, ở đây chỉ thử phần từ chối
import chan_tu_giao as C  # noqa: E402
import doc_yeu_cau as D  # noqa: E402
import viec as V  # noqa: E402

kq = [0, 0]


def kt(ten, dung, xem=''):
    kq[not dung] += 1
    if not dung:
        print('  SAI  ', ten, str(xem)[:700])


with tempfile.TemporaryDirectory(prefix='chan-tu-giao-') as T:
    def g(*a):
        r = subprocess.run(['git', '-C', T, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], capture_output=True, text=True, encoding='utf-8')
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def ghi(ten, ds):
        p = os.path.join(T, C.SO, ten)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(ds if isinstance(ds, str) else json.dumps(ds, ensure_ascii=False))

    def nhanh(ten, ds=None, loi='sửa', tep='2027-01-01-lc.json'):
        g('checkout', '-q', '-B', ten, 'main')
        ghi(tep, ds if ds is not None else [])
        g('add', '-A')
        g('commit', '-q', '--allow-empty', '-m', loi)

    def crm(*cho):
        return lambda: json.dumps({'ds': [], 'tu_giao_cho': list(cho)}).encode()

    def dut():
        raise urllib.error.URLError('không có mạng')
    g('init', '-q', '-b', 'main')
    ghi('cu.json', [{'id': 'a', 'duyet': ['YC-7'], 'tt': 'dang'}, {'id': 'b', 'duyet': ['YC-8']}])
    g('add', '-A')
    g('commit', '-q', '-m', 'đầu')

    hoi = []
    nhanh('viec/lc-thuong')
    kt('nhánh không có mã việc nào thì không cần hỏi CRM', C.ly_do(T, 'viec/lc-thuong', hoi=lambda: hoi.append(1)) == '' and not hoi)
    nhanh('viec/lc-a', [{'id': 'x', 'duyet': ['YC-12', 'YC-15']}])
    ly = C.ly_do(T, 'viec/lc-a', hoi=crm('YC-12', 'YC-99'))
    kt('Sổ mang mã tự giao chưa cho lên thì từ chối, nêu đúng mã', 'YC-12' in ly and 'YC-15' not in ly and 'YC-99' not in ly and 'Cho lên bản' in ly, ly)
    kt('chủ dự án đã cho lên thì qua', C.ly_do(T, 'viec/lc-a', hoi=crm('YC-99')) == '')
    kt('mã gần giống không bị nhầm', C.ly_do(T, 'viec/lc-a', hoi=crm('YC-1', 'YC-120')) == '')
    kt('không hỏi được CRM thì dừng, không đoán', all('không hỏi được CRM' in C.ly_do(T, 'viec/lc-a', hoi=h) for h in (dut, lambda: b'<html>', lambda: b'[]', lambda: b'{}')))
    kt('máy không có khóa: phải nêu đủ từng mã đã tự xem', 'YC-15' in C.ly_do(T, '', hoi=dut, khong=['YC-12']) and C.ly_do(T, '', hoi=dut, khong=['YC-12', 'YC-15']) == '')
    kt('đọc được CRM thì lời khai đó không có tác dụng', 'YC-12' in C.ly_do(T, '', hoi=crm('YC-12'), khong=['YC-12', 'YC-15']))
    kt('CRM bản trước chưa có việc tự giao thì không chặn oan', C.ly_do(T, 'viec/lc-a', hoi=lambda: b'{"ds": []}') == '')
    nhanh('viec/lc-yc-12-sua')
    kt('quên khai trong Sổ vẫn bị bắt nhờ tên nhánh', 'YC-12' in C.ly_do(T, 'viec/lc-yc-12-sua', hoi=crm('YC-12')))
    nhanh('viec/lc-b', loi='Sửa theo YC-12')
    kt('quên khai trong Sổ vẫn bị bắt nhờ lời commit', 'YC-12' in C.ly_do(T, 'viec/lc-b', hoi=crm('YC-12')))
    nhanh('viec/lc-c', [{'id': 'a', 'duyet': ['YC-7'], 'tt': 'xong'}, {'id': 'b', 'duyet': ['YC-8']}], tep='cu.json')
    kt('chỉ tính dòng mới hoặc vừa sửa', C.cac_ma(T) == {'YC-7'}, C.cac_ma(T))
    g('checkout', '-q', 'main')
    kt('xét được nhánh khác mà không phải đứng ở đó', 'YC-12' in C.ly_do(T, dau='viec/lc-a', hoi=crm('YC-12')))
    kt('kho hỏng thì dừng', 'không đọc được nhánh' in C.ly_do(os.path.join(T, 'khong-co'), 'viec/lc-yc-1'))

    # viec.py gop thật sự đi qua chốt này trước khi kiểm, gộp
    g('checkout', '-q', 'viec/lc-a')
    da, cu = [], (V.dang_viec, V.Khoa, D.goi, os.getcwd())
    V.dang_viec = lambda: (T, 'viec/lc-a')

    class Dat:
        def __init__(self, *a):
            da.append('gop')
            raise RuntimeError('đã qua chốt')
    V.Khoa = Dat

    def gop(cho, **k):
        da.clear()
        D.goi = lambda *a, **b: crm(*cho)()
        try:
            V.gop(**k)
        except SystemExit as e:
            return str(e)
        except RuntimeError:
            return 'QUA'
    ra = gop(['YC-12'])
    kt('viec.py gop từ chối việc tự giao chưa cho lên, chưa đụng gì tới main', 'YC-12' in ra and 'dừng ở nhánh' in ra and not da, ra)
    kt('đã cho lên thì viec.py gop đi tiếp', gop([]) == 'QUA' and da == ['gop'])
    V.dang_viec, V.Khoa = cu[:2]
    with open(os.path.join(GOC, 'ban-cat', 'phat_hanh.py'), encoding='utf-8') as f:
        kt('phat_hanh.py cũng hỏi chốt này cho từng nhánh', "V.chan_tu_giao.ly_do(V.CHINH, f'viec/{t}', dau=f'viec/{t}'" in f.read())

    # doc_yeu_cau.py nói rõ
    D.goi = lambda *a, **b: json.dumps({'tong': 2, 'ds': [{'ma': 'YC-12', 'tu_giao': True, 'anh': []}, {'ma': 'YC-15', 'tu_giao': False, 'anh': []}]}).encode()
    ra, loi = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(ra), contextlib.redirect_stderr(loi):
        ma = D.main([])
    kt('lệnh đọc việc nói rõ việc nào tự giao, dừng ở nhánh; phần JSON vẫn đọc được', ma == 0 and 'VIỆC TỰ GIAO, DỪNG Ở NHÁNH: YC-12.' in loi.getvalue() and len(json.loads(ra.getvalue())) == 2, (loi.getvalue(), ra.getvalue()))
    D.goi = cu[2]

print(f'chan_tu_giao_kiem.py: {kq[0]}/{sum(kq)} đạt')
sys.exit(1 if kq[1] else 0)
