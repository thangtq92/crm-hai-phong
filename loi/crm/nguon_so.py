"""Dòng "Nguồn: POS, lúc mấy giờ" đặt trên mọi màn có số bán hàng, kèm phần chờ xác nhận chưa cộng doanh thu.
Chỉ dự án khai `cho_rieng` ở ket_noi.pancake mới có. Các số lấy từ đúng hàm mà các màn khác dùng, không tính lại theo cách riêng."""
from . import du_an
from .core import doc_ngay, hom_nay, nho, route, tien
from .doanh_so import CHO_XN, CHUA_LEN, CON_HIEU_LUC, LA_CHO_RIENG

MAN = ('dashboard', 'don', 'bc_tong_quan', 'bc_doanh_so', 'bc_hieu_qua', 'ms_ads', 'ms_camp')  # có một trong các quyền này thì có màn cần dòng nguồn


def cho_xac_nhan(db, tu, den):
    """{so, tien, chu} đơn POS Cake còn chờ xác nhận trong khoảng ngày tạo. Lượt khách để lại số chưa phải đơn, màn Đơn hàng cũng đếm riêng."""
    r = db.execute(f"SELECT COUNT(*), COALESCE(SUM(o.total),0) FROM orders o WHERE o.{CON_HIEU_LUC} AND {CHO_XN} AND NOT {CHUA_LEN} AND o.created>=? AND o.created<?||'T99'", (tu, den)).fetchone()
    return dict(so=r[0], tien=r[1], chu=f'Chờ xác nhận: {r[0]} đơn, {tien(r[1])}, chưa cộng doanh thu' if r[0] else '')


def goc(db):
    """{ten, luc, chu}: nơi lấy số và lúc lấy trọn vẹn gần nhất. None nếu dự án không khai."""
    if not LA_CHO_RIENG:
        return None
    luc = db.execute("SELECT MAX(xong) FROM nguon_chay WHERE nguon='pancake' AND xong<>'' AND loi=''").fetchone()[0] or ''
    return dict(ten='POS', luc=luc, chu='POS, ' + (f"lúc {luc[11:16]}{'' if luc[:10] == hom_nay() else f' ngày {luc[8:10]}/{luc[5:7]}'}" if luc else 'chưa lấy được số'))


def cua_ky(db, tu, den):
    """goc() thêm cho {so, tien}, don, tien của kỳ, bang_cu (don, tien có phần lấy từ bảng Doanh số cũ, các báo cáo thì không), và ads {don, dt, chi} nếu dự án có số quảng cáo."""
    g = goc(db)
    if not g:
        return None

    def tinh():
        luat = du_an.luat()
        so, qc = luat.so_ngay(db, tu, den), luat.quang_cao(db, tu, den)['ads']
        ngay = so['ngay'].values()
        return dict(chot=luat.doanh_so_chot(db, tu, den) is not None, cho=cho_xac_nhan(db, tu, den), bang_cu='Bảng Doanh số cũ' in (so.get('tu_nguon') or ''), don=sum(n['don_moi'] for n in ngay), tien=sum(n['doanh_so'] for n in ngay), ads=qc and {k: qc[k] for k in ('don', 'dt', 'chi')})
    return g | nho(db, 'nguon_so', (tu, den, hom_nay()), tinh, 8)


def _dong(k):
    cau = [f"Nguồn: {k['chu']}"]
    if 'don' in k:
        cau += [f"Tổng doanh thu{' đã trừ đơn hoàn' if k.get('chot') else ''}: {tien(k['tien'])}, {k['don']} đơn{', gồm bảng Doanh số cũ' if k['bang_cu'] else ''}", k['ads'] and f"Từ ads: {tien(k['ads']['dt'])}, {k['ads']['don']} đơn", k['cho']['chu']]
    return [c for c in cau if c]


@route('GET', '/api/nguon_so', quyen=MAN)
def xem(x):
    """?tu=&den= . Bỏ trống ngày, hoặc người chỉ xem phần mình: chỉ có ten, luc, chu. dong: các câu để màn hiện nguyên. Dự án không khai: {}."""
    if x.q.get('tu') and x.q.get('den') and x.co('xem_het'):
        tu, den = doc_ngay(x.q['tu'], 'Từ ngày'), doc_ngay(x.q['den'], 'Đến ngày')
        kq = cua_ky(x.db, tu, den) or {}
        if kq and not x.co('ms_ads', 'ms_camp', 'bc_tong_quan', 'bc_hieu_qua'):
            kq['ads'] = None
    else:
        kq = goc(x.db) or {}
    return kq and kq | dict(dong=_dong(kq))
