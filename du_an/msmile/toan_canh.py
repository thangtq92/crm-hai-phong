"""Số của Msmile cho Tổng quan 360: bán hàng theo người lấy cùng nguồn với so_ngay, quảng cáo bằng đúng số tổng của màn Phân tích Ads."""
from crm.core import bo_dau, cong_ngay, ngay_vn, rows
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
    con = pt.con_lai(db)
    return dict(chi=chi, dt=dt, don=don, tin=tin, ngay=ngay, roas=round(dt / chi, 4) if chi else None, hoa_von=round(pt.hoa_von(con), 2)), pt.hoa_hong(chi, dt, con) if chi or dt else None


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


# ---------- Phần Quản trị trên Dashboard ----------
# Cùng nguồn, điều kiện, công thức với Phân tích Ads nên hai màn luôn một số. Hoa hồng là phần công ty ước tính trên doanh thu quảng cáo, không phải tiền trả cho từng sale
MA_TOI_DA = 60
NEN = 7  # xem một ngày thì biểu đồ lấy 7 ngày gần nhất


def _gon(t, con):
    """(số, hoa hồng) của toan_canh._tong -> một dòng; không có dòng nào thì None."""
    if not t:
        return None
    a, hh = t
    return dict(chi=a['chi'] or 0, dt=a['dt'], don=a['don'], tin=a['tin'] or 0, roas=a['roas'], hoa_hong=hh, ty_le=pt.ty_le_ads(a['chi'] or 0, a['dt'], con))


def _theo(db, g, cot, tu, den):
    """{giá trị của cột: [chi, doanh thu, đơn]}."""
    kq = {}
    for k, chi in db.execute(f'SELECT {cot}, SUM(chi) FROM {g.ads} WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY 1', (tu, den)):
        kq[k or ''] = [chi or 0, 0, 0]
    for k, dt, don in db.execute(f"SELECT {cot}, SUM(doanh_thu), COUNT(*) FROM {g.don} WHERE chot=1 AND camp<>'' AND mess=1 AND ngay BETWEEN ? AND ? GROUP BY 1", (tu, den)):
        kq.setdefault(k or '', [0, 0, 0])[1:] = [dt or 0, don]
    return kq


def _dong(ten, so, con):
    chi, dt, don = so
    return dict(ten=ten, chi=chi, dt=dt, don=don, roas=round(dt / chi, 4) if chi else None, hoa_hong=pt.hoa_hong(chi, dt, con))


def _ads_nguoi(db, tu, den, tong):
    """Người chạy quảng cáo, đọc từ tên chiến dịch. Phần không ghi người gộp một dòng, để các dòng cộng lại bằng tổng."""
    phan = pt.con_lai(db)
    ds = [_dong(ten, (chi, dt, don), phan) for _, ten, chi, dt, don in ads_theo_nguoi(db, tu, den)]
    con = [tong[k] - sum(d[k] for d in ds) for k in ('chi', 'dt', 'don')]
    return sorted(ds, key=lambda d: (-d['hoa_hong'], d['ten'])) + ([_dong('', con, phan)] if any(con) else [])


def ads_quan_tri(db, tu, den, truoc, tien):
    """None khi chưa nạp quảng cáo. du: ngày cuối đã đủ số; tuan: 7 ngày đủ số gần nhất, để nhận định không bị ngày đang chạy dở làm lệch.
    hoa_hong, ty_le tính trên doanh thu từ quảng cáo, bằng Phân tích Ads. chung trong nay, truoc, thang: cùng công thức nhưng trên tổng doanh số,
    đúng bảng Báo cáo hằng ngày của chủ dự án. tien: {nay, truoc, thang} là doanh số Dashboard đang hiện, để hai ô không lệch nhau."""
    du = ads.ngay_du(db)
    if not du:
        return None
    g = next((g for g, *_ in _cac_nguon() if _tong(db, tu, den, g)), _cac_nguon()[0][0])
    con = pt.con_lai(db)

    def ky(a, b, loai=''):
        k = _gon(_tong(db, a, b, g), con)
        if k and loai:
            k['chung'] = dict(doanh_so=tien[loai], ty_le=pt.ty_le_ads(k['chi'], tien[loai], con), hoa_hong=pt.hoa_hong(k['chi'], tien[loai], con))
        return k
    nay, t7 = ky(tu, den, 'nay'), (cong_ngay(du, 1 - NEN), du)
    dau = cong_ngay(den, 1 - NEN) if tu == den else tu
    ngay, n = _theo(db, g, 'ngay', dau, den), []
    while dau <= den:
        n.append(dict(_dong(dau, ngay.get(dau, (0, 0, 0)), con), ngay=dau))
        dau = cong_ngay(dau, 1)
    ma = lambda a, b: sorted((_dong(k, v, con) for k, v in _theo(db, g, 'ma', a, b).items()), key=lambda d: (-d['chi'], -d['dt'], d['ten']))[:MA_TOI_DA]  # noqa: E731
    return dict(nay=nay, truoc=ky(*truoc, 'truoc'), thang=ky(den[:8] + '01', den, 'thang'), ngay=n, nguoi=_ads_nguoi(db, tu, den, nay) if nay else [], ma=ma(tu, den),
                tuan=dict(tu=t7[0], den=t7[1], tong=ky(*t7), ma=ma(*t7)), du=du, hoa_von=round(pt.hoa_von(con), 2), muc=pt.MUC_LAI, hoan=pt.muc_hoan.doc(db), nguong_chi=pt.nguong(db)['chi'])
