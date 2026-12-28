"""Khách nhắn mà chưa ai trả lời: ai đang chờ, mỗi lượt chờ bao lâu, gợi ý giao khách nào cho ai.
Dự án không biết ai đang trong ca. Trung tâm biết (trung_tam/cho_khach.py), nên ở đây chỉ trả mốc giờ; phút chờ trong giờ làm do Trung tâm tính.
Số gửi Trung tâm không có tên, số điện thoại hay nội dung tin. Chỉ tính tin nhắn, không tính bình luận."""
from .core import Loi, cong_ngay, doc_int, hom_nay, nhat_ky, one, rows
from .nguon import pk_chat as ch

NGAY = 3        # khách chờ lâu hơn ngần này ngày thì thôi báo, vẫn còn ở mục Chưa trả lời
TOI_DA = 500    # khách đang chờ gửi Trung tâm mỗi lượt
LUOT_MAX = 20000
MOI_TRANG = 20
PHU_TRACH = 'COALESCE(h.nhan,h.uid,c.owner_id)'
# Đã bấm Xong rồi khách mới nhắn tiếp: chờ tính từ tin đầu tiên sau lúc bấm, nhắn liền mấy tin không chạy lại
CHO_TU = """CASE WHEN h.xong_luc>=h.cho_tu THEN COALESCE((SELECT MIN(m.luc) FROM chat_tin m WHERE m.hoi_id=h.id AND m.ben='khach' AND m.luc>h.xong_luc),h.khach_luc)
    ELSE h.cho_tu END"""
DANG_CHO = f"h.loai='INBOX' AND h.cho_tu<>'' AND {ch.CHUA_XONG} AND h.khach_luc>=?"


def nguoi(db, ng):
    """ng: bao_tin.Nguoi. sale: người trả lời khách; truong: người chia khách; het: thấy khách của người khác."""
    ql = {r[0] for r in db.execute("SELECT id FROM users WHERE role='quanly'")}  # quản lý có đủ mọi quyền nhưng không phải người trực tin nhắn
    return {'sale': [i for i in ng.co('tin-nhan', 'nhan_khach') if i not in ql], 'truong': ng.co('tin-nhan', 'khach_giao'), 'het': ng.co('tin-nhan', 'xem_het')}


def dang_cho(db, ng):
    """Kèm trong GET /noi-bo/bao-tin: {sale, truong, het, ds: [[mã hội thoại, chờ từ, người phụ trách hoặc None]]}."""
    ds = db.execute(f'SELECT h.id,{CHO_TU},{PHU_TRACH} FROM {ch.TU} WHERE {DANG_CHO} ORDER BY h.khach_luc DESC LIMIT ?', (cong_ngay(hom_nay(), -NGAY), TOI_DA))
    return nguoi(db, ng) | {'ds': [list(r) for r in ds]}


def luot(db, tu, den):
    """[[mã hội thoại, khách chờ từ, lúc người cửa hàng trả lời hoặc '', lúc bấm Xong hoặc '']] của các lượt bắt đầu chờ từ tu tới den.
    Một lượt: từ tin đầu tiên khách chờ tới tin đầu tiên người của cửa hàng trả lời. Tin tự động không tính là trả lời."""
    kq, hoi, cho, xong = [], None, '', ''

    def dong(tra=''):
        if cho and cho[:10] <= den:
            kq.append([hoi, cho, tra, xong if not tra and xong >= cho else ''])
    for h, luc, ben, x in db.execute("""SELECT m.hoi_id,m.luc,m.ben,h.xong_luc FROM chat_tin m JOIN chat_hoi h ON h.id=m.hoi_id
            WHERE h.loai='INBOX' AND m.luc>=? AND m.luc<? AND m.ben IN('khach','shop') ORDER BY m.hoi_id,m.luc,m.id""", (tu, cong_ngay(den, NGAY + 1))):
        if h != hoi:
            dong()
            hoi, cho, xong = h, '', x
        if ben == 'shop':
            dong('' if cho and cho <= xong < luc else luc)  # đã bấm Xong trước đó: tin này là nhắn thêm, không phải trả lời muộn
            cho = ''
        elif cho and cho <= xong < luc:  # đã bấm Xong, khách nhắn tiếp: lượt mới
            dong()
            cho = luc
        else:
            cho = cho or luc
    dong()
    return kq[:LUOT_MAX]


# ---------- Gợi ý giao cho ai: chỉ gợi ý, người bấm mới giao ----------
def _tai(db):
    """{mã người: (khách đang chờ, khách nhắn hôm nay)} đang phụ trách."""
    return {r[0]: (r[1], r[2]) for r in db.execute(f"""SELECT {PHU_TRACH} u,COALESCE(SUM(h.cho_tu<>'' AND {ch.CHUA_XONG}),0),COALESCE(SUM(h.khach_luc>=?),0)
        FROM {ch.TU} WHERE h.loai='INBOX' AND h.khach_luc>=? GROUP BY 1""", (hom_nay(), cong_ngay(hom_nay(), -NGAY))) if r[0]}


def goi_y(n, duoc, tai):
    """n khách lần lượt cho ai: người đang giữ ít khách chờ nhất, bằng nhau thì người nhận ít khách hơn hôm nay. Không ai trong ca thì toàn None."""
    con, kq = {u: list(tai.get(u, (0, 0))) for u in duoc}, []
    for _ in range(n):
        u = min(con, key=lambda i: (*con[i], i), default=None)
        kq.append(u)
        if u:
            con[u] = [con[u][0] + 1, con[u][1] + 1]
    return kq


def chua_ai(db, ng, ca, trang=1):
    """Khách đang chờ mà chưa ai phụ trách, chờ lâu nhất trước, kèm người nên giao. ca: mã những người đang trong ca."""
    dk, a = f'{DANG_CHO} AND {PHU_TRACH} IS NULL', (cong_ngay(hom_nay(), -NGAY),)
    tong = db.execute(f'SELECT COUNT(*) FROM {ch.TU} WHERE {dk}', a).fetchone()[0]
    trang = min(trang, max(1, -(-tong // MOI_TRANG)))
    ds = rows(db.execute(f'SELECT h.id,h.ten,h.trich,h.muc,{CHO_TU} cho_tu FROM {ch.TU} WHERE {dk} ORDER BY 5,h.id LIMIT ? OFFSET ?', (*a, MOI_TRANG, (trang - 1) * MOI_TRANG)))
    sale, tai = nguoi(db, ng)['sale'], _tai(db)
    for r, u in zip(ds, goi_y(len(ds), [i for i in sale if i in ca], tai)):
        r['goi_y'] = u
    return {'ds': ds, 'tong': tong, 'trang': trang, 'moi': MOI_TRANG, 'nguoi': [{'id': i, 'ca': i in ca, 'cho': tai.get(i, (0, 0))[0], 'nay': tai.get(i, (0, 0))[1]} for i in sale]}


def giao(db, ng, boi, hid, uid):
    """Trưởng nhóm bấm giao một khách chưa ai phụ trách. Có người nhận trước rồi thì báo lại, không giành."""
    uid = doc_int(uid, 'Nhân viên')
    if uid not in nguoi(db, ng)['sale']:
        raise Loi('Người này không nhận khách nhắn tin')
    h = one(db.execute(f'SELECT h.id,{PHU_TRACH} ai FROM {ch.TU} WHERE h.id=?', (hid,)))
    if not h:
        raise Loi('Không tìm thấy hội thoại này', 404)
    if h['ai']:
        raise Loi('Khách này vừa có người nhận rồi', 409)
    db.execute('UPDATE chat_hoi SET nhan=? WHERE id=?', (uid, hid))
    nhat_ky(db, boi, 'Giao khách nhắn tin', one(db.execute('SELECT name FROM users WHERE id=?', (uid,)))['name'])
    ch.doi()
    return {'ok': True}
