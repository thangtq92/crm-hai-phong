"""Việc cần quyết lấy từ đề xuất tự động (bc_de_xuat.py), tính riêng cho từng người theo đúng quyền của họ ở dự án này. Trung tâm hỏi để làm báo cáo sáng.

Câu chỉ nói chỗ nào lệch, không nói vì sao: máy chưa đủ số để kết luận nguyên nhân. Không có tên, số điện thoại khách."""
import sys

from . import du_an, quyen
from .core import Ctx, Loi, cong_ngay, doc_int, doc_ngay, rows

TOI_DA = 50        # số người hỏi một lần
SO_NGAY = 30       # xét 30 ngày trọn, đủ đơn để so
DAI = 60           # tên nguồn, sản phẩm dài hơn thì cắt
TREO = {'cho': 'Có đơn lên đã lâu mà chưa gửi', 'giao': 'Có đơn gửi đã lâu mà chưa có kết quả'}


def _nguoi(db, ids):
    """{id: các quyền có liên quan} của những người còn được vào dự án. Người đã khóa thì không có trong kết quả."""
    from .bc_tuy_chinh import LAI, QUYEN
    can, vai, kq = {'xem_het', *QUYEN, *LAI}, {}, {}
    for r in rows(db.execute(f"SELECT id,role FROM users WHERE active=1 AND id IN({','.join('?' * len(ids))})", ids)):
        if r['role'] not in vai:
            vai[r['role']] = quyen.cua(db, r['role'])
        kq[r['id']] = frozenset(vai[r['role']] & can)
    return kq


def _cau(d):
    """(câu, số tiền đó là gì, các nhóm quyền phải có), None nếu mục này không phải việc cần quyết."""
    from .bc_tuy_chinh import CHIEU, LAI, QUYEN
    chieu, dau = d['khoa'][0], d['tieu'].rsplit(': ', 1)[0]
    dau = dau if len(dau) <= DAI else dau[:DAI - 1].rstrip() + '…'
    can = [['xem_het'], list(QUYEN)] + ([[CHIEU[chieu][3]]] if chieu in CHIEU and CHIEU[chieu][3] else [])
    loai = d['loai']
    if loai == 'treo':
        return TREO[d['khoa'][1]], 'đang nằm chờ', can
    if loai == 'huy':
        return f'{dau}: mất đơn nhiều hơn hẳn nơi khác', 'ước tính mất thêm', can
    if loai == 'hoan':
        return f'{dau}: hoàn nhiều hơn hẳn nơi khác', 'ước tính mất thêm', can
    if loai == 'doi' and d['tien'] < 0:
        return f'{dau}: đơn giảm mạnh so với kỳ trước', 'doanh số hụt', can
    if loai == 'lai' and d['muc'] == 'gap':
        return f'{dau}: đang lỗ, chưa tính quảng cáo', 'đang lỗ', can + [list(LAI)]
    if loai == 'chung' and chieu == 'huy':
        return 'Nhiều đơn đã lên rồi mất', d['tien_chu'], can
    if loai == 'chung' and chieu == 'de_so':
        return 'Nhiều khách để lại số mà chưa mua', d['tien_chu'], can
    return None


def _viec(db, q, den):
    from . import bc_de_xuat
    x = Ctx(db, {'id': 0, 'role': '', 'quyen': q}, {}, {'tu': cong_ngay(den, 1 - SO_NGAY), 'den': den}, b'', '')
    kq = bc_de_xuat.tim(x)
    ra = []
    for d in kq['ds']:
        c = _cau(d) if d['muc'] != 'co_hoi' and d['tien'] else None
        if c:
            ra.append({'loai': d['khoa'][0] if d['loai'] == 'chung' else d['loai'], 'treo': d.get('treo') or '', 'cau': c[0], 'chu': c[1], 'can': c[2], 'tien': abs(round(d['tien']))})
    return {'tu': kq['tu'], 'den': kq['den'], 'ds': ra}


def du_lieu(db, b, q):
    """q: ai = các id người, cách nhau dấu phẩy; den = ngày cuối đã trọn; quyen=1: chỉ hỏi quyền, không tính việc.
    Trả {nguoi: {id: {quyen: [...], tu, den, ds: [{loai, treo, cau, chu, tien, can}]}}}. Người phải xem được số cả đội mới có ds."""
    ids = list(dict.fromkeys(doc_int(i, 'Mã người') for i in str(q.get('ai') or '').split(',') if i))
    if not 0 < len(ids) <= TOI_DA:
        raise Loi('Danh sách người chưa đúng')
    if du_an.DV or 'crm.bc_de_xuat' not in sys.modules:  # chỉ dự án có kết nối nơi bán mới có đủ bảng để tính đề xuất
        return {'nguoi': {}}
    from .bc_tuy_chinh import QUYEN
    den, chi_quyen = doc_ngay(q.get('den'), 'Đến ngày') if q.get('quyen') != '1' else '', q.get('quyen') == '1'
    nho, kq = {}, {}
    for i, qu in _nguoi(db, ids).items():
        kq[i] = {'quyen': sorted(qu)}
        if chi_quyen or 'xem_het' not in qu or not qu & set(QUYEN):
            continue
        if qu not in nho:  # nhiều người cùng quyền chỉ tính một lần
            nho[qu] = _viec(db, qu, den)
        kq[i] |= nho[qu]
    return {'nguoi': kq}
