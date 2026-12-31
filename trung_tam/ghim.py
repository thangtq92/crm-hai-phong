"""Menu hay dùng ghim lên đầu thanh bên của Trung tâm. Hai khu riêng nhau: qt = /admin, nd = trang làm việc.
Mỗi tài khoản một danh sách ở từng khu; chưa tự chọn thì theo danh sách Chủ hệ thống đặt cho vai của mình. Menu trong từng dự án lưu ở chính dự án đó (loi/crm/api_ghim.py)."""
import json

from . import cai_dat_ht, nen
from .nen import VAI, Loi, nhat_ky, route
from .noi import nap_loi

luat = nap_loi('ghim_chung', 'ghim.py')
KHU = {'qt': 'Quản trị', 'nd': 'Trang làm việc'}


def khoi_tao():
    nen.db().executescript('CREATE TABLE IF NOT EXISTS ghim(tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), khu TEXT NOT NULL, ds TEXT NOT NULL, PRIMARY KEY(tai_khoan_id, khu)) WITHOUT ROWID;')


def cua(u):
    """{'rieng': {khu: ds}, 'vai': {khu: ds}} để trang chọn: có riêng thì dùng riêng."""
    v = cai_dat_ht.lay()['ghim_vai']
    return {'rieng': {r[0]: json.loads(r[1]) for r in nen.db().execute('SELECT khu,ds FROM ghim WHERE tai_khoan_id=?', (u['id'],))},
            'vai': {k: v.get(f"{k}:{u['vai_he_thong']}") or [] for k in KHU}}


def _khu(k):
    if not isinstance(k, str) or k not in KHU:
        raise Loi('Khu menu chưa đúng')
    return k


def _luu(uid, k, ds):
    if ds is None:
        nen.db().execute('DELETE FROM ghim WHERE tai_khoan_id=? AND khu=?', (uid, k))
    else:
        nen.db().execute('INSERT OR REPLACE INTO ghim VALUES(?,?,?)', (uid, k, json.dumps(ds)))


@route('POST', '/tt/api/ghim')
def cua_toi(x):
    """{khu, ds}. ds = null: bỏ lựa chọn riêng, theo vai."""
    k, ds = _khu(x.body.get('khu')), x.body.get('ds', '')
    if ds is not None and (loi := luat.sai(ds)):
        raise Loi(loi)
    _luu(x.user['id'], k, ds)


@route('GET', '/tt/api/ghim/vai', vai=('chu',))
def xem_vai(x):
    v, k = cai_dat_ht.lay()['ghim_vai'], _khu(x.q.get('khu'))
    return {'ds': [{'id': i, 'ten': t, 'ghim': v.get(f'{k}:{i}') or []} for i, t in VAI.items() if k == 'nd' or i != 'thanh_vien']}


@route('POST', '/tt/api/ghim/vai', vai=('chu',))
def dat_vai(x):
    k, vai, ds = _khu(x.body.get('khu')), x.body.get('vai'), x.body.get('ds')
    if not isinstance(vai, str) or vai not in VAI:
        raise Loi('Không có vai này', 404)
    if loi := luat.sai(ds):
        raise Loi(loi)
    v = {i: d for i, d in cai_dat_ht.lay()['ghim_vai'].items() if i != f'{k}:{vai}'}
    cai_dat_ht.dat('ghim_vai', v | ({f'{k}:{vai}': ds} if ds else {}))
    nhat_ky(x.user['id'], cai_dat_ht.VIEC, f'Ghim menu {KHU[k]} cho {VAI[vai]}: {len(ds)} menu')
