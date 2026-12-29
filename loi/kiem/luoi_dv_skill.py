"""Lưới an toàn cho skill và soạn lệnh của dự án Dịch vụ, bổ sung phần dv_nguon_luc.py chưa soi: đọc lại từng ô đã ghi, bỏ, ghi chú, dòng chờ, dạng trả về.
Đọc: GET /api/dv/sk/mot, /api/dv/sk/mau, /api/dv/sk/chon
Ghi: POST /api/dv/sk/mau, /api/dv/sk/tt, /api/dv/sk/bo, /api/dv/sk/loi, /api/dv/sk/lenh, /api/dv/sk/dung, /api/dv/sk/kq, /api/dv/sk/khong"""
from crm.core import bo_dau
from kiem.dich_vu import ng, sua_khai

LA = 999999  # mã không có
S = dict(ten='Viết bài lưới', nhom='Nội dung', khi='Cần một bài cho một kênh', khong='Bài có giá', vao='Kênh đăng\nNgười đọc', buoc='Đọc đề\nViết nháp', ra='Một bài', kiem='Đủ nguồn chưa', vd='Bài mẫu', mc='khach,dn', link='https://vi.du/skill', duyet=True)


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2
    Q = ql.get('me')[1]['user']['id']

    def ko(ten, kq, ma):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)

    def vai(role):
        t.sql('UPDATE users SET role=? WHERE id=?', role, B)

    def mot(i, m=ql):
        return m.get('dv/sk/mot', id=i)[1]

    def lan():
        """Mọi lần dùng trong dữ liệu, để biết có gì đổi."""
        return t.sql('SELECT id,sk_id,pb,hm_id,user_id,kq,ly,phut,nx FROM dv_sk_dung ORDER BY id')
    s1 = ql.post('dv/sk', **S, giu_id=A)[1]['id']
    s2 = ql.post('dv/sk', **{**S, 'ten': 'Báo cáo lưới', 'nhom': 'Báo cáo', 'mc': ''})[1]['id']
    h1, h2 = (ql.post('dv/hm', ten=n, lam_id=u, han=ng(5), xong_khi='Có bản cuối', khach_duyet=False)[1]['id'] for n, u in (('Việc của A', A), ('Việc của B', B)))

    # ---------- /api/dv/sk/mot ----------
    st, m = ql.get('dv/sk/mot', id=s1)
    ok('mở skill: đọc lại đúng từng ô đã lưu', st == 200 and all(m[k] == S[k] for k in ('ten', 'nhom', 'khi', 'khong', 'vao', 'buoc', 'ra', 'kiem', 'vd', 'link')) and (m['giu_id'], m['duyet'], m['tt'], m['pb']) == (A, 1, 0, 1), m)
    ok('phần hồ sơ cần: xếp theo thứ tự hồ sơ, kèm tên và tình trạng', [p['id'] for p in m['phan']] == ['dn', 'khach'] and all(set(p) == {'id', 'ten', 'tt'} and p['ten'] and p['tt'] == 0 for p in m['phan']) and mot(s2)['phan'] == [], m['phan'])
    ok('skill chưa ai dùng: số đo là 0, tỷ lệ để trống', (m['lan'], m['ngay'], m['sua'], m['bo_'], m['phut'], m['ty'], m['yeu'], m['ban'], m['ly'], m['cac_lan']) == (0, 0, 0, 0, None, None, False, [], [], []), m)
    ok('nói rõ vì sao người viết chưa bật được, và quyền sửa của người xem', 'Dùng thử một lần' in m['thieu_bat'] and m['quyen_sua'] is True and mot(s1, a)['quyen_sua'] is False, m['thieu_bat'])
    for v, ma in ((LA, 404), ('', 404), ('x', 400), (-1, 400)):
        ko(f'mở skill với mã sai: {v!r}', ql.get('dv/sk/mot', id=v), ma)

    # ---------- /api/dv/sk/loi ----------
    ls = m['lich_su']
    ok('nhân viên góp ý vào skill được, đứng tên mình', a.post('dv/sk/loi', id=s1, nd='  Bước hai hơi khó  ')[0] == 200 and (n := mot(s1)['lich_su'])[1:] == ls and (n[0]['viec'], n[0]['nd'], n[0]['user_id']) == ('Ghi chú', 'Bước hai hơi khó', A), mot(s1)['lich_su'])
    so = t.sql('SELECT COUNT(*) FROM dv_nk')
    for ten, k, ma in (('chữ trống', dict(id=s1, nd=' '), 400), ('không gửi chữ', dict(id=s1), 400), ('chữ quá dài', dict(id=s1, nd='a' * 2001), 400), ('chữ là danh sách', dict(id=s1, nd=['x']), 400), ('mã không có', dict(id=LA, nd='x'), 404), ('mã là chữ', dict(id='x', nd='x'), 400)):
        ko('góp ý sai bị chặn: ' + ten, ql.post('dv/sk/loi', **k), ma)
    ok('góp ý bị chặn không để lại dòng nào', t.sql('SELECT COUNT(*) FROM dv_nk') == so)
    ok('góp ý đúng 2000 chữ lưu đủ', b.post('dv/sk/loi', id=s1, nd='é' * 2000)[0] == 200 and mot(s1)['lich_su'][0]['nd'] == 'é' * 2000)

    # ---------- /api/dv/sk/tt ----------
    thieu = ql.post('dv/sk', ten='Skill thiếu bước', khi='Khi cần', vao='Đề bài', ra='Bản chữ', kiem='Đúng chưa')[1]['id']
    vai('cmo')
    r = b.post('dv/sk/tt', id=thieu, tt=1)
    ok('thiếu phần cách làm thì không ai bật được, nói đúng phần thiếu', r[0] == 400 and 'các bước' in r[1]['loi'] and mot(thieu)['tt'] == 0, r)
    for ten, k, ma in (('trạng thái lạ', dict(id=s1, tt=3), 400), ('trạng thái là chữ', dict(id=s1, tt='bật'), 400), ('mã không có', dict(id=LA, tt=1), 404), ('bản cũ', dict(id=s1, tt=1, updated='2020-01-01T00:00:00'), 409)):
        ko('đổi trạng thái sai bị chặn: ' + ten, b.post('dv/sk/tt', **k), ma)
    ko('nhân viên không bật được', a.post('dv/sk/tt', id=s1, tt=1), 403)
    ok('các lần bị chặn không đổi trạng thái', mot(s1)['tt'] == 0)
    ok('người khác bật: lịch sử ghi từ đâu sang đâu, bản mấy, ai bật', b.post('dv/sk/tt', id=s1, tt=1, updated=mot(s1)['updated'])[0] == 200 and (x := mot(s1))['tt'] == 1 and (x['lich_su'][0]['viec'], x['lich_su'][0]['user_id']) == ('Nháp thành đang dùng, bản 1', B) and x['thieu_bat'] == '', x['lich_su'][:1])
    n = len(mot(s1)['lich_su'])
    ok('bấm bật lần nữa không ghi thêm lịch sử', b.post('dv/sk/tt', id=s1, tt=1)[0] == 200 and len(mot(s1)['lich_su']) == n)
    vai('nv')

    # ---------- /api/dv/sk/chon ----------
    d = ql.get('dv/sk/chon')[1]
    ok('ô chọn của người sửa: đang dùng đứng trước, nháp sau', set(d) == {'hm', 'sk', 'sua'} and d['sk'][0]['id'] == s1 and {k['id'] for k in d['sk']} == {s1, s2, thieu} and d['sua'] is True and set(d['sk'][0]) == {'id', 'ten', 'khi', 'nhom', 'tt', 'pb'}, d['sk'])
    ok('hạng mục trong ô chọn có mã, tên, nhóm, hạn', {'id': h1, 'ten': 'Việc của A', 'nhom': '', 'han': ng(5)} in d['hm'] and h2 in {h['id'] for h in d['hm']}, d['hm'])
    d = a.get('dv/sk/chon')[1]
    ok('nhân viên chỉ chọn được skill đang dùng và hạng mục của mình', [k['id'] for k in d['sk']] == [s1] and [h['id'] for h in d['hm']] == [h1] and d['sua'] is False, d)
    ok('tìm hạng mục không dấu', [h['id'] for h in ql.get('dv/sk/chon', q='viec cua b')[1]['hm']] == [h2] and ql.get('dv/sk/chon', q='khong co ten nay')[1]['hm'] == [])

    # ---------- /api/dv/sk/lenh ----------
    truoc = lan()
    st, d = a.post('dv/sk/lenh', sk=s1, hm=h1, them='Kênh Facebook, chủ quán ăn đọc')
    ok('soạn lệnh: đủ phần màn đang dùng', st == 200 and set(d) == {'lenh', 'mu', 'dai', 'an', 'vao', 'sk', 'hm'} and d['dai'] == len(d['lenh']) and d['vao'] == ['Kênh đăng', 'Người đọc'] and (d['sk']['id'], d['sk']['ten'], d['hm']) == (s1, S['ten'], {'id': h1, 'ten': 'Việc của A'}), d)
    ok('lệnh có đúng nội dung skill, hạng mục và phần dán thêm', all(c in d['lenh'] for c in ('Viết bài lưới', 'Cho hạng mục: Việc của A', 'Có bản cuối', 'Kênh Facebook, chủ quán ăn đọc', '1. Đọc đề\n2. Viết nháp', '- Một bài', 'Bài mẫu', '1. Đủ nguồn chưa', 'phải có người duyệt')), d['lenh'])
    x = ql.post('dv/sk/lenh', sk=s1)[1]
    ok('không dán đầu vào thì lệnh bảo hỏi lại', x['hm'] is None and 'hỏi tôi đủ các mục sau' in x['lenh'] and '- Kênh đăng\n- Người đọc' in x['lenh'])
    for ten, m_, k, ma in (('không chọn skill', ql, dict(hm=h1), 404), ('skill không có', ql, dict(sk=LA), 404), ('skill là chữ', ql, dict(sk='x'), 400), ('hạng mục không có', ql, dict(sk=s1, hm=LA), 404), ('dán quá dài', ql, dict(sk=s1, them='a' * 8001), 400), ('nhân viên dùng skill nháp', a, dict(sk=s2), 400), ('hạng mục người khác', a, dict(sk=s1, hm=h2), 404)):
        ko('soạn lệnh sai bị chặn: ' + ten, m_.post('dv/sk/lenh', **k), ma)
    ok('soạn lệnh không ghi lần dùng nào', lan() == truoc == [])

    # ---------- /api/dv/sk/dung, /api/dv/sk/kq ----------
    d1 = a.post('dv/sk/dung', id=s1, hm=h1)[1]['id']
    ok('chép lệnh: có một dòng chờ của đúng người, đúng bản, đúng hạng mục', lan() == [(d1, s1, 1, h1, A, None, '', None, '')], lan())
    c = a.get('dv/sk')[1]['cho']
    ok('màn Skill nhắc dòng chờ của mình, người khác không thấy', [(i['id'], i['sk_id'], i['sk'], i['hm']) for i in c] == [(d1, s1, S['ten'], 'Việc của A')] and b.get('dv/sk')[1]['cho'] == ql.get('dv/sk')[1]['cho'] == [], c)
    ok('dòng chờ chưa tính vào số đo', mot(s1)['lan'] == 0 and mot(s1)['cac_lan'][0]['kq'] is None)
    ko('người khác không ghi kết quả thay', b.post('dv/sk/kq', id=d1, kq=2), 404)
    ko('người khác không xóa dòng chờ thay', b.post('dv/sk/khong', id=d1), 404)
    for ten, k, ma in (('thiếu kết quả', dict(id=d1), 400), ('phải sửa mà không có lý do', dict(id=d1, kq=1), 400), ('lý do lạ', dict(id=d1, kq=0, ly='x'), 400), ('phút là chữ', dict(id=d1, kq=2, phut='lâu'), 400), ('phút quá lớn', dict(id=d1, kq=2, phut=2401), 400), ('mã không có', dict(id=LA, kq=2), 404), ('mã là chữ', dict(id='x', kq=2), 400)):
        ko('ghi kết quả sai bị chặn: ' + ten, a.post('dv/sk/kq', **k), ma)
    ok('ghi kết quả bị chặn thì dòng vẫn chờ', lan() == [(d1, s1, 1, h1, A, None, '', None, '')], lan())
    ok('ghi kết quả: lưu đúng lý do, số phút, nhận xét', a.post('dv/sk/kq', id=d1, kq=0, ly='dau_vao', phut='15', nx=' Đề bài hở ')[0] == 200 and lan() == [(d1, s1, 1, h1, A, 0, 'dau_vao', 15, 'Đề bài hở')], lan())
    ok('sửa lại thành dùng ngay thì bỏ lý do cũ', a.post('dv/sk/kq', id=d1, kq=2, ly='dau_vao', phut='')[0] == 200 and lan() == [(d1, s1, 1, h1, A, 2, '', None, '')], lan())
    k = dict(id=s1, kq=1, ly='giong', phut=-5, ma_gui='lan-1')
    d2 = a.post('dv/sk/dung', **k)[1]['id']
    ok('ghi thẳng một lần dùng, bấm hai lần không trùng', d2 != d1 and a.post('dv/sk/dung', **k)[1]['id'] == d2 and lan()[1:] == [(d2, s1, 1, None, A, 1, 'giong', -5, '')], lan())
    m = mot(s1)
    ok('số đo của skill tính từ các lần đã ghi', (m['lan'], m['ngay'], m['sua'], m['bo_'], m['ty'], m['phut']) == (2, 1, 1, 0, 50, -5) and m['ly'] == [dict(ten='Không đúng giọng', sua='Bổ sung phần Giọng nói và ví dụ đạt', n=1)] and m['ban'] == [dict(pb=1, lan=2, ngay=1, sua=1, bo_=0, phut=-5)], m)
    ok('các lần gần đây xếp mới trước, đủ ô màn dùng', [l_['id'] for l_ in m['cac_lan']] == [d2, d1] and set(m['cac_lan'][0]) == {'id', 'pb', 'hm_id', 'user_id', 'luc', 'kq', 'ly', 'phut', 'nx', 'hm'} and m['cac_lan'][1]['hm'] == 'Việc của A', m['cac_lan'])
    vai('cmo')
    ok('người xem cả dự án và sửa được hồ sơ thì ghi thay được, dòng vẫn đứng tên người dùng', b.post('dv/sk/kq', id=d2, kq=2)[0] == 200 and lan()[1][4:6] == (A, 2), lan())
    vai('nv')

    # ---------- /api/dv/sk/khong ----------
    truoc = lan()
    d3 = a.post('dv/sk/dung', id=s1, hm=h1)[1]['id']
    ok('chép mà chưa dùng: xóa đúng dòng chờ của mình', len(lan()) == 3 and a.post('dv/sk/khong', id=d3)[0] == 200 and lan() == truoc and a.get('dv/sk')[1]['cho'] == [], lan())
    ko('xóa lần nữa thì báo không có', a.post('dv/sk/khong', id=d3), 404)
    ko('đã có kết quả thì chính mình cũng không xóa được', a.post('dv/sk/khong', id=d1), 400)
    ko('xóa với mã là chữ', a.post('dv/sk/khong', id='x'), 400)
    ok('các lần có kết quả còn nguyên', lan() == truoc)

    # ---------- Ngừng dùng ----------
    ok('người viết ngừng được skill', ql.post('dv/sk/tt', id=s1, tt=2)[0] == 200 and mot(s1)['lich_su'][0]['viec'] == 'Đang dùng thành ngừng, bản 1')
    ko('skill đã ngừng thì không ghi lần dùng mới', a.post('dv/sk/dung', id=s1), 400)
    ko('skill đã ngừng thì không soạn lệnh', ql.post('dv/sk/lenh', sk=s1), 400)
    ok('skill đã ngừng ra khỏi ô chọn, số đo vẫn còn', s1 not in {k['id'] for k in ql.get('dv/sk/chon')[1]['sk']} and mot(s1)['lan'] == 2 and lan() == truoc)
    for ten, k, ma in (('skill không có', dict(id=LA), 404), ('hạng mục không có', dict(id=s2, hm=LA), 404), ('kết quả lạ', dict(id=s2, kq=7), 400)):
        ko('ghi lần dùng sai bị chặn: ' + ten, ql.post('dv/sk/dung', **k), ma)
    ok('ghi lần dùng bị chặn không để lại dòng nào', lan() == truoc)

    # ---------- /api/dv/sk/mau ----------
    from crm.dv_mc import PHAN
    from crm.dv_sk_mau import MAU
    d = ql.get('dv/sk/mau')[1]
    ok('bộ mẫu: đủ sáu skill, phần hồ sơ và nhóm để dựng hộp thêm', set(d) == {'ds', 'phan', 'nhom'} and [(k['ma'], k['ten'], k['nhom'], k['khi'], k['co']) for k in d['ds']] == [(m, v['ten'], v['nhom'], v['khi'], False) for m, v in MAU.items()] and len(d['ds']) == 6 and d['phan'] == [[p[0], p[1]] for p in PHAN] and 'Nội dung' in d['nhom'], d)
    so = t.sql('SELECT COUNT(*) FROM dv_sk')
    for ten, ma in (('danh sách trống', []), ('không gửi', None), ('là chữ', 'bai'), ('có mã lạ', ['bai', 'la'])):
        ko('thêm mẫu sai bị chặn: ' + ten, ql.post('dv/sk/mau', ma=ma), 400)
    ko('nhân viên không thêm mẫu', a.post('dv/sk/mau', ma=['bai']), 403)
    vai('pho_ql')
    ko('người không sửa hồ sơ không thêm mẫu', b.post('dv/sk/mau', ma=['bai']), 403)
    vai('nv')
    ok('thêm mẫu bị chặn thì không thêm cái nào', t.sql('SELECT COUNT(*) FROM dv_sk') == so)
    ok('chọn hai mẫu, gửi trùng mã: thêm đúng hai', ql.post('dv/sk/mau', ma=['bai', 'tuan', 'bai'])[1] == {'so': 2} and [k['ma'] for k in ql.get('dv/sk/mau')[1]['ds'] if k['co']] == ['bai', 'tuan'])
    ten = t.sql("SELECT id,ten FROM dv_sk WHERE bo=0 AND ten=?", MAU['bai']['ten'])[0]
    t.sql('UPDATE dv_sk SET ten=? WHERE id=?', bo_dau(ten[1]).upper(), ten[0])
    ok('skill trùng tên mẫu nhưng khác dấu, khác hoa thường: hộp mẫu cũng báo đã có', [k['ma'] for k in ql.get('dv/sk/mau')[1]['ds'] if k['co']] == ['bai', 'tuan'] and ql.post('dv/sk/mau', ma=['bai'])[1] == {'so': 0})
    t.sql('UPDATE dv_sk SET ten=? WHERE id=?', ten[1], ten[0])
    i = t.sql('SELECT id FROM dv_sk WHERE ten=?', MAU['tuan']['ten'])[0][0]
    m = mot(i)
    ok('mẫu thêm vào là nháp, chép đúng từng ô, người thêm giữ', all(m[k] == MAU['tuan'][k] for k in ('nhom', 'khi', 'khong', 'vao', 'buoc', 'ra', 'kiem')) and (m['tt'], m['pb'], m['giu_id'], m['boi']) == (0, 1, Q, Q) and m['lich_su'][0]['viec'] == 'Thêm từ bộ mẫu', m)

    # ---------- /api/dv/sk/bo ----------
    cho = a.post('dv/sk/tt', id=s2, tt=1)
    ko('nhân viên không bật nháp để dùng', cho, 403)
    ql.post('dv/sk/dung', id=s2)
    ok('skill có dòng chờ trước khi bỏ', [c['sk_id'] for c in ql.get('dv/sk')[1]['cho']] == [s2])
    co = t.sql('SELECT id,bo FROM dv_sk ORDER BY id')
    ko('nhân viên không bỏ được', a.post('dv/sk/bo', id=s2), 403)
    for v, ma in ((LA, 404), (None, 404), ('x', 400), ([s2], 400)):
        ko(f'bỏ skill với mã sai: {v!r}', ql.post('dv/sk/bo', id=v), ma)
    ok('bỏ bị chặn thì thư viện giữ nguyên', t.sql('SELECT id,bo FROM dv_sk ORDER BY id') == co)
    ok('bỏ skill: chỉ đánh dấu đúng một dòng', ql.post('dv/sk/bo', id=s2)[0] == 200 and t.sql('SELECT id,bo FROM dv_sk ORDER BY id') == [(j, 1 if j == s2 else v) for j, v in co])
    d = ql.get('dv/sk')[1]
    ok('skill đã bỏ mất khỏi danh sách, ô chọn và dòng chờ', s2 not in {k['id'] for k in d['ds']} and d['so']['tat_ca'] == len(co) - 1 and d['cho'] == [] and s2 not in {k['id'] for k in ql.get('dv/sk/chon')[1]['sk']}, d['so'])
    ok('skill đã bỏ thì mọi đường đều báo không có', ql.get('dv/sk/mot', id=s2)[0] == 404 and all(ql.post('dv/sk/' + p, id=s2, sk=s2, tt=1, nd='x')[0] == 404 for p in ('bo', 'tt', 'loi', 'dung', 'lenh')))

    # ---------- Người không có màn Skill ----------
    vai('ke_toan')
    GET, POST = ('mot', 'mau', 'chon'), ('mau', 'tt', 'bo', 'loi', 'lenh', 'dung', 'kq', 'khong')
    truoc = lan(), t.sql('SELECT * FROM dv_sk ORDER BY id')
    k = dict(id=s1, sk=s1, tt=1, nd='x', kq=2, ma=['thang'])
    ok('vai không có màn Skill bị chặn ở mọi đường', all(b.get('dv/sk/' + p, id=s1)[0] == 403 for p in GET) and all(b.post('dv/sk/' + p, **k)[0] == 403 for p in POST))
    ok('chưa đăng nhập bị chặn ở mọi đường', all(la.get('dv/sk/' + p, id=s1)[0] == 401 for p in GET) and all(la.post('dv/sk/' + p, **k)[0] == 401 for p in POST))
    ok('bị chặn thì dữ liệu không đổi', (lan(), t.sql('SELECT * FROM dv_sk ORDER BY id')) == truoc)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
