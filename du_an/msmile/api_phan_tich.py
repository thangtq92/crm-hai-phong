"""Phân tích Ads: một bộ lọc áp cho mọi số trên màn, cách tính theo tab "Phân tích Ads MSmile" của Google Sheet.
Chỉ tính quảng cáo tin nhắn (mess=1). Tỷ lệ ads thực, hoa hồng ước tính theo tỷ lệ hoàn điền ở Cài đặt (muc_hoan.py), khác luật chấm điểm ở ads.py (dùng tỷ lệ hoàn thật)."""
import json
import re
from collections import defaultdict
from datetime import date
from functools import lru_cache

from crm import core
from crm.core import Loi, bo_dau, chuoi, doc_int, nhat_ky, route

from . import ads, ads_that, anh_qc, muc_hoan, nguon_so
from .api_ads import _khoang, _nap_luc
from .api_camp import _nguoi
from .ads_that import KHOA_PAGE_TAY
from .muc_hoan import HE, MUC_LAI, con_lai, hoa_hong, hoa_von, ty_le_ads  # noqa: F401  toan_canh, bao_tin, api_dao_ads gọi qua đây

CAP = {'camp': 'Chiến dịch', 'nhom': 'Nhóm quảng cáo', 'ma': 'Mã hàng', 'page': 'Page', 'tk': 'Tài khoản', 'ngay': 'Ngày', 'qc': 'Quảng cáo'}
VAO = ('tk', 'page', 'ma', 'camp', 'nhom')  # bấm vào một dòng để xem bên trong: các nấc đã đi qua
TUOI = {'1': (0, 1), '1-3': (0, 3), '2-3': (2, 3), '4-7': (4, 7), '8': (8, 10**6)}
LOAI_CAMP = ('CBO', 'ABO', 'Postwin')
MUC_CHI = {'d150': (1, 149_999), '150': (150_000, 10**12), '500': (500_000, 10**12), '1000': (1_000_000, 10**12)}  # chi của một camp trong khoảng đang xem
IT_TIN = 5  # từ từng này tin nhắn mà chưa có đơn thì đáng xem lại khâu tư vấn
KQ = {'phi': lambda o, dg: o['chi'] > 0 and not o['don'], 'tin': lambda o, dg: o['tin_nhan'] >= IT_TIN and not o['don'], 'yeu': lambda o, dg: dg == 'yeu' and o['don'],
      'dat': lambda o, dg: dg == 'dat', 'tot': lambda o, dg: dg == 'tot'}
NGAN = (3, 5, 7)  # số ngày gần nhất tính tới ngày cuối của khoảng đang xem
NHIEU = ('ma', 'tk', 'page', 'nguoi', 'uu')  # chọn được nhiều giá trị, cách nhau bằng dấu |
KHOA_SAO, SAO = 'ms_phan_tich_sao', ('camp', 'ma', 'page', 'tk')  # dòng gắn sao, chung cho cả đội như trên Sheet
KHOA_CD, NGUONG = 'ms_phan_tich_nguong', dict(tot=6, toi_thieu=4, chi=150_000)
SO = ('chi', 'hien_thi', 'click', 'tin_nhan', 'don_fb', 'dt_fb', 'don', 'dt', 'mon', 'dt_hoan', 'giu')  # dt_hoan: tiền của đơn sau đó bị hoàn, không nằm trong dt; giu: (dt + dt_hoan) còn lại theo tỷ lệ hoàn của kỳ, chỉ để tính, không gửi ra màn

CON = {'camp', 'nhom', 'qc'}  # nấc nằm trong một chiến dịch


class Nguon:
    """Nơi lấy số của một báo cáo. ads, don, ngan: bảng hoặc câu chọn có cùng tên cột; cu: điều kiện khách đã mua trước đó; co_id: ngày đơn bắt đầu ghi đủ ID quảng cáo; hoan: đơn bị hoàn, cùng cột với don."""
    def __init__(self, ads, don, ngan, cu, co_id, ten_page, thieu_fb=lambda db, tu, den: False, co_qc=False, hoan='(SELECT * FROM ds_dong WHERE 0)'):
        self.ads, self.don, self.ngan, self.cu, self.co_id, self.ten_page = ads, don, ngan, cu, co_id, ten_page
        self.hoan = hoan
        self.co_qc = co_qc  # bảng ads có số riêng từng quảng cáo (qc_id)
        self.thieu_fb = thieu_fb  # khoảng này có ngày chưa lấy được số đơn Facebook báo: không so được, đừng báo lệch


SHEET = Nguon('ads_ngay', 'ds_dong', 'ngan_sach_ads', """d.sdt<>'' AND (EXISTS(SELECT 1 FROM ds_dong t WHERE t.sdt=d.sdt AND t.chot=1 AND t.ngay<d.ngay)
              OR EXISTS(SELECT 1 FROM customers c WHERE c.phone=d.sdt AND c.mua_dau<>'' AND substr(c.mua_dau,1,10)<d.ngay))""", lambda db: ads.NGAY_CO_ID, lambda db: _ten_pos(db))
THAT = Nguon(ads_that.ADS, ads_that.DON, ads_that.NGAN, ads_that.CU, ads_that.co_id, ads_that.ten_page, ads_that.thieu_fb, True, ads_that.HOAN)  # đơn POS Cake và Facebook
# Nguồn của mọi màn: từ nguon_so.MOC là đơn POS Cake và Facebook, trước đó là bảng cũ
CHUNG = Nguon(nguon_so.ADS, nguon_so.DON, nguon_so.NGAN, f"(CASE WHEN d.kh IS NULL THEN ({SHEET.cu}) ELSE {THAT.cu} END)", *(
    (ads_that.co_id, lambda db: _ten_pos(db) | ads_that.ten_page(db), ads_that.thieu_fb) if nguon_so.CO_POS else (SHEET.co_id, SHEET.ten_page)), hoan=nguon_so.HOAN)


def nguong(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA_CD,)).fetchone()
    return NGUONG | (json.loads(r[0]) if r else {})


def sao(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA_SAO,)).fetchone()
    return {c: [] for c in SAO} | (json.loads(r[0]) if r else {})


def _ten_pos(db):
    """Đoán tên Page từ đơn POS: đơn trên Sheet ghi 'Page 1' và đơn POS cùng số điện thoại ghi tên Page thật.
    Chỉ nhận khi có từ 5 đơn khớp, chiếm từ 80%, và một tên không trùng cho hai số."""
    dem = defaultdict(lambda: defaultdict(int))
    for r in db.execute("""SELECT d.page,p.page ten,COUNT(DISTINCT p.order_id) n FROM don_pos p JOIN orders o ON o.id=p.order_id JOIN customers c ON c.id=o.customer_id
                           JOIN ds_dong d ON d.sdt=c.phone WHERE p.page<>'' AND d.sdt<>'' AND d.page LIKE 'Page %' GROUP BY 1,2"""):
        dem[r['page']][r['ten']] += r['n']
    ra = {}
    for p, c in dem.items():
        ten = max(c, key=c.get)
        if c[ten] >= 5 and c[ten] >= .8 * sum(c.values()):
            ra[p] = ten
    return {p: t for p, t in ra.items() if list(ra.values()).count(t) == 1}


def ten_goi(db, g=CHUNG):
    """Như _ten_goi, dùng chung tới khi số đổi. Chỉ đọc, không sửa."""
    return core.nho(db, 'ads_ten_goi', g.ads, lambda: _ten_goi(db, g), 2)


def _ten_goi(db, g):
    """Chữ đi kèm để đỡ phải nhớ số: tên Page (gõ tay, rồi tới Sheet, rồi tới POS) và 4 số cuối ID tài khoản."""
    page = ads_that.ten_page_du(db, g.ten_page(db))
    tk = {t: re.sub(r'\D', '', i)[-4:] for t, i, _ in db.execute(f"SELECT tk,tk_id,MAX(ngay) FROM {g.ads} WHERE mess=1 AND tk_id<>'' GROUP BY tk")}
    return dict(page={k: v for k, v in page.items() if v}, tk={k: v for k, v in tk.items() if v})


def danh_gia(o, n):
    if not o['chi']:
        return ''
    if o['chi'] < n['chi']:
        return 'it'
    r = o['dt'] / o['chi']
    return 'tot' if r >= n['tot'] else 'dat' if r >= n['toi_thieu'] else 'yeu'


def _chia(a, b, le=4):
    return round(a / b, le) if b else None


def chi_so(o):
    """Các tỷ số suy ra từ số cộng. Không chia được thì None, màn hiện dấu gạch chứ không hiện 0."""
    c, giu = o['chi'], o['giu'] / HE
    return dict(roas=_chia(o['dt'], c), roas_fb=_chia(o['dt_fb'], c), chi_don=_chia(c, o['don'], 0), chi_don_fb=_chia(c, o['don_fb'], 0),
                chi_tin=_chia(c, o['tin_nhan'], 0), cpm=_chia(c * 1000, o['hien_thi'], 0), chot=_chia(o['don'], o['tin_nhan']),
                tb_don=_chia(o['dt'], o['don'], 0), tb_don_fb=_chia(o['dt_fb'], o['don_fb'], 0),
                ty_le=round(ty_le_ads(c, giu), 4) if giu else None, hoa_hong=hoa_hong(c, giu) if c or giu else None)


def _gon(o):
    """Bỏ số chỉ dùng để tính trước khi gửi ra màn."""
    return {k: v for k, v in o.items() if k != 'giu'}


LECH = .3  # Facebook báo ít hoặc nhiều hơn đơn thật từ 30% doanh số thì nhắc
CANH = ('khong', 'thieu', 'pos', 'nghi', 'du')  # thứ tự nặng trước


def canh_tat(d, n, so_ngay, hv):
    """Chỗ Facebook và đơn thật nói khác nhau, để không tắt nhầm camp. None nếu không có gì đáng nhắc.
    khong: có đơn thật mà Facebook báo 0. thieu: Facebook báo ít hơn hẳn. pos: Facebook có đơn, POS chưa thấy.
    nghi: khoảng xem dưới 3 ngày chưa ra đơn nhưng 3 ngày gần nhất vẫn đạt. du: Facebook báo nhiều hơn hẳn.
    hv: ROAS hòa vốn. giu: số thật đủ tốt để đừng tắt, dù nhìn Facebook hay nhìn một ngày thấy xấu."""
    ba = (d.get('ngan') or {}).get(NGAN[0]) or {}
    tot3 = ba.get('chi', 0) >= n['chi'] and (ba.get('roas') or 0) >= n['toi_thieu']
    if d['don']:
        lech = d['dt'] - d['dt_fb']
        loai = 'khong' if not d['don_fb'] or not d['dt_fb'] else 'thieu' if lech >= LECH * d['dt'] else 'du' if -lech >= LECH * d['dt'] else None
        if not loai:
            return None
        giu = loai != 'du' and bool(d['roas'] >= hv if d['chi'] else d.get('bat'))  # camp tắt từ trước, nay đơn mới về: không gọi là tắt nhầm
        return dict(loai=loai, giu=giu, lech=lech, lech_don=d['don'] - d['don_fb'])
    if d['don_fb']:
        return dict(loai='pos', giu=False, lech=-d['dt_fb'], lech_don=-d['don_fb'])
    if d['chi'] and so_ngay < NGAN[0] and tot3:
        return dict(loai='nghi', giu=True, lech=0, lech_don=0)
    return None


def _trang_thai_camp(db, g=CHUNG):
    """Như _tinh_trang_thai. Không phụ thuộc khoảng ngày hay bộ lọc nên mọi lượt mở dùng chung tới khi số quảng cáo đổi. Chỉ đọc, không sửa."""
    return core.nho(db, 'ads_trang_thai', g.ads, lambda: _tinh_trang_thai(db, g), 2)


def _tinh_trang_thai(db, g):
    """{(camp, tk): đang bật, số ngày có chi, ngân sách ngày, nhom: {tên nhóm: ngân sách}, loai: {(mã, Page)}}.
    Trạng thái lấy ở dòng mới nhất của từng nhóm: camp hôm nay chưa tiêu đồng nào vẫn là đang bật.
    Ngân sách lấy ở tab "Ngân sách Ads"; tab đó chỉ ghi camp đang bật nên có mặt cũng là đang bật."""
    ra = {}
    moi = lambda: dict(bat=False, tuoi=0, ngan_sach=None, nhom={}, loai=set(), ten=set(), uu='')  # noqa: E731
    for r in db.execute(f'SELECT camp,tk,COUNT(DISTINCT CASE WHEN chi>0 THEN ngay END) tuoi FROM {g.ads} WHERE mess=1 GROUP BY camp,tk'):
        ra[(r['camp'], r['tk'])] = moi() | dict(tuoi=r['tuoi'])
    for r in db.execute(f'SELECT camp,tk,ma,page,nhom_qc,trang_thai,toi_uu,MAX(ngay) FROM {g.ads} WHERE mess=1 GROUP BY camp,tk,nhom_qc,nhom_id'):
        ra[(r['camp'], r['tk'])]['uu'] = r['toi_uu'] or ra[(r['camp'], r['tk'])]['uu']
        if r['trang_thai'] == 'Đang chạy':
            t = ra[(r['camp'], r['tk'])]
            t['bat'] = True
            t['loai'].add((r['ma'] or 'Chưa rõ', r['page'] or 'Chưa rõ'))
            t['ten'].add(r['nhom_qc'] or '')
    for r in db.execute(f'SELECT camp,tk,nhom_qc,ngan_sach,ma,page FROM {g.ngan} WHERE mess=1'):
        t = ra.setdefault((r['camp'], r['tk']), moi())
        t['bat'] = True
        if r['page'] != 'Chưa rõ' or not t['loai']:
            t['loai'].add((r['ma'] or 'Chưa rõ', r['page']))
        if r['nhom_qc']:
            t['ten'].add(r['nhom_qc'])
            t['nhom'][r['nhom_qc']] = r['ngan_sach'] or None
        elif r['ngan_sach']:
            t['ngan_sach'] = (t['ngan_sach'] or 0) + r['ngan_sach']
    return ra


def _tu(s):
    return re.findall(r'[a-z]+[a-z0-9]*|[0-9]+', bo_dau(s))


def bo_tim(chu):
    """Ô tìm: các chữ cách nhau bằng dấu cách phải có đủ, dấu phẩy nghĩa là "hoặc". Trả hàm (các ô chữ) -> đúng/sai, None nếu ô trống.
    Số đứng sau chữ đi liền với chữ đó và phải trùng hẳn, để "Page 1" không ra Page 10, "TK 2" không ra camp số 2."""
    nhom = []
    for y in str(chu or '').split(','):
        cum = []
        for t in _tu(y):
            if t.isdigit() and cum:
                cum[-1] += ' ' + t
            else:
                cum.append(t)
        if cum:
            nhom.append([re.compile(r'\b' + c + (r'\b' if c.split()[-1].isdigit() else '')) for c in cum])
    if not nhom:
        return None
    nho = {}

    def hop(o):
        if o not in nho:
            t = ' | '.join(' '.join(_tu(x)) for x in o)
            nho[o] = any(all(m.search(t) for m in cum) for cum in nhom)
        return nho[o]
    return hop


def _loc(q):
    loc = {k: chuoi(q.get(k), 1000) for k in (*NHIEU, 'tt', 'tuoi', 'loai', 'kq', 'chi', 'tim')}
    if loc['tt'] not in ('', 'bat', 'tat'):
        raise Loi('Trạng thái camp không đúng')
    if loc['tuoi'] and loc['tuoi'] not in TUOI:
        raise Loi('Số ngày chạy không đúng')
    if (loc['loai'] and loc['loai'] not in LOAI_CAMP) or (loc['kq'] and loc['kq'] not in KQ) or (loc['chi'] and loc['chi'] not in MUC_CHI):
        raise Loi('Điều kiện lọc không đúng')
    return loc


def _luy_ke(db, den, dk, hop_camp, theo_camp, g=CHUNG, moc_id=ads.NGAY_CO_ID, het=False):
    """Số cộng dồn tới ngày den: từ đầu kỳ (ngày 15), từ đầu tháng, từ đầu. Kỳ đứng trước vì đội tính tiền theo kỳ. Cùng bộ lọc với cả màn.
    phi: cộng tiền chi của từng camp ở những ngày camp đó không ra đơn nào. phi_chac: phần của camp chưa ra đơn nào trong cả khoảng cộng dồn.
    Trước moc_id đơn chưa ghi đủ ID quảng cáo, tính vào thì camp nào cũng thành lãng phí, nên bắt đầu từ ngày đó.
    het: đang không lọc gì, khỏi lấy các cột chỉ dùng để lọc: số dòng còn một phần ba."""
    dau = db.execute(f'SELECT MIN(ngay) FROM {g.ads} WHERE mess=1').fetchone()[0]
    if not dau or dau > den:
        return []
    thieu = den < moc_id
    if not thieu:
        dau = max(dau, moc_id)
    k, muc, phan = ads.ky(den), [], muc_hoan.phan(db)
    for ma, ten, tu in (('ky', k['ten'], k['tu']), ('thang', f'Tháng {int(den[5:7])}', den[:8] + '01'), ('dau', 'Từ đầu', dau)):
        tu = max(tu, dau)
        if all(m['tu'] != tu for m in muc):
            muc.append(dict(ma=ma, ten=ten, tu=tu))
    camp, khac = defaultdict(lambda: [0, 0, 0]), defaultdict(int)  # (ngày, camp) -> chi, đơn, doanh thu
    cot = 'ngay,camp,tk' if het else 'ngay,camp,tk,nhom_qc,ma,page'
    for r in db.execute(f'SELECT {cot},SUM(chi) chi FROM {g.ads} WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY {cot}', (dau, den)):
        if het or dk(r) and hop_camp((r['camp'], r['tk'])):
            camp[(r['ngay'], (r['camp'], r['tk']))][0] += r['chi'] or 0
    for r in db.execute(f"""SELECT ngay,camp,tk,nhom_qc,ma,page,doanh_thu,chot FROM {g.don}
                           WHERE (chot=1 OR doi=1) AND (camp='' OR mess=1) AND ngay BETWEEN ? AND ?""", (dau, den)):
        if not het and (not dk(r) or (not hop_camp((r['camp'], r['tk'])) if r['camp'] else theo_camp)):
            continue
        if r['camp'] and r['chot']:
            o = camp[(r['ngay'], (r['camp'], r['tk']))]
            o[1] += 1
            o[2] += r['doanh_thu']
        else:
            khac[r['ngay']] += r['doanh_thu']
    # Hoa hồng, tỷ lệ ads tính trên tổng doanh số, cả đơn không từ quảng cáo và đơn sau đó bị hoàn. Không lọc thì bằng đúng Dashboard
    if het:
        chot = {n: v['tien'] for n, v in nguon_so.chot_ngay(db, dau, den).items()}
    else:
        chot = defaultdict(int, khac)
        for (n, _), o in camp.items():
            chot[n] += o[2]
        for r in db.execute(f"SELECT ngay,camp,tk,nhom_qc,ma,page,doanh_thu FROM {g.hoan} WHERE (camp='' OR mess=1) AND ngay BETWEEN ? AND ?", (dau, den)):
            if dk(r) and (hop_camp((r['camp'], r['tk'])) if r['camp'] else not theo_camp):
                chot[r['ngay']] += r['doanh_thu']
    # Số của một ngày như nhau ở cả ba mức, nên cộng theo ngày một lần
    theo, theo_ngay = {}, defaultdict(list)
    for (ngay, c), (chi, don, dt) in camp.items():
        o = theo.setdefault(ngay, dict(chi=0, phi=0, dt=0, don=0))
        o['chi'] += chi
        o['don'] += don
        o['dt'] += dt
        o['phi'] += 0 if don else chi
        theo_ngay[ngay].append((c, chi, don))
    for m in muc:
        tung = defaultdict(lambda: [0, 0])
        for ngay, ds in theo_ngay.items():
            if ngay >= m['tu']:
                for c, chi, don in ds:
                    o = tung[c]
                    o[0] += chi
                    o[1] += don
        t, ds = dict(chi=0, phi=0, dt=0, don=0, ds=0, giu=0), []
        n = m['tu']
        while n <= den:
            v = chot.get(n, 0)
            o = (theo.get(n) or dict(chi=0, phi=0, dt=0, don=0)) | dict(ds=v, giu=v * phan(n))
            for x in t:
                t[x] += o[x]
            ds.append(dict(ngay=n, **_gon(o), luy=dict(_gon(t), **_luy_so(t))))
            n = core.cong_ngay(n, 1)
        chac = sorted(((chi, c) for c, (chi, don) in tung.items() if chi and not don), reverse=True)
        m.update(_gon(t), **_luy_so(t), den=den, thieu_id=thieu, dt_tong=t['dt'] + sum(v for n, v in khac.items() if n >= m['tu']),
                 phi_chac=sum(chi for chi, _ in chac), camp_chac=len(chac), camp=sum(1 for chi, _ in tung.values() if chi),
                 ds_chac=[dict(ten=c[0], tk=c[1], chi=chi) for chi, c in chac[:5]], ngay=ds[-62:])
    return muc


def _ngan(db, den, dk, hop_camp, khoa, caps, g=CHUNG, moc_id=ads.NGAY_CO_ID, qc=''):
    """{cấp: {khóa dòng: {số ngày: chi, dt, don, roas, chi_truoc, dt_truoc}}} của 3, 5, 7 ngày tới ngày den. *_truoc: đúng từng ấy ngày liền trước.
    ss: ROAS 5, 7 ngày so với ROAS 3 ngày, như cột "ROAS 7 ngày" của Sheet. Khoảng chạm vào trước moc_id thì đơn thiếu ID, không so."""
    moi = lambda: {n: dict(chi=0, dt=0, don=0, chi_truoc=0, dt_truoc=0) for n in NGAN}  # noqa: E731
    ra, tu = {c: defaultdict(moi) for c in caps}, core.cong_ngay(den, 1 - 2 * max(NGAN))
    moc = {n: (core.cong_ngay(den, 1 - n), core.cong_ngay(den, 1 - 2 * n)) for n in NGAN}
    vao = {d: [(n, d >= nay) for n, (nay, truoc) in moc.items() if d >= truoc] for d in (core.cong_ngay(tu, i) for i in range(2 * max(NGAN)))}  # ngày này thuộc những khoảng nào

    def cong(r, chi, dt, don):
        k = khoa(r)
        for c in caps:
            o = ra[c][k[c]]
            for n, nay in vao[r['ngay']]:
                x = o[n]
                if nay:
                    x['chi'] += chi
                    x['dt'] += dt
                    x['don'] += don
                else:
                    x['chi_truoc'] += chi
                    x['dt_truoc'] += dt

    for r in db.execute(f'SELECT ngay,camp,tk,nhom_qc,ma,page{qc},SUM(chi) chi FROM {g.ads} WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY ngay,camp,tk,nhom_qc,ma,page{qc}', (tu, den)):
        if dk(r) and hop_camp((r['camp'], r['tk'])):
            cong(r, r['chi'] or 0, 0, 0)
    for r in db.execute(f"SELECT ngay,camp,tk,nhom_qc,ma,page{qc},SUM(doanh_thu) dt,COUNT(*) don FROM {g.don} WHERE chot=1 AND camp<>'' AND mess=1 AND ngay BETWEEN ? AND ? GROUP BY ngay,camp,tk,nhom_qc,ma,page{qc}", (tu, den)):
        if dk(r) and hop_camp((r['camp'], r['tk'])):
            cong(r, 0, r['dt'], r['don'])
    for nhom in ra.values():
        for o in nhom.values():
            for n in NGAN:
                x = o[n]
                x['roas'] = _chia(x['dt'], x['chi'])
                x['ss'] = _doi(x['roas'], o[NGAN[0]]['roas']) if n != NGAN[0] and moc[n][0] >= moc_id else None
                x['ss_chi'] = _doi(x['chi'], x.pop('chi_truoc'))
                x['ss_dt'] = _doi(x['dt'], x.pop('dt_truoc')) if moc[n][1] >= moc_id else None
        nhom.default_factory = lambda: {n: dict(chi=0, dt=0, don=0, roas=None, ss=None, ss_chi=None, ss_dt=None) for n in NGAN}  # dòng đã ngừng từ trước đó: vẫn đủ ô, không có số
    return ra


def _doi(nay, truoc):
    """Tăng giảm so với mốc: 0,02 là tăng 2%. Mốc bằng 0 hoặc chưa có thì không tính."""
    return None if nay is None or not truoc else round(nay / truoc - 1, 4)


def _luy_so(t):
    """ds: doanh số chốt cộng dồn, cả đơn không từ quảng cáo."""
    return dict(roas=_chia(t['dt'], t['chi']), ty_le=round(ty_le_ads(t['chi'], t['giu'] / HE), 4) if t['giu'] else None,
                hoa_hong=hoa_hong(t['chi'], t['giu'] / HE) if t['chi'] or t['giu'] else None, phi_pt=_chia(t['phi'], t['chi']))


def tinh(db, tu, den, loc, cap='camp', g=CHUNG, chi_don=False, ben_trong=None):
    """ben_trong: {nấc: tên}, chỉ trả bảng của những dòng nằm trong đó, cùng cách tính nên cộng lại đúng bằng dòng vừa bấm.
    chi_don: chỉ trả danh sách đơn đứng sau các con số, cùng bộ lọc nên cộng lại luôn khớp với ô trên màn."""
    if cap not in CAP or (cap == 'qc' and not g.co_qc):
        raise Loi('Cấp xem không đúng')
    phan, n, ds_sao, goi, moc_id = muc_hoan.phan(db), nguong(db), sao(db), ten_goi(db, g), g.co_id(db)
    loc = dict.fromkeys((*NHIEU, 'tt', 'tuoi', 'loai', 'kq', 'chi', 'tim'), '') | loc
    cuoi = db.execute(f'SELECT MAX(ngay) FROM {g.ads} WHERE mess=1').fetchone()[0] or ''
    tt = _trang_thai_camp(db, g)

    chon = {k: set(loc[k].split('|')) - {''} for k in NHIEU}
    nguoi = lru_cache(None)(lambda camp: _nguoi(camp) or 'Chưa rõ')
    uu = lambda k: tt[k]['uu'] or 'Chưa rõ' if k in tt else 'Chưa rõ'  # noqa: E731

    @lru_cache(None)
    def hop_camp(k):
        t = tt.get(k)
        if (chon['nguoi'] and nguoi(k[0]) not in chon['nguoi']) or (chon['uu'] and uu(k) not in chon['uu']) or (loc['loai'] and ads.loai_camp(k[0]) != loc['loai']):
            return False
        if loc['tt'] and (not t or t['bat'] != (loc['tt'] == 'bat')):
            return False
        return not loc['tuoi'] or bool(t and TUOI[loc['tuoi']][0] <= t['tuoi'] <= TUOI[loc['tuoi']][1])

    tim = bo_tim(loc.get('tim'))

    def dk0(r):
        return all(not chon[k] or (r[k] or 'Chưa rõ') in chon[k] for k in ('ma', 'tk', 'page')) and (
            not tim or tim((r['camp'] or '', r['nhom_qc'] or '', r['ma'] or '', ' '.join((r['page'] or '', goi['page'].get(r['page'], ''))), r['tk'] or '', goi['tk'].get(r['tk'], ''))))

    vao = [('nhom_qc' if k == 'nhom' else k, v) for k, v in (ben_trong or {}).items()]
    dk = (lambda r: all((r[k] or 'Chưa rõ') == v for k, v in vao) and dk0(r)) if vao else dk0
    qc, caps = (',qc_id', list(CAP)) if cap == 'qc' else ('', [c for c in CAP if c != 'qc'])

    theo_camp = any(loc[x] for x in ('tk', 'tt', 'tuoi', 'loai', 'nguoi', 'uu', 'kq', 'chi'))  # đơn không gắn camp thì không biết thuộc camp nào
    if loc['kq'] or loc['chi']:  # lọc theo kết quả của cả camp trong khoảng đang xem, tính sau các điều kiện khác
        gom, hop0 = defaultdict(lambda: dict(chi=0, tin_nhan=0, don=0, dt=0)), hop_camp
        for r in db.execute(f'SELECT camp,tk,nhom_qc,ma,page,SUM(chi) chi,SUM(tin_nhan) tin_nhan FROM {g.ads} WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY camp,tk,nhom_qc,ma,page', (tu, den)):
            if dk0(r) and hop0((r['camp'], r['tk'])):
                o = gom[(r['camp'], r['tk'])]
                o['chi'] += r['chi'] or 0
                o['tin_nhan'] += r['tin_nhan'] or 0
        for r in db.execute(f"SELECT camp,tk,nhom_qc,ma,page,COUNT(*) don,SUM(doanh_thu) dt FROM {g.don} WHERE chot=1 AND camp<>'' AND mess=1 AND ngay BETWEEN ? AND ? GROUP BY camp,tk,nhom_qc,ma,page", (tu, den)):
            if dk0(r) and hop0((r['camp'], r['tk'])):
                o = gom[(r['camp'], r['tk'])]
                o['don'] += r['don']
                o['dt'] += r['dt']
        tu_chi, toi_chi = MUC_CHI.get(loc['chi'], (0, 10**12))
        dat = {k for k, o in gom.items() if tu_chi <= o['chi'] <= toi_chi and (not loc['kq'] or KQ[loc['kq']](o, danh_gia(o, n)))}
        hop_camp = dat.__contains__

    co = {k: set() for k in NHIEU}
    nhom = {c: defaultdict(lambda: dict.fromkeys(SO, 0)) for c in caps}
    phu = defaultdict(lambda: dict(ma=defaultdict(int), page=defaultdict(int)))
    tong = dict.fromkeys(SO, 0)

    def khoa(r):
        return dict(camp=(r['camp'], r['tk']), nhom=(r['nhom_qc'] or 'Chưa rõ', r['camp'], r['tk']), ma=r['ma'] or 'Chưa rõ', page=r['page'] or 'Chưa rõ', tk=r['tk'] or 'Chưa rõ', ngay=r['ngay'],
                    **({'qc': (r['qc_id'] or 'Chưa rõ', r['nhom_qc'] or 'Chưa rõ', r['camp'], r['tk'])} if qc else {}))

    def cong(r, so):
        k = khoa(r)
        for o in (tong, *(nhom[c][k[c]] for c in caps)):
            for x, v in so.items():
                o[x] += v
        for c in CON & set(caps):
            for x in ('ma', 'page'):
                phu[(c, k[c])][x][k[x]] += so.get('chi', 0)

    for r in db.execute(f"""SELECT ngay,camp,tk,nhom_qc,ma,page{qc},SUM(chi) chi,SUM(hien_thi) hien_thi,SUM(click) click,SUM(tin_nhan) tin_nhan,SUM(don_fb) don_fb,SUM(dt_fb) dt_fb
                           FROM {g.ads} WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY ngay,camp,tk,nhom_qc,ma,page{qc}""", (tu, den)):
        for x in ('ma', 'tk', 'page'):
            co[x].add(r[x] or 'Chưa rõ')
        co['nguoi'].add(nguoi(r['camp']))
        co['uu'].add(uu((r['camp'], r['tk'])))
        if dk(r) and hop_camp((r['camp'], r['tk'])):
            cong(r, {x: r[x] or 0 for x in SO[:6]})

    # khac: đơn không ghi ID. sai: có ID nhưng không ra camp nào, nên chưa tính được cho quảng cáo. la: ra camp nhưng camp đó không có trong bảng quảng cáo
    khac, sai, la, doi, cu, dt_cu, nguoi_cu, ds_don = dict(don=0, dt=0), dict(don=0, dt=0), 0, 0, 0, 0, set(), []
    ng = dict(tien=0, giu=0, hoan_don=0, hoan_tien=0)  # phần doanh số chốt không từ quảng cáo, trong bộ lọc đang chọn

    def ngoai(r):
        ng['tien'] += r['doanh_thu']
        ng['giu'] += r['doanh_thu'] * phan(r['ngay'])
    # cu: khách đã có đơn chốt ở ngày trước đó, trong bảng Doanh số hoặc trong hồ sơ khách
    for r in db.execute(f"""SELECT d.id,d.sdt,d.ngay,d.camp,d.tk,d.nhom_qc,d.ma,d.page,d.qc_id,d.doanh_thu,d.so_luong,d.chot,
            {g.cu} cu
            FROM {g.don} d WHERE (d.chot=1 OR d.doi=1) AND (d.camp='' OR d.mess=1) AND d.ngay BETWEEN ? AND ?""", (tu, den)):
        co_camp = bool(r['camp'])
        if not dk(r) or (co_camp and not hop_camp((r['camp'], r['tk']))) or (not co_camp and theo_camp):
            continue
        lac = not co_camp and re.fullmatch(r'\d{6,}', r['qc_id'] or '')
        if chi_don:
            ds_don.append({k: r[k] for k in ('id', 'sdt', 'ngay', 'camp', 'tk', 'ma', 'page', 'doanh_thu', 'so_luong')} | dict(cu=bool(r['cu'] and r['chot']), loai='doi' if not r['chot'] else 'ads' if co_camp else 'sai' if lac else 'khac'))
            continue
        if not r['chot']:
            doi += r['doanh_thu']
            ngoai(r)
            continue
        if r['cu']:
            cu += 1
            dt_cu += r['doanh_thu']
            nguoi_cu.add(r['sdt'] or r['id'])
        if co_camp:
            la += (r['camp'], r['tk']) not in tt
            cong(r, dict(don=1, dt=r['doanh_thu'], mon=r['so_luong'], giu=r['doanh_thu'] * phan(r['ngay'])))
        else:
            ngoai(r)
            o = sai if lac else khac
            o['don'] += 1
            o['dt'] += r['doanh_thu']
    if chi_don:
        return ds_don
    for r in db.execute(f"SELECT ngay,camp,tk,nhom_qc,ma,page,qc_id,doanh_thu,chot FROM {g.hoan} WHERE (chot=1 OR doi=1) AND (camp='' OR mess=1) AND ngay BETWEEN ? AND ?", (tu, den)):
        if not dk(r) or not (hop_camp((r['camp'], r['tk'])) if r['camp'] else not theo_camp):
            continue
        ng['hoan_don'] += r['chot']
        ng['hoan_tien'] += r['doanh_thu']
        if r['camp'] and r['chot']:
            cong(r, dict(dt_hoan=r['doanh_thu'], giu=r['doanh_thu'] * phan(r['ngay'])))
        else:
            ngoai(r)
    # Số đầu màn: trên tổng doanh số. Không lọc thì lấy thẳng nơi Dashboard lấy, nên hai màn luôn bằng nhau
    chung = muc_hoan.chung(db, tu, den, tong['chi']) if not vao and not any(loc.values()) else muc_hoan.so_chung(
        tong['dt'] + tong['dt_hoan'] + ng['tien'], tong['giu'] + ng['giu'], tong['chi']) | {k: ng[k] for k in ('hoan_don', 'hoan_tien')}
    so_tong = chi_so(tong)
    chung['ngoai'] = dict(doanh_so=chung['doanh_so'] - tong['dt'] - tong['dt_hoan'], hoa_hong=chung['hoa_hong'] - (so_tong['hoa_hong'] or 0))  # đơn không từ quảng cáo: cộng với các dòng là ra số đầu màn
    if not tong['chi'] and not vao and not any(loc.values()) and not db.execute(f'SELECT 1 FROM {g.ads} WHERE mess=1 AND ngay BETWEEN ? AND ? LIMIT 1', (tu, den)).fetchone():
        chung['ty_le'] = chung['hoa_hong'] = chung['ngoai']['hoa_hong'] = None  # chưa có chi ads thì chưa tính được, như Dashboard
    hoan = dict(hoan=muc_hoan.doc(db, den), hoan_ky=muc_hoan.cac_ky(db, tu, den))

    # Doanh số cạnh từng lựa chọn: mọi đơn đã chốt trong khoảng đang xem, không theo bộ lọc, để còn thấy mã chưa chọn bán được bao nhiêu
    dt_chon = {k: defaultdict(int) for k in NHIEU}
    for r in db.execute(f"SELECT camp,tk,ma,page,SUM(doanh_thu) dt FROM {g.don} WHERE chot=1 AND (camp='' OR mess=1) AND ngay BETWEEN ? AND ? GROUP BY camp,tk,ma,page", (tu, den)):
        for x in ('ma', 'tk', 'page'):
            dt_chon[x][r[x] or 'Chưa rõ'] += r['dt'] or 0
            if r[x] and r['dt']:
                co[x].add(r[x])
        if r['camp']:
            dt_chon['nguoi'][nguoi(r['camp'])] += r['dt'] or 0
            dt_chon['uu'][uu((r['camp'], r['tk']))] += r['dt'] or 0
    xep_chon = lambda k, ds: sorted(ds, key=lambda t: (t == 'Chưa rõ', -dt_chon[k][t], t))  # noqa: E731

    ngan = _ngan(db, den, dk, hop_camp, khoa, {cap, 'camp'} - {'ngay'}, g, moc_id, qc)
    so_ngay = (date.fromisoformat(den) - date.fromisoformat(tu)).days + 1
    so_fb = tu >= moc_id and not g.thieu_fb(db, tu, den)  # đơn chưa ghi đủ ID, hoặc chưa có số Facebook: so thì camp nào cũng lệch

    hv = hoa_von(phan(den) / HE)

    def dong(c, k, o):
        d = dict(ten=k if isinstance(k, str) else k[0], **_gon(o), **chi_so(o), danh_gia=danh_gia(o, n))
        if c in CON:
            ck, p = k[-2:], phu[(c, k)]
            t = tt.get(ck, {})
            nhieu = lambda x: max(p[x], key=p[x].get, default='')  # noqa: E731
            d.update(camp=ck[0], tk=ck[1], ma=nhieu('ma'), page=nhieu('page'), bat=bool(t['bat'] and k[0] in t['ten']) if c == 'nhom' and t.get('bat') and t['ten'] - {''} else t.get('bat') if c != 'qc' else None, tuoi=t.get('tuoi'),
                     ngan_sach=t.get('ngan_sach') if c == 'camp' else t.get('nhom', {}).get(k[0]) if c == 'nhom' else None)
            if c == 'qc':
                m = mau.get(k[0])
                d.update(id=k[0], nhom=k[1], ten=(m['ten'] if m and m['ten'] else 'Phần chưa tách theo quảng cáo' if not k[0].isdigit() else f'Quảng cáo {k[0]}'), anh=m['anh'] if m else '')
        if c in ngan:
            d['ngan'] = ngan[c][k]
        if c in ('camp', 'nhom') and so_fb:
            d['canh'] = canh_tat(d, n, so_ngay, hv)
        c, ten = ('camp', d['camp']) if c in ('nhom', 'qc') else (c, d['ten'])
        d['sao'] = ten in ds_sao.get(c, ())
        return d

    mau = {r['id']: r for r in db.execute("SELECT q.id,q.ten,COALESCE(m.anh,'') anh FROM fb_qc q LEFT JOIN fb_mau m ON m.qc_id=q.id")} if qc else {}
    xep = lambda c: [dong(c, k, o) for k, o in nhom[c].items()]  # noqa: E731
    ds = sorted(xep(cap), key=(lambda d: d['ten']) if cap == 'ngay' else (lambda d: (-d['chi'], -d['dt'], d['ten'])), reverse=cap == 'ngay')
    khop = lambda k: hop_camp(k) and any(dk(dict(ma=m, page=p, tk=k[1], camp=k[0], nhom_qc=' | '.join(sorted(tt[k]['ten'])))) for m, p in tt[k]['loai'])  # noqa: E731
    # Dòng đang theo dõi vẫn hiện dù khoảng này chưa chi, chưa có đơn; đang lọc thì phải khớp bộ lọc
    co_dong, trong = {(d['camp'], d['tk']) if cap == 'camp' else d['ten'] for d in ds}, dict.fromkeys(SO, 0)
    them = [k for k in tt if k[0] in ds_sao['camp'] and khop(k)] if cap == 'camp' else [] if any(loc.values()) else ds_sao.get(cap, [])
    ds = sorted([*ds, *(dong(cap, k, trong) for k in them if k not in co_dong)], key=lambda d: not d['sao'])
    if ben_trong:
        return dict(tu=tu, den=den, cap=cap, ds=ds, so_fb=so_fb, nguong=n, ten_goi=goi, **hoan)
    top, yeu = [], []
    for c in ('tk', 'page', 'ma', 'camp'):
        du = sorted((d for d in xep(c) if d['chi'] >= n['chi'] and d['ten'] != 'Chưa rõ'), key=lambda d: (-d['roas'], -d['chi']))
        top.append(dict(cap=c, nhan=CAP[c], dong=du[0] if du else None))
        yeu.append(dict(cap=c, nhan=CAP[c], dong=du[-1] if len(du) > 1 else None))
    canh = [d for d in xep('camp') if d.get('canh')]
    canh.sort(key=lambda d: (not d['canh']['giu'], not d['bat'], CANH.index(d['canh']['loai']), -abs(d['canh']['lech']), -d['chi']))
    phi = sorted((dong('camp', k, o) for k, o in nhom['camp'].items() if o['chi'] and not o['don']), key=lambda d: -d['chi'])
    tien_phi = sum(d['chi'] for d in phi)

    def luy_ke():
        _trang_thai_camp(db, g), ten_goi(db, g), nguong(db)  # bộ lọc dựa vào ba thứ này: đọc lại ở đây để bộ nhớ biết, bảng của chúng đổi thì tính lại
        kq = _luy_ke(db, den, dk, hop_camp, theo_camp, g, moc_id, het=not vao and not any(loc.values()))
        for m in kq:
            for d in m['ds_chac']:
                t = tt.get((d['ten'], d['tk']), {})
                d.update(bat=t.get('bat'), tuoi=t.get('tuoi'))
        return kq
    # Đổi thẻ camp, mã, Page hay đổi ngày bắt đầu thì phần cộng dồn vẫn thế, trừ khi lọc theo kết quả của khoảng đang xem
    luy = core.nho(db, 'ads_luy_ke', (g.ads, den, tu if loc['kq'] or loc['chi'] else '', tuple(sorted(loc.items())), tuple(vao)), luy_ke, 4)

    # Ngân sách: camp đang bật lúc này khớp bộ lọc, không phụ thuộc khoảng ngày. Đã tiêu: chi của chính các camp đó ở ngày có số mới nhất
    bat = {k: t['ngan_sach'] for k, t in tt.items() if t['bat'] and khop(k)}
    co_ns = {k for k, v in bat.items() if v}
    ns = dict(ngay=cuoi, camp=len(bat), co=len(co_ns), tong=None, tieu=None, con=None)
    if co_ns:
        t = sum(bat[k] for k in co_ns)
        d = sum(r['chi'] for r in db.execute(f'SELECT camp,tk,SUM(chi) chi FROM {g.ads} WHERE mess=1 AND ngay=? GROUP BY camp,tk', (cuoi,)) if (r['camp'], r['tk']) in co_ns)
        ns.update(tong=t, tieu=d, con=max(0, t - d))

    return dict(tu=tu, den=den, cap=cap, **hoan, chung=chung, tong=_gon(tong) | so_tong | dict(danh_gia=danh_gia(tong, n)),
                dt_tong=tong['dt'] + khac['dt'] + sai['dt'] + doi, don_tong=tong['don'] + khac['don'] + sai['don'],
                khac=None if theo_camp else khac, sai_id=sai, camp_la=la, doi=doi, khach_cu=cu, dt_cu=dt_cu, nguoi_cu=len(nguoi_cu), ngan_sach=ns, top=top, yeu=yeu,
                canh=[{x: d[x] for x in ('ten', 'tk', 'ma', 'page', 'bat', 'tuoi', 'chi', 'don', 'dt', 'roas', 'don_fb', 'dt_fb', 'roas_fb', 'hoa_hong', 'canh')} | dict(roas3=d['ngan'][NGAN[0]]['roas']) for d in canh], so_fb=so_fb, hoa_von=round(hv, 2),
                lang_phi=dict(chi=tien_phi, camp=len(phi), pt=_chia(tien_phi, tong['chi']), thieu_id=tu < moc_id, tu_id=moc_id,
                              ds=[{x: d[x] for x in ('ten', 'tk', 'ma', 'page', 'chi', 'tin_nhan', 'bat', 'tuoi')} | dict(canh=d.get('canh'), roas3=d['ngan'][NGAN[0]]['roas']) for d in phi[:5]]), luy=luy, ds=ds, nguong=n, ten_goi=goi,
                chon={k: xep_chon(k, v | chon[k]) for k, v in co.items()}, dt_chon=dt_chon)


@route('GET', '/api/ads/phan_tich', quyen='ms_ads', nho_ca=True)
def phan_tich(x):
    nd, (tu, den) = ads.ngay_du(x.db), _khoang(x.q)
    if not nd:
        return {'co_du_lieu': False}
    return {'co_du_lieu': True, 'anh_qc': anh_qc.cua_ma(x.db), 'ngay_du': nd, 'nap_luc': _nap_luc(x.db), **tinh(x.db, tu, den, _loc(x.q), chuoi(x.q.get('cap')) or 'camp', ben_trong=_trong(x.q))}


def _trong(q):
    """Các nấc đã bấm qua, gửi lên dạng JSON: {"camp": tên, "tk": tên, "nhom": tên}."""
    if not q.get('trong'):
        return None
    try:
        d = json.loads(q['trong'])
    except (ValueError, RecursionError):
        d = None
    if not isinstance(d, dict) or not d or any(k not in VAO or not isinstance(v, str) or not 0 < len(v) <= 300 for k, v in d.items()):
        raise Loi('Không rõ dòng cần xem bên trong')
    return d


def _roas(v, ten):
    try:
        v = round(float(str(v).replace(',', '.')), 2)
    except ValueError:
        raise Loi(f'{ten} phải là số')
    if not 0 < v <= 100:
        raise Loi(f'{ten} phải từ 0,01 đến 100')
    return v


@route('GET', ads_that.GOC, quyen='ms_ads', nho_ca=True)
def phan_tich_that(x):
    """Cùng cách tính, số lấy từ đơn POS Cake và Facebook."""
    nd, (tu, den) = ads_that.ngay_du(x.db), _khoang(x.q)
    if not nd:
        return {'co_du_lieu': False}
    return {'co_du_lieu': True, 'that': True, 'anh_qc': anh_qc.cua_ma(x.db), 'ngay_du': nd, 'nap_luc': ads_that.nap_luc(x.db), **tinh(x.db, tu, den, _loc(x.q), chuoi(x.q.get('cap')) or 'camp', THAT, ben_trong=_trong(x.q))}


def _ds_don(x, g):
    """Mọi đơn trong khoảng và bộ lọc đang xem. Tên, số điện thoại khách chỉ trả cho người xem được đơn của cả đội."""
    ds, xem = tinh(x.db, *_khoang(x.q), _loc(x.q), g=g, chi_don=True), x.co('don') and x.co('xem_het')
    ids = json.dumps([d['id'] for d in ds])
    them = {r[0]: r for r in x.db.execute('''SELECT o.id,k.name,o.ma_ngoai ma,o.status FROM orders o JOIN customers k ON k.id=o.customer_id
        WHERE o.id IN(SELECT value FROM json_each(?1)) UNION ALL SELECT -id,ten,'',trang_thai FROM ds_dong WHERE id IN(SELECT -value FROM json_each(?1) WHERE value<0)''', (ids,))}
    for d in ds:
        m, sdt = them.get(d['id']), d.pop('sdt')
        d['tt'] = m['status'] if m else ''
        if xem and m:
            d.update(ten=m['name'], sdt=sdt, ma_don=m['ma'] or '')
    return {'ds': sorted(ds, key=lambda d: (d['ngay'], d['id']), reverse=True), 'ten_khach': bool(xem)}


@route('GET', '/api/ads/phan_tich/don', quyen='ms_ads')
def don_sheet(x):
    return _ds_don(x, CHUNG)


@route('GET', ads_that.GOC + '/don', quyen='ms_ads')
def don_that(x):
    return _ds_don(x, THAT)


@route('GET', '/api/ads/ty_le_hoan', quyen='cd_hoan')
def xem_ty_le_hoan(x):
    """Mục Tỷ lệ hoàn ở Cài đặt: mỗi kỳ một số."""
    return {'ds': muc_hoan.bang_ky(x.db), 'toi_da': muc_hoan.TOI_DA}


@route('POST', '/api/ads/ty_le_hoan', quyen='cd_hoan')
def dat_ty_le_hoan(x):
    """{so, ngay}: một kỳ, ngay là một ngày trong kỳ đó, bỏ trống là kỳ hôm nay. {ds: [{so, ngay}]}: nhiều kỳ một lần, sai một kỳ thì không ghi kỳ nào."""
    ds = [x.body] if x.body.get('ds') is None else x.body['ds']
    if not isinstance(ds, list) or not 0 < len(ds) <= 24 or any(not isinstance(r, dict) for r in ds):
        raise Loi('Chưa có kỳ nào để lưu')
    for r in ds:
        ngay = core.doc_ngay(r.get('ngay'), 'Ngày', False) or core.hom_nay()
        hoan = muc_hoan.dat(x.db, x.user['id'], r.get('so'), ngay)
    return {'hoan': hoan, 'ky': ads.ky(ngay)}


@route('POST', '/api/ads/phan_tich/nguong', quyen='ms_camp')
def dat_nguong(x):
    """Ngưỡng chung cho cả đội."""
    n = dict(tot=_roas(x.body.get('tot'), 'ROAS tốt'), toi_thieu=_roas(x.body.get('toi_thieu'), 'ROAS tối thiểu'),
             chi=doc_int(x.body.get('chi'), 'Chi tối thiểu', 0, 100_000_000))
    if n['toi_thieu'] >= n['tot']:
        raise Loi('ROAS tối thiểu phải thấp hơn ROAS tốt')
    x.db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (KHOA_CD, json.dumps(n)))
    nhat_ky(x.db, x.user['id'], 'Sửa ngưỡng Phân tích Ads', f"ROAS tốt {n['tot']}, tối thiểu {n['toi_thieu']}, chi từ {core.tien(n['chi'])}")
    return {'nguong': n}


@route('POST', '/api/ads/phan_tich/ten_page', quyen='ms_camp')
def dat_ten_page(x):
    """Đặt tên cho các Page. Để trống thì quay lại tên CRM tự lấy từ Sheet, POS."""
    ten = x.body.get('ten')
    if not isinstance(ten, dict) or len(ten) > 100 or any(not re.fullmatch(r'Page \d{1,3}', k) for k in ten):
        raise Loi('Không rõ Page cần đặt tên')
    r = x.db.execute('SELECT value FROM settings WHERE key=?', (KHOA_PAGE_TAY,)).fetchone()
    moi = (json.loads(r[0]) if r else {}) | {k: chuoi(v, 80) for k, v in ten.items()}
    x.db.execute('DELETE FROM settings WHERE key=?', (KHOA_PAGE_TAY,))
    goc = ten_goi(x.db)['page']
    moi = {k: v for k, v in moi.items() if v and v != goc.get(k)}
    x.db.execute('INSERT INTO settings(key,value) VALUES(?,?)', (KHOA_PAGE_TAY, json.dumps(moi, ensure_ascii=False)))
    nhat_ky(x.db, x.user['id'], 'Đặt tên Page', ', '.join(f'{k}: {v}' for k, v in moi.items()) or 'Dùng tên tự lấy')
    return {'ten_goi': ten_goi(x.db)}


@route('POST', '/api/ads/phan_tich/sao', quyen='ms_ads')
def dat_sao(x):
    """Gắn hoặc bỏ sao theo dõi một camp, mã, Page, tài khoản."""
    loai, ten, ds = chuoi(x.body.get('loai')), chuoi(x.body.get('ten'), 300), sao(x.db)
    if loai not in SAO or not ten:
        raise Loi('Không rõ dòng cần theo dõi')
    ds[loai] = [t for t in ds[loai] if t != ten] + ([ten] if x.body.get('bat') else [])
    if len(ds[loai]) > 200:
        raise Loi('Đang theo dõi quá nhiều dòng, hãy bỏ bớt')
    x.db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (KHOA_SAO, json.dumps(ds, ensure_ascii=False)))
    return {'sao': bool(x.body.get('bat'))}
