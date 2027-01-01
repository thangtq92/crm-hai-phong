"""Tin dự án đưa lên chuông (crm/bao_tin.py): đúng người, đúng lúc, không lộ danh tính khách, hết việc thì hết tin."""
import datetime as dt
import json
import sqlite3
import time

from crm import bao_tin, du_an


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    idql, i1, i2 = ql.get('me')[1]['user']['id'], t.id1, t.id2
    nay = dt.date.today().isoformat()
    luc = lambda phut: (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')  # noqa: E731

    def hoi(moc=None):
        d = sqlite3.connect('file:' + t.db_path.replace('\\', '/') + '?mode=ro', uri=True, timeout=10)
        d.row_factory = sqlite3.Row
        try:
            return bao_tin.tat_ca(d, moc or {})
        finally:
            d.close()

    def tin(kq, khoa):
        return {u: x for x in kq['tin'] if x['khoa'] == khoa for u in x['ai']}
    ok('không vào được bằng đường thường', ql.goi('GET', '/noi-bo/bao-tin')[0] in (403, 404))
    d = hoi()
    ok('dữ liệu trống: không tin, không phần nào hỏng', d['tin'] == [] and d['su_kien'] == [] and d['hong'] == [], d)

    # ---------- Khách mới được chia ----------
    c = [t.khach(ql) for _ in range(3)] + [t.khach(s1)]
    ok('lần đầu chỉ lấy mốc, không dội chuyện cũ', hoi()['su_kien'] == [])
    moc = hoi()['moc']
    t.sql('UPDATE customers SET owner_id=? WHERE id IN(?,?)', i1, c[0], c[1])
    for i in (c[0], c[1]):
        t.sql("INSERT INTO activities(customer_id,user_id,type,content,created) VALUES(?,?,'he_thong','Giao cho sale1',?)", i, idql, luc(0))
        t.sql("INSERT INTO activities(customer_id,user_id,type,content,created) VALUES(?,?,'he_thong','Giao cho sale1, gọi ngày 1/1 (chia khách đợt 2)',?)", i, idql, luc(0))
    t.sql("INSERT INTO activities(customer_id,user_id,type,content,created) VALUES(?,?,'he_thong','Giao cho sale1',?)", c[3], i1, luc(0))
    d = hoi(moc)
    ok('gộp số khách theo người, một khách hai dòng nhật ký chỉ tính một, tự nhận thì không báo', [(x['ai'], x['n']) for x in d['su_kien']] == [([i1], 2)], d['su_kien'])
    ok('hỏi lại không báo lại', hoi(d['moc'])['su_kien'] == [])
    ok('khôi phục bản sao cũ thì đặt lại mốc', hoi({'nk': 10 ** 9})['su_kien'] == [])

    # ---------- Khách chưa ai nhận ----------
    t.sql('UPDATE customers SET owner_id=NULL WHERE id=?', c[2])
    ok('vừa vào thì chưa báo', 'chua_nhan' not in {x['khoa'] for x in hoi()['tin']})
    t.sql('UPDATE customers SET created=? WHERE id=?', luc(95), c[2])
    d = tin(hoi(), 'chua_nhan')
    ok('chờ quá 15 phút: chỉ người có quyền giao khách', set(d) == {idql} and '1 giờ' in d[idql]['nd'], d)
    t.sql('UPDATE customers SET created=? WHERE id=?', luc(5 * 1440), c[2])
    ok('khách tồn từ lâu không báo mỗi ngày', not tin(hoi(), 'chua_nhan'))

    # ---------- Tới giờ, đầu ngày ----------
    t.sql('DELETE FROM tasks')
    viec = lambda cu, due, gio='': t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,gio,created) VALUES(?,?,'goi','Gọi',?,?,?)", cu, i1, due, gio, luc(0))  # noqa: E731
    viec(c[0], nay, '00:00')
    viec(c[1], (dt.date.today() - dt.timedelta(days=2)).isoformat())
    viec(c[1], (dt.date.today() + dt.timedelta(days=1)).isoformat(), '00:01')
    if dt.datetime.now().hour < 23:
        viec(c[0], nay, (dt.datetime.now() + dt.timedelta(minutes=40)).strftime('%H:%M'))
    if dt.datetime.now().strftime('%H:%M') < '23:49':  # sát nửa đêm thì phần này cố ý im
        d = tin(hoi(), 'toi_gio')
        ok('chỉ việc đã tới giờ hẹn, trong 10 phút tới', set(d) == {i1} and len(d[i1]['ids']) == 1 and '00:00' in d[i1]['nd'], d)
        viec(c[0], nay, '00:02')
        d = tin(hoi(), 'toi_gio')[i1]
        ok('một khách hai việc hẹn giờ: báo một khách, vẫn đủ hai việc', d['tieu'].startswith('1 khách tới giờ hẹn') and len(d['ids']) == 2, d)
        t.sql("DELETE FROM tasks WHERE gio='00:02'")
    d = hoi()['dau_ngay']
    ok('tin đầu ngày đếm việc hôm nay và việc quá hạn', len(d) == 1 and d[0]['ai'] == [i1] and d[0]['tieu'].startswith('Hôm nay bạn có ') and '1 việc quá hạn' in d[0]['nd'], d)

    # ---------- Phiếu chấm ----------
    t.sql("INSERT INTO scores(user_id,call_date,created) VALUES(?,?,?)", i2, nay, luc(0))
    ok('phiếu chưa xem báo người được chấm', set(tin(hoi(), 'phieu_cham')) == {i2})
    t.sql('UPDATE scores SET seen_at=?', luc(0))
    ok('xem rồi thì hết tin', not tin(hoi(), 'phieu_cham'))

    # ---------- POS Cake ----------
    if du_an.D['ket_noi'].get('pancake') is not None:
        o = [t.don(c[0])[1]['id'], t.don(c[1])[1]['id'], t.don(c[3])[1]['id']]
        for i, tt, loi in ((0, 2, 'Khách không nghe máy'), (1, 4, '')):
            t.sql("INSERT INTO don_pos(order_id,shop,ma,tt_goc,loi_giao) VALUES(?,'1',?,?,?)", o[i], str(o[i]), tt, loi)
            t.sql("UPDATE orders SET status='Đang giao' WHERE id=?", o[i])
        d = tin(hoi(), 'don_vuong')
        ok('đơn vướng: sale của khách và quản lý', set(d) == {i1, idql} and len(d[i1]['ids']) == 2 and d[i1]['tieu'].startswith('1 đơn giao chưa được'), d)
        # Đơn chưa ai liên hệ, để Trung tâm tính 2 giờ làm việc rồi báo trưởng nhóm
        c0 = t.sql('SELECT phone FROM customers WHERE id=?', c[0])[0][0]
        t.sql('UPDATE don_pos SET loi_giao=?,hut_luc=? WHERE order_id=?', luc(200), luc(150), o[0])
        t.sql("UPDATE activities SET created=? WHERE customer_id=? AND type='lien_he'", luc(4000), c[0])  # lần gọi chốt đơn là từ trước khi giao
        cho = lambda: [i[0] for i in hoi()['cuu']['ds']]  # noqa: E731
        k = hoi()['cuu']
        ok('đơn giao lỗi chưa ai gọi: gửi đúng lúc hụt, không gửi đơn đang hoàn về', [i[0] for i in k['ds']] == [o[0]] and abs((dt.datetime.fromisoformat(k['ds'][0][1]) - dt.datetime.fromisoformat(luc(150))).total_seconds()) < 5, k)
        ok('trưởng nhóm là người chia khách, quản lý không tính là người trực gọi', idql in k['truong'] and i1 not in k['truong'] and i1 in k['sale'] and idql not in k['sale'] and hoi()['nhan']['cuu_tre'] == k['truong'], k)
        goi = lambda tt, phut: t.sql('INSERT INTO don_goi(order_id,tt,user_id,luc) VALUES(?,?,?,?)', o[0], tt, i1, luc(phut))  # noqa: E731
        goi('da_xac_nhan', 170)
        ok('gọi từ trước lần hụt này thì chưa tính', cho() == [o[0]])
        goi('khong_nghe', 100)
        ok('đã gọi mà khách không nghe máy: có người liên hệ rồi, không báo', cho() == [])
        goi('chua', 90)
        ok('bấm nhầm rồi đặt lại Chưa gọi thì lại tính là chưa ai gọi', cho() == [o[0]])
        t.sql("INSERT INTO activities(customer_id,user_id,type,content,created) VALUES(?,?,'he_thong','Đổi địa chỉ',?)", c[0], i1, luc(60))
        ok('nhật ký tự ghi của máy không phải là liên hệ', cho() == [o[0]])
        if 'chat' in du_an.D['ket_noi']:
            t.sql("INSERT INTO chat_hoi(id,page_id,loai,sdt,shop_luc) VALUES('hcuu','p','INBOX',?,?)", c0, luc(151))
            ok('nhắn khách trước lần hụt thì chưa tính', cho() == [o[0]])
            t.sql("UPDATE chat_hoi SET shop_luc=? WHERE id='hcuu'", luc(50))
            ok('người của cửa hàng đã nhắn sau lần hụt: không báo', cho() == [])
            t.sql("DELETE FROM chat_hoi WHERE id='hcuu'")
        if du_an.luat().goi_cuu_luc():  # Msmile: màn Hoàn hàng ghi kết quả gọi ở vận đơn
            t.sql("UPDATE orders SET ma_vd='VDCUU' WHERE id=?", o[0])
            t.sql("INSERT INTO van_don(ma_vd,ngay,cuu_ghi,cuu_luc) VALUES('VDCUU',?,'chiều gọi',?)", nay, luc(50))
            ok('màn riêng: mới ghi chú, chưa có kết quả gọi thì chưa tính', cho() == [o[0]])
            t.sql("UPDATE van_don SET cuu_tt='Không nghe máy' WHERE ma_vd='VDCUU'")
            ok('màn riêng: đã ghi kết quả gọi thì không báo', cho() == [])
            t.sql("UPDATE van_don SET cuu_luc=? WHERE ma_vd='VDCUU'", luc(170))
            ok('màn riêng: kết quả từ trước lần hụt này thì chưa tính', cho() == [o[0]])
        t.sql("INSERT INTO activities(customer_id,user_id,type,content,created) VALUES(?,?,'lien_he','Gọi điện',?)", c[0], i1, luc(40))
        ok('ghi liên hệ ở khách cũng tính là đã gọi', cho() == [])
        t.sql('UPDATE don_pos SET hut_luc=? WHERE order_id=?', luc(5), o[0])
        ok('hãng giao lại rồi hụt nữa: phải gọi lại', cho() == [o[0]])
        dong = lambda *ds: t.sql('UPDATE don_pos SET hanh_trinh=? WHERE order_id=?', json.dumps([[luc(p), 'x', '', ma] for p, ma in ds]), o[0])  # noqa: E731
        dong((5, 'undeliverable'), (90, 'undeliverable'), (300, 'out_for_delivery'))
        ok('hãng chỉ ghi thêm dòng Tồn, chưa đi giao lại: cuộc đã gọi vẫn tính', cho() == [])
        dong((5, 'undeliverable'), (30, 'undeliverable'), (300, 'out_for_delivery'))
        ok('dòng Tồn ghi thêm không làm đồng hồ chạy lại', hoi()['cuu']['ds'][0][1] <= luc(29), hoi()['cuu'])
        dong((5, 'undeliverable'), (10, 'out_for_delivery'), (90, 'undeliverable'), (300, 'out_for_delivery'))
        ok('có đi giao lại rồi mới hụt: tính từ lần hụt mới', cho() == [o[0]] and hoi()['cuu']['ds'][0][1] > luc(9), hoi()['cuu'])
        t.sql('UPDATE don_pos SET giao_lai=1 WHERE order_id=?', o[0])
        ok('hãng đang tự giao lại thì chưa cần gọi', len(tin(hoi(), 'don_vuong')[i1]['ids']) == 1)
        ok('hãng đang tự giao lại thì cũng không tính là chờ gọi', cho() == [])

        t.sql("INSERT INTO pos_day(order_id,viec,tt,loi,nguoi) VALUES(?,'tao','loi','Thiếu phường',?)", o[2], i1)
        ok('chưa bật chiều đẩy thì không báo đơn lỗi', not tin(hoi(), 'khong_sang'))
        t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('nguon_pancake',?),('nguon_pancake_day',?)", json.dumps({'bat': True, 'shop': '1', 'lan': 'x', 'moc': int(time.time()) - 60}), json.dumps({'bat': True, 'lan': 'x'}))
        d = hoi()
        ok('đơn đẩy lỗi báo người lên đơn', set(tin(d, 'khong_sang')) == {i1} and 'Thiếu phường' not in str(d), tin(d, 'khong_sang'))
        ok('đang đồng bộ đều thì không báo dừng', not tin(d, 'pos_dung'), d['tin'])
        dat = lambda **k: t.sql("UPDATE settings SET value=? WHERE key='nguon_pancake'", json.dumps({'bat': True, 'shop': '1', 'lan': 'x', 'moc': int(time.time()) - 60, **k}))  # noqa: E731
        t.sql('DELETE FROM nguon_chay')
        dat(moc=int(time.time()) - 41 * 60)
        d = tin(hoi(), 'pos_dung')
        ok('quá 30 phút không lấy được đơn: báo quản lý và Chủ', set(d) == {idql} and d[idql]['chu'] and '41 phút' in d[idql]['tieu'], d)
        dat(dung='Khóa sai')
        ok('khóa hỏng báo ngay', 'dán khóa mới' in tin(hoi(), 'pos_dung')[idql]['nd'])
        dat(bat=False, moc=0)
        ok('đã tắt kết nối thì không báo', not tin(hoi(), 'pos_dung'))
    d = hoi()
    ok('không lộ tên, số điện thoại khách; không phần nào hỏng', 'Khách 1' not in str(d) and '09000' not in str(d) and d['hong'] == [], d['hong'])
    ok('người nghỉ việc không nhận tin nào', (t.sql('UPDATE users SET active=0 WHERE id=?', i1), i1 not in {u for x in hoi()['tin'] for u in x['ai']})[1])
