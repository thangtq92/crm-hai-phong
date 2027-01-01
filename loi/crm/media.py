"""Phòng Media: bảng dữ liệu và phần dùng chung. Một dòng md_bai là một video, đi qua các bước ở BUOC. API ở api_media.py, api_media_lam.py.

Tri thức (dạng video, skill, chấm kịch bản, soạn lệnh, lịch lùi) ở media_nghe.py, media_soi.py, media_lenh.py, media_lo.py: các tệp đó không đụng dữ liệu.
Máy chủ không dựng video, không nhận tệp video, không tự mở link người dùng dán. Video là link, máy chủ chỉ giữ ảnh nhỏ (thư mục anh/media)."""
import json
import re
from urllib.parse import urlsplit

from . import core, du_an, media_nghe
from .core import Loi, bay_gio, chen, chuoi, doc_int, one, sua

MAN = 'phong-media'
GHI, DUYET = 'media_ghi', 'media_duyet'
# Bước của một video. Bước 2, 4 chờ người có quyền duyệt
BUOC = [('de', 'Đề bài'), ('kb', 'Kịch bản'), ('dkb', 'Duyệt kịch bản'), ('lam', 'Làm video'), ('xem', 'Duyệt video'), ('dang', 'Đăng và đo'), ('xong', 'Đã có số')]
DE, KB, DKB, LAM, XEM, DANG, XONG = range(7)
CUA = {'minh': 'Của mình', 'doi_thu': 'Đối thủ', 'tham_khao': 'Tham khảo'}
MO_DAU = {'van_de': 'Nêu nỗi đau', 'cau_hoi': 'Đặt câu hỏi', 'ket_qua': 'Khoe kết quả trước', 'con_so': 'Con số gây chú ý', 'bat_ngo': 'Hình lạ, bất ngờ', 'ke_chuyen': 'Kể chuyện', 'khac': 'Kiểu khác'}
# Lệnh làm video
TT_LENH = {'cho_duyet_chi': 'Chờ duyệt chi', 'cho_tram': 'Chờ trạm lấy', 'dang_lam': 'Đang làm', 'cho_xem': 'Chờ xem', 'sua_lai': 'Đã yêu cầu sửa', 'xong': 'Xong', 'hong': 'Hỏng', 'huy': 'Đã hủy'}
DANG_CHAY = ('cho_duyet_chi', 'cho_tram', 'dang_lam')  # lệnh còn đang chờ ai đó làm

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS md_mau(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, loai TEXT NOT NULL, cua TEXT NOT NULL DEFAULT 'tham_khao', doi_thu TEXT NOT NULL DEFAULT '', nganh TEXT NOT NULL DEFAULT '', dang TEXT NOT NULL DEFAULT '',
  link TEXT NOT NULL DEFAULT '', nen TEXT NOT NULL DEFAULT '', ma_video TEXT NOT NULL DEFAULT '', hoc TEXT NOT NULL DEFAULT '[]', khong_chep TEXT NOT NULL DEFAULT '[]', xem INTEGER, tim INTEGER, binh_luan INTEGER, ngay_xem TEXT NOT NULL DEFAULT '',
  giay REAL, kho TEXT NOT NULL DEFAULT '', so_canh INTEGER, do TEXT NOT NULL DEFAULT '{}', loi TEXT NOT NULL DEFAULT '', chang TEXT NOT NULL DEFAULT '[]', khung TEXT NOT NULL DEFAULT '[]', bia TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, v INTEGER NOT NULL DEFAULT 1, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS md_bai(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, san_pham TEXT NOT NULL DEFAULT '', muc_tieu TEXT NOT NULL DEFAULT '', khach TEXT NOT NULL DEFAULT '', noi_dau TEXT NOT NULL DEFAULT '', thong_diep TEXT NOT NULL DEFAULT '', bang_chung TEXT NOT NULL DEFAULT '',
  kenh TEXT NOT NULL DEFAULT '', kho TEXT NOT NULL DEFAULT '', giay INTEGER NOT NULL DEFAULT 0, so_ban INTEGER NOT NULL DEFAULT 1, han TEXT NOT NULL DEFAULT '', tran_chi INTEGER, nguyen_lieu TEXT NOT NULL DEFAULT '[]', nganh TEXT NOT NULL DEFAULT '',
  dang TEXT NOT NULL DEFAULT '', skill TEXT NOT NULL DEFAULT '', buoc INTEGER NOT NULL DEFAULT 0, buoc_luc TEXT NOT NULL DEFAULT '', giu_id INTEGER, bia TEXT NOT NULL DEFAULT '', tra TEXT NOT NULL DEFAULT '', loat_id INTEGER, loat_so INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, v INTEGER NOT NULL DEFAULT 1, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS md_bai_mau(bai_id INTEGER NOT NULL, mau_id INTEGER NOT NULL, PRIMARY KEY(bai_id, mau_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS md_ngu_canh(id INTEGER PRIMARY KEY, bai_id INTEGER NOT NULL, nguon TEXT NOT NULL, ma TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', boi INTEGER, luc TEXT NOT NULL, UNIQUE(bai_id, nguon, ma, ten));
CREATE TABLE IF NOT EXISTS md_buoc(bai_id INTEGER NOT NULL, thu_tu INTEGER NOT NULL, buoc TEXT NOT NULL, ten TEXT NOT NULL, tu TEXT NOT NULL, den TEXT NOT NULL, vai TEXT NOT NULL DEFAULT '', nguoi_id INTEGER, xong TEXT NOT NULL DEFAULT '', PRIMARY KEY(bai_id, thu_tu)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS md_kb(id INTEGER PRIMARY KEY, bai_id INTEGER NOT NULL, ban TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', mo TEXT NOT NULL DEFAULT '', canh TEXT NOT NULL DEFAULT '[]', diem INTEGER, dat INTEGER NOT NULL DEFAULT 0, loi TEXT NOT NULL DEFAULT '[]',
  tt INTEGER NOT NULL DEFAULT 0, tra TEXT NOT NULL DEFAULT '', duyet_boi INTEGER, duyet_luc TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, v INTEGER NOT NULL DEFAULT 1, UNIQUE(bai_id, ban));
CREATE TABLE IF NOT EXISTS md_lenh(id INTEGER PRIMARY KEY, bai_id INTEGER NOT NULL, kb_id INTEGER, viec TEXT NOT NULL, skill TEXT NOT NULL DEFAULT '', cach TEXT NOT NULL DEFAULT 'tram', chu TEXT NOT NULL, ton_tien INTEGER NOT NULL DEFAULT 0, tran_chi INTEGER,
  tt TEXT NOT NULL, tram_id INTEGER, lay_luc TEXT NOT NULL DEFAULT '', bao_luc TEXT NOT NULL DEFAULT '', phan_tram INTEGER NOT NULL DEFAULT 0, bao TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', lan INTEGER NOT NULL DEFAULT 0, duyet_boi INTEGER, duyet_luc TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, tu INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS md_kq(id INTEGER PRIMARY KEY, bai_id INTEGER NOT NULL, lenh_id INTEGER, kb_id INTEGER, phien INTEGER NOT NULL, link TEXT NOT NULL DEFAULT '', bia TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 0,
  nguon TEXT NOT NULL DEFAULT '{}', duyet_boi INTEGER, duyet_luc TEXT NOT NULL DEFAULT '', lich_id INTEGER, lich_luc TEXT NOT NULL DEFAULT '', lich_tu INTEGER NOT NULL DEFAULT 0, link_dang TEXT NOT NULL DEFAULT '', dang TEXT NOT NULL DEFAULT '', skill TEXT NOT NULL DEFAULT '', mo TEXT NOT NULL DEFAULT '',
  xem INTEGER, giu3 REAL, xem_het REAL, bam INTEGER, tin INTEGER, don INTEGER, chi INTEGER, so_luc TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, UNIQUE(bai_id, phien));
CREATE TABLE IF NOT EXISTS md_gop(id INTEGER PRIMARY KEY, kq_id INTEGER NOT NULL, giay REAL, nd TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL, xong INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS md_tram(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, bam TEXT NOT NULL, duoi TEXT NOT NULL DEFAULT '', tao TEXT NOT NULL, boi INTEGER, dung TEXT NOT NULL DEFAULT '', thu_hoi TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS md_ai(id INTEGER PRIMARY KEY, viec TEXT NOT NULL, bai_id INTEGER, mau_id INTEGER, tt TEXT NOT NULL DEFAULT 'cho', kq TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', model TEXT NOT NULL DEFAULT '', usd REAL NOT NULL DEFAULT 0, boi INTEGER, created TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS md_nk(id INTEGER PRIMARY KEY, bai_id INTEGER NOT NULL, user_id INTEGER, viec TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS mdm_moi ON md_mau(bo, updated);
CREATE UNIQUE INDEX IF NOT EXISTS mdm_ma ON md_mau(nen, ma_video) WHERE ma_video<>'' AND bo=0;
CREATE INDEX IF NOT EXISTS mdb_buoc ON md_bai(bo, buoc, han);
CREATE INDEX IF NOT EXISTS mdb_han ON md_bai(bo, han);
CREATE INDEX IF NOT EXISTS mdb_giu ON md_bai(giu_id, bo, buoc);
CREATE INDEX IF NOT EXISTS mdb_loat ON md_bai(loat_id) WHERE loat_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS mdbm_mau ON md_bai_mau(mau_id);
CREATE INDEX IF NOT EXISTS mdbu_nguoi ON md_buoc(nguoi_id, xong);
CREATE INDEX IF NOT EXISTS mdl_bai ON md_lenh(bai_id, id);
CREATE INDEX IF NOT EXISTS mdl_tt ON md_lenh(tt, id);
CREATE INDEX IF NOT EXISTS mdk_so ON md_kq(so_luc) WHERE so_luc<>'';
CREATE INDEX IF NOT EXISTS mdg_kq ON md_gop(kq_id, id);
CREATE INDEX IF NOT EXISTS mda_ngay ON md_ai(created);
CREATE INDEX IF NOT EXISTS mdn_bai ON md_nk(bai_id, id);
CREATE UNIQUE INDEX IF NOT EXISTS mdt_bam ON md_tram(bam);
-- Người bị xóa khỏi dự án (người mẫu): gỡ tên họ ra, để người thêm sau trùng mã không nhận nhầm việc
CREATE TRIGGER IF NOT EXISTS md_xoa_nguoi AFTER DELETE ON users BEGIN
  UPDATE md_mau SET boi=NULL WHERE boi=OLD.id; UPDATE md_bai SET boi=NULL WHERE boi=OLD.id; UPDATE md_bai SET giu_id=NULL WHERE giu_id=OLD.id;
  UPDATE md_buoc SET nguoi_id=NULL WHERE nguoi_id=OLD.id; UPDATE md_kb SET duyet_boi=NULL WHERE duyet_boi=OLD.id; UPDATE md_kb SET boi=NULL WHERE boi=OLD.id;
  UPDATE md_kq SET boi=NULL WHERE boi=OLD.id; UPDATE md_kq SET duyet_boi=NULL WHERE duyet_boi=OLD.id; UPDATE md_lenh SET boi=NULL WHERE boi=OLD.id; UPDATE md_lenh SET duyet_boi=NULL WHERE duyet_boi=OLD.id;
  UPDATE md_gop SET boi=NULL WHERE boi=OLD.id; UPDATE md_nk SET user_id=NULL WHERE user_id=OLD.id; UPDATE md_ngu_canh SET boi=NULL WHERE boi=OLD.id; UPDATE md_ai SET boi=NULL WHERE boi=OLD.id;
END;
"""


# ---------- Ai được đụng vào video nào ----------
def pham_vi(x, b='b'):
    """(điều kiện, tham số) các video người này được xem. Bán lẻ: ai mở được màn đều thấy cả bảng, như Nội dung và kênh.
    Dịch vụ: không xem cả dự án, không duyệt được thì chỉ thấy video mình tạo, mình giữ hoặc được giao một bước."""
    if not du_an.DV or x.co('xem_het', DUYET):
        return f'{b}.bo=0', []
    return f'{b}.bo=0 AND ({b}.boi=? OR {b}.giu_id=? OR {b}.id IN(SELECT bai_id FROM md_buoc WHERE nguoi_id=?))', [x.user['id']] * 3


def lay(x, id_):
    dk, a = pham_vi(x)
    r = one(x.db.execute(f'SELECT b.* FROM md_bai b WHERE b.id=? AND {dk}', (doc_int(id_, 'Mã video'), *a)))
    if not r:
        raise Loi('Không có video này, hoặc bạn không được xem', 404)
    return r


def duoc_sua(x, b):
    """Người duyệt sửa được mọi video. Người khác chỉ sửa video mình tạo, đang giữ, hoặc được giao một bước."""
    if x.co(DUYET):
        return True
    u = x.user['id']
    return x.co(GHI) and (u in (b['boi'], b['giu_id']) or x.db.execute('SELECT 1 FROM md_buoc WHERE bai_id=? AND nguoi_id=? LIMIT 1', (b['id'], u)).fetchone() is not None)


def lay_sua(x, id_):
    b = lay(x, id_)
    if not duoc_sua(x, b):
        raise Loi('Bạn chỉ sửa được video mình tạo hoặc được giao', 403)
    return b


def khop_ban(cu, b, ten='Video'):
    """Người khác vừa sửa thì không ghi đè. Giao diện gửi kèm v đang xem."""
    if b.get('v') is not None and doc_int(b['v'], 'Bản') != cu['v']:
        raise Loi(f'{ten} vừa được người khác sửa. Đóng rồi mở lại để xem bản mới', 409)


def dat(db, b, d, uid, viec='', nd=''):
    """Nơi duy nhất ghi vào md_bai sau khi tạo: tăng số bản, ghi giờ đổi bước, ghi lịch sử của video."""
    d = {**d, 'updated': bay_gio(), 'v': b['v'] + 1}
    if 'buoc' in d and d['buoc'] != b['buoc']:
        d['buoc_luc'] = bay_gio()
        danh_dau(db, b['id'], d['buoc'])
    sua(db, 'md_bai', b['id'], d)
    if viec:
        nk(db, b['id'], uid, viec, nd)
    return {**b, **d}


def danh_dau(db, bai_id, buoc):
    """Bước kế hoạch nào thuộc các chặng đã qua thì tính là xong; quay lui thì mở lại."""
    from . import media_ke
    for i, k in db.execute('SELECT thu_tu,buoc FROM md_buoc WHERE bai_id=?', (bai_id,)).fetchall():
        qua = media_ke.chang_cua(k) < buoc
        db.execute(f"UPDATE md_buoc SET xong=? WHERE bai_id=? AND thu_tu=? AND xong{'=' if qua else '<>'}''", (bay_gio() if qua else '', bai_id, i))


def nk(db, bai_id, uid, viec, nd=''):
    chen(db, 'md_nk', dict(bai_id=bai_id, user_id=uid, viec=viec, nd=nd[:500], luc=bay_gio()))


# ---------- Đọc dữ liệu vào ----------
def doc_link(v, ten='Link', bat_buoc=False):
    """http hoặc https, có tên miền thật, không kèm tài khoản, không ký tự lạ. Máy chủ chỉ giữ chữ, không bao giờ tự mở link này."""
    if v is not None and not isinstance(v, str):
        raise Loi(f'{ten} chưa đúng')
    v = (v or '').strip()
    if not v:
        if bat_buoc:
            raise Loi(f'Dán {ten[0].lower() + ten[1:]}')
        return ''
    try:
        u = urlsplit(v)
        dung = len(v) <= 1000 and u.scheme in ('http', 'https') and re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]', u.hostname or '') and u.username is None and u.password is None
        u.port  # noqa: B018  cổng sai thì báo lỗi
    except ValueError:
        dung = False
    if not dung or re.search(r'[\s<>"\'\\`\x00-\x1f\x7f]', v):
        raise Loi(f'{ten} chưa đúng. Chép cả dòng địa chỉ bắt đầu bằng https://')
    return v


def khoa_trong(v, ds, ten, rong=True):
    """v phải là một khóa có trong ds (dict hoặc list cặp)."""
    v = v if isinstance(v, str) else ''
    if not v and rong:
        return ''
    if v not in (ds if isinstance(ds, dict) else dict(ds)):
        raise Loi(f'Chọn {ten[0].lower() + ten[1:]}')
    return v


def dong_chu(v, ten, so=8, dai=300):
    """Danh sách câu ngắn: nhận list hoặc nhiều dòng chữ."""
    if isinstance(v, str):
        v = v.splitlines()
    if not isinstance(v, (list, tuple)):
        v = []
    ds = [s for s in (chuoi(c, dai).lstrip('-•* ').strip() for c in v if isinstance(c, str)) if s]
    if len(ds) > so:
        raise Loi(f'{ten}: ghi tối đa {so} ý')
    return ds


def so_dem(v, ten, cao=10**11):
    """Số đếm không âm hoặc None khi để trống. Nhận '1.200.000'."""
    s = re.sub(r'[\s.]', '', str(v if v is not None else ''))
    return doc_int(s, ten, 0, cao) if s else None


def phan_tram(v, ten):
    s = str(v if v is not None else '').strip().rstrip('%').strip().replace(',', '.')
    if not s:
        return None
    if isinstance(v, bool) or not re.fullmatch(r'\d{1,3}(\.\d{1,3})?', s) or float(s) > 100:
        raise Loi(f'{ten} là phần trăm từ 0 đến 100')
    return round(float(s), 1)


def nguoi(db, v, cu=None):
    """Mã người đang làm trong dự án, hoặc None. Người cũ đã nghỉ thì giữ được, không giao mới cho họ."""
    n = doc_int(v, 'Người phụ trách') or None
    if n and n != cu and not db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (n,)).fetchone():
        raise Loi('Không tìm thấy người này trong dự án')
    return n


def bai_dict(b):
    """Đề bài theo dạng các hàm tri thức cần."""
    return {**b, 'nguyen_lieu': json.loads(b['nguyen_lieu'] or '[]'), 'ma': f"v{b['id']}", 'cam_gia': rieng().get('cam_gia', True)}


def rieng():
    return media_nghe.nap_rieng()


def cau_cam(db):
    """Câu cấm của dự án: bán lẻ ở Nội dung và kênh, dịch vụ ở Kho tri thức, cộng phần khai trong media.json."""
    if du_an.DV:
        ds = [r[0] for r in db.execute("SELECT ten FROM dv_tri WHERE bo=0 AND loai='cam' LIMIT 1000")]
    else:
        from . import marketing
        ds = marketing.cau_cam(db)
    return list(dict.fromkeys([*ds, *(rieng().get('cam') or [])]))


def trang(x, mac=10, cao=100):
    """(số dòng, trang, vị trí bắt đầu) của danh sách."""
    moi = doc_int(x.q.get('moi') or mac, 'Số dòng', 1, cao)
    t = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    return moi, t, (t - 1) * moi
