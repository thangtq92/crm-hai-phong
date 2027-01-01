"""Nhập gói skill và bối cảnh cho Trợ lý chuyên môn: {"loai":"goi-tro-ly","ban":1,"skill":[...],"ctx":[...]}. Nhập lại là cập nhật theo mã, không tạo trùng.
Gói không mở được tệp nội bộ cho AI: ô cho_ai trong gói bị bỏ qua, tệp đang là nội bộ thì vẫn là nội bộ, đổi nội dung thì công tắc cho AI đọc tắt lại để quản lý xem rồi mới bật."""
import json

from . import dv_tc as T
from .core import Loi, nhat_ky, rows

LON = 3_000_000  # byte


def _doc(x, b):
    """-> [(loai, mã, bản đang có, các ô)]. Sai một mục thì báo đúng mục đó, không nhập gì."""
    T.can_ql(x)
    g = b.get('goi')
    if len(x.raw or b'') > LON:
        raise Loi('Gói tối đa 3 MB', 413)
    if not isinstance(g, dict) or g.get('loai') != 'goi-tro-ly' or g.get('ban') != 1:
        raise Loi('Đây không phải gói trợ lý. Chọn đúng tệp có "loai": "goi-tro-ly", "ban": 1')
    ra = []
    for loai, bang, doc in (('ctx', 'dv_tc_ctx', T.doc_ctx), ('skill', 'dv_tc_skill', T.doc_skill)):
        ds = g.get(loai) or []
        if not isinstance(ds, list) or len(ds) > T.SO_MUC:
            raise Loi(f'Phần {loai} trong gói phải là danh sách, tối đa {T.SO_MUC} mục')
        co, thay = {r['ma']: r for r in rows(x.db.execute(f'SELECT * FROM {bang}'))}, set()
        for n, m in enumerate(ds, 1):
            if not isinstance(m, dict):
                raise Loi(f'Mục {loai} thứ {n} không đúng dạng')
            try:
                ma = T.doc_ma(m.get('ma'))
                d = doc(m)
            except Loi as e:
                raise Loi(f'Mục {loai} thứ {n}: {e.msg}') from None
            if ma in thay:
                raise Loi(f'Trong gói có hai mục {loai} cùng mã {ma}')
            thay.add(ma)
            if loai == 'ctx' and ma in co and co[ma]['mat']:
                d['mat'] = 1
            ra.append((loai, ma, co.get(ma), d))
    if not ra:
        raise Loi('Gói này trống')
    return ra


def _viec(cu, d):
    return 'them' if not cu else 'sua' if any(d[k] != cu[k] for k in d) else 'giu'


def xem(x, b):
    """{goi} -> {skill, ctx: [{ma, ten, viec: them|sua|giu, mat?}], them, sua, bo, thieu: [mã bối cảnh skill cần mà không có ở đâu]}. Không ghi gì."""
    ds = _doc(x, b)
    ra = {'skill': [], 'ctx': []}
    for loai, ma, cu, d in ds:
        ra[loai].append(dict(ma=ma, ten=d['ten'], viec=_viec(cu, d)) | ({'mat': d['mat']} if loai == 'ctx' else {'ctx': json.loads(d['ctx'])}))
    dem = [r['viec'] for v in ra.values() for r in v]
    co = {r['ma'] for r in ra['ctx']} | {r[0] for r in x.db.execute('SELECT ma FROM dv_tc_ctx')}
    return ra | dict(them=dem.count('them'), sua=dem.count('sua'), bo=dem.count('giu'), thieu=sorted({m for s in ra['skill'] for m in s['ctx']} - co))


def nhap(x, b):
    """{goi, ma_gui} -> {them, sua, bo}: bo là số mục giống hệt bản đang có nên bỏ qua."""
    so = {'them': 0, 'sua': 0, 'giu': 0}
    for loai, ma, cu, d in _doc(x, b):
        doi = bool(cu) and _viec(cu, d) == 'sua'
        if cu and cu['mau']:  # gói thật đè lên bản mẫu thì giữ lại khi dọn dữ liệu mẫu
            x.db.execute(f"UPDATE {'dv_tc_skill' if loai == 'skill' else 'dv_tc_ctx'} SET mau=0 WHERE id=?", (cu['id'],))
        so[T.ghi(x.db, loai, cu, ma, d, x.user['id'], {'cho_ai': 0} if loai == 'ctx' and doi else None)[1]] += 1
    nhat_ky(x.db, x.user['id'], 'Nhập gói trợ lý', f"Thêm {so['them']}, sửa {so['sua']}, giữ nguyên {so['giu']}")
    return dict(them=so['them'], sua=so['sua'], bo=so['giu'])
