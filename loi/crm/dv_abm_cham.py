"""Hội đồng mua hàng và lần tiếp cận của từng khách mục tiêu (dv_abm.py). Mỗi lần tiếp cận là kế hoạch (kh=1) hoặc đã làm (kh=0); lần đã làm có thể kèm một việc tiếp theo có ngày, có người."""
import re

from . import core, dv_abm as A, dv_mkt as M
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, one, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_abm_nguoi(id INTEGER PRIMARY KEY, abm_id INTEGER NOT NULL, ten TEXT NOT NULL, chuc TEXT NOT NULL DEFAULT '', vai TEXT NOT NULL, link TEXT NOT NULL DEFAULT '', qh INTEGER NOT NULL DEFAULT 0, ghi_chu TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_abm_cham(id INTEGER PRIMARY KEY, abm_id INTEGER NOT NULL, kh INTEGER NOT NULL DEFAULT 0, ngay TEXT NOT NULL, den TEXT NOT NULL DEFAULT '', kenh TEXT NOT NULL, nguoi_id INTEGER, voi TEXT NOT NULL DEFAULT '', nd TEXT NOT NULL, link TEXT NOT NULL DEFAULT '', phan_hoi TEXT NOT NULL DEFAULT '',
  lam_id INTEGER, tiep TEXT NOT NULL DEFAULT '', tiep_ngay TEXT NOT NULL DEFAULT '', tiep_lam_id INTEGER, tiep_xong INTEGER NOT NULL DEFAULT 0, chuoi TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS dvabn_abm ON dv_abm_nguoi(abm_id, bo, vai);
CREATE INDEX IF NOT EXISTS dvabc_abm ON dv_abm_cham(abm_id, bo, kh, ngay);
CREATE INDEX IF NOT EXISTS dvabc_lam ON dv_abm_cham(lam_id) WHERE kh=1;
CREATE INDEX IF NOT EXISTS dvabc_tiep ON dv_abm_cham(tiep_lam_id) WHERE tiep_lam_id IS NOT NULL;
"""
VAI = {'kt': 'Kỹ thuật', 'da': 'Dự án', 'ms': 'Mua sắm', 'cdt': 'Chủ đầu tư, vận hành', 'khac': 'Khác'}
QH = ['Chưa kết nối', 'Đã kết nối', 'Đã trao đổi', 'Ủng hộ']
KENH = {'in': 'LinkedIn', 'mail': 'Email', 'gap': 'Gặp trực tiếp', 'hop': 'Họp trực tuyến', 'sk': 'Sự kiện', 'goi': 'Điện thoại', 'khac': 'Khác'}
PHAN_HOI = {'': 'Chưa có', 'quan_tam': 'Có quan tâm', 'tu_choi': 'Từ chối', 'hen_gap': 'Hẹn gặp'}
DU_VAI, TOI_DA_NGUOI, NGAY_CHUOI = 3, 40, 90
LIEN_HE = re.compile(r'[\w.+-]+@[\w-]+\.\w|(?<![\w/.,])(?:\+\d|0)(?:[\s.()-]?\d){8,}')  # email, số điện thoại bắt đầu bằng 0 hoặc +
MAU = 'Mẫu gợi ý, sửa được. '
# (ngày bắt đầu, ngày kết thúc tính từ ngày chọn, kênh, nội dung)
CHUOI = [(0, 13, 'khac', 'Tuần 1 đến 2: nghiên cứu dự án đang làm và sắp làm, người quyết định, nhà cung cấp hiện tại; chấm điểm khách.'),
         (14, 20, 'mail', 'Tuần 3: gửi email riêng, nêu một vấn đề kỹ thuật có thật trong dự án của họ.'),
         (21, 41, 'mail', 'Tuần 4 đến 6: gửi whitepaper hoặc case cùng ngành. Chỉ gửi bản đã duyệt.'),
         (0, NGAY_CHUOI - 1, 'in', 'Suốt kỳ: theo dõi, bình luận bài của khách và người quyết định trên LinkedIn.'),
         (49, 83, 'gap', 'Tuần 8 đến 12: gặp kỹ thuật, họp chuyên môn hoặc mời thăm nhà máy.')]


def _khong_lien_he(*ds):
    if any(LIEN_HE.search(s) for s in ds):
        raise Loi('Không lưu số điện thoại, email của người bên khách. Chỉ ghi link LinkedIn')


# ---------- Hội đồng mua hàng ----------
def _nguoi(x, id_):
    n = one(x.db.execute('SELECT * FROM dv_abm_nguoi WHERE id=? AND bo=0', (doc_int(id_, 'Mã'),)))
    if not n:
        raise Loi('Không còn người này trong hội đồng', 404)
    A.lay_sua(x, n['abm_id'])
    return n


def luu_nguoi(x, b):
    """{id | abm_id, ten, chuc, vai, link, qh, ghi_chu}"""
    from .dich_vu import doc_link
    db, uid, luc = x.db, x.user['id'], bay_gio()
    cu = _nguoi(x, b['id']) if b.get('id') else None
    abm = cu['abm_id'] if cu else A.lay_sua(x, b.get('abm_id'))['id']
    d = dict(ten=chuoi(b.get('ten'), 120), chuc=chuoi(b.get('chuc'), 160), vai=M.doc_chon(b.get('vai'), VAI, 'Vai'), link=doc_link(b.get('link'), 'Link LinkedIn'), qh=doc_int(b.get('qh') or 0, 'Mức quan hệ', 0, len(QH) - 1), ghi_chu=chuoi(b.get('ghi_chu'), 1000))
    if not d['ten']:
        raise Loi('Nhập tên người')
    if d['link'] and not re.match(r'https?://([\w-]+\.)*linkedin\.com(/|$)', d['link'], re.I):
        raise Loi('Link phải là trang LinkedIn của người đó')
    _khong_lien_he(d['ten'], d['chuc'], d['ghi_chu'])
    if cu:
        sua(db, 'dv_abm_nguoi', cu['id'], d | dict(updated=luc))
        doi = f"{d['ten']}: {QH[cu['qh']]} sang {QH[d['qh']]}" if cu['qh'] != d['qh'] else d['ten']
        M.nk(db, 'abm', abm, uid, 'Sửa người trong hội đồng', doi)
        return cu['id']
    if db.execute('SELECT COUNT(*) FROM dv_abm_nguoi WHERE abm_id=? AND bo=0', (abm,)).fetchone()[0] >= TOI_DA_NGUOI:
        raise Loi(f'Mỗi khách tối đa {TOI_DA_NGUOI} người')
    M.nk(db, 'abm', abm, uid, 'Thêm người vào hội đồng', f"{d['ten']}, {VAI[d['vai']]}")
    return chen(db, 'dv_abm_nguoi', d | dict(abm_id=abm, boi=uid, created=luc, updated=luc))


def bo_nguoi(x, b):
    n = _nguoi(x, b.get('id'))
    sua(x.db, 'dv_abm_nguoi', n['id'], dict(bo=1, updated=bay_gio()))
    M.nk(x.db, 'abm', n['abm_id'], x.user['id'], 'Bỏ người khỏi hội đồng', n['ten'])


# ---------- Lần tiếp cận ----------
def cham_duoc(x, k, c):
    """Người phụ trách khách, người lập kế hoạch, hoặc người được giao đúng việc này."""
    return A.sua_duoc(x, k) or x.co('ghi') and x.user['id'] in (c['lam_id'], c['tiep_lam_id'])


def _cham(x, id_):
    c = one(x.db.execute('SELECT * FROM dv_abm_cham WHERE id=? AND bo=0', (doc_int(id_, 'Mã'),)))
    if not c:
        raise Loi('Không còn lần tiếp cận này', 404)
    if not cham_duoc(x, A.lay(x, c['abm_id']), c):
        raise Loi('Bạn chỉ sửa được việc giao cho mình', 403)
    return c


def luu_cham(x, b):
    """{id | abm_id, kh, ngay, den, kenh, nguoi_id, voi, nd, link, phan_hoi, lam_id, tiep, tiep_ngay, tiep_lam_id, updated}. Sửa một kế hoạch thành kh=0 là ghi đã làm."""
    from .dich_vu import doc_link
    db, uid, luc, nay = x.db, x.user['id'], bay_gio(), hom_nay()
    cu = _cham(x, b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Lần tiếp cận này')
    abm, g, kh = cu['abm_id'] if cu else A.lay_sua(x, b.get('abm_id'))['id'], cu or {}, doc_int(b.get('kh') or 0, 'Loại', 0, 1)
    if cu and kh and not cu['kh']:
        raise Loi('Lần đã làm thì không chuyển lại thành kế hoạch được')
    d = dict(kh=kh, ngay=doc_ngay(b.get('ngay'), 'Ngày'), den=doc_ngay(b.get('den'), 'Đến ngày', False) if kh else '', kenh=M.doc_chon(b.get('kenh'), KENH, 'Kênh'), nguoi_id=doc_int(b.get('nguoi_id'), 'Người') or None, voi=chuoi(b.get('voi'), 200), nd=chuoi(b.get('nd'), 3000),
             link=doc_link(b.get('link'), 'Link tài liệu'), phan_hoi='' if kh else M.doc_chon(b.get('phan_hoi') or '', PHAN_HOI, 'Phản hồi'), tiep='' if kh else chuoi(b.get('tiep'), 500), tiep_ngay='' if kh else doc_ngay(b.get('tiep_ngay'), 'Ngày của việc tiếp theo', False))
    if not d['nd']:
        raise Loi('Ghi nội dung')
    if not kh and d['ngay'] > nay:
        raise Loi('Lần đã làm không được ở tương lai. Việc sắp làm thì ghi là kế hoạch')
    if d['den'] and d['den'] < d['ngay']:
        raise Loi('Đến ngày phải sau ngày bắt đầu')
    if bool(d['tiep']) != bool(d['tiep_ngay']):
        raise Loi('Việc tiếp theo cần đủ cả nội dung và ngày')
    if d['tiep'] and d['tiep_ngay'] < d['ngay']:
        raise Loi('Ngày của việc tiếp theo phải sau lần tiếp cận này')
    _khong_lien_he(d['voi'], d['nd'], d['tiep'])
    if d['nguoi_id'] and d['nguoi_id'] != g.get('nguoi_id') and not db.execute('SELECT 1 FROM dv_abm_nguoi WHERE id=? AND abm_id=? AND bo=0', (d['nguoi_id'], abm)).fetchone():
        raise Loi('Người đã chọn không còn trong hội đồng của khách này')
    if x.co('hm_giao'):
        d |= dict(lam_id=M.doc_nguoi(db, b.get('lam_id', g.get('lam_id', uid)), 'Người làm', g.get('lam_id')), tiep_lam_id=M.doc_nguoi(db, b.get('tiep_lam_id', g.get('tiep_lam_id')), 'Người làm việc tiếp theo', g.get('tiep_lam_id')) if d['tiep'] else None)
    else:  # người làm chỉ ghi phần của mình
        d |= dict(lam_id=g.get('lam_id') or uid, tiep_lam_id=(g.get('tiep_lam_id') or uid) if d['tiep'] else None)
    if (d['tiep'], d['tiep_ngay']) != (g.get('tiep', ''), g.get('tiep_ngay', '')):
        d['tiep_xong'] = 0
    if cu:
        sua(db, 'dv_abm_cham', cu['id'], d | dict(updated=luc))
    viec = 'Lên kế hoạch tiếp cận' if kh and not cu else 'Sửa kế hoạch tiếp cận' if kh else 'Đã tiếp cận' if not cu or cu['kh'] else 'Sửa lần tiếp cận'
    M.nk(db, 'abm', abm, uid, viec, f"{KENH[d['kenh']]}, {core.ngay_vn(d['ngay'])}: {d['nd'][:300]}")
    return cu['id'] if cu else chen(db, 'dv_abm_cham', d | dict(abm_id=abm, boi=uid, created=luc, updated=luc))


def xong_tiep(x, b):
    """Việc tiếp theo của một lần đã làm: đánh dấu xong. Kế hoạch thì phải ghi kết quả qua luu_cham."""
    c = _cham(x, b.get('id'))
    if c['kh'] or not c['tiep'] or c['tiep_xong']:
        raise Loi('Không có việc tiếp theo nào đang chờ ở lần này', 409)
    sua(x.db, 'dv_abm_cham', c['id'], dict(tiep_xong=1, updated=bay_gio()))
    M.nk(x.db, 'abm', c['abm_id'], x.user['id'], 'Xong việc tiếp theo', c['tiep'])


def bo_cham(x, b):
    c = _cham(x, b.get('id'))
    A.lay_sua(x, c['abm_id'])
    sua(x.db, 'dv_abm_cham', c['id'], dict(bo=1, updated=bay_gio()))
    M.nk(x.db, 'abm', c['abm_id'], x.user['id'], 'Bỏ một lần tiếp cận', f"{KENH[c['kenh']]}, {core.ngay_vn(c['ngay'])}")


def tao_chuoi(x, b):
    """{id, ngay} → số bước vừa thêm. Đang có chuỗi chưa làm xong, hoặc đã có chuỗi cùng ngày bắt đầu, thì không thêm nữa."""
    k, ngay, db, luc, uid = A.lay_sua(x, b.get('id')), doc_ngay(b.get('ngay') or hom_nay(), 'Ngày bắt đầu'), x.db, bay_gio(), x.user['id']
    if k['gd'] >= A.THANG:
        raise Loi(f"Khách đang ở giai đoạn {A.GD[k['gd']]}. Chuyển giai đoạn trước rồi mới lên chuỗi")
    if db.execute("SELECT 1 FROM dv_abm_cham WHERE abm_id=? AND bo=0 AND chuoi<>'' AND (kh=1 OR chuoi=?)", (k['id'], ngay)).fetchone():
        return 0
    for tu, den, kenh, nd in CHUOI:
        chen(db, 'dv_abm_cham', dict(abm_id=k['id'], kh=1, ngay=cong_ngay(ngay, tu), den=cong_ngay(ngay, den), kenh=kenh, nd=MAU + nd, lam_id=k['lam_id'] or uid, chuoi=ngay, boi=uid, created=luc, updated=luc))
    M.nk(db, 'abm', k['id'], uid, 'Tạo chuỗi 90 ngày', f'{len(CHUOI)} bước từ {core.ngay_vn(ngay)}')
    return len(CHUOI)
