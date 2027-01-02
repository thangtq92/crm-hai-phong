"""Lần đầu nối POS Cake của dự án đang có dữ liệu mẫu và sản phẩm khai sẵn: không trộn mẫu với khách thật, giá theo POS Cake đúng lúc."""
from kiem.pancake import G, KHOA, Gia, du_an_thu, mo_may


def kiem(t):
    ok, ql = t.ok, t.ql
    if not t.kb.get('san_pham'):
        return
    sp, tao_duoc = t.kb['san_pham'][0], ql.get('mau/co')[1]['tao_duoc']
    khai = (t.kb.get('ket_noi') or {}).get('pancake') or {}
    gia, ma, cu = Gia(), sp['ma'], sp['gia']
    gia.bien_the = [{'id': 'v1', 'product_id': 'p1', 'display_id': ma, 'retail_price': cu - 21000, 'fields': [], 'product': {'name': sp['ten'], 'display_id': ma}}]
    mo_may(t, gia.goc, du_an_thu(t))
    ql.post(G + '/khoa', khoa=KHOA)

    if tao_duoc:
        t.sql('UPDATE san_pham SET gia_duyet=1')  # bộ mẫu lên đơn theo giá đã duyệt
        ok('tạo được mẫu khi chưa nối', ql.post('mau/tao')[0] == 200)
        so = ql.get(G)[1]['so_mau']
        st, d = ql.post(G + '/bat', shop='77', ngay=30)
        ok('còn khách mẫu thì không bật được, nói rõ phải làm gì', so > 0 and st == 400 and 'Xóa dữ liệu mẫu' in d['loi'] and not ql.get(G)[1]['bat'], (so, st, d))
        ok('chưa bật thì không đọc gì về', t.sql('SELECT COUNT(*) FROM nguon_chay')[0][0] == 0)
        ok('xóa mẫu xong thì hết nhắc', ql.post('mau/xoa')[0] == 200 and ql.get(G)[1]['so_mau'] == 0)

    from kiem.pancake import cho_luot
    t.sql('UPDATE san_pham SET gia_duyet=0')
    ok('bật được khi hết mẫu', ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    cho_luot(t, 0)
    r = t.sql('SELECT gia,gia_duyet,ten FROM san_pham WHERE ma=?', ma)[0]
    ok('giá chưa duyệt lấy theo POS Cake, tên giữ của dự án', tuple(r) == (cu - 21000, 1, sp['ten']), tuple(r))

    def lay():
        n = t.sql('SELECT MAX(id) FROM nguon_chay')[0][0]
        ql.post(G + '/ngay', ca_kho=True)
        cho_luot(t, n)
        return tuple(t.sql('SELECT gia,gia_duyet FROM san_pham WHERE ma=?', ma)[0])
    gia.bien_the[0]['retail_price'] = cu - 11000
    ok('POS Cake đổi giá thì CRM theo', lay() == (cu - 11000, 1))
    ql.post('san_pham/luu', ma=ma, gia=cu + 5000, duyet=True)
    gia.bien_the[0]['retail_price'] = cu - 9000
    ok('quản lý đã đặt giá khác thì giữ', lay() == (cu + 5000, 1))
    ql.post('san_pham/luu', ma=ma, gia=cu + 9000)
    cho = lambda: t.sql('SELECT gia_cho FROM san_pham WHERE ma=?', ma)[0][0]  # noqa: E731
    ok('giá đang chờ duyệt còn nguyên sau lượt lấy của POS Cake, giá bán vẫn là giá cũ', lay() == (cu + 5000, 1) and cho() == cu + 9000)
    if tao_duoc:
        ok('đang nối thì không tạo mẫu', ql.get('mau/co')[1]['tao_duoc'] is False and ql.post('mau/tao')[0] == 404)
    if not khai.get('giu_don_cu'):
        ok('đang nối vẫn mở được mọi màn chung', all(ql.get(p)[0] == 200 for p in ('meta', 'khach', 'don', 'bao_cao')))
