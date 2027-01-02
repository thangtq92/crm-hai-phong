"""Đọc ý một tin nhắc tên nhân sự AI: hỏi tình hình, hỏi để biết, giao việc, hay chưa rõ. Chỉ xét câu chữ, không đọc dữ liệu, không gọi AI. Nơi dùng: nv_ai_nghe.py.

Nguyên tắc: tạo nhầm một việc phiền hơn trả lời thừa một câu, nên chỉ coi là giao việc khi lời nhờ rõ ràng. Chưa rõ thì trả lời như câu hỏi, kèm một dòng cách giao việc."""
import re
import unicodedata

from .trao_doi import bo_dau

XET = 1000  # chỉ xét chừng này chữ đầu: ý nằm ở đầu tin, và phép tìm mẫu trên tin quá dài làm cả máy chủ phải chờ
HOI_NGAN, HOI_DAI = 40, 60  # câu hỏi ngắn hơn chừng này mới coi là hỏi tình hình
_TINH = re.compile(r'(toi|den) dau( roi)?\W*$|xong chua|dangx? lam gi|con (viec )?gi\b|sao roi|the nao roi')
_DAU = re.compile(r'^(bao cao )?(tinh hinh|tien do)\b')
_DONG_TU = r'(?:viet|lam(?! (?:sao|the nao|gi)\b)|tao|sua|them|gui|dung|soan|thiet ke|bo sung|chay|dang|duyet|lap|len|vex|cat|chinh|doi|kiem tra|ra soat|soat|tim|dich|tom tat|chuan bi|quay|chup|thay|xoa|rut|tong hop|nghien cuu|phan tich|chia|xep|cap nhat|ghep)'
_XUNG = r'(?:ban|em|anh|chi|toi|minh|doix|doi)'
# Từ bỏ dấu thì trùng từ khác nghĩa: thêm chữ x để phân biệt khi người gõ có dấu
_RO = {'đầu': 'daux', 'dấu': 'daux', 'dầu': 'daux', 'đậu': 'daux', 'đấu': 'daux', 'đang': 'dangx', 'đúng': 'dungx', 'đừng': 'dungx', 'dùng': 'dungx', 'dừng': 'dungx', 'đội': 'doix', 'đợi': 'doix', 'đời': 'doix', 'vẽ': 'vex', 'nhà': 'nhax', 'máy': 'mayx', 'ngày': 'ngayx', 'hãy': 'hayx', 'à': 'ax', 'hả': 'hax'}
# Mở đầu là lời giao: "viết...", "nhờ bạn sửa...", "tôi cần bạn làm...", "bạn có thể viết..."
_MO_GIAO = re.compile(rf'^(?:(?:{_XUNG}|oi|hayx?|nho|giup|can|phai|lam on|vui long|co the|ok|oke|roi|gio|hom nay|ngayx? mai|muon|cho)[\s,]+)*{_DONG_TU}\b')
_CAN = re.compile(r'\bcan (?:co |them |gap )*(?:\d+|mot|hai|ba|bon|nam|vai|bai|video|anh|kich ban|ke hoach|banner)\b')  # "tôi cần ba bài về kho"
_NHO = re.compile(rf'(?<!co )\bgiup\b|\bgiup {_XUNG}\b|\bnho {_XUNG}\b|\bcho (?:toi|minh|em|anh|chi|doi)\b(?! hoi| biet| xin hoi)')
_NHE = re.compile(r'\b(?:nhe|nha|di|voi)\W*$')
_CO_LAM = re.compile(rf'\b{_DONG_TU}\b')
_MO_HOI = re.compile(rf'^(?:(?:{_XUNG}|oi|a)[\s,]+)*(?:theo {_XUNG}\b|theo moi nguoi|co nen|co phai|tai sao|vi sao|sao lai|lam sao|lam the nao|giai thich|khi nao|bao gio|bao lau|cho (?:{_XUNG} |)(?:hoi|biet)|hoi (?:chut|cai|ti)|lieu )')
_TU_HOI = re.compile(r"""\b(?:tai\ sao|vi\ sao|la\ gi|(?:nhu\ )?the\ nao|nhu\ nao|ra\ sao|lam\ sao|bao\ nhieu|bao\ lau|bao\ gio|bao\ xa|khi\ nao|luc\ nao|may\ (?:gio|bai|chu|phut|giay|canh|buoc|phan|tu|lan|ngayx?|trang|anh|mau|tieng)
    |co\ nen|nen\ .{1,60}\b(?:hay|khong|gi|sao|nao|dau)|khac\ (?:gi|nhau)|cach\ nao|cai\ nao|loai\ nao|mau\ nao|kenh\ nao|nghi\ (?:sao|gi)|y\ kien|nghia\ la|de\ lam\ gi|o\ dau|tu\ dau|vao\ dau|can\ (?:nhung\ )?gi|duoc\ (?:nhung\ )?gi|cho\ ai|ai\ (?:duyet|lam|viet|dang|sua|phu\ trach)|do\ dau
    |co\ (?!the\b)[^?]{1,40}\bkhong|co\ the\ [^?]{1,40}\bbao|tot\ hon|hay\ hon|(?:hoi|noi|viet|lam|hoc)\ gi|hay\ [^?]+(?=\?)|hay\ [^?]{1,40}\bthi)\b""", re.X)
_VO_HAI = re.compile(r'\b(?:the nao|sao|gi|nao|luc nao|khi nao|bao nhieu) cung (?:duoc|on|tot)\b')  # "thế nào cũng được" không phải hỏi
_LICH_SU = re.compile(r'\b(?:co )?(?:duoc|dc|on) (?:khong|ko|chu|chua)(?: (?:a|ban|em|anh|chi|nhi|nhe))?\W*$')  # đuôi lịch sự "được không?"
_DUOI_HOI = re.compile(r'(?:\?|\b(?:khong|ko|chua|duoc chu|nhi|(?<!\d )sao|gi|nao|dau))\W*$')
_HOI_CHAC = re.compile(rf'\b(?:ax|hax|chua)(?: (?:{_XUNG}|a|nhe|nhi|vay|the))*\W*$')  # "xong chưa em", "lên chưa nhé", "viết bài mới à"
_CHU_DE = re.compile(r'\bve\b|:|["“]|\bten la\b')
_BAI = r'\b(?:bai(?: viet| dang)?|video|clip|kich ban|reels|shorts|infographic|slide)(?: (?:ngan|moi))?'
# Chữ hỏi đứng ngay sau tên thứ cần làm thì là đề bài: "Viết bài tại sao nên dùng phần mềm kho", "Viết bài giải thích tồn kho là gì"
_DE_BAI = re.compile(rf'{_BAI} (?:(?:tai|vi) sao (?:\w+ ){{0,5}}(?:nen|can|phai)\b(?!.*\b(?:the|vay|nhi|khong|ko|chua)\W*$)|(?:giai thich|huong dan)\b.*\bla gi\W*$)')
_DE_HOI = re.compile(rf'{_BAI} (?:de )?(?:tra loi|giai dap|giai thich|huong dan|(?:tai|vi) sao)\b')  # có thể là đề bài, có thể là hỏi về chính việc đó
_O_DONG = re.compile(r'\n[^\n:]{2,40}:\s*\S')  # lời giao có dòng "Tên ô: nội dung"


def y_dinh(chu):
    """'tinh_hinh' | 'hoi' | 'giao' | 'chua_ro'."""
    c = bo_dau(re.sub(r'\w+', lambda m: _RO.get(m[0].lower(), m[0]), unicodedata.normalize('NFC', chu))).strip()
    if _O_DONG.search(c):
        return 'giao'
    c = c[:XET]
    c = ' '.join(_VO_HAI.sub(' ', re.sub(r'\([^)]*\)', ' ', c)).split())
    if len(c) <= HOI_DAI and _TINH.search(c) or len(c) < HOI_NGAN and _DAU.search(c):
        return 'tinh_hinh'
    if _MO_HOI.search(c) or _HOI_CHAC.search(c):
        return 'hoi'
    giao, tu, hoi = bool(_MO_GIAO.search(c)), _TU_HOI.search(c), bool(_DUOI_HOI.search(c))
    if _NHO.search(c) and (giao or _CO_LAM.search(c)):  # nhờ thẳng, dù viết dạng hỏi
        return 'chua_ro' if tu and hoi and not _LICH_SU.search(c) else 'giao'
    if not giao:
        return 'hoi' if tu or hoi else 'giao' if _CAN.search(c) or _CO_LAM.search(c) and _NHE.search(c) else 'chua_ro'
    if tu and tu[0].startswith('co ') and not hoi:  # "... có phần mềm thì không lo ..."
        return 'chua_ro'
    if tu:
        if '?' not in c and _DE_BAI.search(c) and len(_TU_HOI.findall(c)) == 1:
            return 'giao'
        if _DE_HOI.search(c):
            return 'chua_ro'
        d = _CHU_DE.search(c)
        return 'hoi' if not d or d.start() > tu.start() else 'chua_ro' if hoi or '?' in c else 'giao'  # "Viết bài về vì sao cần quản lý kho": chữ hỏi nằm trong đề bài
    if hoi and not _NHE.search(c):
        return 'hoi' if len(_LICH_SU.sub('', c).split()) <= 3 else 'chua_ro'  # "Bạn viết bài được không?" là hỏi khả năng
    return 'giao'
