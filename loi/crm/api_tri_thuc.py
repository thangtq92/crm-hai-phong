"""Kho tri thức của dự án Dịch vụ: tài liệu, sổ số liệu (số nào được dùng), câu cấm, và soi một đoạn chữ trước khi gửi khách."""
from . import dich_vu as dv
from . import dv_bh, dv_loc_ky, dv_mkt, dv_tl_kt, marketing
from .core import Loi, chen, chuoi, doc_int, nhat_ky, one, route, rows, sua

LOAI = {'tl': 'tài liệu', 'so': 'số liệu', 'cam': 'câu cấm', 'bh': 'bài học'}
TT_SO = ('dung', 'cho', 'lech')  # dùng được, cần bằng chứng, lệch chờ khách chốt


@route('GET', '/api/dv/tri', quyen='tri-thuc')
def ds(x):
    """?loai=tl|so|cam|bh &q= &tt= &tg=<kỳ, theo ngày cập nhật> &trang= &moi_trang="""
    loai = x.q.get('loai') or 'tl'
    if loai not in LOAI:
        raise Loi('Mục lọc không hợp lệ')
    dk, a = ['bo=0', 'loai=?'], [loai]
    if t := chuoi(x.q.get('q'), 80):
        dk.append('(instr(bo_dau(ten),bo_dau(?))>0 OR instr(bo_dau(nd),bo_dau(?))>0)')
        a += [t, t]
    if loai == 'so' and x.q.get('tt') in TT_SO:
        dk.append('tt=?')
        a.append(x.q['tt'])
    k, ak = dv_loc_ky.loc(x.q, 'updated')
    dk[-1], a = dk[-1] + k, a + ak
    moi, trang = doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**5)
    o = ' AND '.join(dk)
    return {'tong': x.db.execute(f'SELECT COUNT(*) FROM dv_tri WHERE {o}', a).fetchone()[0], 'trang': trang, 'moi': moi,
            'ds': rows(x.db.execute(f"SELECT id,loai,ten,nd,nguon,tt,boi,updated FROM dv_tri WHERE {o} ORDER BY updated DESC,id DESC LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi))),
            'so': dict(x.db.execute('SELECT loai,COUNT(*) FROM dv_tri WHERE bo=0 GROUP BY 1').fetchall()) | {'kt': dv_tl_kt.dem(x.db)},
            'so_tt': dict(x.db.execute("SELECT tt,COUNT(*) FROM dv_tri WHERE bo=0 AND loai='so' GROUP BY 1").fetchall()), 'sua': x.co('tri_sua')}


@route('POST', '/api/dv/tri', quyen='tri_sua')
def luu(x):
    b = x.body
    cu = one(x.db.execute('SELECT * FROM dv_tri WHERE id=? AND bo=0', (doc_int(b['id'], 'Mã'),))) if b.get('id') else None
    if b.get('id') and not cu:
        raise Loi('Không có mục này', 404)
    loai = cu['loai'] if cu else b.get('loai')
    if loai not in LOAI:
        raise Loi('Chọn loại')
    if loai == 'bh':
        raise Loi('Bài học phải viết đủ bốn ô và được duyệt mới vào kho. Mở mục Bài học để viết')
    d = dict(ten=chuoi(b.get('ten'), 160), nd=chuoi(b.get('nd'), 4000), nguon=chuoi(b.get('nguon'), 500), tt='')
    if not d['ten']:
        raise Loi('Nhập ' + {'tl': 'tên tài liệu', 'so': 'tên số liệu', 'cam': 'câu cấm'}[loai])
    if loai == 'tl' and not (cu and d['nguon'] == cu['nguon'] and d['nguon'].startswith('#')):  # tài liệu đưa từ màn khác sang có link nội bộ, sửa tên hay ghi chú thì giữ nguyên
        d['nguon'] = dv.doc_link(d['nguon'], 'Link tài liệu')
        if not d['nguon']:
            raise Loi('Dán link tài liệu')
    if loai == 'so':
        d['tt'] = b.get('tt') if b.get('tt') in TT_SO else 'cho'
        if not d['nd']:
            raise Loi('Nhập giá trị')
        if d['tt'] == 'dung' and not d['nguon']:
            raise Loi('Số được dùng phải ghi rõ lấy từ đâu')
    if loai == 'cam' and x.db.execute("SELECT 1 FROM dv_tri WHERE bo=0 AND loai='cam' AND bo_dau(ten)=bo_dau(?) AND id<>?", (d['ten'], cu['id'] if cu else 0)).fetchone():
        raise Loi('Câu này đã có trong danh sách cấm')
    if cu and all(cu[k] == v for k, v in d.items()):  # đúng nội dung đang có: coi như đã lưu, không báo người khác sửa
        return {'id': cu['id']}
    dv_mkt.khop_ban(cu, b, 'Mục này')
    d |= dict(boi=x.user['id'], updated=dv_mkt.luc_sau(cu))
    if cu:
        sua(x.db, 'dv_tri', cu['id'], d)
    else:
        if x.db.execute('SELECT COUNT(*) FROM dv_tri WHERE bo=0').fetchone()[0] >= 5000:
            raise Loi('Kho đã đầy 5.000 mục. Bỏ bớt mục cũ')
        d['id'] = chen(x.db, 'dv_tri', d | dict(loai=loai))
    nhat_ky(x.db, x.user['id'], f"{'Sửa' if cu else 'Thêm'} {LOAI[loai]}", d['ten'])
    return {'id': cu['id'] if cu else d['id']}


@route('POST', '/api/dv/tri/bo', quyen='tri_sua')
def bo(x):
    r = one(x.db.execute('SELECT id,ten,loai FROM dv_tri WHERE id=? AND bo=0', (doc_int(x.body.get('id'), 'Mã'),)))
    if not r:
        raise Loi('Không có mục này', 404)
    sua(x.db, 'dv_tri', r['id'], dict(bo=1))
    nhat_ky(x.db, x.user['id'], f"Bỏ {LOAI[r['loai']]}", r['ten'])


@route('POST', '/api/dv/tri/soi', quyen='tri-thuc')
def soi(x):
    """Dán một đoạn chữ, trả các câu cấm có trong đó. Chỉ là lưới lọc đầu, người duyệt vẫn đọc lại."""
    s = chuoi(x.body.get('nd'), 20000)
    if not s:
        raise Loi('Dán đoạn chữ cần soi')
    cam = [r[0] for r in x.db.execute("SELECT ten FROM dv_tri WHERE bo=0 AND loai='cam' LIMIT 1000")]
    return {'thay': [c for c in cam if marketing.soi(s, [c], gia=False)], 'so_cau': len(cam)}


# ---------- Bài học từ sự cố, luật ở dv_bh.py ----------
@route('GET', '/api/dv/tri/bh', quyen='tri-thuc')
def bh_ds(x):
    """?q= &loc=cho|hoi|chua|da &trang= &moi_trang="""
    return dv_bh.ds(x)


@route('GET', '/api/dv/tri/bh/mot', quyen='tri-thuc')
def bh_mot(x):
    return dv_bh.mot(x)


@route('POST', '/api/dv/tri/bh', quyen='tri-thuc')
def bh_luu(x):
    return dv_mkt.mot_lan(x, 'bh', lambda: dv_bh.luu(x, x.body))


@route('POST', '/api/dv/tri/bh/duyet', quyen='tri_sua')
def bh_duyet(x):
    return dv_bh.duyet(x, x.body)


@route('POST', '/api/dv/tri/bh/tra', quyen='tri_sua')
def bh_tra(x):
    dv_bh.tra(x, x.body)


@route('POST', '/api/dv/tri/bh/giao', quyen='tri_sua')
def bh_giao(x):
    dv_bh.giao(x, x.body)


@route('POST', '/api/dv/tri/bh/tra-loi', quyen='tri-thuc')
def bh_tra_loi(x):
    return dv_bh.tra_loi(x, x.body)


@route('POST', '/api/dv/tri/bh/bo', quyen='tri-thuc')
def bh_bo(x):
    dv_bh.bo(x, x.body)
