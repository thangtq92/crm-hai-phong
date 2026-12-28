"""Lần theo dữ liệu người dùng gửi lên (x.q, x.body) xem có bị ghép thẳng vào câu SQL không. Dùng trong ra_ma.py.

Nhãn của từng giá trị: xem ra_nhan.py. Coi là sạch: đã đổi ra số, đã so với danh sách trắng, tra trong bảng của mã, đi qua dấu ?. Không theo tệp tải lên (x.raw): qua nhiều lớp đọc tệp, báo ra toàn nhầm."""
import ast

from ra_nhan import BAN, DS, SACH, doc, gop, la_zip, phang, trong

SO = {'int', 'float', 'len', 'bool', 'round', 'abs', 'sum', 'isinstance', 'hash', 'ord', 'range', 'id', 'any', 'all', 'dumps', 'fromisoformat', 'strptime', 'isdigit', 'count', 'startswith', 'endswith', 'token_hex', 'hexdigest', 'execute', 'executemany', 'executescript'}
KIEM = {'fullmatch', 'fromisoformat', 'strptime'}  # sai dạng thì dừng, qua được là đúng dạng
HET = (ast.Raise, ast.Return, ast.Continue, ast.Break)


class Lan:
    def __init__(self, cay):
        self.kq, self.nho, self.ham, self.dang, self.da_chu = set(), {}, {}, [], {}
        for t, c in cay.items():
            for n in c.body:
                for f in n.body if isinstance(n, ast.ClassDef) else [n]:
                    if isinstance(f, ast.FunctionDef):
                        self.ham.setdefault(f.name, []).append((t, f))

    def chu(self, n):
        """Chữ của biểu thức, nhớ lại vì một chỗ được đi qua nhiều lần."""
        return self.da_chu.get(id(n)) or self.da_chu.setdefault(id(n), ast.unparse(n))

    def tim(self, f, t):
        """Các hàm của dự án mà lời gọi này có thể tới: gọi trần thì ưu tiên cùng tệp; mô-đun.hàm thì theo tên tệp."""
        if isinstance(f, ast.Name):
            ds = self.ham.get(f.id, [])
            return [h for h in ds if h[0] == t] or (ds if len(ds) < 4 else [])
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
            return [h for h in self.ham.get(f.attr, []) if h[0].endswith(f'/{f.value.id}.py')]
        return []

    def goi(self, t, f, ts, env=None, ban=False):
        """Chạy thử một hàm với nhãn của từng tham số. env: biến của hàm bao ngoài, nếu là hàm lồng. Trả (nhãn kết quả, nhãn tham số sau khi chạy, có chạm SQL không)."""
        k = (t, f.lineno, tuple(sorted(ts.items(), key=str)))
        if env is None and k in self.nho:
            return self.nho[k]
        if env is None:
            self.nho[k] = (SACH, ts, False)
        kh = Khung(self, t, ban or any(phang(v) for v in ts.values()), {**(env or {}), **ts})
        kh.khoi(f.body if isinstance(f, ast.FunctionDef) else [ast.Return(f.body)])
        r = (kh.tra if kh.tra is not None else SACH, {a: kh.env.get(a, SACH) for a in ts}, kh.cham)
        if env is None:
            self.nho[k] = r
        else:
            env.update({a: v for a, v in kh.env.items() if a in env and a not in ts})
        return r


class Khung:
    def __init__(self, lan, tep, ban, env):
        self.lan, self.tep, self.ban, self.env, self.tra, self.cham = lan, tep, ban, env, None, False

    def bao(self, n):
        """Bẩn từ tham số thì để nơi gọi nhận, vì chỗ cần sửa là chỗ đưa dữ liệu chưa lọc vào."""
        if self.ban:
            self.cham = True
        else:
            self.lan.kq.add((self.tep, n.lineno))

    # ----- câu lệnh -----
    def khoi(self, ds):
        """True nếu khối luôn thoát ra (return, raise...)."""
        for s in ds:
            if self.lenh(s):
                return True
        return False

    def nhanh(self, cac):
        """Chạy từng nhánh trên bản sao rồi gộp các nhánh không thoát."""
        goc, ra = self.env, []
        for sach, ds in cac:
            self.env = {**goc, **{k: SACH for k in sach}}
            if not self.khoi(ds):
                ra.append(self.env)
        self.env = goc
        if not ra:
            return True
        # nhãn sạch của x.q[...] chỉ giữ khi nhánh nào cũng đã so; biến thường vắng ở một nhánh thì lấy nhánh còn lại
        self.env = {k: self._gop_env([e[k] for e in ra if k in e]) for k in {k for e in ra for k in e} if k.isidentifier() or all(k in e for e in ra)}
        return False

    @staticmethod
    def _gop_env(ds):
        v = ds[0]
        for m in ds[1:]:
            v = m if isinstance(v, ast.AST) or isinstance(m, ast.AST) else gop(v, m)
        return v

    def lenh(self, s):
        if isinstance(s, HET):
            if isinstance(s, ast.Return) and s.value:
                v = self.tinh(s.value)
                self.tra = v if self.tra is None else gop(self.tra, v)
            elif isinstance(s, ast.Raise) and s.exc:
                self.tinh(s.exc)
            return True
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self.env[s.name] = s
            self.cham |= self.lan.goi(self.tep, s, {a.arg: SACH for a in s.args.args}, self.env, self.ban)[2]
        elif isinstance(s, (ast.Assign, ast.AnnAssign)):
            if s.value:
                v = s.value if isinstance(s.value, ast.Lambda) else self.tinh(s.value)
                for d in s.targets if isinstance(s, ast.Assign) else [s.target]:
                    self.gan(d, v)
        elif isinstance(s, ast.AugAssign):
            self.gan(s.target, gop(self.tinh(s.target), self.tinh(s.value)))
        elif isinstance(s, ast.If):
            self.tinh(s.test)
            dung, sai = self.so(s.test)
            return self.nhanh([(dung, s.body), (sai, s.orelse)])
        elif isinstance(s, (ast.For, ast.While)):
            for _ in range(2):
                self.lap(s.target, s.iter) if isinstance(s, ast.For) else self.tinh(s.test)
                self.nhanh([((), s.body), ((), [])])
            self.khoi(s.orelse)
        elif isinstance(s, ast.With):
            for i in s.items:
                v = self.tinh(i.context_expr)
                i.optional_vars and self.gan(i.optional_vars, v)
            return self.khoi(s.body)
        elif isinstance(s, ast.Try):
            het = self.nhanh([((), s.body + s.orelse), *(((), h.body) for h in s.handlers)])
            return self.khoi(s.finalbody) or het
        else:
            for m in ast.iter_child_nodes(s):
                isinstance(m, ast.expr) and self.tinh(m)
        return False

    def gan(self, d, v):
        if isinstance(d, (ast.Tuple, ast.List)):
            tung = v if type(v) is tuple and len(v) == len(d.elts) else [phang(v)] * len(d.elts)
            for a, b in zip(d.elts, tung):
                self.gan(a, b)
        elif isinstance(d, ast.Starred):
            self.gan(d.value, v)
        elif isinstance(d, ast.Subscript):
            if isinstance(d.value, ast.Name):
                self.env[d.value.id] = phang(self.tinh(d.value)) | (phang(self.tinh(d.slice)) & {'c'}) | trong(v)
        else:
            self.env[self.lan.chu(d)] = v

    def lap(self, d, it):
        v = self.tinh(it)
        if type(v) is tuple and v and all(type(i) is tuple and len(i) == len(v[0]) for i in v):
            v = DS(v[0] if len(v) == 1 else [frozenset().union(*map(phang, cot)) for cot in zip(*v)])
        if isinstance(v, DS):
            self.gan(d, tuple(v))
        elif isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) and it.func.attr == 'items' and isinstance(d, ast.Tuple) and len(d.elts) == 2:
            self.gan(d.elts[0], v & {'c'})  # tên cột do mã đặt, chỉ giá trị là của người dùng
            self.gan(d.elts[1], doc(v))
        elif la_zip(d, it):  # zip(tên cột của mã, giá trị gửi lên): mỗi biến chỉ nhận nhãn của đúng danh sách nó lấy
            for a, b in zip(d.elts, it.args):
                self.gan(a, phang(self.tinh(b)))
        else:
            self.gan(d, phang(v))

    def so(self, n):
        """(tên đã sạch nếu điều kiện đúng, tên đã sạch nếu sai) nhờ so với danh sách trắng hay kiểm dạng."""
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return self.so(n.operand)[::-1]
        if isinstance(n, ast.BoolOp):
            ds = [self.so(v) for v in n.values]
            return (set().union(*(d[0] for d in ds)), set()) if isinstance(n.op, ast.And) else (set(), set().union(*(d[1] for d in ds)))
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and not phang(self.tinh(n.comparators[0])):
            t = {self.lan.chu(n.left)}
            if isinstance(n.ops[0], (ast.In, ast.Eq, ast.NotIn, ast.NotEq)):
                return (t, set()) if isinstance(n.ops[0], (ast.In, ast.Eq)) else (set(), t)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            if n.func.attr in KIEM and n.args:
                return {self.lan.chu(n.args[-1])}, set()
            if n.func.attr == 'isdigit':
                return {self.lan.chu(n.func.value)}, set()
        return set(), set()

    # ----- biểu thức -----
    def tinh(self, n):
        ma = n.id if isinstance(n, ast.Name) else self.lan.chu(n) if isinstance(n, (ast.Attribute, ast.Subscript, ast.Call)) else ''
        if ma in self.env:
            v = self.env[ma]
            return SACH if isinstance(v, ast.AST) else v
        if isinstance(n, ast.Attribute):
            if n.attr in ('q', 'body') and self.lan.chu(n.value) in ('x', 'ctx', 'self.x'):
                return BAN
            return phang(self.tinh(n.value))
        if isinstance(n, (ast.Constant, ast.Name, ast.Lambda)):
            return SACH
        if isinstance(n, ast.Tuple):
            return tuple(self.tinh(e) for e in n.elts) if not any(isinstance(e, ast.Starred) for e in n.elts) else self.con(n)
        if isinstance(n, ast.List) and n.elts and all(isinstance(e, ast.Tuple) for e in n.elts) and len({len(e.elts) for e in n.elts}) == 1:
            return DS(frozenset().union(*map(phang, cot)) for cot in zip(*([self.tinh(m) for m in e.elts] for e in n.elts)))
        if isinstance(n, ast.Dict):
            k = frozenset().union(*(phang(self.tinh(a)) & {'c'} for a in n.keys if a))
            v = [phang(self.tinh(b)) for b in n.values]
            sao = frozenset().union(*(b for a, b in zip(n.keys, v) if a is None))
            return k.union(sao, *(trong(b) for a, b in zip(n.keys, v) if a))
        if isinstance(n, ast.Subscript):
            self.tinh(n.slice)
            v = self.tinh(n.value)
            if type(v) is tuple and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, int) and -len(v) <= n.slice.value < len(v):
                return v[n.slice.value]
            if isinstance(n.slice, ast.Slice) or isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, int) and 'c' not in phang(v):
                return v  # phần tử, đoạn của danh sách
            return doc(v)
        if isinstance(n, ast.IfExp):
            self.tinh(n.test)
            dung, sai = self.so(n.test)
            return gop(self.voi(dung, n.body), self.voi(sai, n.orelse))
        if isinstance(n, ast.BoolOp):
            sach, v = set(), SACH
            for m in n.values:
                v = gop(v, self.voi(sach, m)) if v else self.voi(sach, m)
                sach |= self.so(m)[0 if isinstance(n.op, ast.And) else 1]
            return v
        if isinstance(n, (ast.Compare, ast.UnaryOp)) or isinstance(n, ast.BinOp) and not isinstance(n.op, (ast.Add, ast.Mod, ast.Mult, ast.BitOr)):
            self.con(n)
            return SACH
        if isinstance(n, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            return self.gom(n)
        if isinstance(n, ast.NamedExpr):
            self.gan(n.target, self.tinh(n.value))
            return self.tinh(n.target)
        return self.loi_goi(n) if isinstance(n, ast.Call) else self.con(n)

    def con(self, n):
        return frozenset().union(*(phang(self.tinh(m)) for m in ast.iter_child_nodes(n) if isinstance(m, ast.expr)))

    def voi(self, sach, n):
        cu, self.env = self.env, {**self.env, **{k: SACH for k in sach}}
        v = self.tinh(n)
        self.env = cu
        return v

    def gom(self, n):
        cu, sach, self.env = self.env, set(), dict(self.env)
        for g in n.generators:
            self.lap(g.target, g.iter)
            for i in g.ifs:
                self.tinh(i)
                sach |= self.so(i)[0]
                self.env.update({k: SACH for k in sach})
        v = (phang(self.tinh(n.key)) & {'c'}) | trong(self.tinh(n.value)) if isinstance(n, ast.DictComp) else phang(self.tinh(n.elt))
        self.env = cu
        return v

    def loi_goi(self, n):
        f, ten = n.func, n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, 'id', '')
        vs = [self.tinh(a.value if isinstance(a, ast.Starred) else a) for a in n.args]
        kw = {k.arg: self.tinh(k.value) for k in n.keywords}
        nguon = self.tinh(f.value) if isinstance(f, ast.Attribute) else SACH
        if ten in ('execute', 'executemany', 'executescript') and vs:
            if 'c' in phang(vs[0]):
                self.bao(n)
            return SACH
        chung = frozenset().union(phang(nguon), *map(phang, vs), *map(phang, kw.values()))
        if ten in KIEM and n.args:
            self.env[self.lan.chu(n.args[-1])] = SACH if ten != 'fullmatch' else self.tinh(n.args[-1])
        if ten == 'dict' and isinstance(f, ast.Name):
            return frozenset().union(*map(phang, vs), kw.pop(None, SACH), *map(trong, kw.values()))
        if ten in SO:
            return SACH
        long_ = self.env.get(ten) if isinstance(f, ast.Name) else None
        ds = [(self.tep, long_)] if isinstance(long_, ast.AST) else self.lan.tim(f, self.tep)
        if ds and (chung or isinstance(long_, ast.AST)):
            return self.vao(n, ds, vs, kw, self.env if isinstance(long_, ast.AST) else None)
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and ten in ('append', 'extend', 'add', 'insert', 'update', 'setdefault'):
            self.env[f.value.id] = phang(nguon).union(*map(phang, vs), *map(trong, kw.values()))
            return SACH
        if ten in ('get', 'pop', 'values') and isinstance(f, ast.Attribute):  # tra trong bảng của mã: khóa lạ cũng chỉ ra giá trị có sẵn
            return gop(doc(nguon), phang(vs[1])) if len(vs) > 1 else doc(nguon)
        return chung & {'c'} if ten in ('join', 'keys') else chung

    def vao(self, n, ds, vs, kw, env):
        ra = None
        for t, f in ds:
            ts = [a.arg for a in f.args.posonlyargs + f.args.args]
            nhan = {**{a: SACH for a in ts}, **dict(zip(ts, vs)), **{k: v for k, v in kw.items() if k in ts or k in [a.arg for a in f.args.kwonlyargs]}}
            nhan.update({f.args.vararg.arg: frozenset().union(*map(phang, vs[len(ts):]))} if f.args.vararg else {})
            if f in self.lan.dang:  # hàm lồng tự gọi lại
                continue
            env is not None and self.lan.dang.append(f)
            v, sau, cham = self.lan.goi(t, f, nhan, env, env is not None and self.ban)
            env is not None and self.lan.dang.remove(f)
            if cham:
                self.bao(n)
            for a, b in zip(n.args, ts):
                if isinstance(a, ast.Name) and phang(sau.get(b, SACH)) - phang(self.env.get(a.id, SACH) if not isinstance(self.env.get(a.id), ast.AST) else SACH):
                    self.env[a.id] = sau[b]
            ra = v if ra is None else gop(ra, v)
        return SACH if ra is None else ra


def soi(cay):
    """cay: {tên tệp: ast}. Trả [(tệp, dòng)] nơi dữ liệu người dùng bị ghép vào câu SQL."""
    lan = Lan(cay)
    for ds in list(lan.ham.values()):
        for t, f in ds:
            lan.goi(t, f, {a.arg: SACH for a in f.args.args})
    return sorted(lan.kq)
