"""Dự án đã có sẵn lịch sử đơn rồi mới nối POS Cake (khai giu_don_cu): đơn cũ giữ nguyên, đơn trùng chỉ còn một bản."""
import datetime as dt
import json
import os

from .pancake import G, Gia, KHOA, don_gia, du_an_thu, mo_may, cho_luot, mon, utc


def kiem(t):
    ok, ql, s1, gia = t.ok, t.ql, t.s1, Gia()
    thu = du_an_thu(t)
    tep = os.path.join(thu, 'du_an.json')
    with open(tep, encoding='utf-8') as f:
        d = json.load(f)
    d['ket_noi']['pancake']['giu_don_cu'] = True
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(d, f)
    mo_may(t, gia.goc, thu)
    q = lambda s, *a: t.sql(s, *a)
    ngay = lambda n: (dt.datetime.now(dt.timezone(dt.timedelta(hours=7))) + dt.timedelta(days=n)).strftime('%Y-%m-%d')
    PHUT = 1440
    for ma in ('goi', 'xa'):
        if not q('SELECT 1 FROM san_pham WHERE ma=?', ma):
            q('INSERT INTO san_pham(ma,ten,gia,gia_duyet) VALUES(?,?,100000,1)', ma, 'Hàng ' + ma)
    so = [0]

    def khach(sdt):
        q("INSERT INTO customers(name,phone,status,trong_kho,created,updated) VALUES('Khách cũ',?,'Đang CSKH',1,?,?)", sdt, ngay(-90), ngay(-90))
        return q('SELECT id FROM customers WHERE phone=?', sdt)[0][0]

    def cu(cid, sdt, n, tien, ma='goi', sl=2, tt='Giao thành công'):
        so[0] += 1
        q("""INSERT INTO orders(customer_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,closed_at,cu,note) VALUES(?,?,'Món cũ',?,?,'Người cũ',?,'Địa chỉ cũ','COD',?,?,?,?,?,1,?)""",
          cid, sl, tien, tien, sdt, ngay(n), tt, ngay(n) + 'T00:00:00', ngay(n) if tt == 'Giao thành công' else '', ngay(n) if tt != 'Đang giao' else '', f'cũ {so[0]}')
        oid = q('SELECT MAX(id) FROM orders')[0][0]
        q("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,?,?,?)", oid, ma, sl, tien // sl)
        return oid
    dong_cu = lambda oid: (q('SELECT customer_id,so_luong,hang,subtotal,discount,ship,total,receiver,phone,address,pay,status,created,delivered,note,cu,nguon,loai FROM orders WHERE id=?', oid), q('SELECT ma,so_luong,gia,tra FROM don_dong WHERE order_id=?', oid))
    noi = lambda o: [r[0] for r in q('SELECT order_id FROM nguon_don WHERE ma_ngoai=?', str(o['system_id']))]
    dem = lambda sdt: q('SELECT COUNT(*) FROM orders o JOIN customers c ON c.id=o.customer_id WHERE c.phone=?', sdt)[0][0]
    S = ['098700%04d' % i for i in range(20)]

    # POS giả: 2 gói 100.000 = 200.000 tiền hàng, giảm 10.000, phí giao 30.000, tổng 220.000
    a = khach(S[1]); a1 = cu(a, S[1], -20, 220000); pa = don_gia(gia, S[1], 3, tao=-20 * PHUT)                      # đúng tổng
    b = khach(S[2]); b1 = cu(b, S[2], -20, 190000); pb = don_gia(gia, S[2], 3, tao=-18 * PHUT)                      # tệp cũ không ghi phí giao, lệch 2 ngày
    c = khach(S[3]); c1 = cu(c, S[3], -20, 205000); pc_ = don_gia(gia, S[3], 3, tao=-20 * PHUT)                     # cùng món, tiền chênh ít
    e = khach(S[4]); e1, e2 = cu(e, S[4], -20, 220000), cu(e, S[4], -20, 220000)                                    # hai đơn y hệt cùng ngày
    pe = [don_gia(gia, S[4], 3, tao=-20 * PHUT) for _ in range(2)]
    f = khach(S[5]); f1 = cu(f, S[5], -20, 500000); pf = don_gia(gia, S[5], 3, tao=-20 * PHUT)                      # cùng món, tiền khác hẳn: nghi
    h = khach(S[6]); h1 = cu(h, S[6], -20, 220000, 'xa'); ph = don_gia(gia, S[6], 3, tao=-20 * PHUT)                # bằng tiền, khác món: hai đơn
    i = khach(S[7]); i1 = cu(i, S[7], -20, 220000); pi1 = don_gia(gia, S[7], 6, tao=-20 * PHUT); pi2 = don_gia(gia, S[7], 3, tao=-20 * PHUT + 5)  # hủy rồi lên lại
    k = khach(S[8]); k1 = cu(k, S[8], -4, 220000, tt='Đang giao'); pk = don_gia(gia, S[8], 2, tao=-4 * PHUT)        # còn đang giao
    m = khach(S[9]); m1 = cu(m, S[9], -20, 220000); pm = don_gia(gia, S[9], 3, tao=-10 * PHUT)                      # lệch 10 ngày: lần mua khác
    r = khach(S[10]); r1 = cu(r, S[10], -20, 220000); pr = don_gia(gia, S[10], 5, tao=-20 * PHUT)                   # tệp ghi đã giao, POS ghi đã hoàn từ trước
    n = khach(S[11]); n1 = cu(n, S[11], -20, 220000); pn = don_gia(gia, S[12], 3, tao=-20 * PHUT)                   # đặt bằng số khác, giao cho số cũ
    pn['shipping_address'] = {**pn['shipping_address'], 'phone_number': S[11]}
    x = khach(S[13]); x1 = cu(x, S[13], -20, 500000); px = don_gia(gia, S[13], 3, tao=-20 * PHUT)                   # nghi, sẽ chọn là hai đơn
    mot_dong = {i_: dong_cu(i_) for i_ in (a1, b1, c1, e1, e2, f1, h1, i1, k1, m1, r1, n1, x1)}

    ql.post(G + '/khoa', khoa=KHOA)
    st, d = ql.post(G + '/xem', shop='77', ngay=60)
    ok('xem trước đếm đơn đã có sẵn', st == 200 and d['trung'] == 9, d.get('trung') if st == 200 else d)
    truoc = q('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
    ql.post(G + '/bat', shop='77', ngay=60)
    l = cho_luot(t, truoc)
    ok('lượt đầu xong', l[5] == '' and l[4] == 0, l)

    def lay(quet=False):
        cu_ = q('SELECT MAX(id) FROM nguon_chay')[0][0]
        ql.post(G + '/ngay', doi_chieu=quet)
        return cho_luot(t, cu_)
    ok('đơn cũ giữ nguyên từng ô', all(dong_cu(i_) == v for i_, v in mot_dong.items()), [i_ for i_, v in mot_dong.items() if dong_cu(i_) != v])
    ok('đúng tổng thì một bản', noi(pa) == [a1] and dem(S[1]) == 1)
    ok('đơn cũ không ghi phí giao, lệch 2 ngày vẫn nhận ra', noi(pb) == [b1] and dem(S[2]) == 1)
    ok('cùng món, tiền chênh ít vẫn nhận ra', noi(pc_) == [c1] and dem(S[3]) == 1)
    ok('hai đơn y hệt thì mỗi đơn gắn một', sorted(noi(pe[0]) + noi(pe[1])) == [e1, e2] and dem(S[4]) == 2)
    ok('bằng tiền nhưng khác món là hai đơn, không nghi', noi(ph) != [h1] and dem(S[6]) == 2 and not q('SELECT 1 FROM pos_nghi WHERE cu_id=?', h1))
    ok('bản hủy không chiếm chỗ đơn thật', noi(pi2) == [i1] and noi(pi1) != [i1], (noi(pi1), noi(pi2), i1))
    ok('lệch 10 ngày là lần mua khác', noi(pm) != [m1] and dem(S[9]) == 2)
    ok('nhận ra qua số người nhận, không tạo khách mới', noi(pn) == [n1] and not q('SELECT 1 FROM customers WHERE phone=?', S[12]))
    ok('mã POS Cake ghi vào đơn cũ, thông tin POS có đủ', q('SELECT ma_ngoai FROM orders WHERE id=?', a1)[0][0] == str(pa['id']) and q('SELECT COUNT(*) FROM don_pos WHERE order_id=?', a1)[0][0] == 1)
    ok('khách cũ không bị sinh việc gọi', not q("SELECT 1 FROM tasks WHERE customer_id IN(?,?,?)", a, b, c))

    tong = q('SELECT COUNT(*),SUM(total) FROM orders')
    for quet in (False, True):
        lay(quet)
    ok('lấy lại nhiều lần không nhân đôi', q('SELECT COUNT(*),SUM(total) FROM orders') == tong)
    pa.update(note='Ghi chú mới ở POS', total_price=999000, cod=1019000, updated_at=utc())
    pk.update(status=3, updated_at=utc())
    pb.update(status=5, updated_at=utc())
    lay()
    ok('POS sửa tiền, ghi chú: đơn cũ vẫn nguyên', dong_cu(a1) == mot_dong[a1])
    ok('đơn đang giao thì theo POS tới lúc giao xong', q('SELECT status FROM orders WHERE id=?', k1)[0][0] == 'Giao thành công')
    ok('hoàn sau lúc gắn thì đơn cũ thành hoàn, tiền giữ nguyên', q('SELECT status,total FROM orders WHERE id=?', b1) == [('Hoàn hàng', 190000)])
    q('UPDATE customers SET trong_kho=0 WHERE id=?', c)
    q("INSERT INTO tasks(customer_id,kind,title,due,order_id,status,created) VALUES(?,'cskh','Hỏi thăm',?,?,'cho',?)", c, ngay(3), c1, ngay(-1))
    pb.update(status=3, updated_at=utc()); pc_.update(status=5, updated_at=utc()); lay()
    ok('POS sửa hoàn thành đã giao thì đơn cũ cũng về đã giao', dong_cu(b1)[0][0][11] == 'Giao thành công')
    ok('khách đang chăm mà đơn cũ bị hoàn: bỏ lịch hỏi thăm của đơn đó', q('SELECT status FROM orders WHERE id=?', c1)[0][0] == 'Hoàn hàng' and not q("SELECT 1 FROM tasks WHERE order_id=? AND status='cho'", c1))
    pr.update(note='x', updated_at=utc()); lay()
    ok('hoàn có từ trước lúc gắn thì giữ theo đơn cũ', q('SELECT status FROM orders WHERE id=?', r1)[0][0] == 'Giao thành công')

    st, d = ql.get(G + '/trung')
    ok('đơn nghi trùng hiện để người chọn', st == 200 and {(v['id'], v['cu_id']) for v in d['ds']} == {(noi(pf)[0], f1), (noi(px)[0], x1)} and ql.get(G)[1]['so_trung'] == 2, d)
    ok('sale không xem, không gộp được', s1.get(G + '/trung')[0] == 403 and s1.post(G + '/trung', id=noi(pf)[0], cu_id=f1, gop=True)[0] == 403)
    ok('gộp sai cặp thì chặn', ql.post(G + '/trung', id=noi(pf)[0], cu_id=x1, gop=True)[0] == 409 and ql.post(G + '/trung', id=noi(pf)[0], cu_id=f1)[0] == 400)
    moi = noi(pf)[0]
    ok('gộp: giữ bản cũ, bỏ bản mới', ql.post(G + '/trung', id=moi, cu_id=f1, gop=True)[0] == 200 and noi(pf) == [f1] and dem(S[5]) == 1 and dong_cu(f1) == mot_dong[f1] and not q('SELECT 1 FROM don_dong WHERE order_id=?', moi)
       and q('SELECT order_id FROM don_pos WHERE ma=?', str(pf['system_id'])) == [(f1,)])
    ok('gộp hai lần thì báo đã xử lý', ql.post(G + '/trung', id=moi, cu_id=f1, gop=True)[0] == 409)
    ok('chọn hai đơn khác nhau thì giữ cả hai', ql.post(G + '/trung', id=noi(px)[0], cu_id=x1, gop=False)[0] == 200 and dem(S[13]) == 2 and ql.get(G + '/trung')[1]['tong'] == 0)
    pf.update(note='sửa sau khi gộp', updated_at=utc()); px.update(note='sửa', updated_at=utc()); lay(True)
    ok('sau khi chọn, lấy lại không sinh bản mới và không hỏi lại', dem(S[5]) == 1 and dem(S[13]) == 2 and ql.get(G + '/trung')[1]['tong'] == 0)
    p2 = don_gia(gia, S[1], 0); lay()
    ok('đơn mới của khách cũ vào CRM như thường', dem(S[1]) == 2 and q('SELECT cu,nguon FROM orders WHERE id=?', noi(p2)[0]) == [(0, 'pancake')])
    ok('số đơn đã bỏ không dùng lại', noi(p2)[0] > moi)
    # Gộp sau khi đã nối: đơn đặt bằng số khác, và đơn đang giao của chính khách
    y = khach(S[14]); y1 = cu(y, S[14], -1, 500000, tt='Đang giao'); py = don_gia(gia, S[15], 0)
    py['shipping_address'] = {**py['shipping_address'], 'phone_number': S[14]}
    z = khach(S[16]); z1 = cu(z, S[16], -1, 500000, tt='Đang giao'); pz = don_gia(gia, S[16], 0); lay()
    kq = [ql.post(G + '/trung', id=noi(p)[0], cu_id=i_, gop=True)[0] for p, i_ in ((py, y1), (pz, z1))]
    dat = q('SELECT id,status FROM customers WHERE phone=?', S[15])[0]
    ok('gộp sang khách khác: người đặt hộ không còn việc của đơn, không còn trạng thái do đơn tạo', kq == [200, 200] and not q("SELECT 1 FROM tasks WHERE order_id=? AND status='cho' AND customer_id=?", y1, dat[0]) and dat[1] == 'Đã liên hệ'
       and q("SELECT COUNT(*) FROM tasks WHERE customer_id=? AND status='cho'", dat[0])[0][0] == 1, (kq, dat))
    ok('gộp cùng khách: việc theo dõi giao chuyển sang đơn cũ, đúng số đơn', [r_[0].endswith(f'#{z1}') for r_ in q("SELECT title FROM tasks WHERE order_id=? AND kind='giao' AND status='cho'", z1)] == [True])
    pz.update(status=3, updated_at=utc()); lay()
    ok('giao xong thì đóng việc giao và lên lịch chăm', q('SELECT status FROM orders WHERE id=?', z1)[0][0] == 'Giao thành công' and not q("SELECT 1 FROM tasks WHERE order_id=? AND kind='giao' AND status='cho'", z1) and q("SELECT 1 FROM tasks WHERE order_id=? AND kind='cskh' AND status='cho'", z1))
    gia.sv.shutdown()
