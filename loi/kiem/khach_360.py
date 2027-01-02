"""Màn 360 độ của một khách: đọc lời khách bằng luật, số liệu gộp, ba việc nên làm có căn cứ, phạm vi xem, link Facebook."""
import datetime as dt
import json
import os
import re


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def _luat_chu(ok):
    from crm import khach_360_chu as k
    ok('đắt có dấu là ngại giá, đặt thì không', k.ngai('Hơi đắt em ạ') == ['gia'] and k.ngai('Chị đặt 2 bộ nhé') == [] and k.ngai('dat 2 bo cho chi') == [] and k.ngai('dat qua em oi') == ['gia'], (k.ngai('Hơi đắt em ạ'), k.ngai('dat qua em oi')))
    ok('nói rõ lý do thì không tính thêm là chưa quyết', k.ngai('Để chị suy nghĩ, phí ship cao') == ['phi'] and k.ngai('Để chị suy nghĩ đã') == ['nghi'], k.ngai('Để chị suy nghĩ, phí ship cao'))
    ok('hỏi người nhà, sợ không vừa', k.ngai('Để chị hỏi chồng') == ['nha'] and k.ngai('Chị sợ chật em ạ') == ['vua'] and k.ngai('Khách chê mặc chật') == ['vua'])
    mau, size = {'đỏ': 'Đỏ', 'xanh': 'Xanh', 'xanh than': 'Xanh than', 'cam': 'Cam', 'hồng': 'Hồng'}, {'m': 'M', 'xl': 'XL'}
    ok('màu: đứng sau chữ màu, hoặc tên rõ', k.tim_mau('Còn màu cam không em', mau) == ['Cam'] and k.tim_mau('lấy chị bộ đỏ', mau) == ['Đỏ'] and k.tim_mau('mau xanh than con khong', mau) == ['Xanh than'], k.tim_mau('mau xanh than con khong', mau))
    ok('màu: tên người, lời cam kết, câu chê thì bỏ', k.tim_mau('Cam kết hàng thật nhé, chị Hồng đây', mau) == [] and k.tim_mau('chị không thích màu đỏ', mau) == [], k.tim_mau('chị không thích màu đỏ', mau))
    ok('size và số đo', k.tim_size('Cho chị size XL', size) == ['XL'] and k.tim_size('size nào vừa', size) == [] and k.so_do('chị cao 1m58 nặng 52kg') == '52kg, 1m58', k.so_do('chị cao 1m58 nặng 52kg'))
    ok('căn cứ không kèm số điện thoại', '0900000123' not in k.che_so('Số chị 0900000123 nhé') and '0900 000 123' not in k.che_so('gọi 0900 000 123'))


def _hoi(t, hid, sdt, tin, muc='am', dau=(), uid=None, ten='Khách thử'):
    """tin: [(ngày lùi, giờ, 'khach'|'shop', chữ)] cũ trước."""
    luc = [f'{ng(-n)}T{g}:00' for n, g, _, _ in tin]
    kh, shop = [l for l, m in zip(luc, tin) if m[2] == 'khach'], [l for l, m in zip(luc, tin) if m[2] == 'shop']
    cho = next((l for l in kh if not shop or l > shop[-1]), '')
    t.sql("INSERT OR IGNORE INTO chat_page(id,ten,bat) VALUES('p9','Page Thử',0)")
    t.sql('INSERT INTO chat_hoi(id,page_id,loai,ten,sdt,cap_nhat,can_tai,khach_luc,shop_luc,cho_tu,dot_tu,muc,dau,uid) VALUES(?,?,?,?,?,?,0,?,?,?,?,?,?,?)',
          hid, 'p9', 'INBOX', ten, sdt, luc[-1], kh[-1], shop[-1] if shop else '', cho, kh[0], muc, json.dumps(list(dau)), uid)
    for i, (l, m) in enumerate(zip(luc, tin)):
        t.sql('INSERT INTO chat_tin(id,hoi_id,luc,ben,chu) VALUES(?,?,?,?,?)', f'{hid}-{i}', hid, l, m[2], m[3])


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    _luat_chu(ok)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'css', 'khach-360.css'), encoding='utf-8') as f:
        ok('kiểu của màn 360 không dùng lớp trần .k3, trùng màu ảnh đại diện (.dd.k3) ở mọi màn', not re.search(r'\.k\d(?![\w-])', f.read()))
    lay = lambda c, m=s1: m.get('khach/360', id=c)
    ma = lambda d: [g['ma'] for g in d['goi_y']]

    # ---------- Khách mới, chưa có gì ----------
    a = t.khach()
    st, d = lay(a)
    ok('khách mới mở được, mọi nhóm số bằng không', st == 200 and d['so']['mua']['don'] == 0 and d['so']['goi']['so'] == 0 and d['so']['hoan']['tl'] is None and d['dien_bien'] == [], d)
    ok('chưa có dữ liệu thì chỉ gợi ý hỏi thêm, có căn cứ', ma(d) == ['hoi_them'] and d['goi_y'][0]['can_cu'][0]['loai'] == 'ho_so', d['goi_y'])
    ok('chưa đủ lần thì không nói bừa giờ hợp', d['gio']['hop'] is None)

    # ---------- Phạm vi ----------
    ok('sale khác, người lạ không xem được', lay(a, s2)[0] == 404 and lay(a, t.la)[0] == 401 and lay(a, ql)[0] == 200)
    ok('mã sai bị chặn', s1.get('khach/360')[0] == 400 and s1.get('khach/360', id='x')[0] == 400 and s1.get('khach/360', id=10**9)[0] == 404)

    # ---------- Mua hàng, hoàn, cuộc gọi ----------
    b = t.khach(lost_reason='', concern='')
    don = []
    for n in (100, 60, 55):
        st, r = t.don(b)
        ok('tạo được đơn', st == 200, r)
        don.append(r['id'])
        if len(don) == 3:
            t.giao(don[-1], st='Đang giao')
        st, kq = t.giao(don[-1]) if len(don) < 3 else t.giao(don[-1], st='Hoàn hàng', reason='Khách chê đắt quá')
        ok('đổi được trạng thái đơn', st == 200, kq)
        t.sql("UPDATE orders SET created=?,delivered=CASE WHEN delivered='' THEN '' ELSE ? END WHERE id=?", ng(-n) + 'T19:30:00', ng(2 - n), don[-1])
    t.sql('UPDATE don_dong SET gia=300000')
    d = lay(b)[1]
    ok('gộp đúng mua và hoàn', (d['so']['mua']['don'], d['so']['hoan']['nhan'], d['so']['hoan']['hoan'], d['so']['hoan']['tl']) == (2, 2, 1, 33), d['so'])
    ok('nhịp mua tính từ hai lần mua', d['so']['mua']['nhip'] == 40, d['so']['mua'])
    ok('món và mức giá lấy từ đơn khách giữ', d['thich']['gia'] == {'thap': 300000, 'cao': 300000, 'giua': 300000} and d['thich']['mon'][0]['so'] == 2 and d['thich']['mon'][0]['can_cu'][0]['id'] in don[:2], d['thich'])
    ok('ba lần đặt buổi tối thì biết giờ hợp', d['gio']['hop'] == 'buổi tối', d['gio'])
    ok('lý do hoàn thành điều khách ngại, bấm về đúng đơn', d['ngai'] and d['ngai'][0]['ten'] == 'Giá' and d['ngai'][0]['con'] and d['ngai'][0]['can_cu'][0]['id'] == don[2], d['ngai'])
    ok('tối đa ba việc, việc nào cũng có căn cứ', len(d['goi_y']) == 3 and all(g['can_cu'] and g['ten'] and g['lam'] for g in d['goi_y']), d['goi_y'])
    ok('gợi ý gỡ điều ngại, tới nhịp mua', 'ngai' in ma(d) and 'moi' in ma(d), ma(d))
    loai = [x['loai'] for x in d['dien_bien']]
    ok('diễn biến đủ đặt, nhận, hoàn, mới trước', loai.count('don') == 5 and loai.count('hoan') == 1 and [x['luc'] for x in d['dien_bien']] == sorted((x['luc'] for x in d['dien_bien']), reverse=True), loai)

    e = t.khach()
    for lui, tt in ((40, 'Giao thành công'), (0, 'Chờ giao')):
        t.sql("""INSERT INTO orders(customer_id,user_id,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered)
            VALUES(?,?,'x',1000,1000,'H','0900000001','x','COD',?,?,?,?)""", e, t.id1, ng(0), tt, ng(-lui) + 'T09:00:00', ng(-lui) if tt == 'Giao thành công' else '')
    m = lay(e)[1]['so']['mua']
    ok('một đơn đã nhận, một đơn đang đi: chưa có nhịp mua', (m['don'], m['nhip']) == (1, None), m)

    c = t.khach()
    t.ghi(c, 'Không nghe máy')
    t.ghi(c, 'Không nghe máy')
    d = lay(c)[1]
    ok('nhỡ hai cuộc liền thì khuyên đổi giờ', 'doi_gio' in ma(d) and d['so']['goi'] == {**d['so']['goi'], 'so': 2, 'nghe': 0}, d['goi_y'])
    t.ghi(c, 'Đã nói chuyện', note='Khách bảo để hỏi chồng')
    d = lay(c)[1]
    ok('lời sale ghi sau cuộc gọi cũng được đọc', 'ngai' in ma(d) and 'doi_gio' not in ma(d) and next(g for g in d['goi_y'] if g['ma'] == 'ngai')['can_cu'][0]['loai'] == 'goi', d['goi_y'])
    t.sql("UPDATE tasks SET due=? WHERE customer_id=? AND status='cho'", ng(-2), c)
    d = lay(c)[1]
    ok('việc trễ hẹn đứng đầu', ma(d)[0] == 'hen_tre' and d['so']['cham']['tre'] == 1, (ma(d), d['so']['cham']))

    # ---------- Sự cố, từ chối ----------
    s1.post('su_co/tao', customer_id=b, product='Dầu gội', occurred=ng(0), severity='Nhẹ', description='Hàng lỗi')
    ok('đang có sự cố thì chỉ lo sự cố, không mời mua', ma(lay(b)[1]) == ['su_co'], ma(lay(b)[1]))
    t.ghi(c, 'Từ chối liên hệ', lost_reason='Khác')
    ok('khách từ chối liên hệ thì không gợi ý gì', lay(c)[1]['goi_y'] == [])
    ma_c = t.khach(phone='0900000888')
    t.sql('INSERT INTO chan_so(phone,created) VALUES(?,?)', '0900000888', ng(0))
    ok('số nằm trong danh sách không liên hệ mà hồ sơ còn mở: cũng không gợi ý', lay(ma_c)[1]['goi_y'] == [] and lay(ma_c)[1].get('tu_choi') is True and not lay(a)[1].get('tu_choi'), ma(lay(ma_c)[1]))

    # ---------- Khách rất nhiều đơn: số đầu màn phải bằng số ở Tổng quan, không dừng ở số dòng đã đọc ----------
    n = t.khach()
    t.sql("""WITH RECURSIVE i(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM i WHERE n<320)
        INSERT INTO orders(customer_id,user_id,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered) SELECT ?,?,'x',1000,1000,'H','0900000001','x','COD',?,'Giao thành công',?,? FROM i""", n, t.id1, ng(-9), ng(-9) + 'T09:00:00', ng(-8))
    t.sql("""WITH RECURSIVE i(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM i WHERE n<310)
        INSERT INTO activities(customer_id,user_id,type,content,result,created) SELECT ?,?,'lien_he','',CASE n%2 WHEN 1 THEN 'Gọi điện: Đã nói chuyện' ELSE 'Gọi điện: Không nghe máy' END,? FROM i""", n, t.id1, ng(-7) + 'T09:00:00')
    d, m = lay(n)[1]['so'], s1.get('khach/xem', id=n)[1]['mua']
    ok('khách 320 đơn: số đơn, số tiền bằng Tổng quan', (d['mua']['don'], d['mua']['tien'], d['mua']['tb']) == (m['so_lan'], m['tong'], 1000) == (320, 320000, 1000), (d['mua'], m))
    ok('khách 310 cuộc gọi: đếm đủ', (d['goi']['so'], d['goi']['nghe']) == (310, 155), d['goi'])

    # ---------- Link Facebook ----------
    luu = lambda v, m=s1: m.post('khach/luu', id=a, link_fb=v)[0]
    ok('nhận link Facebook, tự thêm https', luu('facebook.com/khach.thu') == 200 and lay(a)[1]['link_fb'] == 'https://facebook.com/khach.thu', lay(a)[1]['link_fb'])
    ok('link nơi khác, link chạy mã bị chặn', [luu(v) for v in ('https://facebook.com.xau.vn/a', 'javascript:alert(1)', 'https://a@facebook.com/x', 'https://facebook.com', 'https://facebook.com/a"b', 'https://facebook.com:99/a')] == [400] * 6)
    ok('sale khác không sửa được, xóa trống được', luu('fb.com/x', s2) == 404 and luu('') == 200 and lay(a)[1]['link_fb'] == '')

    if 'chat' in t.kb.get('ket_noi', {}):
        _chat(t, lay, ma)


def _chat(t, lay, ma):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    t.sql('UPDATE san_pham SET mau_sac=?,size=? WHERE ma=?', '["Đỏ","Đen"]', '["M","L"]', 'goi')
    t.sql("INSERT OR REPLACE INTO san_pham(ma,ten,ngan,gia,gia_duyet,mau_sac,size) VALUES('T77','Bộ T77','Bộ T77',250000,1,?,?)", '["Đỏ","Đen"]', '["M","L"]')
    k = t.khach(phone='0900000771')
    _hoi(t, 'h1', '0900000771', [(1, '20:05', 'khach', 'Mẫu T77 giá bao nhiêu em, chị 52kg'), (1, '20:10', 'shop', 'Dạ 250k ạ'), (1, '20:20', 'khach', 'Hơi đắt, còn màu đỏ size M không'), (0, '00:01', 'khach', 'Chốt cho chị 1 bộ')], muc='nong', dau=['chot', 'gia', 'size'])
    st, d = lay(k)
    ok('có hội thoại khớp số', st == 200 and [h['id'] for h in d['hoi']] == ['h1'] and d['hoi'][0]['page'] == 'Page Thử' and d['hoi'][0]['cho'] and d['so']['chat']['tin'] == 3, d['hoi'])
    nhan = lambda m=s1, c=k: m.get('khach/xem', id=c)[1].get('hoi')
    ok('nút Nhắn mở đúng hội thoại', nhan() == {'id': 'h1', 'page': 'Page Thử', 'lien_ket': 'https://pancake.vn/p9?c_id=h1'}, nhan())
    ok('khách chưa nhắn Page thì không có hội thoại để mở', nhan(c=t.khach()) is None)
    kn = t.khach(phone='0900000773')
    _hoi(t, 'hn1', '0900000773', [(3, '08:00', 'khach', 'Chào em')])
    _hoi(t, 'hn2', '0900000773', [(0, '00:01', 'khach', 'Giá bao nhiêu')])
    ok('nhiều hội thoại thì lấy cái mới nhất', nhan(c=kn)['id'] == 'hn2', nhan(c=kn))
    t.sql("UPDATE chat_hoi SET loai='COMMENT' WHERE id='hn2'")
    ok('tin nhắn được ưu tiên hơn bình luận mới hơn', nhan(c=kn)['id'] == 'hn1', nhan(c=kn))
    t.sql("UPDATE chat_hoi SET uid=? WHERE id IN('hn1','hn2')", t.id2)
    ok('hội thoại người khác giữ: sale không nhận được, quản lý vẫn mở được', nhan(c=kn) is None and nhan(ql, kn)['id'] == 'hn1', (nhan(c=kn), nhan(ql, kn)))
    ok('rút màu, size, số đo, món hỏi chưa mua', [d['thich'][x][0]['ten'] for x in ('mau', 'size', 'hoi_mon')] == ['Đỏ', 'M', 'T77'] and d['thich']['so_do']['ten'] == '52kg', d['thich'])
    ok('trả lời tin rồi chốt đơn đứng trước, căn cứ là đúng tin của khách', ma(d)[:2] == ['tra_loi', 'chot'] and d['goi_y'][0]['can_cu'][0]['id'] == 'h1-3' and d['goi_y'][0]['hoi'] == 'h1' and 'địa chỉ' in d['goi_y'][1]['lam'], d['goi_y'])
    ok('ngại giá từ tin nhắn', d['ngai'][0]['ten'] == 'Giá' and d['ngai'][0]['can_cu'][0]['hoi'] == 'h1' and [q['ten'] for q in d['quan_tam']][:1] == ['Size, số đo'] and len(d['quan_tam']) == 3, (d['ngai'], d['quan_tam']))
    ok('diễn biến gộp tin theo ngày', [x['phu'] for x in d['dien_bien'] if x['loai'] == 'tin'][-1] == 'Page Thử: khách 2 tin, cửa hàng 1 tin', d['dien_bien'])
    ok('quá trình đọc không gọi AI', t.sql('SELECT COUNT(*) FROM chat_ai_ngay')[0][0] == 0 and not d['ai_bat'])
    # AI đã đọc sẵn thì dùng lại
    kq = {'muc': 'nong', 'tom_tat': 'Khách muốn lấy T77', 'chot': True, 'mon': [], 'thieu': ['địa chỉ'], 'ban_khoan': 'sợ chật', 'goi_y': 'Dạ chị cho em xin địa chỉ ạ', 'tin_chung': ['h1-3'], 'tin_dia_chi': [], 'gia_bao': 250000}
    t.sql('INSERT INTO chat_ai(hoi_id,luc,den_luc,kq) VALUES(?,?,?,?)', 'h1', ng(0) + 'T00:02:00', ng(0) + 'T00:01:00', json.dumps(kq))
    d = lay(k)[1]
    ok('dùng lại kết quả AI đã đọc', d['hoi'][0]['ai']['tom_tat'] == 'Khách muốn lấy T77' and d['goi_y'][0]['noi'] == kq['goi_y'] and any(n['ten'] == 'Sợ không vừa' for n in d['ngai']), d['goi_y'])
    # Hội thoại người khác giữ: báo có, không lộ nội dung
    _hoi(t, 'h2', '0900000771', [(0, '00:02', 'khach', 'Câu riêng của người khác')], uid=t.id2)
    d = lay(k)[1]
    ok('hội thoại người khác giữ thì chỉ báo số lượng', d['hoi_an'] == 1 and [h['id'] for h in d['hoi']] == ['h1'] and 'Câu riêng' not in json.dumps(d, ensure_ascii=False), d['hoi_an'])
    ok('quản lý xem đủ', len(lay(k, ql)[1]['hoi']) == 2 and lay(k, ql)[1]['hoi_an'] == 0)
    # Vai trò không có màn Tin nhắn thì không thấy hội thoại qua đường này
    ql.post('vai_tro/luu', ten='Chỉ khách', quyen=['khach', 'ghi'])
    vai = next(v['id'] for v in ql.get('vai_tro')[1]['ds'] if v['ten'] == 'Chỉ khách')
    ql.post('nhan_vien/luu', id=t.id1, role=vai)
    d = lay(k)[1]
    ok('không có quyền Tin nhắn thì không thấy gì từ hội thoại', d['hoi'] == [] and d['thich']['hoi_mon'] == [] and d['hoi_an'] == 0 and 'T77' not in json.dumps(d), d['hoi'])
    ok('sale khác vẫn không mở được', lay(k, s2)[0] == 404)
