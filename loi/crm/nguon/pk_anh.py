"""Ảnh sản phẩm từ POS Cake: tải về kho ảnh của dự án để mọi màn cùng hiện. Sản phẩm đã có ảnh do người trong CRM chọn thì giữ nguyên.

Chỉ tải từ máy chủ ảnh của Pancake qua https, không đi theo chuyển hướng, không gửi khóa API kèm theo."""
import json
import os
import time
import urllib.request
from urllib.parse import quote, urlsplit

from .. import api_anh, core
from ..core import Loi, bay_gio, cong_ngay, hom_nay
from . import pancake as pc

MA, TEN, NHIP = 'anh', 'Ảnh sản phẩm', 50
NANG = 8_000_000  # ảnh gốc ở POS Cake thường nặng hơn ảnh gửi từ trình duyệt; bản nhỏ do trình duyệt làm sau (anhNho trong core.js)
MOT_LUOT = 40  # giây tối đa mỗi lượt, còn lại để lượt sau: không giữ chân việc lấy đơn

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_anh(url TEXT PRIMARY KEY, ma TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL DEFAULT '');
"""


def _duoc_tai(url):
    try:
        u, thu = urlsplit(url), urlsplit(pc.goc())
        if thu.scheme == 'http' and (u.scheme, u.netloc) == (thu.scheme, thu.netloc):  # POS Cake giả của bài kiểm
            return True
        return u.scheme == 'https' and not u.username and u.port in (None, 443) and (u.hostname or '').endswith('.pancake.vn')
    except ValueError:
        return False


def _tai(url):
    """(mã ảnh, lời lỗi)."""
    if not _duoc_tai(url):
        return '', 'Ảnh nằm ở nơi khác, không phải máy chủ của Pancake'
    try:
        with pc._mo.tho.open(urllib.request.Request(quote(url, safe=":/?&=%#+,;@!$'()*~"), headers={'User-Agent': 'crm'}), timeout=15) as r:
            d = r.read(NANG + 1)
        return api_anh.ghi_anh(api_anh.thu_muc(), d, '', 'pos', 5000, NANG), ''
    except Loi as e:
        return '', str(e)
    except Exception as e:  # mạng, địa chỉ hỏng: mai thử lại
        return '', f'Chưa tải được ({type(e).__name__})'


def lay(goi, ch, tu, quet):
    with core.doc() as db:
        nho = {r['url']: r for r in db.execute('SELECT * FROM pos_anh')}
        ds = [json.loads(r[0]) for r in db.execute("SELECT p.url FROM pos_sp p JOIN san_pham s ON s.ma=p.ma WHERE p.url<>'[]' ORDER BY s.dang_ban DESC, s.thu_tu, s.ten")]
    def xong(u):
        r = nho.get(u)
        return r and (r['luc'] > cong_ngay(hom_nay(), -1) if not r['ma'] else os.path.isfile(os.path.join(api_anh.thu_muc(), r['ma'])))
    can = dict.fromkeys(d[i] for i in range(8) for d in ds if i < len(d) and not xong(d[i]))  # ảnh đại diện của mọi mã trước, ảnh phụ sau
    kq, han = {}, time.monotonic() + MOT_LUOT
    for u in can:
        if time.monotonic() > han:
            break
        kq[u] = _tai(u)
    return kq


def ghi(db, ch, kq):
    db.executemany('INSERT OR REPLACE INTO pos_anh(url,ma,loi,luc) VALUES(?,?,?,?)', [(u, m, loi, bay_gio()) for u, (m, loi) in kq.items()])
    co = {r[0]: r[1] for r in db.execute("SELECT url,ma FROM pos_anh WHERE ma<>''")}
    for r in db.execute('SELECT p.ma, p.url, p.anh, s.anh nay FROM pos_sp p JOIN san_pham s ON s.ma=p.ma').fetchall():
        moi = json.dumps(list(dict.fromkeys(co[u] for u in json.loads(r['url']) if u in co)))
        if moi != r['anh']:
            if (r['nay'] or '[]') == r['anh']:  # chưa ai đổi ảnh trong CRM
                db.execute('UPDATE san_pham SET anh=? WHERE ma=?', (moi, r['ma']))
            db.execute('UPDATE pos_sp SET anh=? WHERE ma=?', (moi, r['ma']))
