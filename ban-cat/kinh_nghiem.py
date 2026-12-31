"""Tìm bài học đã rút ra, đọc trước khi bắt tay vào việc.
  python3 -X utf8 -B ban-cat/kinh_nghiem.py trung_tam/may_chu.py ban-cat/chot.py    bài học dính tới các tệp này
  python3 -X utf8 -B ban-cat/kinh_nghiem.py github hong                             tìm theo từ, không cần dấu
  python3 -X utf8 -B ban-cat/kinh_nghiem.py                                         những bài chưa có gì chặn
Cách ghi bài mới: trung_tam/nhat_ky_yeu_cau/DOC.md, mục Báo cáo và kinh nghiệm."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'trung_tam'))
import kinh_nghiem as K  # noqa: E402


def main(a):
    tep, tu = [x for x in a if '/' in x or '.' in x], ' '.join(x for x in a if '/' not in x and '.' not in x)
    ds = K.khop(tep, tu) if a else [d for d in K.doc() if d['chan']['loai'] == 'chua']
    print(f'{len(ds)} bài học' + ('' if a else ' chưa có gì chặn') + (':\n' + K.in_ra(ds, 20) if ds else ''))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
