"""Lưới an toàn các đường ghi chưa bài nào gọi thành công (YC-116): làm đúng rồi đọc lại, người không có quyền, dữ liệu sai, bấm hai lần, bị chặn thì dữ liệu còn nguyên.
Đường: POST /api/tuy_chon, /api/media/mau/bo, /api/media/kq/gop/bo, /api/mkt/dang/gui, /api/mkt/dang/lui, /api/mkt/bai/xoa, /api/mkt/nghien_cuu/xoa, /api/mkt/camp/xoa,
/api/chat/cai/page. Pancake là máy giả trên máy này, không gọi ra ngoài."""
import json

from crm import quyen

from .chat import _mo
from .chat_gia import KHOA_PAGE, ChatGia
from .dich_vu import ng
from .luoi_media import DE, _dung_kb, _ko, _nguoi
from .marketing import DRIVE, NAY
from .media import LINK
from .pos_gia_ghi import GiaGhi, noi_day

MA_SAI = (('không có', 10**9, 404), ('là chữ', 'abc', 400), ('kiểu lạ', [1], 400))


def kiem(t):
    _tuy_chon(t)
    _media(t)
    if t.kb.get('loai') == 'dich_vu':  # các đường dưới chỉ có ở bán lẻ
        return
    man = [q for q in ('mkt-noi-dung', 'mkt-quang-cao', 'mkt-nghien-cuu') if q in quyen.TEN]
    (mkt, idm), (xem, _) = _nguoi(t, 'luoighi-mkt', *man, 'ghi'), _nguoi(t, 'luoighi-xem', *man)
    _dang(t, mkt, idm, xem)
    if 'mkt-nghien-cuu' in man:  # có dự án không dùng màn này
        _nghien_cuu(t, mkt, xem)
    if 'mkt-quang-cao' in man:
        _camp(t, mkt, xem)
    else:
        _ko(t)('dự án có quảng cáo riêng: xóa camp chung đóng', t.ql.post('mkt/camp/xoa', id=1), 403)
    if 'pancake' in t.kb.get('ket_noi', {}):  # để cuối: phải mở lại máy chủ thử
        _page(t)


def _nk(t, viec):
    return t.sql('SELECT COUNT(*) FROM nhat_ky WHERE viec=?', viec)[0][0]


def _bi_chan(t, viec, duong, i, dem, *nguoi):
    """Người không được làm, mã sai: đều báo, và số liệu còn nguyên. nguoi: [(tên, máy, mã lỗi)]."""
    ko, truoc = _ko(t), dem()
    for ten, m, ma in (('chưa đăng nhập', t.la, 401), *nguoi):
        ko(f'{viec}: {ten} thì bị chặn', m.post(duong, id=i), ma)
    for ten, ma_sai, ma in MA_SAI:
        ko(f'{viec}: mã {ten} thì báo', t.ql.post(duong, id=ma_sai), ma)
    t.ok(f'{viec}: bị chặn thì dữ liệu còn nguyên', dem() == truoc, (truoc, dem()))


# ---------- Số dòng mỗi trang ----------
def _tuy_chon(t):
    ok, ko = t.ok, _ko(t)
    dong = lambda m: m.get('me')[1]['user']['tuy_chon']
    khac = dong(t.s2)
    t.sql("UPDATE users SET tuy_chon='{\"khac\": 1}' WHERE id=?", t.id1)
    ko('tùy chọn: chưa đăng nhập thì bị chặn', t.la.post('tuy_chon', dong=20), 401)
    for n in (0, 15, 1000, '20', None, [20]):
        ko(f'tùy chọn: số dòng {n} thì báo', t.s1.post('tuy_chon', dong=n), 400)
    ok('tùy chọn: gửi sai thì không đổi gì', dong(t.s1) == {'khac': 1}, dong(t.s1))
    ok('tùy chọn: lưu được, giữ tùy chọn khác, máy khác đăng nhập cũng thấy', all(t.s1.post('tuy_chon', dong=n)[0] == 200 for n in (50, 100, 100)) and dong(t.s1) == {'khac': 1, 'dong': 100}, dong(t.s1))
    m = type(t.ql)(t.port)
    m.post('login', username='sale1', password=t.mk)
    ok('tùy chọn: đi theo người dùng sang máy khác, không dính sang người khác', dong(m) == dong(t.s1) and dong(t.s2) == khac, (dong(m), dong(t.s2)))


# ---------- Phòng Media ----------
def _media(t):
    ok, ql, ko = t.ok, t.ql, _ko(t)
    (a, ida), (b, _), (xem, _) = (_nguoi(t, n, 'phong-media', *q) for n, q in (('luoighi-a', ('media_ghi', 'ghi')), ('luoighi-b', ('media_ghi', 'ghi')), ('luoighi-c', ())))
    m1, m2 = (a.post('media/mau', loai='kich_ban', cua='tham_khao', ten=f'Mẫu {i}', loi=f'Câu {i}.\nCâu tiếp {i}.')[1]['id'] for i in ('một', 'hai'))
    v = a.post('media/bai', ten='Video lưới ghi', han=ng(20), mau=[m1, m2], dang='review', nguyen_lieu=['canh_that'], **DE)[1]['id']
    kho = lambda: {d['id'] for d in ql.get('media/mau', moi=100)[1]['ds']} & {m1, m2}
    dung = lambda: {d['id'] for d in ql.get('media/bai', id=v)[1]['mau']}
    ok('có hai mẫu, video dùng cả hai', (kho(), dung()) == ({m1, m2}, {m1, m2}), (kho(), dung()))
    _bi_chan(t, 'bỏ mẫu', 'media/mau/bo', m1, lambda: (kho(), dung()), ('người khác', b, 403), ('người chỉ được xem', xem, 403))
    ok('bỏ mẫu: chỉ mẫu đó rời kho và rời video, video và mẫu kia còn', a.post('media/mau/bo', id=m1)[0] == 200 and (kho(), dung()) == ({m2}, {m2}), (kho(), dung()))
    ko('bỏ mẫu lần hai thì báo không còn', a.post('media/mau/bo', id=m1), 404)
    ok('người duyệt bỏ được mẫu người khác thêm', ql.post('media/mau/bo', id=m2)[0] == 200 and (kho(), dung()) == (set(), set()))

    k = _dung_kb(t, a, v)
    a.post('media/kb/gui', id=v)
    ql.post('media/kb/duyet', id=k, dong_y=True)
    r = a.post('media/kq', id=v, link=LINK.format('luoighi'))
    kq = lambda: ql.get('media/bai', id=v)[1]['kq'][0]
    ok('có video chờ xem', r[0] == 200 and kq()['link'] == LINK.format('luoighi'), r)
    la = 404 if t.kb.get('loai') == 'dich_vu' else 403  # Dịch vụ: video không phải của mình thì coi như không có
    for i in range(3):
        a.post('media/kq/gop', id=kq()['id'], giay=str(i), nd=f'Góp ý {i}')
    g = {x['nd']: x['id'] for x in kq()['gop']}
    con = lambda: {x['nd'] for x in kq()['gop']}
    ok('có ba góp ý', con() == {'Góp ý 0', 'Góp ý 1', 'Góp ý 2'}, con())
    _bi_chan(t, 'xóa góp ý', 'media/kq/gop/bo', g['Góp ý 0'], con, ('người khác cùng quyền', b, la), ('người chỉ được xem', xem, 403), ('người không có Phòng Media', t.s1, 403))
    ok('xóa góp ý: người viết xóa đúng dòng của mình', a.post('media/kq/gop/bo', id=g['Góp ý 0'])[0] == 200 and con() == {'Góp ý 1', 'Góp ý 2'}, con())
    ko('xóa góp ý lần hai thì báo không có', a.post('media/kq/gop/bo', id=g['Góp ý 0']), 404)
    ok('xóa góp ý: người duyệt xóa được của người khác', ql.post('media/kq/gop/bo', id=g['Góp ý 2'])[0] == 200 and con() == {'Góp ý 1'}, con())
    ok('trả video lại để sửa', ql.post('media/kq/sua', id=kq()['id'], nd='Sửa chữ')[0] == 200)
    truoc = con()
    ko('video đã xem xong thì không xóa góp ý nữa, kẻo người sửa mất lời dặn', a.post('media/kq/gop/bo', id=g['Góp ý 1']), 403)
    ok('góp ý của video đã trả lại còn nguyên', con() == truoc and 'Góp ý 1' in truoc, con())


# ---------- Bài đăng ----------
def _dang(t, mkt, idm, xem):
    ok, ql, ko = t.ok, t.ql, _ko(t)
    kn = [ql.post('mkt/kenh/luu', ten=f'Kênh lưới ghi {i}', nen='facebook', chi_tieu=1)[1]['id'] for i in (1, 2, 3)]
    dd = lambda b: {k: r for k, *r in t.sql('SELECT kenh_id,id,trang_thai,ban FROM mkt_dang WHERE bai_id=?', b)}
    tt = lambda b: [dd(b)[k][1] for k in kn]
    r = mkt.post('mkt/bai/luu', chu_de='Bài lưới ghi', link=DRIVE, dang=[dict(kenh_id=k, caption=c, hen=NAY + 'T00:01') for k, c in zip(kn, ('Lời một', 'Lời hai', ''))])
    b = r[1]['id']
    i1, i2, i3 = (dd(b)[k][0] for k in kn)
    ok('bài mới có ba kênh, chưa gửi', r[0] == 200 and tt(b) == ['Chưa đăng'] * 3, r)

    # Gửi duyệt
    for ten, m, ma in (('chưa đăng nhập', t.la, 401), ('sale', t.s1, 403), ('người chỉ được xem', xem, 403)):
        ko(f'gửi duyệt: {ten} thì bị chặn', m.post('mkt/dang/gui', ids=[i1]), ma)
    for ten, ids, ma in (('trống', [], 400), ('không phải danh sách', i1, 400), ('quá 100 bài', [i1] * 101, 400), ('mã là chữ', ['abc'], 400), ('mã không có', [10**9], 404)):
        ko(f'gửi duyệt: {ten} thì báo', mkt.post('mkt/dang/gui', ids=ids), ma)
    r = mkt.post('mkt/dang/gui', ids=[i3])
    ko('gửi duyệt: kênh thiếu lời thì không gửi', r, 400)
    ok('gửi duyệt: nói rõ kênh nào thiếu', 'Kênh lưới ghi 3' in str(r[1].get('loi')), r)
    ok('gửi duyệt: bị chặn thì chưa kênh nào đổi', tt(b) == ['Chưa đăng'] * 3, tt(b))
    cu = dd(b)[kn[0]][2]
    st, d = mkt.post('mkt/dang/gui', ids=[i1, i3])
    ok('gửi duyệt: kênh đủ thì đi, kênh thiếu ở lại, kênh không chọn không đụng tới', st == 200 and d['so'] == 1 and len(d['loi']) == 1 and tt(b) == ['Chờ duyệt', 'Chưa đăng', 'Chưa đăng'] and dd(b)[kn[0]][2] == cu + 1, (d, tt(b)))
    ko('gửi duyệt lần hai thì báo đã gửi', mkt.post('mkt/dang/gui', ids=[i1]), 400)
    ok('gửi lần hai không đổi số bản', dd(b)[kn[0]][2] == cu + 1)

    # Bỏ đánh dấu đã đăng
    link = 'https://www.facebook.com/luoi/1'
    ql.post('mkt/dang/duyet', ds=[dict(id=i1, ban=dd(b)[kn[0]][2])], dat=True)
    ko('bỏ đánh dấu: bài mới duyệt, chưa đăng thì báo', ql.post('mkt/dang/lui', id=i1), 400)
    ok('đã đăng', mkt.post('mkt/dang/xong', id=i1, link=link)[0] == 200)
    dong = lambda: t.sql('SELECT trang_thai,link,dang_luc,nguoi_dang,ban FROM mkt_dang WHERE id=?', i1)[0]
    x = dong()
    ok('bài đăng ghi đủ link, giờ, người đăng', x[:2] == ('Đã đăng', link) and x[2][:10] == NAY and x[3] == idm, x)
    _bi_chan(t, 'bỏ đánh dấu đã đăng', 'mkt/dang/lui', i1, dong, ('người viết bài', mkt, 403), ('sale', t.s1, 403))
    ko('bài đã đăng thì không xóa được', mkt.post('mkt/bai/xoa', id=b), 400)
    n = _nk(t, 'Bỏ đánh dấu đã đăng')
    ok('bỏ đánh dấu: về Đã duyệt, xóa link, giờ, người đăng', ql.post('mkt/dang/lui', id=i1)[0] == 200 and dong() == ('Đã duyệt', '', '', None, x[4] + 1), dong())
    ko('bỏ đánh dấu lần hai thì báo', ql.post('mkt/dang/lui', id=i1), 400)
    ok('bỏ đánh dấu: ghi nhật ký đúng một lần', _nk(t, 'Bỏ đánh dấu đã đăng') == n + 1)
    ok('bỏ đánh dấu xong thì đăng lại được bằng chính link đó', mkt.post('mkt/dang/xong', id=i1, link=link)[0] == 200 and dong()[:2] == ('Đã đăng', link))

    # Xóa bài
    b2, b3 = (mkt.post('mkt/bai/luu', chu_de=f'Bài bỏ {i}', link=DRIVE, dang=[dict(kenh_id=kn[0], caption=f'Lời bỏ {i}', hen=NAY + 'T00:01')])[1]['id'] for i in (2, 3))
    co = lambda: {d['id'] for d in ql.get('mkt/bai', moi=100)[1]['ds']} & {b, b2, b3}
    ok('danh sách có đủ ba bài', co() == {b, b2, b3}, co())
    _bi_chan(t, 'xóa bài', 'mkt/bai/xoa', b2, co, ('sale', t.s1, 403), ('người chỉ được xem', xem, 403))
    n = _nk(t, 'Xóa bài đăng')
    ok('xóa bài: chỉ bài đó rời danh sách', mkt.post('mkt/bai/xoa', id=b2)[0] == 200 and co() == {b, b3}, co())
    ko('xóa bài lần hai thì báo không có', mkt.post('mkt/bai/xoa', id=b2), 404)
    ok('xóa bài: ghi nhật ký đúng một lần, bài đã đăng còn nguyên', _nk(t, 'Xóa bài đăng') == n + 1 and dong()[:2] == ('Đã đăng', link))


# ---------- Thẻ nghiên cứu ----------
def _nghien_cuu(t, mkt, xem):
    a, b = (mkt.post('mkt/nghien_cuu/luu', loai='Đối thủ', tieu_de=f'Thẻ lưới {i}', y=['Ý một'], link=DRIVE)[1]['id'] for i in (1, 2))
    _xoa_mot(t, 'xóa thẻ nghiên cứu', 'mkt/nghien_cuu', 'Xóa thẻ nghiên cứu', a, b, mkt, xem)


# ---------- Camp ----------
def _camp(t, mkt, xem):
    ok, ql, ko = t.ok, t.ql, _ko(t)
    a, b = (mkt.post('mkt/camp/luu', ten=f'Camp lưới ghi {i}', nen='facebook', o={})[1]['id'] for i in (1, 2))
    ok('nhập chi cho camp hai', ql.post('mkt/chi/luu', ngay=NAY, ds=[dict(camp_id=b, chi=90000)])[0] == 200)
    _xoa_mot(t, 'xóa camp', 'mkt/camp', 'Xóa camp', a, b, mkt, xem)
    ko('camp đã có chi thì không xóa được', ql.post('mkt/camp/xoa', id=b), 400)
    ok('camp có chi còn nguyên cùng số tiền', t.sql('SELECT chi FROM mkt_chi WHERE camp_id=?', b) == [(90000,)] and t.sql('SELECT COUNT(*) FROM mkt_camp WHERE id=?', b) == [(1,)])


def _xoa_mot(t, viec, duong, nhat_ky, a, b, mkt, xem):
    """Hai dòng a, b vừa tạo. Xóa a: chỉ a mất."""
    co = lambda: {d['id'] for d in t.ql.get(duong, moi=100)[1]['ds']} & {a, b}
    t.ok(f'{viec}: có hai dòng để thử', co() == {a, b}, co())
    _bi_chan(t, viec, duong + '/xoa', a, co, ('sale', t.s1, 403), ('người chỉ được xem', xem, 403))
    n = _nk(t, nhat_ky)
    t.ok(f'{viec}: chỉ dòng đó mất', mkt.post(duong + '/xoa', id=a)[0] == 200 and co() == {b}, co())
    _ko(t)(f'{viec}: lần hai thì báo không có', mkt.post(duong + '/xoa', id=a), 404)
    t.ok(f'{viec}: ghi nhật ký đúng một lần', _nk(t, nhat_ky) == n + 1)


# ---------- Khóa của một Page ----------
def _page(t):
    ok, ql, ko, pos, g = t.ok, t.ql, _ko(t), GiaGhi(), ChatGia()
    g.page['page1'] = ('Page Một', KHOA_PAGE)  # mã Page thật dài hơn 'p1' có sẵn
    noi_day(t, pos)
    _mo(t, pos, g)
    page = lambda: [(p['id'], p['ten'], p['khoa'], p['dung']) for p in ql.get('chat/cai')[1]['page']]
    luu = lambda m=ql, **b: m.post('chat/cai/page', **{'id': 'page1', 'ten': 'Page Một', 'khoa': KHOA_PAGE, **b})
    ko('khóa Page: chưa đăng nhập thì bị chặn', luu(t.la), 401)
    ko('khóa Page: sale thì bị chặn', luu(t.s1), 403)
    truoc = len(g.goi)
    for ten, sai in (('mã Page có dấu gạch chéo', dict(id='../page1')), ('mã Page trống', dict(id='')), ('khóa quá ngắn', dict(khoa='ngan')), ('khóa có dấu cách', dict(khoa='khoa co dau cach 0123456789')), ('khóa trống', dict(khoa=None))):
        ko(f'khóa Page: {ten} thì báo', luu(**sai), 400)
    ok('khóa Page: gửi sai kiểu thì không gọi Pancake', len(g.goi) == truoc, g.goi[truoc:])
    ko('khóa Page: Pancake không nhận khóa thì báo', luu(khoa='khoa-sai-0123456789012345'), 400)
    ok('khóa Page: bị chặn thì chưa lưu Page nào', page() == [], page())
    r = luu()
    ok('khóa Page: khóa đúng thì lưu, chỉ hiện bốn số cuối', r[0] == 200 and page() == [('page1', 'Page Một', KHOA_PAGE[-4:], 0)], (r, page()))
    ok('khóa Page: không trả nguyên khóa về màn', KHOA_PAGE not in json.dumps([r[1], ql.get('chat/cai')[1]]))
    ok('khóa Page: khóa không nằm trong dữ liệu, nhật ký', not t.sql('SELECT 1 FROM nhat_ky WHERE instr(chi_tiet,?)', KHOA_PAGE) and not t.sql('SELECT 1 FROM settings WHERE instr(value,?)', KHOA_PAGE))
    ko('khóa Page: dán khóa hỏng đè lên thì báo', luu(khoa='khoa-sai-0123456789012345'), 400)
    ok('khóa Page: khóa cũ vẫn giữ', page() == [('page1', 'Page Một', KHOA_PAGE[-4:], 0)], page())
    t.sql("UPDATE chat_page SET dung=1 WHERE id='page1'")
    ok('khóa Page: dán lại thì đổi tên, chạy lại, không thêm dòng', luu(ten='Tên mới')[0] == 200 and page() == [('page1', 'Tên mới', KHOA_PAGE[-4:], 0)], page())


kiem.dich_vu = True
