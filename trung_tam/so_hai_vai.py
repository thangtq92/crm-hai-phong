"""Phép kiểm sổ: việc tính năng hoặc sửa lỗi giao từ 01/01/2027, làm xong thì trường agent phải ghi ai viết và ai kiểm, hai vai khác nhau.
Việc quá nhỏ thì ghi lý do một câu ở trường viec_nho. Bài kiểm trung_tam/kiem/so_hai_vai_kiem.py soi mọi tệp Sổ trong kho.

Đừng gọi trong so_yeu_cau.loi_dong: hàm đó còn chạy lúc mở màn, dòng thiếu sẽ biến mất khỏi Sổ thay vì bị báo."""
import re

TU = '2027-01-01T00:00'
NHOM, XONG = ('tinh_nang', 'sua_loi'), ('xong', 'cho_len')
VIET = ('lap-trinh-may', 'lap-trinh-man')
KIEM = ('kiem-thu', 'bao-mat', 'trai-nghiem', 'pho-chat-luong')


def loi_hai_vai(d):
    """Câu nói dòng này thiếu gì, '' nếu đủ hoặc không thuộc diện phải ghi."""
    if d.get('kieu') != 'yeu_cau' or d.get('nhom') not in NHOM or d.get('tt') not in XONG or d.get('luc', '') < TU:
        return ''
    if 'viec_nho' in d:
        s = d['viec_nho'].strip() if isinstance(d['viec_nho'], str) else ''
        return '' if 15 <= len(s) <= 200 and not re.search(r'[.!?]\s+\S', s) else 'viec_nho phải là một câu nói vì sao không cần hai người, 15 tới 200 chữ cái'
    ma = {a.get('ma') for a in d.get('agent') or [] if isinstance(a, dict)}
    thieu = [t for t, ds in (('ai viết (' + ', '.join(VIET) + ')', VIET), ('ai kiểm (' + ', '.join(KIEM) + ')', KIEM)) if not ma & set(ds)]
    return 'trường agent chưa ghi ' + ' và '.join(thieu) + '; việc quá nhỏ thì ghi lý do ở viec_nho' if thieu else ''
