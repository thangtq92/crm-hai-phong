"""API chặn đơn dễ hoàn: danh sách phải gọi trước khi gửi, quản lý bỏ qua, công tắc, số đo. Luật nằm ở don_chan.py, bấm "Đã gọi xác nhận" đi qua /api/don/goi có sẵn."""
from . import don_chan, don_chan_do, rules
from .api_don_loat import _ids
from .api_don_xl import _don
from .core import Loi, chuoi, doc_int, route


@route('GET', '/api/don/chan', quyen='don')
def ds(x):
    """?ids=1,2 chỉ các đơn đó; không có ids thì mọi đơn chưa gửi trong phạm vi người xem. ?owner= cho người xem được cả đội."""
    ids = _ids([i for i in x.q['ids'].split(',') if i]) if x.q.get('ids') else None
    owner = doc_int(x.q['owner'], 'Nhân viên') if x.co('xem_het') and x.q.get('owner') else None if x.co('xem_het') else x.user['id']
    return don_chan.danh_sach(x.db, owner, ids, doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100))


@route('POST', '/api/don/chan/bo_qua', quyen='don_lui')
def bo_qua(x):
    """{id, ly_do}: quản lý cho gửi mà không gọi khách."""
    o, c = _don(x, x.body.get('id'))
    ly_do = chuoi(x.body.get('ly_do'), 300)
    don_chan.bo_qua(x.db, o, ly_do, x.user['id'])
    rules.ghi(x.db, c['id'], x.user['id'], 'don', f"Đơn #{o['id']}: cho gửi không cần gọi xác nhận. {ly_do}", o['status'])
    return {'ok': True, 'rui_ro_gui': don_chan.tinh(x.db, [o['id']])[o['id']]}


@route('POST', '/api/don/chan/bat', quyen='cd_gia')
def bat(x):
    """{bat: true|false}: bật, tắt chặn gửi của dự án này. tha: số đơn đang giữ được chạy tiếp khi tắt."""
    moi = x.body.get('bat')
    if not isinstance(moi, bool):
        raise Loi('Chọn bật hoặc tắt')
    n = don_chan.dat_bat(x.db, moi, x.user['id'])
    return {'ok': True, 'bat': moi, 'tha': n}


@route('GET', '/api/don/chan/do', quyen='xem_het')
def do(x):
    return {'bat': don_chan.bat(x.db), **don_chan_do.truoc_sau(x.db), 'thu': don_chan_do.thu_nguoc(x.db)}
