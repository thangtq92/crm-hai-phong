"""Phần đọc trước khi mở việc ở dự án (yc_tro_ly.py): chọn dự án, tìm người đứng tên, hỏi các ô đầu vào, đọc ô từ lời giao. Không ghi gì."""
import re
from urllib.parse import quote

from . import du_an, nen, nv_ai_chat as CHAT, phong_marketing as M, yc_tu_xa
from .kinh_nghiem import bo_dau
from .nen import Loi

DUONG, CHO = '/noi-bo/dv/tro-ly', 8  # CHO: giây chờ dự án


# ---------- Chọn dự án, người đứng tên ----------
def sach(s, dai=300):
    """Chữ dự án trả về, trước khi vào nhóm chat hay màn: bỏ mã nhắc tên, che số điện thoại, email, khóa."""
    return CHAT.sach(yc_tu_xa.che(s if isinstance(s, str) else ''), dai)


def goi(da, method, duong, body=None, cho=CHO):
    """du_an.goi, câu lỗi của dự án đã lọc."""
    try:
        return du_an.goi(da, method, duong, body, cho)
    except Loi as e:
        raise Loi(sach(e.msg), e.code) from None


def ho_so(da, tk):
    """Mã người trong dự án, None khi chưa từng có hồ sơ ở đó. Hồ sơ bị đóng, chỉ xem, hay tài khoản đã khóa là bị rút quyền chứ không phải chưa có: ném Loi 403."""
    r = tk and nen.db().execute('SELECT v.nguoi_id,v.mo=1 AND t.hoat_dong=1 duoc FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id JOIN tai_khoan t ON t.id=v.tai_khoan_id WHERE v.tai_khoan_id=? AND d.ma=? AND v.nguoi_id IS NOT NULL', (tk, da)).fetchone()
    if r and not r['duoc']:
        raise Loi(f'Người giao việc đã bị đóng hồ sơ ở dự án {ten_da(da)} nên không giao việc ở đó được', 403)
    return r['nguoi_id'] if r else None


def co_ho_so(da, tk):
    try:
        return bool(ho_so(da, tk))
    except Loi:
        return False


def chon_du_an(chu, tk):
    """Dự án Dịch vụ được gọi đúng tên trong tin mà người giao có hồ sơ; không có thì dự án của công ty. '' là chưa có dự án nào."""
    ds, c = M.cac_du_an(), f" {' '.join(re.findall(r'[a-z0-9]+', bo_dau(chu)))} "
    ten = lambda d: f" {' '.join(re.findall(r'[a-z0-9]+', bo_dau(d['ten'])))} "  # noqa: E731
    co = sorted((d for d in ds if len(ten(d)) > 4 and ten(d) in c and co_ho_so(d['ma'], tk)), key=lambda d: -len(d['ten']))
    return co[0]['ma'] if co else next((d['ma'] for d in ds if d['ma'] == M.NHA), '')


def ten_da(da):
    r = nen.db().execute('SELECT ten FROM du_an WHERE ma=?', (da,)).fetchone()
    return r[0] if r else da


# ---------- Ô đầu vào ----------
def hoi_o(da, ma, ai):
    """Các ô vai này cần. Dự án bản cũ không có đường này nên trả 404; vai chưa nạp thì dự án trả co: false."""
    try:
        r = goi(da, 'GET', f'{DUONG}/o?skill={quote(ma)}&nguoi_id={ai}')
    except Loi as e:
        raise (Loi(f'Dự án {ten_da(da)} đang chạy bản cũ, chưa nhận việc từ đây. Cần đưa bản mới lên dự án', 404) if e.code == 404 else e) from None
    if not r.get('co'):
        raise Loi(f'Dự án {ten_da(da)} chưa có vai này hoặc đang tắt. Quản lý dự án vào Trợ lý chuyên môn, Kho bối cảnh, bấm Nhập gói', 404)
    return [o | {'ten': sach(o['ten'], 120)} for o in r.get('o') or [] if isinstance(o, dict) and isinstance(o.get('ma'), str) and isinstance(o.get('ten'), str)]


def _nhan(s):
    return ' '.join(re.findall(r'\w+', bo_dau(re.sub(r'\([^)]*\)', ' ', s))))


def tach(chu, o):
    """(đề bài, {mã ô: chữ}): dòng "Tên ô: nội dung" là ô, các dòng sau đó thuộc ô đó tới tên ô kế tiếp."""
    ten = {_nhan(v): i['ma'] for i in o for v in (i['ten'], i['ma'].replace('_', ' '))}
    de, kq, nay = [], {}, None
    for d in chu.split('\n'):
        m = re.match(r'[\s*•+-]*([^:：]{1,80})[:：]\s*(.*)', d)
        if m and _nhan(m[1]) in ten:
            nay = ten[_nhan(m[1])]
            kq[nay] = (kq.get(nay, '') + '\n' + m[2]).strip()
        elif nay:
            kq[nay] = (kq[nay] + '\n' + d).strip()
        else:
            de.append(d)
    return '\n'.join(de).strip(), {k: v for k, v in kq.items() if v}


def thieu(o, co):
    return [i for i in o if i.get('bat_buoc') and not co.get(i['ma'])]
