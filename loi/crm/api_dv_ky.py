"""API chỉ số theo tuần, tháng, quý, năm và hồ sơ chỉ số của dự án Dịch vụ. Luật ở dv_ky.py, dv_cs.py."""
from . import dv_cs as cs
from . import dv_ky as ky
from . import dv_mkt as M
from .core import hom_nay, route


@route('GET', '/api/dv/ky', quyen='kpi')
def ds(x):
    """?loai=tuan|thang|quy|nam &ky=mã kỳ, trống là kỳ này &nhom=cam_ket|muc_tieu|theo_doi|lien (chậm hai kỳ liền) &trang= &moi_trang= → {loai, ky, ten, tu, den, so_ngay, ngay_qua, truoc, sau, nay, ky_ds, so {loại: {tong, la, cam, do, xam, lien}}, ds, tong, trang, moi, sua, nhap (người này nhập được số cho ít nhất một chỉ số)}"""
    nay, loai = hom_nay(), M.doc_chon(x.q.get('loai') or 'quy', ky.LOAI_KY, 'Kỳ')
    ma = ky.doc_ky(x.db, loai, x.q.get('ky'), nay)
    d, nhom, (moi, trang) = ky.tong_hop(x.db, loai, ma, nay), x.q.get('nhom') or '', M.trang(x.q)
    if nhom:
        M.doc_chon(nhom, (*cs.LOAI, 'lien'), 'Loại chỉ số')
    so = {n: {'tong': len(c), **{m: sum(k['muc_do'] == m for k in c) for m in ('la', 'cam', 'do', 'xam')}, 'lien': sum(k['do_lien'] > 1 for k in c)} for n in cs.LOAI for c in [[k for k in d['ds'] if k['loai'] == n]]}
    loc = [k for k in d['ds'] if not nhom or k['loai'] == nhom or nhom == 'lien' and k['do_lien'] > 1]
    trang = min(trang, max(1, -(-len(loc) // moi)))
    hien = [{c: v for c, v in k.items() if c != 'hs'} for k in loc[(trang - 1) * moi:trang * moi]]
    return d | {'truoc': ky.ke(ma), 'sau': ky.ke(ma, 1), 'nay': nay, 'so': so, 'ds': cs.kem(x, hien, 'cs'), 'tong': len(loc), 'trang': trang, 'moi': moi, 'sua': x.co('hm_giao'),
                'nhap': any(not k['tu_dem'] and (x.co('hm_giao') or x.co('ghi') and k['nhap_id'] == x.user['id']) for k in d['ds'])}


@route('GET', '/api/dv/ky/dk', quyen='hop-dong')
def dk(x):
    """Điều khoản đang hiệu lực để gắn vào chỉ số cam kết → {ds [{id, ten, hd}]}"""
    return {'ds': cs.chon_dk(x.db)}


@route('POST', '/api/dv/ky/ho-so', quyen='hm_giao')
def ho_so(x):
    return M.mot_lan(x, 'cs', lambda: {'id': cs.luu(x, x.body)})


@route('POST', '/api/dv/ky/muc', quyen='hm_giao')
def muc(x):
    cs.dat_muc(x, x.body)


@route('GET', '/api/dv/ky/ten', quyen='hm_giao')
def xem_ten(x):
    """?ten= &moi= → {thang, trung, gop, khac}: xem trước khi đổi tên, chưa ghi gì"""
    return cs.xem_ten(x.db, M.chuoi(x.q.get('ten'), 80), M.chuoi(x.q.get('moi'), 80))


@route('POST', '/api/dv/ky/ten', quyen='hm_giao')
def ten(x):
    return {'so': cs.doi_ten(x.db, x.user, x.body.get('ten'), x.body.get('moi'), x.body.get('gop') is True)}


@route('GET', '/api/dv/ky/mu', quyen='kpi')
def mu(x):
    """Chỗ hở của bộ chỉ số → {ds [{muc, chu, duong}]}. Không xem cả dự án thì trả rỗng."""
    return {'ds': ky.diem_mu(x.db) if x.co('xem_het') else []}
