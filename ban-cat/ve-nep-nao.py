"""Tính sẵn nếp gấp của bộ não cho màn Bản đồ bộ não, ghi ra trung_tam/web/img/nao-nep.jpg. Chỉ chạy khi muốn đổi hình; cần numpy và Pillow ở máy làm, máy chủ không cần.
Kênh đỏ: cao thấp của nếp. Kênh xanh lá: chỗ khuất sáng trong rãnh. Ảnh là não trải phẳng nhìn từ đỉnh, tâm ảnh là đỉnh não."""
import os

import numpy as np
from PIL import Image

N = 768
fx, fy = np.meshgrid(np.fft.fftfreq(N), np.fft.rfftfreq(N), indexing='ij')
f2 = fx * fx + fy * fy


def mo(a, s):
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * np.pi ** 2 * s * s * f2.reshape(N, -1)), s=(N, N))


y, x = np.mgrid[0:N, 0:N] / N - .5
rng = np.random.default_rng(11)
a = mo(rng.standard_normal((N, N)), 6)
a = (a + a[:, ::-1] * .55)  # hai nửa gần giống nhau, không soi gương hoàn toàn
a /= a.std()
S = 6.9
for i in range(46):  # nếp mê cung: lấy phần dao động ở đúng một cỡ rồi ép về hai phía
    d = mo(a, S) - mo(a, S * 1.75)
    a = np.tanh(d / d.std() * 1.5)
    a[np.abs(x) < .006] = -1  # khe giữa hai bán cầu
h = mo(a, 4.8)
h = (h - h.min()) / (h.max() - h.min())
h = np.clip((h - .06) / .92, 0, 1) ** .8  # sống nếp tròn, rãnh hẹp
min_ = rng.standard_normal((N, N))
h = np.clip(h + mo(min_, 14) * 2.2 * .5, 0, 1)
khuat = np.clip(1 - 2.1 * np.clip(mo(h, 8) - h, 0, 1) - .25 * (1 - h), 0, 1)
ra = np.stack([h, khuat, h], -1)
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trung_tam', 'web', 'img', 'nao-nep.jpg')
Image.fromarray((ra * 255).astype('uint8')).save(p, quality=90, subsampling=0, optimize=True)
print(os.path.getsize(p) // 1024, 'KB')
