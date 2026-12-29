"""Ai lo mảng nào ở dự án Dịch vụ nhiều người. Mảng là ô Loại của hạng mục (dv_hm.nhom). Đọc từ việc đang mở, không có bảng phân công riêng để khỏi phải nhập lần hai: đổi người ở hạng mục là màn đổi theo. API ở api_dv_phoi.py."""
from . import dich_vu as dv, dv_cung_lam as cl, dv_duyet_cap, dv_luc
from .core import bo_dau, hom_nay, rows

TOI_DA = 3000  # số hạng mục đang mở được xét
CHO = dv_duyet_cap.DANG_CHO.format(h='h.')  # người duyệt của cấp đang chờ
CHUA = ''      # hạng mục chưa ghi loại


def mo(x):
    """Hạng mục đang mở người gọi được xem, mỗi dòng kèm: ben đang giữ, ai: mã người giữ ('u-3', 'dt-5', 'n-Tên đội', '' là chưa rõ ai), qua: đã quá hạn."""
    dk, a = dv.pham_vi(x)
    ds, nay = rows(x.db.execute(f'SELECT {cl.COT},h.nhom,h.tt,h.ben,h.lam_id,h.lam_ngoai,{CHO} duyet_id,h.dt_lam,h.dt_duyet,h.han,h.khach_han FROM dv_hm h WHERE {dk} AND h.tt<3 ORDER BY h.id LIMIT ?', (*a, TOI_DA))), hom_nay()
    for h in ds:
        khach = h['tt'] == dv.KHACH or h['tt'] == dv.LAM and h['ben'] == 'khach'
        i = (h['dt_duyet'] if h['tt'] == dv.KHACH else h['dt_lam']) if khach else h['duyet_id'] if h['tt'] == dv.HP else h['lam_id']
        han = h['khach_han'] if h['tt'] == dv.KHACH else h['han']
        h |= {'giu': 'khach' if khach else 'hp', 'ai': f"{'dt' if khach else 'u'}-{i}" if i else 'n-' + h['lam_ngoai'] if not khach and h['tt'] == dv.LAM and h['lam_ngoai'] else '', 'qua': bool(han and han < nay)}
    return ds


def _tham_gia(h):
    """Mã những người có phần trong một hạng mục, dù lúc này việc đang ở ai."""
    return {f'{k}-{v}' for k, v in (*(('u', i) for i in cl.nhom(h)), ('u', h['duyet_id']), ('dt', h['dt_lam']), ('dt', h['dt_duyet']), ('n', h['lam_ngoai'] if h['ben'] == 'hp' else '')) if v}


def cua_nguoi(ds):
    """{mã người: [tên mảng, nhiều việc trước]} để ghi cạnh tên ở danh sách người."""
    dem = {}
    for h in ds:
        for ai in _tham_gia(h) if h['nhom'] else ():
            d = dem.setdefault(ai, {})
            d[h['nhom']] = d.get(h['nhom'], 0) + 1
    return {ai: sorted(d, key=lambda m: (-d[m], m)) for ai, d in dem.items()}


def xem(x):
    """{ds: [{ten, so, hp, khach, qua, trong, minh: [{k, so, giu}], doi: [{k, ten, so, giu}], thue: [tên], thieu: [kỹ năng]}], rong: [mảng khai sẵn chưa có việc]}
    so: việc đang mở; hp, khach: đang chờ bên nào; trong: chưa rõ ai đang giữ. minh, doi: người có phần trong mảng, giu là số việc đang nằm ở người đó.
    thue, thieu lấy từ màn Nguồn lực, chỉ trả cho người có quyền nguon-luc."""
    ten = {f"dt-{r['id']}": r['ten'] for r in x.db.execute('SELECT id,ten FROM dv_dt WHERE bo=0')}
    m = {}
    for h in mo(x):
        d = m.setdefault(bo_dau(h['nhom']), {'ten': h['nhom'], 'so': 0, 'hp': 0, 'khach': 0, 'qua': 0, 'trong': 0, 'ng': {}})
        d['so'] += 1
        d[h['giu']] += 1
        d['qua'] += h['qua']
        d['trong'] += not h['ai']
        for ai in _tham_gia(h):
            n = d['ng'].setdefault(ai, {'k': ai, 'so': 0, 'giu': 0})
            n['so'] += 1
            n['giu'] += ai == h['ai']
    thue, thieu = {}, {}
    if x.co('nguon-luc'):
        for k in dv_luc.ca_du_an(x.db):
            if k['tt'] in ('trong', 'mot'):
                thieu.setdefault(bo_dau(k['mang']), []).append({'ten': k['ten'], 'tt': k['tt']})
        thue = dv_luc.thue(x.db)
    ds = []
    for k, d in m.items():
        ng = sorted(d.pop('ng').values(), key=lambda n: (-n['so'], -n['giu'], n['k']))
        ds.append(d | {'minh': [n | ({'ten': n['k'][2:]} if n['k'][0] == 'n' else {}) for n in ng if n['k'][0] in 'un'], 'doi': [n | {'ten': ten[n['k']]} for n in ng if n['k'] in ten], 'thue': thue.get(k, []) if k else [], 'thieu': thieu.get(k, []) if k else []})
    ds.sort(key=lambda d: (d['ten'] == CHUA, -d['so'], d['ten']))
    return {'ds': ds, 'rong': [t for t in dv.C.get('nhom', []) if bo_dau(t) not in m] if x.co('xem_het') else []}


def vai_minh(db):
    """{mã người: (mã vai, tên vai, thứ tự)} để gom người phía mình theo vai trò trong dự án."""
    vt = {r['id']: (r['id'], r['ten'], i) for i, r in enumerate(db.execute('SELECT id,ten FROM vai_tro ORDER BY thu_tu,ten'))}
    return {r['id']: vt.get(r['role'], (r['role'], 'Vai khác', len(vt))) for r in db.execute('SELECT id,role FROM users WHERE active=1')}
