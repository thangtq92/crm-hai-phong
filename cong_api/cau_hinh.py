"""Cấu hình đọc từ biến môi trường. Thiếu hay sai thì dừng kèm câu nói rõ biến nào, không in giá trị."""
import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit


class SaiCauHinh(Exception):
    pass


def lay_khoa(ten, bat_buoc=True):
    """Khóa dạng hex, ít nhất 32 byte. Nơi duy nhất đọc khóa."""
    v = os.environ.get(ten, '')
    if not v and not bat_buoc:
        return b''
    if not re.fullmatch(r'(?:[0-9a-fA-F]{2}){32,}', v):
        raise SaiCauHinh(f'{ten} phải là ít nhất 64 chữ số hex')
    return bytes.fromhex(v)


@dataclass(frozen=True, repr=False)  # không repr: in cấu hình ra nhật ký thì không lộ khóa
class CauHinh:
    khoa: bytes
    webhook: bytes
    du_lieu: str
    crm: tuple
    cong: int
    thu: bool


def doc():
    """Cho cả dịch vụ và lệnh quản lý. Việc có được khởi động hay không thì chay.py xét riêng."""
    du_lieu = os.environ.get('HP_CONG_API_DU_LIEU', '')
    if not os.path.isabs(du_lieu):
        raise SaiCauHinh('HP_CONG_API_DU_LIEU phải là đường dẫn đầy đủ tới thư mục kho của cổng')
    try:
        u, cong = urlsplit(os.environ.get('HP_CONG_API_CRM') or 'http://127.0.0.1:8686'), int(os.environ.get('HP_CONG_API_PORT') or 8690)
        crm = (u.hostname, u.port or 80)
    except ValueError:
        raise SaiCauHinh('HP_CONG_API_CRM hoặc HP_CONG_API_PORT chưa đúng') from None
    if u.scheme != 'http' or crm[0] not in ('127.0.0.1', '::1') or u.path not in ('', '/') or u.username or not 0 < cong < 65536:
        raise SaiCauHinh('HP_CONG_API_CRM chỉ nhận địa chỉ trong máy này, dạng http://127.0.0.1:8686')
    return CauHinh(lay_khoa('HP_CONG_API_KHOA'), lay_khoa('HP_CONG_API_WEBHOOK', False), du_lieu, crm, cong, os.environ.get('HP_CONG_API_THU') == '1')
