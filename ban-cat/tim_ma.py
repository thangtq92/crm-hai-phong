"""Tra kho mã theo nghiệp vụ hoặc theo tệp, để không phải đọc hết tài liệu. Chỉ đọc, chạy được trên cloud, Windows, Linux.
  python3 -X utf8 -B ban-cat/tim_ma.py ty le hoan          mã, API, bài kiểm, tài liệu, bài hướng dẫn, chuyện cũ có các chữ này (không cần dấu)
  python3 -X utf8 -B ban-cat/tim_ma.py loi/crm/don_xl.py   sửa tệp này thì đụng ai: nơi dùng, API bên trong, bài kiểm, tài liệu nhắc tới
Mã thoát: 0 có kết quả, 1 không thấy gì, 2 gọi sai."""
import glob
import json
import os
import re
import sys
import unicodedata

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'trung_tam'))
import kinh_nghiem  # noqa: E402

MA = ('loi/*.py', 'loi/crm/**/*.py', 'loi/web/js/*.js', 'trung_tam/*.py', 'trung_tam/web/js/*.js', 'du_an/**/*.py')
KIEM = ('loi/kiem_tra.py', 'loi/kiem/*.py', 'trung_tam/kiem_tra.py', 'trung_tam/kiem/*.py', 'du_an/*/kiem/*.py')
TAI_LIEU = ('*.md', 'loi/*.md', 'trung_tam/DOC.md', 'ban-cat/tu-len/DOC.md', 'du_an/*/*.md')
BO = {'LICH-SU-GOLIVE.md', 'BAN-TIEP.md', 'BAN-GIAO.md'}  # dài hoặc mau cũ: không tra ở phần tài liệu
DUONG = re.compile(r"@route\(\s*'(\w+)',\s*'([^']+)'(.*)")


def phang(s):
    s = unicodedata.normalize('NFD', s.lower().replace('đ', 'd'))
    return re.sub(r'[\W_]+', ' ', ''.join(c for c in s if unicodedata.category(c) != 'Mn'))


def tep(mau):
    ra = {os.path.relpath(t, GOC).replace(os.sep, '/') for m in mau for t in glob.glob(os.path.join(GOC, m), recursive=True)}
    return sorted(t for t in ra if '/__pycache__/' not in t)


def doc(t):
    with open(os.path.join(GOC, t), encoding='utf-8', errors='replace') as f:
        return f.read()


def mo_ta(chu):
    """Câu mô tả ở đầu tệp Python hoặc JavaScript."""
    m = re.search(r'"""(.+?)(?:"""|\n)|/\*+\s*(.+?)(?:\*/|\n)', chu[:3000], re.S)
    return re.sub(r'\s+', ' ', (m.group(1) or m.group(2)) if m else '').strip()[:170]


def diem(tu, *phan):
    """Mỗi phần là (chữ, trọng số). Đủ mọi từ ở một phần thì cộng, cả cụm liền nhau thì cộng thêm. Trọng số 1 (thân bài dài) phải có cả cụm."""
    cum, n = ' ' + ' '.join(tu) + ' ', 0
    for chu, nang in phan:
        p = ' ' + phang(chu) + ' '
        if cum in p:
            n += nang * 3
        elif nang > 1 and all(f' {t} ' in p for t in tu):
            n += nang
    return n


def muc(t):
    """[(dòng đầu, tiêu đề, nội dung)] của một tài liệu."""
    ra, dau, ten, gom = [], 1, t, []
    for i, d in enumerate(doc(t).splitlines(), 1):
        if re.match(r'#{1,4} ', d):
            ra.append((dau, ten, '\n'.join(gom)))
            dau, ten, gom = i, d.lstrip('# '), []
        else:
            gom.append(d)
    return [*ra, (dau, ten, '\n'.join(gom))]


def chuyen_cu():
    """Vấn đề đã gặp và cách gỡ trong Sổ yêu cầu, mới nhất trước."""
    for t in reversed(tep(('trung_tam/nhat_ky_yeu_cau/*.json',))):
        for d in json.loads(doc(t)):
            if d.get('loai_vd') and d.get('van_de'):
                yield t, d


def in_ra(ten, ds, toi_da):
    if ds:
        print(f'\n{ten}' + (f' ({toi_da} trong {len(ds)}, thêm chữ để lọc hẹp hơn)' if len(ds) > toi_da else ''))
        for d in ds[:toi_da]:
            print('- ' + d)
    return bool(ds)


def xep(ds):
    return [d for n, d in sorted(ds, key=lambda x: (-x[0], x[1])) if n]


def bai_hoc(tep_sua=(), tu=''):
    """Bài học dính tới tệp hoặc các từ này. Mọi agent đều tra mã bằng lệnh này, nên in ở đây thì không ai phải nhớ đi tìm."""
    if ds := kinh_nghiem.khop(tep_sua, tu):
        print(f'BÀI HỌC đã trả giá, đọc trước khi làm:\n{kinh_nghiem.in_ra(ds, 3)}' + (f'\n  còn {len(ds) - 3} bài: ban-cat/kinh_nghiem.py' if len(ds) > 3 else '') + '\n')
    return bool(ds)


def theo_chu(tu):
    ma, api, kiem, tl, hd, cu = [], [], [], [], [], []
    trong_kiem = set(tep(KIEM))
    for t in tep(MA):
        if t in trong_kiem:
            continue
        chu = doc(t)
        ma.append((diem(tu, (os.path.basename(t).rsplit('.', 1)[0], 9), (mo_ta(chu), 6)) or min(chu_giua(tu, chu), 5), f'{t}: {mo_ta(chu)}'))
        for i, d in enumerate(chu.splitlines(), 1):
            m = DUONG.match(d)
            if m:
                api.append((diem(tu, (m.group(2), 5)), f'{m.group(1)} {m.group(2)}  {t}:{i}'))
    for t in trong_kiem:
        chu = doc(t)
        kiem.append((diem(tu, (os.path.basename(t)[:-3], 9), (mo_ta(chu), 6)) or min(chu_giua(tu, chu), 5), f'{t}: {mo_ta(chu)}'))
    for t in tep(TAI_LIEU):
        if t not in BO:
            tl += [(diem(tu, (ten, 6), (nd, 1)), f'{t}:{i} {ten}') for i, ten, nd in muc(t)]
    for t in tep(('huong-dan/bai/**/*.md',)):
        chu = doc(t)
        hd.append((diem(tu, (chu[:400], 6), (chu, 1)), t))
    for t, d in chuyen_cu():
        cu.append((diem(tu, (d['hoi'][:400], 2), (d['van_de'], 3)), f"{d['luc'][:10]} {d['van_de'][:200]} => {d['giai_phap'][:200]}"))
    co = [in_ra('MÃ', xep(ma), 14), in_ra('API', xep(api), 12), in_ra('BÀI KIỂM', xep(kiem), 8),
          in_ra('TÀI LIỆU, đọc đúng dòng này', xep(tl), 8), in_ra('BÀI HƯỚNG DẪN', xep(hd), 4), in_ra('CHUYỆN CŨ TRONG SỔ YÊU CẦU', xep(cu), 5)]
    return any(co)


def chu_giua(tu, chu):
    """Số lần cả cụm từ nằm liền nhau trong mã."""
    return (' ' + phang(chu) + ' ').count(' ' + ' '.join(tu) + ' ')


def lien_quan(t):
    """(nơi dùng, [(lối, đường, dòng)], bài kiểm) của một tệp mã."""
    ten, py = os.path.basename(t).rsplit('.', 1)[0], t.endswith('.py')
    chu = doc(t)
    nap = re.compile(rf'(?m)^\s*(?:from\s+[\w.]*\b{ten}\s+import\b|from\s+[\w.]+\s+import\s+[^#\n]*\b{ten}\b|import\s+[^#\n]*\b{ten}\b)') if py else re.compile(rf"['\"/]{re.escape(ten)}(?:\.js)?['\"]")
    cung = 'loi/' if t.startswith('loi/') else 'trung_tam/' if t.startswith('trung_tam/') else ''
    kiem = set(tep(KIEM))
    dung = [x for x in tep(MA) if x != t and x not in kiem and (not py or x.startswith((cung, 'du_an/')) or not cung) and nap.search(doc(x))]
    duong = [(m.group(1), m.group(2), i) for i, d in enumerate(chu.splitlines(), 1) if (m := DUONG.match(d))]
    thu = [x for x in kiem if nap.search(doc(x)) or os.path.basename(x) in (ten + '.py', ten + '_kiem.py') or any(d[1] in doc(x) for d in duong)]
    return dung, duong, sorted(thu)


def theo_tep(t):
    ten, chu = os.path.basename(t).rsplit('.', 1)[0], doc(t)
    bai_hoc([t])
    print(f'{t}: {mo_ta(chu)}\n{len(chu.splitlines())} dòng')
    dung, duong, thu = lien_quan(t)
    in_ra('NƠI DÙNG TỆP NÀY, sửa thì phải thử cả đây', dung, 40)
    in_ra('API BÊN TRONG', [f'{a} {b}  dòng {i}' for a, b, i in duong], 40)
    in_ra('BÀI KIỂM', thu, 20)
    in_ra('TÀI LIỆU', [f'{x}:{i} {d}' for x in tep(TAI_LIEU) if x not in BO for i, d, nd in muc(x) if re.search(rf'\b{re.escape(ten)}\.(?:py|js)\b', d + nd) or any(a[1] in nd for a in duong)], 10)
    in_ra('BÀI HƯỚNG DẪN', [x for x in tep(('huong-dan/bai/**/*.md',)) if t in doc(x)[:3000]], 10)
    if not dung:
        print('\nKhông thấy tệp nào nạp trực tiếp. Có thể được nạp theo tên lúc chạy: tìm thêm bằng git grep ' + ten)
    return True


def main(ts):
    if not ts:
        print(__doc__)
        return 2
    t = ts[0].replace(os.sep, '/').removeprefix('./')
    if len(ts) == 1 and '/' in t:
        if not os.path.isfile(os.path.join(GOC, t)):
            print(f'Không có tệp {t}')
            return 2
        return 0 if theo_tep(t) else 1
    tu = phang(' '.join(ts)).split()
    if tu:
        co = bai_hoc(tu=' '.join(tu))
        if theo_chu(tu) or co:
            return 0
    print('Không thấy gì. Thử ít chữ hơn hoặc chữ khác, rồi dùng git grep.')
    return 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
