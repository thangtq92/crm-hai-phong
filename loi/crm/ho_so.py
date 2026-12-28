"""Ô hồ sơ khách mà dự án khai trong du_an.json (mục "truong"): đọc, kiểm, lọc, ghi thành chữ. Mọi API dùng chung ở đây.

Khóa thêm ngoài GIAO-KEO.md mục 1 (đều không bắt buộc, giao diện dùng):
  nhan: tên trên form nếu khác "ten"; goi_y: [chữ gợi ý] cho ô "chu"; cung: khóa ô khác, vẽ ngay dưới ô đó (kể cả khi "an");
  khi: {khóa ô: [giá trị]}, chỉ hiện khi một ô nào đó đang có một trong các giá trị này.
Tên cột luôn lấy từ khai báo đã kiểm lúc mở phần mềm, không lấy từ người dùng.
Bảng khác nối với khách (việc, danh sách) đọc ô qua COT_O rồi tach(): giá trị nằm trong d['o'] để không đè cột trùng tên.
"""
import datetime as dt
import json
from urllib.parse import urlsplit

from . import du_an
from .core import Loi, bo_dau, bo_dau_cau, chuoi, doc_int, ngay_vn
from .doc_xlsx import doc_ngay_o

O = du_an.O
HIEN = [t for t in du_an.TRUONG if not t.get('an')]
NHAP = [t for t in HIEN if t.get('nhap')]
COT_O = ''.join(f",c.{t['khoa']} o_{t['khoa']}" for t in HIEN if t['kieu'] != 'dai')
O_NHOM = O.get((du_an.D['nhom_khach'] or {}).get('khoa'))  # ô dùng để chia nhóm khách, None nếu dự án không khai
TEN = {t['khoa']: t['ten'] for t in du_an.TRUONG}


def _mang(v):
    try:
        v = json.loads(v or '[]') if isinstance(v, str) else v
    except ValueError:
        v = []
    return v if isinstance(v, list) else []


def _ngay(v, ten):
    """Ngày bất kỳ từ 1900 (có thể là ngày sinh), rỗng thì để trống."""
    if v in (None, ''):
        return ''
    try:
        n = dt.date.fromisoformat(v if isinstance(v, str) else '')
    except ValueError:
        n = None
    if not n or not 1900 <= n.year <= 2100:
        raise Loi(f'{ten} chưa đúng')
    return n.isoformat()


def link_fb(v):
    """Link trang Facebook của khách do nhân viên dán vào. Chỉ nhận đúng trang Facebook, Messenger; CRM không tự mở link này."""
    s = chuoi(v, 300)
    if not s:
        return ''
    s = s if '://' in s else 'https://' + s
    try:
        u = urlsplit(s)
        may = (u.hostname or '').lower()
        dung = u.scheme in ('http', 'https') and not u.username and u.port is None and len(u.path + u.query) > 1 and any(may == m or may.endswith('.' + m) for m in ('facebook.com', 'fb.com', 'm.me', 'messenger.com'))
    except ValueError:
        dung = False
    if not dung or any(k in s for k in ' "\'<>\\'):
        raise Loi('Link Facebook chưa đúng. Mở trang của khách rồi chép nguyên địa chỉ')
    return 'https://' + s.split('://', 1)[1]


def giai(d):
    """Dòng khách đọc từ dữ liệu: ô chọn nhiều thành mảng."""
    for t in du_an.TRUONG:
        if t['kieu'] == 'nhieu' and t['khoa'] in d:
            d[t['khoa']] = _mang(d[t['khoa']])
    return d


def tach(d):
    """Dòng đọc bằng COT_O: gom các ô vào d['o']."""
    d['o'] = giai({k[2:]: d.pop(k) for k in list(d) if k[:2] == 'o_' and k[2:] in O})
    return d


def doc(t, v, cu=False):
    """Giá trị gửi lên -> giá trị lưu. cu: giá trị đang có sẵn, giữ nguyên thay vì báo lỗi."""
    k, lc, ten = t['kieu'], t.get('lua_chon'), t['ten']
    if k == 'nhieu':
        if not isinstance(v, list) or any(not isinstance(x, str) or (x not in lc and not cu) for x in v):
            if cu:
                return '[]'
            raise Loi(f'{ten} không hợp lệ')
        return json.dumps([x for x in lc if x in v] + sorted({x for x in v if x not in lc}), ensure_ascii=False)
    if k == 'co':
        return 1 if v in (True, 1, '1') else 0
    try:
        if k == 'so':
            return doc_int(v, ten, -10**10)
        if k == 'ngay':
            return _ngay(v, ten)
    except Loi:
        if cu:
            return v
        raise
    s = chuoi(v) if k == 'dai' else chuoi(v, 300)
    if k == 'chon' and s and s not in lc and not cu:
        raise Loi(f'{ten} không hợp lệ')
    return s


def doc_het(b, cu=False):
    """{khóa: giá trị lưu} cho các ô có gửi lên."""
    return {k: doc(t, b[k], cu) for k, t in O.items() if k in b}


def nhan(t, v):
    """Danh sách chữ của một ô (ô chọn nhiều có thể nhiều chữ), rỗng = chưa có."""
    k = t['kieu']
    if k == 'nhieu':
        return [t['lua_chon'].get(x, str(x)) for x in _mang(v)]
    if k == 'co':
        return ['Có'] if v else []
    if k == 'ngay':
        return [ngay_vn(v)] if v else []
    return [str(v)] if v else []


def chu(t, v):
    return ', '.join(nhan(t, v))


def loc(q):
    """Điều kiện lọc từ các tham số o_<khóa> của ô có "loc": ([SQL], [tham số])."""
    dk, ts = [], []
    for t in du_an.TRUONG:
        v, c, k = q.get('o_' + t['khoa']), 'c.' + t['khoa'], t['kieu']
        if not t.get('loc') or v in (None, ''):
            continue
        if k in ('chu', 'dai'):
            dk.append(f'instr(bo_dau({c}),?)>0')
            v = bo_dau(chuoi(v, 100))
        elif k == 'nhieu':
            if v not in t['lua_chon']:
                raise Loi(f'{t["ten"]} không hợp lệ')
            dk.append(f'instr({c},?)>0')
            v = json.dumps(v, ensure_ascii=False)
        else:
            dk.append(f'{c}=?')
            v = doc(t, v)
        ts.append(v)
    return dk, ts


def tu_tep(t, s):
    """Chữ trong ô Excel -> (giá trị gửi lên hoặc None, True nếu hiểu hết). Không hiểu hết thì nơi gọi giữ chữ gốc vào ghi chú."""
    k, lc, x = t['kieu'], t.get('lua_chon'), bo_dau_cau(s)
    if k == 'co':
        return (1, True) if x in ('1', 'x', 'co', 'yes', 'true', 'dung') else (0, x in ('0', 'khong', 'no', 'false', 'sai'))
    if k == 'ngay':
        n = doc_ngay_o(s)
        return n or None, bool(n)
    if k == 'so':
        n = s.replace('.', '').replace(',', '').replace(' ', '')
        return (int(n), True) if n.isdecimal() and len(n) < 11 else (None, False)
    if k == 'chon':
        v = next((c for c in lc if bo_dau_cau(c) == x), None)
        return v, v is not None
    if k == 'nhieu':
        # "Khô xơ / dễ gãy; bạc sớm": khớp nguyên tên trước, rồi từng vế của tên
        ve = {**{bo_dau_cau(p): m for m, n in lc.items() for p in n.split('/') if p.strip()}, **{bo_dau_cau(m): m for m in lc}, **{bo_dau_cau(n): m for m, n in lc.items()}}
        chon, het = set(), True
        for doan in s.replace('\n', ',').replace(';', ',').split(','):
            for p in [doan] if bo_dau_cau(doan) in ve else doan.split('/'):
                if bo_dau_cau(p) in ve:
                    chon.add(ve[bo_dau_cau(p)])
                elif p.strip():
                    het = False
        return [m for m in lc if m in chon] or None, het
    return s, True
