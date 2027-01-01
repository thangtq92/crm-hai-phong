"""Tổng hợp nhạc nền và tiếng động cho video quảng cáo, không dùng tệp âm thanh của ai. Gọi: python3 tieng.py <tệp json {dai, nhac, tieng}> <tệp wav>. Chỉ chạy khi dựng video, không nằm trong CRM.

nhac: {nhip (phách mỗi phút), goc (Hz), hop: [[bậc nửa cung...] mỗi ô nhịp], tu, tat: [[a, b] lặng hẳn]}   tieng: [[giây, loại, độ lớn]]"""
import json
import sys
import wave

import numpy as np

SR = 44100
R = np.random.default_rng(7)


def _t(d):
    return np.arange(int(SR * d)) / SR


def _thap(x, f):
    """Lọc thấp bằng biến đổi Fourier."""
    X = np.fft.rfft(x)
    q = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (q / f) ** 4), len(x))


def _ting(d=.9):
    t = _t(d)
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in ((1318.5, .6, 6), (1975.5, .35, 8), (2637, .15, 11)))


def _bao():
    x = np.zeros(int(SR * .9))
    for i, f in enumerate((988, 1318.5)):
        t = _t(.6)
        k = int(SR * .13 * i)
        x[k:k + len(t)] += .6 * np.sin(2 * np.pi * f * t) * np.exp(-t * 8) + .2 * np.sin(4 * np.pi * f * t) * np.exp(-t * 12)
    return x


def _tich():
    t = _t(.05)
    return (.5 * np.sin(2 * np.pi * 2200 * t) + .5 * R.normal(size=len(t))) * np.exp(-t * 130)


def _vut(d=.45):
    t = _t(d)
    n = R.normal(size=len(t))
    return (_thap(n, 2600) - _thap(n, 500)) * np.sin(np.pi * t / d) ** 2 * 1.3


def _bum():
    t = _t(.8)
    return np.sin(2 * np.pi * (48 * t + 2.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 6) * 1.1


def _in(d=.34):
    t = _t(d)
    return _thap(R.normal(size=len(t)), 3800) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 46 * t))) * np.minimum(1, (d - t) * 30) * .7


def _giay():
    t = _t(.28)
    n = R.normal(size=len(t))
    return (n - _thap(n, 1400)) * (np.exp(-t * 16) + .6 * np.exp(-((t - .13) / .03) ** 2)) * .55


def _bam():
    t = _t(.09)
    return np.sin(2 * np.pi * (520 * t - 1500 * t * t)) * np.exp(-t * 45)


def _xuong():
    t = _t(.9)
    return np.sin(2 * np.pi * (330 * t - 95 * t * t)) * np.exp(-t * 3) * .6


LOAI = {'ting': _ting, 'bao': _bao, 'tich': _tich, 'vut': _vut, 'bum': _bum, 'in': _in, 'giay': _giay, 'bam': _bam, 'xuong': _xuong}


def nhac(dai, n):
    """Nền nhẹ: hợp âm êm, tiếng gảy rải, trống thấp vào sau."""
    x = np.zeros(int(SR * dai) + SR * 3)
    phach = 60 / n['nhip']
    o, k = phach * 4, 0
    vao = n.get('trong', 1)
    while k * o < dai:
        bac = n['hop'][k % len(n['hop'])]
        t = _t(o + .6)
        em = np.minimum(1, t / .5) * np.minimum(1, (o + .6 - t) / .6)
        for b in bac:
            f = n['goc'] * 2 ** (b / 12)
            dem = sum(np.sin(2 * np.pi * f * h * t * (1 + lech) + h) / h ** 1.7 for h in (1, 2, 3) for lech in (-.0015, .0015))
            i = int(k * o * SR)
            x[i:i + len(t)] += (dem * em * .035)[:len(x) - i]
        for j in range(8):
            f = n['goc'] * 2 ** ((bac[(j * 2) % len(bac)] + 12 * (1 + (j % 3 == 2))) / 12)
            t = _t(.7)
            i = int((k * o + j * phach / 2) * SR)
            g = (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 7) * .085
            x[i:i + len(t)] += g[:len(x) - i]
        if k >= vao:
            for j in range(4):
                t = _t(.3)
                i = int((k * o + j * phach) * SR)
                x[i:i + len(t)] += (np.sin(2 * np.pi * (50 * t + 1.5 * (1 - np.exp(-t * 35)))) * np.exp(-t * 14) * .33)[:len(x) - i]
                t = _t(.05)
                i = int((k * o + (j + .5) * phach) * SR)
                h = R.normal(size=len(t))
                x[i:i + len(t)] += ((h - _thap(h, 6000)) * np.exp(-t * 90) * .06)[:len(x) - i]
        k += 1
    x = x[:int(SR * dai)]
    for a, b in n.get('tat', []):
        i, j = int(a * SR), int(b * SR)
        m = np.ones(len(x))
        d = int(.06 * SR)
        m[i:j] = 0
        x *= np.convolve(m, np.ones(d) / d, 'same')
    return x


def dung(p):
    n = int(SR * p['dai'])
    nen, d = nhac(p['dai'], p['nhac']), np.zeros(n + SR * 2)
    for luc, loai, to in p['tieng']:
        s, i = LOAI[loai](), int(luc * SR)
        d[i:i + len(s)] += (s * to * .5)[:len(d) - i]
    d = d[:n]
    bao = _thap(np.abs(d), 6)
    x = nen * (1 - .45 * np.clip(bao * 5, 0, 1)) + d
    x = np.tanh(x * 1.25)
    r = int(.5 * SR)
    x[-r:] *= np.linspace(1, 0, r)
    x[:400] *= np.linspace(0, 1, 400)
    v = int(.011 * SR)  # lệch nhẹ hai tai cho rộng
    return np.stack([x, .86 * x + .14 * np.concatenate([np.zeros(v), x[:-v]])], 1) * .86 / max(.5, np.abs(x).max())


if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8') as f:
        kq = dung(json.load(f))
    with wave.open(sys.argv[2], 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((kq * 32767).astype('<i2').tobytes())
