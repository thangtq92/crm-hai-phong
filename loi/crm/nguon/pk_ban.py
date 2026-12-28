"""Nguồn bán từ POS Cake: tên nguồn đơn và Page, thẻ đơn, số thống kê theo ngày, chi quảng cáo. Báo cáo Nguồn bán (api_pos_ban.py) dùng.

Bốn phần nhỏ độc lập: phần nào khóa chưa được xem hay trả về lạ thì giữ số cũ của phần đó, các phần khác vẫn ghi."""
import datetime as dt
import json
import logging
import time

from .. import core
from ..core import bay_gio, chuoi, cong_ngay, hom_nay, rows
from . import cau_hinh, ghi_cau_hinh, pancake as pc

MA, TEN, NHIP = 'ban', 'Nguồn bán', 3600
NHO = pc.NGUON + '_ban'  # nơi nhớ lúc đọc và lỗi của từng phần nhỏ
NGAY, NGAY_QUET = 7, 31
NHIP_QC = 6 * 3600       # danh sách chiến dịch nặng, đọc thưa hơn
CHUA_CHOT = (0, 17)      # đơn Mới, Chờ xác nhận: thống kê POS Cake chưa tính là đơn chốt

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_nguon(shop TEXT NOT NULL, id TEXT NOT NULL, ten TEXT NOT NULL, cha TEXT NOT NULL DEFAULT '', PRIMARY KEY(shop, id));
CREATE TABLE IF NOT EXISTS pos_the(shop TEXT NOT NULL, id TEXT NOT NULL, ten TEXT NOT NULL, mau TEXT NOT NULL DEFAULT '', PRIMARY KEY(shop, id));
CREATE TABLE IF NOT EXISTS pos_ban_ngay(shop TEXT NOT NULL, ngay TEXT NOT NULL, so INTEGER NOT NULL, hang INTEGER NOT NULL, giam INTEGER NOT NULL, ship INTEGER NOT NULL, cod INTEGER NOT NULL,
  hoan_so INTEGER NOT NULL, hoan_hang INTEGER NOT NULL, hoan_giam INTEGER NOT NULL, PRIMARY KEY(shop, ngay));
CREATE TABLE IF NOT EXISTS pos_tk_qc(shop TEXT NOT NULL, id TEXT NOT NULL, ten TEXT NOT NULL, tt INTEGER NOT NULL DEFAULT 0, tien_te TEXT NOT NULL DEFAULT '', PRIMARY KEY(shop, id));
CREATE TABLE IF NOT EXISTS pos_camp(shop TEXT NOT NULL, id TEXT NOT NULL, ten TEXT NOT NULL, tt TEXT NOT NULL DEFAULT '', tk TEXT NOT NULL DEFAULT '', tien_te TEXT NOT NULL DEFAULT '',
  chi REAL NOT NULL DEFAULT 0, qc TEXT NOT NULL DEFAULT '[]', PRIMARY KEY(shop, id));
"""
_qc_luc = {}  # {lần bật: lúc đọc chiến dịch gần nhất}


def _ds(d):
    ds = d.get('data')
    if not isinstance(ds, list):
        raise ValueError
    return [x for x in ds if isinstance(x, dict)]


def _dau_ngay(ngay):
    return dt.datetime.fromisoformat(ngay).replace(tzinfo=pc.VN)


def _ngay_cua(v):
    """Ngày của một dòng thống kê. Có thể là '2026-12-18', hoặc nửa đêm Việt Nam viết theo giờ UTC ('...T17:00:00Z')."""
    s = str(v or '').replace(' ', 'T')
    try:
        return pc.gio_vn(s)[:10] if 'T17:00' in s else dt.date.fromisoformat(s[:10]).isoformat()
    except ValueError:
        return ''


def lay_ngay(goi, ch, so_ngay):
    """{ngày: (đơn chốt, tiền hàng, giảm, phí giao, thu hộ, đơn hoàn, tiền hàng hoàn, giảm của đơn hoàn)}, tính theo ngày tạo đơn. Ngày không có dòng nào là 0 đơn."""
    tu, nhan = cong_ngay(hom_nay(), 1 - so_ngay), pc.TIEN_TE.get(ch['tien_te'], 1)
    z = lambda ngay, lui=0: (_dau_ngay(ngay).astimezone(dt.timezone.utc) - dt.timedelta(seconds=lui)).strftime('%Y-%m-%dT%H:%M:%SZ')
    ds = _ds(goi.get(f"/shops/{ch['shop']}/analytics/sale", **{'split_by[]': 'Time.day'}, since=z(tu), until=z(cong_ngay(hom_nay(), 1), 1),
                     success_status='1', success_record='inserted_at', returned_record='inserted_at'))
    kq = {cong_ngay(tu, i): [0] * 8 for i in range(so_ngay)}
    doc = 0
    for r in ds:
        ngay = _ngay_cua(r.get('Time.day'))
        doc += bool(ngay)
        if ngay in kq:
            tot, hoan = (r.get(k) if isinstance(r.get(k), dict) else {} for k in ('success', 'returned'))
            v = [pc.so(tot.get('order_count')), *(pc.so(tot.get(k)) * nhan for k in ('price', 'discount', 'shipping_fee', 'cod')),
                 pc.so(hoan.get('order_count')), *(pc.so(hoan.get(k)) * nhan for k in ('price', 'discount'))]
            kq[ngay] = [a + b for a, b in zip(kq[ngay], v)]
    if ds and not doc:  # dạng trả về lạ: thà giữ số cũ còn hơn ghi toàn số 0
        raise ValueError
    return {k: tuple(v) for k, v in kq.items()}


def _thuc(v):
    try:
        return max(float(v or 0), 0)
    except (TypeError, ValueError):
        return 0


def lay_camp(goi, ch):
    tu = cong_ngay(hom_nay(), 1 - NGAY)
    kq = {}
    for c in goi.doc_het(f"/shops/{ch['shop']}/ads_manager/campaigns_v2", 'page', start_time=int(_dau_ngay(tu).timestamp()), end_time=int(time.time())):
        so, tk = (c.get(k) if isinstance(c.get(k), dict) else {} for k in ('insights', 'ad_account'))
        chi, qc = _thuc(so.get('spend')), so.get('ad_ids') if isinstance(so.get('ad_ids'), list) else []
        if c.get('id') and (chi or qc):
            kq[chuoi(c['id'], 60)] = (chuoi(c.get('name'), 200) or f"Chiến dịch {c['id']}", chuoi(c.get('effective_status') or c.get('status'), 30), chuoi(tk.get('name') or tk.get('id'), 100),
                                      chuoi(tk.get('currency'), 10), chi, json.dumps([str(i)[:60] for i in qc[:2000]]))
    return {'tu': tu, 'luc': bay_gio(), 'ds': kq}


def lay(goi, ch, tu, quet):
    goc, kq, loi, cuoi = f"/shops/{ch['shop']}", {}, {}, None

    def thu(ma, fn):
        nonlocal cuoi
        try:
            kq[ma] = fn()
        except pc.LoiPancake as e:
            loi[ma], cuoi = 'Khóa API chưa được xem phần này' if e.khoa else e.msg, e
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            logging.warning('Pancake: phần %s, mục %s trả về lạ (%s)', MA, ma, type(e).__name__)
            loi[ma] = 'CRM chưa đọc được phần này'

    ten = lambda x: chuoi(x.get('name'), 100) or str(x['id'])
    thu('nguon', lambda: {chuoi(x['id'], 60): (ten(x), chuoi(x.get('parent_id'), 60)) for x in _ds(goi.get(goc + '/order_source')) if x.get('id') is not None})
    thu('the', lambda: {chuoi(x['id'], 60): (ten(x), chuoi(x.get('color'), 20)) for x in _ds(goi.get(goc + '/orders/tags')) if x.get('id') is not None})
    thu('ngay', lambda: lay_ngay(goi, ch, NGAY_QUET if quet else NGAY))
    if quet or time.time() - _qc_luc.get(ch['lan'], 0) >= NHIP_QC:
        thu('tk', lambda: {chuoi(x['id'], 60): (ten(x), pc.so(x.get('account_status')), chuoi(x.get('currency'), 10)) for x in goi.doc_het(goc + '/ads_manager/ad_accounts', 'page') if x.get('id')})
        thu('qc', lambda: lay_camp(goi, ch))
        if 'qc' in kq:
            _qc_luc[ch['lan']] = time.time()
    if not kq and cuoi:
        raise cuoi
    return {'kq': kq, 'loi': loi}


def _thay(db, bang, shop, cot, moi, bo=True):
    """Chỉ ghi dòng có đổi. moi = {khóa: các cột còn lại}; bo: xóa dòng không còn ở POS Cake."""
    cu = {r[0]: tuple(r)[1:] for r in db.execute(f"SELECT {','.join(cot)} FROM {bang} WHERE shop=?", (shop,))}
    db.executemany(f"INSERT OR REPLACE INTO {bang}(shop,{','.join(cot)}) VALUES(?{',?' * len(cot)})", [(shop, k, *v) for k, v in moi.items() if cu.get(k) != v])
    if bo and moi:
        db.executemany(f'DELETE FROM {bang} WHERE shop=? AND {cot[0]}=?', [(shop, k) for k in cu if k not in moi])


def ghi(db, ch, d):
    kq, shop, nho = d['kq'], ch['shop'], cau_hinh(db, NHO)
    if nho.get('shop') != shop:
        nho = {'shop': shop}
    for ma, bang, cot in (('nguon', 'pos_nguon', ('id', 'ten', 'cha')), ('the', 'pos_the', ('id', 'ten', 'mau')), ('tk', 'pos_tk_qc', ('id', 'ten', 'tt', 'tien_te'))):
        if ma in kq:
            _thay(db, bang, shop, cot, kq[ma])
    if 'ngay' in kq:
        _thay(db, 'pos_ban_ngay', shop, ('ngay', 'so', 'hang', 'giam', 'ship', 'cod', 'hoan_so', 'hoan_hang', 'hoan_giam'), kq['ngay'], bo=False)
    if 'qc' in kq:
        _thay(db, 'pos_camp', shop, ('id', 'ten', 'tt', 'tk', 'tien_te', 'chi', 'qc'), kq['qc']['ds'])
        if not kq['qc']['ds']:  # 7 ngày qua không chạy quảng cáo
            db.execute('UPDATE pos_camp SET chi=0 WHERE shop=? AND chi<>0', (shop,))
        nho.update(qc_tu=kq['qc']['tu'], qc_luc=kq['qc']['luc'])
    nay = bay_gio()
    nho['luc'] = {**nho.get('luc', {}), **dict.fromkeys(kq, nay)}
    nho['loi'] = {**{k: v for k, v in nho.get('loi', {}).items() if k not in kq}, **d['loi']}
    ghi_cau_hinh(db, NHO, nho)


def ten_nguon(db, shop):
    return {r['id']: r['ten'] for r in rows(db.execute('SELECT id,ten FROM pos_nguon WHERE shop=?', (shop,)))}


def _camp(db, shop):
    """(mọi chiến dịch, {mã quảng cáo: chiến dịch}, {mã hoặc tên: chiến dịch})."""
    ds = rows(db.execute('SELECT * FROM pos_camp WHERE shop=?', (shop,)))
    return ds, {q: c for c in ds for q in json.loads(c['qc'])}, {**{c['ten']: c for c in ds}, **{c['id']: c for c in ds}}
