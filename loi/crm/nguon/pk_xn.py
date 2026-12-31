"""Kết quả gọi "Đã xác nhận" ở CRM và bước "Đã xác nhận" ở POS Cake đi cùng nhau. Mặc định tắt, quản lý bật ở màn Đồng bộ POS (cau_hinh pk_day.MA_CH, ô xn).

- Chỉ đúng một kết quả được đồng bộ. Không nghe, hẹn gọi, khách báo hủy, bỏ kết quả: chỉ nằm trong CRM, không kéo đơn lùi bước ở POS Cake.
- CRM sang POS Cake: đọc đơn ở đó trước, còn ở bước Mới hoặc Chờ xác nhận mới gửi. Gửi lại bao nhiêu lần cũng chỉ đổi một lần, không tạo đơn.
- POS Cake về CRM: chỉ khi đơn vừa rời bước Mới, Chờ xác nhận. Ghi thêm một dòng vào lịch sử gọi, không xóa dòng cũ. Người vừa ghi kết quả ở CRM sau lúc POS Cake đổi thì giữ của người.
- pos_xn.gui ghi hẳn vào CSDL trước khi lệnh rời máy: lần đổi bước do chính lệnh đó thì không vọng về CRM thành một kết quả gọi mới.
  gui khác 0 mà chưa xong nghĩa là chưa rõ POS Cake đã nhận chưa: đổi ý hay tắt công tắc thì vẫn đọc lại cho rõ, nhưng không gửi thêm.
- Tiền trước lệnh được nhớ ở pos_giu cùng lúc với gui. Sau lệnh mà tiền khác đi, kể cả khi mất trả lời, thì báo người xem, không coi là xong. Hai bên khớp lại thì tự hết báo.
- Tắt đồng bộ, tắt chiều đẩy hay tắt kết nối thì bỏ việc đang chờ (ngat): bật lại không tự gửi kết quả gọi cũ.
- Đã sang POS Cake rồi mà khách hủy hoặc kết quả gọi đổi: CRM không tự lùi, chỉ cảnh báo (kem) vì kho có thể vẫn gửi.
Mạng gọi ngoài core.LOCK, chung một lượt với việc đẩy đơn (pk_day._mot). Đi đơn (pk_di) chờ khi đơn đang ở 'dang'."""
import datetime as dt
import json
import logging
import time

from .. import core, rules
from ..core import Loi, bay_gio, one, rows
from . import cau_hinh, danh_thuc_sau, ghi_cau_hinh, lay_khoa, pancake as pc, pk_day, thuoc_pos

XN = 'da_xac_nhan'
CHUA_XN = (0, 17)           # Mới, Chờ xác nhận
DA_XN = (1, 8, 9, 12, 13)   # Đã xác nhận và các bước đóng hàng sau đó. Chờ hàng (11), Đã đặt hàng (20) chưa chắc đã hỏi khách

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_xn(order_id INTEGER PRIMARY KEY, tt TEXT NOT NULL DEFAULT 'cho', lan INTEGER NOT NULL DEFAULT 0, hen INTEGER NOT NULL DEFAULT 0, loi TEXT NOT NULL DEFAULT '',
  nguoi INTEGER, luc TEXT NOT NULL DEFAULT '', gui INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS i_pos_xn_tt ON pos_xn(tt, hen);
"""
# Còn việc đẩy đơn chưa xong, hoặc đang gửi hãng: chờ xong đã
_VUONG = """EXISTS(SELECT 1 FROM pos_day d WHERE d.order_id=x.order_id AND d.tt<>'xong') OR EXISTS(SELECT 1 FROM pos_di d WHERE d.order_id=x.order_id AND d.tt IN('cho','dang','cho_ma'))"""

_DA_SANG = 'EXISTS(SELECT 1 FROM don_pos p WHERE p.order_id=pos_xn.order_id AND p.tt_goc NOT IN(0,17))'  # sổ CRM đã thấy đơn rời CHUA_XN


def bat(db):
    return pk_day.bat(db) and cau_hinh(db, pk_day.MA_CH).get('xn') is True


def so_cho(db):
    """Số việc báo xác nhận sẽ bị bỏ nếu tắt. Lệnh đã rời máy (gui>0) thì không bỏ được, chỉ đọc lại cho rõ, nên không tính."""
    return db.execute("SELECT COUNT(*) FROM pos_xn WHERE tt<>'xong' AND gui=0 AND luc<>''").fetchone()[0] if cau_hinh(db, pk_day.MA_CH).get('xn') is True else 0


def ngat(db):
    """Chiều đẩy, kết nối hoặc chính phần này vừa tắt: bỏ việc đang chờ để lúc bật lại đơn cũ không tự đổi. Lệnh chưa rõ POS Cake đã nhận chưa thì giữ dòng để đọc lại,
    xóa giờ (luc) để không bao giờ gửi thêm. Trả số việc đã bỏ."""
    n = so_cho(db)
    db.execute("DELETE FROM pos_xn WHERE tt='xong' OR tt<>'dang' AND gui=0")
    db.execute("UPDATE pos_xn SET luc=''")
    return n


def dat(db, moi):
    """Bật hoặc tắt. Bật thì chỉ tính từ lúc này, đơn đã xác nhận trước đó đứng yên. Trả số việc đang chờ đã bỏ."""
    n = 0 if moi else ngat(db)
    ch = cau_hinh(db, pk_day.MA_CH)
    ghi_cau_hinh(db, pk_day.MA_CH, {**ch, 'xn': moi, 'xn_tu': ch.get('xn_tu') if moi and ch.get('xn') else bay_gio()})
    return n


def _dong(db, oid):
    return one(db.execute('SELECT * FROM pos_xn WHERE order_id=?', (oid,)))


def _gio_may(luc):
    """Giờ Việt Nam của bản POS Cake → giờ của máy, cùng thước với bay_gio(). Máy đặt múi giờ khác thì việc so ai ghi sau vẫn đúng."""
    return dt.datetime.fromisoformat(luc).replace(tzinfo=pc.VN).astimezone().strftime('%Y-%m-%dT%H:%M:%S')


def _dat(db, oid, **d):
    db.execute(f"UPDATE pos_xn SET {','.join(k + '=?' for k in d)} WHERE order_id=?", [*d.values(), oid])


# ---------- CRM sang POS Cake ----------
def xep(db, o, uid, tt):
    """Vừa ghi kết quả gọi tt cho đơn o. Gọi trong giao dịch đang mở."""
    if not bat(db):
        return
    if tt != XN:  # đổi ý khi chưa kịp gửi
        db.execute("DELETE FROM pos_xn WHERE order_id=? AND tt IN('cho','loi') AND gui=0", (o['id'],))
        return
    p = db.execute('SELECT tt_goc FROM don_pos WHERE order_id=?', (o['id'],)).fetchone()
    if o['status'] != pc.CHO or not thuoc_pos(db, o) or p and p[0] not in CHUA_XN:
        return
    db.execute("""INSERT INTO pos_xn(order_id,nguoi,luc) VALUES(?,?,?) ON CONFLICT(order_id) DO UPDATE SET tt='cho', lan=0, hen=0, loi='', nguoi=excluded.nguoi, luc=excluded.luc WHERE tt<>'dang'""",
               (o['id'], uid, bay_gio()))
    danh_thuc_sau()


class _Thoi(Exception):
    """Không còn gì để gửi."""


def _con_can(db, oid):
    """Ngay lúc này đơn vẫn Chờ giao, kết quả gọi vẫn là Đã xác nhận, công tắc vẫn bật và chưa tắt lần nào từ lúc xếp việc."""
    return bat(db) and bool(db.execute("SELECT 1 FROM orders o JOIN don_xl x ON x.order_id=o.id JOIN pos_xn p ON p.order_id=o.id WHERE o.id=? AND o.status=? AND x.goi_tt=? AND p.luc<>''", (oid, pc.CHO, XN)).fetchone())


def _nhan(oid):
    with pc._ghi() as db:
        r, p, ch = _dong(db, oid), pk_day.o_pos(db, oid), cau_hinh(db, pc.NGUON)
        if not r or r['tt'] != 'cho' or cau_hinh(db, pk_day.MA_CH).get('dung'):
            return None
        if not p or p['shop'] != ch['shop'] or not r['gui'] and not _con_can(db, oid):
            db.execute('DELETE FROM pos_xn WHERE order_id=?', (oid,))
            return None
        _dat(db, oid, tt='dang')
        return {'oid': oid, 'r': r, 'p': p, 'ch': ch}


def _xet_tien(v, n):
    """Tiền ở POS Cake khác số đã nhớ trước lệnh gần nhất: dừng cho người xem, không gửi thêm và không coi là xong."""
    with core.LOCK:
        m = pk_day._moc(core.db(), v['oid'])
    if m and m['tong'] >= 0 and (n['tong'], n['ship']) != (m['tong'], m['ship']):
        raise Loi(f"Tổng tiền ở POS Cake đổi từ {core.tien(m['tong'])} sang {core.tien(n['tong'])}, phí giao từ {core.tien(m['ship'])} sang {core.tien(n['ship'])}. So hai bên rồi chọn bản đúng")


def _chua_doi(oid):
    """Biết chắc lệnh vừa rồi không đổi gì ở POS Cake."""
    with pc._ghi() as db:
        _dat(db, oid, gui=0)
    pk_day.quen_tien(oid)


def _lam(goi, v):
    ma, tho, n = pk_day._doc_gon(goi, v)
    v['n'], oid, te, da_gui = n, v['oid'], v['ch']['tien_te'], v['r']['gui']
    if n['tt'] == pc.HUY:
        if da_gui:
            _chua_doi(oid)
        raise Loi('Đơn đã hủy ở POS Cake, CRM không chuyển sang Đã xác nhận')
    if n['tt_goc'] not in CHUA_XN or n['ma_vd']:  # đã đi tiếp ở POS Cake: lệnh lúc này là kéo đơn lùi lại
        if da_gui:  # lần trước mất trả lời, thật ra đã sang
            _xet_tien(v, n)
            pk_day.quen_tien(oid)
            v['da_doi'] = True
        return
    _xet_tien(v, n)
    if da_gui:  # lần trước chưa tới nơi
        _chua_doi(oid)
    with pc._ghi() as db:
        if not _con_can(db, oid) or db.execute(f'SELECT 1 FROM pos_xn x WHERE x.order_id=? AND ({_VUONG})', (oid,)).fetchone():
            raise _Thoi
        _dat(db, oid, gui=int(time.time()))
        db.execute('INSERT INTO pos_giu(order_id,tong,ship) VALUES(?,?,?) ON CONFLICT(order_id) DO UPDATE SET tong=excluded.tong, ship=excluded.ship', (oid, n['tong'], n['ship']))
    try:
        goi.gui('PUT', f"/shops/{v['p']['shop']}/orders/{ma}", {**pk_day.tien_kem(tho), 'status': 1})
    except pc.LoiPancake as e:
        if not e.mo_ho:  # POS Cake nói rõ là không nhận
            _chua_doi(oid)
        raise
    ma, moi, v['n'] = pk_day._doc_gon(goi, v)
    if v['n']['tt_goc'] in CHUA_XN:
        _xet_tien(v, v['n'])
        _chua_doi(oid)
        raise Loi('POS Cake nhận lệnh nhưng đơn chưa chuyển sang Đã xác nhận')
    v['da_doi'] = True
    v['n'] = pc.doc_don(pk_day.giu_tien(goi, v['p']['shop'], ma, tho, moi, te), te)
    pk_day.quen_tien(oid)


def _ket(v, d):
    with pc._ghi() as db:
        con = _con_can(db, v['oid'])
        if d is None:  # đổi ý, hoặc đơn vừa có việc khác: việc khác xong mà vẫn cần thì làm lại
            if con:
                _dat(db, v['oid'], tt='cho', luc=bay_gio())
            else:
                db.execute('DELETE FROM pos_xn WHERE order_id=?', (v['oid'],))
            return
        if d['tt'] != 'xong' and not con:  # đổi ý trong lúc gửi mà lệnh chưa tới nơi: không còn gì để báo lỗi
            db.execute('DELETE FROM pos_xn WHERE order_id=? AND gui=0', (v['oid'],))
        _dat(db, v['oid'], **d, **({'luc': bay_gio()} if con else {}))
        o = one(db.execute('SELECT * FROM orders WHERE id=?', (v['oid'],)))
        if o and v.get('da_doi') and d['tt'] == 'xong':
            rules.ghi(db, o['customer_id'], v['r']['nguoi'], 'don', f"Đơn #{o['id']}: đã chuyển sang Đã xác nhận ở POS Cake", o['status'])
        if o and v.get('n') and d['tt'] == 'xong':
            pk_day.chep_lai(db, v)
            db.execute(f'UPDATE pos_xn SET gui=0 WHERE order_id=? AND {_DA_SANG}', (v['oid'],))


def _gui_mot(oid):
    v = _nhan(oid)
    if not v:
        return
    try:
        khoa = lay_khoa(pc.NGUON)
        if not khoa:
            raise pc.LoiPancake('Chưa có khóa API của POS Cake', True)
        _lam(pc.Goi(khoa, 120), v)
        d = dict(tt='xong', loi='', lan=0, hen=0)
    except _Thoi:
        d = None
    except pc.LoiPancake as e:
        d = pk_day._hong(v, e)
    except (Loi, pc.KhongNhan) as e:
        d = dict(tt='loi', loi=str(getattr(e, 'msg', e)))
    except Exception as e:  # không ghi nội dung lỗi, có thể kèm dữ liệu khách
        logging.error('Báo xác nhận: đơn #%s hỏng (%s)', oid, type(e).__name__)
        d = pk_day._hong(v, pc.LoiPancake('CRM gặp lỗi khi báo sang POS Cake', tam=True))
    _ket(v, d)


def chay():
    """Một lượt, gọi từ vòng đẩy đơn sau khi đơn đã sang. Việc còn kẹt sau đơn khác thì để lượt sau."""
    with pk_day._mot:
        with pc._ghi() as db:
            db.execute("UPDATE pos_xn SET tt='cho', hen=0 WHERE tt='dang'")  # của lượt đã chết. Lượt mới đọc đơn trước nên không sợ gửi hai lần
            db.execute("DELETE FROM pos_xn WHERE tt='cho' AND gui=0 AND luc<?", (cau_hinh(db, pk_day.MA_CH).get('xn_tu', ''),))  # từ trước lần bật này
            # Lỗi đã có người lo xong ở POS Cake hoặc ở bảng so hai bên
            db.execute(f"UPDATE pos_xn SET tt='xong', loi='', gui=0 WHERE tt='loi' AND {_DA_SANG} AND NOT EXISTS(SELECT 1 FROM pos_giu g WHERE g.order_id=pos_xn.order_id AND g.tong>=0)")
            ds = [r[0] for r in db.execute(f"SELECT x.order_id FROM pos_xn x WHERE x.tt='cho' AND x.hen<=? AND (? OR x.gui>0) AND NOT ({_VUONG}) ORDER BY x.hen, x.order_id LIMIT 200", (int(time.time()), bat(db)))]
        for oid in ds:
            _gui_mot(oid)


# ---------- POS Cake về CRM ----------
def _khop(db, oid, n):
    """Món, tổng tiền, phí giao của bản n ở POS Cake đúng như đơn trong CRM."""
    o = pk_day._don(db, oid)
    return bool(o) and (n['tong'], n['ship']) == (o['total'], o['ship']) and not pk_day._so_mon(db, o, n)[0]


def tu_pos(db, so_cu, n, oid):
    """Vòng kéo vừa ghi bản n của đơn oid. so_cu: dòng sổ trước đó, None nếu đơn mới về lần đầu."""
    if not cau_hinh(db, pk_day.MA_CH).get('xn_tu'):  # chưa bật bao giờ
        return
    r = _dong(db, oid)
    if r and r['tt'] == 'loi' and r['gui'] and _khop(db, oid, n):  # từng báo lệch, nay có người sửa cho hai bên khớp lại
        db.execute('UPDATE pos_giu SET tong=-1 WHERE order_id=?', (oid,))
        if n['tt_goc'] in CHUA_XN:
            _dat(db, oid, tt='cho', hen=0, lan=0, loi='')
            danh_thuc_sau()
        else:
            _dat(db, oid, tt='xong', loi='', gui=0)
        return
    if n['tt_goc'] not in DA_XN or so_cu and so_cu['order_id'] and str(so_cu['tt_goc']) not in map(str, CHUA_XN) or not bat(db):
        return
    if r and r['gui']:  # chính CRM vừa đổi bước. Chưa xong thì để dấu lại cho lượt gửi tự kết thúc
        return _dat(db, oid, gui=0) if r['tt'] == 'xong' else None
    if r:  # POS Cake đã tự đổi, không còn gì để báo
        db.execute("DELETE FROM pos_xn WHERE order_id=? AND tt<>'dang'", (oid,))
    from .. import don_chan, don_xl  # muộn để khỏi vòng
    buoc_luc = n['them'].get('buoc_luc')
    luc = _gio_may(buoc_luc or n['tao'])
    o = one(db.execute("SELECT o.*, COALESCE(x.goi_tt,'chua') goi_tt, COALESCE(x.goi_luc,'') goi_luc FROM orders o LEFT JOIN don_xl x ON x.order_id=o.id WHERE o.id=?", (oid,)))
    if not o or o['status'] != pc.CHO or o['cu'] and not buoc_luc or not n['dong'] or luc < cau_hinh(db, pk_day.MA_CH).get('xn_tu', '') or o['goi_tt'] == XN or o['goi_luc'] >= luc:
        return
    if don_chan.cau_chan(db, oid):  # đơn dễ hoàn thì phải có người gọi thật
        return rules.ghi(db, o['customer_id'], None, 'don', f'Đơn #{oid}: POS Cake đã xác nhận, nhưng đơn này vẫn phải gọi khách trước khi gửi', o['status'])
    don_xl.ghi_goi(db, oid, XN, 'POS Cake báo đã xác nhận', None)
    rules.ghi(db, o['customer_id'], None, 'don', f"Đơn #{oid}: kết quả gọi {don_xl.GOI[o['goi_tt']]} → {don_xl.GOI[XN]} (theo POS Cake)", o['status'])
    rules.hoan_giao(db, oid)


def _nhan_xn(r, da_bat, dung):
    """{tt, loi} của một đơn cho màn hình, None nếu yên ổn. tt: cho | dang | loi | canh (hai bên trái nhau, người phải quyết)."""
    from ..don_pos import BUOC  # muộn để khỏi vòng
    tt, loi = r['tt'], r['loi'] or ''
    if da_bat and r['tt_goc'] in DA_XN and r['goi_tt'] != XN and (r['goi_tt'] == 'khach_huy' or r['tung_xn']):
        return dict(tt='canh', loi=f"POS Cake vẫn ghi {BUOC[r['tt_goc']]}, kho có thể vẫn gửi. Hủy hoặc giữ đơn ở POS Cake" + (f'. {loi}' if tt == 'loi' and loi else ''))
    if tt == 'cho' and r['day_tt'] == 'loi':
        tt, loi = 'loi', 'Đang chờ sửa lỗi đẩy đơn' + (f": {r['day_loi']}" if r['day_loi'] else '') + '. Sửa xong CRM tự báo tiếp'
    elif tt == 'cho' and dung:
        tt, loi = 'loi', f'Đẩy đơn đang tạm dừng: {dung}'
    elif tt == 'cho' and r['di_tt'] in ('cho', 'dang', 'cho_ma'):
        loi = 'Chờ gửi hãng xong'
    return dict(tt=tt, loi=loi) if tt else None


def kem(db, ds):
    """Gắn d['xn'] = {tt, loi} vào đơn Chờ giao còn việc báo xác nhận chưa xong, hoặc đã sang POS Cake mà kết quả gọi ở CRM nay khác đi."""
    if not ds or not pk_day.cho_phep():
        return
    ch = cau_hinh(db, pk_day.MA_CH)
    co = {r['id']: _nhan_xn(r, bool(ch.get('xn_tu')), ch.get('dung')) for r in rows(db.execute("""SELECT o.id, x.tt, x.loi, d.tt day_tt, d.loi day_loi, v.tt di_tt, p.tt_goc, COALESCE(g.goi_tt,'chua') goi_tt,
        EXISTS(SELECT 1 FROM don_goi l WHERE l.order_id=o.id AND l.tt=?) tung_xn FROM json_each(?) i JOIN orders o ON o.id=i.value LEFT JOIN pos_xn x ON x.order_id=o.id AND x.tt<>'xong'
        LEFT JOIN pos_day d ON d.order_id=o.id LEFT JOIN pos_di v ON v.order_id=o.id LEFT JOIN don_pos p ON p.order_id=o.id LEFT JOIN don_xl g ON g.order_id=o.id WHERE o.status=?""", (XN, json.dumps([d['id'] for d in ds]), pc.CHO)))}
    for d in ds:
        if co.get(d['id']):
            d['xn'] = co[d['id']]
