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


GHI_HINH = '<p class="ghi-hinh">Hình chụp từ dữ liệu minh họa, không phải số thật của công ty.</p>'


def _hinh(dau, trong, hinh):
    """Ảnh màn hình có số: ':::hinh <ảnh> <tên ảnh>', mỗi dòng 'mã điểm | tên | giải thích'. Số tự đánh theo thứ tự dòng."""
    ten, _, chu = dau.strip().partition(' ')
    a = hinh(ten)  # {tep, rong, cao, may, diem}
    ds = [[x.strip() for x in (t + '||').split('|')[:3]] for t in trong if t.strip()]
    la = [d[0] for d in ds if d[0] not in a['diem']]
    if la:
        raise ValueError(f'ảnh {ten} không có điểm {", ".join(la)}')
    if not chu or not ds:
        raise ValueError(f'ảnh {ten} thiếu tên ảnh hoặc chưa có điểm nào')
    khung = {k: f' data-khung="{" ".join(map(str, v))}"' for k, v in a.get('khung', {}).items()}  # ô thật của điểm lúc chụp, ảnh chụp trước đó chưa có
    so = ''.join(f'<i style="left:{a["diem"][k][0]}%;top:{a["diem"][k][1]}%"{khung.get(k, "")}>{i}</i>' for i, (k, *_) in enumerate(ds, 1))
    return (f'<figure class="hinh {a["may"]}"><figcaption>{dong(chu)}</figcaption><a class="khung-hinh" href="{a["tep"]}" target="_blank" title="Bấm để phóng to"><img src="{a["tep"]}" alt="{html.escape(chu)}" width="{a["rong"]}" height="{a["cao"]}" loading="lazy">{so}</a>'
            '<ol class="cham">' + ''.join(f'<li><b>{dong(t)}</b>{f"<span>{dong(g)}</span>" if g else ""}</li>' for _, t, g in ds) + f'</ol>{GHI_HINH}</figure>')


def html_cua(chu, hinh=None):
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
            elif ten.startswith('hinh '):
                ra.append(_hinh(ten[5:], trong, hinh))
            elif ten in KHUNG:
                ra.append(f'<aside class="o {ten}"><p class="o-ten">{KHUNG[ten]}</p>{html_cua(chr(10).join(trong), hinh)}</aside>')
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
