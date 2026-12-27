"""Tệp giao diện của Trung tâm. Phần chung (core.js, bieu-do.js, chung.css, logo) lấy thẳng từ loi/web để hai nơi luôn giống nhau."""
import gzip
import hashlib
import html
import os
import re

from .nen import LOI

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web')
MIME = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png',
        '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.json': 'application/json; charset=utf-8'}
CHUNG = {'/tt/js/bao-loi.js': 'js/bao-loi.js', '/tt/js/core.js': 'js/core.js', '/tt/js/bieu-do.js': 'js/bieu-do.js', '/tt/css/chung.css': 'css/chung.css', '/tt/js/cham-nhanh.js': 'js/cham-nhanh.js', '/tt/js/chuong.js': 'js/chuong.js', '/tt/css/chuong.css': 'css/chuong.css', '/tt/css/cham-nhanh.css': 'css/cham-nhanh.css', '/tt/js/diem-danh.js': 'js/diem-danh.js', '/tt/css/diem-danh.css': 'css/diem-danh.css', '/tt/js/phong-to.js': 'js/phong-to.js', '/tt/css/phong-to.css': 'css/phong-to.css', '/tt/js/theo-doi.js': 'js/theo-doi.js', '/tt/js/huong-dan.js': 'js/huong-dan.js', '/tt/js/cot.js': 'js/cot.js', '/tt/css/cot.css': 'css/cot.css',
         **{f'/tt/js/{t}.js': f'js/{t}.js' for t in ('ban-do', 'ban-do-3d', 'ban-do-canh', 'ban-do-dia', 'anh-dong', 'trao-doi')}, '/tt/css/ban-do.css': 'css/ban-do.css', '/tt/js/kiem-so-chung.js': 'js/kiem-so-chung.js', '/tt/css/kiem-so.css': 'css/kiem-so.css',  # chỉ ban-do.js nằm trong trang, phần còn lại tải khi mở màn
         **{f'/tt/img/{t}.png': f'img/{t}.png' for t in ('logo-trang', 'bieu-tuong-trang', 'logo', 'icon-180', 'icon-192', 'icon-512')},
         '/tt/img/ban-do-dat.jpg': 'img/ban-do-dat.jpg', '/tt/img/ban-do-cao.png': 'img/ban-do-cao.png', '/favicon.ico': 'img/icon-192.png'}
CSS = ('chung.css', 'trung-tam.css', 'du-an.css', 'so-loi.css', 'suc-khoe.css', 'su-dung.css', 'cham-nhanh.css', 'diem-danh.css', 'chuong.css', 'thong-bao.css', 'phong-to.css', 'cot.css', 'kiem-so.css', 'ns-chung.css', 'ns-ho-so.css', 'ns-cham-cong.css', 'ns-don-tu.css', 'ns-bang-cong.css', 'ns-luong.css', 'ns-loi.css', 'dang-nhap.css')
JS = ('bao-loi.js', 'core.js', 'bieu-do.js', 'phong-to.js', 'huong-dan.js', 'theo-doi.js', 'cot.js', 'tong-quan.js', 'ban-do.js', 'van-phong.js', 'nhan-su.js', 'nhat-ky.js', 'so-loi.js', 'golive.js', 'suc-khoe.js', 'kiem-so-chung.js', 'kiem-so.js', 'du-an.js', 'ns-chung.js', 'ns-loi.js', 'ns-ho-so.js', 'ns-cham-cong.js', 'ns-don-tu.js', 'ns-bang-cong.js', 'ns-luong.js', 'cham-nhanh.js', 'diem-danh.js', 'chuong.js', 'trao-doi.js', 'thong-bao.js', 'sao-luu.js', 'cai-dat-ht.js', 'canh-cang.js', 'dang-nhap.js', 'khoi-dong.js')
_kho = {}


class F:
    def __init__(self, tep, moc):
        with open(tep, 'rb') as f:
            self.data = f.read()
        self.moc, self.mime = moc, MIME[os.path.splitext(tep)[1].lower()]
        self.the = hashlib.sha256(self.data).hexdigest()[:16]
        self.nen = gzip.compress(self.data, 6) if self.mime.startswith('text') else None


def lay(d):
    """Tệp theo đường dẫn /tt/..., None nếu không có. Tự đọc lại khi tệp đổi."""
    if d in CHUNG:
        tep = os.path.join(LOI, 'web', *CHUNG[d].split('/'))
    elif re.fullmatch(r'/tt/(js|css|img)/[a-z0-9][a-z0-9-]*\.(js|css|png|jpg|webp|svg)', d):
        tep = os.path.join(WEB, *d.split('/')[2:])
    else:
        return None
    try:
        s = os.stat(tep)
        moc = (s.st_mtime_ns, s.st_size)
        f = _kho.get(d)
        if not f or f.moc != moc:
            f = _kho[d] = F(tep, moc)
        return f
    except OSError:
        return None


def trang():
    def co(kieu, ds):
        return [(f'/tt/{kieu}/{t}', f.the) for t in ds if (f := lay(f'/tt/{kieu}/{t}'))]
    css = ''.join(f'<link rel="stylesheet" href="{d}?v={v}">\n' for d, v in co('css', CSS))
    js = ''.join(f'<script src="{d}?v={v}"></script>\n' for d, v in co('js', JS))
    return f"""<!doctype html>
<html lang="vi" data-ma="tt"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#102b4f">
<title>CRM Hải Phong</title>
<link rel="icon" href="/tt/img/icon-192.png"><link rel="apple-touch-icon" href="/tt/img/icon-180.png">
{css}</head><body>
<div id="app"><main class="mo-dau" role="status" aria-label="Đang mở"><img src="/tt/img/logo-trang.png" alt="Hải Phong Global" width="220" height="59"><i></i></main></div>
<div id="toast" popover="manual" role="status" aria-live="polite"></div>
{js}</body></html>""".encode()


def ban():
    return hashlib.sha256(trang()).hexdigest()[:8]


def so_lieu():
    ds = [f for k, d in (('css', CSS), ('js', JS)) for t in d if (f := lay(f'/tt/{k}/{t}'))]
    return {'tep_dau': sum(len(f.nen or f.data) for f in ds), 'tep_sau': 0, 'tep_goc': sum(len(f.data) for f in ds)}


def trang_bao(tieu, mo, nut, tu_lai=0):
    e = html.escape
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
{f'<meta http-equiv="refresh" content="{tu_lai}">' if tu_lai else ''}<title>{e(tieu)}</title><link rel="stylesheet" href="/tt/css/chung.css"></head>
<body><main class="cong"><div><img class="cong-logo" src="/tt/img/logo-trang.png" alt="Hải Phong Global">
<div class="cong-hop"><h1>{e(tieu)}</h1><p class="mo">{e(mo)}</p><a class="nut chinh to" href="{e(nut[0])}">{e(nut[1])}</a></div></div></main></body></html>""".encode()
