"""Sổ khiếu nại theo lô: gom sự cố theo sản phẩm và loại lỗi, đủ NGUONG khách trong NGAY ngày thì báo quản lý.

Chỉ báo. Dừng bán hay không do quản lý quyết ở màn Sản phẩm, CRM không tự tắt.
Sự cố ghi loại Khác, chưa ghi loại, hoặc ghi "Nhiều sản phẩm" thì có trong hồ sơ khách nhưng không gom: không biết có cùng một lỗi hay không."""
from . import core, hang
from .core import Loi, bay_gio, bo_dau, cong_ngay, hom_nay, ngay_vn, rows

KHAC = 'Khác'
LOAI = ['Kích ứng, dị ứng', 'Hỏng, vỡ, rò rỉ', 'Lỗi chất lượng', 'Sai mẫu, sai size', 'Khác mô tả', KHAC]
NHIEU = 'Nhiều sản phẩm'
NGUONG, NGAY = 3, 7   # từ 3 khách khác nhau trong 7 ngày (tính cả ngày đầu và ngày cuối)
XEM = 90              # ngày: sổ hiện các nhóm có sự cố trong chừng này
CON_BAO = 30          # ngày: nhóm chưa ai xử lý thì còn báo tới chừng này rồi thôi
TOI_DA = 5000

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS loi_lo_xl(id INTEGER PRIMARY KEY, khoa TEXT NOT NULL, den_id INTEGER NOT NULL, nguoi INTEGER, ghi_chu TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS i_loi_lo_xl ON loi_lo_xl(khoa);
"""


def _doc(db, uid=None):
    """Sự cố gom được, cũ trước, đã có khoa và tên sản phẩm. uid: chỉ khách người này phụ trách."""
    ten = hang.ten_sp(db)
    ghep, kq = hang.ghep_ten(ten), []
    for r in rows(db.execute(f"""SELECT i.id, i.customer_id, i.product, i.ma, i.lot, i.loai_loi loai, i.severity, i.status, i.created, i.occurred, i.description, c.name, c.phone
            FROM incidents i JOIN customers c ON c.id=i.customer_id WHERE i.created>=? AND i.loai_loi NOT IN('',?) AND i.product<>?{' AND c.owner_id=?' if uid else ''}
            ORDER BY i.id DESC LIMIT ?""", (cong_ngay(hom_nay(), -XEM), KHAC, NHIEU, *([uid] if uid else []), TOI_DA))):
        r['ma'] = r['ma'] if r['ma'] in ten else ghep(r['product'])
        r['ten'] = ten.get(r['ma']) or r['product']
        r['khoa'] = f"{r['ma'] or 'ten:' + bo_dau(r['product'])}|{r['loai']}"
        kq.append(r)
    return sorted(kq, key=lambda r: (r['created'], r['id']))


def _du(ds):
    """Các sự cố của 7 ngày gần nhất có đủ số khách khác nhau; không có đoạn nào đủ thì []."""
    for i in range(len(ds) - 1, -1, -1):
        dau = cong_ngay(ds[i]['created'][:10], 1 - NGAY)
        doan = [r for r in ds[:i + 1] if r['created'][:10] >= dau]
        if len({r['customer_id'] for r in doan}) >= NGUONG:
            return doan
    return []


def _lo(ds):
    """[{lo, khach}] nhiều khách trước. Lô viết khác hoa thường, khoảng trắng vẫn là một."""
    kq = {}
    for r in ds:
        g = kq.setdefault(bo_dau(r['lot'] or ''), dict(lo=(r['lot'] or '').strip(), k=set()))
        g['k'].add(r['customer_id'])
    return [dict(lo=g['lo'], khach=len(g['k'])) for g in sorted(kq.values(), key=lambda g: (g['lo'] == '', -len(g['k']), g['lo']))]


def nhom(db, uid=None):
    """Các nhóm, nhóm đang phải báo lên đầu. bao: None hoặc {khach, tu, den, lo[]}. Đã xử lý thì chỉ báo lại khi đủ số khách mới sau đó."""
    kho, xl = {}, {}
    for r in _doc(db, uid):
        kho.setdefault(r['khoa'], []).append(r)
    for r in rows(db.execute('SELECT x.*, u.name nguoi_ten FROM loi_lo_xl x LEFT JOIN users u ON u.id=x.nguoi WHERE x.id IN(SELECT MAX(id) FROM loi_lo_xl GROUP BY khoa)')):
        xl[r['khoa']] = r
    ra, moc = [], cong_ngay(hom_nay(), -CON_BAO)
    for k, ds in kho.items():
        x, cuoi = xl.get(k), ds[-1]
        moi = [r for r in ds if r['created'][:10] >= moc and (not x or r['id'] > x['den_id'])]
        du = _du(moi)
        ra.append(dict(khoa=k, ma=cuoi['ma'], ten=cuoi['ten'], loai=cuoi['loai'], khach=len({r['customer_id'] for r in ds}), so=len(ds), nang=sum(r['severity'] == 'Nặng' for r in ds),
                       dang_mo=sum(r['status'] == 'Đang xử lý' for r in ds), dau=ds[0]['created'][:10], cuoi=cuoi['created'][:10], lo=_lo(ds), cuoi_id=max(r['id'] for r in ds),
                       bao=dict(khach=len({r['customer_id'] for r in du}), tu=du[0]['created'][:10], den=du[-1]['created'][:10], lo=_lo(du), den_id=du[-1]['id']) if du else None,
                       xu_ly=dict(luc=x['luc'], nguoi=x['nguoi_ten'] or '', ghi_chu=x['ghi_chu'], them=len({r['customer_id'] for r in moi})) if x else None))
    return sorted(ra, key=lambda g: (not g['bao'], -(g['bao'] or g)['khach'], [-ord(c) for c in g['cuoi']], g['ten'], g['loai']))


def khach(db, khoa, uid, trang, moi):
    ds = [r for r in _doc(db, uid) if r['khoa'] == khoa][::-1]
    if not ds:
        raise Loi('Không tìm thấy nhóm lỗi này', 404)
    return {'tong': len(ds), 'trang': trang, 'moi': moi, 'ds': [{k: r[k] for k in ('id', 'customer_id', 'name', 'phone', 'lot', 'severity', 'status', 'created', 'occurred', 'description')} for r in ds[(trang - 1) * moi:trang * moi]]}


def xu_ly(db, khoa, nguoi, ghi_chu, uid=None):
    g = next((g for g in nhom(db, uid) if g['khoa'] == khoa), None)
    if not g:
        raise Loi('Không tìm thấy nhóm lỗi này', 404)
    core.chen(db, 'loi_lo_xl', dict(khoa=khoa, den_id=g['cuoi_id'], nguoi=nguoi, ghi_chu=ghi_chu, luc=bay_gio()))
    return g


def goi_y_lo(db, product):
    """[{lo, chu}]: các lô đã ghi cho sản phẩm này, rồi ngày hàng về ở màn Sản phẩm."""
    ma = hang.ghep_ten(hang.ten_sp(db))(product) if product else ''
    kq = [dict(lo=r[0], chu='Đã ghi trước đây') for r in db.execute("SELECT lot FROM incidents WHERE lot<>'' AND (product=? OR ma<>'' AND ma=?) GROUP BY lot ORDER BY MAX(id) DESC LIMIT 8", (product, ma))]
    ve = db.execute('SELECT ngay_ve FROM san_pham WHERE ma=?', (ma,)).fetchone() if ma else None
    return kq + ([dict(lo=f'Hàng về {ngay_vn(ve[0])}', chu='Ngày hàng về ở màn Sản phẩm')] if ve and ve[0] else [])


def loai_cua(db, ma, w, tham):
    """[{ten, so}] loại lỗi và [câu khách nói] của một sản phẩm, theo điều kiện kỳ xem w của báo cáo Sản phẩm."""
    ten = hang.ten_sp(db)
    ghep, dem, loi = hang.ghep_ten(ten), {}, []
    for r in db.execute(f"SELECT i.product, i.ma, i.loai_loi, i.description, i.severity, i.occurred, i.lot FROM incidents i JOIN customers c ON c.id=i.customer_id WHERE {w} ORDER BY i.occurred DESC, i.id DESC", tham):
        if ghep(r['ma'] or r['product']) == ma:
            t = r['loai_loi'] or 'Chưa ghi loại lỗi'
            dem[t] = dem.get(t, 0) + 1
            loi.append(dict(chu=r['description'][:300], muc=r['severity'], ngay=r['occurred'], lo=r['lot'] or ''))
    return [dict(ten=t, so=n) for t, n in sorted(dem.items(), key=lambda g: (-g[1], g[0]))], loi[:5]
