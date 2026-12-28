"""Tách tin của sale thành từng câu và che phần nhận ra khách, để câu được bày cho cả đội xem.

Dùng lại ai_chat.che (số điện thoại, email, dòng địa chỉ, tên khách viết hoa) rồi siết thêm, vì phần đó viết cho một hội thoại gửi đi rồi thôi:
tên ngắn (Hà, Vy), tên viết thường, tên người nhận khác tên Facebook, mã đơn, mã vận đơn, số tài khoản, đường dẫn đều chưa che.
Câu dính số, địa chỉ, mã thì bỏ hẳn chứ không che: phần còn lại cũng không dạy được gì."""
import re
import unicodedata

from .core import bo_dau, bo_dau_cau
from .nguon import ai_chat

KHACH, SALE = '[Tên KH]', '[Tên Sale]'  # cùng thẻ với kịch bản, App.dienLoi tự điền
IT_TU, NHIEU_TU, DAI = 4, 40, 300

_CAT = re.compile(r'\n+|(?<=[.!?…])\s+')
_DAU_DONG = re.compile(r'^[\s\-+*•>=~_.,:;]+')
_BO = re.compile(r'\[(?:số điện thoại|địa chỉ|email)\]')
_LINK = re.compile(r'https?:|www\.|\w\.(?:com|vn|net|me|ly|shop)(?!\w)', re.I)
_SO_LIEN = re.compile(r'\d{5,}|(?:\d[\s.\-]?){8,}\d|#\s?\w*\d{2,}')
_MA_LIEN = re.compile(r'(?<!\w)(?=\w*\d)(?=\w*[a-z])\w{8,}(?!\w)')  # so trên chữ đã bỏ dấu
_MA_DON = re.compile(r'(?<!\w)(?:don|bill|van don)(?: hang)?(?: so| ma)?\s*[:#]?\s*(?=\w*\d{3})\w+')
_NHA = re.compile(r'(?<!\w)(?:so nha|ngo|ngach|hem|thon|xom|duong|phuong|quan|huyen|chung cu|toa) \w*\d')

_XUNG = 'chị|anh|cô|chú|bác|bạn|ông|bà|mẹ|c|a|khách|em'
_GOI = re.compile(rf'(?<!\w)({_XUNG})(\s+(?:tên là|tên|là))?\s+(\w+)((?:\s+\w+){{0,3}})', re.I)
_OI = re.compile(rf'(?<!\w)({_XUNG})\s+\w+(?:\s+\w+)?(?=\s+ơi(?!\w))', re.I)
_TU = re.compile(r'\w+')
_HO = {'Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Huỳnh', 'Phan', 'Vũ', 'Võ', 'Đặng', 'Bùi', 'Đỗ', 'Hồ', 'Ngô', 'Dương', 'Lý', 'Đinh', 'Trịnh', 'Đoàn', 'Lương', 'Đào', 'Mai', 'Tạ', 'Hà', 'Cao', 'Lưu', 'Tô', 'Nguyen', 'Tran', 'Pham'}
_DAT = re.compile(r'Hà (?:Nội|Nam|Tĩnh|Giang|Đông)(?!\w)')  # tên đất, không phải họ tên
_KHONG_TEN = {'size', 'zalo', 'facebook', 'shopee', 'cod', 'ship', 'inbox', 's', 'm', 'l', 'xl', 'xxl', 'sz'}


def _hoa(w):
    return w[0].isupper() and not any(ch.isdigit() for ch in w) and bo_dau(w) not in _KHONG_TEN


def _sach_hinh(s):
    """Bỏ biểu tượng cảm xúc và ký tự lạ, gộp khoảng trắng."""
    return ' '.join(''.join(ch for ch in s if unicodedata.category(ch)[0] in 'LNPZ' or ch in '%+=$').split())


def _che_ten(s, rieng, hoa=True):
    """rieng: các chữ trong tên khách của hội thoại này, đã bỏ dấu."""
    def goi(m):
        xung, tu = m[1], [m[3], *m[4].split()]
        n = 0
        while n < len(tu) and (hoa and _hoa(tu[n]) or bo_dau(tu[n]) in rieng):
            n += 1
        if not n:
            return m[0]
        return ' '.join([xung + (m[2] or ''), SALE if xung.lower() == 'em' else KHACH, *tu[n:]])

    def ho(ds):
        """Họ tên viết liền nhau: từ hai chữ hoa trở lên, chữ đầu là một họ."""
        ra, i, cuoi = [], 0, 0
        while i < len(ds):
            j = i
            if ds[i][0] in _HO and not _DAT.match(s, ds[i].start()):
                while j < len(ds) and _hoa(ds[j][0]) and (j == i or s[ds[j - 1].end():ds[j].start()].isspace()):
                    j += 1
            if j - i >= 2:
                ra += [s[cuoi:ds[i].start()], KHACH]
                cuoi = ds[j - 1].end()
                i = j
            else:
                i += 1
        return ''.join([*ra, s[cuoi:]])
    if hoa:
        s = ho(list(_TU.finditer(s)))
    s = _GOI.sub(goi, s)
    return _OI.sub(lambda m: f'{m[1]} {SALE if m[1].lower() == "em" else KHACH}', s)


def _dinh(s):
    """Câu còn số, mã, đường dẫn, địa chỉ hay email."""
    t = bo_dau(s)
    return bool(_BO.search(s) or _LINK.search(s) or _SO_LIEN.search(t) or _MA_LIEN.search(t) or _MA_DON.search(t) or _NHA.search(t))


def tach(chu, ten=()):
    """Các câu đã che của một tin, câu nào còn dính thông tin riêng thì bỏ. ten: mọi tên đã biết của khách này (Facebook, hồ sơ, người nhận)."""
    ten = [unicodedata.normalize('NFC', t).strip() for t in ten if t and t.strip()]
    chu = unicodedata.normalize('NFC', chu)
    for t in ten or ['']:
        chu = ai_chat.che(chu, t)
    rieng, du = {w for t in ten for w in bo_dau_cau(t).split()}, [t for t in map(bo_dau_cau, ten) if ' ' in t]
    ra = []
    for s in _CAT.split(chu.replace('[khách]', KHACH)):
        s = _DAU_DONG.sub('', _sach_hinh(s))
        if not s or len(s) > DAI or s.isupper() or _dinh(s):  # viết hoa cả câu thì không nhận ra tên
            continue
        s = _che_ten(s, rieng)
        khoa = f' {bo_dau_cau(s)} '
        if any(f' {t} ' in khoa for t in du) or not IT_TU <= len(_TU.findall(re.sub(r'\[[^\]]*\]', '', s))) <= NHIEU_TU:
            continue
        ra.append(s)
    return ra


def con_rieng(chu):
    """Chữ người duyệt gõ còn tên riêng, số điện thoại, địa chỉ, mã đơn hay đường dẫn."""
    chu = unicodedata.normalize('NFC', chu)
    s = ai_chat.che(chu)
    return s != chu.replace('<', '‹').replace('>', '›') or _dinh(s) or _che_ten(s, set(), not s.isupper()) != s
