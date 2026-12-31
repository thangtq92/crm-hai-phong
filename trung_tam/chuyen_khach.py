"""Chuyển khách từ landing sang màn Khách hàng của dự án bán hàng (YC-142). Dự án nhận ở loi/crm/khach_web.py.

Bấm tay ở màn Khách từ landing, hoặc tự chuyển nếu nơi nhận bật tu_chuyen (mặc định tắt). Mỗi lượt gửi của khách có một mã kw:<số>:<lần>, dự án nhận trùng mã thì không ghi thêm.
Chuyển hỏng thì khách ở nguyên, câu lỗi ghi vào da_loi để người xem biết. Không ghi tên hay số khách ra nhật ký."""
import logging
import threading

from . import du_an, nen
from .nen import Loi, bay_gio, ghi, nhat_ky, one, rows

COT = {'kw_khach': (('da_ma', "TEXT NOT NULL DEFAULT ''"), ('da_id', 'INTEGER'), ('da_lan', 'INTEGER NOT NULL DEFAULT 0'), ('da_moi', 'INTEGER NOT NULL DEFAULT 0'), ('da_loi', "TEXT NOT NULL DEFAULT ''")),
       'kw_form': (('tu_chuyen', 'INTEGER NOT NULL DEFAULT 0'),)}
MOT_LUOT = 50  # khách tự chuyển mỗi lượt, phần còn lại đi cùng lượt sau
_khoa, _tu = threading.Lock(), threading.Lock()


def khoi_tao():
    c = nen.db()
    for bang, cot in COT.items():
        co = {r['name'] for r in c.execute(f'PRAGMA table_info({bang})')}
        for ten, kieu in cot:
            if ten not in co:
                c.execute(f'ALTER TABLE {bang} ADD COLUMN {ten} {kieu}')


def _lay(i):
    return one(nen.db().execute("SELECT k.*,COALESCE(d.ma,'') ma_da,COALESCE(d.ten,'') ten_da FROM kw_khach k JOIN kw_form f ON f.id=k.form_id LEFT JOIN du_an d ON d.id=f.du_an_id WHERE k.id=?", (i,)))


def nut(k, ma_da):
    """'' chưa gắn dự án bán hàng; 'gui' chuyển được; 'lai' khách gửi thêm sau lần chuyển; 'xong' đã chuyển."""
    if k['da_id'] and k['da_lan'] >= k['lan']:
        return 'xong'
    if not ma_da or du_an.loai(ma_da) == 'dich_vu':
        return 'xong' if k['da_id'] else ''
    return 'lai' if k['da_id'] else 'gui'


def chuyen(i, nguoi=None):
    """Chuyển khách số i. Trả {id, moi, ma, lan_nay}. Hai người bấm cùng lúc thì người sau nhận kết quả của người trước."""
    with _khoa:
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
        try:
            r = du_an.goi(k['ma_da'], 'POST', '/noi-bo/khach-web', {'ma_gui': f"kw:{k['id']}:{k['lan']}", **{o: k[o] for o in ('ten', 'sdt', 'nhu_cau', 'trang', 'utm_campaign')}})
            if not isinstance(r, dict) or type(r.get('id')) is not int:
                raise Loi('Dự án không còn giữ khách này, có thể đã bị xóa ở đó')
        except Loi as e:
            with ghi() as c:
                c.execute('UPDATE kw_khach SET da_loi=? WHERE id=?', (e.msg[:200], k['id']))
            raise
        with ghi() as c:
            c.execute("UPDATE kw_khach SET da_ma=?,da_id=?,da_lan=?,da_moi=?,da_loi='' WHERE id=?", (k['ma_da'], r['id'], k['lan'], int(r.get('moi') is True), k['id']))
            nhat_ky(nguoi, 'Khách từ landing', f"{'Chuyển' if nguoi else 'Tự chuyển'} khách số {k['id']} sang dự án", ma=k['ma_da'])
        return {'id': r['id'], 'moi': r.get('moi') is True, 'ma': k['ma_da'], 'lan_nay': True}


def tu_chuyen(form_id):
    """Có khách mới ở nơi nhận bật tự chuyển: chạy nền, không bắt khách ở landing chờ. Lượt trước hỏng thì khách đó được thử lại cùng lượt này."""
    if nen.db().execute('SELECT 1 FROM kw_form WHERE id=? AND tu_chuyen=1 AND du_an_id IS NOT NULL', (form_id,)).fetchone():
        threading.Thread(target=_nen, args=(form_id,), daemon=True, name='chuyen-khach').start()


def _nen(form_id):
    if not _tu.acquire(blocking=False):
        return  # lượt đang chạy tự hỏi lại tới khi hết khách chờ
    try:
        da = set()
        while True:
            ds = rows(nen.db().execute("SELECT id FROM kw_khach WHERE form_id IN(SELECT id FROM kw_form WHERE tu_chuyen=1 AND du_an_id IS NOT NULL) AND da_lan<lan AND sdt<>'' AND tt NOT IN('rac','thoi') ORDER BY id DESC LIMIT ?", (MOT_LUOT,)))
            ds = [r['id'] for r in ds if r['id'] not in da]
            if not ds:
                return
            for i in ds:
                da.add(i)
                try:
                    chuyen(i)
                except Loi:
                    pass  # câu lỗi đã nằm ở da_loi, người xem thấy trên màn
    except Exception:
        logging.exception('Tự chuyển khách landing hỏng')
    finally:
        _tu.release()
        nen.nha()
