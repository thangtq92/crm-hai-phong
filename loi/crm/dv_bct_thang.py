"""Báo cáo tháng gửi khách của dự án Dịch vụ, chia theo tuần. Luật an toàn, sửa, duyệt, giữ nguyên văn: dv_bct.py, cùng bảng dv_bct (cột tuan là YYYY-MM).

Tuần thuộc tháng chứa thứ Năm của nó, nên một việc chỉ nằm trong một báo cáo tháng. Báo cáo tuần trích phần của tuần đó từ đây, xem dv_bct.trich().
CRM không tự gửi thư. Người dùng mở thư soạn sẵn, tự gửi, rồi ghi lại là đã gửi. Địa chỉ nhận do người dùng nhập, chỉ người lập kế hoạch thấy."""
import hashlib
import json
import re

from . import core, dv_bct as R, dv_mkt as M, nhan
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_bc_thu(email TEXT PRIMARY KEY, loai TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', thu_tu INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_bct_gui(bct_id INTEGER NOT NULL, lan INTEGER NOT NULL, ngay TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL, PRIMARY KEY(bct_id, lan)) WITHOUT ROWID;
"""
EMAIL = re.compile(r"[a-z0-9._%+-]{1,64}@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}")
NHAN = 30  # số địa chỉ tối đa của mỗi ô


def cac_tuan(thang):
    """Các thứ Hai của những tuần thuộc tháng này."""
    tu = R.dv_suc._tuan(thang + '-01')[0]
    ds = [cong_ngay(tu, 7 * i) for i in range(6)]
    return [t for t in ds if R.thang_cua(t) == thang]


def _ten_tuan(tu):
    return f'Tuần {R._ngay(tu)} đến {R._ngay(cong_ngay(tu, 6))}'


def phan(thang, nd=None):
    goc = {p[0]: p for p in R.PHAN}
    ds = [goc['mo'], goc['so']]
    for t in cac_tuan(thang):
        ds += [(f'xong_{t}', f'{_ten_tuan(t)}: việc đã xong', 6000, 'Mỗi dòng một việc'), (f'bai_{t}', f'{_ten_tuan(t)}: bài đã đăng', 6000, 'Mỗi dòng một bài')]
    return [*ds, goc['cho'], ('toi', 'Kế hoạch tháng tới', 6000, 'Tới hết tháng sau'), goc['nhan']]


def soan(db, thang):
    """Tuần chưa tới thì để trống, không ghi "chưa có" vì chưa biết."""
    nay, tuan, ds = hom_nay(), cac_tuan(thang), {}
    for t in tuan:
        ds |= {f'{k}_{t}': v for k, v in (R.viec_tuan(db, t) if t <= nay else {'xong': [], 'bai': []}).items()}
    cuoi = cong_ngay(tuan[-1], 6)
    sau = cac_tuan(R.thang_cua(cong_ngay(tuan[-1], 7)))[-1]
    ds |= {'so': list(R._chi_so(db, thang)), 'cho': R.cho_khach(db), 'toi': R.sap_toi(db, max(cong_ngay(cuoi, 1), nay), cong_ngay(sau, 6))}
    return R._che(db, R.ghep(ds, {k: R.TRONG[k] for k in ('so', 'cho', 'toi')} | {f'xong_{t}': R.TRONG['xong'] for t in tuan if t <= nay}))


def _ten(thang):
    return f'tháng {int(thang[5:])}/{thang[:4]}'


R.KY['thang'] = dict(soan=lambda db, thang, hop: soan(db, thang), phan=phan, ten=_ten, viet=lambda db, thang, lay, nd: R.viet_khoi(f'Báo cáo {_ten(thang)}', lay, nd, phan(thang)))


# ---------- Đọc, soạn ----------
def _thang(v):
    t = doc_ngay((v if isinstance(v, str) and v else hom_nay()[:7]) + '-01', 'Tháng')[:7]
    if t > hom_nay()[:7]:
        raise Loi('Tháng này chưa tới')
    return t


def xem(x, thang):
    """Như dv_bct.xem, thêm thang, da_gui, và thu {to, cc}, thu_dau cho người lập kế hoạch."""
    t = _thang(thang)
    return kem_thu(x, {'thang': t, 'nay': hom_nay(), 'tuan': cac_tuan(t)} | R.xem_ky(x, t), f'[{nhan.TEN}] Báo cáo {_ten(t)}')


def kem_thu(x, kq, tieu):
    """Thêm phần gửi thư vào một báo cáo. tieu: đầu tiêu đề thư."""
    kq['da_gui'] = rows(x.db.execute('SELECT lan,ngay,boi FROM dv_bct_gui WHERE bct_id=? ORDER BY lan DESC', (kq['bc']['id'],))) if kq['bc'] else []
    if x.co('hm_giao'):
        kq |= {'thu': (ds := thu(x.db)), 'thu_dau': dau_thu(ds), 'tieu_de': f"{tieu}, {R.du_an.D['ten']}"}
    return kq


def tao(x, b):
    return R.tao_ky(x, _thang(b.get('thang')))


# ---------- Thư ----------
def thu(db):
    ds = rows(db.execute('SELECT email,loai,ten FROM dv_bc_thu ORDER BY thu_tu'))
    return {k: [dict(ten=r['ten'], email=r['email']) for r in ds if r['loai'] == k] for k in ('to', 'cc')}


def dau_thu(ds):
    """Dấu của danh sách đang có, để biết người khác đã sửa từ lúc mở."""
    return hashlib.sha256(json.dumps(ds, ensure_ascii=False).encode()).hexdigest()[:16]


def _doc_thu(v, ten_o):
    """Mỗi dòng một người: 'Tên: địa chỉ', 'Tên <địa chỉ>' hoặc chỉ địa chỉ."""
    ra = {}
    for d in chuoi(v, 6000).split('\n'):
        if not (d := d.strip(' ,;')):
            continue
        tach = re.search(r'[^\s<>:;,()]+@[^\s<>;,()]+', d)
        e = tach[0].lower() if tach else ''
        if not EMAIL.fullmatch(e) or '@' in d.replace(tach[0], '', 1):
            raise Loi(f'{ten_o}: "{d[:60]}" chưa đúng dạng email. Mỗi dòng một địa chỉ')
        ra.setdefault(e, d.replace(tach[0], '').strip(' <>:;,()-')[:80])
    if len(ra) > NHAN:
        raise Loi(f'{ten_o} tối đa {NHAN} địa chỉ')
    return ra


def luu_thu(x, b):
    """{to, cc, dau?}: chữ, mỗi dòng một người. dau: thu_dau của danh sách đang mở, lệch thì 409, không đè lên bản người khác vừa lưu. Trùng ở cả hai ô thì chỉ giữ ở ô Tới."""
    to, cc = _doc_thu(b.get('to'), 'Tới'), _doc_thu(b.get('cc'), 'Đồng gửi')
    dang, moi = thu(x.db), {'to': [dict(ten=t, email=e) for e, t in to.items()], 'cc': [dict(ten=t, email=e) for e, t in cc.items() if e not in to]}
    if dang == moi:  # đúng danh sách đang có: coi như đã lưu
        return
    if 'dau' in b and b['dau'] != dau_thu(dang):
        raise Loi('Danh sách nhận vừa được người khác sửa. Mở lại để xem bản mới', 409)
    x.db.execute('DELETE FROM dv_bc_thu')
    for i, (e, ten, loai) in enumerate((r['email'], r['ten'], k) for k in ('to', 'cc') for r in moi[k]):
        chen(x.db, 'dv_bc_thu', dict(email=e, loai=loai, ten=ten, thu_tu=i))
    core.nhat_ky(x.db, x.user['id'], 'Sửa danh sách nhận báo cáo tháng', f'{len(to)} người nhận, {len(cc)} đồng gửi')


def da_gui(x, b):
    """{id, lan, ngay}: ghi lại là người dùng đã tự gửi bản duyệt này."""
    bc = R.mo(x, b.get('id'))
    if R.loai_ky(bc['tuan']) == 'tuan':
        raise Loi('Chỉ báo cáo tháng, quý, năm, cả hợp đồng mới ghi đã gửi')
    lan, ngay = doc_int(b.get('lan'), 'Lần duyệt'), doc_ngay(b.get('ngay') or hom_nay(), 'Ngày gửi')
    ban = R.ban(x.db, bc['id'], lan)
    if ngay > hom_nay() or ngay < ban['luc'][:10]:
        raise Loi('Ngày gửi phải từ ngày duyệt tới hôm nay')
    if x.db.execute('SELECT 1 FROM dv_bct_gui WHERE bct_id=? AND lan=?', (bc['id'], lan)).fetchone():
        raise Loi('Bản này đã ghi là đã gửi rồi', 409)
    chen(x.db, 'dv_bct_gui', dict(bct_id=bc['id'], lan=lan, ngay=ngay, boi=x.user['id'], luc=bay_gio()))
    M.nk(x.db, 'bct', bc['id'], x.user['id'], f'Đã gửi khách bản duyệt lần {lan}', ngay_vn(ngay))
