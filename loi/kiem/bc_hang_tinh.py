"""So hãng vận chuyển theo tỉnh: đúng cách tính tỷ lệ hoàn đang có, đủ mẫu mới gợi ý, thiếu số thì nói thiếu, đúng quyền, chỉ đọc."""
import json

from .pancake import Gia, don_gia, noi
from .pos_ban import ng

P = 'bao_cao/tuy_chinh/hang_tinh'
A, B = 'Hãng Thử A', 'Hãng Thử B'
# (tỉnh ghi ở POS Cake, hãng, đơn giao, đơn hoàn, số ngày giao, phí)
NHOM = (('Đà Nẵng', A, 20, 1, 4, 0), ('Tỉnh Quảng Nam', A, 10, 0, 4, 0), ('Đà Nẵng', B, 20, 12, 2, 25000),  # Quảng Nam nay thuộc Đà Nẵng
        ('Cần Thơ', A, 28, 2, 3, 20000), ('Hậu Giang', B, 26, 4, 3, 30000), ('Huế', A, 25, 0, 2, 20000), ('Huế', B, 3, 2, 2, 20000), ('Cà Mau', A, 3, 0, 2, 20000), ('', A, 1, 0, 2, 0), ('Huế', '', 2, 0, 2, 0))


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    ma, r = ql.get(P)
    if not t.kb.get('ket_noi') and ma == 200:
        ok('chưa có đơn thì trả danh sách trống', r['ds'] == [], r)
    gia, ds = Gia(), []
    for tinh, hang, giao, hoan, ngay, phi in NHOM:
        for i in range(giao + hoan):
            ds.append((don_gia(gia, f'0900000{len(ds) + 100}', 3 if i < giao else 5, tao=-40 * 1440), hang, 30 if (tinh, hang, i) == ('Đà Nẵng', A, 0) else ngay, phi if i else 0))
            ds[-1][0]['shipping_address'].update(province_name=tinh, full_address='1 Phố Mẫu' if tinh else 'nhà cạnh chợ')
    di = [don_gia(gia, f'0900000{900 + i}', 2, tao=-3 * 1440) for i in range(6)]
    for o in di:
        o['shipping_address']['province_name'] = 'Đà Nẵng'
    noi(t, gia)
    ma_crm = dict(t.sql("SELECT ma_ngoai,id FROM orders WHERE nguon='pancake'"))
    for o, hang, ngay, phi in ds:
        i = ma_crm[str(o['id'])]
        t.sql('UPDATE orders SET van_chuyen=?, closed_at=?, delivered=? WHERE id=?', hang, ng(-5) + 'T10:00:00', ng(-5) if o['status'] == 3 else '', i)
        t.sql('UPDATE don_pos SET gui_luc=?, phi_vc=? WHERE order_id=?', ng(-5 - ngay) + 'T20:00:00', phi, i)
    for o in di:
        t.sql('UPDATE orders SET van_chuyen=? WHERE id=?', B, ma_crm[str(o['id'])])
    # Khách của đơn không ghi tỉnh cũng không ghi khu vực: không đoán được tỉnh
    t.sql("UPDATE customers SET area='' WHERE id IN(SELECT customer_id FROM orders WHERE nguon='pancake')")
    truoc = t.sql('SELECT id,van_chuyen,status FROM orders ORDER BY id')
    ky = dict(tu=ng(-29), den=ng(0))
    ma, d = ql.get(P, **ky)
    ok('mở được', ma == 200, d)
    dong = {r['tinh']: r for r in d['ds']}
    o = lambda tinh, hang: next(h for h in dong[tinh]['hang'] if h['ten'] == hang)

    # ---------- Kỳ, phần không tính ----------
    ok('kỳ ngắn thì lấy đủ 90 ngày, nói rõ', (d['tu'], d['den'], d['doi']) == (ng(-89), ng(0), 1), (d['tu'], d['den'], d['doi']))
    ok('kỳ dài thì giữ nguyên', (lambda r: (r['tu'], r['doi']))(ql.get(P, tu=ng(-199), den=ng(0))[1]) == (ng(-199), 0))
    ok('đơn đang giao, chưa ghi hãng, không rõ tỉnh: đếm riêng', (d['dang'], d['khong_hang'], d['khong_tinh']) == (6, 2, 1), d)
    ok('đơn đang giao không lẫn vào ô nào', o('Đà Nẵng', B)['don'] == 32 and sum(r['don'] for r in d['ds']) == len(ds) - 3 == d['tong'] - 3, dong['Đà Nẵng'])

    # ---------- Tỷ lệ, ngày, phí ----------
    ok('tỉnh cũ gộp vào tỉnh mới', set(dong) == {'Đà Nẵng', 'Cần Thơ', 'Huế', 'Cà Mau'} and o('Đà Nẵng', A)['don'] == 31, set(dong))
    ok('tỷ lệ hoàn trên đơn đã có kết quả', (o('Đà Nẵng', A)['tl'], o('Đà Nẵng', B)['tl']) == (3.2, 37.5), dong['Đà Nẵng'])
    tc = ql.get('bao_cao/tuy_chinh', tu=d['tu'], den=d['den'], ch=json.dumps(dict(dong='hang_vc', so=['tl_hoan', 'hoan'], moc='xong')))[1]
    hoan = {h: sum(x['hoan'] for r in d['ds'] for x in r['hang'] if x['ten'] == h) for h in (A, B)}
    ok('số đơn hoàn khớp báo cáo So các hãng', hoan == {r['ten']: r['so']['hoan'] for r in tc['dong'] if r['k']}, (hoan, tc['dong']))
    a = o('Đà Nẵng', A)
    ok('số ngày lấy số giữa, một đơn kẹt lâu không kéo lệch', a['ngay'] == 4 and a['ngay_tb'] > 4 and a['ngay_n'] == 30, a)
    ok('thiếu phí thì để trống, không phải 0', a['phi'] is None and a['phi_n'] == 0 and (o('Đà Nẵng', B)['phi'], o('Đà Nẵng', B)['phi_n']) == (25000, 31), dong['Đà Nẵng'])

    # ---------- Gợi ý ----------
    r = dong['Đà Nẵng']
    ok('lệch rõ thì gợi ý, kèm chỗ yếu của hãng đó', r['kl'] == 'goi_y' and r['nen'] == [A] and r['kem'] == [B] and any('chậm hơn' in c for c in r['luu_y']) and any(c.startswith(f'Thiếu phí của {A}') for c in r['luu_y']), r)
    r = dong['Cần Thơ']
    ok('chênh ít hơn mức dao động thì tương đương, không chọn', r['kl'] == 'tuong_duong' and set(r['nen']) == {A, B} and [h['tl'] for h in r['hang']] == [6.7, 13.3], r)
    r = dong['Huế']
    ok('chỉ một hãng đủ đơn thì chưa so', r['kl'] == 'mot_hang' and not r['nen'] and o('Huế', A)['du'] == 1, r)
    h = o('Huế', B)
    ok('ô ít đơn: chỉ có số đơn, không có tỷ lệ, ngày, phí', (h['don'], h['du'], h['tl'], h['ngay'], h['phi']) == (5, 0, None, None, None), h)
    ok('cả tỉnh ít đơn thì chưa đủ số', dong['Cà Mau']['kl'] == 'chua_du' and not dong['Cà Mau']['nen'], dong['Cà Mau'])
    ok('có gợi ý đứng trước', [r['tinh'] for r in d['ds']] == ['Đà Nẵng', 'Cần Thơ', 'Huế', 'Cà Mau'], list(dong))
    ok('chỉ đọc: không đơn nào đổi hãng, không ghi gì sang POS Cake', t.sql('SELECT id,van_chuyen,status FROM orders ORDER BY id') == truoc and not [g for g in gia.goi if g[1] == 'POST'])

    # ---------- Quyền ----------
    ok('chưa đăng nhập thì không xem được', t.la.get(P)[0] == 401)

    def vai(ten, quyen):
        t.ql.post('vai_tro/luu', ten=ten, quyen=quyen)
        u = 'ht' + str(len(ten))
        t.ql.post('nhan_vien/luu', name=ten, username=u, role=t.sql('SELECT id FROM vai_tro WHERE ten=?', ten)[0][0], active=True, password=t.mk)
        m = type(ql)(t.port)
        m.post('login', username=u, password=t.mk)
        return m, t.sql('SELECT id FROM users WHERE username=?', u)[0][0]
    ok('không có quyền báo cáo thì bị chặn', vai('Chỉ xem đơn', ['don', 'khach', 'xem_het', 'ghi'])[0].get(P)[0] == 403)
    m, uid = vai('Báo cáo của mình', ['don', 'khach', 'bc_doanh_so', 'ghi'])
    t.sql('UPDATE orders SET user_id=NULL WHERE user_id=?', uid)
    ma, r = m.get(P, **ky)
    ok('không xem cả đội: không thấy đơn người khác', ma == 200 and r['ds'] == [] and r['tong'] == r['dang'] == 0, (ma, r))
    t.sql('UPDATE orders SET user_id=? WHERE van_chuyen=? AND status IN(?,?)', uid, B, 'Giao thành công', 'Hoàn hàng')
    ma, r = m.get(P, **ky, owner=t.id1)
    ok('chỉ thấy đơn của mình dù gửi mã người khác, không thấy phí', r['tong'] == 67 and {h['ten'] for g in r['ds'] for h in g['hang']} == {B} and r['phi'] == 0 and all(h['phi'] is None and h['phi_n'] == 0 for g in r['ds'] for h in g['hang']), r)
    ok('ngày sai thì báo lỗi', ql.get(P, tu='2026-13-01')[0] == 400 and s1.get(P)[0] in (200, 403))
