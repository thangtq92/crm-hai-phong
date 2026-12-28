"""Bảng gói bán của Bàn điều hành: mỗi gói có giá, số người, số dự án và danh sách tính năng (tinh_nang.py). Chỉ Chủ hệ thống.
Từng khách chỉnh riêng được: khach_thue.rieng giữ đúng phần khác gói, nên sửa gói thì khách theo gói đổi theo, phần chỉnh riêng vẫn giữ.
Đổi gói xong gửi yêu cầu cho mọi khách của gói đó, chương trình trên máy chủ ghi vào tệp gói của từng khách."""
import json
import re

from . import goi_thue, khach_thue as K, linh_vuc, mo_hinh, nen, tinh_nang
from .nen import khong_dau
from .nen import Loi, chen, chuoi, ghi, nhat_ky, one, route, rows, sua

SCHEMA = """CREATE TABLE IF NOT EXISTS goi_ban(
  id INTEGER PRIMARY KEY, ma TEXT NOT NULL UNIQUE, ten TEXT NOT NULL, gia TEXT NOT NULL DEFAULT '', so_nguoi INTEGER NOT NULL, so_du_an INTEGER NOT NULL, tinh_nang TEXT NOT NULL, thu_tu INTEGER NOT NULL DEFAULT 0)"""
_CO_BAN = ['bao-cao', 'chat', 'cham-cong']
_NANG = [*_CO_BAN, 'cham-lai', 'marketing', 'muc-tieu', 'ban-do', 'kiem-so']
# Mức tạm đặt để dùng được ngay, sửa trong màn Gói và tính năng. Giá để trống tới khi công ty chốt
GIEO = (('dung_thu', 'Dùng thử', 5, 2, list(tinh_nang.DS)), ('co_ban', 'Cơ bản', 5, 2, _CO_BAN), ('nang_cao', 'Nâng cao', 15, 5, _NANG), ('toan_dien', 'Toàn diện', 50, 10, list(tinh_nang.DS)))
TOI_DA, DU_AN_MAX = 8, 50


def khoi_tao():
    if goi_thue.LA_KHACH:
        return
    d = nen.db()
    d.execute(SCHEMA)
    co = {r['name'] for r in d.execute('PRAGMA table_info(khach_thue)')}
    for cot, kieu in (('linh_vuc', "TEXT NOT NULL DEFAULT ''"), ('mo_hinh', "TEXT NOT NULL DEFAULT ''"), ('so_du_an', 'INTEGER'), ('rieng', "TEXT NOT NULL DEFAULT '{}'")):
        if cot not in co:
            d.execute(f'ALTER TABLE khach_thue ADD COLUMN {cot} {kieu}')
    if not d.execute('SELECT 1 FROM goi_ban').fetchone():
        with ghi() as g:
            for i, (ma, ten, nguoi, da, tn) in enumerate(GIEO):
                chen(g, 'goi_ban', dict(ma=ma, ten=ten, so_nguoi=nguoi, so_du_an=da, tinh_nang=json.dumps(tinh_nang.sach(tn)), thu_tu=i))
            g.execute("UPDATE khach_thue SET goi='toan_dien' WHERE goi IN ('thang','nam')")  # hai gói cũ chỉ khác cách trả tiền, dùng được hết


# ---------- Dùng chung với khach_thue ----------
def ds_goi(d=None):
    return [r | {'tinh_nang': tinh_nang.sach(json.loads(r['tinh_nang']))} for r in rows((d or nen.db()).execute('SELECT ma,ten,gia,so_nguoi,so_du_an,tinh_nang FROM goi_ban ORDER BY thu_tu,id'))]


def lay(ma, d=None):
    return next((g for g in ds_goi(d) if g['ma'] == ma), None)


def cua_khach(k, d=None, goi=None):
    """Phần gói gửi sang máy chủ cho khách k (dict của bảng khach_thue). goi: {mã: gói} đã đọc sẵn, để danh sách không hỏi lại từng dòng."""
    g = (goi.get(k['goi']) if goi is not None else lay(k['goi'], d)) or {'ten': k['goi'], 'so_du_an': goi_thue.SO_DU_AN, 'tinh_nang': []}
    return {'ten_goi': g['ten'], 'so_du_an': k.get('so_du_an') or g['so_du_an'], 'tinh_nang': tinh_nang.tron(g['tinh_nang'], json.loads(k.get('rieng') or '{}')), 'linh_vuc': k.get('linh_vuc') or ''}


def _so(v, ten, max_):
    if type(v) is not int or not 1 <= v <= max_:
        raise Loi(f'{ten} từ 1 đến {max_}')
    return v


def _doc_tn(v):
    if not isinstance(v, list) or any(not isinstance(i, str) or i not in tinh_nang.DS for i in v):
        raise Loi('Danh sách tính năng chưa đúng')
    return tinh_nang.sach(v)


def doc_rieng(b):
    """Phần gói, dự án, tính năng khi thêm hoặc sửa một khách. Chỉ giữ chỗ khác với gói."""
    g = lay(b.get('goi'))
    if not g:
        raise Loi('Chọn gói')
    lv = b.get('linh_vuc') or ''
    if lv and (not isinstance(lv, str) or lv not in linh_vuc.DS):
        raise Loi('Chọn lĩnh vực')
    mh = b.get('mo_hinh') or ''
    if mh and (not isinstance(mh, str) or mh not in mo_hinh.DS):
        raise Loi('Chọn mô hình kinh doanh')
    da = g['so_du_an'] if b.get('so_du_an') is None else _so(b['so_du_an'], 'Số dự án', DU_AN_MAX)
    co = set(g['tinh_nang'] if b.get('tinh_nang') is None else _doc_tn(b['tinh_nang']))
    return dict(goi=g['ma'], linh_vuc=lv, mo_hinh=mh, so_du_an=None if da == g['so_du_an'] else da, rieng=json.dumps({t: t in co for t in tinh_nang.DS if (t in co) != (t in g['tinh_nang'])}))


def doi_gi(k, o):
    """Câu ghi nhật ký khi sửa gói của một khách."""
    a, b = cua_khach(k), cua_khach(k | o)
    kq = [f'{t}: {a[c]} thành {b[c]}' for c, t in (('ten_goi', 'Gói'), ('so_du_an', 'Số dự án')) if a[c] != b[c]]
    for t, thieu in (('thêm', set(b['tinh_nang']) - set(a['tinh_nang'])), ('bỏ', set(a['tinh_nang']) - set(b['tinh_nang']))):
        kq += [f'{t} {_ten(thieu)}'] if thieu else []
    return kq + (['lĩnh vực'] if a['linh_vuc'] != b['linh_vuc'] else [])


def _ten(s):
    return ', '.join(v[1] for t, v in tinh_nang.DS.items() if t in s)


# ---------- API ----------
@route('GET', '/tt/api/khach-thue/goi', vai=('chu',))
def ds(x):
    dem = dict(x.db.execute('SELECT goi,COUNT(*) FROM khach_thue GROUP BY goi').fetchall())
    return {'ds': [g | {'khach': dem.get(g['ma'], 0)} for g in ds_goi(x.db)], 'tinh_nang': tinh_nang.cho_man(), 'toi_da': TOI_DA, 'linh_vuc': mo_hinh.linh_vuc_cho_man(), 'mo_hinh': mo_hinh.cho_man()}


def _doc(b):
    ten = chuoi(b.get('ten'), 40)
    if not K.tep.nhan.HOP_LE.fullmatch(ten) or len(ten) < 2:
        raise Loi('Tên gói: 2 đến 40 ký tự, chỉ gồm chữ, số và dấu câu thường')
    return dict(ten=ten, gia=chuoi(b.get('gia'), 60), so_nguoi=_so(b.get('so_nguoi'), 'Số người dùng', 500), so_du_an=_so(b.get('so_du_an'), 'Số dự án', DU_AN_MAX), tinh_nang=json.dumps(_doc_tn(b.get('tinh_nang'))))


def _ma_moi(d, ten):
    goc = re.sub(r'[^a-z0-9]+', '_', khong_dau(ten)).strip('_')[:18]
    goc = goc if re.match(r'[a-z]', goc) else 'goi_' + goc
    n, ma = 1, goc
    while d.execute('SELECT 1 FROM goi_ban WHERE ma=?', (ma,)).fetchone():
        n += 1
        ma = f'{goc}_{n}'
    return ma


@route('POST', '/tt/api/khach-thue/goi/luu', vai=('chu',))
def luu(x):
    """{ds: [{ma ('' là gói mới), ten, gia, so_nguoi, so_du_an, tinh_nang}]} -> {khach: số khách được cập nhật}. Số người của khách đã có thì giữ nguyên, vì đã thỏa thuận riêng."""
    b = x.body.get('ds')
    if not isinstance(b, list) or not 1 <= len(b) <= TOI_DA or not all(isinstance(i, dict) for i in b):
        raise Loi('Chưa có gói nào để lưu')
    moi = [(i.get('ma'), _doc(i)) for i in b]
    n = 0
    with ghi() as d:
        cu = {r['ma']: r for r in rows(d.execute('SELECT * FROM goi_ban'))}
        if len(cu) + sum(not ma for ma, _ in moi) > TOI_DA:
            raise Loi(f'Tối đa {TOI_DA} gói')
        for ma, o in moi:
            if ma and ma not in cu:
                raise Loi('Gói này không còn, tải lại trang', 404)
            if not ma:
                chen(d, 'goi_ban', dict(ma=_ma_moi(d, o['ten']), thu_tu=len(cu) + 1, ten=o['ten'], gia=o['gia'], so_nguoi=o['so_nguoi'], so_du_an=o['so_du_an'], tinh_nang=o['tinh_nang']))
                nhat_ky(x.user['id'], 'Thêm gói bán', o['ten'])
                continue
            c = cu[ma]
            if all(c[t] == v for t, v in o.items()):
                continue
            sua(d, 'goi_ban', c['id'], dict(ten=o['ten'], gia=o['gia'], so_nguoi=o['so_nguoi'], so_du_an=o['so_du_an'], tinh_nang=o['tinh_nang']))
            nhat_ky(x.user['id'], 'Sửa gói bán', _khac(c, o))
            if any(c[t] != o[t] for t in ('ten', 'so_du_an', 'tinh_nang')):
                for k in rows(d.execute('SELECT * FROM khach_thue WHERE goi=?', (ma,))):
                    if K.da_khoi_tao(k):
                        K._yeu_cau(d, k, 'sua', noi=True)
                        n += 1
    return {'khach': n}


def _khac(c, o):
    a, b = set(json.loads(c['tinh_nang'])), set(json.loads(o['tinh_nang']))
    kq = [f'{t}: {c[k] or "trống"} thành {o[k] or "trống"}' for k, t in (('ten', 'Tên'), ('gia', 'Giá'), ('so_nguoi', 'Số người'), ('so_du_an', 'Số dự án')) if c[k] != o[k]]
    return f"{c['ten']}. " + '; '.join([*kq, *([f'thêm {_ten(b - a)}'] if b - a else []), *([f'bỏ {_ten(a - b)}'] if a - b else [])])


@route('POST', '/tt/api/khach-thue/goi/xoa', vai=('chu',))
def xoa(x):
    """{ma}. Gói còn khách dùng thì không xóa được."""
    with ghi() as d:
        g = one(d.execute('SELECT * FROM goi_ban WHERE ma=?', (str(x.body.get('ma')),)))
        if not g:
            raise Loi('Gói này không còn', 404)
        if d.execute('SELECT 1 FROM khach_thue WHERE goi=?', (g['ma'],)).fetchone():
            raise Loi('Còn khách đang dùng gói này. Chuyển khách sang gói khác trước')
        if d.execute('SELECT COUNT(*) FROM goi_ban').fetchone()[0] < 2:
            raise Loi('Cần giữ lại ít nhất một gói')
        d.execute('DELETE FROM goi_ban WHERE id=?', (g['id'],))
        nhat_ky(x.user['id'], 'Xóa gói bán', g['ten'])
