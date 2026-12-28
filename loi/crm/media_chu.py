"""Phòng Media: đếm âm tiết khi đọc thành tiếng, tách câu, tìm từ, tìm đoạn trùng. Dùng cho media_soi và media_chang."""
import re

from .core import bo_dau, bo_dau_cau
from .marketing import _gon as gon

_DON_VI = {'%': 2, 'k': 1, 'đ': 1, '₫': 1, 'vnd': 2, 'kg': 1, 'g': 1, 'gr': 1, 'l': 1, 'ml': 2, 'm': 1, 'cm': 1, 'mm': 2, 'km': 1, 'm2': 2, 'm²': 2, 'm3': 2, 'm³': 2, 'h': 1, 's': 1, 'c': 1, 'kw': 2, 'kn': 2, 'tr': 1, 'x': 1, '°c': 2, '°': 1}
_TU = re.compile(r'\d[\d.,]*\d|\d|[^\W\d_]+|[%₫°²³]')


def _nhom(n):
    """Số âm tiết của một nhóm ba chữ số: 250 -> hai trăm năm mươi -> 4."""
    tram, chuc, le = n // 100, n // 10 % 10, n % 10
    return 2 * bool(tram) + (0 if not n % 100 else 1 + bool(tram) if not chuc else (1 if chuc == 1 else 2) + bool(le))


def _doc_so(s):
    if re.fullmatch(r'\d{1,3}([.,]\d{3})+', s):
        nguyen, le = re.sub(r'\D', '', s), ''
    else:
        nguyen, _, le = s.replace('.', ',').partition(',')
    le = re.sub(r'\D', '', le)
    if len(nguyen) >= 9 and nguyen[0] == '0' or len(nguyen) > 12:
        return len(nguyen) + len(le)  # số điện thoại, mã dài: đọc từng chữ số
    n, dem, bac = int(nguyen or 0), 0, 0
    if not n:
        dem = 1
    while n:
        if n % 1000:
            dem += _nhom(n % 1000) + bool(bac)
        n, bac = n // 1000, bac + 1
    return dem + (1 + len(le) if le else 0)


def _doc_tu(t):
    """Một từ chữ cái. Tiếng Việt mỗi từ một âm tiết; tiếng Anh đếm theo cụm nguyên âm; viết tắt đọc từng chữ."""
    k = bo_dau(t)
    cum = re.findall(r'[aeiouy]+', k)
    if not cum:
        return len(k) if len(k) <= 6 else 1
    if len(cum) > 1 and re.search(r'[^aeiouy]e$', k) and k == t.lower():
        cum.pop()  # e câm cuối từ tiếng Anh: size, online
    return len(cum)


def am_tiet(chu):
    """Số âm tiết khi đọc thành tiếng. Phần trong [ngoặc vuông] là ghi chú diễn xuất, không đếm."""
    s, dem, truoc_so = re.sub(r'\[[^\]]*\]', ' ', str(chu or '')), 0, False
    for m in _TU.finditer(s):
        t = m.group()
        if t[0].isdigit():
            dem, truoc_so = dem + _doc_so(t), True
            continue
        lien = truoc_so and t.lower() in _DON_VI and (t in '%₫°' or s[m.start() - 1:m.start()] in ' 0123456789' and len(t) <= 3)
        dem += _DON_VI[t.lower()] if lien else 1 if t in '%₫°²³' else _doc_tu(t)
        truoc_so = False
    return dem


def tach_cau(chu):
    """Tách một đoạn lời thành từng câu, giữ dấu câu. Dòng bắt đầu bằng mốc giờ kiểu 0:12 thì bỏ mốc."""
    kq = []
    for dong in str(chu or '').splitlines():
        dong = re.sub(r'^\s*[\[(]?\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?[\])]?\s*(?:-->?\s*[\d:.,]+)?[\s\-]*', '', dong)
        kq += [c.strip() for c in re.split(r'(?<=[.!?…])\s+', dong) if c.strip()]
    return kq


def mau_tu(ds):
    """Biểu thức tìm bất kỳ từ nào trong danh sách, trọn từ, chạy trên chữ đã qua gon()."""
    return re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(gon(t)) for t in sorted(ds, key=len, reverse=True)) + r')(?!\w)') if ds else re.compile(r'(?!)')


def nhom_dau(chu, cac_nhom):
    """Đoạn chữ nhắc tới những nhóm nỗi đau nào: [(số nhóm, từ tìm thấy)]."""
    s = gon(chu)
    return [(i, m.group()) for i, ds in enumerate(cac_nhom) if (m := mau_tu(ds).search(s))]


def trung(cac_doan, mau, dai=7, bo=''):
    """Đoạn dài từ `dai` âm tiết trở lên giống hệt mẫu: [(số thứ tự đoạn bắt đầu, chữ trùng)]. Nối qua ranh giới đoạn, vì người chép hay ngắt cảnh khác đi."""
    khoa, goc, doan = [], [], []
    for i, chu in enumerate(cac_doan):
        for t in str(chu or '').split():
            for k in bo_dau_cau(t).split():
                khoa.append(k), goc.append(t), doan.append(i)
    co = set()
    for m in mau:
        tu = bo_dau_cau(m).split()
        co.update(tuple(tu[i:i + dai]) for i in range(len(tu) - dai + 1))
    if not co:
        return []
    kq, i, bo = [], 0, bo_dau_cau(bo)
    while i <= len(khoa) - dai:
        if tuple(khoa[i:i + dai]) not in co:
            i += 1
            continue
        j = i + 1
        while j <= len(khoa) - dai and tuple(khoa[j:j + dai]) in co:
            j += 1
        het = j + dai - 1
        if ' '.join(khoa[i:het]) not in bo:
            kq.append((doan[i], ' '.join(g for n, g in enumerate(goc[i:het]) if not n or goc[i + n - 1] is not g)))
        i = het
    return kq
