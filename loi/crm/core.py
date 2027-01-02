"""Khung chung: cơ sở dữ liệu, hằng số, tiện ích, đăng ký API. Không cần cài thêm thư viện."""
import datetime as dt
import hashlib
import importlib
import json
import logging
import os
import re
import secrets
import sqlite3
import sys
import threading
import time
import unicodedata
from collections import OrderedDict
from contextlib import contextmanager, nullcontext
from functools import lru_cache
from itertools import islice

from . import don_may, du_an, dv_quyen as quyen_dv, quyen
from .du_an import D
from .san import San

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get('CRM_DB') or os.path.join(du_an.GOC, 'du-lieu', du_an.MA, 'crm.db')
KICH_BAN = du_an.tep_kich_ban()
LOCK = threading.RLock()

PIPELINE = ['Data mới', 'Đã liên hệ', 'Đã khai thác nhu cầu', 'Đã tư vấn giải pháp', 'Đang Follow',
            'Đã chốt đơn', 'Đang giao hàng', 'Giao hàng thành công', 'Đang CSKH', 'Đến kỳ Resale',
            'Khách mua lại', 'Khách trung thành']
NGOAI_LE = ['Không nghe máy', 'Sai số', 'Không nhu cầu', 'Từ chối liên hệ', 'Hủy đơn', 'Hoàn hàng', 'Khiếu nại']
# Các trạng thái này chỉ do đơn hàng / sự cố tạo ra, không chọn tay
TU_DONG = ['Đã chốt đơn', 'Đang giao hàng', 'Giao hàng thành công', 'Hủy đơn', 'Hoàn hàng', 'Khiếu nại']
KET_QUA = ['Đã nói chuyện', 'Khách hẹn gọi lại', 'Không nghe máy', 'Đã gửi tin nhắn',
           'Không nhu cầu', 'Sai số', 'Từ chối liên hệ']
KENH = ['Gọi điện', 'Zalo', 'Facebook', 'Khác']
LY_DO, NGUON, CHECKLIST = D['ly_do'], D['nguon'], D['checklist']
XUNG_HO = ['Chị', 'Anh', 'Cô', 'Chú', 'Bác', 'Ông', 'Bà', 'Em']
DON_TT = ['Chờ giao', 'Đang giao', 'Giao thành công', 'Hủy đơn', 'Hoàn hàng']
# Mốc nhắc: {số ngày: tên việc}. Follow tính từ ngày tư vấn đầu, CSKH tính từ ngày khách nhận hàng
MOC_FOLLOW, MOC_CSKH = D['moc_follow'], D['moc_cskh']
CAI_DAT = {'giam_toi_da_sale': 0, 'so_don_trung_thanh': 3, 'so_lan_goi_nho': 3, 'ban_giao_mo_khach': 0,
           'chinh_sach_uu_dai': '', 'chinh_sach_doi_tra': '', 'chinh_sach_giao_hang': '', **D['cai_dat']}

# Thêm trường mới: chỉ cần thêm cột vào đây (phải có DEFAULT nếu NOT NULL), lần mở sau phần mềm tự thêm vào dữ liệu cũ.
# Chỉ mục đặt ở CHI_MUC bên dưới.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, username TEXT UNIQUE,
  role TEXT NOT NULL DEFAULT 'sale', pw TEXT, active INTEGER NOT NULL DEFAULT 1, mau INTEGER NOT NULL DEFAULT 0,
  anh TEXT NOT NULL DEFAULT '', gioi TEXT NOT NULL DEFAULT '', tuy_chon TEXT NOT NULL DEFAULT '{}', khoa_boi TEXT NOT NULL DEFAULT '', nhan_thay INTEGER);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, het_han TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vai_tro(id TEXT PRIMARY KEY, ten TEXT NOT NULL, mo_ta TEXT NOT NULL DEFAULT '', quyen TEXT NOT NULL DEFAULT '[]', thu_tu INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY, xung_ho TEXT NOT NULL DEFAULT 'Chị', name TEXT NOT NULL,
  phone TEXT NOT NULL UNIQUE, area TEXT DEFAULT '', age TEXT DEFAULT '',
  source TEXT DEFAULT '', campaign TEXT DEFAULT '', ad_content TEXT DEFAULT '',
  wish TEXT DEFAULT '', current_product TEXT DEFAULT '', dia_chi TEXT DEFAULT '',
  budget TEXT DEFAULT '', solution TEXT DEFAULT '', concern TEXT DEFAULT '', lost_reason TEXT DEFAULT '',
  dong_luc TEXT NOT NULL DEFAULT '', dong_ghi TEXT NOT NULL DEFAULT '',
  consent TEXT NOT NULL DEFAULT 'Chưa hỏi', consent_channel TEXT DEFAULT '', consent_time TEXT DEFAULT '',
  trong_kho INTEGER NOT NULL DEFAULT 0, dnc INTEGER NOT NULL DEFAULT 0, miss_count INTEGER NOT NULL DEFAULT 0,
  remaining TEXT DEFAULT '', runout TEXT DEFAULT '', note TEXT DEFAULT '',
  tu_van_dau TEXT DEFAULT '', gioi_thieu TEXT DEFAULT '', anh TEXT NOT NULL DEFAULT '', link_fb TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'Data mới', owner_id INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL,
  mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS activities(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, user_id INTEGER,
  type TEXT NOT NULL, content TEXT DEFAULT '', result TEXT DEFAULT '', created TEXT NOT NULL,
  nhom TEXT NOT NULL DEFAULT '', dot INTEGER NOT NULL DEFAULT 0, nghi INTEGER, moc INTEGER);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, owner_id INTEGER,
  kind TEXT NOT NULL, milestone INTEGER, title TEXT NOT NULL, due TEXT NOT NULL, order_id INTEGER, incident_id INTEGER,
  status TEXT NOT NULL DEFAULT 'cho', result TEXT DEFAULT '', done_at TEXT, created TEXT NOT NULL,
  gio TEXT NOT NULL DEFAULT '', so_lan_doi INTEGER NOT NULL DEFAULT 0, nhom TEXT, tre INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, user_id INTEGER,
  so_luong INTEGER NOT NULL DEFAULT 0, hang TEXT NOT NULL DEFAULT '', loai TEXT NOT NULL DEFAULT 'Bán', goc_id INTEGER,
  nguon TEXT NOT NULL DEFAULT '', ma_ngoai TEXT NOT NULL DEFAULT '', ma_vd TEXT NOT NULL DEFAULT '', van_chuyen TEXT NOT NULL DEFAULT '',
  subtotal INTEGER NOT NULL, discount INTEGER NOT NULL DEFAULT 0, ship INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL,
  receiver TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL, pay TEXT NOT NULL, eta TEXT NOT NULL,
  note TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'Chờ giao', reason TEXT DEFAULT '',
  created TEXT NOT NULL, delivered TEXT DEFAULT '', created_by INTEGER, duyet_boi INTEGER, ma_gui TEXT,
  paid_at TEXT NOT NULL DEFAULT '', closed_at TEXT NOT NULL DEFAULT '', cu INTEGER NOT NULL DEFAULT 0, cham_id INTEGER,
  uu_dai INTEGER NOT NULL DEFAULT 0, uu_dai_ct TEXT NOT NULL DEFAULT '', cua_hang TEXT NOT NULL DEFAULT '', buoc_giao TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS san_pham(ma TEXT PRIMARY KEY, ten TEXT NOT NULL DEFAULT '', ngan TEXT NOT NULL DEFAULT '', gia INTEGER NOT NULL DEFAULT 0,
  gia_duyet INTEGER NOT NULL DEFAULT 0, mau_sac TEXT NOT NULL DEFAULT '[]', size TEXT NOT NULL DEFAULT '[]', dang_ban INTEGER NOT NULL DEFAULT 1,
  ngay_ve TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', thu_tu INTEGER NOT NULL DEFAULT 0, anh TEXT NOT NULL DEFAULT '[]', gia_von INTEGER,
  nhom TEXT NOT NULL DEFAULT '', thuoc_tinh TEXT NOT NULL DEFAULT '[]', gia_cho INTEGER, gia_boi INTEGER);
CREATE TABLE IF NOT EXISTS don_dong(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, ma TEXT NOT NULL, mau_sac TEXT NOT NULL DEFAULT '',
  size TEXT NOT NULL DEFAULT '', so_luong INTEGER NOT NULL DEFAULT 1, gia INTEGER NOT NULL DEFAULT 0, tra INTEGER NOT NULL DEFAULT 0, tang INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS nguon_don(nguon TEXT NOT NULL, shop TEXT NOT NULL, ma_ngoai TEXT NOT NULL, order_id INTEGER, cap_nhat TEXT NOT NULL DEFAULT '',
  tt_goc TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL DEFAULT '', so TEXT NOT NULL DEFAULT '', PRIMARY KEY(nguon, shop, ma_ngoai));
CREATE TABLE IF NOT EXISTS sp_ngoai(nguon TEXT NOT NULL, ma_ngoai TEXT NOT NULL, ma TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL DEFAULT '', PRIMARY KEY(nguon, ma_ngoai));
CREATE TABLE IF NOT EXISTS nguon_chay(id INTEGER PRIMARY KEY, nguon TEXT NOT NULL, bat_dau TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '',
  so_moi INTEGER NOT NULL DEFAULT 0, so_sua INTEGER NOT NULL DEFAULT 0, so_loi INTEGER NOT NULL DEFAULT 0, loi TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, user_id INTEGER, assignee_id INTEGER,
  product TEXT NOT NULL, lot TEXT DEFAULT '', occurred TEXT NOT NULL, severity TEXT NOT NULL, description TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Đang xử lý', resolution TEXT DEFAULT '', prev_status TEXT DEFAULT '',
  created TEXT NOT NULL, resolved_at TEXT DEFAULT '', loai_loi TEXT NOT NULL DEFAULT '', ma TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS scores(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, reviewer_id INTEGER, call_code TEXT DEFAULT '',
  call_date TEXT NOT NULL, points TEXT NOT NULL DEFAULT '{}', comments TEXT NOT NULL DEFAULT '{}',
  violation TEXT NOT NULL DEFAULT 'Chưa xác nhận', total INTEGER NOT NULL DEFAULT 0, rank TEXT NOT NULL DEFAULT 'Chưa chấm đủ',
  strength TEXT DEFAULT '', improve TEXT DEFAULT '', commitment TEXT DEFAULT '', created TEXT NOT NULL, mau INTEGER NOT NULL DEFAULT 0,
  ngay_kem TEXT DEFAULT '', seen_at TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS xin_giam(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
  discount INTEGER NOT NULL, ly_do TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'cho', reviewer_id INTEGER,
  created TEXT NOT NULL, decided_at TEXT DEFAULT '', don_id INTEGER);
CREATE TABLE IF NOT EXISTS chia_dot(id INTEGER PRIMARY KEY, luc TEXT NOT NULL, user_id INTEGER, moi_ngay INTEGER NOT NULL, tu TEXT NOT NULL, den TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chia_khach(dot INTEGER NOT NULL, customer_id INTEGER NOT NULL, owner_id INTEGER NOT NULL, nhom TEXT NOT NULL, ngay TEXT NOT NULL,
  thu_hoi INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(dot, customer_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS chan_so(phone TEXT PRIMARY KEY, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS nhat_ky(id INTEGER PRIMARY KEY, user_id INTEGER, viec TEXT NOT NULL, chi_tiet TEXT DEFAULT '',
  customer_id INTEGER, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kiem_lan(id INTEGER PRIMARY KEY, luat TEXT NOT NULL, luc TEXT NOT NULL, tt TEXT NOT NULL, so INTEGER NOT NULL DEFAULT 0,
  tien INTEGER NOT NULL DEFAULT 0, ms INTEGER NOT NULL DEFAULT 0, loi TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS kiem_kq(luat TEXT NOT NULL, khoa TEXT NOT NULL, thu_tu INTEGER NOT NULL DEFAULT 0, dau TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL DEFAULT '',
  ct TEXT NOT NULL DEFAULT '', tien INTEGER NOT NULL DEFAULT 0, chu INTEGER, duong TEXT NOT NULL DEFAULT '', lan_dau TEXT NOT NULL DEFAULT '', PRIMARY KEY(luat, khoa));
CREATE TABLE IF NOT EXISTS kiem_bo(luat TEXT NOT NULL, khoa TEXT NOT NULL, dau TEXT NOT NULL, ly_do TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL, den TEXT NOT NULL,
  PRIMARY KEY(luat, khoa));
"""


def _tach(cot):
    return [x.strip() for x in re.split(r",(?![^(]*\))", cot) if x.strip()]


COT_KHACH_CHUNG = {x.split()[0] for x in _tach(re.sub(r"\s+", " ", re.search(r"EXISTS customers\((.*?)\);", SCHEMA, re.S)[1]))}


def _them_cot(schema):
    """Ghép cột riêng của dự án (ô hồ sơ khai trong du_an.json, COT trong du_lieu.py) vào câu tạo bảng."""
    m = du_an.du_lieu()
    them = {b: _tach(c) for b, c in getattr(m, "COT", {}).items()}
    them["customers"] = _tach(du_an.cot_truong()) + them.get("customers", [])
    for bang, cot in them.items():
        if cot:
            schema, n = re.subn(rf"(EXISTS {bang}\(.*?)\);", lambda k: k[1] + ",\n  " + ", ".join(cot) + ");", schema, count=1, flags=re.S)
            if not n:
                raise SystemExit(f"Dự án khai cột cho bảng không có: {bang}")
    return schema + getattr(m, "SCHEMA", "")


CHI_MUC = """
DROP INDEX IF EXISTS c_owner; DROP INDEX IF EXISTS t_c; DROP INDEX IF EXISTS o_c; DROP INDEX IF EXISTS a_ngay;
DROP INDEX IF EXISTS c_nv;
-- Hai cột sau để đếm khách của một người khỏi đọc từng dòng khách. Đừng đưa trong_kho lên trước updated: SQLite sẽ bỏ c_moi, c_tt2, màn quản lý chậm đi
CREATE INDEX IF NOT EXISTS c_nv2 ON customers(owner_id, updated, trong_kho, status);
CREATE INDEX IF NOT EXISTS c_moi ON customers(updated);
CREATE INDEX IF NOT EXISTS c_tao ON customers(created);
DROP INDEX IF EXISTS c_tt;
CREATE INDEX IF NOT EXISTS c_tt2 ON customers(status, updated, trong_kho, owner_id);
CREATE INDEX IF NOT EXISTS a_c ON activities(customer_id, created);
CREATE INDEX IF NOT EXISTS a_lh ON activities(customer_id, created, result, nhom, dot, nghi) WHERE type='lien_he';
CREATE INDEX IF NOT EXISTS a_ngay2 ON activities(created, user_id, result, customer_id, nhom, moc, dot, nghi) WHERE type='lien_he';
CREATE INDEX IF NOT EXISTS a_khach ON activities(created, customer_id);
CREATE INDEX IF NOT EXISTS a_ghi ON activities(created) WHERE type='ghi_chu';
CREATE INDEX IF NOT EXISTS t_due ON tasks(status, due);
CREATE INDEX IF NOT EXISTS t_ngay ON tasks(due);
CREATE INDEX IF NOT EXISTS t_khach ON tasks(customer_id, status, due, id);
CREATE INDEX IF NOT EXISTS t_nv ON tasks(owner_id, status, due);
CREATE INDEX IF NOT EXISTS t_xong ON tasks(done_at) WHERE done_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS t_don ON tasks(order_id) WHERE order_id IS NOT NULL;
DROP INDEX IF EXISTS o_khach;
CREATE INDEX IF NOT EXISTS o_khach2 ON orders(customer_id, status, cu, delivered, loai, total);
CREATE INDEX IF NOT EXISTS o_dau ON orders(customer_id, id) WHERE loai='Bán' AND status NOT IN('Hủy đơn','Hoàn hàng');
CREATE INDEX IF NOT EXISTS o_thu ON orders(paid_at, cu, status, pay, eta, total);
-- Đừng thêm chỉ mục rộng trên orders mở đầu bằng status: SQLite bỏ o_dong để dùng nó, báo cáo doanh số chậm hơn gấp đôi
CREATE INDEX IF NOT EXISTS o_dong ON orders(closed_at);
CREATE INDEX IF NOT EXISTS d_don ON don_dong(order_id);
DROP INDEX IF EXISTS d_ma;
CREATE INDEX IF NOT EXISTS d_ma2 ON don_dong(ma, order_id, tang);
CREATE INDEX IF NOT EXISTS o_tao ON orders(created);
CREATE INDEX IF NOT EXISTS o_trong ON orders(customer_id, nguon, status, total) WHERE hang='';
CREATE INDEX IF NOT EXISTS o_ngoai ON orders(ma_ngoai) WHERE ma_ngoai<>'';
CREATE INDEX IF NOT EXISTS o_vd ON orders(ma_vd) WHERE ma_vd<>'';
CREATE INDEX IF NOT EXISTS o_sdt ON orders(phone) WHERE nguon<>'';
CREATE UNIQUE INDEX IF NOT EXISTS o_ma ON orders(ma_gui) WHERE ma_gui IS NOT NULL;
-- Việc đã quá hạn mà bị dời ngày hoặc hủy thì nhớ là trễ, để báo cáo Đúng hẹn không bị đẹp lên nhờ dời ngày
CREATE TRIGGER IF NOT EXISTS t_tre_doi AFTER UPDATE OF due ON tasks WHEN NEW.due>OLD.due AND OLD.due<date('now','localtime') AND OLD.status<>'tam_dung'
  BEGIN UPDATE tasks SET tre=1 WHERE id=NEW.id; END;
CREATE TRIGGER IF NOT EXISTS t_tre_huy AFTER UPDATE OF status ON tasks WHEN NEW.status='huy' AND OLD.status='cho' AND OLD.due<date('now','localtime')
  BEGIN UPDATE tasks SET tre=1 WHERE id=NEW.id; END;
CREATE INDEX IF NOT EXISTS o_goc ON orders(goc_id) WHERE goc_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS o_cham ON orders(cham_id) WHERE cham_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS g_don ON xin_giam(don_id) WHERE don_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS i_c ON incidents(customer_id, status);
CREATE INDEX IF NOT EXISTS n_ngay ON nhat_ky(created);
CREATE INDEX IF NOT EXISTS n_nguoi ON nhat_ky(user_id, created);
CREATE INDEX IF NOT EXISTS s_ngay ON scores(call_date);
CREATE INDEX IF NOT EXISTS k_lan ON kiem_lan(luat, id);
"""

SCHEMA = _them_cot(SCHEMA)


class Loi(Exception):
    """Lỗi báo cho người dùng bằng tiếng Việt."""
    def __init__(self, msg, code=400, **them):
        super().__init__(msg)
        self.msg, self.code, self.them = msg, code, them  # them: ô trả kèm câu báo, ví dụ thieu=[tên ô còn trống]


class Tep:
    """Trả về để trình duyệt tải tệp."""
    def __init__(self, name, mime, data):
        self.name, self.mime, self.data, self.xem, self.ai = name, mime, data, False, ''  # xem=True: hiện trong trang, trình duyệt giữ lâu dài. ai: người xuất, máy chủ tự điền


ROUTES = {}
CHI_XEM = set()  # lệnh gửi lên chỉ để đọc: người không có quyền Thêm và sửa dữ liệu vẫn gọi được, quyền của màn vẫn kiểm như thường
NHO_CA = set()  # màn đọc nặng: nhớ nguyên câu trả lời theo người và bộ lọc, tới khi bảng nó đọc đổi
LON = {'/api/nhap/xem', '/api/nhap/luu'}  # lệnh nhận tệp tới 12 MB (lệnh khác tối đa 1 MB); phần riêng của dự án thêm đường của mình vào đây


def route(method, path, quyen=None, raw=False, nho_ca=False, chi_xem=False):
    """quyen='khoa' hoặc ('a','b') = cần một trong các quyền đó (xem quyen.py). raw=True = ctx.raw là bytes tệp tải lên.
    nho_ca=True = nhớ nguyên câu trả lời. Chỉ dùng khi kết quả chỉ tùy vào bảng dữ liệu, người xem, bộ lọc và ngày hôm nay (không tùy giờ phút, biến đang chạy, mạng).
    chi_xem=True = đường POST chỉ để đọc, người chỉ được xem vẫn gọi được. Không khai cho đường nào sửa dữ liệu của người dùng."""
    def deco(fn):
        if (method, path) in ROUTES:
            raise RuntimeError(f'Trùng đường dẫn {method} {path}')
        if du_an.DV and not quyen_dv.duoc_mo(path):  # dự án Dịch vụ không có API bán lẻ, gọi vào là 404
            return fn
        ROUTES[(method, path)] = (fn, (quyen,) if isinstance(quyen, str) else quyen, raw)
        if nho_ca:
            NHO_CA.add(path)
        if chi_xem:
            CHI_XEM.add(path)
        return fn
    return deco


class Ctx:
    def __init__(self, db, user, body, q, raw, ip, khoa=''):
        self.db, self.user, self.body, self.q, self.raw, self.ip, self.khoa = db, user, body, q, raw, ip, khoa  # khoa: dòng Authorization, chỉ đường mở tự kiểm khóa mới đọc

    def co(self, *khoa):
        """Người đang gọi có ít nhất một trong các quyền này."""
        return quyen.co(self.user, *khoa)


_db = None
NHO_MB, NHO_PHUT = 24, 30  # chỗ nhớ kết quả các màn: trần tổng, và bỏ kết quả ngần này phút không ai xem
DOC_CUNG_LUC = 3  # số yêu cầu chỉ đọc chạy cùng lúc. Đo với 30 người: nhiều hơn thì các luồng Python giành nhau, báo cáo chậm hẳn
_kho_doc, _luot_doc, _doi_doc = [], threading.BoundedSemaphore(DOC_CUNG_LUC), 0


class KetNoi(sqlite3.Connection):
    """Kết nối ghi: lưu cái gì thì sổ tính sẵn (san_so) cập nhật luôn trong cùng giao dịch."""
    def commit(self):
        if self.in_transaction:
            from . import san_so
            san_so.truoc_luu(self)
        super().commit()


class KetNoiDoc(sqlite3.Connection):
    """Kết nối chỉ đọc. Dòng nhật ký phát sinh trong lúc đọc được xếp vào cho_ghi, server.py ghi ngay sau đó bằng kết nối ghi."""
    cho_ghi = ()
    nguoi_mo = False  # server.py bật khi có người mở màn thật; lượt tính sẵn ngầm thì không, nên không được ghi chen
    chua_gop = False  # lượt này chưa gộp được mốc dồn, xem rules.quet và rules.bo_doi


NHO_KHAC = {}  # tên -> dict: chỗ nhớ tạm riêng của từng phần, khai vào đây thì nút Làm mới cache xóa được
NHIP = []  # hàm() chạy nền chừng 20 giây một lần, xem moi_nhip; việc tự xét đã tới lượt chưa và không được giữ khóa ghi lúc chờ mạng


def moi_nhip():
    """Vòng giữ RAM gọn (don_may.vong_gon) gọi hộ: việc nền ngắn của các phần, khỏi mỗi phần một luồng. Một việc hỏng không kéo việc khác."""
    for ham in NHIP:
        try:
            ham()
        except Exception:
            logging.exception('Việc nền %s', ham.__module__)


TU_SUA = {}  # {đầu câu cảnh báo: hàm tự kiểm, tự làm lại}, xem noi_bo.tu_sua
_dem_nho = [0, 0]  # lượt lấy lại từ bộ nhớ, lượt phải tính
def dong_goi(kq):
    """Kết quả trả về trình duyệt, dạng byte."""
    return json.dumps(kq, ensure_ascii=False, separators=(',', ':')).encode()


_nho_chung, _khoa_nho, _the_he = {}, threading.Lock(), [0]  # tên -> {khóa: (các bảng đã đọc kèm số phiên bản, kết quả)}, dùng chung cho mọi kết nối đọc
_so_nho, _nho_byte = OrderedDict(), [0]  # (tên, khóa) -> (số byte, lúc dùng cuối), cũ nhất đứng đầu; tổng số byte. Đọc, ghi khi giữ _khoa_nho


class DaCan(list):
    """Danh sách tự khai số byte ở nang. Dành cho danh sách mà nhiều dòng cùng trỏ vào một chỗ nhớ: cân từng dòng thì phần dùng chung bị đếm lặp."""
    nang = 0


def co_byte(o, _mau=24):
    """Ước lượng số byte một kết quả chiếm. Danh sách dài thì cân `_mau` phần tử rải đều rồi nhân lên, nên cỡ nào cũng dưới một phần nghìn giây."""
    if isinstance(o, DaCan) and o.nang:
        return o.nang
    if isinstance(o, dict):
        n, ds = len(o), islice(o.items(), 0, None, max(1, len(o) // _mau))
        can = [co_byte(k, _mau) + co_byte(v, _mau) for k, v in ds]
    elif isinstance(o, (list, tuple, set, frozenset)):
        n, can = len(o), [co_byte(v, _mau) for v in islice(o, 0, None, max(1, len(o) // _mau))]
    else:
        return sys.getsizeof(o)
    return sys.getsizeof(o) + (sum(can) * n // len(can) if can else 0)


def _bo_muc(ten, khoa):
    """Bỏ một kết quả đang nhớ. Gọi khi đang giữ _khoa_nho."""
    _nho_chung.get(ten, {}).pop(khoa, None)
    _nho_byte[0] -= _so_nho.pop((ten, khoa), (0,))[0]


def don_nho(phut=NHO_PHUT):
    """Bỏ kết quả quá lâu không ai xem. Trả số byte bớt được."""
    han, truoc = time.monotonic() - phut * 60, _nho_byte[0]
    with _khoa_nho:
        for k in [k for k, (_, luc) in _so_nho.items() if luc < han]:
            _bo_muc(*k)
    return truoc - _nho_byte[0]


# ---------- Dấu thay đổi của từng bảng ----------
# Mỗi bảng có một số đếm, trigger tăng khi dữ liệu đổi thật. Nhờ vậy tin nhắn mới tới liên tục không làm báo cáo đơn hàng phải tính lại.
def _bo_dau_bang(c):
    """Gỡ trigger đếm và trigger của sổ tính sẵn trước khi nâng cấp: SQLite không cho bỏ cột đang có trigger nhắc tới."""
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND (name LIKE 'nb!_%' ESCAPE '!' OR name LIKE 'so!_%' ESCAPE '!')").fetchall():
        c.execute(f'DROP TRIGGER "{t}"')


def _dat_dau_bang(c):
    c.execute('CREATE TABLE IF NOT EXISTS nhip_bang(bang TEXT PRIMARY KEY, so INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID')
    ds = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite!_%' ESCAPE '!' AND name NOT IN('nhip_bang','so_cho') AND sql NOT LIKE 'CREATE VIRTUAL%'")]
    c.execute('DELETE FROM nhip_bang WHERE bang NOT IN(SELECT value FROM json_each(?))', (json.dumps([b.lower() for b in ds]),))
    for b in ds:
        c.execute('INSERT OR IGNORE INTO nhip_bang(bang) VALUES(?)', (b.lower(),))
        cot = [r[1] for r in c.execute(f'PRAGMA table_info("{b}")')]
        khac = ' OR '.join(f'OLD."{k}" IS NOT NEW."{k}"' for k in cot)  # ghi đè đúng số cũ (đồng bộ hay làm vậy) thì không tính là đổi
        for duoi, luc in (('i', 'INSERT'), ('d', 'DELETE'), ('u', 'UPDATE')):
            c.execute(f"""CREATE TRIGGER "nb_{b}_{duoi}" AFTER {luc} ON "{b}" {f'WHEN {khac}' if duoi == 'u' else ''} BEGIN UPDATE nhip_bang SET so=so+1 WHERE bang='{b.lower()}'; END""")


def _so_bang(db):
    v = db.execute('PRAGMA data_version').fetchone()[0]
    if db.__dict__.get('so_bang', (None,))[0] != v:
        try:
            db.so_bang = v, dict(db.execute('SELECT bang,so FROM nhip_bang').fetchall())
        except sqlite3.OperationalError:  # tệp chưa qua mo_db thì coi như không theo dõi bảng nào
            db.so_bang = v, {}
    return db.so_bang[1]


def nho(db, ten, khoa, tinh, giu=1):
    """Kết quả tinh() của lượt trước nếu các bảng nó đã đọc chưa đổi từ đó. Mỗi tên giữ `giu` kết quả dùng gần nhất, mọi kết nối đọc dùng chung.
    Tự ghi lại tinh() đọc những bảng nào, không phải khai. Kết nối ghi không nhớ, vì nó thấy cả thay đổi chưa lưu.
    khoa phải gồm mọi thứ kết quả phụ thuộc, trừ dữ liệu trong bảng: người xem, bộ lọc, ngày hôm nay. Không sửa kết quả nhận về."""
    if not isinstance(db, KetNoiDoc):
        return tinh()
    so, khoa, dang = _so_bang(db), (_the_he[0], khoa), db.__dict__.setdefault('dang_tinh', [])
    with _khoa_nho:
        kho = _nho_chung.setdefault(ten, {})
        co = kho.get(khoa)
        dung = co is not None and all(so.get(b) == n for b, n in co[0])
        _dem_nho[not dung] += 1
        if dung:
            kho[khoa] = kho.pop(khoa)  # vừa dùng thì đưa xuống cuối, bỏ bớt từ đầu
            _so_nho[(ten, khoa)] = _so_nho[(ten, khoa)][0], time.monotonic()
            _so_nho.move_to_end((ten, khoa))
    if dung:
        for d in dang:
            d.update(b for b, _ in co[0])
        return co[1]
    da_doc = set()
    dang.append(da_doc)

    def ghi(viec, bang, *_):
        if viec == sqlite3.SQLITE_READ and bang:
            for d in dang:
                d.add(bang.lower())
        return sqlite3.SQLITE_OK
    db.set_authorizer(ghi)  # đặt lại là mọi câu lệnh giữ sẵn phải soạn lại, nên câu nào chạy cũng được ghi
    try:
        kq = tinh()
    finally:
        dang.pop()
        if not dang:
            db.set_authorizer(None)
    la = [b for b in da_doc if b not in so and not b.startswith('sqlite_')]  # tên tạm trong câu lệnh, hoặc bảng thật chưa được theo dõi
    if la and db.execute('SELECT 1 FROM sqlite_master WHERE lower(name) IN(SELECT value FROM json_each(?)) LIMIT 1', (json.dumps(la),)).fetchone():
        return kq  # không biết bảng đó đổi lúc nào thì không nhớ
    nang = co_byte(kq)
    with _khoa_nho:
        if khoa[0] == _the_he[0]:
            kho = _nho_chung.setdefault(ten, {})
            _bo_muc(ten, khoa)
            kho[khoa] = [(b, so[b]) for b in da_doc if b in so], kq
            _so_nho[(ten, khoa)] = nang, time.monotonic()
            _nho_byte[0] += nang
            while len(kho) > giu:
                _bo_muc(ten, next(iter(kho)))
            while _nho_byte[0] > NHO_MB << 20 and len(_so_nho) > 1:  # quá trần tổng: bỏ kết quả lâu không ai xem nhất, bất kể màn nào
                _bo_muc(*next(iter(_so_nho)))
    return kq


def doi_ngoai_bang():
    """Gọi khi thứ báo cáo dùng mà không nằm trong bảng vừa đổi (quy trình trong tệp cấu hình)."""
    with _khoa_nho:
        _the_he[0] += 1
        _nho_chung.clear()
        _so_nho.clear()
        _nho_byte[0] = 0


def _cot_thieu(c):
    """Các lệnh thêm cột còn thiếu so với SCHEMA. Rỗng nếu dữ liệu đã đúng bản."""
    m = sqlite3.connect(':memory:')
    m.executescript(SCHEMA)
    lenh = []
    for (b,) in m.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        co = {r[1] for r in c.execute(f'PRAGMA table_info({b})')}
        for _, ten, kieu, nn, md, _ in m.execute(f'PRAGMA table_info({b})').fetchall():
            if co and ten not in co:
                lenh.append(f"ALTER TABLE {b} ADD COLUMN {ten} {kieu}{' NOT NULL' if nn else ''}"
                            + (f' DEFAULT {md}' if md is not None else ''))
    m.close()
    return lenh


def mo_db(duong_dan):
    """Mở dữ liệu, tự nâng cấp nếu là bản cũ (sao lưu trước khi nâng cấp)."""
    os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
    from . import san_so
    if du_an.DV:
        from . import dich_vu, dv_danh_muc
    from . import media, tu_lam  # noqa: F401  khai bảng phòng Media, việc CRM làm thay
    san_so.nap()  # trước khi đọc SCHEMA: các phần này khai thêm bảng
    c = _noi(duong_dan)
    try:
        tot = c.execute('PRAGMA quick_check(1)').fetchone()[0] == 'ok'
    except sqlite3.DatabaseError:
        tot = False
    if not tot:
        raise SystemExit('Tệp dữ liệu bị hỏng. Hãy chạy KHOI-PHUC.bat để lấy lại bản sao lưu gần nhất')
    c.execute('PRAGMA journal_mode=WAL')
    m = du_an.du_lieu()
    for t in getattr(m, 'CAN_BANG', ()):  # phần của lõi có bảng mà chỉ mục, trigger của dự án dựa vào: nạp trước, để mở dữ liệu ngoài máy chủ cũng đủ bảng
        importlib.import_module('crm.' + t)
    con_du = san_so.con_du(c)
    _bo_dau_bang(c)
    truoc = getattr(m, 'can_truoc', lambda c: False)(c)  # dự án cần đổi tên, tách cột trước khi thêm cột mới
    lenh = _cot_thieu(c)
    if lenh or truoc:
        d = os.path.join(os.path.dirname(duong_dan), 'sao-luu')
        os.makedirs(d, exist_ok=True)
        b = sqlite3.connect(os.path.join(d, f"truoc-nang-cap-{dt.datetime.now():%Y-%m-%d-%H%M%S}.db"))
        c.backup(b)
        b.close()
    if truoc:
        m.truoc(c)
        lenh = _cot_thieu(c)
    c.executescript(SCHEMA)
    for x in lenh:
        c.execute(x)
    c.executescript(CHI_MUC + getattr(m, 'CHI_MUC', ''))
    san_so.dat_trigger(c, con_du and not truoc)  # từ đây ai sửa đơn, khách thì sổ biết
    quyen.tao_san(c)
    from . import hang
    hang.tao_san(c)
    from . import marketing, san_pham
    san_pham.tao_san(c)
    marketing.tao_san(c)
    if du_an.DV:
        dich_vu.tao_san(c)
        dv_danh_muc.tao_san(c)
    if hasattr(m, 'nang_cap'):
        m.nang_cap(c)
    san_so.mo(c)
    _dat_dau_bang(c)
    c.commit()
    _thong_ke(c)
    c.execute('PRAGMA shrink_memory')  # quick_check vừa kéo cả tệp dữ liệu vào bộ đệm của kết nối này, trả lại
    return c


def _noi(duong_dan, lop=KetNoi, bo_dem=8):
    """Mở một kết nối với bộ đệm tối đa bo_dem MB; mọi kết nối cộng lại còn bị chặn bởi trần chung theo cỡ dữ liệu (don_may.tran_dem).
    Chờ tối đa 15 giây nếu chương trình khác (khôi phục, sao lưu) đang giữ tệp."""
    c = sqlite3.connect(duong_dan, timeout=15, check_same_thread=False, factory=lop, cached_statements=100)
    c.row_factory = sqlite3.Row
    don_may.dat_tran_dem(c, don_may.tran_dem(duong_dan))
    c.execute(f'PRAGMA cache_size=-{bo_dem * 1024}')
    c.create_function('bo_dau', 1, bo_dau, deterministic=True)
    return c


def _thong_ke(c):
    """Cập nhật số liệu để SQLite chọn đúng chỉ mục. Chỉ đọc mẫu nên nhanh, bảng ít đổi thì tự bỏ qua."""
    c.execute('PRAGMA analysis_limit=1000')
    c.execute('PRAGMA optimize=0x10002')
    c.commit()


def db():
    global _db
    if _db is None:
        _db = mo_db(DB_PATH)
    return _db


def _tinh_so_cho():
    """Có nơi ghi mà không đi qua KetNoi.commit (công cụ ngoài, lần trước tính hỏng) thì tính nốt sổ trước khi đọc. Bình thường chỉ là một câu hỏi vào bảng trống."""
    with _khoa_nhip:
        try:
            cho = _ket_noi_nhip().execute('SELECT 1 FROM so_cho LIMIT 1').fetchone()
        except sqlite3.OperationalError:
            return
    if cho and LOCK.acquire(timeout=5):  # đang có việc ghi dài thì đọc số cũ, lượt sau tính
        try:
            if not db().in_transaction:
                db().execute('BEGIN IMMEDIATE')
                db().commit()
        finally:
            LOCK.release()


@contextmanager
def doc():
    """Mượn một kết nối chỉ đọc. Nhiều người đọc cùng lúc, không chờ người đang ghi; cả lượt thấy cùng một ảnh dữ liệu."""
    _tinh_so_cho()
    with _luot_doc:
        doi = _doi_doc
        try:
            c = _kho_doc.pop()
        except IndexError:
            c = _noi(DB_PATH, KetNoiDoc, 4)  # hệ điều hành đã giữ sẵn tệp dữ liệu trong RAM. Đo 27/12/2026: 16 MB không nhanh hơn mà nhân lên theo số kết nối
            c.execute('PRAGMA query_only=1')
        try:
            c.cho_ghi, c.nguoi_mo, c.chua_gop = [], False, False
            c.execute('BEGIN')
            yield c
            c.rollback()
        except BaseException:
            c.close()  # câu lệnh dở dang có thể còn giữ ảnh dữ liệu cũ: bỏ kết nối này
            raise
        if doi == _doi_doc:
            _kho_doc.append(c)
        else:
            c.close()


@contextmanager
def nha_doc(db):
    """API chỉ đọc nhả chỗ trong lúc chờ mạng (Facebook, AI), để vài lượt chờ không chặn cả dự án. Sau khối này db thấy ảnh dữ liệu mới."""
    if not isinstance(db, KetNoiDoc):
        with ngoai_khoa() if LOCK._is_owned() else nullcontext():
            yield
        return
    db.rollback()
    _luot_doc.release()
    try:
        yield
    finally:
        _luot_doc.acquire()
        db.execute('BEGIN')


def _ham_nho():
    """Mọi hàm có nhớ kết quả (lru_cache) của phần chung và phần riêng dự án."""
    return [f for ten, m in list(sys.modules.items()) if ten.split('.')[0] in ('crm', 'da') for f in list(vars(m).values()) if callable(getattr(f, 'cache_info', None)) and (f.cache_info().maxsize or 0) > 1]


_ngay_thu = ['']


def nghi_bot():
    """Gọi khi không ai dùng. Trả bộ đệm của các kết nối: đóng kết nối đọc, bộ đệm kết nối ghi về không. Lượt mở màn sau mất thêm vài phần nghìn giây để mở lại.
    Đêm (1 giờ tới 5 giờ) thì mỗi ngày một lần thu nhỏ tệp dữ liệu nếu nhiều chỗ trống."""
    don_nho()
    for f in _ham_nho():
        if f.cache_info().currsize > 5000 and not getattr(f, 'gon', False):
            f.cache_clear()
    while _kho_doc:
        try:
            _kho_doc.pop().close()
        except IndexError:
            break
    if _db is not None and LOCK.acquire(blocking=False):  # đang có người ghi thì thôi, lượt sau
        try:
            if not _db.in_transaction:
                _db.execute('PRAGMA shrink_memory')
        finally:
            LOCK.release()
    if _ngay_thu[0] != hom_nay() and 1 <= dt.datetime.now().hour < 5:
        _ngay_thu[0] = hom_nay()
        don_may.thu_nho(DB_PATH)


def bo_nho():
    ham = [f.cache_info() for f in {id(f): f for f in _ham_nho()}.values()]
    return dict(trung=_dem_nho[0], tinh=_dem_nho[1], nho_mb=round(_nho_byte[0] / 2**20, 1), nho_tran=NHO_MB, muc=sum(len(k) for k in list(_nho_chung.values())) + sum(len(k) for k in NHO_KHAC.values()),
                ham_trung=sum(h.hits for h in ham), ham_tinh=sum(h.misses for h in ham), ham_muc=sum(h.currsize for h in ham))


def xoa_nho():
    """Bỏ mọi thứ đang nhớ tạm, lượt sau tính lại từ dữ liệu gốc. Không đụng dữ liệu."""
    global _doi_doc
    doi_ngoai_bang()
    _doi_doc += 1  # kết nối đang cho mượn sẽ tự đóng khi trả
    while _kho_doc:
        try:
            _kho_doc.pop().close()
        except IndexError:
            break
    for k in NHO_KHAC.values():
        k.clear()
    for f in _ham_nho():
        f.cache_clear()


_nhip, _khoa_nhip = {}, threading.Lock()


def _ket_noi_nhip():
    c = _nhip.get(DB_PATH)
    if not c:
        c = _nhip[DB_PATH] = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=5)
    return c


def bao_duong():
    """Gọi vài giờ một lần. Mở lại các kết nối đọc để chúng dùng số liệu mới."""
    global _doi_doc
    with LOCK:
        _thong_ke(db())
        _doi_doc += 1
        while _kho_doc:
            _kho_doc.pop().close()


def ghi_kem(db, ds):
    """Ghi vài dòng [(lệnh, tham số)] nhân một lượt mở màn. Đang ở kết nối chỉ đọc thì xếp lại, server.py ghi ngay sau khi trả lời:
    ghi thẳng sẽ hỏng, máy chủ phải tính lại cả màn trong lúc giữ khóa ghi và mọi người khác đứng chờ."""
    if isinstance(db, KetNoiDoc):
        db.cho_ghi.extend(ds)
    else:
        for lenh, a in ds:
            db.execute(lenh, a)


def ghi_chen(db, lam, cho=.5):
    """Lượt đọc cần dọn vài dòng trước khi đếm: lam(kết nối ghi) chạy riêng, lưu xong thì db đọc ảnh dữ liệu mới. Không tính lại cả màn trong lúc giữ khóa ghi.
    Quá `cho` giây chưa tới lượt (có người đang lưu lâu) thì thôi, màn vẫn mở theo số đang có, lượt mở sau dọn tiếp. Trả True nếu đã lưu."""
    if not LOCK.acquire(timeout=cho):
        return False
    try:
        c = globals()['db']()
        try:
            c.execute(f'PRAGMA busy_timeout={int(cho * 1000)}')  # chương trình khác giữ tệp dữ liệu thì cũng chỉ chờ ngần ấy
            lam(c)
            c.commit()
        except BaseException as e:
            c.rollback()
            if isinstance(e, sqlite3.OperationalError) and 'locked' in str(e):
                return False
            raise
        finally:
            c.execute('PRAGMA busy_timeout=15000')  # như _noi
    finally:
        LOCK.release()
    db.rollback()
    db.execute('BEGIN')
    return True


def ghi_sau(ds):
    """Ghi các dòng nhật ký đã xếp trong một lượt đọc."""
    if ds:
        with LOCK:
            c = db()
            try:
                for lenh, a in ds:
                    c.execute(lenh, a)
                c.commit()
            except BaseException:
                c.rollback()
                raise


@contextmanager
def ngoai_khoa():
    """Nhả khóa trong lúc làm việc nặng (băm mật khẩu, đọc tệp). Chỉ dùng trong API và TRƯỚC khi ghi dữ liệu."""
    LOCK.release()
    try:
        yield
    finally:
        LOCK.acquire()


def nhat_ky(db, uid, viec, chi_tiet='', customer_id=None):
    d = dict(user_id=uid, viec=viec, chi_tiet=chi_tiet[:1000], customer_id=customer_id, created=bay_gio())
    if isinstance(db, KetNoiDoc):
        db.cho_ghi.append(('INSERT INTO nhat_ky(user_id,viec,chi_tiet,customer_id,created) VALUES(:user_id,:viec,:chi_tiet,:customer_id,:created)', d))
    else:
        chen(db, 'nhat_ky', d)


def rows(cur):
    return [dict(r) for r in cur]


def one(cur):
    r = cur.fetchone()
    return dict(r) if r else None


def chen(db, bang, d):
    """INSERT từ dict, trả id. Tên cột do code đặt, không lấy từ người dùng."""
    k = list(d)
    return db.execute(f"INSERT INTO {bang}({','.join(k)}) VALUES({','.join('?' * len(k))})", [d[x] for x in k]).lastrowid


def sua(db, bang, id_, d):
    if d:
        db.execute(f"UPDATE {bang} SET {','.join(k + '=?' for k in d)} WHERE id=?", [*d.values(), id_])


def hom_nay():
    return dt.date.today().isoformat()


def bay_gio():
    return dt.datetime.now().isoformat(timespec='seconds')


def ngay_vn(ngay):
    return '/'.join(reversed(ngay[:10].split('-')))


def tien(n):
    return f'{n:,}đ'.replace(',', '.')


def cong_ngay(ngay, n):
    return (dt.date.fromisoformat(ngay[:10]) + dt.timedelta(days=n)).isoformat()


def doc_ngay(s, ten='Ngày', bat_buoc=True):
    """Kiểm tra YYYY-MM-DD."""
    s = str(s or '').strip()[:10]
    if not s and not bat_buoc:
        return ''
    try:
        d = dt.date.fromisoformat(s)
        if not 2000 <= d.year <= 2100:
            raise ValueError
        return d.isoformat()
    except ValueError:
        raise Loi(f'{ten} chưa đúng')


def doc_gio(v):
    """'' hoặc 'HH:MM'."""
    v = str(v or '').strip()
    if v and not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', v):
        raise Loi('Giờ hẹn chưa đúng')
    return v


def doc_int(v, ten='Số', thap=0, cao=10**10):
    try:
        if isinstance(v, (bool, float)) and v != int(v):
            raise ValueError
        n = int(v) if isinstance(v, float) else int(str(v if v not in (None, '') else 0))
    except (ValueError, TypeError, OverflowError):
        raise Loi(f'{ten} phải là số nguyên')
    if not thap <= n <= cao:
        raise Loi(f'{ten} phải từ {thap:,} đến {cao:,}'.replace(',', '.'))
    return n


def chuoi(v, dai=2000):
    return str(v if v is not None else '').strip()[:dai]


def chuan_sdt(s):
    """'+84 912...' / 912345678 / '0912.345.678' -> '0912345678'. Sai thì trả ''."""
    d = re.sub(r'\D', '', str(s or '').split('.0')[0] if re.fullmatch(r'\d+\.0', str(s or '').strip()) else str(s or ''))
    if not d.isascii():  # chữ số toàn khổ: bỏ riêng chữ số đó thì thành số của người khác
        return ''
    if d.startswith('0084'):
        d = d[4:]
    elif d.startswith('84') and len(d) in (11, 12):
        d = d[2:]
    if len(d) == 11 and d[:4] in DAU_CU:
        d = DAU_CU[d[:4]] + d[4:]
    if len(d) == 9:
        if d[0] == '0':  # có số 0 đầu mà chỉ 9 số: thiếu một số
            return ''
        d = '0' + d
    elif len(d) == 10 and d[0] != '0':
        return ''
    return d if re.fullmatch(r'0\d{9}|02\d{9}', d) else ''


# Đầu số di động 11 số đổi sang 10 số từ 2018
DAU_CU = {'0120': '070', '0121': '079', '0122': '077', '0126': '076', '0128': '078', '0123': '083', '0124': '084', '0125': '085',
          '0127': '081', '0129': '082', '0162': '032', '0163': '033', '0164': '034', '0165': '035', '0166': '036', '0167': '037',
          '0168': '038', '0169': '039', '0186': '056', '0188': '058', '0199': '059'}


class _BangChu(dict):
    """{mã chữ: chữ thường đã bỏ dấu}, chữ nào gặp lần đầu thì tính rồi nhớ. Cả tiếng Việt chưa tới 200 mục."""
    def __missing__(self, c):
        v = self[c] = ''.join(x for x in unicodedata.normalize('NFD', chr(c)).lower() if not unicodedata.combining(x)).replace('đ', 'd')
        return v


_chu_thuong = _BangChu()


@lru_cache(8000)  # trước là 400 nghìn: tìm tin nhắn, dò địa chỉ một lượt là giữ cả câu chữ trong RAM mãi. Đổi chữ qua bảng nhanh gấp đôi nên không cần nhớ nhiều
def bo_dau(s):
    """'Nguyễn  Thị Đào' -> 'nguyen thi dao'."""
    s = str(s or '')
    return ' '.join((s.lower() if s.isascii() else s.translate(_chu_thuong)).split())


def bo_dau_cau(s):
    """Như bo_dau, bỏ thêm mọi dấu câu: 'Số ĐT (Zalo)' -> 'so dt zalo'. Để so tên cột, tên nhãn; tìm khách, tìm đơn thì dùng bo_dau."""
    return re.sub(r'[^a-z0-9]+', ' ', bo_dau(str(s))).strip()


def dk_tim(q, ten, sdt, ma=None):
    """Điều kiện tìm dùng chung: tên (không dấu), số điện thoại (mọi cách gõ), mã. Trả (SQL, tham số).
    ten, sdt: tên cột, hoặc mẫu có {} là chỗ đặt phép so, dùng khi tìm trong bảng tính sẵn (san_so) thay vì bỏ dấu từng dòng."""
    q = bo_dau(chuoi(q, 100))
    if not q:
        return '1=1', []
    dk, ts = [c.format('instr(ten,?)>0') if '{' in c else f'instr(bo_dau({c}),?)>0' for c in ten], [q] * len(ten)
    so = ''.join(ch for ch in q if ch in '0123456789')
    if so and not any(ch.isalpha() for ch in q):
        if q.startswith('+84') or so.startswith('0084'):
            so = '0' + so[2 if q.startswith('+84') else 4:].lstrip('0')
        du = chuan_sdt(so)
        if du and len(du) == (11 if du.startswith('02') else 10):  # gõ đủ số: tra thẳng theo chỉ mục
            return f"({' OR '.join(c.format('phone=?') if '{' in c else f'{c}=?' for c in sdt)})", [du] * len(sdt)
        if len(so) >= 2:
            dk += [c.format('instr(phone,?)>0') if '{' in c else f'instr({c},?)>0' for c in sdt]
            ts += [chuan_sdt(so) or so] * len(sdt)
        if ma and len(so) < 10:
            dk.append(f'{ma}=?')
            ts.append(int(so))
    return f"({' OR '.join(dk)})", ts


def phien_ban_cai_dat(db):
    """Đổi khi quản lý sửa cài đặt, phân quyền, hoặc đổi vai trò, khóa một người, để các máy đang mở tự tải lại."""
    vt = [list(r) for r in db.execute('SELECT id,ten,quyen FROM vai_tro ORDER BY id')]
    ng = [list(r) for r in db.execute('SELECT id,name,role,active,anh,gioi FROM users ORDER BY id')]
    sp = [list(r) for r in db.execute('SELECT * FROM san_pham ORDER BY ma')]
    return hashlib.md5(json.dumps([cai_dat(db), vt, ng, sp, du_an.KHAI], sort_keys=True).encode()).hexdigest()[:8]


def cai_dat(db):
    d = dict(CAI_DAT)
    for r in db.execute('SELECT key,value FROM settings'):
        if r['key'] in d:
            d[r['key']] = json.loads(r['value'])
    return d


def bam_mk(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + '$' + hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def dung_mk(pw, luu):
    return bool(luu) and secrets.compare_digest(bam_mk(pw, luu.split('$')[0]), luu)


@lru_cache(1)
def kich_ban():
    with open(KICH_BAN, encoding='utf-8') as f:
        return json.load(f)
