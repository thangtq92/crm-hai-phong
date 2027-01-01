"""Bảng chuỗi bước của lõi (loi/crm/dv_tc_bang.py) phải khớp đội ở Trung tâm: mã vai có thật, đúng thứ tự bước, cổng đúng tên và đúng chỗ.
Lõi không được nạp trung_tam nên hai bên giữ hai bản; đổi cổng hay đổi bước một bên mà quên bên kia thì bài này báo.
Chạy: python3 -X utf8 -B trung_tam/kiem/chuoi_khop_kiem.py"""
import importlib.util
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
from trung_tam import doi_marketing, doi_media, doi_quang_cao  # noqa: E402

_k = importlib.util.spec_from_file_location('dv_tc_bang', os.path.join(GOC, 'loi', 'crm', 'dv_tc_bang.py'))
B = importlib.util.module_from_spec(_k)
_k.loader.exec_module(B)  # chỉ có dữ liệu, không kéo theo lõi
DOI = {'mkt': doi_marketing, 'media': doi_media, 'qc': doi_quang_cao}


def lech(c, d):
    """Các chỗ chuỗi c của lõi lệch với đội d ở Trung tâm. Rỗng là khớp."""
    vai, cong, ra = {v['ma']: v for v in d.VAI}, {g[0]: g for g in d.CONG}, []
    ma = [b[0] for b in c['buoc']]
    if la := [m for m in (c['truong'], *ma) if m not in vai]:
        return [f'vai không có ở Trung tâm: {la}']
    buoc = [max(vai[m]['buoc']) for m in ma]
    if buoc != sorted(buoc) or len(set(ma)) != len(ma):
        ra.append(f'thứ tự bước không tăng: {list(zip(ma, buoc))}')
    if c['cong'] != {k: g[1] for k, g in cong.items()}:
        ra.append(f"tên cổng lệch: {c['cong']} và {[g[:2] for g in d.CONG]}")
    if [b[2] for b in c['buoc'] if b[2]] != sorted(cong):
        ra.append('thiếu cổng, thừa cổng hoặc sai thứ tự cổng')
    for i, b in enumerate(c['buoc']):
        if b[2] in cong:
            sau = cong[b[2]][2]
            if buoc[i] > sau or i + 1 < len(ma) and buoc[i + 1] <= sau:
                ra.append(f'cổng {b[2]} phải đứng sau bước {sau}, đang đứng sau {ma[i]}')
    if not c['buoc'][-1][2]:
        ra.append('bước cuối phải có người duyệt')
    if len(ma) > B.TRAN:
        ra.append(f'dài hơn {B.TRAN} bước')
    if c['bai'] and c['bai'] not in ma:
        ra.append(f"bước có bài {c['bai']} không nằm trong chuỗi")
    if c['tra'] != ma[-2] or c['bai'] and c['bai'] != c['tra']:
        ra.append(f"trả lại ở cổng cuối phải về bước ngay trước bước soát, đang về {c['tra']}")
    return ra


dat = hong = 0


def kt(ten, dung, them=''):
    global dat, hong
    if dung:
        dat += 1
    else:
        hong += 1
        print(f'  HỎNG {ten}   {them}')


kt('đủ ba đội', set(B.CHUOI) == set(DOI), set(B.CHUOI))
for k, c in B.CHUOI.items():
    kt(f'chuỗi {k} khớp với Trung tâm', not lech(c, DOI[k]), lech(c, DOI[k]))
    # Thử làm lệch để chắc bài kiểm này bắt được, không phải xanh suông
    b = c['buoc']
    for ten, xau in (('trả về sai bước', {**c, 'tra': b[0][0]}), ('đổi tên cổng', {**c, 'cong': {**c['cong'], 1: 'Tên khác'}}), ('bỏ cổng cuối', {**c, 'buoc': (*b[:-1], (*b[-1][:2], 0))}), ('vai lạ', {**c, 'buoc': (('khong-co', 'X', 0), *b[1:])}), ('đảo bước', {**c, 'buoc': (b[1], b[0], *b[2:])})):
        kt(f'chuỗi {k}: {ten} thì bị bắt', lech(xau, DOI[k]))
print(f'Đạt {dat}, hỏng {hong}')
sys.exit(1 if hong else 0)
