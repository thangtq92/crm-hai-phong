"""Lọc bảng theo thời gian, dùng chung cho mọi danh sách của dự án Dịch vụ. Màn dùng dv-loc-ky.js.

Tham số duy nhất là tg: mã kỳ như dv_ht.khoang (2026-W53, 2026-12, 2026-Q4, 2026), một ngày (2026-12-29), hoặc khoảng tự chọn 2026-12-01..2026-12-15.
Không dùng tu, den, ky: tu đang là số dòng bỏ qua khi lấy tiếp một cột, ky đang là kỳ của báo cáo."""
import re

from . import dv_ht
from .core import Loi, cong_ngay, doc_ngay

_MA = re.compile(r'20[0-9]{2}(-W[0-9]{2}|-Q[1-4]|-[0-9]{2})?')


def doc(q):
    """(ngày đầu, ngày cuối), tính cả hai đầu. Không gửi tg thì None, sai thì Loi 400."""
    tg = str(q.get('tg') or '').strip()
    if not tg:
        return None
    if _MA.fullmatch(tg):
        return dv_ht.khoang(tg)
    hai = tg.split('..')
    if len(hai) > 2 or any(len(s) != 10 for s in hai):
        raise Loi('Khoảng thời gian không hợp lệ')
    tu, den = doc_ngay(hai[0], 'Từ ngày'), doc_ngay(hai[-1], 'Đến ngày')
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    return tu, den


def loc(q, cot):
    """(' AND ...', tham số) cho một cột ngày hoặc ngày giờ; không lọc thì ('', []). cot: hằng số trong mã, không lấy từ người dùng. Dòng chưa có ngày không khớp."""
    k = doc(q)
    return (f' AND {cot}>=? AND {cot}<?', [k[0], cong_ngay(k[1], 1)]) if k else ('', [])


def giao(q, tu, den):
    """Như loc, cho mục chạy từ cột tu đến cột den: giữ mục có chạy trong kỳ. Thiếu một đầu thì coi là không giới hạn đầu đó, thiếu cả hai thì không khớp."""
    k = doc(q)
    return (f" AND ({tu}<>'' OR {den}<>'') AND {tu}<=? AND ({den}='' OR {den}>=?)", [k[1], k[0]]) if k else ('', [])
