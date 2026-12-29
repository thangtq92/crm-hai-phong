"""Chat nội bộ: ghim tin lên đầu phòng, thu hồi (gỡ cho cả phòng) và xóa ở phía mình (người khác vẫn thấy). Nhận một tin {id} hoặc nhiều tin cùng phòng {ds: [id]}."""
from . import nen
from . import trao_doi as T
from .nen import Loi, bay_gio, ghi, route, rows, so_nguyen

NHIEU = 50  # tin một lần chọn
GHIM = 5    # tin ghim một phòng


def cac_tin(uid, b, tran=NHIEU):
    """(các tin cũ trước mới sau, phòng) từ {id} hoặc {ds}: mọi tin phải cùng một phòng mà người này đang ở trong."""
    ds = b['ds'] if b.get('ds') is not None else [b.get('id')]
    if not isinstance(ds, list) or not ds:
        raise Loi('Chưa chọn tin nào')
    if len(ds) > tran:
        raise Loi(f'Mỗi lần chọn nhiều nhất {tran} tin')
    ids = sorted({so_nguyen(i, 'Tin') for i in ds})
    tin = rows(nen.db().execute(f'SELECT * FROM tc_tin WHERE id IN({T.dau_hoi(ids)}) ORDER BY id', ids))
    p = T.trong_phong(uid, tin[0]['phong_id']) if tin else None
    if len(tin) != len(ids) or any(t['phong_id'] != p['id'] for t in tin) or T.bi_che(uid, p, ids):
        raise Loi('Không thấy tin này', 404)
    return tin, p


def _tra(uid, pid, ids):
    d = nen.db()
    return {'ds': T.xep_tin(rows(d.execute(f'SELECT * FROM tc_tin WHERE id IN({T.dau_hoi(ids)}) ORDER BY id', ids)), uid), 'phong': (T.xep_phong(uid, [pid]) or [None])[0], 'so': T.so_chua(uid)}


@route('POST', '/tt/api/tc/thu-hoi')
def thu_hoi(x):
    """Gỡ cho cả phòng: người gửi thu hồi tin của mình; trưởng nhóm gỡ được tin của người khác trong nhóm. Ảnh cũng không xem được nữa. Một tin không được phép thì không gỡ tin nào."""
    uid = x.user['id']
    tin, p = cac_tin(uid, x.body)
    if not (p['kieu'] == 'nhom' and p['truong']) and any(t['tk_id'] != uid for t in tin):
        raise Loi('Chỉ người gửi hoặc trưởng nhóm thu hồi được tin này', 403)
    if any(t['kieu'] == 'dong' for t in tin):
        raise Loi('Dòng này không thu hồi được')
    from . import trao_doi_viec, viec_phan_hoi
    ids, moi = [t['id'] for t in tin], [t for t in tin if not t['xoa']]
    if moi:
        with ghi() as d:
            if d.execute(f"SELECT 1 FROM tc_viec WHERE viec_id IS NOT NULL AND xong='' AND tin_id IN({','.join('?' * len(ids))})", ids).fetchone():
                raise Loi('Việc này đã có phiếu chi tiết. Mở phiếu, hủy việc trước rồi hãy thu hồi tin', 409)
            for t in moi:
                if t['kieu'] == 'viec':
                    trao_doi_viec.go(d, t)
                    viec_phan_hoi.bo_cho(d, 'chat', t['id'])
            d.executemany("UPDATE tc_tin SET nd='',tim='',chuyen='',xoa=?,stt=? WHERE id=? AND xoa=''", [(bay_gio(), T.stt(d), t['id']) for t in moi])
            for b in ('tc_anh', 'tc_icon', 'tc_nhac', 'tc_viec', 'tc_ghim', 'tc_tin_link'):
                d.execute(f'DELETE FROM {b} WHERE tin_id IN({T.dau_hoi(ids)})', ids)
            d.executemany('UPDATE tc_tin SET stt=? WHERE id=?', [(T.stt(d), g) for g in {t['goc_id'] for t in moi if t['goc_id']}])
        T.danh_thuc(T.nguoi_trong(p['id']))
    kq = _tra(uid, p['id'], ids)
    return kq | {'tin': kq['ds'][0]}


@route('POST', '/tt/api/tc/xoa')
def xoa(x):
    """Xóa ở phía mình: tin biến khỏi mọi máy của người này, người khác vẫn thấy. Việc mình chưa làm xong thì chưa xóa được, để không quên việc."""
    uid = x.user['id']
    tin, p = cac_tin(uid, x.body)
    ids = [t['id'] for t in tin]
    if x.db.execute(f"SELECT 1 FROM tc_viec WHERE tk_id=? AND xong='' AND tin_id IN({T.dau_hoi(ids)})", (uid, *ids)).fetchone():
        raise Loi('Có việc bạn chưa làm xong. Đánh dấu xong rồi mới xóa được')
    with ghi() as d:
        d.executemany('INSERT OR IGNORE INTO tc_an VALUES(?,?,?)', [(uid, i, T.stt(d)) for i in ids])
    T.danh_thuc([uid])
    return _tra(uid, p['id'], ids)


@route('POST', '/tt/api/tc/ghim')
def ghim(x):
    """{id, co}: ghim một tin lên đầu phòng cho mọi người cùng thấy. Ai trong phòng cũng ghim được; bỏ ghim thì là người đã ghim, trưởng nhóm, hoặc một trong hai người nhắn riêng."""
    uid, co = x.user['id'], x.body.get('co')
    (t,), p = cac_tin(uid, {'id': x.body.get('id')})
    if not isinstance(co, bool) or t['xoa'] or t['kieu'] == 'dong':
        raise Loi('Tin này không ghim được')
    cu = {r[0]: r[1] for r in x.db.execute("SELECT g.tin_id,g.tk_id FROM tc_ghim g WHERE g.phong_id=?", (p['id'],))}
    if co != (t['id'] in cu):
        if not co and p['kieu'] == 'nhom' and not p['truong'] and cu[t['id']] != uid:
            raise Loi('Chỉ người đã ghim hoặc trưởng nhóm bỏ ghim được', 403)
        with ghi() as d:
            if not co:
                d.execute('DELETE FROM tc_ghim WHERE tin_id=?', (t['id'],))
            elif d.execute('SELECT COUNT(*) FROM tc_ghim WHERE phong_id=?', (p['id'],)).fetchone()[0] >= GHIM:
                raise Loi(f'Đã ghim đủ {GHIM} tin. Bỏ ghim một tin cũ rồi ghim tin này')
            elif d.execute('INSERT OR IGNORE INTO tc_ghim VALUES(?,?,?,?)', (t['id'], p['id'], uid, bay_gio())).rowcount:
                T.ghi_tin(d, p['id'], uid, 'đã ghim một tin', 'dong')
            d.execute('UPDATE tc_phong SET stt=? WHERE id=?', (T.stt(d), p['id']))
        T.danh_thuc(T.nguoi_trong(p['id']))
    return {'phong': (T.xep_phong(uid, [p['id']]) or [None])[0]}
