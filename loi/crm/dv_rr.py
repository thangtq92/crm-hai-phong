"""Rủi ro, vấn đề và cuộc họp của dự án Dịch vụ. API ở api_dv_rr.py.

Rủi ro (rr) là chuyện có thể xảy ra, vấn đề (vd) là chuyện đã xảy ra. Điểm = khả năng (1-5) x ảnh hưởng (1-5); vấn đề đã xảy ra nên chỉ tính ảnh hưởng, coi khả năng là 5."""
from . import dich_vu, dv_mkt as M
from .core import Loi, bay_gio, chuoi, doc_gio, doc_int, doc_ngay, hom_nay, nhat_ky, one, rows

LOAI = {'rr': 'Rủi ro', 'vd': 'Vấn đề'}
TT = ['Chưa xử lý', 'Đang xử lý', 'Đã xong']
CAO, VUA = 15, 8  # từ 15 điểm là cao, từ 8 là vừa
DIEM = "(CASE r.loai WHEN 'vd' THEN 5 ELSE r.kha END)*r.anh"


def pham_vi(x):
    if x.co('xem_het'):
        return 'r.bo=0', []
    return 'r.bo=0 AND (r.xl_id=? OR r.boi=?)', [x.user['id']] * 2


def lay(x, id_):
    dk, a = pham_vi(x)
    r = one(x.db.execute(f'SELECT r.* FROM dv_rr r WHERE r.id=? AND {dk}', (doc_int(id_, 'Mã'), *a)))
    if not r:
        raise Loi('Không có mục này, hoặc bạn không được xem', 404)
    return r


def duoc_sua(x, r):
    return x.co('ghi') and (x.co('hm_giao') or x.user['id'] in (r['xl_id'], r['boi']))


def luu(x, b):
    cu, db = lay(x, b['id']) if b.get('id') else None, x.db
    if cu and not duoc_sua(x, cu):
        raise Loi('Chỉ người xử lý, người báo hoặc người lập kế hoạch sửa được', 403)
    M.khop_ban(cu, b, 'Mục này')
    d = dict(loai=M.doc_chon(b.get('loai') or 'rr', LOAI, 'Loại'), ten=chuoi(b.get('ten'), 200), mo_ta=chuoi(b.get('mo_ta'), 2000), kha=doc_int(b.get('kha') or 3, 'Khả năng xảy ra', 1, 5), anh=doc_int(b.get('anh') or 3, 'Mức ảnh hưởng', 1, 5),
             cach=chuoi(b.get('cach'), 2000), xl_id=M.doc_nguoi(db, b.get('xl_id'), 'Người xử lý', cu and cu['xl_id']), han=doc_ngay(b.get('han'), 'Hạn xử lý', False), cd_id=M.doc_gan(db, 'cd', b.get('cd_id'), cu and cu['cd_id']))
    if not d['ten']:
        raise Loi('Ghi rủi ro hoặc vấn đề là gì')
    if not x.co('hm_giao'):  # người làm báo lên thì chưa tự giao cho người khác được
        d['xl_id'] = cu['xl_id'] if cu else x.user['id'] if b.get('xl_id') else None
        d['cd_id'] = cu['cd_id'] if cu else None
    i = M.ghi(db, 'rr', cu, d, x.user['id'])
    M.nk(db, 'rr', i, x.user['id'], ('Rủi ro đã xảy ra, chuyển thành vấn đề' if cu['loai'] == 'rr' and d['loai'] == 'vd' else 'Sửa') if cu else 'Ghi nhận')
    if not cu:
        nhat_ky(db, x.user['id'], f"Ghi {LOAI[d['loai']].lower()}", d['ten'])
    return i


def doi_tt(x, b):
    """{id, tt, kq}: chuyển trạng thái. Đã xong thì phải ghi đã xử lý thế nào."""
    r, tt, kq = lay(x, b.get('id')), doc_int(b.get('tt'), 'Trạng thái', 0, 2), chuoi(b.get('kq'), 1000)
    if not duoc_sua(x, r):
        raise Loi('Chỉ người xử lý, người báo hoặc người lập kế hoạch đổi được', 403)
    if tt == 2 and len(kq) < 5:
        raise Loi('Ghi ngắn gọn đã xử lý thế nào')
    if tt != r['tt']:
        M.ghi(x.db, 'rr', r, dict(tt=tt, kq=kq if tt == 2 else '', xong_luc=bay_gio() if tt == 2 else ''), x.user['id'])
        M.nk(x.db, 'rr', r['id'], x.user['id'], TT[tt], kq)


def them(x, ds):
    nay = hom_nay()
    for r in ds:
        r['diem'] = (5 if r['loai'] == 'vd' else r['kha']) * r['anh']
        r['cao'] = 'cao' if r['diem'] >= CAO else 'vua' if r['diem'] >= VUA else 'thap'
        r['tre'] = r['tt'] < 2 and bool(r['han']) and r['han'] < nay
        r['sua'] = duoc_sua(x, r)
    return ds


# ---------- Cuộc họp ----------
def luu_hop(x, b):
    cu = M.lay(x.db, 'hop', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Biên bản')
    d = dict(ten=chuoi(b.get('ten'), 160), ngay=doc_ngay(b.get('ngay'), 'Ngày họp'), gio=doc_gio(b.get('gio')), du=chuoi(b.get('du'), 500), nd=chuoi(b.get('nd'), 10000), quyet=chuoi(b.get('quyet'), 4000), link=dich_vu.doc_link(b.get('link')))
    if not d['ten']:
        raise Loi('Nhập tên cuộc họp')
    i = M.ghi(x.db, 'hop', cu, d, x.user['id'])
    nhat_ky(x.db, x.user['id'], 'Sửa biên bản họp' if cu else 'Thêm biên bản họp', d['ten'])
    return i, viec(x, i, b['viec']) if b.get('viec') else 0


def viec(x, hop_id, ds):
    """Việc sau họp thành hạng mục của kế hoạch, giao người thì họ nhận phiếu ngay. Tên đã tạo từ chính cuộc họp này thì bỏ qua."""
    if not isinstance(ds, list) or len(ds) > 30 or not all(isinstance(v, dict) for v in ds):
        raise Loi('Mỗi lần thêm tối đa 30 việc')
    co = {r[0] for r in x.db.execute('SELECT ten FROM dv_hm WHERE bo=0 AND hop_id=?', (hop_id,))}
    n = 0
    for v in ds:
        ten = chuoi(v.get('ten'), 160)
        if not ten or ten in co:
            continue
        co.add(ten)
        try:
            i = dich_vu.luu(x.db, x.user, dict(ten=ten, lam_id=v.get('lam_id'), han=v.get('han'), khach_duyet=False, uu=v.get('uu') or 0))
        except Loi as e:
            raise Loi(f'{ten}: {e.msg}', e.code) from None
        x.db.execute('UPDATE dv_hm SET hop_id=? WHERE id=?', (hop_id, i))
        n += 1
    return n


def viec_cua(db, ids):
    """{mã cuộc họp: [hạng mục]}"""
    kq = {}
    for h in rows(db.execute(f"SELECT id,hop_id,ten,lam_id,lam_ngoai,han,tt,tt<2 AND ben='hp' AND han<>'' AND han<? tre,tt=0 AND lam_id IS NULL AND lam_ngoai='' chua FROM dv_hm WHERE bo=0 AND hop_id IN({','.join('?' * len(ids))}) ORDER BY id", (hom_nay(), *ids))):
        kq.setdefault(h.pop('hop_id'), []).append(h)
    return kq
