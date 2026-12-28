"""Kiểm Trang của tôi, Bảng vinh danh, câu của ngày, dữ liệu mẫu, hiệu năng: ai xem được gì, số cộng đúng, xóa mẫu là hết mẫu.
Chạy: python -X utf8 -B trung_tam/kiem/trang_toi_kiem.py"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_du_an import May360, goi, ng  # noqa: E402

NAY = time.strftime('%Y-%m-%d')
with May360(0) as m:
    kt = m.kt
    m.gio(NAY + 'T09:00:00')
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'Quản lý cũ', tien=5_000_000, don=4), ng(2, 'Người chưa nối', tien=9_000_000, don=6), ng(3, 'Người cấp quản lý', tien=99_000_000, don=9, ql=True)]) | ({'nguon': dict(ten='POS', luc=NAY + 'T08:50:00', chu='POS, lúc 08:50', cho=dict(so=2, tien=9, chu='Chờ xác nhận: 2 đơn'))}))
    chu, a = m.nguoi('chu'), m.nguoi('a')
    T = '/tt/api/'

    for _ in range(120):  # máy bận thì dự án mở chậm: chờ đủ bốn dự án trả lời rồi mới kiểm số
        if all(d.get('nay') and not d['loi'] for d in chu.get(T + 'toan-canh')[1].get('du_an') or [{}]):
            break
        time.sleep(.25)

    # ---------- Ai vào được ----------
    s, r = a.get(T + 'trang-toi')
    kt('Nhân viên mở được Trang của tôi', s == 200 and r['tu'] == r['den'] == NAY, (s, r))
    kt('Nhân viên không nhận số của công ty', r['cty'] is None, r['cty'])
    s, c = chu.get(T + 'trang-toi')
    kt('Chủ thấy số của công ty', s == 200 and c['cty'] is not None and 'tien' in c['cty'], c.get('cty'))
    kt('Nhân viên không xem được hiệu năng, danh sách câu', [a.get(T + d)[0] for d in ('hieu-nang', 'cham-ngon')] == [403, 403])
    kt('Nhân viên không xóa được dữ liệu mẫu, không sửa được câu', [a.post(T + 'mau-hien', {'hien': False})[0], a.post(T + 'cham-ngon', {'san': True})[0]] == [403, 403])
    kt('Khoảng ngày, kỳ sai thì báo lỗi, không hỏng', [a.get(T + d)[0] for d in ('trang-toi?tu=2026-13-01&den=x', 'trang-toi?tu=2020-01-01&den=2026-12-01', 'vinh-danh?ky=nam')] == [400, 400, 400])
    kt('Trang làm việc là màn đầu, ai cũng có quyền', 'trang-toi' in a.get(T + 'toi')[1]['user']['quyen'] and a.get('/')[0] == 200)

    # ---------- Vinh danh ----------
    vc, va = chu.get(T + 'vinh-danh?ky=thang')[1]['mat'], a.get(T + 'vinh-danh?ky=thang')[1]['mat']
    n = chu.get(T + 'vinh-danh?ky=thang')[1]['nguon']
    gon = {'ten': 'POS', 'luc': NAY + 'T08:50:00', 'chu': 'POS, lúc 08:50'}
    kt('Vinh danh có câu nguồn số để hiện, không kèm phần chờ của cả đội', len(n) == 4 and all(d['nguon'] == gon for d in n), n)
    kt('Đủ năm mặt', set(vc) == {'sale', 'ads', 'cong', 'tra_loi', 'viec'}, list(vc))
    sale = vc['sale']['ds']
    kt('Doanh số: cộng theo người qua mọi dự án, xếp từ cao xuống', sale and not vc['sale']['mau'] and [d['hang'] for d in sale] == list(range(1, len(sale) + 1)) and sorted((d['tien'] for d in sale), reverse=True) == [d['tien'] for d in sale], sale)
    kt('Người chưa nối tài khoản vẫn được tính, gộp theo tên', any(d['ten'] == 'Người chưa nối' and d['tien'] == 36_000_000 and d['don'] == 24 for d in sale), sale)
    kt('Cấp quản lý của dự án không đứng trong xếp hạng sale', not any('cấp quản lý' in d['ten'] for d in sale), sale)
    kt('Tiền của người khác bị che với nhân viên', va['sale']['ds'] and all(d['tien'] is None and d['don'] is None for d in va['sale']['ds'] if d['tk'] != a.get(T + 'toi')[1]['user']['id']), va['sale']['ds'])
    kt('Tên và thứ hạng thì ai cũng thấy như nhau', [(d['hang'], d['ten']) for d in va['sale']['ds']] == [(d['hang'], d['ten']) for d in sale])
    kt('Không quá năm người mỗi mặt', all(len(x['ds']) <= 5 for x in vc.values()))

    # ---------- Dữ liệu mẫu ----------
    mau = [k for k, x in vc.items() if x['mau']]
    kt('Mặt chưa có nguồn thì hiện mẫu, tên nào cũng ghi rõ là Mẫu', 'ads' in mau and all(d['ten'].startswith('Mẫu: ') and d['tk'] is None for k in mau for d in vc[k]['ds']), mau)
    kt('Có số thật thì không lẫn mẫu', not any(d['ten'].startswith('Mẫu') for x in vc.values() if not x['mau'] for d in x['ds']))
    kt('Giá trị lạ bị từ chối', chu.post(T + 'mau-hien', {'hien': 'x'})[0] == 400)
    s, r = chu.post(T + 'mau-hien', {'hien': False})
    v2, t2 = chu.get(T + 'vinh-danh?ky=thang')[1]['mat'], a.get(T + 'trang-toi')[1]
    kt('Xóa mẫu: hết sạch ở mọi nơi, số thật còn nguyên', s == 200 and not any(x['mau'] for x in v2.values()) and not t2['mau'] and v2['sale']['ds'] == sale, v2)
    kt('Xóa mẫu có ghi nhật ký', 'Xóa hết dữ liệu mẫu' in str(chu.get(T + 'nhat-ky')[1]))
    chu.post(T + 'mau-hien', {'hien': True})
    kt('Hiện lại được', chu.get(T + 'vinh-danh?ky=thang')[1]['mat']['ads']['mau'])

    # ---------- Câu của ngày ----------
    ds = chu.get(T + 'cham-ngon')[1]
    kt('Có sẵn ít nhất 30 câu, đủ sáu chủ đề đều có ảnh', len(ds['ds']) >= 30 and {d['cd'] for d in ds['ds']} == set(ds['chu_de']) and all(chu.get(f'/tt/img/cn-{c}.jpg')[0] == 200 for c in ds['chu_de']), len(ds['ds']))
    kt('Câu quá ngắn, quá dài, chủ đề lạ, danh sách rỗng: từ chối', [chu.post(T + 'cham-ngon', {'ds': d})[0] for d in ([{'cd': 'khach', 'cau': 'ab'}], [{'cd': 'khach', 'cau': 'x' * 400}], [{'cd': '../x', 'cau': 'Câu hợp lệ'}], [], 'x', [1])] == [400] * 6)
    xau = '<img src=x onerror=alert(1)> câu thử'
    kt('Sửa danh sách là mọi người thấy ngay', chu.post(T + 'cham-ngon', {'ds': [{'cd': 'khach', 'cau': xau}]})[0] == 200 and [x['cau'] for x in a.get(T + 'trang-toi')[1]['cham_ngon']] == [xau])
    kt('Dùng lại câu có sẵn', len(chu.post(T + 'cham-ngon', {'san': True})[1]['ds']) == len(ds['ds']))

    # ---------- Hiệu năng ----------
    s, h = chu.get(T + 'hieu-nang')
    kt('Hiệu năng: có số thật và kết quả thử tải', s == 200 and h['ngay'] == 7 and h['lan'] >= 0 and h['p95'] >= h['p50'] and h['thu']['ds'] and all({'don', 'nguoi', 'giua', 'lau', 'ket'} <= set(d) for d in h['thu']['ds']), h)
