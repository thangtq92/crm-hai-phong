"""Trợ lý Văn phòng: Nhắc việc giữa chiều. Ngày làm việc, từ 15:00 tới 16:30, mỗi người nhiều nhất một tin riêng gộp các việc cần xem lại. Chạy bằng luật, không gọi AI.
Tin chỉ có số việc theo từng nhóm: tên việc là chữ tự do, có thể chứa tên khách, nên không chép vào tin. Phần này chỉ đọc, ngoài tin gửi qua thong_bao.bao thì không ghi gì."""
import datetime as dt
import re

from . import nen, thong_bao, tro_ly, viec_chat
from . import ns_nen as N

TU, DEN = '15:00', '16:30'
NHIP = 300     # giây giữa hai lần soi. Soi lại trong khung để người đang tạm dừng quay lại vẫn được nhắc
VUA_NHAC = 2   # giờ: chuông vừa báo việc nào trong ngần này thì không nhắc lại việc đó
_VIEC, _TIN = re.compile(r'[?&]viec=(\d{1,15})(?:&|$)'), re.compile(r'[?&]tin=(\d{1,15})(?:&|$)')
_lan = [None]


def soi():
    """Vòng nền của thong_bao gọi mỗi phút."""
    luc = N.gio()
    if not TU <= luc.strftime('%H:%M') < DEN or _lan[0] and 0 <= (luc - _lan[0]).total_seconds() < NHIP:
        return
    _lan[0] = luc
    khoa = f'tro-ly:{luc.date()}'  # khóa nằm trong tb_tin nên khởi động lại máy chủ cũng không gửi lần hai
    if not thong_bao.luat()['tro_ly']['bat']:
        return
    # Tin giống hệt nhau (cùng số việc) thì gửi chung một lượt, mỗi người vẫn nhận tin riêng
    nhom = {}
    for i, v in _can_nhac(khoa, luc).items():
        nhom.setdefault(_tin(**v), []).append(i)
    for (tieu, nd, duong, nut), ai in nhom.items():
        thong_bao.bao('tro_ly', ai, tieu, nd, duong, nut, 'Trợ lý', khoa=khoa)


def _can_nhac(khoa, luc):
    """{tài khoản: {'viec': {nhóm: [mã phiếu]}, 'chat': {'tre': n, 'nay': n}}}: người được bật, đang trong ca, hôm nay chưa có tin này và còn việc chưa được chuông nhắc gần đây."""
    ids = tro_ly.duoc_bat([r[0] for r in nen.db().execute('SELECT k.id FROM tai_khoan k WHERE k.hoat_dong=1 AND NOT EXISTS(SELECT 1 FROM tb_tin t WHERE t.tai_khoan_id=k.id AND t.khoa=?)', (khoa,))])
    ids = sorted(i for i, c in tro_ly.ca_nay(ids, luc).items() if c['dang'])
    viec, chat = tro_ly.viec_can(ids, luc.date().isoformat()), tro_ly.chat_can(ids, luc)
    ids = sorted({*viec, *chat})
    if not ids:
        return {}
    phieu, tin = _vua_nhac(ids)
    bot, kq = _chat_vua_nhac(tin, luc), {}
    for i in ids:
        v = {k: [m for m in ds if (i, m) not in phieu] for k, ds in viec.get(i, {}).items()}
        c = {k: n - bot.get((i, k), 0) for k, n in chat.get(i, {}).items()}
        if any(v.values()) or any(c.values()):
            kq[i] = {'viec': v, 'chat': c}
    return kq


def _vua_nhac(ids):
    """Hai tập (tài khoản, mã phiếu) và (tài khoản, mã tin chat) có trong chuông của chính người đó 2 giờ qua. Tin gộp buổi sáng không mang mã việc nên không tính.
    luc đổi khi tin được nhắc lại nên luôn từ lúc gửi trở về sau; so theo đồng hồ máy vì tb_tin ghi theo đồng hồ máy."""
    moc = (dt.datetime.now() - dt.timedelta(hours=VUA_NHAC)).isoformat(timespec='seconds')
    phieu, tin = set(), set()
    for i, duong in nen.db().execute(f"SELECT tai_khoan_id,duong FROM tb_tin WHERE tai_khoan_id IN({_o(ids)}) AND luc>=? AND duong<>''", (*ids, moc)):
        for mau, vao in ((_VIEC, phieu), (_TIN, tin)):
            if m := mau.search(duong):
                vao.add((i, int(m[1])))
    return phieu, tin


def _chat_vua_nhac(tin, luc):
    """{(tài khoản, 'tre' hoặc 'nay'): số việc chat vừa được nhắc}, cùng điều kiện với tro_ly.chat_can để trừ ra cho đúng."""
    if not tin:
        return {}
    gio, ma, kq = luc.strftime('%Y-%m-%dT%H:%M'), sorted({t for _, t in tin}), {}
    for i, t, han in nen.db().execute(f"SELECT w.tk_id,w.tin_id,w.han {viec_chat._TU} WHERE w.xong='' AND w.han<>'' AND w.han<=? AND w.tin_id IN({_o(ma)})", (luc.date().isoformat() + 'T99', *ma)):
        if (i, t) in tin:
            k = i, 'tre' if han < gio else 'nay'
            kq[k] = kq.get(k, 0) + 1
    return kq


def _o(ds):
    return ','.join('?' * len(ds))


def _tin(viec, chat):
    """(tiêu đề, nội dung, đường mở, chữ trên nút). Chỉ có số, không tên việc, không tên người."""
    ten, ma = dict(tro_ly.LOAI_VIEC), [m for ds in viec.values() for m in ds]
    tong = len(ma) + sum(chat.values())
    dong = [f'{len(viec[k])} việc {ten[k]}' for k in ('tre', 'nhan', 'nay') if viec.get(k)]
    if viec.get('kq'):
        # Đã gửi duyệt thì phiếu khóa phần tệp, chỉ còn viết được bình luận
        dong.append(f"{len(viec['kq'])} việc đang chờ duyệt mà chưa thấy rõ kết quả. Bạn ghi thêm vài dòng hoặc dán link vào phần Bình luận của việc để người duyệt xem nhanh hơn")
    dong += [f'{chat[k]} việc trong chat {t}' for k, t in (('tre', 'đã quá giờ hạn'), ('nay', 'tới hạn trong hôm nay')) if chat.get(k)]
    if len(ma) == 1 == tong:
        duong, nut = f'muc-tieu?tab=toi&viec={ma[0]}', 'Mở việc'
    elif ma:
        duong, nut = 'muc-tieu?tab=toi', 'Mở việc của tôi'
    else:
        duong, nut = 'chat-nb?x=viec', 'Mở việc trong chat'
    return f'Bạn có {tong} việc cần xem lại', '\n'.join([*dong, 'Vướng ở đâu thì nhắn người giao sớm để cùng gỡ.']), duong, nut
