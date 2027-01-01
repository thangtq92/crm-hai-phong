"""Chặn đơn dễ hoàn trước khi gửi: luật, điểm, mọi đường gửi từ CRM, quản lý bỏ qua, số đo và thử ngược. Kiểm theo hành vi, qua HTTP."""
import datetime as dt
import json

from crm import ban_do, don_chan

from .pos_di import Ban
from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

DAU = don_chan.DAU_CHAN


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def ham(t):
    ok, dc, ld = t.ok, don_chan.thieu_dia_chi, don_chan.ly_do_chan
    ra = [dc(x) for x in ('', '  ', '(POS Cake chưa có địa chỉ)', 'Hà Nội', 'huyện Mẫu, tỉnh Mẫu', '1 Phố Mẫu', 'Phường Mẫu, Hà Nội', 'Số 5 đường Mẫu, phường Mẫu, Hà Nội', 'Thôn Mẫu, xã Mẫu, Lạng Sơn', 'Thành phố Lạng Sơn')]
    ok('địa chỉ thiếu tới đâu', ra == [2, 2, 2, 2, 2, 1, 1, 0, 0, 2], ra)
    ra = [bool(ld(n, h, '1 Phố Mẫu')) for n, h in ((0, 0), (0, 1), (0, 2), (3, 2), (4, 2), (9, 3))]
    ok('chặn từ 2 đơn hoàn và từ 40%, chưa biết thì không chặn', ra == [False, False, True, True, False, False], ra)
    ok('thiếu địa chỉ thì chặn dù khách tốt', ld(9, 0, '') == ['đơn thiếu địa chỉ'])
    hn = next(i for i, x in enumerate(ban_do.TEN_TINH) if x == 'Hà Nội') if isinstance(ban_do.TEN_TINH, (list, tuple)) else next(k for k, x in ban_do.TEN_TINH.items() if x == 'Hà Nội')
    nen, du = dict(giua=100, tl=10.0, tinh={hn: 30.0}), 'Số 5 đường Mẫu, phường Mẫu, Hà Nội'
    c = lambda *a: don_chan.cham(*a, nen)[0]
    ra = [c(0, 0, 0, du, 100, None), c(0, 2, 0, du, 100, None), c(0, 0, 1, du, 100, None), c(0, 0, 0, '1 Phố Mẫu', 100, None), c(0, 0, 0, du, 200, None), c(0, 0, 0, du, 100, hn),
          c(2, 0, 0, du, 200, None), c(0, 2, 0, '', 200, hn)]
    ok('cộng điểm từng phần, không xuống dưới 0', ra == [0, 50, 50, 25, 15, 10, 0, 100], ra)
    ly = [x for _, x in don_chan.cham(0, 0, 0, du, 100, hn, nen)[1]]
    ok('lý do theo tỉnh nói rõ tính trong bao nhiêu ngày', ly == [f'Hà Nội hoàn 30%, mức chung 10%, tính {don_chan.NGAY_NEN} ngày qua'], ly)
    ok('ba mức', [don_chan.muc(d) for d in (0, 29, 30, 59, 60)] == ['thap', 'thap', 'nen', 'nen', 'cao'])


def kiem(t):
    ham(t)
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2

    def hay_hoan(n=2):
        """Khách đã hoàn n đơn, gửi khi chưa đủ mức chặn."""
        c = t.khach()
        oid = [t.don(c, them_don=True)[1]['id'] for _ in range(n)]
        for o in oid:
            ok('đơn đầu của số chưa biết thì gửi được', t.giao(o, st='Đang giao')[0] == 200)
            ok('ghi hoàn', t.giao(o, st='Hoàn hàng', reason='Khách không nhận')[0] == 200)
        return c
    moc = lambda: t.sql("SELECT value FROM settings WHERE key='chan_hoan_tu'")
    cong_tac(t, hay_hoan, moc)
    ok('chưa gửi đơn nào thì chưa có mốc', not moc())
    c = hay_hoan()
    ok('gửi đơn đầu tiên thì ghi mốc đo', len(moc()) == 1)
    a, b, d = (t.don(c, them_don=True)[1]['id'] for _ in range(3))
    tt = lambda o: t.sql('SELECT status FROM orders WHERE id=?', o)[0][0]
    rr = lambda o, m=ql: m.get('don/xem', id=o)[1].get('rui_ro_gui') or {}

    # Đơn lẻ
    r = rr(a)
    ok('đơn có điểm, lý do, đang chặn, gợi ý cọc', r.get('chan') == 1 and r['diem'] >= 50 and any('Đã hoàn 2/2' in x for x in r['ly_do']) and r['coc'] == 1, r)
    st, x = t.giao(a, st='Đang giao')
    ok('đơn lẻ bị chặn ở máy chủ, nói rõ lý do', st == 400 and x['loi'].startswith(DAU) and '2/2' in x['loi'] and tt(a) == 'Chờ giao', (st, x))
    ok('quản lý cũng không đi tắt được', t.giao(a, ql, st='Đang giao')[0] == 400)
    ok('gửi kèm cờ lạ không mở được cửa', t.giao(a, st='Đang giao', da_gui=True, chan=0)[0] == 400 and tt(a) == 'Chờ giao')
    # Hàng loạt
    tot = t.don(t.khach())[1]['id']
    for xem in (True, False):
        st, x = s1.post('don/loat', viec='gui', ids=[a, tot], tu={}, hang='Hãng thử', xem=xem)
        ok('gửi loạt: bỏ lại đơn bị chặn, đơn khác vẫn đi', st == 200 and [o['id'] for o in x['xong']] == [tot] and [(o['id'], o.get('chan')) for o in x['bo_qua']] == [(a, 1)], (st, x))
    ok('sau gửi loạt', (tt(a), tt(tot)) == ('Chờ giao', 'Đang giao'))
    # Kết quả gọi khác không mở cửa
    for k in ('khong_nghe', 'hen_lai'):
        s1.post('don/goi', id=a, tt=k, ghi='')
        ok('chưa xác nhận thì chưa gửi được', t.giao(a, st='Đang giao')[0] == 400)
    st, x = s1.post('don/goi', id=a, tt='da_xac_nhan', ghi='')
    ok('đã gọi xác nhận thì hết chặn', st == 200 and x['rui_ro_gui']['chan'] == 0 and x['rui_ro_gui']['qua'] == 'goi' and t.giao(a, st='Đang giao')[0] == 200 and tt(a) == 'Đang giao', x)

    # Danh sách
    ds = lambda m=ql, **q: m.get('don/chan', **q)[1]
    x = ds(s1)
    ok('danh sách phải gọi: đúng đơn, đủ thứ để gọi', {o['id'] for o in x['ds']} == {b, d} and x['chan'] == 2 and all(o['sdt'] and o['vi'] and o['ten'] for o in x['ds']), x)
    ok('người khác không thấy đơn của mình', ds(s2)['tong'] == 0 and ds(s2, ids=str(b))['tong'] == 0 and ds(s2, owner=0)['tong'] == 0)
    x = ds(ql, moi_trang=1, trang=2)
    ok('có phân trang', x['tong'] == 2 and len(x['ds']) == 1 and x['trang'] == 2 and len(ds(ql, ids=f'{b},{tot}')['ds']) == 1, x)
    ok('mã đơn hỏng thì báo lỗi, không sập', ql.get('don/chan', ids='a,b')[0] == 400 and ql.get('don/chan', trang='x')[0] == 400)

    # Bỏ qua
    bo = lambda m, o, l: m.post('don/chan/bo_qua', id=o, ly_do=l)
    ok('nhân viên không bỏ qua được', bo(s1, b, 'Khách đã nhắn xác nhận')[0] == 403 and t.la.post('don/chan/bo_qua', id=b, ly_do='abcdef')[0] == 401)
    ok('không ghi lý do thì không bỏ qua', bo(ql, b, '')[0] == 400 and bo(ql, b, ' . ')[0] == 400 and rr(b)['chan'] == 1)
    st, x = bo(ql, b, 'Khách đã nhắn xác nhận qua Zalo')
    ok('quản lý bỏ qua kèm lý do', st == 200 and x['rui_ro_gui']['qua'] == 'bo_qua', x)
    ok('bỏ qua hai lần, đơn không bị chặn, đơn đã đi', bo(ql, b, 'Khách đã nhắn')[0] == 409 and bo(ql, tot, 'Khách đã nhắn')[0] == 409)
    ok('bỏ qua có ghi lại ai và vì sao', t.sql('SELECT bo_ly_do, bo_boi>0, bo_luc<>"" FROM don_chan WHERE order_id=?'.replace('"', "'"), b)[0] == ('Khách đã nhắn xác nhận qua Zalo', 1, 1)
       and 'qua Zalo' in json.dumps(t.xem(c), ensure_ascii=False))
    ok('bỏ qua xong thì gửi được, đơn khác cùng khách vẫn chặn', t.giao(b, st='Đang giao')[0] == 200 and t.giao(d, st='Đang giao')[0] == 400)

    # Thiếu địa chỉ
    e = t.don(t.khach())[1]['id']
    t.sql("UPDATE orders SET address='' WHERE id=?", e)
    st, x = t.giao(e, st='Đang giao')
    ok('đơn thiếu địa chỉ bị chặn', st == 400 and 'thiếu địa chỉ' in x['loi'], x)
    t.sql("UPDATE orders SET address='1 Phố Mẫu' WHERE id=?", e)
    ok('điền địa chỉ xong thì gửi được, không phải gọi', t.giao(e, st='Đang giao')[0] == 200)
    # Hoàn tác hủy: đơn đã đi thật thì về lại Đang giao, đơn chưa từng đi thì không mượn đường này để lách
    lam = lambda viec, o, **k: ql.post('don/loat', viec=viec, ids=[o], ly_do='Bấm nhầm', **k)[1]
    lam('huy', b, tu={})
    lam('bo_huy', b, tu={str(b): 'Đang giao'})
    ok('hoàn tác hủy đơn đã đi thì không hỏi lại', tt(b) == 'Đang giao', tt(b))
    lam('huy', d, tu={})
    x = lam('bo_huy', d, tu={str(d): 'Đang giao'})
    ok('đơn chưa từng gửi không lách qua hoàn tác hủy', tt(d) != 'Đang giao' and x['bo_qua'], (tt(d), x))
    lam('bo_huy', d, tu={str(d): 'Chờ giao'})
    # Khách mua nhiều, hoàn ít
    k = t.da_mua(4)
    for _ in range(2):
        o = t.don(k, them_don=True)[1]['id']
        t.giao(o, st='Đang giao')
        t.giao(o, st='Hoàn hàng', reason='Khách không nhận')
    ok('hoàn 2 trong 6 đơn thì không chặn', t.giao(t.don(k, them_don=True)[1]['id'], st='Đang giao')[0] == 200)

    # Số đo
    ok('nhân viên không xem số đo cả đội', s1.get('don/chan/do')[0] == 403)
    t.giao(a, st='Giao thành công')
    t.giao(b, st='Hoàn hàng', reason='Khách không nhận')
    st, x = ql.get('don/chan/do')
    ok('đo trước, sau và kết quả đơn đã gọi, đã bỏ qua', st == 200 and x['moc'] == ng(0) and x['du_thang'] is False and x['sau']['gui'] > 0 and x['sau']['dang'] > 0
       and x['qua']['goi']['nhan'] == 1 and x['qua']['goi']['tl'] == 0 and x['qua']['bo_qua']['hoan'] == 1 and x['qua']['bo_qua']['tl'] == 100, x)
    s = x['sau']
    ok('tỷ lệ chỉ tính đơn đã có kết quả', s['tl'] == round(s['hoan'] * 100 / (s['hoan'] + s['nhan']), 1) and s['gui'] == s['nhan'] + s['hoan'] + s['dang'], s)
    ok('thử ngược lấy mọi đơn đã kết thúc', x['thu']['tong'] == s['nhan'] + s['hoan'], x['thu'])
    f = [t.don(c, them_don=True)[1]['id'] for _ in range(3)]
    ds_cu = [r[0] for r in t.sql("SELECT id FROM orders WHERE customer_id=? AND status='Hoàn hàng' ORDER BY id", c)]
    for i, o in enumerate(ds_cu[:2]):
        t.sql('UPDATE orders SET created=?, closed_at=? WHERE id=?', ng(-60 + i) + 'T08:00:00', ng(-50 + i) + 'T08:00:00', o)
    t.sql("UPDATE orders SET status='Hoàn hàng', created=?, closed_at=? WHERE id=?", ng(-20) + 'T08:00:00', ng(-15) + 'T08:00:00', f[0])
    st, y = ql.get('don/chan/do')
    # Khách này có 2 đơn hoàn đầu lên cùng đợt (chưa biết gì lúc lên), rồi 3 đơn lên sau khi đã hoàn 2
    ok('thử ngược chỉ dùng lịch sử có trước khi lên đơn', (y['thu']['chan']['so'], y['thu']['chan']['hoan']) == (3, 2) and sum(m['so'] for m in y['thu']['muc']) == y['thu']['tong'], y['thu'])
    if cho_phep(t):
        pos(t)


def cong_tac(t, hay_hoan, moc):
    """Mặc định tắt: đơn dễ hoàn vẫn gửi, vẫn có điểm. Chỉ người có quyền mới bật. Ra khỏi hàm thì chặn đang bật."""
    ok, ql, s1 = t.ok, t.ql, t.s1
    dat = lambda m, v: m.post('don/chan/bat', bat=v)
    c = hay_hoan()
    a, b, d = (t.don(c, them_don=True)[1]['id'] for _ in range(3))
    r = s1.get('don/xem', id=a)[1]['rui_ro_gui']
    ok('mặc định tắt: có điểm và gợi ý, không chặn', r['chan'] == 0 and r['diem'] >= 50 and r['vi'] and r['coc'] == 1, r)
    x = ql.get('don/chan')[1]
    ok('mặc định tắt: danh sách chỉ là nên gọi', x['bat'] is False and x['chan'] == 0 and x['tong'] == 3, x)
    x = s1.post('don/loat', viec='gui', ids=[b], tu={}, hang='Hãng thử', xem=False)[1]
    ok('mặc định tắt: gửi lẻ, gửi loạt đều đi', t.giao(a, st='Đang giao')[0] == 200 and [o['id'] for o in x['xong']] == [b], x)
    ok('tắt thì không ghi mốc, không ghi đo', not moc() and not t.sql('SELECT 1 FROM don_chan') and ql.get('don/chan/do')[1]['bat'] is False)
    ok('không có quyền thì không bật được', dat(s1, True)[0] == 403 and dat(t.la, True)[0] == 401)
    ok('giá trị lạ thì báo lỗi', all(dat(ql, v)[0] == 400 for v in ('true', 1, None, [])) and ql.get('don/chan')[1]['bat'] is False)
    st, x = dat(ql, True)
    ok('bật thì chặn ngay', st == 200 and x['bat'] is True and s1.get('don/xem', id=d)[1]['rui_ro_gui']['chan'] == 1 and t.giao(d, st='Đang giao')[0] == 400, x)
    dat(ql, True)
    ok('bật lại lần nữa thì không ghi thêm nhật ký', t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Bật chặn đơn dễ hoàn'")[0][0] == 1)
    dat(ql, False)
    ok('tắt lại thì gửi được', t.giao(d, st='Đang giao')[0] == 200 and t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Tắt chặn đơn dễ hoàn'")[0][0] == 1)
    dat(ql, True)


def pos(t):
    """Dự án đẩy đơn sang nơi bán: chặn ở lúc tạo đơn bên đó và ở Đi đơn."""
    ok, ql, s1 = t.ok, t.ql, t.s1
    gia = GiaGhi()
    gia.them_bt('AO', 'Đỏ', 'M', ton=100)
    noi_day(t, gia)
    ql.post('di-don/dong_bo')
    b = Ban(t, gia)
    H = next(h for h in ql.get('di-don/hang')[1]['hang'] if h['tk'])
    gui = lambda o, m=s1: m.post('di-don/gui', ids=[o], hang=H['id'], tk=H['tk'][0]['id'])[1]

    def xau(o, nhan=1, hoan=3):
        s = t.sql('SELECT c.phone FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.id=?', o)[0][0]
        t.sql('INSERT OR REPLACE INTO pos_sdt(sdt,nhan,hoan) VALUES(?,?,?)', s, nhan, hoan)
        return s

    o = b.len()
    xau(o)
    x = s1.post('di-don/xem', ids=[o])[1]
    ok('Đi đơn: màn xem trước nói đơn bị chặn', not x['duoc'] and x['bo_qua'][0].get('chan') == 1 and x['bo_qua'][0]['vi'].startswith(DAU), x)
    x = gui(o)
    ok('Đi đơn: gửi thẳng cũng không lọt', not x.get('xong') and x['bo_qua'][0]['vi'].startswith(DAU) and not b.sap(o), x)
    s1.post('don/goi', id=o, tt='da_xac_nhan', ghi='')
    gui(o)
    ok('gọi xong thì đi được', cho(lambda: b.sap(o)), t.sql('SELECT tt,loi FROM pos_di WHERE order_id=?', o))
    ok('có ghi lại để đo', t.sql("SELECT vi<>'' AND gui_luc<>'' FROM don_chan WHERE order_id=?", o)[0][0] == 1)

    # Khách hay hoàn lên đơn mới: giữ lại, chưa tạo bên nơi bán
    c, sdt = b.khach()
    t.sql('INSERT OR REPLACE INTO pos_sdt(sdt,nhan,hoan) VALUES(?,?,?)', sdt, 0, 2)
    m = lambda: t.don(c, them_don=True, phone=sdt, receiver='Nhận', dong=[dict(ma='AO', so_luong=1, mau_sac='Đỏ', size='M')])[1]['id']
    o1, o2 = m(), m()
    ok('đơn bị giữ, chưa sang nơi bán', cho(lambda: b.day(o1)[1] == b.day(o2)[1] == 'loi') and b.day(o1)[2].startswith(DAU) and not b.pos(o1), b.day(o1))
    x = s1.post('dong-bo/gui_lai', ids=[o1])
    ok('bấm gửi lại không lách được', x[1].get('bo_qua') and x[1]['bo_qua'][0]['vi'].startswith(DAU) and b.day(o1)[1] == 'loi', x)
    s1.post('don/goi', id=o1, tt='da_xac_nhan', ghi='')
    ok('gọi xong thì tự sang nơi bán', b.sang(o1), b.day(o1))
    ql.post('don/chan/bo_qua', id=o2, ly_do='Khách đã chuyển khoản đủ')
    ok('quản lý bỏ qua thì tự sang nơi bán', b.sang(o2), b.day(o2))
    # Tắt công tắc: đơn đang giữ tự sang nơi bán
    o4 = m()
    ok('đơn mới lại bị giữ', cho(lambda: b.day(o4)[1] == 'loi') and b.day(o4)[2].startswith(DAU), b.day(o4))
    st, x = ql.post('don/chan/bat', bat=False)
    ok('tắt chặn thì đơn đang giữ chạy tiếp', st == 200 and x['tha'] >= 1 and b.sang(o4), (x, b.day(o4)))
    ql.post('don/chan/bat', bat=True)
    # Nơi bán chỉ cảnh báo, không có số đơn: chưa biết tỷ lệ nên không chặn
    c, sdt = b.khach()
    t.sql('INSERT OR REPLACE INTO pos_sdt(sdt,nhan,hoan,canh_bao) VALUES(?,?,?,?)', sdt, 0, 0, 1)
    o3 = m()
    r = s1.get('don/xem', id=o3)[1].get('rui_ro_gui') or {}
    ok('số chỉ bị cảnh báo thì không chặn, vẫn cộng điểm', b.sang(o3) and r.get('chan') == 0 and r['diem'] >= 50 and r['coc'] == 1, (b.day(o3), r))
