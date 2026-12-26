"""Kho ảnh (/api/anh) và ảnh của sản phẩm."""
import struct
import tempfile
import zlib

from crm import kho_anh
from crm.core import Loi


def png(mau, dem=0):
    """Ảnh PNG 1x1 thật, màu khác nhau thì mã khác nhau. dem = số byte thêm vào sau cho nặng."""
    def khuc(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + khuc(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)) + khuc(b'IDAT', zlib.compress(b'\0' + bytes(mau))) + khuc(b'IEND', b'') + b'\0' * dem


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1

    def gui(d, m=ql, q=''):
        return m.goi('POST', '/api/anh' + q, raw=d)

    # ---------- Kho ảnh ----------
    a = [gui(png((i, 0, 0)))[1]['ma'] for i in range(10)]
    ok('mỗi ảnh một mã 24 ký tự, gửi trùng thì cùng mã', len(set(a)) == 10 and all(len(x) == 24 for x in a) and gui(png((0, 0, 0)))[1]['ma'] == a[0], a)
    st, d = ql.get('anh', ma=a[0])
    ok('đọc lại đúng ảnh', st == 200 and d == png((0, 0, 0)))
    ok('bản nhỏ gắn vào ảnh gốc', gui(png((9, 9, 9)), q='?nho=' + a[0])[1] == {'ma': a[0]} and ql.get('anh', ma=a[0], nho=1)[1] == png((9, 9, 9)) and ql.get('anh', ma=a[1], nho=1)[1] == png((1, 0, 0)))
    for ten, tep in (('SVG', b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'), ('SVG có khai báo XML', b'<?xml version="1.0"?><svg/>'), ('HTML', b'<html><script>1</script>'),
                     ('GIF', b'GIF89a' + b'\0' * 40), ('PDF', b'%PDF-1.7'), ('tệp chạy', b'MZ' + b'\0' * 60), ('RIFF không phải WebP', b'RIFF\0\0\0\0WAVE'), ('tệp rỗng', b'')):
        st, d = gui(tep)
        ok('từ chối ' + ten, st == 400, (st, d))
    st, d = gui(png((1, 2, 3), 2_000_001))
    ok('từ chối ảnh quá 2 MB', st in (400, 413), (st, d))
    ok('bản nhỏ của ảnh không có', gui(png((1, 1, 1)), q='?nho=' + 'f' * 24)[0] == 400 and gui(png((1, 1, 1)), q='?nho=../t.db')[0] == 400)
    ok('mã lạ thì không có ảnh', all(ql.get('anh', ma=m)[0] == 404 for m in ('', 'f' * 24, '../t.db', a[0] + '.nho', a[0].upper() + 'x', 'tt:' + a[0])))
    ok('chưa đăng nhập thì không xem, không gửi', t.la.get('anh', ma=a[0])[0] == 401 and gui(png((5, 5, 5)), t.la)[0] == 401)
    ok('sale gửi được ảnh khách', gui(png((6, 6, 6)), s1)[0] == 200)
    ql.post('nhan_vien/luu', name='gd', username='giamdoc', role='giam_doc', password=t.mk)
    gd = type(ql)(t.port)
    gd.post('login', username='giamdoc', password=t.mk)
    ok('người chỉ xem: xem được, không gửi được', gd.get('anh', ma=a[0])[0] == 200 and gui(png((7, 7, 7)), gd)[0] == 403)
    ok('sale tối đa 100 ảnh mới mỗi ngày, ảnh đã có không tính', [gui(png((200, i, 0)), s1)[0] for i in range(101)] == [200] * 99 + [429] * 2 and gui(png((200, 3, 0)), s1)[0] == 200)
    ok('quản lý sản phẩm tải hàng loạt 1.064 ảnh (133 mã, 8 ảnh)', all(gui(png((210, i % 256, i // 256)))[0] == 200 for i in range(1064)))
    kho = kho_anh.Kho(Loi)
    trong_, kho_anh.O_TRONG = kho_anh.O_TRONG, 1 << 62
    try:
        kho.ghi_anh(tempfile.mkdtemp(), png((1, 1, 1)), ai=1)
        day = ''
    except Loi as e:
        day = e.msg
    kho_anh.O_TRONG = trong_
    ok('ổ sắp đầy thì ngừng nhận ảnh', 'sắp đầy' in day, day)
    ok('thiếu header riêng thì chặn', ql.goi('POST', '/api/anh', raw=png((8, 8, 8)), dau={'X-CRM': '0'})[0] == 403)

    # ---------- Ảnh sản phẩm ----------
    def luu(**b):
        return ql.post('san_pham/luu', **b)

    def anh(ma='goi'):
        return next(s['anh'] for s in ql.get('san_pham')[1]['ds'] if s['ma'] == ma)

    ok('lưu ảnh, bỏ trùng, giữ thứ tự', luu(ma='goi', anh=[a[2], a[0], a[2], ''])[0] == 200 and anh() == [a[2], a[0]], anh())
    ok('màn bán hàng thấy ảnh', next(s['anh'] for s in s1.get('meta')[1]['san_pham'] if s['ma'] == 'goi') == [a[2], a[0]])
    for b in (dict(ten='Dầu gội mới'), dict(gia=330000), dict(dang_ban=False), dict(dang_ban=True), dict(ghi_chu='x')):
        ok(f'sửa {list(b)[0]}', luu(ma='goi', **b)[0] == 200)
    ql.post('san_pham/duyet', ds=[dict(ma='goi', gia=330000)])
    ql.post('san_pham/xep', ma='goi', vi_tri=2)
    ok('sửa mục khác không mất ảnh', anh() == [a[2], a[0]], anh())
    ok('ảnh sai bị từ chối', all(luu(ma='goi', anh=v)[0] == 400 for v in (['tt:' + a[0]], ['f' * 24], ['x'], ['../t.db'], [1], a[0], None, {'a': 1}, a[:9])) and anh() == [a[2], a[0]])
    ok('đúng 8 ảnh thì nhận', luu(ma='goi', anh=a[:8])[0] == 200 and anh() == a[:8])
    ok('thêm mã mới kèm ảnh', luu(moi=True, ma='co-anh', ten='Có ảnh', anh=[a[3]])[0] == 200 and anh('co-anh') == [a[3]])
    ok('sale không sửa ảnh sản phẩm', s1.post('san_pham/luu', ma='goi', anh=[])[0] == 403 and s1.post('san_pham/anh', ds=[dict(ma='goi', anh=[a[0]])])[0] == 403 and s1.get('san_pham/ma')[0] == 403)
    d = ql.get('san_pham', loc='thieu_anh')[1]
    ok('lọc mã chưa có ảnh', {'xa', 'xit'} <= {s['ma'] for s in d['ds']} and not {'goi', 'co-anh'} & {s['ma'] for s in d['ds']} and d['dem']['thieu_anh'] == d['tong'], d['dem'])

    # ---------- Hàng loạt ----------
    def loat(ds, **b):
        return ql.post('san_pham/anh', ds=ds, **b)

    st, d = loat([dict(ma='xa', anh=[a[0], a[1]]), dict(ma='xit', anh=[a[2]])])
    ok('gắn nhiều mã một lượt', st == 200 and d == dict(so_ma=2, so_anh=3, bo=0) and anh('xa') == [a[0], a[1]] and anh('xit') == [a[2]], d)
    ok('nối vào sau, trùng thì bỏ qua', loat([dict(ma='xa', anh=[a[1], a[4]])])[1]['so_anh'] == 1 and anh('xa') == [a[0], a[1], a[4]])
    d = loat([dict(ma='xa', anh=a[2:4] + a[5:10])])[1]
    ok('quá 8 ảnh thì chỉ nhận cho đủ và báo lại', d == dict(so_ma=1, so_anh=5, bo=2) and len(anh('xa')) == 8, d)
    ok('thay ảnh cũ', loat([dict(ma='xa', anh=[a[9]])], thay=True)[0] == 200 and anh('xa') == [a[9]])
    truoc = anh('xit')
    ok('một mã sai thì không lưu mã nào', loat([dict(ma='xit', anh=[a[5]]), dict(ma='khong-co', anh=[a[5]])])[0] == 404
       and loat([dict(ma='xit', anh=[a[5]]), dict(ma='xa', anh=['tt:' + a[5]])])[0] == 400 and anh('xit') == truoc)
    ok('dữ liệu gửi sai', all(ql.post('san_pham/anh', ds=v)[0] == 400 for v in ([], None, 'x', [1])) and loat([dict(ma='xa', anh=[a[1]])], thay='x')[0] == 400)
    ok('nhật ký có ghi', any(n['viec'] == 'Thêm ảnh sản phẩm' for n in ql.get('nhat_ky')[1]['ds']))
