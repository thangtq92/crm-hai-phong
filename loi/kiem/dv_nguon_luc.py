"""Nguồn lực và Skill của dự án Dịch vụ: khung kỹ năng, chấm có bằng chứng, chỗ chỉ một người biết, đơn vị thuê ngoài, thư viện skill, ghi lần dùng, lệnh cho AI không lộ tiền, số điện thoại, tên khách; quyền, sửa chồng, bấm hai lần, dữ liệu mẫu."""
import json

from kiem.dich_vu import ng, sua_khai

NL, AG, SK = 'dv/nl', 'dv/ag', 'dv/sk'


def kiem(t):
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2
    A, B = t.id1, t.id2

    def ko(ten, kq, ma=(400,)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    def vai(uid, v):
        t.sql('UPDATE users SET role=? WHERE id=?', v, uid)

    t.sql("INSERT INTO dv_dt(ten,chuc,vai,created,updated) VALUES('Trần Thị Lan','Trưởng phòng','dau_moi','2026-01-01','2026-01-01'),('Phạm Văn Bình','Nhân viên','lam','2026-01-01','2026-01-01')")
    d1, d2 = (r[0] for r in t.sql("SELECT id FROM dv_dt WHERE ten IN('Trần Thị Lan','Phạm Văn Bình') ORDER BY id"))

    # ---------- Quyền ----------
    DOC, GHI = ('dv/nl', 'dv/nl/bang', 'dv/nl/mot', 'dv/nl/ky-nang', 'dv/ag', 'dv/ag/mot'), ('dv/nl', 'dv/nl/khung', 'dv/ag', 'dv/ag/cham', 'dv/ag/loi', 'dv/ag/bo')
    ok('nhân viên không đọc được đánh giá, đơn vị thuê ngoài', all(a.get(p, loai='u', ai=A, id=1)[0] == 403 for p in DOC), [a.get(p)[0] for p in DOC])
    ok('nhân viên không chấm được ai', all(a.post(p, id=1)[0] == 403 for p in GHI))
    vai(B, 'pho_ql')
    ok('xem được cả dự án mà không có quyền Nguồn lực thì vẫn không thấy điểm', all(b.get(p, loai='u', ai=A, id=1)[0] == 403 for p in DOC))
    vai(B, 'dieu_phoi')
    ok('điều phối đọc được, không chấm được', b.get('dv/nl')[0] == 200 and b.get('dv/nl')[1]['sua'] is False and all(b.post(p, id=1)[0] == 403 for p in GHI))
    vai(B, 'nv')
    ok('chưa đăng nhập thì không vào được', t.la.get('dv/nl')[0] == 401 and t.la.get('dv/sk')[0] == 401)

    # ---------- Khung kỹ năng ----------
    d = ql.get(NL)[1]
    ok('chưa chọn khung: màn trống, có khung mẫu để lấy', d['ds'] == [] and len(d['mau']) > 9 and d['luc'] == '', d.get('ds'))
    K = [dict(ten='Viết bài', mang='Nội dung', can=3), dict(ten='Dựng video', mang='Video', can=2), dict(ten='Đọc số liệu', mang='Dữ liệu', can=3), dict(ten='Chạy quảng cáo', mang='Quảng cáo', can=2)]
    ok('lưu khung', ql.post(NL + '/khung', ds=K, luc='')[0] == 200)
    ko('khung người khác vừa sửa thì báo, không đè', ql.post(NL + '/khung', ds=K, luc=''), (409,))
    luc = lambda: ql.get(NL)[1]['luc']  # noqa: E731
    for ten, ds in (('trống', []), ('trùng tên', [K[0], dict(K[0], ten='viet bai')]), ('mức cần 0', [dict(K[0], can=0)]), ('thiếu mảng', [dict(K[0], mang='')]), ('không phải danh sách', 'x')):
        ko('khung sai bị chặn: ' + ten, ql.post(NL + '/khung', ds=ds, luc=luc()))
    ok('chưa chấm ai: báo chưa đánh giá, không báo là không ai đạt', {k['tt'] for k in ql.get(NL)[1]['ds']} == {'chua'})

    # ---------- Chấm ----------
    def dong(loai, ai):
        return {k['ky_nang']: k for k in ql.get(NL + '/mot', id=f'{loai}-{ai}')[1]['ds']}

    def cham(loai, ai, **k):
        co, ds = dong(loai, ai), k.pop('ds')
        return ql.post(NL, loai=loai, ai=ai, ds=[dict(ky_nang=n, updated=co[n]['updated'], **v) for n, v in ds.items()], **k)
    ko('chấm dưới mức cần mà không có bằng chứng thì chặn', cham('dt', d1, ds={'Viết bài': dict(muc=1, can=3)}))
    ok('có bằng chứng thì chấm được', cham('dt', d1, ds={'Viết bài': dict(muc=1, can=3, bang='Hai bài tháng này phải viết lại', huong='dao_tao', chan='gio')})[1].get('so') == 1)
    r = dong('dt', d1)['Viết bài']
    ok('giữ đủ bằng chứng, hướng xử lý, chỗ vướng, ai chấm', (r['muc'], r['can'], r['huong'], r['chan'], bool(r['boi']), r['xn']) == (1, 3, 'dao_tao', 'gio', True, ''), r)
    for ten, v in (('mức 5', dict(muc=5, can=3)), ('mức chữ', dict(muc='giỏi', can=3)), ('hướng lạ', dict(muc=3, can=3, huong='duoi_viec')), ('vướng lạ', dict(muc=3, can=3, chan='x'))):
        ko('chấm sai bị chặn: ' + ten, cham('u', A, ds={'Viết bài': v}))
    ko('ngày tương lai bị chặn', cham('u', A, ngay=ng(2), ds={'Viết bài': dict(muc=3, can=3)}))
    ko('kỹ năng ngoài khung bị chặn', ql.post(NL, loai='u', ai=A, ds=[dict(ky_nang='Nấu ăn', muc=1, can=0)]), (409,))
    ko('người không có trong dự án bị chặn', ql.post(NL, loai='dt', ai=99999, ds=[dict(ky_nang='Viết bài', muc=3, can=3)]), (404,))
    ko('chấm chồng lên bản người khác vừa lưu thì báo', ql.post(NL, loai='dt', ai=d1, ds=[dict(ky_nang='Viết bài', muc=3, can=3, updated='')]), (409,))
    ok('đã chấm chồng bị chặn thì điểm cũ còn nguyên', dong('dt', d1)['Viết bài']['muc'] == 1)
    x1, x2 = (ql.post(NL, loai='u', ai=A, ma_gui='nl-1', ds=[dict(ky_nang='Viết bài', muc=4, can=3, bang='Dạy lại cho hai bạn mới')]) for _ in range(2))
    ok('bấm lưu hai lần chỉ ghi một', x1 == x2 and x1[0] == 200 and t.sql("SELECT COUNT(*) FROM dv_nk WHERE loai='nl' AND viec LIKE 'Viết bài%' AND doi_id IN(SELECT id FROM dv_nl WHERE loai='u')")[0][0] == 1, (x1, x2))
    cham('u', B, ds={'Dựng video': dict(muc=1, can=2, bang='Video đầu phải thuê sửa lại')})
    s = {k['ten']: k for k in ql.get(NL)[1]['ds']}
    ok('một người làm được: nhắc phụ thuộc một người', s['Viết bài']['tt'] == 'mot' and s['Viết bài']['u']['cao'] == 4 and s['Viết bài']['dt']['cao'] == 1, s['Viết bài'])
    ok('đã chấm mà không ai đạt', s['Dựng video']['tt'] == 'trong' and s['Đọc số liệu']['tt'] == 'chua', s['Dựng video'])
    t.sql("UPDATE dv_nl SET ngay=? WHERE loai='u' AND ai=?", ng(-300), B)
    y1, n1 = (cham('u', B, ds={'Dựng video': dict(muc=1, can=2, bang='Video đầu phải thuê sửa lại')}), dong('u', B)['Dựng video'])
    y2, n2 = (cham('u', B, het=True, ds={'Dựng video': dict(muc=1, can=2, bang='Video đầu phải thuê sửa lại')}), dong('u', B)['Dựng video'])
    ok('mục không đổi thì giữ ngày chấm cũ, không thành mới', y1[1].get('so') == 0 and n1['ngay'] == ng(-300) and n1['cu'], (y1, n1))
    ok('nói rõ đã xem lại hết thì mới ghi ngày mới', y2[1].get('so') == 1 and n2['ngay'] == ng(0) and not n2['cu'], (y2, n2))
    cham('dt', d1, xn='Trần Thị Lan', het=True, ds={'Viết bài': dict(muc=1, can=3, bang='Hai bài tháng này phải viết lại', huong='dao_tao', chan='gio')})
    ok('người phía khách cùng xác nhận được ghi lại', dong('dt', d1)['Viết bài']['xn'] == 'Trần Thị Lan')
    cham('dt', d1, ds={'Viết bài': dict(muc=2, can=3, bang='Bài mới nhất chỉ sửa nhẹ', huong='dao_tao')})
    ok('đổi điểm thì lời xác nhận cũ không còn giá trị', dong('dt', d1)['Viết bài']['xn'] == '')
    ok('lịch sử giữ điểm cũ, điểm mới', any('mức 1 thành 2' in i['viec'] for i in ql.get(NL + '/mot', id=f'dt-{d1}')[1]['lich_su']))
    ok('nhật ký chung không ghi điểm', not t.sql("SELECT 1 FROM nhat_ky WHERE viec='Đánh giá năng lực' AND chi_tiet LIKE '%mức%'"))
    bg = ql.get(NL + '/bang', loai='dt')[1]
    ok('bảng một bên: đúng người, đúng ô, đếm khớp', bg['tong'] == 2 and bg['o'][str(d1)]['Viết bài']['muc'] == 2 and bg['so']['thieu'] == 1 and bg['so']['xn'] == 1 and not any('Trần' in json.dumps(v, ensure_ascii=False) for v in bg['o'].values()), bg['so'])
    kn = ql.get(NL + '/ky-nang', id='Viết bài')[1]
    ok('một kỹ năng: xếp người giỏi trước, đủ hai bên', [(n['loai'], n['muc']) for n in kn['nguoi']] == [('u', 4), ('dt', 2)] and ql.get(NL + '/ky-nang', id='Nấu ăn')[0] == 404, kn)
    ok('bảng chia trang và tìm được người', ql.get(NL + '/bang', loai='dt', moi_trang=1)[1]['tong'] == 2 and len(ql.get(NL + '/bang', loai='dt', moi_trang=1)[1]['ds']) == 1 and ql.get(NL + '/bang', loai='dt', q='binh')[1]['tong'] == 1)
    ko('bên lạ bị chặn', ql.get(NL + '/bang', loai='ag'))
    ok('đổi tên kỹ năng thì điểm đi theo', ql.post(NL + '/khung', luc=luc(), ds=[dict(K[0], ten='Viết bài, biên tập', cu='Viết bài'), *K[1:]])[0] == 200 and dong('dt', d1)['Viết bài, biên tập']['muc'] == 2)
    ko('đổi tên trùng kỹ năng khác thì chặn', ql.post(NL + '/khung', luc=luc(), ds=[dict(K[0], ten='Dựng video', cu='Viết bài, biên tập')]))
    cham('u', B, ds={'Dựng video': dict(muc='')})
    ok('bỏ đánh giá thì về chưa đánh giá, không thành mức 0', dong('u', B)['Dựng video']['muc'] is None)
    t.sql('UPDATE dv_dt SET bo=1 WHERE id=?', d1)
    ok('người đã rời dự án không còn tính vào bảng', ql.get(NL + '/bang', loai='dt')[1]['so']['thieu'] == 0 and ql.get(NL + '/mot', id=f'dt-{d1}')[0] == 404)
    t.sql('UPDATE dv_dt SET bo=0 WHERE id=?', d1)

    # ---------- Đơn vị thuê ngoài ----------
    G = dict(ten='Đơn vị quảng cáo', mang='Quảng cáo', pham_vi='Chạy quảng cáo', dau_moi='Lê Thị Hoa', thue_boi='khach', tu=ng(-200), den=ng(20), giu_gi='Tài khoản quảng cáo', lam_id=A)
    g1, lai = (ql.post(AG, **G, ma_gui='ag-1')[1].get('id') for _ in range(2))
    ok('thêm đơn vị, bấm hai lần không trùng', g1 and g1 == lai and ql.get(AG)[1]['tong'] == 1)
    ko('thêm lại đúng tên, đúng mảng thì chặn', ql.post(AG, **G))
    for ten, k in (('không tên', dict(ten='')), ('không mảng', dict(mang='')), ('ngày ngược', dict(den=ng(-300))), ('ngày sai', dict(den='mai')), ('ghi mật khẩu', dict(giu_gi='Page, mật khẩu: abc12345')), ('link lạ', dict(link='javascript:alert(1)')), ('ai thuê lạ', dict(thue_boi='x'))):
        ko('đơn vị sai bị chặn: ' + ten, ql.post(AG, **{**G, 'ten': 'Đơn vị khác', **k}))
    g2 = ql.post(AG, **{**G, 'ten': 'Đơn vị quảng cáo hai', 'den': '', 'giu_gi': '', 'pham_vi': ''})[1]['id']
    ds = {g['id']: g for g in ql.get(AG)[1]['ds']}
    nhac = {i: ' | '.join(n['chu'] for n in g['nhac']) for i, g in ds.items()}
    ok('nhắc sắp hết hạn mà giữ tài khoản, cùng mảng, thiếu hạn, thiếu phạm vi', 'Còn 20 ngày, nhận lại tài khoản trước' in nhac[g1] and 'Cùng mảng' in nhac[g1] and 'Chưa có ngày hết hạn' in nhac[g2] and 'Chưa ghi phạm vi' in nhac[g2], nhac)
    so = ql.get(AG)[1]['so']
    ok('ô đếm khớp danh sách khi lọc', all(ql.get(AG, loc=k)[1]['tong'] == so[k] for k in ('thue', 'han', 'trung', 'giu', 'cham', 'dung')), so)
    th = ql.get(AG)[1]['thang']
    ko('chấm thấp mà không nêu việc cụ thể thì chặn', ql.post(AG + '/cham', id=g1, ky=th, kq=2))
    ko('không chấm tiêu chí nào thì chặn', ql.post(AG + '/cham', id=g1, ky=th))
    for ky in ('2999-01', 'x', None, '2026-Q1', '2026-13', []):
        ko(f'tháng sai bị chặn: {ky}', ql.post(AG + '/cham', id=g1, ky=ky, kq=4))
    ok('chấm một phần: chỉ tính phần đã chấm', ql.post(AG + '/cham', id=g1, ky=th, kq=4, chat=2, nx='Hai bài phải làm lại từ đầu')[0] == 200)
    m = ql.get(AG + '/mot', id=g1)[1]
    ok('điểm chung theo trọng số, ghi rõ chấm mấy tiêu chí', (m['cham'][0]['diem'], m['cham'][0]['co'], m['cham'][0]['hen']) == (3.2, 2, None) and sum(c['nang'] for c in m['tieu_chi']) == 100, m['cham'])
    ko('người khác chấm trước thì báo', ql.post(AG + '/cham', id=g1, ky=th, kq=5), (409,))
    ok('chấm lại được, lịch sử còn bản cũ', ql.post(AG + '/cham', id=g1, ky=th, kq=5, luc=m['cham'][0]['luc'])[0] == 200 and sum('hấm' in i['viec'] for i in ql.get(AG + '/mot', id=g1)[1]['lich_su']) == 2)
    ko('sửa chồng đơn vị thì báo', ql.post(AG, **{**G, 'id': g1, 'ten': 'Tên khác', 'updated': '2020-01-01'}), (409,))
    ok('đang thuê bên ngoài làm được mảng đó thì không báo trống người', next(k for k in ql.get(NL)[1]['ds'] if k['ten'] == 'Chạy quảng cáo')['tt'] == 'thue')
    ql.post(AG, **{**G, 'id': g1, 'tt': 0})
    ok('đã dừng mà còn giữ tài khoản: báo đỏ', any(n['muc'] == 'do' and 'còn giữ tài khoản' in n['chu'] for n in next(g for g in ql.get(AG)[1]['ds'] if g['id'] == g1)['nhac']))

    # ---------- Skill ----------
    S = dict(ten='Viết bài thử', nhom='Nội dung', khi='Cần một bài cho một kênh', vao='Kênh\nNgười đọc', buoc='Đọc đề\nViết', ra='Một bài', kiem='Đủ nguồn chưa', mc='khach,bang_chung', duyet=True)
    s1, s1b = (ql.post(SK, **S, ma_gui='sk-1')[1].get('id') for _ in range(2))
    ok('viết skill, bấm hai lần không trùng', s1 and s1 == s1b and ql.get(SK)[1]['tong'] == 1)
    ok('nhân viên đọc được thư viện, không sửa được', a.get(SK)[0] == 200 and all(a.post(p, id=s1)[0] == 403 for p in (SK, SK + '/tt', SK + '/bo', SK + '/mau')) and a.get(SK + '/mau')[0] == 403)
    for ten, k in (('không tên', dict(ten='')), ('phần hồ sơ lạ', dict(mc='abc')), ('nhóm lạ', dict(nhom='X')), ('trùng tên', {}), ('dài quá', dict(ten='Khác', buoc='a' * 4100)), ('mật khẩu', dict(ten='Khác', buoc='Vào Page, mật khẩu: abc12345'))):
        ko('skill sai bị chặn: ' + ten, ql.post(SK, **{**S, **k}))
    ko('người viết không tự bật khi chưa dùng thử', ql.post(SK + '/tt', id=s1, tt=1))
    ko('nhân viên chưa dùng được skill nháp', a.post(SK + '/dung', id=s1), (403,))
    ok('danh sách chọn của nhân viên không có skill nháp', a.get(SK + '/chon')[1]['sk'] == [] and len(ql.get(SK + '/chon')[1]['sk']) == 1)
    h1 = ql.post('dv/hm', ten='Bài giới thiệu', lam_id=A, han=ng(5), mo_ta='Gửi chị Lan xem, ngân sách 25 triệu, gọi 0912 345 678, đạt 2 triệu lượt xem', xong_khi='Bài đăng được', khach_duyet=False)[1]['id']
    h2 = ql.post('dv/hm', ten='Việc của người khác', lam_id=B, han=ng(3), khach_duyet=False)[1]['id']
    t.sql("UPDATE dv_hm SET han='' WHERE id=?", h2)
    c1, c2 = (ql.post(SK + '/dung', id=s1, hm=h1)[1]['id'] for _ in range(2))
    ok('chép lệnh hai lần chỉ có một dòng chờ kết quả', c1 == c2 and len(ql.get(SK)[1]['cho']) == 1)
    ko('chưa đạt mà không nói vì sao thì chặn', ql.post(SK + '/kq', id=c1, kq=1))
    for k in (dict(kq=5), dict(kq='tốt'), dict(kq=1, ly='x'), dict(kq=2, phut=99999), dict()):
        ko(f'kết quả sai bị chặn: {k}', ql.post(SK + '/kq', id=c1, **k))
    ok('ghi kết quả, cho phép số phút âm khi tốn thêm giờ', ql.post(SK + '/kq', id=c1, kq=1, ly='cach_lam', phut=-15)[0] == 200)
    ko('nhân viên không sửa được lần dùng của người khác', a.post(SK + '/kq', id=c1, kq=2), (404,))
    ok('đã dùng thử thì người viết bật được', ql.post(SK + '/tt', id=s1, tt=1)[0] == 200)
    ko('nhân viên không gắn được hạng mục mình không thấy', a.post(SK + '/dung', id=s1, hm=h2, kq=2), (404,))
    for n in range(5):
        a.post(SK + '/dung', id=s1, hm=h1, kq=2 if n < 2 else 1, ly='' if n < 2 else 'su_that', phut=10, nx=f'lần {n}')
    d = ql.get(SK)[1]
    k = d['ds'][0]
    ok('dưới một nửa dùng ngay sau năm lần thì nhắc sửa', (k['lan'], k['ngay'], k['ty'], k['yeu'], d['so']['yeu'], d['so']['phut']) == (6, 2, 33, True, 1, 35) and ql.get(SK, tt='yeu')[1]['tong'] == 1, (k, d['so']))
    m = ql.get(SK + '/mot', id=s1)[1]
    ok('nói rõ sửa ở đâu: lỗi do sai sự thật thì chỉ về Hồ sơ dự án', m['ly'][0]['n'] == 3 and 'Hồ sơ dự án' in m['ly'][0]['sua'], m['ly'])
    rieng = b.get(SK + '/mot', id=s1)[1]
    ok('không xem được cả dự án thì chỉ thấy lần dùng của mình, số tổng vẫn đủ', rieng['cac_lan'] == [] and rieng['lan'] == 6 and len(a.get(SK + '/mot', id=s1)[1]['cac_lan']) == 5)
    ko('đã có kết quả thì không bỏ được', ql.post(SK + '/khong', id=c1))
    ok('sửa cách làm của skill đang dùng: thành bản mới, về nháp, số đo tính lại', ql.post(SK, **{**S, 'id': s1, 'buoc': 'Đọc đề\nHỏi lại\nViết', 'updated': m['updated']})[0] == 200)
    m2 = ql.get(SK + '/mot', id=s1)[1]
    ok('bản mới tách số đo, bản cũ còn trong lịch sử', (m2['pb'], m2['tt'], m2['lan'], m2['ban'][0]['lan']) == (2, 0, 0, 6) and 'trước đó' in m2['lich_su'][0]['nd'], (m2['pb'], m2['ban']))
    ko('sửa chồng skill thì báo', ql.post(SK, **{**S, 'id': s1, 'updated': m['updated'], 'pb': m['pb']}), (409,))
    vai(B, 'cmo')
    ok('người khác bật bản mới được ngay', b.post(SK + '/tt', id=s1, tt=1, updated=m2['updated'])[0] == 200)
    vai(B, 'nv')

    # ---------- Soạn lệnh ----------
    t.sql("UPDATE dv_tri SET bo=1 WHERE loai='cam'")
    kq = a.post(SK + '/lenh', sk=s1, hm=h1, them='Gọi anh Bình hoặc Trần Thị Lan, giá 1.500.000đ đến 2 tỷ, mail lan@vd.vn')
    l_ = kq[1].get('lenh', '')
    ok('lệnh có đủ mục tiêu, xong khi, ngữ cảnh, đầu vào, đầu ra, điều cấm, tự kiểm', kq[0] == 200 and all(c in l_ for c in ('MỤC TIÊU', 'XONG KHI', 'NGỮ CẢNH DỰ ÁN', 'ĐẦU VÀO', 'CÁC BƯỚC', 'TRẢ VỀ', 'KHÔNG ĐƯỢC LÀM', 'TỰ KIỂM', '1. Đọc đề')), kq)
    ok('lệnh không lộ tiền, số điện thoại, email, tên người phía khách, kể cả gọi tắt', not any(c in l_ for c in ('25 triệu', '0912', '1.500.000', '2 tỷ', 'Lan', 'Bình', '@vd')), [c for c in ('25 triệu', '0912', '1.500.000', '2 tỷ', 'Lan', 'Bình', '@vd') if c in l_])
    ok('số đếm không bị nhầm là tiền', '2 triệu lượt xem' in l_)
    mu = ' | '.join(i['chu'] for i in kq[1]['mu'])
    ok('điểm mù nêu đúng chỗ hở của lệnh', all(c in mu for c in ('viết cho ai', 'bằng chứng', 'chưa có ai duyệt', 'ẩn')) and kq[1]['mu'][0]['muc'] == 'do', mu)
    mu = ' | '.join(i['chu'] for i in ql.post(SK + '/lenh', sk=s1, hm=h2)[1]['mu'])
    ok('hạng mục thiếu tiêu chí xong, thiếu hạn, chưa dán đầu vào thì nhắc', all(c in mu for c in ('xong khi nào', 'chưa có hạn', 'Chưa dán đầu vào')), mu)
    ok('không chọn hạng mục vẫn soạn được, có nhắc', 'Chưa chọn hạng mục' in ql.post(SK + '/lenh', sk=s1)[1]['mu'][0]['chu'])
    ko('nhân viên không soạn được lệnh từ hạng mục mình không thấy', a.post(SK + '/lenh', sk=s1, hm=h2), (404,))
    ok('soạn lệnh không ghi gì vào dữ liệu', t.sql('SELECT COUNT(*) FROM dv_sk_dung')[0][0] == 6)
    vai(B, 'ke_toan')
    ok('vai không có quyền Skill thì không vào được', b.get(SK)[0] == 403 and b.post(SK + '/lenh', sk=s1)[0] == 403)
    vai(B, 'nv')
    ok('thêm sáu skill mẫu, bấm lại không trùng', ql.post(SK + '/mau', ma=[i['ma'] for i in ql.get(SK + '/mau')[1]['ds']])[1]['so'] == 6 and ql.post(SK + '/mau', ma=['bai'])[1]['so'] == 0 and all(i['co'] for i in ql.get(SK + '/mau')[1]['ds']))
    ko('mã mẫu lạ bị chặn', ql.post(SK + '/mau', ma=['x', {}]))
    for k in ql.get(SK, moi_trang=100)[1]['ds']:
        t.sql('UPDATE dv_sk SET tt=1 WHERE id=?', k['id'])
        m = ql.get(SK + '/mot', id=k['id'])[1]
        ql.post(SK, **{i: m[i] for i in ('id', 'ten', 'nhom', 'khi', 'khong', 'vao', 'buoc', 'ra', 'kiem', 'vd', 'link', 'duyet', 'updated', 'pb')}, mc=m['mc'].split(','), giu_id=B)
        sau = ql.get(SK + '/mot', id=k['id'])[1]
        ok(f"chỉ đổi người giữ thì skill đang dùng không về nháp: {k['ten']}", (sau['giu_id'], sau['tt'], sau['pb']) == (B, 1, m['pb']), (sau['giu_id'], sau['tt'], sau['pb']))

    # ---------- Sai kiểu, điểm mù, dữ liệu mẫu ----------
    POST = ('nl', 'nl/khung', 'ag', 'ag/cham', 'ag/loi', 'ag/bo', 'sk', 'sk/mau', 'sk/tt', 'sk/bo', 'sk/loi', 'sk/lenh', 'sk/dung', 'sk/kq', 'sk/khong')
    sai = [(p, v) for p in POST for v in ('x', -1, None, [], {}, [1], ['a'], 1.5, True) for k in [dict.fromkeys(('id', 'ten', 'mang', 'ds', 'ai', 'loai', 'ky', 'luc', 'updated', 'kq', 'ly', 'phut', 'hm', 'sk', 'them', 'mc', 'ma', 'khi', 'tt', 'nd', 'muc', 'ngay', 'duyet', 'giu_id', 'nhom'), v)] if ql.post('dv/' + p, **k)[0] >= 500]
    sai += [(p, v) for p in ('nl', 'nl/bang', 'nl/mot', 'nl/ky-nang', 'ag', 'ag/mot', 'sk', 'sk/mot', 'sk/chon') for v in ('x', '-1', '', '99999999999999999999') if ql.get('dv/' + p, id=v, ai=v, loai=v, trang=v, moi_trang=v, tt=v, loc=v, nhom=v, q=v)[0] >= 500]
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai[:6])
    from crm import core, dv_luc, dv_skill, mau_dv_nl
    with core.LOCK:
        db = core.db()
        mu = [*dv_luc.diem_mu(db), *dv_skill.diem_mu(db)]
        ok('điểm mù có mức, câu, đường bấm; không nêu tên người', mu and all(m['muc'] in ('do', 'cam') and m['chu'] and m['duong'].startswith('#') for m in mu) and not any('Lan' in m['chu'] or 'Bình' in m['chu'] for m in mu), mu)
        BANG = ('dv_nl', 'dv_ag', 'dv_ag_diem', 'dv_sk', 'dv_sk_dung', 'dv_dt', 'dv_nk')
        dem = lambda: [db.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in BANG]  # noqa: E731
        truoc = dem()
        mau_dv_nl.tao(db, 1, [A, B, A])
        giua, dai = dem(), [r[0] for r in db.execute("SELECT ten FROM dv_ag WHERE mau=1 UNION SELECT ten FROM dv_sk WHERE mau=1") if '(mẫu)' not in r[0]]
        db.execute("UPDATE dv_nl SET ngay=ngay WHERE mau=1")
        mau_dv_nl.xoa(db)
        ok('dữ liệu mẫu tạo đủ bảng, xóa sạch, không đụng dữ liệu thật', all(g > t_ for g, t_ in zip(giua, truoc)) and dem() == truoc and not dai, (truoc, giua, dem(), dai))
        db.rollback()
    for p in ('nl', 'nl/bang?loai=u', 'ag', 'sk'):
        ok(f'mở {p} sau tất cả các bước vẫn được', ql.get('dv/' + p.split('?')[0], loai='u')[0] == 200)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
