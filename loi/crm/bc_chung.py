"""Phần chung của các báo cáo con: kỳ xem, kỳ trước để so, phạm vi nhân viên, điều kiện SQL. Mỗi báo cáo con một tệp bc_*.py."""
from .api_bao_cao import _ky, _ky_truoc, _nguoi
from .core import cong_ngay
from .doanh_so import DON, MUA  # noqa: F401  các báo cáo con lấy từ đây


class Ky:
    """k = Ky(x); k.tu, k.den, k.so_ngay, k.ai (None = cả đội), k.truoc = (từ, đến) của kỳ trước.
    k.trong('o.created') -> ('o.created>=? AND o.created<?', [từ, đến+1]) dùng được chỉ mục; k.trong(cột, truoc=True) cho kỳ trước.
    k.cua('o.user_id') -> ('', []) hoặc (' AND COALESCE(o.user_id,0)=?', [id])."""
    def __init__(self, x):
        self.tu, self.den, self.so_ngay = _ky(x.q)
        self.ai = _nguoi(x)
        self.truoc = _ky_truoc(self.tu, self.den, self.so_ngay)

    def trong(self, cot, truoc=False):
        a, b = self.truoc if truoc else (self.tu, self.den)
        return f'{cot}>=? AND {cot}<?', [a, cong_ngay(b, 1)]

    def cua(self, cot):
        return ('', []) if self.ai is None else (f' AND COALESCE({cot},0)=?', [self.ai])

    def ngay(self):
        return [cong_ngay(self.tu, i) for i in range(self.so_ngay)]
