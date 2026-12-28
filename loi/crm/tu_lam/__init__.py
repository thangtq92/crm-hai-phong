"""Khung việc CRM làm thay người (TL-00 trong TU-LAM-THAY.md): sổ các việc, bảng dữ liệu, nút tắt, hàng rào việc cấm.

Cách gắn một việc, có ví dụ chép được: loi/TU-LAM.md. Mỗi tệp cạnh đây khai một việc (tự nạp, tên bắt đầu bằng _ thì bỏ qua).
Việc riêng một dự án: du_an/<ma>/tu_lam.py, dùng `from crm.tu_lam import viec`.
- _chay.py: soạn đề xuất, đọc lại trạng thái, chạy, quét.
- _xem.py: danh sách đề xuất, ai thấy dòng nào.
- _do.py: số đo, điều kiện nâng mức, tự hạ mức, đo phút làm tay.
"""
import importlib
import logging
import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from types import SimpleNamespace

from .. import core, du_an, quyen as q_
from ..core import bay_gio

# Loại việc được phép khai. Hai loại liên hệ khách bắt buộc có hàm khach để khung kiểm khách có chặn liên hệ không
LOAI = {'giao_viec': 'Giao việc', 'giao_goi': 'Giao gọi khách', 'gui_tin': 'Gửi tin cho khách', 'doi_buoc': 'Chuyển bước', 'bao_cao': 'Báo cáo',
        'soan_phieu': 'Soạn phiếu', 'quang_cao': 'Quảng cáo', 'ghi_so': 'Ghi chú, chấm điểm'}
LIEN_HE = ('giao_goi', 'gui_tin')
CAM = {'giam_gia': 'giảm giá', 'tra_tien': 'trả tiền', 'doi_luong': 'đổi lương', 'xoa_du_lieu': 'xóa dữ liệu', 'doi_quyen': 'đổi quyền'}
# Bảng, cột việc tự làm không được ghi dù người hay máy bấm chạy: (bảng, cột), cột * là cả bảng. Dự án có bảng riêng về tiền, quyền thì thêm vào đây
CAM_GHI = {(b, '*'): vi for vi, ds in {'đổi quyền': ('users', 'vai_tro', 'sessions', 'settings'), 'giảm giá': ('xin_giam', 'uu_dai', 'san_pham'), 'đổi mức tự làm': ('tu_lam_viec', 'tu_lam_dx', 'tu_lam_gio')}.items() for b in ds}
CAM_GHI |= {('orders', c): 'giảm giá' for c in ('discount', 'uu_dai', 'uu_dai_ct', 'subtotal', 'ship', 'total')} | {('don_dong', c): 'giảm giá' for c in ('gia', 'tang')}
CAM_GHI |= {('orders', 'paid_at'): 'trả tiền', ('don_pos', 'da_tra'): 'trả tiền', ('don_pos', 'cod'): 'trả tiền', ('orders', 'duyet_boi'): 'giảm giá'}
CAM_THEM = {'orders': 'giảm giá', 'don_dong': 'giảm giá'}  # thêm dòng mới thì không biết được giá trong đó có bị giảm hay không
TAT_CA = '*'  # dòng của nút tắt tất cả trong tu_lam_viec
SO, HONG = {}, []  # mã việc -> mô tả việc, theo thứ tự khai; tên các tệp chưa nạp được

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS tu_lam_viec(ma TEXT PRIMARY KEY, muc INTEGER NOT NULL DEFAULT 1, muc_tu TEXT NOT NULL DEFAULT '', tat INTEGER NOT NULL DEFAULT 0,
  tat_boi INTEGER, tat_luc TEXT NOT NULL DEFAULT '', ha_luc TEXT NOT NULL DEFAULT '', ha_ly_do TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS tu_lam_dx(id INTEGER PRIMARY KEY, viec TEXT NOT NULL, doi_tuong TEXT NOT NULL, dot TEXT NOT NULL, customer_id INTEGER, giao INTEGER,
  ten TEXT NOT NULL DEFAULT '', can_cu TEXT NOT NULL DEFAULT '', mo_ta TEXT NOT NULL DEFAULT '', lam TEXT NOT NULL DEFAULT '{}', lam_sua TEXT NOT NULL DEFAULT '', duong TEXT NOT NULL DEFAULT '',
  dau TEXT NOT NULL DEFAULT '', muc INTEGER NOT NULL DEFAULT 1, kq TEXT NOT NULL DEFAULT 'cho', nguoi INTEGER, tao TEXT NOT NULL, luc TEXT NOT NULL DEFAULT '', lan_soan INTEGER NOT NULL DEFAULT 1,
  ly_do TEXT NOT NULL DEFAULT '', sai INTEGER NOT NULL DEFAULT 0, sai_ly_do TEXT NOT NULL DEFAULT '', sai_boi INTEGER, hoan INTEGER NOT NULL DEFAULT 0,
  tay INTEGER NOT NULL DEFAULT 0, phut REAL, UNIQUE(viec, doi_tuong, dot));
CREATE INDEX IF NOT EXISTS tl_kq ON tu_lam_dx(viec, kq, luc);
CREATE INDEX IF NOT EXISTS tl_giao ON tu_lam_dx(giao, kq);
CREATE INDEX IF NOT EXISTS tl_kh ON tu_lam_dx(customer_id) WHERE customer_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS tu_lam_gio(id INTEGER PRIMARY KEY, viec TEXT NOT NULL, nguoi INTEGER NOT NULL, bat_dau TEXT NOT NULL, phut REAL);
CREATE INDEX IF NOT EXISTS tl_gio ON tu_lam_gio(viec, phut);
CREATE TRIGGER IF NOT EXISTS tl_xoa_khach AFTER DELETE ON customers BEGIN
  UPDATE tu_lam_dx SET ten='Khách đã xóa', can_cu='', mo_ta='', lam='{}', lam_sua='', duong='', ly_do='', sai_ly_do='', customer_id=NULL, doi_tuong='xoa:' || id,
    kq=CASE WHEN kq IN('cho','dang','hong') THEN 'het' ELSE kq END WHERE customer_id=OLD.id; END;
"""


def viec(ma, ten, loai, *, trang_thai, soan, chay, tim=None, khach=None, khung=None, gui=None, hoan=None, sua='', dot=None, quyen='', toi_da=1):
    """Khai một việc. Khai sai thì hỏng ngay lúc nạp. Nghĩa từng phần: loi/TU-LAM.md."""
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,39}', ma) or ma in SO:
        raise ValueError(f'Mã việc "{ma}" bị trùng, hoặc không phải chữ thường, số, gạch dưới')
    if loai in CAM:
        raise ValueError(f'Việc {ma}: CRM không bao giờ tự {CAM[loai]}')
    if loai not in LOAI:
        raise ValueError(f'Việc {ma}: loại "{loai}" không có')
    if loai in LIEN_HE and not khach:
        raise ValueError(f'Việc {ma} liên hệ khách thì phải có hàm khach để kiểm khách chặn liên hệ')
    if toi_da not in (1, 2, 3) or (toi_da > 1 and not (khung and tim)) or (toi_da > 2 and not hoan):
        raise ValueError(f'Việc {ma}: tối đa mức 2 phải có khung và tim, mức 3 phải có thêm hoan')
    if quyen and quyen not in q_.TEN:
        raise ValueError(f'Việc {ma}: quyền "{quyen}" không có')
    SO[ma] = SimpleNamespace(ma=ma, ten=ten, loai=loai, trang_thai=trang_thai, soan=soan, chay=chay, tim=tim, khach=khach, khung=khung, gui=gui, hoan=hoan, sua=sua, dot=dot, quyen=quyen, toi_da=toi_da)


_khoa_nap, _da_nap = threading.Lock(), []


def nap():
    """Nạp mọi tệp khai việc, một lần. Tệp hỏng thì các việc khác vẫn chạy, màn ghi rõ tệp nào hỏng."""
    with _khoa_nap:
        if _da_nap:
            return
        tep = sorted(f[:-3] for f in os.listdir(os.path.dirname(__file__)) if f.endswith('.py') and not f.startswith('_'))
        for ten, lam in [*((t, lambda t=t: importlib.import_module(f'{__name__}.{t}')) for t in tep), ('rieng', lambda: du_an._nap('tu_lam'))]:
            try:
                lam()
            except Exception as e:  # noqa: BLE001
                HONG.append(ten)
                ghi_hong('nạp ' + ten, e)
        _da_nap.append(1)


def ghi_hong(ten, e):
    """Chỉ ghi loại lỗi và chỗ hỏng: câu lỗi có thể chứa dữ liệu khách."""
    tb = e.__traceback__
    while tb and tb.tb_next:
        tb = tb.tb_next
    logging.warning('Việc tự làm, %s hỏng: %s ở %s:%s', ten, type(e).__name__, os.path.basename(tb.tb_frame.f_code.co_filename) if tb else '', tb.tb_lineno if tb else 0)


# ---------- Nút tắt, mức ----------
def tat(db, ma):
    """Việc này đang tắt, do nút của nó hoặc nút tắt tất cả."""
    return db.execute('SELECT 1 FROM tu_lam_viec WHERE ma IN(?,?) AND tat=1', (ma, TAT_CA)).fetchone() is not None


def muc(db, v):
    r = db.execute('SELECT muc FROM tu_lam_viec WHERE ma=?', (v.ma,)).fetchone()
    return min(r[0], v.toi_da) if r else 1


def co_dong(db, ma):
    """Tạo dòng của việc nếu chưa có. Ngày ở mức 1 tính từ đề xuất đầu tiên."""
    db.execute('INSERT OR IGNORE INTO tu_lam_viec(ma,muc_tu) VALUES(?,?)', (ma, bay_gio()))


# ---------- Hàng rào ----------
class CamLam(Exception):
    """Việc đụng vào phần CRM không bao giờ được tự làm."""


_XOA = {getattr(sqlite3, 'SQLITE_' + k): 'xóa dữ liệu' for k in ('DELETE', 'DROP_TABLE', 'DROP_INDEX', 'DROP_TRIGGER', 'DROP_VIEW', 'ALTER_TABLE', 'ATTACH', 'DETACH')}


@contextmanager
def rao(db, chi_doc=False):
    """Trong khối này, câu lệnh xóa hoặc ghi vào chỗ cấm bị SQLite từ chối; chi_doc thì ghi gì cũng bị từ chối. Hàm của việc có nuốt lỗi thì ra khỏi khối vẫn báo."""
    pham = []

    def xet(lenh, bang, cot, _csdl, trong_trigger):
        if trong_trigger:  # sổ tính sẵn, đếm thay đổi của phần mềm
            return sqlite3.SQLITE_OK
        b, vi = str(bang or '').lower(), None
        if chi_doc and lenh in (sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE):
            vi = 'ghi trong lúc xem xét'
        elif lenh == sqlite3.SQLITE_INSERT:
            vi = CAM_GHI.get((b, '*')) or CAM_THEM.get(b)
        elif lenh == sqlite3.SQLITE_UPDATE:
            vi = CAM_GHI.get((b, '*')) or CAM_GHI.get((b, str(cot or '').lower()))
        elif lenh == sqlite3.SQLITE_TRANSACTION:
            vi = 'tự lưu giữa chừng'
        elif lenh == sqlite3.SQLITE_PRAGMA and cot is not None:
            vi = 'đổi cách chạy của dữ liệu'
        else:
            vi = _XOA.get(lenh)
        if vi:
            pham.append(vi)
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    db.set_authorizer(xet)
    try:
        yield
    except sqlite3.Error:
        if not pham:
            raise
    finally:
        db.set_authorizer(None)
    if pham:
        raise CamLam(f'Đã chặn: CRM không được tự {pham[0]}')


def duoc(u, v):
    """Người này có quyền làm việc v. Phạm vi từng dòng xét thêm ở _xem.loc."""
    return not v.quyen or q_.co(u, v.quyen)


from ._chay import vong_lap  # noqa: E402,F401  server.py mở luồng nền
