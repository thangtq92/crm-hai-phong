"""Giao việc trong Chat nội bộ kèm chi tiết: ghi việc vào cuộc trò chuyện rồi mở luôn phiếu cho từng người phụ trách. Luật của phiếu nằm ở giao_viec, viec_them, viec_nguoi; ở đây chỉ nối hai bên."""
from types import SimpleNamespace

from . import giao_viec
from . import trao_doi as T
from .nen import Loi

MUC = ('xong_khi', 'mo_ta', 'muc', 'con', 'phoi', 'anh', 'link')


def doc(v):
    """Phần chi tiết gửi lên. Trả None nếu chỉ giao nhanh, không có mục nào được điền."""
    if v is None:
        return None
    if not isinstance(v, dict):
        raise Loi('Chi tiết việc chưa đúng')
    ct = {k: v[k] for k in MUC if v.get(k)}
    if any(not isinstance(ct[k], str if k in ('xong_khi', 'mo_ta') else list) for k in ct):
        raise Loi('Chi tiết việc chưa đúng')
    return ct or None


def mo(x, tin, nd, ai, han, ct):
    """Mở phiếu cho từng người trong ai, gọi trong khóa ghi: một phiếu hỏng thì bỏ cả lần giao."""
    if not han:
        raise Loi('Việc có chi tiết thì cần hạn. Chọn hạn cho việc này')
    nd = T.chu_thuong(nd)
    ten = nd.split('\n')[0][:120]
    mo_ta = '\n'.join(i for i in (nd if nd != ten else '', ct.get('mo_ta', '')) if i)
    if len(mo_ta) > 2000:
        raise Loi('Mô tả tối đa 2.000 chữ')
    da = {r[0] for r in x.db.execute('SELECT tk_id FROM tc_viec WHERE tin_id=? AND viec_id IS NOT NULL', (tin,))}  # gửi lại sau khi rớt mạng
    for i in ai:
        if i not in da:
            than = {**ct, 'mo_ta': mo_ta, 'ten': ten, 'han': han[:10], 'ai': i, 'tin': tin, 'phoi': ct.get('phoi', [])}
            giao_viec.luu(SimpleNamespace(body=than, user=x.user, db=x.db, q={}))
