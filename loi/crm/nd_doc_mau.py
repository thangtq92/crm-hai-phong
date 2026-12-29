"""Đọc màu từ tài liệu hướng dẫn nhận diện: PDF, hoặc chữ người dùng dán vào. Ảnh thì trình duyệt tự đọc bằng canvas, không gửi lên đây.
Tệp tới từ ngoài nên luôn có trần: số luồng, byte bung ra của từng luồng và cả tệp, thời gian. Quá trần thì dừng và dùng phần đã đọc được."""
import re
import time
import zlib

from . import nd_mau
from .core import Loi

LUONG, MOT, CA, GIAY, KHUC = 3000, 4_000_000, 24_000_000, 4.0, 200_000
RA = 12
_SO = rb'(\d{0,3}\.?\d{1,8})'
_CACH = rb'[ \r\n\t]{1,4}'
_BA = re.compile(rb'(?<![\d.])' + _CACH.join([_SO] * 3) + _CACH + rb'(?:rg|RG|scn?|SCN?)\b')
_BON = re.compile(rb'(?<![\d.])' + _CACH.join([_SO] * 4) + _CACH + rb'(?:k|K|scn?|SCN?)\b')
_HEX = re.compile(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-zA-Z])')
_RGB = re.compile(r'\brgba?\s{0,3}[(:]?\s{0,3}(\d{1,3})\s{0,3}[,/ ]\s{0,3}(\d{1,3})\s{0,3}[,/ ]\s{0,3}(\d{1,3})(?!\d)', re.I)
_TACH = re.compile(r'\bR\s{0,2}[:=]?\s{0,2}(\d{1,3})\W{1,4}G\s{0,2}[:=]?\s{0,2}(\d{1,3})\W{1,4}B\s{0,2}[:=]?\s{0,2}(\d{1,3})(?!\d)', re.I)


def tu_chu(chu):
    """[mã màu] theo thứ tự gặp trong chữ: #hex, rgb(), R 12 G 34 B 56."""
    ra = [(m.start(), '#' + (m[1] if len(m[1]) == 6 else ''.join(x * 2 for x in m[1])).lower()) for m in _HEX.finditer(chu)]
    for mau in (_RGB, _TACH):
        ra += [(m.start(), nd_mau.ra_hex(*v)) for m in mau.finditer(chu) if all((s := int(x)) <= 255 for x in m.groups()) and (v := [int(x) for x in m.groups()])]
    return list(dict.fromkeys(m for _, m in sorted(ra)))


def _bung(d, het):
    """Lần lượt từng luồng nội dung đã giải nén, bỏ ảnh và phông chữ."""
    tong, vi = 0, 0
    for _ in range(LUONG):
        vi = d.find(b'stream', vi)
        if vi < 0 or time.monotonic() > het or tong >= CA:
            return
        dau = d[max(0, vi - 500):vi]
        dau = dau[dau.rfind(b' obj') + 1:]
        tu = vi + 6 + (2 if d[vi + 6:vi + 8] == b'\r\n' else 1)
        den = d.find(b'endstream', tu)
        if den < 0:
            return
        vi = den + 9
        if re.search(rb'/Subtype\s*/Image|/FontFile|/Length1\b|/DCTDecode|/JPXDecode|/Type\s*/(?:XRef|Metadata)', dau):
            continue
        if b'FlateDecode' in dau:
            try:
                chu = zlib.decompressobj().decompress(d[tu:den], min(MOT, CA - tong))
            except zlib.error:
                continue
        else:
            chu = d[tu:min(den, tu + MOT)]
        tong += len(chu)
        yield chu


def tu_pdf(d):
    """{mã màu: số lần tô} và các mã #hex viết trong tài liệu."""
    if b'/Encrypt' in d[-4000:] or b'/Encrypt' in d[:4000]:
        raise Loi('Tệp PDF này có khóa nên không đọc được màu. Mở tệp, chép mã màu rồi dán vào ô bên dưới')
    het, dem, viet = time.monotonic() + GIAY, {}, []
    for chu in _bung(d, het):
        for i in range(0, len(chu), KHUC):  # từng khúc ngắn để máy chủ vẫn trả lời người khác
            if time.monotonic() > het:
                break
            k = chu[i:i + KHUC + 60]
            for m in _BA.finditer(k):
                v = [float(x) for x in m.groups()]
                if max(v) <= 1:
                    h = nd_mau.ra_hex(*(x * 255 for x in v))
                    dem[h] = dem.get(h, 0) + 1
            for m in _BON.finditer(k):
                v = [float(x) for x in m.groups()]
                if max(v) <= 1:
                    h = nd_mau.ra_hex(*(255 * (1 - x) * (1 - v[3]) for x in v[:3]))
                    dem[h] = dem.get(h, 0) + 1
            if b'#' in k:
                viet += tu_chu(re.sub(rb'\)[ \r\n]{0,2}-?[\d.]{0,8}[ \r\n]{0,2}\(', b'', k).decode('latin-1'))
            time.sleep(0)
    return dem, list(dict.fromkeys(viet))


def _xam(h):
    v = nd_mau._rgb(h)
    return max(v) - min(v) < 18


def gom(ds):
    """ds: [(mã, nặng)]. Gộp màu gần nhau, bỏ trắng, đen, xám trừ khi tài liệu chỉ có thế. Trả tối đa RA mã, nặng nhất trước."""
    ds = sorted(ds, key=lambda x: -x[1])[:400]
    if any(not _xam(h) for h, _ in ds):
        ds = [x for x in ds if not _xam(x[0])]
    else:
        ds = [x for x in ds if nd_mau.sang(x[0]) < .9]
    ra = []
    for h, _ in ds:
        if len(ra) < RA and all(nd_mau.cach(h, x) > .045 for x in ra):
            ra.append(h)
    return ra


def doc(d):
    """Byte của tệp PDF hoặc chữ dán vào -> [mã màu]. Không thấy màu thì báo rõ."""
    if d[:1024].lstrip()[:5] == b'%PDF-':
        dem, viet = tu_pdf(d)
        ra = gom([(h, 10**9 - i) for i, h in enumerate(viet)] + list(dem.items()))
        if not ra:
            raise Loi('Không đọc được màu nào trong PDF này, có thể cả trang là ảnh. Chụp trang bảng màu rồi tải ảnh lên, hoặc dán mã màu')
        return ra
    if len(d) > 20_000 or b'\0' in d:
        raise Loi('Chỉ đọc được tệp PDF, ảnh PNG, JPG, WebP, hoặc mã màu dán vào')
    ra = tu_chu(d.decode('utf-8', 'replace'))[:RA]
    if not ra:
        raise Loi('Chưa thấy mã màu nào. Dán dạng #1b3a6b hoặc rgb(27, 58, 107)')
    return ra
