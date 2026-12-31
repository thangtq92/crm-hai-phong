"""Lưới an toàn đợt 1 (YC-116): các đường ghi của dự án Dịch vụ mà đo lúc chạy kiểm thì chưa lần nào thành công, chỉ mới thử lượt bị từ chối.
Ghi chú: POST /api/dv/abm/loi, /api/dv/cd/loi, /api/dv/ag/loi, /api/dv/sx/loi
Bỏ: POST /api/dv/bai/bo, /api/dv/dk/bo, /api/dv/dot/bo. Đổi: POST /api/dv/rr/tt, /api/dv/hop/viec"""
from kiem.dich_vu import ng, sua_khai

LA = 999999  # mã không có


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2

    def moi(duong, **k):
        st, r = ql.post('dv/' + duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r))
        return (r or {}).get('id')

    def ko(ten, kq, ma):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)

    _ghi_chu(t, moi, ko)
    _bai(t, moi, ko)
    _hop_dong(t, moi, ko)
    _rui_ro(t, moi, ko)
    _sau_hop(t, moi, ko)
    for viec in ([], {}, ['duyet'], None, 1, 'la'):  # danh sách, cụm từng làm máy chủ báo lỗi 500 (TypeError)
        ko(f'bước duyệt gửi sai kiểu {viec!r} thì báo lỗi dễ hiểu, không hỏng máy chủ', ql.post('dv/hm/buoc', id=1, viec=viec), 400)
    ok('chưa đăng nhập thì mọi đường đều chặn', all(la.post('dv/' + p, id=1, nd='x', tt=1, viec=[])[0] == 401 for p in ('abm/loi', 'cd/loi', 'ag/loi', 'sx/loi', 'bai/bo', 'dk/bo', 'dot/bo', 'rr/tt', 'hop/viec')))


def _ghi_chu(t, moi, ko):
    """Hai bản ghi mỗi loại: một để ghi, một để chắc là không lẫn sang."""
    ok, ql, a, b, A = t.ok, t.ql, t.s1, t.s2, t.id1
    Q = ql.get('me')[1]['user']['id']
    ids = {'abm': [moi('abm', ten=n) for n in ('Công ty một', 'Công ty hai')], 'cd': [moi('cd', ten=n) for n in ('Chiến dịch một', 'Chiến dịch hai')], 'ag': [moi('ag', ten=n, mang='Nội dung') for n in ('Đơn vị một', 'Đơn vị hai')],
           'sx': [moi('sx', loai='video', ten=n, lam_id=A, han=ng(5)) for n in ('Video một', 'Video hai')]}
    for p, (i, khac) in ids.items():
        doc = lambda n: t.sql("SELECT user_id,nd FROM dv_nk WHERE loai=? AND doi_id=? AND viec='Ghi chú' ORDER BY id", p, n)  # noqa: B023,E731
        ok(f'{p}: ghi chú được, giữ đúng chữ, bỏ khoảng trắng thừa, đúng người', ql.post(f'dv/{p}/loi', id=i, nd='  Khách dặn <b>gọi</b> trước  ')[0] == 200 and doc(i) == [(Q, 'Khách dặn <b>gọi</b> trước')], doc(i))
        ok(f'{p}: không lẫn sang bản ghi khác', doc(khac) == [])
        for ten, k, ma in (('chữ trống', dict(id=i, nd=' \n '), 400), ('không gửi chữ', dict(id=i), 400), ('quá dài', dict(id=i, nd='a' * 2001), 400), ('mã không có', dict(id=LA, nd='x'), 404)):
            ko(f'{p}: ghi chú sai bị chặn, {ten}', ql.post(f'dv/{p}/loi', **k), ma)
        # sx giao cho nhân viên A nên A thấy và ghi được; ba loại còn lại nhân viên không được giao thì không ghi được
        if p == 'sx':
            ok('sx: người được giao ghi được, đứng tên mình', a.post('dv/sx/loi', id=i, nd='Đang dựng')[0] == 200 and doc(i)[-1] == (A, 'Đang dựng'), doc(i))
        r = b.post(f'dv/{p}/loi', id=i, nd='Ghi trộm')
        ok(f'{p}: người không liên quan không ghi được', r[0] in (403, 404) and r[1].get('loi'), r)
        ok(f'{p}: các lần bị chặn không để lại dòng nào', len(doc(i)) == (2 if p == 'sx' else 1) and doc(khac) == [], doc(i))


def _bai(t, moi, ko):
    ok, ql, a, b, A = t.ok, t.ql, t.s1, t.s2, t.id1
    i, giu = (moi('bai', ten=n, kenh='fb', nd='Chữ', viet_id=A, ngay=ng(2)) for n in ('Bài bỏ', 'Bài giữ'))
    bo = lambda n: t.sql('SELECT bo FROM dv_bai WHERE id=?', n) == [(1,)]  # noqa: E731
    r = b.post('dv/bai/bo', id=i)
    ok('bài: người không liên quan không bỏ được', r[0] in (403, 404) and not bo(i), r)
    t.sql('UPDATE dv_bai SET tt=4 WHERE id=?', i)
    ko('bài: đã lên lịch thì người viết không tự bỏ', a.post('dv/bai/bo', id=i), 403)
    ok('bài: đã lên lịch, quản lý vẫn bỏ được, chỉ đúng bài đó', not bo(i) and ql.post('dv/bai/bo', id=i)[0] == 200 and bo(i) and not bo(giu))
    ko('bài: bỏ lần nữa thì báo không còn', ql.post('dv/bai/bo', id=i), 404)
    ok('bài: đang soạn thì người viết tự bỏ được', a.post('dv/bai/bo', id=giu)[0] == 200 and bo(giu))


def _hop_dong(t, moi, ko):
    ok, ql, a = t.ok, t.ql, t.s1
    hd = moi('hd', ten='Hợp đồng lưới ghi', tu=ng(-30), den=ng(200))
    cu, thay, co_hm, bo_duoc = (moi('dk', hd_id=hd, ten=n, nhom='pham_vi', ben='hp') for n in ('Điều khoản cũ', 'Điều khoản thay', 'Có hạng mục', 'Bỏ được'))
    con = lambda bang, n: t.sql(f'SELECT bo FROM {bang} WHERE id=?', n) == [(0,)]  # noqa: E731
    t.sql('UPDATE dv_dk SET thay_id=? WHERE id=?', cu, thay)
    hm = moi('hm', ten='Hạng mục gắn điều khoản')
    t.sql('UPDATE dv_hm SET dk_id=? WHERE id=?', co_hm, hm)
    ko('điều khoản: đang bị thay thì giữ lại', ql.post('dv/dk/bo', id=cu), 400)
    ko('điều khoản: có hạng mục gắn vào thì không bỏ', ql.post('dv/dk/bo', id=co_hm), 400)
    ko('điều khoản: nhân viên không bỏ được', a.post('dv/dk/bo', id=bo_duoc), 403)
    ok('điều khoản: bị chặn thì còn nguyên', all(con('dv_dk', n) for n in (cu, thay, co_hm, bo_duoc)))
    ok('điều khoản: bỏ được khi chưa dính gì, chỉ đúng điều khoản đó', ql.post('dv/dk/bo', id=bo_duoc)[0] == 200 and not con('dv_dk', bo_duoc) and con('dv_dk', cu))
    ko('điều khoản: bỏ lần nữa thì báo không còn', ql.post('dv/dk/bo', id=bo_duoc), 404)

    tra, chua = (moi('dot', hd_id=hd, ten=n, tien='30.000.000', han=ng(9)) for n in ('Đợt đã trả', 'Đợt chưa trả'))
    ok('đợt thu: ghi đã thanh toán', ql.post('dv/dot/xong', id=tra, ngay=ng(0))[0] == 200)
    ko('đợt thu: đã thanh toán thì không bỏ', ql.post('dv/dot/bo', id=tra), 400)
    ko('đợt thu: nhân viên không bỏ được', a.post('dv/dot/bo', id=chua), 403)
    ok('đợt thu: chưa trả thì bỏ được, đợt đã trả còn nguyên', con('dv_dot', chua) and ql.post('dv/dot/bo', id=chua)[0] == 200 and not con('dv_dot', chua) and con('dv_dot', tra))


def _rui_ro(t, moi, ko):
    ok, ql, a, b, A = t.ok, t.ql, t.s1, t.s2, t.id1
    i = moi('rr', loai='rr', ten='Khách chậm duyệt', kha=2, anh=2, xl_id=A)
    xem = lambda: t.sql('SELECT tt,kq,xong_luc FROM dv_rr WHERE id=?', i)[0]  # noqa: E731
    dem = lambda: t.sql("SELECT COUNT(*) FROM dv_nk WHERE loai='rr' AND doi_id=?", i)[0][0]  # noqa: E731
    n = dem()
    ko('rủi ro: xong mà không ghi cách xử lý', ql.post('dv/rr/tt', id=i, tt=2, kq='ok'), 400)
    for v in (3, -1, 'x'):
        ko(f'rủi ro: trạng thái lạ {v!r}', ql.post('dv/rr/tt', id=i, tt=v), 400)
    ko('rủi ro: người không liên quan không đổi được', b.post('dv/rr/tt', id=i, tt=1), 404)
    ok('rủi ro: bị chặn thì còn nguyên, không ghi lịch sử', xem() == (0, '', '') and dem() == n, xem())
    ok('rủi ro: người xử lý chuyển sang đang làm', a.post('dv/rr/tt', id=i, tt=1)[0] == 200 and xem() == (1, '', '') and dem() >= n + 1, xem())
    n = dem()
    ok('rủi ro: bấm lại trạng thái cũ thì không thêm lịch sử', a.post('dv/rr/tt', id=i, tt=1)[0] == 200 and dem() == n)
    ok('rủi ro: xong thì giữ cách xử lý và lúc xong', a.post('dv/rr/tt', id=i, tt=2, kq='Đã gọi, khách duyệt')[0] == 200 and xem()[:2] == (2, 'Đã gọi, khách duyệt') and xem()[2][:10] == ng(0), xem())
    ok('rủi ro: mở lại thì xóa kết quả cũ', ql.post('dv/rr/tt', id=i, tt=0)[0] == 200 and xem() == (0, '', ''), xem())


def _sau_hop(t, moi, ko):
    ok, ql, a, A = t.ok, t.ql, t.s1, t.id1
    h = moi('hop', ten='Họp tuần', ngay=ng(0), viec=[])
    co = lambda: t.sql('SELECT ten,lam_id FROM dv_hm WHERE hop_id=? AND bo=0 ORDER BY id', h)  # noqa: E731
    gui = lambda ds, m=ql, i=h: m.post('dv/hop/viec', id=i, viec=ds)  # noqa: E731
    ko('sau họp: nhân viên không giao được việc', gui([{'ten': 'Trộm'}], a), 403)
    ko('sau họp: không phải danh sách', gui('x'), 400)
    ko('sau họp: quá 30 việc', gui([{'ten': f'V{n}'} for n in range(31)]), 400)
    ko('sau họp: cuộc họp không có', gui([{'ten': 'V'}], i=LA), 404)
    ko('sau họp: một việc sai thì không tạo việc nào', gui([{'ten': 'Việc đúng', 'lam_id': A, 'han': ng(3)}, {'ten': 'Việc sai', 'lam_id': LA, 'han': ng(3)}]), 400)
    ok('sau họp: các lần bị chặn không để lại việc', co() == [], co())
    ok('sau họp: tạo hạng mục đúng người, bỏ tên trống và tên trùng', gui([{'ten': 'Gửi biên bản', 'lam_id': A, 'han': ng(3)}, {'ten': ' '}, {'ten': 'Gửi biên bản'}])[1] == {'so': 1} and co() == [('Gửi biên bản', A)], co())
    ko('sau họp: bấm lại không nhân đôi', gui([{'ten': 'Gửi biên bản', 'lam_id': A, 'han': ng(3)}]), 400)
    ok('sau họp: vẫn chỉ một việc', len(co()) == 1)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
