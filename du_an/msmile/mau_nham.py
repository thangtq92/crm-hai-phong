"""Mẫu quảng cáo sắp nhàm: tần suất tăng và tỷ lệ bấm giảm 3 ngày liền. Chỉ đọc số đã nạp sẵn, không gọi ra Facebook.

CRM hiện chưa nạp tần suất (số lần trung bình một người thấy bài), nên chưa bài nào được kết luận là sắp nhàm. Màn nói rõ còn thiếu gì, không lấy lượt hiện hay số khác thay vào.
Tỷ lệ bấm = lượt bấm vào liên kết chia lượt hiện, cả hai do Facebook báo."""
from crm.core import cong_ngay, rows

from . import ads_that
from .mau_qc import mau_tu_ten

SO_NGAY = 4        # ba lần giảm liền cần bốn ngày số
IT_HIEN = 500      # một ngày dưới từng này lượt hiện thì tỷ lệ bấm nhảy lung tung, chưa xét (đề xuất)
THU = ['nham', 'giam', 'on', 'it', 'thieu']


def _lien(ds, tang):
    return all((b > a) if tang else (b < a) for a, b in zip(ds, ds[1:]))


def xet(ngay, tan_suat=None):
    """ngay: SO_NGAY mục (lượt hiện, lượt bấm), cũ trước; None là ngày chưa có số. tan_suat: SO_NGAY số cùng thứ tự, None là chưa nạp.
    thieu: có ngày chưa có số, không coi là giảm. it: có ngày quá ít lượt hiện. giam: tỷ lệ bấm giảm 3 ngày liền nhưng tần suất không tăng hoặc chưa có. nham: đủ cả hai."""
    if len(ngay) != SO_NGAY or any(not n or not n[0] for n in ngay):
        return 'thieu'
    if any(h < IT_HIEN for h, _ in ngay):
        return 'it'
    if not _lien([b / h for h, b in ngay], False):
        return 'on'
    co_ts = tan_suat is not None and len(tan_suat) == SO_NGAY and all(t is not None for t in tan_suat)
    return 'nham' if co_ts and _lien(tan_suat, True) else 'giam'


def danh_sach(db):
    """Bài của camp đang bật, có tiêu tiền trong 4 ngày đủ số gần nhất. -> (các ngày, [{id, ten, camp, tk, ma, mau, chi, tt, ty_le [4 số hoặc None]}])"""
    nd = ads_that.ngay_du(db)
    if not nd:
        return [], []
    ngay = [cong_ngay(nd, i - SO_NGAY + 1) for i in range(SO_NGAY)]
    bai = {}
    for r in rows(db.execute("""SELECT n.qc_id id, n.ngay, n.chi, n.hien_thi, n.click, COALESCE(q.ten,'') ten, c.ten camp, c.tk, c.ma, COALESCE(g.mau,'') tay FROM fb_qc_ngay n
            JOIN fb_camp c ON c.id=n.camp_id LEFT JOIN fb_nhom h ON h.id=n.nhom_id LEFT JOIN fb_qc q ON q.id=n.qc_id LEFT JOIN mau_gan g ON g.qc_id=n.qc_id
            WHERE n.nguon='fb' AND c.mess=1 AND c.bat=1 AND COALESCE(h.bat,1)=1 AND n.ngay BETWEEN ? AND ?""", (ngay[0], nd))):
        b = bai.setdefault(r['id'], dict({k: r[k] for k in ('id', 'ten', 'camp', 'tk', 'ma')}, mau=mau_tu_ten(r['ten']) or r['tay'], chi=0, so={}))
        b['chi'] += r['chi']
        b['so'][r['ngay']] = (r['hien_thi'], r['click'])
    ds = []
    for b in bai.values():
        so = [b['so'].get(n) for n in ngay]
        del b['so']
        if b['chi'] > 0:
            ds.append(b | dict(tt=xet(so), ty_le=[round(s[1] / s[0] * 100, 2) if s and s[0] else None for s in so]))
    ds.sort(key=lambda b: (THU.index(b['tt']), -b['chi'], b['id']))
    return ngay, ds
