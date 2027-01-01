"""Đưa ảnh của bài lên kho Media của WordPress. Chạy lúc đã nhả khóa ghi; đọc, ghi CSDL qua hai hàm lay, ghi mà dv_web_dua.py đưa vào.

Xong hết ảnh mới gửi bài: thiếu một ảnh là dừng và báo, bài chưa bị đụng tới. Mỗi ảnh có mã riêng (crm-<dấu ảnh>) nằm trong đường dẫn và phần mô tả của media. Trước khi gửi, lưu lại là đang gửi; mất câu trả lời thì lượt sau tìm theo mã đó, không tải lên lần hai."""
import re
import threading
import time

from . import dv_web_anh as A, dv_web_chu as C
from .core import Loi
from .nguon import wordpress as W

DUOI = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp'}
HAN, TONG, NGHI = 30, 45, 60  # giây: gửi một ảnh; quá ngần này thì không gửi ảnh mới trong lượt, để màn không chờ tới lúc Trung tâm cắt; chưa rõ kết quả thì chờ rồi mới tìm lại
_khoa = threading.Lock()  # hai bài dùng chung một ảnh gửi cùng lúc thì ảnh vẫn chỉ lên một lần
_COT = 'id,slug,source_url,description'
LINK_HONG = 'website đã nhận ảnh nhưng trả về địa chỉ ảnh không dùng được. Nhờ người quản website xem lại địa chỉ trang trong phần Cài đặt của WordPress, phải là https và không kèm số cổng'


def _link(d, p):
    """Địa chỉ ảnh website trả về, '' khi không dùng được. Website để ảnh ở máy chủ khác (CDN) thì vẫn nhận; địa chỉ viết tắt (/wp-content/...) thì ghép vào địa chỉ website."""
    v = p.get('source_url')
    v = re.sub(r'^http://', 'https://', W.noi_dai(d['dia_chi'] + '/', v)) if isinstance(v, str) and v else ''
    return v if len(v) <= 1000 and not re.search(r'[\s<>"\'\\]', v) and W.hop_le(v) else ''


def _doc(d, p):
    """{media_id, link}. Không có mã thì chưa biết website đã nhận chưa. Có mã mà địa chỉ hỏng thì ảnh đã nằm trên website rồi: báo rõ, không gửi lại."""
    i = p.get('id') if isinstance(p, dict) else None
    if not isinstance(i, int) or i <= 0:
        raise W.ChuaRo('Câu trả lời của website không đọc được')
    if not (link := _link(d, p)):
        raise Loi(LINK_HONG)
    return dict(media_id=i, link=link)


def _hoi(d, q):
    ds, _ = W.api(d, 'GET', 'wp/v2/media', q | dict(context='edit', per_page=100, _fields=_COT))
    if not isinstance(ds, list):
        raise Loi('Câu trả lời của website không đọc được')
    return [p for p in ds if isinstance(p, dict) and isinstance(p.get('id'), int) and p['id'] > 0]


def tim(d, ma):
    """Ảnh này đã có trong kho Media chưa, kể cả do lượt trước gửi mà CRM không nhận được câu trả lời."""
    rieng = 'crm-' + ma
    for q in (dict(slug=rieng), dict(search=rieng)):
        if co := [p for p in _hoi(d, q) if p.get('slug') == rieng or rieng in str((p.get('description') or {}).get('raw') if isinstance(p.get('description'), dict) else '')]:
            return _doc(d, min(co, key=lambda p: p['id']))
    return None


def _gui(d, ma, alt):
    nd, kieu = A.doc_tep(ma)
    rieng = 'crm-' + ma
    p, _ = W.api(d, 'POST', 'wp/v2/media', dict(slug=rieng, title=C.thoat(alt, False) or 'Ảnh bài viết', alt_text=alt, description=rieng, context='edit', _fields=_COT), nd, HAN,
                 {'Content-Type': kieu, 'Content-Disposition': f'attachment; filename="{rieng}.{DUOI[kieu]}"'})
    return _doc(d, p)


def _mot(d, ma, alt, ten, lay, ghi):
    """Bảo đảm một ảnh có trên website. -> {media_id, link}"""
    cu = lay(ma)
    if cu.get('media_id'):  # bài khác vừa đưa lên
        return cu
    if (con := cu.get('gui', 0) + NGHI - time.time()) > 0:
        raise Loi(f'{ten}: lượt trước chưa rõ website đã nhận chưa. Chờ {int(con) + 1} giây nữa rồi bấm lại. Bài chưa được gửi', 409)
    p = tim(d, ma)
    if not p:
        A.doc_tep(ma)  # ảnh hỏng thì dừng trước khi ghi là đang gửi
        ghi(ma, dict(gui=time.time()))
        try:
            p = _gui(d, ma, alt)
        except W.ChuaRo as e:
            try:
                p = tim(d, ma)
            except (Loi, W.ChuaRo):
                p = None
            if not p:
                raise Loi(f'{ten}: {e}. Bài chưa được gửi. Chờ một phút rồi bấm lại, CRM tìm lại ảnh đã lên, không tải hai lần', 409) from None
        except Loi:
            ghi(ma, dict(gui=0))
            raise
    ghi(ma, p | dict(gui=0, alt=alt))
    return p


def len_het(d, can, anh, lay, ghi, giu):
    """can: mã các ảnh bài cần. anh: {mã: chữ thay thế} mọi ảnh của bài, đúng thứ tự trên màn để báo đúng số ảnh. lay(mã) đọc, ghi(mã, ô) lưu ngay xuống đĩa. giu(): gia hạn lượt chạy của bài, báo Loi khi lượt đã thuộc về người khác. -> {mã: {media_id, link}} đủ mọi ảnh, hoặc Loi."""
    co = {m: r for m in can if (r := lay(m)).get('media_id')}
    con = {p['id']: p for p in _hoi(d, dict(include=','.join(str(r['media_id']) for r in co.values())))} if co else {}
    het, kq, thu_tu = time.monotonic() + TONG, {}, list(anh)
    for ma in can:
        ten = f'Ảnh số {thu_tu.index(ma) + 1}' + (f' ({anh[ma][:60]})' if anh[ma] else '')
        if ma in co and co[ma]['media_id'] in con:
            try:
                kq[ma] = _doc(d, con[co[ma]['media_id']])
            except Loi as e:
                raise Loi(f'{ten}: {e.msg}. Bài chưa được gửi', e.code) from None
            continue
        if time.monotonic() > het:
            raise Loi(f'Mạng chậm, mới đưa xong {len(kq)} trong {len(can)} ảnh. Bài chưa được gửi. Bấm lại để đưa nốt, ảnh đã lên không phải tải lại', 409)
        if ma in co:  # ảnh đã bị xóa khỏi kho Media
            ghi(ma, dict(media_id=None, link='', gui=0))
        giu()
        if not _khoa.acquire(timeout=max(0, het - time.monotonic())):  # chờ có hạn: chờ mãi thì lượt này hết giờ mà không biết
            raise Loi(f'{ten}: website đang nhận ảnh của bài khác. Bài chưa được gửi. Chờ một phút rồi bấm lại', 409)
        try:
            giu()
            kq[ma] = _mot(d, ma, anh[ma], ten, lay, ghi)
        except W.ChuaRo as e:
            raise Loi(f'{ten}: {e}. Bài chưa được gửi', 409) from None
        except Loi as e:
            raise Loi(e.msg if e.msg.startswith(ten) else f'{ten} chưa lên được: {e.msg}. Bài chưa được gửi', e.code) from None
        finally:
            _khoa.release()
    return kq


def sua_alt(d, media_id, alt):
    """Chữ thay thế của ảnh đại diện nằm ở media chứ không ở bài. -> True khi website nhận."""
    try:
        W.api(d, 'POST', f'wp/v2/media/{int(media_id)}', dict(context='edit', _fields='id'), dict(alt_text=alt))
        return True
    except (Loi, W.ChuaRo):
        return False
