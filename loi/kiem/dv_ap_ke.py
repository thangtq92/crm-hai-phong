"""Ấn phẩm đi cùng Kế hoạch: đặt là có hạng mục, hạng mục theo đúng bước của đơn, duyệt Đạt thì mở việc đem ra dùng, đổi người đổi hạn khớp hai chiều, bài học quay lại đơn sau."""
import json

from kiem.dich_vu import ng
from kiem.dv_ap import _goi, _lam, sua_khai


def _nang_cap(t, i):
    """Dữ liệu đời trước chưa có cột ap_id: mở là tự nâng. Chỉ mục của cột mới mà đặt ở SCHEMA thì dự án dừng hẳn, không mở được."""
    from crm import core, dv_ap_ke_hoach  # noqa: F401  khai bảng, chỉ mục của dự án Dịch vụ
    t.sql('DROP INDEX dvh_ap')
    t.sql('ALTER TABLE dv_hm DROP COLUMN ap_id')
    c = core.mo_db(t.db_path)
    t.ok('dữ liệu cũ tự có cột ap_id và chỉ mục, hạng mục cũ còn nguyên', not core._cot_thieu(c) and c.execute("SELECT 1 FROM sqlite_master WHERE name='dvh_ap'").fetchone() and c.execute('SELECT 1 FROM dv_hm WHERE id=? AND ap_id IS NULL', (i,)).fetchone())
    c.close()


def kiem(t):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2

    def ko(ten, kq, ma):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)
    t.sql("UPDATE users SET role='pho_ql' WHERE id=?", B)
    ql.post('dv/tc/goi/nhap', goi=_goi())
    dat = lambda m=a, **k: m.post('dv/ap', **dict(loai='anh', ten='Ảnh ưu đãi', de='Chủ shop mỹ phẩm xem, bấm nhắn tin', dau_vao={'co': '4:5'}) | k)[1]  # noqa: E731
    hm = lambda i, m=ql: m.get('dv/hm/mot', id=i)[1]  # noqa: E731
    xong = lambda i: [m['ten'] for m in hm(i)['ds_muc'] if m['xong']]  # noqa: E731

    _nang_cap(t, dat()['hm_id'])
    d = dat(han=ng(4))
    h = hm(d['hm_id'])
    ok('đặt xong có hạng mục: đúng người, hạn, đủ năm bước', (h['ten'], h['lam_id'], h['han'], h['tt'], len(h['ds_muc'])) == ('Ảnh: Ảnh ưu đãi', A, ng(4), 0, 5) and a.get('dv/ap/mot', id=d['id'])[1]['don']['hm_id'] == h['id'], h)
    ok('người đặt thấy hạng mục của mình', a.get('dv/hm/mot', id=h['id'])[0] == 200)
    ok('không gửi duyệt, duyệt tay ở Kế hoạch', h['nut'] == ['sua'], h['nut'])
    ko('gửi thẳng lệnh cũng bị chặn', ql.post('dv/hm/buoc', id=h['id'], viec='gui', nd='xong rồi'), 409)

    from crm import core, dv_nhap_sua as N
    c = core.mo_db(t.db_path)
    k = N.Ke(dict(c.execute('SELECT * FROM dv_hm WHERE id=?', (h['id'],)).fetchone()), False)
    c.close()
    N._hm_tt(k, dict(tt='xong'))
    ok('nhập bảng cũ không đổi được bước của đơn', 'tt' not in k.cot and k.giu, (k.cot, k.giu))
    ko('bỏ ở Kế hoạch thì mời bỏ ở đơn', ql.post('dv/hm/bo', id=h['id']), 409)

    _lam(a, d['luot_id'])
    h = hm(d['hm_id'])
    ok('thợ làm, soát xong: hạng mục sang chờ duyệt, có link sản phẩm', h['tt'] == 1 and len(xong(h['id'])) == 4 and h['link'].startswith('https://claude.ai/artifact/') and len(h['ket_qua']) == 3, h)
    ko('duyệt ở Kế hoạch thì mời mở đơn', ql.post('dv/hm/buoc', id=h['id'], viec='duyet'), 409)
    b.post('dv/tc/luot/duyet', id=d['luot_id'], dat=False, gop_y='Chữ nhỏ quá, đổi nền sáng')
    h = hm(d['hm_id'])
    ok('trả lại: hạng mục về đang làm, có lý do, bỏ tích', (h['tt'], h['tra'], xong(h['id'])) == (0, 'Chữ nhỏ quá, đổi nền sáng', []), h)
    _lam(a, d['luot_id'])
    b.post('dv/tc/luot/duyet', id=d['luot_id'], dat=True, vong=2)
    h = hm(d['hm_id'])
    ke = t.sql('SELECT id FROM dv_hm WHERE truoc_id=?', h['id'])
    k = hm(ke[0][0])
    ok('duyệt Đạt: hạng mục xong, mở đúng một việc đem ra dùng, có hạn và người', h['tt'] == 3 and len(xong(h['id'])) == 5 and len(ke) == 1 and k['ten'].startswith('Đăng ảnh') and k['lam_id'] == A and k['han'] and k['link'] == h['link'] and 'gui' in a.get('dv/hm/mot', id=k['id'])[1]['nut'], (h, k))

    # Bài học quay lại đơn sau
    d2 = dat(ten='Ảnh hai')
    ok('đơn sau: thợ đọc lý do bị trả lại lần trước', 'đừng lặp lại:\n- Chữ nhỏ quá' in a.get('dv/ap/mot', id=d2['id'])[1]['de'])
    ok('xong việc đem ra dùng thì gửi duyệt như hạng mục thường', a.post('dv/hm/buoc', id=k['id'], viec='gui', nd='Nền sáng ra gấp đôi tin nhắn')[0] == 200)

    # Đổi khớp hai chiều
    ql.post('dv/ap/sua', id=d2['id'], phu_id=B, han=ng(6), ten='Ảnh ba')
    h = hm(d2['hm_id'])
    ok('sửa đơn thì hạng mục đổi theo', (h['ten'], h['lam_id'], h['han']) == ('Ảnh: Ảnh ba', B, ng(6)), h)
    r = ql.post('dv/hm', id=h['id'], ten='Ảnh: Ảnh năm', gd_id=h['gd_id'], lam_id=A, han=ng(8), khach_duyet=False, ly_do_han='Khách đổi lịch')
    o = ql.get('dv/ap/mot', id=d2['id'])[1]['don']
    ok('sửa ở Kế hoạch thì đơn đổi theo', r[0] == 200 and (o['ten'], o['phu_id'], o['han']) == ('Ảnh năm', A, ng(8)), (r, o))
    # Đơn không phải lối vòng qua luật giao việc, luật duyệt của Kế hoạch
    sua_hm = lambda i, **k: ql.post('dv/hm', id=i, **dict(ten='Ảnh: Ảnh bốn', lam_id=A, han=ng(4), khach_duyet=False, ly_do_han='Khách đổi lịch') | k)  # noqa: E731
    t.sql("UPDATE users SET role='nv' WHERE id=?", B)
    d3 = dat(ten='Ảnh bốn', han=ng(4))
    sua_hm(d3['hm_id'], lam_id=B)
    ko('việc đã giao người khác: người đặt không giành lại được', a.post('dv/ap/sua', id=d3['id'], phu_id=A), 403)
    ko('không có quyền giao việc thì không lùi hạn được', a.post('dv/ap/sua', id=d3['id'], han=ng(60)), 403)
    ok('rút ngắn hạn thì được', a.post('dv/ap/sua', id=d3['id'], han=ng(3))[0] == 200 and hm(d3['hm_id'])['han'] == ng(3))
    t.sql("UPDATE users SET role='pho_ql' WHERE id=?", B)
    sua_hm(d3['hm_id'], duyet_id=B)
    cu = t.sql('SELECT lam_id FROM dv_hm WHERE id=?', d3['hm_id'])[0][0]
    t.sql('UPDATE dv_hm SET lam_id=NULL WHERE id=?', d3['hm_id'])
    t.sql('UPDATE dv_ap SET phu_id=NULL WHERE id=?', d3['id'])
    r = a.post('dv/ap/sua', id=d3['id'], phu_id=A)
    ok('việc đang trống người thì người đặt tự nhận lại được', r[0] == 200 and t.sql('SELECT lam_id FROM dv_hm WHERE id=?', d3['hm_id'])[0][0] == A, r)
    t.sql('UPDATE dv_hm SET lam_id=? WHERE id=?', cu, d3['hm_id'])
    t.sql('UPDATE dv_ap SET phu_id=? WHERE id=?', cu, d3['id'])
    ko('người đứng tên không được trùng người duyệt', ql.post('dv/ap/sua', id=d3['id'], phu_id=B), 400)
    sua_hm(d3['hm_id'], lam_id=B, duyet_id=None, khach_duyet=True)
    _lam(a, d3['luot_id'])
    b.post('dv/tc/luot/duyet', id=d3['luot_id'], dat=True, vong=1)
    h3 = hm(d3['hm_id'])
    ke3 = lambda: len(t.sql('SELECT id FROM dv_hm WHERE truoc_id=?', h3['id']))  # noqa: E731
    ok('người làm tự duyệt đơn: hạng mục vẫn chờ người khác, chưa mở việc sau', h3['tt'] == 1 and 'duyet' in h3['nut'] and 'duyet' not in hm(h3['id'], b)['nut'] and ke3() == 0, h3['nut'])
    r = ql.post('dv/hm/buoc', id=h3['id'], viec='duyet')
    ok('người khác duyệt xong thì vẫn phải qua khách', r[0] == 200 and hm(h3['id'])['tt'] == 2 and ke3() == 0, r)
    r = ql.post('dv/hm/buoc', id=h3['id'], viec='khach_duyet', khach_ten='Chị Lan', khach_ngay=ng(0), nd='Khách nhắn đồng ý')
    ok('khách duyệt rồi mới xong và mở việc đem ra dùng', r[0] == 200 and hm(h3['id'])['tt'] == 3 and ke3() == 1, r)

    # Khuôn cho cả đội xem sản phẩm, không cho đọc góp ý của đơn người khác
    t.sql("UPDATE users SET role='nv' WHERE id=?", B)
    ql.post('dv/ap/khuon', id=d['id'], bat=True, giu='Nền sáng')
    ok('đơn của người khác thành khuôn: góp ý của nó không lọt sang đơn mình', 'Chữ nhỏ quá' not in b.get('dv/ap/mot', id=dat(b, ten='Ảnh của B')['id'])[1]['de'] and 'Chữ nhỏ quá' in a.get('dv/ap/mot', id=dat(ten='Ảnh của A')['id'])[1]['de'])
    t.sql("UPDATE users SET role='pho_ql' WHERE id=?", B)
    a.post('dv/ap/bo', id=d2['id'])
    ok('bỏ đơn thì hạng mục cũng bỏ', ql.get('dv/hm/mot', id=h['id'])[0] == 404)
    ql.post('dv/ap/khuon', id=d['id'], bat=False)
    ql.post('dv/ap/bo', id=d['id'])
    ok('bỏ đơn đã Đạt: việc xong vẫn còn, thôi dẫn về đơn', t.sql('SELECT tt,ap_id,bo FROM dv_hm WHERE id=?', d['hm_id'])[0] == (3, None, 0), t.sql('SELECT tt,ap_id,bo FROM dv_hm WHERE id=?', d['hm_id']))
    d4 = dat(ten='Đơn đời trước')
    t.sql('DELETE FROM dv_hm WHERE id=?', d4['hm_id'])
    _lam(a, d4['luot_id'])
    ok('đơn có từ trước: chạy tiếp là tự có hạng mục đúng bước', [tuple(r) for r in t.sql('SELECT ten,tt FROM dv_hm WHERE ap_id=? AND bo=0', d4['id'])] == [('Ảnh: Đơn đời trước', 1)])
    n = t.sql('SELECT COUNT(*) FROM dv_hm')[0][0]
    ko('đơn sai thì không để lại hạng mục', a.post('dv/ap', loai='anh', ten='x', de='ngắn'), 400)
    ok('số hạng mục không đổi', t.sql('SELECT COUNT(*) FROM dv_hm')[0][0] == n)
    ok('Kế hoạch lọc loại Ấn phẩm đếm đúng', json.dumps(ql.get('dv/hm', nhom='Ấn phẩm')[1], ensure_ascii=False).count('"nhom": "Ấn phẩm"') >= 2)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
