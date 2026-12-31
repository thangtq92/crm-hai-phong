"""Bản đồ 5D (thẻ của Phòng Công nghệ, #phong-lap-trinh?the=ban-do): dữ liệu của cả hệ thống đi từ đâu tới đâu, agent nào đang làm gì. Số ở pl_ban_do_so.py, chữ ở pl_ban_do_khai.py.

Chỉ đọc. Có người mở màn thì luồng nền lấy lại số GIU giây một lần, không ai mở thì đứng yên."""
import hashlib
import json
import logging
import threading
import time

from . import nen, pl_ban_do_so as B
from .nen import bay_gio, route
from .pl_ban_do_khai import LUONG
from .pl_dau_vao import _quyen
from .phan_luong import gop

GIU, CU = 15, 90  # giây: số cũ hơn GIU thì lấy lại ở luồng nền; cũ hơn CU thì người mở màn chờ lấy số mới
_nho, _khoa = {'luc': 0.0, 'kq': None, 'dang': False, 'thu': 0.0}, threading.Lock()


def luong_mau(d):
    """Sáu luồng mẫu, thay chỗ trống bằng dự án thật. Bước nào chưa có đường thật thì co=False, màn ghi rõ là chưa nối. Luồng thiếu hẳn một nơi thì bỏ."""
    nut, day = {n['id'] for n in d['nut']}, {r['id']: r for r in d['day']}
    ban = [n['id'] for n in d['nut'] if n['viec'] == 'Dự án bán hàng']
    da = {'nha': next((r['tu'] for r in d['day'] if r['den'] == 'ph:mkt'), ''), 'ban': next((r['den'] for r in d['day'] if r['cho'] == 'Khách từ landing'), ban[0] if ban else '')}
    for r in d['day']:
        if r['tu'].startswith('he:') and r['den'].startswith('da:'):
            da.setdefault(r['tu'][3:], r['den'])
    for n in d['nut']:  # chưa nơi nào nối thì vẫn chỉ được đường sẽ đi, ghi là chưa nối
        if n.get('o'):
            da.setdefault(n['id'][3:], n['o'][0])
    ra = []
    for ma, ten, ta, buoc in LUONG:
        b = [(*(da.get(x[3:], '') if x.startswith('da:') else x for x in s[:2]), s[2]) for s in buoc]
        b = [{'tu': t, 'den': n, 'chu': c, 'co': f'{t}>{n}' in day, 'day': f'{t}>{n}' if f'{t}>{n}' in day else ''} for t, n, c in b if t in nut and n in nut]
        if len(b) >= 2:
            ra.append({'ma': ma, 'ten': ten, 'ta': ta, 'buoc': b, 'thieu': len(buoc) - len(b)})
    return ra


def _tinh():
    d = B.gom()
    d['luong'] = luong_mau(d)
    d['dau'] = hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    _nho.update(kq=d | {'luc': bay_gio()}, luc=time.monotonic())
    return _nho['kq']


def _nen_lay():
    try:
        gop('ban-do-5d', _tinh)
    except Exception:
        logging.exception('Chưa lấy được số cho Bản đồ 5D')
        _nho['thu'] = time.monotonic() + GIU / 2  # chờ thêm rồi mới thử lại. Không đụng luc: số cũ quá CU giây thì màn phải báo mất số, không giả là mới
    finally:
        _nho['dang'] = False
        nen.nha()


def lay():
    tuoi = time.monotonic() - _nho['luc']
    if not _nho['kq'] or tuoi > CU:
        return gop('ban-do-5d', _tinh)
    if tuoi > GIU and time.monotonic() > _nho['thu']:
        with _khoa:
            chay, _nho['dang'] = not _nho['dang'], True
        if chay:
            threading.Thread(target=_nen_lay, daemon=True, name='ban-do-5d').start()
    return _nho['kq']


@route('GET', '/tt/api/phong-lap-trinh/ban-do', vai=('chu',))
def xem(x):
    """-> {luc, dau, nut, day, phong, luong, vuong, chua}, xem DOC.md."""
    _quyen(x)
    return lay()


@route('GET', '/tt/api/phong-lap-trinh/ban-do/nhip', vai=('chu',))
def nhip(x):
    """-> {dau}. Màn hỏi 3 giây một lần."""
    _quyen(x)
    return {'dau': lay()['dau']}
