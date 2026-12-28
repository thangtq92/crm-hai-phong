"""Lớp một chiều: màn hình (api_*.py) gọi vào trong, tệp lớp trong không gọi ngược ra màn hình. Quy tắc ở CLAUDE.md, mục 2.

Đọc mã bằng ast, không chạy mã. Hai điều bị chặn:
  1. Tệp không phải api_*.py mà nạp từ api_*.py, kể cả nạp trong hàm.
  2. Tệp có thêm hàm @route viết câu SQL ngay trong hàm, so với mốc.
Chỗ cũ chưa sửa nằm ở moc_lop.json (phần chung: cạnh tệp này; phần riêng: du_an/<mã>/kiem/), chỉ được bớt.
Sửa bớt rồi thì chạy: python -X utf8 -B loi/kiem/lop.py ghi   (chỉ hạ mốc, không bao giờ nâng)"""
import ast
import json
import os
import re
import sys

LOI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOC = os.path.dirname(LOI)
SQL = re.compile(r'\s*(SELECT|INSERT|UPDATE|DELETE|REPLACE|WITH)\s', re.I)
BO = {'kiem', '__pycache__', 'web', 'lich-su'}


def nap_api(cay):
    """Tên các tệp api_* mà mã này nạp, ở đầu tệp hay trong hàm."""
    ra = set()
    for n in ast.walk(cay):
        if isinstance(n, ast.ImportFrom):
            ten = [(n.module or '').split('.')[-1], *(a.name for a in n.names)]
        elif isinstance(n, ast.Import):
            ten = [a.name.split('.')[-1] for a in n.names]
        else:
            continue
        ra |= {t for t in ten if t.startswith('api_')}
    return ra


def route_sql(cay):
    """Số hàm @route có câu SQL viết ngay trong hàm."""
    def la_route(d):
        f = d.func if isinstance(d, ast.Call) else d
        return getattr(f, 'id', getattr(f, 'attr', '')) == 'route'
    return sum(any(isinstance(c, ast.Constant) and isinstance(c.value, str) and SQL.match(c.value) for x in n.body for c in ast.walk(x))
               for n in ast.walk(cay) if isinstance(n, ast.FunctionDef) and any(map(la_route, n.decorator_list)))


def quet(thu_muc):
    """{tệp: {'nguoc': [...], 'sql': số}} của một thư mục mã, chỉ gồm tệp có chuyện."""
    ra = {}
    for g, ds, fs in os.walk(thu_muc):
        ds[:] = [d for d in ds if d not in BO]
        for f in fs:
            if not f.endswith('.py'):
                continue
            tep = os.path.join(g, f)
            with open(tep, encoding='utf-8-sig') as h:
                cay = ast.parse(h.read())
            d = {'nguoc': [] if f.startswith('api_') else sorted(nap_api(cay)), 'sql': route_sql(cay)}
            if any(d.values()):
                ra[os.path.relpath(tep, GOC).replace(os.sep, '/')] = d
    return ra


def khu():
    """[(các thư mục mã, tệp mốc)]: phần chung, rồi từng dự án có mã riêng."""
    da = os.path.join(GOC, 'du_an')
    rieng = [os.path.join(da, m) for m in sorted(os.listdir(da))] if os.path.isdir(da) else []
    return [([os.path.join(LOI, 'crm'), os.path.join(GOC, 'trung_tam')], os.path.join(LOI, 'kiem', 'moc_lop.json')),
            *(([d], os.path.join(d, 'kiem', 'moc_lop.json')) for d in rieng if os.path.isdir(d))]


def doc_moc(tep):
    if not os.path.isfile(tep):
        return {}
    with open(tep, encoding='utf-8') as f:
        return json.load(f)


def so_sanh(co, moc):
    """Các chỗ vượt mốc, viết thành câu dễ hiểu."""
    ra = []
    for tep, d in sorted(co.items()):
        m = moc.get(tep, {})
        ra += [f'{tep} nạp từ {a}.py: chuyển phần cần dùng xuống tệp lớp trong' for a in d['nguoc'] if a not in m.get('nguoc', {})]
        if d['sql'] > m.get('sql', 0):
            ra.append(f"{tep}: {d['sql']} hàm @route viết SQL trong hàm, mốc là {m.get('sql', 0)}: đưa câu truy vấn ra hàm riêng")
    return ra


def kiem(t):
    ca = {}
    for thu_muc, tep in khu():
        co, moc = {k: v for d in thu_muc if os.path.isdir(d) for k, v in quet(d).items()}, doc_moc(tep)
        ca.update(co)
        loi = so_sanh(co, moc)
        t.ok('lớp một chiều: ' + os.path.relpath(thu_muc[0], GOC).replace(os.sep, '/'), not loi, '; '.join(loi[:5]))
        t.ok('chỗ được miễn đều ghi lý do', all(ly for m in moc.values() for ly in m.get('nguoc', {}).values()))
    t.ok('có quét được mã', len(ca) > 20, len(ca))
    # Bài kiểm phải bắt được các kiểu vi phạm
    for ma in ('from .api_don import x', 'from . import api_don', 'from crm.api_don import x', 'import crm.api_don', 'def f():\n    from ..api_don import x'):
        t.ok('bắt được: ' + ma.split('\n')[-1].strip(), nap_api(ast.parse(ma)) == {'api_don'})
    t.ok('không bắt nhầm tệp thường', not nap_api(ast.parse('from .don_so import CHUA_THU\nfrom . import tro_api')))
    t.ok('bắt được SQL trong @route', route_sql(ast.parse("@route('GET','/a')\ndef a(x):\n    return x.db.execute(f'SELECT {1} FROM b')")) == 1)
    t.ok('gọi hàm riêng thì không tính', route_sql(ast.parse("def lay(db):\n    return db.execute('SELECT 1')\n@route('GET','/a')\ndef a(x):\n    return lay(x.db)")) == 0)
    t.ok('vượt mốc thì báo', len(so_sanh({'a.py': {'nguoc': ['api_b'], 'sql': 2}}, {'a.py': {'sql': 1}})) == 2)
    t.ok('bằng hoặc dưới mốc thì đạt', not so_sanh({'a.py': {'nguoc': ['api_b'], 'sql': 1}}, {'a.py': {'nguoc': {'api_b': 'lý do'}, 'sql': 1}}))


def ghi():
    """Hạ mốc theo mã hiện tại. Tệp chưa có mốc thì lập lần đầu; đã có thì không nhận chỗ mới, không nâng số."""
    for thu_muc, tep in khu():
        co, cu, moc = {k: v for d in thu_muc if os.path.isdir(d) for k, v in quet(d).items()}, doc_moc(tep), {}
        for f, d in sorted(co.items()):
            m = cu.get(f, {}) if cu else {'nguoc': dict.fromkeys(d['nguoc'], ''), 'sql': d['sql']}
            ng, so = {a: ly for a, ly in m.get('nguoc', {}).items() if a in d['nguoc']}, min(d['sql'], m.get('sql', 0))
            if ng or so:
                moc[f] = {**({'nguoc': ng} if ng else {}), **({'sql': so} if so else {})}
        if moc or cu:
            os.makedirs(os.path.dirname(tep), exist_ok=True)
            with open(tep, 'w', encoding='utf-8', newline='\n') as h:
                h.write('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in moc.items()) + '\n}\n')
            print(os.path.relpath(tep, GOC), len(moc), 'tệp,', sum(len(v.get('nguoc', {})) for v in moc.values()), 'chỗ gọi ngược,', sum(v.get('sql', 0) for v in moc.values()), 'hàm có SQL')


if __name__ == '__main__' and sys.argv[1:] == ['ghi']:
    ghi()
