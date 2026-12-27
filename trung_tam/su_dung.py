"""Nhân viên dùng gì, lịch sử truy cập. Trình duyệt (loi/web/js/theo-doi.js) gửi gộp mỗi phút: tên màn, số lần mở, số giây thực dùng, số lần lưu.
KHÔNG nhận nội dung đang gõ, tham số đường dẫn, tên hay số điện thoại khách. Người gửi lấy từ phiên đăng nhập, không tin phía gửi.
Tệp riêng du-lieu/trung-tam/su-dung.db: hỏng hay đầy cũng không ảnh hưởng dữ liệu bán hàng. Một luồng ghi, yêu cầu của người dùng không phải chờ ghi đĩa.
Bảng dung (tổng theo giờ) và phien (lượt truy cập) giữ 365 ngày, bảng mo (từng màn đã mở) giữ 90 ngày. Nghỉ quá 30 phút hoặc đổi máy là lượt truy cập mới."""
import datetime as dt
import glob
import json
import os
import queue
import re
import sqlite3
import threading
import time

from . import du_an, nen, tai_khoan
from .nen import Loi, bay_gio, chuoi, hom_nay, lui_ngay, route, rows, so_nguyen
from .tai_khoan import QL

GIU_CHI_TIET, GIU_TONG = 90, 365  # ngày
NGHI = 30     # phút không dùng thì lần sau tính là lượt truy cập mới
DANG = 3      # phút: còn gửi trong khoảng này là đang dùng
LAU = 7       # ngày không dùng thì nhắc
SOM, MUON = 7, 21  # trước 7:00, từ 21:00 là ngoài giờ
MOI_GIO = 400      # lượt gửi mỗi người mỗi giờ; một thẻ trình duyệt gửi khoảng 60 lượt
GIAY_GOI = 300     # một lượt gửi không tính quá 5 phút dùng
DUYET = ('Chrome', 'Edge', 'Safari', 'Firefox', 'Cốc Cốc', 'Zalo', 'Facebook')

SCHEMA = """
CREATE TABLE IF NOT EXISTS dung(
  ngay TEXT NOT NULL, gio INTEGER NOT NULL, tk_id INTEGER NOT NULL, ma TEXT NOT NULL, man TEXT NOT NULL,
  lan INTEGER NOT NULL, giay INTEGER NOT NULL, viec INTEGER NOT NULL, PRIMARY KEY(ngay, gio, tk_id, ma, man)) WITHOUT ROWID;
-- cac_ma: các dự án đã mở trong lượt này, dạng ' tt an-cung '
CREATE TABLE IF NOT EXISTS phien(
  id INTEGER PRIMARY KEY, tk_id INTEGER NOT NULL, dau TEXT NOT NULL, cuoi TEXT NOT NULL, ip TEXT NOT NULL, may TEXT NOT NULL, dt INTEGER NOT NULL,
  giay INTEGER NOT NULL DEFAULT 0, lan INTEGER NOT NULL DEFAULT 0, viec INTEGER NOT NULL DEFAULT 0, cac_ma TEXT NOT NULL DEFAULT ' ');
CREATE INDEX IF NOT EXISTS ph_tk ON phien(tk_id, cuoi);
CREATE INDEX IF NOT EXISTS ph_dau ON phien(dau);
CREATE TABLE IF NOT EXISTS mo(
  id INTEGER PRIMARY KEY, luc TEXT NOT NULL, tk_id INTEGER NOT NULL, phien INTEGER NOT NULL, ma TEXT NOT NULL, man TEXT NOT NULL,
  giay INTEGER NOT NULL, viec INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS mo_ph ON mo(phien, id);
CREATE INDEX IF NOT EXISTS mo_luc ON mo(luc);
"""
_cho = queue.Queue(2000)
_dem, _dem_khoa = {}, threading.Lock()


def _tep():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'su-dung.db')


def mo():
    c = sqlite3.connect(_tep(), timeout=5, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL')
    c.execute('PRAGMA synchronous=OFF')
    c.executescript(SCHEMA)
    return c


# ---------- Ghi ----------
def ghi(c, tk_id, ip, may, la_dt, ma, cac, luc):
    """cac = [(màn, lượt mở, giây, số lần lưu)] theo đúng thứ tự đã mở. Tổng, lượt truy cập và chi tiết cùng ghi hoặc cùng bỏ."""
    giay, lan, viec = (sum(x[i] for x in cac) for i in (2, 1, 3))
    c.execute('BEGIN IMMEDIATE')
    try:
        p = c.execute('SELECT id,cac_ma FROM phien WHERE tk_id=? AND may=? AND dt=? AND cuoi>=? AND dau<=? ORDER BY cuoi DESC LIMIT 1',
                      (tk_id, may, la_dt, lui_ngay(NGHI / 1440, luc), luc)).fetchone()
        t = dt.datetime.fromisoformat(luc) - dt.timedelta(seconds=giay)
        if p:
            i, them = p['id'], '' if f' {ma} ' in p['cac_ma'] else ma + ' '
            c.execute('UPDATE phien SET cuoi=MAX(cuoi,?), giay=giay+?, lan=lan+?, viec=viec+?, cac_ma=cac_ma||? WHERE id=?', (luc, giay, lan, viec, them, i))
        else:
            i = c.execute('INSERT INTO phien(tk_id,dau,cuoi,ip,may,dt,giay,lan,viec,cac_ma) VALUES(?,?,?,?,?,?,?,?,?,?)',
                          (tk_id, t.isoformat(timespec='seconds'), luc, ip, may, la_dt, giay, lan, viec, f' {ma} ')).lastrowid
        for man, n, g, v in cac:
            c.execute('INSERT INTO dung VALUES(?,?,?,?,?,?,?,?) ON CONFLICT DO UPDATE SET lan=lan+excluded.lan, giay=giay+excluded.giay, viec=viec+excluded.viec',
                      (luc[:10], int(luc[11:13]), tk_id, ma, man, n, g, v))
            cu = c.execute('SELECT id,ma,man FROM mo WHERE phien=? ORDER BY id DESC LIMIT 1', (i,)).fetchone()
            if cu and (cu['ma'], cu['man']) == (ma, man):  # vẫn ở màn đó thì cộng tiếp, không thêm dòng mỗi phút
                c.execute('UPDATE mo SET giay=giay+?, viec=viec+? WHERE id=?', (g, v, cu['id']))
            else:
                c.execute('INSERT INTO mo(luc,tk_id,phien,ma,man,giay,viec) VALUES(?,?,?,?,?,?,?)', (t.isoformat(timespec='seconds'), tk_id, i, ma, man, g, v))
            t += dt.timedelta(seconds=g)
        c.execute('COMMIT')
    except BaseException:
        c.execute('ROLLBACK')
        raise


def don(c):
    c.execute('DELETE FROM mo WHERE luc<?', (lui_ngay(GIU_CHI_TIET),))
    c.execute('DELETE FROM phien WHERE cuoi<?', (lui_ngay(GIU_TONG),))
    c.execute('DELETE FROM dung WHERE ngay<?', (lui_ngay(GIU_TONG)[:10],))


def _vong():
    c, ngay = None, ''
    while True:
        try:
            c = c or mo()
            if ngay != hom_nay():
                ngay = hom_nay()
                don(c)
            try:
                ghi(c, *_cho.get(timeout=60))
            except queue.Empty:
                pass
        except Exception:  # noqa: BLE001 - tệp thống kê hỏng thì nghỉ rồi thử lại, không kéo theo phần mềm
            try:
                c and c.close()
            except sqlite3.Error:
                pass
            c = None
            time.sleep(5)


def chay():
    try:
        mo().close()  # tạo tệp trước, để hai luồng không cùng tạo một lúc
    except (sqlite3.Error, OSError):
        pass  # tệp thống kê hỏng thì luồng ghi tự thử lại
    threading.Thread(target=_vong, daemon=True, name='su-dung').start()


@route('POST', '/tt/api/dung')
def nhan(x):
    gio = int(time.time() // 3600)
    with _dem_khoa:
        if len(_dem) > 2000 or any(k[1] != gio for k in list(_dem)[:1]):
            _dem.clear()
        k = (x.user['id'], gio)
        _dem[k] = _dem.get(k, 0) + 1
        if _dem[k] > MOI_GIO:
            return {'ok': True}
    ma, ds = x.body.get('ma'), x.body.get('ds')
    if not isinstance(ma, str) or not re.fullmatch(r'tt|[a-z][a-z0-9-]{1,30}', ma) or not isinstance(ds, list) or len(x.raw) > 4000:
        raise Loi('Dữ liệu gửi lên chưa đúng')
    if ma != 'tt' and not tai_khoan.vao_du_an(x.user, ma):
        raise Loi('Bạn chưa được cấp vào dự án này', 403)
    cac, con = [], GIAY_GOI
    for r in ds[:20]:
        if not isinstance(r, list) or len(r) != 4 or not isinstance(r[0], str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,30}', r[0]) or any(type(n) is not int or n < 0 for n in r[1:]):
            raise Loi('Dữ liệu gửi lên chưa đúng')
        g = min(r[2], con)
        con -= g
        if r[1] or g or r[3]:
            cac.append((r[0], min(r[1], 60), g, min(r[3], 200)))
    if cac:
        may = x.body.get('may') if x.body.get('may') in DUYET else 'Trình duyệt khác'
        try:
            _cho.put_nowait((x.user['id'], x.ip, may, int(x.di_dong or x.body.get('dt') is True), ma, cac, bay_gio()))
        except queue.Full:
            pass
    return {'ok': True}


# ---------- Tên màn ----------
_ten = (0, {})


def _quet(thu_muc):
    """{mã màn: tên} đọc từ chính tệp màn, nên thêm màn mới thì ở đây tự có tên."""
    kq = {}
    for t in sorted(glob.glob(os.path.join(glob.escape(thu_muc), '*.js'))):
        with open(t, encoding='utf-8-sig', errors='replace') as f:
            chu = f.read()
        rieng = re.search(r"\bMAN = '([\w-]+)'", chu)
        for m in re.finditer(r"(?<!/\* )\bApp\.page\(\s*(?:'([\w-]+)'|MAN)\s*,.{0,300}?\bten: '([^'\n]+)'", chu, re.S):
            ma = m[1] or (rieng and rieng[1])
            if ma:
                kq[ma] = m[2]
    return kq


def ten_man():
    """{mã dự án hoặc 'tt': {mã màn: tên}}, chỉ gồm màn dự án đó có. Nhớ 10 phút."""
    global _ten
    if _ten[0] > time.monotonic():
        return _ten[1]
    chung = _quet(os.path.join(nen.LOI, 'web', 'js'))
    kq = {'tt': {'ban-do': chung.get('ban-do', 'Bản đồ giao hàng'), **_quet(os.path.join(nen.GOC, 'trung_tam', 'web', 'js')), 'cham-cong': 'Chấm công, ca làm'}}
    for d in du_an.danh_sach():
        try:
            with open(os.path.join(nen.DU_AN, d['ma'], 'du_an.json'), encoding='utf-8-sig') as f:
                khai = json.load(f)
        except (OSError, ValueError):
            khai = {}
        ds = {**chung, **_quet(os.path.join(nen.DU_AN, d['ma'], 'web', 'js'))}
        bo = set(khai.get('tat_man') or ()) | (set() if khai.get('ket_noi') else {'ket-noi', 'pos-kho', 'pos-hoan', 'dong-bo', 'pos-doi-chieu'})
        kq[d['ma']] = {k: v for k, v in ds.items() if k not in bo}
    _ten = (time.monotonic() + 600, kq)
    return kq


def _goi_ten(ma, man):
    t = ten_man()
    return t.get(ma, {}).get(man) or next((v[man] for v in t.values() if man in v), man)


# ---------- Đọc ----------
def _loc(x):
    """(từ, đến, mã dự án, [id tài khoản khớp ô tìm] hoặc None). Bỏ trống ngày là hôm nay."""
    nay = hom_nay()
    try:
        tu, den = (dt.date.fromisoformat(x.q.get(k) or nay) for k in ('tu', 'den'))
    except ValueError:
        raise Loi('Ngày chưa đúng') from None
    if tu > den or (den - tu).days > 366:
        raise Loi('Khoảng ngày chưa đúng')
    ma, q = x.q.get('ma') or '', chuoi(x.q.get('q'), 60)
    if ma and not re.fullmatch(r'tt|[a-z][a-z0-9-]{1,30}', ma):
        raise Loi('Không rõ dự án')
    ids = None
    if q:
        thap = q.casefold()  # LIKE của SQLite không hiểu chữ hoa có dấu
        ids = [r['id'] for r in x.db.execute('SELECT id,ten,ten_dang_nhap FROM tai_khoan') if thap in r['ten'].casefold() or thap in r['ten_dang_nhap'].casefold()]
    return tu.isoformat(), den.isoformat(), ma, ids


def _trong(ids):
    return 'tk_id IN (%s)' % ','.join(str(int(i)) for i in ids or (0,))


def _du_an(x):
    return [{'ma': 'tt', 'ten': 'Trung tâm'}, *rows(x.db.execute('SELECT ma,ten FROM du_an ORDER BY thu_tu,id'))]


def _ten_da(x):
    return {d['ma']: d['ten'] for d in _du_an(x)}


def _vao_cuoi(x):
    return {r[0]: r[1] for r in x.db.execute("SELECT tai_khoan_id,MAX(luc) FROM nhat_ky WHERE viec='Đăng nhập' GROUP BY 1")}


def _tong(x, c):
    tu, den, ma, ids = _loc(x)
    dk, a = 'ngay>=? AND ngay<=?', [tu, den]
    if ma:
        dk, a = dk + ' AND ma=?', [*a, ma]
    if ids is not None:
        dk += ' AND ' + _trong(ids)
    tk = rows(x.db.execute('SELECT id,ten,anh,gioi,vai_he_thong vai FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten'))
    if ids is not None:
        tk = [t for t in tk if t['id'] in ids]
    so = {r['tk_id']: r for r in c.execute(f'SELECT tk_id,SUM(giay) giay,SUM(lan) lan,SUM(viec) viec FROM dung WHERE {dk} GROUP BY 1', a)}
    tung = {}
    for r in c.execute(f'SELECT tk_id,ma,man,SUM(giay) giay,SUM(lan) lan FROM dung WHERE {dk} GROUP BY 1,2,3 ORDER BY 4 DESC,5 DESC', a):
        tung.setdefault(r['tk_id'], []).append(r)
    cuoi, vao, da = {r[0]: r[1] for r in c.execute('SELECT tk_id,MAX(cuoi) FROM phien GROUP BY 1')}, _vao_cuoi(x), _ten_da(x)
    nguoi, moc_lau = [], lui_ngay(LAU)
    for t in tk:
        s, hay = so.get(t['id']), {}
        for r in tung.get(t['id'], ()):
            k = _goi_ten(r['ma'], r['man'])
            hay[k] = hay.get(k, 0) + r['giay']
        c_ = max(cuoi.get(t['id'], ''), vao.get(t['id'], ''))
        nguoi.append({**t, 'vai': nen.VAI.get(t['vai'], ''), 'giay': s['giay'] if s else 0, 'lan': s['lan'] if s else 0, 'viec': s['viec'] if s else 0,
                      'hay': [k for k, _ in sorted(hay.items(), key=lambda v: -v[1])[:3]], 'cuoi': c_, 'lau': c_ < moc_lau,
                      'nghi': (dt.date.fromisoformat(hom_nay()) - dt.date.fromisoformat(c_[:10])).days if c_ else None})
    nguoi.sort(key=lambda n: (-n['giay'], -n['lan'], not n['cuoi'], n['ten']))
    man = {}
    for r in c.execute(f'SELECT ma,man,tk_id,SUM(giay) giay,SUM(lan) lan FROM dung WHERE {dk} GROUP BY 1,2,3', a):
        m = man.setdefault(_goi_ten(r['ma'], r['man']), {'giay': 0, 'lan': 0, 'ai': set(), 'noi': set()})
        m['giay'] += r['giay']
        m['lan'] += r['lan']
        m['ai'].add(r['tk_id'])
        m['noi'].add(da.get(r['ma'], r['ma']))
    ds_man = sorted(({'ten': k, 'giay': m['giay'], 'lan': m['lan'], 'nguoi': len(m['ai']), 'noi': sorted(m['noi'])} for k, m in man.items()), key=lambda m: (-m['giay'], -m['lan']))
    chua = {}
    for m, ds in ten_man().items():
        if (not ma or m == ma) and m in da:
            for t in ds.values():
                if t not in man:
                    chua.setdefault(t, []).append(da[m])
    luoi = [[0] * 24 for _ in range(7)]
    for r in c.execute(f"SELECT (CAST(strftime('%w',ngay) AS INTEGER)+6)%7 thu,gio,SUM(giay) giay FROM dung WHERE {dk} GROUP BY 1,2", a):
        luoi[r['thu']][r['gio']] = r['giay']
    return {'nguoi': nguoi, 'man': ds_man, 'chua': [{'ten': k, 'noi': v} for k, v in chua.items()], 'luoi': luoi,
            'so': {'giay': sum(r['giay'] for r in so.values()), 'lan': sum(r['lan'] for r in so.values()), 'viec': sum(r['viec'] for r in so.values()),
                   'nguoi': sum(1 for n in nguoi if n['lan'] or n['giay']), 'tk': len(nguoi)}}


def _voi(ham):
    c = mo()
    try:
        return ham(c)
    finally:
        c.close()


@route('GET', '/tt/api/dung/tong', vai=QL)
def tong(x):
    def lam(c):
        ten = {r['id']: dict(r) for r in x.db.execute('SELECT id,ten,anh,gioi FROM tai_khoan')}
        dang = {}
        for r in c.execute('SELECT p.tk_id,p.dau,p.dt,m.ma,m.man FROM phien p LEFT JOIN mo m ON m.id=(SELECT MAX(id) FROM mo WHERE phien=p.id) WHERE p.cuoi>=? ORDER BY p.cuoi DESC', (lui_ngay(DANG / 1440),)):
            if r['tk_id'] in ten and r['tk_id'] not in dang:
                dang[r['tk_id']] = {**ten[r['tk_id']], 'tu': r['dau'], 'dt': r['dt'], 'man': _goi_ten(r['ma'], r['man']) if r['man'] else '', 'noi': da.get(r['ma'], '')}
        return {**_tong(x, c), 'dang': list(dang.values()), 'bat_dau': c.execute('SELECT MIN(ngay) FROM dung').fetchone()[0], 'du_an': _du_an(x)}
    da = _ten_da(x)
    return _voi(lam)


def _mang(ip, la_dt):
    """Phần đầu địa chỉ, để so nơi mới. Điện thoại đổi địa chỉ liên tục khi dùng 4G nên so rộng hơn."""
    if ':' in ip:
        return ':'.join(ip.split(':')[:2 if la_dt else 3]) + ':'
    return '.'.join(ip.split('.')[:2 if la_dt else 3]) + '.'


def _nhan_la(x, c, r):
    """Nhãn của một lượt truy cập: ngoài giờ, nơi 30 ngày trước đó chưa thấy. Người chưa có gì để so thì không gắn nơi mới."""
    gio, kq = int(r['dau'][11:13]), []
    if gio < SOM or gio >= MUON:
        kq.append('ngoai_gio')
    if r['ip']:
        tu, truoc = lui_ngay(30, r['dau']), lui_ngay(10 / 1440, r['dau'])  # lần đăng nhập mở ra chính lượt này không tính là đã thấy
        cu = {v[0] for v in c.execute('SELECT DISTINCT ip FROM phien WHERE tk_id=? AND dau<? AND cuoi>=?', (r['tk_id'], r['dau'], tu))}
        cu |= {v[0][7:] for v in x.db.execute("SELECT DISTINCT chi_tiet FROM nhat_ky WHERE tai_khoan_id=? AND viec='Đăng nhập' AND chi_tiet LIKE 'Từ máy %' AND luc>=? AND luc<?", (r['tk_id'], tu, truoc))}
        if cu and not any(i.startswith(_mang(r['ip'], r['dt'])) for i in cu):
            kq.append('noi_moi')
    return kq


def _truy_cap(x, c, moi, bo, mot=None):
    """(tổng, danh sách). Trước ngày bắt đầu đếm thì lấy từ những lần đăng nhập đã ghi trong Nhật ký. mot: chỉ một tài khoản."""
    tu, den, ma, ids = _loc(x)
    q, den = '' if mot else chuoi(x.q.get('q'), 60), (dt.date.fromisoformat(den) + dt.timedelta(days=1)).isoformat()
    dk, a = 'dau>=? AND dau<?', [tu, den]
    if ma:
        dk, a = dk + ' AND instr(cac_ma,?)', [*a, f' {ma} ']
    if q:
        dk, a = dk + f' AND ({_trong(ids)} OR instr(ip,?))', [*a, q]
    if mot:
        dk += f' AND {_trong([mot])}'
    n1 = c.execute(f'SELECT COUNT(*) FROM phien WHERE {dk}', a).fetchone()[0]
    ds = rows(c.execute(f'SELECT * FROM phien WHERE {dk} ORDER BY dau DESC,id DESC LIMIT ? OFFSET ?', (*a, moi, bo)))
    n2, dau = 0, c.execute('SELECT MIN(dau) FROM phien').fetchone()[0] or '9999'
    if not ma:
        dk, a = "viec='Đăng nhập' AND luc>=? AND luc<? AND luc<?", [tu, den, lui_ngay(10 / 1440, dau) if dau != '9999' else dau]
        if q:
            dk, a = dk + f" AND ({_trong(ids).replace('tk_id', 'tai_khoan_id')} OR instr(chi_tiet,?))", [*a, q]
        if mot:
            dk += f' AND tai_khoan_id={int(mot)}'
        n2 = x.db.execute(f'SELECT COUNT(*) FROM nhat_ky WHERE {dk}', a).fetchone()[0]
        if len(ds) < moi and n2:
            ds += [{'id': 0, 'tk_id': r['tai_khoan_id'], 'dau': r['luc'], 'cuoi': '', 'ip': (r['chi_tiet'] or '')[7:] if (r['chi_tiet'] or '').startswith('Từ máy ') else '', 'may': '', 'dt': 0, 'giay': None, 'lan': None, 'viec': None}
                   for r in x.db.execute(f'SELECT tai_khoan_id,luc,chi_tiet FROM nhat_ky WHERE {dk} ORDER BY luc DESC,id DESC LIMIT ? OFFSET ?', (*a, moi - len(ds), max(0, bo - n1)))]
    ten = {r['id']: dict(r) for r in x.db.execute('SELECT id,ten,anh,gioi FROM tai_khoan')}
    moc = lui_ngay(DANG / 1440)
    for r in ds:
        t = ten.get(r['tk_id']) or {}
        r.pop('cac_ma', None)
        r.update(ten=t.get('ten', 'Tài khoản đã xóa'), anh=t.get('anh', ''), gioi=t.get('gioi', ''), la=_nhan_la(x, c, r), dang=r['cuoi'] >= moc)
    return n1 + n2, ds


@route('GET', '/tt/api/dung/truy-cap', vai=QL)
def truy_cap(x):
    try:
        trang, moi = min(100_000, max(1, int(x.q.get('trang') or 1))), min(100, max(10, int(x.q.get('moi') or 10)))
    except ValueError:
        raise Loi('Số trang chưa đúng') from None

    def lam(c):
        n, ds = _truy_cap(x, c, moi, (trang - 1) * moi)
        return {'tong': n, 'ds': ds, 'du_an': _du_an(x), 'bat_dau': c.execute('SELECT MIN(ngay) FROM dung').fetchone()[0]}
    return _voi(lam)


@route('GET', '/tt/api/dung/nguoi', vai=QL)
def nguoi(x):
    i = so_nguyen(x.q.get('id'))
    u = nen.one(x.db.execute('SELECT id,ten,anh,gioi,vai_he_thong vai FROM tai_khoan WHERE id=?', (i,)))
    if not u:
        raise Loi('Không thấy tài khoản này', 404)
    tu, den, ma, _ = _loc(x)
    dk, a = 'tk_id=? AND ngay>=? AND ngay<=?', [i, tu, den]
    if ma:
        dk, a = dk + ' AND ma=?', [*a, ma]

    def lam(c):
        da, man, gio = _ten_da(x), {}, [0] * 24
        for r in c.execute(f'SELECT ma,man,SUM(giay) giay,SUM(lan) lan,SUM(viec) viec FROM dung WHERE {dk} GROUP BY 1,2', a):
            m = man.setdefault(_goi_ten(r['ma'], r['man']), {'giay': 0, 'lan': 0, 'viec': 0})
            for k in m:
                m[k] += r[k]
        for r in c.execute(f'SELECT gio,SUM(giay) giay FROM dung WHERE {dk} GROUP BY 1', a):
            gio[r['gio']] = r['giay']
        n, ds = _truy_cap(x, c, 20, 0, i)
        for p in ds:
            p['moc'] = [{'luc': m['luc'], 'ten': _goi_ten(m['ma'], m['man']), 'noi': da.get(m['ma'], m['ma']), 'giay': m['giay'], 'viec': m['viec']}
                        for m in c.execute('SELECT * FROM (SELECT * FROM mo WHERE phien=? ORDER BY id DESC LIMIT 60) ORDER BY id', (p['id'],))] if p['id'] else []
        return {'nguoi': {**u, 'vai': nen.VAI.get(u['vai'], '')}, 'man': sorted(({'ten': k, **m} for k, m in man.items()), key=lambda m: (-m['giay'], -m['lan'])), 'gio': gio, 'tong': n, 'luot': ds,
                'cuoi': max(c.execute('SELECT MAX(cuoi) FROM phien WHERE tk_id=?', (i,)).fetchone()[0] or '', _vao_cuoi(x).get(i, ''))}
    return _voi(lam)


# ---------- Excel ----------
def _phut(giay):
    return round((giay or 0) / 60, 1)


@route('GET', '/tt/api/dung/excel', vai=QL)
def excel(x):
    from .ns_nen import xlsx
    tu, den, _, _ = _loc(x)
    ky = tu if tu == den else f'{tu} đến {den}'
    if x.q.get('loai') == 'truy-cap':
        ds = _voi(lambda c: _truy_cap(x, c, 5000, 0)[1])
        NHAN = {'ngoai_gio': 'Ngoài giờ', 'noi_moi': 'Nơi mới'}
        return xlsx(f'Lịch sử truy cập {ky}', [['Lúc vào', 'Người', 'Dùng (phút)', 'Số màn đã mở', 'Số lần lưu', 'Thiết bị', 'Trình duyệt', 'Địa chỉ', 'Lưu ý']]
                    + [[r['dau'].replace('T', ' '), r['ten'], '' if r['giay'] is None else _phut(r['giay']), '' if r['lan'] is None else r['lan'], '' if r['viec'] is None else r['viec'],
                        ('Điện thoại' if r['dt'] else 'Máy tính') if r['id'] else '', r['may'], r['ip'], ', '.join(NHAN[k] for k in r['la'])] for r in ds], [20, 24, 13, 14, 12, 13, 16, 20, 22])
    d = _voi(lambda c: _tong(x, c))
    return xlsx(f'Nhân viên dùng CRM {ky}', [['Người', 'Vai trò', 'Dùng (phút)', 'Lượt mở', 'Số lần lưu', 'Hay dùng', 'Lần cuối']]
                + [[n['ten'], n['vai'], _phut(n['giay']), n['lan'], n['viec'], ', '.join(n['hay']), n['cuoi'].replace('T', ' ')] for n in d['nguoi']], [24, 20, 13, 12, 12, 48, 20])
