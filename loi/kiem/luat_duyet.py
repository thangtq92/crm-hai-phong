"""Các luật tính chủ dự án duyệt ngày 02/01/2027, phía dự án: một luật thì mọi màn ra cùng một số.

YC-205 tỷ lệ hoàn, hủy trên đơn tạo trong kỳ. YC-210 số của nhân viên theo người bán đơn. YC-212 Đã gửi thì đóng việc nhắc mua lại. YC-214 thiếu món thì lãi để trống.
YC-215 khách trong kho đã có đơn vào Khách mới, Tổng khách. YC-216 khách đã mua gồm sổ đơn cũ.
YC-218 doanh số camp theo UTM trên đơn rồi mới tới hồ sơ khách."""
import json
import os

from .toan_canh import goi


def kiem(t):
    ng = lambda n: t.sql("SELECT date('now','localtime',?)", f'{n:+d} day')[0][0]  # noqa: E731
    tao(t, ng)
    tin_sang(t, ng)
    nguoi_ban(t, ng)
    chua_thu(t, ng)
    thieu_lai(t, ng)
    khach_kho(t, ng)
    camp(t, ng)
    da_gui(t, ng)
    chu_man(t)


def chu_man(t):
    """Chữ trên màn đúng với cách tính: số về trong kỳ thì nói về trong kỳ, thiếu món thì không đổ cho giá vốn."""
    js = lambda ten: open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', ten + '.js'), encoding='utf-8').read()  # noqa: E731
    t.ok('YC-205: ô đếm theo ngày hủy, hoàn ở Dashboard, Báo cáo đều ghi về trong ngày, trong kỳ', "'Hoàn, hủy về trong ngày' : 'Hoàn, hủy về trong kỳ'" in js('dashboard') and "'Hoàn, hủy về trong kỳ'" in js('bc-tong-quan') and "'Hủy, hoàn về trong kỳ'" in js('bc-doanh-so'))
    t.ok('YC-210: màn Đơn hàng nói số đơn bạn bán nay do người khác phụ trách', 'đơn bạn bán nay do người khác phụ trách' in js('don') and 'Tiền các đơn đang hiện' in js('don'))
    t.ok('YC-214: bảng Quảng cáo và tệp tải của Phân tích không ghi Thiếu giá vốn khi thiếu món', not any('Thiếu giá vốn' in js(m) for m in ('mkt-quang-cao', 'bc-tuy-chinh')))
    t.ok('YC-218: bảng Quảng cáo nói khách theo hồ sơ, đơn theo UTM', all(c in js('mkt-quang-cao') for c in ("'theo hồ sơ'", "'theo UTM'", 'UTM trên đơn, hoặc chiến dịch ở hồ sơ khách')))


def dat_don(t, kh, tien, ngay, tt='Chờ giao', xong=None, nv=0, **k):
    """Một đơn viết thẳng vào kho thử, qua dấu của sổ nên các màn đọc được ngay."""
    o = dict(customer_id=kh, user_id=nv or t.id1, loai='Bán', so_luong=1, hang='x', subtotal=tien, total=tien, receiver='A', phone='0900000000', address='x', pay='COD', eta=ngay, status=tt,
             created=ngay + 'T08:00:00', closed_at='' if xong is None else xong + 'T07:00:00', delivered=xong if tt == 'Giao thành công' else '', cu=0) | k
    t.sql(f"INSERT INTO orders({','.join(o)}) VALUES({','.join('?' * len(o))})", *o.values())
    return t.sql('SELECT MAX(id) FROM orders')[0][0]


def tao(t, ng):
    """YC-205."""
    ok, ql, a, b = t.ok, t.ql, t.khach(), t.khach()
    ky = dict(tu=ng(-6), den=ng(0))
    dat_don(t, a, 500000, ng(-3), 'Giao thành công', ng(-1))
    dat_don(t, a, 300000, ng(-2))
    dat_don(t, b, 200000, ng(-2), 'Hủy đơn', ng(-1))
    dat_don(t, b, 110000, ng(-20), 'Hoàn hàng', ng(-1))   # lên từ kỳ trước, hoàn trong kỳ này: không thuộc lô đơn này
    dat_don(t, b, 120000, ng(-21), 'Hoàn hàng', ng(-2))
    dat_don(t, b, 50000, ng(-2), 'Hoàn hàng', ng(-1), loai='Đổi')
    nay = goi(t, ['/noi-bo/toan-canh', dict(ky, ttu=ng(-13), tden=ng(-7))])[0]['nay']
    bang, tong = ql.get('dashboard', **ky)[1]['nay']['tong'], ql.get('bao_cao', **ky)[1]['tong']
    don, tra = ql.get('don', **ky)[1]['tinh'], ql.get('bao_cao/doanh_so', **ky)[1]['tra']
    so = dict(tong_quan=(nay['hoan'] + nay['huy'], nay['don']), dashboard=(bang['hoan_huy'], bang['so_don']), bao_cao=(tong['hoan_huy'], tong['so_don']),
              don=(don['huy'] + don['hoan'], don['so_don']), doanh_so=(sum(r['hoan_huy'] for r in tra), sum(r['so_don'] for r in tra)))
    ok('YC-205: Tổng quan, Dashboard, Báo cáo, Đơn hàng, Doanh số cùng ra 1 đơn hủy trên 3 đơn lên trong kỳ', set(so.values()) == {(1, 2)}, so)
    ok('YC-205: tách hủy và hoàn đúng, tiền hoàn vẫn theo ngày hoàn', (nay['huy'], nay['hoan'], nay['tien_huy'], nay['tien_hoan']) == (1, 0, 200000, 280000), nay)


def tin_sang(t, ng):
    """YC-205: số Trung tâm gom để nhắn tin sáng bằng ô Hoàn, hủy ở Tổng quan của đúng ngày đó."""
    c, n = t.khach(), ng(-5)  # Msmile: trước mốc nối nơi bán thì doanh số lấy từ bảng cũ, không có số hoàn
    for i in range(10):
        dat_don(t, c, 100000, n, *(('Hoàn hàng', n) if i < 2 else ()))
    for _ in range(3):
        dat_don(t, c, 70000, ng(-20), 'Hoàn hàng', n)  # lên từ kỳ trước, về đúng ngày này
    bang = t.ql.get('dashboard', tu=n, den=n)[1]['nay']['tong']  # đọc qua máy chủ trước: goi() là tiến trình khác, nó tính sổ hộ thì máy chủ thử không biết
    nop = goi(t, ['/noi-bo/so-ngay', dict(tu=n, den=n)])[0]['ngay'][n]
    nay = goi(t, ['/noi-bo/toan-canh', dict(tu=n, den=n, ttu=ng(-6), tden=ng(-6))])[0]['nay']
    t.ok('YC-205: ngày có 10 đơn lên, 2 đơn hoàn, thêm 3 đơn cũ về: tin sáng, Tổng quan, Dashboard cùng ra 2', (nop['don_hoan'], nay['hoan'] + nay['huy'], bang['hoan_huy']) == (2, 2, 2), (nop, nay['hoan'], nay['huy'], bang['hoan_huy']))
    t.ok('YC-205: số về trong ngày vẫn là 5 đơn, tiền đủ 5 đơn', bang['hoan_trong_ky'] == 5 and nop['tien_hoan'] == bang['tien_hoan'] == 410000, (bang, nop))


def chua_thu(t, ng):
    """YC-210: nút Cần thu bằng Dashboard; danh sách chỉ có đơn được xem và nói rõ phần chênh. Tìm chữ thì tiền cộng đúng đơn đang hiện."""
    ok, s1, s2, c = t.ok, t.s1, t.s2, t.khach(phone='0955500210')
    o = dat_don(t, c, 650000, ng(-3), 'Giao thành công', ng(-2))
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', t.id2, c)
    for m, ten, i, mo in ((s1, 'người bán', t.id1, False), (s2, 'người nhận khách', t.id2, True)):
        ca, d = m.get('dashboard')[1]['can'], m.get('don', loc='chua_thu', moi=100)[1]
        n = d.get('chua_thu_ban') or {}
        ok(f'YC-210: {ten}: Dashboard, nút Cần thu cùng số đơn, cùng tiền', (ca['chua_thu'], ca['tien_chua_thu']) == (d['can_lam']['chua_thu'], d['can_lam']['tien_chua_thu']) == (n.get('so'), n.get('tien')) == (d['chua_thu'], d['tien_chua_thu']), (ca, d['can_lam'], n))
        ok(f'YC-210: {ten}: số dòng danh sách cộng trừ phần ghi chú ra đúng số trên nút', bool(n) and d['tong'] - n['nguoi_khac'] + n['khac'] == n['so'] and n['khac' if i == t.id1 else 'nguoi_khac'] >= 1, (d['tong'], n))
        ok(f'YC-210: {ten}: ghi chú chỉ có số đếm, danh sách không mở thêm đơn', all(isinstance(v, int) for v in n.values()) and (o in [r['id'] for r in d['ds']]) is mo and m.get('don/xem', id=o)[0] == (200 if mo else 404), n)
    q = t.ql.get('don', loc='chua_thu')[1]
    ok('YC-210: quản lý xem cả đội thì nút bằng đúng danh sách, không cần ghi chú', q['can_lam']['chua_thu'] == q['tong'] == t.ql.get('dashboard')[1]['can']['chua_thu'] and 'chua_thu_ban' not in q, q['can_lam'])
    for m, tien in ((s1, 0), (s2, 650000)):
        d = m.get('don', q='0955500210')[1]
        ok('YC-210: đang tìm thì Doanh thu cộng đúng đơn đang hiện, báo cách tính cho màn đổi chú thích', d['tinh']['doanh_thu'] == sum(r['total'] for r in d['ds']) == tien and d.get('tinh_theo') == 'ds' and 'chua_thu_ban' not in d, (d['tinh'], d.get('tinh_theo')))
    ok('YC-210: không tìm thì Doanh thu theo người bán', s1.get('don')[1].get('tinh_theo') == 'ban')
    # Báo cáo nợ hàng đứng cạnh bảng nên phải khớp bảng, không theo người bán
    o = dat_don(t, c, 330000, ng(0))
    t.sql('INSERT INTO don_xl(order_id,no_hang) VALUES(?,1) ON CONFLICT(order_id) DO UPDATE SET no_hang=1', o)
    for m, ten in ((s1, 'người bán'), (s2, 'người nhận khách'), (t.ql, 'quản lý')):
        b, d = m.get('don/no_hang')[1], m.get('don', no=1, moi=100)[1]
        ok(f'Nợ hàng: {ten}: số đơn, doanh số bằng bảng đang hiện', (b['don'], b['doanh_so']) == (d['tong'], sum(r['total'] for r in d['ds'])) and (o in [r['id'] for r in d['ds']]) is (m is not s1), (b['don'], b['doanh_so'], d['tong']))


def nguoi_ban(t, ng):
    """YC-210: khách đổi người phụ trách thì số của người đã bán đơn không đổi."""
    ok, ql, s1, s2, c = t.ok, t.ql, t.s1, t.s2, t.khach()
    ky = dict(tu=ng(-6), den=ng(0))

    def so(m, i):
        """Số của một nhân viên ở từng màn: tiền bán, số đơn và tiền chưa thu, số món 14 ngày."""
        d, r = m.get('dashboard', **ky)[1], m.get('bao_cao/doanh_so', **ky)[1]
        don = m.get('don', hinh=1, **ky)[1]
        sp = m.get('san_pham', hinh=1)[1]['hinh']
        cua = next((n for n in ql.get('bao_cao/nhan_su', **ky)[1]['ds'] if n['id'] == i), dict(doanh_thu=0))
        return dict(tien={k: v for k, v in dict(dashboard=d['nay']['tong']['doanh_thu'], doanh_so=r['tong']['nay']['doanh_thu'], don=don['tinh']['doanh_thu'], cot_don=sum(n['tien'] for n in don['hinh']['ngay']), nhan_su=cua['doanh_thu']).items()},
                    chua_thu=dict(dashboard=(d['can']['chua_thu'], d['can']['tien_chua_thu']), doanh_so=(r['no']['so'], r['no']['tien'])),
                    mon=dict(san_pham=sp['tong'], bao_cao=ql.get('bao_cao/san_pham', owner=i, tu=ng(-13), den=ng(0))[1]['tong']['nay']['mon']))
    truoc = so(s1, t.id1), so(s2, t.id2)
    o = dat_don(t, c, 400000, ng(-1), 'Giao thành công', ng(0))
    t.sql("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,'goi',3,0)", o)
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', t.id2, c)
    a, b = so(s1, t.id1), so(s2, t.id2)
    them = lambda m, cu, nhom: {k: m[nhom][k] - cu[nhom][k] for k in m[nhom]}  # noqa: E731
    ok('YC-210: tiền bán của người bán ra một số ở Dashboard, Doanh số, Đơn hàng, Nhân sự', set(them(a, truoc[0], 'tien').values()) == {400000} and set(them(b, truoc[1], 'tien').values()) == {0}, (a['tien'], b['tien']))
    ok('YC-210: đơn chưa thu ở Dashboard bằng báo cáo Doanh số, theo người bán', len(set(a['chua_thu'].values())) == len(set(b['chua_thu'].values())) == 1 and a['chua_thu']['dashboard'][0] == truoc[0]['chua_thu']['dashboard'][0] + 1
       and b['chua_thu'] == truoc[1]['chua_thu'], (a['chua_thu'], b['chua_thu']))
    ok('YC-210: biểu đồ Sản phẩm bằng báo cáo Sản phẩm, theo người bán', len(set(a['mon'].values())) == 1 and them(a, truoc[0], 'mon')['san_pham'] == 3 and b['mon'] == truoc[1]['mon'], (a['mon'], b['mon']))
    ds = s1.get('don', **ky)[1]['ds']
    ok('YC-210: quyền xem không đổi, người bán cũ không thấy đơn của khách đã chuyển', o not in [d['id'] for d in ds] and s1.get('don/xem', id=o)[0] in (403, 404) and o in [d['id'] for d in s2.get('don', **ky)[1]['ds']], ds)


def da_gui(t, ng):
    """YC-212: bấm Đã gửi ở Chăm sau mua thì khách đó thôi hiện ở Việc hôm nay; việc khác của khách giữ nguyên."""
    ok, ql, s1 = t.ok, t.ql, t.s1
    q = ql.get('quy_trinh')[1]
    n = ql.get('sau_mua')[1]['mac_dinh'] or 45
    ql.post('quy_trinh/luu', **{k: q[k] for k in ('phien', 'dinh_ky', 'hoi_lai')}, mua_lai=n, chon=True,
            **{b: [dict(n=m['n'], ten=m['ten'], loi=m['loi'], cu=m['n']) for m in q[b]] for b in ('follow', 'cskh')})
    for _ in range(40):  # một phần khách để riêng làm nhóm so sánh, không bao giờ vào danh sách
        c = t.khach()
        st, d = t.don(c)
        t.giao(d['id'])
        t.sql('UPDATE orders SET created=?,delivered=? WHERE customer_id=?', ng(-n - 1) + ' 08:00:00', ng(-n - 1) + ' 09:00:00', c)
        t.sql('UPDATE activities SET created=? WHERE customer_id=?', ng(-20) + ' 08:00:00', c)
        t.sql('UPDATE customers SET runout=? WHERE id=?', ng(4), c)
        if c in [r['id'] for r in s1.get('sau_mua', moi_trang=100)[1]['ds']]:
            break
    t.sql("DELETE FROM tasks WHERE customer_id=?", c)
    viec = lambda kind, ten, han, **k: t.sql(f"INSERT INTO tasks(customer_id,owner_id,kind,milestone,title,due,gio,created) VALUES(?,?,?,?,?,?,?,?)", c, t.id1, kind, k.get('moc'), ten, han, k.get('gio', ''), ng(-46))  # noqa: E731,F541
    viec('cskh', 'Mời mua lại', ng(-1), moc=n)
    viec('khac', 'Hỏi cỡ áo cho con', ng(0))
    viec('goi', 'Gọi theo hẹn', ng(0), gio='23:50')
    nhac = lambda m=s1: [v['title'] for k in ('qua_han', 'hom_nay') for v in m.get('viec/hom_nay')[1][k] if v['customer_id'] == c]  # noqa: E731
    ok('YC-212: trước khi bấm, khách hiện ở cả hai nơi', 'Mời mua lại' in nhac(), nhac())
    # Việc mời mua đang giao cho người khác, còn một mốc chăm thường và một lần mời cũ cùng tới hạn
    t.sql("UPDATE tasks SET owner_id=? WHERE customer_id=? AND title='Mời mua lại'", t.id2, c)
    viec('cskh', 'Mốc trước', ng(-16), moc=next(m['n'] for m in q['cskh'] if m['n'] and m['n'] != n))
    viec('cskh', 'Mời mua lại lần trước', ng(-5), moc=n)
    st, d = s1.post('sau_mua/gui', id=c)
    tt = {r[0]: r[1:] for r in t.sql('SELECT title,status,owner_id FROM tasks WHERE customer_id=?', c)}
    ok('YC-212: bấm Đã gửi thì việc mời mua lại của khách đó đóng theo, việc khác và việc hẹn giờ còn nguyên', st == 200 and sorted(nhac()) == ['Gọi theo hẹn', 'Hỏi cỡ áo cho con', 'Mốc trước'], (st, d, nhac()))
    ok('YC-212: lần mời mới nhất tính là xong một lần, lần mời dồn lại là gộp, mốc chăm khác còn chờ', [tt[k][0] for k in ('Mời mua lại', 'Mời mua lại lần trước', 'Mốc trước')] == ['xong', 'huy', 'cho'], tt)
    ok('YC-212: việc đã quá hạn thì phần trễ ở lại người đang giữ việc, không chuyển sang người bấm hộ', tt['Mời mua lại'] == ('xong', t.id2), tt)
    ok('YC-212: bấm lần nữa không đóng thêm, không tính thêm tin', s1.post('sau_mua/gui', id=c)[0] == 409 and t.sql('SELECT COUNT(*) FROM sm_tin WHERE customer_id=?', c)[0][0] == 1)
    t.sql('DELETE FROM sm_tin WHERE customer_id=?', c)
    t.sql("UPDATE tasks SET status='cho',done_at=NULL,due=?,owner_id=? WHERE customer_id=? AND title='Mời mua lại'", ng(0), t.id2, c)
    st, d = s1.post('sau_mua/gui', id=c)
    ok('YC-212: việc đúng hạn thì ghi cho người bấm Đã gửi', st == 200 and t.sql("SELECT status,owner_id FROM tasks WHERE customer_id=? AND title='Mời mua lại'", c)[0][:2] == ('xong', t.id1), (st, d))


def thieu_lai(t, ng):
    """YC-214: đơn thiếu món hoặc món chưa nối mã thì lãi để trống và nói thiếu mấy đơn, ở Phân tích cũng như Lãi từng đơn, Quảng cáo."""
    ok, ql, c = t.ok, t.ql, t.khach()
    if ql.get('bao_cao/tuy_chinh/khai')[0] == 404:
        return  # dự án không nối nơi bán thì không có màn Phân tích
    t.sql('UPDATE san_pham SET gia_von=NULL WHERE gia_von=0')
    t.sql('UPDATE san_pham SET gia_von=COALESCE(gia_von,10000)')
    n = -200  # kỳ riêng, không dính đơn của các luật khác
    ky = dict(tu=ng(n - 3), den=ng(n))
    xem = lambda dong='': ql.get('bao_cao/tuy_chinh', **ky, ch=json.dumps(dict(dong=dong or 'ngay', so=['tien', 'von', 'lai', 'tl_lai', 'tran_qc'])))[1]  # noqa: E731
    mot = lambda ngay, sl: dat_don(t, c, 500000, ng(ngay), 'Giao thành công', ng(ngay), so_luong=sl)  # noqa: E731
    dong = lambda o, sl: t.sql("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,(SELECT MIN(ma) FROM san_pham),?,250000)", o, sl)  # noqa: E731
    dong(mot(n, 2), 2)
    r = xem()
    ok('YC-214: đơn đủ món, đủ giá vốn thì có lãi', r['tong']['lai'] is not None and r.get('don_thieu', 0) == 0, r)
    dong(mot(n - 1, 3), 2)  # một món chưa nối mã: chỉ nằm trong số món của đơn
    mot(n - 2, 1)           # không có dòng hàng nào
    r = xem()
    lai = {d['k']: d['so']['lai'] for d in r['dong']}
    ok('YC-214: tổng để trống lãi, nói thiếu 2 đơn, dòng đủ số vẫn ra lãi', [r['tong'][k] for k in ('von', 'lai', 'tl_lai', 'tran_qc')] == [None] * 4 and r.get('don_thieu') == 2 and any('2 đơn thiếu món' in c for c in r['luu_y'])
       and lai[ng(n)] is not None and lai[ng(n - 1)] is None and lai[ng(n - 2)] is None, r)
    d = ql.get('lai/don', **ky)[1]
    ok('YC-214: Lãi từng đơn và Phân tích đếm cùng số đơn thiếu giá vốn', d['thieu']['khoan']['gia_von'] == r.get('don_thieu') == 2, d)


def khach_kho(t, ng):
    """YC-215, YC-216: khách trong kho đã có đơn là khách mới và nằm trong tổng khách; khách chỉ có trong sổ cũ vẫn là khách đã mua."""
    ok, ql = t.ok, t.ql
    ky = dict(tu=ng(-6), den=ng(0))
    cot = {r[1] for r in t.sql('PRAGMA table_info(customers)')}

    def so():
        nop = goi(t, ['/noi-bo/so-ngay', ky])[0]
        tc = goi(t, ['/noi-bo/toan-canh', dict(ky, ttu=ng(-13), tden=ng(-7))])[0]['khach']
        d, k = ql.get('dashboard', **ky)[1]['nay']['tong'], ql.get('bao_cao/khach_hang', **ky)[1]
        return dict(moi=dict(nop=sum(n['khach_moi'] for n in nop['ngay'].values()), dashboard=d['data_moi'], khach_hang=k['nay']['moi'], man_khach=ql.get('khach', dem=1, **ky)[1]['tat_ca']),
                    tong=dict(nop=nop['nay']['khach_tong'], man_khach=ql.get('khach', dem=1)[1]['tat_ca'], nhom=sum(n['tong'] for n in ql.get('khach', dem=1)[1]['nhom']),
                              trang_thai=sum(n for g in k['trang_thai'] for _, n in g['ds'])),
                    mua=dict(tong_quan=(tc['da_mua'], tc['mua_lai']), dashboard=(d['khach_da_mua'], d['khach_mua_lai']), khach_hang=(k['nay']['da_mua'], sum(n['so'] for n in k['so_lan'][1:])))), k

    def kho(sdt, **them):
        o = dict(name='Khách cũ', phone=sdt, trong_kho=1, status='Đang CSKH', created=ng(-1) + 'T08:00:00', updated=ng(-1)) | them
        t.sql(f"INSERT INTO customers({','.join(o)}) VALUES({','.join('?' * len(o))})", *o.values())
        return t.sql('SELECT MAX(id) FROM customers')[0][0]
    truoc, _ = so()
    if t.sql("SELECT 1 FROM sqlite_master WHERE name='don_pos'"):
        kho('0933000001')  # trong kho, chưa có đơn: không tính ở đâu
        o = dat_don(t, kho('0933000002'), 100000, ng(-1), nguon='pancake', cu=1)
        t.sql("INSERT INTO don_pos(order_id,shop,ma,tt_goc) VALUES(?,'s','thu-215',1)", o)
        sau, _ = so()
        ok('YC-215: khách trong kho đã có đơn vào cả Khách mới và Tổng khách, mọi màn cùng số', all(len(set(sau[m].values())) == 1 and sau[m]['nop'] == truoc[m]['nop'] + 1 for m in ('moi', 'tong')), (truoc, sau))
        ok('YC-215: mục Khách cũ chưa chăm vẫn đủ người để chia', ql.get('khach', kho=1)[1]['tong'] == t.sql('SELECT COUNT(*) FROM customers WHERE trong_kho=1')[0][0])
    if 'so_don_mua' in cot:
        truoc, k0 = so()
        kho('0933000003', so_don_mua=3, tien_mua=900000, created=ng(-400) + 'T00:00:00')
        sau, k1 = so()
        ok('YC-216: khách chỉ có trong sổ đơn cũ là khách đã mua ở Tổng quan, Dashboard, Báo cáo Khách hàng', len(set(sau['mua'].values())) == 1 and sau['mua']['tong_quan'] == tuple(n + 1 for n in truoc['mua']['tong_quan']), (truoc['mua'], sau['mua']))
        ok('YC-216: sổ cũ không ghi ngày mua thì để riêng, không xếp bừa vào nhóm', k1.get('chua_ro_ngay') == k0.get('chua_ro_ngay', 0) + 1 and sum(n['so'] for n in k1['nhom']) + k1['chua_ro_ngay'] == k1['nay']['da_mua'], k1['nhom'])
        ds = ql.get('bao_cao/khach_hang/ds', **ky, loai='so_lan', khoa='3')[1]
        ok('YC-216: bấm vào Từ 3 lần thấy đúng khách sổ cũ, đủ số lần và tiền', ('0933000003', 3, 900000) in [(r['phone'], r['so_lan'], r['tien']) for r in ds['ds']] and ds['tong'] == k1['so_lan'][2]['so'], ds)
    else:
        ok('YC-216: số khách đã mua ra một số ở mọi màn', len(set(truoc['mua'].values())) == 1, truoc['mua'])


def camp(t, ng):
    """YC-218: đơn có UTM thì theo UTM, không có thì theo hồ sơ khách; màn Quảng cáo và Phân tích ra cùng doanh số từng camp."""
    ok, ql = t.ok, t.ql
    if not t.sql("SELECT 1 FROM sqlite_master WHERE name='don_pos'"):
        return
    ky = dict(tu=ng(-303), den=ng(-300))  # kỳ riêng
    (ma, a), (_, b) = (ql.post('mkt/camp/luu', ten=ten, nen='facebook', o={}) for ten in ('Camp duyệt A', 'Camp duyệt B'))
    if ma == 403:  # Msmile không mở màn Quảng cáo chung: bảng riêng đã gán theo ID quảng cáo trên đơn
        return

    def don(tien, utm, cd, n):
        kh = t.khach(source='Facebook Ads', campaign=cd)
        t.sql('UPDATE customers SET created=? WHERE id=?', ng(-301) + 'T07:00:00', kh)
        o = dat_don(t, kh, tien, ng(-301), 'Giao thành công', ng(-300))
        if utm is not None:
            t.sql('INSERT INTO don_pos(order_id,shop,ma,utm_camp,tt_goc) VALUES(?,?,?,?,3)', o, 's', f'thu-218-{n}', utm)
    don(100000, b['ma'], a['ma'], 1)     # UTM nói B, hồ sơ nói A: theo đơn
    don(200000, '', a['ma'], 2)          # đơn không có UTM: theo hồ sơ
    don(400000, None, b['ma'], 3)        # đơn lên tay, không ở POS Cake
    don(800000, 'la-lam', a['ma'], 4)    # UTM lạ: chưa gắn, không đoán theo hồ sơ
    # Camp D: hồ sơ ghi 1 khách, còn 3 đơn tới theo UTM là của khách ghi camp A. Camp E: có đơn, không khách nào
    d4, d5 = (ql.post('mkt/camp/luu', ten=ten, nen='facebook', o={})[1] for ten in ('Camp duyệt D', 'Camp duyệt E'))
    don(50000, None, d4['ma'], 5)
    for n in (6, 7, 8):
        don(50000, d4['ma'], a['ma'], n)
    don(50000, d5['ma'], a['ma'], 9)
    ql.post('mkt/chi/luu', ngay=ng(-301), ds=[dict(camp_id=x['id'], chi=600000) for x in (a, d4, d5)])
    d = ql.get('mkt/hieu_qua', **ky)[1]
    gia = {c['id']: (c['khach'], c['don'], c['gia_khach']) for c in d['camp']}
    ok('YC-218: giá một khách để trống khi đơn theo UTM và khách theo hồ sơ lệch hẳn nhau; camp khớp vẫn ra', gia[a['id']][2] == round(600000 / gia[a['id']][0]) and gia[d4['id']] == (1, 4, None) and gia[d5['id']] == (0, 1, None), gia)
    r = ql.get('bao_cao/tuy_chinh', **ky, ch=json.dumps(dict(dong='camp_crm', so=['tien', 'so_don'])))[1]
    qc = {str(c['id']): (c['doanh_thu'], c['don']) for c in d['camp'] if c['don']}
    pt = {x['k']: (x['so']['tien'], x['so']['so_don']) for x in r['dong'] if x['so']['so_don']}
    ok('YC-218: Quảng cáo và Phân tích cùng doanh số từng camp, theo UTM rồi tới hồ sơ khách', qc == {str(a['id']): (200000, 1), str(b['id']): (500000, 2), str(d4['id']): (200000, 4), str(d5['id']): (50000, 1)} and {k: v for k, v in pt.items() if k} == qc, (qc, pt))
    ok('YC-218: UTM không khớp camp nào thì nằm ở phần chưa gắn, hai màn cùng số', d['tong_chua']['doanh_thu'] == pt.get('', (0,))[0] == 800000 and [c['chien_dich'] for c in d['chua_gan'] if c['don']] == ['la-lam'], (d['tong_chua'], pt))


kiem.chep = True  # có lưu quy trình chăm: làm trên bản chép, không đụng khai báo thật
