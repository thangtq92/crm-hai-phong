"""Đọc vài thẻ ở phần đầu một trang web lạ: tiêu đề, mô tả, ảnh, link RSS. Không dựng cây, không chạy gì trong trang.
Chỉ tìm tới đâu đọc tới đó, mỗi thẻ có trần độ dài, nên trang cố tình viết hỏng cũng không làm máy chủ chậm."""
import html
import re
import unicodedata

THE_DAI, SO_THE = 4000, 400
_BO_MA = re.compile(r'(utf-?8|utf-16(le|be)?|us-ascii|iso-8859-\d{1,2}|windows-125\d|cp125\d|koi8-r|gb2312|gbk|gb18030|big5|euc-(jp|kr)|shift[_-]jis)', re.I)
_TT = re.compile(r'([a-zA-Z][\w:.-]{0,40})\s*=\s*("([^"]*)"|\'([^\']*)\'|([^\s"\'>]+))')


def giai_ma(d, kieu=''):
    """Chữ của trang theo bộ mã nó khai. Bộ mã lạ thì coi là UTF-8."""
    m = re.search(r'charset\s*=\s*["\']?([\w-]{2,20})', kieu, re.I) or re.search(r'charset\s*=\s*["\']?([\w-]{2,20})', d[:3000].decode('latin-1'), re.I)
    return d.decode(m[1] if m and _BO_MA.fullmatch(m[1]) else 'utf-8', 'replace')


def la_trang(d, kieu=''):
    return 'html' in kieu.lower() or bool(re.match(rb'\s*(<!--.{0,500}-->\s*)?<(!doctype\s+html|html)', d[:1000], re.I | re.S))


def the(chu, ten):
    """Thuộc tính của các thẻ <ten ...> theo thứ tự gặp: [{tên: giá trị}]."""
    kq, thuong, i = [], chu.lower(), 0
    if len(thuong) != len(chu):  # vài chữ lạ đổi độ dài khi viết thường
        thuong = chu
    while len(kq) < SO_THE and (i := thuong.find('<' + ten, i)) >= 0:
        doan = chu[i + len(ten) + 1:i + THE_DAI]
        i += len(ten) + 1
        if not doan[:1].isspace():
            continue
        tt, vt = {}, 0
        while m := _TT.search(doan, vt):
            if '>' in doan[vt:m.start()]:
                break
            tt.setdefault(m[1].lower(), html.unescape(next(v for v in m.groups()[2:] if v is not None)))
            vt = m.end()
        kq.append(tt)
    return kq


def tieu_de(chu):
    m = re.search(r'<title\b', chu, re.I)
    if not m:
        return ''
    doan = chu[m.end():m.end() + THE_DAI]
    dau, cuoi = doan.find('>'), re.search(r'</title', doan, re.I)
    return html.unescape(doan[dau + 1:cuoi.start()]) if dau >= 0 and cuoi and cuoi.start() > dau else ''


def sach(s, dai):
    """Một dòng chữ trơn, bỏ ký tự điều khiển và ký tự đảo chiều chữ, cắt gọn. Vẫn là chữ của người lạ: nơi hiện phải thoát HTML."""
    s = unicodedata.normalize('NFC', ' '.join(''.join(c if c.isprintable() else ' ' if c.isspace() else '' for c in str(s)[:THE_DAI]).split()))
    return s if len(s) <= dai else s[:dai - 1].rsplit(' ', 1)[0].rstrip(' ,.;:') + '…'
