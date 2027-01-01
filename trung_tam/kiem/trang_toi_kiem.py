"""Kiểm Trang của tôi, Bảng vinh danh, câu của ngày, hiệu năng: ai xem được gì, số cộng đúng, chỗ chưa có số thì để trống, không có số và người mẫu.
Chạy: python -X utf8 -B trung_tam/kiem/trang_toi_kiem.py"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ns_du_an  # noqa: E402
from ns_du_an import goi, ng  # noqa: E402

# Dự án giả có tệp hong thì không trả số, có tệp chi-mau thì báo là mới chỉ có khách mẫu, có tệp vua-xoa thì báo là vừa xóa khách mẫu
ns_du_an.GIA = ns_du_an.GIA.replace('g.so_ngay, g.H.lam = so_ngay, lam\n', '''
goc = so_ngay
def so_ngay(tu, den):
    co = lambda t: os.path.exists(os.path.join(os.path.dirname(T), t))
    if co('hong'):
        raise OSError('thử: dự án không trả số')
    return goc(tu, den) | ({'chi_mau': True} if co('chi-mau') else {}) | ({'mau_xoa_luc': '2099-01-01T00:00:00'} if co('vua-xoa') else {})
g.so_ngay, g.H.lam = so_ngay, lam
''')


class May360(ns_du_an.May360):
    def co(self, *ma, ten=''):
        """Đặt cờ ten cho các dự án; ten trống là bỏ mọi cờ."""
        for i in ma:
            for t in ([ten] if ten else ['hong', 'chi-mau', 'vua-xoa']):
                tep = os.path.join(self.tam, i, t)
                if ten:
                    open(tep, 'w').close()
                elif os.path.exists(tep):
                    os.remove(tep)


NAY = time.strftime('%Y-%m-%d')
with May360(0) as m:
    kt = m.kt
    m.gio(NAY + 'T09:00:00')
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'Quản lý cũ', tien=5_000_000, don=4), ng(2, 'Người chưa nối', tien=9_000_000, don=6), ng(3, 'Người cấp quản lý', tien=99_000_000, don=9, ql=True), ng(4, 'Nhân viên dùng thử', tien=88_000_000, don=8, mau=1)]) | ({'nguon': dict(ten='POS', luc=NAY + 'T08:50:00', chu='POS, lúc 08:50', cho=dict(so=2, tien=9, chu='Chờ xác nhận: 2 đơn'))}))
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
    kt('Nhân viên không sửa được câu', a.post(T + 'cham-ngon', {'san': True})[0] == 403)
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

    # ---------- Không còn số, người không có thật ----------
    kt('Mặt chưa có nguồn thì để trống, không có người mẫu', not any(x['mau'] for x in vc.values()) and vc['ads']['ds'] == [] and not any('Mẫu' in d['ten'] for x in vc.values() for d in x['ds']), vc)
    kt('Nhân viên mẫu còn đứng tên đơn thật không lên bảng vinh danh', not any('dùng thử' in d['ten'] for d in sale), sale)
    nguoi_la = m.nguoi('la').get(T + 'trang-toi')[1]
    kt('Người chưa vào dự án nào: chưa có số, không hiện số ví dụ', nguoi_la['so'] is None and nguoi_la['bay'] is None and nguoi_la['mau'] is False, nguoi_la)
    kt('Bỏ hẳn đường hiện số mẫu', chu.post(T + 'mau-hien', {'hien': True})[0] == 404)
    kt('Mẫu mục tiêu không kèm con số nào', (lambda ds: ds and all(k['dau'] is None and k['dich'] is None and k['chieu'] in ('len', 'xuong') for i in ds for k in i['kq']))(chu.get(T + 'viec/mau')[1]['ds']))

    def lay_lai(luc):
        """Cho số đã gom thành cũ rồi mở Tổng quan để CRM lấy lại, chờ tới khi lấy xong."""
        m.crm('UPDATE so_nay SET luc=?', luc)
        for _ in range(60):
            d = chu.get(T + 'tong-quan')[1]['ds']
            if not any(i['dang_lay'] for i in d):
                return d
            time.sleep(.25)
    qua = time.strftime('%Y-%m-%d', time.localtime(time.time() - 86400))
    luong = chu.get(T + 'ns/luong/thang?thang=' + NAY[:7])
    bay = chu.get(T + 'trang-toi')[1]['cty']['bay']
    kt('Bảy ngày đều gom được thì ngày nào cũng có số', len(bay) == 7 and all(v[2] == 40_000_000 for v in bay), bay)
    m.co('mot', 'hai', 'ba', 'bon', ten='hong')
    lay_lai(qua + 'T20:00:00')
    bay = chu.get(T + 'trang-toi')[1]['cty']['bay']
    kt('Ngày chưa gom được thì trống, ngày đã gom giữ số', bay[-1][2] is None and all(v[2] == 40_000_000 for v in bay[:-1]), bay)
    m.co('mot', 'hai', 'ba', 'bon')
    m.co('mot', 'hai', 'ba', 'bon', ten='chi-mau')
    d = lay_lai(qua + 'T20:00:00')
    c = chu.get(T + 'trang-toi')[1]['cty']
    kt('Mọi dự án chỉ có khách mẫu: tổng công ty là chưa có số, không phải 0', all(i['ky'] == {} for i in d) and c['tien'] is None and all(v[2] is None for v in c['bay']), (d, c))
    kt('Bảng lương không lấy số từ dự án: bỏ hay thêm số mẫu thì lương y nguyên', luong[0] == 200 and luong[1]['ds'] and chu.get(T + 'ns/luong/thang?thang=' + NAY[:7]) == luong, luong)
    m.co('mot', 'hai', 'ba', 'bon')
    m.co('mot', ten='chi-mau')
    d = lay_lai(qua + 'T20:00:00')
    c = chu.get(T + 'trang-toi')[1]['cty']
    kt('Một dự án chỉ có khách mẫu thì không góp số, không kéo tổng của dự án khác về chưa có', [i['ma'] for i in d if not i['ky']] == ['mot'] and c['tien'] == 30_000_000, (d, c))
    m.co('mot', 'hai', 'ba', 'bon')
    m.crm('UPDATE so_nay SET toan_bo=NULL')
    m.co('hai', ten='vua-xoa')
    lay_lai(qua + 'T20:00:00')
    time.sleep(1)
    du = m.crm('SELECT d.ma FROM so_nay s JOIN du_an d ON d.id=s.du_an_id WHERE s.toan_bo IS NOT NULL')
    kt('Dự án vừa xóa khách mẫu thì Trung tâm lấy lại mọi số từ đầu, dự án khác thì không', du == [('hai',)], du)
    ma, r = chu.get(T + f"muc-tieu/so?nguon=doanh_so&ma=&quy={NAY[:4]}-{(int(NAY[5:7]) + 2) // 3}")
    kt('Mục tiêu chung vẫn có số của các dự án thật', ma == 200 and r['nay'], r)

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
