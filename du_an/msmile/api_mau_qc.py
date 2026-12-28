"""Thẻ "Mẫu và theo dõi" của màn Tăng, tắt, lên camp: thử mẫu có kết luận, mẫu sắp nhàm, có làm theo lời khuyên không.
Chỉ đọc số đã nạp và ghi vào CRM. Không gọi Facebook, không nạp fb_lenh, không đổi ngân sách hay bật tắt gì."""
from crm.core import Loi, bo_dau, chuoi, doc_int, nhat_ky, route

from . import api_camp, mau_nham, mau_qc, theo_khuyen

SUA_HET = 'cd_du_lieu'  # quyền quản lý dữ liệu: sửa được cả phần người khác tạo


def _trang(x):
    return doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100)


def _cat(ds, trang, moi):
    return ds[(trang - 1) * moi:trang * moi]


def _thu_cua(x):
    """Lần thử người này được sửa: do mình tạo, hoặc có quyền quản lý dữ liệu."""
    t = mau_qc.mot_thu(x.db, doc_int(x.body.get('id'), 'Lần thử', 1))
    if t['user_id'] != x.user['id'] and not x.co(SUA_HET):
        raise Loi('Chỉ người tạo lần thử hoặc quản lý mới sửa được', 403)
    return t


# ---------- Thử mẫu ----------
@route('GET', '/api/mau/thu', quyen='ms_camp')
def api_thu(x):
    ds, tong = mau_qc.ds_thu(x.db, *_trang(x))
    for t in ds:
        t['sua'] = x.co('ghi') and (t['user_id'] == x.user['id'] or x.co(SUA_HET))
    bai = mau_qc.cac_bai(x.db)
    return dict(ds=ds, tong=tong, mau=sorted({b['mau'] for b in bai} - {''}), chua_ro=sum(not b['mau'] for b in bai), so_bai=len(bai), can_don=mau_qc.CAN_DON,
                goi_y=[[n, mau_qc.nhan_ra(n)] for n in (60, 100, 200, 400)], vi_du=mau_qc.VI_DU)


@route('POST', '/api/mau/thu/luu', quyen='ms_camp')
def api_luu(x):
    b, cu = x.body, _thu_cua(x) if x.body.get('id') else None
    ten, cac = chuoi(b.get('ten'), 120), b.get('cac_mau')
    if not ten:
        raise Loi('Đặt tên cho lần thử')
    if not isinstance(cac, list) or not mau_qc.SO_MAU[0] <= len(cac) <= mau_qc.SO_MAU[1]:
        raise Loi(f'Chọn từ {mau_qc.SO_MAU[0]} đến {mau_qc.SO_MAU[1]} mẫu để so')
    cac = [mau_qc.doc_mau(m) for m in cac]
    if len(set(cac)) != len(cac):
        raise Loi('Có mẫu bị chọn hai lần')
    return dict(id=mau_qc.luu_nhap(x.db, cu, dict(ten=ten, can_don=doc_int(b.get('can_don'), 'Số đơn cần có', *mau_qc.CAN_DON), cac_mau=cac), x.user['id']))


@route('POST', '/api/mau/thu/bat_dau', quyen='ms_camp')
def api_bat_dau(x):
    t = _thu_cua(x)
    n = mau_qc.bat_dau(x.db, t)
    nhat_ky(x.db, x.user['id'], 'Bắt đầu thử mẫu quảng cáo', f"{t['ten']}: cần {t['can_don']} đơn, {n} bài")
    return dict(so_bai=n)


@route('POST', '/api/mau/thu/ket_thuc', quyen='ms_camp')
def api_ket_thuc(x):
    t = _thu_cua(x)
    kq = mau_qc.ket_thuc(x.db, t, x.user['id'])
    nhat_ky(x.db, x.user['id'], 'Kết thúc thử mẫu quảng cáo', f"{t['ten']}: {kq['chu']}")
    return dict(kq=kq)


# ---------- Bài và mẫu ----------
@route('GET', '/api/mau/bai', quyen='ms_camp')
def api_bai(x):
    """loc: chua (chưa rõ mẫu) | co | '' (tất cả)"""
    loc, tim, (trang, moi) = chuoi(x.q.get('loc')), bo_dau(chuoi(x.q.get('tim'), 100)).split(), _trang(x)
    if loc not in ('', 'chua', 'co'):
        raise Loi('Cách lọc chưa đúng')
    ds = [b for b in mau_qc.cac_bai(x.db) if (not loc or bool(b['mau']) == (loc == 'co')) and all(t in bo_dau(f"{b['ten']} {b['camp']} {b['mau']}") for t in tim)]
    return dict(ds=_cat(ds, trang, moi), tong=len(ds), vi_du=mau_qc.VI_DU)


@route('POST', '/api/mau/gan', quyen='ms_camp')
def api_gan(x):
    mau = mau_qc.doc_mau(x.body['mau']) if x.body.get('mau') else ''
    mau_qc.gan(x.db, chuoi(x.body.get('qc_id'), 40), mau, x.user['id'])
    return dict(mau=mau)


@route('GET', '/api/mau/nham', quyen='ms_camp')
def api_nham(x):
    """loc: một nhóm của mau_nham.THU, '' là tất cả."""
    loc, (trang, moi) = chuoi(x.q.get('loc')), _trang(x)
    if loc and loc not in mau_nham.THU:
        raise Loi('Cách lọc chưa đúng')
    ngay, ds = mau_nham.danh_sach(x.db)
    ra = [b for b in ds if not loc or b['tt'] == loc]
    return dict(ngay=ngay, dem={k: sum(b['tt'] == k for b in ds) for k in mau_nham.THU}, ds=_cat(ra, trang, moi), tong=len(ra), it_hien=mau_nham.IT_HIEN, co_tan_suat=False)


# ---------- Làm theo lời khuyên ----------
def _khuyen(db):
    """Lời khuyên hôm nay, lấy đúng từ thẻ Quyết định ngày mai."""
    s = api_camp.So(db)
    return s, api_camp._chay_kem_da_lam(db, s) if s.co else []


@route('GET', '/api/camp/theo_khuyen', quyen='ms_camp')
def api_theo_khuyen(x):
    (s, chay), (trang, moi) = _khuyen(x.db), _trang(x)
    ghi, ds = theo_khuyen.hom_nay_ghi(x.db), []
    for r in chay:
        g = ghi.get((r['camp'], r['tk']))
        g = g if g and g['hanh_dong'] == r['hanh_dong'] and not r['da_lam'] else None
        ds.append({k: r.get(k) for k in ('camp', 'tk', 'page', 'ma', 'hanh_dong', 'pt', 'roas3', 'hoa_von', 'chi3', 'don3', 'hoan', 'mau_nho', 'da_lam', 'da_lam_lenh')} | api_camp.viec(r, s.co_don_den >= s.nay)
                  | dict(can_lam=r['hanh_dong'] in theo_khuyen.CAN_LAM, khong_lam=g and dict(ly_do=g['ly_do'], nguoi=g['nguoi'], sua=g['user_id'] == x.user['id'] or x.co(SUA_HET))))
    ds.sort(key=lambda r: (api_camp.NHOM_VIEC.index(r['nhom']), r['hanh_dong'] != 'tat', -(r['chi3'] or 0)))
    return dict(co_du_lieu=s.co, ngay_du=s.ngay_du, ds=_cat(ds, trang, moi), tong=len(ds), dem=theo_khuyen.dem(x.db), so_ngay=theo_khuyen.XEM, lai_that=None)


@route('GET', '/api/camp/theo_khuyen/lich_su', quyen='ms_camp')
def api_lich_su(x):
    ds, tong = theo_khuyen.lich_su(x.db, *_trang(x))
    return dict(ds=ds, tong=tong)


@route('POST', '/api/camp/khong_lam', quyen='ms_camp')
def api_khong_lam(x):
    """{camp, tk, hanh_dong, ly_do}; bo=true là bỏ ghi. Chỉ nhận đúng lời khuyên đang có hôm nay."""
    b = x.body
    camp, tk, hd, ly_do = chuoi(b.get('camp'), 300), chuoi(b.get('tk'), 80), b.get('hanh_dong'), '' if b.get('bo') else ' '.join(chuoi(b.get('ly_do'), 300).split())
    if not b.get('bo'):
        if len(ly_do) < 3:
            raise Loi('Ghi ngắn gọn vì sao không làm')
        if hd not in theo_khuyen.CAN_LAM or not any((r['camp'], r['tk'], r['hanh_dong']) == (camp, tk, hd) for r in _khuyen(x.db)[1]):
            raise Loi('Lời khuyên cho camp này đã đổi, hãy tải lại', 409)
    theo_khuyen.ghi(x.db, camp, tk, hd, ly_do, x.user['id'], x.co(SUA_HET))
    return dict(ok=True)
