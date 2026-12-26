"""API màn Tin nhắn khách: danh sách khách tiềm năng, một hội thoại, đơn soạn sẵn, lời báo, và phần cài đặt nối Pancake, Claude. Khóa không bao giờ được trả ra."""
import datetime as dt
import json
import re
import threading

from .core import Loi, bay_gio, bo_dau, chuoi, doc_int, hom_nay, ngoai_khoa, nhat_ky, one, route, rows
from .nguon import ai_chat as ai, cau_hinh, ghi_cau_hinh, lay_khoa, luu_khoa, pancake as pc, pk_chat as ch

QUYEN, CAI = 'tin-nhan', 'cd_du_lieu'
MO = 14  # ngày: các mục cần làm chỉ nhìn trong khoảng này


def _lui(**k):
    return (dt.datetime.now() - dt.timedelta(**k)).isoformat(timespec='seconds')


def _loc():
    """Điều kiện từng mục lọc."""
    mo, viec = f'{ch.CHUA_XONG} AND NOT {ch.DA_DON}', "h.muc IN('nong','am')"
    return {'can': f'{mo} AND {viec}', 'nong': f"{mo} AND h.muc='nong'", 'cho': f"{ch.CHUA_XONG} AND h.cho_tu<>'' AND h.loai='INBOX'", 'so': f"{mo} AND h.sdt<>''",
            'im': f"{mo} AND {viec} AND h.cho_tu='' AND h.khach_luc<='{_lui(hours=20)}'", 'don': ch.DA_DON, 'het': '1=1'}


@route('GET', '/api/chat', quyen=QUYEN)
def danh_sach(x):
    loc, (thay, a) = _loc(), ch.thay(x)
    k = x.q.get('loc') if x.q.get('loc') in loc else 'can'
    dk, tim = [thay], list(a)
    if x.q.get('page'):
        dk.append('h.page_id=?')
        tim.append(chuoi(x.q['page'], 60))
    if x.q.get('toi') == '1':
        dk.append('COALESCE(h.nhan,h.uid,c.owner_id)=?')
        tim.append(x.user['id'])
    q = chuoi(x.q.get('q'), 60)
    chung, den = ' AND '.join(dk), _lui(days=MO)
    dem = one(x.db.execute(f"SELECT {','.join(f'COALESCE(SUM({v}),0) {n}' for n, v in loc.items() if n != 'het')} FROM {ch.TU} WHERE {chung} AND h.khach_luc>=?", [*tim, den]))
    moi = min(doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1), 100)
    them, ts = f"{chung} AND {loc[k]}", list(tim)
    if k != 'het':
        them += ' AND h.khach_luc>=?'
        ts.append(den)
    if q:
        ids = _tim(x.db, q)
        them += f" AND h.id IN({','.join('?' * len(ids))})"
        ts += ids
    tong = x.db.execute(f'SELECT COUNT(*) FROM {ch.TU} WHERE {them}', ts).fetchone()[0]
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))
    # Cần làm: khách đang chờ lên trước, nóng trước ấm, ai chờ lâu hơn lên trước
    xep = "(h.cho_tu<>'') DESC, (h.muc='nong') DESC, CASE WHEN h.cho_tu<>'' THEN h.cho_tu END, h.khach_luc DESC" if k in ('can', 'nong', 'cho') else 'h.khach_luc DESC'
    ds = rows(x.db.execute(f"""SELECT h.id,h.page_id,h.loai,h.ten,h.sdt,h.trich,h.khach_luc,h.cho_tu,h.muc,h.diem,h.dau,h.ad_id<>'' qc,COALESCE(h.nhan,h.uid,c.owner_id) nguoi,{ch.DA_DON} co_don,{ch.CHUA_XONG} mo,c.id khach,
        json_extract(NULLIF(a.kq,''),'$.tom_tat') tom_tat,json_extract(NULLIF(a.kq,''),'$.chot') chot FROM {ch.TU} LEFT JOIN chat_ai a ON a.hoi_id=h.id AND a.den_luc>=h.dot_tu WHERE {them} ORDER BY {xep}, h.id LIMIT ? OFFSET ?""", [*ts, moi, (trang - 1) * moi]))
    for d in ds:
        d['dau'] = [ch.DAU[t][0] for t in json.loads(d['dau']) if t in ch.DAU]
    c = cau_hinh(x.db, ch.MA)
    return {'ds': ds, 'tong': tong, 'trang': trang, 'dem': dem, 'loc': k, 'page': rows(x.db.execute('SELECT id,ten FROM chat_page ORDER BY ten')), 'tt': _tinh_trang(x.db, c)}


def _tinh_trang(db, c):
    p = rows(db.execute('SELECT ten,loi,luc,bat,dung FROM chat_page'))
    a = ai.cai(db)
    return {'bat': bool(c.get('bat')), 'co_page': bool(p), 'luc': max((r['luc'] for r in p), default=''), 'con': ch.TRANG_THAI['con'], 'loi': [f"{r['ten']}: {r['loi']}" for r in p if r['bat'] and r['loi']],
            'ai': a['bat'], 'ai_dung': a['dung'], 'thu': not ch.goc().startswith('https:')}


def _tim(db, q):
    """Hội thoại khớp tên, số, hoặc chữ trong tin nhắn của khách. Mới nhất trước, tối đa 500."""
    t, so = bo_dau(q), re.sub(r'\D', '', q)
    kq = [r['id'] for r in db.execute('SELECT id,ten,sdt,trich FROM chat_hoi ORDER BY khach_luc DESC') if t in bo_dau(r['ten']) or t in bo_dau(r['trich']) or len(so) >= 3 and so in r['sdt']]
    return kq[:500]


def _mot(x, hid):
    thay, a = ch.thay(x)
    h = one(x.db.execute(f"SELECT h.*,c.id khach_id,c.name khach_ten,c.status khach_tt,c.owner_id,{ch.DA_DON} co_don,{ch.CHUA_XONG} mo FROM {ch.TU} WHERE h.id=? AND {thay}", [chuoi(hid, 120), *a]))
    if not h:
        raise Loi('Không tìm thấy hội thoại này, hoặc người khác đang phụ trách', 404)
    return h


@route('GET', '/api/chat/xem', quyen=QUYEN)
def xem(x):
    h = _mot(x, x.q.get('id'))
    tin = rows(x.db.execute('SELECT id,luc,ben,ten,chu,dinh FROM chat_tin WHERE hoi_id=? ORDER BY luc DESC,id DESC LIMIT 200', (h['id'],)))[::-1]
    for m in tin:
        m['dinh'] = json.loads(m['dinh'])
    a = one(x.db.execute('SELECT luc,den_luc,model,kq,loi FROM chat_ai WHERE hoi_id=?', (h['id'],)))
    kq = json.loads(a['kq']) if a and a['kq'] and a['den_luc'] >= h['dot_tu'] else None
    don = []
    if h['khach_id'] and x.co('don', 'don_tao', 'khach'):
        don = rows(x.db.execute(f"SELECT o.id,o.created,o.status,o.total FROM orders o WHERE o.customer_id=? AND NOT {ch.CHUA_LEN} ORDER BY o.created DESC LIMIT 5", (h['khach_id'],)))
    if h['don_id'] and all(d['id'] != h['don_id'] for d in don):
        don = rows(x.db.execute('SELECT id,created,status,total FROM orders WHERE id=?', (h['don_id'],))) + don
    p = one(x.db.execute('SELECT ten FROM chat_page WHERE id=?', (h['page_id'],)))
    rieng = x.co('xem_het') or h['owner_id'] in (None, x.user['id'])
    return {'id': h['id'], 'page': p['ten'] if p else '', 'loai': h['loai'], 'ten': h['ten'], 'sdt': h['sdt'], 'muc': h['muc'], 'diem': h['diem'], 'dau': [ch.DAU[t][0] for t in json.loads(h['dau']) if t in ch.DAU], 'the': json.loads(h['the']),
            'qc': h['ad_id'], 'cho_tu': h['cho_tu'], 'khach_luc': h['khach_luc'], 'nguoi': h['nhan'] or h['uid'] or h['owner_id'], 'nhan': h['nhan'], 'mo': bool(h['mo']), 'co_don': bool(h['co_don']), 'don_id': h['don_id'],
            'khach': {'id': h['khach_id'], 'ten': h['khach_ten'], 'tt': h['khach_tt'], 'mo': rieng} if h['khach_id'] else None, 'don': don, 'tin': tin, 'lien_ket': f"https://pancake.vn/{h['page_id']}?c_id={h['id']}",
            'ai': {'luc': a['luc'], 'cu': a['den_luc'] < h['khach_luc'], 'loi': a['loi'], 'model': ai.MODEL.get(a['model'], ('',))[0].split(',')[0], 'kq': kq} if a else None, 'ai_bat': bool(lay_khoa(ai.KHOA)) and _co_ai(x.db), 'nhap': nhap(x.db, h, tin, kq)}


def _co_ai(db):
    return ai.cai(db)['bat']


def nhap(db, h, tin, kq):
    """Đơn soạn sẵn: món theo AI, chưa có AI thì theo mã khách nhắc. Người nhận lấy từ tin gốc trong CRM, không đi qua AI."""
    trong_dot = [m for m in tin if m['ben'] == 'khach' and m['luc'] >= h['dot_tu']] if h['dot_tu'] else []
    chon = set(kq['tin_dia_chi']) if kq else set()
    giao = [m['chu'] for m in trong_dot if m['chu'] and (m['id'] in chon or ch.la_dia_chi(m['chu']))]
    if kq:
        mon = kq['mon']
    else:
        ds_ma, thay = ch.ma_ban(db), []
        for m in trong_dot:
            thay += [t for t in ch.tim_ma(m['chu'], ds_ma) if t not in thay]
        kho = {s['ma']: s for s in ai.hang.danh_muc(db)} if thay else {}
        mon = [{'ma': t, 'mo_ta': '', 'so_luong': 1, **{k: kho[t][k][0] if len(kho[t][k]) == 1 else '' for k in ('mau_sac', 'size')}} for t in thay[-3:] if t in kho]
    return {'sdt': h['sdt'], 'tin_giao': '\n'.join(giao[-2:]), 'mon': mon}


@route('POST', '/api/chat/nhan', quyen=QUYEN)
def nhan(x):
    h, u = _mot(x, x.body.get('id')), x.user['id']
    bo = x.body.get('bo') is True
    if bo and h['nhan'] not in (None, u) and not x.co('khach_giao'):
        raise Loi('Khách này người khác đang nhận')
    if not bo and h['nhan'] not in (None, u) and not x.co('khach_giao'):
        raise Loi('Đồng nghiệp vừa nhận khách này', 409)
    x.db.execute('UPDATE chat_hoi SET nhan=? WHERE id=?', (None if bo else u, h['id']))
    return {'ok': True}


@route('POST', '/api/chat/xong', quyen=QUYEN)
def xong(x):
    h, mo = _mot(x, x.body.get('id')), x.body.get('mo') is True
    x.db.execute('UPDATE chat_hoi SET xong_luc=?,xong_boi=? WHERE id=?', ('' if mo else max(bay_gio(), h['khach_luc']), None if mo else x.user['id'], h['id']))
    return {'ok': True}


@route('POST', '/api/chat/doc_ai', quyen=QUYEN)
def doc_ai(x):
    h = _mot(x, x.body.get('id'))
    if not _co_ai(x.db):
        raise Loi('AI đọc tin đang tắt. Quản lý bật ở phần Cài đặt')
    with ngoai_khoa():
        try:
            ai.doc_hoi_thoai(h['id'])
        except ai.LoiAI as e:
            raise Loi(e.msg)
    return {'ok': True}


@route('POST', '/api/chat/tai', quyen=QUYEN)
def tai_lai(x):
    """Lấy ngay tin mới của một hội thoại."""
    h = _mot(x, x.body.get('id'))
    with ngoai_khoa():
        try:
            ch.tai_tin(ch.Goi(h['page_id'], han=11), h['id'])
        except pc.LoiPancake as e:
            raise Loi(e.msg)
    return {'ok': True}


# ---------- Báo sale. Mọi lời báo đi qua đúng chỗ này, chuông thông báo chung sau này chỉ cần nối vào đây ----------
CAU = {'so': 'vừa để lại số, chưa có đơn', 'chot': 'muốn chốt đơn', 'nong': f'đang chờ trả lời hơn {ch.CHO_NONG} phút', 'cho': f'quan tâm, chờ hơn {ch.CHO_AM} phút', 'nguoi': 'im gần một ngày, nhắn lại trước khi hết hạn nhắn'}


@route('GET', '/api/chat/dem', quyen=QUYEN)
def dem(x):
    """Số khách cần làm và các lời báo mới từ mã tu trở đi. Màn hình hỏi mỗi 30 giây."""
    loc, (thay, a) = _loc(), ch.thay(x)
    n = one(x.db.execute(f"SELECT COUNT(*) can,COALESCE(SUM(h.muc='nong'),0) nong FROM {ch.TU} WHERE {thay} AND {loc['can']} AND h.khach_luc>=?", [*a, _lui(days=MO)]))
    r = x.db.execute('SELECT da_xem FROM chat_nguoi WHERE uid=?', (x.user['id'],)).fetchone()
    tu = r[0] if r else 0
    bao = rows(x.db.execute(f"""SELECT b.id,b.hoi_id,b.loai,b.luc,h.ten,h.muc FROM chat_bao b JOIN {ch.TU.replace('chat_hoi h', 'chat_hoi h ON h.id=b.hoi_id', 1)} WHERE b.id>? AND b.luc>=? AND {thay}
        AND {ch.CHUA_XONG} AND NOT {ch.DA_DON} AND (b.loai NOT IN('nong','cho') OR b.khoa=h.cho_tu) ORDER BY b.id DESC LIMIT 30""", [tu, _lui(hours=24), *a]))
    return {**n, 'bao': [{**b, 'cau': CAU[b['loai']]} for b in bao], 'cuoi': x.db.execute('SELECT COALESCE(MAX(id),0) FROM chat_bao').fetchone()[0]}


@route('POST', '/api/chat/da_xem', quyen=QUYEN)
def da_xem(x):
    n = min(doc_int(x.body.get('den'), 'Mốc xem', 0), x.db.execute('SELECT COALESCE(MAX(id),0) FROM chat_bao').fetchone()[0])
    x.db.execute('INSERT INTO chat_nguoi(uid,da_xem) VALUES(?,?) ON CONFLICT(uid) DO UPDATE SET da_xem=MAX(da_xem,excluded.da_xem)', (x.user['id'], n))
    return {'ok': True}


# ---------- Cài đặt ----------
def _doc_khoa(v, ten):
    k = str(v or '').strip()
    if not re.fullmatch(r'[\x21-\x7e]{16,2000}', k):
        raise Loi(f'Khóa chưa đúng. Chép lại nguyên khóa từ {ten}, không có dấu cách')
    return k


@route('GET', '/api/chat/cai', quyen=CAI)
def xem_cai(x):
    db, c, kc = x.db, cau_hinh(x.db, ch.MA), lay_khoa(ai.KHOA)
    page = rows(db.execute('SELECT p.*,(SELECT COUNT(*) FROM chat_hoi h WHERE h.page_id=p.id) so FROM chat_page p ORDER BY p.ten'))
    for p in page:
        p['khoa'] = lay_khoa(f"{ch.MA}:{p['id']}")[-4:]
    da = {p['id'] for p in page}
    goi_y = rows(db.execute("SELECT d.page_id id, MAX(d.page) ten, COUNT(*) so FROM don_pos d JOIN orders o ON o.id=d.order_id WHERE d.page_id<>'' AND o.created>=? GROUP BY d.page_id ORDER BY so DESC LIMIT 12", (_lui(days=30),)))
    return {'bat': bool(c.get('bat')), 'ngay': c.get('ngay', 2), 'page': page, 'goi_y': [g for g in goi_y if g['id'] not in da], 'nv': sorted(({'id': k, **v} for k, v in cau_hinh(db, ch.MA + '_nv').items()), key=lambda v: (bool(v.get('uid')), v['ten'])),
            'chay': dict(ch.TRANG_THAI), 'giu': ch.GIU, 'ai': {**ai.cai(db), 'khoa': kc[-4:] if kc else '', 'models': [[k, v[0]] for k, v in ai.MODEL.items()], 'nay': one(db.execute('SELECT lan,loi,usd FROM chat_ai_ngay WHERE ngay=?', (hom_nay(),))) or {'lan': 0, 'loi': 0, 'usd': 0},
            'thang': one(db.execute('SELECT COALESCE(SUM(lan),0) lan,COALESCE(SUM(usd),0) usd FROM chat_ai_ngay WHERE ngay>=?', (hom_nay()[:8] + '01',)))}}


def _ten_page(v, pid):
    return chuoi(v, 120) or f'Page {pid[-4:]}'


@route('POST', '/api/chat/cai/page', quyen=CAI)
def luu_page(x):
    """Dán khóa của một Page: gọi thử rồi mới lưu."""
    pid, khoa = chuoi(x.body.get('id'), 60), _doc_khoa(x.body.get('khoa'), 'Pancake')
    if not re.fullmatch(r'[\w.\-]{3,60}', pid):
        raise Loi('Mã Page chưa đúng')
    with ngoai_khoa():
        try:
            ch.Goi(pid, khoa, han=11).hoi_thoai()
        except pc.LoiPancake as e:
            raise Loi(e.msg)
    _them_page(x, pid, _ten_page(x.body.get('ten'), pid), khoa)
    return {'ok': True}


def _them_page(x, pid, ten, khoa):
    luu_khoa(f'{ch.MA}:{pid}', khoa)
    x.db.execute("INSERT INTO chat_page(id,ten) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET ten=excluded.ten,dung=0,loi=''", (pid, ten))
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', f'Lưu khóa Page {ten}')
    ch.danh_thuc()


@route('POST', '/api/chat/cai/tai_khoan', quyen=CAI)
def lay_page(x):
    """Dán khóa tài khoản một lần để lấy khóa của mọi Page. Khóa tài khoản không được lưu."""
    khoa = _doc_khoa(x.body.get('khoa'), 'Pancake')
    with ngoai_khoa():
        try:
            ds = ch.cac_page(khoa)
        except pc.LoiPancake as e:
            raise Loi(e.msg)
    co = [p for p in ds if p['khoa']]
    if not ds:
        raise Loi('Tài khoản này chưa quản lý Page nào')
    for p in co:
        _them_page(x, p['id'], _ten_page(p['ten'], p['id']), p['khoa'])
    return {'co': [p['ten'] for p in co], 'thieu': [p['ten'] for p in ds if not p['khoa']]}


@route('POST', '/api/chat/cai/page_doi', quyen=CAI)
def doi_page(x):
    p = one(x.db.execute('SELECT * FROM chat_page WHERE id=?', (chuoi(x.body.get('id'), 60),)))
    if not p:
        raise Loi('Không tìm thấy Page này', 404)
    if x.body.get('bo') is True:  # chỉ gỡ khóa và ngừng lấy; hội thoại đã lấy vẫn còn tới khi hết hạn giữ
        luu_khoa(f"{ch.MA}:{p['id']}", '')
        x.db.execute('DELETE FROM chat_page WHERE id=?', (p['id'],))
    else:
        x.db.execute("UPDATE chat_page SET bat=?,dung=0,loi='' WHERE id=?", (int(x.body.get('bat') is True), p['id']))
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', ('Gỡ Page ' if x.body.get('bo') is True else 'Đổi bật tắt Page ') + p['ten'])
    ch.danh_thuc()
    return {'ok': True}


@route('POST', '/api/chat/cai/bat', quyen=CAI)
def bat(x):
    b, c = x.body.get('bat') is True, cau_hinh(x.db, ch.MA)
    if b and not x.db.execute('SELECT 1 FROM chat_page WHERE bat=1').fetchone():
        raise Loi('Nối ít nhất một Page trước khi bật')
    ngay = doc_int(x.body.get('ngay') or c.get('ngay') or 2, 'Số ngày lấy lùi', 1, 14)
    ghi_cau_hinh(x.db, ch.MA, {**c, 'bat': b, 'ngay': ngay, **({'bat_luc': bay_gio()} if b and not c.get('bat') else {})})
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', 'Bật lấy hội thoại' if b else 'Tắt lấy hội thoại')
    x.db.commit()  # vòng kéo phải thấy cấu hình mới trước khi được đánh thức
    ch.danh_thuc()
    return {'ok': True}


@route('POST', '/api/chat/cai/nv', quyen=CAI)
def noi_nv(x):
    nv, k = cau_hinh(x.db, ch.MA + '_nv'), chuoi(x.body.get('id'), 60)
    if k not in nv:
        raise Loi('Không tìm thấy người này', 404)
    u = doc_int(x.body.get('uid') or 0, 'Nhân viên') or None
    if u and not x.db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (u,)).fetchone():
        raise Loi('Không tìm thấy nhân viên')
    nv[k] = {**nv[k], 'uid': u, 'tay': True}
    ghi_cau_hinh(x.db, ch.MA + '_nv', nv)
    ch.ap_nguoi(x.db, {k: nv[k]})
    return {'ok': True}


@route('POST', '/api/chat/cai/ai', quyen=CAI)
def cai_ai(x):
    b, c = x.body, ai.cai(x.db)
    if b.get('khoa'):
        luu_khoa(ai.KHOA, _doc_khoa(b['khoa'], 'Claude Console'))
        c['dung'] = ''
    if b.get('bo_khoa') is True:
        luu_khoa(ai.KHOA, '')
        b = {**b, 'bat': False}
    model = b.get('model') or c['model']
    if model not in ai.MODEL:
        raise Loi('Chọn loại AI trong danh sách')
    try:
        usd = float(b.get('tran_usd') if b.get('tran_usd') not in (None, '') else c['tran_usd'])
    except (TypeError, ValueError):
        raise Loi('Mức tiền trần chưa đúng')
    if not 0 < usd <= 200:
        raise Loi('Mức tiền trần từ trên 0 đến 200 USD mỗi ngày')
    bat_ = b.get('bat') is True if 'bat' in b else c['bat']
    if bat_ and not lay_khoa(ai.KHOA):
        raise Loi('Dán khóa Claude trước khi bật')
    if bat_ and not c['bat']:
        ghi_cau_hinh(x.db, ch.MA, {**cau_hinh(x.db, ch.MA), 'ai_luc': _lui(hours=2)})  # chỉ đọc hội thoại từ lúc bật, lùi vài giờ
        c['dung'] = ''
    ai.luu_cai(x.db, **{**c, 'bat': bat_, 'model': model, 'tran_usd': usd, 'tran_lan': doc_int(b.get('tran_lan') or c['tran_lan'], 'Số lượt đọc mỗi ngày', 1, 5000)})
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', f"{'Bật' if bat_ else 'Tắt'} AI đọc tin, {ai.MODEL[model][0]}, trần {usd:g} USD mỗi ngày")
    x.db.commit()
    ai.danh_thuc()
    return {'ok': True}


threading.Thread(target=ch.vong_lap, daemon=True).start()
threading.Thread(target=ai.vong_lap, daemon=True).start()
