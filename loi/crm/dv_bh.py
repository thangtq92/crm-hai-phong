"""Bài học từ sự cố của dự án Dịch vụ. Đường gọi ở api_tri_thuc.py, bảng dv_bh khai ở dich_vu.py.

Người viết chỉ điền bốn ô, không có ô nào cho tên người gây lỗi. Người giữ kho (quyền tri_sua) duyệt thì bài thành một mục loại bh của Kho tri thức (dv_tri) và có một người nhận việc đổi quy trình.
Bài chưa duyệt chỉ người viết và người duyệt thấy. Bỏ mục đó khỏi kho thì bài học cũng thôi hiện, thôi nhắc, thôi đếm.
Sau HOI ngày CRM hỏi người nhận: đã đổi chưa. Trả lời chưa thì HOI_LAI ngày sau hỏi tiếp, tới khi đã đổi."""
from . import bao_tin, dv_loc_ky, dv_mkt as M, quyen
from .core import Loi, bay_gio, bo_dau_cau, chen, chuoi, cong_ngay, doc_int, hom_nay, nhat_ky, one, rows, sua

CHO, TRA, DUYET = range(3)
HOI, HOI_LAI = 30, 14  # ngày
KHO_DAY = 5000
O = {'xay_ra': 'Chuyện gì xảy ra', 'anh_huong': 'Ảnh hưởng gì', 'de_lot': 'Vì sao quy trình để lọt', 'doi_gi': 'Đổi gì để không lặp lại'}
TRONG_KHO = 'b.tt=2 AND EXISTS(SELECT 1 FROM dv_tri t WHERE t.id=b.tri_id AND t.bo=0)'
TOI_HAN = 'b.tt=2 AND b.doi=0 AND b.hoi_ngay<=?'


# ---------- Ai được làm gì ----------
def pham_vi(x):
    if x.co('tri_sua'):
        return f'b.bo=0 AND (b.tt<2 OR {TRONG_KHO})', []
    return f'b.bo=0 AND (b.tt<2 AND b.viet_id=? OR {TRONG_KHO})', [x.user['id']]


def lay(x, id_):
    dk, a = pham_vi(x)
    r = one(x.db.execute(f'SELECT b.* FROM dv_bh b WHERE b.id=? AND {dk}', (doc_int(id_, 'Mã'), *a)))
    if not r:
        raise Loi('Không có bài học này, hoặc bạn không được xem', 404)
    return r


def nguoi_co(db, *khoa):
    """Người đang hoạt động có đủ các quyền này."""
    vai, kq = {}, set()
    for i, r in db.execute('SELECT id,role FROM users WHERE active=1').fetchall():
        if r not in vai:
            vai[r] = quyen.cua(db, r)
        if all(k in vai[r] for k in khoa):
            kq.add(i)
    return kq


def duoc_lam(x, r):
    """Các việc người này bấm được. Màn và máy chủ cùng đọc từ đây. Người viết không tự duyệt bài mình, trừ khi không còn ai khác duyệt được."""
    if not x.co('ghi'):
        return []
    toi, ql, ds = x.user['id'], x.co('tri_sua'), []
    if r['tt'] < DUYET:
        if r['tt'] == CHO and ql and (r['viet_id'] != toi or not nguoi_co(x.db, 'tri_sua', 'ghi') - {toi}):
            ds += ['duyet', 'tra']
        if r['viet_id'] == toi:
            ds.append('sua')
        return ds + ['bo']
    if not r['doi']:
        if r['doi_id'] == toi:
            ds += ['da_doi', 'chua_doi'] if r['hoi_ngay'] <= hom_nay() else ['da_doi']
        if ql:
            ds.append('giao')
    return ds + ['bo_kho'] if ql else ds


def _can(x, r, viec, loi='Bạn không có quyền làm việc này'):
    if viec not in duoc_lam(x, r):
        raise Loi(loi, 403)


def _nguoi_doi(db, v):
    i = doc_int(v, 'Người nhận việc đổi')
    if not i:
        raise Loi('Chọn người nhận việc đổi quy trình')
    if i not in nguoi_co(db, 'tri-thuc', 'ghi'):
        raise Loi('Người này không vào được Kho tri thức nên không trả lời được. Chọn người khác')
    return i


def co_ten(db, r):
    """Tên người trong đội lỡ ghi vào bốn ô. Chỉ dò tên từ hai chữ trở lên: tên một chữ hay trùng chữ thường."""
    chu = f" {bo_dau_cau(' '.join(r[k] for k in O))} "
    return [t for (t,) in db.execute('SELECT DISTINCT name FROM users').fetchall() if ' ' in (s := bo_dau_cau(t)) and f' {s} ' in chu]


def rut(s, dai=140):
    s = ' '.join(s.split())
    return s if len(s) <= dai else s[:dai].rsplit(' ', 1)[0] + '...'


# ---------- Ghi ----------
def luu(x, b):
    """Viết mới hoặc sửa bài chưa duyệt. Lưu là gửi duyệt."""
    cu, luc = lay(x, b['id']) if b.get('id') else None, bay_gio()
    if cu:
        _can(x, cu, 'sua', 'Bài đã duyệt thì không sửa được' if cu['tt'] == DUYET else 'Chỉ người viết sửa được bài này')
        M.khop_ban(cu, b, 'Bài học')
    d = {k: chuoi(b.get(k), 1000) for k in O}
    for k, ten in O.items():
        if len(d[k]) < 5:
            raise Loi(f'Ghi rõ ô "{ten}"')
    d |= dict(tt=CHO, tra='', updated=M.luc_sau(cu))
    if cu:
        sua(x.db, 'dv_bh', cu['id'], d)
        i = cu['id']
    else:
        i = chen(x.db, 'dv_bh', d | dict(viet_id=x.user['id'], created=luc))
        nhat_ky(x.db, x.user['id'], 'Viết bài học', 'Chờ duyệt')  # chưa duyệt thì nhật ký chung không ghi nội dung
    M.nk(x.db, 'bh', i, x.user['id'], 'Sửa, gửi duyệt lại' if cu else 'Viết, gửi duyệt')
    return {'id': i, 'co_ten': co_ten(x.db, d)}


def duyet(x, b):
    """Đưa vào Kho tri thức đúng một lần: bấm lại, hay hai người cùng bấm, thì trả lại mục đã có."""
    r = lay(x, b.get('id'))
    if r['tt'] == DUYET:
        return {'tri_id': r['tri_id'], 'hoi_ngay': r['hoi_ngay']}
    _can(x, r, 'duyet', 'Người viết không tự duyệt bài của mình. Nhờ người duyệt khác' if r['viet_id'] == x.user['id'] else 'Bài đang chờ người viết sửa')
    if b.get('updated') != r['updated']:
        raise Loi('Bài học vừa được sửa. Mở lại để đọc bản mới rồi duyệt', 409)
    doi, luc, hoi = _nguoi_doi(x.db, b.get('doi_id')), bay_gio(), cong_ngay(hom_nay(), HOI)
    if x.db.execute('SELECT COUNT(*) FROM dv_tri WHERE bo=0').fetchone()[0] >= KHO_DAY:
        raise Loi('Kho đã đầy 5.000 mục. Bỏ bớt mục cũ')
    ten = rut(r['xay_ra'])
    tri = chen(x.db, 'dv_tri', dict(loai='bh', ten=ten, nd='\n\n'.join(f'{t}: {r[k]}' for k, t in O.items()), boi=x.user['id'], updated=luc))
    sua(x.db, 'dv_bh', r['id'], dict(tt=DUYET, tri_id=tri, duyet_id=x.user['id'], duyet_luc=luc, doi_id=doi, hoi_ngay=hoi, updated=luc))
    M.nk(x.db, 'bh', r['id'], x.user['id'], 'Duyệt, đưa vào Kho tri thức')
    nhat_ky(x.db, x.user['id'], 'Duyệt bài học', ten)
    return {'tri_id': tri, 'hoi_ngay': hoi}


def tra(x, b):
    r, nd = lay(x, b.get('id')), chuoi(b.get('nd'), 1000)
    _can(x, r, 'tra')
    if len(nd) < 5:
        raise Loi('Ghi rõ cần sửa gì')
    sua(x.db, 'dv_bh', r['id'], dict(tt=TRA, tra=nd, updated=bay_gio()))
    M.nk(x.db, 'bh', r['id'], x.user['id'], 'Trả lại', nd)


def bo(x, b):
    """Chỉ bỏ được bài chưa duyệt. Bài đã vào kho thì bỏ ở Kho tri thức."""
    r = lay(x, b.get('id'))
    _can(x, r, 'bo', 'Bài đã duyệt thì bỏ ở Kho tri thức')
    sua(x.db, 'dv_bh', r['id'], dict(bo=1, updated=bay_gio()))
    nhat_ky(x.db, x.user['id'], 'Bỏ bài học', 'Bài chưa duyệt')


def giao(x, b):
    r = lay(x, b.get('id'))
    _can(x, r, 'giao', 'Bài này không còn chờ đổi quy trình')
    doi = _nguoi_doi(x.db, b.get('doi_id'))
    if doi != r['doi_id']:
        sua(x.db, 'dv_bh', r['id'], dict(doi_id=doi, updated=bay_gio()))
        M.nk(x.db, 'bh', r['id'], x.user['id'], 'Đổi người nhận việc')


def tra_loi(x, b):
    """{id, doi, nd}: người nhận việc trả lời đã đổi quy trình chưa."""
    r, nd, luc = lay(x, b.get('id')), chuoi(b.get('nd'), 1000), bay_gio()
    if not isinstance(b.get('doi'), bool):
        raise Loi('Chọn đã đổi hay chưa đổi')
    if r['tt'] != DUYET or r['doi_id'] != x.user['id']:
        raise Loi('Chỉ người nhận việc đổi trả lời được', 403)
    if r['doi']:
        raise Loi('Bài này đã ghi là đổi xong rồi')
    if b['doi']:
        if len(nd) < 5:
            raise Loi('Ghi ngắn gọn đã đổi thế nào')
        sua(x.db, 'dv_bh', r['id'], dict(doi=1, doi_nd=nd, doi_luc=luc, updated=luc))
        M.nk(x.db, 'bh', r['id'], x.user['id'], 'Đã đổi quy trình', nd)
        return {'hoi_ngay': ''}
    _can(x, r, 'chua_doi', 'Chưa tới ngày hỏi lại')
    hoi = cong_ngay(hom_nay(), HOI_LAI)
    sua(x.db, 'dv_bh', r['id'], dict(hoi_ngay=hoi, lan_chua=r['lan_chua'] + 1, updated=luc))
    M.nk(x.db, 'bh', r['id'], x.user['id'], 'Chưa đổi, hẹn hỏi lại', nd)
    return {'hoi_ngay': hoi}


# ---------- Đọc ----------
def _hoi_ai(x):
    """Bài tới ngày hỏi: người duyệt thấy hết, người khác chỉ thấy bài hỏi mình."""
    return (TOI_HAN, [hom_nay()]) if x.co('tri_sua') else (TOI_HAN + ' AND b.doi_id=?', [hom_nay(), x.user['id']])


def ds(x):
    """?q= &loc=cho|hoi|chua|da &tg=<kỳ, theo ngày viết> &trang= &moi_trang="""
    (dk, a), (k, ak) = pham_vi(x), dv_loc_ky.loc(x.q, 'b.created')
    dk, a = dk + k, a + ak
    hoi, ah = _hoi_ai(x)
    so = one(x.db.execute(f'SELECT COALESCE(SUM(b.tt<2),0) cho, COALESCE(SUM(b.tt=2),0) duyet, COALESCE(SUM(b.tt=2 AND b.doi=0),0) chua, COALESCE(SUM(b.doi),0) da, COALESCE(SUM({hoi}),0) hoi FROM dv_bh b WHERE {dk}', (*ah, *a)))
    loc = {'cho': ('b.tt<2', []), 'hoi': (hoi, ah), 'chua': ('b.tt=2 AND b.doi=0', []), 'da': ('b.doi=1', [])}
    if x.q.get('loc'):
        them, at = loc[M.doc_chon(x.q['loc'], loc, 'Mục lọc')]
        dk, a = f'{dk} AND {them}', a + at
    if t := chuoi(x.q.get('q'), 80):
        dk += ' AND (' + ' OR '.join(f'instr(bo_dau(b.{k}),bo_dau(?))>0' for k in O) + ')'
        a = a + [t] * len(O)
    moi, trang = M.trang(x.q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_bh b WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f'''SELECT b.id,b.xay_ra,b.doi_gi,b.tt,b.doi,b.doi_id,b.hoi_ngay,b.doi_luc,b.updated FROM dv_bh b WHERE {dk}
        ORDER BY b.tt=2,b.doi,b.hoi_ngay,b.id DESC LIMIT ? OFFSET ?''', (*a, moi, (trang - 1) * moi)))
    nay = hom_nay()
    for r in d:
        r |= dict(ten=rut(r.pop('xay_ra')), doi_gi=rut(r['doi_gi'], 240), toi_han=r['tt'] == DUYET and not r['doi'] and r['hoi_ngay'] <= nay)
    return {'ds': d, 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'kho': dict(x.db.execute('SELECT loai,COUNT(*) FROM dv_tri WHERE bo=0 GROUP BY 1').fetchall()), 'viet': x.co('ghi')}


def mot(x):
    r = lay(x, x.q.get('id'))
    trong = x.co('tri_sua') or r['viet_id'] == x.user['id']
    kq = {k: r[k] for k in ('id', 'tri_id', *O, 'tt', 'doi', 'doi_id', 'doi_nd', 'doi_luc', 'hoi_ngay', 'lan_chua', 'updated')} | {'ten': rut(r['xay_ra']), 'nut': duoc_lam(x, r)}
    if trong:  # lời trả lại, lịch sử, ai viết: việc giữa người viết và người duyệt
        kq |= dict(viet_id=r['viet_id'], tra=r['tra'], lich_su=M.ds_nk(x.db, 'bh', r['id']))
        if r['tt'] < DUYET:
            kq['co_ten'] = co_ten(x.db, r)
        if 'duyet' in kq['nut'] or 'giao' in kq['nut']:
            kq['nguoi_doi'] = sorted(nguoi_co(x.db, 'tri-thuc', 'ghi'))
    return kq


def tin(db, ng):
    """Tin cho chuông, không ghi nội dung bài. Mã kèm số lần để tới kỳ hỏi sau thì được báo lại."""
    giu, tra_loi_duoc, theo = ng.co('tri_sua', 'ghi'), set(ng.co('tri-thuc', 'ghi')), {}
    for r in rows(db.execute(f'SELECT b.id,b.tt,b.viet_id,b.doi_id,b.lan_chua,b.updated FROM dv_bh b WHERE b.bo=0 AND (b.tt<2 OR {TRONG_KHO} AND {TOI_HAN}) ORDER BY b.id LIMIT 500', (hom_nay(),))):
        if r['tt'] == CHO:
            viec, ma, ai = 'cho', f"{r['id']}-{r['updated']}", [u for u in giu if u != r['viet_id']] or giu
        elif r['tt'] == TRA:
            viec, ma, ai = 'sua', f"{r['id']}-{r['updated']}", [r['viet_id']] if r['viet_id'] in tra_loi_duoc else []
        elif r['doi_id'] in tra_loi_duoc:
            viec, ma, ai = 'hoi', f"{r['id']}-{r['lan_chua']}", [r['doi_id']]
        else:
            viec, ma, ai = 'giao', f"{r['id']}-{r['lan_chua']}", giu
        for u in ai:
            theo.setdefault((viec, u), []).append(ma)
    chu = {'cho': ('bài học chờ bạn duyệt', 'Duyệt xong thì cả đội đọc được trong Kho tri thức.', 'cho', 'Duyệt'), 'sua': ('bài học của bạn cần sửa', 'Người duyệt đã ghi cần sửa gì.', 'cho', 'Sửa'),
           'hoi': ('bài học hỏi bạn: đã đổi quy trình chưa?', 'Chưa đổi thì CRM hỏi lại sau.', 'hoi', 'Trả lời'), 'giao': ('bài học chưa có người nhận việc đổi', 'Người nhận cũ không còn trả lời được, chọn người khác.', 'hoi', 'Chọn người')}
    return [bao_tin.mo(f'dv_bh_{v}', 'dv_bh', [u], ma, f'{len(ma)} {chu[v][0]}', chu[v][1], f'#tri-thuc?tab=bh&loc={chu[v][2]}', chu[v][3], 24 * 60) for (v, u), ma in theo.items()]
