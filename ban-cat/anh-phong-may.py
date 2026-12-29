"""Lọc hạt kết quả của ve-phong-may.js rồi ghi hình cho Sức khỏe hệ thống và Phòng Claude.
python -X utf8 ban-cat/anh-phong-may.py <thư mục của bước trước> <ngang|doc> [xem | <mã bối cảnh>]
Bối cảnh gốc: web/img/phong-<kiểu>.webp, ba tệp đèn -tot, -canh, -nguy (miếng đèn của từng nút xếp chung một ảnh) và web/js/pm-<kiểu>.js (tọa độ).
Bối cảnh khác: chỉ web/img/phong-<kiểu>-<mã>.webp, kiểu ngang thêm hình nhỏ phong-<mã>-nho.webp cho bảng chọn. Tọa độ và đèn dùng chung vì vật đứng đúng một chỗ.
Thêm chữ xem: chỉ ghép thử ra xem.jpg."""
import json
import os
import sys

import numpy as np
from PIL import Image

vao, kieu, canh = sys.argv[1], sys.argv[2], (sys.argv[3:] or ['goc'])[0]
xem = canh == 'xem'
so = json.load(open(os.path.join(vao, 'moc.json'), encoding='utf-8'))
W, H, K = so.pop('W'), so.pop('H'), so.pop('KENH')
a = np.fromfile(os.path.join(vao, 'tho.raw'), np.float32).reshape(H, W, K)
mau, huong, xa = a[..., 17:20], a[..., 20:23], a[..., 23:24]
MAU = {'tot': (.25, .75, 1), 'canh': (1, .6, .16), 'nguy': (1, .22, .16)}
MAU_RIENG = {'api': (.14, .95, .55), 'sao': (.14, .95, .55), 'ai': (.62, .5, 1)}  # lúc đang tốt: tủ mạng và két màu xanh lá, Phòng AI màu tím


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
a[..., 16:17], mn = a[..., 24:25].copy(), a[..., 16:17].copy()  # đèn Phòng AI về ngay sau 13 lớp kia, mặt nạ màn hình để riêng
lop = np.concatenate([loc(bo_dom(a[..., 3 + i:6 + i]), 4, .12) for i in range(0, nl, 3)], 2)[..., :nl]
sang = nhoe(np.maximum(lop - .35, 0), max(4, W // 110)) * .55 + nhoe(np.maximum(lop - .35, 0), W // 30) * .35  # quầng quanh vệt đèn
lop = lop + sang


def ra_mau(x):
    """Ánh sáng thật ra màu trên màn: chỗ quá sáng thì dịu lại thay vì cháy trắng."""
    x = x * .95
    x = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14)
    return (np.clip(x, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)


def ghi(y, ten, q):
    ten = os.path.join(goc, 'img', ten)
    Image.fromarray(y).save(ten, quality=q, method=6)
    print(os.path.basename(ten), y.shape[1], y.shape[0], os.path.getsize(ten) // 1024, 'KB')


def xep(mieng):
    """Xếp các miếng đèn vào một ảnh, cao trước thấp sau. Trả (ảnh, {nút: [chỗ trong ảnh, chỗ đặt trên hình phòng]})."""
    rong, x, y, cao, cho = max(1300, max(m.shape[1] for _, m, _ in mieng)), 0, 0, 0, {}
    for k, m, o in sorted(mieng, key=lambda r: -r[1].shape[0]):
        if x and x + m.shape[1] > rong:
            x, y, cao = 0, y + cao + 8, 0
        cho[k] = [x, y, m.shape[1], m.shape[0], *o]
        x, cao = x + m.shape[1] + 8, max(cao, m.shape[0])
    to = np.zeros((y + cao, rong, 3), np.uint8)
    for k, m, _ in mieng:
        to[cho[k][1]:cho[k][1] + m.shape[0], cho[k][0]:cho[k][0] + m.shape[1]] = m
    return to, cho


def cat(k, y):
    """Miếng nhỏ nhất còn thấy sáng, kèm chỗ đặt tính theo phần của hình. Thu còn 3/4 vì quầng sáng vốn mềm."""
    y = np.asarray(Image.fromarray(y).resize((round(W * .75), round(H * .75)), Image.LANCZOS))
    y = (np.clip(y.astype(np.float32) - 16, 0, None) * 255 / 239).astype(np.uint8)  # bỏ phần sáng mờ quá mắt thường, để mép miếng cắt không lộ vệt
    s = y.max(2) > 0
    d, n = np.flatnonzero(s.sum(1) > 3), np.flatnonzero(s.sum(0) > 3)
    a, b, c, e = d[0], d[-1] + 1, n[0], n[-1] + 1
    return k, y[a:b, c:e], [round(float(v), 5) for v in (c / y.shape[1], a / y.shape[0], (e - c) / y.shape[1], (b - a) / y.shape[0])]


goc = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trung_tam', 'web')
if xem:
    m = {'k1': (.25, .75, 1), 'k3': (.25, .75, 1), 'k5': (1, .22, .16), 'ai': (.55, .45, 1), 'may': (1, .6, .16), 'man': (.35, .7, 1)}
    x = nen * 1.0
    for i, k in enumerate(so['nhom']):
        x = x + lop[..., i:i + 1] * np.array(m.get(k, (.2, .7, 1)) if k[0] != 'k' or k in m or k == 'kho' else (0, 0, 0)) * 2.2
    x = x * .95
    x = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14)
    Image.fromarray((np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(os.path.join(vao, 'xem.jpg'), quality=92)
elif canh != 'goc':
    ghi(ra_mau(nen), f'phong-{kieu}-{canh}.webp', 80)
else:
    ghi(ra_mau(nen), f'phong-{kieu}.webp', 80)
    so['den'] = {}
    for muc, m in MAU.items():
        mieng = [cat(k, ra_mau(lop[..., i:i + 1] * np.array(MAU_RIENG.get(k, m) if muc == 'tot' else m) * 2.2)) for i, k in enumerate(so['nhom']) if k != 'man']
        if muc == 'tot':
            mieng.append(cat('che', (np.clip(np.repeat(mn, 3, 2) / mn.max(), 0, 1) * 255).astype(np.uint8)))
        to, so['den'][muc] = xep(mieng)
        ghi(to, f'phong-{kieu}-{muc}.webp', 78)
    js = os.path.join(goc, 'js', f'pm-{kieu}.js')
    with open(js, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f"/* Tọa độ trong ảnh phòng máy, do ban-cat/anh-phong-may.py ghi ra, không sửa tay */\n(window.PhongMay ||= {{}}).{kieu} = {json.dumps(so, separators=(',', ':'))};\n")
    print('tọa độ', os.path.getsize(js))
if kieu == 'ngang' and not xem:
    y = ra_mau(nen)
    ghi(np.asarray(Image.fromarray(y[:round(W * .56)]).resize((320, 179), Image.LANCZOS)), f'phong-{canh}-nho.webp', 74)
