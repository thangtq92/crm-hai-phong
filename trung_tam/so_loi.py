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

from . import nen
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
    return c


def _ban():
    try:
        with open(os.path.join(nen.GOC, 'MA-BAN'), encoding='utf-8') as f:
            return f.read().strip()[:8]
    except OSError:
        return ''


BAN = _ban()


# ---------- Ghi ----------
def ghi(c, ma, d, tk_id=None):
    """Một lần xảy ra. Cùng dấu vân thì cộng vào lỗi đã có."""
    van = hashlib.sha256(f"{ma}|{d['nguon']}|{d['van']}".encode()).hexdigest()[:20]
    luc, lan, goi = str(d.get('luc') or bay_gio())[:19], min(max(int(d.get('lan') or 1), 1), 100_000), str((d.get('kem') or {}).get('goi') or '')
    c.execute('BEGIN IMMEDIATE')
    try:
        r = c.execute('SELECT * FROM su_co WHERE van=?', (van,)).fetchone()
        if not r:
            if c.execute('SELECT COUNT(*) FROM su_co').fetchone()[0] >= TOI_DA:
                c.execute('COMMIT')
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
        c.execute('COMMIT')
    except BaseException:
        c.execute('ROLLBACK')
        raise


def gom(c):
    """Lấy lỗi máy chủ của Trung tâm và từng dự án. Đổi tên tệp trước khi đọc để không giành với nơi đang ghi."""
    for e in os.scandir(nen.DU_LIEU):
        goc = os.path.join(e.path, su_co.TEN)
        if not e.is_dir() or not (os.path.exists(goc) or os.path.exists(goc + '.doc')):
            continue
        try:
            if not os.path.exists(goc + '.doc'):  # còn tệp của lượt trước bị ngắt giữa chừng thì đọc nốt đã
                os.replace(goc, goc + '.doc')
            with open(goc + '.doc', encoding='utf-8', errors='replace') as f:
                for dong in f:
                    try:
                        d = json.loads(dong)
                        ghi(c, e.name, {**{k: str(d.get(k) or '')[:400] for k in ('nguon', 'muc', 'loai', 'noi', 'loi', 'van', 'luc')}, 'lan': d.get('lan'), 'dau': [str(x)[:200] for x in d.get('dau') or []][:14]})
                    except (ValueError, TypeError, AttributeError):
                        continue
            os.remove(goc + '.doc')
        except OSError:
            continue


def don(c):
    moc = lui_ngay(GIU)
    c.execute('DELETE FROM su_co WHERE cuoi<?', (moc,))
    for b in ('su_co_ngay', 'su_co_nguoi'):
        c.execute(f'DELETE FROM {b} WHERE su_co_id NOT IN(SELECT id FROM su_co)')


def _vong():
    c, tiep, ngay = None, 0, ''
    while True:
        try:
            c = c or mo()
            try:
                viec = _cho.get(timeout=5)
                ghi(c, *viec)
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
    if not re.fullmatch(r'tt|[a-z][a-z0-9-]{1,30}', ma):
        raise Loi('Không rõ dự án')
    # Vết chỉ nhận dạng "tênHàm (tệp:dòng:cột)", không nhận chữ tự do
    dau = [m[0] for m in (re.match(r'[\w$.<>\[\] ]{0,80} ?\([\w./-]{0,80}(?::\d{1,7}){0,2}\)', str(v)) for v in dau[:10]) if m]
    loai, loi = re.sub(r'[^\w ]', '', chuoi(b.get('loai'), 40)) or 'Lỗi', che(b.get('loi'))
    if dang_mo_may(loai):
        return {'ok': True}
    man, duong = re.sub(r'[^a-z0-9-]', '', chuoi(b.get('man'), 40)), re.sub(r'\d+', '#', re.sub(r'[^\w/#.-]', '', chuoi(b.get('duong'), 80)))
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
            FROM su_co s WHERE {dk} ORDER BY s.tt='tai_phat' DESC, s.muc='loi' DESC, s.cuoi DESC LIMIT 500""", (hom_nay(), *a)):
        d = dict(r)
        kq.append({**{k: d[k] for k in ('id', 'ma', 'nguon', 'muc', 'loai', 'noi', 'loi', 'dau_tien', 'cuoi', 'lan', 'nay', 'nguoi', 'ban', 'tt', 'sua_ban', 'sua_luc', 'ghi')}, 'ten_tt': TT[d['tt']], 'dau': json.loads(d['dau']), 'kem': json.loads(d['kem'])})
    return kq


@route('GET', '/tt/api/so-loi', vai=('chu',))
def xem(x):
    tt = x.q.get('tt') or 'mo'
    if tt not in ('mo', 'da_sua', 'bo_qua'):
        raise Loi('Bộ lọc chưa đúng')
    c = mo()
    try:
        dem = {k: 0 for k in TT} | dict(c.execute('SELECT tt,COUNT(*) FROM su_co GROUP BY tt').fetchall())
        ten = {'trung-tam': 'Trung tâm', **dict(x.db.execute('SELECT ma,ten FROM du_an').fetchall())}
        return {'ds': [{**d, 'ten': ten.get(d['ma'], d['ma'])} for d in ds_loi(c, tt, chuoi(x.q.get('ma'), 31))], 'dem': {'mo': dem['moi'] + dem['tai_phat'], 'da_sua': dem['da_sua'], 'bo_qua': dem['bo_qua'], 'tai_phat': dem['tai_phat']},
                'nay': c.execute('SELECT COALESCE(SUM(lan),0) FROM su_co_ngay WHERE ngay=?', (hom_nay(),)).fetchone()[0], 'du_an': [{'ma': k, 'ten': v} for k, v in ten.items()], 'ban': BAN}
    finally:
        c.close()


def danh_dau(c, i, tt, ban='', ghi_chu=''):
    r = c.execute('SELECT kem FROM su_co WHERE id=?', (i,)).fetchone()
    if not r:
        raise Loi('Không thấy lỗi này', 404)
    c.execute('UPDATE su_co SET tt=?, sua_luc=?, sua_ban=?, sua_goi=?, ghi=? WHERE id=?', (tt, bay_gio() if tt == 'da_sua' else '', ban[:20], json.loads(r['kem']).get('goi', '') if tt == 'da_sua' else '', ghi_chu[:500], i))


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