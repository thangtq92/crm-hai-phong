"""Năm việc ngày đầu và kết quả tuần đầu của công ty thuê: tự đánh dấu từ dữ liệu thật, mẫu không tính, số tuần đầu bằng đúng màn Báo cáo, dự án thường không có."""
import datetime as dt
import os

from crm import du_an
from crm import ngay_dau as N

NAY = dt.date.today()
ng = lambda n: (NAY + dt.timedelta(days=n)).isoformat()  # noqa: E731


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    ok('dự án thường: không có cờ, không có đường gọi', 'ngay_dau' not in ql.get('meta')[1]['du_an'] and ql.get('ngay_dau')[0] == ql.get('tuan_dau')[0] == ql.post('ngay_dau/an', phan='viec', an=True)[0] == 404)
    if du_an.DV:
        return
    ql.get('viec', muc='can_lam')
    ok('dự án thường: mở Việc hôm nay không ghi gì thêm', N.DA_XEM not in t.sql("SELECT tuy_chon FROM users WHERE role='quanly'")[0][0])
    qid = ql.get('me')[1]['user']['id']
    t.sql('DELETE FROM san_pham')
    t.sql('UPDATE users SET mau=1 WHERE id<>?', qid)
    t.mo_lai(CRM_DU_AN=t.du_an, HP_KHACH='cong-ty-thu')
    t.sql('DELETE FROM san_pham')  # dự án khai sẵn hàng thì lúc mở lại máy tự nạp
    xong = lambda: {v['khoa'] for v in ql.get('ngay_dau')[1]['viec'] if v['xong']}  # noqa: E731
    d = ql.get('ngay_dau')[1]
    ok('mới tinh: đủ năm việc đúng thứ tự, chưa việc nào xong', [v['khoa'] for v in d['viec']] == ['nguoi', 'khach', 'san_pham', 'don', 'viec'] and not xong() and d['tuan'] is None and not d['co_khach'], d)
    ok('có cờ cho màn', ql.get('meta')[1]['du_an'].get('ngay_dau') is True and 'ngay_dau' not in s1.get('meta')[1]['du_an'])
    ok('nhân viên không xem, không ẩn được', {s1.get('ngay_dau')[0], s1.get('tuan_dau')[0], s1.post('ngay_dau/an', phan='viec', an=True)[0]} == {403})

    # Dữ liệu mẫu đủ cả năm thứ: vẫn chưa việc nào xong
    luc = NAY.isoformat() + 'T00:00:01'
    for i in range(6):
        t.sql("INSERT INTO customers(name,phone,mau,created,updated) VALUES(?,?,1,?,?)", f'Mẫu {i}', f'000000{i:04d}', luc, luc)
    m = t.sql('SELECT MAX(id) FROM customers')[0][0]
    don = "INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,created) VALUES(?,?,1000,1000,'x','0','x','COD','2026-01-01',?)"
    t.sql(don, m, qid, luc)
    t.sql("INSERT INTO san_pham(ma,ten,gia,gia_duyet) VALUES('mau-1','Áo (mẫu)',1000,1)")
    t.sql("INSERT INTO nhat_ky(viec,created) VALUES('Nhập khách từ tệp',?)", luc)
    ql.get('viec', muc='can_lam')
    ok('dữ liệu mẫu không tính là đã làm', not xong(), xong())

    # Từng việc thật, xong việc nào thì chỉ việc đó đổi
    t.sql('DELETE FROM nhat_ky WHERE viec=?', N.NHAP_TEP)
    t.sql('UPDATE users SET mau=0 WHERE id=?', t.id1)
    ok('thêm người', xong() == {'nguoi'}, xong())
    t.sql("UPDATE san_pham SET ten='Áo thật',gia_duyet=0 WHERE ma='mau-1'")
    ok('có hàng mà chưa duyệt giá: nhân viên chưa bán được nên chưa xong, màn nói còn chờ duyệt', xong() == {'nguoi'} and ql.get('ngay_dau')[1]['cho_duyet'] is True, ql.get('ngay_dau')[1])
    for cot, sai, dung in (('gia', 0, 1000), ('dang_ban', 0, 1)):
        t.sql(f"UPDATE san_pham SET gia_duyet=1, {cot}={sai} WHERE ma='mau-1'")
        ok(f'duyệt rồi mà {cot}=0 thì vẫn chưa bán được', xong() == {'nguoi'}, xong())
        t.sql(f"UPDATE san_pham SET gia_duyet=0, {cot}={dung} WHERE ma='mau-1'")
    st, kq = ql.post('san_pham/duyet', ds=[{'ma': 'mau-1', 'gia': 1000}])
    ok('bấm duyệt giá ở màn Sản phẩm là xong, hết nhắc chờ duyệt', st == 200 and xong() == {'nguoi', 'san_pham'} and ql.get('ngay_dau')[1]['cho_duyet'] is False, (kq, xong()))
    ok('sản phẩm mẫu đã đổi tên là hàng thật', xong() == {'nguoi', 'san_pham'}, xong())
    a = t.khach(ql)
    ok('một khách gõ tay chưa phải là nạp khách cũ', xong() == {'nguoi', 'san_pham'}, xong())
    ql.get('viec', loai='goi')
    ok('màn Lịch gọi chung đường không tính là xem Việc hôm nay', 'viec' not in xong())
    s1.get('viec', muc='can_lam')
    ok('nhân viên xem không tính cho chủ', 'viec' not in xong())
    ql.get('viec', muc='can_lam')
    ok('chủ mở Việc hôm nay', xong() == {'nguoi', 'san_pham', 'viec'}, xong())
    ok('tùy chọn khác còn nguyên', ql.post('tuy_chon', dong=50)[0] == 200 and 'viec' in xong() and ql.get('me')[1]['user']['tuy_chon']['dong'] == 50)
    st, kq = ql.post('nhap/luu', dong=[dict(name='Khách cũ', phone='0900111222')], chia_deu=[], source='')
    ok('nạp từ tệp', st == 200 and xong() == {'nguoi', 'san_pham', 'viec', 'khach'}, (kq, xong()))
    t.sql('UPDATE nhat_ky SET viec=? WHERE viec=?', 'khác', N.NHAP_TEP)
    for _ in range(N.TAY - 3):
        t.khach(ql)
    ok('dưới mức gõ tay thì chưa', 'khach' not in xong())
    b = t.khach(ql)
    ok('đủ mức gõ tay thì xong', 'khach' in xong())

    ok('ẩn rồi hiện lại', ql.post('ngay_dau/an', phan='viec', an=True)[0] == 200 and ql.get('ngay_dau')[1]['viec'] == [] and ql.post('ngay_dau/an', phan='viec', an=False)[0] == 200 and len(ql.get('ngay_dau')[1]['viec']) == 5)
    ok('dữ liệu gửi sai bị chặn', all(ql.post('ngay_dau/an', **b_)[0] == 400 for b_ in ({}, {'phan': 'x', 'an': True}, {'phan': ['viec'], 'an': True}, {'phan': 'viec', 'an': 1})))
    t.sql(don.replace('COD', 'CK'), a, qid, luc)
    t.sql('UPDATE orders SET cu=1 WHERE customer_id=?', a)
    ok('đơn cũ nhập từ tệp không phải đơn đầu tiên', 'don' not in xong())
    t.sql('UPDATE orders SET cu=0 WHERE customer_id=?', a)
    ok('đủ năm việc thì tự ẩn', ql.get('ngay_dau')[1]['viec'] == [], ql.get('ngay_dau')[1])

    # Tuần đầu
    with open(os.path.join(os.path.dirname(N.__file__), 'mau_kho.py'), encoding='utf-8') as f:
        ok('nhận hàng mẫu đúng như lúc xóa dữ liệu mẫu', N.HANG_MAU in f.read())
    ok('chưa tới ngày thứ 7: chỉ nói ngày mở', ql.get('tuan_dau')[1] == {'mo_tu': ng(N.TUAN - 1)}, ql.get('tuan_dau')[1])
    dau = lambda lui: t.sql('UPDATE nhat_ky SET created=? WHERE id=(SELECT MIN(id) FROM nhat_ky)', ng(-lui) + 'T08:00:00')  # noqa: E731
    dau(5)
    ok('ngày thứ 6 chưa mời', ql.get('ngay_dau')[1]['tuan'] is None and 'mo_tu' in ql.get('tuan_dau')[1])
    dau(6)
    ok('ngày thứ 7 thì mời, tính tới hôm nay', ql.get('ngay_dau')[1]['tuan'] == {'tu': ng(-6), 'den': ng(0), 'tron': False}, ql.get('ngay_dau')[1])
    t.sql('UPDATE tasks SET due=? WHERE customer_id=?', ng(-2), b)     # quá hẹn: coi như không còn hẹn
    c = t.khach(ql)
    t.sql('UPDATE customers SET dnc=1 WHERE id=?', c)
    ngoai = t.khach(ql)
    t.sql('UPDATE customers SET created=? WHERE id=?', ng(-8) + 'T09:00:00', ngoai)
    t.ghi(a, 'Đã nói chuyện', ql)

    def khop(ten):
        k = ql.get('tuan_dau', moi_trang=100)[1]
        r = ql.get('bao_cao', tu=k['tu'], den=k['den'])[1]
        ds = ql.get('bao_cao/khach_hang/ds', tu=k['tu'], den=k['den'], loai='pheu', khoa=1, moi_trang=100)[1]
        g = k['chua_goi']
        ok(ten + ': số bằng màn Báo cáo', (k['khach'], k['da_goi'], k['so_don'], k['co_mau']) == (r['tong']['data_moi'], r['tong']['da_lien_he'], r['tong']['so_don'], r['co_mau']) and k['da_goi'] == 1, (k, r['tong']))
        ok(ten + ': danh sách chưa gọi bằng chênh lệch của Báo cáo', g['tong'] == k['khach'] - k['da_goi'] == len(g['ds']) and {x['id'] for x in g['ds']} == {x['id'] for x in ds['ds']}, (g['tong'], ds['tong']))
        return k, g
    k, g = khop('ngày thứ 7')
    ok('lẫn mẫu thì nói ra', k['co_mau'] is True)
    the = {x['id']: x for x in g['ds']}
    ok('khách ngoài tuần đầu, khách đã gọi không có trong danh sách', ngoai not in the and a not in the)
    het = {i for i, x in the.items() if not x['dnc'] and x['hen'] < ng(0)}
    ok('đếm khách không có lịch hẹn, không tính khách không liên hệ', g['khong_hen'] == len(het) and b in het and c not in het, (g['khong_hen'], het))
    ok('khách không có hẹn đứng trước, khách không liên hệ đứng cuối', {x['id'] for x in g['ds'][:len(het)]} == het and g['ds'][-1]['id'] == c)
    p = ql.get('tuan_dau', moi_trang=2, trang=2)[1]['chua_goi']
    ok('phân trang ở máy chủ', [x['id'] for x in p['ds']] == [x['id'] for x in g['ds'][2:4]] and p['tong'] == g['tong'])
    ok('không đổi được kỳ từ trình duyệt', ql.get('tuan_dau', tu='2020-01-01', den=ng(0))[1]['tu'] == ng(-6))
    dau(20)
    t.sql('UPDATE customers SET created=? WHERE id IN(?,?)', ng(-16) + 'T09:00:00', a, b)
    k, _ = khop('đã qua tuần đầu')
    ok('qua tuần đầu thì chốt đúng bảy ngày', (k['tu'], k['den'], k['tron'], k['khach']) == (ng(-20), ng(-14), True, 2), k)
    ok('ẩn lời mời, trang vẫn mở được', ql.post('ngay_dau/an', phan='tuan', an=True)[0] == 200 and ql.get('ngay_dau')[1]['tuan'] is None and 'tu' in ql.get('tuan_dau')[1])
    ql.post('ngay_dau/an', phan='tuan', an=False)
    t.sql("UPDATE san_pham SET ten='Áo (mẫu)' WHERE ma='mau-1'")  # một việc chưa xong, để biết danh sách ẩn vì đã lâu
    dau(N.THOI_NHAC - 1)
    ok('ngày 30 còn hiện', len(ql.get('ngay_dau')[1]['viec']) == 5 and ql.get('ngay_dau')[1]['tuan'])
    dau(N.THOI_NHAC)
    ok('công ty đã chạy lâu thì thôi hiện cả hai', (ql.get('ngay_dau')[1]['viec'], ql.get('ngay_dau')[1]['tuan']) == ([], None))
    ok('gói màn tải sau, chỉ gọi khi có cờ', ql.co_man('tuan-dau') and 'nd-ds' not in ql.ma_giao_dien() and os.path.isfile(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'ngay-dau.js')))
