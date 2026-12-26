"""Hàng hoàn từ POS Cake: phiếu đổi trả của cửa hàng, và yêu cầu trả hàng trên sàn.

Mỗi phần nhớ riêng lần đọc xong gần nhất (cấu hình pancake_hoan): phần này hỏng vài giờ thì lần sau đọc bù, dù đơn hàng vẫn chạy và mốc chung đã đi tiếp.
Nối đơn đổi với đơn gốc là việc của pancake.lay_doi.
"""
import datetime as dt
import json
import logging
import time

from .. import core
from ..core import chuoi
from . import cau_hinh, ghi_cau_hinh, pancake as pc

MA, TEN, NHIP = 'hoan', 'Hàng hoàn', 300
CHONG = 1200        # đọc lùi so với lần trước
NGHI_SAN = 6 * 3600  # phần sàn vừa hỏng (thường do khóa thiếu quyền) thì chờ chừng này mới thử lại, khỏi làm chậm đơn hàng
TRANG_TOI_DA = 1000
LY_DO = {1: 'Do khách hàng', 2: 'Do nhân viên', 3: 'Hàng lỗi', 4: 'Do đơn vị vận chuyển', 5: 'Đổi hàng'}

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_phieu_tra(shop TEXT NOT NULL, ma TEXT NOT NULL, so TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 0, goc_ma TEXT NOT NULL DEFAULT '', goc_so TEXT NOT NULL DEFAULT '',
  doi_ma TEXT NOT NULL DEFAULT '', doi_so TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL DEFAULT '', sdt TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '', hang TEXT NOT NULL DEFAULT '[]', so_mon INTEGER NOT NULL DEFAULT 0,
  tien INTEGER NOT NULL DEFAULT 0, phi INTEGER NOT NULL DEFAULT 0, giam INTEGER NOT NULL DEFAULT 0, tao TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '', cap_nhat TEXT NOT NULL DEFAULT '', PRIMARY KEY(shop, ma));
CREATE INDEX IF NOT EXISTS i_pos_phieu_tra_tao ON pos_phieu_tra(tao);
CREATE TABLE IF NOT EXISTS pos_hoan_san(shop TEXT NOT NULL, ma TEXT NOT NULL, tt TEXT NOT NULL DEFAULT '', goc TEXT NOT NULL DEFAULT '', don_san TEXT NOT NULL DEFAULT '', san TEXT NOT NULL DEFAULT '', ten_san TEXT NOT NULL DEFAULT '',
  ly_do TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', hang TEXT NOT NULL DEFAULT '[]', tien INTEGER NOT NULL DEFAULT 0, ma_vd TEXT NOT NULL DEFAULT '', tao TEXT NOT NULL DEFAULT '', cap_nhat TEXT NOT NULL DEFAULT '', PRIMARY KEY(shop, ma));
CREATE INDEX IF NOT EXISTS i_pos_hoan_san_tao ON pos_hoan_san(tao);
CREATE INDEX IF NOT EXISTS i_don_pos_tt ON don_pos(tt_goc);
"""


# ---------- Đổi sang dạng gọn ----------
def _gio(v):
    try:
        return pc.gio_vn(v) if v else ''
    except (ValueError, TypeError):
        return ''


def _utc(v):
    """Lúc cập nhật, giữ phần lẻ giây để so bản nào mới hơn."""
    try:
        return pc._utc(v).strftime('%Y-%m-%dT%H:%M:%S.%f') if v else ''
    except (ValueError, TypeError):
        return ''


def _tu_dien(v):
    return v if isinstance(v, dict) else {}


def _ds(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def _chu(v):
    return json.dumps(v, ensure_ascii=False)


def doc_phieu(p, shop, tien_te):
    doi, goc = _tu_dien(p.get('order')), _tu_dien(p.get('order_to_returned'))
    nhan = pc.TIEN_TE.get(goc.get('order_currency') or doi.get('order_currency') or tien_te, 1)
    hang = []
    for i in _ds(p.get('returned_items')):
        d = pc._dong({**i, 'quantity': i.get('returned_quantity')}, nhan)
        if d['so_luong']:
            hang.append({k: d[k] for k in ('ma_ngoai', 'ten', 'mau_sac', 'size', 'so_luong', 'gia')})
    doi_ma, goc_ma = chuoi(doi.get('system_id'), 60), chuoi(goc.get('system_id'), 60)
    co_doi = doi_ma != goc_ma
    return dict(shop=shop, ma=str(p['id']), so=chuoi(p.get('display_id') or p['id'], 40), tt=pc.so(p.get('status')), goc_ma=goc_ma, goc_so=chuoi(goc.get('id'), 40),
                doi_ma=doi_ma if co_doi else '', doi_so=chuoi(doi.get('id'), 40) if co_doi else '', ten=chuoi(p.get('bill_full_name') or goc.get('bill_full_name'), 100),
                sdt=pc.sdt_that(p.get('bill_phone_number')) or pc.sdt_that(goc.get('bill_phone_number')),
                ly_do=chuoi(goc.get('returned_reason_name'), 300) or LY_DO.get(pc.so(goc.get('returned_reason')), ''), hang=_chu(hang), so_mon=sum(d['so_luong'] for d in hang),
                tien=sum(d['so_luong'] * d['gia'] for d in hang), phi=pc.so(p.get('returned_fee')) * nhan, giam=pc.so(p.get('discount')) * nhan, tao=_gio(p.get('inserted_at')),
                xong=max((_gio(h.get('updated_at') or h.get('inserted_at')) for h in _ds(p.get('status_histories')) if h.get('status') is not None and pc.so(h['status']) == 1), default=''),
                cap_nhat=_utc(p.get('updated_at')))


def doc_san(p, shop, tien_te):
    nhan = pc.TIEN_TE.get(tien_te, 1)
    hang = [{'ten': chuoi(i.get('name'), 150) or 'Hàng không tên', 'ma': chuoi(i.get('variation_sku') or i.get('item_sku'), 60), 'so_luong': pc.so(i.get('amount')), 'tien': pc.so(i.get('refund_amount')) * nhan}
            for i in _ds(p.get('items'))]
    return dict(shop=shop, ma=str(p['id']), tt=chuoi(p.get('status'), 60), goc=chuoi(p.get('original_order'), 80), don_san=chuoi(p.get('order_id'), 80), san=chuoi(p.get('marketplace_id'), 60),
                ten_san=chuoi(p.get('marketplace_shop_name'), 100), ly_do=chuoi(p.get('reason'), 300), ghi_chu=chuoi(p.get('note'), 500), hang=_chu(hang), tien=pc.so(p.get('amount')) * nhan,
                ma_vd=chuoi(p.get('tracking_number'), 60), tao=_gio(p.get('inserted_at')), cap_nhat=_utc(p.get('updated_at')))


# ---------- Gọi mạng ----------
def _doc(goi, duong, doi, **q):
    """Đọc mọi trang, đổi sang dạng gọn ngay từng trang. Tài liệu không hứa phiếu trả có total_pages, nên không có thì đọc tới khi hết dòng mới."""
    kq, thay, hong = {}, set(), 0
    for trang in range(1, TRANG_TOI_DA + 1):
        d = goi.get(duong, page_size=pc.MOI_TRANG, page=trang, **q)
        if not isinstance(d.get('data'), list):
            raise pc.LoiPancake('POS Cake trả về danh sách hàng hoàn không đọc được')
        ds, cu = _ds(d['data']), len(thay)
        thay |= {str(p.get('id')) for p in ds}
        for p in ds:
            try:
                r = doi(p)
            except (KeyError, ValueError, TypeError, AttributeError):
                hong += 1
                continue
            kq[r['ma']] = r
        if len(thay) == cu or (d.get('total_pages') is not None and trang >= pc.so(d['total_pages'])):
            break
    if hong:
        logging.warning('Pancake: %s phiếu hoàn chưa đọc được', hong)
    return list(kq.values())


def _dau_tien(ch, nay):
    """Lần đầu: từ nửa đêm của ngày bắt đầu lấy đơn (pancake.cau_hinh_bat để tu_ngay là ngày kế sau ngày đó)."""
    try:
        return int((dt.datetime.fromisoformat(ch['tu_ngay']).replace(tzinfo=pc.VN) - dt.timedelta(days=1)).timestamp())
    except (KeyError, ValueError, TypeError):
        return nay - pc.so(ch.get('ngay')) * 86400


def lay(goi, ch, tu, quet):
    nay, shop, te = int(time.time()), ch['shop'], ch['tien_te']
    with core.doc() as db:
        nho = cau_hinh(db, pc.NGUON + '_hoan')
    if nho.get('lan') != ch['lan']:
        nho = {'lan': ch['lan']}
    bat_dau = lambda k: max(min(tu, nho[k] - CHONG if nho.get(k) else _dau_tien(ch, nay)), 0)
    moc = min(goi.gio or nay, nay)
    d = {'phieu': _doc(goi, f'/shops/{shop}/orders_returned', lambda p: doc_phieu(p, shop, te), update_status='updated_at', start_time=bat_dau('phieu'), end_time=nay + 86400), 'san': []}
    nho['phieu'] = moc
    if quet or not nho.get('san_loi') or nay - nho.get('san_thu', 0) >= NGHI_SAN:
        nho.update(san_thu=nay, san_loi='')
        try:
            d['san'] = _doc(goi, f'/shops/{shop}/marketplace/reverse_order', lambda p: doc_san(p, shop, te), **{'type_of_filter_time': 'updated_at', 'time[]': [bat_dau('san'), nay + 86400]})
            nho['san'] = moc
        except pc.LoiPancake as e:
            nho['san_loi'] = 'Khóa API chưa được xem phần này' if e.khoa else e.msg
    return {**d, 'nho': nho}


# ---------- Ghi ----------
def _ghi_bang(db, bang, ds):
    if not ds:
        return
    cot = list(ds[0])
    sau = [c for c in cot if c not in ('shop', 'ma')]
    db.executemany(f"""INSERT INTO {bang}({','.join(cot)}) VALUES({','.join(':' + c for c in cot)}) ON CONFLICT(shop,ma) DO UPDATE SET {','.join(f'{c}=excluded.{c}' for c in sau)}
        WHERE excluded.cap_nhat>={bang}.cap_nhat AND ({','.join(f'{bang}.{c}' for c in sau)}) IS NOT ({','.join('excluded.' + c for c in sau)})""", ds)


def ghi(db, ch, d):
    _ghi_bang(db, 'pos_phieu_tra', d['phieu'])
    _ghi_bang(db, 'pos_hoan_san', d['san'])
    ghi_cau_hinh(db, pc.NGUON + '_hoan', d['nho'])
