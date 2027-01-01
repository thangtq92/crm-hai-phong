"""CRM tự soi bản chốt của Trợ lý chuyên môn, không gọi AI, không tốn tiền: câu cấm còn sót, con số không có trong bối cảnh hay đầu vào, số thẻ cần xác nhận."""
import json
import re
import unicodedata

from . import dv_bai, dv_tc_lenh as L

_SO = re.compile(r'(?<![\w.,])\d+(?:[.,]\d+)*(?!\w*\d)')
_NGHIN = re.compile(r'\d{1,3}(?:[.,]\d{3})+')
_DAU_DONG = re.compile(r'^(\s*(?:[-*#>]+\s*)*)(?:\d+[.)](?=\s)|(?:(?:Bước|Phần|Mục|Chương|Bài)\s+)\d+(?=\s*[:.]))', re.M | re.I)  # số thứ tự, không phải số liệu


def chuan(s):
    """'1.200' và '1,200' là một số; '2,5' và '2.5' là một số."""
    return re.sub(r'[.,]', '', s) if _NGHIN.fullmatch(s) else s.replace(',', '.')


def cac_so(s):
    """{số đã chuẩn: cách viết trong bài}, theo thứ tự gặp."""
    ra = {}
    for m in _SO.finditer(_DAU_DONG.sub(r'\1', s)):
        ra.setdefault(chuan(m[0]), m[0])
    return ra


def so_la(bai, nguon):
    """Con số trong bài mà nguồn không có. Chỉ là lưới lọc: người duyệt vẫn đọc lại."""
    co = set(cac_so(nguon))
    return [v for k, v in cac_so(bai).items() if k not in co][:100]


def soi(db, l, skill, gop_y, md):
    """-> {tu_cam: [câu], so_la: [số], can_xn: n}. Nguồn chỉ gồm tệp đã được gửi cho AI, đầu vào và góp ý của người duyệt."""
    gui, _ = L.ctx_gui(db, skill)
    md, truoc = unicodedata.normalize('NFC', md), L.ban_truoc(db, l)  # bản chốt bước trước đã soát số rồi nên được tính là nguồn
    nguon = '\n'.join([*(c['noi_dung'] for c in gui), l['de'], truoc[1], *json.loads(l['dau_vao']).values(), gop_y])
    return dict(tu_cam=dv_bai.cau_cam(db, md), so_la=so_la(md, nguon), can_xn=md.upper().count('[CẦN XÁC NHẬN'))
