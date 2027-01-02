"""Dự án để riêng đơn POS Cake còn chờ xác nhận (cho_rieng, như Msmile): đơn đó không được lẫn vào số của màn nào, mọi màn ra cùng một số.

Kèm hai chỗ dễ lệch khác của dự án nối POS Cake: món chưa khớp mã, và đơn có trước lúc nối mà hôm nay giao xong."""
import json
import os
import shutil

from .pancake import G, KHOA, Gia, cho_luot, don_gia, mo_may, mon
from .pos_ban import ng
from .toan_canh import goi

N = 60 * 24


def mo(t, gia):
    """Mở máy bằng bản chép của dự án, khai như Msmile: có sẵn đơn cũ, tính từ một ngày, để riêng đơn chờ. Trả lay() để lấy thêm một lượt."""
    moi = os.path.join(t.tmp.name, 'du_an', t.kb['ma'])
    shutil.copytree(os.environ['CRM_DU_AN'], moi, ignore=shutil.ignore_patterns('__pycache__', 'lich-su', 'hinh', '*.db'))
    with open(os.path.join(moi, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump({**t.kb, 'bien_the': ['mau_sac', 'size'], 'ket_noi': {'pancake': dict(shop='77', giu_don_cu=True, tinh_tu=ng(-25), cho_rieng=True)}}, f)
    mo_may(t, gia.goc, moi)
    t.du_an = moi
    t.ql.post(G + '/khoa', khoa=KHOA)

    def lay(duong='/ngay', **k):
        n = t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
        t.ql.post(G + duong, **k)
        r = cho_luot(t, n)
        t.ok('lấy đơn xong', r[5] == '', r)
    lay('/bat', shop='77', ngay=30)
    return lay


def kiem(t):
    ok, ql, s1, gia = t.ok, t.ql, t.s1, Gia()
    camp = {'id': 'c1', 'name': 'Camp thử', 'status': 'ACTIVE', 'ad_account': {'id': 'tk1', 'name': 'TK', 'currency': 'VND'}, 'insights': {'spend': 50000, 'ad_ids': []}}
    gia.them['/campaigns_v2'] = [camp]
    qc = dict(p_utm_campaign='c1')
    khong = dict(total_discount=0, shipping_fee=0)
    # goi x2 = 200.000 - 10.000 + 30.000 = 220.000
    don_gia(gia, '0916000001', 3, tao=-12 * N)                                                    # khách cũ: mua kỳ trước, hôm nay mới báo giao xong
    lay = mo(t, gia)
    don_gia(gia, '0916000001', 0, tao=-1 * N, **qc)                                               # khách cũ đặt thêm, còn ở bước Mới
    don_gia(gia, '0916000002', 17, tao=-1 * N, **qc)                                              # khách mới, chờ xác nhận
    don_gia(gia, '0916000003', 1, tao=-1 * N, **qc)                                               # đã xác nhận: đơn duy nhất được tính, 220.000
    lay(doi_chieu=True)
    ky = dict(tu=ng(-6), den=ng(0))
    xem = lambda p, **k: ql.get(p, **{**ky, **k})  # noqa: E731
    ok('đủ bốn đơn, hai đơn còn chờ', sorted(r[0] for r in t.sql('SELECT tt_goc FROM don_pos')) == [0, 1, 3, 17])
    cap = (220000, 1)

    # ---------- Mọi màn cùng một số ----------
    so = {'Dashboard': (lambda d: (d['doanh_thu'], d['so_don']))(xem('dashboard')[1]['nay']['tong'])}
    for ten, duong in (('Tổng quan', 'bao_cao'), ('Doanh số', 'bao_cao/doanh_so'), ('Nhân sự', 'bao_cao/nhan_su')):
        d = xem(duong)[1]['tong']
        d = d.get('nay', d)
        so[ten] = (d['doanh_thu'], d['so_don'])
    d = xem('don')[1]['tinh']
    so['Đơn hàng'] = (d['doanh_thu'], d['so_don'])
    d = xem('bao_cao/san_pham')[1]['tong']['nay']
    so['Sản phẩm'] = (d['tien'] + d['ship'], d['so_don'])
    d = xem('bao_cao/tuy_chinh', ch=json.dumps(dict(dong='nguon', so=['tien', 'so_don'])))[1]['tong']
    so['Phân tích'] = (d['tien'], d['so_don'])
    for ten, k in (('Nguồn bán', {}), ('Nguồn bán, cả đơn cũ', dict(ca_cu=1))):
        st, d = xem('pos/ban', **k)
        so[ten] = (d['tong']['tien'], d['tong']['so_don'])
        so[ten + ', biểu đồ'] = (sum(sum(c[1]) for c in d['duong']), d['tong']['so_don'])
        b = xem('pos/ban/bang', chieu='camp', **k)[1]['ds']
        so[ten + ', bảng'] = (sum(r['tien'] for r in b), sum(r['so_don'] for r in b))
    d = goi(t, ['/noi-bo/toan-canh', dict(ky, ttu=ng(-13), tden=ng(-7))], ['/noi-bo/so-ngay', dict(tu=ng(-13), den=ng(0))], *(['/noi-bo/van-phong', dict(ngay=ng(-i))] for i in range(14)))
    tc, ngay, vp = d[0], d[1]['ngay'], d[2:]
    so['Trung tâm'] = (tc['nay']['tien'], tc['nay']['don'])
    for ten, s in so.items():
        ok(f'{ten}: không cộng đơn chờ xác nhận', s == cap, so)
    d = xem('pos/ban')[1]
    ok('Nguồn bán: đơn chờ không thành đơn hủy, hoàn; kỳ trước vẫn đủ', (d['tong']['huy'], d['tong']['hoan'], d['tong']['truoc_tien']) == (0, 0, 220000), d['tong'])
    if d['qc']:  # Msmile xem quảng cáo ở màn riêng
        ok('Nguồn bán: đơn của chiến dịch cũng bỏ đơn chờ', [(c['so_don'], c['tien']) for c in d['qc']['ds']] == [(1, 220000)], d['qc'])

    # ---------- Kết quả đợt chia khách ----------
    t.sql("INSERT INTO chia_dot(id,luc,user_id,moi_ngay,tu,den) VALUES(1,?,1,10,?,?)", ng(-2) + 'T00:00:00', ng(-2), ng(0))
    for (kh,) in t.sql("SELECT id FROM customers WHERE phone IN('0916000001','0916000002','0916000003')"):
        t.sql("INSERT INTO chia_khach(dot,customer_id,owner_id,nhom,ngay) VALUES(1,?,?,'chua_mua',?)", kh, t.id1, ng(-2))
    d = ql.get('chia_khach')[1]['dot'][0]
    ok('Chia khách: doanh số của đợt bằng Báo cáo, không cộng đơn chờ xác nhận', (d['so'], d['tien'], d['da_mua']) == (3, *cap), d)
    t.sql('DELETE FROM chia_khach')
    t.sql('DELETE FROM chia_dot')

    # ---------- Khách cũ mua lại ----------
    n = tc['nay']
    ok('khách cũ mua lại: chỉ đếm đơn đã tính vào doanh số', [n[k] for k in ('don_dem', 'khach_mua', 'don_cu', 'tien_cu')] == [1, 1, 0, 0], n)
    don_gia(gia, '0916000001', 1, tao=-1 * N)
    lay()
    # Đơn cũ nạp từ tệp nằm trong kỳ: không vào doanh số nên cũng không vào tiền khách cũ
    c = t.sql("SELECT id FROM customers WHERE phone='0916000001'")[0][0]
    t.sql("INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created,cu) VALUES(?,900000,900000,'A','0916000001','x','COD',?,'Chờ giao',?,1)", c, ng(0), ng(-2) + 'T08:00:00')
    n = goi(t, ['/noi-bo/toan-canh', dict(ky, ttu=ng(-13), tden=ng(-7))])[0]['nay']
    ok('tiền từ khách cũ không bao giờ hơn doanh số', (n['don'], n['tien'], n['don_dem'], n['don_cu'], n['tien_cu']) == (2, 440000, 2, 1, 220000), n)
    t.sql('DELETE FROM orders WHERE total=900000')

    # ---------- Đơn có trước lúc nối, giao xong sau ----------
    ok('đơn lên trước lúc nối mang dấu đơn cũ', t.sql("SELECT COUNT(*) FROM orders WHERE cu=1 AND status='Giao thành công'")[0][0] == 1)
    ok('Văn phòng: tiền giao từng ngày bằng số nộp Trung tâm', all(sum(r[2] for r in x['giao']) == ngay[ng(-i)]['tien_giao'] for i, x in enumerate(vp)) and sum(r[2] for x in vp for r in x['giao']) == 220000, [x['giao'] for x in vp])

    # ---------- Tổng khách ----------
    k = goi(t, ['/noi-bo/so-ngay', ky])[0]['nay']
    m = ql.get('khach', dem=1)[1]['tat_ca']
    ok('tổng khách nộp Trung tâm bằng màn Khách, khách trong kho để riêng', k['khach_tong'] == m and k['khach_kho'] > 0 and k['khach_tong'] + k['khach_kho'] == t.sql('SELECT COUNT(*) FROM customers')[0][0], (k, m))

    # ---------- Món chưa khớp mã ----------
    truoc = xem('bao_cao/san_pham')[1]
    don_gia(gia, '0916000004', 1, [mon('goi', 1, 100000), mon('la', 1, 300000)], total_discount=40000, shipping_fee=30000, cod=390000)  # tiền hàng 360.000: gội 90.000, món lạ 270.000
    don_gia(gia, '0916000005', 1, [mon('la', 2, 300000)], cod=600000, **khong)                     # toàn món lạ
    don_gia(gia, '0916000006', 0, [mon('goi', 1, 100000), mon('la', 1, 300000)], cod=400000, **khong)  # còn chờ xác nhận
    lay()
    x = xem('bao_cao/san_pham')[1]
    tien = lambda x: {r['ma']: r['tien'] for r in x['bang']}  # noqa: E731
    ok('món chưa khớp giữ tiền của nó ở dòng Chưa ghi mã', (tien(x)['goi'] - tien(truoc)['goi'], tien(x)['']) == (90000, 870000), tien(x))
    p, dt = x['tong']['nay'], xem('bao_cao/doanh_so')[1]['tong']['nay']['doanh_thu']
    ok('chia lại mà tổng không đổi một đồng', sum(tien(x).values()) == p['tien'] == truoc['tong']['nay']['tien'] + 960000 and p['tien'] + p['ship'] == dt, (p, dt))
    ok('biểu đồ cộng lại bằng ô Tiền hàng', sum(c[1] for d in x['ngay'] for c in d[1:]) == p['tien'] and len(x['sp']) <= 5, x['sp'])
    ok('kiểu mua cộng lại bằng số đơn', sum(r['so_don'] for r in x['kieu']) == p['so_don'] == 4, x['kieu'])
    pt = xem('bao_cao/tuy_chinh', ch=json.dumps(dict(dong='san_pham', so=['tien'])))[1]
    pm = {d['k']: d['so']['tien'] for d in pt['dong']}
    ok('Phân tích theo sản phẩm: món chưa khớp giữ tiền của nó, cộng phần phí giao chia theo món, tổng bằng Doanh số', pm[''] == tien(x)[''] + 22500 and sum(pm.values()) == dt, (pm, dt))
    mot = xem('bao_cao/mot_ma', ma='goi')[1]['ban']
    ok('trang một sản phẩm cùng số', mot['tien'] == tien(x)['goi'] == sum(d[2] for d in mot['ngay']), mot)
    t.sql("UPDATE don_dong SET gia=400000 WHERE order_id=(SELECT o.id FROM orders o JOIN customers c ON c.id=o.customer_id WHERE c.phone='0916000004')")
    x = xem('bao_cao/san_pham')[1]
    ok('món đã sửa trong CRM cho đủ tiền thì bản chờ khớp cũ không chen vào', tien(x)[''] == 600000 and sum(tien(x).values()) == p['tien'], tien(x))

    ok('sale không có quyền thì không xem được', s1.get('pos/ban')[0] == 403 and s1.get('bao_cao/san_pham')[0] == 403)
    gia.sv.shutdown()
