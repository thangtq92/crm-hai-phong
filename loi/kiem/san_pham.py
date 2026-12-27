"""Màn Sản phẩm: xem theo quyền, giá vốn, thuộc tính, combo, khuyến mại và việc áp vào đơn."""
import datetime as dt
import json


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    for ma, gia in (('goi', 320000), ('xa', 320000), ('xit', 299000)):  # giá cố định để tính được bằng tay
        t.sql('UPDATE san_pham SET gia=?, gia_duyet=1, dang_ban=1, mau_sac=?, size=? WHERE ma=?', gia, '[]', '[]', ma)
    B = dict(goi=1, xa=1, xit=1)

    def D(**sl):
        return [dict(ma=m, so_luong=n) for m, n in sl.items()]

    def tao(loai, **k):
        st, r = ql.post('uu_dai/luu', loai=loai, **k)
        ok(f"tạo {k['ten']}", st == 200, r)
        return r.get('id')

    def tinh(ship=30000, khach='moi', **sl):
        """khach: 'moi', mã khách, hoặc None (chưa chọn khách)."""
        st, r = s1.get('don/uu_dai', dong=json.dumps(D(**sl)), ship=ship, **({'moi': 1} if khach == 'moi' else {'customer_id': khach} if khach else {}))
        return (r['tien'], r['ship'], [d['ten'] for d in r['ds']]) if st == 200 else (st, r, [])

    def don(c, **k):
        st, r = t.don(c, **k)
        return st, r, next((o for o in t.xem(c)['don'] if o['id'] == r.get('id')), {}) if st == 200 else {}

    def tat(*ds):
        for i in ds:
            ql.post('uu_dai/bat', id=i, bat=False)

    # ---- Danh mục theo quyền ----
    st, r = ql.post('san_pham/luu', ma='goi', gia_von=123457, nhom='Nhóm thử', thuoc_tinh=[['Dung tích', ' 300ml '], ['', '']], ghi_chu='nội bộ')
    q, s = ql.get('san_pham', nhom='Nhóm thử')[1]['ds'][0], s1.get('san_pham', nhom='Nhóm thử')
    ok('quản lý thấy giá vốn, thuộc tính', st == 200 and (q['gia_von'], q['nhom'], q['thuoc_tinh']) == (123457, 'Nhóm thử', [['Dung tích', '300ml']]) and r['gia_duyet'] == 1, q)
    ok('sale xem được danh mục', s[0] == 200 and s[1]['ds'][0]['thuoc_tinh'] == [['Dung tích', '300ml']], s)
    lo = json.dumps([s[1], s1.get('meta')[1], s1.get('uu_dai', loai='combo')[1], s1.get('don/len', chay=1)[1]])
    ok('không lộ giá vốn', 'gia_von' not in lo and '123457' not in lo and 'ghi_chu' not in s[1]['ds'][0])
    ok('ghi chú nội bộ chỉ người quản lý giá thấy', 'nội bộ' in str(ql.get('meta')[1]['san_pham']) and 'ghi_chu' not in str(s1.get('meta')[1]['san_pham']))
    h, hs = (m.get('san_pham', hinh=1)[1]['hinh'] for m in (ql, s1))
    ban = lambda dk='': t.sql(f"SELECT COALESCE(SUM(d.so_luong-d.tra),0) FROM don_dong d JOIN orders o ON o.id=d.order_id JOIN customers c ON c.id=o.customer_id WHERE o.status NOT IN('Hủy đơn','Hoàn hàng') AND o.created>=date('now','+7 hours','-13 days') {dk}")[0][0]
    ok('bán chạy 14 ngày: khớp số món trong đơn, sale chỉ tính khách của mình', h['tong'] == sum(r['so'] for r in h['ngay']) == ban() and hs['tong'] == ban(f'AND c.owner_id={t.id1}') and len(h['ngay']) == 14 and sum(r['so'] for r in h['top']) <= h['tong'] and 'hinh' not in s[1], (h, hs))
    ok('sale không sửa được', s1.post('san_pham/luu', ma='goi', gia_von=1)[0] == 403 and s1.post('uu_dai/luu', loai='km', ten='x')[0] == 403 and t.la.get('san_pham')[0] == 401)
    ok('thuộc tính sai', all(ql.post('san_pham/luu', ma='goi', thuoc_tinh=v)[0] == 400 for v in ([['a', '']], [['a', '1'], ['A', '2']], 'x', [['a']])))
    ql.post('san_pham/luu', ma='goi', ngan='')
    ok('sửa ô khác giữ giá vốn, xóa trắng được', ql.get('san_pham', nhom='Nhóm thử')[1]['ds'][0]['gia_von'] == 123457 and ql.post('san_pham/luu', ma='goi', gia_von='')[0] == 200
       and ql.get('san_pham', nhom='Nhóm thử')[1]['ds'][0]['gia_von'] is None)

    # ---- Chưa có chương trình: y như cũ ----
    c0 = t.khach()
    _, r, o = don(c0)
    ok('không có chương trình thì như cũ', (o['subtotal'], o['ship'], o['total'], o['uu_dai'], o['uu_dai_ct']) == (939000, 30000, 969000, 0, '') and s1.get('don/len', chay=1)[1]['uu_dai'] is False, o)

    # ---- Dữ liệu sai ----
    sai = [dict(loai='combo', ten='a', kieu='gia', gia_tri=939000, dong=D(**B)), dict(loai='combo', ten='a', kieu='tien', gia_tri=50000, dong=D(goi=1)), dict(loai='combo', ten='', kieu='tien', gia_tri=50000, dong=D(goi=2)),
           dict(loai='combo', ten='a', kieu='tien', gia_tri=50000, dong=D(khongco=2)), dict(loai='km', ten='a', kieu='pt', gia_tri=101), dict(loai='km', ten='a', kieu='pt', gia_tri=0), dict(loai='km', ten='a', kieu='gia', gia_tri=5000),
           dict(loai='km', ten='a', kieu='tang'), dict(loai='km', ten='a', kieu='tien', gia_tri=5000, tu=ng(3), den=ng(1)), dict(loai='km', ten='a', kieu='tien', gia_tri=5000, khach='x'), dict(loai='z', ten='a')]
    ma_loi = [ql.post('uu_dai/luu', **b)[0] for b in sai]
    ok('chặn khai báo sai', all(m in (400, 404) for m in ma_loi) and ql.get('uu_dai', loai='km')[1]['tong'] == 0, ma_loi)

    # ---- Combo ----
    cb = tao('combo', ten='Bộ ba', kieu='gia', gia_tri=850000, dong=D(**B))
    ok('combo trọn gói', tinh(**B) == (89000, 0, ['Bộ ba']) and tinh(goi=2, xa=2, xit=3) == (178000, 0, ['Bộ ba']) and tinh(goi=5, xa=1) == (0, 0, []), tinh(**B))
    c = t.khach()
    _, r, o = don(c)
    ok('đơn lưu ưu đãi, tổng là số sau ưu đãi', (o['subtotal'], o['total'], o['uu_dai'], o['discount'], o['duyet_boi']) == (850000, 880000, 89000, 0, None) and json.loads(o['uu_dai_ct'])[0]['ten'] == 'Bộ ba', o)
    ok('giá gửi sai bị chặn', t.don(t.khach(), tong=969000)[0] == 409 and t.don(t.khach(), tong=880000)[0] == 200)
    ok('số ưu đãi tự gửi không có tác dụng', don(t.khach(), uu_dai=500000, subtotal=1)[2]['total'] == 880000)
    ql.post('uu_dai/luu', id=cb, gia_tri=800000)
    ok('đổi combo không đổi đơn cũ', next(x for x in t.xem(c)['don'] if x['id'] == o['id'])['total'] == 880000 and tinh(**B)[0] == 139000)
    muc = int(ql.get('meta')[1]['settings']['giam_toi_da_sale'])
    st, r, o = don(t.khach(), discount=muc)
    ok('ưu đãi không ăn vào mức tự giảm của sale', st == 200 and o['total'] == 830000 - muc, r)
    ok('giảm tay quá mức vẫn phải duyệt', t.don(t.khach(), discount=muc + 1000)[0] == 400)
    ok('giảm tay không vượt tiền sau ưu đãi', t.don(t.khach(), m=ql, discount=800001)[0] == 400 and t.don(t.khach(), m=ql, discount=800000)[0] == 200)
    ok('combo cho nút chọn nhanh', [(b['ten'], b['gia']) for b in s1.get('don/len', chay=1)[1]['combo']] == [('Bộ ba', 800000)])
    ql.post('uu_dai/luu', id=cb, kieu='pt', gia_tri=10)
    ok('combo giảm phần trăm, làm tròn nghìn', tinh(**B)[0] == 94000, tinh(**B))
    ql.post('uu_dai/luu', id=cb, kieu='tien', gia_tri=60000)

    # ---- Khuyến mại, chọn lợi nhất, cộng hay không ----
    pt = tao('km', ten='Giảm 10%', kieu='pt', gia_tri=10, toi_da=80000, tu_tien=500000)
    ok('phần trăm có mức tối đa', tinh(goi=2) == (64000, 0, ['Giảm 10%']) and tinh(goi=5)[0] == 80000 and tinh(goi=1) == (0, 0, []))
    ok('không cộng, lấy mức lợi hơn', tinh(**B) == (80000, 0, ['Giảm 10%']), tinh(**B))
    ql.post('uu_dai/luu', id=pt, cong=True)
    ok('cho cộng thì có cả hai', tinh(**B) == (140000, 0, ['Bộ ba', 'Giảm 10%']) and don(t.khach())[2]['total'] == 829000, tinh(**B))
    tat(pt, cb)
    ok('tắt là thôi', tinh(**B) == (0, 0, []))
    tron = tao('km', ten='7%', kieu='pt', gia_tri=7, ma=['xit'])
    ok('chỉ tính trên mã được chọn, làm tròn tới nghìn', tinh(xit=1, goi=3)[0] == 21000 and tinh(goi=3)[0] == 0, tinh(xit=1, goi=3))
    tat(tron)
    mon = tao('km', ten='Từ 3 món', kieu='tien', gia_tri=70000, tu_mon=3)
    ok('mua từ N món', tinh(goi=2)[0] == 0 and tinh(goi=2, xa=1)[0] == 70000)
    tat(mon)
    kh = tao('km', ten='Khách mới', kieu='tien', gia_tri=20000, khach='moi'), tao('km', ten='Khách cũ', kieu='tien', gia_tri=30000, khach='cu')
    ok('khách mới, khách cũ', tinh(goi=1)[2] == ['Khách mới'] and tinh(goi=1, khach=t.khach())[2] == ['Khách mới'] and tinh(goi=1, khach=c0)[2] == ['Khách cũ'] and tinh(goi=1, khach=None)[2] == [])
    st, r = t.don(None, khach_moi=dict(name='Khách tạo cùng đơn', phone='0911222333'), dong=D(goi=1))
    ok('khách thêm ngay trên đơn là khách mới', st == 200 and t.sql('SELECT total FROM orders WHERE id=?', r['id'])[0][0] == 330000, r)
    tat(*kh)
    sh = tao('km', ten='Miễn phí giao', kieu='ship', tu_tien=600000)
    _, r, o = don(t.khach())
    ok('miễn phí giao', tinh(**B) == (0, 30000, ['Miễn phí giao']) and (o['subtotal'], o['ship'], o['total'], o['uu_dai']) == (939000, 0, 939000, 30000) and tinh(ship=0, **B)[2] == [], o)
    ok('phí giao điền sẵn lần sau vẫn là phí gốc', s1.get('don/len', chay=1)[1]['ship'] == 30000)
    ql.post('uu_dai/luu', id=sh, toi_da=20000)
    ok('miễn phí giao có mức tối đa', tinh(**B)[1] == 20000)
    tat(sh)
    ta = tao('km', ten='Tặng xịt', kieu='tang', dong=D(xit=1), tu_tien=600000)
    _, r, o = don(t.khach(), dong=D(goi=2))
    d = s1.get('don/xem', id=o['id'])[1]['dong']
    ok('tặng mã: thêm dòng giá 0, tổng không đổi', [(x['ma'], x['so_luong'], x['gia'], x['tang']) for x in d] == [('goi', 2, 320000, 0), ('xit', 1, 0, 1)] and o['total'] == 670000 and '(tặng)' in o['hang'], d)
    ql.post('san_pham/luu', ma='xit', dang_ban=False)
    ok('quà ngừng bán thì chương trình nghỉ, có báo', tinh(goi=2)[2] == [] and 'ngừng bán' in next(x for x in ql.get('uu_dai', loai='km')[1]['ds'] if x['id'] == ta)['canh'])
    ql.post('san_pham/luu', ma='xit', dang_ban=True)
    ql.post('san_pham/luu', moi=True, ma='moi1', ten='Mới', gia=50000, duyet=True)
    ok('mã đang nằm trong chương trình không xóa được', ql.post('uu_dai/luu', id=ta, dong=D(moi1=1))[0] == 200 and ql.post('san_pham/xoa', ma='moi1')[0] == 400)
    tat(ta)

    # ---- Thời gian, danh sách ----
    het, sap = tao('km', ten='Đã hết', kieu='tien', gia_tri=90000, den=ng(-1)), tao('km', ten='Sắp tới', kieu='tien', gia_tri=90000, tu=ng(1))
    ok('hết hạn, chưa tới ngày thì không áp', tinh(goi=1)[2] == [])
    nay = tao('km', ten='Hôm nay', kieu='tien', gia_tri=10000, tu=ng(0), den=ng(0))
    ok('đúng ngày thì áp', tinh(goi=1)[2] == ['Hôm nay'])
    q, s = ql.get('uu_dai', loai='km', moi_trang=10)[1], s1.get('uu_dai', loai='km')[1]
    ok('danh sách theo tình trạng', (q['dem']['het'], q['dem']['sap'], q['dem']['chay']) == (1, 1, 1) and {x['ten'] for x in s['ds']} == {'Hôm nay', 'Sắp tới'} and all('da_giam' not in x for x in s['ds']), q['dem'])
    x = ql.get('uu_dai', loai='combo')[1]['ds'][0]
    ok('đếm đơn đã dùng', x['so_don'] >= 4 and x['da_giam'] > 0, x)
    ok('đã dùng thì không xóa, chưa dùng thì xóa được', ql.post('uu_dai/xoa', id=cb)[0] == 400 and ql.post('uu_dai/xoa', id=het)[0] == 200)
    tat(nay, sap)

    # ---- Vòng đời đơn và báo cáo ----
    ql.post('uu_dai/bat', id=cb, bat=True)
    c = t.khach()
    _, r, o = don(c)
    st = s1.post('don/sua', id=o['id'], address='2 Phố Mới', receiver='Hoa', phone='0900000001')[0]
    ql.post('uu_dai/bat', id=cb, bat=False)
    t.giao(o['id'])
    k = dict(tu=ng(0), den=ng(0))

    def doanh_thu():
        return ql.get('bao_cao/doanh_so', **k)[1]['tong']['nay']['doanh_thu'], t.sql("SELECT SUM(total) FROM orders WHERE status NOT IN('Hủy đơn','Hoàn hàng')")[0][0]
    ok('sửa đơn, giao hàng giữ nguyên tổng', st == 200 and next(x for x in t.xem(c)['don'] if x['id'] == o['id'])['total'] == o['total'] == 909000, o)
    ok('mọi đơn: tiền hàng - giảm tay + phí giao = tổng', t.sql('SELECT COUNT(*) FROM orders WHERE subtotal-discount+ship<>total')[0][0] == 0)
    truoc = doanh_thu()
    ok('báo cáo doanh thu là số sau ưu đãi', truoc[0] == truoc[1], truoc)
    sp = ql.get('bao_cao/san_pham', **k)[1]
    ok('báo cáo sản phẩm khớp tiền hàng sau ưu đãi', sum(r['tien'] for r in sp['bang']) == t.sql("SELECT SUM(total-ship) FROM orders WHERE status NOT IN('Hủy đơn','Hoàn hàng')")[0][0], sp['bang'])
    t.giao(o['id'], st='Hoàn hàng', reason='thử')
    sau = doanh_thu()
    ok('hoàn hàng trừ đúng số sau ưu đãi', sau[0] == sau[1] == truoc[0] - 909000, (truoc, sau))
    ql.post('uu_dai/bat', id=cb, bat=True)
    _, r, o = don(t.khach())
    a = ql.post('don/loat', viec='xoa', ids=[o['id']], tu={str(o['id']): 'Chờ giao'})
    con = t.sql('SELECT COUNT(*) FROM orders WHERE id=?', o['id'])[0][0]
    b = ql.post('don/loat', viec='bo_xoa', ids=[o['id']])
    ok('hoàn tác xóa đơn giữ ưu đãi', con == 0 and t.sql('SELECT total,uu_dai FROM orders WHERE id=?', o['id']) == [(909000, 60000)], (a, b))
