"""Phòng Media tự nối bước, dự án Dịch vụ: duyệt kịch bản thì có sẵn lệnh làm video, duyệt video thì có sẵn bài nháp ở Lịch nội dung. Không vượt cổng chi, không tạo trùng, không tự đăng, rút lời duyệt thì dọn sạch.
Bán lẻ phải chọn kênh đăng nên vẫn bấm tay, đã có ở kiem/media.py."""
from kiem.dich_vu import ng, sua_khai
from kiem.luoi_media import DE, _dung_kb, _nguoi
from kiem.media import LINK, NGUON


def kiem(t):
    ok, ql = t.ok, t.ql

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)
    a, ida = _nguoi(t, 'viet', 'phong-media', 'media_ghi', 'ghi', 'lich-noi-dung')
    b, _ = _nguoi(t, 'kholich', 'phong-media', 'media_ghi', 'ghi')
    skill = ql.get('media/chon')[1]['skill']
    ton = next((s for s, y in skill.items() if y['ton_tien'] and 'dung' in y['viec']), None)
    lenh = lambda v: t.sql('SELECT id,tt,tu,boi,skill FROM md_lenh WHERE bai_id=? ORDER BY id', v)  # noqa: E731
    bai = lambda: t.sql('SELECT id,tt,bo FROM dv_bai ORDER BY id')  # noqa: E731

    def toi_lam(m, **k):
        v = m.post('media/bai', ten='Video thử', han=ng(20), dang='review', nguyen_lieu=['canh_that'], **{**DE, **k})[1]['id']
        kb = _dung_kb(t, m, v)
        ok('gửi duyệt kịch bản', m.post('media/kb/gui', id=v)[0] == 200)
        return v, kb

    # ---------- Kịch bản duyệt xong ----------
    v, kb = toi_lam(a)
    ok('chưa duyệt thì chưa có lệnh', not lenh(v))
    ko('người viết không tự duyệt nên không tự sinh lệnh', a.post('media/kb/duyet', id=kb, dong_y=True), (403,))
    ok('duyệt kịch bản', ql.post('media/kb/duyet', id=kb, dong_y=True)[0] == 200)
    l = lenh(v)
    ok('có đúng một lệnh làm video, đứng tên người giữ', len(l) == 1 and l[0][2:4] == (1, ida) and l[0][1] == ('cho_duyet_chi' if skill[l[0][4]]['ton_tien'] else 'dang_lam'), l)
    ql.post('media/kb/duyet', id=kb, dong_y=True)
    ok('duyệt lần nữa không thêm lệnh', len(lenh(v)) == 1)
    r = a.post('media/lenh', id=v)
    ok('bấm tạo lệnh thì nhận đúng lệnh đã có', r[0] == 200 and r[1]['id'] == l[0][0] and len(lenh(v)) == 1 and lenh(v)[0][2] == 0, (r, lenh(v)))
    ko('bấm lần nữa thì báo đang có lệnh', a.post('media/lenh', id=v), (409,))

    if ton:  # đề bài chọn sẵn cách tốn tiền: người duyệt kịch bản có quyền chi cũng không bị tính là đã duyệt chi
        v2, kb2 = toi_lam(a)
        t.sql('UPDATE md_bai SET skill=? WHERE id=?', ton, v2)
        ql.post('media/kb/duyet', id=kb2, dong_y=True)
        l = lenh(v2)
        ok('LỆNH TỐN TIỀN tự tạo vẫn nằm ở Chờ duyệt chi, chưa có mức chi', [(x[1], x[4]) for x in l] == [('cho_duyet_chi', ton)] and t.sql('SELECT duyet_boi,tran_chi FROM md_lenh WHERE id=?', l[0][0])[0][0] is None, l)
        ko('chưa duyệt chi thì người làm không đọc được lệnh', a.get('media/lenh/chu', id=l[0][0]), (403,))
        re = next(s for s, y in skill.items() if not y['ton_tien'] and 'dung' in y['viec'])
        r = a.post('media/lenh', id=v2, skill=re)
        ok('chọn cách khác thì thay lệnh tự tạo, không chạy song song', r[0] == 200 and [x[1] for x in lenh(v2)] == ['huy', 'dang_lam'], lenh(v2))

        # Đã duyệt chi thì lệnh không còn là lệnh tạm, người làm không tự thay được
        v4, kb4 = toi_lam(a)
        t.sql('UPDATE md_bai SET skill=? WHERE id=?', ton, v4)
        ql.post('media/kb/duyet', id=kb4, dong_y=True)
        i4 = lenh(v4)[0][0]
        ok('duyệt chi thì bỏ dấu tự tạo', ql.post('media/lenh/duyet_chi', id=i4, dong_y=True, tran_chi=1000)[0] == 200 and lenh(v4)[0][1:3] == ('dang_lam', 0), lenh(v4))
        ko('lệnh đã duyệt chi không bị thay lặng lẽ', a.post('media/lenh', id=v4, skill=re), (409,))
        ok('và vẫn còn đó', [x[1] for x in lenh(v4)] == ['dang_lam'], lenh(v4))

        # Video làm xong bằng đường khác trong lúc lệnh còn chờ chi
        v5, kb5 = toi_lam(a)
        t.sql('UPDATE md_bai SET skill=? WHERE id=?', ton, v5)
        ql.post('media/kb/duyet', id=kb5, dong_y=True)
        i5 = lenh(v5)[0][0]
        a.post('media/kq', id=v5, link=LINK.format(51))
        ko('video đã có bản để xem thì không duyệt chi nữa', ql.post('media/lenh/duyet_chi', id=i5, dong_y=True, tran_chi=1000), (409,))
        ql.post('media/kq/duyet', id=a.get('media/bai', id=v5)[1]['kq'][0]['id'], nguon=NGUON)
        ok('duyệt video thì hủy lệnh tự tạo còn chờ', lenh(v5)[0][1] == 'huy', lenh(v5))
        ko('không duyệt chi được lệnh đó', ql.post('media/lenh/duyet_chi', id=i5, dong_y=True, tran_chi=1000), (409,))
        t.sql('UPDATE dv_bai SET bo=1')
        t.sql('DELETE FROM dv_bai')

    # ---------- Video duyệt xong ----------
    a.post('media/kq', id=v, link=LINK.format(11))
    k = a.get('media/bai', id=v)[1]['kq'][0]['id']
    ok('chưa duyệt video thì chưa có bài', bai() == [])
    ok('duyệt video', ql.post('media/kq/duyet', id=k, nguon=NGUON)[0] == 200)
    b1 = bai()
    x = a.get('media/bai', id=v)[1]['kq'][0]
    ok('có đúng một bài NHÁP, chưa gửi duyệt, chưa đăng', len(b1) == 1 and b1[0][1] < 3 and not b1[0][2] and x['lich_id'] == b1[0][0] and x['lich_tu'] == 1, (b1, x))
    ok('rút lời duyệt thì bỏ luôn bài nháp đó', ql.post('media/kq/mo_lai', id=k)[0] == 200 and bai()[0][2] == 1 and a.get('media/bai', id=v)[1]['kq'][0]['lich_id'] is None)
    ql.post('media/kq/duyet', id=k, nguon=NGUON)
    n = [y for y in bai() if not y[2]]
    ok('duyệt lại thì có một bài mới, không hai', len(n) == 1, bai())
    r = a.post('media/kq/lich', id=k)
    ok('bấm Đưa vào lịch ra đúng bài đó', r[0] == 200 and r[1]['bai'] == n[0][0] and len([y for y in bai() if not y[2]]) == 1, r)
    ko('người đã nhận bài rồi thì không rút lời duyệt được nữa', ql.post('media/kq/mo_lai', id=k), (409,))

    t.sql('UPDATE md_kq SET lich_id=NULL WHERE id=?', k)
    r = ql.post('media/kq/lich', id=k, caption='Chữ quản lý tự viết')
    ok('tự viết chữ đăng kèm thì là người soạn, CRM tự dựng bài thì không', [t.sql('SELECT soan FROM dv_bai WHERE id=?', i)[0][0] for i in (r[1]['bai'], n[0][0])] == [f"[{ql.get('me')[1]['user']['id']}]", '[]'], r)
    t.sql('DELETE FROM dv_bai WHERE id=?', r[1]['bai'])
    t.sql('UPDATE md_kq SET lich_id=? WHERE id=?', n[0][0], k)

    # ---------- Bài đã có người sửa; người giữ không mở được lịch ----------
    v3, kb3 = toi_lam(b)
    ql.post('media/kb/duyet', id=kb3, dong_y=True)
    b.post('media/kq', id=v3, link=LINK.format(12))
    k3 = b.get('media/bai', id=v3)[1]['kq'][0]['id']
    ok('người giữ không mở được lịch: lời duyệt vẫn qua, bài đứng tên người duyệt', ql.post('media/kq/duyet', id=k3, nguon=NGUON)[0] == 200 and b.get('media/bai', id=v3)[1]['kq'][0]['lich_id'])
    ko('mà người đó vẫn không tự đưa bài vào lịch được', b.post('media/kq/lich', id=k3), (403,))
    # Người duyệt cũng không mở được lịch: không mượn quyền duyệt video để tạo bài
    d, _ = _nguoi(t, 'chiduyet', 'phong-media', 'media_duyet', 'media_ghi', 'ghi', 'xem_het')
    v6, kb6 = toi_lam(b)
    ql.post('media/kb/duyet', id=kb6, dong_y=True)
    b.post('media/kq', id=v6, link=LINK.format(61))
    k6, n = b.get('media/bai', id=v6)[1]['kq'][0]['id'], len(bai())
    r = d.post('media/kq/duyet', id=k6, nguon=NGUON)
    x = b.get('media/bai', id=v6)[1]
    ok('KHÔNG AI MỞ ĐƯỢC LỊCH: duyệt vẫn qua, không tạo bài, có câu báo', r[0] == 200 and 'Chưa tự tạo được bài nháp' in (r[1].get('nhac') or '') and len(bai()) == n and x['kq'][0]['tt'] == 1 and not x['kq'][0]['lich_id'] and any('Chưa tự tạo' in y['viec'] for y in x['nk']), (r, x['nk'][:2]))
    t.sql("UPDATE dv_bai SET updated='2099-01-01T00:00:00' WHERE id=(SELECT lich_id FROM md_kq WHERE id=?)", k3)
    ko('bài đã có người sửa thì không tự bỏ', ql.post('media/kq/mo_lai', id=k3), (409,))
    ok('và cả hai còn nguyên', t.sql('SELECT b.bo FROM md_kq k JOIN dv_bai b ON b.id=k.lich_id WHERE k.id=? AND k.tt=1', k3) == [(0,)])


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
