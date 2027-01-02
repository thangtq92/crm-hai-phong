"""Màn Số liệu ở Quản trị (#kiem-so): gom kết quả kiểm của từng dự án (/noi-bo/kiem-so) và chạy các phép riêng của Trung tâm (kiem_so_phep.py, so giữa các nơi ở kiem_so_khop.py).
Xong lượt thì chỗ lệch thành việc chờ duyệt (kiem_so_viec.py) và lưu số dòng theo ngày (kiem_so_su.py).
Phép so giữa các nơi: lệch mới thấy thì ghi đang chờ đồng bộ (cho), còn nguyên qua CHO_DB phút và hai lượt mới tính là sai. Còn lệch nào chỉ chờ lượt hai thì _vong tự hỏi lại đúng chỗ đó một lần (kiem_so_hai.py).
Phép của dự án: chỉ số đếm, muốn xem dòng thì sang dự án. Phép của Trung tâm: chạy nền mỗi ngày sau GIO_CHAY giờ hoặc khi bấm Kiểm lại, kết quả giữ trong bảng rieng.
Lãnh đạo chỉ thấy dự án của mình; không trả số tiền lương nào, kể cả cho người được xem lương."""
import datetime as dt
import json
import logging
import re
import threading
import time

from . import du_an, nen, phan_luong, tai_khoan
from . import goi_thue, kiem_so_hai as H, kiem_so_khop as KH, kiem_so_nho as N, kiem_so_su as SU, kiem_so_viec as V  # kiem_so_khop tự khai phép vào P.SO
from . import kiem_so_phep as P
from .nen import Loi, bay_gio, chuoi, ghi, hom_nay, lui_ngay, nhat_ky, route

CHO, NHO = 6, 20            # giây chờ mỗi dự án; giây nhớ số của dự án
GIO_CHAY, TOI_DA, MOI_TRANG, HAN_BO = 3, 500, 20, 90
CHO_DA, SAU_DEM = 60, 30  # giây chờ dự án kiểm xong mới lập việc; phút sau GIO_CHAY thì lập việc của lượt đêm, lúc đó dự án nào cũng đã kiểm
KHOA_KQ, KHOA_BO, KHOA_LUOT = N.KHOA_KQ, 'kiem_so_bo', 'kiem_so_luot'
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
_doc = N.doc


def _ghi(c, khoa, v):
    c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (khoa, json.dumps(v, ensure_ascii=False)))


def _dau(r):
    """Dấu để biết dòng đã đổi. Số ngày tự nhích mỗi hôm thì không tính là đổi."""
    return re.sub(r'\d+ (giờ|ngày|tháng)', '', r['ct'])


def _tinh(p, truoc, chi=None):
    """Kết quả một phép. chi: chỉ hỏi các dự án này, phép so giữa các nơi mới có. bang: {mã dự án: [ngày đã so lại và bằng nhau]}; o: xem N.theo_doi; du, du_da: số dòng quá TOI_DA không lưu từng dòng, du_da {mã dự án: [lệch, đang chờ]}."""
    luc, so_khop = bay_gio(), p.nhom == 'khop'
    cu, rong = truoc.get('o', {}), {'luc': luc, 'loi_da': {}, 'bang': {}, 'ds': [], 'du': 0, 'du_da': {}}
    try:
        kq = p.ham(chi) if chi else p.ham()
        ds, loi_da, bang = (*kq, {})[:3] if isinstance(kq, tuple) else (kq, {}, {})
        if len({r['khoa'] for r in ds}) != len(ds):
            raise ValueError('khóa dòng bị trùng')
        o = N.theo_doi(cu, ds, bang, luc) if so_khop else {}
        lan = {k: v[2] for k, v in o.items()} or {r['khoa']: r['lan_dau'] for r in truoc.get('ds', [])}
        ds = [{'da': '', 'duong': p.duong, **r, 'lan_dau': lan.get(r['khoa'], luc)} | ({'cho': True} if so_khop and o[r['khoa']][3] == 1 else {}) for r in ds]
        ds.sort(key=lambda r: 'cho' in r)
        du_da = {}
        for r in ds[TOI_DA:]:
            du_da.setdefault(r['da'], [0, 0])['cho' in r] += 1
        return rong | {'tt': 'xong', 'loi': '', 'loi_da': loi_da, 'bang': bang, 'ds': ds[:TOI_DA], 'du': max(0, len(ds) - TOI_DA), 'du_da': du_da} | ({'o': o} if so_khop else {})
    except P.ChuaNguon as e:
        kq = {'tt': 'chua_nguon', 'loi': str(e)}
    except Exception as e:  # noqa: BLE001  chỉ ghi loại lỗi và chỗ hỏng: câu lỗi có thể chứa tên người
        tb = e.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        logging.error('Kiểm tra dữ liệu, phép %s hỏng: %s ở %s:%s', p.ma, type(e).__name__, tb.tb_frame.f_code.co_name, tb.tb_lineno)
        kq = {'tt': 'hong', 'loi': HONG}
    return rong | kq | ({'o': N.theo_doi(cu, [], {}, luc)} if so_khop else {})


def _tinh_lai(p, cu, chi):
    """Hỏi lại riêng các dự án trong chi. Lượt trước quá TOI_DA dòng thì không còn đủ từng dòng để ghép, phải hỏi cả phép."""
    if cu['du']:
        return _tinh(p, cu)
    return H.gop(cu, _tinh(p, cu | {'o': {k: v for k, v in cu['o'].items() if v[0] in chi}}, chi), chi)


def _dang_bo(kq, bo):
    """{mã phép: {khóa dòng: lúc có người ghi dòng này đúng}}, chỉ dòng chưa đổi số và còn hạn."""
    nay = hom_nay()
    return {ma: {d['khoa']: b['luc'] for d in kq[ma]['ds'] if (b := bo.get(ma, {}).get(d['khoa'])) and b['dau'] == _dau(d) and b['den'] >= nay} for ma in P.SO if ma in kq and ma in bo}


def sau_luot(chi=None):
    """Chờ các dự án kiểm xong rồi lập việc, lưu lịch sử. Hỏi dự án xong hết mới ghi. Hỏng ở đây thì kết quả kiểm vẫn còn nguyên.
    chi: lượt hai, chỉ hỏi các dự án này; việc và số của phép ở dự án khác giữ như lượt trước."""
    try:
        ten = {d['ma']: d['ten'] for d in P._dang_bat()}
        het = time.monotonic() + CHO_DA
        while True:
            _kho.clear()
            so = _hoi_het([ma for ma in ten if chi is None or ma in chi])
            if time.monotonic() > het or not any(not isinstance(s, str) and s.get('dang') for s in so.values()):
                break
            time.sleep(2)
        kq = N.doc_kq()
        dang_bo = _dang_bo(kq, _doc(KHOA_BO))
        SU.luu_ngay(kq, dang_bo, so, chi)
        if not goi_thue.LA_KHACH:  # máy chủ của khách thuê không có Duyệt việc
            V.dua_viec(kq, dang_bo, so, ten, chi)
        if chi is None:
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
        cu, moi = N.doc_kq(), {}
        for ma, p in P.SO.items():
            moi[ma] = _tinh(p, cu.get(ma, {}))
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


def _kiem_lai_dong_loat(cac_ma):
    """Bảo các dự án kiểm lại, không chờ kiểm xong."""
    _hoi_het(cac_ma, lambda ma: du_an.goi(ma, 'POST', '/noi-bo/kiem-so', {}, cho=CHO))
    _kho.clear()


def kiem_luot_hai():
    """Còn lệch chỉ chờ lượt hai mà đã đủ CHO_DB phút thì hỏi lại đúng dự án, đúng phép đó một lần, khỏi đợi tới đêm sau. Trả có chạy hay không."""
    if not _dang.acquire(blocking=False):
        return False
    try:
        phep, da = H.den_han({d['ma'] for d in P._dang_bat()})
        if not phep and not da:
            return False
        _nen.update(xong=0, tong=len(phep))
        if da:
            _kiem_lai_dong_loat(sorted(da))
        kq = N.doc_kq()
        for ma, chi in phep.items():
            kq[ma] = _tinh_lai(P.SO[ma], kq[ma], chi)
            _nen['xong'] += 1
        if phep:
            with ghi() as c:
                _ghi(c, KHOA_KQ, kq)
        sau_luot(da)
        return True
    finally:
        _nen.clear()
        _dang.release()


def _vong():
    time.sleep(150)  # vừa mở máy: chờ các dự án lên đủ
    while True:
        try:
            moc, moc_viec = (dt.datetime.now().replace(hour=GIO_CHAY, minute=m, second=0).isoformat(timespec='seconds') for m in (0, SAU_DEM))
            if bay_gio() >= moc and max((r['luc'] for r in N.doc_kq().values()), default='') < moc:
                chay(True)
            if bay_gio() >= moc_viec and (_doc(KHOA_LUOT) or '') < moc_viec:
                sau_luot()
            kiem_luot_hai()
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
    het, qua = _dong(x, r, da, bo)
    con = [d for d in het if not d.get('cho')]
    du = [v for m, v in r.get('du_da', {}).items() if x.la('chu') or not m or m in da]  # phần quá TOI_DA không lưu từng dòng
    so, cho = len(con) + sum(v[0] for v in du), len(het) - len(con) + sum(v[1] for v in du)
    tron = ', '.join(da[m] for m, ly in r['loi_da'].items() if m in da and ly == N.TRON_HAN)  # vẫn đọc được, chỉ là số cũ chưa lấy lại
    hut = ', '.join(da[m] for m, ly in r['loi_da'].items() if m in da and ly != N.TRON_HAN)
    o['loi'] = '. '.join(c for c in (hut and 'Chưa đọc được: ' + hut, tron and 'Lượt lấy trọn số đang quá hạn: ' + tron) if c)
    if not so and not cho and o['loi']:
        return o
    if hut:
        o['vi_sao'] += f' Chưa đọc được {hut}, có thể còn thiếu dòng.'
    if tron:
        o['vi_sao'] += f' Lượt lấy trọn số của {tron} đang quá hạn, số cũ có thể sai.'
    return o | {'tt': 'co' if so else 'cho' if cho else 'dat', 'so': so, 'cho': cho, 'tien': 0, 'bo': len(qua), 'con_nua': bool(du)}


# ---------- API ----------
@route('GET', '/tt/api/kiem-so', vai=('lanh_dao',))
def tom_tat(x):
    """Dạng cũ giữ nguyên; thêm goc, viec, chua_viec, lich_su (kiem_so_su.cho_man), pham_vi, tao_viec, logo của từng dự án, và với phép so giữa các nơi: tt 'cho', cho (số dòng đang chờ đồng bộ, không cộng vào so)."""
    cua, kq, bo = _cua(x), N.doc_kq(), _doc(KHOA_BO)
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
    return {**SU.cho_man(x, ten, thay), 'pham_vi': KH.pham_vi(), 'tao_viec': not goi_thue.LA_KHACH, 'ds': ds, 'du_an': da, 'luc': max((r['luc'] for r in kq.values()), default=''), 'dang': dang if dang.get('tong') else {'xong': 0, 'tong': 0} if cho else None, 'duoc_bo': True, 'han_bo': HAN_BO}


@route('GET', '/tt/api/kiem-so/dong', vai=('lanh_dao',))
def dong(x):
    p = _phep(x, x.q.get('ma'))
    try:
        trang = min(1000, max(1, int(x.q.get('trang') or 1)))
    except ValueError:
        raise Loi('Số trang chưa đúng') from None
    r, bo, xem_bo = N.doc_kq().get(p.ma), _doc(KHOA_BO).get(p.ma, {}), x.q.get('bo') == '1'
    ds = _dong(x, r, {d['ma'] for d in _cua(x)}, bo)[xem_bo] if r else []
    cat = [{**{k: d[k] for k in ('khoa', 'ten', 'ct', 'duong', 'lan_dau')}, 'cho': bool(d.get('cho')), 'tien': 0} for d in ds[(trang - 1) * MOI_TRANG:trang * MOI_TRANG]]
    if xem_bo and cat:
        ten = dict(x.db.execute('SELECT id,ten FROM tai_khoan').fetchall())
        for d in cat:
            b = bo[d['khoa']]
            d.update(bo_ly_do=b['ly_do'], bo_luc=b['luc'], bo_den=b['den'], bo_boi=ten.get(b['boi'], ''))
    return {'ma': p.ma, 'ds': cat, 'tong': len(ds), 'trang': trang, 'moi_trang': MOI_TRANG}


@route('POST', '/tt/api/kiem-so/chay', vai=('lanh_dao',))
def chay_lai(x):
    """Kiểm lại phần chung và mọi dự án người này xem được. Dự án không trả lời thì màn đã có dòng báo riêng."""
    _kiem_lai_dong_loat([d['ma'] for d in _cua(x)])
    chay_nen()  # sau khi dự án đã nhận lệnh, để lúc lập việc thấy dự án nào còn đang kiểm
    return {'ok': True}


def _tim(x, bo):
    """(phép, dòng) người này được đụng tới; bo: tìm trong các dòng đang bỏ qua."""
    p, khoa = _phep(x, x.body.get('ma')), chuoi(x.body.get('khoa'), 200)
    r = N.doc_kq().get(p.ma)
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
