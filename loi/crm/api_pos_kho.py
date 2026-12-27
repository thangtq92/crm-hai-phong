"""API Kho hàng: tồn theo sản phẩm, màu, size, kho; combo và khuyến mại đang chạy ở POS Cake. Không trả giá vốn."""
import datetime as dt
import json
import re

from . import api_san_pham, du_an
from .api_san_pham import XEM
from .core import Loi, bay_gio, bo_dau, chuoi, doc_int, hom_nay, route, rows
from .nguon import cau_hinh, pancake as pc, pk_kho, pk_len

CU_SAU = 60  # phút không cập nhật được thì coi là số cũ
SO = ('ban', 'no', 'that', 'cho', 'dat', 'giao', 've', 'loi')
_CO = {s: i for i, s in enumerate(('xxs', 'xs', 's', 'm', 'l', 'xl', 'xxl', 'xxxl', 'xxxxl'))}


def _tinh_hinh(db):
    """Kết nối đang ra sao, số lấy lúc nào. co = đã có số của đúng cửa hàng đang nối."""
    ch, st = cau_hinh(db, pc.NGUON), cau_hinh(db, pk_kho.TT_LUU)
    dung_shop = bool(st) and st.get('shop') == ch.get('shop')
    luc, bat = st.get('luc', '') if dung_shop else '', bool(ch.get('bat'))
    cu = bool(luc) and (not bat or dt.datetime.fromisoformat(luc) < dt.datetime.fromisoformat(bay_gio()) - dt.timedelta(minutes=CU_SAU))
    return {'bat': bat, 'co': bool(luc), 'luc': luc, 'cu': cu, 'chua_nhap': bool(luc) and chua_nhap(db), 'loi': ch.get('dung') or ((ch.get('phan') or {}).get(pk_kho.MA) or {}).get('loi', '')}, st if dung_shop else {}


def chua_nhap(db):
    """Cửa hàng không quản kho ở POS Cake: có mẫu hàng mà mọi kho đều 0, không có gì đang đặt mua hay hoàn về. Số 0 đó là chưa nhập, không phải hết hàng."""
    r = db.execute('SELECT COUNT(*), COALESCE(SUM(an=0 AND (ban>0 OR that>0 OR dat>0 OR ve>0 OR giao>0)),0), COALESCE(SUM(an),0) FROM pos_ton').fetchone()
    return bool(r[0]) and not r[1] and not r[2]


def _ten_kho(db):
    """Tên kho theo mã. Khóa không xem được danh sách kho thì lấy tên ghi trên đơn."""
    ten = {r[0]: r[1] for r in db.execute("SELECT kho_id, MAX(kho) FROM don_pos WHERE kho_id<>'' AND kho<>'' GROUP BY 1")}
    return {**ten, **{r[0]: r[1] for r in db.execute("SELECT id,ten FROM pos_kho WHERE ten<>''")}}


def _goi_kho(k, ten):
    return ten.get(k) or ('Kho chưa rõ tên' if k else 'Chưa ghi kho')


def _xep_size(s):
    """XS, S, M, L, XL, 2XL rồi tới cỡ số, cỡ chữ khác."""
    k = bo_dau(s).replace(' ', '')
    m = re.fullmatch(r'([2-9])xl', k)
    if m:
        return 0, 4 + int(m[1]), k
    if k in _CO:
        return 0, _CO[k], k
    m = re.match(r'\d+', k)
    return (1, int(m[0]), k) if m else (2, 0, k)


def _toc_do(db):
    """{mã CRM: số bán ra mỗi ngày}, tính từ đơn trong 14 ngày gần nhất. Không dùng selling_avg của POS Cake: tài liệu không nói số đó tính theo kỳ nào."""
    nay = dt.date.fromisoformat(hom_nay())
    dau = max((nay - dt.timedelta(days=14)).isoformat(), cau_hinh(db, pc.NGUON).get('tu_ngay', ''))
    so_ngay = (nay - dt.date.fromisoformat(dau)).days
    if so_ngay < 3:
        return {}
    return {r[0]: r[1] / so_ngay for r in db.execute("""SELECT d.ma, SUM(d.so_luong-d.tra) FROM don_dong d JOIN orders o ON o.id=d.order_id
        WHERE o.created>=? AND o.created<? AND o.status NOT IN('Hủy đơn','Hoàn hàng') GROUP BY d.ma""", (dau, nay.isoformat()))}


def _ngay_con(ban, tb):
    return int(ban / tb) if tb > 0 and ban > 0 else None


def _tt(b):
    return 'ngung' if b['ngung'] else 'an' if not b['biet'] else 'het' if b['ban'] <= 0 else 'sap' if b['sap'] else 'con'


def _bien_the(db, kho=None, ma=None):
    """Tồn cộng theo biến thể. biet = có ít nhất một kho xem được số. Kho nào âm thì tính là nợ hàng, không trừ vào kho khác."""
    noi, dk, a = 'LEFT JOIN', '1=1', [pc.NGUON]
    if kho is not None:
        noi, a = 'JOIN', [kho, pc.NGUON]
    if ma is not None:
        dk = 'n.ma=?'
        a.append(ma)
    ds = rows(db.execute(f"""SELECT b.*, COALESCE(n.ma,'') crm, COALESCE(SUM(t.an=0),0) biet, COALESCE(SUM(MAX(t.ban,0)),0) ban, COALESCE(-SUM(MIN(t.ban,0)),0) no,
        {','.join(f'COALESCE(SUM(t.{k}),0) {k}' for k in SO[2:])}, COALESCE(SUM(t.tb),0) tb, COALESCE(SUM(t.sap),0)>0 AND COALESCE(SUM(t.ban>0 AND t.sap=0),0)=0 sap
        FROM pos_bt b {noi} pos_ton t ON t.bt=b.id{' AND t.kho=?' if kho is not None else ''} LEFT JOIN sp_ngoai n ON n.nguon=? AND n.ma_ngoai=b.id WHERE {dk} GROUP BY b.id""", a))
    if ds and chua_nhap(db):
        for b in ds:
            b['biet'] = b['no'] = 0
    return ds


def _theo_kho(db, ids):
    """{biến thể: {kho: số}} cho các biến thể đang xem."""
    kq = {}
    for i in range(0, len(ids), 500):
        lo = ids[i:i + 500]
        for r in rows(db.execute(f"SELECT * FROM pos_ton WHERE bt IN({','.join('?' * len(lo))})", lo)):
            ban = r['ban']
            kq.setdefault(r['bt'], {})[r['kho']] = {**{k: r[k] for k in SO[2:]}, 'ban': max(ban, 0), 'no': max(-ban, 0), 'an': r['an'], 'tb': r['tb'], 'sap': r['sap']}
    return kq


def _nhom_tt(s):
    """Sản phẩm này thuộc những mục lọc nào."""
    ds = [b for b in s['bt'] if not b['ngung']]
    if not ds:
        return {'ngung'}
    biet = [b for b in ds if b['biet']]
    het, con = [b for b in biet if b['ban'] <= 0], [b for b in biet if b['ban'] > 0]
    return {'', *(k for k, dung in (('con', con), ('sap', any(b['sap'] for b in con)), ('thieu', het and con), ('het', het and len(het) == len(biet)), ('ve', any(b['ve'] > 0 for b in ds))) if dung)}


LOC = ('', 'con', 'sap', 'thieu', 'het', 've', 'ngung')


def _trang(x, ds):
    moi = min(doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1), 100)
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-len(ds) // moi)))
    return trang, ds[(trang - 1) * moi:trang * moi]


CON = (('d7', 0, 7), ('d14', 8, 14), ('d30', 15, 30), ('d90', 31, 90), ('dai', 91, 10**9))  # số ngày còn bán được


def _con_lau(s, toc):
    """(nhóm, số ngày) của một sản phẩm: bán hết trong mấy ngày, 'khong' là còn hàng mà 14 ngày không bán được. None: hết hàng, ngừng bán, chưa khớp với CRM hay chưa đủ ngày để tính."""
    if not toc or not s['ma'] or 'con' not in s['muc']:
        return None, None
    n = _ngay_con(sum(b['ban'] for b in _dang_tinh(s['bt'])), toc.get(s['ma'], 0))
    return ('khong', None) if n is None else (next(k for k, tu, den in CON if tu <= n <= den), n)


def _hinh(ds, toc):
    """Số cho phần hình đầu màn: bao nhiêu mẫu ở mỗi nhóm ngày còn bán, 6 mẫu hết sớm nhất (trong 30 ngày), 6 mẫu còn nhiều nhất mà không bán được."""
    dem, gap, lau = dict.fromkeys((*(k for k, _, _ in CON), 'khong'), 0), [], []
    for s in ds:
        k, n = _con_lau(s, toc)
        if k:
            dem[k] += 1
            r = {'sp': s['sp'], 'ma': s['ma'], 'ten': s['ten'], 'ban': sum(b['ban'] for b in _dang_tinh(s['bt'])), 'ngay': n}
            (lau if k == 'khong' else gap).append(r)
    gap.sort(key=lambda r: (r['ngay'], bo_dau(r['ten'])))
    lau.sort(key=lambda r: (-r['ban'], bo_dau(r['ten'])))
    return {'dem': dem, 'gap': [r for r in gap if r['ngay'] <= 30][:6], 'lau': lau[:6]} if any(dem.values()) else None


@route('GET', '/api/pos/kho', quyen=XEM)
def ton_kho(x):
    db, (kq, st) = x.db, _tinh_hinh(x.db)
    loc, tim = chuoi(x.q.get('tt'), 10), bo_dau(chuoi(x.q.get('q'), 100)).split()
    if loc not in LOC:
        raise Loi('Tình trạng chưa đúng')
    con = x.q.get('con') or ''
    if con not in ('', 'khong', *(k for k, _, _ in CON)):
        raise Loi('Nhóm ngày còn bán chưa đúng')
    if not kq['co']:
        return {**kq, 'kho': [], 'an': [], 'dem': {}, 'so': {}, 'tong': 0, 'trang': 1, 'ds': []}
    ten = _ten_kho(db)
    kho = sorted(({'id': r[0], 'ten': _goi_kho(r[0], ten), 'an': r[1]} for r in db.execute('SELECT kho, MIN(an) FROM pos_ton GROUP BY kho')), key=lambda k: k['ten'])
    chon = x.q.get('kho') if any(k['id'] == x.q.get('kho') for k in kho) else None
    crm, nhom = {r['ma']: r for r in rows(db.execute('SELECT ma,ten FROM san_pham'))}, {}
    for b in _bien_the(db, chon):
        nhom.setdefault(b['sp'], []).append(b)
    toc, het = {} if chon is not None else _toc_do(db), []
    dem, so, ds = dict.fromkeys(LOC, 0), dict.fromkeys(('ban', 'that', 've', 'loi', 'bt_het', 'bt_sap', 'ngung_that'), 0), []
    for sp, bt in nhom.items():
        ma = next((b['crm'] for b in bt if b['crm'] in crm), '')
        s = {'sp': sp, 'ma': ma, 'ma_pos': bt[0]['ma_sp'], 'ten': (crm[ma]['ten'] if ma else '') or bt[0]['ten'] or bt[0]['ma_sp'] or 'Không tên', 'bt': bt}
        s['muc'] = _nhom_tt(s)
        het.append(s)
        for k in s['muc']:
            dem[k] += 1
        for b in bt:
            so['loi'] += b['loi']
            if b['ngung']:
                so['ngung_that'] += b['that']
                continue
            for k in ('ban', 'that', 've'):
                so[k] += b[k]
            so['bt_het'] += _tt(b) == 'het'
            so['bt_sap'] += _tt(b) == 'sap'
        if loc in s['muc'] and (not con or chon is not None or _con_lau(s, toc)[0] == con) and (not tim or all(t in bo_dau(' '.join([s['ten'], ma, bt[0]['ten'], s['ma_pos'], *(f"{b['ma']} {b['mau']} {b['size']} {b['khac']}" for b in bt)])) for t in tim)):
            ds.append(s)
    ds.sort(key=lambda s: (-sum(b['tb'] for b in s['bt']), bo_dau(s['ten']), s['sp']))
    trang, mot = _trang(x, ds)
    tung_kho = _theo_kho(db, [b['id'] for s in mot for b in s['bt']])
    return {**kq, 'hinh': _hinh(het, toc), 'loi_kho': st.get('loi_kho', ''), 'kho': kho, 'an': [k['ten'] for k in kho if k['an']], 'dem': {k or 'tat_ca': v for k, v in dem.items()}, 'so': so, 'tong': len(ds), 'trang': trang, 'ds': [_dong(s, tung_kho, toc) for s in mot]}


def _tt_nhom(muc):
    return next((k for k in ('ngung', 'het', 'sap', 'thieu', 'con') if k in muc), 'an')


def _dang_tinh(bt):
    """Mẫu ngừng bán không cộng vào số của sản phẩm, trừ khi cả sản phẩm đã ngừng."""
    return [b for b in bt if not b['ngung']] or bt


def ton_theo_ma(db):
    """({mã CRM: {ban, no, tt, muc}}, {bat, luc, cu}) cho màn Sản phẩm, cùng cách tính với màn Tồn kho. None: chưa có số tồn."""
    kho = _tinh_hinh(db)[0]
    if not kho['co']:
        return None
    nhom = {}
    for b in _bien_the(db):
        nhom.setdefault(b['crm'], []).append(b)
    kq = {}
    for ma, bt in nhom.items():
        muc, con = _nhom_tt({'bt': bt}), _dang_tinh(bt)
        kq[ma] = {'ban': sum(b['ban'] for b in con), 'no': sum(b['no'] for b in con), 'tt': _tt_nhom(muc), 'muc': muc}
    return kq, {k: kho[k] for k in ('bat', 'luc', 'cu', 'chua_nhap')}


api_san_pham.TON = ton_theo_ma


def _dong(s, tung_kho, toc):
    con = _dang_tinh(s['bt'])
    ban, co = sum(b['ban'] for b in con), s['muc']
    return {**{k: s[k] for k in ('sp', 'ma', 'ma_pos', 'ten')}, **{k: sum(b[k] for b in con) for k in SO}, 'ngay': _ngay_con(ban, toc.get(s['ma'], 0)),
            'tt': _tt_nhom(co), 'size': sorted({b['size'] for b in s['bt']}, key=_xep_size),
            'bt': [{**{k: b[k] for k in ('id', 'mau', 'size', 'khac', 'ma', *SO)}, 'tt': _tt(b), 'kho': tung_kho.get(b['id'], {})}
                   for b in sorted(s['bt'], key=lambda b: (bo_dau(b['mau']), b['khac'], _xep_size(b['size'])))]}


@route('GET', '/api/pos/kho/ton', quyen=(*XEM, 'tro-ly'))
def ton_mot_ma(x):
    """Tồn một mã trong CRM, cộng theo màu và size viết giống màn Sản phẩm. co=False: chưa có số cho mã này. o[].ban=None: có mẫu nhưng khóa không xem được số."""
    ma, (kq, _) = chuoi(x.q.get('ma'), 40), _tinh_hinh(x.db)
    s = x.db.execute('SELECT ma,mau_sac,size FROM san_pham WHERE lower(ma)=lower(?)', (ma,)).fetchone()
    if not s:
        raise Loi('Không tìm thấy sản phẩm', 404)
    bt = [b for b in _bien_the(x.db, ma=s['ma']) if not b['ngung']] if kq['co'] else []
    if not bt:
        return {**kq, 'ma': s['ma'], 'co': False, 'ban': 0, 'no': 0, 'that': 0, 've': 0, 'ngay': None, 'mau': [], 'size': [], 'o': []}
    luat, khai, ten, tung_kho, gop = du_an.luat(), {k: json.loads(s[k] or '[]') for k in ('mau_sac', 'size')}, _ten_kho(x.db), _theo_kho(x.db, [b['id'] for b in bt]), {}
    viet = lambda loai, v: luat.chuan_bien_the(loai, v, khai[loai]) if v else ''
    for b in bt:
        gop.setdefault((viet('mau_sac', b['mau']), viet('size', b['size'])), []).append(b)
    cho = lambda loai, v: khai[loai].index(v) if v in khai[loai] else 999
    o = []
    for (mau, size), ds in sorted(gop.items(), key=lambda g: (cho('mau_sac', g[0][0]), g[0][0], _xep_size(g[0][1]))):
        ban, biet, kho = sum(b['ban'] for b in ds), any(b['biet'] for b in ds), {}
        for b in ds:
            for k, v in tung_kho.get(b['id'], {}).items():
                if not v['an']:
                    kho[k] = kho.get(k, 0) + v['ban']
        o.append({'mau': mau, 'size': size, 'ban': ban if biet else None, 'that': sum(b['that'] for b in ds), 've': sum(b['ve'] for b in ds), 'tt': 'an' if not biet else 'het' if ban <= 0 else 'sap' if all(b['sap'] or b['ban'] <= 0 for b in ds) else 'con',
                  'kho': [{'ten': _goi_kho(k, ten), 'ban': n} for k, n in sorted(kho.items(), key=lambda i: -i[1]) if n]})
    ban = sum(e['ban'] or 0 for e in o)
    return {**kq, 'ma': s['ma'], 'ban': ban, 'no': sum(b['no'] for b in bt), 'that': sum(e['that'] for e in o), 've': sum(e['ve'] for e in o), 'ngay': _ngay_con(ban, _toc_do(x.db).get(s['ma'], 0)),
            'mau': list(dict.fromkeys(e['mau'] for e in o)), 'size': sorted({e['size'] for e in o}, key=_xep_size), 'o': o}


# ---------- Combo, khuyến mại ----------
def _ten_mon(db, ds):
    """Tên và ảnh món theo mã biến thể, mã sản phẩm; POS Cake không gửi kèm tên thì tra trong danh mục đã lấy."""
    can, bt, sp, anh = {'bt': set(), 'sp': set()}, {}, {}, {}
    for m in (m for d in ds for m in d['mon'] + d['tang']):
        if m['loai'] in can:
            can[m['loai']].add(m['id'])
    for loai, cot, kq in (('bt', 'id', bt), ('sp', 'sp', sp)):
        ids = list(can[loai])
        for i in range(0, len(ids), 500):
            for r in rows(db.execute(f"""SELECT b.*, COALESCE(json_extract(NULLIF(s.anh,''),'$[0]'),'') anh FROM pos_bt b LEFT JOIN sp_ngoai n ON n.nguon=? AND n.ma_ngoai=b.id
                    LEFT JOIN san_pham s ON s.ma=n.ma WHERE b.{cot} IN({','.join('?' * len(ids[i:i + 500]))})""", [pc.NGUON, *ids[i:i + 500]])):
                if r['anh']:
                    anh.setdefault(r[cot], r['anh'])
                kq[r[cot]] = r['ten'] + (f" ({', '.join(t for t in (r['mau'], r['size'], r['khac']) if t)})" if loai == 'bt' and (r['mau'] or r['size'] or r['khac']) else '')
    tra = {'bt': bt, 'sp': sp, 'nhom': {}}
    macdinh = {'bt': 'Mẫu chưa rõ tên', 'sp': 'Sản phẩm chưa rõ tên', 'nhom': 'Nhóm hàng'}
    for m in (m for d in ds for m in d['mon'] + d['tang']):
        m['ten'] = tra[m['loai']].get(m['id']) or m['ten'] or macdinh[m['loai']]
        m['anh'] = anh.get(m['id'], '')
        del m['id']


# Cách xếp danh sách combo. mon: cùng sản phẩm đứng cạnh nhau, ít trước nhiều sau
XEP_UD = {'han': None, 'mon': lambda d: (not d['mon'], bo_dau(d['mon'][0]['ten']) if d['mon'] else '', sum(m['sl'] for m in d['mon'])),
          'gia': lambda d: d['gia_ban'] or d['gia'] or 10**12, 'bot': lambda d: -(d['bot_tien'] or 0)}


@route('GET', '/api/pos/kho/uu_dai', quyen=XEM)
def uu_dai(x):
    """loai: combo | km (gồm cả mã giảm giá), tt: chay | sap | het | tat, q: tìm theo tên, mã, món. xep: han | mon | gia | bot (mon, gia, bot chỉ cho combo).
    Combo tính được chắc như ở màn Lên đơn thì có gia_ban, le (giá mua lẻ), bot_tien; không chắc thì ba ô này là None."""
    loai, loc, xep, tim = x.q.get('loai'), x.q.get('tt') or 'chay', x.q.get('xep') or 'han', bo_dau(chuoi(x.q.get('q'), 100)).split()
    if loai not in ('combo', 'km') or loc not in ('chay', 'sap', 'het', 'tat'):
        raise Loi('Chọn combo hoặc khuyến mại')
    if xep not in XEP_UD:
        raise Loi('Cách xếp chưa đúng')
    kq, st = _tinh_hinh(x.db)
    kq.update(luc=st.get('luc_' + loai, ''), co=bool(st.get('luc_' + loai)), loi=(cau_hinh(x.db, pc.NGUON).get('dung') or st.get('loi_' + loai, '') or (st.get('loi_vc', '') if loai == 'km' else '')))
    nay, nhom = dt.datetime.now(pc.VN).strftime('%Y-%m-%dT%H:%M:%S'), {'chay': [], 'sap': [], 'het': [], 'tat': []}
    tho = [{'id': r[0], **json.loads(r[1]), 'ma_giam': int(r[2] == 'vc')} for r in x.db.execute('SELECT id,du_lieu,loai FROM pos_uu_dai WHERE loai IN(?,?)', (loai, 'vc' if loai == 'km' else loai))] if kq['co'] else []
    if loai == 'combo' and tho:
        danh = pk_len._danh_muc(x.db)
        for d in tho:
            c = pk_len._doc(d, *danh)[0] or {}
            d.update(gia_ban=c.get('gia'), le=c.get('le'), bot_tien=c.get('bot'))
    _ten_mon(x.db, tho)  # trước khi lọc: món POS Cake không gửi tên vẫn tìm được
    for d in tho:
        if all(t in bo_dau(' '.join([d['ten'], d.get('ma') or '', *(m['ten'] for m in d['mon'])])) for t in tim):
            nhom['tat' if not d['bat'] else 'het' if d['den'] and d['den'] < nay else 'sap' if d['tu'] > nay else 'chay'].append(d)
    ds = sorted(nhom[loc], key=lambda d: (d['tu'] if loc == 'sap' else d['den'] or '9', bo_dau(d['ten'])))
    if loai == 'combo' and xep != 'han':
        ds.sort(key=XEP_UD[xep])
    trang, mot = _trang(x, ds)
    ten = _ten_kho(x.db)
    for d in mot:
        d['kho'] = [_goi_kho(k, ten) for k in d['kho']]
    return {**kq, 'dem': {k: len(v) for k, v in nhom.items()}, 'tong': len(ds), 'trang': trang, 'ds': mot}
