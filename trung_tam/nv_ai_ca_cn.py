"""Chỗ kẹt của Phòng Công nghệ chưa có ở nv_ai_ca.py: sức khỏe máy chủ, lỗi màn hình, nhánh chờ gộp. Chỉ đọc số đã đo sẵn, không gọi AI.

Cùng quy ước với nv_ai_ca.do(): so = 0 là vừa đo và đã hết, không đo được thì không sinh ra việc."""
import sqlite3

from . import nen
from .nen import lui_ngay, tu_gio

LUOT, PHU, O = 20, 1200, '/admin#'  # chỗ mở ít hơn chừng này lượt thì chưa đủ để gọi là chậm; PHU: số phút có đo trong 24 giờ


def _suc_khoe(v):
    """Chỗ mở chậm, lượt hỏng, chức năng hiện ra mà bấm thì bị từ chối, lượt đoán mật khẩu, mã cần dọn.
    Số của 24 giờ trượt đổi liên tục nên so chỉ là có hay không, tránh mỗi mười phút lại nhắn một lần vào nhóm. Con số lúc giao nằm trong tên việc."""
    from . import ra_ma, suc_khoe as SK
    c, tu = SK.mo(), tu_gio(1)
    try:
        if not c.execute('SELECT 1 FROM may WHERE luc>=?', (lui_ngay(.1)[:16],)).fetchone():
            return []  # phần đo đang ngừng: không có số mới, đừng nói là hết
        du = c.execute('SELECT COUNT(*) FROM may WHERE luc>=?', (lui_ngay(1)[:16],)).fetchone()[0] >= PHU
        toc, ma = SK._toc(c, tu), SK.doc_kiem(c, 'ma')[1]
        cham, it = (sum(r['p95'] > SK.CHAM and (r['lan'] >= LUOT) is b for r in toc['duong']) for b in (True, False))
        nha = c.execute('SELECT COUNT(DISTINCT duong) FROM tu_choi WHERE gio>=?', (tu,)).fetchone()[0]
        do = c.execute("SELECT COALESCE(SUM(lan),0) FROM an_ninh WHERE gio>=? AND loai='bi_chan'", (tu,)).fetchone()[0]
    finally:
        c.close()
    ds = [v('sk:cham', 'trai-nghiem', cham > 0, f'{cham} chỗ mở chậm trong 24 giờ qua', 'Mở nhóm Tốc độ, đi thử chỗ chậm nhất rồi báo người viết', O + 'suc-khoe'),
          v('sk:hong', 'lap-trinh-may', toc['hong'] > 0, f"{toc['hong']} lượt máy chủ trả lời hỏng trong 24 giờ qua", 'Mở Sổ lỗi, tìm chỗ hỏng nhiều nhất, sửa kèm phép kiểm', O + 'so-loi', 1),
          v('sk:cam', 'thiet-ke', nha > 0, f'{nha} chức năng hiện ra nhưng người bấm chưa có quyền', 'Ẩn nút với vai chưa có quyền, hoặc nói rõ cần xin ai', O + 'suc-khoe'),
          v('sk:chan', 'bao-mat', do > 0, f'{do} lượt bị chặn vì thử mật khẩu quá nhiều trong 24 giờ qua', 'Mở nhóm Bảo mật, xem từ đâu, cần thì chặn hẳn', O + 'suc-khoe', 1)]
    # chưa phủ đủ 24 giờ, hoặc chỗ chậm mới có vài lượt: có thì nói có, không thấy thì chưa dám nói là hết
    ds = [i for i in ds if i['so'] or du and toc['lan'] >= LUOT and not (i['khoa'] == 'sk:cham' and it)]
    if ma.get('phep'):
        n = sum(r['so'] for r in ra_ma.bang(ma, False) if r['muc'] != 'tot')
        ds.append(v('ma:don', 'kien-truc', n > 0, f'{n} chỗ trong phần mềm cần dọn cho gọn', 'Mở Chất lượng mã, chọn nhóm nhiều chỗ nhất, nêu cách chia', O + 'suc-khoe'))
    return ds


def _loi_man(v):
    from . import so_loi
    c = so_loi.mo()
    try:
        n = c.execute("SELECT COUNT(*) FROM su_co WHERE tt IN('moi','tai_phat') AND muc='loi' AND nguon='trinh-duyet'").fetchone()[0]
    finally:
        c.close()
    return [v('loi:man', 'lap-trinh-man', n > 0, f'{n} lỗi trên màn hình người dùng đang mở', 'Mở Sổ lỗi, lọc lỗi trên màn hình, sửa lỗi nhiều người gặp trước', O + 'so-loi')]


def them(v):
    """Các việc thêm cho đội Công nghệ. v: hàm tạo một việc của nv_ai_ca. Phần nào chưa có số thì bỏ riêng phần đó."""
    ds = []
    for lam in (_suc_khoe, _loi_man):
        try:
            ds += lam(v)
        except sqlite3.Error:
            pass
    n = nen.db().execute("SELECT COUNT(*) FROM ai_ca WHERE doi='cn' AND tt IN('lam','soat') AND nguoi IS NOT NULL AND khoa<>'cn:lau' AND tu<?", (lui_ngay(2),)).fetchone()[0]
    return ds + [v('cn:lau', 'truong', n, f'{n} chỗ kẹt của đội quá hai ngày chưa hết', 'Xem việc nào chưa ai nhận, hỏi người đã nhận đang vướng gì', O + 'phong-lap-trinh')]


def nhanh(v, s, ds):
    """Nhánh đã kiểm đạt mà hơn một ngày chưa vào bản chính. ds: pl_github._nhanh, chỉ gọi khi số GitHub còn mới."""
    n = sum(r['kq'] == 'dat' and r['luc'] < lui_ngay(1) and (s['so'].get(k) or {}).get('hon', 0) > 0 for k, r in ds.items())
    return [v('gop:cho', 'pho-xay-dung', n, f'{n} nhánh đã kiểm đạt hơn một ngày mà chưa gộp', 'Xem nhánh nào gộp được trước, nhánh nào bỏ', O + 'phong-lap-trinh')]


def so_ca():
    """{mã: {mo, xong, ten, bao}} cho thẻ Gặp cả đội. mo, xong, ten: việc người ta giao cho agent này trong nhóm (doi='yc'), xong tính bảy ngày.
    bao: chỗ kẹt agent đã báo cho người phụ trách trong bảy ngày. Hết kẹt là nhờ người làm, không tính là agent xong việc."""
    kq = {}
    for ma, ten, tt, doi in nen.db().execute("SELECT ma,ten,tt,doi FROM ai_ca WHERE doi='yc' AND (tt IN('lam','soat') OR tt='xong' AND xong>=?) OR doi='cn' AND nhe=0 AND nguoi IS NOT NULL AND tu>=? ORDER BY id", (lui_ngay(7),) * 2):
        o = kq.setdefault(ma, {'mo': 0, 'xong': 0, 'ten': '', 'bao': 0})
        o['bao' if doi == 'cn' else 'xong' if tt == 'xong' else 'mo'] += 1
        if doi == 'yc' and tt != 'xong':
            o['ten'] = o['ten'] or ten
    return kq
