"""Lịch sử còn hàng, hết hàng theo ngày của từng mẫu. Ghi thêm mỗi lần CRM lấy tồn từ nơi bán, để biết ngày nào hết hàng thật.

pos_ton chỉ giữ số lúc này nên những ngày trước khi có bảng dưới đây là chưa rõ, không suy ngược.
"""
from . import core
from .core import bay_gio, cong_ngay

GIU = 62       # ngày giữ lại
DU_LUOT = 48   # lượt đọc trong ngày thì mới dám nói cả ngày hết hàng: 10 phút một lượt, tức chừng 8 giờ

# pos_ton_ngay: co = 1 nếu có lượt nào trong ngày thấy còn bán được. pos_ton_luot: số lượt đọc của ngày
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS pos_ton_ngay(ngay TEXT NOT NULL, bt TEXT NOT NULL, co INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(ngay, bt));
CREATE TABLE IF NOT EXISTS pos_ton_luot(ngay TEXT PRIMARY KEY, so INTEGER NOT NULL DEFAULT 0);
"""


def chua_nhap(db):
    """Cửa hàng không quản kho ở POS Cake: có mẫu hàng mà mọi kho đều 0, không có gì đang đặt mua hay hoàn về. Số 0 đó là chưa nhập, không phải hết hàng."""
    r = db.execute('SELECT COUNT(*), COALESCE(SUM(an=0 AND (ban>0 OR that>0 OR dat>0 OR ve>0 OR giao>0)),0), COALESCE(SUM(an),0) FROM pos_ton').fetchone()
    return bool(r[0]) and not r[1] and not r[2]


def ghi(db):
    """Gọi ngay sau khi pos_ton vừa được cập nhật. Mẫu có kho không xem được số mà các kho kia đều hết thì không ghi: chưa biết."""
    if chua_nhap(db):
        return
    nay = bay_gio()[:10]
    if not db.execute('SELECT 1 FROM pos_ton_luot WHERE ngay=?', (nay,)).fetchone():  # lượt đầu trong ngày thì bỏ sổ đã quá hạn giữ
        for b in ('pos_ton_ngay', 'pos_ton_luot'):
            db.execute(f'DELETE FROM {b} WHERE ngay<?', (cong_ngay(nay, -GIU),))
    db.execute("""INSERT INTO pos_ton_ngay(ngay,bt,co) SELECT ?,bt,MAX(ban>0) FROM pos_ton WHERE 1 GROUP BY bt HAVING MAX(an)=0 OR MAX(ban>0)
        ON CONFLICT(ngay,bt) DO UPDATE SET co=1 WHERE co=0 AND excluded.co=1""", (nay,))
    db.execute('INSERT INTO pos_ton_luot(ngay,so) VALUES(?,1) ON CONFLICT(ngay) DO UPDATE SET so=so+1', (nay,))


class LichSu:
    """Lịch sử từ ngày `tu` tới trước ngày `den`."""
    def __init__(self, db, tu, den):
        self.du = {r[0] for r in db.execute('SELECT ngay FROM pos_ton_luot WHERE ngay>=? AND ngay<? AND so>=?', (tu, den, DU_LUOT))}
        self.co = {}
        for ngay, bt, co in db.execute('SELECT ngay,bt,co FROM pos_ton_ngay WHERE ngay>=? AND ngay<?', (tu, den)):
            self.co.setdefault(bt, {})[ngay] = co

    def xem(self, ids, ngay):
        """'con' | 'het' | 'la' (chưa rõ) của một màu, size gồm các mẫu ids trong một ngày."""
        v = [self.co.get(i, {}).get(ngay) for i in ids]
        return 'con' if 1 in v else 'het' if ngay in self.du and None not in v else 'la'
