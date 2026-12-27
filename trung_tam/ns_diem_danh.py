"""Nhân sự, mảng Điểm danh: mỗi người mỗi ngày được gọi đúng một lần, vào phút ngẫu nhiên trong ca. Không bấm kịp thì ghi lỗi vào ngày đó.
Lịch sử lỗi và phần đếm hiện diện ở ns_loi_ngay.py. Không đụng tới công và lương. Hợp đồng: NHAN-SU.md
Giờ hẹn là bí mật: dòng tt 'hen', 'mien' và cột hen không bao giờ được ra khỏi tệp này, kể cả cho Quản trị nhân sự và Chủ hệ thống."""
import datetime as dt
import logging
import os
import secrets
import threading
import time

from . import nen, thong_bao
from . import ns_bang_cong as B
from . import ns_cham_cong as C
from . import ns_nen as N
from .nen import Loi, one, route, rows
from .ns_loi_ngay import GT_NGAY, hien_dien, loi_ngay  # noqa: F401 - nơi khác gọi qua mô-đun này

NHIP = float(os.environ.get('HP_DD_NHIP') or 60)
SAU_VAO, TRUOC_TAN = 20, 10   # phút: không gọi ngay lúc vừa vào, không gọi sát giờ về
TRE_GOI, NGAT = 300, 150      # giây: hẹn đã qua quá lâu thì chọn lại; hai lượt soi cách nhau hơn mức này là máy chủ đã nghỉ
BAO_NGAY = []                 # hàm nhận [id tài khoản], gọi khi bắt đầu gọi và khi một người đã bấm, để màn hình đổi ngay không chờ nhịp hỏi
_RD = secrets.SystemRandom()
_goi, _lam = {}, set()        # id tài khoản: (id dòng, giờ hết hạn, giờ gọi) đang được gọi; những tài khoản đang trong ca

SCHEMA = """
-- tt: hen (đã chọn giờ, chưa gọi) | goi (đang chờ bấm) | dat | lo (trượt) | mien (không gọi được, không tính lỗi). bo_luc có: người duyệt đã xem; bo=1: bỏ lỗi, bo=0: giữ nguyên
CREATE TABLE IF NOT EXISTS diem_danh(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), ngay TEXT NOT NULL, hen TEXT NOT NULL DEFAULT '', goi TEXT NOT NULL DEFAULT '', het TEXT NOT NULL DEFAULT '',
  luc TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL, ip TEXT NOT NULL DEFAULT '', may TEXT NOT NULL DEFAULT '', giai_trinh TEXT NOT NULL DEFAULT '', gt_luc TEXT NOT NULL DEFAULT '',
  bo INTEGER NOT NULL DEFAULT 0, bo_boi INTEGER, bo_ly_do TEXT NOT NULL DEFAULT '', bo_luc TEXT NOT NULL DEFAULT '', UNIQUE(nv_id, ngay));
CREATE INDEX IF NOT EXISTS dd_ngay ON diem_danh(ngay, tt);
-- Lượt soi gần nhất, để biết máy chủ có nghỉ giữa chừng không
CREATE TABLE IF NOT EXISTS dd_nhip(id INTEGER PRIMARY KEY CHECK(id=1), luc TEXT NOT NULL);
"""


def khoi_tao():
    N.db().executescript(SCHEMA)
    _nap_goi()


# ---------- Chọn giờ ----------
def _phut_tron(t):
    """Phút trong ngày, làm tròn lên."""
    return t.hour * 60 + t.minute + (t.second > 0)


def khoang(lich, don, vao, luc, p):
    """[(từ, tới)] những phút còn gọi được từ lúc này: cả lượt gọi dài p phút nằm gọn trong một buổi phải có mặt, không chạm nghỉ trưa.
    None: hôm nay không buổi nào phải có mặt (nghỉ hoặc làm ngoài có đơn)."""
    buoi = [(a, b) for ten, a, b, _ in N.buoi_cua(lich) if not any((i['loai'] == 'ngoai' or N.LOAI_DON[i['loai']].get('nghi')) and N._trung(i, ten) for i in don)]
    if not buoi:
        return None
    tan = min([buoi[-1][1], *(N.phut(i['gio_ra']) for i in don if i['loai'] == 'som' and i['gio_ra'])])
    dau = max(_phut_tron(vao) + SAU_VAO, _phut_tron(luc))
    kq = [(max(a, dau), min(b - 1, tan - TRUOC_TAN) - p) for a, b in buoi]
    return [(a, b) for a, b in kq if a <= b]


def chon(ds):
    """Một phút bất kỳ trong các khoảng, phút nào cũng có cơ hội như nhau. None nếu hết chỗ."""
    k = _RD.randrange(n) if (n := sum(b - a + 1 for a, b in ds)) else 0
    for a, b in ds:
        if k <= b - a:
            return a + k
        k -= b - a + 1
    return None


# ---------- Vòng soi mỗi phút ----------
def _nap_goi():
    """Chép những ai đang được gọi vào bộ nhớ, để câu hỏi mỗi phút của chuông không phải đọc đĩa."""
    global _goi  # thay cả bảng một lần để luồng khác không bắt gặp lúc đang trống
    _goi = {r['tk']: (r['id'], r['het'], r['goi']) for r in N.db().execute("SELECT d.id,d.het,d.goi,n.tai_khoan_id tk FROM diem_danh d JOIN nhan_vien n ON n.id=d.nv_id WHERE d.tt='goi' AND n.tai_khoan_id IS NOT NULL")}


def _het_han(d, luc, truoc):
    """Đóng các lượt gọi đã hết giờ. Trả những người trượt. Máy chủ nghỉ trùm lên giờ hết hạn thì người ta không bấm được: miễn."""
    lo, s = [], luc.isoformat()
    nghi = truoc and (luc - dt.datetime.fromisoformat(truoc)).total_seconds() > NGAT
    for r in rows(d.execute("SELECT d.id,d.het,d.goi,d.ngay,n.tai_khoan_id tk FROM diem_danh d JOIN nhan_vien n ON n.id=d.nv_id WHERE d.tt='goi' AND d.het<=?", (s,))):
        mien = nghi and truoc < r['het']
        d.execute('UPDATE diem_danh SET tt=? WHERE id=?', ('mien' if mien else 'lo', r['id']))
        lo.append(r | {'mien': mien})
    return lo


def _nguoi_dang_lam(d, hom, luc):
    """[(nhân viên, giờ vào, đã kết thúc, đang tạm dừng, đơn)] của người phải chấm công và hôm nay đã bấm Bắt đầu."""
    mo = {r[0] for r in nen.db().execute('SELECT id FROM tai_khoan WHERE hoat_dong=1')}
    cham, don = {}, {}
    for r in d.execute('SELECT nv_id,loai,luc FROM cham WHERE ngay=? AND bo=0 ORDER BY luc', (hom,)):
        cham.setdefault(r['nv_id'], []).append(r)
    for r in rows(d.execute("SELECT * FROM don WHERE trang_thai='duyet' AND tu<=? AND den>=?", (hom, hom))):
        don.setdefault(r['nv_id'], []).append(r)
    dung = {r[0] for r in d.execute("SELECT nv_id FROM tam_dung WHERE ngay=? AND den=''", (hom,))}
    kq = []
    for n in rows(d.execute('SELECT * FROM nhan_vien WHERE cham=1 AND tai_khoan_id IS NOT NULL')):
        c = cham.get(n['id'], [])
        vao = next((r['luc'] for r in c if r['loai'] == 'vao'), '')
        if vao and n['tai_khoan_id'] in mo and N.dang_lam(n, hom):
            kq.append((n, dt.datetime.fromisoformat(vao), any(r['loai'] == 'ra' and r['luc'] >= vao for r in c), n['id'] in dung, don.get(n['id'], [])))
    return kq


def _xet_goi(d, luc, p):
    """Hẹn giờ cho người chưa hẹn, gọi người đã tới giờ. Trả những người vừa được gọi."""
    global _lam
    hom, goi = luc.date().isoformat(), []
    d.execute("UPDATE diem_danh SET tt='mien' WHERE tt='hen' AND ngay<?", (hom,))
    nguoi = _nguoi_dang_lam(d, hom, luc)
    _lam = {n['tai_khoan_id'] for n, _, ra, _, _ in nguoi if not ra}
    if d.execute('SELECT 1 FROM ngay_le WHERE ngay=?', (hom,)).fetchone():
        return goi
    ca, co = N.lich_ca(), {r['nv_id']: r for r in rows(d.execute('SELECT id,nv_id,hen,tt FROM diem_danh WHERE ngay=?', (hom,)))}
    for n, vao, ra, dung, don in nguoi:
        r, lich = co.get(n['id']), N.lich_ngay(N.ca_cua(n, ca), hom)
        if not lich or r and r['tt'] != 'hen' or not r and (ra or dung):
            continue
        if ra:  # về trước giờ hẹn
            d.execute("UPDATE diem_danh SET tt='mien' WHERE id=?", (r['id'],))
            continue
        if r and r['hen'] > luc.isoformat():
            continue
        con = khoang(lich, don, vao, luc.replace(second=0), p)
        if r and not dung and (luc - dt.datetime.fromisoformat(r['hen'])).total_seconds() <= TRE_GOI and any(a <= _phut_tron(luc) <= b for a, b in con or ()):
            het = (luc + dt.timedelta(minutes=p)).isoformat()
            d.execute("UPDATE diem_danh SET tt='goi',goi=?,het=? WHERE id=?", (luc.isoformat(), het, r['id']))
            goi.append({'id': r['id'], 'tk': n['tai_khoan_id'], 'het': het})
            continue
        if con is None and not r:
            continue
        # Chưa hẹn, hoặc tới giờ mà đang tạm dừng, máy chủ vừa nghỉ, đơn mới duyệt: chọn trong phần ca còn lại
        t = chon(con or [])
        o = {'tt': 'mien'} if t is None else {'tt': 'hen', 'hen': f'{hom}T{t // 60:02d}:{t % 60:02d}:00'}
        nen.sua(d, 'diem_danh', r['id'], o) if r else nen.chen(d, 'diem_danh', {'nv_id': n['id'], 'ngay': hom, **o})
    return goi


def soi():
    """Một lượt soi theo N.gio(). Gọi lại nhiều lần trong cùng một phút cũng không gọi ai hai lần."""
    if not N.cai_dat()['dd_bat']:
        _lam.clear()
        return
    with N.ghi() as d:
        luc, cd, truoc = N.gio(), N.cai_dat(), d.execute('SELECT luc FROM dd_nhip').fetchone()
        if not cd['dd_bat']:
            return
        d.execute('INSERT OR REPLACE INTO dd_nhip VALUES(1,?)', (luc.isoformat(),))
        het = _het_han(d, luc, truoc and truoc[0])
        goi = _xet_goi(d, luc, cd['dd_phut'])
        _nap_goi()
    for r in het:
        thong_bao.xong([r['tk']], khoa=f"dd:{r['id']}")
        if not r['mien']:
            thong_bao.bao('diem_danh', [r['tk']], f"Bạn đã lỡ điểm danh lúc {r['goi'][11:16]}", f'Lỗi được ghi vào ngày {B._ngay_vn(r["ngay"])}. Có lý do thì gửi giải trình trong {GT_NGAY} ngày.',
                          'cham-cong?tab=loi', 'Gửi giải trình', 'Nhân sự', khoa=f"dd-lo:{r['id']}")
    for r in goi:
        thong_bao.bao('diem_danh', [r['tk']], f"Điểm danh: bấm Tôi có mặt trước {r['het'][11:16]}", 'Bấm trên máy tính. Quá giờ là ghi lỗi vào ngày hôm nay.', 'cham-cong', 'Mở CRM', 'Nhân sự', khoa=f"dd:{r['id']}")
    if goi:
        _bao_ngay([r['tk'] for r in goi])


def _bao_ngay(ai):
    for f in BAO_NGAY:
        try:
            f(ai)
        except Exception:  # noqa: BLE001 - đẩy tin nhanh hỏng thì màn hình vẫn tự hỏi mỗi phút
            logging.exception('Không báo nhanh được lượt điểm danh')


def _vong():
    while True:
        try:
            soi()
        except Exception:  # noqa: BLE001 - hỏng một lượt thì phút sau soi tiếp
            logging.exception('Vòng điểm danh bị lỗi')
        time.sleep(NHIP)


def chay():
    threading.Thread(target=_vong, daemon=True, name='diem-danh').start()


def dang_goi(uid):
    """{id, het, con, tong} nếu tài khoản này đang được gọi; con = số giây còn lại, tong = số giây của cả lượt. Chỉ đọc bộ nhớ."""
    r = _goi.get(uid)
    con = int((dt.datetime.fromisoformat(r[1]) - N.gio()).total_seconds()) if r else 0
    return {'id': r[0], 'het': r[1], 'con': con, 'tong': int((dt.datetime.fromisoformat(r[1]) - dt.datetime.fromisoformat(r[2])).total_seconds())} if con > 0 else None


def can_hoi(uid):
    """Đang trong ca và công ty có bật điểm danh: trang đang ẩn cũng phải hỏi mỗi phút. Không cho biết hôm nay còn được gọi hay không."""
    return uid in _lam or uid in _goi


# ---------- Bấm, giải trình, bỏ lỗi ----------
@route('POST', '/tt/api/ns/dd/bam')
def bam(x):
    n = C._toi(x)
    luc = N.gio()
    r = one(N.db().execute("SELECT id,goi,het,luc,tt FROM diem_danh WHERE nv_id=? AND ngay=? AND tt IN('goi','dat','lo')", (n['id'], luc.date().isoformat())))
    if not r:
        raise Loi('Lúc này bạn không có lượt điểm danh nào')
    if r['tt'] == 'dat':
        return {'moi': False, 'luc': r['luc'], 'bao': f"Bạn đã điểm danh lúc {r['luc'][11:16]}"}
    if r['tt'] == 'lo' or luc.isoformat() >= r['het']:
        raise Loi(f"Đã hết giờ điểm danh lúc {r['het'][11:16]}. Nếu lúc đó bạn đang làm việc, mở Chấm công, mục Lịch sử lỗi để gửi giải trình")
    if x.di_dong or x.body.get('may') == 'dt':
        raise Loi(f"Chỉ điểm danh được trên máy tính. Bạn còn tới {r['het'][11:16]}: mở CRM trên máy tính rồi bấm Tôi có mặt", 403)
    cd = N.cai_dat()
    if cd['chi_vp'] and not C.trong_vp(x.ip, cd['mang_vp']) and not any(i['loai'] == 'ngoai' for i in C._don_ngay(n['id'], luc.date().isoformat())):
        raise Loi(f"Bạn đang ở ngoài mạng văn phòng. Nối wifi công ty rồi bấm lại trước {r['het'][11:16]}")
    with N.ghi() as d:
        moi = d.execute("UPDATE diem_danh SET tt='dat',luc=?,ip=?,may=? WHERE id=? AND tt='goi'", (luc.isoformat(), x.ip, x.may[:60], r['id'])).rowcount
        _goi.pop(x.user['id'], None)
        if not moi and d.execute('SELECT tt FROM diem_danh WHERE id=?', (r['id'],)).fetchone()[0] != 'dat':
            raise Loi('Lượt điểm danh này vừa đóng. Tải lại để xem')
    if moi:
        thong_bao.xong([x.user['id']], khoa=f"dd:{r['id']}")
        _bao_ngay([x.user['id']])
    return {'moi': bool(moi), 'luc': luc.isoformat(), 'bao': f'Đã điểm danh lúc {luc:%H:%M}'}


def _dong_lo(x):
    r = one(N.db().execute("SELECT * FROM diem_danh WHERE id=? AND tt='lo'", (nen.so_nguyen(x.body.get('id'), 'Lỗi điểm danh'),)))
    n, xem = N.cua(x.user), N.duoc_xem(x.user)
    if not r or not (xem is None or r['nv_id'] in xem or n and n['id'] == r['nv_id']):
        raise Loi('Không tìm thấy lỗi điểm danh này', 404)
    return r, n, N.nhan_vien(r['nv_id'])


def _con_han_gt(ngay, hom):
    return ngay >= C._lui(hom, GT_NGAY)


@route('POST', '/tt/api/ns/dd/giai-trinh')
def giai_trinh(x):
    r, n, _ = _dong_lo(x)
    nd = nen.chuoi(x.body.get('nd'), 501) if isinstance(x.body.get('nd'), str) else ''
    if not n or n['id'] != r['nv_id']:
        raise Loi('Chỉ người bị ghi lỗi mới gửi giải trình được', 403)
    if not 5 <= len(nd) <= 500:
        raise Loi('Viết giải trình từ 5 tới 500 ký tự')
    if not _con_han_gt(r['ngay'], N.nay()):
        raise Loi(f'Đã quá {GT_NGAY} ngày, không gửi giải trình được nữa. Trao đổi trực tiếp với người quản lý của bạn')
    if not N.db().execute("UPDATE diem_danh SET giai_trinh=?,gt_luc=? WHERE id=? AND gt_luc='' AND bo_luc=''", (nd, N.gio().isoformat(), r['id'])).rowcount:
        raise Loi('Lỗi này đã có giải trình hoặc đã được xem xét', 409)
    ql = one(N.db().execute('SELECT tai_khoan_id FROM nhan_vien WHERE id=? AND nghi_viec=0', (n['quan_ly_id'],))) if n['quan_ly_id'] else None
    mo = ql and nen.db().execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (ql['tai_khoan_id'],)).fetchone()
    ai = [ql['tai_khoan_id']] if mo else [i for i in thong_bao.vai('nhan_su') if i != x.user['id']] or thong_bao.vai('chu')
    thong_bao.bao('diem_danh', ai, f"{n['ten']} giải trình lỡ điểm danh", f"Ngày {B._ngay_vn(r['ngay'])}, gọi lúc {r['goi'][11:16]}. Xem rồi bỏ lỗi hoặc giữ nguyên.", f"bang-cong?tab=loi&thang={r['ngay'][:7]}&nv={n['id']}&loai=dd", 'Xem', 'Nhân sự', khoa=f"dd-gt:{r['id']}")


@route('POST', '/tt/api/ns/dd/xet')
def xet(x):
    """{id, bo: true bỏ lỗi | false giữ nguyên, ly_do}. Bỏ lỗi phải ghi lý do."""
    r, _, n = _dong_lo(x)
    bo, ly = x.body.get('bo'), nen.chuoi(x.body.get('ly_do'), 300)
    if not N.duoc_duyet(x.user, n['id']):
        raise Loi('Bạn không xét được lỗi của người này', 403)
    if not isinstance(bo, bool):
        raise Loi('Chọn Bỏ lỗi hoặc Giữ nguyên')
    if bo and len(ly) < 3:
        raise Loi('Ghi lý do bỏ lỗi')
    if not N.db().execute("UPDATE diem_danh SET bo=?,bo_boi=?,bo_ly_do=?,bo_luc=? WHERE id=? AND bo_luc=?", (int(bo), x.user['id'], ly, N.gio().isoformat(), r['id'], r['bo_luc'])).rowcount:
        raise Loi('Vừa có người khác xét lỗi này. Tải lại để xem', 409)
    nen.nhat_ky(x.user['id'], 'Bỏ lỗi điểm danh' if bo else 'Giữ lỗi điểm danh', f"{n['ten']}, ngày {B._ngay_vn(r['ngay'])}" + (f': {ly}' if ly else ''))
    thong_bao.xong([x.user['id']], khoa=f"dd-gt:{r['id']}")
    if n['tai_khoan_id'] != x.user['id']:
        thong_bao.bao('diem_danh', [n['tai_khoan_id']], f"Lỗi lỡ điểm danh ngày {B._ngay_vn(r['ngay'])} {'đã được bỏ' if bo else 'được giữ nguyên'}", ly, 'cham-cong?tab=loi', 'Xem', 'Nhân sự')


def _luu_cai(x):
    bat, p = x.body.get('bat'), x.body.get('phut')
    if not isinstance(bat, bool):
        raise Loi('Chọn bật hoặc tắt điểm danh')
    if type(p) is not int or not 3 <= p <= 30:
        raise Loi('Thời hạn bấm từ 3 tới 30 phút')
    with N.ghi() as d:
        cu = N.cai_dat()
        N.dat_cai('dd_bat', bat)
        N.dat_cai('dd_phut', p)
        dang = [] if bat else list(_goi.items())
        if not bat:
            d.execute("UPDATE diem_danh SET tt='mien' WHERE tt IN('hen','goi')")
            _goi.clear()
            _lam.clear()
    for tk, (id_, *_) in dang:
        thong_bao.xong([tk], khoa=f'dd:{id_}')
    if (cu['dd_bat'], cu['dd_phut']) != (bat, p):
        nen.nhat_ky(x.user['id'], 'Đổi điểm danh ngẫu nhiên', f'Bật, có {p} phút để bấm' if bat else 'Tắt')


C.LUU['diem_danh'] = _luu_cai
