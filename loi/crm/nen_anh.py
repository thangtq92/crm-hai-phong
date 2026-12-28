"""Ảnh cũ quá cỡ (kéo từ hệ thống khác về, có tấm vài MB) được thu nhỏ dần cho nhẹ ổ đĩa và nhẹ đường truyền.

Python không có sẵn bộ nén ảnh, trình duyệt thì có: máy tính của người quản lý dữ liệu, lúc để yên, nén từng tấm rồi gửi lại (web/js/anh-gon.js).
Máy chủ chỉ thay khi bản mới đúng là tấm ảnh đó thu nhỏ: cùng tỷ lệ hai cạnh, đủ nét, nhẹ hơn hẳn, đọc lại khớp từng byte. Không đạt thì giữ nguyên bản gốc.
Máy chủ không nhìn được nội dung ảnh, nên chỉ người có quyền Sao lưu, dữ liệu được gửi."""
import os
import secrets
import struct

from .kho_anh import MA, loai

TU, CANH, DU_NET, NHE_HON = 500_000, 1920, 1280, .7  # byte bắt đầu coi là nặng; cạnh dài tối đa; cạnh dài tối thiểu; bản mới phải nhẹ hơn phần này của bản gốc
_bo = set()  # tấm đã thử mà không đạt: thôi hỏi lại tới khi máy chủ mở lần sau


def co(d):
    """(rộng, cao) đọc từ phần đầu tệp, None nếu không đọc được."""
    try:
        kieu = loai(d)
        if kieu == 'image/png':
            return struct.unpack('>II', d[16:24])
        if kieu == 'image/webp':
            if d[12:16] == b'VP8X':
                return 1 + int.from_bytes(d[24:27], 'little'), 1 + int.from_bytes(d[27:30], 'little')
            if d[12:16] == b'VP8L':
                n = int.from_bytes(d[21:25], 'little')
                return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
            r, c = struct.unpack('<HH', d[26:30])
            return r & 0x3FFF, c & 0x3FFF
        i = 2
        while kieu and i < len(d) - 9:  # JPEG: đi qua từng khúc tới khúc ghi cỡ ảnh
            if d[i] != 0xFF:
                return None
            if 0xC0 <= d[i + 1] <= 0xCF and d[i + 1] not in (0xC4, 0xC8, 0xCC):
                c, r = struct.unpack('>HH', d[i + 5:i + 9])
                return r, c
            i += 2 + struct.unpack('>H', d[i + 2:i + 4])[0]
    except (struct.error, IndexError):
        pass
    return None


def _du(d):
    """Tệp ảnh có đủ tới cuối không. Đường truyền đứt giữa chừng thì phần đầu vẫn đọc được cỡ ảnh nhưng hình bị cụt."""
    kieu = loai(d)
    return (d[-2:] == b'\xff\xd9' if kieu == 'image/jpeg' else d[-8:-4] == b'IEND' if kieu == 'image/png'
            else kieu == 'image/webp' and int.from_bytes(d[4:8], 'little') + 8 == len(d))


def nen_trong(d):
    """Ảnh PNG, WebP có phần trong suốt: nén kiểu này sẽ đổ nền trắng nên để nguyên."""
    return d[:4] == b'\x89PNG' and (d[25] in (4, 6) or b'tRNS' in d[:2000]) or d[12:16] == b'VP8X' and bool(d[20] & 0x10)


def can_nen(thu_muc, nhieu=20):
    """({mã} nặng nhất trước, tổng số tấm, tổng số byte) của ảnh quá cỡ chưa thử."""
    try:
        ds = [(e.stat().st_size, e.name) for e in os.scandir(thu_muc) if MA.fullmatch(e.name) and e.name not in _bo]
    except FileNotFoundError:
        ds = []
    ds = sorted((r for r in ds if r[0] > TU), reverse=True)
    return [m for _, m in ds[:nhieu]], len(ds), sum(n for n, _ in ds)


def _dat(cu, moi):
    """Bản mới có đúng là bản cũ thu nhỏ không."""
    a, b = co(cu), co(moi)
    if not a or not b or not all((*a, *b)) or not _du(moi) or nen_trong(cu) or len(moi) > len(cu) * NHE_HON:
        return False
    if a[0] > a[1] and b[0] < b[1] or a[0] < a[1] and b[0] > b[1]:
        a = a[::-1]  # ảnh điện thoại chụp dọc ghi cỡ nằm ngang kèm lệnh xoay, trình duyệt đã xoay hẳn
    return max(b) <= CANH and max(b) >= min(DU_NET, max(a)) and abs(a[0] * b[1] - a[1] * b[0]) <= max(a) * 2


def thay(thu_muc, ma, moi):
    """Thay ảnh ma bằng bản nén. Trả số byte bớt được, 0 nếu giữ nguyên bản gốc. Mã ảnh không đổi nên khách, sản phẩm đang gắn ảnh không phải sửa gì."""
    f = os.path.join(thu_muc, ma or '')
    if not MA.fullmatch(ma or '') or not os.path.isfile(f):
        return 0
    with open(f, 'rb') as t:
        cu = t.read()
    if len(cu) <= TU or not _dat(cu, moi):
        _bo.add(ma)
        return 0
    s, tam = os.stat(f), f'{f}.{secrets.token_hex(4)}.tam'
    try:
        with open(tam, 'wb') as t:
            t.write(moi)
            t.flush()
            os.fsync(t.fileno())
        with open(tam, 'rb') as t:
            if t.read() != moi:
                return 0
        os.utime(tam, (s.st_atime, s.st_mtime))
        os.replace(tam, f)
    except OSError:  # ổ đầy, hoặc Windows đang có người xem tấm đó: để lượt sau
        return 0
    finally:
        if os.path.exists(tam):
            os.remove(tam)
    return len(cu) - len(moi)
