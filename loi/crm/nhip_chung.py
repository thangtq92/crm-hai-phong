"""Một nhịp hỏi chung cho cả trang đang mở, thay ba đường hỏi lặp cũ (nhip, viec/dem, chat/dem): có số mới chưa, có bản mới chưa, số trên thanh bên, khách cần làm.

Màn nào có số cần hỏi đều thì khai một dòng ở PHAN, quyền lấy theo đường gốc. Bảng mà phần đó đọc chưa đổi thì lấy lại kết quả lượt trước, không hỏi dữ liệu.
Câu trả lời y như lượt trước thì server.py trả 304, không gửi lại nội dung."""
import hashlib
import time

from . import core, giao_dien, sao_luu

# Bảng ghi liên tục nhưng không màn nào phải vẽ lại vì nó: nhật ký, phiên, kết quả tự kiểm số, tin nhắn (phần chat có số riêng ở dưới)
ON = ('nhat_ky', 'sessions', 'kiem_', 'chat_', 'nguon_chay')
KHUC = 300  # giây: phần có điều kiện theo giờ (khách nhắn trong 14 ngày, lời báo trong 24 giờ) tính lại ít nhất ngần này một lần
PHAN = {'viec': '/api/viec/dem', 'chat': '/api/chat/dem'}  # tên phần -> đường gốc; dự án không có đường đó thì không có phần này


def dau_so(db):
    """Dấu của dữ liệu màn hình đang xem. Đổi khi có ai ghi vào bảng thật sự hiện ra màn."""
    so = core._so_bang(db)
    return hashlib.blake2b(repr(sorted((b, n) for b, n in so.items() if not b.startswith(ON))).encode(), digest_size=6).hexdigest()


def tong(x):
    khoa = x.user['id'], x.user['role'], frozenset(x.user.get('quyen') or ()), core.hom_nay(), int(time.time()) // KHUC, sao_luu.loi_gan_nhat
    kq = {'v': dau_so(x.db), 'ban': giao_dien.ban()}
    for ten, duong in PHAN.items():
        fn, quyen, _ = core.ROUTES.get(('GET', duong), (None, None, 0))
        if fn and (not quyen or x.co(*quyen)):
            kq[ten] = core.nho(x.db, 'nhip_' + ten, khoa, lambda fn=fn: fn(x), 60)
    return kq
