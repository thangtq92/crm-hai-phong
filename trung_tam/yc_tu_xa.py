"""Khóa chỉ đọc cho phiên Claude trên cloud: lấy các yêu cầu người giao việc ĐÃ DUYỆT ở Sổ yêu cầu, kèm ảnh của chính các việc đó. Chủ dự án đồng ý 29/12/2026.
Việc chờ duyệt, lưu tạm, loại trừ, đã xóa, đã xong thì không trả. Khóa không đổi được gì: đọc xong việc vẫn ở nguyên ngăn, sổ ghi là xong thì mới sang Đã xong."""
import json
import re
import unicodedata

from . import nen, phieu_lenh as P, trao_doi_anh, yc_anh as A, yc_duyet as Y, yc_phieu, yc_quyet as Q
from .nen import Loi, bay_gio, route, rows
from .xem_tu_xa import Khoa

TOI_DA = 100
DOC = Khoa('yc_tu_xa', 'hpy_', 'Khóa đọc yêu cầu', 60)
DOC.loi_doc('/tt/api/so-yeu-cau/tu-xa', '/tt/api/so-yeu-cau/tu-xa/anh')

_NHAN = r'mật\s{0,3}khẩu|mat\s{0,3}khau|password|passwd|api[\s_-]?key'
_TAT = r'pass|pwd|mk|pw'
_TA = r'(?:mới|cũ|đăng|nhập|tạm|thời|chung|hiện|tại|mặc|định|quản|trị|của|tôi|admin|wifi|email|gmail|facebook|login|moi|cu|dang|nhap|là|la)(?!\w)'  # chữ hay đứng giữa nhãn và mật khẩu
_DAU, _NOI = r'(?i)(?<![^\W_])', r"""["']?\s{0,9}(?:(?:là\s{0,3})?[:=：]|là(?!\w))\s{0,9}["']?"""  # nhãn có thể đứng sau dấu gạch dưới: DB_PASSWORD, access_token
_MK = (re.compile(rf'{_DAU}(?:{_NHAN}|token){_NOI}([^\s"\']\S*)'),
       # nhãn viết tắt, hoặc có vài chữ chen giữa (mật khẩu đăng nhập: ...): chỉ che khi phần sau có chữ số, kẻo che nhầm câu thường
       re.compile(rf'{_DAU}(?:(?:{_NHAN}|token|secret|kh[óo][aá](?!\s+học))(?:[ \t]{{1,3}}[^\W\d_]{{1,20}}){{0,4}}?|{_TAT}){_NOI}((?=\S{{0,99}}\d)[^\s"\']\S{{3,}})'),
       # nhãn viết tắt hoặc kèm chữ tả mật khẩu (mật khẩu mới: ...), có dấu hai chấm: che cả khi không có chữ số
       re.compile(rf'{_DAU}(?:{_NHAN}|{_TAT})(?:[ \t]{{1,3}}{_TA}){{0,4}}["\']?\s{{0,9}}[:=：]\s{{0,9}}["\']?([^\s"\']\S{{3,}})'),
       # không có dấu nối: phải vừa có chữ vừa có số
       re.compile(rf'{_DAU}(?:{_NHAN}|{_TAT}|bearer)\s{{1,9}}((?=\S{{0,99}}\d)(?=\S{{0,99}}[A-Za-z])\S{{6,}})'))
_CHE = ((re.compile(r'(://[^\s:/@]{1,99}:)[^\s@/]{1,99}@'), r'\1[đã che]@'), (re.compile(r'(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63})+'), '[email]'),
        (re.compile(r'-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----[^-]*(?:-----END [A-Z ]{0,30}-----)?'), '[khóa]'), (re.compile(r'\b\d{8,10}:[\w-]{30,}'), '[khóa]'),
        (re.compile(r'(?<![\w.])\(?(?:\+?84|0084|0)(?:[ .()-]{0,2}\d){9}(?!\d)'), '[số điện thoại]'),
        (re.compile(r'\b(?=[\w-]{0,200}\d)(?:(?:sk|hp[a-z]|cshk|gh[opsur]|github_pat|glpat|GOCSPX|xox[a-z])[-_]|EAA|AIza|AKIA)[\w-]{16,}'), '[khóa]'),
        (re.compile(r'\b(?=.{0,28}[A-Za-z])(?:[A-Za-z0-9]{4} ){5}[A-Za-z0-9]{4}\b', re.A), '[khóa]'))
CHE_MK = '[đã che]'


def _deu(chu):
    """Chữ về một dạng: bỏ ký tự ẩn, mọi kiểu dấu cách, gạch nối thành kiểu thường, để không lọt phép tìm."""
    chu = P.bo_an(unicodedata.normalize('NFC', chu or ''))
    return ''.join({'Zs': ' ', 'Pd': '-', 'Nd': str(unicodedata.decimal(c, c))}.get(unicodedata.category(c), c) for c in chu)


def _bi_mat(chu):
    """Các mật khẩu, khóa đứng ngay sau nhãn của nó. Chữ trơn không có số hay ký tự lạ thì bỏ qua, kẻo che lan ra chữ thường ở chỗ khác."""
    ds = {t.rstrip('.,;:!?)"\'') for mau in _MK for t in mau.findall(_deu(chu))}
    return {t for t in ds if len(t) >= 4 and CHE_MK not in t and not t.isalpha() and not (t.isdigit() and len(t) < 6)}


def che(chu, them=()):
    """Che email, số điện thoại, mật khẩu, khóa lỡ nằm trong câu yêu cầu trước khi gửi ra ngoài. Giữ nguyên các chữ và số khác vì đó là nội dung việc.
    them: mật khẩu đã thấy ở phần khác của cùng việc, che cả khi ở đây không có nhãn đi kèm."""
    chu = _deu(chu)
    for mau in _MK:
        chu = mau.sub(lambda m: m[0] if m[1].startswith(CHE_MK[:3]) else m[0][:m.start(1) - m.start()] + CHE_MK, chu)
    for t in sorted(them, key=len, reverse=True):
        chu = chu.replace(t, CHE_MK)
    for mau, thay in _CHE:
        chu = mau.sub(thay, chu)
    return chu


def _gop(v):
    return '\n'.join(v) if isinstance(v, list) else v or ''


def lo_ra(r, p):
    """Mật khẩu thấy ở bất kỳ phần nào của một việc: tiêu đề, nội dung, câu chủ dự án trả lời, từng mục phiếu."""
    return set().union(*(_bi_mat(t) for t in (r['tieu'], r['hoi'], r.get('tra'), *map(_gop, (p or {}).values()))))


def che_phieu(r, p, chot):
    """Che TRƯỚC khi tách: nhãn và mật khẩu nằm hai dòng thì tách rồi mới che là lọt. Phiếu đã chốt thì nhãn và mật khẩu có thể ở hai mục khác nhau, nên tìm trong cả việc rồi che ở mọi mục."""
    lo = lo_ra(r, p)
    if not chot:
        return P.tach(che(r['hoi'], lo), che(r['tieu'], lo))
    return {k: che(_gop(v), lo).split('\n') if v and isinstance(v, list) else che(v, lo) if v else v for k, v in p.items()}


def _sach(r, p, chot):
    """Bốn phần chữ của một việc, đã che cùng một lượt."""
    lo = lo_ra(r, p)
    return {'tieu': che(r['tieu'], lo), 'hoi': che(r['hoi'], lo), 'tra_loi': che(r.get('tra'), lo), 'phieu': che_phieu(r, p, chot)}


def _dang_lam():
    """Mọi mục đã duyệt mà sổ chưa ghi xong, việc gấp trước, cùng mức thì duyệt trước đứng trước. Bỏ việc quyết cho câu hỏi cũ, đội đã hỏi sang câu khác."""
    hoi = Q.cho()
    return [r for r in rows(nen.db().execute("SELECT m.id,m.khoa,m.hoi,m.tt,m.uu,m.doi,m.gui,m.tieu,m.loai,m.nguoi,m.nguon,m.tra,m.tra_dau,t.vai_he_thong vai FROM yc_muc m LEFT JOIN tai_khoan t ON t.id=m.nguoi WHERE m.tt IN('hang','gui') AND m.id NOT IN(SELECT value FROM json_each(?)) ORDER BY m.uu,m.doi,m.id",
                                 (json.dumps(sorted(Y._da_xong())),))) if not r['tra_dau'] or r['khoa'] not in hoi or Q.khop(r, hoi)]


def _quyet():
    """Chủ dự án đã quyết gì ở các dòng Chờ bạn của sổ, kể cả câu không làm: [{so: mã dòng sổ, ma, kq: tra_loi|duyet|khong_lam, tra_loi, luc}]."""
    cho = Q.cho()
    ds = rows(nen.db().execute("SELECT id,khoa,tieu,hoi,tt,tra,tra_dau,doi FROM yc_muc WHERE nguon='so' AND tt IN('hang','gui','loai') AND khoa IN(SELECT value FROM json_each(?)) ORDER BY doi DESC LIMIT ?", (json.dumps(list(cho)), TOI_DA)))
    ds = [r for r in ds if Q.khop(r, cho)]
    phieu = yc_phieu.cua(ds)
    return [{'so': r['khoa'][3:], 'ma': Y.ma(r['id']), 'kq': 'khong_lam' if r['tt'] == 'loai' else 'tra_loi' if r['tra'] else 'duyet', 'tra_loi': che(r['tra'], lo_ra(r, phieu[r['id']][0])), 'luc': r['doi']} for r in ds]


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
    return {'luc': bay_gio(), 'tong': len(ds), 'tu_giao_cho': kd_tu_giao.chua_cho_len(), 'chuyen': [c | {'viec': che(c['viec'])} for c in dp['chuyen']], 'thu_tu': dp['thu_tu'], 'quyet': _quyet(), 'ds': [{'ma': Y.ma(r['id']), 'giao_cho': dp['yc'].get(r['id'], ''), 'tt': r['tt'], 'muc': Y.UU[r['uu']], 'loai': Y.LOAI.get(r['loai'], ''), 'nguoi_gui': Y.tu_ai(r), **_sach(r, *phieu[r['id']]), 'phieu_chot': phieu[r['id']][1], 'duyet_luc': r['doi'], 'gui': r['gui'], 'so': r['khoa'][3:] if r['nguon'] == 'so' else '', 'tu_giao': r['khoa'].startswith(kd_tu_giao.DAU + '#'),
            'anh': [{'ten': f"{Y.ma(r['id'])}-{i + 1}.jpg", 'ma': a['ma']} for i, a in enumerate(anh.get(r['khoa'], []))]} for r in ds[:TOI_DA]]}


@route('GET', '/tt/api/so-yeu-cau/tu-xa/anh', mo=True)
def anh_tu_xa(x):
    """?ma= : tệp ảnh, chỉ ảnh của việc đang trả ở đường trên."""
    DOC.kiem(x)
    ma = x.q.get('ma') or ''
    if not any(a['ma'] == ma for ds in A.cua([r['khoa'] for r in _dang_lam()[:TOI_DA]]).values() for a in ds):
        raise Loi('Không có ảnh', 404)
    return trao_doi_anh.dua(x, A.THU_MUC, ma)
