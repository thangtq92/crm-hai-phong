"""Bàn điều hành khách thuê phần mềm, chỉ Chủ hệ thống. Mỗi khách một bản CRM chạy riêng, kho riêng trên cùng máy chủ.
Trung tâm KHÔNG tự khởi tạo và không đọc được dữ liệu của khách: chỉ ghi tệp yêu cầu, chương trình quản trị trên máy chủ (ban-cat/khach/khach-crm) kiểm lại rồi làm và ghi kết quả."""
import datetime as dt
import hashlib
import http.client
import json
import os
import re
import secrets
import socket
import ssl

from . import goi_ban, goi_thue, linh_vuc, nen, tep, tinh_nang
from .api_du_an import _ghi_tep, _ra_json
from .nen import Loi, bay_gio, chen, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen, sua

NOI = os.path.join(os.path.dirname(nen.DU_LIEU), 'khach')
YC = os.path.join(NOI, 'yeu-cau')
_KQ = '/var/lib/crm-khach/_ket-qua'  # quyền root ghi, Trung tâm chỉ đọc
KQ = os.environ.get('HP_KHACH_KQ') or (_KQ if os.path.isdir(_KQ) else os.path.join(NOI, 'ket-qua'))
DUOI = ('haiphongglobal.com',)  # máy chủ có danh sách riêng, đây chỉ để báo sớm
DANH_RIENG = {'www', 'crm', 'demo', 'demo-crm', 'mail', 'email', 'webmail', 'ftp', 'smtp', 'imap', 'pop', 'ns1', 'ns2', 'mx', 'api', 'admin', 'root', 'cpanel', 'autodiscover', 'huong-dan', 'docs', 'vps', 'crm-demo'}
NHAN_TEN = re.compile(r'[a-z](?:[a-z0-9]|-(?!-)){0,22}[a-z0-9]')
MOI = 50
SCHEMA = """CREATE TABLE IF NOT EXISTS khach_thue(
  id INTEGER PRIMARY KEY, ma TEXT NOT NULL UNIQUE, ten TEXT NOT NULL, mien TEXT NOT NULL UNIQUE, goi TEXT NOT NULL, so_nguoi INTEGER NOT NULL, het_han TEXT NOT NULL,
  lien_he TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', yc TEXT NOT NULL DEFAULT '', yc_viec TEXT NOT NULL DEFAULT '', yc_luc TEXT NOT NULL DEFAULT '', tao TEXT NOT NULL)"""


def khoi_tao():
    if not goi_thue.LA_KHACH:
        nen.db().execute(SCHEMA)


# ---------- Trao đổi với chương trình quản trị trên máy chủ ----------
def _doc_kq(ten):
    try:
        with open(os.path.join(KQ, ten + '.json'), encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def may():
    """Máy chủ đã cài phần khởi tạo chưa, đang trống bao nhiêu. {} = chưa cài."""
    return _doc_kq('_may')


def da_khoi_tao(k):
    return _doc_kq(k['ma']).get('trang_thai') not in (None, 'hong')


def _yeu_cau(d, k, viec, them=None, noi=False):
    """Ghi một tệp yêu cầu cho khách k (dict của bảng khach_thue). noi: xếp sau việc đang chờ, máy chủ làm theo thứ tự tên tệp."""
    if not may():
        raise Loi('Máy chủ chưa cài phần khởi tạo khách thuê', 409)
    if not noi and _cho(k) and not _lau(k):  # quá 5 phút coi như yêu cầu thất lạc, cho gửi lại
        raise Loi('Việc trước của khách này đang chạy, chờ xong rồi làm tiếp', 409)
    luc = dt.datetime.now()
    yc = f'{luc:%Y%m%d%H%M%S}-{luc.microsecond:05x}{secrets.token_hex(2)[:3]}'
    os.makedirs(YC, exist_ok=True)
    than = {'yc': yc, 'viec': viec, **{c: k[c] for c in ('ma', 'ten', 'mien', 'goi', 'so_nguoi', 'het_han')}, **goi_ban.cua_khach(k, d), **(them or {})}
    sua(d, 'khach_thue', k['id'], {'yc': yc, 'yc_viec': viec, 'yc_luc': bay_gio()})
    _ghi_tep(os.path.join(YC, yc + '.json'), _ra_json(than))


def _cho(k, kq=None):
    return bool(k.get('yc')) and (_doc_kq(k['ma']) if kq is None else kq).get('yc') != k['yc']


def _lau(k):
    return k['yc_luc'] < nen.lui_ngay(5 / 1440)


def _link(mien):
    """(link gửi cho chủ công ty, phần gửi sang máy chủ). Chỉ gửi dạng băm nên không nơi nào giữ link thật."""
    ma = secrets.token_urlsafe(24)
    het = (dt.datetime.now() + dt.timedelta(days=7)).isoformat(timespec='seconds')
    return f'https://{mien}/#kich-hoat={ma}', {'bam': hashlib.sha256(ma.encode()).hexdigest(), 'bam_het': het}


# ---------- Kiểm tên miền ----------
def _ip_dung(x):
    """Địa chỉ máy chủ: lấy từ máy chủ, chưa cài thì lấy theo tên miền đang mở CRM."""
    ip = may().get('ip')
    if ip:
        return ip
    try:
        return socket.gethostbyname((x.host or '').rsplit(':', 1)[0])
    except (OSError, UnicodeError):
        return ''


def _hoi(mien, kieu):
    try:
        return sorted({r[4][0] for r in socket.getaddrinfo(mien, 443, kieu, socket.SOCK_STREAM)})
    except (OSError, UnicodeError):
        return []


def tach_mien(mien):
    """'hoasen.haiphongglobal.com' -> mã 'hoasen'. Sai thì báo lỗi."""
    mien = str(mien or '').strip().lower().rstrip('.')
    ma, _, duoi = mien.partition('.')
    if duoi not in (may().get('duoi') or DUOI):
        raise Loi(f'Tên miền phải có dạng tenkhach.{DUOI[0]}')
    if not NHAN_TEN.fullmatch(ma):
        raise Loi('Phần đầu tên miền: 2 đến 24 chữ thường không dấu, số, gạch nối, bắt đầu bằng chữ')
    if ma in DANH_RIENG:
        raise Loi(f'"{ma}" là tên dành riêng cho hệ thống, chọn tên khác')
    return mien, ma


def _hoi_trang(mien, ma, ip):
    """(trang đúng công ty, chứng chỉ tốt, câu báo). Nối thẳng tới máy chủ của mình, không đi theo nơi tên miền trỏ tới."""
    try:
        s = socket.create_connection((ip, 443), timeout=6)
        try:
            with ssl.create_default_context().wrap_socket(s, server_hostname=mien) as t:
                t.sendall(f'GET /healthz HTTP/1.1\r\nHost: {mien}\r\nConnection: close\r\n\r\n'.encode())
                r = http.client.HTTPResponse(t)
                r.begin()
                chu = r.read(500)
        finally:
            s.close()
        return json.loads(chu).get('khach') == ma, True, ''
    except ssl.SSLError:
        return False, False, 'Chưa có chứng chỉ, thường mất dưới 1 phút sau khi khởi tạo'
    except (OSError, ValueError, http.client.HTTPException, AttributeError):
        return False, True, 'Máy chủ chưa trả lời ở tên miền này'


def kiem_mien(x, mien, cua=None):
    """Năm bước: [{ten, dat: True | False | None (chưa tới lúc kiểm), chu}]. cua: mã khách đang dùng tên miền này (kiểm lại sau khi khởi tạo)."""
    try:
        mien, ma = tach_mien(mien)
        if ma != cua and x.db.execute('SELECT 1 FROM khach_thue WHERE ma=?', (ma,)).fetchone():
            raise Loi('Tên này đã có khách dùng')
        b1 = (True, mien)
    except Loi as e:
        return [{'ten': 'Tên hợp lệ, chưa ai dùng', 'dat': False, 'chu': e.msg}] + [{'ten': t, 'dat': None, 'chu': ''} for t in ('Trỏ đúng máy chủ', 'Không còn khai báo cũ', 'Mở đúng CRM của khách', 'Có chứng chỉ https')]
    ip, a, v6 = _ip_dung(x), _hoi(mien, socket.AF_INET), _hoi(mien, socket.AF_INET6)
    tro = bool(ip) and ip in a
    cu = [i for i in a if i != ip] + v6
    b2 = (tro, f'Đang trỏ về {ip}' if tro else f"{'Đang trỏ về ' + ', '.join(a) if a else 'Chưa có bản ghi'}. Thêm bản ghi A: {ma} trỏ về {ip or 'địa chỉ máy chủ'}, chờ vài phút rồi kiểm lại")
    b3 = (None, '') if not tro else (not cu, 'Không thấy khai báo nào khác' if not cu else 'Xóa bản ghi còn trỏ về ' + ', '.join(cu))
    b4 = b5 = (None, 'Kiểm sau khi khởi tạo')
    if cua and tro and not cu:
        mo, khoa, chu = _hoi_trang(mien, ma, ip)
        b4, b5 = (mo, 'Đúng công ty' if mo else chu or 'Tên miền đang mở nhầm nơi khác'), (khoa if mo or not khoa else None, 'Đã cấp' if mo else chu if not khoa else '')
    return [{'ten': t, 'dat': b[0], 'chu': b[1]} for t, b in zip(('Tên hợp lệ, chưa ai dùng', 'Trỏ đúng máy chủ', 'Không còn khai báo cũ', 'Mở đúng CRM của khách', 'Có chứng chỉ https'), (b1, b2, b3, b4, b5))]


# ---------- API ----------
def _doc_goi(b):
    ten = chuoi(b.get('ten'), 40)
    if not tep.nhan.HOP_LE.fullmatch(ten) or len(ten) < 2:
        raise Loi('Tên công ty: 2 đến 40 ký tự, chỉ gồm chữ, số, dấu chấm, phẩy, gạch nối, ngoặc tròn và &')
    n = b.get('so_nguoi')
    if type(n) is not int or not 1 <= n <= 500:
        raise Loi('Số người dùng từ 1 đến 500')
    try:
        het = dt.date.fromisoformat(str(b.get('het_han')))
    except ValueError:
        raise Loi('Chọn ngày hết hạn') from None
    if het > dt.date.today() + dt.timedelta(days=1830):
        raise Loi('Ngày hết hạn xa nhất là 5 năm')
    return dict(goi_ban.doc_rieng(b), ten=ten, so_nguoi=n, het_han=het.isoformat(), lien_he=chuoi(b.get('lien_he'), 120), ghi_chu=chuoi(b.get('ghi_chu'), 500))


def _lay(x):
    k = one(x.db.execute('SELECT * FROM khach_thue WHERE id=?', (so_nguyen(x.body.get('id') or x.q.get('id'), 'Khách'),)))
    if not k:
        raise Loi('Không có khách này', 404)
    return k


def _ra(k):
    kq = _doc_kq(k['ma'])
    cho, nay = _cho(k, kq), dt.date.today()
    lau = cho and _lau(k)
    return {c: v for c, v in k.items() if c not in ('yc', 'yc_luc', 'rieng')} | goi_ban.cua_khach(k) | {
        'co_rieng': k['rieng'] != '{}' or k['so_du_an'] is not None, 'con': (dt.date.fromisoformat(k['het_han']) - nay).days, 'cho': cho, 'lau': lau,
        'tt': 'cho' if cho and not kq.get('trang_thai') else kq.get('trang_thai') or 'moi',
        **{c: kq.get(c) for c in ('loi', 'nguoi', 'phien_ban', 'byte', 'ram', 'sao_luc', 'kich_hoat', 'luc')}}


@route('GET', '/tt/api/khach-thue', vai=('chu',))
def ds(x):
    """?q=&trang= : khách theo ngày sắp hết hạn trước. Không có dữ liệu bán hàng của khách, chỉ số đếm do máy chủ ghi."""
    try:
        trang = min(1000, max(1, int(x.q.get('trang') or 1)))
    except ValueError:
        raise Loi('Số trang chưa đúng') from None
    q = '%' + chuoi(x.q.get('q'), 60) + '%'
    dk = 'FROM khach_thue WHERE ten LIKE ? OR mien LIKE ? OR lien_he LIKE ?'
    k = rows(x.db.execute(f'SELECT * {dk} ORDER BY het_han,id LIMIT ? OFFSET ?', (q, q, q, MOI, (trang - 1) * MOI)))
    m, goi = may(), goi_ban.ds_goi(x.db)
    return {'san_sang': bool(m), 'may': {c: m.get(c) for c in ('ram_trong', 'dia_trong', 'luc', 'nhan_them')}, 'duoi': (m.get('duoi') or DUOI)[0], 'goi': goi, 'tinh_nang': tinh_nang.cho_man(), 'linh_vuc': linh_vuc.cho_man(), 'moi': MOI, 'trang': trang,
            'tong': x.db.execute(f'SELECT COUNT(*) {dk}', (q, q, q)).fetchone()[0], 'ds': [_ra(i) for i in k]}


@route('GET', '/tt/api/khach-thue/kiem', vai=('chu',))
def kiem(x):
    """?mien= khách mới, ?id= khách đã khởi tạo. Năm bước kiểm tên miền."""
    k = _lay(x) if x.q.get('id') else None
    return {'buoc': kiem_mien(x, k['mien'] if k else x.q.get('mien'), k['ma'] if k else None)}


@route('POST', '/tt/api/khach-thue/tao', vai=('chu',))
def tao(x):
    """{mien, ten, goi, so_nguoi, het_han, lien_he, ghi_chu} -> {id, link}. Link chỉ hiện một lần."""
    o = _doc_goi(x.body)
    if o['het_han'] < nen.hom_nay():
        raise Loi('Ngày hết hạn đã qua')
    if not may():
        raise Loi('Máy chủ chưa cài phần khởi tạo khách thuê', 409)
    mien, ma = tach_mien(x.body.get('mien'))
    hong = next((b for b in kiem_mien(x, mien)[:3] if not b['dat']), None)
    if hong:
        raise Loi(f"{hong['ten']}: chưa đạt. {hong['chu']}")
    link, them = _link(mien)
    with ghi() as d:
        if d.execute('SELECT 1 FROM khach_thue WHERE ma=? OR mien=?', (ma, mien)).fetchone():
            raise Loi('Tên này đã có khách dùng')
        o |= dict(ma=ma, mien=mien, tao=bay_gio())
        o['id'] = chen(d, 'khach_thue', o)
        nhat_ky(x.user['id'], 'Khởi tạo khách thuê', f"{o['ten']} ({mien}), {o['so_nguoi']} người, tới {o['het_han']}")
        _yeu_cau(d, o, 'tao', them)
    return {'id': o['id'], 'link': link}


@route('POST', '/tt/api/khach-thue/sua', vai=('chu',))
def luu(x):
    """{id, ten, goi, so_nguoi, het_han, lien_he, ghi_chu}. Tên miền không đổi được. Gia hạn, thêm người có hiệu lực ngay, đổi tên thì CRM của khách mở lại vài giây."""
    k, o = _lay(x), _doc_goi(x.body)
    doi = [f'{t}: {k[c]} thành {o[c]}' for c, t in (('ten', 'Tên'), ('so_nguoi', 'Số người'), ('het_han', 'Hết hạn')) if k[c] != o[c]] + goi_ban.doi_gi(k, o)
    with ghi() as d:
        sua(d, 'khach_thue', k['id'], o)
        if doi:
            nhat_ky(x.user['id'], 'Sửa khách thuê', f"{k['ten']}. {'; '.join(doi)}")
            _yeu_cau(d, k | o, 'sua')
    return {'id': k['id']}


VIEC = {'khoa': 'Khóa khách thuê', 'mo': 'Mở lại khách thuê', 'sao': 'Sao lưu khách thuê', 'lam_lai': 'Khởi tạo lại khách thuê'}


@route('POST', '/tt/api/khach-thue/viec', vai=('chu',))
def viec(x):
    """{id, viec: khoa | mo | sao | lam_lai}. lam_lai: lần khởi tạo trước hỏng, làm lại và trả link mới."""
    k, v = _lay(x), x.body.get('viec')
    if v not in VIEC:
        raise Loi('Việc chưa đúng')
    link, them = _link(k['mien']) if v == 'lam_lai' else ('', None)
    if v == 'lam_lai' and _doc_kq(k['ma']).get('trang_thai') not in (None, 'hong'):
        raise Loi('Khách này đã khởi tạo xong')
    with ghi() as d:
        nhat_ky(x.user['id'], VIEC[v], k['ten'])
        _yeu_cau(d, k, 'tao' if v == 'lam_lai' else v, them)
    return {'id': k['id'], 'link': link}


@route('POST', '/tt/api/khach-thue/link', vai=('chu',))
def link_moi(x):
    """{id} -> {link}: link kích hoạt mới, link cũ hết dùng. Chỉ khi công ty chưa có tài khoản nào."""
    k = _lay(x)
    if _doc_kq(k['ma']).get('kich_hoat'):
        raise Loi('Công ty này đã kích hoạt')
    link, them = _link(k['mien'])
    with ghi() as d:
        nhat_ky(x.user['id'], 'Cấp lại link kích hoạt', k['ten'])
        _yeu_cau(d, k, 'link', them)
    return {'link': link}
