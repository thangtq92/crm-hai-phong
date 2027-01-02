"""Phần chung của các báo cáo con: kỳ xem, kỳ trước để so, phạm vi nhân viên, điều kiện SQL. Mỗi báo cáo con một tệp bc_*.py."""
import calendar
import datetime as dt

from . import du_an, quyen
from .core import Loi, cong_ngay, doc_int, doc_ngay, hom_nay
from .doanh_so import DON, MUA, TINH_TU  # noqa: F401  các báo cáo con lấy từ đây

TOI_DA_NGAY = 366
TOP_SP = 8  # danh mục tới số này thì hiện đủ, nhiều hơn thì hiện mấy mã bán chạy và gộp phần còn lại


def _co_nhu_cau():
    """Khách đã nói nhu cầu: có ô chia nhóm khách của dự án (không khai thì ô hồ sơ bất kỳ), hoặc có mong muốn."""
    nk = du_an.D['nhom_khach']
    o = [nk['khoa']] if nk else [t['khoa'] for t in du_an.TRUONG if t['kieu'] in ('chu', 'dai', 'chon', 'nhieu') and not t.get('an')]
    return '(' + ' OR '.join([*(f"COALESCE(c.{k},'') NOT IN('','[]')" for k in o), "TRIM(COALESCE(c.wish,''))<>''"]) + ')'


def _ky(q):
    den = doc_ngay(q.get('den'), 'Đến ngày', False) or hom_nay()
    tu = doc_ngay(q.get('tu'), 'Từ ngày', False) or den[:8] + '01'
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    so = (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days + 1
    if so > TOI_DA_NGAY:
        raise Loi(f'Chỉ xem được tối đa {TOI_DA_NGAY} ngày mỗi lần')
    return tu, den, so


def _nguoi(x):
    """None = tất cả; 0 = chưa giao; còn lại là id nhân viên. Sale luôn chỉ là chính mình."""
    if not x.co('xem_het'):
        return x.user['id']
    if x.q.get('owner') in (None, ''):
        return None
    n = doc_int(x.q['owner'], 'Nhân viên')
    if n and not x.db.execute('SELECT 1 FROM users WHERE id=?', (n,)).fetchone():
        raise Loi('Không tìm thấy nhân viên')
    return n


def _gop(db, cte, tham, nhanh):
    """Đọc bảng một lần rồi cộng theo nhiều cách chia ngay trong kho dữ liệu: {cách chia: {giá trị: dòng}}. nhanh = [(cách chia, cột chia, các cột cộng, điều kiện)]."""
    cau = ' UNION ALL '.join(f"SELECT '{n}' k_, {cot} v_, {tinh} FROM d{f' WHERE {dk}' if dk else ''} GROUP BY 2" for n, cot, tinh, dk in nhanh)
    kq = {n: {} for n, *_ in nhanh}
    for r in db.execute(f'WITH d AS MATERIALIZED ({cte}) {cau}', tham):
        kq[r['k_']][r['v_']] = r
    return kq


def _ky_truoc(tu, den, so_ngay, theo_ky=False):
    """Kỳ để so sánh. Từ đầu tháng thì so cùng ngày của tháng (quý) trước, trọn tháng thì so trọn tháng; theo_ky: màn đang xem mốc kỳ riêng của dự án thì so theo luat.ky_so; còn lại lùi đúng số ngày."""
    a, b = dt.date.fromisoformat(tu), dt.date.fromisoformat(den)
    if theo_ky and so_ngay > 1 and (rieng := du_an.luat().ky_so(tu, den)):
        return rieng
    if a.day != 1 or so_ngay == 1:  # một ngày, kể cả ngày 1, thì so với ngày liền trước
        return cong_ngay(tu, -so_ngay), cong_ngay(tu, -1)
    lui = (b.year - a.year) * 12 + b.month - a.month + 1
    lui = 3 if lui == 2 else lui  # tháng thứ hai của quý vẫn so với quý trước

    def truoc(d, cuoi_thang):
        n = d.year * 12 + d.month - 1 - lui
        y, m = n // 12, n % 12 + 1
        het = calendar.monthrange(y, m)[1]
        return dt.date(y, m, het if cuoi_thang else min(d.day, het)).isoformat()
    return truoc(a, False), truoc(b, b.day == calendar.monthrange(b.year, b.month)[1])


def thieu_truoc(tu, den, truoc_tu):
    """Ngày CRM bắt đầu tính số, khi kỳ đem so bắt đầu trước ngày đó nên thiếu số; '' là đủ. Màn thấy khác '' thì không ghi tăng giảm."""
    return TINH_TU if tu != den and truoc_tu < TINH_TU else ''


class Ky:
    """k = Ky(x); k.tu, k.den, k.so_ngay, k.ai (None = cả đội), k.truoc = (từ, đến) của kỳ trước.
    k.trong('o.created') -> ('o.created>=? AND o.created<?', [từ, đến+1]) dùng được chỉ mục; k.trong(cột, truoc=True) cho kỳ trước.
    k.cua('o.user_id') -> ('', []) hoặc (' AND COALESCE(o.user_id,0)=?', [id])."""
    def __init__(self, x, gom=False):
        """gom: nhận thêm owner=ql (cả cấp quản lý), khi đó k.ai = 'ql'."""
        self.tu, self.den, self.so_ngay = _ky(x.q)
        self.ql = quyen.loc_quan_ly(x.db, '{}') if gom and x.q.get('owner') == 'ql' and x.co('xem_het') else None
        self.ai = 'ql' if self.ql else _nguoi(x)
        self.truoc = _ky_truoc(self.tu, self.den, self.so_ngay)

    def trong(self, cot, truoc=False):
        a, b = self.truoc if truoc else (self.tu, self.den)
        return f'{cot}>=? AND {cot}<?', [a, cong_ngay(b, 1)]

    def cua(self, cot):
        if self.ql:
            return ' AND ' + self.ql[0].format(cot), [*self.ql[1]]
        return ('', []) if self.ai is None else (f' AND COALESCE({cot},0)=?', [self.ai])

    def ngay(self):
        return [cong_ngay(self.tu, i) for i in range(self.so_ngay)]
