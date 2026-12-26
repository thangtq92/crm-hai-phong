"""Kho ảnh trên đĩa, dùng chung cho dự án (crm/api_anh.py) và Trung tâm (trung_tam/anh.py). Không nạp gì khác của gói crm:
Trung tâm nạp riêng tệp này, còn nạp cả gói thì sẽ đọc khai báo của một dự án. Mỗi nơi đưa vào lớp Loi của mình: Kho(Loi)."""
import hashlib
import os
import re
import secrets
import shutil
import threading
import time

MA = re.compile(r'[0-9a-f]{24}')
NANG_NHAT = 2_000_000
O_TRONG = 2 * 1024 ** 3  # ổ còn ít hơn mức này thì ngừng nhận ảnh, để dữ liệu vẫn còn chỗ ghi


def loai(d):
    """Đọc loại ảnh từ nội dung, không tin tên tệp. SVG không nhận vì chạy được mã."""
    return ('image/jpeg' if d[:3] == b'\xff\xd8\xff' else 'image/png' if d[:8] == b'\x89PNG\r\n\x1a\n'
            else 'image/webp' if d[:4] == b'RIFF' and d[8:12] == b'WEBP' else '')


class Kho:
    def __init__(self, Loi):
        self.Loi = Loi
        self._dem, self._ngay, self._khoa = {}, '', threading.Lock()

    def _tinh_luot(self, ai, muc):
        """Đếm ảnh mới của một người trong ngày, từ lúc máy chủ mở."""
        with self._khoa:
            nay = time.strftime('%Y-%m-%d')
            if nay != self._ngay:
                self._dem, self._ngay = {}, nay
            if self._dem.get(ai, 0) >= muc:
                raise self.Loi(f'Hôm nay bạn đã gửi đủ {muc} ảnh. Mai gửi tiếp, hoặc nhờ quản lý gửi giúp', 429)
            self._dem[ai] = self._dem.get(ai, 0) + 1

    def ghi_anh(self, thu_muc, d, nho='', ai=None, muc=100, nang=NANG_NHAT):
        """Lưu ảnh, trả mã. nho = mã của ảnh gốc khi đây là bản thu nhỏ. ai = người gửi, muc = số ảnh mới người đó được gửi mỗi ngày
        (bản thu nhỏ và ảnh đã có trong kho không tính)."""
        if not loai(d):
            raise self.Loi('Chỉ nhận ảnh JPG, PNG hoặc WebP')
        if len(d) > nang:
            raise self.Loi(f'Ảnh quá nặng (tối đa {nang // 10**6} MB)')
        os.makedirs(thu_muc, exist_ok=True)
        if nho:
            if not MA.fullmatch(nho) or not os.path.isfile(os.path.join(thu_muc, nho)):
                raise self.Loi('Không thấy ảnh gốc')
            ma, f = nho, os.path.join(thu_muc, nho + '.nho')
        else:
            ma = hashlib.sha256(d).hexdigest()[:24]
            f = os.path.join(thu_muc, ma)
        if not os.path.exists(f):
            if shutil.disk_usage(thu_muc).free < O_TRONG:
                raise self.Loi('Ổ đĩa máy chủ sắp đầy nên tạm ngừng nhận ảnh. Báo người quản trị dọn chỗ trống')
            if not nho:
                self._tinh_luot(ai, muc)
            tam = f'{f}.{secrets.token_hex(4)}.tam'  # hai người gửi cùng một ảnh một lúc cũng không đè nhau
            with open(tam, 'wb') as t:
                t.write(d)
            try:
                os.replace(tam, f)
            except PermissionError:  # Windows: người kia vừa ghi xong và đang có người xem
                os.remove(tam)
                if not os.path.exists(f):
                    raise
        return ma

    def doc_anh(self, thu_muc, ma, nho=False):
        if not MA.fullmatch(ma or ''):
            raise self.Loi('Không có ảnh', 404)
        f = os.path.join(thu_muc, ma)
        if nho and os.path.isfile(f + '.nho'):
            f += '.nho'
        try:
            with open(f, 'rb') as t:
                return t.read()
        except OSError:
            raise self.Loi('Không có ảnh', 404) from None

    def ma_hop_le(self, v):
        """Giá trị cột anh gửi lên: '' / mã ảnh của dự án / 'tt:'+mã ảnh ở Trung tâm."""
        v = str(v or '')
        if v and not MA.fullmatch(v.removeprefix('tt:')):
            raise self.Loi('Ảnh không hợp lệ, chọn lại ảnh')
        return v
