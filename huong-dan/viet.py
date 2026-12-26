"""Đổi bài viết (chữ thường, vài ký hiệu) thành HTML. Chỉ hiểu đúng các kiểu ghi trong DOC.md, mọi chữ khác đều được bọc an toàn."""
import html
import re
import unicodedata

KHUNG = {'vi-du': 'Ví dụ', 'luu-y': 'Lưu ý', 'do': 'Biết là làm đúng khi', 'quan-ly': 'Dành cho quản lý'}


def khoa(chu):
    s = unicodedata.normalize('NFD', chu.lower().replace('đ', 'd'))
    return re.sub(r'[^a-z0-9]+', '-', ''.join(c for c in s if not unicodedata.combining(c))).strip('-')


def dong(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'\[\[(.+?)\]\]', r'<b class="nut">\1</b>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    return re.sub(r'\[([^\]]+)\]\(([\w-]+)\)', r'<a href="\2.html">\1</a>', s)


def _bang(ds):
    o = [[dong(x.strip()) for x in d.strip().strip('|').split('|')] for d in ds]
    dau, than = o[0], o[2:]
    # data-ten: trên điện thoại mỗi dòng thành một thẻ, ô nào cũng còn tên cột
    return '<div class="bang"><table><thead><tr>' + ''.join(f'<th>{x}</th>' for x in dau) + '</tr></thead><tbody>' + ''.join(
        '<tr>' + ''.join(f'<td data-ten="{html.escape(re.sub(r"<[^>]+>", "", dau[i]))}">{x}</td>' for i, x in enumerate(d)) + '</tr>' for d in than) + '</tbody></table></div>'


def html_cua(chu):
    ra, ds, i = [], chu.strip().split('\n'), 0

    def gom(mau):
        nonlocal i
        kq = []
        while i < len(ds) and re.match(mau, ds[i]):
            kq.append(re.sub(mau, '', ds[i], count=1))
            i += 1
        return kq
    while i < len(ds):
        d = ds[i]
        if not d.strip():
            i += 1
        elif d.startswith(':::'):
            ten, i, trong = d[3:].strip(), i + 1, []
            while i < len(ds) and ds[i].strip() != ':::':
                trong.append(ds[i])
                i += 1
            i += 1
            if ten == 'luong':  # dòng việc: mỗi dòng một chặng, "Tên | giải thích"
                ra.append('<ol class="luong">' + ''.join('<li><b>{}</b><span>{}</span></li>'.format(*(dong(x.strip()) for x in (t + '|').split('|')[:2])) for t in trong if t.strip()) + '</ol>')
            elif ten in KHUNG:
                ra.append(f'<aside class="o {ten}"><p class="o-ten">{KHUNG[ten]}</p>{html_cua(chr(10).join(trong))}</aside>')
            else:
                raise ValueError(f'không có khung :::{ten}')
        elif d.startswith('### '):
            ra.append(f'<h3>{dong(d[4:])}</h3>')
            i += 1
        elif d.startswith('## '):
            ra.append(f'<h2 id="{khoa(d[3:])}">{dong(d[3:])}</h2>')
            i += 1
        elif d.startswith('|'):
            b = []
            while i < len(ds) and ds[i].startswith('|'):
                b.append(ds[i])
                i += 1
            ra.append(_bang(b))
        elif d.startswith('- '):
            ra.append('<ul>' + ''.join(f'<li>{dong(x)}</li>' for x in gom(r'- ')) + '</ul>')
        elif re.match(r'\d+\. ', d):
            ra.append('<ol>' + ''.join(f'<li>{dong(x)}</li>' for x in gom(r'\d+\. ')) + '</ol>')
        else:
            doan = []
            while i < len(ds) and ds[i].strip() and not re.match(r':::|#|\||- |\d+\. ', ds[i]):
                doan.append(ds[i].strip())
                i += 1
            ra.append(f'<p>{dong(" ".join(doan))}</p>')
    return '\n'.join(ra)
