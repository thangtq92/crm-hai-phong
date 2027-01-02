"""Nền phần Nhân sự: kho dữ liệu riêng (nhan-su.db), quyền, luật tính công và phép. Hợp đồng chung: NHAN-SU.md
Kho tách khỏi crm.db để dữ liệu nhân sự không đi cùng dữ liệu tài khoản, và để sao lưu, cấp quyền riêng được."""
import calendar
import datetime as dt
import io
import json
import os
import re
import sqlite3
import threading
import zipfile
from contextlib import contextmanager

from . import nen
from .nen import Loi, one, route, rows
from .noi import nen_tep

LOCK = threading.RLock()
LOAI_NV = {'thu_viec': 'Thử việc', 'chinh_thuc': 'Chính thức', 'ban_tg': 'Bán thời gian', 'ctv': 'Cộng tác viên', 'thuc_tap': 'Thực tập'}
# nghi: trừ công của buổi. phep: trừ vào phép năm. luong: buổi nghỉ vẫn tính công hưởng lương
LOAI_DON = {
    'phep': {'ten': 'Nghỉ phép năm', 'nghi': 1, 'phep': 1, 'luong': 1, 'hieu': 'P'},
    'che_do': {'ten': 'Nghỉ chế độ', 'nghi': 1, 'luong': 0, 'hieu': 'CĐ'},
    'khong_luong': {'ten': 'Nghỉ không lương', 'nghi': 1, 'luong': 0, 'hieu': 'KL'},
    'ngoai': {'ten': 'Làm ngoài văn phòng', 'hieu': 'N'},
    'muon': {'ten': 'Đi muộn', 'hieu': 'M'},
    'som': {'ten': 'Về sớm', 'hieu': 'S'},
    'sua_cong': {'ten': 'Bổ sung giờ công', 'hieu': ''},
    'them_gio': {'ten': 'Làm thêm giờ', 'hieu': 'TG'},
}
BUOI = {'': 'Cả ngày', 'sang': 'Buổi sáng', 'chieu': 'Buổi chiều'}
_THUONG = {'vao': '08:30', 'ra': '17:30', 'nghi_tu': '12:00', 'nghi_den': '13:30', 'cong': 1}
CA_DAU = {str(i): dict(_THUONG) for i in range(1, 7)}  # thứ Hai tới thứ Bảy; Chủ hệ thống sửa lại theo công ty
CHUC_DAU = (('Giám đốc', 1), ('Trưởng dự án', 2), ('Trưởng phòng', 2), ('Trưởng nhóm', 3), ('Nhân viên', 4), ('Thử việc', 5), ('Cộng tác viên', 5))
PHONG_DAU = ('Marketing', 'Sale', 'Vận hành', 'Media', 'IT')
CAI_DAT = {'phep_nam': 12, 'tham_nien': 5, 'phep_moc': [], 'mang_vp': [], 'chi_vp': False, 'nhac_hd': 30, 'nhac_dd_bat': True, 'nhac_dd_phut': 20, 'dd_bat': False, 'dd_phut': 10,
           'kd_bat': True, 'kd_phut': 60, 'kd_thu': True, 'vp_phong': {}, 'danh_gia': {}, 'dg_tu': ''}  # nhac_dd_*: nhắc nhẹ khi dùng CRM trong giờ làm mà chưa bấm Bắt đầu. Khóa cũ bat_buoc còn nằm trong kho thì không ai đọc nữa. phep_moc: [[năm bắt đầu, phép năm, thâm niên]] tăng dần, trống là chưa đổi lần nào

SCHEMA = """
CREATE TABLE IF NOT EXISTS phong(id INTEGER PRIMARY KEY, ten TEXT NOT NULL UNIQUE, truong_id INTEGER, thu_tu INTEGER NOT NULL DEFAULT 100, an INTEGER NOT NULL DEFAULT 0);
-- lich: JSON {"1".."7" (thứ Hai = 1): {vao, ra, nghi_tu, nghi_den, cong}}; ngày không có khóa = ngày nghỉ. muon_cho = số phút trễ được bỏ qua
CREATE TABLE IF NOT EXISTS ca(id INTEGER PRIMARY KEY, ten TEXT NOT NULL UNIQUE, lich TEXT NOT NULL, muon_cho INTEGER NOT NULL DEFAULT 5, an INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS nhan_vien(
  id INTEGER PRIMARY KEY, ma TEXT NOT NULL UNIQUE, ten TEXT NOT NULL, tai_khoan_id INTEGER UNIQUE, phong_id INTEGER REFERENCES phong(id), chuc_danh TEXT NOT NULL DEFAULT '',
  quan_ly_id INTEGER REFERENCES nhan_vien(id), ca_id INTEGER REFERENCES ca(id), loai TEXT NOT NULL DEFAULT 'chinh_thuc', nghi_viec INTEGER NOT NULL DEFAULT 0,
  ngay_vao TEXT NOT NULL, ngay_chinh TEXT NOT NULL DEFAULT '', ngay_nghi TEXT NOT NULL DEFAULT '', ly_do_nghi TEXT NOT NULL DEFAULT '',
  ngay_sinh TEXT NOT NULL DEFAULT '', gioi TEXT NOT NULL DEFAULT '', sdt TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '', dia_chi TEXT NOT NULL DEFAULT '',
  khan_ten TEXT NOT NULL DEFAULT '', khan_sdt TEXT NOT NULL DEFAULT '', cham INTEGER NOT NULL DEFAULT 1, phep_nam REAL, ghi_chu TEXT NOT NULL DEFAULT '', tao TEXT, sua TEXT);
CREATE TABLE IF NOT EXISTS hop_dong(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), loai TEXT NOT NULL, so TEXT NOT NULL DEFAULT '',
  tu TEXT NOT NULL, den TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', bo INTEGER NOT NULL DEFAULT 0, tao TEXT);
CREATE INDEX IF NOT EXISTS hd_nv ON hop_dong(nv_id);
-- Tệp Word, Excel, PDF. loai nv: doi_id là nhân viên; hd: doi_id là hợp đồng. ma là dấu nội dung, tệp thật ở <dữ liệu>/trung-tam/anh/tai-lieu. Luật ở ns_tep.py
CREATE TABLE IF NOT EXISTS tep(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, doi_id INTEGER NOT NULL, ten TEXT NOT NULL, duoi TEXT NOT NULL, nang INTEGER NOT NULL, ma TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS tep_doi ON tep(loai, doi_id, bo);
-- Vị trí chính là phong_id, chuc_danh của nhan_vien. Đây là các vị trí làm thêm; den trống = còn hiệu lực. Luật ở ns_kiem_nhiem.py
CREATE TABLE IF NOT EXISTS kiem_nhiem(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), phong_id INTEGER NOT NULL REFERENCES phong(id), chuc_danh TEXT NOT NULL DEFAULT '', tu TEXT NOT NULL, den TEXT NOT NULL DEFAULT '', tao TEXT);
CREATE INDEX IF NOT EXISTS kn_nv ON kiem_nhiem(nv_id);
CREATE INDEX IF NOT EXISTS kn_phong ON kiem_nhiem(phong_id);
-- Danh sách chức danh chuẩn để chọn; hồ sơ lưu tên bằng chữ. cap 1 (cao nhất) tới 5, phong_id trống = phòng nào cũng dùng. Luật ở ns_chuc_danh.py
CREATE TABLE IF NOT EXISTS chuc_danh(id INTEGER PRIMARY KEY, ten TEXT NOT NULL UNIQUE, cap INTEGER NOT NULL DEFAULT 4, phong_id INTEGER REFERENCES phong(id), an INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS tai_san(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), ten TEXT NOT NULL, ma TEXT NOT NULL DEFAULT '', giao TEXT NOT NULL, tra TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS ts_nv ON tai_san(nv_id);
-- Việc cần làm khi nhận người (vao) và khi nghỉ việc (nghi)
CREATE TABLE IF NOT EXISTS viec_nv(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), nhom TEXT NOT NULL, ten TEXT NOT NULL, xong_luc TEXT NOT NULL DEFAULT '', xong_boi INTEGER);
CREATE INDEX IF NOT EXISTS vn_nv ON viec_nv(nv_id);
-- Mỗi lần bấm một dòng, không xóa: dòng bị thay thì bo=1. ngay = ngày công (có thể là hôm trước nếu ra ca sau nửa đêm). nguon: web | don | tay
CREATE TABLE IF NOT EXISTS cham(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), ngay TEXT NOT NULL, luc TEXT NOT NULL, loai TEXT NOT NULL,
  nguon TEXT NOT NULL DEFAULT 'web', ip TEXT NOT NULL DEFAULT '', vp INTEGER NOT NULL DEFAULT 0, may TEXT NOT NULL DEFAULT '', don_id INTEGER, boi INTEGER, ly_do TEXT NOT NULL DEFAULT '', bo INTEGER NOT NULL DEFAULT 0, tao TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ch_ngay ON cham(ngay, nv_id);
-- Tạm dừng trong ngày công. den trống = đang dừng; đã kết thúc ngày thì coi như dừng tới lúc kết thúc
CREATE TABLE IF NOT EXISTS tam_dung(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), ngay TEXT NOT NULL, tu TEXT NOT NULL, den TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS td_ngay ON tam_dung(ngay, nv_id);
-- Ngày người này chọn Hôm nay không điểm danh: chỉ để thôi nhắc, không đụng công. Luật ở ns_nhac_cham.py
CREATE TABLE IF NOT EXISTS khong_nhac(nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), ngay TEXT NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(nv_id, ngay)) WITHOUT ROWID;
-- trang_thai: cho | duyet | tu_choi | huy. duyet_boi = id tài khoản Trung tâm. so_ngay = số công nghỉ tính lúc gửi
CREATE TABLE IF NOT EXISTS don(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), loai TEXT NOT NULL, tu TEXT NOT NULL, den TEXT NOT NULL, buoi TEXT NOT NULL DEFAULT '',
  gio_vao TEXT NOT NULL DEFAULT '', gio_ra TEXT NOT NULL DEFAULT '', phut INTEGER NOT NULL DEFAULT 0, so_ngay REAL NOT NULL DEFAULT 0, ly_do TEXT NOT NULL DEFAULT '', trang_thai TEXT NOT NULL DEFAULT 'cho',
  duyet_boi INTEGER, duyet_luc TEXT NOT NULL DEFAULT '', tra_loi TEXT NOT NULL DEFAULT '', tao TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS don_nv ON don(nv_id, tu);
CREATE INDEX IF NOT EXISTS don_tt ON don(trang_thai, tu);
CREATE TABLE IF NOT EXISTS ngay_le(ngay TEXT PRIMARY KEY, ten TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS phep_sua(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), nam INTEGER NOT NULL, so REAL NOT NULL, ly_do TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chot(thang TEXT PRIMARY KEY, luc TEXT NOT NULL, boi INTEGER, du_lieu TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS cai_dat(khoa TEXT PRIMARY KEY, gia_tri TEXT NOT NULL) WITHOUT ROWID;
"""


# ---------- Kho dữ liệu ----------
def duong():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'nhan-su.db')


def db():
    return nen.noi.muon(duong())


@contextmanager
def ghi():
    """with ghi() as d: ... lỗi thì bỏ hết. Ghi nhật ký (nen.nhat_ky) SAU khi ra khỏi khối này."""
    c = db()
    if c.in_transaction:
        yield c
        return
    with LOCK:
        c.execute('BEGIN IMMEDIATE')
        try:
            yield c
            c.execute('COMMIT')
        except BaseException:
            c.execute('ROLLBACK')
            raise


def khoi_tao():
    c = db()
    if c.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
        raise SystemExit('Dữ liệu Nhân sự bị hỏng. Chép lại bản gần nhất trong du-lieu/trung-tam/sao-luu')
    c.execute('PRAGMA journal_mode=WAL')
    c.executescript(SCHEMA)
    with ghi() as d:
        if not d.execute('SELECT 1 FROM ca').fetchone():
            d.execute('INSERT INTO ca(ten,lich) VALUES(?,?)', ('Hành chính', json.dumps(CA_DAU)))
        if not d.execute('SELECT 1 FROM phong').fetchone():
            d.executemany('INSERT INTO phong(ten,thu_tu) VALUES(?,?)', [(t, i) for i, t in enumerate(PHONG_DAU)])
        if not d.execute('SELECT 1 FROM chuc_danh').fetchone():
            d.executemany('INSERT INTO chuc_danh(ten,cap) VALUES(?,?)', CHUC_DAU)
    sao_luu()
    threading.Thread(target=_vong, daemon=True, name='ns-sao-luu').start()


def _vong():
    import logging
    while True:
        nen.nghi(1800)
        try:
            sao_luu()
        except Exception:
            logging.exception('Sao lưu Nhân sự')


def sao_luu(giu=30):
    d = os.path.join(os.path.dirname(duong()), 'sao-luu')
    tep = os.path.join(d, f'nhan-su-{dt.date.today().isoformat()}.db')
    if nen_tep.co_ban(tep) or not db().execute('SELECT 1 FROM nhan_vien').fetchone():
        return
    os.makedirs(d, exist_ok=True)
    b = sqlite3.connect(tep + '.tam')
    try:
        db().backup(b)
        b.execute('PRAGMA journal_mode=DELETE')
        tot = b.execute('PRAGMA quick_check(1)').fetchone()[0] == 'ok'
    finally:
        b.close()
    if not tot:
        raise RuntimeError('Bản sao lưu Nhân sự bị lỗi')
    nen_tep.nen(tep + '.tam', tep + nen_tep.GHI)
    for cu in nen_tep.cac_ban(os.path.join(d, 'nhan-su-????-??-??.db'))[:-giu]:
        os.remove(cu)


# ---------- Giờ, ngày ----------
def gio():
    """Giờ hiện tại. MỌI chỗ trong phần Nhân sự dùng hàm này. Chỉ khi chạy bài kiểm (HP_NS_KIEM=1) mới đọc giờ giả từ tệp gio-gia.txt."""
    if os.environ.get('HP_NS_KIEM') == '1':
        try:
            with open(os.path.join(os.path.dirname(duong()), 'gio-gia.txt'), encoding='ascii') as f:
                return dt.datetime.fromisoformat(f.read().strip())
        except (OSError, ValueError):
            pass
    return dt.datetime.now().replace(microsecond=0)


def nay():
    return gio().date().isoformat()


def ngay(v, ten='Ngày', rong=False):
    v = str(v or '').strip()
    if rong and not v:
        return ''
    try:
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', v) or not 1930 <= int(v[:4]) <= 2100:
            raise ValueError
        return dt.date.fromisoformat(v).isoformat()
    except ValueError:
        raise Loi(ten + ' chưa đúng') from None


def thang(v):
    v = str(v or '')
    if not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', v):
        raise Loi('Tháng chưa đúng')
    return v


def hh(v, ten='Giờ', rong=False):
    v = str(v or '').strip()
    if rong and not v:
        return ''
    if not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', v):
        raise Loi(ten + ' chưa đúng')
    return v


def phut(s):
    """'08:30' -> 510"""
    return int(s[:2]) * 60 + int(s[3:5])


def cac_ngay(tu, den):
    a, b = dt.date.fromisoformat(tu), dt.date.fromisoformat(den)
    return [(a + dt.timedelta(i)).isoformat() for i in range((b - a).days + 1)]


def dau_cuoi(t):
    y, m = int(t[:4]), int(t[5:])
    return f'{t}-01', f'{t}-{calendar.monthrange(y, m)[1]:02d}'


# ---------- Cài đặt ----------
def cai_dat():
    return CAI_DAT | {r['khoa']: json.loads(r['gia_tri']) for r in db().execute('SELECT * FROM cai_dat')}


def dat_cai(khoa, v):
    if khoa not in CAI_DAT:
        raise RuntimeError('Cài đặt lạ ' + khoa)
    db().execute('INSERT OR REPLACE INTO cai_dat VALUES(?,?)', (khoa, json.dumps(v, ensure_ascii=False)))


# ---------- Quyền ----------
def la_hr(u):
    return u['vai_he_thong'] in ('chu', 'nhan_su')


def can_hr(x):
    if not la_hr(x.user):
        raise Loi('Chỉ Chủ hệ thống và Quản trị nhân sự làm được việc này', 403)


def cua(u):
    """Hồ sơ nhân viên của tài khoản đang đăng nhập, None nếu chưa nối."""
    return one(db().execute('SELECT * FROM nhan_vien WHERE tai_khoan_id=?', (u['id'],)))


def cap_duoi(nv_id):
    """Mọi người dưới quyền: cấp dưới trực tiếp, gián tiếp, và người trong phòng mình làm trưởng (trừ cấp trên của mình)."""
    ds = db().execute('SELECT n.id,n.quan_ly_id,p.truong_id FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id').fetchall()
    ql = {r['id']: r['quan_ly_id'] for r in ds}
    tren, i = {nv_id}, ql.get(nv_id)
    while i and i not in tren:
        tren.add(i)
        i = ql.get(i)
    kq, them = set(), {nv_id}
    while them:
        them = {r['id'] for r in ds if (r['quan_ly_id'] in them or (r['truong_id'] in them and not r['quan_ly_id'])) and r['id'] not in kq and r['id'] not in tren}
        kq |= them
    return kq


def quan_ly_mo(ids):
    """{nv_id: tài khoản của người quản lý gần nhất còn làm và đang mở tài khoản, None nếu không có}. Không khai quản lý thì lấy trưởng phòng; người đó đã nghỉ hoặc bị khóa thì lên người trên nữa.
    Một cách tìm cho đơn từ, giải trình điểm danh và điểm nhân sự. Số câu không theo số người."""
    ds = {r['id']: r for r in db().execute('SELECT n.id,n.tai_khoan_id tk,n.nghi_viec nghi,n.quan_ly_id ql,p.truong_id truong FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id')}
    mo_ = {r[0] for r in nen.db().execute('SELECT id FROM tai_khoan WHERE hoat_dong=1')}
    kq = {}
    for i in ids:
        qua, o, kq[i] = {i}, ds.get(i), None
        while o and (tren := o['ql'] or o['truong']) and tren not in qua:
            qua.add(tren)
            o = ds.get(tren)
            if o and not o['nghi'] and o['tk'] in mo_:
                kq[i] = o['tk']
                break
    return kq


def duoc_xem(u):
    """None = xem hết; tập id = chỉ những người này (không gồm chính mình)."""
    if la_hr(u) or u['vai_he_thong'] in ('lanh_dao', 'ke_toan'):
        return None
    n = cua(u)
    return cap_duoi(n['id']) if n else set()


def duoc_duyet(u, nv_id):
    """Duyệt đơn, sửa công của người này được không. Không ai tự duyệt cho mình, trừ Chủ hệ thống."""
    n = cua(u)
    if n and n['id'] == nv_id:
        return u['vai_he_thong'] == 'chu'
    return la_hr(u) or bool(n) and nv_id in cap_duoi(n['id'])


def man(u):
    """Các màn Nhân sự trên menu Trung tâm của tài khoản này."""
    n, hr = cua(u), la_hr(u)
    xem = duoc_xem(u)
    kq = []
    if n or hr:  # HR chưa có hồ sơ vẫn cần vào để đặt ca và mạng văn phòng
        kq += ['cham-cong', 'don-tu']
    if hr or xem is None or xem:
        kq.append('bang-cong')
    if n and n['loai'] != 'ctv' or u['vai_he_thong'] in ('chu', 'lanh_dao', 'nhan_su'):
        kq.append('thu-hang')
    if u['vai_he_thong'] != 'thanh_vien':  # HR chỉ thấy mức lương trong hợp đồng, xem ns_luong.py
        kq.append('bang-luong')
    if hr:
        kq.append('nhan-vien')
    elif n:
        kq.append('ho-so-toi')
    if n and u['vai_he_thong'] != 'chu':
        kq.append('phieu-luong')
    return kq


def cua_toi(u):
    """Phần nhân sự gửi kèm /tt/api/toi."""
    n = cua(u)
    return {'nv_id': n['id'] if n else None, 'hr': la_hr(u), 'ql': bool(n and cap_duoi(n['id'])), 'cham': bool(n and n['cham'] and dang_lam(n, nay()))}


# ---------- Nhân viên ----------
def nhan_vien(id_, xem=None):
    n = one(db().execute('SELECT * FROM nhan_vien WHERE id=?', (nen.so_nguyen(id_, 'Nhân viên'),)))
    if not n or (xem is not None and n['id'] not in xem):
        raise Loi('Không tìm thấy nhân viên này', 404)
    return n


def dang_lam(n, d):
    return n['ngay_vao'] <= d and not (n['nghi_viec'] and n['ngay_nghi'] and d > n['ngay_nghi'])


def kiem_nhiem(tu=None, den=None):
    """{nv_id: [{phong_id, phong, chuc_danh}]} những vị trí kiêm nhiệm có hiệu lực trong khoảng ngày, mặc định hôm nay. Bỏ dòng trùng vị trí chính đang giữ."""
    tu = tu or nay()
    kq = {}
    for r in db().execute("""SELECT k.nv_id,k.phong_id,p.ten phong,k.chuc_danh,n.phong_id chinh,n.chuc_danh cd FROM kiem_nhiem k JOIN phong p ON p.id=k.phong_id JOIN nhan_vien n ON n.id=k.nv_id
        WHERE k.tu<=? AND (k.den='' OR k.den>=?) ORDER BY k.nv_id,k.tu,k.id""", (den or tu, tu)):
        o, ds = {i: r[i] for i in ('phong_id', 'phong', 'chuc_danh')}, kq.setdefault(r['nv_id'], [])
        if (r['phong_id'], r['chuc_danh'].casefold()) != (r['chinh'], r['cd'].casefold()) and o not in ds:
            ds.append(o)
    return kq


def o_phong(g, phong):
    """Người này (bản gon) có làm ở phòng đó không, kể cả kiêm nhiệm. Bản chốt cũ chưa có 'kiem' thì chỉ tính phòng chính."""
    return not phong or g['phong_id'] == phong or any(k['phong_id'] == phong for k in g.get('kiem') or [])


def chu_kiem(g):
    """'Marketing (Quay phim), Media' để ghi vào Excel."""
    return ', '.join(k['phong'] + (f" ({k['chuc_danh']})" if k['chuc_danh'] else '') for k in g.get('kiem') or [])


def gon(ds, kiem=None):
    """Thêm ảnh, giới tính (từ tài khoản), tên phòng và vị trí kiêm nhiệm vào danh sách nhân viên, trả bản ngắn để hiện. kiem: kết quả kiem_nhiem() của khoảng ngày khác hôm nay."""
    kiem = kiem_nhiem() if kiem is None else kiem
    tk = {r['id']: r for r in nen.db().execute('SELECT id,anh,gioi,ten_dang_nhap,hoat_dong FROM tai_khoan')}
    ph = {r['id']: r['ten'] for r in db().execute('SELECT id,ten FROM phong')}
    kq = []
    for n in ds:
        t = tk.get(n['tai_khoan_id'])
        kq.append({'id': n['id'], 'ma': n['ma'], 'ten': n['ten'], 'phong_id': n['phong_id'], 'phong': ph.get(n['phong_id'], ''), 'chuc_danh': n['chuc_danh'], 'kiem': kiem.get(n['id'], []), 'quan_ly_id': n['quan_ly_id'],
                   'loai': n['loai'], 'nghi_viec': n['nghi_viec'], 'cham': n['cham'], 'anh': t['anh'] if t else '', 'gioi': n['gioi'] or (t['gioi'] if t else ''), 'dang_nhap': t['ten_dang_nhap'] if t else ''})
    return kq


# ---------- Luật tính công (hàm thuần, không đụng dữ liệu) ----------
def buoi_cua(l):
    """Các buổi của một ngày làm: [(tên, bắt đầu, kết thúc, công)]. Ca không có giờ nghỉ trưa là một buổi."""
    a, b = phut(l['vao']), phut(l['ra'])
    if l.get('nghi_tu'):
        return [('sang', a, phut(l['nghi_tu']), l['cong'] / 2), ('chieu', phut(l['nghi_den']), b, l['cong'] / 2)]
    return [('ca', a, b, l['cong'])]


def _trung(don, buoi):
    return don['buoi'] in ('', buoi) or buoi == 'ca'


def tinh_ngay(d, lich, cham, don, le, luc, muon_cho=5):
    """Kết quả một ngày của một người.
    d ngày; lich {vao,ra,nghi_tu,nghi_den,cong} hoặc None (ngày nghỉ); cham [{luc, loai, vp, nguon}] (bo=0); don [đơn ĐÃ DUYỆT chạm ngày này]; le tên ngày lễ hoặc ''; luc: datetime hiện tại.
    Trả {tt, cong, luong, phep, che_do, khong_luong, vang, muon, som, muon_phep, som_phep, lam, them, vao, ra, thieu, ngoai_vp, hieu, le}
    tt: le | nghi | sau | dang | chua | nghi_don | vang | thieu | nua | du | ngoai
    cong = công làm thật; luong = công hưởng lương (công làm + phép năm + lễ)."""
    k = {'tt': '', 'cong': 0, 'luong': 0, 'phep': 0, 'che_do': 0, 'khong_luong': 0, 'vang': 0, 'muon': 0, 'som': 0, 'muon_phep': 0, 'som_phep': 0, 'lam': 0, 'them': 0,
         'vao': '', 'ra': '', 'thieu': 0, 'ngoai_vp': 0, 'hieu': '', 'le': le or ''}
    vao = min((c for c in cham if c['loai'] == 'vao'), key=lambda c: c['luc'], default=None)
    ra = max((c for c in cham if c['loai'] == 'ra' and (not vao or c['luc'] >= vao['luc'])), key=lambda c: c['luc'], default=None)
    goc = dt.datetime.fromisoformat(d + 'T00:00:00')

    def tu_goc(s):  # phút kể từ 0 giờ của ngày công; ra sau nửa đêm thì trên 1440
        return int((dt.datetime.fromisoformat(s) - goc).total_seconds() // 60)
    pv, pr = tu_goc(vao['luc']) if vao else None, tu_goc(ra['luc']) if ra else None
    k['vao'], k['ra'] = vao['luc'][11:16] if vao else '', ra['luc'][11:16] if ra else ''
    k['ngoai_vp'] = int(any(not c['vp'] and c['nguon'] == 'web' for c in (vao, ra) if c))
    k['them'] = sum(x['phut'] for x in don if x['loai'] == 'them_gio')
    qua, hom_nay_ = d < luc.date().isoformat(), d == luc.date().isoformat()
    if vao and ra:
        k['lam'] = pr - pv
        if lich and lich.get('nghi_tu') and not le:
            k['lam'] -= max(0, min(pr, phut(lich['nghi_den'])) - max(pv, phut(lich['nghi_tu'])))
    if le and lich:
        k.update(tt='le', luong=lich['cong'], hieu='L')
        return k
    if not lich:
        k.update(tt='nghi', hieu='')
        return k
    if not qua and not hom_nay_:
        nghi = [x for x in don if LOAI_DON[x['loai']].get('nghi')]
        k.update(tt='nghi_don' if nghi else 'sau', hieu=LOAI_DON[nghi[0]['loai']]['hieu'] if nghi else '')
        for x in nghi:
            for ten, _, _, c in buoi_cua(lich):
                if _trung(x, ten):
                    k[x['loai']] += c
        k['luong'] = k['phep']
        return k
    ds, co_mat, dau_ngay, hieu = buoi_cua(lich), [], luc.hour * 60 + luc.minute, []
    ngoai = [x for x in don if x['loai'] == 'ngoai']
    for ten, a, b, c in ds:
        x = next((x for x in don if LOAI_DON[x['loai']].get('nghi') and _trung(x, ten)), None)
        if x:
            k[x['loai']] += c
            hieu.append(LOAI_DON[x['loai']]['hieu'])
            continue
        if any(_trung(x, ten) for x in ngoai):
            if qua or dau_ngay >= b:
                k['cong'] += c
            hieu.append('N')
            continue
        het = pr if ra else (dau_ngay if hom_nay_ and vao else None)
        if vao and het is not None and min(het, b) - max(pv, a) >= (b - a) / 2 and (ra or dau_ngay >= b):
            k['cong'] += c
            co_mat.append((a, b))
            hieu.append('x')
        elif qua or dau_ngay >= b or ra:
            if not (vao and not ra):  # quên ra ca thì chưa kết luận vắng
                k['vang'] += c
                hieu.append('V')
        elif vao:
            co_mat.append((a, b))
    if vao and co_mat:  # buổi đầu có mặt để tính trễ; đang làm thì tính trễ ngay
        a, b = co_mat[0]
        tre = pv - a
        if tre > muon_cho:
            co = any(x['loai'] == 'muon' for x in don)
            k['muon_phep' if co else 'muon'] = min(tre, b - a)
    elif vao and qua and not ra:
        a, b = ds[0][1], ds[0][2]
        k['muon'] = min(max(0, pv - a), b - a) if pv - a > muon_cho else 0
    if ra and co_mat and (qua or k['cong']):
        a, b = co_mat[-1]
        if b - pr > 0 and (qua or dau_ngay >= b or ra):
            k['som_phep' if any(x['loai'] == 'som' for x in don) else 'som'] = min(b - pr, b - a)
    k['luong'] = k['cong'] + k['phep']
    cuoi = ds[-1][2]
    if vao and not ra and qua:
        k.update(tt='thieu', thieu=1, hieu='?')
        return k
    if ra and not vao:
        k.update(tt='thieu', thieu=1, vang=0, hieu='?')
        return k
    if hom_nay_ and vao and not ra:
        k.update(tt='dang')
    elif hom_nay_ and not vao and not k['cong'] and not (k['phep'] or k['che_do'] or k['khong_luong']) and not ngoai:
        k.update(tt='chua' if dau_ngay < cuoi else 'vang')
    elif k['cong'] >= lich['cong'] or hom_nay_ and set(hieu) == {'N'}:  # làm ngoài cả ngày thì giữa ngày cũng là làm ngoài, không phải một phần ngày
        k['tt'] = 'ngoai' if set(hieu) == {'N'} else 'du'
    elif k['phep'] + k['che_do'] + k['khong_luong'] >= lich['cong']:
        k['tt'] = 'nghi_don'
    elif k['cong'] or k['phep'] or k['che_do'] or k['khong_luong'] or ngoai:
        k['tt'] = 'nua'
    else:
        k['tt'] = 'vang'
    k['hieu'] = '/'.join(dict.fromkeys(hieu))
    return k


def phut_dung(ds, d, lich, cham, luc):
    """(số phút tạm dừng, đang dừng hay không) của một ngày. Chỉ tính phần nằm trong giờ có mặt, bỏ phần trùng nghỉ trưa vì giờ đó đã trừ sẵn."""
    vao = min((c['luc'] for c in cham if c['loai'] == 'vao'), default='')
    ra = max((c['luc'] for c in cham if c['loai'] == 'ra' and c['luc'] >= vao), default='')
    if not vao or not ds:
        return 0, 0
    goc = dt.datetime.fromisoformat(d + 'T00:00:00')

    def tu_goc(s):
        return int((dt.datetime.fromisoformat(s) - goc).total_seconds() // 60)
    het = ra or luc.isoformat()
    tong_ = 0
    for r in ds:
        if not r['den'] and not ra and d < luc.date().isoformat():
            continue  # quên kết thúc ngày: chưa biết dừng tới lúc nào
        a, b = tu_goc(max(r['tu'], vao)), tu_goc(min(r['den'] or het, het))
        if b > a:
            tong_ += b - a
            if lich and lich.get('nghi_tu'):
                tong_ -= max(0, min(b, phut(lich['nghi_den'])) - max(a, phut(lich['nghi_tu'])))
    return tong_, int(not ra and any(not r['den'] for r in ds) and d == luc.date().isoformat())


# ---------- Lấy dữ liệu và tính ----------
def lich_ca():
    return {r['id']: {'ten': r['ten'], 'lich': json.loads(r['lich']), 'muon_cho': r['muon_cho']} for r in db().execute('SELECT * FROM ca')}


def ca_cua(n, ca=None):
    ca = ca or lich_ca()
    return ca.get(n['ca_id']) or ca[min(ca)]


def lich_ngay(c, d):
    return c['lich'].get(str(dt.date.fromisoformat(d).isoweekday()))


def tinh(ds_nv, tu, den):
    """{nv_id: {ngày: kết quả tinh_ngay}} cho danh sách nhân viên (dict đủ cột). Ngày trước khi vào làm hoặc sau khi nghỉ việc không có khóa.
    Người không phải chấm công (cham=0): ngày làm nào cũng tính đủ, trừ ngày có đơn nghỉ."""
    if not ds_nv:
        return {}
    d, ca, luc = db(), lich_ca(), gio()
    ids = [n['id'] for n in ds_nv]
    trong = ','.join('?' * len(ids))
    ch, dn, dg = {}, {}, {}
    for r in d.execute(f'SELECT nv_id,ngay,luc,loai,vp,nguon FROM cham WHERE bo=0 AND ngay BETWEEN ? AND ? AND nv_id IN({trong})', (tu, den, *ids)):
        ch.setdefault((r['nv_id'], r['ngay']), []).append(dict(r))
    for r in d.execute(f'SELECT nv_id,ngay,tu,den FROM tam_dung WHERE ngay BETWEEN ? AND ? AND nv_id IN({trong}) ORDER BY tu', (tu, den, *ids)):
        dg.setdefault((r['nv_id'], r['ngay']), []).append(dict(r))
    for r in rows(d.execute(f"SELECT * FROM don WHERE trang_thai='duyet' AND tu<=? AND den>=? AND nv_id IN({trong}) ORDER BY id", (den, tu, *ids))):
        for i in cac_ngay(max(r['tu'], tu), min(r['den'], den)):
            dn.setdefault((r['nv_id'], i), []).append(r)
    le = {r['ngay']: r['ten'] for r in d.execute('SELECT * FROM ngay_le WHERE ngay BETWEEN ? AND ?', (tu, den))}
    kq = {}
    for n in ds_nv:
        c = ca_cua(n, ca)
        o = kq[n['id']] = {}
        for i in cac_ngay(tu, den):
            if not dang_lam(n, i):
                continue
            l, cham, don = lich_ngay(c, i), ch.get((n['id'], i), []), dn.get((n['id'], i), [])
            if not n['cham'] and l and not cham:
                don = [*don, {'loai': 'ngoai', 'buoi': '', 'phut': 0}]
            k = o[i] = tinh_ngay(i, l, cham, don, le.get(i, ''), luc, c['muon_cho'])
            # Tạm dừng chỉ bớt tổng giờ làm, không đổi số công của ngày
            k['dung'], k['dang_dung'] = phut_dung(dg.get((n['id'], i), []), i, l, cham, luc)
            k['lam'] = max(0, k['lam'] - k['dung']) if k['ra'] else k['lam']
            if not n['cham'] and o[i]['tt'] == 'ngoai':
                o[i].update(tt='du', hieu='x')
    return kq


def tong(ngay_):
    """Gộp các ngày thành tổng tháng."""
    t = {k: 0 for k in ('cong', 'luong', 'phep', 'che_do', 'khong_luong', 'vang', 'thieu', 'them', 'lam', 'muon', 'som', 'lan_muon', 'lan_som', 'le')}
    for k in ngay_.values():
        for c in ('cong', 'luong', 'phep', 'che_do', 'khong_luong', 'vang', 'thieu', 'them', 'lam', 'muon', 'som'):
            t[c] += k[c]
        t['lan_muon'] += k['muon'] > 0
        t['lan_som'] += k['som'] > 0
        t['le'] += k['luong'] if k['tt'] == 'le' else 0
    return t


def chuan(n, tu, den, ca=None):
    """Công chuẩn: tổng công theo lịch ca trong khoảng (gồm cả ngày lễ), chỉ tính từ ngày vào làm tới ngày nghỉ việc. ca: lich_ca() đã đọc sẵn, truyền vào khi tính cho nhiều người."""
    c = ca_cua(n, ca)
    return sum((lich_ngay(c, i) or {'cong': 0})['cong'] for i in cac_ngay(tu, den) if dang_lam(n, i))


def da_chot(t):
    return bool(db().execute('SELECT 1 FROM chot WHERE thang=?', (t[:7],)).fetchone())


def chan_chot(tu, den=None):
    """Gọi TRONG ghi(), trước mọi thay đổi chạm tới công của các ngày này."""
    r = db().execute('SELECT thang FROM chot WHERE thang BETWEEN ? AND ? LIMIT 1', (tu[:7], (den or tu)[:7])).fetchone()
    if r:
        raise Loi(f"Công tháng {r['thang'][5:]}/{r['thang'][:4]} đã chốt. Nhờ Chủ hệ thống mở chốt nếu cần sửa")


def dat_gio(d, nv_id, i, vao, ra, nguon, boi, ly_do='', don_id=None):
    """Đặt giờ vào, ra của một ngày (thay dòng cũ, dòng cũ vẫn giữ với bo=1). vao/ra: 'HH:MM' hoặc '' = giữ nguyên bên đó. Ra nhỏ hơn vào = sang hôm sau.
    Gọi trong ghi(), sau chan_chot()."""
    tao = gio().isoformat()
    cu = {c['loai']: c['luc'] for c in rows(d.execute("SELECT loai,CASE loai WHEN 'vao' THEN MIN(luc) ELSE MAX(luc) END luc FROM cham WHERE nv_id=? AND ngay=? AND bo=0 GROUP BY loai", (nv_id, i)))}
    moc_vao = f'{i}T{vao}:00' if vao else cu.get('vao', '')
    moi = {}
    if vao:
        moi['vao'] = moc_vao
    if ra:
        sau = moc_vao and ra <= moc_vao[11:16]
        if sau and ra >= '05:00':
            raise Loi('Giờ ra phải sau giờ vào')
        moi['ra'] = f"{(dt.date.fromisoformat(i) + dt.timedelta(1)).isoformat() if sau else i}T{ra}:00"
    elif vao and cu.get('ra') and cu['ra'] <= moc_vao:
        raise Loi('Giờ vào phải trước giờ ra đã có')
    if any(v > tao for v in moi.values()):
        raise Loi('Không ghi được giờ ở tương lai')
    for loai, luc in moi.items():
        d.execute('UPDATE cham SET bo=1 WHERE nv_id=? AND ngay=? AND loai=? AND bo=0', (nv_id, i, loai))
        nen.chen(d, 'cham', {'nv_id': nv_id, 'ngay': i, 'luc': luc, 'loai': loai, 'nguon': nguon, 'boi': boi, 'ly_do': ly_do, 'don_id': don_id, 'tao': tao})


def bo_gio(d, nv_id, i, boi, ly_do):
    """Bỏ mọi giờ đã bấm của một ngày, ví dụ bấm Bắt đầu nhầm. Dòng cũ vẫn giữ với bo=1, thêm một dòng loai='bo' ghi ai bỏ, vì sao. Gọi trong ghi(), sau chan_chot()."""
    if not d.execute('UPDATE cham SET bo=1 WHERE nv_id=? AND ngay=? AND bo=0', (nv_id, i)).rowcount:
        raise Loi('Ngày này không có giờ nào để bỏ')
    luc = gio().isoformat()
    nen.chen(d, 'cham', {'nv_id': nv_id, 'ngay': i, 'luc': luc, 'loai': 'bo', 'nguon': 'tay', 'boi': boi, 'ly_do': ly_do, 'bo': 1, 'tao': luc})
    d.execute("UPDATE tam_dung SET den=tu WHERE nv_id=? AND ngay=? AND den=''", (nv_id, i))  # đang tạm dừng dở thì khép lại, kẻo bấm Bắt đầu lại vẫn bị coi là đang dừng


# ---------- Phép năm ----------
def so_cong_nghi(n, tu, den, buoi='', san=None):
    """Số công của đoạn nghỉ, bỏ ngày nghỉ tuần và ngày lễ. san: xem _doc_san."""
    c = ca_cua(n, san and san['ca'])
    le = san['le'] if san else {r['ngay'] for r in db().execute('SELECT ngay FROM ngay_le WHERE ngay BETWEEN ? AND ?', (tu, den))}
    return sum(b[3] for i in cac_ngay(tu, den) if i not in le and dang_lam(n, i) and (l := lich_ngay(c, i)) for b in buoi_cua(l) if buoi in ('', b[0]) or b[0] == 'ca')


_nghi_chot = {}  # (tệp dữ liệu, tháng): (lúc chốt, {mã người: {ngày: {loại đơn: số công}}}), chỉ giữ ngày có nghỉ


def _nghi_da_chot(thang, luc):
    """Công nghỉ từng ngày đã khóa trong bảng công của một tháng đã chốt."""
    o = (nen.DB_PATH, thang)
    if _nghi_chot.get(o, ('',))[0] != luc:
        r = db().execute('SELECT du_lieu FROM chot WHERE thang=?', (thang,)).fetchone()
        nv = json.loads(r[0]).get('nv', {}) if r else {}
        _nghi_chot[o] = luc, {i: {d: co for d, k in v['ngay'].items() if (co := {x: k[x] for x in ('phep', 'che_do', 'khong_luong') if k.get(x)})} for i, v in nv.items()}
    return _nghi_chot[o][1]


def quen_chot(thang):
    """Vừa mở chốt: bỏ số đang nhớ, kẻo chốt lại ngay trong cùng một giây thì đọc nhầm số cũ."""
    _nghi_chot.pop((nen.DB_PATH, thang), None)


def _doc_san(tu, den, don):
    """Đọc một lượt những thứ tính phép của mọi người cùng cần: ca, ngày lễ, tháng đã chốt trong khoảng, và các đơn {nv_id: [đơn]} đã lấy."""
    return {'ca': lich_ca(), 'le': {r[0] for r in db().execute('SELECT ngay FROM ngay_le WHERE ngay BETWEEN ? AND ?', (tu, den))},
            'chot': dict(db().execute('SELECT thang,luc FROM chot WHERE thang BETWEEN ? AND ?', (tu[:7], den[:7])).fetchall()), 'don': don}


def _nua_ngay(n, r, ngay_, san):
    """Số đơn nửa buổi cùng loại, đã duyệt, chạm ngày này."""
    if san:
        return sum(x['loai'] == r['loai'] and x['trang_thai'] == 'duyet' and x['buoi'] != '' and x['tu'] <= ngay_ <= x['den'] for x in san['don'].get(n['id'], ()))
    return db().execute("SELECT COUNT(*) FROM don WHERE nv_id=? AND loai=? AND trang_thai='duyet' AND buoi<>'' AND tu<=? AND den>=?", (n['id'], r['loai'], ngay_, ngay_)).fetchone()[0]


def cong_don(n, r, tu='', den='', san=None):
    """Số công của một đơn nghỉ trong khoảng tu tới den (trống là cả đơn). Ngày thuộc tháng đã chốt thì lấy đúng số đã khóa trong bảng công, ngày khác tính theo ca đang dùng."""
    tu, den = max(r['tu'], tu), min(r['den'], den or r['den'])
    if r['trang_thai'] != 'duyet':
        chot = {}
    elif san:
        chot = {t: luc for t, luc in san['chot'].items() if tu[:7] <= t <= den[:7]}
    else:
        chot = dict(db().execute('SELECT thang,luc FROM chot WHERE thang BETWEEN ? AND ?', (tu[:7], den[:7])).fetchall())
    if not chot:
        return so_cong_nghi(n, tu, den, r['buoi'], san)
    tong_ = 0
    for t in sorted({i[:7] for i in cac_ngay(tu, den)}):
        a, b = dau_cuoi(t)
        a, b = max(a, tu), min(b, den)
        nghi = _nghi_da_chot(t, chot[t]).get(str(n['id'])) if t in chot else None
        if nghi is None:  # tháng chưa chốt, hoặc bảng công đã chốt không có người này
            tong_ += so_cong_nghi(n, a, b, r['buoi'], san)
            continue
        so = sum(nghi.get(i, {}).get(r['loai'], 0) for i in cac_ngay(a, b))
        if so and r['buoi']:  # hai đơn nửa buổi cùng ngày: bảng công chỉ giữ tổng của ngày
            so /= max(1, _nua_ngay(n, r, a, san))
        tong_ += so
    return tong_


def muc_phep(nam, cd=None):
    """(phép chuẩn, số năm được thêm một ngày) của một năm: mức gần nhất bắt đầu từ năm đó trở về trước."""
    cd = cd or cai_dat()
    return tuple(next((m[1:] for m in reversed(cd['phep_moc']) if m[0] <= nam), (cd['phep_nam'], cd['tham_nien'])))


def doi_muc_phep(so, tham_nien):
    """Đổi mức chung từ năm nay. Các năm trước giữ mức đang có lúc đó. Gọi trong ghi()."""
    cd, nam = cai_dat(), int(nay()[:4])
    dat_cai('phep_moc', [m for m in cd['phep_moc'] or [[0, cd['phep_nam'], cd['tham_nien']]] if m[0] < nam] + [[nam, so, tham_nien]])
    dat_cai('phep_nam', so)
    dat_cai('tham_nien', tham_nien)


def phep(n, nam):
    """Phép năm của một người, xem phep_nhieu."""
    return phep_nhieu([n], nam)[n['id']]


def phep_nhieu(ds, nam):
    """{nv_id: {quyen, sua, dung, cho, con, tich}}: quyen = phép cả năm (theo số tháng làm trong năm), con = quyen + sua - dung - cho, tich = phần đã tích tới tháng này.
    dung lấy theo từng ngày để đơn vắt qua hai năm vẫn đúng. Đọc dữ liệu của mọi người một lượt, số câu không theo số người."""
    if not ds:
        return {}
    d, a, b, ids, don, sua = db(), f'{nam}-01-01', f'{nam}-12-31', json.dumps([n['id'] for n in ds]), {}, {}
    for r in d.execute("SELECT nv_id,loai,trang_thai,tu,den,buoi FROM don WHERE loai='phep' AND trang_thai IN('duyet','cho') AND tu<=? AND den>=? AND nv_id IN(SELECT value FROM json_each(?))", (b, a, ids)):
        don.setdefault(r['nv_id'], []).append(r)
    for r in d.execute('SELECT nv_id,SUM(so) so FROM phep_sua WHERE nam=? AND nv_id IN(SELECT value FROM json_each(?)) GROUP BY nv_id', (nam, ids)):
        sua[r['nv_id']] = r['so']
    san, muc = _doc_san(a, b, don), muc_phep(nam)
    return {n['id']: _phep_mot(n, nam, muc, don.get(n['id'], ()), sua.get(n['id'], 0), san) for n in ds}


def _phep_mot(n, nam, muc, don, sua, san):
    a, b = f'{nam}-01-01', f'{nam}-12-31'
    if n['ngay_vao'] > b or n['nghi_viec'] and n['ngay_nghi'] and n['ngay_nghi'] < a:
        return {'quyen': 0, 'sua': 0, 'dung': 0, 'cho': 0, 'con': 0, 'tich': 0}
    vao, het = dt.date.fromisoformat(n['ngay_vao']), dt.date.fromisoformat(b)
    if n['nghi_viec'] and n['ngay_nghi']:
        het = min(het, dt.date.fromisoformat(n['ngay_nghi']))

    def so_thang(toi):  # tháng nào làm từ nửa tháng trở lên thì tính
        kq = 0
        for m in range(1, 13):
            dau, cuoi = dt.date(nam, m, 1), dt.date(nam, m, calendar.monthrange(nam, m)[1])
            lam = (min(cuoi, toi) - max(dau, vao)).days + 1
            kq += lam * 2 >= (cuoi - dau).days + 1
        return kq
    nam_lam = nam - vao.year - ((12, 31) < (vao.month, vao.day))
    goc = n['phep_nam'] if n['phep_nam'] is not None else muc[0] + (max(0, nam_lam) // muc[1] if muc[1] else 0)

    def tron(v):
        return int(v * 2 + .5) / 2
    t = {'duyet': 0, 'cho': 0}
    for r in don:
        t[r['trang_thai']] += cong_don(n, r, a, b, san)
    quyen, tich = tron(goc * so_thang(het) / 12), tron(goc * so_thang(min(het, dt.date.fromisoformat(nay()))) / 12)
    return {'quyen': quyen, 'sua': sua, 'dung': t['duyet'], 'cho': t['cho'], 'con': quyen + sua - t['duyet'] - t['cho'], 'tich': tich}


# ---------- Tệp Excel ----------
def xlsx(ten, dong, rong=()):
    """Một trang tính. Dòng đầu là tiêu đề đậm. Số để dạng số, còn lại là chữ. rong: độ rộng từng cột."""
    xau = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]')

    def sach(v):
        return xau.sub('', str(v)).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

    def o(v, dam):
        s = ' s="1"' if dam else ''
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return f'<c{s}><v>{v}</v></c>'
        return f'<c{s} t="inlineStr"><is><t xml:space="preserve">{sach(v if v is not None else "")}</t></is></c>'
    sheet = ''.join('<row>' + ''.join(o(v, i == 0) for v in r) + '</row>' for i, r in enumerate(dong))
    cot = ''.join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(rong, 1))
    g, m = 'http://schemas.openxmlformats.org/', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    vnd = 'application/vnd.openxmlformats-officedocument.spreadsheetml'
    f = io.BytesIO()
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', f'{m}<Types xmlns="{g}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="{vnd}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="{vnd}.styles+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="{vnd}.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels', f'{m}<Relationships xmlns="{g}package/2006/relationships"><Relationship Id="r1" Type="{g}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', f'{m}<workbook xmlns="{g}spreadsheetml/2006/main" xmlns:r="{g}officeDocument/2006/relationships"><sheets><sheet name="{sach(re.sub(r"[][*?/:]|" + chr(92) * 2, " ", ten)[:31])}" sheetId="1" r:id="r1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', f'{m}<Relationships xmlns="{g}package/2006/relationships"><Relationship Id="r1" Type="{g}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="r2" Type="{g}officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr('xl/styles.xml', f'{m}<styleSheet xmlns="{g}spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="2"><xf/><xf fontId="1" applyFont="1"/></cellXfs></styleSheet>')
        z.writestr('xl/worksheets/sheet1.xml', f'{m}<worksheet xmlns="{g}spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>{f"<cols>{cot}</cols>" if cot else ""}<sheetData>{sheet}</sheetData></worksheet>')
    return nen.Tep(ten + '.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', f.getvalue())


KHI_DOI_CONG = []  # hàm bỏ số đang nhớ tính từ công, mảng khác tự gắn vào


def doi_cong():
    """Gọi SAU khi ra khỏi ghi(): công vừa bị sửa hoặc đơn vừa đổi, số nhớ sẵn phải tính lại."""
    for f in KHI_DOI_CONG:
        f()


# ---------- API dùng chung cho mọi màn Nhân sự ----------
@route('GET', '/tt/api/ns/chung')
def chung(x):
    """Danh mục để điền ô chọn: phòng, ca và những người tài khoản này được thấy (gồm chính mình)."""
    n, xem = cua(x.user), duoc_xem(x.user)
    ds = rows(db().execute('SELECT * FROM nhan_vien ORDER BY nghi_viec,ten'))
    if xem is not None:
        ds = [i for i in ds if i['id'] in xem or n and i['id'] == n['id']]
    return {'phong': rows(db().execute('SELECT id,ten,truong_id,an FROM phong ORDER BY an,thu_tu,ten')), 'nv': gon(ds), 'hr': la_hr(x.user), 'toi': n['id'] if n else None,
            'ca': [{'id': i, **c} for i, c in lich_ca().items()], 'chuc_danh': rows(db().execute('SELECT id,ten,cap,phong_id,an FROM chuc_danh ORDER BY cap,id LIMIT 500')) if la_hr(x.user) else []}


DEM = {}  # khóa -> hàm(x) trả số việc chờ; ns_don_tu và ns_ho_so tự thêm vào: ns_nen.DEM['don'] = ham


@route('GET', '/tt/api/ns/dem')
def dem_viec(x):
    return {'don': 0, 'ho_so': 0, 'luong': 0} | {k: f(x) for k, f in DEM.items()}
