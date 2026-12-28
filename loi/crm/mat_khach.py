"""Luật đóng khách: khách từ chối hoặc thôi chăm thì phải có một lý do trong danh sách của dự án (khai ở "ly_do").

Mọi đường đóng khách đi qua rules.chan_lien_he và rules.doi_trang_thai, hai hàm đó gọi dong(). Chỉ đường nạp dữ liệu từ ngoài (nap=True) được để trống.
Lưu ở hồ sơ khách: lost_reason (lý do), dong_ghi (chữ ghi thêm khi chọn Khác), dong_luc (lúc đóng). Khách đóng trước khi có luật này thì dong_luc trống.
"""
from .core import LY_DO, Loi, bay_gio, chuoi

DONG = ('Không nhu cầu', 'Từ chối liên hệ')  # Sai số không phải mất khách: bản thân nó đã là lý do
KHAC = 'Khác'
CHON = [*LY_DO, *([] if KHAC in LY_DO else [KHAC])]
CHUA_GHI = 'Chưa ghi lý do'  # đóng từ trước khi bắt buộc chọn
CHUA_CO = 'Chưa có lý do'    # nạp từ ngoài vào đã là khách từ chối


def doc(v):
    """Lý do người dùng gửi lên. Không có trong danh sách thì báo."""
    s = chuoi(v, 100)
    if s not in CHON:
        raise Loi('Chọn một lý do vì sao khách dừng')
    return s


def dong(ly_do, ghi='', nap=False):
    """Các cột cần ghi vào hồ sơ khi đóng khách."""
    if nap and not ly_do:
        return dict(dong_luc=bay_gio(), dong_ghi='')
    s = doc(ly_do)
    return dict(lost_reason=s, dong_luc=bay_gio(), dong_ghi=chuoi(ghi, 200) if s == KHAC else '')


def chu(o, them=''):
    """Câu ghi vào lịch sử khách. o: kết quả của dong()."""
    s = o.get('lost_reason', '')
    if not s:
        return f'{them} ({CHUA_CO.lower()})' if them else CHUA_CO
    s += f": {o['dong_ghi']}" if o['dong_ghi'] else ''
    return s if not them or them == s else them if them.startswith(s) else f'{s}. {them}'
