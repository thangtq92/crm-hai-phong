"""Kiểm khóa xếp hàng của bộ kiểm: hai lượt không chạy chồng nhau, lượt trước chết thì lượt sau đi tiếp, trên GitHub thì không chờ.
Chạy: python -X utf8 -B trung_tam/kiem/xep_hang_kiem.py"""
import os
import subprocess
import sys
import tempfile

if os.name == 'nt':
    print('xep_hang_kiem.py: 0/0 đạt, chỉ dùng trên Linux')
    sys.exit(0)
GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MA = """import sys; sys.path.insert(0, sys.argv[1]); import kiem_linux as K
f = K.xep_hang(tep=sys.argv[2]); print('VÀO', flush=True); sys.stdin.read()"""
MT = {k: v for k, v in os.environ.items() if k != 'GITHUB_ACTIONS'}
dat = tong = 0


def kt(ten, ok, them=''):
    global dat, tong
    tong += 1
    dat += bool(ok)
    print(('  đạt   ' if ok else '  SAI   ') + ten + ('' if ok else f'  {them}'))


def mo(tep, **them):
    return subprocess.Popen([sys.executable, '-X', 'utf8', '-B', '-c', MA, os.path.join(GOC, 'ban-cat'), tep], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8', env={**MT, **them})


sys.path.insert(0, os.path.join(GOC, 'ban-cat'))
import kiem_linux as K  # noqa: E402
with open(os.path.join(GOC, '.github', 'workflows', 'kiem.yml'), encoding='utf-8') as f:
    yml = f.read()
phan = list(K.danh_sach())
kt('GitHub chạy đủ mọi phần đã chia, ghi sổ đòi đúng số phần', all(f'{p},' in yml.replace(']', ',') and yml.count(f"kiem.outputs.{p.replace('-', '_')} ") == 2 for p in phan) and f"SO_PHAN: '{len(phan)}'" in yml, phan)
kt('bài chạy lệch nhiều so với bảng cân nặng thì được nhắc, lệch ít thì thôi', K.nang_cu([('cau_truc_kiem', 30), ('viec_dv_kiem', 60), ('bai_moi_kiem', 40), ('bai_nho_kiem', 12)]) == {'cau_truc_kiem': 30, 'bai_moi_kiem': 40})

with tempfile.TemporaryDirectory() as t:
    k = os.path.join(t, 'khoa')
    a = mo(k)
    kt('lượt đầu vào ngay', a.stdout.readline() == 'VÀO\n')
    b = mo(k)
    kt('lượt sau báo đang chờ, chưa vào', 'xếp hàng' in (d := b.stdout.readline()), d)
    a.kill()
    a.wait()
    d = [b.stdout.readline(), b.stdout.readline()]
    kt('lượt trước bị giết thì lượt sau vào tiếp', 'Tới lượt' in d[0] and d[1] == 'VÀO\n', d)
    c = mo(k, GITHUB_ACTIONS='true')
    kt('trên GitHub không chờ ai', c.stdout.readline() == 'VÀO\n')
    for p in (b, c):
        p.stdin.close()
        p.wait()
print(f'xep_hang_kiem.py: {dat}/{tong} đạt')
sys.exit(dat != tong)
