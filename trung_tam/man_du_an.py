"""Một màn ở một dự án đang bật, đang tắt hay chưa có, và vì sao. Luật đọc từ khai báo thật (du_an.json) và bảng màn với quyền do huong-dan/dung.py tính từ mã.
Bảng so ngang tính năng (ct_tinh_nang.py) và ô Tìm chức năng (tim_chuc_nang.py) cùng dùng, nên hai nơi không nói khác nhau. Luật chọn màn gốc: loi/crm/giao_dien.py, loi/crm/quyen.py; phép kiểm tinh_nang_kiem.py so với chính hai tệp đó."""
import json
import os

from . import du_an, goi_thue, huong_dan_quyen, nen

BAT, TAT, KHONG = 'bat', 'tat', 'khong'
CHUNG = {'bl': 'dự án bán hàng', 'dv': 'dự án dịch vụ'}
CAN_NOI = {'ket-noi', 'pos-kho', 'pos-hoan', 'dong-bo', 'pos-doi-chieu', 'lai-that'}  # chỉ nạp khi dự án khai nối nơi bán
CON = {'mot-san-pham', 'tuan-dau'}  # mở từ màn khác, không có trên menu và không mở thẳng được
# Hai màn tính quyền lúc chạy nên bảng quyền không đọc được: phải có ĐỦ các quyền này
DU_QUYEN = {'dong-bo': {'cd_du_lieu'}, 'pos-doi-chieu': {'xem_het', 'bc_hieu_qua'}}


def bang():
    """{mã màn: {nơi: [quyền]}}, bỏ màn mở từ màn khác. Rỗng khi tài liệu chưa dựng."""
    return {m: noi for m, noi in huong_dan_quyen.bang()['man'].items() if m not in CON}


def loai(khai):
    return 'dv' if khai.get('loai') == 'dich_vu' else 'bl'


def cho_bat(ma):
    """Các tính năng đã viết sẵn cho dự án mà chưa khai hết (du_an/<ma>/tinh_nang.json): {quyền: tên tính năng}."""
    try:
        with open(os.path.join(nen.DU_AN, ma, 'tinh_nang.json'), encoding='utf-8-sig') as f:
            return {q[0]: t['ten'] for t in json.load(f) for _, ds in t['them'].get('quyen', []) for q in ds}
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        return {}


def _chung(man, khai):
    """Màn dùng chung đúng loại dự án: '' là đang bật, không thì vì sao tắt."""
    noi = khai.get('ket_noi') or {}
    if man in (khai.get('tat_man') or ()):
        return 'Thiết lập dự án đang tắt màn này'
    if man in goi_thue.man_du_an_tat():
        return 'Không có trong gói đang dùng'
    if man in CAN_NOI and not noi:
        return 'Dự án chưa khai nối POS Cake'
    if man == 'tin-nhan' and 'chat' not in noi:
        return 'Dự án chưa khai nối hội thoại Pancake'
    if man == 'dong-bo' and (noi.get('pancake') or {}).get('day') is not True:
        return 'Dự án chỉ lấy đơn từ POS Cake về, không đẩy đơn sang'
    if man == 'mkt-quang-cao' and 'api_ads' in (khai.get('api') or ()):
        return 'Dự án dùng các màn quảng cáo viết riêng thay màn này'
    return ''


def trang_thai(man, noi, ma, khai, ten=None):
    """(bat | tat | khong, vì sao). noi: bang()[man]; ten: {mã dự án: tên}, chỉ đưa vào khi người xem được biết tên mọi dự án."""
    if ma in noi:
        if set(noi[ma]) & {q[0] for _, ds in khai.get('quyen') or () for q in ds}:
            return (TAT, 'Thiết lập dự án đang tắt màn này') if man in (khai.get('tat_man') or ()) else (BAT, 'Viết riêng cho dự án này')
        san = cho_bat(ma)
        return TAT, 'Đã viết sẵn cho dự án này, chưa bật' if set(noi[ma]) & set(san) else 'Có mã riêng nhưng dự án chưa khai quyền mở'
    lo = loai(khai)
    if lo in noi:
        vi = _chung(man, khai)
        return (TAT, vi) if vi else (BAT, 'Màn dùng chung của ' + ('mọi dự án' if set(CHUNG) <= set(noi) else CHUNG[lo]))
    chung = [t for k, t in CHUNG.items() if k in noi]
    return KHONG, 'Chỉ làm cho ' + (chung[0] if chung else ', '.join((ten or {}).get(k, 'một dự án khác') for k in noi))


def cac_du_an():
    """[(mã, tên, đang chạy hay không, khai báo)] của các dự án còn thư mục và khai báo đúng, theo thứ tự ở Trung tâm."""
    return [(r['ma'], r['ten'], bool(r['bat']), du_an._khai[r['ma']]) for r in du_an.danh_sach() if r['ma'] in du_an._khai]
