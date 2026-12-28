"""Đo việc chặn đơn dễ hoàn: tỷ lệ hoàn một tháng trước và sau khi có cửa chặn, kết quả các đơn thuộc luật, và thử ngược điểm trên đơn đã kết thúc.

Tỷ lệ hoàn = đơn hoàn / (đơn đã nhận + đơn hoàn), xếp theo ngày gửi hàng. Đơn còn trên đường đếm riêng vì chưa biết kết quả."""
import json

from . import don_chan, san_so
from .core import KetNoiDoc, cong_ngay, hom_nay, nho
from .doanh_so import CHUA_LEN, LUC_XONG
from .don_chan import MUC, NGAY_NEN

THANG = 30
XONG = ('Giao thành công', 'Hoàn hàng')


def _tl(hoan, xong):
    return round(hoan * 100 / xong, 1) if xong else None


def _ky(db, tu, den):
    """Đơn bán gửi đi trong [tu, den): gồm cả đơn gửi thẳng ở nơi bán. Đơn ghi thẳng Đã giao thì không có ngày gửi, lấy ngày xong."""
    di = f"COALESCE(NULLIF(s.di,''), {LUC_XONG})"
    r = db.execute(f"""SELECT COUNT(*), COALESCE(SUM(o.status='Giao thành công'),0), COALESCE(SUM(o.status='Hoàn hàng'),0), COALESCE(SUM(o.status='Đang giao'),0)
        FROM don_so s JOIN orders o ON o.id=s.id WHERE {di}>=? AND {di}<? AND o.loai='Bán' AND NOT {CHUA_LEN}""", (tu, den)).fetchone()
    return dict(tu=tu, den=cong_ngay(den, -1), gui=r[0], nhan=r[1], hoan=r[2], dang=r[3], tl=_tl(r[2], r[1] + r[2]))


def truoc_sau(db):
    """moc rỗng khi chưa có đơn nào gửi từ CRM kể từ lúc có cửa chặn."""
    if not isinstance(db, KetNoiDoc):
        san_so.lam_moi(db)
    r = db.execute('SELECT value FROM settings WHERE key=?', (don_chan.KHOA_MOC,)).fetchone()
    moc = json.loads(r[0])[:10] if r else ''
    goc, mai = moc or hom_nay(), cong_ngay(hom_nay(), 1)
    qua = {}
    for k, dk in (('goi', "h.bo_luc=''"), ('bo_qua', "h.bo_luc<>''")):
        t = db.execute(f"""SELECT COUNT(*), COALESCE(SUM(o.status='Giao thành công'),0), COALESCE(SUM(o.status='Hoàn hàng'),0), COALESCE(SUM(o.status='Đang giao'),0)
            FROM don_chan h JOIN orders o ON o.id=h.order_id WHERE h.gui_luc<>'' AND o.status<>'Chờ giao' AND {dk}""").fetchone()
        qua[k] = dict(gui=t[0], nhan=t[1], hoan=t[2], dang=t[3], tl=_tl(t[2], t[1] + t[2]))
    return dict(moc=moc, truoc=_ky(db, cong_ngay(goc, -THANG), goc), sau=_ky(db, moc, min(cong_ngay(moc, THANG), mai)) if moc else None,
                du_thang=bool(moc and cong_ngay(moc, THANG) <= hom_nay()), qua=qua)


def thu_nguoc(db):
    """Chấm lại các đơn kết thúc trong NGAY_NEN ngày qua, chỉ bằng thứ đã biết lúc lên đơn: lịch sử của khách trước đó, mức chung của quý trước.
    Cảnh báo của nơi bán không có ngày nên không dùng. Trả tỷ lệ hoàn từng mức điểm, và phần luật chặn sẽ giữ lại."""
    return nho(db, 'chan_thu_nguoc', (hom_nay(),), lambda: _thu_nguoc(db))


def _thu_nguoc(db):
    dau = cong_ngay(hom_nay(), -NGAY_NEN)
    nen = don_chan.nen_chung(db, dau)
    ds = db.execute(f"""SELECT o.id, o.customer_id cid, o.created, o.total, o.address, o.status, COALESCE(p.tinh,'') tinh FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id
        WHERE o.loai='Bán' AND o.status IN('Giao thành công','Hoàn hàng') AND NOT {CHUA_LEN} AND {LUC_XONG}>=?""", (dau,)).fetchall()
    su = {}
    for r in db.execute(f"""SELECT o.customer_id, {LUC_XONG} luc, o.status='Hoàn hàng' hoan FROM orders o
            WHERE o.loai<>'Đổi' AND o.status IN('Giao thành công','Hoàn hàng') AND o.customer_id IN(SELECT value FROM json_each(?))""", (json.dumps(list({r['cid'] for r in ds})),)):
        su.setdefault(r[0], []).append((r[1], r[2]))
    dem, chan = {k: [0, 0] for k, _, _ in MUC}, [0, 0]
    for r in ds:
        truoc = [h for luc, h in su.get(r['cid'], ()) if luc and luc < r['created'][:len(luc)]]
        hoan, bi = sum(truoc), r['status'] == 'Hoàn hàng'
        nhan = len(truoc) - hoan
        diem, _ = don_chan.cham(nhan, hoan, 0, r['address'], r['total'], don_chan.tinh_cua(r['tinh'], r['address']), nen)
        o = dem[don_chan.muc(diem)]
        o[0] += 1
        o[1] += bi
        if don_chan.ly_do_chan(nhan, hoan, r['address']):
            chan[0] += 1
            chan[1] += bi
    tong, hoan = len(ds), sum(h for _, h in dem.values())
    return dict(ngay=NGAY_NEN, tong=tong, hoan=hoan, tl=_tl(hoan, tong), muc=[dict(ma=k, ten=ten, tu=tu, so=dem[k][0], hoan=dem[k][1], tl=_tl(dem[k][1], dem[k][0])) for k, ten, tu in MUC],
                chan=dict(so=chan[0], hoan=chan[1], tl=_tl(chan[1], chan[0])), khong_chan=dict(so=tong - chan[0], hoan=hoan - chan[1], tl=_tl(hoan - chan[1], tong - chan[0])))
