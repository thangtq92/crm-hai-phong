"""Số tiền trong Mục tiêu tính bằng triệu đồng. Đọc chữ người dùng gõ ("840tr", "0,84 tỷ", "840.000.000"), viết lại cho dễ đọc, nhận ra số gõ nhầm đơn vị.
Bản cho trình duyệt là MT.docTien ở js/mt-chung.js: hai bản phải cho cùng kết quả (kiem/mt_sau_kiem.py đối chiếu)."""
import re

from .nen import khong_dau

QUA_LON = 1_000_000  # triệu, tức một nghìn tỷ: chắc chắn là gõ đủ đồng vào ô tính bằng triệu
NGHI = 100_000       # triệu, tức một trăm tỷ: nên hỏi lại
_DV = {'ty': 1000, 'ti': 1000, 'trieu': 1, 'tr': 1, 'nghin': .001, 'ngan': .001, 'k': .001, 'dong': 1e-6, 'd': 1e-6, 'vnd': 1e-6}
_SO, _TEN_DV = r'\d+(?:[.,]\d+)*', '|'.join(sorted(_DV, key=len, reverse=True))
_CA = re.compile(rf'({_SO})(?:({_TEN_DV})(\d{{1,3}})?)?((?:{_SO})(?:{_TEN_DV}))?')
_TRONG_TEN = re.compile(r'(?<![\w.,])(\d+(?:[.,]\d+)*)\s*(ty|ti|trieu|tr)(?:\s?(\d{1,3}))?(?![\w%])')


def so(s):
    """'1.200' là một nghìn hai, '1,9' và '1.9' đều là một phẩy chín, '0.840' là không phẩy tám bốn."""
    for ngan in '.,':
        if re.fullmatch(rf'[1-9]\d{{0,2}}(\{ngan}\d{{3}})+([.,]\d+)?', s):
            s = s.replace(ngan, '')
    s = s.replace(',', '.')
    return float(s) if re.fullmatch(r'\d+(\.\d+)?', s) else None


def doc(s):
    """Số triệu, None nếu không đọc được. Không ghi đơn vị: từ một triệu trở lên là gõ đủ đồng, dưới đó là số triệu."""
    s = re.sub(r'\s+', '', khong_dau(str(s or '')))
    s = re.sub(r'(trieu|tr|ty|ti|nghin|ngan|k)(\d*)(dong|vnd|d)$', r'\1\2', s)  # "840 triệu đồng"
    m = _CA.fullmatch(s)
    v = so(m[1]) if m else None
    if v is None:
        return None
    if not m[2]:
        return None if m[4] else round(v / 1e6 if v >= 1e6 else v, 6)
    v *= _DV[m[2]]
    if m[3]:  # "1 tỷ 2" là 1,2 tỷ, "1 tỷ 200" là 1,2 tỷ, "1tr5" là 1,5 triệu
        v += float('0.' + m[3]) * _DV[m[2]]
    if m[4]:  # "1 tỷ 200 triệu"
        sau = doc(m[4])
        if sau is None:
            return None
        v += sau
    return round(v, 6)


def chu(v):
    """840 -> '840 triệu', 1200 -> '1,2 tỷ', 0.45 -> '450 nghìn'."""
    if v is None:
        return 'chưa có'
    a, dv, le = (v / 1000, 'tỷ', 2) if abs(v) >= 1000 else (v, 'triệu', 1) if abs(v) >= 1 or not v else (v * 1000, 'nghìn', 0)
    return f'{viet(a, le)} {dv}'


def viet(v, le=1):
    t = f'{round(v, le):,.{le}f}'.replace(',', ' ').replace('.', ',').replace(' ', '.')
    return re.sub(r',?0+$', '', t) if ',' in t else t


def la_tien(dv):
    return khong_dau(dv or '').strip() in ('trieu', 'tr', 'trieu dong', 'trd')


def nham_dong(v, dv):
    """Số này là gõ đủ đồng vào ô tính bằng triệu."""
    return v is not None and la_tien(dv) and abs(v) >= QUA_LON


def sua(v, dv):
    return round(v / 1e6, 3) if nham_dong(v, dv) else v


def trong_ten(ten):
    """Các số tiền (triệu) người đặt ghi ngay trong tên mục tiêu: 'Đạt 800tr' -> [800]."""
    kq = []
    for a, dv, them in _TRONG_TEN.findall(khong_dau(ten or '')):
        v = so(a)
        if v is not None:
            kq.append(round(v * _DV[dv] + (float('0.' + them) * _DV[dv] if them else 0), 3))
    return kq
