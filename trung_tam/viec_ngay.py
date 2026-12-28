"""Việc chính trong ngày: đầu ca mỗi người chọn 1 tới 3 việc trong việc đã giao cho mình; cuối ca CRM tự kể việc đã xong, người chỉ ghi chỗ đang vướng.
Chỗ vướng thành một phiếu giao việc cho người gỡ. Trưởng nhóm hoặc người gỡ phải trả lời trong một ngày làm việc của họ, quá hạn thì mỗi ngày làm nhắc một lần.
Không bắt buộc, không đếm người không ghi. KHÔNG dùng để chấm công, tính lương, tính thưởng: các phần đó không được đọc kho này, và phiếu gỡ vướng không tính vào Vinh danh, không tính vào lần chậm phản hồi.
Khác mt_nhip.py (tốc độ của mục tiêu) và nhip_song.py (máy chủ còn chạy không)."""
from . import giao_viec as G
from . import muc_tieu, nen, thong_bao, tin_du_an, viec_chat, viec_phan_hoi
from . import ns_nen as N
from .nen import Loi, bay_gio, chen, chuoi, ghi, one, route, rows, so_nguyen

CHON, VUONG, NHAC = 3, 5, 5  # số việc chính một ngày, số chỗ vướng một người báo một ngày, số ngày nhắc tối đa
SCHEMA = """
CREATE TABLE IF NOT EXISTS viec_ngay(id INTEGER PRIMARY KEY, ai INTEGER NOT NULL REFERENCES tai_khoan(id), ngay TEXT NOT NULL, vao TEXT NOT NULL DEFAULT '', ra TEXT NOT NULL DEFAULT '', UNIQUE(ai, ngay));
CREATE INDEX IF NOT EXISTS vng_ngay ON viec_ngay(ngay);
CREATE TABLE IF NOT EXISTS viec_ngay_chon(ngay_id INTEGER NOT NULL REFERENCES viec_ngay(id), viec_id INTEGER NOT NULL REFERENCES giao_viec(id), PRIMARY KEY(ngay_id, viec_id)) WITHOUT ROWID;
-- viec_id: việc đang vướng, có thể trống. phieu_id: phiếu giao việc cho người gỡ. go: người gỡ. truong: quản lý trực tiếp lúc báo. han: hạn trả lời. nhac: ngày nhắc gần nhất, lan: đã nhắc mấy ngày
CREATE TABLE IF NOT EXISTS viec_ngay_vuong(id INTEGER PRIMARY KEY, ai INTEGER NOT NULL REFERENCES tai_khoan(id), ngay TEXT NOT NULL, nd TEXT NOT NULL, viec_id INTEGER, phieu_id INTEGER NOT NULL UNIQUE REFERENCES giao_viec(id),
  go INTEGER NOT NULL, truong INTEGER, luc TEXT NOT NULL, han TEXT NOT NULL, nhac TEXT NOT NULL DEFAULT '', lan INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS vnv_ai ON viec_ngay_vuong(ai, ngay);
CREATE INDEX IF NOT EXISTS vnv_go ON viec_ngay_vuong(go);
CREATE INDEX IF NOT EXISTS vnv_truong ON viec_ngay_vuong(truong) WHERE truong IS NOT NULL;
CREATE INDEX IF NOT EXISTS vnv_han ON viec_ngay_vuong(han);
CREATE INDEX IF NOT EXISTS gvb_ai ON giao_viec_buoc(ai, luc);
"""
# Lời trả lời gần nhất của người gỡ hoặc trưởng nhóm. Chỉ bấm Nhận việc thì chưa phải trả lời
TRA = "(SELECT MAX(b.id) FROM giao_viec_buoc b WHERE b.viec_id=w.phieu_id AND b.ai IN(w.go,w.truong) AND b.viec IN('loi','hoi','dap','gui','xong'))"


def khoi_tao():
    nen.db().executescript(SCHEMA)


# ---------- Quyền, người gỡ ----------
def _xem_duoc(u, ai):
    return ai == u['id'] or G.het(u) or ai in G.duoi(u)


def nguoi_go(u):
    """(id trưởng nhóm hoặc None, [người chọn được để gỡ, trưởng nhóm đứng đầu]): quản lý trực tiếp, người đã giao việc cho mình, người mình giao việc được."""
    tren = [i for i in G._nguoi_duyet({'ai': u['id'], 'giao': u['id']}) if i != u['id']]
    giao = [r[0] for r in nen.db().execute('SELECT DISTINCT giao FROM giao_viec WHERE bo=0 AND ai=? AND tt<2', (u['id'],))]
    con = muc_tieu.nguoi()
    ids = dict.fromkeys([*tren, *giao, *(n['id'] for n in G._giao_cho(u))])
    return tren[0] if tren else None, [con[i] for i in ids if i in con and i != u['id']]


def han_tra(go, truong, luc):
    """Hạn trả lời: hết một ngày làm việc của trưởng nhóm. Trưởng nhóm không có lịch làm thì tính theo người gỡ, rồi tới 24 giờ."""
    ca = N.lich_ca()
    for i in dict.fromkeys(i for i in (truong, go) if i):
        lich = N.ca_cua(N.cua({'id': i}) or {'ca_id': 0}, ca)['lich'].values()
        phut = max((sum(b - a for _, a, b, _ in N.buoi_cua(ng)) for ng in lich), default=0)
        han = phut and viec_phan_hoi.tinh_han([i], luc, phut).get(i)
        if han:
            return han
    return nen.lui_ngay(-1, luc.isoformat())


# ---------- Đọc ----------
def _gon(ds, nay):
    return [{k: v[k] for k in ('id', 'ten', 'han', 'tt', 'uu')} | {'tre': v['tt'] < G.DUYET and v['han'] < nay} for v in ds]


def _vuong(dk, ts, u):
    """Các chỗ vướng kèm lời trả lời gần nhất. mo: người đang xem mở được phiếu."""
    ds = rows(nen.db().execute(f"""SELECT w.*,p.tt,p.ten phieu_ten,v.ten viec_ten,t.nd tra_nd,t.luc tra_luc,t.ai tra_ai FROM viec_ngay_vuong w JOIN giao_viec p ON p.id=w.phieu_id AND p.bo=0 LEFT JOIN giao_viec v ON v.id=w.viec_id
        LEFT JOIN giao_viec_buoc t ON t.id={TRA} WHERE {dk} ORDER BY w.han,w.id LIMIT 50""", ts))
    ng, luc = muc_tieu.nguoi({i for w in ds for i in (w['ai'], w['go'], w['tra_ai'])}), N.gio().isoformat()
    return [{'id': w['id'], 'nd': w['nd'], 'ngay': w['ngay'], 'viec': w['viec_ten'] or '', 'phieu': w['phieu_id'], 'tt': w['tt'], 'han': w['han'], 'ai': ng.get(w['ai']), 'go': ng.get(w['go']),
             'tra': {'ten': (ng.get(w['tra_ai']) or {}).get('ten', ''), 'nd': w['tra_nd'], 'luc': w['tra_luc']} if w['tra_ai'] else None,
             'qua': not w['tra_ai'] and w['tt'] < G.DUYET and w['han'] <= luc, 'mo': G.het(u) or u['id'] in (w['ai'], w['go'], w['truong'])} for w in ds]


def cho_tra(u):
    """Chỗ vướng đang chờ chính người này trả lời, ở vai người gỡ hoặc trưởng nhóm."""
    return _vuong(f'(w.go=? OR w.truong=?) AND p.tt<2 AND {TRA} IS NULL', (u['id'], u['id']), u)


def mot_ngay(ai, ngay, u):
    """Một ngày của một người. xong: CRM tự lấy từ các lần báo xong trong ngày, không ai phải khai."""
    d, nay = nen.db(), N.nay()
    r = one(d.execute('SELECT * FROM viec_ngay WHERE ai=? AND ngay=?', (ai, ngay))) or {'id': 0, 'vao': '', 'ra': ''}
    chon = rows(d.execute('SELECT v.* FROM viec_ngay_chon c JOIN giao_viec v ON v.id=c.viec_id AND v.bo=0 AND v.ai=? WHERE c.ngay_id=? ORDER BY v.uu DESC,v.han,v.id', (ai, r['id'])))
    mai = nen.lui_ngay(-1, ngay)[:10]
    xong = rows(d.execute("SELECT * FROM giao_viec WHERE bo=0 AND ai=? AND tt>=2 AND id IN(SELECT viec_id FROM giao_viec_buoc WHERE ai=? AND viec IN('gui','xong') AND luc>=? AND luc<?) ORDER BY id LIMIT 100", (ai, ai, ngay, mai)))
    return {'ngay': ngay, 'nay': nay, 'ai': muc_tieu.nguoi({ai}).get(ai), 'minh': ai == u['id'], 'vao': r['vao'], 'ra': r['ra'], 'chon': _gon(chon, nay), 'xong': _gon(xong, nay),
            'xong_chat': viec_chat.xong_tu(ai, ngay) - viec_chat.xong_tu(ai, mai), 'vuong': _vuong('w.ai=? AND w.ngay=?', (ai, ngay), u)}


def viec_mo(ai, nay):
    """Việc đang mở của một người, để chọn làm việc chính."""
    return _gon(rows(nen.db().execute('SELECT * FROM giao_viec WHERE bo=0 AND ai=? AND tt<2 ORDER BY uu DESC,han,id LIMIT 100', (ai,))), nay)


def nhom_ngay(u, ids, ngay, moi, trang):
    """(tổng, một trang) những người đã ghi ngày này. ids None: mọi người trừ mình."""
    dk, ts = ('n.ngay=? AND n.ai<>?', (ngay, u['id'])) if ids is None else (f"n.ngay=? AND n.ai IN({','.join('?' * len(ids))})", (ngay, *ids))
    d = nen.db()
    ds = rows(d.execute(f"""SELECT n.ai,n.vao,n.ra,(SELECT COUNT(*) FROM viec_ngay_chon c JOIN giao_viec v ON v.id=c.viec_id AND v.bo=0 WHERE c.ngay_id=n.id) chon,
        (SELECT COUNT(*) FROM viec_ngay_vuong w JOIN giao_viec p ON p.id=w.phieu_id AND p.bo=0 WHERE w.ai=n.ai AND w.ngay=n.ngay) vuong
        FROM viec_ngay n JOIN tai_khoan k ON k.id=n.ai WHERE {dk} ORDER BY k.ten,k.id LIMIT ? OFFSET ?""", (*ts, moi, (trang - 1) * moi)))
    ng = muc_tieu.nguoi({r['ai'] for r in ds})
    return d.execute(f'SELECT COUNT(*) FROM viec_ngay n WHERE {dk}', ts).fetchone()[0], [r | {'ai': ng.get(r['ai'])} for r in ds]


def _ngay(x):
    ngay = N.ngay(x.q.get('ngay') or N.nay())
    if ngay > N.nay():
        raise Loi('Ngày này chưa tới')
    return ngay


@route('GET', '/tt/api/viec/ngay')
def xem(x):
    """?ai=&ngay=, bỏ trống là mình, hôm nay. Của mình hôm nay thì kèm mo (việc chọn được), go (người gỡ chọn được), cho (chỗ vướng chờ mình trả lời)."""
    u, ngay = x.user, _ngay(x)
    ai = so_nguyen(x.q['ai'], 'Người') if x.q.get('ai') else u['id']
    if not _xem_duoc(u, ai):
        raise Loi('Chỉ người đó và quản lý của họ xem được', 403)
    kq = mot_ngay(ai, ngay, u) | {'quan_ly': G.het(u) or bool(G.duoi(u))}
    if ai == u['id'] and ngay == kq['nay']:
        kq['mo'] = viec_mo(ai, ngay)
        kq |= {'go': nguoi_go(u)[1], 'cho': cho_tra(u)}
    return kq


@route('GET', '/tt/api/viec/ngay/nhom')
def nhom(x):
    """?ngay=&trang=&moi=: những người trong nhóm ĐÃ ghi ngày này, xếp theo tên. Cố ý không trả số hay tên người không ghi."""
    u, ngay = x.user, _ngay(x)
    ds = None if G.het(u) else sorted(G.duoi(u))
    if ds == []:
        raise Loi('Phần này dành cho quản lý', 403)
    tong, kq = nhom_ngay(u, ds, ngay, *thong_bao.trang(x.q))
    return {'ngay': ngay, 'tong': tong, 'ds': kq}


# ---------- Ghi ----------
def _dong(d, uid, cot):
    """Dòng của hôm nay, ghi giờ vào cột vao hoặc ra. Gọi trong khóa ghi."""
    ngay = N.nay()
    d.execute('INSERT OR IGNORE INTO viec_ngay(ai,ngay) VALUES(?,?)', (uid, ngay))
    d.execute(f"UPDATE viec_ngay SET {'ra' if cot == 'ra' else 'vao'}=? WHERE ai=? AND ngay=?", (N.gio().isoformat(), uid, ngay))
    return d.execute('SELECT id FROM viec_ngay WHERE ai=? AND ngay=?', (uid, ngay)).fetchone()[0]


@route('POST', '/tt/api/viec/ngay/vao')
def vao(x):
    """{viec: [1 tới 3 mã]}: việc chính hôm nay, chỉ trong việc giao cho chính mình. Gửi lại thì thay lựa chọn cũ."""
    ds = x.body.get('viec')
    if not isinstance(ds, list) or not 0 < len(ds) <= CHON:
        raise Loi(f'Chọn từ 1 tới {CHON} việc chính')
    chon_viec(x.user['id'], {so_nguyen(i, 'Việc') for i in ds})
    return {'ok': True}


def chon_viec(uid, ids):
    with ghi() as d:
        i = _dong(d, uid, 'vao')
        duoc = d.execute(f"SELECT COUNT(*) FROM giao_viec v WHERE v.bo=0 AND v.ai=? AND v.id IN({','.join('?' * len(ids))}) AND (v.tt<2 OR v.id IN(SELECT viec_id FROM viec_ngay_chon WHERE ngay_id=?))", (uid, *ids, i)).fetchone()[0]
        if duoc != len(ids):
            raise Loi('Chỉ chọn được việc đang mở và giao cho chính bạn. Tải lại để xem danh sách mới', 409)
        d.execute('DELETE FROM viec_ngay_chon WHERE ngay_id=?', (i,))
        d.executemany('INSERT INTO viec_ngay_chon VALUES(?,?)', [(i, v) for v in sorted(ids)])


@route('POST', '/tt/api/viec/ngay/ra')
def ra(x):
    """{vuong?: {nd, go, viec_id?}}: khép ngày. Việc đã xong CRM tự lấy, chỉ gửi chỗ đang vướng nếu có. Gửi lại để báo thêm chỗ vướng. Trả {phieu}: mã phiếu gỡ vướng, null nếu không vướng."""
    b, u = x.body.get('vuong'), x.user
    if b is None:
        with ghi() as d:
            _dong(d, u['id'], 'ra')
        return {'phieu': None}
    if not isinstance(b, dict):
        raise Loi('Yêu cầu chưa đúng')
    nd, go = chuoi(b.get('nd'), 1000), so_nguyen(b.get('go'), 'Người gỡ')
    if len(nd) < 5:
        raise Loi('Ghi rõ đang vướng gì, để người gỡ hiểu ngay')
    truong, duoc = nguoi_go(u)
    if go not in {n['id'] for n in duoc}:
        raise Loi('Chọn quản lý trực tiếp, người đã giao việc cho bạn, hoặc người bạn quản lý', 403)
    return {'phieu': bao_vuong(u, nd, go, truong, so_nguyen(b['viec_id'], 'Việc') if b.get('viec_id') else None)}


def bao_vuong(u, nd, go, truong, viec_id):
    """Mở phiếu giao việc cho người gỡ; trưởng nhóm không phải người gỡ thì được chia sẻ phiếu để vào trả lời. Người báo vướng là người duyệt phiếu, tức là xác nhận đã gỡ."""
    ngay, luc = N.nay(), N.gio()
    han = han_tra(go, truong, luc)
    ten = 'Gỡ vướng: ' + ' '.join(nd.split())[:100]
    with ghi() as d:
        v = viec_id and one(d.execute('SELECT id,ten FROM giao_viec WHERE id=? AND ai=? AND bo=0', (viec_id, u['id'])))
        if viec_id and not v:
            raise Loi('Việc đang vướng phải là việc giao cho chính bạn', 404)
        cu = rows(d.execute('SELECT w.nd,w.viec_id FROM viec_ngay_vuong w JOIN giao_viec p ON p.id=w.phieu_id AND p.bo=0 WHERE w.ai=? AND w.ngay=?', (u['id'], ngay)))
        if {'nd': nd, 'viec_id': viec_id} in cu:
            raise Loi('Chỗ vướng này đã báo rồi, người gỡ đã nhận được', 409)
        if len(cu) >= VUONG:
            raise Loi(f'Mỗi ngày báo tối đa {VUONG} chỗ vướng. Còn nhiều hơn thì nói chuyện trực tiếp với quản lý')
        _dong(d, u['id'], 'ra')
        i = chen(d, 'giao_viec', {'ten': ten, 'xong_khi': 'Người báo vướng làm tiếp được', 'mo_ta': nd + (f"\nViệc đang vướng: V{v['id']} {v['ten']}" if v else ''), 'giao': u['id'], 'ai': go, 'han': max(han[:10], ngay), 'tao': bay_gio()})
        G._buoc(d, i, u['id'], 'giao')
        if truong and truong != go:
            d.execute("INSERT INTO giao_viec_nguoi VALUES(?,'chia',?,?,?)", (i, truong, u['id'], bay_gio()))
        chen(d, 'viec_ngay_vuong', {'ai': u['id'], 'ngay': ngay, 'nd': nd, 'viec_id': viec_id, 'phieu_id': i, 'go': go, 'truong': truong, 'luc': luc.isoformat(), 'han': han})
    duong = f'muc-tieu?tab=ngay&viec={i}'
    chu = f'{nd[:300]}\nTrả lời trước {han[11:16]} ngày {G._ngay(han[:10])}.'
    thong_bao.bao('viec_moi', [go], f"{u['ten']} đang vướng, cần bạn gỡ", chu, duong, 'Trả lời', 'Giao việc', khoa=f'viec-moi:{i}')
    if truong and truong != go:
        thong_bao.bao('hoi_dap', [truong], f"{u['ten']} trong nhóm bạn đang vướng", chu, duong, 'Trả lời', 'Giao việc', khoa=f'vuong-bao:{i}')
    return i


# ---------- Nhắc ----------
def nhac():
    """Vòng của thong_bao gọi mỗi phút. Quá một ngày làm việc chưa ai trả lời: nhắc người gỡ và trưởng nhóm, mỗi ngày làm một lần, tối đa NHAC ngày."""
    luc, nay = N.gio(), N.nay()
    ds = rows(nen.db().execute(f"""SELECT w.id,w.phieu_id,w.go,w.truong,w.nd,k.ten FROM viec_ngay_vuong w JOIN giao_viec p ON p.id=w.phieu_id AND p.bo=0 AND p.tt<2 JOIN tai_khoan k ON k.id=w.ai AND k.hoat_dong=1
        WHERE w.han<=? AND w.nhac<>? AND w.lan<? AND {TRA} IS NULL ORDER BY w.han LIMIT 200""", (luc.isoformat(), nay, NHAC)))
    if not ds or luc.hour < 8:
        return
    lam = {i for i in {i for w in ds for i in (w['go'], w['truong'])} - {None} if tin_du_an.di_lam(nay, i)}  # ai nghỉ theo ca của mình thì để hôm họ đi làm
    ds = [w for w in ds if lam & {w['go'], w['truong']}]
    with ghi() as d:  # tiến trình khác vừa nhắc rồi thì thôi
        ds = [w for w in ds if d.execute('UPDATE viec_ngay_vuong SET nhac=?,lan=lan+1 WHERE id=? AND nhac<>?', (nay, w['id'], nay)).rowcount]
    for w in ds:
        thong_bao.bao('viec_cham', lam & {w['go'], w['truong']}, f"Chỗ vướng của {w['ten']} chưa ai trả lời", f"{w['nd'][:300]}\nĐã quá một ngày làm việc.", f"muc-tieu?tab=ngay&viec={w['phieu_id']}", 'Trả lời', 'Giao việc', khoa=f"vuong:{w['id']}:{nay}")
