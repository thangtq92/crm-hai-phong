"""Tệp giao diện của Trung tâm. Phần chung (core.js, bieu-do.js, chung.css, logo) lấy thẳng từ loi/web để hai nơi luôn giống nhau.
Trang gửi gói gộp như trang của dự án, cùng một cách làm (loi/crm/goi.py). Màn ít mở nằm ở gói tải sau (SAU).
Người chưa đăng nhập nhận một trang khác, nhỏ (trang_vao), và chỉ tải được các tệp trong cong_khai(). Mọi tệp còn lại máy chủ đòi phiên.
Gỡ lỗi: đặt biến môi trường CRM_GO_LOI=1 để trang nạp từng tệp gốc."""
import html
import os
import re

from . import goi_thue, man_hinh
from .noi import LOI, nap_loi

goi, nhan, dau_vet = nap_loi('goi_giao_dien', 'goi.py'), nap_loi('nhan_cong_ty', 'nhan.py'), nap_loi('dau_vet', 'dau_vet.py')  # nhan đọc tên do goi_thue đặt lúc nạp

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web')
MIME, MAI, HOI_LAI = goi.MIME, goi.MAI, goi.HOI_LAI
GO_LOI = os.environ.get('CRM_GO_LOI') == '1'
CHUNG = {'/sw.js': 'js/sw.js', '/tt/js/bao-may.js': 'js/bao-may.js', '/tt/js/bao-loi.js': 'js/bao-loi.js', '/tt/js/core.js': 'js/core.js', '/tt/js/noi-lai.js': 'js/noi-lai.js', '/tt/js/bieu-do.js': 'js/bieu-do.js', '/tt/css/chung.css': 'css/chung.css', '/tt/js/cham-nhanh.js': 'js/cham-nhanh.js', '/tt/js/chuong.js': 'js/chuong.js', '/tt/js/thong-tin-toi.js': 'js/thong-tin-toi.js', '/tt/js/ghim.js': 'js/ghim.js', '/tt/css/ghim.css': 'css/ghim.css', '/tt/js/chuc-nang.js': 'js/chuc-nang.js', '/tt/css/chuc-nang.css': 'css/chuc-nang.css', '/tt/css/chuong.css': 'css/chuong.css', '/tt/css/cham-nhanh.css': 'css/cham-nhanh.css', '/tt/js/diem-danh.js': 'js/diem-danh.js', '/tt/css/diem-danh.css': 'css/diem-danh.css', '/tt/js/nhac-diem-danh.js': 'js/nhac-diem-danh.js', '/tt/css/nhac-diem-danh.css': 'css/nhac-diem-danh.css', '/tt/js/phong-to.js': 'js/phong-to.js', '/tt/css/phong-to.css': 'css/phong-to.css', '/tt/js/theo-doi.js': 'js/theo-doi.js', '/tt/js/huong-dan.js': 'js/huong-dan.js', '/tt/js/cot.js': 'js/cot.js', '/tt/js/loc-hinh.js': 'js/loc-hinh.js', '/tt/css/loc-hinh.css': 'css/loc-hinh.css', '/tt/js/tam.js': 'js/tam.js', '/tt/css/ten-gon.css': 'css/ten-gon.css', '/tt/css/tam.css': 'css/tam.css', '/tt/js/chuyen-dong.js': 'js/chuyen-dong.js', '/tt/css/chuyen-dong.css': 'css/chuyen-dong.css', '/tt/css/cot.css': 'css/cot.css', '/tt/js/khung-app.js': 'js/khung-app.js', '/tt/js/phong-anh.js': 'js/phong-anh.js', '/tt/css/khung-app.css': 'css/khung-app.css',
         **{f'/tt/js/{t}.js': f'js/{t}.js' for t in ('ban-do', 'ban-do-3d', 'ban-do-canh', 'ban-do-dia', 'anh-dong', 'trao-doi', 'chuong-viec', 'keo-tai', 'o-tep')}, '/tt/css/ban-do.css': 'css/ban-do.css', '/tt/css/o-tep.css': 'css/o-tep.css', '/tt/js/kiem-so-chung.js': 'js/kiem-so-chung.js', '/tt/css/kiem-so.css': 'css/kiem-so.css',  # chỉ ban-do.js, chuong.js nằm trong trang, phần còn lại tải khi mở màn
         # Xưởng ấn phẩm của dự án Dịch vụ, mở ở Phòng Marketing, Phòng Media (phong-marketing.js nạp khi mở thẻ)
         **{f'/tt/js/{t}.js': f'js/{t}.js' for t in ('dv-em', 'dv-mkt-chung', 'dv-tc-chung', 'dv-tc-chu', 'dv-tc-gui', 'dv-an-pham', 'dv-an-pham-dat', 'dv-an-pham-mot')}, **{f'/tt/css/{t}.css': f'css/{t}.css' for t in ('dich-vu', 'dv-marketing', 'dv-tro-ly-cm', 'dv-an-pham')},
         **{f'/tt/img/{t}.png': f'img/{t}.png' for t in ('logo-trang', 'bieu-tuong-trang', 'logo', 'icon-180', 'icon-192', 'icon-512')},
         '/tt/img/ban-do-dat.jpg': 'img/ban-do-dat.jpg', '/tt/img/ban-do-cao.png': 'img/ban-do-cao.png', '/favicon.ico': 'img/icon-192.png'}
CSS = ('chung.css', 'tam.css', 'ten-gon.css', 'trung-tam.css', 'tong-quan.css', 'bao-sang.css', 'du-an.css', 'khach-thue.css', 'so-cuu.css', 'goi-thue.css', 'gioi-thieu.css', 'so-loi.css', 'khoa-ket-noi.css', 'khach-web.css', 'loc-da.css', 'phong-marketing.css', 'phong-quang-cao.css', 'so-yeu-cau.css', 'yc-nv.css', 'phong-claude.css', 'lo-trinh.css', 'van-hanh.css', 'dieu-hanh.css', 'dac-ta.css', 'hoi-dong.css', 'bo-nao.css', 'bo-nao-canh.css', 'bo-nao-duong.css', 'suc-khoe.css', 'hieu-nang.css', 'cai-tien.css', 'o-dau.css', 'su-dung.css', 'cham-nhanh.css', 'diem-danh.css', 'nhac-diem-danh.css', 'ghim.css', 'chuc-nang.css', 'chuong.css', 'thong-bao.css', 'gui-tin.css', 'cot.css', 'muc-tieu.css', 'mt-cay.css', 'viec.css', 'viec-ngay.css', 'trang-toi.css', 'tin-tuc.css', 'chuyen-dong.css', 'loc-hinh.css', 'khung-app.css', 'kiem-so.css', 'ns-chung.css', 'o-tep.css', 'ns-ho-so.css', 'ns-cham-cong.css', 'ns-don-tu.css', 'ns-bang-cong.css', 'ns-xep-ca.css', 'ns-luong.css', 'ns-loi.css', 'ns-diem.css', 'cai-dat-trang-toi.css', 'cai-dat-tin-tuc.css', 'noi-chuyen.css')
JS = ('bao-loi.js', 'core.js', 'noi-lai.js', 'khung-app.js', 'chuyen-dong.js', 'bieu-do.js', 'tam.js', 'huong-dan.js', 'theo-doi.js', 'loc-hinh.js', 'muc-tieu.js', 'mt-chung.js', 'mt-dat.js', 'mt-cay.js', 'mt-chi-tiet.js', 'mt-ra.js', 'giao-viec.js', 'viec-ket.js', 'viec-phieu.js', 'viec-giao.js', 'viec-bang.js', 'viec-phan-hoi.js', 'viec-ngay.js', 'viec-mau.js', 'noi-chuyen.js', 'trang-toi.js', 'vinh-danh.js', 'tin-tuc.js', 'tong-quan.js', 'bao-sang.js', 'ban-do.js', 'van-phong.js', 'bo-nao-the.js', 'bo-nao-kieu.js', 'bo-nao-duong.js', 'bo-nao-tra.js', 'bo-nao.js', 'nhan-su.js', 'nhat-ky.js', 'so-loi.js', 'xem-tu-xa.js', 'khoa-ket-noi-buoc.js', 'khoa-ket-noi-noi.js', 'khoa-ket-noi.js', 'yc-form.js', 'yc-nv.js', 'yc-anh.js', 'yc-phieu.js', 'yc-sua.js', 'yc-lich-su.js', 'yc-giao-doi.js', 'yc-tu-giao.js', 'yc-duyet.js', 'so-yeu-cau.js', 'phong-claude-hop.js', 'phong-claude-canh.js', 'phong-claude-bang.js', 'phong-claude.js', 'pl-the.js', 'pl-nhip.js', 'pl-dau-vao.js', 'phong-lap-trinh.js', 'van-hanh.js', 'dieu-hanh.js', 'van-phong-ai.js', 'lo-trinh.js', 'dac-ta-hop.js', 'hoi-dong.js', 'dac-ta.js', 'len-ban.js', 'golive.js', 'on-dinh.js', 'cau-truc.js', 'cau-truc-du-an.js', 'cau-truc-mang.js', 'cau-truc-tep.js', 'cau-truc-sua.js', 'cau-truc-ke-hoach.js', 'suc-khoe-viec.js', 'suc-khoe.js', 'suc-khoe-bang.js', 'bao-mat.js', 'hieu-nang.js', 'so-that.js', 'cai-tien.js', 'o-dau.js', 'kiem-so-chung.js', 'kiem-so.js', 'da-nhanh.js', 'du-an-dv.js', 'du-an-ds.js', 'du-an.js', 'goi-y-thue.js', 'goi-thue.js', 'so-cuu.js', 'khach-thue.js', 'gioi-thieu-hop.js', 'gioi-thieu.js', 'khach-web-ma.js', 'khach-web-noi.js', 'khach-web.js', 'loc-da.js', 'phong-quang-cao.js', 'pmk-buoc.js', 'phong-marketing.js', 'ns-chung.js', 'ns-loi.js', 'ns-de-nghi-ca.js', 'ns-chuc-danh.js', 'o-tep.js', 'ns-ho-so.js', 'ns-khong-dung.js', 'ns-cham-cong.js', 'ns-don-tu.js', 'ns-bang-cong.js', 'ns-xep-ca.js', 'ns-ngoai-gio.js', 'ns-diem-ve.js', 'ns-diem-phieu.js', 'ns-diem-cai.js', 'ns-diem.js', 'ns-luong.js', 'cham-nhanh.js', 'thong-tin-toi.js', 'diem-danh.js', 'nhac-diem-danh.js', 'ghim.js', 'chuc-nang.js', 'phong-anh.js', 'bao-may.js', 'chuong.js', 'trao-doi.js', 'thong-bao.js', 'gui-tin.js', 'theo-doi-tin.js', 'sao-luu.js', 'roi-di.js', 'cai-dat-trang-toi.js', 'cai-dat-tin-bao.js', 'cai-dat-tin-tuc.js', 'cai-dat-tro-ly.js', 'cai-dat-ht.js', 'cua-vao.js', 'khoi-dong.js')
# ten-gon.js chỉ màn của dự án gọi nên không nạp ở đây, css của nó thì trao-doi dùng
# Gói tải sau, luật như SAU ở loi/crm/giao_dien.py. Tên ở đây là tên tệp js và css
SAU = {'thong-tin': ('thong-tin-toi',), 'loc-hinh': ('loc-hinh', 'theo-doi'), 'phong-anh': ('phong-anh',), 'diem-danh': ('diem-danh',), 'nhac-diem-danh': ('nhac-diem-danh',), 'ghim': ('ghim',), 'chuc-nang': ('chuc-nang',), 'noi-chuyen': ('noi-chuyen',), 'trang-toi': ('trang-toi', 'vinh-danh', 'tin-tuc'), 'nhan-su': ('nhan-su', 'ns-chuc-danh', 'o-tep', 'ns-ho-so', 'ns-luong'), 'cong': ('ns-loi', 'ns-de-nghi-ca', 'ns-khong-dung', 'ns-cham-cong', 'ns-don-tu', 'ns-bang-cong', 'ns-xep-ca', 'ns-ngoai-gio'), 'thu-hang': ('ns-diem-ve', 'ns-diem-phieu', 'ns-diem-cai', 'ns-diem'), 'du-an': ('da-nhanh', 'du-an-dv', 'du-an-ds', 'du-an', 'goi-y-thue', 'goi-thue', 'so-cuu', 'khach-thue'),
       'gioi-thieu': ('gioi-thieu-hop', 'gioi-thieu'), 'khach-web': ('khach-web-ma', 'khach-web-noi', 'khach-web'), 'phong-marketing': ('loc-da', 'phong-quang-cao', 'pmk-buoc', 'phong-marketing'), 'yeu-cau': ('yc-form', 'yc-nv'), 'phong-lap-trinh': ('so-loi', 'xem-tu-xa', 'khoa-ket-noi-buoc', 'khoa-ket-noi-noi', 'khoa-ket-noi', 'yc-anh', 'yc-phieu', 'yc-sua', 'yc-lich-su', 'yc-giao-doi', 'yc-tu-giao', 'yc-duyet', 'so-yeu-cau', 'phong-claude-hop', 'phong-claude-canh', 'phong-claude-bang', 'phong-claude', 'pl-the', 'pl-nhip', 'pl-dau-vao', 'phong-lap-trinh', 'van-hanh', 'van-phong-ai', 'lo-trinh', 'dac-ta-hop', 'hoi-dong', 'dac-ta', 'cau-truc', 'cau-truc-du-an', 'cau-truc-mang', 'cau-truc-tep', 'cau-truc-sua', 'cau-truc-ke-hoach'), 'he-thong': ('nhat-ky', 'su-dung', 'len-ban', 'golive', 'on-dinh', 'suc-khoe-viec', 'suc-khoe', 'suc-khoe-bang', 'bao-mat', 'hieu-nang', 'so-that', 'cai-tien', 'o-dau'), 'kiem-so': ('kiem-so-chung', 'kiem-so'), 'viec': ('viec', 'muc-tieu', 'mt-chung', 'mt-dat', 'mt-cay', 'mt-chi-tiet', 'mt-ra', 'giao-viec', 'viec-ket', 'viec-phieu', 'viec-giao', 'viec-bang', 'viec-phan-hoi', 'viec-ngay', 'viec-mau', 'gui-tin', 'theo-doi-tin', 'van-phong'),  # Văn phòng dùng MT.so để viết số mục tiêu
        'dieu-hanh': ('dieu-hanh',), 'tong-quan': ('tong-quan',), 'bao-sang': ('bao-sang',), 'ban-do': ('ban-do',), 'bo-nao': ('bo-nao-the', 'bo-nao-canh', 'bo-nao-kieu', 'bo-nao-duong', 'bo-nao-tra', 'bo-nao'), 'thong-bao': ('thong-bao', 'cai-dat-trang-toi', 'cai-dat-tin-bao', 'cai-dat-tin-tuc', 'cai-dat-tro-ly', 'cai-dat-ht', 'cua-vao', 'sao-luu', 'roi-di')}  # cai-dat-ht dùng App.tbPhan của thong-bao
HAM_SAU = {'thong-tin-toi': ('doiMatKhau', 'thongTinToi'), 'ghim': ('ghimMenu',), 'chuc-nang': ('chucNang',), 'phong-anh': ('phongAnh',), 'thong-bao': ('mayDangVao',), 'loc-hinh': ('bietNguoi',), 'yc-form': ('ycForm',), 'diem-danh': ('diemDanh',), 'nhac-diem-danh': ('nhacDiemDanh',)}  # hàm màn khác gọi, luật như loi/crm/giao_dien.py
# Mở xong vài giây thì tải ngầm sẵn gói của các màn người này được vào. Mạng yếu thì thôi (App.taiTruoc tự xét)
_TAI_NGAM = """App.bietNguoi([]); // hình trong bộ lọc tải ngay sau gói đầu, không bắt trang chờ
if (!QT && (!location.hash || location.hash.startsWith('#trang-toi'))) taiJs(App.pages['trang-toi']._sau).catch(() => { }); // màn đầu của khu làm việc
if (QT && !location.hash) taiJs(App.pages['tong-quan']._sau).catch(() => { }); // màn đầu của khu quản trị, tải cùng lúc với lần hỏi đầu tiên
addEventListener('load', () => setTimeout(() => {
  if (!App.me || !App.pages.chon) return;
  const can = new Set(manKhu().map(i => App.pages[i]._sau)); for (const u of _goiSau) if (!can.has(u)) _goiSau.delete(u);
  App.taiTruoc?.();
}, 4000));
"""
_kho, _noi_chat = {}, []  # đường dẫn -> (dấu, Phan); [(dòng đầu, tệp)] trong gói Chat
# Màn Chat nội bộ dùng chung cho Trung tâm và mọi dự án nên không nằm trong gói của trang nào. Các tệp của nó gửi chung một lượt, đúng thứ tự cần nhau; thêm tệp trao-doi-*.js thì khai ở đây
GOI_CHAT = '/tt/js/trao-doi-goi.js'
CHAT = tuple(f'/tt/js/trao-doi-{t}.js' for t in ('ve', 'luu', 'soan', 'hop', 'giao', 'nhom', 'lenh', 'ds', 'cu-chi', 'man'))
VAO_CSS, VAO_JS = ('vao.css', 'dang-nhap.css'), ('vao.js', 'dang-nhap.js')
_CONG_KHAI = {'/tt/app.webmanifest', '/sw.js', '/favicon.ico', '/tt/css/vao.css', '/tt/js/doi-tac.js', '/tt/css/doi-tac.css', '/tt/js/canh-cang.js', '/tt/js/canh-cang-3d.js', *(f'/tt/img/{t}.png' for t in ('logo-trang', 'bieu-tuong-trang', 'logo', 'icon-180', 'icon-192', 'icon-512'))}
if GO_LOI:
    _CONG_KHAI |= {*(f'/tt/css/{t}' for t in VAO_CSS), *(f'/tt/js/{t}' for t in VAO_JS)}


def cong_khai(d):
    """Tệp người chưa đăng nhập được tải: đủ để hiện trang đăng nhập của nhân viên, của cổng đối tác, logo, và ảnh xem trước khi gửi link."""
    return d in _CONG_KHAI or d.startswith(('/tt/img/xem-', '/tt/goi/vao-'))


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
    if not GO_LOI and d.endswith(('.js', '.css')) and not d.startswith('/huong-dan/'):
        data = (goi.gon_ma.js if d.endswith('.js') else goi.gon_ma.css)(data.decode('utf-8-sig')).encode()
    return goi.Phan(data, mime)


def lay(d, q=''):
    """(Phan, cách giữ) theo đường dẫn /tt/..., None nếu không có. Tự đọc lại khi tệp đổi."""
    if d.startswith('/tt/goi/'):
        f = (_vao if d.startswith('/tt/goi/vao-') else _bo).goi(d)
        return (f, HOI_LAI if 'le-' in d else MAI) if f else None
    tep = _duong(d)
    if not tep:
        return None
    try:
        dau, cu = tuple(goi.dau(_duong(t)) for t in CHAT) if d == GOI_CHAT else goi.dau(tep), _kho.get(d)
        if d == GOI_CHAT and (not cu or cu[0] != dau):
            chu, noi_ = goi.gop_js([(t, _doc(t)) for t in CHAT])
            _noi_chat[:] = [(d_ + 1, t) for d_, t in noi_]  # dòng đầu của gói là 'use strict'
            cu = _kho[d] = (dau, goi.Phan(chu.encode(), MIME['.js']))
        elif not cu or cu[0] != dau:
            with open(tep, 'rb') as f:
                cu = _kho[d] = (dau, _phan(d, f.read(), MIME[os.path.splitext(tep)[1].lower()]))
    except OSError:
        return None
    return cu[1], MAI if q == 'v=' + cu[1].the[1:-1] else HOI_LAI


def _doc(d):
    with open(_duong(d), encoding='utf-8-sig') as f:
        return nhan.doi(f.read())


def _trang_goc(ds_css=CSS, ds_js=JS):
    co = lambda kieu, ds: [d for t in ds if os.path.isfile(_duong(d := f'/tt/{kieu}/{t}'))]
    css = ''.join(f'<link rel="stylesheet" href="{d}">\n' for d in co('css', ds_css))
    js = ''.join(f'<script src="{d}"></script>\n' for d in co('js', ds_js))
    return nhan.doi(f"""<!doctype html>
<html lang="vi" data-ma="tt"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="#102b4f">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="CRM Hải Phong">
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


_CHUNG_BO = dict(doc=_doc, moc=lambda d: goi.dau(_duong(d)), phu=lambda: (goi.dau(_duong(d)) for d in _ANH), anh=_anh_ma,
                 chu_quyen=f"© {nhan.doi('Hải Phong Global')}. Mã nguồn có bản quyền. Cấm sao chép, dịch ngược, đưa vào máy AI để phân tích hay huấn luyện.")
_bo = goi.BoGoi(trang=_trang_goc, sau=lambda: SAU, ham=HAM_SAU, dau_goi='/tt/goi/', cuoi=_TAI_NGAM, **_CHUNG_BO)
_vao = goi.BoGoi(trang=lambda: _trang_goc(VAO_CSS, VAO_JS), sau=dict, dau_goi='/tt/goi/vao-', **_CHUNG_BO)  # trang đăng nhập
ban, so_lieu = _bo.ban, _bo.so_lieu


def anh_xem(ten):
    f = None if nhan.RIENG else lay(d := f'/tt/img/{ten}.jpg')  # ảnh vẽ sẵn có logo gốc
    return f'{d}?v={f[0].the[1:-1]}' if f else ''


def _them_the(s, man, goc_, duong):
    return s.replace(nhan.doi('<title>CRM Hải Phong</title>').encode(), nhan.doi(man_hinh.dau(man, goc_, duong, anh_xem)).encode(), 1)


def trang(man='', goc_='', duong='/'):
    """Trang khung, thẻ tên và ảnh đại diện theo màn đang được mở."""
    return _them_the(_trang_goc().encode() if GO_LOI else _bo.trang().data, man, goc_, duong)


def trang_vao(man='', goc_='', duong='/'):
    """Trang của người chưa đăng nhập: cùng thẻ tên, ảnh như trang khung, mã thì chỉ có phần đăng nhập."""
    s = _trang_goc(VAO_CSS, VAO_JS).encode() if GO_LOI else _vao.trang().data
    return _them_the(s, man, goc_, duong)


def trang_the(man, goc_, duong):
    """Trang cho máy xem trước link: có thẻ tên, ảnh, không có mã nào."""
    return _them_the(nhan.doi('<!doctype html>\n<html lang="vi"><head><meta charset="utf-8"><title>CRM Hải Phong</title></head><body></body></html>').encode(), man, goc_, duong)


def trang_chan(ma, cho):
    """Trang của người bị chặn ở cửa. Kiểu nằm ngay trong trang vì các tệp khác cũng bị chặn."""
    lau = f'Thử lại sau {max(1, round(cho / 60))} phút. ' if cho else ''
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no"><meta name="robots" content="noindex,nofollow"><title>Chưa mở được</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;padding:20px;box-sizing:border-box;background:#102b4f;color:#1c2a41;font:16px/1.55 "Segoe UI",system-ui,sans-serif}}main{{max-width:360px;padding:30px;border-radius:16px;background:#fff;text-align:center}}h1{{margin:0 0 8px;font-size:21px}}p{{margin:0;color:#586680}}b{{display:inline-block;margin-top:16px;padding:8px 18px;border-radius:10px;background:#eaf1f9;color:#102b4f;font:700 20px/1.3 Consolas,monospace;letter-spacing:.12em}}</style></head>
<body><main><h1>Chưa mở được trang này</h1><p>{lau}Nếu bạn là người của công ty hoặc khách của dự án, đọc mã dưới đây cho người phụ trách.</p><b>{ma}</b></main></body></html>""".encode()


def noi_goc(ma, dong):
    """Dòng này của gói nằm ở tệp nào, dòng mấy trong mã gốc (Sổ lỗi dùng)."""
    if ma == GOI_CHAT.rsplit('/', 1)[1]:
        return goi.tim_dong(_noi_chat, dong)
    return (_vao if ma.startswith('vao-') else _bo).noi_goc(ma.removeprefix('vao-'), dong)


def trang_bao(tieu, mo, nut, tu_lai=0):
    e = html.escape
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no"><meta name="robots" content="noindex,nofollow">
{f'<meta http-equiv="refresh" content="{tu_lai}">' if tu_lai else ''}<title>{e(tieu)}</title><link rel="stylesheet" href="/tt/css/vao.css"></head>
<body><main class="cong"><div><img class="cong-logo" src="/tt/img/logo-trang.png" alt="{e(nhan.doi('Hải Phong Global'))}">
<div class="cong-hop"><h1>{e(tieu)}</h1><p class="mo">{e(mo)}</p><a class="nut chinh to" href="{e(nut[0])}">{e(nut[1])}</a></div></div></main></body></html>""".encode()
