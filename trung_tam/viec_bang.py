"""Bảng việc và phần tổng hợp: xem cùng một kho giao_viec theo hạn, theo bước, theo ưu tiên, theo người; lọc, tìm, và đếm theo ngày.
Ai thấy việc nào vẫn theo giao_viec._loc. Chỉ đọc."""
import re

from . import giao_viec as G
from . import muc_tieu, nen
from . import ns_nen as N
from . import trao_doi as T
from .nen import Loi, route, rows, so_nguyen

MO = 'v.tt<2'
NGUOI = 12  # số cột tối đa khi xếp theo người


def _cot(x, nhom, dk, ts):
    """[(khóa, tên, điều kiện, tham số)] của một cách xếp."""
    nay = N.nay()
    if x.q.get('xong') not in (None, '', 'nay'):
        raise Loi('Ngày xong chưa đúng')
    if nhom == 'han':
        xong = ('xong', 'Xong hôm nay', 'v.tt=3 AND v.xong_luc>=?', (nay,)) if x.q.get('xong') else ('xong', 'Hoàn thành', 'v.tt=3', ())
        return [('tre', 'Quá hạn', f'{MO} AND v.han<?', (nay,)), ('nay', 'Làm hôm nay', f'{MO} AND v.han=?', (nay,)), ('sap', 'Sắp tới', f'{MO} AND v.han>?', (nay,)), ('duyet', 'Chờ duyệt', 'v.tt=2', ()), xong]
    if nhom == 'buoc':
        return [(str(i), t, 'v.tt=?', (i,)) for i, t in enumerate(('Chờ nhận', 'Đang làm', 'Chờ duyệt', 'Đã xong'))]
    if nhom == 'uu':
        return [('uu', 'Ưu tiên của tuần', 'v.tt<3 AND v.uu=1', ()), ('thuong', 'Bình thường', 'v.tt<3 AND v.uu=0', ()), ('xong', 'Hoàn thành', 'v.tt=3', ())]
    if nhom == 'nguoi':
        ds = [r[0] for r in x.db.execute(f'SELECT v.ai FROM giao_viec v WHERE {dk} AND v.tt<3 GROUP BY 1 ORDER BY COUNT(*) DESC,1 LIMIT ?', (*ts, NGUOI))]
        ten = muc_tieu.nguoi(set(ds))
        return [(str(i), ten[i]['ten'], 'v.tt<3 AND v.ai=?', (i,)) for i in ds if i in ten]
    raise Loi('Cách xếp chưa đúng')


def _dieu_kien(x):
    dk, ts = G._loc(x.user)
    for k, cot in (('ai', 'v.ai'), ('giao', 'v.giao'), ('kq', 'v.kq_id'), ('phong', 'v.phong_id')):
        if x.q.get(k):
            dk, ts = f'{dk} AND {cot}=?', (*ts, so_nguyen(x.q[k]))
    if x.q.get('phong'):  # tên và việc của nhóm: chỉ người đang ở trong nhóm
        T.trong_phong(x.user['id'], so_nguyen(x.q['phong']))
    if x.q.get('mt'):
        dk, ts = f'{dk} AND v.kq_id IN(SELECT id FROM ket_qua WHERE muc_tieu_id=?)', (*ts, so_nguyen(x.q['mt']))
    if x.q.get('uu') in ('0', '1'):
        dk, ts = f'{dk} AND v.uu=?', (*ts, int(x.q['uu']))
    if x.q.get('an_con') == '1':
        dk += ' AND v.cha_id IS NULL'
    q = str(x.q.get('q') or '').strip()[:80]
    ma = re.fullmatch(r'[Vv](\d{1,9})', q)
    if ma:
        dk, ts = f'{dk} AND v.id=?', (*ts, int(ma[1]))
    elif q:
        x.db.create_function('khong_dau', 1, T.bo_dau, deterministic=True)
        dk, ts = f"{dk} AND INSTR(khong_dau(v.ten||' '||v.mo_ta),?)>0", (*ts, T.bo_dau(q))
    return dk, ts


@route('GET', '/tt/api/viec/bang')
def bang(x):
    """?nhom=han|buoc|uu|nguoi, lọc ai, giao, kq, mt, phong, uu, an_con=1, q; xong=nay: cột Hoàn thành khi xếp theo hạn chỉ còn việc xong hôm nay. Trả {cot:[{khoa, ten, tong, ds}]}, mỗi cột 20 việc đầu.
    ?cot=<khóa>|tat-ca&trang=&moi=: chỉ một cột (hoặc mọi việc) theo trang; các cột còn lại chỉ có tổng."""
    from . import thong_bao
    dk, ts = _dieu_kien(x)
    cac, chon = _cot(x, x.q.get('nhom') or 'han', dk, ts), x.q.get('cot') or ''
    moi, trang = thong_bao.trang(x.q)
    if chon not in ('', 'tat-ca', *(c[0] for c in cac)):
        raise Loi('Cột chưa đúng')
    tong = x.db.execute(f"SELECT {','.join(f'COALESCE(SUM({c[2]}),0)' for c in cac)},COUNT(*) FROM giao_viec v WHERE {dk}", (*(t for c in cac for t in c[3]), *ts)).fetchone() if cac else (0,)

    def lay(dk2, ts2, gh, tu):
        return rows(x.db.execute(f"{G.COT} WHERE {dk} AND ({dk2}) ORDER BY v.tt=3,CASE WHEN v.tt=3 THEN v.xong_luc END DESC,v.uu DESC,v.han,v.id LIMIT ? OFFSET ?", (*ts, *ts2, gh, tu)))
    if chon:
        c = next((c for c in cac if c[0] == chon), ('', '', '1', ()))
        ds = {chon: lay(c[2], c[3], moi, (trang - 1) * moi)}
    else:
        ds = {c[0]: lay(c[2], c[3], G.MOI_LAN, 0) if tong[i] else [] for i, c in enumerate(cac)}
    ra = {v['id']: v for v in G.hien([v for c in ds.values() for v in c], x.user)}
    kq = {'nay': N.nay(), 'tong': tong[-1], 'cot': [{'khoa': c[0], 'ten': c[1], 'tong': tong[i], 'ds': [ra[v['id']] for v in ds.get(c[0], ())]} for i, c in enumerate(cac)]}
    return kq | ({'ds': [ra[v['id']] for v in ds['tat-ca']]} if chon == 'tat-ca' else {})


@route('GET', '/tt/api/viec/tong')
def tong(x):
    """Tổng hợp những việc người này được thấy: hôm nay, đang có, trễ, xong 30 ngày, việc tạo và xong từng ngày trong 14 ngày, từng người. Lọc như bảng việc."""
    dk, ts = _dieu_kien(x)
    nay = N.nay()
    lui = lambda n: nen.lui_ngay(n, nay)[:10]  # noqa: E731
    s = x.db.execute(f"""SELECT COALESCE(SUM(v.tt<2),0) mo,COALESCE(SUM(v.tt<2 AND v.han<?),0) tre,COALESCE(SUM(v.tt<2 AND v.han=?),0) nay,COALESCE(SUM(v.tt=2),0) duyet,
        COALESCE(SUM(v.tt=3 AND v.xong_luc>=?),0) xong_nay,COALESCE(SUM(v.tt=3 AND v.xong_luc>=?),0) xong,COALESCE(SUM(v.tt=3 AND v.xong_luc>=? AND SUBSTR(v.xong_luc,1,10)<=v.han),0) dung,COALESCE(SUM(v.tt<3 AND v.kq_id IS NOT NULL),0) co_kq,COALESCE(SUM(v.tt<3),0) dang
        FROM giao_viec v WHERE {dk}""", (nay, nay, nay, lui(29), lui(29), *ts)).fetchone()
    dem = lambda cot: dict(tuple(r) for r in x.db.execute(f"SELECT SUBSTR(v.{cot},1,10),COUNT(*) FROM giao_viec v WHERE {dk} AND v.{cot}>=? {'AND v.tt=3' if cot == 'xong_luc' else ''} GROUP BY 1", (*ts, lui(13))))  # noqa: E731
    tao, xong = dem('tao'), dem('xong_luc')
    ng = rows(x.db.execute(f"""SELECT v.ai,SUM(v.tt<3) mo,SUM(v.tt<2 AND v.han<?) tre,SUM(v.tt=3 AND v.xong_luc>=?) xong FROM giao_viec v WHERE {dk} GROUP BY 1 HAVING mo+xong>0 ORDER BY xong DESC,tre,mo DESC LIMIT 50""", (nay, lui(29), *ts)))
    ten = muc_tieu.nguoi({r['ai'] for r in ng})
    return dict(s) | {'ngay': [{'ngay': n, 'tao': tao.get(n, 0), 'xong': xong.get(n, 0)} for n in (lui(i) for i in range(13, -1, -1))], 'nguoi': [r | {'ai': ten.get(r['ai'])} for r in ng]}


@route('GET', '/tt/api/viec/gon')
def gon(x):
    """Phiếu việc cho màn Việc được giao của Chat nội bộ. ?cua=toi: mình phụ trách hoặc phối hợp; giao: mình giao người khác; xong=1: đã xong. Trả {quan_ly, tong, ds} tối đa 30 việc, việc gần hạn trước."""
    u, xong = x.user, x.q.get('xong') == '1'
    if x.q.get('cua') == 'giao':
        dk, ts = 'v.giao=? AND v.ai<>v.giao', (u['id'],)
    else:
        dk, ts = "(v.ai=? OR v.id IN(SELECT viec_id FROM giao_viec_nguoi WHERE loai='phoi' AND ma=?))", (u['id'], u['id'])
    dk = f"v.bo=0 AND v.tt{'=' if xong else '<'}3 AND {dk}"
    tong = x.db.execute(f'SELECT COUNT(*) FROM giao_viec v WHERE {dk}', ts).fetchone()[0]
    ds = rows(x.db.execute(f"{G.COT} WHERE {dk} ORDER BY {'v.xong_luc DESC' if xong else 'v.han'},v.id LIMIT 30", ts))
    return {'quan_ly': G.het(u) or bool(G.duoi(u)), 'tong': tong, 'ds': G.hien(ds, u)}
