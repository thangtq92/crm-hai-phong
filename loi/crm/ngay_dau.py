"""Năm việc ngày đầu của công ty thuê phần mềm, và mốc của tuần đầu (kết quả tuần đầu ở tuan_dau.py). Chỉ có ở bản khách thuê (Trung tâm mở dự án kèm HP_KHACH), dự án bán lẻ.

Việc nào làm rồi thì đọc từ chính dữ liệu, không ai bấm để đánh dấu. Dữ liệu mẫu không tính.
Ngày đầu = ngày của dòng nhật ký đầu tiên: dự án vừa tạo xong là có dòng thêm người quản lý."""
import datetime as dt
import json
import os

from . import du_an
from .core import KetNoiDoc, cong_ngay, hom_nay
from .doanh_so import TINH

CO = bool(os.environ.get('HP_KHACH')) and not du_an.DV
TUAN = 7          # kết quả tuần đầu mở từ ngày thứ 7
THOI_NHAC = 30    # qua ngày này là công ty đã chạy lâu: Dashboard thôi hiện cả hai phần, trang tuần đầu vẫn mở được
TAY = 5           # công ty ít khách, gõ tay: từ ngần này khách thì coi là đã nạp
NHAP_TEP = 'Nhập khách từ tệp'
PHAN = {'viec': 'nd_an_viec', 'tuan': 'nd_an_tuan'}   # khóa trong users.tuy_chon
DA_XEM = 'nd_xem_viec'
HANG_MAU = "ma GLOB 'mau-[0-9]' AND ten LIKE '%(mẫu)'"  # cùng điều kiện với lúc xóa hàng mẫu ở mau_kho.py, bài kiểm so hai nơi


def cua(user):
    """Người này có phần ngày đầu, tuần đầu không: chủ công ty ở bản khách thuê."""
    return CO and user.get('chu') is True


def _co(db, cau, *a):
    return db.execute(f'SELECT EXISTS({cau})', a).fetchone()[0] == 1


def _khach_that(db):
    """Số khách thật, đếm tới TAY là dừng."""
    return db.execute('SELECT COUNT(*) FROM (SELECT 1 FROM customers WHERE mau=0 LIMIT ?)', (TAY,)).fetchone()[0]


def tuy_chon(user):
    return json.loads(user.get('tuy_chon') or '{}')


def dat(db, uid, khoa, v):
    """Ghi một khóa vào tùy chọn của người đó, giữ nguyên các khóa khác. Gọi được cả trong lượt chỉ đọc."""
    lenh = 'UPDATE users SET tuy_chon=json_set(tuy_chon,?,?) WHERE id=?', ('$.' + khoa, v, uid)
    if isinstance(db, KetNoiDoc):
        db.cho_ghi.append(lenh)
    else:
        db.execute(*lenh)


def da_xem_viec(x):
    """Màn Việc hôm nay vừa được gửi cho chủ công ty: nhớ lần đầu. Chưa có khách thật thì màn chưa có gì để xem nên chưa tính."""
    if cua(x.user) and not tuy_chon(x.user).get(DA_XEM) and _khach_that(x.db):
        dat(x.db, x.user['id'], DA_XEM, hom_nay())


def viec(db, user):
    """[{khoa, xong}] theo thứ tự nên làm."""
    so = _khach_that(db)
    xong = {
        'nguoi': _co(db, 'SELECT 1 FROM users WHERE mau=0 AND id<>?', user['id']),
        'khach': so >= TAY or so > 0 and _co(db, 'SELECT 1 FROM nhat_ky WHERE viec=?', NHAP_TEP),
        'san_pham': _co(db, f'SELECT 1 FROM san_pham WHERE dang_ban=1 AND gia>0 AND gia_duyet=1 AND NOT ({HANG_MAU})'),  # nhân viên lên đơn được, cùng điều kiện với hang.doc_dong
        'don': so > 0 and _co(db, f"SELECT 1 FROM orders o JOIN customers c ON c.id=o.customer_id WHERE c.mau=0 AND o.loai='Bán' AND {TINH}"),
        'viec': bool(tuy_chon(user).get(DA_XEM)),
    }
    return [{'khoa': k, 'xong': bool(v)} for k, v in xong.items()]


def moc(db):
    """{ngay: hôm nay là ngày thứ mấy, tu, den: bảy ngày đầu, den không vượt hôm nay, mo_tu: ngày mở trang kết quả, tron: đã hết tuần đầu}."""
    r, nay = db.execute('SELECT created FROM nhat_ky ORDER BY id LIMIT 1').fetchone(), hom_nay()
    tu = min(r[0][:10], nay) if r else nay
    cuoi = cong_ngay(tu, TUAN - 1)
    return {'ngay': (dt.date.fromisoformat(nay) - dt.date.fromisoformat(tu)).days + 1, 'tu': tu, 'den': min(cuoi, nay), 'mo_tu': cuoi, 'tron': nay > cuoi}


def tinh_hinh(db, user):
    """Phần hiện ở Dashboard. viec rỗng: đã đủ năm việc, đã ẩn, hoặc đã lâu. cho_duyet: có hàng thật mà chưa duyệt giá, nhân viên chưa bán được. tuan: None khi chưa tới ngày, đã ẩn, hoặc đã lâu."""
    an, m, ds = tuy_chon(user), moc(db), []
    if m['ngay'] <= THOI_NHAC and not an.get(PHAN['viec']):
        ds = viec(db, user)
        ds = [] if all(v['xong'] for v in ds) else ds
    tuan = {k: m[k] for k in ('tu', 'den', 'tron')} if TUAN <= m['ngay'] <= THOI_NHAC and not an.get(PHAN['tuan']) else None
    cho_duyet = any(v['khoa'] == 'san_pham' and not v['xong'] for v in ds) and _co(db, f'SELECT 1 FROM san_pham WHERE dang_ban=1 AND gia_duyet=0 AND NOT ({HANG_MAU})')
    return {'viec': ds, 'tuan': tuan, 'cho_duyet': cho_duyet, 'co_khach': _khach_that(db) > 0}
