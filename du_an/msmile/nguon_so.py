"""Nguồn số duy nhất cho mọi màn của dự án: đơn từ POS Cake, chi quảng cáo từ Facebook, kể từ ngày MOC (`tinh_tu` ở ket_noi.pancake trong du_an.json).

Trước MOC chưa có số Facebook và đơn POS chưa đủ, nên vẫn đọc các bảng nạp từ Google Sheet cũ. Mỗi ngày chỉ một nguồn, không cộng hai nguồn.
ADS, DON, NGAN thay thẳng vào chỗ tên bảng trong câu lệnh. DON: id âm là dòng của bảng cũ (kh trống), id dương là orders.id.
Không khai `tinh_tu` thì mọi ngày đọc bảng cũ như trước."""
from crm.doanh_so import CON_HIEU_LUC, DON as DON_CRM, TINH_TU, nhap

from . import ads_that

MOC = TINH_TU or '9999-12-31'
CO_POS = bool(TINH_TU)

_COT_ADS = 'ngay,camp,tk,tk_id,nhom_qc,nhom_id,ma,page,{},toi_uu,mess,chi,hien_thi,click,tin_nhan,don_fb,dt_fb'
_COT_DON = 'ngay,sdt,ma,so_luong,doanh_thu,chot,doi,qc_id,camp,tk,nhom_qc,page,mess'
_TT_CU = "'' trang_thai" if CO_POS else 'trang_thai'  # có Facebook rồi thì camp nào đang chạy do Facebook nói, không theo bảng cũ
ADS = f"""(SELECT {_COT_ADS.format(_TT_CU)} FROM ads_ngay WHERE ngay<'{MOC}'
  UNION ALL SELECT {_COT_ADS.format('trang_thai')} FROM {ads_that.ADS} WHERE ngay>='{MOC}')"""
DON = f"""(SELECT -id id,NULL kh,{_COT_DON} FROM ds_dong WHERE ngay<'{MOC}'
  UNION ALL SELECT id,kh,{_COT_DON} FROM {ads_that.DON} WHERE ngay>='{MOC}')"""
NGAN = ads_that.NGAN if CO_POS else 'ngan_sach_ads'

# Đơn trong bảng orders o được tính doanh số: từ MOC thì đúng điều kiện chung của lõi; trước đó là ngày bảng cũ không có
TU_DON = f"""((o.created>='{MOC}' AND {DON_CRM}) OR (o.created<'{MOC}' AND (o.cu=0 OR EXISTS(SELECT 1 FROM nguon_don n WHERE n.order_id=o.id)) AND o.{CON_HIEU_LUC} AND NOT {nhap()}
  AND substr(o.created,1,10) NOT IN(SELECT ngay FROM ds_dong)))"""


def ngay_du(db):
    """Ngày cuối đủ số ads. None: để nơi gọi tự tính theo bảng cũ."""
    return ads_that.ngay_du(db) if CO_POS else None
