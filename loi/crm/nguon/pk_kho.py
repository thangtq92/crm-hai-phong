"""Tồn kho theo màu, size, kho; combo và khuyến mại từ POS Cake. Chỉ đọc.

Đọc trọn mỗi lượt vì POS Cake không nói ngày sửa của mẫu hàng có đổi khi tồn đổi hay không. Mẫu, kho đã mất ở POS thì mất ở CRM,
trừ khi cả danh sách bỗng rỗng hay hụt hẳn: khi đó giữ số cũ (xem _hut).
"""
import datetime as dt
import json

from .. import core, ton_ngay
from ..core import bay_gio, bo_dau, chuoi, tien
from . import cau_hinh, ghi_cau_hinh, pancake as pc

MA, TEN, NHIP = 'kho', 'Kho hàng', 600
TT_LUU = pc.NGUON + '_kho'  # {shop, luc, giam, loi_kho, luc_ và loi_ của combo, km, vc}
NHO = 20      # dưới số dòng này thì hụt nhiều cũng là chuyện thường
XAC_NHAN = 3  # hụt hơn nửa phải lặp lại từng này lượt mới tin
MON_TOI_DA = 100

# pos_ton: ban = bán được, that = có thật trong kho, cho = khách chờ hàng, dat = đang đặt mua, giao = đang giao, ve = đang hoàn về, loi = hàng lỗi,
# tb = bán trung bình, an = khóa API không được xem số lượng. kho '' = POS Cake chỉ cho số chung
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_kho(id TEXT PRIMARY KEY, ten TEXT NOT NULL DEFAULT '', dia_chi TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS pos_bt(id TEXT PRIMARY KEY, sp TEXT NOT NULL, ma TEXT NOT NULL DEFAULT '', ma_sp TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL DEFAULT '',
  mau TEXT NOT NULL DEFAULT '', size TEXT NOT NULL DEFAULT '', khac TEXT NOT NULL DEFAULT '', ngung INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS pos_ton(bt TEXT NOT NULL, kho TEXT NOT NULL, ban INTEGER NOT NULL DEFAULT 0, that INTEGER NOT NULL DEFAULT 0, cho INTEGER NOT NULL DEFAULT 0,
  dat INTEGER NOT NULL DEFAULT 0, giao INTEGER NOT NULL DEFAULT 0, ve INTEGER NOT NULL DEFAULT 0, loi INTEGER NOT NULL DEFAULT 0, tb REAL NOT NULL DEFAULT 0,
  sap INTEGER NOT NULL DEFAULT 0, an INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(bt, kho));
CREATE TABLE IF NOT EXISTS pos_uu_dai(loai TEXT NOT NULL, id TEXT NOT NULL, du_lieu TEXT NOT NULL, PRIMARY KEY(loai, id));
"""


def chua_nhap(db):
    """Cửa hàng không quản kho ở POS Cake: có mẫu hàng mà mọi kho đều 0, không có gì đang đặt mua hay hoàn về. Số 0 đó là chưa nhập, không phải hết hàng."""
    r = db.execute('SELECT COUNT(*), COALESCE(SUM(an=0 AND (ban>0 OR that>0 OR dat>0 OR ve>0 OR giao>0)),0), COALESCE(SUM(an),0) FROM pos_ton').fetchone()
    return bool(r[0]) and not r[1] and not r[2]


# ---------- Gọi mạng ----------
def _tron(goi, duong, ten_trang='page_number'):
    """Mọi dòng, bỏ trùng theo id. Trang xô lệch làm thiếu dòng thì đọc lại một lần, vẫn thiếu thì báo lỗi chứ không trả bản thiếu."""
    for _ in range(2):
        co, trang = {}, 1
        while True:
            d = goi.get(duong, page_size=pc.MOI_TRANG, **{ten_trang: trang})
            if not isinstance(d.get('data'), list):
                raise pc.LoiPancake('POS Cake trả về danh sách không đọc được')
            truoc, so_trang = len(co), pc.so(d.get('total_pages'))
            co.update({str(x['id']): x for x in d['data'] if isinstance(x, dict) and x.get('id')})
            if not d['data'] or (trang >= so_trang if so_trang else len(co) == truoc):
                break
            trang += 1
        if trang >= so_trang and len(co) >= pc.so(d.get('total_entries')):
            return list(co.values())
    raise pc.LoiPancake('POS Cake trả về thiếu dòng so với tổng số. CRM sẽ đọc lại ở lần sau')


def _mot_lan(goi, duong):
    """Danh sách trả hết trong một lần gọi, không chia trang."""
    ds = goi.get(duong).get('data')
    if not isinstance(ds, list):
        raise pc.LoiPancake('POS Cake trả về danh sách không đọc được')
    return [x for x in ds if isinstance(x, dict) and x.get('id')]


def _hang(goi, g):
    ds = _tron(goi, g + '/products/variations')
    return *doc_hang(ds), ds


def lay(goi, ch, tu, quet):
    """{phần: dữ liệu hoặc LoiPancake}. Thiếu quyền phần nào thì các phần còn lại vẫn đọc."""
    g, nhan, kq = f"/shops/{ch['shop']}", pc.TIEN_TE.get(ch['tien_te'], 1), {}
    for k, fn in (('hang', lambda: _hang(goi, g)),
                  ('kho', lambda: {(k := chuoi(x['id'], 60),): (k, chuoi(x.get('name'), 100), chuoi(x.get('full_address') or x.get('address'), 300)) for x in _mot_lan(goi, g + '/warehouses')}),
                  ('combo', lambda: _gom_uu_dai('combo', _mot_lan(goi, g + '/combo_products'), nhan)),
                  ('km', lambda: _gom_uu_dai('km', _tron(goi, g + '/promotion_advance', 'page'), nhan)),
                  ('vc', lambda: _gom_uu_dai('vc', _tron(goi, g + '/vouchers', 'page'), nhan))):
        try:
            kq[k] = fn()
        except pc.LoiPancake as e:
            kq[k] = e
    return kq


# ---------- Đổi sang dạng gọn ----------
def _ton(bt, kho, w):
    co = w.get('remain_quantity', w.get('available_quantity'))
    an = bool(w.get('not_permission_view_quantity')) or (co is None and w.get('actual_remain_quantity') is None)
    s = lambda k: 0 if an else pc.so(w.get(k))
    try:
        tb = 0 if an else max(round(float(w.get('selling_avg') or 0), 3), 0)
    except (TypeError, ValueError, OverflowError):
        tb = 0
    return (bt, kho, 0 if an else pc.so(co), s('actual_remain_quantity'), s('waitting_quantity'), s('pending_quantity'), s('shipping_quantity'), s('returning_quantity'),
            s('defect_quantity'), tb if tb < 1e9 else 0, int(bool(w.get('nearly_out')) and not an), int(an))


def _thuoc_tinh(v):
    """(màu, size, phần còn lại)."""
    co, khac = {}, []
    for f in v.get('fields') if isinstance(v.get('fields'), list) else []:
        gt = chuoi(f.get('value'), 40) if isinstance(f, dict) else ''
        if gt:
            k = pc._loai_bt(bo_dau(f.get('name')))
            if k in ('mau_sac', 'size') and k not in co:
                co[k] = gt
            else:
                khac.append(gt)
    return co.get('mau_sac', ''), co.get('size', ''), ', '.join(khac)[:80]


def doc_hang(ds):
    """(biến thể, tồn), khóa là khóa chính của bảng."""
    bt, ton = {}, {}
    for v in ds:
        if v.get('is_removed'):
            continue
        k, p = chuoi(v['id'], 80), v.get('product') if isinstance(v.get('product'), dict) else {}
        bt[k,] = (k, chuoi(v.get('product_id'), 80) or k, chuoi(v.get('display_id'), 60), chuoi(p.get('display_id'), 60), chuoi(p.get('name') or v.get('name'), 150),
                  *_thuoc_tinh(v), int(bool(v.get('is_locked') or v.get('is_hidden'))))
        kho = [w for w in v.get('variations_warehouses') or [] if isinstance(w, dict) and w.get('warehouse_id')]
        for w in kho:
            r = _ton(k, chuoi(w['warehouse_id'], 60), w)
            ton[r[:2]] = r
        if not kho and v.get('remain_quantity') is not None:
            ton[k, ''] = _ton(k, '', {'remain_quantity': v['remain_quantity'], 'actual_remain_quantity': v['remain_quantity']})
    return bt, ton


def _luc(v):
    """Số giây, số mili giây hoặc chữ giờ UTC → giờ Việt Nam, '' nếu trống hay không đọc được."""
    try:
        if isinstance(v, str) and not v.strip().isdigit():
            return pc.gio_vn(v) if v.strip() else ''
        n = int(v or 0)
        return dt.datetime.fromtimestamp(n / 1000 if n > 1e11 else n, pc.VN).strftime('%Y-%m-%dT%H:%M:%S') if n > 0 else ''
    except (TypeError, ValueError, OverflowError, OSError):
        return ''


def _so_thuc(v):
    try:
        n = float(v or 0)
        return n if 0 < n < 1e12 else 0
    except (TypeError, ValueError):
        return 0


def _muc(d, nhan):
    """Mức giảm trong một khối {discount, is_percent}. '' nếu không có."""
    if not isinstance(d, dict):
        return ''
    n, toi_da = _so_thuc(d.get('discount')), _so_thuc(d.get('max_discount_by_percent'))
    if not n:
        return ''
    return f'Giảm {n:g}%'.replace('.', ',') + (f', tối đa {tien(int(toi_da) * nhan)}' if toi_da else '') if d.get('is_percent') else f'Giảm {tien(int(n) * nhan)}'


def _bac(ds, nhan):
    """Các bậc giảm theo số lượng hoặc theo tiền đơn."""
    kq = []
    for b in ds if isinstance(ds, list) else []:
        m = _muc(b, nhan)
        if m:
            tu, den = pc.so(b.get('from_quantity')), pc.so(b.get('to_quantity'))
            don = next((pc.so(b[k]) for k in ('from_price', 'order_price', 'min_price', 'from') if pc.so(b.get(k)) > 0), 0)
            kq.append(m + (f', mua {tu} đến {den} món' if tu > 1 and den > tu else f', mua từ {tu} món' if tu > 1 else f', đơn từ {tien(don * nhan)}' if don else ''))
    return kq


def _mon(x):
    """Một món trong combo, quà tặng hay khuyến mại. Tên để trống thì tra bảng pos_bt lúc xem."""
    for loai, khoa, trong in (('bt', 'variation_id', ('variation', 'variation_info')), ('sp', 'product_id', ('product',)), ('nhom', 'category_id', ('category',))):
        if x.get(khoa):
            t = next((x[k] for k in trong if isinstance(x.get(k), dict)), {})
            return {'loai': loai, 'id': chuoi(x[khoa], 80), 'ten': chuoi(t.get('name') or x.get('name'), 150), 'sl': max(pc.so(x.get('count') or x.get('quantity')), 1)}
    return None


def _cac_mon(ds):
    return [m for m in (_mon(x) for x in (ds if isinstance(ds, list) else []) if isinstance(x, dict)) if m]


def _chung(x):
    """Tên, hạn và điều kiện: cùng cách đọc cho combo và khuyến mại."""
    dk = [c for k, c in (('order_sources', 'Chỉ một số nguồn đơn'), ('customer_tags', 'Chỉ khách có thẻ riêng'), ('is_discount_in_birthday_customer', 'Khách có sinh nhật')) if x.get(k)]
    return {'ten': chuoi(x.get('name'), 200) or 'Không tên', 'tu': _luc(x.get('start_time')), 'den': _luc(x.get('end_time')), 'bat': x.get('is_activated') is not False, 'ship': bool(x.get('is_free_shipping')),
            'dk': dk, 'kho': [chuoi(k, 60) for k in x['warehouse_ids'] if isinstance(k, (str, int))] if isinstance(x.get('warehouse_ids'), list) else [], 'tang': _cac_mon(x.get('bonus_products') or x.get('bonus_items'))[:MON_TOI_DA]}


def doc_combo(x, nhan):
    mon = _cac_mon(x.get('variations'))
    for c in x.get('categories') if isinstance(x.get('categories'), list) else []:
        if isinstance(c, dict) and c.get('id'):
            mon.append({'loai': 'nhom', 'id': chuoi(c['id'], 80), 'ten': chuoi(c.get('name'), 150), 'sl': max(pc.so(c.get('quantity')), 1)})
    gia, pt = max(pc.so(x.get('value_combo')), 0) * nhan, bool(x.get('is_use_percent'))
    giam = '' if x.get('is_value_combo') else _muc({'discount': x.get('discount_by_percent' if pt else 'discount_amount'), 'is_percent': pt, 'max_discount_by_percent': x.get('max_discount_by_percent') if pt else 0}, nhan)
    bot = {} if not giam else {'pt': _so_thuc(x.get('discount_by_percent')), 'toi_da': int(_so_thuc(x.get('max_discount_by_percent'))) * nhan} if pt else {'tien': int(_so_thuc(x.get('discount_amount'))) * nhan}  # số để màn Lên đơn tính tiền
    return {**_chung(x), 'mon': mon[:MON_TOI_DA], 'so_mon': len(mon), 'gia': 0 if giam else gia, 'muc': [giam] if giam else [], 'bot': bot}


def doc_km(x, nhan):
    mon, tho = [], x.get('items') if isinstance(x.get('items'), list) else []
    for i in tho[:MON_TOI_DA]:
        m = _mon(i) if isinstance(i, dict) else None
        if m:
            gia = _so_thuc(i.get('fixed_prices'))
            m['muc'] = '; '.join([f'Giá {tien(int(gia) * nhan)}'] if gia else _bac(i.get('level_info'), nhan) or [t for t in (_muc(i.get('coupon_item_info'), nhan), _muc(i.get('discount_info_by_attachment_product'), nhan)) if t])
            mon.append(m)
    muc = [t for t in (_muc(x.get('coupon_info'), nhan), _muc(x.get('promo_code_info'), nhan)) if t] + _bac(x.get('arr_level_promotion'), nhan) + _bac(x.get('level_order_prices'), nhan)
    return {**_chung(x), 'ma': chuoi(x.get('display_id'), 60), 'mon': mon, 'so_mon': len(tho), 'gia': 0, 'muc': list(dict.fromkeys(muc))}


def _gom_uu_dai(loai, ds, nhan):
    doc = doc_combo if loai == 'combo' else doc_km
    return {(loai, k): (loai, k, json.dumps(doc(x, nhan), ensure_ascii=False)) for x in ds if not (x.get('is_removed') or x.get('is_deleted')) for k in [chuoi(x['id'], 80)]}


# ---------- Ghi ----------
def _khop(db, bang, so_khoa, moi, dk='1=1'):
    """Đưa bảng về đúng bằng moi ({khóa: dòng}), chỉ đụng dòng có đổi."""
    cu = {tuple(r)[:so_khoa]: tuple(r) for r in db.execute(f'SELECT * FROM {bang} WHERE {dk}')}
    cot = [r[1] for r in db.execute(f'PRAGMA table_info({bang})')]
    db.executemany(f"INSERT OR REPLACE INTO {bang} VALUES({','.join('?' * len(cot))})", [r for k, r in moi.items() if cu.get(k) != r])
    db.executemany(f"DELETE FROM {bang} WHERE {' AND '.join(c + '=?' for c in cot[:so_khoa])}", [k for k in cu if k not in moi])


def _hut(db, st, bt, ton):
    """Lời báo nếu lượt này rỗng hay hụt hơn nửa so với số đang có. Hụt lặp lại XAC_NHAN lượt liền thì tin là thật; rỗng thì không bao giờ xóa."""
    dem = lambda s: db.execute(s).fetchone()[0]
    cu, moi = [dem('SELECT COUNT(*) FROM pos_bt'), dem("SELECT COUNT(*) FROM pos_ton WHERE kho<>''")], [len(bt), sum(1 for k in ton if k[1])]
    if any(c and not m for c, m in zip(cu, moi)):
        st.pop('giam', None)
        return 'POS Cake trả về danh sách hàng rỗng. CRM giữ số tồn cũ'
    if not any(c >= NHO and m * 2 < c for c, m in zip(cu, moi)):
        st.pop('giam', None)
        return ''
    truoc = st.get('giam') or {}
    giong = truoc.get('so') and all(abs(a - b) <= max(a, b) * .05 for a, b in zip(truoc['so'], moi))
    st['giam'] = {'so': moi, 'lan': truoc['lan'] + 1 if giong else 1}
    if st['giam']['lan'] >= XAC_NHAN:
        st.pop('giam')
        return ''
    return 'POS Cake trả về ít mẫu hàng hơn hẳn lần trước. CRM giữ số tồn cũ và sẽ đọc lại'


def ghi(db, ch, d):
    st, loi = cau_hinh(db, TT_LUU), None
    if st.get('shop') != ch['shop']:  # đổi cửa hàng: số của cửa hàng cũ không còn nghĩa
        for b in ('pos_kho', 'pos_bt', 'pos_ton', 'pos_uu_dai'):
            db.execute(f'DELETE FROM {b}')
        st = {'shop': ch['shop']}
    for loai in ('combo', 'km', 'vc'):  # vc = mã giảm giá khách nhập khi mua
        e = d[loai] if isinstance(d[loai], pc.LoiPancake) else None
        st['loi_' + loai] = '' if not e else 'Khóa POS Cake chưa được xem phần này' if e.khoa else e.msg
        if not e:
            _khop(db, 'pos_uu_dai', 2, d[loai], f"loai='{loai}'")
            st['luc_' + loai] = bay_gio()
    if isinstance(d['hang'], pc.LoiPancake):
        loi = d['hang']
    else:
        bt, ton, goc = d['hang']
        st['loi_kho'] = '' if isinstance(d['kho'], dict) else 'Chưa đọc được danh sách kho ở POS Cake, kho mới mở có thể chưa hiện'
        kho = d['kho'] if isinstance(d['kho'], dict) else {tuple(r)[:1]: tuple(r) for r in db.execute('SELECT * FROM pos_kho')}  # không đọc được thì dùng danh sách lần trước
        if any((k[1],) in kho for k in ton):  # kho đã xóa ở POS Cake có thể còn sót trong mẫu hàng
            ton = {k: r for k, r in ton.items() if not k[1] or (k[1],) in kho}
        bao = _hut(db, st, bt, ton)
        if bao:
            loi = pc.LoiPancake(bao)
        else:
            _khop(db, 'pos_bt', 1, bt)
            _khop(db, 'pos_ton', 2, ton)
            pc.nap_sp(db, goc, pc.TIEN_TE.get(ch['tien_te'], 1), du=True)
            if kho:
                _khop(db, 'pos_kho', 1, kho)
            st['luc'] = bay_gio()
            ton_ngay.ghi(db)
    ghi_cau_hinh(db, TT_LUU, st)
    if loi:
        db.commit()  # giữ combo, khuyến mại và số lần hụt vừa ghi, rồi mới báo lỗi của phần tồn
        raise loi
