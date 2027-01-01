"""Kế hoạch mẫu cho website: các đợt việc trong web_ke_hoach.json, đưa vào Kế hoạch dự án thành giai đoạn và hạng mục. API ở api_dv_web.py.

Mỗi việc trong mẫu có mã. Bảng dv_web_kh nhớ mã nào đã thành hạng mục nào, nên bấm lại không sinh trùng, đổi tên hạng mục cũng không nhầm. Hạng mục đã bị bỏ thì được thêm lại."""
import json
import os
from functools import lru_cache

from . import core, dich_vu as dv
from .core import Loi, chen, nhat_ky

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_web_kh(ma TEXT PRIMARY KEY, doi_id INTEGER NOT NULL) WITHOUT ROWID;
"""
NHOM = 'Website'


@lru_cache(1)
def mau():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web_ke_hoach.json'), encoding='utf-8') as f:
        return json.load(f)


def _co(db):
    """{mã việc đã có hạng mục còn dùng}."""
    return {r[0] for r in db.execute('SELECT k.ma FROM dv_web_kh k JOIN dv_hm h ON h.id=k.doi_id AND h.bo=0')}


def so(db):
    co, ds = _co(db), [v['ma'] for d in mau() for v in d['viec']]
    return dict(tong=len(ds), da_co=sum(m in co for m in ds))


def xem(db):
    co = _co(db)
    return dict(dot=[dict(ten=d['ten'], viec=[v | dict(da_co=v['ma'] in co) for v in d['viec']]) for d in mau()])


def _giai_doan(db, x, dot):
    """Giai đoạn của đợt này: cái đã tạo lần trước, không còn thì cái cùng tên, không có nữa thì tạo."""
    khoa = 'dot:' + dot['ma']
    r = db.execute('SELECT g.id FROM dv_web_kh k JOIN dv_gd g ON g.id=k.doi_id AND g.bo=0 WHERE k.ma=?', (khoa,)).fetchone() or db.execute('SELECT id FROM dv_gd WHERE ten=? AND bo=0 ORDER BY id LIMIT 1', (dot['gd'],)).fetchone()
    if r:
        i = r[0]
    else:
        n, cuoi = db.execute('SELECT COUNT(*),COALESCE(MAX(thu_tu),0)+1 FROM dv_gd WHERE bo=0').fetchone()
        if n >= 40:
            raise Loi('Kế hoạch đã có 40 giai đoạn. Gộp bớt rồi thêm lại')
        i = chen(db, 'dv_gd', dict(ten=dot['gd'], thu_tu=cuoi))
        nhat_ky(db, x.user['id'], 'Thêm giai đoạn', dot['gd'])
    db.execute('INSERT OR REPLACE INTO dv_web_kh(ma,doi_id) VALUES(?,?)', (khoa, i))
    return i


def nap(x, b):
    """{ma: [...]} -> {so}: số hạng mục vừa thêm. Việc đã có thì bỏ qua."""
    if not x.co('hm_giao'):
        raise Loi('Cần quyền giao việc để thêm vào Kế hoạch', 403)
    chon, db = b.get('ma'), x.db
    co_that = {v['ma'] for d in mau() for v in d['viec']}
    if not isinstance(chon, list) or not chon or any(not isinstance(m, str) or m not in co_that for m in chon):
        raise Loi('Chọn việc muốn đưa vào Kế hoạch')
    them, da = set(chon) - _co(db), 0
    for d in mau():
        ds = [v for v in d['viec'] if v['ma'] in them]
        if not ds:
            continue
        gd = _giai_doan(db, x, d)
        for v in ds:
            mo_ta = f"Ai làm: {v['nguoi']}." + (' Cần chủ dự án duyệt trước khi làm.' if v['can_duyet'] else '') + f"\n{v['cach']}"
            i = dv.luu(db, x.user, dict(ten=v['ten'], gd_id=gd, nhom=NHOM, mo_ta=mo_ta, xong_khi=v['xong_khi'], khach_duyet=False, uu=int(d['ma'] == '1')))
            db.execute('INSERT OR REPLACE INTO dv_web_kh(ma,doi_id) VALUES(?,?)', (v['ma'], i))
            da += 1
    return dict(so=da)


def kiem_mau():
    """Cho bài kiểm: lỗi trong tệp mẫu, rỗng là đúng."""
    ds = [v for d in mau() for v in d['viec']]
    return [v.get('ma') for v in ds if set(v) != {'ma', 'ten', 'nguoi', 'cach', 'xong_khi', 'can_duyet'} or not all(v[k] for k in ('ma', 'ten', 'nguoi', 'cach', 'xong_khi')) or len(v['ten']) > 160 or len(v['xong_khi']) > 1000] + ([] if len({v['ma'] for v in ds}) == len(ds) else ['trùng mã'])
