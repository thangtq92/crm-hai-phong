"""API đọc số quảng cáo: tổng quan, mã win, chi tiết một mã, tổ hợp. Mọi phép tính nằm ở ads.py. Không trả tên, số khách."""
from collections import Counter, defaultdict

from crm import core
from crm.core import Loi, chuoi, cong_ngay, doc_ngay, ngay_vn, one, route, rows

from . import ads
from .hang import chuan_ma, doc_noi_dung


def _nap_luc(db):
    return db.execute("SELECT MAX(luc) FROM nap_ads WHERE bang IN('ads','ds') AND so>0").fetchone()[0] or ''


def _lien_truoc(tu, den):
    dai = (core.dt.date.fromisoformat(den) - core.dt.date.fromisoformat(tu)).days + 1
    return cong_ngay(tu, -dai), cong_ngay(tu, -1)


def _tr(v):
    return f'{v / 1e6:.1f} tr'.replace('.', ',')


def _pt(v):
    return f'{v:.1f}%'.replace('.', ',')


def _theo(db, cot, tu, den):
    """Số cả kỳ theo Page hoặc tài khoản, kèm đơn không gắn quảng cáo, hoàn và hạng."""
    ra = defaultdict(lambda: dict(chi=0, dt=0, don=0, dt_khac=0, don_khac=0))
    for k, v in ads.gom(db, cot, tu, den).items():
        ra[k] |= {x: v[x] for x in ('chi', 'dt', 'don')}
    if cot == 'page':  # đơn không gắn quảng cáo thì không có tài khoản
        for r in db.execute("SELECT page,SUM(doanh_thu),COUNT(*) FROM ds_dong WHERE chot=1 AND camp='' AND ngay BETWEEN ? AND ? GROUP BY page", (tu, den)):
            ra[r[0]] |= dict(dt_khac=r[1], don_khac=r[2])
    h, c = ads.hoan(db, cot), {d['khoa']: d for d in ads.cham(db, cot)}
    ds = []
    for k, v in ra.items():
        o, x = h.get(k), c.get(k, {})
        ds.append(dict(khoa=k, ten=k or 'Chưa rõ', **v, roas=round(v['dt'] / v['chi'], 4) if v['chi'] else None,
                       hoan=o['pt'] if o else None, mau_nho=o['mau_nho'] if o else True,
                       roas3=x.get('roas3'), hang=x.get('hang', ''), xu_huong_chu=x.get('xu_huong_chu', '')))
    return sorted(ds, key=lambda d: (-d['chi'], -d['dt'] - d['dt_khac'], d['ten']))


def _canh_bao(db, nd, ky_nay, theo_page, lang_phi):
    ra = []

    def them(muc, chu, di_toi=''):
        ra.append(dict(muc=muc, chu=chu, di_toi=di_toi))
    if nd < cong_ngay(core.hom_nay(), -1):
        them('do', f'Số liệu mới đủ đến {ngay_vn(nd)}, cần nạp lại', '#nap-so-lieu')
    h = ky_nay['hoan_pt']
    if h is not None and h >= 10:
        them('do' if h >= ads.HOAN_LOAI else 'vang', f"Hoàn chung {_pt(h)}, ROAS phải từ {ky_nay['hoa_von']:.2f} mới không lỗ".replace('.', ','), '#hoan-hang?the=ty-le')
    for d in ads.cham(db, 'ma'):
        if d['hoan_rieng'] and not d['mau_nho'] and d['hoan'] >= ads.HOAN_LOAI and d['chi3']:
            them('do', f"{d['ma']} hoàn {_pt(d['hoan'])}, đừng nhân bản", f"#ma-win?chieu=ma&ma={d['ma']}")
        elif d['hang'] != 'Thử thêm' and d['roas3'] is not None and (d['hoa_von'] is None or d['roas3'] < d['hoa_von']):
            them('do', f"{d['ma']} đang lỗ sau khi trừ hoàn, ROAS 3 ngày {d['roas3']:.2f}".replace('.', ','), f"#ma-win?chieu=ma&ma={d['ma']}")
        elif d['hang'] != 'Thử thêm' and d['xu_huong_chu'] == 'giảm':
            them('vang', f"{d['ma']} đang giảm, ROAS 3 ngày {d['roas3']:.2f}".replace('.', ','), f"#ma-win?chieu=ma&ma={d['ma']}")
    for p in theo_page:
        if p['hoan'] is not None and not p['mau_nho'] and p['hoan'] >= ads.HOAN_TRANH_PAGE:
            them('do', f"{p['ten']} hoàn {_pt(p['hoan'])}, nên tránh", '#ma-win?chieu=page')
    if lang_phi:
        them('do' if (ky_nay['pt_lang_phi'] or 0) >= 25 else 'vang',
             f"{len(lang_phi)} camp chưa ra đơn nào trong kỳ, đã chi {_tr(ky_nay['lang_phi'])} ({_pt(ky_nay['pt_lang_phi'] or 0)} tiền chạy)", '#camp-chay')
    return sorted(ra, key=lambda d: d['muc'] != 'do')


def _khoang(q):
    """tu, den người dùng chọn; bỏ trống là hôm nay."""
    den = doc_ngay(q.get('den'), 'Đến ngày', False) or core.hom_nay()
    tu = doc_ngay(q.get('tu'), 'Từ ngày', False) or den
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    if tu < cong_ngay(den, -366):
        raise Loi('Chọn tối đa 366 ngày')
    return tu, den


@route('GET', '/api/ads/tong_quan', quyen='ms_ads')
def tong_quan(x):
    """Số của khoảng tu..den. `so` và `truoc` chỉ tính tới ngày đủ số để so sánh cho công bằng (None khi khoảng chưa có ngày nào đủ).
    Cảnh báo theo luật chấm điểm: 3 ngày đủ gần nhất và cả kỳ, không theo khoảng đang chọn. theo_ngay: khoảng dưới 7 ngày thì vẽ 14 ngày tới `den`."""
    db, nd, (tu, den) = x.db, ads.ngay_du(x.db), _khoang(x.q)
    if not nd:
        return {'co_du_lieu': False, 'ngay_du': None, 'nap_luc': _nap_luc(db)}
    du = min(den, nd)
    kk = ads.khoang(db, 'ky')
    ngay, d = {}, tu if tu <= cong_ngay(den, -6) else cong_ngay(den, -13)
    dau = d
    while d <= den:
        ngay[d] = dict(ngay=d, chi=0, dt_qc=0, dt_khac=0, dt_doi=0, roas=None, du=d <= nd)
        d = cong_ngay(d, 1)
    for r in db.execute('SELECT ngay,SUM(chi) FROM ads_ngay WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY ngay', (dau, den)):
        ngay[r[0]]['chi'] = r[1]
    for r in db.execute("""SELECT ngay,TOTAL(CASE WHEN chot=1 AND camp<>'' AND mess=1 THEN doanh_thu END),TOTAL(CASE WHEN chot=1 AND camp='' THEN doanh_thu END),TOTAL(CASE WHEN chot=0 THEN doanh_thu END)
                           FROM ds_dong WHERE (chot=1 OR doi=1) AND ngay BETWEEN ? AND ? GROUP BY ngay""", (dau, den)):
        ngay[r[0]] |= dict(dt_qc=int(r[1]), dt_khac=int(r[2]), dt_doi=int(r[3]))
    for o in ngay.values():
        o['roas'] = round(o['dt_qc'] / o['chi'], 4) if o['chi'] else None
    sale = rows(db.execute("""SELECT CASE WHEN TRIM(sale)='' THEN 'Chưa rõ' ELSE TRIM(sale) END ten,SUM(chot) don,SUM(doanh_thu) dt
                              FROM ds_dong WHERE (chot=1 OR doi=1) AND ngay BETWEEN ? AND ? GROUP BY 1 ORDER BY dt DESC""", (tu, den)))
    return {'co_du_lieu': True, 'ngay_du': nd, 'nap_luc': _nap_luc(db), 'ky': ads.ky(nd), 'tu': tu, 'den': den,
            'tong': ads.tong(db, tu, den), 'so': ads.tong(db, tu, du) if tu <= nd else None, 'truoc': ads.tong(db, *_lien_truoc(tu, du)) if tu <= nd else None,
            'theo_ngay': list(ngay.values()), 'theo_page': _theo(db, 'page', tu, den), 'theo_tk': _theo(db, 'tk', tu, den), 'theo_sale': sale,
            'canh_bao': _canh_bao(db, nd, ads.tong(db, *kk), _theo(db, 'page', *kk), ads.camp_lang_phi(db, *kk)), 'lang_phi': ads.camp_lang_phi(db, tu, den)}


@route('GET', '/api/ads/ma_win', quyen='ms_ads')
def ma_win(x):
    chieu = chuoi(x.q.get('chieu')) or 'ma'
    if chieu not in ads.COT:
        raise Loi('Chỉ xem được theo mã, Page, tài khoản hoặc camp')
    nd = ads.ngay_du(x.db)
    return {'co_du_lieu': bool(nd), 'ngay_du': nd, 'ds': ads.cham(x.db, chieu)}


@route('GET', '/api/ads/to_hop', quyen='ms_ads')
def to_hop(x):
    nd = ads.ngay_du(x.db)
    return {'co_du_lieu': bool(nd), 'ngay_du': nd, **ads.to_hop(x.db)}


def _mua_lai(db, ma):
    """Khách từng nhận mã này, và bao nhiêu người mua thêm đơn khác sau đó (mã nào cũng tính)."""
    r = one(db.execute("""
        WITH d AS (SELECT id,customer_id,created FROM orders WHERE loai='Bán' AND status='Giao thành công'),
             k AS (SELECT d.customer_id c,MIN(d.created) dau FROM d JOIN don_dong g ON g.order_id=d.id WHERE g.ma=? GROUP BY 1)
        SELECT COUNT(*) khach,COALESCE(SUM(EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=k.c AND o.loai='Bán' AND o.status='Giao thành công'
          AND o.created>k.dau)),0) mua_lai FROM k""", (ma,)))
    return r | dict(pt=round(r['mua_lai'] * 100 / r['khach'], 1) if r['khach'] else None)


@route('GET', '/api/ads/ma', quyen='ms_ads')
def mot_ma(x):
    db, ma = x.db, chuan_ma(x.q.get('ma'))
    if not ma:
        raise Loi('Chưa chọn mã hàng')
    nd = ads.ngay_du(db)
    cua = lambda ds: [d for d in ds if d['ma'] == ma]  # noqa: E731
    mp, mt = cua(ads.cham(db, ('ma', 'page'))), cua(ads.cham(db, ('ma', 'tk')))
    ngay, camp = [], []
    if nd:
        tu = min(ads.ky(nd)['tu'], cong_ngay(nd, -6))
        den = max(nd, core.hom_nay())
        ngay = [dict(ngay=n, **v, roas=round(v['dt'] / v['chi'], 4) if v['chi'] else None, du=n <= nd)
                for n, v in ads.theo_ngay(db, 'ma', tu, den).get(ma, {}).items()]
        cap = {(r[0], r[1]) for r in db.execute('SELECT DISTINCT camp,tk FROM ads_ngay WHERE mess=1 AND chi>0 AND ma=? AND ngay BETWEEN ? AND ?', (ma, tu, den))}
        nhieu = {(r[0], r[1]) for r in db.execute("""SELECT camp,tk FROM ads_ngay WHERE mess=1 AND chi>0 AND ma<>'' AND ngay BETWEEN ? AND ?
                                                     GROUP BY camp,tk HAVING COUNT(DISTINCT ma)>1""", (tu, den))}
        camp = [d | dict(nhieu_ma=d['khoa'] in nhieu) for d in ads.cham(db, 'camp') if d['khoa'] in cap]  # nhieu_ma: số là của cả camp, không riêng mã này
    mau, size = Counter(), Counter()
    # Màu, size bán ra trong 90 ngày gần nhất, mọi đơn đã chốt
    for r in db.execute('SELECT noi_dung FROM ds_dong WHERE chot=1 AND ngay>=? AND instr(noi_dung,?)>0', (cong_ngay(nd or core.hom_nay(), -89), ma[2:])):
        for m in doc_noi_dung(r[0]):
            if m['ma'] == ma:
                mau[m['mau_sac'] or 'Chưa rõ'] += m['so_luong']
                size[m['size'] or 'Chưa rõ'] += m['so_luong']
    dem = lambda c: [dict(ten=k, bo=v) for k, v in c.most_common()]  # noqa: E731
    return {'co_du_lieu': bool(nd), 'ngay_du': nd, 'ma': ma, 'cham': next(iter(cua(ads.cham(db, 'ma'))), None), 'theo_ngay': ngay,
            'page': mp, 'tk': mt, 'camp': camp, 'mau_sac': dem(mau), 'size': dem(size), 'hoan': ads.hoan(db, 'ma').get(ma),
            'mua_lai': _mua_lai(db, ma), 'to_hop': sorted((d for d in mp + mt if not d['cong']), key=lambda d: -d['diem'])}
