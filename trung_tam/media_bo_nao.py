"""Đưa kiến thức trong Bộ não dự án vào một video của Phòng Media, có người bấm chọn từng mục.
Người bấm phải xem được bản đồ (Chủ hệ thống, hoặc Giám đốc ở trong dự án), đang được vào dự án đó, và có quyền duyệt video ở đó (dự án tự kiểm).
Trình duyệt chỉ gửi mã mục. Chữ luôn đọc từ bản đồ đang lưu, chỉ mục đã chốt; mục còn là đề xuất thì không đưa sang."""
from . import bo_nao, du_an, tai_khoan
from .nen import Loi, nhat_ky, route, so_nguyen

TOI_DA = 12  # mục cho một video: nhiều hơn thì lệnh dài, Claude dễ bỏ sót ý chính


def _vao(x, ma):
    """(bản đồ, mã người trong dự án). Thiếu một trong hai thì báo như nhau, không cho biết dự án có bản đồ hay không."""
    ban = bo_nao.ban_duoc_xem(x, ma) if isinstance(ma, str) else None
    tv = tai_khoan.vao_du_an(x.user, ma) if ban else None
    if not tv:
        raise Loi('Chưa có bản đồ bộ não của dự án này, hoặc bạn không được xem', 404)
    return ban, tv['nguoi_id']


@route('GET', '/tt/api/media/bo-nao', vai=('lanh_dao',))
def chon(x):
    """?ma=<dự án>&bai=<mã video> -> {luc, toi_da, vung: [{ten, muc: [{id, ten, mo, chon}]}]}, chỉ mục đã chốt."""
    ma, bai = x.q.get('ma'), so_nguyen(x.q.get('bai'), 'Mã video')
    ban, nguoi = _vao(x, ma)
    da = set(du_an.goi(ma, 'GET', f'/noi-bo/media/ngu-canh?nguoi={nguoi}&bai={bai}')['da'])
    vung = [{'ten': v['ten'], 'muc': [{'id': m['id'], 'ten': m['ten'], 'mo': m['mo'], 'chon': m['id'] in da} for m in v['muc'] if m['tt'] == 'c']} for v in ban['vung']]
    return {'luc': ban['luc'], 'toi_da': TOI_DA, 'vung': [v for v in vung if v['muc']]}


@route('POST', '/tt/api/media/bo-nao', vai=('lanh_dao',))
def dua(x):
    """{ma, bai, muc: [mã mục]}: thay trọn phần bộ não của video này. Danh sách rỗng là bỏ hết."""
    ma, bai, muc = x.body.get('ma'), so_nguyen(x.body.get('bai'), 'Mã video'), x.body.get('muc')
    if not isinstance(muc, list) or not all(isinstance(m, str) for m in muc):
        raise Loi('Chọn mục trong danh sách')
    if len(set(muc)) > TOI_DA:
        raise Loi(f'Chọn tối đa {TOI_DA} mục cho một video')
    ban, nguoi = _vao(x, ma)
    co = {m['id']: m for v in ban['vung'] for m in v['muc'] if m['tt'] == 'c'}
    if any(m not in co for m in muc):
        raise Loi('Có mục không còn trong bộ não. Mở lại rồi chọn', 409)
    ds = [{'ma': m, 'ten': co[m]['ten'], 'nd': co[m]['mo']} for m in dict.fromkeys(muc)]
    du_an.goi(ma, 'POST', '/noi-bo/media/ngu-canh', {'nguoi': nguoi, 'bai': bai, 'ds': ds})
    nhat_ky(x.user['id'], 'Đưa kiến thức bộ não vào video', f'{len(ds)} mục', ma)
    return {'so': len(ds)}
