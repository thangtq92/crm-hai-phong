"""Chủ đề tin tức một người đã bấm Lưu khi đang đọc: tin cùng chủ đề lên trước ở Tin tức ngoài giờ. Khác với Chọn chủ đề, báo (tin_tuc.py), là nơi quyết định lấy những chủ đề nào."""
from . import nen, tin_nguon
from .nen import Loi, route

SCHEMA = """
CREATE TABLE IF NOT EXISTS tin_thich(tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), chu_de TEXT NOT NULL, PRIMARY KEY(tai_khoan_id,chu_de)) WITHOUT ROWID;
"""


def cua(uid):
    co = {r[0] for r in nen.db().execute('SELECT chu_de FROM tin_thich WHERE tai_khoan_id=?', (uid,))}
    return [c for c in tin_nguon.CHU_DE if c in co]


def dat(uid, cd, co):
    nen.db().execute('INSERT OR IGNORE INTO tin_thich VALUES(?,?)' if co else 'DELETE FROM tin_thich WHERE tai_khoan_id=? AND chu_de=?', (uid, cd))


def giu(uid, chu_de):
    """Vừa lưu lựa chọn mới: chủ đề không còn chọn thì cũng thôi ưu tiên."""
    for c in cua(uid):
        if c not in chu_de:
            dat(uid, c, False)


@route('POST', '/tt/api/tin-tuc/thich')
def thich(x):
    """{chu_de: mã, co: true|false}, chỉ của chính mình → {thich: [mã]}."""
    cd, co = x.body.get('chu_de'), x.body.get('co')
    if not isinstance(cd, str) or cd not in tin_nguon.CHU_DE or not isinstance(co, bool):
        raise Loi('Chủ đề này không có')
    dat(x.user['id'], cd, co)
    return {'thich': cua(x.user['id'])}
