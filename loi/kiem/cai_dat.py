"""Cài đặt: vai trò, nhân viên (không tự nâng quyền), nhật ký."""
import datetime as dt

from crm import quyen

NAY = dt.date.today()


def _ngay(n):
    return (NAY + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    May = type(ql)

    def nguoi(un, role):
        st, d = ql.post('nhan_vien/luu', name=un, username=un, role=role, password=t.mk)
        m = May(t.port)
        ok(f'tạo và đăng nhập {un}', st == 200 and m.post('login', username=un, password=t.mk)[0] == 200, d)
        return m, d.get('id')

    # ---------- Vai trò ----------
    st, d = ql.get('vai_tro')
    vt = {v['id']: v for v in d['ds']}
    ok('danh sách vai trò', st == 200 and set(vt) == set(quyen.CO_SAN) and vt['sale']['so_nguoi'] == 2 and vt['quanly']['khoa'] and set(vt['quanly']['quyen']) == set(quyen.TAT_CA) - {'cd_tien'})  # cd_tien: Chủ hệ thống giữ, xem quyen_chu.py
    st, d = ql.post('vai_tro/luu', ten='Nhân sự', mo_ta='Lo tài khoản', quyen=['viec', 'cd_nhan_vien', 'ghi'])
    ns = d.get('id')
    ok('thêm vai trò', st == 200 and ns, d)
    ok('trùng tên không dấu', ql.post('vai_tro/luu', ten='nhan su', quyen=['viec'])[0] == 400)
    ok('thiếu tên, thiếu màn, quyền lạ', all(ql.post('vai_tro/luu', **b)[0] == 400 for b in (
        dict(ten='', quyen=['viec']), dict(ten='A1', quyen=['ghi']), dict(ten='A2', quyen=['viec', 'la']), dict(ten='A3', quyen='viec'), dict(ten='A4'))))
    ma = ql.post('vai_tro/luu', ten='Thiếu kèm', quyen=['viec', 'cham-lai', 'don_tao'])[1]['id']
    ok('bỏ quyền thiếu quyền đi kèm', next(v for v in ql.get('vai_tro')[1]['ds'] if v['id'] == ma)['quyen'] == ['viec'])
    ok('xóa vai trò không còn người', ql.post('vai_tro/xoa', id=ma)[0] == 200)
    ok('không xóa vai trò có sẵn, không sửa Quản lý', ql.post('vai_tro/xoa', id='sale')[0] == 400 and ql.post('vai_tro/luu', id='quanly', ten='X', quyen=['viec'])[0] == 400)

    # Đổi quyền có hiệu lực ngay
    sale = vt['sale']
    ok('sale đang tạo được khách', s1.post('khach/luu', name='A', phone='0900100001')[0] == 200)
    ql.post('vai_tro/luu', id='sale', ten=sale['ten'], mo_ta=sale['mo_ta'], quyen=['viec', 'khach'])
    ok('tắt quyền ghi thì chặn ngay', s1.post('khach/luu', name='B', phone='0900100002')[0] == 403 and s1.get('khach')[0] == 200)
    ql.post('vai_tro/luu', id='sale', ten=sale['ten'], mo_ta=sale['mo_ta'], quyen=sale['quyen'])
    ok('bật lại', s1.post('khach/luu', name='B', phone='0900100002')[0] == 200)
    ok('nhật ký ghi quyền bớt', any(n['viec'] == 'Đổi phân quyền' and 'bỏ:' in n['chi_tiet'] for n in ql.get('nhat_ky')[1]['ds']))

    # ---------- Tấn công: có cd_nhan_vien nhưng không phải quản lý ----------
    hr, hid = nguoi('nhansu', ns)
    nho = ql.post('vai_tro/luu', ten='Chỉ xem việc', quyen=['viec'])[1]['id']
    _, tid = nguoi('truongnhom', 'truong_nhom')
    _, nid = nguoi('nguoinho', nho)
    qid = ql.get('me')[1]['user']['id']
    for p, b in (('vai_tro/luu', dict(id=ns, ten='Nhân sự', quyen=quyen.TAT_CA)), ('vai_tro/luu', dict(ten='Mới', quyen=['viec'])), ('vai_tro/xoa', dict(id=nho))):
        ok('không phân quyền được: ' + p, hr.post(p, **b)[0] == 403)
    ok('không xem bảng phân quyền', hr.get('vai_tro')[0] == 403)
    for r in ('quanly', 'truong_nhom', 'sale', 'giam_doc'):
        ok('không tạo tài khoản ' + r, hr.post('nhan_vien/luu', name='X', username='x' + r, role=r, password=t.mk)[0] == 403)
        ok('không nâng người khác lên ' + r, hr.post('nhan_vien/luu', id=nid, role=r)[0] == 403)
        ok('không tự nâng lên ' + r, hr.post('nhan_vien/luu', id=hid, role=r)[0] == 403)
    for u in (qid, tid, t.id1):
        for b in (dict(password=t.mk + 'x'), dict(active=False), dict(username='cuop' + str(u)), dict(role=nho), dict(name='Đổi')):
            ok(f'không đụng tài khoản quyền cao hơn {u} {list(b)}', hr.post('nhan_vien/luu', id=u, **b)[0] == 403)
    ok('vai trò kiểu lạ', all(hr.post('nhan_vien/luu', id=nid, role=r)[0] == 400 for r in (['quanly'], {'a': 1}, 'QUANLY', ' quanly', '', 1, True)))
    ok('không tự đổi vai trò, không tự khóa', hr.post('nhan_vien/luu', id=hid, role=nho)[0] == 400 and hr.post('nhan_vien/luu', id=hid, active=False)[0] == 400)
    st, d = hr.post('nhan_vien/luu', name='Mới', username='moi1', role=nho, password=t.mk)
    ok('tạo được tài khoản quyền thấp hơn', st == 200, d)
    ok('bỏ trống vai trò thì không lén thành sale', hr.post('nhan_vien/luu', name='Y', username='moi2')[0] == 403)
    ok('sửa, khóa được tài khoản thấp hơn', hr.post('nhan_vien/luu', id=nid, name='Đổi')[0] == 200 and hr.post('nhan_vien/luu', id=nid, active=False)[0] == 200)
    ok('không có quyền giao khách thì không giao lúc khóa', hr.post('nhan_vien/luu', id=d['id'], active=False, giao_cho=hid)[0] == 403)
    st, d = hr.get('nhan_vien')
    sua = {u['id']: u['sua'] for u in d['ds']}
    ok('cờ sửa được khớp luật', sua[hid] and sua[nid] and not any(sua[u] for u in (qid, tid, t.id1)) and {v['id'] for v in d['vai_tro']} == {ns, nho}, d)
    d = ql.get('nhan_vien')[1]
    ok('quản lý gán được mọi vai trò', len(d['vai_tro']) == len(quyen.CO_SAN) + 2 and all(u['sua'] for u in d['ds']) and {v['id'] for v in d['vai_tro'] if v['nhan_khach']} == {'truong_nhom', 'sale', 'cskh'}, d['vai_tro'])
    ok('quản lý vẫn nguyên', ql.get('me')[1]['user']['role'] == 'quanly' and t.sql('SELECT name,username,active FROM users WHERE id=?', qid) == [('Quản lý', 'quanly', 1)])
    st, d = ql.post('vai_tro/xoa', id=nho)
    v = next(v for v in ql.get('vai_tro')[1]['ds'] if v['id'] == nho)
    ok('còn người thì không xóa vai trò, đếm cả tài khoản đã khóa', st == 400 and v['so_nguoi'] == 1 and v['so_tk'] == 2, (d, v))

    # ---------- Nhật ký ----------
    t.sql('DELETE FROM nhat_ky')
    for i in range(65):  # 65 dòng: 30 hôm nay, 20 hôm qua, 15 cách 10 ngày; sale1 có 12 dòng, đều hôm nay
        n = 0 if i < 30 else -1 if i < 50 else -10
        t.sql('INSERT INTO nhat_ky(user_id,viec,chi_tiet,created) VALUES(?,?,?,?)', t.id1 if i < 12 else qid, 'Thử', str(i), f'{_ngay(n)}T{"23:59:59" if i == 30 else "08:00:00"}')

    def nk(**q):
        d = ql.get('nhat_ky', **q)[1]
        return d['tong'], len(d['ds'])
    ok('nhật ký phân trang', nk() == (65, 50) and nk(trang=2) == (65, 15) and nk(moi_trang=20, trang=4) == (65, 5), (nk(), nk(trang=2)))
    ok('lọc ngày kể cả cuối ngày', nk(tu=_ngay(0), den=_ngay(0)) == (30, 30) and nk(tu=_ngay(-1), den=_ngay(-1)) == (20, 20) and nk(tu=_ngay(-1)) == (50, 50) and nk(den=_ngay(-2)) == (15, 15))
    ok('lọc người và ngày', nk(user_id=t.id1) == (12, 12) and nk(user_id=t.id1, den=_ngay(-1)) == (0, 0))
    ds = [n['id'] for p in (1, 2, 3, 4) for n in ql.get('nhat_ky', moi_trang=20, trang=p)[1]['ds']]
    ok('không trùng, không sót giữa các trang', len(ds) == len(set(ds)) == 65)
    ok('tham số sai', ql.get('nhat_ky', tu='abc')[0] == 400 and ql.get('nhat_ky', moi_trang=9999)[0] == 400)
    ok('không có quyền thì không xem nhật ký', hr.get('nhat_ky')[0] == 403)
