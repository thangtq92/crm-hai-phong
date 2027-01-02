"""Việc giao nhanh trong nhóm chat mà người giao và người nhận đều không còn ở nhóm (đã rời hoặc đã khóa tài khoản): không ai đánh dấu được nữa nên trưởng nhóm, hoặc Chủ hệ thống, đóng hay giao lại.
Chủ hệ thống không ở trong nhóm thì chỉ thấy ai giao, ai nhận, hạn, tên nhóm, không đọc được lời việc. Việc đã có phiếu thì không kẹt: người giao, người làm và quản lý vẫn bấm ở phiếu."""
from . import muc_tieu, nen, thong_bao, trao_doi_viec, viec_phan_hoi
from . import trao_doi as T
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen

CON = "EXISTS(SELECT 1 FROM tc_tv v JOIN tai_khoan k ON k.id=v.tk_id AND k.hoat_dong=1 WHERE v.phong_id=t.phong_id AND v.ra='' AND v.tk_id IN({}))"
# Việc tự ghi thì thôi, không phải việc chung của nhóm
_TU = f"FROM tc_viec w CROSS JOIN tc_tin t ON t.id=w.tin_id AND t.xoa='' JOIN tc_phong p ON p.id=t.phong_id AND p.kieu='nhom' WHERE w.xong='' AND w.viec_id IS NULL AND w.boi<>w.tk_id AND NOT {CON.format('w.tk_id,w.boi')}"
# Chỉ người đang ở trong nhóm và thấy được tin này mới đọc lời việc
_DOC = f"EXISTS(SELECT 1 FROM tc_tv v WHERE v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' AND p.an=0 AND {T.MOI})"


def _quan(u):
    """(điều kiện, tham số): những việc người này xử lý được."""
    if u['vai_he_thong'] == 'chu':
        return '', ()
    return " AND p.an=0 AND EXISTS(SELECT 1 FROM tc_tv v WHERE v.phong_id=p.id AND v.tk_id=? AND v.ra='' AND v.truong=1)", (u['id'],)


def _trong(pids):
    """{phòng: [tài khoản còn dùng đang ở trong, trưởng nhóm đứng đầu]}, nhóm đã đóng thì không có ai."""
    kq = {}
    for r in nen.db().execute(f"""SELECT v.phong_id,v.tk_id,v.truong FROM tc_tv v JOIN tc_phong p ON p.id=v.phong_id AND p.an=0 JOIN tai_khoan k ON k.id=v.tk_id AND k.hoat_dong=1 AND k.ai=''
            WHERE v.ra='' AND v.phong_id IN({T.dau_hoi(pids)}) ORDER BY v.truong DESC,v.vao,v.tk_id""", list(pids)):
        kq.setdefault(r[0], []).append(r[1])
    return kq


def ds_ket(u, moi, trang):
    dk, ts = _quan(u)
    d = nen.db()
    tong = d.execute(f'SELECT COUNT(*) {_TU}{dk}', ts).fetchone()[0]
    ds = rows(d.execute(f"SELECT w.tin_id,w.tk_id,w.boi,w.han,t.phong_id,p.ten phong,CASE WHEN {_DOC} THEN t.nd ELSE '' END nd {_TU}{dk} ORDER BY w.han='',w.han,w.tin_id,w.tk_id LIMIT ? OFFSET ?", (u['id'], *ts, moi, (trang - 1) * moi))) if tong else []
    trong = _trong({v['phong_id'] for v in ds})
    ng = muc_tieu.nguoi({i for v in ds for i in (v['tk_id'], v['boi'])} | {i for c in trong.values() for i in c})
    ten, luc = T.ten_nguoi({int(i) for v in ds for i in T.NHAC.findall(v['nd']) if i != 'all'}), bay_gio()[:16]
    return {'tong': tong, 'ds': [{'tin': v['tin_id'], 'p': v['phong_id'], 'phong': v['phong'], 'ten': T.chu_thuong(v['nd'], ten), 'han': v['han'], 'tre': bool(v['han']) and v['han'] < luc, 'ai': ng.get(v['tk_id']), 'giao': ng.get(v['boi']),
                                  'chon': [{'id': i, 'ten': ng[i]['ten']} for i in trong.get(v['phong_id'], ()) if i in ng]} for v in ds]}


def _mot(d, u, tin, ai):
    dk, ts = _quan(u)
    r = one(d.execute(f'SELECT w.tin_id id,w.tk_id,w.boi,w.han,t.phong_id,t.nd,p.ten phong {_TU}{dk} AND w.tin_id=? AND w.tk_id=?', (*ts, tin, ai)))
    if r:
        return r
    # Người có quyền với nhóm mà việc không còn kẹt: nói rõ. Còn lại thì như không có việc này
    p = d.execute(f'SELECT 1 FROM tc_viec w JOIN tc_tin t ON t.id=w.tin_id JOIN tc_phong p ON p.id=t.phong_id WHERE w.tin_id=? AND w.tk_id=?{dk}', (tin, ai, *ts)).fetchone()
    raise Loi('Việc này đã được xử lý hoặc đã có người theo, tải lại để xem', 409) if p else Loi('Không thấy việc này', 404)


def _thoi_cho(d, r):
    d.execute("DELETE FROM viec_phan_hoi WHERE loai='chat' AND ma=? AND ai=? AND tra='' AND tre=0", (r['id'], r['tk_id']))
    d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), r['id']))


def dong(u, tin, ai, ly_do):
    """Đóng việc: thôi nhắc, thôi đếm. Không phải là làm xong nên không vào điểm của ai."""
    with ghi() as d:
        r = _mot(d, u, tin, ai)
        d.execute('UPDATE tc_viec SET xong=?,xong_boi=?,kq=?,dong=1 WHERE tin_id=? AND tk_id=?', (bay_gio(), u['id'], f'Đóng việc, chưa làm: {ly_do}', tin, ai))
        _thoi_cho(d, r)
        nhat_ky(u['id'], 'Đóng việc nhóm không còn ai theo', f"{r['phong']}, việc số {tin}")
    return r


def giao_lai(u, tin, ai, sang, han):
    """Chuyển việc cho người đang ở trong nhóm. Người bấm đứng tên giao; Chủ hệ thống ở ngoài nhóm thì trưởng nhóm đứng tên, để có người trong nhóm theo tiếp."""
    with ghi() as d:
        r = _mot(d, u, tin, ai)
        trong = _trong({r['phong_id']}).get(r['phong_id'], [])
        if sang not in trong:
            raise Loi('Chọn người đang ở trong nhóm và còn dùng CRM' if trong else 'Nhóm này không còn ai nên không giao lại được. Đóng việc này, rồi giao việc mới')
        if not han and r['han'] and r['han'] <= bay_gio()[:16]:
            raise Loi('Việc đã quá hạn. Chọn hạn mới cho người nhận')
        if d.execute('SELECT 1 FROM tc_viec WHERE tin_id=? AND tk_id=?', (tin, sang)).fetchone():
            raise Loi('Người này đã có phần trong việc này. Chọn người khác', 409)
        boi = u['id'] if u['id'] in trong else trong[0]
        d.execute('UPDATE tc_viec SET tk_id=?,boi=?,han=?,nhac=0 WHERE tin_id=? AND tk_id=?', (sang, boi, han or r['han'], tin, ai))
        d.execute('INSERT OR IGNORE INTO tc_nhac VALUES(?,?)', (tin, sang))
        d.execute('DELETE FROM tc_an WHERE tk_id=? AND tin_id=?', (sang, tin))
        _thoi_cho(d, r)
        viec_phan_hoi.them(d, 'chat', tin, [sang], boi)
        nhat_ky(u['id'], 'Giao lại việc nhóm không còn ai theo', f"{r['phong']}, việc số {tin}")
    return r | {'moi_boi': boi}


def _bao(u, r, viec, sang=None):
    """Gọi sau khi ghi xong. Người đã rời chỉ biết việc đã được xử lý, không nhận lời việc."""
    for k in trao_doi_viec.khoa_chuong(r):
        thong_bao.xong([r['tk_id']], khoa=k)
    T.danh_thuc(T.nguoi_trong(r['phong_id']))
    thong_bao.bao('viec_chat', {r['tk_id'], r['boi']} - {u['id']}, f"Việc ở nhóm {r['phong']} đã được {'giao lại cho người khác' if viec == 'giao' else 'đóng'}", 'Người giao và người nhận đều không còn ở nhóm nên việc này được xử lý lại. Bạn không phải làm gì thêm.', '', '', 'Chat nội bộ')
    if viec == 'giao':
        duong = f"chat-nb?p={r['phong_id']}&tin={r['id']}"
        thong_bao.bao('viec_chat', {sang} - {u['id']}, f"{u['ten']} giao lại việc cho bạn", T.chu_thuong(r['nd'])[:200], duong, 'Xem việc', 'Chat nội bộ', khoa=f"tcv:{r['id']}")
        thong_bao.bao('viec_chat', {r['moi_boi']} - {u['id'], sang}, f"Bạn theo dõi giúp một việc ở nhóm {r['phong']}", f"{u['ten']} vừa giao lại việc này. Người giao cũ đã rời nhóm nên bạn là người giao.", duong, 'Xem việc', 'Chat nội bộ')


@route('GET', '/tt/api/tc/viec/ket')
def ds(x):
    """?trang=&moi=: {tong, ds:[{tin, p, phong, ten, han, tre, ai, giao, chon:[{id, ten}]}]}. Trưởng nhóm thấy việc của nhóm mình, Chủ hệ thống thấy mọi nhóm, người khác nhận danh sách rỗng. ten rỗng: người xem không ở trong nhóm."""
    return ds_ket(x.user, *thong_bao.trang(x.q))


@route('POST', '/tt/api/tc/viec/ket')
def xu_ly(x):
    """{tin, nguoi, viec: dong | giao, ly_do (dong), sang, han? (giao)}."""
    b, viec = x.body, x.body.get('viec')
    tin, ai = so_nguyen(b.get('tin'), 'Việc'), so_nguyen(b.get('nguoi'), 'Người')
    if viec not in ('dong', 'giao'):
        raise Loi('Chọn đóng hoặc giao lại')
    if viec == 'dong':
        ly_do = chuoi(b.get('ly_do'), 200)
        if len(ly_do) < 3:
            raise Loi('Ghi lý do đóng việc này')
        r, sang = dong(x.user, tin, ai, ly_do), None
    else:
        sang, han = so_nguyen(b.get('sang'), 'Người nhận'), str(b.get('han') or '')
        trao_doi_viec.kiem_han(han)
        r = giao_lai(x.user, tin, ai, sang, han)
    _bao(x.user, r, viec, sang)
    return {'ok': True}
