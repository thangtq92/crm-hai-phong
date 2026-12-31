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
MA = re.compile(r'\bYC-(\d{1,9})\b')


def _git(o, *a):
    r = subprocess.run(['git', '-C', o, *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        raise OSError(f'git {a[0]}: {r.stderr.strip()[-200:]}')
    return r.stdout


def cac_ma(o, nhanh='', goc='main', dau='HEAD'):
    """Mã YC mà nhánh này làm: trong tên nhánh, lời commit, và trường duyet của dòng Sổ mới hoặc vừa sửa."""
    moc = _git(o, 'merge-base', goc, dau).strip()
    ra = {f'YC-{n}' for n in re.findall(r'-yc-(\d{1,9})(?![\d])', nhanh)} | {f'YC-{n}' for n in MA.findall(_git(o, 'log', '--no-merges', '--format=%B', f'{goc}..{dau}'))}

    def dong(ban, tep):
        try:
            return {json.dumps(d, sort_keys=True): d for d in json.loads(_git(o, 'show', f'{ban}:{tep}')) if isinstance(d, dict)}
        except (OSError, ValueError):
            return {}
    for tep in _git(o, '-c', 'core.quotePath=false', 'diff', '--name-only', '--diff-filter=d', moc, dau, '--', SO).splitlines():
        if tep.endswith('.json') and tep.count('/') == SO.count('/') + 1:
            cu = dong(goc, tep)
            ra |= {str(m) for k, d in dong(dau, tep).items() if k not in cu for m in d.get('duyet') or []}
    return ra


def ly_do(o, nhanh='', goc='main', dau='HEAD', khong=(), hoi=None):
    """'' là được gộp, hoặc câu nói vì sao phải dừng. khong: mã người gộp đã tự xem là không phải việc tự giao, chỉ dùng khi máy này không có khóa đọc CRM."""
    try:
        ma = cac_ma(o, nhanh, goc, dau)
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
