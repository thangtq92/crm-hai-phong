"""Sổ đếm lượt kiểm trên GitHub theo tháng, cho báo cáo chi phí (chi_phi.py). pl_github.py đọc GitHub rồi đưa các lượt vào đây; tệp này không gọi ra ngoài.
GitHub chỉ trả mỗi lần một trang mới nhất, nên phải biết đã đếm liền mạch từ lúc nào. Tháng nào chưa đếm đủ từ đầu tháng thì nói là chưa đủ, không lấy số thiếu đem chia."""
import json

from . import nen
from .nen import bay_gio, ghi

KHOA, DAU = 'chi_phi_dem', '2000-01-01T00:00:00'  # DAU: đã đọc tới lượt đầu tiên của kho


def khoi_tao():
    nen.db().executescript('CREATE TABLE IF NOT EXISTS cp_kiem(id TEXT PRIMARY KEY, tu TEXT NOT NULL, kq TEXT NOT NULL) WITHOUT ROWID; CREATE INDEX IF NOT EXISTS cp_kiem_tu ON cp_kiem(tu, kq);')


def moc():
    """{tu, cuoi, cu, doc}: đếm liền mạch từ `tu` tới `cuoi`, lượt mới nhất đã thấy. doc: lần cuối đọc trang mới nhất, tức là đã biết hết lượt tới giờ đó. cu: đoạn đếm trước lúc bị đứt, chờ nối lại. None khi chưa đếm lần nào."""
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA,)).fetchone()
    return json.loads(r[0]) if r else None


def nhan(luot, dau, cuoi, het, lui=False, doc=None):
    """luot: [(mã lượt, giờ bắt đầu, dat|hong)] của một trang; dau, cuoi: giờ lượt cũ nhất, mới nhất của trang; het: trang đã tới lượt đầu tiên của kho.
    lui: trang đọc lùi về trước chỗ đã đếm. doc: giờ hỏi GitHub, không đưa thì là lúc này. Đưa lại cùng trang không đếm hai lần."""
    with ghi() as d:
        m = moc()
        dau = DAU if het else dau
        if m is None:
            m = {'tu': dau, 'cuoi': cuoi, 'cu': None}
        elif lui:
            m['tu'] = min(m['tu'], dau)
        elif dau > m['cuoi']:  # giữa hai lần đọc có nhiều lượt hơn một trang: đoạn mới chưa nối với đoạn cũ
            m = {'tu': dau, 'cuoi': cuoi, 'cu': m['cu'] or [m['tu'], m['cuoi']]}  # đứt hai lần thì giữ đoạn cũ nhất, phần giữa đọc lùi lại
        else:
            m.update(tu=min(m['tu'], dau), cuoi=max(m['cuoi'], cuoi))
        if m['cu'] and m['tu'] <= m['cu'][1]:
            m.update(tu=min(m['tu'], m['cu'][0]), cu=None)
        if not lui:
            m['doc'] = doc or bay_gio()
        d.executemany('INSERT INTO cp_kiem(id,tu,kq) VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET tu=excluded.tu, kq=excluded.kq', luot)
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps(m)))


def can_lui(toi):
    """Giờ cần đọc lùi tiếp về trước, '' khi đã đếm đủ từ `toi`."""
    m = moc()
    return m['tu'] if m and m['tu'] > toi else ''


def theo_thang():
    """{tháng: {dat, hong}} các lượt đã đếm được."""
    ra = {}
    for th, kq, n in nen.db().execute('SELECT substr(tu,1,7),kq,COUNT(*) FROM cp_kiem GROUP BY 1,2'):
        ra.setdefault(th, {'dat': 0, 'hong': 0})[kq] = n
    return ra
