"""Tệp giao diện của Trung tâm. Phần chung (core.js, bieu-do.js, chung.css, logo) lấy thẳng từ loi/web để hai nơi luôn giống nhau.
Trang gửi gói gộp như trang của dự án, cùng một cách làm (loi/crm/goi.py). Màn ít mở nằm ở gói tải sau (SAU).
Gỡ lỗi: đặt biến môi trường CRM_GO_LOI=1 để trang nạp từng tệp gốc."""
import html
import importlib.util
import os
import re

from . import goi_thue, man_hinh
from .nen import LOI

# Nạp đúng một tệp, không nạp gói crm của dự án
def _nap(ten, tep):
    s = importlib.util.spec_from_file_location(ten, os.path.join(LOI, 'crm', tep))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


goi, nhan = _nap('goi_giao_dien', 'goi.py'), _nap('nhan_cong_ty', 'nhan.py')  # nhan đọc tên do goi_thue đặt lúc nạp

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web')
MIME, MAI, HOI_LAI = goi.MIME, goi.MAI, goi.HOI_LAI
GO_LOI = os.environ.get('CRM_GO_LOI') == '1'
CHUNG = {'/sw.js': 'js/sw.js', '/tt/js/bao-may.js': 'js/bao-may.js', '/tt/js/bao-loi.js': 'js/bao-loi.js', '/tt/js/core.js': 'js/core.js', '/tt/js/noi-lai.js': 'js/noi-lai.js', '/tt/js/bieu-do.js': 'js/bieu-do.js', '/tt/css/chung.css': 'css/chung.css', '/tt/js/cham-nhanh.js': 'js/cham-nhanh.js', '/tt/js/chuong.js': 'js/chuong.js', '/tt/js/thong-tin-toi.js': 'js/thong-tin-toi.js', '/tt/css/chuong.css': 'css/chuong.css', '/tt/css/cham-nhanh.css': 'css/cham-nhanh.css', '/tt/js/diem-danh.js': 'js/diem-danh.js', '/tt/css/diem-danh.css': 'css/diem-danh.css', '/tt/js/phong-to.js': 'js/phong-to.js', '/tt/css/phong-to.css': 'css/phong-to.css', '/tt/js/theo-doi.js': 'js/theo-doi.js', '/tt/js/huong-dan.js': 'js/huong-dan.js', '/tt/js/cot.js': 'js/cot.js', '/tt/js/tam.js': 'js/tam.js', '/tt/css/tam.css': 'css/tam.css', '/tt/js/chuyen-dong.js': 'js/chuyen-dong.js', '/tt/css/chuyen-dong.css': 'css/chuyen-dong.css', '/tt/css/cot.css': 'css/cot.css',
         **{f'/tt/js/{t}.js': f'js/{t}.js' for t in ('ban-do', 'ban-do-3d', 'ban-do-canh', 'ban-do-dia', 'anh-dong', 'trao-doi', 'chuong-viec')}, '/tt/css/ban-do.css': 'css/ban-do.css', '/tt/js/kiem-so-chung.js': 'js/kiem-so-chung.js', '/tt/css/kiem-so.css': 'css/kiem-so.css',  # chỉ ban-do.js, chuong.js nằm trong trang, phần còn lại tải khi mở màn
         **{f'/tt/img/{t}.png': f'img/{t}.png' for t in ('logo-trang', 'bieu-tuong-trang', 'logo', 'icon-180', 'icon-192', 'icon-512')},
         '/tt/img/ban-do-dat.jpg': 'img/ban-do-dat.jpg', '/tt/img/ban-do-cao.png': 'img/ban-do-cao.png', '/favicon.ico': 'img/icon-192.png'}
CSS = ('chung.css', 'tam.css', 'trung-tam.css', 'tong-quan.css', 'du-an.css', 'khach-thue.css', 'goi-thue.css', 'so-loi.css', 'bo-nao.css', 'bo-nao-canh.css', 'bo-nao-duong.css', 'suc-khoe.css', 'hieu-nang.css', 'cai-tien.css', 'su-dung.css', 'cham-nhanh.css', 'diem-danh.css', 'chuong.css', 'thong-bao.css', 'gui-tin.css', 'phong-to.css', 'cot.css', 'muc-tieu.css', 'mt-cay.css', 'viec.css', 'trang-toi.css', 'chuyen-dong.css', 'kiem-so.css', 'ns-chung.css', 'ns-ho-so.css', 'ns-cham-cong.css', 'ns-don-tu.css', 'ns-bang-cong.css', 'ns-luong.css', 'ns-loi.css', 'cai-dat-trang-toi.css', 'dang-nhap.css')
JS = ('bao-loi.js', 'core.js', 'noi-lai.js', 'chuyen-dong.js', 'bieu-do.js', 'tam.js', 'huong-dan.js', 'theo-doi.js', 'muc-tieu.js', 'mt-chung.js', 'mt-dat.js', 'mt-cay.js', 'mt-chi-tiet.js', 'mt-ra.js', 'giao-viec.js', 'viec-phieu.js', 'viec-giao.js', 'viec-bang.js', 'viec-phan-hoi.js', 'viec-mau.js', 'trang-toi.js', 'vinh-danh.js', 'tong-quan.js', 'ban-do.js', 'van-phong.js', 'bo-nao-the.js', 'bo-nao-kieu.js', 'bo-nao-duong.js', 'bo-nao-tra.js', 'bo-nao.js', 'nhan-su.js', 'nhat-ky.js', 'so-loi.js', 'golive.js', 'suc-khoe.js', 'hieu-nang.js', 'cai-tien.js', 'kiem-so-chung.js', 'kiem-so.js', 'da-nhanh.js', 'du-an-dv.js', 'du-an.js', 'goi-thue.js', 'khach-thue.js', 'ns-chung.js', 'ns-loi.js', 'ns-chuc-danh.js', 'ns-ho-so.js', 'ns-khong-dung.js', 'ns-cham-cong.js', 'ns-don-tu.js', 'ns-bang-cong.js', 'ns-luong.js', 'cham-nhanh.js', 'thong-tin-toi.js', 'diem-danh.js', 'bao-may.js', 'chuong.js', 'trao-doi.js', 'thong-bao.js', 'gui-tin.js', 'theo-doi-tin.js', 'sao-luu.js', 'cai-dat-trang-toi.js', 'cai-dat-tro-ly.js', 'cai-dat-ht.js', 'dang-nhap.js', 'khoi-dong.js')
# Gói tải sau, luật như SAU ở loi/crm/giao_dien.py. Tên ở đây là tên tệp js và css
SAU = {'thong-tin': ('thong-tin-toi',), 'trang-toi': ('trang-toi', 'vinh-danh'), 'nhan-su': ('nhan-su', 'ns-chuc-danh', 'ns-ho-so', 'ns-luong'), 'cong': ('ns-loi', 'ns-khong-dung', 'ns-cham-cong', 'ns-don-tu', 'ns-bang-cong'), 'du-an': ('da-nhanh', 'du-an-dv', 'du-an', 'goi-thue', 'khach-thue'),
       'he-thong': ('nhat-ky', 'su-dung', 'so-loi', 'golive', 'suc-khoe', 'hieu-nang', 'cai-tien'), 'kiem-so': ('kiem-so-chung', 'kiem-so'), 'viec': ('viec', 'muc-tieu', 'mt-chung', 'mt-dat', 'mt-cay', 'mt-chi-tiet', 'mt-ra', 'giao-viec', 'viec-phieu', 'viec-giao', 'viec-bang', 'viec-phan-hoi', 'viec-mau', 'gui-tin', 'theo-doi-tin', 'van-phong'),  # Văn phòng dùng MT.so để viết số mục tiêu
        'tong-quan': ('tong-quan',), 'ban-do': ('ban-do',), 'bo-nao': ('bo-nao-the', 'bo-nao-canh', 'bo-nao-kieu', 'bo-nao-duong', 'bo-nao-tra', 'bo-nao'), 'thong-bao': ('thong-bao', 'cai-dat-trang-toi', 'cai-dat-tro-ly', 'cai-dat-ht', 'sao-luu')}  # cai-dat-ht dùng App.tbPhan của thong-bao
HAM_SAU = {'thong-tin-toi': ('doiMatKhau', 'thongTinToi'), 'thong-bao': ('mayDangVao',)}  # hàm màn khác gọi, luật như loi/crm/giao_dien.py
# Mở xong vài giây thì tải ngầm sẵn gói của các màn người này được vào. Mạng yếu thì thôi (App.taiTruoc tự xét)
_TAI_NGAM = """if (!QT && (!location.hash || location.hash.startsWith('#trang-toi'))) taiJs(App.pages['trang-toi']._sau).catch(() => { }); // màn đầu của khu làm việc
if (QT && !location.hash) taiJs(App.pages['tong-quan']._sau).catch(() => { }); // màn đầu của khu quản trị, tải cùng lúc với lần hỏi đầu tiên
addEventListener('load', () => setTimeout(() => {
  if (!App.me || !App.pages.chon) return;
  const can = new Set(manKhu().map(i => App.pages[i]._sau)); for (const u of _goiSau) if (!can.has(u)) _goiSau.delete(u);
  App.taiTruoc?.();
}, 4000));
"""
_kho = {}  # đường dẫn -> (dấu, Phan)
# Màn Chat nội bộ dùng chung cho Trung tâm và mọi dự án nên không nằm trong gói của trang nào. Các tệp của nó gửi chung một lượt, đúng thứ tự cần nhau; thêm tệp trao-doi-*.js thì khai ở đây
GOI_CHAT = '/tt/js/trao-doi-goi.js'
CHAT = tuple(f'/tt/js/trao-doi-{t}.js' for t in ('ve', 'luu', 'soan', 'hop', 'giao', 'nhom', 'lenh', 'ds', 'cu-chi', 'man'))


def _duong(d):
    if d == '/tt/app.webmanifest':
        return os.path.join(WEB, 'trung-tam.webmanifest')
    if d in CHUNG:
        return os.path.join(LOI, 'web', *CHUNG[d].split('/'))
    return os.path.join(WEB, *d.split('/')[2:]) if re.fullmatch(r'/tt/(js|css|img)/[a-z0-9][a-z0-9-]*\.(js|css|png|jpg|webp|svg)', d) else None


def _phan(d, data, mime):
    """Bản của khách thuê: logo, tên công ty đổi theo khách."""
    if nhan.RIENG:
        if svg := nhan.anh('icon-192.png' if d == '/favicon.ico' else d if d.startswith('/tt/img/') else ''):
            return goi.Phan(svg, nhan.SVG)
        if mime.startswith(('text/', 'application/javascript', 'application/manifest')):
            data = nhan.doi(data.decode('utf-8-sig')).encode()
            if 'manifest' in mime:
                data = data.replace(b'image/png', nhan.SVG.encode())
    return goi.Phan(data, mime)


def lay(d, q=''):
    """(Phan, cách giữ) theo đường dẫn /tt/..., None nếu không có. Tự đọc lại khi tệp đổi."""
    if d.startswith('/tt/goi/'):
        f = _bo.goi(d)
        return (f, MAI) if f else None
    tep = _duong(d)
    if not tep:
        return None
    try:
        dau, cu = tuple(goi.dau(_duong(t)) for t in CHAT) if d == GOI_CHAT else goi.dau(tep), _kho.get(d)
        if d == GOI_CHAT and (not cu or cu[0] != dau):
            cu = _kho[d] = (dau, goi.Phan(goi.gop_js([(t, _doc(t)) for t in CHAT]).encode(), MIME['.js']))
        elif not cu or cu[0] != dau:
            with open(tep, 'rb') as f:
                cu = _kho[d] = (dau, _phan(d, f.read(), MIME[os.path.splitext(tep)[1].lower()]))
    except OSError:
        return None
    return cu[1], MAI if q == 'v=' + cu[1].the[1:-1] else HOI_LAI


def _doc(d):
    with open(_duong(d), encoding='utf-8-sig') as f:
        return nhan.doi(f.read())


def _trang_goc():
    co = lambda kieu, ds: [d for t in ds if os.path.isfile(_duong(d := f'/tt/{kieu}/{t}'))]
    css = ''.join(f'<link rel="stylesheet" href="{d}">\n' for d in co('css', CSS))
    js = ''.join(f'<script src="{d}"></script>\n' for d in co('js', JS))
    return nhan.doi(f"""<!doctype html>
<html lang="vi" data-ma="tt"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#102b4f">
<title>CRM Hải Phong</title>
<link rel="manifest" href="/tt/app.webmanifest"><link rel="icon" href="/tt/img/icon-192.png"><link rel="apple-touch-icon" href="/tt/img/icon-180.png">
{css}</head><body>
<div id="app"><main class="mo-dau" role="status" aria-label="Đang mở"><img src="/tt/img/logo-trang.png" alt="Hải Phong Global" width="220" height="59"><i></i></main></div>
<div id="toast" popover="manual" role="status" aria-live="polite"></div>
{js}</body></html>""")


_ANH = tuple(d for d in CHUNG if d.startswith('/tt/img/'))


def _anh_ma():
    """Gắn mã phiên bản vào đường dẫn ảnh để trình duyệt giữ lâu."""
    ma = {d: f[0].the[1:-1] for d in _ANH if (f := lay(d))}
    return lambda chu: re.sub(r'/tt/img/[\w.-]+', lambda m: f'{m[0]}?v={ma[m[0]]}' if m[0] in ma else m[0], chu)


_bo = goi.BoGoi(trang=_trang_goc, doc=_doc, moc=lambda d: goi.dau(_duong(d)), phu=lambda: (goi.dau(_duong(d)) for d in _ANH), anh=_anh_ma, sau=lambda: SAU, ham=HAM_SAU, dau_goi='/tt/goi/', cuoi=_TAI_NGAM)
ban, so_lieu = _bo.ban, _bo.so_lieu


def anh_xem(ten):
    f = None if nhan.RIENG else lay(d := f'/tt/img/{ten}.jpg')  # ảnh vẽ sẵn có logo gốc
    return f'{d}?v={f[0].the[1:-1]}' if f else ''


def trang(man='', goc_='', duong='/'):
    """Trang khung, thẻ tên và ảnh đại diện theo màn đang được mở."""
    s = _trang_goc().encode() if GO_LOI else _bo.trang().data
    return s.replace(nhan.doi('<title>CRM Hải Phong</title>').encode(), nhan.doi(man_hinh.dau(man, goc_, duong, anh_xem)).encode(), 1)


def trang_bao(tieu, mo, nut, tu_lai=0):
    e = html.escape
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
{f'<meta http-equiv="refresh" content="{tu_lai}">' if tu_lai else ''}<title>{e(tieu)}</title><link rel="stylesheet" href="/tt/css/chung.css"></head>
<body><main class="cong"><div><img class="cong-logo" src="/tt/img/logo-trang.png" alt="{e(nhan.doi('Hải Phong Global'))}">
<div class="cong-hop"><h1>{e(tieu)}</h1><p class="mo">{e(mo)}</p><a class="nut chinh to" href="{e(nut[0])}">{e(nut[1])}</a></div></div></main></body></html>""".encode()
