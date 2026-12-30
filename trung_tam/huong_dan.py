"""Trang hướng dẫn /huong-dan/: tệp tĩnh dựng sẵn từ thư mục huong-dan, chỉ người đã đăng nhập xem được.
/huong-dan/man/<mã màn>[.<phần>] mở đúng bài của màn đó, nên nút Hướng dẫn trên màn không cần biết tên bài.
Gửi cho người xem thì đi qua cho(): bài, mục lục, ô tìm, ảnh đều cắt theo các bài họ đọc được (huong_dan_quyen.py)."""
import json
import os
import re
from functools import lru_cache

from . import tep
from .nen import GOC

# Gói đưa lên mang sẵn bản dựng; chạy từ kho mã thì lấy bản vừa dựng bằng huong-dan/dung.py
NOI = next((d for d in (os.path.join(tep.WEB, 'huong-dan'), os.path.join(GOC, 'huong-dan', 'ra', 'trong-crm')) if os.path.isdir(d)), '')
_nho = {}


def lay(ten):
    """(Phan, cách giữ), None nếu không có. Bản đủ, chưa cắt theo người: chỉ dùng trong máy chủ. Ảnh không giữ trong bộ nhớ."""
    if not NOI or not re.fullmatch(r'[a-z0-9][a-z0-9-]*\.(html|css|js|json|png|jpg)', ten):
        return None
    d = os.path.join(NOI, ten)
    try:
        s = os.stat(d)
        moc = (s.st_mtime_ns, s.st_size)
        f = _nho.get(ten)
        if not f or f[0] != moc:
            with open(d, 'rb') as t:
                f = moc, tep._phan('/huong-dan/' + ten, t.read(), tep.MIME[os.path.splitext(d)[1]])
            if not ten.endswith(('.jpg', '.png')):
                _nho[ten] = f
    except OSError:
        return None
    return f[1], 'private, max-age=31536000, immutable' if re.search(r'-[0-9a-f]{8}\.(css|js|jpg)$', ten) else tep.HOI_LAI


# ---------- Cắt theo người xem ----------
def _cat(chu, xem):
    """Bỏ các đoạn <!--xem:bài,bài-->...<!--het--> mà người xem không đọc được bài nào trong đó; link còn lại trỏ tới bài không đọc được thì chỉ giữ chữ."""
    ra, mo = [], []
    for x in re.split(r'(<!--xem:[a-z0-9,-]*-->|<!--het-->)', chu):
        if x.startswith('<!--xem:'):
            mo.append(bool(xem & set(x[8:-3].split(','))))
        elif x == '<!--het-->':
            mo.pop()
        elif all(mo):
            ra.append(x)
    return re.sub(r'<a href="([a-z0-9-]+)\.html(?:#[^"]*)?"[^>]*>(.*?)</a>', lambda m: m[0] if m[1] == 'index' or m[1] in xem else m[2], ''.join(ra), flags=re.S)


@lru_cache(128)
def _phan_cat(ten, goc, xem):
    chu = goc.data.decode('utf-8')
    if ten == 'tim.json':
        chu = json.dumps([d for d in json.loads(chu) if d[0] in xem], ensure_ascii=False)
    elif ten == 'man.json':
        chu = json.dumps({k: v for k, v in json.loads(chu).items() if v[0] in xem})
    else:
        chu = _cat(chu, xem)
    return tep.goi.Phan(chu.encode(), tep.MIME[os.path.splitext(ten)[1]])


@lru_cache(4)
def _anh_cua(dau):
    """{tên ảnh: các bài có ảnh đó}."""
    kq = {}
    for t, *_ in dau:
        f = lay(t)  # đang dựng lại thì tệp có thể vừa mất
        for a in re.findall(r'<img src="([a-z0-9-]+\.jpg)"', f[0].data.decode('utf-8') if f else ''):
            kq.setdefault(a, set()).add(t[:-5])
    return kq


def _bai_co_anh(ten):
    with os.scandir(NOI) as f:
        dau = tuple(sorted((e.name, e.stat().st_mtime_ns) for e in f if e.name.endswith('.html')))
    return _anh_cua(dau).get(ten, set())


def cho(ten, u):
    """Như lay(), nhưng chỉ phần người u đọc được. Bài, ảnh ngoài quyền thì None, giống hệt bài không có."""
    from . import huong_dan_quyen
    f = None if ten == 'quyen-bai.json' else lay(ten)
    if not f or ten.endswith(('.css', '.js', '.png')):
        return f
    xem = huong_dan_quyen.thay(u)
    if ten.endswith('.jpg'):
        return f if _bai_co_anh(ten) & xem else None
    if ten.endswith('.html') and ten != 'index.html' and ten[:-5] not in xem:
        return None
    return _phan_cat(ten, f[0], xem), f[1]


def bai_cua(khoa, u=None):
    """Tên trang của một màn. 'don.len' chưa có bài riêng thì lấy bài của 'don', vẫn chưa có hoặc người u không đọc được thì về mục lục."""
    f = lay('man.json')
    m = json.loads(f[0].data) if f else {}
    x = m.get(khoa) or m.get(khoa.partition('.')[0])
    if x and u:
        from . import huong_dan_quyen
        x = x if huong_dan_quyen.duoc(x[0], u) else None
    return x[0] + '.html' + ('#' + x[1] if x[1] else '') if x else ''


def ma_bai(ten):
    """Mã bài của phần đường dẫn sau /huong-dan/, '' nếu là mục lục hoặc không phải bài."""
    ten = bai_cua(ten[4:]).partition('#')[0] if ten.startswith('man/') else ten
    return ten[:-5] if ten.endswith('.html') and ten != 'index.html' else ''
