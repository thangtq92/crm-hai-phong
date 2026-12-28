"""Hợp tác hai bên của dự án Dịch vụ: bảng dữ liệu và hàm dùng chung cho người phía khách, yêu cầu (dv_yc.py), hợp đồng và điều khoản (dv_hd.py), chỉ số nhiều kỳ (dv_ky.py), cổng đối tác (dv_cong.py).

Hai bên: 'hp' là công ty mình, 'khach' là doanh nghiệp thuê. Người phía khách nằm ở dv_dt, KHÔNG phải users: họ không đăng nhập được vào dự án, chỉ vào cổng đối tác.
chia=1: khách thấy ở cổng đối tác. Mặc định 0, phải bấm chia từng mục. Mọi thứ trả cho khách đi qua dv_cong.py, nơi khai rõ từng cột được trả."""
import datetime as dt

from . import core, dv_mkt as M
from .core import Loi, bay_gio, chen, chuoi, doc_int, one, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_dt(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, chuc TEXT NOT NULL DEFAULT '', vai TEXT NOT NULL DEFAULT 'xem', phan TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL,
  bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_ph(hm_id INTEGER NOT NULL, loai TEXT NOT NULL, ai INTEGER NOT NULL, PRIMARY KEY(hm_id, loai, ai)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_yc(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', nhom TEXT NOT NULL DEFAULT '', mong TEXT NOT NULL DEFAULT '', hen TEXT NOT NULL DEFAULT '', uu INTEGER NOT NULL DEFAULT 0,
  dt_id INTEGER, xl_id INTEGER, tt INTEGER NOT NULL DEFAULT 0, pham_vi TEXT NOT NULL DEFAULT '', dk_id INTEGER, hm_id INTEGER, tra_loi TEXT NOT NULL DEFAULT '', tra_han TEXT NOT NULL DEFAULT '', tra_luc TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_hd(id INTEGER PRIMARY KEY, loai TEXT NOT NULL DEFAULT 'hd', cha_id INTEGER, so TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL, ky TEXT NOT NULL DEFAULT '', tu TEXT NOT NULL DEFAULT '', den TEXT NOT NULL DEFAULT '',
  bao_truoc INTEGER NOT NULL DEFAULT 30, tt INTEGER NOT NULL DEFAULT 0, tien INTEGER, link TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', lam_id INTEGER, chia INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_dk(id INTEGER PRIMARY KEY, hd_id INTEGER NOT NULL, so TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', nhom TEXT NOT NULL DEFAULT 'khac', ben TEXT NOT NULL DEFAULT 'hp', lam_id INTEGER, dt_id INTEGER,
  chu_ky TEXT NOT NULL DEFAULT '', han TEXT NOT NULL DEFAULT '', sl REAL, don_vi TEXT NOT NULL DEFAULT '', thay_id INTEGER, chia INTEGER NOT NULL DEFAULT 0, thu_tu INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_dk_ky(dk_id INTEGER NOT NULL, ky TEXT NOT NULL, giao REAL, nhan REAL, bang TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER, dt_id INTEGER, luc TEXT NOT NULL, nhan_luc TEXT NOT NULL DEFAULT '', PRIMARY KEY(dk_id, ky)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_dot(id INTEGER PRIMARY KEY, hd_id INTEGER NOT NULL, ten TEXT NOT NULL, tien INTEGER, han TEXT NOT NULL DEFAULT '', can TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_cs(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, loai TEXT NOT NULL DEFAULT 'muc_tieu', cong_thuc TEXT NOT NULL DEFAULT '', nguon TEXT NOT NULL DEFAULT '', ben TEXT NOT NULL DEFAULT 'hp', dk_id INTEGER, chia INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_cs_muc(cs_id INTEGER NOT NULL, ky TEXT NOT NULL, muc REAL NOT NULL, boi INTEGER, luc TEXT NOT NULL, PRIMARY KEY(cs_id, ky)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS dvyc_tt ON dv_yc(bo, tt, id);
CREATE INDEX IF NOT EXISTS dvhd_cha ON dv_hd(cha_id, id);
CREATE INDEX IF NOT EXISTS dvdk_hd ON dv_dk(hd_id, bo, thu_tu);
CREATE INDEX IF NOT EXISTS dvdo_hd ON dv_dot(hd_id, han);
CREATE INDEX IF NOT EXISTS dvph_ai ON dv_ph(loai, ai);
"""
core.CHI_MUC += """
CREATE INDEX IF NOT EXISTS dvh_dtlam ON dv_hm(dt_lam) WHERE dt_lam IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvh_dtduyet ON dv_hm(dt_duyet) WHERE dt_duyet IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvh_dk ON dv_hm(dk_id) WHERE dk_id IS NOT NULL;
"""
M.BANG |= {'dt': ('dv_dt', 'người phía khách'), 'yc': ('dv_yc', 'yêu cầu'), 'hd': ('dv_hd', 'hợp đồng'), 'dk': ('dv_dk', 'điều khoản'), 'dot': ('dv_dot', 'đợt thanh toán'), 'cs': ('dv_cs', 'chỉ số')}

BEN = ('hp', 'khach')
# Vai phía khách: (tên, giải thích, được duyệt, được làm việc và gửi yêu cầu)
VAI = {'quyet': ('Người quyết định', 'Duyệt mọi hạng mục chia cho khách, xem hợp đồng', 1, 1), 'dau_moi': ('Đầu mối', 'Gửi yêu cầu, duyệt, phân việc phía khách', 1, 1),
       'duyet': ('Người duyệt chuyên môn', 'Chỉ duyệt hạng mục có tên mình', 1, 0), 'lam': ('Đội nội bộ của khách', 'Làm việc được giao, gửi yêu cầu', 0, 1), 'xem': ('Chỉ xem', 'Xem phần đã chia, không bấm được gì', 0, 0)}
# Kỳ: tuần ISO 2026-W52, tháng 2026-12, quý 2026-Q4, năm 2026
CHU_KY = {'': 'Một lần', 'tuan': 'Hằng tuần', 'thang': 'Hằng tháng', 'quy': 'Hằng quý', 'nam': 'Hằng năm'}


def ma_ky(loai, ngay):
    """Kỳ chứa ngày này. Kỳ '' là việc một lần, mã 'mot'."""
    d = dt.date.fromisoformat(ngay)
    if loai == 'tuan':
        y, w, _ = d.isocalendar()
        return f'{y}-W{w:02d}'
    return {'thang': f'{d:%Y-%m}', 'quy': f'{d.year}-Q{(d.month + 2) // 3}', 'nam': str(d.year), '': 'mot'}[loai]


def khoang(ky):
    """(ngày đầu, ngày cuối) của một mã kỳ. Mã sai thì ném Loi."""
    try:
        if '-W' in ky:
            a = dt.date.fromisocalendar(int(ky[:4]), int(ky[6:]), 1)
            b = a + dt.timedelta(6)
        elif '-Q' in ky:
            q = int(ky[6:])
            a = dt.date(int(ky[:4]), q * 3 - 2, 1)
            b = (dt.date(a.year + 1, 1, 1) if q == 4 else dt.date(a.year, q * 3 + 1, 1)) - dt.timedelta(1)
        elif len(ky) == 7:
            a = dt.date.fromisoformat(ky + '-01')
            b = (a.replace(day=28) + dt.timedelta(4)).replace(day=1) - dt.timedelta(1)
        elif len(ky) == 4:
            a, b = dt.date(int(ky), 1, 1), dt.date(int(ky), 12, 31)
        else:
            raise ValueError
        if ky != ma_ky('tuan' if '-W' in ky else 'quy' if '-Q' in ky else 'thang' if len(ky) == 7 else 'nam', a.isoformat()):
            raise ValueError
    except (TypeError, ValueError, AttributeError):
        raise Loi('Kỳ không hợp lệ') from None
    return a.isoformat(), b.isoformat()


def ten_ky(ky):
    if ky == 'mot':
        return 'Một lần'
    if '-W' in ky:
        a, b = khoang(ky)
        return f'Tuần {int(ky[6:])} ({a[8:]}/{a[5:7]} đến {b[8:]}/{b[5:7]})'
    return f'Quý {ky[6:]}/{ky[:4]}' if '-Q' in ky else f'Tháng {int(ky[5:])}/{ky[:4]}' if len(ky) == 7 else f'Năm {ky}'


# ---------- Người phía khách ----------
def ds_dt(db):
    """Mọi người phía khách còn dùng, để chọn người làm, người duyệt và hiện tên."""
    return rows(db.execute('SELECT id,ten,chuc,vai,phan,updated FROM dv_dt WHERE bo=0 ORDER BY ten,id LIMIT 200'))


def doc_dt(db, v, ten, cu=None, can=None):
    """Mã người phía khách, hoặc None. can: 2 phải duyệt được, 3 phải làm được (vị trí trong VAI)."""
    i = doc_int(v, ten) or None
    if i and i != cu:
        r = one(db.execute('SELECT vai FROM dv_dt WHERE id=? AND bo=0', (i,)))
        if not r:
            raise Loi(f'{ten} không còn trong danh sách phía khách, chọn người khác')
        if can and not VAI[r['vai']][can]:
            raise Loi(f'{ten} đang là "{VAI[r["vai"]][0]}", chưa {"duyệt" if can == 2 else "nhận việc"} được. Đổi vai của họ trước')
    return i


def luu_dt(db, user, b):
    cu = M.lay(db, 'dt', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Người này')
    d = dict(ten=chuoi(b.get('ten'), 80), chuc=chuoi(b.get('chuc'), 80), vai=M.doc_chon(b.get('vai') or 'xem', VAI, 'Vai trò'), phan=chuoi(b.get('phan'), 200))
    if not d['ten']:
        raise Loi('Nhập tên người phía khách')
    if not cu and db.execute('SELECT COUNT(*) FROM dv_dt WHERE bo=0').fetchone()[0] >= 200:
        raise Loi('Tối đa 200 người phía khách')
    core.nhat_ky(db, user['id'], 'Sửa người phía khách' if cu else 'Thêm người phía khách', f"{d['ten']}, {VAI[d['vai']][0]}")
    return M.ghi(db, 'dt', cu, d, user['id'])


def bo_dt(x):
    """Bỏ một người phía khách: việc đang chờ họ về chưa có người, cổng đối tác hết vào được ngay vì mọi lượt đọc đều kiểm bo=0."""
    r = M.bo(x, 'dt')
    for cot in ('dt_lam', 'dt_duyet'):
        x.db.execute(f'UPDATE dv_hm SET {cot}=NULL,updated=?,v=(SELECT COALESCE(MAX(v),0)+1 FROM dv_hm) WHERE {cot}=? AND tt<3', (bay_gio(), r['id']))
    x.db.execute("DELETE FROM dv_ph WHERE loai='dt' AND ai=?", (r['id'],))
    x.db.execute('UPDATE dv_dk SET dt_id=NULL WHERE dt_id=?', (r['id'],))


def chung(db, hm, viec, nd='', link='', uid=None, dt_id=None):
    """Ghi một dòng lịch sử mà cả hai bên cùng thấy."""
    chen(db, 'dv_buoc', dict(hm_id=hm, user_id=uid, viec=viec, nd=nd, link=link, luc=bay_gio(), chung=1, dt_id=dt_id))
