"""Người phía khách ở bài, mục sản xuất, hạng mục; nhập bảng cũ khớp người hai bên và cập nhật dòng đã có. Tên trong bài đều là tên giả."""
import json

from kiem.dich_vu import ng, sua_khai

LINK, LINK2 = 'https://example.com/cu', 'https://example.com/moi'
MAT = 'TENKHACHBIMAT'


def kiem(t):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2
    t.sql('UPDATE users SET name=? WHERE id=?', 'Nhân Viên Một', A)
    t.sql('UPDATE users SET name=? WHERE id=?', 'Nhân Viên Hai', B)

    def ko(ten, kq, ma=(400,), chu=''):
        ok(ten, kq[0] in ma and chu in kq[1].get('loi', ''), kq)

    def dt(ten, vai='lam', bo=0):
        t.sql('INSERT INTO dv_dt(ten,chuc,vai,boi,bo,created,updated) VALUES(?,?,?,1,?,?,?)', ten, 'Marketing', vai, bo, '2026-12-01T00:00:00', '2026-12-01T00:00:00')
        return t.sql('SELECT MAX(id) FROM dv_dt')[0][0]
    P = {k: dt(f'Khách {k}', v) for k, v in (('Lan', 'lam'), ('Duy', 'duyet'), ('Xem', 'xem'))}
    P['bo'] = dt('Khách Nghỉ', bo=1)
    t.sql("UPDATE users SET role='dieu_phoi' WHERE id=?", B)
    t.sql("UPDATE users SET role='truong_nhom' WHERE id=?", A)
    m = type('M', (), dict(t=t, ok=staticmethod(ok), ko=staticmethod(ko), ql=ql, a=a, b=b, A=A, B=B, P=P, dt=staticmethod(dt)))
    _nang_cap(m)
    _vai(m)
    _hang_muc(m)
    _khop(m)
    _cap_nhat(m)
    _cap_nhat_bai(m)
    _ma_crm(m)
    _go(m)
    _cong(m)


def _nang_cap(m):
    """CSDL đời trước chưa có cột dt: tự thêm, dòng cũ còn nguyên."""
    from crm import core, dich_vu, dv_sx  # noqa: F401  khai bảng Dịch vụ, dự án bán lẻ không tự nạp lúc mở dữ liệu
    i = m.ql.post('dv/bai', ten='Bài đời trước', kenh='fb', viet_id=m.A)[1]['id']
    for bang in ('dv_bai', 'dv_sx'):
        m.t.sql(f'ALTER TABLE {bang} DROP COLUMN dt')
    c = core.mo_db(m.t.db_path)  # mở là tự nâng cấp
    m.ok('cơ sở dữ liệu cũ tự có cột dt ở bài và sản xuất', not core._cot_thieu(c))
    c.close()
    r = m.ql.get('dv/bai/mot', id=i)
    m.ok('dòng cũ đọc được, chưa có người phía khách', r[0] == 200 and r[1]['viet_id'] == m.A and r[1]['dt'] == {}, r)


def _vai(m):
    ql, ok, ko, P = m.ql, m.ok, m.ko, m.P
    bai = dict(ten='Bài hai bên', kenh='fb', viet_id=m.A, ngay=ng(3))
    i = ql.post('dv/bai', **bai, dt={'viet': [P['Lan'], P['Xem']], 'duyet': [P['Duy']]})[1].get('id')
    mot = lambda: ql.get('dv/bai/mot', id=i)[1]  # noqa: E731
    h = mot()
    ok('bài giữ đủ người hai bên theo vai', h['viet_id'] == m.A and [p['id'] for p in h['dt']['viet']] == [P['Lan'], P['Xem']] and h['dt']['duyet'] == [{'id': P['Duy'], 'ten': 'Khách Duy'}], h['dt'])
    ok('danh sách bài có người phía khách', any(r['id'] == i and r['dt']['viet'][0]['ten'] == 'Khách Lan' for r in ql.get('dv/bai')[1]['ds']))
    ok('lọc bài theo người phía khách', [r['id'] for r in ql.get('dv/bai', viet=f"k{P['Duy']}")[1]['ds']] == [i] and ql.get('dv/bai', viet=f"k{P['bo']}")[1]['tong'] == 0)
    ko('bộ lọc sai', ql.get('dv/bai', viet='kx'))
    ql.post('dv/bai', id=i, **bai)
    ok('không gửi dt thì giữ nguyên', len(mot()['dt']['viet']) == 2)
    for ten, dt in (('người đã bỏ', {'viet': [P['bo']]}), ('mã không có', {'viet': [99999]}), ('vai lạ', {'dang': [P['Lan']]}), ('sai kiểu', [P['Lan']]), ('vai sai kiểu', {'viet': P['Lan']}), ('quá nhiều', {'viet': [P['Lan']] * 11}), ('chữ', {'viet': ["1 OR 1=1"]})):
        ko(f'bài không nhận người phía khách: {ten}', ql.post('dv/bai', id=i, **bai, dt=dt))
    ko('trưởng nhóm không đổi được người phía khách', m.a.post('dv/bai', id=i, **bai, dt={'viet': []}), (403,), 'Quản lý người phía khách')
    ok('trưởng nhóm sửa phần khác vẫn được', m.a.post('dv/bai', id=i, **bai, dt={'viet': [P['Lan'], P['Xem']]})[0] == 200)
    ql.post('dv/bai', id=i, **bai, dt={'viet': []})
    ok('bỏ hết người ở một vai, vai khác còn nguyên', set(mot()['dt']) == {'duyet'}, mot()['dt'])
    s = ql.post('dv/sx', loai='video', ten='Video hai bên', lam_id=m.A, han=ng(5), dt={'lam2': [P['Lan']], 'dang': [P['Xem']], 'duyet': [P['Duy']]})
    ok('sản xuất nhận mọi vai của loại', s[0] == 200 and set(ql.get('dv/sx/mot', id=s[1]['id'])[1]['dt']) == {'lam2', 'dang', 'duyet'}, s)
    ok('lọc sản xuất theo người phía khách', [r['id'] for r in ql.get('dv/sx', loai='video', ai=f"k{P['Xem']}")[1]['ds']] == [s[1]['id']])
    ko('vai không có ở loại này', ql.post('dv/sx', loai='tu_lieu', ten='Tư liệu', dt={'dang': [P['Lan']]}))
    ko('sản xuất không nhận người đã bỏ', ql.post('dv/sx', loai='web', ten='Web', dt={'lam': [P['bo']]}))
    ok('ô chọn chỉ có người đang dùng', {r['id'] for r in ql.get('dv/bai/chon')[1]['dt']} >= {P['Lan'], P['Duy'], P['Xem']} and P['bo'] not in {r['id'] for r in ql.get('dv/bai/chon')[1]['dt']})
    m.bai = i


def _hang_muc(m):
    ql, ok, ko, P = m.ql, m.ok, m.ko, m.P
    r = ql.post('dv/hm', ten='Việc hai bên', lam_id=m.A, han=ng(1), dt_cung=[P['Lan'], P['Xem']])
    i = r[1].get('id')
    h = ql.get('dv/hm/mot', id=i)[1]
    ok('hạng mục có người phía khách cùng tham gia', [p['id'] for p in h['dt_cung']] == [P['Lan'], P['Xem']] and h['lam_id'] == m.A, (r, h.get('dt_cung')))
    ok('lọc hạng mục thấy cả người cùng tham gia', i in [x['id'] for x in ql.get('dv/hm', lam=f"k{P['Xem']}")[1]['ds']])
    ko('người cùng tham gia đã bỏ', ql.post('dv/hm', ten='Hỏng', dt_cung=[P['bo']]))
    ko('thiếu quyền thì không thêm được', m.a.post('dv/hm', ten='Hỏng', dt_cung=[P['Lan']]), (403,))
    hang = {r['id']: r for r in ql.get('dv/theo-nguoi')[1]['nguoi']}
    kh = f"k{P['Lan']}"
    ok('Theo người có hàng riêng của người phía khách, kèm tên', kh in hang and hang[kh]['ten'] == 'Khách Lan' and f'u{m.A}' in hang and hang[f'u{m.A}']['ten'] == '', hang.keys())
    ok('Theo người lọc một người phía khách', [r['id'] for r in ql.get('dv/theo-nguoi', lam=kh)[1]['nguoi']] == [kh])


def _xem(ai, bang, s):
    return ai.goi('POST', '/api/dv/nhap/xem?bang=' + bang, raw=s.encode('utf-8-sig'))


def _gui(ai, bang, d, nguoi=None, **k):
    return ai.post('dv/nhap', bang=bang, ds=[{'v': r['v'], 'lan': r['lan']} for r in d['dong']], nguoi={n['ten']: n['id'] or '' for n in d['nguoi']} | (nguoi or {}), **k)


def _mot(m, ten):
    ds = [r for r in m.ql.get('dv/hm', q=ten)[1]['ds'] if r['ten'] == ten]
    return m.ql.get('dv/hm/mot', id=ds[0]['id'])[1] if ds else {}


def _khop(m):
    ql, ok, ko, P = m.ql, m.ok, m.ko, m.P
    m.dt('Trùng Hai Khách'), m.dt('Trùng hai khách')
    m.t.sql('UPDATE users SET name=? WHERE id=1', 'Trùng Hai Bên')
    kb = m.dt('Trùng Hai Bên')
    dau = 'Nội dung công việc,Người phụ trách,Người duyệt,Người hỗ trợ,Người giám sát,Kết thúc,Tiến độ\n'
    tep = dau + (f'Cả hai bên,Nhân Viên Một + Khách Lan,Khách Duy,Khách Xem,,{ng(4)},Đang làm\n'
                 f'Chỉ khách,Khách Lan,Khách Duy,Nhân Viên Một,,{ng(4)},Đang làm\n'
                 f'Tên trùng,Trùng Hai Khách,,Trùng Hai Bên,Người Lạ,{ng(4)},\n')
    st, d = _xem(ql, 'hm', tep)
    n = {r['ten']: r for r in d['nguoi']}
    ok('khớp cả hai bên, tách được dấu cộng', st == 200 and n['Khách Lan']['id'] == f"k{P['Lan']}" and n['Nhân Viên Một']['id'] == m.A, n)
    ok('trùng tên trong một bên hay giữa hai bên thì không tự khớp', all(n[k]['id'] is None and n[k]['vi_sao'] == 'trung' for k in ('Trùng Hai Khách', 'Trùng Hai Bên')) and n['Người Lạ'] == {'ten': 'Người Lạ', 'id': None, 'vi_sao': ''}, n)
    ok('màn xem trước có người phía khách để chọn', {r['id'] for r in d['dt']} >= set(P.values()) - {P['bo']} and P['bo'] not in {r['id'] for r in d['dt']})
    ko('không chọn được người đã bỏ', _gui(ql, 'hm', d, {'Người Lạ': f"k{P['bo']}"}))
    ko('mã người lạ', _gui(ql, 'hm', d, {'Người Lạ': 'k1;DROP'}))
    r = _gui(ql, 'hm', d, {'Trùng Hai Bên': f'k{kb}'})
    ok('ghi được', r[0] == 200 and r[1]['moi'] == 3 and r[1]['cap_nhat'] == 0, r)
    h = _mot(m, 'Cả hai bên')
    ok('cả hai bên: người mình là chính, không mất ai phía khách', h['lam_id'] == m.A and h['ben'] == 'hp' and h['dt_duyet'] == P['Duy'] and {p['id'] for p in h['dt_cung']} == {P['Lan'], P['Xem']} and not h['chia'], h)
    h = _mot(m, 'Chỉ khách')
    ok('chỉ khách phụ trách: việc phía khách, vẫn giữ người duyệt và hỗ trợ', h['ben'] == 'khach' and h['dt_lam'] == P['Lan'] and h['ho_tro'] == [m.A] and [p['id'] for p in h['dt_cung']] == [P['Duy']], h)
    h = _mot(m, 'Tên trùng')
    ok('tên chưa khớp vào ghi chú, tên đã chọn tay thì đúng người', 'Trùng Hai Khách' in h['mo_ta'] and 'Người Lạ' in h['mo_ta'] and [p['id'] for p in h['dt_cung']] == [kb], h)
    st, d = _xem(m.a, 'hm', tep)
    ok('thiếu quyền giao cho khách thì không khớp sẵn và nói lý do', st == 200 and {r['ten']: r['vi_sao'] for r in d['nguoi']}['Khách Lan'] == 'quyen', d)
    d['dong'] = [r | {'v': r['v'] | {'ten': r['v']['ten'] + ' thử'}} for r in d['dong']]
    ko('thiếu quyền mà tự gửi mã người phía khách', _gui(m.a, 'hm', d, {'Khách Lan': f"k{P['Lan']}"}), (403,))
    ok('điều phối không có quyền duyệt thì không nhập được', _gui(m.b, 'hm', d)[0] == 403)
    st, d = _xem(ql, 'bai', f'Tên bài,Kênh,Người viết,Người duyệt,Ngày đăng,Trạng thái\nBài nhập hai bên,Facebook,"Nhân Viên Một, Khách Lan",Khách Duy,{ng(2)},Yêu cầu viết lại\n')
    r = _gui(ql, 'bai', d)
    b = next(x for x in ql.get('dv/bai', q='Bài nhập hai bên')[1]['ds'])
    ok('nhập bài: đủ hai bên, yêu cầu viết lại thành cần sửa', r[0] == 200 and b['viet_id'] == m.A and [p['id'] for p in b['dt']['viet']] == [P['Lan']] and [p['id'] for p in b['dt']['duyet']] == [P['Duy']] and b['tra'] and b['tt'] < 3, b)
    st, d = _xem(ql, 'video', f'Video,Người viết kịch bản,Người làm video,Người duyệt,Trạng thái\nVideo nhập hai bên,Khách Lan,Nhân Viên Một + Khách Xem,Khách Duy,\n')
    r = _gui(ql, 'video', d)
    s = next(x for x in ql.get('dv/sx', loai='video', q='Video nhập')[1]['ds'])
    ok('nhập video: đúng vai từng bên', r[0] == 200 and s['lam_id'] is None and s['lam2_id'] == m.A and {k: [p['id'] for p in v] for k, v in s['dt'].items()} == {'lam': [P['Lan']], 'lam2': [P['Xem']], 'duyet': [P['Duy']]}, s)


def _cap_nhat(m):
    ql, ok, P, t = m.ql, m.ok, m.P, m.t
    hm = lambda ten, **k: ql.post('dv/hm', ten=ten, **k)[1]['id']  # noqa: E731
    i = hm('Cập nhật một', lam_id=m.A, han=ng(5), link=LINK, mo_ta='Giữ mô tả')
    xong = hm('Cập nhật xong', lam_id=m.A, han=ng(-2), link=LINK)
    t.sql("UPDATE dv_hm SET tt=3,xong_luc='2026-12-01T17:00:00' WHERE id=?", xong)
    sau = hm('Cập nhật đang duyệt', lam_id=m.A, han=ng(5))
    t.sql('UPDATE dv_hm SET tt=1 WHERE id=?', sau)
    d1, d2 = hm('Hai dòng', han=ng(5)), hm('Hai dòng', han=ng(6))
    dau = 'Nội dung công việc,Người phụ trách,Bắt đầu,Kết thúc,Trạng thái,Link,Người duyệt\n'
    tep = dau + (f'cập nhật một,Nhân Viên Hai + Khách Lan,,{ng(9)},Yêu cầu viết lại,{LINK2},\n'
                 f'Cập nhật xong,Nhân Viên Hai,,{ng(9)},Đang làm,{LINK2},\n'
                 f'Cập nhật đang duyệt,,,,Đang làm,,\nHai dòng,Nhân Viên Hai,,{ng(9)},,,\nDòng mới tinh,Nhân Viên Một,,{ng(9)},,,\n')
    d = _xem(ql, 'hm', tep)[1]
    ok('xem trước phân biệt mới, đã có, trùng nhiều', (d['moi'], d['trung']) == (1, 4) and [r.get('nhieu', False) for r in d['dong'] if r['v']['ten'] == 'Hai dòng'] == [True], d['dong'])
    truoc = t.sql('SELECT * FROM dv_hm ORDER BY id'), t.sql('SELECT COUNT(*) FROM dv_buoc'), t.sql('SELECT * FROM dv_ph')
    r = _gui(ql, 'hm', d, xem=True, cap_nhat=True)
    k = {x['v']['ten']: y for x, y in zip(d['dong'], r[1]['dong'])}
    doi = {x['muc']: (x['cu'], x['moi']) for x in k['cập nhật một']['doi']}
    ok('tính thử: đúng loại từng dòng, giá trị cũ và mới', [k[n]['kieu'] for n in ('cập nhật một', 'Cập nhật xong', 'Hai dòng', 'Dòng mới tinh')] == ['sua', 'giu', 'giu', 'moi'] and doi['Người làm'] == ('Nhân Viên Một', 'Nhân Viên Hai') and doi['Link'] == (LINK, LINK2) and 'Hạn' in doi and 'Cần sửa' in doi['Trạng thái'][1], r)
    ok('tính thử không ghi gì', truoc == (t.sql('SELECT * FROM dv_hm ORDER BY id'), t.sql('SELECT COUNT(*) FROM dv_buoc'), t.sql('SELECT * FROM dv_ph')))
    r = ql.post('dv/nhap', bang='hm', ds=[{'v': x['v'], 'lan': x['lan']} for x in d['dong'] if x['trung']], nguoi={})
    ok('mặc định tắt: dòng đã có bị bỏ qua', r[1] == {'moi': 0, 'trung': 4, 'chua_giao': 0, 'cap_nhat': 0} and ql.get('dv/hm/mot', id=i)[1]['link'] == LINK, r)
    r = _gui(ql, 'hm', d, cap_nhat=True)
    ok('trả số cập nhật', r[0] == 200 and r[1] == {'moi': 1, 'trung': 3, 'chua_giao': 0, 'cap_nhat': 1}, r)
    h = ql.get('dv/hm/mot', id=i)[1]
    ok('cập nhật người, hạn, link, cần sửa; tên và mô tả giữ nguyên', (h['ten'], h['mo_ta'], h['lam_id'], h['han'], h['link'], h['tt']) == ('Cập nhật một', 'Giữ mô tả', m.B, ng(9), LINK2, 0) and h['tra'] and [p['id'] for p in h['dt_cung']] == [P['Lan']], h)
    ls = t.sql("SELECT nd FROM dv_buoc WHERE hm_id=? AND viec='Cập nhật từ bảng cũ'", i)
    ok('lịch sử ghi giá trị cũ thành mới', len(ls) == 1 and f'Link: {LINK} → {LINK2}' in ls[0][0] and 'Nhân Viên Một → Nhân Viên Hai' in ls[0][0], ls)
    h = ql.get('dv/hm/mot', id=xong)[1]
    ok('việc đã xong không bị kéo lùi, không đổi người, link', (h['tt'], h['lam_id'], h['link'], h['han']) == (3, m.A, LINK, ng(-2)), h)
    ok('ô trống không xóa, trạng thái không lùi', (lambda h: (h['tt'], h['lam_id'], h['han']) == (1, m.A, ng(5)))(ql.get('dv/hm/mot', id=sau)[1]))
    ok('từ hai mục cùng tên thì không đụng mục nào', all(ql.get('dv/hm/mot', id=n)[1]['lam_id'] is None for n in (d1, d2)))
    r = _gui(ql, 'hm', _xem(ql, 'hm', tep)[1], cap_nhat=True)
    ok('nhập lại lần nữa không đổi gì thêm', r[1]['cap_nhat'] == 0 and r[1]['moi'] == 0, r)
    r = _gui(ql, 'hm', _xem(ql, 'hm', dau + f'Cập nhật đang duyệt,Người Chưa Có,,,,,\n')[1], cap_nhat=True)
    ok('tên chưa khớp không gỡ người đang làm', ql.get('dv/hm/mot', id=sau)[1]['lam_id'] == m.A, r)
    r = _gui(ql, 'hm', _xem(ql, 'hm', dau + 'Cập nhật đang duyệt,Nhân Viên Hai + Người Chưa Có,,,,,\n')[1], cap_nhat=True)
    h = ql.get('dv/hm/mot', id=sau)[1]
    ok('còn tên chưa khớp thì chỉ thêm người, không thay', h['lam_id'] == m.A and h['cung'] == [m.B], (r, h['cung']))
    m.d1, m.d2 = d1, d2


def _cap_nhat_bai(m):
    ql, ok, P, t = m.ql, m.ok, m.P, m.t
    i = ql.post('dv/bai', ten='Bài cập nhật', kenh='fb', viet_id=m.A, ngay=ng(3), nd='Giữ nội dung')[1]['id']
    tep = lambda tt, viet='Khách Lan': f'Tên bài,Người viết,Ngày đăng,Trạng thái\nBài cập nhật,{viet},{ng(6)},{tt}\n'  # noqa: E731
    r = _gui(ql, 'bai', _xem(ql, 'bai', tep('Chờ duyệt'))[1], cap_nhat=True)
    h = ql.get('dv/bai/mot', id=i)[1]
    ok('bài: thêm người phía khách mà không mất người mình, đi tới chờ duyệt', r[1].get('cap_nhat') == 1 and h['viet_id'] == m.A and [p['id'] for p in h['dt']['viet']] == [P['Lan']] and h['tt'] == 3 and h['ngay'] == ng(6) and h['nd'] == 'Giữ nội dung', (r, h))
    _gui(ql, 'bai', _xem(ql, 'bai', tep('Yêu cầu viết lại'))[1], cap_nhat=True)
    h = ql.get('dv/bai/mot', id=i)[1]
    ok('bài: yêu cầu viết lại đưa về cần sửa', h['tt'] < 3 and h['tra'], h)
    t.sql("UPDATE dv_bai SET tt=5,dang_ngay='2026-12-02',tra='' WHERE id=?", i)
    r = _gui(ql, 'bai', _xem(ql, 'bai', tep('Yêu cầu viết lại', 'Nhân Viên Hai'))[1], cap_nhat=True)
    h = ql.get('dv/bai/mot', id=i)[1]
    ok('bài đã đăng thì giữ nguyên', (h['tt'], h['viet_id'], h['tra']) == (5, m.A, '') and r[1]['cap_nhat'] == 0, (r, h))
    s = ql.post('dv/sx', loai='web', ten='Web cập nhật', lam_id=m.A, han=ng(3), nd={'ban_viet': LINK})[1]['id']
    r = _gui(ql, 'web', _xem(ql, 'web', f'Bài viết,Người viết bài,Ngày nộp,Link bài viết,Trạng thái duyệt\nWeb cập nhật,Nhân Viên Hai,{ng(4)},{LINK2},Chờ duyệt\n')[1], cap_nhat=True)
    h = ql.get('dv/sx/mot', id=s)[1]
    ok('sản xuất: đổi người, hạn, link, bước', r[1].get('cap_nhat') == 1 and h['lam_id'] == m.B and h['han'] == ng(4) and h['nd']['ban_viet'] == LINK2 and h['cho'], (r, h))


def _ma_crm(m):
    ql, ok, ko = m.ql, m.ok, m.ko
    tep = lambda ma: f'Mã CRM,Nội dung công việc,Người phụ trách,Kết thúc\n{ma},Tên đã đổi ở bảng cũ,Nhân Viên Hai,{ng(8)}\n'  # noqa: E731
    r = _gui(ql, 'hm', _xem(ql, 'hm', tep(m.d2))[1], cap_nhat=True)
    h, k = (ql.get('dv/hm/mot', id=i)[1] for i in (m.d2, m.d1))
    ok('mã CRM chỉ đúng một mục, không đổi tên', r[1].get('cap_nhat') == 1 and (h['ten'], h['lam_id'], h['han'], k['lam_id']) == ('Hai dòng', m.B, ng(8), None), (r, h))
    ql.post('dv/hm/bo', id=m.d1)
    for ten, ma in (('đã bỏ', m.d1), ('không có', 999999), ('bằng 0', 0), ('chữ lạ', '1 OR 1=1')):
        d = _xem(ql, 'hm', tep(ma))[1]
        ok(f'mã CRM {ten}: xem trước báo ngay dòng', d['loi'] == 1 and d['dong'][0].get('loi') and d['moi'] == 0 and not d['dong'][0]['trung'], d)
        ko(f'mã CRM {ten}: không ghi', _gui(ql, 'hm', d, cap_nhat=True), chu='Mã CRM')
    ok('không sinh dòng mới từ mã sai', ql.get('dv/hm', q='Tên đã đổi ở bảng cũ')[1]['tong'] == 0)
    d = {'dong': [{'v': {'ten': 'Loạt trùng 0'}, 'lan': 1}, {'v': {'ten': 'Loạt trùng 0', 'ma': '0'}, 'lan': 1}], 'nguoi': []}
    ko('mã 0 không trỏ vào dòng vừa thêm cùng loạt', _gui(ql, 'hm', d, cap_nhat=True))


def _go(m):
    ql, ok, P, t = m.ql, m.ok, m.P, m.t
    p = m.dt('Khách Sắp Nghỉ')
    mo = ql.post('dv/bai', ten='Bài còn mở', kenh='fb', dt={'viet': [p, P['Lan']]})[1]['id']
    xong = ql.post('dv/bai', ten='Bài đã đăng', kenh='fb', dt={'viet': [p]})[1]['id']
    t.sql('UPDATE dv_bai SET tt=5 WHERE id=?', xong)
    s = ql.post('dv/sx', loai='web', ten='Web còn mở', dt={'lam': [p]})[1]['id']
    h = ql.post('dv/hm', ten='Việc còn mở', dt_cung=[p])[1]['id']
    r = ql.post('dv/phoi/dt/bo', id=p)
    dt = lambda duong, i: ql.get(f'dv/{duong}/mot', id=i)[1]['dt']  # noqa: E731
    ok('bỏ người phía khách: gỡ khỏi việc chưa xong, người khác còn nguyên', r[0] == 200 and [q['id'] for q in dt('bai', mo)['viet']] == [P['Lan']] and dt('sx', s) == {} and ql.get('dv/hm/mot', id=h)[1]['dt_cung'] == [], r)
    ok('bài đã đăng giữ tên người từng làm', [q['id'] for q in dt('bai', xong)['viet']] == [p])


def _cong(m):
    """Khách không thấy thêm: tên người cùng tham gia, bài, mục sản xuất đều không có ở cổng, ở mọi vai."""
    from crm import core, dv_cong as C, dv_ht as H
    from crm.core import Loi
    ql, ok, t = m.ql, m.ok, m.t
    an = m.dt(MAT)
    h = ql.post('dv/hm', ten='Việc đã chia', chia=True, lam_id=m.A, han=ng(2), dt_cung=[an])[1]['id']
    ql.post('dv/hm', ten=f'{MAT} chưa chia', dt_cung=[an])
    ql.post('dv/bai', ten=f'{MAT} bài', kenh='fb', dt={'viet': [an]})
    ql.post('dv/sx', loai='web', ten=f'{MAT} web', dt={'lam': [an]})
    P = {v: m.dt(f'Cổng {v}', v) for v in H.VAI}
    c, ra = core.mo_db(t.db_path), []
    try:
        for i in P.values():
            moc = c.execute('SELECT created FROM dv_dt WHERE id=?', (i,)).fetchone()[0]
            for viec in C.XEM:
                for b in ({}, {'id': h}, {'trang': 1}):
                    try:
                        ra.append((viec, json.dumps(C.xem(c, {}, {'dt': i, 'moc': moc, 'viec': viec, 'b': json.dumps(b)}), ensure_ascii=False)))
                    except (Loi, KeyError, TypeError):
                        continue
    finally:
        c.close()
    thay = any('Việc đã chia' in s for _, s in ra)
    ok('cổng đối tác không lộ thêm cột hay bản ghi nào', thay and not [v for v, s in ra if MAT in s or 'dt_cung' in s], [(v, s[:300]) for v, s in ra if MAT in s or 'dt_cung' in s][:2])


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
