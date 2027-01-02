"""Mỗi vai trò × mỗi API đã đăng ký: được gọi hay bị chặn phải đúng theo crm/quyen.py. Kèm một vai trò tự tạo và người chưa đăng nhập."""
import os

import server  # nạp mọi API vào ROUTES
from crm import core, quyen

ROUTES = dict(core.ROUTES)  # đúng các đường máy chủ của dự án này mở: chụp ngay sau khi nạp server, vì nhóm kiểm khác có thể nạp thêm API của dự án khác vào cùng tiến trình
CHAN = ('Tài khoản của bạn chưa được mở chức năng này', 'Tài khoản của bạn chỉ được xem, không sửa được dữ liệu')
BO_QUA = {'/api/login', '/api/setup', '/api/logout', '/api/password'}  # ai cũng gọi được, thử riêng ở nhóm khác
CUOI = ('/api/mau/tao', '/api/mau/xoa', '/api/sao_luu/ngay')  # quản lý gọi thật là đổi cả dữ liệu: chỉ thử với người bị chặn
# Điều kiện nằm trong thân chức năng, không ở @route: (đường dẫn, thân gửi, quyền cần)
TRONG = (('GET', 'khach?chi_id=1', None, 'khach_giao'), ('GET', 'vai_tro', None, 'quanly'), ('POST', 'vai_tro/luu', {}, 'quanly'), ('POST', 'vai_tro/xoa', {'id': 'sale'}, 'quanly'))


def kiem(t):
    may, bo = {'quanly': (t.ql, frozenset(quyen.TAT_CA))}, []
    tu_tao = ['khach', 'don', 'bc_doanh_so', 'khach_xuat', 'cham-lai', 'don_giam', 'diem_cham', 'ghi']  # thiếu xem_het nên khach_xuat, cham-lai phải bị tắt
    st, d = t.ql.post('vai_tro/luu', ten='Vai trò thử', quyen=tu_tao)
    t.ok('tạo được vai trò riêng', st == 200, d)
    ma = t.sql('SELECT id FROM vai_tro WHERE ten=?', 'Vai trò thử')[0][0]
    for r in [*(k for k in quyen.CO_SAN if k != 'quanly'), ma]:
        ten = 'mt' + str(len(may))
        st, d = t.ql.post('nhan_vien/luu', name=ten, username=ten, role=r, active=True, password=t.mk)
        m = type(t.ql)(t.port)
        m.post('login', username=ten, password=t.mk)
        co = m.get('me')[1]['user']['quyen']
        may[r] = m, quyen.hieu_luc(tu_tao if r == ma else quyen.CO_SAN[r][2])
        t.ok(f'{ten}: quyền hiệu lực đúng bảng', set(co) == set(may[r][1]), co)
    t.ok('vai trò riêng không có quyền thiếu quyền đi kèm', not {'khach_xuat', 'cham-lai'} & may[ma][1])

    la, sai, n = type(t.ql)(t.port), [], 0
    for (m, p), (_, can, _) in sorted(ROUTES.items(), key=lambda r: r[0][1] in CUOI):
        if p in BO_QUA or p == '/api/me':
            continue
        st, d = la.goi(m, p, {})
        n += 1
        if st != 401:
            sai.append(('chưa đăng nhập', m, p, st))
        for r, (ai, co) in may.items():
            duoc = (not can or any(k in co for k in can)) and (m == 'GET' or p in server.KHONG_GHI or p in core.CHI_XEM or 'ghi' in co)  # KHONG_GHI: tùy chọn hiển thị của chính mình; CHI_XEM: gửi lên chỉ để đọc
            if duoc and p in CUOI:
                bo.append(p)
                continue
            st, d = ai.goi(m, p, {})
            chan = st == 403 and isinstance(d, dict) and d.get('loi') in CHAN
            n += 1
            if chan == duoc or st == 401 or st >= 500:
                sai.append((r, m, p, st, d if isinstance(d, dict) and 'loi' in d else ''))
    t.ok(f'{n} lượt gọi thẳng API đều đúng quyền', not sai, sai[:8])
    t.ok('chỉ bỏ qua lệnh đổi cả dữ liệu', set(bo) <= set(CUOI), bo)

    # API không khai quyền thì ai đăng nhập cũng gọi được: chỉ những đường dưới đây là cố ý. Đường mới phải khai quyen= ở @route. dv/tc/tu-xa: phiên Claude Code tự kiểm khóa hpa_, chưa tạo khóa thì đóng (kiểm ở dv_tc_khoa.py)
    MO = {'/api/me', '/api/meta', '/api/tuy_chon', '/api/tuy_chon/ghim', '/api/anh', '/api/viec/dem', '/api/nhip', '/api/kiem_so', '/api/kiem_so/dong', '/api/dv/tc/tu-xa', *BO_QUA, *(p for p in {k[1] for k in ROUTES} if p.startswith(('/api/vai_tro', '/api/nhap_sheet')))}
    t.ok('API nào không khai quyền thì phải có chủ ý', not [k for k, v in ROUTES.items() if not v[1] and k[1] not in MO], [k for k, v in ROUTES.items() if not v[1] and k[1] not in MO])
    # Xem cả đội nhưng không mở màn nào về khách: có số liệu, không đọc được khách, việc, sự cố
    t.ql.post('vai_tro/luu', ten='Chỉ xem số', quyen=['dashboard', 'xem_het', 'ghi'])
    t.ql.post('nhan_vien/luu', name='xs', username='xemso', role=t.sql("SELECT id FROM vai_tro WHERE ten='Chỉ xem số'")[0][0], active=True, password=t.mk)
    m = type(t.ql)(t.port)
    m.post('login', username='xemso', password=t.mk)
    c = t.khach(t.ql)
    sdt = t.sql('SELECT phone FROM customers WHERE id=?', c)[0][0]
    for ten, ai in (('chỉ xem số', m), ('marketing', may['marketing'][0])):
        r = [ai.get(p, **q)[0] for p, q in (('khach', {}), ('khach/xem', dict(id=c)), ('khach/lich_su', dict(id=c)), ('viec', {}), ('su_co', {}))]
        r += [ai.post(p, **b)[0] for p, b in (('khach/luu', dict(name='x', phone='0987000111')), ('khach/luu', dict(name='x', phone=sdt)), ('khach/ghi_chu', dict(id=c, note='x')), ('viec/them', dict(customer_id=c, title='x', due='2030-01-01')))]
        t.ok(f'vai {ten} không đọc, không thêm, không dò được khách', r == [403] * 9 and sdt not in str(ai.get('dashboard')[1]), r)
        t.ok(f'vai {ten} vẫn mở được phần mềm', [ai.get(p)[0] for p in ('me', 'meta', 'dashboard', 'viec/dem')] == [200] * 4)
    t.ok('giao diện nhận danh sách màn khách', set(m.get('meta')[1]['man_khach']) >= {'khach', 'don', 'viec'})

    sai = []
    for m, p, b, can in TRONG:
        for r, (ai, co) in may.items():
            st, d = ai.goi(m, '/api/' + p, b)
            if (st == 403) == (r == 'quanly' if can == 'quanly' else can in co):
                sai.append((r, p, st, d))
    t.ok('điều kiện trong thân chức năng cũng đúng', not sai, sai[:6])

    # Vai trò chỉ có màn marketing: tạo được, vào được, mở đúng màn đó, không thấy khách và số bán hàng
    rieng = [k for k in quyen.MAN_DU if k in quyen.MKT or k.startswith('ms_')]
    for i, k in enumerate(rieng):
        st, d = t.ql.post('vai_tro/luu', ten=f'Chỉ {k}', quyen=[k, 'ghi'])
        t.ok(f'tạo được vai trò chỉ có {k}, không tự thêm quyền', st == 200 and set(quyen.json.loads(t.sql('SELECT quyen FROM vai_tro WHERE ten=?', f'Chỉ {k}')[0][0])) == {k, 'ghi'}, d)
        t.ql.post('nhan_vien/luu', name=f'mk{i}', username=f'chimkt{i}', role=t.sql('SELECT id FROM vai_tro WHERE ten=?', f'Chỉ {k}')[0][0], active=True, password=t.mk)
        ai = type(t.ql)(t.port)
        ai.post('login', username=f'chimkt{i}', password=t.mk)
        t.ok(f'vai trò chỉ có {k}: vào được phần mềm, không thấy Dashboard, khách, đơn', [ai.get(p)[0] for p in ('me', 'meta', 'viec/dem', 'nhip')] == [200] * 4 and [ai.get(p)[0] for p in ('dashboard', 'khach', 'don', 'viec')] == [403] * 4)
    for ten, q in (('không quyền nào', []), ('chỉ quyền sửa', ['ghi']), ('chỉ quyền duyệt bài, thiếu màn đi kèm', ['mkt_duyet', 'ghi']), ('chỉ quyền cài đặt', ['cd_gia', 'ghi'])):
        t.ok(f'vai trò {ten} thì vẫn báo', t.ql.post('vai_tro/luu', ten='Thiếu màn', quyen=[k for k in q if k in quyen.TEN])[0] == 400)

    # Nâng quyền: người có cd_nhan_vien không phải quản lý thì không tạo, không sửa được quản lý
    t.ql.post('vai_tro/luu', ten='Nhân sự', quyen=['khach', 'cd_nhan_vien', 'ghi', 'xem_het'])
    ns = t.sql('SELECT id FROM vai_tro WHERE ten=?', 'Nhân sự')[0][0]
    t.ql.post('nhan_vien/luu', name='ns', username='nhansu', role=ns, active=True, password=t.mk)
    m = type(t.ql)(t.port)
    m.post('login', username='nhansu', password=t.mk)
    uid = m.get('me')[1]['user']['id']
    ql = t.ql.get('me')[1]['user']['id']
    cu = t.sql('SELECT role,pw,active FROM users WHERE id=?', ql)
    for ten, g in (('tự lên quản lý', dict(id=uid, name='ns', username='nhansu', role='quanly', active=True)),
                   ('tạo tài khoản quản lý', dict(name='x', username='quanly2', role='quanly', active=True, password=t.mk)),
                   ('đổi mật khẩu quản lý', dict(id=ql, name='Quản lý', username='quanly', role='quanly', active=True, password=t.mk + 'x')),
                   ('khóa quản lý', dict(id=ql, name='Quản lý', username='quanly', role='quanly', active=False)),
                   ('hạ vai trò quản lý', dict(id=ql, name='Quản lý', username='quanly', role='sale', active=True))):
        st, d = m.post('nhan_vien/luu', **g)
        t.ok('không ' + ten + ' được', st in (400, 403), (st, d))
    t.ok('tài khoản quản lý còn nguyên', t.sql('SELECT role,pw,active FROM users WHERE id=?', ql) == cu
         and t.sql("SELECT COUNT(*) FROM users WHERE role='quanly'")[0][0] == 1)

    # Đổi vai trò, khóa người có hiệu lực ngay ở lượt gọi kế tiếp, và các máy đang mở biết để tải lại
    v0 = t.ql.get('viec/dem')[1]['cd_v']
    t.ql.post('nhan_vien/luu', id=uid, name='ns', username='nhansu', role='giam_doc', active=True)
    v1 = t.ql.get('viec/dem')[1]['cd_v']
    t.ok('đổi vai trò thì phiên bản cài đặt đổi', v0 != v1)
    t.ok('mất quyền nhân viên ngay', m.get('nhan_vien')[0] in (401, 403))
    t.ql.post('nhan_vien/luu', id=uid, name='ns', username='nhansu', role='giam_doc', active=False)
    t.ok('khóa người thì phiên bản cài đặt đổi', t.ql.get('viec/dem')[1]['cd_v'] != v1)
    t.ok('người bị khóa ra ngay', m.get('khach')[0] == 401)

    # Đường dẫn lạ, thân quá lớn, thiếu header riêng
    for p in ('/../server.py', '/..%2fserver.py', '/%2e%2e/crm/core.py', '/..%5cserver.py', '/C:/Windows/win.ini', '/%5c%5cmay%5cc$', '/js/../../server.py', '/goi/x.js', '/du-lieu/crm.db', '/%00', '/js'):
        st, _ = la.goi('GET', p)
        t.ok('đường dẫn lạ bị chặn: ' + p, st == 404, st)
    t.ok('sale gửi thân hơn 1 MB bị từ chối', t.s1.goi('POST', '/api/khach/ghi_chu', raw=b'{}', dau={'Content-Length': '1000001'})[0] == 413)
    t.ok('không quyền nhập thì bị chặn trước khi đọc tệp', may['cskh'][0].goi('POST', '/api/nhap/xem', raw=b'{}', dau={'Content-Length': '9000000'})[0] == 403)
    t.ok('thiếu header riêng thì chặn', t.ql.goi('POST', '/api/khach/luu', dau={'X-CRM': '0'})[0] == 403)
    assert os.path.exists(t.db_path)
