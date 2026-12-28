"""Chat nội bộ: ảnh trong tin. Kho nằm trên đĩa, chỉ người ở trong phòng có tin mang ảnh mới xem được."""
import os
import time

from . import anh as kho
from . import chan_don, nen
from . import trao_doi as T
from .nen import Loi, Tep, route

ANH_NANG = 1024 * 1024  # 1 MB một ảnh
ANH_TIN = 6             # ảnh một tin
ANH_NGAY = 200          # ảnh một người gửi mỗi ngày
THU_MUC = os.path.join(kho.THU_MUC, 'chat')  # nằm trong kho ảnh nên bản sao lưu tự có; /tt/anh không đọc tới thư mục con
_kho = kho._m.Kho(Loi)


def anh_gui(v, thu_muc=THU_MUC, tran=ANH_TIN, noi='tin'):
    """[[mã, rộng, cao]] của ảnh đã tải lên. Ảnh của phiếu việc dùng chung cách kiểm, khác thư mục (viec_nguoi.py)."""
    if not isinstance(v, list) or len(v) > tran:
        raise Loi(f'Mỗi {noi} tối đa {tran} ảnh')
    kq = []
    for a in v:
        if not isinstance(a, list) or len(a) != 3 or not isinstance(a[0], str) or not kho._m.MA.fullmatch(a[0]) or any(type(i) is not int or not 0 < i < 30000 for i in a[1:]) or not os.path.isfile(os.path.join(thu_muc, a[0])):
            raise Loi('Ảnh chưa gửi được, chọn lại ảnh')
        kq.append((a[0], *_co_that(os.path.join(thu_muc, a[0]), a[1], a[2])))
    return kq


def _co_that(tep, r, c):
    """Cỡ ảnh đọc từ chính tệp, để khung chờ trên màn đúng tỷ lệ dù trình duyệt gửi số nào. Ảnh máy chụp xoay ngang thì rộng, cao đổi chỗ vẫn nhận."""
    with open(tep, 'rb') as f:
        k = chan_don.kich_thuoc(f.read(262144))
    return (r, c) if not k or not all(k) or {k[0], k[1]} == {r, c} else k


def nhan(x, thu_muc):
    """Lưu một ảnh vừa tải lên, trả mã."""
    if x.raw[4:8] == b'ftyp' and x.raw[8:12] not in (b'heic', b'heix', b'mif1', b'avif') or x.raw[:4] == b'\x1aE\xdf\xa3':
        raise Loi('Chỉ gửi được ảnh. Video thì hãy gửi link')
    if len(x.raw) > ANH_NANG:
        raise Loi('Ảnh nặng quá 1 MB, thu nhỏ rồi gửi lại', 413)
    if kho._m.loai(x.raw) and not chan_don.anh_an_toan(x.raw):
        raise Loi('Ảnh hỏng hoặc kích thước quá lớn. Chụp lại màn hình ảnh rồi gửi')
    chan_don.qua(x.user['id'], 'anh')
    chan_don.qua(x.user['id'], 'anh_nang', len(x.raw))
    ma = _kho.ghi_anh(thu_muc, x.raw, x.q.get('nho', ''), x.user['id'], ANH_NGAY, ANH_NANG)
    os.utime(os.path.join(thu_muc, ma))  # ảnh cũ chọn lại: tính là vừa tải lên, để lượt dọn không xóa trước khi gửi
    return ma


@route('POST', '/tt/api/tc/anh', raw=1_500_000)  # hơn mức cho phép một chút để còn báo được câu dễ hiểu; nặng hơn nữa thì không đọc
def tai_anh(x):
    return {'ma': nhan(x, THU_MUC)}


def dua(x, thu_muc, ma):
    """Trả tệp ảnh. Nơi gọi đã kiểm quyền xem."""
    d = _kho.doc_anh(thu_muc, ma, x.q.get('nho') == '1')
    mime = kho._m.loai(d)
    f = Tep(f"anh-{ma[:8]}.{mime.split('/')[1].replace('jpeg', 'jpg')}", mime, d, xem=x.q.get('tai') != '1')
    f.giu = 'private, max-age=86400'
    return f


@route('GET', '/tt/api/tc/anh')
def xem_anh(x):
    """Chỉ người ở trong phòng có tin mang ảnh này."""
    ma = x.q.get('ma') or ''
    if not x.db.execute(f"""SELECT 1 FROM tc_anh a JOIN tc_tin t ON t.id=a.tin_id AND t.xoa='' JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' AND {T.MOI} JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
            WHERE a.ma=? LIMIT 1""", (x.user['id'], ma)).fetchone():
        raise Loi('Không có ảnh', 404)
    return dua(x, THU_MUC, ma)


def _dang_dung():
    return {r[0] for r in nen.db().execute('SELECT DISTINCT ma FROM tc_anh')}


def don(thu_muc=THU_MUC, dang_dung=_dang_dung):
    """Xóa ảnh không còn tin nào mang (tải lên rồi bỏ, tin đã thu hồi) và cũ hơn một ngày. Trả số tệp đã xóa."""
    if not os.path.isdir(thu_muc):
        return 0
    han, n = time.time() - 86400, 0
    cu = [e.name for e in os.scandir(thu_muc) if e.is_file() and e.stat().st_mtime < han and kho._m.MA.fullmatch(e.name[:24])]
    con = dang_dung() if cu else set()
    for f in cu:
        # bản nhỏ đi theo bản lớn: bản lớn vừa được chọn lại thì giữ cả hai
        lon = os.path.join(thu_muc, f[:24])
        if f[:24] in con or os.path.isfile(lon) and os.path.getmtime(lon) >= han:
            continue
        try:
            os.remove(os.path.join(thu_muc, f))
            n += 1
        except OSError:  # đang có người xem: lượt sau xóa
            pass
    return n
