"""Cửa vào cổng đối tác: sổ đường /dt/api/..., cookie, kiểm phiên, khung trang. May_chu.py chuyển mọi đường bắt đầu bằng /dt/ tới phuc_vu(); các hàm trả lời khai ở api_doi_tac.py."""
import json
import os
from urllib.parse import parse_qsl

from . import doi_tac as D, nen, tep
from .nen import Ctx, Loi

_CONG = int(os.environ.get('HP_PORT') or 8686)
COOKIE = 'dt' if _CONG == 8686 else f'dt{_CONG}'
THAN = 20_000  # byte, đủ cho một yêu cầu dài nhất
DUONG = {}


def khai(method, path, mo=False):
    """mo=True: chưa đăng nhập cũng gọi được. Còn lại đều phải có phiên đối tác."""
    if not path.startswith('/dt/api/') or (method, path) in DUONG:
        raise RuntimeError(f'Khai báo sai {method} {path}')

    def deco(fn):
        DUONG[(method, path)] = (fn, mo)
        return fn
    return deco


def _cookie(h, tk):
    https = h.qua_web() and h.headers.get('X-Forwarded-Proto') == 'https'
    return ('Set-Cookie', f'{COOKIE}={tk}; Path=/dt/; HttpOnly; SameSite=Strict; Max-Age={D.GIU * 3600 if tk else 0}' + ('; Secure' if https else ''))


def phuc_vu(h, method, d, q, n):
    """May_chu gọi cho mọi đường bắt đầu bằng /dt/. h: yêu cầu đang xử lý."""
    r = DUONG.get((method, d))
    h.tk = dict(p.strip().split('=', 1) for p in (h.headers.get('Cookie') or '').split(';') if '=' in p).get(COOKIE, '')
    u, gia_han = D.theo_phien(h.tk)
    h.co_nguoi = bool(u)
    if gia_han:
        h.phien_moi = [_cookie(h, h.tk)]

    def duoc():
        if not D.dang_mo():
            raise Loi('Cổng đối tác chưa mở', 404)
        if not r:
            raise Loi('Không có chức năng này', 404)
        if not u and not r[1]:
            raise Loi('Hãy đăng nhập lại', 401)
    body = {}
    if method == 'POST':
        try:
            body = json.loads(h.doc_than(n, THAN, duoc) or b'{}')
        except (ValueError, RecursionError):
            body = None
        if not isinstance(body, dict):
            raise Loi('Dữ liệu gửi lên chưa đúng')
    else:
        duoc()
    x = Ctx(u, body, dict(parse_qsl(q)), b'', h.ip(), h.tk)
    x.may = nen.ten_may(h.headers.get('User-Agent'))
    kq = r[0](x)
    if x.cookie is not None:
        h.phien_moi = [_cookie(h, x.cookie)]
    h.tra(200, json.dumps(kq if kq is not None else {'ok': True}, ensure_ascii=False, separators=(',', ':')).encode())


def trang():
    """Khung trang /doi-tac. Không có dữ liệu nào ở đây, nên ai mở cũng nhận y như nhau."""
    ma = lambda t: f'{t}?v={f[0].the[1:-1]}' if (f := tep.lay(t)) else t  # noqa: E731
    return tep.nhan.doi(f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#102b4f"><title>Cổng đối tác Hải Phong</title>
<link rel="icon" href="{ma('/tt/img/icon-192.png')}"><link rel="stylesheet" href="{ma('/tt/css/doi-tac.css')}"></head>
<body data-logo="{ma('/tt/img/logo-trang.png')}"><div id="app"><p class="cho" role="status">Đang mở...</p></div><div id="bao" popover="manual" role="status" aria-live="polite"></div>
<script src="{ma('/tt/js/doi-tac.js')}"></script><script src="{ma('/tt/js/doi-tac-man.js')}"></script></body></html>""").encode()
