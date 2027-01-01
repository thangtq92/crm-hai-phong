"""Lưới an toàn phần bán hàng, chăm khách. Chỉ thêm phần các nhóm ban_do, ban_giao, cau_chot, cho_hang, quy_trinh, sau_mua, cham_lai, viec, bc_tuy_chinh chưa kiểm.
Đường: GET /api/su_co (kèm /api/su_co/tao, /api/su_co/xong), /api/giam (kèm /api/giam/xin, /api/giam/duyet), /api/sao_luu (kèm /api/sao_luu/ngay), /api/cham_lai, /api/quy_trinh,
/api/bao_cao/khach_vang/ds, /api/cham_lai_khach_hang và /ds, /api/ban_do, /api/ban_giao, /api/cau_chot, /api/cho-hang, /api/sau_mua."""
import datetime as dt
import os

NAY = dt.date.today()
MO, XONG = 'Đang xử lý', 'Đã xử lý'
TAT_CA = ('ban_do', 'ban_giao', 'cau_chot', 'cham_lai', 'cho-hang', 'giam', 'quy_trinh', 'sau_mua', 'su_co', 'cham_lai_khach_hang', 'bao_cao/khach_vang/ds', 'sao_luu')


def ng(n):
    return (NAY + dt.timedelta(days=n)).isoformat()


def kiem(t):
    t.noi_ban, t.dem_vai = 'pancake' in t.kb.get('ket_noi', {}), 0
    _sao_luu(t)
    _su_co(t)
    _giam(t)
    _cham_lai(t)
    _quy_trinh(t)
    _khach_vang(t)
    _quyen_chung(t)


# ---------- Dùng chung ----------
def _vai(t, ten, *quyen):
    """Máy của một người mới có đúng các quyền này, kèm mã người dùng."""
    t.dem_vai += 1
    u = f'luoiban{t.dem_vai}'
    ma = t.ql.post('vai_tro/luu', ten=ten, quyen=list(quyen))[1]['id']
    t.ql.post('nhan_vien/luu', name=ten, username=u, role=ma, active=True, password=t.mk)
    m = type(t.ql)(t.port)
    m.post('login', username=u, password=t.mk)
    return m, m.get('me')[1]['user']['id']


def _bao(r, *ma):
    """Bị từ chối đúng mã, có câu báo cho người dùng, không lộ chi tiết máy."""
    return r[0] in ma and isinstance(r[1], dict) and bool(r[1].get('loi')) and 'Traceback' not in str(r[1])


# ---------- Sao lưu ----------
def _sao_luu(t):
    ok, ql = t.ok, t.ql
    thu = os.path.join(t.tmp.name, 'sao-luu')
    st, d = ql.post('sao_luu/ngay')
    ban = lambda: [f for f in os.listdir(thu) if f.startswith(('crm-', 'tuan-')) and not f.endswith('.tam')]
    ok('sao lưu xong thì màn Cài đặt đọc ra đúng số bản, đúng nơi', st == 200 and ql.get('sao_luu') == (200, d) and d['so_ban'] == len(ban()) >= 2 and os.path.samefile(d['thu_muc'], thu) and d['loi'] == '', d)
    ok('giờ sao lưu gần nhất là vừa xong', abs((dt.datetime.now() - dt.datetime.fromisoformat(d['gan_nhat'])).total_seconds()) < 120, d['gan_nhat'])
    ok('có ghi nhật ký', t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Sao lưu'") == [(1,)])
    # Chỗ ghi tạm bị chặn: phải báo cho quản lý và giữ nguyên bản tốt
    tot = {f: os.stat(os.path.join(thu, f)).st_size for f in ban()}
    chan = os.path.join(thu, f'crm-{dt.date.today()}.db.tam')
    os.mkdir(chan)
    r, d = ql.post('sao_luu/ngay'), ql.get('sao_luu')[1]
    ok('sao lưu hỏng thì báo, màn Cài đặt cũng hiện lỗi', _bao(r, 400) and 'không thành công' in d['loi'] and d['loi'] == r[1]['loi'], (r, d))
    ok('sao lưu hỏng không đụng bản tốt đang có', {f: os.stat(os.path.join(thu, f)).st_size for f in ban()} == tot and d['so_ban'] == len(tot), d)
    os.rmdir(chan)
    ok('sửa xong bấm lại thì hết báo lỗi', ql.post('sao_luu/ngay')[0] == 200 and ql.get('sao_luu')[1]['loi'] == '')
    nk = os.path.join(t.tmp.name, 'loi.log')
    with open(nk, encoding='utf-8') as f:
        ok('nhật ký máy chủ chỉ có đúng lỗi vừa cố ý tạo', f.read().count('Traceback') == 1)
    os.truncate(nk, 0)  # lỗi cố ý đã kiểm xong, dọn để khung kiểm vẫn bắt được lỗi khác


# ---------- Sự cố ----------
def _su_co(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    idql = ql.get('me')[1]['user']['id']
    a, b, c, d = t.khach(s1), t.khach(s1), t.khach(s1), t.khach(s2)
    bao = lambda k, muc='Nhẹ', m=s1, **o: m.post('su_co/tao', **{**dict(customer_id=k, product='Dầu gội', occurred=ng(-1), severity=muc, description='Mô tả thử'), **o})
    ds = lambda m=ql, **q: m.get('su_co', **q)[1]
    ok('chưa có sự cố nào', ds() == {'tong': 0, 'ds': []})

    sai = dict(thieu_mon=dict(product=' '), loai_la=dict(loai_loi='Lạ'), chua_toi=dict(occurred=ng(1)), ngay_chu=dict(occurred='hôm qua'), thieu_ngay=dict(occurred=None), muc_la=dict(severity='Rất nặng'),
               muc_sai_kieu=dict(severity=['Nhẹ']), thieu_mo_ta=dict(description=''), khach_chu=dict(customer_id='x'))
    hong = {k: r for k, v in sai.items() if not _bao(r := bao(a, **v), 400)}
    ok('ghi sự cố thiếu, sai thì báo từng lỗi', not hong, hong)
    ok('khách của người khác, khách không có thì không ghi được', _bao(bao(d), 404) and _bao(bao(10**9), 404))
    ok('ghi sai thì không sinh gì, khách giữ nguyên trạng thái', ds()['tong'] == 0 and t.tt(a) != 'Khiếu nại' and not t.viec(a, 'su_co'))

    cu = {k: t.tt(k) for k in (a, b, c, d)}
    ma = {k: bao(k, muc, m, lot='LO 9', loai_loi='Khác')[1]['id'] for k, muc, m in ((a, 'Nhẹ', s1), (b, 'Nặng', s1), (c, 'Vừa', s1), (d, 'Nặng', s2))}
    r = ds()
    ok('nặng lên trước, cùng mức thì mới lên trước', [x['customer_id'] for x in r['ds']] == [d, b, c, a] and r['tong'] == 4, r)
    x = r['ds'][1]
    ok('dòng có đủ khách, người báo, người nhận, nội dung', (x['id'], x['phone'], x['user_name'], x['assignee_id'], x['assignee_name'], x['product'], x['lot'], x['loai_loi'], x['occurred'], x['status'], x['description'])
       == (ma[b], t.xem(b)['khach']['phone'], 'sale1', idql, 'Quản lý', 'Dầu gội', 'LO 9', 'Khác', ng(-1), MO, 'Mô tả thử'), x)
    ok('sale chỉ thấy sự cố của khách mình', [x['customer_id'] for x in ds(s1)['ds']] == [b, c, a] and ds(s1)['tong'] == 3 and [x['customer_id'] for x in ds(s2)['ds']] == [d])
    ok('chia trang: mỗi dòng đúng một lần', [x['customer_id'] for i in (1, 2) for x in ds(moi_trang=3, trang=i)['ds']] == [d, b, c, a] and ds(moi_trang=3, trang=2)['tong'] == 4 and ds(trang=9)['ds'] == [])
    ok('số trang, số dòng sai thì báo', all(_bao(ql.get('su_co', **q), 400) for q in (dict(trang=0), dict(trang='x'), dict(moi_trang=201), dict(moi_trang=-1))))

    # Kết thúc sự cố: chỉ người được giao quyền, chỉ khách trong phạm vi
    rieng, idr = _vai(t, 'Kết thúc sự cố khách mình', 'khach', 'ghi', 'su_co_xong')
    ok('sale chưa có quyền, người có quyền mà khách của người khác: không kết thúc được', _bao(s1.post('su_co/xong', id=ma[a], resolution='x'), 403) and _bao(rieng.post('su_co/xong', id=ma[a], resolution='x'), 404))
    ok('thiếu cách xử lý, mã sai, mã không có thì báo', _bao(ql.post('su_co/xong', id=ma[a], resolution=' '), 400) and _bao(ql.post('su_co/xong', id='x', resolution='x'), 400) and _bao(ql.post('su_co/xong', id=10**9, resolution='x'), 404))
    ok('các lần bị chặn không đóng sự cố nào', ds(tt=MO)['tong'] == 4 and ds(tt=XONG)['tong'] == 0)
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', idr, a)
    ok('khách của mình thì kết thúc được', rieng.post('su_co/xong', id=ma[a], resolution='Đã đổi chai khác')[0] == 200)
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', t.id1, a)
    ok('kết thúc: lưu cách xử lý, đóng việc, khách về trạng thái cũ, lịch chạy lại', t.sql('SELECT status,resolution FROM incidents WHERE id=?', ma[a]) == [(XONG, 'Đã đổi chai khác')]
       and t.sql("SELECT status FROM tasks WHERE incident_id=? AND kind='su_co'", ma[a]) == [('xong',)] and t.tt(a) == cu[a] and not any(v['status'] == 'tam_dung' for v in t.viec(a)), (t.tt(a), cu[a]))
    ql.post('su_co/xong', id=ma[d], resolution='Đã xem')
    ok('kết thúc lần hai thì báo, không đè cách xử lý', _bao(ql.post('su_co/xong', id=ma[a], resolution='khác'), 400) and t.sql('SELECT resolution FROM incidents WHERE id=?', ma[a]) == [('Đã đổi chai khác',)])
    ok('đang xử lý lên trước đã xong, lọc theo tình trạng', [x['customer_id'] for x in ds()['ds']] == [b, c, d, a] and [x['customer_id'] for x in ds(tt=XONG)['ds']] == [d, a] and [x['customer_id'] for x in ds(tt=MO)['ds']] == [b, c])


# ---------- Xin giảm giá ----------
def _giam(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    a, b, c = t.khach(s1), t.khach(s1), t.khach(s2)
    xin = lambda k, n, m=s1, ly='Mua nhiều': m.post('giam/xin', customer_id=k, discount=n, ly_do=ly)
    phieu = lambda k, m=s1: m.get('giam', customer_id=k)[1]['phieu']
    cho = lambda: [(g['customer_id'], g['discount']) for g in ql.get('giam')[1]['ds']]
    ok('chưa xin thì không có phiếu', phieu(a) is None and cho() == [])
    ok('xin sai tiền, thiếu lý do, khách không phải của mình thì báo', all(_bao(xin(a, n), 400) for n in (999, 'x', None, 10**11)) and _bao(xin(a, 500000, ly=' '), 400) and _bao(xin(c, 500000), 404)
       and cho() == [] and t.sql('SELECT COUNT(*) FROM xin_giam') == [(0,)])
    xin(a, 400000)
    xin(a, 500000)
    xin(b, 60000)
    ok('xin lại thì phiếu trước hết hiệu lực, quản lý chỉ thấy một phiếu mỗi khách', cho() == [(a, 500000), (b, 60000)], cho())
    p = phieu(a)
    ok('màn lên đơn nhận đủ mức xin, tình trạng', (p['status'], p['discount'], p['ly_do'], p['customer_id'], p['user_id']) == ('cho', 500000, 'Mua nhiều', a, t.id1), p)
    ok('mã khách sai, khách không có thì báo', _bao(s1.get('giam', customer_id='x'), 400) and _bao(s1.get('giam', customer_id=10**9), 404) and _bao(s1.get('giam', customer_id=c), 404))
    len_don = lambda: s1.post('don/tao', customer_id=a, discount=500000, ship=30000, receiver='Hoa', phone='0900000001', address='1 Phố Mẫu', pay='COD', eta=ng(3), checklist=[True] * 8, them_don=True,
                              dong=[dict(ma=m, so_luong=2) for m in ('goi', 'xa', 'xit')])
    ok('sale không tự duyệt được, chưa duyệt thì chưa lên đơn được', _bao(s1.post('giam/duyet', id=p['id'], ok=True), 403) and phieu(a)['status'] == 'cho' and _bao(len_don(), 400))
    ok('mã phiếu sai, không có thì báo', _bao(ql.post('giam/duyet', id='x', ok=True), 400) and _bao(ql.post('giam/duyet', id=10**9, ok=True), 409) and len(cho()) == 2)
    ql.post('giam/duyet', id=p['id'], ok=False)
    ok('không đồng ý: sale thấy bị từ chối, vẫn không lên đơn được', phieu(a)['status'] == 'tu_choi' and cho() == [(b, 60000)] and _bao(len_don(), 400), phieu(a))
    ok('phiếu đã trả lời thì không sửa lại được', _bao(ql.post('giam/duyet', id=p['id'], ok=True), 409) and phieu(a)['status'] == 'tu_choi')
    ql.post('giam/duyet', id=phieu(b)['id'], ok='true')
    ok('chỉ đồng ý khi gửi đúng dạng có, không', phieu(b)['status'] == 'tu_choi', phieu(b))
    xin(a, 500000)
    ql.post('giam/duyet', id=phieu(a)['id'], ok=True)
    da = phieu(a)
    idql = ql.get('me')[1]['user']['id']
    ok('đồng ý: ghi người duyệt, vào lịch sử khách', da['status'] == 'duyet' and da['reviewer_id'] == idql and da['decided_at'][:10] == ng(0) and any(h['content'].startswith('Đồng ý giảm') for h in t.xem(a)['lich_su']), da)
    # Người duyệt không xem cả đội: chỉ phiếu của khách mình được mở
    duyet, idd = _vai(t, 'Duyệt giảm khách mình', 'ghi', 'viec', 'khach', 'don', 'don_tao', 'don_giam')
    xin(b, 70000)
    xin(c, 80000, s2)
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', idd, c)
    ma = {k: t.sql("SELECT id FROM xin_giam WHERE customer_id=? AND status='cho'", k)[0][0] for k in (b, c)}
    thay = lambda m: ([g['customer_id'] for g in m.get('giam')[1]['ds']], [g['customer_id'] for g in m.get('viec/hom_nay')[1]['xin_giam']], m.get('viec/dem')[1]['xin_giam'])
    ok('người duyệt không xem cả đội chỉ thấy phiếu khách mình ở mọi chỗ, quản lý thấy đủ', thay(duyet) == ([c], [c], 1) and thay(ql) == ([b, c], [b, c], 2), (thay(duyet), thay(ql)))
    ok('không duyệt được phiếu khách người khác, phiếu vẫn chờ', _bao(duyet.post('giam/duyet', id=ma[b], ok=True), 404) and phieu(b)['status'] == 'cho')
    ok('duyệt được phiếu khách mình', duyet.post('giam/duyet', id=ma[c], ok=True)[0] == 200 and t.sql('SELECT status,reviewer_id FROM xin_giam WHERE id=?', ma[c]) == [('duyet', idd)])
    # Đang giữ ca của khách đó thì duyệt được, hết ca thì thôi; cùng luật với mở hồ sơ
    t.sql("INSERT INTO ban_giao(id,giao_id,nhan_id,tt,han,luc_giao) VALUES(99001,?,?,'nhan',?,?)", t.id1, idd, ng(1) + 'T08:00:00', ng(0) + 'T00:00:00')
    t.sql("INSERT INTO ban_giao_muc(phieu_id,loai,khoa,customer_id) VALUES(99001,'hen','t0',?)", b)
    mo = lambda: (duyet.get('khach/xem', id=b)[0] == 200, b in thay(duyet)[0], thay(duyet)[2])
    tat = mo()
    t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('ban_giao_mo_khach','1')")
    bat = mo()
    t.sql("UPDATE ban_giao SET han=? WHERE id=99001", ng(-1) + 'T08:00:00')
    ok('giữ ca: chưa bật mở tạm thì không thấy, bật thì thấy đúng khách trong phiếu, hết hạn thì khóa lại', (tat, bat, mo()) == ((False, False, 0), (True, True, 1), (False, False, 0)), (tat, bat, mo()))
    t.sql("DELETE FROM settings WHERE key='ban_giao_mo_khach'")
    t.sql('DELETE FROM ban_giao_muc WHERE phieu_id=99001')
    t.sql('DELETE FROM ban_giao WHERE id=99001')
    ql.post('giam/duyet', id=ma[b], ok=False)
    st, d = len_don()
    ok('lên đơn đúng mức đã duyệt, phiếu chỉ dùng một lần', st == 200 and t.sql('SELECT discount FROM orders WHERE id=?', d['id']) == [(500000,)] and phieu(a)['status'] == 'da_dung' and _bao(len_don(), 400), (d, phieu(a)))


# ---------- Hiệu quả chăm lại ----------
def _cham_lai(t):
    ok, ql = t.ok, t.ql
    lan = lambda n: sum(v['lan'] for v in ql.get('cham_lai', tu=ng(n), den=ng(n))[1]['tong'].values())
    a, b, cu = t.khach(), t.khach(), (lan(0), lan(-1))
    t.ghi(a, 'Đã nói chuyện')
    t.ghi(b, 'Đã nói chuyện')
    t.sql("UPDATE activities SET created=?||substr(created,11) WHERE customer_id=? AND type='lien_he'", ng(-1), b)
    st, d = ql.get('cham_lai', tu=ng(0), den=ng(0))
    ok('đủ các phần màn dùng', st == 200 and {'tu', 'den', 'tong', 'truoc', 'chi_tiet', 'theo_ngay', 'tu_dat', 'quy_tac', 'co_mau'} <= set(d) and set(d['tong']) == set('ABCM') and set(d['chi_tiet']) == set('ABC'), list(d))
    truoc = ql.get('cham_lai', tu=ng(-1), den=ng(-1))[1]
    ok('mỗi ngày đếm đúng lần chăm của ngày đó', (lan(0) - cu[0], lan(-1) - cu[1]) == (1, 1), (cu, lan(0), lan(-1)))
    ok('kỳ trước ghi kèm bằng đúng số khi mở thẳng kỳ đó', (d['truoc']['tu'], d['truoc']['den']) == (ng(-1), ng(-1)) and d['truoc']['tong'] == truoc['tong'], d['truoc'])
    ok('ngày sai, ngược, quá dài thì báo', all(_bao(ql.get('cham_lai', **q), 400) for q in (dict(tu='x'), dict(tu=ng(0), den=ng(-1)), dict(tu=ng(-400), den=ng(0)))))


# ---------- Quy trình chăm lại ----------
def _quy_trinh(t):
    ok, ql = t.ok, t.ql
    for cach in (40, 20, 10):  # một khách nhận hàng ba lần: cách nhau 20 rồi 10 ngày
        c = t.khach() if cach == 40 else c
        o = t.don(c)[1]['id']
        t.giao(o)
        t.sql('UPDATE orders SET created=?,delivered=?,closed_at=? WHERE id=?', ng(-cach) + 'T08:00:00', ng(-cach), ng(-cach) + 'T08:00:00', o)
    q = ql.get('quy_trinh')[1]
    that = dict(((k, n), so) for k, n, so in t.sql("SELECT kind,milestone,COUNT(*) FROM tasks WHERE status IN('cho','tam_dung') AND kind IN('follow','cskh') GROUP BY 1,2"))
    moc = {(b, m['n']): m['cho'] for b in ('follow', 'cskh') for m in q[b]}
    ok('số khách đang chờ ở từng mốc đúng bằng việc còn mở', {k: v for k, v in moc.items() if v} == {k: v for k, v in that.items() if k in moc} and q['dang_cho'] == sum(that.values()) > 0, (moc, that))
    ok('nhịp mua lại tính từ khoảng cách các lần nhận hàng', q['nhip'] == dict(so=2, p25=10, p50=10, p75=10), q['nhip'])
    ok('đủ các phần màn dùng', all({'n', 'ten', 'loi', 'cho'} <= set(m) for b in ('follow', 'cskh') for m in q[b]) and {'phien', 'mua_lai', 'dinh_ky', 'hoi_lai', 'ngoai'} <= set(q) and q['ngoai'], list(q))
    m, _ = _vai(t, 'Giá, khách của mình', 'khach', 'cd_gia', 'ghi')
    ok('được sửa giá mà không xem cả đội: thấy mốc, không thấy số cả đội', m.get('quy_trinh')[0] == 200 and m.get('quy_trinh')[1]['ngoai'] is None)


# ---------- Báo cáo Chăm khách, danh sách một nhóm ----------
def _khach_vang(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    if not t.sql("SELECT 1 FROM sqlite_master WHERE name='khach_so'") or ql.get('bao_cao/khach_vang/ds', nhom='moi_them')[0] == 404:
        return
    kh = [t.khach(t.s2 if i == 3 else s1) for i in range(5)]

    def don(k, tien, lui, tt='Giao thành công', hang='Món thử'):
        t.sql("""INSERT INTO orders(customer_id,user_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,closed_at,delivered)
            VALUES(?,?,1,?,?,?,'A','0900000001','x','COD',?,?,?,?,?)""", k, t.id1, hang, tien, tien, ng(3), tt, ng(-lui) + 'T08:00:00', ng(-lui) + 'T09:00:00', ng(-lui) if tt == 'Giao thành công' else '')
    don(kh[0], 7100000, 20, hang='Món đầu')
    don(kh[0], 99000000, 15, 'Hủy đơn', 'Món hủy')
    don(kh[1], 7300000, 25)
    don(kh[1], 200000, 12, hang='Món sau')
    don(kh[2], 7200000, 30)
    don(kh[3], 7400000, 20)
    don(kh[4], 7900000, 5)  # mới nhận 5 ngày: nhóm hỏi thăm
    t.sql(f"DELETE FROM activities WHERE type='lien_he' AND customer_id IN({','.join('?' * 5)})", *kh)
    lay = lambda m=ql, nhom='moi_them', **q: m.get('bao_cao/khach_vang/ds', nhom=nhom, **q)
    d = lay(moi_trang=100)[1]
    cua = [x for x in d['ds'] if x['id'] in kh]
    ok('mua nhiều đứng trước, tiền chỉ tính đơn đã nhận', [(x['id'], x['tien']) for x in cua] == [(kh[1], 7500000), (kh[3], 7400000), (kh[2], 7200000), (kh[0], 7100000)], cua)
    x = cua[0]
    ok('dòng có tên, số, lý do, món gần nhất', x['phone'] and x['name'] and x['hang'] == 'Món sau' and x['vi'] == ['Nhận hàng 12 ngày trước', 'Khách quen, đã mua 2 lần'], x)
    ok('khách mới nhận hàng nằm ở nhóm hỏi thăm', kh[4] in [x['id'] for x in lay(nhom='hoi_tham', moi_trang=100)[1]['ds']])
    ok('đơn hủy sau đó không che món đã nhận', cua[3]['hang'] == 'Món đầu', cua[3])
    so = lambda: next(n['so'] - n['da'] for n in ql.get('bao_cao/khach_vang')[1]['nhom'] if n['k'] == 'moi_them')  # noqa: E731
    truoc = so(), lay(moi_trang=100)[1]['tong']
    t.sql("INSERT INTO incidents(customer_id,assignee_id,product,occurred,severity,description,status,created) VALUES(?,?,'x',?,'Nhẹ','x','Đang xử lý',?)", kh[2], t.id1, ng(0), ng(0) + 'T00:00:00')
    sau = so(), lay(moi_trang=100)[1]
    ok('khách đang có sự cố không nằm trong Nên mời mua thêm, cả ô lẫn danh sách', truoc[0] == truoc[1] and sau[0] == sau[1]['tong'] == truoc[0] - 1 and kh[2] not in [x['id'] for x in sau[1]['ds']], (truoc, sau[0]))
    t.sql("UPDATE incidents SET status='Đã xử lý' WHERE customer_id=?", kh[2])
    ok('xử lý xong sự cố thì khách hiện lại', (so(), lay(moi_trang=100)[1]['tong']) == truoc)
    k6, k7 = t.khach(s1), t.khach(s1)
    don(k6, 100000, 3, 'Hủy đơn', 'Món bỏ')
    for i, m in ((4, 'Món chờ một'), (3, 'Món chờ hai')):
        don(k7, 100000, i, 'Chờ giao', m)
    don(k7, 100000, 2, 'Hủy đơn', 'Món bỏ')
    t.sql("DELETE FROM activities WHERE type='lien_he' AND customer_id IN(?,?)", k6, k7)
    mon = lambda k, n: [x['hang'] for x in lay(nhom=n, moi_trang=100)[1]['ds'] if x['id'] == k]
    ok('khách chỉ có đơn hủy vẫn thấy món đã hủy', mon(k6, 'huy') == ['Món bỏ'], mon(k6, 'huy'))
    ok('khách có đơn đang chờ thì thấy món đang chờ, không thấy món đã hủy', mon(k7, 'can_than') == ['Món chờ hai'], mon(k7, 'can_than'))
    trang = [lay(moi_trang=2, trang=i)[1] for i in (1, 2)]
    ok('chia trang nối tiếp nhau, trang quá cuối thì về trang cuối', [x['id'] for p in trang for x in p['ds']] == [x['id'] for x in d['ds'][:4]] and lay(moi_trang=2, trang=999)[1]['trang'] == -(-d['tong'] // 2), trang)
    ok('lọc theo nhân viên', kh[3] not in [x['id'] for x in lay(owner=t.id1, moi_trang=100)[1]['ds']] and [x['id'] for x in lay(owner=t.id2, moi_trang=100)[1]['ds'] if x['id'] in kh] == [kh[3]])
    rieng, idr = _vai(t, 'Báo cáo khách của mình', 'khach', 'bc_khach_hang')
    t.sql('UPDATE customers SET owner_id=? WHERE id=?', idr, kh[2])
    ok('không xem cả đội thì chỉ thấy khách của mình, kể cả tự gửi mã người khác', [[x['id'] for x in lay(rieng, **q)[1]['ds']] for q in ({}, dict(owner=t.id1))] == [[kh[2]]] * 2)
    so, _ = _vai(t, 'Chỉ xem số báo cáo', 'bc_khach_hang', 'xem_het')
    ok('chỉ có quyền báo cáo: xem số, không lấy được tên khách', so.get('bao_cao/khach_vang')[0] == 200 and _bao(lay(so), 403) and _bao(so.get('cham_lai_khach_hang/ds', loai='o'), 403) and so.get('cham_lai_khach_hang')[0] == 200)
    ok('lọc sai thì báo', all(_bao(lay(**q), 400) for q in (dict(nhom=''), dict(trang=0), dict(moi_trang=101), dict(owner='x'), dict(owner=10**9), dict(tu=ng(0), den=ng(-1)))))
    ok('danh sách sau một ô bảng chăm lại: loại, số ngày sai thì báo', all(_bao(ql.get('cham_lai_khach_hang/ds', **q), 400) for q in ({}, dict(loai='tuoi', n='x'), dict(loai='tuoi', n=0), dict(loai='tuoi', n=9999))))


# ---------- Quyền và dữ liệu vào, mọi đường ----------
def _quyen_chung(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    co = [p for p in TAT_CA if ql.get(p, nhom='lau')[0] != 404]
    ok('không đường nào biến mất', set(TAT_CA) - set(co) <= (set() if 'chat' in t.kb.get('ket_noi', {}) else {'cau_chot'}) | (set() if t.noi_ban else {'cho-hang', 'ban_do'}), co)
    ok('chưa đăng nhập thì mọi đường đều chặn', not (h := [p for p in co if not _bao(t.la.get(p), 401)]), h)
    khong, _ = _vai(t, 'Không có quyền gì ở đây', 'cham-diem', 'xem_het', 'ghi')
    ok('người không được mở chức năng: mọi đường đều 403', not (h := {p: r[0] for p in co if not _bao(r := khong.get(p, nhom='lau'), 403)}), h)
    xem, _ = _vai(t, 'Xem mà không ghi', 'viec', 'khach', 'don', 'xem_het')
    c = t.khach()
    ghi = [('ban_giao/giao', dict(nhan_id=t.id1, ghi_chu='x', muc=[])), ('sau_mua/gui', dict(id=c)), ('su_co/tao', dict(customer_id=c, product='x', occurred=ng(0), severity='Nhẹ', description='x')), ('giam/xin', dict(customer_id=c, discount=5000, ly_do='x')),
           *([('cho-hang/luu', dict(customer_id=c, ma='goi', so_luong=1))] if t.noi_ban else [])]
    dem = lambda: t.sql('SELECT (SELECT COUNT(*) FROM ban_giao),(SELECT COUNT(*) FROM sm_tin),(SELECT COUNT(*) FROM incidents),(SELECT COUNT(*) FROM xin_giam),(SELECT COUNT(*) FROM activities)')
    truoc = dem()
    ok('tài khoản chỉ xem: xem được, không ghi được gì', all(xem.get(p)[0] == 200 for p in ('ban_giao', 'sau_mua', 'su_co')) and not (h := {p: r[0] for p, b in ghi if not _bao(r := xem.post(p, **b), 403)}) and dem() == truoc)
    trang = [p for p in ('ban_giao/so', 'sau_mua', 'su_co', 'cho-hang', 'cau_chot') if p in co or p == 'ban_giao/so']
    ok('số trang, số dòng sai thì báo, không hỏng máy', not (h := [(p, q) for p in trang for q in (dict(trang='x'), dict(trang=0), dict(moi_trang='x'), dict(moi_trang=1000)) if not _bao(ql.get(p, **q), 400)]), h)
    ok('bàn giao: mã sai kiểu, mã không có thì báo', all(_bao(s1.post('ban_giao/' + p, id='x', nhan=True, kq='x'), 400) and _bao(s1.post('ban_giao/' + p, id=10**9, nhan=True, kq='x'), 404) for p in ('nhan', 'rut', 'muc', 'xong')) and _bao(s1.get('ban_giao/phieu', id='x'), 400))
