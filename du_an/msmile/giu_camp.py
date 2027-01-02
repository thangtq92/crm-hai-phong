"""Mỗi lúc một người đổi tiền của một camp. Hai người cùng đổi hai nhóm của một camp thì cả hai đều đọc được số cũ, cộng lại là vượt mức cao nhất.
Giữ chỗ từ lúc đọc Facebook tới lúc Facebook nhận xong, người sau đọc lại số mới rồi mới xét mức. Khóa ghi của CRM được nhả trong lúc chờ.
Chỉ ngăn được các lệnh bấm trên CRM, không ngăn được người đổi thẳng trên Facebook."""
import threading
from contextlib import contextmanager, nullcontext

from crm import core

CHO = 20  # giây một người bấm chờ tới lượt
CHO_NEN = 300  # việc nhân bản chạy nền thì chờ lâu hơn
_doi, _ban = threading.Condition(), set()


@contextmanager
def giu(camp, cho=CHO):
    """camp: mã camp trên Facebook, '' là lệnh không làm camp tiêu thêm nên không phải xếp hàng. Luôn lấy chỗ trước, khóa ghi sau, nên không khóa chéo."""
    if not camp:
        yield
        return
    with core.ngoai_khoa() if core.LOCK._is_owned() else nullcontext():
        with _doi:
            if not _doi.wait_for(lambda: camp not in _ban, cho):
                raise core.Loi('Camp này đang có lệnh khác chạy. Đợi vài giây, tải lại rồi bấm lần nữa', 409)
            _ban.add(camp)
    try:
        yield
    finally:
        with _doi:
            _ban.discard(camp)
            _doi.notify_all()
