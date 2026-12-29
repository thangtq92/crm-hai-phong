"""Địa chỉ máy chủ và tệp khóa ssh, để ngoài kho mã. Kho này công khai nên không được viết hai thứ đó vào mã.

Đọc theo thứ tự: biến CRM_MAY và CRM_KHOA_SSH, rồi tới tệp .crm-hai-phong/may-chu.json trong thư mục người dùng.
Khai một lần trên mỗi máy được phép đưa bản lên:  python -X utf8 -B ban-cat/ph_dich.py --khai   (hỏi từng ô, không cần gõ vào câu lệnh)
Xem đã khai chưa, không in địa chỉ:              python -X utf8 -B ban-cat/ph_dich.py"""
import json
import os
import re
import sys

TEP = os.path.join(os.path.expanduser('~'), '.crm-hai-phong', 'may-chu.json')
DANG = re.compile(r'[a-z_][a-z0-9_-]{0,31}@[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?')  # không nhận chữ đầu là gạch: ssh hiểu thành tham số


def loi(may, khoa):
    """'' là dùng được."""
    if not isinstance(may, str) or not DANG.fullmatch(may):
        return 'Địa chỉ máy chủ chưa đúng, phải có dạng tên@địa-chỉ'
    if not isinstance(khoa, str) or not os.path.isfile(os.path.expanduser(khoa)):
        return 'Không thấy tệp khóa ssh ở đường dẫn đã khai'
    return ''


def doc():
    """-> (tên@địa chỉ, đường dẫn tệp khóa). Chưa khai hoặc khai sai thì dừng, không đoán."""
    may, khoa = os.environ.get('CRM_MAY', ''), os.environ.get('CRM_KHOA_SSH', '')
    if not may or not khoa:
        try:
            with open(TEP, encoding='utf-8-sig') as f:
                d = json.load(f)
        except FileNotFoundError:
            raise SystemExit('DỪNG: máy này chưa khai máy chủ. Chạy: python -X utf8 -B ban-cat/ph_dich.py --khai') from None
        except (OSError, ValueError):
            raise SystemExit(f'DỪNG: không đọc được {TEP}. Khai lại bằng: python -X utf8 -B ban-cat/ph_dich.py --khai') from None
        d = d if isinstance(d, dict) else {}
        may, khoa = may or d.get('may', ''), khoa or d.get('khoa', '')
    if l := loi(may, khoa):
        raise SystemExit('DỪNG: ' + l + '. Khai lại bằng: python -X utf8 -B ban-cat/ph_dich.py --khai')
    return may, os.path.expanduser(khoa)


def khai():
    may = input('Máy chủ, dạng tên@địa-chỉ: ').strip()
    khoa = input('Đường dẫn tệp khóa ssh (.pem): ').strip().strip('"')
    if l := loi(may, khoa):
        raise SystemExit('CHƯA LƯU: ' + l)
    os.makedirs(os.path.dirname(TEP), mode=0o700, exist_ok=True)
    tam = TEP + '.moi'
    with os.fdopen(os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f:
        json.dump({'may': may, 'khoa': khoa}, f, ensure_ascii=False)
    os.replace(tam, TEP)
    print('Đã lưu. Lần sau không hỏi nữa.')


if __name__ == '__main__':
    if '--khai' in sys.argv:
        khai()
    else:
        doc()
        print('Máy này đã khai máy chủ, tệp khóa ssh có thật.')
