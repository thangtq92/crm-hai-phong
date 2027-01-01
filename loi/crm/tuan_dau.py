"""Kết quả tuần đầu: khách nào còn chưa ai gọi. Ba con số đứng trên lấy thẳng từ Báo cáo (api_ngay_dau.py), danh sách này lấy từ cùng nguồn với báo cáo Khách hàng nên luôn khớp."""
import json

from .bc_chung import Ky
from .bc_khach_hang import dong_khach, khach_moi

_HEN = "EXISTS(SELECT 1 FROM tasks t WHERE t.customer_id=c.id AND t.status='cho' AND t.due>=date('now','localtime'))"


def chua_goi(x):
    """Khách vào trong kỳ mà tới giờ chưa ai gọi, nhắn: đúng những khách làm nên chênh lệch giữa Data mới và Đã gọi, nhắn của Báo cáo.
    Trả {tong, khong_hen, ds}. khong_hen: trong số đó không có lịch hẹn nào từ hôm nay trở đi. ds một trang, khách không có hẹn đứng trước."""
    ids = [c['id'] for c in khach_moi(x.db, Ky(x)) if not c['goi_dau']]
    khong_hen = x.db.execute(f'SELECT COUNT(*) FROM customers c WHERE c.id IN(SELECT value FROM json_each(?)) AND c.dnc=0 AND NOT {_HEN}', (json.dumps(ids),)).fetchone()[0]
    kq = dong_khach(x, ids, f'c.dnc, {_HEN}, c.created DESC')
    hen = dict(x.db.execute("SELECT customer_id, MIN(due) FROM tasks WHERE status='cho' AND customer_id IN(SELECT value FROM json_each(?)) GROUP BY 1",
                            (json.dumps([c['id'] for c in kq['ds']]),)).fetchall())
    return {'tong': kq['tong'], 'khong_hen': khong_hen, 'ds': [{k: c[k] for k in ('id', 'name', 'phone', 'dnc', 'status', 'anh', 'xung_ho', 'owner_name', 'created')} | {'hen': hen.get(c['id'], '')} for c in kq['ds']]}
