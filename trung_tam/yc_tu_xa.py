"""Khóa chỉ đọc cho phiên Claude trên cloud: lấy các yêu cầu người giao việc ĐÃ DUYỆT ở Sổ yêu cầu, kèm ảnh của chính các việc đó. Chủ dự án đồng ý 29/12/2026.
Việc chờ duyệt, lưu tạm, loại trừ, đã xóa, đã xong thì không trả. Khóa không đổi được gì: đọc xong việc vẫn ở nguyên ngăn, sổ ghi là xong thì mới sang Đã xong."""
import json
import re

from . import nen, phieu_lenh as P, trao_doi_anh, yc_anh as A, yc_duyet as Y, yc_phieu, yc_quyet as Q
from .nen import Loi, bay_gio, route, rows
from .xem_tu_xa import Khoa

TOI_DA = 100
DOC = Khoa('yc_tu_xa', 'hpy_', 'Khóa đọc yêu cầu', 60)
DOC.loi_doc('/tt/api/so-yeu-cau/tu-xa', '/tt/api/so-yeu-cau/tu-xa/anh')

_CHE = ((re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+'), '[email]'), (re.compile(r'(?<![\w.])(?:\+?84|0)(?:[ .-]?\d){9}(?!\d)'), '[số điện thoại]'),
        (re.compile(r'(?i)(mật khẩu|mat khau|password|token|api key)(\s*(?::|=|là)\s*)\S+'), r'\1\2[đã che]'), (re.compile(r'\b(?:sk|hp[a-z])[-_][\w-]{16,}'), '[khóa]'))


def che(chu):
    """Che email, số điện thoại, mật khẩu, khóa lỡ nằm trong câu yêu cầu trước khi gửi ra ngoài. Giữ nguyên các chữ và số khác vì đó là nội dung việc."""
    for mau, thay in _CHE:
        chu = mau.sub(thay, chu or '')
    return chu


def che_phieu(r, p, chot):
    """Che TRƯỚC khi tách: nhãn và mật khẩu nằm hai dòng thì tách rồi mới che là lọt."""
    if not chot:
        return P.tach(che(r['hoi']), che(r['tieu']))
    return {k: che('\n'.join(v)).split('\n') if v and isinstance(v, list) else che(v) if v else v for k, v in p.items()}


def _dang_lam():
    """Mọi mục đã duyệt mà sổ chưa ghi xong, việc gấp trước, cùng mức thì duyệt trước đứng trước."""
    return rows(nen.db().execute("SELECT m.id,m.khoa,m.hoi,m.tt,m.uu,m.doi,m.gui,m.tieu,m.loai,m.nguoi,m.nguon,m.tra,t.vai_he_thong vai FROM yc_muc m LEFT JOIN tai_khoan t ON t.id=m.nguoi WHERE m.tt IN('hang','gui') AND m.id NOT IN(SELECT value FROM json_each(?)) ORDER BY m.uu,m.doi,m.id",
                                 (json.dumps(sorted(Y._da_xong())),)))


def _quyet():
    """Chủ dự án đã quyết gì ở các dòng Chờ bạn của sổ, kể cả câu không làm: [{so: mã dòng sổ, ma, kq: tra_loi|duyet|khong_lam, tra_loi, luc}]."""
    cho = Q.cho()
    ds = rows(nen.db().execute("SELECT id,khoa,tt,tra,doi FROM yc_muc WHERE nguon='so' AND tt IN('hang','gui','loai') AND khoa IN(SELECT value FROM json_each(?)) ORDER BY doi DESC LIMIT ?", (json.dumps(list(cho)), TOI_DA)))
    return [{'so': r['khoa'][3:], 'ma': Y.ma(r['id']), 'kq': 'khong_lam' if r['tt'] == 'loai' else 'tra_loi' if r['tra'] else 'duyet', 'tra_loi': che(r['tra']), 'luc': r['doi']} for r in ds]


@route('GET', '/tt/api/so-yeu-cau/khoa', vai=('chu',))
def tinh_trang(x):
    """-> {duoc, co, tao, het, dung}."""
    return DOC.tinh_trang(x)


@route('POST', '/tt/api/so-yeu-cau/khoa', vai=('chu',))
def dat(x):
    """{viec: tao|bo, mat_khau} -> {khoa?}."""
    return DOC.dat(x)


@route('GET', '/tt/api/so-yeu-cau/tu-xa', mo=True)
def tu_xa(x):
    """Cần dòng Authorization: Bearer <khóa>. -> {luc, tong, chuyen:[{tk, tu, nhanh, viec, luc}], thu_tu:[mã nhánh], tu_giao_cho:[mã việc tự giao chưa được cho lên bản], ds:[{ma, tu_giao: CRM tự tạo nên dừng ở nhánh, giao_cho, tt, muc, tieu, loai, nguoi_gui, hoi, duyet_luc, gui, so: mã dòng sổ nếu việc lấy từ sổ, tra_loi: câu chủ dự án trả lời, anh:[{ten, ma}]}], quyet:[{so, ma, kq: tra_loi|duyet|khong_lam, tra_loi, luc}]}. nguoi_gui: vai trò và mã, không có tên."""
    from . import kd_tu_giao, pl_dieu_phoi  # tệp đó đọc lại khóa ở đây
    DOC.kiem(x)
    ds, dp = _dang_lam(), pl_dieu_phoi.cho_coder()
    ds.sort(key=lambda r: r['id'] not in dp['yc'])  # việc đã chỉ đích danh ai làm thì không bao giờ bị cắt
    anh, phieu = A.cua([r['khoa'] for r in ds[:TOI_DA]]), yc_phieu.cua(ds[:TOI_DA])
    return {'luc': bay_gio(), 'tong': len(ds), 'tu_giao_cho': kd_tu_giao.chua_cho_len(), 'chuyen': [c | {'viec': che(c['viec'])} for c in dp['chuyen']], 'thu_tu': dp['thu_tu'], 'quyet': _quyet(), 'ds': [{'ma': Y.ma(r['id']), 'giao_cho': dp['yc'].get(r['id'], ''), 'tt': r['tt'], 'muc': Y.UU[r['uu']], 'tieu': che(r['tieu']), 'loai': Y.LOAI.get(r['loai'], ''), 'nguoi_gui': Y.tu_ai(r), 'hoi': che(r['hoi']), 'phieu': che_phieu(r, *phieu[r['id']]), 'phieu_chot': phieu[r['id']][1], 'duyet_luc': r['doi'], 'gui': r['gui'], 'so': r['khoa'][3:] if r['nguon'] == 'so' else '', 'tra_loi': che(r['tra']), 'tu_giao': r['khoa'].startswith(kd_tu_giao.DAU + '#'),
            'anh': [{'ten': f"{Y.ma(r['id'])}-{i + 1}.jpg", 'ma': a['ma']} for i, a in enumerate(anh.get(r['khoa'], []))]} for r in ds[:TOI_DA]]}


@route('GET', '/tt/api/so-yeu-cau/tu-xa/anh', mo=True)
def anh_tu_xa(x):
    """?ma= : tệp ảnh, chỉ ảnh của việc đang trả ở đường trên."""
    DOC.kiem(x)
    ma = x.q.get('ma') or ''
    if not any(a['ma'] == ma for ds in A.cua([r['khoa'] for r in _dang_lam()[:TOI_DA]]).values() for a in ds):
        raise Loi('Không có ảnh', 404)
    return trao_doi_anh.dua(x, A.THU_MUC, ma)
