"""Nhân sự, mảng 4: bảng công của quản lý (theo ngày, theo tháng), sửa công, chốt công, Excel. Hợp đồng: NHAN-SU.md
Tháng đã chốt luôn đọc từ chot.du_lieu, không tính lại: đổi ca, đổi ngày lễ về sau không làm lệch bảng đã trả lương."""
import datetime as dt
import json

from . import nen, ns_bang_loc
from . import ns_don_tu as DT, ns_nen as N
from .nen import Loi, one, route, rows

NHOM = ('vang', 'chua', 'thieu', 'tre', 'nghi', 'dang')
NHOM_THANG = {'tre': lambda g: g['lan_muon'], 'vang': lambda g: g['vang'], 'thieu': lambda g: g['thieu'], 'nghi': lambda g: g['phep'] + g['che_do'] + g['khong_luong']}
THU = ('T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN')
SO_LOI = 100  # chỉ kèm chừng này việc cần xử lý khi chốt, còn lại báo bằng số đếm


def khoi_tao():
    # Mở chốt thì bản đã chốt chuyển sang đây, không mất: còn đối chiếu được với lương đã trả
    N.db().execute('CREATE TABLE IF NOT EXISTS chot_cu(id INTEGER PRIMARY KEY, thang TEXT NOT NULL, luc TEXT NOT NULL, boi INTEGER, du_lieu TEXT NOT NULL, mo_luc TEXT NOT NULL, mo_boi INTEGER, ly_do TEXT NOT NULL)')


# ---------- Lấy số liệu ----------
def _xem(x):
    xem = N.duoc_xem(x.user)
    if xem is not None and not xem:
        raise Loi('Bảng công dành cho người quản lý. Xem công của bạn ở màn Chấm công', 403)
    return xem


def _loc(x):
    return nen.so_nguyen(x.q['phong'], 'Phòng') if x.q.get('phong') else 0


def _trang(x, ds):
    trang = nen.so_nguyen(x.q.get('trang') or 1, 'Trang')
    moi = nen.so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if moi not in (10, 20, 50, 100):
        raise Loi('Số dòng chưa đúng')
    return ds[(trang - 1) * moi:trang * moi]


def _ten_tk():
    return {r['id']: r['ten'] for r in nen.db().execute('SELECT id,ten FROM tai_khoan')}


def _ngay_vn(i):
    return f'{i[8:]}/{i[5:7]}/{i[:4]}'


def _thang_vn(t):
    return f'{t[5:]}/{t[:4]}'


def _chot(t):
    r = one(N.db().execute('SELECT * FROM chot WHERE thang=?', (t,)))
    return r and r | {'du_lieu': json.loads(r['du_lieu'])}


def _nhan_vien(tu, den):
    """Người có ít nhất một ngày làm trong khoảng."""
    return rows(N.db().execute("SELECT * FROM nhan_vien WHERE ngay_vao<=? AND NOT(nghi_viec=1 AND ngay_nghi<>'' AND ngay_nghi<?)", (den, tu)))


def _kiem(r, phong):
    """Đang lọc theo phòng và người này chỉ kiêm nhiệm ở đó. Số công của họ tính ở phòng chính."""
    return bool(phong) and r['nv']['phong_id'] != phong


def lich_thang(c, tu, den):
    """Công chuẩn và số giờ làm của trọn tháng theo lịch ca, không tính ngày vào hay ngày nghỉ việc. Bảng lương chia theo hai số này."""
    lich = [l for d in N.cac_ngay(tu, den) if (l := N.lich_ngay(c, d))]
    return {'cong': sum(l['cong'] for l in lich), 'gio': sum(b - a for l in lich for _, a, b, _ in N.buoi_cua(l)) / 60}


def lich_luc_chot(c, nv_id):
    """Ca của một người lúc chốt công, dạng như N.ca_cua. None: tháng chốt từ trước bản có phần này, chưa giữ giờ ca."""
    ca = c['du_lieu'].get('lich', {}).get(str(nv_id), {}).get('ca')
    return ca and {'lich': ca}


def bang_thang(t, xem=None, phong=0, nv=0, phep=True):
    """(danh sách {nv, ngay, tong, chuan, phep}, {ngày lễ: tên}, dòng chốt hoặc None). Đã chốt thì lấy nguyên bản đã lưu."""
    tu, den = N.dau_cuoi(t)
    c = _chot(t)

    def giu(i):
        return (xem is None or i in xem) and (not nv or i == nv)
    if c:
        le, ds = c['du_lieu']['le'], [r for r in c['du_lieu']['nv'].values() if giu(r['nv']['id']) and N.o_phong(r['nv'], phong)]
    else:
        le = {r['ngay']: r['ten'] for r in N.db().execute('SELECT * FROM ngay_le WHERE ngay BETWEEN ? AND ?', (tu, den))}
        goc = [n for n in _nhan_vien(tu, den) if giu(n['id'])]
        gon = {g['id']: g for g in N.gon(goc, N.kiem_nhiem(tu, max(tu, min(den, N.nay())))) if N.o_phong(g, phong)}
        nguoi = [n for n in goc if n['id'] in gon]
        k, ca, ph = N.tinh(nguoi, tu, den), N.lich_ca(), N.phep_nhieu(nguoi, int(t[:4])) if phep else {}
        ds = [{'nv': gon[n['id']], 'ngay': k[n['id']], 'tong': N.tong(k[n['id']]), 'chuan': N.chuan(n, tu, den, ca), 'phep': ph.get(n['id'])} for n in nguoi]
    return sorted(ds, key=lambda r: (_kiem(r, phong), r['nv']['phong'], r['nv']['ma'])), le, c


def _can_xem(k, d, nay):
    """Ngày đã qua mà còn thiếu giờ hoặc vắng không đơn."""
    return d < nay and bool(k['thieu'] or k['vang'])


def _don_ngay(tu, den, ids, tt):
    o = lambda ds: ','.join('?' * len(ds))
    return rows(N.db().execute(f"SELECT * FROM don WHERE trang_thai IN({o(tt)}) AND tu<=? AND den>=? AND nv_id IN({o(ids)}) ORDER BY tu,id", (*tt, den, tu, *ids))) if ids else []


def _don_gon(r):
    return {k: r[k] for k in ('id', 'loai', 'tu', 'den', 'buoi', 'gio_vao', 'gio_ra', 'phut', 'ly_do', 'trang_thai')}


def _o_gon(k):
    """Phần của một ngày công đủ để vẽ một ô."""
    return {i: k[i] for i in ('tt', 'hieu', 'vao', 'ra', 'muon', 'som', 'cong', 'vang', 'ngoai_vp')}


# ---------- Một ngày ----------
def _nhom(n, k):
    """Nhóm để đếm và lọc. 'khong': ngày nghỉ, ngày lễ, chưa tới. 'mien': người không phải chấm công."""
    tt = k['tt']
    if tt in ('le', 'nghi', 'sau'):
        return 'khong'
    if tt == 'nghi_don':
        return 'nghi'
    if tt in ('vang', 'thieu', 'chua'):
        return tt
    if not n['cham'] and not k['vao']:
        return 'mien'
    if tt == 'nua':
        if k['vang']:
            return 'vang'
        if not k['vao'] and k['phep'] + k['che_do'] + k['khong_luong']:
            return 'nghi'
    return 'dang'


def _hang(r):
    if r['nhom'] == 'dang':
        return 3 if r['kq']['muon'] else 4 if r['kq']['som'] else 6
    return {'vang': 0, 'chua': 1, 'thieu': 2, 'nghi': 5, 'mien': 7, 'khong': 8}[r['nhom']]


def _khoang(tu, den, d, xem, phong):
    """({nv_id: {nv, ngay: {ngày: kết quả}}}, {ngày lễ: tên}, {nv_id: dòng nhân viên}) của vài ngày liền nhau. Ngày thuộc tháng đã chốt thì lấy bản chốt.
    Hai tháng khác nhau thì tên, phòng lấy theo tháng của ngày d; dòng nhân viên chỉ có khi tháng của d chưa chốt."""
    ds, le, goc = {}, {}, {}
    for t in sorted({tu[:7], den[:7]}, key=lambda t: t == d[:7]):
        a, b = N.dau_cuoi(t)
        a, b = max(a, tu), min(b, den)
        if N.da_chot(t):
            chot, le_t, _ = bang_thang(t, xem, phong)
            moi = [(r['nv'], {i: k for i, k in r['ngay'].items() if a <= i <= b}) for r in chot]
            le |= {i: ten for i, ten in le_t.items() if a <= i <= b}
        else:
            nguoi = [n for n in _nhan_vien(a, b) if xem is None or n['id'] in xem]
            gon = {g['id']: g for g in N.gon(nguoi, N.kiem_nhiem(d)) if N.o_phong(g, phong)}
            nguoi = [n for n in nguoi if n['id'] in gon]
            k = N.tinh(nguoi, a, b)
            moi = [(g, k[i]) for i, g in gon.items()]
            le |= {r['ngay']: r['ten'] for r in N.db().execute('SELECT * FROM ngay_le WHERE ngay BETWEEN ? AND ?', (a, b))}
            if t == d[:7]:
                goc = {n['id']: n for n in nguoi}
        for g, k in moi:
            o = ds.setdefault(g['id'], {'ngay': {}})
            o['nv'] = g
            o['ngay'] |= k
    return ds, le, goc


def _dem_ngay(ds, i, le):
    """Tóm tắt một ngày cho dải tuần. can: số người phải có mặt; co: số người có đi làm."""
    o = [(r['nv'], r['ngay'][i]) for r in ds.values() if i in r['ngay']]
    nhom = [_nhom(n, k) for n, k in o]
    can = sum(g not in ('khong', 'mien') for g in nhom)
    return {'ngay': i, 'le': le.get(i, ''), 'can': can, 'nghi_het': not any(k['tt'] not in ('nghi', 'le') for _, k in o), 'co': sum(bool(k['vao']) or g == 'dang' for g, (_, k) in zip(nhom, o)),
            'tre': sum(k['muon'] > 0 for _, k in o), **{g: nhom.count(g) for g in ('vang', 'thieu', 'nghi', 'chua')}}


def _phut_ngay(d, s):
    return int((dt.datetime.fromisoformat(s) - dt.datetime.fromisoformat(d + 'T00:00:00')).total_seconds() // 60)


def _them_gio(r, d, ca, dung, luc):
    """Thêm thứ để vẽ dải giờ: ca, các đoạn tạm dừng (phút kể từ 0 giờ), tổng giờ làm tới lúc này."""
    k, lam = r['kq'], r['kq']['lam'] if r['kq']['ra'] else 0
    dang = k['vao'] and not k['ra'] and d == luc.date().isoformat()
    het = _phut_ngay(d, luc.isoformat()) if dang else 0
    if k['ra']:
        het = N.phut(k['ra']) + (1440 if k['vao'] and k['ra'] < k['vao'] else 0)
    if dang:
        vao = N.phut(k['vao'])
        lam = het - vao - k.get('dung', 0)
        if ca and ca.get('nghi_tu'):
            lam -= max(0, min(het, N.phut(ca['nghi_den'])) - max(vao, N.phut(ca['nghi_tu'])))
    doan = [[max(_phut_ngay(d, x['tu']), N.phut(k['vao'])), min(_phut_ngay(d, x['den']) if x['den'] else het, het)] for x in dung] if k['vao'] and het else []
    r.update(ca=ca, dung=[x for x in doan if x[1] > x[0]], lam=max(0, lam))


def _truc(ds, luc_nay):
    """Giờ đầu, giờ cuối của dải thời gian, chung cho mọi trang của bảng."""
    p = [N.phut(v) for r in ds for v in ((r['ca'] or {}).get('vao'), (r['ca'] or {}).get('ra'), r['kq']['vao'], r['kq']['ra']) if v]
    p += [N.phut(r['kq']['ra']) + 1440 for r in ds if r['kq']['ra'] and r['kq']['ra'] < r['kq']['vao']]
    if luc_nay and any(r['kq']['vao'] and not r['kq']['ra'] for r in ds):
        p.append(luc_nay)
    a, b = (min(p) // 60, -(-max(p) // 60)) if p else (8, 18)
    return [a, max(b, a + 6)]


def _yen(ds, d, nay, le):
    """Vì sao ngày này không có gì để vẽ: 'le', 'nghi', 'sau' (chưa tới), 'chua' (chưa ai bắt đầu), 'khong' (đã qua mà không ai chấm). '' nếu có người đi làm."""
    if not ds or any(r['kq']['vao'] or r['kq']['ra'] or r['nhom'] == 'dang' for r in ds):
        return ''
    if all(r['kq']['tt'] in ('nghi', 'le') for r in ds):
        return 'le' if le else 'nghi'
    return 'sau' if d > nay else 'khong' if d < nay else 'chua' if any(r['nhom'] == 'chua' for r in ds) else ''


@route('GET', '/tt/api/ns/bang/ngay')
def theo_ngay(x):
    (xem, cac_da), luc = ns_bang_loc.nguoi(x, _xem(x)), N.gio()
    nay = luc.date().isoformat()
    d = N.ngay(x.q.get('ngay') or nay)
    phong, nhom = _loc(x), x.q.get('nhom') or ''
    if nhom and nhom not in NHOM:
        raise Loi('Nhóm lọc chưa đúng')
    lui = lambda i, n: (dt.date.fromisoformat(i) - dt.timedelta(n)).isoformat()
    hai = lambda i: lui(i, dt.date.fromisoformat(i).weekday())
    tu = hai(d)
    bang, le, goc = _khoang(tu, lui(tu, -6), d, xem, phong)
    ds, lc = [{'nv': r['nv'], 'kq': r['ngay'][d]} for r in bang.values() if d in r['ngay']], N.lich_ca()
    ids = [r['nv']['id'] for r in ds]
    dn, dg = {}, {}
    for r in _don_ngay(d, d, ids, ('cho', 'duyet')):
        dn.setdefault(r['nv_id'], []).append(_don_gon(r))
    for r in N.db().execute('SELECT nv_id,tu,den FROM tam_dung WHERE ngay=? ORDER BY tu', (d,)):
        dg.setdefault(r['nv_id'], []).append(r)
    for r in ds:
        i = r['nv']['id']
        ca = N.lich_ngay(N.ca_cua(goc[i], lc), d) if i in goc and d not in le else None
        r.update(nhom=_nhom(r['nv'], r['kq']), don=dn.get(i, []), ca_vao=ca['vao'] if ca else '')
        _them_gio(r, d, ca, dg.get(i, []), luc)
    dem = {n: sum(r['nhom'] == n for r in ds) for n in NHOM} | {'tre': sum(r['kq']['muon'] > 0 for r in ds)}
    # Ngày đã qua: nhóm có đi làm gồm cả người thiếu giờ ra, người vắng nửa ngày
    trong_nhom = lambda r, n: r['nhom'] == n or n == 'tre' and r['kq']['muon'] > 0 or n == 'dang' and d < nay and bool(r['kq']['vao'])
    yen = _yen(ds, d, nay, le.get(d, ''))
    if yen:
        nhom = ''
    ds.sort(key=lambda r: (_hang(r), -r['kq']['muon'], r['nv']['phong'], r['nv']['ma']))
    loc = [r for r in ds if not nhom or trong_nhom(r, nhom)]
    lam = [r for r in ds if r['nhom'] == 'dang']
    so = {'can': sum(r['nhom'] not in ('khong', 'mien') for r in ds), 'mien': sum(r['nhom'] == 'mien' for r in ds), 've': sum(bool(r['kq']['ra']) for r in lam), 'dung': sum(bool(r['kq'].get('dang_dung')) for r in lam),
          'cho': sum(any(i['trang_thai'] == 'cho' for i in r['don']) for r in ds)}
    so['lam'] = len(lam) - so['ve'] - so['dung']
    kq = {'ngay': d, 'nay': nay, 'gio': luc.strftime('%H:%M'), 'le': le.get(d, ''), 'chot': N.da_chot(d), 'dem': dem, 'so': so, 'ai': {n: [r['nv']['ten'] for r in ds if trong_nhom(r, n)][:3] for n in NHOM}, 'yen': yen,
          'truc': _truc(ds, luc.hour * 60 + luc.minute if d == nay else 0), 'som_nhat': min((r['ca_vao'] for r in ds if r['nhom'] == 'chua' and r['ca_vao']), default=''), 'tuan': [_dem_ngay(bang, i, le) for i in N.cac_ngay(tu, lui(tu, -6))], 'gan': None, 'tuan_xem': [], 'moi_nguoi': len(ds), 'kiem': sum(_kiem(r, phong) for r in ds), 'tong': len(loc)}
    if yen:  # không có gì để vẽ: đưa ngày làm gần nhất và cả tuần của ngày đó
        dau = min(lui(d, 1), nay)
        cu, le2, _ = _khoang(lui(dau, 20), dau, dau, xem, phong)
        gan = next((i for i in reversed(N.cac_ngay(lui(dau, 20), dau)) if any(r['ngay'].get(i, {}).get('vao') for r in cu.values())), '')
        if gan:
            kq['gan'] = _dem_ngay(cu, gan, le2)
        # Ngày đã qua mà không ai chấm thì xem đúng tuần đó để còn sửa giờ; còn lại xem tuần của ngày làm gần nhất
        xem_tuan = d if yen == 'khong' else gan
        if xem_tuan:
            tu2 = hai(xem_tuan)
            if tu2 != tu:
                bang, _, _ = _khoang(tu2, lui(tu2, -6), xem_tuan, xem, phong)
            kq['tuan_xem'] = N.cac_ngay(tu2, lui(tu2, -6))
            for r in loc:
                ng = bang.get(r['nv']['id'], {'ngay': {}})['ngay']
                r['tuan'], r['gop'] = {i: _o_gon(k) for i, k in ng.items()}, N.tong(ng)
    return {**kq, 'du_an': cac_da, 'ds': _trang(x, loc)}


# ---------- Cả tháng ----------
def _tung_ngay(ds, nay):
    """Mỗi người có ca mỗi ngày đếm đúng một lần: đúng giờ, trễ hoặc về sớm (chữ T trên lưới), thiếu giờ, vắng, nghỉ có đơn. ds chỉ gồm người có phòng chính đang xem."""
    kq = {}
    for r in ds:
        for d, k in r['ngay'].items():
            g = _nhom(r['nv'], k) if d <= nay else 'khong'
            if g in ('khong', 'mien', 'chua'):
                continue
            o = kq.setdefault(d, {'ngay': d, 'dung': 0, 'tre': 0, 'thieu': 0, 'vang': 0, 'nghi': 0})
            o['tre' if g == 'dang' and (k['muon'] > 0 or k['som'] > 0) else 'dung' if g == 'dang' else g] += 1
    return [kq[d] for d in sorted(kq)]


@route('GET', '/tt/api/ns/bang/thang')
def theo_thang(x):
    """nv=<id>: chỉ một người, kèm phép còn (để vẽ lịch của người đó). nhom: chỉ người có trễ, vắng, thiếu giờ, nghỉ hoặc đang thiếu công trong tháng. tim, du_an, xep: xem ns_bang_loc.py."""
    (xem, cac_da), nay = ns_bang_loc.nguoi(x, _xem(x)), N.nay()
    t = N.thang(x.q.get('thang') or nay[:7])
    nv = N.nhan_vien(x.q['nv'], xem)['id'] if x.q.get('nv') else 0
    phong = _loc(x)
    ds, le, c = bang_thang(t, xem, phong, nv, phep=bool(nv))
    chinh = [r for r in ds if not _kiem(r, phong)]  # thẻ, biểu đồ, nhóm lọc chỉ tính người có phòng chính ở đây: khớp nhau, cộng các phòng lại đúng bằng cả công ty
    nhom = x.q.get('nhom') or ''
    if nhom and nhom != 'hut' and nhom not in NHOM_THANG:
        raise Loi('Nhóm lọc chưa đúng')
    # Công chuẩn tới hết hôm qua: giữa tháng nhìn vào biết ai đang hụt
    tu, qua = N.dau_cuoi(t)[0], (dt.date.fromisoformat(nay) - dt.timedelta(1)).isoformat()
    goc = {n['id']: n for n in _nhan_vien(tu, nay)} if t == nay[:7] and not c else {}
    ca = N.lich_ca() if goc else {}
    for r in ds:
        r['chuan_nay'] = N.chuan(goc[r['nv']['id']], tu, qua, ca) if r['nv']['id'] in goc and qua >= tu else 0 if goc else r['chuan']
        # Hai vế cùng tính tới hết hôm qua: công hôm nay, phép và ngày lễ sắp tới không bù cho ngày đã thiếu
        r['hut'] = max(0, round(r['chuan_nay'] - sum(k['luong'] for d, k in r['ngay'].items() if d < nay), 2)) if t <= nay[:7] else 0
        r['can_xem'] = sum(_can_xem(k, d, nay) for d, k in r['ngay'].items())
    for r in ds if nv else ():
        # Tháng đã chốt giữ số phép lúc chốt; kèm số của năm nay để khớp Hồ sơ, Đơn từ
        r['phep_nam'], r['phep_nay'] = int(t[:4]), {'nam': int(nay[:4]), **N.phep(N.nhan_vien(nv), int(nay[:4]))} if c else None
    dang_hut = [r for r in chinh if r['hut'] >= ns_bang_loc.HUT and t <= nay[:7]]
    gop = {'nguoi': len(chinh), 'kiem': len(ds) - len(chinh), 'luong': sum(r['tong']['luong'] for r in chinh), 'chuan': sum(r['chuan'] for r in chinh)} | {n: {'so': sum(f(r['tong']) for r in chinh), 'nguoi': sum(f(r['tong']) > 0 for r in chinh)} for n, f in NHOM_THANG.items()}
    gop['hut'] = {'so': sum(r['hut'] for r in dang_hut), 'nguoi': len(dang_hut)}
    hinh = {} if nv else {'tung_ngay': _tung_ngay(chinh, nay), 'hay_tre': [{'nv': r['nv'], 'lan': r['tong']['lan_muon'], 'phut': r['tong']['muon']} for r in sorted(chinh, key=lambda r: (-r['tong']['lan_muon'], -r['tong']['muon'])) if r['tong']['lan_muon']][:6]}
    ds = dang_hut if nhom == 'hut' else [r for r in chinh if NHOM_THANG[nhom](r['tong']) > 0] if nhom else ds
    ds = ns_bang_loc.xep(ds, x.q.get('xep') or '')
    tong, ds = len(ds), _trang(x, ds)
    from .ns_loi_ngay import ngay_lo  # hai tệp gọi lẫn nhau
    lo = ngay_lo([r['nv']['id'] for r in ds], *N.dau_cuoi(t))
    for r in ds:
        r['ngay'] = {d: _o_gon(k) | ({'dd_lo': 1} if (r['nv']['id'], d) in lo else {}) for d, k in r['ngay'].items()}
        if not nv:
            r['phep'] = None
    truoc = (dt.date.fromisoformat(nay[:7] + '-01') - dt.timedelta(1)).isoformat()[:7]
    hr = N.la_hr(x.user)
    return {**hinh, 'thang': t, 'nay': nay, 'cac_ngay': N.cac_ngay(*N.dau_cuoi(t)), 'le': le, 'ds': ds, 'tong': tong, 'gop': gop, 'du_an': cac_da,
            'chot': c and {'luc': c['luc'], 'boi': _ten_tk().get(c['boi'], ''), 'ly_do': c['du_lieu'].get('ly_do', ''), 'con': len(c['du_lieu'].get('canh_bao', []))},
            'duoc': {'chot': hr and not c and t < nay[:7], 'mo': bool(c) and x.la('chu'), 'excel': hr or x.la('lanh_dao', 'ke_toan')},
            'nhac_chot': truoc if hr and t == nay[:7] and not N.da_chot(truoc) and _nhan_vien(*N.dau_cuoi(truoc)) else ''}


# ---------- Một ô: xem và sửa ----------
def _moc(nv, d):
    """Dấu của giờ đang hiện: người khác vừa sửa thì khác đi."""
    return N.db().execute('SELECT COALESCE(MAX(id),0) FROM cham WHERE nv_id=? AND ngay=?', (nv, d)).fetchone()[0]


def _ket_qua(n, d):
    c = _chot(d[:7])
    r = (c['du_lieu']['nv'].get(str(n['id'])) or {'ngay': {}})['ngay'] if c else N.tinh([n], d, d)[n['id']]
    return r.get(d), c


@route('GET', '/tt/api/ns/bang/o')
def mot_o(x):
    n, d = N.nhan_vien(x.q.get('nv'), _xem(x)), N.ngay(x.q.get('ngay'))
    kq, c = _ket_qua(n, d)
    if not kq:
        raise Loi('Ngày này người đó chưa vào làm hoặc đã nghỉ việc', 404)
    ten = _ten_tk()
    cham = [{**{k: r[k] for k in ('id', 'luc', 'loai', 'nguon', 'vp', 'may', 'ly_do', 'bo', 'tao')}, 'boi': ten.get(r['boi'], '')}
            for r in N.db().execute('SELECT * FROM cham WHERE nv_id=? AND ngay=? ORDER BY tao,id', (n['id'], d))]
    don = [_don_gon(r) | {'duyet_boi': ten.get(r['duyet_boi'], ''), 'tra_loi': r['tra_loi']} for r in _don_ngay(d, d, [n['id']], ('cho', 'duyet', 'tu_choi'))]
    duoc = N.duoc_duyet(x.user, n['id'])
    minh = N.cua(x.user)
    vi_sao = ('Tháng này đã chốt công' if c else 'Chưa tới ngày này' if d > N.nay() else '' if duoc
              else 'Bạn không tự sửa công của mình được. Hãy gửi đơn Bổ sung giờ công' if minh and minh['id'] == n['id'] else 'Bạn chỉ xem được, quản lý trực tiếp hoặc nhân sự sửa')
    lich = N.lich_ngay(N.ca_cua(n), d)
    return {'nv': N.gon([n])[0], 'ngay': d, 'kq': kq, 'ca': {k: lich[k] for k in ('vao', 'ra')} if lich else None, 'cham': cham, 'dung': rows(N.db().execute('SELECT tu,den FROM tam_dung WHERE nv_id=? AND ngay=? ORDER BY tu', (n['id'], d))), 'don': don, 'sua': not vi_sao, 'vi_sao': vi_sao, 'duyet': duoc, 'moc': _moc(n['id'], d)}


@route('POST', '/tt/api/ns/bang/sua')
def sua(x):
    b, minh = x.body, N.cua(x.user)
    nv = nen.so_nguyen(b.get('nv'), 'Nhân viên')
    if minh and minh['id'] == nv and not N.duoc_duyet(x.user, nv):
        raise Loi('Bạn không tự sửa công của mình được. Hãy gửi đơn Bổ sung giờ công', 403)
    n = N.nhan_vien(nv, _xem(x))
    if not N.duoc_duyet(x.user, nv):
        raise Loi('Bạn chỉ xem được công của người này', 403)
    d = N.ngay(b.get('ngay'))
    vao, ra, ly_do = N.hh(b.get('vao'), 'Giờ vào', True), N.hh(b.get('ra'), 'Giờ ra', True), nen.chuoi(b.get('ly_do'), 300)
    bo = b.get('bo_gio', False)  # bỏ mọi giờ của ngày này: bấm Bắt đầu nhầm
    if not isinstance(bo, bool) or bo and (vao or ra):
        raise Loi('Chọn một việc: sửa giờ, hoặc bỏ giờ của ngày này')
    if d > N.nay():
        raise Loi('Chưa tới ngày này nên chưa sửa công được')
    if not N.dang_lam(n, d):
        raise Loi('Ngày này người đó chưa vào làm hoặc đã nghỉ việc')
    if len(ly_do) < 3:
        raise Loi('Ghi lý do sửa công, ví dụ: quên bấm kết thúc')
    with N.ghi() as g:
        N.chan_chot(d)
        if b.get('moc') is not None and b['moc'] != _moc(nv, d):
            raise Loi('Giờ của ngày này vừa được cập nhật. Đóng ô này, mở lại rồi sửa', 409)
        cu = N.tinh([n], d, d)[nv][d]
        if bo:
            N.bo_gio(g, nv, d, x.user['id'], ly_do)
        else:
            # Ô không đổi thì giữ dòng gốc người đó đã bấm
            vao, ra = '' if vao == cu['vao'] else vao, '' if ra == cu['ra'] else ra
            if not vao and not ra:
                raise Loi('Giờ chưa đổi. Nhập giờ vào hoặc giờ ra cần sửa. Bấm nhầm thì chọn Bỏ giờ của ngày này')
            N.dat_gio(g, nv, d, vao, ra, 'tay', x.user['id'], ly_do)
        kq = N.tinh([n], d, d)[nv][d]
    N.doi_cong()
    doi = ', '.join(f'{"bỏ " if bo else ""}{ten} {cu[k] or "trống"}' + ('' if bo else f' thành {kq[k]}') for ten, k in (('giờ vào', 'vao'), ('giờ ra', 'ra')) if cu[k] != kq[k])
    nen.nhat_ky(x.user['id'], 'Sửa công', f'{n["ten"]} ngày {_ngay_vn(d)}: {doi}. Lý do: {ly_do}')
    return {'kq': kq}


# ---------- Chốt công ----------
def _viec_con(t, ds):
    """Việc nên xử lý trước khi chốt: đơn chờ duyệt, ngày thiếu giờ. Vắng không đơn chỉ đếm để người chốt nhìn lại."""
    tu, den = N.dau_cuoi(t)
    ten = {r['nv']['id']: r['nv']['ten'] for r in ds}
    don = [{'loai': 'don', 'id': r['id'], 'nv': r['nv_id'], 'ten': ten[r['nv_id']], 'ngay': max(r['tu'], tu), 'den': min(r['den'], den), 'don': r['loai']} for r in _don_ngay(tu, den, list(ten), ('cho',))]
    thieu, vang = ([{'loai': loai, 'nv': r['nv']['id'], 'ten': r['nv']['ten'], 'ngay': d, 'vao': k['vao'], 'ra': k['ra']} for r in ds for d, k in r['ngay'].items() if k[loai]] for loai in ('thieu', 'vang'))
    return don, thieu, vang


def _duoc_chot(x, t):
    N.can_hr(x)
    if t >= N.nay()[:7]:
        raise Loi('Hết tháng mới chốt công được')
    if N.da_chot(t):
        raise Loi(f'Công tháng {_thang_vn(t)} đã chốt rồi', 409)


@route('GET', '/tt/api/ns/bang/truoc-chot')
def truoc_chot(x):
    """Xem trước khi bấm chốt: bao nhiêu người, bao nhiêu công, còn vướng gì."""
    t = N.thang(x.q.get('thang'))
    _duoc_chot(x, t)
    ds, _, _ = bang_thang(t, phep=False)
    don, thieu, vang = _viec_con(t, ds)
    return {'thang': t, 'nguoi': len(ds), 'luong': sum(r['tong']['luong'] for r in ds), 'so': {'don': len(don), 'thieu': len(thieu), 'vang': len(vang)}, 'don': don[:SO_LOI], 'thieu': thieu[:SO_LOI], 'vang': vang[:SO_LOI]}


@route('POST', '/tt/api/ns/bang/chot')
def chot(x):
    """Còn vướng thì trả {ok: false, don, thieu} và chưa chốt gì."""
    t, van, ly_do = N.thang(x.body.get('thang')), x.body.get('van_chot') is True, nen.chuoi(x.body.get('ly_do'), 300)
    N.can_hr(x)
    with N.ghi() as d:
        _duoc_chot(x, t)
        ds, le, _ = bang_thang(t)
        if not ds:
            raise Loi('Tháng này chưa có ai trong bảng công')
        don, thieu, _ = _viec_con(t, ds)
        con = don + thieu
        if con and not van:
            return {'ok': False, 'so': {'don': len(don), 'thieu': len(thieu)}, 'don': don[:SO_LOI], 'thieu': thieu[:SO_LOI]}
        if con and len(ly_do) < 3:
            raise Loi('Ghi lý do vì sao vẫn chốt khi còn việc chưa xử lý')
        ca, ho_so = N.lich_ca(), {n['id']: n for n in rows(d.execute('SELECT * FROM nhan_vien'))}
        cua = {r['nv']['id']: N.ca_cua(ho_so[r['nv']['id']], ca) for r in ds}
        lich = {str(i): lich_thang(c, *N.dau_cuoi(t)) | {'ca': c['lich']} for i, c in cua.items()}  # giữ lịch lúc chốt: sửa ca về sau không đổi lương của tháng này
        du_lieu = {'thang': t, 'nv': {str(r['nv']['id']): r for r in ds}, 'lich': lich, 'le': le, 'canh_bao': con, 'ly_do': ly_do if con else ''}
        d.execute('INSERT INTO chot VALUES(?,?,?,?)', (t, N.gio().isoformat(), x.user['id'], json.dumps(du_lieu, ensure_ascii=False, separators=(',', ':'))))
    nen.nhat_ky(x.user['id'], 'Chốt công', f'Tháng {_thang_vn(t)}, {len(ds)} người' + (f'. Vẫn chốt khi còn {len(don)} đơn chờ, {len(thieu)} ngày thiếu giờ. Lý do: {ly_do}' if con else ''))
    return {'ok': True, 'nguoi': len(ds)}


@route('POST', '/tt/api/ns/bang/mo-chot', vai=('chu',))
def mo_chot(x):
    t, ly_do = N.thang(x.body.get('thang')), nen.chuoi(x.body.get('ly_do'), 300)
    if len(ly_do) < 3:
        raise Loi('Ghi lý do mở chốt')
    with N.ghi() as d:
        r = one(d.execute('SELECT * FROM chot WHERE thang=?', (t,)))
        if not r:
            raise Loi(f'Công tháng {_thang_vn(t)} chưa chốt', 409)
        if d.execute('SELECT 1 FROM luong_chot WHERE thang=?', (t,)).fetchone():
            raise Loi(f'Lương tháng {_thang_vn(t)} đã duyệt. Mở lại lương trước rồi mới mở chốt công')
        d.execute('DELETE FROM luong_trinh WHERE thang=?', (t,))
        nen.chen(d, 'chot_cu', r | {'mo_luc': N.gio().isoformat(), 'mo_boi': x.user['id'], 'ly_do': ly_do})
        d.execute('DELETE FROM chot WHERE thang=?', (t,))
        lai = DT.tinh_lai_ca(d, {r[0] for r in d.execute('SELECT DISTINCT nv_id FROM don WHERE tu<=? AND den>=?', N.dau_cuoi(t)[::-1])})  # ca có thể đã đổi trong lúc tháng này còn khóa
    N.quen_chot(t)
    doi = DT.bao_tinh_lai(x, lai)
    nen.nhat_ky(x.user['id'], 'Mở chốt công', f'Tháng {_thang_vn(t)}. Lý do: {ly_do}' + (f'. {doi[0].upper()}{doi[1:]}' if doi else ''))


# ---------- Excel ----------
def ghi_tai(x, viec, t, phong, nguoi, tam):
    """Một dòng nhật ký cho mỗi lần tải bảng công, bảng lương. Không ghi tên nhân viên, chữ đang tìm, số tiền."""
    p = one(N.db().execute('SELECT ten FROM phong WHERE id=?', (phong,))) if phong else None
    nen.nhat_ky(x.user['id'], viec, f"Tháng {_thang_vn(t)}{tam}, {'phòng ' + p['ten'] if p else 'tất cả phòng'}, {nguoi} người")


@route('GET', '/tt/api/ns/bang/excel', vai=('nhan_su', 'lanh_dao', 'ke_toan'))
def excel(x):
    t = N.thang(x.q.get('thang') or N.nay()[:7])
    xem, _ = ns_bang_loc.nguoi(x, None)  # tải đúng những người đang hiện trên màn
    ds, _, c = bang_thang(t, xem, _loc(x), phep=False)
    ngay = N.cac_ngay(*N.dau_cuoi(t))
    so = lambda v: round(v, 2)
    cot = [('Mã', 9), ('Họ tên', 24), ('Phòng', 13), ('Công chuẩn trong thời gian làm việc', 34), ('Công làm', 10), ('Nghỉ phép', 10), ('Ngày lễ', 9), ('Công hưởng lương', 17), ('Nghỉ chế độ', 12), ('Nghỉ không lương', 17), ('Vắng không đơn', 15), ('Ngày thiếu giờ', 14),
           ('Số lần trễ', 11), ('Phút trễ', 9), ('Số lần về sớm', 14), ('Phút về sớm', 12), ('Làm thêm (phút)', 16)] + [(f'{i[8:]} {THU[dt.date.fromisoformat(i).weekday()]}', 7) for i in ngay] + [('Kiêm nhiệm', 30)]
    dong = [[c_[0] for c_ in cot]]
    for r in ds:
        g = r['tong']
        dong.append([r['nv']['ma'], r['nv']['ten'], r['nv']['phong'], so(r['chuan']), *(so(g[k]) for k in ('cong', 'phep', 'le', 'luong', 'che_do', 'khong_luong', 'vang', 'thieu', 'lan_muon', 'muon', 'lan_som', 'som', 'them')),
                     *(r['ngay'].get(i, {}).get('hieu', '') for i in ngay), N.chu_kiem(r['nv'])])
    tep = N.xlsx(f'Bảng công {t[5:]}-{t[:4]}' + ('' if c else ' (chưa chốt)'), dong, [w for _, w in cot])
    ghi_tai(x, 'Tải bảng công', t, _loc(x), len(ds), '' if c else ' (chưa chốt)')
    return tep
