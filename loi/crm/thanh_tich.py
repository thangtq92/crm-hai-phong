"""Số để vinh danh và vẽ trang của từng người ở Trung tâm (GET /noi-bo/thanh-tich, /noi-bo/bay-ngay), xem GIAO-KEO.md mục 5.
Chỉ đọc. Không trả tên khách, số điện thoại hay nội dung tin. Tên trả về là tên người làm, dùng khi chưa nối được với tài khoản."""
import datetime as dt
import statistics

from . import du_an
from .core import bo_dau, cong_ngay, hom_nay, nho
from .luat import bo_mau
from .nguon import cau_hinh

GIO_MO, GIO_DONG = '08:00', '22:00'  # khách nhắn ngoài giờ này thì không tính vào tốc độ trả lời của ai
CHO_LAU = 12 * 60  # chờ quá từng này phút là bỏ lỡ hoặc khách không cần trả lời, không phải tốc độ gõ


def tra_loi(db, tu, den):
    """[[mã người hoặc None, tên, số phút đứng giữa, số lượt trả lời]]. Một lượt: từ tin đầu tiên khách chờ tới tin đầu tiên người của cửa hàng trả lời. Tin tự động không tính."""
    nguoi = {}
    for v in cau_hinh(db, 'chat_nv').values():  # người bên Pancake đã nối với nhân viên CRM
        if v.get('uid') and v.get('ten'):
            nguoi.setdefault(bo_dau(v['ten']), set()).add(v['uid'])
    hoi, cho, kq = None, None, {}
    for r in db.execute("SELECT hoi_id,luc,ben,ten FROM chat_tin WHERE luc>=? AND luc<? AND ben IN('khach','shop') ORDER BY hoi_id,luc", (tu, cong_ngay(den, 1))):
        if r[0] != hoi:
            hoi, cho = r[0], None
        if r[2] == 'khach':
            cho = cho or r[1]
        elif cho:
            phut = (dt.datetime.fromisoformat(r[1][:19]) - dt.datetime.fromisoformat(cho[:19])).total_seconds() / 60
            if r[3] and GIO_MO <= cho[11:16] < GIO_DONG and 0 <= phut <= CHO_LAU:
                kq.setdefault(' '.join(r[3].split()), []).append(phut)
            cho = None
    ra = []
    for ten, ds in kq.items():
        ai = nguoi.get(bo_dau(ten), ())
        ra.append([next(iter(ai)) if len(ai) == 1 else None, ten, round(statistics.median(ds), 1), len(ds)])
    return ra


def dung_hen(db, tu, den):
    """[[mã người, số việc tới hạn, số việc làm đúng hẹn]], cùng cách tính với báo cáo Nhân sự, không gồm khách mẫu."""
    from .bc_nhan_su import DUNG_HEN  # muộn để khỏi vòng
    nay = hom_nay()
    return [[r['ai'], r['viec_han'] or 0, r['dung_hen'] or 0] for r in db.execute(f"{DUNG_HEN} AND {bo_mau(db, 'customer_id')} GROUP BY 1", (tu, min(den, nay), nay)) if r['ai'] and r['viec_han']]


def du_lieu(db, tu, den):
    # hom_nay nằm trong khóa: việc hẹn hôm nay sang ngày mai mới thành trễ
    k = (tu, den, hom_nay())
    return {'tra_loi': nho(db, 'tt_tra_loi', k, lambda: tra_loi(db, tu, den), 4), 'viec': nho(db, 'tt_dung_hen', k, lambda: dung_hen(db, tu, den), 4),
            'ads': nho(db, 'tt_ads', k, lambda: du_an.luat().ads_theo_nguoi(db, tu, den), 4)}


def bay_ngay(db, ai, den):
    """[[ngày, đơn, tiền]] bảy ngày tới `den` của một người, đúng nguồn của màn Doanh số."""
    kq = []
    for i in range(-6, 1):
        n = cong_ngay(den, i)
        ds = nho(db, 'tt_ban_ngay', n, lambda n=n: du_an.luat().ban_theo_nguoi(db, n, n), 10)
        cua = [r for r in ds if r['id'] == ai]
        kq.append([n, sum(r['don'] or 0 for r in cua), sum(r['tien'] or 0 for r in cua)])
    return kq
