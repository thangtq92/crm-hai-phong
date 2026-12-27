"""Phần chung của các phép kiểm về đơn (tien.py, tien_don.py, pos_kho.py). Không khai phép nào ở đây.

Người phụ trách của một dòng là người đang giữ khách (customers.owner_id), cùng cách lọc với màn Đơn hàng: ai mở được đơn thì thấy dòng đó."""
import datetime as dt

from ..core import hom_nay, rows
from . import TOI_DA


def lay(db, dk, a=(), cot='', noi='', xep='o.total DESC, o.id DESC'):
    """Các đơn khớp dk. noi: JOIN thêm (o = orders, c = customers đã có sẵn). cot: cột thêm, có dấu phẩy ở đầu."""
    return rows(db.execute(f'SELECT o.id, o.total, o.status, o.created, c.owner_id chu{cot} FROM orders o JOIN customers c ON c.id=o.customer_id {noi} WHERE {dk} ORDER BY {xep}', a))


def dong(r, ct, tien=None, **them):
    """Một dòng kết quả cho đơn r."""
    return dict(khoa=f"don:{r['id']}", ten=f"Đơn #{r['id']}", ct=ct, tien=r['total'] if tien is None else tien, chu=r['chu'], duong=f"#don?q={r['id']}", **them)


def gon(ds):
    """Quá giới hạn thì cắt bớt dòng nhưng giữ đúng tổng số, tổng tiền."""
    return ds if len(ds) <= TOI_DA else (ds[:TOI_DA], len(ds), sum(d.get('tien') or 0 for d in ds))


def so_ngay(luc):
    """Từ mốc luc tới hôm nay là mấy ngày."""
    return (dt.date.fromisoformat(hom_nay()) - dt.date.fromisoformat(luc[:10])).days
