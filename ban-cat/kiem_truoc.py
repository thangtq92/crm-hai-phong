"""Kiểm trước khi đẩy: chạy đúng các bài liên quan tới phần vừa sửa, cộng các bài từng hay hỏng trên GitHub.
  python3 -X utf8 -B ban-cat/kiem_truoc.py              chạy, thường 1 tới 4 phút
  python3 -X utf8 -B ban-cat/kiem_truoc.py --liet-ke    chỉ xem sẽ chạy gì
  thêm --tan-cong để chạy cả bộ thử tấn công (thêm khoảng 3 phút), nên dùng khi sửa quyền, đường mở, đường nhận tệp
Mã thoát 0 là được đẩy lên GitHub, KHÔNG phải dấu đạt: tệp này không ghi dấu nào. Dấu đạt chỉ do GitHub đóng sau khi chạy đủ bộ."""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

import chan_tu_giao
import do_token
import kiem_linux as K
import tim_ma as M
from khuon_lo import KHOA

# Từng hỏng thật trên GitHub tháng 12/2026. Lỗi mới lọt tới GitHub thì thêm bài đó vào đây
HAY_HONG_TT = {'ra_ma_kiem': 'ghép chữ vào câu lệnh dữ liệu', 'kiem_tra': 'gói tải đầu quá nặng, tệp màn chưa khai', 'xem_man_kiem': 'màn mới thiếu tên, ảnh', 'gio_nghi_kiem': 'loại chuông mới chưa xếp',
               'suc_khoe_kiem': 'đường mới chưa có tên dễ hiểu', 'tro_ly_hoi_kiem': 'đổi yêu cầu giả', 'so_yeu_cau_kiem': 'dòng sổ thiếu cột', 'ghi_chu_ban_kiem': 'BAN-TIEP.md thiếu mục', 'phong_lap_trinh_kiem': 'tài liệu trỏ tới tệp không còn',
               'nv_ai_kiem': 'thêm bớt vai trong đội AI mà chưa đổi số nhân sự', 'pl_ban_do_kiem': 'thêm bớt vai trong đội AI mà chưa đổi số nhân sự',
               'so_hai_vai_kiem': 'dòng sổ thiếu người viết hoặc người kiểm', 'luong_canh_kiem': 'hình luồng việc thiếu bối cảnh', 'uu_tien_kiem': 'soi mọi tệp mã tìm preexec_fn, kể cả chữ trong bài kiểm',
               'cau_truc_kiem': 'thêm đường gọi mà chưa tính lại số liệu, chạy ban-cat/cau-truc-git.py'}
HAY_HONG_LOI = ('kho_khoa', 'lop', 'ma_tran_quyen', 'mau_chung', 'goi_khach', 'toc_do')  # toc_do: gói tải đầu của dự án quá trần
NHIEU = 25  # liên quan nhiều hơn chừng này bài thì là phần dùng chung, chạy chọn lọc không còn ý nghĩa


def git(*a):
    r = subprocess.run(['git', '-c', 'core.quotePath=false', *a], cwd=K.H, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        sys.exit(f'DỪNG: git {a[0]}: {r.stderr.strip()[-300:]}')
    return r.stdout


def da_sua():
    """Tệp khác với main trên GitHub, gồm cả phần chưa commit và tệp mới."""
    goc = git('merge-base', 'HEAD', 'origin/main').strip()
    them = git('ls-files', '--others', '--exclude-standard').splitlines()
    dong = [d for d in git('diff', goc).splitlines() if d.startswith('+')]
    for t in them:
        with open(os.path.join(K.H, t), encoding='utf-8', errors='replace') as f:
            dong += f.read().splitlines()
    return sorted({*git('diff', '--name-only', goc).splitlines(), *them}), dong


def chon(sua):
    """(bài Trung tâm, nhóm lõi, các tệp dùng chung mà phải chạy trọn bộ)."""
    co = [t for t in sua if os.path.isfile(os.path.join(K.H, t))]
    ma, tt, loi, chung = any(t.startswith(('loi/', 'trung_tam/', 'du_an/')) for t in sua), set(), set(), []
    for t in co:
        if t.endswith(('.py', '.js')) and t.startswith(('loi/', 'trung_tam/', 'du_an/')):
            la_kiem = '/kiem/' in t or t.endswith('kiem_tra.py')
            thu = [t] if la_kiem else M.lien_quan(t)[2]
            if len(thu) > NHIEU:
                chung.append(t)
                ten = os.path.basename(t).rsplit('.', 1)[0]
                thu = [x for x in thu if os.path.basename(x) in (ten + '.py', ten + '_kiem.py')]
            tt |= {x for x in thu if x.startswith('trung_tam/')}
            loi |= {os.path.basename(x)[:-3] for x in thu if x.startswith('loi/kiem/')}
    tt |= {f'trung_tam/{"" if x == "kiem_tra" else "kiem/"}{x}.py' for x in HAY_HONG_TT if ma or x in ('so_yeu_cau_kiem', 'ghi_chu_ban_kiem', 'phong_lap_trinh_kiem')}
    co_that = {b[1] for k, m in K.danh_sach().items() if k.startswith('trung-tam') for b in m} | set(K.BO_QUA)
    tt &= co_that  # tệp khung như ns_chung.py nằm chung thư mục nhưng không phải bài kiểm
    if any(t.startswith(('loi/', 'du_an/')) for t in sua):
        loi |= set(HAY_HONG_LOI)
    if ma:
        loi.add('lop')  # nhóm này soi cả mã Trung tâm
    return tt, loi, chung


def chon_rieng(sua):
    """Bài riêng của từng dự án (du_an/<mã>/kiem/kiem_*.py). Các bài này chạy mã lõi trong tiến trình riêng, chỉ nạp vài phần, nên bắt được chỗ mà nhóm lõi không thấy:
    sửa tệp nguồn ngoài nào thì chạy mọi bài có nạp nguồn ngoài, kể cả khi tệp đó là phần dùng chung."""
    co = [t for t in sua if t.startswith(('loi/crm/', 'du_an/')) and t.endswith('.py') and os.path.isfile(os.path.join(K.H, t))]
    kq = {x for t in co for x in ([t] if '/kiem/' in t else M.lien_quan(t)[2])}
    if any(t.startswith('loi/crm/nguon/') for t in sua):
        kq |= {x for x in M.tep(('du_an/*/kiem/kiem_*.py',)) if 'crm.nguon' in M.doc(x)}
    co_that = {b[1] for m in K.danh_sach().values() for b in m if b[1].startswith('du_an/')} - {'du_an/msmile/kiem/kiem_luoi.py'}  # main tự thêm
    return sorted(kq & co_that)


def nhanh(sua, dong):
    """Các phép soi vài giây: khóa lọt vào mã, JavaScript sai cú pháp, bài hướng dẫn chưa soát. Trả danh sách lỗi."""
    ra = []
    if n := sum(bool(KHOA.search(d)) for d in dong):
        ra.append(f'{n} dòng mới trông như khóa bí mật. Kho công khai: bỏ ra, và hủy khóa đó nếu là khóa thật. Khóa giả trong bài kiểm thì ghép từ hai mẩu chữ')
    if chan := [t for t in git('ls-files', '--others', '--ignored', '--exclude-standard', '--', 'ban-cat', 'trung_tam', 'loi', 'du_an', 'huong-dan/cong-cu').splitlines() if t.endswith(('.py', '.js', '.mjs', '.css', '.sh', '.html'))]:
        ra.append(f"Tệp bị .gitignore chặn, GitHub không có nên bài kiểm ở đó sẽ hỏng: {', '.join(chan[:5])}. Khai thêm dòng !/<tệp> trong .gitignore, hoặc xóa nếu là tệp nháp")
    for t in sua:
        if t.endswith('.js') and os.path.isfile(os.path.join(K.H, t)):
            r = subprocess.run(['node', '--check', os.path.join(K.H, t)], capture_output=True, text=True)
            if r.returncode:
                ra.append(f'{t} sai cú pháp: ' + ' '.join(r.stderr.split())[:300])
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', 'huong-dan/dung.py', 'soat'], cwd=K.H, capture_output=True, text=True, encoding='utf-8')
    if r.returncode or 'không bài nào phải soát' not in r.stdout:
        ra.append('Bài hướng dẫn phải soát lại: ' + (r.stdout + r.stderr).strip()[-600:])
    return ra


def ket_qua(giay, hong, chan):
    """Dòng cuối. chan: vì sao nhánh chưa được gộp vào main (chan_tu_giao.ly_do), '' là không vướng."""
    return f'{giay:.0f} giây. ' + ('CHƯA ĐẨY ĐƯỢC, sửa xong chạy lại: ' + '; '.join(x[:120] for x in hong) if hong else f'ĐẨY NHÁNH ĐƯỢC, CHƯA ĐƯỢC GỘP: {chan}' if chan
                                   else 'ĐẨY ĐƯỢC lên GitHub. Đây chưa phải dấu đạt, chờ GitHub kiểm đủ bộ rồi mới gộp.')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--liet-ke', dest='liet_ke', action='store_true')
    p.add_argument('--tan-cong', dest='tan_cong', action='store_true')
    a = p.parse_args()
    git('fetch', '-q', 'origin', 'main')
    os.environ.update(TZ='Asia/Ho_Chi_Minh', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    os.environ.setdefault('TEMP', tempfile.gettempdir())
    time.tzset()
    sua, dong = da_sua()
    if not sua:
        print('Không khác gì main, không có gì để kiểm')
        return 0
    tt, loi, chung = chon(sua)
    bo_qua = sorted(t for t in tt if t in K.BO_QUA)
    ds = [(os.path.basename(t)[:-3], t, [], {}) for t in sorted(tt - set(bo_qua))]
    nhom = sorted({x for ph in K.nhom_loi() for x in ph} & loi)
    chung_bo = [x for x in nhom if x not in K.LOI_DO_GIO]
    ds += [(f'lõi {ma}: {" ".join(p)}', 'loi/kiem_tra.py', p, {'KIEM_DU_AN': ma}) for ma in ('an-cung', 'msmile') for p in (chung_bo[::2], chung_bo[1::2], *([x] for x in nhom if x in K.LOI_DO_GIO)) if p]
    if any(t.startswith('du_an/msmile/') for t in sua):
        ds.append(('đường riêng msmile', 'du_an/msmile/kiem/kiem_luoi.py', [], {}))
    ds += [(f"{os.path.basename(t)[:-3]} ({t.split('/')[1]})", t, [], {}) for t in chon_rieng(sua)]
    print(f'{len(sua)} tệp khác main, chạy {len(ds)} bộ')
    if git('rev-list', '--count', 'HEAD..origin/main').strip() != '0':
        print('LƯU Ý: main có phần mới hơn, chạy git merge origin/main rồi kiểm lại')
    for t in chung:
        print(f'LƯU Ý: {t} là phần dùng chung, còn nhiều bài chưa chạy ở đây. Chạy thêm: python3 -X utf8 -B ban-cat/kiem_linux.py')
    for t in bo_qua:
        print(f'CHƯA CHẠY {t}: {K.BO_QUA[t]}')
    if a.liet_ke:
        for b in ds:
            print(f'  {b[0]}')
        return 0
    chan = chan_tu_giao.ly_do(K.H, git('branch', '--show-current').strip(), 'origin/main')
    giu = K.xep_hang()  # noqa: F841, giữ khóa tới hết hàm
    bd, hong = time.time(), nhanh(sua, dong)
    for x in hong:
        print('HỎNG ' + x)

    def lam(b):
        r = K.chay(b)
        print(f"  {'ĐẠT ' if r[1] else 'HỎNG'} {r[2]:4.0f} giây  {r[0]}" + ('' if r[1] else f': {r[3]}'), flush=True)
        return r
    with ThreadPoolExecutor(K.NHAN) as ex:
        kq = list(ex.map(lam, [b for b in ds if not K.mot_minh(b)]))
    kq += [lam(b) for b in ds if K.mot_minh(b)]
    for r in kq:
        if not r[1]:
            K.in_hong(r[0], r[3], r[4])
            hong.append(r[0])
    if a.tan_cong and subprocess.run(['bash', 'ban-cat/ra-soat/chay-linux.sh', os.path.join(tempfile.mkdtemp(), 'scratchpad')], cwd=K.H).returncode:
        hong.append('thử tấn công')
    print('\n' + ket_qua(time.time() - bd, hong, chan))
    try:
        do_token.tom(im=True)
    except Exception as e:  # đo phí là phần kèm thêm, hỏng thì nói một câu, không được đổi kết quả kiểm
        print(f'Không đo được token của phiên: {type(e).__name__}')
    return 1 if hong else 0


if __name__ == '__main__':
    if os.name == 'nt':
        sys.exit('DỪNG: tệp này cho cloud và Linux. Trên Windows, viec.py gop đã chạy trọn bộ trước khi gộp')
    sys.exit(main())
