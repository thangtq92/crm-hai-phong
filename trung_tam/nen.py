"""Nền của Trung tâm: đường dẫn, dữ liệu, khai báo API, nhật ký, băm mật khẩu. Cách dùng: DOC.md"""
import datetime as dt
import hashlib
import os
import re
import secrets
import threading
import unicodedata
from contextlib import contextmanager

from . import noi
from .noi import nghi, nha  # noqa: F401 - nơi khác gọi nen.nghi, nen.nha

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # thư mục crm-hai-phong
DU_LIEU = os.path.abspath(os.environ.get('HP_DU_LIEU') or os.path.join(GOC, 'du-lieu'))
DU_AN = os.path.abspath(os.environ.get('HP_DU_AN') or os.path.join(GOC, 'du_an'))
LOI = noi.LOI
DB_PATH = os.path.join(DU_LIEU, 'trung-tam', 'crm.db')
LOCK = threading.RLock()  # một người ghi tại một lúc
VAI = {'chu': 'Chủ công ty' if os.environ.get('HP_KHACH') else 'Chủ hệ thống', 'lanh_dao': 'Giám đốc', 'ke_toan': 'Kế toán', 'nhan_su': 'Quản trị nhân sự', 'thanh_vien': 'Thành viên'}

SCHEMA = """
CREATE TABLE IF NOT EXISTS tai_khoan(
  id INTEGER PRIMARY KEY, ten TEXT NOT NULL, ten_dang_nhap TEXT NOT NULL UNIQUE, mk TEXT,
  vai_he_thong TEXT NOT NULL DEFAULT 'thanh_vien', hoat_dong INTEGER NOT NULL DEFAULT 1, tao TEXT, vao_luc TEXT,
  anh TEXT NOT NULL DEFAULT '', gioi TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '', ngay_sinh TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS phien(
  ma_bam TEXT PRIMARY KEY, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), het_han TEXT NOT NULL, ip TEXT,
  vao TEXT NOT NULL DEFAULT '', may TEXT NOT NULL DEFAULT '') WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS p_tk ON phien(tai_khoan_id);
CREATE TABLE IF NOT EXISTS du_an(
  id INTEGER PRIMARY KEY, ma TEXT NOT NULL UNIQUE, ten TEXT NOT NULL, logo TEXT, bat INTEGER NOT NULL DEFAULT 1, thu_tu INTEGER NOT NULL DEFAULT 100);
-- nguoi_id = users.id trong dữ liệu dự án; NULL = chưa có hồ sơ. mo: 1 vào được, 2 chỉ xem tổng quan, 0 đã rút, giữ dòng để thêm lại đúng hồ sơ cũ.
-- cho_khoa=1: dự án đang tắt lúc khóa, sẽ khóa hồ sơ trong dự án khi nó mở lại. cho_gui=1: tên, avatar vừa đổi sẽ gửi sang khi nó mở lại
CREATE TABLE IF NOT EXISTS thanh_vien(
  tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), du_an_id INTEGER NOT NULL REFERENCES du_an(id), nguoi_id INTEGER,
  mo INTEGER NOT NULL DEFAULT 1, cho_khoa INTEGER NOT NULL DEFAULT 0, cho_gui INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(tai_khoan_id, du_an_id)) WITHOUT ROWID;
CREATE UNIQUE INDEX IF NOT EXISTS tv_nguoi ON thanh_vien(du_an_id, nguoi_id) WHERE nguoi_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS so_ngay(
  du_an_id INTEGER NOT NULL, ngay TEXT NOT NULL, khoa TEXT NOT NULL, gia_tri REAL NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(du_an_id, ngay, khoa)) WITHOUT ROWID;
-- nay, ghi_chu, khoa: JSON lấy ở lần gom gần nhất. khoa = các chỉ số dự án có nộp
CREATE TABLE IF NOT EXISTS so_nay(
  du_an_id INTEGER PRIMARY KEY, nay TEXT, ghi_chu TEXT, khoa TEXT, tu_nguon TEXT, luc TEXT, toan_bo TEXT);
CREATE TABLE IF NOT EXISTS nhat_ky(
  id INTEGER PRIMARY KEY, tai_khoan_id INTEGER, du_an_id INTEGER, viec TEXT NOT NULL, chi_tiet TEXT, luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS nk_luc ON nhat_ky(luc);
CREATE INDEX IF NOT EXISTS nk_ai ON nhat_ky(tai_khoan_id, viec, luc);
-- Nơi từng đăng nhập đúng, lưu dạng băm có khóa. Dùng khi một tài khoản đang bị dò mật khẩu (tai_khoan.kiem_mk)
CREATE TABLE IF NOT EXISTS dia_chi_quen(
  tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), dau TEXT NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(tai_khoan_id, dau)) WITHOUT ROWID;
-- Trình duyệt từng đăng nhập đúng: dau = băm của cookie dài hạn trên máy đó. Dùng để báo "đăng nhập ở máy lạ", không dùng để cho vào
CREATE TABLE IF NOT EXISTS may_quen(
  tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), dau TEXT NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(tai_khoan_id, dau)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS rieng(khoa TEXT PRIMARY KEY, gia_tri TEXT NOT NULL) WITHOUT ROWID;
"""


class Loi(Exception):
    """Lỗi báo cho người dùng bằng tiếng Việt."""
    def __init__(self, msg, code=400):
        super().__init__(msg)
        self.msg, self.code = msg, code


class Tep:
    """Trả về để trình duyệt tải tệp. xem=True: hiện thẳng (ảnh). giu: cách trình duyệt được nhớ tệp này."""
    giu = 'no-store'

    def __init__(self, name, mime, data, xem=False):
        self.name, self.mime, self.data, self.xem = name, mime, data, xem


ROUTES = {}


def route(method, path, vai=(), raw=False, mo=False):
    """path đầy đủ, bắt đầu bằng /tt/api/. vai=('chu','nhan_su'): cần một trong các vai hệ thống đó; bỏ trống = ai đăng nhập cũng gọi được.
    Chủ hệ thống luôn được. raw=True: x.raw là bytes tệp tải lên (tới 12 MB), raw=<số byte>: mức riêng. mo=True: chưa đăng nhập cũng gọi được."""
    vai = (vai,) if isinstance(vai, str) else tuple(vai)
    if not path.startswith('/tt/api/') or set(vai) - set(VAI):
        raise RuntimeError(f'Khai báo sai {method} {path}')

    def deco(fn):
        if (method, path) in ROUTES:
            raise RuntimeError(f'Trùng đường dẫn {method} {path}')
        ROUTES[(method, path)] = (fn, vai, raw, mo)
        return fn
    return deco


_DI_DONG = re.compile(r'Android|iPhone|iPad|iPod|Mobile|Windows Phone|BlackBerry|Opera Mini|Silk/|Kindle|\bTablet\b(?! PC)', re.I)


def di_dong(h):
    """Trình duyệt tự khai là điện thoại, máy tính bảng. iPad và điện thoại bật "Trang cho máy tính" khai như máy tính: giao diện nhận ra bằng màn cảm ứng rồi gửi may='dt'."""
    return h.get('Sec-CH-UA-Mobile') == '?1' or 'Android' in (h.get('Sec-CH-UA-Platform') or '') or bool(_DI_DONG.search(h.get('User-Agent') or ''))


def ten_may(ua):
    """'Chrome trên Windows' từ User-Agent, để người dùng nhận ra máy của mình."""
    ua = str(ua or '')
    t = next((ten for k, ten in (('Edg', 'Edge'), ('coc_coc', 'Cốc Cốc'), ('OPR/', 'Opera'), ('SamsungBrowser', 'Samsung Internet'), ('Firefox', 'Firefox'), ('FxiOS', 'Firefox'), ('CriOS', 'Chrome'), ('Chrome', 'Chrome'), ('Safari', 'Safari')) if k in ua), '')
    h = next((ten for k, ten in (('iPhone', 'iPhone'), ('iPad', 'iPad'), ('Android', 'Android'), ('Windows', 'Windows'), ('Mac OS', 'máy Mac'), ('CrOS', 'Chromebook'), ('Linux', 'Linux')) if k in ua), '')
    return f'{t} trên {h}' if t and h else t or h


class Ctx:
    """x.db kết nối của luồng này, x.user dict tai_khoan (None nếu chưa đăng nhập), x.body dict, x.q dict tham số, x.raw bytes, x.ip."""
    def __init__(self, user, body, q, raw, ip, tk='', host=''):
        self.user, self.body, self.q, self.raw, self.ip, self.tk, self.host = user, body, q, raw, ip, tk, host
        self.cookie = None  # đặt chuỗi token mới, hoặc '' để xóa
        self.may, self.dau_may, self.dat_may = '', '', None  # tên máy; cookie nhận ra máy cũ; đặt chuỗi mới để ghi cookie đó
        self.di_dong = False  # yêu cầu gửi từ điện thoại, máy tính bảng (xem di_dong)
        self.khoa = ''  # dòng Authorization, chỉ xem_tu_xa.Khoa đọc
        self.sau = None  # danh sách việc làm sau khi đã gửi trả lời, may_chu đặt []

    @property
    def db(self):
        return db()

    def la(self, *vai):
        return bool(self.user) and self.user['vai_he_thong'] in vai


def db():
    """Kết nối của luồng đang chạy, mỗi câu lệnh tự lưu ngay. Cần nhiều câu lệnh cùng thành công hoặc cùng bỏ thì dùng ghi().
    Xong yêu cầu thì may_chu.py tự trả lại; việc nền tự ngủ bằng nghi() chứ không time.sleep, để không giữ kết nối trong lúc ngủ."""
    return noi.muon(DB_PATH)


@contextmanager
def ghi():
    """with ghi() as d: ... Lỗi thì bỏ hết. KHÔNG gọi sang dự án (du_an.goi) hay băm mật khẩu bên trong."""
    c = db()
    if c.in_transaction:  # lồng nhau: để lớp ngoài quyết định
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
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = db()
    if c.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
        raise SystemExit('Dữ liệu Trung tâm bị hỏng. Chép lại bản gần nhất trong du-lieu/trung-tam/sao-luu')
    c.execute('PRAGMA journal_mode=WAL')
    c.executescript(SCHEMA)
    for bang, cot, kieu in (('tai_khoan', 'ai', "TEXT NOT NULL DEFAULT ''"), ('tai_khoan', 'anh', "TEXT NOT NULL DEFAULT ''"), ('tai_khoan', 'gioi', "TEXT NOT NULL DEFAULT ''"), ('tai_khoan', 'email', "TEXT NOT NULL DEFAULT ''"), ('tai_khoan', 'ngay_sinh', "TEXT NOT NULL DEFAULT ''"), ('thanh_vien', 'cho_gui', 'INTEGER NOT NULL DEFAULT 0'),
                           ('phien', 'vao', "TEXT NOT NULL DEFAULT ''"), ('phien', 'may', "TEXT NOT NULL DEFAULT ''")):
        if cot not in {r['name'] for r in c.execute(f'PRAGMA table_info({bang})')}:  # dữ liệu tạo từ bản trước
            c.execute(f'ALTER TABLE {bang} ADD COLUMN {cot} {kieu}')
    c.execute("UPDATE phien SET vao=? WHERE vao=''", (bay_gio(),))  # phiên có từ bản trước: tính 7 ngày từ lúc nâng cấp
    # Lần đầu: lấy nơi từng đăng nhập từ nhật ký, để ngay sau nâng cấp người đang dùng đã là quen
    if c.execute("INSERT OR IGNORE INTO rieng VALUES('khoa_dia_chi',?)", (secrets.token_hex(32),)).rowcount:
        from .tai_khoan import _dau
        for uid, ct, luc in c.execute("SELECT tai_khoan_id,chi_tiet,MAX(luc) FROM nhat_ky WHERE viec='Đăng nhập' AND chi_tiet LIKE 'Từ máy %' AND luc>? AND tai_khoan_id IN(SELECT id FROM tai_khoan) GROUP BY 1,2",
                                      (lui_ngay(90),)).fetchall():
            c.execute('INSERT OR REPLACE INTO dia_chi_quen VALUES(?,?,?)', (uid, _dau(ct[len('Từ máy '):]), luc))
    # Nơi chưa có tài khoản nào thì dùng dạng băm mới ngay, không phải chờ
    c.execute("INSERT OR IGNORE INTO rieng VALUES('mk_nang_tu',CASE WHEN EXISTS(SELECT 1 FROM tai_khoan WHERE ai='') THEN ? ELSE '' END)", (lui_ngay(-MK_CHO),))


def khoa_rieng():
    """Khóa băm địa chỉ, mỗi nơi cài một khóa."""
    return bytes.fromhex(db().execute("SELECT gia_tri FROM rieng WHERE khoa='khoa_dia_chi'").fetchone()[0])


def nhat_ky(uid, viec, chi_tiet='', ma=None):
    """Ghi nhật ký Trung tâm. uid: id tài khoản (x.user['id']); ma: mã dự án nếu có. Không ghi mật khẩu, tên hay số điện thoại khách."""
    db().execute('INSERT INTO nhat_ky(tai_khoan_id,du_an_id,viec,chi_tiet,luc) VALUES(?,(SELECT id FROM du_an WHERE ma=?),?,?,?)',
                 (uid, ma, viec, str(chi_tiet)[:1000], bay_gio()))


def rows(cur):
    return [dict(r) for r in cur]


def one(cur):
    r = cur.fetchone()
    return dict(r) if r else None


def chen(d, bang, o):
    k = list(o)
    return d.execute(f"INSERT INTO {bang}({','.join(k)}) VALUES({','.join('?' * len(k))})", [o[x] for x in k]).lastrowid


def sua(d, bang, id_, o):
    if o:
        d.execute(f"UPDATE {bang} SET {','.join(k + '=?' for k in o)} WHERE id=?", [*o.values(), id_])


def hom_nay():
    return dt.date.today().isoformat()


def bay_gio():
    return dt.datetime.now().isoformat(timespec='seconds')


def lui_ngay(n, tu=None):
    """Mốc n ngày trước tu (bỏ trống = bây giờ). n âm = về sau."""
    return ((dt.datetime.fromisoformat(tu) if tu else dt.datetime.now()) - dt.timedelta(days=n)).isoformat(timespec='seconds')


def tu_gio(n, nay=None):
    """Giờ đầu tiên của kỳ n ngày, mọi màn dùng chung: n = 1 là 24 giờ gần nhất, n lớn hơn là n ngày lịch kể cả hôm nay. Cắt [:10] khi so với cột ngày."""
    nay = nay or dt.datetime.now()
    return (nay - dt.timedelta(hours=23)).isoformat()[:13] if n == 1 else (nay - dt.timedelta(days=n - 1)).isoformat()[:10] + 'T00'


def chuoi(v, dai=200):
    return re.sub(r'[\x00-\x08\x0b-\x1f]', '', str(v if v is not None else '')).strip()[:dai]


def so_nguyen(v, ten='Mã'):
    try:
        n = int(v)
    except (TypeError, ValueError, OverflowError):
        n = 0
    if not 0 < n < 2**53:
        raise Loi(ten + ' chưa đúng')
    return n


# Mật khẩu: scrypt N=2^14, r=8, p=5, mức OWASP cho máy có ít bộ nhớ (16 MB, khoảng 0,25 giây mỗi lần). Dạng cũ, giống lõi dự án, là p=1: '<muối>$<băm>'.
# Dạng mới ghi kèm độ khó: 's14.8.5$<muối>$<băm>'. Bản phần mềm cũ không đọc được dạng mới, nên chỉ bắt đầu ghi dạng mới sau MK_CHO ngày kể từ lần đầu chạy bản này:
# trong những ngày đó có phải quay về bản cũ thì cũng không ai bị khóa ngoài. Mật khẩu cũ tự đổi sang dạng mới ở lần đăng nhập đúng kế tiếp.
_BAM, MK_MOI, MK_CHO = threading.Semaphore(4), 's14.8.5', 7


def _scrypt(pw, muoi, p):
    return hashlib.scrypt(pw.encode(), salt=bytes.fromhex(muoi), n=16384, r=8, p=p).hex()


def mk_da_nang():
    r = db().execute("SELECT gia_tri FROM rieng WHERE khoa='mk_nang_tu'").fetchone()
    return bool(r) and r[0] <= bay_gio()


def bam_mk(pw, moi=None):
    """moi: True ghi dạng mới, bỏ trống thì theo ngày bắt đầu."""
    muoi = secrets.token_hex(16)
    with _BAM:
        return f'{MK_MOI}${muoi}${_scrypt(pw, muoi, 5)}' if (mk_da_nang() if moi is None else moi) else f'{muoi}${_scrypt(pw, muoi, 1)}'


def dung_mk(pw, luu):
    """Luôn tốn thời gian như nhau dù mật khẩu lưu dạng cũ hay mới: đo thời gian không đoán được tên nào có thật."""
    o = (luu or '').split('$')
    moi = len(o) == 3 and o[0] == MK_MOI
    if not moi and len(o) != 2:
        return False
    with _BAM:
        bam = _scrypt(pw, o[-2], 5 if moi else 1)
        if not moi:
            _scrypt(pw, o[-2], 4)
    return secrets.compare_digest(bam, o[-1])


def mk_can_doi(luu):
    return not luu.startswith(MK_MOI + '$') and mk_da_nang()


def khong_dau(s):
    s = unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd'))
    return ''.join(c for c in s if not unicodedata.combining(c))
