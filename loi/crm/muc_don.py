"""Mục của màn Đơn hàng: chia nhỏ năm trạng thái gốc theo chặng giao thật. Trạng thái gốc giữ nguyên nên doanh thu, hoàn, báo cáo không đổi.

Mỗi đơn nằm đúng một mục, tổng các mục luôn bằng Tất cả. Đơn nối POS Cake: mục suy từ trạng thái POS và lời hãng báo.
Đơn không có ở POS Cake: người bán tự ghi chặng (orders.buoc_giao).
"""
from . import rules
from .core import Loi, bay_gio, route, sua

# mã -> trạng thái gốc, theo thứ tự hiện trên màn
MUC = {'cho': 'Chờ giao', 'van_chuyen': 'Đang giao', 'giao': 'Đang giao', 'xong': 'Giao thành công', 'van_de': 'Đang giao',
       've': 'Đang giao', 'phan': 'Giao thành công', 'hoan': 'Hoàn hàng', 'huy': 'Hủy đơn'}
TEN = {'cho': 'Chờ chuyển hàng', 'van_chuyen': 'Đang vận chuyển', 'giao': 'Đang giao hàng', 'xong': 'Đã nhận', 'van_de': 'Kiện vấn đề',
       've': 'Đang chuyển hoàn', 'phan': 'Hoàn 1 phần', 'hoan': 'Đã hoàn', 'huy': 'Đã hủy'}
TU_GHI = {'Đang giao': ('van_chuyen', 'giao', 'van_de', 've'), 'Giao thành công': ('xong', 'phan')}
CHUA_XONG = ('cho', 'van_chuyen', 'giao', 'van_de', 've')  # chặng hàng còn nằm ngoài, chưa có kết quả
MOT_PHAN = ["EXISTS(SELECT 1 FROM don_pos WHERE order_id=o.id AND tt_goc=15)"]  # dự án có nguồn khác (tệp vận đơn) thì thêm vào đây


def case():
    """Biểu thức SQL ra mã mục của đơn o. van_de và ve gộp lại đúng bằng don_pos.GIAO_VUONG."""
    p = "EXISTS(SELECT 1 FROM don_pos WHERE order_id=o.id AND"
    return f"""CASE o.status WHEN 'Chờ giao' THEN 'cho' WHEN 'Hoàn hàng' THEN 'hoan' WHEN 'Hủy đơn' THEN 'huy'
        WHEN 'Giao thành công' THEN CASE WHEN o.buoc_giao='phan' OR {' OR '.join(f'({d})' for d in MOT_PHAN)} THEN 'phan' ELSE 'xong' END
        ELSE CASE WHEN o.buoc_giao='ve' OR {p} tt_goc=4) THEN 've'
            WHEN o.buoc_giao='van_de' OR {p} loi_giao<>'' AND giao_lai=0) THEN 'van_de'
            WHEN o.buoc_giao='giao' OR {p} (giao_lai=1 OR hang_tt='out_for_delivery')) THEN 'giao' ELSE 'van_chuyen' END END"""


@route('POST', '/api/don/buoc_giao', quyen='don_tao')
def ghi_buoc(x):
    """Người bán tự ghi chặng giao của đơn không nối POS Cake. Không đổi trạng thái gốc, tiền, lịch chăm."""
    from .api_don import _lay_don
    b, db = x.body, x.db
    o, c = _lay_don(x)
    if b.get('tu_trang_thai') and b['tu_trang_thai'] != o['status']:
        raise Loi(f"Đơn đã được người khác chuyển sang \"{o['status']}\". Tải lại để xem", 409)
    moi = b.get('buoc')
    if not isinstance(moi, str) or moi not in TU_GHI.get(o['status'], ()):
        raise Loi('Đơn ở trạng thái này không ghi được mục đó')
    dau = TU_GHI[o['status']][0]  # mục đầu là mặc định, để trống
    if (o['buoc_giao'] or dau) != moi:
        sua(db, 'orders', o['id'], dict(buoc_giao='' if moi == dau else moi))
        sua(db, 'customers', c['id'], dict(updated=bay_gio()))
        rules.ghi(db, c['id'], x.user['id'], 'don', f"Đơn #{o['id']}: {TEN[moi]}", o['status'])
    return {'ok': True, 'muc': moi}