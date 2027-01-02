"""Chặn đơn dễ hoàn trước khi gửi, và điểm rủi ro kèm lý do của từng đơn chưa gửi.

Chặn mặc định tắt, mỗi dự án tự bật (settings KHOA_BAT). Tắt thì đơn gửi như thường, không giữ, không ghi đo; điểm và gợi ý vẫn có.
Hai việc tách nhau:
- Chặn (ly_do_chan): số từng hoàn từ HAY_HOAN trở lên, hoặc đơn thiếu địa chỉ. Phải có kết quả gọi "Đã xác nhận", hoặc quản lý bỏ qua kèm lý do.
  Mọi đường gửi từ CRM đều hỏi cửa này: đổi bước sang Đang giao (từng đơn, hàng loạt), Đi đơn, và lệnh tạo đơn ở nơi bán.
- Điểm (cham): chỉ để gợi ý gọi trước, xin cọc. Điểm cao mà không trúng luật chặn thì vẫn gửi được.
Số chưa có đơn nào nhận hay hoàn là chưa biết tỷ lệ: không chặn. Nơi bán chỉ cảnh báo mà không có số đơn cũng vậy, chỉ cộng điểm."""
import json
import re
import statistics
import time
from collections import Counter

from . import ban_do, core, don_pos, don_xl, nguon, phieu_giam
from .core import Loi, bay_gio, bo_dau, cong_ngay, hom_nay, nhat_ky, nho, one, rows
from .doanh_so import CHUA_LEN, LUC_XONG
from .don_pos import HAY_HOAN

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS don_chan(order_id INTEGER PRIMARY KEY, vi TEXT NOT NULL DEFAULT '', diem INTEGER NOT NULL DEFAULT 0, bo_ly_do TEXT NOT NULL DEFAULT '', bo_boi INTEGER,
  bo_luc TEXT NOT NULL DEFAULT '', gui_luc TEXT NOT NULL DEFAULT '', gui_boi INTEGER);
"""
CHO, KHOA_MOC = 'Chờ giao', 'chan_hoan_tu'  # settings: giờ đơn đầu tiên được gửi khi đã có cửa này, mốc để so trước và sau
KHOA_BAT = 'chan_hoan_bat'  # settings: true là đang chặn, không có thì tắt
DAU_CHAN, DAU_GIU = 'Phải gọi xác nhận trước khi gửi', 'Chưa gửi được'
CONG = dict(hay_hoan=50, thieu_dc=25, gia_cao=15, tinh=10, quen=-30)
MUC = (('cao', 'Rủi ro cao', 60), ('nen', 'Nên gọi', 30), ('thap', 'Rủi ro thấp', 0))
TEN_MUC = {k: t for k, t, _ in MUC}
NGAY_NEN, IT_DON = 90, 20  # mức chung tính trên chừng này ngày; tỉnh hoặc shop chưa đủ số đơn này thì chưa so
LY_DO_IT_NHAT = 5  # chữ

_SO_NHA = re.compile(r'\d|\b(thon|xom|ap|khu|to|doi|ban|buon|lang|ngo|ngach|hem|duong|pho|so nha|toa|chung cu|cong ty|truong|cho|benh vien|kcn)\b')
_BO = re.compile(r'\b(thanh pho|thi xa|lang son)\b')  # tên tỉnh, thành trùng chữ với phố, xã, làng
_XA = re.compile(r'\b(phuong|xa|thi tran|tt|p|x|f)\b|\bp\d|,.*,')  # hoặc đủ từ ba phần cách nhau bằng dấu phẩy


class Chan(Loi):
    """Đơn bị chặn gửi, để màn hình biết mà mở hộp gọi xác nhận."""
    goi = True


class ChoDuyet(Chan):
    """Đơn đổi hàng thu thiếu chưa được duyệt: gọi khách không gỡ được, phải có người duyệt."""
    goi = False


# ---------- Công tắc ----------
def bat(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA_BAT,)).fetchone()
    return bool(r and json.loads(r[0]))


def dat_bat(db, moi, uid):
    """Bật hoặc tắt chặn của dự án. Bật thì đo lại từ đơn gửi đầu tiên sau đó; tắt thì các đơn đang giữ chạy tiếp. Trả số đơn vừa thả."""
    if moi == bat(db):
        return 0
    db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', (KHOA_BAT, json.dumps(moi)))
    if moi:
        db.execute('DELETE FROM settings WHERE key=?', (KHOA_MOC,))
    n = 0 if moi else _tha(db)
    nhat_ky(db, uid, 'Bật chặn đơn dễ hoàn' if moi else 'Tắt chặn đơn dễ hoàn', f'{n} đơn đang giữ được gửi tiếp' if n else '')
    return n


# ---------- Luật ----------
def thieu_dia_chi(dc):
    """2: không có, hoặc chỉ có tên tỉnh, huyện. 1: thiếu số nhà, thôn xóm hoặc phường xã. 0: đủ."""
    dc = (dc or '').strip()
    if not dc or dc.startswith('(POS Cake'):
        return 2
    s = _BO.sub(' ', bo_dau(dc))
    return (not _SO_NHA.search(s)) + (not _XA.search(s))


def hoan_nhieu(nhan, hoan):
    return hoan >= HAY_HOAN[0] and hoan * 100 >= HAY_HOAN[1] * (nhan + hoan)


def ly_do_chan(nhan, hoan, dc):
    """Các lý do phải gọi mới được gửi, rỗng là không chặn."""
    kq = [f'khách đã hoàn {hoan}/{nhan + hoan} đơn'] if hoan_nhieu(nhan, hoan) else []
    return kq + (['đơn thiếu địa chỉ'] if thieu_dia_chi(dc) == 2 else [])


def cham(nhan, hoan, canh, dc, tien, tinh, nen):
    """(điểm, [(cộng, lý do)]). canh: nơi bán đang cảnh báo số này. nen: mức chung của shop, xem nen_chung."""
    ly, tl = [], nen['tinh'].get(tinh)
    if hoan_nhieu(nhan, hoan):
        ly.append((CONG['hay_hoan'], f'Đã hoàn {hoan}/{nhan + hoan} đơn'))
    elif canh:
        ly.append((CONG['hay_hoan'], 'Số bị báo xấu'))
    if thieu_dia_chi(dc):
        ly.append((CONG['thieu_dc'], 'Địa chỉ thiếu số nhà hoặc phường xã'))
    if nen['giua'] and tien >= 2 * nen['giua']:
        ly.append((CONG['gia_cao'], 'Giá trị từ gấp đôi đơn thường'))
    if tl is not None and nen['tl'] is not None and tl > nen['tl']:
        ly.append((CONG['tinh'], f'{ban_do.TEN_TINH[tinh]} hoàn {tl:.0f}%, mức chung {nen["tl"]:.0f}%, tính {NGAY_NEN} ngày qua'))
    if nhan >= 2 and not hoan:
        ly.append((CONG['quen'], f'Khách quen, đã nhận {nhan} đơn'))
    return max(sum(c for c, _ in ly), 0), ly


def muc(diem):
    return next(k for k, _, tu in MUC if diem >= tu)


def nen_chung(db, den=None):
    """Mức giữa của giá trị đơn, tỷ lệ hoàn chung và từng tỉnh, trong NGAY_NEN ngày tới trước ngày den."""
    den = den or cong_ngay(hom_nay(), 1)
    ds = db.execute(f"""SELECT o.status, o.total, o.address, COALESCE(p.tinh,'') FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id
        WHERE o.loai='Bán' AND o.status IN('Giao thành công','Hoàn hàng') AND NOT {CHUA_LEN} AND {LUC_XONG}>=? AND {LUC_XONG}<?""", (cong_ngay(den, -NGAY_NEN), den)).fetchall()
    tong, hoan, tien = Counter(), Counter(), [r[1] for r in ds if r[1] > 0]
    for tt, _, dc, tinh in ds:
        t = tinh_cua(tinh, dc)
        tong[t] += 1
        hoan[t] += tt == 'Hoàn hàng'
    return dict(giua=statistics.median(tien) if len(tien) >= IT_DON else 0, tl=sum(hoan.values()) * 100 / len(ds) if len(ds) >= IT_DON else None,
                tinh={t: hoan[t] * 100 / n for t, n in tong.items() if n >= IT_DON and t != ban_do.CHUA_RO})


_nho_nen = {}  # {'': (giờ tính, ngày, mức chung)}: đọc cả quý đơn nên mỗi giờ tính một lần là đủ
core.NHO_KHAC['chan_hoan'] = _nho_nen


def _nen(db):
    co = _nho_nen.get('')
    if not co or co[1] != hom_nay() or time.monotonic() - co[0] > 3600:
        co = _nho_nen[''] = time.monotonic(), hom_nay(), nen_chung(db)
    return co[2]


def tinh_cua(tinh, dc):
    t = ban_do.tinh_cua(tinh) if tinh else ban_do.CHUA_RO
    return t if t != ban_do.CHUA_RO else ban_do.tinh_cua(dc or '')


# ---------- Đọc ----------
def _lich_su(db, cids):
    """{khách: {nhan, hoan, canh}}, lấy nơi biết nhiều đơn hơn như don_pos.ty_le. Chưa biết gì thì không có mặt."""
    ma, kq = json.dumps(list(cids)), {}
    for r in db.execute("""SELECT c.id, p.nhan pn, p.hoan ph, p.canh_bao, m.nhan, m.hoan FROM customers c LEFT JOIN pos_sdt p ON p.sdt=c.phone LEFT JOIN (
            SELECT customer_id, SUM(status='Giao thành công') nhan, SUM(status='Hoàn hàng') hoan FROM orders WHERE loai<>'Đổi' AND customer_id IN(SELECT value FROM json_each(?)) GROUP BY customer_id) m
            ON m.customer_id=c.id WHERE c.id IN(SELECT value FROM json_each(?))""", (ma, ma)):
        x = don_pos.xet_hoan(dict(nhan=r['pn'], hoan=r['ph'], canh_bao=r['canh_bao']) if r['pn'] is not None else None, dict(nhan=r['nhan'], hoan=r['hoan']) if r['nhan'] is not None else None)
        if x:
            kq[r['id']] = dict(nhan=x['nhan'], hoan=x['hoan'], canh=x['pos_canh'])
    return kq


def _doc(db, ids):
    """Các đơn Chờ giao trong ids kèm lịch sử nhận, hoàn. Cùng cách tính với cột Tỷ lệ hoàn."""
    ds = rows(db.execute("""SELECT o.id, o.customer_id, o.total, o.address, COALESCE(x.goi_tt,'chua') goi_tt, COALESCE(h.bo_luc,'') bo_luc, COALESCE(h.bo_ly_do,'') bo_ly_do, h.bo_boi, COALESCE(p.tinh,'') tinh
        FROM json_each(?) i JOIN orders o ON o.id=i.value LEFT JOIN don_xl x ON x.order_id=o.id LEFT JOIN don_chan h ON h.order_id=o.id LEFT JOIN don_pos p ON p.order_id=o.id
        WHERE o.status=?""", (json.dumps(list(ids)), CHO)))
    khach, dang_bat = _lich_su(db, {d['customer_id'] for d in ds}), bat(db)
    for d in ds:
        d.update(khach.get(d['customer_id'], dict(nhan=0, hoan=0, canh=0)))
        d['ly_chan'] = ly_do_chan(d['nhan'], d['hoan'], d['address'])
        d['qua'] = 'goi' if d['goi_tt'] == 'da_xac_nhan' else 'bo_qua' if d['bo_luc'] else ''
        d['chan'] = bool(dang_bat and d['ly_chan'] and not d['qua'])
    return ds


def tinh(db, ids):
    """{số đơn: {diem, muc, muc_ten, ly_do [chữ], vi (lý do luật chặn), chan (1: đang chặn), qua: ''|goi|bo_qua, bo_ly_do, coc}} của đơn Chờ giao."""
    ds = _doc(db, ids)
    nen, kq = _nen(db) if ds else None, {}
    for d in ds:
        diem, ly = cham(d['nhan'], d['hoan'], d['canh'], d['address'], d['total'], tinh_cua(d['tinh'], d['address']), nen)
        m = muc(diem)
        kq[d['id']] = dict(diem=diem, muc=m, muc_ten=TEN_MUC[m], ly_do=[c for _, c in ly], vi=', '.join(d['ly_chan']), chan=int(d['chan']),
                           qua=d['qua'] if d['ly_chan'] else '', bo_ly_do=d['bo_ly_do'], da_goi=int(d['goi_tt'] == 'da_xac_nhan'), coc=int(hoan_nhieu(d['nhan'], d['hoan']) or bool(d['canh'])))
    return kq


def kem(db, ds):
    """Gắn d['rui_ro_gui'], và d['giu'] của đơn đổi thu thiếu chờ duyệt, vào các đơn chưa gửi của trang đang xem."""
    cho = [d['id'] for d in ds if d['status'] == CHO]
    r, giu = tinh(db, cho), phieu_giam.dang_giu(db, cho)
    ai = phieu_giam.ai_duyet(db) if giu else ''
    for d in ds:
        if d['id'] in r:
            d['rui_ro_gui'] = r[d['id']]
        if d['id'] in giu:
            g = giu[d['id']]
            d['giu'] = dict(phieu=g['id'], thieu=g['discount'], ly_do=g['ly_do'], tt=g['status'], chu=phieu_giam.cau_giu(g, ai))


# ---------- Cửa trước khi gửi ----------
def cau_chan(db, oid):
    """Câu báo nếu đơn đang bị chặn, '' nếu gửi được."""
    d = next(iter(_doc(db, [oid])), None)
    return f"{DAU_CHAN}: {', '.join(d['ly_chan'])}. Gọi khách rồi bấm Đã gọi xác nhận" if d and d['chan'] else ''


def kiem_giu(db, oid):
    """Đơn đổi thu thiếu chưa được duyệt thì chưa đi bước nào. Không theo công tắc chặn đơn dễ hoàn."""
    g = phieu_giam.dang_giu(db, [oid]).get(oid)
    if g:
        raise ChoDuyet(f'{DAU_GIU}: {phieu_giam.cau_giu(g, phieu_giam.ai_duyet(db))}')


def kiem(db, oid):
    kiem_giu(db, oid)
    c = cau_chan(db, oid)
    if c:
        raise Chan(c)


def qua_cua(db, oid, uid):
    """Gọi trong giao dịch gửi đơn, trước khi đổi bước. Chặn thì ném Chan; đơn thuộc luật mà qua được thì ghi lại để đo."""
    kiem_giu(db, oid)
    if not bat(db):
        return
    kiem(db, oid)
    db.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)', (KHOA_MOC, json.dumps(bay_gio())))
    if any(d['ly_chan'] for d in _doc(db, [oid])):  # điểm cần mức chung của cả quý, chỉ tính cho đơn thuộc luật
        r = tinh(db, [oid])[oid]
        _ghi(db, oid, vi=r['vi'], diem=r['diem'], gui_luc=bay_gio(), gui_boi=uid)


def da_di(db, oid):
    """Đơn đã từng đi khỏi kho, để hoàn tác hủy không hỏi lại."""
    return bool(db.execute("SELECT 1 FROM don_xl WHERE order_id=? AND di_luc<>''", (oid,)).fetchone())


def _ghi(db, oid, **d):
    db.execute('INSERT OR IGNORE INTO don_chan(order_id) VALUES(?)', (oid,))
    db.execute(f"UPDATE don_chan SET {', '.join(k + '=?' for k in d)} WHERE order_id=?", [*d.values(), oid])


def tha(db, oid):
    """Đơn vừa hết bị chặn: việc tạo đơn ở nơi bán đang giữ lại thì chạy tiếp."""
    _tha(db, oid)


def tha_giu(db, oid):
    """Đơn đổi thu thiếu vừa được duyệt: việc tạo đơn ở nơi bán chạy tiếp."""
    _tha(db, oid, DAU_GIU)


def _tha(db, oid=None, dau=DAU_CHAN):
    """oid None: mọi đơn đang giữ. Trả số đơn được chạy tiếp."""
    if not nguon.day_bat(db):
        return 0
    n = db.execute("UPDATE pos_day SET tt='cho', hen=0, lan=0, loi='', luc=? WHERE (? IS NULL OR order_id=?) AND tt='loi' AND loi LIKE ?", (bay_gio(), oid, oid, dau + '%')).rowcount
    if n:
        nguon.danh_thuc_sau()
    return n


def bo_qua(db, o, ly_do, uid):
    """Quản lý cho gửi mà không gọi. Người gọi đã kiểm quyền và phạm vi xem."""
    if len(ly_do) < LY_DO_IT_NHAT:
        raise Loi('Ghi rõ lý do bỏ qua')
    r = tinh(db, [o['id']]).get(o['id'])
    if not r:
        raise Loi(f"Đơn đang \"{o['status']}\", không còn ở bước chờ gửi", 409)
    if not r['chan']:
        raise Loi('Đơn này không bị chặn', 409)
    _ghi(db, o['id'], vi=r['vi'], diem=r['diem'], bo_ly_do=ly_do, bo_boi=uid, bo_luc=bay_gio())
    nhat_ky(db, uid, 'Bỏ qua gọi xác nhận', f"#{o['id']}: {r['vi']}. Lý do: {ly_do}", o['customer_id'])
    tha(db, o['id'])


def gop(db, moi, cu):
    """Hai đơn gộp làm một: đơn giữ lại chưa có gì thì nhận phần của đơn bỏ đi."""
    db.execute('UPDATE OR IGNORE don_chan SET order_id=? WHERE order_id=?', (cu, moi))
    db.execute('DELETE FROM don_chan WHERE order_id=?', (moi,))


# ---------- Danh sách phải gọi ----------
def danh_sach(db, owner=None, ids=None, trang=1, moi=20):
    """Đơn chưa gửi đang bị chặn, rồi tới đơn rủi ro cao chưa gọi. ids: chỉ xét các đơn này và trả đủ, để hộp gửi hàng loạt hỏi đúng các đơn vừa bị bỏ qua."""
    dk, a = [f'o.status=? AND NOT {CHUA_LEN}'], [CHO]
    if owner is not None:
        dk.append('c.owner_id=?')
        a.append(owner)
    if ids is not None:
        dk.append('o.id IN(SELECT value FROM json_each(?))')
        a.append(json.dumps(ids))

    def xep():
        ung = [r[0] for r in db.execute(f"SELECT o.id FROM orders o JOIN customers c ON c.id=o.customer_id WHERE {' AND '.join(dk)}", a)]
        r = tinh(db, ung)
        can = sorted((i for i in ung if r[i]['chan'] or ids is None and r[i]['muc'] == 'cao' and not r[i]['qua'] and not r[i]['da_goi']), key=lambda i: (-r[i]['chan'], -r[i]['diem'], i))
        return can, {i: r[i] for i in can}
    if ids is None:  # chấm cả nghìn đơn mới xếp được: nhớ tới khi đơn, khách đổi hoặc mức chung tính lại, sang trang khỏi chấm lại
        _nen(db)
        can, r = nho(db, 'don_chan', (owner, hom_nay(), _nho_nen[''][0]), xep, 12)
    else:
        can, r = xep()
    trang = min(trang, max(1, -(-len(can) // moi)))
    lay = can[(trang - 1) * moi:trang * moi]
    ct = {d['id']: d for d in rows(db.execute("""SELECT o.id, o.receiver ten, o.phone sdt, o.address dia_chi, o.hang, o.total tong, o.pay, o.customer_id, c.dnc, COALESCE(x.goi_tt,'chua') goi_tt, COALESCE(x.goi_lan,0) goi_lan
        FROM json_each(?) i JOIN orders o ON o.id=i.value JOIN customers c ON c.id=o.customer_id LEFT JOIN don_xl x ON x.order_id=o.id""", (json.dumps(lay),)))}
    return dict(ds=[{**ct[i], **r[i], 'goi_ten': don_xl.GOI[ct[i]['goi_tt']]} for i in lay], tong=len(can), chan=sum(r[i]['chan'] for i in can), trang=trang, moi=moi, bat=bat(db))
