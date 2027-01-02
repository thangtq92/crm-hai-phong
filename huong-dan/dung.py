"""Dựng tài liệu hướng dẫn thành trang tĩnh, và nhắc bài nào phải soát lại khi phần mềm đổi. Cách viết bài: DOC.md.

python -X utf8 -B huong-dan/dung.py            dựng ra/cong-khai (chỉ phần chung), ra/trong-crm (như công khai, thêm lối về CRM) và ra/noi-bo (thêm bài riêng từng dự án, bài đang soạn)
python -X utf8 -B huong-dan/dung.py goi <thư mục>   chỉ dựng bản trong CRM vào thư mục đó, chot.py gọi lúc đóng gói
python -X utf8 -B huong-dan/dung.py thu <bài...>   chỉ xét các bài đang viết, dựng vào ra/thu-<bài đầu>, bỏ qua lỗi của bài khác
python -X utf8 -B huong-dan/dung.py soat       bài nào dựa vào tệp đã đổi kể từ lần soát trước
python -X utf8 -B huong-dan/dung.py xong <bài...|tat-ca>   ghi nhận đã soát, sau khi đọc lại bài
python -X utf8 -B huong-dan/dung.py den <số bản>   ghi nhận đã đọc lịch sử Golive tới bản đó, mọi thay đổi người dùng thấy đều đã có bài
"""
import hashlib
import html
import itertools
import json
import os
import re
import shutil
import sys

import bang_quyen
import doc_ma
import viet

DAY = os.path.dirname(os.path.abspath(__file__))
GOC = os.path.dirname(DAY)
RA, SO = os.path.join(DAY, 'ra'), os.path.join(DAY, 'da-soat.json')
BAN = '_ban'  # khóa trong da-soat.json: đã đối chiếu lịch sử Golive tới bản nào
AI = {'sale': 'Nhân viên sale', 'cskh': 'Chăm sóc khách', 'truong_nhom': 'Trưởng nhóm', 'quanly': 'Quản lý', 'giam_doc': 'Giám đốc', 'marketing': 'Marketing', 'moi_nguoi': 'Mọi nhân viên'}
# Bài vận hành: trong CRM chỉ Chủ hệ thống đọc, kể cả khi người khác mở được màn của bài
CHI_CHU = ('suc-khoe-he-thong', 'van-hanh-doi', 'dieu-hanh-mot-man', 'ket-noi-va-khoa', 'giu-ban-sao-du-lieu', 'tai-tron-du-lieu', 'khach-thue-phan-mem', 'so-cuu-khach-thue', 'doi-tac-gioi-thieu')
# Thứ không bao giờ được ra trang công khai, kể cả khi viết nhầm
CAM = ((r'\b\d{1,3}(?:\.\d{1,3}){3}\b', 'địa chỉ máy chủ'), (r'(?i)haiphongglobal|localhost|\b[\w.-]+@[\w-]+\.\w+', 'tên miền, email nội bộ'), (r'(?i)[A-Z]:\\|/opt/|/var/|/root', 'đường dẫn trên máy'),
       (r'(?i)mật khẩu\s*(là|:)|\btoken\b|\bapi key\b', 'mật khẩu, khóa'), (r'(?i)hồi quy', 'tên cũ, nay là Chăm lại khách hàng'), (r'\b0(?!9000001)\d{9}\b', 'số điện thoại (bài mẫu chỉ dùng 0900000 1xx)'))


# Hình của từng nhóm trong mục lục, khai bằng "hinh" ở muc-luc.json
HINH = {'co': 'M5 21V4M5 5h12l-2.5 4L17 13H5', 'gio': 'M3 4h2.5l2.2 10.5h9.8L20 7H6.5M9 19.5h.01M16 19.5h.01', 'xe': 'M2.5 6h11v10h-11zM13.5 10h4l3.5 3.5V16h-7.5M7 18.5h.01M17 18.5h.01',
        'tim': 'M12 20S4 15 4 9.3A4.2 4.2 0 0 1 12 7.400a4.200 4.200 0 0 1 8 1.900C20 15 12 20 12 20z', 'cot': 'M5 20v-7M12 20V5M19 20v-11', 'hop': 'M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8', 'loa': 'M4 10v4h3l6 4V6L7 10zM16.5 9.5a4 4 0 0 1 0 5M19 7a8 8 0 0 1 0 10', 'may': 'M4 5h16v6H4zM4 13h16v6H4zM8 8h.01M8 16h.01'}


class Sai(Exception):
    pass


def doc(tep):
    with open(tep, encoding='utf-8') as f:
        return f.read()


def nap(bo_qua=False):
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
    # Số chương, số bài tính trên mục lục đầy đủ: bản công khai và bản nội bộ luôn cùng một số
    ch['chuong'] = [c for n in ch['nhom'] for c in n['chuong']]
    for i, c in enumerate(ch['chuong'], 1):
        c['so'] = i
        for j, x in enumerate(c['bai'], 1):
            if x in bai:
                bai[x]['so'] = f'{i}.{j}'
    co = [x for c in ch['chuong'] for x in c['bai']]
    loi += [f'mục lục: bài {x} nằm ở hai chỗ' for x in sorted({x for x in co if co.count(x) > 1})] + [f'mục lục: nhóm {n["ten"]} khai hình lạ' for n in ch['nhom'] if n['hinh'] not in HINH]
    loi += [f'mục lục: không có bài {x}' for x in co if x not in bai] + [f'{x}: chưa có trong mục lục' for x in bai if x not in co] + [f'{b["ma"]}: đọc tiếp trỏ tới bài không có: {x}' for b in bai.values() for x in b['tiep'] if x not in bai]
    for k, v in ch['man'].items():  # màn nào mở bài nào: "ma-bai" hoặc "ma-bai#phan"
        x, _, phan = v.partition('#')
        if k.partition('.')[0] not in man:
            loi.append(f'nối màn: không có màn {k}')
        if x not in bai or bai[x]['tt'] == 'nhap' or bai[x]['pham_vi'] != 'chung':
            loi.append(f'nối màn: {k} trỏ tới bài không có hoặc chưa công khai: {x}')
        elif phan and phan not in [viet.khoa(t) for t in re.findall(r'^## (.+)$', bai[x]['chu'], re.M)]:
            loi.append(f'nối màn: bài {x} không có phần {phan}')
    loi += [f'chỉ Chủ hệ thống: không có bài {x}' for x in CHI_CHU if x not in bai]
    ch['man_thieu'] = {k: t for k, t in man.items() if k not in ch['man']}
    if bo_qua:
        for c in ch['chuong']:
            c['bai'] = [x for x in c['bai'] if x in bai]
    if loi and not bo_qua:
        raise Sai('\n'.join(loi))
    return ch, bai


def anh(ten):
    """Ảnh đã chụp bằng cong-cu/chup.mjs. Tên tệp ra trang mang dấu nội dung nên trình duyệt nhớ được mãi."""
    p = os.path.join(DAY, 'anh', ten)
    if not re.fullmatch(r'[a-z0-9-]+', ten) or not os.path.isfile(p + '.jpg'):
        raise ValueError(f'chưa có ảnh {ten}')
    with open(p + '.jpg', 'rb') as f:
        dau = hashlib.sha256(f.read()).hexdigest()[:8]
    return {**json.loads(doc(p + '.json')), 'tep': f'{ten}-{dau}.jpg', 'goc': p + '.jpg'}


def danh_so(than, so):
    """Đánh số mục trong bài lúc dựng: bài 1.2 có mục 1.2.1, 1.2.2... Giữ nguyên id để link cũ còn mở đúng. Mục lục lấy lại số từ đây (muc_cua) nên luôn khớp."""
    dem = itertools.count(1)
    return re.sub(r'<h2 id="([^"]+)">(.*?)</h2>', lambda m: f'<h2 id="{m[1]}"><i class="so-muc">{so}.{next(dem)}</i> <span>{m[2]}</span></h2>', than)


def muc_cua(than):
    """[(id, số, tên)] của các mục trong bài đã đánh số."""
    return re.findall(r'<h2 id="([^"]+)"><i class="so-muc">([\d.]+)</i> <span>(.*?)</span></h2>', than)


def nut_muc(muc):
    return ''.join(f'<li><a href="#{k}"><i>{so}</i> <span>{t}</span></a></li>' for k, so, t in muc)


def soan(b, bai, loi):
    """HTML của một bài. Số {{...}} đọc từ mã, tên nút [[...]] phải có thật trong các tệp bài đã khai."""
    chu_man = '\n'.join(doc(os.path.join(GOC, t)) for t in b['tep']) + '\n'.join(t for _, t in b['man'])

    def so(m):
        try:
            k = m[1].strip()
            return bang_quyen.bang(GOC, k[6:]) if k.startswith('quyen:') else doc_ma.gia_tri(GOC, k)
        except (KeyError, IndexError, OSError, TypeError, ValueError) as e:
            loi.append(f'{b["ma"]}: không đọc được {m[0]} ({e})')
            return '?'
    chu = re.sub(r'\{\{(.+?)\}\}', so, b['chu'])
    loi.extend(f'{b["ma"]}: phần mềm không còn chữ "{x}" trong các tệp đã khai' for x in dict.fromkeys(re.findall(r'\[\[(.+?)\]\]', chu)) if x not in chu_man)
    loi.extend(f'{b["ma"]}: liên kết tới bài không có: {x}' for x in re.findall(r'\]\(([\w-]+)\)', chu) if x not in bai)
    try:
        return danh_so(viet.html_cua(chu, anh), b['so'])
    except ValueError as e:
        loi.append(f'{b["ma"]}: {e}')
        return ''


# ---------- Dựng ----------
def boc(ch, ds, chu):
    """Đánh dấu đoạn chỉ hiện khi người xem đọc được ít nhất một bài trong ds. Chỉ có ở bản trong CRM, máy chủ cắt theo từng người (trung_tam/huong_dan.py)."""
    return f'<!--xem:{",".join(ds)}-->{chu}<!--het-->' if ch.get('ve_crm') else chu


def quyen_bai(ch, bai, co):
    """Bảng để máy chủ biết ai đọc được bài nào. man: màn bài nói tới và màn có nút Hướng dẫn mở bài này; moi: bài cho mọi nhân viên; chu: chỉ Chủ hệ thống."""
    nut = {}
    for k, v in ch['man'].items():
        nut.setdefault(v.partition('#')[0], []).append(k.partition('.')[0])
    return {'man': doc_ma.quyen_man(GOC), 'bai': {x: {'man': sorted({m for m, _ in bai[x]['man']} | set(nut.get(x, ()))), 'moi': 'moi_nguoi' in bai[x]['ai'], 'chu': x in CHI_CHU} for x in co}}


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
<header class="dau"><a class="hieu" href="index.html"><img src="logo.png" alt="Hải Phong Global" width="112" height="42"><span>{e(ch['ten'])}</span></a>{'<a class="ve-crm" href="/">Về CRM</a>' if ch.get('ve_crm') else ''}
<form class="tim" role="search"><input type="search" placeholder="Tìm: khách không nghe máy, đơn hoàn…" aria-label="Tìm bài" autocomplete="off"><div class="tim-ra" hidden></div></form></header>
{than}
<footer class="chan">{e(ch['chan'])}</footer><script src="{ch['_js']}" defer></script></body></html>'''


def cac_nhom(ch, co):
    """[(thứ tự, nhóm, [chương có bài])]: nhóm, chương chưa có bài nào ở bản này thì không hiện."""
    kq = [(i, n, [c for c in n['chuong'] if any(x in co for x in c['bai'])]) for i, n in enumerate(ch['nhom'])]
    return [x for x in kq if x[2]]


def ten_nhom(i, n, the):
    return f'<{the} class="ten-nhom m{i}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{HINH[n["hinh"]]}"/></svg>{html.escape(n["ten"])}</{the}>'


def muc_ben(ch, bai, co, nay='', muc=()):
    """Cây mục lục: nhóm, chương bấm để mở, bài. Chương của bài đang đọc mở sẵn, dưới bài đó có các phần trong bài."""
    e = html.escape

    def nhanh(x):
        trong = f'<ul class="phan{" hai-so" if len(muc) > 9 else ""}">{nut_muc(muc)}</ul>' if x == nay and len(muc) > 1 else ''
        return boc(ch, [x], f'<li><a href="{x}.html"{" aria-current=page" if x == nay else ""}><i>{bai[x]["so"]}</i><span>{e(bai[x]["ten"])}</span></a>{trong}</li>')

    def co_bai(*ds):
        return [x for c in ds for x in c['bai'] if x in co]
    cay = ''.join(boc(ch, co_bai(*ds), ten_nhom(i, n, 'h2') + ''.join(boc(ch, co_bai(c), f'<details class="nhanh" data-chuong="{c["so"]}"{" open" if nay in c["bai"] else ""}><summary><i>{c["so"]}</i><span>{e(c["ten"])}</span></summary><ul>{"".join(nhanh(x) for x in c["bai"] if x in co)}</ul></details>') for c in ds))
                  for i, n, ds in cac_nhom(ch, co))
    return f'<nav class="ben" aria-label="Mục lục"><details class="ca-cay" open><summary>Mục lục</summary>{cay}</details></nav>'


def trang_bai(ch, bai, co, b, than):
    e, thu = html.escape, [x for c in ch['chuong'] for x in c['bai'] if x in co]
    i, (nhom, chuong) = thu.index(b['ma']), next((n, c) for n in ch['nhom'] for c in n['chuong'] if b['ma'] in c['bai'])
    muc = muc_cua(than)
    tiep = [x for x in b['tiep'] if x in co] or thu[i + 1:i + 2]
    o_man = f'<div><dt>Làm ở màn</dt><dd>{", ".join(e(t) for _, t in b["man"])}</dd></div>' if b['man'] else ''
    return trang(ch, f'{b["ten"]} · {ch["ten"]}', b['tom'], f'''<div class="khung">{muc_ben(ch, bai, co, b['ma'], muc)}<main id="noi-dung"><p class="duong"><a href="index.html">Trang đầu</a> / {e(nhom['ten'])} / {chuong['so']}. {e(chuong['ten'])}</p>
<h1><span class="so-bai">{b['so']}</span> {e(b['ten'])}</h1><p class="hoi">{e(b['hoi'])}</p><p class="tom">{e(b['tom'])}</p>{'<p class="nhap">Bài đang soạn, chưa công khai.</p>' if b['tt'] == 'nhap' else ''}
<dl class="cho-ai"><div><dt>Dành cho</dt><dd>{", ".join(AI[x] for x in b['ai'])}</dd></div>{o_man}</dl>
{'<nav class="trong" aria-label="Trong bài"><ul>' + nut_muc(muc) + '</ul></nav>' if len(muc) > 2 else ''}
<article>{than}</article>{boc(ch, tiep, '<section class="tiep"><h2>Đọc tiếp</h2>' + ''.join(boc(ch, [x], f'<a href="{x}.html"><b>{e(bai[x]["ten"])}</b><span>{e(bai[x]["hoi"])}</span></a>') for x in tiep) + '</section>') if tiep else ''}</main></div>''', b['ma'] + '.html', 'bai')


def trang_dau(ch, bai, co):
    e = html.escape
    co_bai = lambda *ds: [x for c in ds for x in c['bai'] if x in co]  # noqa: E731
    khoi = ''.join(boc(ch, co_bai(*ds), f'<section class="nhom m{i}">{ten_nhom(i, n, "h2")}' + ''.join(boc(ch, co_bai(c), f'<div class="chuong"><div><h3><i>{c["so"]}</i>{e(c["ten"])}</h3><p>{e(c["tom"])}</p></div><ul>' + ''.join(boc(ch, [x], f'<li><a href="{x}.html"><b>{e(bai[x]["hoi"])}</b><span>{bai[x]["so"]} {e(bai[x]["ten"])}</span></a></li>') for x in c['bai'] if x in co) + '</ul></div>') for c in ds) + '</section>')
                   for i, n, ds in cac_nhom(ch, co))
    vai = ''.join(boc(ch, [x for x in ds if x in co], f'<li><b>{e(AI[k])}</b>' + ' '.join(boc(ch, [x], f'<a href="{x}.html">{e(bai[x]["ten"])}</a>') for x in ds if x in co) + '</li>') for k, ds in ch['bat_dau'].items())
    return trang(ch, ch['ten'], ch['tom'], f'<main id="noi-dung" class="nha"><section class="mo"><h1>{e(ch["cau_dau"])}</h1><p>{e(ch["tom"])}</p></section>{khoi}<section class="vai"><h2>Người mới bắt đầu từ đâu</h2><ul>{vai}</ul></section></main>', '', 'dau-trang')


def mot_ban(ten, ch, bai, co, than, loi, noi=None):
    dich = noi or os.path.join(RA, ten)
    ra = f'{dich}.tam-{os.getpid()}'  # dựng xong mới đổi tên: hai lượt dựng cùng lúc không phá nhau, người đọc không thấy thư mục dở
    shutil.rmtree(ra, ignore_errors=True)
    os.makedirs(ra)
    ch = dict(ch, ve_crm=ten == 'trong-crm')
    for k, f in (('_css', 'mau/trang.css'), ('_js', 'mau/trang.js')):  # tên tệp mang dấu nội dung nên trình duyệt nhớ được mãi
        s = doc(os.path.join(DAY, f))
        ch[k] = f'{"trang"}-{hashlib.sha256(s.encode()).hexdigest()[:8]}{os.path.splitext(f)[1]}'
        viet_ra(ra, ch[k], s)
    for a, b in (('logo.png', 'logo.png'), ('icon-192.png', 'bieu-tuong.png')):
        shutil.copyfile(os.path.join(GOC, 'loi', 'web', 'img', a), os.path.join(ra, b))
    tep = {'index.html': trang_dau(ch, bai, co), **{x + '.html': trang_bai(ch, bai, co, bai[x], than[x]) for x in co}}
    tep['tim.json'] = json.dumps([[x, f"{bai[x]['so']} {bai[x]['ten']}", bai[x]['hoi'], re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(than[x])))[:6000]] for x in co], ensure_ascii=False)
    for m in sorted({m for x in co for m in re.findall(r'<img src="([a-z0-9-]+)-[0-9a-f]{8}\.jpg"', than[x])}):
        a = anh(m)
        shutil.copyfile(a['goc'], os.path.join(ra, a['tep']))
    if ten == 'trong-crm':  # bảng nối màn với bài cho trung_tam/huong_dan.py
        tep['man.json'] = json.dumps({k: [v.partition('#')[0], v.partition('#')[2]] for k, v in ch['man'].items()})
        tep['quyen-bai.json'] = json.dumps(quyen_bai(ch, bai, co))  # máy chủ đọc, không gửi ra ngoài
    if ch['dia_chi']:
        g = ch['dia_chi'].rstrip('/')
        tep['sitemap.xml'] = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{g}/{x}</loc></url>' for x in ('', *(c + '.html' for c in co))) + '</urlset>'
    tep['robots.txt'] = f"User-agent: *\n{'Allow: /' if ch['dia_chi'] else 'Disallow: /'}\n"
    for t, s in tep.items():
        if ten != 'noi-bo':
            thay = re.sub(r'https?://[^\s"<]+', '', s) if t in ('sitemap.xml', 'index.html') or t.endswith('.html') else s
            loi += [f'{t}: có {n} ({m[0][:40]})' for mau, n in CAM for m in [re.search(mau, thay)] if m]
        viet_ra(ra, t, s)
    kq = len(co), sum(os.path.getsize(os.path.join(ra, f)) for f in os.listdir(ra))
    thay_cho(ra, dich)
    return kq


def thay_cho(moi, dich):
    """Đặt thư mục moi vào chỗ dich. Lượt khác vừa đặt trước thì bỏ bản cũ đó ra rồi đặt lại."""
    for lan in range(20):
        cu = f'{moi}-cu{lan}'
        try:
            os.rename(dich, cu)
        except FileNotFoundError:
            pass
        try:
            os.rename(moi, dich)
        except OSError:
            if lan == 19:
                raise
        else:
            return
        finally:
            shutil.rmtree(cu, ignore_errors=True)


def viet_ra(ra, t, s):
    with open(os.path.join(ra, t), 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)


def dung(goi=None):
    ch, bai = nap()
    loi = []
    than = {x: soan(b, bai, loi) for x, b in bai.items()}
    thu = [x for c in ch['chuong'] for x in c['bai']]
    chung = [x for x in thu if bai[x]['pham_vi'] == 'chung' and bai[x]['tt'] != 'nhap']
    kq = [('trong-crm', *mot_ban('trong-crm', ch, bai, chung, than, loi, goi))] if goi else [(t, *mot_ban(t, ch, bai, co, than, loi)) for t, co in (('cong-khai', chung), ('trong-crm', chung), ('noi-bo', thu))]
    if loi:
        raise Sai('\n'.join(loi))
    for t, n, cb in kq:
        print(f'{t}: {n} bài, {cb // 1024} KB')


def thu(ds):
    try:
        ch, bai = nap()
    except Sai as e:
        cua = [x for x in str(e).split('\n') if x.split(':')[0] in ds]
        if cua:
            raise Sai('\n'.join(cua)) from None
        ch, bai = nap(bo_qua=True)
    la, loi = [x for x in ds if x not in bai], []
    if la:
        raise Sai('không có bài ' + ', '.join(la))
    than = {x: soan(bai[x], bai, loi) for x in ds}
    loi = [x for x in loi if 'liên kết tới bài không có' not in x]
    mot_ban('thu-' + ds[0], ch, bai, ds, than, loi)
    if loi:
        raise Sai('\n'.join(loi))
    print('đạt:', ', '.join(f'ra/thu-{ds[0]}/{x}.html' for x in ds))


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
    moi = {**{k: v for k, v in cu.items() if k == BAN}, **{x: {t: dau_tep(t) for t in b['tep']} if x in ds or 'tat-ca' in ds else cu.get(x, {}) for x, b in sorted(bai.items())}}
    viet_ra(DAY, 'da-soat.json', json.dumps(moi, ensure_ascii=False, indent=1) + '\n')


def cac_ban():
    """[(số bản, [dòng Cập nhật])] trong lịch sử Golive, mới trước."""
    p = os.path.join(GOC, 'LICH-SU-GOLIVE.md')
    kq = []
    for k in re.split(r'^## ', doc(p), flags=re.M)[1:] if os.path.isfile(p) else []:
        so = re.match(r'(\d+)\.(\d+)\b', k)
        cn = re.search(r'\*\*Cập nhật\*\*\n(.*?)(?=\n\*\*|\Z)', k, re.S)
        if so:
            kq.append(((int(so[1]), int(so[2])), re.findall(r'^- (.+)$', cn[1], re.M) if cn else []))
    return kq


def ban_chua_doc():
    """Bản đã lên mà chưa ai đối chiếu với hướng dẫn. Bắt được tính năng mới chưa có bài, thứ mà so tệp không thấy."""
    da = json.loads(doc(SO)).get(BAN, '0.0') if os.path.isfile(SO) else '0.0'
    moc = tuple(int(x) for x in da.split('.'))
    return da, [(f'{a}.{b}', ds) for (a, b), ds in cac_ban() if (a, b) > moc]


def den(so):
    if so not in [f'{a}.{b}' for (a, b), _ in cac_ban()]:
        raise Sai(f'lịch sử Golive không có bản {so}')
    cu = json.loads(doc(SO)) if os.path.isfile(SO) else {}
    viet_ra(DAY, 'da-soat.json', json.dumps({**cu, BAN: so}, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    try:
        lenh = sys.argv[1] if len(sys.argv) > 1 else 'dung'
        if lenh == 'soat':
            ds, thieu = can_soat(), nap()[0]['man_thieu']
            if thieu:
                print('Màn chưa nối với bài nào (nút Hướng dẫn mở mục lục): ' + ', '.join(f'{t} ({k})' for k, t in thieu.items()))
            print('Tài liệu: không bài nào phải soát' if not ds else f'Tài liệu: {len(ds)} bài cần soát lại\n' + '\n'.join(f'  {x}: {", ".join(t)}' for x, t in ds.items()))
            da, moi = ban_chua_doc()
            if moi:
                print(f'Lịch sử Golive: hướng dẫn mới đối chiếu tới bản {da}. Đọc các mục dưới, thiếu bài thì viết, rồi chạy: dung.py den {moi[0][0]}\n' + '\n'.join(f'  {s}: {x}' for s, ds in moi for x in ds or ['(không ghi mục Cập nhật)']))
        elif lenh == 'den' and len(sys.argv) == 3:
            den(sys.argv[2])
        elif lenh == 'xong' and sys.argv[2:]:
            dung()  # số, tên nút phải khớp đã, rồi mới ghi nhận
            xong(sys.argv[2:])
        elif lenh == 'thu' and sys.argv[2:]:
            thu(sys.argv[2:])
        elif lenh == 'goi' and len(sys.argv) == 3:
            dung(os.path.abspath(sys.argv[2]))
        elif lenh == 'dung':
            dung()
        else:
            raise Sai('lệnh: dung | thu <bài...> | goi <thư mục> | soat | xong <bài...|tat-ca> | den <số bản>')
    except Sai as e:
        sys.exit(f'CHƯA ĐẠT\n{e}')
