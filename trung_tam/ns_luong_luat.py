"""Nhân sự, mảng 5: hai phần luật của bảng lương, không có đường gọi. Hợp đồng: NHAN-SU.md
1. Làm thêm vào ngày lễ trùng ngày nghỉ tuần: mặc định tính như ngày nghỉ (cách đang chạy). Kế toán xác nhận thì tính mức ngày lễ đang khai (tl_le), từ tháng họ chọn, không chạm tháng đã duyệt lương.
2. Dấu nội dung từng người lúc trình: đổi bất kỳ ai, kể cả khi tổng cả công ty không đổi, thì phải trình lại."""
import hashlib
import json

from . import nen
from . import ns_nen as N
from .nen import Loi, one

LE_TRUNG_NGHI = 'le_trung_nghi'
SCHEMA = """
-- Luật chỉ áp dụng khi có người xác nhận. Có dòng = đã xác nhận, tính từ tháng tu. Bỏ xác nhận thì xóa dòng, ai bấm lúc nào còn ở nhật ký
CREATE TABLE IF NOT EXISTS luat_luong(ma TEXT PRIMARY KEY, tu TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL) WITHOUT ROWID;
"""


def khoi_tao():
    d = N.db()
    d.executescript(SCHEMA)
    if 'dau' not in {r['name'] for r in d.execute('PRAGMA table_info(luong_trinh)')}:
        d.execute("ALTER TABLE luong_trinh ADD COLUMN dau TEXT NOT NULL DEFAULT ''")


# ---------- Ngày lễ trùng ngày nghỉ tuần ----------
# Tháng từng duyệt, kể cả đã mở lại để sửa: vẫn tính là đã duyệt, luật mới không lùi về đó
DA_DUYET = '(SELECT thang FROM luong_chot UNION SELECT thang FROM luong_chot_cu)'


def _vn(t):
    return f'{t[5:]}/{t[:4]}'


def _dong():
    return one(N.db().execute('SELECT * FROM luat_luong WHERE ma=?', (LE_TRUNG_NGHI,)))


def ap_dung(t):
    """1 nếu tháng t tính làm thêm ngày lễ trùng ngày nghỉ theo mức ngày lễ."""
    r = _dong()
    return int(bool(r) and r['tu'] <= t)


XA = 12  # tháng, chọn trước xa nhất


def _cong_thang(t, n):
    y, m = divmod(int(t[:4]) * 12 + int(t[5:]) - 1 + n, 12)
    return f'{y}-{m + 1:02d}'


def khoang(dau):
    """(sớm nhất, mặc định, muộn nhất) của tháng bắt đầu áp dụng. Sớm nhất là tháng sau tháng đã duyệt lương gần nhất, chưa duyệt tháng nào thì là tháng dau.
    Mặc định là tháng đang chạy, trừ khi lương tháng này đã duyệt."""
    t = N.db().execute(f'SELECT MAX(thang) FROM {DA_DUYET}').fetchone()[0]
    nay, som = N.nay()[:7], _cong_thang(t, 1) if t else dau
    return som, max(nay, som), _cong_thang(max(nay, som), XA)


def trang_thai(dau):
    """{xac_nhan, tu, boi, luc, ap_tu, som_nhat, muon_nhat}: ap_tu là tháng chọn sẵn nếu xác nhận lúc này."""
    r, (som, chon, muon) = _dong(), khoang(dau)
    ten = r and nen.db().execute('SELECT ten FROM tai_khoan WHERE id=?', (r['boi'],)).fetchone()
    return {'xac_nhan': bool(r), 'tu': r['tu'] if r else '', 'boi': ten[0] if ten else '', 'luc': r['luc'] if r else '', 'ap_tu': chon, 'som_nhat': som, 'muon_nhat': muon}


def dat(uid, co, dau, tu=''):
    """Xác nhận từ tháng tu (trống là tháng đang chạy) hoặc bỏ xác nhận. Trả tháng bắt đầu áp dụng, '' nếu không có gì đổi."""
    with N.ghi() as d:
        r = _dong()
        if bool(r) == co:
            return ''
        if co:
            som, chon, muon = khoang(dau)
            tu = tu or chon
            if tu < som:
                raise Loi(f'Lương tới hết tháng {_vn(_cong_thang(som, -1))} đã duyệt. Chọn từ tháng {_vn(som)} trở đi' if som != dau else f'Chọn từ tháng {_vn(som)} trở đi')
            if tu > muon:
                raise Loi(f'Tháng áp dụng xa nhất là {_vn(muon)}')
            d.execute('INSERT INTO luat_luong VALUES(?,?,?,?)', (LE_TRUNG_NGHI, tu, uid, N.gio().isoformat()))
            return tu
        t = d.execute(f'SELECT MAX(thang) FROM {DA_DUYET} WHERE thang>=?', (r['tu'],)).fetchone()[0]
        if t:
            raise Loi(f'Lương tháng {t[5:]}/{t[:4]} đã duyệt theo mức này nên không bỏ xác nhận được')
        d.execute('DELETE FROM luat_luong WHERE ma=?', (LE_TRUNG_NGHI,))
        return r['tu']


def trung(k):
    """Ngày công này là ngày lễ rơi vào ngày nghỉ theo ca."""
    return k['tt'] == 'nghi' and bool(k.get('le'))


def he_so(k, qd):
    """Phần trăm tiền làm thêm của một ngày công."""
    if k['tt'] == 'le' or trung(k) and qd.get(LE_TRUNG_NGHI):
        return qd['tl_le']
    return qd['tl_nghi'] if k['tt'] == 'nghi' else qd['tl_thuong']


# ---------- Dấu nội dung bảng đã trình ----------
def _bam(v):
    return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]


def dau_nguoi(ds):
    """{id nhân viên: dấu của cả phiếu lương}. Bỏ mã dòng của khoản: nhập lại đúng khoản cũ thì nội dung không đổi."""
    return {str(r['nv']['id']): _bam(r['k'] and r['k'] | {'khoan': [{i: v for i, v in k.items() if i != 'id'} for k in r['k']['khoan']]}) for r in ds}


def dau_bang(ds):
    """Một dấu cho cả bảng, để biết người bấm có đang nhìn đúng bảng này không."""
    return _bam(dau_nguoi(ds))


def so_dau(luu, ds):
    """(đã có dấu chưa, [tên người khác với lúc trình]). luu: chữ trong cột dau.
    Bảng trình từ bản CRM cũ không có dấu thì không biết ai đã đổi: nơi gọi phải coi như đã đổi."""
    try:
        cu = json.loads(luu)
    except ValueError:
        cu = None
    if not isinstance(cu, dict):
        return False, []
    moi = dau_nguoi(ds)
    mat = [int(i) for i in cu if i not in moi and i.isdigit()]
    roi = [r[0] for r in N.db().execute('SELECT ten FROM nhan_vien WHERE id IN(SELECT value FROM json_each(?)) ORDER BY id', (json.dumps(mat),))] if mat else []
    return True, [r['nv']['ten'] for r in ds if cu.get(str(r['nv']['id'])) != moi[str(r['nv']['id'])]] + roi
