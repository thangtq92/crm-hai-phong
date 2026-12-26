"""Nguồn đơn bên ngoài (GIAO-KEO.md mục 6). Mỗi nguồn một tệp; phần dùng chung: khóa bí mật và chặn sửa đơn ở hai nơi."""
import json
import os

from .. import core
from ..core import Loi

TEN = {'pancake': 'Pancake'}


def _tep():
    return os.path.join(os.path.dirname(core.DB_PATH), 'bi-mat.json')


def _doc_tep():
    try:
        with open(_tep(), encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def lay_khoa(nguon):
    return str(_doc_tep().get(nguon) or '')


def luu_khoa(nguon, khoa):
    """khoa rỗng = xóa. Chỉ nằm trong bi-mat.json cạnh tệp dữ liệu: không vào CSDL nên cũng không vào bản sao lưu."""
    d = _doc_tep()
    d.pop(nguon, None)
    if khoa:
        d[nguon] = khoa
    tam = _tep() + '.tam'
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(d, f)
    os.replace(tam, _tep())


def cau_hinh(db, nguon):
    r = db.execute('SELECT value FROM settings WHERE key=?', ('nguon_' + nguon,)).fetchone()
    return json.loads(r[0]) if r else {}


def ghi_cau_hinh(db, nguon, d):
    db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
               ('nguon_' + nguon, json.dumps(d, ensure_ascii=False)))


def chan_sua(db, o):
    """Đơn kéo từ nơi khác về thì trạng thái, tiền do nơi đó quyết. Tắt kết nối rồi thì sửa được ở đây."""
    if o['nguon'] in TEN and cau_hinh(db, o['nguon']).get('bat'):
        raise Loi(f"Đơn này lấy từ {TEN[o['nguon']]}. Hãy sửa ở {TEN[o['nguon']]}, CRM tự cập nhật theo sau ít phút")
