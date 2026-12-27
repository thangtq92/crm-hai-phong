"""Chặn gửi dồn, dùng chung cho dự án và Trung tâm. Không nạp gì khác của gói crm (Trung tâm nạp riêng tệp này như kho_anh.py).
Đếm trong bộ nhớ, máy chủ mở lại thì đếm lại từ đầu. Mỗi nơi đưa vào lớp Loi của mình: ChongDon(Loi)."""
import hashlib
import struct
import threading
import time
from collections import deque

LAP_LAI, LAP_GIAY = 5, 60      # cùng một nội dung gửi quá số lần này trong số giây này
VI_PHAM, KHOA_GIAY = 15, 300   # bị chặn chừng này lần trong 10 phút thì tạm khóa gửi 5 phút
DIEM_ANH, CANH_ANH = 40_000_000, 12_000  # ảnh nhẹ vẫn có thể bung ra cả tỉ điểm, làm treo máy người mở


class ChongDon:
    def __init__(self, Loi, bao=None):
        """bao(ai, loai): gọi một lần mỗi khi có người bị tạm khóa, để ghi nhật ký."""
        self.Loi, self.bao = Loi, bao
        self._dem, self._khoa_toi, self._khoa, self._don = {}, {}, threading.Lock(), 0

    def _vao(self, khoa, nay, giay, nang):
        ds = self._dem.setdefault((khoa, giay), deque())
        while ds and ds[0][0] <= nay - giay:
            ds.popleft()
        return ds, sum(n for _, n in ds) + nang

    def qua(self, ai, loai, moc, nang=1, noi_dung=None):
        """moc: [(số giây, mức tối đa, câu báo)]. Vượt mức nào thì báo câu đó và lượt này không tính. nang: số byte nếu mức tính theo dung lượng."""
        nay, khoa_moi = time.monotonic(), False
        with self._khoa:
            self._don_dep(nay)
            het = self._khoa_toi.get(ai, 0)
            if het > nay:
                raise self.Loi(f'Bạn gửi dồn quá nhiều nên tạm ngừng gửi trong {int((het - nay) // 60) + 1} phút', 429)
            cau, vao = None, []
            cac = [((ai, loai), g, m, c, nang) for g, m, c in moc]
            if noi_dung:
                ma = hashlib.sha256(' '.join(str(noi_dung).lower().split()).encode()).digest()[:12]
                cac.append(((ai, loai, ma), LAP_GIAY, LAP_LAI, 'Bạn vừa gửi nội dung này nhiều lần. Chờ một phút rồi gửi lại', 1))
            for k, g, m, c, n in cac:
                ds, tong = self._vao(k, nay, g, n)
                if tong > m:
                    cau = c
                    break
                vao.append((ds, n))
            if cau is None:
                for ds, n in vao:
                    ds.append((nay, n))
                return
            ds, tong = self._vao((ai, 'vi_pham'), nay, 600, 1)
            ds.append((nay, 1))
            if tong >= VI_PHAM:
                ds.clear()
                self._khoa_toi[ai], khoa_moi = nay + KHOA_GIAY, True
        if khoa_moi and self.bao:
            self.bao(ai, loai)
        raise self.Loi(cau, 429)

    def _don_dep(self, nay):
        """Mỗi phút bỏ các ô đã hết hạn, để bộ nhớ không phình theo số nội dung khác nhau."""
        if nay - self._don < 60:
            return
        self._don = nay
        for k in [k for k, ds in self._dem.items() if not ds or ds[-1][0] <= nay - k[1]]:
            del self._dem[k]
        for k in [k for k, t in self._khoa_toi.items() if t <= nay]:
            del self._khoa_toi[k]


def kich_thuoc(d):
    """(rộng, cao) thật đọc từ đầu tệp JPG, PNG, WebP. None nếu tệp hỏng."""
    try:
        if d[:8] == b'\x89PNG\r\n\x1a\n':
            return struct.unpack('>II', d[16:24]) if d[12:16] == b'IHDR' else None
        if d[:4] == b'RIFF' and d[8:12] == b'WEBP':
            if d[12:16] == b'VP8X':
                return int.from_bytes(d[24:27], 'little') + 1, int.from_bytes(d[27:30], 'little') + 1
            if d[12:16] == b'VP8L':
                n = int.from_bytes(d[21:25], 'little')
                return (n & 0x3fff) + 1, (n >> 14 & 0x3fff) + 1
            r, c = struct.unpack('<HH', d[26:30])
            return r & 0x3fff, c & 0x3fff
        i = 2
        while d[:2] == b'\xff\xd8' and i + 9 <= len(d):
            if d[i] != 0xff:
                return None
            if d[i + 1] == 0xff:
                i += 1
            elif 0xc0 <= d[i + 1] <= 0xcf and d[i + 1] not in (0xc4, 0xc8, 0xcc):
                c, r = struct.unpack('>HH', d[i + 5:i + 9])
                return r, c
            else:
                i += 2 + struct.unpack('>H', d[i + 2:i + 4])[0]
    except (struct.error, IndexError):
        pass
    return None


def anh_an_toan(d):
    """Ảnh đọc được kích thước và không lớn tới mức làm treo máy người xem."""
    k = kich_thuoc(d)
    return bool(k) and 0 < k[0] <= CANH_ANH and 0 < k[1] <= CANH_ANH and k[0] * k[1] <= DIEM_ANH
