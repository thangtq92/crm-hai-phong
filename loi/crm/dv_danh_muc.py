"""Danh mục công việc của dự án Dịch vụ: tối đa hai cấp, người lập kế hoạch tự đặt. API ở api_dv_ke_ky.py.

Hạng mục vẫn giữ tên danh mục ở cột dv_hm.nhom (chữ), nên mọi chỗ lọc, gom, cổng đối tác đang dùng không phải đổi. Đổi tên ở đây thì đổi luôn ở hạng mục và yêu cầu đang dùng tên cũ.
Vì hạng mục chỉ giữ tên, tên danh mục không được trùng nhau, kể cả khác cấp."""
from . import core, dich_vu as dv
from .core import Loi, bay_gio, bo_dau, chen, chuoi, doc_int, nhat_ky, one, rows, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_dm(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, cha_id INTEGER, thu_tu INTEGER NOT NULL DEFAULT 0, bo INTEGER NOT NULL DEFAULT 0);
"""
TOI_DA = 100
_THEM = ('dv_hm', 'dv_yc')  # các bảng giữ tên danh mục ở cột nhom


def tao_san(db):
    """Lần đầu: lấy từ khai báo dự án rồi tới các loại hạng mục đang dùng. Chạy một lần, sau đó sửa trên màn."""
    if not db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_dv_danh_muc','1')").rowcount:
        return
    co = set()
    for t in [*dv.C.get('nhom', []), *(r[0] for r in db.execute("SELECT nhom FROM dv_hm WHERE bo=0 AND nhom<>'' GROUP BY nhom ORDER BY COUNT(*) DESC,nhom"))]:
        if (t := chuoi(t, 40)) and bo_dau(t) not in co and len(co) < TOI_DA:  # tên trong danh mục không trùng nhau, kể cả chỉ khác hoa thường
            co.add(bo_dau(t))
            chen(db, 'dv_dm', dict(ten=t, thu_tu=len(co)))


def doc(db):
    """[{id, ten, cha_id}] theo thứ tự: mỗi danh mục rồi tới các mục con của nó."""
    ds = rows(db.execute('SELECT id,ten,cha_id FROM dv_dm WHERE bo=0 ORDER BY thu_tu,id'))
    return [d for c in ds if not c['cha_id'] for d in (c, *(x for x in ds if x['cha_id'] == c['id']))]


def xem(db):
    """{ds [{id, ten, cha_id, so, yc}], la [{ten, so}]}. so: hạng mục đang dùng; yc: yêu cầu của khách đang dùng; la: loại gõ tay chưa có trong danh mục."""
    dung = {r[0]: r[1] for r in db.execute("SELECT nhom,COUNT(*) FROM dv_hm WHERE bo=0 AND nhom<>'' GROUP BY nhom")}
    yc = dict(db.execute("SELECT nhom,COUNT(*) FROM dv_yc WHERE bo=0 AND nhom<>'' GROUP BY nhom").fetchall())
    ds = [d | {'so': dung.pop(d['ten'], 0), 'yc': yc.get(d['ten'], 0)} for d in doc(db)]
    return {'ds': ds, 'la': [{'ten': t, 'so': n} for t, n in sorted(dung.items())][:60]}


def _lay(db, id_):
    d = one(db.execute('SELECT * FROM dv_dm WHERE id=? AND bo=0', (doc_int(id_, 'Danh mục'),)))
    if not d:
        raise Loi('Danh mục này không còn, tải lại để xem bản mới', 404)
    return d


def _doi(db, cu, moi):
    for bang in _THEM:
        db.execute(f'UPDATE {bang} SET nhom=?,updated=? WHERE nhom=?', (moi, bay_gio(), cu))


def luu(x, b):
    """{id?, ten, cha_id}. Thêm, đổi tên, hoặc chuyển sang nằm trong danh mục khác."""
    db, cu = x.db, _lay(x.db, b['id']) if b.get('id') else None
    ten, cha = chuoi(b.get('ten'), 40), doc_int(b.get('cha_id'), 'Danh mục cha') or None
    if not ten:
        raise Loi('Nhập tên danh mục')
    if any(bo_dau(d['ten']) == bo_dau(ten) and d['id'] != (cu or {}).get('id') for d in doc(db)):
        raise Loi(f'Đã có danh mục "{ten}"')
    if cha and (_lay(db, cha)['cha_id'] or cu and (cha == cu['id'] or db.execute('SELECT 1 FROM dv_dm WHERE cha_id=? AND bo=0', (cu['id'],)).fetchone())):
        raise Loi('Danh mục chỉ có hai cấp: mục đã có mục con, hoặc đang là mục con, thì không lồng thêm')
    cuoi = db.execute('SELECT COALESCE(MAX(thu_tu),0)+1,COUNT(*) FROM dv_dm WHERE bo=0').fetchone()
    if cu:
        sua(db, 'dv_dm', cu['id'], dict(ten=ten, cha_id=cha) | ({'thu_tu': cuoi[0]} if cha != cu['cha_id'] else {}))
        if ten != cu['ten']:
            _doi(db, cu['ten'], ten)
            nhat_ky(db, x.user['id'], 'Đổi tên danh mục', f"{cu['ten']} thành {ten}")
        return cu['id']
    if cuoi[1] >= TOI_DA:
        raise Loi(f'Tối đa {TOI_DA} danh mục')
    nhat_ky(db, x.user['id'], 'Thêm danh mục', ten)
    return chen(db, 'dv_dm', dict(ten=ten, cha_id=cha, thu_tu=cuoi[0]))


def xep(db, b):
    """{id, len}: đổi chỗ với mục liền trên (len: true) hoặc liền dưới, cùng cấp."""
    d = _lay(db, b.get('id'))
    ds = [r['id'] for r in doc(db) if r['cha_id'] == d['cha_id']]
    i = ds.index(d['id'])
    j = i + (-1 if b.get('len') is True else 1)
    if 0 <= j < len(ds):
        ds[i], ds[j] = ds[j], ds[i]
        db.executemany('UPDATE dv_dm SET thu_tu=? WHERE id=?', [(n, k) for n, k in enumerate(ds, 1)])


def bo(x, b):
    """{id, sang}: bỏ một danh mục. Còn hạng mục, yêu cầu dùng thì phải gửi sang: mã danh mục nhận, hoặc 0 để thành chưa xếp loại."""
    db, d = x.db, _lay(x.db, b.get('id'))
    if db.execute('SELECT 1 FROM dv_dm WHERE cha_id=? AND bo=0', (d['id'],)).fetchone():
        raise Loi('Danh mục còn mục con. Bỏ hoặc chuyển các mục con trước')
    n, yc = db.execute('SELECT (SELECT COUNT(*) FROM dv_hm WHERE nhom=? AND bo=0),(SELECT COUNT(*) FROM dv_yc WHERE nhom=? AND bo=0)', (d['ten'],) * 2).fetchone()
    if (n or yc) and b.get('sang') in (None, ''):
        raise Loi(f"Còn {' và '.join(f'{s} {t}' for s, t in ((n, 'hạng mục'), (yc, 'yêu cầu')) if s)} thuộc danh mục này. Chọn danh mục nhận trước khi bỏ", 409)
    sang = doc_int(b.get('sang'), 'Danh mục nhận')
    if sang == d['id']:
        raise Loi('Chọn danh mục khác để nhận')
    _doi(db, d['ten'], _lay(db, sang)['ten'] if sang else '')
    sua(db, 'dv_dm', d['id'], dict(bo=1))
    nhat_ky(db, x.user['id'], 'Bỏ danh mục', d['ten'])
