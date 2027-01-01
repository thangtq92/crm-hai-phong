"""Chế độ xem mẫu của dự án Dịch vụ: mỗi người một kho dữ liệu bịa, tách hẳn kho thật. API ở api_dv_mau.py, chỗ rẽ sang kho mẫu ở server.py (chay_mau).

Luật:
- Đăng nhập, phiên, quyền luôn kiểm bằng kho thật. Chỉ phần đọc, ghi của chức năng chạy trên kho mẫu.
- Kho mẫu là cơ sở dữ liệu tạm không tên của SQLite: không nằm trong thư mục dữ liệu, không ai mở lại được, mất khi đóng kết nối hoặc tắt máy chủ.
- Từ kho thật chỉ chép mã, tên, vai trò, ảnh đại diện của người dùng, bảng vai trò và các cài đặt màn hình vẫn nhận (core.CAI_DAT). Không chép mật khẩu, tên đăng nhập, phiên, khóa, cấu hình kết nối.
- Không đi qua chỗ nhớ kết quả chung: core.nho chỉ nhớ cho kết nối đọc kho thật (KetNoiDoc)."""
import os
import tempfile
import threading
import time
from contextlib import contextmanager

from . import core, don_may, du_an
from .core import Loi

# Đường luôn chạy ở kho thật dù trình duyệt đang xem mẫu: vào, ra, và chính lệnh tạo mẫu
NGOAI = {('GET', '/api/me'), ('POST', '/api/login'), ('POST', '/api/setup'), ('POST', '/api/logout'), ('GET', '/api/dv/mau'), ('POST', '/api/dv/mau'), ('GET', '/api/nhan_dien'), ('POST', '/api/nhan_dien/tinh'), ('POST', '/api/nhan_dien/doc')}
TOI_DA, NGHI = 8, 3 * 3600  # số kho giữ cùng lúc, giây không ai đụng tới thì bỏ
LAN, TRONG = 10, 600  # mỗi người tạo tối đa LAN kho trong TRONG giây
CHAN = 'Đang xem dữ liệu mẫu nên không làm được việc này. Bấm Về dữ liệu thật rồi làm lại'
_khoa = threading.RLock()  # giữ khi thêm, bớt, dựng kho
_kho, _lan, _khuon = {}, {}, []


class _Kho:
    def __init__(self, db):
        self.db, self.khoa, self.luc = db, threading.Lock(), time.monotonic()


def _tam():
    c = core._noi('', bo_dem=2)
    don_may.dat_tran_dem(c, don_may.tran_dem(core.DB_PATH))  # trần bộ đệm là của cả chương trình, _noi vừa tính theo tệp trống
    return c


def _dung_khuon():
    """Kho trống đủ bảng, dựng một lần. Bỏ giai đoạn, hạng mục, câu cấm mà du_an.json nạp sẵn vì đó là của dự án thật."""
    if not _khuon:
        with tempfile.TemporaryDirectory(prefix='crm-khuon-') as d:  # mo_db cần tệp thật. Lúc này chưa có dữ liệu nào của dự án
            c = core.mo_db(os.path.join(d, 'khuon.db'))
            try:
                for bang in ('dv_buoc', 'dv_hm', 'dv_gd', 'dv_tri', 'san_pham', 'vai_tro'):
                    c.execute(f'DELETE FROM {bang}')
                c.commit()
                m = _tam()
                c.backup(m)
            finally:
                c.close()
        _khuon.append(m)
    return _khuon[0]


def _chep(that, db):
    """Phần được phép lấy từ kho thật."""
    db.executemany('INSERT INTO users(id,name,role,active,anh,gioi) VALUES(?,?,?,?,?,?)', [tuple(r) for r in that.execute('SELECT id,name,role,active,anh,gioi FROM users WHERE mau=0')])
    db.executemany('INSERT INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES(?,?,?,?,?)', [tuple(r) for r in that.execute('SELECT id,ten,mo_ta,quyen,thu_tu FROM vai_tro')])
    db.executemany('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', [tuple(r) for r in that.execute('SELECT key,value FROM settings') if r[0] in core.CAI_DAT])


def _don(cho=0):
    """Bỏ kho lâu không ai dùng; cần thêm `cho` chỗ mà đã đầy thì bỏ kho cũ nhất."""
    nay = time.monotonic()
    cu = sorted(_kho, key=lambda u: _kho[u].luc)
    for u in cu:
        if nay - _kho[u].luc > NGHI or len(_kho) + cho > TOI_DA:
            _bo(u)


def _bo(uid):
    if k := _kho.pop(uid, None):
        with k.khoa:  # chờ lượt đang chạy trên kho đó xong
            k.db.close()


def co(uid):
    return uid in _kho


def tao(that, user, lam_lai=False):
    """Dựng kho mẫu cho người này. Đang có thì dùng tiếp, trừ khi làm lại từ đầu. that: kết nối đọc kho thật. Trả True khi vừa dựng."""
    from . import mau_dich_vu, mau_dv_them
    if not du_an.DV:
        raise Loi('Dự án này không có chế độ xem mẫu', 404)
    with _khoa:
        if user['id'] in _kho and not lam_lai:
            return False
        nay = time.monotonic()
        for u in [u for u, ds in _lan.items() if nay - ds[-1] > TRONG]:
            del _lan[u]
        ds = [t for t in _lan.get(user['id'], ()) if nay - t < TRONG]
        if len(ds) >= LAN:
            raise Loi('Bạn vừa tạo mẫu nhiều lần. Chờ vài phút rồi thử lại', 429)
        _lan[user['id']] = [*ds, nay]
        db = _tam()
        try:
            _dung_khuon().backup(db)
            _chep(that, db)
            mau_dich_vu.tao(db, user)
            mau_dv_them.cho_minh(db, user['id'], 'hm_duyet' in user['quyen'])
            db.commit()
        except BaseException:
            db.close()
            raise
        _bo(user['id'])
        _don(1)
        _kho[user['id']] = _Kho(db)
        return True


def kiem(method, duong):
    """Lệnh ghi chỉ được đi vào phần Dịch vụ. Mọi lệnh khác (nhân viên, vai trò, sao lưu, ảnh, Phòng Media gọi AI...) đụng tới tệp, mạng hoặc cài đặt thật."""
    if method != 'GET' and (not duong.startswith('/api/dv/') or duong.startswith(('/api/dv/tep', '/api/dv/web/anh'))):  # tệp tải lên nằm ở thư mục thật
        raise Loi(CHAN, 403)


@contextmanager
def muon(user, method):
    """Mượn kho mẫu của người này để chạy một chức năng: chạy trọn thì lưu, có lỗi thì trả lại như trước."""
    for _ in range(3):
        if not co(user['id']):  # máy chủ vừa mở lại, hoặc lâu không dùng nên kho đã bỏ
            with core.doc() as that:
                moi = tao(that, user)
            if moi and method != 'GET':
                raise Loi('Bộ dữ liệu mẫu vừa được làm lại từ đầu. Mở lại màn này rồi bấm lại', 409)
        k = _kho.get(user['id'])
        if not k:
            continue
        with k.khoa:
            if _kho.get(user['id']) is not k:  # vừa bị làm lại trong lúc chờ
                continue
            k.luc = time.monotonic()
            k.db.__dict__.pop('so_bang', None)  # PRAGMA data_version không đổi khi chính kết nối này ghi
            try:
                yield k.db
                k.db.commit()
            except BaseException:
                k.db.rollback()
                raise
            return
    raise Loi('Bộ dữ liệu mẫu đang được làm lại. Chờ vài giây rồi thử lại', 503)
