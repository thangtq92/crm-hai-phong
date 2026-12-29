"""Bối cảnh 3D mặc định của từng người: đặt một lần, mở trên máy nào cũng thấy cảnh đó. Mỗi người chỉ đặt được cho chính mình."""
import json

from . import nen
from .nen import Loi, route

# Nơi có bối cảnh 3D và mã các cảnh, khớp với vp-boi-canh.js, bo-nao-canh.js, sa-ban-canh.js (kiem/vp_phong_kiem.py so hai bên)
# Nơi có bối cảnh 3D và mã các cảnh, khớp với vp-boi-canh.js, bo-nao-canh.js (kiem/vp_phong_kiem.py so hai bên)
CANH = {'van-phong': ('ngang', 'thap', 'co', 'cang', 'dem', 'ho', 'doi'),
        'bo-nao': ('dem', 'may', 'sao', 'nuoc', 'ngan-ha', 'hanh-tinh'),
        'phong-may': ('goc', 'cang', 'dem', 'vuon')}


def cua(uid):
    """{nơi: mã cảnh mặc định}. Cảnh đã bỏ khỏi CRM thì coi như chưa đặt."""
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (f'boi_canh:{uid}',)).fetchone()
    return {k: v for k, v in json.loads(r[0]).items() if v in CANH.get(k, ())} if r else {}


def dat(db, uid, noi, ma):
    moi = cua(uid) | {noi: ma}
    db.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (f'boi_canh:{uid}', json.dumps(moi)))
    return moi


@route('POST', '/tt/api/toi/boi-canh')
def luu(x):
    """{noi, ma} đặt cảnh mặc định của chính người gọi. Trả {canh: {nơi: mã}}."""
    noi, ma = x.body.get('noi'), x.body.get('ma')
    if not isinstance(noi, str) or noi not in CANH:
        raise Loi('Không có nơi này')
    if not isinstance(ma, str) or ma not in CANH[noi]:
        raise Loi('Không có bối cảnh này')
    return {'canh': dat(x.db, x.user['id'], noi, ma)}
