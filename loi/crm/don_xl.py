"""Phần CRM ghi thêm cho mỗi đơn, và cách phân loại một đơn: nguồn đơn, Page, lần gọi, nợ hàng, thẻ, hạng khách, số cần cảnh báo.

Nhãn trên từng dòng, bộ lọc và số đếm đều ra từ phan_loai nên luôn khớp nhau. Mọi thứ sửa tay ở đây chỉ nằm trong CRM, không ghi sang nơi bán.
Số chưa biết là None, không bao giờ là 0."""
import json
import re
from functools import lru_cache

from . import core, don_pos, du_an
from .core import Loi, bay_gio, bo_dau, cong_ngay, one, rows
from .doanh_so import CHUA_LEN
from .nguon import pancake as pc

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS don_xl(order_id INTEGER PRIMARY KEY, goi_tt TEXT NOT NULL DEFAULT 'chua', goi_lan INTEGER NOT NULL DEFAULT 0, goi_luc TEXT NOT NULL DEFAULT '', goi_boi INTEGER,
  goi_ghi TEXT NOT NULL DEFAULT '', no_hang INTEGER, no_ghi TEXT NOT NULL DEFAULT '', no_hen TEXT NOT NULL DEFAULT '', the TEXT NOT NULL DEFAULT '[]', kenh TEXT NOT NULL DEFAULT '', di_luc TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS don_goi(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, tt TEXT NOT NULL, ghi TEXT NOT NULL DEFAULT '', user_id INTEGER, luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS i_don_goi ON don_goi(order_id);
CREATE INDEX IF NOT EXISTS i_don_xl_di ON don_xl(di_luc) WHERE di_luc<>'';
CREATE INDEX IF NOT EXISTS i_don_pos_gui ON don_pos(gui_luc);
"""

KENH = {'ads_fb': 'Ads Facebook', 'ads_khac': 'Ads khác', 'zalo': 'Zalo', 'tu_nhien': 'Tự nhiên', 'goi_dien': 'Gọi điện', 'khac': 'Khác', 'chua_ro': 'Chưa rõ'}
GOI = {'chua': 'Chưa gọi', 'da_xac_nhan': 'Đã xác nhận', 'khong_nghe': 'Không nghe máy', 'hen_lai': 'Hẹn gọi lại', 'sai_so': 'Sai số', 'khach_huy': 'Khách báo hủy'}
THE = {'hoan': 'Hoàn', 'doi_size': 'Đổi size', 'doi_mau': 'Đổi mẫu', 'gui_lai': 'Gửi lại'}
_CHU_THE = {'hoan': r'\bhoan\b(?! (thanh|tat|thien))', 'doi_size': r'\bdoi\b.*\b(size|sz|co)\b', 'doi_mau': r'\bdoi\b.*\bmau\b', 'gui_lai': r'\b(gui|giao) lai\b'}

# Hạng khách: (mã, tên, các mức). Khách đạt một mức bất kỳ (từ số đơn này VÀ từ số tiền đã mua này) thì được hạng đó. Xét từ trên xuống.
# Mức tiền luôn đòi ít nhất 2 đơn để người mua một món đắt lần đầu chưa thành VIP. Đổi ngưỡng thì chỉ sửa ở đây.
HANG = (('vip', 'VIP', ((4, 0), (2, 5_000_000))), ('than_thiet', 'Thân thiết', ((3, 0), (2, 3_000_000))), ('quen', 'Quen', ((2, 0),)), ('moi', 'Mới', ((0, 0),)))
TEN_HANG = {ma: ten for ma, ten, _ in HANG}
_MA_HANG = {ten: ma for ma, ten in TEN_HANG.items()}
HANG_THU = tuple(TEN_HANG)  # cao tới thấp; dự án có hạng riêng theo số đơn thì lấy hạng cao hơn giữa hạng đó và hạng tính cả tiền mua
XEP = ('moi', 'di', 'tien', 'cod', 'so_don')


@lru_cache(20000)
def hang_khach(so_don, tien):
    return next(ma for ma, _, muc in HANG if any(so_don >= n and tien >= t for n, t in muc))


def phan_kenh(quang_cao='', page='', utm='', tk='', nguon_khach='', pos=False):
    """Nguồn của một đơn. Có mã quảng cáo thì là đơn quảng cáo; đến từ Page mà không có mã thì là tự nhiên. tk: tên nguồn nơi bán ghi trên đơn, nguon_khach: ô Nguồn trong hồ sơ khách.
    Với đơn POS Cake ô Nguồn thường là tên gian hàng, đọc không ra kênh thì nói là chưa rõ."""
    k = don_pos.kenh(utm) if utm else ''
    if quang_cao:
        return 'ads_khac' if k in ('Google', 'TikTok') else 'ads_fb'
    if 'Zalo' in (k, don_pos.kenh(tk)):
        return 'zalo'
    if page:
        return 'tu_nhien'
    if k in ('Facebook', 'Google', 'TikTok'):  # trang bán hàng chỉ gắn utm vào đường dẫn quảng cáo
        return 'ads_fb' if k == 'Facebook' else 'ads_khac'
    chu = bo_dau(nguon_khach)
    if not chu or chu == 'chua ro':
        return 'chua_ro'
    k = don_pos.kenh(nguon_khach)
    if re.search(r'\b(ads|quang cao)\b', chu):
        return 'ads_fb' if k == 'Facebook' else 'ads_khac'
    if k == 'Zalo':
        return 'zalo'
    if re.search(r'\b(hotline|goi dien|goi den|dien thoai|telesale)\b', chu):
        return 'goi_dien'
    if re.search(r'\b(tu nhien|organic)\b', chu):
        return 'tu_nhien'
    return 'chua_ro' if pos and nguon_khach not in du_an.D['nguon'] else 'khac'


def doc_the(chu):
    """Tên thẻ ở nơi bán (JSON) → các mã thẻ CRM hiểu được. 'Đổi size, đổi mẫu' ra hai mã; thẻ khác thì bỏ qua, vẫn còn nguyên ở phần pos.the."""
    ten = [bo_dau(t) for t in json.loads(chu or '[]')]
    return tuple(ma for ma, mau in _CHU_THE.items() if any(re.search(mau, t) for t in ten))


# Khách cần cẩn thận trước khi gửi hàng. 'bom' nằm trong 'hoan'; 'co' là mọi loại
RUI_RO, HAY_HUY = {'co': 'Tất cả khách rủi ro', 'bom': 'Hay bom, hoàn hàng', 'hoan': 'Từng hoàn hàng', 'huy': 'Hay hủy đơn'}, 2  # hủy từ số đơn này và nhiều hơn số đã nhận


def _rui_ro(canh, hoan, huy, nhan):
    kq = ('bom',) * bool(canh) + ('hoan',) * bool(hoan) + ('huy',) * (huy >= HAY_HUY and huy > nhan)
    return ('co', *kq) if kq else ()


def dem_rui_ro(db, dk, a):
    """Số đơn Chờ giao, mọi ngày, của khách rủi ro. dk, a: điều kiện trên orders o, customers c."""
    return sum(bool(p['rui_ro']) for p in phan_loai(db, [*dk, "o.status='Chờ giao'", f'NOT {CHUA_LEN}'], a).values())


def _cot(db, bang):
    return {r[1] for r in db.execute(f'PRAGMA table_info({bang})')}


def _khach(db, ids):
    """{khách: (ô nguồn, số đơn đã mua, tiền đã mua, mã hạng, cảnh báo, các loại rủi ro, số đơn đã hủy)}. ids=None: mọi khách. Đơn đã mua là đơn giao thành công từ trước tới nay, đơn đổi hàng chỉ góp tiền."""
    loc, a = ('', []) if ids is None else (' WHERE {} IN(SELECT value FROM json_each(?))', [json.dumps(ids)])
    so = {r[0]: r for r in db.execute(f"""SELECT customer_id, SUM(status='Giao thành công' AND loai<>'Đổi'), SUM(status='Hoàn hàng' AND loai<>'Đổi'), SUM(CASE WHEN status='Giao thành công' THEN total ELSE 0 END),
        SUM(status='Hủy đơn' AND loai<>'Đổi' AND NOT {CHUA_LEN}) FROM orders o{loc.format('customer_id')} GROUP BY customer_id""", a)}
    gop = {'hang', 'so_don_mua', 'tien_mua'} <= _cot(db, 'customers')  # dự án tự gộp số của khách thì dùng đúng số đó
    kq = {}
    for r in db.execute(f"""SELECT c.id, c.source, p.nhan, p.hoan, p.canh_bao{', c.so_don_mua, c.tien_mua, c.hang' if gop else ''}
            FROM customers c LEFT JOIN pos_sdt p ON p.sdt=c.phone{loc.format('c.id')}""", a):
        s = so.get(r[0])
        don, tien = (r[5] or 0, r[6] or 0) if gop else (s[1], s[3]) if s else (0, 0)
        canh, hoan, huy = None, max(r[3] or 0, s[2] if s else 0), s[4] if s else 0
        if r[4] or r[3] or s and s[2]:
            x = don_pos.xet_hoan(dict(nhan=r[2], hoan=r[3], canh_bao=r[4]) if r[2] is not None else None, dict(nhan=s[1], hoan=s[2]) if s else None)
            if x and x['canh_bao'] == 2:
                canh = dict(bao_xau=x['pos_canh'], hoan=x['hoan'], nhan=x['nhan'])
        kq[r[0]] = (r[1] or '', don, tien, min(_MA_HANG.get(r[7], 'moi'), hang_khach(don, tien), key=HANG_THU.index) if gop else hang_khach(don, tien), canh,
                    _rui_ro(canh, hoan, huy, max(r[2] or 0, s[1] if s else 0)), huy)
    return kq


def phan_loai(db, dk, a):
    """{số đơn: {kenh, page, page_ten, goi, no, the, the_pos, hang, canh, so_don, tien, xl}} của mọi đơn khớp dk (trên orders o, customers c)."""
    noi = ' JOIN customers c ON c.id=o.customer_id' if any('c.' in d for d in dk) else ''
    rieng = 'o.page' if 'page' in _cot(db, 'orders') else "''"  # dự án có ghi Page trên đơn
    ds = db.execute(f"""SELECT o.id, o.customer_id, o.status, o.nguon, p.quang_cao, p.page_id, p.utm_nguon, p.nguon, p.the, p.tt_goc, p.page, {rieng}, {CHUA_LEN}
        FROM orders o{noi} LEFT JOIN don_pos p ON p.order_id=o.id WHERE {' AND '.join(dk)}""", a).fetchall()
    ids = {r[1] for r in ds}
    khach = _khach(db, list(ids) if len(ids) < 1500 else None)
    xl = {r['order_id']: dict(r) for r in (db.execute('SELECT * FROM don_xl') if len(ds) > 500 else
                                           db.execute('SELECT * FROM don_xl WHERE order_id IN(SELECT value FROM json_each(?))', (json.dumps([r[0] for r in ds]),)))}
    ten = {r[0]: r[1] for r in db.execute('SELECT id, ten FROM pos_nguon')} if don_pos.co() else {}
    ma_page = {t: m for m, t in ten.items()}
    nho_kenh, nho_the, kq = {}, {}, {}
    for oid, cid, tt, nguon, qc, page_id, utm, tk, the, goc, page, page_don, de_so in ds:
        k, x = khach[cid], xl.get(oid)
        khoa = (bool(qc), bool(page_id), utm, tk, k[0], bool(nguon))
        kenh = x and x['kenh'] or nho_kenh.get(khoa)
        if not kenh:
            kenh = nho_kenh[khoa] = phan_kenh(qc, page_id, utm or '', tk or '', k[0], bool(nguon))
        if not the or the == '[]':
            the_pos = ()
        elif (the_pos := nho_the.get(the)) is None:
            the_pos = nho_the[the] = doc_the(the)
        rieng = page or (page_don if page_don != 'Chưa rõ' else '') or ''
        ma = page_id or ma_page.get(rieng, rieng)  # đơn chỉ có tên Page thì lấy tên làm mã
        goi = x['goi_tt'] if x else 'chua'
        if goi == 'chua' and tt != pc.CHO:
            goi = ''  # đơn đã đi, đã xong thì không còn cần gọi xác nhận
        no = tt == pc.CHO and (goc == 11 if x is None or x['no_hang'] is None else x['no_hang'] == 1)
        the_crm = json.loads(x['the']) if x and x['the'] != '[]' else ()
        kq[oid] = dict(kenh=kenh, page=ma, page_ten=ten.get(ma) or rieng or ma, goi=goi, no=no, the_pos=the_pos,
                       the=[m for m in THE if m in the_pos or m in the_crm] if the_crm else the_pos, hang=k[3], canh=k[4], rui_ro=k[5], huy=k[6], de_so=bool(de_so), so_don=k[1], tien=k[2], xl=x)
    return kq


def doc_loc(q):
    """Các bộ lọc mới người dùng đang chọn: {tên: giá trị}. Giá trị lạ thì báo lỗi chứ không lặng lẽ bỏ qua."""
    kq = {}
    for k, bang in (('kenh', KENH), ('goi', GOI), ('the', THE), ('hang', TEN_HANG), ('rui_ro', RUI_RO)):
        if q.get(k):
            if q[k] not in bang:
                raise Loi('Bộ lọc đơn không hợp lệ')
            kq[k] = q[k]
    if q.get('page'):
        kq['page'] = core.chuoi(q['page'], 200)
    for k in ('no', 'canh'):
        if q.get(k) not in (None, '', '0'):
            kq[k] = True
    return kq


def khop(p, loc):
    return all(v in p[k] if k in ('the', 'rui_ro') else bool(p[k]) if v is True else p[k] == v for k, v in loc.items())


def dem(ds):
    """Số đếm cho các bộ lọc. Page xếp nhiều đơn trước, các nhóm khác giữ thứ tự cố định và có cả nhóm 0 đơn."""
    so, page, no, canh = {k: dict.fromkeys(b, 0) for k, b in (('kenh', KENH), ('goi', GOI), ('the', THE), ('hang', TEN_HANG), ('rui_ro', RUI_RO))}, {}, 0, 0
    for p in ds:
        so['kenh'][p['kenh']] += 1
        if p['goi']:
            so['goi'][p['goi']] += 1
        so['hang'][p['hang']] += 1
        for k in ('the', 'rui_ro'):
            for m in p[k]:
                so[k][m] += 1
        no += p['no']
        canh += p['canh'] is not None
        if p['page']:
            page.setdefault(p['page'], [p['page_ten'], 0])[1] += 1
    ten = {'kenh': KENH, 'goi': GOI, 'the': THE, 'hang': TEN_HANG, 'rui_ro': RUI_RO}
    return {**{k: [dict(ma=m, ten=ten[k][m], so=n) for m, n in v.items()] for k, v in so.items()},
            'page': [dict(ma=m, ten=t, so=n) for m, (t, n) in sorted(page.items(), key=lambda r: (-r[1][1], r[1][0]))], 'no': no, 'canh': canh}


def dk_ngay_di(tu, den):
    """Điều kiện theo ngày đi đơn: lúc hãng lấy hàng ở nơi bán, hoặc lúc bấm Đang giao trong CRM."""
    moc = [('>?', '')] + ([('>=?', tu)] if tu else []) + ([('<?', cong_ngay(den, 1))] if den else [])
    d = lambda cot: ' AND '.join(cot + m for m, _ in moc)
    return (f"o.id IN(SELECT order_id FROM don_pos WHERE {d('gui_luc')} UNION ALL SELECT x.order_id FROM don_xl x WHERE x.di_luc<>'' AND {d('x.di_luc')}"
            " AND NOT EXISTS(SELECT 1 FROM don_pos p WHERE p.order_id=x.order_id AND p.gui_luc<>''))"), [v for _, v in moc] * 2


def tien_don(o, da_tra, cod):
    """(đã chuyển khoản, COD còn phải thu). da_tra, cod: số nơi bán ghi, None hoặc -1 là chưa biết."""
    xong, ck = o['status'] in ('Hủy đơn', 'Hoàn hàng') or bool(o['paid_at']), o['pay'] == 'Chuyển khoản'
    if da_tra is not None and da_tra >= 0:
        da = max(da_tra, o['total']) if ck and o['paid_at'] else da_tra
    elif o['nguon'] or o['cu'] and not o['paid_at']:  # đơn từ nơi khác hay nạp từ tệp mà không kèm tiền đã trả
        da = o['total'] if ck and o['paid_at'] else None
    else:  # đơn lên ở CRM: tiền vào lúc nào đều ghi ở paid_at
        da = o['total'] if ck and o['paid_at'] else 0
    if xong:
        no = 0  # đã thu, hoặc đơn không còn gì để thu
    elif cod is not None and cod >= 0:
        no = cod
    elif o['nguon'] or o['cu']:
        no = None
    else:
        no = 0 if ck else o['total']
    return da, no


_DI = "COALESCE(NULLIF(p.gui_luc,''), x.di_luc, '')"


def sap_xep(db, ids, xep, giam, pl):
    """Xếp các số đơn. Đơn không có số để so thì luôn đứng cuối."""
    if xep == 'moi':
        cot = dict(db.execute('SELECT id, created FROM orders WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(ids),)).fetchall())
    elif xep == 'so_don':
        cot = {i: pl[i]['so_don'] for i in ids}
    else:
        cot = {}
        for r in db.execute(f"""SELECT o.id, o.status, o.paid_at, o.pay, o.total, o.nguon, o.cu, p.da_tra, p.cod, {_DI} di FROM json_each(?) i JOIN orders o ON o.id=i.value
                LEFT JOIN don_pos p ON p.order_id=o.id LEFT JOIN don_xl x ON x.order_id=o.id""", (json.dumps(ids),)):
            cot[r['id']] = r['total'] if xep == 'tien' else (r['di'] or None) if xep == 'di' else tien_don(r, r['da_tra'], r['cod'])[1]
    co = sorted((i for i in ids if cot[i] is not None), key=lambda i: (cot[i], i), reverse=giam)
    return co + sorted((i for i in ids if cot[i] is None), reverse=True)


def _ten_camp(db, ds):
    """{số đơn: tên chiến dịch} tra từ dữ liệu quảng cáo đang có. Không tra được thì không có mặt."""
    qc = [r['quang_cao'] for r in ds if r['quang_cao']]
    if not qc and not any(r['utm_camp'] for r in ds):
        return {}
    ten = du_an.luat().ten_camp(db, qc) if qc else {}
    camp = {}
    if don_pos.co():
        ten.update(db.execute('SELECT CAST(e.value AS TEXT), c.ten FROM pos_camp c, json_each(c.qc) e WHERE CAST(e.value AS TEXT) IN(SELECT value FROM json_each(?))', (json.dumps(qc),)).fetchall())
        camp = dict(db.execute('SELECT id, ten FROM pos_camp WHERE id IN(SELECT value FROM json_each(?))', (json.dumps([r['utm_camp'] for r in ds]),)).fetchall())
    kq = {r['order_id']: camp.get(r['utm_camp']) or ten.get(r['quang_cao']) or ('' if r['utm_camp'].isdigit() else r['utm_camp']) for r in ds}
    return {k: v for k, v in kq.items() if v}


def kem(db, ds, pl=None):
    """Gắn phần xử lý đơn vào từng đơn của trang đang xem. d cần đủ cột của orders."""
    if not ds:
        return
    ids = json.dumps([d['id'] for d in ds])
    pl = pl or phan_loai(db, ['o.id IN(SELECT value FROM json_each(?))'], [ids])
    pos = {r['order_id']: r for r in rows(db.execute(f"""SELECT p.order_id, p.quang_cao, p.utm_camp, p.gui_luc, p.da_tra, p.cod, COALESCE(json_extract(c.du_lieu,'$.nv_ten'),'') nv
        FROM json_each(?) i JOIN don_pos p ON p.order_id=i.value LEFT JOIN nguon_cho c ON c.nguon='{pc.NGUON}' AND c.shop=p.shop AND c.ma_ngoai=p.ma""", (ids,)))}
    camp, nv = _ten_camp(db, list(pos.values())), dict(db.execute('SELECT id, name FROM users').fetchall())
    hoan = don_pos.ty_le(db, {d['customer_id'] for d in ds})
    for d in ds:
        l, p = pl[d['id']], pos.get(d['id'], {})
        x = l['xl'] or dict(goi_lan=0, goi_luc='', goi_boi=None, goi_ghi='', no_ghi='', no_hen='', kenh='', di_luc='')
        da, no = tien_don(d, p.get('da_tra'), p.get('cod'))
        d.update(sale_chot=p.get('nv') or nv.get(d['user_id']) or nv.get(d['created_by']) or '', kenh=l['kenh'], kenh_ten=KENH[l['kenh']], kenh_tay=int(bool(x['kenh'])),
                 page_ten=l['page_ten'], quang_cao=p.get('quang_cao', ''), camp_ten=camp.get(d['id'], ''), di_luc=p.get('gui_luc') or x['di_luc'], da_ck=da, cod=no,
                 so_don_mua=l['so_don'], tien_mua=l['tien'], hang_khach=dict(ma=l['hang'], ten=TEN_HANG[l['hang']]), canh_bao=l['canh'], hay_huy=l['huy'] if 'huy' in l['rui_ro'] else 0, ty_le_hoan=hoan.get(d['customer_id']),
                 goi=dict(tt=x.get('goi_tt', 'chua'), ten=GOI[x.get('goi_tt', 'chua')], lan=x['goi_lan'], luc=x['goi_luc'], boi=nv.get(x['goi_boi'], ''), ghi=x['goi_ghi']),
                 no_hang=dict(co=int(l['no']), ghi=x['no_ghi'] if l['no'] else '', hen=x['no_hen'] if l['no'] else ''),
                 the=[dict(ma=m, ten=THE[m], pos=int(m in l['the_pos'])) for m in l['the']])


COT_KEM = ('sale_chot', 'kenh', 'kenh_ten', 'kenh_tay', 'page_ten', 'quang_cao', 'camp_ten', 'di_luc', 'da_ck', 'cod', 'so_don_mua', 'tien_mua', 'hang_khach', 'canh_bao', 'hay_huy', 'ty_le_hoan', 'goi', 'no_hang', 'the')


# ---------- Ghi ----------
def ghi(db, oid, **d):
    db.execute('INSERT OR IGNORE INTO don_xl(order_id) VALUES(?)', (oid,))
    db.execute(f"UPDATE don_xl SET {', '.join(k + '=?' for k in d)} WHERE order_id=?", [*d.values(), oid])


def ghi_goi(db, oid, tt, chu, uid):
    """Thêm một lần gọi. tt='chua' là đặt lại do bấm nhầm: vẫn vào lịch sử nhưng không tính là một lần gọi. Trả số lần đã gọi."""
    luc = bay_gio()
    core.chen(db, 'don_goi', dict(order_id=oid, tt=tt, ghi=chu, user_id=uid, luc=luc))
    lan = db.execute("SELECT COUNT(*) FROM don_goi WHERE order_id=? AND tt<>'chua'", (oid,)).fetchone()[0]
    ghi(db, oid, goi_tt=tt, goi_lan=lan, goi_luc=luc, goi_boi=uid, goi_ghi=chu)
    return lan


def gop(db, moi, cu):
    """Hai đơn gộp làm một: phần đã ghi ở đơn cũ được giữ, đơn cũ chưa có gì thì nhận của đơn mới. Lịch sử gọi về chung."""
    db.execute('UPDATE OR IGNORE don_xl SET order_id=? WHERE order_id=?', (cu, moi))
    db.execute('DELETE FROM don_xl WHERE order_id=?', (moi,))
    db.execute('UPDATE don_goi SET order_id=? WHERE order_id=?', (cu, moi))
    r = one(db.execute("SELECT * FROM don_goi WHERE order_id=? ORDER BY luc DESC, id DESC LIMIT 1", (cu,)))
    if r:
        lan = db.execute("SELECT COUNT(*) FROM don_goi WHERE order_id=? AND tt<>'chua'", (cu,)).fetchone()[0]
        ghi(db, cu, goi_tt=r['tt'], goi_lan=lan, goi_luc=r['luc'], goi_boi=r['user_id'], goi_ghi=r['ghi'])
