"""Chữ của bài thành HTML cho website, và chấm bài theo ba nhóm: tìm kiếm (seo), AI tìm kiếm (ai), dễ đọc (doc). Chỉ tính trên chữ, không đụng CSDL hay mạng.

Mọi ký tự HTML người viết gõ vào đều thành chữ thường. Chỉ tự sinh h2 h3 p ul ol li strong em a blockquote table figure img. Ảnh viết là ![chữ thay thế](anh:<mã>), chỉ ảnh đã thêm vào bài (dv_web_anh.py) mới thành img. Ngoặc vuông cũng mã hóa, để mã ngắn của WordPress (kiểu [ten]) không bao giờ chạy."""
import html
import re

from .core import bo_dau_cau

CHO_TRONG = re.compile(r'\[\s*(?:cần xác nhận|cần bổ sung|chưa rõ|điền|todo|tbd|xxx)\b[^\]\n]{0,80}\]|lorem ipsum', re.I)
_LINK = re.compile(r'!?\[([^\[\]\n]{1,300})\]\((https://[^\s\x00-\x1f\x7f()<>"\'\\`]{1,1000}(?:\([^\s\x00-\x1f\x7f()<>"\'\\`]{0,200}\)[^\s\x00-\x1f\x7f()<>"\'\\`]{0,300})?)\)|(https://[^\s\x00-\x1f\x7f()<>"\'\\`\[\]|]{1,1000})', re.I)
ANH = re.compile(r'!\[([^\[\]\n]{0,300})\]\(anh:([0-9a-f]{24})\)')
ANH_NGOAI = re.compile(r'!\[[^\[\]\n]{1,300}\]\(https://', re.I)  # ảnh dán bằng link: chỉ thành link, không tải về
_DAM = re.compile(r'\*\*(?=\S)([^*\n]{1,500})(?<=\S)\*\*')
_NGHIENG = re.compile(r'(?<![\w*])\*(?=[^\s*])([^*\n]{1,500})(?<=\S)\*(?![\w*])')
_MUC = re.compile(r'(#{1,6})[ \t]+(.+)')
_CHAM = re.compile(r'[-*•+][ \t]+(.+)')
_SO = re.compile(r'\d{1,3}[.)][ \t]+(.+)')
_KE = re.compile(r'\|?[ \t]*:?-{2,}:?[ \t]*(?:\|[ \t]*:?-{2,}:?[ \t]*)*\|?')
DAI_DOAN, DAI_CAU, CACH_MUC = 120, 30, 350  # số chữ: đoạn dài nhất, câu dài nhất, khoảng cách giữa hai tiêu đề phụ


def sach(s):
    """Bỏ ký tự điều khiển. dong() dùng \x01 \x02 làm dấu giữ chỗ, nên chữ từ ngoài vào không bao giờ được mang theo chúng."""
    return re.sub(r'[\x00-\x1f\x7f]', ' ', s or '').strip()


def thoat(s, quote=True):
    return html.escape(s, quote=quote).replace('[', '&#91;').replace(']', '&#93;')


def ma_anh(nd):
    """Mã các ảnh nằm trong chữ, theo thứ tự."""
    return list(dict.fromkeys(m[2] for m in ANH.finditer(nd or '')))


def rut_anh(nd, ma=None):
    """Chữ của bài sau khi lấy ảnh này ra, không nói ảnh nào thì lấy hết. Dòng chỉ có ảnh thì bỏ cả dòng."""
    ra = []
    for d in (nd or '').split('\n'):
        m = ANH.sub(lambda k: '' if ma in (None, k[2]) else k[0], d)
        if m == d or m.strip():
            ra.append(m)
    return '\n'.join(ra)


def chen_anh(nd, sau, ma):
    """Đặt ảnh vào chữ. sau: 0 là sau đoạn mở đầu, n là ngay dưới tiêu đề phụ thứ n; quá số tiêu đề thì cuối bài."""
    ds = (nd or '').split('\n')
    muc = [i for i, d in enumerate(ds) if _MUC.fullmatch(d.strip())]
    dau = next((i for i, d in enumerate(ds) if d.strip() and i not in muc), None)
    i = (len(ds) if dau is None else dau + 1) if not sau else muc[sau - 1] + 1 if sau <= len(muc) else len(ds)
    return '\n'.join([*ds[:i], '', f'![](anh:{ma})', '', *ds[i:]]).strip('\n')


def muc_phu(nd):
    """Chữ các tiêu đề phụ theo thứ tự, để chọn chỗ đặt ảnh."""
    return [_chu(m[2])[:120] for d in (nd or '').split('\n') if (m := _MUC.fullmatch(d.strip()))]


def dong(s, anh=None):
    """Một dòng chữ: thoát HTML rồi mới thêm chữ đậm, nghiêng, link https, ảnh. anh: {mã: (địa chỉ, chữ thay thế)}; ảnh không có trong đó thì để nguyên chữ, không lẳng lặng bỏ.

    lk giữ các thẻ đã dựng xong hẳn; cuối cùng thay vào chỗ giữ đúng một lượt, chữ vừa thay vào không bị dò lại. Nhờ vậy chữ nằm trong thuộc tính không thể gọi ra một thẻ khác."""
    lk = []
    mo = lambda t: re.sub(r'\x01(\d+)\x02', lambda m: lk[int(m[1])], t)  # noqa: E731

    def hinh(m):
        if m[2] not in (anh or {}):
            return m[0]
        src, alt = anh[m[2]]
        lk.append(f'<img src="{thoat(src)}" alt="{thoat(sach(m[1]) or sach(alt))}">')
        return f'\x01{len(lk) - 1}\x02'

    def giu(m):
        url, duoi = m[2] or m[3], ''
        if m[3]:  # dấu câu cuối câu không thuộc địa chỉ
            url = m[3].rstrip('.,;:!?*_')
            duoi = m[3][len(url):]
        lk.append(f'<a href="{thoat(url)}">{mo(thoat(m[1] or url))}</a>')  # chữ của link chỉ có thể chứa ảnh, mà ảnh đã dựng xong ở trên
        return f'\x01{len(lk) - 1}\x02{duoi}'
    s = _LINK.sub(giu, ANH.sub(hinh, re.sub(r'[\x00-\x08\x0b-\x1f\x7f]', '', s)))
    s = _NGHIENG.sub(r'<em>\1</em>', _DAM.sub(r'<strong>\1</strong>', thoat(s)))
    return mo(s)


def _o(d):
    return [c.strip() for c in d.strip().strip('|').split('|')]


def khoi(nd):
    """Bài thành các khối: (loại, dữ liệu). Loại: h2, h3, p, ul, ol, trich, bang, anh. Ảnh ngay sau một ý của danh sách thì thuộc ý đó, để danh sách đánh số không bị ngắt."""
    ds, ra, i = [re.sub(r'[\u2028\u2029]', ' ', d).strip() for d in (nd or '').replace('\r\n', '\n').replace('\r', '\n').split('\n')], [], 0
    while i < len(ds):
        d = ds[i]
        i += 1
        if not d or re.fullmatch(r'([-*_])\1{2,}', d):
            continue
        if ANH.fullmatch(d):
            if ra and ra[-1][0] in ('ul', 'ol'):
                ra[-1][1][-1] += ' ' + d
            else:
                ra.append(('anh', d))
        elif m := _MUC.fullmatch(d):  # h1 để dành cho tên bài
            ra.append(('h2' if len(m[1]) <= 2 else 'h3', m[2].strip().rstrip('#').strip()))
        elif '|' in d and i < len(ds) and '|' in ds[i] and _KE.fullmatch(ds[i]):
            hang, i = [_o(d)], i + 1
            while i < len(ds) and '|' in ds[i]:
                hang.append(_o(ds[i]))
                i += 1
            ra.append(('bang', hang))
        else:
            for ten, mau in (('ul', _CHAM), ('ol', _SO), ('trich', re.compile(r'>[ \t]?(.*)'))):
                if m := mau.fullmatch(d):
                    if ra and ra[-1][0] == ten and (ten != 'trich' or ds[i - 2]):  # dòng trống giữa các ý không làm danh sách đánh số lại từ 1
                        ra[-1][1].append(m[1])
                    else:
                        ra.append((ten, [m[1]]))
                    break
            else:
                ra.append(('p', d))
    return ra


def sang_html(nd, anh=None):
    ra = []
    for k, v in khoi(nd):
        if k in ('h2', 'h3', 'p'):
            ra.append(f'<{k}>{dong(v, anh)}</{k}>')
        elif k == 'anh':
            ra.append(f'<figure>{dong(v, anh)}</figure>')
        elif k in ('ul', 'ol'):
            ra.append(f'<{k}>' + ''.join(f'<li>{dong(d, anh)}</li>' for d in v) + f'</{k}>')
        elif k == 'trich':
            ra.append('<blockquote>' + ''.join(f'<p>{dong(d, anh)}</p>' for d in v if d) + '</blockquote>')
        else:
            n = len(v[0])
            hang = lambda o, t: '<tr>' + ''.join(f'<{t}>{dong(c, anh)}</{t}>' for c in (o + [''] * n)[:n]) + '</tr>'  # noqa: E731
            ra.append('<table><thead>' + hang(v[0], 'th') + '</thead><tbody>' + ''.join(hang(o, 'td') for o in v[1:]) + '</tbody></table>')
    return '\n'.join(ra)


def duong_dan(s):
    """Đường dẫn không dấu từ tên bài hoặc từ ô người dùng gõ."""
    return bo_dau_cau(s)[:200].replace(' ', '-')[:75].rstrip('-')


# ---------- Chấm ----------
def _chu(s):
    """Chữ trần của một dòng, bỏ dấu Markdown, ảnh và địa chỉ link."""
    return re.sub(r'\*+', '', _LINK.sub(lambda m: m[1] or '', ANH.sub('', s)))


def _dem(s):
    return len(s.split())


def cham(b, w, cam=(), trang=''):
    """b: bài (ten, nd). w: ô website đã đọc, kèm anh [{ma, alt}]. cam: câu cấm đang dính. -> {dat, tong, ds [{ma, nhom, ten, dat, muc, cach}]}. muc 'chan' chưa đạt thì không đưa lên được."""
    ks, ds = khoi(b['nd']), []
    doan = [_chu(v) for k, v in ks if k == 'p']
    chu = ' '.join(_chu(c) for _, v in ks for d in (v if isinstance(v, list) else [v]) for c in (d if isinstance(d, list) else [d]))
    n, tieu, tk = _dem(chu), w['tieu_de'] or b['ten'], bo_dau_cau(w['tu_khoa'])
    co_tk = lambda s: bool(tk) and f' {tk} ' in f' {bo_dau_cau(s)} '  # noqa: E731
    muc = [v for k, v in ks if k in ('h2', 'h3')]
    link = [(m[2] or m[3]).lower() for m in _LINK.finditer(b['nd'] or '')]
    nha = trang.removeprefix('https://').removeprefix('www.')
    trong = [u for u in link if nha and re.sub(r'^https://(www\.)?', '', u).split('/')[0] == nha]
    cau = [_dem(c) for d in doan for c in re.split(r'[.!?…]+(?:\s|$)', d) if c.strip()]
    co_anh, trong_bai, alt = {a['ma']: a['alt'] for a in w.get('anh') or ()}, ma_anh(b['nd']), {m[2]: m[1].strip() for m in ANH.finditer(b['nd'] or '')}
    lac = [m for m in trong_bai if m not in co_anh] or '](anh:' in ANH.sub('', b['nd'] or '')
    xa = dem = 0
    for k, v in ks:
        dem = 0 if k in ('h2', 'h3') else dem + sum(_dem(c) for d in (v if isinstance(v, list) else [v]) for c in (d if isinstance(d, list) else [d]))
        xa = max(xa, dem)

    def them(nhom, ma, ten, dat, cach, chan=False):
        ds.append(dict(ma=ma, nhom=nhom, ten=ten, dat=bool(dat), muc='chan' if chan else 'nen', cach=cach))
    them('seo', 'noi_dung', 'Bài có nội dung', n >= 50, f'Bài mới có {n} chữ. Viết ít nhất 50 chữ', True)
    them('seo', 'mo_ta', 'Có mô tả cho trang tìm kiếm', w['mo_ta'], 'Viết một hai câu nói người đọc được gì, khoảng 120 đến 160 ký tự', True)
    them('seo', 'cau_cam', 'Không dính câu cấm của dự án', not cam, 'Bỏ hoặc viết lại: ' + ', '.join(cam[:5]) if cam else '', True)
    them('seo', 'cho_trong', 'Không còn chỗ chờ điền', not CHO_TRONG.search('\n'.join((b['ten'], ANH.sub(r'\1', b['nd'] or ''), w['tieu_de'], w['mo_ta'], *co_anh.values()))), 'Tìm các chỗ ghi [CẦN XÁC NHẬN] trong bài và điền cho xong', True)
    them('seo', 'anh', 'Ảnh đặt trong bài còn đủ', not lac, 'Trong chữ có chỗ đặt ảnh mà bài không còn ảnh đó. Thêm lại ảnh ở phần Ảnh, hoặc xóa dòng có chữ anh: trong bài', True)
    them('seo', 'anh_alt', 'Ảnh có chữ thay thế', all(a or alt.get(m) for m, a in co_anh.items()), 'Viết một câu ngắn tả ảnh, để Google và người dùng máy đọc màn hình hiểu')
    them('seo', 'anh_ngoai', 'Không dán ảnh bằng link', not ANH_NGOAI.search(b['nd'] or ''), 'Ảnh dán bằng link chỉ hiện thành link trên website. Tải ảnh lên ở phần Ảnh rồi đặt vào bài')
    them('seo', 'tieu_de_dai', 'Tiêu đề tìm kiếm dài vừa phải', 30 <= len(tieu) <= 65, f'Đang {len(tieu)} ký tự. Nên từ 30 đến 65')
    them('seo', 'mo_ta_dai', 'Mô tả dài vừa phải', 110 <= len(w['mo_ta']) <= 165, f"Đang {len(w['mo_ta'])} ký tự. Nên từ 110 đến 165")
    them('seo', 'tu_khoa', 'Có từ khóa chính', tk, 'Ghi cụm từ khách hay gõ khi tìm')
    them('seo', 'tk_tieu_de', 'Từ khóa nằm trong tiêu đề', co_tk(tieu), 'Đưa từ khóa vào tiêu đề, càng gần đầu càng tốt')
    them('seo', 'tk_dau', 'Từ khóa nằm ở đoạn đầu', doan and co_tk(doan[0]), 'Nhắc từ khóa một lần trong đoạn đầu')
    them('seo', 'do_dai', 'Bài đủ dài để trả lời trọn câu hỏi', n >= 600, f'Đang {n} chữ. Nên từ 600 chữ')
    them('seo', 'link_trong', 'Có link tới trang khác của website', trong, 'Thêm một hai link tới trang liên quan trên website, viết kiểu [chữ hiện ra](https://...)')
    them('ai', 'tra_loi_dau', 'Đoạn đầu trả lời thẳng câu hỏi', doan and 20 <= _dem(doan[0]) <= 80, 'Viết đoạn đầu 20 đến 80 chữ, nói ngay câu trả lời để AI trích được')
    them('ai', 'hoi_dap', 'Có tiêu đề phụ dạng câu hỏi', any(m.rstrip('* ').endswith('?') for m in muc), 'Đặt ít nhất một tiêu đề phụ đúng như câu khách hay hỏi')
    them('ai', 'danh_sach', 'Có danh sách hoặc bảng', any(k in ('ul', 'ol', 'bang') for k, _ in ks), 'Đổi phần liệt kê, so sánh thành gạch đầu dòng hoặc bảng')
    them('ai', 'nguon', 'Có dẫn nguồn ngoài', len(link) > len(trong), 'Số liệu thì kèm link nguồn đáng tin')
    them('doc', 'tieu_de_phu', 'Có từ hai tiêu đề phụ', len(muc) >= 2, 'Mở đầu dòng bằng ## để tạo tiêu đề phụ')
    them('doc', 'khoang_cach', 'Các phần chia đều', xa <= CACH_MUC, f'Có phần dài {xa} chữ chưa có tiêu đề phụ. Chia nhỏ ra')
    them('doc', 'doan_ngan', 'Đoạn văn ngắn', all(_dem(d) <= DAI_DOAN for d in doan), f'Tách các đoạn dài quá {DAI_DOAN} chữ')
    them('doc', 'cau_ngan', 'Câu ngắn, dễ đọc', sum(c > DAI_CAU for c in cau) * 5 <= len(cau), f'Nhiều câu dài quá {DAI_CAU} chữ. Ngắt thành hai câu')
    return dict(dat=sum(d['dat'] for d in ds), tong=len(ds), ds=ds)
