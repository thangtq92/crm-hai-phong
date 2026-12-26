"""Tính số quảng cáo: ROAS, hoàn, hòa vốn, điểm và hạng. Chỉ đọc dữ liệu, không ghi. Công thức: GIAO-KEO mục A8, A9.

Các quy ước đã chốt khi đối chiếu số thật Kỳ 11:
- Một vận đơn nhiều mã KHÔNG chia: tính trọn cho mã ở cột "Sản phẩm" của tệp vận đơn (van_don.ma). Cộng các mã lại ra đúng số chung.
- Doanh thu theo mã, Page lấy theo mã, Page ghi ở đơn (ds_dong), không theo tên camp. Chỉ đơn đã chốt có gắn quảng cáo.
- Kỳ hiện tại = kỳ chứa ngày đủ gần nhất, tính đến ngày đó (không lẫn hôm nay chưa hết ngày). Riêng hoàn lấy trọn kỳ.
- ROAS = None khi không chi đồng nào; hoa_von = None khi hoàn từ 100%.
"""
import re
from collections import defaultdict

from crm import core
from crm.core import cong_ngay

HOA_VON_TU, BIEN_GOP = 1.08, 0.42
HOAN_LOAI, HOAN_TRANH_PAGE, MAU_NHO = 15, 25, 5
NGUONG = {'camp': 250000, 'ma': 500000, 'page': 500000, 'tk': 500000}  # chi 3 ngày tối thiểu để xếp hạng; tổ hợp dùng 500k
NGAY_CO_ID = '2026-12-09'  # từ ngày này đơn mới ghi đủ mã quảng cáo
COT = ('ma', 'page', 'tk', 'camp')
# Tiền hoàn của một vận đơn, nơi duy nhất định nghĩa. Chỉ dùng cho đơn có tinh_hoan=1 (đã loại đơn đổi "thu về"). Mẫu số là SUM(cod).
# - Ký nhận, đang, đăng ký chuyển hoàn: bom hàng, mất trọn tiền hàng. Tệp của hãng vẫn ghi COD thực thu đủ nên không tin cột đó.
# - Giao thành công nhưng "Đã giao 1 phần" và chỉ thu được tiền ship (tới 30k, thực tế luôn đúng 30.000đ): khách trả lại hết hàng.
# - Khách nhận một phần, trả trên 30k: không phải đơn hoàn.
# mot_phan trống là nguồn cũ không có cột này: thu thiếu tiền tức là giao một phần.
THU_SHIP = 30000
BOM = "bo_dau(tt_goc) IN('ky nhan chuyen hoan','dang chuyen hoan','dang ky chuyen hoan')"
TRA_HET = f"(bo_dau(tt_goc)='giao thanh cong' AND thuc_thu<={THU_SHIP} AND cod>{THU_SHIP} AND bo_dau(mot_phan) IN('','da giao 1 phan'))"
TIEN_HOAN = f"(CASE WHEN {BOM} THEN cod WHEN {TRA_HET} THEN cod-thuc_thu WHEN bo_dau(tt_goc)='giao thanh cong' THEN 0 ELSE cod-thuc_thu END)"


# ---------- Ngày, kỳ ----------
def ky(ngay):
    """Kỳ chạy từ ngày 15 đến ngày 14 tháng sau. Kỳ 11 = 2026-12-15 đến 2027-01-14."""
    y, m, d = map(int, ngay[:10].split('-'))
    if d < 15:
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    y2, m2 = (y + 1, 1) if m == 12 else (y, m + 1)
    so = (y - 2026) * 12 + m - 1
    return dict(so=so, tu=f'{y}-{m:02d}-15', den=f'{y2}-{m2:02d}-14', ten=f'Kỳ {so}')


def ngay_du(db):
    """Ngày cuối đã đủ số. Chưa nạp ads thì None.
    Lấy bảng nạp cũ hơn trong hai bảng (ads, doanh số), để ngày thiếu đơn không bị hiểu là ngày lỗ."""
    cuoi = db.execute('SELECT MAX(ngay) FROM ads_ngay').fetchone()[0]
    if not cuoi:
        return None
    nap = [r[0][:10] for r in db.execute("SELECT MAX(luc) FROM nap_ads WHERE bang IN('ads','ds') AND so>0 GROUP BY bang") if r[0]]
    return min(cuoi, cong_ngay(min(nap) if nap else core.hom_nay(), -1))


def khoang(db, ten):
    """'3ngay' | '7ngay' | 'ky' | 'homnay' -> (tu, den)."""
    if ten == 'homnay':
        return core.hom_nay(), core.hom_nay()
    nd = ngay_du(db) or cong_ngay(core.hom_nay(), -1)
    if ten == 'ky':
        return ky(nd)['tu'], nd
    return cong_ngay(nd, -{'3ngay': 2, '7ngay': 6}[ten]), nd


def hoa_von(hoan):
    """ROAS (chưa trừ hoàn) cần đạt để không lỗ, theo % hoàn."""
    return HOA_VON_TU / (BIEN_GOP * (1 - hoan / 100)) if hoan < 100 else None


def bien_loi(roas, hoan):
    """ROAS chưa trừ hoàn ÷ hòa vốn (cột So hòa vốn). Từ 1 là có lãi. hoa_von() đã tính hoàn rồi nên không trừ hoàn ở ROAS thêm lần nữa.
    ROAS 3, hoàn 10%, bán 1.000đ: thu 900, lãi gộp 42% = 378, tiền chạy 333 × 1,08 = 360, còn lãi 18 -> 1,05. Hoàn 100% -> 0."""
    if roas is None:
        return None
    hv = hoa_von(hoan)
    return roas / hv if hv else 0.0


def loai_camp(ten):
    k = core.bo_dau(ten)
    return 'Postwin' if 'postwin' in k else 'ABO' if re.search(r'\babo\b', k) else 'CBO'


# ---------- Gom số ----------
def _cot(chieu):
    """Tên chiều -> danh sách cột (chỉ nhận tên có sẵn vì ghép thẳng vào SQL)."""
    c = ('camp', 'tk') if chieu == 'camp' else (chieu,) if isinstance(chieu, str) else tuple(chieu)
    if not c or any(x not in COT for x in c):
        raise ValueError(f'Chiều không hỗ trợ: {chieu}')
    return c


def _khoa(r, n):
    return r[0] if n == 1 else tuple(r[i] for i in range(n))


def _ngay(db, chieu, tu, den):
    """{khóa: {ngày: {chi, dt, don, tin_nhan, dt_fb}}}"""
    c = _cot(chieu)
    n, g = len(c), ','.join(c)
    ra = defaultdict(lambda: defaultdict(lambda: dict(chi=0, dt=0, don=0, tin_nhan=0, dt_fb=0)))
    for r in db.execute(f'''SELECT {g},ngay,SUM(chi),SUM(tin_nhan),SUM(dt_fb) FROM ads_ngay
                            WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY {g},ngay''', (tu, den)):
        o = ra[_khoa(r, n)][r[n]]
        o['chi'], o['tin_nhan'], o['dt_fb'] = r[n + 1], r[n + 2], r[n + 3]
    for r in db.execute(f'''SELECT {g},ngay,SUM(doanh_thu),COUNT(*) FROM ds_dong
                            WHERE chot=1 AND mess=1 AND camp<>'' AND ngay BETWEEN ? AND ? GROUP BY {g},ngay''', (tu, den)):
        o = ra[_khoa(r, n)][r[n]]
        o['dt'], o['don'] = r[n + 1], r[n + 2]
    return ra


def _cong(ngay, tu='', den='9999'):
    ds = [o for d, o in ngay.items() if tu <= d <= den]
    return {k: sum(o[k] for o in ds) for k in ('chi', 'dt', 'don', 'tin_nhan', 'dt_fb')} | {'ngay_chay': sum(o['chi'] > 0 for o in ds)}


def gom(db, chieu, tu, den):
    """{khóa: {chi, dt, don, tin_nhan, dt_fb, ngay_chay}}. Khóa camp = (camp, tk)."""
    return {k: _cong(v) for k, v in _ngay(db, chieu, tu, den).items()}


def theo_ngay(db, chieu, tu, den):
    """{khóa: {ngày: {chi, dt, don}}}, chỉ có ngày phát sinh."""
    return {k: {d: {x: v[d][x] for x in ('chi', 'dt', 'don')} for d in sorted(v)} for k, v in _ngay(db, chieu, tu, den).items()}


def hoan(db, chieu=None, tu=None, den=None):
    """{khóa: {pt, don, cod, thuc_thu, mau_nho}} theo tiền hàng (cod), thuc_thu = cod trừ tiền hoàn. chieu=None -> một khóa '' là số chung. Mặc định kỳ hiện tại."""
    if not tu or not den:
        k = ky(ngay_du(db) or cong_ngay(core.hom_nay(), -1))
        tu, den = tu or k['tu'], den or k['den']
    c = _cot(chieu) if chieu else ("''",)
    n, g = len(c), ','.join(c)
    ra = {}
    for r in db.execute(f'''SELECT {g},COUNT(*),SUM(cod),SUM(cod-{TIEN_HOAN}) FROM van_don
                            WHERE tinh_hoan=1 AND ngay>=? AND ngay<? GROUP BY {','.join(map(str, range(1, n + 1)))}''', (tu, cong_ngay(den, 1))):
        don, cod, thu = r[n], r[n + 1], r[n + 2]
        if cod > 0:  # đơn đã trả tiền trước, không thu hộ: không tính được hoàn theo tiền
            ra[_khoa(r, n)] = dict(pt=round((cod - thu) * 100 / cod, 2), don=don, cod=cod, thuc_thu=thu, mau_nho=don < MAU_NHO)
    return ra


# ---------- Chấm điểm ----------
def _roas(o):
    return o['dt'] / o['chi'] if o['chi'] else None


def _so(v, le=2):
    return f'{v:.{le}f}'.replace('.', ',')


def lo_2_ngay(ngay, hv, nd):
    """Hai ngày đủ gần nhất đều có chi và đều dưới hòa vốn. ngay = {ngày: {chi, dt}}."""
    hai = [ngay.get(cong_ngay(nd, -i)) for i in (0, 1)]
    return all(o and o['chi'] > 0 and (hv is None or o['dt'] / o['chi'] < hv) for o in hai)


def diem_ct(bien, deu, xu, chi3, nguong, pt_hoan):
    """Điểm từng phần theo A9, tổng tối đa 100. xu = 'tăng' | 'đi ngang' | 'giảm'."""
    kep = lambda v, tran: max(0.0, min(float(tran), v))  # noqa: E731
    q = chi3 / nguong
    return dict(loi=round(kep((bien - 1) / 0.5 * 35, 35), 1), deu=round(kep(deu * 20, 20), 1),
                xu={'tăng': 15, 'giảm': 0}.get(xu, 8),
                quy=round(kep(5 * q if q < 1 else 5 + (q - 1) / 3 * 10, 15), 1),
                hoan=round(kep((HOAN_LOAI - pt_hoan) / 10 * 15, 15), 1))


def xep_hang(diem, lo2=False, lo=False):
    """lo2 = lỗ 2 ngày liền -> E. lo = biên 3 ngày dưới 1 (dưới hòa vốn) -> cao nhất là D."""
    if diem < 30 or lo2:
        return 'E'
    if lo or diem < 45:
        return 'D'
    return 'A' if diem >= 75 else 'B' if diem >= 60 else 'C'


def _chi_nhieu(db, c, cot, tu, den):
    """{khóa: giá trị của `cot` mà khóa đó chi nhiều nhất}"""
    n, g, ra = len(c), ','.join(c), {}
    bo = " AND ma<>''" if cot == 'ma' else ''
    for r in db.execute(f'''SELECT {g},{cot},SUM(chi) t FROM ads_ngay WHERE mess=1 AND ngay BETWEEN ? AND ?{bo}
                            GROUP BY {','.join(map(str, range(1, n + 2)))} ORDER BY t DESC''', (tu, den)):
        ra.setdefault(_khoa(r, n), r[n])
    return ra


def cham(db, chieu):
    """Chấm điểm mọi đơn vị có chi trong kỳ, trong 7 ngày đủ hoặc hôm nay. Đã xếp hạng đứng trước, 'Thử thêm' sau, mỗi phần điểm giảm dần.
    Ngoài các cột trong giao kèo còn có: từng cột của khóa (ma/page/tk/camp), chi_homnay, dt_homnay, don_homnay, lo_2_ngay,
    hoan_nguon ('rieng'|'ma'|'chung'|''), hoan_rieng (số của chính nó, kể cả mẫu nhỏ), so_ngay_dat, so_ngay_chi (7 ngày); camp thêm loai.
    Hoàn dùng để tính: số riêng khi đủ 5 đơn; không thì của mã chi nhiều nhất; không có nữa thì số riêng ít đơn, rồi số chung."""
    nd = ngay_du(db)
    if not nd:
        return []
    c, k, nay = _cot(chieu), ky(nd), core.hom_nay()
    n, n3, n7 = len(c), cong_ngay(nd, -2), cong_ngay(nd, -6)
    tu, den = min(k['tu'], n7), max(nd, nay)
    nguong = NGUONG.get(chieu, 500000) if isinstance(chieu, str) else 500000
    h_rieng, h_ma, h_page = hoan(db, chieu), hoan(db, 'ma'), hoan(db, 'page') if 'page' in c else {}
    h_chung = hoan(db).get('')
    ma_chinh = {} if 'ma' in c else _chi_nhieu(db, c, 'ma', tu, den)
    page_chinh = _chi_nhieu(db, c, 'page', tu, den) if chieu == 'camp' else {}
    tuoi = {_khoa(r, n): r[n] for r in db.execute(f'''SELECT {','.join(c)},COUNT(DISTINCT ngay) FROM ads_ngay
        WHERE mess=1 AND chi>0 AND ngay<=? GROUP BY {','.join(c)}''', (den,))}
    ra = []
    for khoa, ngay in _ngay(db, chieu, tu, den).items():
        phan = dict(zip(c, (khoa,) if n == 1 else khoa))
        if any(not v for x, v in phan.items() if x != 'tk' or chieu != 'camp') or not any(o['chi'] for o in ngay.values()):
            continue
        ma = phan.get('ma') or ma_chinh.get(khoa, '')
        a3, a7, atr = _cong(ngay, n3, nd), _cong(ngay, n7, nd), _cong(ngay, n7, cong_ngay(n3, -1))
        aky, an = _cong(ngay, k['tu'], nd), _cong(ngay, nay, nay) if nay > nd else _cong({})
        # Hoàn
        rieng, cua_ma = h_rieng.get(khoa), h_ma.get(ma)
        nguon, h = next(((t, v) for t, v in (('rieng', rieng if rieng and not rieng['mau_nho'] else None),
                                             ('ma', cua_ma if cua_ma and not cua_ma['mau_nho'] and chieu != 'ma' else None),
                                             ('rieng', rieng), ('ma', cua_ma), ('chung', h_chung)) if v), ('', None))
        pt = h['pt'] if h else 0.0
        mau_nho = h is None or nguon == 'chung' or h['mau_nho']
        hv = hoa_von(pt)
        r3, rtr = _roas(a3), _roas(atr)
        sau = None if r3 is None else r3 * (1 - pt / 100)
        bien = bien_loi(r3, pt)
        # Đều, xu hướng. Bốn ngày trước chưa chi tới ngưỡng thì coi là không đủ dữ liệu
        co_chi = [o for d, o in ngay.items() if n7 <= d <= nd and o['chi'] > 0]
        dat = sum(hv is not None and o['dt'] / o['chi'] >= hv for o in co_chi)
        deu = dat / len(co_chi) if co_chi else None
        xh, xc = None, 'đi ngang'
        if r3 is not None and atr['chi'] >= nguong:
            if rtr:
                xh = r3 / rtr
                xc = 'tăng' if xh > 1.1 else 'giảm' if xh < 0.85 else 'đi ngang'
            elif r3:
                xc = 'tăng'
        ct = diem_ct(bien or 0, deu or 0, xc, a3['chi'], nguong, pt)
        diem = round(sum(ct.values()), 1)
        lo2 = lo_2_ngay(ngay, hv, nd)
        du_chi, lo = a3['chi'] >= nguong, bien is not None and bien < 1
        # Cổng
        cong = []
        if not mau_nho:
            tran = HOAN_TRANH_PAGE if chieu == 'page' else HOAN_LOAI
            if pt >= tran:
                cong.append(f"Hoàn {_so(pt, 1)}%{' (theo mã)' if nguon == 'ma' else ''}, từ {tran}% thì {'tránh' if chieu == 'page' else 'không nhân bản'}")
        if n > 1 and 'ma' in c and cua_ma and not cua_ma['mau_nho'] and cua_ma['pt'] >= HOAN_LOAI and not cong:
            cong.append(f"Mã {ma} hoàn {_so(cua_ma['pt'], 1)}%, không nhân bản")
        hp = h_page.get(phan.get('page')) if n > 1 else None
        if hp and not hp['mau_nho'] and hp['pt'] >= HOAN_TRANH_PAGE:
            cong.append(f"{phan['page']} hoàn {_so(hp['pt'], 1)}%, nên tránh")
        if lo:
            cong.append('Đang lỗ sau khi trừ hoàn')
        if not du_chi:
            cong.append(f"Chi 3 ngày mới {round(a3['chi'] / 1000)}k, chưa đủ {nguong // 1000}k" if a3['chi'] else 'Không chi trong 3 ngày gần nhất')
        ly = []
        if bien is not None:
            ly.append(f"{'Lãi chắc' if bien >= 1.2 else 'Lãi mỏng' if bien >= 1 else 'Đang lỗ'}, ROAS 3 ngày {_so(r3)}")
        if co_chi:
            ly.append(f'{dat}/{len(co_chi)} ngày trên hòa vốn')
        if lo2:
            ly.append('lỗ 2 ngày liền')
        if xc != 'đi ngang':
            ly.append(f'đang {xc}')
        ly.append({'rieng': f'hoàn {_so(pt, 1)}%', 'ma': f'hoàn {_so(pt, 1)}% theo mã {ma}', 'chung': f'chưa có số hoàn, tạm lấy mức chung {_so(pt, 1)}%',
                   '': 'chưa có số hoàn'}[nguon] + (' (ít đơn)' if mau_nho and nguon in ('rieng', 'ma') else ''))
        d = dict(khoa=khoa, ten=' · '.join(v for x, v in phan.items() if v), chi3=a3['chi'], dt3=a3['dt'], don3=a3['don'], roas3=r3,
                 chi_ky=aky['chi'], dt_ky=aky['dt'], don_ky=aky['don'], roas_ky=_roas(aky), chi7=a7['chi'], roas_truoc=rtr,
                 hoan=pt if h else None, hoan_theo_ma=nguon == 'ma', hoan_nguon=nguon, hoan_rieng=rieng, mau_nho=mau_nho,
                 roas_sau_hoan=sau, hoa_von=hv, bien=bien, deu=deu, so_ngay_dat=dat, so_ngay_chi=len(co_chi),
                 xu_huong=xh, xu_huong_chu=xc, tuoi=tuoi.get(khoa, 0), diem=diem,
                 hang=xep_hang(diem, lo2, lo) if du_chi else 'Thử thêm', diem_ct=ct, cong=cong, ly_do=', '.join(ly), lo_2_ngay=lo2,
                 chi_homnay=an['chi'], dt_homnay=an['dt'], don_homnay=an['don'], **phan)
        if chieu != 'ma' and 'ma' not in phan:
            d['ma'] = ma
        if chieu == 'camp':
            d |= dict(page=page_chinh.get(khoa, 'Chưa rõ'), loai=loai_camp(phan['camp']))
        ra.append({x: round(v, 4) if isinstance(v, float) else v for x, v in d.items()})
    ra.sort(key=lambda d: (d['hang'] == 'Thử thêm', -d['diem'], -d['chi3'], -d['chi_ky'], str(d['khoa'])))
    return ra


def to_hop(db):
    """Ô mã × Page, mã × tài khoản qua đủ ba cổng, điểm cao trước."""
    return dict(ma_page=[d for d in cham(db, ('ma', 'page')) if not d['cong']], ma_tk=[d for d in cham(db, ('ma', 'tk')) if not d['cong']])


# ---------- Tổng ----------
def camp_lang_phi(db, tu, den):
    """Camp có chi trong khoảng mà từ đầu kỳ đến hết khoảng chưa ra đơn nào. Chi nhiều đứng trước. ngay = số ngày có chi."""
    co_don = {(r[0], r[1]) for r in db.execute("SELECT DISTINCT camp,tk FROM ds_dong WHERE chot=1 AND camp<>'' AND ngay BETWEEN ? AND ?", (ky(tu)['tu'], den))}
    page, ma = (_chi_nhieu(db, ('camp', 'tk'), x, tu, den) for x in ('page', 'ma'))
    ds = [dict(camp=k[0], tk=k[1], page=page.get(k, ''), ma=ma.get(k, ''), chi=v['chi'], ngay=v['ngay_chay'])
          for k, v in gom(db, 'camp', tu, den).items() if v['chi'] > 0 and k not in co_don]
    return sorted(ds, key=lambda d: (-d['chi'], d['camp']))


def tong(db, tu, den):
    """Số chung của một khoảng ngày. dt = dt_qc + dt_khac + dt_shopee (đơn đã chốt) + dt_doi (tiền thu thêm của đơn đổi, không đếm vào số đơn), khớp bảng báo cáo hàng ngày trong Sheet. roas_chung = dt ÷ mọi khoản chi, gồm Shopee.
    Hoàn lấy cả kỳ chứa ngày cuối (vài ngày gần đây đơn còn đang đi). Chưa có số hoàn thì hoan_pt, roas_sau_hoan, hoa_von = None.
    thieu_id = khoảng này có ngày trước NGAY_CO_ID, ROAS thấp hơn thật."""
    chi, shopee = db.execute('SELECT TOTAL(CASE WHEN mess=1 THEN chi END),TOTAL(CASE WHEN mess=0 THEN chi END) FROM ads_ngay WHERE ngay BETWEEN ? AND ?',
                             (tu, den)).fetchone()
    s = {r[0]: (r[1], r[2]) for r in db.execute("""SELECT CASE WHEN camp='' THEN 'khac' WHEN mess=1 THEN 'qc' ELSE 'shopee' END,SUM(doanh_thu),COUNT(*)
        FROM ds_dong WHERE chot=1 AND ngay BETWEEN ? AND ? GROUP BY 1""", (tu, den))}
    (qc, don_qc), (khac, don_khac), (sp, don_sp) = (s.get(x, (0, 0)) for x in ('qc', 'khac', 'shopee'))
    doi = int(db.execute('SELECT TOTAL(doanh_thu) FROM ds_dong WHERE chot=0 AND doi=1 AND ngay BETWEEN ? AND ?', (tu, den)).fetchone()[0])
    chi, shopee, dt = int(chi), int(shopee), qc + khac + sp + doi
    k = ky(den)
    h = hoan(db, None, k['tu'], k['den']).get('')
    lp = sum(d['chi'] for d in camp_lang_phi(db, tu, den))
    r = qc / chi if chi else None
    tron = lambda v: None if v is None else round(v, 4)  # noqa: E731
    return dict(tu=tu, den=den, chi=chi, dt_qc=qc, dt_khac=khac, dt_shopee=sp, dt_doi=doi, dt=dt, don_qc=don_qc, don_khac=don_khac, don_shopee=don_sp,
                roas=tron(r), roas_chung=tron(dt / (chi + shopee) if chi + shopee else None),
                lang_phi=lp, pt_lang_phi=round(lp * 100 / chi, 1) if chi else None, hoan_pt=h['pt'] if h else None,
                roas_sau_hoan=tron(r * (1 - h['pt'] / 100)) if h and r is not None else None, hoa_von=tron(hoa_von(h['pt'])) if h else None,
                bien=tron(bien_loi(r, h['pt'])) if h else None,
                chi_shopee=shopee, thieu_id=tu < NGAY_CO_ID)
