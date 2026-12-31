"""Tìm mã thừa và chỗ nên tối ưu ở mức hàm: hàm không ai gọi, kiểu giao diện không ai dùng, bảng ghi mà không đọc, truy vấn trong vòng lặp. ct_quet.py gọi, chỉ đọc chữ.
Thà bỏ sót còn hơn báo nhầm: tên có xuất hiện ở bất kỳ đâu khác, kể cả trong chuỗi, thì coi là còn dùng."""
import ast
import collections
import os
import re

_LOP = re.compile(r'\.(-?[a-zA-Z_][\w-]*)')
_TU = re.compile(r'[A-Za-z_$][\w$]*')
_LOP_DUNG = re.compile(r'[a-zA-Z_][\w-]*')
_GHEP = re.compile(r'([a-zA-Z_][\w-]*-)(?=\$\{|[\'"`]\s*\+|\{)')  # tên kiểu ghép lúc chạy: 'ct-${x}', 'ct-' + x
_GHEP_SO = re.compile(r'([a-zA-Z_][\w-]*)(?:\$\{|[\'"`]\s*\+)')  # 'q${n}', 'q' + n: tên kiểu tận cùng là số


def doc_py(cay):
    """Phần cần để tìm thừa của một tệp Python: tên dùng tới, hàm khai ở đầu tệp, chỗ hỏi dữ liệu trong vòng lặp."""
    dung, khai, lap = collections.Counter(), [], []
    for n in ast.walk(cay):
        if isinstance(n, ast.Name):
            dung[n.id] += 1
        elif isinstance(n, ast.Attribute):
            dung[n.attr] += 1
        elif isinstance(n, (ast.ImportFrom, ast.Import)):
            dung.update(a.name.split('.')[-1] for a in n.names)
        elif isinstance(n, ast.keyword) and n.arg:
            dung[n.arg] += 1
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 4000:
            dung.update(set(_TU.findall(n.value)))
        if isinstance(n, (ast.For, ast.While)):
            for x in (y for b in n.body for y in ast.walk(b)):
                if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == 'execute' and x.args and isinstance(x.args[0], ast.Constant) and re.match(r'\s*SELECT\b', str(x.args[0].value), re.I):
                    lap.append(x.lineno)
    for n in cay.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not n.decorator_list and not n.name.startswith('__'):
            # tự gọi mình không tính là có người gọi
            minh = sum(isinstance(x, ast.Name) and x.id == n.name for x in ast.walk(n))
            khai.append((n.name, n.lineno, n.end_lineno - n.lineno + 1, minh))
    return dict(dung=dung, khai=khai, lap=sorted(set(lap)))


def ham_js(chu, sach):
    """[(tên, dòng, số dòng)] của hàm khai ở đầu tệp màn hình, hàm ở đầu tệp kéo dài tới khai báo đầu dòng kế tiếp."""
    vi = [(m.start(), m[1] or m[2]) for m in re.finditer(r'^[ \t]*(?:async\s+)?function\s+([\w$]+)|^[ \t]*const\s+([\w$]+)\s*=\s*(?:async\s*)?(?:\([^)\n]*\)|[\w$]+)\s*=>', sach, re.M)]
    moc = [m.start() for m in re.finditer(r'^\S', sach, re.M)] + [len(sach)]
    ra = []
    for a, ten in vi:
        het = next((b for b in moc if b > a and sach[b:b + 1] not in '})]'), len(sach)) if sach[a] not in ' \t' else a  # hàm nằm trong hàm khác: chỉ tính một dòng
        ra.append((ten, sach.count('\n', 0, a) + 1, max(1, sach.count('\n', a, het))))
    return ra


def tim(py, js, css, khac, sach_js):
    """py: {tệp: doc_py}, js/css/khac: {tệp: chữ}. Trả {'ham': [...], 'js': [...], 'css': [...], 'lap': [...]}, mỗi chỗ (tệp, tên, dòng, số dòng)."""
    dung = collections.Counter()
    for d in py.values():
        dung.update(d['dung'])
    chu_js = collections.Counter(t for c in [*sach_js.values(), *khac.values()] for t in _TU.findall(c))
    ham = [(t, ten, dg, dai) for t, d in py.items() for ten, dg, dai, minh in d['khai'] if dung[ten] <= minh and not chu_js[ten]]
    ham_man = [(t, *r) for t, c in sach_js.items() for r in ham_js(c, c) if chu_js[r[0]] + dung[r[0]] <= 1]
    dung_lop = collections.Counter(t for c in [*js.values(), *khac.values()] for t in set(_LOP_DUNG.findall(c)))
    ghep = tuple({m for c in [*js.values(), *khac.values()] for m in _GHEP.findall(c)})
    ghep_so = {m for c in [*js.values(), *khac.values()] for m in _GHEP_SO.findall(c)}
    lop = collections.defaultdict(list)
    for t, c in css.items():
        c = re.sub(r'/\*.*?\*/', lambda m: '\n' * m[0].count('\n'), c, flags=re.S)
        co = set()
        for m in re.finditer(r'([^{}]+)\{', c):
            for x in set(_LOP.findall(re.sub(r'url\([^)]*\)|"[^"]*"', '', m[1]))) - co:
                co.add(x)
                if not dung_lop[x] and not dung[x] and not (ghep and x.startswith(ghep)) and re.sub(r'\d+$', '', x) not in ghep_so:
                    lop[t].append((x, c.count('\n', 0, m.start(1) + m[1].find('.' + x)) + 1))
    return dict(ham=ham, js=ham_man, css=[(t, x, dg, 1) for t, ds in lop.items() for x, dg in ds], lap=[(t, '', g, 1) for t, d in py.items() for g in d['lap']])


def doc_kem(goc, loai):
    """{tên: chữ} các tệp khác kiểu trong các thư mục mã: css, html. Bỏ phần kiểm và tệp để dành như ra_ma."""
    ra = {}
    for g in goc:
        for a, ds, tep in os.walk(g):
            ds[:] = [d for d in ds if d not in ('kiem', 'de-sau', '__pycache__', 'hinh', 'img')]
            for t in tep:
                if t.endswith(loai) and t != 'ct_giu.json':  # danh sách cố ý giữ: nhắc tên ở đó không phải là gọi
                    with open(os.path.join(a, t), encoding='utf-8', errors='replace') as f:
                        ra[os.path.relpath(os.path.join(a, t), os.path.dirname(g)).replace('\\', '/')] = f.read()
    return ra
