"""Mở ngay một phiên Claude Code trên cloud bằng đường API của một lịch chạy (claude.ai/code/routines). Dùng cho Trợ lý chuyên môn; luật mở lúc nào ở dv_tc_mo.py.

Chỉ gửi một câu ngắn do nơi gọi soạn, không gửi nội dung việc. Địa chỉ gọi và khóa nằm trong bi-mat.json như các khóa khác: không vào CSDL, không trả ra màn, không ghi nhật ký.
Claude không có mã chống gửi trùng: mỗi lần gọi được là một phiên mới, nên phải phân biệt chắc chắn chưa mở (Loi) với không biết đã mở chưa (ChuaRo).
Cùng cách gọi với trung_tam/yc_giao_doi.py. Hai tiến trình không nạp mã của nhau; sửa dạng gói gửi, dạng trả lời thì sửa cả hai."""
import http.client
import json
import re
import urllib.error
import urllib.request

from ..core import Loi
from . import ai_chat, lay_khoa, luu_khoa, nhip_api

O, NHIP = 'tro_ly_lich', 'lich-tro-ly'  # NHIP: bộ đếm riêng, khóa của lịch không phải khóa API của Claude
_mo = nhip_api.Cua(NHIP, ai_chat._mo.tho)
MAY, CHUNG = 'https://api.anthropic.com', 'https://claude.ai/code'  # CHUNG: phiên đã mở mà không biết mã thì dẫn tới danh sách phiên
DIA_CHI = re.compile(re.escape(MAY) + r'(/v1/claude_code/routines/trig_[A-Za-z0-9]{6,64}/fire)', re.A)
KHOA = re.compile(r'sk-ant-[A-Za-z0-9_-]{10,400}', re.A)
_PHIEN = re.compile(r'(?:session|cse)_([A-Za-z0-9]{6,80})', re.A)
CHO = 45  # giây


class ChuaRo(Exception):
    """Lệnh đã đi nhưng không biết Claude đã mở phiên chưa. Lời kèm theo không chép chữ của Claude, khóa hay địa chỉ gọi."""


def doc():
    """{dia_chi, khoa}, hoặc {} khi chưa nối. Kiểm lại dạng mỗi lần đọc: tệp bị sửa tay cũng không gửi khóa đi nơi khác."""
    try:
        d = json.loads(lay_khoa(O) or '{}')
    except ValueError:
        return {}
    return d if isinstance(d, dict) and DIA_CHI.fullmatch(str(d.get('dia_chi'))) and KHOA.fullmatch(str(d.get('khoa'))) else {}


def luu(dia_chi, khoa):
    dia_chi, khoa = (v.strip() if isinstance(v, str) else '' for v in (dia_chi, khoa))
    if not DIA_CHI.fullmatch(dia_chi):
        raise Loi('Địa chỉ gọi chưa đúng. Chép nguyên dòng Fire URL ở claude.ai/code/routines')
    if not KHOA.fullmatch(khoa):
        raise Loi('Khóa chưa đúng. Bấm Generate token rồi chép trọn dòng, mở đầu bằng sk-ant-')
    luu_khoa(O, json.dumps({'dia_chi': dia_chi, 'khoa': khoa}))
    nhip_api.khoa_moi(NHIP, da_thu=False)  # nối lịch không có cách thử mà không mở phiên


def bo():
    luu_khoa(O, '')


def duoi():
    """4 chữ cuối của mã lịch, để biết đang nối lịch nào."""
    return doc().get('dia_chi', '').removesuffix('/fire')[-4:]


def _cau_loi(ma, than):
    if ma == 401:
        return 'Claude không nhận khóa của lịch. Quản lý tạo khóa mới ở claude.ai/code/routines rồi nối lại ở tab Cổng AI'
    if ma == 403:
        return 'Tài khoản Claude của lịch này không được phép mở phiên kiểu này. Kiểm tra gói Claude đang dùng'
    if ma == 404:
        return 'Không còn lịch này trên Claude. Quản lý nối lại ở tab Cổng AI'
    if ma == 402 or ma == 429 and re.search(rb'usage|credit|quota', than, re.I):
        return 'Gói Claude đã hết lượt dùng, chờ tới kỳ mới rồi gửi lại'
    if ma == 429:
        return 'Claude báo quá số lượt mở phiên trong giờ này. Chờ tới giờ sau rồi gửi lại'
    if ma >= 500:
        return 'Claude đang gặp sự cố, chưa mở được phiên. Vài phút nữa gửi lại'
    return 'Claude chưa nhận lệnh. Lịch có thể đang tạm dừng, mở claude.ai/code/routines để bật lại'


def goi(chu):
    """Mở một phiên, trả link phiên. Loi: chắc chắn chưa mở. ChuaRo: có thể đã mở."""
    d = doc()
    if not d:
        raise Loi('Chưa nối lịch chạy của Claude')
    y = urllib.request.Request(ai_chat.goc() + DIA_CHI.fullmatch(d['dia_chi'])[1], json.dumps({'text': chu}).encode(),
                               {'Content-Type': 'application/json', 'User-Agent': 'CRM', 'anthropic-version': '2023-06-01', 'anthropic-beta': 'experimental-cc-routine-2026-04-01'}, method='POST')
    y.add_unredirected_header('Authorization', 'Bearer ' + d['khoa'])
    try:
        with _mo.open(y, timeout=CHO) as r:
            than = r.read(65536)
    except urllib.error.HTTPError as e:
        try:
            than = e.read(65536)
        except (OSError, http.client.HTTPException):
            than = b''
        ma = e.code
        e.close()
        if ma in (408, 502, 504, 520, 524):  # máy đứng giữa trả lời thay: lệnh có thể đã tới nơi
            nhip_api.chua_ro(NHIP)
            raise ChuaRo(f'Máy chủ trung gian báo mã {ma}') from None
        raise Loi(_cau_loi(ma, than)) from None
    except urllib.error.URLError:  # chưa gửi xong lệnh
        raise Loi('Máy chủ CRM chưa nối được tới Claude. Vài phút nữa gửi lại') from None
    except (OSError, http.client.HTTPException):
        nhip_api.chua_ro(NHIP)
        raise ChuaRo('Claude không trả lời kịp hoặc mạng đứt giữa chừng') from None
    try:
        kq = json.loads(than)
        ma, link, dung = str(kq.get('claude_code_session_id')), str(kq.get('claude_code_session_url')), kq.get('type') == 'routine_fire'
    except (ValueError, AttributeError, RecursionError):
        raise ChuaRo('Câu trả lời của Claude không đọc được') from None
    if m := _PHIEN.fullmatch(ma) or _PHIEN.fullmatch(link.removeprefix(CHUNG + '/')):
        return f'{CHUNG}/session_{m[1]}'  # tự ghép từ mã, không dùng link lạ
    if dung:
        return CHUNG
    raise ChuaRo('Claude trả lời mà không kèm mã phiên')
