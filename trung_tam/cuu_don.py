"""Đơn giao lỗi mà quá 2 giờ làm việc chưa ai liên hệ khách thì báo trưởng nhóm (mục TL-01 ở TU-LAM-THAY.md).
Dự án trả lúc đơn giao hụt (loi/crm/cuu_don.py, chua_goi); ở đây biết ca của từng người nên tính số giờ trong giờ làm: hụt ngoài giờ thì tính từ đầu ca sau.
Mỗi người một dòng tin gộp mọi đơn, có người liên hệ thì đơn đó tự rời tin. Chỉ báo người, không gửi gì cho khách."""
import datetime as dt
import logging

from . import ns_nen as N
from .cho_khach import Lich

NGUONG = 120   # phút trong giờ làm
NGHI = 60      # phút: có thêm đơn quá giờ thì cách tin trước ít nhất chừng này mới báo lại
LUI = 15       # ngày: đơn hụt từ trước đó coi như hụt đúng mốc này, đủ dài hơn kỳ nghỉ Tết


def tin(c, ng, luc):
    """[tin] từ phần `cuu` của dự án. ng: {mã người trong dự án: tài khoản}.
    Gửi mọi trưởng nhóm, không lọc ai trong ca: lọc thì mỗi lần đổi ca tin bị rút rồi báo lại từ đầu. Ngoài giờ làm tin giữ nguyên (im), không báo thêm."""
    if not c['ds'] or not c['truong']:
        return []
    som = luc - dt.timedelta(days=LUI)
    ds = [(ma, hut, dt.datetime.fromisoformat(hut[:19])) for ma, hut in c['ds']]
    lich = Lich([ng[u] for u in c['sale'] if u in ng], max(som, min(t for *_, t in ds)).date().isoformat(), luc.date().isoformat())
    tre = [(ma, hut, t) for ma, hut, t in ds if lich.phut(max(t, som), luc) >= NGUONG]
    if not tre:
        return []
    cu = min(t for *_, t in tre)
    return [dict(khoa='cuu_tre', loai='cuu_tre', ai=c['truong'], ids=[f'{ma}:{hut}' for ma, hut, _ in tre], tieu=f'{len(tre)} đơn giao lỗi quá {NGUONG // 60} giờ chưa ai gọi khách',
                 nd=f"Đơn lâu nhất giao lỗi từ {cu:%H:%M} ngày {cu.day}/{cu.month}. Nhắc người phụ trách gọi, hoặc giao cho người đang trong ca.", duong='#pos-hoan', nut='Xem đơn cần cứu',
                 nghi=NGHI, chu=False, im=not (lich.dang(luc) or lich.dang(luc - dt.timedelta(minutes=5))))]  # 5 phút: mốc 2 giờ rơi đúng cuối buổi vẫn kịp báo


def them(kq, ng):
    """Đưa tin vào câu trả lời của dự án. Phần này hỏng thì các tin khác vẫn đi, tin cũ giữ nguyên."""
    if 'cuu' in kq:
        try:
            kq['tin'] += tin(kq['cuu'], ng, N.gio())
        except (KeyError, TypeError, ValueError, IndexError):
            logging.exception('Chưa tính được đơn giao lỗi chưa ai gọi')
            kq['hong'] = [*kq.get('hong', ()), 'cuu']
