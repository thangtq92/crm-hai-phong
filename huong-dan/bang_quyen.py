"""Bảng quyền của từng loại dự án và của Trung tâm, tính từ chính phần mềm lúc dựng tài liệu. Bài viết {{quyen:<loại>:<bảng>}}.

Bài công khai không nêu tên dự án, nên mỗi loại lấy một dự án đại diện: các dự án cùng loại có chung bộ quyền, kiem.py canh điều đó.
"""
import ast
import json
import os
import re
import subprocess
import sys
from functools import lru_cache

import doc_ma

LOAI = {'ban-hang': 'an-cung', 'quang-cao': 'msmile', 'dich-vu': 'eia'}
RIENG = ('vinalift',)  # dự án có thêm nhóm quyền, vai trò chỉ mình nó dùng: khai ở du_an.json, tài liệu chung không tả
MA = r'''
import importlib, json, sys
sys.path.insert(0, sys.argv[1])
from crm import quyen as q
vai = {k: (v[0], v[1], sorted(q.QUAN_LY if k == 'quanly' else q.hieu_luc(v[2]))) for k, v in q.CO_SAN.items()}
nhom = [(n, [x for x in ds if x[0] not in q.KHONG_BAY]) for n, ds in q.NHOM]
print(json.dumps(dict(nhom=nhom, vai=vai, can=q.CAN, ten=q.TEN), ensure_ascii=False))
'''


@lru_cache(None)
def doc(goc, du_an):
    moi = {k: v for k, v in os.environ.items() if not k.startswith(('CRM_', 'HP_'))}  # dựng ở máy nào cũng ra một bảng
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, os.path.join(goc, 'loi')], capture_output=True, text=True, encoding='utf-8',
                       env={**moi, 'CRM_DU_AN': os.path.join(goc, 'du_an', du_an)}, timeout=60)
    if r.returncode:
        raise ValueError(f'không tính được quyền của {du_an}: {r.stderr[-300:]}')
    return json.loads(r.stdout)


def doc_chung(goc, du_an):
    """Như doc, bỏ phần riêng của dự án trong RIENG, để còn so được với bảng của loại."""
    d = doc(goc, du_an)
    if du_an not in RIENG:
        return d
    with open(os.path.join(goc, 'du_an', du_an, 'du_an.json'), encoding='utf-8-sig') as f:
        kb = json.load(f)
    bo = {q[0] for _, ds in kb.get('quyen', []) for q in ds}
    return dict(nhom=[n for n in d['nhom'] if not {q[0] for q in n[1]} <= bo], vai={k: [*v[:2], [q for q in v[2] if q not in bo]] for k, v in d['vai'].items() if k not in kb.get('vai_tro', {})},
                can={k: v for k, v in d['can'].items() if k not in bo}, ten={k: v for k, v in d['ten'].items() if k not in bo})


def _hang(o):
    return '| ' + ' | '.join(x.replace('|', ',') for x in o) + ' |'


def _bang(dau, ds):
    return '\n'.join([_hang(dau), '|' + '---|' * len(dau), *map(_hang, ds)])


def _tep(goc, t):
    with open(os.path.join(goc, 'trung_tam', t), encoding='utf-8') as f:
        return f.read()


def he_thong(goc, kieu):
    """'man' màn quản trị nào mở cho vai hệ thống nào (tai_khoan.toi); 'viec' bảng Vai nào làm gì ở màn Tài khoản."""
    if kieu == 'viec':
        js = _tep(goc, 'web/js/ns-luong.js')
        vai, ds = (ast.literal_eval(re.search(rf'^  const {t} = (\[.*?\]);$', js, re.S | re.M)[1]) for t in ('VAI', 'QUYEN'))
        return _bang(['Việc', *vai], [[x or 'Không' for x in d] for d in ds])
    ten = ast.literal_eval(re.search(r"^VAI = (\{.*\})$", _tep(goc, 'nen.py').replace("'Chủ công ty' if os.environ.get('HP_KHACH') else ", ''), re.M)[1])
    man = ast.literal_eval(re.search(r"^    man = (\{'chu':.*?\})\[v\]$", _tep(goc, 'tai_khoan.py'), re.M)[1])
    co = doc_ma.cac_man(goc)
    return _bang(['Màn quản trị', 'Ai mở được'], [[co[m], '; '.join(ten[v] for v in ten if m in man[v])] for m in dict.fromkeys(m for v in ten for m in man[v]) if m in co])


def bang(goc, chu):
    """'ban-hang:vai' các vai trò; 'ban-hang:quyen' mỗi quyền thuộc vai nào, chia theo nhóm; 'ban-hang:kem' quyền phải bật cùng quyền khác.
    'quang-cao:them' chỉ các quyền loại này có thêm so với bán hàng chung; 'quang-cao:bot' tên các quyền không có. 'he-thong:man', 'he-thong:viec': xem he_thong."""
    loai, _, kieu = chu.partition(':')
    if loai == 'he-thong' and kieu in ('man', 'viec'):
        return he_thong(goc, kieu)
    if loai not in LOAI:
        raise ValueError(f'không có loại dự án {loai}')
    d = doc(goc, LOAI[loai])
    if kieu == 'vai':
        return _bang(['Vai trò', 'Dùng cho ai', 'Phạm vi', 'Thêm, sửa'], [[t, m, 'Cả dự án' if 'xem_het' in q else 'Phần của mình', 'Có' if 'ghi' in q else 'Chỉ xem'] for t, m, q in d['vai'].values()])
    goc_bh = {x[0]: x for _, ds in doc(goc, LOAI['ban-hang'])['nhom'] for x in ds}
    if kieu == 'bot':
        co = {x[0] for _, ds in d['nhom'] for x in ds}
        return ', '.join(t for k, t, _ in goc_bh.values() if k not in co)
    if kieu in ('quyen', 'them'):
        khac = {k: v for k, v in d['vai'].items() if k != 'quanly'}

        def ai(q):
            co = [t for t, _, ds in khac.values() if q in ds]
            return 'Mọi vai trò' if len(co) == len(khac) else '; '.join(co) or f'Chỉ {d["vai"]["quanly"][0]}'
        nhom = [(n, m) for n, ds in d['nhom'] if (m := [x for x in ds if kieu == 'quyen' or x[0] not in goc_bh])]
        return '\n\n'.join(f'### {n}\n\n' + _bang(['Quyền', 'Vai trò có sẵn quyền này', 'Nói thêm'], [[t, ai(k), g] for k, t, g in ds]) for n, ds in nhom)
    if kieu == 'kem':
        bay = [(k, t) for _, ds in d['nhom'] for k, t, _ in ds]
        return _bang(['Muốn bật', 'Phải bật cùng'], [[t, '; '.join(d['ten'][x] for x in d['can'][k])] for k, t in bay if d['can'].get(k, ['ghi']) != ['ghi']])  # quyền chỉ cần Thêm và sửa dữ liệu thì bài nói bằng một câu
    raise ValueError(f'không có bảng {kieu}')
