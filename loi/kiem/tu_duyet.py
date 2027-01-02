"""Người làm không tự duyệt khi còn người khác duyệt được: giá bán, phiếu nhập kho. Giá cũ vẫn bán trong lúc giá mới chờ. Xóa khách nói rõ hội thoại còn giữ."""

def _them(t, ten, tk, vai):
    """Thêm một người và đăng nhập. Trả (máy, mã người)."""
    st, r = t.ql.post('nhan_vien/luu', name=ten, username=tk, role=vai, active=True, password=t.mk)
    m = type(t.ql)(t.port)
    m.post('login', username=tk, password=t.mk)
    t.ok(f'thêm được {ten}', st == 200, r)
    return m, m.get('me')[1]['user']['id']


def _nhat_ky(t, viec):
    return t.sql('SELECT chi_tiet FROM nhat_ky WHERE viec=? ORDER BY id DESC LIMIT 1', viec)[0][0]


def _gia(t, hai, id2):
    ok, ql, s1 = t.ok, t.ql, t.s1
    luu, duyet = (lambda m=ql, **b: m.post('san_pham/luu', **b)), (lambda m, *ds: m.post('san_pham/duyet', ds=[dict(ma=a, gia=g) for a, g in ds]))
    sp = lambda ma, m=ql: next(s for s in m.get('san_pham', moi_trang=200)[1]['ds'] if s['ma'] == ma)  # noqa: E731
    t.sql("INSERT INTO san_pham(ma,ten,ngan,gia,gia_duyet) VALUES('td-a','Thử duyệt A','Thử A',200000,1),('td-b','Thử duyệt B','Thử B',90000,0)")

    # ---------- Chỉ có một người duyệt được ----------
    t.sql('UPDATE users SET active=0 WHERE id=?', id2)
    st, r = luu(ma='td-a', gia=210000)
    ok('đổi giá mã đã duyệt: giá mới chờ duyệt, giá cũ vẫn là giá bán', st == 200 and r['gia_duyet'] == 0 and r.get('gia_cho') == 210000 and (sp('td-a')['gia'], sp('td-a')['gia_duyet'], sp('td-a').get('gia_cho')) == (200000, 1, 210000), (r, sp('td-a')))
    ok('người bán vẫn thấy giá cũ đã duyệt, không thấy giá đang chờ', [(s['gia'], s['gia_duyet'], 'gia_cho' in s or 'gia_boi' in s) for s in s1.get('meta')[1]['san_pham'] if s['ma'] == 'td-a'] == [(200000, 1, False)])
    ok('màn Sản phẩm của người bán không có giá đang chờ', 'gia_cho' not in sp('td-a', s1) and 'nguoi_duyet' not in s1.get('san_pham')[1])
    d = ql.get('san_pham', loc='chua_duyet', moi_trang=200)[1]
    ok('ô Chưa duyệt giá đếm cả giá đang chờ, bấm vào ra đúng số', d['dem']['chua_duyet'] == d['tong'] and {'td-a', 'td-b'} <= {s['ma'] for s in d['ds']}, d['dem'])
    ok('không còn ai khác thì nói là không có người duyệt thay', d.get('nguoi_duyet') == [], d.get('nguoi_duyet'))
    ok('chỉ một người duyệt được thì được tự duyệt', duyet(ql, ('td-a', 210000)) == (200, {'so': 1}) and (sp('td-a')['gia'], sp('td-a').get('gia_cho')) == (210000, None))
    ok('nhật ký ghi rõ tự duyệt vì không còn ai khác', 'tự duyệt vì không còn ai khác duyệt được' in _nhat_ky(t, 'Duyệt giá'), _nhat_ky(t, 'Duyệt giá'))
    t.sql('UPDATE users SET active=1, mau=1 WHERE id=?', id2)
    ok('tài khoản mẫu không tính là người duyệt được', luu(ma='td-a', gia=215000, duyet=True)[1]['gia_duyet'] == 1 and sp('td-a')['gia'] == 215000)

    # ---------- Có hai người ----------
    t.sql('UPDATE users SET mau=0 WHERE id=?', id2)
    hai.post('login', username='duyet2', password=t.mk)
    luu(ma='td-a', gia=230000)
    st, r = duyet(ql, ('td-a', 230000))
    ok('người đặt giá không tự duyệt được, có nói ai duyệt được', st == 403 and 'Duyệt Hai' in r['loi'] and sp('td-a')['gia'] == 215000, (st, r))
    ok('gửi kèm duyệt lúc lưu cũng bị chặn', luu(ma='td-a', gia=240000, duyet=True)[0] == 403 and luu(ma='td-a', duyet=True)[0] == 403 and sp('td-a').get('gia_cho') == 230000)
    ok('thêm mã mới tự duyệt luôn cũng bị chặn', luu(moi=True, ma='td-c', ten='Mới', gia=50000, duyet=True)[0] == 403 and not t.sql("SELECT 1 FROM san_pham WHERE ma='td-c'"))
    ok('màn biết mình là người đặt giá và ai duyệt được', sp('td-a').get('gia_toi') is True and ql.get('san_pham')[1].get('nguoi_duyet') == ['Duyệt Hai'] and sp('td-a', hai).get('gia_toi') is False)
    ok('sửa mục khác không mất giá đang chờ', luu(ma='td-a', ten='Thử duyệt A1')[0] == 200 and sp('td-a').get('gia_cho') == 230000)
    ok('duyệt lẫn mã của người khác và của mình: không duyệt mã nào', luu(hai, ma='td-b', gia=95000)[0] == 200 and duyet(ql, ('td-b', 95000), ('td-a', 230000))[0] == 403 and sp('td-b')['gia_duyet'] == 0)
    ok('giá vừa đổi thì không duyệt nhầm', duyet(hai, ('td-a', 215000))[0] == 409)
    ok('người khác duyệt thì giá mới thành giá bán', duyet(hai, ('td-a', 230000))[1] == {'so': 1} and (sp('td-a')['gia'], sp('td-a')['gia_duyet'], sp('td-a').get('gia_cho')) == (230000, 1, None))
    ok('duyệt bình thường không ghi là tự duyệt', 'tự duyệt' not in _nhat_ky(t, 'Duyệt giá'))
    ok('gửi lại giá đang bán là bỏ giá chờ', luu(ma='td-a', gia=250000)[1].get('gia_cho') == 250000 and luu(ma='td-a', gia=230000)[1].get('gia_cho') is None and sp('td-a')['gia'] == 230000)
    luu(ma='td-a', gia=260000)
    ok('bỏ dấu duyệt thì chỉ còn một giá chờ duyệt', luu(hai, ma='td-a', duyet=False)[0] == 200 and (sp('td-a')['gia'], sp('td-a')['gia_duyet'], sp('td-a').get('gia_cho')) == (260000, 0, None) and duyet(ql, ('td-a', 260000))[0] == 403)
    ok('mã đã duyệt không đổi về 0 đồng được', duyet(hai, ('td-a', 260000))[0] == 200 and luu(ma='td-a', gia=0)[0] == 400)
    ok('người bán không duyệt, không sửa giá được', duyet(s1, ('td-b', 95000))[0] == 403 and luu(s1, ma='td-b', gia=1)[0] == 403)
    t.sql("UPDATE san_pham SET gia_boi=NULL WHERE ma='td-b'")
    ok('giá nhập từ trước, không rõ ai đặt, thì vẫn duyệt được', duyet(ql, ('td-b', 95000))[0] == 200)
    t.sql("DELETE FROM san_pham WHERE ma LIKE 'td-%'")


def _phieu(t, hai, id2):
    ok, ql, s1, P = t.ok, t.ql, t.s1, 'nhap_hang/phieu'
    if not t.sql("SELECT 1 FROM sqlite_master WHERE name='nh_phieu'") or ql.get(P)[0] != 200:
        return
    id1 = ql.get('me')[1]['user']['id']
    t.sql("INSERT INTO nh_ncc(id,ten,cho_ngay,toi_thieu) VALUES(901,'Xưởng thử',7,10)")

    def phieu():
        t.sql("UPDATE nh_phieu SET tt='bo' WHERE tt='nhap'")
        t.sql("INSERT INTO nh_phieu(ncc,cho_ngay,toi_thieu,tao_boi,tao_luc) VALUES(901,7,10,?,'2026-01-01T08:00:00')", id1)
        i = t.sql('SELECT MAX(id) FROM nh_phieu')[0][0]
        t.sql("INSERT INTO nh_dong(phieu,ma,goi_y,sl,ton,tb,ngay_het) VALUES(?,'goi',5,5,1,1,1)", i)
        return i, t.sql('SELECT MAX(id) FROM nh_dong')[0][0]
    sua = lambda m, i, d, sl, ban=1, chu='': m.post(P + '/sua', id=i, ban=ban, dong=[dict(id=d, sl=sl)], ghi_chu=chu)  # noqa: E731
    i, d = phieu()
    st, r = ql.post(P + '/duyet', id=i, ban=1)
    ok('người soạn phiếu nhập không tự duyệt khi còn người khác, có nói ai duyệt được', st == 403 and 'Duyệt Hai' in r['loi'], (st, r))
    p = ql.get(P + '/mot', id=i)[1]
    ok('mở phiếu thì màn biết vì sao chưa duyệt được', 'Duyệt Hai' in p.get('duyet_chan', '') and hai.get(P + '/mot', id=i)[1].get('duyet_chan') == '' and 'nguoi_sua' not in p, p.get('duyet_chan'))
    ok('chỉ sửa ghi chú thì chưa phải người sửa phiếu', sua(hai, i, d, 5, chu='gọi trước')[1] == {'ban': 2} and hai.get(P + '/mot', id=i)[1].get('duyet_chan') == '')
    ok('người khác duyệt được', hai.post(P + '/duyet', id=i, ban=2)[0] == 200 and 'tự duyệt' not in _nhat_ky(t, 'Duyệt phiếu đặt hàng'))
    ba, id3 = _them(t, 'Duyệt Ba', 'duyet3', 'quanly')
    i, d = phieu()
    sua(hai, i, d, 9)
    st, r = hai.post(P + '/duyet', id=i, ban=2)
    ok('người sửa số lượng cũng không tự duyệt, câu báo chỉ người chưa đụng phiếu', st == 403 and r['loi'].endswith('Duyệt Ba'), r)
    ok('người bán không duyệt được', s1.post(P + '/duyet', id=i, ban=2)[0] == 403)
    ok('người thứ ba duyệt được', ba.post(P + '/duyet', id=i, ban=2)[0] == 200)
    t.sql('UPDATE users SET active=0 WHERE id IN(?,?)', id2, id3)
    i, d = phieu()
    ok('chỉ còn một người thì được tự duyệt, nhật ký ghi rõ', ql.post(P + '/duyet', id=i, ban=1)[0] == 200 and 'tự duyệt vì không còn ai khác duyệt được' in _nhat_ky(t, 'Duyệt phiếu đặt hàng'))


def _khach(t):
    """Xóa khách: hội thoại Page vẫn giữ tới hết hạn, và hồ sơ cho màn biết giữ bao lâu."""
    from crm import du_an
    c, chat = t.khach(t.ql), 'chat' in du_an.D['ket_noi']
    r = t.ql.get('khach/xem', id=c)[1]
    if not chat:
        return t.ok('dự án không nối Page thì không nói gì về hội thoại', r.get('giu_chat') is None and 'giu_chat' in r)
    from crm.nguon import pk_chat
    t.ok('hồ sơ nói số ngày giữ hội thoại, lấy từ mã', r.get('giu_chat') == pk_chat.GIU, r.get('giu_chat'))
    sdt = t.sql('SELECT phone FROM customers WHERE id=?', c)[0][0]
    t.sql("INSERT INTO chat_hoi(id,page_id,sdt,cap_nhat,can_tai) VALUES('td-h','p',?,date('now','localtime'),0)", sdt)
    t.sql("INSERT INTO chat_tin(id,hoi_id,luc,ben) VALUES('td-t','td-h',datetime('now','localtime'),'khach')")
    t.ok('xóa khách thì hội thoại còn nguyên', t.ql.post('khach/xoa', id=c)[0] == 200 and t.sql("SELECT (SELECT COUNT(*) FROM chat_hoi WHERE id='td-h'),(SELECT COUNT(*) FROM chat_tin WHERE id='td-t')") == [(1, 1)])


def kiem(t):
    _khach(t)
    hai, id2 = _them(t, 'Duyệt Hai', 'duyet2', 'quanly')
    _gia(t, hai, id2)
    _phieu(t, hai, id2)
