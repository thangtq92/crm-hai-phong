"""Lịch sử Golive: đọc LICH-SU-GOLIVE.md thành từng bản cho màn Sức khỏe hệ thống. Chỉ Chủ hệ thống xem.

Tệp được ghi sau khi bản mới đã lên, nên gói mã không mang theo được: ban-cat/viec.py gửi riêng tệp này vào thư mục dữ liệu ngay sau mỗi lần lên.
Chạy trên máy phát triển thì đọc thẳng tệp trong kho mã."""
import os
import re

from . import nen
from .nen import route

# Dòng dành cho người vận hành (đường dẫn, gói, địa chỉ máy) không đưa ra màn
KY_THUAT = re.compile(r'/(?:root|opt|tmp|var|etc)/|\.tgz|\bssh\b|\d{1,3}(?:\.\d{1,3}){3}|len\.sh|\.(?:py|json)\b', re.I)
NHOM = (('cập nhật', 'moi'), ('đã sửa', 'sua'), ('lỗi phát hiện', 'ton'), ('chưa đổi', 'ton'), ('nguy cơ', 'nguy'))


def _nhom(ten):
    t = ten.strip().lower()
    return next((n for dau, n in NHOM if t.startswith(dau)), '')


# Phần khai người nhận ở cuối dòng, chỉ ban_len.py dùng
KHAI = re.compile(r'\s*\[màn:[^\[\]]*\]\s*$', re.I)


def doc_chu(chu, khai=False):
    """[{so, luc, tom, moi, sua, ton, nguy}] bản mới nhất trước. khai: giữ phần [màn: ...] ở cuối dòng."""
    tom = {(m[1], m[2].strip()): m[3].strip() for m in re.finditer(r'(?m)^\| \**(\d+\.\d+)[^|]*\| ([^|]+)\| ([^|]+)\|', chu)}
    kq = []
    for m in re.finditer(r'(?ms)^## (\d+\.\d+), ([^\n]+)\n(.*?)(?=^## |^---\s*$|\Z)', chu):
        b = {'so': m[1], 'luc': m[2].strip(), 'tom': tom.get((m[1], m[2].strip()), ''), 'moi': [], 'sua': [], 'ton': [], 'nguy': []}
        dang = 'moi'
        for d in m[3].splitlines():
            y = re.match(r'(?:[-*]|\d+\.)\s+(.*)', d)
            t, n = (y[1] if y else d.strip()), dang
            if td := re.match(r'\*\*([^*]+?):?\*\*:?\s*(.*)', t):
                n = _nhom(td[1])
                if not y:
                    dang = n
                    continue
                if n:
                    t = td[2]
                else:
                    n = dang
            if not y or not n or KY_THUAT.search(t):
                continue
            goc, t = t, re.sub(r'\*\*|`', '', KHAI.sub('', t)).strip()  # lọc trên chữ đã bỏ phần khai: hai cách đọc luôn cùng vị trí dòng
            if t and t.lower().rstrip('.') not in ('không có', 'không', 'chưa có') and not t.lower().startswith(('không có lỗi', 'không có tính năng')):
                t = re.sub(r'\*\*|`', '', goc).strip() if khai else t
                b[n].append(t[0].upper() + t[1:])
        kq.append(b)
    return kq


def lan_dau(ds):
    """[{moi: [vị trí dòng], sua: [...]}] cùng thứ tự với ds (mới nhất trước): dòng nào ở bản này là lần đầu có mặt.
    Ghi chú một bản thường chép lại dòng của các bản trước, cộng thẳng thì một việc bị đếm nhiều lần. Lỗi chưa sửa và lưu ý không cần hàm này: chỉ danh sách của bản đang chạy là còn đúng."""
    da, kq = set(), []
    for b in reversed(ds):
        o = {}
        for k in ('moi', 'sua'):
            o[k] = []
            for i, t in enumerate(b[k]):
                dau = (k, khoa(t))
                if dau not in da:
                    da.add(dau)
                    o[k].append(i)
        kq.append(o)
    return kq[::-1]


def khoa(t):
    """Hai dòng ghi chú là một việc khi chữ giống nhau, không kể hoa thường, khoảng trắng, dấu chấm cuối."""
    return ' '.join(t.lower().split()).rstrip('.')


def tom_gon(t):
    """Tên ngắn của một bản: bỏ đoạn '; kèm 11.6 ...' liệt kê các bản gộp chung."""
    t = re.split(r'[;,]\s*kèm\b', t or '', maxsplit=1)[0].strip()
    return t[:1].upper() + t[1:]


def tep_nguon():
    return next((p for p in (os.path.join(nen.DU_LIEU, 'trung-tam', 'lich-su-golive.md'), os.path.join(nen.GOC, 'LICH-SU-GOLIVE.md')) if os.path.isfile(p)), '')


@route('GET', '/tt/api/golive', vai=('chu',))
def xem(x):
    """-> {ds: [bản như doc_chu, thêm dau: {moi, sua} là vị trí các dòng lần đầu có mặt, link: {moi, sua} là {vị trí dòng: [{ten, duong}]} màn mở được]} mới nhất trước."""
    p = tep_nguon()
    if not p:
        return {'ds': []}
    from . import ban_len  # ban_len cần tệp này trước
    with open(p, encoding='utf-8') as f:
        chu = f.read()
    ds, khai = doc_chu(chu), doc_chu(chu, khai=True)
    dau = lan_dau(ds)
    lk = ban_len.lien_ket(x.user, [b[k][i] for b, o in zip(khai, dau) for k in o for i in o[k]])
    link = [{k: {i: v['mo'] for i in o[k] if (v := lk.get(b[k][i])) and v['mo']} for k in o} for b, o in zip(khai, dau)]
    return {'ds': [b | {'dau': o, 'link': n, 'tom': tom_gon(b['tom'])} for b, o, n in zip(ds, dau, link)]}
