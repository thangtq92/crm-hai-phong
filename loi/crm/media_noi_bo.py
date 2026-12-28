"""Phòng Media, phần Trung tâm gọi vào (noi_bo.DUONG). Hai loại người gọi:
người đăng nhập ở Trung tâm, gửi kèm mã người trong dự án, quyền vẫn do dự án kiểm; và trạm dựng, phải kiểm khóa trước mọi việc."""
from . import media as M
from . import media_bai, media_loat, media_viec, quyen
from .core import Ctx, Loi, doc_int, one, rows

BO_NAO = 'bo_nao'
LON = {'/noi-bo/media/tra': 700_000}  # byte: gói trả kết quả có kèm ảnh bìa


def _nguoi(db, nguoi):
    u = one(db.execute('SELECT id,name,role FROM users WHERE id=? AND active=1', (doc_int(nguoi, 'Mã người'),)))
    if not u:
        raise Loi('Bạn chưa có tên trong dự án này', 403)
    return Ctx(db, u | {'quyen': quyen.cua(db, u['role'])}, {}, {}, b'', '')


def _video(db, nguoi, bai):
    """(ngữ cảnh người gọi, video) khi người này duyệt được video đó."""
    x = _nguoi(db, nguoi)
    if not x.co(M.DUYET):
        raise Loi('Cần quyền duyệt video để chọn kiến thức từ Bộ não', 403)
    return x, M.lay_sua(x, bai)


def ngu_canh_xem(db, b, q):
    _, v = _video(db, q.get('nguoi'), q.get('bai'))
    return {'da': [r['ma'] for r in rows(db.execute('SELECT ma FROM md_ngu_canh WHERE bai_id=? AND nguon=?', (v['id'], BO_NAO)))]}


def ngu_canh(db, b, q):
    x, v = _video(db, b.get('nguoi'), b.get('bai'))
    ds = b.get('ds') if isinstance(b.get('ds'), list) else []
    if not all(isinstance(m, dict) for m in ds):
        raise Loi('Danh sách kiến thức chưa đúng dạng')
    media_bai.them_ngu_canh(db, v['id'], BO_NAO, ds, x.user['id'])
    M.nk(db, v['id'], x.user['id'], 'Chọn kiến thức từ Bộ não', f'{len(ds)} mục')
    return {'so': len(ds)}


def _phieu(fn):
    """Bước nào cần phiếu giao việc: ai sửa được video thì hỏi được, còn giao được cho ai thì Trung tâm kiểm."""
    def chay(db, b, q):
        x = _nguoi(db, b.get('nguoi'))
        if not x.co(M.GHI, M.DUYET):
            raise Loi('Bạn chưa có quyền giao việc ở Phòng Media', 403)
        return fn(x, b)
    return chay


def _tram(fn):
    return lambda db, b, q: fn(db, media_viec.xac_thuc(db, b.get('khoa')), b)


DUONG = {('POST', '/noi-bo/media/can-phieu'): _phieu(media_loat.can_phieu), ('POST', '/noi-bo/media/da-phieu'): _phieu(media_loat.da_phieu),
         ('GET', '/noi-bo/media/ngu-canh'): ngu_canh_xem, ('POST', '/noi-bo/media/ngu-canh'): ngu_canh,
         ('POST', '/noi-bo/media/lay'): _tram(lambda db, t, b: media_viec.tram_lay(db, t, b.get('them') is True)),
         ('POST', '/noi-bo/media/bao'): _tram(media_viec.tram_bao), ('POST', '/noi-bo/media/tra'): _tram(media_viec.tram_tra)}
