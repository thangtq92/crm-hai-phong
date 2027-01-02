"""Bàn giao cuối ca: soạn phiếu từ việc đang dở của một người, giao cho người ca sau, người nhận làm rồi ghi lại từng mục.

Không đổi người phụ trách khách, không đổi người giữ việc: phiếu chỉ là danh sách giao kèm lời dặn. Hết ca (người nhận bấm, hoặc quá HAN giờ) thì phiếu tự khép.
Ba phần: 'cho' khách đang chờ trả lời hoặc chờ gọi, 'don' đơn kẹt, 'hen' lịch hẹn có giờ.
Cài đặt ban_giao_mo_khach (mặc định 0, đổi ở mục "cai_dat" của du_an.json): bật thì người nhận mở được hồ sơ các khách trong phiếu tới hết ca."""
import datetime as dt

from . import core, du_an
from .core import Loi, bay_gio, cai_dat, chen, cong_ngay, hom_nay, one, rows, sua

HAN = 24         # giờ: quá chừng này phiếu tự khép
GAN = 3          # ngày: việc gọi trễ lâu hơn thì chỉ nêu số, không kéo vào phiếu
TOI_DA = 60      # số mục nhiều nhất mỗi phần
LOAI = ('cho', 'don', 'hen')
KET = ('Giao thành công', 'Hủy đơn', 'Hoàn hàng')
LIEN_HE = "t.kind IN('goi','follow','cskh','khac')"

# khoa: mục này là gì, để người nhận bàn giao tiếp không bị trùng ('t12' việc, 'o5' đơn, 'h...' hội thoại). tt: '' chưa làm, 'xong', 'chuyen' đã giao tiếp cho ca sau
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS ban_giao(id INTEGER PRIMARY KEY, giao_id INTEGER NOT NULL, nhan_id INTEGER NOT NULL, ghi_chu TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT 'cho',
  luc_giao TEXT NOT NULL, luc_nhan TEXT NOT NULL DEFAULT '', han TEXT NOT NULL DEFAULT '', luc_xong TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS ban_giao_muc(id INTEGER PRIMARY KEY, phieu_id INTEGER NOT NULL, loai TEXT NOT NULL, khoa TEXT NOT NULL, customer_id INTEGER, task_id INTEGER, order_id INTEGER,
  hoi_id TEXT NOT NULL DEFAULT '', viec TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT '', kq TEXT NOT NULL DEFAULT '', luc_xong TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS i_ban_giao_nhan ON ban_giao(nhan_id, tt);
CREATE INDEX IF NOT EXISTS i_ban_giao_giao ON ban_giao(giao_id, tt);
CREATE INDEX IF NOT EXISTS i_ban_giao_muc ON ban_giao_muc(phieu_id);
CREATE INDEX IF NOT EXISTS i_ban_giao_khach ON ban_giao_muc(customer_id);
"""


def _cong_gio(gio):
    return (dt.datetime.now() + dt.timedelta(hours=gio)).isoformat(timespec='seconds')


def duoc_mo(db, cid, uid):
    """Người đang giữ ca có được mở hồ sơ khách này không. Tắt sẵn, xem đầu tệp."""
    return bool(cai_dat(db)['ban_giao_mo_khach']) and db.execute("""SELECT 1 FROM ban_giao_muc m JOIN ban_giao g ON g.id=m.phieu_id
        WHERE m.customer_id=? AND g.nhan_id=? AND g.tt='nhan' AND g.han>? AND m.tt<>'chuyen'""", (cid, uid, bay_gio())).fetchone() is not None


def khach_mo(db, uid):
    """Mã mọi khách người này được mở nhờ đang giữ ca, cùng luật với duoc_mo."""
    if not cai_dat(db)['ban_giao_mo_khach']:
        return []
    return [r[0] for r in db.execute("""SELECT DISTINCT m.customer_id FROM ban_giao_muc m JOIN ban_giao g ON g.id=m.phieu_id
        WHERE m.customer_id IS NOT NULL AND g.nhan_id=? AND g.tt='nhan' AND g.han>? AND m.tt<>'chuyen'""", (uid, bay_gio()))]


# ---------- Soạn ----------
def _viec(db, uid):
    """(chờ gọi, lịch hẹn, số việc trễ lâu)."""
    nay = hom_nay()
    ds = rows(db.execute(f"""SELECT t.id task_id, t.customer_id, t.title, t.due, t.gio FROM tasks t JOIN customers c ON c.id=t.customer_id
        WHERE t.owner_id=? AND t.status='cho' AND {LIEN_HE} AND c.dnc=0 AND t.due>=? AND (t.due<=? OR t.gio<>'' AND t.due<=?) ORDER BY t.due, t.gio='', t.gio, t.id""",
                         (uid, cong_ngay(nay, -GAN), nay, cong_ngay(nay, 1))))
    cu = db.execute(f"SELECT COUNT(*) FROM tasks t JOIN customers c ON c.id=t.customer_id WHERE t.owner_id=? AND t.status='cho' AND {LIEN_HE} AND c.dnc=0 AND t.due<?", (uid, cong_ngay(nay, -GAN))).fetchone()[0]
    cho, hen = [], []
    for r in ds:
        ngay = core.ngay_vn(r['due'])[:5]  # ghi ngày, không ghi "hôm nay", "ngày mai": ca đêm đọc phiếu khi đã sang ngày khác
        muc = dict(khoa=f"t{r['task_id']}", customer_id=r['customer_id'], task_id=r['task_id'], order_id=None, hoi_id='')
        if r['gio'] and r['due'] >= nay:
            hen.append(muc | dict(viec=f"Hẹn {r['gio']} ngày {ngay}: {r['title']}"[:200]))
        else:
            cho.append(muc | dict(viec=(r['title'] + ('' if r['due'] == nay else f', trễ từ {ngay}'))[:200]))
    return cho, hen, cu


def _chat(db, uid):
    if 'chat' not in du_an.D['ket_noi']:
        return []
    from .nguon import pk_chat as ch
    return [dict(khoa=f"h{r['id']}", customer_id=r['kh'], task_id=None, order_id=None, hoi_id=r['id'], viec=f"Khách nhắn, chưa ai trả lời từ {r['cho_tu'][11:16]} {core.ngay_vn(r['cho_tu'])[:5]}")
            for r in db.execute(f"""SELECT h.id, h.cho_tu, c.id kh FROM {ch.TU} WHERE {ch.CHUA_XONG} AND h.cho_tu<>'' AND h.loai='INBOX' AND COALESCE(h.nhan,h.uid,c.owner_id)=?
                ORDER BY h.cho_tu DESC LIMIT ?""", (uid, TOI_DA))]


def _don(db, uid):
    from .don_so import TRE
    co = {}
    if du_an.D['ket_noi'].get('pancake') is not None:
        from .nguon.pk_hanh_trinh import CUU, VE
        for r in db.execute("""SELECT o.id, o.customer_id kh FROM (SELECT order_id FROM pos_day WHERE tt='loi' UNION SELECT order_id FROM pos_di WHERE tt='loi') v
                JOIN orders o ON o.id=v.order_id JOIN customers c ON c.id=o.customer_id WHERE o.status='Chờ giao' AND c.owner_id=? ORDER BY o.id LIMIT ?""", (uid, TOI_DA)):
            co[r['id']] = r['kh'], 'Chưa sang được POS Cake, cần gửi lại'
        for r in db.execute(f"""SELECT o.id, o.customer_id kh, CASE WHEN {VE} THEN 1 ELSE 0 END ve FROM don_pos d JOIN orders o ON o.id=d.order_id JOIN customers c ON c.id=o.customer_id
                WHERE c.owner_id=? AND (({CUU}) OR ({VE})) ORDER BY ve, o.id LIMIT ?""", (uid, TOI_DA)):
            co.setdefault(r['id'], (r['kh'], 'Đang hoàn về kho' if r['ve'] else 'Hãng giao chưa được, cần gọi khách'))
    for r in db.execute(f'SELECT o.id, o.customer_id kh, o.eta FROM orders o JOIN customers c ON c.id=o.customer_id WHERE c.owner_id=? AND o.cu=0 AND {TRE} ORDER BY o.eta DESC, o.id LIMIT ?', (uid, hom_nay(), TOI_DA)):
        co.setdefault(r['id'], (r['kh'], f"Quá ngày hẹn giao {core.ngay_vn(r['eta'])[:5]}"))
    return [dict(khoa=f'o{i}', customer_id=kh, task_id=None, order_id=i, hoi_id='', viec=v) for i, (kh, v) in co.items()]


def soan(db, uid):
    """{cho, don, hen, tre_lau, du}: việc đang dở của người này, cộng mục nhận từ ca trước mà chưa làm. du: phần nào bị cắt bớt vì quá dài."""
    cho, hen, cu = _viec(db, uid)
    kq = {'cho': _chat(db, uid) + cho, 'don': _don(db, uid), 'hen': hen}
    dang = phieu(db, 'g.nhan_id=? AND g.tt=? AND g.han>?', (uid, 'nhan', bay_gio()), ' LIMIT 5')
    co = {m['khoa'] for ds in kq.values() for m in ds}
    for m in (m for p in dang for m in _muc(db, p['id']) if not m['da']):
        if m['khoa'] not in co:
            co.add(m['khoa'])
            kq[m['loai']].append({k: m[k] for k in ('khoa', 'customer_id', 'task_id', 'order_id', 'hoi_id', 'viec', 'ghi_chu')} | {'ca_truoc': 1})
    du = {k: len(ds) - TOI_DA for k, ds in kq.items() if len(ds) > TOI_DA}
    kq = {k: ds[:TOI_DA] for k, ds in kq.items()}
    for ds in kq.values():
        _kem_khach(db, ds)
    return kq | {'tre_lau': cu, 'du': du}


def _kem_khach(db, ds):
    """Gắn tên, số điện thoại, tình trạng đơn vào từng mục."""
    def lay(sql, ma):
        ma = list({m for m in ma if m})
        return {r['id']: r for r in rows(db.execute(f"{sql} WHERE id IN({','.join('?' * len(ma))})", ma))} if ma else {}
    khach = lay('SELECT id, name, phone, dnc FROM customers', (m['customer_id'] for m in ds))
    don = lay('SELECT id, ma_ngoai, status, hang FROM orders', (m['order_id'] for m in ds))
    hoi = lay('SELECT id, ten name, sdt phone, 0 dnc FROM chat_hoi', (m['hoi_id'] for m in ds if m['customer_id'] not in khach))
    for m in ds:
        k = khach.get(m['customer_id']) or hoi.get(m['hoi_id']) or {}
        m.update(name=k.get('name') or 'Khách chưa rõ tên', phone=k.get('phone') or '', dnc=k.get('dnc') or 0)
        if m['order_id']:
            o = don.get(m['order_id']) or {}
            m.update(don=o.get('ma_ngoai') or f"#{m['order_id']}", don_tt=o.get('status') or '', hang=o.get('hang') or '')
    return ds


# ---------- Phiếu ----------
def _muc(db, pid):
    """Các mục của phiếu. da: đã làm xong, kể cả khi làm ở chỗ khác (việc đã khép, đơn đã có kết quả, khách đã được trả lời)."""
    chat = 'chat' in du_an.D['ket_noi']
    ds = rows(db.execute(f"""SELECT m.*, t.status viec_tt, o.status don_tt, {"h.cho_tu" if chat else "NULL"} cho_tu FROM ban_giao_muc m LEFT JOIN tasks t ON t.id=m.task_id LEFT JOIN orders o ON o.id=m.order_id
        {"LEFT JOIN chat_hoi h ON h.id=m.hoi_id" if chat else ''} WHERE m.phieu_id=? ORDER BY m.id LIMIT ?""", (pid, TOI_DA * len(LOAI))))
    for m in ds:
        m['da'] = int(m['tt'] != '' or bool(m['task_id'] and m['viec_tt'] not in ('cho', 'tam_dung')) or bool(m['order_id'] and (m['don_tt'] is None or m['don_tt'] in KET)) or bool(m['hoi_id'] and not m['cho_tu']))
    return ds


def phieu(db, dk, a, duoi=''):
    """Phiếu theo điều kiện, mới trước. con: số mục chưa ai bấm xong."""
    ds = rows(db.execute(f"""SELECT g.*, a.name giao_ten, b.name nhan_ten, (SELECT COUNT(*) FROM ban_giao_muc m WHERE m.phieu_id=g.id) so_muc
        FROM ban_giao g LEFT JOIN users a ON a.id=g.giao_id LEFT JOIN users b ON b.id=g.nhan_id WHERE {dk} ORDER BY g.id DESC{duoi}""", a))
    nay, cu = bay_gio(), _cong_gio(-HAN)
    for g in ds:
        if g['tt'] == 'nhan' and g['han'] <= nay or g['tt'] == 'cho' and g['luc_giao'] <= cu:
            g['tt'] = 'het_han'
    return ds


def day_du(db, g, mo_sdt, nguoi_giao=None):
    """Phiếu kèm từng mục. mo_sdt=False (chưa nhận ca, hoặc ca đã khép): bỏ số điện thoại.
    nguoi_giao: người xem là người giao. Mục họ nhận từ ca trước rồi giao tiếp mà khách không phải của họ thì cũng bỏ số, nếu không giao tiếp là giữ được số mãi."""
    g['muc'], an = _kem_khach(db, _muc(db, g['id'])), set()
    if nguoi_giao:
        an = {r[0] for r in db.execute("""SELECT m.id FROM ban_giao_muc m LEFT JOIN customers c ON c.id=m.customer_id WHERE m.phieu_id=? AND c.owner_id IS NOT ?
            AND m.khoa IN(SELECT t.khoa FROM ban_giao n JOIN ban_giao_muc t ON t.phieu_id=n.id WHERE n.nhan_id=? AND n.id<?)""", (g['id'], nguoi_giao, nguoi_giao, g['id']))}
    for m in g['muc']:
        if not mo_sdt or m['id'] in an:
            m['phone'] = ''
    return g


def cua_toi(db, uid):
    """(phiếu chờ tôi nhận và ca tôi đang giữ, phiếu tôi đã giao trong HAN giờ)."""
    song = "(g.tt='cho' AND g.luc_giao>? OR g.tt='nhan' AND g.han>?)"
    moc, nay = _cong_gio(-HAN), bay_gio()
    nhan = [day_du(db, g, g['tt'] == 'nhan') for g in phieu(db, f'g.nhan_id=? AND {song}', (uid, moc, nay), ' LIMIT 5')]
    giao = [day_du(db, g, True, uid) for g in phieu(db, f"g.giao_id=? AND ({song} OR g.tt IN('tu_choi','xong') AND g.luc_giao>?)", (uid, moc, nay, moc), ' LIMIT 3')]
    return nhan, giao


def tap(db, uid, xem_het, trang, moi):
    """Các phiếu trước đây: của mình, hoặc của cả đội."""
    dk, a = ('1=1', []) if xem_het else ('(g.giao_id=? OR g.nhan_id=?)', [uid, uid])
    return {'tong': db.execute(f'SELECT COUNT(*) FROM ban_giao g WHERE {dk}', a).fetchone()[0], 'ds': phieu(db, dk, [*a, moi, (trang - 1) * moi], ' LIMIT ? OFFSET ?')}


def lay(db, pid):
    ds = phieu(db, 'g.id=?', (pid,))
    if not ds:
        raise Loi('Không tìm thấy phiếu bàn giao', 404)
    return ds[0]


def giao(db, uid, nhan_id, ghi_chu, chon):
    """chon = {khoa: lời dặn}. Chỉ nhận mục đang có trong bản soạn của chính người giao."""
    dang = phieu(db, "g.giao_id=? AND g.tt='cho'", (uid,))
    if any(g['tt'] == 'cho' for g in dang):
        raise Loi('Bạn đang có một phiếu chờ người khác nhận. Rút phiếu đó lại rồi giao phiếu mới')
    ban = soan(db, uid)
    co = {m['khoa']: (loai, m) for loai in LOAI for m in ban[loai]}
    if any(k not in co for k in chon):
        raise Loi('Có mục vừa được xử lý xong. Tải lại trang rồi giao', 409)
    if not chon and not ghi_chu:
        raise Loi('Chọn ít nhất một mục, hoặc ghi lời dặn cho ca sau')
    pid = chen(db, 'ban_giao', dict(giao_id=uid, nhan_id=nhan_id, ghi_chu=ghi_chu, luc_giao=bay_gio()))
    for k, dan in chon.items():
        loai, m = co[k]
        chen(db, 'ban_giao_muc', dict(phieu_id=pid, loai=loai, khoa=k, customer_id=m['customer_id'], task_id=m['task_id'], order_id=m['order_id'], hoi_id=m['hoi_id'], viec=m['viec'], ghi_chu=dan))
    return pid


def nhan(db, g):
    """Nhận phiếu: mục mà người giao đã nhận từ ca trước nữa thì khép ở phiếu cũ, để một mục không nằm ở hai người."""
    sua(db, 'ban_giao', g['id'], dict(tt='nhan', luc_nhan=bay_gio(), han=_cong_gio(HAN)))
    db.execute("""UPDATE ban_giao_muc SET tt='chuyen', luc_xong=? WHERE tt='' AND khoa IN(SELECT khoa FROM ban_giao_muc WHERE phieu_id=?)
        AND phieu_id IN(SELECT id FROM ban_giao WHERE nhan_id=? AND tt='nhan')""", (bay_gio(), g['id'], g['giao_id']))


def khep(db, g, tt, ly_do=''):
    sua(db, 'ban_giao', g['id'], dict(tt=tt, luc_xong=bay_gio(), ly_do=ly_do))


def muc_dang_giu(db, mid, uid):
    m = one(db.execute("SELECT m.*, g.giao_id FROM ban_giao_muc m JOIN ban_giao g ON g.id=m.phieu_id WHERE m.id=? AND g.nhan_id=? AND g.tt='nhan' AND g.han>?", (mid, uid, bay_gio())))
    if not m:
        raise Loi('Mục này không thuộc ca bạn đang giữ', 404)
    return m


def nguoi_nhan(db, uid, co_viec):
    """Người có thể nhận ca: đang hoạt động, mở được màn Việc hôm nay, thêm sửa được dữ liệu."""
    return [dict(id=r['id'], name=r['name'], role=r['role']) for r in db.execute('SELECT id,name,role FROM users WHERE active=1 AND id<>? ORDER BY name,id', (uid,)) if co_viec(r['role'])]


# ---------- Chuông ----------
def tin(db):
    """[(người, loại, mã phiếu, số mục)] cho bao_tin: phiếu chờ nhận, phiếu bị từ chối mà chưa giao lại."""
    moc = _cong_gio(-HAN)
    kq = [(r['nhan_id'], 'cho', r['id'], r['n']) for r in db.execute("SELECT g.id,g.nhan_id,(SELECT COUNT(*) FROM ban_giao_muc m WHERE m.phieu_id=g.id) n FROM ban_giao g WHERE g.tt='cho' AND g.luc_giao>?", (moc,))]
    return kq + [(r['giao_id'], 'tu_choi', r['id'], 0) for r in db.execute("SELECT g.id,g.giao_id FROM ban_giao g WHERE g.tt='tu_choi' AND g.luc_xong>? AND NOT EXISTS(SELECT 1 FROM ban_giao s WHERE s.giao_id=g.giao_id AND s.id>g.id)", (moc,))]


def hen_ca(db, den):
    """{người nhận ca: [việc hẹn giờ hôm nay tới lúc den]}: nhắc cả người đang giữ ca, không chỉ người phụ trách khách."""
    kq = {}
    for r in db.execute("""SELECT g.nhan_id u, t.id, t.customer_id, t.gio FROM ban_giao g JOIN ban_giao_muc m ON m.phieu_id=g.id JOIN tasks t ON t.id=m.task_id
            WHERE g.tt='nhan' AND g.han>? AND m.tt='' AND t.status='cho' AND t.due=? AND t.gio<>'' AND t.gio<=? AND t.owner_id<>g.nhan_id ORDER BY t.gio""", (bay_gio(), hom_nay(), den)):
        kq.setdefault(r['u'], []).append(r)
    return kq
