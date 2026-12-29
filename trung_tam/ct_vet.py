"""Lần theo từng chức năng: màn hình nào gọi đường API nào, đường đó chạy qua những hàm nào, đọc ghi bảng nào. ct_quet.py gọi, chỉ đọc chữ.

Lần ở mức hàm chứ không mức tệp: tệp nghiệp vụ có hàng chục hàm, tính cả tệp thì đường nào cũng ra đủ mọi bảng.
Tệp nền (NEN) nhiều nơi dùng, không nói lên chức năng nào, nên không đi vào."""
import ast
import collections
import os
import re

NEN = {'core.py', 'nen.py', 'du_an.py', 'quyen.py', 'ns_nen.py', 'nhan.py', 'goi_thue.py', 'thong_bao.py', 'ra_ma.py'}
SAU = 7  # số lớp hàm đi vào
NHIEU_MAN = 3  # tệp màn hình có quá ba màn dùng là phần dùng chung, không tính cho riêng màn nào
MAN = re.compile(r"(?<!/\* )\bApp\.page\(\s*(?:'([\w-]+)'|MAN)\s*,.{0,300}?\bten: '([^'\n]+)'", re.S)


def ham_tep(cay, tim_bang):
    """{tên hàm: {ten: tên dùng tới, noi: [(bí danh, tên)], bang: {tên: đọc|ghi}}} và {bí danh: (số chấm, [phần tên])}."""
    ten_nap, ham = {}, {}
    for n in ast.walk(cay):
        if isinstance(n, ast.ImportFrom):
            goc = (n.module or '').split('.') if n.module else []
            ten_nap |= {a.asname or a.name: (n.level, [*goc, a.name], False) for a in n.names}
        elif isinstance(n, ast.Import):
            ten_nap |= {a.asname or a.name.split('.')[0]: (0, a.name.split('.'), False) for a in n.names}

    def doc(n):
        r = dict(ten=set(), noi=set(), bang={})
        for x in ast.walk(n):
            if isinstance(x, ast.Name):
                r['ten'].add(x.id)
            elif isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name):
                r['noi'].add((x.value.id, x.attr))
            elif isinstance(x, ast.Constant) and isinstance(x.value, str) and len(x.value) > 8:
                for b, cach in tim_bang(x.value):
                    r['bang'][b] = 'ghi' if 'ghi' in (cach, r['bang'].get(b)) else 'doc'
        return r
    for n in cay.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            ham[n.name] = doc(n)
        elif isinstance(n, ast.Assign):  # câu lệnh hay danh sách hàm để ở hằng số đầu tệp
            for t in n.targets:
                if isinstance(t, ast.Name):
                    ham[t.id] = doc(n.value)
    return ham, ten_nap


def lan_theo(tep, dau, vet, noi_nap, co, theo_ten, la_bang):
    """(tệp nghiệp vụ: số hàm chạm tới, bảng: cách dùng) khi chạy hàm `dau` của `tep`."""
    qua, bang, hang = {(tep, dau)}, {}, [(tep, dau, 0)]
    nho = {}

    def toi(t, bi_danh):
        if (t, bi_danh) not in nho:
            m = vet[t][1].get(bi_danh)
            u = noi_nap(t, m, co, theo_ten if not m[0] else {}) if m else None
            nho[t, bi_danh] = (u, m[1][-1]) if u and os.path.basename(u) not in NEN else None
        return nho[t, bi_danh]
    while hang:
        t, h, sau = hang.pop()
        r = vet[t][0].get(h)
        if not r:
            continue
        for b, cach in r['bang'].items():
            if la_bang(t, b):
                bang[b] = 'ghi' if 'ghi' in (cach, bang.get(b)) else 'doc'
        if sau >= SAU:
            continue
        tiep = {(t, n) for n in r['ten'] if n in vet[t][0]}
        for n in r['ten'] - set(vet[t][0]):
            if (k := toi(t, n)) and k[1] in vet[k[0]][0]:
                tiep.add(k)
        for a, b in r['noi']:
            if (k := toi(t, a)) and b in vet[k[0]][0]:
                tiep.add((k[0], b))
        for k in tiep - qua:
            qua.add(k)
            hang.append((*k, sau + 1))
    return dict(collections.Counter(t for t, _ in qua if t != tep)), bang


def ten_gon(mo, tep):
    """Tên ngắn của phần dùng chung: vế đầu của lời giới thiệu tệp, quá dài hay quá cụt thì lấy tên tệp."""
    t = re.split(r'[:(,.]| - ', mo or '')[0].strip()
    return t if 6 <= len(t) <= 46 and ' ' in t else os.path.basename(tep)


def cac_man(js, goi_js, day_ten, sau, mo):
    """[{id, ten, tep, js: {tệp màn hình của riêng nó: [đường nó gọi]}, duong: [đường API]}]. sau: các gói tải cùng nhau."""
    khai = []
    for t, chu in sorted(js.items()):
        rieng = re.search(r"\bMAN = '([\w-]+)'", chu)
        khai += [(m[1] or (rieng and rieng[1]), m[2], t) for m in MAN.finditer(chu) if m[1] or rieng]
    chinh = {t for _, _, t in khai}
    ke = collections.defaultdict(set)
    for a, b in day_ten:
        ke[a].add(b)
    dung = collections.Counter(b for a in chinh for b in ke[a])
    ra = []
    for ma, ten, t in khai:
        ds, hang = {t}, [t]
        ban = {u for g in sau.values() if os.path.basename(t)[:-3] in g for u in js if os.path.dirname(u) == os.path.dirname(t) and os.path.basename(u)[:-3] in g} - chinh
        while hang:
            for u in ke[hang.pop()] - ds - chinh:
                if dung[u] <= NHIEU_MAN:
                    ds.add(u)
                    hang.append(u)
        ds |= {u for u in ban if ke[u] & ds}
        ra.append(dict(id=ma, ten=ten, tep=t, js=ds))
    # Tệp trong gói chưa thuộc màn nào: về màn trùng tên gói, không có thì về màn đứng đầu gói
    co = {u for r in ra for u in r['js']}
    for ten_goi, g in sau.items():
        trong = [r for x in g for r in ra if os.path.basename(r['tep'])[:-3] == x]
        chu = next((r for r in trong if r['id'] == ten_goi), trong[0] if trong else None)
        if chu:
            chu['js'] |= {u for u in js if os.path.basename(u)[:-3] in g and os.path.dirname(u) == os.path.dirname(chu['tep'])} - co - chinh
    # Tệp dùng chung nhiều màn mà tự gọi API (hồ sơ khách, phiếu việc): mỗi tệp là một chức năng riêng, để không đường nào bị bỏ quên
    co = {u for r in ra for u in r['js']}
    ra += [dict(id='~' + os.path.basename(u)[:-3], ten=ten_gon(mo.get(u), u), tep=u, js={u}, chung=True) for u in sorted(js) if u not in co and goi_js.get(u)]
    for r in ra:
        r['js'] = {u: sorted(goi_js.get(u, ())) for u in sorted(r['js'], key=lambda u: (u != r['tep'], u))}
        r['duong'] = sorted({p for ds in r['js'].values() for p in ds})
    return ra


def chuoi_js(chu, ten):
    """Giá trị mảng `const ten = [...]` viết bằng nháy đơn, [] nếu không đọc được."""
    m = re.search(rf'const {ten} = (\[.*?\n?\]);', re.sub(r'/\*.*?\*/', '', chu, flags=re.S), re.S)
    try:
        return ast.literal_eval(m[1]) if m else []
    except (ValueError, SyntaxError):
        return []


def goi_sau(chu):
    """Các gói tải cùng nhau khai ở SAU, và nhóm tệp mọi loại dự án đều dùng (CHUNG) của loi/crm/giao_dien.py, trung_tam/tep.py."""
    goi, chung = {}, set()
    for n in ast.parse(chu).body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ('SAU', 'CHUNG'):
            try:
                v = ast.literal_eval(n.value)
            except ValueError:
                continue
            if isinstance(v, dict):
                goi = v
            else:
                chung = set(v)
    return goi, chung
