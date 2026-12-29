"""Khớp tên người trên bảng cũ với hai bên: tài khoản nội bộ (users) và người phía khách (dv_dt). dv_nhap.py gọi.

Mã người ở đây: số là tài khoản nội bộ, 'k3' là người phía khách mã 3. Tên trùng, trong một bên hay giữa hai bên, thì không tự khớp: người nhập chọn.
Không tự tạo tài khoản hay người phía khách."""
import json
import re

from . import dv_ht as H, dv_mkt as M
from .core import Loi, bo_dau, rows

NGUOI = {'lam': 'Người làm', 'lam2': 'Người làm video, bản nháp', 'dang': 'Người đăng', 'duyet': 'Người duyệt', 'gs': 'Người giám sát', 'ho_tro': 'Người hỗ trợ'}
TOI_DA = 40  # số tên đọc trong một ô


def tach_ten(s):
    """Các tên trong một ô, ngăn bằng dấu phẩy, chấm phẩy, xuống dòng hoặc dấu cộng có cách hai bên."""
    return [t for t in (re.sub(r'^@', '', p).strip() for p in re.split(r'[,;\n]+|\s+\+\s+', s or '')) if t][:TOI_DA]


def khop(x):
    """({tên bỏ dấu: mã, hoặc None khi trùng}, tập tên phía khách mà người nhập chưa có quyền giao)."""
    kq, khach = {}, set()
    for i, ten in x.db.execute('SELECT id,name FROM users WHERE active=1'):
        k = bo_dau(ten)
        kq[k] = None if k in kq else i
    for i, ten in x.db.execute('SELECT id,ten FROM dv_dt WHERE bo=0'):
        k = bo_dau(ten)
        khach |= set() if k in kq else {k}
        kq[k] = None if k in kq else f'k{i}'
    if x.co('dt_moi'):
        return kq, set()
    return {k: None if isinstance(v, str) else v for k, v in kq.items()}, khach


def doc_chon(x, chon):
    """{tên: mã} người nhập đã chọn → {tên bỏ dấu: mã}. Trống là cố ý để vào ghi chú."""
    if not isinstance(chon, dict) or len(chon) > 500:
        raise Loi('Danh sách người chọn không hợp lệ')
    kq = {}
    for ten, v in chon.items():
        if isinstance(v, str) and v[:1] == 'k':
            if not x.co('dt_moi'):
                raise Loi('Giao việc cho người phía khách cần quyền Quản lý người phía khách', 403)
            i = H.doc_dt(x.db, v[1:], 'Người được chọn')
            kq[bo_dau(str(ten))] = i and f'k{i}'
        else:
            kq[bo_dau(str(ten))] = M.doc_nguoi(x.db, v, 'Người được chọn')
    return kq


def xem(x, ten_nguoi):
    """[{ten, id, vi_sao}] cho màn xem trước. vi_sao: trung (có từ hai người cùng tên) | quyen (tên ở phía khách, người nhập chưa giao được cho khách)."""
    tk, chan = khop(x)
    return [{'ten': t, 'id': tk.get(k), 'vi_sao': 'quyen' if k in chan else 'trung' if k in tk and tk[k] is None else ''} for k, t in sorted(ten_nguoi.items())]


class Ai:
    """Người ở từng cột của một dòng. u, k: {cột: [mã]} phía mình, phía khách; du: {cột: mọi tên đều đã khớp}; la: tên chưa khớp ai."""

    def __init__(self, v, chon, tk):
        self.u, self.k, self.du, self.la = {}, {}, {}, []
        for m in NGUOI:
            ten = tach_ten(v.get(m))
            ma = [chon[bo_dau(t)] if bo_dau(t) in chon else tk.get(bo_dau(t)) for t in ten]
            co = [i for i in dict.fromkeys(ma) if i]
            self.u[m], self.k[m] = [i for i in co if not isinstance(i, str)], [int(i[1:]) for i in co if isinstance(i, str)]
            self.du[m] = all(ma)
            self.la += [t for t, i in zip(ten, ma) if not i]
        self.la = list(dict.fromkeys(self.la))

    def moi_khach(self, *cot):
        return list(dict.fromkeys(i for m in cot or NGUOI for i in self.k[m]))


class Ten:
    """Tên hai bên, đọc một lần cho cả loạt dòng."""

    def __init__(self, db):
        self.u = dict(db.execute('SELECT id,name FROM users').fetchall())
        ds = rows(db.execute('SELECT id,ten,vai,bo FROM dv_dt'))
        self.k = {r['id']: r['ten'] for r in ds}
        self.duyet, self.lam = ({r['id'] for r in ds if not r['bo'] and H.VAI[r['vai']][n]} for n in (2, 3))

    def nguoi(self, u=(), k=()):
        """'An, Bình (khách)'. Không có ai thì trống."""
        return ', '.join([*(self.u.get(i, '') for i in u if i), *(f'{self.k.get(i, "")} (khách)' for i in k if i)])


def sot(ai, ten, da_u, da_k=None):
    """Các câu nói rõ người đã khớp mà không có chỗ ghi ở vai của họ. da_u, da_k: {cột: tập mã đã ghi}."""
    kq = []
    for m, t in NGUOI.items():
        u, k = ([i for i in ds[m] if i not in (da or {}).get(m, ())] for ds, da in ((ai.u, da_u), (ai.k, da_k)))
        if u or k:
            kq.append(f'{t} khác trên bảng cũ: {ten.nguoi(u, k)}')
    return kq


def cu_vai(cu):
    return json.loads(cu['dt'] or '{}')
