"""API màn Việc CRM làm thay. Khung ở tu_lam/: soạn, chạy ở _chay.py, số đo và mức ở _do.py, danh sách ở _xem.py. Dạng dữ liệu: loi/GIAO-KEO.md."""
from . import tu_lam as tl
from .core import Loi, chuoi, doc_int, route
from .tu_lam import _chay, _do, _xem

MOI_TRANG = 20
AI_LAM = ('viec', 'xem_het')  # người làm việc được giao, hoặc người xem cả đội. Từng việc còn đòi quyền riêng của nó


def _viec(x, ma):
    v = tl.SO.get(ma) if isinstance(ma, str) else None
    if not v or not tl.duoc(x.user, v):  # không có và không được làm trả như nhau
        raise Loi('Không tìm thấy việc này', 404)
    return v


def _dong(x):
    r = _xem.cua(x.db, x.user, doc_int(x.body.get('id'), 'Mã đề xuất', 1))
    return tl.SO[r['viec']], r


def _la_chu(x):
    return x.user.get('chu') is True


def _tat_duoc(x):
    """Tắt là phía an toàn nên quản lý dự án cũng tắt được. Bật lại và nâng mức chỉ chủ dự án."""
    return _la_chu(x) or x.user['role'] == 'quanly'


def _ly_do(x):
    s = chuoi(x.body.get('ly_do'), 300)
    if len(s) < 3:
        raise Loi('Ghi lý do ngắn gọn')
    return s


@route('GET', '/api/tu_lam', quyen='xem_het')
def tong_quan(x):
    return {'ds': _do.tong_quan(x.db, x.user), 'tat_ca': tl.tat(x.db, tl.TAT_CA), 'la_chu': _la_chu(x), 'tat_duoc': _tat_duoc(x) and x.co('ghi'), 'ghi': x.co('ghi'), 'ten_muc': _do.TEN_MUC, 'hong': len(tl.HONG)}


@route('GET', '/api/tu_lam/dx', quyen=AI_LAM)
def de_xuat(x):
    nhom, trang = x.q.get('nhom') or 'cho', doc_int(x.q.get('trang') or 1, 'Trang', 1, 10000)
    if nhom not in _xem.NHOM:
        raise Loi('Nhóm đề xuất chưa đúng')
    ds, tong = _xem.danh_sach(x.db, x.user, _viec(x, x.q['ma']).ma if x.q.get('ma') else '', nhom, trang, MOI_TRANG)
    return {'ds': ds, 'tong': tong, 'trang': trang, 'moi_trang': MOI_TRANG}


@route('POST', '/api/tu_lam/chay', quyen=AI_LAM)
def chay(x):
    v, r = _dong(x)
    return _chay.nguoi_chay(x.db, v, r, x.user['id'], chuoi(x.body.get('dau'), 20), x.body.get('chu'))


@route('POST', '/api/tu_lam/bo', quyen=AI_LAM)
def bo(x):
    v, r = _dong(x)
    _chay.nguoi_bo(x.db, v, r, x.user['id'], _ly_do(x))


@route('POST', '/api/tu_lam/sai', quyen=AI_LAM)
def sai(x):
    v, r = _dong(x)
    return _do.bao_sai(x.db, v, r, x.user['id'], _ly_do(x), x.body.get('hoan') is True)


@route('POST', '/api/tu_lam/gio', quyen=AI_LAM)
def gio(x):
    v, buoc = _viec(x, x.body.get('ma')), x.body.get('buoc')
    if buoc not in ('bat_dau', 'xong', 'bo'):
        raise Loi('Bước đo chưa đúng')
    return _do.bam_gio(x.db, v, x.user['id'], buoc)


@route('POST', '/api/tu_lam/quet', quyen='xem_het')
def quet(x):
    """Soạn lại ngay, chạy ở nền: lệnh gửi lên đang giữ khóa ghi."""
    v = _viec(x, x.body.get('ma'))
    if not v.tim:
        raise Loi('Việc này chỉ soạn khi có người mở, không quét được')
    if tl.tat(x.db, v.ma):
        raise Loi('Việc này đang tắt', 409)
    _chay.quet_nen(v)


@route('POST', '/api/tu_lam/tat', quyen='xem_het')
def tat(x):
    ma, co = x.body.get('ma'), x.body.get('tat')
    if not isinstance(co, bool):
        raise Loi('Chọn tắt hoặc bật')
    if not _tat_duoc(x):
        raise Loi('Chỉ quản lý dự án hoặc chủ dự án tắt được', 403)
    if not co and not _la_chu(x):
        raise Loi('Chỉ chủ dự án bật lại được', 403)
    _do.dat_tat(x.db, ma if ma == tl.TAT_CA else _viec(x, ma).ma, co, x.user['id'])


@route('POST', '/api/tu_lam/muc', quyen='xem_het')
def muc(x):
    """Nâng: chỉ chủ dự án, đủ điều kiện. Hạ về mức 1: quản lý dự án cũng được."""
    v, m = _viec(x, x.body.get('ma')), doc_int(x.body.get('muc'), 'Mức', 1, 3)
    if m == 1:
        if not _tat_duoc(x):
            raise Loi('Chỉ quản lý dự án hoặc chủ dự án hạ mức được', 403)
        return _do.ve_mot(x.db, v, x.user['id'])
    if not _la_chu(x):
        raise Loi('Chỉ chủ dự án nâng mức được', 403)
    _do.nang(x.db, v, m, x.user['id'])
