"""Vòng chạy nền của một dự án: mỗi giờ gộp mốc chăm bị dồn, 6 giờ một lần cập nhật số liệu chọn chỉ mục.
Trước đây mốc chỉ được gộp lúc có người mở màn Việc, nên ngày không ai mở thì số quá hạn trên chuông và báo cáo cao hơn thật.
Một lượt hỏng, dù lỗi kiểu gì, chỉ ghi vào sổ lỗi; lượt sau vẫn chạy."""
import logging
import time

from . import core, du_an, rules

GIO = 3600
MOI_BAO_DUONG = 6  # lượt


def gop_moc():
    """Gộp mốc dồn trong một lượt ghi riêng. Dự án dịch vụ không có mốc chăm khách."""
    if du_an.D.get('loai') == 'dich_vu':
        return
    with core.LOCK:
        c = core.db()
        try:
            rules.quet(c)
            c.commit()
        except BaseException:
            c.rollback()
            raise


def luot(i):
    """Lượt thứ i, tính từ 0. Mỗi phần hỏng riêng, không kéo phần kia."""
    for ten, chay in (('Gộp mốc chăm', gop_moc), *((('Bảo dưỡng dữ liệu', core.bao_duong),) if i % MOI_BAO_DUONG == MOI_BAO_DUONG - 1 else ())):
        try:
            chay()
        except Exception:  # vòng nền mà dừng thì không ai biết tới khi mở lại máy chủ
            logging.exception(ten)


def vong_lap(ngu=time.sleep):
    i = 0
    while True:
        ngu(GIO)
        luot(i)
        i += 1
