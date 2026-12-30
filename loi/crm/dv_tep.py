"""Tệp Word, Excel, PDF của dự án Dịch vụ: gắn vào hợp đồng (hd) hoặc hồ sơ chung của dự án (hs). API ở api_dv_tep.py, kho trên đĩa ở kho_tep.py.

Quyền: tệp hồ sơ theo quyền màn Hồ sơ dự án. Tệp hợp đồng thường ghi giá trị, nên ngoài quyền xem hợp đồng còn phải có quyền xem tiền.
Luôn tìm theo mã dòng rồi kiểm quyền, không có đường nào đọc thẳng bằng mã nội dung. Cổng của khách không thấy các tệp này."""
import os

from . import core, dv_mkt as M, kho_tep
from .core import Loi, Tep, bay_gio, chen, chuoi, doc_int, nhat_ky, one, rows, sua

core.SCHEMA += """
-- Tài liệu của dự án Dịch vụ. loai hd: doi_id là hợp đồng; hs: hồ sơ chung, doi_id = 0. ma là dấu nội dung, tệp thật ở <dữ liệu>/anh/tai-lieu. Luật ở dv_tep.py
CREATE TABLE IF NOT EXISTS dv_tep(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, doi_id INTEGER NOT NULL DEFAULT 0, ten TEXT NOT NULL, duoi TEXT NOT NULL, nang INTEGER NOT NULL, ma TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS dv_tep_doi ON dv_tep(loai, doi_id, bo);
"""
_kho = kho_tep.Kho(Loi)
XEM = {'hd': ('hop-dong', 'hd_tien'), 'hs': ('ho-so-da',)}
SUA = {'hd': ('hop-dong', 'hd_tien', 'hd_sua'), 'hs': ('ho-so-da', 'hs_sua')}
TOI_DA = {'hd': 50, 'hs': 300}
COT = 't.id,t.ten,t.duoi,t.nang,t.luc,t.boi'


def thu_muc():
    return os.path.join(os.path.dirname(core.DB_PATH), 'anh', 'tai-lieu')


def duoc(x, loai, can=XEM):
    return all(x.co(q) for q in can[loai])


def _chan(x, loai, can):
    if loai not in XEM:
        raise Loi('Chưa rõ tệp thuộc phần nào')
    if not duoc(x, loai, can):
        raise Loi('Bạn chưa được mở quyền với các tệp này', 403)


def cua_hd(x, hd_id):
    """Tệp của một hợp đồng để ghép vào ngăn chi tiết; None khi người này không được xem."""
    if not duoc(x, 'hd'):
        return None
    return {'ds': rows(x.db.execute(f"SELECT {COT} FROM dv_tep t WHERE t.loai='hd' AND t.doi_id=? AND t.bo=0 ORDER BY t.id DESC LIMIT ?", (hd_id, TOI_DA['hd']))), 'sua': duoc(x, 'hd', SUA)}


def ds(x):
    """Tệp hồ sơ chung, có ô tìm và phân trang."""
    _chan(x, 'hs', XEM)
    moi, trang = M.trang(x.q)
    dk, a = "t.loai='hs' AND t.bo=0", []
    if t := core.bo_dau(chuoi(x.q.get('q'), 80)):
        dk, a = dk + " AND instr(bo_dau(t.ten),?)>0", [t]
    return {'ds': rows(x.db.execute(f'SELECT {COT} FROM dv_tep t WHERE {dk} ORDER BY t.id DESC LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi))),
            'tong': x.db.execute(f'SELECT COUNT(*) FROM dv_tep t WHERE {dk}', a).fetchone()[0], 'trang': trang, 'moi': moi}


def them(x):
    loai = x.q.get('loai')
    _chan(x, loai, SUA)
    doi = M.lay(x.db, 'hd', x.q.get('id'))['id'] if loai == 'hd' else 0
    ten, duoi = _kho.kiem(x.raw, x.q.get('ten'))
    if x.db.execute('SELECT COUNT(*) FROM dv_tep WHERE loai=? AND doi_id=? AND bo=0', (loai, doi)).fetchone()[0] >= TOI_DA[loai]:
        raise Loi(f'Đã có {TOI_DA[loai]} tệp ở đây. Bỏ bớt tệp cũ rồi tải lên')
    ma = _kho.ghi(thu_muc(), x.raw, x.user['id'])
    # Mạng chậm bấm lại: đúng tệp đó đã có thì trả dòng cũ, không thêm dòng thứ hai
    if cu := one(x.db.execute('SELECT id FROM dv_tep WHERE loai=? AND doi_id=? AND ma=? AND bo=0', (loai, doi, ma))):
        return {'id': cu['id'], 'da_co': True}
    id_ = chen(x.db, 'dv_tep', dict(loai=loai, doi_id=doi, ten=ten, duoi=duoi, nang=len(x.raw), ma=ma, boi=x.user['id'], luc=bay_gio()))
    _ghi_nk(x, loai, doi, 'Tải tệp lên', ten)
    return {'id': id_}


def _ghi_nk(x, loai, doi, viec, ten):
    if loai == 'hd':
        M.nk(x.db, 'hd', doi, x.user['id'], viec, ten)
    nhat_ky(x.db, x.user['id'], viec, f"{'Hợp đồng' if loai == 'hd' else 'Hồ sơ dự án'}: {ten}")


def _lay(x, id_, can):
    r = one(x.db.execute('SELECT * FROM dv_tep WHERE id=? AND bo=0', (doc_int(id_, 'Mã'),)))
    if not r or not duoc(x, r['loai'], can):  # báo như không có, để không dò được mã nào đang có tệp
        raise Loi('Không có tệp này, hoặc bạn không được xem', 404)
    if r['loai'] == 'hd':
        M.lay(x.db, 'hd', r['doi_id'])  # hợp đồng đã bỏ thì tệp của nó cũng không lấy được
    return r


def tai(x):
    r = _lay(x, x.q.get('id'), XEM)
    d = _kho.doc(thu_muc(), r['ma'])
    nhat_ky(x.db, x.user['id'], 'Tải tệp về', f"{'Hợp đồng' if r['loai'] == 'hd' else 'Hồ sơ dự án'}: {r['ten']}")
    return Tep(r['ten'], kho_tep.MIME, d)


def bo(x):
    """Chỉ ẩn khỏi danh sách. Tệp trên đĩa vẫn giữ để lấy lại được khi bỏ nhầm."""
    r = _lay(x, x.body.get('id'), SUA)
    sua(x.db, 'dv_tep', r['id'], {'bo': 1})
    _ghi_nk(x, r['loai'], r['doi_id'], 'Bỏ tệp', r['ten'])

