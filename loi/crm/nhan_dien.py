"""Bộ nhận diện của dự án: bộ có sẵn, bộ riêng tạo từ logo và bảng màu, bộ đang dùng. Lưu ở bảng settings, khóa KHOA; không đụng du_an.json.
Chưa chọn gì hoặc chọn bộ mặc định thì trang không nạp thêm chữ css nào, nhìn y như trước. API ở api_nhan_dien.py, đưa ra trang ở giao_dien.py."""
import base64
import hashlib
import json
import os
import re
import sqlite3
from contextlib import closing
from functools import lru_cache

from . import anh, core, nd_mau
from .core import Loi, chuoi, nhat_ky

KHOA, TOI_DA, MAC_DINH = 'nhan_dien', 10, 'mac-dinh'
MAU = ('chinh', 'nhan', 'phu')
# Đúng như :root ở chung.css, chỉ để vẽ ô chọn của bộ mặc định khi dự án đang dùng bộ khác
BIEN_GOC = {'--chinh': '#1b3a6b', '--chinh-goc': '#1b3a6b', '--chinh-goc-chu': '#ffffff', '--chinh-nhat': '#eaf1f9', '--vang-hp': '#c9a961', '--chu': '#1c2a41', '--chu-mo': '#586680', '--nen': '#f3f6fa', '--mat': '#ffffff', '--vien': '#e1e7f0', '--dau-bang': '#1b3a6b',
            '--ben-1': '#14335c', '--ben-2': '#102b4f', '--ben-chu': '#dbe5f3', '--ben-mo': '#93a9c8', '--m1': '#2f62b5', '--m2': '#c08a1e', '--m3': '#1f8f7a', '--bo': '8px', '--bo-to': '12px', '--bong': '0 1px 2px #102b4f0d', '--phong': nd_mau.SEGOE}
_K = ('chinh', 'nhan', 'phu', 'bo', 'ben', 'phong', 'nen', 'be_mat')
# mã: (tên, mô tả, các mục theo thứ tự _K). Bộ mặc định chỉ có mặt để vẽ ô chọn và làm gốc khi tạo bộ riêng
CO_SAN = {k: dict(ma=k, ten=ten, mo_ta=mo, **dict(zip(_K, v))) for k, ten, mo, v in (
    (MAC_DINH, 'Hải Phong (mặc định)', 'Xanh navy, vàng nhấn, kiểu quen thuộc', ('#1b3a6b', '#c9a961', '#2f62b5', 'vua', 'toi', 'mac-dinh', 'theo', 'bong')),
    ('toi-gian', 'Tối giản trung tính', 'Đen trắng, viền mảnh, thanh bên sáng', ('#1f1f23', '#2563eb', '#71717a', 'vua', 'sang', 'trung-tinh', 'trung-tinh', 'vien')),
    ('thep-cam', 'Thép và cam', 'Góc vuông, chữ nét rõ, hợp ngành máy móc', ('#3d4a5c', '#ea6a12', '#5f7f95', 'vuong', 'den', 'ky-thuat', 'trung-tinh', 'vien')),
    ('cong-nghe', 'Xanh dương công nghệ', 'Xanh sáng, bo tròn, thanh bên sáng', ('#2563eb', '#0891b2', '#7c3aed', 'tron', 'sang', 'trung-tinh', 'theo', 'bong')),
    ('ben-vung', 'Xanh lá bền vững', 'Xanh rừng, nền dịu, khối bo tròn', ('#1c6b4f', '#c58a1b', '#4d7f8f', 'tron', 'toi', 'mac-dinh', 'theo', 'bong')),
    ('dat-nung', 'Đất nung ấm', 'Nâu đất, nền kem, tiêu đề có chân', ('#8a5130', '#b5852b', '#5e7a5a', 'vua', 'sang', 'co-chan', 'am', 'bong')),
    ('sang-tao', 'Tím sáng tạo', 'Tím đậm, hồng nhấn, bo tròn nhiều', ('#6d3fd1', '#db4c9a', '#0e8fa8', 'tron', 'toi', 'trung-tinh', 'theo', 'bong')),
    ('den-vang', 'Đen vàng cao cấp', 'Đen, vàng đồng, góc vuông, tiêu đề có chân', ('#2a2622', '#bb8b2c', '#7d6b55', 'vuong', 'den', 'co-chan', 'am', 'vien')))}


def kiem(b):
    """Phần màu và kiểu dáng gửi từ trình duyệt: chỉ nhận mã màu #rrggbb và mục có trong danh sách."""
    c = {}
    for k in MAU:
        v = b.get(k)
        v = v.strip().lower() if isinstance(v, str) else ''
        if re.fullmatch(r'#[0-9a-f]{3}', v):
            v = '#' + ''.join(x * 2 for x in v[1:])
        if not nd_mau.HEX.fullmatch(v):
            raise Loi({'chinh': 'Màu chính', 'nhan': 'Màu nhấn', 'phu': 'Màu phụ'}[k] + ' chưa đúng. Nhập dạng #1b3a6b')
        c[k] = v
    for k, ds in nd_mau.KIEU.items():
        v = b.get(k, next(iter(ds)))
        if not isinstance(v, str) or v not in ds:
            raise Loi('Kiểu dáng chưa đúng. Chọn lại trong danh sách')
        c[k] = v
    return c


def _doc(chu):
    try:
        d = json.loads(chu or '{}')
        return {'dang': d.get('dang') or MAC_DINH, 'so': int(d.get('so') or 0), 'rieng': [r for r in d.get('rieng') or [] if isinstance(r, dict)]}
    except (ValueError, TypeError, AttributeError):  # dữ liệu hỏng thì về bộ mặc định, đừng làm hỏng cả trang
        return {'dang': MAC_DINH, 'so': 0, 'rieng': []}


def lay(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA,)).fetchone()
    return _doc(r and r[0])


def _ghi(db, d):
    db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (KHOA, json.dumps(d, ensure_ascii=False)))


def _bo(d, ma):
    return next((r for r in d['rieng'] if r.get('ma') == ma), None) or CO_SAN.get(ma)


def ve(b):
    """Một bộ kèm đủ biến màu và css, để vẽ ô chọn và xem thử."""
    if b['ma'] == MAC_DINH:
        return b | {'bien': BIEN_GOC, 'css': '', 'noi': [], 'canh': []}
    bien, noi, canh = nd_mau.tinh(b)
    return b | {'bien': bien, 'css': nd_mau.css(b, bien), 'noi': noi, 'canh': canh}


def tat_ca(db):
    d = lay(db)
    return {'dang': d['dang'] if _bo(d, d['dang']) else MAC_DINH, 'co_san': [ve(b) for b in CO_SAN.values()], 'rieng': [ve(b) for b in d['rieng']], 'toi_da': TOI_DA,
            'kieu': {k: [[m, v if isinstance(v, str) else v[0]] for m, v in ds.items()] for k, ds in nd_mau.KIEU.items()}}


def _logo(v):
    v = v or ''
    if not isinstance(v, str) or v.startswith('tt:') or not anh.ma_hop_le(v) and v:
        raise Loi('Logo chưa đúng, tải lại logo')
    if v:
        anh.doc_anh(anh.thu_muc(), v)  # phải là ảnh đã nằm trong kho của dự án này
    return v


def luu(db, uid, b):
    """Thêm hoặc sửa một bộ riêng. Trả mã bộ."""
    c, ten, logo, d = kiem(b), chuoi(b.get('ten'), 40), _logo(b.get('logo')), lay(db)
    if not ten:
        raise Loi('Đặt tên cho bộ nhận diện')
    ma = b.get('ma') or ''
    cu = next((r for r in d['rieng'] if r['ma'] == ma), None)
    if ma and not cu:
        raise Loi('Không còn bộ này. Tải lại trang', 404)
    if any(core.bo_dau(x['ten']) == core.bo_dau(ten) for x in [*CO_SAN.values(), *d['rieng']] if x is not cu):
        raise Loi('Đã có bộ tên này, đặt tên khác')
    if cu:
        cu.update(c, ten=ten, logo=logo)
    else:
        if len(d['rieng']) >= TOI_DA:
            raise Loi(f'Mỗi dự án giữ tối đa {TOI_DA} bộ riêng. Xóa bớt bộ không dùng')
        d['so'] += 1
        ma = f"r{d['so']}"
        d['rieng'].append(dict(ma=ma, ten=ten, mo_ta='Bộ riêng của dự án', logo=logo, **c))
    _ghi(db, d)
    nhat_ky(db, uid, 'Sửa bộ nhận diện' if cu else 'Thêm bộ nhận diện', ten)
    return ma


def xoa(db, uid, ma):
    d = lay(db)
    b = next((r for r in d['rieng'] if r['ma'] == ma), None)
    if not b:
        raise Loi('Không có bộ này, hoặc đây là bộ có sẵn', 404)
    if d['dang'] == ma:
        raise Loi('Dự án đang dùng bộ này. Chọn bộ khác rồi mới xóa')
    d['rieng'].remove(b)
    _ghi(db, d)
    nhat_ky(db, uid, 'Xóa bộ nhận diện', b['ten'])


def dung(db, uid, ma):
    d = lay(db)
    b = _bo(d, ma) if isinstance(ma, str) else None
    if not b:
        raise Loi('Không còn bộ này. Tải lại trang', 404)
    if d['dang'] != ma:
        cu, d['dang'] = _bo(d, d['dang']), ma
        _ghi(db, d)
        nhat_ky(db, uid, 'Đổi bộ nhận diện dự án', f"{cu['ten'] if cu else CO_SAN[MAC_DINH]['ten']} → {b['ten']}")


# ---------- Đưa ra trang ----------
@lru_cache(8)
def _ra(chu):
    d = _doc(chu)
    b = _bo(d, d['dang'])
    if not b or b['ma'] == MAC_DINH:
        return None
    try:
        c = kiem(b)
    except Loi:
        return None
    bien = nd_mau.tinh(c)[0]
    s, logo = nd_mau.css(c, bien), b.get('logo') or ''
    return {'v': hashlib.md5((s + logo).encode()).hexdigest()[:8], 'css': s, 'logo': logo, 'dam': bien['--chinh-dam'], 'bien': bien, 'ben': c['ben']}


def hien_tai():
    """Bộ đang dùng của dự án thật, None là bộ mặc định. Tự mở kết nối đọc: tệp giao diện được gửi khi không giữ kết nối nào, và trang đang xem mẫu vẫn lấy bộ của dự án thật."""
    try:
        with closing(sqlite3.connect(core.DB_PATH, timeout=5)) as c:
            c.execute('PRAGMA query_only=1')
            r = c.execute('SELECT value FROM settings WHERE key=?', (KHOA,)).fetchone()
    except sqlite3.Error:
        return None
    return _ra(r[0]) if r else None


def tep_logo():
    """(byte, loại) logo của bộ đang dùng, None nếu bộ không có logo. Chỉ logo này mở được khi chưa đăng nhập."""
    h = hien_tai()
    if not h or not h['logo']:
        return None
    try:
        d = anh.doc_anh(anh.thu_muc(), h['logo'])
    except Loi:
        return None
    return d, anh.loai(d)


# Biến gốc của cổng đối tác (:root của doi-tac.css). Riêng chữ mờ ở đó tên là --mo
CONG = ('--chinh', '--chinh-dam', '--chinh-nhat', '--chinh-vien', '--vang-hp', '--dong', '--dong-nhat', '--chu', '--nen', '--mat', '--vien', '--vien-dam', '--chinh-2', '--chinh-chu', '--phong')


def cho_cong(db):
    """Màu và logo cho cổng đối tác của dự án: {bien, logo}. None là mặc định. Không kèm tên bộ hay gì khác."""
    d = lay(db)
    h = _ra(json.dumps(d))
    if not h:
        return None
    logo = ''
    if h['logo']:
        f = os.path.join(anh.thu_muc(), h['logo'])
        if os.path.isfile(f) and os.path.getsize(f) <= 150_000:
            b = anh.doc_anh(anh.thu_muc(), h['logo'])
            logo = f'data:{anh.loai(b)};base64,{base64.b64encode(b).decode()}'
    return {'bien': {k: h['bien'][k] for k in CONG} | {'--mo': h['bien']['--chu-mo']}, 'logo': logo}
