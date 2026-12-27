"""Trang hướng dẫn /huong-dan/: tệp tĩnh dựng sẵn từ thư mục huong-dan, chỉ người đã đăng nhập xem được.
/huong-dan/man/<mã màn>[.<phần>] mở đúng bài của màn đó, nên nút Hướng dẫn trên màn không cần biết tên bài."""
import json
import os
import re

from . import tep
from .nen import GOC

# Gói đưa lên mang sẵn bản dựng; chạy từ kho mã thì lấy bản vừa dựng bằng huong-dan/dung.py
NOI = next((d for d in (os.path.join(tep.WEB, 'huong-dan'), os.path.join(GOC, 'huong-dan', 'ra', 'trong-crm')) if os.path.isdir(d)), '')
_nho = {}


def lay(ten):
    """(Phan, cách giữ), None nếu không có. Ảnh không giữ trong bộ nhớ."""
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


def bai_cua(khoa):
    """Tên trang của một màn. 'don.len' chưa có bài riêng thì lấy bài của 'don', vẫn chưa có thì về mục lục."""
    f = lay('man.json')
    m = json.loads(f[0].data) if f else {}
    x = m.get(khoa) or m.get(khoa.partition('.')[0])
    return x[0] + '.html' + ('#' + x[1] if x[1] else '') if x else ''
