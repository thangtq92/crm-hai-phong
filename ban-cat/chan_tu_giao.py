"""Chặn gộp việc CRM tự giao khi chủ dự án chưa cho lên bản. viec.py gop, phat_hanh.py và kiem_truoc.py gọi; phiên cloud chạy tay trước khi đẩy vào main:
  python3 -X utf8 -B ban-cat/chan_tu_giao.py [--goc origin/main]
CRM là nơi nói việc nào tự giao, đã được cho lên chưa (ngăn Đã tạo việc của Lỗi soi ban đêm). Không tin lời khai trên nhánh. Không hỏi được CRM thì dừng, không đoán.
Mã thoát: 0 được gộp, 1 phải dừng."""
import argparse
import json
import os
import re
import subprocess
import sys

import doc_yeu_cau as Y

SO = 'trung_tam/nhat_ky_yeu_cau'
MA = re.compile(r'(?<![a-z0-9])yc[-_\s\u2010-\u2015]{0,2}(\d{1,9})(?!\d)', re.I)


class SoHong(Exception):
    """Sổ yêu cầu trên nhánh không đọc được mã việc: phải dừng, không coi là không có mã."""


def tim_ma(chu):
    """{'YC-12'}: người viết hoa hay thường, ngăn bằng gạch, gạch dưới, dấu cách hay viết liền đều nhận."""
    return {f'YC-{int(n)}' for n in MA.findall(chu)}


def _git(o, *a):
    r = subprocess.run(['git', '-C', o, *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        raise OSError(f'git {a[0]}: {r.stderr.strip()[-200:]}')
    return r.stdout


def cac_ma(o, nhanh='', goc='main', dau='HEAD'):
    """Mã YC mà nhánh này làm: trong tên nhánh, lời commit, và trường duyet của dòng Sổ mới hoặc vừa sửa."""
    moc = _git(o, 'merge-base', goc, dau).strip()
    ra = tim_ma(nhanh) | tim_ma(_git(o, 'log', '--no-merges', '--format=%B', f'{goc}..{dau}'))
    for tep in _git(o, '-c', 'core.quotePath=false', 'diff', '--name-only', '--diff-filter=d', moc, dau, '--', SO).splitlines():
        if not tep.lower().endswith('.json'):
            continue
        try:
            cu = {json.dumps(d, sort_keys=True) for d in json.loads(_git(o, 'show', f'{goc}:{tep}'))}
        except (OSError, ValueError, TypeError):  # tệp mới, hoặc bản cũ hỏng: coi mọi dòng là mới
            cu = set()
        try:
            ds = json.loads(_git(o, 'show', f'{dau}:{tep}'))
        except ValueError:
            raise SoHong(f'{tep} không phải JSON đúng nên không đọc được mã việc. Sửa tệp rồi gọi lại') from None
        if not isinstance(ds, list) or not all(isinstance(d, dict) for d in ds):
            raise SoHong(f'{tep} phải là danh sách các dòng Sổ yêu cầu. Sửa tệp rồi gọi lại')
        for d in ds:
            if json.dumps(d, sort_keys=True) in cu:
                continue
            duyet = d.get('duyet', [])
            if not isinstance(duyet, list) or not all(isinstance(m, str) and tim_ma(m) for m in duyet):
                raise SoHong(f"{tep}, dòng {str(d.get('id'))[:60]}: duyet phải là danh sách mã, ví dụ [\"YC-12\"]. Sửa rồi gọi lại")
            ra |= {m for v in duyet for m in tim_ma(v)}
    return ra


def _sua_ma(o, goc, dau):
    """Nhánh có đổi tệp nào ngoài tài liệu và Sổ không."""
    return any(not t.startswith(SO + '/') and not t.lower().endswith('.md') for t in _git(o, '-c', 'core.quotePath=false', 'diff', '--name-only', f'{goc}...{dau}').splitlines())


def ly_do(o, nhanh='', goc='main', dau='HEAD', khong=(), hoi=None):
    """'' là được gộp, hoặc câu nói vì sao phải dừng. khong: mã người gộp đã tự xem là không phải việc tự giao, chỉ dùng khi máy này không có khóa đọc CRM."""
    try:
        ma = cac_ma(o, nhanh, goc, dau)
        if not ma and _sua_ma(o, goc, dau):
            print('CẢNH BÁO: nhánh này có sửa mã mà không nêu mã YC nào ở tên nhánh, lời commit hay trường duyet của Sổ, nên không đối chiếu được với việc CRM tự giao. Đang làm việc tự giao thì ghi mã vào duyet rồi gọi lại.', file=sys.stderr)
    except SoHong as e:
        return str(e)
    except OSError as e:
        return f'không đọc được nhánh để tìm việc tự giao: {e}'
    if not ma:
        return ''
    try:
        d = json.loads((hoi or (lambda: Y.goi(Y.DUONG)))())
        cho = set(d['tu_giao_cho'] if 'tu_giao_cho' in d or 'ds' not in d else ())  # CRM bản trước 9.5 chưa có việc tự giao nào
    except (OSError, ValueError, KeyError, TypeError) as e:
        if con := sorted(ma - set(khong)):
            return (f"không hỏi được CRM ({type(e).__name__}) các việc này có phải CRM tự giao không: {', '.join(con)}.\nChạy ban-cat/chan_tu_giao.py ở phiên cloud có khóa. "
                    f"Máy không có khóa thì mở CRM, Lỗi soi ban đêm, ngăn Đã tạo việc: việc không có nhãn CRM tự giao thì gọi lại kèm --khong-tu-giao {' '.join(con)}")
        return ''
    if con := sorted(ma & cho):
        return f"việc CRM tự giao phải dừng ở nhánh, chủ dự án chưa cho lên bản: {', '.join(con)}.\nChủ dự án bấm Cho lên bản ở Lỗi soi ban đêm, ngăn Đã tạo việc, rồi gọi lại"
    return ''


def main(a):
    p = argparse.ArgumentParser(usage=__doc__)
    p.add_argument('--goc', default='origin/main')
    t = p.parse_args(a)
    o = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ly = ly_do(o, _git(o, 'branch', '--show-current').strip(), t.goc)
    print('DỪNG: ' + ly if ly else 'Nhánh này không có việc tự giao nào đang chờ cho lên bản.')
    return 1 if ly else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
