"""Khách chờ hàng về: ghi chờ, hàng về thì chia theo ai chờ trước, không hứa quá số tồn, tự hết khi khách đã đặt, báo đúng người."""
import datetime as dt
import json
import sqlite3

from crm import bao_tin, du_an


def kiem(t):
    ok, q, ql, s1, s2 = t.ok, t.sql, t.ql, t.s1, t.s2
    if du_an.D['ket_noi'].get('pancake') is None:
        c = t.khach()
        ok('dự án không nối nơi bán: không có đường ghi chờ, hồ sơ vẫn mở', s1.get('cho-hang')[0] == 404 and t.xem(c)['cho_hang'] == [])
        return
    luc = lambda phut=0: (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')  # noqa: E731
    dat = lambda k, v: q('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', 'nguon_' + k, json.dumps(v))  # noqa: E731
    idql = ql.get('me')[1]['user']['id']
    bt = {k: v for k, v in (('mau_sac', ['Đỏ', 'Đen']), ('size', ['M', 'L'])) if k in du_an.D['bien_the']}
    q("INSERT INTO san_pham(ma,ten,ngan,gia,gia_duyet,mau_sac,size) VALUES('AO','Áo thử','Áo thử',300000,1,?,?)", json.dumps(bt.get('mau_sac', [])), json.dumps(bt.get('size', [])))
    q("INSERT INTO san_pham(ma,ten,ngan,gia,gia_duyet) VALUES('MU','Mũ thử','Mũ thử',90000,1)")
    M = {'mau_sac': 'Đỏ', 'size': 'M'} if bt else {}

    def ton(ma, n, an=0, **k):
        i = ma + k.get('size', '')
        q('INSERT OR REPLACE INTO pos_bt(id,sp,ma,ma_sp,ten,mau,size,khac,ngung) VALUES(?,?,?,?,?,?,?,?,0)', i, ma, i, ma, ma, k.get('mau_sac', ''), k.get('size', ''), '')
        q("INSERT OR REPLACE INTO sp_ngoai(nguon,ma_ngoai,ma) VALUES('pancake',?,?)", i, ma)
        q('INSERT OR REPLACE INTO pos_ton(bt,kho,ban,that,an) VALUES(?,?,?,?,?)', i, 'k1', n, max(n, 0), an)

    def cu(phut=0):
        dat('pancake', {'bat': True, 'shop': '1', 'lan': 'x'})
        dat(KHO, {'shop': '1', 'luc': luc(phut)})
    from crm.nguon import pk_kho
    KHO = pk_kho.TT_LUU
    cho = lambda m, c, ma='AO', n=1, **k: m.post('cho-hang/luu', **{'customer_id': c, 'ma': ma, 'so_luong': n, **(M if ma == 'AO' else {}), **k})  # noqa: E731
    xem = lambda m=ql, tt='goi', **k: m.get('cho-hang', tt=tt, **k)[1]  # noqa: E731
    chia = lambda m=ql: [(r['customer_id'], r['duoc']) for r in xem(m)['ds']]  # noqa: E731

    # ---------- Ghi chờ ----------
    a, b, c, d = t.khach(s1), t.khach(s2), t.khach(s1), t.khach(s1)
    ton('AO', 0, **M)
    ton('MU', 5)
    cu()
    st, r = cho(s1, a, n=2, ghi='Cần trước Tết')
    ok('ghi chờ từ hồ sơ khách', st == 200 and not r['cu'] and [(w['ma'], w['so_luong'], w['ghi']) for w in t.xem(a, s1)['cho_hang']] == [('AO', 2, 'Cần trước Tết')], r)
    ok('có dòng trong lịch sử khách', any('chờ hàng về' in e['content'] for e in t.xem(a, s1)['lich_su']))
    st, r2 = cho(s1, a, n=3)
    ok('ghi lại đúng món: sửa số lượng, không thêm dòng', st == 200 and r2 == {'id': r['id'], 'cu': True} and [w['so_luong'] for w in t.xem(a, s1)['cho_hang']] == [3], r2)
    ok('khách của người khác thì không ghi được', cho(s2, a)[0] == 404 and s2.post('cho-hang/goi', id=r['id'], kq='bo')[0] == 404)
    ok('mã lạ, số lượng sai thì báo', all(cho(s1, a, **k)[0] == 400 for k in ({'ma': 'KHONGCO'}, {'n': 101}, {'n': 'x'}, {'n': -1})))
    if bt:
        ok('thiếu màu, size lạ thì báo', cho(s1, a, mau_sac='')[0] == 400 and cho(s1, a, size='XXXL')[0] == 400)
    cho(s2, b)
    cho(s1, c, n=2)
    for i, k in enumerate((a, b, c)):  # ghi cách nhau vài phút để biết rõ ai trước
        q('UPDATE cho_hang SET created=? WHERE customer_id=?', luc(60 - i), k)
    e = xem()
    ok('chưa có hàng: không ai trong danh sách gọi', e['ds'] == [] and e['dem'] == {'goi': 0, 'cho': 3} and [w['truoc'] for w in xem(tt='cho')['ds']] == [0, 1, 2], e)

    # ---------- Hàng về ----------
    ton('AO', 4, **M)
    ok('chia theo ai chờ trước, không quá số tồn', chia() == [(a, 3), (b, 1)], xem())
    ok('mỗi người chỉ thấy khách của mình, thứ tự tính cả đội', chia(s1) == [(a, 3)] and chia(s2) == [(b, 1)] and [(w['customer_id'], w['truoc']) for w in xem(s1, 'cho')['ds']] == [(c, 2)], xem(s1, 'cho'))
    ton('AO', 5, **M)
    ok('còn một phần thì chia một phần', chia() == [(a, 3), (b, 1), (c, 1)] and sum(n for _, n in chia()) == 5, chia())
    ok('tìm và phân trang', [w['customer_id'] for w in xem(q='ao thu', trang=2, moi_trang=2)['ds']] == [c] and xem(q='không có')['tong'] == 0)
    q("UPDATE customers SET dnc=1 WHERE id=?", a)
    ok('khách không muốn liên hệ: không gọi, nhường món cho người sau', chia() == [(b, 1), (c, 2)] and next(w for w in xem(tt='cho')['ds'] if w['customer_id'] == a)['chan'] and cho(s1, a)[0] == 400, chia())
    q("UPDATE customers SET dnc=0 WHERE id=?", a)
    q("INSERT INTO chan_so(phone,created) SELECT phone,'2026-01-01T00:00:00' FROM customers WHERE id=?", a)
    ok('số nằm trong danh sách không liên hệ mà hồ sơ vẫn mở: cũng không giao gọi, không ghi chờ', chia() == [(b, 1), (c, 2)] and cho(s1, a)[0] == 400, chia())
    q('DELETE FROM chan_so')

    # ---------- Báo tin ----------
    def tin():
        x = sqlite3.connect('file:' + t.db_path.replace('\\', '/') + '?mode=ro', uri=True, timeout=10)
        x.row_factory = sqlite3.Row
        try:
            r = bao_tin.tat_ca(x, {})
        finally:
            x.close()
        ok('phần báo tin không hỏng', r['hong'] == [], r['hong'])
        return {u: i for i in r['tin'] if i['loai'] == 'hang_ve' for u in i['ai']}
    r = tin()
    ok('báo đúng người phụ trách, không lộ khách', set(r) == {t.id1, t.id2} and len(r[t.id1]['ids']) == 2 and 'Hàng về cho 2 khách' in r[t.id1]['tieu'] and '09000' not in str(r) and 'Khách 1' not in str(r), r)
    q('UPDATE customers SET owner_id=NULL WHERE id=?', b)
    ok('khách chưa ai phụ trách: báo quản lý', set(tin()) == {t.id1, idql})
    q('UPDATE customers SET owner_id=? WHERE id=?', t.id2, b)
    cu(90)
    ok('số tồn đã cũ: vẫn xem được, có nhắc, nhưng chưa báo tin', xem()['cu'] and len(chia()) == 3 and not tin())
    cu()
    ton('AO', 5, an=1, **M)
    ok('không xem được số tồn thì không coi là hàng về', chia() == [] and xem(tt='cho')['ds'][0]['ban'] is None and not tin(), xem())
    ton('AO', 5, **M)

    # ---------- Gọi, đặt ----------
    wa = xem()['ds'][0]['id']
    ok('không nghe máy: đếm lần gọi, giữ chỗ', s1.post('cho-hang/goi', id=wa, kq='khong_nghe')[0] == 200 and (lambda w: (w['id'], w['goi_lan']))(xem()['ds'][0]) == (wa, 1))
    ok('kết quả lạ thì báo', s1.post('cho-hang/goi', id=wa, kq='xyz')[0] == 400 and s1.post('cho-hang/goi', id=wa)[0] == 400)

    def don(cid, luc_, tt='Chờ giao', n=1, nguon='', k=None):
        q("INSERT INTO orders(customer_id,user_id,nguon,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,?,300000,300000,'A','0900000999','x','COD','2030-01-01',?,?)", cid, t.id1, nguon, tt, luc_)
        o = q('SELECT MAX(id) FROM orders')[0][0]
        k = M if k is None else k
        q("INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong,gia) VALUES(?,'AO',?,?,?,300000)", o, k.get('mau_sac', ''), k.get('size', ''), n)
        return o
    o = don(d, luc(), n=3)
    ok('đơn vừa lên mà số tồn chưa trừ thì giữ hàng cho đơn đó', chia() == [(a, 2)], chia())
    q('UPDATE orders SET created=? WHERE id=?', luc(30), o)
    ok('đơn CRM chưa sang nơi bán cũng được giữ hàng', chia() == [(a, 2)], chia())
    q("INSERT INTO nguon_don(nguon,shop,ma_ngoai,order_id) VALUES('pancake','1','z1',?)", o)
    ok('đơn đã sang nơi bán trước lúc lấy tồn: tồn đã trừ rồi, không trừ hai lần', chia() == [(a, 3), (b, 1), (c, 1)], chia())
    q('INSERT OR REPLACE INTO nguon_don(nguon,shop,ma_ngoai,order_id) VALUES(?,?,?,?)', 'pancake', '1', 'z1', o)
    o = don(a, luc(90))
    ok('đơn có từ trước khi ghi chờ thì khách vẫn chờ', a in [k for k, _ in chia()])
    q("INSERT INTO nguon_don(nguon,shop,ma_ngoai,order_id) VALUES('pancake','1','z2',?)", o)
    q('UPDATE orders SET created=? WHERE id=?', luc(20), o)
    ok('khách đã đặt đúng món: tự ra khỏi danh sách, hồ sơ cũng hết', chia() == [(b, 1), (c, 2)] and t.xem(a)['cho_hang'] == [], chia())
    q("UPDATE orders SET status='Hủy đơn' WHERE id=?", o)
    ok('đơn hủy: khách trở lại đúng chỗ cũ', chia()[0] == (a, 3), chia())
    q("UPDATE orders SET status='Chờ giao' WHERE id=?", o)
    ok('đã mua rồi lại chờ thêm: vào cuối hàng', cho(s1, a)[1].get('cu') is False and chia() == [(b, 1), (c, 2), (a, 1)], chia())
    wb = next(w['id'] for w in xem()['ds'] if w['customer_id'] == b)
    ok('khách không lấy nữa: ra khỏi danh sách, ghi lại không được nữa', s2.post('cho-hang/goi', id=wb, kq='bo', ghi='Mua chỗ khác')[0] == 200 and s2.post('cho-hang/goi', id=wb, kq='bo')[0] == 404 and b not in [k for k, _ in chia()])
    ok('ghi chờ lại sau khi bỏ được', cho(s2, b)[0] == 200)
    ql.post('nguon/pancake/tat')
    ok('tắt kết nối: vẫn xem được, không báo tin', ql.get('cho-hang')[0] == 200 and not tin())
    dat('pancake', {'bat': True, 'shop': '2', 'lan': 'x'})
    ok('đổi cửa hàng: không dùng số của cửa hàng cũ', chia() == [] and not xem()['co'])
    k = t.khach(ql)
    cho(ql, k, 'MU')
    ok('xóa khách thì lượt chờ đi theo', ql.post('khach/xoa', id=k)[0] == 200 and not q('SELECT 1 FROM cho_hang WHERE customer_id=?', k))
