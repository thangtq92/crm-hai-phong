"""Chuyển khách từ landing sang màn Khách hàng của dự án bán hàng (YC-142). Dự án nhận ở loi/crm/khach_web.py.

Bấm tay ở màn Khách từ landing, hoặc tự chuyển nếu nơi nhận bật tu_chuyen (mặc định tắt, chỉ tính khách gửi từ lúc bật).
Mỗi khách có một mã ngẫu nhiên ma_gui, mỗi lần khách ghi thêm điều mới là một lượt (luot). Dự án nhận trùng mã và lượt thì không ghi thêm. Không dùng số dòng làm mã: xóa khách cuối rồi có khách mới thì số dòng được cấp lại, dự án sẽ tưởng là người cũ.
Chuyển hỏng thì khách ở nguyên, câu lỗi ở da_loi. Không ghi tên hay số khách ra nhật ký."""
import contextlib
import logging
import secrets
import threading

from . import du_an, nen
from .nen import Loi, bay_gio, ghi, nhat_ky, one, rows

COT = {'kw_khach': (('ma_gui', "TEXT NOT NULL DEFAULT ''"), ('luot', 'INTEGER NOT NULL DEFAULT 1'), ('da_ma', "TEXT NOT NULL DEFAULT ''"), ('da_id', 'INTEGER'), ('da_luot', 'INTEGER NOT NULL DEFAULT 0'),
                    ('da_moi', 'INTEGER NOT NULL DEFAULT 0'), ('da_loi', "TEXT NOT NULL DEFAULT ''"), ('hong_luot', 'INTEGER NOT NULL DEFAULT 0')),  # hong_luot: lượt mà dự án từ chối hẳn, tự chuyển không thử lại
       'kw_form': (('tu_chuyen', 'INTEGER NOT NULL DEFAULT 0'), ('tu_luc', "TEXT NOT NULL DEFAULT ''"), ('rac_bo', 'INTEGER NOT NULL DEFAULT 0'))}
TU_TOI_DA = 3  # số lượt của một khách được tự chuyển; quá thì chờ người bấm, để kẻ biết số điện thoại không bơm được ghi chú vào hồ sơ
_khoa, _dang, _tu, _co = threading.Lock(), {}, threading.Lock(), threading.Event()


@contextlib.contextmanager
def _giu(i):
    """Mỗi khách một khóa: dự án trả lời chậm chỉ làm chờ người đang bấm đúng khách đó."""
    with _khoa:
        o = _dang.setdefault(i, [threading.Lock(), 0])
        o[1] += 1
    try:
        with o[0]:
            yield
    finally:
        with _khoa:
            o[1] -= 1
            if not o[1]:
                _dang.pop(i, None)


def khoi_tao():
    c = nen.db()
    for bang, cot in COT.items():
        co = {r['name'] for r in c.execute(f'PRAGMA table_info({bang})')}
        for ten, kieu in cot:
            if ten not in co:
                c.execute(f'ALTER TABLE {bang} ADD COLUMN {ten} {kieu}')
    c.execute('CREATE INDEX IF NOT EXISTS kwk_cho ON kw_khach(id) WHERE da_luot<luot')


def _lay(i):
    return one(nen.db().execute("SELECT k.*,COALESCE(d.ma,'') ma_da,COALESCE(d.ten,'') ten_da FROM kw_khach k JOIN kw_form f ON f.id=k.form_id LEFT JOIN du_an d ON d.id=f.du_an_id WHERE k.id=?", (i,)))


def nut(k, ma_da):
    """'' chưa gắn dự án bán hàng; 'gui' chuyển được; 'lai' khách gửi thêm sau lần chuyển; 'xong' đã chuyển."""
    if k['da_id'] and k['da_luot'] >= k['luot']:
        return 'xong'
    if not ma_da or du_an.loai(ma_da) == 'dich_vu':
        return 'xong' if k['da_id'] else ''
    return 'lai' if k['da_id'] else 'gui'


def chuyen(i, nguoi=None):
    """Chuyển khách số i. Trả {id, moi, ma, lan_nay}. Hai người bấm cùng lúc thì người sau nhận kết quả của người trước."""
    with _giu(i):
        k = _lay(i)
        if not k:
            raise Loi('Không còn khách này', 404)
        if nut(k, k['ma_da']) == 'xong':
            return {'id': k['da_id'], 'moi': bool(k['da_moi']), 'ma': k['da_ma'], 'lan_nay': False}
        if not k['ma_da']:
            raise Loi('Nơi nhận này chưa gắn dự án. Chủ hệ thống chọn dự án ở tab Nơi nhận')
        if du_an.loai(k['ma_da']) == 'dich_vu':
            raise Loi('Dự án này không có màn Khách hàng. Chọn một dự án bán hàng ở tab Nơi nhận')
        if k['tt'] == 'rac':
            raise Loi('Khách đang ở ngăn Nghi gửi rác. Đổi trạng thái sang Mới rồi chuyển')
        if not k['sdt']:
            raise Loi('Khách chưa để lại số điện thoại nên chưa chuyển được')
        if not k['ma_gui']:
            k['ma_gui'] = secrets.token_hex(12)
            with ghi() as c:
                c.execute("UPDATE kw_khach SET ma_gui=? WHERE id=? AND ma_gui=''", (k['ma_gui'], k['id']))
        try:
            r = du_an.goi(k['ma_da'], 'POST', '/noi-bo/khach-web', {'ma_gui': f"kw:{k['ma_gui']}:{k['luot']}", **{o: k[o] for o in ('ten', 'sdt', 'nhu_cau', 'trang', 'utm_campaign')}})
            if not isinstance(r, dict) or type(r.get('id')) is not int:
                raise Loi('Dự án không còn giữ khách này, có thể đã bị xóa ở đó')
        except Loi as e:
            with ghi() as c:
                c.execute('UPDATE kw_khach SET da_loi=?,hong_luot=? WHERE id=? AND ma_gui=?', (e.msg[:200], k['luot'] if e.code < 500 else k['hong_luot'], k['id'], k['ma_gui']))
            raise
        with ghi() as c:
            c.execute("UPDATE kw_khach SET da_ma=?,da_id=?,da_luot=?,da_moi=?,da_loi='' WHERE id=? AND ma_gui=?", (k['ma_da'], r['id'], k['luot'], int(r.get('moi') is True), k['id'], k['ma_gui']))  # khách bị xóa trong lúc chờ thì không ghi vào dòng của người khác
            nhat_ky(nguoi, 'Khách từ landing', f"{'Chuyển' if nguoi else 'Tự chuyển'} khách số {k['id']} sang dự án", ma=k['ma_da'])
        return {'id': r['id'], 'moi': r.get('moi') is True, 'ma': k['ma_da'], 'lan_nay': True}


CHO = f"""SELECT k.id,d.ma FROM kw_khach k JOIN kw_form f ON f.id=k.form_id JOIN du_an d ON d.id=f.du_an_id
    WHERE f.tu_chuyen=1 AND k.luc>=f.tu_luc AND k.da_luot<k.luot AND k.hong_luot<k.luot AND k.luot<={TU_TOI_DA} AND k.sdt<>'' AND k.tt NOT IN('rac','thoi','chot') AND k.id<? ORDER BY k.id DESC LIMIT 1"""


def tu_chuyen():
    """Có khách mới, hoặc tới lượt quét định kỳ: chạy nền, không bắt khách ở landing chờ."""
    if nen.db().execute('SELECT 1 FROM kw_form WHERE tu_chuyen=1 LIMIT 1').fetchone():
        _co.set()
        threading.Thread(target=_nen, daemon=True, name='chuyen-khach').start()


def _nen():
    while _co.is_set() and _tu.acquire(blocking=False):  # nhả khóa xong mà vừa có khách mới thì chạy tiếp, không bỏ sót
        try:
            _co.clear()
            _mot_luot()
        except Exception:
            logging.exception('Tự chuyển khách landing hỏng')
        finally:
            _tu.release()
            nen.nha()


def _mot_luot():
    moc, nghi = 2**62, set()
    while r := one(nen.db().execute(CHO, (moc,))):
        moc = r['id']
        if r['ma'] in nghi:
            continue
        try:
            chuyen(r['id'])
        except Loi as e:  # câu lỗi đã nằm ở da_loi, người xem thấy trên màn
            if e.code >= 500:
                nghi.add(r['ma'])  # dự án đang tắt hay treo: để cả lượt sau, không gọi dồn
