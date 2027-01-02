"""Khóa chỉ đọc cho phiên Claude trên cloud: lấy các yêu cầu người giao việc ĐÃ DUYỆT ở Sổ yêu cầu, kèm ảnh của chính các việc đó. Chủ dự án đồng ý 29/12/2026.
Việc chờ duyệt, lưu tạm, loại trừ, đã xóa, đã xong thì không trả. Khóa không đổi được gì: đọc xong việc vẫn ở nguyên ngăn, sổ ghi là xong thì mới sang Đã xong."""
import itertools
import json
import re
import unicodedata

from . import khoa_noi_dung, nen, phieu_lenh as P, trao_doi_anh, yc_anh as A, yc_duyet as Y, yc_phieu, yc_quyet as Q, yc_tl_ghi
from .nen import Loi, bay_gio, route, rows
from .xem_tu_xa import Khoa

TOI_DA = 100
DOC = Khoa('yc_tu_xa', 'hpy_', 'Khóa đọc yêu cầu', 60)
DOC.loi_doc('/tt/api/so-yeu-cau/tu-xa', '/tt/api/so-yeu-cau/tu-xa/anh')

_NHAN = r'mật\s{0,3}khẩu|mat\s{0,3}khau|password|passwd|api[\s_-]?key'
_TAT = r'pass|pwd|mk|pw'
_TA = r'(?:mới|cũ|đăng|nhập|tạm|thời|chung|hiện|tại|mặc|định|quản|trị|của|tôi|admin|wifi|email|gmail|facebook|login|moi|cu|dang|nhap|là|la)(?!\w)'  # chữ hay đứng giữa nhãn và mật khẩu
_DAU, _NOI = r'(?i)(?<![^\W_])', r"""["']?\s{0,9}(?:(?:là\s{0,3})?[:=：]|là(?!\w))\s{0,9}["']?"""  # nhãn có thể đứng sau dấu gạch dưới: DB_PASSWORD, access_token
_GIUA = r'(?:[ \t]{1,3}[^\W\d_]{1,20})'
_LAI = r'(?-i:(?=\S{0,99}[a-zà-ỹ][A-Z]))'  # chữ hoa nằm giữa từ, kiểu HoaSenTrang
# Mỗi mẫu dừng ngay trước mật khẩu. Số đi kèm: 0 là che luôn, 1 là xem có phải câu thường không, 2 là chỉ che khi trông như tên riêng
_MK = ((re.compile(rf'{_DAU}(?:{_NHAN}|token){_NOI}(?=[^\s"\'])'), 1),
       # nhãn viết tắt, hoặc có vài chữ chen giữa (mật khẩu máy chủ: ...): phần sau có chữ số thì che
       (re.compile(rf'{_DAU}(?:(?:{_NHAN}|token|secret|kh[óo][aá](?!\s+học)){_GIUA}{{0,4}}?|{_TAT}){_NOI}(?=\S{{0,99}}\d)(?=[^\s"\']\S{{3,}})'), 0),
       (re.compile(rf'{_DAU}(?:{_NHAN}){_GIUA}{{0,4}}?{_NOI}{_LAI}(?=[^\s"\'])'), 0),
       (re.compile(rf'{_DAU}(?:{_NHAN}){_GIUA}{{1,4}}?{_NOI}(?=[^\s"\'])'), 2),
       # nhãn viết tắt hoặc kèm chữ tả mật khẩu (mật khẩu mới: ..., mật khẩu quản trị là ...)
       (re.compile(rf'{_DAU}(?:{_NHAN})(?:[ \t]{{1,3}}{_TA}){{0,4}}{_NOI}(?=[^\s"\'])'), 1),
       (re.compile(rf'{_DAU}(?:{_TAT})(?:[ \t]{{1,3}}{_TA}){{0,4}}{_NOI}(?=[^\s"\']\S{{3,}})'), 1),
       # không có dấu nối: phải vừa có chữ vừa có số, hoặc có chữ hoa nằm giữa
       (re.compile(rf'{_DAU}(?:{_NHAN}|{_TAT}|bearer)\s{{1,9}}(?=\S{{0,99}}\d)(?=\S{{0,99}}[A-Za-z])(?=\S{{6,}})'), 0),
       (re.compile(rf'{_DAU}(?:{_NHAN})\s{{1,9}}{_LAI}(?=\S{{6,}})'), 0))
# chữ mở đầu một lời yêu cầu, không phải mật khẩu. Chữ không dấu chỉ kể từ hay gặp
_MO_CAU = frozenset('phải cần nên tối ít không bắt dài gồm có được đủ quá chưa đã bị để cho khi gì một điều cái thứ như vì do của nhân người ai bao sai trong sau nếu mà thì và hoặc hay với từ tới theo chuỗi loại dạng kiểu'.split())
_KHONG_DAU = frozenset('anh cao chia chung con ghi hai in khung may nay nhanh nhau ra sang so tay thay to tra xem xin xong'.split())
_VIEC = re.compile(r'(?i)(?<!\w)(?:đổi|quên|sửa|đặt|đặt lại|khôi phục|lấy lại|nhập|nhập lại|hiện|ẩn|màn|ô|nút|trang|phần|mục|lỗi|chức năng|tính năng)\s{1,3}$')  # nhãn là tên chức năng: Đổi mật khẩu: nút to hơn
_SO_DO = re.compile(r'\d{1,2}(?:-\d{1,2})?[ \t]{1,3}(?:ký|kí|chữ|số|ngày|giờ|phút|giây|lần|tháng|từ)(?!\w)', re.I)  # mật khẩu: 8 ký tự
_LANH = re.compile(r'(?i)yc-\d+|\d{1,2}/\d{1,2}(?:/\d{2,4})?|iphone|ipad|ios|macos|javascript|facebook|tiktok|youtube')
_TU = re.compile(r'[ \t]{1,3}(\S{1,99})')


def _la(t):
    """Từ trông như một mảnh mật khẩu: có số, ký tự lạ ở giữa hay chữ hoa."""
    t = t.rstrip('.,;:!?)"\'')
    return bool(t) and (not t.isalpha() or not t.islower())


def _cau_thuong(chu, nhan, i, t, sau):
    """Chữ t ngay sau nhãn là lời yêu cầu chứ không phải mật khẩu. nhan, i: chỗ bắt đầu nhãn, chỗ bắt đầu t. sau: từ kế tiếp cùng dòng. Không chắc thì trả False để che."""
    g = t.rstrip('.,;:!?)"\'')
    if not g.isalpha() or chu[i - 1] in '"\'':
        return False
    if g.islower() and g in _MO_CAU:
        return True
    return bool(sau and _VIEC.search(chu, max(0, nhan - 16), nhan) and not _la(sau) and (not g.isascii() or g.lower() in _KHONG_DAU) and (g.islower() or g.istitle()))


def _manh(chu, i):
    """Chỗ hết của mảnh mật khẩu lẫn trong năm từ đầu của câu sau nhãn (mật khẩu: cho anh 1234): từ 4 chữ số, chữ lẫn số, hoặc chữ hoa nằm giữa. Không có thì None."""
    for m in itertools.islice(re.compile(r'[^\s,;!?]{1,99}').finditer(chu, i, re.compile(r'[^\n,;!?]{0,200}').match(chu, i).end()), 5):
        g = m[0].strip('.:()"\'')
        if not _LANH.fullmatch(g) and (re.search(r'\d{4}', g) or re.search(r'\d', g) and re.search(r'[^\W\d_]', g) or re.search(r'[a-zà-ỹ][A-Z]', g)):
            return m.end()
        if m[0][-1] == '.':
            break
    return None


def _het(chu, i, t):
    """Chỗ hết của mật khẩu bắt đầu ở i. Mật khẩu nhiều từ (Hoa Sen Trang) thì lấy tiếp các từ sau, tối đa năm từ, dừng ở dấu câu và từ thường gặp."""
    if chu[i - 1] in '"\'' and 0 < (k := chu.find(chu[i - 1], i, i + 99)) and '\n' not in chu[i:k]:
        return k
    het, tron = i + len(t), t.isalpha() and t.islower()
    for _ in range(4):
        m = _TU.match(chu, het)
        if not m or chu[het - 1] in '.,;:!?)"\'' or m[1].lower().rstrip('.,;:!?)"\'') in _MO_CAU | _KHONG_DAU or not (tron and m[1].rstrip('.,;:!?)"\'').isalpha() or _la(m[1])) or not m[1][0].isalnum():
            break
        het = m.end()
    return het


def _cho(chu):
    """[(đầu, hết)] các đoạn là mật khẩu, khóa đứng ngay sau nhãn của nó, không đè nhau."""
    ds = set()
    for mau, kieu in _MK:
        for m in mau.finditer(chu):
            i = m.end()
            t = re.compile(r'\S*').match(chu, i)[0]
            sau = _TU.match(chu, i + len(t)) if t[-1:] not in '.,;:!?' else None
            if t.startswith(CHE_MK[:3]):
                continue
            if (chu[i - 1] not in '"\'' and _SO_DO.match(chu, i)) or kieu == 1 and _cau_thuong(chu, m.start(), i, t, sau and sau[1]):
                if k := _manh(chu, i):
                    ds.add((i, k))
                continue
            if kieu == 2 and not (t[0].isupper() and t.rstrip('.,;:!?)').lower() not in _MO_CAU and (re.search(r'(?i)là\s{0,9}$', chu[i - 12:i]) or not sau or _la(sau[1]))):
                continue
            ds.add((i, _het(chu, i, t)))
    ra = []
    for a, b in sorted(ds):
        if ra and a < ra[-1][1]:
            ra[-1] = (ra[-1][0], max(b, ra[-1][1]))
        else:
            ra.append((a, b))
    return ra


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
    """Các mật khẩu, khóa đứng ngay sau nhãn của nó, để che cả chỗ nhắc lại không có nhãn. Một chữ trơn, không số, không ký tự lạ, không chữ hoa ở giữa thì bỏ qua, kẻo che lan ra chữ thường ở chỗ khác."""
    chu, ds = _deu(chu), set()
    for a, b in _cho(chu):
        ds |= {chu[a:b], *(t for t in chu[a:b].split() if _la(t))}
    ds = {t.rstrip('.,;:!?)"\'') for t in ds}
    return {t for t in ds if len(t) >= 4 and CHE_MK not in t and not (t.isalpha() and t[1:].islower()) and not (t.isalpha() and t.isupper()) and not (t.isdigit() and len(t) < 6)}


def che(chu, them=()):
    """Che email, số điện thoại, mật khẩu, khóa lỡ nằm trong câu yêu cầu trước khi gửi ra ngoài. Giữ nguyên các chữ và số khác vì đó là nội dung việc.
    them: mật khẩu đã thấy ở phần khác của cùng việc, che cả khi ở đây không có nhãn đi kèm."""
    chu = _deu(chu)
    for a, b in reversed(_cho(chu)):
        chu = chu[:a] + CHE_MK + chu[b:]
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
    """Mọi mục đã duyệt mà sổ chưa ghi xong, việc gấp trước, cùng mức thì duyệt trước đứng trước. Bỏ việc quyết cho câu hỏi cũ, đội đã hỏi sang câu khác, và việc nhân sự AI làm ở dự án."""
    hoi = Q.cho()
    return [r for r in rows(nen.db().execute("SELECT m.id,m.khoa,m.hoi,m.tt,m.uu,m.doi,m.gui,m.tieu,m.loai,m.nguoi,m.nguon,m.tra,m.tra_dau,m.phien,m.ve,t.vai_he_thong vai FROM yc_muc m LEFT JOIN tai_khoan t ON t.id=m.nguoi WHERE m.tt IN('hang','gui') AND m.id NOT IN(SELECT value FROM json_each(?)) ORDER BY m.uu,m.doi,m.id",
                                 (json.dumps(sorted(Y._da_xong() | yc_tl_ghi.ids())),))) if not r['tra_dau'] or r['khoa'] not in hoi or Q.khop(r, hoi)]


def _quyet():
    """Chủ dự án đã quyết gì ở các dòng Chờ bạn của sổ, kể cả câu không làm: [{so: mã dòng sổ, ma, kq: tra_loi|duyet|khong_lam, tra_loi, luc}]."""
    cho = Q.cho()
    ds = rows(nen.db().execute("SELECT id,khoa,tieu,hoi,tt,tra,tra_dau,doi FROM yc_muc WHERE nguon='so' AND tt IN('hang','gui','loai') AND khoa IN(SELECT value FROM json_each(?)) ORDER BY doi DESC LIMIT ?", (json.dumps(list(cho)), TOI_DA)))
    ds = [r for r in ds if Q.khop(r, cho)]
    phieu = yc_phieu.cua(ds)
    return [{'so': r['khoa'][3:], 'ma': Y.ma(r['id']), 'kq': 'khong_lam' if r['tt'] == 'loai' else 'tra_loi' if r['tra'] else 'duyet', 'tra_loi': che(r['tra'], lo_ra(r, phieu[r['id']][0])), 'luc': r['doi']} for r in ds]


def _tra_ve(khai):
    """-> (các việc trả về, tổng số, phần Điều phối). Việc giao cho chính phiên đang gọi đứng trước, rồi tới việc đã chỉ đích danh ai làm: hai loại này không bao giờ bị cắt."""
    from . import pl_dieu_phoi, yc_nhan  # các tệp đó đọc lại khóa ở đây
    ds, dp, cua = _dang_lam(), pl_dieu_phoi.cho_coder(), yc_nhan.link(khai)
    ds.sort(key=lambda r: (not cua or cua not in (r['phien'], yc_nhan.phien_cu(r)), r['id'] not in dp['yc']))
    return ds[:TOI_DA], len(ds), dp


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
    from . import kd_tu_giao, yc_nhan  # các tệp đó đọc lại khóa ở đây
    DOC.kiem(x)
    khai = khoa_noi_dung.khai(x.tieu_de)
    ds, tong, dp = _tra_ve(khai)
    anh, phieu = A.cua([r['khoa'] for r in ds]), yc_phieu.cua(ds)
    kq = {'luc': bay_gio(), 'tong': tong, 'tu_giao_cho': kd_tu_giao.chua_cho_len(), 'chuyen': [c | {'viec': che(c['viec'])} for c in dp['chuyen']], 'thu_tu': dp['thu_tu'], 'quyet': _quyet(), 'ds': [{'ma': Y.ma(r['id']), 'giao_cho': dp['yc'].get(r['id'], ''), 'tt': r['tt'], 'muc': Y.UU[r['uu']], 'loai': Y.LOAI.get(r['loai'], ''), 'nguoi_gui': Y.tu_ai(r), **_sach(r, *phieu[r['id']]), 'phieu_chot': phieu[r['id']][1], 'duyet_luc': r['doi'], 'gui': r['gui'], 'so': r['khoa'][3:] if r['nguon'] == 'so' else '', 'tu_giao': r['khoa'].startswith(kd_tu_giao.DAU + '#'),
            'anh': [{'ten': f"{Y.ma(r['id'])}-{i + 1}.jpg", 'ma': a['ma']} for i, a in enumerate(anh.get(r['khoa'], []))]} for r in ds]}
    yc_nhan.da_doc(khai, [r['id'] for r in ds])  # dựng xong câu trả lời mới tính là đã đọc
    return kq


@route('GET', '/tt/api/so-yeu-cau/tu-xa/anh', mo=True)
def anh_tu_xa(x):
    """?ma= : tệp ảnh, chỉ ảnh của việc đang trả ở đường trên."""
    DOC.kiem(x)
    ma = x.q.get('ma') or ''
    if not any(a['ma'] == ma for ds in A.cua([r['khoa'] for r in _tra_ve(khoa_noi_dung.khai(x.tieu_de))[0]]).values() for a in ds):
        raise Loi('Không có ảnh', 404)
    return trao_doi_anh.dua(x, A.THU_MUC, ma)
