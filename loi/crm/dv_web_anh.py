"""Ảnh của bài kênh Website: bảng, tệp trên đĩa, ảnh nào thuộc bài nào, ảnh nào đã lên website nào. Thêm, sửa, bỏ ảnh ở dv_web_anh_sua.py, gửi sang WordPress ở dv_web_anh_len.py.

Ảnh nằm ở <dữ liệu>/anh/bai-web/<mã>, mã là dấu của nội dung, cùng cách giữ với mọi ảnh khác của dự án (kho_anh.py). Chữ của bài trỏ tới ảnh bằng ![chữ thay thế](anh:<mã>), máy chủ không bao giờ tải ảnh từ một địa chỉ người dùng gõ vào.
Một ảnh ở một website chỉ tải lên một lần: bảng dv_web_media nhớ mã media theo dấu ảnh và website. gui khác 0 là đã gửi mà chưa biết website nhận chưa, lượt sau phải tìm lại trước khi gửi."""
import hashlib
import os
import time

from . import chong_don, core, dv_web_chu as C, kho_anh
from .core import Loi, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_web_anh(id INTEGER PRIMARY KEY, bai_id INTEGER NOT NULL, ma TEXT NOT NULL, alt TEXT NOT NULL DEFAULT '', nang INTEGER NOT NULL DEFAULT 0, boi INTEGER, luc TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS dvweb_anh_bai ON dv_web_anh(bai_id, ma);
CREATE INDEX IF NOT EXISTS dvweb_anh_ma ON dv_web_anh(ma);
CREATE TABLE IF NOT EXISTS dv_web_media(trang TEXT NOT NULL, ma TEXT NOT NULL, media_id INTEGER, link TEXT NOT NULL DEFAULT '', alt TEXT NOT NULL DEFAULT '', gui REAL NOT NULL DEFAULT 0, PRIMARY KEY(trang, ma)) WITHOUT ROWID;
"""
_kho = kho_anh.Kho(Loi)
TOI_DA, NANG, MOI_NGAY = 20, 5_000_000, 200  # ảnh mỗi bài; byte mỗi ảnh; ảnh mới một người gửi mỗi ngày
GIU_TEP, NHIP_DON = 7 * 86400, 86400  # giây: tệp không bài nào dùng giữ thêm một tuần rồi mới xóa; mỗi ngày dọn một lần
_don_luc = [None]
BO = 'khong'  # dai_dien: người viết chọn không dùng ảnh đại diện


def thu_muc():
    return os.path.join(os.path.dirname(core.DB_PATH), 'anh', 'bai-web')


def _kiem(d):
    """Kiểu thật của ảnh, đọc từ byte đầu. Sai kiểu, quá nặng, tệp hỏng thì báo."""
    kieu = kho_anh.loai(d)
    if not kieu:
        raise Loi('Chỉ nhận ảnh JPG, PNG hoặc WebP')
    if len(d) > NANG:
        raise Loi(f'Ảnh nặng quá {NANG // 10**6} MB. Thu nhỏ rồi chọn lại')
    if not chong_don.anh_an_toan(d):
        raise Loi('Tệp ảnh bị hỏng, hoặc ảnh quá lớn. Chọn ảnh khác')
    return kieu


def ghi_tep(d, ai):
    _kiem(d)
    ma = _kho.ghi_anh(thu_muc(), d, ai=ai, muc=MOI_NGAY, nang=NANG)
    os.utime(os.path.join(thu_muc(), ma))  # ảnh bỏ đã lâu nay thêm lại: tính tuổi từ bây giờ
    return ma


def don():
    """Việc nền, mỗi ngày một lần: xóa tệp ảnh không còn bài nào giữ và đã cũ. Liệt kê thư mục ngoài khóa ghi, xét và xóa từng lô trong khóa để không đụng ảnh đang được thêm."""
    nay = time.monotonic()
    if _don_luc[0] is not None and nay - _don_luc[0] < NHIP_DON:
        return
    _don_luc[0], moc = nay, time.time() - GIU_TEP
    try:
        cu = [f.name for f in os.scandir(thu_muc()) if f.is_file() and (kho_anh.MA.fullmatch(f.name) or f.name.endswith('.tam')) and f.stat().st_mtime < moc]
    except FileNotFoundError:  # dự án chưa dùng ảnh
        return
    for k in range(0, len(cu), 200):
        lo = cu[k:k + 200]
        with core.LOCK:
            con = {r[0] for r in core.db().execute(f"SELECT ma FROM dv_web_anh WHERE ma IN({','.join('?' * len(lo))})", lo)}
            for ten in lo:
                f = os.path.join(thu_muc(), ten)
                try:
                    if ten not in con and os.path.getmtime(f) < moc:
                        os.remove(f)
                except OSError:  # đang có người mở, hoặc vừa mất: để lần sau
                    pass


def doc_tep(ma):
    """(nội dung, kiểu) của một ảnh, kiểm lại từ đầu. Nội dung phải đúng là ảnh có dấu đó: tệp trên đĩa bị thay thì không gửi đi."""
    d = _kho.doc_anh(thu_muc(), ma)
    kieu = _kiem(d)
    if hashlib.sha256(d).hexdigest()[:24] != ma:
        raise Loi('Tệp ảnh trên máy chủ đã bị thay đổi. Bỏ ảnh này rồi thêm lại')
    return d, kieu


def cua(db, i):
    """Ảnh của một bài, theo thứ tự thêm vào."""
    return rows(db.execute('SELECT ma,alt FROM dv_web_anh WHERE bai_id=? ORDER BY id LIMIT ?', (i, TOI_DA)))


def cua_nhieu(db, ids):
    """{mã bài: [ảnh]} cho một trang danh sách."""
    kq = {i: [] for i in ids}
    for r in db.execute(f"SELECT bai_id,ma,alt FROM dv_web_anh WHERE bai_id IN({','.join('?' * len(kq))}) ORDER BY id", list(kq)) if kq else ():
        kq[r['bai_id']].append(dict(ma=r['ma'], alt=r['alt']))
    return kq


def dai_dien(nd, w):
    """Mã ảnh đại diện, '' khi bài không dùng. Chưa chọn thì là ảnh đầu tiên trong chữ, không có nữa thì ảnh thêm vào đầu tiên."""
    co = [a['ma'] for a in w['anh']]
    if not co or w['dai_dien'] == BO:
        return ''
    return w['dai_dien'] if w['dai_dien'] in co else next((m for m in C.ma_anh(nd) if m in co), co[0])


def can_len(nd, w):
    """Mã các ảnh bài này thật sự dùng, chỉ lấy trong ảnh của chính bài."""
    co = {a['ma'] for a in w['anh']}
    dd = dai_dien(nd, w)
    return list(dict.fromkeys([*([dd] if dd else []), *(m for m in C.ma_anh(nd) if m in co)]))


# ---------- Ảnh đã lên website nào ----------
def tren_web(db, trang, ds):
    """{mã ảnh: {media_id, link, alt, gui}} ở website này."""
    return {r['ma']: dict(media_id=r['media_id'], link=r['link'], alt=r['alt'], gui=r['gui']) for r in db.execute(f"SELECT * FROM dv_web_media WHERE trang=? AND ma IN({','.join('?' * len(ds))})", (trang, *ds))} if ds else {}


def ghi_media(db, trang, ma, d):
    db.execute('INSERT OR IGNORE INTO dv_web_media(trang,ma) VALUES(?,?)', (trang, ma))
    db.execute(f"UPDATE dv_web_media SET {','.join(k + '=?' for k in d)} WHERE trang=? AND ma=?", (*d.values(), trang, ma))


core.VIEC_NEN.append(don)
