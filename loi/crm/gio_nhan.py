"""Số tin khách nhắn tới theo thứ và giờ, cho màn Gợi ý xếp ca ở Trung tâm (GET /noi-bo/gio-nhan), xem GIAO-KEO.md mục 5.
Chỉ đọc, chỉ trả số đếm và mã nhân viên: không nội dung tin, không tên, không số điện thoại của khách.

Giờ trong chat_tin đã là giờ Việt Nam (pancake.gio_vn). Chỉ đếm hộp thư, không đếm bình luận dưới bài. Mỗi ô (thứ, giờ) lấy số đứng giữa
của các tuần, nên một ngày khách dồn về bất thường hay một ngày nghỉ lễ không làm lệch.
"""
import datetime as dt
import statistics

from . import quyen
from .core import cong_ngay, hom_nay
from .nguon import cau_hinh
from .nguon.pk_chat import CHO_AM, GIU, MA
from .thanh_tich import CHO_LAU

TUAN_IT, TUAN_NHIEU = 4, 8  # dưới 4 tuần thì chưa đủ số để gợi ý; nhìn nhiều nhất 8 tuần, vừa trong 60 ngày tin còn giữ
QUYEN = 'tin-nhan'


def khoang(db, nay):
    """(ngày đầu, ngày cuối, số tuần trọn) có đủ tin. Bỏ hôm nay vì chưa hết ngày.
    Đầu: lúc bật nối trừ số ngày lấy lùi, trước đó chỉ có lẻ tẻ tin của khách còn nhắn tiếp. Cuối: hôm trước của lần lấy tin gần nhất, ngừng nối thì không coi các ngày sau là vắng khách."""
    dau = db.execute('SELECT MIN(luc) FROM chat_tin').fetchone()[0]
    cuoi = db.execute('SELECT MAX(luc) FROM chat_page').fetchone()[0]
    if not dau or not cuoi:
        return nay, nay, 0
    c = cau_hinh(db, MA)
    if c.get('bat_luc'):
        dau = max(dau[:10], cong_ngay(c['bat_luc'], -int(c.get('ngay') or 2)))
    dau, den = max(cong_ngay(dau, 1), cong_ngay(nay, 1 - GIU)), cong_ngay(min(nay, cuoi[:10]), -1)  # ngày đầu có thể chỉ được nửa ngày
    tuan = max(0, min(TUAN_NHIEU, ((dt.date.fromisoformat(den) - dt.date.fromisoformat(dau)).days + 1) // 7))
    return cong_ngay(den, 1 - 7 * tuan), den, tuan


def dem(dong, den):
    """dong: (hội thoại, giờ, bên) xếp theo hội thoại rồi giờ. Trả ({(ngày, giờ): số tin khách}, {(ngày, giờ): số khách chờ được trả lời}, {...: số khách chờ lâu}, số lượt không thấy trả lời).
    Một lượt chờ tính vào giờ khách bắt đầu chờ, như tốc độ trả lời ở bảng Vinh danh. Một khách chờ nhiều lần trong một giờ chỉ đếm một."""
    tin, cho, lau, bo, hoi, tu = {}, {}, {}, 0, None, None
    for h, luc, ben in dong:
        if h != hoi:
            bo += bool(tu)
            hoi, tu = h, None
        if ben == 'khach':
            if luc[:10] <= den:
                k = luc[:10], int(luc[11:13])
                tin[k] = tin.get(k, 0) + 1
                tu = tu or luc
        elif tu:
            phut = (dt.datetime.fromisoformat(luc[:19]) - dt.datetime.fromisoformat(tu[:19])).total_seconds() / 60
            if phut > CHO_LAU:
                bo += 1
            else:
                k = tu[:10], int(tu[11:13])
                cho.setdefault(k, set()).add(h)
                if phut > CHO_AM:
                    lau.setdefault(k, set()).add(h)
            tu = None
    return tin, {k: len(v) for k, v in cho.items()}, {k: len(v) for k, v in lau.items()}, bo + bool(tu)


def gop(tin, cho, lau, tu, tuan):
    """[[thứ 1 tới 7, giờ, số tin đứng giữa các tuần, số khách chờ, số khách chờ lâu]], bỏ ô không có gì. Tuần không có tin ở ô đó tính là 0."""
    ngay = [cong_ngay(tu, i) for i in range(7 * tuan)]
    ra = []
    for i in range(7):
        cua = ngay[i::7]
        for g in range(24):
            o = [statistics.median(tin.get((n, g), 0) for n in cua), sum(cho.get((n, g), 0) for n in cua), sum(lau.get((n, g), 0) for n in cua)]
            if any(o):
                ra.append([dt.date.fromisoformat(cua[0]).isoweekday(), g, *o])
    return sorted(ra)


def nguoi_truc(db, tu):
    """Mã những người trả lời tin: ai có quyền Tin nhắn khách mà chỉ thấy khách của mình (sale), cộng quản lý đang được giao hội thoại."""
    giu = {r[0] for r in db.execute('SELECT DISTINCT COALESCE(nhan,uid) FROM chat_hoi WHERE khach_luc>=? AND COALESCE(nhan,uid) IS NOT NULL', (tu,))}
    vai = {}
    for i, v in db.execute('SELECT id,role FROM users WHERE active=1 ORDER BY id').fetchall():
        vai.setdefault(v, []).append(i)
    ra = []
    for v, ds in vai.items():
        q = quyen.cua(db, v)
        if QUYEN in q:
            ra += [i for i in ds if 'xem_het' not in q or i in giu]
    return sorted(ra)


def du_lieu(db):
    co = {'co': quyen.CO_CHAT, 'tuan': 0, 'tuan_it': TUAN_IT, 'phut_lau': CHO_AM}
    if not quyen.CO_CHAT:
        return co
    tu, den, tuan = khoang(db, hom_nay())
    co |= {'tuan': tuan, 'page_loi': db.execute("SELECT COUNT(*) FROM chat_page WHERE bat=1 AND (loi<>'' OR dung=1)").fetchone()[0]}
    if tuan < TUAN_IT:
        return co
    tin, cho, lau, bo = dem(db.execute("""SELECT m.hoi_id,m.luc,m.ben FROM chat_tin m JOIN chat_hoi h ON h.id=m.hoi_id
        WHERE m.luc>=? AND m.ben IN('khach','shop') AND h.loai<>'COMMENT' ORDER BY m.hoi_id,m.luc,m.id""", (tu,)), den)
    return co | {'tu': tu, 'den': den, 'o': gop(tin, cho, lau, tu, tuan), 'bo': bo, 'nguoi': nguoi_truc(db, tu)}
