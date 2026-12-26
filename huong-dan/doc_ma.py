"""Đọc số, tên màn từ mã phần mềm mà không chạy mã đó, để bài hướng dẫn không tự chép số."""
import ast
import glob
import os
import re
from functools import lru_cache


@lru_cache(None)
def _hang(tep):
    """{TÊN: giá trị} các hằng số viết thẳng ở đầu tệp. Hằng nào phải tính mới ra thì không có mặt."""
    with open(tep, encoding='utf-8') as f:
        cay = ast.parse(f.read())
    ra = {}
    for n in cay.body:
        if not isinstance(n, ast.Assign):
            continue
        cap = [(n.targets[0], n.value)]
        if isinstance(n.targets[0], ast.Tuple) and isinstance(n.value, ast.Tuple):
            cap = list(zip(n.targets[0].elts, n.value.elts))
        for t, v in cap:
            if isinstance(t, ast.Name):
                try:
                    ra[t.id] = ast.literal_eval(v)
                except ValueError:
                    if isinstance(v, ast.Dict):  # có một mục phải tính: vẫn lấy các mục còn lại
                        ra[t.id] = {k.value: _thu(x) for k, x in zip(v.keys, v.values) if isinstance(k, ast.Constant)}
    return ra


def _thu(n):
    try:
        return ast.literal_eval(n)
    except ValueError:
        return None


def gia_tri(goc, chu):
    """'loi/crm/khach_cu.py:HAY_HOAN[1]' ra chữ để in. Danh sách nối bằng dấu phẩy, số có dấu chấm ngăn nghìn."""
    tep, _, ten = chu.partition(':')
    k = re.match(r'(\w+)((?:\[[^\]]+\])*)$', ten)
    if not k:
        raise ValueError('viết sai kiểu tệp:TÊN[mục]')
    v = _hang(os.path.join(goc, tep))[k[1]]
    for i in re.findall(r'\[([^\]]+)\]', k[2]):
        v = list(v) if i == '*' else v[int(i)] if isinstance(v, (list, tuple)) else v[i]
    if v is None:
        raise ValueError('không đọc được giá trị')
    if isinstance(v, (list, tuple)):
        return ', '.join(str(x) for x in v)
    return f'{v:,}'.replace(',', '.') if isinstance(v, int) else str(v)


@lru_cache(None)
def cac_man(goc):
    """{mã màn: tên hiện trên menu} của phần chung, Trung tâm và từng dự án."""
    ra = {}
    for mau in ('loi/web/js/*.js', 'trung_tam/web/js/*.js', 'du_an/*/web/**/*.js', 'du_an/*/*.js'):
        for f in glob.glob(os.path.join(goc, mau), recursive=True):
            with open(f, encoding='utf-8') as g:
                chu = re.sub(r'/\*.*?\*/', '', g.read(), flags=re.S)
            for ma, bien, ten in re.findall(r"App\.page\((?:'([\w-]+)'|(\w+)),\s*\{[^{}]{0,300}?\bten:\s*'([^']+)'", chu):
                k = ma or (re.search(rf"\b{bien}\s*=\s*'([\w-]+)'", chu) or [None, None])[1]
                if k:
                    ra[k] = ten
    return ra
