"""Bộ nhận diện của dự án: tương phản mọi bộ, đọc màu PDF và mã dán vào, quyền, dữ liệu sai, áp dụng ra trang, quay về mặc định."""
import io
import json
import os
import re
import sqlite3
import struct
import time
import zlib

from crm import core, kho_anh, nd_doc_mau, nd_mau, nhan_dien


def _png(mau=(200, 30, 90)):
    def khoi(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + khoi(b'IHDR', struct.pack('>IIBBBBB', 4, 4, 8, 2, 0, 0, 0)) + khoi(b'IDAT', zlib.compress((b'\0' + bytes(mau) * 4) * 4)) + khoi(b'IEND', b'')


def _pdf(*luong, them=b''):
    b = io.BytesIO(b'%PDF-1.4\n')
    b.seek(0, 2)
    for i, (d, dau) in enumerate(luong, 1):
        z = zlib.compress(d)
        b.write(b'%d 0 obj\n<< /Length %d /Filter /FlateDecode %s>>\nstream\n' % (i, len(z), dau) + z + b'\nendstream\nendobj\n')
    b.write(them + b'trailer\n%%EOF')
    return b.getvalue()


def _hong_tuong_phan(c):
    """Các cặp màu chưa đạt của một bộ."""
    b = nd_mau.tinh(c)[0]
    chu = [('--chinh', '--mat'), ('--chinh', '--nen'), ('--chinh', '--chinh-nhat'), ('--chinh-chu', '--chinh'), ('--chinh-goc-chu', '--chinh-goc'), ('--chu', '--nen'), ('--chu', '--mat'), ('--chu-mo', '--nen'), ('--chu-mo', '--mat'), ('--chinh-chu', '--dau-bang'),
           ('--ben-sang', '--ben-1'), ('--ben-chu', '--ben-1'), ('--ben-chu', '--ben-2'), ('--ben-mo', '--ben-1'), ('--ben-mo', '--ben-2'), ('--nhan-chu', '--nhan-nen'), ('--dong', '--dong-nhat'), ('--dong', '--mat'), ('--chinh-2', '--mat'), ('--chinh-chu', '--chinh-dam')]
    hinh = [('--vang-hp', '--mat'), ('--vien-dam', '--mat'), *((f'--m{i}', '--mat') for i in range(6))]
    if c['ben'] != 'sang':
        hinh.append(('--vang-hp', '--ben-1'))
    return [(x, y, round(nd_mau.tuong_phan(b[x], b[y]), 2)) for ds, can in ((chu, 4.5), (hinh, 3)) for x, y in ds if nd_mau.tuong_phan(b[x], b[y]) < can]


def _tinh_mau(ok):
    ok('tương phản đen trắng là 21', abs(nd_mau.tuong_phan('#000000', '#ffffff') - 21) < .01)
    rieng = [b for b in nhan_dien.CO_SAN.values() if b['ma'] != 'mac-dinh']
    ok('có mặc định và 7 bộ khác nhau', len(rieng) == 7 and len({tuple(b[k] for k in nd_mau.KIEU) for b in rieng}) >= 6 and {b['ben'] for b in rieng} == {'toi', 'den', 'sang'})
    hong = {b['ten']: h for b in rieng if (h := _hong_tuong_phan(b))}
    ok('bộ có sẵn đủ tương phản', not hong, hong)
    ok('bộ có sẵn không bị cảnh báo, không phải chỉnh màu chính', not [b['ten'] for b in rieng if any(nd_mau.tinh(b)[1:])], [(b['ten'], nd_mau.tinh(b)[1:]) for b in rieng])
    xau = {}
    for m in ('#ffe600', '#ff8a00', '#00e5ff', '#ffffff', '#000000', '#7fff00', '#ffb6c1', '#0000ff', '#808080', '#e30613'):
        for ben in nd_mau.BEN:
            for nen in nd_mau.NEN:
                if h := _hong_tuong_phan(dict(chinh=m, nhan='#ffe600', phu=m, bo='vua', ben=ben, phong='mac-dinh', nen=nen, be_mat='bong')):
                    xau[m, ben, nen] = h
    ok('màu gốc nhạt hay gắt vẫn ra bộ đủ tương phản', not xau, xau)
    c = dict(chinh='#ff8a00', nhan='#1b3a6b', phu='#1f8f7a', bo='vua', ben='toi', phong='mac-dinh', nen='theo', be_mat='bong')
    b, noi, _ = nd_mau.tinh(c)
    ok('màu nhạt: nói rõ đã chỉnh, giữ màu gốc ở nút', any('quá nhạt' in n for n in noi) and b['--chinh-goc'] == '#ff8a00' and b['--chinh'] != '#ff8a00', noi)
    ok('màu chính gần đỏ báo lỗi thì cảnh báo', all(nd_mau.tinh(c | {'chinh': m})[2] for m in ('#b8281f', '#e30613', '#c8102e')) and not nd_mau.tinh(c)[2])
    ok('không bộ nào đổi màu nghĩa', not {'--tot', '--do', '--vang', '--xanh', '--tot-nhat', '--do-nhat', '--vang-nhat', '--xanh-nhat'} & set(b))
    with open(os.path.join(core.ROOT, 'web', 'css', 'chung.css'), encoding='utf-8') as f:
        goc = set(re.findall(r'(--[\w-]+):', f.read().split('}', 1)[0]))
    ok('chỉ ghi đè biến gốc ở chung.css, không ghi đè bậc suy ra', set(b) - goc == {'--chinh-goc', '--chinh-goc-chu'}, set(b) - goc)
    ok('thanh bên sáng thì chữ nổi tối, thanh tối thì trắng', all((nd_mau.sang(nd_mau.tinh(x)[0]['--ben-sang']) < .05) == (x['ben'] == 'sang') for x in rieng))
    ok('năm màu biểu đồ phân biệt được', all(nd_mau.cach(x, y) > .06 for bo in rieng for m in [[nd_mau.tinh(bo)[0][f'--m{i}'] for i in range(1, 6)]] for i, x in enumerate(m) for y in m[:i]))


def _doc_mau(ok):
    ok('mã dán vào', nd_doc_mau.doc('Chính #1B3A6B, phụ rgb(201, 169, 97); #f80 và R: 12 G: 34 B: 56, sai rgb(300,1,1)'.encode()) == ['#1b3a6b', '#c9a961', '#ff8800', '#0c2238'])
    nd = b'0.1 0.2 0.8 rg 0 0 10 10 re f\n' * 5 + b'0 0.5 1 0 k 1 1 1 rg 0 0 0 RG 0.5 0.5 0.5 rg\n'
    m = nd_doc_mau.doc(_pdf((nd, b'')))
    ok('PDF: rgb và cmyk, bỏ trắng đen xám', m == ['#1a33cc', '#ff8000'], m)
    ok('PDF: mã viết trong tài liệu đứng trước', nd_doc_mau.doc(_pdf((nd + b'BT [(#12)-3(ab)5(34)] TJ ET', b'')))[0] == '#12ab34')

    def bao(d):
        try:
            return nd_doc_mau.doc(d)
        except nd_doc_mau.Loi as e:
            return e.msg
    ok('PDF không có màu thì mời dán mã', 'dán mã màu' in bao(_pdf((nd, b'/Subtype /Image '))) and 'khóa' in bao(_pdf((nd, b''), them=b'/Encrypt 5 0 R ')))
    ok('tệp lạ, chữ không có màu', 'Chỉ đọc được' in bao(b'PK\3\4\0\0') and 'Chưa thấy' in bao(b'xin chao'))
    luc = time.monotonic()
    bom = _pdf(*[(b'1 1 1 1 ' * 5_000_000, b'')] * 12)
    kq = bao(bom)
    ok('PDF bom: dừng sớm, không treo', isinstance(kq, str) and time.monotonic() - luc < 15, (kq, time.monotonic() - luc))
    ok('PDF bom: có trần dung lượng', sum(map(len, nd_doc_mau._bung(bom, time.monotonic() + 60))) <= nd_doc_mau.CA)
    ok('PDF cụt không làm hỏng', 'dán mã màu' in bao(b'%PDF-1.4\n1 0 obj << /Filter /FlateDecode >>\nstream\nabc'))


def kiem(t):
    ok, ql, s1, la = t.ok, t.ql, t.s1, t.la
    _tinh_mau(ok)
    _doc_mau(ok)
    trang = lambda m=ql: m.goi('GET', '/')[1].decode()
    goc = trang()
    ok('chưa chọn gì thì trang y như cũ', 'nhan-dien.css' not in goc and '#102b4f' in goc and 'data-logo' not in goc)

    # ---------- Quyền ----------
    MAU = dict(ten='Bộ thử A', chinh='#ff8a00', nhan='#224488', phu='#1f8f7a', bo='tron', ben='sang', phong='co-chan', nen='am', be_mat='vien')
    for p, b in (('luu', MAU), ('dung', {'ma': 'toi-gian'}), ('xoa', {'ma': 'r1'}), ('tinh', MAU), ('doc', {})):
        ok('nhân viên không được ' + p, s1.post('nhan_dien/' + p, **b)[0] == 403 and la.post('nhan_dien/' + p, **b)[0] == 401)
    ok('nhân viên không xem danh sách bộ', s1.get('nhan_dien')[0] == 403 and la.get('nhan_dien')[0] == 401)

    # ---------- Dữ liệu sai ----------
    d = ql.get('nhan_dien')[1]
    ok('danh sách bộ', d['dang'] == 'mac-dinh' and len(d['co_san']) == 8 and d['rieng'] == [] and d['co_san'][0]['css'] == '', d.get('dang'))
    for ten, b in {'chữ css trong màu': {'chinh': '#fff;}body{display:none'}, 'màu dạng khác': {'nhan': 'red'}, 'màu là số': {'phu': 5}, 'kiểu lạ': {'phong': 'x";}*{'}, 'kiểu là danh sách': {'bo': ['vua']}, 'thiếu tên': {'ten': ' '}, 'trùng tên bộ có sẵn': {'ten': 'toi gian trung tinh'},
                   'logo bịa': {'logo': 'a' * 24}, 'logo là đường dẫn': {'logo': '../../crm.db'}, 'logo ở Trung tâm': {'logo': 'tt:' + 'a' * 24}, 'sửa bộ không có': {'ma': 'r99'}, 'sửa bộ có sẵn': {'ma': 'toi-gian'}}.items():
        ok('chặn ' + ten, ql.post('nhan_dien/luu', **(MAU | b))[0] in (400, 404))
    ok('dùng bộ không có', ql.post('nhan_dien/dung', ma='r99')[0] == 404 and ql.post('nhan_dien/dung', ma=['x'])[0] == 404)
    ok('không nhận logo svg', ql.goi('POST', '/api/anh', raw=b'<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>')[0] == 400 and kho_anh.loai(b'<svg') == '')

    # ---------- Tạo, dùng, sửa, xóa ----------
    logo = ql.goi('POST', '/api/anh', raw=_png())[1]['ma']
    st, r = ql.post('nhan_dien/luu', **MAU, logo=logo)
    ma = r.get('ma')
    ok('tạo bộ riêng', st == 200 and ma == 'r1', r)
    ok('lưu xong chưa đổi trang của ai', trang() == goc)
    ok('trùng tên bộ riêng', ql.post('nhan_dien/luu', **(MAU | {'ten': 'bộ THỬ a'}))[0] == 400)
    ban = s1.get('nhip')[1]['ban']
    ok('dùng cho dự án', ql.post('nhan_dien/dung', ma=ma)[0] == 200 and ql.get('nhan_dien')[1]['dang'] == ma)
    moi = trang(s1)
    vi, chung = moi.find('/css/nhan-dien.css?v='), moi.find('/goi/')
    ok('mọi người thấy, css của bộ nằm sau css chung, trong head', -1 < chung < vi < moi.find('</head>') and 'content="#102b4f"' not in moi and 'data-logo="' in moi, moi[:300])
    ok('người đang mở được mời tải lại', s1.get('nhip')[1]['ban'] != ban)
    duong = moi[vi:moi.find('"', vi)]
    st, css = s1.goi('GET', duong)
    css = css.decode()
    ok('css của bộ', st == 200 and css.startswith(':root{') and '--ben-1:' in css and '#ff8a00' in css and css.count('{') == css.count('}'), css[:200])
    ok('logo mở được khi chưa đăng nhập', la.goi('GET', '/img/nhan-dien') == (200, _png()))
    ok('màu thanh trình duyệt trong tệp cài ứng dụng', json.loads(json.dumps(ql.goi('GET', '/manifest.webmanifest')[1]))['theme_color'] in css)
    ok('không xóa bộ đang dùng, bộ có sẵn', ql.post('nhan_dien/xoa', ma=ma)[0] == 400 and ql.post('nhan_dien/xoa', ma='toi-gian')[0] == 404)
    ok('sửa bộ đang dùng thì css đổi mã', ql.post('nhan_dien/luu', **(MAU | {'ma': ma, 'chinh': '#224488', 'ten': 'Bộ thử B'}))[0] == 200 and duong not in trang())
    ok('bỏ logo khi sửa', 'data-logo' not in trang() and la.goi('GET', '/img/nhan-dien')[0] == 404)
    ok('dùng bộ có sẵn rồi xóa bộ riêng', ql.post('nhan_dien/dung', ma='den-vang')[0] == 200 and ql.post('nhan_dien/xoa', ma=ma)[0] == 200 and ql.get('nhan_dien')[1]['rieng'] == [])
    ok('quay về mặc định thì trang y như cũ', ql.post('nhan_dien/dung', ma='mac-dinh')[0] == 200 and trang() == goc and s1.get('nhip')[1]['ban'] == ban)
    so = [ql.post('nhan_dien/luu', **(MAU | {'ten': f'Bộ {i}'}))[0] for i in range(11)]
    ok('tối đa 10 bộ riêng', so == [200] * 10 + [400], so)
    nk = {r[0] for r in t.sql('SELECT viec FROM nhat_ky')}
    ok('có nhật ký', {'Thêm bộ nhận diện', 'Sửa bộ nhận diện', 'Xóa bộ nhận diện', 'Đổi bộ nhận diện dự án'} <= nk, nk)
    st, r = ql.goi('POST', '/api/nhan_dien/doc', raw=_pdf((b'0.8 0.1 0.4 rg\n', b'')))
    ok('đọc PDF qua API', st == 200 and r['mau'] == ['#cc1a66'], r)
    ok('tính thử không lưu gì', ql.post('nhan_dien/tinh', **MAU)[1]['css'].startswith(':root{') and ql.get('nhan_dien')[1]['dang'] == 'mac-dinh')
    if t.kb.get('loai') == 'dich_vu':
        mau = {'X-Mau': '1'}
        ql.post('dv/mau')
        ok('đang xem mẫu: xem thử được, không đổi được bộ của dự án thật', ql.goi('POST', '/api/nhan_dien/tinh', MAU, dau=mau)[0] == 200 and ql.goi('POST', '/api/nhan_dien/dung', {'ma': 'toi-gian'}, dau=mau)[0] == 403
           and ql.goi('GET', '/api/nhan_dien', dau=mau)[1]['rieng'] and ql.get('nhan_dien')[1]['dang'] == 'mac-dinh')
        db = sqlite3.connect(t.db_path)
        ql.post('nhan_dien/dung', ma='den-vang')
        k = nhan_dien.cho_cong(db)
        ok('cổng đối tác nhận màu, không nhận tên bộ', set(k) == {'bien', 'logo'} and nd_mau.HEX.fullmatch(k['bien']['--chinh']) and 'Đen vàng' not in json.dumps(k, ensure_ascii=False), k)
        ql.post('nhan_dien/dung', ma='mac-dinh')
        ok('cổng đối tác về mặc định', nhan_dien.cho_cong(db) is None)
        db.close()
    with open(os.path.join(t.du_an, 'du_an.json'), encoding='utf-8') as f:
        ok('không ghi vào khai báo dự án', 'nhan_dien' not in f.read())
    t.sql("UPDATE settings SET value='{hỏng' WHERE key='nhan_dien'")
    ok('dữ liệu hỏng thì về mặc định', trang() == goc and ql.get('nhan_dien')[0] == 200)


kiem.dich_vu = True
