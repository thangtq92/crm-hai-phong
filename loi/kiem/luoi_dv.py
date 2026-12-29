"""Lưới an toàn cho các đường ghi chú, bỏ, ô chọn của dự án Dịch vụ. Mỗi đường: dùng đúng rồi đọc lại, quyền, dữ liệu sai, dạng trả về.
Ghi chú: POST /api/dv/goi/loi, /api/dv/kenh/loi, /api/dv/dich/loi, /api/dv/rr/loi, /api/dv/bai/loi, /api/dv/hd/loi, /api/dv/dk/loi
Bỏ: POST /api/dv/goi/bo, /api/dv/kenh/bo, /api/dv/rr/bo, /api/dv/hop/bo, /api/dv/kpi/bo, /api/dv/yc/bo
Ô chọn: GET /api/dv/kenh/chon, /api/dv/dich/chon, /api/dv/bai/chon, /api/dv/cd/chon"""
from kiem.dich_vu import ng, sua_khai

LA = 999999  # mã không có


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2
    Q = ql.get('me')[1]['user']['id']

    def moi(duong, m=ql, **k):
        st, r = m.post('dv/' + duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r))
        return (r or {}).get('id')

    def ko(ten, kq, ma):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)

    def vai(role):
        t.sql('UPDATE users SET role=? WHERE id=?', role, B)

    ids = _dung(t, moi, A, B)
    _ghi_chu(t, ko, vai, ids, Q)
    _chon(t, ko, vai, ids, moi)
    _bo(t, ko, vai, ids, moi)
    ok('chưa đăng nhập thì mọi đường đều chặn', all(la.post(f'dv/{p}/loi', id=1, nd='x')[0] == 401 for p in ('goi', 'kenh', 'dich', 'rr', 'bai', 'hd', 'dk'))
       and all(la.post(f'dv/{p}/bo', id=1)[0] == 401 for p in ('goi', 'kenh', 'rr', 'hop', 'kpi', 'yc')) and all(la.get(f'dv/{p}/chon')[0] == 401 for p in ('kenh', 'dich', 'bai', 'cd')))


def _dung(t, moi, A, B):
    """Mỗi loại hai bản ghi: một để thao tác, một để chắc là không bị đụng nhầm."""
    nam, hd = int(ng(0)[:4]), moi('hd', ten='Hợp đồng lưới', tu=ng(-30), den=ng(200))
    ids = {'hd': [hd, moi('hd', ten='Hợp đồng khác')]}
    ids['dk'] = [moi('dk', hd_id=hd, ten=n, nhom='pham_vi', ben='hp') for n in ('Điều khoản một', 'Điều khoản hai')]
    ids['goi'] = [moi('goi', ten=n, tt=0) for n in ('Gói một', 'Gói hai')]
    ids['kenh'] = [moi('kenh', ten=n, kenh='fb', mo_hinh='b2b', chang='biet', ben='hp', lam_id=A, tt=1) for n in ('Kênh một', 'Kênh hai')]
    ids['dich'] = [moi('dich', tam='nam', ky=str(nam), ten=n, tt=0) for n in ('Mục tiêu một', 'Mục tiêu hai')]
    ids['cd'] = [moi('cd', ten=n, kenh=['fb'], tu=ng(-3), den=ng(9), lam_id=u, tt=1) for n, u in (('Chiến dịch một', A), ('Chiến dịch hai', B))]
    ids['rr'] = [moi('rr', loai='rr', ten=n, kha=2, anh=2, xl_id=A) for n in ('Rủi ro một', 'Rủi ro hai')]
    ids['bai'] = [moi('bai', ten=n, kenh='fb', nd='Chữ bài', viet_id=A, ngay=ng(2)) for n in ('Bài một', 'Bài hai')]
    ids['kpi'] = [moi('kpi', thang=th, ten='Khách hỏi giá', muc=40) for th in (ng(0)[:7], f'{nam + 1}-06')]
    ids['hop'] = [moi('hop', ten=n, ngay=ng(0), viec=v) for n, v in (('Họp một', [{'ten': 'Việc sau họp', 'lam_id': A, 'han': ng(4)}]), ('Họp hai', []))]
    ids['yc'] = [moi('yc', ten=n, nd='Khách nhờ làm', xl_id=A) for n in ('Yêu cầu một', 'Yêu cầu hai')]
    return ids


def _ghi_chu(t, ko, vai, ids, Q):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2
    # loại: (vai ghi được mà không phải quản lý, vai không ghi được, mã chặn)
    LUAT = {'goi': ('cmo', 'pho_ql', 403), 'kenh': ('cmo', 'pho_ql', 403), 'dich': ('cmo', 'pho_ql', 403), 'hd': ('pho_ql', 'ke_toan', 403), 'dk': ('pho_ql', 'ke_toan', 403), 'rr': ('pho_ql', 'nv', 404), 'bai': ('pho_ql', 'nv', 404)}
    for p, (duoc, cam, ma) in LUAT.items():
        i, khac = ids[p]
        ls = lambda n=i, q=p: ql.get(f'dv/{q}/mot', id=n)[1]['lich_su']  # noqa: E731
        co, co_khac = ls(), ls(khac)
        ok(f'{p}: ghi chú được', ql.post(f'dv/{p}/loi', id=i, nd='  Khách dặn "gọi" <b>trước</b> 8h  ')[0] == 200)
        s = ls()
        ok(f'{p}: đọc lại đúng chữ, bỏ khoảng trắng thừa, đúng người, đứng trên cùng', len(s) == len(co) + 1 and s[1:] == co and set(s[0]) == {'user_id', 'viec', 'nd', 'luc'}
           and (s[0]['viec'], s[0]['nd'], s[0]['user_id'], s[0]['luc'][:10]) == ('Ghi chú', 'Khách dặn "gọi" <b>trước</b> 8h', Q, ng(0)), s[:1])
        ok(f'{p}: ghi chú không lẫn sang bản ghi khác', ls(khac) == co_khac)
        vai(duoc)
        ok(f'{p}: vai {duoc} ghi được, đứng tên mình', b.post(f'dv/{p}/loi', id=i, nd='Người khác ghi')[0] == 200 and (ls()[0]['nd'], ls()[0]['user_id']) == ('Người khác ghi', B), ls()[0])
        vai(cam)
        ko(f'{p}: vai {cam} không ghi được', b.post(f'dv/{p}/loi', id=i, nd='Ghi trộm'), ma)
        vai('nv')
        if p in ('rr', 'bai'):
            ok(f'{p}: nhân viên được giao thì ghi được', a.post(f'dv/{p}/loi', id=i, nd='Tôi đang làm')[0] == 200 and ls()[0]['user_id'] == A)
        else:
            ko(f'{p}: nhân viên không ghi được', a.post(f'dv/{p}/loi', id=i, nd='Ghi trộm'), 403)
        truoc = t.sql('SELECT COUNT(*) FROM dv_nk')
        for ten, k, m in (('chữ trống', dict(id=i, nd=''), 400), ('toàn dấu cách', dict(id=i, nd=' \n '), 400), ('không gửi chữ', dict(id=i), 400), ('mã không có', dict(id=LA, nd='x'), 404), ('thiếu mã', dict(nd='x'), 404), ('mã là chữ', dict(id='x', nd='x'), 400), ('mã âm', dict(id=-1, nd='x'), 400)):
            ko(f'{p}: ghi chú sai bị chặn, {ten}', ql.post(f'dv/{p}/loi', **k), m)
        ok(f'{p}: các lần bị chặn không để lại dòng nào', t.sql('SELECT COUNT(*) FROM dv_nk') == truoc and not any('trộm' in s['nd'] for s in ls()))
    # người không có màn thì cả ghi chú lẫn ô chọn đều đóng
    vai('ke_toan')
    ok('kế toán không ghi chú được ở phần nào', all(b.post(f'dv/{p}/loi', id=ids[p][0], nd='x')[0] == 403 for p in LUAT))
    vai('nv')


def _chon(t, ko, vai, ids, moi):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2
    ma = lambda ds: {r['id'] for r in ds}  # noqa: E731
    # ---------- Kênh ----------
    for ten, bo in (('Chị Mẫu', 0), ('Người đã bỏ', 1)):
        t.sql("INSERT INTO dv_dt(ten,chuc,vai,created,updated,bo) VALUES(?,'Trưởng phòng','duyet','2026-01-01','2026-01-01',?)", ten, bo)
    ag = [moi('ag', ten=n, mang='Quảng cáo', dau_moi='Đầu mối mẫu') for n in ('Đơn vị một', 'Đơn vị hai')]
    ql.post('dv/ag/bo', id=ag[1])
    dt = t.sql("SELECT id FROM dv_dt WHERE ten='Chị Mẫu'")[0][0]
    st, d = ql.get('dv/kenh/chon')
    ok('ô chọn kênh: đúng người phía khách và đơn vị còn dùng, chỉ mã và tên', st == 200 and d == {'dt': [{'id': dt, 'ten': 'Chị Mẫu'}], 'ag': [{'id': ag[0], 'ten': 'Đơn vị một'}]}, d)
    x = ql.get('dv/kenh/mot', id=ids['kenh'][1])[1]
    ok('chọn từ ô rồi lưu vào kênh được', ql.post('dv/kenh', **{**x, 'ben': 'khach', 'dt_id': d['dt'][0]['id'], 'ag_id': d['ag'][0]['id']})[0] == 200 and [ql.get('dv/kenh/mot', id=x['id'])[1][k] for k in ('dt_id', 'ag_id')] == [dt, ag[0]])
    # ---------- Mục tiêu ----------
    nam = ng(0)[:4]
    th = moi('dich', tam='thang', ky=ng(0)[:7], ten='Mục tiêu tháng', tt=0)
    bo = moi('dich', tam='nam', ky=nam, ten='Mục tiêu bỏ', tt=0)
    ql.post('dv/dich/bo', id=bo)
    for ten, x in (('Khách mới', 0), ('Chỉ số bỏ', 1)):
        t.sql("INSERT INTO dv_cs(ten,created,updated,bo) VALUES(?,'2026-01-01','2026-01-01',?)", ten, x)
    st, d = ql.get('dv/dich/chon')
    ok('ô chọn mục tiêu lớn: có mục tiêu năm, không có mục tiêu tháng và mục tiêu đã bỏ', st == 200 and set(d) == {'cha', 'cs'} and ma(d['cha']) == set(ids['dich']) and not {th, bo} & ma(d['cha']), d)
    ok('kèm ngày đầu cuối của kỳ để màn lọc', d['cha'][0] == dict(id=ids['dich'][0], ten='Mục tiêu một', tam='nam', ky=nam, tu=f'{nam}-01-01', den=f'{nam}-12-31'), d['cha'])
    ten = [c['ten'] for c in d['cs']]
    ok('ô chọn chỉ số bỏ qua chỉ số đã bỏ, chỉ có mã và tên', 'Khách mới' in ten and 'Chỉ số bỏ' not in ten and all(set(c) == {'id', 'ten'} for c in d['cs']), d['cs'])
    vai('pho_ql')
    for p in ('kenh/chon', 'dich/chon'):
        ko(f'nhân viên không mở được ô chọn {p}', a.get('dv/' + p), 403)
        ko(f'người đọc hồ sơ mà không sửa được thì không mở {p}', b.get('dv/' + p), 403)
    vai('nv')
    # ---------- Chiến dịch, bài ----------
    c1, c2 = ids['cd']
    het = moi('cd', ten='Chiến dịch đã kết thúc', kenh=['fb'], tu=ng(-9), den=ng(-2), lam_id=A, tt=3)
    d = ql.get('dv/cd/chon')[1]
    ok('ô chọn chiến dịch: đang mở, xếp theo tên, chỉ mã và tên', d == {'ds': [{'id': c2, 'ten': 'Chiến dịch hai'}, {'id': c1, 'ten': 'Chiến dịch một'}]}, d)
    ok('nhân viên chỉ thấy chiến dịch của mình', ma(a.get('dv/cd/chon')[1]['ds']) == {c1} and ma(b.get('dv/cd/chon')[1]['ds']) == {c2})
    h1, h2, h3 = (moi('hm', ten=n, lam_id=u, han=ng(5), khach_duyet=False) for n, u in (('Hạng mục của A', A), ('Hạng mục của B', B), ('Hạng mục đã xong', A)))
    t.sql('UPDATE dv_hm SET tt=3 WHERE id=?', h3)
    vai('pho_ql')
    st, d = ql.get('dv/bai/chon')
    ok('ô chọn khi soạn bài: đủ sáu phần, bỏ chiến dịch hết và hạng mục xong', st == 200 and set(d) == {'cd', 'hm', 'nguoi_duyet', 'xem_het', 'dt', 'nh'} and ma(d['cd']) == {c1, c2} and {h1, h2} <= ma(d['hm']) and h3 not in ma(d['hm']) and het not in ma(d['cd']) and d['xem_het'] is True, d)
    q = ql.get('me')[1]['user']['id']
    ok('người duyệt là người có quyền duyệt, không có nhân viên thường', d['nguoi_duyet'] == sorted([q, B]), d['nguoi_duyet'])
    vai('nv')
    d = a.get('dv/bai/chon')[1]
    ok('nhân viên soạn bài chỉ thấy chiến dịch, hạng mục của mình', ma(d['cd']) == {c1} and h1 in ma(d['hm']) and h2 not in ma(d['hm']) and d['xem_het'] is False and d['nguoi_duyet'] == [q], d)
    vai('ke_toan')
    ko('kế toán không mở được ô soạn bài', b.get('dv/bai/chon'), 403)
    ok('kế toán có màn Chiến dịch nên mở được ô chọn chiến dịch', b.get('dv/cd/chon')[0] == 200)
    vai('nv')
    # quyền "một trong ba màn": bỏ cả ba thì đóng
    cu = next(v for v in ql.get('vai_tro')[1]['ds'] if v['id'] == 'nv')
    for man, m in (([], 403), (['rui-ro'], 200)):
        ql.post('vai_tro/luu', id='nv', ten=cu['ten'], mo_ta='', quyen=['dashboard', 'ke-hoach', 'ghi', *man])
        ok(f'ô chọn chiến dịch khi vai chỉ có màn {man or "khác"}', a.get('dv/cd/chon')[0] == m, a.get('dv/cd/chon'))
    ql.post('vai_tro/luu', id='nv', ten=cu['ten'], mo_ta=cu['mo_ta'], quyen=cu['quyen'])


def _bo(t, ko, vai, ids, moi):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2
    BANG = {'goi': 'dv_goi', 'kenh': 'dv_kenh', 'rr': 'dv_rr', 'hop': 'dv_hop', 'kpi': 'dv_kpi', 'yc': 'dv_yc'}
    TEN = {'goi': 'gói', 'kenh': 'kênh', 'rr': 'mục', 'hop': 'cuộc họp', 'kpi': 'chỉ số', 'yc': 'yêu cầu'}
    t.sql('UPDATE dv_rr SET boi=? WHERE id=?', A, ids['rr'][0])  # chính người báo cũng không tự bỏ
    y = ids['yc'][0]
    st, r = ql.post('dv/yc/buoc', id=y, viec='nhan', pham_vi='trong', hen=ng(6), hm=dict(ten='Việc từ yêu cầu', lam_id=A))
    ok('nhận yêu cầu thì sinh hạng mục', st == 200 and r.get('hm_id'), (st, r))
    viec_hop = t.sql('SELECT id FROM dv_hm WHERE hop_id=?', ids['hop'][0])
    ok('cuộc họp có hạng mục đã tạo', len(viec_hop) == 1, viec_hop)

    def thay(p):
        """Mã các bản ghi mà màn danh sách đang hiện."""
        if p == 'kpi':
            return {k['id'] for th in (ng(0)[:7], f'{int(ng(0)[:4]) + 1}-06') for k in ql.get('dv/kpi', thang=th)[1]['ds']}
        return {r['id'] for r in ql.get('dv/' + p, moi_trang=100)[1]['ds']}
    for p, bang in BANG.items():
        i, khac = ids[p]
        con = lambda: t.sql(f'SELECT id,bo,updated FROM {bang} ORDER BY id')  # noqa: E731, B023
        truoc = con()
        ok(f'{p}: trước khi bỏ thì danh sách có cả hai', {i, khac} <= thay(p), thay(p))
        vai('nv')
        ko(f'{p}: nhân viên không bỏ được', a.post(f'dv/{p}/bo', id=i), 403)
        vai('pho_ql' if p in ('goi', 'kenh') else 'ke_toan')
        ko(f'{p}: người chỉ được xem không bỏ được', b.post(f'dv/{p}/bo', id=i), 403)
        for ten, k, m in (('mã không có', dict(id=LA), 404), ('thiếu mã', {}, 404), ('mã là chữ', dict(id='x'), 400), ('mã là danh sách', dict(id=[i]), 400), ('mã âm', dict(id=-i), 400)):
            ko(f'{p}: bỏ sai bị chặn, {ten}', ql.post(f'dv/{p}/bo', **k), m)
        ok(f'{p}: các lần bị chặn không đổi dữ liệu', con() == truoc)
        vai('cmo')
        ok(f'{p}: người có quyền bỏ được', b.post(f'dv/{p}/bo', id=i)[0] == 200)
        ok(f'{p}: bản đã bỏ mất khỏi danh sách, bản kia còn', i not in thay(p) and khac in thay(p), thay(p))
        ok(f'{p}: chỉ đánh dấu đúng một dòng, không xóa hẳn', [(r[0], r[1]) for r in con()] == [(r[0], 1 if r[0] == i else r[1]) for r in truoc], con())
        ten = t.sql(f'SELECT ten FROM {bang} WHERE id=?', i)[0][0]
        ok(f'{p}: nhật ký ghi ai bỏ, bỏ gì', t.sql('SELECT user_id,viec,chi_tiet FROM nhat_ky ORDER BY id DESC LIMIT 1') == [(B, f'Bỏ {TEN[p]}', ten)], t.sql('SELECT user_id,viec,chi_tiet FROM nhat_ky ORDER BY id DESC LIMIT 1'))
        ko(f'{p}: bỏ lần hai báo không còn', ql.post(f'dv/{p}/bo', id=i), 404)
        if p not in ('hop', 'kpi'):
            ko(f'{p}: đã bỏ thì không mở được', ql.get(f'dv/{p}/mot', id=i), 404)
            ko(f'{p}: đã bỏ thì không ghi chú thêm', ql.post(f'dv/{p}/loi', id=i, nd='x'), 404)
    vai('nv')
    ok('bỏ biên bản: hạng mục đã tạo vẫn còn trong kế hoạch', ql.get('dv/hm/mot', id=viec_hop[0][0])[1].get('ten') == 'Việc sau họp')
    ok('bỏ yêu cầu: hạng mục đã sinh vẫn còn', ql.get('dv/hm/mot', id=r['hm_id'])[1].get('ten') == 'Việc từ yêu cầu')
    ok('bỏ chỉ số ở tháng này, tháng khác giữ nguyên mục tiêu', [k['muc'] for k in ql.get('dv/kpi', thang=f'{int(ng(0)[:4]) + 1}-06')[1]['ds']] == [40])
    ok('bỏ rồi thì thêm lại đúng tên cũ được', moi('goi', ten='Gói một', tt=0) != ids['goi'][0] and moi('kpi', thang=ng(0)[:7], ten='Khách hỏi giá', muc=50) != ids['kpi'][0])


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
