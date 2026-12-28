"""Đối chiếu POS, sổ theo dõi: đơn nào đang lệch, lệch từ bao giờ, ai đang xử lý, đã khớp chưa, và kết quả từng ngày.

Tự thêm, tự đóng sau mỗi lượt so đủ đơn. Người dùng chỉ nhận xử lý hoặc chấp nhận lệch. Không lưu tên, số điện thoại khách.
pos_lech.dau = dấu của các con số đang lệch: khác đi thì lần chấp nhận trước hết hiệu lực."""
import hashlib
import json

from .. import core
from ..core import Loi, bay_gio, cong_ngay, hom_nay, one, rows
from . import cau_hinh, pancake as pc
from .dc_doc import CHUA_KIP
from .dc_so import lech

MO = ('moi', 'dang')       # chưa xử lý, đang xử lý
TT = (*MO, 'nhan', 'khop')  # nhan: chấp nhận lệch; khop: đã khớp
LAU = 2          # ngày: lệch quá chừng này mà chưa ai xử lý xong thì báo chuông
GIU_KHOP = 180   # ngày giữ đơn đã khớp
GIU_NGAY = 400   # ngày giữ kết quả từng ngày
DAI = 30         # số ngày của dải khớp lệch

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_lech(shop TEXT NOT NULL, khoa TEXT NOT NULL, order_id INTEGER, ma_pos TEXT NOT NULL DEFAULT '', ngay TEXT NOT NULL, loai TEXT NOT NULL DEFAULT '', dau TEXT NOT NULL DEFAULT '',
  tien INTEGER NOT NULL DEFAULT 0, tt TEXT NOT NULL DEFAULT 'moi', nguoi INTEGER, ly_do TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL DEFAULT '', lan_dau TEXT NOT NULL, lan_cuoi TEXT NOT NULL, PRIMARY KEY(shop, khoa));
CREATE INDEX IF NOT EXISTS i_pos_lech_ngay ON pos_lech(shop, ngay, tt);
CREATE INDEX IF NOT EXISTS i_pos_lech_tt ON pos_lech(tt, lan_dau);
CREATE INDEX IF NOT EXISTS i_pos_lech_don ON pos_lech(order_id);
CREATE TABLE IF NOT EXISTS pos_lech_viec(id INTEGER PRIMARY KEY, shop TEXT NOT NULL, khoa TEXT NOT NULL, viec TEXT NOT NULL, nguoi INTEGER, ghi TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS i_pos_lech_viec ON pos_lech_viec(shop, khoa, id);
CREATE TABLE IF NOT EXISTS pos_lech_ngay(shop TEXT NOT NULL, ngay TEXT NOT NULL, so_pos INTEGER NOT NULL, so_crm INTEGER NOT NULL, tien_pos INTEGER NOT NULL, tien_crm INTEGER NOT NULL, lech INTEGER NOT NULL, luc TEXT NOT NULL,
  PRIMARY KEY(shop, ngay));
"""


def dau(r):
    """Dấu của phần đang lệch. Chỉ gồm số lệch, nên đơn đi tiếp trạng thái mà vẫn lệch y như cũ thì dấu không đổi."""
    ben = lambda b, k: b and b.get({'vd': 'ma_vd', 'sl_mon': 'so_mon'}.get(k, k))
    so = [[k, ben(r['pos'], k), ben(r['crm'], k)] for k in r['muc']] if r['pos'] and r['crm'] else [(r['pos'] or r['crm'])['tong']]
    goc = r['goc'] or {}
    if 'nv' in r['muc']:
        so.append([(goc['n'] or {}).get('uid'), (goc['o'] or {}).get('user_id')])
    return hashlib.sha256(json.dumps([sorted(r['loai']), so, [[d['ma'], d['pos'], d['crm']] for d in r['mon'] or [] if d['khac']] if r['pos'] and r['crm'] else []], ensure_ascii=False, default=str).encode()).hexdigest()[:16]


def _tien(r):
    b = lambda x: x['tong'] if x and x['tt'] not in (pc.HUY, pc.HOAN) else 0
    return b(r['crm']) - b(r['pos'])


def _ro(r):
    return lech(r) and r['ly_do'] != CHUA_KIP


def ghi(db, shop, ds, tu='', den=''):
    """Sau một lượt so đủ đơn: ds là mọi dòng. Có tu, den thì đơn đang mở trong khoảng mà không còn lệch được đóng; không có thì chỉ xét các đơn trong ds. Gọi trong giao dịch đang mở."""
    luc, theo = bay_gio(), {r['khoa']: r for r in ds}
    chua_ma = {r[0] for r in db.execute("SELECT khoa FROM pos_lech WHERE shop=? AND khoa>='c' AND khoa<'d'", (shop,))}
    doi = [(r['khoa'], shop, f"c{r['id']}") for r in ds if r['khoa'][0] == 'p' and f"c{r['id']}" in chua_ma]  # đơn chưa sang POS nay đã có mã: vẫn là một dòng theo dõi
    for bang in ('pos_lech', 'pos_lech_viec'):
        db.executemany(f'UPDATE OR IGNORE {bang} SET khoa=? WHERE shop=? AND khoa=?', doi)
    co = {r['khoa']: r for r in rows(db.execute("""SELECT * FROM pos_lech WHERE shop=? AND khoa IN(SELECT value FROM json_each(?)) UNION SELECT * FROM pos_lech WHERE shop=? AND ngay BETWEEN ? AND ? AND tt<>'khop'""",
                                                (shop, json.dumps(list(theo)), shop, tu, den)))}
    moi, sua, viec = [], [], []
    for k, r in theo.items():
        if not _ro(r):
            continue
        cu, d = co.get(k), dict(order_id=r['id'], ma_pos=r['ma_pos'], ngay=r['ngay'], loai=','.join(r['loai']), dau=dau(r), tien=_tien(r), lan_cuoi=luc)
        if not cu:
            moi.append((shop, k, *d.values(), luc))
            viec.append((shop, k, 'thay', None, '', luc))
            continue
        mo_lai = 'Đơn lệch trở lại' if cu['tt'] == 'khop' else 'Số đã đổi so với lần chấp nhận' if cu['tt'] == 'nhan' and cu['dau'] != d['dau'] else ''
        if mo_lai:
            viec.append((shop, k, 'mo_lai', None, mo_lai, luc))
        them = dict(tt='moi', nguoi=None, ly_do='', luc=luc, lan_dau=luc if cu['tt'] == 'khop' else cu['lan_dau']) if mo_lai else {t: cu[t] for t in ('tt', 'nguoi', 'ly_do', 'luc', 'lan_dau')}
        sua.append((*d.values(), *them.values(), shop, k))
    dong = [k for k, c in co.items() if c['tt'] != 'khop' and not (k in theo and (lech(theo[k]) or 'cho' in theo[k]['loai']))]  # đang chờ đồng bộ thì chưa nói được gì
    viec += [(shop, k, 'khop', None, '' if k in theo else 'Đơn không còn trong kỳ so', luc) for k in dong]
    db.executemany('INSERT INTO pos_lech(shop,khoa,order_id,ma_pos,ngay,loai,dau,tien,lan_cuoi,lan_dau) VALUES(?,?,?,?,?,?,?,?,?,?)', moi)
    db.executemany('UPDATE pos_lech SET order_id=?,ma_pos=?,ngay=?,loai=?,dau=?,tien=?,lan_cuoi=?,tt=?,nguoi=?,ly_do=?,luc=?,lan_dau=? WHERE shop=? AND khoa=?', sua)
    db.executemany("UPDATE pos_lech SET tt='khop', luc=?, lan_cuoi=? WHERE shop=? AND khoa=?", [(luc, luc, shop, k) for k in dong])
    db.executemany('INSERT INTO pos_lech_viec(shop,khoa,viec,nguoi,ghi,luc) VALUES(?,?,?,?,?,?)', viec)


def dong_le(db, shop, khoa):
    """Đọc lại đúng một đơn mà không còn thấy ở cả hai bên."""
    luc = bay_gio()
    if db.execute("UPDATE pos_lech SET tt='khop', luc=?, lan_cuoi=? WHERE shop=? AND khoa=? AND tt<>'khop'", (luc, luc, shop, khoa)).rowcount:
        db.execute("INSERT INTO pos_lech_viec(shop,khoa,viec,ghi,luc) VALUES(?,?,'khop','Đơn không còn ở hai bên',?)", (shop, khoa, luc))


def ghi_ngay(db, shop, kq, tu, den, tu_noi=''):
    """Kết quả từng ngày trong khoảng, kể cả ngày không có đơn. Ngày trước lúc nối thì không ghi."""
    co, d, ds = {n['ngay']: n for n in kq['ngay']}, max(tu, tu_noi), []
    while d <= min(den, hom_nay()):
        n = co.get(d) or {'pos': {'so_don': 0, 'tien': 0}, 'crm': {'so_don': 0, 'tien': 0}, 'lech': 0}
        ds.append((shop, d, n['pos']['so_don'], n['crm']['so_don'], n['pos']['tien'], n['crm']['tien'], n['lech'], kq['luc']))
        d = cong_ngay(d, 1)
    db.executemany('INSERT OR REPLACE INTO pos_lech_ngay(shop,ngay,so_pos,so_crm,tien_pos,tien_crm,lech,luc) VALUES(?,?,?,?,?,?,?,?)', ds)


def don_dep(db):
    cu = cong_ngay(hom_nay(), -GIU_KHOP)
    db.execute("DELETE FROM pos_lech_viec WHERE EXISTS(SELECT 1 FROM pos_lech l WHERE l.shop=pos_lech_viec.shop AND l.khoa=pos_lech_viec.khoa AND l.tt='khop' AND l.luc<?)", (cu,))
    db.execute("DELETE FROM pos_lech WHERE tt='khop' AND luc<?", (cu,))
    db.execute('DELETE FROM pos_lech_ngay WHERE ngay<?', (cong_ngay(hom_nay(), -GIU_NGAY),))


# ---------- Đọc ----------
def cua_cac_don(db, shop, khoa):
    """{khóa: {tt, nguoi, ly_do, luc, lan_dau, dau}} của các đơn đang lệch."""
    return {r.pop('khoa'): r for r in rows(db.execute("SELECT khoa,tt,nguoi,ly_do,luc,lan_dau,dau FROM pos_lech WHERE shop=? AND khoa IN(SELECT value FROM json_each(?)) AND tt<>'khop'", (shop, json.dumps(list(khoa)))))}


def lich_su(db, shop, khoa):
    return rows(db.execute('SELECT viec,nguoi,ghi,luc FROM pos_lech_viec WHERE shop=? AND khoa=? ORDER BY id DESC LIMIT 30', (shop, khoa)))


def dai(db, shop, tu_noi=''):
    """DAI ngày gần nhất, cũ trước. tt: khop, lech (còn đơn chưa xử lý xong), nhan (chỉ còn đơn đã chấp nhận), trong (không có đơn), chua (chưa so)."""
    nay = hom_nay()
    tu = cong_ngay(nay, 1 - DAI)
    co = {r['ngay']: r for r in rows(db.execute('SELECT * FROM pos_lech_ngay WHERE shop=? AND ngay>=?', (shop, tu)))}
    mo = {r['ngay']: r for r in rows(db.execute("SELECT ngay, SUM(tt IN('moi','dang')) mo, SUM(tt='nhan') nhan FROM pos_lech WHERE shop=? AND ngay>=? AND tt<>'khop' GROUP BY ngay", (shop, tu)))}
    ds = []
    for i in range(DAI):
        d = cong_ngay(tu, i)
        r, m = co.get(d), mo.get(d) or {'mo': 0, 'nhan': 0}
        tt = 'chua' if not r else 'lech' if m['mo'] else 'nhan' if m['nhan'] else 'khop' if r['so_pos'] or r['so_crm'] else 'trong'
        ds.append(dict(ngay=d, tt=tt, mo=m['mo'], nhan=m['nhan'], **({k: r[k] for k in ('so_pos', 'so_crm', 'tien_pos', 'tien_crm', 'lech', 'luc')} if r else {})))
    return ds


def qua_lau(db):
    """Đơn lệch thật đã quá LAU ngày mà chưa ai xử lý xong, ở cửa hàng đang nối."""
    ch = cau_hinh(db, pc.NGUON)
    if not ch.get('bat'):
        return []
    return rows(db.execute("SELECT khoa,ngay,tien,tt FROM pos_lech WHERE shop=? AND tt IN('moi','dang') AND lan_dau<? ORDER BY ngay", (ch['shop'], cong_ngay(hom_nay(), -LAU) + bay_gio()[10:])))


def mo_cu(db, shop, truoc, so):
    """Đơn còn mở ở ngày cũ hơn khoảng so mỗi đêm: lâu chưa xem lại nhất trước."""
    return rows(db.execute("SELECT khoa,ma_pos,order_id FROM pos_lech WHERE shop=? AND ngay<? AND tt<>'khop' ORDER BY lan_cuoi LIMIT ?", (shop, truoc, so)))


def ma_pos(db, shop, khoa):
    r = db.execute('SELECT ma_pos FROM pos_lech WHERE shop=? AND khoa=?', (shop, khoa)).fetchone()
    return r[0] if r else ''


def khach(db, shop, khoa):
    """Khách của đơn đang theo dõi, để kiểm quyền. None nếu đơn chưa có ở CRM."""
    r = db.execute('SELECT o.customer_id FROM pos_lech l JOIN orders o ON o.id=l.order_id WHERE l.shop=? AND l.khoa=?', (shop, khoa)).fetchone()
    return r and r[0]


# ---------- Người dùng xử lý ----------
def dat(db, shop, khoa, uid, viec, ly_do='', dau_thay='', nhan_lai=False):
    """viec: dang (nhận xử lý), moi (trả lại), nhan (chấp nhận lệch). Bấm hai lần thì lần sau không ghi gì thêm. Trả dòng mới."""
    r = one(db.execute('SELECT * FROM pos_lech WHERE shop=? AND khoa=?', (shop, khoa)))
    if not r:
        raise Loi('Không tìm thấy đơn lệch này', 404)
    if r['tt'] == 'khop':
        raise Loi('Đơn này đã khớp, không cần xử lý nữa', 409)
    if viec == 'nhan' and dau_thay != r['dau']:
        raise Loi('Số của đơn vừa đổi. Xem lại rồi hãy chấp nhận', 409)
    if viec == 'dang' and r['tt'] == 'dang' and r['nguoi'] != uid and not nhan_lai:
        raise Loi('Đang có người khác xử lý đơn này', 409)
    if (r['tt'], r['nguoi'], r['ly_do']) != (viec, None if viec == 'moi' else uid, ly_do):
        luc = bay_gio()
        db.execute('UPDATE pos_lech SET tt=?, nguoi=?, ly_do=?, luc=? WHERE shop=? AND khoa=?', (viec, None if viec == 'moi' else uid, ly_do, luc, shop, khoa))
        db.execute('INSERT INTO pos_lech_viec(shop,khoa,viec,nguoi,ghi,luc) VALUES(?,?,?,?,?,?)', (shop, khoa, {'moi': 'tra_lai'}.get(viec, viec), uid, ly_do, luc))
    return cua_cac_don(db, shop, [khoa])[khoa]
