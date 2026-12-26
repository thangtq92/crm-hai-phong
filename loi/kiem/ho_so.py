"""Hồ sơ khách: lịch sử phân trang, lần liên hệ cuối, sự cố, quyền xem và sửa."""
import datetime as dt


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    c = t.khach()
    # khách mới: 1 dòng 'Thêm khách mới'; thêm 45 ghi chú nữa là 46
    for i in range(45):
        s1.post('khach/ghi_chu', id=c, note=f'ghi {i}')
    x = t.xem(c, s1)
    ok('hồ sơ chỉ kèm 20 dòng mới nhất', len(x['lich_su']) == 20 and x['lich_su_tong'] == 46 and x['lich_su'][0]['content'] == 'ghi 44', (len(x['lich_su']), x['lich_su_tong']))
    ok('chưa liên hệ lần nào', x['lien_he_cuoi'] is None)
    tr = [s1.get('khach/lich_su', id=c, trang=i)[1] for i in (1, 2, 3, 4)]
    ok('chia trang 20, 20, 6, 0', [len(a['ds']) for a in tr] == [20, 20, 6, 0] and all(a['tong'] == 46 for a in tr))
    ids = [a['id'] for b in tr for a in b['ds']]
    ok('các trang không trùng, không sót, mới trước', len(set(ids)) == 46 and ids == sorted(ids, reverse=True))
    ok('trang 1 giống phần kèm hồ sơ', tr[0]['ds'] == x['lich_su'])
    t.ghi(c, 'Đã nói chuyện', channel='Zalo', note='hỏi giá')
    for i in range(25):
        s1.post('khach/ghi_chu', id=c, note=f'sau {i}')
    x = t.xem(c, s1)
    ok('lần liên hệ cuối vẫn có khi đã trôi khỏi 20 dòng đầu', x['lien_he_cuoi'] and x['lien_he_cuoi']['result'] == 'Zalo: Đã nói chuyện'
       and not any(a['type'] == 'lien_he' for a in x['lich_su']), x['lien_he_cuoi'])
    d = s1.get('khach/lich_su', id=c, loai='lien_he')[1]
    ok('lọc theo loại', d['tong'] == 1 and [a['type'] for a in d['ds']] == ['lien_he'])
    d = s1.get('khach/lich_su', id=c, loai='lien_he,ghi_chu', moi_trang=50)[1]
    ok('lọc nhiều loại', d['tong'] == 71 and len(d['ds']) == 50, d['tong'])
    ok('loại lạ, trang sai bị chặn', all(s1.get('khach/lich_su', id=c, **k)[0] == 400 for k in ({'loai': 'x'}, {'trang': -1}, {'moi_trang': 5000})))
    ok('sale khác không xem được lịch sử', s2.get('khach/lich_su', id=c)[0] == 404 and t.la.get('khach/lich_su', id=c)[0] == 401)

    # đơn có ngày của lần chăm mang lại đơn: khách có việc gọi tới hạn rồi chốt
    a = t.khach()
    t.don(a)
    o = t.xem(a)['don'][0]
    nhom = t.sql('SELECT nhom,created FROM activities WHERE id=?', o['cham_id'] or 0)
    ok('đơn kèm ngày lần chăm', o['cham_luc'] == (nhom[0][1] if nhom and nhom[0][0] in 'ABC' and nhom[0][0] else None), (o['cham_id'], o['cham_luc'], nhom))

    # sự cố
    k = [t.khach() for _ in range(3)]
    k.append(t.khach(s2))
    for i, muc in zip(k, ('Nhẹ', 'Nặng', 'Vừa', 'Nặng')):
        (s2 if i == k[3] else s1).post('su_co/tao', customer_id=i, product='Dầu gội', occurred=ng(0), severity=muc, description='ngứa')
    d = ql.get('su_co', moi_trang=3)[1]
    ok('sự cố chia trang, nặng trước', d['tong'] == 4 and [s['severity'] for s in d['ds']] == ['Nặng', 'Nặng', 'Vừa'], d)
    ok('sale chỉ thấy sự cố khách mình', s1.get('su_co')[1]['tong'] == 3 and s2.get('su_co')[1]['tong'] == 1)

    # giám đốc xem đủ, không ghi được
    ql.post('nhan_vien/luu', name='GĐ', username='giamdoc', role='giam_doc', active=True, password=t.mk)
    gd = type(t.ql)(t.port)
    gd.post('login', username='giamdoc', password=t.mk)
    ok('giám đốc xem được hồ sơ và lịch sử', gd.get('khach/xem', id=c)[0] == 200 and gd.get('khach/lich_su', id=c)[1]['tong'] == t.xem(c)['lich_su_tong'])
    for p, b in (('khach/ghi_chu', dict(id=c, note='x')), ('khach/luu', dict(id=c, name='x')), ('khach/ghi_nhan', dict(customer_id=c, result='Đã nói chuyện')),
                 ('khach/giao', dict(ids=[c], owner_id=t.id2)), ('khach/xoa', dict(id=c)), ('su_co/tao', dict(customer_id=c)), ('su_co/xong', dict(id=1))):
        ok('giám đốc bị chặn ' + p, gd.post(p, **b)[0] == 403)
