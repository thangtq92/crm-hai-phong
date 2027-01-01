"""API báo cáo Xuất nhập tồn: đầu kỳ, vào, ra, cuối kỳ của từng mẫu, hỏi thẳng POS Cake lúc xem rồi so cuối kỳ với tồn CRM đang giữ. Chỉ đọc, không trả giá vốn.

Số xuất giữ dấu âm như POS Cake, nên trên mỗi dòng: đầu kỳ + các cột ở giữa = cuối kỳ.
"""
import datetime as dt
import logging
import math
import threading
import time
from contextlib import contextmanager

from . import core
from .api_pos_kho import _goi_kho, _ten_kho, _tinh_hinh, _trang, _xep_size, gop_dong
from .api_san_pham import XEM
from .core import Loi, bo_dau, chuoi, doc_int, doc_ngay, ngoai_khoa, route, rows
from .nguon import cau_hinh, ghi_cau_hinh, lay_khoa, pancake as pc, pk_kho

GOC = '/api/pos/kho/xnt'
TOI_DA = 92          # ngày mỗi lần xem
CHO_MAN = 11         # giây: màn hình chờ tối đa 15 giây
GIU, GIU_CU, GIU_LOI = 60, 600, 30  # giây giữ số trong bộ nhớ: kỳ có hôm nay, kỳ đã qua, lỗi về khóa
SO_GIU = 120         # số lượt đọc giữ trong bộ nhớ
LECH_TOI_DA = 200    # số dòng lệch trả về màn hình
LOAI = {'that': ('actual', 'that'), 'ban': ('remain', 'ban')}  # tên ở POS Cake, cột trong pos_ton

# Cột trên bảng <- các ô của POS Cake. "khac" là phần còn lại của tổng nhập, tổng xuất (gồm purchase_export), tính ở _doc
GIUA = {'nhap': ('purchase_import',), 'hoan': ('return_import',), 'ban': ('sell_export',), 'vao': ('transfer_import',), 'ra': ('transfer_export',), 'kiem': ('stocktaking_import', 'stocktaking_export')}
DONG = (*GIUA, 'khac')
COT = ('dau', *DONG, 'cuoi')

_nho, _mot = {}, threading.Lock()  # (cửa hàng, kho, từ, đến, loại) -> (lúc hỏi theo đồng hồ chạy, lúc hỏi theo giờ, số | LoiPancake)
_cho_lay = threading.Lock()


# ---------- Hỏi POS Cake ----------
def _gon(n):
    n = round(n, 3)
    return int(n) if n == int(n) else n


def _so(r, k):
    """Thiếu ô hay ô không phải số thì báo lỗi: coi là 0 sẽ ra báo cáo sai mà trông vẫn đúng."""
    try:
        n = float(r[k])
        if math.isfinite(n):
            return n
    except (KeyError, TypeError, ValueError):
        pass
    raise pc.LoiPancake('POS Cake trả về báo cáo kho không đọc được')


def _doc(r):
    s = {c: sum(_so(r, k) for k in o) for c, o in GIUA.items()}
    tong = _so(r, 'total_import') + _so(r, 'total_export')
    return {k: _gon(v) for k, v in {'dau': _so(r, 'begin_inventory'), **s, 'khac': tong - sum(s.values()), 'cuoi': _so(r, 'end_inventory')}.items()}


class _Kem:
    """Goi kèm sẵn bộ lọc, để dùng lại cách đọc trọn các trang của pk_kho."""
    def __init__(self, goi, q):
        self.goi, self.q = goi, q

    def get(self, duong, **q):
        return self.goi.get(duong, **q, **self.q)


def _moc(ngay, gio):
    return int(dt.datetime.combine(dt.date.fromisoformat(ngay), gio, pc.VN).timestamp())


def _con_dung(k, den_nay, luc_crm):
    """Lượt đọc còn dùng được. CRM vừa lấy lại tồn thì hỏi lại POS Cake, để hai bên so ở cùng một lúc."""
    g = _nho.get(k)
    if not g:
        return None
    han = GIU_LOI if isinstance(g[2], pc.LoiPancake) else GIU if den_nay else GIU_CU
    return g if time.monotonic() - g[0] < han and not (den_nay and g[1] < luc_crm) else None


def _hoi(khoa, shop, kho, tu, den, loai, den_nay, luc_crm):
    """({kho: {mẫu: số}}, lúc hỏi sớm nhất). Gọi khi không giữ khóa. Kho nào đọc xong là giữ lại ngay: hết giờ giữa chừng thì lần sau đọc tiếp."""
    het, kq, luc = time.monotonic() + CHO_MAN, {}, []
    if not _mot.acquire(timeout=CHO_MAN):
        raise pc.LoiPancake('Đang có nhiều người xem báo cáo này. Thử lại sau ít giây', tam=True)
    try:
        goi = pc.Goi(khoa, max(het - time.monotonic(), .1))
        for w in kho:
            k = (shop, w, tu, den, loai)
            g = _con_dung(k, den_nay, luc_crm)
            if not g:
                bat_dau = time.monotonic(), core.bay_gio()
                try:
                    ds = pk_kho._tron(_Kem(goi, {'start_date': _moc(tu, dt.time()), 'end_date': _moc(den, dt.time(23, 59, 59)), 'type': LOAI[loai][0], 'warehouse_ids[]': w}), f'/shops/{shop}/inventory_analytics/inventory', 'page')
                    g = (*bat_dau, {str(r['id'])[:80]: _doc(r) for r in ds})
                except pc.LoiPancake as e:
                    if not e.khoa:
                        raise
                    g = (*bat_dau, e)  # hỏi dồn bằng khóa sai thì POS Cake khóa tạm cả các phần khác
                _nho.pop(k, None)
                _nho[k] = g
                while len(_nho) > SO_GIU:
                    del _nho[next(iter(_nho))]
            if isinstance(g[2], pc.LoiPancake):
                raise g[2]
            kq[w] = g[2]
            luc.append(g[1])
    finally:
        _mot.release()
    return kq, min(luc)


@contextmanager
def _ngoai_khoa(db):
    """Nhả mọi thứ đang giữ trong lúc chờ mạng. Lượt đọc không giữ khóa ghi nhưng giữ một chỗ đọc và một ảnh dữ liệu cũ."""
    if not isinstance(db, core.KetNoiDoc):
        with ngoai_khoa():
            yield
        return
    db.rollback()
    core._luot_doc.release()
    try:
        yield
    finally:
        core._luot_doc.acquire()
        db.execute('BEGIN')


def _loi_chu(e):
    return 'Khóa POS Cake chưa được xem báo cáo kho. Vào POS Cake cấp quyền xem kho, tồn kho cho khóa API rồi tải lại' if e.khoa and 'thiếu quyền' in e.msg else e.msg


# ---------- Gom số ----------
def _cong(ds):
    return {k: _gon(sum(s[k] for s in ds)) for k in COT}


def _dong_kho(s):
    return any(s[k] for k in DONG)


def _ten_bt(b):
    return ', '.join(t for t in (b['mau'], b['khac'], b['size']) if t)


def _so_sanh(db, pos, bt, loai, luc_crm, ten_kho, ten_sp):
    """Cuối kỳ ở POS Cake so với tồn CRM đang giữ, từng mẫu ở từng kho. Mẫu, kho mà khóa không được xem số thì không so."""
    cot, ton, chung = LOAI[loai][1], {}, set()
    for r in db.execute(f'SELECT bt,kho,{cot} n,an FROM pos_ton'):
        ton[r['bt'], r['kho']] = None if r['an'] else r['n']
        if not r['kho']:
            chung.add(r['bt'])  # POS Cake chỉ cho CRM số chung của mẫu này
    ds, da_so = [], 0
    for w, cac in pos.items():
        for i, b in bt.items():
            crm, p = ton.get((i, w), 0), cac.get(i)
            if crm is None or i in chung:
                continue
            da_so += 1
            if (pc.so(p['cuoi']) if p else 0) != crm:
                ds.append({'ten': ten_sp(b), 'ma': b['ma'], 'bt': _ten_bt(b), 'kho': _goi_kho(w, ten_kho), 'pos': p['cuoi'] if p else None, 'crm': crm})
    ds.sort(key=lambda r: (-abs((r['pos'] or 0) - r['crm']), bo_dau(r['ten']), r['bt'], r['kho']))
    return {'luc': luc_crm, 'da_so': da_so, 'so': len(ds), 'ds': ds[:LECH_TOI_DA]}


def _doc_loc(x):
    nay = dt.datetime.now(pc.VN).date().isoformat()
    den = doc_ngay(x.q.get('den') or nay, 'Đến ngày')
    tu = doc_ngay(x.q.get('tu') or den, 'Từ ngày')
    if den > nay:
        raise Loi('Đến ngày không được quá hôm nay')
    if tu > den:
        raise Loi('Từ ngày phải trước đến ngày')
    if (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days >= TOI_DA:
        raise Loi(f'Báo cáo này xem tối đa {TOI_DA} ngày một lần')
    loai, xem = x.q.get('loai') or 'that', x.q.get('xem') or 'dong'
    if loai not in LOAI or xem not in ('dong', 'het'):
        raise Loi('Cách xem chưa đúng')
    return tu, den, den == nay, loai, xem


@route('GET', GOC, quyen=XEM)
def xnt(x):
    """tu, den, kho (trống = mọi kho), loai: that | ban, xem: dong (có biến động) | het, q, trang, moi_trang.
    so: cả kho đang chọn; tong_cong: mọi sản phẩm khớp bộ lọc, không riêng trang đang xem."""
    db, (tu, den, den_nay, loai, xem) = x.db, _doc_loc(x)
    tt, _ = _tinh_hinh(db)
    ch, khoa, luc_crm = cau_hinh(db, pc.NGUON), lay_khoa(pc.NGUON), tt['luc']
    kq = {'bat': tt['bat'] and bool(khoa), 'co': tt['co'], 'loi': '', 'tu': tu, 'den': den, 'loai': loai, 'xem': xem, 'luc': '', 'kho': [], 'chon': '', 'tong': 0, 'trang': 1, 'ds': []}
    if not kq['bat'] or not kq['co']:
        return {**kq, 'co': False, 'loi': tt['loi'] if kq['bat'] else ''}
    ten_kho = _ten_kho(db)
    kho = sorted((r[0] for r in db.execute("SELECT id FROM pos_kho UNION SELECT kho FROM pos_ton WHERE kho<>''")), key=lambda k: (_goi_kho(k, ten_kho), k))
    kq['kho'] = [{'id': k, 'ten': _goi_kho(k, ten_kho)} for k in kho]
    if not kho:
        return {**kq, 'loi': 'CRM chưa lấy được danh sách kho ở POS Cake nên chưa xem được báo cáo này'}
    kq['chon'] = x.q.get('kho') if x.q.get('kho') in kho else ''
    try:
        with _ngoai_khoa(db):
            pos, kq['luc'] = _hoi(khoa, ch['shop'], [kq['chon']] if kq['chon'] else kho, tu, den, loai, den_nay, luc_crm)
    except pc.LoiPancake as e:
        return {**kq, 'loi': _loi_chu(e)}
    if cau_hinh(db, pc.NGUON).get('shop') != ch['shop']:
        raise Loi('Kết nối vừa được đổi, tải lại màn này', 409)
    luc_crm = _tinh_hinh(db)[0]['luc']  # vòng kéo có thể vừa lấy lại tồn trong lúc chờ

    crm = {r['ma']: r['ten'] for r in db.execute('SELECT ma,ten FROM san_pham')}
    bt = {b['id']: b for b in rows(db.execute("SELECT b.*, COALESCE(n.ma,'') crm FROM pos_bt b LEFT JOIN sp_ngoai n ON n.nguon=? AND n.ma_ngoai=b.id", (pc.NGUON,)))}
    ten_sp = lambda b: crm.get(b['crm']) or b['ten'] or b['ma_sp'] or 'Không tên'

    gop, lech = {}, []
    for w, cac in pos.items():
        for i, s in cac.items():
            if i in bt or any(s.values()):
                gop.setdefault(i, []).append(s)
            tinh = _gon(sum(s[k] for k in COT[:-1]))
            if tinh != s['cuoi']:
                lech.append((i, w, tinh, s['cuoi']))
    la = [i for i in gop if i not in bt]
    ten_cu = {}
    for j in range(0, len(la), 500):
        lo = la[j:j + 500]
        ten_cu.update({r[0]: r[1] for r in db.execute(f"SELECT ma_ngoai,ten FROM sp_ngoai WHERE nguon=? AND ma_ngoai IN({','.join('?' * len(lo))})", (pc.NGUON, *lo))})
    for i in la:  # không còn trong danh mục nhưng kho vẫn có số
        bt[i] = {'id': i, 'sp': '', 'crm': '', 'ma': '', 'ma_sp': '', 'ten': 'Mẫu đã xóa ở POS Cake', 'mau': ten_cu.get(i) or f'Mẫu số {i[:8]}', 'khac': '', 'size': '', 'ngung': 1}

    nhom, tat_ca = {}, []
    for i, ds in gop.items():
        s = _cong(ds)
        tat_ca.append(s)
        nhom.setdefault(gop_dong(bt[i], crm), []).append((bt[i], s))
    tim, ds = bo_dau(chuoi(x.q.get('q'), 100)).split(), []
    for cac in nhom.values():
        if xem == 'dong' and not any(_dong_kho(s) for _, s in cac):
            continue
        dau = cac[0][0]
        sp, ma = dau['sp'], dau['crm'] if dau['crm'] in crm else ''
        ten = crm.get(ma) or ten_sp(dau)
        if all(t in bo_dau(' '.join([ten, ma, *(f"{b['ten']} {b['ma_sp']} {b['ma']} {b['mau']} {b['size']} {b['khac']}" for b, _ in cac)])) for t in tim):
            ds.append({'sp': sp, 'ma': ma, 'ma_pos': dau['ma_sp'], 'ten': ten, 'xoa': not sp, 'cac': cac, **_cong([s for _, s in cac])})
    ds.sort(key=lambda s: (s['xoa'], -sum(abs(b[k]) for _, b in s['cac'] for k in DONG), bo_dau(s['ten']), s['sp']))
    trang, mot = _trang(x, ds)
    for s in mot:
        s['bt'] = [{'id': b['id'], 'ten': _ten_bt(b), 'ma': b['ma'], 'ngung': b['ngung'], **so}
                   for b, so in sorted(s['cac'], key=lambda c: (bo_dau(c[0]['mau']), c[0]['khac'], _xep_size(c[0]['size'])))]
    kq.update(so=_cong(tat_ca), tong_cong=_cong(ds), tong=len(ds), trang=trang, ds=[{k: v for k, v in s.items() if k != 'cac'} for s in mot], so_lech_cong=len(lech),
              lech_cong=[{'ten': ten_sp(bt[i]), 'ma': bt[i]['ma'], 'bt': _ten_bt(bt[i]), 'kho': _goi_kho(w, ten_kho), 'tinh': t, 'cuoi': c} for i, w, t, c in lech[:LECH_TOI_DA]])
    if den_nay and luc_crm:
        kq['so_sanh'] = _so_sanh(db, pos, {i: b for i, b in bt.items() if b['sp']}, loai, luc_crm, ten_kho, ten_sp)
    return kq


# ---------- Lấy lại tồn CRM đang giữ, không chờ tới nhịp 10 phút ----------
def _lay_som():
    """Bỏ mốc lần đọc trước của phần Kho hàng rồi đánh thức vòng kéo. Giữ _mot_luot để lượt đang chạy không ghi đè lại mốc cũ."""
    try:
        with pc._mot_luot:
            with pc._ghi() as db:
                ch = cau_hinh(db, pc.NGUON)
                phan = ch.get('phan') or {}
                ghi_cau_hinh(db, pc.NGUON, {**ch, 'phan': {**phan, pk_kho.MA: {**phan.get(pk_kho.MA, {}), 'thu': 0}}})
        pc.danh_thuc()
    except Exception as e:
        logging.error('Xuất nhập tồn: không đánh thức được vòng kéo (%s)', type(e).__name__)
    finally:
        _cho_lay.release()


@route('POST', GOC + '/lay_lai', quyen=XEM)
def lay_lai(x):
    """Trả moc để hỏi GET .../lay_lai xem đã lấy xong chưa."""
    if not cau_hinh(x.db, pc.NGUON).get('bat') or not lay_khoa(pc.NGUON):
        raise Loi('Kết nối POS Cake đang tắt')
    moc = int(time.time())
    if _cho_lay.acquire(blocking=False):  # đang có người chờ thì đi chung một lượt
        threading.Thread(target=_lay_som, daemon=True).start()
    return {'moc': moc}


@route('GET', GOC + '/lay_lai', quyen=XEM)
def da_lay(x):
    moc, tt = doc_int(x.q.get('moc'), 'Mốc'), _tinh_hinh(x.db)[0]
    thu = ((cau_hinh(x.db, pc.NGUON).get('phan') or {}).get(pk_kho.MA) or {}).get('thu', 0)
    return {'xong': thu >= moc, 'luc': tt['luc'], 'loi': tt['loi']}
