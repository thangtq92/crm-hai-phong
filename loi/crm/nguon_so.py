"""Dòng "Nguồn: POS, lúc mấy giờ" đặt trên mọi màn có số bán hàng, kèm phần chờ xác nhận chưa cộng doanh thu.
Chỉ dự án khai `cho_rieng` ở ket_noi.pancake mới có. Các số lấy từ đúng hàm mà các màn khác dùng, không tính lại theo cách riêng."""
from . import du_an
from .core import doc_ngay, hom_nay, nho, route
from .doanh_so import CHO_XN, CON_HIEU_LUC, LA_CHO_RIENG

MAN = ('dashboard', 'don', 'bc_tong_quan', 'bc_doanh_so', 'bc_hieu_qua', 'ms_ads', 'ms_camp')  # có một trong các quyền này thì có màn cần dòng nguồn


def cho_xac_nhan(db, tu, den):
    """{so, tien} đơn POS Cake còn chờ xác nhận trong khoảng ngày tạo."""
    r = db.execute(f"SELECT COUNT(*), COALESCE(SUM(o.total),0) FROM orders o WHERE o.{CON_HIEU_LUC} AND {CHO_XN} AND o.created>=? AND o.created<?||'T99'", (tu, den)).fetchone()
    return dict(so=r[0], tien=r[1])


def goc(db):
    """{ten, luc}: nơi lấy số và lúc lấy trọn vẹn gần nhất. None nếu dự án không khai."""
    if not LA_CHO_RIENG:
        return None
    return dict(ten='POS', luc=db.execute("SELECT MAX(xong) FROM nguon_chay WHERE nguon='pancake' AND xong<>'' AND loi=''").fetchone()[0] or '')


def cua_ky(db, tu, den):
    """goc() thêm cho {so, tien}, don, tien của kỳ, và ads {don, dt, chi} nếu dự án có số quảng cáo."""
    g = goc(db)
    if not g:
        return None

    def tinh():
        luat = du_an.luat()
        ngay, qc = luat.so_ngay(db, tu, den)['ngay'].values(), luat.quang_cao(db, tu, den)['ads']
        return dict(cho=cho_xac_nhan(db, tu, den), don=sum(n['don_moi'] for n in ngay), tien=sum(n['doanh_so'] for n in ngay), ads=qc and {k: qc[k] for k in ('don', 'dt', 'chi')})
    return g | nho(db, 'nguon_so', (tu, den, hom_nay()), tinh, 8)


@route('GET', '/api/nguon_so', quyen=MAN)
def xem(x):
    """?tu=&den= . Bỏ trống ngày, hoặc người chỉ xem phần mình: chỉ có ten, luc. Dự án không khai: {}."""
    if x.q.get('tu') and x.q.get('den') and x.co('xem_het'):
        tu, den = doc_ngay(x.q['tu'], 'Từ ngày'), doc_ngay(x.q['den'], 'Đến ngày')
        kq = cua_ky(x.db, tu, den) or {}
        if kq and not x.co('ms_ads', 'ms_camp', 'bc_tong_quan', 'bc_hieu_qua'):
            kq['ads'] = None
        return kq
    return goc(x.db) or {}
