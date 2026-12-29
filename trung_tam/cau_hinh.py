"""Thông số của phần mềm mà chủ dự án đổi được không phải sửa mã. Mã nào cần thì gọi lay('kho_ma'), không viết thẳng giá trị.

Lưu ở ô cau_hinh trong bảng rieng; chưa đổi thì dùng giá trị sẵn có dưới đây. Mỗi thông số có khuôn riêng nên không trỏ được sang nơi lạ.
Không đưa vào đây: khóa, mật khẩu (ở khoa_ket_noi), cổng, thư mục, tài khoản chạy dịch vụ (đổi sai là CRM không mở được, để ở tệp dịch vụ trên máy chủ)."""
import json
import re

from . import goi_thue, len_ban, nen
from .nen import Loi, nhat_ky, route
from .so_yeu_cau import duoc_xem

# mã: (tên, dùng để làm gì, giá trị sẵn có, khuôn, câu báo khi sai)
MUC = {
    'kho_ma': ('Kho mã trên GitHub', 'Phòng Claude mở trang kiểm của từng nhánh', 'https://github.com/thangtq92/crm-hai-phong', re.compile(r'https://github\.com/[A-Za-z0-9-]{1,39}/[A-Za-z0-9_.-]{1,100}'), 'Địa chỉ có dạng https://github.com/tên/kho'),
    'tai_lieu': ('Tài liệu ghi yêu cầu', 'Sổ yêu cầu đọc việc mới từ Google Doc này', 'https://docs.google.com/document/d/1cXs2LeXfkZJl6nQ7j6Qa_faMx46diBasph7s3baYkkM', re.compile(r'https://docs\.google\.com/document/d/[A-Za-z0-9_-]{20,100}'), 'Mở Google Doc, chép địa chỉ bắt đầu bằng https://docs.google.com/document/d/'),
}


def _doc(d):
    r = d.execute("SELECT gia_tri FROM rieng WHERE khoa='cau_hinh'").fetchone()
    try:
        k = json.loads(r[0]) if r else {}
    except ValueError:
        return {}
    return k if isinstance(k, dict) else {}


def _ghi(ma, v):
    """v trống là bỏ giá trị riêng."""
    with nen.ghi() as d:
        k = _doc(d)
        k.pop(ma, None)
        if v:
            k[ma] = v
        d.execute("INSERT OR REPLACE INTO rieng VALUES('cau_hinh',?)", (json.dumps(k, ensure_ascii=False),))


def lay(ma):
    """Giá trị đang dùng. Ô lưu hỏng hoặc sai khuôn thì về giá trị sẵn có, không gọi ra địa chỉ lạ."""
    v = _doc(nen.db()).get(ma)
    return v if isinstance(v, str) and MUC[ma][3].fullmatch(v) else MUC[ma][2]


def _duoc(x):
    if goi_thue.LA_KHACH or not duoc_xem(x.user):
        raise Loi('Chỉ người duyệt bản mới dùng được phần này', 403)


@route('GET', '/tt/api/cau-hinh', vai=('chu',))
def xem(x):
    """-> {ds: [{ma, ten, viec, gia_tri, da_doi}]}"""
    _duoc(x)
    return {'ds': [{'ma': m, 'ten': t[0], 'viec': t[1], 'gia_tri': lay(m), 'da_doi': lay(m) != t[2]} for m, t in MUC.items()]}


@route('POST', '/tt/api/cau-hinh', vai=('chu',))
def luu(x):
    """{ma, gia_tri, mat_khau}. gia_tri trống là về giá trị sẵn có."""
    _duoc(x)
    ma, v = x.body.get('ma'), x.body.get('gia_tri')
    if not isinstance(ma, str) or ma not in MUC or not isinstance(v, str) or len(v) > 500:
        raise Loi('Yêu cầu chưa đúng')
    ten, _, _, khuon, cau = MUC[ma]
    v = v.strip()
    if v:  # chép từ trình duyệt thường kèm đuôi /edit?usp=...
        m = khuon.match(v)
        if not m or v[m.end():][:1] not in ('', '/', '?', '#'):
            raise Loi(cau)
        v = m[0]
    len_ban.can_mk(x)
    _ghi(ma, v)
    nhat_ky(x.user['id'], 'Thông số phần mềm', f"{ten}: {'đổi địa chỉ' if v else 'về giá trị sẵn có'}")
    return {'ok': True}
