"""API lịch sử duyệt của dự án Dịch vụ. Câu đọc ở dv_ls_duyet.py. Xem GIAO-KEO.md mục 9."""
from . import dv_ls_duyet
from .core import route


@route('GET', '/api/dv/ls-duyet', quyen='cho-duyet')
def ds(x):
    return dv_ls_duyet.ds(x)
