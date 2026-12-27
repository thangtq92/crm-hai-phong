"""Kiểm tra dữ liệu: sổ các phép kiểm, chạy, lưu kết quả, bỏ qua có lý do, lọc theo quyền lúc trả.

Mỗi tệp cạnh đây khai một nhóm phép (tự nạp, không phải đăng ký; tên bắt đầu bằng _ thì bỏ qua). Luật riêng một dự án: du_an/<ma>/kiem_so.py, dùng `from crm.kiem_so import phep`.

    from . import phep
    @phep('chua_thu', 'Đơn đã giao lâu chưa ghi thu tiền', 'tien', 'nguy', vi_sao='...', cach_sua='...',
          man='don', duong='#don?loc=chua_thu', quyen=(), nguon='', theo_nguoi=True, nguong={'ngay': 7})
    def chua_thu(db, ng):
        return [dict(khoa='don:12', ten='Đơn #12', ct='Giao 9 ngày, 780.000đ', tien=780000, chu=3, duong='#don?q=12&ky=het')]

- Hàm chỉ ĐỌC, quá GIOI_HAN giây thì bị dừng và tính là hỏng. khoa không trùng. Quá 500 dòng thì trả (dòng, tổng số, tổng tiền).
- nguon: tên trong bảng NGUON, hoặc ném ChuaNguon('lý do') khi giữa chừng mới biết thiếu nguồn. Dự án thêm nguồn: NGUON['fb'] = lambda db: ...
- Người dùng bấm "đúng là vậy" thì dòng đó thôi báo tới khi số đổi. Mặc định so `tien` và `ct` (đã bỏ các chữ "9 ngày", "3 giờ" vì
  hôm nào cũng đổi). `ct` có số khác tự nhích mỗi ngày (phần trăm, ngày tháng hôm nay) thì trả thêm dau='<giá trị cần so>'.
"""
import datetime as dt
import hashlib
import importlib
import logging
import os
import re
import threading
import time
from types import SimpleNamespace

from .. import core, du_an, quyen as q_
from ..core import LOCK, bay_gio, hom_nay, rows

NHOM = {'tien': 'Tiền và đơn', 'kho': 'Kho và giá', 'khach': 'Khách và chăm sóc', 'pos': 'Đồng bộ POS', 'qc': 'Quảng cáo', 'quyen': 'Phân quyền',
        'cau_hinh': 'Cấu hình còn thiếu', 'dung': 'Tính năng chưa ai dùng', 'ns': 'Nhân sự, công, lương'}
MUC = ('nguy', 'canh', 'goi_y')
SO = {}            # mã phép -> mô tả phép, theo thứ tự khai
TOI_DA = 500       # số dòng lưu nhiều nhất của một phép
GIOI_HAN = 30      # giây, một phép
HAN_BO = 90        # ngày, "đúng là vậy" có hiệu lực
GIU_LAN = 90       # ngày, giữ lịch sử các lượt chạy
GIO_CHAY = 3       # giờ sáng, lượt tự chạy mỗi ngày
CHUA_CHAY = 'Chưa kiểm lần nào. Bấm Kiểm lại hoặc chờ lượt đêm'
HONG = 'Phép này đang hỏng, chưa kiểm được. Lỗi đã ghi vào sổ lỗi'


class ChuaNguon(Exception):
    """Chưa có nguồn số để kiểm (chưa nối nơi bán, chưa có ngày trọn nào). Khác hẳn với kiểm rồi mà không thấy gì."""


def _co_pos(db):
    from ..nguon import cau_hinh
    return bool('pancake' in du_an.D['ket_noi'] and cau_hinh(db, 'pancake').get('bat'))


def _co_day(db):
    from ..nguon import day_bat
    return day_bat(db)


def _co_chat(db):
    return 'chat' in du_an.D['ket_noi'] and bool(db.execute('SELECT 1 FROM chat_page WHERE bat=1').fetchone())


NGUON = {'pancake': _co_pos, 'pancake_day': _co_day, 'chat': _co_chat}  # tên nguồn -> hàm(db) đang có hay không


def phep(ma, ten, nhom, muc, vi_sao='', cach_sua='', man='', duong='', quyen=(), nguon='', theo_nguoi=False, nguong=None):
    """Khai một phép kiểm. Khai sai thì hỏng ngay lúc nạp, không đợi tới đêm mới biết."""
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,59}', ma) or ma in SO:
        raise ValueError(f'Mã phép "{ma}" bị trùng, hoặc không phải chữ thường, số, gạch dưới')
    if nhom not in NHOM or muc not in MUC:
        raise ValueError(f'Phép {ma}: nhóm "{nhom}" hoặc mức "{muc}" không có')

    def boc(ham):
        SO[ma] = SimpleNamespace(ma=ma, ten=ten, nhom=nhom, muc=muc, vi_sao=vi_sao, cach_sua=cach_sua, man=man, duong=duong, nguon=nguon, ham=ham,
                                 quyen=(quyen,) if isinstance(quyen, str) else tuple(quyen or ()), theo_nguoi=theo_nguoi, nguong=dict(nguong or {}))
        return ham
    return boc


# ---------- Nạp ----------
_khoa_nap, _da_nap = threading.Lock(), []


def nap():
    """Nạp mọi tệp phép kiểm, một lần. Tệp hỏng thì thành một dòng hỏng trên màn, để không ai tưởng nhóm đó đã đạt."""
    with _khoa_nap:
        if _da_nap:
            return
        tep = sorted(f[:-3] for f in os.listdir(os.path.dirname(__file__)) if f.endswith('.py') and not f.startswith('_'))
        for ten, lam in [*((t, lambda t=t: importlib.import_module(f'{__name__}.{t}')) for t in tep), ('rieng', lambda: du_an._nap('kiem_so'))]:
            try:
                lam()
            except Exception as e:  # noqa: BLE001  không ghi sổ lỗi ở đây: lúc nạp máy chủ chưa đặt nơi ghi. Phép nap_ bên dưới ghi mỗi lần chạy
                phep(f'nap_{ten}', f'Bộ phép kiểm "{ten}" chưa nạp được', ten if ten in NHOM else 'cau_hinh', 'canh', vi_sao='Các phép trong bộ này không chạy, nên có vấn đề cũng không thấy.',
                     cach_sua='Báo người phụ trách phần mềm, lỗi đã ghi vào sổ lỗi.')(lambda db, ng, e=e, tb=e.__traceback__: _nem(e, tb))
        _da_nap.append(1)


def _nem(e, tb):
    raise e.with_traceback(tb)


def _ghi_hong(ten, e):
    """Chỉ ghi loại lỗi và chỗ hỏng: câu lỗi có thể chứa dữ liệu khách."""
    tb = e.__traceback__
    while tb and tb.tb_next:
        tb = tb.tb_next
    logging.warning('Kiểm tra dữ liệu, phép %s hỏng: %s ở %s:%s', ten, type(e).__name__, os.path.basename(tb.tb_frame.f_code.co_filename) if tb else '', tb.tb_lineno if tb else 0)


# ---------- Chạy và lưu ----------
_dang, _nen = threading.Lock(), {}   # _nen: {xong, tong} khi đang chạy


def _dau(r):
    goc = r['dau'] if r.get('dau') is not None else re.sub(r'\d+ (phút|giờ|ngày|tuần|tháng)', '', str(r.get('ct') or '')) + f"|{r.get('tien') or 0}"
    return hashlib.md5(str(goc).encode()).hexdigest()[:12]


def _sach(p, kq):
    """(dòng để lưu, tổng số, tổng tiền). Dòng thiếu khóa, trùng khóa là lỗi của phép: ném lỗi để thành hỏng."""
    ds, so, tien = kq if isinstance(kq, tuple) else (kq, None, None)
    ds = [dict(r) for r in ds]
    khoa = [str(r['khoa']) for r in ds]
    if '' in khoa or len(set(khoa)) != len(khoa):
        raise ValueError('khoa trống hoặc trùng')
    che = lambda s, dai: re.sub(r'(?<!\d)0\d{9}(?!\d)', '(số)', str(s or ''))[:dai]  # noqa: E731  lỡ lọt số điện thoại khách thì che
    dong = [(p.ma, k, i, _dau(r), che(r.get('ten') or k, 200), che(r.get('ct'), 300), int(r.get('tien') or 0), int(r['chu']) if r.get('chu') else None,
             str(r['duong']) if str(r.get('duong') or '').startswith('#') else p.duong) for i, (k, r) in enumerate(zip(khoa, ds))]
    so, tien = len(dong) if so is None else int(so), sum(d[6] for d in dong) if tien is None else int(tien or 0)
    if so < len(dong):
        raise ValueError('tổng số nhỏ hơn số dòng')
    return dong[:TOI_DA], so, tien


def _tinh(p):
    """(trạng thái, dòng, số, tiền, lỗi). Mở kết nối đọc riêng cho từng phép để không giữ chỗ của người đang dùng."""
    try:
        with core.doc() as db:
            if p.nguon and not NGUON[p.nguon](db):
                return 'chua_nguon', [], 0, 0, ''
            han = time.monotonic() + GIOI_HAN
            db.set_progress_handler(lambda: time.monotonic() > han, 100_000)
            try:
                dong, so, tien = _sach(p, p.ham(db, dict(p.nguong)))
            finally:
                db.set_progress_handler(None, 0)
        return 'co' if so else 'dat', dong, so, tien, ''
    except ChuaNguon as e:
        return 'chua_nguon', [], 0, 0, str(e)[:200]
    except Exception as e:  # noqa: BLE001
        _ghi_hong(p.ma, e)
        return 'hong', [], 0, 0, type(e).__name__


def _luu(p, tt, dong, so, tien, loi, ms):
    luc = bay_gio()
    with LOCK:
        db = core.db()
        try:
            db.execute('INSERT INTO kiem_lan(luat,luc,tt,so,tien,ms,loi) VALUES(?,?,?,?,?,?,?)', (p.ma, luc, tt, so, tien, ms, loi))
            if tt in ('dat', 'co'):  # hỏng, chưa có nguồn: giữ dòng cũ để lần sau còn biết có từ bao giờ, nhưng không hiện ra
                cu = dict(db.execute('SELECT khoa,lan_dau FROM kiem_kq WHERE luat=?', (p.ma,)).fetchall())
                db.execute('DELETE FROM kiem_kq WHERE luat=?', (p.ma,))
                db.executemany('INSERT INTO kiem_kq(luat,khoa,thu_tu,dau,ten,ct,tien,chu,duong,lan_dau) VALUES(?,?,?,?,?,?,?,?,?,?)', [(*d, cu.get(d[1], luc)) for d in dong])
            db.commit()
        except BaseException:
            db.rollback()
            raise


def chay(ds=None):
    """Chạy các phép (mặc định tất cả), lần lượt. Đang có lượt khác thì thôi, trả False."""
    nap()
    if not _dang.acquire(blocking=False):
        return False
    try:
        ds = [SO[m] for m in (ds or SO)]
        _nen.update(xong=0, tong=len(ds))
        for p in ds:
            t = time.perf_counter()
            kq = _tinh(p)
            try:
                _luu(p, *kq, int((time.perf_counter() - t) * 1000))
            except Exception as e:  # noqa: BLE001  một phép không lưu được thì các phép sau vẫn chạy
                _ghi_hong('lưu ' + p.ma, e)
            _nen['xong'] += 1
            time.sleep(.02)  # nhường người đang dùng
        return True
    finally:
        _nen.clear()
        _dang.release()


def chay_nen(ds=None):
    """Chạy ở luồng riêng. Trả ngay; xem tiến độ bằng dang()."""
    if not _dang.locked():
        _nen.update(xong=0, tong=len(ds or SO))  # đặt trước khi mở luồng, để màn hỏi lại ngay cũng thấy đang chạy
        threading.Thread(target=chay, args=(ds,), daemon=True, name='kiem-so').start()


def dang():
    d = dict(_nen)
    return d if d.get('tong') else None


def den_luot(nay=None):
    """Mã các phép tới lượt tự chạy: từ GIO_CHAY giờ sáng nay chưa chạy lần nào."""
    nay = nay or dt.datetime.now()
    if nay.hour < GIO_CHAY:
        return []
    moc = nay.replace(hour=GIO_CHAY, minute=0, second=0).isoformat(timespec='seconds')
    with core.doc() as db:
        roi = {r[0] for r in db.execute('SELECT DISTINCT luat FROM kiem_lan WHERE luc>=?', (moc,))}
    return [m for m in SO if m not in roi]


def vong_lap():
    time.sleep(120)  # vừa mở máy thì nhường người dùng vào trước
    while True:
        try:
            nap()
            ds = den_luot()
            if ds and chay(ds):
                with LOCK:
                    core.db().execute('DELETE FROM kiem_lan WHERE luc<? AND id NOT IN(SELECT MAX(id) FROM kiem_lan GROUP BY luat)', (core.cong_ngay(hom_nay(), -GIU_LAN),))
                    core.db().commit()
        except Exception as e:  # noqa: BLE001
            _ghi_hong('lượt đêm', e)
        time.sleep(600)


# ---------- Đọc kết quả, lọc theo người xem ----------
CON_BO = 'EXISTS(SELECT 1 FROM kiem_bo b WHERE b.luat=k.luat AND b.khoa=k.khoa AND b.dau=k.dau AND b.den>=?)'  # đang được bỏ qua; tham số: hôm nay


def duoc_xem(u, p):
    """Quản lý thấy hết. Người khác: đủ quyền phép đòi; phép về phân quyền chỉ quản lý; không xem được cả đội thì chỉ phép chia theo người."""
    if u['role'] == 'quanly':
        return True
    return p.nhom != 'quyen' and all(q_.co(u, k) for k in p.quyen) and (p.theo_nguoi or q_.co(u, 'xem_het'))


def cua_ai(u):
    """None: thấy cả đội. Số: chỉ dòng của người này. Trung tâm gọi với u=None."""
    return None if u is None or q_.co(u, 'xem_het') else u['id']


def tom_tat(db, u=None):
    """Mọi phép người này được thấy. so, tien đã trừ dòng bỏ qua và dòng của người khác; chưa kiểm được thì None, không phải 0."""
    nay, chu = hom_nay(), cua_ai(u)
    lan = {r['luat']: r for r in db.execute('SELECT * FROM kiem_lan WHERE id IN(SELECT MAX(id) FROM kiem_lan GROUP BY luat)')}
    truoc = {} if chu else dict(db.execute("SELECT luat,so FROM kiem_lan WHERE id IN(SELECT MAX(id) FROM kiem_lan WHERE luc<? AND tt IN('dat','co') GROUP BY luat)", (nay,)).fetchall())
    dem = {r['luat']: r for r in db.execute(f"""SELECT luat, COUNT(*) luu, SUM(bo) bo, SUM(CASE WHEN bo THEN tien ELSE 0 END) tien_bo, SUM(tien) tien
        FROM (SELECT k.luat, k.tien, {CON_BO} bo FROM kiem_kq k{' WHERE k.chu=?' if chu else ''}) GROUP BY luat""", (nay, *([chu] if chu else [])))}
    kq = []
    for p in list(SO.values()):
        if u is not None and not duoc_xem(u, p):
            continue
        r, d = lan.get(p.ma), dem.get(p.ma)
        tt, loi = (r['tt'], r['loi']) if r else ('hong', CHUA_CHAY)
        so = tien = None
        bo = 0
        cat = bool(r and r['so'] > TOI_DA)
        if tt in ('dat', 'co'):
            bo = d['bo'] if d else 0
            so, tien = (r['so'] - bo, r['tien'] - (d['tien_bo'] if d else 0)) if not chu else (d['luu'] - bo, d['tien'] - d['tien_bo']) if d else (0, 0)
            tt = 'co' if so else 'dat'
            if cat and chu and not so:  # chỉ lưu 500 dòng đầu: không chắc người này không có dòng nào
                tt, so, tien, loi = 'hong', None, None, 'Quá nhiều dòng, chưa đếm hết phần của bạn'
        elif tt == 'hong' and r:
            loi = HONG
        kq.append(dict(ma=p.ma, ten=p.ten, nhom=p.nhom, muc=p.muc, tt=tt, so=so, tien=tien, bo=bo, con_nua=cat and so is not None, luc=r['luc'] if r else '', loi=loi,
                       doi=r['so'] - truoc[p.ma] if so is not None and p.ma in truoc else None, vi_sao=p.vi_sao, cach_sua=p.cach_sua, man=p.man, duong=p.duong, nguong=p.nguong))
    return kq


def dong(db, u, p, trang=1, moi_trang=20, da_bo=False):
    """Một trang dòng của phép, và tổng số dòng xem được. da_bo: các dòng đang bỏ qua, để gỡ."""
    chu = cua_ai(u)
    dk, ts = f"k.luat=? AND {'' if da_bo else 'NOT '}{CON_BO}{' AND k.chu=?' if chu else ''}", [p.ma, hom_nay(), *([chu] if chu else [])]
    tong = db.execute(f'SELECT COUNT(*) FROM kiem_kq k WHERE {dk}', ts).fetchone()[0]
    ds = rows(db.execute(f"""SELECT k.khoa,k.ten,k.ct,k.tien,k.chu,u.name chu_ten,k.duong,k.lan_dau,v.ly_do bo_ly_do,v.luc bo_luc,v.den bo_den,n.name bo_boi
        FROM kiem_kq k LEFT JOIN users u ON u.id=k.chu LEFT JOIN kiem_bo v ON v.luat=k.luat AND v.khoa=k.khoa LEFT JOIN users n ON n.id=v.boi
        WHERE {dk} ORDER BY k.thu_tu LIMIT ? OFFSET ?""", [*ts, moi_trang, (trang - 1) * moi_trang]))
    return ds, tong
