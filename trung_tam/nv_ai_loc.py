"""Lọc chữ trong nhóm chat trước khi gửi cho AI bên ngoài (nv_ai_noi.py). Nguyên tắc: thà không gửi còn hơn lọt. Chốt sau lượt soát bảo mật 02/01/2027.

Không gửi cả tin khi có: khách, số tiền, lương, thưởng, doanh thu, nợ, mật khẩu, wifi, mã đăng nhập, khóa, số điện thoại kể cả viết bằng chữ, email, đường dẫn, zalo, fb, địa chỉ, giao hàng, biển số, bệnh lý, công ty của ai, gọi anh chị kèm tên.
Còn lại thì che: tên nhân viên (thay bằng vai), tên khách và dự án có trong Trung tâm, mọi chữ viết hoa không nằm trong danh sách từ thường dùng, dãy số dài.
Chỉ bắt được dấu hiệu dễ nhận. Giới hạn đã biết, màn và bài hướng dẫn phải nói: tên viết thường, số tiền viết bằng chữ theo lối lạ, mật khẩu không ghi rõ, chuyện riêng kể bằng lời thường vẫn có thể gửi đi. Không đuổi theo tên viết thường bằng mẫu."""
import re
import unicodedata

from . import nen, yc_tu_xa
from .trao_doi import NHAC, bo_dau

KHACH, NV, NGUOI, DU_AN, RIENG = '[khách]', '[nhân viên]', '[tên người]', '[dự án]', '[tên riêng]'
HO = set('nguyen tran le pham hoang huynh phan vu vo dang bui do ho ngo duong ly dinh doan trinh mai dao luong truong ha cao ta to chau thai lam phung quach vuong tong kieu nghiem trieu luu la kim chu tu thach'.split())
XUNG = set('anh chị em cô chú bác ông bà bạn khách sếp cụ dì cậu mợ thím'.split())
_TU = re.compile(r'[^\W_]+')
_SO_DAI = re.compile(r'(?<!\d)\+?\d(?:[ .,()-]{0,2}\d){4,}(?!\d)')
# So trên chữ thường còn dấu
_CHAN = re.compile(r"""\b(?:
    lương|thưởng|tiền|nợ|thuế|phạt\ tiền|hoa\ hồng|lãi|lợi\ nhuận|giá\ vốn|doanh\ (?:thu|số)|thu\ nhập|chi\ phí|công\ nợ|thanh\ toán|chuyển\ khoản|chấm\ công
    |pass\w*|pwd|mk|pw|wi-?fi|otp|token|zalo|fb|viber|telegram|nick\w*|ib|sđt|sdt|ck|mật\ mã|key\b.{0,30}\blà|mã\ vào\b.{0,30}\blà|đăng\ nhập|tài\ khoản|mật\ khẩu|mã\ xác\ \w+
    |tnhh|cty
    |địa\ chỉ|phố|phường|quận|huyện|ngõ|ngách|hẻm|thôn|xóm|ấp|tổ\ dân\ phố|khu\ đô\ thị|chung\ cư|đường(?!\ (?:dẫn|link|dây|đi|dài|truyền|lối|hướng|thẳng|cong|viền|kẻ|ống))|xã(?!\ (?:hội|giao|luận))
    |bệnh\w*|trầm\ cảm|tâm\ thần|có\ thai|sảy\ thai|sắp\ sinh|nghỉ\ (?:đẻ|sinh|thai\ sản)|nhập\ viện|nằm\ viện|tiểu\ đường|huyết\ áp|đột\ quỵ|tai\ nạn|hiv|dị\ ứng|thuốc|mang\ thai|có\ bầu|ung\ thư|điều\ trị|phẫu\ thuật|ly\ hôn|ly\ dị|biển\ số|căn\ cước|hộ\ chiếu|ngày\ sinh|sinh\ năm|sinh\ nhật
    |nguyễn|trần|phạm|huỳnh|đặng|ngô|bùi|dương|đoàn(?!\ (?:kết|thể|viên))
)\b""", re.X)
# So trên chữ đã bỏ dấu
_CHAN_GAP = re.compile(r"""\b(?:
    khach(?!\ hang\ (?:thuong|muc\ tieu|tiem\ nang|nao|quan\ tam)\b)|(?<!so\ )(?<!chat\ )(?<!luu\ )(?<!thoi\ )(?<!dung\ )(?<!khoi\ )(?<!san\ )(?<!nang\ )(?<!do\ )(?<!dinh\ )(?<!trong\ )(?<!dai\ )(?<!am\ )(?<!thuong\ )luong(?!\ (?:truy\ cap|viec|xu\ ly|chay|du\ lieu))
    |mat\ (?:khau|ma)|ma\ vao\b.{0,30}\bla|(?:mot|hai|ba|bon|tu|nam|sau|bay|tam|chin|muoi|chuc|tram|vai|may)\ (?:trieu|ty|tram(?!\ (?:chu|tu|bai|phan|nguoi|anh)))|(?:mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi|chuc|tram|vai|may)\ nghin
    |tram\ cam|co\ thai|password|dang\ nhap|ma\ (?:xac|otp)|cccd|cmnd|can\ cuoc|so\ tai\ khoan|stk|tai\ khoan
    |dia\ chi|so\ nha|nha\ so|giao\ (?:hang\ )?(?:toi|den|ve|tan)|giao\ hang\ cho|ship
    |doanh\ (?:thu|so)|gia\ von|loi\ nhuan|cong\ no|chuyen\ khoan|thanh\ toan|cham\ cong|thu\ nhap|tien\ (?:hang|coc|mat|luong|thuong)|thuong\ cho|tra\ tien
    |bien\ so|benh|di\ ung|ung\ thu|mang\ thai|ngay\ sinh|sinh\ nam
    |(?:dat|mua|lay|chot)\ \d+\ (?:bo|cai|chiec|thung|hop|don|goi|kg|tan|m2)
)\b""", re.X)
# "khách hàng nào, thường, mục tiêu..." chỉ là lời chung khi cả câu không chỉ đích danh ai. So trên chữ người gõ, kẻo "gợi ý", "gói", "ô" bỏ dấu thành "gọi", "ở"
_KHACH = re.compile(r'\bkhach\b')
_CHI_TEN = re.compile(r'\b(?:tên|là|gọi|bên|ở|ten|la|goi|ben|o)\b')
_KHOA = re.compile(r'(?i)(?<![a-z0-9])(?:sk|hp[a-z]|gh[opsur]|xox[a-z]|github_pat|glpat)[-_][\w-]{4,}|(?=[a-z0-9_-]*\d)(?=[a-z0-9_-]*[a-z])[a-z0-9_-]{20,}')
_TEN_NOI = re.compile(r'(?i:công ty|xưởng|cửa hàng|shop|đại lý|cong ty|xuong|cua hang)\s+[A-ZĐÀ-Ỹ]')
# Họ rồi tên đệm viết thường, trên chữ người gõ: đủ dấu, hoặc không dấu cả hai từ. Không so trên chữ đã bỏ dấu, kẻo "đăng tuần này" thành họ Đặng
_HO_TEN = re.compile(r'\b(?:(?:hoàng|phan|vũ|võ|đỗ|hồ|lê|lý|đinh|trịnh|đào|mai|trương|lương|hà|cao|tạ|tô|châu|lâm) (?:văn|thị|đức|hữu|minh|thanh|ngọc|quang|xuân|thu|kim|hồng|mỹ|bích|đình|công|quốc|tuấn)|(?:nguyen|tran|pham|huynh|hoang|phan|vu|vo|dang|bui|do|ho|ngo|duong|le|ly|dinh|doan|trinh) (?:van|thi|duc|huu|ngoc)|nguyen) \w')
_TIEN = re.compile(r'(?i)\d\s*(?:k|tr|triệu|trieu|tỷ|tỉ|ty|nghìn|nghin|ngàn|ngan|đồng|dong|đ|vnđ|vnd|usd|đô|củ|chai|lít)(?:\d|\b)|[$₫]\s*\d|\d\s*[$₫]')
_SO_KIN = re.compile(r'(?<![\w.,])0\d(?:[ .-]?\d){1,}|(?<!\d)\d{2}[A-Za-z]\d?[ -]?\d{2,}|(?<![\d/])(?!24/7\b)\d+/\d+|\d+\s+[A-ZĐÀ-Ỹ]\w')  # số điện thoại thiếu, biển số, số nhà, "12 Lạch Tray"
_O = re.compile(r'(?:^|\W)(?:[Ởở]|[Tt]ại|[Tt]ới|[Đđ]ến|[Bb]ên)\s+[A-ZĐÀ-Ỹ]\w*\s+[A-ZĐÀ-Ỹ]\w')  # "ở Kiến An", "bên Sao Mai"
_CHU_SO = re.compile(r'(?:\b(?:khong|linh|le|mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin|muoi|tram)\b[\s,.-]*){5,}')
_NGAY = re.compile(r'(?i)\bngày (?:0?[1-9]|[12]\d|3[01])/(?:0?[1-9]|1[0-2])(?=\s*(?:[?.,;]|$)|\s+(?:nên|thì|có|cần|là|viết|đăng|và|hay)\b)')  # ngày tháng, không phải số nhà
_NOI_KHAC = re.compile(r'(?i)@|https?:|www\.|\b[\w-]+\.(?:com|vn|net|org|info|io|me|co|shop|store|xyz|link|site|online|top|example)\b|\bgmail\b')
_DANH = re.compile(r'\b(anh|chị|cô|chú|bác|ông|bà|cậu|dì|thím|mợ|cụ|sếp|em|ms|mr|mrs|miss)\.?\s+([^\W\d_]+)')
# Từ đứng sau "anh", "chị" mà không phải tên người
_SAU = set('em chị anh ấy này kia nào ơi nên thấy có là đang muốn hỏi cần cho với và được sẽ phải không nghĩ làm viết ta chủ nhé xem giúp thì đã vừa mới cũng còn hay hoặc bị bảo nói trong ngoài đó đây mình tôi bạn biết chưa chọn dùng gửi duyệt đọc sửa nhắc giao nhận báo trả lời tự hãy đi về ở con à ạ nhỉ rồi sao gì vẫn đều cùng khác trên dưới phụ trách quản lý để từ theo của như mà nếu khi hơi rất quá lại chia đăng dựng soạn lập tính tìm xin thử mở chạy lên nhìn'.split())
# Từ thường được viết hoa đầu câu hoặc là tên chung, không phải tên riêng của ai
_THUONG = set("""ai và bài bạn bản bảng báo bên bí bị bỏ bước bộ bởi các cách cái cảm cần câu có còn công cũng cho chưa chúng chủ chỉ chọn chuyện chất cuối của cùng cụ dài dùng dưới dự dạng do đã đang đăng đánh đặt để đề đến đều điểm điều đó đoạn đội đọc đối đơn được đúng đưa em gần giải giúp giữa giao giờ gì gửi góp hai hay hãy hỏi hôm hiện hình hướng kênh kế kết khi không khác khóa kho kịch kiểm kiểu kinh là làm lần lại lên lịch liệu loại lúc luôn lý lời mà mấy mẫu mình mỗi một mọi mới mở muốn mục nào này nay nếu nên nội nói nơi nút nhân nhắc nhóm những như nhìn nhiều nhưng ở phải phần phòng phụ quá quảng quản ra rất rồi sao sau sẽ sửa số so soát sản tại tác tạo tập tất tên thế theo thì thử thêm thấy thời thông thứ tiếp tiêu tin tìm tính tóm tôi tốt tới trên trong trước trả từ tức tuần tháng ngày năm ưu vai vẫn vậy về vì việc viết video với vừa xem xin xong xóa ý yêu đây đầu câu chào cảm ơn mục thiết phân ngoài nhờ dạo hỗ sáng chiều tối nửa
    gợi chạy chia giá rút tăng giảm nâng thay ghép cắt chụp quay dựng soạn lập vẽ liệt sắp xếp chuẩn so phân gom chuyển bắt kéo chèn xoay nhấn tối mời kêu khách lượt bấm điền ảnh chữ màu tiêu bố nền nhạc giọng cỡ khung mỗi vài dưới thường đa hầu nghĩ hiểu biết dịch rà soi duyệt kể mô nhận nghe luyện học dạy hẹn báo lọc ví dụ nhỏ lớn ngắn dài nhanh chậm đẹp xấu đừng nghỉ vào ra lúc ừ vâng dạ à ơi nhé hả
    ai seo pos crm kpi erp roi roas ctr cpm cpc cta luồng api ads ad faq pdf excel word email sms qr html css web website landing page app blog content marketing media video reels reel short shorts facebook youtube tiktok instagram google drive docs sheet sheets claude pancake cake meta threads linkedin shopee lazada canva capcut photoshop leader team deadline brief hook script storyboard ab b2b b2c ok okay fanpage
    việt hpg yc""".split())
_TRUNG_TEN = set('ai an bao binh cam cuc chi dao dung duc diem duyen giang ha hai hang hanh hoa hong hung huong khoa kien kim lam lan le lien linh loan long ly mai minh my nam nga ngan ngoc nhan nhi nhung oanh phuc phuong quang quy quyen sen son tam tan thanh thao thi thinh tho thu thuy tien toan trang trinh tu tuan van vi viet vinh xuan yen'.split())
# Vừa là tên người vừa là từ thường: viết hoa thì chỉ coi là từ thường khi đi liền một trong các từ này ("Trang web", "Thu thập"), còn lại che như tên
_VUA_TEN = {'bao': 'nhiêu lâu giờ gồm quát bì', 'quy': 'trình định tắc mô cách', 'trang': 'web chủ bìa bán đích đầu landing fanpage facebook', 'phương': 'án pháp tiện thức hướng châm', 'thu': 'thập hút gọn nhỏ hẹp'}
_VUA_TEN = {k: set(v.split()) for k, v in _VUA_TEN.items()}


def _gap(s):
    """Bỏ dấu mà giữ nguyên độ dài, để vị trí trong chữ gốc không lệch."""
    return ''.join((bo_dau(c) or ' ')[:1] for c in s)


_THUONG |= {k for t in _THUONG if (k := _gap(t)) not in _TRUNG_TEN}  # người gõ không dấu; trùng tên người thì vẫn coi là tên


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
        if j is None and (t := tu[i][0][:1].upper() + tu[i][0][1:].lower()) in mot and (hoa[i] or len(t) > 2 and t.lower() not in _THUONG and t.lower() not in _VUA_TEN):
            j, thay = i, mot[t]
        if j is None and hoa[i] and (gap[i] in HO and het(i) > i or i and lien[i - 1] and tu[i - 1][0].lower() in XUNG):
            j, thay = het(i), NGUOI
        cum = lien[i] and tu[i + 1][0].lower() in _VUA_TEN.get(tu[i][0].lower(), ())
        if j is None and hoa[i] and not cum and tu[i][0].lower() not in _THUONG:
            j, thay = i, RIENG
            while lien[j] and hoa[j + 1] and j - i < 4:
                j += 1
        if j is None:
            i += 1
            continue
        ra += [chu[den:tu[i].start()], _ngoac(thay)]
        den, i = tu[j].end(), j + 1
    return ''.join(ra) + chu[den:]


def _ngoac(t):
    return t if t.startswith('[') else f'[{t}]'


def _kin(chu):
    """Có dấu hiệu chuyện riêng hoặc khóa: không gửi cả tin."""
    thuong = ' '.join(chu.lower().split())
    gap = ' '.join(_gap(thuong).split())
    return bool(yc_tu_xa.che(chu) != yc_tu_xa._deu(chu) or _KHOA.search(chu) or _CHAN.search(thuong) or _HO_TEN.search(thuong) or _TEN_NOI.search(chu) or _CHAN_GAP.search(gap) or _KHACH.search(gap) and _CHI_TEN.search(thuong) or _TIEN.search(chu) or _SO_KIN.search(_NGAY.sub('ngày', chu)) or _O.search(chu) or _CHU_SO.search(gap) or _NOI_KHAC.search(chu)
                or any(m[2] not in _SAU for m in _DANH.finditer(thuong)))


def loc(chu, b, ten_tk=None):
    """Chữ đã che, hoặc None khi không dám chắc đã sạch: nơi gọi phải bỏ tin đó. b: bang(d). ten_tk: {mã tài khoản: chữ thay cho lời nhắc tên}."""
    chu = yc_tu_xa._deu(chu).translate({91: '(', 93: ')'})  # ngoặc vuông chỉ dành cho phần máy đã che
    phan = NHAC.split(chu)  # chữ, mã người, chữ, mã người...
    if any(_kin(p) for p in phan[::2]) or _kin(' '.join(phan[::2])):
        return None
    ra = [_SO_DAI.sub('[số dài]', _che_ten(p, b)) if i % 2 == 0 else f' {_ngoac((ten_tk or {}).get(p, "[người trong nhóm]"))} ' for i, p in enumerate(phan)]
    return ' '.join(''.join(ra).translate({60: '(', 62: ')'}).split(' ')).strip()


# Các kiểu viết số điện thoại mà yc_tu_xa.che chưa nhận: gạch có cách, dấu phẩy, gạch chéo, chữ O, số bàn. Ngày tháng thì để yên
_SO_CUA = re.compile(r'(?<!\d)(?!\d{1,2}[./]\d{1,2}[./]\d{4}\b)\(?(?:\+?84|(?<![^\W\d_])[oO]|0)(?:[\s.,()/_*-]{0,5}\d){8,10}(?!\d)')
_THE_PHIEN = re.compile(r'(?<!\d)\d(?:[ -]?\d){15,18}(?!\d)|\beyJ[\w-]{10,}(?:\.[\w-]+)*')  # số thẻ, mã phiên


def cua(chu):
    """Lớp che cuối, chạy ngay ở cửa gọi AI (nv_ai_khoa.hoi) cho MỌI chữ gửi đi, dù nơi soạn đã lọc hay quên lọc."""
    return _SO_CUA.sub('[số điện thoại]', _THE_PHIEN.sub('[đã che]', yc_tu_xa.che(chu)))
