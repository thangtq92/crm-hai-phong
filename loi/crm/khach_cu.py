"""Khách cũ chưa ai chăm: ai gọi được, thuộc nhóm nào, gọi ai trước. Dùng chung cho Chia khách cũ, Quy trình chăm lại và phần riêng của dự án.

Dự án nào giữ sẵn số gộp của khách (hạng, số đơn, tiền) thì thay Luat.khach_cu; không thì tính từ đơn hàng.
"""
import datetime as dt
from functools import lru_cache

from . import du_an, quy_trinh, quyen, rules
from .core import cong_ngay, hom_nay, rows

NGHI_GOI = 7     # vừa liên hệ trong ngần này ngày thì chưa gọi lại
NHAN_HANG = 5    # chỉ biết ngày đặt mà chưa tới ngần này ngày thì coi như chưa nhận hàng, chưa gọi
MOI_NGAY = 20    # số khách một người gọi được mỗi ngày, gợi ý ban đầu
MOI_MUA = 19     # mua trong ngần này ngày là vừa mua: hơn nửa khách quay lại là trong khoảng này
MAT = 180        # quá ngần này ngày thì lịch theo đơn cũ không còn ý nghĩa, chuyển sang mời quay lại
TIEN_TOI_DA = 5_000_000  # mua từ mức này trở lên được trọn 30 điểm tiền
LIEN_HE = ','.join(f"'{k}'" for k in rules.LIEN_HE)
# Gọi được: chưa từ chối, không dừng chăm, không vướng đơn đang đi hay khiếu nại, chưa ai liên hệ mấy ngày nay. Tham số: ngày
GOI_DUOC = """c.dnc=0 AND c.status NOT IN('Sai số','Không nhu cầu','Từ chối liên hệ')
  AND c.id NOT IN(SELECT customer_id FROM orders WHERE status IN('Chờ giao','Đang giao'))
  AND c.id NOT IN(SELECT customer_id FROM incidents WHERE status='Đang xử lý')
  AND c.id NOT IN(SELECT customer_id FROM activities WHERE type='lien_he' AND created>=?)"""
# Chưa có lịch: khách đã có việc chờ thì đang ở trong quy trình rồi, chỉ cần giao người
CHO_CHIA = f"c.owner_id IS NULL AND c.id NOT IN(SELECT customer_id FROM tasks WHERE status IN('cho','tam_dung')) AND {GOI_DUOC}"
NGAY_MUA = "CASE WHEN cu=1 OR COALESCE(delivered,'')='' THEN substr(created,1,10) ELSE substr(delivered,1,10) END"
# khóa, tên, giải thích, chọn sẵn. Thứ tự này cũng là thứ tự được gọi trước
_NHOM = (('vua_mua', 'Vừa mua lần đầu', '1 đơn, trong {moi} ngày gần đây', 1),
         ('keo', 'Nên kéo mua lần 2', '1 đơn, cách đây {moi1} đến {ngung} ngày', 1),
         ('quen', 'Khách quen', 'Từ 2 đơn, trong {mat} ngày gần đây', 1),
         ('nguoi', 'Đang nguội', '1 đơn, cách đây {ngung1} đến {mat} ngày', 0),
         ('lau', 'Lâu chưa mua', 'Lần mua cuối hơn {mat} ngày trước', 0),
         ('xac_minh', 'VIP cũ cần hỏi lại', 'Chỉ có ở danh sách VIP, chưa thấy đơn', 0),
         ('chua_mua', 'Chưa mua', 'Từng hỏi, hoặc đơn bị hoàn, hủy', 0))
TEN = {k: t for k, t, *_ in _NHOM}


def ds_nhom():
    """Như _NHOM, số ngày theo quy trình đang dùng."""
    n = quy_trinh.ngung()
    so = dict(moi=MOI_MUA, moi1=MOI_MUA + 1, ngung=n, ngung1=n + 1, mat=MAT)
    return [(k, t, m.format(**so), s) for k, t, m, s in _NHOM]


def ngay_nay():
    return dt.date.fromisoformat(hom_nay())


@lru_cache(5000)  # hàng nghìn khách nhưng chỉ vài trăm ngày mua khác nhau
def _so(ngay):
    return dt.date.fromisoformat(ngay[:10]).toordinal()


def cach(ngay, nay):
    """Số ngày từ `ngay` tới `nay` (chuỗi hoặc date)."""
    return (_so(nay) if isinstance(nay, str) else nay.toordinal()) - _so(ngay)


def nhom(c, nay):
    """Nhóm của một khách; 'cho' = vừa mua, đợi nhận hàng."""
    if not c['so_don_mua']:
        return 'chua_mua'
    if not c['mua_cuoi']:
        return 'xac_minh'
    n = cach(c['mua_cuoi'], nay)
    if n < NHAN_HANG and not c.get('da_nhan'):
        return 'cho'
    if n > MAT:
        return 'lau'
    if c['so_don_mua'] > 1:
        return 'quen'
    return 'vua_mua' if n <= MOI_MUA else 'keo' if n <= quy_trinh.ngung() else 'nguoi'


def diem_nhip(n):
    """0-40 điểm theo số ngày từ lần mua cuối: cao nhất lúc 5-90 ngày, chưa nhận hàng thì khoan mời, để lâu thì nguội dần."""
    if n < NHAN_HANG:
        return 0
    if n <= 90:
        return 40
    if n <= MAT:
        return 40 - (n - 90) * 20 / 90
    return max(5, 20 - (n - MAT) * 15 / 185)


def _tu_don(db, dk, ts):
    """Khách kèm số gộp tính từ đơn hàng. diem 0-100 = nhịp mua 40 + số lần mua 30 + tiền 30, trừ tới 40 theo tỷ lệ hoàn."""
    ds = rows(db.execute(f"""SELECT c.id,c.name,c.updated,COALESCE(d.so,0) so_don_mua,COALESCE(d.tien,0) tien_mua,COALESCE(d.cuoi,'') mua_cuoi,COALESCE(d.hoan,0) so_hoan,
          COALESCE(d.nhan=d.cuoi,0) da_nhan,'' hang,'' sale_cu,0 xac_minh
        FROM customers c LEFT JOIN (SELECT customer_id,SUM(ok AND loai='Bán') so,SUM(CASE WHEN ok THEN total ELSE 0 END) tien,MAX(CASE WHEN ok AND loai='Bán' THEN n END) cuoi,
            MAX(CASE WHEN ok AND loai='Bán' AND cu=0 AND delivered<>'' THEN n END) nhan,SUM(status='Hoàn hàng') hoan
          FROM (SELECT customer_id,loai,total,cu,delivered,status,status='Giao thành công' ok,{NGAY_MUA} n FROM orders) GROUP BY 1) d ON d.customer_id=c.id
        WHERE {dk}""", ts))
    nay = ngay_nay()
    for c in ds:
        d = diem_nhip(cach(c['mua_cuoi'], nay)) if c['mua_cuoi'] else 0
        d += min(c['so_don_mua'], 4) * 7.5 + min(c['tien_mua'] / TIEN_TOI_DA, 1) * 30
        if c['so_hoan']:
            d -= 40 * c['so_hoan'] / (c['so_hoan'] + c['so_don_mua'])
        c['diem'] = max(0, round(d))
    return ds


def doc(db):
    """Khách cũ gọi được, chưa giao ai, chưa có lịch: id, so_don_mua, tien_mua, mua_cuoi, hang, sale_cu, xac_minh, diem."""
    ts = [cong_ngay(hom_nay(), -NGHI_GOI)]
    ds = du_an.luat().khach_cu(db, CHO_CHIA, ts)
    return _tu_don(db, CHO_CHIA, ts) if ds is None else ds


def nguoi_nhan(db):
    """Người được nhận khách. chinh = chỉ thấy khách của mình (sale, CSKH), chọn sẵn; trưởng nhóm thì để quản lý tự chọn."""
    ra = []
    for u in rows(db.execute('SELECT id,name,role FROM users WHERE active=1 ORDER BY name')):
        if quyen.la_sale(db, u['role']):
            ra.append(dict(id=u['id'], name=u['name'], chinh='xem_het' not in quyen.cua(db, u['role'])))
    return ra
