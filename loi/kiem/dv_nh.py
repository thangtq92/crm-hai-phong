"""Kênh LinkedIn lãnh đạo: hồ sơ và duyệt, cơ cấu nội dung, bài gắn kênh, ma trận tuần, nhịp đăng, kết quả, quyền, dữ liệu mẫu."""
import datetime as dt
import os
import subprocess
import sys

from kiem.dich_vu import ng, sua_khai

K = dict(ma='K1', lop=2, ten='Giám đốc mẫu', chu_ten='Người mẫu', tieu_de='Dòng một', giong='Ngắn gọn', rao='Không hứa giá', tu_bai=2, den_bai=3, thu=[0, 1, 2, 3, 4, 5, 6], gio='08:30', tuyen=[{'ten': 'Kỹ thuật', 'tl': 60}, {'ten': 'Dự án', 'tl': 40}])


def thu_hai(n=0):
    d = dt.date.today()
    return (d - dt.timedelta(days=d.weekday() - 7 * n)).isoformat()


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la
    A, B = t.id1, t.id2

    def moi(m, duong, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    mot = lambda i, m=ql: m.get('dv/nh/mot', id=i)[1]  # noqa: E731
    buoc = lambda i, viec, m=ql, **k: m.post('dv/nh/buoc', id=i, viec=viec, **k)  # noqa: E731

    # ---------- Hồ sơ ----------
    ko('chưa đăng nhập thì không xem được', la.get('dv/nh'), (401,))
    ko('nhân viên không thêm được kênh', a.post('dv/nh', **K), (403,))
    k = moi(ql, 'dv/nh', **K, viet_id=A, ma_gui='k-1')
    ok('bấm hai lần chỉ ra một kênh', ql.post('dv/nh', **K, viet_id=A, ma_gui='k-1')[1]['id'] == k and len(ql.get('dv/nh')[1]['ds']) == 1)
    for ten, s in (('trùng mã', dict(ma='k1')), ('lớp lạ', dict(ma='K9', lop=5)), ('tỷ lệ chưa đủ 100', dict(ma='K9', tuyen=[{'ten': 'A', 'tl': 60}])), ('tuyến trùng tên', dict(ma='K9', tuyen=[{'ten': 'A', 'tl': 50}, {'ten': 'a', 'tl': 50}])), ('số bài ngược', dict(ma='K9', tu_bai=3, den_bai=1)),
                   ('thứ lạ', dict(ma='K9', thu=[7])), ('giờ sai', dict(ma='K9', gio='25:00')), ('link không phải http', dict(ma='K9', link='javascript:alert(1)')), ('người duyệt trùng người viết', dict(ma='K9', viet_id=A, duyet_id=A)), ('người lạ', dict(ma='K9', chu='99999')), ('thiếu tên', dict(ma='K9', ten=''))):
        ko('kênh sai bị chặn: ' + ten, ql.post('dv/nh', **{**K, **s}), (400,))
    ok('kênh sai thì không ghi gì', len(ql.get('dv/nh')[1]['ds']) == 1)
    ok('không khai cơ cấu vẫn được', moi(ql, 'dv/nh', **{**K, 'ma': 'K2', 'ten': 'Kênh hai', 'tuyen': []}))
    ok('người viết mặc định thấy kênh, người khác không', mot(k, a).get('ten') == K['ten'] and a.get('dv/nh')[1]['so']['tong'] == 1 and b.get('dv/nh/mot', id=k)[0] == 404 and b.get('dv/nh')[1]['ds'] == [])
    for ten, kq in (('sửa', a.post('dv/nh', id=k, **K)), ('duyệt', buoc(k, 'gui', a)), ('bỏ', a.post('dv/nh/bo', id=k)), ('ghi góc nhìn', a.post('dv/nh/o', tuan=thu_hai(), nh_id=k, goc='x')), ('ghi trục', a.post('dv/nh/truc', tuan=thu_hai(), truc='x')), ('tạo bài từ ô', a.post('dv/nh/o/bai', tuan=thu_hai(), nh_id=k))):
        ko(f'nhân viên không {ten} được', kq, (403,))
    ko('chưa gửi thì chưa duyệt được', buoc(k, 'duyet', ky_ten='X', nd='đã xác nhận'), (409,))
    ok('gửi chủ kênh duyệt', buoc(k, 'gui')[1] == {'tt': 1})
    for ten, s in (('không tên', dict(nd='xác nhận qua email')), ('không bằng chứng', dict(ky_ten='Người mẫu')), ('ngày tương lai', dict(ky_ten='Người mẫu', nd='xác nhận qua email', ky_ngay=ng(1)))):
        ko('duyệt hồ sơ bị chặn: ' + ten, buoc(k, 'duyet', **s), (400,))
    t.sql("UPDATE vai_tro SET quyen=REPLACE(quyen,'\"ghi\"','\"ghi\",\"hm_giao\"') WHERE id='nv'")
    ok('duyệt hồ sơ cần quyền ghi khách duyệt', buoc(k, 'duyet', a, ky_ten='X', nd='xác nhận qua email')[0] == 403)
    t.sql("UPDATE vai_tro SET quyen=REPLACE(quyen,'\"ghi\",\"hm_giao\"','\"ghi\"') WHERE id='nv'")
    ok('có tên và bằng chứng thì đã duyệt', buoc(k, 'duyet', ky_ten='Người mẫu', nd='Xác nhận qua email')[1] == {'tt': 2} and mot(k)['ky_ten'] == 'Người mẫu')
    d = mot(k)
    ql.post('dv/nh', **{**K, 'chuc': 'Giám đốc', 'viet_id': A}, id=k, updated=d['updated'])
    ok('đổi chức danh thì lời duyệt còn nguyên', mot(k)['tt'] == 2)
    ql.post('dv/nh', **{**K, 'giong': 'Dài hơn', 'viet_id': A}, id=k)
    d2 = mot(k)
    ok('đổi giọng điệu thì về chờ duyệt, lịch sử còn lần duyệt cũ', d2['tt'] == 1 and not d2['ky_ten'] and any('duyệt lại' in s['nd'] and 'Người mẫu' in s['nd'] for s in d2['lich_su']), d2['lich_su'])
    ko('sửa trên bản cũ thì báo', ql.post('dv/nh', id=k, updated='2020-01-01T00:00:00', **K), (409,))
    _ghi_chu(t, ok, ko, mot, k, A)
    ok('mã tuyến giữ nguyên khi lưu lại', [x['id'] for x in d2['tuyen']] == [x['id'] for x in d['tuyen']], (d['tuyen'], d2['tuyen']))
    t1, t2 = d['tuyen']
    ql.post('dv/nh', **{**K, 'viet_id': A, 'tuyen': [{'id': t1['id'], 'ten': 'Kỹ thuật sâu', 'tl': 100}]}, id=k)
    ql.post('dv/nh', **{**K, 'viet_id': A, 'tuyen': [{'id': t1['id'], 'ten': 'Kỹ thuật', 'tl': 60}, {'ten': 'Dự án', 'tl': 40}]}, id=k)
    ok('bỏ tuyến rồi khai lại cùng tên thì dùng lại mã cũ', [x['id'] for x in mot(k)['tuyen']] == [t1['id'], t2['id']], mot(k)['tuyen'])
    ok('tạm dừng rồi mở lại', buoc(k, 'dung')[1] == {'tt': 3} and buoc(k, 'tiep')[1] == {'tt': 0})

    # ---------- Bài gắn kênh ----------
    c = a.get('dv/bai/chon')[1]
    ok('hộp soạn có kênh, giọng điệu, rào chắn, tuyến', [x['id'] for x in c['nh']] == [k] and c['nh'][0]['rao'] == K['rao'] and len(c['nh'][0]['tuyen']) == 2 and {'cd', 'hm', 'nguoi_duyet', 'dt'} <= set(c), c)
    b1 = moi(a, 'dv/bai', ten='Bài kênh', kenh='in', nd='Chữ', nh_id=k, tuyen_id=t1['id'], ngay=ng(1))
    x = ql.get('dv/bai/mot', id=b1)[1]
    ok('chi tiết bài kèm kênh, chưa duyệt hồ sơ', x['nh']['ten'] == K['ten'] and x['nh']['tt'] == 0 and x['nh']['tuyen'] == 'Kỹ thuật' and x['nh']['rao'], x['nh'])
    b2 = moi(ql, 'dv/bai', ten='Bài thường', kenh='in')
    ok('lọc Lịch nội dung theo kênh ở cả ba cách xem', all(ids == [b1] for ids in ([x['id'] for x in ql.get('dv/bai', nh=k)[1]['ds']], [x['id'] for v in ql.get('dv/bai/bang', nh=k)[1]['cot'].values() for x in v['ds']])) and ql.get('dv/bai/lich', nh=k)[1]['so']['tong'] == 1)
    ko('người không thấy kênh thì không gắn được', b.post('dv/bai', ten='Lạ', kenh='in', nh_id=k), (404,))
    ko('tuyến của kênh khác bị chặn', ql.post('dv/bai', ten='Lạ', kenh='in', tuyen_id=t1['id']), (400,))
    ql.post('dv/bai', id=b1, ten='Bài kênh', kenh='in', nd='Chữ', viet_id=A, ngay=ng(1))
    ok('nơi gọi cũ không gửi kênh thì bài giữ nguyên kênh, tuyến', t.sql('SELECT nh_id,tuyen_id FROM dv_bai WHERE id=?', b1) == [(k, t1['id'])])
    a.post('dv/bai/buoc', id=b1, viec='gui')
    ko('đã gửi duyệt thì không đổi kênh', ql.post('dv/bai', id=b1, ten='Bài kênh', kenh='in', nd='Chữ', viet_id=A, ngay=ng(1), nh_id=0), (409,))
    ok('kênh chưa duyệt hồ sơ vẫn duyệt được bài', ql.post('dv/bai/buoc', id=b1, viec='duyet')[1] == {'tt': 4})
    ql.post('dv/bai', id=b2, ten='Bài thường', kenh='in', nh_id=k)
    ql.post('dv/bai', id=b2, ten='Bài thường', kenh='fb')
    ok('đổi sang Facebook thì gỡ kênh lãnh đạo', t.sql('SELECT nh_id FROM dv_bai WHERE id=?', b2) == [(None,)])

    _ma_tran(t, ok, moi, ko, k, A)
    _so_lieu(t, ok, moi, ko, k, t1['id'], A)
    _nghi_mau(t, ok, moi, k, B)


def _ghi_chu(t, ok, ko, mot, k, A):
    """POST /api/dv/nh/loi: ai xem được kênh thì ghi chú được, đứng tên mình; ghi chú không đổi hồ sơ."""
    ql, a, b = t.ql, t.s1, t.s2
    truoc, dem = mot(k), lambda: t.sql('SELECT COUNT(*) FROM dv_nk')[0][0]
    n = dem()
    ok('ghi chú được', ql.post('dv/nh/loi', id=k, nd='  Chủ kênh dặn <b>ngắn</b>  ')[0] == 200)
    ok('người viết của kênh ghi được', a.post('dv/nh/loi', id=k, nd='Đang viết')[0] == 200)
    s = mot(k)
    ok('ghi chú đúng chữ, đúng người, mới nhất đứng trên', [(x['viec'], x['nd']) for x in s['lich_su'][:2]] == [('Ghi chú', 'Đang viết'), ('Ghi chú', 'Chủ kênh dặn <b>ngắn</b>')] and s['lich_su'][0]['user_id'] == A
       and s['lich_su'][2:] == truoc['lich_su'], s['lich_su'][:3])
    ok('ghi chú không đổi hồ sơ và lời duyệt', {x: v for x, v in s.items() if x != 'lich_su'} == {x: v for x, v in truoc.items() if x != 'lich_su'})
    ko('người không xem được kênh thì không ghi chú được', b.post('dv/nh/loi', id=k, nd='Ghi trộm'), (404,))
    ko('chưa đăng nhập thì không ghi chú được', t.la.post('dv/nh/loi', id=k, nd='x'), (401,))
    for ten, g, ma in (('chữ trống', dict(id=k, nd=' \n '), 400), ('không gửi chữ', dict(id=k), 400), ('quá dài', dict(id=k, nd='a' * 2001), 400), ('mã không có', dict(id=999999, nd='x'), 404)):
        ko('ghi chú sai bị chặn: ' + ten, ql.post('dv/nh/loi', **g), (ma,))
    ok('lần bị chặn không để lại dòng nào', dem() == n + 2)


def _ma_tran(t, ok, moi, ko, k, A):
    ql, a, sau = t.ql, t.s1, thu_hai(1)
    m = ql.get('dv/nh/tuan', tu=sau)[1]
    ok('bốn tuần, bắt đầu thứ Hai, ô trống tuần sắp tới thì báo', len(m['tuan']) == 4 and m['tu'] == sau and m['tuan'][0]['o'][str(k)]['trong'] is True and m['tuan'][3]['o'][str(k)]['trong'] is False, m['tuan'][0])
    ko('chưa có góc nhìn thì không tạo bài', ql.post('dv/nh/o/bai', tuan=sau, nh_id=k), (400,))
    ql.post('dv/nh/truc', tuan=ng(0), truc='An toàn')
    ok('trục ghi theo tuần dù gửi ngày nào trong tuần', ql.get('dv/nh/tuan')[1]['tuan'][0]['truc'] == 'An toàn')
    ko('ô vừa bị người khác sửa thì báo', ql.post('dv/nh/truc', tuan=ng(0), truc='Khác', cu='Bản cũ'), (409,))
    ql.post('dv/nh/o', tuan=sau, nh_id=k, goc='Bài học dừng máy\nKể một chuyện thật')
    r1, r2 = (ql.post('dv/nh/o/bai', tuan=sau, nh_id=k)[1] for _ in range(2))
    x = ql.get('dv/bai/mot', id=r1['id'])[1]
    ok('tạo bài từ ô: tên, kênh, người viết, ngày giờ theo lịch kênh', r1['moi'] and x['ten'] == 'Bài học dừng máy' and x['nh']['id'] == k and x['viet_id'] == A and x['ngay'] == sau and x['gio'] == '08:30' and x['tt'] == 0, x)
    ok('bấm lại không tạo trùng', r2 == {'id': r1['id'], 'moi': False} and len(ql.get('dv/nh/tuan', tu=sau)[1]['tuan'][0]['o'][str(k)]['bai']) == 1, r2)
    ql.post('dv/nh/o', tuan=sau, nh_id=k, goc='Góc nhìn thứ hai')
    r3 = ql.post('dv/nh/o/bai', tuan=sau, nh_id=k)[1]
    ok('góc nhìn mới thì thêm bài, sang ngày còn trống', r3['moi'] and ql.get('dv/bai/mot', id=r3['id'])[1]['ngay'] == (dt.date.fromisoformat(sau) + dt.timedelta(days=1)).isoformat(), r3)
    ql.post('dv/nh/o', tuan=thu_hai(-1), nh_id=k, goc='Tuần đã qua')
    ko('tuần đã qua thì không tạo bài', ql.post('dv/nh/o/bai', tuan=thu_hai(-1), nh_id=k), (400,))
    t.sql('UPDATE dv_bai SET viet_id=? WHERE id=?', t.id2, r3['id'])
    o = a.get('dv/nh/tuan', tu=sau)[1]['tuan'][0]['o'][str(k)]
    ok('bài của người khác chỉ hiện số, không hiện tên', len(o['bai']) == 1 and o['khac'] == 1 and 'Góc nhìn thứ hai' not in str(o['bai']), o)
    ko('số tuần quá tay bị chặn', ql.get('dv/nh/tuan', so=99), (400,))


def _so_lieu(t, ok, moi, ko, k, tuyen, A):
    ql, a, b = t.ql, t.s1, t.s2
    n = next(x for x in ql.get('dv/nh/nhip')[1]['ds'] if x['id'] == k)
    ok('kênh vừa mở thì tuần trước đó không bị tính thiếu', all(w['tt'] != 'thieu' for w in n['tuan']) and n['du'] is False, n['tuan'])
    t.sql('UPDATE dv_nh SET created=? WHERE id=?', ng(-60) + 'T08:00:00', k)
    canh = [c['loai'] for c in next(x for x in ql.get('dv/nh')[1]['ds'] if x['id'] == k)['canh']]
    ok('hai tuần không có bài, hồ sơ chưa duyệt thì báo', {'im', 'ho_so'} <= set(canh), canh)
    ids = []
    for i in range(4):
        j = moi(ql, 'dv/bai', ten=f'Đã đăng {i}', kenh='in', nh_id=k, tuyen_id=tuyen, viet_id=A, nd='x', ngay=thu_hai(-1))
        t.sql("UPDATE dv_bai SET tt=5,dang_ngay=? WHERE id=?", thu_hai(-1), j)
        ids.append(j)
    tg = f'{thu_hai(-2)}..{ng(0)}'
    n = next(x for x in ql.get('dv/nh/nhip', tg=tg)[1]['ds'] if x['id'] == k)
    tt = {w['tu']: (w['dang'], w['tt']) for w in n['tuan']}
    ok('đếm theo tuần trọn: tuần đủ, tuần thiếu', tt[thu_hai(-1)] == (4, 'du') and tt[thu_hai(-2)] == (0, 'thieu') and n['dang'] == 4, tt)
    ok('đủ bốn bài mới so cơ cấu, cộng ra 100', n['du'] and [c['thuc'] for c in n['co_cau']] == [100, 0], n['co_cau'])
    ok('có bài thì hết báo im', 'im' not in [c['loai'] for c in n['canh']], n['canh'])
    ko('kỳ sai bị chặn', ql.get('dv/nh/nhip', tg='x'), (400,))

    so = lambda m, i, **s: m.post('dv/nh/so', id=i, **s)  # noqa: E731
    r = ql.get('dv/nh/ket-qua')[1]
    ok('chưa nhập là trống chứ không phải 0', r['tong'] == 4 and r['so']['da_nhap'] == 0 and r['so']['tuong'] is None and r['ds'][0]['hien'] is None and r['ds'][0]['tl'] is None, r['so'])
    ko('không nhập số nào', so(a, ids[0]), (400,))
    ko('số âm', so(a, ids[0], hien='-1'), (400,))
    ko('ngày lấy số ở tương lai', so(a, ids[0], hien='10', ngay=ng(1)), (400,))
    ko('người ngoài không nhập được', so(b, ids[0], hien='10'), (404,))
    t.sql('UPDATE dv_bai SET duyet_id=? WHERE id=?', t.id2, ids[0])
    ko('thấy bài mà không phải người viết thì không nhập được', so(b, ids[0], hien='10'), (403,))
    ok('người viết nhập được', so(a, ids[0], hien='1.000', tuong='50')[0] == 200 and so(a, ids[1], tuong='80')[0] == 200)
    r = ql.get('dv/nh/ket-qua')[1]
    ok('xếp theo tương tác; tỷ lệ chỉ có khi đủ hai số', [x['id'] for x in r['ds'][:2]] == [ids[1], ids[0]] and r['ds'][0]['tl'] is None and r['ds'][1]['tl'] == 5, r['ds'][:2])
    ok('tổng theo kênh, theo tuyến', r['theo_kenh'][0]['tuong'] == 130 and r['theo_kenh'][0]['tl'] == 5 and r['theo_kenh'][0]['da_nhap'] == 2 and r['theo_tuyen'][0]['id'] == tuyen and r['theo_tuyen'][0]['bai'] == 4, (r['theo_kenh'], r['theo_tuyen']))
    ko('số cũ hơn không đè số mới', so(a, ids[0], hien='5', ngay=thu_hai(-1)), (409,))
    ok('nói rõ vẫn ghi thì được sửa', so(a, ids[0], hien='5', ngay=thu_hai(-1), van_ghi=True)[0] == 200 and ql.get('dv/nh/ket-qua')[1]['ds'][1]['hien'] == 5)
    ok('có phân trang', len(ql.get('dv/nh/ket-qua', moi_trang=2)[1]['ds']) == 2 and ql.get('dv/nh/ket-qua', moi_trang=2)[1]['tong'] == 4)
    ok('người ngoài không thấy kết quả', b.get('dv/nh/ket-qua')[1]['tong'] == 1 and t.la.get('dv/nh/ket-qua')[0] == 401)


def _nghi_mau(t, ok, moi, k, B):
    ql = t.ql
    dt1 = moi(ql, 'dv/phoi/dt', ten='Chủ kênh phía khách', vai='xem')
    k3 = moi(ql, 'dv/nh', **{**K, 'ma': 'K3', 'ten': 'Kênh ba', 'chu': f'k{dt1}', 'viet_id': B})
    ok('chủ kênh là người phía khách thì hiện tên', ql.get('dv/nh/mot', id=k3)[1]['chu'] == 'Chủ kênh phía khách')
    ql.post('dv/phoi/dt/bo', id=dt1)
    ok('bỏ người phía khách thì kênh giữ tên dạng chữ', t.sql('SELECT chu_dt,chu_ten FROM dv_nh WHERE id=?', k3) == [(None, 'Chủ kênh phía khách')], t.sql('SELECT chu_dt,chu_ten FROM dv_nh WHERE id=?', k3))
    ql.post('nhan_vien/luu', id=B, active=False, giao_cho=t.id1)
    ok('người viết nghỉ thì kênh chuyển cho người nhận', t.sql('SELECT viet_id FROM dv_nh WHERE id=?', k3) == [(t.id1,)], t.sql('SELECT viet_id FROM dv_nh WHERE id=?', k3))
    ok('bỏ kênh thì bài chưa đăng còn nguyên, gỡ kênh', ql.post('dv/nh/bo', id=k)[0] == 200 and t.sql('SELECT COUNT(*) FROM dv_bai WHERE nh_id=? AND tt<5', k) == [(0,)] and ql.get('dv/nh/mot', id=k)[0] == 404)
    # chạy ở tiến trình riêng vì quyền của dự án Dịch vụ chỉ nạp khi khai đúng loại dự án
    lam = lambda viec: subprocess.run([sys.executable, '-X', 'utf8', '-c', f"import sys; from crm import core, mau_dich_vu as m; c=core._noi(sys.argv[1]); {viec}; c.commit()", t.db_path], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env={**os.environ, 'CRM_DU_AN': t.du_an}, capture_output=True, text=True, encoding='utf-8')  # noqa: E731
    r = lam("m.tao(c, {'id': 1})")
    d = ql.get('dv/nh')[1]
    ok('dữ liệu mẫu có đủ bốn lớp', r.returncode == 0 and {x['lop'] for x in d['ds'] if '(mẫu)' in x['ten']} == {1, 2, 3, 4}, r.stderr[-400:])
    that = moi(ql, 'dv/bai', ten='Bài thật', kenh='in', nh_id=next(x['id'] for x in d['ds'] if '(mẫu)' in x['ten']))
    r = lam('m.xoa(c)')
    ok('xóa mẫu được', r.returncode == 0, r.stderr[-400:])
    con = {b: t.sql(f'SELECT COUNT(*) FROM {b}')[0][0] for b in ('dv_nh_tuyen', 'dv_nh_so')}
    ok('xóa mẫu sạch, không đụng dòng thật', t.sql('SELECT COUNT(*) FROM dv_nh WHERE mau=1') == [(0,)] and t.sql('SELECT COUNT(*) FROM dv_nh_tuan WHERE mau=1') == [(0,)] and t.sql('SELECT nh_id FROM dv_bai WHERE id=?', that) == [(None,)]
       and t.sql("SELECT COUNT(*) FROM dv_nh_tuyen WHERE nh_id NOT IN(SELECT id FROM dv_nh)") == [(0,)] and con['dv_nh_so'] == 2, con)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
