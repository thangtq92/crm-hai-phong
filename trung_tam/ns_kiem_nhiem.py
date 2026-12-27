"""Nhân sự, mảng Hồ sơ: vị trí kiêm nhiệm. Hợp đồng chung: NHAN-SU.md, mục Kiêm nhiệm.
Vị trí chính vẫn là ba cột phong_id, chuc_danh, quan_ly_id của nhan_vien: quân số, công, lương, người duyệt đơn chỉ tính theo đó.
Kiêm nhiệm chỉ để biết người này còn làm ở đâu, không mở thêm quyền xem hay duyệt. ns_ho_so.py nạp tệp này."""
from . import nen
from . import ns_chuc_danh as CD
from . import ns_ho_so as H
from . import ns_nen as N
from .nen import Loi, one, route, rows

TOI_DA = 10


# ---------- Luật ----------
def _ten(phong, chuc):
    return ', '.join(i for i in (phong, chuc) if i)


def _con(d, nv_id, tru=0):
    """Những vị trí kiêm nhiệm chưa kết thúc, gồm cả vị trí hẹn ngày tới."""
    return rows(d.execute("SELECT k.*,p.ten phong FROM kiem_nhiem k JOIN phong p ON p.id=k.phong_id WHERE k.nv_id=? AND k.id<>? AND (k.den='' OR k.den>=?) ORDER BY k.tu,k.id", (nv_id, tru, N.nay())))


def _trung(a_phong, a_chuc, b_phong, b_chuc):
    return a_phong == b_phong and a_chuc.casefold() == b_chuc.casefold()


def _doc(b, n):
    """Đọc và kiểm một vị trí gửi lên của người n (cần ngay_vao)."""
    if not isinstance(b, dict):
        raise Loi('Vị trí kiêm nhiệm chưa đúng')
    o = {'phong_id': H._ma(b.get('phong_id'), 'Phòng'), 'chuc_danh': H._chu(b.get('chuc_danh'), 80)}
    if not o['phong_id']:
        raise Loi('Chọn phòng kiêm nhiệm')
    if not o['chuc_danh']:
        raise Loi('Chọn chức danh kiêm nhiệm')
    o['tu'] = N.ngay(b.get('tu') or max(N.nay(), n['ngay_vao']), 'Ngày bắt đầu kiêm nhiệm')
    o['den'] = N.ngay(b.get('den'), 'Ngày kết thúc kiêm nhiệm', rong=True)
    if o['tu'] < n['ngay_vao']:
        raise Loi(f"Ngày bắt đầu kiêm nhiệm phải từ ngày vào làm {H._vn(n['ngay_vao'])} trở đi")
    if o['tu'] > H._cong(N.nay(), 366):
        raise Loi('Ngày bắt đầu kiêm nhiệm xa quá một năm, kiểm tra lại năm')
    if o['den'] and o['den'] < o['tu']:
        raise Loi('Ngày kết thúc phải từ ngày bắt đầu trở đi')
    return o


def _kiem(d, n, o, tru=0, giu=''):
    """Phòng còn dùng, chức danh có trong danh sách (giu = tên đang có, để nguyên được), không trùng vị trí chính hay vị trí kiêm nhiệm khác, không quá trần. Gọi trong ghi(). Trả tên phòng."""
    p = H._dong_ma('phong', o['phong_id'], 'Phòng')
    if p['an']:
        raise Loi(f"Phòng {p['ten']} đã ẩn, chọn phòng khác")
    if not n['phong_id']:
        raise Loi('Xếp phòng chính trước rồi mới thêm kiêm nhiệm')
    o['chuc_danh'] = CD.chuan(d, o['chuc_danh'], giu)
    if _trung(n['phong_id'], n['chuc_danh'], o['phong_id'], o['chuc_danh']):
        raise Loi(f"{_ten(p['ten'], o['chuc_danh'])} đang là vị trí chính. Chọn phòng khác hoặc chức danh khác")
    co = _con(d, n['id'], tru)
    if any(_trung(k['phong_id'], k['chuc_danh'], o['phong_id'], o['chuc_danh']) for k in co):
        raise Loi(f"{n['ten']} đã kiêm nhiệm {_ten(p['ten'], o['chuc_danh'])} rồi")
    if len(co) >= TOI_DA:
        raise Loi(f'Mỗi người kiêm nhiệm tối đa {TOI_DA} vị trí. Bỏ bớt vị trí không còn làm')
    return p['ten']


def _dung(d, k):
    """Thôi kiêm nhiệm từ hôm nay. Vị trí chưa qua ngày nào thì bỏ hẳn, còn lại giữ để tra về sau."""
    qua = H._cong(N.nay(), -1)
    if k['tu'] > qua:
        d.execute('DELETE FROM kiem_nhiem WHERE id=?', (k['id'],))
    else:
        nen.sua(d, 'kiem_nhiem', k['id'], {'den': qua})


# ---------- Cho ns_ho_so.py gọi ----------
def them_nhieu(d, n, ds):
    """Lúc thêm nhân viên mới. ds = [{phong_id, chuc_danh, tu}]. Trả tên các vị trí để ghi nhật ký."""
    if not isinstance(ds, list) or len(ds) > TOI_DA:
        raise Loi(f'Mỗi người kiêm nhiệm tối đa {TOI_DA} vị trí')
    kq = []
    for b in ds:
        o = _doc(b, n)
        kq.append(_ten(_kiem(d, n, o), o['chuc_danh']))
        nen.chen(d, 'kiem_nhiem', o | {'nv_id': n['id'], 'tao': N.gio().isoformat()})
    return kq


def chan_doi_chinh(d, n, phong_id, chuc_danh):
    """Đổi phòng, chức danh chính không được trùng vị trí đang kiêm nhiệm."""
    co = _con(d, n['id'])
    if co and not phong_id:
        raise Loi('Người này đang kiêm nhiệm nên phải có phòng chính')
    k = next((k for k in co if _trung(k['phong_id'], k['chuc_danh'], phong_id, chuc_danh)), None)
    if k:
        raise Loi(f"{n['ten']} đang kiêm nhiệm {_ten(k['phong'], k['chuc_danh'])}. Bấm Đặt làm chính ở vị trí đó để đổi")


def ket_thuc(d, nv_id, ngay):
    """Nghỉ việc: mọi vị trí kiêm nhiệm hết theo ngày làm cuối. Trả số vị trí."""
    a = d.execute('DELETE FROM kiem_nhiem WHERE nv_id=? AND tu>?', (nv_id, ngay)).rowcount
    return a + d.execute("UPDATE kiem_nhiem SET den=? WHERE nv_id=? AND (den='' OR den>?)", (ngay, nv_id, ngay)).rowcount


def dem_phong(d, phong_id):
    """Số người phòng khác đang, hoặc đã hẹn ngày, kiêm nhiệm ở phòng này."""
    return d.execute("SELECT COUNT(DISTINCT k.nv_id) FROM kiem_nhiem k JOIN nhan_vien n ON n.id=k.nv_id WHERE k.phong_id=? AND (k.den='' OR k.den>=?) AND n.phong_id<>k.phong_id AND NOT(n.nghi_viec=1 AND n.ngay_nghi<?)", (phong_id, N.nay(), N.nay())).fetchone()[0]


def vi_tri(d, nv_id, cu=False):
    """Danh sách để hiện trong hồ sơ. tt: dang | sap (chưa tới ngày) | cu (đã thôi, chỉ khi cu=True)."""
    nay = N.nay()
    ds = rows(d.execute("SELECT k.id,k.phong_id,p.ten phong,k.chuc_danh,k.tu,k.den FROM kiem_nhiem k JOIN phong p ON p.id=k.phong_id WHERE k.nv_id=? AND (? OR k.den='' OR k.den>=?) ORDER BY k.den<>'' AND k.den<?,k.tu,k.id LIMIT 60", (nv_id, int(cu), nay, nay)))
    return [k | {'tt': 'sap' if k['tu'] > nay else 'cu' if k['den'] and k['den'] < nay else 'dang'} for k in ds]


# ---------- API ----------
def _lay(d, id_):
    """(dòng kiêm nhiệm chưa kết thúc, nhân viên)."""
    k = one(d.execute('SELECT k.*,p.ten phong FROM kiem_nhiem k JOIN phong p ON p.id=k.phong_id WHERE k.id=?', (nen.so_nguyen(id_, 'Vị trí'),)))
    if not k:
        raise Loi('Vị trí này không còn. Đóng hồ sơ rồi mở lại', 404)
    if k['den'] and k['den'] < N.nay():
        raise Loi(f"Vị trí này đã kết thúc ngày {H._vn(k['den'])}")
    return k, H._con_lam(k['nv_id'], 'người')


@route('POST', '/tt/api/ns/ho-so/kiem-nhiem', vai=H.HR)
def luu(x):
    """Có id: sửa một vị trí. Không id: thêm cho nv_id. {phong_id, chuc_danh, tu, den}."""
    b, id_ = x.body, H._ma(x.body.get('id'), 'Vị trí')
    with N.ghi() as d:
        cu, n = _lay(d, id_) if id_ else (None, H._con_lam(b.get('nv_id'), 'người'))
        o = _doc({**cu, **{k: b[k] for k in ('phong_id', 'chuc_danh', 'tu', 'den') if k in b}} if cu else b, n)
        phong = _kiem(d, n, o, id_ or 0, cu['chuc_danh'] if cu else '')
        if cu:
            nen.sua(d, 'kiem_nhiem', id_, o)
        else:
            id_ = nen.chen(d, 'kiem_nhiem', o | {'nv_id': n['id'], 'tao': N.gio().isoformat()})
    moi = _ten(phong, o['chuc_danh']) + f", từ {H._vn(o['tu'])}" + (f" tới {H._vn(o['den'])}" if o['den'] else '')
    nen.nhat_ky(x.user['id'], 'Sửa kiêm nhiệm' if cu else 'Thêm kiêm nhiệm', f'{H._ai(n)}: ' + (f"{_ten(cu['phong'], cu['chuc_danh'])} thành " if cu else '') + moi)
    return {'id': id_}


@route('POST', '/tt/api/ns/ho-so/kiem-nhiem/bo', vai=H.HR)
def bo(x):
    with N.ghi() as d:
        k, n = _lay(d, x.body.get('id'))
        _dung(d, k)
    nen.nhat_ky(x.user['id'], 'Thôi kiêm nhiệm', f"{H._ai(n)}: {_ten(k['phong'], k['chuc_danh'])}")


@route('POST', '/tt/api/ns/ho-so/kiem-nhiem/chinh', vai=H.HR)
def dat_chinh(x):
    """Đổi vị trí này lên làm chính, vị trí chính cũ thành kiêm nhiệm từ hôm nay. Người quản lý trực tiếp giữ nguyên."""
    with N.ghi() as d:
        k, n = _lay(d, x.body.get('id'))
        if k['tu'] > N.nay():
            raise Loi(f"Vị trí này bắt đầu từ {H._vn(k['tu'])}, tới ngày đó mới đặt làm chính được")
        cu = d.execute('SELECT ten,truong_id FROM phong WHERE id=?', (n['phong_id'],)).fetchone()
        _dung(d, k)
        nen.sua(d, 'nhan_vien', n['id'], {'phong_id': k['phong_id'], 'chuc_danh': k['chuc_danh'], 'sua': N.gio().isoformat()})
        nen.chen(d, 'kiem_nhiem', {'nv_id': n['id'], 'phong_id': n['phong_id'], 'chuc_danh': n['chuc_danh'], 'tu': N.nay(), 'tao': N.gio().isoformat()})
    bao = []
    if n['phong_id'] != k['phong_id']:
        bao.append(f"Công, lương tháng chưa chốt tính vào phòng {k['phong']}")
        if not n['quan_ly_id']:
            bao.append(f"Người duyệt đơn đổi theo trưởng phòng {k['phong']}")
        if cu['truong_id'] == n['id']:
            bao.append(f"{n['ten']} vẫn là trưởng phòng {cu['ten']}")
    nen.nhat_ky(x.user['id'], 'Đổi vị trí chính', f"{H._ai(n)}: {_ten(cu['ten'], n['chuc_danh'])} thành {_ten(k['phong'], k['chuc_danh'])}, vị trí cũ chuyển thành kiêm nhiệm")
    return {'bao': bao}
