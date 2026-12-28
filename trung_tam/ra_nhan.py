"""Nhãn cho phép lần dữ liệu trong ra_sql.py.

Giá trị mang nhãn: 'c' = chính nó từ yêu cầu, 't' = dict có giá trị từ yêu cầu nhưng tên cột do mã đặt, 'u' = dict chứa các dict như thế. Bộ (a, b) giữ nhãn từng phần, vì hàm lọc hay trả (điều kiện, tham số)."""
import ast

SACH = frozenset()
BAN = frozenset('ct')


class DS(tuple):
    """Danh sách gồm các bộ cùng cỡ, như [('ngay>=?', tu), ...]: giữ nhãn theo từng vị trí."""


def trong(v):
    """Nhãn của dict có một giá trị mang nhãn v."""
    return frozenset('t') if 'c' in phang(v) else frozenset('u') if phang(v) else SACH


def doc(v):
    """Nhãn của một giá trị lấy ra từ dict mang nhãn v."""
    return BAN if phang(v) & BAN else frozenset('t') if phang(v) else SACH


def phang(v):
    return frozenset().union(*map(phang, v)) if isinstance(v, tuple) else v


def gop(a, b):
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
        return (DS if isinstance(a, DS) and isinstance(b, DS) else tuple)(map(gop, a, b))
    return a if a == b else phang(a) | phang(b)


def la_zip(d, it):
    """for a, b in zip(x, y): số biến bằng số danh sách, không có dấu * thì biết chắc biến nào lấy từ đâu."""
    return isinstance(it, ast.Call) and getattr(it.func, 'id', '') == 'zip' and isinstance(d, ast.Tuple) and len(d.elts) == len(it.args) and not any(isinstance(a, ast.Starred) for a in it.args)
