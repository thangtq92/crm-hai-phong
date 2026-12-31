"""Menu hay dùng ghim lên đầu thanh bên của dự án. Mỗi tài khoản một danh sách riêng ở từng dự án (users.tuy_chon.ghim);
chưa tự chọn thì theo danh sách quản lý đặt cho vai trò của mình (settings._ghim_vai)."""
import json

from . import ghim
from .api_quyen import _chi_quan_ly
from .core import Loi, nhat_ky, route

KHOA = '_ghim_vai'


def theo_vai(db):
    """{vai trò: [mã màn]} quản lý đã đặt."""
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA,)).fetchone()
    return ghim.doc(r[0]) if r else {}


def _vai(db):
    return db.execute('SELECT id,ten FROM vai_tro ORDER BY thu_tu,ten').fetchall()


def _luu_rieng(db, uid, tuy_chon):
    db.execute('UPDATE users SET tuy_chon=? WHERE id=?', (json.dumps(tuy_chon), uid))


def _luu_vai(db, v):
    db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', (KHOA, json.dumps(v)))


@route('POST', '/api/tuy_chon/ghim')
def cua_toi(x):
    """{ds}: danh sách của chính mình. ds = null: bỏ lựa chọn riêng, theo vai trò."""
    ds = x.body.get('ds', '')
    if ds is not None and (loi := ghim.sai(ds)):
        raise Loi(loi)
    cu = ghim.doc(x.user.get('tuy_chon'))
    cu.pop('ghim', None)
    _luu_rieng(x.db, x.user['id'], cu if ds is None else cu | {'ghim': ds})


@route('GET', '/api/vai_tro/ghim')
def xem_vai(x):
    _chi_quan_ly(x)
    v = theo_vai(x.db)
    return {'ds': [{'id': r[0], 'ten': r[1], 'ghim': v.get(r[0]) or []} for r in _vai(x.db)]}


@route('POST', '/api/vai_tro/ghim')
def dat_vai(x):
    """{vai, ds}: danh sách mặc định của một vai trò. Không đổi quyền; ai đã tự ghim thì giữ của người đó."""
    _chi_quan_ly(x)
    vai, ds = x.body.get('vai'), x.body.get('ds')
    if loi := ghim.sai(ds):
        raise Loi(loi)
    ten = next((r[1] for r in _vai(x.db) if r[0] == vai), None)
    if ten is None:
        raise Loi('Không có vai trò này', 404)
    moi = {k: v for k, v in theo_vai(x.db).items() if k != vai} | ({vai: ds} if ds else {})
    _luu_vai(x.db, moi)
    nhat_ky(x.db, x.user['id'], 'Ghim menu cho vai trò', f'{ten}: {len(ds)} menu')
