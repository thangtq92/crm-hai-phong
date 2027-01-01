"""Ghi tệp .xlsx một trang tính: hàng đầu là tên cột (đậm, đứng yên khi cuộn, có nút lọc), tiền và số là số thật, ngày là ngày thật để Excel cộng, xếp, lọc được.
Bộ ghi nằm ở xlsx_ghi.py, dùng chung với gói dữ liệu nhiều trang (goi_ra.py)."""
import io

from . import xlsx_ghi
from .core import Tep
from .xlsx_ghi import KIEU, MIME  # noqa: F401 - nơi khác gọi tep_xlsx.MIME


def tep(ten, cot, dong, trang='Báo cáo'):
    """ten: tên tệp chưa có đuôi. cot: [(tên cột, dạng)]. dong: dãy các dòng, đọc lần lượt nên đưa generator cũng được."""
    f = io.BytesIO()
    xlsx_ghi.ghi(f, [(trang, cot, dong)])
    return Tep(ten + '.xlsx', MIME, f.getvalue())
