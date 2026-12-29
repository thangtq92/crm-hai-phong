"""Kỳ "cả hợp đồng" của dự án Dịch vụ: mã 'HD-<mã hợp đồng gốc>', thời hạn, các kỳ con. Kế hoạch (dv_ke_ky.py) và báo cáo gửi khách (dv_bct_ky.py) cùng dùng.

Chỉ hợp đồng gốc đang hiệu lực. Tên hợp đồng chỉ đưa cho người có quyền hop-dong, nơi gọi phải kiểm bằng can()."""
import re

from . import dv_ht as H
from .core import Loi, cong_ngay, hom_nay, rows

QUY, NAM = 20, 20  # quá chừng này quý thì chia theo năm; quá chừng này năm thì coi là gõ nhầm ngày
MA = re.compile(r'HD-[1-9]\d{0,9}')


def can(x):
    if not (x.co('hop-dong') and x.co('xem_het')):
        raise Loi('Phần theo hợp đồng cần quyền xem Hợp đồng', 403)


def ds(db, co_bc=False):
    """[{id, ma, ten, tu, den, thieu, tt, chia}] đang hiệu lực, mới trước. co_bc: thêm hợp đồng đã hết mà có báo cáo, để đọc lại; bỏ hợp đồng chưa tới ngày bắt đầu."""
    them, a = ("OR EXISTS(SELECT 1 FROM dv_bct b WHERE b.tuan='HD-'||h.id)", (hom_nay(),)) if co_bc else ('', ('9999',))
    ra = rows(db.execute(f"""SELECT * FROM (SELECT h.id,h.so,h.ten,COALESCE(NULLIF(h.tu,''),NULLIF(h.ky,''),substr(h.created,1,10)) tu,h.den,h.tt,h.chia FROM dv_hd h
        WHERE h.bo=0 AND h.loai='hd' AND (h.tt=1 {them})) WHERE tu<=? ORDER BY tt<>1,tu DESC,id DESC LIMIT 50""", a))
    for h in ra:
        so = h.pop('so')
        h |= dict(ma=f"HD-{h['id']}", ten=f"{so}: {h['ten']}" if so else h['ten'], thieu=not h['den'])
        # thiếu ngày hết: tính tới hết quý này, màn phải nói rõ
        h['den'] = h['den'] or H.khoang(H.ma_ky('quy', max(hom_nay(), h['tu'])))[1]
    return ra


def tim(ra, ma):
    """Hợp đồng mã `ma` trong danh sách ds(), để trống thì lấy hợp đồng đầu."""
    h = next((h for h in ra if not ma or h['ma'] == ma), None)
    if not h:
        raise Loi('Không có hợp đồng gốc đang hiệu lực này', 404)
    if int(h['den'][:4]) - int(h['tu'][:4]) > NAM:
        raise Loi(f'Thời hạn hợp đồng dài quá {NAM} năm, kiểm lại ngày bắt đầu, ngày hết')
    return h


def chia(tu, den):
    """(loại kỳ con, [{ma, ten, tu, den}]): theo quý, cắt theo thời hạn hợp đồng."""
    for loai in ('quy', 'nam'):
        ra, ngay = [], tu
        while ngay <= den:
            ma = H.ma_ky(loai, ngay)
            cuoi = min(H.khoang(ma)[1], den)
            ra.append(dict(ma=ma, ten=H.ten_ky(ma), tu=ngay, den=cuoi))
            ngay = cong_ngay(cuoi, 1)
        if len(ra) <= QUY:
            break
    return loai, ra
