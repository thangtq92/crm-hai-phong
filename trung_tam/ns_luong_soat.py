"""Bảng lương, phần soát trước khi trình và duyệt: người có ngày làm trong tháng mà bảng công đã chốt chưa có.
Không tính tiền ở đây, chỉ so và báo. Dùng ở ns_luong.py và lúc lưu hồ sơ (ns_ho_so.py)."""
import json

from . import nen
from . import ns_bang_cong as BC
from . import ns_nen as N
from .nen import Loi, one, rows

THIEU_CONG = 'Chưa có trong bảng công đã chốt. Mở chốt công rồi chốt lại, hoặc ghi không tính lương tháng này'
TEN_KHOAN = {'hoa_hong': 'hoa hồng', 'thuong': 'thưởng', 'cong': 'cộng khác', 'cong_mien': 'cộng không tính thuế', 'tam_ung': 'tạm ứng', 'tru': 'trừ khác'}  # đủ loại của ns_luong.KHOAN
DANG_GHI = 'k.thang=? AND k.bo=0 AND NOT EXISTS(SELECT 1 FROM khoan_luong x WHERE x.thang=k.thang AND x.nv_id=k.nv_id AND x.bo=0)'  # còn khoản thì không coi là đã ghi: tiền không được rơi mất

SCHEMA = """
-- Người không tính lương của riêng một tháng vì bảng công đã chốt không có họ. Bỏ ghi thì bo=1, không xóa
CREATE TABLE IF NOT EXISTS luong_khong_tinh(thang TEXT NOT NULL, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), ly_do TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(thang, nv_id)) WITHOUT ROWID;
"""


def khoi_tao(d):
    d.executescript(SCHEMA)


def de_so(ds, bo_qua=()):
    """Các dòng đưa vào dấu lúc trình (ns_luong_luat.py): thêm người ghi không tính lương, để thêm bớt họ sau khi trình thì phải trình lại.
    Bỏ them[].luong, ô chỉ để ghi phép nhân, để bảng đã trình ở bản 15.0 không bị coi là đã đổi."""
    return [r | {'k': r['k'] | {'them': [{i: v for i, v in o.items() if i != 'luong'} for o in r['k']['them']]}} if r['k'] else r for r in ds] \
        + [{'nv': {'id': r['nv'], 'ten': r['ten']}, 'k': {'khong_tinh': r['ly_do'], 'khoan': []}} for r in bo_qua]


# ---------- Người thiếu trong bảng công đã chốt ----------
def _ngoai(t, cong_chot):
    """Dòng nhân viên của người có ngày làm trong tháng mà bảng công đã chốt không có."""
    return [n for n in BC._nhan_vien(*N.dau_cuoi(t)) if str(n['id']) not in cong_chot['du_lieu']['nv']]


def thieu_cong(t, cong_chot, nv=0):
    """Người phải báo thiếu công ở bảng lương, bỏ người đã ghi không tính và không còn khoản nào."""
    ds = [n for n in _ngoai(t, cong_chot) if not nv or n['id'] == nv]
    bo = {r[0] for r in N.db().execute(f'SELECT k.nv_id FROM luong_khong_tinh k WHERE {DANG_GHI}', (t,))} if ds else set()
    ds = [n for n in ds if n['id'] not in bo]
    return N.gon(ds, N.kiem_nhiem(*N.dau_cuoi(t))) if ds else []


def khong_tinh(t):
    """[{nv, ten, ly_do, boi, ma, phong, phong_id, kiem}] đang được ghi không tính lương tháng t. Đã có lại trong bảng công thì không kể."""
    ds = rows(N.db().execute(f'SELECT k.nv_id nv,n.ten,k.ly_do,k.boi FROM luong_khong_tinh k JOIN nhan_vien n ON n.id=k.nv_id WHERE {DANG_GHI} ORDER BY n.ten,n.id', (t,)))
    c = BC._chot(t) if ds else None
    if not c:
        return []
    co, ten = {r['nv'] for r in ds}, BC._ten_tk()
    gon = {g['id']: {'ma': g['ma'], 'phong': g['phong'], 'phong_id': g['phong_id'], 'kiem': N.chu_kiem(g)} for g in N.gon([n for n in _ngoai(t, c) if n['id'] in co], N.kiem_nhiem(*N.dau_cuoi(t)))}
    return [r | {'boi': ten.get(r['boi'], '')} | gon[r['nv']] for r in ds if r['nv'] in gon]


def con_khoan(t, nv):
    """Các khoản thưởng, tạm ứng... của một người trong tháng, chưa bỏ."""
    return rows(N.db().execute('SELECT id,loai,ten,tien FROM khoan_luong WHERE thang=? AND nv_id=? AND bo=0 ORDER BY id', (t, nv)))


def _cau_khoan(ds):
    loai = [r['loai'] for r in ds]
    return ', '.join(f'{loai.count(i)} khoản {TEN_KHOAN[i]}' for i in dict.fromkeys(loai))


def roi_khoan(t, ids, ho_so, khoan):
    """Dòng chặn trình cho người còn khoản trong tháng mà bảng lương không có họ: thêm khoản xong mới đổi ngày vào làm hay ngày nghỉ. Không báo thì tiền mất khỏi bảng mà không ai biết."""
    ds = N.gon([ho_so[i] for i in sorted(ids)], N.kiem_nhiem(*N.dau_cuoi(t))) if ids else []
    return [{'nv': g, 'k': None, 'canh_bao': [], 'roi_khoan': 1, 'chan': [f"Còn {_cau_khoan(khoan[g['id']])} nhưng tháng này không thuộc thời gian làm việc. Sửa ngày vào làm, ngày nghỉ việc hoặc bỏ khoản"]} for g in ds]


def chan_khoan(t, nv):
    """Gọi trong ghi(), trước khi thêm khoản: người đã ghi không tính lương thì khoản mới sẽ không được trả."""
    if any(r['nv'] == nv for r in khong_tinh(t)):
        raise Loi(f'Người này đang được ghi không tính lương tháng {BC._thang_vn(t)}, khoản thêm vào sẽ không được trả. Bỏ ghi đó trước rồi thêm khoản')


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
    if khoan := con_khoan(t, n['id']):
        raise Loi(f"Người này còn {_cau_khoan(khoan)} trong tháng. Bỏ {'khoản đó' if len(khoan) == 1 else 'các khoản đó'} rồi ghi lại, hoặc tính lương cho họ bằng cách mở chốt công rồi chốt lại")
    d.execute('INSERT OR REPLACE INTO luong_khong_tinh(thang,nv_id,ly_do,boi,luc,bo) VALUES(?,?,?,?,?,0)', (t, n['id'], ly_do, boi, N.gio().isoformat()))


def ngay_thieu(n, ngay, lich):
    """Ngày làm theo hồ sơ hiện nay mà bảng công đã chốt không có, khi người đó đã có tên trong bảng. lich: {ngày: công theo ca}."""
    return [d for d, c in lich.items() if c and d not in ngay and N.dang_lam(n, d)]


def cau_ngay_thieu(ds):
    return f"{len(ds)} ngày làm từ {BC._ngay_vn(ds[0])} tới {BC._ngay_vn(ds[-1])} không có trong bảng công đã chốt nên chưa tính lương. Cần tính thì mở chốt công rồi chốt lại"


def chua_tinh(ds):
    """[{nv, ten, ngay: số ngày, cau}] của người có ngày làm chưa tính lương, để hiện ở đầu Bảng lương và trong hộp trình, duyệt."""
    return [{'nv': r['nv']['id'], 'ten': r['nv']['ten'], **r['ngay_thieu']} for r in ds if r.get('ngay_thieu')]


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
