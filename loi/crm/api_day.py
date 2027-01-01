"""API màn Đồng bộ POS: hai chiều lấy về, đẩy đi. Hàng đợi và cách gửi nằm ở nguon/pk_day.py.

Đọc đơn ở POS Cake luôn ngoài khóa, xong mới kiểm lại và ghi."""
from contextlib import closing

from . import core, don_chan, quyen, rules
from .api_don_loat import _ids
from .core import Loi, bay_gio, chuoi, doc_int, hom_nay, ngoai_khoa, nhat_ky, one, route, rows
from .nguon import cau_hinh, chan_sua, danh_thuc_sau, ghi_cau_hinh, lay_khoa, pancake as pc, pk_day, pk_dua, pk_xn, thuoc_pos, xep_day

GOC = '/api/dong-bo'
QUYEN = 'cd_du_lieu'
VIEC = 'Đồng bộ POS Cake'
DOC_TOI_DA = 20  # đơn mỗi lượt phải đọc thẳng ở POS Cake
CHO_MAN = 11     # giây: màn hình chờ tối đa 15 giây
TT = ('cho', 'dang', 'loi', 'xong')


def _can_phep():
    if not pk_day.cho_phep():
        raise Loi('Dự án này chưa dùng chiều đẩy đơn sang POS Cake')


def _can_bat(db):
    _can_phep()
    if not pk_day.bat(db):
        raise Loi('Chiều đẩy sang POS Cake đang tắt. Quản lý bật ở màn Đồng bộ POS')


def _doc_ids(x, ids=None):
    ids = _ids(x.body.get('ids') if ids is None else ids)
    if len(ids) > DOC_TOI_DA:
        raise Loi(f'Mỗi lượt tối đa {DOC_TOI_DA} đơn')
    return ids


def _don(x, oid, chua_sang=False):
    """Đơn thuộc POS Cake mà người này được đụng tới. chua_sang: nhận cả đơn chỉ có trong CRM."""
    o = one(x.db.execute('SELECT * FROM orders WHERE id=?', (oid,)))
    if not o:
        raise Loi('Không tìm thấy đơn hàng', 404)
    rules.lay_khach(x.db, o['customer_id'], x.user)
    if not chua_sang and not thuoc_pos(x.db, o):
        raise Loi('Đơn này chỉ có trong CRM, không nối với POS Cake')
    return o


def _tung_don(x, ids, fn, chua_sang=False):
    """Mỗi đơn một điểm lưu: đơn hỏng thì chỉ bỏ đơn đó. fn(o) -> chữ ghi nhật ký."""
    db, xong, bo = x.db, [], []
    if not db.in_transaction:  # để RELEASE bên dưới không tự ghi hẳn khi cả lượt chưa xong
        db.execute('BEGIN')
    for oid in ids:
        o = None
        db.execute('SAVEPOINT mot_don')
        try:
            o = _don(x, oid, chua_sang)
            nhat_ky(db, x.user['id'], VIEC, f'Đơn #{oid}: {fn(o)}', o['customer_id'])
            xong.append(oid)
        except Loi as e:
            db.execute('ROLLBACK TO mot_don')
            bo.append(dict(id=oid, ten=o['receiver'] if o else '', vi=e.msg))
        db.execute('RELEASE mot_don')
    return {'xong': xong, 'bo_qua': bo}


def _doc_pos(x, ids):
    """{id: đơn ở POS Cake, hoặc Loi}. Chỉ đọc các đơn người này được xem và đã sang POS Cake; đơn khác không có trong kết quả."""
    can = []
    for oid in ids:
        try:
            if _don(x, oid)['nguon'] == pc.NGUON or _viec(x.db, oid).get('giong'):  # giong: chưa nối, đang có đơn rất giống ở POS Cake chờ người xem
                can.append(oid)
        except Loi:
            pass  # lượt ghi, lượt so sẽ báo đúng lý do
    khoa = lay_khoa(pc.NGUON)
    if not khoa or not cau_hinh(x.db, pc.NGUON).get('bat'):
        raise Loi('Chưa nối POS Cake. Bật ở màn Kết nối')
    kq = {}
    if can:
        goi = pc.Goi(khoa, CHO_MAN)
        # Kết nối đọc riêng: lúc nhả khóa, người khác có thể đang ghi dở trên kết nối chung
        with ngoai_khoa(), closing(core._noi(core.DB_PATH, bo_dem=2)) as db:
            for oid in can:
                try:
                    kq[oid] = pk_day.doc_pos(goi, db, oid)
                except pc.LoiPancake as e:
                    if e.khoa:
                        raise Loi(e.msg)
                    kq[oid] = Loi(e.msg)
                except Loi as e:
                    kq[oid] = e
                except (ValueError, KeyError, TypeError, AttributeError) as e:
                    kq[oid] = Loi(str(e) if isinstance(e, pc.KhongNhan) else pc.LOI_LA)
    return kq


def _ban_pos(doc, oid):
    n = doc.get(oid)
    if n is None:
        raise Loi('Đơn chưa sang POS Cake, chưa có gì để so')
    if isinstance(n, Loi):
        raise n
    return n


def _che(x, o, n):
    """Đơn chỉ giống về tiền và món có thể là của khách người khác: không hiện người nhận cho ai không được xem cả đội."""
    so = {o['phone'], x.db.execute('SELECT phone FROM customers WHERE id=?', (o['customer_id'],)).fetchone()[0]}
    if o['nguon'] == pc.NGUON or x.co('xem_het') or so & ({n['sdt'], n['nhan_sdt']} - {''}):
        return n
    an = 'Ẩn, đơn này khác số điện thoại'
    return {**n, 'nhan_ten': an, 'nhan_sdt': '', 'sdt': '', 'sdt_goc': an, 'dia_chi': an, 'dc_goc': '', 'ghi_chu': an}


def _chan_day(db, o, n):
    """Báo Loi nếu không đè được bản CRM lên đơn này ở POS Cake."""
    chan_sua(db, o, 'sua')
    if o['nguon'] != pc.NGUON:
        raise Loi(f"CRM chưa rõ đơn {n['so']} ở POS Cake có phải đơn này không. Đúng thì lấy bản POS Cake về, không phải thì bấm Là đơn khác, gửi tiếp")
    if n['tt'] != pc.CHO:
        raise Loi(f"POS Cake đã chuyển đơn sang \"{n['tt']}\", không ghi đè được nữa. Lấy bản POS Cake về")


# ---------- Tình hình chung ----------
@route('GET', GOC, quyen=QUYEN)
def xem(x):
    db, ch, day = x.db, cau_hinh(x.db, pc.NGUON), cau_hinh(x.db, pk_day.MA_CH)
    lan = one(db.execute("SELECT xong,so_moi,so_sua,loi FROM nguon_chay WHERE nguon=? AND xong<>'' ORDER BY id DESC LIMIT 1", (pc.NGUON,))) or {}
    dem = {r[0]: r[1] for r in db.execute('SELECT tt, COUNT(*) FROM pos_day GROUP BY tt')}
    luc, nay = db.execute('SELECT COALESCE(MAX(xong),\'\'), COALESCE(SUM(xong>=?),0) FROM pos_day', (hom_nay(),)).fetchone()
    return {'cho_phep': pk_day.cho_phep(), 'noi': bool(ch.get('bat')), 'bat': pk_day.bat(db), 'kho': day.get('kho', ''), 'ds_kho': rows(db.execute('SELECT id,ten FROM pos_kho ORDER BY ten,id')),
            'dung': day.get('dung', ''), 'doi': day.get('doi') is True, 'xn': day.get('xn') is True, 'xn_cho': pk_xn.so_cho(db), 'thu': not pc.goc().startswith('https:'),
            'keo': {**{k: pc.TRANG_THAI[k] for k in ('dang', 'da_doc', 'tong')}, 'luc': lan.get('xong', ''), 'loi': ch.get('dung') or lan.get('loi', ''), 'moi': lan.get('so_moi', 0), 'sua': lan.get('so_sua', 0)},
            'day': {**{k: dem.get(k, 0) for k in ('cho', 'dang', 'loi')}, 'xong_nay': nay, 'luc': luc},
            'phan': [{'ten': p.TEN, **{k: (ch.get('phan') or {}).get(p.MA, {}).get(k, '') for k in ('luc', 'loi')}} for p in pc.PHAN]}


def _da_bo(n):
    return f', bỏ {n} việc đang chờ báo Đã xác nhận' if n else ''


def _da_bat(db, cu, toi):
    ai = one(db.execute('SELECT name FROM users WHERE id=?', (cu.get('nguoi'),))) if cu.get('nguoi') != toi else None
    return {'ok': True, 'da_bat': True, 'kho': cu.get('kho', ''), 'kho_ten': cu.get('kho_ten') or cu.get('kho', ''), 'nguoi': ai['name'] if ai else '', 'dung': cu.get('dung', '')}


@route('POST', GOC + '/bat', quyen=QUYEN)
def bat(x):
    """{bat, kho, moi?, kho_cu?} -> {ok, kho, kho_ten}. moi: lệnh bật lần đầu, chiều đẩy đã bật rồi thì giữ kho đang dùng và trả thêm da_bat, nguoi. kho_cu: kho người bấm đang thấy, đã đổi thì 409."""
    _can_phep()
    db, cu = x.db, cau_hinh(x.db, pk_day.MA_CH)
    if x.body.get('bat') is not True or not cu.get('bat'):  # đang bật mà gửi bật: chỉ đổi kho hoặc chạy tiếp sau lỗi
        quyen.can_tien(x)
    if x.body.get('bat') is True:
        if not cau_hinh(db, pc.NGUON).get('bat'):
            raise Loi('Bật kết nối POS Cake trước, ở màn Kết nối')
        kho = one(db.execute('SELECT id,ten FROM pos_kho WHERE id=?', (chuoi(x.body.get('kho'), 80),)))
        if not kho:
            raise Loi('Chọn kho xuất hàng ở POS Cake')
        if cu.get('bat') and x.body.get('moi') is True:  # hai người cùng mở hộp: người bật trước quyết kho
            return _da_bat(db, cu, x.user['id'])
        if cu.get('bat') and 'kho_cu' in x.body and chuoi(x.body['kho_cu'], 80) != cu.get('kho', ''):
            raise Loi(f"Kho vừa được người khác đổi sang {cu.get('kho_ten') or cu.get('kho')}. Tải lại rồi chọn lại", 409)
        dat = {'ok': True, 'kho': kho['id'], 'kho_ten': kho['ten'] or kho['id']}
        if cu.get('bat') and cu.get('kho') == kho['id'] and not cu.get('dung'):
            return dat
        ghi_cau_hinh(db, pk_day.MA_CH, dict(bat=True, kho=kho['id'], kho_ten=kho['ten'], luc_bat=cu['luc_bat'] if cu.get('bat') else bay_gio(), nguoi=x.user['id'], dung='', doi=cu.get('doi') is True, xn=cu.get('xn') is True, xn_tu=bay_gio() if cu.get('xn') is True and not cu.get('bat') else cu.get('xn_tu', '')))
        nhat_ky(db, x.user['id'], VIEC, f"Bật đẩy đơn sang POS Cake, kho {kho['ten'] or kho['id']}")
        danh_thuc_sau()
        return dat
    elif x.body.get('bat') is False:
        if cu.get('bat'):
            bo = pk_xn.ngat(db)
            ghi_cau_hinh(db, pk_day.MA_CH, {**cu, 'bat': False, 'dung': ''})
            nhat_ky(db, x.user['id'], VIEC, 'Tắt đẩy đơn sang POS Cake' + _da_bo(bo))
    else:
        raise Loi('Chọn bật hoặc tắt')
    return {'ok': True}


@route('POST', GOC + '/doi', quyen=QUYEN)
def doi_hang(x):
    """Bật hoặc tắt việc lên đơn đổi hàng ở CRM rồi đẩy sang POS Cake."""
    _can_phep()
    quyen.can_tien(x)
    if not isinstance(x.body.get('bat'), bool):
        raise Loi('Chọn bật hoặc tắt')
    ghi_cau_hinh(x.db, pk_day.MA_CH, {**cau_hinh(x.db, pk_day.MA_CH), 'doi': x.body['bat']})
    nhat_ky(x.db, x.user['id'], VIEC, ('Bật' if x.body['bat'] else 'Tắt') + ' đẩy đơn đổi hàng sang POS Cake')
    return {'ok': True}


@route('POST', GOC + '/xac_nhan', quyen=QUYEN)
def xac_nhan(x):
    """Bật hoặc tắt việc kết quả gọi Đã xác nhận ở CRM và bước Đã xác nhận ở POS Cake đi cùng nhau."""
    _can_phep()
    quyen.can_tien(x)
    moi = x.body.get('bat')
    if not isinstance(moi, bool):
        raise Loi('Chọn bật hoặc tắt')
    if moi:
        _can_bat(x.db)
    bo = pk_xn.dat(x.db, moi)
    nhat_ky(x.db, x.user['id'], VIEC, ('Bật' if moi else 'Tắt') + ' đồng bộ Đã xác nhận với POS Cake' + _da_bo(bo))
    return {'ok': True, 'bo': bo}


@route('POST', GOC + '/lay_ngay', quyen=QUYEN)
def lay_ngay(x):
    if not cau_hinh(x.db, pc.NGUON).get('bat') or not lay_khoa(pc.NGUON):
        raise Loi('Chưa nối POS Cake. Bật ở màn Kết nối')
    pc.danh_thuc(ep=True)
    return {'ok': True}


@route('GET', GOC + '/ds', quyen=QUYEN)
def ds(x):
    """Các đơn trong hàng đợi đẩy đi. tt: cho | dang | loi | xong, rỗng là tất cả. giong: mã đơn rất giống ở POS Cake, chờ người xem."""
    tt = x.q.get('tt') or ''
    if tt and tt not in TT:
        raise Loi('Tình trạng chưa đúng')
    bang, a = 'FROM pos_day p JOIN orders o ON o.id=p.order_id JOIN customers c ON c.id=o.customer_id', []
    if not x.co('xem_het'):
        bang, a = bang + ' WHERE c.owner_id=?', [x.user['id']]
    dem = {**dict.fromkeys(TT, 0), **{r[0]: r[1] for r in x.db.execute(f'SELECT p.tt, COUNT(*) {bang} GROUP BY p.tt', a)}}
    tong = dem[tt] if tt else sum(dem.values())
    moi = min(doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1), 100)
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))
    if tt:
        bang, a = bang + (' AND' if a else ' WHERE') + ' p.tt=?', [*a, tt]
    return {'ds': rows(x.db.execute(f"""SELECT o.id, o.receiver ten, o.phone sdt, o.hang, o.total, p.viec, p.tt, p.loi, p.luc, p.lan, o.ma_ngoai ma_pos, substr(p.giong, instr(p.giong,'|')+1) giong {bang}
        ORDER BY p.luc DESC, o.id DESC LIMIT ? OFFSET ?""", [*a, moi, (trang - 1) * moi])), 'tong': tong, 'trang': trang, 'dem': dem}


# ---------- So và chọn bên thắng ----------
@route('POST', GOC + '/so', quyen='don_tao')
def so(x):
    """So từng ô CRM với POS Cake, đọc thẳng ở POS Cake. chan: vì sao không đè lên POS Cake được, rỗng là được."""
    _can_phep()
    ids, kq = _doc_ids(x), []
    doc = _doc_pos(x, ids)
    for oid in ids:
        r = dict(id=oid, ma_pos='', ten='', dau='', chan='', giong=False, o=[])
        try:
            o = _don(x, oid)
            r['giong'] = bool(_viec(x.db, oid).get('giong'))
            r.update(ma_pos=o['ma_ngoai'], ten=o['receiver'])
            n = _ban_pos(doc, oid)
            r['ma_pos'] = n['so']
            n = _che(x, o, n)
            r['o'] = pk_day.so_sanh(x.db, o, n)
            r['dau'] = pk_day.dau(r['o'])
            _can_bat(x.db)
            _chan_day(x.db, o, n)
        except Loi as e:
            r['chan'] = e.msg
        kq.append(r)
    return {'ds': kq}


@route('POST', GOC + '/day', quyen='don_tao')
def day(x):
    """CRM đè POS Cake. dau = {id: dấu của bản POS Cake người dùng vừa xem}: bản đó đã đổi thì không đè."""
    _can_bat(x.db)
    ids, dau = _doc_ids(x), x.body.get('dau') if isinstance(x.body.get('dau'), dict) else {}
    doc = _doc_pos(x, ids)

    def lam(o):
        _can_bat(x.db)  # có thể vừa tắt trong lúc đọc mạng
        n = _ban_pos(doc, o['id'])
        _chan_day(x.db, o, n)
        khac = pk_day.so_sanh(x.db, o, n)
        if dau.get(str(o['id'])) != pk_day.dau(khac):
            raise Loi('Đơn ở POS Cake đã đổi sau khi bạn xem. Mở lại bảng so rồi chọn')
        ten = [k['ten'] for k in khac if k['khac'] and k['day_duoc']]
        if not ten:
            raise Loi('Không có ô nào cần đẩy')
        xep_day(x.db, o, x.user['id'], 'sua')
        pk_day.giu_crm(x.db, o['id'], any(k['k'] in ('ship', 'total') and k['khac'] and k['day_duoc'] for k in khac))
        return 'ghi bản CRM đè lên POS Cake (' + ', '.join(ten) + ')'
    return _tung_don(x, ids, lam)


@route('POST', GOC + '/lay', quyen=QUYEN)
def lay(x):
    """POS Cake đè CRM, bỏ việc đẩy đang chờ của đơn đó."""
    _can_phep()
    ids = _doc_ids(x)
    doc = _doc_pos(x, ids)

    def lam(o):
        n = _ban_pos(doc, o['id'])
        if _viec(x.db, o['id']).get('tt') == 'dang':
            raise Loi('Đơn đang được gửi sang POS Cake. Chờ ít giây rồi lấy lại')
        ten = [k['ten'] for k in pk_day.so_sanh(x.db, o, n) if k['khac']]
        pk_day.lay_ve(x.db, o['id'], n)
        return 'lấy bản POS Cake đè lên CRM' + (f" ({', '.join(ten)})" if ten else '')
    return _tung_don(x, ids, lam)


# ---------- Hàng đợi ----------
@route('GET', GOC + '/tt', quyen='don')
def tt(x):
    """Tình trạng đẩy của vài đơn đang hiện trên màn, để bảng tự đổi khi đơn đã sang."""
    ids = _doc_ids(x, [i for i in (x.q.get('ids') or '').split(',') if i])
    return {'ds': pk_dua.tinh_trang(x.db, ids, None if x.co('xem_het') else x.user['id'])}


def _viec(db, oid):
    return one(db.execute('SELECT * FROM pos_day WHERE order_id=?', (oid,))) or {}


@route('POST', GOC + '/dua_len', quyen='don_tao')
def dua_len(x):
    """Đẩy đơn đang chỉ có trong CRM sang POS Cake. Vòng đẩy tra ở POS Cake trước nên không sinh đơn trùng."""
    _can_bat(x.db)

    def lam(o):
        pk_dua.dua(x.db, o, x.user['id'])
        return 'đẩy sang POS Cake'
    kq = _tung_don(x, _doc_ids(x), lam, True)
    danh_thuc_sau()
    return kq


@route('POST', GOC + '/gui_lai', quyen='don_tao')
def gui_lai(x):
    _can_bat(x.db)
    ch = cau_hinh(x.db, pk_day.MA_CH)
    if ch.get('dung'):
        if not x.co(QUYEN):
            raise Loi(ch['dung'])
        ghi_cau_hinh(x.db, pk_day.MA_CH, {**ch, 'dung': ''})

    def lam(o):
        v = _viec(x.db, o['id'])
        if v.get('tt') not in ('loi', 'cho'):
            raise Loi('Đơn đang được gửi' if v.get('tt') == 'dang' else 'Đơn không có việc nào cần gửi lại')
        if v['viec'] == 'tao' and not v['nghi'] and o['nguon'] != pc.NGUON:
            don_chan.kiem(x.db, o['id'])
        # Giữ nguyên nghi: lần trước chưa rõ POS Cake nhận chưa thì vòng đẩy phải tra trước khi gửi
        x.db.execute("UPDATE pos_day SET tt='cho', hen=0, lan=0, loi='', luc=? WHERE order_id=?", (bay_gio(), o['id']))
        return 'gửi lại sang POS Cake'
    kq = _tung_don(x, _ids(x.body.get('ids')), lam)
    danh_thuc_sau()
    return kq


@route('POST', GOC + '/khong_phai', quyen='don_tao')
def khong_phai(x):
    """Người dùng xác nhận đơn giống ở POS Cake là đơn khác: CRM được gửi đơn này sang."""
    _can_bat(x.db)

    def lam(o):
        giong = _viec(x.db, o['id']).get('giong', '').partition('|')[2]
        pk_day.khong_phai(x.db, o['id'], x.user['id'])
        return f'xác nhận khác với đơn {giong} ở POS Cake, gửi sang'
    kq = _tung_don(x, _ids(x.body.get('ids')), lam)
    danh_thuc_sau()
    return kq


@route('POST', GOC + '/bo', quyen=QUYEN)
def bo(x):
    """Bỏ việc đẩy đang chờ. Đơn chưa từng sang thì thành đơn chỉ có trong CRM."""
    _can_phep()

    def lam(o):
        v = _viec(x.db, o['id'])
        if v.get('tt') not in ('loi', 'cho'):
            raise Loi('Đơn đang được gửi, chờ ít giây' if v.get('tt') == 'dang' else 'Đơn không có việc nào đang chờ')
        if v['nghi']:
            raise Loi('Chưa rõ POS Cake đã nhận lần gửi trước chưa. Bấm Gửi lại để CRM tra trước')
        if o['nguon'] != pc.NGUON:
            x.db.execute('DELETE FROM pos_day WHERE order_id=?', (o['id'],))
            return 'không đẩy sang POS Cake nữa, đơn chỉ còn trong CRM'
        if v['viec'] == 'huy':  # bỏ thì CRM ghi hủy mà POS Cake vẫn gửi hàng
            raise Loi('Đơn đã hủy ở CRM nhưng còn ở POS Cake. Hủy đơn ở POS Cake rồi bấm Gửi lại, hoặc So hai bên rồi lấy bản POS Cake về')
        x.db.execute("UPDATE pos_day SET tt='xong', loi='', luc=?, tien=0 WHERE order_id=?", (bay_gio(), o['id']))
        x.db.execute("UPDATE nguon_don SET cap_nhat='' WHERE nguon=? AND order_id=?", (pc.NGUON, o['id']))  # lượt đọc sau ghi lại đủ theo POS Cake
        return 'bỏ việc đẩy đang chờ, POS Cake giữ nguyên'
    return _tung_don(x, _ids(x.body.get('ids')), lam)
