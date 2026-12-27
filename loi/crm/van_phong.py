"""Việc đã làm trong một ngày, cho màn Văn phòng ở Trung tâm (GET /noi-bo/van-phong), xem GIAO-KEO.md mục 5.
Chỉ đọc. Không trả tên, số điện thoại hay nội dung về khách: chỉ có giờ, ai làm, loại việc và số tiền của đơn."""
from . import du_an
from .core import cong_ngay
from .doanh_so import DON

TOI_DA = 3000  # số việc mỗi loại trong một ngày
# loại: (câu lấy giờ, người, tiền). Tham số luôn là (đầu ngày, đầu ngày sau, giới hạn)
CAU = {
    'don': f"SELECT o.created luc, o.user_id ai, o.total tien FROM orders o WHERE {DON} AND o.loai='Bán' AND o.created>=? AND o.created<? ORDER BY 1 LIMIT ?",
    'doi': f"SELECT o.created luc, o.user_id ai, o.total tien FROM orders o WHERE {DON} AND o.loai<>'Bán' AND o.created>=? AND o.created<? ORDER BY 1 LIMIT ?",  # đơn đổi: chỉ góp tiền thu thêm
    'giao': "SELECT o.closed_at luc, o.user_id ai, o.total tien FROM orders o WHERE o.status='Giao thành công' AND o.cu=0 AND o.closed_at>=? AND o.closed_at<? ORDER BY 1 LIMIT ?",
    'lien_he': "SELECT created luc, user_id ai, 0 tien FROM activities WHERE type='lien_he' AND created>=? AND created<? ORDER BY 1 LIMIT ?",
    'viec': "SELECT done_at luc, owner_id ai, 0 tien FROM tasks WHERE +status='xong' AND done_at>=? AND done_at<? ORDER BY 1 LIMIT ?",
}


def du_lieu(db, ngay):
    """{loại: [[HH:MM:SS, mã người hoặc None, tiền]], khong_gio: [[mã người hoặc None, số đơn, tiền]]} của ngày đó."""
    k = (ngay, cong_ngay(ngay, 1), TOI_DA)
    kq = {loai: [[r['luc'][11:19] or '00:00:00', r['ai'], r['tien'] or 0] for r in db.execute(cau, k)] for loai, cau in CAU.items()}
    kq['khong_gio'] = _khop(kq, du_an.luat().ban_theo_nguoi(db, ngay, ngay))
    return kq


def _khop(kq, ban):
    """Doanh số phải bằng màn Doanh số và Tổng quan. Phần có trong số tổng mà không có giờ (nhập từ bảng cũ) trả riêng.
    Ngày mà số tổng không lấy từ đơn trong CRM thì bỏ các đơn đó ra, không cộng hai nguồn."""
    co, tong = {}, {}
    for loai in ('don', 'doi'):
        for _, ai, tien in kq[loai]:
            c = co.setdefault(ai, [0, 0])
            c[0] += loai == 'don'
            c[1] += tien
    for r in ban:
        t = tong.setdefault(r['id'], [0, 0])
        t[0] += r['don'] or 0
        t[1] += r['tien'] or 0
    thieu = {ai: [tong.get(ai, [0, 0])[i] - co.get(ai, [0, 0])[i] for i in (0, 1)] for ai in {*co, *tong}}
    if any(min(t) < 0 for t in thieu.values()):
        kq['don'], kq['doi'], thieu = [], [], tong
    return [[ai, *t] for ai, t in thieu.items() if any(t)]
