"""Phân tích Ads: một bộ lọc áp cho mọi số trên màn, cách tính theo tab "Phân tích Ads MSmile" của Google Sheet.
Chỉ tính quảng cáo tin nhắn (mess=1). Tỷ lệ ads thực, hoa hồng thực theo mức cố định của Sheet, khác luật chấm điểm ở ads.py (dùng tỷ lệ hoàn thật)."""
import json
import re
from collections import defaultdict

from crm import core
from crm.core import Loi, bo_dau, chuoi, doc_int, nhat_ky, route

from . import ads
from .api_ads import _khoang, _nap_luc

# Công thức ghi ngay trên Sheet: CP ads ÷ (DT/1,08 × 82%) và DT/1,01 × 82% × (42% − tỷ lệ ads)
CHIA_TY_LE, CHIA_HOA_HONG, CON_LAI, MUC_LAI = 1.08, 1.01, 0.82, 0.42
CAP = {'camp': 'Chiến dịch', 'nhom': 'Nhóm quảng cáo', 'ma': 'Mã hàng', 'page': 'Page', 'tk': 'Tài khoản', 'ngay': 'Ngày'}
TUOI = {'1': (0, 1), '2-3': (2, 3), '4-7': (4, 7), '8': (8, 10**6)}
KHOA_SAO, SAO = 'ms_phan_tich_sao', ('camp', 'ma', 'page', 'tk')  # dòng gắn sao, chung cho cả đội như trên Sheet
KHOA_CD, NGUONG = 'ms_phan_tich_nguong', dict(tot=6, toi_thieu=4, chi=150_000)
SO = ('chi', 'hien_thi', 'click', 'tin_nhan', 'don_fb', 'dt_fb', 'don', 'dt', 'mon')


def ty_le_ads(chi, dt):
    return chi / (dt / CHIA_TY_LE * CON_LAI) if dt else None


def hoa_hong(chi, dt):
    """DT/1,01 × 82% × (42% − tỷ lệ ads), viết gọn lại để chi mà chưa có đơn thì ra số âm chứ không ra 0."""
    return round((dt * CON_LAI * MUC_LAI - chi * CHIA_TY_LE) / CHIA_HOA_HONG)


def nguong(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA_CD,)).fetchone()
    return NGUONG | (json.loads(r[0]) if r else {})


def sao(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA_SAO,)).fetchone()
    return {c: [] for c in SAO} | (json.loads(r[0]) if r else {})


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
    c = o['chi']
    return dict(roas=_chia(o['dt'], c), roas_fb=_chia(o['dt_fb'], c), chi_don=_chia(c, o['don'], 0), chi_don_fb=_chia(c, o['don_fb'], 0),
                chi_tin=_chia(c, o['tin_nhan'], 0), cpm=_chia(c * 1000, o['hien_thi'], 0), chot=_chia(o['don'], o['tin_nhan']),
                tb_don=_chia(o['dt'], o['don'], 0), tb_don_fb=_chia(o['dt_fb'], o['don_fb'], 0),
                ty_le=None if not o['dt'] else round(ty_le_ads(c, o['dt']), 4), hoa_hong=hoa_hong(c, o['dt']) if c or o['dt'] else None)


def _trang_thai_camp(db):
    """{(camp, tk): đang bật, số ngày có chi, ngân sách ngày, nhom: {tên nhóm: ngân sách}, loai: {(mã, Page)}}.
    Trạng thái lấy ở dòng mới nhất của từng nhóm: camp hôm nay chưa tiêu đồng nào vẫn là đang bật.
    Ngân sách lấy ở tab "Ngân sách Ads"; tab đó chỉ ghi camp đang bật nên có mặt cũng là đang bật."""
    ra = {}
    moi = lambda: dict(bat=False, tuoi=0, ngan_sach=None, nhom={}, loai=set(), ten=set())  # noqa: E731
    for r in db.execute('SELECT camp,tk,COUNT(DISTINCT CASE WHEN chi>0 THEN ngay END) tuoi FROM ads_ngay WHERE mess=1 GROUP BY camp,tk'):
        ra[(r['camp'], r['tk'])] = moi() | dict(tuoi=r['tuoi'])
    for r in db.execute('SELECT camp,tk,ma,page,nhom_qc,trang_thai,MAX(ngay) FROM ads_ngay WHERE mess=1 GROUP BY camp,tk,nhom_qc,nhom_id'):
        if r['trang_thai'] == 'Đang chạy':
            t = ra[(r['camp'], r['tk'])]
            t['bat'] = True
            t['loai'].add((r['ma'] or 'Chưa rõ', r['page'] or 'Chưa rõ'))
            t['ten'].add(r['nhom_qc'] or '')
    for r in db.execute('SELECT camp,tk,nhom_qc,ngan_sach,ma,page FROM ngan_sach_ads WHERE mess=1'):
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
    loc = {k: chuoi(q.get(k), 1000) for k in ('ma', 'tk', 'page', 'tt', 'tuoi', 'tim')}  # ma, tk, page: nhiều giá trị cách nhau bằng dấu |
    if loc['tt'] not in ('', 'bat', 'tat'):
        raise Loi('Trạng thái camp không đúng')
    if loc['tuoi'] and loc['tuoi'] not in TUOI:
        raise Loi('Số ngày chạy không đúng')
    return loc


def _luy_ke(db, den, dk, hop_camp, theo_camp):
    """Số cộng dồn tới ngày den: từ đầu tháng, từ đầu kỳ (ngày 15), từ đầu. Cùng bộ lọc với cả màn.
    phi: cộng tiền chi của từng camp ở những ngày camp đó không ra đơn nào. phi_chac: phần của camp chưa ra đơn nào trong cả khoảng cộng dồn.
    Trước NGAY_CO_ID đơn chưa ghi đủ ID quảng cáo, tính vào thì camp nào cũng thành lãng phí, nên bắt đầu từ ngày đó."""
    dau = db.execute('SELECT MIN(ngay) FROM ads_ngay WHERE mess=1').fetchone()[0]
    if not dau or dau > den:
        return []
    thieu = den < ads.NGAY_CO_ID
    if not thieu:
        dau = max(dau, ads.NGAY_CO_ID)
    k, muc = ads.ky(den), []
    for ma, ten, tu in (('thang', f'Tháng {int(den[5:7])}', den[:8] + '01'), ('ky', k['ten'], k['tu']), ('dau', 'Từ đầu', dau)):
        tu = max(tu, dau)
        if all(m['tu'] != tu for m in muc):
            muc.append(dict(ma=ma, ten=ten, tu=tu))
    camp, khac = defaultdict(lambda: [0, 0, 0]), defaultdict(int)  # (ngày, camp) -> chi, đơn, doanh thu
    for r in db.execute('SELECT ngay,camp,tk,nhom_qc,ma,page,SUM(chi) chi FROM ads_ngay WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY ngay,camp,tk,nhom_qc,ma,page', (dau, den)):
        if dk(r) and hop_camp((r['camp'], r['tk'])):
            camp[(r['ngay'], (r['camp'], r['tk']))][0] += r['chi'] or 0
    for r in db.execute("""SELECT ngay,camp,tk,nhom_qc,ma,page,doanh_thu,chot FROM ds_dong
                           WHERE (chot=1 OR doi=1) AND (camp='' OR mess=1) AND ngay BETWEEN ? AND ?""", (dau, den)):
        if not dk(r) or (not hop_camp((r['camp'], r['tk'])) if r['camp'] else theo_camp):
            continue
        if r['camp'] and r['chot']:
            o = camp[(r['ngay'], (r['camp'], r['tk']))]
            o[1] += 1
            o[2] += r['doanh_thu']
        else:
            khac[r['ngay']] += r['doanh_thu']
    for m in muc:
        theo, tung = defaultdict(lambda: dict(chi=0, phi=0, dt=0, don=0)), defaultdict(lambda: [0, 0])
        for (ngay, c), (chi, don, dt) in camp.items():
            if ngay >= m['tu']:
                o = theo[ngay]
                o['chi'] += chi
                o['don'] += don
                o['dt'] += dt
                o['phi'] += 0 if don else chi
                tung[c][0] += chi
                tung[c][1] += don
        t, ds = dict(chi=0, phi=0, dt=0, don=0), []
        n = m['tu']
        while n <= den:
            o = theo.get(n) or dict(chi=0, phi=0, dt=0, don=0)
            for x in t:
                t[x] += o[x]
            ds.append(dict(ngay=n, **o, luy=dict(t, **_luy_so(t))))
            n = core.cong_ngay(n, 1)
        chac = [chi for chi, don in tung.values() if chi and not don]
        m.update(t, **_luy_so(t), den=den, thieu_id=thieu, dt_tong=t['dt'] + sum(v for n, v in khac.items() if n >= m['tu']),
                 phi_chac=sum(chac), camp_chac=len(chac), ngay=ds[-62:])
    return muc


def _luy_so(t):
    return dict(roas=_chia(t['dt'], t['chi']), ty_le=round(ty_le_ads(t['chi'], t['dt']), 4) if t['dt'] else None,
                hoa_hong=hoa_hong(t['chi'], t['dt']) if t['chi'] or t['dt'] else None, phi_pt=_chia(t['phi'], t['chi']))


def tinh(db, tu, den, loc, cap='camp'):
    if cap not in CAP:
        raise Loi('Cấp xem không đúng')
    n, ds_sao = nguong(db), sao(db)
    cuoi = db.execute('SELECT MAX(ngay) FROM ads_ngay WHERE mess=1').fetchone()[0] or ''
    tt = _trang_thai_camp(db)

    def hop_camp(k):
        t = tt.get(k)
        if loc['tt'] and (not t or t['bat'] != (loc['tt'] == 'bat')):
            return False
        return not loc['tuoi'] or bool(t and TUOI[loc['tuoi']][0] <= t['tuoi'] <= TUOI[loc['tuoi']][1])

    chon = {k: set(loc[k].split('|')) - {''} for k in ('ma', 'tk', 'page')}
    tim = bo_tim(loc.get('tim'))

    def dk(r):
        return all(not chon[k] or (r[k] or 'Chưa rõ') in chon[k] for k in chon) and (
            not tim or tim((r['camp'] or '', r['nhom_qc'] or '', r['ma'] or '', r['page'] or '', r['tk'] or '')))

    theo_camp = bool(loc['tk'] or loc['tt'] or loc['tuoi'])  # đơn không gắn camp thì không biết thuộc camp nào
    co = dict(ma=set(), tk=set(), page=set())
    nhom = {c: defaultdict(lambda: dict.fromkeys(SO, 0)) for c in CAP}
    phu = defaultdict(lambda: dict(ma=defaultdict(int), page=defaultdict(int)))
    tong = dict.fromkeys(SO, 0)

    def khoa(r):
        return dict(camp=(r['camp'], r['tk']), nhom=(r['nhom_qc'] or 'Chưa rõ', r['camp'], r['tk']), ma=r['ma'] or 'Chưa rõ', page=r['page'] or 'Chưa rõ', tk=r['tk'] or 'Chưa rõ', ngay=r['ngay'])

    def cong(r, so):
        k = khoa(r)
        for o in (tong, *(nhom[c][k[c]] for c in CAP)):
            for x, v in so.items():
                o[x] += v
        for c in ('camp', 'nhom'):
            for x in ('ma', 'page'):
                phu[(c, k[c])][x][k[x]] += so.get('chi', 0)

    for r in db.execute("""SELECT ngay,camp,tk,nhom_qc,ma,page,SUM(chi) chi,SUM(hien_thi) hien_thi,SUM(click) click,SUM(tin_nhan) tin_nhan,SUM(don_fb) don_fb,SUM(dt_fb) dt_fb
                           FROM ads_ngay WHERE mess=1 AND ngay BETWEEN ? AND ? GROUP BY ngay,camp,tk,nhom_qc,ma,page""", (tu, den)):
        for x in co:
            co[x].add(r[x] or 'Chưa rõ')
        if dk(r) and hop_camp((r['camp'], r['tk'])):
            cong(r, {x: r[x] or 0 for x in SO[:6]})

    # khac: đơn không ghi ID. sai: có ID nhưng không ra camp nào, nên chưa tính được cho quảng cáo. la: ra camp nhưng camp đó không có trong bảng quảng cáo
    khac, sai, la, doi, cu = dict(don=0, dt=0), dict(don=0, dt=0), 0, 0, 0
    # cu: khách đã có đơn chốt ở ngày trước đó, trong bảng Doanh số hoặc trong hồ sơ khách
    for r in db.execute("""SELECT d.ngay,d.camp,d.tk,d.nhom_qc,d.ma,d.page,d.qc_id,d.doanh_thu,d.so_luong,d.chot,
            d.sdt<>'' AND (EXISTS(SELECT 1 FROM ds_dong t WHERE t.sdt=d.sdt AND t.chot=1 AND t.ngay<d.ngay)
              OR EXISTS(SELECT 1 FROM customers c WHERE c.phone=d.sdt AND c.mua_dau<>'' AND substr(c.mua_dau,1,10)<d.ngay)) cu
            FROM ds_dong d WHERE (d.chot=1 OR d.doi=1) AND (d.camp='' OR d.mess=1) AND d.ngay BETWEEN ? AND ?""", (tu, den)):
        co_camp = bool(r['camp'])
        if not dk(r) or (co_camp and not hop_camp((r['camp'], r['tk']))) or (not co_camp and theo_camp):
            continue
        if not r['chot']:
            doi += r['doanh_thu']
            continue
        cu += r['cu']
        if co_camp:
            la += (r['camp'], r['tk']) not in tt
            cong(r, dict(don=1, dt=r['doanh_thu'], mon=r['so_luong']))
        else:
            o = sai if re.fullmatch(r'\d{6,}', r['qc_id'] or '') else khac
            o['don'] += 1
            o['dt'] += r['doanh_thu']

    def dong(c, k, o):
        d = dict(ten=k if isinstance(k, str) else k[0], **o, **chi_so(o), danh_gia=danh_gia(o, n))
        if c in ('camp', 'nhom'):
            ck, p = k[-2:], phu[(c, k)]
            t = tt.get(ck, {})
            nhieu = lambda x: max(p[x], key=p[x].get, default='')  # noqa: E731
            d.update(camp=ck[0], tk=ck[1], ma=nhieu('ma'), page=nhieu('page'), bat=t.get('bat'), tuoi=t.get('tuoi'),
                     ngan_sach=t.get('ngan_sach') if c == 'camp' else t.get('nhom', {}).get(k[0]))
        c, ten = ('camp', d['camp']) if c == 'nhom' else (c, d['ten'])
        d['sao'] = ten in ds_sao.get(c, ())
        return d

    xep = lambda c: [dong(c, k, o) for k, o in nhom[c].items()]  # noqa: E731
    ds = sorted(xep(cap), key=(lambda d: d['ten']) if cap == 'ngay' else (lambda d: (-d['chi'], -d['dt'], d['ten'])), reverse=cap == 'ngay')
    khop = lambda k: hop_camp(k) and any(dk(dict(ma=m, page=p, tk=k[1], camp=k[0], nhom_qc=' | '.join(sorted(tt[k]['ten'])))) for m, p in tt[k]['loai'])  # noqa: E731
    # Dòng đang theo dõi vẫn hiện dù khoảng này chưa chi, chưa có đơn; đang lọc thì phải khớp bộ lọc
    co_dong, trong = {(d['camp'], d['tk']) if cap == 'camp' else d['ten'] for d in ds}, dict.fromkeys(SO, 0)
    them = [k for k in tt if k[0] in ds_sao['camp'] and khop(k)] if cap == 'camp' else [] if any(loc.values()) else ds_sao.get(cap, [])
    ds = sorted([*ds, *(dong(cap, k, trong) for k in them if k not in co_dong)], key=lambda d: not d['sao'])
    top, yeu = [], []
    for c in ('tk', 'page', 'ma', 'camp'):
        du = sorted((d for d in xep(c) if d['chi'] >= n['chi'] and d['ten'] != 'Chưa rõ'), key=lambda d: (-d['roas'], -d['chi']))
        top.append(dict(cap=c, nhan=CAP[c], dong=du[0] if du else None))
        yeu.append(dict(cap=c, nhan=CAP[c], dong=du[-1] if len(du) > 1 else None))
    phi = sorted((dong('camp', k, o) for k, o in nhom['camp'].items() if o['chi'] and not o['don']), key=lambda d: -d['chi'])
    tien_phi = sum(d['chi'] for d in phi)

    luy = _luy_ke(db, den, dk, hop_camp, theo_camp)

    # Ngân sách: camp đang bật lúc này khớp bộ lọc, không phụ thuộc khoảng ngày. Đã tiêu: chi của chính các camp đó ở ngày có số mới nhất
    bat = {k: t['ngan_sach'] for k, t in tt.items() if t['bat'] and khop(k)}
    co_ns = {k for k, v in bat.items() if v}
    ns = dict(ngay=cuoi, camp=len(bat), co=len(co_ns), tong=None, tieu=None, con=None)
    if co_ns:
        t = sum(bat[k] for k in co_ns)
        d = sum(r['chi'] for r in db.execute('SELECT camp,tk,SUM(chi) chi FROM ads_ngay WHERE mess=1 AND ngay=? GROUP BY camp,tk', (cuoi,)) if (r['camp'], r['tk']) in co_ns)
        ns.update(tong=t, tieu=d, con=max(0, t - d))

    return dict(tu=tu, den=den, cap=cap, tong=tong | chi_so(tong) | dict(danh_gia=danh_gia(tong, n)),
                dt_tong=tong['dt'] + khac['dt'] + sai['dt'] + doi, don_tong=tong['don'] + khac['don'] + sai['don'],
                khac=None if theo_camp else khac, sai_id=sai, camp_la=la, doi=doi, khach_cu=cu, ngan_sach=ns, top=top, yeu=yeu,
                lang_phi=dict(chi=tien_phi, camp=len(phi), pt=_chia(tien_phi, tong['chi']), thieu_id=tu < ads.NGAY_CO_ID,
                              ds=[{x: d[x] for x in ('ten', 'tk', 'ma', 'page', 'chi', 'tin_nhan', 'bat', 'tuoi')} for d in phi[:5]]), luy=luy, ds=ds, nguong=n,
                chon={k: sorted(v | chon[k]) for k, v in co.items()})


@route('GET', '/api/ads/phan_tich', quyen='ms_ads')
def phan_tich(x):
    nd, (tu, den) = ads.ngay_du(x.db), _khoang(x.q)
    if not nd:
        return {'co_du_lieu': False}
    return {'co_du_lieu': True, 'ngay_du': nd, 'nap_luc': _nap_luc(x.db), **tinh(x.db, tu, den, _loc(x.q), chuoi(x.q.get('cap')) or 'camp')}


def _roas(v, ten):
    try:
        v = round(float(str(v).replace(',', '.')), 2)
    except ValueError:
        raise Loi(f'{ten} phải là số')
    if not 0 < v <= 100:
        raise Loi(f'{ten} phải từ 0,01 đến 100')
    return v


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
