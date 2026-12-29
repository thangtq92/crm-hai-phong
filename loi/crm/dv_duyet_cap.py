"""Duyệt nội bộ nhiều cấp của một hạng mục, tối đa 3 cấp. Hạng mục chỉ có một cấp thì chạy y luật cũ ở dich_vu.py.

Cấp 1 là duyet_id, cấp 2 và 3 là duyet2_id, duyet3_id. Suốt lúc chờ nội bộ duyệt, tt vẫn là 1; cap là số cấp đã duyệt trong lần gửi này, cap_ai ghi 'người:lúc,người:lúc'.
Cấp cuối duyệt thì mới sang khách hoặc xong. Trả sửa ở cấp nào cũng về đang làm, gửi lại thì duyệt từ cấp 1.
Từ hai cấp trở lên thì chỉ đúng người của cấp đang chờ bấm được. Cấp để trống, hoặc người của cấp đó đã nghỉ, mất quyền duyệt, thì ai có quyền duyệt cũng bấm được, trừ người đã giữ cấp khác."""
from . import dv_cung_lam as cl
from .core import Loi, doc_int

COT = ('duyet_id', 'duyet2_id', 'duyet3_id')
VE_DAU = {'cap': 0, 'cap_ai': ''}
DANG_CHO = 'CASE WHEN {h}tt<>1 OR {h}cap=0 THEN {h}duyet_id WHEN {h}cap=1 THEN {h}duyet2_id ELSE {h}duyet3_id END'  # người của cấp đang chờ, dùng trong SQL


def so_cap(h):
    return 3 if h.get('duyet3_id') else 2 if h.get('duyet2_id') else 1


def da_duyet(h):
    """[(người, lúc)] các cấp đã duyệt trong lần gửi gần nhất. Hạng mục một cấp thì trống."""
    return [(int(i), luc) for i, luc in (p.split(':', 1) for p in (h.get('cap_ai') or '').split(',') if p)]


def nguoi(h):
    """Người được ghi cho cấp đang chờ. Không ở bước chờ nội bộ duyệt thì là người duyệt cấp 1."""
    return h.get(COT[min(h.get('cap') or 0, 2)]) if h['tt'] == 1 else h.get('duyet_id')


def _khac(h):
    """Những người đã giữ cấp khác cấp đang chờ."""
    return {h.get(c) for i, c in enumerate(COT) if i != (h.get('cap') or 0)} | {i for i, _ in da_duyet(h)} - {None}


def duoc(h, uid, duyet):
    """Người này có duyệt được cấp đang chờ không. duyet: tập người có quyền duyệt."""
    if so_cap(h) < 2:
        return True
    if (dang := nguoi(h)) in duyet:
        return uid == dang
    return uid not in (khac := _khac(h)) or not duyet - khac - cl.nhom(h)


def nguoi_cho(h, duyet):
    """Một người cho phiếu giao việc của Trung tâm: người của cấp đang chờ, cấp để trống thì người đầu tiên duyệt được."""
    if so_cap(h) < 2 or h['tt'] != 1 or nguoi(h) in duyet:
        return nguoi(h)
    return next((i for i in sorted(duyet - cl.nhom(h)) if duoc(h, i, duyet)), None)


def qua(h, uid, luc, ten):
    """Bấm duyệt ở cấp đang chờ → (còn cấp sau không, phần phải ghi, câu lịch sử)."""
    so, cap = so_cap(h), h['cap'] + 1
    if so < 2:
        return False, {}, ten
    return cap < so, {'tt': 1, 'cap': cap, 'cap_ai': ','.join(p for p in (h['cap_ai'], f'{uid}:{luc}') if p)}, f'{ten} cấp {cap}/{so}'


def doc(cu, d, b, duyet):
    """Đọc cấp 2, 3 gửi lên. Không gửi thì giữ nguyên. d: phần đã đọc của hạng mục (lam_id, duyet_id)."""
    g, ds = cu or {}, [d['duyet_id']]
    for k in COT[1:]:
        i, giu = (doc_int(b[k] or 0, 'Người duyệt') or None) if k in b else g.get(k), g.get(k)
        if i and i == giu and i == d['lam_id'] != g.get('lam_id'):
            i = None  # người vừa nhận làm đang giữ một cấp duyệt: bỏ cấp đó
        if i and i != giu and i not in duyet:
            raise Loi('Người được chọn chưa có quyền duyệt. Đổi vai trò cho họ trước')
        ds.append(i)
    if ds[2] and not ds[1]:
        ds = [ds[0], ds[2], None]
    if d['lam_id'] and d['lam_id'] in ds[1:]:
        raise Loi('Người duyệt phải khác người làm')
    co = [i for i in ds if i]
    if len(co) != len(set(co)):
        raise Loi('Mỗi cấp duyệt phải là một người khác nhau')
    moi = dict(zip(COT, ds))
    if cu and cu['tt'] == 1 and cu['cap'] and (ds[:cu['cap']] != [cu[c] for c in COT[:cu['cap']]] or so_cap(moi) <= cu['cap']):
        raise Loi(f"Đã duyệt xong cấp {cu['cap']} nên không đổi cấp đó, không bỏ cấp đang chờ. Trả sửa rồi mới đổi được", 409)
    return {k: moi[k] for k in COT[1:]}


def nghi(h, cu, moi, duyet, lam):
    """Người duyệt cấp 2, 3 nghỉ: chuyển cho người nhận nếu hợp lệ, không thì bỏ cấp đó. Đang chờ duyệt thì giữ nguyên, lúc ấy ai có quyền duyệt cũng bấm thay được."""
    ds = [h['duyet2_id'], h['duyet3_id']]
    if cu not in ds and lam not in ds:
        return {}
    thay = moi if moi in duyet and moi != lam and moi not in (h['duyet_id'], *ds) else None
    ds = [None if i == lam else i if i != cu else thay or (i if h['tt'] == 1 else None) for i in ds]
    if ds[1] and not ds[0]:
        ds = [ds[1], None]
    return dict(zip(COT[1:], ds))


def hien(h):
    """Thêm cho màn: so_cap, cap_nay (cấp đang chờ), cho_id, ds_duyet [{id, luc}] theo từng cấp. Hạng mục một cấp chỉ có so_cap=1."""
    so, xong = so_cap(h), da_duyet(h)
    h['so_cap'] = so
    if so > 1:
        h |= {'cap_nay': min(h['cap'] + 1, so), 'cho_id': nguoi(h), 'ds_duyet': [{'id': xong[i][0] if i < len(xong) else h[COT[i]], 'luc': xong[i][1] if i < len(xong) else ''} for i in range(so)]}
    h.pop('cap_ai', None)
    return h
