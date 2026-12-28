"""API màn Lãi thật: lãi từng đơn, và hàng chậm bán còn giảm được bao nhiêu. Chỉ xem, không đổi giá.
Chỉ người có quyền Giá và chính sách (quyền đang xem được giá vốn). Lãi từng đơn có phí trả hãng của cả đội nên cần thêm quyền xem cả đội."""
from . import api_pos_kho as kho, lai_don
from .bc_chung import Ky
from .core import Loi, bo_dau, chuoi, doc_int, route, rows

QUYEN = 'cd_gia'
LOC_CHAM = ('', 'goi_y', 'khong')


def _trang(x, ds):
    moi = doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 100)
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-len(ds) // moi)))
    return trang, ds[(trang - 1) * moi:trang * moi]


@route('GET', '/api/lai/don', quyen=QUYEN)
def lai_theo_don(x):
    if not x.co('xem_het'):
        raise Loi('Lãi theo đơn chỉ dành cho người được xem số của cả đội', 403)
    k, loc = Ky(x), chuoi(x.q.get('loc'), 20)
    if loc not in lai_don.LOC:
        raise Loi('Mục lọc chưa đúng')
    ds, cho = lai_don.tung_don(x, k)
    con = lai_don.loc(ds, loc)
    trang, mot = _trang(x, con)
    return {'tu': k.tu, 'den': k.den, 'chua_tru': lai_don.CHUA_TRU, **lai_don.tong(ds), 'cho': cho, 'tong': len(con), 'trang': trang, 'ds': _them_ma(x, mot)}


def _them_ma(x, ds):
    ma = lai_don.ma_don(x.db, [r['id'] for r in ds])
    return [{**r, 'ma': ma.get(r['id']) or str(r['id']), 'kh': r['kh'] if x.co('khach') else None} for r in ds]


def _cham(db):
    """Mã còn hàng mà 14 ngày không bán được, hoặc còn hơn 90 ngày mới hết: đúng cách tính của màn Tồn kho."""
    nhom, von, toc = {}, lai_don.von_that(db), kho._toc_do(db)
    for b in kho._bien_the(db):
        nhom.setdefault(b['crm'], []).append(b)
    kq = []
    for r in rows(db.execute('SELECT ma,ten,gia FROM san_pham')):
        bt = nhom.get(r['ma'])
        if not bt:
            continue
        kieu, ngay = kho._con_lau({'ma': r['ma'], 'bt': bt, 'muc': kho._nhom_tt({'bt': bt})}, toc)
        if kieu in ('khong', 'dai'):
            v, ton = von.get(r['ma']), sum(b['ban'] for b in kho._dang_tinh(bt))
            kq.append({'ma': r['ma'], 'ten': r['ten'] or r['ma'], 'ton': ton, 'ngay': ngay, 'gia': r['gia'] or None, 'von': v, 'nam': v and v * ton, 'giam': lai_don.muc_giam(r['gia'], v)})
    return sorted(kq, key=lambda r: (-(r['nam'] or 0), -r['ton'], bo_dau(r['ten']))), bool(toc)


@route('GET', '/api/lai/cham', quyen=QUYEN)
def hang_cham(x):
    loc, tinh = x.q.get('loc') or '', kho._tinh_hinh(x.db)[0]
    if loc not in LOC_CHAM:
        raise Loi('Mục lọc chưa đúng')
    ds, du_ngay = _cham(x.db) if tinh['co'] else ([], False)
    co = [r for r in ds if 'pt' in r['giam']]
    con = co if loc == 'goi_y' else [r for r in ds if 'vi' in r['giam']] if loc else ds
    trang, mot = _trang(x, con)
    return {**{k: tinh[k] for k in ('co', 'bat', 'luc', 'cu', 'chua_nhap')}, 'du_ngay': du_ngay, 'dem': {'tat_ca': len(ds), 'goi_y': len(co), 'khong': len(ds) - len(co)},
            'nam': sum(r['nam'] or 0 for r in ds), 'thieu_von': sum(r['von'] is None for r in ds), 'tong': len(con), 'trang': trang, 'ds': mot}
