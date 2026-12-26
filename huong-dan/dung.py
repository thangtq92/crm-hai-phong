"""Dựng tài liệu hướng dẫn thành trang tĩnh, và nhắc bài nào phải soát lại khi phần mềm đổi. Cách viết bài: DOC.md.

python -X utf8 -B huong-dan/dung.py            dựng ra/cong-khai (chỉ phần chung) và ra/noi-bo (thêm bài riêng từng dự án, bài đang soạn)
python -X utf8 -B huong-dan/dung.py soat       bài nào dựa vào tệp đã đổi kể từ lần soát trước
python -X utf8 -B huong-dan/dung.py xong <bài...|tat-ca>   ghi nhận đã soát, sau khi đọc lại bài
"""
import hashlib
import html
import json
import os
import re
import shutil
import sys

import doc_ma
import viet

DAY = os.path.dirname(os.path.abspath(__file__))
GOC = os.path.dirname(DAY)
RA, SO = os.path.join(DAY, 'ra'), os.path.join(DAY, 'da-soat.json')
AI = {'sale': 'Nhân viên sale', 'cskh': 'Chăm sóc khách', 'truong_nhom': 'Trưởng nhóm', 'quanly': 'Quản lý', 'giam_doc': 'Giám đốc', 'marketing': 'Marketing', 'moi_nguoi': 'Mọi nhân viên'}
# Thứ không bao giờ được ra trang công khai, kể cả khi viết nhầm
CAM = ((r'\b\d{1,3}(?:\.\d{1,3}){3}\b', 'địa chỉ máy chủ'), (r'(?i)haiphongglobal|localhost|\b[\w.-]+@[\w-]+\.\w+', 'tên miền, email nội bộ'), (r'(?i)[A-Z]:\\|/opt/|/var/|/root', 'đường dẫn trên máy'),
       (r'(?i)mật khẩu\s*(là|:)|\btoken\b|\bapi key\b', 'mật khẩu, khóa'), (r'(?i)hồi quy', 'tên cũ, nay là Chăm lại khách hàng'), (r'\b0(?!9000001)\d{9}\b', 'số điện thoại (bài mẫu chỉ dùng 0900000 1xx)'))


class Sai(Exception):
    pass


def doc(tep):
    with open(tep, encoding='utf-8') as f:
        return f.read()


def nap():
    """(cấu hình, {mã bài: bài}). Bài nào khai sai thì dừng ngay, nói rõ sai gì."""
    ch, bai, loi = json.loads(doc(os.path.join(DAY, 'muc-luc.json'))), {}, []
    man = doc_ma.cac_man(GOC)
    for d, _, ten in os.walk(os.path.join(DAY, 'bai')):
        for t in sorted(x for x in ten if x.endswith('.md')):
            ma, dau, than = t[:-3], {}, doc(os.path.join(d, t))
            m = re.match(r'---\n(.*?)\n---\n', than, re.S)
            if not m:
                loi.append(f'{ma}: thiếu phần khai ở đầu')
                continue
            for dong in m[1].splitlines():
                k, _, v = dong.partition(':')
                dau[k.strip()] = v.strip()
            b = dict(ma=ma, chu=than[m.end():], pham_vi=os.path.basename(d), **{k: dau.get(k, '') for k in ('ten', 'hoi', 'tom', 'tt')},
                     **{k: [x.strip() for x in dau.get(k, '').split(',') if x.strip()] for k in ('ai', 'man', 'tep', 'tiep')})
            loi += [f'{ma}: chưa khai {k}' for k in ('ten', 'hoi', 'tom', 'ai', 'tep') if not b[k]]
            loi += [f'{ma}: không có màn {x}' for x in b['man'] if x not in man] + [f'{ma}: không có vai trò {x}' for x in b['ai'] if x not in AI]
            loi += [f'{ma}: không có tệp {x}' for x in b['tep'] if not os.path.isfile(os.path.join(GOC, x))]
            b['man'] = [(x, man.get(x)) for x in b['man']]
            if ma in bai:
                loi.append(f'{ma}: trùng tên bài')
            bai[ma] = b
    co = [x for c in ch['chuong'] for x in c['bai']]
    loi += [f'mục lục: không có bài {x}' for x in co if x not in bai] + [f'{x}: chưa có trong mục lục' for x in bai if x not in co] + [f'{b["ma"]}: đọc tiếp trỏ tới bài không có: {x}' for b in bai.values() for x in b['tiep'] if x not in bai]
    if loi:
        raise Sai('\n'.join(loi))
    return ch, bai


def soan(b, bai, loi):
    """HTML của một bài. Số {{...}} đọc từ mã, tên nút [[...]] phải có thật trong các tệp bài đã khai."""
    chu_man = '\n'.join(doc(os.path.join(GOC, t)) for t in b['tep']) + '\n'.join(t for _, t in b['man'])

    def so(m):
        try:
            return doc_ma.gia_tri(GOC, m[1].strip())
        except (KeyError, IndexError, OSError, ValueError) as e:
            loi.append(f'{b["ma"]}: không đọc được {m[0]} ({e})')
            return '?'
    chu = re.sub(r'\{\{(.+?)\}\}', so, b['chu'])
    loi.extend(f'{b["ma"]}: phần mềm không còn chữ "{x}" trong các tệp đã khai' for x in dict.fromkeys(re.findall(r'\[\[(.+?)\]\]', chu)) if x not in chu_man)
    loi.extend(f'{b["ma"]}: liên kết tới bài không có: {x}' for x in re.findall(r'\]\(([\w-]+)\)', chu) if x not in bai)
    return viet.html_cua(chu)


# ---------- Dựng ----------
def trang(ch, ten, tom, than, duong, lop=''):
    """Khung một trang. Chưa có địa chỉ công khai thì mọi trang đều báo máy tìm kiếm đừng ghi lại."""
    goc = ch['dia_chi'].rstrip('/')
    e = html.escape
    dau = f'<link rel="canonical" href="{e(goc)}/{duong}">' if goc else '<meta name="robots" content="noindex,nofollow">'
    return f'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(ten)}</title><meta name="description" content="{e(tom)}">{dau}
<meta property="og:title" content="{e(ten)}"><meta property="og:description" content="{e(tom)}"><meta name="theme-color" content="#eef4fc">
<link rel="icon" href="bieu-tuong.png"><link rel="stylesheet" href="{ch['_css']}"></head>
<body class="{lop}"><a class="nhay" href="#noi-dung">Tới nội dung</a>
<header class="dau"><a class="hieu" href="index.html"><img src="logo.png" alt="Hải Phong Global" width="112" height="42"><span>{e(ch['ten'])}</span></a>
<form class="tim" role="search"><input type="search" placeholder="Tìm: khách không nghe máy, đơn hoàn…" aria-label="Tìm bài" autocomplete="off"><div class="tim-ra" hidden></div></form></header>
{than}
<footer class="chan">{e(ch['chan'])}</footer><script src="{ch['_js']}" defer></script></body></html>'''


def muc_ben(ch, bai, co, nay=''):
    nhom = ''.join(f'<li><b>{html.escape(c["ten"])}</b><ul>' + ''.join(f'<li><a href="{x}.html"{" aria-current=page" if x == nay else ""}>{html.escape(bai[x]["ten"])}</a></li>' for x in c['bai'] if x in co) + '</ul></li>'
                   for c in ch['chuong'] if any(x in co for x in c['bai']))
    return f'<nav class="ben" aria-label="Mục lục"><details open><summary>Mục lục</summary><ul>{nhom}</ul></details></nav>'


def trang_bai(ch, bai, co, b, than):
    e, thu = html.escape, [x for c in ch['chuong'] for x in c['bai'] if x in co]
    i, chuong = thu.index(b['ma']), next(c['ten'] for c in ch['chuong'] if b['ma'] in c['bai'])
    muc = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', than)
    tiep = [x for x in b['tiep'] if x in co] or thu[i + 1:i + 2]
    o_man = f'<div><dt>Làm ở màn</dt><dd>{", ".join(e(t) for _, t in b["man"])}</dd></div>' if b['man'] else ''
    return trang(ch, f'{b["ten"]} · {ch["ten"]}', b['tom'], f'''<div class="khung">{muc_ben(ch, bai, co, b['ma'])}<main id="noi-dung"><p class="duong"><a href="index.html">Trang đầu</a> / {e(chuong)}</p>
<h1>{e(b['ten'])}</h1><p class="hoi">{e(b['hoi'])}</p><p class="tom">{e(b['tom'])}</p>{'<p class="nhap">Bài đang soạn, chưa công khai.</p>' if b['tt'] == 'nhap' else ''}
<dl class="cho-ai"><div><dt>Dành cho</dt><dd>{", ".join(AI[x] for x in b['ai'])}</dd></div>{o_man}</dl>
{'<nav class="trong" aria-label="Trong bài"><ul>' + ''.join(f'<li><a href="#{k}">{t}</a></li>' for k, t in muc) + '</ul></nav>' if len(muc) > 2 else ''}
<article>{than}</article>{'<section class="tiep"><h2>Đọc tiếp</h2>' + ''.join(f'<a href="{x}.html"><b>{e(bai[x]["ten"])}</b><span>{e(bai[x]["hoi"])}</span></a>' for x in tiep) + '</section>' if tiep else ''}</main></div>''', b['ma'] + '.html', 'bai')


def trang_dau(ch, bai, co):
    e = html.escape
    khoi = ''.join(f'<section class="chuong m{i % 6}"><div><h2>{e(c["ten"])}</h2><p>{e(c["tom"])}</p></div><ul>' + ''.join(f'<li><a href="{x}.html"><b>{e(bai[x]["hoi"])}</b><span>{e(bai[x]["ten"])}</span></a></li>' for x in c['bai'] if x in co) + '</ul></section>'
                   for i, c in enumerate(ch['chuong']) if any(x in co for x in c['bai']))
    vai = ''.join(f'<li><b>{e(AI[k])}</b>' + ' '.join(f'<a href="{x}.html">{e(bai[x]["ten"])}</a>' for x in ds if x in co) + '</li>' for k, ds in ch['bat_dau'].items())
    return trang(ch, ch['ten'], ch['tom'], f'<main id="noi-dung" class="nha"><section class="mo"><h1>{e(ch["cau_dau"])}</h1><p>{e(ch["tom"])}</p></section>{khoi}<section class="vai"><h2>Người mới bắt đầu từ đâu</h2><ul>{vai}</ul></section></main>', '', 'dau-trang')


def mot_ban(ten, ch, bai, co, than, loi):
    ra = os.path.join(RA, ten)
    shutil.rmtree(ra, ignore_errors=True)
    os.makedirs(ra)
    ch = dict(ch)
    for k, f in (('_css', 'mau/trang.css'), ('_js', 'mau/trang.js')):  # tên tệp mang dấu nội dung nên trình duyệt nhớ được mãi
        s = doc(os.path.join(DAY, f))
        ch[k] = f'{"trang"}-{hashlib.sha256(s.encode()).hexdigest()[:8]}{os.path.splitext(f)[1]}'
        viet_ra(ra, ch[k], s)
    for a, b in (('logo.png', 'logo.png'), ('icon-192.png', 'bieu-tuong.png')):
        shutil.copyfile(os.path.join(GOC, 'loi', 'web', 'img', a), os.path.join(ra, b))
    tep = {'index.html': trang_dau(ch, bai, co), **{x + '.html': trang_bai(ch, bai, co, bai[x], than[x]) for x in co}}
    tep['tim.json'] = json.dumps([[x, bai[x]['ten'], bai[x]['hoi'], re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(than[x])))[:6000]] for x in co], ensure_ascii=False)
    if ch['dia_chi']:
        g = ch['dia_chi'].rstrip('/')
        tep['sitemap.xml'] = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{g}/{x}</loc></url>' for x in ('', *(c + '.html' for c in co))) + '</urlset>'
    tep['robots.txt'] = f"User-agent: *\n{'Allow: /' if ch['dia_chi'] else 'Disallow: /'}\n"
    for t, s in tep.items():
        if ten == 'cong-khai':
            thay = re.sub(r'https?://[^\s"<]+', '', s) if t in ('sitemap.xml', 'index.html') or t.endswith('.html') else s
            loi += [f'{t}: có {n} ({m[0][:40]})' for mau, n in CAM for m in [re.search(mau, thay)] if m]
        viet_ra(ra, t, s)
    return len(co), sum(os.path.getsize(os.path.join(ra, f)) for f in os.listdir(ra))


def viet_ra(ra, t, s):
    with open(os.path.join(ra, t), 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)


def dung():
    ch, bai = nap()
    loi = []
    than = {x: soan(b, bai, loi) for x, b in bai.items()}
    thu = [x for c in ch['chuong'] for x in c['bai']]
    chung = [x for x in thu if bai[x]['pham_vi'] == 'chung' and bai[x]['tt'] != 'nhap']
    kq = [(t, *mot_ban(t, ch, bai, co, than, loi)) for t, co in (('cong-khai', chung), ('noi-bo', thu))]
    if loi:
        raise Sai('\n'.join(loi))
    for t, n, cb in kq:
        print(f'{t}: {n} bài, {cb // 1024} KB')


# ---------- Soát ----------
def dau_tep(t):
    with open(os.path.join(GOC, t), 'rb') as f:
        return hashlib.sha256(f.read().replace(b'\r\n', b'\n')).hexdigest()[:12]


def can_soat():
    """{bài: [tệp đã đổi]} kể từ lần soát trước."""
    _, bai = nap()
    cu = json.loads(doc(SO)) if os.path.isfile(SO) else {}
    kq = {x: [t for t in b['tep'] if cu.get(x, {}).get(t) != dau_tep(t)] for x, b in bai.items()}
    return {x: t for x, t in kq.items() if t}


def xong(ds):
    _, bai = nap()
    cu = json.loads(doc(SO)) if os.path.isfile(SO) else {}
    la = [x for x in ds if x not in bai and x != 'tat-ca']
    if la:
        raise Sai('không có bài ' + ', '.join(la))
    moi = {x: {t: dau_tep(t) for t in b['tep']} if x in ds or 'tat-ca' in ds else cu.get(x, {}) for x, b in sorted(bai.items())}
    viet_ra(DAY, 'da-soat.json', json.dumps(moi, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    try:
        lenh = sys.argv[1] if len(sys.argv) > 1 else 'dung'
        if lenh == 'soat':
            ds = can_soat()
            print('Tài liệu: không bài nào phải soát' if not ds else f'Tài liệu: {len(ds)} bài cần soát lại\n' + '\n'.join(f'  {x}: {", ".join(t)}' for x, t in ds.items()))
        elif lenh == 'xong' and sys.argv[2:]:
            dung()  # số, tên nút phải khớp đã, rồi mới ghi nhận
            xong(sys.argv[2:])
        elif lenh == 'dung':
            dung()
        else:
            raise Sai('lệnh: dung | soat | xong <bài...|tat-ca>')
    except Sai as e:
        sys.exit(f'CHƯA ĐẠT\n{e}')
