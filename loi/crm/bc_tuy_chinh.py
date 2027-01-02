"""Báo cáo tùy chỉnh: chọn xem theo gì (dòng), chia cột theo gì, chỉ số nào, lọc gì; có mẫu sẵn, lưu mẫu riêng, bấm xuống tới từng đơn.

Đơn được tính như mọi báo cáo khác (doanh_so.py), nên tổng Doanh số, Số đơn khớp báo cáo Doanh số. Thêm chiều: một dòng ở CHIEU và một chỗ trong _nap. Thêm chỉ số: một dòng ở CHI_SO.
Xem theo sản phẩm, màu, size: tiền của đơn chia theo giá trị từng món, cộng lại đúng bằng tổng; một đơn có hai sản phẩm thì được đếm ở cả hai dòng.
Phần đề xuất tự động nằm ở bc_de_xuat.py, dùng chung _nap và gom."""
import datetime as dt
import json
from functools import lru_cache

from . import ban_do, don_pos, hang, marketing as mk, quyen
from .nguon.pk_ban import _camp
from .bc_chung import Ky
from .bc_san_pham import chia_tien, tien_la
from .core import LOCK, Loi, chuoi, cong_ngay, doc_int, hom_nay, ngay_vn, route, rows
from .doanh_so import CHO_XN, CHUA_LEN, CON_HIEU_LUC, DON, LA_CHO_RIENG, LUC_XONG, MUA_LAI, TRONG, da_giao, han_truoc, nhap
from .nguon import cau_hinh, pancake as pc, pk_ban

QUYEN = ('bc_doanh_so', 'bc_hieu_qua', 'bc_san_pham')
LAI = ('mkt_tien', 'cd_gia')  # ai được thấy giá vốn, lãi
TOI_DA_DONG, TOI_DA_COT, TOI_DA_LUU = 1000, 12, 60
KHAC = '\x03'

THU = ('Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ nhật')
BUOI = ('Đêm (23h–6h)', 'Sáng (6h–11h)', 'Trưa (11h–14h)', 'Chiều (14h–18h)', 'Tối (18h–23h)')
SO_MON = ('Chưa ghi món', '1 món', '2 món', '3–4 món', 'Từ 5 món')
GIA_DON = ((100000, 'Dưới 100k'), (200000, '100k–200k'), (300000, '200k–300k'), (500000, '300k–500k'), (1000000, '500k–1 triệu'), (10**12, 'Từ 1 triệu'))
XU_LY = ('Gửi trong 24 giờ', 'Sau 1–2 ngày', 'Sau hơn 2 ngày', 'Chưa gửi')
KHACH_LOAI = ('Khách mới', 'Khách mua lại')

# khóa: (tên, nhóm, tên khi trống, quyền, có thứ tự riêng)
CHIEU = {
    'ngay': ('Ngày', 'Thời gian', '', None, 1), 'tuan': ('Tuần', 'Thời gian', '', None, 1), 'thang': ('Tháng', 'Thời gian', '', None, 1), 'quy': ('Quý', 'Thời gian', '', None, 1),
    'thu': ('Thứ trong tuần', 'Thời gian', '', None, 1), 'gio': ('Giờ trong ngày', 'Thời gian', '', None, 1), 'buoi': ('Buổi', 'Thời gian', '', None, 1),
    'san_pham': ('Sản phẩm', 'Hàng', 'Chưa ghi món', 'bc_san_pham', 0), 'nhom_hang': ('Nhóm hàng', 'Hàng', 'Chưa xếp nhóm', 'bc_san_pham', 0),
    'mau': ('Màu', 'Hàng', 'Không ghi màu', 'bc_san_pham', 0), 'size': ('Size', 'Hàng', 'Không ghi size', 'bc_san_pham', 0),
    'so_mon': ('Số món mỗi đơn', 'Hàng', '', None, 1), 'gia_don': ('Khoảng giá trị đơn', 'Hàng', '', None, 1),
    'nguon': ('Nguồn đơn', 'Marketing', 'Chưa rõ nguồn', 'bc_hieu_qua', 0), 'kenh': ('Kênh', 'Marketing', 'Chưa rõ kênh', 'bc_hieu_qua', 0),
    'tai_khoan': ('Tài khoản quảng cáo (UTM source)', 'Marketing', 'Không gắn UTM', 'bc_hieu_qua', 0), 'camp': ('Chiến dịch', 'Marketing', 'Không từ chiến dịch nào', 'bc_hieu_qua', 0),
    'noi_dung': ('Nội dung quảng cáo (UTM content)', 'Marketing', 'Không ghi nội dung', 'bc_hieu_qua', 0), 'page': ('Page', 'Marketing', 'Không qua Page', 'bc_hieu_qua', 0),
    'marketer': ('Marketer', 'Marketing', 'Chưa có marketer', 'bc_hieu_qua', 0), 'camp_crm': ('Kế hoạch camp trong CRM', 'Marketing', 'Chưa gắn camp', 'bc_hieu_qua', 0),
    'nguoi_ban': ('Người bán', 'Con người', 'Chưa phân công', None, 0), 'khach': ('Khách mới, mua lại', 'Con người', '', None, 1),
    'tinh': ('Tỉnh, thành', 'Giao hàng', 'Chưa ghi tỉnh', None, 0), 'hang_vc': ('Hãng vận chuyển', 'Giao hàng', 'Chưa chọn hãng', None, 0), 'kho': ('Kho', 'Giao hàng', 'Chưa ghi kho', None, 0),
    'xu_ly': ('Thời gian xử lý trước khi gửi', 'Giao hàng', '', None, 1), 'ly_do_hoan': ('Lý do hoàn', 'Giao hàng', 'Không hoàn hoặc chưa ghi', None, 0),
    'trang_thai': ('Trạng thái đơn', 'Giao hàng', '', None, 1), 'thanh_toan': ('Cách trả tiền', 'Giao hàng', 'Chưa ghi', None, 0),
}
THEO_MON = {'san_pham', 'nhom_hang', 'mau', 'size'}
THOI_GIAN = {'ngay', 'tuan', 'thang', 'quy', 'thu'}   # chi quảng cáo chỉ biết theo ngày và theo camp
SAU_GUI = {'tinh', 'hang_vc', 'xu_ly'}                # POS Cake chỉ ghi khi đơn đã gửi: đơn hủy nằm hết ở dòng "Chưa ghi"
TT = ('Chờ giao', 'Đang giao', 'Giao thành công', 'Hoàn hàng', 'Hủy đơn')
NHAN = {'thu': THU, 'buoi': BUOI, 'so_mon': SO_MON, 'xu_ly': XU_LY, 'khach': KHACH_LOAI, 'gia_don': [t for _, t in GIA_DON]}

DU_SO = 10  # kỳ trước có từ 10 đơn mới so tăng giảm, ít hơn thì phần trăm nhảy lung tung
TRUNG = 7  # hủy mà khách có đơn khác không hủy trong 7 ngày trước hoặc sau: là đặt trùng, không phải mất khách
GOC = ('tao', 'so_don', 'huy', 'hoan', 'cho', 'dang', 'giao', 'giao_het', 'gui', 'de_so', 'mua_lai', 'trung', 'huy_trung', 'don_phi', 'giao_n', 'gui_n', 'mon', 'thieu_von', 'don_thieu', 'thieu_phi',
       'tien', 'hang', 'giam', 'ship', 'giao_tien', 'tien_huy', 'tien_hoan', 'phi', 'phi_hoan', 'von', 'giao_ngay', 'gui_gio')
VT = {k: i for i, k in enumerate(GOC)}
_TAO, _SO_DON, _HUY, _HOAN, _CHO, _DANG, _GIAO, _GIAO_HET, _GUI, _DE_SO, _MUA_LAI, _TRUNG, _HUY_TRUNG, _DON_PHI, _GIAO_N, _GUI_N, _MON, _THIEU_VON, _DON_THIEU, _THIEU_PHI, \
    _TIEN, _HANG, _GIAM, _SHIP, _GIAO_TIEN, _TIEN_HUY, _TIEN_HOAN, _PHI, _PHI_HOAN, _VON, _GIAO_NGAY, _GUI_GIO = range(len(GOC))


def _chia(a, b, nhan=1, le=None):
    return None if not b else round(a / b * nhan, le)


def _lai(g):
    """Lãi trước quảng cáo. Còn đơn thiếu món, món chưa nối mã hoặc chưa có giá vốn thì None: không coi khoản thiếu là 0."""
    return None if g['don_thieu'] else g['tien'] - g['von'] - g['phi']


def _tren_lai(g, b, nhan=1, le=None):
    return None if g['don_thieu'] else _chia(_lai(g), b, nhan, le)


# (khóa, tên, dạng, cách tính, giải thích, tăng là xấu, quyền, nhóm). dạng: so, tien, pt, le (số lẻ)
CHI_SO = [
    ('so_don', 'Số đơn', 'so', lambda g: g['so_don'], 'Đơn lên trong kỳ, không tính đơn hủy, hoàn. Khớp báo cáo Doanh số', 0, None, 'Bán hàng'),
    ('tien', 'Doanh số', 'tien', lambda g: g['tien'], 'Tiền các đơn không hủy, không hoàn, đã trừ giảm giá, gồm phí giao thu của khách', 0, None, 'Bán hàng'),
    ('ty_trong', 'Tỷ trọng doanh số', 'pt', None, 'Phần của dòng này trong tổng doanh số', 0, None, 'Bán hàng'),
    ('gt_don', 'Trung bình mỗi đơn', 'tien', lambda g: _chia(g['tien'], g['so_don']), 'Doanh số chia số đơn', 0, None, 'Bán hàng'),
    ('mon', 'Số món', 'so', lambda g: g['mon'], 'Số món bán ra, đã trừ món khách trả', 0, None, 'Bán hàng'),
    ('mon_don', 'Món mỗi đơn', 'le', lambda g: _chia(g['mon'], g['so_don'], 1, 2), 'Số món chia số đơn', 0, None, 'Bán hàng'),
    ('giam', 'Giảm giá', 'tien', lambda g: g['giam'], 'Tiền giảm trên các đơn không hủy, không hoàn', 1, None, 'Bán hàng'),
    ('ship', 'Phí giao thu khách', 'tien', lambda g: g['ship'], 'Phí giao khách trả trên các đơn không hủy, không hoàn', 0, None, 'Bán hàng'),
    ('tao', 'Đơn lên', 'so', lambda g: g['tao'], 'Mọi đơn có món hàng, kể cả đơn sau đó hủy hoặc hoàn', 0, None, 'Chốt đơn'),
    ('de_so', 'Chỉ để lại số', 'so', lambda g: g['de_so'], 'Khách để lại số nhưng chưa lên món nào, đã hủy hoặc còn chờ gọi', 1, None, 'Chốt đơn'),
    ('tl_chot', 'Lượt đặt thành đơn', 'pt', lambda g: _chia(g['tao'] - g['huy'], g['tao'] + g['de_so'] - g['trung'], 100, 1), 'Đơn không bị hủy trên mọi lượt đặt, gồm cả khách chỉ để lại số, không tính lượt đặt trùng', 0, None, 'Chốt đơn'),
    ('huy', 'Đơn hủy', 'so', lambda g: g['huy'], 'Đơn đã lên món rồi bị hủy', 1, None, 'Chốt đơn'),
    ('tl_huy', 'Tỷ lệ hủy', 'pt', lambda g: _chia(g['huy'], g['tao'], 100, 1), 'Đơn hủy trên mọi đơn lên', 1, None, 'Chốt đơn'),
    ('trung', 'Đặt trùng', 'so', lambda g: g['trung'], f'Lượt bị hủy hoặc chỉ để lại số, nhưng khách có đơn khác không hủy trong {TRUNG} ngày', 0, None, 'Chốt đơn'),
    ('mat', 'Mất đơn', 'so', lambda g: g['huy'] - g['huy_trung'], 'Đơn hủy mà khách không mua đơn nào khác quanh đó', 1, None, 'Chốt đơn'),
    ('tl_mat', 'Tỷ lệ mất đơn', 'pt', lambda g: _chia(g['huy'] - g['huy_trung'], g['tao'] - g['huy_trung'], 100, 1), 'Đơn hủy thật trên mọi đơn lên, đã bỏ đơn đặt trùng', 1, None, 'Chốt đơn'),
    ('tien_huy', 'Tiền đơn hủy', 'tien', lambda g: g['tien_huy'], 'Giá trị các đơn bị hủy', 1, None, 'Chốt đơn'),
    ('gui', 'Đã gửi', 'so', lambda g: g['gui'], 'Đơn đã bàn giao cho hãng vận chuyển', 0, None, 'Giao hàng'),
    ('cho', 'Chờ gửi', 'so', lambda g: g['cho'], 'Đơn chưa gửi', 1, None, 'Giao hàng'),
    ('dang', 'Đang giao', 'so', lambda g: g['dang'], 'Đơn đang trên đường', 0, None, 'Giao hàng'),
    ('giao', 'Đơn đã giao', 'so', lambda g: g['giao'], 'Khách đã nhận. Kỳ trước tính tới cùng thời điểm như hôm nay', 0, None, 'Giao hàng'),
    ('giao_tien', 'Tiền đã giao', 'tien', lambda g: g['giao_tien'], 'Tiền các đơn khách đã nhận. Kỳ trước tính tới cùng thời điểm như hôm nay', 0, None, 'Giao hàng'),
    ('hoan', 'Đơn hoàn', 'so', lambda g: g['hoan'], 'Đơn bị hoàn', 1, None, 'Giao hàng'),
    ('tl_hoan', 'Hoàn trên đơn đã xong', 'pt', lambda g: _chia(g['hoan'], g['hoan'] + g['giao_het'], 100, 1), 'Đơn hoàn trên các đơn đã có kết quả (đã giao cộng hoàn), nên đơn còn đang giao không làm số đẹp lên', 1, None, 'Giao hàng'),
    ('tien_hoan', 'Tiền đơn hoàn', 'tien', lambda g: g['tien_hoan'], 'Giá trị các đơn bị hoàn', 1, None, 'Giao hàng'),
    ('ngay_gui', 'Giờ chờ gửi', 'le', lambda g: _chia(g['gui_gio'], g['gui_n'], 1, 1), 'Trung bình từ lúc lên đơn tới lúc gửi, tính bằng giờ', 1, None, 'Giao hàng'),
    ('ngay_giao', 'Ngày giao tới', 'le', lambda g: _chia(g['giao_ngay'], g['giao_n'], 1, 1), 'Trung bình từ lúc gửi tới lúc khách nhận, tính bằng ngày', 1, None, 'Giao hàng'),
    ('phi', 'Phí trả hãng', 'tien', lambda g: g['phi'], 'Phí vận chuyển trả hãng, gồm cả đơn hoàn', 1, 'xem_het', 'Lãi'),
    ('phi_don', 'Phí hãng mỗi đơn', 'tien', lambda g: _chia(g['phi'], g['don_phi']), 'Phí trả hãng chia số đơn có phí', 1, 'xem_het', 'Lãi'),
    ('von', 'Giá vốn', 'tien', lambda g: None if g['don_thieu'] else g['von'], 'Giá vốn hàng của các đơn không hủy, không hoàn. Còn đơn thiếu món, món chưa nối mã hoặc chưa có giá vốn thì để trống', 1, LAI, 'Lãi'),
    ('lai', 'Lãi trước quảng cáo', 'tien', _lai, 'Doanh số trừ giá vốn, trừ phí trả hãng (cả phí đơn hoàn). Chưa trừ quảng cáo, lương, chi phí khác. Còn đơn thiếu món, món chưa nối mã hoặc chưa có giá vốn thì để trống', 0, LAI, 'Lãi'),
    ('tl_lai', 'Tỷ lệ lãi', 'pt', lambda g: _tren_lai(g, g['tien'], 100, 1), 'Lãi trước quảng cáo trên doanh số', 0, LAI, 'Lãi'),
    ('tran_qc', 'Trần quảng cáo mỗi đơn', 'tien', lambda g: _tren_lai(g, g['tao'] + g['de_so']), 'Lãi trước quảng cáo chia mọi lượt đặt, đã tính phần hủy, hoàn. Chi quảng cáo cho một lượt đặt vượt số này là lỗ', 0, LAI, 'Lãi'),
    ('khach', 'Khách mua', 'so', lambda g: g['khach'], 'Số khách khác nhau có đơn không hủy, không hoàn', 0, None, 'Khách'),
    ('mua_lai', 'Đơn mua lại', 'so', lambda g: g['mua_lai'], 'Đơn từ lần mua thứ hai của khách', 0, None, 'Khách'),
    ('tl_mua_lai', 'Tỷ lệ mua lại', 'pt', lambda g: _chia(g['mua_lai'], g['so_don'], 100, 1), 'Đơn mua lại trên số đơn', 0, None, 'Khách'),
    ('chi', 'Chi quảng cáo', 'tien', lambda g: g['chi'], 'Lấy từ màn Quảng cáo của CRM. Chỉ chia được theo thời gian và theo kế hoạch camp', 1, 'mkt_tien', 'Quảng cáo'),
    ('cpa', 'Chi mỗi đơn', 'tien', lambda g: None if not g['chi'] else _chia(g['chi'], g['so_don']), 'Chi quảng cáo chia số đơn không hủy, không hoàn', 1, 'mkt_tien', 'Quảng cáo'),
    ('roas', 'Tổng doanh số trên chi', 'le', lambda g: _chia(g['tien'], g['chi'], 1, 2), 'Mọi doanh số chia chi quảng cáo, gồm cả đơn không từ quảng cáo. ROAS ở màn Quảng cáo chỉ tính đơn đã gắn camp', 0, 'mkt_tien', 'Quảng cáo'),
    ('acos', 'Chi trên doanh số', 'pt', lambda g: None if not g['chi'] else _chia(g['chi'], g['tien'], 100, 1), 'Chi quảng cáo trên doanh số', 1, 'mkt_tien', 'Quảng cáo'),
    ('lai_sau_qc', 'Lãi sau quảng cáo', 'tien', lambda g: None if g['chi'] is None or g['don_thieu'] else _lai(g) - g['chi'], 'Lãi trước quảng cáo trừ chi quảng cáo', 0, 'mkt_tien', 'Quảng cáo'),
]
CS = {c[0]: c for c in CHI_SO}
CAN_CHI = {'chi', 'cpa', 'roas', 'acos', 'lai_sau_qc'}
CAN_PHI = {'lai', 'tl_lai', 'tran_qc', 'lai_sau_qc'}
CAN_VON = {'von', *CAN_PHI}
GAN_CAMP = 'Đơn được gán cho camp theo UTM ghi trên đơn POS Cake, đơn không có UTM thì theo nguồn và chiến dịch ở hồ sơ khách. Màn Quảng cáo gán cùng cách này.'

MOC = {'len': ('Ngày lên đơn', 'o.created'), 'gui': ('Ngày gửi hàng', "COALESCE(p.gui_luc,'')"), 'xong': ('Ngày giao xong, hủy, hoàn', 'o.closed_at')}


def _m(id_, nhom, ten, mo_ta, dong, so, cot='', kieu='', o='', loc=None, moc='len'):
    return dict(id=id_, nhom=nhom, ten=ten, mo_ta=mo_ta, ch=dict(dong=dong, cot=cot, so=so.split(), kieu=kieu, o=o, loc=loc or {}, moc=moc))


MAU = [
    _m('kd-ngay', 'Kinh doanh', 'Bán hàng từng ngày', 'Đơn, tiền, lượt đặt thành đơn và lãi mỗi ngày', 'ngay', 'tien so_don gt_don tl_chot tl_mat lai', kieu='duong'),
    _m('kd-san-pham', 'Kinh doanh', 'Sản phẩm nào đáng đẩy', 'Tiền, lãi, hủy và hoàn của từng sản phẩm', 'san_pham', 'tien so_don mon tl_mat tl_hoan lai tl_lai', kieu='ngang'),
    _m('kd-gio', 'Kinh doanh', 'Giờ nào khách đặt nhiều', 'Đơn lên theo giờ và thứ, để xếp người trực', 'gio', 'tao tl_chot tien', cot='thu', o='tao'),
    _m('kd-gia-don', 'Kinh doanh', 'Đơn to, đơn nhỏ', 'Khoảng giá trị đơn nào ra lãi', 'gia_don', 'so_don tien ty_trong tl_mat tl_hoan lai', kieu='cot'),
    _m('kd-so-mon', 'Kinh doanh', 'Mua một món hay nhiều món', 'Hiệu quả của combo và bán kèm', 'so_mon', 'so_don tien gt_don tl_mat tl_hoan lai', kieu='cot'),
    _m('mk-nguon', 'Marketing', 'Nguồn đơn nào có lãi', 'Từ lượt đặt tới lãi, kèm trần quảng cáo mỗi đơn', 'nguon', 'tao de_so tl_chot so_don tien tl_hoan lai tran_qc', kieu='ngang', o='tien'),
    _m('mk-tai-khoan', 'Marketing', 'Tài khoản quảng cáo', 'So các tài khoản theo UTM source', 'tai_khoan', 'tao tl_chot so_don tien tl_hoan lai tran_qc', kieu='ngang', o='tien'),
    _m('mk-camp', 'Marketing', 'Chiến dịch', 'Chiến dịch nào ra đơn thật, chiến dịch nào toàn hủy, hoàn', 'camp', 'tao tl_chot so_don tien tl_hoan lai tran_qc', kieu='ngang', o='tien'),
    _m('mk-noi-dung', 'Marketing', 'Nội dung quảng cáo', 'Mẫu quảng cáo nào ra đơn chất lượng', 'noi_dung', 'tao tl_chot so_don tien tl_hoan tran_qc', kieu='ngang', o='tien'),
    _m('mk-nguon-tuan', 'Marketing', 'Nguồn đơn qua từng tuần', 'Nguồn nào đang lên, nguồn nào hụt dần', 'nguon', 'tien so_don', cot='tuan', o='tien'),
    _m('mk-chi', 'Marketing', 'Chi quảng cáo từng ngày', 'Chi, chi mỗi đơn, tổng doanh số trên chi, lãi sau quảng cáo', 'ngay', 'chi so_don cpa tien roas acos lai_sau_qc', kieu='duong', o='tien'),
    _m('vh-tinh', 'Giao hàng', 'Tỉnh nào hay hoàn', 'Tỷ lệ hoàn, phí, số ngày giao từng tỉnh', 'tinh', 'gui giao hoan tl_hoan tien_hoan phi_don ngay_giao', o='tl_hoan'),
    _m('vh-hang', 'Giao hàng', 'So các hãng vận chuyển', 'Hoàn, phí và tốc độ giao', 'hang_vc', 'gui giao hoan tl_hoan phi phi_don ngay_giao', kieu='cot', o='tl_hoan'),
    _m('vh-tinh-hang', 'Giao hàng', 'Hãng nào hợp tỉnh nào', 'Gợi ý hãng cho từng tỉnh, kèm tỷ lệ hoàn của từng hãng', 'tinh', 'tl_hoan gui hoan', cot='hang_vc', o='tl_hoan'),
    _m('vh-ly-do', 'Giao hàng', 'Vì sao hoàn', 'Lý do hoàn theo từng hãng', 'ly_do_hoan', 'hoan tien_hoan phi', cot='hang_vc', o='hoan', loc={'trang_thai': ['Hoàn hàng']}),
    _m('vh-xu-ly', 'Giao hàng', 'Gửi chậm có hoàn nhiều hơn không', 'So đơn gửi nhanh với đơn để lâu', 'xu_ly', 'gui giao hoan tl_hoan ngay_giao', kieu='cot', o='tl_hoan'),
    _m('qt-nhan-vien', 'Quản trị', 'Hiệu quả từng người bán', 'Lượt nhận, lượt đặt thành đơn, hoàn, giá trị đơn, lãi', 'nguoi_ban', 'tao tl_chot so_don tien gt_don tl_mat tl_hoan lai', kieu='ngang', o='tien'),
    _m('qt-lai', 'Quản trị', 'Lãi từng tháng', 'Doanh số, giá vốn, phí hãng, lãi trước quảng cáo', 'thang', 'tien von phi lai tl_lai tl_mat tl_hoan', kieu='cot', o='lai'),
    _m('qt-tuan', 'Quản trị', 'Sức khỏe từng tuần', 'Các tỷ lệ chính qua từng tuần', 'tuan', 'tien so_don tl_chot tl_mat tl_hoan ngay_gui ngay_giao', kieu='duong'),
    _m('qt-khach', 'Quản trị', 'Khách mới và khách mua lại', 'Khách cũ góp bao nhiêu', 'khach', 'so_don khach tien ty_trong gt_don tl_hoan', kieu='cot', o='tien'),
]


# ---------- Quyền ----------
def _duoc(x, q):
    return q is None or x.co(*(q if isinstance(q, tuple) else (q,)))


def _chieu_duoc(x):
    return [k for k, c in CHIEU.items() if _duoc(x, c[3])]


def _cs_duoc(x):
    return [c[0] for c in CHI_SO if _duoc(x, c[6])]


def _cau_hinh_bc(x, d):
    """Kiểm một cấu hình báo cáo, trả bản sạch. Chỉ số người này không được xem thì bỏ, không báo lỗi, để mẫu dùng chung mở được."""
    d = d if isinstance(d, dict) else {}
    chieu, cs = _chieu_duoc(x), _cs_duoc(x)
    dong, cot = d.get('dong') or 'ngay', d.get('cot') or ''
    if dong not in chieu or cot and cot not in chieu:
        raise Loi('Bạn chưa được xem theo cách này' if dong in CHIEU and (not cot or cot in CHIEU) else 'Không có cách xem này')
    so = d.get('so') if isinstance(d.get('so'), list) else []
    so = [s for s in dict.fromkeys(str(s) for s in so) if s in cs][:12] or ['so_don', 'tien']
    loc = {}
    for k, v in (d.get('loc') if isinstance(d.get('loc'), dict) else {}).items():
        if k not in chieu or not isinstance(v, list):
            raise Loi('Bộ lọc chưa đúng')
        if v:
            loc[k] = [str(i)[:200] for i in v[:50]]
    if loc.get('camp'):  # báo cáo lưu từ trước lọc theo ID quảng cáo, tên chiến dịch hay tên tỉnh cũ
        quy = _quy_camp(x.db)
        loc['camp'] = list(dict.fromkeys(quy(i) for i in loc['camp']))
    if loc.get('tinh'):
        loc['tinh'] = list(dict.fromkeys(_ten_tinh(i) for i in loc['tinh']))
    if loc.get('nguoi_ban'):  # báo cáo lưu từ trước lọc theo tên một quản lý thì nay là nhóm Quản lý
        ql = {f'u{i}' for i in quyen.ds_quan_ly(x.db)}
        loc['nguoi_ban'] = list(dict.fromkeys('ql' if i in ql else i for i in loc['nguoi_ban']))
    return dict(dong=dong, cot='' if cot == dong else cot, so=so, o=d['o'] if d.get('o') in so else so[0], loc=loc,
                moc=d['moc'] if d.get('moc') in MOC else 'len', kieu=d['kieu'] if d.get('kieu') in ('cot', 'duong', 'ngang', 'bang') else '')


def _doc_ch(x):
    try:
        return _cau_hinh_bc(x, json.loads(x.q.get('ch') or '{}'))
    except ValueError:
        raise Loi('Cấu hình báo cáo chưa đúng')


# ---------- Đọc đơn ----------
@lru_cache(4000)
def _tuan(ngay):
    return cong_ngay(ngay, -dt.date.fromisoformat(ngay).weekday())


def _buoi(gio):
    return '0' if gio >= 23 or gio < 6 else '1' if gio < 11 else '2' if gio < 14 else '3' if gio < 18 else '4'


def _gio_giua(a, b):
    """Số giờ từ a tới b; thiếu giờ hoặc ngược thì None."""
    try:
        n = (dt.datetime.fromisoformat(b[:19]) - dt.datetime.fromisoformat(a[:19])).total_seconds() / 3600
    except ValueError:
        return None
    return n if n >= 0 else None


def _so_mon(d):
    n = sum(g[3] for g in d['dong'])  # số món lúc đặt, đơn hoàn vẫn giữ số cũ
    return '0' if n <= 0 else str(n) if n < 3 else '3' if n < 5 else '4'


def _ten_tinh(chu):
    """Tên tỉnh theo 34 tỉnh mới, như Bản đồ và So hãng theo tỉnh. Không đọc được thì giữ nguyên chữ ở POS Cake."""
    i = ban_do.tinh_cua(chu or '')
    return chu or '' if i == ban_do.CHUA_RO else ban_do.TEN_TINH[i]


def _quy_camp(db):
    """Hàm đổi UTM campaign (mã hoặc tên) hay '\x01' + ID quảng cáo về mã chiến dịch, để một chiến dịch chỉ có một dòng. Chưa biết chiến dịch nào thì giữ nguyên."""
    _, theo_qc, theo_ma = _camp(db, cau_hinh(db, pc.NGUON).get('shop', ''))

    def quy(k):
        c = theo_qc.get(k[1:]) if k[:1] == '\x01' else theo_ma.get(k)
        return c['id'] if c else k
    return quy


# Cách đọc từng chiều từ một đơn. camp_crm tính trong _nap vì cần danh sách camp
TINH_NHAN = {
    'ngay': lambda d: d['r']['luc'][:10], 'tuan': lambda d: _tuan(d['r']['luc'][:10]), 'thang': lambda d: d['r']['luc'][:7],
    'quy': lambda d: f"{d['r']['luc'][:4]}-{(int(d['r']['luc'][5:7]) + 2) // 3}", 'thu': lambda d: str(dt.date.fromisoformat(d['r']['luc'][:10]).weekday()),
    'gio': lambda d: f"{int(d['r']['luc'][11:13] or 0):02d}", 'buoi': lambda d: _buoi(int(d['r']['luc'][11:13] or 0)),
    'so_mon': _so_mon, 'gia_don': lambda d: str(next(i for i, (n, _) in enumerate(GIA_DON) if d['r']['total'] < n)),
    'nguon': lambda d: d['r']['nguon'] or '', 'kenh': lambda d: don_pos.kenh(d['r']['utm_nguon']) if d['r']['utm_nguon'] else '', 'tai_khoan': lambda d: d['r']['utm_nguon'] or '',
    'page': lambda d: d['r']['page_id'] or d['r']['page'] or '', 'camp': lambda d: d['r']['utm_camp'] or ('\x01' + d['r']['quang_cao'] if d['r']['quang_cao'] else ''),
    'noi_dung': lambda d: d['r']['utm_noi_dung'] or '', 'marketer': lambda d: d['r']['marketer'] or '',
    'nguoi_ban': lambda d: f"u{d['r']['user_id']}" if d['r']['user_id'] else d['r']['nv'], 'khach': lambda d: '1' if d['r']['mua_lai'] else '0',
    'tinh': lambda d: _ten_tinh(d['r']['tinh']), 'hang_vc': lambda d: d['r']['van_chuyen'], 'kho': lambda d: d['r']['kho'] or '',
    'xu_ly': lambda d: '3' if d['cho'] is None else '0' if d['cho'] < 24 else '1' if d['cho'] < 48 else '2',
    'ly_do_hoan': lambda d: (d['r']['ly_do_hoan'] or '') if d['r']['tt'] == 'Hoàn hàng' else '', 'trang_thai': lambda d: d['r']['tt'], 'thanh_toan': lambda d: d['r']['pay'],
}


class Nhan(dict):
    """Nhãn của một đơn theo từng chiều, chiều nào hỏi tới mới tính: một báo cáo chỉ dùng một, hai chiều trong hơn hai mươi chiều."""
    __slots__ = ('don', 'cach')

    def __init__(self, don, cach):
        self.don, self.cach = don, cach

    def __missing__(self, k):
        v = self[k] = self.cach[k](self.don)
        return v


def _nap(x, k, truoc=False, moc='len'):
    """Mọi đơn của kỳ, mỗi đơn một dict: g = số gốc, chieu = giá trị từng chiều, dong = các món."""
    w, a = k.trong(MOC[moc][1], truoc)
    s, b = k.cua('o.user_id')
    # Hàng đã giao của kỳ trước chỉ tính tới cùng thời điểm như hôm nay, như báo cáo Doanh số
    han = han_truoc(k.tu, k.truoc[0]) if truoc else ''
    khop, camp = mk.Khop(rows(x.db.execute('SELECT * FROM mkt_camp'))), {}

    def camp_crm(r):
        c = r['utm_camp'] or '', r['utm_nguon'] or '', r['kh_nguon'], r['kh_cd']
        if c not in camp:
            camp[c] = str(khop.cua_don(*c)[0] or '')
        return camp[c]
    quy = []  # bảng chiến dịch chỉ đọc khi có người xem theo chiến dịch

    def chien_dich(d):
        if not quy:
            quy.append(_quy_camp(x.db))
        return quy[0](TINH_NHAN['camp'](d))
    ql = quyen.ds_quan_ly(x.db)
    tinh_nhan = {**TINH_NHAN, 'camp': chien_dich, 'camp_crm': lambda d: camp_crm(d['r']), 'nguoi_ban': lambda d: 'ql' if d['r']['user_id'] in ql else TINH_NHAN['nguoi_ban'](d)}
    nhom = {r[0]: r[1] for r in x.db.execute('SELECT ma,nhom FROM san_pham')}
    kq = {}
    for r in x.db.execute(f"""SELECT o.id, o.customer_id kh, o.user_id, o.loai='Bán' ban, o.status, o.status tt, ({DON}) con, {LUC_XONG} xong, o.subtotal, o.discount, o.ship, o.total, o.pay, o.created, o.delivered, o.closed_at, o.hang, o.van_chuyen, o.so_luong,
          CASE WHEN o.{CON_HIEU_LUC} AND NOT {nhap()} THEN {MUA_LAI} ELSE EXISTS(SELECT 1 FROM orders e WHERE e.customer_id=o.customer_id AND e.loai='Bán' AND e.{CON_HIEU_LUC} AND NOT {nhap('e.')} AND e.created<substr(o.created,1,10)) END mua_lai,
          {CHUA_LEN} de_so, {f'{CHO_XN} AND NOT {CHUA_LEN}' if LA_CHO_RIENG else '0'} cho_xn, (o.status='Hủy đơn' OR {nhap()}) AND EXISTS(SELECT 1 FROM orders e WHERE e.customer_id=o.customer_id AND e.loai='Bán' AND e.status<>'Hủy đơn' AND NOT {nhap('e.')} AND ABS(julianday(e.created)-julianday(o.created))<={TRUNG}) trung, {MOC[moc][1]} luc, p.order_id pos, p.page_id, p.page, p.tinh, p.nguon, p.kho, p.quang_cao, p.utm_nguon, p.utm_camp, p.utm_noi_dung, p.marketer, p.gui_luc, p.ly_do_hoan, p.phi_vc,
          COALESCE(json_extract(n.du_lieu,'$.nv_ten'),'') nv, TRIM(COALESCE(kh.source,'')) kh_nguon, TRIM(COALESCE(kh.campaign,'')) kh_cd
        FROM orders o LEFT JOIN customers kh ON kh.id=o.customer_id LEFT JOIN don_pos p ON p.order_id=o.id LEFT JOIN nguon_cho n ON n.nguon='{pc.NGUON}' AND n.shop=p.shop AND n.ma_ngoai=p.ma
        WHERE {TRONG} AND {w}{s}""", [*a, *b]):
        gui = r['gui_luc'] or ''
        d = kq[r['id']] = dict(r=r, id=r['id'], dong=[], han=han, cho=_gio_giua(r['created'], gui) if gui else None)
        d['chieu'] = Nhan(d, tinh_nhan)
    mon = {}  # nhiều đơn cùng một món: dùng chung một nhãn cho đỡ tốn RAM
    for oid, ma, mau, size, sl, gia, dat in x.db.execute(f"""SELECT d.order_id, d.ma, d.mau_sac, d.size, d.so_luong-d.tra, d.so_luong*d.gia, d.so_luong FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id JOIN don_dong d ON d.order_id=o.id
            WHERE {TRONG} AND {w}{s} ORDER BY d.id""", [*a, *b]):
        m = mon.get((ma, mau, size))
        if m is None:
            m = mon[(ma, mau, size)] = dict(san_pham=ma, nhom_hang=nhom.get(ma, ''), mau=mau, size=size)
        kq[oid]['dong'].append((m, sl, gia, dat))
    # Món POS Cake chưa khớp mã: tiền nằm ở dòng chưa ghi mã như báo cáo Sản phẩm, không dồn sang món đã khớp. Số món là 0 vì chưa biết món gì
    for oid, tien in tien_la(x.db, f'{TRONG} AND {w}{s}', [*a, *b]).items():
        dong = kq[oid]['dong']
        if dong and (them := min(tien or 0, kq[oid]['r']['subtotal'] - sum(m[2] for m in dong))) > 0:
            dong.append((dict.fromkeys(THEO_MON, ''), 0, them, 0))
            kq[oid]['la'] = 1  # chỉ dòng chưa ghi mã là thiếu, tiền món đã khớp vẫn đúng
    for d in kq.values():
        if 'la' not in d:
            d['la'] = 2 if hang.thieu_mon(d['r']['so_luong'], [m[3] for m in d['dong']]) else 0
    return list(kq.values())


def _so_don(d, von):
    """Số gốc của cả đơn, theo thứ tự GOC. Tiền chưa chia theo món."""
    r, g = d['r'], [0] * len(GOC)
    ban, tt = r['ban'], r['tt']
    if r['cho_xn']:  # chờ xác nhận: chưa là đơn (doanh_so.TINH), không cộng vào đâu, càng không phải đơn hoàn
        return g
    if r['de_so']:
        g[_DE_SO], g[_TRUNG] = 1, int(bool(r['trung']))
        return g
    con, phi, tong = r['con'], r['phi_vc'] or 0, r['total']
    g[_TAO] = ban
    if tt == 'Hủy đơn':
        g[_HUY], g[_TIEN_HUY] = ban, tong
        g[_TRUNG] = g[_HUY_TRUNG] = ban and int(bool(r['trung']))
        return g
    gui = (r['gui_luc'] or '') if r['pos'] else r['created'] if tt != 'Chờ giao' else ''
    g[_GUI], g[_PHI], g[_DON_PHI] = ban if gui or tt != 'Chờ giao' else 0, phi, int(phi > 0)
    g[_THIEU_PHI] = int(phi <= 0 and tt in ('Giao thành công', 'Hoàn hàng'))  # đã có kết quả mà chưa biết phí, như lai_don._thieu
    if r['pos'] and d['cho'] is not None:
        g[_GUI_N], g[_GUI_GIO] = 1, d['cho']
    if not con:
        g[_HOAN], g[_TIEN_HOAN], g[_PHI_HOAN] = ban, tong, phi
        return g
    g[_SO_DON], g[_TIEN], g[_HANG], g[_GIAM], g[_SHIP], g[_MUA_LAI] = ban, tong, r['subtotal'], r['discount'], r['ship'], int(bool(ban and r['mua_lai']))
    if da_giao(r):
        g[_GIAO_HET] = ban
        if da_giao(r, d['han']):
            g[_GIAO], g[_GIAO_TIEN] = ban, tong
        ngay = _gio_giua(gui[:10] + 'T00:00:00', r['delivered'][:10] + 'T00:00:00') if r['pos'] and gui and r['delivered'] else None
        if ngay is not None:
            g[_GIAO_N], g[_GIAO_NGAY] = 1, ngay / 24
    else:
        g[_CHO if tt == 'Chờ giao' else _DANG] = ban
    return g


TIEN_CHIA = tuple(VT[k] for k in ('tien', 'hang', 'giam', 'ship', 'giao_tien', 'tien_huy', 'tien_hoan', 'phi', 'phi_hoan'))
CONG_MON = (*TIEN_CHIA, VT['mon'], VT['von'], VT['thieu_von'])


def gom(ds, von, dong, cot='', loc=None):
    """{(khóa dòng, khóa cột): (số gốc, tập khách)} và tổng. Tổng tính từ đơn, không cộng từ các dòng, nên đơn có hai sản phẩm chỉ đếm một lần."""
    loc, o, tong, khach = loc or {}, {}, [0] * len(GOC), set()
    loc_don = [(k, set(v)) for k, v in loc.items() if k not in THEO_MON]
    loc_mon = [(k, set(v)) for k, v in loc.items() if k in THEO_MON]
    theo_mon = bool(loc_mon) or dong in THEO_MON or cot in THEO_MON
    for d in ds:
        ch = d['chieu']
        if d['r']['cho_xn']:
            continue
        if any(ch[k] not in v for k, v in loc_don):
            continue
        if 'goc' not in d:
            d['goc'] = _so_don(d, von)  # một lượt xem gom nhiều lần theo nhiều chiều, chỉ tính mỗi đơn một lần
        goc, mon = d['goc'], d['dong'] or [(dict.fromkeys(THEO_MON, ''), 0, 0, 0)]
        con = goc[VT['tien']] or goc[VT['so_don']] or d['r']['con']
        phan = [m for m in mon if all(m[0][k] in v for k, v in loc_mon)] if loc_mon else mon
        if not phan:
            continue
        muc = {}
        if theo_mon:
            if 'chia' not in d:
                d['chia'] = {i: chia_tien([m[2] for m in mon], goc[i]) for i in TIEN_CHIA if goc[i]} if len(mon) > 1 else None
            chia = d['chia']
            for i, m in enumerate(mon):
                if loc_mon and not any(m is p for p in phan):
                    continue
                g = muc.setdefault((m[0][dong] if dong in THEO_MON else ch[dong] if dong else '', m[0][cot] if cot in THEO_MON else ch[cot] if cot else ''), None)
                if g is None:
                    g = list(goc)
                    for j in TIEN_CHIA:
                        g[j] = 0
                    muc[(m[0][dong] if dong in THEO_MON else ch[dong] if dong else '', m[0][cot] if cot in THEO_MON else ch[cot] if cot else '')] = g
                for j in TIEN_CHIA:
                    g[j] += chia[j][i] if chia and j in chia else 0 if chia else goc[j]
                if con:
                    _them_mon(g, m, von, d['la'] == 2 or d['la'] == 1 and not m[0]['san_pham'])
        else:
            g = list(goc)
            if con:
                for m in mon:
                    _them_mon(g, m, von, d['la'])
            muc[(ch[dong] if dong else '', ch[cot] if cot else '')] = g
        mua = d['r']['kh'] if goc[VT['so_don']] else None
        if len(muc) == 1:
            chung = next(iter(muc.values()))
        else:
            chung = list(goc)
            for j in CONG_MON:
                chung[j] = sum(g[j] for g in muc.values())
            chung[_DON_THIEU] = max(g[_DON_THIEU] for g in muc.values())
        for j, v in enumerate(chung):
            if v:
                tong[j] += v
        khach.add(mua)
        for kh, g in muc.items():
            cu = o.get(kh)
            if cu is None:
                cu = o[kh] = ([0] * len(GOC), set())
            for j, v in enumerate(g):
                if v:
                    cu[0][j] += v
            cu[1].add(mua)
    return o, (tong, khach)


def _them_mon(g, m, von, la):
    if la:
        g[_DON_THIEU] = 1
    g[VT['mon']] += m[1]
    if m[1]:
        v = von.get(m[0]['san_pham'])
        if v is None:
            g[VT['thieu_von']] += m[1]
            g[_DON_THIEU] = 1
        else:
            g[VT['von']] += v * m[1]


def _so(o, chi=None):
    """Số gốc thành dict để tính chỉ số."""
    return {**dict(zip(GOC, o[0])), 'khach': len(o[1] - {None}), 'chi': chi}


def cong_o(ds):
    ds, t, kh = list(ds), [0] * len(GOC), set()
    for g, k in ds:
        t = [a + b for a, b in zip(t, g)]
        kh |= k
    return t, kh


def tinh(g, cs, tong=None):
    """{khóa chỉ số: giá trị}. None: không tính được."""
    kq = {}
    for k in cs:
        kq[k] = _chia(g['tien'], tong['tien'], 100, 1) if k == 'ty_trong' and tong else None if k == 'ty_trong' else CS[k][3](g)
    return kq


# ---------- Tên ----------
class Ten:
    """Đổi khóa của một chiều thành chữ đọc được."""
    def __init__(self, db):
        self.db, self.nho = db, {}

    def _bang(self, chieu):
        db = self.db
        if chieu == 'san_pham':
            return {r[0]: r[1] or r[0] for r in db.execute('SELECT ma,ten FROM san_pham')}
        if chieu == 'nguoi_ban':
            return {'ql': 'Quản lý', **{f'u{r[0]}': r[1] for r in db.execute('SELECT id,name FROM users')}}
        if chieu == 'camp_crm':
            return {str(r[0]): r[1] for r in db.execute('SELECT id,ten FROM mkt_camp')}
        shop = cau_hinh(db, pc.NGUON).get('shop', '')
        if chieu == 'page':
            return {**pk_ban.ten_nguon(db, shop), **{r[0]: r[1] for r in db.execute("SELECT page_id, MAX(page) FROM don_pos WHERE page_id<>'' AND page<>'' GROUP BY 1")}}
        if chieu == 'camp':
            _, theo_qc, theo_ma = _camp(db, shop)
            return {**{k: c['ten'] for k, c in theo_ma.items()}, **{'\x01' + q: c['ten'] for q, c in theo_qc.items()}}
        return {}

    def __call__(self, chieu, k):
        if k == KHAC:
            return 'Còn lại'
        if chieu in NHAN:
            return NHAN[chieu][int(k)]
        if chieu == 'ngay':
            return ngay_vn(k)
        if chieu == 'tuan':
            return f'{ngay_vn(k)[:5]}–{ngay_vn(cong_ngay(k, 6))[:5]}'
        if chieu == 'thang':
            return f'Tháng {int(k[5:])}/{k[:4]}'
        if chieu == 'quy':
            return f'Quý {k[5:]}/{k[:4]}'
        if chieu == 'gio':
            return f'{int(k)}h'
        if not k:
            return CHIEU[chieu][2]
        if chieu not in self.nho:
            self.nho[chieu] = self._bang(chieu)
        return self.nho[chieu].get(k) or ('Quảng cáo chưa rõ chiến dịch' if k[0] == '\x01' else k)


def _cho(chieu, k):
    """Chỗ đứng của khóa trong chiều có thứ tự riêng."""
    return TT.index(k) if chieu == 'trang_thai' and k in TT else k


def _day_du(k, chieu):
    """Các mốc thời gian của kỳ, để ngày không có đơn vẫn hiện số 0."""
    if chieu == 'gio':
        return [f'{h:02d}' for h in range(24)]
    if chieu in ('ngay', 'tuan', 'thang', 'quy'):
        doi = {'ngay': lambda n: n, 'tuan': _tuan, 'thang': lambda n: n[:7], 'quy': lambda n: f'{n[:4]}-{(int(n[5:7]) + 2) // 3}'}[chieu]
        return list(dict.fromkeys(doi(n) for n in k.ngay() if n <= hom_nay()))
    return []


# ---------- Chi quảng cáo ----------
def _chi(x, k, c, truoc=False):
    """({khóa dòng: chi}, tổng) hoặc (None, lý do). Chi nhập theo ngày và theo camp nên không chia được theo chiều khác."""
    if k.ai is not None or not (x.co('mkt_tien') and x.co('xem_het')):
        return None, 'Chi quảng cáo là của cả đội nên không chia cho từng nhân viên.'
    if c['cot'] or c['dong'] not in THOI_GIAN | {'camp_crm'} or set(c['loc']) - {'camp_crm'} or c['moc'] != 'len':
        return None, 'Chi quảng cáo chỉ tính được khi xem theo thời gian hoặc theo kế hoạch camp, không chia cột, không lọc thêm.'
    tu, den = k.truoc if truoc else (k.tu, k.den)
    kq, tong = {}, 0
    for r in x.db.execute('SELECT camp_id, ngay, chi FROM mkt_chi WHERE ngay BETWEEN ? AND ?', (tu, den)):
        if c['loc'].get('camp_crm') and str(r['camp_id']) not in c['loc']['camp_crm']:
            continue
        n = r['ngay']
        kh = {'ngay': n, 'tuan': _tuan(n), 'thang': n[:7], 'quy': f'{n[:4]}-{(int(n[5:7]) + 2) // 3}', 'thu': str(dt.date.fromisoformat(n).weekday()), 'camp_crm': str(r['camp_id'])}[c['dong']]
        kq[kh] = kq.get(kh, 0) + r['chi']
        tong += r['chi']
    return (kq, tong) if kq else (None, 'Kỳ này chưa có chi quảng cáo trong CRM. Nhập ở Marketing, mục Quảng cáo.')


# ---------- API ----------
@route('GET', '/api/bao_cao/tuy_chinh/khai', quyen=QUYEN)
def khai(x):
    """Các chiều, chỉ số, mẫu mà người này dùng được, và các báo cáo đã lưu."""
    chieu, cs = _chieu_duoc(x), _cs_duoc(x)
    mau = [m for m in MAU if m['ch']['dong'] in chieu and (not m['ch']['cot'] or m['ch']['cot'] in chieu) and (m['id'] != 'mk-chi' or 'chi' in cs)]
    return {'chieu': [[k, CHIEU[k][0], CHIEU[k][1]] for k in chieu], 'chi_so': [dict(k=c[0], ten=c[1], dang=c[2], giai=c[4], nguoc=c[5], nhom=c[7]) for c in CHI_SO if c[0] in cs],
            'moc': [[k, v[0]] for k, v in MOC.items()], 'mau': [{**m, 'ch': {**m['ch'], 'so': [s for s in m['ch']['so'] if s in cs]}} for m in mau], 'luu': _ds_luu(x), 'chung_duoc': int(_chung_duoc(x))}


@route('GET', '/api/bao_cao/tuy_chinh', quyen=QUYEN)
def xem(x):
    """ch = cấu hình báo cáo dạng JSON (dong, cot, so[], o, loc{}, moc, kieu), cùng tu, den, owner."""
    c, k = _doc_ch(x), Ky(x)
    von, ten = hang.von_that(x.db), Ten(x.db)
    o, tong = gom(_nap(x, k, False, c['moc']), von, c['dong'], c['cot'], c['loc'])  # từng kỳ một, xong kỳ nào bỏ đơn của kỳ đó khỏi RAM
    o0, tong0 = gom(_nap(x, k, True, c['moc']), von, c['dong'], '', c['loc'])
    luu_y, can_chi = [], bool(CAN_CHI & set(c['so']))
    chi, chi_tong = _chi(x, k, c) if can_chi else (None, None)
    chi0, chi0_tong = _chi(x, k, c, True) if can_chi and chi is not None else (None, None)
    if can_chi and chi is None:
        luu_y.append(chi_tong)
        chi_tong = None
    chi0_tong = chi0_tong if chi0 is not None else None
    t, t0 = _so(tong, chi_tong), _so(tong0, chi0_tong)

    # Dòng
    dong, thu_tu = {}, CHIEU[c['dong']][4]
    for (d, _), v in o.items():
        dong.setdefault(d, []).append(v)
    so_dong = {d: _so(cong_o(v) if len(v) > 1 else v[0], (chi or {}).get(d, 0) if chi is not None else None) for d, v in dong.items()}
    trong = _so(([0] * len(GOC), set()), 0 if chi is not None else None)
    for d in [*(_day_du(k, c['dong']) if not c['loc'].get(c['dong']) else []), *(chi or {})]:
        so_dong.setdefault(d, {**trong, 'chi': (chi or {}).get(d, 0)} if chi is not None else trong)
    truoc = {d: _so(v, (chi0 or {}).get(d, 0) if chi0 is not None else None) for (d, _), v in o0.items()}
    bang = [dict(k=d, ten=ten(c['dong'], d), so=tinh(g, c['so'], t), truoc=tinh(truoc[d], c['so'], t0) if d in truoc and truoc[d]['tao'] >= DU_SO and c['dong'] not in ('ngay', 'tuan', 'thang', 'quy') else None,
                 n=g['tao'] + g['de_so'], xong=g['giao_het'] + g['hoan'], thieu=int(g['don_thieu'] > 0), don_thieu=g['don_thieu']) for d, g in so_dong.items()]
    if thu_tu:
        bang.sort(key=lambda r: _cho(c['dong'], r['k']))
    else:
        bang.sort(key=lambda r: (r['k'] == '', -(r['so'][c['o']] if r['so'][c['o']] is not None else -10**15), -r['n'], r['ten']))

    # Cột của bảng chéo: nhiều quá thì gộp phần nhỏ vào "Còn lại"
    cheo = None
    if c['cot']:
        theo = {}
        for (_, q), v in o.items():
            theo.setdefault(q, []).append(v)
        ds_cot = {q: _so(cong_o(v)) for q, v in theo.items()}
        lon = sorted(ds_cot, key=lambda q: -(ds_cot[q]['tao'] + ds_cot[q]['de_so']))
        giu = lon if len(lon) <= TOI_DA_COT or CHIEU[c['cot']][4] and len(lon) <= 31 else lon[:TOI_DA_COT - 1]
        giu = sorted(giu, key=lambda q: _cho(c['cot'], q)) if CHIEU[c['cot']][4] else [q for q in giu if q] + [q for q in giu if not q]
        con, oi = set(lon) - set(giu), {}
        for (d, q), v in o.items():
            oi.setdefault((d, KHAC if q in con else q), []).append(v)
        cot = giu + ([KHAC] if con else [])
        cheo = dict(cot=[[q, ten(c['cot'], q)] for q in cot], tong=[tinh(ds_cot[q] if q != KHAC else _so(cong_o(v for z in con for v in theo[z])), [c['o']], t)[c['o']] for q in cot],
                    so={r['k']: [(lambda g: [tinh(g, [c['o']], t)[c['o']], g['tao'] + g['de_so']])(_so(cong_o(oi[(r['k'], q)]))) if (r['k'], q) in oi else None for q in cot] for r in bang[:TOI_DA_DONG]})

    if CAN_VON & set(c['so']) and t['don_thieu']:
        luu_y.append(f"{t['don_thieu']} đơn thiếu món, có món chưa nối mã hoặc món chưa có giá vốn, nên các dòng có đơn đó và dòng Tổng để trống lãi. Nối đủ mã và điền giá vốn thì số tự hiện lại.")
    if CAN_VON & set(c['so']) and t['thieu_von']:
        luu_y.append(f"{t['thieu_von']} món chưa có giá vốn (để trống hoặc 0đ). Điền giá vốn ở màn Sản phẩm.")
    thieu_phi = t['thieu_phi'] if CAN_PHI & set(c['so']) else 0
    if thieu_phi:
        luu_y.append(f'{thieu_phi} đơn đã giao hoặc hoàn chưa có phí trả hãng, lãi đang tính như phí 0đ nên cao hơn thật. Xem từng đơn ở màn Lãi thật.')
    dung = {c['dong'], c['cot'], *c['loc']}
    if 'camp_crm' in dung:
        luu_y.append(GAN_CAMP)
    if 'tinh' in dung:
        luu_y.append('Tỉnh ghi theo 34 tỉnh mới, đơn ghi tên tỉnh cũ được gộp vào tỉnh mới.')
    if dung & SAU_GUI and {'tl_huy', 'tl_mat', 'tl_chot', 'huy', 'mat', 'tran_qc', 'tao'} & set(c['so']):
        luu_y.append('Tỉnh, hãng và thời gian xử lý chỉ có sau khi đơn được gửi, nên đơn hủy nằm hết ở dòng chưa ghi. Xem tỷ lệ hủy theo nguồn, sản phẩm hoặc người bán thì đúng hơn.')
    if t['dang'] + t['cho'] and {'tl_hoan', 'lai', 'giao', 'giao_tien', 'hoan'} & set(c['so']):
        luu_y.append(f"Còn {t['dang'] + t['cho']} đơn chưa giao xong nên số hoàn và lãi có thể đổi.")
    if c['dong'] in THEO_MON or c['cot'] in THEO_MON:
        luu_y.append('Đơn có nhiều sản phẩm được đếm ở mỗi sản phẩm, nên cộng cột số đơn sẽ lớn hơn tổng. Tiền thì chia theo giá trị từng món.')
    return {'ch': c, 'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'tong': tinh(t, c['so'], t), 'tong_truoc': tinh(t0, c['so'], t0) if t0['tao'] >= DU_SO else None,
            'dong': bang[:TOI_DA_DONG], 'so_dong': len(bang), 'thu_tu': thu_tu, 'cheo': cheo, 'luu_y': luu_y, 'thieu_von': t['thieu_von'] if CAN_VON & set(c['so']) else 0, 'don_thieu': t['don_thieu'] if CAN_VON & set(c['so']) else 0, 'thieu_phi': thieu_phi, 'co': int(t['tao'] + t['de_so'] > 0),
            'ten_loc': {q: [[v, ten(q, v)] for v in vs if q not in NHAN or v in map(str, range(len(NHAN[q])))] for q, vs in c['loc'].items()}}


@route('GET', '/api/bao_cao/tuy_chinh/gia_tri', quyen=QUYEN)
def gia_tri(x):
    """Các giá trị của một chiều trong kỳ, để chọn bộ lọc. [[khóa, tên, số lượt đặt]]"""
    q = x.q.get('chieu')
    if q not in _chieu_duoc(x):
        raise Loi('Không có cách lọc này')
    o, _ = gom(_nap(x, Ky(x), False, x.q.get('moc') if x.q.get('moc') in MOC else 'len'), {}, q)
    ten = Ten(x.db)
    ds = [[d, ten(q, d), g[0][VT['tao']] + g[0][VT['de_so']]] for (d, _), g in o.items()]
    return {'ds': sorted(ds, key=(lambda r: _cho(q, r[0])) if CHIEU[q][4] else (lambda r: (r[0] == '', -r[2], r[1])))[:500]}


def _treo(d, nay):
    """'cho': lên đơn hơn 2 ngày chưa gửi; 'giao': gửi hơn 7 ngày chưa có kết quả."""
    r = d['r']
    if r['de_so']:  # chưa lên món thì chưa có gì để gửi
        return ''
    if r['tt'] == 'Chờ giao' and r['created'][:10] < cong_ngay(nay, -2):
        return 'cho'
    if r['tt'] == 'Đang giao' and (r['gui_luc'] or r['created'])[:10] < cong_ngay(nay, -7):
        return 'giao'
    return ''


@route('GET', '/api/bao_cao/tuy_chinh/don', quyen=QUYEN)
def tung_don(x):
    """Các đơn nằm sau một ô số. Không kèm tên, số điện thoại khách; muốn xem khách thì mở đơn ở màn Đơn hàng, theo quyền của màn đó. treo=cho|giao: chỉ đơn để lâu.
    Đơn chờ xác nhận không nằm trong số nào của báo cáo nên chỉ hiện ở danh sách đơn để lâu."""
    c, k = _doc_ch(x), Ky(x)
    moi, trang, ten, treo = doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 100), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), Ten(x.db), x.q.get('treo') or ''
    loc = [(q, set(v)) for q, v in c['loc'].items()]
    dung = lambda d: (treo or not d['r']['cho_xn']) and all(any(m[0][q] in v for m in d['dong'] or [(dict.fromkeys(THEO_MON, ''),)]) if q in THEO_MON else d['chieu'][q] in v for q, v in loc) and (not treo or _treo(d, hom_nay()) == treo)
    ds = sorted((d for d in _nap(x, k, False, c['moc']) if dung(d)), key=lambda d: (d['r']['created'], d['id']), reverse=True)
    trang = max(1, min(trang, -(-len(ds) // moi)))
    mot = ds[(trang - 1) * moi:trang * moi]
    ma = {r[0]: r[1] for r in x.db.execute('SELECT id,ma_ngoai FROM orders WHERE id IN(SELECT value FROM json_each(?))', (json.dumps([d['id'] for d in mot]),))}
    return {'tong': len(ds), 'trang': trang, 'tien': sum(d['r']['total'] for d in ds), 'ds': [dict(id=d['id'], kh=d['r']['kh'] if x.co('khach') else None, ma=ma.get(d['id']) or str(d['id']), luc=d['r']['created'], hang=d['r']['hang'], tien=d['r']['total'], tt=d['r']['tt'],
            de_so=int(d['r']['de_so']), nguon=ten('nguon', d['chieu']['nguon']) if x.co('bc_hieu_qua') else '', nguoi=ten('nguoi_ban', TINH_NHAN['nguoi_ban'](d)), tinh=d['chieu']['tinh'], hang_vc=d['chieu']['hang_vc'], ly_do=d['chieu']['ly_do_hoan']) for d in mot]}


# ---------- Báo cáo đã lưu: settings, mỗi người một dòng ----------
def _chung_duoc(x):
    return x.co('xem_het') and x.co('ghi')


def _doc_luu(db, uid):
    r = db.execute('SELECT value FROM settings WHERE key=?', (f'bctc:{uid}',)).fetchone()
    return json.loads(r[0]) if r else []


def _ghi_luu(db, uid, ds):
    db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (f'bctc:{uid}', json.dumps(ds, ensure_ascii=False)))


def _ds_luu(x):
    """Của mình trước, rồi báo cáo người khác dùng chung mà mình xem được."""
    ten, kq = {r[0]: r[1] for r in x.db.execute('SELECT id,name FROM users')}, []
    for r in x.db.execute("SELECT key,value FROM settings WHERE key LIKE 'bctc:%'"):
        uid = int(r[0][5:])
        for b in json.loads(r[1]):
            if uid != x.user['id'] and not b['chung']:
                continue
            try:
                ch = _cau_hinh_bc(x, b['ch'])
            except Loi:
                continue
            kq.append(dict(id=b['id'], ten=b['ten'], chung=b['chung'], ch=ch, cua_toi=int(uid == x.user['id']), nguoi=ten.get(uid, 'Tài khoản đã xóa')))
    return sorted(kq, key=lambda b: (-b['cua_toi'], b['ten'].lower()))


@route('POST', '/api/bao_cao/tuy_chinh/luu', quyen=QUYEN)
def luu(x):
    """Lưu mới, hoặc ghi đè báo cáo của mình khi có id."""
    ten, ch = chuoi(x.body.get('ten'), 60), _cau_hinh_bc(x, x.body.get('ch'))
    if not ten:
        raise Loi('Đặt tên cho báo cáo')
    chung = int(bool(x.body.get('chung')))
    if chung and not _chung_duoc(x):
        raise Loi('Bạn chưa được chia sẻ báo cáo cho cả đội', 403)
    with LOCK:
        ds = _doc_luu(x.db, x.user['id'])
        id_ = chuoi(x.body.get('id'), 40)
        if any(b['ten'].lower() == ten.lower() and b['id'] != id_ for b in ds):
            raise Loi('Bạn đã có báo cáo tên này')
        if id_:
            b = next((b for b in ds if b['id'] == id_), None)
            if not b:
                raise Loi('Không tìm thấy báo cáo đã lưu', 404)
            b.update(ten=ten, ch=ch, chung=chung)
        else:
            if len(ds) >= TOI_DA_LUU:
                raise Loi(f'Mỗi người lưu tối đa {TOI_DA_LUU} báo cáo. Xóa bớt cái không dùng')
            so = max((int(b['id'].split('-')[1]) for b in ds), default=0) + 1
            id_ = f"{x.user['id']}-{so}"
            ds.append(dict(id=id_, ten=ten, ch=ch, chung=chung))
        _ghi_luu(x.db, x.user['id'], ds)
    return {'id': id_}


@route('POST', '/api/bao_cao/tuy_chinh/xoa', quyen=QUYEN)
def xoa(x):
    with LOCK:
        ds = _doc_luu(x.db, x.user['id'])
        con = [b for b in ds if b['id'] != x.body.get('id')]
        if len(con) == len(ds):
            raise Loi('Không tìm thấy báo cáo đã lưu', 404)
        _ghi_luu(x.db, x.user['id'], con)
    return {'ok': True}
