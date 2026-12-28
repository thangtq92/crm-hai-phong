"""Hồ sơ dự án Dịch vụ: bảng dữ liệu dùng chung cho Master Context (dv_mc.py), gói, kênh, mục tiêu (dv_ho_so.py), nguồn lực và agency (dv_luc.py), skill và soạn lệnh cho AI (dv_skill.py).

Một nguồn sự thật: câu cấm và số đã chốt vẫn ở Kho tri thức (dv_tri), Master Context chỉ đọc sang, không chép lại.
Trạng thái một mục: 0 còn trống, 1 đề xuất, 2 đã chốt. Chỉ mục đã chốt mới được đưa vào lệnh cho AI như sự thật; mục đề xuất phải ghi rõ là chưa chốt."""
from . import core, dv_mkt as M

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_mc(id INTEGER PRIMARY KEY, phan TEXT NOT NULL UNIQUE, nd TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 0, nguon TEXT NOT NULL DEFAULT '', giu_id INTEGER, chot_boi INTEGER, chot_ten TEXT NOT NULL DEFAULT '', chot_ngay TEXT NOT NULL DEFAULT '',
  ra_lai TEXT NOT NULL DEFAULT '', pb INTEGER NOT NULL DEFAULT 0, chia INTEGER NOT NULL DEFAULT 0, boi INTEGER, updated TEXT NOT NULL, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_mc_pb(mc_id INTEGER NOT NULL, pb INTEGER NOT NULL, nd TEXT NOT NULL, tt INTEGER NOT NULL, nguon TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '', boi INTEGER, luc TEXT NOT NULL, PRIMARY KEY(mc_id, pb)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_goi(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, cho_ai TEXT NOT NULL DEFAULT '', van_de TEXT NOT NULL DEFAULT '', gom TEXT NOT NULL DEFAULT '', khong_gom TEXT NOT NULL DEFAULT '', ket_qua TEXT NOT NULL DEFAULT '', bang_chung TEXT NOT NULL DEFAULT '', gia TEXT NOT NULL DEFAULT '', mo_hinh TEXT NOT NULL DEFAULT 'b2b',
  bac TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 1, chia INTEGER NOT NULL DEFAULT 0, thu_tu INTEGER NOT NULL DEFAULT 0, boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_kenh(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, kenh TEXT NOT NULL DEFAULT 'khac', mo_hinh TEXT NOT NULL DEFAULT 'b2b', chang TEXT NOT NULL DEFAULT 'biet', cho_ai TEXT NOT NULL DEFAULT '', vai_tro TEXT NOT NULL DEFAULT '', nhip TEXT NOT NULL DEFAULT '', do_bang TEXT NOT NULL DEFAULT '',
  ben TEXT NOT NULL DEFAULT 'hp', lam_id INTEGER, dt_id INTEGER, ag_id INTEGER, chu_tk TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 0, danh_gia TEXT NOT NULL DEFAULT '', xet TEXT NOT NULL DEFAULT '', dung_khi TEXT NOT NULL DEFAULT '', chia INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_dich(id INTEGER PRIMARY KEY, tam TEXT NOT NULL, ky TEXT NOT NULL DEFAULT '', cha_id INTEGER, ten TEXT NOT NULL, do_bang TEXT NOT NULL DEFAULT '', tu_so REAL, den_so REAL, nay_so REAL, don_vi TEXT NOT NULL DEFAULT '', nay_luc TEXT NOT NULL DEFAULT '', vi_sao TEXT NOT NULL DEFAULT '', cs_id INTEGER, lam_id INTEGER,
  tt INTEGER NOT NULL DEFAULT 0, chia INTEGER NOT NULL DEFAULT 0, boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_nl(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, ai INTEGER NOT NULL, ky_nang TEXT NOT NULL, muc INTEGER NOT NULL, can INTEGER NOT NULL, bang TEXT NOT NULL DEFAULT '', huong TEXT NOT NULL DEFAULT '', chan TEXT NOT NULL DEFAULT '', xn TEXT NOT NULL DEFAULT '', boi INTEGER, ngay TEXT NOT NULL, updated TEXT NOT NULL, mau INTEGER NOT NULL DEFAULT 0, UNIQUE(loai, ai, ky_nang));
CREATE TABLE IF NOT EXISTS dv_ag(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, mang TEXT NOT NULL DEFAULT '', pham_vi TEXT NOT NULL DEFAULT '', dau_moi TEXT NOT NULL DEFAULT '', thue_boi TEXT NOT NULL DEFAULT 'khach', tu TEXT NOT NULL DEFAULT '', den TEXT NOT NULL DEFAULT '', giu_gi TEXT NOT NULL DEFAULT '', lam_id INTEGER,
  link TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 1, ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_ag_diem(ag_id INTEGER NOT NULL, ky TEXT NOT NULL, chat INTEGER, hen INTEGER, phoi INTEGER, hieu INTEGER, kq INTEGER, bach INTEGER, nx TEXT NOT NULL DEFAULT '', boi INTEGER, luc TEXT NOT NULL, PRIMARY KEY(ag_id, ky)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_sk(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, khi TEXT NOT NULL DEFAULT '', nhom TEXT NOT NULL DEFAULT '', vao TEXT NOT NULL DEFAULT '', buoc TEXT NOT NULL DEFAULT '', ra TEXT NOT NULL DEFAULT '', kiem TEXT NOT NULL DEFAULT '', mc TEXT NOT NULL DEFAULT '', khong TEXT NOT NULL DEFAULT '', vd TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', giu_id INTEGER,
  tt INTEGER NOT NULL DEFAULT 0, pb INTEGER NOT NULL DEFAULT 1, duyet INTEGER NOT NULL DEFAULT 1, boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_sk_dung(id INTEGER PRIMARY KEY, sk_id INTEGER NOT NULL, pb INTEGER NOT NULL, hm_id INTEGER, user_id INTEGER, luc TEXT NOT NULL, kq INTEGER, ly TEXT NOT NULL DEFAULT '', phut INTEGER, nx TEXT NOT NULL DEFAULT '', mau INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS dvdi_cha ON dv_dich(cha_id);
CREATE INDEX IF NOT EXISTS dvsd_sk ON dv_sk_dung(sk_id, id);
CREATE INDEX IF NOT EXISTS dvsd_hm ON dv_sk_dung(hm_id) WHERE hm_id IS NOT NULL;
"""
M.BANG |= {'goi': ('dv_goi', 'gói'), 'kenh': ('dv_kenh', 'kênh'), 'dich': ('dv_dich', 'mục tiêu'), 'ag': ('dv_ag', 'đơn vị thuê ngoài'), 'sk': ('dv_sk', 'skill')}
MO_HINH = {'b2b': 'Doanh nghiệp (B2B)', 'b2c': 'Bán lẻ, cá nhân', 'ca_hai': 'Cả hai'}
CHANG = {'biet': 'Biết tới', 'quan_tam': 'Quan tâm', 'can_nhac': 'Cân nhắc', 'mua': 'Quyết định mua', 'giu': 'Giữ và giới thiệu'}
TT_MUC = ('Còn trống', 'Đề xuất', 'Đã chốt')
