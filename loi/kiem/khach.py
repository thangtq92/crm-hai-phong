"""Danh sách khách: nhóm lọc nhanh, đếm, xếp, giá trị mua, chọn cả danh sách, chia khách, xuất theo bộ lọc, tệp mẫu."""
import datetime as dt
import io
import os
import re
import zipfile

from crm.api_khach import NHOM_TT
from crm.core import NGOAI_LE, PIPELINE


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def so_dong(tep):
    return zipfile.ZipFile(io.BytesIO(tep)).read('xl/worksheets/sheet1.xml').decode().count('<row>') - 1


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    ok('mỗi trạng thái nằm đúng một nhóm', sorted(s for *_, ds in NHOM_TT for s in ds) == sorted(PIPELINE + NGOAI_LE))

    # 6 khách của sale1, 1 của sale2, 1 chưa giao
    a = t.khach(name='An Tóc Rụng', hair=['rung'], source='Zalo')
    b = t.khach(name='Bình', source='Zalo')
    c = t.khach(name='Chi')
    m1 = t.da_mua(1, name='Mua Một')
    m2 = t.da_mua(2, name='Mua Hai')
    tc = t.khach(name='Từ Chối')
    t.ghi(tc, 'Từ chối liên hệ', lost_reason='Khác')
    k2 = t.khach(s2, name='Của Hai')
    k0 = ql.post('khach/luu', name='Chưa Giao', phone='0911222333')[1]['id']
    ids = lambda m, **q: [k['id'] for k in m.get('khach', **q)[1]['ds']]  # noqa: E731

    d = ql.get('khach', dem=1)[1]
    n = {x['khoa']: x['tong'] for x in d['nhom']}
    ok('đếm nhóm', n == {'moi': 5, 'tu_van': 0, 'giao': 0, 'mua': 2, 'xu_ly': 0, 'dung': 1} and d['tat_ca'] == d['tong'] == 8, (n, d['tong']))
    d = s1.get('khach', dem=1, nhom='mua')[1]
    ok('sale đếm phần mình; tổng theo nhóm', d['tat_ca'] == 6 and d['tong'] == 2 and {k['id'] for k in d['ds']} == {m1, m2}, d)
    d = ql.get('khach', dem=1, source='Zalo', status='Data mới')[1]
    ok('đếm nhóm theo bộ lọc khác, bỏ qua trạng thái', d['tat_ca'] == 2 and d['tong'] == 2, d['nhom'])
    ok('trạng thái ngoài nhóm thì trống', ql.get('khach', nhom='mua', status='Data mới')[1]['tong'] == 0)
    ok('không gửi dem thì không đếm nhóm', 'nhom' not in ql.get('khach')[1])
    ok('nhóm, cách xếp lạ bị báo lỗi', ql.get('khach', nhom='x')[0] == 400 and ql.get('khach', xep='c.id')[0] == 400)

    gia = {k['id']: (k['so_don'], k['gia_tri']) for k in ql.get('khach')[1]['ds']}
    tong = {i: s for i, s in t.sql("SELECT customer_id,SUM(total) FROM orders WHERE status='Giao thành công' GROUP BY 1")}
    ok('giá trị mua', gia[m1] == (1, tong[m1]) and gia[m2] == (2, 2 * tong[m1]) and gia[a] == (0, 0), gia)
    ok('xếp theo giá trị mua', ids(ql, xep='gia_tri')[:2] == [m2, m1])
    t.sql("UPDATE customers SET created=? WHERE id=?", ng(1) + 'T00:00:00', b)
    ok('xếp theo ngày thêm', ids(ql, xep='moi')[0] == b)
    t.sql("UPDATE tasks SET due=? WHERE customer_id=?", ng(-3), c)
    t.sql("UPDATE tasks SET due=? WHERE customer_id=?", ng(-1), a)
    t.sql("DELETE FROM tasks WHERE customer_id=?", b)
    ds = ids(s1, xep='viec')
    ok('xếp theo việc gần nhất, không có việc thì cuối', ds[:2] == [c, a] and set(ds[-2:]) == {b, tc}, ds)
    ok('lọc việc', set(ids(s1, loc='qua_han')) == {a, c} and ids(s1, loc='khong_lich') == [b] and k2 in ids(ql, loc='hom_nay') and not {a, b, c} & set(ids(ql, loc='hom_nay')))

    # Lọc theo ngày thêm khách (b đang để ngày mai)
    ok('lọc ngày thêm', ids(ql, tu=ng(1), den=ng(1)) == [b] and b not in ids(ql, tu=ng(0), den=ng(0)) and len(ids(ql, tu=ng(0), den=ng(0))) == 7
       and ids(ql, den=ng(-1)) == [] and ql.get('khach', tu='x')[0] == 400)

    # Avatar: mã hợp lệ mới lưu, danh sách và hồ sơ trả lại đúng, nhật ký không lộ mã
    ma = 'ab12' * 6
    ok('mã ảnh lạ bị từ chối', [s1.post('khach/luu', id=a, anh=v)[0] for v in ('../x', 'http://a/b.png', ma + '0')] == [400] * 3)
    ok('lưu ảnh', s1.post('khach/luu', id=a, anh=ma, goc={'anh': ''})[0] == 200 and t.xem(a)['khach']['anh'] == ma)
    d = {k['id']: k for k in s1.get('khach')[1]['ds']}
    ok('danh sách kèm ảnh, xưng hô', d[a]['anh'] == ma and d[b]['anh'] == '' and d[a]['xung_ho'] == 'Chị', d[a])
    ok('ảnh vừa bị người khác đổi thì báo', s1.post('khach/luu', id=a, anh='cd34' * 6, goc={'anh': ''})[0] == 409)
    ok('sale khác không đổi được ảnh', s2.post('khach/luu', id=a, anh='')[0] in (403, 404) and t.xem(a)['khach']['anh'] == ma)
    ok('bỏ ảnh', s1.post('khach/luu', id=a, anh='', goc={'anh': ma})[0] == 200 and t.xem(a)['khach']['anh'] == '')
    ok('nhật ký ghi bằng chữ', not t.sql('SELECT 1 FROM nhat_ky WHERE instr(chi_tiet,?)>0', ma))
    ok('thêm khách kèm ảnh Trung tâm', t.xem(t.khach(s2, name='Có Ảnh', anh='tt:' + ma))['khach']['anh'] == 'tt:' + ma)
    t.sql("DELETE FROM tasks WHERE customer_id=(SELECT id FROM customers WHERE name='Có Ảnh')")
    t.sql("DELETE FROM activities WHERE customer_id=(SELECT id FROM customers WHERE name='Có Ảnh')")
    t.sql("DELETE FROM customers WHERE name='Có Ảnh'")

    # Hồ sơ kèm dòng sản phẩm của đơn; trùng tên nhân viên thì có số khách
    ok('đơn trong hồ sơ có dòng sản phẩm', [g['ma'] for g in t.xem(m1)['don'][0]['dong']] == ['goi', 'xa', 'xit'])
    ok('không trùng tên thì không đếm theo người', ql.get('khach', dem=1)[1]['nv'] == {} and 'nv' not in s1.get('khach', dem=1)[1])
    t.sql("UPDATE users SET name='sale1' WHERE id=?", t.id2)
    ok('trùng tên thì kèm số khách từng người', ql.get('khach', dem=1)[1]['nv'] == {str(t.id1): 6, str(t.id2): 1})
    t.sql("UPDATE users SET name='sale2' WHERE id=?", t.id2)

    p = [ids(ql, trang=i, moi_trang=3) for i in (1, 2, 3)]
    ok('phân trang không lặp, không sót, đúng thứ tự', sum(p, []) == ids(ql) and [len(x) for x in p] == [3, 3, 2], p)

    # Quyền
    ok('sale không lấy được danh sách mã, không giao, không xuất', s1.get('khach', chi_id=1)[0] == 403 and s1.post('khach/giao', ids=[a], owner_id=t.id2)[0] == 403
       and s1.get('xuat/khach')[0] == 403)
    ok('sale lọc theo người khác vẫn chỉ thấy khách mình', k2 not in ids(s1, owner=t.id2) and k0 not in ids(s1, owner=0))
    d = ql.get('khach', chi_id=1, owner=t.id1)[1]
    ok('chọn cả danh sách đang lọc', set(d['ids']) == {a, b, c, m1, m2, tc} and 'ds' not in d, d)
    ok('xuất theo bộ lọc', so_dong(ql.get('xuat/khach', nhom='mua')[1]) == 2 and so_dong(ql.get('xuat/khach')[1]) == 8)

    # Chia lại 6 khách của sale1 (5 còn chăm) cho hai người: sale2 đang giữ 1 -> mỗi người 3 khách còn chăm
    st, d = ql.post('khach/giao', ids=[a, b, c, m1, m2, tc], chia_deu=[t.id1, t.id2])
    chu = dict(t.sql('SELECT owner_id,COUNT(*) FROM customers WHERE dnc=0 GROUP BY 1'))
    ok('chia đều có tính khách đang đem chia', st == 200 and d['so'] == 6 and chu.get(t.id1) == chu.get(t.id2) == 3, (d, chu))
    lech = t.sql("SELECT COUNT(*) FROM tasks k JOIN customers c ON c.id=k.customer_id WHERE k.status='cho' AND k.owner_id<>c.owner_id")[0][0]
    ok('việc đi theo người phụ trách mới', lech == 0)
    ok('giao một người', ql.post('khach/giao', ids=[k0, k0], owner_id=t.id2)[1] == {'so': 1, 'doi': 1} and k0 in ids(s2))
    ok('khách đã xóa thì không giao gì', ql.post('khach/giao', ids=[a, 99999], owner_id=t.id2)[0] == 404)

    st, f = s1.get('nhap/mau')
    st2, kq = s1.goi('POST', '/api/nhap/xem?ten=mau.xlsx', raw=f)
    ok('tệp mẫu đọc lại được, chưa có khách', st == 200 and st2 == 400 and 'chưa có khách' in kq['loi'], kq)

    # Số gõ bằng chữ số toàn khổ không được thành khách thứ hai
    ok('chữ số toàn khổ trong số điện thoại báo lỗi', s1.post('khach/luu', name='Lạ', phone='0' + '９１２０００００１')[0] == 400)
    # Màn 1300: cột phụ càng rộng thì tên và số điện thoại càng bị cắt. Khối @media sau đè khối trước, nên cộng theo giá trị cuối
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'css', 'khach.css'), encoding='utf-8') as g:
        khoi = re.findall(r'@media \(min-width: (\d+)px\)(?: and \(max-width: (\d+)px\))? \{(.*?)\n\}', g.read(), re.S)
    rong = dict(c for tu, den, than in khoi if int(tu) <= 1300 <= int(den or 9999) for c in re.findall(r'\.khach-o-(tt|nv|tien) \{ width: (\d+)px', than))
    ok('laptop nhỏ: ba cột phụ không quá 412px, nhường chỗ cho số điện thoại', len(rong) == 3 and sum(map(int, rong.values())) <= 412, rong)
    # Lẫn đúng một chữ số lạ: bỏ chữ số đó đi thì thành số của người khác, nên phải báo lỗi
    lech = [s for s in ('0162' + '０' + '000001', '9000' + '０' + '00001', '02430' + '０' + '00001') if s1.post('khach/luu', name='Lạ', phone=s)[0] != 400]
    ok('một chữ số lạ lẫn trong số điện thoại báo lỗi, không tự bỏ thành số khác', not lech, lech)
    # Tổng tiền ở tệp nhập: dấu ngăn nghìn không bị hiểu là phần lẻ
    tien = {'969.000': 969000, '1.050.000': 1050000, '1.050.000đ': 1050000, '969,000': 969000, '969000.0': 969000, '969,000.00': 969000, '969.000,00': 969000, '': 0}
    dong = [dict(phone=f'090000090{i}', name='Tiền', delivered=ng(-3), tien=v) for i, v in enumerate(tien)]
    st, d = ql.post('nhap/luu', dong=dong, chia_deu=[t.id1])
    ra = [r[0] for r in t.sql("SELECT total FROM orders WHERE phone LIKE '090000090%' ORDER BY phone")]
    ok('tổng tiền đơn cũ đọc đúng dấu ngăn nghìn', st == 200 and ra == list(tien.values()), ra)
