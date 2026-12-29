"""Soi nhanh mã Python và JavaScript: python3 ra_nhanh.py <thư mục>
Chỉ in tệp:dòng, không in nội dung dòng nghi có khóa. Kết quả là chỗ cần đọc lại, không phải kết luận: có báo thừa và có bỏ sót."""
import ast
import os
import re
import sys

BO = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build'}
KHOA = re.compile(r'''sk-(?:ant|proj|live)-[\w-]{16,}|\bEAA[A-Za-z0-9]{40,}|\bAIza[\w-]{30,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bAKIA[A-Z0-9]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----
|(?i:password|passwd|secret|token|api_?key|mat_?khau)\w{0,12}["']?\]?\s*[=:]\s*["'](?=[^"']*\d)(?=[^"']*[A-Za-z])[^"'\s{}<>/().,]{10,}["']''', re.X)
SQL = re.compile(r'(?i)^\s*(select\s.+\sfrom\s|insert\s+(or\s+\w+\s+)?into\s|update\s.+\sset\s|delete\s+from\s)', re.S)
HTML = re.compile(r'\.innerHTML\s*\+?=\s*(?!\s*["\']["\']\s*;?\s*$)|document\.write\(|\beval\(')
DAI = 300


def chu_ghep(n):
    """Phần chữ của một chuỗi được ghép lúc chạy (f-string, +, %, format). None nếu là chuỗi thường."""
    if isinstance(n, ast.JoinedStr):
        c = ''.join(v.value if isinstance(v, ast.Constant) else ' ? ' for v in n.values)
        return c if any(isinstance(v, ast.FormattedValue) for v in n.values) else None
    if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Mod)):
        t = [i.value for i in ast.walk(n) if isinstance(i, ast.Constant) and isinstance(i.value, str)]
        return ' ? '.join(t) if t and any(isinstance(i, (ast.Name, ast.Call, ast.Attribute, ast.Subscript)) for i in ast.walk(n)) else None
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'format' and isinstance(n.func.value, ast.Constant):
        return str(n.func.value.value)
    return None


def soi_py(chu):
    kq, cay = [], ast.parse(chu)
    for n in ast.walk(cay):
        c = chu_ghep(n)
        if c and SQL.search(c):
            kq.append((n.lineno, 'SQL ghép chuỗi: kiểm phần ghép có phải hằng số hay danh sách trắng'))
        if isinstance(n, (ast.For, ast.While)):
            for i in (j for b in n.body for j in ast.walk(b)):
                if isinstance(i, ast.Call) and isinstance(i.func, ast.Attribute) and i.func.attr == 'execute':
                    kq.append((i.lineno, 'Truy vấn trong vòng lặp: gộp thành một lượt được không'))
        if isinstance(n, ast.ExceptHandler) and all(isinstance(i, ast.Pass) for i in n.body) and (n.type is None or getattr(n.type, 'id', '') in ('Exception', 'BaseException')):
            kq.append((n.lineno, 'Nuốt mọi lỗi mà không ghi lại'))
    return kq


def soi(ten, chu):
    kq = [(i, 'Nghi có khóa hoặc mật khẩu viết trong mã') for i, d in enumerate(chu.splitlines(), 1) if KHOA.search(d)]
    if ten.endswith('.py'):
        try:
            kq += soi_py(chu)
        except SyntaxError as e:
            kq.append((e.lineno or 1, 'Tệp lỗi cú pháp'))
    else:
        kq += [(i, 'Đưa chữ thẳng vào HTML hoặc eval: đã mã hóa chưa') for i, d in enumerate(chu.splitlines(), 1) if HTML.search(d)]
    n = chu.count('\n') + 1
    if n > DAI:
        kq.append((1, f'Tệp dài {n} dòng, nên tách khi có dịp sửa'))
    return sorted(set(kq))


def main(goc):
    if not os.path.isdir(goc):
        sys.exit(f'Không thấy thư mục {goc}')
    tong = tep = 0
    for d, con, ds in os.walk(goc):
        con[:] = sorted(c for c in con if c not in BO)
        for t in sorted(ds):
            if t.endswith(('.py', '.js', '.mjs', '.ts')):
                p = os.path.join(d, t)
                with open(p, encoding='utf-8', errors='replace') as f:
                    kq = soi(t, f.read())
                tep += 1
                tong += len(kq)
                for dong, vi in kq:
                    print(f'{os.path.relpath(p, goc)}:{dong}  {vi}')
    print(f'\nĐã đọc {tep} tệp, {tong} chỗ cần xem lại.')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
