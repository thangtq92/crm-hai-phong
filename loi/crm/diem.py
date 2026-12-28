"""Luật chấm điểm cuộc gọi: điểm tối đa từng mục, cách xếp loại."""
from .core import kich_ban

TOI_DA = [int(t['toi_da']) for t in kich_ban().get('cham_diem') or ()] or [5, 15, 10, 10, 10, 10, 15, 10, 10, 5]
CHUA_DU = 'Chưa chấm đủ'


def xep_loai(points, violation):
    """Chỉ xếp loại khi đủ 10 điểm và đã xác nhận vi phạm. Trả (tổng, xếp loại)."""
    tong = sum(points.values())
    if len(points) < len(TOI_DA) or violation not in ('Có', 'Không'):
        return tong, CHUA_DU
    if violation == 'Có':
        return tong, 'Không đạt'
    for muc, ten in ((90, 'Xuất sắc'), (85, 'Tốt'), (70, 'Đạt')):
        if tong >= muc:
            return tong, ten
    return tong, 'Chưa đạt'
