"""Sức khỏe hệ thống: đo tốc độ từng màn, sức máy chủ, dấu hiệu bị dò phá, sao lưu; gom thành danh sách việc nên làm.

Đo ngay trong lúc phục vụ nhưng chỉ cộng vào bộ nhớ, một luồng riêng ghi ra tệp du-lieu/trung-tam/suc-khoe.db mỗi phút.
Tệp này tách khỏi khách, đơn, nhân sự: hỏng hay xóa cũng không ảnh hưởng phần mềm. Không ghi tham số trên đường dẫn, tên hay số khách."""
import ctypes
import datetime as dt
import glob
import ipaddress
import json
import logging
import os
import re
import socket
import sqlite3
import ssl
import sys
import threading
import time
from array import array
from concurrent.futures import ThreadPoolExecutor
from functools import reduce
from operator import add

from . import an_ninh, bat_thuong, cho_mo, du_an, giam_sat, goi_thue, ket_noi_api, kho_sao, nen, noi, phan_luong, ra_ma, so_loi, so_that, soi_tien_trinh, tep, thong_bao
from .nen import Loi, bay_gio, lui_ngay, route, tu_gio
from .noi import nen_tep

GIU = 90  # ngày
MOC = (25, 50, 100, 200, 400, 800, 1500, 3000, 6000)  # ms, ranh giới các ô đếm; ô cuối là lâu hơn nữa
CHAM, RAT_CHAM = 800, 2000  # ms: 95 trong 100 lượt phải nhanh hơn mốc này
TOI_DA = 600  # số đường dẫn khác nhau giữ trong bộ nhớ giữa hai lần ghi
NHIP = 60
SO_CHU, BO_KHONG = 2, 45  # số Chủ hệ thống nên có; ngày không vào thì coi là bỏ không
# Python hết được vá lỗi bảo mật vào cuối tháng này
PYTHON_HET = {(3, 10): '2026-10', (3, 11): '2027-10', (3, 12): '2028-10', (3, 13): '2029-10', (3, 14): '2030-10'}
SCHEMA = """
CREATE TABLE IF NOT EXISTS duong(gio TEXT NOT NULL, ma TEXT NOT NULL, duong TEXT NOT NULL, lan INTEGER NOT NULL, tong REAL NOT NULL, lau REAL NOT NULL, hong INTEGER NOT NULL, o TEXT NOT NULL,
  PRIMARY KEY(gio, ma, duong)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS may(luc TEXT PRIMARY KEY, cpu REAL, ram REAL, dia REAL, trao REAL, them TEXT NOT NULL DEFAULT '{}') WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS kiem(ten TEXT PRIMARY KEY, luc TEXT NOT NULL, kq TEXT NOT NULL) WITHOUT ROWID;
"""
_khoa = threading.Lock()
_duong = {}
_truoc = None  # lần đọc CPU trước


# ---------- Đo ----------
def do(method, duong, code, ms, ip, co_nguoi, byte=0, ly_do=''):
    """Gọi sau mỗi yêu cầu. Chỉ cộng số, không đụng tệp. duong: đường dẫn sạch, None nếu lạ. co_nguoi: id tài khoản đang đăng nhập. ly_do: vì sao bị chặn ở cửa (cua_vao)."""
    if duong == '/healthz':
        return  # máy tự mở thử mỗi phút, không phải người dùng
    giam_sat.dem(code, byte)
    gio = time.strftime('%Y-%m-%dT%H')
    ma, _, sau = (duong or '')[1:].partition('/')
    cua_da = ma in du_an._khai
    loai = an_ninh.loai(duong, code, co_nguoi, cua_da, ly_do)
    with _khoa:
        if loai or ly_do:
            an_ninh.cong(gio, method, duong, ip, co_nguoi, loai, ly_do)
        if loai == 'do_duong' or code in (400, 401, 403, 404, 413, 429):
            return  # bị từ chối ngay ở cửa thì nhanh, tính vào chỉ làm đẹp số đo
        if cua_da:
            ten = '/' + sau
            ten = 'Tệp giao diện, ảnh' if not ten.startswith('/api/') and ten != '/' else ten
        else:
            ma, ten = 'trung-tam', '/api/doi-tac' + duong[7:] if duong.startswith('/dt/api/') else duong[3:] if duong.startswith('/tt/api/') else 'Tệp giao diện, ảnh' if duong.startswith(('/tt/', '/dt/')) else '/'
        k = (gio, ma, method + ' ' + re.sub(r'\d+', '#', ten)[:80])
        r = _duong.get(k)
        if r is None:
            if len(_duong) >= TOI_DA:
                return
            r = _duong[k] = [0, 0.0, 0.0, 0, [0] * (len(MOC) + 1)]
        r[0] += 1
        r[1] += ms
        r[2] = max(r[2], ms)
        r[3] += code >= 500
        r[4][next((i for i, m in enumerate(MOC) if ms <= m), len(MOC))] += 1


def _tep():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'suc-khoe.db')


def mo():
    c = sqlite3.connect(_tep(), timeout=5, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL')
    c.execute('PRAGMA synchronous=OFF')
    c.executescript(SCHEMA + cho_mo.SCHEMA + an_ninh.SCHEMA + bat_thuong.SCHEMA + giam_sat.SCHEMA + so_that.SCHEMA)
    return c


def _cong_o(a, b):
    return [x + y for x, y in zip(a, b)]


def ghi(c):
    with _khoa:
        d, a = dict(_duong), an_ninh.lay_ra()
        _duong.clear()
    c.execute('BEGIN IMMEDIATE')
    try:
        for k, r in d.items():
            cu = c.execute('SELECT * FROM duong WHERE gio=? AND ma=? AND duong=?', k).fetchone()
            if cu:
                r = [r[0] + cu['lan'], r[1] + cu['tong'], max(r[2], cu['lau']), r[3] + cu['hong'], _cong_o(r[4], json.loads(cu['o']))]
            c.execute('INSERT OR REPLACE INTO duong VALUES(?,?,?,?,?,?,?,?)', (*k, r[0], round(r[1], 1), round(r[2], 1), r[3], json.dumps(r[4])))
        an_ninh.ghi(c, *a)
        bat_thuong.ghi(c)
        giam_sat.ghi(c)
        cho_mo.ghi(c)
        c.execute('COMMIT')
    except BaseException:
        c.execute('ROLLBACK')
        raise


def gop_ngay(c, giu=9):
    """Số đo tốc độ theo giờ chỉ cần cho màn 24 giờ và Cải tiến mỗi ngày. Cũ hơn `giu` ngày thì cộng cả ngày thành một dòng, ghi ở giờ 00: số lượt, thời gian, ô đếm giữ đủ."""
    han = lui_ngay(giu)[:10]
    ngay = [r[0] for r in c.execute("SELECT DISTINCT substr(gio,1,10) FROM duong WHERE gio<? AND substr(gio,12)<>'00'", (han,))]
    for n in ngay:
        gop = {}
        for r in c.execute('SELECT * FROM duong WHERE gio>=? AND gio<?', (n, n + 'U')):  # 'T' đứng trước 'U': đúng một ngày
            v = gop.setdefault((r['ma'], r['duong']), [0, 0.0, 0.0, 0, [0] * (len(MOC) + 1)])
            v[:] = [v[0] + r['lan'], v[1] + r['tong'], max(v[2], r['lau']), v[3] + r['hong'], _cong_o(v[4], json.loads(r['o']))]
        c.execute('BEGIN IMMEDIATE')
        try:
            c.execute('DELETE FROM duong WHERE gio>=? AND gio<?', (n, n + 'U'))
            c.executemany('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', [(n + 'T00', *k, v[0], round(v[1], 1), v[2], v[3], json.dumps(v[4])) for k, v in gop.items()])
            c.execute('COMMIT')
        except BaseException:
            c.execute('ROLLBACK')
            raise
    return len(ngay)


def phan_vi(o, p, lau=None):
    """Mốc ms mà p phần trăm số lượt nhanh hơn. Suy trong từng ô đếm nên là số gần đúng."""
    tong = sum(o)
    if not tong:
        return None
    can, dem = tong * p / 100, 0
    for i, n in enumerate(o):
        if n and dem + n >= can:
            a, b = MOC[i - 1] if i else 0, MOC[i] if i < len(MOC) else max(lau or 0, MOC[-1])
            return round(min(a + (b - a) * (can - dem) / n, lau or b))
        dem += n


# ---------- Sức máy ----------
class _Nho(ctypes.Structure):
    _fields_ = [('dai', ctypes.c_ulong), ('tai', ctypes.c_ulong), *[(x, ctypes.c_ulonglong) for x in ('tong', 'con', 'tt', 'tc', 'at', 'ac', 'x')]]


def _cpu():
    if os.name == 'nt':
        a = [ctypes.c_ulonglong() for _ in range(3)]
        ctypes.windll.kernel32.GetSystemTimes(*[ctypes.byref(x) for x in a])
        return a[0].value, a[1].value + a[2].value
    with open('/proc/stat') as f:
        v = [int(x) for x in f.readline().split()[1:9]]
    return v[3] + v[4], sum(v)


def _rss(pid):
    try:
        with open(f'/proc/{pid}/status') as f:
            return round(int(re.search(r'VmRSS:\s+(\d+)', f.read())[1]) / 1024)
    except (OSError, TypeError):
        return None


def do_may():
    """Phần trăm đang dùng: CPU (từ lần đo trước), RAM, ổ đĩa, bộ nhớ tạm trên ổ. Kèm RAM từng dự án (MB)."""
    global _truoc
    nay, cpu = _cpu(), None
    if _truoc and nay[1] > _truoc[1]:
        cpu = round(100 * (1 - (nay[0] - _truoc[0]) / (nay[1] - _truoc[1])), 1)
    _truoc = nay
    trao = None
    if os.name == 'nt':
        m = _Nho(dai=ctypes.sizeof(_Nho))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        ram, tong = 100 - m.con * 100 / m.tong, m.tong / 2**20
    else:
        with open('/proc/meminfo') as f:
            i = {a[0]: int(a[1].split()[0]) for a in (d.split(':') for d in f)}
        ram, tong = 100 - i['MemAvailable'] * 100 / i['MemTotal'], i['MemTotal'] / 1024
        trao = round(100 - i['SwapFree'] * 100 / i['SwapTotal'], 1) if i.get('SwapTotal') else 0
    import shutil
    o = shutil.disk_usage(nen.DU_LIEU)
    pid = {m.ma: m.p.pid for m in list(du_an._may.values()) if m.p and m.p.poll() is None} | {'trung-tam': os.getpid()}
    return dict(cpu=cpu, ram=round(ram, 1), dia=round(100 - o.free * 100 / o.total, 1), trao=trao, them=dict(
        ram_tong=round(tong), dia_con=round(o.free / 2**30, 1), dia_tong=round(o.total / 2**30, 1), inode=giam_sat.inode(), nhan=os.cpu_count(),
        rieng={k: _rss(p) for k, p in pid.items()}, tep={k: soi_tien_trinh.tep_mo(p) for k, p in pid.items()}, vung={k: soi_tien_trinh.vung(p) for k, p in pid.items()}))


# ---------- Kiểm nặng: mỗi ngày một lần, lúc vắng ----------
def _mo_doc(tep, ban_sao=False):
    return sqlite3.connect('file:' + tep.replace('\\', '/').replace('?', '%3f').replace('#', '%23') + ('?immutable=1' if ban_sao else '?mode=ro'), uri=True, timeout=5)


def _doc_thu(tep, ban_sao):
    try:
        with nen_tep.mo(tep, os.path.dirname(tep)) as goc:
            c = _mo_doc(goc, ban_sao)
            try:
                return str(c.execute('PRAGMA quick_check(1)').fetchone()[0])[:80]
            finally:
                c.close()
    except (sqlite3.Error, *nen_tep.HONG) as x:
        return str(x)[:80] or type(x).__name__


def kiem_du_lieu():
    """Mở thử bản sao lưu mới nhất và dữ liệu đang chạy của từng nơi: đọc được, không hỏng. Đọc hai tệp một lúc, tệp to trước."""
    kq, viec = {}, []
    for e in sorted(os.scandir(nen.DU_LIEU), key=lambda e: e.name):
        chinh = os.path.join(e.path, 'crm.db')
        if not e.is_dir() or not os.path.isfile(chinh):
            continue
        sao = (nen_tep.ds_ban(os.path.join(e.path, 'sao-luu')) or [''])[-1]
        o = kq[e.name] = {'chinh': '', 'sao': '', 'sao_luc': '', 'mb': round(os.path.getsize(chinh) / 2**20, 1)}
        for k, t in (('chinh', chinh), ('sao', sao)):
            if t:
                viec.append((os.path.getsize(t), o, k, t))
        if sao:
            o['sao_luc'] = dt.datetime.fromtimestamp(os.path.getmtime(sao)).isoformat(timespec='seconds')

    def lam(v):
        v[1][v[2]] = _doc_thu(v[3], v[2] == 'sao')
    with ThreadPoolExecutor(2) as p:
        list(p.map(lam, sorted(viec, key=lambda v: -v[0])))
    return kq


def kiem_https(ten):
    """Ngày hết hạn chứng chỉ, hỏi thẳng máy chủ web trên chính máy này."""
    try:
        with socket.create_connection(('127.0.0.1', 443), 5) as s, ssl.create_default_context().wrap_socket(s, server_hostname=ten) as t:
            return {'ten': ten, 'het': dt.datetime.fromtimestamp(ssl.cert_time_to_seconds(t.getpeercert()['notAfter'])).date().isoformat()}
    except (OSError, ValueError, KeyError) as e:
        return {'ten': ten, 'loi': str(e)[:120]}


luu_kiem, doc_kiem = giam_sat.luu, giam_sat.doc


_dang_ma = threading.Lock()


def do_ma():
    """Chất lượng mã. Mã không đổi thì giữ kết quả cũ trong suc-khoe.db; đổi mới đọc lại, ở tiến trình con. Chỉ mục thì soi trên dữ liệu, vài chục ms."""
    if not _dang_ma.acquire(blocking=False):
        return
    c = None
    try:
        goc = [nen.LOI, os.path.dirname(os.path.abspath(__file__)), nen.DU_AN]
        c, dau = mo(), ra_ma.dau(goc)
        kq = doc_kiem(c, 'ma')[1]
        if kq.get('dau') != dau:
            kq = ra_ma.chay_rieng(goc, du_an.tat_theo)
            if not kq or not kq['tep']:
                return
        kq['phep']['chi_muc'] = ra_ma.chi_muc(nen.DU_LIEU, _mo_doc, kq['tim'])
        luu_kiem(c, 'ma', kq | {'dau': dau})
    except (OSError, sqlite3.Error):
        logging.info('Chưa đọc được mã để đo chất lượng', exc_info=True)
    finally:
        c and c.close()
        _dang_ma.release()


def _do_ma_nen():
    """Đọc mã mất ít phút: vòng đo đứng chờ thì giám sát tưởng web đã dừng, còn người bấm Kiểm lại thì phải chờ."""
    threading.Thread(target=do_ma, daemon=True, name='doc-ma').start()


def _vong():
    global _truoc
    c, lan, _truoc = None, 0, _cpu()
    while True:
        try:
            c = c or mo()
            ghi(c)
            m = do_may()
            if lan:  # lần đầu chỉ lấy mốc CPU, một phút sau mới có số
                c.execute('INSERT OR REPLACE INTO may VALUES(?,?,?,?,?,?)', (bay_gio()[:16], m['cpu'], m['ram'], m['dia'], m['trao'], json.dumps(m['them'])))
            try:
                giam_sat.phut(c, m, lan)
                bat_thuong.bao(c)
            except Exception:  # noqa: BLE001 - cảnh báo hỏng thì số đo vẫn phải ghi tiếp
                logging.warning('Vòng giám sát bị lỗi', exc_info=True)
            luc_h, h = doc_kiem(c, 'https')
            if h.get('ten') and (not luc_h or luc_h < lui_ngay(.25)):
                luu_kiem(c, 'https', kiem_https(h['ten']))
            luc = doc_kiem(c, 'du_lieu')[0]
            if lan and (not luc or luc < lui_ngay(1.5) or luc[:10] < nen.hom_nay() and 2 <= dt.datetime.now().hour < 6):
                luu_kiem(c, 'du_lieu', kiem_du_lieu())
                luu_kiem(c, 'dung_luong', giam_sat.dung_luong())
                from . import ct_db  # tệp đó cần cau_truc_da, cau_truc_da cần tệp này
                ct_db.do_het()
                giam_sat.don(c)
                so_that.do(c)  # trước khi xóa, gộp số cũ
                for b, cot in (('duong', 'gio'), ('an_ninh', 'gio'), ('tu_choi', 'gio'), ('luu_luong', 'gio'), ('cho_mo', 'gio'), ('may', 'luc'), ('xem_nhieu', 'ngay')):
                    c.execute(f'DELETE FROM {b} WHERE {cot}<?', (lui_ngay(GIU)[:13],))
                gop_ngay(c)
                for t in glob.glob(os.path.join(os.path.dirname(nen.DB_PATH), '*.db')):  # tệp của Trung tâm; dự án tự làm tệp của mình
                    noi.don_may.thu_nho(t)
            if lan % 60 == 5 and not goi_thue.LA_KHACH and (m['ram'] or 0) < 80 and (1 <= dt.datetime.now().hour < 5 or not doc_kiem(c, 'ma')[0]):
                _do_ma_nen()  # đọc cả bộ mã tốn gần 200 MB trong nửa phút: để đêm. Muốn có ngay thì bấm Kiểm lại
            if lan == 1:
                try:
                    nho_san(c)
                except Exception:  # noqa: BLE001 - chỉ để mở màn nhanh hơn: hỏng thì màn tự cộng lúc mở. Không được giữ lan ở 1, vì cảnh báo, dọn dữ liệu, đo mã đều chạy theo lan
                    logging.warning('Chưa cộng sẵn được số các ngày đã qua', exc_info=True)
            lan += 1
            nen.nghi(NHIP)  # trả kết nối dữ liệu trong lúc ngủ
        except Exception:  # noqa: BLE001 - phần đo hỏng thì nghỉ rồi thử lại, không kéo theo phần mềm
            logging.warning('Đo sức khỏe hệ thống bị lỗi', exc_info=True)
            try:
                c and c.close()
            except sqlite3.Error:
                pass
            c = None
            nen.nghi(300)


def chay():
    threading.Thread(target=_vong, daemon=True, name='suc-khoe').start()


# ---------- Soi rủi ro ----------
def _mo_rong():
    """Tệp dữ liệu mà tài khoản khác trên máy chủ đọc được. Windows không dùng kiểu quyền này."""
    if os.name == 'nt':
        return []
    ds = [nen.DU_LIEU, *glob.glob(os.path.join(nen.DU_LIEU, '*')), *glob.glob(os.path.join(nen.DU_LIEU, '*', '*'))]
    if os.stat(nen.DU_LIEU).st_mode & 0o077 == 0:
        return []  # thư mục ngoài cùng đã đóng thì bên trong không ai vào được
    return [os.path.relpath(t, nen.DU_LIEU) for t in ds if os.stat(t).st_mode & 0o077]


def _sao_cua(ma, r):
    """(câu báo nếu tệp dữ liệu hay bản sao bị hỏng, số giờ từ bản sao mới nhất hoặc None)"""
    ds = nen_tep.ds_ban(os.path.join(nen.DU_LIEU, ma, 'sao-luu'))
    sao = os.path.getmtime(ds[-1]) if ds else 0
    hong = 'Dữ liệu đang chạy bị hỏng' if r['chinh'] and r['chinh'] != 'ok' else 'Bản sao lưu mới nhất không mở được' if r['sao'] and r['sao'] != 'ok' else ''
    return hong, (time.time() - sao) / 3600 if sao else None


def tk_mo():
    return nen.rows(nen.db().execute('SELECT id,ten,vai_he_thong,vao_luc,tao FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten'))


def tk_bo(tk):
    return [t for t in tk if (t['vao_luc'] or t['tao'] or '9') < lui_ngay(BO_KHONG)]


def soi(x, c, toc, may):
    """Danh sách mục đã kiểm: (nhóm, mức, tên, chi tiết, nên làm, màn mở). mức: nguy, canh, tot."""
    kq = []

    def them(nhom, muc, ten, ct, lam='', man=''):
        kq.append(dict(nhom=nhom, muc=muc, ten=ten, ct=ct, lam=lam if muc != 'tot' else '', man=man if muc != 'tot' else ''))

    # Vận hành
    ds = du_an.danh_sach()
    ten = {'trung-tam': 'Trung tâm', **{d['ma']: d['ten'] for d in ds}}
    tat = [d['ten'] for d in ds if d['bat'] and d['trang_thai'] != 'chay']
    them('van_hanh', 'nguy' if tat else 'tot', 'Dự án đang chạy', f"{', '.join(tat)} đang không chạy" if tat else f"{sum(d['trang_thai'] == 'chay' for d in ds)} dự án đều chạy", 'Mở mục Dự án, bấm Mở lại. Vẫn hỏng thì xem Sổ lỗi.', 'du-an')
    doi = [f'{ten.get(m.ma, m.ma)} {m.doi - 1} lần' for m in list(du_an._may.values()) if m.doi > 2]
    them('van_hanh', 'canh' if doi else 'tot', 'Dự án tự dừng rồi mở lại', ', '.join(doi) if doi else 'Không có từ lần khởi động gần nhất', 'Xem Sổ lỗi quanh giờ dừng, thường do thiếu RAM hoặc lỗi mã.', 'so-loi')
    muc, ct = thong_bao.tinh_trang()
    them('van_hanh', muc, 'Vòng thông báo', ct, 'Nhờ kỹ thuật xem nhật ký máy chủ. Vòng đã dừng thì mở lại máy chủ.')
    s = so_loi.mo()
    try:
        mo_, tai = s.execute("SELECT COUNT(*),COALESCE(SUM(tt='tai_phat'),0) FROM su_co WHERE tt IN('moi','tai_phat') AND muc='loi'").fetchone()
        day = so_loi.day(s)
    finally:
        s.close()
    them('van_hanh', 'nguy' if tai else 'canh' if mo_ else 'tot', 'Lỗi phần mềm chưa sửa', f'{mo_} lỗi' + (f', {tai} lỗi đã sửa mà gặp lại' if tai else '') if mo_ else 'Không có', 'Mở Sổ lỗi, sửa lỗi nhiều người gặp trước.', 'so-loi')
    if day:
        them('van_hanh', 'canh', 'Sổ lỗi đã đầy', f'Đủ {so_loi.TOI_DA} lỗi khác nhau, lỗi mới không ghi vào được', 'Mở Sổ lỗi, xử lý các lỗi đang có. Lỗi quá 90 ngày không gặp lại thì tự bỏ.', 'so-loi')
    for muc, ten_, ct, lam in ket_noi_api.muc_kiem():
        them('van_hanh', muc, ten_, ct, lam)

    # Tốc độ
    for ma, r in toc['theo_ma'].items():
        if r['lan'] < 20:
            continue
        p = r['p95']
        them('toc_do', 'nguy' if p > RAT_CHAM else 'canh' if p > CHAM else 'tot', f'Tốc độ {ten.get(ma, ma)}', f'95 trong 100 lượt mở nhanh hơn {p / 1000:.2f} giây'.replace('.', ','), 'Mở nhóm Tốc độ, xem bảng Chỗ chậm nhất, tối ưu dòng tốn nhiều thời gian nhất.')
    hong = toc['hong'] * 100 / toc['lan'] if toc['lan'] else 0
    them('toc_do', 'nguy' if hong > 1 else 'canh' if toc['hong'] or toc['hong_tep'] else 'tot', 'Lượt mở bị hỏng',
         '24 giờ qua ' + (f"có {toc['hong']} trong {toc['lan']} lượt" if toc['hong'] else 'không có') + (f". Thêm {toc['hong_tep']} lượt tải tệp giao diện, ảnh bị hỏng" if toc['hong_tep'] else '') + cho_mo.cau(c, tu_gio(1)), 'Mở Sổ lỗi để biết hỏng ở đâu.', 'so-loi')

    # Máy chủ
    if may:
        for k, t, lam in (('cpu', 'CPU', 'Xem giờ cao điểm và chỗ chậm nhất. Thường xuyên cao thì nâng thêm nhân.'), ('ram', 'RAM', 'Thêm RAM cho máy chủ, hoặc tắt trang thử khi không dùng.'),
                                      ('dia', 'Ổ đĩa', 'Dọn bản sao lưu cũ hoặc tăng ổ. Đầy ổ là không lưu được đơn.')):
            v = [m[k] for m in may[-1 if k == 'dia' else -60:] if m[k] is not None]  # CPU, RAM lên xuống nên lấy một giờ gần nhất
            if v:
                tb = sum(v) / len(v)
                them('may_chu', giam_sat.muc(k, tb), t, f"{'Đang dùng' if k == 'dia' else 'Trung bình một giờ qua'} {tb:.0f}%" + (f", còn {may[-1]['them']['dia_con']:g} GB".replace('.', ',') if k == 'dia' else ''), lam)
        n = may[-1]['them'].get('inode')
        if n is not None:
            them('may_chu', giam_sat.muc('inode', n), 'Số tệp trên ổ', f'Đã dùng {n:.0f}%', 'Dọn tệp tạm, bản sao lưu cũ.')
    for muc, ten_, ct, lam in soi_tien_trinh.muc_kiem(may and may[-1], ten):
        them('may_chu', muc, ten_, ct, lam)
    sai = giam_sat._ma_sai
    them('bao_mat', 'nguy' if sai else 'tot', 'Mã phần mềm', f'{len(sai)} tệp bị sửa không qua cập nhật' if sai else 'Không tệp nào bị sửa ngoài lần cập nhật', 'Gọi kỹ thuật ngay, có thể máy chủ bị xâm nhập.')
    khoa = giam_sat.soi_khoa()
    them('bao_mat', 'nguy' if khoa else 'tot', 'Tệp giữ khóa kết nối', '. '.join(f'{noi}, {tep}: {vi}' for noi, tep, vi in khoa[:3]) if khoa else 'Đọc được, chỉ CRM xem được', 'Mở Kết nối và khóa, bấm Thử từng khóa. Khóa nào hỏng thì dán lại.', 'khoa-ket-noi')
    het = PYTHON_HET.get(sys.version_info[:2])
    thang = nen.hom_nay()[:7]
    them('may_chu', 'canh' if het and het <= thang else 'tot', 'Bản Python', f"{sys.version.split()[0]}" + (f', được vá lỗi tới {het[5:]}/{het[:4]}' if het else ''), 'Nâng Python lên bản mới hơn.')

    # Dữ liệu
    luc, dl = doc_kiem(c, 'du_lieu')
    cho_kiem = not luc
    for ma, r in dl.items():
        t = ten.get(ma, ma)
        hong, gio = _sao_cua(ma, r)
        if hong:
            them('du_lieu', 'nguy', f'Dữ liệu {t}', hong, 'Dừng nhập liệu, gọi kỹ thuật chép lại bản sao lưu tốt gần nhất.')
            continue
        them('du_lieu', 'nguy' if gio is None else giam_sat.muc('sao', gio), f'Sao lưu {t}', 'Chưa có bản nào' if gio is None else f'Bản mới nhất {gio:.0f} giờ trước, mở thử được' if gio >= 1 else 'Vừa sao lưu, mở thử được',
             'Kiểm ổ đĩa còn chỗ, rồi mở lại dự án để nó tự sao lưu.', 'du-an')
    if cho_kiem:
        them('du_lieu', 'canh', 'Thử mở bản sao lưu', 'Chưa thử lần nào', 'Bấm Kiểm lại ở đầu màn.')
    ngoai = os.path.join(nen.DU_LIEU, 'trung-tam', 'sao-luu-ngoai.txt')  # nơi chép bản sao ra ngoài ghi dấu sau mỗi lần xong
    g = (time.time() - os.path.getmtime(ngoai)) / 86400 if os.path.exists(ngoai) else None
    them('du_lieu', 'nguy' if g is None else 'canh' if g > 7 else 'tot', 'Bản sao để ngoài máy chủ', 'Chưa ghi nhận lần nào. Mất máy chủ là mất cả dữ liệu lẫn bản sao' if g is None else f'Lần gần nhất {g:.0f} ngày trước',
         'Mở Cài đặt hệ thống, mục Sao lưu, nối Google Drive.', 'cai-dat-ht?muc=sl')
    loi_gui = kho_sao.doc(kho_sao.SO).get('loi')
    if loi_gui:
        them('du_lieu', 'canh', 'Lần sao lưu gần nhất', loi_gui, 'Mở Cài đặt hệ thống, mục Sao lưu, xử lý rồi bấm Sao lưu ngay.', 'cai-dat-ht?muc=sl')
    rong = _mo_rong()
    them('du_lieu', 'nguy' if rong else 'tot', 'Quyền đọc tệp dữ liệu', f'{len(rong)} tệp để tài khoản khác trên máy đọc được' if rong else 'Chỉ CRM đọc được', 'Nhờ kỹ thuật đóng quyền thư mục dữ liệu.')

    # Bảo mật
    for m in an_ninh.muc_kiem(c, tu_gio(1)):
        them('bao_mat', *m)
    them('bao_mat', *bat_thuong.dong_kiem(c))
    tk = tk_mo()
    chu = [t['ten'] for t in tk if t['vai_he_thong'] == 'chu']
    them('bao_mat', 'canh' if len(chu) > SO_CHU else 'tot', 'Tài khoản Chủ hệ thống', f'{len(chu)} người có toàn quyền', f'Giữ tối đa {SO_CHU} người, còn lại hạ xuống Quản lý dự án.', 'nhan-su')
    bo = tk_bo(tk)
    them('bao_mat', 'canh' if bo else 'tot', 'Tài khoản bỏ không', f"{len(bo)} tài khoản quá {BO_KHONG} ngày không vào" if bo else 'Không có', 'Khóa tài khoản của người đã nghỉ.', 'nhan-su')
    from . import may_chu
    if may_chu.PROXY:
        luc_h, h = doc_kiem(c, 'https')
        if h.get('het'):
            con = (dt.date.fromisoformat(h['het']) - dt.date.today()).days
            them('bao_mat', giam_sat.muc('ssl', con), 'Chứng chỉ https', f'Còn {con} ngày', 'Máy chủ web phải tự gia hạn trước 30 ngày. Nhờ kỹ thuật xem dịch vụ web.')
        elif luc_h:
            them('bao_mat', 'canh', 'Chứng chỉ https', 'Chưa đọc được: ' + h.get('loi', ''), 'Mở trang bằng máy khác xem có báo lỗi không.')
    elif may_chu.HOST not in ('127.0.0.1', 'localhost'):
        them('bao_mat', 'canh', 'Đường truyền', 'Mở trong mạng nội bộ, không mã hóa', 'Chỉ dùng trong wifi công ty, không mở cổng ra internet.')
    # Chất lượng mã: phép chỉ nói về cấu trúc (nhóm trống) nằm ở khối riêng, không tính vào đây
    for m in _ma(c, toc)['ds']:
        if m['nhom']:
            them(m['nhom'], m['muc'], m['ten'], m['ct'], m['lam'] + ' Mở Chi tiết kỹ thuật, xem Chất lượng mã.')
    thu = _thu()
    if thu:
        tuoi = (dt.date.today() - dt.date.fromisoformat(thu['ngay'])).days
        them('bao_mat', 'nguy' if thu['hong'] else 'canh' if tuoi > 30 else 'tot', 'Thử tấn công giả lập', f"{thu['dat']} cách thử bị chặn, {thu['hong']} cách lọt, ngày {thu['ngay'][8:]}/{thu['ngay'][5:7]}", 'Vá các cách còn lọt rồi thử lại.' if thu['hong'] else 'Chạy lại bộ thử tấn công, nên làm mỗi tháng.')
    return kq


def _ma(c, toc):
    luc, kq = doc_kiem(c, 'ma')
    return dict(luc=luc, tep=kq.get('tep', 0), dong=kq.get('dong', 0), ds=ra_ma.bang(kq, any(r['lan'] >= 20 and r['p95'] > CHAM for r in toc['theo_ma'].values())))


def _thu():
    """Kết quả bộ thử tấn công chạy trên bản sao trước khi đưa bản mới lên, đi kèm mã."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thu-tan-cong.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


NHO_NGAY = 9  # ngày đã qua thì số đo không đổi nữa nên nhớ sẵn phần đã cộng. Ngày cũ hơn đã được gop_ngay gộp thành một dòng mỗi đường, đọc thẳng cũng nhanh
_ngay_cu = {}  # (tệp, ngày) -> (dấu của ngày đó, kết quả _cong_doan), vài MB


def _cong_doan(c, tu, den):
    """Cộng các dòng đo từ tu tới trước den, trả ({(mã, đường): v}, {giờ: v}), v = [lượt, từng số tong, lâu nhất, hỏng, ô đếm].
    tong là số lẻ nên giữ từng số, để _gop cộng lần lượt đúng thứ tự dòng: cộng khác thứ tự thì phần đuôi lệch, làm tròn ra khác một đơn vị."""
    dg, gio, ten = {}, {}, {}
    cur = c.execute('SELECT gio,ma,duong,lan,tong,lau,hong,o FROM duong WHERE gio>=? AND gio<?', (tu, den))
    while me := cur.fetchmany(2000):
        for (g, m, d, lan, tong, lau, hong, _), o in zip(me, json.loads(f"[{','.join([r[7] for r in me])}]")):
            t = ten.get(d)
            if t is None:  # số đo ghi trước khi đổi tên thì gộp vào tên mới; tệp tĩnh đông và nhanh, gộp vào theo giờ sẽ che mất chỗ chậm
                t = ten[d] = d.replace('/api/hoi_quy', '/api/cham_lai_khach_hang'), 'Tệp giao diện' not in d
            for kho, k in ((dg, (m, t[0])), (gio, g)) if t[1] else ((dg, (m, t[0])),):
                v = kho.get(k)
                if v is None:
                    kho[k] = [lan, array('d', (tong,)), lau, hong, o]
                else:
                    v[0] += lan
                    v[1].append(tong)
                    v[2] = max(v[2], lau)
                    v[3] += hong
                    v[4] = [*map(add, v[4], o)]
    return dg, gio


def _gop(kho, k, v):
    """Cộng thêm v của _cong_doan vào kho[k]."""
    cu = kho.get(k) or (0, 0, 0, 0, (0,) * len(v[4]))
    kho[k] = [cu[0] + v[0], reduce(add, v[1], cu[1]), max(cu[2], v[2]), cu[3] + v[3], [*map(add, cu[4], v[4])]]


def _cac_doan(c, tu, den):
    """Lần lượt _cong_doan của từng đoạn trong khoảng, ngày đã qua thì lấy bản nhớ sẵn. Dấu gồm số dòng, tổng lượt, thời gian, số lượt hỏng của ngày: ai ghi thêm hay gộp lại đều làm nó đổi."""
    ngay = [n for i in range(NHO_NGAY, 0, -1) if tu <= (n := lui_ngay(i)[:10]) and n + 'U' <= den]  # 'T' đứng trước 'U': n + 'U' là hết ngày n
    if not ngay:
        yield _cong_doan(c, tu, den)
        return
    dau = {r[0]: tuple(r) for r in c.execute('SELECT substr(gio,1,10),COUNT(*),SUM(lan),SUM(tong),SUM(lau),SUM(hong) FROM duong WHERE gio>=? AND gio<? GROUP BY 1', (ngay[0], ngay[-1] + 'U'))}
    han = lui_ngay(NHO_NGAY)[:10]
    for k in [k for k in list(_ngay_cu) if k[1] < han]:
        _ngay_cu.pop(k, None)
    yield _cong_doan(c, tu, ngay[0])
    for n in ngay:
        co = _ngay_cu.get((_tep(), n))
        if not co or co[0] != dau.get(n):
            co = _ngay_cu[_tep(), n] = dau.get(n), _cong_doan(c, n, n + 'U')
        yield co[1]
    yield _cong_doan(c, ngay[-1] + 'U', den)


def nho_san(c):
    """Cộng sẵn số của các ngày đã qua, một phút sau khi mở máy. Không có lượt này thì người đầu tiên mở Sức khỏe, Hiệu năng, Cải tiến sau mỗi lần cập nhật phải chờ cộng cả tuần."""
    for _ in _cac_doan(c, lui_ngay(NHO_NGAY)[:10], '9'):
        pass


def _toc(c, tu, den='9', dai=13):
    """dai: theo_gio gộp theo giờ (13) hay theo ngày (10). o: ô đếm cộng của mọi đường. o, lan, hong không tính tệp giao diện; tệp giao diện hỏng đếm riêng ở hong_tep."""
    ma, dg, gio = {}, {}, {}
    for theo_duong, theo_gio in _cac_doan(c, tu, den):
        for k, v in theo_duong.items():
            _gop(dg, k, v)
        for g, v in theo_gio.items():
            _gop(gio, g[:dai], v)
    for (m, d), v in dg.items():
        if 'Tệp giao diện' not in d:
            _gop(ma, m, [v[0], (v[1],), *v[2:]])

    def gon(v):
        return dict(lan=v[0], tb=round(v[1] / v[0]), lau=round(v[2]), hong=v[3], p50=phan_vi(v[4], 50, v[2]), p95=phan_vi(v[4], 95, v[2]), tong=round(v[1]))
    hong = sum(v[3] for v in ma.values())
    o = reduce(_cong_o, (v[4] for v in ma.values()), [0] * (len(MOC) + 1))
    return dict(lan=sum(v[0] for v in ma.values()), o=o, hong=hong, hong_tep=sum(v[3] for v in dg.values()) - hong, theo_ma={k: gon(v) for k, v in sorted(ma.items())}, theo_gio={k: gon(v) for k, v in sorted(gio.items())},
                duong=sorted(({'ma': k[0], 'duong': k[1], **gon(v)} for k, v in dg.items()), key=lambda r: -r['tong']))


def bo_nho(ten):
    """Bộ nhớ đệm của từng nơi, tính từ lần mở máy gần nhất. Dự án đang tắt thì bỏ qua."""
    ds = [dict(ma='trung-tam', ten=ten['trung-tam'], trung=0, tinh=0, muc=len(tep._kho), ham_trung=0, ham_tinh=0, ham_muc=0, **tep.so_lieu())]

    chay_ = {d['ma']: d['ten'] for d in du_an.danh_sach() if d['trang_thai'] == 'chay'}
    kq = phan_luong.hoi(chay_, lambda ma: du_an.goi(ma, 'GET', '/noi-bo/bo-nho', cho=3), 3, 'Đọc bộ nhớ đệm')
    ds += [r | dict(ma=ma, ten=chay_[ma]) for ma, r in kq.items() if isinstance(r, dict)]
    return ds


@route('POST', '/tt/api/suc-khoe/cache', vai=('chu',))
def lam_moi_cache(x):
    """Bỏ mọi thứ nhớ tạm ở Trung tâm và các dự án đang chạy. Không đụng dữ liệu, không phải khởi động lại."""
    tep._kho.clear()
    xong, hong = 1, []
    for d in du_an.danh_sach():
        if d['trang_thai'] == 'chay':
            try:
                du_an.goi(d['ma'], 'POST', '/noi-bo/bo-nho', {})
                xong += 1
            except Loi as e:
                hong.append(e.msg)
    return {'xong': xong, 'hong': hong}


@route('GET', '/tt/api/nhip', vai=())
def nhip(x):
    """{ban}: '' khi máy chủ vừa mở, chưa gộp xong giao diện. Mọi trang đang mở cùng hỏi đúng lúc đó, đứng chờ thì lượt nào cũng mất vài giây."""
    return {'ban': tep.ban()}


def _rut_gon(d):
    """Lãnh đạo chỉ xem tổng quan: bỏ địa chỉ mạng, tên chức năng, cấu hình, cách tấn công đã thử và mọi nút sửa."""
    d |= dict(ban='', duong=[], cache=[], thu=None, kiem=[{**k, 'man': '', 'lam': ''} for k in d['kiem']])
    if d['may']:
        d['may']['them'] = {k: v for k, v in d['may']['them'].items() if k in ('dia_con', 'ram_tong', 'nhan')} | {'rieng': {}}
    g = d['gs']
    d['gs'] = dict(chay=g['chay'] and {k: v for k, v in g['chay'].items() if k != 'ds'} | {'ds': []}, luu=g['luu'], cb=[{k: r[k] for k in ('id', 'muc', 'tieu', 'mo', 'dong', 'nhan')} | {'ct': '', 'ghi': '', 'nhan_luc': '', 'khoa': r['khoa'].split('-')[0]} for r in g['cb']],
                   nang=None, tieu_de=[], ma=None, nguong=[])
    return d


@route('GET', '/tt/api/suc-khoe', vai=('chu', 'lanh_dao'))
def xem(x):
    ky = x.q.get('ky') or '1'
    if ky not in ('1', '7', '30'):
        raise Loi('Khoảng thời gian chưa đúng')
    n, c = int(ky), mo()
    try:
        ghi(c)
        if x.la('chu') and not doc_kiem(c, 'https')[1].get('ten'):
            _https(c, x)
        tu = tu_gio(n)
        dai = 13 if n == 1 else 10  # điểm trên hình: theo giờ nếu xem một ngày, theo ngày nếu dài hơn
        toc = _toc(c, tu, dai=dai)
        may = [{**dict(r), 'them': json.loads(r['them'])} for r in c.execute('SELECT * FROM may WHERE luc>=? ORDER BY luc DESC LIMIT 60', (lui_ngay(1)[:16],))][::-1]  # một giờ gần nhất
        toc1 = toc if n == 1 else _toc(c, tu_gio(1))
        kt = soi(x, c, toc1, may)
        nhom = {r['k']: r for r in c.execute(f'SELECT substr(luc,1,{dai}) k,ROUND(AVG(cpu),1) cpu,ROUND(AVG(ram),1) ram,ROUND(AVG(dia),1) dia FROM may WHERE luc>=? GROUP BY 1', (tu,))}
        moc, d = [], dt.datetime.now()
        for i in range(24 if n == 1 else n):
            moc.append((d - (dt.timedelta(hours=i) if n == 1 else dt.timedelta(days=i))).isoformat()[:dai])
        moc.reverse()
        theo = toc['theo_gio']

        def tb(k, cot):
            return nhom[k][cot] if k in nhom else None
        ten = {'trung-tam': 'Trung tâm', **dict(x.db.execute('SELECT ma,ten FROM du_an').fetchall())}
        gs, luu = giam_sat.xem(c, tu), {}
        for k, v in gs['luu'].items():
            luu[k[:dai]] = _cong_o(luu.get(k[:dai], [0] * 5), v)
        gs['luu'] = [luu.get(k, [0] * 5) for k in moc]
        kq = dict(luc=bay_gio(), ky=ky, ban=so_loi.BAN, kiem=kt, moc=moc, gio=n == 1, tu_dau=(c.execute('SELECT MIN(luc) FROM may').fetchone()[0] or ''),
                    lan=[theo.get(k, {}).get('lan', 0) for k in moc], p50=[theo.get(k, {}).get('p50') for k in moc], p95=[theo.get(k, {}).get('p95') for k in moc],
                    cpu=[tb(k, 'cpu') for k in moc], ram=[tb(k, 'ram') for k in moc], dia=[tb(k, 'dia') for k in moc], may=may[-1] if may else None, tong=dict(lan=toc['lan'], hong=toc['hong'], hong_tep=toc['hong_tep']),
                    duong=[{**r, 'ten': ten.get(r['ma'], r['ma'])} for r in toc['duong'][:100]], theo_ma=[{'ten': ten.get(k, k), **v} for k, v in toc['theo_ma'].items()],
                    ten=ten, thu=_thu(), ma=_ma(c, toc1) if x.la('chu') and not goi_thue.LA_KHACH else None, cache=bo_nho(ten) if x.la('chu') else [], **_luot_kiem(c), cham=CHAM, chu=x.la('chu'), gs=gs)
        return kq if kq['chu'] else _rut_gon(kq)
    finally:
        c.close()


_dang_kiem, CHO_DO, CHO_TRA = threading.Lock(), 8, 10  # giây chờ phép đo cả ổ đĩa khi có người bấm Kiểm lại; giây người bấm phải chờ cả lượt, dưới hạn 15 giây của trình duyệt


def _https(c, x):
    """Nhớ tên miền Chủ hệ thống đang dùng để tự mở thử mỗi phút, xem hạn chứng chỉ sáu giờ một lần."""
    from . import may_chu
    ten = x.host.partition(':')[0].lower()
    if may_chu.PROXY and re.fullmatch(r'[a-z0-9-]+(\.[a-z0-9-]+)+', ten) and not _la_ip(ten):
        luu_kiem(c, 'https', kiem_https(ten))


@route('POST', '/tt/api/suc-khoe/kiem', vai=('chu',))
def kiem_ngay(x):
    """Kiểm ở luồng riêng. Quá CHO_TRA giây chưa xong thì trả {ok, dang: true} và kiểm tiếp ngầm: dữ liệu lớn dần, chờ hết thì có ngày quá hạn chờ của trình duyệt."""
    if not _dang_kiem.acquire(blocking=False):
        raise Loi('Đang kiểm rồi, chờ ít giây', 409)
    loi, roi = [], []

    def lam():
        try:
            _kiem_het(x)
        except Exception as e:  # noqa: BLE001 - người bấm còn chờ thì nhận lỗi này, không thì ghi sổ
            loi.append(e)
            if roi:
                logging.exception('Kiểm lại hệ thống bị lỗi')
        finally:
            _dang_kiem.release()
            nen.nha()
    t = threading.Thread(target=lam, daemon=True, name='kiem-lai')
    t.start()
    t.join(CHO_TRA)
    roi.extend([1] * t.is_alive())
    if loi:
        raise loi[0]
    return {'ok': True, 'dang': True} if roi else {'ok': True}


def _kiem_het(x):
    """Có đủ kết quả mới lưu, lưu một lần: hỏng hay tắt máy giữa chừng thì màn giữ trọn kết quả cũ, không nửa mới nửa cũ."""
    c = mo()
    try:
        luu_kiem(c, 'kiem_lai', {'xong': False})  # còn nguyên dòng này mà không lượt nào đang chạy là lượt đó đã hỏng
        with ThreadPoolExecutor(2) as p:  # hai việc đều chờ ổ đĩa
            a, b = p.submit(kiem_du_lieu), p.submit(giam_sat.dung_luong, CHO_DO)
            du_lieu, do = a.result(), b.result()
        giam_sat.soi_ma()
        _https(c, x)
        c.execute('BEGIN IMMEDIATE')
        luu_kiem(c, 'dung_luong', do if do['ngoai'] else do | {'ngoai': doc_kiem(c, 'dung_luong')[1].get('ngoai') or {}})
        luu_kiem(c, 'du_lieu', du_lieu)
        luu_kiem(c, 'kiem_lai', {'xong': True})
        c.execute('COMMIT')
        if not goi_thue.LA_KHACH:  # khách thuê dùng chung một bộ mã, đã đọc ở trang chính
            _do_ma_nen()
    finally:
        c.close()


def _luot_kiem(c):
    """{kiem_luc: giờ lượt kiểm xong gần nhất, kiem_dang: đang có lượt chạy, kiem_hong: giờ bắt đầu của lượt Kiểm lại bị hỏng nếu sau đó chưa lượt nào xong}"""
    dang, xong, (luc, r) = _dang_kiem.locked(), doc_kiem(c, 'du_lieu')[0], doc_kiem(c, 'kiem_lai')
    return dict(kiem_luc=xong, kiem_dang=dang, kiem_hong=luc if luc and not r.get('xong') and not dang and luc >= xong else '')


def _la_ip(t):
    try:
        ipaddress.ip_address(t)
        return True
    except ValueError:
        return False
