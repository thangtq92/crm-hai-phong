"""Đối tác giới thiệu khách thuê phần mềm (YC-86): bảng dữ liệu, chính sách, tỷ lệ, hồ sơ đối tác, khách giới thiệu. Tiền: gt_tien.py. Trang của đối tác, tài khoản: gt_cong.py. Đường gọi: api_gioi_thieu.py.

Khác với người phía khách của dự án Dịch vụ (doi_tac.py): đối tác giới thiệu không thuộc dự án nào. Tài khoản, phiên, link mời dùng chung bảng dt_ của cổng, dòng nối có du_an_id = doi_tac.GT.
KHÔNG lưu số giấy tờ tùy thân, số tài khoản ngân hàng. Không xóa đối tác, khách hay khoản tiền: sai thì sửa hoặc ghi khoản âm."""
import sqlite3

from . import nen
from .nen import Loi, bay_gio, chen, chuoi, ghi, hom_nay, khong_dau, nhat_ky, one, rows, so_nguyen, sua
from .ns_nen import ngay as doc_ngay

MOI = 50
NHIEU = 500  # số lựa chọn nhiều nhất trong ô chọn
# khoản n (chưa trả) thu sau ngày chấm dứt hợp đồng: giữ trong sổ, không duyệt, không trả. Khoản hoàn đi theo khoản gốc: hoàn khoản cũ, hay khoản đã lỡ trả, thì vẫn trừ
NGAY_GOC = "COALESCE((SELECT CASE WHEN g.tt='tra' THEN '' ELSE g.ngay END FROM gt_khoan g WHERE g.id=n.goc_id),n.ngay)"
KHONG_TINH = f"""n.tt<>'tra' AND EXISTS(SELECT 1 FROM gt_dt q WHERE q.id=n.dt_id AND q.tt_hd='cham_dut' AND q.ngay_het<>'' AND {NGAY_GOC}>q.ngay_het)"""
VAN = 10_000  # tỷ lệ lưu bằng phần vạn: 40% là 4000
MAC = {'tu_ngay': '', 'moi': 4000, 'gia_han': 1500, 'thue': 1000}  # khi chưa đặt mốc nào
HD = {'chua': 'Chưa ký', 'hieu_luc': 'Đang hiệu lực', 'tam_dung': 'Tạm dừng', 'cham_dut': 'Đã chấm dứt'}
CHINH_SACH = """1. Công ty ký hợp đồng cộng tác viên bán hàng với từng đối tác giới thiệu.
2. Mỗi khách chỉ tính cho một đối tác, là người đã giới thiệu khách đó.
3. Hoa hồng tính trên số tiền trước VAT mà công ty đã thu của khách. Đơn hàng đầu tiên một mức, mỗi lần khách gia hạn sau đó một mức, trong suốt thời gian khách còn dùng phần mềm.
4. Công ty khấu trừ thuế thu nhập cá nhân trên tiền hoa hồng, khai báo cho đối tác và trả phần còn lại.
5. Khách được hoàn tiền hoặc hủy thì hoa hồng của khoản đó được trừ lại.
6. Đối tác xem doanh số, hoa hồng và tình trạng chi trả ở trang này bất cứ lúc nào."""
SCHEMA = """
-- ngay_het: ngày chấm dứt hợp đồng, chỉ có khi tt_hd='cham_dut'. Khoản thu tới hết ngày đó vẫn duyệt, trả; sau đó thì không tính
CREATE TABLE IF NOT EXISTS gt_dt(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, lien_he TEXT NOT NULL DEFAULT '', so_hd TEXT NOT NULL DEFAULT '', ngay_ky TEXT NOT NULL DEFAULT '', tt_hd TEXT NOT NULL DEFAULT 'chua', ngay_het TEXT NOT NULL DEFAULT '',
  ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER NOT NULL, tao TEXT NOT NULL);
-- Mỗi lần đổi là thêm một dòng, không sửa dòng cũ. Cùng tu_ngay thì dòng ghi sau được dùng
CREATE TABLE IF NOT EXISTS gt_ty_le(id INTEGER PRIMARY KEY, tu_ngay TEXT NOT NULL, moi INTEGER NOT NULL, gia_han INTEGER NOT NULL, thue INTEGER NOT NULL, boi INTEGER NOT NULL, tao TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS gt_chinh_sach(id INTEGER PRIMARY KEY, tu_ngay TEXT NOT NULL, nd TEXT NOT NULL, boi INTEGER NOT NULL, tao TEXT NOT NULL);
-- khoa: tên bỏ dấu, viết thường, để một khách không gắn hai lần. khach_thue_id: khách ở màn Khách thuê, có thì cũng chỉ gắn một lần
CREATE TABLE IF NOT EXISTS gt_khach(id INTEGER PRIMARY KEY, dt_id INTEGER NOT NULL REFERENCES gt_dt(id), ten TEXT NOT NULL, khoa TEXT NOT NULL UNIQUE, khach_thue_id INTEGER UNIQUE, ngay TEXT NOT NULL,
  ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER NOT NULL, tao TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS gtk_dt ON gt_khach(dt_id);
-- Tiền là số nguyên đồng. loai: moi | gia_han | hoan (số âm, goc_id là khoản được hoàn). ty_le, ty_thue: phần vạn, chép lại lúc ghi nên đổi tỷ lệ sau này không đụng tới. tt: cho | duyet | tra
CREATE TABLE IF NOT EXISTS gt_khoan(id INTEGER PRIMARY KEY, khach_id INTEGER NOT NULL REFERENCES gt_khach(id), dt_id INTEGER NOT NULL REFERENCES gt_dt(id), loai TEXT NOT NULL, goc_id INTEGER REFERENCES gt_khoan(id), ngay TEXT NOT NULL,
  truoc_vat INTEGER NOT NULL, vat INTEGER NOT NULL, ty_le INTEGER NOT NULL, ty_thue INTEGER NOT NULL, hoa_hong INTEGER NOT NULL, thue INTEGER NOT NULL, thuc_nhan INTEGER NOT NULL,
  so_ct TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT 'cho', duyet_luc TEXT NOT NULL DEFAULT '', duyet_boi INTEGER, tra_ngay TEXT NOT NULL DEFAULT '', tra_boi INTEGER,
  ma_gui TEXT NOT NULL UNIQUE, boi INTEGER NOT NULL, tao TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS gtn_dt ON gt_khoan(dt_id, ngay);
CREATE INDEX IF NOT EXISTS gtn_khach ON gt_khoan(khach_id);
CREATE INDEX IF NOT EXISTS gtn_goc ON gt_khoan(goc_id) WHERE goc_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS gtn_ngay ON gt_khoan(ngay);
CREATE INDEX IF NOT EXISTS gtn_tra ON gt_khoan(tra_ngay) WHERE tra_ngay<>'';
CREATE INDEX IF NOT EXISTS gtn_ct ON gt_khoan(so_ct);"""


def khoi_tao():
    d = nen.db()
    d.executescript(SCHEMA)
    if 'ngay_het' not in {r['name'] for r in d.execute('PRAGMA table_info(gt_dt)')}:  # bảng tạo từ bản trước
        d.execute("ALTER TABLE gt_dt ADD COLUMN ngay_het TEXT NOT NULL DEFAULT ''")


def so_trang(q):
    try:
        return min(10_000, max(1, int(q.get('trang') or 1)))
    except ValueError:
        raise Loi('Số trang chưa đúng') from None


def ma_loc(q, ten, cau):
    return so_nguyen(q[ten], cau) if q.get(ten) else 0


# ---------- Tỷ lệ và chính sách theo ngày hiệu lực ----------
def muc(d, ngay):
    """Mức áp dụng cho khoản thu ngày này."""
    return one(d.execute('SELECT tu_ngay,moi,gia_han,thue FROM gt_ty_le WHERE tu_ngay<=? ORDER BY tu_ngay DESC,id DESC LIMIT 1', (ngay,))) or dict(MAC)


def _phan_van(v, ten):
    if type(v) not in (int, float) or not 0 <= v <= 100 or abs(v * 100 - round(v * 100)) > 1e-6:
        raise Loi(f'{ten} từ 0 đến 100, nhiều nhất hai số lẻ')
    return round(v * 100)


def _tu_nay(v):
    ngay = doc_ngay(v, 'Ngày hiệu lực')
    if ngay < hom_nay():
        raise Loi('Ngày hiệu lực từ hôm nay trở đi')
    return ngay


def ds_ty_le(d):
    return {'nay': muc(d, hom_nay()), 'ds': rows(d.execute('SELECT t.id,t.tu_ngay,t.moi,t.gia_han,t.thue,t.tao,k.ten boi FROM gt_ty_le t LEFT JOIN tai_khoan k ON k.id=t.boi ORDER BY t.tu_ngay DESC,t.id DESC LIMIT ?', (MOI,)))}


def dat_ty_le(uid, b):
    o = {'tu_ngay': _tu_nay(b.get('tu_ngay')), 'moi': _phan_van(b.get('moi'), 'Tỷ lệ ký mới'), 'gia_han': _phan_van(b.get('gia_han'), 'Tỷ lệ gia hạn'), 'thue': _phan_van(b.get('thue'), 'Tỷ lệ thuế')}
    with ghi() as d:
        chen(d, 'gt_ty_le', o | {'boi': uid, 'tao': bay_gio()})
        nhat_ky(uid, 'Đổi tỷ lệ hoa hồng giới thiệu', f"Từ {o['tu_ngay']}: ký mới {o['moi'] / 100:g}%, gia hạn {o['gia_han'] / 100:g}%, thuế {o['thue'] / 100:g}%")


def chinh_sach(d):
    """Bản đang áp dụng hôm nay."""
    return one(d.execute('SELECT id,tu_ngay,nd FROM gt_chinh_sach WHERE tu_ngay<=? ORDER BY tu_ngay DESC,id DESC LIMIT 1', (hom_nay(),))) or {'id': 0, 'tu_ngay': '', 'nd': CHINH_SACH}


def ds_chinh_sach(d):
    return {'nay': chinh_sach(d), 'ds': rows(d.execute('SELECT c.id,c.tu_ngay,c.nd,c.tao,k.ten boi FROM gt_chinh_sach c LEFT JOIN tai_khoan k ON k.id=c.boi ORDER BY c.tu_ngay DESC,c.id DESC LIMIT 20'))}


def dat_chinh_sach(uid, b):
    ngay, nd = _tu_nay(b.get('tu_ngay')), str(b.get('nd') or '').replace('\r', '').strip()
    if not 20 <= len(nd) <= 10_000:
        raise Loi('Nội dung chính sách từ 20 đến 10.000 ký tự')
    with ghi() as d:
        chen(d, 'gt_chinh_sach', {'tu_ngay': ngay, 'nd': nd, 'boi': uid, 'tao': bay_gio()})
        nhat_ky(uid, 'Sửa chính sách hợp tác giới thiệu', f'Áp dụng từ {ngay}')


# ---------- Đối tác ----------
def mot_dt(d, id_):
    p = one(d.execute('SELECT * FROM gt_dt WHERE id=?', (so_nguyen(id_, 'Đối tác'),)))
    if not p:
        raise Loi('Không có đối tác này', 404)
    return p


def ds_dt(d, q):
    """Đối tác kèm số khách và tiền của mọi khoản đã ghi."""
    trang, tim = so_trang(q), '%' + chuoi(q.get('q'), 60) + '%'
    loc = "FROM gt_dt p WHERE p.ten LIKE ? OR p.so_hd LIKE ? OR p.lien_he LIKE ?"
    ds = rows(d.execute(f"""WITH p AS (SELECT p.* {loc} ORDER BY p.id DESC LIMIT ? OFFSET ?)
      SELECT p.id,p.ten,p.lien_he,p.so_hd,p.ngay_ky,p.tt_hd,p.ngay_het,p.ghi_chu,(SELECT COUNT(*) FROM gt_khach k WHERE k.dt_id=p.id) khach,EXISTS(SELECT 1 FROM dt_noi n WHERE n.du_an_id=0 AND n.dt_id=p.id AND n.bo='') vao,
        COALESCE(SUM(n.truoc_vat),0) doanh_so,COALESCE(SUM(n.hoa_hong),0) hoa_hong,COALESCE(SUM(n.thuc_nhan),0) thuc_nhan,COALESCE(SUM(CASE WHEN n.tt='tra' THEN n.thuc_nhan END),0) da_tra,COALESCE(SUM(CASE WHEN {KHONG_TINH} THEN n.thuc_nhan END),0) khong_tinh
      FROM p LEFT JOIN gt_khoan n ON n.dt_id=p.id GROUP BY p.id ORDER BY p.id DESC""", (tim, tim, tim, MOI, (trang - 1) * MOI)))
    return {'moi': MOI, 'trang': trang, 'tong': d.execute('SELECT COUNT(*) ' + loc, (tim, tim, tim)).fetchone()[0], 'ds': [p | {'con_lai': p['thuc_nhan'] - p['da_tra'] - p['khong_tinh'], 'ten_hd': HD[p['tt_hd']]} for p in ds]}


def luu_dt(uid, b):
    """{id?, ten, lien_he, so_hd, ngay_ky, tt_hd, ngay_het: bắt buộc khi cham_dut, ghi_chu} -> id."""
    o = {'ten': chuoi(b.get('ten'), 80), 'lien_he': chuoi(b.get('lien_he'), 120), 'so_hd': chuoi(b.get('so_hd'), 60), 'ngay_ky': doc_ngay(b.get('ngay_ky'), 'Ngày ký', rong=True), 'tt_hd': b.get('tt_hd'), 'ghi_chu': chuoi(b.get('ghi_chu'), 500)}
    if len(o['ten']) < 2:
        raise Loi('Nhập tên đối tác')
    if o['tt_hd'] not in list(HD):
        raise Loi('Chọn tình trạng hợp đồng')
    if o['tt_hd'] != 'chua' and not (o['so_hd'] and o['ngay_ky']):
        raise Loi('Hợp đồng đã ký thì cần số hợp đồng và ngày ký')
    if o['ngay_ky'] > hom_nay():
        raise Loi('Ngày ký chưa tới')
    o['ngay_het'] = doc_ngay(b.get('ngay_het'), 'Ngày chấm dứt') if o['tt_hd'] == 'cham_dut' else ''
    if o['ngay_het'] and not o['ngay_ky'] <= o['ngay_het'] <= hom_nay():
        raise Loi('Ngày chấm dứt phải từ ngày ký tới hôm nay')
    with ghi() as d:
        cu = mot_dt(d, b['id']) if b.get('id') else None
        if cu:
            sua(d, 'gt_dt', cu['id'], o)
        id_ = cu['id'] if cu else chen(d, 'gt_dt', o | {'boi': uid, 'tao': bay_gio()})
        nhat_ky(uid, 'Sửa đối tác giới thiệu' if cu else 'Thêm đối tác giới thiệu', f"{o['ten']}, hợp đồng: {HD[o['tt_hd']]}" + (f" từ {o['ngay_het']}" if o['ngay_het'] else ''))
    return id_


def co_hieu_luc(tt_hd, ngay_het, ngay):
    """Hợp đồng có bao khoản thu ngày này không. Đã chấm dứt thì khoản tới hết ngày chấm dứt vẫn tính; chưa ghi ngày chấm dứt thì None, chưa biết."""
    if tt_hd == 'cham_dut':
        return ngay <= ngay_het if ngay_het else None
    return tt_hd == 'hieu_luc'


def phan_biet(ds, ten='ten'):
    """Hai đối tác trùng tên thì ghi thêm số hợp đồng, chưa có thì mã đối tác, để người chọn không lẫn. ds: [{dt_id, so_hd, <ten>}]. Bỏ so_hd khỏi kết quả."""
    co = {}
    for r in ds:
        co.setdefault(r[ten].casefold(), set()).add(r['dt_id'])
    return [{k: v for k, v in r.items() if k != 'so_hd'} | ({ten: f"{r[ten]} ({r['so_hd'] or 'mã ' + str(r['dt_id'])})"} if len(co[r[ten].casefold()]) > 1 else {}) for r in ds]


# ---------- Khách giới thiệu ----------
def mot_khach(d, id_):
    k = one(d.execute('SELECT * FROM gt_khach WHERE id=?', (so_nguyen(id_, 'Khách'),)))
    if not k:
        raise Loi('Không có khách này', 404)
    return k


def ds_khach(d, q):
    trang, tim, dt = so_trang(q), '%' + khong_dau(chuoi(q.get('q'), 60)) + '%', ma_loc(q, 'dt', 'Đối tác')
    loc = 'FROM gt_khach k WHERE k.khoa LIKE ? AND (?=0 OR k.dt_id=?)'
    ds = rows(d.execute(f"""WITH k AS (SELECT k.* {loc} ORDER BY k.id DESC LIMIT ? OFFSET ?)
      SELECT k.id,k.ten,k.dt_id,k.khach_thue_id,k.ngay,k.ghi_chu,p.ten dt,COUNT(n.id) khoan,COALESCE(SUM(n.truoc_vat),0) doanh_so,COALESCE(SUM(n.hoa_hong),0) hoa_hong,COALESCE(SUM(n.loai='gia_han'),0) gia_han,COALESCE(MAX(n.ngay),'') cuoi
      FROM k JOIN gt_dt p ON p.id=k.dt_id LEFT JOIN gt_khoan n ON n.khach_id=k.id GROUP BY k.id ORDER BY k.id DESC""", (tim, dt, dt, MOI, (trang - 1) * MOI)))
    return {'moi': MOI, 'trang': trang, 'tong': d.execute('SELECT COUNT(*) ' + loc, (tim, dt, dt)).fetchone()[0], 'ds': ds}


def _co_khach_thue(d):
    return bool(d.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='khach_thue'").fetchone())


def chon(d):
    """Lựa chọn cho các hộp nhập: đối tác, khách đã gắn, khách ở màn Khách thuê chưa gắn cho ai."""
    thue = rows(d.execute('SELECT id,ten FROM khach_thue WHERE id NOT IN(SELECT khach_thue_id FROM gt_khach WHERE khach_thue_id IS NOT NULL) ORDER BY ten LIMIT ?', (NHIEU,))) if _co_khach_thue(d) else []
    dt = phan_biet(rows(d.execute('SELECT id,id dt_id,ten,so_hd FROM gt_dt ORDER BY ten LIMIT ?', (NHIEU,))))
    khach = phan_biet(rows(d.execute('SELECT k.id,k.ten,p.ten dt,p.id dt_id,p.so_hd FROM gt_khach k JOIN gt_dt p ON p.id=k.dt_id ORDER BY k.ten LIMIT ?', (NHIEU,))), 'dt')
    return {'dt': [{k: p[k] for k in ('id', 'ten')} for p in dt], 'khach': [{k: r[k] for k in ('id', 'ten', 'dt')} for r in khach], 'thue': thue}


def luu_khach(uid, b):
    """{id?, dt_id, ten, khach_thue_id?, ngay, ghi_chu} -> id. Đã có khoản tiền thì không chuyển sang đối tác khác được."""
    ten, ngay = ' '.join(chuoi(b.get('ten'), 80).split()), doc_ngay(b.get('ngay'), 'Ngày giới thiệu')
    khoa = ' '.join(khong_dau(ten).split())
    if len(ten) < 2 or not khoa:
        raise Loi('Nhập tên khách')
    if ngay > hom_nay():
        raise Loi('Ngày giới thiệu chưa tới')
    thue = so_nguyen(b['khach_thue_id'], 'Khách thuê') if b.get('khach_thue_id') else None
    try:
        with ghi() as d:
            cu, p = mot_khach(d, b['id']) if b.get('id') else None, mot_dt(d, b.get('dt_id'))
            if thue and not (_co_khach_thue(d) and d.execute('SELECT 1 FROM khach_thue WHERE id=?', (thue,)).fetchone()):
                raise Loi('Không có khách thuê này', 404)
            if cu and cu['dt_id'] != p['id'] and d.execute('SELECT 1 FROM gt_khoan WHERE khach_id=? LIMIT 1', (cu['id'],)).fetchone():
                raise Loi('Khách này đã có khoản hoa hồng nên không chuyển sang đối tác khác được', 409)
            o = {'dt_id': p['id'], 'ten': ten, 'khoa': khoa, 'khach_thue_id': thue, 'ngay': ngay, 'ghi_chu': chuoi(b.get('ghi_chu'), 300)}
            if cu:
                sua(d, 'gt_khach', cu['id'], o)
            id_ = cu['id'] if cu else chen(d, 'gt_khach', o | {'boi': uid, 'tao': bay_gio()})
            nhat_ky(uid, 'Sửa khách giới thiệu' if cu else 'Gắn khách với đối tác giới thiệu', f"Khách số {id_}, đối tác {p['ten']}")
    except sqlite3.IntegrityError:
        raise Loi('Khách này đã gắn với một đối tác. Mỗi khách chỉ một đối tác', 409) from None
    return id_
