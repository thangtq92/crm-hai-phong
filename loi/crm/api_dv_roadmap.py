"""API Roadmap của màn Kế hoạch dự án Dịch vụ. Bộ lọc như /api/dv/hm. Luật ở dv_roadmap.py."""
from . import api_dich_vu as A, dv_roadmap as R
from .core import route


@route('GET', '/api/dv/roadmap', quyen=A.MAN)
def xem(x):
    """?theo=nhom|gd|nguoi → {nay, theo, tong, xong, bat, gap, giao, chang [{q, ten, tu, den, tong, gap, giao, toi, dich}], hang [{id, ten, cha, tong, xong}], ds tới 500 việc chưa xong [... q, hg, gap], thieu}"""
    d = R.xem(x.db, A.COT, *A._dk(x), x.q.get('theo') or 'nhom')
    return d | {'ds': A.nut(x, d['ds'])}


@route('POST', '/api/dv/roadmap/dich', quyen='hm_giao')
def dich(x):
    """{quy: '2027-Q1', ten, dich}: để trống cả hai ô thì bỏ đích."""
    R.dat_dich(x, x.body)
