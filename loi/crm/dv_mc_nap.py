"""Nạp Master Context một lần: dán cả tài liệu hoặc chọn một tệp chữ, CRM tự chia về từng phần theo tên phần. API ở api_dv_ho_so.py, luật ghi vẫn ở dv_mc.luu.

Nạp vào luôn là Đề xuất, không bao giờ chốt thay người. Phần đã chốt thì để nguyên, muốn đổi phải mở đúng phần đó và ghi lý do."""
import re
import unicodedata

from . import dv_mc as mc
from .core import Loi, bo_dau_cau

TOI_DA = 150_000  # chữ cả tài liệu: đủ các phần ở mức dài nhất cộng phần thừa
_TEN = {bo_dau_cau(ten): (i, k) for i, (k, ten, _, _) in enumerate(mc.PHAN, 1)}
_SO = re.compile(r'(?:(?:phan|muc) )?(\d{1,2}|[ivx]{1,5}) (.+)')
_LA_MA = {s: i for i, s in enumerate('i ii iii iv v vi vii viii ix x xi xii xiii xiv xv'.split(), 1)}
_NGUON = re.compile(r'(?:\*\*|__)?Nguồn ?:(?:\*\*|__)? ?', re.I)


def _ke(d):
    """Dòng kẻ |---|---| dưới hàng tiêu đề của bảng."""
    return '--' in d and not d.strip(' \t|:-')


def _bang(dong):
    """Các dòng của một bảng | a | b | → mỗi hàng một gạch đầu dòng, có tiêu đề thì giữ tên cột. Không bỏ ô nào có chữ."""
    o = [[c.strip() for c in d.strip().strip('|').split('|')] for d in dong if not _ke(d)]
    if len(dong) < 3 or not _ke(dong[1]) or len(o) < 2:
        return ['- ' + ': '.join(s for s in (h[0], '; '.join(c for c in h[1:] if c)) if s) for h in o if any(h)]
    dau, ra = o[0], []
    for h in o[1:]:
        ra.append('- ' + '; '.join(f'{dau[i]}: {c}' if i < len(dau) and dau[i] else c for i, c in enumerate(h) if c))
    return ra


def _sach(dong):
    """Bỏ dấu định dạng, đổi bảng thành chữ, gộp dòng trống."""
    ra, bang = [], []
    for d in [*dong, '']:
        if d.strip().startswith('|') and d.count('|') > 1:
            bang.append(d)
            continue
        ra += _bang(bang)
        bang = []
        ra.append(re.sub(r'^\s*[*•]\s+', '- ', re.sub(r'\*\*(.+?)\*\*', r'\1', d)).rstrip())
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(ra)).strip()


def _tach_nguon(dong):
    """Dòng bắt đầu bằng "Nguồn:" (trống thì lấy các gạch đầu dòng, link liền dưới) hoặc câu cuối đoạn bắt đầu bằng "Nguồn:" sang ô Nguồn. Còn lại là nội dung."""
    nd, nguon, tiep = [], [], False
    for d in dong:
        m = None if d.lstrip().startswith('|') else _NGUON.match(d.strip())
        if m:
            chu = d.strip()[m.end():].strip()
            nguon.append(chu)
            tiep = not chu
            continue
        if tiep and re.match(r'\s*([-*•]\s|https?://)', d):
            nguon.append(re.sub(r'^\s*[-*•]\s+', '', d).strip())
            continue
        tiep = False
        if not d.lstrip().startswith(('|', '-', '*', '•')) and (c := [m for m in _NGUON.finditer(d) if d[:m.start()].rstrip().endswith(('.', '!', '?'))]):
            sau = d[c[-1].end():].strip()
            if sau and not re.search(r'[.!?]\s', sau):
                nguon.append(sau)
                d = d[:c[-1].start()].rstrip()
        nd.append(d)
    return _sach(nd), _sach(['; '.join(s for s in nguon if s)])


def _de_muc(d):
    """Một dòng → (số dấu #, khóa phần hoặc None, có đánh đúng số thứ tự của phần không)."""
    t = d.strip()
    if not t or len(t) > 200 or t.startswith(('- ', '* ', '• ', '|')):
        return 0, None, False
    bac = len(t) - len(t.lstrip('#'))
    if bac > 6 or bac and not t[bac:bac + 1].isspace():
        bac = 0
    ten = bo_dau_cau(t)
    if not (co := _TEN.get(ten)) and (m := _SO.fullmatch(ten)) and (co := _TEN.get(m[2])):
        return bac, co[1], (int(m[1]) if m[1].isdigit() else _LA_MA.get(m[1])) == co[0]
    if not co and '(' in t[1:] and t.rstrip(' *_:').endswith(')'):  # có thêm chú thích: "3. Khách mục tiêu (B2B)"
        return _de_muc(t[:t.index('(', 1)])
    return bac, co and co[1], False


def tach(chu):
    """Chữ cả tài liệu → ({khóa: (nội dung, nguồn)}, [tên phần gặp hai lần], [đoạn không nạp {de, dai}], [dòng trùng tên phần nhưng coi là nội dung]).
    Có đề mục # thì chỉ tin đề mục #; không có thì tin dòng đánh đúng số thứ tự (từ hai dòng trở lên); không nữa mới tin dòng chỉ có tên phần. Nhờ vậy một dòng nội dung trùng tên phần không cắt ngang."""
    dong = [(d, *_de_muc(d)) for d in re.split(r'\r\n|\r|\n', unicodedata.normalize('NFC', chu))]
    dem = lambda f: len({k for _, b, k, dung in dong if k and f(b, dung)})  # noqa: E731
    co_thang, dung_so = (lambda b, dung: b > 0), (lambda b, dung: dung)
    la = co_thang if dem(co_thang) else dung_so if dem(dung_so) > 1 else lambda b, dung: True
    gom, hai, bo, nghi, dang, bac, de = {}, [], {}, [], None, 9, 'Lời mở đầu'
    for d, b, k, dung in dong:
        if k and la(b, dung):
            if k in gom:
                hai.append(mc.KHOA[k][1])
            dang, bac = gom.setdefault(k, []), b or 9
        elif b and b <= bac:
            dang, de = None, d.strip('# \t*')[:80]
        elif dang is not None:
            if k:
                nghi.append(d.strip()[:80])
            dang.append(d.lstrip('# \t') if b else d)
        elif d.strip():
            bo[de] = bo.get(de, 0) + len(d.strip())
    return {k: _tach_nguon(v) for k, v in gom.items()}, sorted(set(hai)), [dict(de=t, dai=n) for t, n in bo.items()][:30], nghi[:10]


def _doc(b):
    chu = b.get('chu')
    if not isinstance(chu, str) or not chu.strip():
        raise Loi('Dán nội dung hoặc chọn tệp trước')
    if len(chu) > TOI_DA:
        raise Loi(f'Tài liệu dài quá {TOI_DA:,} chữ cái. Chỉ giữ các phần của Master Context'.replace(',', '.'))
    co, hai, bo, nghi = tach(chu)
    if hai:
        raise Loi(f"Tài liệu có hai đoạn cùng tên: {', '.join(hai)}. Giữ một đoạn rồi nạp lại")
    if not co:
        raise Loi('Không thấy phần nào. Mỗi phần cần một dòng đề mục đúng tên, ví dụ "1. Doanh nghiệp là ai"')
    return co, bo, nghi


def _hong(nd, nguon):
    try:
        mc.doc_dai(nd, 'Nội dung', mc.DAI)
        mc.doc_dai(nguon, 'Nguồn', 500)
        mc.cam_mat_khau(nd, nguon)
    except Loi as e:
        return str(e)
    return ''


def xem(db, b):
    """{chu} → {ds [{id, ten, nd, nguon, pb, viec, vi}], bo [{de, dai}] đoạn không thuộc phần nào, nghi [dòng trùng tên phần nằm trong nội dung]}, đủ các phần theo thứ tự. viec: moi viết vào phần trống | thay phần đang có chữ khác | giu giống hệt | chot đã chốt, không đụng | hong không nạp được | thieu tài liệu không có."""
    (co, bo, nghi), ra = _doc(b), []
    for r in mc.ds(db):
        nd, nguon = co.get(r['id'], ('', ''))
        if nd == r['nd'] and not nguon:  # tài liệu không ghi nguồn thì giữ nguồn đang có, không xóa mất
            nguon = r['nguon']
        vi = _hong(nd, nguon) if nd else 'Có đề mục nhưng chưa có nội dung' if r['id'] in co else ''
        viec = 'thieu' if not nd else 'giu' if (nd, nguon) == (r['nd'], r['nguon']) else 'chot' if r['tt'] == mc.CHOT else 'hong' if vi else 'thay' if r['nd'] else 'moi'
        if viec == 'thay' and r['nguon'] and not nguon:
            vi = f"Tài liệu không ghi nguồn, nguồn đang có sẽ bị bỏ: {r['nguon'][:120]}"
        ra.append(dict(id=r['id'], ten=r['ten'], nd=nd, nguon=nguon, pb=r['pb'], viec=viec, vi=vi))
    return dict(ds=ra, bo=bo, nghi=nghi)


def nhap(x, b):
    """{chu, chon: {khóa: số bản đang thấy lúc xem}} → {so}. Ghi hết hoặc không ghi phần nào: một phần lỗi thì máy chủ bỏ cả lượt."""
    chon = b.get('chon')
    if not isinstance(chon, dict) or not chon:
        raise Loi('Chọn ít nhất một phần để nạp')
    co = {r['id']: r for r in xem(x.db, b)['ds']}
    giu = {r['id']: r['giu_id'] for r in mc.ds(x.db)}
    for k, pb in chon.items():
        r = co[mc.doc_phan(k)]
        if r['viec'] not in ('moi', 'thay'):
            raise Loi(f"Phần {r['ten']} không nạp được: {r['vi'] or 'đã chốt, trống hoặc không có gì đổi'}", 409)
        mc.luu(x, dict(id=k, nd=r['nd'], nguon=r['nguon'], giu_id=giu[k], pb=0 if pb is None else pb))
    return dict(so=len(chon))
