"""Mật khẩu dễ đoán: chặn lúc đặt mới. Mật khẩu đang dùng không bị đụng tới, ai đang dùng loại này vẫn vào được cho tới lần đổi sau."""
import re
import unicodedata

# Phần chữ của những mật khẩu bị thử đầu tiên; số và dấu thêm ở đầu, ở cuối không làm nó khó đoán hơn
PHO_BIEN = set('''password passw0rd p@ssw0rd p@ssword pass matkhau matkhaumoi matkhaucuatoi qwerty qwertyuiop qwerty123 asdfgh asdfghjkl zxcvbnm qazwsx qazwsxedc 1q2w3e4r 1qaz2wsx
abc abcd abcdef abcdefgh abcabc aabbcc admin administrator quantri quanly root user test demo guest login welcome xinchao iloveyou anhyeuem emyeuanh yeuanh yeuem vietnam hanoi saigon haiphong
haiphongglobal crm crmhaiphong ancung msmile thezela vinalift eia monkey dragon football sunshine princess letmein changeme default secret nhanvien sale cskh ketoan'''.split())
DAY = ('01234567890123456789', '98765432109876543210', 'abcdefghijklmnopqrstuvwxyz', 'qwertyuiop', 'asdfghjkl', 'zxcvbnm')


def _gon(v):
    v = unicodedata.normalize('NFD', str(v).lower().replace('đ', 'd'))
    return ''.join(c for c in v if not unicodedata.combining(c) and not c.isspace())


def _loi(v):
    """Bỏ số và dấu ở hai đầu, bỏ dấu nối ở giữa: 'Mat-Khau@2026' còn 'matkhau'."""
    return re.sub(r'[-_.]', '', re.sub(r'^[\W\d_]+|[\W\d_]+$', '', v))


def ly_do(mk, *ten):
    """Câu báo vì sao dễ đoán, rỗng là dùng được. ten: tên đăng nhập, tên người của tài khoản này."""
    v = _gon(mk)
    loi = _loi(v)
    if len(set(v)) <= 2 or any(v in d for d in DAY) or any(len(v) % n == 0 and v == v[:n] * (len(v) // n) for n in (2, 3, 4)):
        return 'Mật khẩu lặp hoặc theo dãy nên rất dễ đoán. Hãy ghép vài từ không liên quan với nhau'
    if v.isdigit() and len(v) < 12:
        return 'Mật khẩu toàn số giống số điện thoại, ngày sinh nên dễ đoán. Hãy thêm chữ'
    if v in PHO_BIEN or loi in PHO_BIEN:
        return 'Mật khẩu này nằm trong nhóm bị thử đầu tiên khi dò. Hãy ghép vài từ không liên quan với nhau'
    for t in ten:
        t = _gon(t or '')
        for c in {t, t.split('@')[0]}:
            c = re.sub(r'[^a-z0-9]', '', c)
            if len(c) >= 3 and (re.sub(r'[^a-z0-9]', '', v) == c or loi == _loi(c) != ''):
                return 'Mật khẩu trùng tên nên dễ đoán. Hãy chọn mật khẩu khác'
    return ''
