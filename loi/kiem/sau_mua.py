"""Chăm sau mua: khách nào vào danh sách, khách nào không, bấm đã gửi mới tính một tin, nhóm so sánh đứng ngoài, mỗi người chỉ thấy khách của mình."""
import hashlib
import json
import os
from datetime import date, timedelta


def ng(n):
    return (date.today() + timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    ma = os.path.basename(t.du_an)
    so_sanh = lambda c: int(hashlib.sha256(f'sau-mua:{ma}:{c}'.encode()).hexdigest()[:8], 16) % 100 < 10
    with open(os.path.join(t.du_an, 'du_an.json'), encoding='utf-8-sig') as f:
        mac = 'size' in (json.load(f).get('bien_the') or [])

    def khach(rieng=False, m=None):
        """Khách mới thuộc đúng nhóm cần thử."""
        while True:
            c = t.khach(m)
            if so_sanh(c) == rieng:
                return c

    def moc(c, n=0):
        """Đặt khách vào đúng n ngày sau mốc."""
        nhan = ng(-45 - n) if mac else ng(-60)
        t.sql("UPDATE orders SET created=?,delivered=? WHERE customer_id=?", nhan + ' 08:00:00', nhan + ' 09:00:00', c)
        t.sql("UPDATE activities SET created=? WHERE customer_id=?", ng(-40) + ' 08:00:00', c)
        t.sql('UPDATE customers SET runout=? WHERE id=?', ng(5 - n), c)

    def da_mua(rieng=False, m=None, n=0):
        c = khach(rieng, m)
        st, d = t.don(c, m)
        ok('lên đơn, giao xong', st == 200 and t.giao(d['id'], m)[0] == 200, d)
        moc(c, n)
        return c

    def ds(m=ql, **k):
        st, d = m.get('sau_mua', moi_trang=100, **k)
        ok('mở được danh sách', st == 200, d)
        return [r['id'] for r in d['ds']]

    a = da_mua()
    if mac:
        d = ql.get('sau_mua')[1]
        ok('hàng mặc chưa chọn mốc thì nói chưa đặt, không đoán', d['kieu'] == 'mac' and d['moc'] is None and d['ds'] == [] and s1.post('sau_mua/gui', id=a)[0] == 409, d)
        q = ql.get('quy_trinh')[1]
        st, r = ql.post('quy_trinh/luu', **{k: q[k] for k in ('phien', 'dinh_ky', 'hoi_lai')}, mua_lai=45, chon=True,
                        **{b: [dict(n=m['n'], ten=m['ten'], loi=m['loi'], cu=m['n']) for m in q[b]] for b in ('follow', 'cskh')})
        ok('chọn mốc mời mua lại', st == 200, r)
        # Mốc 45 vốn là mặc định: không đổi gì thì chỉ ghi khi người bấm nói rõ là chọn
        ok('đã chọn thì danh sách chạy', ql.get('sau_mua')[1]['moc'] == 45, ql.get('sau_mua')[1])
    ok('tới mốc thì vào danh sách', ds() == [a], ds())
    r = s1.get('sau_mua')[1]
    ok('có tin soạn sẵn, có tên khách để điền', '[Tên KH]' in r['tin'] and r['ds'][0]['name'] and r['ds'][0]['phone'] and r['tong'] == 1, r)
    ok('ô hồ sơ chọn nhiều là danh sách, để điền được vào tin', all(isinstance(r['ds'][0]['o'][k], list) for k, o in t.truong.items() if o['kieu'] == 'nhieu'), r['ds'][0]['o'])
    ok('sale không thấy phép so của cả đội, quản lý thấy và chưa kết luận', r['so_sanh'] is None and ql.get('sau_mua')[1]['so_sanh']['ket'] == 'chua_du')

    # Đúng khoảng ngày
    for n, co in ((-1, False), (0, True), (13, True), (14, False)):
        moc(a, n)
        ok(f'{n} ngày so với mốc', (a in ds()) == co, n)
    moc(a)

    # Phạm vi khách
    b = da_mua(m=s2)
    ok('mỗi sale chỉ thấy khách của mình, quản lý thấy cả', ds(s1) == [a] and ds(s2) == [b] and set(ds()) == {a, b})
    ok('sale khác không ghi được đã gửi', s1.post('sau_mua/gui', id=b)[0] == 404 and s2.post('sau_mua/gui', id=a)[0] == 404)
    ok('mã khách sai bị chặn', s1.post('sau_mua/gui', id=10**9)[0] == 404 and s1.post('sau_mua/gui', id='x')[0] == 400 and s1.post('sau_mua/gui')[0] in (400, 404))
    ok('chưa đăng nhập bị chặn', t.la.get('sau_mua')[0] == 401 and t.la.post('sau_mua/gui', id=a)[0] == 401)
    ok('chia trang', len(ql.get('sau_mua', moi_trang=1)[1]['ds']) == 1 and ql.get('sau_mua', moi_trang=1, trang=9)[1]['trang'] == 2 and ql.get('sau_mua', moi_trang=101)[0] == 400)

    # Từng lý do không được nhắn: có thì mất khỏi danh sách và không bấm đã gửi được, bỏ đi thì hiện lại
    dt = t.sql('SELECT phone FROM customers WHERE id=?', a)[0][0]
    LY_DO = (('không liên hệ nữa', 'UPDATE customers SET dnc=1 WHERE id=?', 'UPDATE customers SET dnc=0 WHERE id=?', a),
             ('số bị chặn', "INSERT INTO chan_so(phone,created) VALUES(?,'')", 'DELETE FROM chan_so WHERE phone=?', dt),
             ('đã từ chối nhận tin', "UPDATE customers SET consent='Từ chối' WHERE id=?", "UPDATE customers SET consent='' WHERE id=?", a),
             ('đã từ chối liên hệ', "UPDATE customers SET status='Từ chối liên hệ' WHERE id=?", "UPDATE customers SET status='Đã mua' WHERE id=?", a),
             ('đang có sự cố', "INSERT INTO incidents(customer_id,product,occurred,severity,description,created) VALUES(?,'goi','','Nhẹ','Thử','')", 'DELETE FROM incidents WHERE customer_id=?', a),
             ('vừa liên hệ 7 ngày trước', f"INSERT INTO activities(customer_id,type,created) VALUES(?,'lien_he','{ng(-7)} 08:00:00')", f"DELETE FROM activities WHERE customer_id=? AND created>='{ng(-8)}'", a),
             ('đang có đơn mới', f"""INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,1,1,'','','','COD','','Chờ giao','{ng(0)} 08:00:00')""",
              "DELETE FROM orders WHERE customer_id=? AND status='Chờ giao'", a))
    if 'viem' in (t.truong.get('hair', {}).get('lua_chon') or {}):  # dự án có luật tạm dừng bán theo hồ sơ
        LY_DO += (('dự án đang tạm dừng bán cho khách này', """UPDATE customers SET hair='["viem"]' WHERE id=?""", "UPDATE customers SET hair='[]' WHERE id=?", a),)
    for ten, vao, ra, gt in LY_DO:
        t.sql(vao, gt)
        ok(f'{ten}: không nhắn', a not in ds() and s1.post('sau_mua/gui', id=a)[0] == 409)
        t.sql(ra, gt)
        ok(f'{ten}: hết thì hiện lại', a in ds())
    t.sql(f"INSERT INTO activities(customer_id,type,created) VALUES(?,'lien_he','{ng(-8)} 08:00:00')", a)
    ok('liên hệ từ 8 ngày trước thì được nhắn', a in ds())
    c = da_mua()
    t.giao(t.don(c)[1]['id'])
    ok('đã mua lại và nhận hàng thì thôi', c not in ds())

    # Đã gửi
    ok('mở, chép tin chưa tính là đã nhắn', t.sql('SELECT COUNT(*) FROM sm_tin')[0][0] == 0)
    ok('bấm đã gửi', s1.post('sau_mua/gui', id=a)[0] == 200)
    ok('tính đúng một tin, ghi vào lịch sử khách', t.sql('SELECT customer_id,user_id FROM sm_tin') == [(a, t.id1)] and any('chăm sau mua' in h['content'] for h in t.xem(a)['lich_su']))
    ok('nhắn xong thì ra khỏi danh sách, bấm lần hai không tính thêm', a not in ds() and s1.post('sau_mua/gui', id=a)[0] == 409 and t.sql('SELECT COUNT(*) FROM sm_tin')[0][0] == 1)
    t.sql('UPDATE sm_tin SET luc=?', ng(-8) + ' 08:00:00')
    ok('8 ngày sau được nhắn tin thứ hai', a in ds() and s1.get('sau_mua')[1]['ds'][0]['so_tin'] == 1 and s1.post('sau_mua/gui', id=a)[0] == 200)
    t.sql('UPDATE sm_tin SET luc=? WHERE id=(SELECT MIN(id) FROM sm_tin)', ng(-20) + ' 08:00:00')
    t.sql('UPDATE sm_tin SET luc=? WHERE id=(SELECT MAX(id) FROM sm_tin)', ng(-9) + ' 08:00:00')
    ok('đủ hai tin trong tháng thì thôi', a not in ds() and s1.post('sau_mua/gui', id=a)[0] == 409)
    t.sql('UPDATE sm_tin SET luc=? WHERE id=(SELECT MIN(id) FROM sm_tin)', ng(-31) + ' 08:00:00')
    ok('sang tháng khác thì được nhắn lại', a in ds())

    # Nhóm so sánh
    r = da_mua(rieng=True)
    ok('khách để riêng không vào danh sách, không bấm đã gửi được', r not in ds() and s1.post('sau_mua/gui', id=r)[0] == 409)
    ok('hai nhóm đều được ghi lượt tới mốc, mỗi lượt một dòng', t.sql('SELECT customer_id,so_sanh FROM sm_dot WHERE customer_id IN(?,?) ORDER BY so_sanh', b, r) == [(b, 0), (r, 1)])
    x = t.khach()
    t.sql("INSERT INTO sm_dot VALUES(?,'x',0,?)", x, ng(0))
    t.sql("INSERT INTO sm_tin(customer_id,luc) VALUES(?,?)", x, ng(0))
    ok('xóa khách thì xóa theo', ql.post('khach/xoa', id=x)[0] == 200 and t.sql('SELECT (SELECT COUNT(*) FROM sm_dot WHERE customer_id=?1)+(SELECT COUNT(*) FROM sm_tin WHERE customer_id=?1)', x) == [(0,)])

    def nhom(dau, so, mua, rieng, nhan):
        so_id = json.dumps(list(range(dau, dau + so)))
        t.sql("INSERT INTO customers(id,name,phone,status,created,updated) SELECT value,'Khách thử','0'||(900000000+value%1000000),'Đã mua','','' FROM json_each(?)", so_id)
        t.sql("INSERT INTO sm_dot(customer_id,nhan,so_sanh,vao) SELECT value,'x',?,? FROM json_each(?)", rieng, ng(-40), so_id)
        t.sql("""INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created)
                 SELECT value,1,1,'','','','COD','','Giao thành công',? FROM json_each(?)""", ng(-30) + ' 08:00:00', json.dumps(list(range(dau, dau + mua))))
        if nhan:
            t.sql('INSERT INTO sm_tin(customer_id,luc) SELECT value,? FROM json_each(?)', ng(-39) + ' 08:00:00', so_id)

    ket = lambda: ql.get('sau_mua')[1]['so_sanh']
    nhom(900000, 200, 60, 0, True)
    nhom(910000, 29, 3, 1, False)
    ok('nhóm để riêng mới 29 khách: chưa kết luận', ket()['ket'] == 'chua_du', ket())
    nhom(920000, 71, 7, 1, False)
    ok('30% so với 10%, đủ khách: nhắn tin có ích', ket()['ket'] == 'hon' and ket()['nhan'] == [200, 60, 200] and ket()['rieng'] == [100, 10], ket())
    nhom(930000, 100, 45, 1, False)
    ok('chênh trong mức may rủi thì nói chưa rõ', ket()['ket'] == 'chua_ro', ket())
    t.sql('DELETE FROM sm_tin WHERE customer_id>=900000 AND customer_id%2=0')
    t.sql('DELETE FROM sm_tin WHERE customer_id=900001')
    ok('chưa nhắn được một nửa thì không kết luận', ket()['ket'] == 'it_nhan', ket())


kiem.chep = True
