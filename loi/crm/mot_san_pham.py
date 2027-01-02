"""Một trang cho một sản phẩm: bán, tồn, hoàn, quảng cáo, lãi, khách chê. Không có cách tính riêng: mỗi phần gọi đúng hàm của báo cáo gốc rồi lấy ra một mã.

Phần nào người xem không có quyền ở báo cáo gốc thì không trả. Sale chỉ thấy số khách của mình, như báo cáo gốc."""
from . import bc_san_pham as sp
from . import du_an, hang, loi_lo
from .core import Loi, one


def san_pham(db, ma):
    s = one(db.execute('SELECT ma,ten,nhom,gia,gia_duyet,dang_ban,ngay_ve FROM san_pham WHERE lower(ma)=lower(?)', (ma,)))
    if not s:
        raise Loi('Không tìm thấy sản phẩm', 404)
    return s | {'ten': s['ten'] or s['ma']}


def ban(x, k, ma):
    """Như bảng sản phẩm của báo cáo Sản phẩm, kèm từng ngày."""
    nay, truoc = sp._lay(x.db, k, False), sp._lay(x.db, k, True)
    khong, ngay = dict(mon=0, tien=0, don=0), {n: [0, 0] for n in k.ngay()}
    for d in nay:
        for m, _, _, n, t in d['dong']:
            if m == ma:
                ngay[d['ngay']][0] += n
                ngay[d['ngay']][1] += t
    cua = [dict(d, dong=[g for g in d['dong'] if g[0] == ma]) for d in nay]
    return {**sp._theo_ma(nay).get(ma, khong), 'truoc': sp._theo_ma(truoc).get(ma, khong), 'ngay': [[n, *v] for n, v in ngay.items()],
            'bien_the': {b: sp._bien_the(cua, i) for b, i in (('mau_sac', 1), ('size', 2)) if b in du_an.D['bien_the']}}


def che(x, k, ma):
    """Sự cố xảy ra trong kỳ, cùng cách đếm với báo cáo Sản phẩm; loại lỗi và lời khách nói gần nhất."""
    so = sp._su_co(x, k, hang.ten_sp(x.db)).get(ma, dict(so=0, nang=0, dang_mo=0))
    (w, a), (s, b) = k.trong('i.occurred'), k.cua('c.owner_id')
    loai, loi = loi_lo.loai_cua(x.db, ma, w + s, [*a, *b])
    return {**so, 'loai': loai, 'loi': loi}


def lai(x, k, ma):
    """Dòng của mã này trong Báo cáo tùy chỉnh xem theo sản phẩm."""
    from . import bc_tuy_chinh as tc
    o, _ = tc.gom(tc._nap(x, k), hang.von_that(x.db), 'san_pham')
    g = o.get((ma, ''))
    if not g:
        return dict(tien=0, von=0, phi=0, lai=0, tl_lai=None, thieu=0, don_thieu=0)
    g = tc._so(g)
    # Phí trả hãng ở báo cáo gốc cần quyền xem cả đội
    return {**tc.tinh(g, ['tien', 'von', 'lai', 'tl_lai']), 'phi': g['phi'] if x.co('xem_het') else None, 'thieu': g['thieu_von'], 'don_thieu': g['don_thieu']}

