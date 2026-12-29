"""Duyệt nội bộ nhiều cấp của một hạng mục, tối đa 3 cấp. Hạng mục chỉ có một cấp thì chạy y luật cũ ở dich_vu.py.

Cấp 1 là duyet_id, cấp 2 và 3 là duyet2_id, duyet3_id. Suốt lúc chờ nội bộ duyệt, tt vẫn là 1; cap là số cấp đã duyệt trong lần gửi này, cap_ai ghi 'người:lúc,người:lúc'.
Cấp cuối duyệt thì mới sang khách hoặc xong. Trả sửa ở cấp nào cũng về đang làm, gửi lại thì duyệt từ cấp 1.
Mỗi cấp có thể có nhiều người duyệt: người chính ở cột trên, người duyệt thêm ở dv_ph loai 'd1', 'd2', 'd3'. Mọi người của cấp đều phải duyệt mới qua cấp, trừ khi mot_ky=1: một người duyệt là đủ. dong_ai ghi 'cấp:người:lúc' của từng người đã duyệt trong lần gửi này.
Từ hai cấp trở lên, hoặc một cấp có nhiều người, thì chỉ đúng người của cấp đang chờ bấm được. Cấp để trống, hoặc người của cấp đó đã nghỉ, mất quyền duyệt, thì ai có quyền duyệt cũng bấm được, trừ người đã giữ cấp khác."""
from . import dv_cung_lam as cl
from .core import Loi, chen, doc_int, rows

COT = ('duyet_id', 'duyet2_id', 'duyet3_id')
VE_DAU = {'cap': 0, 'cap_ai': '', 'dong_ai': ''}
THEM = 4  # số người duyệt thêm tối đa của mỗi cấp, ngoài người chính
DANG_CHO = 'CASE WHEN {h}tt<>1 OR {h}cap=0 THEN {h}duyet_id WHEN {h}cap=1 THEN {h}duyet2_id ELSE {h}duyet3_id END'  # người của cấp đang chờ, dùng trong SQL


def so_cap(h):
    return 3 if h.get('duyet3_id') else 2 if h.get('duyet2_id') else 1


def dong(h):
    """{cấp: [người duyệt thêm]} đọc từ cột ky_them."""
    ra = {1: [], 2: [], 3: []}
    for p in (h.get('ky_them') or '').split(','):
        if p:
            k, i = p.split(':')
            ra[int(k)].append(int(i))
    return {k: sorted(v) for k, v in ra.items()}


def nhieu(h):
    """Có từ hai người duyệt trở lên, ở cùng cấp hay khác cấp."""
    return so_cap(h) > 1 or bool(h.get('ky_them'))


def _tap(h, k):
    """Người chính và người duyệt thêm của cấp k."""
    return {h.get(COT[k - 1]), *dong(h)[k]} - {None}


def _ky(h, k):
    """{người: lúc} đã duyệt ở cấp k trong lần gửi này."""
    return {int(i): luc for c, i, luc in (p.split(':', 2) for p in (h.get('dong_ai') or '').split(',') if p) if int(c) == k}


def da_duyet(h):
    """[(người, lúc)] các cấp đã duyệt trong lần gửi gần nhất. Hạng mục một cấp thì trống."""
    return [(int(i), luc) for i, luc in (p.split(':', 1) for p in (h.get('cap_ai') or '').split(',') if p)]


def nguoi(h):
    """Người được ghi cho cấp đang chờ. Không ở bước chờ nội bộ duyệt thì là người duyệt cấp 1."""
    return h.get(COT[min(h.get('cap') or 0, 2)]) if h['tt'] == 1 else h.get('duyet_id')


def _khac(h):
    """Những người đã giữ cấp khác cấp đang chờ."""
    nay = (h.get('cap') or 0) + 1
    return ({i for k in (1, 2, 3) if k != nay for i in _tap(h, k)} | {i for i, _ in da_duyet(h)}) - {None}


def duoc(h, uid, duyet):
    """Người này có duyệt được cấp đang chờ không. duyet: tập người có quyền duyệt."""
    if not nhieu(h):
        return True
    k = min(h.get('cap') or 0, 2) + 1
    if dang := _tap(h, k) & duyet:
        return uid in (dang - set(_ky(h, k)) or dang)  # người chưa duyệt đã nghỉ hết thì ai duyệt rồi bấm lại để qua cấp
    return uid not in (khac := _khac(h)) or not duyet - khac - cl.nhom(h)


def cho_minh(h, uid, duyet):
    """Hạng mục chờ nội bộ duyệt này có đang chờ đúng người này không, để đếm và báo chuông."""
    return uid not in cl.nhom(h) and (duoc(h, uid, duyet) if nhieu(h) else h['duyet_id'] in (None, uid) or h['duyet_id'] not in duyet)


def cho_ky(h):
    """Những người được ghi tên đang phải duyệt hạng mục này."""
    if not nhieu(h):
        return {h['duyet_id']} - {None}
    k = min(h.get('cap') or 0, 2) + 1
    return _tap(h, k) - set(_ky(h, k))


def nguoi_cho(h, duyet):
    """Một người cho phiếu giao việc của Trung tâm: người của cấp đang chờ, cấp để trống thì người đầu tiên duyệt được."""
    chinh = nguoi(h)
    if not nhieu(h) or h['tt'] != 1 or chinh in duyet and duoc(h, chinh, duyet):
        return chinh
    return next((i for i in sorted(duyet - cl.nhom(h)) if duoc(h, i, duyet)), None)


def qua(h, uid, luc, ten, duyet):
    """Bấm duyệt ở cấp đang chờ → (còn cấp sau không, phần phải ghi, câu lịch sử)."""
    so, cap = so_cap(h), h['cap'] + 1
    if not nhieu(h):
        return False, {}, ten
    ten, xong = f'{ten} cấp {cap}/{so}' if so > 1 else ten, {} if uid in _ky(h, cap) else {'dong_ai': ','.join(p for p in (h['dong_ai'], f'{cap}:{uid}:{luc}') if p)}
    con = (_tap(h, cap) & duyet) - set(_ky(h, cap)) - {uid}
    if con and not h['mot_ky']:
        return True, {'tt': 1, **xong}, f'{ten}, còn chờ {len(con)} người'
    return cap < so, {'tt': 1, 'cap': cap, 'cap_ai': ','.join(p for p in (h['cap_ai'], f'{uid}:{luc}') if p), **xong}, ten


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


def doc_dong(cu, d, b, cung, duyet):
    """Người duyệt thêm sau lần lưu này: {cấp: [người]}. b['dong'] = [[cấp 1], [cấp 2], [cấp 3]]; không gửi thì giữ, trừ người vừa thành người làm hoặc người duyệt chính. d: phần đã đọc, đủ ba cột người duyệt."""
    chinh, lam, truoc = [d[c] for c in COT], {d['lam_id'], *cung} - {None}, dong(cu or {})
    if 'dong' not in b:
        ra = {k: [i for i in v if i not in lam and i not in chinh] for k, v in truoc.items()}
        return {k: v if chinh[k - 1] else [] for k, v in ra.items()}
    gui = b['dong']
    if not isinstance(gui, list) or len(gui) > 3 or any(not isinstance(v, list) or len(v) > THEM for v in gui):
        raise Loi(f'Mỗi cấp tối đa {THEM + 1} người duyệt')
    ra = {k: sorted({doc_int(i, 'Người duyệt') for i in (gui[k - 1] if k <= len(gui) else [])}) for k in (1, 2, 3)}
    co = [i for i in chinh if i]
    for k, v in ra.items():
        if v and not chinh[k - 1]:
            raise Loi(f'Chọn người duyệt chính của cấp {k} trước')
        if any(i not in duyet and i not in truoc[k] for i in v):
            raise Loi('Người được chọn chưa có quyền duyệt. Đổi vai trò cho họ trước')
        co += v
    if lam & set(co):
        raise Loi('Người duyệt phải khác người làm, kể cả người cùng làm')
    if len(co) != len(set(co)):
        raise Loi('Mỗi người chỉ duyệt ở một cấp')
    if cu and cu['tt'] == 1 and any(ra[k] != truoc[k] for k in range(1, cu['cap'] + 1)):
        raise Loi(f"Đã duyệt xong cấp {cu['cap']} nên không đổi người của cấp đó. Trả sửa rồi mới đổi được", 409)
    return ra


def luu_dong(db, id_, ds):
    db.execute("DELETE FROM dv_ph WHERE hm_id=? AND loai IN('d1','d2','d3')", (id_,))
    for k, v in ds.items():
        for i in v:
            chen(db, 'dv_ph', dict(hm_id=id_, loai=f'd{k}', ai=i))


def nghi_dong(db, cu, moi, duyet):
    """Người cu nghỉ: thôi duyệt thêm ở việc chưa xong, người nhận vào thay nếu chưa có vai nào ở việc đó. Cấp mất người chính thì người duyệt thêm lên thay. Trả [(mã hạng mục, phần phải ghi)]."""
    ra = []
    for h in rows(db.execute(f"SELECT h.id,h.lam_id,h.duyet_id,h.duyet2_id,h.duyet3_id,h.tt,h.cap,{cl.COT} FROM dv_hm h WHERE h.bo=0 AND h.tt<3 AND EXISTS(SELECT 1 FROM dv_ph p WHERE p.hm_id=h.id AND p.loai IN('d1','d2','d3'))")):
        truoc, d = dong(h), {}
        vai = {h[c] for c in COT} | cl.nhom(h) | {i for v in truoc.values() for i in v}
        sau = {k: [moi if i == cu else i for i in v if i != cu or moi in duyet and moi not in vai] for k, v in truoc.items()}
        for k, c in enumerate(COT, 1):
            if h[c] in (None, cu) and sau[k]:
                d[c] = sau[k].pop(0)
        if sau != truoc or d:
            luu_dong(db, h['id'], sau)
            ra.append((h['id'], d))
    return ra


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
    """Thêm cho màn: so_cap, cap_nay (cấp đang chờ), cho_id, ds_duyet [{id, luc, them [{id, luc}]}] theo từng cấp; có người duyệt thêm thì nhieu_ky, mot (một người duyệt là đủ), dong_them [[cấp 1], [cấp 2], [cấp 3]]. Chỉ một người duyệt thì chỉ có so_cap=1."""
    so, xong = so_cap(h), da_duyet(h)
    h['so_cap'] = so
    if nhieu(h):
        d, ky = dong(h), {k: _ky(h, k) for k in (1, 2, 3)}
        lucs = [ky[i + 1].get(h[COT[i]], '') or (xong[i][1] if i < len(xong) and (not d[i + 1] or xong[i][0] not in d[i + 1]) else '') for i in range(so)]
        h |= {'cap_nay': min(h['cap'] + 1, so), 'cho_id': nguoi(h), 'ds_duyet': [{'id': xong[i][0] if i < len(xong) and not d[i + 1] else h[COT[i]], 'luc': lucs[i], 'xong': i < len(xong), 'them': [{'id': j, 'luc': ky[i + 1].get(j, '')} for j in d[i + 1]]} for i in range(so)]}
        if h.get('ky_them'):
            h |= {'nhieu_ky': True, 'mot': bool(h['mot_ky']), 'dong_them': [d[1], d[2], d[3]]}
    h.pop('cap_ai', None)
    return h
