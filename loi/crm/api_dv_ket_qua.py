"""API khó khăn, giải pháp của hạng mục dự án Dịch vụ. Luật ở dv_ket_qua.py. Kết quả thì nộp cùng bước gửi duyệt (/api/dv/hm/buoc)."""
from . import dv_ket_qua as kq
from .core import route


@route('POST', '/api/dv/hm/nhan-xet', quyen=('dashboard', 'ke-hoach', 'cho-duyet'))
def nhan_xet(x):
    """{id, kho_khan, giai_phap, updated}"""
    kq.nhan_xet(x, x.body)
