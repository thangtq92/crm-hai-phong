"""Số của Msmile cho Tổng quan 360: bán hàng theo người lấy cùng nguồn với so_ngay, quảng cáo bằng đúng số tổng của màn Phân tích Ads."""
from crm.core import bo_dau, ngay_vn, rows
from crm.luat import bo_mau
from crm.toan_canh import khach_cu

from . import ads, ads_that, nguon_so
from . import api_phan_tich as pt
from .api_camp import _nguoi, dem_viec  # noqa: F401  dem_viec: luat.py gọi
from .api_ads import _nap_luc


def ai_ban(nv, ten):
    """Tên sale trong bảng Doanh số cũ là ai. nv = [(id, các chữ của tên)]. Bảng hay ghi mỗi tên gọi ('Thảo'), nên khớp cả phần cuối của tên,
    nhưng chỉ khi đúng một người khớp. Không chắc thì giữ tên, không gán bừa."""
    chu = bo_dau(ten).split()
    for khop in (lambda t: t == chu, lambda t: t[-len(chu):] == chu):
        co = [i for i, t in nv if chu and khop(t)]
        if co:
            return dict(id=co[0], ten='') if len(co) == 1 else dict(id=None, ten=' '.join(ten.split()))
    return dict(id=None, ten=' '.join(ten.split()))


def ban_theo_nguoi(db, tu, den):
    """Đơn POS Cake theo người bán của đơn; ngày trước nguon_so.MOC có trong bảng Doanh số cũ thì theo tên sale của bảng đó."""
    ds = rows(db.execute(f"""SELECT o.user_id id, '' ten, SUM(o.loai<>'Đổi') don, SUM(o.total) tien, SUM({khach_cu(db)}) lai FROM orders o
        WHERE {nguon_so.TU_DON} AND {bo_mau(db)} AND substr(o.created,1,10) BETWEEN ? AND ? GROUP BY 1""", (tu, den)))
    nv = [(r['id'], bo_dau(r['name']).split()) for r in db.execute('SELECT id,name FROM users')]
    for r in db.execute(f"""SELECT d.sale ten, SUM(d.chot) don, SUM(CASE WHEN d.chot=1 OR d.doi=1 THEN d.doanh_thu ELSE 0 END) tien, SUM(d.chot=1 AND ({pt.SHEET.cu})) lai
            FROM ds_dong d WHERE d.ngay<? AND d.ngay BETWEEN ? AND ? GROUP BY 1""", (nguon_so.MOC, tu, den)):
        ds.append(dict(r) | ai_ban(nv, r['ten']))
    gop = {}  # 'thảo' với 'Thảo' là một
    for r in ds:
        g = gop.setdefault(r['id'] or bo_dau(r['ten']), r | dict(don=0, tien=0, lai=0))
        for c in ('don', 'tien', 'lai'):
            g[c] += r[c] or 0
    return list(gop.values())


def _tong(db, tu, den, g):
    """Bằng đúng 'tong' của api_phan_tich.tinh() khi không lọc gì, nhưng cộng thẳng nên nhanh hơn nhiều. Bảng không có dòng nào trong kỳ thì None."""
    so, chi, tin, ngay = db.execute(f'SELECT COUNT(*),SUM(chi),SUM(tin_nhan),COUNT(DISTINCT CASE WHEN chi>0 THEN ngay END) FROM {g.ads} WHERE mess=1 AND ngay BETWEEN ? AND ?', (tu, den)).fetchone()
    if not so:
        return None
    don, dt = db.execute(f"SELECT COUNT(*),COALESCE(SUM(doanh_thu),0) FROM {g.don} WHERE chot=1 AND camp<>'' AND mess=1 AND ngay BETWEEN ? AND ?", (tu, den)).fetchone()
    return dict(chi=chi, dt=dt, don=don, tin=tin, ngay=ngay, roas=round(dt / chi, 4) if chi else None, hoa_von=round(pt.HOA_VON, 2)), pt.hoa_hong(chi, dt) if chi or dt else None


def _cac_nguon():
    """Có mốc POS thì chỉ một nguồn chung. Chưa có thì như trước: Facebook, không có thì Google Sheet."""
    if nguon_so.CO_POS:
        return ((pt.CHUNG, 'Đơn POS Cake, chi phí Facebook', ads_that.nap_luc),)
    return (pt.THAT, 'Facebook', ads_that.nap_luc), (pt.SHEET, 'Google Sheet', _nap_luc)


def ads_theo_nguoi(db, tu, den):
    """[[mã người hoặc None, tên, chi, doanh thu, đơn]]. Người làm lấy từ tên chiến dịch (125-MSmile-<mã>-<người>-Mess-...); chiến dịch không ghi người thì bỏ qua.
    Cùng nguồn với quang_cao(): không cộng hai nguồn."""
    nv = [(r['id'], bo_dau(r['name']).split()) for r in db.execute('SELECT id,name FROM users')]
    for g, *_ in _cac_nguon():
        camp = db.execute(f'SELECT camp,SUM(chi) FROM {g.ads} WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY camp', (tu, den)).fetchall()
        if not camp:
            continue
        thu, kq = {r[0]: r for r in db.execute(f"SELECT camp,SUM(doanh_thu),COUNT(*) FROM {g.don} WHERE chot=1 AND camp<>'' AND mess=1 AND ngay BETWEEN ? AND ? GROUP BY camp", (tu, den))}, {}
        for ten_camp, chi in camp:
            ten = _nguoi(ten_camp)
            if ten and chi:
                o = kq.setdefault(bo_dau(ten), [ai_ban(nv, ten)['id'], ten, 0, 0, 0])
                _, dt, don = thu.get(ten_camp) or (0, 0, 0)
                o[2], o[3], o[4] = o[2] + chi, o[3] + (dt or 0), o[4] + don
        return list(kq.values())
    return []


def ngay_chi(db, tu, den):
    """Các ngày đã đủ tiền chi, ở đúng nguồn mà quang_cao() dùng. Ngày Facebook đang lấy dở, hoặc còn tài khoản chưa lấy xong, thì chưa đủ."""
    for g, *_ in _cac_nguon():
        du = [ads_that.ngay_du(db) if g is pt.THAT else ads.ngay_du(db)] + (list(ads_that.du_tk(db).values()) if g is not pt.SHEET else [])
        den = min([den, *(n for n in du if n)])
        ds = {r[0] for r in db.execute(f'SELECT DISTINCT ngay FROM {g.ads} WHERE mess=1 AND chi>0 AND ngay BETWEEN ? AND ?', (tu, den))}
        if ds:
            return ds
    return set()


def quang_cao(db, tu, den):
    """Cùng số tổng với Phân tích Ads và Ads từ POS, Facebook. Không cộng hai nguồn."""
    for g, ten, luc in _cac_nguon():
        t = _tong(db, tu, den, g)
        if t:
            if g.thieu_fb(db, tu, den):
                ten = 'Chi phí tạm từ POS Cake'
            luc = luc(db)
            return dict(ads=t[0], hoa_hong=t[1], nguon=ten + (f', cập nhật {luc[11:16]} {ngay_vn(luc)}' if luc else ''))
    return dict(ads=None, hoa_hong=None, nguon='')
