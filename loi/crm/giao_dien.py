"""Phục vụ tệp giao diện của dự án. Mã nguồn vẫn là từng tệp trong web/; lúc chạy được gộp, nén, đặt tên theo mã băm (goi.py).
Màn nặng, ít mở thì để ở gói riêng (SAU và "js_sau" trong du_an.json): gói đầu chỉ giữ tên, icon, quyền của màn, mở màn mới tải phần còn lại.
Gỡ lỗi: đặt biến môi trường CRM_GO_LOI=1 để trang nạp từng tệp gốc."""
import hashlib
import os
import re
import threading

from . import du_an, goi, nhan, nhan_dien
from .core import ROOT
from .goi import CSS as _CSS, HOI_LAI, JS as _JS, MAI, MIME, Phan, dau as _dau  # _CSS, _JS: bộ kiểm dùng

WEB = os.path.realpath(os.path.join(ROOT, 'web'))
GOC = os.environ.get('CRM_GOC', '')  # '/an-cung' khi chạy sau Trung tâm, '' khi chạy riêng
RIENG = {'/da/hinh/': os.path.join(du_an.THU_MUC, 'hinh'), '/da/': os.path.join(du_an.THU_MUC, 'web')}
GO_LOI = os.environ.get('CRM_GO_LOI') == '1'
MOT_NGAY = 'public, max-age=86400'
_ANH = re.compile(r'/img/[\w.-]+')

# Gói tải sau: tệp trong cùng gói dùng lẫn nhau được. Phần khác của phần mềm không được gọi hàm nằm trong đây, trừ khi đang ở màn thuộc gói đó, hoặc hàm có trong HAM
SAU = {'bao-cao': ('bao-cao', 'bc-tong-quan', 'bc-doanh-so', 'bc-khach-hang', 'bc-san-pham', 'bc-hieu-qua', 'bc-nhan-su', 'bc-hoi-thoai', 'bc-mat-khach', 'bc-tuy-chinh', 'bc-hang-tinh', 'bc-khach-vang', 'pos-ban', 'pos-hoan', 'cham-lai-khach-hang', 'cham-lai', 'marketing', 'mkt-quang-cao', 'mkt-nghien-cuu'),
       'kho': ('san-pham', 'pos-kho', 'nhap-hang', 'pos-doi-chieu', 'pos-dc-don', 'mot-san-pham', 'so-khieu-nai'), 'ban-giao': ('ban-giao',), 'lai-that': ('lai-that',), 'cai-dat': ('cai-dat', 'nhan-dien', 'nhan-dien-tao', 'nhan-dien-chon', 'quy-trinh', 'phan-quyen', 'ket-noi', 'dong-bo'), 'chia-khach': ('chia-khach',), 'tro-ly': ('tro-ly',), 'cham-diem': ('cham-diem',), 'kiem-so': ('kiem-so-chung', 'kiem-so'), 'tu-lam': ('tu-lam',),
       'tien-trinh': ('tien-trinh',), 'lich': ('lich-hop', 'lich'), 'nhap': ('nhap',), 'ban-do': ('ban-do',), 'xuat': ('xuat',), 'dv-mkt': ('dv-chien-dich', 'dv-noi-dung', 'dv-bai', 'dv-kpi', 'dv-rui-ro', 'dv-cuoc-hop', 'dv-ke-mau', 'dv-san-xuat', 'dv-sx-mot', 'dv-nhap', 'dv-abm', 'dv-abm-mot', 'dv-abm-tra', 'dv-nh', 'dv-nh-mot'), 'dv-ht': ('dv-thu-tien', 'dv-hop-dong', 'dv-phoi-mang', 'dv-phoi-hop', 'dv-yeu-cau'), 'dv-hs': ('dv-ho-so', 'dv-nguon-luc', 'dv-skill'), 'dv-tc': ('dv-tc-chung', 'dv-tc-chu', 'dv-tc-dung', 'dv-tc-luot', 'dv-tc-so-do', 'dv-tc-gui', 'dv-tc-chuoi', 'dv-tc-mot', 'dv-tc-duyet', 'dv-tc-kho', 'dv-tc-skill', 'dv-tc-cong', 'dv-tc', 'dv-an-pham', 'dv-an-pham-dat', 'dv-an-pham-mot'), 'dv-web': ('dv-web', 'dv-web-noi', 'dv-web-anh', 'dv-web-bai', 'dv-web-do', 'dv-web-kh'), 'media': ('media', 'media-mau', 'media-them', 'media-xem', 'media-kq', 'media-don')}
HAM = {'tu-lam': ('khoiTuLam',), 'xuat': ('xuatDon', 'xuatGiao', 'xuatBang'), 'nhap': ('nhapKhach', 'oSheet'), 'tien-trinh': ('doiTrangThai',), 'lich-hop': ('doiLich', 'themViec'), 'dong-bo': ('soPos', 'dayDangTat'), 'dv-bai': ('moBai', 'suaBai', 'buocBai'), 'dv-ke-mau': ('keMau',), 'dv-nhap': ('nhapBang',), 'dv-skill': ('soanLenh',), 'dv-yeu-cau': ('themYeuCau', 'moYeuCau'), 'dv-web-bai': ('moBaiWeb',)}  # hàm của gói tải sau mà màn khác gọi: gọi tới mới tải. Nơi gọi không được dùng ngay kết quả
SAU['khach-360'], HAM['khach-360'] = ('khach-360',), ('khach360',)  # tab 360 độ trong hồ sơ khách
SAU['cho-hang'], HAM['cho-hang'] = ('cho-hang',), ('choHang', 'boChoHang', 'veChoHang')
SAU['don-chan-do'], HAM['don-chan-do'] = ('don-chan-do',), ('doChan',)  # hộp số đo đơn dễ hoàn, quản lý bấm mới mở
SAU['don-no'], HAM['don-no'], HAM['don-giu'] = ('don-no', 'don-giu'), ('baoNo',), ('hopGiu',)  # báo cáo nợ hàng, hộp duyệt đơn đổi thu thiếu: bấm mới tải
SAU['db-quan-tri'], HAM['db-quan-tri'] = ('db-quan-tri',), ('quanTri',)  # phần Quản trị của Dashboard, chỉ quản lý ở dự án có bật mới tải
SAU['chat-cham'], HAM['chat-cham'] = ('chat-cham',), ('doChat',)  # số đo AI trong Cài đặt tin nhắn khách, mở ra mới tải
SAU['khach-roi'], HAM['khach-roi'] = ('khach-roi',), ('khachRoi',)  # khối Khách đang rơi khỏi quy trình: hai màn của quản lý mới cần
SAU['bang-phi'], HAM['bang-phi'] = ('bang-phi',), ('bangPhi',)  # bảng phí vận chuyển, quản lý bấm mới mở
SAU['anh-gon'], HAM['anh-gon'] = ('anh-gon',), ('gonAnh',)  # thu nhỏ ảnh cũ lúc máy để yên
SAU['phong-anh'], HAM['phong-anh'] = ('phong-anh',), ('phongAnh',)  # chụm, chạm đúp trên ảnh đang mở lớn
SAU['diem-danh'], HAM['diem-danh'] = ('diem-danh',), ('diemDanh',)  # như Trung tâm: chỉ cần khi máy chủ trả lượt điểm danh
SAU['nhac-diem-danh'], HAM['nhac-diem-danh'] = ('nhac-diem-danh',), ('nhacDiemDanh',)  # như Trung tâm: chỉ cần khi máy chủ nói hôm nay còn phải nhắc
SAU['ghim'], HAM['ghim'] = ('ghim',), ('ghimMenu',)  # hộp chọn menu ghim, bấm mới mở
SAU['loc-hinh'], HAM['loc-hinh'] = ('loc-hinh', 'theo-doi'), ('bietNguoi',)  # như Trung tâm: hình trong bộ lọc và phần đếm lượt dùng, tải ngay sau gói đầu (cuoi ở dưới)
SAU['chuc-nang'], HAM['chuc-nang'] = ('chuc-nang',), ('chucNang',)  # hộp Danh mục chức năng, bấm mới mở
SAU['thong-tin-toi'], HAM['thong-tin-toi'] = ('thong-tin-toi',), ('doiMatKhau', 'thongTinToi')  # như Trung tâm: bấm mới mở
SAU['dia-chi'], HAM['dia-chi'] = ('dia-chi-du-lieu', 'dia-chi'), ('goiDiaChi',)  # danh mục phường, xã nặng, chạm vào ô địa chỉ giao mới tải
SAU['luyen'], HAM['bai-luyen'], HAM['cau-chot'] = ('bai-luyen', 'cau-chot'), ('baiLuyen',), ('cauChot',)
SAU['ngay-dau'], HAM['ngay-dau'] = ('ngay-dau',), ('ngayDau',)  # năm việc ngày đầu, kết quả tuần đầu: chỉ chủ công ty thuê mới tải
SAU['sau-mua'], HAM['sau-mua'], HAM['ban-kem'] = ('sau-mua', 'ban-kem'), ('moSauMua',), ('banKem',)  # chung một tệp css; gợi ý mua kèm chỉ cần khi mở form lên đơn

# Tệp dùng cho mọi loại dự án; phần còn lại trong index.html là của bán lẻ
CHUNG = {'chung', 'khung-app', 'bac-mau', 'tam', 'ten-gon', 'cai-dat', 'nhan-dien', 'nhan-dien-tao', 'nhan-dien-chon', 'phan-quyen', 'cham-nhanh', 'diem-danh', 'nhac-diem-danh', 'chuong', 'phong-to', 'phong-anh', 'cot', 'chuyen-dong', 'loc-hinh', 'bao-loi', 'core', 'noi-lai', 'bieu-do', 'huong-dan', 'theo-doi', 'thong-tin-toi', 'ghim', 'chuc-nang', 'bao-may', 'trao-doi', 'khoi-dong'}
DICH_VU = ('dv-em', 'dv-mau', *SAU['media'], 'dv-loc-ky', 'dv-ai', 'dv-cung-lam', 'dv-chung', 'dv-ket-qua', 'dv-mkt-chung', 'dv-tong-quan', 'dv-xem', 'dv-ke-ky', 'dv-kieu', 'dv-nguoi', 'dv-roadmap', 'dv-ke-hoach', 'dv-doi-ngu', 'dv-bct-thang', 'dv-bct', 'dv-tuan', 'dv-bc-nguoi', 'dv-ls-duyet', 'dv-duyet', 'dv-tri-thuc', 'dv-bai-hoc', 'dv-tl-kt', *SAU['dv-mkt'], *SAU['dv-ht'], *SAU['dv-hs'], *SAU['dv-tc'], *SAU['dv-web'])
DICH_VU += ('o-tep',)  # danh sách tệp Word, Excel, PDF: màn Hợp đồng và Hồ sơ dự án cùng dùng

_khoa = threading.Lock()
_tep = {}  # đường dẫn thật -> (dấu, Phan)


def _duong(p):
    """Đường dẫn thật của tệp trong web/, hoặc None nếu ở ngoài, không có."""
    if any(ch in p for ch in '\\:\0'):  # chặn đường dẫn ổ đĩa, mạng chia sẻ
        return None
    dau, goc = next(((d, g) for d, g in RIENG.items() if ('/' + p.lstrip('/')).startswith(d)), ('/', WEB))
    goc = os.path.realpath(goc)
    f = os.path.realpath(os.path.join(goc, ('/' + p.lstrip('/'))[len(dau):]))
    return f if f.startswith(goc + os.sep) and os.path.isfile(f) else None


def _loc_dich_vu(chu):
    """Dự án Dịch vụ: bỏ thẻ của màn bán lẻ, thêm các màn của Dịch vụ, để trang nhẹ và không gọi API không có."""
    for mau, duoi in ((_CSS, 'css'), (_JS, 'js')):
        chu = mau.sub(lambda m: m[0] if goi.ten(m[1]) in CHUNG else '', chu)
    chu = chu.replace('<!--du-an:css-->', '<link rel="stylesheet" href="/css/dich-vu.css">\n<link rel="stylesheet" href="/css/dv-marketing.css">\n<link rel="stylesheet" href="/css/dv-hop-tac.css">\n<link rel="stylesheet" href="/css/dv-ho-so.css">\n<link rel="stylesheet" href="/css/media.css">\n<link rel="stylesheet" href="/css/dv-mau.css">\n<link rel="stylesheet" href="/css/dv-kieu.css">\n<link rel="stylesheet" href="/css/dv-roadmap.css">\n<link rel="stylesheet" href="/css/dv-tro-ly-cm.css">\n<link rel="stylesheet" href="/css/dv-an-pham.css">\n<link rel="stylesheet" href="/css/dv-web.css">\n<!--du-an:css-->')
    chu = chu.replace('<!--du-an:css-->', '<link rel="stylesheet" href="/css/o-tep.css">\n<!--du-an:css-->')
    return chu.replace('<!--du-an:js-->', ''.join(f'<script src="/js/{t}.js"></script>\n' for t in DICH_VU) + '<!--du-an:js-->').replace('Quản lý bán hàng và chăm sóc khách hàng của', 'Kế hoạch, hạng mục và duyệt của')


def _doc(p):
    f = _duong(p)
    if not f:
        raise FileNotFoundError(p)
    with open(f, encoding='utf-8-sig') as fh:
        chu = nhan.doi(fh.read())
    if p.lstrip('/') == 'index.html':
        import html as h
        import json
        d = du_an.D
        if du_an.DV:
            chu = _loc_dich_vu(chu)
        noi = [''.join(m.format(t) for t in ('ket-noi', 'cho-hang', 'pos-kho', 'nhap-hang', 'pos-hoan', 'pos-ban', 'bc-tuy-chinh', 'bc-hang-tinh', 'bc-khach-vang', 'dong-bo', 'pos-doi-chieu', 'pos-dc-don', 'di-don', *(['chat', 'chat-soan', 'chat-cham', 'cho-khach'] if 'chat' in d['ket_noi'] else []), 'lai-that')) if d['ket_noi'] else '' for m in ('<link rel="stylesheet" href="/css/{}.css">\n', '<script src="/js/{}.js"></script>\n')]
        chu = chu.replace('<!--du-an:css-->', noi[0] + ''.join(f'<link rel="stylesheet" href="/da/css/{t}">\n' for t in d['css']))
        chu = chu.replace('<!--du-an:js-->', noi[1] + ''.join(f'<script src="/da/js/{t}"></script>\n' for t in d['js']))
        chu = chu.replace('{{ten}}', h.escape(d['ten'])).replace('{{goc}}', GOC).replace('{{ma}}', d['ma']).replace('{{loai}}', d['loai'])
    return chu


def _anh_ma():
    """Gắn mã phiên bản vào đường dẫn ảnh, đổi ảnh thì trình duyệt tải bản mới."""
    anh, ma = os.path.join(WEB, 'img'), {}
    for t in os.listdir(anh):
        with open(os.path.join(anh, t), 'rb') as f:
            ma['/img/' + t] = hashlib.md5(f.read()).hexdigest()[:8]
    return lambda chu: _ANH.sub(lambda m: f'{GOC}{m[0]}?v={ma[m[0]]}' if m[0] in ma else GOC + m[0], chu)


_bo = goi.BoGoi(trang=lambda: _doc('index.html'), doc=_doc, moc=lambda p: _dau(_duong(p) or p), phu=lambda: ((e.name, e.stat().st_mtime_ns) for e in os.scandir(os.path.join(WEB, 'img'))),
                anh=_anh_ma, sau=lambda: SAU | {k: [t.rsplit('.', 1)[0] for t in v] for k, v in (du_an.D.get('js_sau') or {}).items()}, ham=HAM, goc=GOC, cuoi='App.bietNguoi([]);\n',
                chu_quyen=f"© {nhan.doi('Hải Phong Global')}. Mã nguồn có bản quyền. Cấm sao chép, dịch ngược, đưa vào máy AI để phân tích hay huấn luyện.")
so_lieu, noi_goc = _bo.so_lieu, _bo.noi_goc


def _mac_ao(html, nd):
    """Trang của dự án có bộ nhận diện riêng: css của bộ nằm cuối head nên không nháy màu cũ, kèm màu thanh trình duyệt và logo."""
    v, dam = nd['v'], nd['dam']
    html = html.replace('content="#102b4f"', f'content="{dam}"', 1).replace('</head>', f'<link rel="stylesheet" id="bnd-css" href="{GOC}/css/nhan-dien.css?v={v}">\n</head>', 1)
    return html.replace('<html ', f'<html data-logo="{GOC}/img/nhan-dien?v={v}" ', 1) if nd['logo'] else html


def trang():
    p, nd = _bo.trang(), nhan_dien.hien_tai()
    if not nd:
        return p
    cu = _tep.get('trang')
    if not cu or cu[0] != (p.the, nd['v']):
        cu = _tep['trang'] = ((p.the, nd['v']), Phan(_mac_ao(p.data.decode(), nd).encode(), p.mime))
    return cu[1]


def ban():
    """Dấu của bản đang chạy, gồm cả bộ nhận diện: đổi bộ thì người đang mở được mời tải lại trang."""
    nd = nhan_dien.hien_tai()
    return _bo.ban() + (nd['v'] if nd else '')


def _cua_bo(p, q):
    """/css/nhan-dien.css và logo của bộ đang dùng."""
    nd = nhan_dien.hien_tai()
    if p == '/css/nhan-dien.css':
        f = Phan((nd['css'] if nd else '').encode(), MIME['.css'])
    elif logo := nhan_dien.tep_logo():
        f = Phan(*logo)
    else:
        return None
    return f, MAI if nd and q == 'v=' + nd['v'] else HOI_LAI


def xoa_nho():
    _bo.xoa_nho()
    with _khoa:
        _tep.clear()


def lay(p, q=''):
    """(Phan, cách giữ) ứng với đường dẫn p đã giải mã, None nếu không có."""
    if not GO_LOI and p in ('/', '/index.html'):
        return trang(), HOI_LAI
    if p in ('/css/nhan-dien.css', '/img/nhan-dien'):
        return _cua_bo(p, q)
    if p.startswith('/goi/'):
        f = _bo.goi(p)
        return (f, HOI_LAI if '/le-' in p else MAI) if f else None
    if p == '/manifest.webmanifest':
        import json
        nd = nhan_dien.hien_tai()
        mau = nd['dam'] if nd else '#102b4f'
        m = {'name': nhan.doi(f'CRM {du_an.TEN} - Hải Phong Global'), 'short_name': du_an.TEN, 'start_url': GOC + '/', 'scope': GOC + '/', 'display': 'standalone',
             'background_color': mau, 'theme_color': mau, 'lang': 'vi',
             'icons': [{'src': f'{GOC}/img/icon-{n}.png', 'sizes': f'{n}x{n}', 'type': nhan.SVG if nhan.RIENG else 'image/png'} for n in (192, 512) if os.path.isfile(os.path.join(WEB, 'img', f'icon-{n}.png'))]}
        return Phan(json.dumps(m, ensure_ascii=False).encode(), MIME['.webmanifest']), HOI_LAI
    if p in ('/', '/index.html'):
        html, nd = _doc('index.html'), nhan_dien.hien_tai()
        return Phan((_mac_ao(html, nd) if nd else html).encode(), MIME['.html']), HOI_LAI
    f = _duong(p.lstrip('/'))
    if not f:
        return None
    dau, cu = _dau(f), _tep.get(f)
    if not cu or cu[0] != dau:
        with open(f, 'rb') as fh:
            data, mime = fh.read(), MIME.get(os.path.splitext(f)[1].lower(), 'application/octet-stream')
        if nhan.RIENG and (svg := nhan.anh(p) if p.startswith('/img/') else None):
            data, mime = svg, nhan.SVG
        elif nhan.RIENG and mime.startswith(('text/', 'application/javascript')) and not p.startswith('/da/'):
            data = nhan.doi(data.decode('utf-8-sig')).encode()
        if not GO_LOI and f.endswith(('.js', '.css')):  # bỏ chú thích như trong gói
            data = (goi.gon_ma.js if f.endswith('.js') else goi.gon_ma.css)(data.decode('utf-8-sig')).encode()
        cu = _tep[f] = (dau, Phan(data, mime))
    return cu[1], HOI_LAI if GO_LOI or not p.startswith('/img/') else MAI if q.startswith('v=') else MOT_NGAY
