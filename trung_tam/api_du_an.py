"""Tạo dự án mới và sửa thiết lập dự án bằng màn hình. Chỉ Chủ hệ thống dùng.

Tạo: ghi vào thư mục tạm, đổi tên, mở dự án, thêm người quản lý. Hỏng ở bước nào thì dọn đúng những gì vừa tạo.
Sửa: cất bản cũ vào du_an/<ma>/lich-su/, ghi bản mới, mở lại dự án. Dự án không chạy được thì tự trả bản cũ.
"""
import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import sqlite3
import struct
import subprocess
import sys
import threading
import time

from . import du_an, du_an_dv, gom, goi_thue, nen
from .ghi_dia import _ghi_tep, _ra_json
from .nen import Loi, chuoi, ghi, khong_dau, nhat_ky, one, route, rows, so_nguyen

KIEU = {'chu', 'dai', 'chon', 'nhieu', 'ngay', 'so', 'co'}
MA = re.compile(r'[a-z][a-z0-9-]{1,30}')
CHO_MO = 40  # giây chờ dự án chạy
KHAI_HONG = 'Tệp khai báo của dự án bị hỏng. Lấy lại bản cũ trong thư mục lich-su của dự án'
_KHOA = threading.Lock()  # mỗi lúc chỉ tạo hoặc sửa một dự án


# ---------- Tệp ----------
def _thu_muc(ma):
    return os.path.join(nen.DU_AN, ma)


def _du_lieu(ma):
    return os.path.join(nen.DU_LIEU, ma)


def _mau():
    """Khung chung; bài kiểm trỏ HP_DU_AN sang thư mục tạm có thể không kèm _mau."""
    d = os.path.join(nen.DU_AN, '_mau')
    return d if os.path.isfile(os.path.join(d, 'du_an.json')) else os.path.join(nen.GOC, 'du_an', '_mau')


def _json(tep):
    with open(tep, encoding='utf-8-sig') as f:
        return json.load(f)


def _xoa_thu_muc(d):
    """Đổi tên trước để mã được trả lại ngay, rồi mới xóa."""
    if not os.path.isdir(d):
        return
    tam = os.path.join(os.path.dirname(d), '_tam-' + secrets.token_hex(6))
    for lan in range(30):  # tiến trình vừa tắt có thể còn giữ tệp dữ liệu thêm chút
        try:
            os.rename(d, tam)
            break
        except OSError:
            if lan == 29:
                raise
            time.sleep(.2)
    shutil.rmtree(tam, ignore_errors=True)


def _doc_khai(ma):
    ma = str(ma or '')
    if not MA.fullmatch(ma) or not os.path.isfile(os.path.join(_thu_muc(ma), 'du_an.json')):
        raise Loi('Không có dự án này', 404)
    try:
        d = _json(os.path.join(_thu_muc(ma), 'du_an.json'))
        if isinstance(d, dict):
            return d
    except (OSError, ValueError):
        pass
    raise Loi(KHAI_HONG)


def _phien(ma):
    with open(os.path.join(_thu_muc(ma), 'du_an.json'), 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:20]


def _kiem(d):
    """Dùng đúng hàm kiểm của lõi, ở tiến trình riêng để lõi không nạp vào Trung tâm. Trả danh sách lỗi."""
    ma = 'import sys,json; sys.path.insert(0, sys.argv[1]); from crm import du_an; print(json.dumps(du_an.kiem(json.load(sys.stdin))))'
    mt = {k: v for k, v in os.environ.items() if not k.startswith('CRM_')}
    p = None
    try:
        p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma, nen.LOI], input=json.dumps(d), capture_output=True, text=True, encoding='utf-8',
                           env=mt, timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        logging.exception('Không kiểm được khai báo dự án: %s', (p.stderr if p else '').strip()[-500:])
        raise Loi('Chưa kiểm được thiết lập, thử lại sau ít giây', 500) from None


# ---------- Đọc đầu vào ----------
def _slug(s, noi, dai):
    return re.sub(r'[^a-z0-9]+', noi, khong_dau(s)).strip(noi)[:dai].strip(noi)


def _khac(goc, co, dai=30):
    """goc, goc_2, goc_3... chưa có trong co."""
    ten, n = goc[:dai], 1
    while ten in co:
        n += 1
        ten = f'{goc[:dai - len(str(n)) - 1]}_{n}'
    return ten


def _ds(v, ten, toi_da):
    if v is None:
        return []
    if not isinstance(v, list) or len(v) > toi_da:
        raise Loi(f'{ten}: tối đa {toi_da} dòng')
    return v


def _dict(v):
    if not isinstance(v, dict):
        raise Loi('Nội dung gửi lên chưa đúng')
    return v


def _cac_chu(v, ten, toi_da, dai=60):
    kq = []
    for x in _ds(v, ten, toi_da):
        x = chuoi(x, dai) if isinstance(x, (str, int, float)) else ''
        if x and x.lower() not in [y.lower() for y in kq]:
            kq.append(x)
    return kq


def _so(v, ten, thap, cao):
    if isinstance(v, bool) or not isinstance(v, int) or not thap <= v <= cao:
        raise Loi(f'{ten}: nhập số từ {thap} đến {cao:,}'.replace(',', '.'))
    return v


def _doc_moc(v, ten, dau):
    kq = {}
    for m in sorted((_dict(m) for m in _ds(v, ten, 20)), key=lambda m: _so(m.get('n'), f'{ten}, số ngày', dau, 999)):
        t = chuoi(m.get('ten'), 60)
        if not t:
            raise Loi(f'{ten}: ngày {m["n"]} chưa có tên việc')
        if str(m['n']) in kq:
            raise Loi(f'{ten}: ngày {m["n"]} bị lặp')
        if t in kq.values():
            raise Loi(f'{ten}: việc "{t}" bị lặp, đặt tên khác nhau')
        kq[str(m['n'])] = t
    if not kq:
        raise Loi(f'{ten}: cần ít nhất một mốc')
    return kq


def _doc_truong(v, cu, khoa_lai=(), cot=()):
    """v: các ô trình duyệt gửi. cu: {khóa: ô đang có}. khoa_lai: khóa không được bỏ, không đổi kiểu, không bỏ lựa chọn.
    cot: tên cột đã có trong dữ liệu. Khóa mới do máy chủ đặt, luôn bắt đầu bằng o_ nên không trùng cột chung hay từ khóa SQL."""
    kq, co, ten_co = [], set(cu) | set(cot), set()
    for t in _ds(v, 'Ô hồ sơ', 40):
        t = _dict(t)
        ten, kieu = chuoi(t.get('ten'), 60), t.get('kieu')
        if not ten:
            raise Loi('Có ô hồ sơ chưa đặt tên')
        if ten.lower() in ten_co:
            raise Loi(f'Ô "{ten}" bị lặp, đặt tên khác nhau')
        ten_co.add(ten.lower())
        if not isinstance(kieu, str) or kieu not in KIEU:
            raise Loi(f'Ô "{ten}" chưa chọn kiểu')
        khoa = t.get('khoa') or ''
        if khoa and (not isinstance(khoa, str) or khoa not in cu or khoa in [x['khoa'] for x in kq]):
            raise Loi(f'Ô "{ten}" không còn trong thiết lập. Tải lại trang')
        goc = cu.get(khoa)
        if goc and goc['kieu'] != kieu:
            if khoa in khoa_lai:
                raise Loi(f'Ô "{ten}" đang dùng nên không đổi kiểu được')
            goc = None  # cột cũ khác kiểu, dùng cột mới
        if not goc:
            khoa = _khac('o_' + (_slug(ten, '_', 24) or 'moi'), co)
            co.add(khoa)
        o = {**(goc or {}), 'khoa': khoa, 'ten': ten, 'kieu': kieu, 'nhom': (goc or {}).get('nhom') or 'Thông tin thêm'}
        o.pop('lua_chon', None)
        if kieu in ('chon', 'nhieu'):
            lc, lcu = {}, (goc or {}).get('lua_chon') or ({} if kieu == 'nhieu' else [])
            for c in _ds(t.get('lua_chon'), f'Ô "{ten}", lựa chọn', 60):
                c = _dict(c)
                tc, mc = chuoi(c.get('ten'), 100), c.get('ma')
                if not tc or tc.lower() in [x.lower() for x in lc.values()]:
                    continue
                if not (kieu == 'nhieu' and isinstance(mc, str) and mc in lcu and mc not in lc):
                    mc = _khac(_slug(tc, '_', 24) or 'muc', set(lc) | set(lcu if kieu == 'nhieu' else ()))
                lc[mc] = tc
            if not lc:
                raise Loi(f'Ô "{ten}" cần ít nhất một lựa chọn')
            if khoa in khoa_lai and any(x not in (lc if kieu == 'nhieu' else lc.values()) for x in lcu):
                raise Loi(f'Ô "{ten}" đang dùng nên không bỏ lựa chọn cũ được, chỉ thêm được')
            o['lua_chon'] = lc if kieu == 'nhieu' else list(lc.values())
        for k in ('loc', 'nhap', 'an'):
            o.pop(k, None)
            if t.get(k) is True and not (k == 'loc' and kieu == 'dai'):
                o[k] = True
        kq.append(o)
    for k in khoa_lai:
        if k in cu and k not in [x['khoa'] for x in kq]:
            raise Loi(f'Ô "{cu[k]["ten"]}" đang dùng nên không xóa được. Có thể chọn Ẩn')
    return kq


def _doc_san_pham(b, bien_the):
    """Trả (san_pham, combo) theo khai báo. Combo trỏ tới sản phẩm bằng số thứ tự dòng trên màn (k)."""
    sp, theo_k, ma_co = [], {}, set()
    for s in _ds(b.get('san_pham'), 'Sản phẩm', 500):
        s = _dict(s)
        ten = chuoi(s.get('ten'), 100)
        if not ten:
            raise Loi('Có sản phẩm chưa đặt tên')
        ma = _khac(_slug(ten, '_', 36) or 'sp', ma_co, 40)
        ma_co.add(ma)
        o = {'ma': ma, 'ten': ten, 'gia': _so(s.get('gia') or 0, f'Giá "{ten}"', 0, 10**9)}
        for k in bien_the:
            ds = _cac_chu(s.get(k), f'"{ten}"', 40, 40)
            if ds:
                o[k] = ds
        sp.append(o)
        if isinstance(s.get('k'), int):
            theo_k[s['k']] = ma
    combo = []
    for c in _ds(b.get('combo'), 'Combo', 50):
        c = _dict(c)
        ten, dong = chuoi(c.get('ten'), 100), {}
        for m in _ds(c.get('dong'), f'Combo "{ten}"', 30):
            k = _dict(m).get('k')
            if not isinstance(k, int) or k not in theo_k:
                raise Loi(f'Combo "{ten}" có sản phẩm không còn trong danh sách')
            dong[theo_k[k]] = dong.get(theo_k[k], 0) + _so(m.get('so'), f'Combo "{ten}", số lượng', 1, 1000)
        if not ten or not dong:
            raise Loi('Mỗi combo cần tên và ít nhất một sản phẩm')
        combo.append({'ten': ten, 'dong': dong})
    return sp, combo


def _doc_chung(b):
    ten = chuoi(b.get('ten'), 61)
    if not 1 < len(ten) <= 60:
        raise Loi('Tên dự án từ 2 đến 60 ký tự')
    d = {'ten': ten, 'mo_ta': chuoi(b.get('mo_ta'), 120), 'don_vi': chuoi(b.get('don_vi'), 20) or 'sản phẩm',
         'moc_follow': _doc_moc(b.get('moc_follow'), 'Mốc chăm trước mua', 1), 'moc_cskh': _doc_moc(b.get('moc_cskh'), 'Mốc chăm sau mua', 0)}
    trung = set(d['moc_follow'].values()) & set(d['moc_cskh'].values())
    if trung:
        raise Loi(f'Việc "{trung.pop()}" có ở cả trước mua và sau mua. Đặt tên khác nhau')
    for k, nhan in (('nguon', 'Nguồn khách'), ('ly_do', 'Lý do chưa mua')):
        d[k] = _cac_chu(b.get(k), nhan, 40)
        if not d[k]:
            raise Loi(f'{nhan}: cần ít nhất một dòng')
    return d


def _bien_the(b):
    return [k for k in ('mau_sac', 'size') if k in _ds(b.get('bien_the'), 'Biến thể', 2)]


# ---------- Logo ----------
def _tam_logo():
    d = os.path.join(nen.DU_LIEU, 'trung-tam', 'tam-logo')
    os.makedirs(d, exist_ok=True)
    return d


def _duoi_anh(data):
    """'.png' hoặc '.jpg' theo chữ ký trong tệp, không tin tên tệp. None nếu không phải ảnh."""
    if data[:8] == b'\x89PNG\r\n\x1a\n' and data[12:16] == b'IHDR' and b'IEND' in data[-16:]:
        rong, cao = struct.unpack('>II', data[16:24])
        return '.png' if 0 < rong <= 6000 and 0 < cao <= 6000 else None
    if data[:3] == b'\xff\xd8\xff' and b'\xff\xd9' in data[-4096:]:
        return '.jpg'


@route('POST', '/tt/api/du-an/logo', vai=('chu',), raw=True)
def tai_logo(x):
    if len(x.raw or b'') > 2 * 1024 * 1024:
        raise Loi('Logo nặng quá 2 MB. Chọn ảnh nhẹ hơn')
    ten = str(x.q.get('ten') or '').lower()
    duoi = _duoi_anh(x.raw or b'')
    if not duoi or (ten and not ten.endswith(('.png', '.jpg', '.jpeg'))):
        raise Loi('Logo phải là ảnh PNG hoặc JPG')
    d = _tam_logo()
    for t in os.listdir(d):  # ảnh tải lên rồi bỏ dở
        tep = os.path.join(d, t)
        if os.path.getmtime(tep) < time.time() - 86400:
            os.remove(tep)
    if len(os.listdir(d)) >= 100:
        raise Loi('Đang có quá nhiều ảnh chờ. Thử lại sau')
    the = secrets.token_hex(16) + duoi
    _ghi_tep(os.path.join(d, the), x.raw)
    return {'the': the}


def _lay_logo(the):
    """(tên tệp trong hinh/, nội dung). the do tai_logo trả."""
    if not isinstance(the, str) or not re.fullmatch(r'[0-9a-f]{32}\.(png|jpg)', the):
        raise Loi('Logo chưa đúng, chọn lại ảnh')
    try:
        with open(os.path.join(_tam_logo(), the), 'rb') as f:
            data = f.read()
    except FileNotFoundError:
        raise Loi('Ảnh logo đã hết hạn, chọn lại ảnh') from None
    return 'logo-' + hashlib.sha256(data).hexdigest()[:10] + the[-4:], data


def _bo_logo_tam(the):
    if the:
        try:
            os.remove(os.path.join(_tam_logo(), the))
        except OSError:
            pass


# ---------- Xem ----------
@route('GET', '/tt/api/du-an/ds', vai=('chu',))
def ds(x):
    so, viec, luc = {}, {}, {}
    for r in x.db.execute('SELECT du_an_id,nay,luc FROM so_nay'):
        try:
            nay = json.loads(r['nay'] or '{}')
        except ValueError:
            continue
        so[r['du_an_id']], luc[r['du_an_id']] = nay.get('khach_tong'), r['luc'] or ''
        viec[r['du_an_id']] = {k: nay[k] for k in ('qua_han', 'su_co_mo', 'chua_giao_ai') if isinstance(nay.get(k), int)}
    nguoi = dict(tuple(r) for r in x.db.execute('SELECT v.du_an_id,COUNT(*) FROM thanh_vien v JOIN tai_khoan t ON t.id=v.tai_khoan_id WHERE v.mo=1 AND v.nguoi_id IS NOT NULL AND t.hoat_dong=1 GROUP BY 1'))
    kq, tien = [], du_an_dv.so()
    for d in du_an.danh_sach():
        if d['loai'] != 'dich_vu' and so.get(d['id']) is None:  # chưa gom số lần nào thì đếm thẳng, chỉ đọc
            so[d['id']] = _dem_khach(d['ma'])
        kq.append({**{k: d[k] for k in ('ma', 'ten', 'mo_ta', 'loai', 'bat', 'trang_thai', 'loi')}, 'co_logo': bool(d['logo']), 'khach': so.get(d['id']), 'dich_vu': tien.get(d['ma']),
                   'nguoi': nguoi.get(d['id'], 0), 'viec': viec.get(d['id'], {}), 'luc': luc.get(d['id'], '')})
    cua_toi = {r['ma'] for r in x.db.execute('SELECT d.ma FROM thanh_vien t JOIN du_an d ON d.id=t.du_an_id WHERE t.tai_khoan_id=? AND t.mo=1 AND t.nguoi_id IS NOT NULL', (x.user['id'],))}
    g = goi_thue.goi() if goi_thue.LA_KHACH else None
    goi = g and {c: g[c] for c in ('ten_goi', 'het_han', 'con', 'so_nguoi', 'so_du_an')} | {'nguoi': goi_thue.dang_dung(x.db), 'du_an': goi_thue.du_an_dang_mo(x.db)}
    return {'ds': [{**d, 'vao': d['ma'] in cua_toi} for d in kq], 'goi': goi}


def _mo_db(ma):
    tep = os.path.join(_du_lieu(ma), 'crm.db')
    if not os.path.isfile(tep):
        return None
    c = sqlite3.connect('file:' + tep.replace('\\', '/').replace('%', '%25').replace('?', '%3f').replace('#', '%23') + '?mode=ro', uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    return c


def _dem_khach(ma):
    try:
        c = _mo_db(ma)
        if c:
            try:
                return c.execute('SELECT COUNT(*) FROM customers WHERE trong_kho=0').fetchone()[0]  # tạm đếm khách đang chăm tới khi dự án nộp khach_tong
            finally:
                c.close()
    except sqlite3.Error:
        pass
    return None


def _cot_va_dang_dung(ma, truong):
    """(tên các cột của bảng khách, các ô đã có dữ liệu)."""
    try:
        c = _mo_db(ma)
        if not c:
            return set(), set()
        try:
            cot, co = {r['name'] for r in c.execute('PRAGMA table_info(customers)')}, set()
            for t in truong:
                k = t['khoa']
                if k not in cot or not re.fullmatch(r'[a-z][a-z0-9_]*', k):
                    continue
                trong_ = {'so': "0", 'co': "0", 'nhieu': "'','[]'"}.get(t['kieu'], "''")
                if c.execute(f'SELECT 1 FROM customers WHERE "{k}" NOT IN ({trong_}) LIMIT 1').fetchone():
                    co.add(k)
            return cot, co
        finally:
            c.close()
    except sqlite3.Error:
        raise Loi('Chưa đọc được dữ liệu dự án, thử lại sau ít giây', 503) from None


def _co_rieng(ma, khai):
    """Dự án có phần viết riêng: các ô đang có có thể được mã riêng dùng tới."""
    return bool(khai.get('api') or khai.get('js')) or any(t.endswith('.py') for t in os.listdir(_thu_muc(ma)))


def _dung_dang(khai):
    """Khai báo sửa tay sai dạng thì báo rõ, không để màn Thiết lập vỡ giữa chừng."""
    du = lambda k, o: isinstance(khai.get(k, []), list) and all(isinstance(t, dict) and all(isinstance(t.get(c), str) for c in o) for t in khai.get(k, []))  # noqa: E731
    if not du('truong', ('khoa', 'ten', 'kieu')) or not du('san_pham', ('ma', 'ten')) or not isinstance(khai.get('bien_the', []), list):
        raise Loi(KHAI_HONG)


def _giu(ma, khai):
    """(cột đang có, {khóa ô: lý do không được bỏ})."""
    _dung_dang(khai)
    cot, co = _cot_va_dang_dung(ma, khai.get('truong', []))
    giu = {k: 'du_lieu' for k in co}
    if (khai.get('nhom_khach') or {}).get('khoa'):
        giu.setdefault(khai['nhom_khach']['khoa'], 'rieng')
    if _co_rieng(ma, khai):
        for t in khai.get('truong', []):
            giu.setdefault(t['khoa'], 'rieng')
    return cot, giu


def _cho_man(khai, giu=None):
    """Khai báo đổi sang dạng màn hình dùng."""
    mau = _json(os.path.join(_mau(), 'du_an.json'))
    d = {**mau, **khai}
    sp, thu_tu = [], {}
    for i, s in enumerate(d['san_pham']):
        thu_tu[s['ma']] = i + 1
        sp.append({'k': i + 1, 'ten': s['ten'], 'gia': s.get('gia', 0), 'mau_sac': s.get('mau_sac', []), 'size': s.get('size', [])})
    truong = []
    for t in d['truong']:
        lc = t.get('lua_chon') or []
        truong.append({'khoa': t['khoa'], 'ten': t['ten'], 'kieu': t['kieu'], 'loc': bool(t.get('loc')), 'nhap': bool(t.get('nhap')), 'an': bool(t.get('an')),
                       'lua_chon': [{'ma': k, 'ten': v} for k, v in lc.items()] if isinstance(lc, dict) else [{'ma': v, 'ten': v} for v in lc],
                       'giu': (giu or {}).get(t['khoa'], '')})
    return {**{k: d.get(k, '') for k in ('ten', 'mo_ta', 'don_vi')}, 'bien_the': d['bien_the'], 'san_pham': sp, 'truong': truong,
            'combo': [{'ten': c['ten'], 'dong': [{'k': thu_tu[m], 'so': n} for m, n in c['dong'].items() if m in thu_tu]} for c in d['combo']],
            **{k: [{'n': int(n), 'ten': v} for n, v in sorted(d[k].items(), key=lambda m: int(m[0]))] for k in ('moc_follow', 'moc_cskh')},
            'nguon': d['nguon'], 'ly_do': d['ly_do']}


def _khung(ma):
    """(khai báo, thư mục) của khung chung (ma rỗng) hoặc của một dự án đang có."""
    if not ma:
        return _json(os.path.join(_mau(), 'du_an.json')), _mau()
    khai = _doc_khai(ma)
    if du_an_dv.la(khai):
        raise Loi('Dự án này là loại Dịch vụ, không dùng làm khung bán lẻ được')
    return khai, _thu_muc(ma)


def _khong_dv():
    """Loại Dịch vụ là cách làm việc của công ty vận hành, bản của khách thuê không có."""
    if goi_thue.LA_KHACH:
        raise Loi('Không có loại dự án này', 404)


@route('GET', '/tt/api/du-an/khung', vai=('chu',))
def khung(x):
    if x.q.get('loai') == 'dich_vu':
        _khong_dv()
        return {'khung': du_an_dv.khung()}
    return {'khung': _cho_man(_khung(x.q.get('ma'))[0])}


@route('GET', '/tt/api/du-an/nguoi', vai=('chu',))
def nguoi(x):
    return {'ds': rows(x.db.execute('SELECT id,ten,ten_dang_nhap FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten'))}


@route('GET', '/tt/api/du-an/xem', vai=('chu',))
def xem(x):
    ma = x.q.get('ma')
    khai = _doc_khai(ma)
    r = du_an.theo_ma(ma)
    return {'ma': ma, 'phien': _phien(ma), 'co_logo': bool(khai.get('logo')), 'bat': r['bat'], **(du_an_dv.cho_man(khai) if du_an_dv.la(khai) else _cho_man(khai, _giu(ma, khai)[1]))}


# ---------- Bật, tắt ----------
def _cho_song(ma, cho):
    """Chờ dự án chạy. Trả '' nếu chạy, hoặc câu lỗi."""
    het = time.time() + cho
    while time.time() < het:
        d = next((d for d in du_an.danh_sach() if d['ma'] == ma), {})
        if d.get('trang_thai') == 'chay':
            break
        if d.get('trang_thai') in ('loi', 'thieu'):
            return d.get('loi') or 'Dự án không mở được'
        time.sleep(.1)
    else:
        return 'Dự án mở quá lâu'
    try:  # lệnh này chạy qua cả dữ liệu lẫn luật riêng của dự án. Vừa mở xong mọi người cùng tải lại nên phải xếp hàng: chờ hết hạn chung, chậm chưa phải là hỏng
        du_an.goi(ma, 'GET', f'/noi-bo/so-ngay?tu={nen.hom_nay()}&den={nen.hom_nay()}', cho=max(10, het - time.time()))
    except Loi as e:
        return e.msg
    return ''


@route('POST', '/tt/api/du-an/bat', vai=('chu',))
def bat(x):
    ma, len_ = x.body.get('ma'), x.body.get('bat')
    if not isinstance(len_, bool):
        raise Loi('Chọn bật hoặc tắt')
    r = du_an.theo_ma(ma)
    with _khoa_viec():
        if len_:
            if not r['bat']:
                goi_thue.con_cho_du_an(x.db)
            (du_an.mo_lai if r['bat'] else du_an.mo)(ma)
            loi = _cho_song(ma, 12)
        else:
            du_an.dong(ma)
            loi = ''
    nhat_ky(x.user['id'], 'Bật dự án' if len_ else 'Tắt dự án', loi, ma=ma)
    if loi:
        raise Loi(f'Đã bật nhưng dự án chưa chạy: {loi}', 503)


class _khoa_viec:
    def __enter__(self):
        if not _KHOA.acquire(timeout=1):
            raise Loi('Đang có một dự án khác được tạo hoặc sửa. Chờ ít giây rồi thử lại', 409)

    def __exit__(self, *a):
        _KHOA.release()


# ---------- Tạo ----------
def _dong_bo_moc(kb, khai, bo=False):
    """Mỗi mốc có một câu nhắn mẫu. bo=True: bỏ câu của mốc không còn dùng."""
    for khoa, moc in (('follow', khai['moc_follow']), ('cskh', khai['moc_cskh'])):
        ds, dung = kb.get(khoa) or [], {int(n) for n in moc}
        if bo:
            ds = [c for c in ds if c.get('moc') is None or c['moc'] in dung or (khoa == 'follow' and c['moc'] == 0)]
        co = {c.get('moc') for c in ds}
        ds += [{'moc': n, 'ten': f'Ngày {n}', 'muc_tieu': moc[str(n)], 'loi': f'Chào chị [Tên KH], em là [Tên Sale] bên {khai["ten"]}. Em nhắn hỏi thăm mình ạ. Chị cần hỗ trợ gì cứ nhắn em nhé.',
                'ghi': 'Phản hồi của khách.', 'ban': True} for n in sorted(dung - co)]
        kb[khoa] = [*sorted((c for c in ds if c.get('moc') is not None), key=lambda c: c['moc']), *(c for c in ds if c.get('moc') is None)]


def _thay_ten(v, cu, moi):
    """Đổi tên thương hiệu trong toàn bộ kịch bản."""
    if isinstance(v, str):
        v = v.replace('[Tên thương hiệu]', moi)
        return re.sub(rf'(?<!\w){re.escape(cu)}(?!\w)', lambda _: moi, v) if cu else v
    if isinstance(v, list):
        return [_thay_ten(i, cu, moi) for i in v]
    return {k: _thay_ten(i, cu, moi) for k, i in v.items()} if isinstance(v, dict) else v


def _dung_khai(b, ma):
    """Khai báo và kịch bản của dự án mới, từ khung đã chọn và những gì nhập trên màn."""
    goc, thu_muc = _khung(b.get('khung'))
    chung, bien_the = _doc_chung(b), _bien_the(b)
    sp, combo = _doc_san_pham(b, bien_the)
    truong = _doc_truong(b.get('truong'), {t['khoa']: t for t in goc.get('truong', [])})
    khai = {'ma': ma, **chung, 'logo': 'hinh/logo.png', 'mau': goc.get('mau') or '#1b3a6b', 'bien_the': bien_the, 'san_pham': sp, 'combo': combo, 'truong': truong}
    khai.update({k: goc[k] for k in ('checklist', 'cai_dat') if k in goc})
    if b.get('hang_mau'):
        khai['hang_mau'] = b['hang_mau']  # du_an.kiem soát lại ở _kiem
    if (goc.get('nhom_khach') or {}).get('khoa') in [t['khoa'] for t in truong]:
        khai['nhom_khach'] = goc['nhom_khach']
    # Quyền và màn riêng đi theo phần mã riêng nên không chép; vai trò tự thêm chỉ giữ quyền chung
    rieng = {q[0] for nhom in goc.get('quyen', []) for q in nhom[1]}
    vai = {}
    for k, v in (goc.get('vai_tro') or {}).items():
        v = {a: [q for q in c if q not in rieng] if a in ('them', 'bot', 'quyen') else c for a, c in v.items()}
        if v.get('them') or v.get('bot') or v.get('quyen'):
            vai[k] = v
    if vai:
        khai['vai_tro'] = vai
    # Msmile tắt màn Báo cáo vì có màn quảng cáo riêng thay; dự án mới không có phần riêng đó nên vẫn cần Báo cáo
    tat = [m for m in goc.get('tat_man', []) if m != 'bao-cao' or not goc.get('js')]
    if tat:
        khai['tat_man'] = tat
    tep = os.path.join(thu_muc, 'kich_ban.json')
    kb = _thay_ten(_json(tep if os.path.isfile(tep) else os.path.join(_mau(), 'kich_ban.json')), goc['ten'] if b.get('khung') else '', khai['ten'])
    kb['combo'] = []  # combo lấy từ khai báo
    if not khai.get('nhom_khach'):
        kb['nhanh'] = {}
    _dong_bo_moc(kb, khai, bo=True)
    return khai, kb


def _con_trong(ma):
    if os.path.exists(_thu_muc(ma)) or one(nen.db().execute('SELECT 1 a FROM du_an WHERE ma=?', (ma,))):
        raise Loi(f'Mã "{ma}" đã có dự án dùng. Đổi mã khác', 409)
    if os.path.exists(_du_lieu(ma)):
        raise Loi(f'Mã "{ma}" còn dữ liệu cũ trên máy. Đổi mã khác để không ghi lẫn', 409)


def _dau_vet():
    """Tệp ghi mã dự án đang tạo dở, để Trung tâm bị tắt ngang thì lần mở sau dọn nốt."""
    return os.path.join(nen.DU_LIEU, 'trung-tam', 'dang-tao.json')


def _don(ma, quet=True):
    """Bỏ dự án vừa tạo dở. Chỉ gọi khi thư mục, dữ liệu và dòng trong bảng đều do lần tạo này sinh ra."""
    if one(nen.db().execute('SELECT 1 a FROM du_an WHERE ma=?', (ma,))):
        du_an.dong(ma)
    _xoa_thu_muc(_thu_muc(ma))
    _xoa_thu_muc(_du_lieu(ma))
    with ghi() as d:
        r = one(d.execute('SELECT id FROM du_an WHERE ma=?', (ma,)))
        if r:
            for bang in ('thanh_vien', 'so_ngay', 'so_nay'):
                d.execute(f'DELETE FROM {bang} WHERE du_an_id=?', (r['id'],))
            d.execute('DELETE FROM du_an WHERE id=?', (r['id'],))
    if quet:
        du_an.quet()
    if os.path.exists(_dau_vet()):
        os.remove(_dau_vet())


def khoi_tao():
    """Trung tâm gọi lúc mở: dọn lần tạo bị ngắt giữa chừng."""
    for goc in (nen.DU_AN, nen.DU_LIEU):
        for t in os.listdir(goc) if os.path.isdir(goc) else []:
            if re.fullmatch(r'_tam-[0-9a-f]{12}', t):
                shutil.rmtree(os.path.join(goc, t), ignore_errors=True)
    try:
        ma = _json(_dau_vet())['ma']
    except (OSError, ValueError, KeyError, TypeError):
        return
    if isinstance(ma, str) and MA.fullmatch(ma) and not _dem_khach(ma):  # đã có khách thì không đụng vào
        logging.warning('Dọn dự án %s tạo dở', ma)
        _don(ma, quet=False)  # mo_het sẽ quét ngay sau đây
    else:
        os.remove(_dau_vet())


def _nhap_mau(ma, nguoi):
    """Nạp bộ mẫu cho dự án vừa tạo. Hỏng thì vẫn giữ dự án, chỉ báo lại: dữ liệu mẫu ghi trong một lượt nên không bao giờ nạp dở."""
    try:
        so = du_an.goi(ma, 'POST', '/noi-bo/mau/tao', {'nguoi': nguoi}, 120)['so']
    except Loi as e:
        logging.warning('Dự án %s chưa nhập được dữ liệu mẫu: %s', ma, e.msg)
        return {'mau_loi': e.msg}
    gom.lay(ma, gom.TU_DAU)
    return {'mau': so}


@route('POST', '/tt/api/du-an/tao', vai=('chu',))
def tao(x):
    b, ma = x.body, x.body.get('ma')
    if not isinstance(ma, str) or not MA.fullmatch(ma) or ma in du_an.CAM or ma.endswith('-'):
        raise Loi('Mã đường dẫn: 2 đến 31 ký tự, chữ thường không dấu, số và gạch nối, bắt đầu bằng chữ')
    if re.fullmatch(r'con|prn|aux|nul|com\d|lpt\d', ma):
        raise Loi('Windows không cho dùng mã này, chọn mã khác')
    ql = one(x.db.execute('SELECT id,ten,anh,gioi FROM tai_khoan WHERE id=? AND hoat_dong=1', (so_nguyen(b.get('quan_ly'), 'Người quản lý'),)))
    if not ql:
        raise Loi('Chọn người quản lý đang hoạt động')
    _con_trong(ma)  # báo sớm; kiểm lại trong khóa trước khi ghi
    nguoi = [ql] if ql['id'] == x.user['id'] or b.get('kem_toi') is not True else [ql, x.user]
    dv = b.get('loai') == 'dich_vu'
    if dv:
        _khong_dv()
    if b.get('loai') not in (None, 'ban_le', 'dich_vu'):
        raise Loi('Chọn loại dự án')
    them = du_an_dv.nguoi(x.db, b, nguoi) if dv else []
    khai, kb = (du_an_dv.khai_moi(b, ma), None) if dv else _dung_khai(b, ma)
    logo = _lay_logo(b['logo']) if b.get('logo') else None
    if logo:
        khai['logo'] = 'hinh/' + logo[0]
    loi = _kiem(khai)
    if loi:
        raise Loi('; '.join(loi[:5]))
    with _khoa_viec():
        _con_trong(ma)
        goi_thue.con_cho_du_an(x.db)
        tam = os.path.join(nen.DU_AN, '_tam-' + secrets.token_hex(6))
        try:
            os.makedirs(os.path.join(tam, 'hinh'))
            _ghi_tep(os.path.join(tam, 'du_an.json'), _ra_json(khai))
            if kb:
                _ghi_tep(os.path.join(tam, 'kich_ban.json'), _ra_json(kb))
            if logo:
                _ghi_tep(os.path.join(tam, 'hinh', logo[0]), logo[1])
            else:
                rieng = os.path.join(_mau(), 'hinh', 'logo-dich-vu.png')  # gói đưa lên không mang hình, máy cũ có thể chưa có tệp này
                shutil.copyfile(rieng if dv and os.path.isfile(rieng) else os.path.join(_mau(), 'hinh', 'logo.png'), os.path.join(tam, 'hinh', 'logo.png'))
            _ghi_tep(_dau_vet(), _ra_json({'ma': ma}))
            os.rename(tam, _thu_muc(ma))
        except OSError as e:
            shutil.rmtree(tam, ignore_errors=True)
            if os.path.exists(_dau_vet()):
                os.remove(_dau_vet())
            logging.exception('Không ghi được thư mục dự án %s', ma)
            raise Loi('Không ghi được thư mục dự án. Kiểm tra ổ đĩa còn trống không', 500) from e
        try:
            du_an.quet()
            du_an.mo(ma)
            loi = _cho_song(ma, CHO_MO)
            if loi:
                raise Loi(loi, 502)
            co = [(n['id'], so_nguyen(du_an.goi(ma, 'POST', '/noi-bo/nguoi', {'name': n['ten'], 'role': vai, 'active': 1, 'anh': n['anh'], 'gioi': n['gioi']}).get('id'), 'Mã người')) for n, vai in [*((n, 'quanly') for n in nguoi), *them]]
            with ghi() as d:
                da = one(d.execute('SELECT id FROM du_an WHERE ma=?', (ma,)))['id']
                d.executemany('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,?)', [(tk, da, ng) for tk, ng in co])
            os.remove(_dau_vet())
        except Exception as e:
            logging.exception('Tạo dự án %s hỏng, đang dọn', ma)
            try:
                _don(ma)
            except Exception:
                logging.exception('Chưa dọn hết dự án %s', ma)
                raise Loi(f'Tạo chưa xong và còn sót thư mục "{ma}". Mở lại Trung tâm để dọn nốt', 500) from e
            raise Loi(f'Chưa tạo được dự án, chưa có gì được lưu. Lý do: {e.msg if isinstance(e, Loi) else "lỗi phần mềm, xem nhật ký"}', 502) from e
    kq = {'ma': ma, 'ten': khai['ten']}
    if b.get('mau') is True:
        kq |= _nhap_mau(ma, co[0][1])
    _bo_logo_tam(b.get('logo'))
    nhat_ky(x.user['id'], 'Tạo dự án', f'{khai["ten"]}, {"loại Dịch vụ" if dv else "khung: " + str(b.get("khung") or "chung")}, quản lý: {ql["ten"]}{", kèm dữ liệu mẫu" if kq.get("mau") else ""}', ma=ma)
    return kq


# ---------- Sửa thiết lập ----------
def doi_khai(nguoi, ma, bat, moi, logo=None):
    """Cất bản cũ vào lich-su, ghi khai báo mới, mở lại dự án. Không chạy được thì trả đúng bản cũ rồi báo lỗi. Gọi khi đang giữ _khoa_viec. Trả phiên mới."""
    thu_muc = _thu_muc(ma)
    cu = {}
    for t in ('du_an.json', 'kich_ban.json'):
        if os.path.isfile(os.path.join(thu_muc, t)):
            with open(os.path.join(thu_muc, t), 'rb') as f:
                cu[t] = f.read()
    ban = os.path.join(thu_muc, 'lich-su', f'{time.strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(2)}')
    try:
        os.makedirs(ban)
        for t, data in cu.items():
            _ghi_tep(os.path.join(ban, t), data)
        if logo:  # tên theo nội dung nên không đè logo cũ
            os.makedirs(os.path.join(thu_muc, 'hinh'), exist_ok=True)
            _ghi_tep(os.path.join(thu_muc, 'hinh', logo[0]), logo[1])
        moi_tep = {'du_an.json': _ra_json(moi)}
        if 'kich_ban.json' in cu:
            kb = json.loads(cu['kich_ban.json'].decode('utf-8-sig'))
            truoc = json.dumps(kb)
            _dong_bo_moc(kb, moi)
            if json.dumps(kb) != truoc:
                moi_tep['kich_ban.json'] = _ra_json(kb)
        for t, data in moi_tep.items():
            _ghi_tep(os.path.join(thu_muc, t), data)
        du_an.quet()
        loi = _mo_thu(ma, bat)
    except Exception as e:
        logging.exception('Sửa thiết lập %s hỏng', ma)
        loi = e.msg if isinstance(e, Loi) else 'lỗi khi ghi tệp'
    if loi:
        for t, data in cu.items():
            _ghi_tep(os.path.join(thu_muc, t), data)
        du_an.quet()
        loi2 = _mo_thu(ma, bat)
        nhat_ky(nguoi, 'Sửa thiết lập không thành', loi, ma=ma)
        raise Loi(f'Thiết lập mới làm dự án không chạy được nên đã trả lại bản cũ{" và dự án vẫn chưa chạy lại, cần xem nhật ký" if loi2 else ""}. Lý do: {loi}', 502)
    return _phien(ma)


@route('POST', '/tt/api/du-an/sua', vai=('chu',))
def sua(x):
    b, ma = x.body, x.body.get('ma')
    with _khoa_viec():
        khai = _doc_khai(ma)
        r = du_an.theo_ma(ma)
        if b.get('phien') != _phien(ma):
            raise Loi('Thiết lập vừa được người khác sửa. Tải lại trang rồi sửa lại', 409)
        if du_an_dv.la(khai):
            moi = du_an_dv.khai_sua(khai, b)
        else:
            cot, giu = _giu(ma, khai)
            moi = {**khai, **_doc_chung(b)}
            moi['truong'] = _doc_truong(b.get('truong'), {t['khoa']: t for t in khai.get('truong', [])}, giu, cot)
            moi['bien_the'] = [k for k in ('mau_sac', 'size') if k in khai.get('bien_the', []) or k in _bien_the(b)]  # chỉ thêm, đơn cũ còn dùng
        logo = _lay_logo(b['logo']) if b.get('logo') else None
        if logo:
            moi['logo'] = 'hinh/' + logo[0]
        loi = _kiem(moi)
        if loi:
            raise Loi('; '.join(loi[:5]))
        if moi == khai:
            return {'phien': _phien(ma), 'doi': False}
        phien = doi_khai(x.user['id'], ma, r['bat'], moi, logo)
    _bo_logo_tam(b.get('logo'))
    nhat_ky(x.user['id'], 'Sửa thiết lập dự án', ', '.join(k for k in moi if moi[k] != khai.get(k)), ma=ma)
    return {'phien': phien, 'doi': True}


def _mo_thu(ma, dang_bat):
    """Mở lại dự án theo tệp trên đĩa và chờ chạy. Dự án đang tắt thì mở thử rồi tắt lại. Trả '' hoặc câu lỗi."""
    (du_an.mo_lai if dang_bat else du_an.mo)(ma)
    loi = _cho_song(ma, CHO_MO)
    if not dang_bat:
        du_an.dong(ma)
    return loi
