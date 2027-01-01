"""Nhân sự AI nhận hạng mục: danh sách người của bốn phòng, chọn người hợp việc, kỹ năng nền, lời dặn giao tiếp cho nhau và cách đọc lời giao đó. Chạy việc ở dv_ai.py.

Danh sách ở nhan_su_ai.json, do trung_tam/xuat_nhan_su_ai.py ghi ra, không sửa tay.
Vai nào dự án đã nạp kỹ năng riêng ở Trợ lý chuyên môn (trùng mã) thì dùng bản đó, chưa có thì tự tạo kỹ năng nền từ mô tả vai, mã ai-<mã>. Quản lý sửa kỹ năng nền ở Trợ lý được, lần sau giữ bản đã sửa."""
import json
import os
import re

from . import dv_tc as T
from .core import bo_dau, chuoi, one

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nhan_su_ai.json'), encoding='utf-8') as _f:
    DOI = {v['ma']: v for v in json.load(_f)}
TU = 'tu'  # để hệ thống chọn người
SOAT = {'kiem-thu', 'bao-mat', 'pho-chat-luong', 'mkt-kiem-duyet', 'media-kiem-hinh', 'qc-soat'}  # chỉ soát, bị trả lại thì người làm trước đó sửa
GIAO, NGUOI = '=== GIAO TIẾP ===', '=== CẦN NGƯỜI LÀM ==='
DAI_CTX = 60_000  # chữ cái bối cảnh tối đa kèm kỹ năng nền
# Xét từ trên xuống, so với tên và loại hạng mục đã bỏ dấu
HOP = [(re.compile(m), v) for m, v in (
    (r'\b(bao mat|tuong lua|gioi han dang nhap|tai khoan quan tri|khoa doc|phan quyen)\b', 'bao-mat'),
    (r'\b(sao luu|khoi phuc|may chu|theo doi may|cap nhat wordpress)\b', 'dua-len'),
    (r'\b(h1|seo|search console|so do trang|tu khoa|hay hoi|du lieu co cau truc|bot ai|chuyen muc|tieu de, mo ta|lam moi bai)\b', 'mkt-website'),
    (r'\b(landing|trang gioi thieu|loi moi ro rang)\b', 'media-lam-landing'),
    (r'\b(kich ban)\b', 'media-bien-kich'), (r'\b(slide|trinh chieu)\b', 'media-lam-slide'), (r'\b(bao cao)\b', 'media-lam-bao-cao'),
    (r'\b(do luong|do moc|do lai|chi so|so lieu tuan)\b', 'mkt-do-luong'),
    (r'\b(bo nho dem|nen anh|phong chu|link hong|chuyen huong|ban sao de thu|api|noi website)\b', 'lap-trinh-may'),
    (r'\b(dien thoai|bieu mau)\b', 'trai-nghiem'),
    (r'\b(viet loat bai|viet bai|viet lai|bai fanpage|mo ta cho anh|noi dung)\b', 'mkt-bien-tap'),
    (r'\b(nghien cuu|doi thu|thi truong)\b', 'mkt-nghien-cuu'), (r'\b(chien luoc|chien dich|thong diep)\b', 'mkt-chien-luoc'))]
PHONG = ((r'quang cao|\bads\b|\bcamp\b', 'qc-truong'), (r'\bvideo|media|\banh\b|kenh tiktok', 'media-truong'), (r'marketing|website|fanpage|noi dung|khach hang', 'mkt-truong'), (r'cong nghe|\bcrm\b|phan mem|\bma\b', 'truong'))


def ten(ma):
    """Tên ghi ở cột Người làm. Luôn có chữ AI để không nhầm với nhân viên."""
    return f"{DOI[ma]['nguoi']}, {DOI[ma]['ten']} (AI)"[:60]


def chon(h):
    """Người hợp nhất theo tên việc; không rõ thì giao Leader của phòng ghi trong mô tả, Leader tự chia."""
    viec, het = bo_dau(f"{h['ten']} {h['nhom']}"), bo_dau(f"{h['mo_ta']} {h['ten']} {h['nhom']}")
    if ma := next((v for m, v in HOP if m.search(viec)), None):
        return ma
    if m := re.search(r'ai lam: phong (cong nghe|marketing|media|quang cao)', het):
        return {'cong nghe': 'truong', 'marketing': 'mkt-truong', 'media': 'media-truong', 'quang cao': 'qc-truong'}[m[1]]
    return next((v for m, v in PHONG if re.search(m, het)), 'truong')


# ---------- Kỹ năng ----------
def _nen(v):
    xong = ''.join(f'\n- {x}' for x in v['xong'])
    return f"""Việc của vai này: {v['viec']}.
Nhận vào: {v['nhan']}.
Phải trả ra: {v['tra']}.{f'{chr(10)}Chỉ coi là xong khi:{xong}' if xong else ''}
Không được: {v['khong']}.

Cách làm:
1. Đọc hạng mục, điều kiện xong và kết quả các bước trước. Phần đã có thì dùng tiếp, không làm lại.
2. Làm ra thứ dùng được ngay: bài hoàn chỉnh, bảng đã điền, mã hoặc cấu hình để dán, hướng dẫn bấm từng bước có số thứ tự. Không viết chung chung kiểu "nên tối ưu".
3. Bạn không mở được website, máy chủ, tài khoản quảng cáo, mạng xã hội của dự án. Việc nào phải làm ở đó thì soạn sẵn mọi thứ và viết từng bước cho người bấm, không nói là đã làm.
4. Thiếu thông tin nhưng vẫn làm được thì ghi giả định ở đầu bài rồi làm tiếp."""


def ky_nang(db, ma, uid):
    """Dòng dv_tc_skill dùng cho vai này, tự tạo kỹ năng nền khi chưa có."""
    for m in (ma, 'ai-' + ma):
        if (r := one(db.execute('SELECT * FROM dv_tc_skill WHERE ma=?', (m,)))) and r['bat']:
            return r
    if r:  # quản lý đã tắt kỹ năng nền
        return None
    v, ctx, dai = DOI[ma], [], 0
    for c in db.execute('SELECT ma,length(noi_dung) FROM dv_tc_ctx WHERE mat=0 ORDER BY id LIMIT 60'):
        if dai + c[1] <= DAI_CTX:
            ctx, dai = [*ctx, c[0]], dai + c[1]
    d = T.doc_skill(dict(ten=f"{v['ten']} (kỹ năng nền, {v['phong']})", tang='dieu_phoi' if v['truong'] else 'kiem' if ma in SOAT else 'lam', vai_tro=f"{v['ten']}, phòng {v['phong']}", huong_dan=_nen(v), dau_ra='Markdown. Mở đầu bằng hai câu nói đã làm ra gì và dùng thế nào, rồi tới sản phẩm.', ctx=ctx))
    i, _ = T.ghi(db, 'skill', None, 'ai-' + ma, d, uid, dict(bat=1))
    return one(db.execute('SELECT * FROM dv_tc_skill WHERE id=?', (i,)))


# ---------- Giao tiếp cho nhau ----------
def dan(ma, da_lam, con):
    """Lời dặn thêm vào lệnh của người làm. da_lam: mã đã có trong chuỗi; con: số bước còn được thêm."""
    v = DOI[ma]
    ds = [d for d in DOI.values() if d['ma'] not in da_lam] if con > 0 else []
    cho = '\n'.join(f"{d['ma']}: {d['ten']}. {d['viec']}" for d in ds)
    so = min(con, 4 if v['truong'] else 2)
    giao = f"""Bạn là Leader: đừng tự làm hết. Viết phần chung cả đội cần biết rồi chia việc, tối đa {so} dòng, theo đúng thứ tự phải làm.""" if v['truong'] else f"""Chỉ giao tiếp khi hạng mục còn phần đúng chuyên môn người khác mà thiếu thì chưa dùng được, hoặc nội dung sẽ cho khách xem và chưa ai soát. Tối đa {so} dòng. Đã đủ thì bỏ hẳn khối này."""
    return f"""PHẦN CUỐI BÀI, CRM ĐỌC ĐỂ CHẠY TIẾP. Đặt ở cuối bản nháp và bản chốt, giữ đúng dòng vạch.
""" + (f"""
Khối 1, giao bước sau cho đồng đội:
{GIAO}
mã: việc cụ thể phải làm, làm trên phần nào
{giao}
Chỉ dùng mã trong danh sách này, mỗi người một lần:
{cho}
""" if ds else f'\nĐây là bước cuối của hạng mục: làm cho trọn, không viết khối {GIAO}.\n') + f"""
Khối 2, việc bắt buộc người thật làm:
{NGUOI}
- mỗi dòng một việc: đăng nhập, bấm trên hệ thống thật, ký, trả tiền, nhập khóa, đăng, gửi ra ngoài, chốt giá, chốt lựa chọn. Ghi sẵn chọn gì, bấm đâu.
Không có việc nào như vậy thì bỏ hẳn khối này. Không bao giờ giao các việc đó cho đồng đội, và không nói là đã làm."""


DAN_KIEM = f'Cuối bản nháp có thể có khối {GIAO} và {NGUOI}: đó là phần CRM đọc để chạy bước sau, không phải nội dung thừa. Chỉ báo lỗi khi việc giao sai người, hoặc bài nói đã làm việc mà chỉ người thật làm được.'
_VACH = re.compile(r'^[#* \t]*={2,}[ \t]*(GIAO TIẾP|CẦN NGƯỜI LÀM)[ \t]*={2,}[* \t]*$', re.M)  # không dùng \s: bài nhiều dòng trống sẽ dò rất lâu
_DONG = re.compile(r'[-*\d.\s`]*([a-z]+(?:-[a-z]+)*)[`*]*\s*[:：]\s*(.+)')


def tach(md):
    """Bản chốt -> (bài, [(mã, việc)], [việc cần người]). Mã lạ bị bỏ, không đoán."""
    manh = _VACH.split(md)
    giao, nguoi = [], []
    for loai, nd in zip(manh[1::2], manh[2::2]):
        for d in (d.strip() for d in nd.splitlines()):
            if loai == 'GIAO TIẾP':
                if (m := _DONG.fullmatch(d)) and m[1] in DOI:
                    giao.append((m[1], chuoi(m[2], 1000)))
            elif len(s := chuoi(re.sub(r'^(?:[-*•]|\d+[.)])\s*(?:\[ ?\]\s*)?', '', d), 200)) > 4:
                nguoi.append(s)
    return manh[0].strip(), giao, nguoi[:20]


def xuat():
    """Cho ô chọn trên màn, theo phòng."""
    return [dict(ma=v['ma'], nguoi=v['nguoi'], ten=v['ten'], phong=v['phong'], truong=v['truong'], viec=v['viec']) for v in DOI.values()]
