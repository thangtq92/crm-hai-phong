"""Báo vướng chọn người nhận, trả lời trong trao đổi của hạng mục."""
from kiem.dich_vu import ng, sua_khai


def kiem(t):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2
    from crm import dv_noi_bo
    h = ql.post('dv/hm', ten='Việc vướng', lam_id=A, han=ng(3), khach_duyet=False)[1]['id']
    k = ql.post('dv/hm', ten='Việc khác', lam_id=A, han=ng(3), khach_duyet=False)[1]['id']
    mot = lambda m, i=h: m.get('dv/hm/mot', id=i)  # noqa: E731
    ok('chưa được nhờ thì không thấy', mot(b)[0] == 404)
    for ten, v in (('người lạ', [99999]), ('không phải danh sách', 'x'), ('quá đông', list(range(1, 12)))):
        r = a.post('dv/hm/vuong', id=h, nd='Thiếu ảnh thật', nho=v)
        ok('người được báo sai thì chặn, chưa ghi vướng: ' + ten, r[0] == 400 and not mot(ql)[1]['vuong'], r)
    ok('báo vướng kèm người nhận', a.post('dv/hm/vuong', id=h, nd='Thiếu ảnh thật', nho=[B])[0] == 200 and mot(ql)[1]['nho'] == [B])
    ok('người được nhờ mở được đúng hạng mục đó', mot(b)[0] == 200 and mot(b, k)[0] == 404)

    def tin():
        import sqlite3
        c = sqlite3.connect(t.db_path)
        c.row_factory = sqlite3.Row
        try:
            d = dv_noi_bo.tin(c)
            return [x for x in d['tin'] if x['loai'] == 'dv_vuong'], d['nhan']['dv_vuong']
        finally:
            c.close()
    ds, nhan = tin()
    ok('chuông tới người được nhờ, mở thẳng hạng mục', any(x['ai'] == [B] and x['duong'].endswith(f'hm={h}') for x in ds) and B in nhan, ds)
    ok('người không được nhờ không nhận', not any(A in x['ai'] for x in ds), ds)
    # trả lời
    a.post('dv/hm/loi', id=h, nd='Cần ảnh nào?')
    g = mot(ql)[1]['lich_su'][0]
    ok('trả lời gắn vào dòng gốc', b.post('dv/hm/loi', id=h, nd='Ảnh mặt trước', tra_id=g['id'])[0] == 200 and mot(ql)[1]['lich_su'][0]['tra_id'] == g['id'])
    c = mot(ql)[1]['lich_su'][0]
    a.post('dv/hm/loi', id=h, nd='Đã rõ', tra_id=c['id'])
    ok('trả lời một câu trả lời thì vẫn về dòng gốc', mot(ql)[1]['lich_su'][0]['tra_id'] == g['id'])
    ok('dòng của hạng mục khác thì chặn', ql.post('dv/hm/loi', id=k, nd='x', tra_id=g['id'])[0] == 404)
    ok('mã sai kiểu thì chặn', ql.post('dv/hm/loi', id=h, nd='x', tra_id='abc')[0] == 400)
    ql.post('dv/hm', id=h, ten='Việc vướng', lam_id=A, han=ng(3), khach_duyet=False, chia=True)
    if mot(ql)[1]['chia']:
        ok('không đưa trả lời nội bộ ra cho khách', ql.post('dv/hm/loi', id=h, nd='x', tra_id=g['id'], chung=True)[0] == 400)
    ok('gỡ vướng thì thôi nhờ, hết chuông, hết thấy', a.post('dv/hm/vuong', id=h, nd='')[0] == 200 and mot(b)[0] == 404 and not tin()[0])


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
