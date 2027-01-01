"""API quản lý dự án Dịch vụ: bảng việc, dòng thời gian, đội ngũ, báo cáo tuần, giao hàng loạt. Luật ở dv_quan_ly.py."""
from . import api_dich_vu as A, dv_ai, dv_loc_ky, dv_quan_ly as ql, dv_suc, dv_vai
from .core import doc_int, hom_nay, route, rows

COT = (('chua', "h.tt=0 AND h.lam_id IS NULL AND h.lam_ngoai=''"), ('lam', "h.tt=0 AND (h.lam_id IS NOT NULL OR h.lam_ngoai<>'')"), ('hp', 'h.tt=1'), ('khach', 'h.tt=2'), ('xong', 'h.tt=3'))
MOI_COT = 20


@route('GET', '/api/dv/bang', quyen=A.MAN)
def bang(x):
    """Bảng việc năm cột, mỗi cột 20 dòng. Lọc như /api/dv/hm. ?cot=&tu= lấy tiếp một cột."""
    dk, a = A._dk(x)
    kq = {}
    for k, c in COT:
        if x.q.get('cot') in (None, k):
            tu = doc_int(x.q.get('tu') or 0, 'Dòng', 0, 10**5) if x.q.get('cot') else 0
            ds = rows(x.db.execute(f"{A.COT} WHERE {dk} AND {c} ORDER BY {'h.xong_luc DESC' if k == 'xong' else A.XEP['uu']} LIMIT ? OFFSET ?", (*a, MOI_COT, tu)))
            so = x.db.execute(f'SELECT COUNT(*) FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 WHERE {dk} AND {c}', a).fetchone()[0]
            kq[k] = {'so': so, 'ds': A.nut(x, ds)}
    return kq


@route('GET', '/api/dv/thoi-gian', quyen=A.MAN)
def thoi_gian(x):
    """Hạng mục có hạn, xếp theo giai đoạn rồi tới hạn, tối đa 300 dòng. khong_han: số hạng mục chưa vẽ được."""
    dk, a = A._dk(x)
    ds = rows(x.db.execute(f"{A.COT} WHERE {dk} AND h.han<>'' ORDER BY g.id IS NULL, g.thu_tu, g.id, h.han, h.id LIMIT 300", a))
    dem = lambda c: x.db.execute(f'SELECT COUNT(*) FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 WHERE {dk} AND {c}', a).fetchone()[0]  # noqa: E731
    return {'ds': A.nut(x, ds), 'tong': dem("h.han<>''"), 'khong_han': dem("h.han='' AND h.tt<3"), 'gd': rows(x.db.execute('SELECT id,ten,tu,den FROM dv_gd WHERE bo=0 ORDER BY thu_tu,id'))}


@route('GET', '/api/dv/lich-viec', quyen=A.MAN)
def lich_viec(x):
    """?thang=YYYY-MM và bộ lọc như /api/dv/hm → {thang, tu, den, ds, thieu, khong_han}: hạng mục có hạn trong các tuần chứa tháng đó, tới 400 dòng."""
    d = dv_vai.lich(x.db, A.COT, A.TU, *A._dk(x), x.q.get('thang'))
    return d | {'ds': A.nut(x, d['ds'])}


@route('GET', '/api/dv/doi-ngu', quyen='xem_het')
def doi_ngu(x):
    """?ngay=7..366, hoặc ?tg=<kỳ>: đếm các hạng mục có hạn trong kỳ. Mức quá tải, 7 ngày tới và Chờ họ duyệt luôn tính theo hôm nay."""
    return ql.doi_ngu(x.db, doc_int(x.q.get('ngay') or 30, 'Số ngày', 7, 366), dv_loc_ky.doc(x.q))


@route('GET', '/api/dv/tuan', quyen='xem_het')
def tuan(x):
    khach = x.q.get('khach') == '1'
    t = ql.tuan(x.db, x.q.get('ngay') or '', khach)
    return t | {'mkt': dv_suc.tuan(x, t['tu'], t['den'], khach)}


@route('POST', '/api/dv/hm/loat', quyen='hm_giao')
def loat(x):
    """{ids, dat, lui}. dat.ai: mã nhân sự AI hoặc 'tu', giao sau khi đổi các mục khác; kèm ai: {so, bo_qua, nguoi, tinh_trang} như POST /api/dv/ai."""
    return dv_ai.loat(x.db, x.user, x.body)


@route('POST', '/api/dv/hm/lap', quyen='hm_giao')
def lap(x):
    return {'so': ql.lap(x.db, x.user, x.body)}


@route('POST', '/api/dv/hm/vuong', quyen=A.MAN)
def vuong(x):
    ql.vuong(x, x.body)


@route('POST', '/api/dv/hm/hoan', quyen='hm_giao')
def hoan(x):
    """{id, nd, han}: hoãn tới ngày han. {id, tiep: true}: làm tiếp."""
    dv_vai.hoan(x.db, x.user, x.body)


@route('POST', '/api/dv/hm/muc', quyen=A.MAN)
def muc(x):
    ql.muc(x, x.body)
