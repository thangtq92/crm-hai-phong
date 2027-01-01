"""Chuyển một câu yêu cầu thành phiếu lệnh chuẩn TRƯỚC KHI LÀM. Dùng khi chủ dự án giao thẳng trong chat, không qua CRM (việc từ CRM thì doc_yeu_cau.py in sẵn phiếu).
  python3 -X utf8 -B ban-cat/phieu_lenh.py "câu yêu cầu"      in phiếu, mục nào còn [MISSING] và khung trường phieu để chép vào Sổ
  python3 -X utf8 -B ban-cat/phieu_lenh.py --soat <tệp sổ>    soát trường phieu của từng dòng
Mã thoát: 0 đủ, 4 còn mục phải điền. Máy chỉ xếp lại câu đã có, không tự nghĩ hộ: agent phan-tich-nghiep-vu hoặc phiên đang làm điền nốt."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trung_tam import phieu_lenh as P  # noqa: E402


def main(a):
    if len(a) == 2 and a[0] == '--soat':
        with open(a[1], encoding='utf-8') as f:
            hong = [(d.get('id'), P.loi(d['phieu']) if 'phieu' in d else 'chưa có phieu') for d in json.load(f)]
        hong = [h for h in hong if h[1]]
        print('\n'.join(f'{i}: {t}' for i, t in hong) or 'Đủ phiếu.')
        return 4 if hong else 0
    if len(a) != 1 or not a[0].strip() or a[0].startswith('--'):
        print(__doc__)
        return 2
    p = P.tach(a[0])
    print(P.ca([P.mot('CHAT', a[0], p)]))
    print('\nTrường phieu cho dòng Sổ:\n' + json.dumps({'phieu': p}, ensure_ascii=False))
    if t := P.thieu(p):
        print('CÒN PHẢI ĐIỀN: ' + ', '.join({**P.CHU, **P.DS}[k] for k in t))
    return 4 if P.thieu(p) else 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
