"""API Gợi ý nhập hàng, nhà cung cấp, phiếu đặt. Người lên đơn xem được mã nào sắp hết; tiền, nhà cung cấp và phiếu chỉ người quản lý giá thấy (đúng người đang thấy giá vốn)."""
from . import hang, nhap_hang as nh, nhap_phieu as np
from .api_pos_kho import _bien_the, _tinh_hinh, _trang
from .api_san_pham import XEM
from .core import Loi, chuoi, doc_int, route
from .nguon import cau_hinh, pancake as pc

GOC, SUA = '/api/nhap_hang', 'cd_gia'
LOC = ('', 'can', 'thieu_ncc', 'chua_ro', 'dang_ve')


def _tinh(db):
    return nh.tinh(db, _bien_the(db), cau_hinh(db, pc.NGUON).get('tu_ngay', ''))


def _co_ton(db):
    """(tình hình kết nối, có số tồn dùng được không)."""
    tt = _tinh_hinh(db)[0]
    return tt, tt['co'] and not tt['chua_nhap']


def _id(x, ten='Mã phiếu'):
    return doc_int(x.body.get('id'), ten, 1)


def _so_trong(v, ten, cao):
    """Ô để trống là chưa có, không phải 0."""
    return None if v is None or str(v).strip() == '' else doc_int(v, ten, 0, cao)


@route('GET', GOC, quyen=XEM)
def goi_y(x):
    """tt: can | thieu_ncc | chua_ro | dang_ve | trống, q, trang, moi_trang."""
    tt, (kq, co) = x.q.get('tt') or '', _co_ton(x.db)
    if tt not in LOC:
        raise Loi('Bộ lọc chưa đúng')
    tien, chung = x.co(SUA), {**kq, 'luat': nh.luat(x.db), 'ngay_ban': nh.NGAY_BAN}
    if not co:
        return {**chung, 'dem': {}, 'tong': 0, 'trang': 1, 'ds': []}
    tat_ca, so_ngay, biet = _tinh(x.db)
    ds = nh.loc(tat_ca, tt, chuoi(x.q.get('q'), 100)) if tien else nh.loc({k: {**m, 'ncc': None} for k, m in tat_ca.items()}, tt, chuoi(x.q.get('q'), 100))
    trang, mot = _trang(x, ds)
    mot = [{k: v for k, v in m.items() if k != 'muc'} for m in mot]
    if tien:
        von = hang.gia_von(x.db)
        mot = nh.kem_tien(mot, von)
        chung['ncc'], chung['ds_ncc'] = nh.theo_ncc(tat_ca, von), np.ncc_ds(x.db)
    return {**chung, 'so_ngay': so_ngay, 'biet': biet, 'dem': {k or 'tat_ca': sum(k in m['muc'] for m in tat_ca.values()) for k in LOC},
            'sl': sum(m['sl'] for m in tat_ca.values()), 'tong': len(ds), 'trang': trang, 'ds': mot}


@route('GET', GOC + '/do', quyen=XEM)
def so_do(x):
    """Hai số đo: ngày hết hàng của mã bán chạy, hàng quá 60 ngày chưa bán."""
    if not _co_ton(x.db)[1]:
        return {'co': False}
    bts, tu = _bien_the(x.db), cau_hinh(x.db, pc.NGUON).get('tu_ngay', '')
    return {'co': True, 'het_hang': nh.do_het_hang(x.db, bts, tu), 'nam_lau': nh.do_nam_lau(x.db, bts, tu, hang.gia_von(x.db) if x.co(SUA) else None)}


@route('POST', GOC + '/luat', quyen=SUA)
def luu_luat(x):
    d = {'du_phong': doc_int(x.body.get('du_phong'), 'Số ngày dự phòng', 0, 60), 'ban_them': doc_int(x.body.get('ban_them'), 'Số ngày bán thêm', 1, 120)}
    nh.luu_luat(x.db, d)
    np.nhat_ky(x.db, x.user['id'], 'Đổi mức nhập hàng', f"Dự phòng {d['du_phong']} ngày, đặt đủ bán thêm {d['ban_them']} ngày")
    return d


@route('GET', GOC + '/ncc', quyen=SUA)
def ds_ncc(x):
    ds = np.ncc_ds(x.db)
    trang, mot = _trang(x, ds)
    return {'ds': mot, 'tong': len(ds), 'trang': trang}


@route('POST', GOC + '/ncc/luu', quyen=SUA)
def luu_ncc(x):
    b, ten = x.body, chuoi(x.body.get('ten'), 100)
    if not ten:
        raise Loi('Nhập tên nhà cung cấp')
    d = dict(ten=ten, cho_ngay=_so_trong(b.get('cho_ngay'), 'Số ngày chờ hàng', 365), toi_thieu=_so_trong(b.get('toi_thieu'), 'Mức nhập tối thiểu', 10**6), ghi_chu=np.doc_ghi_chu(b.get('ghi_chu')))
    return {'id': np.luu_ncc(x.db, x.user['id'], doc_int(b.get('id'), 'Nhà cung cấp'), d)}


@route('POST', GOC + '/ncc/gan', quyen=SUA)
def gan_ncc(x):
    """ncc: id, trống = bỏ gán. ma: danh sách mã."""
    ma = x.body.get('ma')
    if not isinstance(ma, list) or not 0 < len(ma) <= 500 or any(not isinstance(m, str) or not m or len(m) > 40 for m in ma):
        raise Loi('Chọn ít nhất một mã, nhiều nhất 500 mã')
    return {'so': np.gan(x.db, x.user['id'], doc_int(x.body.get('ncc'), 'Nhà cung cấp'), list(dict.fromkeys(ma)))}


@route('GET', GOC + '/phieu', quyen=SUA)
def ds_phieu(x):
    tt = x.q.get('tt') or ''
    if tt and tt not in np.TT:
        raise Loi('Tình trạng phiếu chưa đúng')
    return np.phieu_ds(x.db, tt, doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100))


@route('GET', GOC + '/phieu/mot', quyen=SUA)
def mot_phieu(x):
    return np.phieu_mot(x.db, doc_int(x.q.get('id'), 'Mã phiếu', 1), x.user['id'])


@route('POST', GOC + '/phieu/soan', quyen=SUA)
def soan(x):
    """Chỉ nhận nhà cung cấp; mã và số lượng máy chủ tự tính lại lúc bấm."""
    tt, co = _co_ton(x.db)
    if not co or tt['cu']:
        raise Loi('Số tồn đang cũ hoặc chưa có. Chờ CRM lấy lại số từ POS Cake rồi soạn phiếu')
    ncc = doc_int(x.body.get('ncc'), 'Nhà cung cấp', 1)
    return {'id': np.soan(x.db, x.user['id'], ncc, nh.dong_can(_tinh(x.db)[0], ncc))}


@route('POST', GOC + '/phieu/sua', quyen=SUA)
def sua_phieu(x):
    """id, ban, dong: [{id, sl}], ghi_chu."""
    dong = x.body.get('dong')
    if not isinstance(dong, list) or len(dong) > 5000 or any(not isinstance(d, dict) for d in dong):
        raise Loi('Danh sách món chưa đúng')
    sl = {doc_int(d.get('id'), 'Dòng', 1): doc_int(d.get('sl'), 'Số lượng', 0, 10**5) for d in dong}
    return {'ban': np.sua_phieu(x.db, x.user['id'], _id(x), doc_int(x.body.get('ban'), 'Bản phiếu', 1), sl, np.doc_ghi_chu(x.body.get('ghi_chu')))}


@route('POST', GOC + '/phieu/duyet', quyen=SUA)
def duyet(x):
    """Người soạn, người sửa số lượng không tự duyệt khi còn người khác duyệt được. Chỉ đổi trạng thái trong CRM. Không gửi nhà cung cấp, không ghi sang POS Cake."""
    np.duyet(x.db, x.user['id'], _id(x), doc_int(x.body.get('ban'), 'Bản phiếu', 1))
    return {}


@route('POST', GOC + '/phieu/bo', quyen=SUA)
def bo(x):
    np.bo(x.db, x.user['id'], _id(x), doc_int(x.body.get('ban'), 'Bản phiếu', 1))
    return {}


@route('POST', GOC + '/phieu/ve', quyen=SUA)
def ve(x):
    np.da_ve(x.db, x.user['id'], _id(x))
    return {}
