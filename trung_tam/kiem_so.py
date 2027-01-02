"""Màn Số liệu ở Quản trị (#kiem-so): gom kết quả kiểm của từng dự án (/noi-bo/kiem-so) và chạy các phép riêng của Trung tâm (kiem_so_phep.py, so giữa các nơi ở kiem_so_khop.py).
Xong lượt thì chỗ lệch thành việc chờ duyệt và lưu số dòng theo ngày (kiem_so_viec.py).
Phép của dự án: chỉ số đếm, muốn xem dòng thì sang dự án. Phép của Trung tâm: chạy nền mỗi ngày sau GIO_CHAY giờ hoặc khi bấm Kiểm lại, kết quả giữ trong bảng rieng.
Lãnh đạo chỉ thấy dự án của mình; không trả số tiền lương nào, kể cả cho người được xem lương."""
import datetime as dt
import json
import logging
import re
import threading
import time

from . import du_an, nen, phan_luong, tai_khoan
from . import kiem_so_khop, kiem_so_viec as V  # noqa: F401 - kiem_so_khop tự khai phép vào P.SO
from . import kiem_so_phep as P
from .nen import Loi, bay_gio, chuoi, ghi, hom_nay, lui_ngay, nhat_ky, route

CHO, NHO = 6, 20            # giây chờ mỗi dự án; giây nhớ số của dự án
GIO_CHAY, TOI_DA, MOI_TRANG, HAN_BO = 3, 500, 20, 90
CHO_DA, SAU_DEM = 60, 30  # giây chờ dự án kiểm xong mới lập việc; phút sau GIO_CHAY thì lập việc của lượt đêm, lúc đó dự án nào cũng đã kiểm
KHOA_KQ, KHOA_BO, KHOA_LUOT = 'kiem_so_kq', 'kiem_so_bo', 'kiem_so_luot'
HONG = 'Phép này đang hỏng, chưa kiểm được. Lỗi đã ghi vào sổ lỗi'
_dang, _nen, _kho = threading.Lock(), {}, {}


# ---------- Số của các dự án ----------
def _hoi(ma):
    if ma in _kho and _kho[ma][0] > time.monotonic():
        return _kho[ma][1]
    try:
        kq = du_an.goi(ma, 'GET', '/noi-bo/kiem-so', cho=CHO)
    except Loi as e:
        raise Loi('Dự án đang chạy bản cũ, chưa có phần này. Mở lại dự án để dùng bản mới', 404) if e.code == 404 else e
    if not isinstance(kq, dict) or not isinstance(kq.get('ds'), list):
        raise Loi('Dự án trả số chưa đúng dạng', 502)
    _kho[ma] = (time.monotonic() + (1 if kq.get('dang') else NHO), kq)
    return kq


def _hoi_het(cac_ma, hoi=None):
    """{mã: kết quả hoặc câu báo lỗi (chữ)}, hỏi cùng lúc nên lâu bằng dự án chậm nhất."""
    return phan_luong.hoi(cac_ma, hoi or _hoi, CHO, 'Kiểm tra dữ liệu')


# ---------- Phép riêng của Trung tâm: chạy, lưu ----------
def _doc(khoa):
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (khoa,)).fetchone()
    return json.loads(r[0]) if r else {}


def _ghi(c, khoa, v):
    c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (khoa, json.dumps(v, ensure_ascii=False)))


def _dau(r):
    """Dấu để biết dòng đã đổi. Số ngày tự nhích mỗi hôm thì không tính là đổi."""
    return re.sub(r'\d+ (giờ|ngày|tháng)', '', r['ct'])


def _tinh(p, cu):
    luc = bay_gio()
    try:
        kq = p.ham()
        ds, loi_da = kq if isinstance(kq, tuple) else (kq, {})
        if len({r['khoa'] for r in ds}) != len(ds):
            raise ValueError('khóa dòng bị trùng')
        ds = [{'da': '', 'duong': p.duong, **r, 'lan_dau': cu.get(r['khoa'], luc)} for r in ds]
        return {'tt': 'xong', 'luc': luc, 'loi': '', 'loi_da': loi_da, 'ds': ds[:TOI_DA], 'du': max(0, len(ds) - TOI_DA)}
    except P.ChuaNguon as e:
        return {'tt': 'chua_nguon', 'luc': luc, 'loi': str(e), 'loi_da': {}, 'ds': []}
    except Exception as e:  # noqa: BLE001  chỉ ghi loại lỗi và chỗ hỏng: câu lỗi có thể chứa tên người
        tb = e.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        logging.error('Kiểm tra dữ liệu, phép %s hỏng: %s ở %s:%s', p.ma, type(e).__name__, tb.tb_frame.f_code.co_name, tb.tb_lineno)
        return {'tt': 'hong', 'luc': luc, 'loi': HONG, 'loi_da': {}, 'ds': []}


def _con_lech(kq, bo):
    """{mã phép: các dòng chưa ai ghi là đúng}."""
    nay = hom_nay()
    return {ma: [d for d in kq[ma]['ds'] if not ((b := bo.get(ma, {}).get(d['khoa'])) and b['dau'] == _dau(d) and b['den'] >= nay)] for ma in P.SO if kq.get(ma, {}).get('tt') == 'xong'}


def sau_luot():
    """Chờ các dự án kiểm xong rồi lập việc, lưu lịch sử. Hỏi dự án xong hết mới ghi. Hỏng ở đây thì kết quả kiểm vẫn còn nguyên."""
    try:
        ten = {d['ma']: d['ten'] for d in P._dang_bat()}
        het = time.monotonic() + CHO_DA
        while True:
            _kho.clear()
            so = _hoi_het(list(ten))
            if time.monotonic() > het or not any(not isinstance(s, str) and s.get('dang') for s in so.values()):
                break
            time.sleep(2)
        kq = _doc(KHOA_KQ)
        V.sau_luot(_con_lech(kq, _doc(KHOA_BO)), kq, so, ten, _dau)
        with ghi() as c:
            _ghi(c, KHOA_LUOT, bay_gio())
    except Exception:
        logging.exception('Kiểm tra dữ liệu, lập việc')


def chay(dem=False):
    """Chạy mọi phép, lần lượt. Đang có lượt khác thì thôi. dem: lượt đêm, việc lập sau ở _vong."""
    if not _dang.acquire(blocking=False):
        return False
    try:
        _nen.update(xong=0, tong=len(P.SO))
        cu, moi = _doc(KHOA_KQ), {}
        for ma, p in P.SO.items():
            moi[ma] = _tinh(p, {r['khoa']: r['lan_dau'] for r in cu.get(ma, {}).get('ds', [])})
            _nen['xong'] += 1
        with ghi() as c:
            _ghi(c, KHOA_KQ, moi)
        if not dem:
            sau_luot()
        return True
    finally:
        _nen.clear()
        _dang.release()


def chay_nen():
    if not _dang.locked():
        _nen.update(xong=0, tong=len(P.SO))  # màn hỏi lại ngay sau đó phải thấy là đang kiểm
        threading.Thread(target=chay, daemon=True, name='kiem-so').start()


def _vong():
    time.sleep(150)  # vừa mở máy: chờ các dự án lên đủ
    while True:
        try:
            moc, moc_viec = (dt.datetime.now().replace(hour=GIO_CHAY, minute=m, second=0).isoformat(timespec='seconds') for m in (0, SAU_DEM))
            if bay_gio() >= moc and max((r['luc'] for r in _doc(KHOA_KQ).values()), default='') < moc:
                chay(True)
            if bay_gio() >= moc_viec and (_doc(KHOA_LUOT) or '') < moc_viec:
                sau_luot()
        except Exception:
            logging.exception('Kiểm tra dữ liệu, lượt đêm')
        nen.nghi(600)


def khoi_tao():
    threading.Thread(target=_vong, daemon=True, name='kiem-so-dem').start()


# ---------- Lọc theo người xem ----------
def _cua(x):
    """Dự án đang bật mà người này được xem."""
    return [d for d in du_an.danh_sach() if d['bat'] and d['trang_thai'] != 'thieu' and (x.la('chu') or tai_khoan.la_thanh_vien(x.user['id'], d['ma']))]


def _phep(x, ma):
    p = P.SO.get(ma) if isinstance(ma, str) else None
    if not p or p.chu and not x.la('chu'):  # không có và không được xem trả như nhau
        raise Loi('Không tìm thấy phép kiểm này', 404)
    return p


def _dong(x, r, da, bo):
    """(các dòng người này thấy, các dòng đang bỏ qua). Dòng không thuộc dự án nào thì ai vào được màn cũng thấy; dòng 'tt' chỉ Chủ hệ thống."""
    nay, con, qua = hom_nay(), [], []
    for d in r['ds']:
        if d['da'] and d['da'] not in da and not x.la('chu'):
            continue
        b = bo.get(d['khoa'])
        (qua if b and b['dau'] == _dau(d) and b['den'] >= nay else con).append(d)
    return con, qua


def _gon(x, p, r, da, bo):
    """Một phép của Trung tâm, cùng dạng với phép của dự án."""
    o = {'ma': p.ma, 'ten': p.ten, 'nhom': p.nhom, 'muc': p.muc, 'vi_sao': p.vi_sao, 'cach_sua': p.cach_sua, 'duong': p.duong, 'tien': None, 'so': None, 'bo': 0, 'luc': '', 'loi': '', 'tt': 'hong'}
    if not r:
        return o
    o |= {'luc': r['luc'], 'loi': r['loi']}
    if r['tt'] != 'xong':
        return o | {'tt': r['tt']}
    con, qua = _dong(x, r, da, bo)
    hut = ', '.join(da[m] for m in r['loi_da'] if m in da)
    if hut:
        o['loi'] = 'Chưa đọc được: ' + hut
    if not con and hut:
        return o
    if hut:
        o['vi_sao'] += f' Chưa đọc được {hut}, có thể còn thiếu dòng.'
    du = r.get('du', 0) if x.la('chu') else 0  # phần quá TOI_DA không lưu từng dòng
    return o | {'tt': 'co' if con else 'dat', 'so': len(con) + du, 'tien': 0, 'bo': len(qua), 'con_nua': bool(du)}


# ---------- API ----------
@route('GET', '/tt/api/kiem-so', vai=('lanh_dao',))
def tom_tat(x):
    """Dạng cũ giữ nguyên; thêm goc, viec, lich_su (kiem_so_viec.cho_man) và logo của từng dự án."""
    cua, kq, bo = _cua(x), _doc(KHOA_KQ), _doc(KHOA_BO)
    ten, so = {d['ma']: d['ten'] for d in cua}, _hoi_het([d['ma'] for d in cua])
    vao = {d['ma'] for d in tai_khoan.du_an_cua(x.user['id'])}
    if not kq:
        chay_nen()
    ds = [_gon(x, p, kq.get(p.ma), ten, bo.get(p.ma, {})) for p in P.SO.values() if x.la('chu') or not p.chu]
    da = []
    for ma, t in ten.items():
        s = so[ma]
        da.append({'ma': ma, 'ten': t, 'logo': f'/tt/logo/{ma}' if du_an.logo(ma) else '', 'loi': s if isinstance(s, str) else '', 'luc': '' if isinstance(s, str) else s.get('luc') or ''})
        if not isinstance(s, str):
            ds += [{**{k: r.get(k) for k in ('ma', 'ten', 'nhom', 'muc', 'tt', 'so', 'tien', 'loi', 'vi_sao', 'cach_sua')}, 'da': ma, 'ten_da': t, 'vao': ma in vao, 'luc': s.get('luc') or ''} for r in s['ds']]
    dang = dict(_nen)
    cho = not kq or any(not isinstance(s, str) and s.get('dang') for s in so.values())  # dự án còn đang kiểm
    thay = {p.ma: _dong(x, kq[p.ma], ten, bo.get(p.ma, {}))[0] for p in P.SO.values() if kq.get(p.ma, {}).get('tt') == 'xong' and (x.la('chu') or not p.chu)}
    return {**V.cho_man(x, ten, thay), 'ds': ds, 'du_an': da, 'luc': max((r['luc'] for r in kq.values()), default=''), 'dang': dang if dang.get('tong') else {'xong': 0, 'tong': 0} if cho else None, 'duoc_bo': True, 'han_bo': HAN_BO}


@route('GET', '/tt/api/kiem-so/dong', vai=('lanh_dao',))
def dong(x):
    p = _phep(x, x.q.get('ma'))
    try:
        trang = min(1000, max(1, int(x.q.get('trang') or 1)))
    except ValueError:
        raise Loi('Số trang chưa đúng') from None
    r, bo, xem_bo = _doc(KHOA_KQ).get(p.ma), _doc(KHOA_BO).get(p.ma, {}), x.q.get('bo') == '1'
    ds = _dong(x, r, {d['ma'] for d in _cua(x)}, bo)[xem_bo] if r else []
    cat = [{**{k: d[k] for k in ('khoa', 'ten', 'ct', 'duong', 'lan_dau')}, 'tien': 0} for d in ds[(trang - 1) * MOI_TRANG:trang * MOI_TRANG]]
    if xem_bo and cat:
        ten = dict(x.db.execute('SELECT id,ten FROM tai_khoan').fetchall())
        for d in cat:
            b = bo[d['khoa']]
            d.update(bo_ly_do=b['ly_do'], bo_luc=b['luc'], bo_den=b['den'], bo_boi=ten.get(b['boi'], ''))
    return {'ma': p.ma, 'ds': cat, 'tong': len(ds), 'trang': trang, 'moi_trang': MOI_TRANG}


@route('POST', '/tt/api/kiem-so/chay', vai=('lanh_dao',))
def chay_lai(x):
    """Kiểm lại phần chung và mọi dự án người này xem được. Dự án không trả lời thì màn đã có dòng báo riêng."""
    _hoi_het([d['ma'] for d in _cua(x)], lambda ma: du_an.goi(ma, 'POST', '/noi-bo/kiem-so', {}, cho=CHO))
    _kho.clear()
    chay_nen()  # sau khi dự án đã nhận lệnh, để lúc lập việc thấy dự án nào còn đang kiểm
    return {'ok': True}


def _tim(x, bo):
    """(phép, dòng) người này được đụng tới; bo: tìm trong các dòng đang bỏ qua."""
    p, khoa = _phep(x, x.body.get('ma')), chuoi(x.body.get('khoa'), 200)
    r = _doc(KHOA_KQ).get(p.ma)
    ds = _dong(x, r, {d['ma'] for d in _cua(x)}, _doc(KHOA_BO).get(p.ma, {}))[bo] if r else []
    d = next((d for d in ds if d['khoa'] == khoa), None)
    if not d:
        raise Loi('Dòng này không còn ở đây. Tải lại rồi xem lại', 409)
    return p, d


@route('POST', '/tt/api/kiem-so/bo', vai=('lanh_dao',))
def bo_qua(x):
    (p, d), ly_do = _tim(x, False), chuoi(x.body.get('ly_do'), 300)
    if len(ly_do) < 3:
        raise Loi('Ghi lý do vì sao dòng này là đúng')
    den = lui_ngay(-HAN_BO)[:10]
    with ghi() as c:
        het, nay = _doc(KHOA_BO), hom_nay()
        het = {m: {k: b for k, b in v.items() if b['den'] >= nay} for m, v in het.items()}  # hết hạn thì bỏ, khỏi phình
        het.setdefault(p.ma, {})[d['khoa']] = {'dau': _dau(d), 'ly_do': ly_do, 'boi': x.user['id'], 'luc': bay_gio(), 'den': den}
        _ghi(c, KHOA_BO, het)
        nhat_ky(x.user['id'], 'Bỏ qua cảnh báo dữ liệu', f"{p.ten}: {d['ten']}. Lý do: {ly_do}", d['da'] or None)
    return {'ok': True, 'den': den}


@route('POST', '/tt/api/kiem-so/bo-lai', vai=('lanh_dao',))
def bo_lai(x):
    p, d = _tim(x, True)
    with ghi() as c:
        het = _doc(KHOA_BO)
        het.get(p.ma, {}).pop(d['khoa'], None)
        _ghi(c, KHOA_BO, het)
        nhat_ky(x.user['id'], 'Báo lại cảnh báo dữ liệu', f"{p.ten}: {d['ten']}", d['da'] or None)
    return {'ok': True}
