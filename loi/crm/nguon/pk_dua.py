"""Đẩy tay: đưa một đơn đang chỉ có trong CRM (lên trước khi bật đẩy, hoặc đã bỏ việc đẩy) vào hàng đợi sang POS Cake.
Gửi, chống trùng, báo lỗi vẫn là việc của pk_day. Đơn này có thể đã được lên tay ở POS Cake, nên luôn tra ở đó trước khi tạo."""
import datetime as dt
import json
import time

from ..core import Loi, rows
from . import kem, pancake as pc, pk_day

CU_NHAT = 30   # ngày: đơn lâu hơn thì không đẩy, tra ở POS Cake không còn chắc
LUI = 86400    # giây: tra cả đơn lên ở POS Cake trước đơn CRM tới một ngày


def _luc(o):
    try:
        return int(dt.datetime.fromisoformat(o['created']).timestamp())
    except (TypeError, ValueError):
        raise Loi('Đơn không rõ ngày lên, không đẩy được')


def vuong(db, o):
    """Vì sao không đẩy được đơn này, '' là đẩy được."""
    r = pk_day.dong(db, o['id'])
    if o['nguon'] == pc.NGUON or pk_day.o_pos(db, o['id']):
        return 'Đơn đã có ở POS Cake'
    if r and r['tt'] != 'xong':
        return 'Đơn đang nằm trong hàng đợi. Bấm Gửi lại nếu lần trước bị lỗi' if r['tt'] == 'loi' else 'Đơn đang được đẩy sang POS Cake'
    if o['cu']:
        return 'Đơn cũ nạp từ tệp, không đẩy sang POS Cake'
    if o['loai'] != 'Bán':
        return 'Đơn đổi hàng, không đẩy sang POS Cake'
    if o['status'] != pc.CHO:
        return f"Đơn đang \"{o['status']}\", chỉ đẩy được đơn còn Chờ giao"
    if o['ma_vd']:
        return f"Đơn đã có mã vận đơn {o['ma_vd']}, đẩy nữa là gửi hai lần"
    if _luc(o) < time.time() - CU_NHAT * 86400:
        return f'Đơn đã lên quá {CU_NHAT} ngày. Khách còn lấy thì lên đơn mới'
    return ''


def dua(db, o, uid):
    """Xếp việc tạo đơn. Gọi trong giao dịch đang mở, lưu xong thì gọi danh_thuc_sau()."""
    vi = vuong(db, o)
    if vi:
        raise Loi(vi)
    dong = pk_day._dong_don(db, o['id'])
    if not dong:
        raise Loi('Đơn chưa có sản phẩm nào')
    pk_day.kiem_dong(db, dong)
    pk_day.xep(db, o['id'], uid, 'tao')
    # xep_luc lùi về trước lúc lên đơn: quá pk_day.LAU nên vòng đẩy tra POS Cake trước, và so với mọi đơn lên ở đó từ lúc này
    pk_day._dat(db, o['id'], xep_luc=_luc(o) - LUI)


def tinh_trang(db, ids, uid=None):
    """[{id, nguon, ma_ngoai, day?, di?}] cho bảng đơn tự đổi. uid: chỉ đơn của khách người này phụ trách."""
    a, dk = [json.dumps(ids)], ''
    if uid is not None:
        a, dk = [*a, uid], ' WHERE c.owner_id=?'
    ds = rows(db.execute(f'SELECT o.id, o.nguon, o.ma_ngoai FROM json_each(?) i JOIN orders o ON o.id=i.value JOIN customers c ON c.id=o.customer_id{dk}', a))
    kem(db, ds)
    return ds
