"""Điểm, thứ hạng và bậc nhân sự. Máy tự tính từ ns_diem_tc.py, quản lý rà và chỉnh có lý do, Chủ hệ thống chốt tháng, nhân viên xem phiếu điểm và gửi đề nghị xem lại.
Không ai tự chấm mình. Điểm chỉ để nhìn lại và phát triển: không tự trừ công, không tự đổi lương. Lên bậc là máy gợi ý, Chủ hệ thống quyết; máy không bao giờ tự hạ bậc.
Tháng đã chốt giữ nguyên bản chụp, đổi trọng số về sau không làm đổi điểm cũ."""
import json
import os
import time

from . import nen, ns_diem_tc
from . import ns_nen as N
from .nen import Loi, one, rows
from .ns_diem_cai import cai, tieu_chi

DU_PHAN, DU_GOC = .6, .4  # phần trọng số phải có số mới xếp hạng: trên các mặt công ty có dữ liệu, và trên cả bộ tiêu chí
NHO = 0 if os.environ.get('HP_NS_KIEM') == '1' else 120  # giây giữ kết quả tính
XEP = ('Xuất sắc', 'Tốt', 'Khá', 'Đạt', 'Cần kèm')
SCHEMA = """
-- tc: khóa tiêu chí. Tiêu chí máy đo: diem là số cộng trừ. Tiêu chí tự thêm: diem là điểm quản lý chấm
CREATE TABLE IF NOT EXISTS dg_chinh(thang TEXT NOT NULL, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), tc TEXT NOT NULL, diem REAL NOT NULL, ly_do TEXT NOT NULL DEFAULT '', boi INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(thang, nv_id, tc)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dg_phieu(thang TEXT NOT NULL, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), nx TEXT NOT NULL DEFAULT '', nx_boi INTEGER, nx_luc TEXT NOT NULL DEFAULT '', hoi TEXT NOT NULL DEFAULT '', hoi_luc TEXT NOT NULL DEFAULT '',
  tra TEXT NOT NULL DEFAULT '', tra_boi INTEGER, tra_luc TEXT NOT NULL DEFAULT '', PRIMARY KEY(thang, nv_id)) WITHOUT ROWID;
-- du_lieu: bản chụp cả tháng, kèm trọng số lúc chốt. mo: lúc mở chốt, trống là đang chốt. Không xóa dòng cũ
CREATE TABLE IF NOT EXISTS dg_chot(id INTEGER PRIMARY KEY, thang TEXT NOT NULL, luc TEXT NOT NULL, boi INTEGER NOT NULL, du_lieu TEXT NOT NULL, mo TEXT NOT NULL DEFAULT '', mo_boi INTEGER, mo_ly_do TEXT NOT NULL DEFAULT '');
CREATE UNIQUE INDEX IF NOT EXISTS dg_chot_mot ON dg_chot(thang) WHERE mo='';
CREATE TABLE IF NOT EXISTS dg_bac(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), bac INTEGER NOT NULL, tu TEXT NOT NULL, ly_do TEXT NOT NULL DEFAULT '', boi INTEGER NOT NULL, luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS dg_bac_nv ON dg_bac(nv_id, id);
"""
_nho, _lan = {}, [0]


def khoi_tao():
    N.db().executescript(SCHEMA)
    if not N.cai_dat()['dg_tu']:
        N.dat_cai('dg_tu', N.nay()[:7])  # nhắc rà, nhắc chốt chỉ từ tháng bật tính năng


def xoa_nho():
    _lan[0] += 1  # lượt đang tính dở biết số đã đổi, không cất bản cũ
    _nho.clear()


N.KHI_DOI_CONG.append(xoa_nho)


def luc():
    return N.gio().isoformat(timespec='seconds')


def thang_sau(t, n=1):
    y, m = divmod(int(t[:4]) * 12 + int(t[5:]) - 1 + n, 12)
    return f'{y}-{m + 1:02d}'


# ---------- Tính ----------
def nguoi(tu, den, bo=()):
    """Người được chấm trong khoảng ngày: nhân viên thật, có tài khoản, không phải cộng tác viên, không phải Chủ hệ thống, không phải nhân sự AI."""
    that = {r[0] for r in nen.db().execute("SELECT id FROM tai_khoan WHERE ai='' AND vai_he_thong<>'chu'")}
    ds = rows(N.db().execute("SELECT * FROM nhan_vien WHERE tai_khoan_id IS NOT NULL AND loai<>'ctv' AND ngay_vao<=? AND NOT(nghi_viec=1 AND ngay_nghi<>'' AND ngay_nghi<?) ORDER BY ten,id", (den, tu)))
    return [n for n in ds if n['tai_khoan_id'] in that and n['id'] not in bo]


def xep(diem, muc):
    return next((i for i, m in enumerate(muc) if diem >= m), 4)


def _tong(tc, ds):
    """(điểm tổng hoặc None, phần trọng số đã có số). Tiêu chí chưa có số thì bỏ ra, chia lại trọng số cho phần còn lại."""
    co = [(t['ts'], tc[t['ma']]['diem']) for t in ds if tc[t['ma']]['diem'] is not None]
    het, phan = sum(t['ts'] for t in ds), sum(a for a, _ in co)
    return (round(sum(a * b for a, b in co) / phan, 1) if phan else None), phan / het if het else 0


def tinh(t):
    c, (tu, den) = cai(), N.dau_cuoi(t)
    nv = nguoi(tu, den, set(c['bo']))
    may, ds_tc = ns_diem_tc.do(nv, t, c['moc']), tieu_chi(c)
    chinh = {(r['nv_id'], r['tc']): r for r in rows(N.db().execute('SELECT * FROM dg_chinh WHERE thang=?', (t,)))}
    trong = {k['ma'] for k in ds_tc if not any((chinh.get((n['id'], k['ma'])) if k['tay'] else may.get(n['id'], {}).get(k['ma'], (None,))[0] is not None) for n in nv)}  # cả công ty chưa có số: không kéo ai xuống dưới mức đủ
    dung = [k for k in ds_tc if k['ma'] not in trong]
    nen_ts = sum(k['ts'] for k in dung) / (sum(k['ts'] for k in ds_tc) or 1)
    gon = {g['id']: g for g in N.gon(nv)}
    ds = []
    for n in nv:
        tc = {}
        for k in ds_tc:
            d, chu = may.get(n['id'], {}).get(k['ma'], (None, 'Tháng này chưa chấm')) if not k['tay'] else (None, 'Quản lý chưa chấm')
            o = {'may': None if d is None else round(d), 'diem': None if d is None else round(d), 'chu': chu}
            s = chinh.get((n['id'], k['ma']))
            if s and k['tay']:
                o |= {'diem': round(s['diem']), 'chu': s['ly_do'] or 'Quản lý chấm', 'boi': s['boi']}
            elif s and d is not None:
                o |= {'diem': round(max(0, min(100, d + s['diem']))), 'sua': round(s['diem']), 'ly_do': s['ly_do'], 'boi': s['boi']}
            tc[k['ma']] = o
        tong, phan = _tong(tc, dung)
        du = tong is not None and phan >= DU_PHAN and phan * nen_ts >= DU_GOC
        ds.append({'nv': gon[n['id']], 'tk': n['tai_khoan_id'], 'tc': tc, 'tong': tong, 'du': du, 'phan': round(100 * phan), 'xep': xep(tong, c['muc']) if du else None, 'hang': None})
    ds.sort(key=lambda r: (not r['du'], -(r['tong'] or 0), r['nv']['ten']))
    for i, r in enumerate(ds):
        if r['du']:
            r['hang'] = ds[i - 1]['hang'] if i and ds[i - 1]['tong'] == r['tong'] else i + 1
    return {'tc': ds_tc, 'trong': sorted(trong), 'muc': c['muc'], 'ds': ds, 'so_hang': sum(r['du'] for r in ds)}


def ban_chot(t):
    r = one(N.db().execute("SELECT * FROM dg_chot WHERE thang=? AND mo=''", (t,)))
    return (r, json.loads(r['du_lieu'])) if r else (None, None)


def thang(t):
    """Điểm của cả công ty trong tháng t: bản chụp nếu đã chốt, còn lại tính từ dữ liệu. Nơi gọi tự lọc theo quyền."""
    r, d = ban_chot(t)
    if r:
        return d | {'chot': {'luc': r['luc'], 'boi': r['boi']}}
    co = _nho.get(t)
    if not co or time.monotonic() - co[0] >= NHO:
        lan = _lan[0]
        co = (time.monotonic(), tinh(t))
        if lan == _lan[0]:
            _nho[t] = co
        for cu, _ in sorted(list(_nho.items()), key=lambda i: i[1][0])[:-6]:
            _nho.pop(cu, None)
    return co[1] | {'chot': None}


# ---------- Quyền ----------
def duoc_xem(u):
    """None: mọi người. Tập id: chỉ những người này. Điểm của chính mình thì ai cũng xem được."""
    if u['vai_he_thong'] in ('chu', 'lanh_dao', 'nhan_su'):
        return None
    n = N.cua(u)
    return N.cap_duoi(n['id']) if n else set()


def duoc_cham(u, nv_id, duoi=None):
    """Chỉnh điểm, ghi nhận xét, trả lời đề nghị: Chủ hệ thống, Giám đốc, người quản lý. Không ai tự chấm mình."""
    n = N.cua(u)
    if n and n['id'] == nv_id:
        return False
    return u['vai_he_thong'] in ('chu', 'lanh_dao') or bool(n) and nv_id in (N.cap_duoi(n['id']) if duoi is None else duoi)


def mot(u, t, nv_id, cham=False):
    """Dòng điểm của một người mà người gọi được xem hoặc được chấm. Ngoài quyền thì như không có."""
    nv_id, toi, xem = nen.so_nguyen(nv_id, 'Nhân viên'), N.cua(u), duoc_xem(u)
    if cham and t > N.nay()[:7]:
        raise Loi('Tháng này chưa tới')
    minh = bool(toi) and toi['id'] == nv_id
    D = thang(t)
    r = next((r for r in D['ds'] if r['nv']['id'] == nv_id), None)
    if not r or not (minh or xem is None or nv_id in xem):
        raise Loi('Không có phiếu điểm của người này trong tháng', 404)
    if cham and not duoc_cham(u, nv_id):
        raise Loi('Bạn không tự chấm điểm cho mình được' if minh else 'Bạn không chấm điểm cho người này được', 403)
    return D, r


def dang_mo(D):
    if D['chot']:
        raise Loi('Tháng này đã chốt điểm. Chủ hệ thống mở chốt thì mới sửa được', 409)


# ---------- Bậc ----------
def bac_cua(ids):
    """{nv_id: {bac, tu, tam}}. Chưa ai xếp thì tạm tính: thử việc, thực tập ở bậc 1, còn lại bậc 2."""
    if not ids:
        return {}
    o = ','.join('?' * len(ids))
    kq = {r['id']: {'bac': 1 if r['loai'] in ('thu_viec', 'thuc_tap') else 2, 'tu': '', 'tam': True} for r in N.db().execute(f'SELECT id,loai FROM nhan_vien WHERE id IN({o})', ids)}
    for r in N.db().execute(f'SELECT nv_id,bac,tu FROM dg_bac WHERE id IN(SELECT MAX(id) FROM dg_bac WHERE nv_id IN({o}) GROUP BY nv_id)', ids):
        kq[r['nv_id']] = {'bac': r['bac'], 'tu': r['tu'], 'tam': False}
    return kq


def lich_su(n=24):
    """[(tháng, {nv_id: {tong, hang, xep, so}})] các tháng đã chốt, mới nhất trước."""
    return [(r['thang'], {x['nv']['id']: {'tong': x['tong'], 'hang': x['hang'], 'xep': x['xep'], 'so': d['so_hang']} for x in d['ds'] if x['du']})
            for r in N.db().execute("SELECT thang,du_lieu FROM dg_chot WHERE mo='' ORDER BY thang DESC LIMIT ?", (n,)) for d in (json.loads(r['du_lieu']),)]


def len_bac(nv_id, b, su, c):
    """Đường lên bậc kế: {ten, diem, thang, da, du}. da: số tháng chốt liền nhau gần nhất đạt điểm, tính từ sau lần đổi bậc."""
    if b['bac'] >= len(c['bac']):
        return None
    k, da, sau = c['bac'][b['bac']], 0, ''
    for t, ds in su:
        x = ds.get(nv_id)
        if t < b['tu'][:7] or sau and t != thang_sau(sau, -1) or not x or x['tong'] < k['diem']:
            break
        da, sau = da + 1, t
    return {'bac': b['bac'] + 1, 'ten': k['ten'], 'diem': k['diem'], 'thang': k['thang'], 'da': min(da, k['thang']), 'du': da >= k['thang']}
