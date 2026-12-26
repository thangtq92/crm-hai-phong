"""Cột, bảng riêng của Msmile và bước chuyển dữ liệu từ CRM Msmile bản cũ. Bước chuyển chỉ chạy một lần, lệch số thì giữ nguyên dữ liệu cũ."""
import json

COT = {
    # Số gộp từ đơn (gop.py ghi) và các cột mang từ danh sách khách cũ
    'customers': """ma_kh TEXT, page_dau TEXT DEFAULT '', sale_cu TEXT DEFAULT '', cskh_cu TEXT DEFAULT '', nhom_nap TEXT NOT NULL DEFAULT '',
      xac_minh INTEGER NOT NULL DEFAULT 0, so_don_mua INTEGER NOT NULL DEFAULT 0, so_bo INTEGER NOT NULL DEFAULT 0, tien_mua INTEGER NOT NULL DEFAULT 0,
      mua_dau TEXT NOT NULL DEFAULT '', mua_cuoi TEXT NOT NULL DEFAULT '', so_hoan INTEGER NOT NULL DEFAULT 0, so_doi INTEGER NOT NULL DEFAULT 0,
      ma_hay_mua TEXT NOT NULL DEFAULT '', mau_hay_mua TEXT NOT NULL DEFAULT '', hang TEXT NOT NULL DEFAULT ''""",
    'orders': "ma_don_cu TEXT, page TEXT NOT NULL DEFAULT '', sale_cu TEXT NOT NULL DEFAULT '', can_kiem TEXT NOT NULL DEFAULT ''",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS ads_ngay(id INTEGER PRIMARY KEY, ngay TEXT NOT NULL, tk TEXT NOT NULL, tk_id TEXT NOT NULL DEFAULT '', camp TEXT NOT NULL,
  nhom_qc TEXT NOT NULL DEFAULT '', nhom_id TEXT NOT NULL DEFAULT '', ma TEXT NOT NULL DEFAULT '', page TEXT NOT NULL DEFAULT '',
  toi_uu TEXT NOT NULL DEFAULT '', trang_thai TEXT NOT NULL DEFAULT '', chi INTEGER NOT NULL DEFAULT 0, hien_thi INTEGER NOT NULL DEFAULT 0,
  click INTEGER NOT NULL DEFAULT 0, tin_nhan INTEGER NOT NULL DEFAULT 0, don_fb INTEGER NOT NULL DEFAULT 0, dt_fb INTEGER NOT NULL DEFAULT 0,
  mess INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS ngan_sach_ads(id INTEGER PRIMARY KEY, tk TEXT NOT NULL, camp TEXT NOT NULL, nhom_qc TEXT NOT NULL DEFAULT '', kieu TEXT NOT NULL DEFAULT '',
  ngan_sach INTEGER NOT NULL DEFAULT 0, ma TEXT NOT NULL DEFAULT '', page TEXT NOT NULL DEFAULT '', mess INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS ds_dong(id INTEGER PRIMARY KEY, dong_so INTEGER NOT NULL, ngay TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', sdt TEXT NOT NULL DEFAULT '',
  dia_chi TEXT NOT NULL DEFAULT '', noi_dung TEXT NOT NULL DEFAULT '', ma TEXT NOT NULL DEFAULT '', so_luong INTEGER NOT NULL DEFAULT 0,
  dt_gop INTEGER NOT NULL DEFAULT 0, doanh_thu INTEGER NOT NULL DEFAULT 0, xac_nhan TEXT NOT NULL DEFAULT '', trang_thai TEXT NOT NULL DEFAULT '',
  ghi_chu TEXT NOT NULL DEFAULT '', sale TEXT NOT NULL DEFAULT '', page TEXT NOT NULL DEFAULT '', qc_id TEXT NOT NULL DEFAULT '',
  nhom_qc TEXT NOT NULL DEFAULT '', camp TEXT NOT NULL DEFAULT '', tk TEXT NOT NULL DEFAULT '', chot INTEGER NOT NULL DEFAULT 0, doi INTEGER NOT NULL DEFAULT 0,
  mess INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS van_don(ma_vd TEXT PRIMARY KEY, ngay TEXT NOT NULL, noi_dung TEXT NOT NULL DEFAULT '', san_pham TEXT NOT NULL DEFAULT '',
  ma TEXT NOT NULL DEFAULT '', tinh TEXT NOT NULL DEFAULT '', cod INTEGER NOT NULL DEFAULT 0, thuc_thu INTEGER NOT NULL DEFAULT 0, cuoc INTEGER NOT NULL DEFAULT 0,
  tt_goc TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT '', cod_sau INTEGER NOT NULL DEFAULT 0, page TEXT NOT NULL DEFAULT '', tk TEXT NOT NULL DEFAULT '',
  camp TEXT NOT NULL DEFAULT '', nhom_qc TEXT NOT NULL DEFAULT '', camp_uoc TEXT NOT NULL DEFAULT '', tinh_hoan INTEGER NOT NULL DEFAULT 0,
  mot_phan TEXT NOT NULL DEFAULT '', sdt TEXT NOT NULL DEFAULT '', ten_nhan TEXT NOT NULL DEFAULT '', dia_chi TEXT NOT NULL DEFAULT '', tu_hang INTEGER NOT NULL DEFAULT 0,
  ds_id INTEGER, customer_id INTEGER, cuu_tt TEXT NOT NULL DEFAULT '', cuu_ghi TEXT NOT NULL DEFAULT '', cuu_boi INTEGER, cuu_luc TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS nap_ads(id INTEGER PRIMARY KEY, luc TEXT NOT NULL, user_id INTEGER, tep TEXT NOT NULL DEFAULT '', bang TEXT NOT NULL,
  so INTEGER NOT NULL DEFAULT 0, tu TEXT NOT NULL DEFAULT '', den TEXT NOT NULL DEFAULT '', canh_bao TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS camp_ke_hoach(id INTEGER PRIMARY KEY, ngay TEXT NOT NULL, stt INTEGER NOT NULL, ma TEXT NOT NULL, tk TEXT NOT NULL DEFAULT '',
  page TEXT NOT NULL DEFAULT '', loai TEXT NOT NULL DEFAULT 'CBO', muc_tieu TEXT NOT NULL DEFAULT 'Tin nhắn mua hàng', ngan_sach INTEGER NOT NULL DEFAULT 250000,
  kieu TEXT NOT NULL DEFAULT 'moi', camp_goc TEXT NOT NULL DEFAULT '', ten_camp TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '',
  tt TEXT NOT NULL DEFAULT 'de_xuat', du_phong INTEGER NOT NULL DEFAULT 0, user_id INTEGER, sua_luc TEXT NOT NULL DEFAULT '', len_luc TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS camp_lenh(id INTEGER PRIMARY KEY, ngay TEXT NOT NULL, camp TEXT NOT NULL, tk TEXT NOT NULL DEFAULT '', hanh_dong TEXT NOT NULL,
  hang TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '', roas REAL, da_lam INTEGER NOT NULL DEFAULT 0, user_id INTEGER, luc TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS chia_dot(id INTEGER PRIMARY KEY, luc TEXT NOT NULL, user_id INTEGER, moi_ngay INTEGER NOT NULL, tu TEXT NOT NULL, den TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chia_khach(dot INTEGER NOT NULL, customer_id INTEGER NOT NULL, owner_id INTEGER NOT NULL, nhom TEXT NOT NULL, ngay TEXT NOT NULL,
  thu_hoi INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(dot, customer_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS fb_camp(id TEXT PRIMARY KEY, ten TEXT NOT NULL, tk TEXT NOT NULL DEFAULT '', tk_id TEXT NOT NULL DEFAULT '', ma TEXT NOT NULL DEFAULT '', page TEXT NOT NULL DEFAULT 'Chưa rõ',
  bat INTEGER NOT NULL DEFAULT 0, ngan_sach INTEGER NOT NULL DEFAULT 0, mess INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS fb_nhom(id TEXT PRIMARY KEY, ten TEXT NOT NULL, camp_id TEXT NOT NULL, ma TEXT NOT NULL DEFAULT '', page TEXT NOT NULL DEFAULT 'Chưa rõ', bat INTEGER NOT NULL DEFAULT 0,
  ngan_sach INTEGER NOT NULL DEFAULT 0, toi_uu TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS fb_qc(id TEXT PRIMARY KEY, ten TEXT NOT NULL DEFAULT '', nhom_id TEXT NOT NULL DEFAULT '', camp_id TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS fb_qc_ngay(ngay TEXT NOT NULL, qc_id TEXT NOT NULL, nhom_id TEXT NOT NULL DEFAULT '', camp_id TEXT NOT NULL, chi INTEGER NOT NULL DEFAULT 0, hien_thi INTEGER NOT NULL DEFAULT 0,
  click INTEGER NOT NULL DEFAULT 0, tin_nhan INTEGER NOT NULL DEFAULT 0, don_fb INTEGER NOT NULL DEFAULT 0, dt_fb INTEGER NOT NULL DEFAULT 0, nguon TEXT NOT NULL DEFAULT 'fb', PRIMARY KEY(ngay, qc_id));
CREATE TABLE IF NOT EXISTS fb_page(ten TEXT PRIMARY KEY, so TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fb_lenh(id INTEGER PRIMARY KEY, ma TEXT NOT NULL UNIQUE, loai TEXT NOT NULL, cap TEXT NOT NULL, doi_tuong TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', tk_id TEXT NOT NULL DEFAULT '',
  doi TEXT NOT NULL DEFAULT '[]', tham_so TEXT NOT NULL DEFAULT '{}', buoc TEXT NOT NULL DEFAULT '{}', tt TEXT NOT NULL DEFAULT 'cho', loi TEXT NOT NULL DEFAULT '', moi_id TEXT NOT NULL DEFAULT '',
  ke_hoach INTEGER, user_id INTEGER, luc TEXT NOT NULL, xong_luc TEXT NOT NULL DEFAULT '', hoan_tac INTEGER);
CREATE TABLE IF NOT EXISTS fb_anh(ma TEXT PRIMARY KEY, anh TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fb_mau(qc_id TEXT PRIMARY KEY, anh TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL);
"""

CHI_MUC = """
CREATE UNIQUE INDEX IF NOT EXISTS o_cu ON orders(ma_don_cu) WHERE ma_don_cu IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS c_ma ON customers(ma_kh) WHERE ma_kh IS NOT NULL;
CREATE INDEX IF NOT EXISTS c_mua ON customers(mua_cuoi);
CREATE INDEX IF NOT EXISTS ads_n ON ads_ngay(ngay);
CREATE INDEX IF NOT EXISTS fb_n_c ON fb_qc_ngay(camp_id);
CREATE INDEX IF NOT EXISTS fb_nh_c ON fb_nhom(camp_id);
CREATE INDEX IF NOT EXISTS o_ngay ON orders(substr(created,1,10));
CREATE INDEX IF NOT EXISTS ds_n ON ds_dong(ngay);
CREATE INDEX IF NOT EXISTS ds_s ON ds_dong(sdt);
CREATE INDEX IF NOT EXISTS vd_n ON van_don(ngay);
CREATE INDEX IF NOT EXISTS kh_n ON camp_ke_hoach(ngay);
CREATE INDEX IF NOT EXISTS fbl_l ON fb_lenh(luc);
CREATE UNIQUE INDEX IF NOT EXISTS cl_n ON camp_lenh(ngay, camp, tk);
"""


def _cot(c, bang):
    return {r[1] for r in c.execute(f'PRAGMA table_info({bang})')}


def can_truoc(c):
    return 'so_bo' in _cot(c, 'orders')


def _dem(c, cot):
    """Số khách, số đơn, tổng tiền, tổng số món trên đơn, số dòng món, tổng số món ở dòng, số mã hàng, tổng tiền quảng cáo và doanh số."""
    return tuple(c.execute(f"""SELECT (SELECT COUNT(*) FROM customers), COUNT(*), COALESCE(SUM(total),0), COALESCE(SUM({cot}),0),
        (SELECT COUNT(*) FROM don_dong), (SELECT COALESCE(SUM(so_luong),0) FROM don_dong), (SELECT COUNT(*) FROM san_pham),
        (SELECT COALESCE(SUM(chi),0) FROM ads_ngay), (SELECT COALESCE(SUM(doanh_thu),0) FROM ds_dong) FROM orders""").fetchone())


def truoc(c):
    from . import hang
    dau = _dem(c, 'so_bo')
    c.execute('BEGIN IMMEDIATE')
    try:
        for ten in ('d_ma', 'o_c', 'a_ngay'):  # cùng tên với chỉ mục của lõi nhưng khác cột, để lõi tạo lại
            c.execute(f'DROP INDEX IF EXISTS {ten}')
        c.execute('ALTER TABLE orders RENAME COLUMN so_bo TO so_luong')
        # Đơn cũ trống mô tả: ghép từ các món, không có món nào thì nói rõ
        for (oid,) in c.execute("SELECT id FROM orders WHERE TRIM(hang)=''").fetchall():
            mon = [dict(zip(('ma', 'mau_sac', 'size', 'so_luong'), r)) for r in c.execute('SELECT ma,mau_sac,size,so_luong FROM don_dong WHERE order_id=? ORDER BY id', (oid,))]
            c.execute('UPDATE orders SET hang=? WHERE id=?', (hang.mo_ta(mon) or 'Chưa rõ món (đơn cũ)', oid))
        # Màu thích: 'Xanh, Đen' -> ["xanh","den"]
        for (v,) in c.execute("SELECT DISTINCT mau_thich FROM customers").fetchall():
            c.execute('UPDATE customers SET mau_thich=? WHERE mau_thich IS ?', (json.dumps(hang.khoa_mau(str(v or '').replace('/', ',').split(','))), v))
        # Sản phẩm: bán nhiều đứng trước, chưa có tên thì dùng mã làm tên
        if 'thu_tu' not in _cot(c, 'san_pham'):
            c.execute('ALTER TABLE san_pham ADD COLUMN thu_tu INTEGER NOT NULL DEFAULT 0')
        ds = c.execute("""SELECT s.ma FROM san_pham s LEFT JOIN (SELECT d.ma, SUM(d.so_luong) n FROM don_dong d JOIN orders o ON o.id=d.order_id
            WHERE o.status NOT IN('Hủy đơn','Hoàn hàng') GROUP BY 1) b ON b.ma=s.ma ORDER BY COALESCE(b.n,0) DESC, s.ma DESC""").fetchall()
        c.executemany("UPDATE san_pham SET thu_tu=?, ten=CASE WHEN ten='' THEN ma ELSE ten END WHERE ma=?", [(i, r[0]) for i, r in enumerate(ds)])
        # Vai trò lạ của bản cũ (nếu có) thì để quyền thấp nhất, quản lý chỉnh lại sau
        c.execute("UPDATE users SET role='sale' WHERE role NOT IN('quanly','sale','marketing')")
        cuoi = _dem(c, 'so_luong')
        if dau != cuoi:
            raise SystemExit('Chuyển dữ liệu Msmile không khớp, đã giữ nguyên dữ liệu cũ')
        c.commit()
    except BaseException:
        c.rollback()
        raise
