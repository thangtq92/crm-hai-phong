"""Kế hoạch theo năm, quý, tháng, tuần; đối chiếu hợp đồng trong kỳ; danh mục công việc hai cấp."""
import datetime as dt

from kiem.dich_vu import ng, sua_khai


def kiem(t):
    ok, ql, a, b, la, A = t.ok, t.ql, t.s1, t.s2, t.la, t.id1
    from crm import dv_ht as H, dv_ke_ky as KK

    def moi(duong, m=ql, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400,)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    ky = lambda m=ql, **k: m.get('dv/ke-ky', **k)[1]  # noqa: E731
    # ---------- Chia kỳ ----------
    for loai, ma in (('nam', '2026'), ('quy', '2026-Q4'), ('thang', '2026-12'), ('thang', '2027-02'), ('tuan', '2026-W53')):
        c, (x, y) = KK._con(loai, *H.khoang(ma)), H.khoang(ma)
        ok(f'kỳ con của {ma} liền nhau, phủ đúng kỳ', c[0]['tu'] == x and c[-1]['den'] == y and all((dt.date.fromisoformat(q['tu']) - dt.date.fromisoformat(p['den'])).days == 1 for p, q in zip(c, c[1:])), c)
    # ---------- Danh mục ----------
    dm = lambda: ql.get('dv/danh-muc')[1]  # noqa: E731
    ok('lần đầu có sẵn danh mục từ khai báo', [d['ten'] for d in dm()['ds']][:2] == ['Video', 'Website'], dm())
    ko('nhân viên không xem, không sửa danh mục', a.get('dv/danh-muc'), (403,))
    ko('nhân viên không thêm danh mục', a.post('dv/danh-muc', ten='X'), (403,))
    ko('chưa đăng nhập thì chặn', la.get('dv/danh-muc'), (401,))
    web = next(d['id'] for d in dm()['ds'] if d['ten'] == 'Website')
    ko('trùng tên, khác hoa thường và dấu', ql.post('dv/danh-muc', ten='WEBSITE'))
    ko('tên trống', ql.post('dv/danh-muc', ten=' '))
    seo = moi('dv/danh-muc', ten='Bài SEO', cha_id=web)
    ko('không lồng ba cấp', ql.post('dv/danh-muc', ten='Cấp ba', cha_id=seo))
    ko('mục có con không thành mục con', ql.post('dv/danh-muc', id=web, ten='Website', cha_id=next(d['id'] for d in dm()['ds'] if d['ten'] == 'Video')))
    ds = [d['ten'] for d in dm()['ds']]
    ok('mục con nằm ngay dưới mục chính', ds.index('Bài SEO') == ds.index('Website') + 1, ds)
    ql.post('dv/danh-muc/xep', id=web, len=True)
    ok('đưa lên đầu, mục con đi theo', [d['ten'] for d in dm()['ds']][:3] == ['Website', 'Bài SEO', 'Video'], dm())
    ok('form hạng mục gợi ý theo danh mục', ql.get('dv/chon')[1]['danh_muc'][:3] == ['Website', 'Bài SEO', 'Video'])

    # ---------- Kỳ ----------
    nay = ng(0)
    q0 = {k: ky(loai=k)['so']['tong'] for k in KK.LOAI}
    h1 = moi('dv/hm', ten='Viết loạt bài', nhom='Bài SEO', lam_id=A, tu=nay, han=nay, khach_duyet=False)
    h2 = moi('dv/hm', ten='Bài số một', nhom='Video', lam_id=A, han=nay, khach_duyet=False, cha_id=h1)
    h3 = moi('dv/hm', ten='Việc dài', nhom='Loại gõ tay', lam_id=A, tu=ng(-1), han=ng(800), khach_duyet=False)
    for k in KK.LOAI:
        d = ky(loai=k)
        ok(f'{k}: đếm đúng theo hạn, kỳ con và danh mục cộng lại bằng kỳ', d['so']['tong'] == q0[k] + 2 == sum(c['tong'] for c in d['con']) == sum(n['tong'] for n in d['nhom']) and d['ky'] == d['nay'], (d['so'], q0[k], d['con'], d['nhom']))
        ok(f'{k}: việc kéo qua kỳ nằm riêng, không đếm', [h['id'] for h in d['keo']] == [h3] and h3 not in [h['id'] for h in d['ds']])
        ok(f'{k}: kỳ trước, kỳ sau quay lại đúng kỳ này', ky(loai=k, ky=d['truoc'])['sau'] == d['ky'] == ky(loai=k, ky=d['sau'])['truoc'])
    n = next(x for x in d['nhom'] if x['ten'] == 'Bài SEO')
    ok('việc con đếm theo danh mục của việc cha, có tên danh mục chính', n['tong'] == 2 and n['cha'] == 'Website', d['nhom'])
    ok('bộ lọc dùng chung với danh sách', ky(loai='tuan', q='Bài số một')['so']['tong'] == 1)
    d = ky(loai='tuan', q='Bài số một')
    ok('việc cha ngoài bộ lọc vẫn hiện làm nền, không đếm', [(h['id'], h.get('nen', False)) for h in d['ds']] == [(h2, False), (h1, True)], d['ds'])
    ko('loại kỳ lạ', ql.get('dv/ke-ky', loai='x'))
    ko('mã kỳ sai', ql.get('dv/ke-ky', loai='thang', ky='2026-13'))
    ok('nhân viên chỉ thấy phần mình', ky(a, loai='tuan')['so']['tong'] == 2 and ky(b, loai='tuan')['so']['tong'] == 0 and not ky(b, loai='tuan')['keo'])
    ok('nhân viên không thấy đối chiếu hợp đồng', ky(a, loai='tuan')['hd'] is None)
    ko('chưa đăng nhập thì chặn kỳ', la.get('dv/ke-ky'), (401,))

    # ---------- Đối chiếu hợp đồng ----------
    ok('chưa có hợp đồng thì nói rõ', ky(loai='thang')['hd']['co'] is False)
    hd = moi('dv/hd', loai='hd', ten='Hợp đồng thử', so='HD1', tu=ng(-40), den=ng(300), tien=123456789)
    k1 = moi('dv/dk', hd_id=hd, ten='Bài website', so='1', nhom='pham_vi', ben='hp', lam_id=A, chu_ky='thang', sl=8, don_vi='bài')
    k2 = moi('dv/dk', hd_id=hd, ten='Video', so='2', nhom='pham_vi', ben='hp', lam_id=A, chu_ky='thang', sl=2, don_vi='video')
    moi('dv/dk', hd_id=hd, ten='Thanh toán kỳ', so='3', nhom='thanh_toan', ben='hp', lam_id=A, chu_ky='thang', sl=5)
    ql.post('dv/hd/tt', id=hd, tt=1)
    ql.post('dv/hm', id=h1, ten='Viết loạt bài', nhom='Bài SEO', lam_id=A, tu=nay, han=nay, khach_duyet=False, dk_id=k1)
    ql.post('dv/dk/ky', id=k1, ky=nay[:7], giao=3)
    x = ky(loai='thang')['hd']
    m = {r['id']: r for r in x['dk']}
    ok('điều khoản có việc và chưa có việc, chưa có việc đứng trước', set(m) == {k1, k2} and m[k1]['tong'] == 1 and m[k2]['tong'] == 0 and x['chua_viec'] == 1 and x['dk'][0]['id'] == k2, x)
    ok('số cam kết, đã giao lấy từ hợp đồng', (m[k1]['o']['cam'], m[k1]['o']['giao'], m[k1]['o']['nhan']) == (8, 3, None), m[k1])
    ok('việc chưa gắn điều khoản được đếm và nêu tên', h2 in [r['id'] for r in x['ngoai']] and x['chua_gan'] >= 1, x)
    ok('không có số tiền', '123456789' not in str(x) and 'tien' not in str(x))
    ok('bộ lọc không làm báo thiếu oan', ky(loai='thang', q='không có gì')['hd']['chua_viec'] == 1)
    ok('quý cộng các tháng còn hiệu lực', ky(loai='quy')['hd']['dk'][-1]['o']['cam'] % 8 == 0)

    # ---------- Đổi tên, bỏ ----------
    ql.post('dv/danh-muc', id=seo, ten='Bài chuẩn SEO', cha_id=web)
    ok('đổi tên thì hạng mục đổi theo', ql.get('dv/hm/mot', id=h1)[1]['nhom'] == 'Bài chuẩn SEO')
    ok('loại gõ tay hiện để đưa vào danh mục', dm()['la'] == [{'ten': 'Loại gõ tay', 'so': 1}], dm()['la'])
    ko('còn hạng mục dùng thì phải chọn nơi nhận', ql.post('dv/danh-muc/bo', id=seo), (409,))
    ko('còn mục con thì không bỏ được', ql.post('dv/danh-muc/bo', id=web, sang=0))
    ko('không chuyển sang chính nó', ql.post('dv/danh-muc/bo', id=seo, sang=seo))
    ok('bỏ và chuyển hạng mục sang danh mục khác', ql.post('dv/danh-muc/bo', id=seo, sang=web)[0] == 200 and ql.get('dv/hm/mot', id=h1)[1]['nhom'] == 'Website')
    ko('bỏ lần hai', ql.post('dv/danh-muc/bo', id=seo), (404,))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
