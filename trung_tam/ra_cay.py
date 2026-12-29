"""Ba phép đọc cây mã Python: đường API không khai quyền, truy vấn trong vòng lặp, cột dùng để tìm. Dùng trong ra_ma.py.

Giới hạn: chỉ thấy truy vấn viết ngay trong vòng lặp, không theo vào hàm được gọi."""
import ast
import re

# Đường cố ý mở cho mọi người đã đăng nhập, hoặc chưa đăng nhập: chỉ trả, sửa phần của chính người gọi hay thông tin chung
CHO = {'/api/me', '/api/setup', '/api/login', '/api/logout', '/api/meta', '/api/nhip', '/tt/api/toi', '/tt/api/cai', '/tt/api/vao', '/tt/api/ra', '/tt/api/nhip', '/tt/api/su-co',
       '/api/anh', '/tt/api/ns/dem', '/tt/api/viec/mau',
       '/api/dv/tc/tu-xa'}  # phiên Claude Code lấy việc Trợ lý chuyên môn: tự kiểm khóa hpa_, chưa tạo khóa thì đóng (kiểm ở loi/kiem/dv_tc_khoa.py, tc_tu_xa_kiem.py). Bộ việc mẫu là chữ cố định trong mã; ảnh lấy theo mã băm không đoán được; số việc chờ do từng mảng tự lọc theo người gọi
CHO_LA = {'/api/me', '/api/setup', '/api/login', '/tt/api/toi', '/tt/api/cai', '/tt/api/vao',
          '/tt/api/phong-claude/nhip',  # Claude báo tiến độ: tự kiểm khóa riêng, chỉ ghi tiến độ (kiểm ở phong_claude_kiem.py)
          '/tt/api/so-yeu-cau/tu-xa', '/tt/api/so-yeu-cau/tu-xa/anh',  # Claude đọc việc đã duyệt: tự kiểm khóa riêng, chỉ đọc, chủ dự án đồng ý 29/12/2026 (kiểm ở yc_tu_xa_kiem.py)
          '/tt/api/so-loi/tu-xa'}  # chưa đăng nhập cũng gọi được. tu-xa: tự kiểm khóa riêng, chỉ đọc, chủ dự án đồng ý 29/12/2026 (kiểm ở xem_tu_xa_kiem.py)
AI_CUNG = {('GET', '/tt/api/tb/may'), ('GET', '/tt/api/tin-tuc/anh')}  # đã đăng nhập thì ai cũng nhận như nhau: khóa đẩy tin vốn là khóa công khai, ảnh minh họa của tin đang hiện


# ---------- Quyền ----------
def _tu_kiem(t, cay):
    """({tên: hàm}, tên hàm tự xét người gọi, {tên: các (tệp, hàm) nó gọi}). Tự xét: x.co(), x.la(), báo lỗi 403, lấy x.user để lọc hay so. Chỉ ghi x.user vào nhật ký thì không tính."""
    ham = {n.name: n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef)}
    ten_mo = {a.asname or a.name: (a.name if n.module is None or n.module in ('crm', 'crm.nguon') else n.module.rpartition('.')[2], a.name) for n in ast.walk(cay) if isinstance(n, ast.ImportFrom) for a in n.names}
    dat, goi = set(), {}
    for ten, f in ham.items():
        ds = list(ast.walk(f))
        nk = {id(m) for n in ds if isinstance(n, ast.Call) and getattr(n.func, 'id', getattr(n.func, 'attr', '')) == 'nhat_ky' for m in ast.walk(n)}
        goi[ten] = set()
        for n in ds:
            if id(n) in nk:
                continue
            if isinstance(n, ast.Attribute) and n.attr == 'user':
                dat.add(ten)
            elif isinstance(n, ast.Call):
                g, goc = n.func, getattr(getattr(n.func, 'value', None), 'id', '')
                if isinstance(g, ast.Attribute) and g.attr in ('co', 'la') and goc in ('x', 'ctx', 'quyen') or getattr(g, 'id', getattr(g, 'attr', '')) == 'Loi' and any(isinstance(a, ast.Constant) and a.value == 403 for a in n.args):
                    dat.add(ten)
                elif isinstance(g, ast.Name):
                    goi[ten].add((t, g.id) if g.id in ham else ten_mo.get(g.id, ('', '')))
                elif isinstance(g, ast.Attribute):
                    goi[ten].add((t, g.attr) if goc == 'self' else (ten_mo.get(goc, (goc,))[0], g.attr))
    return ham, dat, goi


def quyen(cay):
    """[(tệp, dòng, mức)] của các @route không khai quyền và thân hàm cũng không tự xét. nguy: chưa đăng nhập cũng gọi được."""
    ds = {t: _tu_kiem(t, c) for t, c in cay.items()}
    # Một hàm có hai tên để tìm: (tệp, hàm) khi gọi trong cùng tệp, (mô-đun, hàm) khi gọi từ tệp khác
    dat, goi = set(), {}
    for t, (_, d, g) in ds.items():
        md = t.rpartition('/')[2][:-3]
        dat |= {(n, k) for k in d for n in (t, md)}
        goi.update({(n, k): goi.get((n, k), set()) | v for k, v in g.items() for n in (t, md)})
    while moi := {k for k, v in goi.items() if k not in dat and v & dat}:
        dat |= moi
    kq = []
    for t, (ham, _, _) in ds.items():
        for f in ham.values():
            for c in f.decorator_list:
                if not (isinstance(c, ast.Call) and ast.unparse(c.func).endswith('route') and len(c.args) > 1):
                    continue
                kw = {k.arg: k.value for k in c.keywords}
                q = kw.get('quyen') or kw.get('vai') or (c.args[2] if len(c.args) > 2 else None)
                co = q is not None and ast.unparse(q) not in ('None', '()', "''", '[]')
                duong, mo = c.args[1].value if isinstance(c.args[1], ast.Constant) else '', 'mo' in kw and ast.unparse(kw['mo']) == 'True'
                if (getattr(c.args[0], 'value', ''), duong) in AI_CUNG and not mo:
                    continue
                if mo and duong not in CHO_LA:
                    kq.append((t, f.lineno, 'nguy'))
                elif not mo and not co and duong not in CHO and (t, f.name) not in dat:
                    kq.append((t, f.lineno, 'canh'))
    return kq


# ---------- Truy vấn trong vòng lặp ----------
def _it(n):
    """Vòng lặp có số lượt nhỏ biết trước, hoặc cố ý đi theo lô."""
    if isinstance(n, (ast.Tuple, ast.List, ast.Set, ast.Dict, ast.Constant)):
        return True
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.args:
        if n.func.id == 'range':
            return len(n.args) == 3 or all(isinstance(a, ast.Constant) for a in n.args)
        return n.func.id in ('enumerate', 'zip', 'sorted', 'reversed', 'list', 'batched') and _it(n.args[0]) or n.func.id == 'batched'
    return isinstance(n, ast.Name) and n.id.isupper()


def vong_lap(cay):
    kq = []

    def di(n, trong, t):
        if isinstance(n, (ast.FunctionDef, ast.Lambda, ast.ClassDef)):
            trong = False
        if trong and isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'execute' and n.args:
            dau_ = next((m.value for m in ast.walk(n.args[0]) if isinstance(m, ast.Constant) and isinstance(m.value, str) and m.value.strip()), '')
            if re.match(r'\s*(SELECT|WITH)\b', dau_, re.I):
                kq.append((t, n.lineno))
        if isinstance(n, (ast.For, ast.AsyncFor)):
            di(n.iter, trong, t)
            for m in [*n.body, *n.orelse]:
                di(m, trong or not _it(n.iter), t)
        elif isinstance(n, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            di(n.generators[0].iter, trong, t)
            sau = trong or not all(_it(g.iter) for g in n.generators)
            for m in [*([n.key, n.value] if isinstance(n, ast.DictComp) else [n.elt]), *(i for g in n.generators for i in g.ifs), *(g.iter for g in n.generators[1:])]:
                di(m, sau, t)
        else:
            for m in ast.iter_child_nodes(n):
                di(m, trong, t)
    for t, c in cay.items():
        if not t.rpartition('/')[2].startswith('mau'):  # tệp sinh dữ liệu mẫu chỉ chạy một lần
            di(c, False, t)
    return sorted(set(kq))


def cot_tim(cay):
    """['bảng.cột_id'] mà câu SQL trong mã dùng làm điều kiện tìm chính. Đã tìm theo một mã khác cùng lúc (o.customer_id=? AND o.user_id=?) hay theo khoảng ngày thì cột kia đủ nhanh rồi."""
    kq = set()
    for c in cay.values():
        for n in ast.walk(c):
            s = n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else ''.join(m.value for m in n.values if isinstance(m, ast.Constant)) if isinstance(n, ast.JoinedStr) else ''
            tim = set(re.findall(r'\b(?:WHERE|AND|ON)\s+(?:\w+\.)?(\w+_id)\s*(?:=\s*\?|IN\s*\()', s)) if 'WHERE' in s else ()
            if tim and not re.search(r'[<>]=?\s*\?', s) and len(set(re.findall(r'(\w*id|phone)\s*=\s*\?', s)) | tim) == 1:
                kq |= {f'{b}.{t}' for t in tim for b in re.findall(r'\b(?:FROM|JOIN|UPDATE)\s+(\w+)', s)}
    return sorted(kq)
