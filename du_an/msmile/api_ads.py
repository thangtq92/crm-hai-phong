"""Hai hàm nhỏ dùng chung cho Phân tích Ads và Tăng, tắt, lên camp. Giữ tên tệp này trong khai báo "api": lõi nhìn vào đó để biết dự án có nhóm Quảng cáo riêng (crm/quyen.py)."""
from crm import core
from crm.core import Loi, cong_ngay, doc_ngay


def _nap_luc(db):
    from . import ads_that, nguon_so  # nạp muộn để khỏi vòng
    if nguon_so.CO_POS:
        return ads_that.nap_luc(db)
    return db.execute("SELECT MAX(luc) FROM nap_ads WHERE bang IN('ads','ds') AND so>0").fetchone()[0] or ''


def _khoang(q):
    """tu, den người dùng chọn; bỏ trống là hôm nay."""
    den = doc_ngay(q.get('den'), 'Đến ngày', False) or core.hom_nay()
    tu = doc_ngay(q.get('tu'), 'Từ ngày', False) or den
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    if tu < cong_ngay(den, -366):
        raise Loi('Chọn tối đa 366 ngày')
    return tu, den
