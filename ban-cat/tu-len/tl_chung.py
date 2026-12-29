"""Phần chung của tu_len.py: chỗ để tệp, gọi git, và mọi điều kiện để một bản được lên."""
import datetime as dt
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request

THU = os.environ.get('TU_LEN_GOC', '') if os.geteuid() else ''  # bài kiểm (không phải root) làm trong thư mục tạm; root thì luôn là máy thật
NHA, YC = THU + '/var/lib/crm-tu-len', THU + '/var/lib/crm-hai-phong/len-ban'
KHO, RA, TAM = NHA + '/kho.git', NHA + '/ra', NHA + '/tam'
CAI = THU + '/usr/local/lib/crm-tu-len'  # len.sh, quay-lai.sh đã cài
CHAY, LICH_SU = THU + '/opt/crm-hai-phong', THU + '/var/lib/crm-hai-phong/du-lieu/trung-tam/lich-su-golive.md'
CONG = os.environ.get('TU_LEN_CONG', 'http://127.0.0.1:8686') if THU else 'http://127.0.0.1:8686'
MA = ('chay.py', 'loi', 'trung_tam', 'du_an')
KHONG_MANG = ('*/lich-su/*', '*/hinh/*', '*/du_an.json', '*/kich_ban.json', '*.db', '*.db-*', '*.log', '*.xlsx', '*.csv')
BON_PHAN = ('**Cập nhật**', '**Đã sửa lỗi**', '**Lỗi phát hiện, chưa sửa**', '**Nguy cơ còn lại**')
TAN_CONG = 79  # số phép ít nhất của hai bộ bảo mật và tấn công, bằng IT_NHAT trong phat_hanh.py
HEX = re.compile(r'[0-9a-f]{40}')
TU = NHA + '/tu-dong'  # có tệp này là đang bật tự đưa lên, có chữ 'het' là tự lên cả bản đụng bảng HOI. Chỉ root ghi được
# Bản đụng tới các phần này luôn chờ chủ dự án bấm duyệt, kể cả khi đang bật tự đưa lên (CLAUDE.md mục 7). Danh sách nằm ở bản ĐÃ CÀI nên mã mới không tự gỡ được
HOI = (('quyền, đăng nhập', ('loi/crm/*quyen*.py', 'trung_tam/tai_khoan.py', 'trung_tam/doi_tac*.py', 'trung_tam/api_doi_tac.py', 'trung_tam/so_yeu_cau.py', 'trung_tam/len_ban.py')),
       ('lương', ('trung_tam/ns_luong*.py',)),
       ('gói bán, khách thuê', ('trung_tam/goi_*.py', 'trung_tam/khach_thue.py')),
       ('hoa hồng đối tác', ('trung_tam/gioi_thieu.py', 'trung_tam/gt_*.py', 'trung_tam/api_gioi_thieu.py')),
       ('chặn truy cập, bảo mật', ('trung_tam/cua_vao.py', 'trung_tam/api_cua_vao.py', 'trung_tam/an_ninh.py', 'trung_tam/may_chu.py', 'trung_tam/xem_tu_xa.py', 'loi/server.py', 'chay.py')),
       ('khóa kết nối, sao lưu', ('loi/crm/kho_khoa.py', 'loi/crm/khoa_ket_noi.py', 'loi/crm/noi_bo.py', 'trung_tam/khoa_ket_noi.py', 'trung_tam/cau_hinh.py', 'trung_tam/kho_sao.py', 'trung_tam/api_sao_luu.py', 'trung_tam/yc_giao_doi.py')),
       ('tiền quảng cáo', ('du_an/*/fb_*.py',)))


class Dung(Exception):
    """Dừng có lý do, chữ này hiện cho chủ dự án."""


def git(*a, ok=True, cho=180):
    r = subprocess.run(['git', '-C', KHO, *a], capture_output=True, timeout=cho, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'LC_ALL': 'C'})
    if ok and r.returncode:
        print(f'git {a[0]}: ' + r.stderr.decode('utf-8', 'replace')[-500:], file=sys.stderr)
        raise Dung('Chưa đọc được kho mã trên GitHub')
    return r if not ok else r.stdout


def chu(*a):
    return git(*a).decode('utf-8', 'replace').strip()


def doc(p):
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def ghi(p, b, quyen=0o640):
    """Ghi trọn rồi mới đổi tên. Nhóm crm đọc được, chỉ root sửa được."""
    with open(p + '.moi', 'w', encoding='utf-8') as f:
        f.write(b)
    os.chmod(p + '.moi', quyen)
    if not THU:
        shutil.chown(p + '.moi', 'root', 'crm')
    os.replace(p + '.moi', p)


def tinh_trang(**k):
    p = RA + '/tinh-trang.json'
    ghi(p, json.dumps({**doc(p), **k, 'luc': dt.datetime.now().isoformat(timespec='seconds')}, ensure_ascii=False))


def ma_ban(o=CHAY):
    try:
        with open(o + '/MA-BAN', encoding='ascii') as f:
            m = f.read().strip()
        return m if HEX.fullmatch(m) else ''
    except OSError:
        return ''


def khoe():
    try:
        with urllib.request.urlopen(CONG + '/healthz', timeout=10) as r:
            return r.status == 200
    except OSError:
        return False


# ---------- Soi bản ----------
def lay():
    git('fetch', '-q', '--prune', '--no-tags', 'origin', '+refs/heads/main:refs/heads/main', '+refs/kiem/*:refs/kiem/*')


def ket_qua_kiem(ma):
    """Sổ kết quả GitHub ghi sau khi MỌI phần kiểm của đúng mã này đạt. {} là chưa có."""
    r = git('show', f'refs/kiem/{ma}:ket-qua.json', ok=False)
    try:
        d = json.loads(r.stdout) if not r.returncode else {}
    except ValueError:
        return {}
    return d if isinstance(d, dict) and d.get('ma') == ma and d.get('dat') is True and isinstance(d.get('bo'), int) and d['bo'] > 0 else {}


def to_tien(a, b):
    return not git('merge-base', '--is-ancestor', a, b, ok=False).returncode


def ghi_chu(ma):
    """BAN-TIEP.md: dòng đầu '# 3.82: tóm tắt', sau đó đủ bốn phần. Trả (số bản, tóm tắt, ghi chú)."""
    r = git('show', f'{ma}:BAN-TIEP.md', ok=False)
    x = r.stdout.decode('utf-8', 'replace').strip() if not r.returncode else ''
    m = re.match(r'# (\d+\.\d+): ([^\n|]{5,300})\n(.+)', x, re.S)
    if not m or any(p not in m[3] for p in BON_PHAN) or re.search(r'(?m)^(# |## |---)', m[3]):
        raise Dung('Ghi chú của bản mới chưa đủ, báo Claude sửa BAN-TIEP.md')
    return m[1], m[2].strip(), m[3].strip()


def so_da_dung():
    try:
        with open(LICH_SU, encoding='utf-8') as f:
            return re.findall(r'(?m)^## (\d+\.\d+), ', f.read())
    except OSError:
        return []


def kiem_ban(ma, cu):
    """Mọi điều kiện để bản `ma` được lên thay bản `cu`. Gọi hai lần: lúc báo cho CRM, và lại một lần nữa ngay trước khi làm."""
    if not HEX.fullmatch(ma) or git('cat-file', '-e', ma + '^{commit}', ok=False).returncode or not to_tien(ma, 'main'):
        raise Dung('Bản này không nằm trong bản chính trên GitHub')
    if not cu or git('cat-file', '-e', cu + '^{commit}', ok=False).returncode or not to_tien(cu, ma):
        raise Dung('Bản đang chạy có phần không nằm trong bản mới, lên là mất phần đó')
    kq = ket_qua_kiem(ma)
    if not kq:
        raise Dung('Bản này chưa kiểm đạt trên GitHub')
    tc = kq.get('tan_cong')
    if not isinstance(tc, dict) or tc.get('hong') != 0 or not isinstance(tc.get('dat'), int) or tc['dat'] < TAN_CONG:
        raise Dung('Bản này chưa qua đủ bộ thử tấn công')
    la = [d.split(None, 1)[0] for d in chu('ls-tree', '-r', ma, '--', *MA, 'huong-dan').splitlines()]
    if set(la) - {'100644', '100755'}:
        raise Dung('Mã có liên kết tệp lạ, không đóng gói')
    if chu('diff', '--name-only', cu, ma, '--', ':(glob)du_an/*/du_an.json', ':(glob)du_an/*/kich_ban.json'):
        raise Dung('Bản này đổi khai báo dự án, phải sửa trên màn quản trị trước')
    so, tom, ct = ghi_chu(ma)
    if so in so_da_dung():
        raise Dung(f'Số bản {so} đã dùng rồi, báo Claude đổi số')
    return dict(so=so, tom=tom, ghi=re.sub(r'(?m)^Cần hỏi:.*\n?', '', ct).strip(), kiem=kq, hoi=can_hoi(ma, cu))


def tu_het():
    """Chủ dự án đã cho tự lên cả bản đụng quyền, lương, gói bán, bảo mật, tiền quảng cáo."""
    try:
        with open(TU, encoding='ascii') as f:
            return f.read().endswith(' het')
    except (OSError, ValueError):
        return False


def can_hoi(ma, cu):
    """Vì sao bản này phải chờ bấm duyệt. '' là được tự lên. Người viết ghi chú phải nói rõ 'Cần hỏi: không', thiếu dòng đó thì coi như phải hỏi.
    Mức tự lên tất cả chỉ bỏ bảng HOI: ghi chú nói rõ phải hỏi thì vẫn chờ. Xem ghi chú của mọi bản chưa lên, không riêng bản cuối: bản cuối mang theo cả thay đổi của các bản trước nó."""
    ten = chu('diff', '--name-only', '--no-renames', cu, ma, '--', *MA).splitlines()
    ly = [nhan for nhan, mau in HOI if not tu_het() and any(fnmatch.fnmatchcase(t, m) for t in ten for m in mau)]
    dung = so_da_dung()
    for m in chu('rev-list', '--first-parent', f'{cu}..{ma}').splitlines():
        x = git('show', f'{m}:BAN-TIEP.md', ok=False).stdout.decode('utf-8', 'replace')
        so, ro = re.match(r'# (\d+\.\d+): ', x), re.search(r'(?m)^Cần hỏi: *(.+)$', x)
        if so and so[1] in dung:
            continue  # ghi chú cũ của bản đã lên, lần sửa này chưa viết ghi chú mới
        ro = ro[1].strip()[:200] if ro else 'ghi chú chưa nói rõ có cần hỏi không'
        if ro.lower() != 'không' and ro not in ly:
            ly.append(ro)
    return ', '.join(ly)


def moi_nhat(cu):
    """(mã mới nhất đã kiểm đạt và khác bản đang chạy, còn bao nhiêu lần sửa mới hơn chưa kiểm xong)."""
    cho = 0
    for m in chu('rev-list', '--first-parent', '-n', '60', 'main').splitlines():
        if m == cu:
            return '', cho
        if ket_qua_kiem(m):
            return m, cho
        cho += bool(chu('diff', '--name-only', m + '^1', m, '--', *MA, 'huong-dan'))
    return '', cho


