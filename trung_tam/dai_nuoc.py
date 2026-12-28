"""Địa chỉ mạng này ở nước nào. Đọc tệp dai-nuoc.dat do ban-cat/dai-viet-nam.py làm ra từ bảng cấp địa chỉ công khai của APNIC (châu Á, Thái Bình Dương).
Tìm nhị phân trong mảng số, nhớ kết quả. Không gọi ra ngoài. Tệp thiếu, hỏng hay bị sửa thì CO = None: phần chặn theo nước tự tắt, không chặn nhầm ai.

Tệp: gzip của JSON {ngay, nuoc: [mã], v4: [[bắt đầu, số địa chỉ, thứ tự mã]...], v6: [[64 bit đầu, số dải /64, thứ tự mã]...], dau: sha256 phần còn lại}."""
import gzip
import hashlib
import ipaddress
import json
import logging
import os
import threading
from array import array
from bisect import bisect_right

TEP = os.environ.get('HP_DAI_NUOC') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dai-nuoc.dat')
NHO_TOI_DA = 4096
TRONG, NHA, NGOAI = 'trong', 'nha', 'ngoai'  # trong nước, mạng nội bộ, ngoài nước (hoặc không rõ)
TEN = {'VN': 'Việt Nam', 'CN': 'Trung Quốc', 'HK': 'Hồng Kông', 'TW': 'Đài Loan', 'MO': 'Ma Cao', 'JP': 'Nhật Bản', 'KR': 'Hàn Quốc', 'KP': 'Triều Tiên', 'SG': 'Singapore', 'IN': 'Ấn Độ', 'ID': 'Indonesia', 'TH': 'Thái Lan',
       'MY': 'Malaysia', 'PH': 'Philippines', 'KH': 'Campuchia', 'LA': 'Lào', 'MM': 'Myanmar', 'BD': 'Bangladesh', 'PK': 'Pakistan', 'LK': 'Sri Lanka', 'NP': 'Nepal', 'AU': 'Úc', 'NZ': 'New Zealand', 'MN': 'Mông Cổ', 'AF': 'Afghanistan'}
_NOI_BO = [ipaddress.ip_network(n) for n in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '100.64.0.0/10', '169.254.0.0/16', '127.0.0.0/8', '::1/128', 'fc00::/7', 'fe80::/10')]  # chỉ đúng các dải này là mạng nội bộ; 0.0.0.0 và dải để dành thì coi như người lạ
_nho, _khoa = {}, threading.Lock()


def dau(d):
    """Dấu của nội dung, để tệp chép thiếu hay bị sửa tay thì không dùng."""
    return hashlib.sha256(json.dumps([d['ngay'], d['nuoc'], d['v4'], d['v6']], separators=(',', ':')).encode()).hexdigest()


def _bang(ds, kieu, so):
    a, b, c = array(kieu), array(kieu), array('B')
    truoc = -1
    for bd, dai, i in ds:
        if not (truoc < bd and dai > 0 and 0 <= i < so):
            raise ValueError('dải chồng nhau hoặc sai thứ tự')
        truoc = bd + dai - 1
        a.append(bd)
        b.append(truoc)
        c.append(i)
    return a, b, c


def nap(tep=None):
    """Đọc tệp vào bộ nhớ. Trả bảng hoặc None; không bao giờ làm phần mềm ngừng chạy."""
    global CO, LOI
    tep = tep or TEP
    try:
        with gzip.open(tep) as f:
            d = json.loads(f.read(50_000_000))
        if d['dau'] != dau(d) or 'VN' not in d['nuoc']:
            raise ValueError('sai dấu kiểm')
        CO, LOI = dict(ngay=str(d['ngay'])[:10], nuoc=d['nuoc'], v4=_bang(d['v4'], 'L' if array('L').itemsize == 8 else 'Q', len(d['nuoc'])), v6=_bang(d['v6'], 'Q', len(d['nuoc']))), ''
    except FileNotFoundError:
        CO, LOI = None, 'Chưa có tệp dải địa chỉ Việt Nam'
    except Exception as e:  # noqa: BLE001 - tệp hỏng kiểu nào cũng chỉ tắt phần này
        CO, LOI = None, 'Tệp dải địa chỉ bị hỏng, cần làm lại'
        logging.warning('Không đọc được tệp dải địa chỉ: %s', type(e).__name__)
    with _khoa:
        _nho.clear()
    return CO


def _tim(bang, so):
    a, b, c = bang
    i = bisect_right(a, so) - 1
    return CO['nuoc'][c[i]] if i >= 0 and so <= b[i] else ''


def chuan(ip):
    """Đối tượng địa chỉ, IPv4 bọc trong IPv6 (::ffff:1.2.3.4) đổi về IPv4. None nếu không phải địa chỉ."""
    try:
        a = ipaddress.ip_address(str(ip).partition('%')[0])
    except ValueError:
        return None
    return a.ipv4_mapped or a if a.version == 6 else a


def nuoc(ip):
    """(loại, mã nước). Mã rỗng khi không có trong bảng: APNIC chỉ biết châu Á, Thái Bình Dương."""
    if (kq := _nho.get(ip)) is not None:
        return kq
    a = chuan(ip)
    if a is None:
        kq = NGOAI, ''
    else:
        ma = _tim(CO['v4'], int(a)) if a.version == 4 else _tim(CO['v6'], int(a) >> 64)
        kq = (TRONG, ma) if ma == 'VN' else (NHA, '') if not ma and any(a in n for n in _NOI_BO) else (NGOAI, ma)
    with _khoa:
        if len(_nho) >= NHO_TOI_DA:
            for k in list(_nho)[:NHO_TOI_DA // 4]:
                del _nho[k]
        _nho[ip] = kq
    return kq


def ten(ma):
    return TEN.get(ma, f'nước mã {ma}') if ma else 'nước ngoài'


CO, LOI = None, ''
nap()
