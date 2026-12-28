"""Đối chiếu POS, phần chạy: đọc hai bên rồi so ở luồng riêng, nhớ kết quả, đọc lại đúng một đơn. Lượt tự chạy mỗi đêm ở pk_dc.py.

Không giữ khóa CSDL, không chiếm lượt đọc của người khác trong lúc chờ mạng. Kết quả là ảnh chụp hai bên cùng một lúc, nhớ NHO giây để lật trang, lọc mà không đọc lại POS Cake."""
import datetime as dt
import logging
import threading
import time

from .. import core
from . import dc_doc as doc, dc_so, dc_theo, dc_tong, lay_khoa, pancake as pc

NHO = 300       # giây nhớ kết quả
NHO_LOI = 20    # giây nhớ lời báo lỗi, đủ để màn hình đang chờ đọc được
HAN_DOC = 300   # giây tối đa cho một lượt đọc
NHO_BAN, NHO_DON = 6, 40000  # số kết quả và tổng số đơn nhớ cùng lúc: đo 28/12/2026 với 20.000 đơn, mỗi đơn khớp 1,4 KB, mỗi đơn lệch 4,3 KB


# ---------- So ----------
def _moi_tu(goi):
    return dt.datetime.fromtimestamp(goi.gio - doc.VUA_DOI, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')


def _so(goi, ch, pos, noi, custom, ky, tim, ca=False):
    ids = {r['id'] for r in (*noi.values(), *custom.values(), *ky) if r['id']}
    with core.doc() as db:
        doc.chuan_mon(db, pos.values())
        doc.dem_mon(db, pos, noi, custom)
        mon, nv = doc.mon_crm(db, ids), {k: v.get('uid') for k, v in pc.ds_nv(db).items()}
    for n in pos.values():
        if not doc.cua(n, noi, custom):
            n['so_mon'] = sum(m.sl for m in n['mon'])
    return dc_so.so_het(pos, noi, custom, ky, tim, mon, nv, _moi_tu(goi), ch.get('tu_ngay', ''), ca)


def lam(ch, tu, den, bao=lambda da, tong: None, goi=None):
    """Đọc hai bên rồi so. Gọi ngoài mọi khóa."""
    goi, shop = goi or pc.Goi(lay_khoa(pc.NGUON), HAN_DOC), ch['shop']
    pos = doc.doc_khoang(goi, ch, tu, den, bao)
    with core.doc() as db:
        noi, custom, ky = doc.theo_ma(db, shop, pos), doc.theo_custom(db, pos), doc.trong_ky(db, shop, tu, den)
    da = {r['id'] for r in (*noi.values(), *custom.values()) if r['id']}
    vang = [r for r in ky if r['ma_ngoai'] and r['id'] not in da]
    tim = doc.tim_vang(goi, ch, tu, den, vang, pos) if vang else {}
    noi.update({r['ma_ngoai']: r for r in vang if r['ma_ngoai'] in pos})
    return dc_tong.tong_hop(*_so(goi, ch, pos, noi, custom, ky, tim), doc=len(pos))


def lam_mot(ch, khoa, so='', goi=None):
    """(dòng, {tên mã hàng}) của đúng một đơn, đọc lại ngay lúc này. khoa: 'p' + system_id hoặc 'c' + id đơn CRM. Dòng là None nếu cả hai bên không còn."""
    goi, shop = goi or pc.Goi(lay_khoa(pc.NGUON), 30), ch['shop']
    with core.doc() as db:
        ky = doc.don_crm(db, shop, int(khoa[1:])) if khoa[0] == 'c' else []
        ma = ky[0]['ma_ngoai'] if ky else khoa[1:] if khoa[0] == 'p' else ''
        noi = doc.theo_ma(db, shop, [ma]) if ma else {}
    n = doc.doc_mot(goi, ch, ma, so or (noi.get(ma) or {}).get('so') or '') if ma else None
    goi.gio = goi.gio or time.time()  # đơn chưa sang POS Cake: không có gì để hỏi bên đó
    pos = {ma: n} if n else {}
    with core.doc() as db:  # đọc lại sau khi chờ mạng, để hai bên cùng một lúc
        noi, custom = doc.theo_ma(db, shop, [ma]) if ma else {}, doc.theo_custom(db, pos)
        oid = (noi.get(ma) or {}).get('id') or (int(khoa[1:]) if khoa[0] == 'c' else 0)
        ky = doc.don_crm(db, shop, oid) if oid and not n else []
    dong, ten = _so(goi, ch, pos, noi, custom, ky, {r['id']: '' for r in ky}, ca=True)
    return (dong[0] if dong else None), ten


# ---------- Nhớ kết quả, chạy nền ----------
_giu, LUOT, _kho = threading.Lock(), threading.Lock(), {}  # LUOT: cả phần mềm mỗi lúc một lượt đọc


def _chay(khoa, v, ch, tu, den):
    def bao(da, tong):
        v.update(da_doc=da, so_tong=tong)
    with LUOT:
        try:
            v['kq'] = lam(ch, tu, den, bao)
            _luu(ch, v['kq'], tu, den)
        except pc.LoiPancake as e:
            v['loi'] = e.msg
        except Exception as e:  # không ghi nội dung lỗi, có thể kèm dữ liệu khách
            logging.error('Đối chiếu POS: hỏng (%s)', type(e).__name__)
            v['loi'] = 'CRM gặp lỗi khi so hai bên. Bấm Đọc lại để thử lần nữa'
    v['xong'] = time.monotonic()


def _luu(ch, kq, tu, den):
    with pc._ghi() as db:
        dc_theo.ghi(db, ch['shop'], [*kq['dong'], *kq['ds_rieng']], tu, den)
        dc_theo.ghi_ngay(db, ch['shop'], kq, tu, den, ch.get('tu_ngay', ''))


def _ma(ch, tu, den):
    return ch['shop'], ch['lan'], tu, den


def lay(ch, tu, den, lai=False):
    """Kết quả đang nhớ; chưa có hoặc lai=True thì mở lượt đọc mới ở nền. {kq, loi, xong, da_doc, so_tong}."""
    khoa, nay = _ma(ch, tu, den), time.monotonic()
    with _giu:
        for k in [k for k, v in _kho.items() if v['xong'] and nay - v['xong'] > (NHO_LOI if v['loi'] else NHO)]:
            del _kho[k]
        v = _kho.get(khoa)
        if v and not (lai and v['xong']):
            return v
        while (len(_kho) >= NHO_BAN or sum(len(v['kq']['dong']) for v in _kho.values() if v['kq']) > NHO_DON) and (cu := next((k for k, x in _kho.items() if x['xong']), None)):
            del _kho[cu]
        v = _kho[khoa] = dict(kq=None, loi='', xong=0, da_doc=0, so_tong=0)
    threading.Thread(target=_chay, args=(khoa, v, ch, tu, den), daemon=True).start()
    return v


def dang_nho(ch, tu, den):
    """Kết quả đã xong của khoảng này, None nếu chưa có. Không mở lượt đọc mới."""
    v = _kho.get(_ma(ch, tu, den))
    return v['kq'] if v and v['xong'] else None


def tim_dong(kq, khoa):
    return next((r for r in (*kq['dong'], *kq['ds_rieng']) if r['khoa'] == khoa), None) if kq else None


def doc_lai_mot(ch, khoa, so, tu, den):
    """Đọc lại một đơn, ghi sổ theo dõi, sửa luôn kết quả đang nhớ. Gọi khi đã nhả khóa và lượt đọc."""
    r, ten = lam_mot(ch, khoa, so)
    with pc._ghi() as db:
        dc_theo.ghi(db, ch['shop'], [r] if r else [])
        if not r or r['khoa'] != khoa:
            dc_theo.dong_le(db, ch['shop'], khoa)
    with _giu:
        v = _kho.get(_ma(ch, tu, den))
        if v and v['kq']:
            v['kq'] = dc_tong.thay(v['kq'], khoa, r if r and tu <= r['ngay'] <= den else None, ten)
    return r
