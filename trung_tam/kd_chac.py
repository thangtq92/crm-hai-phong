"""Mục nào ở Lỗi soi ban đêm được chọn sẵn cho chủ dự án: chỉ mục đủ hết các điều dưới đây, thiếu một điều hoặc không đọc ra được thì để trống. kiem_dem.py gọi.

Danh sách ở đây là phần ĐƯỢC PHÉP (tên hàm nền, tên bảng, cách dùng x), không phải phần cấm: gặp thứ chưa khai thì coi là chưa chắc. Thêm vào danh sách phải có lý do vì sao thứ đó không dính quyền, tiền, khách, tài khoản, cài đặt, tin nhắn.
Đường được coi là chắc khi: có thật trong mã, mọi cách gọi đều là GET, ai đăng nhập cũng thấy như nhau, và lần theo mã nguồn từng hàm nó gọi thì chỉ gặp phần được phép."""
import ast
import functools
import json
import os
import re

from . import cau_truc, ct_vet, kd_soan as S, nen

# Hàm của nen.py không tự đọc dữ liệu, không biết ai đang gọi. db chỉ mở kết nối, bảng nào được đọc thì xét ở câu SQL
NEN_LANH = {'route', 'Loi', 'chuoi', 'so_nguyen', 'rows', 'one', 'db', 'bay_gio', 'hom_nay', 'lui_ngay'}
MO_DUN = {'json', 're', 'datetime', 'math', 'collections', 'functools', 'itertools', 'time'}
BANG_LANH = {'ngay_le', 'tin_tuc'}  # ngày lễ chung, tin lấy từ báo: ai cũng xem như nhau
X_LANH = {'q'}  # hàm nhận x chỉ được dùng x.q; x.user, x.co, x.la, x.db hay đưa cả x đi nơi khác là chưa chắc
DUNG_CHAC = {'len', 'str', 'int', 'float', 'bool', 'list', 'dict', 'set', 'tuple', 'sorted', 'min', 'max', 'sum', 'any', 'all', 'zip', 'enumerate', 'range', 'round', 'abs', 'map', 'filter', 'reversed', 'isinstance', 'next', 'iter', 'frozenset',
             'True', 'False', 'None', 'ValueError', 'KeyError', 'TypeError', 'Exception', 'StopIteration', 'print', 'repr', 'divmod', 'slice'}
CAM = re.compile(r'\b(?:DELETE|INSERT|UPDATE|REPLACE|DROP|ALTER|ATTACH|PRAGMA)\b|\b(?:pham_vi|duoc_xem|nguoi_dung|tai_khoan|vai_he_thong|403)\b')
XUONG_SONG = 15  # tệp có từ ngần này tệp khác dùng tới: sửa ở đó là đụng nhiều chức năng
SAU = 200  # số hàm tối đa lần theo


@functools.lru_cache(64)
def _doc(duong, dau):
    """Cây mã, tên nạp vào, và phần tên -> đoạn mã ở cấp ngoài cùng của một tệp. dau: giờ sửa tệp, đổi là đọc lại."""
    with open(duong, encoding='utf-8') as f:
        cay = ast.parse(f.read())
    ten = {}
    for n in cay.body:
        for t in ([n.name] if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else [t.id for g in getattr(n, 'targets', [getattr(n, 'target', None)]) for t in ast.walk(g) if isinstance(t, ast.Name)] if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)) else []):
            ten.setdefault(t, []).append(n)  # gán hai nơi thì xét cả hai
    return cay, ct_vet.ham_tep(cay, lambda _: ())[1], ten


def _mo(tep):
    goc, *phan = tep.split('/')
    duong = os.path.join({'loi': nen.LOI, 'trung_tam': cau_truc.DAY, 'du_an': nen.DU_AN}[goc], *phan)
    return _doc(duong, os.stat(duong).st_mtime_ns)


def _noi_nap(tep, m, co):
    """Tệp cùng thư mục mà lệnh nạp kiểu `from . import a`, `from .a import b` trỏ tới. Kiểu khác thì None."""
    cham, phan, _ = m
    return next((t for n in (len(phan), len(phan) - 1) if cham == 1 and n > 0 and (t := '/'.join([tep.rpartition('/')[0], *phan[:n]]) + '.py') in co), None)


def _doan_lanh(n, tep, co, nap, ten):
    """(đoạn mã này chỉ dùng phần được phép, [(tệp, tên) phải xét tiếp])."""
    tiep, rieng, cha = [], set(), {}
    for x in ast.walk(n):
        for y in ast.iter_child_nodes(x):
            cha[y] = x
        if isinstance(x, ast.arg):
            rieng.add(x.arg)
        elif isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store) and cha.get(x) is not None:
            rieng.add(x.id)
        elif isinstance(x, (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.Delete, ast.With, ast.AsyncWith, ast.Await, ast.Yield, ast.YieldFrom)):
            return False, []
        elif isinstance(x, ast.FunctionDef) and x is not n:
            rieng.add(x.name)
    for x in ast.walk(n):
        if isinstance(x, ast.JoinedStr) and re.search(r'\b(?:FROM|JOIN)\s*$', ''.join(v.value if isinstance(v, ast.Constant) else '\0' for v in x.values).split('\0')[0], re.I) or isinstance(x, ast.Constant) and isinstance(x.value, str) and re.search(r'\b(?:FROM|JOIN)\s*$', x.value):
            return False, []  # tên bảng ghép lúc chạy, không đọc ra được
        if isinstance(x, ast.Constant) and isinstance(x.value, str) and re.search(r'\bSELECT\b', x.value) and set(re.findall(r'\b(?:FROM|JOIN)\s+(\w+)', x.value, re.I)) - BANG_LANH:
            return False, []
        if isinstance(x, ast.Attribute) and x.attr.startswith('__'):
            return False, []
        if not isinstance(x, ast.Name) or not isinstance(x.ctx, ast.Load):
            continue
        c = cha.get(x)
        thuoc = c.attr if isinstance(c, ast.Attribute) else ''
        if x.id == 'x' and x.id in rieng:
            if thuoc not in X_LANH:
                return False, []
        elif x.id in rieng:
            continue
        elif x.id in ten:
            tiep.append((tep, x.id))
        elif x.id in nap:
            m = nap[x.id]
            if not m[0] and m[1][0] in MO_DUN:
                continue
            u = _noi_nap(tep, m, co)
            if not u:
                return False, []
            goi = thuoc if u.rsplit('/', 1)[-1][:-3] == m[1][-1] else m[1][-1]  # nạp cả tệp thì tên hàm đứng sau dấu chấm
            if u == 'trung_tam/nen.py':
                if goi not in NEN_LANH:
                    return False, []
            else:
                tiep.append((u, goi))
        elif x.id not in DUNG_CHAC:
            return False, []
    return True, tiep


def nguon_lanh(tep, dong, co, xuong):
    """Đọc mã nguồn hàm nhận ở tep:dong và mọi hàm nó gọi. Không đọc được, gặp tệp xương sống hay thứ chưa khai thì False."""
    try:
        dau = [n.name for n in _mo(tep)[0].body if isinstance(n, ast.FunctionDef) and min([n.lineno, *(d.lineno for d in n.decorator_list)]) <= dong <= n.end_lineno]
        if len(dau) != 1:
            return False
        hang, da = [(tep, dau[0])], set()
        while hang:
            if (k := hang.pop()) in da:
                continue
            da.add(k)
            if len(da) > SAU or k[0] in xuong or S.nhay(*k):
                return False
            _, nap, ten = _mo(k[0])
            if k[1] not in ten:
                return False
            for n in ten[k[1]]:
                if CAM.search(ast.unparse(n)):
                    return False
                duoc, tiep = _doan_lanh(n, k[0], co, nap, ten)
                if not duoc:
                    return False
                hang += tiep
        return True
    except (OSError, SyntaxError, ValueError, KeyError, RecursionError):
        return False


def _xuong():
    """Tệp xương sống theo bản đồ mã, None nếu chưa đọc xong."""
    d = S.cau_truc.doc()[0]
    return d and {t for t, x in d['tep'].items() if x.get('noi', XUONG_SONG) >= XUONG_SONG or t.rsplit('/', 1)[-1].partition('.')[0] in d.get('chung', ())}


def duong_lanh(that, ma, duong):
    """duong: '/api/x', không kèm cách gọi. Mọi cách gọi của nó ở dự án đó đều đủ điều kiện."""
    co, xuong = S._anh_em(that[0], ma, duong), _xuong()
    return bool(co) and xuong is not None and all(
        k[1].startswith('GET ') and x[2] == [''] and not {b.removeprefix('tt:') for b in x[3]} - BANG_LANH and not S.nhay(k[1], x[0]) and nguon_lanh(x[0], x[1], that[1], xuong) for k, x in co.items())


def _vet_lanh(that, ma, duong, dau, web):
    """Có dấu vết, dòng nào nêu tệp cũng đối chiếu được, không tệp nào là xương sống hay phần nhạy. Lỗi trình duyệt: mọi tệp phải nằm trong TEP_MAN. Lỗi máy chủ: phần nhận yêu cầu, đứng trước tệp của đường đó, chỉ là lối vào nên không tính."""
    if web and not S.vet_man(that[1], dau):
        return False
    co, xuong = {x[0] for x in S._anh_em(that[0], ma, duong).values()}, _xuong()
    if not web:
        dau = dau[next((i for i, v in enumerate(dau) if v.partition(':')[0] in co), len(dau)):]
    ds = [S._tep_vet(that[1], [v], 'js' if web else 'py') for v in dau if re.search(r'\.\w{1,4}:\d', v)]
    return bool(ds) and xuong is not None and all(v and not any(t in xuong or S.nhay(t) for t, _ in v) for v in ds)


def chac(r, that, so):
    """Mục này được chọn sẵn không. Chưa đọc xong mã, lỗi vừa đổi, hay từng giao, từng bỏ qua thì không."""
    loai, ma, cho = r['khoa'].partition('-')[0], r['ma'], json.loads(r['cho'])
    if not that[0] or loai not in S.LOAI or r['yc'] or r['bo_muc'] or S.nhay(cho.get('duong'), cho.get('tep'), cho.get('vet')):
        return False
    if loai != 'su_co':
        duong = r['khoa'].removeprefix(f'{loai}-{ma}-')
        return duong.startswith('GET ') and duong_lanh(that, ma, duong[4:])
    e = so[0].get(int(r['khoa'][6:]))
    if not e or e['tt'] != 'moi' or e['loai'] not in S.TEN_LOI:
        return False
    web, dau, duong = e['nguon'] != 'may-chu', json.loads(e['dau']), sorted(S.duong_trong(e['noi'])[0])
    if len(duong) != 1 or S.nhay(e['noi'], e['loai'], e['loi'], *dau) or web and (e['nguoi'] < S.IT_NGUOI or (ma, duong[0]) not in so[2]):
        return False
    return _vet_lanh(that, ma, duong[0], dau, web) and duong_lanh(that, ma, duong[0])
