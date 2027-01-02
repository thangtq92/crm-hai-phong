"""Đọc thêm từ đơn POS Cake: hành trình ở hãng vận chuyển, giờ vào bước hiện tại, số đơn đã nhận và hoàn theo số điện thoại. Chỉ đọc.

Thiếu trường, giờ lạ thì để trống, không bao giờ làm hỏng cả đơn."""
import json
import re
import threading
import time
import unicodedata

from .. import core
from ..core import chuan_sdt, chuoi
from . import pancake as pc

TOI_DA = 15  # dòng hành trình giữ lại mỗi đơn
# partner_status và extend_update[].status của POS Cake; chữ lạ thì không hiện, đã có lời hãng ghi
HANG_TT = {'request_received': 'Hãng đã nhận yêu cầu', 'processed': 'Hãng đã xử lý', 'picked_up': 'Đã lấy hàng', 'on_the_way': 'Đang trung chuyển', 'out_for_delivery': 'Đang đi giao', 'delivered': 'Đã giao',
           'undeliverable': 'Giao chưa được', 'delayed': 'Giao chậm', 'returning': 'Đang hoàn về', 'returned': 'Đã hoàn về', 'canceled': 'Hãng đã hủy'}
DI, HUT = 'out_for_delivery', 'undeliverable'
# extend_update[].status thật là lời của hãng, không phải mã (đo 25/12/2026): Viettel Post ghi tiếng Việt, J&T ghi tiếng Anh. Xét từ trên xuống, khớp đầu tiên thắng
_LOI = [(re.compile(m, re.I), ma) for m, ma in (
    (r'chuyển trả người gửi|returned to the (sender|seller)', 'returned'), (r'chuyển hoàn|duyệt hoàn|being returned|return to', 'returning'),
    (r'phát thành công|has been delivered', 'delivered'), (r'^tồn\b|attempt to deliver .*failed', HUT), (r'đi phát|^phát tiếp|out for delivery', DI),
    (r'nhận từ bưu tá|has been collected', 'picked_up'), (r'bảng kê|chuyển tiếp|sorting center|delivery hub', 'on_the_way'), (r'đi nhận|way to pick up', 'request_received'))]
_DICH = [(re.compile(m, re.I | re.S), v) for m, v in (
    (r'^the seller is preparing.*', 'Shop đang chuẩn bị hàng'), (r'^the shipping carrier is on the way to pick up your package\.?', 'Hãng đang tới lấy hàng.'), (r'driver phone number:', 'Số người lấy hàng:'),
    (r'your package has been collected by our carrier in ', 'Hãng đã lấy hàng ở '), (r'your package has arrived at the sorting center in ', 'Hàng tới kho phân loại '),
    (r'your package has left the sorting center in ', 'Hàng rời kho phân loại '), (r'your package has arrived at the delivery hub in ', 'Hàng tới bưu cục giao '),
    (r'your package is out for delivery\.?', 'Đang đi giao'), (r'your package has been delivered\.?', 'Đã giao.'), (r'recipient:', 'Người nhận:'),
    (r'an attempt to deliver your package failed for the following reason:', 'Giao chưa được:'), (r'customer has rescheduled delivery', 'khách hẹn giao lại'),
    (r'our carrier will try to deliver it again\.?', 'Hãng sẽ giao lại.'))]
_BUU_TA = re.compile(r'(?:bưu tá|nhân viên giao hàng|nhân viên giao|shipper)\s*:\s*([^\d:+]{0,60}?)[\s\-–,(]*(?:(?:sđt|đt|số)\s*:?\s*)?((?:\+?84|0)(?:[ .]?\d){9})(?!\d)', re.I)

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_sdt(sdt TEXT PRIMARY KEY, nhan INTEGER NOT NULL DEFAULT 0, hoan INTEGER NOT NULL DEFAULT 0, canh_bao INTEGER NOT NULL DEFAULT 0, cap_nhat TEXT NOT NULL DEFAULT '',
  gop INTEGER NOT NULL DEFAULT 0);  -- gop=1: POS Cake đếm theo số điện thoại (reports_by_phone); 0: chỉ đếm khách của cửa hàng này
"""


def _gio(s):
    try:
        return pc.gio_vn(s) if s else ''
    except (ValueError, TypeError, OverflowError):
        return ''


def buu_ta(chu, bo=()):
    """'Bưu tá: Tên - 09xxxxxxxx' trong lời hãng ghi -> (tên, số), không có thì ('', ''). bo: số của khách, không phải số bưu tá."""
    for m in _BUU_TA.finditer(unicodedata.normalize('NFC', chu)):
        so = chuan_sdt(m[2])
        if so and so not in bo:
            return m[1].strip(' -–,.('), so
    return '', ''


def _ma(tt):
    """Mã trạng thái của một dòng hành trình, '' nếu không rõ."""
    return tt.lower() if tt.lower() in HANG_TT else next((ma for m, ma in _LOI if m.search(tt)), '')


def _chu(e):
    kq = ''
    for k in ('status', 'note', 'description'):
        x = unicodedata.normalize('NFC', ' '.join(chuoi(e.get(k), 300).split()))
        if k == 'status' and x.lower() in HANG_TT:
            continue
        for m, v in _DICH if x.isascii() or k != 'note' else ():
            x = m.sub(v, x)
        kq = kq if not x or x in kq else x if kq in x else f"{kq.rstrip('.')}. {x}"
    return kq[:300]


DA_LAY = ('picked_up', 'on_the_way', DI, HUT, 'delivered', 'returning', 'returned')


def lay_hang(vc):
    """Giờ hãng ghi dòng đầu tiên khi hàng đã ở trong tay hãng, '' nếu chưa có dòng nào. Nhiều đơn ở POS Cake không qua bước Đã gửi hàng nên lấy giờ này làm ngày đi đơn."""
    ds = vc.get('extend_update') if isinstance(vc.get('extend_update'), list) else []
    return min((g for e in ds if isinstance(e, dict) and _ma(unicodedata.normalize('NFC', chuoi(e.get('status'), 300))) in DA_LAY and (g := _gio(e.get('update_at') or e.get('updated_at')))), default='')


def doc(o, vc):
    """Các cột hành trình của don_pos. o: đơn thô, vc: phần partner."""
    tt = chuoi(vc.get('partner_status'), 40).lower()
    ds = {}
    for e in vc.get('extend_update') if isinstance(vc.get('extend_update'), list) else []:
        if isinstance(e, dict):
            ma = _ma(unicodedata.normalize('NFC', chuoi(e.get('status'), 300)))
            d = (_gio(e.get('update_at') or e.get('updated_at')), _chu(e) or HANG_TT.get(ma, ''), chuoi(e.get('location'), 150), ma)
            if d[1]:
                ds[d] = None  # hãng hay gửi lặp một dòng
    ds = sorted(ds, key=lambda d: d[0], reverse=True)  # hãng trả mới trước hoặc cũ trước tùy nơi; không rõ giờ thì xuống cuối
    hut, di = (next((d for d in ds if d[3] == ma), None) for ma in (HUT, DI))
    lan_hut = hut and hut[0] or _gio(vc.get('first_undeliverable_at'))
    # Đi giao lại: có dòng đi giao sau lần hụt gần nhất; hãng không ghi dòng nào thì tin trạng thái đang báo
    lai = bool(lan_hut) and (tt != HUT or bool(ds) and ds[0][3] == DI) and (di[0] > lan_hut if di else tt == DI and (not ds or ds[0][3] != HUT))
    ten, so = chuoi(vc.get('delivery_name'), 100), pc.sdt_that(vc.get('delivery_tel'))
    if not so:
        khach = {chuan_sdt(o.get('bill_phone_number')), chuan_sdt((o.get('shipping_address') or {}).get('phone_number') if isinstance(o.get('shipping_address'), dict) else '')}
        ten, so = next((b for b in (buu_ta(d[1], khach) for d in ds if d[3] in (DI, HUT, 'delivered')) if b[1]), (ten, ''))  # dòng lấy hàng, chuyển kho ghi người khác
    moi = ds[0] if ds else ('', '', '', '')
    return {'hang_tt': tt or moi[3], 'hang_chu': moi[1], 'hang_noi': moi[2], 'hang_luc': moi[0], 'hanh_trinh': json.dumps(ds[:TOI_DA], ensure_ascii=False), 'buu_ta': ten, 'buu_ta_sdt': so,
            'hut_luc': lan_hut, 'hut_ly_do': hut[1] if hut else '', 'giao_lai': int(lai), 'buoc_luc': _buoc_luc(o)}


def _buoc_luc(o):
    """Lúc đơn vào bước hiện tại."""
    ls = [_gio(h.get('updated_at') or h.get('inserted_at')) for h in o.get('status_history') or [] if isinstance(h, dict) and h.get('status') is not None and pc.so(h['status']) == pc.so(o.get('status'))]
    return _gio(o.get('last_update_status_at')) or max(ls, default='')


def theo_so(o):
    """{số đã chuẩn: [đã nhận, hoàn, cảnh báo]}. Lấy từ reports_by_phone nếu có; khóa API thật không trả phần này (đo 25/12/2026) nên dùng số POS Cake đếm theo khách của đơn, tính trong cửa hàng.
    Cảnh báo khác 0: POS Cake cảnh báo số này, hoặc cửa hàng đã chặn khách."""
    kq, ds = {}, o.get('reports_by_phone')
    for k, v in ds.items() if isinstance(ds, dict) else ():
        sdt = pc.sdt_that(k)
        if sdt and isinstance(v, dict) and ('order_success' in v or 'order_fail' in v):
            cb = v.get('warning')
            moi = [max(pc.so(v.get('order_success')), 0), max(pc.so(v.get('order_fail')), 0), len(cb) if isinstance(cb, (list, dict)) else max(pc.so(cb), 0)]
            kq[sdt] = max(kq.get(sdt, moi), moi, key=lambda x: x[0] + x[1])  # một số viết hai kiểu: không cộng dồn
    c = o.get('customer')
    if isinstance(c, dict) and ('succeed_order_count' in c or 'returned_order_count' in c):
        ds = c.get('phone_numbers')
        for s in (o.get('bill_phone_number'), *(ds[:5] if isinstance(ds, list) else ())):
            sdt = pc.sdt_that(s)
            if sdt and sdt not in kq:
                kq[sdt] = [max(pc.so(c.get('succeed_order_count')), 0), max(pc.so(c.get('returned_order_count')), 0), int(c.get('is_block') is True)]
    return kq


def so_gop(o):
    """Các số có mặt trong reports_by_phone: số nhận, hoàn của chúng do POS Cake đếm theo số điện thoại, không phải theo khách của cửa hàng."""
    ds = o.get('reports_by_phone')
    return [s for s in {pc.sdt_that(k) for k, v in ds.items() if isinstance(v, dict) and ('order_success' in v or 'order_fail' in v)} if s] if isinstance(ds, dict) else []


def ghi_so(db, ds, cap_nhat, gop=()):
    """Lưu số nhận, hoàn theo số điện thoại; bản của đơn cập nhật cũ hơn không đè bản mới, số của riêng cửa hàng không đè số đếm theo số điện thoại trừ khi biết nhiều đơn hơn."""
    for sdt, v in (ds or {}).items():
        db.execute("""INSERT INTO pos_sdt(sdt,nhan,hoan,canh_bao,cap_nhat,gop) VALUES(?,?,?,?,?,?) ON CONFLICT(sdt) DO UPDATE SET nhan=excluded.nhan, hoan=excluded.hoan, canh_bao=excluded.canh_bao, cap_nhat=excluded.cap_nhat, gop=excluded.gop
            WHERE excluded.cap_nhat>=pos_sdt.cap_nhat AND (excluded.gop>=pos_sdt.gop OR excluded.nhan+excluded.hoan>pos_sdt.nhan+pos_sdt.hoan)""", (sdt, *v, cap_nhat, int(sdt in (gop or ()))))


# ---------- Hỏi thẳng một số lúc lên đơn: khách có thể có đơn từ trước ngày CRM bắt đầu lấy ----------
CHO, GIU, NGHI, SO_GIU = 4, 600, 60, 500  # giây chờ; giây giữ kết quả; giây nghỉ sau khi hỏi hỏng; số kết quả giữ
_nho, _cua, _hong = {}, threading.BoundedSemaphore(3), [0.]


def da_hoi(shop, sdt):
    """Kết quả còn dùng được: dict, hoặc {} nếu POS Cake không biết số này, None nếu chưa hỏi."""
    g = _nho.get((shop, sdt))
    return g[1] if g and time.monotonic() - g[0] < GIU else None


def hoi_so(khoa, shop, sdt):
    """Như da_hoi nhưng hỏi POS Cake. Gọi khi không giữ khóa ghi. Hỏi hỏng, đang đông thì None: nơi gọi dùng số đã lưu, không để người lên đơn phải chờ."""
    if time.monotonic() < _hong[0] or not _cua.acquire(timeout=1):
        return None
    try:
        # Tìm bằng 9 số cuối vì POS Cake lưu cả kiểu 0 lẫn +84, rồi chỉ nhận khách có đúng số
        ds = pc.Goi(khoa, CHO).get(f'/shops/{shop}/customers', page_size=20, page_number=1, search=sdt[-9:]).get('data')
        co = [v for v in (theo_so({'customer': c}).get(sdt) for c in (ds if isinstance(ds, list) else ())) if v]
    except pc.LoiPancake:
        _hong[0] = time.monotonic() + NGHI
        return None
    finally:
        _cua.release()
    v = max(co, key=lambda v: v[0] + v[1]) if co else None
    kq = dict(nhan=v[0], hoan=v[1], canh_bao=max(c[2] for c in co)) if v else {}
    if len(_nho) >= SO_GIU:
        _nho.clear()
    _nho[shop, sdt] = time.monotonic(), kq
    return kq


# Điều kiện SQL của đơn đang có chuyện trên đường giao: d = don_pos, o = orders
DK_HUT = "d.tt_goc=2 AND d.loi_giao<>'' AND o.status='Đang giao'"
CUU, LAI = DK_HUT + ' AND d.giao_lai=0', DK_HUT + ' AND d.giao_lai=1'  # hãng đang đi giao lại thì chưa cần gọi khách ngay
VE = "d.tt_goc=4 AND o.status='Đang giao'"
