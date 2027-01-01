"""Lọc chữ trong nhóm chat trước khi gửi cho AI bên ngoài (nv_ai_noi.py). Nguyên tắc: che được thì che, không chắc đã sạch thì bỏ cả tin, không gửi.

Che: tên khách, tên dự án, tên khách thuê, tên nhân viên (thay bằng vai), số điện thoại, email, khóa, mật khẩu, đường dẫn, dãy số dài.
Không gửi cả tin: địa chỉ, lương, doanh thu, giá vốn, lãi, chấm công, công nợ có kèm số, mật khẩu không tách ra được, lời khách chép lại.
Giới hạn đã biết: tên khách viết thường toàn bộ mà không có trong dữ liệu Trung tâm thì máy không nhận ra."""
import re
import unicodedata

from . import nen, yc_tu_xa
from .trao_doi import NHAC, bo_dau

KHACH, NV, NGUOI, DU_AN = '[khách]', '[nhân viên]', '[tên người]', '[dự án]'
HO = set('nguyen tran le pham hoang huynh phan vu vo dang bui do ho ngo duong ly dinh doan trinh mai dao luong truong ha cao ta to chau thai lam phung quach vuong tong kieu nghiem trieu luu la kim chu tu thach'.split())
XUNG = set('anh chị em cô chú bác ông bà bạn khách sếp cụ dì cậu mợ thím'.split())
_TU = re.compile(r'[^\W_]+')
_THEM = ((re.compile(r'(?i)\b(?:https?://|www\.)\S+'), '[đường dẫn]'),
         (re.compile(r'(?i)(?<![a-z0-9])(?:sk|hp[a-z]|gh[opsur]|xox[a-z]|github_pat|glpat)[-_][\w-]{4,}'), '[khóa]'),
         (re.compile(r'(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{24,}'), '[khóa]'),
         (re.compile(r'(?<!\d)\+?\d(?:[ .,()-]{0,2}\d){7,}(?!\d)'), '[số dài]'))
_TIEN = re.compile(r'\b(doanh ?(thu|so)|gia von|loi nhuan|lai (gop|rong|that)|thu nhap|cham cong|cong no|(bang|tra|tinh|muc|tien|ung) luong)\b')
_LUONG = re.compile(r'(?i)\blương\b')
_KIN = re.compile(r'\b(mat khau|password|passwd|otp|ma dang nhap|ma xac (minh|thuc)|cccd|cmnd|can cuoc|so tai khoan|stk)\b')
_NHA = re.compile(r'\b(dia chi|so nha|ngo|ngach|hem)\b.{0,40}\d|\d[\w/]*,? (duong|pho|ngo|ngach|hem)\b')
_NOI = re.compile(r'(?i)\b(?:đường|phố|phường|quận|huyện|xã|thôn|ấp|tổ dân phố)\s+(\w)')
_LOI_KHACH = re.compile(r'\bkhach\b[^.\n]{0,40}\b(nhan|noi|bao|tra loi|viet|phan hoi)\b[^.\n]{0,12}[:"“]')
_SOT = re.compile(r'@|\bgmail\b|\d(?:\W?\d){7,}', re.I)


def _gap(s):
    """Bỏ dấu mà giữ nguyên độ dài, để vị trí trong chữ gốc không lệch."""
    return ''.join((bo_dau(c) or ' ')[:1] for c in s)


def _ten_bang(d, cau):
    return [r[0] for r in d.execute(cau) if r[0]]


def bang(d):
    """Các tên đang có ở Trung tâm: {từ đầu đã bỏ dấu: [(các từ, chữ thay)]}, và tên gọi một từ viết đúng dấu. Đọc một lần cho cả câu hỏi."""
    from .nv_ai import VAI
    from .nen import VAI as VAI_HT
    nhom, mot = {}, {}

    def them(ten, thay, rieng=False):
        tu = _TU.findall(unicodedata.normalize('NFC', ten))
        if len(tu) > 1:
            k = tuple(_gap(t.lower()) for t in tu)
            nhom.setdefault(k[0], []).append((k, thay))
        if tu and (len(tu) == 1 or rieng) and len(tu[-1]) > 1:
            mot[tu[-1][:1].upper() + tu[-1][1:].lower()] = thay
    for r in d.execute("SELECT ten,ai,vai_he_thong v FROM tai_khoan"):
        them(r['ten'].partition(' (')[0], VAI.get(r['ai'], NV) if r['ai'] else f"[{VAI_HT.get(r['v'], 'nhân viên').lower()}]", not r['ai'])
    for cau in ("SELECT DISTINCT ten FROM kw_khach", "SELECT ten FROM khach_thue", "SELECT ten FROM gt_khach", "SELECT ten FROM gt_dt"):
        if d.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (cau.split()[-1],)).fetchone():
            for ten in _ten_bang(d, cau):
                them(ten, KHACH, cau.endswith('kw_khach'))
    for ten in _ten_bang(d, 'SELECT ten FROM du_an'):
        them(ten, DU_AN)
    for ds in nhom.values():
        ds.sort(key=lambda r: -len(r[0]))  # tên dài khớp trước
    return nhom, mot


def _che_ten(chu, b):
    nhom, mot = b
    tu = list(_TU.finditer(chu))
    gap = [_gap(t[0].lower()) for t in tu]
    hoa = [t[0][:1].isupper() for t in tu]
    lien = [i + 1 < len(tu) and not chu[tu[i].end():tu[i + 1].start()].strip(' \t') for i in range(len(tu))]  # từ sau đứng liền, không có dấu câu ở giữa
    ra, den, i = [], 0, 0

    def het(i):
        """Từ cuối của chuỗi chữ hoa bắt đầu ở i, tối đa năm từ."""
        j = i
        while lien[j] and hoa[j + 1] and j - i < 4:
            j += 1
        return j
    while i < len(tu):
        j, thay = None, ''
        for k, t in nhom.get(gap[i], ()):
            if tuple(gap[i:i + len(k)]) == k:
                j, thay = i + len(k) - 1, t
                break
        if j is None and tu[i][0] in mot:
            j, thay = i, mot[tu[i][0]]
        if j is None and hoa[i] and (gap[i] in HO and het(i) > i or i and lien[i - 1] and tu[i - 1][0].lower() in XUNG):
            j, thay = het(i), NGUOI
        if j is None:
            i += 1
            continue
        ra += [chu[den:tu[i].start()], thay]
        den, i = tu[j].end(), j + 1
    return ''.join(ra) + chu[den:]


def loc(chu, b, ten_tk=None):
    """Chữ đã che, hoặc None khi không dám chắc đã sạch: nơi gọi phải bỏ tin đó. b: bang(d). ten_tk: {mã tài khoản: chữ thay cho lời nhắc tên}."""
    chu = NHAC.sub(lambda m: f' {(ten_tk or {}).get(m[1], "[người trong nhóm]")} ', chu or '')
    chu = yc_tu_xa.che(chu)
    for mau, thay in _THEM:
        chu = mau.sub(thay, chu)
    co_so = bool(re.search(r'\d', chu))
    gap = ' '.join(_gap(chu.lower()).split())
    if co_so and (_TIEN.search(gap) or _LUONG.search(chu)) or _KIN.search(gap) or _NHA.search(gap) or any(c.isupper() or c.isdigit() for c in _NOI.findall(chu)) or _LOI_KHACH.search(gap):
        return None
    chu = _che_ten(chu, b)
    return None if _SOT.search(chu) else chu.translate({60: '(', 62: ')'}).strip()
