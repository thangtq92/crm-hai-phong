"""Nhân sự: hết ngày làm việc cuối thì tài khoản CRM tự khóa. Chủ dự án duyệt ngày 02/01/2027. Hợp đồng: NHAN-SU.md
Hai lớp: dang_khoa() chặn ở cửa vào và ở từng lượt gọi, đúng từ 0 giờ ngày kế tiếp dù vòng nền chạy trễ; nghi_khoa_nen.py khóa hẳn tài khoản, báo và nhắc khách.
Tệp này không nạp tai_khoan.py, vì tai_khoan.py gọi vào đây."""
import datetime as dt
import logging
import sqlite3

from . import nen
from . import ns_nen as N
from .nen import rows

CHO_CU = 24  # giờ từ lúc báo Chủ hệ thống tới lúc khóa, với người đã ghi nghỉ từ trước khi có tính năng này
SCHEMA = """
-- ngay: ngày làm cuối lúc đặt lịch, phải khớp hồ sơ mới có hiệu lực. tu: khóa từ lúc này. giu=1: không tự khóa, chờ Chủ hệ thống. bao: lúc báo không tự khóa được. xong: đã khóa và báo
CREATE TABLE IF NOT EXISTS nghi_khoa(nv_id INTEGER PRIMARY KEY REFERENCES nhan_vien(id), ngay TEXT NOT NULL, tu TEXT NOT NULL, boi INTEGER, giu INTEGER NOT NULL DEFAULT 0, bao TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS nk_cho ON nghi_khoa(tu) WHERE xong='';
"""
HIEU_LUC = "k.giu=0 AND k.tu<=? AND n.nghi_viec=1 AND n.ngay_nghi=k.ngay"


def khoi_tao():
    N.db().executescript(SCHEMA)


def luc():
    return N.gio().isoformat(timespec='seconds')


def sau(ngay):
    """0 giờ ngày kế tiếp."""
    return (dt.date.fromisoformat(ngay) + dt.timedelta(1)).isoformat() + 'T00:00:00'


def dat(d, nv_id, ngay, boi, giu=False, tu=''):
    """Đặt lịch khóa. Gọi trong N.ghi() của người gọi."""
    d.execute('INSERT OR REPLACE INTO nghi_khoa(nv_id,ngay,tu,boi,giu) VALUES(?,?,?,?,?)', (nv_id, ngay, tu or sau(ngay), boi, int(giu)))


def bo(d, nv_id):
    d.execute('DELETE FROM nghi_khoa WHERE nv_id=?', (nv_id,))


def het_han(uids=None):
    """Tập tài khoản đã qua lúc khóa, chưa xét luật còn một Chủ hệ thống."""
    dk, ts = (f" AND n.tai_khoan_id IN({','.join('?' * len(uids))})", list(uids)) if uids is not None else (' AND n.tai_khoan_id IS NOT NULL', [])
    return {r[0] for r in N.db().execute(f'SELECT n.tai_khoan_id FROM nghi_khoa k JOIN nhan_vien n ON n.id=k.nv_id WHERE {HIEU_LUC}{dk}', (luc(), *ts))}


def chu_khac(uid):
    """Còn Chủ hệ thống nào khác đang hoạt động và chưa hết ngày làm."""
    khac = [r[0] for r in nen.db().execute("SELECT id FROM tai_khoan WHERE vai_he_thong='chu' AND hoat_dong=1 AND id<>?", (uid,))]
    return bool(khac and set(khac) - het_han(khac))


def dang_khoa(u):
    """Tài khoản này đã hết ngày làm việc nên không được vào. Chủ hệ thống duy nhất thì không bao giờ khóa.
    Kho nhân sự hỏng thì không khóa cả công ty ở ngoài: ghi sổ lỗi, để vòng nền khóa sau."""
    try:
        return u['id'] in het_han([u['id']]) and (u['vai_he_thong'] != 'chu' or chu_khac(u['id']))
    except sqlite3.Error:
        logging.exception('Không xem được ngày nghỉ việc')
        return False


def da_nghi(uid):
    """Ngày làm cuối nếu hồ sơ nối với tài khoản này đã qua ngày đó, '' nếu không."""
    r = N.db().execute('SELECT ngay_nghi FROM nhan_vien WHERE tai_khoan_id=? AND nghi_viec=1 AND ngay_nghi<?', (uid, N.nay())).fetchone()
    return r[0] if r else ''


def chua_dat():
    """Người đã ghi nghỉ mà chưa có lịch khóa: ghi từ trước khi có tính năng này, hoặc dữ liệu vừa khôi phục."""
    return rows(N.db().execute("""SELECT n.id,n.ten,n.ma,n.ngay_nghi,n.tai_khoan_id FROM nhan_vien n WHERE n.nghi_viec=1 AND n.ngay_nghi<>'' AND n.tai_khoan_id IS NOT NULL
        AND NOT EXISTS(SELECT 1 FROM nghi_khoa k WHERE k.nv_id=n.id AND k.ngay=n.ngay_nghi) ORDER BY n.ngay_nghi,n.id LIMIT 200"""))


def toi_luc(n=20):
    """Các lịch khóa đã tới giờ mà chưa làm xong."""
    return rows(N.db().execute("""SELECT k.*,n.ten,n.ma,n.tai_khoan_id FROM nghi_khoa k JOIN nhan_vien n ON n.id=k.nv_id WHERE k.xong='' AND k.tu<=? AND n.nghi_viec=1 AND n.ngay_nghi=k.ngay
        AND n.tai_khoan_id IS NOT NULL ORDER BY k.bao,k.tu,k.nv_id LIMIT ?""", (luc(), n)))


def danh_dau(nv_id, ngay, cot):
    """cot: 'bao' hoặc 'xong'. Lịch vừa đổi sang ngày khác thì không đụng."""
    with N.ghi() as d:
        d.execute(f"UPDATE nghi_khoa SET {'xong' if cot == 'xong' else 'bao'}=? WHERE nv_id=? AND ngay=?", (luc(), nv_id, ngay))
