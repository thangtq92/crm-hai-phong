"""Người có làm theo lời khuyên tăng, giảm, tắt hay không. Lời khuyên vẫn chỉ sinh ra ở một nơi (api_camp.lenh), tệp này không tự khuyên gì.

Làm theo: đọc dấu Đã làm có sẵn ở camp_lenh. Tệp này chỉ ghi thêm điều chưa có chỗ ghi: người xem rồi quyết định không làm, kèm lý do.
Không bấm gì thì là chưa ghi, không đoán là không theo."""
from crm import core
from crm.core import Loi, bay_gio, cong_ngay, hom_nay, one, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS camp_khong_lam(ngay TEXT NOT NULL, camp TEXT NOT NULL, tk TEXT NOT NULL DEFAULT '', hanh_dong TEXT NOT NULL, ly_do TEXT NOT NULL, user_id INTEGER, luc TEXT NOT NULL,
  PRIMARY KEY(ngay, camp, tk));
"""
CAN_LAM = ('tang', 'giam', 'tat')  # giữ và chờ thêm số thì không phải làm gì nên không hỏi
XEM = 30

# Đã làm thắng Không làm: đổi ý rồi làm thì tính là làm theo
_SO = """(SELECT l.ngay,l.camp,l.tk,l.hanh_dong,l.ly_do can_cu,l.roas,CASE WHEN l.da_lam=1 THEN 'theo' WHEN k.camp IS NOT NULL THEN 'khong' ELSE 'chua' END tt,
    CASE WHEN l.da_lam=1 THEN '' ELSE COALESCE(k.ly_do,'') END vi_sao, CASE WHEN l.da_lam=1 THEN l.user_id ELSE k.user_id END uid
  FROM camp_lenh l LEFT JOIN camp_khong_lam k ON k.ngay=l.ngay AND k.camp=l.camp AND k.tk=l.tk AND k.hanh_dong=l.hanh_dong WHERE l.hanh_dong IN('tang','giam','tat')
  UNION ALL SELECT k.ngay,k.camp,k.tk,k.hanh_dong,'',NULL,'khong',k.ly_do,k.user_id FROM camp_khong_lam k
  WHERE NOT EXISTS(SELECT 1 FROM camp_lenh l WHERE l.ngay=k.ngay AND l.camp=k.camp AND l.tk=k.tk))"""


def hom_nay_ghi(db):
    """{(camp, tk): {hanh_dong, ly_do, user_id, nguoi}} những lời khuyên hôm nay đã ghi là không làm."""
    return {(r['camp'], r['tk']): r for r in rows(db.execute("""SELECT k.camp,k.tk,k.hanh_dong,k.ly_do,k.user_id,COALESCE(u.name,'') nguoi FROM camp_khong_lam k
        LEFT JOIN users u ON u.id=k.user_id WHERE k.ngay=?""", (hom_nay(),)))}


def ghi(db, camp, tk, hanh_dong, ly_do, uid, moi_nguoi):
    """Ghi không làm theo; ly_do='' là bỏ ghi. moi_nguoi: được sửa cả ghi chú của người khác."""
    khoa = (hom_nay(), camp, tk)
    cu = one(db.execute('SELECT user_id,hanh_dong FROM camp_khong_lam WHERE ngay=? AND camp=? AND tk=?', khoa))
    het = cu and ly_do and cu['hanh_dong'] != hanh_dong  # ghi chú cho lời khuyên đã đổi: không còn hiện ở đâu, không được chặn câu trả lời mới
    if cu and not het and cu['user_id'] != uid and not moi_nguoi:
        raise Loi('Người khác đã ghi cho camp này. Nhờ người đó hoặc quản lý sửa', 403)
    if ly_do and db.execute('SELECT 1 FROM camp_lenh WHERE ngay=? AND camp=? AND tk=? AND da_lam=1', khoa).fetchone():
        raise Loi('Camp này đã đánh dấu Đã làm. Bỏ dấu đó trước', 409)
    db.execute('DELETE FROM camp_khong_lam WHERE ngay=? AND camp=? AND tk=?', khoa)
    if ly_do:
        db.execute('INSERT INTO camp_khong_lam(ngay,camp,tk,hanh_dong,ly_do,user_id,luc) VALUES(?,?,?,?,?,?,?)', (*khoa, hanh_dong, ly_do, uid, bay_gio()))


def dem(db):
    """Số lượt khuyên 30 ngày gần nhất theo cách người trả lời. Một camp được khuyên hai ngày là hai lượt."""
    ra = dict(theo=0, khong=0, chua=0)
    ra.update(db.execute(f'SELECT tt,COUNT(*) FROM {_SO} WHERE ngay>=? GROUP BY tt', (cong_ngay(hom_nay(), 1 - XEM),)).fetchall())
    return ra


def lich_su(db, trang, moi):
    tu = cong_ngay(hom_nay(), 1 - XEM)
    ds = rows(db.execute(f"""SELECT s.ngay,s.camp,s.tk,s.hanh_dong,s.can_cu,s.roas,s.tt,s.vi_sao,COALESCE(u.name,'') nguoi FROM {_SO} s LEFT JOIN users u ON u.id=s.uid
        WHERE s.ngay>=? ORDER BY s.ngay DESC,s.camp,s.tk LIMIT ? OFFSET ?""", (tu, moi, (trang - 1) * moi)))
    return ds, sum(dem(db).values())
