"""Bảng lương, phần soát trước khi trình và duyệt: dấu của từng dòng lúc trình, người có ngày làm trong tháng mà bảng công đã chốt chưa có.
Không tính tiền ở đây, chỉ so và báo. Dùng ở ns_luong.py và lúc lưu hồ sơ (ns_ho_so.py)."""
import hashlib
import json

from . import nen
from . import ns_bang_cong as BC
from . import ns_nen as N
from .nen import Loi, one, rows

THIEU_CONG = 'Chưa có trong bảng công đã chốt. Mở chốt công rồi chốt lại, hoặc ghi không tính lương tháng này'
SO_TIEN = ('chuan', 'cong', 't_luong', 't_pc', 't_them', 't_khoan', 'tong', 'thue', 'tam_ung', 'tru', 'thuc_linh', 'chi_phi')

SCHEMA = """
-- Người không tính lương của riêng một tháng vì bảng công đã chốt không có họ. Bỏ ghi thì bo=1, không xóa
CREATE TABLE IF NOT EXISTS luong_khong_tinh(thang TEXT NOT NULL, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), ly_do TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(thang, nv_id)) WITHOUT ROWID;
"""


def khoi_tao(d):
    d.executescript(SCHEMA)
    if 'dau' not in {r[1] for r in d.execute('PRAGMA table_info(luong_trinh)')}:
        d.execute("ALTER TABLE luong_trinh ADD COLUMN dau TEXT NOT NULL DEFAULT ''")  # trống: bảng trình trước bản có dấu, phải trình lại


# ---------- Dấu của từng dòng ----------
def _gon(v):
    return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def dau_dong(k):
    """Dấu của một dòng lương: đổi bất kỳ số nào hay khoản nào thì dấu khác. Nhập lại đúng khoản cũ thì dấu như cũ."""
    so = lambda v: f'{round(v, 4):g}' if isinstance(v, float) else str(v)
    return _gon([[so(k[c]) for c in SO_TIEN], so(k['bh']['tong']), sorted([i['loai'], i['ten'], i['tien']] for i in k['khoan'])])


def dau_bang(ds, khong_tinh=()):
    """{mã người: dấu}. Người ghi không tính lương cũng có dấu, để thêm bớt họ sau khi trình thì phải trình lại."""
    return {str(r['nv']['id']): dau_dong(r['k']) for r in ds if r['k']} | {f"kt{r['nv']}": _gon(r['ly_do']) for r in khong_tinh}


def dau_chung(dau):
    return _gon(dau)


def da_doi(cu, dau):
    """Mã những người khác với lúc trình. None: bảng trình từ trước bản có dấu, không so được."""
    if not cu:
        return None
    cu = json.loads(cu)
    return sorted({int(i.removeprefix('kt')) for i in cu.keys() | dau.keys() if cu.get(i) != dau.get(i)})


def cau_lech(doi):
    return ('Bảng lương này trình từ trước khi phần mềm ghi lại từng dòng lúc trình. Kế toán cần trình lại một lần' if doi is None
            else f'Bảng lương đã đổi ở {len(doi)} người sau khi trình. Kế toán cần trình lại')


def ten_nguoi(ids, nhieu=5):
    ids = ids[:nhieu]
    return [r[0] for r in N.db().execute(f"SELECT ten FROM nhan_vien WHERE id IN({','.join('?' * len(ids))}) ORDER BY id", ids)] if ids else []


# ---------- Người thiếu trong bảng công đã chốt ----------
def _ngoai(t, cong_chot):
    """Dòng nhân viên của người có ngày làm trong tháng mà bảng công đã chốt không có."""
    return [n for n in BC._nhan_vien(*N.dau_cuoi(t)) if str(n['id']) not in cong_chot['du_lieu']['nv']]


def thieu_cong(t, cong_chot, nv=0):
    """Người phải báo thiếu công ở bảng lương, bỏ người đã ghi không tính."""
    ds = [n for n in _ngoai(t, cong_chot) if not nv or n['id'] == nv]
    bo = {r[0] for r in N.db().execute('SELECT nv_id FROM luong_khong_tinh WHERE thang=? AND bo=0', (t,))} if ds else set()
    ds = [n for n in ds if n['id'] not in bo]
    return N.gon(ds, N.kiem_nhiem(*N.dau_cuoi(t))) if ds else []


def khong_tinh(t):
    """[{nv, ten, ly_do, boi}] đang được ghi không tính lương tháng t. Đã có lại trong bảng công thì không kể."""
    ds = rows(N.db().execute('SELECT k.nv_id nv,n.ten,k.ly_do,k.boi FROM luong_khong_tinh k JOIN nhan_vien n ON n.id=k.nv_id WHERE k.thang=? AND k.bo=0 ORDER BY n.ten,n.id', (t,)))
    c = BC._chot(t) if ds else None
    if not c:
        return []
    ngoai, ten = {n['id'] for n in _ngoai(t, c)}, BC._ten_tk()
    return [r | {'boi': ten.get(r['boi'], '')} for r in ds if r['nv'] in ngoai]


def ghi_khong_tinh(d, t, n, ly_do, boi, bo):
    """Gọi trong ghi(), sau khi biết lương tháng t chưa duyệt. Gửi lại hai lần vẫn một dòng."""
    if bo:
        if not d.execute('UPDATE luong_khong_tinh SET bo=1 WHERE thang=? AND nv_id=? AND bo=0', (t, n['id'])).rowcount:
            raise Loi('Người này không có ghi chú không tính lương ở tháng này', 404)
        return
    c = BC._chot(t)
    if not c:
        raise Loi(f'Công tháng {BC._thang_vn(t)} chưa chốt, người này vẫn được tính như thường')
    if n['id'] not in {i['id'] for i in _ngoai(t, c)}:
        raise Loi('Người này đã có trong bảng công đã chốt, hoặc không làm việc tháng này')
    d.execute('INSERT OR REPLACE INTO luong_khong_tinh(thang,nv_id,ly_do,boi,luc,bo) VALUES(?,?,?,?,?,0)', (t, n['id'], ly_do, boi, N.gio().isoformat()))


def ngay_thieu(n, ngay, lich):
    """Ngày làm theo hồ sơ hiện nay mà bảng công đã chốt không có, khi người đó đã có tên trong bảng. lich: {ngày: công theo ca}."""
    return [d for d, c in lich.items() if c and d not in ngay and N.dang_lam(n, d)]


def cau_ngay_thieu(ds):
    return f"{len(ds)} ngày làm từ {BC._ngay_vn(ds[0])} tới {BC._ngay_vn(ds[-1])} không có trong bảng công đã chốt nên chưa tính lương. Cần tính thì mở chốt công rồi chốt lại"


def nhac_chot(n):
    """Câu nhắc ngay lúc lưu hồ sơ: ngày vào làm rơi vào tháng đã chốt công. Trả danh sách câu, rỗng là không vướng."""
    d, ngoai, thieu, xong = N.db(), [], [], []
    for r in rows(d.execute('SELECT c.thang,c.du_lieu,l.thang duyet FROM chot c LEFT JOIN luong_chot l ON l.thang=c.thang WHERE c.thang BETWEEN ? AND ? ORDER BY c.thang', (n['ngay_vao'][:7], N.nay()[:7]))):
        tu, den = N.dau_cuoi(r['thang'])
        if n['nghi_viec'] and n['ngay_nghi'] and n['ngay_nghi'] < tu:
            continue
        co = json.loads(r['du_lieu']).get('nv', {}).get(str(n['id']))
        if co and not any(N.dang_lam(n, i) and i not in co['ngay'] for i in N.cac_ngay(tu, den)):
            continue
        (thieu if co else ngoai).append(BC._thang_vn(r['thang']))
        if r['duyet']:
            xong.append(BC._thang_vn(r['thang']))
    kq = []
    if ngoai:
        kq.append(f"Công tháng {', '.join(ngoai)} đã chốt khi chưa có {n['ten']}, nên bảng lương tháng đó thiếu công của người này. Nhờ Chủ hệ thống mở chốt công rồi chốt lại, hoặc Kế toán ghi không tính lương tháng đó")
    if thieu:
        kq.append(f"Công tháng {', '.join(thieu)} đã chốt theo ngày vào làm cũ, các ngày mới thêm chưa có công. Cần tính thì nhờ Chủ hệ thống mở chốt công rồi chốt lại")
    if xong:
        kq.append(f"Lương tháng {', '.join(xong)} đã duyệt, muốn tính thêm thì Giám đốc mở lại lương trước")
    return kq
