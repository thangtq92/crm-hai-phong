"""Kỳ của màn Chỉ số và các ô tuần làm nên nó. dv_ky.py dùng để gộp số.

Ô nhỏ nhất là tuần của tháng như màn nhập: ngày 1-7, 8-14, 15-21, 22-28, 29 tới hết tháng. Mỗi kỳ là một danh sách ô, nên không số nào bị đếm hai lần hay rơi mất:
  tháng = mọi ô của tháng; quý = ô của 3 tháng; năm = ô của 12 tháng; tuần trên màn = đúng một ô, mã '2026-12-T4'.
  Tuần lịch (mã ISO '2026-W53', cổng đối tác và báo cáo dùng) có thể vắt qua hai tháng: ô nào có quá nửa số ngày nằm trong tuần thì thuộc tuần đó.
Mã quý, năm, tuần lịch theo dv_ht.ma_ky."""
import re

from . import dv_ht, dv_kpi as K
from .core import Loi, cong_ngay

LOAI_KY = {'tuan': 'tuần', 'thang': 'tháng', 'quy': 'quý', 'nam': 'năm'}
O_TUAN = re.compile(r'(\d{4}-\d\d)-T([1-5])')


def ngay_o(thang, t):
    return f'{thang}-{t * 7 - 6:02d}', f'{thang}-{K.cuoi_tuan(thang, t):02d}'


def cac_thang(ky):
    a, b = dv_ht.khoang(ky)
    n = (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])
    return [K.lui_thang(b[:7], i) for i in range(n, -1, -1)]


def o_cua(ky):
    """[(tháng, tuần của tháng)] của một kỳ, theo thứ tự ngày. Mã sai thì ném Loi."""
    if m := O_TUAN.fullmatch(ky):
        dv_ht.khoang(m[1])
        if int(m[2]) > K.so_tuan(m[1]):
            raise Loi('Tháng này không có tuần đó')
        return [(m[1], int(m[2]))]
    moi = [(th, t) for th in cac_thang(ky) for t in range(1, K.so_tuan(th) + 1)]
    if '-W' not in ky:
        return moi
    a, b = dv_ht.khoang(ky)
    return [(th, t) for th, t in moi if a <= f'{th}-{(t * 7 - 6 + K.cuoi_tuan(th, t)) // 2:02d}' <= b]


def loai_cua(ky):
    return 'tuan' if '-W' in ky or '-T' in ky else 'quy' if '-Q' in ky else 'thang' if len(ky) == 7 else 'nam'


def ma_ky(loai, ngay):
    return f'{ngay[:7]}-T{min(5, (int(ngay[8:10]) + 6) // 7)}' if loai == 'tuan' else dv_ht.ma_ky(loai, ngay)


def ke(ky, buoc=-1):
    """Kỳ liền trước (-1) hoặc liền sau (1)."""
    if '-W' in ky:
        a, b = dv_ht.khoang(ky)
        return dv_ht.ma_ky('tuan', cong_ngay(a, -1) if buoc < 0 else cong_ngay(b, 1))
    o = o_cua(ky)
    return ma_ky(loai_cua(ky), cong_ngay(ngay_o(*o[0])[0], -1) if buoc < 0 else cong_ngay(ngay_o(*o[-1])[1], 1))


def khoang(ky):
    """(ngày đầu, ngày cuối) mà con số của kỳ này thật sự bao gồm."""
    o = o_cua(ky)
    return ngay_o(*o[0])[0], ngay_o(*o[-1])[1]


def ten(ky, ngan=False):
    loai = loai_cua(ky)
    if loai != 'tuan':
        return dv_ht.ten_ky(ky) if not ngan else f'T{int(ky[5:])}' if loai == 'thang' else f'{ky[5:]}/{ky[2:4]}' if loai == 'quy' else ky
    (a, b), ngay = khoang(ky), lambda d: f'{d[8:]}/{d[5:7]}'
    chu = f'{a[8:]}–{ngay(b)}' if a[:7] == b[:7] else f'{ngay(a)}–{ngay(b)}'
    return chu if ngan else f'Tuần {chu}/{b[:4]}'


def doc_ky(db, loai, v, nay):
    """Kỳ người dùng chọn. Bỏ trống thì lấy kỳ này; riêng tuần chưa ai nhập số thì lấy tuần vừa qua."""
    if loai not in LOAI_KY:
        raise Loi('Chọn kỳ tuần, tháng, quý hoặc năm')
    if v:
        if not isinstance(v, str) or loai_cua(v) != loai:
            raise Loi('Kỳ không hợp lệ')
        o_cua(v)
        if not '2015' <= v[:4] <= '2099':
            raise Loi('Kỳ không hợp lệ')
        return v
    ky = ma_ky(loai, nay)
    if loai == 'tuan':
        th, t = o_cua(ky)[0]
        if not db.execute('SELECT 1 FROM dv_kpi_so s JOIN dv_kpi k ON k.id=s.kpi_id WHERE k.bo=0 AND k.thang=? AND s.tuan=? LIMIT 1', (th, t)).fetchone():
            return ke(ky)
    return ky
