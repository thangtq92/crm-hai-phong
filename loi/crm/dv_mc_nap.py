"""Nạp Master Context một lần: dán cả tài liệu hoặc chọn một tệp chữ, CRM tự chia về từng phần theo tên phần. API ở api_dv_ho_so.py, luật ghi vẫn ở dv_mc.luu.

Nạp vào luôn là Đề xuất, không bao giờ chốt thay người. Phần đã chốt thì để nguyên, muốn đổi phải mở đúng phần đó và ghi lý do."""
import re

from . import dv_mc as mc
from .core import Loi, bo_dau_cau

TOI_DA = 150_000  # chữ cả tài liệu: đủ các phần ở mức dài nhất cộng phần thừa
_TEN = {bo_dau_cau(ten): k for k, ten, _, _ in mc.PHAN}
_MUC = re.compile(r'^\s*(#{1,6}\s+)?(?:\*\*|__)?\s*(?:(?:phần\s+)?\d{1,2}\s*[.):/-]\s*)?(.+?)\s*:?\s*(?:\*\*|__)?\s*$', re.I)
_NGUON = re.compile(r'(?:^|(?<=[.!?]\s))\s*(?:[-*•]\s+)?(?:\*\*|__)?Nguồn\s*:\s*(?:\*\*|__)?\s*', re.I)
_KE = re.compile(r'^\s*\|?[\s:|-]*-{2,}[\s:|-]*\|?\s*$')


def _bang(dong):
    """Các dòng của một bảng | a | b | → mỗi hàng một gạch đầu dòng, giữ tên cột để không mất nghĩa."""
    o = [[c.strip() for c in d.strip().strip('|').split('|')] for d in dong if not _KE.match(d)]
    if len(o) < 2:
        return [' '.join(c for c in h if c) for h in o]
    dau, ra = o[0], []
    for h in o[1:]:
        them = '; '.join(f'{dau[i]}: {c}' if i < len(dau) and dau[i] else c for i, c in enumerate(h) if i and c)
        ra.append('- ' + '. '.join(s for s in (h[0], them) if s))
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
    """Dòng, câu bắt đầu bằng "Nguồn:" sang ô Nguồn, phần còn lại là nội dung."""
    nd, nguon = [], []
    for d in dong:
        if not d.strip().startswith('|') and (m := _NGUON.search(d)):
            nguon.append(d[m.end():].strip())
            d = d[:m.start()].rstrip()
            if not d:
                continue
        nd.append(d)
    return _sach(nd), _sach([' '.join(nguon)])


def tach(chu):
    """Chữ cả tài liệu → ({khóa: (nội dung, nguồn)}, [tên phần gặp hai lần]). Đề mục # ngang hoặc trên bậc của phần đang đọc thì kết thúc phần đó, bậc dưới là đề mục con."""
    gom, hai, dang, bac = {}, [], None, 9
    for d in chu.replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        m = _MUC.match(d) if len(d) < 200 and not re.match(r'\s*[-*•]\s', d) else None
        k = _TEN.get(bo_dau_cau(m[2])) if m else None
        if k and k in gom:
            hai.append(mc.KHOA[k][1])
        if k:
            dang, bac = gom.setdefault(k, []), len(m[1].strip()) if m[1] else 9
        elif m and m[1] and len(m[1].strip()) <= bac:
            dang = None
        elif dang is not None:
            dang.append(d[m.end(1):] if m and m[1] else d)
    return {k: _tach_nguon(v) for k, v in gom.items()}, sorted(set(hai))


def _doc(b):
    chu = b.get('chu')
    if not isinstance(chu, str) or not chu.strip():
        raise Loi('Dán nội dung hoặc chọn tệp trước')
    if len(chu) > TOI_DA:
        raise Loi(f'Tài liệu dài quá {TOI_DA:,} chữ cái. Chỉ giữ các phần của Master Context'.replace(',', '.'))
    co, hai = tach(chu)
    if hai:
        raise Loi(f"Tài liệu có hai đoạn cùng tên: {', '.join(hai)}. Giữ một đoạn rồi nạp lại")
    if not any(nd for nd, _ in co.values()):
        raise Loi('Không thấy phần nào. Mỗi phần cần một dòng đề mục đúng tên, ví dụ "1. Doanh nghiệp là ai"')
    return co


def _hong(nd, nguon):
    try:
        mc.doc_dai(nd, 'Nội dung', mc.DAI)
        mc.doc_dai(nguon, 'Nguồn', 500)
        mc.cam_mat_khau(nd, nguon)
    except Loi as e:
        return str(e)
    return ''


def xem(db, b):
    """{chu} → {ds [{id, ten, nd, nguon, pb, viec, vi}]}, đủ các phần theo thứ tự. viec: moi viết vào phần trống | thay phần đang có chữ khác | giu giống hệt | chot đã chốt, không đụng | hong không nạp được | thieu tài liệu không có."""
    co, ra = _doc(b), []
    for r in mc.ds(db):
        nd, nguon = co.get(r['id'], ('', ''))
        if nd == r['nd'] and not nguon:  # tài liệu không ghi nguồn thì giữ nguồn đang có, không xóa mất
            nguon = r['nguon']
        vi = _hong(nd, nguon) if nd else ''
        viec = 'thieu' if not nd else 'giu' if (nd, nguon) == (r['nd'], r['nguon']) else 'chot' if r['tt'] == mc.CHOT else 'hong' if vi else 'thay' if r['nd'] else 'moi'
        ra.append(dict(id=r['id'], ten=r['ten'], nd=nd, nguon=nguon, pb=r['pb'], viec=viec, vi=vi))
    return dict(ds=ra)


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
            raise Loi(f"Phần {r['ten']} không nạp được: {r['vi'] or 'đã chốt, trống hoặc không có gì đổi'}. Bấm xem lại rồi nạp", 409)
        mc.luu(x, dict(id=k, nd=r['nd'], nguon=r['nguon'], giu_id=giu[k], pb=0 if pb is None else pb))
    return dict(so=len(chon))
