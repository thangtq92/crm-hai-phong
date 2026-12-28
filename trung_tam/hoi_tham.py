"""Hỏi thăm hằng tháng: 3 câu thang 1 tới 5, một ô góp ý. Mặc định tắt, Chủ hệ thống bật ở Cài đặt hệ thống, mục Trang của tôi.

Giữ kín người trả lời, đọc kỹ trước khi sửa:
- Phiếu vừa gửi chỉ nằm trong bộ nhớ, đã tách rời: ai đã gửi, số phiếu theo từng mức điểm, góp ý. Không nơi nào giữ "người này trả lời thế này", kể cả trong bộ nhớ.
- Đủ NGUONG phiếu mới ghi một lô, trong một lần lưu, góp ý xáo thứ tự, tên người gửi xếp theo mã. So tệp trước và sau thì thấy ít nhất NGUONG người cùng NGUONG phiếu, không thấy từng cặp.
- Tệp hoi-tham.tam nằm riêng, không vào bản sao lưu nào (kho_sao.py, gom.py, sao-luu-crm chỉ lấy crm.db, nhan-su.db; goi_du_lieu.py của khách thuê bỏ đuôi .tam).
  Không dùng WAL, xóa là ghi đè số 0. Đóng đợt thì xóa hết danh sách người đã gửi, chỉ chép điểm trung bình và góp ý sang crm.db.
- Không ghi nhật ký, không gửi thông báo, không đo tốc độ, không vào Sổ lỗi, không tính là một lần lưu khi có người trả lời (may_chu.KHONG_DO, so_loi.nhan, theo-doi.js).
Cái giá: máy chủ mở lại thì mất tối đa NGUONG - 1 phiếu đang chờ, người đó thấy phiếu hỏi hiện lại. KHÔNG vá bằng cách ghi phiếu đang chờ ra đĩa.
Không che được: người có quyền máy chủ đọc bộ nhớ hoặc sửa mã; tệp tạm chép đúng lúc đợt đang mở (thấy ai đã gửi, và nếu mọi người đều gửi thì đoán được lô lẻ cuối)."""
import json
import logging
import os
import secrets
import sqlite3
import threading
from collections import Counter

from . import cai_dat_ht, nen, thong_bao
from . import ns_nen as N
from .nen import Loi, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen

NGUONG, MO_NGAY, HAN_VIEC = 5, 7, 7  # số người ít nhất để có kết quả; đợt mở mấy ngày; lãnh đạo có mấy ngày để đăng việc sẽ đổi
DAI_GOP, DAI_VIEC, MOI = 500, 300, 12
LANH_DAO = ('chu', 'lanh_dao')  # người đọc góp ý thì không trả lời, để NGUONG người đều là nhân viên
CAU = (('Tháng này đi làm bạn thấy thế nào?', 'Rất mệt', 'Rất ổn'),
       ('Khi vướng việc, bạn có được giúp kịp lúc không?', 'Hầu như không', 'Luôn được'),
       ('Bạn có rõ mình cần làm gì và thế nào là làm tốt không?', 'Chưa rõ', 'Rất rõ'))
SCHEMA = """
CREATE TABLE IF NOT EXISTS hoi_tham_dot(
  id INTEGER PRIMARY KEY, thang TEXT NOT NULL UNIQUE, mo TEXT NOT NULL, den TEXT NOT NULL, dong INTEGER NOT NULL DEFAULT 0,
  so INTEGER NOT NULL DEFAULT 0, tb TEXT NOT NULL DEFAULT '[]', gop TEXT NOT NULL DEFAULT '[]', viec TEXT NOT NULL DEFAULT '', viec_ngay TEXT NOT NULL DEFAULT '');
"""
SCHEMA_TAM = """
CREATE TABLE IF NOT EXISTS da(dot INTEGER NOT NULL, tk INTEGER NOT NULL, PRIMARY KEY(dot, tk)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dem(dot INTEGER NOT NULL, cau INTEGER NOT NULL, diem INTEGER NOT NULL, so INTEGER NOT NULL, PRIMARY KEY(dot, cau, diem)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS gop(dot INTEGER NOT NULL, ma TEXT NOT NULL, chu TEXT NOT NULL, PRIMARY KEY(dot, ma)) WITHOUT ROWID;
"""
_khoa, _da_nhac = threading.RLock(), ['']
_xao = secrets.SystemRandom()


class _Cho:
    """Phiếu đang chờ đủ lô, ba phần rời nhau."""
    def __init__(self):
        self.ai, self.dem, self.gop = set(), Counter(), []


_cho = _Cho()


def _tep():
    return os.path.join(os.path.dirname(nen.DB_PATH), 'hoi-tham.tam')


def _tam(ham):
    """Mọi lượt đọc, ghi tệp tạm đi qua đây, mỗi lượt một lần lưu trọn vẹn."""
    c = sqlite3.connect(_tep(), timeout=10, isolation_level=None)
    try:
        c.execute('PRAGMA journal_mode=DELETE')
        c.execute('PRAGMA secure_delete=ON')
        c.execute('BEGIN IMMEDIATE')
        try:
            kq = ham(c)
            c.execute('COMMIT')
            return kq
        except BaseException:
            c.execute('ROLLBACK')
            raise
    finally:
        c.close()


def khoi_tao():
    nen.db().executescript(SCHEMA)
    _tam(lambda c: [c.execute(s) for s in SCHEMA_TAM.split(';')])
    d = _dang_mo()
    _xoa_tam(d['id'] if d else 0)  # sót lại nếu lần trước tắt đúng lúc đang đóng đợt


def _xoa_tam(giu=0):
    _tam(lambda c: [c.execute(f'DELETE FROM {b} WHERE dot<>?', (giu,)) for b in ('da', 'dem', 'gop')])


def bat():
    return bool(cai_dat_ht.lay().get('hoi_tham'))


def _dang_mo():
    return one(nen.db().execute('SELECT * FROM hoi_tham_dot WHERE dong=0 ORDER BY id DESC LIMIT 1'))


def _cuoi():
    """Đợt đã đóng gần nhất."""
    return one(nen.db().execute('SELECT * FROM hoi_tham_dot WHERE dong=1 ORDER BY id DESC LIMIT 1'))


def _han(d):
    return nen.lui_ngay(-HAN_VIEC, d['den'])[:10]


def _no_viec(d):
    """Đợt có kết quả mà lãnh đạo chưa đăng việc sẽ đổi. Đợt không đủ người thì không có gì để đọc nên không đòi."""
    return bool(d and d['so'] and not d['viec'])


# ---------- Trả lời ----------
def _da_gui(dot, uid):
    return uid in _cho.ai or _tam(lambda c: c.execute('SELECT 1 FROM da WHERE dot=? AND tk=?', (dot, uid)).fetchone()) is not None


def _ghi_lo(dot):
    """Ghi cả lô trong một lần lưu. Thứ tự ghi cũng để lại dấu trong tệp nên phải xáo góp ý và xếp người theo mã."""
    global _cho
    gop = [(dot, secrets.token_hex(8), g) for g in _cho.gop]
    _xao.shuffle(gop)

    def lam(c):
        c.executemany('INSERT INTO da VALUES(?,?)', [(dot, i) for i in sorted(_cho.ai)])
        c.executemany('INSERT INTO dem VALUES(?,?,?,?) ON CONFLICT DO UPDATE SET so=so+excluded.so', [(dot, *k, n) for k, n in sorted(_cho.dem.items())])
        c.executemany('INSERT INTO gop VALUES(?,?,?)', gop)
    _tam(lam)
    _cho = _Cho()


def nhan_phieu(uid, diem, gop):
    with _khoa:
        dong_neu_het()
        d = _dang_mo()
        if not d:
            raise Loi('Đợt hỏi thăm đã đóng')
        if _da_gui(d['id'], uid):
            raise Loi('Bạn đã trả lời đợt này rồi', 409)
        _cho.ai.add(uid)
        _cho.dem.update(enumerate(diem))
        if gop:
            _cho.gop.insert(_xao.randint(0, len(_cho.gop)), gop)
        if len(_cho.ai) >= NGUONG:
            try:
                _ghi_lo(d['id'])
            except (sqlite3.Error, OSError):  # phiếu vẫn nằm trong bộ nhớ, người gửi kế tiếp sẽ kéo theo lần ghi sau
                logging.exception('Hỏi thăm: chưa ghi được một lô')


# ---------- Mở, đóng đợt ----------
def mo_dot():
    """Trả '' nếu mở được ngay bây giờ, không thì câu nói vì sao."""
    if not bat():
        return 'Phần hỏi thăm đang tắt'
    if _dang_mo():
        return 'Đang có một đợt mở'
    if _no_viec(_cuoi()):
        return 'Hãy đăng một việc sẽ đổi từ đợt trước rồi mới mở đợt mới'
    if nen.db().execute('SELECT 1 FROM hoi_tham_dot WHERE thang=?', (N.nay()[:7],)).fetchone():
        return 'Tháng này đã hỏi rồi, mỗi tháng một đợt'
    if nen.db().execute('SELECT COUNT(*) FROM tai_khoan WHERE hoat_dong=1 AND vai_he_thong NOT IN(?,?)', LANH_DAO).fetchone()[0] < NGUONG:
        return f'Cần ít nhất {NGUONG} nhân viên có tài khoản thì mới giữ kín được người trả lời'
    return ''


def them_dot(uid):
    with _khoa:
        dong_neu_het()
        if vi := mo_dot():
            raise Loi(vi)
        nay = N.nay()
        nen.db().execute('INSERT INTO hoi_tham_dot(thang,mo,den) VALUES(?,?,?)', (nay[:7], nay, nen.lui_ngay(1 - MO_NGAY, nay)[:10]))
        nhat_ky(uid, 'Hỏi thăm', f'Mở đợt tháng {int(nay[5:7])}')


def dong_neu_het():
    """Hết ngày thì đóng: tính kết quả một lần rồi xóa mọi dấu người trả lời. Không có nút đóng sớm, để không ai chọn được lúc đóng theo người vừa gửi."""
    global _cho
    with _khoa:
        d = _dang_mo()
        if not d or N.nay() <= d['den']:
            return
        da, dem, gop = _tam(lambda c: [c.execute(s, (d['id'],)).fetchall() for s in ('SELECT COUNT(*) FROM da WHERE dot=?', 'SELECT cau,diem,so FROM dem WHERE dot=?', 'SELECT chu FROM gop WHERE dot=?')])
        n, dem, gop = da[0][0] + len(_cho.ai), _cho.dem + Counter({(k, m): s for k, m, s in dem}), _cho.gop + [r[0] for r in gop]
        if n < NGUONG:  # không đủ người: bỏ hẳn, không để lại cả con số
            n, tb, gop = 0, [], []
        else:
            tb = [round(sum(m * s for (i, m), s in dem.items() if i == k) / n, 1) for k in range(len(CAU))]
        _xao.shuffle(gop)
        nen.db().execute('UPDATE hoi_tham_dot SET dong=1,so=?,tb=?,gop=? WHERE id=?', (n, json.dumps(tb), json.dumps(gop, ensure_ascii=False), d['id']))
        _cho = _Cho()
        _xoa_tam()
    if n and bat():
        han = _han(d)
        thong_bao.bao('hoi_tham', thong_bao.vai(*LANH_DAO), 'Đã có kết quả hỏi thăm', f'Đọc rồi đăng một việc sẽ đổi trước ngày {han[8:]}/{han[5:7]}.', 'trang-toi', 'Mở kết quả', 'Hỏi thăm', khoa=f"hoi-tham:{d['id']}")


def soi():
    """Vòng nền của thông báo gọi mỗi phút: đóng đợt hết ngày, mỗi sáng nhắc lãnh đạo nếu quá hạn đăng việc."""
    dong_neu_het()
    nay = N.nay()
    if not bat() or N.gio().hour < 8 or _da_nhac[0] == nay:
        return
    d = _cuoi()
    if _no_viec(d) and nay > _han(d):
        thong_bao.bao('hoi_tham', thong_bao.vai(*LANH_DAO), 'Quá hạn đăng việc sẽ đổi sau hỏi thăm', 'Mọi người đã trả lời và đang chờ. Chưa đăng thì chưa mở được đợt sau.', 'trang-toi', 'Đăng ngay', 'Hỏi thăm', khoa=f"hoi-tham-han:{d['id']}:{nay}")
    _da_nhac[0] = nay


def dang_viec(uid, dot, viec):
    with ghi() as c:
        n = c.execute("UPDATE hoi_tham_dot SET viec=?,viec_ngay=? WHERE id=? AND dong=1 AND so>0 AND viec=''", (viec, N.nay(), dot)).rowcount
    if not n:
        raise Loi('Đợt này không chờ đăng việc')
    nhat_ky(uid, 'Hỏi thăm', 'Đăng việc sẽ đổi: ' + viec)


# ---------- Kết quả ----------
def _cong_khai(d):
    """Phần ai cũng xem được của một đợt đã đóng. so = 0: không đủ người, không nói có mấy người."""
    return {'id': d['id'], 'thang': d['thang'], 'den': d['den'], 'so': d['so'], 'tb': json.loads(d['tb']), 'viec': d['viec'], 'viec_ngay': d['viec_ngay'], 'han': _han(d) if _no_viec(d) else ''}


def tom(u):
    if not bat():
        return {'bat': False}
    dong_neu_het()
    with _khoa:
        d, cuoi, ql = _dang_mo(), _cuoi(), u['vai_he_thong'] in LANH_DAO
        kq = {'bat': True, 'ql': ql, 'nguong': NGUONG, 'nay': N.nay(), 'cuoi': cuoi and _cong_khai(cuoi),
              'dot': d and {'thang': d['thang'], 'den': d['den'], 'da': not ql and _da_gui(d['id'], u['id'])}}
        if d and not ql:
            kq['cau'] = CAU
        if ql:
            kq['chua_mo'] = mo_dot()
    return kq


def cac_dot(trang):
    ds = rows(nen.db().execute('SELECT * FROM hoi_tham_dot WHERE dong=1 ORDER BY id DESC LIMIT ? OFFSET ?', (MOI, (trang - 1) * MOI)))
    return {'ds': [_cong_khai(d) for d in ds], 'tong': nen.db().execute('SELECT COUNT(*) FROM hoi_tham_dot WHERE dong=1').fetchone()[0], 'moi': MOI, 'cau': [c[0] for c in CAU]}


def gop_y(dot, trang):
    d = one(nen.db().execute('SELECT gop FROM hoi_tham_dot WHERE id=? AND dong=1 AND so>=?', (dot, NGUONG)))
    if not d:
        raise Loi('Đợt này chưa có kết quả', 404)
    ds = json.loads(d['gop'])
    return {'ds': ds[(trang - 1) * MOI:trang * MOI], 'tong': len(ds), 'moi': MOI}


# ---------- API ----------
@route('GET', '/tt/api/hoi-tham')
def xem(x):
    return tom(x.user)


@route('GET', '/tt/api/hoi-tham/ds')
def xem_ds(x):
    """Điểm trung bình và việc sẽ đổi thì nhân viên nào cũng xem được. ql: người gọi có được đọc góp ý không."""
    return (cac_dot(so_nguyen(x.q.get('trang') or 1, 'Số trang')) if bat() else {'ds': [], 'tong': 0, 'moi': MOI, 'cau': []}) | {'ql': x.la(*LANH_DAO)}


@route('GET', '/tt/api/hoi-tham/gop-y', vai='lanh_dao')
def xem_gop(x):
    return gop_y(so_nguyen(x.q.get('dot')), so_nguyen(x.q.get('trang') or 1, 'Số trang'))


@route('POST', '/tt/api/hoi-tham/gui')
def gui(x):
    """{diem: [3 số 1 tới 5], gop_y}. Không báo 403 ở đây: lượt 403 bị ghi lại kèm tên người gọi (an_ninh.py)."""
    diem = x.body.get('diem')
    if not bat():
        raise Loi('Phần hỏi thăm đang tắt')
    if x.la(*LANH_DAO):
        raise Loi('Phần này dành cho nhân viên. Bạn là người đọc kết quả')
    if not isinstance(diem, list) or len(diem) != len(CAU) or any(type(d) is not int or not 1 <= d <= 5 for d in diem):
        raise Loi('Chọn mức cho đủ 3 câu')
    nhan_phieu(x.user['id'], diem, chuoi(x.body.get('gop_y'), DAI_GOP))


@route('POST', '/tt/api/hoi-tham/mo', vai='lanh_dao')
def mo(x):
    them_dot(x.user['id'])


@route('POST', '/tt/api/hoi-tham/viec', vai='lanh_dao')
def viec(x):
    v = chuoi(x.body.get('viec'), DAI_VIEC)
    if len(v) < 10:
        raise Loi('Viết rõ việc sẽ đổi, ít nhất 10 chữ cái')
    dang_viec(x.user['id'], so_nguyen(x.body.get('dot')), v)


@route('POST', '/tt/api/hoi-tham/bat', vai='chu')
def dat_bat(x):
    b = x.body.get('bat')
    if type(b) is not bool:
        raise Loi('Chọn bật hoặc tắt')
    if b != bat():
        cai_dat_ht.dat('hoi_tham', int(b))
        nhat_ky(x.user['id'], cai_dat_ht.VIEC, f"Hỏi thăm hằng tháng: {'bật' if b else 'tắt'}")
