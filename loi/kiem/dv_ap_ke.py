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
    ok('không gửi duyệt, duyệt tay ở Kế hoạch', h['nut'] == ['sua', 'bo'], h['nut'])
    ko('gửi thẳng lệnh cũng bị chặn', ql.post('dv/hm/buoc', id=h['id'], viec='gui', nd='xong rồi'), 409)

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
    r = ql.post('dv/hm', id=h['id'], ten=h['ten'], gd_id=h['gd_id'], lam_id=A, han=ng(8), khach_duyet=False, ly_do_han='Khách đổi lịch')
    o = ql.get('dv/ap/mot', id=d2['id'])[1]['don']
    ok('sửa ở Kế hoạch thì đơn đổi theo', r[0] == 200 and (o['phu_id'], o['han']) == (A, ng(8)), (r, o))
    a.post('dv/ap/bo', id=d2['id'])
    ok('bỏ đơn thì hạng mục cũng bỏ', ql.get('dv/hm/mot', id=h['id'])[0] == 404)
    n = t.sql('SELECT COUNT(*) FROM dv_hm')[0][0]
    ko('đơn sai thì không để lại hạng mục', a.post('dv/ap', loai='anh', ten='x', de='ngắn'), 400)
    ok('số hạng mục không đổi', t.sql('SELECT COUNT(*) FROM dv_hm')[0][0] == n)
    ok('Kế hoạch lọc loại Ấn phẩm đếm đúng', json.dumps(ql.get('dv/hm', nhom='Ấn phẩm')[1], ensure_ascii=False).count('"nhom": "Ấn phẩm"') >= 2)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
