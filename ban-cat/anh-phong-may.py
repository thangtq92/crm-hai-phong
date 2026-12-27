"""Lọc hạt kết quả của ve-phong-may.js rồi ghi ảnh cho sa bàn Sức khỏe hệ thống.
python -X utf8 ban-cat/anh-phong-may.py <thư mục của bước trước> <ngang|doc> [xem]
Ra ban-cat/phong-may/pm-<kiểu>.jpg (nền), pm-<kiểu>-1..n.jpg (mỗi kênh màu là đèn của một nút), web/js/pm-<kiểu>.js (tọa độ).
Giá trị lưu = căn bậc hai (sáng / MAX). Xong thì chạy ghep-phong-may.py để ra hình cho trang. Thêm chữ xem: chỉ ghép thử ra xem.jpg."""
import json
import os
import sys

import numpy as np
from PIL import Image

vao, kieu, xem = sys.argv[1], sys.argv[2], len(sys.argv) > 3
so = json.load(open(os.path.join(vao, 'moc.json'), encoding='utf-8'))
W, H, K = so.pop('W'), so.pop('H'), so.pop('KENH')
a = np.fromfile(os.path.join(vao, 'tho.raw'), np.float32).reshape(H, W, K)
mau, huong, xa = a[..., 17:20], a[..., 20:23], a[..., 23:24]
MAX, MAX_LOP = 4.0, 1.0


def roll(x, dy, dx):
    return np.roll(x, (dy, dx), (0, 1))


def loc(x, vong, s):
    """Lọc giữ cạnh theo màu vật, hướng mặt, độ xa: chỉ trộn các điểm cùng một mặt."""
    for i in range(vong):
        b = 1 << i
        la = np.sqrt(np.maximum(x, 0) + 1e-4)
        tong, tr = x.copy(), np.ones_like(xa)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            dy, dx = dy * b, dx * b
            e = ((roll(mau, dy, dx) - mau) ** 2).sum(2, keepdims=True) * 900 + ((roll(huong, dy, dx) - huong) ** 2).sum(2, keepdims=True) * 14
            e += (np.abs(roll(xa, dy, dx) - xa) / (xa + 1e-3) / .012 / b) ** 2 * .5 + ((roll(la, dy, dx) - la) ** 2).mean(2, keepdims=True) / (s / (1 + i * .6)) ** 2
            w = np.exp(-e) * (.7 if dy and dx else 1)
            tong += roll(x, dy, dx) * w
            tr += w
        x = tong / tr
    return x


def bo_dom(x):
    """Hạt sáng lẻ loi: kéo về mức sáng thứ ba của các điểm quanh nó."""
    q = np.stack([roll(x, i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j])
    return np.minimum(x, np.partition(q, 5, 0)[5] * 1.3 + .004)


def nhoe(x, r):
    k = np.exp(-np.linspace(-2.2, 2.2, 2 * r + 1) ** 2)
    k /= k.sum()
    for t in (0, 1):
        x = np.apply_along_axis(np.convolve, t, x, k, 'same') if r < 4 else _nhanh(x, k, t)
    return x


def _nhanh(x, k, t):
    n = x.shape[t] + len(k)
    f = np.fft.irfft(np.fft.rfft(x, n, t) * np.fft.rfft(k, n).reshape([-1 if i == t else 1 for i in range(x.ndim)]), n, t)
    return np.take(f, range(len(k) // 2, len(k) // 2 + x.shape[t]), t).astype(np.float32)


nen = loc(bo_dom(a[..., :3]), 4, .16)
nl = len(so['nhom'])
lop = np.concatenate([loc(bo_dom(a[..., 3 + i:6 + i]), 4, .12) for i in range(0, nl, 3)], 2)[..., :nl]
sang = nhoe(np.maximum(lop - .35, 0), max(4, W // 110)) * .55 + nhoe(np.maximum(lop - .35, 0), W // 30) * .35  # quầng quanh vệt đèn
lop = lop + sang
mn = a[..., 16:17]


def ghi(x, ten, rong, q, m):
    y = (np.sqrt(np.clip(x / m, 0, 1)) * 255 + .5).astype(np.uint8)
    i = Image.fromarray(y)
    i.resize((rong, round(rong * H / W)), Image.LANCZOS).save(ten, quality=q, optimize=True, progressive=True, subsampling=0)
    return os.path.getsize(ten)


if xem:
    m = {'k1': (.25, .75, 1), 'k3': (.25, .75, 1), 'k5': (1, .22, .16), 'may': (1, .6, .16), 'man': (.35, .7, 1)}
    x = nen * 1.0
    for i, k in enumerate(so['nhom']):
        x = x + lop[..., i:i + 1] * np.array(m.get(k, (.2, .7, 1)) if k[0] != 'k' or k in m or k == 'kho' else (0, 0, 0)) * 2.2
    x = x * .95
    x = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14)
    Image.fromarray((np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(os.path.join(vao, 'xem.jpg'), quality=92)
else:
    goc = os.path.dirname(os.path.abspath(__file__))
    ra = os.path.join(goc, 'phong-may', f'pm-{kieu}')
    print('nền', ghi(nen, ra + '.jpg', W, 88, MAX))
    lop = np.concatenate([lop, mn], 2)
    while lop.shape[2] % 3:
        lop = np.concatenate([lop, np.zeros_like(mn)], 2)
    for i in range(0, lop.shape[2], 3):
        print('lớp', i // 3 + 1, ghi(lop[..., i:i + 3], f'{ra}-{i // 3 + 1}.jpg', round(W * .75), 82, MAX_LOP))
    so['lop'] = lop.shape[2] // 3
    js = os.path.join(goc, '..', 'trung_tam', 'web', 'js', f'pm-{kieu}.js')
    with open(js, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f"/* Tọa độ trong ảnh phòng máy, do ban-cat/anh-phong-may.py ghi ra, không sửa tay */\n(window.PhongMay ||= {{}}).{kieu} = {json.dumps(so, separators=(',', ':'))};\n")
    print('tọa độ', os.path.getsize(js))
