"""Tổng quan 360: gom một lượt số kinh doanh từng dự án (/noi-bo/toan-canh), con người, lương, sức khỏe hệ thống, dự báo tháng, và những điều máy tự soi ra.
Nguyên tắc: chưa có nguồn thì None, không trả 0. Dự án hỏng thì ghi lý do ở 'loi', các phần khác vẫn trả. Mục tiêu, mức hoa hồng do Chủ hệ thống đặt, không tự đoán."""
import datetime as dt
import json
import logging
import threading
import time
import unicodedata

from . import du_an, goi_thue, gom, ns_luong, nen, phan_luong, so_loi, su_dung, suc_khoe
from . import ns_nen as N
from .gom import _cong
from .nen import Loi, bay_gio, ghi, hom_nay, lui_ngay, nhat_ky, route, rows, tu_gio

CHO, NHO, TOI_DA = 6, 60, 40  # giây chờ mỗi dự án; giây nhớ kết quả; số khóa nhớ tối đa
CU, NHIP = 900, 300  # giây: số cũ tới mức này vẫn đưa ra ngay rồi tính lại ở nền; nhịp tính sẵn số hôm nay để ai mở cũng có liền
SO = ('tien', 'don', 'tien_truoc', 'lai', 'khach', 'lien_he', 'viec_nay', 'qua_han', 'sap', 'xong')
TRUONG = ('nay', 'truoc', 'chua_gan', 'khach', 'ton', 'pos', 'mau', 'nguon')
DAT0 = {'muc_tieu': None, 'hoa_hong': None, 'tru_ads': False}
MAU = 20  # dưới số này không nói gì về tỷ lệ
_kho, _khoa = {}, threading.Lock()  # (mã, từ, đến): (lúc lấy, số)
_dang = set()  # khóa đang tính lại ở nền
_ht, _ht_khoa = (0, None), threading.Lock()
_luong_nho = [None, None]  # tính cả bảng lương chỉ để lấy một dòng tổng: chiếm 9 phần 10 thời gian của màn, nên nhớ tới khi Nhân sự có gì đổi hoặc sang phút khác


# ---------- Lấy số từ các dự án ----------
def nguon_gon(d):
    """{ten, luc, chu} của dòng nguồn số, bỏ phần chờ xác nhận vì đó là số cả đội. None nếu dự án không khai."""
    n = d.get('nguon') if isinstance(d, dict) else None
    return n and {k: n[k] for k in ('ten', 'luc', 'chu') if k in n}


def _hoi(ma, tu, den, dang=None):
    """Số của một dự án, nhớ 60 giây. Đưa danh sách `dang` vào là chịu nhận số cũ: trả ngay, ghi mã vào đó rồi tính lại ở nền; quá cũ mới bắt chờ.
    Kết quả dùng chung giữa các yêu cầu: chỉ đọc, không sửa."""
    k = (ma, tu, den)
    with _khoa:
        tuoi = time.monotonic() - _kho[k][0] if k in _kho else CU
        if tuoi < NHO:
            return _kho[k][1]
        if dang is not None and tuoi < CU:
            dang.append(ma)
            if k not in _dang:
                _dang.add(k)
                threading.Thread(target=_lai, args=(k,), daemon=True).start()
            return _kho[k][1]
    return phan_luong.gop(('toan-canh', *k), lambda: _lay(*k))


def _lai(k):
    try:
        phan_luong.gop(('toan-canh', *k), lambda: _lay(*k))
    except Loi:  # dự án đang mở lại hay báo lỗi: bỏ số cũ để lượt sau thấy đúng tình trạng
        with _khoa:
            _kho.pop(k, None)
    except Exception:  # noqa: BLE001 - lượt sau thử lại
        logging.exception('Tổng quan 360, tính lại số %s', k[0])
    finally:
        with _khoa:
            _dang.discard(k)


def _lay(ma, tu, den):
    k = (ma, tu, den)
    ttu, tden = gom.ky_truoc(tu, den)
    try:
        kq = du_an.goi(ma, 'GET', f'/noi-bo/toan-canh?tu={tu}&den={den}&ttu={ttu}&tden={tden}', cho=CHO)
    except Loi as e:
        raise Loi('Dự án đang chạy bản cũ, chưa có số cho màn này. Mở lại dự án để dùng bản mới', 404) if e.code == 404 else e
    if not isinstance(kq, dict) or not isinstance(kq.get('nay'), dict) or not isinstance(kq.get('nguoi'), list):
        raise Loi('Dự án trả số chưa đúng dạng', 502)
    with _khoa:
        _kho.pop(k, None)
        while len(_kho) >= TOI_DA:
            _kho.pop(min(_kho, key=lambda i: _kho[i][0]))
        _kho[k] = (time.monotonic(), kq)
    return kq


def _vong():
    """Tính sẵn số hôm nay (màn Tổng quan mở ra là hôm nay) để người mở không phải chờ dự án tính."""
    while True:
        nen.nghi(NHIP)
        try:
            cac_ma = [r['ma'] for r in rows(nen.db().execute('SELECT ma FROM du_an WHERE bat=1'))]
        except Exception:  # noqa: BLE001 - hỏng một lượt thì lượt sau làm tiếp
            logging.exception('Vòng tính sẵn Tổng quan')
            continue
        for ma in cac_ma:  # bắt lỗi từng dự án: một dự án hỏng không kéo các dự án sau
            try:
                if du_an.dang_chay(ma):
                    _hoi(ma, hom_nay(), hom_nay())
            except Loi:
                pass
            except Exception:  # noqa: BLE001
                logging.exception('Tính sẵn Tổng quan, dự án %s', ma)


def chay():
    threading.Thread(target=_vong, daemon=True, name='toan-canh').start()


def _hoi_het(cac_ma, tu, den, dang=None):
    """{mã: số hoặc câu báo lỗi (chữ)}, hỏi cùng lúc nên lâu bằng dự án chậm nhất. dang: xem _hoi."""
    return phan_luong.hoi(cac_ma, lambda ma: _hoi(ma, tu, den, dang), CHO, 'Tổng quan 360')


# ---------- Mục tiêu, hoa hồng ----------
def _dat():
    r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='toan_canh'").fetchone()
    return json.loads(r[0]) if r else {}


def hoa_hong(ky, dat):
    """(hoa hồng nhận về, cách tính). Dự án nộp sẵn thì dùng; không thì tiền đã giao × % đã đặt, trừ chi quảng cáo nếu chọn. Thiếu nguồn nào thì None, không đoán."""
    if not ky:
        return None, ''
    if ky.get('hoa_hong') is not None:
        return ky['hoa_hong'], 'rieng'
    if dat['hoa_hong'] is None:
        return None, ''
    ads = (ky.get('ads') or {}).get('chi')
    if ky.get('da_giao') is None or dat['tru_ads'] and ads is None:
        return None, 'dat'
    return round(ky['da_giao'] * dat['hoa_hong'] / 100 - (ads if dat['tru_ads'] else 0)), 'dat'


@route('POST', '/tt/api/toan-canh/dat', vai=('chu',))
def dat_muc(x):
    b, d = x.body, du_an.theo_ma(x.body.get('ma'))
    if 'muc_tieu' in b and b['muc_tieu'] is not None and (type(b['muc_tieu']) is not int or not 0 < b['muc_tieu'] <= 10**12):
        raise Loi('Mục tiêu tháng phải là số tiền lớn hơn 0. Bỏ trống nếu chưa đặt')
    if 'hoa_hong' in b and b['hoa_hong'] is not None and (type(b['hoa_hong']) not in (int, float) or not 0 <= b['hoa_hong'] <= 100):
        raise Loi('Mức hoa hồng phải từ 0 đến 100%')
    if type(b.get('tru_ads', False)) is not bool:
        raise Loi('Lựa chọn trừ quảng cáo chưa đúng')
    with ghi() as c:
        het = _dat()
        cu = DAT0 | het.get(d['ma'], {})
        moi = cu | {k: b[k] for k in DAT0 if k in b}
        if moi != cu:
            c.execute("INSERT OR REPLACE INTO rieng VALUES('toan_canh',?)", (json.dumps(het | {d['ma']: moi}, ensure_ascii=False),))
            nhat_ky(x.user['id'], 'Đặt mục tiêu, hoa hồng', f"Mục tiêu tháng: {tien(moi['muc_tieu']) if moi['muc_tieu'] else 'chưa đặt'}. Hoa hồng: "
                    + ('chưa đặt' if moi['hoa_hong'] is None else f"{_so(moi['hoa_hong'], 2)}% tiền đã giao" + (', trừ chi quảng cáo' if moi['tru_ads'] else '')), d['ma'])
    return {'dat': moi}


# ---------- Dự báo tháng ----------
def _ngay_giua(a, b):
    return [_cong(a, i) for i in range((dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1)]


def du_bao(so, nay, dau):
    """Doanh số cả tháng nếu giữ nhịp hiện tại. so {ngày: tiền}, dau ngày đầu tiên dự án có doanh số.
    Nhịp = trung bình các ngày đã xong của tháng (mùng 1 thì 28 ngày trước). Đủ 4 tuần dữ liệu thì ngày còn lại nhân theo thứ trong tuần."""
    qua, mung1, xa = _cong(nay, -1), nay[:8] + '01', _cong(nay, -28)
    if not dau or dau > qua:
        return None

    def thu(d):
        return dt.date.fromisoformat(d).weekday()
    gan = _ngay_giua(max(dau, xa), qua)
    tong28, he = sum(so.get(d, 0) for d in gan), [1] * 7
    if dau <= xa and tong28 > 0:
        he = [sum(so.get(d, 0) for d in gan if thu(d) == t) * 7 / tong28 for t in range(7)]
    da = _ngay_giua(max(mung1, dau), qua)
    goc = da if sum(he[thu(d)] for d in da) else gan
    nhip = sum(so.get(d, 0) for d in goc) / (sum(he[thu(d)] for d in goc) or 1)
    con = _ngay_giua(nay, N.dau_cuoi(nay[:7])[1])
    # Hôm nay đã bán vượt nhịp thì lấy số thật
    return round(sum(so.get(d, 0) for d in da) + max(so.get(nay, 0), nhip * he[thu(nay)]) + sum(nhip * he[thu(d)] for d in con[1:]))


def _thang(x, ds, dat):
    nay = hom_nay()
    mung1, theo, thieu, chua_du, chua_bao, da_tat = nay[:8] + '01', [], False, [], [], []
    for d in ds:
        if 'doanh_so' not in d['ky'] and d['luc']:  # dự án không nộp doanh số. Chưa gom được lần nào thì chưa biết, phải tính là thiếu
            continue
        did = d['id']
        so = {r[0]: r[1] for r in x.db.execute("SELECT ngay,gia_tri FROM so_ngay WHERE du_an_id=? AND khoa='doanh_so' AND ngay BETWEEN ? AND ?", (did, min(mung1, _cong(nay, -28)), nay))}
        dau = x.db.execute("SELECT MIN(ngay) FROM so_ngay WHERE du_an_id=? AND khoa='doanh_so'", (did,)).fetchone()[0]
        mt = dat(d['ma'])['muc_tieu']
        du, tat, ten = gom.du_toi(d['luc'], nay), d.get('tat', False), d.get('ten') or d['ma']
        t = {'ma': d['ma'], 'da': round(sum(v for n, v in so.items() if n >= mung1)) if gom.co_phan(d['luc'], mung1) else None, 'du_bao': du_bao(so, nay, dau) if du and not tat else None, 'muc_tieu': mt, 'tat': tat}
        theo.append(t)
        if tat:  # dự án đã tắt không bán tiếp: không vào dự báo, mục tiêu, và không làm dự án khác mất dự báo
            da_tat.append(ten)
            continue
        thieu |= mt is None
        if not du:
            chua_du.append(ten)
        if t['du_bao'] is None:
            chua_bao.append((ten, du and not t['da'] and not mt))
    # Dự báo, mục tiêu chỉ gồm dự án đang bật. Còn dự án chưa dự báo được thì tổng dự báo để trống, không cộng phần còn lại thành số nhỏ hơn số đã bán.
    # Dự án chưa bán đồng nào: có mục tiêu thì mục tiêu đó vẫn nằm trong tổng, nên cũng để trống, không thì đem dự báo thiếu một dự án so với mục tiêu đủ dự án. Chưa đặt mục tiêu thì chỉ ghi tên
    db = [t['du_bao'] for t in theo if t['du_bao'] is not None] if all(i[1] for i in chua_bao) else []
    bat, da = [t for t in theo if not t['tat']], lambda ds: sum(v) if (v := [t['da'] for t in ds if t['da'] is not None]) else None
    # da gồm cả phần đã bán của dự án đã tắt; da_bat chỉ dự án đang bật, để so với dự báo và mục tiêu.
    # Tổng mục tiêu chỉ có nghĩa khi dự án nào cũng đã đặt, không thì đem so với tổng dự báo sẽ thành vượt giả
    return {'thang': nay[:7], 'da': da(theo), 'da_bat': da(bat), 'du_bao': sum(db) if db else None, 'muc_tieu': None if thieu or not bat else sum(t['muc_tieu'] for t in bat), 'theo': theo,
            'da_tat': da_tat, 'chua_du': chua_du, 'chua_bao': [i[0] for i in chua_bao]}


# ---------- Con người ----------
def _khoa_ten(s):
    s = unicodedata.normalize('NFD', str(s or '').casefold().replace('đ', 'd'))
    return ' '.join(''.join(c for c in s if not unicodedata.combining(c)).split())


def _dung_crm(thay):
    """(đang online {tk: chỗ đang mở}, {tk: mã màn đang mở}, lần dùng cuối, giây dùng hôm nay). thay: {mã: tên} những dự án người xem được biết."""
    c = su_dung.mo()
    try:
        dang, man = {}, {}
        for r in c.execute('SELECT p.tk_id,m.ma,m.man FROM phien p LEFT JOIN mo m ON m.id=(SELECT MAX(id) FROM mo WHERE phien=p.id) WHERE p.cuoi>=? ORDER BY p.cuoi DESC', (lui_ngay(su_dung.DANG / 1440),)):
            if r['tk_id'] not in dang:
                dang[r['tk_id']] = '' if not r['man'] else f"{su_dung._goi_ten(r['ma'], r['man'])}, {thay[r['ma']]}" if r['ma'] in thay else 'Dự án khác'
                man[r['tk_id']] = r['man'] if r['man'] and r['ma'] in thay else ''
        return dang, man, {r[0]: r[1] for r in c.execute('SELECT tk_id,MAX(cuoi) FROM phien GROUP BY 1')}, {r[0]: r[1] for r in c.execute('SELECT tk_id,SUM(giay) FROM dung WHERE ngay=? GROUP BY 1', (hom_nay(),))}
    finally:
        c.close()


def _cham_cong():
    """(nhân viên đang làm, {nv_id: (công hôm nay hoặc None, đang nghỉ)}, công ty có dùng chấm công không).
    Bảy ngày không ai chấm thì coi như chưa dùng: không báo ai chưa chấm hay vắng."""
    d, nay, luc = N.db(), N.nay(), N.gio()
    nv = [n for n in rows(d.execute('SELECT n.*,p.ten phong FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id ORDER BY n.id')) if N.dang_lam(n, nay)]
    co = bool(d.execute('SELECT 1 FROM cham WHERE bo=0 AND ngay>=? LIMIT 1', (_cong(nay, -7),)).fetchone())
    don, ca, phut, kq, theo = {}, N.lich_ca(), luc.hour * 60 + luc.minute, {}, {n['id']: n for n in nv}
    for r in rows(d.execute("SELECT nv_id,loai,buoi FROM don WHERE trang_thai='duyet' AND tu<=? AND den>=? ORDER BY id", (nay, nay))):
        if N.LOAI_DON[r['loai']].get('nghi'):
            don.setdefault(r['nv_id'], []).append(r)
    for i, ngay in N.tinh(nv, nay, nay).items():
        n, k = theo[i], ngay[nay]
        buoi, nghi, ly_do = N.buoi_cua(N.lich_ngay(N.ca_cua(n, ca), nay)) if k['tt'] not in ('nghi', 'le') else [], k['tt'] in ('nghi', 'le'), ''
        if k['tt'] == 'le':
            ly_do = k['le']
        elif k['tt'] == 'nghi':
            ly_do = 'Ngày nghỉ theo lịch'
        elif don.get(i):
            dang = next((b for b in buoi if phut < b[2]), buoi[-1])[0]  # buổi đang diễn ra, hết giờ thì buổi cuối
            nghi = any(N._trung(o, dang) for o in don[i])
            ly_do = '; '.join(N.LOAI_DON[o['loai']]['ten'] + (', ' + N.BUOI[o['buoi']].lower() if o['buoi'] else '') for o in don[i])
        # Người không phải chấm công thì luật công luôn ghi đủ, không phải bằng chứng đang làm
        bo = not ly_do and not k['vao'] and (not co and k['tt'] in ('chua', 'vang') or not n['cham'])
        lam = bool(k['vao'] and not k['ra'] and not k['dang_dung'])  # kể cả người đi làm ngày nghỉ
        kq[i] = None if bo else {'tt': k['tt'], 'vao': k['vao'], 'ra': k['ra'], 'ly_do': ly_do}, nghi and not lam, lam, bool(co and n['cham'] and k['tt'] in ('chua', 'vang'))
    return nv, kq, co


def _nguoi(x, ds, so, thay):
    """(danh sách người, quan số). Gộp một người ở nhiều dự án theo tài khoản; người dự án chưa nối tài khoản thì gộp theo tên."""
    dang, man, cuoi, giay = _dung_crm(thay)
    vao = su_dung._vao_cuoi(x)
    nv, cong, co = _cham_cong()
    kiem = N.kiem_nhiem()
    theo_tk = {n['tai_khoan_id']: n for n in nv if n['tai_khoan_id']}
    tk = {r['id']: r for r in rows(x.db.execute('SELECT id,ten,anh,gioi,vai_he_thong vai,hoat_dong FROM tai_khoan ORDER BY ten'))}
    noi = {(r[0], r[1]): r[2] for r in x.db.execute('SELECT du_an_id,nguoi_id,tai_khoan_id FROM thanh_vien WHERE nguoi_id IS NOT NULL')}
    kq, le = {}, {}

    def them(khoa, t, n, ten):
        c, nghi, lam, chua = cong[n['id']] if n else (None, False, False, False)
        i = t and t['id']
        tt = 'khoa' if t and not t['hoat_dong'] else 'online' if i in dang else 'nghi' if nghi else 'dang_lam' if lam else 'vang_mat'
        kq[khoa] = {'tk': i, 'ten': ten, 'anh': t['anh'] if t else '', 'gioi': (n and n['gioi']) or (t['gioi'] if t else ''), 'phong': (n and n['phong']) or '',
                    'chuc': (n and n['chuc_danh']) or (nen.VAI[t['vai']] if t and t['vai'] != 'thanh_vien' else ''), 'kiem': kiem.get(n['id'], []) if n else [], 'tt': tt, 'dang_o': dang.get(i, ''), 'o_man': man.get(i, ''),
                    'cuoi': max(cuoi.get(i, ''), vao.get(i) or ''), 'giay': giay.get(i, 0) if i else None, 'cong': c, 'cua': [], 'chua': [], '_dem': bool(t['hoat_dong'] if t else n), '_chua': chua}
        return kq[khoa]
    for t in tk.values():
        if t['hoat_dong']:
            them(t['id'], t, theo_tk.get(t['id']), t['ten'])
    for n in nv:
        if not n['tai_khoan_id']:
            le.setdefault(_khoa_ten(n['ten']), []).append(them(('nv', n['id']), None, n, n['ten']))
    for d in ds:
        if isinstance(so[d['ma']], str):  # dự án chưa trả lời: ghi vào người có hồ sơ ở đó, kẻo màn tưởng họ không bán hàng
            for (did, _), i in noi.items():
                if did == d['id'] and i in kq and d['ma'] not in kq[i]['chua']:
                    kq[i]['chua'].append(d['ma'])
            continue
        for r in so[d['ma']]['nguoi']:
            o = {'ma': d['ma'], 'id': r.get('id')} | {k: r.get(k) for k in SO}
            i = noi.get((d['id'], r.get('id')))
            if i in tk:
                p = kq.get(i) or them(i, tk[i], theo_tk.get(i), tk[i]['ten'])
            else:  # cùng tên trong cùng một dự án là hai người khác nhau
                cung = le.setdefault(_khoa_ten(r.get('ten')), [])
                p = next((p for p in cung if all(c['ma'] != d['ma'] for c in p['cua'])), None)
                if not p:
                    p = them(('da', d['ma'], r.get('id'), len(kq)), None, None, r.get('ten') or 'Chưa rõ tên')
                    cung.append(p)
            p['cua'].append(o)
    ra = list(kq.values())
    for p in ra:
        for k in SO:
            v = [c[k] for c in p['cua'] if c[k] is not None]
            p[k] = sum(v) if v else None
    dem = [p for p in ra if p['_dem']]
    quan_so = {'tong': len(dem), 'online': sum(p['tt'] == 'online' for p in dem), 'dang_lam': sum(p['tt'] in ('online', 'dang_lam') for p in dem), 'nghi': sum(p['tt'] == 'nghi' for p in dem),
               'chua_cham': sum(p['_chua'] for p in dem) if co else None}
    ra.sort(key=lambda p: (-(p['tien'] or 0), -(p['viec_nay'] or 0) - (p['qua_han'] or 0), p['tt'] != 'online', p['ten']))
    return [{k: v for k, v in p.items() if k[0] != '_'} for p in ra], quan_so


def _luong(x, thang):
    """Quỹ lương của tháng, gồm cả bảo hiểm, công đoàn công ty đóng. Tháng đang chạy (dang_chay): công tới hôm nay, cộng ngày lễ và phép đã duyệt của cả tháng. chua_muc, thieu_cong: số người chưa có trong tổng này."""
    if not x.la('chu', *ns_luong.XEM):
        return None
    t = min(thang, N.nay()[:7])
    k = t, nen.noi.dau(N.duong()), N.gio().isoformat()[:16]  # công của người đang làm tăng theo phút
    if _luong_nho[0] != k:
        _luong_nho[:] = k, _tinh_luong(t)
    return _luong_nho[1]


def _tinh_luong(t):
    ds, chot, _ = ns_luong.bang(t)
    s, thieu = ns_luong._tong(ds), [r for r in ds if not r['k'] and not r.get('roi_khoan')]
    ngoai = sum(bool(r.get('thieu_cong')) for r in thieu)
    return {'thang': t, 'tong': s['chi_phi'], 'thuc_linh': s['thuc_linh'], 'chot': bool(chot), 'dang_chay': t == N.nay()[:7], 'chua_muc': len(thieu) - ngoai, 'thieu_cong': ngoai} if s['chi_phi'] else None


# ---------- Sức khỏe hệ thống ----------
def _he_thong(x):
    global _ht
    if goi_thue.LA_KHACH:
        return None
    with _ht_khoa:
        if _ht[0] > time.monotonic():
            return _ht[1]
        c = suc_khoe.mo()
        try:
            suc_khoe.ghi(c)
            may = [{**dict(r), 'them': json.loads(r['them'])} for r in c.execute('SELECT * FROM may WHERE luc>=? ORDER BY luc', (lui_ngay(1)[:16],))]
            kt = suc_khoe.soi(x, c, suc_khoe._toc(c, tu_gio(1)), may)
        finally:
            c.close()
        s = so_loi.mo()
        try:
            mo_ = s.execute("SELECT COUNT(*) FROM su_co WHERE tt IN('moi','tai_phat') AND muc='loi'").fetchone()[0]
        finally:
            s.close()
        viec = sorted(({'ten': k['ten'], 'ct': k['ct'], 'muc': k['muc'], 'man': '#' + (k['man'] or 'suc-khoe')} for k in kt if k['muc'] != 'tot'), key=lambda k: k['muc'] != 'nguy')
        kq = {'muc': viec[0]['muc'] if viec else 'tot', 'tot': len(kt) - len(viec), 'tong': len(kt), 'viec': viec, 'ban': so_loi.BAN, 'loi_mo': mo_}
        _ht = (time.monotonic() + NHO, kq)
        return kq


# ---------- Máy tự soi ----------
def _so(v, le=1):
    s = f'{v:,.{le}f}'
    return (s.rstrip('0').rstrip('.') if '.' in s else s).translate(str.maketrans(',.', '.,'))


def tien(v):
    return f'{_so(v / 1e9, 2)} tỷ' if abs(v) >= 1e9 else f'{_so(v / 1e6)} triệu' if abs(v) >= 1e6 else f'{_so(v, 0)} đồng'


def _cach(luc):
    """Số phút từ mốc này tới giờ, None nếu mốc hỏng."""
    try:
        t = dt.datetime.fromisoformat(str(luc))
    except ValueError:
        return None
    return (dt.datetime.now(t.tzinfo) - t).total_seconds() / 60


def _hong(k):
    """(tỷ lệ hoàn, hủy; số đơn hoàn, hủy; mẫu) của các đơn tạo trong kỳ. KY.don đã trừ đơn hoàn, hủy nên mẫu phải cộng lại."""
    if not k or any(k.get(i) is None for i in ('don', 'hoan', 'huy')):
        return None, 0, 0
    h = k['hoan'] + k['huy']
    return (h * 100 / (k['don'] + h) if h + k['don'] else None), h, k['don'] + h


def canh(kq, sosanh, ngay_qua, man):
    """Danh sách điều nên biết, nặng trước, tối đa 8. sosanh {mã: (tiền, tiền trước, đơn trước, chữ nói đoạn ngày)} chỉ gồm các ngày đã trọn. ngay_qua: số ngày đã xong của tháng.
    man(mã, màn ưu tiên...) trả đường dẫn, '' nếu người xem không vào được. Mẫu dưới 20 đơn thì không nói về tỷ lệ."""
    ra = []

    def them(muc, ma, ten, ct, duong=''):
        ra.append({'muc': muc, 'ma': ma, 'ten': ten, 'ct': ct, 'man': duong})
    h = kq['he_thong']
    nguy = [v for v in h['viec'] if v['muc'] == 'nguy'] if h else []
    if nguy:
        them('nguy', '', f'Hệ thống có {len(nguy)} mục nguy', ', '.join(v['ten'] for v in nguy[:3]) + (f' và {len(nguy) - 3} mục khác' if len(nguy) > 3 else ''), '#suc-khoe')
    thang = {t['ma']: t for t in kq['thang']['theo']}
    for d in kq['du_an']:
        ma, ten, nay = d['ma'], d['ten'], d['nay'] or {}
        if d['loi']:
            them('canh', ma, f'{ten}: đã tắt' if thang.get(ma, {}).get('tat') else f'{ten}: chưa lấy được số', d['loi'], '#du-an' if h else '')
        if d['pos']:
            p = _cach(d['pos'].get('luc')) if d['pos'].get('luc') else None
            if p is not None and p > 60:
                them('nguy' if p > 1440 else 'canh', ma, f'{ten}: mất đồng bộ POS', f"Lần gần nhất {f'{_so(p / 60, 0)} giờ' if p < 2880 else f'{_so(p / 1440, 0)} ngày'} trước. Đơn mới trên POS chưa vào CRM", man(ma, 'dong-bo', 'ket-noi'))
            elif d['pos'].get('loi'):
                them('canh', ma, f'{ten}: đồng bộ POS báo lỗi', str(d['pos']['loi'])[:160], man(ma, 'dong-bo', 'ket-noi'))
        a = nay.get('ads') or {}
        mau = a['don'] if a.get('don') is not None else nay.get('don') or 0
        if a.get('chi') and a.get('roas') is not None and a.get('hoa_von') and mau >= MAU and a['roas'] < a['hoa_von']:
            them('nguy' if a['roas'] < a['hoa_von'] * .7 else 'canh', ma, f'{ten}: quảng cáo dưới hòa vốn', f"ROAS {_so(a['roas'], 2)}, cần {_so(a['hoa_von'], 2)} mới hòa vốn. Đã chi {tien(a['chi'])}", man(ma, 'dao-ads', 'ads-pos', 'mkt-quang-cao'))
        (t1, h1, m1), (t0, _, m0) = _hong(nay), _hong(d['truoc'])
        if m1 >= MAU and m0 >= MAU and t1 - t0 >= 5 and t1 >= t0 * 1.3:
            them('nguy' if t1 - t0 >= 15 else 'canh', ma, f'{ten}: đơn hoàn, hủy tăng', f'{_so(t1)}% số đơn, kỳ trước {_so(t0)}%. Đơn lên kỳ này đã hoàn, hủy {h1} đơn', man(ma, 'hoan-hang', 'pos-hoan', 'don'))
        if ma in sosanh:
            moi, cu, don_cu, doan = sosanh[ma]
            if don_cu >= MAU and cu > 0 and abs(moi - cu) >= cu * .3:
                giam = moi < cu
                them('nguy' if moi <= cu * .5 else 'canh' if giam else 'tot', ma, f"{ten}: doanh số {'giảm' if giam else 'tăng'} {_so(abs(moi - cu) * 100 / cu, 0)}%", f'{doan}: {tien(moi)}, đoạn trước {tien(cu)}', man(ma, 'dashboard'))
        g = (d['chua_gan'] or {}).get('don') or 0
        if (nay.get('don') or 0) >= MAU and g > nay['don'] * .3:
            them('canh', ma, f'{ten}: nhiều đơn chưa rõ người bán', f"{g} trong {nay['don']} đơn ({_so(g * 100 / nay['don'], 0)}%) chưa gán người, nên doanh số từng người còn thiếu", man(ma, 'don'))
        qua = sorted(((c['qua_han'], p['ten']) for p in kq['nguoi'] for c in p['cua'] if c['ma'] == ma and c['qua_han']), key=lambda v: -v[0])
        tong = sum(v[0] for v in qua)
        if tong > 20:
            them('canh', ma, f'{ten}: {tong} việc quá hạn', f'Nhiều nhất: {qua[0][1]}, {qua[0][0]} việc', man(ma, 'viec'))
        k = d['khach'] or {}
        if (k.get('da_mua') or 0) >= MAU and (k.get('ngu') or 0) >= k['da_mua'] * .4:
            them('tin', ma, f"{ten}: {_so(k['ngu'], 0)} khách lâu chưa mua lại", f"{_so(k['ngu'] * 100 / k['da_mua'], 0)}% khách đã mua, lần cuối cách đây hơn 90 ngày. Nên gọi chăm lại", man(ma, 'cham-lai', 'cham-lai-khach-hang', 'khach'))
        t = thang.get(ma)
        if t and t['muc_tieu'] and t['du_bao'] is not None and ngay_qua >= 3:  # mới một, hai ngày đầu tháng thì dự báo còn lệch nhiều
            pt = t['du_bao'] * 100 / t['muc_tieu']
            if pt < 95:
                them('nguy' if pt < 60 else 'canh', ma, f'{ten}: dự báo chưa đạt mục tiêu tháng', f"Giữ nhịp này thì hết tháng được {tien(t['du_bao'])}, bằng {_so(pt, 0)}% mục tiêu {tien(t['muc_tieu'])}", man(ma, 'dashboard'))
            elif pt >= 100:
                them('tot', ma, f"{ten}: {'đã vượt' if t['da'] >= t['muc_tieu'] else 'đang trên đà vượt'} mục tiêu tháng", f"Dự báo {tien(t['du_bao'])}, mục tiêu {tien(t['muc_tieu'])}", man(ma, 'dashboard'))
    return sorted(ra, key=lambda r: ('nguy', 'canh', 'tin', 'tot').index(r['muc']))[:8]


def _so_sanh(x, ds, tu, den):
    """Doanh số hai đoạn dài bằng nhau, bỏ hôm nay vì chưa hết ngày. Dự án số còn cũ hoặc chưa đủ lịch sử thì bỏ qua."""
    den = min(den, _cong(hom_nay(), -1))
    if den < tu:
        return {}
    ttu, tden = gom.ky_truoc(tu, den)
    doan, kq = f'{tu[8:]}/{tu[5:7]}' + (f' đến {den[8:]}/{den[5:7]}' if den != tu else ''), {}
    for d in ds:
        dau = x.db.execute("SELECT MIN(ngay) FROM so_ngay WHERE du_an_id=? AND khoa='doanh_so'", (d['id'],)).fetchone()[0]
        if not dau or dau > ttu or d['luc'][:10] <= den:
            continue

        def tong(khoa, a, b):
            return x.db.execute('SELECT COALESCE(SUM(gia_tri),0) FROM so_ngay WHERE du_an_id=? AND khoa=? AND ngay BETWEEN ? AND ?', (d['id'], khoa, a, b)).fetchone()[0]
        kq[d['ma']] = tong('doanh_so', tu, den), tong('doanh_so', ttu, tden), tong('don_moi', ttu, tden), doan
    return kq


# ---------- Màn ----------
@route('GET', '/tt/api/toan-canh', vai=('lanh_dao', 'ke_toan'))
def xem(x):
    """?tu=&den= . Chọn dự án, kiểm ngày, làm tươi số gom đều dùng lại màn Tổng quan. dang_moi: số vừa trả còn cũ, vài giây nữa hỏi lại là có số mới."""
    tq = gom.tong_quan(x, cho=0)  # màn đã hỏi /tong-quan song song, ở đây không chờ thêm
    tu, den, ids = tq['tu'], tq['den'], {r[0]: r[1] for r in x.db.execute('SELECT ma,id FROM du_an')}
    ds = [d | {'id': ids[d['ma']]} for d in tq['ds']]
    dang = []
    dv = [d | {'id': ids[d['ma']], 'ky': {}} for d in tq['dv']]  # dự án Dịch vụ: chỉ góp người và việc, không góp tiền
    so, dat = _hoi_het([d['ma'] for d in [*ds, *dv]], tu, den, dang), _dat()

    def cua(ma):
        return DAT0 | dat.get(ma, {})
    ra = []
    for d in ds:
        s = so[d['ma']]
        loi, s = (s, {}) if isinstance(s, str) else ('', s)
        o = {k: d[k] for k in ('ma', 'ten', 'logo', 'vao', 'trang_thai', 'truoc_thieu')} | {'loi': loi, 'ngay': d['ngay'].get('doanh_so')} | {k: s.get(k) for k in TRUONG} | {'ads_nguon': s.get('ads_nguon') or '', 'dat': cua(d['ma'])}
        o['hoa_hong'], o['hoa_hong_cach'] = hoa_hong(o['nay'], o['dat'])
        o['hoa_hong_truoc'] = hoa_hong(o['truoc'], o['dat'])[0]
        ra.append(o)
    nguoi, quan_so = _nguoi(x, [*ds, *dv], so, {'tt': 'Trung tâm', **{d['ma']: d['ten'] for d in [*ds, *dv]}})
    thieu = {d['ma'] for d in ra if d['truoc_thieu']}
    for n in nguoi:
        if n['chua'] or any(c['ma'] in thieu for c in n['cua']):
            n['tien_truoc'] = None
    kq = {'tu': tu, 'den': den, 'dang_moi': bool(dang), 'truoc': tq['truoc'], 'luc': bay_gio(), 'du_an': ra, 'nguoi': nguoi, 'quan_so': quan_so, 'chua_gan': [{'ma': d['ma'], **d['chua_gan']} for d in ra if d['chua_gan']],
          'luong': _luong(x, den[:7]), 'he_thong': _he_thong(x) if x.la('chu') else None, 'thang': _thang(x, ds, cua)}
    co_man, vao = su_dung.ten_man(), {d['ma'] for d in ds if d['vao']}

    def man(ma, *cac):
        m = next((m for m in cac if m in co_man.get(ma, {})), '') if ma in vao else ''
        return m and f'/{ma}/#{m}'
    kq['canh'] = canh(kq, {m: v for m, v in _so_sanh(x, ds, tu, den).items() if m not in thieu}, int(hom_nay()[8:]) - 1, man)
    return kq
