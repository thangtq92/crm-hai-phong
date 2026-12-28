"""Thu nhỏ ảnh cũ quá cỡ: chỉ thay khi bản mới đúng là tấm đó thu nhỏ, sai thì giữ nguyên bản gốc, chỉ người có quyền Sao lưu, dữ liệu gửi được."""
import os
import struct
import tempfile

from crm import nen_anh
from kiem.anh import png


def jpg(r, c, nang, dau=b'a', xoay=False):
    """Tệp JPEG đủ phần đầu ghi cỡ ảnh, thêm cho đủ nặng."""
    exif = b'\xff\xe1' + struct.pack('>H', 10) + b'Exif\0\0MM' if xoay else b''
    d = b'\xff\xd8' + (exif or b'\xff\xe0' + struct.pack('>H', 16) + b'JFIF\0' + b'\1' * 9) + b'\xff\xc0' + struct.pack('>HBHHB', 17, 8, c, r, 3) + b'\1' * 9
    return d + dau * (nang - len(d) - 2) + b'\xff\xd9'


def webp(r, c, nang, trong=0):
    d = b'RIFF' + struct.pack('<I', nang - 8) + b'WEBPVP8X' + struct.pack('<I', 10) + bytes([0x10 * trong, 0, 0, 0]) + (r - 1).to_bytes(3, 'little') + (c - 1).to_bytes(3, 'little')
    return d + b'w' * (nang - len(d))


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    ok('đọc đúng cỡ ảnh JPG, WebP, PNG', (nen_anh.co(jpg(4000, 3000, 999)), nen_anh.co(webp(1920, 1440, 99)), nen_anh.co(png((1, 2, 3)))) == ((4000, 3000), (1920, 1440), (1, 1)))
    ok('tệp lạ, tệp cụt thì không đọc bừa', [nen_anh.co(d) for d in (b'', b'\xff\xd8\xff', jpg(9, 9, 99)[:25], b'GIF89a' + b'\0' * 50)] == [None] * 4)
    d = tempfile.mkdtemp(dir=t.tmp.name)

    def dat(ma, nd):
        with open(os.path.join(d, ma), 'wb') as f:
            f.write(nd)

    def doc(ma):
        with open(os.path.join(d, ma), 'rb') as f:
            return f.read()
    goc, m = jpg(4000, 3000, 4_000_000), [c * 24 for c in 'abcdef']
    dat(m[0], goc)
    dat(m[0] + '.nho', b'nho')
    dat(m[1], jpg(800, 600, 90_000))
    dat(m[2], jpg(4000, 3000, 900_000))
    ok('chỉ nêu ảnh gốc quá cỡ, nặng nhất trước', nen_anh.can_nen(d) == ([m[0], m[2]], 2, 4_900_000), nen_anh.can_nen(d))
    for ten, moi in (('ảnh khác tỷ lệ', jpg(1920, 1080, 300_000)), ('ảnh nhỏ quá mất nét', jpg(640, 480, 60_000)), ('ảnh vẫn to quá', jpg(4000, 3000, 300_000)), ('bản gần như không nhẹ hơn', jpg(1920, 1440, 3_900_000)),
                     ('ảnh bị cụt giữa chừng', webp(1920, 1440, 350_000)[:200_000]), ('ảnh gốc bị cụt', goc[:1000]), ('ảnh JPG bị cụt', jpg(1920, 1440, 350_000)[:-9]), ('tệp không phải ảnh', b'<html>' * 9999), ('tệp rỗng', b'')):
        ok('giữ nguyên bản gốc khi nhận ' + ten, nen_anh.thay(d, m[0], moi) == 0 and doc(m[0]) == goc)
    ok('tấm đã thử không đạt thì thôi hỏi lại', nen_anh.can_nen(d)[0] == [m[2]])
    moi = webp(1920, 1440, 350_000)
    ok('bản đạt thì thay, báo đúng số byte bớt', nen_anh.thay(d, m[0], moi) == 3_650_000 and doc(m[0]) == moi and doc(m[0] + '.nho') == b'nho')
    dat(m[3], jpg(4000, 3000, 2_000_000, xoay=True))
    ok('ảnh điện thoại chụp dọc (cỡ ghi nằm ngang) vẫn thay được', nen_anh.thay(d, m[3], webp(1440, 1920, 350_000)) > 0)
    dat(m[4], webp(4000, 3000, 2_000_000, trong=1))
    ok('ảnh nền trong suốt thì để nguyên', nen_anh.thay(d, m[4], webp(1920, 1440, 350_000)) == 0)
    ok('mã lạ không đụng được tệp ngoài kho', nen_anh.thay(d, '../t.db', moi) == 0 and nen_anh.thay(d, None, moi) == 0 and nen_anh.thay(d, 'f' * 24, moi) == 0)
    ok('không sót tệp tạm', sorted(os.listdir(d)) == sorted([m[0], m[0] + '.nho', *m[1:5]]), os.listdir(d))
    if 'dich_vu' in str(t.kb.get('loai')):
        return
    ma = ql.goi('POST', '/api/anh', raw=jpg(4000, 3000, 1_500_000))[1]['ma']
    ok('danh sách ảnh nặng chỉ người giữ dữ liệu thấy', s1.get('anh/nang')[0] == 403 and ma in ql.get('anh/nang')[1]['ds'])
    ok('người khác không thay được ảnh', s1.goi('POST', '/api/anh/gon?ma=' + ma, raw=moi)[0] == 403)
    ok('gửi bản nhẹ thì ảnh cũ đổi, mã giữ nguyên', ql.goi('POST', '/api/anh/gon?ma=' + ma, raw=moi)[1] == {'bot': 1_150_000} and ql.get('anh', ma=ma)[1] == moi and not ql.get('anh/nang')[1]['ds'])
