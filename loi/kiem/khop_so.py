"""Các màn phải ra cùng một số: Dashboard, Tổng quan, Doanh số, Nguồn bán, Nhân sự, Sản phẩm, Quảng cáo, màn Đơn hàng, số nộp Trung tâm, Hàng hoàn, Phân tích, Chăm khách.

Cùng một CSDL có đơn bán, đổi, hủy, hoàn, đơn không rõ người bán, đơn cũ từ tệp, đơn POS Cake trước lúc nối, lượt để lại số, món chưa khớp sản phẩm."""
import datetime as dt
import json
import os
import subprocess
import sys

from .pancake import Gia, don_gia, mon, noi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 60 * 24


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def _trung_tam(t, du_an, ky):
    ma = ("import sys,json; sys.path.insert(0, sys.argv[1]); from crm import core, du_an; from crm.nguon import pancake; "
          "print(json.dumps(du_an.luat().so_ngay(core.db(), sys.argv[2], sys.argv[3])['ngay']))")
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma, ROOT, ky['tu'], ky['den']], capture_output=True, text=True, encoding='utf-8',
                       env={**os.environ, 'CRM_DU_AN': du_an, 'CRM_DB': t.db_path, 'PYTHONUTF8': '1'})
    s = list(json.loads(r.stdout or '{}').values())
    t.ok('Trung tâm trả số', bool(s), r.stderr[-300:])
    return {i: sum(n[i] for n in s) for i in ('doanh_so', 'don_moi', 'don_hoan', 'tien_hoan')}


def _khop(t, ten, du_an, dung, phai_co_pos=False):
    """dung = số tính tay: so_don, doanh_thu, huy, hoan (chỉ đơn Bán), tien_bo (tiền hủy, hoàn, gồm cả đơn đổi), da_giao, mua_lai. Mọi đơn bỏ đều bỏ trong kỳ."""
    ok, ql, ky = t.ok, t.ql, dict(tu=ng(-6), den=ng(0))
    lay = lambda p, m=ql, **k: m.get(p, **{**ky, **k})  # noqa: E731
    cap, bo = (dung['doanh_thu'], dung['so_don']), dung['huy'] + dung['hoan']
    tb = round(cap[0] / cap[1])
    a, b = lay('dashboard')[1]['nay'], lay('bao_cao')[1]
    ok(f'{ten}: Tổng quan bằng Dashboard ở mọi số', a['tong'] == b['tong'], (a['tong'], b['tong']))
    a = a['tong']
    ok(f'{ten}: Dashboard đúng số tính tay', (a['doanh_thu'], a['so_don'], a['tb_don'], a['hoan_huy'], a['hoan_trong_ky'], a['tien_hoan'], a['da_giao'], a['doanh_thu_mua_lai'])
       == (*cap, tb, bo, bo, dung['tien_bo'], dung['da_giao'], dung['mua_lai']), (a, dung))
    for k in ('theo_sale', 'theo_nguon', 'theo_chien_dich', 'theo_ngay'):
        ok(f'{ten}: {k} cộng lại bằng doanh thu', sum(r['doanh_thu'] for r in b[k]) == cap[0], b[k])
    d = lay('bao_cao/doanh_so')[1]['tong']['nay']
    ok(f'{ten}: Doanh số', (d['doanh_thu'], d['so_don'], d['tb_don'], d['hoan_huy'], d['tien_hoan'], d['da_giao'], d['tien_lai']) == (*cap, tb, bo, dung['tien_bo'], dung['da_giao'], dung['mua_lai']), d)
    n = lay('bao_cao/nhan_su')[1]
    ok(f'{ten}: Nhân sự cả đội', (n['tong']['doanh_thu'], n['tong']['so_don'], n['tong']['tb_don']) == (*cap, tb), n['tong'])
    ok(f'{ten}: Nhân sự, các dòng và dòng Chưa rõ người bán cộng lại bằng tổng', all(sum(r[k] for r in n['ds']) + (n['quan_ly'] or {}).get(k, 0) + n['chua_ro'][k] == n['tong'][k] for k in ('doanh_thu', 'so_don')), n['chua_ro'])
    ok(f'{ten}: khách chốt ở Nhân sự bằng Dashboard', sum(r['chot'] for r in n['ds']) + (n['quan_ly'] or {}).get('chot', 0) == sum(r['chot'] for r in b['theo_sale'] if r['id']), [(r['name'], r['chot']) for r in n['ds']])
    s = lay('bao_cao/san_pham')[1]['tong']['nay']
    ok(f'{ten}: Sản phẩm, tiền hàng cộng phí giao', (s['tien'] + s['ship'], s['so_don']) == cap, s)
    x = lay('don')[1]
    ok(f'{ten}: màn Đơn hàng, cặp số đơn và tiền', (x['tinh']['doanh_thu'], x['tinh']['so_don'], x['tinh']['huy'], x['tinh']['hoan']) == (*cap, dung['huy'], dung['hoan']), x['tinh'])
    tt = [lay('don', status=i)[1]['tinh'] for i in x['dem']]
    ok(f'{ten}: màn Đơn hàng, các tab trạng thái cộng lại', all(sum(r[k] for r in tt) == x['tinh'][k] for k in x['tinh']), tt)
    c = _trung_tam(t, du_an, ky)
    ok(f'{ten}: Trung tâm', (c['doanh_so'], c['don_moi'], c['don_hoan'], c['tien_hoan']) == (*cap, bo, dung['tien_bo']), c)
    st, p = lay('pos/ban')
    if st == 200:
        ok(f'{ten}: Nguồn bán', tuple(p['tong'][k] for k in ('tien', 'so_don', 'huy', 'hoan', 'giao_tien')) == (*cap, dung['huy'], dung['hoan'], dung['da_giao']), p['tong'])
    ok(f'{ten}: có màn Nguồn bán để so', st == 200 or not phai_co_pos, st)
    for dong in ('nguoi_ban', 'san_pham', 'nguon'):
        st, r = lay('bao_cao/tuy_chinh', ch=json.dumps(dict(dong=dong, so=['tien', 'so_don', 'gt_don', 'huy', 'hoan', 'giao_tien'])))
        if st == 200:  # chỉ dự án có kết nối
            g = r['tong']
            ok(f'{ten}: Phân tích theo {dong}', (g['tien'], g['so_don'], round(g['gt_don']), g['huy'], g['hoan'], g['giao_tien']) == (*cap, tb, dung['huy'], dung['hoan'], dung['da_giao']), g)
            ok(f'{ten}: Phân tích theo {dong}, các dòng cộng lại', sum(i['so']['tien'] for i in r['dong']) == cap[0], r['dong'])
    ok(f'{ten}: có màn Phân tích để so', st == 200 or not phai_co_pos, st)
    st, r = lay('bao_cao/khach_vang')
    if st == 200:
        ok(f'{ten}: Chăm khách', (r['nay']['so_don'], r['nay']['gt_don']) == (cap[1], tb), r['nay'])
    st, q = lay('mkt/hieu_qua')
    if st == 200:  # dự án có phần quảng cáo riêng thì không có màn này
        ok(f'{ten}: Quảng cáo, ba phần cộng lại', tuple(sum(q[i][k] for i in ('tong', 'tong_chua', 'khac')) for k in ('doanh_thu', 'don')) == cap, q['khac'])
        return q
    return None


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    a, b, c, d, e = (t.khach(phone=f'091400000{i}') for i in range(5))

    def don(kh, tien, ngay, tt='Chờ giao', nv=t.id1, loai='Bán', goc=None, xong=None, cu=0, dong=True):
        gio = ng(ngay) + 'T08:00:00'
        t.sql("""INSERT INTO orders(customer_id,user_id,loai,goc_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,closed_at,delivered,cu)
            VALUES(?,?,?,?,1,'x',?,?,'A','0900000000','x','COD',?,?,?,?,?,?)""", kh, nv, loai, goc, tien, tien, ng(3), tt, gio, '' if xong is None else ng(xong) + 'T07:00:00',
              ng(xong) if tt == 'Giao thành công' else '', cu)
        i = t.sql('SELECT MAX(id) FROM orders')[0][0]
        if dong:
            t.sql("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,'goi',1,?)", i, tien)
        return i
    t.sql("UPDATE san_pham SET gia_von=60000 WHERE ma='goi'")
    don(a, 500000, -3, 'Giao thành công', xong=-1)
    don(a, 300000, -2)                                                  # mua lại
    don(a, 50000, -2, loai='Đổi')                                       # chỉ góp tiền
    don(b, 200000, -2, 'Hủy đơn', xong=-1)
    goc = don(c, 250000, -3, 'Hoàn hàng', xong=-1)
    don(c, 70000, -1, loai='Đổi', goc=goc)                              # khách chỉ còn đơn đổi: chưa chốt
    don(d, 40000, -2, 'Hoàn hàng', loai='Đổi', xong=-1)                 # đơn đổi bị hoàn: chỉ góp vào tiền hoàn
    don(d, 150000, -1, nv=None)                                         # không rõ người bán
    don(e, 900000, -2, 'Giao thành công', xong=-1, cu=1, dong=False)    # đơn cũ nạp từ tệp
    dung = dict(so_don=3, doanh_thu=1070000, huy=1, hoan=1, tien_bo=490000, da_giao=500000, mua_lai=300000)
    q = _khop(t, 'chưa có đơn POS', os.environ['CRM_DU_AN'], dung)
    n = ql.get('bao_cao/nhan_su', tu=ng(-6), den=ng(0))[1]
    ok('dòng Chưa rõ người bán', (n['chua_ro']['so_don'], n['chua_ro']['doanh_thu']) == (1, 150000), n['chua_ro'])
    dau = n['thang']['ds'][0] + '-01'
    ok('Nhân sự, sáu tháng cộng lại bằng Dashboard', sum(sum(r['so']) for r in n['thang']['nguoi']) == ql.get('dashboard', tu=dau, den=ng(0))[1]['nay']['tong']['doanh_thu'], n['thang'])
    ok('khách chỉ còn đơn đổi thì chưa chốt, tiền đổi vẫn tính', next((r['nhan'], r['chot'], r['dt_nhan']) for r in n['ds'] if r['id'] == t.id1) == (5, 2, 1070000), n['ds'])
    x = ql.get('don', tu=ng(-6), den=ng(0))[1]
    ok('màn Đơn nêu riêng đơn đổi, đơn cũ', (x['tong'], x['tinh']['doi'], x['tinh']['cu'], x['tinh']['tien_cu']) == (9, 2, 1, 900000), x['tinh'])
    if q:
        k = q['khac']
        ok('đủ giá vốn thì có lãi', (k['loi_nhuan'], k['don_thieu'], k['lai_gop_du']) == (1070000 - 5 * 60000, 0, 1070000 - 5 * 60000), k)
    t.ghi(c, 'Đã nói chuyện')
    s1.post('khach/luu', id=c, concern='Giá cao')
    h = ql.get('bao_cao/hoi_thoai', tu=ng(-6), den=ng(0))[1]['ly_do']
    ok('Hội thoại: khách chỉ còn đơn đổi thì chưa mua', h == [dict(ten='Giá cao', khach=1, chot=0)], h)

    # Kỳ trước cắt cùng thời điểm ở mọi màn
    if not ng(-6).endswith('-01'):
        x1, x2 = don(b, 110000, -10, 'Giao thành công', xong=-9), don(b, 130000, -10, 'Giao thành công', xong=0)
        ky = dict(tu=ng(-6), den=ng(0))
        so = [ql.get('dashboard', **ky)[1]['truoc']['tong'], ql.get('bao_cao', **ky, so_sanh=1)[1]['truoc']['tong'], ql.get('bao_cao/doanh_so', **ky)[1]['tong']['truoc']]
        so = [(r['doanh_thu'], r['da_giao']) for r in so]
        st, p = ql.get('pos/ban', **ky)
        so += [(p['tong']['truoc_tien'], p['tong']['truoc_giao_tien'])] if st == 200 else []
        ok('đã giao của kỳ trước cắt cùng thời điểm', set(so) == {(240000, 110000)}, so)
        t.sql('DELETE FROM don_dong WHERE order_id IN(?,?)', x1, x2)
        t.sql('DELETE FROM orders WHERE id IN(?,?)', x1, x2)
    x1 = don(b, 120000, -1, 'Giao thành công', xong=0)
    t.sql('UPDATE orders SET created=? WHERE id=?', ng(-1) + 'T00:00:00', x1)
    m = ql.get('dashboard', tu=ng(0), den=ng(0))[1]
    ok('hôm nay so hôm qua tới cùng giờ: đơn hôm nay mới giao thì hôm qua chưa giao', (m['truoc']['tong']['da_giao'], m['mot']['cung_gio']['da_giao']) == (0, 0) and m['mot']['cung_gio']['doanh_thu'] >= 120000, m['mot']['cung_gio'])
    t.sql('DELETE FROM don_dong WHERE order_id=?', x1)
    t.sql('DELETE FROM orders WHERE id=?', x1)

    # Người chỉ xem phần mình: không có dòng chưa rõ, không có tổng đội
    vt = next(v for v in ql.get('vai_tro')[1]['ds'] if v['id'] == 'sale')
    ql.post('vai_tro/luu', id='sale', ten=vt['ten'], mo_ta=vt['mo_ta'], quyen=[*vt['quyen'], 'bc_nhan_su'])
    r = s1.get('bao_cao/nhan_su', tu=ng(-6), den=ng(0))[1]
    ok('sale không thấy dòng chưa rõ người bán', r['nay']['doanh_thu'] == 920000 and not {'chua_ro', 'tong', 'ds'} & set(r), list(r))

    # ---------- Có đơn POS Cake trước lúc nối ----------
    gia, khong = Gia(), dict(total_discount=0, shipping_fee=0)
    don_gia(gia, '0915000001', 3, tao=-1 * N)                                                        # 220.000, vào CRM trước
    don_gia(gia, '0915000002', 6, tao=-2 * N, items=[], total_price=0, cod=0, **khong)               # chỉ để lại số
    don_gia(gia, '0915000003', 5, tao=-2 * N)                                                        # hoàn 220.000
    don_gia(gia, '0915000004', 5, tao=-2 * N)                                                        # hoàn 220.000, sẽ là đơn đổi
    don_gia(gia, '0915000005', 6, tao=-2 * N)                                                        # hủy 220.000
    don_gia(gia, '0915000006', 3, [mon('goi', 1, 100000), mon('la', 1, 200000)], tao=-2 * N, **khong)  # món "la" chưa khớp, 300.000
    nhap = dict(items=[], total_price=0, cod=0, **khong)
    don_gia(gia, '0915000006', 0, tao=-4 * N, **nhap)                                                # đơn nháp rồi mới mua thật: đơn thật vẫn là đơn đầu
    don_gia(gia, '0915000007', 0, tao=-2 * N, **nhap)                                                # đơn nháp, chưa mua gì
    lay = noi(t, gia)
    don_gia(gia, '0915000008', 0, **nhap)                                                            # đơn nháp sau lúc nối
    don_gia(gia, '0915000001', 3, tao=-3 * N)                                                        # đơn đầu thật của khách, vào CRM sau
    lay()
    doi = t.sql("SELECT o.id FROM orders o JOIN customers c ON c.id=o.customer_id WHERE c.phone='0915000004'")[0][0]
    t.sql("UPDATE orders SET loai='Đổi' WHERE id=?", doi)
    t.sql("UPDATE orders SET closed_at=? WHERE nguon='pancake' AND status IN('Hủy đơn','Hoàn hàng')", ng(-1) + 'T07:00:00')
    dung = dict(so_don=6, doanh_thu=1070000 + 220000 * 2 + 300000, huy=2, hoan=2, tien_bo=490000 + 660000, da_giao=500000 + 220000 * 2 + 300000, mua_lai=300000 + 220000)
    q = _khop(t, 'có đơn POS', os.path.join(t.tmp.name, 'du_an', t.kb['ma']), dung, True)
    lai = {n: ql.get('dashboard', tu=ng(n), den=ng(n))[1]['nay']['tong']['doanh_thu_mua_lai'] for n in (-3, -1)}
    ok('mua lại theo ngày lên đơn, không theo thứ tự vào CRM', lai == {-3: 0, -1: 220000}, lai)
    if q:
        k = q['khac']
        ok('món chưa khớp: báo số đơn thiếu giá vốn, không coi là lãi', (k['loi_nhuan'], k['hoa_von'], k['don_thieu'], k['tien_thieu']) == (None, None, 1, 300000) and len(k['thieu_gia_von']) == 1, k)
        # 5 đơn CRM mỗi đơn 1 gội, 2 đơn POS mỗi đơn 2 gội
        ok('lãi gộp chỉ của các đơn đủ giá vốn', k['lai_gop_du'] == 1070000 + 440000 - 9 * 60000, k)
        t.sql("UPDATE san_pham SET gia_von=NULL")
        k = ql.get('mkt/hieu_qua', tu=ng(-6), den=ng(0))[1]['khac']
        ok('chưa khai giá vốn nào: mọi đơn đều thiếu', (k['loi_nhuan'], k['tien_thieu'], k['lai_gop_du']) == (None, dung['doanh_thu'], 0), k)

    # Đơn nháp 0đ: các màn trên đã phải ra đúng số không có nó; ở đây kiểm nó vẫn còn chỗ để người ta gọi
    kh = lambda duoi: t.sql('SELECT id FROM customers WHERE phone=?', '091500000' + duoi)[0][0]
    x = ql.get('don', loc='de_so', status='Chờ giao')[1]
    ok('đơn nháp nằm ở tab Để lại số cho sale thấy', {kh('6'), kh('7'), kh('8')} <= {o['customer_id'] for o in x['ds']}, x['tong'])
    r = ql.get('khach/xem', id=kh('7'))[1]['goi_y']
    ok('khách chỉ có đơn nháp: gợi ý gọi ngay', r['nhom'] == 'de_so' and r['vi'] == ['Để lại số 2 ngày trước'], r)
    ok('khách có đơn nháp rồi mua: không bị coi là đang có đơn chờ gửi', ql.get('khach/xem', id=kh('6'))[1]['goi_y']['nhom'] not in ('can_than', 'de_so'))
    st, r = ql.get('bao_cao/tuy_chinh', tu=ng(-6), den=ng(0), ch=json.dumps(dict(dong='nguon', so=['tao', 'de_so', 'cho', 'trung'])))
    if st == 200:
        ok('Phân tích: đơn nháp là lượt để lại số, không phải đơn lên hay đơn chờ gửi', (r['tong']['tao'], r['tong']['de_so']) == (10, 4), r['tong'])
    don_ = [o for o in x['ds'] if o['customer_id'] == kh('7')][0]
    ok('hộp xem đơn nháp: chưa từng đặt', ql.get('don/xem', id=don_['id'])[1]['lich_mua']['tong'] == 0)
    nhap.update(items=[mon('goi', 1, 100000)], total_price=100000, cod=100000)
    truoc = ql.get('dashboard', tu=ng(-6), den=ng(0))[1]['nay']['tong']
    don_gia(gia, '0915000009', 0, **nhap)
    lay()
    sau = ql.get('dashboard', tu=ng(-6), den=ng(0))[1]['nay']['tong']
    ok('đơn Mới đã có món thì là đơn', (sau['so_don'] - truoc['so_don'], sau['doanh_thu'] - truoc['doanh_thu']) == (1, 100000), (truoc['so_don'], sau['so_don']))

    # Hàng hoàn: chỉ các đơn ở POS Cake, số đơn không đếm đơn đổi, tiền gồm cả đơn đổi
    r, s = ql.get('pos/hoan/bao_cao', tu=ng(-6), den=ng(0))[1], ql.get('pos/hoan', tab='da', tu=ng(-6), den=ng(0))[1]
    ok('Hàng hoàn: báo cáo', (r['tong']['don'], r['tong']['hoan'], r['tong']['tien'], r['doi']) == (4, 1, 440000, dict(so=1, tien=220000)), (r['tong'], r['doi']))
    ok('Hàng hoàn: các bảng cộng lại bằng tổng', all((sum(e['hoan'] for e in r[k]), sum(e['tien'] for e in r[k])) == (1, 440000) for k in ('ly_do', 'cua_hang', 'van_chuyen', 'tinh', 'nhan_vien')), r['ly_do'])
    ok('Hàng hoàn: màn danh sách cùng số', (s['so']['hoan'], s['so']['hoan_doi'], s['so']['xong'], s['so']['hoan_tien'], s['tong']) == (1, 1, 3, 440000, 2), s['so'])
    gia.sv.shutdown()
