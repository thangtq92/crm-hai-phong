"""Đón người mới 30 ngày: bốn mốc ngày 1, 7, 14, 30 tính từ ngày vào làm trong hồ sơ nhân viên, có một người đi kèm.
Quản lý bấm Bắt đầu cho từng người, CRM không tự bật cho ai. Chỉ người đang ở ngày 1 tới 30 mới bắt đầu được; hồ sơ thiếu ngày vào làm thì ghi thiếu, không đoán.
Quyền lấy nguyên phần Nhân sự: xem theo ns_nen.duoc_xem, bấm theo ns_nen.duoc_duyet. Người đi kèm chỉ là một cái tên ghi vào đợt, không được thêm quyền nào.
Điều nên sửa viết ở ngày 30: chỉ chính người viết, Quản trị nhân sự và Chủ hệ thống đọc được (AI_DOC, hiện ngay trên ô nhập)."""
from . import giao_viec, huong_dan, huong_dan_quyen, nen, thong_bao
from . import ns_nen as N
from .nen import Loi, one, route, rows, so_nguyen
from .nguoi_moi_bai import MOC, ngay_thu, tien_do

HAN = 30        # chỉ bắt đầu được khi đang ở ngày 1 tới ngày này
CON_HIEN = 45   # qua ngày này thì thôi hiện ở Trang của tôi
AI_DOC = 'Chỉ bạn, Quản trị nhân sự và Chủ hệ thống đọc được. Quản lý trực tiếp và người đi kèm chỉ thấy là bạn đã viết, không thấy nội dung.'
SCHEMA = """
-- Mỗi lần đón một dòng. kem = id nhân viên đi kèm. viec_id = phiếu giao việc đầu tiên (bảng giao_viec của Trung tâm). y = điều nên sửa
CREATE TABLE IF NOT EXISTS nguoi_moi(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), kem INTEGER NOT NULL REFERENCES nhan_vien(id), bat_dau TEXT NOT NULL, boi INTEGER NOT NULL,
  viec_id INTEGER, y TEXT NOT NULL DEFAULT '', y_luc TEXT NOT NULL DEFAULT '', bo INTEGER NOT NULL DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS nm_nv ON nguoi_moi(nv_id, bat_dau) WHERE bo=0;
CREATE TABLE IF NOT EXISTS nguoi_moi_xong(dot_id INTEGER NOT NULL REFERENCES nguoi_moi(id), khoa TEXT NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(dot_id, khoa)) WITHOUT ROWID;
"""
# Đợt còn hiệu lực: chưa dừng, và bắt đầu từ ngày vào làm hiện tại (nghỉ rồi vào lại thì ngày vào làm đổi, đợt cũ hết hiệu lực)
DOT = """SELECT m.*,n.ten,n.ma,n.ngay_vao,n.tai_khoan_id tk,n.chuc_danh,n.cham,p.ten phong,k.ten kem_ten,CASE k.nghi_viec WHEN 1 THEN k.ngay_nghi ELSE '' END kem_het,COALESCE(q.ten,t.ten,'') ql_ten
  FROM nguoi_moi m JOIN nhan_vien n ON n.id=m.nv_id JOIN nhan_vien k ON k.id=m.kem LEFT JOIN phong p ON p.id=n.phong_id
  LEFT JOIN nhan_vien q ON q.id=n.quan_ly_id LEFT JOIN nhan_vien t ON t.id=p.truong_id AND t.id<>n.id
  WHERE m.bo=0 AND n.nghi_viec=0 AND n.ngay_vao<>'' AND substr(m.bat_dau,1,10)>=n.ngay_vao"""


def khoi_tao():
    N.db().executescript(SCHEMA)


# ---------- Đọc dữ liệu ----------
def _dau(ids):
    return ','.join('?' * len(ids))


def _xong(ids):
    kq = {i: set() for i in ids}
    for r in N.db().execute(f'SELECT dot_id,khoa FROM nguoi_moi_xong WHERE dot_id IN({_dau(ids)})', ids):
        kq[r[0]].add(r[1])
    return kq


def _viec(ds):
    """{id phiếu: {id, ten, tt, han}} của những phiếu còn và đúng là giao cho người mới đó."""
    ai = {r['viec_id']: r['tk'] for r in ds if r['viec_id']}
    return {v['id']: v for v in rows(nen.db().execute(f'SELECT id,ten,tt,han,ai FROM giao_viec WHERE bo=0 AND id IN({_dau(ai)})', list(ai))) if v['ai'] == ai[v['id']]}


def hien(ds, nay):
    xong, viec = _xong([r['id'] for r in ds]), _viec(ds)
    kq = []
    for r in ds:
        v = viec.get(r['viec_id'])
        kq.append({k: r[k] for k in ('id', 'nv_id', 'ten', 'phong', 'chuc_danh', 'ngay_vao', 'kem_ten', 'tk')} | {
            'ngay': ngay_thu(r['ngay_vao'], nay), 'moc': tien_do(r, xong[r['id']], v, nay), 'viec': v and {k: v[k] for k in ('id', 'ten', 'tt', 'han')}, 'y_co': bool(r['y_luc']),
            'kem_nghi': bool(r['kem_het']) and r['kem_het'] < nay})  # người đi kèm đã qua ngày làm cuối: màn nhắc chọn người khác
    return kq


def cua_minh(u):
    """Đợt đang chạy của chính người này, None nếu không có."""
    n = N.cua(u)
    return one(N.db().execute(DOT + ' AND m.nv_id=? ORDER BY m.id DESC LIMIT 1', (n['id'],))) if n else None


def co_ten(nv_id):
    """Đang là người mới hoặc người đi kèm trong một đợt chưa dừng: những người có thể nhận tin loại này."""
    return bool(N.db().execute('SELECT 1 FROM nguoi_moi WHERE bo=0 AND (nv_id=? OR kem=?) LIMIT 1', (nv_id, nv_id)).fetchone())


def _duoc_bam(u):
    """Những nhân viên người này được bấm Bắt đầu, đổi người đi kèm: None là mọi người. Cùng luật ns_nen.duoc_duyet, tính một lần cho cả danh sách."""
    if N.la_hr(u):
        return None
    n = N.cua(u)
    return N.cap_duoi(n['id']) if n else set()


def _loc(cot, tap):
    """Điều kiện SQL theo một tập id; None là không lọc."""
    return ('', ()) if tap is None else (f' AND {cot} IN({_dau(tap)})', tuple(tap))


def cho_bat_dau(u, nay):
    """(người đang ở ngày 1 tới 30 mà chưa bắt đầu, người có hồ sơ thiếu ngày vào làm), chỉ trong phần người này được bấm và không gồm chính mình."""
    dk, ts = _loc('n.id', _duoc_bam(u))
    ds = rows(N.db().execute(f"""SELECT n.id,n.ten,n.ngay_vao,n.tai_khoan_id tk,n.chuc_danh,substr(n.tao,1,10) tao,p.ten phong FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id
        WHERE n.nghi_viec=0 AND n.tai_khoan_id IS NOT ? AND (n.ngay_vao='' OR n.ngay_vao BETWEEN ? AND ?) AND NOT EXISTS(SELECT 1 FROM nguoi_moi m WHERE m.nv_id=n.id AND m.bo=0 AND n.ngay_vao<>'' AND substr(m.bat_dau,1,10)>=n.ngay_vao){dk}
        ORDER BY n.ngay_vao DESC,n.ten LIMIT 100""", (u['id'], nen.lui_ngay(HAN - 1, nay)[:10], nay, *ts)))
    # Hồ sơ tự lập cùng tài khoản lấy ngày lập làm ngày vào: người làm lâu mới có tài khoản cũng lọt vào đây, nên nhắc quản lý xem lại
    co = [{k: n[k] for k in ('id', 'ten', 'phong', 'chuc_danh', 'ngay_vao')} | {'ngay': ngay_thu(n['ngay_vao'], nay), 'tk': bool(n['tk']), 'trung': n['ngay_vao'] == n['tao']} for n in ds if n['ngay_vao']]
    return co, [{'id': n['id'], 'ten': n['ten'], 'phong': n['phong']} for n in ds if not n['ngay_vao']]


def _dot_xem(u, tu, moi, tu_ngay=''):
    """(các đợt người này được xem, tổng số), không gồm đợt của chính mình."""
    dk, ts = _loc('m.nv_id', N.duoc_xem(u))
    dk, ts = f'{DOT} AND n.tai_khoan_id IS NOT ? AND n.ngay_vao>=?{dk}', (u['id'], tu_ngay, *ts)
    tong = N.db().execute(f'SELECT COUNT(*) FROM ({dk})', ts).fetchone()[0]
    return rows(N.db().execute(dk + ' ORDER BY n.ngay_vao DESC,m.id DESC LIMIT ? OFFSET ?', (*ts, moi, tu))), tong


def phan(u):
    """Trang của tôi có tấm Người mới không: 'toi' là người mới, 'ql' là người quản lý có người mới, '' là không có gì để hiện."""
    nay = N.nay()
    m = cua_minh(u)
    if m and ngay_thu(m['ngay_vao'], nay) <= CON_HIEN:
        return 'toi'
    if N.duoc_xem(u) == set():
        return ''
    return 'ql' if _dot_xem(u, 0, 1, nen.lui_ngay(CON_HIEN - 1, nay)[:10])[1] or any(cho_bat_dau(u, nay)) else ''


def _nguoi_kem():
    """Người đang làm và có tài khoản đang mở, để chọn đi kèm."""
    mo = {r[0] for r in nen.db().execute('SELECT id FROM tai_khoan WHERE hoat_dong=1')}
    return [{'id': r['id'], 'ten': r['ten'], 'phong': r['phong'] or '', 'tk': r['tk']} for r in N.db().execute(
        'SELECT n.id,n.ten,n.tai_khoan_id tk,p.ten phong FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id WHERE n.nghi_viec=0 AND n.ngay_vao<=? ORDER BY n.ten', (N.nay(),)) if r['tk'] in mo]


def _y_doc(u, ids):
    """Nội dung điều nên sửa, chỉ cho Quản trị nhân sự và Chủ hệ thống."""
    return {r['id']: {'y': r['y'], 'y_luc': r['y_luc']} for r in N.db().execute(f"SELECT id,y,y_luc FROM nguoi_moi WHERE y_luc<>'' AND id IN({_dau(ids)})", ids)} if N.la_hr(u) and ids else {}


# ---------- Ghi ----------
def _dot(id_, xem=None):
    """Một đợt còn hiệu lực. xem: tập id nhân viên được đụng tới, None là mọi người; ngoài tập thì báo như không có."""
    r = one(N.db().execute(DOT + ' AND m.id=?', (so_nguyen(id_, 'Đợt đón người mới'),)))
    if not r or xem is not None and r['nv_id'] not in xem:
        raise Loi('Không tìm thấy người mới này', 404)
    return r


def _dot_bam(x):
    r = _dot(x.body.get('id'), _duoc_bam(x.user))
    if not N.duoc_duyet(x.user, r['nv_id']):
        raise Loi('Bạn không tự làm việc này cho mình được. Nhờ quản lý hoặc Nhân sự', 403)
    return r


def _kem(id_, nv_id):
    k = next((n for n in _nguoi_kem() if n['id'] == so_nguyen(id_, 'Người đi kèm')), None)
    if not k:
        raise Loi('Chọn người đi kèm đang làm việc và có tài khoản CRM')
    if k['id'] == nv_id:
        raise Loi('Người đi kèm phải là người khác')
    return k


def _bao_kem(k, ten, vao, u, khoa):
    thong_bao.bao('nguoi_moi', [k['tk']], f'Bạn đi kèm {ten} trong 30 ngày đầu', f"Vào làm ngày {vao[8:]}/{vao[5:7]}. Gặp nhau ngay hôm nay, chỉ chỗ ngồi, cách chấm công, chỗ hỏi khi vướng.", 'chat-nb', 'Nhắn cho người mới', u['ten'], khoa=khoa)


def bat_dau(u, nv_id, kem_id):
    nay, luc = N.nay(), N.gio().isoformat()
    n = N.nhan_vien(nv_id, _duoc_bam(u))
    if not N.duoc_duyet(u, n['id']):
        raise Loi('Bạn không tự bắt đầu cho mình được. Nhờ quản lý hoặc Nhân sự', 403)
    so = ngay_thu(n['ngay_vao'], nay)
    if so is None:
        raise Loi('Hồ sơ chưa có ngày vào làm. Nhờ Nhân sự điền rồi bắt đầu')
    if n['nghi_viec'] or not 1 <= so <= HAN:
        raise Loi(f'Chỉ bắt đầu cho người đang làm và vào trong {HAN} ngày gần đây')
    if not n['tai_khoan_id'] or not nen.db().execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (n['tai_khoan_id'],)).fetchone():
        raise Loi('Người này chưa có tài khoản CRM đang mở. Tạo tài khoản trước')
    k = _kem(kem_id, n['id'])
    with N.ghi() as d:
        if d.execute(DOT + ' AND m.nv_id=?', (n['id'],)).fetchone():
            raise Loi('Người này đã được bắt đầu rồi', 409)
        id_ = nen.chen(d, 'nguoi_moi', {'nv_id': n['id'], 'kem': k['id'], 'bat_dau': luc, 'boi': u['id']})
    nen.nhat_ky(u['id'], 'Bắt đầu đón người mới', f"{n['ten']} ({n['ma']}), đi kèm: {k['ten']}")
    thong_bao.bao('nguoi_moi', [n['tai_khoan_id']], '30 ngày đầu của bạn đã sẵn sàng', f"{k['ten']} đi kèm bạn. Mở Trang của tôi để xem việc của từng mốc.", 'trang-toi', 'Mở Trang của tôi', u['ten'], khoa=f'nguoi-moi:{id_}')
    _bao_kem(k, n['ten'], n['ngay_vao'], u, f"nguoi-moi-kem:{id_}:{k['id']}")
    return id_


def _danh_dau(r, khoa, xong):
    """Chỉ nhận những dòng người mới tự đánh dấu; việc đầu tiên lấy theo phiếu, ngày 30 lấy theo bài viết."""
    co = {v['k'] for m in tien_do(r, set(), None, N.nay()) for v in m['viec']} - {'viec', 'y'}
    if not isinstance(khoa, str) or khoa not in co:
        raise Loi('Mục này không còn trong danh sách, tải lại để xem')
    with N.ghi() as d:
        if xong:
            d.execute('INSERT OR IGNORE INTO nguoi_moi_xong VALUES(?,?,?)', (r['id'], khoa, N.gio().isoformat()))
        else:
            d.execute('DELETE FROM nguoi_moi_xong WHERE dot_id=? AND khoa=?', (r['id'], khoa))


def _noi_viec(u, r, viec_id):
    """Nối phiếu vừa giao. Phiếu phải là của người mới này và người bấm phải thấy được phiếu theo quyền của Giao việc."""
    dk, ts = giao_viec._loc(u)
    v = one(nen.db().execute(f'SELECT v.id,v.ten FROM giao_viec v WHERE {dk} AND v.id=? AND v.ai=?', (*ts, so_nguyen(viec_id, 'Phiếu việc'), r['tk'])))
    if not v:
        raise Loi('Không tìm thấy phiếu việc này của người mới', 404)
    with N.ghi() as d:
        nen.sua(d, 'nguoi_moi', r['id'], {'viec_id': v['id']})


def _cua_toi_hoac_loi(u):
    r = cua_minh(u)
    if not r:
        raise Loi('Bạn chưa có đợt 30 ngày đầu nào đang chạy', 404)
    return r


# ---------- API ----------
@route('GET', '/tt/api/nguoi-moi')
def xem(x):
    """?trang=&moi=. minh: phần của chính mình; ds: các đợt được xem; cho, thieu, kem: chỉ có gì khi người này được bấm Bắt đầu cho ai đó."""
    u, nay = x.user, N.nay()
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 10, 'Số dòng')
    if moi not in (10, 20, 50, 100) or trang > 100_000:
        raise Loi('Số dòng chưa đúng')
    m, minh = cua_minh(u), None
    if m:
        minh = hien([m], nay)[0] | {'ql_ten': m['ql_ten'], 'y': m['y'], 'y_mo': ngay_thu(m['ngay_vao'], nay) >= MOC[-1], 'ai_doc': AI_DOC, 'co_bai': huong_dan.lay('index.html') is not None}
        for v in (v for moc in minh['moc'] for v in moc['viec'] if v.get('bai')):  # bài của màn chưa được mở thì không để link chết
            v['bai'] = v['bai'] if huong_dan_quyen.duoc(v['bai'], u) else ''
    ds, tong = _dot_xem(u, (trang - 1) * moi, moi)
    bam, y = _duoc_bam(u), _y_doc(u, [r['id'] for r in ds])
    giao = None if giao_viec.het(u) else giao_viec.duoi(u)
    ds = [r | {'bam': bam is None or r['nv_id'] in bam, 'giao': giao is None or r['tk'] in giao} | y.get(r['id'], {}) for r in hien(ds, nay)]
    cho, thieu = cho_bat_dau(u, nay) if bam != set() else ([], [])
    return {'nay': nay, 'minh': minh, 'ds': ds, 'tong': tong, 'trang': trang, 'moi': moi, 'cho': cho, 'thieu': thieu, 'kem': [{k: n[k] for k in ('id', 'ten', 'phong')} for n in _nguoi_kem()] if bam != set() else [], 'doc_y': N.la_hr(u)}


@route('POST', '/tt/api/nguoi-moi/bat-dau')
def bat_dau_(x):
    """{nv_id, kem_id}: quản lý bấm bắt đầu cho một người."""
    return {'id': bat_dau(x.user, so_nguyen(x.body.get('nv_id'), 'Nhân viên'), x.body.get('kem_id'))}


@route('POST', '/tt/api/nguoi-moi/doi-kem')
def doi_kem(x):
    """{id, kem_id}: đổi người đi kèm."""
    r = _dot_bam(x)
    k = _kem(x.body.get('kem_id'), r['nv_id'])
    if k['id'] == r['kem']:
        return
    with N.ghi() as d:
        nen.sua(d, 'nguoi_moi', r['id'], {'kem': k['id']})
    nen.nhat_ky(x.user['id'], 'Đổi người đi kèm', f"{r['ten']} ({r['ma']}): {r['kem_ten']} thành {k['ten']}")
    _bao_kem(k, r['ten'], r['ngay_vao'], x.user, f"nguoi-moi-kem:{r['id']}:{k['id']}")


@route('POST', '/tt/api/nguoi-moi/dung')
def dung(x):
    """{id}: bấm nhầm thì dừng. Dữ liệu còn giữ, chỉ thôi hiện; bắt đầu lại được."""
    r = _dot_bam(x)
    with N.ghi() as d:
        nen.sua(d, 'nguoi_moi', r['id'], {'bo': 1})
    nen.nhat_ky(x.user['id'], 'Dừng đón người mới', f"{r['ten']} ({r['ma']})")


@route('POST', '/tt/api/nguoi-moi/viec')
def noi_viec(x):
    """{id, viec_id}: nối phiếu vừa tạo ở Giao việc làm việc nhỏ đầu tiên."""
    _noi_viec(x.user, _dot_bam(x), x.body.get('viec_id'))


@route('POST', '/tt/api/nguoi-moi/xong')
def xong(x):
    """{khoa, xong}: người mới tự đánh dấu dòng của mình. Không nhận id của ai khác."""
    _danh_dau(_cua_toi_hoac_loi(x.user), x.body.get('khoa'), x.body.get('xong', True) is not False)


@route('POST', '/tt/api/nguoi-moi/y')
def viet_y(x):
    """{y}: điều nên sửa, mở từ ngày 30. Viết lại được, bản sau thay bản trước."""
    r, y = _cua_toi_hoac_loi(x.user), nen.chuoi(x.body.get('y'), 1000)
    if ngay_thu(r['ngay_vao'], N.nay()) < MOC[-1]:
        raise Loi('Phần này mở từ ngày 30')
    if len(y) < 10:
        raise Loi('Viết ít nhất một câu, để người đọc hiểu cần sửa gì')
    with N.ghi() as d:
        nen.sua(d, 'nguoi_moi', r['id'], {'y': y, 'y_luc': N.gio().isoformat()})
    thong_bao.bao('nguoi_moi', [i for i in thong_bao.vai('nhan_su', 'chu') if i != x.user['id']], 'Một người mới vừa viết điều nên sửa', 'Mở Trang của tôi, mục Người mới để đọc.', 'trang-toi', 'Mở để đọc', khoa=f"nguoi-moi-y:{r['id']}")
