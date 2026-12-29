"""Kho mã công khai: quét mọi tệp trong kho xem có khóa, mã bí mật nào lọt vào không. Chỉ in tên tệp và số dòng, không in khóa.
Chạy: python -X utf8 -B trung_tam/kiem/lo_khoa_kiem.py"""
import os
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, 'ban-cat'))
from kiem_truoc import KHOA  # noqa: E402  một khuôn cho cả lúc sắp đẩy lẫn lúc quét

GIA = {'loi/kiem/chat.py', 'loi/kiem/chat_gia.py'}  # khóa bịa trong bài kiểm chat, ngắn hơn khóa thật
TEP_CAM = ('bi-mat', '.pem', '.p12', '.pfx', 'id_rsa', 'id_ed25519', '.env', '.xlsx', '.xls', '.db', '.sqlite')
hong = dat = 0


def kt(ten, ok, them=''):
    global hong, dat
    dat, hong = dat + bool(ok), hong + (not ok)
    print(('  đạt   ' if ok else '  SAI   ') + ten, '' if ok else them)


def soi(chu, tep=''):
    """[số dòng] có khóa. Khóa bịa ở tệp GIA chỉ được bỏ qua khi ngắn dưới 40 chữ."""
    return [i for i, d in enumerate(chu.split('\n'), 1) for m in KHOA.finditer(d) if not (tep in GIA and len(m[0]) < 40)]


r = subprocess.run(['git', '-C', GOC, 'ls-files', '-z'], capture_output=True)
ds = [t for t in r.stdout.decode('utf-8').split('\0') if t]
if not ds:  # bản đã cắt gói không có kho git
    print('lo_khoa_kiem.py: BỎ QUA, không phải kho git')
    sys.exit(0)
mau = 'sk-' + 'ant-api03-' + 'a1B2' * 20
kt('khuôn quét bắt được khóa thử', soi('x = 1\nk = "' + mau + '"') == [2] and soi(mau, 'loi/kiem/chat.py') == [1] and soi('gh' + 'p_' + 'a1' * 18) == [1])
thay, doc = [], 0
for t in ds:
    try:
        with open(os.path.join(GOC, t), encoding='utf-8') as f:
            chu = f.read()
    except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
        continue
    doc += 1
    thay += [f'{t}:{i}' for i in soi(chu, t)]
kt(f'{doc} tệp trong kho không có khóa', doc > 500 and not thay, thay[:10])
xau = [t for t in ds if os.path.basename(t).lower().startswith(('bi-mat', 'id_rsa', 'id_ed25519', '.env')) or t.lower().endswith(TEP_CAM)]
kt('không có tệp khóa, dữ liệu, Excel trong kho', not xau, xau[:10])
print(f'lo_khoa_kiem.py: {dat}/{dat + hong} đạt')
sys.exit(bool(hong))
