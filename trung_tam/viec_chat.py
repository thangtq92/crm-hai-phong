"""Đưa việc giao trong Chat nội bộ ra Việc của tôi và thẻ Văn phòng. Chỉ đọc: giao, đánh dấu xong, nhắc hạn vẫn ở trao_doi_viec.py.
Lời của việc là tin nhắn, nên chỉ người đang ở trong cuộc trò chuyện đó đọc được; người khác chỉ biết có mấy việc."""
from . import muc_tieu, nen
from . import ns_nen as N
from . import trao_doi as T
from .nen import Loi, route, rows, so_nguyen

MOI_LAN = 50   # số việc bày ở Việc của tôi
TREN_THE = 2   # số việc bày trên thẻ Văn phòng
DA_DOI = 'Việc đã đổi lời sau khi bạn rời nhóm. Hỏi người giao để biết việc mới'
# Người nhận đã rời nhóm thì việc người khác giao vẫn là của họ: còn đếm, còn nhắc, chỉ không mở được nhóm. Việc tự ghi thì thôi, vì không còn ai đánh dấu được.
# Số trên menu Chat (trao_doi.so_chua) chỉ gồm việc mở được trong chat
# Việc đã mở phiếu chi tiết (viec_id) thì đếm ở kho giao_viec, không đếm hai lần
# CROSS JOIN: đi từ việc. Để máy tự chọn thì thẻ Văn phòng đọc hết tin của mọi nhóm người xem đang ở
_TU = """FROM tc_viec w CROSS JOIN tc_tin t ON t.id=w.tin_id AND t.xoa='' AND w.viec_id IS NULL JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=w.tk_id AND (v.ra='' OR w.boi<>w.tk_id) JOIN tc_phong p ON p.id=v.phong_id AND p.an=0"""
_XEP = "ORDER BY w.han='',w.han,w.tin_id"  # việc không có hạn xuống cuối


def _luc():
    return N.gio().strftime('%Y-%m-%dT%H:%M')


def loi_xem(nd, sua, ra):
    """Lời việc mà người này được đọc. Lời sửa sau lúc họ rời nhóm (ra) là nội dung mới của nhóm nên không đưa ra."""
    return DA_DOI if ra and sua >= ra else nd


def _loi(ds):
    """Lời việc của cả danh sách, tên người được nhắc chỉ hỏi một lần."""
    nd = [loi_xem(v['nd'], v.get('sua', ''), v.get('ra', '')) for v in ds]
    ten = T.ten_nguoi({int(i) for v in nd for i in T.NHAC.findall(v) if i != 'all'})
    return [T.chu_thuong(v, ten) for v in nd]


def cua_toi(uid):
    """{tong, ds:[{tin, p, ten, han, tre, giao, phong, roi}]}: việc trong chat mình chưa làm xong. phong rỗng: nhắn riêng. roi: mình đã rời nhóm, người giao đánh dấu xong giúp; lời việc sửa sau đó thì che."""
    d, luc = nen.db(), _luc()
    ds = rows(d.execute(f"SELECT w.tin_id,w.han,w.boi,t.phong_id,t.nd,t.sua,p.ten phong,k.ten giao,v.ra {_TU} LEFT JOIN tai_khoan k ON k.id=w.boi WHERE w.tk_id=? AND w.xong='' {_XEP} LIMIT ?", (uid, MOI_LAN)))
    tong = len(ds) if len(ds) < MOI_LAN else d.execute(f"SELECT COUNT(*) {_TU} WHERE w.tk_id=? AND w.xong=''", (uid,)).fetchone()[0]
    return {'tong': tong, 'ds': [{'tin': v['tin_id'], 'p': v['phong_id'], 'ten': ten, 'han': v['han'], 'tre': bool(v['han']) and v['han'] < luc, 'giao': '' if v['boi'] == uid else v['giao'] or '', 'phong': v['phong'], 'roi': bool(v['ra'])} for v, ten in zip(ds, _loi(ds))]}


def xong_tu(uid, ngay):
    """Số việc trong chat mình đã xong từ ngày này."""
    return nen.db().execute("SELECT COUNT(*) FROM tc_viec w JOIN tc_tin t ON t.id=w.tin_id AND t.xoa='' WHERE w.viec_id IS NULL AND w.dong=0 AND w.tk_id=? AND w.xong>=?", (uid, ngay)).fetchone()[0]


def cho_the(uid, ids):
    """{tài khoản: {so, tre, viec:[{ten, han, tre}]}} cho thẻ Văn phòng. uid: người đang xem; nơi gọi đã lọc ids theo quyền xem việc.
    so, tre đếm đủ; viec chỉ gồm việc ở cuộc trò chuyện mà người xem cũng đang ở trong."""
    if not ids:
        return {}
    d, luc, o = nen.db(), _luc(), T.dau_hoi(ids)
    kq = {r[0]: {'so': r[1], 'tre': r[2], 'viec': []} for r in d.execute(f"SELECT w.tk_id,COUNT(*),SUM(w.han<>'' AND w.han<?) {_TU} WHERE w.xong='' AND w.tk_id IN({o}) GROUP BY 1", (luc, *ids))}
    if not kq:
        return {}
    ds = rows(d.execute(f"""SELECT * FROM (SELECT w.tk_id,w.han,w.tin_id,t.nd,ROW_NUMBER() OVER(PARTITION BY w.tk_id {_XEP}) thu {_TU}
        JOIN tc_tv x ON x.phong_id=t.phong_id AND x.tk_id=? AND x.ra='' AND NOT {T.TRUOC.format('x')} WHERE w.xong='' AND w.tk_id IN({o})) WHERE thu<=? ORDER BY tk_id,thu""", (uid, *ids, TREN_THE)))
    for v, ten in zip(ds, _loi(ds)):
        kq[v['tk_id']]['viec'].append({'ten': ten[:120], 'han': v['han'], 'tre': bool(v['han']) and v['han'] < luc})
    return kq


@route('GET', '/tt/api/viec/tu-chat')
def tu_chat(x):
    """?tin=&nguoi=: lời việc trong chat để điền sẵn vào phiếu, hoặc mã phiếu nếu đã có."""
    t, p = T.tin_cua(x.user['id'], so_nguyen(x.q.get('tin'), 'Tin'))
    ai = so_nguyen(x.q.get('nguoi') or x.user['id'], 'Người')
    r = x.db.execute('SELECT boi,han,viec_id,xong FROM tc_viec WHERE tin_id=? AND tk_id=?', (t['id'], ai)).fetchone()
    if not r or x.user['id'] not in (ai, r['boi']):
        raise Loi('Không thấy việc này', 404)
    nd = T.chu_thuong(t['nd'])
    ten = nd.split('\n')[0][:120]
    return {'viec_id': r['viec_id'], 'xong': bool(r['xong']), 'tin': t['id'], 'ten': ten, 'mo_ta': nd if nd != ten else '', 'han': r['han'][:10], 'nhom': p['kieu'] == 'nhom', 'ai': muc_tieu.nguoi({ai}).get(ai)}
