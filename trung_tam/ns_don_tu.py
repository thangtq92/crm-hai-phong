"""Nhân sự, mảng 3: đơn từ, nghỉ phép, ngày lễ. Hợp đồng: NHAN-SU.md.
Mọi luật nhận đơn nằm ở _soan(): biểu mẫu (ns/don/tinh) và lúc gửi (ns/don/gui) dùng chung, nên màn báo gì thì máy chủ đúng như vậy."""
import datetime as dt
import json
import logging

from . import nen, thong_bao
from . import ns_nen as N
from .nen import Loi, one, route, rows

NGHI = tuple(k for k, v in N.LOAI_DON.items() if v.get('nghi'))
CO_BUOI = (*NGHI, 'ngoai')  # loại đơn chiếm trọn một buổi, không được chồng nhau
TT = {'cho': 'đang chờ duyệt', 'duyet': 'đã duyệt', 'tu_choi': 'đã từ chối', 'huy': 'đã rút'}
LUI, LUI_HO, LUI_SUA, TOI_DA = 7, 60, 45, 200  # số ngày lùi: tự gửi, nhân sự gửi hộ, bổ sung giờ công; độ dài tối đa một đơn
LE_CO_DINH = (('01-01', 'Tết Dương lịch'), ('04-30', 'Ngày Giải phóng miền Nam'), ('05-01', 'Quốc tế Lao động'), ('09-02', 'Quốc khánh'))


# ---------- Tiện ích ----------
def _so(v):
    return f'{v:g}'.replace('.', ',')


def _ngan(i):
    return f'{i[8:]}/{i[5:7]}'


def _khoang(r):
    return _ngan(r['tu']) + (f" tới {_ngan(r['den'])}" if r['den'] != r['tu'] else '')


def _lui(n):
    return (N.gio().date() - dt.timedelta(n)).isoformat()


def _trong(v, tap, ten):
    v = str(v or '')
    if v and v not in tap:
        raise Loi(ten + ' chưa đúng')
    return v


def _nua(v, ten, thap, cao):
    """Số ngày, bội của nửa ngày."""
    try:
        v = float(str(v).strip().replace(',', '.'))
        if not thap <= v <= cao or v * 2 != int(v * 2):
            raise ValueError
    except (ValueError, OverflowError):
        raise Loi(f'{ten} phải từ {_so(thap)} tới {_so(cao)}, lẻ nhất là nửa ngày') from None
    return v


def _trang(q):
    moi, trang = str(q.get('moi') or 10), str(q.get('trang') or 1)
    return int(moi) if moi in ('10', '20', '50', '100') else 10, max(1, int(trang)) if trang.isascii() and trang.isdigit() and len(trang) < 7 else 1


def _nam(v):
    v = str(v or N.nay()[:4])
    if v not in {str(i) for i in range(2020, int(N.nay()[:4]) + 2)}:
        raise Loi('Năm chưa đúng')
    return int(v)


def _pham_vi(u):
    """(điều kiện SQL, tham số) của các đơn mà người này duyệt được. Cùng luật với N.duoc_duyet."""
    n = N.cua(u)
    if N.la_hr(u):
        return ('1', []) if not n or u['vai_he_thong'] == 'chu' else ('nv_id<>?', [n['id']])
    return _trong_tap(N.cap_duoi(n['id']) if n else set())


def _trong_tap(ids):
    return (f"nv_id IN({','.join('?' * len(ids))})", list(ids)) if ids else ('0', [])


def _dem_cho(x):
    dk, ts = _pham_vi(x.user)
    return N.db().execute(f"SELECT COUNT(*) FROM don WHERE trang_thai='cho' AND {dk}", ts).fetchone()[0] + sum(f(x.user) for f in CHO_THEM)


CHO_THEM = []  # hàm(tài khoản) trả số việc khác đang chờ người này ở tab Chờ duyệt, ns_ca_de_nghi.py tự gắn vào
N.DEM['don'] = _dem_cho


# ---------- Báo cho người liên quan ----------
def _nguoi_duyet(n, tru=()):
    """Tài khoản cần được báo khi n gửi đơn: người quản lý gần nhất có tài khoản đang mở, và Quản trị nhân sự. Không có ai thì báo Chủ hệ thống."""
    tk = {*thong_bao.vai('nhan_su'), N.quan_ly_mo([n['id']])[n['id']]} - {None, n['tai_khoan_id'], *tru}
    return tk or set(thong_bao.vai('chu')) - {*tru}


def _bao_nguoi_gui(x, r, n, chu, tra_loi):
    if n['tai_khoan_id'] and n['tai_khoan_id'] != x.user['id']:
        thong_bao.bao('don_kq', [n['tai_khoan_id']], f"Đơn {N.LOAI_DON[r['loai']]['ten']} {chu}", f'Ngày {_khoang(r)}.' + (f' Lời nhắn: {tra_loi}' if tra_loi else ''), 'don-tu?tab=toi', 'Xem đơn', 'Nhân sự')


def _het_viec():
    """Đơn đã có người xử lý: ai không còn đơn nào chờ thì tin nhắc duyệt của người đó tự hết."""
    try:
        ds = rows(nen.db().execute("SELECT id,vai_he_thong FROM tai_khoan WHERE id IN(SELECT tai_khoan_id FROM tb_tin WHERE loai='don_cho' AND doc='')"))
        for u in ds:
            dk, ts = _pham_vi(u)
            if not N.db().execute(f"SELECT 1 FROM don WHERE trang_thai='cho' AND {dk} LIMIT 1", ts).fetchone() and not any(f(u) for f in CHO_THEM):
                thong_bao.xong([u['id']], 'don_cho')
    except Exception:  # noqa: BLE001 - đơn đã xử lý xong, phần báo hỏng thì thôi
        logging.exception('Không dọn được thông báo đơn chờ duyệt')


# ---------- Luật nhận đơn ----------
def _nguoi(x, v):
    """(nhân viên, có phải gửi hộ không)"""
    toi = N.cua(x.user)
    if v in (None, '') or toi and str(v) == str(toi['id']):
        if not toi:
            raise Loi('Hãy chọn gửi đơn cho ai' if N.la_hr(x.user) else 'Tài khoản này chưa có hồ sơ nhân viên. Nhờ Quản trị nhân sự nối hồ sơ')
        return toi, False
    return N.nhan_vien(v, None if N.la_hr(x.user) else set()), True


def _can_phep(n, tu, den, buoi):
    """[{nam, can, phep}] từng năm mà đơn chạm tới."""
    return [{'nam': y, 'can': N.so_cong_nghi(n, max(tu, f'{y}-01-01'), min(den, f'{y}-12-31'), buoi), 'phep': N.phep(n, y)} for y in range(int(tu[:4]), int(den[:4]) + 1)]


def _soan(n, b, ho):
    """Kiểm và chuẩn hóa một đơn, chưa ghi gì. Trả các cột của bảng don."""
    loai = _trong(b.get('loai'), N.LOAI_DON, 'Loại đơn')
    if not loai:
        raise Loi('Chọn loại đơn')
    nay, dai = N.nay(), loai in CO_BUOI
    tu = N.ngay(b.get('tu'), 'Ngày')
    den = N.ngay(b.get('den') or tu, 'Đến ngày') if dai else tu
    r = {'nv_id': n['id'], 'loai': loai, 'tu': tu, 'den': den, 'buoi': _trong(b.get('buoi'), N.BUOI, 'Buổi') if dai else '', 'gio_vao': '', 'gio_ra': '', 'phut': 0, 'so_ngay': 0}
    if den < tu:
        raise Loi('Đến ngày phải từ ngày bắt đầu trở đi')
    if len(N.cac_ngay(tu, den)) > TOI_DA:
        raise Loi(f'Một đơn dài tối đa {TOI_DA} ngày. Hãy tách làm nhiều đơn')
    if tu > _lui(-366):
        raise Loi('Chỉ gửi đơn trước tối đa một năm')
    if loai == 'sua_cong':
        if tu > nay:
            raise Loi('Chỉ bổ sung giờ cho hôm nay hoặc ngày đã qua')
        if tu < _lui(LUI_SUA):
            raise Loi(f'Chỉ bổ sung giờ trong {LUI_SUA} ngày gần đây')
    elif tu < _lui(LUI_HO if ho else LUI):
        raise Loi(f'Chỉ gửi đơn lùi tối đa {LUI_HO if ho else LUI} ngày' + ('' if ho else '. Nhờ Quản trị nhân sự gửi hộ nếu đã lâu hơn'))
    if not (N.dang_lam(n, tu) and N.dang_lam(n, den)):
        raise Loi('Đơn có ngày nằm ngoài thời gian làm việc tại công ty')
    N.chan_chot(tu, den)
    lich = N.lich_ngay(N.ca_cua(n), tu)
    if r['buoi']:
        if den != tu:
            raise Loi('Nghỉ nửa buổi thì chỉ chọn một ngày')
        if lich and not lich.get('nghi_tu'):  # ca liền không chia được buổi
            r['buoi'] = ''
    if loai != 'sua_cong' and loai != 'them_gio' and not N.so_cong_nghi(n, tu, den, r['buoi']):
        raise Loi(('Ngày này' if tu == den else 'Những ngày này') + ' vốn là ngày nghỉ, không cần gửi đơn' + ('. Nếu đi làm hãy chọn Làm thêm giờ' if loai == 'ngoai' else ''))

    # Trùng với đơn đang chờ hoặc đã duyệt của chính người đó
    cu = rows(N.db().execute("SELECT * FROM don WHERE nv_id=? AND tu<=? AND den>=? AND trang_thai IN('cho','duyet') ORDER BY id", (n['id'], den, tu)))
    if dai:
        t = next((c for c in cu if c['loai'] in CO_BUOI and (not c['buoi'] or not r['buoi'] or c['buoi'] == r['buoi'])), None)
    else:
        t = next((c for c in cu if c['loai'] == loai and (loai != 'sua_cong' or c['trang_thai'] == 'cho')), None)
        k = loai != 'them_gio' and next((c for c in cu if c['loai'] in NGHI and not c['buoi']), None)
        if k and not t:
            raise Loi(f"Ngày {_ngan(tu)} đã có đơn {N.LOAI_DON[k['loai']]['ten']} cả ngày. Rút hoặc hủy đơn đó trước")
    if t:
        raise Loi(f"Trùng với đơn {N.LOAI_DON[t['loai']]['ten']} ngày {_khoang(t)} {TT[t['trang_thai']]}. Rút đơn đó trước nếu muốn đổi")

    if loai in NGHI:
        r['so_ngay'] = N.so_cong_nghi(n, tu, den, r['buoi'])
    if loai == 'phep':
        for p in _can_phep(n, tu, den, r['buoi']):
            if p['can'] > p['phep']['con']:
                raise Loi(f"Phép năm {p['nam']} còn {_so(max(0, p['phep']['con']))} ngày, đơn này cần {_so(p['can'])} ngày. Rút ngắn lại hoặc chọn Nghỉ không lương")
    elif loai == 'muon':
        r['gio_vao'] = N.hh(b.get('gio_vao'), 'Giờ dự kiến đến', True)
        if r['gio_vao'] and not lich['vao'] < r['gio_vao'] < lich['ra']:
            raise Loi(f"Giờ dự kiến đến phải sau {lich['vao']} và trước {lich['ra']}")
    elif loai == 'som':
        r['gio_ra'] = N.hh(b.get('gio_ra'), 'Giờ về', True)
        if r['gio_ra'] and not lich['vao'] < r['gio_ra'] < lich['ra']:
            raise Loi(f"Giờ về phải sau {lich['vao']} và trước {lich['ra']}")
    elif loai == 'sua_cong':
        r['gio_vao'], r['gio_ra'] = N.hh(b.get('gio_vao'), 'Giờ vào', True), N.hh(b.get('gio_ra'), 'Giờ ra', True)
    elif loai == 'them_gio':
        try:
            r['phut'] = int(b.get('phut') or 0)
        except (TypeError, ValueError, OverflowError):
            raise Loi('Số phút làm thêm chưa đúng') from None
        if not 15 <= r['phut'] <= 240:
            raise Loi('Làm thêm từ 15 phút tới 4 giờ mỗi ngày')
    return r


def _co_gio(n, i):
    k = N.tinh([n], i, i)[n['id']].get(i) or {}
    return {'vao': k.get('vao', ''), 'ra': k.get('ra', '')}


def _thi_hanh(d, r, boi):
    """Đơn vừa thành đã duyệt: bổ sung giờ công thì ghi giờ vào bảng chấm."""
    if r['loai'] == 'sua_cong':
        N.dat_gio(d, r['nv_id'], r['tu'], r['gio_vao'], r['gio_ra'], 'don', boi, r['ly_do'], r['id'])


def _cung_nghi(n, tu, den):
    """Người cùng phòng cũng nghỉ hoặc xin nghỉ những ngày đó, xét mọi phòng người này đang làm kể cả kiêm nhiệm. Không nói loại nghỉ hay lý do."""
    con = "tu<=? AND (den='' OR den>=?)"
    return rows(N.db().execute(f"""WITH o(id) AS (SELECT phong_id FROM nhan_vien WHERE id=? AND phong_id IS NOT NULL UNION SELECT phong_id FROM kiem_nhiem WHERE nv_id=? AND {con})
        SELECT n.ten,d.tu,d.den,d.buoi,d.trang_thai FROM don d JOIN nhan_vien n ON n.id=d.nv_id
        WHERE (n.phong_id IN(SELECT id FROM o) OR n.id IN(SELECT nv_id FROM kiem_nhiem WHERE phong_id IN(SELECT id FROM o) AND {con})) AND n.id<>? AND d.trang_thai IN('cho','duyet') AND d.loai IN({','.join('?' * len(NGHI))}) AND d.tu<=? AND d.den>=? ORDER BY d.tu,n.ten LIMIT 20""", (n['id'], n['id'], den, tu, den, tu, n['id'], *NGHI, den, tu)))


# ---------- Danh sách ----------
def _day_du(x, ds, kem=False):
    """Thêm người gửi, người duyệt, việc được làm với từng đơn; kem = thêm ngữ cảnh để duyệt."""
    u, toi, hr = x.user, N.cua(x.user), N.la_hr(x.user)
    ids = {r['nv_id'] for r in ds}
    nv = {n['id']: n for n in rows(N.db().execute(f"SELECT * FROM nhan_vien WHERE id IN({','.join('?' * len(ids))})", [*ids]))}
    gon = {n['id']: n for n in N.gon(nv.values())}
    ten = {r['id']: r['ten'] for r in nen.db().execute('SELECT id,ten FROM tai_khoan')}
    chot = {r[0] for r in N.db().execute('SELECT thang FROM chot')}
    chu, nay = u['vai_he_thong'] == 'chu', N.nay()
    duoi = set() if hr or not toi else N.cap_duoi(toi['id'])
    kq = []
    for r in ds:
        minh = bool(toi) and r['nv_id'] == toi['id']
        khoa = any(r['tu'][:7] <= c <= r['den'][:7] for c in chot)
        r = {k: v for k, v in r.items() if k != 'nv_id'} | {
            'nv': gon[r['nv_id']], 'duyet_ten': ten.get(r['duyet_boi'], ''), 'khoa': khoa,
            'duyet_duoc': r['trang_thai'] == 'cho' and (chu if minh else hr or r['nv_id'] in duoi),
            'rut_duoc': minh and (r['trang_thai'] == 'cho' or r['trang_thai'] == 'duyet' and r['tu'] > nay and not khoa),
            'huy_duoc': hr and (chu or not minh) and r['trang_thai'] == 'duyet' and r['loai'] != 'sua_cong' and not khoa}
        if r['duyet_duoc'] and kem:
            n = nv[r['nv']['id']]
            if r['loai'] == 'phep':
                r['phep'] = [{'nam': p['nam'], 'con': p['phep']['con'], 'du': p['phep']['con'] + p['phep']['cho'] >= p['can']} for p in _can_phep(n, r['tu'], r['den'], r['buoi'])]
            if r['loai'] in NGHI:
                r['cung'] = _cung_nghi(n, r['tu'], r['den'])
            if r['loai'] in ('sua_cong', 'them_gio'):
                r['gio'] = _co_gio(n, r['tu'])
        kq.append(r)
    return kq


def _tuan(x):
    """Ai nghỉ trong 7 ngày kể từ hôm nay, trong phạm vi người này được xem. Mỗi người mỗi ngày một dòng, bỏ ngày họ vốn không có ca."""
    nay, den, duoc = N.nay(), _lui(-6), N.duoc_xem(x.user)
    a, ts = ('1', []) if duoc is None else _trong_tap(duoc)
    ds = rows(N.db().execute(f"SELECT id,nv_id,loai,tu,den,buoi,trang_thai FROM don WHERE trang_thai IN('cho','duyet') AND tu BETWEEN ? AND ? AND den>=? AND loai IN({','.join('?' * len(NGHI))}) AND {a} ORDER BY tu,id", (_lui(TOI_DA), den, nay, *NGHI, *ts)))
    ids = {r['nv_id'] for r in ds}
    nv = {n['id']: n for n in rows(N.db().execute(f"SELECT * FROM nhan_vien WHERE id IN({','.join('?' * len(ids))})", [*ids]))}
    gon, ca = {g['id']: g for g in N.gon(nv.values())}, N.lich_ca()
    le = {r['ngay']: r['ten'] for r in N.db().execute('SELECT * FROM ngay_le WHERE ngay BETWEEN ? AND ?', (nay, den))}
    return [{'ngay': i, 'le': le.get(i, ''), 'ds': [{'id': r['id'], 'nv': gon[r['nv_id']], 'loai': r['loai'], 'buoi': r['buoi'], 'trang_thai': r['trang_thai']} for r in ds
                                                    if r['tu'] <= i <= r['den'] and i not in le and N.lich_ngay(N.ca_cua(nv[r['nv_id']], ca), i)]} for i in N.cac_ngay(nay, den)]


@route('GET', '/tt/api/ns/don')
def ds_don(x):
    q, dk, ts = x.q, [], []
    xem = _trong(q.get('xem'), ('toi', 'duyet', 'tat-ca'), 'Cách xem') or 'toi'
    toi = N.cua(x.user)
    if xem == 'toi':
        dk, ts, xep = ['nv_id=?'], [toi['id'] if toi else 0], "trang_thai<>'cho',id DESC"
    elif xem == 'duyet':
        a, ts = _pham_vi(x.user)
        dk, xep = [a, "trang_thai='cho'"], 'tu,id'
    else:
        xep, duoc = 'tu DESC,id DESC', N.duoc_xem(x.user)
        if duoc is not None:
            a, ts = _trong_tap(duoc)
            dk.append(a)
        if q.get('nv'):
            dk.append('nv_id=?')
            ts.append(N.nhan_vien(q['nv'], duoc)['id'])
    for cot, gt in (('den>=?', N.ngay(q.get('tu'), 'Từ ngày', True)), ('tu<=?', N.ngay(q.get('den'), 'Đến ngày', True))):
        if gt:
            dk.append(cot)
            ts.append(gt)
    tt, loai, them = _trong(q.get('tt'), TT, 'Trạng thái'), _trong(q.get('loai'), N.LOAI_DON, 'Loại đơn'), {}
    if xem == 'tat-ca':  # đếm cho ô lọc: ô trạng thái theo loại đang chọn, dải loại đơn theo trạng thái đang chọn
        dem = {'tt': dict.fromkeys(TT, 0), 'loai': {}}
        for t, l, n in N.db().execute(f"SELECT trang_thai,loai,COUNT(*) FROM don WHERE {' AND '.join(dk) or '1'} GROUP BY 1,2", ts):
            if not loai or l == loai:
                dem['tt'][t] += n
            if not tt or t == tt:
                dem['loai'][l] = dem['loai'].get(l, 0) + n
        them['dem'] = dem
    if xem != 'toi':
        them['tuan'] = _tuan(x)
    for cot, gt in (('trang_thai', tt), ('loai', loai)):
        if gt:
            dk.append(cot + '=?')
            ts.append(gt)
    noi, (moi, trang) = ' AND '.join(dk) or '1', _trang(q)
    tong = N.db().execute(f'SELECT COUNT(*) FROM don WHERE {noi}', ts).fetchone()[0]
    ds = rows(N.db().execute(f'SELECT * FROM don WHERE {noi} ORDER BY {xep} LIMIT ? OFFSET ?', (*ts, moi, (trang - 1) * moi)))
    return {'ds': _day_du(x, ds, True), 'tong': tong, **them}


# ---------- Biểu mẫu ----------
@route('GET', '/tt/api/ns/don/chuan-bi')
def chuan_bi(x):
    n, ho = _nguoi(x, x.q.get('nv'))
    nay = N.nay()
    c, le = N.ca_cua(n), rows(N.db().execute('SELECT * FROM ngay_le WHERE ngay BETWEEN ? AND ? ORDER BY ngay LIMIT 30', (nay, _lui(-366))))
    co_le = {i['ngay'] for i in le}
    ke = next((i for i in N.cac_ngay(_lui(-1), _lui(-30)) if N.lich_ngay(c, i) and i not in co_le), _lui(-1))
    return {'nay': nay, 'nv': N.gon([n])[0], 'nam': int(nay[:4]), 'phep': N.phep(n, int(nay[:4])), 'don_cho': N.db().execute("SELECT COUNT(*) FROM don WHERE nv_id=? AND trang_thai='cho'", (n['id'],)).fetchone()[0], 'ca': c, 'le': le, 'ngay_ke': ke, 'dang_lam': N.dang_lam(n, nay),
            'lui': {'sua_cong': _lui(LUI_SUA), '': _lui(LUI_HO if ho else LUI)}}


@route('GET', '/tt/api/ns/don/tinh')
def tinh_don(x):
    """Xem trước một đơn đang điền: tính ra gì, có gửi được không (loi)."""
    n, ho = _nguoi(x, x.q.get('nv'))
    kq = {'loi': '', 'so': 0, 'phep': [], 'cung': [], 'da_cham': [], 'gio': None}
    try:
        b = dict(x.q)
        if b.get('loai') == 'them_gio':
            b['phut'] = b.get('phut') or 60
        r = _soan(n, b, ho)
    except Loi as e:
        kq['loi'] = e.msg
        try:  # ngày hợp lệ thì vẫn cho thấy giờ đang có
            if x.q.get('loai') == 'sua_cong':
                kq['gio'] = _co_gio(n, N.ngay(x.q.get('tu')))
        except Loi:
            pass
        return kq
    tu, den = r['tu'], r['den']
    if r['loai'] in CO_BUOI:
        kq['so'] = N.so_cong_nghi(n, tu, den, r['buoi'])
    if r['loai'] in NGHI:
        kq['cung'] = _cung_nghi(n, tu, den)
        kq['da_cham'] = [i[0] for i in N.db().execute('SELECT DISTINCT ngay FROM cham WHERE nv_id=? AND bo=0 AND ngay BETWEEN ? AND ? ORDER BY ngay', (n['id'], tu, den))]
    if r['loai'] == 'phep':
        kq['phep'] = [{'nam': p['nam'], 'can': p['can'], 'con': p['phep']['con'] - p['can']} for p in _can_phep(n, tu, den, r['buoi'])]
    if r['loai'] == 'sua_cong':
        kq['gio'] = _co_gio(n, tu)
    return kq


@route('POST', '/tt/api/ns/don/gui')
def gui(x):
    b, boi = x.body, x.user['id']
    n, ho = _nguoi(x, b.get('nv_id'))
    ly_do = nen.chuoi(b.get('ly_do'), 500)
    with N.ghi() as d:
        r = _soan(n, b, ho)
        if not ly_do and r['loai'] != 'phep':
            raise Loi('Ghi lý do ngắn gọn để người duyệt nắm được')
        if r['loai'] == 'sua_cong':
            if not r['gio_vao'] and not r['gio_ra']:
                raise Loi('Nhập giờ vào hoặc giờ ra cần bổ sung')
            # Ghi thử rồi bỏ: đơn đã nhận thì lúc duyệt chắc chắn ghi được giờ
            d.execute('SAVEPOINT thu')
            try:
                N.dat_gio(d, n['id'], r['tu'], r['gio_vao'], r['gio_ra'], 'don', boi)
                g = _co_gio(n, r['tu'])
            finally:
                d.execute('ROLLBACK TO thu')
                d.execute('RELEASE thu')
            if not g['vao'] or not g['ra'] and r['tu'] < N.nay():
                raise Loi(f"Ngày {_ngan(r['tu'])} chưa có giờ {'ra' if g['vao'] else 'vào'}. Hãy nhập đủ cả giờ vào và giờ ra")
        luon = x.user['vai_he_thong'] == 'chu' and not ho or ho and b.get('duyet_luon') is True and N.duoc_duyet(x.user, n['id'])
        luc = N.gio().isoformat()
        r |= {'ly_do': ly_do, 'trang_thai': 'duyet' if luon else 'cho', 'tao': luc, **({'duyet_boi': boi, 'duyet_luc': luc} if luon else {})}
        r['id'] = nen.chen(d, 'don', r)
        if luon:
            _thi_hanh(d, r, boi)
    if luon:
        N.doi_cong()
    if ho:
        nen.nhat_ky(boi, 'Gửi đơn hộ', f"{n['ten']}: {N.LOAI_DON[r['loai']]['ten']} {_khoang(r)}{', duyệt luôn' if luon else ''}")
    if not luon:
        thong_bao.bao('don_cho', _nguoi_duyet(n, {boi}), f"{n['ten']} gửi đơn chờ duyệt", f"{N.LOAI_DON[r['loai']]['ten']}, {_khoang(r)}.", 'don-tu?tab=duyet', 'Duyệt đơn', 'Nhân sự', gop='don_cho', nhieu='{n} đơn từ chờ bạn duyệt')
    elif ho:
        _bao_nguoi_gui(x, r, n, 'đã được gửi hộ và duyệt', '')
    return {'id': r['id'], 'trang_thai': r['trang_thai']}


# ---------- Duyệt, rút, hủy ----------
def _da_xong(r, ten):
    ai = one(nen.db().execute('SELECT ten FROM tai_khoan WHERE id=?', (r['duyet_boi'],))) if r['duyet_boi'] and r['trang_thai'] != 'huy' else None
    return Loi(f"Đơn của {ten} đã được xử lý: {TT[r['trang_thai']]}" + (f" bởi {ai['ten']} lúc {r['duyet_luc'][11:16]} {_ngan(r['duyet_luc'][:10])}" if ai else ''), 409)


def _lay(x, id_):
    """(đơn, nhân viên, có phải của mình). Ngoài phạm vi được xem thì 404."""
    r = one(N.db().execute('SELECT * FROM don WHERE id=?', (nen.so_nguyen(id_, 'Đơn'),)))
    toi, xem = N.cua(x.user), N.duoc_xem(x.user)
    minh = bool(r and toi) and r['nv_id'] == toi['id']
    if not r or not minh and xem is not None and r['nv_id'] not in xem:
        raise Loi('Không tìm thấy đơn này', 404)
    return r, N.nhan_vien(r['nv_id']), minh


def _duyet_mot(x, id_, dong_y, tra_loi):
    boi = x.user['id']
    with N.ghi() as d:
        r, n, minh = _lay(x, id_)
        if not N.duoc_duyet(x.user, n['id']):
            raise Loi('Không tự duyệt đơn của mình được' if minh else 'Chỉ người quản lý trực tiếp và Quản trị nhân sự duyệt được đơn này', 403)
        if r['trang_thai'] != 'cho':
            raise _da_xong(r, n['ten'])
        moi = {'trang_thai': 'duyet' if dong_y else 'tu_choi', 'duyet_boi': boi, 'duyet_luc': N.gio().isoformat(), 'tra_loi': tra_loi}
        if dong_y:  # từ chối không chạm tới công nên tháng đã chốt vẫn từ chối được
            N.chan_chot(r['tu'], r['den'])
            if r['loai'] in NGHI:
                moi['so_ngay'] = N.so_cong_nghi(n, r['tu'], r['den'], r['buoi'])
                if not moi['so_ngay']:
                    raise Loi(f"Đơn của {n['ten']}: những ngày này nay là ngày nghỉ, không cần duyệt nữa. Hãy từ chối đơn")
            if r['loai'] == 'phep':
                for p in _can_phep(n, r['tu'], r['den'], r['buoi']):
                    con = p['phep']['con'] + p['phep']['cho']  # chỉ trừ đơn đã duyệt
                    if p['can'] > con:
                        raise Loi(f"{n['ten']} chỉ còn {_so(max(0, con))} ngày phép năm {p['nam']}, đơn này cần {_so(p['can'])} ngày. Từ chối và nhắn gửi lại Nghỉ không lương")
            _thi_hanh(d, r, boi)
        nen.sua(d, 'don', r['id'], moi)
    if dong_y:
        N.doi_cong()
    nen.nhat_ky(boi, 'Duyệt đơn' if dong_y else 'Từ chối đơn', f"{n['ten']}: {N.LOAI_DON[r['loai']]['ten']} {_khoang(r)}")
    _bao_nguoi_gui(x, r, n, 'đã được duyệt' if dong_y else 'bị từ chối', tra_loi)
    return n['ten']


@route('POST', '/tt/api/ns/don/duyet')
def duyet(x):
    """Mỗi đơn một lần ghi riêng: đơn hỏng không kéo theo đơn khác. Một đơn thì báo lỗi thẳng, nhiều đơn thì trả {xong, loi}."""
    ids, dong_y, tra_loi = x.body.get('ids'), x.body.get('dong_y'), nen.chuoi(x.body.get('tra_loi'), 500)
    if not isinstance(ids, list) or not 0 < len(ids) <= 100:
        raise Loi('Chọn từ 1 tới 100 đơn')
    if not isinstance(dong_y, bool):
        raise Loi('Chọn duyệt hoặc từ chối')
    if not dong_y and not tra_loi:
        raise Loi('Ghi lý do từ chối để người gửi biết')
    ids = list(dict.fromkeys(nen.so_nguyen(i, 'Đơn') for i in ids))
    if len(ids) == 1:
        ten = _duyet_mot(x, ids[0], dong_y, tra_loi)
        _het_viec()
        return {'xong': ids, 'loi': [], 'ten': ten}
    xong, loi = [], []
    for i in ids:
        try:
            _duyet_mot(x, i, dong_y, tra_loi)
            xong.append(i)
        except Loi as e:
            loi.append({'id': i, 'loi': e.msg})
    _het_viec()
    return {'xong': xong, 'loi': loi}


@route('POST', '/tt/api/ns/don/rut')
def rut(x):
    boi, ly_do, chu = x.user['id'], nen.chuoi(x.body.get('ly_do'), 500), x.user['vai_he_thong'] == 'chu'
    with N.ghi() as d:
        r, n, minh = _lay(x, x.body.get('id'))
        if r['trang_thai'] in ('huy', 'tu_choi'):
            raise _da_xong(r, n['ten'])
        ho = not (minh and (r['trang_thai'] == 'cho' or r['tu'] > N.nay()))
        moi = {'trang_thai': 'huy'}
        if ho:
            if minh and not chu:
                raise Loi('Đơn đã duyệt và đã tới ngày nên không tự rút được. Nhờ Quản trị nhân sự hủy giúp')
            if not N.la_hr(x.user):
                raise Loi('Chỉ người gửi hoặc Quản trị nhân sự hủy được đơn này', 403)
            if r['trang_thai'] == 'cho':
                raise Loi('Đơn còn đang chờ, hãy bấm Từ chối')
            if r['loai'] == 'sua_cong':
                raise Loi('Giờ của đơn này đã ghi vào công. Hãy sửa giờ ở màn Bảng công')
            if not ly_do:
                raise Loi('Ghi lý do hủy đơn để người gửi biết')
            moi |= {'duyet_boi': boi, 'duyet_luc': N.gio().isoformat(), 'tra_loi': ly_do}
        if r['trang_thai'] == 'duyet':
            N.chan_chot(r['tu'], r['den'])
        nen.sua(d, 'don', r['id'], moi)
    if r['trang_thai'] == 'duyet':
        N.doi_cong()
    if ho:
        nen.nhat_ky(boi, 'Hủy đơn đã duyệt', f"{n['ten']}: {N.LOAI_DON[r['loai']]['ten']} {_khoang(r)}")
        _bao_nguoi_gui(x, r, n, 'đã duyệt nay bị hủy', ly_do)
    _het_viec()


# ---------- Ngày lễ ----------
def _tinh_lai(d, cac):
    """Ngày lễ đổi: tính lại số công của đơn nghỉ còn hiệu lực chạm những ngày đó."""
    for r in rows(d.execute(f"SELECT * FROM don WHERE trang_thai IN('cho','duyet') AND loai IN({','.join('?' * len(NGHI))}) AND tu<=? AND den>=?", (*NGHI, max(cac), min(cac)))):
        nen.sua(d, 'don', r['id'], {'so_ngay': N.cong_don(N.nhan_vien(r['nv_id']), r)})


def tinh_lai_ca(d, ids):
    """Lịch ca của những người này vừa đổi, hoặc một tháng vừa mở chốt: tính lại số công của đơn nghỉ còn hiệu lực. Gọi trong ghi(), sau khi đã lưu. Trả các đơn có số đổi, đưa cho bao_tinh_lai() sau khi ra khỏi ghi().
    Đơn nằm trọn trong tháng đã chốt công thì giữ nguyên. Đơn vắt qua tháng đã chốt thì phần đã chốt giữ số trong bảng công, phần còn lại theo ca mới."""
    kq, khoa, nguoi = [], {r[0] for r in d.execute('SELECT thang FROM chot')}, {}
    for r in rows(d.execute(f"SELECT * FROM don WHERE trang_thai IN('cho','duyet') AND loai IN({','.join('?' * len(NGHI))}) AND nv_id IN(SELECT value FROM json_each(?)) ORDER BY id", (*NGHI, json.dumps(sorted(ids))))):
        if {i[:7] for i in N.cac_ngay(r['tu'], r['den'])} <= khoa:
            continue
        n = nguoi.get(r['nv_id']) or nguoi.setdefault(r['nv_id'], N.nhan_vien(r['nv_id']))
        if (so := N.cong_don(n, r)) != r['so_ngay']:
            nen.sua(d, 'don', r['id'], {'so_ngay': so})
            kq.append((r, n, so))
    return kq


def bao_tinh_lai(x, ds):
    """Báo người có đơn đã duyệt: số công nghỉ vừa đổi theo ca mới, mỗi người một tin dù bao nhiêu đơn. Đơn còn chờ thì lúc duyệt tính lại nên không báo."""
    so, cua = lambda v: f'{v:g}'.replace('.', ','), {}  # noqa: E731
    for r, n, moi in ds:
        if r['trang_thai'] == 'duyet':
            cua.setdefault(n['id'], []).append((r, n, f"số công nghỉ từ {so(r['so_ngay'])} thành {so(moi)}"))
    for cac in cua.values():
        r, n, chu = max(cac, key=lambda v: v[0]['tu'])
        if len(cac) == 1:
            _bao_nguoi_gui(x, r, n, 'tính lại theo ca mới', chu)
        elif n['tai_khoan_id'] and n['tai_khoan_id'] != x.user['id']:
            thong_bao.bao('don_kq', [n['tai_khoan_id']], f'{len(cac)} đơn nghỉ tính lại theo ca mới', f'Gần nhất: ngày {_khoang(r)}, {chu}.', 'don-tu?tab=toi', 'Xem đơn', 'Nhân sự')
    if ds:
        N.doi_cong()
    return f'tính lại {len(ds)} đơn nghỉ' if ds else ''


@route('GET', '/tt/api/ns/le')
def ds_le(x):
    N.can_hr(x)
    nam = _nam(x.q.get('nam'))
    ds = rows(N.db().execute('SELECT * FROM ngay_le WHERE ngay BETWEEN ? AND ? ORDER BY ngay', (f'{nam}-01-01', f'{nam}-12-31')))
    co, ten = {i['ngay'] for i in ds}, ' '.join(i['ten'].lower() for i in ds)
    nhac = [t for t, thieu in (('Tết Nguyên đán', 'nguyên đán' not in ten and 'âm lịch' not in ten), ('Giỗ Tổ Hùng Vương', 'giỗ tổ' not in ten),
                               ('ngày nghỉ thứ hai của Quốc khánh', f'{nam}-09-02' in co and not co & {f'{nam}-09-01', f'{nam}-09-03'})) if thieu]
    return {'nam': nam, 'nay': N.nay(), 'ds': [i | {'khoa': N.da_chot(i['ngay'])} for i in ds], 'tong': len(ds), 'thieu': sum(f'{nam}-{i}' not in co for i, _ in LE_CO_DINH), 'nhac': nhac}


@route('POST', '/tt/api/ns/le')
def sua_le(x):
    """viec: them (ngay, den, ten) | bo (ngay) | dien (nam)"""
    N.can_hr(x)
    b, viec = x.body, x.body.get('viec')
    if viec == 'dien':
        nam, them, khoa = _nam(b.get('nam')), [], []
        with N.ghi() as d:
            for i, ten in LE_CO_DINH:
                i = f'{nam}-{i}'
                if d.execute('SELECT 1 FROM ngay_le WHERE ngay=?', (i,)).fetchone():
                    continue
                if N.da_chot(i):
                    khoa.append(i)
                    continue
                d.execute('INSERT INTO ngay_le VALUES(?,?)', (i, ten))
                them.append(i)
            if them:
                _tinh_lai(d, them)
        if them:
            N.doi_cong()
            nen.nhat_ky(x.user['id'], 'Thêm ngày lễ', f'Điền sẵn năm {nam}: ' + ', '.join(map(_ngan, them)))
        return {'them': len(them), 'khoa': len(khoa)}
    tu = N.ngay(b.get('ngay'))
    if viec == 'bo':
        with N.ghi() as d:
            N.chan_chot(tu)
            r = one(d.execute('SELECT * FROM ngay_le WHERE ngay=?', (tu,)))
            if not r:
                raise Loi('Ngày này không còn trong danh sách ngày lễ', 404)
            d.execute('DELETE FROM ngay_le WHERE ngay=?', (tu,))
            _tinh_lai(d, [tu])
        N.doi_cong()
        nen.nhat_ky(x.user['id'], 'Bỏ ngày lễ', f"{r['ten']} {_ngan(tu)}/{tu[:4]}")
        return None
    if viec != 'them':
        raise Loi('Việc chưa đúng')
    den, ten = N.ngay(b.get('den') or tu, 'Đến ngày'), nen.chuoi(b.get('ten'), 60)
    if not ten:
        raise Loi('Nhập tên ngày lễ')
    if den < tu or len(N.cac_ngay(tu, den)) > 15:
        raise Loi('Đến ngày phải từ ngày bắt đầu trở đi, mỗi lần thêm tối đa 15 ngày')
    _nam(tu[:4]), _nam(den[:4])
    with N.ghi() as d:
        N.chan_chot(tu, den)
        cac = N.cac_ngay(tu, den)
        co = one(d.execute('SELECT * FROM ngay_le WHERE ngay BETWEEN ? AND ? ORDER BY ngay', (tu, den)))
        if co:
            raise Loi(f"Ngày {_ngan(co['ngay'])} đã có trong danh sách: {co['ten']}")
        d.executemany('INSERT INTO ngay_le VALUES(?,?)', [(i, ten) for i in cac])
        _tinh_lai(d, cac)
    N.doi_cong()
    nen.nhat_ky(x.user['id'], 'Thêm ngày lễ', f"{ten} {_khoang({'tu': tu, 'den': den})}/{den[:4]}")
    return {'them': len(cac)}


# ---------- Phép năm ----------
@route('GET', '/tt/api/ns/phep')
def ds_phep(x):
    N.can_hr(x)
    nam, (moi, trang), cd = _nam(x.q.get('nam')), _trang(x.q), N.cai_dat()
    noi = "FROM nhan_vien WHERE ngay_vao<=? AND (nghi_viec=0 OR ngay_nghi='' OR ngay_nghi>=?)"
    ts = (f'{nam}-12-31', f'{nam}-01-01')
    ds = rows(N.db().execute(f'SELECT * {noi} ORDER BY nghi_viec,ten,id LIMIT ? OFFSET ?', (*ts, moi, (trang - 1) * moi)))
    ten, sua = {r['id']: r['ten'] for r in nen.db().execute('SELECT id,ten FROM tai_khoan')}, {}
    for r in rows(N.db().execute(f"SELECT * FROM phep_sua WHERE nam=? AND nv_id IN({','.join('?' * len(ds))}) ORDER BY id DESC", (nam, *[n['id'] for n in ds]))):
        sua.setdefault(r['nv_id'], []).append({'so': r['so'], 'ly_do': r['ly_do'], 'luc': r['luc'], 'boi': ten.get(r['boi'], '')})
    phep = N.phep_nhieu(ds, nam)
    # cai: mức chung của năm đang xem; cai_nay: mức đang áp dụng, đổi mức chung thì tính từ nam_nay
    return {'nam': nam, 'tong': N.db().execute(f'SELECT COUNT(*) {noi}', ts).fetchone()[0], 'cai': dict(zip(('phep_nam', 'tham_nien'), N.muc_phep(nam, cd))), 'cai_nay': {k: cd[k] for k in ('phep_nam', 'tham_nien')}, 'nam_nay': int(N.nay()[:4]),
            'ds': [{'nv': g, 'ngay_vao': n['ngay_vao'], 'rieng': n['phep_nam'], **phep[n['id']], 'lich_su': sua.get(n['id'], [])} for n, g in zip(ds, N.gon(ds))]}


def _doi_chuan(so, tn, van_luu):
    """Đổi mức phép chung. Có người âm thêm vì mức mới thì 409 và chưa lưu, trừ khi van_luu. Trả câu nói mấy người âm, '' là không ai. Xét năm nay và năm sau vì các năm trước giữ mức cũ."""
    nay = int(N.nay()[:4])
    with N.ghi() as d:  # đổi thử trong lượt ghi này, hỏi lại thì bỏ hết
        nv = rows(d.execute("SELECT * FROM nhan_vien WHERE phep_nam IS NULL AND (nghi_viec=0 OR ngay_nghi='' OR ngay_nghi>=?)", (f'{nay}-01-01',)))
        cu = {y: N.phep_nhieu(nv, y) for y in (nay, nay + 1)}
        N.doi_muc_phep(so, tn)
        am = {y: [-p['con'] for i, p in N.phep_nhieu(nv, y).items() if p['con'] < 0 and p['con'] < cu[y][i]['con']] for y in cu}
        cau = ', '.join(f'năm {y} có {len(v)} người âm phép, âm nhiều nhất {_so(max(v))} ngày' for y, v in am.items() if v)
        if cau and not van_luu:
            raise Loi(f'Chưa lưu. Với mức này, {cau}, vì số ngày đã duyệt và đang chờ nhiều hơn số được nghỉ', 409)
    return cau


@route('POST', '/tt/api/ns/phep')
def sua_phep(x):
    """viec: sua (nv_id, nam, so, ly_do) | rieng (nv_id, phep_nam; trống = theo mức chung; nam đang xem; van_luu) | chuan (phep_nam, tham_nien; van_luu).
    Mức riêng, mức chung làm phép còn âm thì 409 kèm số âm và chưa lưu, gửi lại với van_luu=true mới lưu."""
    N.can_hr(x)
    b, viec, boi = x.body, x.body.get('viec'), x.user['id']
    if viec == 'chuan':
        so = _nua(b.get('phep_nam'), 'Số phép năm', 0, 60)
        try:
            tn = int(b.get('tham_nien'))
        except (TypeError, ValueError, OverflowError):
            tn = -1
        if not 0 <= tn <= 20:
            raise Loi('Số năm thâm niên phải từ 0 tới 20, 0 là không cộng')
        cau = _doi_chuan(so, tn, b.get('van_luu') is True)
        nen.nhat_ky(boi, 'Đổi phép chuẩn', f"{_so(so)} ngày một năm, {f'thêm 1 ngày mỗi {tn} năm làm việc' if tn else 'không cộng thâm niên'}, từ năm {N.nay()[:4]}" + (f'. Vẫn lưu khi {cau}' if cau else ''))
        return
    if viec not in ('sua', 'rieng'):
        raise Loi('Việc chưa đúng')
    n, toi = N.nhan_vien(b.get('nv_id')), N.cua(x.user)
    if toi and toi['id'] == n['id'] and x.user['vai_he_thong'] != 'chu':
        raise Loi('Không tự sửa phép của mình được. Nhờ Chủ hệ thống', 403)
    if viec == 'rieng':
        v = None if b.get('phep_nam') in (None, '') else _nua(b.get('phep_nam'), 'Số phép năm', 0, 60)
        nay = int(N.nay()[:4])
        with N.ghi() as d:
            am = [(y, c) for y in sorted({nay, _nam(b.get('nam') or nay)}) if (c := N.phep(n | {'phep_nam': v}, y)['con']) < 0 and c < N.phep(n, y)['con']]
            if am and b.get('van_luu') is not True:
                raise Loi('Chưa lưu. Với mức này, ' + ', '.join(f"phép năm {y} của {n['ten']} âm {_so(-c)} ngày" for y, c in am) + ' vì số ngày đã duyệt và đang chờ nhiều hơn số được nghỉ', 409)
            nen.sua(d, 'nhan_vien', n['id'], {'phep_nam': v})
        nen.nhat_ky(boi, 'Đổi số phép năm', f"{n['ten']}: {'theo mức chung' if v is None else _so(v) + ' ngày một năm'}" + ''.join(f'. Vẫn lưu khi phép năm {y} âm {_so(-c)} ngày' for y, c in am))
        return
    nam, so, ly_do = _nam(b.get('nam')), _nua(b.get('so'), 'Số ngày cộng trừ', -60, 60), nen.chuoi(b.get('ly_do'), 200)
    if not so:
        raise Loi('Nhập số ngày cộng hoặc trừ khác 0')
    if not ly_do:
        raise Loi('Ghi lý do cộng trừ phép')
    with N.ghi() as d:
        con = N.phep(n, nam)['con']
        if so < 0 and con + so < 0:
            raise Loi(f"{n['ten']} còn {_so(max(0, con))} ngày phép năm {nam}, không trừ được {_so(-so)} ngày")
        nen.chen(d, 'phep_sua', {'nv_id': n['id'], 'nam': nam, 'so': so, 'ly_do': ly_do, 'boi': boi, 'luc': N.gio().isoformat()})
    nen.nhat_ky(boi, 'Cộng trừ phép', f"{n['ten']}: {'+' if so > 0 else ''}{_so(so)} ngày phép năm {nam}")
