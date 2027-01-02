"""Bảng so ngang: hàng là tính năng, cột là dự án, mỗi ô đang bật, đang tắt hay chưa có kèm lý do (cách xem So dự án của thẻ Cấu trúc mã, YC-174).
Không có bảng nhập tay. Màn lấy từ bảng màn của phần mềm, trạng thái tính từ du_an.json đang dùng (man_du_an.py)."""
import os

from . import ct_vet, goi_thue, man_du_an as M, man_hinh, nen
from .nen import Loi, route, so_nguyen

TOI_DA = 200
# Phần không có màn riêng, khai ở ket_noi: mã, tên, mô tả, có bật không, vì sao tắt
NOI = (('noi-pos', 'Lấy đơn, hàng từ POS Cake', 'Đơn và hàng ở POS Cake tự về CRM.', lambda k: 'pancake' in k, 'Dự án chưa khai nối POS Cake'),
       ('noi-day', 'Đẩy đơn sang POS Cake', 'Đơn lên ở CRM được gửi sang POS Cake.', lambda k: (k.get('pancake') or {}).get('day') is True, 'Dự án chưa cho phép đẩy đơn'),
       ('noi-chat', 'Đọc hội thoại Pancake', 'Tin nhắn khách từ các Page về CRM.', lambda k: 'chat' in k, 'Dự án chưa khai nối hội thoại'),
       ('noi-cho', 'Đếm riêng đơn chờ xác nhận', 'Đơn ở bước Mới, Chờ xác nhận chưa cộng doanh số.', lambda k: (k.get('pancake') or {}).get('cho_rieng') is True, 'Đơn chờ xác nhận đang cộng chung doanh số'),
       ('noi-ads', 'Chỉ tính đơn quảng cáo khi có ID quảng cáo', 'Đơn không có ID thì kênh là Zalo hoặc tự nhiên.', lambda k: (k.get('pancake') or {}).get('ads_can_id') is True, 'Kênh quảng cáo đang xét theo cách chung'))


def _nhom_menu():
    """[(tên nhóm, [mã màn])] theo đúng thứ tự menu của dự án."""
    with open(os.path.join(nen.LOI, 'web', 'js', 'khoi-dong.js'), encoding='utf-8') as f:
        return ct_vet.chuoi_js(f.read(), 'NHOM_MAN')


def _o_noi(bat, vi, khai):
    if M.loai(khai) == 'dv':
        return [M.KHONG, 'Chỉ làm cho dự án bán hàng']
    return [M.BAT, 'Khai trong thiết lập dự án'] if bat(khai.get('ket_noi') or {}) else [M.TAT, vi]


def dung():
    """-> (các dự án, [dòng]). Dòng: {ma, ten, mo, nhom, o: [[trạng thái, vì sao] theo thứ tự dự án]}."""
    bang, da = M.bang(), M.cac_du_an()
    ten, nhom, ds = {ma: t for ma, t, _, _ in da}, [(t, list(m)) for t, m in _nhom_menu()], []
    co = {m for _, x in nhom for m in x}
    nhom.append(('Khác', [m for m, noi in bang.items() if m not in co and set(noi) - {'tt'}]))
    for t, cac in nhom:
        for m in cac:
            noi = {k: v for k, v in bang.get(m, {}).items() if k != 'tt'}
            if noi and (set(noi) & {*M.CHUNG, *ten}):
                ds.append({'ma': m, 'ten': man_hinh.MAN[m][0] if m in man_hinh.MAN else m, 'mo': man_hinh.MAN[m][1] if m in man_hinh.MAN else '', 'nhom': t, 'o': [list(M.trang_thai(m, noi, ma, khai, ten)) for ma, _, _, khai in da]})
    ds += [{'ma': k, 'ten': t, 'mo': mo, 'nhom': 'Nối với nơi khác', 'o': [_o_noi(bat, vi, khai) for _, _, _, khai in da]} for k, t, mo, bat, vi in NOI]
    return [{'ma': ma, 'ten': t, 'loai': M.loai(khai), 'chay': bat} | {k: sum(r['o'][i][0] == k for r in ds) for k in (M.BAT, M.TAT, M.KHONG)} for i, (ma, t, bat, khai) in enumerate(da)], ds


@route('GET', '/tt/api/cau-truc/tinh-nang', vai=('chu',))
def xem(x):
    """?trang&moi (tối đa 200) -> {du_an: [{ma, ten, loai: bl|dv, chay: dự án có đang chạy, bat, tat, khong: số tính năng}], ds: [{ma, ten, mo, nhom, o}], tong, trang, moi}"""
    if goi_thue.LA_KHACH:
        raise Loi('Không có phần này', 404)
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or TOI_DA, 'Số dòng')
    if moi > TOI_DA:
        raise Loi(f'Mỗi trang tối đa {TOI_DA} dòng')
    da, ds = dung()
    if not M.bang():
        raise Loi('Bản này chưa kèm bảng màn của phần mềm nên chưa so được', 409)
    return {'du_an': da, 'ds': ds[(trang - 1) * moi:trang * moi], 'tong': len(ds), 'trang': trang, 'moi': moi}
