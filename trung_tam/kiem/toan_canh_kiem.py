"""Kiểm Tổng quan 360 phía Trung tâm: gộp người, online, nghỉ, hoa hồng, dự báo, máy tự soi, quyền, dự án hỏng. Chạy: python -X utf8 -B trung_tam/kiem/toan_canh_kiem.py
Dự án là bản giả (du_an_gia.py) thêm /noi-bo/toan-canh, trả đúng những gì ghi trong toan-canh.json cạnh dữ liệu của nó."""
import datetime as dt
import json
import os
import sqlite3
import sys
import threading
import time

DAY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DAY)
from ns_chung import GOC, Nguoi  # noqa: E402
from ns_du_an import DU_AN, May360, goi, ky, ng  # noqa: E402

D = '/tt/api/toan-canh'

with May360(0) as m:
    os.environ['HP_DU_LIEU'] = m.tam  # phần tính dùng chung mã, không đụng dữ liệu thật
    sys.path.insert(0, GOC)
    from trung_tam import toan_canh as tc
    kt = m.kt

    # ---------- Gom số: lượt toàn bộ tới lúc lượt 45 ngày đang chạy thì phải được lấy tiếp ----------
    from trung_tam import gom
    lay_that, luot, mo = gom._lay, [], threading.Event()

    def gia_lay(ma, tu):
        luot.append(tu)
        mo.wait(10)
        if len(luot) == 1 and ma == 'loi':
            raise RuntimeError('dự án đang mở lại')
    gom._lay = gia_lay
    for ma in ('thu', 'loi'):
        luot.clear()
        mo.clear()
        ngan = gom.lay(ma)
        cung = [gom.lay(ma, '2025-01-01'), gom.lay(ma, gom.TU_DAU), gom.lay(ma), gom.lay(ma, '2024-01-01')]
        mo.set()
        ngan.join(10)
        kt(f'gom số ({ma}): lượt hẹp xong thì lấy tiếp đúng một lượt rộng nhất, không chạy chồng, không sót', luot == [gom._cong(gom.hom_nay(), -44), gom.TU_DAU] and all(x is ngan for x in cung) and not (gom._dang or gom._tu or gom._cho), luot)
    luot.clear()
    gom.lay('thu', gom.TU_DAU).join(10)
    gom.lay('thu').join(10)
    kt('gom số: lần gọi sau vẫn lấy bình thường', luot == [gom.TU_DAU, gom._cong(gom.hom_nay(), -44)], luot)
    gom._lay = lay_that

    # ---------- 0. Số cũ trả ngay, tính lại ở nền ----------
    goi_that, dem, cham, hong = tc.du_an.goi, [], [0], [False]

    def gia_goi(ma, *a, **k):
        dem.append(ma)
        time.sleep(cham[0])
        if hong[0]:
            raise tc.Loi('Dự án đang mở lại')
        return goi([]) | {'lan': len(dem)}
    tc.du_an.goi = gia_goi
    K = ('thu', '2026-12-01', '2026-12-01')

    def gia_di(giay):
        with tc._khoa:
            tc._kho[K] = (time.monotonic() - giay, tc._kho[K][1])

    def cho_nen():
        het = time.time() + 20
        while K in tc._dang and time.time() < het:
            time.sleep(.02)
    r1, r2 = tc._hoi(*K, []), tc._hoi(*K, [])
    kt('còn mới thì không hỏi lại dự án', r1 is r2 and len(dem) == 1)
    gia_di(tc.NHO + 1)
    cham[0] = 3  # dự án trả lời chậm hẳn, để máy đang bận vẫn phân biệt được trả ngay với phải chờ
    d1, d2, t0 = [], [], time.monotonic()
    r3, r4 = tc._hoi(*K, d1), tc._hoi(*K, d2)
    kt('số cũ trả ngay, báo đang tính lại, hai người cùng mở chỉ hỏi dự án một lần', r3 is r1 and r4 is r1 and d1 == d2 == ['thu'] and time.monotonic() - t0 < 2 and (cho_nen() or len(dem) == 2), dem)
    d3, cham[0] = [], .1
    kt('tính xong thì lượt sau có số mới, hết báo đang tính', tc._hoi(*K, d3)['lan'] == 2 and not d3)
    gia_di(tc.CU + 1)
    kt('quá cũ thì chờ số mới chứ không đưa số cũ', tc._hoi(*K, d3)['lan'] == 3 and not d3)
    gia_di(tc.NHO + 1)
    kt('chỗ không nhận số cũ thì luôn chờ số mới', tc._hoi(*K)['lan'] == 4)
    gia_di(tc.NHO + 1)
    hong[0], cham[0] = True, 0
    tc._hoi(*K, [])
    cho_nen()
    try:
        tc._hoi(*K, [])
        r5 = 'có số'
    except tc.Loi:
        r5 = 'báo lỗi'
    kt('tính lại không được thì bỏ số cũ, lượt sau báo đúng tình trạng', r5 == 'báo lỗi')
    tc.du_an.goi = goi_that
    tc._kho.clear()

    # ---------- 1. Hoa hồng ----------
    f = tc.hoa_hong
    kt('dự án nộp sẵn thì dùng, kể cả bằng 0', f(ky(hoa_hong=7), tc.DAT0 | {'hoa_hong': 10}) == (7, 'rieng') and f(ky(hoa_hong=0), tc.DAT0) == (0, 'rieng'))
    kt('đã đặt %: tiền đã giao × %', f(ky(), tc.DAT0 | {'hoa_hong': 10}) == (4_000_000, 'dat'))
    kt('trừ chi quảng cáo', f(ky(ads={'chi': 1_500_000}), tc.DAT0 | {'hoa_hong': 10, 'tru_ads': True}) == (2_500_000, 'dat'))
    kt('phải trừ quảng cáo mà chưa có số thì không đoán', f(ky(), tc.DAT0 | {'hoa_hong': 10, 'tru_ads': True})[0] is None and f(ky(da_giao=None), tc.DAT0 | {'hoa_hong': 10})[0] is None)
    kt('chưa đặt thì không có số', f(ky(), tc.DAT0) == (None, '') and f(None, tc.DAT0) == (None, ''))

    # ---------- 2. Dự báo tháng ----------
    def deu(a, b, v):
        return {n: v(dt.date.fromisoformat(n)) if callable(v) else v for n in tc._ngay_giua(a, b)}
    b = tc.du_bao
    kt('bán đều thì bằng số ngày × mỗi ngày', b(deu('2026-10-01', '2026-12-09', 10), '2026-12-10', '2026-10-01') == 310, b(deu('2026-10-01', '2026-12-09', 10), '2026-12-10', '2026-10-01'))
    cn = lambda d: 0 if d.weekday() == 6 else 10  # noqa: E731  Chủ nhật không bán: tháng 12/2026 có 4 Chủ nhật
    kt('đủ 4 tuần thì xét thứ trong tuần', b(deu('2026-10-01', '2026-12-09', cn), '2026-12-10', '2026-10-01') == 270, b(deu('2026-10-01', '2026-12-09', cn), '2026-12-10', '2026-10-01'))
    kt('chưa đủ 4 tuần thì chia đều', b(deu('2026-12-01', '2026-12-10', 10), '2026-12-11', '2026-12-01') == 310)
    kt('mùng 1 lấy trung bình 28 ngày trước', b(deu('2026-10-01', '2026-11-30', 10), '2026-12-01', '2026-10-01') == 310)
    kt('hôm nay chưa hết ngày không kéo nhịp xuống, bán vượt thì lấy số thật', b(deu('2026-10-01', '2026-12-09', 10) | {'2026-12-10': 50}, '2026-12-10', '2026-10-01') == 350)
    kt('chưa có ngày nào thì không dự báo', b({}, '2026-12-10', None) is None and b({'2026-12-10': 5}, '2026-12-10', '2026-12-10') is None)
    kt('mùng 1 chỉ có vài ngày cũ và ngày cuối tháng đều chạy được', b({'2026-11-30': 10}, '2026-12-01', '2026-11-30') == 310 and b(deu('2026-10-01', '2026-12-30', 10), '2026-12-31', '2026-10-01') == 310)

    # ---------- 3. Máy tự soi ----------
    def soi(nguoi=(), ss=None, ngay=20, theo=(), ht=None, **k):
        d = {'ma': 'x', 'ten': 'X', 'loi': '', 'nay': None, 'truoc': None, 'pos': None, 'chua_gan': None, 'khach': None} | k
        return tc.canh({'du_an': [d], 'nguoi': list(nguoi), 'he_thong': ht, 'thang': {'theo': list(theo)}}, ss or {}, ngay, lambda ma, *c: f'/{ma}/#{c[0]}')

    def co(ds, chu, muc=None):
        return any(chu in r['ten'] and muc in (None, r['muc']) for r in ds)
    kt('không có gì lạ thì im', soi(nay=ky(), truoc=ky()) == [], soi(nay=ky(), truoc=ky()))
    kt('hoàn, hủy tăng rõ thì báo, có số thật', co(r := soi(nay=ky(don=80, hoan=15, huy=5), truoc=ky(don=92)), 'hoàn, hủy tăng') and '20%' in r[0]['ct'] and '8%' in r[0]['ct'], r)
    it = ky(don=6, hoan=4, huy=1, ads={'chi': 9_000_000, 'don': 6, 'roas': 1.0, 'hoa_von': 3.0})
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'tong-quan.js'), encoding='utf-8') as f_:
        js = f_.read()
    kt('ô Hoàn, hủy giải thích đúng công thức: trong các đơn lên trong kỳ, bao nhiêu đơn đã hoàn, hủy', 'hp = pt(hong, donH + hong)' in js and 'Trong các đơn lên trong kỳ, tới lúc này bao nhiêu đơn đã hoàn, hủy' in js and 'chia cho tổng của chính số đó' not in js and 'so với tổng số đơn' not in js)
    kt('mẫu dưới 20 đơn thì im', soi(nay=it, truoc=ky(), chua_gan={'don': 6}, khach={'da_mua': 10, 'ngu': 10}) == [], soi(nay=it, truoc=ky(), chua_gan={'don': 6}, khach={'da_mua': 10, 'ngu': 10}))
    kt('quảng cáo dưới hòa vốn', co(soi(nay=ky(ads={'chi': 9_000_000, 'don': 60, 'roas': 2.5, 'hoa_von': 3.0})), 'dưới hòa vốn', 'canh') and co(soi(nay=ky(ads={'chi': 9_000_000, 'don': 60, 'roas': 1.5, 'hoa_von': 3.0})), 'dưới hòa vốn', 'nguy'))
    kt('chưa biết hòa vốn thì không phán', soi(nay=ky(ads={'chi': 9_000_000, 'don': 60, 'roas': 0.5, 'hoa_von': None})) == [])

    def luc(phut):
        return {'luc': (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds'), 'loi': ''}
    kt('POS mất đồng bộ quá 60 phút', co(soi(pos=luc(90)), 'mất đồng bộ', 'canh') and co(soi(pos=luc(3000)), 'mất đồng bộ', 'nguy') and soi(pos=luc(50)) == [])
    kt('doanh số giảm, tăng từ 30%', co(soi(ss={'x': (60, 100, 50, 'a')}), 'giảm 40%', 'canh') and co(soi(ss={'x': (140, 100, 50, 'a')}), 'tăng 40%', 'tot') and soi(ss={'x': (75, 100, 50, 'a')}) == [] and soi(ss={'x': (10, 100, 5, 'a')}) == [])
    kt('đơn chưa gán người trên 30%', co(soi(nay=ky(), chua_gan={'don': 31}), 'chưa rõ người bán') and soi(nay=ky(), chua_gan={'don': 30}) == [])
    ai = [{'ten': 'An', 'cua': [{'ma': 'x', 'qua_han': 6}]}, {'ten': 'Bình', 'cua': [{'ma': 'x', 'qua_han': 15}, {'ma': 'y', 'qua_han': 90}]}]
    kt('việc quá hạn nói ai nhiều nhất, chỉ tính dự án đó', co(r := soi(ai), '21 việc quá hạn') and 'Bình, 15 việc' in r[0]['ct'], r)
    mt = [{'ma': 'x', 'da': 10, 'du_bao': 50, 'muc_tieu': 100}]
    kt('dự báo dưới mục tiêu, đầu tháng thì chưa nói', co(soi(theo=mt), 'chưa đạt mục tiêu', 'nguy') and soi(theo=mt, ngay=2) == [])
    kt('tin tốt khi vượt', co(soi(theo=[mt[0] | {'da': 120, 'du_bao': 150}]), 'đã vượt', 'tot'))
    kt('khách lâu chưa mua là tin nên biết', co(soi(khach={'da_mua': 100, 'ngu': 60}), '60 khách lâu', 'tin'))
    nhieu = soi(ai, {'x': (140, 100, 50, 'a')}, theo=mt, nay=ky(don=40, hoan=30, ads={'chi': 9, 'don': 60, 'roas': 1.5, 'hoa_von': 3.0}), truoc=ky(), pos=luc(90), chua_gan={'don': 31}, khach={'da_mua': 100, 'ngu': 60},
                loi='hỏng', ht={'viec': [{'ten': 'Ổ đĩa', 'muc': 'nguy'}]})
    muc = [('nguy', 'canh', 'tin', 'tot').index(r['muc']) for r in nhieu]
    kt('nặng trước, tối đa 8', len(nhieu) == 8 and muc == sorted(muc) and nhieu[0]['man'] == '#suc-khoe', nhieu)
    kt('viết số kiểu Việt', [tc.tien(v) for v in (1_250_000_000, 12_340_000, 950_000)] == ['1,25 tỷ', '12,3 triệu', '950.000 đồng'], [tc.tien(v) for v in (1_250_000_000, 12_340_000, 950_000)])

    # ---------- 4. Trên máy chủ thật, bốn dự án ----------
    # một: đủ số; hai: đủ số; ba: báo lỗi; bốn: bản cũ, chưa có đường này
    m.ghi_so('mot', goi([ng(2, 'Người a', tien=30, don=3, khach=5, qua_han=2), ng(8, 'Trần Đức', tien=7, don=1)]))
    m.ghi_so('hai', goi([ng(2, 'Tên khác', tien=20, don=2, khach=4, qua_han=1), ng(9, 'TRAN DUC', tien=1, don=1), ng(10, 'Trần Đức', tien=2, don=1)], nay=ky(hoa_hong=9_000_000)))
    m.ghi_so('ba', {'loi': 'Số đang tính lại'})
    m.crm("UPDATE tai_khoan SET vai_he_thong='ke_toan' WHERE id=7")
    id_ = dict(m.crm('SELECT ma,id FROM du_an'))
    for tk, da, nguoi, mo in ((5, 'mot', 2, 1), (5, 'hai', 2, 1), (3, 'mot', 1, 2), (7, 'hai', 3, 2)):
        m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,?)', tk, id_[da], nguoi, mo)
    c = m.db()
    c.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,trang_thai,tao) VALUES(?,'phep','2026-12-22','2026-12-22','','duyet','x'),(?,'phep','2026-12-22','2026-12-22','chieu','duyet','x'),(?,'phep','2026-12-22','2026-12-22','','cho','x')", (m.nv['b'], m.nv['tn'], m.nv['c']))
    c.commit()
    chu, gd, a, ktoan = (m.nguoi(t) for t in ('chu', 'gd', 'a', 'c'))
    for _ in range(100):
        if all(d['trang_thai'] == 'chay' for d in chu.get('/tt/api/tong-quan')[1]['ds']):
            break
        time.sleep(.1)
    kt('ghi nhận đang dùng', a.post('/tt/api/dung', {'ma': 'mot', 'may': 'Chrome', 'ds': [['viec', 1, 30, 0]]})[0] == 200)
    time.sleep(.5)
    ma, kq = chu.get(D)
    kt('Chủ hệ thống xem được cả bốn dự án', ma == 200 and [d['ma'] for d in kq['du_an']] == sorted(id_, key=id_.get), kq if ma != 200 else [d['ma'] for d in kq['du_an']])
    da = {d['ma']: d for d in kq['du_an']}
    kt('dự án hỏng vẫn trả phần khác', da['ba']['loi'] == 'Số đang tính lại' and da['ba']['nay'] is None and da['mot']['loi'] == '' and da['mot']['nay']['don'] == 100, da['ba'])
    kt('dự án bản cũ nói dễ hiểu', 'bản cũ' in da['bon']['loi'], da['bon']['loi'])
    m.crm("DELETE FROM so_ngay WHERE du_an_id=? AND khoa='doanh_so' AND ngay<?", id_['hai'], kq['tu'])
    k2 = {d['ma']: d for d in chu.get(D)[1]['du_an']}
    kt('kỳ trước gần như chưa có số thì báo để màn không so', k2['hai']['truoc_thieu'] is True and k2['mot']['truoc_thieu'] is False, k2['hai'])
    kt('có doanh số từng ngày', len(da['mot']['ngay']) == int(kq['den'][8:]) and da['mot']['ngay'][-1] == 10_000_000, da['mot']['ngay'])
    kt('hoa hồng: hai nộp sẵn, một chưa đặt', (da['hai']['hoa_hong'], da['hai']['hoa_hong_cach'], da['mot']['hoa_hong'], da['mot']['hoa_hong_cach']) == (9_000_000, 'rieng', None, ''))
    theo = {p['tk']: p for p in kq['nguoi'] if p['tk']}
    p = theo[5]
    kt('gộp một người ở hai dự án', (p['ten'], p['tien'], p['don'], p['khach'], p['qua_han'], {c_['ma'] for c_ in p['cua']}) == ('Người a', 50, 5, 9, 3, {'mot', 'hai'}), p)
    kt('đang online, biết đang ở đâu', p['tt'] == 'online' and p['dang_o'].endswith('Dự án Một') and p['giay'] == 30 and p['cuoi'], p)
    duc = sorted(p['tien'] for p in kq['nguoi'] if tc._khoa_ten(p['ten']) == 'tran duc')
    kt('chưa nối tài khoản thì gộp theo tên không dấu, trùng tên trong một dự án vẫn là hai người', duc == [2, 8], duc)
    kt('nghỉ phép có đơn duyệt', theo[6]['tt'] == 'nghi' and theo[6]['cong']['ly_do'] == 'Nghỉ phép năm', theo[6])
    kt('nghỉ buổi chiều thì buổi sáng chưa nghỉ', theo[4]['tt'] == 'vang_mat' and 'buổi chiều' in theo[4]['cong']['ly_do'], theo[4])
    kt('người không ở dự án nào và Chủ hệ thống vẫn hiện, chưa có số thì trống', {1, 2, 8} <= set(theo) and theo[8]['tien'] is None and theo[1]['cua'] == [], theo.keys())
    kt('chưa dùng chấm công thì không báo vắng', theo[5]['cong'] is None and kq['quan_so'] == {'tong': 8, 'online': 1, 'dang_lam': 1, 'nghi': 1, 'chua_cham': None}, (theo[5]['cong'], kq['quan_so']))
    kt('chưa có mức lương thì không có quỹ lương', kq['luong'] is None, kq['luong'])
    kt('sức khỏe hệ thống có đủ', kq['he_thong']['muc'] == 'nguy' and kq['he_thong']['tong'] == kq['he_thong']['tot'] + len(kq['he_thong']['viec']) and all(v['man'][0] == '#' for v in kq['he_thong']['viec']), kq['he_thong'])
    t = kq['thang']
    so_ngay = tc.N.dau_cuoi(t['thang'])[1]
    kt('dự báo tháng khớp số gom', t['da'] == 4 * 10_000_000 * int(kq['den'][8:]) and t['du_bao'] == 4 * 10_000_000 * int(so_ngay[8:]) and t['muc_tieu'] is None, t)
    kt('có báo dự án hỏng', any(r['ma'] == 'ba' for r in kq['canh']) and kq['canh'][0]['man'] == '#suc-khoe', kq['canh'])
    chu.get(D)
    with open(os.path.join(m.tam, 'mot', 'toan-canh.json.dem')) as f_:
        kt('nhớ kết quả, không hỏi dự án lần nữa', len(f_.read()) == 1)

    # ---------- 5. Quyền ----------
    kt('thành viên, HR, chưa đăng nhập bị từ chối', [a.get(D)[0], m.nguoi('hr').get(D)[0], Nguoi(m.cong).get(D)[0]] == [403, 403, 401])
    ma, g = gd.get(D)
    kt('Giám đốc chỉ thấy dự án mình được xem', ma == 200 and [d['ma'] for d in g['du_an']] == ['mot'] and {c_['ma'] for p in g['nguoi'] for c_ in p['cua']} == {'mot'} and [i['ma'] for i in g['chua_gan']] == ['mot'], g)
    kt('Giám đốc không thấy sức khỏe hệ thống', g['he_thong'] is None and all(r['ma'] == 'mot' for r in g['canh']), g['canh'])
    ma, k_ = ktoan.get(D)
    kt('Kế toán không thấy số và tên dự án khác', ma == 200 and [d['ma'] for d in k_['du_an']] == ['hai'] and 'Dự án Một' not in json.dumps(k_, ensure_ascii=False), k_)
    kt('chỉ xem tổng quan thì không có đường dẫn vào dự án', all(not r['man'] for r in k_['canh']), k_['canh'])

    # ---------- 6. Đặt mục tiêu, hoa hồng ----------
    for sai in ({'muc_tieu': 0}, {'muc_tieu': -5}, {'muc_tieu': '100'}, {'muc_tieu': 1.5}, {'muc_tieu': True}, {'hoa_hong': 101}, {'hoa_hong': -1}, {'hoa_hong': '10'}, {'tru_ads': 1}):
        kt(f'chặn {sai}', chu.post(D + '/dat', {'ma': 'mot', **sai})[0] == 400)
    kt('chặn dự án lạ', chu.post(D + '/dat', {'ma': 'la', 'muc_tieu': 5})[0] == 404)
    kt('chỉ Chủ hệ thống đặt được', [n.post(D + '/dat', {'ma': 'mot', 'muc_tieu': 5})[0] for n in (gd, ktoan, a)] == [403] * 3)
    kt('chặn rồi thì chưa lưu gì', m.crm("SELECT COUNT(*) FROM rieng WHERE khoa='toan_canh'")[0][0] == 0)
    ma, r = chu.post(D + '/dat', {'ma': 'mot', 'muc_tieu': 900_000_000, 'hoa_hong': 12.5, 'tru_ads': False})
    kt('đặt được', ma == 200 and r['dat'] == {'muc_tieu': 900_000_000, 'hoa_hong': 12.5, 'tru_ads': False}, r)
    chu.post(D + '/dat', {'ma': 'mot', 'muc_tieu': 900_000_000, 'hoa_hong': 12.5, 'tru_ads': False})
    nk = m.crm("SELECT chi_tiet,du_an_id FROM nhat_ky WHERE viec='Đặt mục tiêu, hoa hồng'")
    kt('ghi nhật ký một lần, lưu lại y hệt thì không ghi', len(nk) == 1 and '900 triệu' in nk[0][0] and '12,5%' in nk[0][0] and nk[0][1] == id_['mot'], nk)
    kq = chu.get(D)[1]
    d = kq['du_an'][[i['ma'] for i in kq['du_an']].index('mot')]
    kt('hoa hồng tính theo mức vừa đặt, không chờ hết nhớ', (d['hoa_hong'], d['hoa_hong_cach']) == (5_000_000, 'dat'), d)
    kt('mới một dự án đặt thì chưa có tổng mục tiêu', kq['thang']['muc_tieu'] is None and next(i for i in kq['thang']['theo'] if i['ma'] == 'mot')['muc_tieu'] == 900_000_000, kq['thang'])
    kt('Giám đốc có đủ mục tiêu các dự án mình xem', gd.get(D)[1]['thang']['muc_tieu'] == 900_000_000)
    kt('bỏ mục tiêu', chu.post(D + '/dat', {'ma': 'mot', 'muc_tieu': None})[1]['dat'] == {'muc_tieu': None, 'hoa_hong': 12.5, 'tru_ads': False})

    # ---------- 7. Có chấm công, có lương ----------
    c.execute("INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,'2026-12-22','2026-12-22T08:20:00','vao','x')", (m.nv['tn'],))
    c.execute("INSERT INTO muc_luong(nv_id,tu,luong,tao) VALUES(?,'2026-01-01',10000000,'x')", (m.nv['tn'],))
    c.execute("INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,'2026-12-21','2026-12-21T08:20:00','vao','x'),(?,'2026-12-21','2026-12-21T17:40:00','ra','x')", (m.nv['tn'],) * 2)
    c.commit()
    c.close()
    kq = chu.get(D)[1]
    theo = {p['tk']: p for p in kq['nguoi'] if p['tk']}
    kt('đã bấm bắt đầu thì đang làm', theo[4]['tt'] == 'dang_lam' and theo[4]['cong']['vao'] == '08:20', theo[4])
    kt('có chấm công thì đếm người chưa chấm', kq['quan_so']['chua_cham'] == 4 and kq['quan_so']['dang_lam'] == 2 and theo[2]['cong']['tt'] == 'chua', kq['quan_so'])
    kt('có mức lương thì có quỹ lương', kq['luong'] and kq['luong']['thang'] == '2026-12' and kq['luong']['tong'] > 0 and gd.get(D)[1]['luong'] == kq['luong'], kq['luong'])
    m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id=5')
    kq = chu.get(D)[1]
    kt('tài khoản đã khóa vẫn giữ doanh số, không tính vào quân số', next(p for p in kq['nguoi'] if p['tk'] == 5)['tt'] == 'khoa' and kq['quan_so']['tong'] == 7, kq['quan_so'])

    # ---------- 8. Dự án chậm không giữ cả màn ----------
    m.ghi_so('hai', goi([]) | {'cho': 9})
    hom_qua = (dt.date.today() - dt.timedelta(1)).isoformat()
    bd = time.time()
    ma, kq = chu.get(f'{D}?tu={hom_qua}&den={hom_qua}')
    da = {d['ma']: d for d in kq['du_an']}
    kt('dự án chậm bị bỏ sau 6 giây, dự án khác vẫn có số', ma == 200 and 'quá lâu' in da['hai']['loi'] and da['mot']['nay'] and time.time() - bd < 9, (time.time() - bd, da['hai']['loi']))
    kt('ngày sai bị từ chối', chu.get(D + '?tu=2026-13-01')[0] == 400)
