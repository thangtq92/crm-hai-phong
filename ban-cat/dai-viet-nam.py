"""Đổi bảng cấp địa chỉ công khai của APNIC (tệp delegated-apnic-latest) thành trung_tam/dai-nuoc.dat cho phần chặn theo nước.
    python -X utf8 ban-cat/dai-viet-nam.py <tệp đã tải về> [--ra <tệp dat>] [--thu]
Không tự tải gì: tệp phải do người có quyền tải về trước. --thu: tệp nhỏ bịa ra để thử, bỏ mức kiểm tối thiểu.
Dòng cần đọc: apnic|VN|ipv4|1.52.0.0|262144|20100705|allocated và apnic|VN|ipv6|2001:ee0::|32|20081128|allocated"""
import argparse
import gzip
import importlib.util
import ipaddress
import json
import os
import re

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IT_NHAT = 10_000_000  # Việt Nam được cấp khoảng 16 triệu địa chỉ IPv4; tệp ít hơn mức này là tải thiếu, dùng vào sẽ chặn nhầm người trong nước


def doc(f):
    """{4: [(bắt đầu, số, mã nước)], 6: [...]}, ngày của bảng. IPv6 tính theo dải /64."""
    kq, ngay = {4: [], 6: []}, ''
    for dong in f:
        o = dong.strip().split('|')
        if len(o) >= 6 and o[1] == 'apnic' and not ngay and re.fullmatch(r'\d{8}', o[2]):  # dòng đầu: 2|apnic|20261228|...
            ngay = f'{o[2][:4]}-{o[2][4:6]}-{o[2][6:]}'
        if len(o) < 7 or o[0].startswith('#') or not re.fullmatch('[A-Z]{2}', o[1]) or o[6] not in ('allocated', 'assigned'):
            continue
        if o[2] == 'ipv4' and o[4].isdecimal():
            kq[4].append((int(ipaddress.IPv4Address(o[3])), int(o[4]), o[1]))
        elif o[2] == 'ipv6' and o[4].isdecimal() and int(o[4]) <= 64:
            kq[6].append((int(ipaddress.IPv6Address(o[3])) >> 64, 1 << (64 - int(o[4])), o[1]))
    return kq, ngay


def gop(ds):
    """Xếp thứ tự, nối các dải liền nhau của cùng một nước. Dải chồng nhau thì phần sau nhường phần trước."""
    kq = []
    for bd, n, ma in sorted(ds):
        if kq and bd < kq[-1][0] + kq[-1][1]:
            n, bd = bd + n - kq[-1][0] - kq[-1][1], kq[-1][0] + kq[-1][1]
            if n <= 0:
                continue
        if kq and kq[-1][2] == ma and kq[-1][0] + kq[-1][1] == bd:
            kq[-1][1] += n
        else:
            kq.append([bd, n, ma])
    return kq


def lam(vao, ra, thu=False):
    s = importlib.util.spec_from_file_location('dai_nuoc', os.path.join(GOC, 'trung_tam', 'dai_nuoc.py'))
    D = importlib.util.module_from_spec(s)
    s.loader.exec_module(D)
    with open(vao, encoding='ascii', errors='replace') as f:
        kq, ngay = doc(f)
    b4, b6 = gop(kq[4]), gop(kq[6])
    vn = sum(n for _, n, ma in b4 if ma == 'VN')
    if not ngay or not thu and (vn < IT_NHAT or not any(ma == 'VN' for *_, ma in b6)):
        raise SystemExit(f'Tệp chưa đúng: ngày bảng {ngay or "không có"}, Việt Nam có {vn:,} địa chỉ IPv4 (cần trên {IT_NHAT:,}) và phải có cả IPv6. Chưa ghi gì.')
    nuoc = sorted({ma for *_, ma in b4 + b6})
    if len(nuoc) > 250:
        raise SystemExit('Tệp có quá nhiều mã nước, không giống bảng của APNIC. Chưa ghi gì.')
    so = {ma: i for i, ma in enumerate(nuoc)}
    d = dict(ngay=ngay, nuoc=nuoc, v4=[[a, n, so[ma]] for a, n, ma in b4], v6=[[a, n, so[ma]] for a, n, ma in b6])
    d['dau'] = D.dau(d)
    with open(ra + '.moi', 'wb') as f:
        f.write(gzip.compress(json.dumps(d, separators=(',', ':')).encode(), 9, mtime=0))
    if not D.nap(ra + '.moi'):
        os.remove(ra + '.moi')
        raise SystemExit('Làm xong mà đọc lại không được. Chưa ghi gì.')
    os.replace(ra + '.moi', ra)
    print(f'Đã ghi {ra}: bảng ngày {ngay}, {len(b4)} dải IPv4, {len(b6)} dải IPv6, {len(nuoc)} nước, Việt Nam {vn:,} địa chỉ IPv4, nặng {os.path.getsize(ra) // 1024} KB')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('vao')
    p.add_argument('--ra', default=os.path.join(GOC, 'trung_tam', 'dai-nuoc.dat'))
    p.add_argument('--thu', action='store_true')
    a = p.parse_args()
    lam(a.vao, a.ra, a.thu)
