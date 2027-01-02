"""Lịch sử duyệt của dự án Dịch vụ: đi qua từng nút duyệt thật của hạng mục, bài, sản xuất, báo cáo, bài học rồi đếm lại; giờ chờ, tỉ lệ lần đầu, bộ lọc, phân trang, phạm vi được xem."""
import datetime as dt

from kiem.dich_vu import ng, sua_khai

L = 'https://example.com/x'


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2
    from crm import core, dv_cong as C, dv_cong_bam as CB
    ls = lambda m=ql, **k: m.get('dv/ls-duyet', **{'moi_trang': 100, **k})[1]  # noqa: E731
    Q = ql.get('me')[1]['user']['id']

    def moi(duong, m=ql, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def lam(m, duong, **k):
        st, r = m.post(duong, **k)
        ok(f"{duong} {k.get('viec', '')} chạy", st == 200, (st, r, k))

    d = ls()
    ok('chưa có lượt nào: số bằng 0, tỉ lệ và giờ chờ là chưa có, không phải 0', d['tong'] == d['tk']['tong'] == 0 and d['tk']['noi_bo']['ti_le'] is None and d['tk']['noi_bo']['cho'] is None and d['nguoi'] == [], d)
    ok('chưa đăng nhập thì chặn', la.get('dv/ls-duyet')[0] == 401)

    # ---------- Hạng mục một cấp: gửi, trả, gửi lại, duyệt, khách trả, khách duyệt ----------
    h1 = moi('dv/hm', ten='Cổng trục cho cảng', lam_id=A, han=ng(5), khach_duyet=True)
    hb = lambda m, i, viec, **k: lam(m, 'dv/hm/buoc', id=i, viec=viec, **k)  # noqa: E731
    hb(a, h1, 'gui', link=L)
    t.sql("UPDATE dv_buoc SET luc=? WHERE hm_id=? AND viec='Gửi duyệt'", f'{ng(-2)}T08:00:00', h1)
    hb(ql, h1, 'tra', nd='Thiếu bản vẽ mặt cắt')
    t.sql("UPDATE dv_buoc SET luc=? WHERE hm_id=? AND viec LIKE '% trả sửa'", f'{ng(-2)}T10:30:00', h1)
    d = ls()
    r = d['ds'][0]
    ok('lượt trả: đúng việc, người, lý do, chờ 150 phút, là lần đầu', d['tong'] == 1 and (r['loai'], r['doi'], r['kq'], r['ai'], r['nd'], r['cho'], r['dau'], r['lam']) == ('hm', h1, 'tra', Q, 'Thiếu bản vẽ mặt cắt', 150, True, [A]), r)
    ok('trả ngay lần đầu thì tỉ lệ là 0%, không phải chưa có', d['tk']['noi_bo']['ti_le'] == 0 and d['tk']['noi_bo']['cho'] == 150, d['tk'])
    hb(a, h1, 'gui', nd='Đã thêm')
    hb(ql, h1, 'duyet')
    hb(ql, h1, 'khach_tra', nd='Khách muốn đổi màu')
    hb(a, h1, 'gui', nd='Đã đổi màu')
    hb(ql, h1, 'duyet')
    hb(ql, h1, 'khach_duyet', khach_ten='Chị Lan, phòng dự án', khach_ngay=ng(0), nd='Email')
    tk = ls()['tk']
    ok('đếm đủ bốn kết quả', [tk[k] for k in ('tong', 'duyet', 'tra', 'khach_duyet', 'khach_tra')] == [5, 2, 1, 1, 1], tk)
    ok('duyệt ở lần gửi sau không tính là lần đầu', (tk['noi_bo']['dau'], tk['noi_bo']['dat']) == (1, 0), tk)
    r = ls(kq='khach_duyet')['ds']
    ok('khách duyệt: tên khách có dấu phẩy vẫn đúng, người ghi hộ, chờ tính từ lúc nội bộ duyệt', len(r) == 1 and r[0]['khach'] == 'Chị Lan, phòng dự án' and r[0]['ai'] == Q and r[0]['cho'] == 0, r)
    ok('chọn một kết quả thì số trên thẻ giữ nguyên, số dòng đổi theo', ls(kq='tra')['tk'] == tk and ls(kq='tra')['tong'] == 1)

    ok('lọc gộp cả hai bên', (ls(kq='dat')['tong'], len(ls(kq='sua')['ds'])) == (3, 2))

    # ---------- Nhiều cấp, nhiều người ----------
    ds = [moi('nhan_vien/luu', name=f'Người duyệt {i}', username=f'duyet{i}', password=t.mk, role='truong_nhom', active=True) for i in range(3)]
    may = []
    for i in range(3):
        m = type(ql)(t.port)
        m.post('login', username=f'duyet{i}', password=t.mk)
        may.append(m)
    h2 = moi('dv/hm', ten='Hai cấp duyệt', lam_id=B, han=ng(5), khach_duyet=False, duyet_id=ds[0], duyet2_id=ds[2], dong=[[ds[1]]])
    hb(b, h2, 'gui', link=L)
    hb(may[0], h2, 'duyet')
    r = ls(q='Hai cấp')['ds']
    ok('mới một người duyệt thì chưa tính là qua lần đầu', len(r) == 1 and r[0]['cap'] == 'Cấp 1/2, còn chờ 1 người' and not r[0]['dau'], r)
    hb(may[1], h2, 'duyet')
    hb(may[2], h2, 'duyet')
    d = ls(q='hai cap')
    ok('ba lượt, chỉ cấp cuối khép lần gửi', [(x['ai'], x['cap'], x['dau']) for x in d['ds']] == [(ds[2], 'Cấp 2/2', True), (ds[1], 'Cấp 1/2', False), (ds[0], 'Cấp 1/2, còn chờ 1 người', False)], d['ds'])
    ok('tỉ lệ lần đầu theo bộ lọc đang chọn', d['tk']['noi_bo']['ti_le'] == 100 and ls()['tk']['noi_bo']['ti_le'] == 50, d['tk'])

    # ---------- Bài nội dung, sản xuất ----------
    bai = moi('dv/bai', a, ten='Bài cho trang', kenh='web', nd='Nội dung', viet_id=A, ngay=ng(3))
    lam(a, 'dv/bai/buoc', id=bai, viec='gui')
    lam(ql, 'dv/bai/buoc', id=bai, viec='tra', nd='Sửa đoạn mở đầu')
    lam(a, 'dv/bai/buoc', id=bai, viec='gui')
    lam(ql, 'dv/bai/buoc', id=bai, viec='duyet', dau=ql.get('dv/bai/mot', id=bai)[1].get('dau'))
    ok('bài: hai lượt', [(x['kq'], x['lam'], x['cho']) for x in ls(loai='bai')['ds']] == [('duyet', [A], 0), ('tra', [A], 0)], ls(loai='bai')['ds'])
    sx = moi('dv/sx', loai='video', ten='Video lắp dựng', lam_id=A, lam2_id=B, han=ng(4))
    buoc = lambda m, viec, **k: lam(m, 'dv/sx/buoc', id=sx, viec=viec, **k)  # noqa: E731
    buoc(a, 'toi')
    buoc(a, 'toi', link=L)
    buoc(ql, 'duyet')
    buoc(b, 'toi', link=L)
    buoc(ql, 'tra', nd='Âm thanh nhỏ quá')
    buoc(b, 'toi', link=L)
    buoc(ql, 'duyet', khach_ten='Anh Minh', khach_ngay=ng(0), nd='Khách nhắn đồng ý')
    d = ls(loai='sx')
    ok('sản xuất: mỗi bước duyệt có lần đầu riêng, khách duyệt nhận ra được', [(x['kq'], x['cap'], x['dau'], x['khach'], x['cho']) for x in d['ds']] ==
       [('khach_duyet', 'Duyệt video', False, 'Anh Minh', 0), ('tra', 'Duyệt video', True, '', 0), ('duyet', 'Duyệt kịch bản', True, '', 0)], d['ds'])
    ok('người làm lọc được ở cả vai làm video', ls(loai='sx', lam=B)['tong'] == 3)

    # ---------- Báo cáo gửi khách, bài học ----------
    ql.post('dv/bct/soan', ngay=ng(0))
    bc = lambda m, viec, **k: lam(m, 'dv/bct/buoc', id=ql.get('dv/bct')[1]['bc']['id'], so=ql.get('dv/bct')[1]['bc']['so'], viec=viec, da_xem=True, **k)  # noqa: E731
    bc(ql, 'gui')
    bc(may[0], 'tra', nd='Thêm lời mở đầu')
    bc(ql, 'gui')
    bc(may[0], 'duyet')
    d = ls(loai='bct')
    ok('báo cáo: hai lượt, tên theo kỳ, người làm là người gửi', [(x['kq'], x['ai'], x['lam']) for x in d['ds']] == [('duyet', ds[0], [Q]), ('tra', ds[0], [Q])] and 'tuần' in d['ds'][0]['ten'], d['ds'])
    st, r = a.post('dv/tri/bh', xay_ra='Gửi nhầm bản cũ', anh_huong='Trễ một ngày', de_lot='Không ai kiểm', doi_gi='Thêm bước kiểm')
    bh = r['id']
    lam(ql, 'dv/tri/bh/tra', id=bh, nd='Ghi rõ hơn')
    ok('bài học: người viết thấy lời trả', [x['nd'] for x in ls(a, loai='bh')['ds']] == ['Ghi rõ hơn'])
    ok('bài học: người khác không biết ai viết, lời trả là gì', ls(b, loai='bh')['tong'] == 0)

    # ---------- Khách bấm ở cổng đối tác ----------
    h3 = moi('dv/hm', ten='Việc khách tự duyệt', lam_id=A, han=ng(5), khach_duyet=True)
    hb(a, h3, 'gui', link=L)
    hb(ql, h3, 'duyet')
    luc = core.bay_gio()
    t.sql('INSERT INTO dv_dt(ten,vai,boi,created,updated) VALUES(?,?,?,?,?)', 'Khách Hà', 'duyet', Q, luc, luc)
    k = t.sql('SELECT MAX(id) FROM dv_dt')[0][0]
    t.sql('UPDATE dv_hm SET chia=1,dt_duyet=? WHERE id=?', k, h3)
    db = core.mo_db(t.db_path)
    nguoi = C.nguoi(db, k, luc)
    CB.buoc(db, nguoi, {'id': h3, 'viec': 'khach_duyet', 'ban': C.ban(C.lay(db, nguoi, h3))})
    db.commit()
    db.close()
    r = ls(kq='khach_duyet', q='tự duyệt')['ds']
    ok('khách bấm ở cổng: có tên khách, không có người ghi hộ', len(r) == 1 and (r[0]['khach'], r[0]['ai']) == ('Khách Hà', None), r)

    t.sql("UPDATE dv_buoc SET viec='Tên cũ '||substr(viec,instr(viec,' duyệt')+1) WHERE hm_id=? AND viec LIKE '% duyệt'  AND viec<>'Gửi duyệt'", h3)
    ok('đổi tên công ty thì lượt cũ vẫn còn', [x['kq'] for x in ls(q='tự duyệt')['ds']] == ['khach_duyet', 'duyet'], ls(q='tự duyệt')['ds'])
    t.sql("INSERT INTO dv_buoc(hm_id,user_id,viec,nd,luc) VALUES(?,?,'Đổi người duyệt','x',?)", h3, Q, luc)
    ok('đổi người duyệt không phải một lượt duyệt', ls(q='tự duyệt')['tong'] == 2)

    # ---------- Bảng theo người duyệt, bộ lọc ----------
    d = ls()
    ok('bảng theo người cộng lại bằng tổng, khách một dòng cuối', sum(n['so'] for n in d['nguoi']) == d['tk']['tong'] == d['tong'] and d['nguoi'][-1]['khach'] and d['nguoi'][-1]['ai'] is None, d['nguoi'])
    ok('lọc theo người duyệt: chỉ lượt của người đó, lượt khách do người đó ghi hộ không tính', {x['ai'] for x in ls(duyet=ds[0])['ds']} == {ds[0]} and all(not x['kq'].startswith('khach') for x in ls(duyet=Q)['ds']))
    ok('lọc khách', {x['kq'] for x in ls(duyet='khach')['ds']} == {'khach_duyet', 'khach_tra'})
    ok('lọc phần tôi duyệt, phần tôi làm', ls(may[2], duyet='toi')['tong'] == 1 and ls(b, lam='toi')['tong'] == 6, (ls(b, lam='toi')['ds']))
    ok('danh sách người để chọn không đổi theo bộ lọc', ls(duyet=ds[0])['nguoi_duyet'] == d['nguoi_duyet'] == sorted({Q, *ds}))
    ok('lọc ngày: tính cả ngày đầu và cuối', ls(tg=ng(-2))['tong'] == 1 and ls(tg=f'{ng(-2)}..{ng(0)}')['tong'] == d['tong'] and ls(tg=ng(-1))['tong'] == 0)
    ok('lọc ngày không làm mất mốc gửi ở ngoài kỳ', ls(tg=ng(-2))['ds'][0]['cho'] == 150)
    ok('tìm trong tên và lý do, không cần dấu', ls(q='mat cat')['tong'] == 1 and ls(q='cong truc')['tong'] == 5)
    p = [ls(moi_trang=4, trang=i) for i in range(1, 7)]
    ok('phân trang: đủ, không trùng, mới trước', [(x['loai'], x['id']) for q in p for x in q['ds']] == [(x['loai'], x['id']) for x in d['ds']] and [x['luc'] for x in d['ds']] == sorted((x['luc'] for x in d['ds']), reverse=True))
    ok('tham số sai báo 400', [ql.get('dv/ls-duyet', **k)[0] for k in ({'kq': 'x'}, {'loai': 'x'}, {'tg': '2026-13'}, {'duyet': 'x'}, {'lam': "1' OR 1=1"}, {'trang': 0}, {'moi_trang': 1000})] == [400] * 7)

    # ---------- Phạm vi được xem ----------
    da = ls(a)
    ok('nhân viên chỉ thấy lượt của việc mình được thấy', {x['doi'] for x in da['ds'] if x['loai'] == 'hm'} == {h1, h3} and 'bct' not in da['loai'] and all(x['loai'] != 'bct' for x in da['ds']) and da['xem_het'] is False, da['ds'])
    ok('số thống kê của nhân viên cũng chỉ trong phần đó', da['tk']['tong'] == da['tong'] == len(da['ds']) and ls(b, loai='bai')['tong'] == 0 and ls(a, q='Hai cấp')['tk']['tong'] == 0)

    # ---------- Dữ liệu cũ ----------
    cu = moi('dv/hm', ten='Nhập từ bảng cũ', lam_id=A, han=ng(5), khach_duyet=False)
    t.sql("UPDATE dv_hm SET tt=1 WHERE id=?", cu)
    hb(ql, cu, 'duyet')
    r = ls(q='bảng cũ')
    ok('không có dấu lần gửi thì giờ chờ để trống, không tính vào trung bình', r['ds'][0]['cho'] is None and r['tk']['noi_bo']['co_cho'] == 0 and r['tk']['noi_bo']['cho'] is None, r)
    lam(ql, 'dv/hm/bo', id=cu)
    ok('hạng mục đã bỏ thì thôi hiện, như các màn khác', ls(q='bảng cũ')['tong'] == 0)
    ok('giờ ghi là giờ thật', dt.datetime.fromisoformat(ls()['ds'][0]['luc']).date().isoformat() == ng(0))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
