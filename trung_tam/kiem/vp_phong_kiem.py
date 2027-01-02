"""Kiểm phần theo phòng của màn Văn phòng: mô tả công việc, số riêng từng phòng, kết quả việc được giao, màn đang mở. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/vp_phong_kiem.py"""
import ast
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import Nguoi  # noqa: E402
from ns_du_an import May360, goi, ky, ng  # noqa: E402

T = '/tt/api/'
VP, PH, GOC = T + 'van-phong', T + 'van-phong/phong', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAY = time.strftime('%Y-%m-%d')
ngay = lambda n: time.strftime('%Y-%m-%d', time.localtime(time.time() + n * 86400))  # noqa: E731


def doc(ten):
    with open(os.path.join(GOC, ten), encoding='utf-8') as f:
        return f.read()


with May360(0) as m:
    kt = m.kt
    m.gio(NAY + 'T09:00:00')
    ton = {'cho_giao': {'so': 7, 'tien': 1}, 'dang_giao': {'so': 4, 'tien': 1}, 'chua_thu': {'so': 2, 'tien': 1}, 'su_co': 3}
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'Quản lý cũ')], nay=ky(ads={'chi': 1000, 'dt': 5000, 'don': 2} if ma == 'mot' else None), ton=ton if ma == 'mot' else None))
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, hr=hr, gd=gd, tn=tn, a=a, b=b, c=c, la=la).items()}
    m.crm('DELETE FROM thanh_vien')
    m.crm("INSERT INTO thanh_vien(tai_khoan_id,du_an_id) SELECT ?,id FROM du_an WHERE ma='mot'", I['gd'])
    # ---------- Mô tả công việc ----------
    d = chu.get(VP)[1]
    ma_ph = set(re.findall(r"id: '(\w+)'", doc('web/js/vp-mat-bang.js').split('PHONG', 1)[1].split('];', 1)[0]))
    kt('mọi phòng trong hình đều có mô tả sẵn, không thừa phòng lạ', ma_ph == set(d['mo_ta']) and all(v['mo_ta'] and v['sua'] is False for v in d['mo_ta'].values()), (ma_ph, set(d['mo_ta'])))
    moi = {'ph': 'media', 'mo_ta': '  Làm   video ', 'viec': ['Quay', '  ', 'Dựng <b>']}
    kt('Nhân viên, Nhân sự, người chưa đăng nhập không sửa được mô tả', [u.post(PH, moi)[0] for u in (a, tn, hr, m.khach() if hasattr(m, 'khach') else a)][:3] == [403] * 3)
    ma, r = gd.post(PH, moi)
    kt('Lãnh đạo sửa được, bỏ dòng trống, gọn khoảng trắng', ma == 200 and r['phong']['media'] == {'mo_ta': 'Làm video', 'viec': ['Quay', 'Dựng <b>'], 'sua': True} and chu.get(VP)[1]['mo_ta']['media']['mo_ta'] == 'Làm video', r)
    xau = [{'ph': 'media', 'mo_ta': '', 'viec': []}, {'ph': 'media', 'mo_ta': 'x' * 201, 'viec': []}, {'ph': 'media', 'mo_ta': 'x', 'viec': ['v'] * 9}, {'ph': 'media', 'mo_ta': 'x', 'viec': ['v' * 121]}, {'ph': 'media', 'mo_ta': 'x', 'viec': 'abc'}, {'ph': 'media', 'mo_ta': 1, 'viec': []}, {'ph': 'media', 'mo_ta': 'x', 'viec': [{}]}]
    kt('dữ liệu sai bị từ chối, bản đang có giữ nguyên', [chu.post(PH, x)[0] for x in xau] == [400] * 7 and chu.get(VP)[1]['mo_ta']['media']['mo_ta'] == 'Làm video')
    kt('phòng không có thì 404', [chu.post(PH, {'ph': p, 'mo_ta': 'x', 'viec': []})[0] for p in ('khong', '', None, ['gd'])] == [404] * 4)
    chu.post(PH, {'ph': 'it', 'mo_ta': 'Giữ máy chạy', 'viec': []})
    r = chu.post(PH, {'ph': 'media', 'mau': True})[1]['phong']
    kt('về mẫu chỉ đổi đúng phòng đó', r['media']['sua'] is False and 'video' in r['media']['mo_ta'] and r['it'] == {'mo_ta': 'Giữ máy chạy', 'viec': [], 'sua': True}, r)
    kt('việc sửa có vào Nhật ký', 'mô tả công việc của phòng' in str(chu.get(T + 'nhat-ky')[1]))
    # ---------- Số của phòng ----------
    so = {x['ma']: x['so'] for x in chu.get(VP)[1]['du_an']}
    kt('dự án có nguồn mới có số quảng cáo, đơn chờ giao; dự án khác để trống', so['mot'] == {'ads': {'chi': 1000, 'dt': 5000, 'don': 2}, 'ton': {'cho_giao': 7, 'dang_giao': 4, 'chua_thu': 2, 'su_co': 3}} and so['hai'] == {}, so)
    import json
    import subprocess
    lenh = "import json,sys; from trung_tam.vp_phong import so_du_an as s; t=json.loads(sys.argv[1]); print(json.dumps([s({'ton': t}, True)['ton'].get('cho_ck'), s({'ton': {**t, 'cho_ck': {'so': 5, 'tien': 9}}}, True)['ton']['cho_ck']]))"
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', lenh, json.dumps(ton)], capture_output=True, text=True, encoding='utf-8', cwd=os.path.dirname(GOC), env=dict(os.environ))
    kt('dự án để riêng đơn chờ: có thêm số đơn chờ xác nhận chuyển khoản, dự án khác không có', r.stdout.strip() == '[null, 5]', r.stdout + r.stderr[-300:])
    kt('số lỗi phần mềm chỉ Chủ hệ thống thấy', isinstance(chu.get(VP)[1]['chung']['loi'], int) and gd.get(VP)[1]['chung']['loi'] is None)
    kt('Lãnh đạo chỉ có số dự án mình là thành viên', [x['ma'] for x in gd.get(VP)[1]['du_an']] == ['mot'])
    cu = chu.get(VP + '?ngay=' + ngay(-3))[1]
    kt('ngày cũ không có tồn đơn, số chung, màn đang mở, giờ thao tác cuối', cu['chung'] is None and all('ton' not in x['so'] for x in cu['du_an']) and not any(p['o_man'] or p['cuoi'] for p in cu['nguoi']))
    # ---------- Kết quả việc được giao ----------
    for ten, ai, han, tt, xong in (('x1', 'a', ngay(0), 3, NAY + 'T08:00:00'), ('x2', 'a', ngay(-2), 3, ngay(-1) + 'T08:00:00'), ('x3', 'a', ngay(-1), 1, ''), ('x4', 'a', ngay(-20), 3, ngay(-20) + 'T08:00:00')):
        m.crm('INSERT INTO giao_viec(ten,giao,ai,han,tt,tao,xong_luc) VALUES(?,?,?,?,?,?,?)', ten, I['chu'], I[ai], han, tt, ngay(-21) + 'T08:00:00', xong)
    XG = lambda u, i, q='': next((p['giao_xong'] for p in u.get(VP + q)[1]['nguoi'] if p['tk'] == I[i]), '?')  # noqa: E731
    kt('đếm đúng: xong hôm nay 1, xong 7 ngày 2, tới hạn 3, đúng hạn 1', XG(chu, 'a') == {'nay': 1, 'bay': 2, 'han': 3, 'dung': 1}, XG(chu, 'a'))
    kt('người không có việc nào là số 0, khác với không được xem', XG(chu, 'c') == dict.fromkeys(('nay', 'bay', 'han', 'dung'), 0), XG(chu, 'c'))
    kt('xem ngày hôm qua thì đếm theo hôm qua', XG(chu, 'a', '?ngay=' + ngay(-1)) == {'nay': 1, 'bay': 1, 'han': 2, 'dung': 0}, XG(chu, 'a', '?ngay=' + ngay(-1)))
    m.crm("UPDATE tai_khoan SET vai_he_thong='ke_toan' WHERE id=?", I['c'])
    c = m.nguoi('c')
    kt('Kế toán không phải cấp trên thì không thấy kết quả việc của người khác, và không sửa được mô tả', XG(c, 'a') is None and c.post(PH, moi)[0] == 403, XG(c, 'a'))
    # ---------- Giao diện ----------
    js, man = doc('web/js/vp-phong.js'), set(re.findall(r"^    '([\w-]+)':", doc('man_hinh.py'), re.M))
    khai = {i for dong in re.findall(r"\b(?:sale|mkt|vh|it): '([^']+)'", js) for i in dong.split()}
    kt('mã màn gắn với phòng đều là màn có thật', len(khai) > 25 and not khai - man, khai - man)
    kt('không còn đi lại ngẫu nhiên', 'random' not in doc('web/js/vp-luat.js') and 'VP.rd' not in doc('web/js/vp-luat.js'))
    nd, do_ = doc('web/js/vp-nhan-dien.js'), doc('web/js/vp-do.js')
    kt('đồng phục không chọn ngẫu nhiên, đổi theo tháng', 'random' not in nd and 'VP.rd' not in nd.split('VP.songDiem')[0] and 'VP.muaCua' in nd and 'VP.dongPhuc(n.ph, n.nu, this.thangNay, p.h)' in doc('web/js/vp-luat.js'))
    # ---------- Bối cảnh ----------
    bc = doc('web/js/vp-boi-canh.js')
    ma_bc = re.findall(r"\{ ma: '(\w+)', ten:", bc)
    kt('có mặt bằng gốc và ít nhất hai bối cảnh nhiều tầng, đủ ảnh nhỏ .jpg dưới 20 KB', ma_bc[0] == 'ngang' and len(ma_bc) >= 3 and all(os.path.getsize(os.path.join(GOC, 'web', 'img', f'vp-canh-{b}.jpg')) < 20000 for b in ma_bc), ma_bc)
    for b in ma_bc[1:]:
        s = doc(f'web/js/vp-toa-{b}.js')
        dat, tang = s.split('phong: {', 1)[1].split('}', 1)[0], [int(x) for x in re.findall(r'\w+: \[[-\d.]+, [-\d.]+, (\d)', s.split('phong: {', 1)[1].split('}', 1)[0])]
        kt(f'bối cảnh {b}: đủ mọi phòng, có từ ba tầng', set(re.findall(r'(\w+): \[', dat)) == ma_ph and len(set(tang)) >= 3, (dat, tang))
        cho = {k: float(v) for k, v in re.findall(r'\b(le|tra): \[([-\d.]+)', dat)}
        kt(f'bối cảnh {b}: Phòng chờ và Lễ tân liền khối như mặt bằng gốc', abs(cho['tra'] - cho['le'] - 6.4) < .001, cho)
    kt('tệp bối cảnh không vượt 300 dòng', all(doc('web/js/' + f).count('\n') <= 300 for f in os.listdir(os.path.join(GOC, 'web', 'js')) if f.startswith(('vp-toa', 'vp-boi'))))
    kt('biển tên tòa nhà lấy tên công ty đang dùng, không ghi cứng', all('VP.tenCty()' in doc(f'web/js/vp-toa-{b}.js') and 'Hải Phong' not in doc(f'web/js/vp-toa-{b}.js') for b in ma_bc[1:]) and 'VP.logoRieng(' in doc('web/js/van-phong.js'))
    kt('Văn phòng có đủ bảy bối cảnh', ma_bc == ['ngang', 'thap', 'co', 'cang', 'dem', 'ho', 'doi'], ma_bc)
    # ---------- Bối cảnh mặc định của từng người ----------
    BC = '/tt/api/toi/boi-canh'
    canh = lambda ai: ai.get('/tt/api/toi')[1]['user']['canh']
    chua, a, b = Nguoi(m.cong), m.nguoi('a'), m.nguoi('b')
    ma_nao = re.findall(r"\{ ma: '([\w-]+)', ten:", doc('web/js/bo-nao-canh.js'))
    ma_pm = re.findall(r"\{ ma: '([\w-]+)', ten:", doc('web/js/sa-ban-canh.js'))
    kho = re.search(r'^CANH = (\{.*?\})$', doc('boi_canh.py'), re.M | re.S)[1]
    kt('mã bối cảnh ở máy chủ khớp với các màn', ast.literal_eval(kho) == {'van-phong': tuple(ma_bc), 'van-phong-ai': tuple(ma_bc), 'bo-nao': tuple(ma_nao), 'phong-may': tuple(ma_pm)}, kho)
    kt('chưa đặt mặc định thì để trống', canh(a) == {}, canh(a))
    kt('đặt mặc định từng nơi, nơi này không đè nơi kia', a.post(BC, {'noi': 'van-phong', 'ma': 'ho'})[1] == {'canh': {'van-phong': 'ho'}} and a.post(BC, {'noi': 'bo-nao', 'ma': 'sao'})[0] == 200 and canh(a) == {'van-phong': 'ho', 'bo-nao': 'sao'}, canh(a))
    kt('mặc định của ai người đó giữ', canh(b) == {}, canh(b))
    kt('đặt lại thì theo lần sau', a.post(BC, {'noi': 'van-phong', 'ma': 'dem'})[0] == 200 and canh(a)['van-phong'] == 'dem')
    kt('nơi lạ, cảnh lạ, sai kiểu bị từ chối và không đổi gì', [a.post(BC, d)[0] for d in ({'noi': 'khac', 'ma': 'ho'}, {'noi': 'van-phong', 'ma': 'sao'}, {'noi': ['van-phong'], 'ma': 'ho'}, {'noi': 'van-phong', 'ma': {'a': 1}}, {})] == [400] * 5 and canh(a) == {'van-phong': 'dem', 'bo-nao': 'sao'})
    kt('không đặt hộ được người khác, chưa đăng nhập thì 401', a.post(BC, {'noi': 'van-phong', 'ma': 'co', 'id': I['b'], 'uid': I['b']})[0] == 200 and canh(b) == {} and chua.post(BC, {'noi': 'van-phong', 'ma': 'ho'})[0] == 401)
    kt('hai màn dùng chung phần nhớ cảnh và tên hiện ngay', all("CanhNho('" + n in doc('web/js/' + f) for n, f in (('van-phong', 'vp-boi-canh.js'), ('bo-nao', 'bo-nao-canh.js'))) and all('TenNhanh?.giu(' in doc('web/js/' + f) for f in ('vp-san.js', 'bo-nao-3d.js', 'bo-nao-vu-tru.js')))
    # ---------- Văn phòng Agent: cả bốn phòng AI ngồi chung ----------
    sys.path.insert(0, os.path.dirname(GOC))
    from trung_tam import doi_lap_trinh, nv_ai_ca
    from trung_tam.ten_ai import HO_TEN
    vs = doc('web/js/va-san.js')
    o_dau = {i: p for p, ds in re.findall(r"\b(gd|hop2|media|it|le|sale): '([^']+)'", vs.split('CHO = ', 1)[1].split('}).flatMap', 1)[0]) for i in ds.split()}
    nu = set(re.search(r"NU = new Set\('([^']+)'", vs)[1].split())
    kt('mã agent khai chỗ ngồi, khai gương mặt đều có thật', len(o_dau) == 21 and not set(o_dau) - set(HO_TEN) and nu <= set(HO_TEN), (set(o_dau) | nu) - set(HO_TEN))
    tat = lambda i: o_dau.get(i) or {'cn': 'vh', 'mkt': 'mkt', 'media': 'sale', 'qc': 'hop1'}['cn' if i in {v['ma'] for v in doi_lap_trinh.VAI} else nv_ai_ca.VAI[i]['doi']]  # noqa: E731
    dong = {p: sum(tat(i) == p for i in HO_TEN) for p in ('gd', 'mkt', 'media', 'it', 'hop2', 'vh', 'sale', 'hop1', 'le')}
    CHO_NGOI = {'gd': 4, 'mkt': 6, 'media': 4, 'it': 4, 'hop2': 6, 'vh': 8, 'sale': 23, 'hop1': 8, 'le': 2}  # bàn và ghế trong vp-mat-bang.js
    kt('phòng nào cũng đủ ghế cho agent ngồi, không ai phải đứng', all(dong[p] <= CHO_NGOI[p] for p in dong), dong)
    kt('chỉ Chủ hệ thống có màn Văn phòng Agent', 'van-phong-ai' in chu.get(T + 'toi')[1]['user']['quyen'] and not any('van-phong-ai' in u.get(T + 'toi')[1]['user']['quyen'] for u in (gd, hr, a)))
    kt('đang mở tòa nhà mà trình duyệt tắt hình 3D thì mở lại về mặt bằng một tầng, không tắt đi tắt lại', re.search(r"hong: \(\) => \{[^}]*VP\.canhHong\(", doc('web/js/vp-khung.js')))
    kt('màn nói rõ phần nào thật, phần nào minh họa', 'xe cộ là hình minh họa' in doc('web/js/vp-khung.js'))
    kt('nội thất dùng đúng ba màu chính của thương hiệu', all(m in do_ for m in ('#0D2B4D', '#2C5D91', '#C99D3E')))
    kt('ảnh đại diện chỉ đọc trên máy người xem, không gửi đi', 'fetch' not in nd and 'POST' not in nd and 'toDataURL' not in nd)
