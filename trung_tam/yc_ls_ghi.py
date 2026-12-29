"""Ghi lại từng lần một yêu cầu đổi ngăn ở thẻ Duyệt việc: ai, lúc nào, từ ngăn nào sang ngăn nào. Đọc ở yc_lich_su.py.

Ghi trong cùng lần ghi với việc đổi ngăn (d là kết nối đang mở của ghi()) nên hai bên không lệch nhau. Không chép câu chữ của yêu cầu: xóa yêu cầu là chữ mất hẳn, lịch sử chỉ còn mã."""
from . import nen

THEM = ''  # tu rỗng: vừa thêm vào, hoặc (cu=1) không rõ ngăn trước
COT = 'khoa,muc_id,nguon,tu,den,boi,luc,cu'


def khoi_tao():
    nen.db().executescript("""
CREATE TABLE IF NOT EXISTS yc_ls(
  id INTEGER PRIMARY KEY, khoa TEXT NOT NULL, muc_id INTEGER NOT NULL, nguon TEXT NOT NULL DEFAULT '', tu TEXT NOT NULL DEFAULT '', den TEXT NOT NULL,
  boi INTEGER, luc TEXT NOT NULL, cu INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS yc_ls_luc ON yc_ls(luc, id);
CREATE INDEX IF NOT EXISTS yc_ls_khoa ON yc_ls(khoa, id);""")


def ghi_doi(d, ds, den, uid, luc):
    """ds: các dòng yc_muc trước khi đổi (id, khoa, nguon, tt). Bấm lại đúng ngăn đang ở thì không ghi, trừ lấy lại lệnh gửi Claude."""
    d.executemany(f'INSERT INTO yc_ls({COT}) VALUES(?,?,?,?,?,?,?,0)', [(r['khoa'], r['id'], r['nguon'], r['tt'], den, uid, luc) for r in ds if r['tt'] != den or den == 'gui'])
