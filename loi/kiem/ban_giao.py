"""Bàn giao cuối ca: soạn đúng việc đang dở, giao, nhận, từ chối, giao nối tiếp, chuông; không đổi người phụ trách khách."""
import datetime as dt
import sqlite3

from crm import bao_tin

NAY = dt.date.today()
ng = lambda n: (NAY + dt.timedelta(days=n)).isoformat()  # noqa: E731


def kiem(t):
    ok, ql, s1, s2, i1, i2 = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2
    luc = lambda gio: (dt.datetime.now() - dt.timedelta(hours=gio)).isoformat(timespec='seconds')  # noqa: E731

    def viec(c, ten, due, gio='', kind='goi', uid=i1):
        t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,gio,created) VALUES(?,?,?,?,?,?,?)", c, uid, kind, ten, due, gio, luc(0))
        return t.sql('SELECT MAX(id) FROM tasks')[0][0]

    def tin(khoa):
        d = sqlite3.connect('file:' + t.db_path.replace('\\', '/') + '?mode=ro', uri=True, timeout=10)
        d.row_factory = sqlite3.Row
        try:
            kq = bao_tin.tat_ca(d, {})
        finally:
            d.close()
        ok('bao tin không hỏng phần nào', kq['hong'] == [], kq['hong'])
        return {u: x['tieu_de'] if 'tieu_de' in x else str(x) for x in kq['tin'] if x['khoa'].startswith(khoa) for u in x['ai']}
    man = lambda m: m.get('ban_giao')[1]  # noqa: E731

    c = [t.khach(s1, name=f'Khách ca {i}') for i in range(6)] + [t.khach(s2, name='Khách sale2')]
    t.sql("UPDATE tasks SET status='huy'")
    d = man(s1)
    ok('không còn gì thì phiếu trống', d['soan'] == {'cho': [], 'don': [], 'hen': [], 'tre_lau': 0, 'du': {}} and d['nhan'] == d['giao'] == [], d)
    ok('người nhận được ca: có màn Việc hôm nay, không có chính mình', i2 in [n['id'] for n in d['nguoi']] and i1 not in [n['id'] for n in d['nguoi']], d['nguoi'])

    # ---------- Soạn ----------
    v0, v1, v2, v3 = viec(c[0], 'Gọi lại khách', ng(0)), viec(c[1], 'Gọi trễ', ng(-2)), viec(c[2], 'Hẹn tư vấn', ng(0), '23:58'), viec(c[2], 'Hẹn mai', ng(1), '09:00')
    viec(c[3], 'Trễ lâu', ng(-9)), viec(c[3], 'Ngày mai không giờ', ng(1)), viec(c[3], 'Sự cố', ng(0), kind='su_co'), viec(c[6], 'Của sale2', ng(0), uid=i2)
    o1, o2 = t.don(c[4])[1]['id'], t.don(c[5])[1]['id']
    t.sql("UPDATE tasks SET status='huy' WHERE id>? AND title NOT IN('Trễ lâu')", v3 + 4)
    t.sql('UPDATE orders SET eta=? WHERE id=?', ng(-1), o1)
    s = man(s1)['soan']
    ok('khách đang chờ: việc hôm nay và trễ ít ngày, không kéo việc trễ lâu, sự cố, việc người khác', [m['khoa'] for m in s['cho']] == [f't{v1}', f't{v0}'] and s['tre_lau'] == 1, s)
    ok('đơn kẹt: chỉ đơn quá ngày hẹn giao', [m['khoa'] for m in s['don']] == [f'o{o1}'] and 'Quá ngày hẹn' in s['don'][0]['viec'] and o2 not in [m['order_id'] for m in s['don']], s['don'])
    ok('lịch hẹn: việc có giờ hôm nay và ngày mai', [m['khoa'] for m in s['hen']] == [f't{v2}', f't{v3}'], s['hen'])
    ok('lịch hẹn ghi rõ ngày: phiếu đọc qua nửa đêm vẫn đúng', all(f'{n[8:]}/{n[5:7]}' in m['viec'] and 'hôm nay' not in m['viec'] and 'ngày mai' not in m['viec'] for n, m in zip((ng(0), ng(1)), s['hen'])), s['hen'])

    # ---------- Giao ----------
    muc = [dict(khoa=f't{v0}', ghi_chu='Khách bận trưa'), dict(khoa=f't{v2}'), dict(khoa=f'o{o1}')]
    giao = lambda m=s1, **k: m.post('ban_giao/giao', **{**dict(nhan_id=i2, ghi_chu='Trông giúp', muc=muc), **k})  # noqa: E731
    ok('chỉ giao được mục của mình', giao(s2, nhan_id=i1)[0] == 409 and giao(muc=[dict(khoa='t999999')])[0] == 409)
    ok('phải chọn người khác, có mục hoặc lời dặn', giao(nhan_id=i1)[0] == 400 and giao(nhan_id=99999)[0] == 400 and giao(muc=[], ghi_chu='')[0] == 400 and giao(muc='x')[0] == 400 and giao(muc=['x'])[0] == 400)
    st, d = giao()
    p1 = d.get('id')
    ok('giao được', st == 200, d)
    ok('đang có phiếu chờ thì không giao phiếu nữa', giao()[0] == 400)
    ok('chuông báo người nhận', list(tin('ban_giao_')) == [i2])
    n = man(s2)['nhan'][0]
    ok('trước khi nhận: thấy việc, chưa thấy số điện thoại', n['tt'] == 'cho' and len(n['muc']) == 3 and all(m['phone'] == '' for m in n['muc']) and n['muc'][0]['ghi_chu'] == 'Khách bận trưa', n)
    ok('người ngoài phiếu không nhận, không rút được', s1.post('ban_giao/nhan', id=p1, nhan=True)[0] == 404 and s2.post('ban_giao/rut', id=p1)[0] == 404 and ql.post('ban_giao/nhan', id=p1, nhan=True)[0] == 404)
    ok('chưa nhận thì chưa làm mục', s2.post('ban_giao/muc', id=n['muc'][0]['id'], kq='x')[0] == 404)

    # ---------- Từ chối, rút ----------
    ok('từ chối phải có lý do', s2.post('ban_giao/nhan', id=p1, nhan=False)[0] == 400 and s2.post('ban_giao/nhan', id=p1, nhan=False, ly_do='Nghỉ ốm')[0] == 200)
    ok('chuông báo người giao, thấy lý do', list(tin('ban_giao_')) == [i1] and man(s1)['giao'][0]['ly_do'] == 'Nghỉ ốm')
    p2 = giao()[1]['id']
    ok('giao lại thì hết báo từ chối', list(tin('ban_giao_')) == [i2])
    ok('rút lại', s1.post('ban_giao/rut', id=p2)[0] == 200 and s2.post('ban_giao/nhan', id=p2, nhan=True)[0] == 409 and tin('ban_giao_') == {})

    # ---------- Nhận ----------
    p3 = giao()[1]['id']
    ok('nhận', s2.post('ban_giao/nhan', id=p3, nhan=True)[0] == 200 and s2.post('ban_giao/nhan', id=p3, nhan=True)[0] == 409 and tin('ban_giao_') == {})
    n = man(s2)['nhan'][0]
    ok('nhận rồi thấy số điện thoại', n['tt'] == 'nhan' and all(m['phone'] for m in n['muc']), n)
    ok('không đổi người phụ trách khách, người giữ việc', t.sql('SELECT DISTINCT owner_id FROM customers WHERE id IN(?,?,?)', c[0], c[2], c[4]) == [(i1,)] and t.sql('SELECT owner_id FROM tasks WHERE id=?', v0) == [(i1,)])
    ok('hồ sơ khách vẫn khóa khi dự án chưa bật mở tạm', s2.get('khach/xem', id=c[0])[0] == 404 and man(s2)['mo_khach'] == 0)
    m0 = n['muc'][0]['id']
    ok('ghi đã làm: vào lịch sử khách, việc giữ nguyên', s2.post('ban_giao/muc', id=m0, kq='')[0] == 400 and s2.post('ban_giao/muc', id=m0, kq='Khách hẹn chiều')[0] == 200 and s2.post('ban_giao/muc', id=m0, kq='nữa')[0] == 400
       and t.sql("SELECT user_id FROM activities WHERE customer_id=? AND content LIKE '%Khách hẹn chiều%'", c[0]) == [(i2,)] and t.sql('SELECT status FROM tasks WHERE id=?', v0) == [('cho',)])
    t.giao(o1)
    ok('đơn giao xong ở chỗ khác thì mục tự hiện đã xong', [m['da'] for m in man(s2)['nhan'][0]['muc']] == [1, 0, 1], man(s2)['nhan'])
    t.sql("UPDATE tasks SET gio='00:01' WHERE id=?", v2)
    ok('tới giờ hẹn: nhắc cả người đang giữ ca', i2 in tin('toi_gio_ca') and i1 in tin('toi_gio'))

    # ---------- Quyền mở hồ sơ tạm ----------
    t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('ban_giao_mo_khach','1')")
    ok('bật thì mở đúng khách trong phiếu, khách khác vẫn khóa', s2.get('khach/xem', id=c[0])[0] == 200 and s2.get('khach/xem', id=c[1])[0] == 404)

    # ---------- Giao nối tiếp ----------
    s = man(s2)['soan']
    ok('mục chưa làm của ca trước có trong bản soạn', [m['khoa'] for m in s['hen'] if m.get('ca_truoc')] == [f't{v2}'], s)
    st, d = s2.post('ban_giao/giao', nhan_id=ql.get('me')[1]['user']['id'], ghi_chu='', muc=[dict(khoa=f't{v2}')])
    ok('giao tiếp cho người thứ ba', st == 200 and ql.post('ban_giao/nhan', id=d['id'], nhan=True)[0] == 200, d)
    ok('mục cũ khép là đã giao tiếp', t.sql("SELECT tt FROM ban_giao_muc WHERE phieu_id=? AND khoa=?", p3, f't{v2}') == [('chuyen',)])

    # ---------- Hết ca ----------
    ok('kết thúc ca', s2.post('ban_giao/xong', id=p3)[0] == 200 and s2.post('ban_giao/xong', id=p3)[0] == 409 and man(s2)['nhan'] == [])
    ok('hết ca thì hồ sơ khóa lại, số điện thoại ẩn', s2.get('khach/xem', id=c[0])[0] == 404 and all(m['phone'] == '' for m in s2.get('ban_giao/phieu', id=p3)[1]['muc']) and all(m['phone'] for m in s1.get('ban_giao/phieu', id=p3)[1]['muc']))
    ok('giao tiếp khách của ca trước không giữ lại được số điện thoại', s2.get('ban_giao/phieu', id=d['id'])[1]['muc'][0]['phone'] == '' and ql.get('ban_giao/phieu', id=d['id'])[1]['muc'][0]['phone'] != '')
    p5 = giao(muc=[dict(khoa=f't{v1}')])[1]['id']
    s2.post('ban_giao/nhan', id=p5, nhan=True)
    t.sql('UPDATE ban_giao SET han=? WHERE id=?', luc(1), p5)
    ok('quá giờ tự khép', man(s2)['nhan'] == [] and s2.get('khach/xem', id=c[1])[0] == 404 and s2.get('ban_giao/phieu', id=p5)[1]['tt'] == 'het_han')

    # ---------- Sổ phiếu ----------
    so = s1.get('ban_giao/so', moi_trang=2)[1]
    ok('sổ phiếu phân trang; sale chỉ thấy phiếu của mình, quản lý thấy cả đội', so['tong'] == 4 and len(so['ds']) == 2 and ql.get('ban_giao/so')[1]['tong'] == 5, so)
    t.khach(ql)
    ok('không đọc được phiếu của hai người khác', s1.get('ban_giao/phieu', id=d['id'])[0] == 404 and ql.get('ban_giao/phieu', id=p3)[0] == 200)
    ok('xóa khách thì mục đi theo', ql.post('khach/xoa', id=c[0])[0] in (200, 400) and (t.sql('SELECT 1 FROM customers WHERE id=?', c[0]) or not t.sql('SELECT 1 FROM ban_giao_muc WHERE customer_id=?', c[0])))
