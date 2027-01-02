"""Người viết thêm, sửa, bỏ ảnh của bài kênh Website. Chỉ làm được lúc còn sửa được bài: đã gửi duyệt là khóa cùng chữ, nên ảnh lên website đúng là ảnh đã duyệt. Bảng và tệp ở dv_web_anh.py."""
from . import dv_bai as bai, dv_mkt as M, dv_web as V, dv_web_anh as A, dv_web_chu as C, kho_anh
from .core import Loi, Tep, bay_gio, chen, doc_int

VIEC = ('alt', 'dai_dien', 'bo_dai_dien', 'chen', 'rut', 'bo')
DAI_ALT, DAI_BAI = 200, 20000  # ký tự; DAI_BAI khớp dv_bai.luu


def _cham(x, h, viec):
    luc = V._luc()
    V.ghi(x.db, h['id'], dict(updated=luc))
    M.nk(x.db, 'bai', h['id'], x.user['id'], viec)
    return luc


def them(x):
    """?id=, thân là nội dung ảnh -> {ma, da_co?}. Gửi lại đúng ảnh đó thì không thành hai."""
    h, w = V.lay_sua(x, x.q.get('id'))
    co = {a['ma'] for a in w['anh']}
    if len(co) >= A.TOI_DA:
        raise Loi(f'Mỗi bài tối đa {A.TOI_DA} ảnh. Bỏ bớt ảnh không dùng')
    ma = A.ghi_tep(x.raw, x.user['id'])
    if ma in co:
        return dict(ma=ma, da_co=True)
    chen(x.db, 'dv_web_anh', dict(bai_id=h['id'], ma=ma, nang=len(x.raw), boi=x.user['id'], luc=bay_gio()))
    _cham(x, h, 'Thêm ảnh')
    return dict(ma=ma)


def xem(x):
    """?id= &ma= -> ảnh. Xem được bài mới xem được ảnh, và chỉ ảnh của chính bài đó."""
    _, w = V.lay(x, x.q.get('id'))
    if x.q.get('ma') not in {a['ma'] for a in w['anh']}:
        raise Loi('Không có ảnh này', 404)
    d = A.doc(x.q['ma'])
    t = Tep('anh', kho_anh.loai(d), d)
    t.xem = True
    return t


def sua(x, b):
    """{id, viec, ma, alt?, sau?} -> {updated}. chen: đặt ảnh vào chữ của bài, sau = 0 là sau đoạn mở đầu, n là ngay dưới tiêu đề phụ thứ n. rut: lấy ảnh khỏi chữ, vẫn giữ trong bài. bo: bỏ hẳn."""
    viec = M.doc_chon(b.get('viec'), VIEC, 'Việc')
    h, w = V.lay_sua(x, b.get('id'))
    if viec != 'bo_dai_dien' and not any(a['ma'] == b.get('ma') for a in w['anh']):
        raise Loi('Ảnh này không còn trong bài. Mở lại bài để xem bản mới', 404)
    ma, db = b.get('ma'), x.db
    if viec == 'alt':
        alt = ' '.join(C.sach(b['alt']).split()) if isinstance(b.get('alt'), str) else ''
        if len(alt) > DAI_ALT:
            raise Loi(f'Chữ thay thế dài quá {DAI_ALT} ký tự')
        db.execute('UPDATE dv_web_anh SET alt=? WHERE bai_id=? AND ma=?', (alt, h['id'], ma))
    elif viec in ('dai_dien', 'bo_dai_dien'):
        V.ghi(db, h['id'], dict(dai_dien=ma if viec == 'dai_dien' else A.BO))
    else:
        nd = C.rut_anh(h['nd'], ma)
        if viec == 'chen':
            nd = C.chen_anh(nd, doc_int(b.get('sau') or 0, 'Vị trí', 0, 500), ma)
            if len(nd) > DAI_BAI:
                raise Loi('Bài đã dài kín chỗ, không chèn thêm được. Rút bớt chữ rồi làm lại')
        elif viec == 'bo':
            db.execute('DELETE FROM dv_web_anh WHERE bai_id=? AND ma=?', (h['id'], ma))
            if w['dai_dien'] == ma:
                V.ghi(db, h['id'], dict(dai_dien=''))
        M.ghi(db, 'bai', h, dict(nd=nd) | ({'soan': bai.them_soan(h['soan'], x.user['id'])} if nd != h['nd'] else {}), x.user['id'])
    return dict(updated=_cham(x, h, {'alt': 'Sửa chữ thay thế của ảnh', 'dai_dien': 'Chọn ảnh đại diện', 'bo_dai_dien': 'Bỏ ảnh đại diện', 'chen': 'Đặt ảnh vào bài', 'rut': 'Lấy ảnh khỏi chữ', 'bo': 'Bỏ ảnh'}[viec]))
