"""Kiểm cách chia việc cho đội agent: yêu cầu trùng làm một lần, cùng chỗ thì gộp, không giẫm tệp, việc gấp trước, câu mơ hồ thì không giao bừa.
Chạy: python -X utf8 -B trung_tam/kiem/pl_chia_kiem.py"""
import json
import os
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
from trung_tam import pl_chia as C  # noqa: E402

dat = tong = 0


def kt(ten, ok, them=''):
    global dat, tong
    tong += 1
    dat += bool(ok)
    print(('  đạt   ' if ok else '  SAI   ') + ten + ('' if ok else f'  {them}'))


def v(ma, hoi, muc=3, co='vua', cho=None, trung=None):
    return {'ma': ma, 'hoi': hoi, 'muc': muc, 'co': co, 'cho': cho, 'trung': trung}


TRONG = C.lap_chi_muc({f't{i}.py': f'nội dung thứ {i}' for i in range(40)})


def ma(r):
    return [[g['viec'] for g in lo] for lo in r['luot']]


r = C.xep(TRONG, [v('A', 'Thêm nút lên đơn cạnh mũi tên', cho=['x.js']), v('B', 'Nghiệp vụ đẩy đơn hàng hai chiều', trung='A')])
kt('người giao ghi trùng bằng tay thì nghe theo', ma(r) == [[[['A', 'B']]]], r)
r = C.xep(TRONG, [v(f'Y{i}', f'chỉ gửi ảnh số{i}') for i in range(3)])
kt('câu mơ hồ không giao, trả về chưa rõ', r['luot'] == [] and r['chua_ro'] == ['Y0', 'Y1', 'Y2'] and r['gia'] == 0, r)
MAU = 'Đặc tả đầy đủ nằm trong tài liệu nghiệp vụ mục '
r = C.xep(TRONG, [v(f'M{i}', MAU + x, cho=[f'{i}.py']) for i, x in enumerate(('lãi thật', 'quảng cáo', 'thưởng tháng', 'hàng tồn'))])
kt('chỉ giống lời mẫu thì không coi là trùng', all(len(k) == 1 for lo in r['luot'] for g in lo for k in g['viec']), r)
r = C.xep(TRONG, [v('A', 'đổi cột thu tiền', co='nho', cho=['don.js']), v('B', 'dời thanh công cụ', co='nho', cho=['don.js']), v('C', 'kéo rộng menu', co='nho', cho=['khung.js'])])
kt('cùng tệp thì một người làm, khác tệp thì chạy song song', sorted(map(str, ma(r)[0])) == ["[['A'], ['B']]", "[['C']]"] and len(r['luot']) == 1, r)
r = C.xep(TRONG, [v(f'N{i}', f'việc riêng{i}', cho=['don.js']) for i in range(9)])
kt('không dồn một người quá trần lượt gọi', all(g['luot'] <= C.TRAN_LUOT for lo in r['luot'] for g in lo) and len(r['luot']) > 1, r)
kt('các nhóm cùng tệp không chạy cùng lượt', all(len(lo) == 1 for lo in r['luot']), r)
ds = [v(f'K{i}', f'việc khác{i}', muc=1 + i % 4, cho=[f'{i}.py']) for i in range(11)]
r = C.xep(TRONG, ds)
muc = [[g['muc'] for g in lo] for lo in r['luot']]
kt('mỗi lượt tối đa ba người, việc gấp luôn ở lượt trước', all(len(x) <= C.TRAN_CHAY for x in muc) and all(max(a) <= min(b) for a, b in zip(muc, muc[1:])), muc)
kt('không việc nào bị sót hoặc giao hai lần', sorted(m for lo in r['luot'] for g in lo for k in g['viec'] for m in k) == sorted(x['ma'] for x in ds))
r = C.xep(TRONG, [v('A', 'việc gấp', muc=1, cho=['a.js']), v('B', 'khi rảnh', muc=4, cho=['a.js'])])
kt('việc gấp không bị gộp chung với việc khi rảnh', len(r['luot']) == 2, r)
kt('giá tăng nhanh hơn số lượt', C.gia(26) > 2 * C.gia(13) - C.NEN)
kt('danh sách rỗng không hỏng', C.xep(TRONG, [])['luot'] == [])

LENH = [sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'chia_viec.py')]


def goi(d, *a):
    return subprocess.run([*LENH, '-', *a], input=d if isinstance(d, str) else json.dumps(d), capture_output=True, text=True, encoding='utf-8', timeout=60)


p = goi({'ds': [{'ma': 'YC-901', 'hoi': 'Bàn giao cuối ca: khách đang chờ, đơn đang kẹt và lịch hẹn tự chuyển sang người ca sau', 'muc': 'Gấp'}, {'ma': 'YC-902', 'hoi': 'Ẩn thanh này đi'}]}, '--json')
r = json.loads(p.stdout or '{}')
kt('chạy trên kho thật: đoán đúng chỗ của câu rõ, giữ lại câu mơ hồ', p.returncode == 0 and any('ban_giao' in t or 'ban-giao' in t for t in r['luot'][0][0]['tep'][:3]) and r['chua_ro'] == ['YC-902'], p.stdout + p.stderr[-300:])
HAI = [{'ma': 'YC-113', 'hoi': 'Tên riêng để font chữ in đậm phù hợp với giao diện', 'cho': ['khach.js']}, {'ma': 'YC-100', 'hoi': 'Tên riêng của tất cả mọi người trong hệ thống đều để chữ in đậm'},
       {'ma': 'YC-110', 'hoi': 'Sửa chữ\nSửa kích cơ chữ cho phù hợp với bố cục', 'cho': ['khach.js']}]
r = json.loads(goi(HAI, '--json').stdout or '{}')
g = [k for lo in r['luot'] for x in lo for k in x['viec']]
kt('hai câu thật cùng ý thành một việc, câu chỉ na ná thì vẫn riêng, rẻ hơn làm rời', sorted(g) == [['YC-110'], ['YC-113', 'YC-100']] and r['gia'] < r['gia_rieng'], r)
kt('tệp hỏng, tên tệp gõ sai thì báo lỗi, không ra bảng', [goi('x').returncode, goi([{'ma': 'A', 'hoi': 'x', 'cho': ['khong-co.js']}]).returncode, goi({'a': 1}).returncode] == [2, 2, 2])
print(f'pl_chia_kiem.py: {dat}/{tong} đạt')
sys.exit(dat != tong)
