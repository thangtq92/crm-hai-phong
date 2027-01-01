"""API lịch nội dung của dự án Dịch vụ. Luật ở dv_bai.py."""
from . import dv_bai as bai
from . import dv_bai_doc as doc
from . import dv_mkt as M, dv_web
from .core import Loi, doc_ngay, route

MAN = 'lich-noi-dung'


@route('GET', '/api/dv/bai', quyen=MAN)
def ds(x):
    """?q= &kenh= &cd= &viet=<id>|toi &tt=0..5|lam|gap|tre &trang= &moi_trang= → {ds, tong, trang, moi, so {tong, lam, cho, lich, dang, gap, tre}}"""
    return doc.ds(x)


@route('GET', '/api/dv/bai/lich', quyen=MAN)
def lich(x):
    """?thang=YYYY-MM và bộ lọc như danh sách → {tu, den, ds, so, chua_ngay}: mọi bài trong các tuần chứa tháng đó, tới 400 bài."""
    return doc.lich(x)


@route('GET', '/api/dv/bai/bang', quyen=MAN)
def bang(x):
    """Sáu cột trạng thái, mỗi cột 20 bài. ?cot=&tu= lấy tiếp một cột."""
    return doc.bang(x)


@route('GET', '/api/dv/bai/mot', quyen=MAN)
def mot(x):
    return doc.mot(x)


@route('GET', '/api/dv/bai/chon', quyen=MAN)
def chon(x):
    """Ô chọn trong hộp soạn bài: chiến dịch, hạng mục, người duyệt được."""
    return doc.chon(x)


@route('POST', '/api/dv/bai', quyen=MAN)
def luu(x):
    return M.mot_lan(x, 'bai', lambda: {'id': bai.luu(x, x.body)})


@route('POST', '/api/dv/bai/buoc', quyen=MAN)
def buoc(x):
    return {'tt': bai.buoc(x, x.body)}


@route('POST', '/api/dv/bai/nhan-ban', quyen=MAN)
def nhan_ban(x):
    return {'so': bai.nhan_ban(x, x.body)}


@route('POST', '/api/dv/bai/ngay', quyen=MAN)
def ngay(x):
    """{id, ngay}: kéo bài sang ngày khác trên lịch."""
    b = bai.lay(x, x.body.get('id'))
    if 'sua' not in bai.duoc_lam(b, x.user, set()) or b['tt'] == bai.DANG:
        raise Loi('Bài đã đăng, hoặc không phải bài của bạn', 403)
    moi = doc_ngay(x.body.get('ngay'), 'Ngày đăng')
    M.ghi(x.db, 'bai', b, {'ngay': moi}, x.user['id'])
    M.nk(x.db, 'bai', b['id'], x.user['id'], 'Dời ngày đăng', f'Sang {moi[8:]}/{moi[5:7]}')


@route('POST', '/api/dv/bai/loi', quyen=MAN)
def loi(x):
    M.loi_ghi(x, 'bai', bai.lay(x, x.body.get('id'))['id'])


@route('POST', '/api/dv/bai/bo', quyen=MAN)
def bo(x):
    b = bai.lay(x, x.body.get('id'))
    if 'bo' not in bai.duoc_lam(b, x.user, set()):
        raise Loi('Bạn không bỏ được bài này', 403)
    dv_web.chan(x.db, b, 'bo')
    M.bo(x, 'bai')
