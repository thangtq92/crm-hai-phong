"""Trợ lý Văn phòng: hỏi cách dùng. Gõ câu hỏi, tìm trong Hướng dẫn, trả đúng bài và mục; không có thì gửi câu hỏi cho quản lý qua Chat nội bộ. Chạy bằng luật, không gọi AI.

GET  /tt/api/tro-ly/hoi?q=   {ds: [{bai, muc, duong, trich}], gui: {id, ten} | null}. gui: người sẽ nhận nếu bấm gửi, null khi không có ai ở trên
POST /tt/api/tro-ly/hoi {nd, khoa?, den?}   {nguoi: {id, ten}, duong: '#chat-nb?p=&tin='}. den: người mà hộp vừa cho xem, khác người đang phụ trách thì không gửi

Cách tìm: mỗi mục (h2 có id) là một đơn vị. Câu hỏi bỏ từ thừa, còn lại chấm theo từ và cụm hai từ đứng liền nhau, từ càng hiếm càng nặng, nằm ở tiêu đề nặng hơn ở thân bài.
Tiếng Việt phần lớn là từ hai tiếng nên một tiếng khớp lẻ ('thời' trong 'thời gian') chỉ được tính một phần; phần khớp dưới NGUONG thì coi như không có bài.
Không ghi câu hỏi vào nhật ký hay sổ lỗi."""
import html
import math
import os
import re
import secrets
import threading
import unicodedata
from collections import Counter
from functools import lru_cache
from types import SimpleNamespace

from . import giao_viec, huong_dan, huong_dan_quyen, tro_ly, trao_doi, trao_doi_phong, trao_doi_tin
from .nen import Loi, ghi, route

DAI = 300       # chữ một câu hỏi
TOI_DA = 3      # kết quả trả về
NGUONG = .6     # phần câu hỏi phải khớp, tính theo độ hiếm của từ. Đo 28/12: câu ngoài lề cao nhất .57, câu thật thấp nhất .65
LE = .45        # một tiếng khớp lẻ ở thân bài, không khớp cả cụm, được tính ngần này; ở tiêu đề thì nhiều hơn
GAN = .6        # hai từ gần nhau nhưng cách một từ hoặc đảo chỗ: 'đơn hoàn' với 'đơn sắp hoàn'
SAI_DAU = .55   # gõ có dấu mà dấu khác với trong bài
NANG = (3, 2, 1.6, 1)  # tên mục, tên bài, câu hỏi của bài kèm tên màn, thân mục

# Viết có dấu. Câu gõ có dấu thì so cả dấu ('mà' bỏ, 'mã' giữ), câu gõ không dấu thì bỏ theo chữ trần, trừ GIU
THUA_CUM = ('làm sao', 'làm thế nào', 'như thế nào', 'thế nào', 'như nào', 'ở đâu', 'chỗ nào', 'cách nào', 'phải làm gì', 'làm gì', 'là gì', 'tại sao', 'vì sao', 'được không', 'có thể', 'ra sao', 'bằng cách', 'cho em hỏi', 'cho hỏi', 'giúp em', 'giúp mình', 'hướng dẫn', 'bao nhiêu', 'phần mềm', 'thì sao', 'hôm nay', 'tháng này', 'bây giờ')
THUA = set('tôi mình em anh chị bạn ạ à ơi nhỉ nhé vậy thế cho để thì mà là của và với giúp hỏi muốn cần nào gì sao được có bị rồi này đó kia ở vào ra các những một khi đang đã sẽ phải nên cách làm đâu hả hay trong trên lại không chưa crm xin về từ bằng ai mấy tới đến cái'.split())
GIU = {'ma', 'can', 'lai', 'hoi', 'cach', 'tu'}
# Cách nói hay gặp -> chữ dùng trong bài
DONG_NGHIA = {
    'đăng ký': 'gửi', 'đi trễ': 'đi muộn', 'tới trễ': 'đi muộn', 'đến trễ': 'đi muộn', 'nghỉ ốm': 'nghỉ phép', 'xin nghỉ': 'đơn nghỉ phép', 'tăng ca': 'làm thêm giờ', 'chấm vân tay': 'chấm công', 'check in': 'chấm công', 'bảng lương': 'phiếu lương', 'tiền lương': 'phiếu lương',
    'quên pass': 'quên mật khẩu', 'pass': 'mật khẩu', 'password': 'mật khẩu', 'nick': 'tài khoản', 'acc': 'tài khoản', 'ảnh đại diện': 'avatar', 'bom hàng': 'hay hoàn', 'boom hàng': 'hay hoàn', 'trả hàng': 'hoàn hàng', 'bị trả về': 'hoàn hàng',
    'ship': 'giao hàng', 'vận chuyển': 'giao hàng', 'voucher': 'khuyến mại', 'mã giảm giá': 'khuyến mại', 'khuyến mãi': 'khuyến mại', 'mặc cả': 'giảm giá', 'bớt giá': 'giảm giá', 'inbox': 'tin nhắn', 'backup': 'sao lưu', 'ads': 'quảng cáo', 'qc': 'quảng cáo', 'sếp': 'quản lý',
    'phàn nàn': 'khiếu nại', 'sản phẩm lỗi': 'khiếu nại', 'không bắt máy': 'không nghe máy', 'không nhấc máy': 'không nghe máy', 'thuê bao': 'không nghe máy', 'file excel': 'excel', 'nhân sự mới': 'người mới', 'nhân viên mới': 'người mới', 'thôi việc': 'nghỉ việc', 'gỡ tin': 'thu hồi tin', 'phân quyền': 'vai trò quyền', 'tồn kho': 'hết hàng kho', 'chuông báo': 'thông báo chuông',
    'kế hoạch đăng bài': 'đăng bài', 'đơn hoàn': 'đơn sắp hoàn', 'đơn đang giao': 'đơn đang ở đâu', 'giao chậm': 'đơn đang ở đâu', 'lên đơn mới': 'lên đơn nhanh', 'tạo đơn': 'lên đơn nhanh'}

_THANH = '\u0300\u0301\u0303\u0309\u0323'
_CHU = re.compile(r'[^\W_]+')
_SO_DT = re.compile(r'\+?\d{9,}|(?<!\d)\+?\d(?:[ .()-]{0,2}\d){8,12}(?!\d)')


# ---------- Chữ ----------
def _tran(t):
    """Bỏ hết dấu."""
    return ''.join(c for c in unicodedata.normalize('NFD', t).replace('đ', 'd') if not unicodedata.combining(c))


def _dau(t):
    """Giữ dấu, dời thanh về cuối để 'hoà' và 'hòa' là một."""
    n = unicodedata.normalize('NFD', t)
    return ''.join(c for c in n if c not in _THANH) + ''.join(c for c in n if c in _THANH)


@lru_cache(20000)
def _tu(t):
    """(chữ trần, chữ có dấu). 'kí' với 'ký', 'lí' với 'lý' là một."""
    return re.sub(r'^([hklmst])y$', r'\1i', _tran(t)), re.sub(r'^([hklmst])y(?![a-z])', r'\1i', _dau(t))


def _tach(s):
    return [_tu(t) for t in _CHU.findall(unicodedata.normalize('NFC', s).lower())]


_THUA_CO, _THUA_KHONG = {_dau(t) for t in THUA}, {_tran(t) for t in THUA} - GIU
_CUM = sorted((_tach(c) for c in THUA_CUM), key=len, reverse=True)
_NGHIA = sorted(((_tach(a), [(*t, 1) for t in _tach(b)]) for a, b in DONG_NGHIA.items()), key=lambda c: -len(c[0]))


def _la(tu, cum, co_dau):
    return len(tu) == len(cum) and all(a[1] == b[1] if co_dau else a[0] == b[0] for a, b in zip(tu, cum))


def _thay(ds, bang, co_dau):
    """Thay các cụm có trong bảng, cụm dài trước. None là chỗ đứt: hai từ hai bên không còn đứng liền nhau."""
    ra, i = [], 0
    while i < len(ds):
        moi = next(((len(c), t) for c, t in bang if _la(ds[i:i + len(c)], c, co_dau)), None) if ds[i] else None
        ra += moi[1] if moi else [ds[i]]
        i += moi[0] if moi else 1
    return ra


def _cac_cau(q):
    """Câu hỏi đã bỏ từ thừa, và bản thay từ đồng nghĩa nếu có."""
    ds = _tach(q)
    co_dau = any(a != b for a, b in ds)
    kq = []
    for c in (ds, _thay(ds, _NGHIA, co_dau)):
        c = _thay(c, [(t, [None]) for t in _CUM], co_dau)
        c = [None if t is None or len(t) == 2 and (t[1] in _THUA_CO if co_dau else t[0] in _THUA_KHONG) else t for t in c]  # chữ thay từ đồng nghĩa (có thêm phần thứ ba) thì giữ
        if any(c) and c not in kq:
            kq.append(c)
    return kq, co_dau


# ---------- Chỉ mục ----------
_khoa, _nho = threading.Lock(), {'dau': None}


def _chu_cua(s):
    """HTML của một mục thành các dòng chữ."""
    s = re.sub(r'<p class="o-ten">.*?</p>|<i\b[^>]*>.*?</i>|<h3\b.*?</h3>|<thead>.*?</thead>|<figcaption>.*?</figcaption>', '\n', s, flags=re.S)
    s = re.sub(r'</b>\s*<span>|</td>\s*<td[^>]*>', ': ', s)
    s = re.sub(r'</?(?:p|li|ul|ol|tr|div|figure|aside|table|dl|dt|dd|h\d)\b[^>]*>', '\n', s)
    return [t for t in (re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', d))).strip() for d in s.split('\n')) if len(t) > 3]


def _o(s):
    """Một ô chữ để tìm: số lần của từng từ, từng cụm hai từ, từng cặp từ gần nhau, cả bản có dấu và không dấu."""
    t = _tach(s)
    kq = Counter(k for a in t for k in {a[0], a[1]})
    kq.update(k for a, b in zip(t, t[1:]) for k in {(a[0], b[0]), (a[1], b[1])})
    kq.update(k for x in (t[1:], t[2:]) for a, b in zip(t, x) for k in {_cap(a[0], b[0]), _cap(a[1], b[1])})
    return kq


def _cap(a, b):
    return ('~', *sorted((a, b)))


def _gom(ds):
    """ds: [các ô của một mục]. Trả {từ, cụm: {số thứ tự mục: độ nặng}}: ô nặng nhất, cộng nửa phần các ô còn lại."""
    kq = {}
    for i, o in enumerate(ds):
        nhat, tong = {}, {}
        for c, n in zip(o, NANG[-len(o):]):
            for k, v in c.items():
                w = n if v == 1 else n * (1 + min(v - 1, 3) * .12)
                if k in tong:
                    tong[k], nhat[k] = tong[k] + w, max(nhat[k], w)
                else:
                    tong[k] = nhat[k] = w
        for k, w in tong.items():
            kq.setdefault(k, {})[i] = (w + nhat[k]) / 2
    return kq


def _mot_bai(ma, s):
    lay = lambda mau: (lambda m: html.unescape(re.sub(r'<[^>]+>', '', m[1])).strip() if m else '')(re.search(mau, s, re.S))  # noqa: E731
    ten, hoi = lay(r'<h1>(?:<span class="so-bai">.*?</span>)?(.*?)</h1>'), lay(r'<p class="hoi">(.*?)</p>')
    man, tom = lay(r'<dt>Làm ở màn</dt><dd>(.*?)</dd>'), lay(r'<p class="tom">(.*?)</p>')
    than = re.search(r'<article>(.*?)</article>', s, re.S)
    khuc = re.split(r'<h2 id="([^"]+)">(.*?)</h2>', than[1] if than else '', flags=re.S)
    o_ten, o_hoi = _o(ten), _o(f'{hoi} . {man}')
    for i in range(1, len(khuc) - 2, 3):
        dong = ([tom] + _chu_cua(khuc[0]) if i == 1 else []) + _chu_cua(khuc[i + 2])
        muc = html.unescape(re.sub(r'<i\b[^>]*>.*?</i>|<[^>]+>', '', khuc[i + 1])).strip()  # bỏ số mục 1.2.1: số không phải chữ để tìm
        yield {'bai': ten, 'muc': muc, 'duong': f'/huong-dan/{ma}.html#{khuc[i]}', 'ma': ma, 'dong': dong, 'o': (_o(re.sub(r'^Bước \d+: ', '', muc)), o_ten, o_hoi, _o(' . '.join(dong)))}


def _chi_muc():
    """Đọc lại khi có trang đổi, thêm, bớt. Thay cả bản một lần để lượt khác đang tìm không thấy bản dở dang."""
    global _nho
    try:
        with os.scandir(huong_dan.NOI or os.devnull) as f:
            dau = sorted((e.name, e.stat().st_mtime_ns, e.stat().st_size) for e in f if e.name.endswith('.html') and e.name != 'index.html')
    except OSError:
        dau = []
    if (nho := _nho)['dau'] == dau:
        return nho
    with _khoa:
        if _nho['dau'] != dau:
            muc = []
            for ten, _, _ in dau:
                f = huong_dan.lay(ten)
                muc += _mot_bai(ten[:-5], f[0].data.decode('utf-8')) if f else []
            n, co = len(muc) + 1, _gom([m.pop('o') for m in muc])
            _nho = {'dau': dau, 'muc': muc, 'hiem': {k: math.log(n / (len(c) + .5)) + .3 for k, c in co.items() if k[0] != '~'}, 'co': co, 'la': math.log(n / .5) + .3}
        return _nho


# ---------- Chấm ----------
def _cham(co, K, cau, co_dau):
    """{số thứ tự mục: (điểm, phần câu hỏi có trong mục)}. co: kết quả của _gom."""
    hiem, la, so_tu = K['hiem'], K['la'], sum(1 for t in cau if t)
    khoa = lambda t: (t[0], t[1] if co_dau else t[0])  # noqa: E731
    diem, phan = Counter(), {}

    def cong(tran, dau, w, ai, tinh):
        """Khớp cả dấu được trọn, chỉ khớp chữ trần được một phần."""
        dung, sai = co.get(dau, {}), .4 if so_tu == 1 else .65
        for i, d in (co.get(tran, {}) | dung).items():
            d, he = (d, 1) if i in dung else (d * SAI_DAU, sai)
            diem[i] += d * w
            p = phan.setdefault(i, [0.0] * len(cau))
            for j in ai:
                p[j] = max(p[j], min(1, tinh(d)) * he)

    for i, t in enumerate(cau):
        if t:
            rieng = not (i and cau[i - 1]) and not (i + 1 < len(cau) and cau[i + 1])  # đứng một mình thì là một từ trọn nghĩa
            cong(*khoa(t), hiem.get(t[0], 0), (i,), lambda d: d / 2.2 if so_tu == 1 else LE * (.65 + .35 * d) * (1.5 if rieng else 1))  # noqa: B023
    for i, (t, s) in enumerate(zip(cau, cau[1:])):
        if t and s:
            a, b = khoa(t), khoa(s)
            w = hiem.get((a[0], b[0]), max(hiem.get(a[0], 0), hiem.get(b[0], 0)))
            cong((a[0], b[0]), (a[1], b[1]), w, (i, i + 1), lambda d: d)
            cong(_cap(a[0], b[0]), _cap(a[1], b[1]), w * GAN, (i, i + 1), lambda d: d * LE)
    nang = [hiem.get(t[0], la * 1.3) if t else 0 for t in cau]
    return {i: (diem[i], sum(x * w for x, w in zip(p, nang)) / sum(nang)) for i, p in phan.items()}


@lru_cache(5000)
def _khoa_dong(d):
    return frozenset(_o(d))


def _trich(dong, K, cau, co_dau):
    """Dòng sát câu hỏi nhất trong mục, kèm dòng sau nếu ngắn."""
    if not dong:
        return ''
    n = 1 if co_dau else 0
    khoa = [(t[n], K['hiem'].get(t[0], 0)) for t in cau if t] + [((a[n], b[n]), 2 * K['hiem'].get((a[0], b[0]), 0)) for a, b in zip(cau, cau[1:]) if a and b]
    i = max(range(len(dong)), key=lambda j: sum(w for k, w in khoa if k in _khoa_dong(dong[j])))
    s = dong[i] if len(dong[i]) > 70 or i + 1 == len(dong) else f"{dong[i].rstrip('.:')}. {dong[i + 1]}"
    return s if len(s) <= 220 else s[:220].rsplit(' ', 1)[0].rstrip(' ,.;:') + '…'


def tim(q, u):
    """Tối đa TOI_DA mục, sát nhất đứng đầu, chỉ trong các bài người hỏi (u) đọc được. Không mục nào đủ sát thì trả rỗng."""
    cac, co_dau = _cac_cau(q)
    K, tot, xem = _chi_muc(), {}, huong_dan_quyen.thay(u)
    for cau in cac:
        for i, (d, p) in _cham(K['co'], K, cau, co_dau).items() if K['muc'] else ():
            if K['muc'][i]['ma'] in xem and p >= NGUONG and d * p > tot.get(i, (0,))[0]:
                tot[i] = d * p, cau
    ra, dem = [], Counter()
    for i, (d, cau) in sorted(tot.items(), key=lambda x: -x[1][0]):
        m = K['muc'][i]
        if len(ra) == TOI_DA or d < .4 * max(x[0] for x in tot.values()):
            break
        if dem[m['ma']] < 2:  # một bài không chiếm hết chỗ
            dem[m['ma']] += 1
            ra.append({'bai': m['bai'], 'muc': m['muc'], 'duong': m['duong'], 'trich': _trich(m['dong'], K, cau, co_dau)})
    return ra


# ---------- Gửi quản lý ----------
def nguoi_tren(u):
    """{id, ten}: quản lý trực tiếp theo hồ sơ nhân viên, chưa có thì Giám đốc, rồi Chủ hệ thống. Chủ hệ thống không có ai ở trên."""
    if u['vai_he_thong'] == 'chu':
        return None
    ai = giao_viec._nguoi_duyet({'ai': u['id'], 'giao': u['id']})
    return {'id': min(ai), 'ten': trao_doi.ten_nguoi([min(ai)])[min(ai)]} if ai else None


def che_so(s):
    """Che dãy từ 9 chữ số, kể cả viết cách, chấm, gạch: số điện thoại khách không đi theo câu hỏi."""
    return _SO_DT.sub('[đã che số]', s)


def _cau(v):
    if not isinstance(v, str):
        raise Loi('Câu hỏi chưa đúng')
    s = re.sub(r'[\s\x00-\x1f\x7f]+', ' ', trao_doi.NHAC.sub(' ', v)).strip()  # bỏ mã nhắc tên của chat
    if len(s) > DAI:
        raise Loi(f'Câu hỏi dài quá {DAI} chữ, viết ngắn lại')
    if len(s) < 2:
        raise Loi('Gõ câu cần hỏi')
    return s


@route('GET', '/tt/api/tro-ly/hoi')
def hoi(x):
    tro_ly.can_bat(x)
    return {'ds': tim(_cau(x.q.get('q', '')), x.user), 'gui': nguoi_tren(x.user)}


@route('POST', '/tt/api/tro-ly/hoi')
def gui(x):
    """Gửi như chính người hỏi tự nhắn riêng: đi qua trao_doi_tin.gui nên đủ mức gửi tối đa, đánh thức, chuông, chặn gửi trùng."""
    tro_ly.can_bat(x)
    b, nd = x.body, che_so(_cau(x.body.get('nd')))
    ai = nguoi_tren(x.user)
    if not ai:
        raise Loi('Chưa có ai phụ trách bạn trên CRM để gửi câu hỏi')
    if b.get('den') is not None and b['den'] != ai['id']:
        raise Loi(f"Người phụ trách bạn nay là {ai['ten']}. Bấm Tìm lại rồi gửi", 409)
    khoa = trao_doi_tin.khoa_gui(b['khoa']) if b.get('khoa') else secrets.token_hex(12)
    with ghi() as d:
        p = trao_doi_phong.phong_rieng(d, x.user['id'], ai['id'])
    tin = trao_doi_tin.gui(SimpleNamespace(user=x.user, db=x.db, host=x.host, body={'p': p, 'nd': 'Hỏi cách dùng CRM: ' + nd, 'khoa': khoa}))['tin']
    return {'nguoi': ai, 'duong': f"#chat-nb?p={p}&tin={tin['id']}"}
