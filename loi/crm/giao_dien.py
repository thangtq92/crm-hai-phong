"""Phục vụ tệp giao diện. Mã nguồn vẫn là từng tệp trong web/; lúc chạy, các tệp css và js ghi trong index.html được gộp thành
một css và một js, nén sẵn trong bộ nhớ, tên có mã phiên bản nên trình duyệt giữ được lâu. Sửa tệp nguồn thì lần mở trang sau tự gộp lại.
Màn nặng, ít mở thì để ở gói riêng (SAU và "js_sau" trong du_an.json): gói đầu chỉ giữ tên, icon, quyền của màn, mở màn mới tải phần còn lại.
Gỡ lỗi: đặt biến môi trường CRM_GO_LOI=1 để trang nạp từng tệp gốc."""
import gzip
import hashlib
import os
import re
import threading
import time

from . import du_an
from .core import ROOT

WEB = os.path.realpath(os.path.join(ROOT, 'web'))
GOC = os.environ.get('CRM_GOC', '')  # '/an-cung' khi chạy sau Trung tâm, '' khi chạy riêng
RIENG = {'/da/hinh/': os.path.join(du_an.THU_MUC, 'hinh'), '/da/': os.path.join(du_an.THU_MUC, 'web')}
GO_LOI = os.environ.get('CRM_GO_LOI') == '1'
MIME = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
        '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json'}
MAI, HOI_LAI, MOT_NGAY = 'public, max-age=31536000, immutable', 'no-cache', 'public, max-age=86400'
_CSS = re.compile(r'<link rel="stylesheet" href="(/(?:da/)?css/[^"?]+)">\n?')
_JS = re.compile(r'<script src="(/(?:da/)?js/[^"?]+)"></script>\n?')
_ANH = re.compile(r'/img/[\w.-]+')
_CHUNG = re.compile(r'^(?:const|let|var|class|function|async function)\b', re.M)  # có khai báo dùng chung cho tệp khác
# Một tệp js sai cú pháp làm hỏng cả gói. Khi đó nạp lại từng tệp như lúc chưa gộp, để các màn khác vẫn dùng được.
_DU_PHONG = """if (typeof App === 'undefined') for (const s of document.currentScript.dataset.tep.split(' ')) { const e = document.createElement('script'); e.src = s; e.async = false; document.body.append(e); }"""

# Gói tải sau: tệp trong cùng gói dùng lẫn nhau được. Phần khác của phần mềm không được gọi hàm nằm trong đây, trừ khi đang ở màn thuộc gói đó
SAU = {'bao-cao': ('bao-cao', 'bc-tong-quan', 'bc-doanh-so', 'bc-khach-hang', 'bc-san-pham', 'bc-hieu-qua', 'bc-nhan-su', 'bc-hoi-thoai', 'bc-tuy-chinh', 'bc-khach-vang', 'pos-ban', 'pos-hoan', 'cham-lai-khach-hang', 'cham-lai', 'marketing', 'mkt-quang-cao', 'mkt-nghien-cuu'),
       'kho': ('san-pham', 'pos-kho', 'pos-doi-chieu'), 'cai-dat': ('cai-dat', 'quy-trinh', 'phan-quyen', 'ket-noi'), 'chia-khach': ('chia-khach',), 'tro-ly': ('tro-ly',), 'cham-diem': ('cham-diem',), 'kiem-so': ('kiem-so-chung', 'kiem-so')}
NEN = 'cot.js'  # hết phần nền: ít đổi nên đứng gói riêng, bản mới lên thì máy người dùng khỏi tải lại
_MAN = re.compile(r"App\.page\(\s*('[\w-]+'|MAN)\s*,\s*\{(.*?)\basync render\(", re.S)

_khoa = threading.Lock()
_so = {'dau': 0, 'sau': 0, 'goc': 0}  # cỡ sau nén của gói đầu, gói tải sau; cỡ trước nén
_ban = (0, '')
_tep, _goi = {}, {}  # đường dẫn thật -> (dấu, Phan); '/goi/...' -> Phan
_trang = None  # (dấu của mọi tệp nguồn, Phan của trang)


class Phan:
    """Một phần sẵn sàng gửi: dữ liệu gốc, bản nén (nếu đáng nén), loại, dấu ETag."""
    def __init__(self, data, mime):
        self.data, self.mime = data, mime
        self.nen = gzip.compress(data, 9) if len(data) > 1000 and mime not in ('image/png', 'image/jpeg') else None
        self.the = '"' + hashlib.md5(data).hexdigest()[:16] + '"'


def _dau(f):
    s = os.stat(f)
    return s.st_mtime_ns, s.st_size


def _duong(p):
    """Đường dẫn thật của tệp trong web/, hoặc None nếu ở ngoài, không có."""
    if any(ch in p for ch in '\\:\0'):  # chặn đường dẫn ổ đĩa, mạng chia sẻ
        return None
    dau, goc = next(((d, g) for d, g in RIENG.items() if ('/' + p.lstrip('/')).startswith(d)), ('/', WEB))
    goc = os.path.realpath(goc)
    f = os.path.realpath(os.path.join(goc, ('/' + p.lstrip('/'))[len(dau):]))
    return f if f.startswith(goc + os.sep) and os.path.isfile(f) else None


def _doc(p):
    f = _duong(p)
    if not f:
        raise FileNotFoundError(p)
    with open(f, encoding='utf-8-sig') as fh:
        chu = fh.read()
    if p.lstrip('/') == 'index.html':
        import html as h
        import json
        d = du_an.D
        noi = [''.join(m.format(t) for t in ('ket-noi', 'pos-kho', 'pos-hoan', 'pos-ban', 'bc-tuy-chinh', 'bc-khach-vang', 'dong-bo', 'pos-doi-chieu', 'di-don', *(['chat'] if 'chat' in d['ket_noi'] else []))) if d['ket_noi'] else '' for m in ('<link rel="stylesheet" href="/css/{}.css">\n', '<script src="/js/{}.js"></script>\n')]
        chu = chu.replace('<!--du-an:css-->', noi[0] + ''.join(f'<link rel="stylesheet" href="/da/css/{t}">\n' for t in d['css']))
        chu = chu.replace('<!--du-an:js-->', noi[1] + ''.join(f'<script src="/da/js/{t}"></script>\n' for t in d['js']))
        chu = chu.replace('{{ten}}', h.escape(d['ten'])).replace('{{goc}}', GOC).replace('{{ma}}', d['ma'])
    return chu


def gop_js(ds):
    """ds = [(đường dẫn, nội dung)]. Khai báo const, class ở ngoài cùng vẫn thấy nhau vì nằm chung một tệp, đúng thứ tự cũ.
    Tệp không khai báo gì dùng chung thì bọc lại: lỗi lúc chạy của nó không kéo theo tệp sau."""
    kq = ["'use strict';\n"]
    for p, chu in ds:
        kq.append(f'/* {p} */\n' + (f'{chu}\n;\n' if _CHUNG.search(chu) else f'try {{\n{chu}\n}} catch (e) {{ console.error(e); }}\n'))
    return ''.join(kq)


def _khai_man(chu):
    """Phần khai báo (tên, icon, quyền) của các màn trong một tệp. None nếu có màn không đọc được: khi đó tệp ở lại gói đầu."""
    ds = [(chu_ma if (chu_ma := m[1]) != 'MAN' else (re.search(r"\bMAN = ('[\w-]+')", chu) or [0, ''])[1], m[2]) for m in _MAN.finditer(chu)]
    return ds if len(ds) == chu.count('App.page(') and all(ma for ma, _ in ds) else None


def _tach(js):
    """[(tên gói, [tệp])] các gói tải sau, đúng thứ tự tệp trong trang."""
    khai = {**{k: [f'/js/{t}.js' for t in v] for k, v in SAU.items()}, **{k: [f'/da/js/{t}' for t in v] for k, v in (du_an.D.get('js_sau') or {}).items()}}
    ds = [(k, [p for p in js if p in v]) for k, v in khai.items()]
    return [(k, v) for k, v in ds if v and all(_khai_man(_doc(p)) is not None for p in v)]


def _dung(html, css, js):
    """Gộp lại từ đầu. Trả (trang, các gói)."""
    anh, ma = os.path.join(WEB, 'img'), {}
    for t in os.listdir(anh):
        with open(os.path.join(anh, t), 'rb') as f:
            ma['/img/' + t] = hashlib.md5(f.read()).hexdigest()[:8]
    goi = {}

    def anh_ma(chu):
        """Gắn mã phiên bản vào đường dẫn ảnh, đổi ảnh thì trình duyệt tải bản mới."""
        return _ANH.sub(lambda m: f'{GOC}{m[0]}?v={ma[m[0]]}' if m[0] in ma else GOC + m[0], chu)

    def them(chu, duoi):
        p = Phan(anh_ma(chu).encode(), MIME[duoi])
        ten = f'/goi/{p.the[1:-1]}{duoi}'
        goi[ten] = p
        return ten

    def thay(mau, chu, moi):
        """Thẻ đầu tiên thành thẻ của gói, các thẻ sau bỏ."""
        dau = iter((moi,))
        return mau.sub(lambda m: next(dau, ''), chu)
    c = them(''.join(f'/* {p} */\n{_doc(p)}\n' for p in css), '.css')
    nd, cua = {p: _doc(p) for p in js}, {}
    for ten, ds in _tach(js):
        url = them(gop_js([(p, nd[p]) for p in ds]), '.js')
        cua.update({p: '\n'.join(f"App.manSau({ma}, {{{khai}}}, '{GOC}{url}');" for ma, khai in _khai_man(nd[p])) for p in ds})
    sau = sum(len(p.nen) for t, p in goi.items() if t.endswith('.js'))
    dau = [(p, cua.get(p, nd[p])) for p in js if cua.get(p) != '']
    cat = next((i + 1 for i, (p, _) in enumerate(dau) if p.endswith('/' + NEN)), 0)
    j, d = [them(gop_js(x), '.js') for x in (dau[:cat], dau[cat:]) if x], them(_DU_PHONG, '.js')
    _so.update(sau=sau, dau=sum(len(goi[t].nen or goi[t].data) for t in (c, *j)), goc=sum(len(p.data) for p in goi.values()))
    html = thay(_CSS, html, f'<link rel="stylesheet" href="{GOC}{c}">\n')
    html = thay(_JS, html, "".join(f'<script src="{GOC}{t}"></script>\n' for t in j) + f'<script src="{GOC}{d}" data-tep="{" ".join(GOC + p for p in js)}"></script>\n')
    return Phan(anh_ma(html).encode(), MIME['.html']), goi


def trang():
    """Trang chính. Xem ngày sửa của mọi tệp nguồn, có tệp đổi thì gộp lại."""
    global _trang, _goi
    html = _doc('index.html')
    css, js = _CSS.findall(html), _JS.findall(html)
    try:
        dau = [html, *(_dau(_duong(p) or p) for p in css + js), *((e.name, e.stat().st_mtime_ns) for e in os.scandir(os.path.join(WEB, 'img')))]
        with _khoa:
            if _trang is None or _trang[0] != dau:
                p, goi = _dung(html, css, js)
                _goi = {**dict(list(_goi.items())[-24:]), **goi}  # giữ các gói cũ cho máy vừa mở trang ngay trước lúc đổi
                _trang = (dau, p)
            return _trang[1]
    except FileNotFoundError:
        return Phan(html.encode(), MIME['.html'])  # thiếu tệp: trình duyệt nạp từng tệp, báo đúng tệp thiếu


def ban():
    """Dấu của bản giao diện đang chạy, nhớ 10 giây."""
    global _ban
    if time.monotonic() - _ban[0] > 10 or not _ban[1]:
        _ban = time.monotonic(), trang().the[1:9]
    return _ban[1]


def so_lieu():
    trang()
    return {'tep_dau': _so['dau'], 'tep_sau': _so['sau'], 'tep_goc': _so['goc']}


def xoa_nho():
    global _trang, _ban
    with _khoa:
        _trang, _ban = None, (0, '')
        _tep.clear()


def lay(p, q=''):
    """(Phan, cách giữ) ứng với đường dẫn p đã giải mã, None nếu không có."""
    if not GO_LOI and p in ('/', '/index.html'):
        return trang(), HOI_LAI
    if p.startswith('/goi/'):
        if p not in _goi:
            trang()  # phần mềm vừa mở lại
        return (_goi[p], MAI) if p in _goi else None
    if p == '/manifest.webmanifest':
        import json
        m = {'name': f"CRM {du_an.TEN} - Hải Phong Global", 'short_name': du_an.TEN, 'start_url': GOC + '/', 'scope': GOC + '/', 'display': 'standalone',
             'background_color': '#102b4f', 'theme_color': '#102b4f', 'lang': 'vi',
             'icons': [{'src': f'{GOC}/img/icon-{n}.png', 'sizes': f'{n}x{n}', 'type': 'image/png'} for n in (192, 512) if os.path.isfile(os.path.join(WEB, 'img', f'icon-{n}.png'))]}
        return Phan(json.dumps(m, ensure_ascii=False).encode(), MIME['.webmanifest']), HOI_LAI
    if p in ('/', '/index.html'):
        return Phan(_doc('index.html').encode(), MIME['.html']), HOI_LAI
    f = _duong(p.lstrip('/'))
    if not f:
        return None
    dau, cu = _dau(f), _tep.get(f)
    if not cu or cu[0] != dau:
        with open(f, 'rb') as fh:
            cu = _tep[f] = (dau, Phan(fh.read(), MIME.get(os.path.splitext(f)[1].lower(), 'application/octet-stream')))
    return cu[1], HOI_LAI if GO_LOI or not p.startswith('/img/') else MAI if q.startswith('v=') else MOT_NGAY
