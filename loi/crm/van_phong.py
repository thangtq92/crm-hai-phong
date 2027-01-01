"""Việc đã làm trong một ngày, cho màn Văn phòng ở Trung tâm (GET /noi-bo/van-phong), xem GIAO-KEO.md mục 5.
Chỉ đọc. Không trả tên, số điện thoại hay nội dung về khách: chỉ có giờ, ai làm, loại việc và số tiền của đơn."""
from . import du_an, rules
from .core import bay_gio, cong_ngay, hom_nay, nho
from .doanh_so import DON, TINH
from .luat import bo_mau

BAY = ('viec_han', 'dung_hen', 'lien_he', 'ngay_lam', 'nhan', 'chot')  # số thô 7 ngày, cùng cách tính với báo cáo Nhân sự
TOI_DA = 3000  # số việc mỗi loại trong một ngày
# loại: (câu lấy giờ, người, tiền). Tham số luôn là (đầu ngày, đầu ngày sau, giới hạn)
CAU = {
    'don': f"SELECT o.created luc, o.user_id ai, o.total tien FROM orders o WHERE {DON} AND o.loai='Bán' AND o.created>=? AND o.created<? ORDER BY 1 LIMIT ?",
    'doi': f"SELECT o.created luc, o.user_id ai, o.total tien FROM orders o WHERE {DON} AND o.loai<>'Bán' AND o.created>=? AND o.created<? ORDER BY 1 LIMIT ?",  # đơn đổi: chỉ góp tiền thu thêm
    'giao': f"SELECT o.closed_at luc, o.user_id ai, o.total tien FROM orders o WHERE {TINH} AND o.status='Giao thành công' AND o.closed_at>=? AND o.closed_at<? ORDER BY 1 LIMIT ?",
    'lien_he': "SELECT created luc, user_id ai, 0 tien FROM activities WHERE type='lien_he' AND created>=? AND created<? ORDER BY 1 LIMIT ?",
    'viec': "SELECT done_at luc, owner_id ai, 0 tien FROM tasks WHERE +status='xong' AND done_at>=? AND done_at<? ORDER BY 1 LIMIT ?",
}


def du_lieu(db, ngay):
    """{loại: [[HH:MM:SS, mã người hoặc None, tiền]], khong_gio: [[mã người hoặc None, số đơn, tiền]]} của ngày đó."""
    k = (ngay, cong_ngay(ngay, 1), TOI_DA)
    t = bo_mau(db, 'customer_id')
    kq = {loai: [[r['luc'][11:19] or '00:00:00', r['ai'], r['tien'] or 0] for r in db.execute(cau.replace(' ORDER BY', f' AND {t} ORDER BY'), k)] for loai, cau in CAU.items()}
    kq['khong_gio'] = _khop(kq, du_an.luat().ban_theo_nguoi(db, ngay, ngay))
    if ngay == hom_nay():
        kq['tung_nguoi'] = tung_nguoi(db, ngay, bay_gio()[11:16])
    return kq


def tung_nguoi(db, nay, gio):
    """[[mã người, {viec: [[mức ưu tiên, loại việc, số]], hen: [giờ, loại]|None, bay: {số thô 7 ngày}}]]: việc đang giữ lúc này và 7 ngày gần nhất tính cả hôm nay.
    Mức ưu tiên xếp như màn Việc hôm nay: sự cố, đến giờ hẹn, quá hạn, trong hôm nay."""
    kq, t = {}, bo_mau(db, 'customer_id')
    cua = lambda i: kq.setdefault(i, dict(viec=[], hen=None, bay=dict.fromkeys((*BAY, 'don', 'tien'), 0)))  # noqa: E731
    for r in db.execute(f"""SELECT owner_id ai, CASE WHEN kind='su_co' THEN 0 WHEN due=? AND gio<>'' AND gio<=? THEN 1 WHEN due<? THEN 2 ELSE 3 END uu, kind, COUNT(*) so
        FROM tasks WHERE status='cho' AND due<=? AND owner_id IS NOT NULL AND NOT ({rules.MOC_GOP}) AND {t} GROUP BY 1,2,3 ORDER BY 1,2,4 DESC""", (nay, gio, *[nay] * 4)):
        cua(r['ai'])['viec'].append([r['uu'], r['kind'], r['so']])
    for r in db.execute(f"SELECT owner_id ai, MIN(gio) gio, kind FROM tasks WHERE status='cho' AND due=? AND gio>? AND owner_id IS NOT NULL AND {t} GROUP BY 1", (nay, gio)):
        cua(r['ai'])['hen'] = [r['gio'], r['kind']]
    for i, so in nho(db, 'van_phong_bay', nay, lambda: _bay_ngay(db, cong_ngay(nay, -6), nay)).items():
        cua(i)['bay'].update(so)
    return [[i, d] for i, d in kq.items()]


def _bay_ngay(db, tu, den):
    from .bc_nhan_su import _so  # muộn để khỏi vòng
    kq = {i: {c: d[c] or 0 for c in BAY} for i, d in _so(db, tu, den, ca_mau=False)[0].items()}
    for r in du_an.luat().ban_theo_nguoi(db, tu, den):  # doanh số lấy đúng nguồn của màn Doanh số
        if r['id']:
            d = kq.setdefault(r['id'], {})
            d.update(don=d.get('don', 0) + (r['don'] or 0), tien=d.get('tien', 0) + (r['tien'] or 0))
    mau = {r[0] for r in db.execute('SELECT id FROM users WHERE mau=1')}
    return {i: d for i, d in kq.items() if i not in mau or any(d.values())}  # người mẫu chỉ còn khi đang đứng tên việc thật


def _khop(kq, ban):
    """Doanh số phải bằng màn Doanh số và Tổng quan. Phần có trong số tổng mà không có giờ (nhập từ bảng cũ) trả riêng.
    Ngày mà số tổng không lấy từ đơn trong CRM thì bỏ các đơn đó ra, không cộng hai nguồn."""
    co, tong = {}, {}
    for loai in ('don', 'doi'):
        for _, ai, tien in kq[loai]:
            c = co.setdefault(ai, [0, 0])
            c[0] += loai == 'don'
            c[1] += tien
    for r in ban:
        t = tong.setdefault(r['id'], [0, 0])
        t[0] += r['don'] or 0
        t[1] += r['tien'] or 0
    thieu = {ai: [tong.get(ai, [0, 0])[i] - co.get(ai, [0, 0])[i] for i in (0, 1)] for ai in {*co, *tong}}
    if any(min(t) < 0 for t in thieu.values()):
        kq['don'], kq['doi'], thieu = [], [], tong
    return [[ai, *t] for ai, t in thieu.items() if any(t)]
