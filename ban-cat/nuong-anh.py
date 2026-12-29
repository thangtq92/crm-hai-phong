"""Đổi kết quả của nuong-van-phong.js thành hai ảnh màn Văn phòng tải về: vp-san.jpg (ánh sáng trên sàn), vp-dinh.png (ánh sáng từng đỉnh đồ đạc).
python -X utf8 ban-cat/nuong-anh.py <thư mục của bước trước> [pl]. pl: ra pl-san.jpg, pl-dinh.png cho Phòng Lập Trình. Giá trị lưu = căn bậc hai (sáng / 6), vp-canh.js đọc ngược lại đúng cách này."""
import json
import os
import sys

import numpy as np
from PIL import Image

vao, MAX, TEN = sys.argv[1], 6.0, 'pl' if sys.argv[2:] == ['pl'] else 'vp'
ra = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trung_tam', 'web', 'img')
so = json.load(open(os.path.join(vao, 'so.json')))


def nen(a):
    return (np.sqrt(np.clip(a / MAX, 0, 1)) * 255 + .5).astype(np.uint8)


def min_hat(a, vong=4, s=.11):
    """Lọc giữ cạnh: bỏ hạt nhiễu, giữ mép bóng nắng."""
    for buoc in (1, 2, 4, 8)[:vong]:
        tong, tr = a.copy(), np.ones(a.shape[:2] + (1,), a.dtype)
        la = np.sqrt(a.mean(2, keepdims=True) + 1e-4)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy:
                    b = np.roll(a, (dy * buoc, dx * buoc), (0, 1))
                    w = np.exp(-((np.sqrt(b.mean(2, keepdims=True) + 1e-4) - la) / s) ** 2)
                    tong, tr = tong + b * w, tr + w
        a = tong / tr
    return a


san = min_hat(np.fromfile(os.path.join(vao, 'san.raw'), np.float32).reshape(so['SH'], so['SW'], 3))
Image.fromarray(nen(san)).save(os.path.join(ra, f'{TEN}-san.jpg'), quality=88, subsampling=0)
d = np.fromfile(os.path.join(vao, 'dinh.raw'), np.float32).reshape(-1, 3)
R = 1024
o = np.zeros(((so['nv'] + R - 1) // R, R, 3), np.uint8)
o.reshape(-1, 3)[:so['nv']] = nen(d) & 0xFC  # bỏ 2 bit thấp: mắt không thấy, ảnh nhẹ hơn nhiều
Image.fromarray(o).save(os.path.join(ra, f'{TEN}-dinh.png'), optimize=True)
print('sáng sàn', san.mean((0, 1)).round(2), np.percentile(san, [5, 50, 95, 99]).round(2), 'đỉnh', np.percentile(d, [5, 50, 95, 99]).round(2), {f: os.path.getsize(os.path.join(ra, f)) // 1024 for f in (f'{TEN}-san.jpg', f'{TEN}-dinh.png')}, 'KB')
