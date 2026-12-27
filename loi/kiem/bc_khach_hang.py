"""Báo cáo Khách hàng và Hiệu quả: số trên ca tính tay, khớp bao_cao, danh sách khớp con số, quyền."""
import datetime as dt

NAY = dt.date.today()


def ng(n, gio='09:00:00'):
    return f'{NAY + dt.timedelta(days=n)}T{gio}'


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    ky = dict(tu=ng(-300)[:10], den=ng(0)[:10])

    def kh(ngay, m=None, **k):
        c = t.khach(m, **k)
        t.sql('UPDATE customers SET created=? WHERE id=?', ng(ngay), c)
        return c

    def lien(c, luc, kq, nv=None):
        t.sql("INSERT INTO activities(customer_id,user_id,type,result,created) VALUES(?,?,'lien_he',?,?)", c, nv or t.id1, kq, luc)

    def don(c, tao, nhan=None, tien=500000, tt=None, cu=0):
        tt = tt or ('Giao thành công' if nhan is not None else 'Chờ giao')
        t.sql("""INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,cu)
            VALUES(?,?,?,?,'A','0','x','COD',?,?,?,?,?)""", c, t.id1, tien, tien, ng(tao)[:10], tt, ng(tao, '10:00:00'), ng(nhan)[:10] if nhan is not None else '', cu)

    # A: mua 2 lần, lần đầu 70 ngày trước, lần hai sau đó 50 ngày. B: 1 lần 2,5 triệu cách 10 ngày. C: 1 lần cách 60 ngày. D: 1 lần cách 120 ngày. E: đơn cũ cách 200 ngày
    a = kh(-80, source='TikTok', hair=['rung', 'kho'], age='45', area='Đông Anh, Hà Nội', xung_ho='Cô')
    b = kh(-20, source='TikTok', hair=['rung'], age='1990', area='TP. Hà Nội', xung_ho='Anh')
    c = kh(-65, source='Zalo', area='TP. Bắc Giang')
    d = kh(-125, source='Zalo')
    e = kh(-210, source='Zalo')
    f = kh(-5, source='Lạ', lost_reason='Giá cao')     # đơn hủy: không phải chốt
    g = kh(-40)                                        # chưa ai gọi, 40 ngày: lâu chưa liên hệ
    h = kh(-3, s2, source='Zalo')                      # của sale 2
    don(a, -72, -70)
    don(a, -22, -20)
    don(b, -12, -10, 2500000)
    don(c, -62, -60)
    don(d, -122, -120)
    don(e, -200, -200, 300000, cu=1)
    don(f, -4, tt='Hủy đơn')
    lien(a, ng(-80, '11:00:00'), 'Gọi điện: Không nghe máy')
    lien(a, ng(-75), 'Gọi điện: Đã nói chuyện')
    lien(b, ng(-20, '13:00:00'), 'Zalo: Đã gửi tin nhắn')
    lien(f, ng(-5, '10:00:00'), 'Gọi điện: Khách hẹn gọi lại')
    for x in (c, d, e):
        lien(x, ng(-1), 'Gọi điện: Đã nói chuyện')

    r, bc = ql.get('bao_cao/khach_hang', **ky)[1], ql.get('bao_cao', **ky)[1]
    n = r['nay']
    ok('khách mới, chốt khớp bao_cao', (n['moi'], n['chot']) == (8, 4) == (bc['tong']['data_moi'], bc['tong']['chot']), n)
    ok('đã mua, mua lại từng lần khớp bao_cao', n['da_mua'] == 5 == bc['tong']['khach_da_mua'] and sum(o['so'] for o in r['so_lan'][1:]) == 1 == bc['tong']['khach_mua_lai'], r['so_lan'])
    ok('vòng đời', n['vong_doi'] == (1000000 + 2500000 + 500000 + 500000 + 300000) // 5, n)
    ok('khách mua lại trong kỳ', n['mua_lai'] == 1, n)
    ok('nhóm khách', {o['khoa']: o['so'] for o in r['nhom']} == dict(tot=2, moi=0, nhac=1, sap=1, nguoi=1), r['nhom'])
    ok('theo thời gian cộng đủ, nguồn lạ và trống vào Khác', sum(sum(o['so']) for o in r['thoi_gian']['loat']) == 8 and sum(r['thoi_gian']['loat'][-1]['so']) == 2, r['thoi_gian'])
    chia = {k: {o['ten']: o['so'] for o in v} for k, v in r['chia'].items()}
    ok('nguồn khớp bao_cao', chia['nguon'] == {o['name']: o['data_moi'] for o in bc['theo_nguon']}, chia['nguon'])
    ok('tuổi, giới, khu vực', chia['tuoi'].get('40–49') == 1 and chia['tuoi'].get('30–39') == 1 and chia['gioi']['Nam'] == 1 and chia['khu_vuc'].get('Hà Nội') == 2
       and chia['khu_vuc'].get('Bắc Giang') == 1, chia)
    if 'hair' in t.truong:
        ok('tóc nhiều nhãn', chia['nhom_khach'].get('Rụng / tóc thưa') == 2 and chia['nhom_khach'].get('Chưa hỏi') == 6, chia['nhom_khach'])
    ok('lý do khớp bao_cao', chia['ly_do'] == {o['name']: o['so'] for o in bc['ly_do']} == {'Giá cao': 1}, chia['ly_do'])
    ql_ = {o['thang']: o['o'] for o in r['quay_lai']['hang']}
    gop = [[sum(o[i][j] for o in ql_.values()) for j in (0, 1)] for i in range(6)]
    # đủ 30 ngày: a c d e; 60: a c d e (c đúng 60 ngày); 90: d e; 180: e. Chỉ a mua lại, sau 50 ngày
    ok('quay lại chỉ tính khách đã đủ ngày', gop == [[4, 0], [4, 1], [2, 0], [2, 0], [1, 0], [1, 0]], gop)
    ok('lâu chưa liên hệ', {o['khoa']: o['so'] for o in r['lau']} == {30: 1, 60: 1, 90: 0, 180: 0} and n['lau'] == 2, r['lau'])
    ok('trạng thái cộng đủ', sum(x[1] for o in r['trang_thai'] for x in o['ds']) == 8, r['trang_thai'])

    # Danh sách khớp từng con số
    def ds(m=ql, **k):
        return m.get('bao_cao/khach_hang/ds', **ky, **k)
    lech = [(loai, o['ten']) for loai, v in r['chia'].items() for o in v if ds(loai=loai, khoa=o['ten'])[1].get('tong') != o['so']]
    lech += [(loai, o['ten']) for loai in ('nhom', 'so_lan', 'lau') for o in r[loai] if ds(loai=loai, khoa=o['khoa'])[1].get('tong') != o['so']]
    ok('danh sách đúng bằng số trên báo cáo', not lech, lech)
    ok('danh sách đúng khách', [o['id'] for o in ds(loai='nhom', khoa='sap')[1]['ds']] == [d] and {o['id'] for o in ds(loai='lau', khoa=30)[1]['ds']} == {g})
    p = ds(loai='nguon', khoa='Zalo', moi_trang=3, trang=2)[1]
    ok('danh sách phân trang', p['tong'] == 4 and len(p['ds']) == 1, p)
    ok('loại lạ, khóa lạ báo lỗi', ds(loai='x')[0] == 400 and ds(loai='pheu', khoa='99')[0] == 400 and ds(loai='lau', khoa='x')[0] == 400)

    # Hiệu quả
    t.sql("DELETE FROM tasks")
    for han, tt, xong, tre in ((-5, 'xong', -5, 0), (-5, 'xong', -6, 0), (-5, 'xong', -3, 0), (-5, 'xong', -5, 1), (-5, 'cho', None, 0), (0, 'cho', None, 0), (-5, 'huy', None, 0), (-5, 'huy', None, 1)):
        t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,status,done_at,tre,created) VALUES(?,?,'goi','x',?,?,?,?,?)", a, t.id1, ng(han)[:10], tt, ng(xong) if xong is not None else None, tre, ng(-9))
    q, bc = ql.get('bao_cao/hieu_qua', **ky)[1], ql.get('bao_cao', **ky)[1]
    n = q['nay']
    ok('phễu khớp bao_cao, thêm bước mua lại', n['pheu'][:6] == [o['so'] for o in bc['pheu']] and n['pheu'][6] == 1, (n['pheu'], bc['pheu']))
    ok('khách rơi từng bước bấm ra đúng số', all(ds(loai='pheu', khoa=i)[1]['tong'] >= n['pheu'][i - 1] - n['pheu'][i] for i in range(1, 7)) and ds(loai='pheu', khoa=1)[1]['tong'] == 2)
    # gọi đầu: a 2 giờ, b 4, f 1, c d e nhiều ngày -> đứng giữa (thứ 4 trong 6) là c: 64 ngày
    ok('đến cuộc gọi đầu', n['gio_goi'] == 64 * 24 and n['da_goi'] == 6 and [o['so'] for o in q['goi_dau']] == [0, 2, 1, 0, 3, 2], (n, q['goi_dau']))
    # đơn đầu: a 8 ngày 1 giờ, b 8, c 3, d 3 (đều thêm 1 giờ); e là đơn cũ nên không tính
    ok('đến đơn đầu', n['don_dau'] == 4 and n['gio_don'] == 8 * 24 + 1 and [o['so'] for o in q['don_dau']] == [0, 2, 0, 2, 0, 0], (n, q['don_dau']))
    ok('số lần chạm trước khi chốt', [o['so'] for o in q['cham']] == [3, 1, 0, 0, 0, 0], q['cham'])
    ok('cuộc gọi chỉ tính gọi điện', (n['cuoc'], n['nghe']) == (6, 5) and sum(o[2] for o in q['gio']) == 6 and sum(o[3] for o in q['gio']) == 5, q['gio'])
    ok('đúng hẹn: trễ, dời, bỏ không tính; hôm nay chưa làm chưa tính', (n['viec'], n['dung']) == (6, 2) and q['hen'][0]['tre'] == 2, q['hen'])
    ok('chốt theo nguồn', {o['ten']: (o['so'], o['chot']) for o in q['chot']['nguon']}.get('TikTok') == (2, 2), q['chot'])
    ok('mốc sau bán đủ các mốc của dự án', [o['khoa'] for o in q['moc']] == [*(n for n in sorted(map(int, ql.get('meta')[1]['moc_cskh'])) if n), None], q['moc'])

    # Lọc nhân viên và quyền
    ok('lọc theo người phụ trách', ql.get('bao_cao/khach_hang', **ky, owner=t.id2)[1]['nay']['moi'] == 1 and ds(loai='nguon', khoa='Zalo', owner=t.id2)[1]['ds'][0]['id'] == h)
    ok('sale chưa được cấp quyền thì bị chặn', all(s1.get(p_, **ky)[0] == 403 for p_ in ('bao_cao/khach_hang', 'bao_cao/hieu_qua')) and ds(s1, loai='nguon', khoa='Zalo')[0] == 403)
    ok('chưa đăng nhập bị chặn', t.la.get('bao_cao/khach_hang')[0] == 401)
    _cap_quyen(t, ky, h)


def _cap_quyen(t, ky, h):
    """Vai trò được xem báo cáo nhưng không xem cả đội: chỉ thấy khách của mình dù gửi owner người khác. Kiểm thẳng hàm, khỏi phụ thuộc màn phân quyền."""
    import sqlite3

    from crm.bc_hieu_qua import hieu_qua
    from crm.bc_khach_hang import ds_sau_so, khach_hang
    from crm.core import Ctx, Loi
    db = sqlite3.connect(t.db_path)
    db.row_factory = sqlite3.Row

    def goi(f, quyen, **k):
        return f(Ctx(db, dict(id=t.id2, role='sale', quyen=set(quyen)), {}, {**ky, 'owner': str(t.id1), **k}, None, ''))
    q = {'khach', 'bc_khach_hang', 'bc_hieu_qua'}
    t.ok('không xem cả đội thì chỉ thấy phần mình', goi(khach_hang, q)['nay']['moi'] == 1 == goi(hieu_qua, q)['nay']['moi']
         and [o['id'] for o in goi(ds_sau_so, q, loai='nguon', khoa='Zalo')['ds']] == [h])
    try:
        goi(ds_sau_so, q - {'khach'}, loai='nguon', khoa='Zalo')
        t.ok('không có quyền Khách hàng thì không ra danh sách', False)
    except Loi as e:
        t.ok('không có quyền Khách hàng thì không ra danh sách', e.code == 403)
    db.close()
