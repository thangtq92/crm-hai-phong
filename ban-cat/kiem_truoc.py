"""Kiểm nhanh trước khi đẩy: chỉ chạy các bài hay hỏng và các bài mang tên tệp vừa sửa, khoảng một, hai phút.
  python3 -X utf8 -B ban-cat/kiem_truoc.py               so với origin/main, tính cả tệp chưa commit
  python3 -X utf8 -B ban-cat/kiem_truoc.py --liet-ke     chỉ xem sẽ chạy bài nào
Đạt ở đây chưa phải là đạt: GitHub vẫn chạy trọn bộ và mới là nơi đóng dấu cho máy chủ. Lệnh này chỉ để khỏi đẩy lên rồi mới biết hỏng."""
import glob
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import kiem_linux as K

TT_LUON = ('kiem_tra', 'so_yeu_cau_kiem', 'suc_khoe_kiem', 'gio_nghi_kiem')  # gói tải, sổ, tên đường dễ hiểu, loại chuông: các chỗ GitHub hay báo hỏng
LOI_LUON = ('lop', 'ma_tran_quyen')  # gọi ngược lớp, API thiếu khai quyền
RONG = 12  # sửa đụng nhiều bài hơn chừng này thì để GitHub chạy, ở đây chỉ chạy bấy nhiêu và nói rõ


def da_sua():
    def git(*a):
        return subprocess.run(['git', '-c', 'core.quotePath=false', '-C', K.H, *a], capture_output=True, text=True, encoding='utf-8', check=True).stdout.splitlines()
    return sorted({*git('diff', '--name-only', 'origin/main...HEAD'), *git('diff', '--name-only', 'HEAD'), *git('ls-files', '--others', '--exclude-standard')})


def goc(tep):
    """api_don.py, don.js, don_kiem.py -> don"""
    return re.sub(r'^(api_|kiem_)|_kiem$', '', os.path.splitext(os.path.basename(tep))[0].replace('-', '_'))


def chon(tep):
    """([bộ], [bài bỏ bớt vì quá nhiều]). Bộ có dạng của kiem_linux.chay."""
    tt = [f for f in tep if f.startswith('trung_tam/')]
    loi = [f for f in tep if f.startswith(('loi/', 'du_an/'))]
    ds = K.danh_sach()
    ten_tt = {b[0].split(' ')[0]: b for b in ds['trung-tam'] if b[1] not in K.BO_QUA}
    ten_loi = {os.path.basename(f)[:-3] for f in glob.glob(os.path.join(K.H, 'loi', 'kiem', '*.py'))}
    a = [x for x in dict.fromkeys(goc(f) + '_kiem' for f in tt) if x in ten_tt and x not in TT_LUON]
    b = [x for x in dict.fromkeys(goc(f) for f in loi) if x in ten_loi and x not in LOI_LUON]
    bot = a[RONG:] + b[RONG:]
    bo = [ten_tt[x] for x in ((*TT_LUON, *a[:RONG]) if tt else TT_LUON[1:2])]
    if loi:
        cac = [ma for ma in ('an-cung', 'msmile') if any(f.startswith(('loi/', f'du_an/{ma}/')) for f in loi)]
        bo += [(f'lõi {ma}: ' + ', '.join([*LOI_LUON, *b[:RONG]]), 'loi/kiem_tra.py', [*LOI_LUON, *b[:RONG]], {'KIEM_DU_AN': ma}) for ma in cac]
        bo += [x for ma in cac for x in ds[f'loi-{ma}'] if x[1] == f'du_an/{ma}/kiem/kiem_luoi.py']
    return bo, bot


def main():
    tep = da_sua()
    if not tep:
        print('Chưa sửa gì so với origin/main.')
        return 0
    bo, bot = chon(tep)
    print(f'{len(tep)} tệp đã sửa, chạy {len(bo)} bộ:')
    if bot:
        print(f'  Để GitHub chạy vì sửa quá nhiều chỗ: {", ".join(bot)}')
    if '--liet-ke' in sys.argv:
        for x in bo:
            print('  ' + x[0])
        return 0
    os.environ.update(TZ='Asia/Ho_Chi_Minh', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    os.environ.setdefault('TEMP', '/tmp')
    time.tzset()
    bd, hong = time.time(), []

    def lam(b):
        r = K.chay(b)
        print(f"  {'ĐẠT ' if r[1] else 'HỎNG'} {r[2]:4.0f} giây  {r[0]}: {K.cuoi(r[4]) if r[1] else r[3]}", flush=True)
        if not r[1]:
            hong.append(r)
    dau = [b for b in bo if b[1] not in K.MOT_MINH]
    with ThreadPoolExecutor(K.NHAN) as ex:
        list(ex.map(lam, dau))
    for b in bo:
        if b[1] in K.MOT_MINH:
            lam(b)
    for r in hong:
        K.in_hong(r[0], r[3], r[4])
    print(f"\nKẾT QUẢ: {'HỎNG ' + str(len(hong)) + ' bộ, sửa rồi mới đẩy' if hong else 'đạt, đẩy được. GitHub sẽ chạy trọn bộ'}, {time.time() - bd:.0f} giây")
    return 1 if hong else 0


if __name__ == '__main__':
    if os.name == 'nt':
        sys.exit('DỪNG: tệp này cho Linux. Trên Windows dùng viec.py gop')
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
