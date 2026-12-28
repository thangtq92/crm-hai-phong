"""Phần tính của đón người mới (nguoi_moi.py): bốn mốc tới đâu, đọc bài hướng dẫn nào theo vị trí. Không đụng dữ liệu. Bài chỉ trỏ tới bài đã có ở huong-dan/bai/chung, không viết bài riêng.
Vị trí đoán theo chức danh trước, tên phòng sau; không khớp nhóm nào thì chỉ có bài về việc được giao."""
import datetime as dt
import re

from . import giao_viec
from .ns_ho_so import _khong_dau

MOC = (1, 7, 14, 30)
CHO_THEM = 3    # bắt đầu muộn: mốc đã qua có thêm ngần này ngày kể từ hôm bắt đầu

CHUNG = (('trang-cua-toi', 'Đọc Trang của tôi'), ('cham-cong', 'Chấm công'), ('trao-doi-noi-bo', 'Nhắn tin trong công ty'))
VIEC = ('viec-duoc-giao', 'Nhận và báo xong việc được giao')
# (các cụm chữ không dấu, bài). Xét từ trên xuống, nhóm hẹp đứng trước
VI_TRI = (
    ('ke toan|thu quy', (('chot-cong-tinh-luong', 'Chốt công, tính lương'), ('vi-sao-so-khac-nhau', 'Vì sao hai số khác nhau'))),
    ('nhan su|hanh chinh', (('ho-so-nhan-vien', 'Hồ sơ nhân viên'), ('don-tu', 'Đơn từ'))),
    ('cskh|cham soc', (('lich-cham-soc', 'Lịch chăm sóc khách'), ('khach-khieu-nai', 'Khách khiếu nại'))),
    ('media|quay|dung phim|thiet ke|editor', (('lam-video-phong-media', 'Làm video ở phòng Media'), ('ke-hoach-noi-dung', 'Kế hoạch nội dung'))),
    ('marketing|mkt|quang cao|ads|content|noi dung', (('quang-cao-co-lai-khong', 'Quảng cáo có lãi không'), ('ke-hoach-noi-dung', 'Kế hoạch nội dung'))),
    ('sale|sales|telesale|ban hang|kinh doanh|tu van', (('mot-ngay-voi-crm', 'Một ngày làm việc với CRM'), ('len-don-dung', 'Lên đơn cho đúng'), ('khach-khong-nghe-may', 'Khách không nghe máy'))),
    ('van hanh|kho|van don|dong goi', (('don-dang-o-dau', 'Đơn đang ở đâu'), ('xu-ly-don-hoan', 'Xử lý đơn hoàn'))),
    ('it|ky thuat|lap trinh', (('tai-khoan-du-an', 'Tài khoản và dự án'), ('cai-dat-he-thong', 'Cài đặt hệ thống'))))


def bai_cua(chuc_danh, phong, cham=1):
    """(bài chung ngày 1, bài theo vị trí). Mỗi bài là (mã bài, tên ngắn). Người không phải chấm công thì bỏ bài chấm công."""
    chung = tuple(b for b in CHUNG if cham or b[0] != 'cham-cong')
    for chu in (chuc_danh, phong):
        chu = _khong_dau(chu or '')
        for cum, bai in VI_TRI:
            if re.search(rf'\b(?:{cum})\b', chu):
                return chung, (VIEC, *bai)
    return chung, (VIEC,)


# ---------- Ngày, mốc ----------
def _doc_ngay(s):
    try:
        return dt.date.fromisoformat(s or '')
    except ValueError:
        return None


def ngay_thu(vao, nay):
    """Hôm nay là ngày thứ mấy, ngày vào làm là ngày 1. None nếu hồ sơ thiếu ngày vào làm."""
    a = _doc_ngay(vao)
    return (dt.date.fromisoformat(nay) - a).days + 1 if a else None


def tien_do(r, xong, viec, nay):
    """Bốn mốc của một đợt. r: dòng DOT; xong: tập khóa người mới đã đánh dấu; viec: phiếu việc đầu tiên hoặc None. Hàm thuần.
    tt của mốc: xong | sau (chưa tới) | lam (đang trong hạn) | tre. Bắt đầu muộn thì mốc đã qua được thêm vài ngày, không báo trễ oan."""
    vao, bd = _doc_ngay(r['ngay_vao']), r['bat_dau'][:10]
    chung, rieng = bai_cua(r['chuc_danh'], r['phong'], r['cham'])

    def bai(ds):
        return [{'k': 'bai:' + ma, 'ten': ten, 'bai': ma, 'xong': 'bai:' + ma in xong} for ma, ten in ds]
    cac = ([{'k': 'gap', 'ten': f"Gặp người đi kèm: {r['kem_ten']}", 'xong': 'gap' in xong}, *bai(chung)],
           [*bai(rieng), {'k': 'viec', 'ten': 'Làm xong việc nhỏ đầu tiên', 'xong': bool(viec and viec['tt'] == giao_viec.XONG)}],
           [{'k': 'hoi', 'ten': 'Nói với người đi kèm hoặc quản lý một chỗ còn vướng', 'xong': 'hoi' in xong}],
           [{'k': 'y', 'ten': 'Viết một điều nên sửa ở công ty', 'xong': bool(r['y_luc'])}])
    kq = []
    for so, viec_ in zip(MOC, cac):
        ngay = (vao + dt.timedelta(so - 1)).isoformat()
        han = ngay if ngay >= bd else (dt.date.fromisoformat(bd) + dt.timedelta(CHO_THEM)).isoformat()
        het = all(v['xong'] for v in viec_)
        kq.append({'so': so, 'ngay': ngay, 'viec': viec_, 'tt': 'xong' if het else 'tre' if nay > han else 'lam' if not kq or nay > kq[-1]['ngay'] else 'sau'})
    return kq
