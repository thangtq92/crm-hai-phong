"""Việc tính năng, sửa lỗi giao từ 01/01/2027 làm xong phải ghi ai viết, ai kiểm, hai vai khác nhau. Soi mọi tệp Sổ trong kho.
Việc quá nhỏ thì ghi lý do một câu ở trường viec_nho. Đừng đưa phép này vào so_yeu_cau.loi_dong: hàm đó còn chạy lúc mở màn, dòng thiếu sẽ biến mất khỏi Sổ thay vì bị báo.
Chạy: python3 -X utf8 -B trung_tam/kiem/so_hai_vai_kiem.py"""
import glob
import json
import os
import re
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
from trung_tam import so_yeu_cau as S  # noqa: E402

TU = '2027-01-01T00:00'
NHOM, XONG = ('tinh_nang', 'sua_loi'), ('xong', 'cho_len')
VIET = ('lap-trinh-may', 'lap-trinh-man')
KIEM = ('kiem-thu', 'bao-mat', 'trai-nghiem', 'pho-chat-luong')
KQ = []


def kt(ten, dat, xem=''):
    KQ.append(bool(dat))
    if not dat:
        print('  SAI  ', ten, str(xem)[:600])


def dong(*ma, **k):
    return {'kieu': 'yeu_cau', 'nhom': 'tinh_nang', 'tt': 'xong', 'luc': TU, 'agent': [{'ma': m, 'viec': 'Việc', 'ket_qua': 'Xong'} for m in ma], **k}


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


L = loi_hai_vai
kt('có người viết và người kiểm thì qua', not L(dong('lap-trinh-may', 'kiem-thu')) and not L(dong('lap-trinh-man', 'bao-mat', tt='cho_len', nhom='sua_loi')))
kt('không ghi ai thì báo thiếu cả hai', 'ai viết' in L(dong()) and 'ai kiểm' in L(dong()) and L({**dong(), 'agent': None}))
kt('chỉ người viết thì thiếu người kiểm, chỉ người kiểm thì thiếu người viết', 'ai kiểm' in L(dong('lap-trinh-may', 'lap-trinh-man')) and 'ai viết' not in L(dong('lap-trinh-may')) and 'ai viết' in L(dong('kiem-thu')))
kt('không vai nào vừa viết vừa kiểm, tên vai có thật', not set(VIET) & set(KIEM) and {*VIET, *KIEM} <= set(S.AGENT))
kt('việc nhỏ có một câu lý do thì qua', not L(dong(viec_nho='Chỉ sửa một chữ trên nút tải.')))
kt('lý do trống, cụt, nhiều câu, sai kiểu thì không qua', all(L(dong(viec_nho=v)) for v in ('', '  ', 'việc nhỏ', 'Chỉ sửa một chữ. Không cần ai kiểm.', 'a' * 201, 5, None)))
kt('việc giao trước 2027, việc dở, câu hỏi, nhóm khác thì không đòi', not any(map(L, (dong(luc='2026-12-31T23:59'), dong(tt='dang'), dong(kieu='hoi'), dong(nhom='tu_van')))))
sai = []
for p in glob.glob(os.path.join(S.NOI, '*.json')):
    with open(p, encoding='utf-8') as f:
        sai += [(os.path.basename(p), d.get('id'), x) for d in json.load(f) if (x := L(d))]
kt('mọi dòng trong Sổ đủ hai vai', not sai, sai[:5])
print(f'so_hai_vai_kiem.py: {sum(KQ)}/{len(KQ)} đạt')
sys.exit(not all(KQ))
