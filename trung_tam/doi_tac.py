"""Cổng đối tác, phần Trung tâm: tài khoản, phiên của người phía khách và đường gọi sang dự án. Link mời, thu hồi ở doi_tac_moi.py; đường API ở api_doi_tac.py; khách thấy gì do dự án quyết (loi/crm/dv_cong.py).

Tách hẳn khỏi nhân viên: bảng riêng, phiên riêng, cookie riêng chỉ gửi tới /dt/. Không hàm nào ở đây đọc bảng tai_khoan để cho khách vào, và không hàm nào ở tai_khoan.py đọc bảng dt_.
Một tài khoản có thể ở nhiều dự án. Mỗi lượt gọi đều đọc lại dt_noi để lấy (dự án, người, mốc) rồi dự án kiểm lần nữa; không tin mã người nào từ trình duyệt."""
import datetime as dt
import json
import re
import secrets
import threading
import time
from urllib.parse import quote

from . import cai_dat_ht, du_an, nen, tai_khoan, thong_bao, viec_dv
from .nen import Loi, bay_gio, chen, ghi, nhat_ky, one, rows

GIU, TOI_DA = 72, 30  # giờ không dùng thì phải đăng nhập lại; số ngày dùng đều vẫn phải đăng nhập lại
NHIP = {'xem': (240, 300), 'bam': (60, 300), 'moi': (30, 300)}  # số lượt tối đa trong số giây: đọc, bấm (mỗi tài khoản); thử link mời (mỗi máy)
_nhip, _khoa_nhip = {}, threading.Lock()
GT = 0  # dt_noi.du_an_id, dt_moi.du_an_id của đối tác giới thiệu (gt_cong.py): không thuộc dự án nào, nên mọi câu nối bảng du_an ở tệp này tự bỏ qua họ


def khoi_tao():
    nen.db().executescript("""
    -- Người phía khách của dự án Dịch vụ. KHÔNG phải nhân viên, không nằm trong bảng tai_khoan
    CREATE TABLE IF NOT EXISTS dt_tk(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, ten_dang_nhap TEXT NOT NULL UNIQUE, mk TEXT NOT NULL, tao TEXT NOT NULL, vao_luc TEXT NOT NULL DEFAULT '');
    -- dt_id, moc: mã và lúc tạo của người đó trong bảng dv_dt của dự án. bo rỗng: đang mở
    CREATE TABLE IF NOT EXISTS dt_noi(id INTEGER PRIMARY KEY, tk_id INTEGER NOT NULL REFERENCES dt_tk(id), du_an_id INTEGER NOT NULL, dt_id INTEGER NOT NULL, moc TEXT NOT NULL, ten TEXT NOT NULL, boi INTEGER, tao TEXT NOT NULL,
      bo TEXT NOT NULL DEFAULT '', bo_boi INTEGER);
    CREATE UNIQUE INDEX IF NOT EXISTS dtn_nguoi ON dt_noi(du_an_id, dt_id) WHERE bo='';
    CREATE UNIQUE INDEX IF NOT EXISTS dtn_tk ON dt_noi(tk_id, du_an_id) WHERE bo='';
    CREATE TABLE IF NOT EXISTS dt_phien(ma_bam TEXT PRIMARY KEY, tk_id INTEGER NOT NULL REFERENCES dt_tk(id), het_han TEXT NOT NULL, vao TEXT NOT NULL, ip TEXT NOT NULL, may TEXT NOT NULL) WITHOUT ROWID;
    CREATE INDEX IF NOT EXISTS dtp_tk ON dt_phien(tk_id);
    -- tk_id có giá trị: link để đặt lại mật khẩu của tài khoản đó
    CREATE TABLE IF NOT EXISTS dt_moi(id INTEGER PRIMARY KEY, ma_bam TEXT NOT NULL UNIQUE, du_an_id INTEGER NOT NULL, dt_id INTEGER NOT NULL, moc TEXT NOT NULL, ten TEXT NOT NULL, tk_id INTEGER, boi INTEGER NOT NULL, tao TEXT NOT NULL,
      het_han TEXT NOT NULL, dung TEXT NOT NULL DEFAULT '', huy TEXT NOT NULL DEFAULT '');
    CREATE INDEX IF NOT EXISTS dtm_nguoi ON dt_moi(du_an_id, dt_id);""")


def dang_mo():
    """Công tắc chung của cổng, mặc định tắt. Tắt thì không đường nào của khách chạy, không tạo được link."""
    return bool(cai_dat_ht.lay()['cong_dt'])


def sau_gio(gio, tu=None):
    return ((dt.datetime.fromisoformat(tu) if tu else dt.datetime.now()) + dt.timedelta(hours=gio)).isoformat(timespec='seconds')


def nhip(loai, ai):
    """Chặn gọi dồn. Chỉ nhớ trong bộ nhớ, mở lại máy chủ thì đếm lại từ đầu."""
    n, giay = NHIP[loai]
    nay = time.monotonic()
    with _khoa_nhip:
        for k in [k for k, v in _nhip.items() if nay - v[-1] >= 300] if len(_nhip) > 500 else ():
            del _nhip[k]
        ds = _nhip[(loai, ai)] = [t for t in _nhip.get((loai, ai), ()) if nay - t < giay] + [nay]
        if len(ds) > n:
            ds.pop()
            raise Loi('Thao tác quá nhanh. Đợi vài phút rồi thử lại', 429)


# ---------- Phiên ----------
def theo_phien(tk):
    """(tài khoản đối tác hoặc None, có vừa gia hạn không)."""
    if not tk or len(tk) > 100:
        return None, False
    b, nay = tai_khoan.bam_tk(tk), bay_gio()
    u = one(nen.db().execute('SELECT t.id,t.ten,t.ten_dang_nhap,p.het_han,p.vao FROM dt_phien p JOIN dt_tk t ON t.id=p.tk_id WHERE p.ma_bam=? AND p.het_han>?', (b, nay)))
    if not u or u['het_han'] > sau_gio(GIU - 1):
        return u, False
    han = min(sau_gio(GIU), sau_gio(TOI_DA * 24, u['vao']))
    if han <= u['het_han']:
        return u, False
    nen.db().execute('UPDATE dt_phien SET het_han=? WHERE ma_bam=?', (han, b))
    return u, True


def mo_phien(d, x, tk_id):
    ma, nay = secrets.token_urlsafe(32), bay_gio()
    d.execute('DELETE FROM dt_phien WHERE het_han<?', (nay,))
    chen(d, 'dt_phien', dict(ma_bam=tai_khoan.bam_tk(ma), tk_id=tk_id, het_han=sau_gio(GIU), vao=nay, ip=x.ip, may=x.may))
    d.execute('UPDATE dt_tk SET vao_luc=? WHERE id=?', (nay, tk_id))
    x.cookie = ma


def tim(ten):
    return one(nen.db().execute('SELECT id,ten,mk FROM dt_tk WHERE ten_dang_nhap=?', (ten,)))


def _ten(v):
    """Tên đăng nhập gõ kiểu nào cũng về một dạng. Gõ sai dạng thì trả chữ đã gõ, để báo sai như mọi tên khác."""
    try:
        return tai_khoan.ten_dn(v)
    except Loi:
        return nen.chuoi(v, 100).lower()


def dung_mk(x, ten, mk, u):
    # 'dt:' để lần sai ở đây không bao giờ tính vào tên của một nhân viên, và ngược lại
    return tai_khoan.kiem_mk(x.ip, 'dt:' + ten, mk, u and u['mk'])


def vao(x):
    ten = _ten(x.body.get('ten_dang_nhap'))
    u = tim(ten)
    if not dung_mk(x, ten, x.body.get('mat_khau'), u):
        raise Loi('Tên đăng nhập hoặc mật khẩu chưa đúng', 401)
    if not du_an_cua(u['id']) and not la_gt(u['id']):
        raise Loi('Bạn chưa được mở dự án nào. Liên hệ người phụ trách dự án phía ' + _cong_ty(), 403)
    nhat_ky(None, 'Đối tác đăng nhập', f"{u['ten']}, từ máy {x.ip}")
    moi = nen.bam_mk(str(x.body['mat_khau'])[:200]) if nen.mk_can_doi(u['mk']) else u['mk']  # dạng băm cũ thì đổi sang dạng mới, như của nhân viên
    with ghi() as d:
        d.execute('UPDATE dt_tk SET mk=? WHERE id=? AND mk=?', (moi, u['id'], u['mk']))
        mo_phien(d, x, u['id'])


def ra(x):
    nen.db().execute('DELETE FROM dt_phien WHERE ma_bam=?', (tai_khoan.bam_tk(x.tk or ''),))
    x.cookie = ''


def doi_mk(x):
    u = one(nen.db().execute('SELECT id,ten,ten_dang_nhap,mk FROM dt_tk WHERE id=?', (x.user['id'],)))
    if not dung_mk(x, f"doi:{u['id']}", x.body.get('cu'), u):
        raise Loi('Mật khẩu đang dùng chưa đúng')
    moi = tai_khoan.mat_khau(x.body.get('moi'), 'thanh_vien', u['ten'], u['ten_dang_nhap'])
    with ghi() as d:
        d.execute('UPDATE dt_tk SET mk=? WHERE id=?', (moi, u['id']))
        d.execute('DELETE FROM dt_phien WHERE tk_id=?', (u['id'],))
        mo_phien(d, x, u['id'])
    nhat_ky(None, 'Đối tác đổi mật khẩu', u['ten'])


# ---------- Dự án của người này ----------
def _cong_ty():
    from . import tep
    return tep.nhan.TEN


def du_an_cua(tk_id):
    return [{'ma': r['ma'], 'ten': r['ten']} for r in rows(nen.db().execute("SELECT d.ma,d.ten FROM dt_noi n JOIN du_an d ON d.id=n.du_an_id WHERE n.tk_id=? AND n.bo='' AND d.bat=1 ORDER BY d.thu_tu,d.id", (tk_id,)))]


def la_gt(tk_id):
    """Người này có phải đối tác giới thiệu đang mở quyền không."""
    return bool(nen.db().execute("SELECT 1 FROM dt_noi WHERE tk_id=? AND du_an_id=? AND bo=''", (tk_id, GT)).fetchone())


def _noi(tk_id, ma):
    """Dòng nối đang mở của người này ở dự án ma. Dự án không có và dự án không phải của họ trả lời y như nhau."""
    n = one(nen.db().execute("SELECT n.dt_id,n.moc,n.du_an_id,d.ma,d.ten FROM dt_noi n JOIN du_an d ON d.id=n.du_an_id WHERE n.tk_id=? AND d.ma=? AND n.bo='' AND d.bat=1", (tk_id, ma))) if isinstance(ma, str) else None
    if not n:
        raise Loi('Không có dự án này trong tài khoản của bạn', 404)
    return n


def _goi(ma, method, duong, than=None):
    try:
        return du_an.goi(ma, method, duong, than, cho=10)
    except Loi as e:
        if e.code >= 500:  # tên dự án, tình trạng máy chủ là chuyện trong nhà
            raise Loi('Phần này đang bận hoặc đang được cập nhật. Đợi một phút rồi thử lại', 503) from None
        raise


def duong_xem(n, viec, b):
    """n: {dt_id, moc} lấy từ bảng của Trung tâm hoặc từ dự án, không lấy từ trình duyệt."""
    if not isinstance(viec, str) or not re.fullmatch(r'[a-z_]{1,20}', viec):
        raise Loi('Không có chức năng này', 404)
    try:
        b = json.loads((b or '{}')[:1000])
    except (ValueError, RecursionError):
        b = None
    if not isinstance(b, dict):
        raise Loi('Dữ liệu gửi lên chưa đúng')
    return f"/noi-bo/dv/cong?dt={n['dt_id']}&moc={quote(n['moc'])}&viec={viec}&b={quote(json.dumps(b), safe='')}"


def xem(u, ma, viec, b):
    nhip('xem', u['id'])
    return _goi(ma, 'GET', duong_xem(_noi(u['id'], ma), viec, b))['kq']


def bam(u, ma, viec, b):
    nhip('bam', u['id'])
    n = _noi(u['id'], ma)
    try:
        kq = _goi(ma, 'POST', '/noi-bo/dv/cong', {'dt': n['dt_id'], 'moc': n['moc'], 'viec': viec, 'b': b})
    finally:
        viec_dv.thu(ma)  # phiếu giao việc của nhân viên theo ngay, kể cả khi dự án từ chối vì vừa đổi bước
    if bao := kq.get('bao'):  # phần này của nhân viên, không trả về cho khách
        ai = bao['ai'][:200]
        tk = [r[0] for r in nen.db().execute(f"SELECT tai_khoan_id FROM thanh_vien WHERE du_an_id=? AND mo>0 AND nguoi_id IN({','.join('?' * len(ai))})", (n['du_an_id'], *ai))]
        thong_bao.bao('dv_doi_tac', tk, bao['tieu'], bao['nd'], f"/{ma}/{bao['duong']}", 'Xem', n['ten'])
    return kq['kq']
