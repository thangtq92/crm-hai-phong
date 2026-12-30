"""Nhân sự, mảng Hồ sơ: tệp Word, Excel, PDF gắn vào hồ sơ nhân viên (nv) hoặc một hợp đồng lao động (hd). Kho trên đĩa ở loi/crm/kho_tep.py. ns_ho_so.py nạp tệp này.

Quyền: tệp hợp đồng thì Quản trị nhân sự, Chủ hệ thống và chính người đó xem được. Tệp hồ sơ (đơn, bằng cấp, đánh giá) chỉ Quản trị nhân sự và Chủ hệ thống,
kể cả Quản trị nhân sự cũng không xem, không sửa được tệp hồ sơ của chính mình. Tải lên và bỏ: Quản trị nhân sự, Chủ hệ thống."""
import importlib.util
import os

from . import nen
from . import ns_ho_so as H
from . import ns_nen as N
from .nen import Loi, Tep, one, route, rows

# Nạp đúng một tệp, không nạp gói crm của dự án (xem anh.py)
_s = importlib.util.spec_from_file_location('kho_tep', os.path.join(nen.LOI, 'crm', 'kho_tep.py'))
K = importlib.util.module_from_spec(_s)
_s.loader.exec_module(K)
_kho = K.Kho(Loi)
THU_MUC = os.path.join(os.path.dirname(nen.DB_PATH), 'anh', 'tai-lieu')
TOI_DA = 50  # tệp mỗi hồ sơ, mỗi hợp đồng
COT = 'id,doi_id,ten,duoi,nang,luc'


def _cua_minh(x, nv_id):
    minh = N.cua(x.user)
    return bool(minh) and minh['id'] == nv_id


def _duoc(x, loai, nv_id):
    if loai == 'nv':
        return N.la_hr(x.user) and (x.la('chu') or not _cua_minh(x, nv_id))
    return N.la_hr(x.user) or _cua_minh(x, nv_id)


def gan(d, x, n, hop_dong, hr):
    """Gắn tệp vào câu trả lời hồ sơ của người n: mỗi hợp đồng thêm tep; trả danh sách tệp hồ sơ, None khi người đang xem không được thấy."""
    theo = {}
    if hop_dong:
        for r in rows(d.execute(f"SELECT {COT} FROM tep WHERE loai='hd' AND bo=0 AND doi_id IN({','.join('?' * len(hop_dong))}) ORDER BY id DESC", [h['id'] for h in hop_dong])):
            theo.setdefault(r.pop('doi_id'), []).append(r)
    for h in hop_dong:
        h['tep'] = theo.get(h['id'], [])
    if not hr or not _duoc(x, 'nv', n['id']):
        return None
    return rows(d.execute(f"SELECT {COT} FROM tep WHERE loai='nv' AND bo=0 AND doi_id=? ORDER BY id DESC", (n['id'],)))


def _noi(x, loai, id_, sua=False):
    """Nơi gắn tệp → (id, nhân viên). Không được đụng thì báo như không có."""
    if loai not in ('nv', 'hd'):
        raise Loi('Chưa rõ tệp thuộc phần nào')
    if loai == 'hd':
        h = one(N.db().execute('SELECT * FROM hop_dong WHERE id=?', (nen.so_nguyen(id_, 'Hợp đồng'),)))
        if not h or h['bo'] and (sua or not N.la_hr(x.user)):
            raise Loi('Không tìm thấy hợp đồng này', 404)
        id_, nv = h['id'], N.nhan_vien(h['nv_id'])
    else:
        nv = N.nhan_vien(id_)
        id_ = nv['id']
    if not _duoc(x, loai, nv['id']):
        raise Loi('Tệp trong hồ sơ của bạn do Chủ hệ thống giữ' if sua else 'Không tìm thấy tệp này', 403 if sua else 404)
    return id_, nv


def _ghi_nk(x, viec, loai, nv):
    nen.nhat_ky(x.user['id'], viec, f"{H._ai(nv)}: {'hợp đồng lao động' if loai == 'hd' else 'hồ sơ nhân viên'}")


def _luu(x, loai, doi, ten, duoi, ma):
    """→ (id dòng tệp, đã có sẵn chưa)."""
    with N.ghi() as d:
        # Mạng chậm bấm lại: đúng tệp đó đã có thì trả dòng cũ, không thêm dòng thứ hai
        if cu := one(d.execute('SELECT id FROM tep WHERE loai=? AND doi_id=? AND ma=? AND bo=0', (loai, doi, ma))):
            return cu['id'], True
        if d.execute('SELECT COUNT(*) FROM tep WHERE loai=? AND doi_id=? AND bo=0', (loai, doi)).fetchone()[0] >= TOI_DA:
            raise Loi(f'Đã có {TOI_DA} tệp ở đây. Bỏ bớt tệp cũ rồi tải lên')
        return nen.chen(d, 'tep', {'loai': loai, 'doi_id': doi, 'ten': ten, 'duoi': duoi, 'nang': len(x.raw), 'ma': ma, 'boi': x.user['id'], 'luc': N.gio().isoformat(timespec='seconds')}), False


@route('POST', '/tt/api/ns/ho-so/tep', vai=H.HR, raw=True)
def them(x):
    """?loai=nv|hd &id= &ten=tên tệp, thân là nội dung tệp → {id, da_co?}"""
    loai = x.q.get('loai')
    doi, nv = _noi(x, loai, x.q.get('id'), True)
    ten, duoi = _kho.kiem(x.raw, x.q.get('ten'))
    id_, da_co = _luu(x, loai, doi, ten, duoi, _kho.ghi(THU_MUC, x.raw, x.user['id']))
    if da_co:
        return {'id': id_, 'da_co': True}
    _ghi_nk(x, 'Tải tệp lên', loai, nv)
    return {'id': id_}


def _lay(x, id_, sua=False):
    r = one(N.db().execute('SELECT * FROM tep WHERE id=? AND bo=0', (nen.so_nguyen(id_, 'Tệp'),)))
    if not r:
        raise Loi('Không tìm thấy tệp này', 404)
    return r, _noi(x, r['loai'], r['doi_id'], sua)[1]


@route('GET', '/tt/api/ns/ho-so/tep/tai')
def tai(x):
    """?id= → tải tệp về"""
    r, nv = _lay(x, x.q.get('id'))
    d = _kho.doc(THU_MUC, r['ma'])
    _ghi_nk(x, 'Tải tệp về', r['loai'], nv)
    return Tep(r['ten'], K.MIME, d)


@route('POST', '/tt/api/ns/ho-so/tep/bo', vai=H.HR)
def bo(x):
    """Chỉ ẩn khỏi hồ sơ. Tệp trên đĩa vẫn giữ để lấy lại được khi bỏ nhầm."""
    with N.ghi() as d:
        r, nv = _lay(x, x.body.get('id'), True)
        nen.sua(d, 'tep', r['id'], {'bo': 1})
    _ghi_nk(x, 'Bỏ tệp', r['loai'], nv)
