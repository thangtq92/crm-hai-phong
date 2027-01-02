"""Đơn nào, khách nào được tính vào báo cáo. Mọi báo cáo lấy điều kiện ở đây nên các màn luôn khớp nhau.

Số đơn, hủy, hoàn, TB mỗi đơn chỉ đếm đơn loại Bán (MUA). Tiền gồm cả tiền thu thêm của đơn đổi (DON). Không màn nào tự viết lại các điều kiện này.

orders.cu=1 nghĩa là đơn có từ trước khi CRM theo dõi: không sinh việc chăm khách. Với đơn nạp từ tệp thì cũng không tính doanh số.
Dự án lấy đơn từ POS Cake làm gốc (không khai giu_don_cu) thì khác: đơn lên trước giờ nối vẫn là doanh số thật của ngày đó, nên tính đủ.
Điều kiện dùng tên bảng o (orders), c (customers)."""
import datetime as dt

from . import du_an
from .core import cong_ngay, hom_nay

_POS = du_an.D['ket_noi'].get('pancake')
POS_GOC = _POS is not None and not _POS.get('giu_don_cu')

# Khách điền form để lại số, POS Cake hủy khi chưa lên món nào: không phải đơn bị hủy, tách riêng để số đơn hủy không bị thổi lên
DE_SO = "(o.nguon='pancake' AND o.status='Hủy đơn' AND o.hang='')"


def nhap(b='o.'):
    """Đơn nháp ở POS Cake: khách vừa để lại số, sale chưa lên món nào nên 0đ. Vẫn nằm ở Chờ giao để có người gọi, nhưng chưa phải đơn; lên món xong thì tự được tính.
    b: tên bảng orders trong câu lệnh, '' khi không đặt tên."""
    return f"({b}nguon='pancake' AND {b}status='Chờ giao' AND {b}hang='' AND {b}total=0)"


CHUA_LEN = f"({DE_SO} OR {nhap()})"  # mọi lượt để lại số chưa lên món, đã hủy hay còn chờ gọi
# tinh_tu (dự án có giu_don_cu): từ ngày này mọi đơn có ở POS Cake đều được tính, kể cả đơn đã nằm trong CRM trước khi nối
TINH_TU = (_POS or {}).get('tinh_tu', '')
_CO_POS = f"(o.created>='{TINH_TU}' AND EXISTS(SELECT 1 FROM don_pos dp WHERE dp.order_id=o.id))"
# cho_rieng: đơn POS Cake còn ở bước Mới, Chờ xác nhận thì chưa cộng doanh thu, đếm riêng
LA_CHO_RIENG = bool((_POS or {}).get('cho_rieng'))
CHO_XN = "EXISTS(SELECT 1 FROM don_pos dx WHERE dx.order_id=o.id AND dx.tt_goc IN(0,17))"
TRONG = f"(o.cu=0 OR {_CO_POS})" if TINH_TU else "(o.cu=0 OR o.nguon='pancake')" if POS_GOC else 'o.cu=0'  # thuộc phần CRM tính số, gồm cả lượt để lại số
TINH = TRONG if _POS is None else f'{TRONG} AND NOT {CHUA_LEN}' + (f' AND NOT {CHO_XN}' if LA_CHO_RIENG else '')  # là một đơn thật
# Khách được đếm ở Khách mới và Tổng khách: đang chăm, hoặc còn trong kho mà đã có đơn CRM tính số (YC-215)
KHACH = ("(c.trong_kho=0 OR EXISTS(SELECT 1 FROM orders k WHERE k.customer_id=c.id AND k.nguon='pancake'))" if POS_GOC
         else f"(c.trong_kho=0 OR EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {TINH}))" if TINH_TU else 'c.trong_kho=0')

CON_HIEU_LUC = "status NOT IN('Hủy đơn','Hoàn hàng')"
DON = f"{TINH} AND o.{CON_HIEU_LUC}"    # đơn được tính doanh thu
MUA = f"{DON} AND o.loai='Bán'"         # tính là một lần mua; đơn đổi hàng chỉ góp tiền thu thêm
HONG = f"{TINH} AND o.status IN('Hủy đơn','Hoàn hàng')"  # đơn hủy, hoàn: số đơn đếm thêm o.loai='Bán'
# Đơn đầu của khách, tính cả đơn cũ. Theo ngày lên đơn chứ không theo số thứ tự: đơn nạp từ nơi khác có thể vào CRM ngược thứ tự.
# Lấy từ sổ khách (khach_so.LAN_MUA) nên khỏi dò lại đơn của từng khách
DON_DAU = "(SELECT NULLIF(s.lan_don,0) FROM khach_so s WHERE s.id=o.customer_id)"
# Đơn mua lại: lên ở một ngày sau ngày mua đầu. Khách tách mấy đơn trong ngày đầu là một lần mua, cùng cách đếm với khach_mua.py
MUA_LAI = "(o.loai='Bán' AND substr(o.created,1,10)>(SELECT substr(NULLIF(s.lan_luc,''),1,10) FROM khach_so s WHERE s.id=o.customer_id))"
LUC_XONG = "COALESCE(NULLIF(o.closed_at,''),o.delivered,'')"



def hong_lo(db, tu, den, them='1', ts=()):
    """{huy, hoan}: trong các đơn bán tạo từ ngày tu tới hết ngày den, tới lúc này đã hủy, hoàn bao nhiêu đơn. Tử số của mọi tỷ lệ hoàn, hủy; mẫu là số đó cộng số đơn còn hiệu lực của cùng kỳ.
    Chủ dự án chọn ngày 02/01/2027 (YC-205): một lô đơn, không lấy đơn hoàn của kỳ này chia đơn tạo kỳ này. them, ts: điều kiện thêm trên bảng o."""
    r = db.execute(f"SELECT COALESCE(SUM(o.status='Hủy đơn'),0), COALESCE(SUM(o.status='Hoàn hàng'),0) FROM orders o WHERE {HONG} AND o.loai='Bán' AND {them} AND o.created>=? AND o.created<?",
                   (*ts, tu, cong_ngay(den, 1))).fetchone()
    return dict(huy=r[0], hoan=r[1])


def han_truoc(tu, truoc_tu):
    """Kỳ trước chỉ tính hàng đã giao, tiền đã thu trước mốc này, tức cùng thời điểm như hôm nay của kỳ đang xem. Không cắt thì kỳ trước luôn cao hơn."""
    return cong_ngay(hom_nay(), 1 - (dt.date.fromisoformat(tu) - dt.date.fromisoformat(truoc_tu)).days)


def sql_giao(han=''):
    """da_giao, da_thu viết bằng SQL, để cộng ngay trong kho dữ liệu: (câu, tham số)."""
    return ("(o.status='Giao thành công'" + (f' AND {LUC_XONG}<?)' if han else ')'), [han] if han else [])


def sql_thu(han=''):
    return ("(o.paid_at<>''" + (' AND o.paid_at<?)' if han else ')'), [han] if han else [])


def da_giao(d, han=''):
    """d có status, xong (LUC_XONG). han trống = tính tới lúc này."""
    return d['status'] == 'Giao thành công' and (not han or (d['xong'] or '') < han)


def da_thu(d, han=''):
    return bool(d['paid_at']) and (not han or d['paid_at'] < han)
