"""Marketing: nghiên cứu, nội dung theo kênh, kế hoạch và hiệu quả quảng cáo. Tệp nằm ở Drive, đây chỉ giữ link."""
import json
import re
import unicodedata
from urllib.parse import urlsplit

from . import du_an, quyen
from .core import Loi, bo_dau, chen, chuoi

NEN = {'facebook': 'Facebook', 'youtube': 'YouTube', 'tiktok': 'TikTok', 'tiktok_shop': 'TikTok Shop', 'shopee': 'Shopee', 'google': 'Google', 'khac': 'Khác'}
GIAI_DOAN = ['1. Biết thương hiệu', '2. Hiểu câu chuyện', '3. Biết sản phẩm', '4. Tin', '5. Mua và dùng lại']
TT_BAI = ['Chưa đăng', 'Chờ duyệt', 'Đã duyệt', 'Đã đăng']
TT_KENH = ['Đang chạy', 'Đang chuẩn bị', 'Tạm ngưng']
CAU_CAM = ['trị', 'chữa', 'dứt điểm', 'mọc tóc', 'kích mọc', 'hết gàu vĩnh viễn', 'không hóa chất', 'không sulfate', '100% thiên nhiên', 'thuần thảo dược',
           'không tác dụng phụ', 'an toàn cho bà bầu', 'an toàn cho mẹ sau sinh', 'hoàn tiền 100%', 'cam kết 100%']
# Kênh có sẵn khi mở lần đầu, dự án khai ở "kenh_san" trong du_an.json: [tên, nền tảng, chỉ tiêu bài mỗi ngày, giờ đăng, trạng thái]. Không khai thì bắt đầu trống
KENH_SAN = du_an.D.get('kenh_san') or []

BANG = """
CREATE TABLE IF NOT EXISTS mkt_kenh(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, nen TEXT NOT NULL, link TEXT NOT NULL DEFAULT '', phu_trach INTEGER,
  chi_tieu INTEGER NOT NULL DEFAULT 0, gio TEXT NOT NULL DEFAULT '', trang_thai TEXT NOT NULL DEFAULT 'Đang chạy', ghi_chu TEXT NOT NULL DEFAULT '', thu_tu INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS mkt_theo_doi(kenh_id INTEGER NOT NULL, ngay TEXT NOT NULL, so INTEGER NOT NULL, PRIMARY KEY(kenh_id, ngay));
CREATE TABLE IF NOT EXISTS mkt_bai(id INTEGER PRIMARY KEY, chu_de TEXT NOT NULL, giai_doan TEXT NOT NULL DEFAULT '', nhanh TEXT NOT NULL DEFAULT '', muc_tieu TEXT NOT NULL DEFAULT '',
  loai TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', nguoi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL,
  ban INTEGER NOT NULL DEFAULT 1, xoa INTEGER NOT NULL DEFAULT 0, nguon TEXT NOT NULL DEFAULT '', stt TEXT NOT NULL DEFAULT '', goc TEXT NOT NULL DEFAULT '{}', mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS mkt_dang(id INTEGER PRIMARY KEY, bai_id INTEGER NOT NULL, kenh_id INTEGER NOT NULL, caption TEXT NOT NULL DEFAULT '', tieu_de TEXT NOT NULL DEFAULT '',
  dsp TEXT NOT NULL DEFAULT '', cai_dat TEXT NOT NULL DEFAULT '', hen TEXT NOT NULL DEFAULT '', trang_thai TEXT NOT NULL DEFAULT 'Chưa đăng', link TEXT NOT NULL DEFAULT '',
  dang_luc TEXT NOT NULL DEFAULT '', nguoi_dang INTEGER, duyet_boi INTEGER, duyet_luc TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '', ban INTEGER NOT NULL DEFAULT 1,
  goc TEXT NOT NULL DEFAULT '{}', UNIQUE(bai_id, kenh_id));
CREATE TABLE IF NOT EXISTS mkt_camp(id INTEGER PRIMARY KEY, ma TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL, nen TEXT NOT NULL, trang_thai TEXT NOT NULL DEFAULT 'Đang chuẩn bị',
  o TEXT NOT NULL DEFAULT '{}', utm TEXT NOT NULL DEFAULT '', khop TEXT NOT NULL DEFAULT '[]', nguoi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, ban INTEGER NOT NULL DEFAULT 1, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS mkt_chi(camp_id INTEGER NOT NULL, ngay TEXT NOT NULL, chi INTEGER NOT NULL, nguoi INTEGER, nguon TEXT NOT NULL DEFAULT 'tay', luc TEXT NOT NULL DEFAULT '', PRIMARY KEY(camp_id, ngay));
CREATE TABLE IF NOT EXISTS mkt_nghien_cuu(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, tieu_de TEXT NOT NULL, link TEXT NOT NULL DEFAULT '', y TEXT NOT NULL DEFAULT '[]', ap_dung TEXT NOT NULL DEFAULT '',
  nguoi INTEGER, ngay TEXT NOT NULL, ghim INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL, mau INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS mkd_hen ON mkt_dang(hen, trang_thai);
CREATE INDEX IF NOT EXISTS mkd_tt ON mkt_dang(trang_thai, hen);
CREATE INDEX IF NOT EXISTS mkd_kenh ON mkt_dang(kenh_id, dang_luc);
CREATE INDEX IF NOT EXISTS mkb_moi ON mkt_bai(xoa, updated);
CREATE INDEX IF NOT EXISTS mkc_ngay ON mkt_chi(ngay);
CREATE INDEX IF NOT EXISTS mkn_ngay ON mkt_nghien_cuu(ghim, ngay);
-- Nút Xóa dữ liệu mẫu xóa nhân viên mẫu: phần Marketing mẫu đi theo, tên họ ở dữ liệu thật thì gỡ ra
CREATE TRIGGER IF NOT EXISTS mkt_xoa_mau AFTER DELETE ON users WHEN OLD.mau=1 BEGIN
  DELETE FROM mkt_dang WHERE bai_id IN(SELECT id FROM mkt_bai WHERE mau=1); DELETE FROM mkt_bai WHERE mau=1;
  DELETE FROM mkt_chi WHERE camp_id IN(SELECT id FROM mkt_camp WHERE mau=1); DELETE FROM mkt_camp WHERE mau=1; DELETE FROM mkt_nghien_cuu WHERE mau=1;
  UPDATE mkt_kenh SET phu_trach=NULL WHERE phu_trach=OLD.id; UPDATE mkt_bai SET nguoi=NULL WHERE nguoi=OLD.id; UPDATE mkt_camp SET nguoi=NULL WHERE nguoi=OLD.id;
  UPDATE mkt_nghien_cuu SET nguoi=NULL WHERE nguoi=OLD.id; UPDATE mkt_chi SET nguoi=NULL WHERE nguoi=OLD.id;
  UPDATE mkt_dang SET nguoi_dang=NULL WHERE nguoi_dang=OLD.id; UPDATE mkt_dang SET duyet_boi=NULL WHERE duyet_boi=OLD.id;
END;
"""


def tao_san(db):
    """Tạo bảng khi mở phần mềm. Chạy lại nhiều lần không hỏng gì."""
    db.executescript(BANG)
    if db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_mkt_kenh_san','1')").rowcount:
        for i, (ten, nen, ct, gio, tt) in enumerate(KENH_SAN):
            chen(db, 'mkt_kenh', dict(ten=ten, nen=nen, chi_tieu=ct, gio=gio, trang_thai=tt, thu_tu=i))


# ---------- Link ----------
def link(v, ten='Link', bat_buoc=False):
    """Chỉ nhận https, không kèm tài khoản trong link."""
    v = chuoi(v, 1000)
    if not v:
        if bat_buoc:
            raise Loi(f'Dán {ten[0].lower() + ten[1:]}')
        return ''
    try:
        u = urlsplit(v)
        dung = u.scheme == 'https' and '.' in (u.hostname or '') and u.username is None and u.password is None
        u.port  # noqa: B018  cổng sai thì báo lỗi
    except ValueError:
        dung = False
    if not dung or re.search(r'[\s<>"\'\\`]', v):
        raise Loi(f'{ten} chưa đúng. Chép cả dòng địa chỉ bắt đầu bằng https://')
    return v


# ---------- Soi câu cấm ----------
# Trình duyệt soi bằng đúng các mẫu này (gửi xuống qua mau_soi), nên chỉ viết cú pháp Python và JavaScript đều hiểu. Chữ đã đổi về thường trước khi soi
_CHU = 'a-z0-9à-ỹ'
_DAU, _CUOI = f'(?<![{_CHU}])', f'(?![{_CHU}])'
LANH = ['giá trị', 'trị giá', 'quản trị', 'chính trị', 'sửa chữa', 'chữa cháy']  # chữ lành có chứa câu cấm
_KIEU_DAU = [('oà', 'òa'), ('oá', 'óa'), ('oả', 'ỏa'), ('oã', 'õa'), ('oạ', 'ọa'), ('oè', 'òe'), ('oé', 'óe'), ('oẻ', 'ỏe'), ('oẽ', 'õe'), ('oẹ', 'ọe'),
             ('uỳ', 'ùy'), ('uý', 'úy'), ('uỷ', 'ủy'), ('uỹ', 'ũy'), ('uỵ', 'ụy')]
MAU_GIA = [
    [rf'(?<![{_CHU}.,])[0-9][0-9.,]*[ ]*(?:đồng|vnđ|vnd|nghìn|ngàn|triệu|đ|₫|k|tr){_CUOI}', 'Có giá hoặc số tiền'],
    [r'(?<![0-9.,])[0-9]{2,3}[.,][0-9]{3}(?![0-9])(?![ ]*(?:khách|người|lượt|bài|ml))', 'Có giá hoặc số tiền'],
    [rf'{_DAU}giá[ ]*(?:chỉ|còn|từ|là|:)*[ ]*[0-9]', 'Có giá hoặc số tiền'],
    [rf'{_DAU}(?:giảm|sale|ưu đãi|khuyến mãi|khuyến mại|chiết khấu|off)(?:[^.0-9]|[0-9]{{1,2}}[./][0-9]{{1,2}}(?![0-9%])){{0,20}}[0-9]+[ ]*%', 'Có phần trăm giảm'],
    [rf'[0-9]+[ ]*%[ ]*(?:giảm|off|sale){_CUOI}', 'Có phần trăm giảm'], [r'(?:^|[ (])-[ ]*[0-9]+[ ]*%', 'Có phần trăm giảm']]
MAU_FB = [
    [r'(?<![0-9])(?:\+?84|0)[ .-]?(?:[0-9][ .-]?){8,9}(?![0-9])', 'Có số điện thoại'], [r'(?<![0-9])1[89]00[ .]?[0-9]{2,4}', 'Có số điện thoại'],
    [rf'{_DAU}(?:địa chỉ|đ/c)[ ]*:', 'Có địa chỉ'], [rf'{_DAU}(?:số[ ]*)?[0-9]+[a-z]?(?:/[0-9]+)*,?[ ]+(?:đường|phố|ngõ|ngách|hẻm){_CUOI}', 'Có địa chỉ']]


def _gon(s):
    s = ' '.join(unicodedata.normalize('NFC', str(s or '')).lower().split())
    for a, b in _KIEU_DAU:
        s = s.replace(a, b)
    return s


def cau_cam(db):
    r = db.execute("SELECT value FROM settings WHERE key='mkt_cau_cam'").fetchone()
    return json.loads(r[0]) if r else CAU_CAM


def mau_soi(db):
    return dict(cam=cau_cam(db), lanh=LANH, dau=_DAU, cuoi=_CUOI, kieu_dau=_KIEU_DAU, gia=MAU_GIA, fb=MAU_FB)


def soi(s, cam, nen='', gia=True):
    """Danh sách điều vi phạm trong một đoạn chữ. nen='facebook' thì soi thêm số điện thoại, địa chỉ."""
    s, kq = _gon(s), []
    for l_ in LANH:
        s = re.sub(_DAU + re.escape(l_) + _CUOI, ' ', s)
    for c in cam:
        if (g := _gon(c)) and re.search(_DAU + re.escape(g) + _CUOI, s):
            kq.append(f'Câu cấm "{c}"')
    for m, ten in [*(MAU_GIA if gia else []), *(MAU_FB if nen == 'facebook' else [])]:
        if ten not in kq and re.search(m, s):
            kq.append(ten)
    return kq


# ---------- Bài đăng ----------
def tu_duyet(db, bai, uid):
    """'' khi uid không viết bài này; 'chan' khi là người viết và còn người khác duyệt được; 'mot_minh' khi không còn ai khác. Giống dự án dịch vụ."""
    if bai['nguoi'] != uid:
        return ''
    khac = [r for r in db.execute('SELECT id,role FROM users WHERE active=1 AND mau=0 AND id<>?', (uid,)) if 'mkt_duyet' in quyen.cua(db, r['role'])]
    return 'chan' if khac else 'mot_minh'


def thieu(bai, d, nen, cam, anh_em=()):
    """Vì sao bài chưa gửi duyệt được. anh_em = các kênh khác cùng tư liệu: [{caption, nen, ten}]."""
    kq = [] if bai['link'] else ['Thiếu link tư liệu']
    if not d['caption'].strip():
        kq.append('Chưa có mô tả' if nen == 'youtube' else 'Chưa có caption')
    if nen == 'youtube' and not d['tieu_de'].strip():
        kq.append('Chưa có tiêu đề video')
    if not d['hen']:
        kq.append('Chưa hẹn giờ đăng')
    kq += soi(d['tieu_de'] + '\n' + d['caption'], cam, nen)
    kq += [f"Caption giống hệt kênh {k['ten']}" for k in anh_em if nen == k['nen'] == 'facebook' and d['caption'].strip() and _gon(d['caption']) == _gon(k['caption'])]
    return kq


def dang_cua(db, bai_ids):
    """{id bài: [từng kênh]} theo thứ tự kênh."""
    kq = {i: [] for i in bai_ids}
    for i in range(0, len(bai_ids), 500):
        lo = bai_ids[i:i + 500]
        for r in db.execute(f"""SELECT d.*, k.ten kenh, k.nen FROM mkt_dang d JOIN mkt_kenh k ON k.id=d.kenh_id
                WHERE d.bai_id IN({','.join('?' * len(lo))}) ORDER BY k.thu_tu,k.id""", lo):
            x = dict(r)
            del x['goc']
            kq[x['bai_id']].append(x)
    return kq


def soi_bai(db, bai, ds=None):
    """Gắn 'thieu' vào từng kênh của một bài."""
    ds, cam = ds if ds is not None else dang_cua(db, [bai['id']])[bai['id']], cau_cam(db)
    for d in ds:
        d['thieu'] = [] if d['trang_thai'] == 'Đã đăng' else thieu(bai, d, d['nen'], cam, [dict(caption=k['caption'], nen=k['nen'], ten=k['kenh']) for k in ds if k is not d])
    return ds


# ---------- Khớp khách với camp ----------
def nen_cua(nguon):
    """Nguồn khách ghi trong CRM thuộc nền tảng quảng cáo nào. '' = không phải quảng cáo."""
    s = bo_dau(nguon)
    for k, ds in (('facebook', ('facebook', 'fanpage')), ('tiktok', ('tiktok', 'tik tok')), ('google', ('google',)), ('youtube', ('youtube',)), ('shopee', ('shopee',))):
        if any(t in s for t in ds) or k == 'facebook' and re.search(r'\bfb\b', s):
            return k
    return ''


def nen_goc(nen):
    return 'tiktok' if nen == 'tiktok_shop' else nen


class Khop:
    """Khách ghi chiến dịch nào thì thuộc camp nào: đúng mã, UTM, hoặc tên đã gắn tay; mã nằm lẫn trong chữ cũng nhận. Mập mờ thì không đoán."""
    def __init__(self, camp):
        self.nen, self.dung, self.ma = {c['id']: nen_goc(c['nen']) for c in camp}, {}, []
        for c in camp:
            for t in {bo_dau(t) for t in (c['ma'], c['utm'], c['ten'], *json.loads(c['khop'] or '[]'))} - {''}:
                self.dung.setdefault(t, set()).add(c['id'])
            self.ma += [(re.compile(rf'(?<![a-z0-9]){re.escape(bo_dau(t))}(?![a-z0-9])'), c['id']) for t in {c['ma'], c['utm']} if bo_dau(t)]
        self.nho = {}

    def tim(self, nguon, chien_dich):
        k = (nguon, chien_dich)
        if k not in self.nho:
            s, n = bo_dau(chien_dich), nen_goc(nen_cua(nguon))
            ds = (self.dung.get(s) or {i for m, i in self.ma if m.search(s)}) if s else set()
            ds = {i for i in ds if not n or self.nen[i] in (n, 'khac')}  # nguồn TikTok mà camp Facebook thì không gắn
            self.nho[k] = next(iter(ds)) if len(ds) == 1 else None
        return self.nho[k]

    def cua_don(self, utm_camp, utm_nguon, nguon, chien_dich):
        """(camp của một đơn hoặc None, tên chiến dịch đã dùng): theo UTM ghi trên đơn, đơn không có UTM mới theo nguồn và chiến dịch ở hồ sơ khách (YC-218).
        Đơn có UTM mà không khớp camp nào thì là chưa gắn, không lấy hồ sơ khách đoán thay. Mọi nơi tính doanh số theo camp gọi hàm này."""
        i = (utm_camp and self.tim('', utm_camp)) or (utm_nguon and self.tim('', utm_nguon))
        if utm_camp or i:
            return i or None, utm_camp or utm_nguon
        return self.tim(nguon, chien_dich), chien_dich
