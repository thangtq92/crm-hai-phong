"""Lọc bảng theo thời gian (tg) ở mọi danh sách của dự án Dịch vụ: đúng biên đầu cuối kỳ, kỳ sai báo 400, không gửi thì như cũ, không nới phạm vi được xem, lọc kết hợp."""
import datetime as dt

from kiem.dich_vu import ng, sua_khai

SAI = ('2026-13', '2026-W54', '2025-W53', '2026-Q5', '2026-02-30', 'x', '26', '1999', '2026-12-10..2026-12-01', '2026-12-01..', '2026-12-01..2026-12-05..2026-12-09', "2026' OR 1=1", '٢٠٢٦')
DUONG = ('dv/hm', 'dv/bang', 'dv/thoi-gian', 'dv/sx', 'dv/sx/bang', 'dv/sx/nganh', 'dv/bai', 'dv/bai/bang', 'dv/rr', 'dv/hop', 'dv/yc', 'dv/cd', 'dv/dk', 'dv/dot', 'dv/tl-kt', 'dv/tri', 'dv/tri/bh', 'dv/doi-ngu')


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2
    from crm import dv_ht as H, dv_loc_ky as K

    def moi(duong, m=ql, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    lay = lambda d, m=ql, **k: m.get(d, **k)[1]  # noqa: E731
    ma = lambda d, m=ql, **k: {r['id'] for r in lay(d, m, moi_trang=100, **k)['ds']}  # noqa: E731

    # ---------- Đọc mã kỳ ----------
    for tg, kq in (('2026-12-29', ('2026-12-29',) * 2), ('2026-W53', ('2026-12-28', '2027-01-03')), ('2028-02', ('2028-02-01', '2028-02-29')), ('2026-Q4', ('2026-10-01', '2026-12-31')), ('2026', ('2026-01-01', '2026-12-31')), ('2026-12-01..2026-12-05', ('2026-12-01', '2026-12-05'))):
        ok(f'đọc đúng {tg}', K.doc({'tg': tg}) == kq, K.doc({'tg': tg}))
    ok('không gửi thì không lọc', K.doc({}) is None and K.loc({'tg': ''}, 'x') == ('', []))
    for d in DUONG:
        k = {'loai': 'case'} if d == 'dv/sx/nganh' else {}  # bài website không có ô ngành
        ok(f'{d}: kỳ đúng thì chạy', ql.get(d, tg='2026-Q4', **k)[0] == 200, ql.get(d, tg='2026-Q4', **k))
        ok(f'{d}: kỳ sai báo 400', all((r := ql.get(d, tg=s, **k))[0] == 400 and r[1].get('loi') for s in SAI), [(s, ql.get(d, tg=s, **k)) for s in SAI if ql.get(d, tg=s, **k)[0] != 400])
        ok(f'{d}: tg để trống y như không gửi', ql.get(d, **k) == ql.get(d, tg='', **k))
    ok('chưa đăng nhập thì chặn', la.get('dv/hm', tg='2026')[0] == 401)

    # ---------- Kế hoạch: biên của kỳ ----------
    dau, cuoi = '2027-03-01', '2027-03-31'
    ngay = {'2027-02-28': 0, dau: 1, '2027-03-15': 1, cuoi: 1, '2027-04-01': 0}
    h = {n: moi('dv/hm', ten=f'Việc {n}', nhom='Loại thử', lam_id=A, han=n, khach_duyet=False) for n in ngay}
    khong = moi('dv/hm', ten='Việc không hạn', nhom='Loại thử', khach_duyet=False)
    cua_b = moi('dv/hm', ten='Việc của người khác', lam_id=B, han=dau, khach_duyet=False)
    trong = {h[n] for n, v in ngay.items() if v}
    ok('tháng: giữ đúng ngày đầu, ngày cuối, bỏ ngày liền ngoài', ma('dv/hm', tg='2027-03', nhom='Loại thử') == trong)
    ok('quý, năm, ngày, khoảng tự chọn', ma('dv/hm', tg='2027-Q1', nhom='Loại thử') == trong | {h['2027-02-28']} and ma('dv/hm', tg='2027', nhom='Loại thử') == set(h.values()) and ma('dv/hm', tg=dau) == {h[dau], cua_b} and ma('dv/hm', tg=f'{cuoi}..2027-04-01') == {h[cuoi], h['2027-04-01']})
    ok('tuần 13 của 2027: 29/03 đến 04/04', ma('dv/hm', tg='2027-W13') == {h[cuoi], h['2027-04-01']})
    d = lay('dv/hm', tg='2027-03', nhom='Loại thử', gom='nhom')
    ok('ô trạng thái và gom nhóm theo cùng kỳ', d['so']['tong'] == d['tong'] == 3 == sum(g['tong'] for g in d['gom']) and d['so']['khong_han'] == 0, (d['so'], d['gom']))
    ok('đếm việc chưa có hạn bị bỏ ra, theo đúng bộ lọc đang chọn', d['ngoai_ky'] == 1 == len(ma('dv/hm', nhom='Loại thử', tt='khong_han')) and lay('dv/hm', tg='2027-03', lam=A)['ngoai_ky'] == 0)
    ok('không lọc thì không thêm mục trả về', 'ngoai_ky' not in lay('dv/hm'))
    ok('lọc kết hợp với ô tìm, người làm', ma('dv/hm', tg='2027-03', lam=B) == {cua_b} and ma('dv/hm', tg='2027-03', q='15') == {h['2027-03-15']})
    bang = lay('dv/bang', tg='2027-03', nhom='Loại thử')
    ok('bảng việc theo cùng kỳ, lấy tiếp một cột không lẫn với tu', sum(c['so'] for c in bang.values()) == 3 and len(lay('dv/bang', tg='2027-03', nhom='Loại thử', cot='lam', tu=1)['lam']['ds']) == 2, bang)
    ok('dòng thời gian theo cùng kỳ', lay('dv/thoi-gian', tg='2027-03', nhom='Loại thử')['tong'] == 3)
    ok('nhân viên vẫn chỉ thấy phần mình', ma('dv/hm', a, tg='2027-03') == trong and ma('dv/hm', b, tg='2027-03') == {cua_b} and lay('dv/hm', a, tg='2027-03')['ngoai_ky'] == 0 and ma('dv/hm', a, tg='2027-03', lam=B) == set())
    ok('không đổi kỳ của màn Theo kỳ', lay('dv/ke-ky', loai='thang', ky='2027-03')['ky'] == '2027-03')
    ok('đường quyền quản lý vẫn chặn nhân viên', a.get('dv/doi-ngu', tg='2027-03')[0] == 403)

    # ---------- Chờ duyệt theo ngày gửi ----------
    a.post('dv/hm/buoc', id=h['2027-03-15'], viec='gui', link='https://example.com/x')
    t.sql("UPDATE dv_hm SET gui_luc='2026-11-30T23:59:59' WHERE id=?", h['2027-03-15'])
    cho = lambda tg: ma('dv/hm', tt=1, xep='cho', tg_cot='gui', tg=tg)  # noqa: E731
    ok('gửi 23:59 ngày cuối tháng vẫn thuộc tháng đó', cho('2026-11') == cho('2026-11-30') == {h['2027-03-15']} and h['2027-03-15'] not in cho('2026-12'))
    ok('cột ngày lạ bị chặn', ql.get('dv/hm', tg='2026', tg_cot='h.boi')[0] == 400)

    # ---------- Đội ngũ ----------
    n = {r['id']: r for r in lay('dv/doi-ngu', tg='2027-03')['ds']}
    ok('đội ngũ đếm việc có hạn trong kỳ, mức việc không đổi theo kỳ', n[A]['mo'] == 3 and n[B]['mo'] == 1 and {i: r['muc'] for i, r in n.items()} == {r['id']: r['muc'] for r in lay('dv/doi-ngu')['ds']}, n)

    # ---------- Các bảng khác: một mục trong kỳ, một mục ngày liền sau kỳ ----------
    cd = [moi('dv/cd', ten=f'Chiến dịch {i}', tu=u, den=v) for i, (u, v) in enumerate((('2027-01-01', dau), (cuoi, '2027-06-01'), ('2027-04-01', '2027-05-01'), ('2027-01-01', '2027-02-28')))]
    ok('chiến dịch: có chạy trong kỳ, tính cả ngày đầu, ngày cuối', ma('dv/cd', tg='2027-03') == set(cd[:2]), lay('dv/cd', tg='2027-03'))
    hd = moi('dv/hd', loai='hd', ten='Hợp đồng thử', so='HD9', tu=ng(-40), den='2027-12-31', tien=100)
    ql.post('dv/hd/tt', id=hd, tt=1)
    for d, chung, cot in (('dv/sx', dict(loai='web'), 'han'), ('dv/bai', dict(kenh='web'), 'ngay'), ('dv/rr', dict(loai='rr', kha=3, anh=3), 'han'), ('dv/hop', dict(nd='x'), 'ngay'), ('dv/dk', dict(hd_id=hd, nhom='pham_vi', ben='hp', lam_id=A), 'han'), ('dv/dot', dict(hd_id=hd, tien=5), 'han'), ('dv/tl-kt', {}, 'ngay')):
        i = [moi(d, ten=f'Mục {v}', **chung, **{cot: v}) for v in (cuoi, '2027-04-01')]
        co = ma(d, tg='2027-03')
        ok(f'{d}: đúng biên kỳ, bỏ lọc thì còn đủ', co == {i[0]} and set(i) <= ma(d), (co, i))
    moi('dv/sx', loai='case', ten='Case trong kỳ', han=dau, nd={'nganh': 'Thép'})
    moi('dv/sx', loai='case', ten='Case ngoài kỳ', han='2027-04-01', nd={'nganh': 'Thép'})
    ok('sản xuất: theo bước và theo ngành cùng kỳ', sum(c['so'] for c in lay('dv/sx/bang', tg='2027-03', loai='web')['cot'].values()) == 1 == sum(g['tong'] for g in lay('dv/sx/nganh', tg='2027-03', loai='case')['gom']))
    ok('ô số theo cùng kỳ', lay('dv/rr', tg='2027-03')['so']['mo'] == 1 and lay('dv/hop', tg='2027-03')['so']['tat_ca'] == 1 and lay('dv/dot', tg='2027-03')['so']['so_tat_ca'] == 1 and lay('dv/dk', tg='2027-03')['so']['tat_ca'] == 1)
    y = moi('dv/yc', ten='Khách nhờ sửa ảnh')
    t.sql('UPDATE dv_yc SET hen=? WHERE id=?', cuoi, y)
    ok('yêu cầu theo ngày hẹn', ma('dv/yc', tg='2027-03') == {y} and not ma('dv/yc', tg='2027-04'))
    moi('dv/tri', loai='tl', ten='Tài liệu gốc', nguon='https://example.com/t')
    nay = dt.date.today().isoformat()
    ok('kho tri thức theo ngày cập nhật', lay('dv/tri', tg=nay)['tong'] >= 1 and lay('dv/tri', tg=ng(-1))['tong'] == 0 and H.khoang(nay[:7])[0] <= nay)
    ok('bài học theo ngày viết', ql.post('dv/tri/bh', xay_ra='Gửi nhầm bản cũ', anh_huong='Trễ một ngày', de_lot='Không ai kiểm', doi_gi='Thêm bước kiểm')[0] == 200 and lay('dv/tri/bh', tg=nay)['tong'] == 1 and lay('dv/tri/bh', tg=ng(1))['tong'] == 0)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
