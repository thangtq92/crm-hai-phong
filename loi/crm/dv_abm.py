"""Khách mục tiêu (ABM) của dự án Dịch vụ: danh sách công ty muốn thắng, giai đoạn, chấm điểm, hội đồng mua hàng, lần tiếp cận. API ở api_dv_abm.py, câu đọc ở dv_abm_doc.py, hội đồng và tiếp cận ở dv_abm_cham.py, nhập bảng ở dv_abm_nhap.py.

Chỉ dùng nội bộ: không đưa ra cổng đối tác, không giữ số điện thoại, email của người bên khách mục tiêu.
Giai đoạn chỉ đổi qua doi_gd(). Điểm do người chấm, máy chỉ cộng; điểm không tự đổi hạng."""
import re

from . import core, dv_ht, dv_mkt as M
from .core import Loi, bay_gio, bo_dau, chen, chuoi, doc_int, doc_ngay, hom_nay, nhat_ky, one, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_abm(id INTEGER PRIMARY KEY, ma TEXT NOT NULL, ten TEXT NOT NULL, nuoc TEXT NOT NULL DEFAULT '', thi_truong TEXT NOT NULL DEFAULT '', hang TEXT NOT NULL DEFAULT '', nhom TEXT NOT NULL DEFAULT '', vai TEXT NOT NULL DEFAULT '',
  nhu_cau TEXT NOT NULL DEFAULT '', tieu_chuan TEXT NOT NULL DEFAULT '', avl TEXT NOT NULL DEFAULT '', avl_chu TEXT NOT NULL DEFAULT '', bang_chung TEXT NOT NULL DEFAULT '', lam_id INTEGER, dt_id INTEGER, dt_chu TEXT NOT NULL DEFAULT '', cd_id INTEGER, ghi_chu TEXT NOT NULL DEFAULT '',
  gd INTEGER NOT NULL DEFAULT 0, gd_ngay TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '', d_qm INTEGER, d_dn INTEGER, d_ct INTEGER, d_tc INTEGER, d_ln INTEGER, diem_boi INTEGER, diem_luc TEXT NOT NULL DEFAULT '', diem_ly_do TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_abm_gd(id INTEGER PRIMARY KEY, abm_id INTEGER NOT NULL, gd INTEGER NOT NULL, ngay TEXT NOT NULL, ly_do TEXT NOT NULL DEFAULT '', boi INTEGER, luc TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS dvab_ma ON dv_abm(ma) WHERE bo=0;
CREATE INDEX IF NOT EXISTS dvab_gd ON dv_abm(bo, gd, hang);
CREATE INDEX IF NOT EXISTS dvab_lam ON dv_abm(lam_id);
CREATE INDEX IF NOT EXISTS dvab_cd ON dv_abm(cd_id) WHERE cd_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvabg_abm ON dv_abm_gd(abm_id, id);
CREATE INDEX IF NOT EXISTS dvabg_gd ON dv_abm_gd(gd, ngay);
"""
M.BANG['abm'] = ('dv_abm', 'khách mục tiêu')

GD = ['Nghiên cứu', 'Tiếp cận', 'Đã trao đổi', 'Có yêu cầu báo giá', 'Chào thầu', 'Thắng', 'Thua', 'Tạm dừng']
BAO_GIA, THANG = 3, 5  # từ THANG trở đi là đã đóng, đổi sang phải ghi lý do
HANG = {'A': 'A, làm riêng 1:1', 'B': 'B, nhóm nhỏ 1:Few', 'C': 'C, diện rộng 1:Many'}
AVL = {'chua': 'Chưa nộp', 'nop': 'Đang nộp hồ sơ', 'duyet': 'Đã được duyệt', 'tu_choi': 'Bị từ chối'}
TIEU_CHI = {'qm': ('Quy mô dự án', 20), 'dn': ('Khả năng đáp ứng', 25), 'ct': ('Mức cạnh tranh', 15), 'tc': ('Khả năng tiếp cận', 20), 'ln': ('Biên lợi nhuận', 20)}
TEN = {'ma': 'Mã', 'ten': 'Tên', 'nuoc': 'Nước', 'thi_truong': 'Thị trường', 'hang': 'Hạng', 'nhom': 'Nhóm sản phẩm', 'vai': 'Vai trò chuỗi giá trị', 'nhu_cau': 'Nhu cầu', 'tieu_chuan': 'Tiêu chuẩn và rào cản', 'avl': 'Danh sách nhà cung cấp (AVL)', 'avl_chu': 'Ghi thêm về AVL',
       'bang_chung': 'Bằng chứng dùng được', 'lam_id': 'Người phụ trách', 'dt_id': 'Lãnh đạo đại diện', 'dt_chu': 'Lãnh đạo đại diện', 'cd_id': 'Chiến dịch', 'ghi_chu': 'Ghi chú'}
DAI = {'ten': 200, 'nuoc': 80, 'thi_truong': 120, 'nhom': 160, 'vai': 120, 'nhu_cau': 2000, 'tieu_chuan': 2000, 'avl_chu': 200, 'bang_chung': 3000, 'dt_chu': 120, 'ghi_chu': 4000}

# Giữa hai chữ số được có tới ba dấu ngăn: "(090) 000 0001", "+84 (0) 900 000 001". Mọi phép lặp đều có chặn trên, riêng email chỉ bắt đầu ở đầu một cụm, nên chuỗi dài không làm chậm
_N, _SO_VN = r'[\s.()–-]{0,3}', r'(?:[35789](?:[\s.()–-]{0,3}\d){8}|2(?:[\s.()–-]{0,3}\d){9})(?!\d)'  # di động 9 số, máy bàn 10 số, chưa kể số 0 hoặc 84 đứng đầu
LIEN_HE = re.compile('|'.join((r'(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+',
                               rf'(?<!\d)(?:(?:\+|00){_N}84{_N}(?:0{_N})?|0{_N}){_SO_VN}',  # kể cả viết dính chữ hay sau gạch chéo: Zalo09..., LH/09...
                               rf'(?<![\d.,])84(?!\.)[\s()-]{{0,3}}(?:0{_N})?{_SO_VN}(?!\s?(?:đ\b|đồng|vn[dđ]|usd))',  # 84 không có dấu cộng; 84.900.000.001 đồng là tiền
                               r'(?<!\d)\+\d(?:[\s.()-]{0,3}\d){8,12}', r'(?<![\w/.,])00[\s.-]?\d(?:[\s.()-]{0,3}\d){8,12}', r'(?<![\w/.,])0(?:[\s.()-]{0,2}\d){8,9}\d*')), re.I)
KHONG_PHAI = re.compile(r'\b\d{1,2}([-./])\d{1,2}\1(?:19|20)\d\d\b(?![-.]?\d)'  # ngày tháng
                        r'|\b(?:mst|msdn|mã số(?: thuế| doanh nghiệp| dn)?|mã doanh nghiệp|(?:giấy )?(?:đkkd|đăng ký kinh doanh)|tax (?:code|id)|business (?:code|id))(?: số)?\W{0,3}\d(?:[ .]?\d){9}(?:-?\d{3})?(?!\d)'  # mã số công ty: 10 số, chi nhánh thêm 3 số
                        r'|\b(?:mã đơn(?: hàng)?|số đơn(?: hàng)?|đơn(?: đặt)? hàng|hợp đồng|hóa đơn|hoá đơn|số seri|serial|mã vạch|mã hàng)(?: số)?\W{0,3}(?:[a-z]{1,6}[-/]?)?\d{6,20}(?!\d)', re.I)  # mã đơn, mã chứng từ viết liền
DUONG_DAN = re.compile(r'(?:https?://|www\.|(?<![\w.-])[\w-]+(?:\.[\w-]+)*\.(?:com|vn|net|org|jp|sg|io)/)[^\s,;]*', re.I)
GOI_QUA = re.compile(r'zalo|wa\.me|whatsapp|viber|tel|phone|sdt|mobile', re.I)  # đường dẫn mở cuộc gọi, khung chat: số bên trong vẫn là số điện thoại


def _ngoai_le(s):
    """Chữ cùng độ dài, che các con số chắc chắn không phải số điện thoại: ngày tháng, mã số công ty, mã đơn, mã bài trong đường dẫn."""
    s = DUONG_DAN.sub(lambda m: m[0] if GOI_QUA.search(m[0]) else re.sub(r'\d', '_', m[0]), s or '')
    return KHONG_PHAI.sub(lambda m: '_' * len(m[0]), s)


def lien_he(s):
    """Các số điện thoại, email có trong chữ, viết liền để so được với nhau."""
    return {re.sub(r'[\s.()–-]', '', s[m.start():m.end()]).lower() for m in LIEN_HE.finditer(_ngoai_le(s))}


def bo_lien_he(s):
    """Chữ sau khi bỏ số điện thoại, email. Phần còn lại giữ nguyên."""
    for m in reversed(list(LIEN_HE.finditer(_ngoai_le(s)))):
        s = s[:m.start()] + '[đã bỏ liên lạc]' + s[m.end():]
    return s


def cam_lien_he(*cap):
    """Mỗi cặp là (chữ mới, chữ đang có). Chỉ chặn liên lạc mới thêm: ghi chú cũ đã có thì vẫn sửa được ô khác, máy không tự xóa."""
    if any(lien_he(moi) - lien_he(cu) for moi, cu in cap):
        raise Loi('Không lưu số điện thoại, email của người bên khách. Chỉ ghi link LinkedIn ở hội đồng mua hàng')


def thay_het(x):
    """Cả danh sách khách chỉ dành cho cấp quản lý: xem cả dự án và là người duyệt. Điều phối, kế toán xem cả dự án nhưng không duyệt nên không thấy."""
    return x.co('xem_het') and x.co('hm_duyet')


def la_ql(x):
    return thay_het(x) and x.co('hm_giao') and x.co('ghi')


def pham_vi(x):
    """(điều kiện, tham số). Không thấy cả danh sách thì chỉ thấy khách mình phụ trách, hoặc đang có việc tiếp cận giao cho mình."""
    if thay_het(x):
        return 'k.bo=0', []
    return ('k.bo=0 AND (k.lam_id=? OR EXISTS(SELECT 1 FROM dv_abm_cham c WHERE c.abm_id=k.id AND c.bo=0 AND (c.kh=1 AND c.lam_id=? OR c.kh=0 AND c.tiep_xong=0 AND c.tiep_lam_id=?)))', [x.user['id']] * 3)


def lay(x, id_):
    dk, a = pham_vi(x)
    r = one(x.db.execute(f'SELECT k.* FROM dv_abm k WHERE k.id=? AND {dk}', (doc_int(id_, 'Mã'), *a)))
    if not r:
        raise Loi('Không có khách này, hoặc bạn không được xem', 404)
    return r


def sua_duoc(x, k):
    return x.co('ghi') and (la_ql(x) or k['lam_id'] == x.user['id'])


def lay_sua(x, id_):
    k = lay(x, id_)
    if not sua_duoc(x, k):
        raise Loi('Chỉ người phụ trách khách này hoặc người lập kế hoạch sửa được', 403)
    return k


def can_giao(x):
    if not la_ql(x):
        raise Loi('Phần này dành cho cấp quản lý dự án: cần quyền duyệt và quyền giao người làm', 403)


def chuan_ma(v):
    return re.sub(r'\s+', '', chuoi(v, 30)).upper()


def chuan_nhom(v):
    """'A / B, C' → 'A, B, C'. Để lọc được từng nhóm."""
    return ', '.join(dict.fromkeys(t for t in (re.sub(r'\s+', ' ', p).strip() for p in re.split(r'[/,;\n]+', v)) if t))


def chuan_tt(v):
    """'Miền Bắc &  Miền Nam' → 'Miền Bắc & Miền Nam'. Một khách ở nhiều thị trường thì ngăn bằng dấu &."""
    return ' & '.join(dict.fromkeys(t for t in (re.sub(r'\s+', ' ', p).strip() for p in v.split('&')) if t))


def _ma_moi(db):
    n = max([int(m[1]) for r in db.execute("SELECT ma FROM dv_abm WHERE ma LIKE 'KH-%'") if (m := re.fullmatch(r'KH-(\d{1,6})', r[0]))], default=0)
    return f'KH-{n + 1:03d}'


def _doc(x, b, g):
    """Các ô gửi lên → cột. Ô không gửi thì giữ như g (dòng đang có, hoặc rỗng)."""
    db, d = x.db, {k: chuoi(b.get(k, g.get(k)), n) for k, n in DAI.items()}
    d['ten'], d['nhom'], d['thi_truong'] = re.sub(r'\s+', ' ', d['ten']), chuan_nhom(d['nhom']), chuan_tt(d['thi_truong'])
    d['ma'] = chuan_ma(b.get('ma', g.get('ma'))) or g.get('ma') or _ma_moi(db)
    for k, ds in (('hang', HANG), ('avl', AVL)):
        d[k] = chuoi(b.get(k, g.get(k)), 20)
        if d[k]:
            M.doc_chon(d[k], ds, TEN[k])
    if not d['ten']:
        raise Loi('Nhập tên khách')
    cam_lien_he(*((d[k], g.get(k)) for k in DAI))
    if la_ql(x):
        d |= dict(lam_id=M.doc_nguoi(db, b.get('lam_id', g.get('lam_id')), 'Người phụ trách', g.get('lam_id')), dt_id=dv_ht.doc_dt(db, b.get('dt_id', g.get('dt_id')), 'Lãnh đạo đại diện', g.get('dt_id')),
                  cd_id=M.doc_gan(db, 'cd', b.get('cd_id', g.get('cd_id')), g.get('cd_id')))
    else:  # người làm không tự giao cho người khác, không gắn vào chỗ mình không thấy
        d |= {k: g.get(k) for k in ('dt_id', 'cd_id')} | {'lam_id': g['lam_id'] if g else x.user['id']}
    return d


def luu(x, b, viec='', im=False):
    """Thêm hoặc sửa. viec: tên việc trong lịch sử, im: không ghi nhật ký chung (nhập cả bảng thì ghi một dòng)."""
    if not x.co('ghi'):
        raise Loi('Bạn chỉ được xem', 403)
    db, uid, cu = x.db, x.user['id'], lay_sua(x, b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Khách này')
    d = _doc(x, b, cu or {})
    if (not cu or cu['ma'] != d['ma']) and (t := db.execute('SELECT ten FROM dv_abm WHERE ma=? AND bo=0', (d['ma'],)).fetchone()):
        raise Loi(f"Mã {d['ma']} đang dùng cho {t[0]}" if thay_het(x) else f"Mã {d['ma']} đã có, đặt mã khác", 409)
    i = M.ghi(db, 'abm', cu, d | ({} if cu else dict(gd=0, gd_ngay=hom_nay())), uid)
    if not cu:
        _ghi_gd(db, i, 0, hom_nay(), '', uid)
    doi = ', '.join(dict.fromkeys(TEN[k] for k in d if d[k] != cu[k])) if cu else ''
    if not cu or doi:
        M.nk(db, 'abm', i, uid, viec or ('Sửa' if cu else 'Thêm khách'), doi)
    if not im:
        nhat_ky(db, uid, 'Sửa khách mục tiêu' if cu else 'Thêm khách mục tiêu', d['ten'])
    return i


def _ghi_gd(db, i, gd, ngay, ly_do, uid):
    chen(db, 'dv_abm_gd', dict(abm_id=i, gd=gd, ngay=ngay, ly_do=ly_do, boi=uid, luc=bay_gio()))


def doi_gd(x, b):
    """{id, gd, ngay, ly_do, updated}: nơi duy nhất đổi giai đoạn."""
    k, gd = lay_sua(x, b.get('id')), doc_int(b.get('gd'), 'Giai đoạn', 0, len(GD) - 1)
    M.khop_ban(k, b, 'Khách này')
    ly_do, ngay = chuoi(b.get('ly_do'), 1000), doc_ngay(b.get('ngay') or hom_nay(), 'Ngày chuyển')
    cam_lien_he((ly_do, ''))
    if gd == k['gd']:
        raise Loi(f'Khách đang ở giai đoạn {GD[gd]}')
    if gd >= THANG and len(ly_do) < 5:
        raise Loi(f'Chuyển sang {GD[gd]} thì phải ghi rõ lý do')
    if ngay > hom_nay():
        raise Loi('Ngày chuyển không được ở tương lai')
    if ngay < k['gd_ngay']:
        raise Loi(f"Ngày chuyển phải từ {core.ngay_vn(k['gd_ngay'])}, ngày vào giai đoạn {GD[k['gd']]}")
    sua(x.db, 'dv_abm', k['id'], dict(gd=gd, gd_ngay=ngay, ly_do=ly_do, updated=bay_gio()))
    _ghi_gd(x.db, k['id'], gd, ngay, ly_do, x.user['id'])
    M.nk(x.db, 'abm', k['id'], x.user['id'], f"Chuyển từ {GD[k['gd']]} sang {GD[gd]}", ly_do)
    nhat_ky(x.db, x.user['id'], f'Khách mục tiêu sang {GD[gd]}', k['ten'])
    return gd


def tong_diem(k):
    """Tổng 100, hoặc None khi còn phần chưa chấm."""
    ds = [k['d_' + t] for t in TIEU_CHI]
    return None if None in ds else sum(ds)


def cham_diem(x, b):
    """{id, diem {qm, dn, ct, tc, ln}, ly_do}. Phần để trống là chưa chấm, không tự điền."""
    k, v = lay_sua(x, b.get('id')), b.get('diem')
    M.khop_ban(k, b, 'Khách này')
    if not isinstance(v, dict) or set(v) - set(TIEU_CHI):
        raise Loi('Phần điểm không hợp lệ')
    d = {'d_' + t: None if v.get(t) in (None, '') else doc_int(v[t], ten, 0, cao) for t, (ten, cao) in TIEU_CHI.items()}
    ly_do = chuoi(b.get('ly_do'), 1000)
    if all(n is None for n in d.values()):
        raise Loi('Nhập điểm ít nhất một phần')
    if len(ly_do) < 5:
        raise Loi('Ghi vì sao chấm như vậy, để người sau hiểu')
    cam_lien_he((ly_do, ''))
    sua(x.db, 'dv_abm', k['id'], d | dict(diem_boi=x.user['id'], diem_luc=bay_gio(), diem_ly_do=ly_do, updated=bay_gio()))
    tong = tong_diem(d)
    phan = ', '.join(f"{ten.lower()} {d['d_' + t] if d['d_' + t] is not None else 'chưa chấm'}/{cao}" for t, (ten, cao) in TIEU_CHI.items())
    M.nk(x.db, 'abm', k['id'], x.user['id'], f'Chấm điểm: {tong}/100' if tong is not None else 'Chấm điểm, chưa đủ các phần', f'{ly_do}\n{phan}')
    return tong


def bo(x):
    k = lay_sua(x, x.body.get('id'))
    can_giao(x)
    M.bo(x, 'abm')
    M.nk(x.db, 'abm', k['id'], x.user['id'], 'Bỏ khách khỏi danh sách')


def khop_ten(db):
    """({tên bỏ dấu: mã} tài khoản đang làm, như vậy cho người phía khách thuê). Tên trùng thì None: không tự khớp."""
    ra = []
    for sql in ('SELECT id,name FROM users WHERE active=1', 'SELECT id,ten FROM dv_dt WHERE bo=0'):
        kq = {}
        for i, ten in db.execute(sql):
            kq[bo_dau(ten)] = None if bo_dau(ten) in kq else i
        ra.append(kq)
    return ra
