"""API Bàn giao ca (màn ban-giao). Cách soạn và luật phiếu ở ban_giao.py."""
from . import ban_giao as bg
from . import quyen, rules
from .core import Loi, bay_gio, chuoi, doc_int, nhat_ky, route, sua

MAN = 'viec'


def _nguoi(x):
    return bg.nguoi_nhan(x.db, x.user['id'], lambda role: {MAN, 'ghi'} <= quyen.cua(x.db, role))


def _phieu(x, cot, *tt):
    """Phiếu của chính người gọi, đang ở một trong các bước tt."""
    g = bg.lay(x.db, doc_int(x.body.get('id'), 'Mã phiếu'))
    if g[cot] != x.user['id']:
        raise Loi('Không tìm thấy phiếu bàn giao', 404)
    if g['tt'] not in tt:
        raise Loi('Phiếu này đã đổi. Tải lại trang để xem', 409)
    return g


@route('GET', '/api/ban_giao', quyen=MAN)
def man(x):
    nhan, giao = bg.cua_toi(x.db, x.user['id'])
    return {'soan': bg.soan(x.db, x.user['id']), 'nguoi': _nguoi(x), 'nhan': nhan, 'giao': giao, 'han': bg.HAN, 'mo_khach': int(bool(rules.cai_dat(x.db)['ban_giao_mo_khach']))}


@route('GET', '/api/ban_giao/so', quyen=MAN)
def so(x):
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 100)
    return bg.tap(x.db, x.user['id'], x.co('xem_het'), trang, moi) | {'trang': trang, 'moi': moi}


@route('GET', '/api/ban_giao/phieu', quyen=MAN)
def mot_phieu(x):
    g = bg.lay(x.db, doc_int(x.q.get('id'), 'Mã phiếu'))
    het = x.co('xem_het')
    if not het and x.user['id'] not in (g['giao_id'], g['nhan_id']):
        raise Loi('Không tìm thấy phiếu bàn giao', 404)
    cua = x.user['id'] == g['giao_id']
    return bg.day_du(x.db, g, het or cua or g['tt'] == 'nhan', x.user['id'] if cua and not het else None)


@route('POST', '/api/ban_giao/giao', quyen=MAN)
def giao(x):
    """nhan_id, ghi_chu, muc [{khoa, ghi_chu}]."""
    ds, nhan_id = x.body.get('muc') or [], doc_int(x.body.get('nhan_id'), 'Người ca sau')
    if not isinstance(ds, list) or len(ds) > bg.TOI_DA * len(bg.LOAI) or not all(isinstance(m, dict) for m in ds):
        raise Loi('Danh sách mục bàn giao chưa đúng')
    ten = next((n['name'] for n in _nguoi(x) if n['id'] == nhan_id), None)
    if not ten:
        raise Loi('Chọn người ca sau')
    pid = bg.giao(x.db, x.user['id'], nhan_id, chuoi(x.body.get('ghi_chu'), 2000), {chuoi(m.get('khoa'), 140): chuoi(m.get('ghi_chu'), 300) for m in ds})
    nhat_ky(x.db, x.user['id'], 'Bàn giao ca', f'Phiếu {pid}, {len(ds)} mục, giao cho {ten}')
    return {'id': pid}


@route('POST', '/api/ban_giao/nhan', quyen=MAN)
def nhan(x):
    """id, nhan (true nhận, false từ chối), ly_do khi từ chối."""
    g, ly_do = _phieu(x, 'nhan_id', 'cho'), chuoi(x.body.get('ly_do'), 300)
    if x.body.get('nhan') is True:
        bg.nhan(x.db, g)
    elif not ly_do:
        raise Loi('Ghi lý do chưa nhận được ca')
    else:
        bg.khep(x.db, g, 'tu_choi', ly_do)
    nhat_ky(x.db, x.user['id'], 'Bàn giao ca', f"{'Nhận' if x.body.get('nhan') is True else 'Từ chối'} phiếu {g['id']} của {g['giao_ten']}")
    return {}


@route('POST', '/api/ban_giao/rut', quyen=MAN)
def rut(x):
    bg.khep(x.db, _phieu(x, 'giao_id', 'cho'), 'huy')
    return {}


@route('POST', '/api/ban_giao/muc', quyen=MAN)
def xong_muc(x):
    """id, kq: người giữ ca ghi đã làm gì. Câu này vào lịch sử của khách để người phụ trách đọc; việc và lịch của khách giữ nguyên."""
    m, kq = bg.muc_dang_giu(x.db, doc_int(x.body.get('id'), 'Mã mục'), x.user['id']), chuoi(x.body.get('kq'), 1000)
    if m['tt']:
        raise Loi('Mục này đã xong')
    if not kq:
        raise Loi('Ghi đã làm gì với khách')
    sua(x.db, 'ban_giao_muc', m['id'], dict(tt='xong', kq=kq, luc_xong=bay_gio()))
    if m['customer_id']:
        rules.ghi(x.db, m['customer_id'], x.user['id'], 'ghi_chu', f"Làm thay ca trước ({m['viec']}): {kq}")
    return {}


@route('POST', '/api/ban_giao/xong', quyen=MAN)
def het_ca(x):
    bg.khep(x.db, _phieu(x, 'nhan_id', 'nhan'), 'xong')
    return {}
