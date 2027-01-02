"""Năm nhóm khách ở Việc hôm nay của Msmile (chủ dự án yêu cầu 02/01/2027). Đổi cách xếp nhóm thì chỉ sửa ở đây."""
from crm import don_xl, muc_don, rules
from crm.core import cong_ngay
from crm.nhom_khach import khai

from .gop import MOC_NHOM_MUA

MOI_NHAN = MOC_NHOM_MUA[0]  # ngày: nhận hàng trong khoảng này là mới nhận, lâu hơn là khách cũ. Cùng mốc "Mới mua" ở hồ sơ khách
_LIEN_HE = f"t.kind IN({','.join(repr(k) for k in rules.LIEN_HE)})"
_VIP = next(muc for ma, _, muc in don_xl.HANG if ma == 'vip')  # cùng ngưỡng với hạng ở màn Đơn hàng
# Trạng thái hãng ghi trong tệp vận đơn. POS Cake không có chặng "đăng ký chuyển hoàn" nên chỉ bảng này và lời hãng báo mới biết
_VE = "'dang ky chuyen hoan','dang chuyen hoan'"
_VUONG = "'kien van de','giao khong thanh cong','giao that bai','giao loi','phat khong thanh cong'"


def _don(dk, cua='o.customer_id=c.id'):
    return f"EXISTS(SELECT 1 FROM orders o WHERE {cua} AND o.status='Đang giao' AND {dk})"


def _van_don(tt):
    # Hãng đang giao lại (POS Cake báo hoặc sale tự ghi chặng) thì bỏ qua bảng vận đơn: bảng đó không lùi trạng thái
    return f"o.ma_vd<>'' AND {muc_don.case()}<>'giao' AND EXISTS(SELECT 1 FROM van_don v WHERE v.ma_vd=o.ma_vd AND bo_dau(v.tt_goc) IN({tt}))"


_DANG_VE = f"({muc_don.case()}='ve' OR EXISTS(SELECT 1 FROM don_pos WHERE order_id=o.id AND hang_tt='returning') OR {_van_don(_VE)})"
# Đơn có ở POS Cake thì giao vướng hay không là theo POS Cake
_GIAO_VUONG = f"({muc_don.case()}='van_de' OR NOT EXISTS(SELECT 1 FROM don_pos WHERE order_id=o.id) AND {_van_don(_VUONG)}) AND NOT {_DANG_VE}"

khai('cu', 'Khách cũ chăm lại', f'Mua đã hơn {MOI_NHAN} ngày', f'Việc gọi, nhắn khách từng mua, lần nhận hàng gần nhất đã hơn {MOI_NHAN} ngày',
     lambda nay: f"({_LIEN_HE} AND c.so_don_mua>0 AND COALESCE(c.mua_cuoi,'')<'{cong_ngay(nay, -MOI_NHAN)}')", 'ngoc', 'lap')
khai('moi_nhan', 'Khách mới nhận hàng', f'Nhận trong {MOI_NHAN} ngày', f'Khách đã nhận hàng trong {MOI_NHAN} ngày gần đây',
     lambda nay: f"(c.so_don_mua>0 AND c.mua_cuoi>='{cong_ngay(nay, -MOI_NHAN)}')", 'la', 'hop')
khai('vip', 'Khách VIP', ', '.join(f'{n} đơn' if not t else f'{n} đơn từ {t // 1_000_000} triệu' for n, t in _VIP), 'Cùng cách xếp hạng VIP ở màn Đơn hàng: '
     + ' hoặc '.join(f'đã mua từ {n} đơn' if not t else f'từ {n} đơn và tổng tiền từ {t // 1_000_000} triệu' for n, t in _VIP),
     lambda nay: "(c.hang='VIP' OR " + ' OR '.join(f'c.so_don_mua>={n} AND c.tien_mua>={t}' for n, t in _VIP) + ')', 'cam', 'diem')
khai('van_de', 'Khách vấn đề', 'Khiếu nại, giao chưa được', 'Khách có khiếu nại đang xử lý, hoặc đơn đang giao bị hãng báo vướng',
     lambda nay: f'({rules.CO_SU_CO} OR {_don(_GIAO_VUONG)})', 'do', 'canh', som=_don(_GIAO_VUONG, 'o.id=t.order_id'))
khai('ve', 'Khách đăng ký chuyển hoàn', 'Gọi cứu trước khi về kho', 'Đơn đã đăng ký chuyển hoàn hoặc đang trên đường về, chưa về tới kho',
     lambda nay: _don(_DANG_VE), 'tim', 'lui', som=_don(_DANG_VE, 'o.id=t.order_id'))
