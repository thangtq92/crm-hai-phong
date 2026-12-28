"""Gợi ý bán kèm: đủ 30 đơn mua chung mới hiện, món bán chạy sẵn không tự thành món bán kèm, bỏ đơn hủy, đơn hoàn, quà tặng, cùng sản phẩm khác màu."""
import json
import time
from datetime import date, timedelta


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    ng = lambda n: (date.today() + timedelta(days=n)).isoformat()
    c, don = t.khach(), []

    def them(so, *ma, tt='Giao thành công', loai='Bán', ngay=-20, sau=()):
        """so đơn giống nhau. ma: mã hàng, hoặc (mã, số đã trả, là quà). sau: dòng ghi thêm."""
        for _ in range(so):
            don.append(dict(id=50000 + len(don), tt=tt, loai=loai, ngay=ng(ngay) + ' 09:00:00',
                            dong=[dict(zip(('ma', 'tra', 'tang'), m if isinstance(m, tuple) else (m, 0, 0))) for m in (*ma, *sau)]))

    hang = {'bk_a': 'Khăn tắm', 'bk_b': 'Bông tắm', 'bk_c': 'Lược gỗ', 'bk_d': 'Túi vải', 'bk_e': 'Móc áo', 'bk_p': 'Món bán chạy', 'bk_q': 'Dây buộc',
            'bk_f1': 'Áo Mây đỏ', 'bk_f2': 'Áo Mây xanh', 'bk_g': 'Gương', 'bk_h': 'Kẹp tóc', 'bk_j': 'Hộp quà', 'bk_k': 'Thiệp', 'bk_l': 'Dép', 'bk_m': 'Tất',
            'bk_r': 'Nón', 'bk_s': 'Ô', 'bk_x': 'Ví', 'bk_y': 'Thắt lưng', 'bk_u': 'Găng tay', 'bk_v': 'Khăn len'}
    t.sql("""INSERT INTO san_pham(ma,ten,ngan,gia,gia_duyet,mau_sac,dang_ban) SELECT key,value,value,100000,1,CASE WHEN key LIKE 'bk_f_' THEN '["Đỏ","Xanh"]' ELSE '[]' END,key<>'bk_m'
             FROM json_each(?)""", json.dumps(hang))
    them(30, 'bk_a', 'bk_b', sau=('bk_b',))      # vừa đủ; hai dòng cùng mã trong một đơn vẫn là một đơn
    them(29, 'bk_a', 'bk_c')                     # thiếu một đơn
    them(29, 'bk_d', 'bk_e')
    them(10, 'bk_d', 'bk_e', tt='Hủy đơn')
    them(10, 'bk_d', 'bk_e', tt='Hoàn hàng')
    them(40, 'bk_p', 'bk_q')                     # đúng bằng mức tình cờ: P có trong khoảng nửa số đơn
    them(40, 'bk_q')
    them(35, 'bk_f1', 'bk_f2')                   # cùng áo, khác màu
    them(35, 'bk_g', ('bk_h', 1, 0))             # món đã trả
    them(35, 'bk_j', ('bk_k', 0, 1))             # quà tặng
    them(35, 'bk_l', 'bk_m')                     # bk_m ngừng bán
    them(15, 'bk_r', 'bk_s', sau=('bk_r', 'bk_s'))
    them(35, 'bk_x', 'bk_y', loai='Đổi')
    them(35, 'bk_u', 'bk_v', ngay=-400)          # quá cũ
    them(360, 'bk_p')
    t.sql("""INSERT INTO orders(id,customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,loai,created,delivered)
             SELECT value->>'id',?,?,100000,100000,'Hoa','0900000001','1 Phố Mẫu','COD',substr(value->>'ngay',1,10),value->>'tt',value->>'loai',value->>'ngay',value->>'ngay' FROM json_each(?)""", c, t.id1, json.dumps(don))
    t.sql("INSERT INTO don_dong(order_id,ma,gia,tra,tang) SELECT d.value->>'id',m.value->>'ma',100000,m.value->>'tra',m.value->>'tang' FROM json_each(?) d, json_each(d.value,'$.dong') m", json.dumps(don))

    ok('chưa đăng nhập thì không xem được', t.la.get('don/ban_kem')[0] == 401)
    st, r = s1.get('don/ban_kem')
    ok('lần đầu trả ngay, không bắt chờ tính', st == 200 and set(r) == {'san', 'kem'}, r)
    for _ in range(100):
        if r['san']:
            break
        time.sleep(0.1)
        r = s1.get('don/ban_kem')[1]
    k = {a: [m for m, _ in ds] for a, ds in r['kem'].items()}
    ok('đủ 30 đơn mua chung thì gợi ý cả hai chiều', r['san'] and k.get('bk_b') == ['bk_a'] and 'bk_b' in k.get('bk_a', []), k)
    ok('phần trăm tính trên đơn có món đang chọn', dict(r['kem']['bk_b'])['bk_a'] == 100 and dict(r['kem']['bk_a'])['bk_b'] == 51, r['kem'])
    ok('29 đơn thì chưa gợi ý', 'bk_c' not in k and 'bk_c' not in k['bk_a'], k)
    ok('đơn hủy, đơn hoàn không được tính', 'bk_d' not in k and 'bk_e' not in k, k)
    ok('món bán chạy sẵn, mua chung chỉ bằng mức tình cờ thì không gợi ý', 'bk_p' not in k and 'bk_q' not in k, k)
    ok('cùng sản phẩm khác màu không phải bán kèm', 'bk_f1' not in k and 'bk_f2' not in k, k)
    ok('món đã trả, quà tặng không tính', not {'bk_g', 'bk_h', 'bk_j', 'bk_k'} & set(k), k)
    ok('không gợi ý món đã ngừng bán', 'bk_l' not in k and k.get('bk_m') == ['bk_l'], k)
    ok('một đơn ghi nhiều dòng cùng mã chỉ là một đơn', 'bk_r' not in k, k)
    ok('đơn đổi hàng, đơn quá một năm không tính', not {'bk_x', 'bk_y', 'bk_u', 'bk_v'} & set(k), k)

    t.sql("UPDATE orders SET status='Hủy đơn' WHERE id>=50000")
    ok('không tính lại theo từng lần đơn đổi, dùng số đã giữ', s1.get('don/ban_kem')[1]['kem'] == r['kem'])
    ok('chỉ có mã hàng và tỷ lệ, không lộ số đơn hay khách', all(set(map(type, g)) == {str, int} and len(g) == 2 for ds in r['kem'].values() for g in ds))
    ok('quản lý lên đơn được cũng xem được', ql.get('don/ban_kem')[0] == 200)
