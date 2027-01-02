"""Lưới an toàn: các đường của Phòng Media, Kho tri thức, kênh và chi quảng cáo mà nhóm khác chưa gọi tới.

Phòng Media: POST /api/media/bai/giao, /api/media/bai/nhan_ban, /api/media/kb/bo, /api/media/kb/mo_lai. Chạy cho cả bán lẻ và Dịch vụ.
Marketing (bán lẻ): POST /api/mkt/kenh/xoa, GET /api/mkt/camp/khung, GET /api/mkt/chi/ngay.
Kho tri thức (Dịch vụ): POST /api/dv/tri/bo và mã sai ở /api/dv/tri/bh/mot, duyet, tra, giao, tra-loi, bo. Đường đi đúng của bài học ở dv_bai_hoc.py.
Mã sai ở GET /api/media/don/ma, POST /api/media/don/ma, /api/media/don/ma/bo; đường đi đúng ở media_don.py."""
import json

from crm import quyen
from kiem.dich_vu import ng
from kiem.media import LINK, NGUON

DE = dict(san_pham='Gói thử', muc_tieu='tin_nhan', khach='Người 30 tuổi', noi_dau='Làm mãi chưa xong', thong_diep='Làm gọn trong một buổi', bang_chung='Hình quay thật', kenh='tiktok', giay=30, tran_chi=0)
MA_SAI = (('không có', 999999, 404), ('là chữ', 'abc', 400), ('kiểu lạ', {'a': 1}, 400), ('số âm', -1, 400), ('trống', None, 404))


def _ko(t):
    """Hàm kiểm một lời gọi phải bị từ chối: đúng mã, có câu báo, không lộ lỗi hệ thống."""
    def ko(ten, kq, ma):
        t.ok(ten, kq[0] == ma and isinstance(kq[1], dict) and kq[1].get('loi') and 'Traceback' not in str(kq[1]), kq)
    return ko


def _nguoi(t, ten, *q):
    """Người mới với một vai trò riêng đúng các quyền q. Trả (máy, mã người)."""
    r = t.ql.post('vai_tro/luu', ten=f'Vai {ten}', mo_ta='', quyen=list(q))
    st, d = t.ql.post('nhan_vien/luu', name=ten, username=ten, role=r[1].get('id'), active=True, password=t.mk)
    m = type(t.ql)(t.port)
    t.ok(f'tạo được người {ten}', st == 200 and m.post('login', username=ten, password=t.mk)[0] == 200, (r, d))
    return m, d.get('id')


def _dung_kb(t, m, v):
    """Thêm một kịch bản sạch lỗi cho video v bằng người m. Trả mã kịch bản."""
    k = m.post('media/kb/tao', id=v, kieu='khung')[1]['id']
    c = json.loads(t.sql('SELECT canh FROM md_kb WHERE id=?', k)[0][0])
    canh = [{**x, 'loi': 'Xem thử nhé.', 'hinh': 'Quay cận', 'chu': 'Xem thử'} for x in c]
    canh[0].update(loi='Bạn làm mãi chưa xong phải không?', chu='Làm mãi chưa xong?')
    canh[-1].update(loi='Nhắn tin để được tư vấn.', chu='Nhắn tin ngay')
    r = m.post('media/kb/luu', id=k, canh=canh)
    t.ok('kịch bản thử lưu được, đạt', r[0] == 200 and r[1]['dat'], r)
    return k


def _tu_duyet(t):
    """Người làm video có quyền duyệt cũng không tự duyệt video của mình; cùng điều kiện với kịch bản."""
    ok, ql, ko = t.ok, t.ql, _ko(t)
    q = ('phong-media', 'media_ghi', 'media_duyet', 'ghi')
    (c, idc), (d, idd) = _nguoi(t, 'vua-lam-vua-duyet', *q), _nguoi(t, 'duyet-khac', *q)

    def video(so, m=c):
        v = m.post('media/bai', ten=f'Video tự duyệt {so}', han=ng(20), dang='review', nguyen_lieu=['canh_that'], **DE)[1]['id']
        kb = _dung_kb(t, m, v)
        m.post('media/kb/gui', id=v)
        return v, kb

    def kq(m, v):
        x = m.get('media/bai', id=v)[1]
        return x['kq'][0]['id'], x['bai']['buoc'], x.get('duyet_kq')
    v, kb = video(1)
    ko('kịch bản: người viết không tự duyệt', c.post('media/kb/duyet', id=kb, dong_y=True), 403)
    ok('người khác duyệt kịch bản', d.post('media/kb/duyet', id=kb, dong_y=True)[0] == 200)
    c.post('media/kq', id=v, link=LINK.format('tuduyet1'))
    k = kq(c, v)[0]
    r = c.post('media/kq/duyet', id=k, nguon=NGUON)
    ko('video: người làm không tự duyệt, dù có quyền duyệt', r, 403)
    ok('video còn chờ duyệt, màn biết ai bấm được', kq(c, v)[1:] == (4, False) and kq(d, v)[1:] == (4, True), (kq(c, v), kq(d, v)))
    ok('người khác duyệt được', d.post('media/kq/duyet', id=k, nguon=NGUON)[0] == 200 and kq(d, v)[1] == 5)
    # Không còn ai khác duyệt được, và Quản lý dự án: xử lý như kịch bản
    v, kb = video(2)
    d.post('media/kb/duyet', id=kb, dong_y=True)
    c.post('media/kq', id=v, link=LINK.format('tuduyet2'))
    giu = [i for i, in t.sql('SELECT id FROM users WHERE active=1 AND id<>?', idc)]
    t.sql(f"UPDATE users SET active=0 WHERE id IN({','.join(map(str, giu))})")
    r = c.post('media/kq/duyet', id=kq(c, v)[0], nguon=NGUON), kq(c, v)
    t.sql(f"UPDATE users SET active=1 WHERE id IN({','.join(map(str, giu))})")
    ok('chỉ còn một người duyệt được thì họ tự duyệt, như kịch bản', r[0][0] == 200 and r[1][1] == 5, r)
    v, kb = video(3, ql)
    ql.post('media/kb/duyet', id=kb, dong_y=True)
    ql.post('media/kq', id=v, link=LINK.format('tuduyet3'))
    ok('Quản lý dự án tự duyệt được, như kịch bản', kq(ql, v)[2] is True and ql.post('media/kq/duyet', id=kq(ql, v)[0], nguon=NGUON)[0] == 200)
    # Người tạo video, người đang giữ cũng là người làm, dù link do người khác dán
    e, ide = _nguoi(t, 'chi-lam', 'phong-media', 'media_ghi', 'xem_het', 'ghi')
    v = e.post('media/bai', ten='Video c giữ', han=ng(20), dang='review', nguyen_lieu=['canh_that'], **DE)[1]['id']
    t.sql('UPDATE md_bai SET boi=?,giu_id=? WHERE id=?', ide, idc, v)
    kb = _dung_kb(t, e, v)
    e.post('media/kb/gui', id=v)
    ko('kịch bản: người đang giữ không tự duyệt', c.post('media/kb/duyet', id=kb, dong_y=True), 403)
    ok('kịch bản: màn biết ai bị chặn', (c.get('media/bai', id=v)[1].get('khoa_kb'), d.get('media/bai', id=v)[1].get('khoa_kb')) == ([kb], []), c.get('media/bai', id=v)[1].get('khoa_kb'))
    ok('kịch bản: người ngoài việc duyệt được', d.post('media/kb/duyet', id=kb, dong_y=True)[0] == 200)
    r = e.post('media/kq', id=v, link=LINK.format('tuduyet4'))
    ok('người khác dán link video', r[0] == 200, r)
    k = kq(d, v)[0]
    ko('video: người đang giữ không tự duyệt', c.post('media/kq/duyet', id=k, nguon=NGUON), 403)
    t.sql('UPDATE md_bai SET boi=?,giu_id=? WHERE id=?', idc, ide, v)
    ko('video: người tạo không tự duyệt', c.post('media/kq/duyet', id=k, nguon=NGUON), 403)
    ok('màn cũng ẩn nút với người tạo', kq(c, v)[2] is False and kq(d, v)[2] is True)
    # Chỉ đếm người duyệt thật: tài khoản mẫu, tài khoản khóa không duyệt thay được
    giu = [i for i, in t.sql('SELECT id FROM users WHERE active=1 AND id NOT IN(?,?)', idc, idd)]
    t.sql(f"UPDATE users SET active=0 WHERE id IN({','.join(map(str, giu))})")
    t.sql('UPDATE users SET mau=1 WHERE id=?', idd)
    r = kq(c, v)[2]
    t.sql('UPDATE users SET mau=0 WHERE id=?', idd)
    hai = kq(c, v)[2]
    # Hai người duyệt đều là người làm: người không dán link duyệt được, không ai bị kẹt
    t.sql('UPDATE md_bai SET giu_id=? WHERE id=?', idd, v)
    t.sql('UPDATE md_kq SET boi=? WHERE id=?', idc, k)
    ket = kq(c, v)[2], kq(d, v)[2]
    t.sql(f"UPDATE users SET active=1 WHERE id IN({','.join(map(str, giu))})")
    ok('người duyệt còn lại là tài khoản mẫu thì coi như không có ai khác', (r, hai) == (True, False), (r, hai))
    ok('hai người duyệt cùng làm video: đúng một người duyệt được', ket == (False, True), ket)


def _bai(t, a, ida, b, idb, xem):
    """Giao người giữ, nhân bản. a tạo video, b cùng quyền, xem chỉ được mở màn."""
    ok, ql, ko = t.ok, t.ql, _ko(t)
    la = 404 if t.kb.get('loai') == 'dich_vu' else 403  # Dịch vụ: video không phải của mình thì coi như không có
    mau = a.post('media/mau', loai='kich_ban', cua='tham_khao', ten='Mẫu thử', loi='Câu một.\nCâu hai.')[1]['id']
    v = a.post('media/bai', ten='Video gốc', han=ng(20), mau=[mau], dang='review', nguyen_lieu=['canh_that'], **DE)[1]['id']
    t.sql("INSERT INTO md_ngu_canh(bai_id,nguon,ma,ten,nd,luc) VALUES(?,'thu','m1','Điều đã chốt','Nội dung chốt',?)", v, ng(0))
    chi_tiet = lambda i=v, m=ql: m.get('media/bai', id=i)[1]
    giu = lambda: chi_tiet()['bai']['giu_id']
    ok('người tạo đang giữ video', giu() == ida, giu())

    # ---------- Giao người giữ ----------
    ko('người không giữ thì không tự nhận được video', b.post('media/bai/giao', id=v, giu_id=idb), la)
    ko('chỉ được xem thì không giao được', xem.post('media/bai/giao', id=v, giu_id=idb), 403)
    ko('chưa đăng nhập thì không giao được', t.la.post('media/bai/giao', id=v, giu_id=idb), 401)
    for ten, i in (('không có', 999999), ('là chữ', 'abc'), ('số âm', -1)):
        ko(f'mã người giữ {ten} bị chặn', a.post('media/bai/giao', id=v, giu_id=i), 400)
    for ten, i, ma in MA_SAI:
        ko(f'giao video mà mã {ten}', a.post('media/bai/giao', id=i, giu_id=idb), ma)
    t.sql('UPDATE users SET active=0 WHERE id=?', idb)
    ko('không giao mới cho người đã nghỉ', a.post('media/bai/giao', id=v, giu_id=idb), 400)
    t.sql('UPDATE users SET active=1 WHERE id=?', idb)
    ok('bị chặn thì người giữ không đổi', giu() == ida, giu())
    ko('trước khi được giao thì chưa sửa được', b.post('media/bai', id=v, ten='Đổi'), la)
    n = len(chi_tiet()['nk'])
    ok('giao được', a.post('media/bai/giao', id=v, giu_id=idb)[0] == 200 and giu() == idb, giu())
    nk = chi_tiet()['nk']
    ok('lịch sử ghi ai giao, giao cho ai', len(nk) == n + 1 and nk[0]['user_id'] == ida and nk[0]['viec'] == 'Giao người giữ' and nk[0]['nd'] == 'nguoi-b', nk[:1])
    ok('người nhận sửa được, tên khác giữ nguyên', b.post('media/bai', id=v, khach='Người 40 tuổi')[0] == 200 and (chi_tiet()['bai']['khach'], chi_tiet()['bai']['ten']) == ('Người 40 tuổi', 'Video gốc'))
    loc = lambda i: [c['id'] for cot in ql.get('media/bang', nguoi=i)[1]['cot'] for c in cot['ds']]
    ok('bảng lọc theo người giữ mới', v in loc(idb) and v not in loc(ida), (loc(ida), loc(idb)))
    ok('bỏ trống là chưa giao ai', a.post('media/bai/giao', id=v, giu_id='')[0] == 200 and giu() is None, giu())
    ok('người duyệt giao được video của người khác', ql.post('media/bai/giao', id=v, giu_id=idb)[0] == 200 and giu() == idb)

    # ---------- Nhân bản ----------
    _dung_kb(t, a, v)
    goc = chi_tiet()
    dem = lambda: t.sql('SELECT COUNT(*) FROM md_bai')[0][0]
    so = dem()
    ko('chỉ được xem thì không nhân bản được', xem.post('media/bai/nhan_ban', id=v), 403)
    for ten, i, ma in MA_SAI:
        ko(f'nhân bản mà mã {ten}', a.post('media/bai/nhan_ban', id=i), ma)
    ok('bị chặn thì không ra video nào', dem() == so)
    st, r = b.post('media/bai/nhan_ban', id=v)
    ok('nhân bản ra một video mới', st == 200 and r['id'] != v and dem() == so + 1, r)
    m = chi_tiet(r['id'])
    CHEP = ('san_pham', 'muc_tieu', 'khach', 'noi_dau', 'thong_diep', 'bang_chung', 'kenh', 'kho', 'giay', 'so_ban', 'tran_chi', 'nguyen_lieu', 'nganh', 'dang', 'skill')
    lech = {k: (goc['bai'][k], m['bai'][k]) for k in CHEP if goc['bai'][k] != m['bai'][k]}
    ok('đề bài chép đủ, tên ghi rõ bản mới', not lech and m['bai']['ten'] == 'Video gốc (bản mới)' and m['bai']['khach'] == 'Người 40 tuổi', (lech, m['bai']['ten']))
    ok('mẫu tham chiếu, ngữ cảnh đi theo', [x['id'] for x in m['mau']] == [mau] and [(x['ten'], x['nd']) for x in m['ngu_canh']] == [('Điều đã chốt', 'Nội dung chốt')], (m['mau'], m['ngu_canh']))
    ok('làm lại từ bước đề bài, chưa có kịch bản, hạn đăng, thuộc người nhân bản', goc['bai']['buoc'] == 1 and m['bai']['buoc'] == 0 and not m['kb'] and not m['ke'] and m['bai']['han'] == '' and (m['bai']['boi'], m['bai']['giu_id']) == (idb, idb), m['bai'])
    ok('video gốc không đổi', chi_tiet()['bai'] == goc['bai'] and len(chi_tiet()['kb']) == 1)
    t.sql('UPDATE md_bai SET bo=1 WHERE id=?', r['id'])
    ko('video đã bỏ thì không nhân bản', a.post('media/bai/nhan_ban', id=r['id']), 404)


def _kich_ban(t, a, b, xem):
    """Xóa kịch bản đang viết, mở lại kịch bản đang chờ duyệt và đã duyệt."""
    ok, ql, ko = t.ok, t.ql, _ko(t)
    la = 404 if t.kb.get('loai') == 'dich_vu' else 403
    v = a.post('media/bai', ten='Video kịch bản', dang='review', nguyen_lieu=['canh_that'], **DE)[1]['id']
    k1 = _dung_kb(t, a, v)
    k2 = a.post('media/kb/tao', id=v, kieu='chep', tu=k1)[1]['id']
    x = lambda: a.get('media/bai', id=v)[1]
    ban = lambda: [(k['id'], k['ban'], k['tt']) for k in x()['kb']]
    ok('có hai bản để thử', [r[1:] for r in ban()] == [('A', 0), ('B', 0)], ban())

    # ---------- Xóa ----------
    ko('người khác không xóa được kịch bản', b.post('media/kb/bo', id=k2), la)
    ko('chỉ được xem thì không xóa được kịch bản', xem.post('media/kb/bo', id=k2), 403)
    for ten, i, ma in MA_SAI:
        ko(f'xóa kịch bản mà mã {ten}', a.post('media/kb/bo', id=i), ma)
    ok('bị chặn thì còn đủ hai bản', len(ban()) == 2)
    ok('xóa đúng một bản, bản kia còn', a.post('media/kb/bo', id=k2)[0] == 200 and ban() == [(k1, 'A', 0)] and x()['nk'][0]['viec'] == 'Xóa kịch bản B', (ban(), x()['nk'][:1]))
    k3 = a.post('media/kb/tao', id=v, kieu='chep', tu=k1)[1]['id']
    ok('thêm lại thì dùng lại chữ cái trống', [r[1] for r in ban()] == ['A', 'B'])
    a.post('media/kb/bo', id=k3)

    # ---------- Mở lại lúc chờ duyệt ----------
    ko('đang viết thì không có gì để mở lại', a.post('media/kb/mo_lai', id=v), 409)
    r = a.post('media/kb/gui', id=v)
    ok('gửi duyệt', r[0] == 200 and x()['bai']['buoc'] == 2 and ban() == [(k1, 'A', 1)], r)
    ko('người khác không mở lại được', b.post('media/kb/mo_lai', id=v), la)
    ko('chỉ được xem thì không mở lại được', xem.post('media/kb/mo_lai', id=v), 403)
    for ten, i, ma in MA_SAI:
        ko(f'mở lại kịch bản mà mã {ten}', a.post('media/kb/mo_lai', id=i), ma)
    ko('kịch bản cuối cùng đang chờ duyệt không xóa được, kẻo video kẹt ở cột chờ duyệt', a.post('media/kb/bo', id=k1), 409)
    ok('bị chặn thì vẫn chờ duyệt', x()['bai']['buoc'] == 2 and ban() == [(k1, 'A', 1)])
    ok('chưa duyệt thì người viết tự rút về được', a.post('media/kb/mo_lai', id=v)[0] == 200 and x()['bai']['buoc'] == 1 and ban() == [(k1, 'A', 0)], ban())

    # ---------- Mở lại sau khi duyệt ----------
    a.post('media/kb/gui', id=v)
    r = ql.post('media/kb/duyet', id=k1, dong_y=True)
    ok('duyệt', r[0] == 200 and x()['bai']['buoc'] == 3 and x()['kb'][0]['duyet_boi'], r)
    ko('kịch bản đã duyệt không xóa được', a.post('media/kb/bo', id=k1), 409)
    ko('người duyệt cũng không xóa kịch bản đã duyệt', ql.post('media/kb/bo', id=k1), 409)
    ko('đã duyệt thì người viết không tự mở lại', a.post('media/kb/mo_lai', id=v), 403)
    lenh = a.post('media/lenh', id=v)[1]
    ok('có lệnh đang làm', lenh.get('tt') == 'dang_lam', lenh)
    ko('đang có người làm thì chưa mở lại được', ql.post('media/kb/mo_lai', id=v), 409)
    ok('bị chặn thì kịch bản vẫn là đã duyệt', x()['bai']['buoc'] == 3 and ban() == [(k1, 'A', 2)])
    t.sql("UPDATE md_lenh SET tt='cho_tram' WHERE id=?", lenh['id'])
    r = ql.post('media/kb/mo_lai', id=v)
    d = x()
    ok('người duyệt mở lại: về bước viết, bỏ dấu duyệt', r[0] == 200 and d['bai']['buoc'] == 1 and (d['kb'][0]['tt'], d['kb'][0]['duyet_boi'], d['kb'][0]['duyet_luc']) == (0, None, ''), (r, d['kb'][0]['tt']))
    ok('lệnh còn chờ thì hủy theo', [y['tt'] for y in d['lenh']] == ['huy'], d['lenh'])
    ok('mở lại rồi thì sửa đề bài, gửi duyệt lại được', a.post('media/bai', id=v, thong_diep='Làm gọn trong một buổi sáng')[0] == 200 and a.post('media/kb/gui', id=v)[0] == 200 and x()['bai']['buoc'] == 2)


def _kenh(t, mkt):
    ok, ql, ko = t.ok, t.ql, _ko(t)
    k1, k2 = (ql.post('mkt/kenh/luu', ten=f'Kênh lưới {i}', nen='youtube', chi_tieu=1)[1]['id'] for i in (1, 2))
    co = lambda: {k['id'] for k in ql.get('mkt/kenh')[1]['ds']} & {k1, k2}
    ql.post('mkt/theo_doi/luu', ngay=ng(0), ds=[dict(kenh_id=k, so=s) for k, s in ((k1, 100), (k2, 200))])
    so = lambda: sorted(t.sql('SELECT kenh_id,so FROM mkt_theo_doi WHERE kenh_id IN(?,?)', k1, k2))
    ok('hai kênh có số theo dõi', co() == {k1, k2} and so() == [(k1, 100), (k2, 200)], so())
    r = mkt.post('mkt/bai/luu', chu_de='Bài giữ kênh', dang=[dict(kenh_id=k2, caption='Chữ thử', hen='')])
    ok('có bài ở kênh hai', r[0] == 200, r)
    ko('người làm nội dung không xóa được kênh', mkt.post('mkt/kenh/xoa', id=k1), 403)
    ko('nhân viên sale không xóa được kênh', t.s1.post('mkt/kenh/xoa', id=k1), 403)
    ko('chưa đăng nhập không xóa được kênh', t.la.post('mkt/kenh/xoa', id=k1), 401)
    ko('kênh đã có bài thì giữ lại', ql.post('mkt/kenh/xoa', id=k2), 400)
    ko('mã kênh là chữ', ql.post('mkt/kenh/xoa', id='abc'), 400)
    ko('mã kênh kiểu lạ', ql.post('mkt/kenh/xoa', id=[k1]), 400)
    ko('kênh không có thì báo, không nói đã xóa', ql.post('mkt/kenh/xoa', id=10**9), 404)
    nk = lambda: t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Xóa kênh'")[0][0]
    nk0 = nk()
    ok('bị chặn thì kênh và số còn nguyên', co() == {k1, k2} and len(so()) == 2)
    ok('xóa kênh trống, số theo dõi đi theo, kênh khác còn', ql.post('mkt/kenh/xoa', id=k1)[0] == 200 and co() == {k2} and so() == [(k2, 200)], (co(), so()))
    ok('xóa kênh có ghi nhật ký, chỉ ghi lần xóa thật', nk() == nk0 + 1, (nk0, nk()))


def _quang_cao(t, mkt):
    ok, ql, ko = t.ok, t.ql, _ko(t)
    if quyen.CO_ADS_RIENG:  # dự án có nhóm Quảng cáo riêng thì không ai mở được màn chung
        for p in ('mkt/camp/khung', 'mkt/chi/ngay'):
            ko(f'dự án có quảng cáo riêng: {p} đóng', ql.get(p), 403)
        return
    for p in ('mkt/camp/khung', 'mkt/chi/ngay'):
        ko(f'nhân viên sale không mở được {p}', t.s1.get(p), 403)
        ko(f'chưa đăng nhập không mở được {p}', t.la.get(p), 401)

    # ---------- Khung biểu mẫu ----------
    ql.post('mkt/kenh/luu', ten='Trang Lưới', nen='facebook')
    camp = lambda ten, **o: ql.post('mkt/camp/luu', ten=ten, nen='facebook', o=o)[1]['id']
    c1 = camp('Camp một', tai_khoan='TK cũ', page='Trang gõ tay', tuoi='25 đến 45')
    c2, c3 = camp('Camp hai', tai_khoan='TK mới'), camp('Camp ba', tai_khoan='TK cũ')
    st, d = mkt.get('mkt/camp/khung')
    ok('khung có đủ phần màn hình dùng', st == 200 and {'o', 'tt', 'muc_tieu', 'can_pixel', 'nen', 'goi', 'soi'} <= set(d), d)
    o = {x['khoa']: x for x in d['o']}
    ok('từng ô có tên, phòng lo, mức bắt buộc', (o['san_pham']['ten'], o['san_pham']['phong'], o['san_pham']['bat'], o['pixel']['bat'], o['ghi_chu']['bat']) == ('Sản phẩm', 'Quản lý', True, 'web', False), o)
    ok('mục tiêu cần pixel nằm trong danh sách mục tiêu', d['can_pixel'] and set(d['can_pixel']) < set(d['muc_tieu']) and 'facebook' in d['nen'], d['can_pixel'])
    g = d['goi']
    ok('gợi ý lấy từ camp trước, mới nhất đứng đầu, không lặp', g['tai_khoan'] == ['TK cũ', 'TK mới'] and g['tuoi'] == ['25 đến 45'], g)
    ok('gợi ý trang gồm kênh đang có và trang gõ tay', {'Trang Lưới', 'Trang gõ tay'} <= set(g['page']) and g['page'][-1] == 'Trang gõ tay', g['page'])

    # ---------- Bảng nhập chi một ngày ----------
    ngay = lambda m=ql, **q: m.get('mkt/chi/ngay', **q)[1]
    dong = lambda m=ql, **q: {r['id']: (r['chi'], r['da_co']) for r in ngay(m, **q)['ds']}
    t.sql("UPDATE mkt_camp SET trang_thai='Đang chạy' WHERE id IN(?,?)", c1, c2)
    d = ngay()
    ok('bỏ trống ngày là hôm nay, chỉ hiện camp đang chạy', d['ngay'] == ng(0) and [r['id'] for r in d['ds']] == [c2, c1] and all(r['chi'] is None for r in d['ds']), d)
    ok('dòng có đủ phần màn hình dùng', {'id', 'ma', 'ten', 'nen', 'trang_thai', 'chi', 'nguon', 'da_co'} <= set(d['ds'][0]), d['ds'][0])
    ql.post('mkt/chi/luu', ngay=ng(-1), ds=[dict(camp_id=c1, chi=500000), dict(camp_id=c3, chi=30000)])
    mkt.post('mkt/chi/luu', ngay=ng(-1), ds=[dict(camp_id=c2, chi=70000)])
    ok('người xem được tiền thấy đủ số ngày đó, kể cả camp đã dừng', dong(ngay=ng(-1)) == {c1: (500000, False), c2: (70000, False), c3: (30000, False)}, dong(ngay=ng(-1)))
    ok('người không xem được tiền chỉ thấy số mình nhập, camp khác chỉ báo đã có', dong(mkt, ngay=ng(-1)) == {c1: (None, True), c2: (70000, False), c3: (None, True)}, dong(mkt, ngay=ng(-1)))
    ok('số của ngày khác không lẫn sang', dong(ngay=ng(-2)) == {c1: (None, False), c2: (None, False)}, dong(ngay=ng(-2)))
    for n in ('abc', '2026-02-30', "1' OR 1=1"):
        ko(f'ngày sai bị chặn: {n}', ql.get('mkt/chi/ngay', ngay=n), 400)


def _don(t):
    """Mã sai ở phần đơn từ video. Chỉ dự án có nối POS Cake mới có đường này."""
    ko, dem = _ko(t), lambda: t.sql('SELECT COUNT(*) FROM md_ma_qc')[0][0]
    if t.ql.get('media/don/video')[0] == 404:
        return t.ok('dự án không nối POS Cake thì không có phần đơn từ video', 'pancake' not in t.kb.get('ket_noi', {}))
    truoc = dem()
    for ten, i, ma in MA_SAI:
        ko(f'gắn mã quảng cáo mà mã video {ten}', t.ql.post('media/don/ma', id=i, loai='qc', ma='1200000111'), ma)
        ko(f'đọc mã của video mà mã {ten}', t.ql.get('media/don/ma', **({} if i is None else {'id': i})), ma)
    ko('gỡ mà không ghi mã', t.ql.post('media/don/ma/bo'), 404)
    ko('ngày sai ở mã chưa gắn', t.ql.get('media/don/chua', tu='abc'), 400)
    t.ok('mã sai thì không ghi gì', dem() == truoc)


def _tri_thuc(t):
    ok, ql, a, ko = t.ok, t.ql, t.s1, _ko(t)
    P = 'dv/tri/bh'
    i = a.post(P, xay_ra='Gửi nhầm bản cũ', anh_huong='Khách phải hỏi lại', de_lot='Không ghi số bản', doi_gi='Ghi số bản vào tên tệp')[1]['id']
    bh = lambda: t.sql('SELECT tt,bo,doi,doi_id,tra,updated FROM dv_bh ORDER BY id')
    truoc = bh()
    for ten, m, ma in MA_SAI:
        ko(f'mở bài học mà mã {ten}', a.get(P + '/mot', **({} if m is None else {'id': m})), ma)
        for v, k in (('duyet', dict(doi_id=t.id2)), ('tra', dict(nd='Ghi rõ hơn')), ('giao', dict(doi_id=t.id2)), ('tra-loi', dict(doi=True, nd='Đã đổi xong')), ('bo', {})):
            ko(f'{v} bài học mà mã {ten}', ql.post(f'{P}/{v}', id=m, **k), ma)
    ko('chưa duyệt thì chưa có việc để giao', ql.post(P + '/giao', id=i, doi_id=t.id2), 403)
    ok('mã sai thì không bài nào đổi', bh() == truoc, bh())
    d = a.get(P + '/mot', id=i)[1]
    ok('mở bài học có đủ phần màn hình dùng', {'id', 'ten', 'xay_ra', 'anh_huong', 'de_lot', 'doi_gi', 'tt', 'nut', 'hoi_ngay', 'updated', 'lich_su', 'tra'} <= set(d) and d['nut'] == ['sua', 'bo'], d)

    x, y = (ql.post('dv/tri', loai='cam', ten=c)[1]['id'] for c in ('rẻ vô địch', 'bền trọn đời'))
    cam = lambda: {r['id'] for r in a.get('dv/tri', loai='cam')[1]['ds']} & {x, y}
    ko('nhân viên không bỏ được mục kho', a.post('dv/tri/bo', id=x), 403)
    for ten, m, ma in MA_SAI:
        ko(f'bỏ mục kho mà mã {ten}', ql.post('dv/tri/bo', id=m), ma)
    ok('bị chặn thì kho còn nguyên', cam() == {x, y})
    ok('bỏ câu cấm thì rời kho và thôi soi', ql.post('dv/tri/bo', id=x)[0] == 200 and cam() == {y} and a.post('dv/tri/soi', nd='Hàng rẻ vô địch, bền trọn đời')[1]['thay'] == ['bền trọn đời'])
    ko('bỏ lần hai thì báo không có', ql.post('dv/tri/bo', id=x), 404)


def kiem(t):
    (a, ida), (b, idb), (xem, _) = (_nguoi(t, n, 'phong-media', *q) for n, q in (('nguoi-a', ('media_ghi', 'ghi')), ('nguoi-b', ('media_ghi', 'ghi')), ('nguoi-xem', ())))
    _bai(t, a, ida, b, idb, xem)
    _kich_ban(t, a, b, xem)
    if t.kb.get('loai') == 'dich_vu':
        return _tri_thuc(t)
    _tu_duyet(t)
    mkt, _ = _nguoi(t, 'nguoi-mkt', 'dashboard', *(q for q in ('mkt-noi-dung', 'mkt-quang-cao', 'ghi') if q in quyen.TEN))
    _kenh(t, mkt)
    _quang_cao(t, mkt)
    _don(t)


kiem.dich_vu = True
