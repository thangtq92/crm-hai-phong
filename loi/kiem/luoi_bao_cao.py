"""Lưới an toàn: báo cáo tự chỉnh, cài đặt giá và chính sách, nhật ký, nối người bên Pancake với nhân viên.

Bán lẻ: GET /api/bao_cao/tuy_chinh/khai, /api/bao_cao/tuy_chinh/gia_tri, POST /api/bao_cao/tuy_chinh/luu, /api/bao_cao/tuy_chinh/xoa, POST /api/cai_dat/luu.
Dự án có nối tin nhắn: GET /api/chat, POST /api/chat/cai/nv. Mọi dự án: GET /api/nhat_ky."""
import json

from kiem.dich_vu import ng
from kiem.luoi_media import _ko, _nguoi

P = 'bao_cao/tuy_chinh'
KY = dict(tu=ng(-29), den=ng(0))


def _ch(dong='trang_thai', **k):
    return dict(dict(dong=dong, cot='', so=['so_don', 'tien'], o='tien', loc={}, moc='len', kieu=''), **k)


def _khai(t):
    ok, ql, s1, ko = t.ok, t.ql, t.s1, _ko(t)
    st, d = ql.get(P + '/khai')
    ok('khai báo có đủ phần màn hình dùng', st == 200 and {'chieu', 'chi_so', 'moc', 'mau', 'luu', 'chung_duoc'} <= set(d) and all({'k', 'ten', 'dang', 'giai', 'nguoc', 'nhom'} <= set(c) for c in d['chi_so']), d)
    n = s1.get(P + '/khai')[1]
    c, cn, s, sn = {x[0] for x in d['chieu']}, {x[0] for x in n['chieu']}, {x['k'] for x in d['chi_so']}, {x['k'] for x in n['chi_so']}
    ok('quản lý thấy cách chia theo nguồn, sản phẩm, thấy giá vốn, lãi', {'nguon', 'san_pham', 'nguoi_ban'} <= c and {'von', 'lai', 'tien'} <= s)
    ok('nhân viên sale không thấy cách chia theo nguồn, sản phẩm', cn < c and not {'nguon', 'camp', 'page', 'san_pham'} & cn and 'trang_thai' in cn, cn)
    ok('nhân viên sale không thấy giá vốn, lãi, chi quảng cáo', sn < s and not {'von', 'lai', 'tl_lai', 'chi', 'roas'} & sn and 'tien' in sn, sn)
    ok('mẫu đưa cho nhân viên sale chỉ dùng thứ người đó xem được', n['mau'] and all(m['ch']['dong'] in cn and set(m['ch']['so']) <= sn for m in n['mau']), n['mau'])
    ok('chỉ người xem cả đội mới chia sẻ được', d['chung_duoc'] == 1 and n['chung_duoc'] == 0)
    for p in ('/khai', '/gia_tri'):
        ko(f'không có quyền báo cáo thì không mở được {p}', t.kho.get(P + p, chieu='trang_thai'), 403)


def _gia_tri(t):
    ok, ql, s1, s2, ko = t.ok, t.ql, t.s1, t.s2, _ko(t)
    k1, k2 = t.khach(s1), t.khach(s2)
    don = [(s1, k1, 'Giao thành công'), (s1, k1, None), (s2, k2, None)]
    for m, k, st in don:
        r = t.don(k, m, ship=0)
        ok('lên đơn thử', r[0] == 200, r)
        if st:
            t.giao(r[1]['id'], m)
    lay = lambda q, m=ql, **k: m.get(P + '/gia_tri', **{**KY, 'chieu': q, **k})
    goc = {r[0]: r[1] for r in t.sql('SELECT status,COUNT(*) FROM orders GROUP BY 1')}
    st, d = lay('trang_thai')
    ok('số đơn từng trạng thái khớp dữ liệu', st == 200 and {r[0]: r[2] for r in d['ds']} == goc and sum(goc.values()) == 3, (d, goc))
    ok('mỗi dòng là khóa, tên, số đơn; xếp theo thứ tự các bước', all(len(r) == 3 and r[1] for r in d['ds']) and [r[0] for r in d['ds']] == ['Chờ giao', 'Giao thành công'], d)
    ok('theo người bán: khóa kèm tên và số đơn, nhiều đơn đứng trước', lay('nguoi_ban')[1]['ds'] == [[f'u{t.id1}', 'sale1', 2], [f'u{t.id2}', 'sale2', 1]], lay('nguoi_ban'))
    ok('nhân viên sale chỉ đếm đơn của mình', lay('nguoi_ban', s2)[1]['ds'] == [[f'u{t.id2}', 'sale2', 1]] and lay('nguoi_ban', s2, owner=t.id1)[1]['ds'] == [[f'u{t.id2}', 'sale2', 1]], lay('nguoi_ban', s2, owner=t.id1))
    ok('quản lý lọc theo một người', [r[2] for r in lay('nguoi_ban', owner=t.id1)[1]['ds']] == [2])
    ok('theo sản phẩm: đủ ba món đã bán', {r[0] for r in lay('san_pham')[1]['ds']} == {'goi', 'xa', 'xit'}, lay('san_pham'))
    ok('theo ngày giao xong thì chỉ còn đơn đã xong', [r[0] for r in lay('trang_thai', moc='xong')[1]['ds']] == ['Giao thành công'], lay('trang_thai', moc='xong'))
    ok('kỳ không có đơn thì trống', lay('trang_thai', tu=ng(-60), den=ng(-40))[1] == {'ds': []})
    gt = lay('trang_thai')[1]['ds'][0]
    r = ql.get(P, **KY, ch=json.dumps(_ch(loc={'trang_thai': [gt[0]]}, so=['tao'])))[1]
    ok('lấy giá trị này làm bộ lọc thì ra đúng số đơn đó', r['tong']['tao'] == gt[2], r['tong'])
    for ten, k in (('lạ', dict(chieu='khong_co')), ('trống', dict(chieu=''))):
        ko(f'cách chia {ten} bị chặn', ql.get(P + '/gia_tri', **KY, **k), 400)
    ko('nhân viên sale không đọc được danh sách nguồn', lay('nguon', s1), 400)
    ko('ngày sai bị chặn', lay('trang_thai', tu='abc'), 400)
    ko('từ ngày sau đến ngày bị chặn', lay('trang_thai', tu=ng(0), den=ng(-3)), 400)


def _luu(t):
    ok, ql, s1, s2, ko = t.ok, t.ql, t.s1, t.s2, _ko(t)
    luu = lambda m=ql, **k: m.post(P + '/luu', **{'ten': 'Theo trạng thái', 'ch': _ch(), **k})
    ds = lambda m=ql: {b['ten']: b for b in m.get(P + '/khai')[1]['luu']}
    st, r = luu(ch=_ch(loc={'trang_thai': ['Chờ giao']}, so=['tien', 'khong_co', 'so_don']))
    b = ds().get('Theo trạng thái', {})
    ok('lưu rồi đọc lại đúng cấu hình, bỏ chỉ số lạ', st == 200 and b.get('id') == r['id'] and b['ch'] == _ch(loc={'trang_thai': ['Chờ giao']}, so=['tien', 'so_don']) and (b['cua_toi'], b['chung']) == (1, 0), b)
    ok('chưa chia sẻ thì người khác không thấy', 'Theo trạng thái' not in ds(s1))
    i = r['id']
    ok('sửa đè đúng báo cáo, không sinh dòng mới', luu(id=i, ten='Đổi tên', ch=_ch('ngay'), chung=True)[1] == {'id': i} and set(ds()) == {'Đổi tên'} and ds()['Đổi tên']['ch']['dong'] == 'ngay', ds())
    b = ds(s1).get('Đổi tên', {})
    ok('chia sẻ rồi thì người khác thấy, ghi rõ của ai', (b.get('cua_toi'), b.get('nguoi'), b.get('id')) == (0, 'Quản lý', i), b)
    luu(ten='Theo nguồn', ch=_ch('nguon'), chung=True)
    luu(ten='Có lãi', ch=_ch(so=['tien', 'lai'], o='lai'), chung=True)
    d = ds(s1)
    ok('báo cáo chia sẻ mà người nhận không được xem cách chia thì không hiện', 'Theo nguồn' in ds() and 'Theo nguồn' not in d, d)
    ok('chỉ số lãi bị bỏ khi người nhận không được xem', d['Có lãi']['ch']['so'] == ['tien'] and d['Có lãi']['ch']['o'] == 'tien' and ds()['Có lãi']['ch']['so'] == ['tien', 'lai'], d['Có lãi'])

    # ---------- Bị chặn thì dữ liệu giữ nguyên ----------
    dem = lambda: t.sql("SELECT key,value FROM settings WHERE key LIKE 'bctc:%' ORDER BY key")
    truoc = dem()
    ko('không sửa được báo cáo của người khác', luu(s1, id=i, ten='Chiếm'), 404)
    ko('không xóa được báo cáo của người khác, kể cả đã chia sẻ', s1.post(P + '/xoa', id=i), 404)
    ko('nhân viên không chia sẻ cho cả đội được', luu(s1, chung=True), 403)
    ko('nhân viên không lưu được cách chia mình không được xem', luu(s1, ch=_ch('nguon')), 400)
    ko('thiếu tên', luu(ten='  '), 400)
    ko('trùng tên khác chữ hoa', luu(ten='đổi TÊN'), 400)
    ko('sửa mà mã không có', luu(id='9-9', ten='Mới'), 404)
    for ten, ch in (('cách chia lạ', _ch('khong_co')), ('cột lạ', _ch(cot='khong_co')), ('bộ lọc lạ', _ch(loc={'khong_co': ['1']})), ('bộ lọc sai kiểu', _ch(loc={'trang_thai': 'Chờ giao'}))):
        ko(f'không lưu cấu hình có {ten}', luu(ten='Hỏng', ch=ch), 400)
    ko('không có quyền báo cáo thì không lưu được', luu(t.kho), 403)
    ko('không có quyền báo cáo thì không xóa được', t.kho.post(P + '/xoa', id=i), 403)
    ko('chưa đăng nhập thì không lưu được', luu(t.la), 401)
    for ten, m in (('không có', '9-9'), ('trống', None), ('kiểu lạ', {'a': 1})):
        ko(f'xóa báo cáo mà mã {ten}', ql.post(P + '/xoa', id=m), 404)
    ok('mọi lần bị chặn đều không ghi gì', dem() == truoc)
    ok('tên dài bị cắt còn 60 chữ', luu(s2, ten='x' * 200)[0] == 200 and list(ds(s2)) and 'x' * 60 in ds(s2) and 'x' * 61 not in ds(s2))
    ok('hai người đặt trùng tên nhau được', luu(s1, ten='Đổi tên')[0] == 200)
    ok('xóa đúng báo cáo của mình, báo cáo khác còn', ql.post(P + '/xoa', id=i)[0] == 200 and set(ds()) == {'Theo nguồn', 'Có lãi'} and [b['cua_toi'] for b in s1.get(P + '/khai')[1]['luu'] if b['ten'] == 'Đổi tên'] == [1], ds())
    khoa = f'bctc:{t.id2}'
    t.sql('UPDATE settings SET value=? WHERE key=?', json.dumps([dict(id=f'{t.id2}-{n}', ten=f'Báo cáo {n}', ch=_ch(), chung=0) for n in range(1, 61)]), khoa)
    ko('đủ 60 báo cáo thì không thêm nữa', luu(s2, ten='Thứ 61'), 400)
    ok('đủ 60 vẫn sửa được cái cũ', luu(s2, id=f'{t.id2}-7', ten='Đã sửa')[0] == 200 and len(json.loads(t.sql('SELECT value FROM settings WHERE key=?', khoa)[0][0])) == 60)


def _cai_dat(t):
    ok, ql, ko = t.ok, t.ql, _ko(t)
    gia, _ = _nguoi(t, 'nguoi-gia', 'viec', 'ghi', 'cd_gia')
    doc = lambda m=ql: m.get('meta')[1]['settings']
    nk = lambda: [n['chi_tiet'] for n in ql.get('nhat_ky')[1]['ds'] if n['viec'] == 'Đổi cài đặt']
    ql.post('cai_dat/luu', giam_toi_da_sale=0, so_don_trung_thanh=3, so_lan_goi_nho=3, chinh_sach_doi_tra='')
    n = len(nk())
    st, d = gia.post('cai_dat/luu', giam_toi_da_sale=50000, so_don_trung_thanh=4, chinh_sach_doi_tra='  Đổi trong 7 ngày  ')
    ok('trả về cài đặt mới và số bản', st == 200 and d['settings']['giam_toi_da_sale'] == 50000 and 'cd_v' in d, d)
    moi = doc()
    ok('người khác đọc lại thấy số mới, mục không gửi giữ nguyên', (moi['giam_toi_da_sale'], moi['so_don_trung_thanh'], moi['chinh_sach_doi_tra'], moi['so_lan_goi_nho']) == (50000, 4, 'Đổi trong 7 ngày', 3), moi)
    ok('nhật ký ghi một dòng, có số cũ và số mới', len(nk()) == n + 1 and '0 → 50.000' in nk()[0] and '3 → 4' in nk()[0], nk()[:1])
    ok('lưu lại y như cũ thì không ghi thêm nhật ký', ql.post('cai_dat/luu', giam_toi_da_sale=50000)[0] == 200 and len(nk()) == n + 1)
    c = t.khach()
    ok('mức giảm mới có hiệu lực ngay lúc lên đơn', t.don(c, discount=50001)[0] == 400 and t.don(c, discount=50000)[0] == 200)

    # ---------- Bị chặn thì không mục nào đổi ----------
    for ten, b in (('mục lạ', dict(khong_co=1)), ('mục có thật nhưng không sửa ở đây', dict(ban_giao_mo_khach=1)), ('mức giảm âm', dict(giam_toi_da_sale=-1)), ('mức giảm quá lớn', dict(giam_toi_da_sale=10_000_001)),
                   ('số đơn dưới 2', dict(so_don_trung_thanh=1)), ('số lần gọi là chữ', dict(so_lan_goi_nho='ba')), ('số lần gọi lẻ', dict(so_lan_goi_nho=2.5)), ('số lần gọi là danh sách', dict(so_lan_goi_nho=[3])),
                   ('chính sách quá dài', dict(chinh_sach_uu_dai='x' * 3001)), ('chính sách không phải chữ', dict(chinh_sach_uu_dai=['x']))):
        ko(f'không lưu khi có {ten}, kể cả mục đúng đi kèm', ql.post('cai_dat/luu', chinh_sach_giao_hang='Lọt vào', **b), 400)
    ko('nhân viên sale không đổi được cài đặt', t.s1.post('cai_dat/luu', giam_toi_da_sale=9_000_000), 403)
    ko('chưa đăng nhập không đổi được cài đặt', t.la.post('cai_dat/luu', giam_toi_da_sale=9_000_000), 401)
    ok('bị chặn thì cài đặt, nhật ký không đổi', doc() == moi and len(nk()) == n + 1, doc())
    ok('chính sách dài đúng 3.000 ký tự thì được', ql.post('cai_dat/luu', chinh_sach_uu_dai='x' * 3000)[0] == 200 and len(doc()['chinh_sach_uu_dai']) == 3000)


def _nhat_ky(t):
    """Phân trang, lọc ngày ở cai_dat.py. Ở đây: dạng trả về, quyền, tham số sai, trên cả dự án Dịch vụ."""
    ok, ql, ko = t.ok, t.ql, _ko(t)
    t.sql("INSERT INTO nhat_ky(user_id,viec,chi_tiet,created) VALUES(?,'Việc lưới','chi tiết lưới',?)", t.id1, ng(1) + 'T00:00:00')
    st, d = ql.get('nhat_ky', moi_trang=1)
    r = d['ds'][0]
    ok('dòng mới nhất đứng đầu, kèm tên người làm', st == 200 and len(d['ds']) == 1 and d['tong'] == t.sql('SELECT COUNT(*) FROM nhat_ky')[0][0] and (r['viec'], r['chi_tiet'], r['user_name'], r['khach']) == ('Việc lưới', 'chi tiết lưới', 'sale1', None), d)
    xem, _ = _nguoi(t, 'nguoi-nk', 'dashboard', 'cd_nhat_ky')
    ok('có quyền Nhật ký thì xem được, không cần là quản lý', xem.get('nhat_ky')[0] == 200)
    ko('không có quyền Nhật ký thì không xem được', t.s1.get('nhat_ky'), 403)
    ko('chưa đăng nhập thì không xem được', t.la.get('nhat_ky'), 401)
    for q in (dict(user_id='abc'), dict(trang=0), dict(trang='x'), dict(moi_trang=101), dict(tu='2026-02-30'), dict(den="1' OR 1=1")):
        ko(f'tham số sai bị chặn: {q}', ql.get('nhat_ky', **q), 400)


def _chat(t):
    """Người bên Pancake và hội thoại ghi thẳng vào dữ liệu tạm; không nối Page nào nên máy không gọi ra ngoài."""
    ok, ql, s1, s2, ko = t.ok, t.ql, t.s1, t.s2, _ko(t)
    t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('nguon_chat_nv',?)", json.dumps({'nv-1': {'ten': 'Người Một', 'uid': None}, 'nv-2': {'ten': 'Người Hai', 'uid': t.id2}}, ensure_ascii=False))
    for i, g in (('h1', 'nv-1'), ('h2', 'nv-2')):
        t.sql("INSERT INTO chat_hoi(id,page_id,ten,can_tai,giao,uid,khach_luc,cap_nhat) VALUES(?,'p1',?,0,?,?,?,?)", i, 'Khách ' + i, g, t.id2 if g == 'nv-2' else None, ng(0) + 'T08:00:00', ng(0) + 'T08:00:00')
    thay = lambda m: {r['id'] for r in m.get('chat', loc='het')[1]['ds']}
    nv = lambda: {n['id']: (n['ten'], n['uid']) for n in ql.get('chat/cai')[1]['nv']}
    ok('chưa nối thì ai cũng thấy khách chưa có người phụ trách', thay(s1) == {'h1'} and thay(s2) == {'h1', 'h2'}, (thay(s1), thay(s2)))
    d = ql.get('chat', loc='het')[1]
    ok('danh sách tin nhắn có đủ phần màn hình dùng', {'ban', 'ds', 'tong', 'trang', 'dem', 'loc', 'page', 'the', 'tt'} <= set(d) and d['tong'] == 2 and {'id', 'ten', 'sdt', 'muc', 'dau', 'the', 'nguoi', 'chua_doc'} <= set(d['ds'][0]), d)
    truoc = nv()
    ko('nhân viên sale không tự nối được', s1.post('chat/cai/nv', id='nv-1', uid=t.id1), 403)
    ko('chưa đăng nhập không nối được', t.la.post('chat/cai/nv', id='nv-1', uid=t.id1), 401)
    for ten, i, u, ma in (('người Pancake không có', 'nv-9', t.id1, 404), ('không ghi người Pancake', None, t.id1, 404), ('nhân viên không có', 'nv-1', 999999, 400), ('nhân viên là chữ', 'nv-1', 'abc', 400)):
        ko(f'nối sai: {ten}', ql.post('chat/cai/nv', id=i, uid=u), ma)
    t.sql('UPDATE users SET active=0 WHERE id=?', t.id2)
    ko('không nối vào người đã nghỉ', ql.post('chat/cai/nv', id='nv-1', uid=t.id2), 400)
    t.sql('UPDATE users SET active=1 WHERE id=?', t.id2)
    ok('nối sai thì không đổi gì', nv() == truoc and thay(s1) == {'h1'}, nv())
    ok('nối xong thì khách về đúng nhân viên, người khác thôi thấy', ql.post('chat/cai/nv', id='nv-1', uid=str(t.id1))[0] == 200 and nv() == {'nv-1': ('Người Một', t.id1), 'nv-2': ('Người Hai', t.id2)} and thay(s1) == {'h1'} and thay(s2) == {'h2'}, (nv(), thay(s1), thay(s2)))
    ok('bỏ nối thì khách lại là chưa ai phụ trách', ql.post('chat/cai/nv', id='nv-2', uid='')[0] == 200 and nv()['nv-2'] == ('Người Hai', None) and thay(s1) == {'h1', 'h2'} and thay(ql) == {'h1', 'h2'}, (nv(), thay(s1)))


def kiem(t):
    _nhat_ky(t)
    if t.kb.get('loai') == 'dich_vu':
        for m, p in (('GET', P + '/khai'), ('GET', P + '/gia_tri'), ('POST', P + '/luu'), ('POST', P + '/xoa'), ('POST', 'cai_dat/luu'), ('GET', 'chat'), ('POST', 'chat/cai/nv')):
            _ko(t)(f'dự án Dịch vụ không mở đường bán lẻ {p}', t.ql.goi(m, '/api/' + p), 404)
        return
    t.kho, _ = _nguoi(t, 'nguoi-kho', 'dashboard', 'don', 'ghi')
    _khai(t)
    _gia_tri(t)
    _luu(t)
    _cai_dat(t)
    if 'chat' in t.kb.get('ket_noi', {}):
        _chat(t)


kiem.dich_vu = True
