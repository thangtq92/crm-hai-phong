"""Nhớ các màn nặng mọi người hay mở, để nút Tăng tốc tính sẵn được cả khi máy chủ vừa mở lại hoặc sáng sớm chưa ai vào.

Chỉ ghi đường dẫn, mã người, bộ lọc dạng ngày và chữ mã; có chữ người dùng gõ (tên, số điện thoại) thì bỏ cả lượt. Ngày ghi theo khoảng cách tới hôm nay để hôm sau vẫn đúng kỳ."""
import datetime as dt
import json
import os
import re
import threading
import time

from . import core

TOI_DA, GHI = 200, 600  # số màn nhớ; giây giữa hai lần ghi tệp
_AN_TOAN = re.compile(r'[a-z_]{0,20}|\d{1,3}|\d{4}-\d\d-\d\d')
_khoa, _dem, _luc = threading.Lock(), None, 0.0


def _tep():
    return os.path.join(os.path.dirname(os.path.abspath(core.DB_PATH)), 'man-hay.json')


def _doc():
    global _dem
    if _dem is None:
        try:
            with open(_tep(), encoding='utf-8') as f:
                _dem = {k: n for k, n in json.load(f).items() if isinstance(n, int)}
        except (OSError, ValueError, AttributeError):
            _dem = {}
    return _dem


def _gon(v, nay):
    """Ngày -> 'm0' (mùng 1 tháng này) hoặc 'n-6' (6 ngày trước). Chữ mã giữ nguyên."""
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', v):
        return '=' + v
    if v == nay[:8] + '01' and v != nay:
        return 'm0'
    return f'n{(dt.date.fromisoformat(v) - dt.date.fromisoformat(nay)).days}'


def _mo(v, nay):
    return v[1:] if v[0] == '=' else nay[:8] + '01' if v == 'm0' else core.cong_ngay(nay, int(v[1:]))


def dem(duong, uid, q):
    """Gọi mỗi lần có người mở một màn nặng. Rất nhẹ; vài phút mới ghi tệp một lần."""
    global _dem, _luc
    if not all(_AN_TOAN.fullmatch(str(v)) for v in q.values()):
        return
    try:
        k = json.dumps([duong, uid, sorted((a, _gon(str(v), core.hom_nay())) for a, v in q.items())])
    except ValueError:
        return
    with _khoa:
        d = _doc()
        d[k] = d.get(k, 0) + 1
        if time.monotonic() - _luc < GHI and _luc:
            return
        _luc = time.monotonic()
        if len(d) > TOI_DA or max(d.values()) > 500:  # lâu dần giảm nửa, để màn mới hay dùng còn lên được
            d = _dem = {a: n // 2 for a, n in sorted(d.items(), key=lambda i: -i[1])[:TOI_DA] if n > 1}
        chu = json.dumps(d)
    try:
        with open(_tep() + '.tam', 'w', encoding='utf-8') as f:
            f.write(chu)
        os.replace(_tep() + '.tam', _tep())
    except OSError:
        pass  # ổ đĩa bận: lượt sau ghi


def hay_mo():
    """[(đường, mã người, bộ lọc)] xếp từ hay mở nhất, ngày đã đổi theo hôm nay."""
    nay, kq = core.hom_nay(), []
    with _khoa:
        ds = sorted(_doc().items(), key=lambda i: -i[1])
    for k, _ in ds:
        try:
            duong, uid, loc = json.loads(k)
            kq.append((duong, uid, {a: _mo(v, nay) for a, v in loc}))
        except (ValueError, TypeError, IndexError, OverflowError):
            pass
    return kq
