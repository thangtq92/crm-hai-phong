"""Màn Đối chiếu POS: đọc thẳng các đơn POS Cake tạo trong khoảng ngày rồi so từng đơn với CRM. Chỉ đọc, không ghi gì.

Đọc POS Cake chạy ở luồng riêng: không giữ khóa CSDL, không chiếm lượt đọc của người khác. Màn hình hỏi lại tới khi xong.
Kết quả là ảnh chụp hai bên cùng một lúc, nhớ NHO giây để lật trang, lọc mà không đọc lại POS Cake.

Ngày của đơn là ngày tạo ở POS Cake. Mọi con số cộng từ đúng một danh sách đơn, nên bảng tổng, bảng ngày và danh sách luôn khớp nhau.
Đơn CRM chủ ý không lấy (RIENG) để riêng, không vào cột nào. Đơn chỉ có trong CRM cũng vậy."""
import datetime as dt
import json
import logging
import re
import threading
import time
from contextlib import closing

from . import core
from .core import Loi, bay_gio, cong_ngay, doc_int, doc_ngay, hom_nay, one, route, rows
from .nguon import cau_hinh, lay_khoa, pancake as pc, pk_day, pk_gop

TOI_DA = 31     # ngày mỗi lần xem
NHO = 300       # giây nhớ kết quả
NHO_LOI = 20    # giây nhớ lời báo lỗi, đủ để màn hình đang chờ đọc được
VUA_DOI = 120   # giây: CRM đọc POS Cake mỗi phút, đơn vừa đổi trong khoảng này là đang chờ, không phải lệch
LECH_NGAY = 4   # đơn CRM có thể ghi ngày khác POS Cake vài ngày: tìm thêm hai đầu khoảng trước khi nói là thiếu
TIM_LE = 20     # số đơn tối đa đọc lẻ từng đơn
HAN_DOC = 300   # giây tối đa cho một lượt đọc
LOAI = ('thieu_crm', 'thieu_pos', 'tien', 'tt', 'vd', 'mon', 'chua_sang', 'chua_doc')  # tính là lệch
KEM = ('cho', 'giu')  # nêu riêng, không tính là lệch: đang chờ đồng bộ; đơn có sẵn được giữ số của CRM (pk_gop)
RIENG = ('xoa', 'huy_khong_so', 'bo_qua', 'truoc_noi')
CHUA_RO = 'Chưa đọc được'
DON_TT = (pc.CHO, pc.DANG, pc.XONG, pc.HUY, pc.HOAN, CHUA_RO)
COT = ('so_don', 'tien', 'ship', 'giao_tien', 'so_mon')
O_DON = 'o.id, o.created, o.status, o.total, o.ship, o.so_luong, o.ma_vd, o.nguon, p.tt viec_tt, p.viec, p.loi viec_loi'


# ---------- Đọc POS Cake ----------
def _unix(ngay):
    return int(dt.datetime.fromisoformat(ngay).replace(tzinfo=pc.VN).timestamp())


def _gon(o, tien_te):
    """Phần cần để so của một đơn POS Cake. Không giữ tên, số điện thoại, địa chỉ."""
    ma, so = str(o.get('system_id') or ''), str(o.get('id') or '')
    try:
        n = pc.doc_don(o, tien_te)
        return dict(ma=ma, so=so, ngay=n['tao'][:10], tt=n['tt'], tt_goc=n['tt_goc'], tong=n['tong'], ship=n['ship'], ma_vd=n['ma_vd'], so_mon=sum(d['so_luong'] for d in n['dong']),
                    cap_nhat=n['cap_nhat'], custom=n['custom'], co_sdt=bool(n['sdt']), loi='', dong=n['dong'])
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        try:
            ngay = pc.gio_vn(o['inserted_at'])[:10]
        except (ValueError, KeyError, TypeError):
            ngay = ''
        return dict(ma=ma, so=so, ngay=ngay, tt=CHUA_RO, tt_goc=-1, tong=0, ship=0, ma_vd='', so_mon=0, cap_nhat='', custom='', co_sdt=False, loi=str(e) if isinstance(e, pc.KhongNhan) else pc.LOI_LA)


def _doc_khoang(goi, ch, tu, den, bao=lambda da, tong: None):
    """{system_id: đơn gọn} của mọi đơn tạo từ ngày tu tới hết ngày den, kể cả đơn đã xóa. Thiếu so với tổng thì báo lỗi, không trả bản thiếu."""
    for _ in range(2):
        co, trang, dau = {}, 1, None
        while trang <= 1000:
            d = goi.get(f"/shops/{ch['shop']}/orders", page_size=pc.MOI_TRANG, page_number=trang, updateStatus='inserted_at', startDateTime=_unix(tu), endDateTime=_unix(cong_ngay(den, 1)) - 1,
                        option_sort='inserted_at_asc', include_removed=1)
            ds = d.get('data')
            if not isinstance(ds, list) or d.get('total_entries') is None:
                raise pc.LoiPancake('POS Cake trả về danh sách đơn không đọc được')
            tong, so_trang = pc.so(d['total_entries']), pc.so(d.get('total_pages'))
            dau = tong if dau is None else dau
            co.update({str(o.get('system_id') or ''): _gon(o, ch['tien_te']) for o in ds if isinstance(o, dict)})
            bao(len(co), max(tong, len(co)))
            if trang >= so_trang or not ds:
                break
            trang += 1
        if len(co) >= min(dau, tong):  # đơn mới vào trong lúc đọc nằm ở cuối, không làm xô trang
            return {ma: {**n, 'ngay': n['ngay'] or tu} for ma, n in co.items() if tu <= (n['ngay'] or tu) <= den}
    raise pc.LoiPancake('POS Cake trả về thiếu đơn so với tổng số nên CRM không so, để khỏi báo sai')


# ---------- Đọc CRM ----------
def _theo_ma(db, shop, ma):
    """{system_id: dòng sổ nối kèm đơn CRM}."""
    return {r['ma_ngoai']: r for r in rows(db.execute(f"""SELECT d.ma_ngoai, d.so, d.loi noi_loi, d.cap_nhat, {O_DON} FROM json_each(?) j JOIN nguon_don d ON d.nguon=? AND d.shop=? AND d.ma_ngoai=j.value
        LEFT JOIN orders o ON o.id=d.order_id LEFT JOIN pos_day p ON p.order_id=o.id""", (json.dumps(list(ma)), pc.NGUON, shop)))}


def _theo_custom(db, pos):
    """{mã CRM gửi kèm: đơn CRM}: đơn đã tới POS Cake mà CRM chưa kịp nối."""
    return {r['custom']: r for r in rows(db.execute(f"""SELECT p.custom, '' cap_nhat, '' noi_loi, {O_DON} FROM json_each(?) j JOIN pos_day p ON p.custom=j.value JOIN orders o ON o.id=p.order_id""",
                                                    (json.dumps([n['custom'] for n in pos.values() if n['custom']]),)))}


def _trong_ky(db, shop, tu, den):
    """Đơn CRM ghi ngày tạo trong khoảng, kèm sổ nối với cửa hàng này."""
    return rows(db.execute(f"""SELECT d.ma_ngoai, d.so, d.loi noi_loi, d.cap_nhat, {O_DON} FROM orders o LEFT JOIN nguon_don d ON d.order_id=o.id AND d.nguon=? AND d.shop=?
        LEFT JOIN pos_day p ON p.order_id=o.id WHERE o.created>=? AND o.created<? ORDER BY o.id""", (pc.NGUON, shop, tu, cong_ngay(den, 1))))


# ---------- So ----------
def _che(s):
    """Lời lỗi có thể kèm số điện thoại."""
    return re.sub(r'(?<!\d)(?:\+?84|0)\d{8,10}(?!\d)', '(số)', s or '')


def _phia_crm(o):
    return dict(tt=o['status'], tong=o['total'], ship=o['ship'], ma_vd=o['ma_vd'], so_mon=o['so_luong'])


def _phia_pos(n):
    return {k: n[k] for k in ('tt', 'tong', 'ship', 'ma_vd', 'so_mon')}


def _khac(n, o):
    k = (('tien', (n['tong'], n['ship']) != (o['total'], o['ship'])), ('tt', n['tt'] != o['status']), ('vd', n['ma_vd'] != o['ma_vd']), ('mon', n['so_mon'] != o['so_luong']))
    return [t for t, x in k if x]


def _giu_so(n, o):
    """Các ô lệch mà CRM chủ ý giữ, với đơn có sẵn từ trước khi nối (xem pk_gop.cap_nhat): tiền, món; trạng thái khi đơn đã xong; mã vận đơn khi POS Cake để trống."""
    if o['nguon'] == pc.NGUON or not pk_gop.bat():
        return set()
    return {'tien', 'mon', *(() if o['status'] in (pc.CHO, pc.DANG) and n['tt'] != pc.CHO else ('tt',)), *(() if n['ma_vd'] else ('vd',))}


def _cho_gui(o):
    ten = {'tao': 'Đơn mới', 'sua': 'Lần sửa đơn', 'huy': 'Lệnh hủy đơn'}.get(o['viec'], 'Đơn')
    return _che(o['viec_loi']) or f"{ten} đang {'được gửi' if o['viec_tt'] == 'dang' else 'chờ gửi'} sang POS Cake"


def _con_viec(o):
    return bool(o['viec_tt']) and o['viec_tt'] != 'xong'


def _mot(n, o, so_noi, moi_tu, tu_ngay):
    """(loại [..], ô khác [..], lý do) của một đơn có ở POS Cake; loại là chuỗi trong RIENG nếu đơn để riêng. o = đơn CRM hoặc None, so_noi = dòng sổ nối hoặc None."""
    noi_loi, vua_doi = (so_noi or {}).get('noi_loi') or '', n['cap_nhat'] >= moi_tu
    if not o:
        if noi_loi == pc.BO_QUA:
            return 'bo_qua', [], ''
        if n['loi']:
            return ['chua_doc'], [], n['loi']
        if n['tt_goc'] == 7:
            return 'xoa', [], ''
        if n['tt'] == pc.HUY and not n['co_sdt']:
            return 'huy_khong_so', [], ''
        if noi_loi:
            return ['chua_doc'], [], _che(noi_loi)
        if vua_doi:
            return ['cho'], [], 'Đơn vừa lên ở POS Cake, CRM lấy về trong ít phút'
        return ('truoc_noi', [], '') if n['ngay'] < tu_ngay else (['thieu_crm'], [], '')
    if n['loi']:
        return ['chua_doc'], [], n['loi']
    khac = _khac(n, o)
    if _con_viec(o):
        return ['chua_sang'], khac, _cho_gui(o)
    if not khac:
        return ([], [], '') if not noi_loi or vua_doi else (['chua_doc'], [], _che(noi_loi))
    if vua_doi or o['cap_nhat'] > n['cap_nhat']:  # vế sau: CRM vừa lấy bản mới hơn trong lúc đang so
        return ['cho'], khac, 'Đơn vừa đổi, CRM cập nhật trong ít phút'
    that = [k for k in khac if k not in _giu_so(n, o)]
    if not that:
        return ['giu'], khac, 'Đơn có sẵn từ trước khi nối, CRM giữ số cũ'
    return [*that, *(['chua_doc'] if noi_loi else [])], khac, _che(noi_loi) or ('Đơn đã bị xóa ở POS Cake' if n['tt_goc'] == 7 and 'tt' in that else '')


def _tim_vang(goi, ch, tu, den, vang, pos):
    """Đơn đã nối, CRM ghi ngày trong khoảng mà lượt đọc không thấy: tìm ở mấy ngày hai bên, rồi đọc lẻ. Thấy trong khoảng thì thêm vào pos.
    Trả {id đơn CRM: '' nếu POS Cake không có, None nếu nằm ở ngày khác, hoặc lời báo chưa kiểm được}."""
    quanh = _doc_khoang(goi, ch, cong_ngay(tu, -LECH_NGAY), cong_ngay(tu, -1))
    if den < hom_nay():
        quanh.update(_doc_khoang(goi, ch, cong_ngay(den, 1), min(cong_ngay(den, LECH_NGAY), hom_nay())))
    kq, le = {}, 0
    with closing(core._noi(core.DB_PATH, bo_dem=2)) as db:  # kết nối riêng: chờ mạng không giữ lượt đọc chung
        for o in vang:
            if o['ma_ngoai'] in quanh:
                kq[o['id']] = None
                continue
            le += 1
            if le > TIM_LE:
                kq[o['id']] = 'CRM chưa kịp kiểm đơn này ở POS Cake. Chọn khoảng ngày ngắn hơn'
                continue
            try:
                n = pk_day.doc_pos(goi, db, o['id'])
            except pc.LoiPancake as e:
                if e.khoa or e.tam:
                    raise
                kq[o['id']] = ''
                continue
            except Loi:  # vừa bị gỡ nối trong lúc đang so
                kq[o['id']] = None
                continue
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                kq[o['id']] = str(e) if isinstance(e, pc.KhongNhan) else pc.LOI_LA
                continue
            kq[o['id']] = None
            if tu <= n['tao'][:10] <= den and n['ma'] == o['ma_ngoai']:  # vừa lên trong lúc đang đọc
                pos[n['ma']] = dict(ma=n['ma'], so=n['so'], ngay=n['tao'][:10], tt=n['tt'], tt_goc=n['tt_goc'], tong=n['tong'], ship=n['ship'], ma_vd=n['ma_vd'], so_mon=sum(d['so_luong'] for d in n['dong']),
                                    cap_nhat=n['cap_nhat'], custom=n['custom'], co_sdt=bool(n['sdt']), loi='', dong=n['dong'])
    return kq


def _rong():
    return {**dict.fromkeys(COT, 0), 'tt': dict.fromkeys(DON_TT, 0)}


def _cong(t, b):
    """Cộng một phía của một đơn. Tiền, phí giao, số món chỉ tính đơn không hủy, không hoàn."""
    if not b:
        return
    t['so_don'] += 1
    t['tt'][b['tt']] = t['tt'].get(b['tt'], 0) + 1
    if b['tt'] not in (pc.HUY, pc.HOAN):
        t['tien'] += b['tong']
        t['ship'] += b['ship']
        t['so_mon'] += b['so_mon']
    if b['tt'] == pc.XONG:
        t['giao_tien'] += b['tong']


def _cua(n, noi, custom):
    """Đơn CRM của đơn POS Cake n, None nếu chưa có."""
    r = noi.get(n['ma'])
    return r if r and r['id'] else custom.get(n['custom']) if n['custom'] else None


def _dem_mon(db, pos, noi, custom):
    """Người bán gõ nhiều mã vào một dòng thì CRM tách thành từng món: đếm lại như lúc CRM ghi đơn, để không báo khác số món nhầm."""
    for n in pos.values():
        o = _cua(n, noi, custom)
        if o and n['so_mon'] != o['so_luong'] and n.get('dong'):
            n['so_mon'] = sum(d['so_luong'] for _, d in pc.dong_that(db, n))


def _lam(ch, tu, den, bao):
    """Đọc hai bên rồi so. Gọi ngoài mọi khóa."""
    goi, shop = pc.Goi(lay_khoa(pc.NGUON), HAN_DOC), ch['shop']
    pos = _doc_khoang(goi, ch, tu, den, bao)
    moi_tu = dt.datetime.fromtimestamp(goi.gio - VUA_DOI, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    with core.doc() as db:
        noi, custom, ky = _theo_ma(db, shop, pos), _theo_custom(db, pos), _trong_ky(db, shop, tu, den)
    da = {r['id'] for r in noi.values() if r['id']} | {r['id'] for r in custom.values()}
    vang = [r for r in ky if r['ma_ngoai'] and r['id'] not in da]
    tim = _tim_vang(goi, ch, tu, den, vang, pos) if vang else {}
    noi.update({r['ma_ngoai']: r for r in vang if r['ma_ngoai'] in pos})

    with core.doc() as db:
        _dem_mon(db, pos, noi, custom)

    dong, rieng, da, khac_ngay = [], dict.fromkeys(RIENG, 0), set(), 0

    def them(ngay, n, o, loai, khac, ly_do):
        dong.append(dict(id=o['id'] if o else None, ma_pos=n['so'] if n else (o.get('so') or ''), ngay=ngay, loai=loai, khac=khac, ly_do=ly_do, pos=_phia_pos(n) if n else None, crm=_phia_crm(o) if o else None,
                         lay=bool(n and o and o.get('ma_ngoai') and khac and not {'cho', 'giu', 'chua_sang', 'chua_doc'} & set(loai))))
    for ma, n in pos.items():
        r = noi.get(ma)
        o = _cua(n, noi, custom)
        if o and o['id'] in da:  # hai đơn POS Cake cùng trỏ về một đơn CRM: đơn sau coi như chưa có bản riêng
            loai, khac, ly_do, o = ['thieu_crm'], [], f"Trỏ cùng về đơn #{o['id']} của CRM với một đơn khác", None
        else:
            loai, khac, ly_do = _mot(n, o, r, moi_tu, ch.get('tu_ngay', ''))
        if isinstance(loai, str):
            rieng[loai] += 1
            continue
        if o:
            da.add(o['id'])
            khac_ngay += o['created'][:10] != n['ngay']
        them(n['ngay'], n, o, loai, khac, ly_do)
    thuan = dict(so=0, tien=0)
    for o in ky:
        if o['id'] in da:
            continue
        if o['ma_ngoai']:
            loi = tim.get(o['id'])
            if loi is None:  # có ở POS Cake nhưng ngày khác, ngoài khoảng đang xem
                khac_ngay += 1
                continue
            them(o['created'][:10], None, o, ['chua_doc'] if loi else ['thieu_pos'], [], loi)
        elif _con_viec(o):
            them(o['created'][:10], None, o, ['chua_sang'], [], _cho_gui(o))
        else:
            thuan['so'] += 1
            thuan['tien'] += 0 if o['status'] in (pc.HUY, pc.HOAN) else o['total']

    tong, ngay = {'pos': _rong(), 'crm': _rong()}, {}
    for d in dong:
        g = ngay.setdefault(d['ngay'], dict(ngay=d['ngay'], pos=_rong(), crm=_rong(), lech=0))
        for ben in ('pos', 'crm'):
            _cong(tong[ben], d[ben])
            _cong(g[ben], d[ben])
        g['lech'] += bool(set(d['loai']) & set(LOAI))
    dong = sorted((d for d in dong if d['loai']), key=lambda d: (d['ngay'], d['ma_pos'].zfill(20), d['id'] or 0), reverse=True)
    dem = {k: sum(k in d['loai'] for d in dong) for k in (*LOAI, *KEM)}
    return dict(luc=bay_gio(), doc=len(pos), tong=tong, ngay=[{**g, 'pos': {k: g['pos'][k] for k in ('so_don', 'tien')}, 'crm': {k: g['crm'][k] for k in ('so_don', 'tien')}} for _, g in sorted(ngay.items(), reverse=True)],
                dem=dem, so_lech=sum(bool(set(d['loai']) & set(LOAI)) for d in dong), rieng=rieng, thuan=thuan, khac_ngay=khac_ngay, dong=dong)


# ---------- Nhớ kết quả, chạy nền ----------
_giu, _luot, _kho = threading.Lock(), threading.Lock(), {}  # _luot: cả phần mềm mỗi lúc một lượt đọc


def _chay(khoa, v, ch, tu, den):
    def bao(da, tong):
        v.update(da_doc=da, so_tong=tong)
    with _luot:
        try:
            v['kq'] = _lam(ch, tu, den, bao)
        except pc.LoiPancake as e:
            v['loi'] = e.msg
        except Exception as e:  # không ghi nội dung lỗi, có thể kèm dữ liệu khách
            logging.error('Đối chiếu POS: hỏng (%s)', type(e).__name__)
            v['loi'] = 'CRM gặp lỗi khi so hai bên. Bấm Đọc lại để thử lần nữa'
    v['xong'] = time.monotonic()


def _lay(khoa, ch, tu, den, lai):
    nay = time.monotonic()
    with _giu:
        for k in [k for k, v in _kho.items() if v['xong'] and nay - v['xong'] > (NHO_LOI if v['loi'] else NHO)]:
            del _kho[k]
        v = _kho.get(khoa)
        if v and not (lai and v['xong']):
            return v
        while len(_kho) >= 6 and (cu := next((k for k, x in _kho.items() if x['xong']), None)):
            del _kho[cu]
        v = _kho[khoa] = dict(kq=None, loi='', xong=0, da_doc=0, so_tong=0)
    threading.Thread(target=_chay, args=(khoa, v, ch, tu, den), daemon=True).start()
    return v


@route('GET', '/api/pos/doi_chieu', quyen='bc_hieu_qua')
def doi_chieu(x):
    """tu, den (mặc định hôm nay), loai (một loại trong LOAI, KEM; trống = mọi đơn lệch), trang, moi_trang, lai=1 đọc lại POS Cake.
    Đang đọc thì trả {dang, da_doc, so_tong}, màn hình hỏi lại sau."""
    if not x.co('xem_het'):  # cùng điều kiện với phần đối chiếu ở báo cáo Nguồn bán
        raise Loi('Chỉ người được xem số liệu cả đội mới mở được phần đối chiếu', 403)
    den = doc_ngay(x.q.get('den'), 'Đến ngày', False) or hom_nay()
    tu = doc_ngay(x.q.get('tu'), 'Từ ngày', False) or den
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    if (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days >= TOI_DA:
        raise Loi(f'Mỗi lần đối chiếu được tối đa {TOI_DA} ngày')
    loai = x.q.get('loai') or ''
    if loai and loai not in (*LOAI, *KEM):
        raise Loi('Không có loại lệch này')
    moi, trang = doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    ch = cau_hinh(x.db, pc.NGUON)
    chung = {'tu': tu, 'den': den, 'noi': bool(ch.get('bat') and lay_khoa(pc.NGUON)), 'dang': False}
    if not chung['noi']:
        return chung
    v = _lay((ch['shop'], ch['lan'], tu, den), ch, tu, den, x.q.get('lai') == '1')
    if not v['xong']:
        return {**chung, 'dang': True, 'da_doc': v['da_doc'], 'so_tong': v['so_tong']}
    if v['loi']:
        raise Loi(v['loi'])
    kq = v['kq']
    ds = [d for d in kq['dong'] if (loai in d['loai'] if loai else set(d['loai']) & set(LOAI))]
    trang = min(trang, max(1, -(-len(ds) // moi)))
    lan = one(x.db.execute("SELECT MAX(xong) luc FROM nguon_chay WHERE nguon=? AND xong<>'' AND loi=''", (pc.NGUON,)))
    return {**chung, **{k: t for k, t in kq.items() if k != 'dong'}, 'tu_ngay': ch.get('tu_ngay', ''), 'keo_luc': lan['luc'] or '', 'keo_loi': ch.get('dung', ''),
            'lay_duoc': pk_day.cho_phep() and x.co('cd_du_lieu') and x.co('ghi'), 'tong_ds': len(ds), 'trang': trang, 'ds': ds[(trang - 1) * moi:trang * moi]}
