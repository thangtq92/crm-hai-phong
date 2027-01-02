"""API màn Tin nhắn khách: danh sách và bộ lọc, một hội thoại, trả lời, thẻ, ghi chú, đơn soạn sẵn, lời báo, và phần cài đặt nối Pancake, Claude. Khóa không bao giờ được trả ra."""
import datetime as dt
import hashlib
import json
import re
import secrets
import threading
import time

from . import don_pos, page_so, quyen
from .chong_don import ChongDon, anh_an_toan
from .core import Loi, Tep, bay_gio, bo_dau, chuoi, doc_int, hom_nay, ngoai_khoa, nha_doc, nhat_ky, one, route, rows
from .nguon import ai_cham, ai_chat as ai, ai_soan, can_chu, can_mk, cau_hinh, chat_nhac, ghi_cau_hinh, lay_khoa, luu_khoa, nhip_api, pancake as pc, pk_chat as ch

QUYEN, CAI = 'tin-nhan', 'cd_du_lieu'
XEM_TON = ('cd_gia', 'don')  # như màn Kho hàng: có một trong hai quyền mới thấy số tồn, còn lại chỉ thấy còn hay hết
MO = 14  # ngày: các mục cần làm chỉ nhìn trong khoảng này


def _lui(**k):
    return (dt.datetime.now() - dt.timedelta(**k)).isoformat(timespec='seconds')


def _loc():
    """Điều kiện từng mục lọc."""
    mo, viec = f'{ch.CHUA_XONG} AND NOT {ch.DA_DON}', "h.muc IN('nong','am')"
    return {'can': f'{mo} AND {viec}', 'nong': f"{mo} AND h.muc='nong'", 'cho': f"{ch.CHUA_XONG} AND h.cho_tu<>'' AND h.loai='INBOX'", 'so': f"{mo} AND h.sdt<>''",
            'im': f"{mo} AND {viec} AND h.cho_tu='' AND h.khach_luc<='{_lui(hours=20)}'", 'don': ch.DA_DON, 'het': '1=1'}


def _loc_them(x):
    """Các bộ lọc cộng dồn, giống cột lọc bên trái của Pancake. Trả (điều kiện, tham số)."""
    g, dk, ts = x.q.get, [], []

    def them(c, *a):
        dk.append(c)
        ts.extend(a)
    if g('page'):
        them('h.page_id=?', chuoi(g('page'), 60))
    if g('toi') == '1':
        them('COALESCE(h.nhan,h.uid,c.owner_id)=?', x.user['id'])
    elif g('nguoi') == 'chua':
        them('COALESCE(h.nhan,h.uid,c.owner_id) IS NULL')
    elif g('nguoi') == 'ql':
        s, a = quyen.loc_quan_ly(x.db, 'COALESCE(h.nhan,h.uid,c.owner_id)')
        them(s, *a)
    elif g('nguoi'):
        them('COALESCE(h.nhan,h.uid,c.owner_id)=?', doc_int(g('nguoi'), 'Nhân viên'))
    if g('loai') in ('INBOX', 'COMMENT'):
        them('h.loai=?', g('loai'))
    if g('tin') == 'chua_doc':
        them('h.da_xem=0')
    elif g('tin') == 'chot':
        them("EXISTS(SELECT 1 FROM chat_ai a WHERE a.hoi_id=h.id AND a.den_luc>=h.dot_tu AND a.kq LIKE '%\"chot\": true%')")
    if g('so') in ('0', '1'):
        them("h.sdt<>''" if g('so') == '1' else "h.sdt=''")
    if g('cho'):
        them("h.cho_tu<>''" + (' AND h.da_xem=1' if g('cho') == 'doc' else ''))
    the = [chuoi(t, 40) for t in str(g('the') or '').split('\n') if t.strip()][:20]
    if the:
        them(f"EXISTS(SELECT 1 FROM json_each(h.the) t WHERE json_extract(t.value,'$[1]') IN({','.join('?' * len(the))}))", *the)
    qc = [t for t in str(g('qc') or '').split(',') if re.fullmatch(r'[\w-]{1,60}', t)][:50]
    if qc:
        them(f"h.ad_id IN({','.join('?' * len(qc))})", *qc)
    cot = 'h.goc_luc' if g('kieu') == 'tao' else 'h.cap_nhat'
    for k, dau, duoi in (('tu', '>=', ''), ('den', '<=', 'T23:59:59')):
        if g(k):
            if not re.fullmatch(r'\d{4}-\d\d-\d\d', g(k)):
                raise Loi('Ngày lọc chưa đúng')
            them(f'{cot}{dau}?', g(k) + duoi)
    return dk, ts


@route('GET', '/api/chat', quyen=QUYEN)
def danh_sach(x):
    ch.dang_xem()
    ban = f"{ch.ban()}.{x.db.execute('SELECT COALESCE(MAX(id),0) FROM orders').fetchone()[0]}"
    if x.q.get('ban') == ban:
        return {'ban': ban, 'cu': True}  # chưa có gì đổi: màn đang mở khỏi tải lại
    loc, (thay, a) = _loc(), ch.thay(x)
    k = x.q.get('loc') if x.q.get('loc') in loc else 'can'
    pg = 'h.page_id=? AND ' if x.q.get('page') else ''
    dem = one(x.db.execute(f"SELECT {','.join(f'COALESCE(SUM({v}),0) {n}' for n, v in loc.items() if n != 'het')},COALESCE(SUM(h.da_xem=0),0) chua_doc FROM {ch.TU} WHERE {pg}{thay} AND h.khach_luc>=?",
                           [*([chuoi(x.q['page'], 60)] if pg else []), *a, _lui(days=MO)]))
    dk, ts = _loc_them(x)
    dk, ts = [thay, loc[k], *dk], [*a, *ts]
    if k != 'het':
        dk.append('h.khach_luc>=?')
        ts.append(_lui(days=MO))
    q = chuoi(x.q.get('q'), 60)
    if q:
        ids = _tim(x.db, q, ' AND '.join(dk), ts)
        dk.append(f"h.id IN({','.join('?' * len(ids))})")
        ts += ids
    them, moi = ' AND '.join(dk), min(doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1), 100)
    tong = x.db.execute(f'SELECT COUNT(*) FROM {ch.TU} WHERE {them}', ts).fetchone()[0]
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))
    # Khách tiềm năng: ai đang chờ lên trước, nóng trước ấm, chờ lâu hơn lên trước. Còn lại theo tin mới nhất như Pancake
    xep = "h.cho_tu" if x.q.get('cho') == 'lau' else "(h.cho_tu<>'') DESC, (h.muc='nong') DESC, CASE WHEN h.cho_tu<>'' THEN h.cho_tu END, h.khach_luc DESC" if k in ('can', 'nong', 'cho') else 'h.cap_nhat DESC'
    ds = rows(x.db.execute(f"""SELECT h.id,h.page_id,h.loai,h.ten,h.sdt,h.trich,h.cap_nhat,h.khach_luc,h.cho_tu,h.muc,h.diem,h.dau,h.the,h.cuoi_shop,h.psid<>'' anh,COALESCE(h.nhan,h.uid,c.owner_id) nguoi,{ch.DA_DON} co_don,{ch.CHUA_XONG} mo,c.id khach,
        CASE WHEN h.da_xem=0 THEN MAX(1,(SELECT COUNT(*) FROM chat_tin m WHERE m.hoi_id=h.id AND m.ben='khach' AND m.luc>h.shop_luc)) ELSE 0 END chua_doc,
        json_extract(NULLIF(a.kq,''),'$.tom_tat') tom_tat,json_extract(NULLIF(a.kq,''),'$.chot') chot FROM {ch.TU} LEFT JOIN chat_ai a ON a.hoi_id=h.id AND a.den_luc>=h.dot_tu WHERE {them} ORDER BY {xep}, h.id LIMIT ? OFFSET ?""", [*ts, moi, (trang - 1) * moi]))
    for r in ds:
        r['dau'], r['the'] = [ch.DAU[t][0] for t in json.loads(r['dau']) if t in ch.DAU], json.loads(r['the'])
    c, page = cau_hinh(x.db, ch.MA), rows(x.db.execute('SELECT id,ten,the FROM chat_page ORDER BY ten'))
    the = {}
    for p in page:
        for _, ten, mau in json.loads(p.pop('the')):
            the.setdefault(ten, mau)
    return {'ban': ban, 'ds': ds, 'tong': tong, 'trang': trang, 'dem': dem, 'loc': k, 'page': page, 'the': list(the.items()), 'tt': _tinh_trang(x, c)}


@route('GET', '/api/chat/nguon', quyen=QUYEN)
def nguon_qc(x):
    """Quảng cáo đã kéo khách nhắn tin, nhiều nhất trước, kèm tên nếu CRM đã lấy từ Facebook."""
    thay, a = ch.thay(x)
    ds = rows(x.db.execute(f"SELECT h.ad_id id,COUNT(*) so,COALESCE(SUM({ch.DA_DON}),0) don FROM {ch.TU} WHERE h.ad_id<>'' AND {thay} GROUP BY h.ad_id ORDER BY so DESC LIMIT 300", a))
    ten = {}
    if x.db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name IN('fb_qc','fb_camp')").fetchone()[0] == 2:
        ten = {r[0]: (r[1], r[2] or '') for r in x.db.execute('SELECT q.id,q.ten,c.ten FROM fb_qc q LEFT JOIN fb_camp c ON c.id=q.camp_id WHERE q.id IN(SELECT ad_id FROM chat_hoi)')}
    return {'ds': [{**r, 'ten': ten.get(r['id'], ('', ''))[0], 'camp': ten.get(r['id'], ('', ''))[1]} for r in ds]}


def _tinh_trang(x, c):
    """ai_dung chỉ có khi AI đang bật mà tự dừng, và chỉ gửi cho người sửa được. AI tắt có chủ ý thì lý do cũ nằm ở Cài đặt (GET /api/chat/cai)."""
    db = x.db
    p = rows(db.execute('SELECT ten,loi,luc,bat,dung FROM chat_page'))
    a = ai.cai(db)
    bao = a['tu_dung'] and x.co(CAI)
    return {'bat': bool(c.get('bat')), 'co_page': bool(p), 'luc': max((r['luc'] for r in p), default=''), 'con': ch.TRANG_THAI['con'], 'loi': [f"{r['ten']}: {r['loi']}" for r in p if r['bat'] and r['loi']],
            'gui': c.get('gui') is not False, 'ai': a['bat'], 'ai_dung': a['dung'] if bao else '', 'ai_dung_luc': a['tu_dung'] if bao else '', 'thu': not ch.goc().startswith('https:')}


def _tim(db, q, dk, ts):
    """Hội thoại khớp tên, số, hoặc chữ trong tin nhắn của khách. Mới nhất trước, tối đa 500.
    dk, ts: quyền xem và bộ lọc đang chọn (dùng với ch.TU). Lọc trước rồi mới cắt, để hội thoại của người khác không chiếm chỗ."""
    t, so = bo_dau(q), re.sub(r'\D', '', q)
    kq = [r['id'] for r in db.execute(f'SELECT h.id,h.ten,h.sdt,h.trich FROM {ch.TU} WHERE {dk} ORDER BY h.khach_luc DESC', ts) if t in bo_dau(r['ten']) or t in bo_dau(r['trich']) or len(so) >= 3 and so in r['sdt']]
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
    tin = rows(x.db.execute('SELECT id,luc,ben,ten,chu,dinh,tam FROM chat_tin WHERE hoi_id=? ORDER BY luc DESC,id DESC LIMIT 200', (h['id'],)))[::-1]
    for m in tin:
        m['dinh'] = [[*k, int(k[0] in ('Ảnh', 'Nhãn dán') and bool(k[1]) and ch.duoc_lay(k[1]))] for k in json.loads(m['dinh'])]
    a = one(x.db.execute('SELECT luc,den_luc,model,kq,loi FROM chat_ai WHERE hoi_id=?', (h['id'],)))
    kq = json.loads(a['kq']) if a and a['kq'] and a['den_luc'] >= h['dot_tu'] else None
    don, hoan = [], None
    COT = "o.id,o.created,o.status,o.total,o.receiver,o.phone,o.address,o.note,o.user_id,o.ma_vd,o.hang,p.ma ma_pos"
    if h['khach_id'] and x.co('don', 'don_tao', 'khach'):
        don = rows(x.db.execute(f"SELECT {COT} FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id WHERE o.customer_id=? AND NOT {ch.CHUA_LEN} ORDER BY o.created DESC LIMIT 10", (h['khach_id'],)))
        hoan = don_pos.ty_le(x.db, [h['khach_id']]).get(h['khach_id'])
    if h['don_id'] and all(d['id'] != h['don_id'] for d in don):
        don = rows(x.db.execute(f'SELECT {COT} FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id WHERE o.id=?', (h['don_id'],))) + don
    rieng = x.co('xem_het') or h['owner_id'] in (None, x.user['id'])
    for r in don:
        r['mon'] = rows(x.db.execute('SELECT ma,mau_sac,size,so_luong FROM don_dong WHERE order_id=? ORDER BY id', (r['id'],)))
        if not rieng and r['id'] != h['don_id']:  # khách của người khác: thấy là đã có đơn, không thấy nơi ở và số nhận
            r.update(phone='', address='', receiver='', note='')
    p = one(x.db.execute('SELECT ten,the,mau FROM chat_page WHERE id=?', (h['page_id'],)))
    khong_goi = bool(x.db.execute('SELECT 1 FROM chan_so WHERE phone=? UNION ALL SELECT 1 FROM customers WHERE dnc=1 AND (id=? OR phone=?) LIMIT 1', (h['sdt'], h['khach_id'], h['sdt'])).fetchone())
    nh = nhap(x.db, h, tin, kq)
    return {'id': h['id'], 'khong_goi': khong_goi, 'page': p['ten'] if p else '', 'loai': h['loai'], 'ten': h['ten'], 'sdt': h['sdt'], 'muc': h['muc'], 'diem': h['diem'], 'dau': [ch.DAU[t][0] for t in json.loads(h['dau']) if t in ch.DAU], 'the': json.loads(h['the']), 'the_page': json.loads(p['the']) if p else [], 'tin_mau': _tin_mau(p['mau']) if p else [],
            'ghi_chu': json.loads(h['ghi_chu']), 'co_ghi_chu': bool(h['kh_id']), 'gui': bool(p) and cau_hinh(x.db, ch.MA).get('gui') is not False, 'anh': bool(h['psid']), 'don_dem': hoan, 'da_xem': h['da_xem'],
            'qc': h['ad_id'], 'cho_tu': h['cho_tu'], 'khach_luc': h['khach_luc'], 'nguoi': h['nhan'] or h['uid'] or h['owner_id'], 'nhan': h['nhan'], 'mo': bool(h['mo']), 'co_don': bool(h['co_don']), 'don_id': h['don_id'],
            'khach': {'id': h['khach_id'], 'ten': h['khach_ten'], 'tt': h['khach_tt'], 'mo': rieng} if h['khach_id'] else None, 'don': don, 'tin': tin, 'lien_ket': f"https://pancake.vn/{h['page_id']}?c_id={h['id']}",
            'ai': {'luc': a['luc'], 'cu': a['den_luc'] < h['khach_luc'], 'loi': a['loi'], 'model': ai.MODEL.get(a['model'], ('',))[0].split(',')[0], 'kq': kq} if a else None, 'ai_bat': bool(lay_khoa(ai.KHOA)) and _co_ai(x.db), 'nhap': nh,
            'soan': chat_nhac.kem(x.db, h, tin, kq, nh['mon'], x.co(*XEM_TON))}


def _ma_anh(u):
    return hashlib.sha1(u.encode()).hexdigest()[:12]


def _tin_mau(chu):
    """Câu trả lời nhanh cho màn: ảnh chỉ gửi mã ngắn, màn hỏi lại máy chủ để lấy ảnh. Bản lưu cũ chỉ có số ảnh, lượt đọc sau thay vào."""
    return [[r[0], r[1], [_ma_anh(u) for u in r[2]] if isinstance(r[2], list) else [], r[3] if len(r) > 3 else 0] for r in json.loads(chu)]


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
    ch.doi()
    return {'ok': True}


@route('POST', '/api/chat/xong', quyen=QUYEN)
def xong(x):
    h, mo = _mot(x, x.body.get('id')), x.body.get('mo') is True
    x.db.execute('UPDATE chat_hoi SET xong_luc=?,xong_boi=? WHERE id=?', ('' if mo else max(bay_gio(), h['khach_luc']), None if mo else x.user['id'], h['id']))
    ch.doi()
    return {'ok': True}


@route('POST', '/api/chat/doc_ai', quyen=QUYEN)
def doc_ai(x):
    h = _mot(x, x.body.get('id'))
    if not _co_ai(x.db):
        raise Loi('AI đọc tin đang tắt. Quản lý bật ở phần Cài đặt')
    _chan.qua(x.user['id'], 'ai', MUC['ai'])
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
    if ch.tat_lay(x.db, h['page_id']):
        raise Loi('Quản lý đang tắt lấy tin của Page này. Mở Pancake để xem tin mới')
    _chan.qua(x.user['id'], 'tai', MUC['tai'])
    goi = _page(h, han=11)
    with ngoai_khoa():
        try:
            ch.tai_tin(goi, h['id'])
        except pc.LoiPancake as e:
            raise Loi(e.msg)
    return {'ok': True}


# ---------- Lệnh ghi sang Pancake, chỉ khi nhân viên bấm ----------
_chan = ChongDon(Loi)
MUC = {  # trả lời khách dồn dập thì Facebook dễ khóa Page
    'tin': [(10, 12, 'Bạn gửi nhanh quá, chờ vài giây rồi gửi tiếp'), (60, 40, 'Bạn gửi hơn 40 tin trong một phút, Facebook dễ khóa Page. Chờ một phút rồi gửi tiếp'), (3600, 600, 'Bạn gửi quá nhiều tin trong một giờ, Facebook dễ khóa Page. Nghỉ một lát rồi gửi tiếp')],
    'ai': [(60, 10, 'Bạn nhờ AI đọc nhanh quá, chờ một phút rồi bấm lại'), (3600, 120, 'Bạn đã nhờ AI đọc nhiều trong một giờ. Nghỉ một lát rồi bấm lại')],
    'tai': [(60, 40, 'Bạn lấy tin mới nhanh quá, chờ một phút rồi bấm lại'), (3600, 600, 'Bạn đã lấy tin mới nhiều lần trong một giờ. Nghỉ một lát rồi bấm lại')],
    'anh': [(60, 40, 'Bạn đưa lên quá nhiều ảnh trong một phút. Chờ một phút rồi gửi tiếp'), (3600, 400, 'Bạn đưa lên quá nhiều ảnh trong một giờ. Nghỉ một lát rồi gửi tiếp')],
}


def _duoc_gui(x, hid):
    h = _mot(x, hid)
    if not ch.cho_gui(cau_hinh(x.db, ch.MA)):
        raise Loi('Quản lý đang tắt trả lời từ CRM. Mở Pancake để làm việc này')
    return h


def _page(h, **k):
    """Lệnh của Page chứa hội thoại này. Page đã gỡ khóa mà hội thoại cũ còn mở thì báo câu dễ hiểu."""
    try:
        return ch.Goi(h['page_id'], **k)
    except pc.LoiPancake:
        raise Loi('Page này chưa có khóa nên CRM chưa làm được. Nhờ Chủ hệ thống nối lại Page ở Cài đặt Tin nhắn') from None


def _goi_pc(viec):
    with ngoai_khoa():
        try:
            return viec()
        except pc.LoiPancake as e:
            raise Loi(e.msg)


def _nguoi_pc(x):
    """Mã bên Pancake của người đang bấm, để tin ghi đúng tên người gửi."""
    return next((k for k, v in cau_hinh(x.db, ch.MA + '_nv').items() if v.get('uid') == x.user['id']), '')


def _gui_tin(x, h, than, chu, dinh):
    """Gửi một tin rồi ghi bản tạm vào CRM. Bản thật thay vào ở lượt đọc sau."""
    goi, ai_gui = _page(h), _nguoi_pc(x)
    kq = _goi_pc(lambda: goi.post(f"/conversations/{ch.quote(h['id'], safe='')}/messages", {**than, **({'sender_id': ai_gui} if ai_gui else {})}))
    x.db.execute('INSERT OR IGNORE INTO chat_tin(id,hoi_id,luc,ben,ten,chu,dinh,tam) VALUES(?,?,?,?,?,?,?,1)', (chuoi(kq.get('id'), 200) or 'crm-' + secrets.token_hex(12), h['id'], bay_gio(), 'shop', x.user['name'], chu, json.dumps(dinh, ensure_ascii=False)))
    x.db.execute("UPDATE chat_hoi SET trich=?,cuoi_shop=1,da_xem=1,cap_nhat=MAX(cap_nhat,?),can_tai=1 WHERE id=?", (chu[:300] or 'Ảnh', bay_gio(), h['id']))
    if x.co('nhan_khach') and not x.co('xem_het'):
        # Khách chưa ai phụ trách thì sale trả lời đầu tiên là người nhận. Xét theo dữ liệu lúc này, không theo h: trong lúc chờ Pancake có thể đã có người nhận
        x.db.execute("""UPDATE chat_hoi SET nhan=? WHERE id=? AND COALESCE(nhan,uid,0)=0
            AND NOT EXISTS(SELECT 1 FROM customers c WHERE chat_hoi.sdt<>'' AND c.phone=chat_hoi.sdt AND COALESCE(c.owner_id,0)<>0)""", (x.user['id'], h['id']))
    ch.tinh_lai(x.db, h['id'])
    ai_soan.da_gui(x.db, h['id'])
    ch.doi()
    return {'ok': True}


@route('POST', '/api/chat/gui', quyen=QUYEN)
def gui(x):
    """Một tin chữ, hoặc một cụm ảnh đã đưa lên bằng len_anh. Pancake không nhận chữ và ảnh trong cùng một lệnh."""
    h, chu, anh = _duoc_gui(x, x.body.get('id')), str(x.body.get('chu') or '').strip(), x.body.get('anh')
    if anh:
        if h['loai'] != 'INBOX':
            raise Loi('Bình luận chỉ gửi được chữ')
        if chu or not isinstance(anh, list) or len(anh) > 10 or not all(isinstance(a, str) and 0 < len(a) <= 300 for a in anh):
            raise Loi('Mỗi lần gửi tối đa 10 ảnh, không kèm chữ')
        _chan.qua(x.user['id'], 'tin', MUC['tin'])
        return _gui_tin(x, h, {'action': 'reply_inbox', 'content_ids': anh}, '', [['Ảnh', '', '']] * len(anh))
    if not chu:
        raise Loi('Nhập nội dung trước khi gửi')
    if len(chu) > 2000:
        raise Loi('Tin dài quá 2.000 chữ, chia ra gửi từng phần')
    than = {'action': 'reply_inbox', 'message': chu}
    if h['loai'] != 'INBOX':
        r = x.db.execute("SELECT id FROM chat_tin WHERE hoi_id=? AND ben='khach' ORDER BY luc DESC,id DESC LIMIT 1", (h['id'],)).fetchone()
        if not r:
            raise Loi('Chưa có bình luận nào của khách để trả lời')
        than = {'action': 'reply_comment', 'message_id': r[0], 'message': chu}
    _chan.qua(x.user['id'], 'tin', MUC['tin'], noi_dung=f"{h['id']} {chu}")
    return _gui_tin(x, h, than, chu, [])


@route('POST', '/api/chat/len_anh', quyen=QUYEN, raw=True)
def len_anh(x):
    """Đưa một ảnh lên Pancake, chưa gửi cho khách. Trả mã để gửi bằng /api/chat/gui."""
    h, kieu = _duoc_gui(x, x.q.get('id')), ch.kho_anh.loai(x.raw)
    if h['loai'] != 'INBOX':
        raise Loi('Bình luận chỉ gửi được chữ')
    if not kieu or len(x.raw) > 500_000:
        raise Loi('Ảnh chưa đúng loại hoặc quá nặng')
    if not anh_an_toan(x.raw):
        raise Loi('Ảnh hỏng hoặc kích thước quá lớn')
    _chan.qua(x.user['id'], 'anh', MUC['anh'])
    goi = _page(h)
    return {'ma': _goi_pc(lambda: goi.len_anh(x.raw, kieu))}


@route('POST', '/api/chat/the', quyen=QUYEN)
def gan_the(x):
    h, t, them = _duoc_gui(x, x.body.get('id')), str(x.body.get('the') or ''), x.body.get('them') is True
    p = one(x.db.execute('SELECT the FROM chat_page WHERE id=?', (h['page_id'],)))
    muc = next((m for m in [*json.loads(p['the'] if p else '[]'), *json.loads(h['the'])] if str(m[0]) == t), None)
    if not muc:
        raise Loi('Không tìm thấy thẻ này bên Pancake', 404)
    goi = _page(h)
    _goi_pc(lambda: goi.post(f"/conversations/{ch.quote(h['id'], safe='')}/tags", {'action': 'add' if them else 'remove', 'tag_id': t}))
    nay = [m for m in json.loads(x.db.execute('SELECT the FROM chat_hoi WHERE id=?', (h['id'],)).fetchone()[0]) if str(m[0]) != t]
    x.db.execute('UPDATE chat_hoi SET the=? WHERE id=?', (json.dumps([*nay, muc] if them else nay, ensure_ascii=False), h['id']))
    ch.doi()
    return {'ok': True}


@route('POST', '/api/chat/ghi_chu', quyen=QUYEN)
def ghi_chu(x):
    h, chu = _duoc_gui(x, x.body.get('id')), chuoi(x.body.get('chu'), 1000)
    if not chu:
        raise Loi('Nhập ghi chú trước khi lưu')
    if not h['kh_id']:
        raise Loi('Pancake chưa có hồ sơ khách này, chưa ghi chú được')
    goi = _page(h)
    # Ghi bằng khóa Page nên Pancake không biết ai viết: thêm tên người viết vào cuối
    _goi_pc(lambda: goi.post(f"/page_customers/{ch.quote(h['kh_id'], safe='')}/notes", {'message': f"{chu} ({x.user['name']})"}))
    cu = json.loads(x.db.execute('SELECT ghi_chu FROM chat_hoi WHERE id=?', (h['id'],)).fetchone()[0])
    x.db.execute('UPDATE chat_hoi SET ghi_chu=? WHERE id=?', (json.dumps([['', f"{chu} ({x.user['name']})", '', bay_gio()], *cu], ensure_ascii=False), h['id']))
    ch.doi()
    return {'ok': True}


@route('POST', '/api/chat/doc', quyen=QUYEN)
def danh_dau_doc(x):
    """Nhân viên mở hội thoại: đánh dấu đã xem cả bên Pancake. chua=True: để lại chưa đọc."""
    h, chua = _duoc_gui(x, x.body.get('id')), x.body.get('chua') is True
    if bool(h['da_xem']) != chua:
        return {'ok': True}
    goi = _page(h, han=11)
    _goi_pc(lambda: goi.post(f"/conversations/{ch.quote(h['id'], safe='')}/{'unread' if chua else 'read'}", {}))
    x.db.execute('UPDATE chat_hoi SET da_xem=? WHERE id=?', (int(not chua), h['id']))
    ch.doi()
    return {'ok': True}


@route('POST', '/api/chat/anh', quyen=QUYEN)
def anh(x):
    """Ảnh đại diện khách (hoi), ảnh trong một tin (tin, i) hoặc ảnh của câu trả lời nhanh (hoi, mau). Chỉ đọc nên không xếp hàng chờ người đang lưu; chờ mạng thì nhả lượt đọc."""
    if x.body.get('tin'):
        t = one(x.db.execute('SELECT hoi_id,dinh FROM chat_tin WHERE id=?', (chuoi(x.body['tin'], 200),)))
        i, ds = doc_int(x.body.get('i') or 0, 'Ảnh', 0), json.loads(t['dinh']) if t else []
        if not t or i >= len(ds):
            raise Loi('Không tìm thấy ảnh', 404)
        _mot(x, t['hoi_id'])
        u = ds[i][1]
    elif x.body.get('mau'):
        p = one(x.db.execute('SELECT mau FROM chat_page WHERE id=?', (_mot(x, x.body.get('hoi'))['page_id'],)))
        u = next((u for r in json.loads(p['mau'] if p else '[]') if isinstance(r[2], list) for u in r[2] if _ma_anh(u) == x.body['mau']), '')
    else:
        h = _mot(x, x.body.get('hoi'))
        u = ch.anh_khach(h['page_id'], h['psid']) if h['psid'] else ''
    with nha_doc(x.db):
        kq = ch.lay_anh(u) if u else None
    if not kq:
        raise Loi('Chưa lấy được ảnh này', 404)
    t = Tep('anh', *kq)
    t.xem = True
    return t


# ---------- Báo sale. Mọi lời báo đi qua đúng chỗ này, chuông thông báo chung sau này chỉ cần nối vào đây ----------
CAU = {'so': 'vừa để lại số, chưa có đơn', 'chot': 'muốn chốt đơn', 'nong': f'đang chờ trả lời hơn {ch.CHO_NONG} phút', 'cho': f'quan tâm, chờ hơn {ch.CHO_AM} phút', 'nguoi': 'im gần một ngày, nhắn lại trước khi hết hạn nhắn'}


@route('GET', '/api/chat/dem', quyen=QUYEN)
def dem(x):
    """Số khách cần làm và các lời báo mới từ mã tu trở đi. Màn hình nhận cùng nhịp chung (/api/nhip), gọi riêng khi vừa xử lý xong một khách."""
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
    db, c, kc = x.db, cau_hinh(x.db, ch.MA), ai.khoa()
    page = rows(db.execute('SELECT p.*,(SELECT COUNT(*) FROM chat_hoi h WHERE h.page_id=p.id) so FROM chat_page p ORDER BY p.ten'))
    for p in page:
        p['khoa'] = lay_khoa(f"{ch.MA}:{p['id']}")[-4:]
    da = {p['id'] for p in page}
    goi_y = rows(db.execute("SELECT d.page_id id, MAX(d.page) ten, COUNT(*) so FROM don_pos d JOIN orders o ON o.id=d.order_id WHERE d.page_id<>'' AND o.created>=? GROUP BY d.page_id ORDER BY so DESC LIMIT 12", (_lui(days=30),)))
    return {'bat': bool(c.get('bat')), 'gui': c.get('gui') is not False, 'ngay': c.get('ngay', 2), 'page': page, 'goi_y': [g for g in goi_y if g['id'] not in da], 'nv': sorted(({'id': k, **v} for k, v in cau_hinh(db, ch.MA + '_nv').items()), key=lambda v: (bool(v.get('uid')), v['ten'])),
            'chay': dict(ch.TRANG_THAI), 'giu': ch.GIU, 'ai': {**ai.cai(db), 'cach': ai.cach(db), 'cach_rieng': bool(ai.cai(db)['cach']), 'khoa': kc[-4:] if kc else '', 'models': [[k, v[0]] for k, v in ai.MODEL.items()], 'nay': one(db.execute('SELECT lan,loi,usd FROM chat_ai_ngay WHERE ngay=?', (hom_nay(),))) or {'lan': 0, 'loi': 0, 'usd': 0},
            'thang': one(db.execute('SELECT COALESCE(SUM(lan),0) lan,COALESCE(SUM(usd),0) usd FROM chat_ai_ngay WHERE ngay>=?', (hom_nay()[:8] + '01',)))}}


@route('GET', '/api/chat/so_soan', quyen=CAI)
def so_soan(x):
    """Câu AI soạn được dùng tới đâu, khách hỏi lại bao nhiêu, tiền AI mỗi đơn. ngay: 7, 14 hoặc 30."""
    return ai_soan.so_do(x.db, _so_ngay(x))


@route('GET', '/api/chat/so_cham', quyen=CAI)
def so_cham(x):
    """AI đọc đúng tới đâu so với đơn thật lên sau đó. ngay: 7, 14 hoặc 30. Chỉ có số đếm, không có khách nào."""
    d = ai_cham.so_cham(x.db, _so_ngay(x))
    for m in d['mon']['model']:
        m['ten'] = (ai.MODEL.get(m['ma']) or (m['ma'],))[0]
    return d


def _so_ngay(x):
    ngay = doc_int(x.q.get('ngay') or 30, 'Số ngày')
    if ngay not in (7, 14, 30):
        raise Loi('Chọn 7, 14 hoặc 30 ngày')
    return ngay


def _ten_page(v, pid):
    return chuoi(v, 120) or f'Page {pid[-4:]}'


@route('POST', '/api/chat/cai/page', quyen=CAI)
def luu_page(x):
    """Dán khóa của một Page: gọi thử rồi mới lưu."""
    can_mk(x)
    pid, khoa = chuoi(x.body.get('id'), 60), _doc_khoa(x.body.get('khoa'), 'Pancake')
    if not re.fullmatch(r'[\w.\-]{3,60}', pid):
        raise Loi('Mã Page chưa đúng')
    with ngoai_khoa(), nhip_api.thu_khoa_moi():
        try:
            ch.Goi(pid, khoa, han=11).hoi_thoai()
        except pc.LoiPancake as e:
            raise Loi(e.msg)
    _them_page(x, pid, _ten_page(x.body.get('ten'), pid), khoa)
    return {'ok': True}


def _them_page(x, pid, ten, khoa):
    luu_khoa(f'{ch.MA}:{pid}', khoa)
    nhip_api.khoa_moi(ch.nhip_page(pid), da_thu=False)  # thử bằng lệnh đọc, chưa biết gửi được không
    x.db.execute("INSERT INTO chat_page(id,ten) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET ten=excluded.ten,dung=0,loi=''", (pid, ten))
    page_so.cap(x.db)
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', f'Lưu khóa Page {ten}')
    ch.danh_thuc()


@route('POST', '/api/chat/cai/tai_khoan', quyen=CAI)
def lay_page(x):
    """Dán khóa tài khoản: lần đầu trả danh sách Page để chọn, lần sau kèm `chon` thì nối các Page đó, Page chưa có khóa thì tạo. Khóa tài khoản không được lưu."""
    can_chu(x)
    khoa, chon = _doc_khoa(x.body.get('khoa'), 'Pancake'), x.body.get('chon')
    if chon is not None and not (isinstance(chon, list) and 0 < len(chon) <= 200 and all(isinstance(i, str) for i in chon)):
        raise Loi('Chọn ít nhất một Page')
    if chon is not None:  # lần đầu chỉ xem danh sách, chưa lưu gì nên chưa hỏi mật khẩu
        can_mk(x)
    het, hong, lo = time.monotonic() + 45, [], {}
    with ngoai_khoa(), nhip_api.thu_khoa_moi():  # khóa tài khoản, không phải khóa Page nào đang dùng
        try:
            ds = ch.cac_page(khoa)
        except pc.LoiPancake as e:
            raise Loi(e.msg)
        if chon is not None:
            ds = [p for p in ds if p['id'] in set(chon)]
            for p in ds:
                if p['khoa']:
                    continue
                if time.monotonic() > het:
                    lo[p['id']] = 'chưa kịp làm, bấm nối lại'
                    continue
                try:
                    p['khoa'] = ch.tao_khoa(khoa, p['id'], 15)
                    if not p['khoa']:
                        hong.append(p)
                except pc.LoiPancake as e:
                    lo[p['id']] = 'mạng chập chờn, thử lại sau' if e.tam else 'Pancake không cho tạo khóa, tài khoản này cần là quản trị viên của Page'
            if hong:  # đã tạo nhưng lời đáp không kèm khóa: hỏi lại danh sách
                try:
                    co = {p['id']: p['khoa'] for p in ch.cac_page(khoa)}
                except pc.LoiPancake:
                    co = {}
                for p in hong:
                    p['khoa'] = co.get(p['id'], '')
    if not ds:
        raise Loi('Tài khoản này chưa quản lý Page nào')
    if chon is None:
        so = {r['page_id']: r['so'] for r in x.db.execute("SELECT d.page_id, COUNT(*) so FROM don_pos d JOIN orders o ON o.id=d.order_id WHERE d.page_id<>'' AND o.created>=? GROUP BY d.page_id", (_lui(days=30),))}
        da = {r['id'] for r in x.db.execute('SELECT id FROM chat_page')}
        return {'page': sorted(({'id': p['id'], 'ten': _ten_page(p['ten'], p['id']), 'co': bool(p['khoa']), 'da': p['id'] in da, 'so': so.get(p['id'], 0)} for p in ds), key=lambda p: (-p['so'], p['ten']))}
    for p in ds:
        if p['khoa']:
            _them_page(x, p['id'], _ten_page(p['ten'], p['id']), p['khoa'])
    return {'co': [p['ten'] for p in ds if p['khoa']], 'hong': [{'ten': _ten_page(p['ten'], p['id']), 'vi': lo.get(p['id'], 'Pancake chưa trả khóa, thử lại sau')} for p in ds if not p['khoa']]}


@route('POST', '/api/chat/cai/page_doi', quyen=CAI)
def doi_page(x):
    if x.body.get('bo') is True:
        can_mk(x)
    else:
        quyen.can_tien(x)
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
    quyen.can_tien(x)
    b, c = x.body.get('bat') is True, cau_hinh(x.db, ch.MA)
    if b and not x.db.execute('SELECT 1 FROM chat_page WHERE bat=1').fetchone():
        raise Loi('Nối ít nhất một Page trước khi bật')
    ngay = doc_int(x.body.get('ngay') or c.get('ngay') or 2, 'Số ngày lấy lùi', 1, 14)
    ghi_cau_hinh(x.db, ch.MA, {**c, 'bat': b, 'ngay': ngay, **({'bat_luc': bay_gio()} if b and not c.get('bat') else {})})
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', 'Bật lấy hội thoại' if b else 'Tắt lấy hội thoại')
    x.db.commit()  # vòng kéo phải thấy cấu hình mới trước khi được đánh thức
    ch.danh_thuc()
    return {'ok': True}


@route('POST', '/api/chat/cai/gui', quyen=CAI)
def cho_gui(x):
    quyen.can_tien(x)
    b = x.body.get('bat') is True
    ghi_cau_hinh(x.db, ch.MA, {**cau_hinh(x.db, ch.MA), 'gui': b})
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', 'Cho trả lời khách từ CRM' if b else 'Tắt trả lời khách từ CRM')
    ch.doi()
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
    ai_ghep = x.db.execute('SELECT name FROM users WHERE id=?', (u,)).fetchone() if u else None
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', f"Ghép người Pancake {nv[k]['ten']} với nhân viên {ai_ghep[0]}" if ai_ghep else f"Bỏ ghép người Pancake {nv[k]['ten']}")
    return {'ok': True}


@route('POST', '/api/chat/cai/ai', quyen=CAI)
def cai_ai(x):
    b, c = x.body, ai.cai(x.db)
    model = b.get('model') or c['model']
    if model not in ai.MODEL:
        raise Loi('Chọn loại AI trong danh sách')
    moi = str(b.get('khoa') or '').strip()
    if moi or b.get('bo_khoa') is True:
        can_mk(x)
    if moi.startswith('sk-ant-admin'):
        raise Loi('Đây là khóa quản trị (Admin). Vào platform.claude.com, mục API keys, tạo khóa thường')
    if moi and not ai.DANG_KHOA.fullmatch(moi):
        raise Loi('Đây không phải khóa Claude. Khóa đúng bắt đầu bằng sk-ant-, lấy ở platform.claude.com, mục API keys')
    try:
        usd = float(b.get('tran_usd') if b.get('tran_usd') not in (None, '') else c['tran_usd'])
    except (TypeError, ValueError):
        raise Loi('Mức tiền trần chưa đúng')
    if not 0 < usd <= 200:
        raise Loi('Mức tiền trần từ trên 0 đến 200 USD mỗi ngày')
    bat_, lan = b.get('bat') is True if 'bat' in b else c['bat'], doc_int(b.get('tran_lan') or c['tran_lan'], 'Số lượt đọc mỗi ngày', 1, 5000)
    if (model, usd, lan) != (c['model'], float(c['tran_usd']), c['tran_lan']) or bat_ and not c['bat']:  # tắt AI, sửa cách tư vấn thì không cần: dừng tiêu tiền lúc nào cũng được
        quyen.can_tien(x)
    if 'cach' in b:
        cach = str(b['cach'] or '').replace('\r', '').strip()
        if len(cach) > 6000:
            raise Loi('Cách tư vấn dài quá 6.000 ký tự')
        c['cach'] = '' if cach == ai.cach_mau() else cach
    if moi:
        with ngoai_khoa():
            try:
                with nhip_api.thu_khoa_moi():
                    ai.thu_khoa(moi, model)
            except ai.LoiAI as e:
                raise Loi(e.msg.replace(' rồi bật lại', ''))
        luu_khoa(ai.KHOA, moi)
        nhip_api.khoa_moi(ai.KHOA)
        c['dung'] = ''
    if b.get('bo_khoa') is True:
        luu_khoa(ai.KHOA, '')
        bat_ = False
    if bat_ and not ai.khoa():
        raise Loi('Dán khóa Claude trước khi bật')
    if bat_ and not c['bat']:
        ghi_cau_hinh(x.db, ch.MA, {**cau_hinh(x.db, ch.MA), 'ai_luc': _lui(hours=2)})  # chỉ đọc hội thoại từ lúc bật, lùi vài giờ
        c['dung'] = ''
    ai.luu_cai(x.db, **{**c, 'tu_dung': '', 'bat': bat_, 'model': model, 'tran_usd': usd, 'tran_lan': lan})
    nhat_ky(x.db, x.user['id'], 'Tin nhắn khách', f"{'Bật' if bat_ else 'Tắt'} AI đọc tin, {ai.MODEL[model][0]}, trần {usd:g} USD mỗi ngày")
    x.db.commit()
    ai.danh_thuc()
    return {'ok': True}


threading.Thread(target=ch.vong_lap, daemon=True).start()
threading.Thread(target=ai.vong_lap, daemon=True).start()
