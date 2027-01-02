"""Kênh LinkedIn lãnh đạo của dự án Dịch vụ: hồ sơ từng kênh, cơ cấu nội dung, trục chủ đề và góc nhìn theo tuần, kết quả bài đã đăng. API ở api_dv_nh.py, ma trận tuần và số liệu ở dv_nh_tuan.py, câu đọc ở dv_nh_doc.py.

Bài vẫn là bài của Lịch nội dung (dv_bai, kênh 'in'), chỉ thêm hai cột nh_id, tuyen_id. Hồ sơ đi: 0 đang soạn -> 1 chờ chủ kênh duyệt -> 2 đã duyệt; 3 là tạm dừng.
Đã duyệt mà đổi dòng tiêu đề, giọng điệu hoặc rào chắn thì lời duyệt cũ không còn giá trị, hồ sơ về lại chờ duyệt."""
from . import core, dv_mkt as M, quyen
from .core import Loi, bay_gio, bo_dau_cau, chen, chuoi, doc_gio, doc_int, doc_ngay, hom_nay, nhat_ky, one, rows, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_nh(id INTEGER PRIMARY KEY, ma TEXT NOT NULL, lop INTEGER NOT NULL, ten TEXT NOT NULL, chu_id INTEGER, chu_dt INTEGER, chu_ten TEXT NOT NULL DEFAULT '', chuc TEXT NOT NULL DEFAULT '', tieu_de TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '',
  giong TEXT NOT NULL DEFAULT '', chu_de TEXT NOT NULL DEFAULT '', rao TEXT NOT NULL DEFAULT '', tu_bai INTEGER NOT NULL DEFAULT 1, den_bai INTEGER NOT NULL DEFAULT 1, thu TEXT NOT NULL DEFAULT '', gio TEXT NOT NULL DEFAULT '', viet_id INTEGER, duyet_id INTEGER,
  tt INTEGER NOT NULL DEFAULT 0, tra TEXT NOT NULL DEFAULT '', ky_ten TEXT NOT NULL DEFAULT '', ky_ngay TEXT NOT NULL DEFAULT '', ky_nd TEXT NOT NULL DEFAULT '', ky_link TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_nh_tuyen(id INTEGER PRIMARY KEY, nh_id INTEGER NOT NULL, ten TEXT NOT NULL, tl INTEGER NOT NULL, thu_tu INTEGER NOT NULL DEFAULT 0, bo INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_nh_tuan(tuan TEXT PRIMARY KEY, truc TEXT NOT NULL, boi INTEGER, updated TEXT NOT NULL, mau INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_nh_o(tuan TEXT NOT NULL, nh_id INTEGER NOT NULL, goc TEXT NOT NULL, bai_id INTEGER, boi INTEGER, updated TEXT NOT NULL, PRIMARY KEY(tuan, nh_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_nh_so(bai_id INTEGER PRIMARY KEY, hien INTEGER, tuong INTEGER, binh INTEGER, chia INTEGER, bam INTEGER, ngay TEXT NOT NULL, boi INTEGER, updated TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS dvnh_lop ON dv_nh(bo, lop, ma);
CREATE INDEX IF NOT EXISTS dvnt_nh ON dv_nh_tuyen(nh_id, bo, thu_tu);
"""
core.CHI_MUC += 'CREATE INDEX IF NOT EXISTS dvba_nh ON dv_bai(nh_id, tt) WHERE nh_id IS NOT NULL;\n'
M.BANG['nh'] = ('dv_nh', 'kênh lãnh đạo')

LOP = {1: 'Trang công ty', 2: 'CEO', 3: 'Lãnh đạo chuyên môn', 4: 'Kinh doanh'}
TT = ['Đang soạn', 'Chờ chủ kênh duyệt', 'Đã duyệt', 'Tạm dừng']
SOAN, CHO, DUYET, DUNG = range(4)
BUOC = {'gui': 'Gửi chủ kênh duyệt', 'duyet': 'Chủ kênh đã duyệt', 'tra': 'Chủ kênh yêu cầu sửa', 'dung': 'Tạm dừng', 'tiep': 'Mở lại kênh'}
DUYET_LAI = {'tieu_de': 'dòng tiêu đề', 'giong': 'giọng điệu', 'rao': 'rào chắn'}
TOI_DA, TUYEN_TOI_DA = 60, 12


# ---------- Ai xem, ai sửa ----------
def pham_vi(x):
    """Không xem cả dự án thì thấy kênh mình là chủ, viết, duyệt mặc định, hoặc đang có bài của mình."""
    if x.co('xem_het'):
        return 'k.bo=0', []
    return ('k.bo=0 AND (? IN(k.chu_id,k.viet_id,k.duyet_id,k.boi) OR EXISTS(SELECT 1 FROM dv_bai v WHERE v.nh_id=k.id AND v.bo=0 AND ? IN(v.viet_id,v.duyet_id,v.boi)))', [x.user['id']] * 2)


def lay(x, id_):
    dk, a = pham_vi(x)
    r = one(x.db.execute(f'SELECT k.* FROM dv_nh k WHERE k.id=? AND {dk}', (doc_int(id_, 'Mã kênh'), *a)))
    if not r:
        raise Loi('Không có kênh này, hoặc bạn không được xem', 404)
    return r


def can_giao(x):
    if not (x.co('hm_giao') and x.co('ghi')):
        raise Loi('Bạn chưa có quyền lập kế hoạch kênh lãnh đạo', 403)


def duoc_lam(k, user):
    if not quyen.co(user, 'ghi'):
        return []
    ql, khach = quyen.co(user, 'hm_giao'), quyen.co(user, 'hm_khach')
    ds = {SOAN: ['gui'], CHO: [], DUYET: ['dung'], DUNG: ['tiep']}[k['tt']] if ql else []
    if k['tt'] == CHO:
        ds = (['duyet'] if khach else []) + (['tra'] if khach or ql else []) + (['dung'] if ql else [])
    return ds + (['sua', 'bo'] if ql else [])


# ---------- Kênh ----------
def _chu(db, b, cu):
    """Chủ kênh: chu là '12' (người nội bộ), 'k5' (người phía khách) hoặc trống rồi ghi tên ở chu_ten."""
    from . import dv_ht
    v = str(b.get('chu') or '')
    if v[:1] == 'k':
        return dict(chu_id=None, chu_dt=dv_ht.doc_dt(db, v[1:], 'Chủ kênh', cu.get('chu_dt')), chu_ten='')
    if v:
        return dict(chu_id=M.doc_nguoi(db, v, 'Chủ kênh', cu.get('chu_id')), chu_dt=None, chu_ten='')
    return dict(chu_id=None, chu_dt=None, chu_ten=chuoi(b.get('chu_ten'), 80))


def doc_thu(v):
    if not isinstance(v, list):
        raise Loi('Ngày đăng trong tuần chưa đúng')
    return ','.join(str(i) for i in sorted({doc_int(i, 'Thứ', 0, 6) for i in v}))


def doc_tuyen(v):
    """[{id?, ten, tl}]: có khai thì tổng tỷ lệ phải đúng 100."""
    if not isinstance(v, list) or len(v) > TUYEN_TOI_DA or any(not isinstance(t, dict) for t in v):
        raise Loi(f'Tối đa {TUYEN_TOI_DA} tuyến nội dung')
    ds = [dict(id=doc_int(t.get('id'), 'Mã tuyến') or None, ten=chuoi(t.get('ten'), 120), tl=doc_int(t.get('tl'), 'Tỷ lệ', 0, 100)) for t in v if chuoi(t.get('ten')) or t.get('tl')]
    if any(not t['ten'] or not t['tl'] for t in ds):
        raise Loi('Mỗi tuyến cần tên và tỷ lệ lớn hơn 0')
    if len({bo_dau_cau(t['ten']) for t in ds}) < len(ds):
        raise Loi('Có hai tuyến trùng tên')
    if ds and (tong := sum(t['tl'] for t in ds)) != 100:
        raise Loi(f'Tổng tỷ lệ các tuyến đang là {tong}%, phải đúng 100%')
    return ds


def _ghi_tuyen(db, nh_id, ds):
    """Giữ nguyên mã tuyến đang có để bài đã gắn không mất chỗ; tuyến bỏ rồi khai lại cùng tên thì dùng lại mã cũ."""
    cu = rows(db.execute('SELECT id,ten,tl,thu_tu,bo FROM dv_nh_tuyen WHERE nh_id=?', (nh_id,)))
    theo_id, giu = {t['id']: t for t in cu}, set()
    theo_ten = {bo_dau_cau(t['ten']): t for t in sorted(cu, key=lambda t: -t['bo'])}
    if any(t['id'] and t['id'] not in theo_id for t in ds):
        raise Loi('Tuyến nội dung không thuộc kênh này')
    gui = {t['id'] for t in ds}
    for n, t in enumerate(ds):
        c = theo_id.get(t['id']) or theo_ten.get(bo_dau_cau(t['ten']))
        d = dict(ten=t['ten'], tl=t['tl'], thu_tu=n, bo=0)
        if c and c['id'] not in giu and (t['id'] or c['id'] not in gui):
            giu.add(c['id'])
            sua(db, 'dv_nh_tuyen', c['id'], d)
        else:
            giu.add(chen(db, 'dv_nh_tuyen', d | dict(nh_id=nh_id)))
    for t in cu:
        if t['id'] not in giu and not t['bo']:
            sua(db, 'dv_nh_tuyen', t['id'], dict(bo=1))


def luu(x, b):
    from . import dich_vu
    can_giao(x)
    db, cu = x.db, lay(x, b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Kênh')
    g = cu or {}
    d = dict(ma=chuoi(b.get('ma'), 20), lop=doc_int(b.get('lop'), 'Lớp kênh', 1, 4), ten=chuoi(b.get('ten'), 120), chuc=chuoi(b.get('chuc'), 120), tieu_de=chuoi(b.get('tieu_de'), 300), link=dich_vu.doc_link(b.get('link'), 'Link kênh'),
             giong=chuoi(b.get('giong'), 1000), chu_de=chuoi(b.get('chu_de'), 2000), rao=chuoi(b.get('rao'), 2000), tu_bai=doc_int(b.get('tu_bai'), 'Số bài mỗi tuần', 0, 14), den_bai=doc_int(b.get('den_bai') or b.get('tu_bai'), 'Số bài mỗi tuần', 0, 14), thu=doc_thu(b.get('thu') or []), gio=doc_gio(b.get('gio')),
             viet_id=M.doc_nguoi(db, b.get('viet_id'), 'Người viết', g.get('viet_id')), duyet_id=M.doc_nguoi(db, b.get('duyet_id'), 'Người duyệt', g.get('duyet_id')), **_chu(db, b, g))
    if not d['ma'] or not d['ten']:
        raise Loi('Nhập mã và tên kênh')
    if d['den_bai'] < d['tu_bai']:
        raise Loi('Số bài mỗi tuần: số đến phải bằng hoặc lớn hơn số từ')
    if d['duyet_id'] and d['duyet_id'] == d['viet_id']:
        raise Loi('Người duyệt phải khác người viết')
    if d['duyet_id'] and d['duyet_id'] != g.get('duyet_id') and d['duyet_id'] not in dich_vu.nguoi_duyet(db):
        raise Loi('Người được chọn chưa có quyền duyệt')
    khac = [r for r in db.execute('SELECT id,ma FROM dv_nh WHERE bo=0') if r[0] != g.get('id')]
    if any(r[1].lower() == d['ma'].lower() for r in khac):
        raise Loi(f"Mã {d['ma']} đã dùng cho kênh khác")
    if not cu and len(khac) >= TOI_DA:
        raise Loi(f'Tối đa {TOI_DA} kênh')
    tuyen = doc_tuyen(b['tuyen']) if 'tuyen' in b else None
    nd, doi = '', [t for k, t in DUYET_LAI.items() if cu and d[k] != cu[k]]
    if doi and cu['ky_ten']:
        d |= dict(ky_ten='', ky_ngay='', ky_nd='', ky_link='', tt=CHO if cu['tt'] == DUYET else cu['tt'])
        nd = f"Đổi {', '.join(doi)} nên cần chủ kênh duyệt lại. Lần duyệt trước: {cu['ky_ten']}, {core.ngay_vn(cu['ky_ngay'])}"
    i = M.ghi(db, 'nh', cu, d, x.user['id'])
    if tuyen is not None:
        _ghi_tuyen(db, i, tuyen)
        sua(db, 'dv_nh', i, dict(updated=bay_gio()))
    M.nk(db, 'nh', i, x.user['id'], 'Sửa hồ sơ' if cu else 'Thêm kênh', nd or (f"Đổi {', '.join(doi)}" if doi else ''))
    if not cu:
        nhat_ky(db, x.user['id'], 'Thêm kênh lãnh đạo', d['ten'])
    return i


def buoc(x, b):
    """{id, updated, viec, nd, ky_ten, ky_ngay, ky_link}: nơi duy nhất đổi trạng thái hồ sơ, trừ lần sửa làm mất hiệu lực lời duyệt."""
    from . import dich_vu
    k, viec, nd, db = lay(x, b.get('id')), b.get('viec'), chuoi(b.get('nd'), 1000), x.db
    if not isinstance(viec, str) or viec not in BUOC:
        raise Loi('Thao tác không hợp lệ')
    M.khop_ban(k, b, 'Kênh')  # người khác vừa sửa chữ thì phải đọc lại rồi mới ghi đã duyệt
    if viec not in duoc_lam(k, x.user):
        raise Loi(f'Hồ sơ đang ở "{TT[k["tt"]]}", hoặc bạn không có quyền làm bước này', 409 if x.co('hm_giao') and (viec != 'duyet' or x.co('hm_khach')) else 403)
    if viec == 'gui':
        if not k['tieu_de'] or not k['giong']:
            raise Loi('Điền dòng tiêu đề và giọng điệu trước khi gửi chủ kênh duyệt')
        d = dict(tt=CHO, tra='')
    elif viec == 'duyet':
        ten, ngay, link = chuoi(b.get('ky_ten'), 80), doc_ngay(b.get('ky_ngay') or hom_nay(), 'Ngày duyệt'), dich_vu.doc_link(b.get('ky_link'), 'Link bằng chứng')
        if not ten:
            raise Loi('Ghi tên người đã duyệt')
        if ngay > hom_nay():
            raise Loi('Ngày duyệt không được ở tương lai')
        if not (link or len(nd) >= 5):
            raise Loi('Cần bằng chứng: dán link, hoặc ghi chủ kênh xác nhận ở đâu')
        d = dict(tt=DUYET, tra='', ky_ten=ten, ky_ngay=ngay, ky_nd=nd, ky_link=link)
        nd = f'{ten}, {core.ngay_vn(ngay)}. {nd} {link}'.strip()
    elif viec == 'tra':
        if len(nd) < 5:
            raise Loi('Ghi rõ chủ kênh muốn sửa gì')
        d = dict(tt=SOAN, tra=nd)
    else:
        d = dict(tt=DUNG if viec == 'dung' else DUYET if k['ky_ten'] else SOAN)
    sua(db, 'dv_nh', k['id'], d | dict(updated=bay_gio()))
    M.nk(db, 'nh', k['id'], x.user['id'], BUOC[viec], nd)
    nhat_ky(db, x.user['id'], BUOC[viec], k['ten'])
    return d['tt']


def bo(x):
    can_giao(x)
    k = lay(x, x.body.get('id'))
    M.bo(x, 'nh')
    x.db.execute('UPDATE dv_bai SET nh_id=NULL,tuyen_id=NULL WHERE nh_id=? AND tt<5', (k['id'],))


# ---------- Bài gắn vào kênh ----------
def gan(x, b, kenh, cu):
    """{nh_id, tuyen_id} cho một bài. Không gửi thì giữ nguyên; bài không phải LinkedIn thì không có kênh lãnh đạo."""
    from . import dv_bai
    if kenh != 'in':
        return dict(nh_id=None, tuyen_id=None)
    cu_nh, cu_t = cu.get('nh_id'), cu.get('tuyen_id')
    nh = doc_int(b['nh_id'], 'Kênh lãnh đạo') or None if 'nh_id' in b else cu_nh
    t = doc_int(b['tuyen_id'], 'Tuyến nội dung') or None if 'tuyen_id' in b else cu_t if nh == cu_nh else None
    if nh != cu_nh:
        if cu_nh and cu['tt'] >= dv_bai.CHO:
            raise Loi('Bài đã gửi duyệt cho kênh này nên không đổi sang kênh khác. Rút về hoặc mở lại rồi hãy sửa', 409)
        if nh:
            lay(x, nh)
    if t and (t, nh) != (cu_t, cu_nh) and not x.db.execute('SELECT 1 FROM dv_nh_tuyen WHERE id=? AND nh_id=? AND bo=0', (t, nh)).fetchone():
        raise Loi('Tuyến nội dung không thuộc kênh đã chọn')
    return dict(nh_id=nh, tuyen_id=t if nh else None)
