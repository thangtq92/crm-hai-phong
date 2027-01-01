"""Chat nội bộ: nhóm và cuộc nhắn riêng. Ai cũng tạo nhóm được; thêm người, đổi tên, mời ra, đóng nhóm thì phải là trưởng nhóm. Nhóm của dự án: xem trao_doi_du_an."""
from . import nen
from . import trao_doi as T
from . import trao_doi_du_an as DA
from .nen import Loi, bay_gio, chen, chuoi, ghi, nhat_ky, route, rows, so_nguyen

DONG = 200  # người một nhóm


@route('GET', '/tt/api/tc/phong')
def ds(x):
    """Mọi thứ cần để mở màn chat: phòng của tôi, danh bạ, nhóm người chọn nhanh, số chưa đọc. stt lấy TRƯỚC để không sót tin tới giữa chừng."""
    from . import loi_khen, trao_doi_ht
    from .gui_tin import _noi_nhan
    stt = x.db.execute('SELECT n FROM tc_dem').fetchone()[0]
    n = _noi_nhan()
    from .nv_ai import VAI
    phong = {}
    for p in n['phong']:
        for i in p['ai']:
            phong[i] = p['ten']
    ng = [{k: v for k, v in r.items() if v} | ({'phong': phong[r['id']]} if r['id'] in phong else {}) for r in rows(x.db.execute('SELECT id,ten,anh,gioi,hoat_dong=0 nghi,ai FROM tai_khoan ORDER BY ten'))]
    cua = DA.chon_duoc(x.user)
    trong = {d['ma'] for d in cua}  # tên và người của dự án khác không gửi ra
    for r in ng:
        if r.get('ai'):
            r['chuc'] = VAI.get(r['ai'], '')
    return {'toi': x.user['id'], 'stt': stt, 'phong': T.xep_phong(x.user['id']), 'nguoi': ng, 'nhanh': [{'ten': i['ten'], 'ai': i['ai']} for i in n['phong'] + [d for d in n['du-an'] if d['id'] in trong] if i['ai']],
            'so': T.so_chua(x.user['id']), 'on': T.dang_mo(), 'ht': trao_doi_ht.chon_duoc(x.user), 'da': cua, 'da_ai': DA.ai_o_dau(x.user), 'khen': loi_khen.bat()}


def ds_nguoi(v, tran=DONG):
    if not isinstance(v, list) or len(v) > tran:
        raise Loi('Danh sách người chưa đúng')
    ids = sorted({so_nguyen(i, 'Người') for i in v})
    co = {r[0] for r in nen.db().execute(f'SELECT id FROM tai_khoan WHERE hoat_dong=1 AND id IN({T.dau_hoi(ids)})', ids)}
    if len(co) != len(ids):
        raise Loi('Có người không còn làm việc trên CRM. Tải lại trang rồi chọn lại')
    return ids


def _ten(v):
    t = chuoi(v, 80).replace('\n', ' ')
    if len(t) < 2:
        raise Loi('Tên nhóm cần ít nhất 2 chữ')
    return t


def phong_rieng(d, a, b):
    """Phòng nhắn riêng của hai người, chưa có thì tạo. Gọi trong ghi()."""
    cap = f'{min(a, b)}:{max(a, b)}'
    r = d.execute('SELECT id FROM tc_phong WHERE cap=?', (cap,)).fetchone()
    if r:
        return r[0]
    n = T.stt(d)
    pid = chen(d, 'tc_phong', dict(kieu='rieng', cap=cap, tao_boi=a, tao=bay_gio(), stt=n))
    d.executemany('INSERT INTO tc_tv(phong_id,tk_id,vao,stt) VALUES(?,?,?,?)', [(pid, i, bay_gio(), n) for i in {a, b}])
    return pid


def _them(d, pid, ai, tin_cu=False):
    """Thêm người; người từng rời thì vào lại. Mặc định chỉ thấy tin từ lúc vào; tin_cu=True (trưởng nhóm chọn) thì thấy cả tin cũ, trừ tin trước lần nhóm gỡ hay đổi dự án; không tính là chưa đọc."""
    cuoi, moc = d.execute('SELECT COALESCE((SELECT MAX(id) FROM tc_tin WHERE phong_id=p.id),0),moc FROM tc_phong p WHERE id=?', (pid,)).fetchone()
    d.executemany("""INSERT INTO tc_tv(phong_id,tk_id,vao,nhan_den,doc_den,stt,tu_id) VALUES(?,?,?,?,?,?,?)
        ON CONFLICT(phong_id,tk_id) DO UPDATE SET ra='',truong=0,vao=excluded.vao,nhan_den=excluded.nhan_den,doc_den=excluded.doc_den,stt=excluded.stt,tu_id=excluded.tu_id""", [(pid, i, bay_gio(), cuoi, cuoi, T.stt(d), moc if tin_cu else cuoi) for i in ai])


def _ke(ids):
    t = T.ten_nguoi(ids)
    ds_ = [t[i] for i in ids if i in t]
    return ', '.join(ds_[:5]) + (f' và {len(ds_) - 5} người nữa' if len(ds_) > 5 else '')


def _nhom(x, truong=True):
    p = T.trong_phong(x.user['id'], so_nguyen(x.body.get('id'), 'Nhóm'))
    if p['kieu'] != 'nhom':
        raise Loi('Cuộc nhắn riêng không đổi được phần này')
    if truong and not p['truong']:
        raise Loi('Chỉ trưởng nhóm làm được việc này', 403)
    return p


def _tra(x, pid):
    return {'phong': (T.xep_phong(x.user['id'], [pid]) or [None])[0]}


@route('POST', '/tt/api/tc/rieng')
def mo_rieng(x):
    b = ds_nguoi([x.body.get('nguoi')])[0]
    with ghi() as d:
        pid = phong_rieng(d, x.user['id'], b)
    return _tra(x, pid)


@route('POST', '/tt/api/tc/nhom')
def tao(x):
    uid, ten = x.user['id'], _ten(x.body.get('ten'))
    ai = [i for i in ds_nguoi(x.body.get('nguoi') or []) if i != uid]
    if not ai:
        raise Loi('Chọn ít nhất một người vào nhóm')
    if x.db.execute('SELECT COUNT(*) FROM tc_phong WHERE tao_boi=? AND kieu=? AND tao>?', (uid, 'nhom', nen.lui_ngay(1))).fetchone()[0] >= 30:
        raise Loi('Hôm nay bạn đã tạo nhiều nhóm. Mai tạo tiếp', 429)
    with ghi() as d:
        da = DA.dung(x.user, x.body.get('da'), ai)
        pid = chen(d, 'tc_phong', dict(kieu='nhom', ten=ten, da=da, mo_ta=chuoi(x.body.get('mo_ta'), 300), tao_boi=uid, tao=bay_gio(), stt=T.stt(d)))
        _them(d, pid, [uid, *ai])
        d.execute('UPDATE tc_tv SET truong=1 WHERE phong_id=? AND tk_id=?', (pid, uid))
        T.ghi_tin(d, pid, uid, f'đã tạo nhóm và mời {_ke(ai)}', 'dong')
    T.danh_thuc([uid, *ai])
    return _tra(x, pid)


@route('POST', '/tt/api/tc/nhom/sua')
def sua(x):
    p = _nhom(x)
    ten, mo = _ten(x.body.get('ten')), chuoi(x.body.get('mo_ta'), 300)
    with ghi() as d:
        d.execute('UPDATE tc_phong SET ten=?,mo_ta=?,stt=? WHERE id=?', (ten, mo, T.stt(d), p['id']))
        if ten != p['ten']:
            T.ghi_tin(d, p['id'], x.user['id'], f'đã đổi tên nhóm thành “{ten}”', 'dong')
    T.danh_thuc(T.nguoi_trong(p['id']))
    return _tra(x, p['id'])


@route('POST', '/tt/api/tc/nhom/them')
def them(x):
    """{id, nguoi, tin_cu}. Chỉ trưởng nhóm. tin_cu=true: người mới đọc được cả tin trước lúc vào."""
    p, trong = _nhom(x), None
    ai = ds_nguoi(x.body.get('nguoi') or [])
    with ghi() as d:
        DA.kiem(DA.cua(d, p['id']), ai)  # xét trong khóa ghi: dự án của nhóm, người trong dự án có thể vừa đổi
        trong = T.nguoi_trong(p['id'], d)
        ai = [i for i in ai if i not in trong]
        if not ai:
            raise Loi('Những người này đã ở trong nhóm')
        if len(trong) + len(ai) > DONG:
            raise Loi(f'Nhóm tối đa {DONG} người')
        _them(d, p['id'], ai, x.body.get('tin_cu') is True)
        T.ghi_tin(d, p['id'], x.user['id'], f'đã thêm {_ke(ai)}', 'dong')
    T.danh_thuc(trong + ai)
    return _tra(x, p['id'])


def _ra(d, pid, uid):
    d.execute('UPDATE tc_tv SET ra=?,truong=0,ghim=0,stt=? WHERE phong_id=? AND tk_id=?', (bay_gio(), T.stt(d), pid, uid))
    if not DA.con_truong(d, pid):  # trưởng nhóm cuối cùng vừa rời: người vào sớm nhất lên thay
        r = d.execute("SELECT v.tk_id FROM tc_tv v JOIN tai_khoan t ON t.id=v.tk_id WHERE v.phong_id=? AND v.ra='' ORDER BY t.hoat_dong DESC,v.vao,v.tk_id LIMIT 1", (pid,)).fetchone()
        d.execute('UPDATE tc_tv SET truong=1,stt=? WHERE phong_id=? AND tk_id=?', (T.stt(d), pid, r[0])) if r else d.execute('UPDATE tc_phong SET an=1,stt=? WHERE id=?', (T.stt(d), pid))


@route('POST', '/tt/api/tc/nhom/bot')
def bot(x):
    p, i = _nhom(x), so_nguyen(x.body.get('nguoi'), 'Người')
    trong = T.nguoi_trong(p['id'])
    if i == x.user['id'] or i not in trong:
        raise Loi('Người này không ở trong nhóm' if i not in trong else 'Muốn tự rời thì bấm Rời nhóm')
    with ghi() as d:
        T.ghi_tin(d, p['id'], x.user['id'], f'đã mời {_ke([i])} ra khỏi nhóm', 'dong')
        _ra(d, p['id'], i)
    T.danh_thuc(trong)
    return _tra(x, p['id'])


@route('POST', '/tt/api/tc/nhom/truong')
def truong(x):
    p, i, co = _nhom(x), so_nguyen(x.body.get('nguoi'), 'Người'), x.body.get('co')
    trong = T.nguoi_trong(p['id'])
    if i not in trong or not isinstance(co, bool):
        raise Loi('Người này không ở trong nhóm')
    with ghi() as d:
        d.execute('UPDATE tc_tv SET truong=?,stt=? WHERE phong_id=? AND tk_id=?', (int(co), T.stt(d), p['id'], i))
        if not DA.con_truong(d, p['id']):
            raise Loi('Nhóm cần ít nhất một trưởng nhóm còn dùng CRM')
    T.danh_thuc(trong)
    return _tra(x, p['id'])


@route('POST', '/tt/api/tc/nhom/roi')
def roi(x):
    p = _nhom(x, False)
    trong = T.nguoi_trong(p['id'])
    with ghi() as d:
        T.ghi_tin(d, p['id'], x.user['id'], 'đã rời nhóm', 'dong')
        _ra(d, p['id'], x.user['id'])
    T.danh_thuc(trong)


@route('POST', '/tt/api/tc/nhom/du-an')
def du_an(x):
    """{id, da, moi_ra}: nhóm này của dự án nào. Có người ngoài dự án thì trả tên họ để hỏi lại; moi_ra=true mới gắn và mời họ ra."""
    p, da = _nhom(x), chuoi(x.body.get('da'), 40)
    with ghi() as d:
        cu = DA.cua(d, p['id'])
        if da == cu:  # không đổi thì không ghi gì, kể cả khi dự án đang tắt
            return _tra(x, p['id'])
        da, trong = DA.dung(x.user, da, []), T.nguoi_trong(p['id'], d)
        ngoai = DA.ngoai(da, trong)
        if ngoai and x.body.get('moi_ra') is not True:
            t = T.ten_nguoi(ngoai)
            return {'ngoai': [{'id': i, 'ten': t.get(i, '')} for i in ngoai]}
        if cu:  # gỡ hoặc đổi: người thêm sau này không mở được tin của dự án cũ, dù trưởng nhóm cho xem tin cũ
            d.execute('UPDATE tc_phong SET moc=(SELECT COALESCE(MAX(id),0) FROM tc_tin WHERE phong_id=?) WHERE id=?', (p['id'], p['id']))
        d.execute('UPDATE tc_phong SET da=?,stt=? WHERE id=?', (da, T.stt(d), p['id']))
        if da:
            d.execute('DELETE FROM tc_ht WHERE phong_id=? AND ma<>?', (p['id'], da))  # nhóm của dự án nào chỉ nhận tin hệ thống của dự án đó
        T.ghi_tin(d, p['id'], x.user['id'], f'đã đặt nhóm này là của dự án {DA.ten(da)}' if da else 'đã đặt nhóm này là nhóm chung công ty', 'dong')
        for i in ngoai:
            _ra(d, p['id'], i)
    nhat_ky(x.user['id'], 'Gắn dự án cho nhóm chat', f"{p['ten']}: {DA.ten(da) or 'nhóm chung'}")
    T.danh_thuc(trong)
    return _tra(x, p['id'])


@route('POST', '/tt/api/tc/nhom/dong')
def dong(x):
    """Đóng nhóm: không ai mở được nữa, tin vẫn còn trong dữ liệu."""
    p = _nhom(x)
    with ghi() as d:
        d.execute('UPDATE tc_phong SET an=1,stt=? WHERE id=?', (T.stt(d), p['id']))
        d.execute('DELETE FROM tc_ht WHERE phong_id=?', (p['id'],))
        nhat_ky(x.user['id'], 'Đóng nhóm chat', p['ten'])
    T.danh_thuc(T.nguoi_trong(p['id']))


@route('POST', '/tt/api/tc/tuy')
def tuy(x):
    """Riêng cho mình: {id, tat} tắt báo, {id, ghim} đưa lên đầu."""
    p = T.trong_phong(x.user['id'], so_nguyen(x.body.get('id'), 'Cuộc trò chuyện'))
    o = {k: int(x.body[k]) for k in ('tat', 'ghim') if isinstance(x.body.get(k), bool)}
    if not o:
        raise Loi('Chưa chọn gì để đổi')
    with ghi() as d:
        d.execute(f"UPDATE tc_tv SET {','.join(k + '=?' for k in o)},stt=? WHERE phong_id=? AND tk_id=?", (*o.values(), T.stt(d), p['id'], x.user['id']))
    T.danh_thuc([x.user['id']])
    return _tra(x, p['id'])
