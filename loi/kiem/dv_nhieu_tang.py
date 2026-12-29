"""Nhiều người duyệt cùng một cấp, và việc chi tiết lồng nhiều tầng."""
from kiem.dich_vu import ng, sua_khai

L = 'https://example.com/ket-qua'


def kiem(t):
    ok, ql, a, b, c, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2
    t.sql("UPDATE users SET role='truong_nhom' WHERE id=?", B)
    ql.post('nhan_vien/luu', name='Duyệt Ba', username='duyetba', password=t.mk, role='truong_nhom', active=True)
    c.post('login', username='duyetba', password=t.mk)
    Q, C = ql.get('me')[1]['user']['id'], c.get('me')[1]['user']['id']
    mot = lambda i, m=ql: m.get('dv/hm/mot', id=i)[1]  # noqa: E731
    luu = lambda **k: ql.post('dv/hm', **{**dict(ten='Duyệt chung', lam_id=A, han=ng(3), khach_duyet=False), **k})  # noqa: E731
    buoc = lambda m, i, viec, **k: m.post('dv/hm/buoc', id=i, viec=viec, **k)  # noqa: E731
    dem = lambda m: m.get('viec/dem')[1].get('cho_duyet', -1)  # noqa: E731

    # ---------- nhiều người một cấp ----------
    for ten, v in (('người làm', [[A]]), ('trùng người chính', [[B]]), ('trùng hai cấp', [[Q], [Q]]), ('cấp chưa có người chính', [[], [Q]]), ('sai kiểu', 'x'), ('người lạ', [[99999]]), ('quá đông', [[1, 2, 3, 4, 5]])):
        r = luu(duyet_id=B, dong=v)
        ok('người duyệt thêm sai thì chặn: ' + ten, r[0] == 400, r)
    i = luu(duyet_id=B, dong=[[Q, C]])[1]['id']
    h = mot(i)
    ok('một cấp nhiều người: hiện đủ', h['so_cap'] == 1 and h.get('nhieu_ky') and h['dong_them'][0] == sorted([Q, C]), h)
    ok('người duyệt thêm thấy hạng mục', c.get('dv/hm/mot', id=i)[0] == 200)
    ok('gửi duyệt', buoc(a, i, 'gui', link=L)[0] == 200)
    ok('người đầu duyệt thì vẫn chờ', buoc(c, i, 'duyet')[0] == 200 and mot(i)['tt'] == 1)
    ok('số chờ duyệt chỉ đếm người chưa duyệt', dem(c) == 0 and dem(b) >= 1, (dem(c), dem(b)))
    ok('duyệt rồi thì không duyệt lần nữa', buoc(c, i, 'duyet')[0] == 403)
    ok('người thứ hai duyệt vẫn chờ người cuối', buoc(b, i, 'duyet')[0] == 200 and mot(i)['tt'] == 1)
    h = mot(i)
    ok('chi tiết ghi ai đã duyệt, ai chưa', h['ds_duyet'][0]['luc'] and {p['id']: bool(p['luc']) for p in h['ds_duyet'][0]['them']} == {Q: False, C: True} and not h['ds_duyet'][0]['xong'], h['ds_duyet'])
    ok('đủ người thì xong', buoc(ql, i, 'duyet')[0] == 200 and mot(i)['tt'] == 3)
    # trả sửa thì làm lại từ đầu
    i = luu(duyet_id=B, dong=[[C]])[1]['id']
    buoc(a, i, 'gui', link=L)
    buoc(b, i, 'duyet')
    ok('trả sửa thì bỏ hết phần đã duyệt', buoc(c, i, 'tra', nd='Thiếu số liệu nguồn')[0] == 200 and mot(i)['tt'] == 0)
    buoc(a, i, 'gui', link=L)
    ok('gửi lại thì duyệt lại từ đầu', buoc(c, i, 'duyet')[0] == 200 and mot(i)['tt'] == 1 and buoc(b, i, 'duyet')[0] == 200 and mot(i)['tt'] == 3)
    # chỉ cần một người
    i = luu(duyet_id=B, dong=[[C]], mot_ky=True)[1]['id']
    buoc(a, i, 'gui', link=L)
    ok('một người duyệt là đủ', buoc(c, i, 'duyet')[0] == 200 and mot(i)['tt'] == 3)
    # hai cấp, cấp 1 hai người
    i = luu(duyet_id=B, duyet2_id=Q, dong=[[C]])[1]['id']
    buoc(a, i, 'gui', link=L)
    ok('cấp 2 chưa tới lượt', buoc(ql, i, 'duyet')[0] == 403)
    buoc(b, i, 'duyet')
    ok('cấp 1 còn một người thì chưa sang cấp 2', mot(i)['cap_nay'] == 1 and buoc(ql, i, 'duyet')[0] == 403)
    buoc(c, i, 'duyet')
    ok('đủ cấp 1 thì sang cấp 2', mot(i)['cap_nay'] == 2 and buoc(ql, i, 'duyet')[0] == 200 and mot(i)['tt'] == 3)
    h = luu(duyet_id=B, dong=[[C]])[1]['id']
    ok('sửa việc khác thì giữ người duyệt thêm', ql.post('dv/hm', id=h, ten='Đổi tên', lam_id=A, han=ng(3), khach_duyet=False, duyet_id=B)[0] == 200 and mot(h)['dong_them'][0] == [C])
    ok('người duyệt thêm chuyển thành người làm thì thôi duyệt', ql.post('dv/hm', id=h, ten='Đổi tên', lam_id=C, han=ng(3), khach_duyet=False, duyet_id=B)[0] == 200 and 'dong_them' not in mot(h))

    # ---------- nhiều tầng ----------
    ds, cha = [], ''
    for n in range(5):
        r = luu(ten=f'Tầng {n + 1}', cha_id=cha)
        cha = r[1].get('id')
        ds.append(cha)
        ok(f'tạo tầng {n + 1}', r[0] == 200, r)
    ok('tầng 6 thì chặn', luu(ten='Tầng 6', cha_id=cha)[0] == 400)
    h = mot(ds[0])
    ok('việc trên cùng thấy cả cây, đúng tầng', [(x['id'], x['bac']) for x in h['con']] == [(x, n + 1) for n, x in enumerate(ds[1:])], h['con'])
    h = mot(ds[4])
    ok('việc dưới cùng biết đường lên, không thêm việc con được', [x['id'] for x in h['tren']] == ds[:4] and not h['them_con'] and h['cha']['id'] == ds[3], h['tren'])
    sua = lambda i, ten, cha: ql.post('dv/hm', id=i, ten=ten, lam_id=A, han=ng(3), khach_duyet=False, cha_id=cha)  # noqa: E731
    ok('không đặt việc trên xuống dưới việc con của nó', sua(ds[0], 'Tầng 1', ds[2])[0] == 400)
    ok('không tự làm cha của mình', sua(ds[1], 'Tầng 2', ds[1])[0] == 400)
    g = luu(ten='Gốc khác')[1]['id']
    ok('chuyển cả nhánh quá 5 tầng thì chặn', sua(ds[0], 'Tầng 1', g)[0] == 400)
    ok('chuyển nhánh vừa đủ thì được', sua(ds[2], 'Tầng 3', g)[0] == 200 and [x['bac'] for x in mot(g)['con']] == [1, 2, 3])
    ok('danh sách chọn việc cha xếp theo tầng', {x['id']: x['bac'] for x in ql.get('dv/chon')[1]['cha']}.get(ds[2]) == 2)
    ok('bỏ việc giữa thì việc dưới lên thay chỗ', ql.post('dv/hm/bo', id=ds[2])[0] == 200 and mot(ds[3])['cha']['id'] == g)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
