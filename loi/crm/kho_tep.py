"""Kho tài liệu trên đĩa (Word, Excel, PDF), dùng chung cho dự án (crm/dv_tep.py) và Trung tâm (trung_tam/ns_tep.py). Không nạp gì khác của gói crm:
Trung tâm nạp riêng tệp này, như kho_anh.py. Mỗi nơi đưa vào lớp Loi của mình: Kho(Loi).

Tệp nằm ở <dữ liệu>/anh/tai-lieu để đi cùng bản sao lưu ảnh. Kho không biết ai được xem: nơi gọi phải kiểm quyền theo bản ghi rồi mới đọc,
và luôn trả về dạng tải xuống, không bao giờ mở thẳng trong trang."""
import hashlib
import io
import os
import re
import secrets
import shutil
import threading
import time
import unicodedata
import zipfile

MA = re.compile(r'[0-9a-f]{64}')
MB = 1024 * 1024
TOI_MB = 10
TOI_DA = TOI_MB * MB  # mức của mỗi tệp. Trình duyệt báo trước theo mức này (o-tep.js, TEP_TOI_DA), máy chủ kiểm lại
O_TRONG = 2 * 1024 ** 3  # ổ còn ít hơn mức này thì ngừng nhận tệp
MOI_NGAY = 200  # số tệp mới một người gửi mỗi ngày
MIME = 'application/octet-stream'  # không báo loại thật: trình duyệt chỉ tải về, máy chủ không đóng dấu vào tệp Excel gốc
DUOI = {'pdf': 'PDF', 'doc': 'Word', 'docx': 'Word', 'xls': 'Excel', 'xlsx': 'Excel'}
_OLE = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
_MACRO = 'Tệp có chứa macro (mã tự chạy) nên không nhận. Lưu lại thành {} thường hoặc PDF rồi tải lên'
_u16 = lambda s: s.encode('utf-16-le')  # noqa: E731


def co(n):
    """Dung lượng để hiện: 14,2 MB, 350 KB."""
    return f'{n / MB:.1f}'.replace('.', ',') + ' MB' if n >= MB else f'{max(1, round(n / 1024))} KB'


def _zip(d):
    """'docx' | 'xlsx' | 'macro' | ''. Chỉ đọc mục lục, không bung nội dung."""
    try:
        with zipfile.ZipFile(io.BytesIO(d)) as z:
            ten = {i.filename for i in z.infolist()}
    except (zipfile.BadZipFile, ValueError, NotImplementedError, OSError, EOFError):
        return ''
    if '[Content_Types].xml' not in ten:
        return ''
    if any(t.lower().endswith('vbaproject.bin') for t in ten):
        return 'macro'
    return 'docx' if any(t.startswith('word/') and t.endswith('.xml') for t in ten) else 'xlsx' if 'xl/workbook.xml' in ten else ''


def loai(d):
    """Đọc loại từ nội dung, không tin đuôi tệp: pdf, doc, docx, xls, xlsx, macro, khoa (Office đặt mật khẩu mở), hoặc '' khi không nhận."""
    if d[:4] == b'PK\x03\x04':
        return _zip(d)
    if d[:8] == _OLE:
        if _u16('EncryptedPackage') in d:
            return 'khoa'
        if _u16('_VBA_PROJECT') in d:
            return 'macro'
        return 'doc' if _u16('WordDocument') in d else 'xls' if _u16('Workbook') in d or _u16('Book\0') in d else ''
    return 'pdf' if b'%PDF-' in d[:1024] else ''


def ten_sach(ten):
    """Tên để hiện và để tải về: bỏ đường dẫn, ký tự điều khiển, ký tự đảo chiều chữ; giữ dấu tiếng Việt, giữ đuôi."""
    ten = unicodedata.normalize('NFC', str(ten or '').encode('utf-8', 'ignore').decode()).replace('\\', '/').rsplit('/', 1)[-1]
    ten = ' '.join(''.join(' ' if c in '<>:"|?*' else c for c in ten if unicodedata.category(c)[0] != 'C').split()).strip('. ')
    goc, _, duoi = ten.rpartition('.')
    return (goc.strip('. ')[:120].strip('. ') or 'tai-lieu', duoi.lower()) if goc or ten.startswith('.') else (ten[:120], '')


class Kho:
    def __init__(self, Loi):
        self.Loi = Loi
        self._dem, self._ngay, self._khoa = {}, '', threading.Lock()

    def _tinh_luot(self, ai):
        with self._khoa:
            nay = time.strftime('%Y-%m-%d')
            if nay != self._ngay:
                self._dem, self._ngay = {}, nay
            if self._dem.get(ai, 0) >= MOI_NGAY:
                raise self.Loi(f'Hôm nay bạn đã tải lên đủ {MOI_NGAY} tệp. Mai tải tiếp', 429)
            self._dem[ai] = self._dem.get(ai, 0) + 1

    def kiem(self, d, ten):
        """→ (tên đủ đuôi, đuôi). Sai thì báo rõ phải làm gì."""
        goc, duoi = ten_sach(ten)
        if len(d) > TOI_DA:
            raise self.Loi(f'Tệp nặng {co(len(d))}, mức tối đa là {TOI_MB} MB mỗi tệp. Nén hoặc tách nhỏ rồi tải lại', 413)
        if not d:
            raise self.Loi('Tệp trống, chọn lại tệp')
        if duoi not in DUOI:
            raise self.Loi('Chỉ nhận tệp Word (.doc, .docx), Excel (.xls, .xlsx) và PDF')
        that = loai(d)
        if that == 'khoa':
            raise self.Loi('Tệp đang đặt mật khẩu mở nên không kiểm được nội dung. Bỏ mật khẩu rồi tải lại')
        if that == 'macro':
            raise self.Loi(_MACRO.format(DUOI[duoi]))
        if that != duoi:
            raise self.Loi(f'Nội dung bên trong không phải tệp {DUOI[duoi]} (.{duoi}). Mở tệp, lưu lại đúng loại rồi tải lên')
        return f'{goc}.{duoi}', duoi

    def ghi(self, thu_muc, d, ai):
        """Lưu nội dung đã qua kiem(), trả mã."""
        os.makedirs(thu_muc, mode=0o700, exist_ok=True)
        ma = hashlib.sha256(d).hexdigest()
        f = os.path.join(thu_muc, ma)
        if os.path.exists(f):
            return ma
        if shutil.disk_usage(thu_muc).free < O_TRONG:
            raise self.Loi('Ổ đĩa máy chủ sắp đầy nên tạm ngừng nhận tệp. Báo người quản trị dọn chỗ trống', 507)
        self._tinh_luot(ai)
        tam = f'{f}.{secrets.token_hex(4)}.tam'
        try:
            with os.fdopen(os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o600), 'wb') as t:
                t.write(d)
            os.replace(tam, f)
        except OSError:
            if os.path.exists(tam):
                os.remove(tam)
            if not os.path.exists(f):  # Windows: người khác vừa ghi xong đúng tệp này thì vẫn dùng được
                raise
        return ma

    def doc(self, thu_muc, ma):
        try:
            if not MA.fullmatch(ma or ''):
                raise OSError
            with open(os.path.join(thu_muc, ma), 'rb') as t:
                return t.read()
        except OSError:
            raise self.Loi('Không thấy tệp trên máy chủ. Báo người quản trị lấy lại từ bản sao lưu', 404) from None
