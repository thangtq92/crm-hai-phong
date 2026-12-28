"""Khách thuê MẪU để xem thử Bàn điều hành: công ty bịa, đủ lĩnh vực, mô hình, tình trạng. Nằm ở bảng riêng khach_mau, tách hẳn khách thật:
không đếm chung, không ghi yêu cầu sang máy chủ, không mở CRM nào. Mọi thao tác ở đây chỉ đổi dòng mẫu. Xóa hết = xóa trọn bảng này, bảng khach_thue không bị đụng."""
import datetime as dt
import json

from . import goi_ban, goi_thue, khach_ds, khach_thue as K, nen
from .nen import Loi, bay_gio, chen, ghi, nhat_ky, one, route, so_nguyen, sua

DUOI = ' (mẫu)'
SCHEMA = """CREATE TABLE IF NOT EXISTS khach_mau(
  id INTEGER PRIMARY KEY, ma TEXT NOT NULL UNIQUE, ten TEXT NOT NULL, mien TEXT NOT NULL, goi TEXT NOT NULL, so_nguoi INTEGER NOT NULL, so_du_an INTEGER, het_han TEXT NOT NULL,
  linh_vuc TEXT NOT NULL DEFAULT '', mo_hinh TEXT NOT NULL DEFAULT '', rieng TEXT NOT NULL DEFAULT '{}', lien_he TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', kq TEXT NOT NULL, tao TEXT NOT NULL)"""
_MB = 1_000_000
# (mã, tên, lĩnh vực, mô hình, gói muốn dùng, số người, còn mấy ngày, tình trạng, đang dùng mấy người, MB dữ liệu, sao lưu cách mấy ngày, đã kích hoạt, ghi chú)
DS = (
    ('mau-tra', 'Trà Sen Nhà Vườn', 'thuc_pham', 'online', 'nang_cao', 15, 3, 'chay', 14, 214, 0, 1, 'Đang hỏi gia hạn thêm một năm'),
    ('mau-thoi-trang', 'Thời trang Lá Me', 'thoi_trang', 'da_kenh', 'toan_dien', 30, 126, 'chay', 26, 868, 0, 1, ''),
    ('mau-my-pham', 'Mỹ phẩm Cỏ May', 'my_pham', 'online', 'toan_dien', 20, 41, 'chay', 20, 1240, 0, 1, 'Đã dùng hết số người, gợi ý nâng gói'),
    ('mau-may-tinh', 'Máy tính Phố Nhỏ', 'may_tinh', 'cua_hang', 'co_ban', 5, 212, 'chay', 4, 96, 0, 1, ''),
    ('mau-noi-that', 'Nội thất Gỗ Xoan', 'noi_that', 'ban_si', 'nang_cao', 12, -6, 'chay', 9, 355, 0, 1, 'Quá hạn, chỉ còn xem được'),
    ('mau-me-be', 'Mẹ và bé Bông Gòn', 'me_be', 'chuoi', 'toan_dien', 50, 300, 'chay', 38, 2310, 0, 1, ''),
    ('mau-suc-khoe', 'Thiết bị y tế An Hòa', 'suc_khoe', 'online', 'nang_cao', 10, 64, 'dung', 8, 187, 1, 1, ''),
    ('mau-spa', 'Spa Hương Đồng', 'lam_dep', 'dich_vu', 'nang_cao', 8, 6, 'chay', 6, 72, 5, 1, ''),
    ('mau-dao-tao', 'Trung tâm Nắng Mai', 'dao_tao', 'dich_vu', 'dung_thu', 5, 12, 'chay', 0, 2, 0, 0, 'Mới gửi link kích hoạt'),
    ('mau-xe', 'Xe điện Đường Xanh', 'xe', 'chuoi', 'toan_dien', 25, -31, 'khoa', 17, 640, 31, 1, 'Khóa theo yêu cầu của khách'),
    ('mau-may-moc', 'Máy xưởng Thép Mới', 'may_moc', 'ban_si', 'co_ban', 5, 365, 'hong', 0, None, None, 0, ''),
    ('mau-khac', 'Cây cảnh Góc Sân', 'khac', 'cua_hang', 'dung_thu', 5, 0, 'chay', 3, 18, 0, 1, ''),
)
VIEC = {'khoa': ('Khóa', ('chay', 'dung')), 'mo': ('Mở lại', ('khoa',)), 'sao': ('Sao lưu', ('chay', 'khoa')), 'lam_lai': ('Khởi tạo lại', ('hong',))}


def khoi_tao():
    if not goi_thue.LA_KHACH:
        nen.db().execute(SCHEMA)


def _luc(lui=0):
    return (dt.datetime.now() - dt.timedelta(days=lui)).isoformat(timespec='seconds')


def _dong(i, m, cac_goi):
    ma, ten, lv, mh, goi, nguoi, con, tt, dung, mb, sao, kich, ghi_chu = m
    kq = {'trang_thai': tt, 'loi': 'Máy chủ mẫu hết chỗ lúc khởi tạo' if tt == 'hong' else '', 'nguoi': dung, 'byte': mb and mb * _MB, 'sao_luc': None if sao is None else _luc(sao), 'kich_hoat': bool(kich), 'luc': _luc()}
    return dict(ma=ma, ten=ten + DUOI, mien=f'{ma}.example', goi=goi if goi in cac_goi else cac_goi[-1], so_nguoi=nguoi, het_han=(dt.date.today() + dt.timedelta(days=con)).isoformat(), linh_vuc=lv, mo_hinh=mh,
                lien_he=f'Người liên hệ mẫu, 0900000{i:03d}', ghi_chu=ghi_chu, kq=json.dumps(kq, ensure_ascii=False), tao=bay_gio())


def ds(x):
    return khach_ds.lay(x, 'khach_mau', lambda k: khach_ds.tinh(k, json.loads(k['kq'])))


def _lay(x):
    k = one(x.db.execute('SELECT * FROM khach_mau WHERE id=?', (so_nguyen(x.body.get('id'), 'Khách'),)))
    if not k:
        raise Loi('Khách mẫu này không còn', 404)
    return k


def _them_bo(uid, cac_goi):
    with ghi() as d:
        if d.execute('SELECT 1 FROM khach_mau').fetchone():
            raise Loi('Đang có khách mẫu rồi. Xóa bộ cũ trước khi tạo lại', 409)
        for i, m in enumerate(DS, 1):
            chen(d, 'khach_mau', _dong(i, m, cac_goi))
        nhat_ky(uid, 'Thêm khách thuê mẫu', f'{len(DS)} khách mẫu để xem thử')


def _xoa_bo(uid):
    with ghi() as d:
        so = d.execute('DELETE FROM khach_mau').rowcount
        if so:
            nhat_ky(uid, 'Xóa hết khách thuê mẫu', f'{so} khách mẫu')
    return so


@route('POST', '/tt/api/khach-thue/mau/tao', vai=('chu',))
def tao(x):
    """Thêm bộ khách mẫu -> {so}. Đang có rồi thì báo, không thêm trùng."""
    _them_bo(x.user['id'], [g['ma'] for g in goi_ban.ds_goi(x.db)])
    return {'so': len(DS)}


@route('POST', '/tt/api/khach-thue/mau/xoa', vai=('chu',))
def xoa(x):
    """Xóa hết khách mẫu -> {so}. Chỉ đụng bảng khach_mau."""
    return {'so': _xoa_bo(x.user['id'])}


@route('POST', '/tt/api/khach-thue/mau/sua', vai=('chu',))
def luu(x):
    """Như /khach-thue/sua nhưng cho khách mẫu. Tên luôn giữ chữ (mẫu) ở cuối."""
    k, b = _lay(x), dict(x.body)
    ten = str(b.get('ten') or '').strip().removesuffix(DUOI.strip()).strip()
    o = K._doc_goi(b | {'ten': ten[:40 - len(DUOI)]})
    sua(x.db, 'khach_mau', k['id'], o | {'ten': o['ten'] + DUOI})
    return {'id': k['id']}


@route('POST', '/tt/api/khach-thue/mau/viec', vai=('chu',))
def viec(x):
    """{id, viec: khoa | mo | sao | lam_lai}: đổi tình trạng của dòng mẫu, không gửi gì sang máy chủ."""
    k, v = _lay(x), x.body.get('viec')
    if not isinstance(v, str) or v not in VIEC:
        raise Loi('Việc chưa đúng')
    kq = json.loads(k['kq'])
    if kq['trang_thai'] not in VIEC[v][1]:
        raise Loi(f'{VIEC[v][0]} không dùng được lúc này')
    kq |= {'khoa': {'trang_thai': 'khoa'}, 'mo': {'trang_thai': 'chay'}, 'sao': {'sao_luc': _luc()}, 'lam_lai': {'trang_thai': 'chay', 'loi': '', 'byte': 2 * _MB, 'sao_luc': _luc()}}[v]
    sua(x.db, 'khach_mau', k['id'], {'kq': json.dumps(kq, ensure_ascii=False)})
    return {'id': k['id']}
