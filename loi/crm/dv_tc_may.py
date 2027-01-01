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


def so_la(bai, nguon, ngo=(), chac=''):
    """Con số trong bài mà nguồn không có. Chỉ là lưới lọc: người duyệt vẫn đọc lại. ngo: số không được tính là có nguồn, trừ khi chac cũng có."""
    co = set(cac_so(nguon)) - set(ngo) | set(cac_so(chac))
    return [v for k, v in cac_so(bai).items() if k not in co][:100]


def _khach_neu(db, l):
    """({số khách tự nêu khi trả lại hạng mục này}, chữ do dự án ghi ở hạng mục). Số của khách theo bài sang bước sau, lần sau, nên phải xét mọi lần khách trả."""
    ds = [r[0] for r in db.execute("SELECT g.gop_y FROM dv_ai n JOIN dv_ai v ON v.hm_id=n.hm_id JOIN dv_tc_vong g ON g.luot_id=v.luot_id AND g.khach=1 WHERE n.luot_id=? ORDER BY v.id DESC LIMIT 60", (l['id'],))]
    h = ds and db.execute('SELECT ten,mo_ta,xong_khi FROM dv_hm WHERE id=?', (l['hm_id'],)).fetchone()
    return set(cac_so('\n'.join(ds))), '\n'.join(h) if h else ''


def soi(db, l, skill, vong, md):
    """-> {tu_cam: [câu], so_la: [số], can_xn: n}. Nguồn chỉ gồm tệp đã được gửi cho AI, đầu vào và góp ý của người duyệt. vong: {gop_y, khach}; số trong lời khách không tính là nguồn."""
    gui, _ = L.ctx_gui(db, skill)
    md, truoc = unicodedata.normalize('NFC', md), L.ban_truoc(db, l)  # bản chốt bước trước đã soát số rồi nên được tính là nguồn
    gop, (ngo, cua_ta) = '' if vong['khach'] else vong['gop_y'], _khach_neu(db, l)
    chac = [*(c['noi_dung'] for c in gui), gop]
    nguon = '\n'.join([*chac, l['de'], truoc[1], *json.loads(l['dau_vao']).values()])
    return dict(tu_cam=dv_bai.cau_cam(db, md), so_la=so_la(md, nguon, ngo, '\n'.join([*chac, cua_ta])), can_xn=md.upper().count('[CẦN XÁC NHẬN'))
