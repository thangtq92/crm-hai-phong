"""Bảng dữ liệu riêng của Vinalift: bàn giao từ marketing, cơ hội, báo giá, yêu cầu tài liệu, thiết bị khách đang dùng, hồ sơ công ty, phiếu thông số kỹ thuật, sổ bằng chứng.
Khách là dòng của Khách mục tiêu (dv_abm trong lõi), ở đây chỉ ghi thêm chứ không chép lại. Số tiền do người nhập, thiếu tỷ giá thì không quy đổi."""
import json

CAN_BANG = ('dv_abm',)  # trigger vl_xoa_khach dưới đây gắn vào bảng này của lõi

# Người nghỉ thì các dòng còn phải làm chuyển cho người nhận, xem dv_mkt.nghi. Cơ hội Hoãn (bước 6) sẽ mở lại nên cũng chuyển; Thắng, Thua giữ tên người đã làm
CHUYEN_NGHI = (('vl_giao', 'den_id', 'tt=0'), ('vl_ch', 'lam_id', 'bo=0 AND buoc NOT IN(4,5)'), ('vl_yc', 'lam_id', 'bo=0 AND tt<2'), ('vl_bc', 'giu_id', 'bo=0'))

SCHEMA = """
CREATE TABLE IF NOT EXISTS vl_giao(id INTEGER PRIMARY KEY, abm_id INTEGER NOT NULL, ten TEXT NOT NULL, tom_tat TEXT NOT NULL, thieu TEXT NOT NULL DEFAULT '', den_id INTEGER, han TEXT NOT NULL, tt INTEGER NOT NULL DEFAULT 0,
  ma_tra TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '', xong_luc TEXT NOT NULL DEFAULT '', xong_boi INTEGER, ch_id INTEGER, boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vl_ch(id INTEGER PRIMARY KEY, ma TEXT NOT NULL, abm_id INTEGER NOT NULL, giao_id INTEGER, ten TEXT NOT NULL, buoc INTEGER NOT NULL DEFAULT 0, buoc_ngay TEXT NOT NULL, lam_id INTEGER,
  thiet_bi TEXT NOT NULL DEFAULT '', tai REAL, khau_do REAL, so_luong INTEGER, noi TEXT NOT NULL DEFAULT '', kieu_mua TEXT NOT NULL DEFAULT '', han_nop TEXT NOT NULL DEFAULT '', chot_ngay TEXT NOT NULL DEFAULT '',
  gia_tri INTEGER, tien_te TEXT NOT NULL DEFAULT 'VND', ty_gia REAL, xac_suat INTEGER, incoterms TEXT NOT NULL DEFAULT '', noi_giao TEXT NOT NULL DEFAULT '', thanh_toan TEXT NOT NULL DEFAULT '', chung_chi TEXT NOT NULL DEFAULT '',
  doi_thu TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', dg TEXT NOT NULL DEFAULT '{}', tiep TEXT NOT NULL DEFAULT '', tiep_ngay TEXT NOT NULL DEFAULT '', ma_ly_do TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '',
  dong_ngay TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS vl_buoc(id INTEGER PRIMARY KEY, ch_id INTEGER NOT NULL, buoc INTEGER NOT NULL, ngay TEXT NOT NULL, ly_do TEXT NOT NULL DEFAULT '', boi INTEGER, luc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vl_bg(id INTEGER PRIMARY KEY, ch_id INTEGER NOT NULL, ban INTEGER NOT NULL, gia INTEGER NOT NULL, tien_te TEXT NOT NULL, ngay TEXT NOT NULL, hieu_luc TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '',
  ghi_chu TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 0, duyet_id INTEGER, duyet_luc TEXT NOT NULL DEFAULT '', tra TEXT NOT NULL DEFAULT '', gui_ngay TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vl_yc(id INTEGER PRIMARY KEY, ch_id INTEGER NOT NULL, loai TEXT NOT NULL, nd TEXT NOT NULL, han TEXT NOT NULL DEFAULT '', lam_id INTEGER, tt INTEGER NOT NULL DEFAULT 0, link TEXT NOT NULL DEFAULT '',
  kq TEXT NOT NULL DEFAULT '', xong_luc TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS vl_tb(id INTEGER PRIMARY KEY, abm_id INTEGER NOT NULL, ch_id INTEGER, ten TEXT NOT NULL, hang TEXT NOT NULL DEFAULT '', cua_minh INTEGER NOT NULL DEFAULT 1, seri TEXT NOT NULL DEFAULT '', tai REAL, noi TEXT NOT NULL DEFAULT '',
  ngay TEXT NOT NULL DEFAULT '', bao_hanh TEXT NOT NULL DEFAULT '', chu_ky INTEGER, bao_tri TEXT NOT NULL DEFAULT '', chung_chi TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS vl_ct(abm_id INTEGER PRIMARY KEY, ten_qt TEXT NOT NULL DEFAULT '', ma_thue TEXT NOT NULL DEFAULT '', web TEXT NOT NULL DEFAULT '', nganh TEXT NOT NULL DEFAULT '', quy_mo TEXT NOT NULL DEFAULT '', me_id INTEGER,
  quoc_gia TEXT NOT NULL DEFAULT '', ngon_ngu TEXT NOT NULL DEFAULT '', tien_te TEXT NOT NULL DEFAULT '', thanh_toan TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vl_pts(ch_id INTEGER PRIMARY KEY, loai TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '{}', boi INTEGER, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vl_bc(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, ten TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', ma_so TEXT NOT NULL DEFAULT '', noi_cap TEXT NOT NULL DEFAULT '', het_han TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '',
  quyen TEXT NOT NULL DEFAULT '', giu_id INTEGER, han TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 0, duyet_id INTEGER, duyet_luc TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS vlbc_loc ON vl_bc(bo, loai, tt);
CREATE UNIQUE INDEX IF NOT EXISTS vlgiao_cho ON vl_giao(abm_id) WHERE tt=0;
CREATE INDEX IF NOT EXISTS vlgiao_abm ON vl_giao(abm_id, id);
CREATE UNIQUE INDEX IF NOT EXISTS vlch_ma ON vl_ch(ma);
CREATE INDEX IF NOT EXISTS vlch_abm ON vl_ch(abm_id, bo);
CREATE INDEX IF NOT EXISTS vlch_buoc ON vl_ch(bo, buoc, chot_ngay);
CREATE INDEX IF NOT EXISTS vlch_lam ON vl_ch(lam_id, bo);
CREATE INDEX IF NOT EXISTS vlbuoc_ch ON vl_buoc(ch_id, id);
CREATE UNIQUE INDEX IF NOT EXISTS vlbg_ban ON vl_bg(ch_id, ban);
CREATE INDEX IF NOT EXISTS vlyc_ch ON vl_yc(ch_id, bo);
CREATE INDEX IF NOT EXISTS vlyc_lam ON vl_yc(lam_id, tt) WHERE bo=0;
CREATE INDEX IF NOT EXISTS vltb_abm ON vl_tb(abm_id, bo);
CREATE INDEX IF NOT EXISTS vlct_me ON vl_ct(me_id) WHERE me_id IS NOT NULL;
"""
CHI_MUC = """
CREATE TRIGGER IF NOT EXISTS vl_xoa_khach AFTER DELETE ON dv_abm BEGIN
  DELETE FROM vl_buoc WHERE ch_id IN(SELECT id FROM vl_ch WHERE abm_id=OLD.id); DELETE FROM vl_bg WHERE ch_id IN(SELECT id FROM vl_ch WHERE abm_id=OLD.id); DELETE FROM vl_yc WHERE ch_id IN(SELECT id FROM vl_ch WHERE abm_id=OLD.id);
  DELETE FROM dv_nk WHERE loai='vl_ch' AND doi_id IN(SELECT id FROM vl_ch WHERE abm_id=OLD.id);
  DELETE FROM vl_giao WHERE abm_id=OLD.id; DELETE FROM vl_ch WHERE abm_id=OLD.id; DELETE FROM vl_tb WHERE abm_id=OLD.id; DELETE FROM vl_ct WHERE abm_id=OLD.id; UPDATE vl_ct SET me_id=NULL WHERE me_id=OLD.id;
END;
CREATE TRIGGER IF NOT EXISTS vl_xoa_ch AFTER DELETE ON vl_ch BEGIN DELETE FROM vl_pts WHERE ch_id=OLD.id; END;
"""  # xóa dữ liệu mẫu thì mã khách được cấp lại cho khách mới, nên phần con phải đi theo để khách mới không dính cơ hội cũ


def nang_cap(db):
    """Một lần duy nhất: thêm hai vai trò kinh doanh vào dự án đã chạy từ trước. Không gán cho ai, không đụng vai trò đang dùng."""
    from crm.quyen import CO_SAN
    if not {'kinh_doanh', 'truong_kd'} <= set(CO_SAN):  # màn Kinh doanh chưa khai trong du_an.json: chưa làm gì, cũng chưa đánh dấu, để lúc khai xong thì thêm
        return
    if not db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_vl_vai_kinh_doanh','1')").rowcount:
        return
    for k in ('kinh_doanh', 'truong_kd'):
        t, m, q = CO_SAN[k]
        db.execute('INSERT OR IGNORE INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES(?,?,?,?,(SELECT COALESCE(MAX(thu_tu),0)+1 FROM vai_tro))', (k, t, m, json.dumps(q)))
