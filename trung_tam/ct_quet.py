"""Đọc mã thành bản đồ: tệp nào gọi tệp nào, qua đường API nào, đụng bảng dữ liệu nào. Chỉ đọc chữ, không chạy mã, không trả nội dung dòng.

Chạy trong tiến trình con (python ct_quet.py <lõi> <trung tâm> <dự án>) như ra_ma.py. Phần phân tích ở ct_phan_tich.py.
Ba lớp dây: 'nap' (Python nạp nhau), 'api' (màn hình gọi đường API), 'ten' (màn hình dùng tên của tệp màn khác), 'bang' (tệp hỏi hay ghi bảng dữ liệu).
Giới hạn: đường API ghép từ dữ liệu lúc chạy thì không lần được; dây 'ten' chỉ tính tên có đúng một tệp đặt."""
import ast
import collections
import json
import os
import re
import sys

import ct_thua
import ct_vet
import ra_ma
import uu_tien

DOC_LAP = {'sw.js', 'vao.js', 'doi-tac.js', 'len-thu.js'}  # trang đứng riêng, tên trong đó không lẫn sang màn khác
LOP = (('man', 'Màn hình'), ('api', 'Đường API'), ('trong', 'Nghiệp vụ'), ('bang', 'Bảng dữ liệu'))
_BANG = re.compile(r'\b(FROM|JOIN|INTO|UPDATE)\s+["`]?([a-z_][a-z0-9_]{1,40})\b', re.I)
_TAO = re.compile(r'CREATE\s+(?:VIRTUAL\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?["`]?([a-z_][a-z0-9_]{1,40})', re.I)
_XOA = re.compile(r'\bDELETE\s+FROM\s+["`]?([a-z_]\w*)', re.I)
_CHU_THICH = re.compile(r'(?<![\w*])/\*.*?\*/|(?<![:\'"`\\])//[^\n]*', re.S)
_DAU_TEP = re.compile(r'^(?:async\s+)?(?:const|let|var|function\*?|class)\s+([A-Za-z_$][\w$]*)|^(?:window|globalThis)\.([A-Za-z_$][\w$]*)\s*=', re.M)
_TIEP = re.compile(r'(?:,\s*)([A-Za-z_$][\w$]*)\s*=(?!=|>)')
_DUONG = re.compile(r'''(?:['"`]|\$\{\w+\})((?:/tt)?/api/[\w/.-]*)''')
_HANG_JS = re.compile(r'''(?:([A-Za-z_$][\w$]*)\s*[=:]\s*)['"`]((?:/tt)?/api/[\w/.-]*)['"`]''')
_GHEP = re.compile(r'''(?:([A-Za-z_$][\w$.]*)\s*\+\s*['"`]|\$\{([A-Za-z_$][\w$.]*)\})(/[\w/.-]*)''')


def khu(ten):
    """(vùng, lớp) của một tệp: vùng là loi, tt hoặc mã dự án."""
    p = ten.split('/')
    v = {'loi': 'loi', 'trung_tam': 'tt'}.get(p[0]) or p[1]
    return v, 'man' if ten.endswith('.js') else 'api' if p[-1].startswith('api_') else 'trong'


def _chu_cay(n, hang):
    """Chuỗi của một biểu thức ghép từ hằng số, None nếu có phần không biết."""
    if isinstance(n, ast.Constant):
        return n.value if isinstance(n.value, str) else None
    if isinstance(n, ast.Name):
        return hang.get(n.id)
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        a, b = _chu_cay(n.left, hang), _chu_cay(n.right, hang)
        return None if a is None or b is None else a + b
    if isinstance(n, ast.JoinedStr):
        p = [_chu_cay(v.value if isinstance(v, ast.FormattedValue) else v, hang) for v in n.values]
        return None if None in p else ''.join(p)
    return None


def cau_dau(chu):
    """Câu đầu của lời giới thiệu tệp, để người không đọc mã vẫn biết tệp lo việc gì."""
    c = re.split(r'(?<=[^\d.])\.(?:\s|$)|:\n|\n\n', ' '.join(chu.strip().split('\n')[:3]).strip(' *'))[0]
    return re.sub(r'\s+', ' ', c)[:140]


def tim_bang(chu):
    """[(bảng, doc|ghi)] trong một chuỗi."""
    ra = [(t.lower(), 'ghi' if lenh.upper() in ('INTO', 'UPDATE') else 'doc') for lenh, t in _BANG.findall(_XOA.sub(' ', chu))]
    return ra + [(t.lower(), 'ghi') for t in _XOA.findall(chu)]


def doc_py(chu):
    """Một tệp Python: hàm, đường API, tên nạp vào, bảng đụng tới."""
    cay = ast.parse(chu)
    hang = {}
    for n in cay.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and (v := _chu_cay(n.value, hang)) is not None:
            hang[n.targets[0].id] = v
    trong_ham, ham, duong, nap, bang, tao, nhac = set(), [], [], [], {}, set(), set()
    for n in ast.walk(cay):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            trong_ham |= {id(x) for x in ast.walk(n) if isinstance(x, (ast.Import, ast.ImportFrom))}
            than = n.body[1:] if ast.get_docstring(n) else n.body
            ham.append((n.name, n.lineno, n.end_lineno - n.lineno + 1, hash_ham(than)))
            for d in n.decorator_list:
                if isinstance(d, ast.Call) and getattr(d.func, 'id', getattr(d.func, 'attr', '')) == 'route' and len(d.args) > 1:
                    p = _chu_cay(d.args[1], hang)
                    if p:
                        k = {a.arg: ast.unparse(a.value).strip("'") for a in d.keywords if a.arg in ('quyen', 'vai', 'mo')}
                        duong.append((_chu_cay(d.args[0], hang) or '', p, n.lineno, n.name, 'mo' if k.get('mo') == 'True' else k.get('quyen') or k.get('vai') or ''))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) <= 40:
            nhac |= set(re.findall(r'[a-z_]\w{2,}', n.value))  # tệp được gọi bằng tên: nạp theo danh sách, chạy riêng
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) > 8:
            tao |= {t.lower() for t in _TAO.findall(n.value) if t.lower() != 'if'}
            for b, cach in tim_bang(n.value):
                bang.setdefault(b, set()).add(cach)
    for n in ast.walk(cay):
        muon = id(n) in trong_ham
        if isinstance(n, ast.ImportFrom):
            g = (n.module or '').split('.') if n.module else []
            nap += [(n.level, [*g, a.name], muon) for a in n.names]
        elif isinstance(n, ast.Import):
            nap += [(0, a.name.split('.'), muon) for a in n.names]
    return dict(ham=ham, duong=duong, nap=nap, bang=bang, tao=tao, nhac=nhac, mo=cau_dau(ast.get_docstring(cay) or ''), vet=ct_vet.ham_tep(cay, tim_bang), thua=ct_thua.doc_py(cay))


def hash_ham(than):
    """Dấu của thân hàm, bỏ tên biến khỏi so sánh thì dễ báo nhầm, nên giữ nguyên. Hàm ngắn dưới 6 dòng thì bỏ qua."""
    if not than or than[-1].end_lineno - than[0].lineno < 5:
        return ''
    return format(hash(''.join(ast.dump(x) for x in than)) & 0xffffffffffff, 'x')


def noi_nap(tep, muc, co, theo_ten):
    """Tệp trong kho mà một lệnh nạp trỏ tới. muc = (số chấm, [từng phần tên], nạp trong hàm)."""
    cham, phan, _ = muc
    day = os.path.dirname(tep)
    if not cham and phan[0] == 'da' and tep.startswith('du_an/'):  # 'da' là tên gói của chính dự án đang chạy
        phan, goc = phan[1:], ['/'.join(tep.split('/')[:2])]
    else:
        goc = [day] if cham <= 1 else [os.path.dirname(day)]
    if not cham and phan == muc[1]:
        goc = [day, 'loi', 'loi/crm', '', *([] if phan[0] != 'crm' else ['loi'])]
    for g in goc:
        for n in (len(phan), len(phan) - 1):
            if n and (t := '/'.join([*([g] if g else []), *phan[:n]]) + '.py') in co:
                return t
    if cham and tep.startswith('du_an/'):  # dự án chạy như một phần của gói crm: '.ads' có thể ở dự án, '.core' ở lõi
        for n in (len(phan), len(phan) - 1):
            if n and (t := 'loi/crm/' + '/'.join(phan[:n]) + '.py') in co:
                return t
    return theo_ten.get(phan[0] if len(phan) == 1 else phan[-2] if phan[-2] + '.py' in theo_ten else '')


def doc_js(chu):
    sach = _CHU_THICH.sub(' ', chu)
    m = re.search(r'/\*(.*?)\*/', chu[:3000], re.S)
    ten = set()
    for m in _DAU_TEP.finditer(sach):
        ten.add(m[1] or m[2])
        dong = sach[m.end():sach.find('\n', m.end()) if sach.find('\n', m.end()) > 0 else None]
        ten |= set(_TIEP.findall(dong[:400])) if m[0].startswith(('const', 'let', 'var')) and '=>' not in dong[:200] else set()
    nhieu = collections.defaultdict(set)
    for k, v in _HANG_JS.findall(sach):
        nhieu[k].add(v)
    return dict(mo=cau_dau((m and m[1]) or ''), nhieu=nhieu, ten=ten, tu=set(re.findall(r'(?<![.\w$])([A-Za-z_$][\w$]*)(?=\s*[.(`])', sach)), sach=sach, hang=dict(_HANG_JS.findall(sach)))


def duong_js(js, chung):
    """Các đường API một tệp màn hình gọi. Đuôi / là còn ghép thêm lúc chạy (tính cả nhóm), đuôi ? là đúng đường đó, không có thì mới tính cả nhóm."""
    rieng = {v for k, v in js['hang'].items() if re.search(r'\b' + re.escape(k) + r'\s*=\s*[\'"`]/', js['sach'])}  # hằng số: chỉ tính đúng chỗ dùng tới nó
    ra = {d if d in rieng or d.endswith('/') else d + '?' for d in _DUONG.findall(js['sach'])}
    for a, b, duoi in _GHEP.findall(js['sach']):
        t = (a or b).split('.')[-1]
        for goc in {chung[a or b]} if (a or b) in chung else js['nhieu'].get(t) or {chung.get(t)} - {None}:  # một tên có thể mang nhiều gốc: man({goc: ...}), man({goc: ...})
            ra.add(goc.rstrip('/') + duoi)
    for a, b in re.findall(r'([A-Za-z_$][\w$]*)\s*\+\s*[A-Za-z_$(]|\$\{([A-Za-z_$][\w$]*)\}\$\{', js['sach']):  # đuôi chỉ biết lúc chạy: tính cả nhóm
        if g := js['hang'].get(a or b) or chung.get(a or b):
            ra.add(g.rstrip('/') + '/')
    for t in re.findall(r'\b[A-Za-z_$][\w$]*\.([A-Z][\w$]*)\b', js['sach']):
        if t in chung:
            ra.add(chung[t])
    return ra


def quet(goc):
    """{'tep': {tên: {...}}, 'day': [[từ, tới, loại, số]], 'bang': {tên: chủ}, 'duong': [[cách, đường, tệp, dòng, số màn gọi]]}"""
    py, js, dong, nguon = {}, {}, {}, {}
    for t, ten in ra_ma.cac_tep(goc):
        with open(t, encoding='utf-8') as f:
            chu = f.read()
        dong[ten] = chu.count('\n') + 1
        nguon[ten] = chu
        (py if ten.endswith('.py') else js)[ten] = (doc_py if ten.endswith('.py') else doc_js)(chu)
    dem = collections.Counter(os.path.basename(t) for t in py)
    theo_ten = {os.path.basename(t)[:-3]: t for t in py if dem[os.path.basename(t)] == 1}
    day = collections.Counter()
    muon = set()
    for t, d in py.items():
        for m in d['nap']:
            u = noi_nap(t, m, py, theo_ten if not m[0] else {})
            if u and u != t:
                day[t, u, 'nap'] += 1
                m[2] or muon.add((t, u))
    # ---------- Bảng dữ liệu: chỉ tính tên có lệnh tạo bảng ở đâu đó ----------
    chu_bang = {}
    for t, d in sorted(py.items(), key=lambda r: r[0].startswith('du_an')):
        for b in d['tao']:
            chu_bang.setdefault((khu(t)[0] == 'tt', b), t)
    for t, d in py.items():
        for b, cach in d['bang'].items():
            if (khu(t)[0] == 'tt', b) in chu_bang:
                for k in cach:
                    day[t, ('tt:' if khu(t)[0] == 'tt' else '') + b, k] += 1
    # ---------- Màn hình gọi đường API ----------
    duong = [(c, p, t, dg) for t, d in py.items() for c, p, dg, *_ in d['duong']]
    theo = collections.defaultdict(set)
    for _, p, t, _ in duong:
        theo[p].add(t)
    lan = collections.Counter(k for d in js.values() for k in d['hang'])
    chung = {k: v for d in js.values() for k, v in d['hang'].items() if lan[k] == 1}
    for d in js.values():  # window.PDC = { G, ... }: tệp khác gọi PDC.G
        for ten, than in re.findall(r'\bwindow\.([A-Za-z_$][\w$]*)\s*=\s*\{([^{}]*)\}', d['sach']):
            chung |= {f'{ten}.{k}': d['hang'][k] for k in re.findall(r'(?:^|,)\s*([A-Za-z_$][\w$]*)\s*(?=,|$)', than) if k in d['hang']}
    goi, goi_js = collections.Counter(), collections.defaultdict(set)
    for t, d in js.items():
        for p in duong_js(d, chung):
            g = p.rstrip('/?')
            trung = [g] if g in theo and p[-1] != '/' else [q for q in theo if q.startswith(g + '/')] if p[-1] in '/?' and g.count('/') > 1 else []
            for q in trung:
                goi[q] += 1
                if q == g or re.search(r'[\'"`/]' + re.escape(q[len(g) + 1:]) + r'(?![\w-])', d['sach']):  # đuôi ghép lúc chạy: chỉ nhận đuôi có viết trong tệp
                    goi_js[t].add(q)
                for u in theo[q]:
                    if khu(u)[0] in ('loi', 'tt', khu(t)[0]) or khu(t)[0] == 'loi':
                        day[t, u, 'api'] += 1
    # ---------- Màn hình dùng tên của tệp màn hình khác ----------
    for nhom in (('loi',), ('tt',)):
        co = {t: d for t, d in js.items() if khu(t)[0] in nhom or nhom == ('loi',) and khu(t)[0] != 'tt'}
        chu_ten = collections.defaultdict(set)
        for t, d in co.items():
            for n in d['ten'] if os.path.basename(t) not in DOC_LAP else ():
                if len(n) > 2:
                    chu_ten[n].add(t)
        for t, d in co.items():
            for n in d['tu'] - d['ten'] if os.path.basename(t) not in DOC_LAP else ():
                if len(chu_ten.get(n, ())) == 1 and (u := next(iter(chu_ten[n]))) != t:
                    day[t, u, 'ten'] += 1
    # ---------- Lần theo từng chức năng ----------
    vet = {t: d['vet'] for t, d in py.items()}
    chay = {}
    for t, d in py.items():
        for c, p, dg, h, ai in d['duong']:
            tt = khu(t)[0] == 'tt'
            qua, b = ct_vet.lan_theo(t, h, vet, noi_nap, py, theo_ten, lambda u, x: (khu(u)[0] == 'tt', x) in chu_bang)
            chay[f'{khu(t)[0]} {c} {p}'] = dict(tep=t, dong=dg, ai=ai, qua=qua, bang={('tt:' if tt else '') + x: k for x, k in b.items()})
    ten_day = [(a, b) for a, b, k in day if k == 'ten']
    man, chung = [], set()
    for noi, menu, khai in (('loi', 'loi/web/js/khoi-dong.js', 'loi/crm/giao_dien.py'), ('tt', 'trung_tam/web/js/khoi-dong.js', 'trung_tam/tep.py')):
        sau, ch = ct_vet.goi_sau(nguon.get(khai, ''))
        chung |= ch
        nhom = [r for k in ('NHOM_MAN', 'NHOM_QT', 'NHOM_ND') for r in ct_vet.chuoi_js(nguon.get(menu, ''), k)]
        for r in ct_vet.cac_man({t: nguon[t] for t in js if (khu(t)[0] == 'tt') == (noi == 'tt')}, goi_js, ten_day, sau, {t: d['mo'] for t, d in js.items()}):
            man.append(r | {'vung': khu(r['tep'])[0], 'nhom': 'Dùng chung nhiều màn' if r.get('chung') else next((n or 'Trung tâm' for n, ds in nhom if r['id'] in ds), 'Khác')})
    tep = {t: dict(mo=(py.get(t) or js.get(t))['mo'], vung=khu(t)[0], lop='api' if t in py and py[t]['duong'] and khu(t)[1] == 'trong' and khu(t)[0] == 'tt' else khu(t)[1], dong=dong[t], ham=len(py[t]['ham']) if t in py else len(js[t]['ten']),
                   duong=len(py[t]['duong']) if t in py else 0) for t in dong}
    nhac = {n for t, d in py.items() for n in d['nhac'] if n != os.path.basename(t)[:-3]}
    css = ct_thua.doc_kem(goc, ('.css',))
    thua = ct_thua.tim({t: d['thua'] for t, d in py.items()}, {t: nguon[t] for t in js}, css, ct_thua.doc_kem(goc, ('.html', '.json')), {t: d['sach'] for t, d in js.items()})
    return dict(thua=thua, chu=nhac & {b for _, b in chu_bang}, nhac=sorted(t for t in py if os.path.basename(t)[:-3] in nhac), tep=tep, day=[[*k, n] for k, n in sorted(day.items())], dau=sorted(muon), bang={('tt:' if a else '') + b: t for (a, b), t in chu_bang.items()},
                duong=[[c, p, t, dg, goi[p]] for c, p, t, dg in duong], ham={t: d['ham'] for t, d in py.items()}, man=man, chung=sorted(chung), chay=chay, thu_tu=[n or 'Trung tâm' for k, m in (('NHOM_MAN', 'loi/web/js/khoi-dong.js'), ('NHOM_QT', 'trung_tam/web/js/khoi-dong.js'), ('NHOM_ND', 'trung_tam/web/js/khoi-dong.js')) for n, _ in ct_vet.chuoi_js(nguon.get(m, ''), k)])


if __name__ == '__main__':
    uu_tien.nhuong()
    import ct_phan_tich
    print(json.dumps(ct_phan_tich.dung(quet(sys.argv[1:])), ensure_ascii=False))
