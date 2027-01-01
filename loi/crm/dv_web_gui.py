"""Các lượt gọi sang WordPress để tạo, sửa, tìm một bài. Chạy lúc đã nhả khóa ghi nên không đụng CSDL. Luật được đưa lên hay không nằm ở dv_web.py."""
import datetime as dt
import hashlib
import json
import re

from . import dv_web_anh as A, dv_web_anh_len as AL, dv_web_chu as C
from .core import Loi
from .nguon import wordpress as W

VIEC = {'nhap': ('draft', 'Đưa bản nháp lên website'), 'hen': ('future', 'Hẹn giờ đăng trên website'), 'dang': ('publish', 'Đăng lên website'), 'go': ('draft', 'Gỡ khỏi website')}
KHAC = 'sua-tay'  # ghi vào dau_web khi thấy bản bị sửa tay mà chưa có dấu để so: không khớp bản nào nên lượt sau luôn hỏi
SEO = 'Mô tả chưa sang được, dán tay vào ô SEO của bài trong WordPress'
_COT = 'id,status,link,slug,title,content,excerpt,categories,date_gmt,featured_media'


def _id(p):
    return p['id'] if isinstance(p, dict) and isinstance(p.get('id'), int) and p['id'] > 0 else 0


def _tho(p, o='content'):
    """Chữ gốc của một ô, None khi website không cho đọc."""
    c = p.get(o)
    return c['raw'] if isinstance(c, dict) and isinstance(c.get('raw'), str) else None


def dau_tho(p):
    """Dấu của bản đang nằm trên website: nội dung, tiêu đề, mô tả, đường dẫn. '' khi không đọc được nội dung gốc."""
    o = [_tho(p), _tho(p, 'title'), _tho(p, 'excerpt'), p.get('slug')]
    return '' if o[0] is None else hashlib.sha256(json.dumps(o).encode()).hexdigest()


def nhan_ban(w):
    """Dòng chú thích ẩn cuối bài: mã của bài và bản đã duyệt nào."""
    return f"{w['ma']} {w['dau_duyet'][:12]}"


def dung_ban(p, w):
    """Website đang giữ đúng bản đã duyệt. Website không cho đọc nội dung gốc thì coi như đúng."""
    return _tho(p) is None or nhan_ban(w) in _tho(p)


def than_bai(b, w):
    """Ba ô chữ CRM gửi sang website. w['anh_web']: {mã ảnh: {media_id, link}} ảnh đã có trên website."""
    anh = {a['ma']: (w['anh_web'][a['ma']]['link'], a['alt']) for a in w['anh'] if w['anh_web'].get(a['ma'], {}).get('link')}
    return dict(title=C.thoat(C.sach(b['ten']), False), content=f"{C.sang_html(b['nd'], anh)}\n<!-- {nhan_ban(w)} -->", excerpt=C.thoat(C.sach(w['mo_ta']), False))


def dai_dien(b, w):
    """Mã media làm ảnh đại diện. None: CRM không giữ ảnh đại diện nào của bài này nên không đụng tới ảnh người khác đặt trong WordPress."""
    ma = A.dai_dien(b['nd'], w)
    return w['anh_web'].get(ma, {}).get('media_id') or 0 if ma else 0 if w['dd_gui'] else None


def dd_tay(p, b, w):
    """Ảnh đại diện trên website là do người khác đặt hoặc bỏ, mà CRM sắp thay."""
    co, muon = p.get('featured_media'), dai_dien(b, w)
    return muon is not None and isinstance(co, int) and co not in (w['dd_gui'], muon)


def sua_tay(p, b, w):
    """Bản trên website khác bản CRM biết lần cuối, và cũng không phải bản lượt dở vừa gửi sang."""
    if dd_tay(p, b, w):
        return True
    if dau_tho(p) in ('', w['dau_web']):
        return False
    if not w['y_dinh']:
        return bool(w['dau_web'])
    return any((_tho(p, k) or '').strip() != v.strip() for k, v in than_bai(b, w).items())


def co_seo(w):
    return any(w[k] for k in ('tieu_de', 'mo_ta', 'tu_khoa'))


def xem_lai(d, b, w):
    """Kiểm lại. Lượt dở đã tới website mà chưa kịp gửi phần Google thì gửi nốt. -> (bài, câu nhắc)"""
    p = hoi(d, w['wp_id']) if w['wp_id'] else tim(d, w['ma'])
    do = w['y_dinh'] and not w['y_dinh'].startswith('go ')
    return p, _seo(d, p['id'], w) if p and do and co_seo(w) and dung_ban(p, w) and not sua_tay(p, b, w) else ''


def hoi(d, i):
    """Bài i trên website, None nếu không còn hoặc đã vào thùng rác."""
    try:
        p, _ = W.api(d, 'GET', f'wp/v2/posts/{int(i)}', dict(context='edit', _fields=_COT))
    except W.KhongCo:
        return None
    if _id(p) != i:
        raise Loi('Câu trả lời của website không đọc được')
    return p if p.get('status') != 'trash' else None


def tim(d, ma):
    """Bài mang mã này, kể cả do lượt trước tạo mà CRM chưa kịp biết."""
    for q in (dict(slug=ma), dict(search=ma)):
        ds, _ = W.api(d, 'GET', 'wp/v2/posts', q | dict(status='publish,future,draft,pending,private', context='edit', per_page=10, _fields=_COT))
        if not isinstance(ds, list):
            raise Loi('Câu trả lời của website không đọc được')
        if co := [p for p in ds if _id(p) and (p.get('slug') == ma or ma in (_tho(p) or ''))]:
            return min(co, key=_id)
    return None


def _tao(d, ma, than):
    """Tạo bản nháp. Không rõ đã tạo chưa thì tìm lại một lần; vẫn không thấy thì báo chưa rõ, không tạo tiếp."""
    try:
        p, _ = W.api(d, 'POST', 'wp/v2/posts', dict(context='edit'), than | dict(slug=ma, status='draft'))
        if _id(p):
            return p
        raise W.ChuaRo('Câu trả lời của website không đọc được')
    except W.ChuaRo as e:
        try:
            p = tim(d, ma)
        except Loi:
            p = None
        if not p:
            raise e from None
        return p


def _seo(d, i, w):
    """Rank Math. Trả '' khi website nhận, còn lại là câu nhắc. Chưa thử với website thật."""
    try:
        W.api(d, 'POST', 'rankmath/v1/updateMeta', None, dict(objectType='post', objectID=i, meta=dict(rank_math_title=w['tieu_de'], rank_math_description=w['mo_ta'], rank_math_focus_keyword=w['tu_khoa'])))
        return ''
    except (Loi, W.ChuaRo):
        return SEO


def _alt_dai_dien(d, b, w, dd, lay, ghi):
    """Ảnh đã lên từ trước, nay bài viết chữ thay thế khác: đổi ở media. False khi website không nhận."""
    ma = A.dai_dien(b['nd'], w)
    alt = C.sach(next(a['alt'] for a in w['anh'] if a['ma'] == ma))
    if not alt or alt == lay(ma).get('alt'):
        return True
    if not AL.sua_alt(d, dd, alt):
        return False
    ghi(ma, dict(alt=alt))
    return True


def so_cm(p):
    """Mã các chuyên mục bài đang nằm."""
    return [c for c in p['categories'] if isinstance(c, int)] if isinstance(p.get('categories'), list) else []


def khop(p, w, viec, hen):
    """Website đã ở đúng trạng thái mà lệnh viec muốn: lệnh đó chắc chắn đã xong."""
    return trang_thai(p) == ('nhap' if viec == 'go' else viec) and (viec == 'go' or dung_ban(p, w)) and (viec != 'hen' or p.get('date_gmt') == hen)


def gui(d, b, w, viec, hen, luu_ma, de, kho_anh, giu):
    """Cả một lượt đưa lên. w['y_dinh'], w['cm_gui']: của lượt trước. luu_ma(mã bài WordPress, chuyên mục mặc định, dấu bản trên website): gọi ngay khi biết mã. de: đồng ý đè lên chỗ sửa tay. kho_anh: (lay, ghi) của dv_web_anh_len.len_het. giu(): gia hạn lượt chạy, báo Loi khi lượt này đã quá giờ và người khác đang làm. -> (bài trên website, [câu nhắc])"""
    p = hoi(d, w['wp_id']) if w['wp_id'] else tim(d, w['ma']) if viec == 'go' else None
    muon, nhac = VIEC[viec][0], []
    if viec == 'go' and not p:
        return None, ['Bài không còn trên website']
    dau_moi = nhan_ban(w)
    cm, moi = w['chuyen_muc'], not w['wp_id'] or not p
    if moi:
        p = p or tim(d, w['ma'])
    tay = bool(p) and (not moi or not w['wp_id']) and sua_tay(p, b, w)  # kể cả bài do lượt dở tạo ra: có thể đã có người sửa. Xét trước khi đưa ảnh, vì ảnh tải lại đổi địa chỉ
    dang_hien = bool(p) and p.get('status') == 'publish'
    if viec != 'go' and not (tay and not de) and not (dang_hien and viec in ('nhap', 'hen')):
        can = A.can_len(b['nd'], w)
        w = w | dict(anh_web=AL.len_het(d, can, {a['ma']: C.sach(a['alt']) for a in w['anh']}, *kho_anh, giu))
        if moi and not p and can and (p := tim(d, w['ma'])):  # đưa ảnh lên lâu, trong lúc đó bài có thể đã được tạo
            tay, dang_hien = sua_tay(p, b, w), p.get('status') == 'publish'
    giu()
    than = than_bai(b, w)
    if moi:
        co = bool(p)
        p = p or _tao(d, w['ma'], than)  # tạo không kèm chuyên mục nên website tự xếp vào chuyên mục mặc định: nhớ lại để sau này trả về
        luu_ma(p['id'], so_cm(p), KHAC if co and tay else dau_tho(p))  # có dấu ngay từ lúc tạo: lệnh đăng bị từ chối rồi có người sửa tay thì lượt sau vẫn biết
    elif not cm and w['cm_gui'] and viec != 'go' and not (cm := w['cm_goc']):
        nhac.append('Bài vẫn nằm ở chuyên mục cũ trên website. Chọn chuyên mục khác ở CRM, hoặc đổi trong WordPress')
    than |= {'categories': cm} if cm else {}
    if (dd := dai_dien(b, w)) is not None:
        than['featured_media'] = dd
    if tay and viec != 'go' and not de:
        raise Loi('Bài này đã bị sửa tay trong WordPress sau lần đưa lên trước. Đưa tiếp thì phần sửa tay bị thay bằng bản đã duyệt ở CRM. Muốn thay thì xác nhận rồi gửi lại', 409)
    giu()
    i = p['id']
    if dang_hien and viec in ('nhap', 'hen'):
        raise Loi('Bài đang hiện trên website nên không đổi về nháp hay hẹn giờ. Bấm Kiểm lại để CRM cập nhật', 409)
    duong = w['duong_dan'] or C.duong_dan(b['ten']) or f"bai-{b['id']}"
    sua = dict(status=muon) if viec == 'go' else than | dict(slug=duong, status=muon)
    if viec == 'hen':
        sua['date_gmt'] = hen
    elif viec == 'dang' and not dang_hien:  # lùi hai phút, kẻo đồng hồ website chậm hơn thì bài thành hẹn giờ
        sua['date_gmt'] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=2)).strftime('%Y-%m-%dT%H:%M:%S')
    try:
        r, _ = W.api(d, 'POST', f'wp/v2/posts/{i}', dict(context='edit'), sua)
        if _id(r) != i:
            raise W.ChuaRo('Câu trả lời của website không đọc được')
    except W.ChuaRo as e:
        try:
            r = hoi(d, i)
        except Loi:
            r = None
        if not r or r.get('status') != muon or viec != 'go' and (dau_moi not in (_tho(r) or '') or r.get('slug') == w['ma']) or viec == 'hen' and r.get('date_gmt') != hen:
            raise e from None
    if viec != 'go':
        if dd is not None and r.get('featured_media') != dd:
            nhac.append('Website chưa nhận ảnh đại diện. Mở bài trong WordPress để đặt tay')
        elif dd and not _alt_dai_dien(d, b, w, dd, *kho_anh):
            nhac.append('Chữ thay thế của ảnh đại diện chưa đổi được trên website')
        if C.ANH_NGOAI.search(b['nd'] or ''):
            nhac.append('Trong bài có ảnh dán bằng link, trên website chỉ hiện thành link')
        if r.get('status') == muon and muon == 'publish' and r.get('slug') != duong:
            nhac.append('Đường dẫn đã có bài khác dùng nên website tự đổi')
        if co_seo(w) and (s := _seo(d, i, w)):
            nhac.append(s)
    return r, nhac


def link_sach(d, v):
    """Link bài website trả về, chỉ nhận khi đúng website đang nối."""
    v = re.sub(r'^http://', 'https://', v) if isinstance(v, str) else ''
    u = W.hop_le(v) if len(v) <= 500 and not re.search(r'[\s<>"\'\\]', v) else None
    goc = lambda t: t.lower().removeprefix('www.')  # noqa: E731
    return v if u and goc(u.hostname) == goc(d['dia_chi'][8:]) else ''


def trang_thai(p):
    return {'publish': 'dang', 'future': 'hen'}.get(p.get('status'), 'nhap')
