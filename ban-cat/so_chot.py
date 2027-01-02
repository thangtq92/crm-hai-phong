"""Chốt các dòng "chờ lên bản" trong Sổ yêu cầu mà mã đã chạy trên trang chính. Chạy sau mỗi lần lên bản:
  python3 -X utf8 -B ban-cat/so_chot.py <mã bản đang chạy> [--ghi]      mã bản đọc ở dòng đầu của ban-cat/doc_so_loi.py
Chỉ chốt dòng có mặt trong đúng bản đó và chỉ còn bước lên bản. Còn bước khác (thử thật, kiểm độc lập, cấu hình máy) thì in ra để người làm tự xử, không chốt.
Kho mã không biết phút trang chính đổi bản, nên giờ ghi là giờ dòng đó vào bản chính, và tên bước nói rõ như vậy."""
import datetime as dt
import glob
import json
import os
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
from trung_tam.so_yeu_cau import la_buoc_len  # noqa: E402

NOI = 'trung_tam/nhat_ky_yeu_cau'
GHI_CHU = ' (giờ mã vào bản chính)'


def git(*a):
    return subprocess.run(['git', '-C', GOC, *a], capture_output=True, text=True, encoding='utf-8', check=True).stdout


def cac_dong(ma, tep):
    try:
        return {d['id']: d for d in json.loads(git('show', f'{ma}:{tep}'))}
    except (subprocess.CalledProcessError, ValueError):
        return {}


def gio_vao(ban, tep):
    """{mã dòng: giờ Việt Nam lúc dòng có trong bản chính ở dạng chờ lên}, đi từ cũ tới mới theo dòng chính."""
    kq = {}
    for r in reversed(git('log', '--first-parent', '-s', '--format=%H %ct', ban, '--', tep).split('\n')):
        if r:
            ma, giay = r.split()
            luc = dt.datetime.fromtimestamp(int(giay), dt.timezone(dt.timedelta(hours=7))).strftime('%Y-%m-%dT%H:%M')
            for i, d in cac_dong(ma, tep).items():
                if d.get('tt') == 'cho_len':
                    kq.setdefault(i, luc)
    return kq


def chot(d, luc):
    """Dòng đã chốt; None khi còn bước không phải bước lên bản."""
    if any(not b.get('luc') and not la_buoc_len(b['ten']) for b in d['tien_trinh']):
        return None
    luc = max([luc, d['luc'], *(b['luc'] for b in d['tien_trinh'] if b.get('luc'))])
    return {**d, 'tt': 'xong', 'xong_luc': luc, 'tien_trinh': [b if b.get('luc') else {**b, 'ten': b['ten'] + GHI_CHU, 'luc': luc} for b in d['tien_trinh']]}


def main():
    ban, ghi = sys.argv[1], '--ghi' in sys.argv
    da = con = 0
    for p in sorted(glob.glob(os.path.join(GOC, NOI, '*.json'))):
        with open(p, encoding='utf-8') as f:
            ds = json.load(f)
        if not any(d.get('tt') == 'cho_len' for d in ds):
            continue
        gio, moi = gio_vao(ban, f'{NOI}/{os.path.basename(p)}'), []
        for d in ds:
            m = d
            if d.get('tt') == 'cho_len' and d['id'] in gio:
                m = chot(d, gio[d['id']])
                da, con = da + bool(m), con + (not m)
                if not m:
                    print('CÒN VIỆC', d['id'], '|', ', '.join(b['ten'] for b in d['tien_trinh'] if not b.get('luc')))
            moi.append(m or d)
        if ghi and moi != ds:
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(json.dumps(moi, ensure_ascii=False, indent=1) + '\n')
    print(f'{"Đã chốt" if ghi else "Chốt được"} {da} dòng, còn việc {con} dòng')


if __name__ == '__main__':
    main()
