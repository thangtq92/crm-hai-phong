"""Kiểm luật Nên xử lý trước (dieu_hanh_chon.uu_tien) trên số dựng sẵn: không mở kho, không hỏi dự án. Số thật bằng màn gốc thì ở dieu_hanh_kiem.py.
Chạy: python3 -X utf8 -B trung_tam/kiem/dieu_hanh_luat_kiem.py"""
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
from trung_tam import dieu_hanh as D, dieu_hanh_chon as L  # noqa: E402

so, sai, TR = 0, [], 1_000_000


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  HỎNG ', ten, str(ct)[:700])


def phep(ma, tien=None, so_=5, da='b'):
    return {'ma': ma, 'da': da, 'ten_da': da, 'ten': ma, 'so': so_, 'tien': tien}


def so_lieu(*nguy, loi=''):
    return {'so_lieu': {'tt': 'ok', 'theo': {m: {'loi': loi} for m in 'abc'}, 'nguy': list(nguy)}}


def sang(loai, tien, duong, da='b'):
    return {'sang': {'viec': [{'da': da, 'ten_da': da, 'loai': loai, 'cau': 'Câu sáng', 'tien': tien, 'chu': 'x', 'duong': duong, 'nut': 'Mở', 'chua_chot': ''}]}}


def xep(**them):
    u = L.uu_tien(TRONG | them, 15)
    return [(v['ten_bac'], v['ten'], v['tien'], v['nguon']) for v in u['ds'] + u['con']]


TRONG = {k: {} for k in D.NGUON}
thang = {'theo': [{'ma': m, 'du_bao': 1, 'muc_tieu': 1 + t, 'tat': False} for m, t in (('a', 2 * TR), ('b', 90 * TR), ('c', 9 * TR))]}
p = TRONG | {'thang': {'thang': thang, 'du_an': [{'ma': m, 'ten': m, 'tre': False} for m in 'abc']}}
kt('cùng nhóm tiền thì nhiều tiền đứng trước', [v['da'] for v in L.uu_tien(p, 15)['ds']] == ['b', 'c', 'a'], L.uu_tien(p, 15))
nhieu = {'thang': {'theo': [{'ma': str(i), 'du_bao': 1, 'muc_tieu': 1 + 9 * TR, 'tat': False} for i in range(8)]}, 'du_an': [{'ma': str(i), 'ten': 'x', 'tre': False} for i in range(8)]}
kt('chỉ hiện tối đa năm việc, vẫn nói tổng', [(len(u['ds']), u['tong']) for u in [L.uu_tien(p | {'thang': nhieu}, 15)]] == [(5, 8)])
p['sang'] = {'viec': [{'da': 'b', 'ten_da': 'b', 'loai': 'doanh_so', 'cau': 'Chưa đạt', 'tien': 5 * TR, 'chu': 'x', 'duong': '#a', 'nut': 'Mở', 'chua_chot': ''}]}
kt('Báo cáo sáng đã nói dự án đó thì không nêu hai lần', sorted(v['da'] for v in L.uu_tien(p, 15)['ds']) == ['a', 'b', 'c'] and next(v['tien'] for v in L.uu_tien(p, 15)['ds'] if v['da'] == 'b') == 5 * TR)

# Số hỏng chỉ là hai con số phải bằng nhau mà khác nhau
for ma in (*L.VIEC_TT, *L.VIEC_DA):
    kt(f'{ma} là số hỏng', [v[0] for v in xep(**so_lieu(phep(ma)))] == ['Số liệu hỏng'])
kt('phép khác có tiền là việc tiền', xep(**so_lieu(phep('chua_thu', 8 * TR))) == [('Tiền', 'chua_thu, b', 8 * TR, 'Số liệu')], xep(**so_lieu(phep('chua_thu', 8 * TR))))
kt('phép khác không có tiền thì để trống tiền, nhóm Cần xử lý ngay', xep(**so_lieu(phep('khach_qua_han', 0))) == [('Cần xử lý ngay', 'khach_qua_han, b', None, 'Số liệu')])
kt('mỗi phép một dòng, không gộp mất', len(xep(**so_lieu(*[phep(m) for m in L.VIEC_DA], *[phep(f'p{i}', i) for i in range(9)]))) == len(L.VIEC_DA) + 9)

# Cùng chuyện với Báo cáo sáng
K = '#kiem-so?da=b&ma='
kt('cùng phép với Báo cáo sáng thì nêu một lần, theo số mới', xep(**so_lieu(phep('chua_thu', 8 * TR)), **sang('kiem:chua_thu', 9 * TR, K + 'chua_thu')) == [('Tiền', 'chua_thu, b', 8 * TR, 'Số liệu')])
kt('phép lúc sáng lệch mà giờ đã hết thì thôi nêu', xep(**so_lieu(), **sang('kiem:chua_thu', 9 * TR, K + 'chua_thu')) == [])
kt('chưa hỏi được Số liệu thì giữ việc của Báo cáo sáng', [xep(**o, **sang('kiem:chua_thu', 9 * TR, K + 'chua_thu'))[0][::3] for o in ({}, so_lieu(loi='Dự án không trả lời'))] == [('Tiền', 'Báo cáo sáng')] * 2)
kt('phép số sai lấy từ Báo cáo sáng vẫn là số hỏng', xep(**sang('kiem:tong_lech', 9 * TR, K + 'tong_lech')) == [('Số liệu hỏng', 'Câu sáng, b', 9 * TR, 'Báo cáo sáng')])
kt('đề xuất đơn để lâu và phép đơn trễ là một chuyện', [v[3] for v in xep(**so_lieu(phep('don_tre', 8 * TR)), **sang('treo:giao', 9 * TR, '/b/#don'))] == ['Báo cáo sáng'])
kt('phép khác chuyện với đề xuất thì vẫn nêu', len(xep(**so_lieu(phep('chua_thu', 8 * TR)), **sang('treo:giao', 9 * TR, '/b/#don'))) == 2)

# Dự án chưa gom
tre = {'thang': {'thang': {'theo': []}, 'du_an': [{'ma': 'b', 'ten': 'b', 'tre': True, 'chay': True, 'luc': '2026-12-16T08:00:00'}]}}
kt('dự án chưa gom: không nêu lại bằng phép khop_gom', len(xep(**tre, **so_lieu(phep(L.GOC, so_=1, da='')))) == 1)
kt('khop_gom báo nhiều dự án hơn thì vẫn nêu', len(xep(**tre, **so_lieu(phep(L.GOC, so_=2, da='')))) == 2)
kt('dự án chưa gom vẫn nêu chỗ số sai nằm trong chính dự án', len(xep(**tre, **so_lieu(phep('tong_lech')))) == 2)

print(f'dieu_hanh_luat_kiem.py: {so - len(sai)}/{so} đạt')
sys.exit(1 if sai else 0)
