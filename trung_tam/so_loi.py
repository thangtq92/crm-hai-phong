"""Sổ lỗi: gom lỗi của mọi dự án và của trình duyệt vào một chỗ, gộp lỗi trùng, theo dõi tới lúc sửa xong.

Dữ liệu nằm ở tệp riêng du-lieu/trung-tam/so-loi.db, không chung với khách, đơn, nhân sự: hỏng hay xóa cũng không ảnh hưởng phần mềm.
Người dùng không phải chờ: lỗi trình duyệt chỉ được xếp hàng, một luồng riêng ghi sau.
Lệnh cho người sửa (chạy trên máy chủ): python -m trung_tam.so_loi xuat | sua <số> <bản> [ghi chú] | bo-qua <số> [ghi chú] | mo-lai <số>"""
import hashlib
import importlib.util
import json
import logging
import os
import queue
import re
import sqlite3
import sys
import threading
import time

from . import du_an, nen, tep
from .nen import Loi, bay_gio, chuoi, hom_nay, lui_ngay, route, so_nguyen

_s = importlib.util.spec_from_file_location('su_co_chung', os.path.join(nen.LOI, 'su_co.py'))
su_co = importlib.util.module_from_spec(_s)
_s.loader.exec_module(su_co)
che = su_co.che

GIU, TOI_DA, MOI_GIO = 90, 3000, 40  # ngày giữ; số lỗi khác nhau; số lần báo mỗi người mỗi giờ
MO_MAY = 90  # giây sau khi phần mềm mở lại: dự án còn đang khởi động, mất nối là bình thường. Vẫn mất nối sau đó thì trình duyệt báo lại
TT = {'moi': 'Mới', 'tai_phat': 'Tái phát', 'da_sua': 'Đã sửa', 'bo_qua': 'Bỏ qua'}
SCHEMA = """
CREATE TABLE IF NOT EXISTS su_co(
  id INTEGER PRIMARY KEY, van TEXT NOT NULL UNIQUE, ma TEXT NOT NULL, nguon TEXT NOT NULL, muc TEXT NOT NULL, loai TEXT NOT NULL, noi TEXT NOT NULL, loi TEXT NOT NULL,
  dau TEXT NOT NULL, kem TEXT NOT NULL DEFAULT '{}', dau_tien TEXT NOT NULL, cuoi TEXT NOT NULL, lan INTEGER NOT NULL DEFAULT 0, ban TEXT NOT NULL DEFAULT '',
  tt TEXT NOT NULL DEFAULT 'moi', sua_luc TEXT NOT NULL DEFAULT '', sua_ban TEXT NOT NULL DEFAULT '', sua_goi TEXT NOT NULL DEFAULT '', ghi TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS sc_cuoi ON su_co(cuoi);
CREATE TABLE IF NOT EXISTS su_co_ngay(su_co_id INTEGER NOT NULL, ngay TEXT NOT NULL, lan INTEGER NOT NULL, PRIMARY KEY(su_co_id, ngay)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS su_co_nguoi(su_co_id INTEGER NOT NULL, tk_id INTEGER NOT NULL, PRIMARY KEY(su_co_id, tk_id)) WITHOUT ROWID;
-- tệp lỗi của từng nơi đã vào sổ: dau = số hiệu, giờ sửa, cỡ của tệp
CREATE TABLE IF NOT EXISTS da_doc(ma TEXT PRIMARY KEY, dau TEXT NOT NULL) WITHOUT ROWID;
"""
_cho = queue.Queue(maxsize=500)
_dem = {}
_dem_khoa = threading.Lock()
_mo_luc = 0.0


def _tep():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'so-loi.db')


def mo():
    c = sqlite3.connect(_tep(), timeout=5, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL')
    c.execute('PRAGMA synchronous=OFF')
    c.executescript(SCHEMA)
    if 'cho' not in {r['name'] for r in c.execute('PRAGMA table_info(su_co)')}:  # sổ tạo từ bản trước
        try:
            c.execute("ALTER TABLE su_co ADD COLUMN cho TEXT NOT NULL DEFAULT ''")
        except sqlite3.OperationalError:  # luồng khác vừa thêm
            pass
    return c


def _ban():
    try:
        with open(os.path.join(nen.GOC, 'MA-BAN'), encoding='utf-8') as f:
            return f.read().strip()[:8]
    except OSError:
        return ''


BAN = _ban()


# ---------- Ghi ----------
def _mot_lan_ghi(c, lam):
    """lam() trong một lần ghi: xong cả hoặc không gì cả."""
    c.execute('BEGIN IMMEDIATE')
    try:
        lam()
        c.execute('COMMIT')
    except BaseException:
        c.execute('ROLLBACK')
        raise


def ghi(c, ma, d, tk_id=None):
    """Một lần xảy ra. Cùng dấu vân thì cộng vào lỗi đã có."""
    _mot_lan_ghi(c, lambda: _them(c, ma, d, tk_id))


def _them(c, ma, d, tk_id=None):
    """Gọi trong một lần ghi đang mở. Sổ đủ TOI_DA lỗi khác nhau thì lỗi mới không vào được: màn Sổ lỗi, Sức khỏe nói rõ (day)."""
    van = hashlib.sha256(f"{ma}|{d['nguon']}|{d['van']}".encode()).hexdigest()[:20]
    luc, lan, goi = str(d.get('luc') or bay_gio())[:19], min(max(int(d.get('lan') or 1), 1), 100_000), str((d.get('kem') or {}).get('goi') or '')
    r = c.execute('SELECT * FROM su_co WHERE van=?', (van,)).fetchone()
    if not r:
        if c.execute('SELECT COUNT(*) FROM su_co').fetchone()[0] >= TOI_DA:
            return
        i = c.execute('INSERT INTO su_co(van,ma,nguon,muc,loai,noi,loi,dau,kem,dau_tien,cuoi,lan,ban) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                      (van, ma, d['nguon'], d['muc'], d['loai'], d['noi'], d['loi'], json.dumps(d['dau'], ensure_ascii=False), json.dumps(d.get('kem') or {}, ensure_ascii=False), luc, luc, lan, BAN)).lastrowid
    else:
        i, tt = r['id'], r['tt']
        # Đã sửa mà gặp lại thì là tái phát. Trừ trang mở từ trước bản sửa: trình duyệt đó vẫn đang chạy mã cũ
        if tt == 'da_sua' and luc > r['sua_luc'] and not (goi and goi == r['sua_goi']):
            tt = 'tai_phat'
        c.execute('UPDATE su_co SET lan=lan+?, cuoi=MAX(cuoi,?), tt=?, noi=?, loi=?, dau=?, kem=?, ban=? WHERE id=?',
                  (lan, luc, tt, d['noi'], d['loi'], json.dumps(d['dau'], ensure_ascii=False), json.dumps(d.get('kem') or {}, ensure_ascii=False), BAN, i))
    c.execute('INSERT INTO su_co_ngay VALUES(?,?,?) ON CONFLICT DO UPDATE SET lan=lan+excluded.lan', (i, luc[:10], lan))
    if tk_id:
        c.execute('INSERT OR IGNORE INTO su_co_nguoi VALUES(?,?)', (i, tk_id))


def day(c):
    """Sổ đã đủ TOI_DA lỗi khác nhau: lỗi mới không ghi vào được nữa."""
    return c.execute('SELECT COUNT(*) FROM su_co').fetchone()[0] >= TOI_DA


def gom(c):
    """Lấy lỗi máy chủ của Trung tâm và từng dự án. Đổi tên tệp trước khi đọc để không giành với nơi đang ghi."""
    for e in os.scandir(nen.DU_LIEU):
        goc = os.path.join(e.path, su_co.TEN)
        if not e.is_dir() or not (os.path.exists(goc) or os.path.exists(goc + '.doc')):
            continue
        try:
            if not os.path.exists(goc + '.doc'):  # còn tệp của lượt trước bị ngắt giữa chừng thì đọc nốt đã
                os.replace(goc, goc + '.doc')
            dau, ds = _dau_tep(goc + '.doc'), []
            if c.execute('SELECT 1 FROM da_doc WHERE ma=? AND dau=?', (e.name, dau)).fetchone() is None:
                with open(goc + '.doc', encoding='utf-8', errors='replace') as f:
                    for dong in f:
                        try:
                            d = json.loads(dong)
                            ds.append({**{k: _chu(d.get(k))[:400] for k in ('nguon', 'muc', 'loai', 'noi', 'loi', 'van', 'luc')}, 'lan': max(int(d.get('lan') or 1), 1), 'dau': [_chu(x)[:200] for x in d.get('dau') or []][:14]})
                        except (ValueError, TypeError, AttributeError, OverflowError):
                            continue
                _mot_lan_ghi(c, lambda ds=ds, ma=e.name, dau=dau: _ca_tep(c, ma, dau, ds))
            os.remove(goc + '.doc')
        except OSError:
            continue


def _chu(v):
    """Chữ ghi được vào sổ. Nửa ký tự hỏng trong một dòng không được chặn cả tệp."""
    return str(v or '').encode('utf-8', 'replace').decode()


def _dau_tep(t):
    s = os.stat(t)
    return f'{s.st_ino}:{s.st_mtime_ns}:{s.st_size}'


def _ca_tep(c, ma, dau, ds):
    """Ghi cả tệp cùng lúc với dấu đã đọc: kho bận thì không dòng nào vào, xóa tệp chưa kịp thì lượt sau không cộng lại."""
    for d in ds:
        _them(c, ma, d)
    c.execute('INSERT OR REPLACE INTO da_doc VALUES(?,?)', (ma, dau))


def don(c):
    moc = lui_ngay(GIU)
    c.execute('DELETE FROM su_co WHERE cuoi<?', (moc,))
    for b in ('su_co_ngay', 'su_co_nguoi'):
        c.execute(f'DELETE FROM {b} WHERE su_co_id NOT IN(SELECT id FROM su_co)')


def _ten_goc(ma, dau):
    """Vết trong gói '(0123456789abcdef.js:120:7)' thành tệp gốc '(ns-luong.js:35:7)'. Hỏi không được thì giữ nguyên."""
    dau = [re.sub(r'(trao-doi-goi\.js):(\d+)', lambda m: '%s:%d' % (tep.noi_goc(m[1], int(m[2])) or (m[1], int(m[2]))), v) for v in dau]  # gói Chat do Trung tâm gửi cho mọi dự án
    ds = {m[1] for v in dau for m in re.finditer(r'\(((?:vao-)?[0-9a-f]{16}\.js:\d+)', v)}
    if not ds:
        return dau
    if ma == 'trung-tam':
        doi = {x: '%s:%d' % kq for x in ds if (kq := tep.noi_goc(x.split(':')[0], int(x.split(':')[1])))}
    else:
        try:
            doi = du_an.goi(ma, 'GET', '/noi-bo/noi-goc?d=' + ','.join(sorted(ds)), cho=3)
        except Loi:
            return dau
    return [re.sub(r'\(((?:vao-)?[0-9a-f]{16}\.js:\d+)', lambda m: '(' + doi.get(m[1], m[1]), v) for v in dau]


def _vong():
    c, tiep, ngay = None, 0, ''
    while True:
        try:
            c = c or mo()
            try:
                ma, d, ai = _cho.get(timeout=5)
                ghi(c, ma, d | {'dau': _ten_goc(ma, d['dau'])}, ai)
            except queue.Empty:
                pass
            if time.time() >= tiep:
                tiep = time.time() + 20
                gom(c)
                if ngay != hom_nay():
                    ngay = hom_nay()
                    don(c)
        except Exception:  # noqa: BLE001 - sổ hỏng thì nghỉ rồi thử lại, không kéo theo phần mềm
            try:
                c and c.close()
            except sqlite3.Error:
                pass
            c = None
            time.sleep(60)


def dang_mo_may(loai):
    return loai == 'Mất nối dự án' and time.monotonic() - _mo_luc < MO_MAY


def chay():
    global _mo_luc
    _mo_luc = time.monotonic()
    su_co.gan(os.path.dirname(nen.DB_PATH))
    threading.Thread(target=_vong, daemon=True, name='so-loi').start()


# ---------- API ----------
def cac_ma():
    """Mã dự án có thật, kể cả dự án đang tắt, và Trung tâm."""
    return {'trung-tam', *(r[0] for r in nen.db().execute('SELECT ma FROM du_an'))}


@route('POST', '/tt/api/su-co')
def nhan(x):
    """Trình duyệt tự báo. Mọi chữ đều che lại lần nữa ở đây, vì không tin phía gửi."""
    gio = int(time.time() // 3600)
    with _dem_khoa:
        if len(_dem) > 2000 or any(k[1] != gio for k in list(_dem)[:1]):
            _dem.clear()
        k = (x.user['id'], gio)
        _dem[k] = _dem.get(k, 0) + 1
        if _dem[k] > MOI_GIO:
            return {'ok': True}
    b = x.body
    ma, dau = chuoi(b.get('ma'), 31), b.get('dau') if isinstance(b.get('dau'), list) else []
    if ma != 'tt' and (ma == 'trung-tam' or ma not in cac_ma()):
        raise Loi('Không rõ dự án')
    # Vết chỉ nhận dạng "tênHàm (tệp:dòng:cột)", không nhận chữ tự do
    dau = [m[0] for m in (re.match(r'[\w$.<>\[\] ]{0,80} ?\([\w./-]{0,80}(?::\d{1,7}){0,2}\)', str(v)) for v in dau[:10]) if m]
    loai, loi = re.sub(r'[^\w ]', '', chuoi(b.get('loai'), 40)) or 'Lỗi', che(b.get('loi'))
    if dang_mo_may(loai):
        return {'ok': True}
    man, duong = re.sub(r'[^a-z0-9-]', '', chuoi(b.get('man'), 40)), re.sub(r'\d+', '#', re.sub(r'[^\w/#.-]', '', chuoi(b.get('duong'), 80)))
    if '/hoi-tham' in duong:  # sổ này nhớ ai gặp lỗi: gửi phiếu hỏi thăm bị rớt mạng mà ghi vào là lộ người trả lời
        return {'ok': True}
    ham = re.sub(r' ?\(.*', '', dau[0]) if dau else ''
    try:
        lan = min(max(int(b.get('lan') or 1), 1), 1000)
        _cho.put_nowait(('trung-tam' if ma == 'tt' else ma, dict(nguon='trinh-duyet', muc='cham' if loai == 'Chậm' else 'loi', loai=loai, noi=' '.join(filter(None, (f'Màn {man}' if man else '', duong))), loi=loi, dau=dau, lan=lan, luc=bay_gio(),
                                                                 van='|'.join((loai, loi[:120], ham, duong or man)), kem=dict(goi=re.sub(r'\W', '', chuoi(b.get('goi'), 40)), may=re.sub(r'[^\w /.]', '', chuoi(b.get('may'), 40)))), x.user['id']))
    except (queue.Full, ValueError, TypeError):
        pass
    return {'ok': True}


def ds_loi(c, tt='mo', ma='', tu=''):
    dk, a = {'mo': "s.tt IN('moi','tai_phat')", 'da_sua': "s.tt='da_sua'", 'bo_qua': "s.tt='bo_qua'"}.get(tt, '1'), []
    if ma:
        dk, a = dk + ' AND s.ma=?', [*a, ma]
    if tu:
        dk, a = dk + ' AND s.cuoi>=?', [*a, tu]
    kq = []
    for r in c.execute(f"""SELECT s.*, (SELECT COUNT(*) FROM su_co_nguoi n WHERE n.su_co_id=s.id) nguoi, (SELECT COALESCE(SUM(lan),0) FROM su_co_ngay n WHERE n.su_co_id=s.id AND n.ngay=?) nay
            FROM su_co s WHERE {dk} ORDER BY s.tt='tai_phat' DESC, s.cho<>'' DESC, s.muc='loi' DESC, s.cuoi DESC LIMIT 500""", (hom_nay(), *a)):
        d = dict(r)
        kq.append({**{k: d[k] for k in ('id', 'ma', 'nguon', 'muc', 'loai', 'noi', 'loi', 'dau_tien', 'cuoi', 'lan', 'nay', 'nguoi', 'ban', 'tt', 'sua_ban', 'sua_luc', 'ghi', 'cho')}, 'ten_tt': 'Chờ sửa mã' if d['cho'] and d['tt'] in ('moi', 'tai_phat') else TT[d['tt']], 'dau': json.loads(d['dau']), 'kem': json.loads(d['kem'])})
    return kq


def _hinh(c, tt, ma):
    """Số lần gặp lỗi 14 ngày gần nhất (theo dự án đang lọc) và số lỗi của từng dự án ở mục đang xem."""
    tu, dk = lui_ngay(13)[:10], {'mo': "tt IN('moi','tai_phat')", 'da_sua': "tt='da_sua'", 'bo_qua': "tt='bo_qua'"}[tt]
    lan = dict(c.execute(f"SELECT n.ngay,SUM(n.lan) FROM su_co_ngay n JOIN su_co s ON s.id=n.su_co_id WHERE n.ngay>=?{' AND s.ma=?' if ma else ''} GROUP BY n.ngay", (tu, *([ma] if ma else []))).fetchall())
    return {'theo_ngay': [{'ngay': i, 'lan': lan.get(i, 0)} for i in (lui_ngay(k)[:10] for k in range(13, -1, -1))], 'theo_da': dict(c.execute(f'SELECT ma,COUNT(*) FROM su_co WHERE {dk} GROUP BY ma').fetchall())}


@route('GET', '/tt/api/so-loi', vai=('chu',))
def xem(x):
    from . import su_dung  # chỉ màn này cần tên màn; lệnh chạy trên máy chủ khỏi nạp theo
    tt = x.q.get('tt') or 'mo'
    if tt not in ('mo', 'da_sua', 'bo_qua'):
        raise Loi('Bộ lọc chưa đúng')
    c = mo()
    try:
        ma = chuoi(x.q.get('ma'), 31)
        dem = {k: 0 for k in TT} | dict(c.execute("SELECT tt,COUNT(*) FROM su_co WHERE ?='' OR ma=? GROUP BY tt", (ma, ma)).fetchall())
        phan_mem = c.execute("SELECT COUNT(*) FROM su_co WHERE tt IN('moi','tai_phat') AND muc='loi' AND (?='' OR ma=?)", (ma, ma)).fetchone()[0]
        ten = {'trung-tam': 'Trung tâm', **dict(x.db.execute('SELECT ma,ten FROM du_an').fetchall())}
        # Người xem đọc tên màn, tên dự án thay cho mã. Mã nằm trong đường dẫn thì để nguyên
        ma_da = re.compile(r'(?<![\w/.-])(' + '|'.join(map(re.escape, ten)) + r')(?![\w/-])')

        def chu(d):
            noi = re.sub(r'^Màn ([a-z0-9-]+)', lambda m: 'Màn ' + su_dung._goi_ten('tt' if d['ma'] == 'trung-tam' else d['ma'], m[1]), d['noi'])
            return {'noi': noi, 'loi': d['loi']} if d['muc'] != 'canh-bao' else {k: ma_da.sub(lambda m: ten[m[1]], v) for k, v in (('noi', noi), ('loi', d['loi']))}

        return {'ds': [{**d, 'ten': ten.get(d['ma']) or 'Dự án đã gỡ', **chu(d)} for d in ds_loi(c, tt, ma)], 'dem': {'mo': dem['moi'] + dem['tai_phat'], 'da_sua': dem['da_sua'], 'bo_qua': dem['bo_qua'], 'tai_phat': dem['tai_phat'], 'phan_mem': phan_mem},
                'nay': c.execute('SELECT COALESCE(SUM(lan),0) FROM su_co_ngay WHERE ngay=?', (hom_nay(),)).fetchone()[0], 'du_an': [{'ma': k, 'ten': v} for k, v in ten.items()], 'ban': BAN, 'hinh': _hinh(c, tt, ma), 'day': TOI_DA if day(c) else 0}
    finally:
        c.close()


def danh_dau(c, i, tt, ban='', ghi_chu='', giu_goi=True):
    """giu_goi: người bấm Đã sửa thì trang còn mở bằng gói cũ gặp lại chưa tính là tái phát. Máy tự đóng thì gặp lại là tái phát."""
    r = c.execute('SELECT kem FROM su_co WHERE id=?', (i,)).fetchone()
    if not r:
        raise Loi('Không thấy lỗi này', 404)
    c.execute("UPDATE su_co SET tt=?, sua_luc=?, sua_ban=?, sua_goi=?, ghi=?, cho='' WHERE id=?", (tt, bay_gio() if tt == 'da_sua' else '', ban[:20], json.loads(r['kem']).get('goi', '') if tt == 'da_sua' and giu_goi else '', ghi_chu[:500], i))


@route('POST', '/tt/api/so-loi/danh-dau', vai=('chu',))
def dat(x):
    tt = x.body.get('tt')
    if tt not in ('moi', 'da_sua', 'bo_qua'):
        raise Loi('Trạng thái chưa đúng')
    c = mo()
    try:
        danh_dau(c, so_nguyen(x.body.get('id')), tt, chuoi(x.body.get('ban'), 20), chuoi(x.body.get('ghi'), 500))
    finally:
        c.close()


# ---------- Tự sửa ----------
MANG = {'TimeoutError', 'NetworkError', 'Chậm', 'Mất nối dự án', 'Không tải được tệp'}
_MANG = re.compile(r'Failed to fetch|Load failed|NetworkError|network connection|timed out', re.I)
_THIEU = re.compile(r"(?:Can't find variable: |^)([A-Za-z_$][\w$]*)(?: is not defined)?$")
VUA, NHIEU = 300, 5  # giây: vừa gặp thì chờ thêm; chậm từ ngần này lần thì không còn là chuyện mạng


def _co_trong_ma(ma, ten):
    """Mã đang chạy có khai báo tên này ở ngoài cùng không."""
    mau = re.compile(rf'^(?:const|let|var|function|class) (?:.*, )?{re.escape(ten)}\b', re.M)
    for goc in (os.path.join(nen.LOI, 'web', 'js'), os.path.join(nen.GOC, 'trung_tam', 'web', 'js'), os.path.join(nen.DU_AN, ma, 'web', 'js')):
        for e in os.scandir(goc) if os.path.isdir(goc) else ():
            if e.name.endswith('.js'):
                with open(e.path, encoding='utf-8') as f:
                    if mau.search(f.read()):
                        return True
    return False


def _khoe(ma):
    """Câu lý do nếu dự án đang trả lời chậm hoặc không trả lời, '' là khỏe."""
    if ma == 'trung-tam':
        return ''  # đang trả lời chính yêu cầu này
    for _ in range(3):
        bd = time.monotonic()
        try:
            du_an.goi(ma, 'GET', '/noi-bo/song', cho=3)
        except Loi as e:
            return e.msg
        if time.monotonic() - bd > 1:
            return 'Dự án đang trả lời chậm'
    return ''


def _xet(s, khoe):
    """(xong | doi | cho, lý do). Chỉ nói xong khi vừa kiểm được; không chắc thì chuyển cho người sửa mã."""
    gio = f"{s['cuoi'][11:16]} {s['cuoi'][8:10]}/{s['cuoi'][5:7]}"
    if s['muc'] == 'canh-bao':
        try:
            r = du_an.goi(s['ma'], 'POST', '/noi-bo/tu-sua', {'noi': s['noi'], 'cuoi': s['cuoi']}, cho=5) if s['ma'] != 'trung-tam' else {}
        except Loi as e:
            if e.code in (503, 504):
                return 'doi', e.msg
            r = {}
        if r.get('kq') in ('xong', 'doi'):
            return r['kq'], chuoi(r.get('ly'), 300)
        return 'cho', 'Cảnh báo này cần xem lại trong mã'
    if s['tt'] == 'tai_phat':
        return 'cho', 'Đã sửa một lần mà gặp lại nên phải tìm nguyên nhân trong mã'
    if s['nguon'] == 'trinh-duyet' and (s['loai'] in MANG or (s['loai'] == 'TypeError' and _MANG.search(s['loi']))):
        if s['lan'] >= NHIEU:
            return 'cho', f"Gặp {s['lan']} lần, không còn là mạng chập chờn"
        if s['cuoi'] > time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time() - VUA)):
            return 'doi', 'Vừa gặp trong 5 phút qua, chưa kết luận được. Lát nữa bấm lại'
        if s['ma'] not in khoe:
            khoe[s['ma']] = _khoe(s['ma'])
        return ('doi', khoe[s['ma']]) if khoe[s['ma']] else ('xong', f'Mạng hoặc máy chủ chậm nhất thời. Vừa thử lại, máy chủ trả lời tốt, không gặp lại từ {gio}')
    m = s['loai'] == 'ReferenceError' and _THIEU.search(s['loi'])
    if m and BAN and s['ban'] != BAN and _co_trong_ma(s['ma'], m[1]):
        return 'xong', 'Trang mở từ trước lúc cập nhật nên còn giữ phần cũ. Bản đang chạy có đủ, trang cũ sẽ tự tải lại'
    return 'cho', 'Lỗi trong mã, máy chủ không tự viết lại được. Đã xếp lên đầu danh sách chờ sửa'


@route('POST', '/tt/api/so-loi/tu-sua', vai=('chu',))
def tu_sua(x):
    """Một lỗi (id), hoặc mọi lỗi chưa sửa đang xem (lọc theo ma). Không sửa mã, chỉ thử lại và kiểm."""
    i, ma, kq, khoe = x.body.get('id'), chuoi(x.body.get('ma'), 31), [], {}
    i = so_nguyen(i) if i is not None else None
    c = mo()
    try:
        for s in [s for s in ds_loi(c, 'mo', ma) if i is None or s['id'] == i][:100]:
            kieu, ly = _xet(s, khoe)
            if kieu == 'xong':
                danh_dau(c, s['id'], 'da_sua', '', f'Tự sửa: {ly}')
            elif kieu == 'cho':
                c.execute("UPDATE su_co SET cho=CASE cho WHEN '' THEN ? ELSE cho END, ghi=? WHERE id=?", (bay_gio(), ly, s['id']))
            kq.append(dict(id=s['id'], kq=kieu, ly=ly))
        if i is not None and not kq:
            raise Loi('Lỗi này không còn ở mục chưa sửa', 404)
    finally:
        c.close()
    return {'ds': kq}


def lenh(a):
    c = mo()
    try:
        if a[:1] == ['xuat']:
            gom(c)
            print(json.dumps({'ban': BAN, 'luc': bay_gio(), 'ds': ds_loi(c)}, ensure_ascii=False))
        elif len(a) > 1 and a[0] in ('sua', 'bo-qua', 'mo-lai'):
            danh_dau(c, so_nguyen(a[1]), {'sua': 'da_sua', 'bo-qua': 'bo_qua', 'mo-lai': 'moi'}[a[0]], a[2] if a[0] == 'sua' and len(a) > 2 else '', ' '.join(a[3 if a[0] == 'sua' else 2:]))
            print('Đã ghi')
        else:
            print(__doc__)
            return 2
    except Loi as e:
        print(e.msg)
        return 1
    finally:
        c.close()
    return 0


if __name__ == '__main__':
    logging.disable()
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(lenh(sys.argv[1:]))