"""Hành vi mua của từng khách: đang ở nhóm nào, vì sao, nên làm gì, mời món gì. Dùng cho dòng gợi ý trong hồ sơ khách và báo cáo Chăm khách (bc_khach_vang.py).

Mỗi khách thuộc đúng một nhóm, xét theo thứ tự trong nhom(). Tính từ đơn hàng tới hôm nay, không cần ai nhập thêm.
Hàng gia dụng bền, ít khi phải mua lại cùng món, nên mốc chăm dựa vào lúc nhận hàng và món hay mua kèm, không dựa vào ngày dùng hết."""
import datetime as dt
from collections import Counter

from .core import hom_nay, nho
from .doanh_so import CHUA_LEN, CON_HIEU_LUC, nhap
from .rules import dang_su_co

HOI_THAM, MOI_THEM, GOI_LAI = 3, 11, 30  # ngày: hỏi thăm từ ngày 3 sau khi nhận, mời thêm từ ngày 11; khách chưa mua thì gọi lại trong 30 ngày
HET_MOI = 45   # quá số ngày này sau khi nhận thì chỉ nhắn chung, không gọi từng người
DA_CHAM = 7    # vừa liên hệ trong số ngày này thì thôi nhắc
IT_KEM = 3     # từ 3 khách mua cả hai món mới gợi ý

# khóa: (tên, việc nên làm, gấp)
NHOM = {
    'can_than': ('Kiểm trước khi gửi', 'Gọi xác nhận lại món, địa chỉ, ngày nhận rồi mới gửi. Đơn trùng thì hủy bớt một đơn.', 1),
    'de_so': ('Để lại số, chưa mua', 'Gọi ngay, càng sớm càng dễ chốt. Chưa nghe máy thì nhắn Zalo rồi gọi lại khung giờ khác.', 1),
    'huy': ('Hủy hoặc hoàn, chưa mua lại', 'Hỏi vì sao không lấy và ghi lại. Vướng giá hoặc phí giao thì mời mua theo bộ.', 0),
    'hoi_tham': ('Vừa nhận hàng', 'Hỏi hàng có ổn không, xin ảnh hoặc đánh giá, rồi mới mời món kèm.', 0),
    'moi_them': ('Nên mời mua thêm', 'Gọi mời món hay mua kèm, khách mua nhiều gọi trước.', 0),
    'lau': ('Đã lâu chưa mua', 'Nhắn chung một tin giới thiệu món mới. Không cần gọi từng người.', 0),
}
SU_CO = ('Xử lý sự cố trước', 'Hỏi thăm và xử lý xong sự cố của khách, chưa mời mua, chưa chốt đơn.', 1)
DANG = ('Đang có đơn', 'Chưa cần làm gì thêm.', 0)
BUOI = ('ban đêm', 'buổi sáng', 'buổi trưa', 'buổi chiều', 'buổi tối')

COT = f"o.id, o.customer_id kh, o.status tt, o.loai='Bán' ban, o.created, o.delivered, o.closed_at, o.total, {CHUA_LEN} de_so, o.{CON_HIEU_LUC} AND NOT {nhap()} con"


def _ngay(s):
    return dt.date.fromisoformat(s[:10])


def buoi(gio):
    return 0 if gio >= 23 or gio < 6 else 1 if gio < 11 else 2 if gio < 14 else 3 if gio < 18 else 4


def goc(don):
    """Phần không phụ thuộc hôm nay của nhom(): (loại, ngày mốc). loại: '' chưa có đơn, can_than, dang, nhan, de_so, huy. don: các đơn của một khách, cũ trước."""
    don = [d for d in don if d['ban']]
    if not don:
        return '', ''
    cho = [d for d in don if d['tt'] == 'Chờ giao' and not d['de_so']]
    huy, hoan = sum(d['tt'] == 'Hủy đơn' and not d['de_so'] for d in don), sum(d['tt'] == 'Hoàn hàng' for d in don)
    if cho:
        return 'can_than' if len(cho) > 1 or hoan or huy > 1 else 'dang', cho[-1]['created'][:10]
    if any(d['tt'] == 'Đang giao' for d in don):
        return 'dang', ''
    nhan = [d for d in don if d['tt'] == 'Giao thành công']
    if nhan:
        return 'nhan', max(d['delivered'] or d['closed_at'] or d['created'] for d in nhan)[:10]
    return 'de_so' if all(d['de_so'] for d in don) else 'huy', don[-1]['created'][:10]


def xep(loai, moc, nay=None):
    """(khóa nhóm, số ngày) của một khách từ goc() tính tới hôm nay."""
    n = (_ngay(nay or hom_nay()) - _ngay(moc)).days if moc else 0
    if loai == 'nhan':
        return 'dang' if n < HOI_THAM else 'hoi_tham' if n < MOI_THEM else 'moi_them' if n <= HET_MOI else 'lau', n
    return 'lau' if loai in ('de_so', 'huy') and n > GOI_LAI else loai, n


def nhom(don, nay=None):
    """don: các đơn bán của một khách, cũ trước. Trả (khóa nhóm hoặc 'dang' hoặc '', [lý do], số ngày)."""
    loai, moc = goc(don)
    k, n = xep(loai, moc, nay)
    don = [d for d in don if d['ban']]
    if loai in ('', 'dang'):
        return k, [], n
    if loai == 'can_than':
        cho = sum(d['tt'] == 'Chờ giao' and not d['de_so'] for d in don)
        huy, hoan = sum(d['tt'] == 'Hủy đơn' and not d['de_so'] for d in don), sum(d['tt'] == 'Hoàn hàng' for d in don)
        return k, [v for v in (cho > 1 and f'Đang có {cho} đơn chờ gửi, có thể đặt trùng', hoan and f'Từng hoàn {hoan} đơn', huy > 1 and f'Từng hủy {huy} đơn') if v], n
    if loai == 'nhan':
        lan = sum(d['tt'] == 'Giao thành công' for d in don)
        return k, [f'Nhận hàng {n} ngày trước' if n > 0 else 'Nhận hàng hôm nay'] + ([f'Khách quen, đã mua {lan} lần'] if lan > 1 else []), n
    khi = 'hôm nay' if n <= 0 else f'{n} ngày trước'
    if loai == 'de_so':
        return k, [f'Để lại số {khi}' + (f', đã {len(don)} lần' if len(don) > 1 else '')], n
    return k, [('Hoàn hàng' if don[-1]['tt'] == 'Hoàn hàng' else 'Hủy đơn') + f', đặt {khi}'], n


def mon_kem(db, ma, bo=(), lay=2):
    """[[mã, tên, số khách]] món mà khách mua các mã này cũng mua, cùng đơn hoặc đơn khác. Bỏ món đã mua và món ngừng bán."""
    ma = sorted({m for m in ma if m})
    if not ma:
        return []
    cho, bo = ','.join('?' * len(ma)), {*ma, *bo}
    # Câu này đọc đơn của mọi khách từng mua các mã đó. Khách mua cùng bộ mã thì ra cùng kết quả nên nhớ lại, đơn hay món đổi thì tự tính lại
    ds = nho(db, 'mon_kem', tuple(ma), lambda: db.execute(f"""SELECT d.ma, s.ten, COUNT(DISTINCT o.customer_id) n FROM orders o JOIN don_dong d ON d.order_id=o.id JOIN san_pham s ON s.ma=d.ma AND s.dang_ban=1
        WHERE o.loai='Bán' AND o.{CON_HIEU_LUC} AND o.customer_id IN(SELECT p.customer_id FROM don_dong e JOIN orders p ON p.id=e.order_id
          WHERE e.ma IN({cho}) AND p.loai='Bán' AND p.{CON_HIEU_LUC}) GROUP BY 1 ORDER BY n DESC, d.ma""", ma).fetchall(), 64)
    return [[r[0], r[1] or r[0], r[2]] for r in ds if r[0] not in bo and r[2] >= IT_KEM][:lay]


def cua_khach(db, c):
    """Dòng gợi ý trong hồ sơ. None: khách chưa có đơn nào, hoặc đã từ chối liên hệ. Đang có sự cố mở thì chỉ nhắc xử lý sự cố (nhóm su_co), không mời mua."""
    if not c['dnc'] and dang_su_co(db, c['id']):
        ten, lam, gap = SU_CO
        return dict(nhom='su_co', ten=ten, lam=lam, gap=gap, vi=[], quen=[], moi=[])
    don = [dict(r) for r in db.execute(f'SELECT {COT} FROM orders o WHERE o.customer_id=? ORDER BY o.created, o.id', (c['id'],))]
    k, vi, _ = nhom(don)
    if not k or c['dnc']:
        return None
    ten, lam, gap = NHOM.get(k, DANG)
    don = [d for d in don if d['ban']]
    dem = Counter('mua' if d['tt'] == 'Giao thành công' else 'để lại số' if d['de_so'] else 'hủy' if d['tt'] == 'Hủy đơn' else 'hoàn' if d['tt'] == 'Hoàn hàng' else 'đang đi' for d in don)
    quen = [f"Đã đặt {len(don)} lần: " + ', '.join(f'{t} {dem[t]}' for t in ('mua', 'đang đi', 'hủy', 'hoàn', 'để lại số') if dem[t])] if len(don) > 1 else []
    b, n = Counter(buoi(int(d['created'][11:13] or 0)) for d in don).most_common(1)[0]
    if n > 1 and n / len(don) >= .6:
        quen.append(f'Hay đặt {BUOI[b]}, nên gọi giờ đó')
    mua = [r[0] for r in db.execute(f"SELECT DISTINCT d.ma FROM don_dong d JOIN orders o ON o.id=d.order_id WHERE o.customer_id=? AND o.loai='Bán' AND o.{CON_HIEU_LUC}", (c['id'],))]
    return dict(nhom=k, ten=ten, lam=lam, gap=gap, vi=vi, quen=quen, moi=mon_kem(db, mua) if k in ('hoi_tham', 'moi_them', 'lau', 'can_than', 'dang') else [])
