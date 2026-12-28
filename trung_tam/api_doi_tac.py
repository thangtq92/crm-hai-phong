"""Đường API của cổng đối tác. Hai nửa không bao giờ dùng chung phiên:
/dt/api/...         người phía khách gọi, sổ đường riêng DUONG, cookie riêng chỉ gửi tới /dt/. Không đọc cookie nhân viên.
/tt/api/doi-tac/... nhân viên gọi để mời, thu hồi, xem như khách. Đi qua route() như mọi API khác của Trung tâm. Không đọc cookie đối tác."""
import json
import os
from urllib.parse import parse_qsl

from . import cai_dat_ht, doi_tac as D, doi_tac_moi as M, nen, tep
from .nen import Ctx, Loi, route

_CONG = int(os.environ.get('HP_PORT') or 8686)
COOKIE = 'dt' if _CONG == 8686 else f'dt{_CONG}'
THAN = 20_000  # byte, đủ cho một yêu cầu dài nhất
DUONG = {}


def _khai(method, path, mo=False):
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


# ---------- Người phía khách ----------
@_khai('GET', '/dt/api/toi', mo=True)
def toi(x):
    return {'user': x.user and {'ten': x.user['ten'], 'ten_dang_nhap': x.user['ten_dang_nhap']}, 'du_an': D.du_an_cua(x.user['id']) if x.user else []}


_khai('POST', '/dt/api/vao', mo=True)(D.vao)
_khai('POST', '/dt/api/ra')(D.ra)
_khai('POST', '/dt/api/doi-mk')(D.doi_mk)
_khai('POST', '/dt/api/moi/xem', mo=True)(M.xem_moi)
_khai('POST', '/dt/api/moi/nhan', mo=True)(M.nhan_moi)


@_khai('GET', '/dt/api/xem')
def xem(x):
    """?da=<mã dự án>&viec=tong|ds|mot|yeu_cau|hop_dong|chi_so|ho_so&b=<json>"""
    return D.xem(x.user, x.q.get('da'), x.q.get('viec'), x.q.get('b'))


@_khai('POST', '/dt/api/bam')
def bam(x):
    """{da, viec: buoc|loi|gui_yc|bo_sung, b}"""
    return D.bam(x.user, x.body.get('da'), x.body.get('viec'), x.body.get('b'))


# ---------- Nhân viên ----------
@route('GET', '/tt/api/doi-tac')
def tinh_trang(x):
    """?da=&dt= : người này đã vào cổng chưa, link còn hạn không. Không được quản lý thì chỉ nhận {duoc: false}."""
    return M.tinh_trang(x, x.q.get('da'), x.q.get('dt'))


@route('POST', '/tt/api/doi-tac/moi')
def moi(x):
    return M.moi(x, x.body.get('da'), x.body.get('dt'))


@route('POST', '/tt/api/doi-tac/cong', vai=('chu',))
def dat_cong(x):
    """{bat}: mở hoặc đóng cổng cho cả công ty. Đóng thì mọi người phía khách bị đăng xuất ngay, link chưa dùng vẫn giữ tới hết hạn."""
    bat = x.body.get('bat') is True
    cai_dat_ht.dat('cong_dt', int(bat))
    if not bat:
        x.db.execute('DELETE FROM dt_phien')
    nen.nhat_ky(x.user['id'], cai_dat_ht.VIEC, 'Mở cổng đối tác' if bat else 'Đóng cổng đối tác, đăng xuất mọi người phía khách')
    return {'mo': bat}


@route('POST', '/tt/api/doi-tac/thu-hoi')
def thu_hoi(x):
    M.thu_hoi(x, x.body.get('da'), x.body.get('dt'))


@route('POST', '/tt/api/doi-tac/tien')
def dat_tien(x):
    return M.dat_tien(x, x.body.get('da'), x.body.get('dt'), x.body.get('bat'))


@route('GET', '/tt/api/doi-tac/xem')
def xem_nhu(x):
    """?da=&dt=&viec=&b= : đúng câu trả lời khách sẽ nhận, chỉ đọc."""
    return M.xem_nhu(x, x.q.get('da'), x.q.get('dt'), x.q.get('viec'), x.q.get('b'))


def khoi_tao():
    D.khoi_tao()
