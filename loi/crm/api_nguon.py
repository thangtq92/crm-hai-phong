"""API màn Kết nối: khóa, chọn cửa hàng, xem trước, bật tắt, khớp sản phẩm và nhân viên, đơn cần xử lý. Khóa không bao giờ được trả ra."""
import json
import re
import threading
import time
from collections import Counter

from . import api_cho_hang, api_day, api_di_don, api_lai, api_nhap_hang, api_pos_ban, api_pos_doi_chieu, api_pos_hoan, api_pos_kho, api_pos_xnt, api_san_pham, bc_de_xuat, bc_hang_tinh, bc_khach_vang, bc_tuy_chinh, core, don_pos, du_an, khoa_ket_noi, quyen  # noqa: F401  nạp để đăng ký đường API
from .core import Loi, chuan_sdt, chuoi, doc_int, ngoai_khoa, nhat_ky, one, route, rows
from .nguon import can_mk, cau_hinh, danh_thuc_sau, ghi_cau_hinh, lay_khoa, luu_khoa, nhip_api, pancake as pc, pk_anh, pk_ban, pk_day, pk_dc, pk_di, pk_gop, pk_hoan, pk_kho, pk_xn

pc.PHAN[:] = [pk_kho, pk_hoan, pk_ban, pk_anh, *([pk_di] if pk_day.cho_phep() else []), pk_dc]

GOC = '/api/nguon/pancake'
QUYEN = 'cd_du_lieu'
CHO_MAN = 11  # giây: màn hình chờ tối đa 15 giây


def _khoa():
    k = lay_khoa(pc.NGUON)
    if not k:
        raise Loi('Chưa có khóa API. Dán khóa rồi bấm Lưu khóa')
    return k


def _hoi(fn):
    """Gọi Pancake ngoài khóa ghi, đổi lỗi thành lời báo."""
    goi = pc.Goi(_khoa(), CHO_MAN)
    with ngoai_khoa():
        try:
            return fn(goi)
        except pc.LoiPancake as e:
            raise Loi(e.msg)


def _chon_cua_hang(goi, ma):
    s = next((s for s in goi.cua_hang() if s['id'] == ma), None)
    if not s:
        raise pc.LoiPancake('Khóa này không xem được cửa hàng đã chọn')
    if s['tien_te'] not in pc.TIEN_TE:
        raise pc.LoiPancake(f"Cửa hàng tính tiền bằng {s['tien_te']}, CRM chỉ nhận tiền Việt")
    return s


def _so_mau(db):
    return db.execute('SELECT COUNT(*) FROM customers WHERE mau=1').fetchone()[0]


def _ngay(x):
    return doc_int(x.body.get('ngay'), 'Số ngày lấy lùi', 0, 365)


@route('GET', GOC, quyen=QUYEN)
def xem(x):
    db, ch, khoa = x.db, cau_hinh(x.db, pc.NGUON), lay_khoa(pc.NGUON)
    dem = lambda s: db.execute(s, (pc.NGUON,)).fetchone()[0]
    return {'khoa': khoa[-4:] if khoa else '', 'thu': not pc.goc().startswith('https:'), 'bat': bool(ch.get('bat')), 'shop': ch.get('shop', ''), 'ten_shop': ch.get('ten_shop', ''), 'moc_bat': ch.get('moc_bat', ''),
            'shop_khai': str(du_an.D['ket_noi'].get('pancake', {}).get('shop', '')), 'chia': ch.get('chia', 'page'), 'dm': ch.get('dm_kq') or {}, 'doi': cau_hinh(db, pc.NGUON + '_doi'),
            'ngay': ch.get('ngay', 30), 'so_mau': _so_mau(db), 'dung': ch.get('dung', ''), 'chay': dict(pc.TRANG_THAI), 'nhip': pc.NHIP // 60, 'phan': [{'ten': p.TEN, **{k: (ch.get('phan') or {}).get(p.MA, {}).get(k, '') for k in ('luc', 'loi')}} for p in pc.PHAN],
            'lan': rows(db.execute('SELECT id,bat_dau,xong,so_moi,so_sua,so_loi,loi FROM nguon_chay WHERE nguon=? ORDER BY id DESC LIMIT 100', (pc.NGUON,))),
            'nv': sorted(({'id': k, **v} for k, v in pc.ds_nv(db).items()), key=lambda v: (bool(v['uid']), v['ten'])),
            'so_don': dem('SELECT COUNT(*) FROM nguon_don WHERE nguon=? AND order_id IS NOT NULL'),
            'so_can': dem(f"SELECT COUNT(*) FROM nguon_don WHERE nguon=? AND loi NOT IN('','{pc.BO_QUA}')"),
            'so_trung': db.execute('SELECT COUNT(*) ' + pk_gop.CON_NGHI).fetchone()[0],
            'sp': dict(zip(('co', 'khop', 'anh'), db.execute("SELECT COUNT(*), COALESCE(SUM(EXISTS(SELECT 1 FROM san_pham s WHERE s.ma=p.ma)),0), COALESCE(SUM(url<>'[]'),0) FROM pos_sp p WHERE dang_ban=1").fetchone())),
            'chua_nhap': api_pos_kho.chua_nhap(db), 'ngoai_pos': db.execute(f"SELECT COUNT(*) FROM san_pham WHERE {api_san_pham.LOC_SP['ngoai_pos']}").fetchone()[0],
            'so_sp': dem("SELECT COUNT(*) FROM sp_ngoai WHERE nguon=? AND ma=''")}


def kiem_dang(k):
    if not re.fullmatch(r'[\x21-\x7e]{16,1000}', k):
        raise Loi('Khóa chưa đúng. Chép lại nguyên khóa từ POS Cake, không có dấu cách')


def luu(db, k):
    luu_khoa(pc.NGUON, k)
    ch = cau_hinh(db, pc.NGUON)
    if ch:
        ghi_cau_hinh(db, pc.NGUON, {**ch, 'dung': ''})
    day = cau_hinh(db, pk_day.MA_CH)
    if day.get('dung'):  # khóa mới có thể đã đủ quyền ghi: cho hàng đợi thử lại
        ghi_cau_hinh(db, pk_day.MA_CH, {**day, 'dung': ''})
        danh_thuc_sau()


def bo(db):
    luu_khoa(pc.NGUON, '')
    _dung(db)


def _hoi_khoa(k, shop):
    """Khóa đổi từ Trung tâm phải xem được đúng cửa hàng đang nối: khóa của cửa hàng khác lưu vào là đơn ngừng về."""
    try:
        ds = pc.Goi(k, CHO_MAN).cua_hang()
    except pc.LoiPancake as e:
        raise Loi(e.msg) from None
    if not ds:
        raise Loi('Khóa này không xem được cửa hàng nào')
    if shop and shop not in {s['id'] for s in ds}:
        raise Loi('Khóa này không xem được cửa hàng đang nối. Tạo khóa ở đúng cửa hàng đó')
    return f'Xem được {len(ds)} cửa hàng', None


khoa_ket_noi.KHAI['pancake'] = khoa_ket_noi.Muc(don_pos.co, pc.NGUON, kiem_dang, (lambda db: cau_hinh(db, pc.NGUON).get('shop', ''), _hoi_khoa), lambda db, k, _: (luu(db, k), pc.danh_thuc()), bo)


@route('POST', GOC + '/khoa', quyen=QUYEN)
def dat_khoa(x):
    """{khoa, mat_khau}: hỏi thử POS Cake trước, khóa hỏng hoặc của cửa hàng khác thì khóa đang chạy còn nguyên."""
    can_mk(x)
    k = x.body.get('khoa')
    k = k.strip() if isinstance(k, str) else ''
    kiem_dang(k)
    shop = cau_hinh(x.db, pc.NGUON).get('shop', '')
    with ngoai_khoa(), nhip_api.thu_khoa_moi():
        _hoi_khoa(k, shop)
    luu(x.db, k)
    nhip_api.khoa_moi(pc.NGUON)
    pc.danh_thuc()  # lấy ngay một lượt để màn khóa không còn hiện lỗi của khóa cũ
    nhat_ky(x.db, x.user['id'], 'Kết nối POS Cake', 'Lưu khóa API')
    return {'ok': True}


def _dung(db):
    ch = cau_hinh(db, pc.NGUON)
    if ch.get('bat'):
        pk_xn.ngat(db)
        ghi_cau_hinh(db, pc.NGUON, {**ch, 'bat': False, 'dung': ''})


def _tat(x, viec):
    _dung(x.db)
    nhat_ky(x.db, x.user['id'], 'Kết nối POS Cake', viec)
    return {'ok': True}


@route('POST', GOC + '/xoa_khoa', quyen=QUYEN)
def xoa_khoa(x):
    can_mk(x)
    luu_khoa(pc.NGUON, '')
    return _tat(x, 'Xóa khóa API, tắt kết nối')


@route('POST', GOC + '/tat', quyen=QUYEN)
def tat(x):
    quyen.can_tien(x)
    return _tat(x, 'Tắt kết nối')


@route('POST', GOC + '/kiem', quyen=QUYEN)
def kiem(x):
    return {'ds': _hoi(lambda g: g.cua_hang())}


@route('POST', GOC + '/xem', quyen=QUYEN)
def xem_truoc(x):
    """Đọc thử tối đa 300 đơn mới nhất, không ghi gì."""
    shop, ngay = chuoi(x.body.get('shop'), 30), _ngay(x)

    def doc(goi):
        s, tho = _chon_cua_hang(goi, shop), []
        for trang in range(1, 4):
            ds, tong, so_trang = goi.trang_don(shop, int(time.time()) - ngay * 86400, trang, moi_truoc=True)
            tho += ds
            if trang >= so_trang or not ds:
                break
        return s, tho, tong
    s, tho, tong = _hoi(doc)
    don, hong = [], 0
    for o in tho:
        try:
            don.append(pc.doc_don(o, s['tien_te']))
        except (ValueError, KeyError, TypeError, AttributeError):
            hong += 1
    sp, nv = {}, pc.ds_nv(x.db)
    for d in (d for n in don for d in n['dong']):
        g = sp.setdefault(d['ma_ngoai'], {'ten': d['ten'], 'so': 0, 'ma': None})
        g['so'] += d['so_luong']
        if g['ma'] is None:
            g['ma'] = pc.tim_sp(x.db, d)
    chua = sorted((g for g in sp.values() if not g['ma']), key=lambda g: -g['so'])
    tt, lech = Counter(n['tt'] for n in don), [n['so'] for n in don if n['lech'] and n['tt'] not in (pc.HUY, pc.HOAN)]
    chia = {k: Counter(pc.cua_hang_cua(n, {'chia': k, 'page': s['page']}) or 'Không ghi' for n in don).most_common(8) for k in pc.CHIA}
    da = set()  # đơn đã có trong CRM mà các đơn này sẽ gắn vào
    for n in sorted(don, key=lambda n: n['tao']) if pk_gop.bat() else ():
        san = n['sdt'] and pk_gop.tim(x.db, n, n['sdt'], da)[0]
        da |= {san['id']} if san else set()
    return {'trung': len(da), 'lech': len(lech), 'lech_ma': lech[:8], 'chia': chia, 'tong': max(tong, len(tho)), 'doc': len(tho), 'hong': hong, 'tt': [[k, tt[k]] for k in core.DON_TT if tt[k]], 'so_sp': len(sp), 'sp_chua': [[g['ten'], g['so']] for g in chua[:20]], 'so_sp_chua': len(chua),
            'che': sum(not n['sdt'] and n['tt'] != pc.HUY for n in don), 'nv_chua': sorted({n['nv_ten'] or 'Không tên' for n in don if n['nv'] and not nv.get(n['nv'], {}).get('uid')}),
            'mau': [{'ma': n['so'], **{k: n[k] for k in ('tao', 'tong', 'tt')}} for n in don[:5]]}


@route('POST', GOC + '/bat', quyen=QUYEN)
def bat(x):
    quyen.can_tien(x)
    shop, ngay, chia = chuoi(x.body.get('shop'), 30), _ngay(x), x.body.get('chia') or 'page'
    if chia not in pc.CHIA:
        raise Loi('Chọn cách tách cửa hàng')
    if _so_mau(x.db):  # khách mẫu trộn với khách thật thì số sai, đơn lên cho khách mẫu còn chạy sang POS Cake thật
        raise Loi('Đang có khách mẫu trong CRM. Vào Cài đặt, tab Dữ liệu, bấm Xóa dữ liệu mẫu rồi bật lại')
    s = _hoi(lambda g: _chon_cua_hang(g, shop))
    cu, day = cau_hinh(x.db, pc.NGUON), cau_hinh(x.db, pk_day.MA_CH)
    ghi_cau_hinh(x.db, pc.NGUON, pc.cau_hinh_bat(cu, s, ngay, chia))
    if day.get('xn') and not cu.get('bat'):  # đơn đã xác nhận ở POS Cake trong lúc tắt thì đứng yên
        day = {**day, 'xn_tu': core.bay_gio()}
        ghi_cau_hinh(x.db, pk_day.MA_CH, day)
    if day.get('bat') and cu.get('shop') != s['id']:  # kho đã chọn là của cửa hàng cũ
        pk_xn.ngat(x.db)
        ghi_cau_hinh(x.db, pk_day.MA_CH, {**day, 'bat': False, 'kho': '', 'kho_ten': ''})
        nhat_ky(x.db, x.user['id'], 'Đồng bộ POS Cake', 'Tắt đẩy đơn vì đổi cửa hàng')
    nhat_ky(x.db, x.user['id'], 'Kết nối POS Cake', f"Bật với cửa hàng {s['ten']}, lấy lùi {ngay} ngày")
    x.db.commit()  # vòng kéo phải thấy cấu hình mới trước khi được đánh thức
    pc.danh_thuc()
    return {'ok': True}


@route('POST', GOC + '/ngay', quyen=QUYEN)
def lay_ngay(x):
    if not cau_hinh(x.db, pc.NGUON).get('bat'):
        raise Loi('Kết nối đang tắt')
    _khoa()
    pc.danh_thuc(x.body.get('doi_chieu') is True, x.body.get('ca_kho') is True)
    return {'ok': True}


# ---------- Khớp sản phẩm, nhân viên ----------
def _trang(x, bang, dk, a, cot, xep):
    moi = min(doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1), 100)
    tong = x.db.execute(f'SELECT COUNT(*) FROM {bang} WHERE {dk}', a).fetchone()[0]
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))
    return {'tong': tong, 'trang': trang, 'ds': rows(x.db.execute(f'SELECT {cot} FROM {bang} WHERE {dk} ORDER BY {xep} LIMIT ? OFFSET ?', [*a, moi, (trang - 1) * moi]))}


@route('GET', GOC + '/sp', quyen=QUYEN)
def ds_sp(x):
    kq = _trang(x, 'sp_ngoai', 'nguon=?', [pc.NGUON], 'ma_ngoai,ma,ten', "ma<>'', ten, ma_ngoai")
    return {**kq, 'sp': rows(x.db.execute("SELECT ma, COALESCE(NULLIF(ten,''),ma) ten FROM san_pham ORDER BY dang_ban DESC, thu_tu, ten"))}


@route('POST', GOC + '/sp', quyen=QUYEN)
def noi_sp(x):
    ngoai, ma = chuoi(x.body.get('ma_ngoai'), 80), chuoi(x.body.get('ma'), 40)
    if ma not in ('', pc.KHONG_THEO) and not x.db.execute('SELECT 1 FROM san_pham WHERE ma=?', (ma,)).fetchone():
        raise Loi('Sản phẩm này không có trong danh mục')
    cu = one(x.db.execute('SELECT ma,ten FROM sp_ngoai WHERE nguon=? AND ma_ngoai=?', (pc.NGUON, ngoai)))
    if not cu:
        raise Loi('Không tìm thấy sản phẩm POS Cake này', 404)
    x.db.execute('UPDATE sp_ngoai SET ma=? WHERE nguon=? AND ma_ngoai=?', (ma, pc.NGUON, ngoai))
    n = pc.ghi_lai(x.db, lambda n: any(d['ma_ngoai'] == ngoai for d in n['dong'])) if ma else 0
    nhat_ky(x.db, x.user['id'], 'Kết nối POS Cake', f"Khớp {cu['ten']} với {ma or '(bỏ khớp)'}")
    return {'so_don': n, 'giu_cu': bool(cu['ma']) and cu['ma'] != ma}  # so_don: đơn còn chờ, ghi lại theo mã mới. Đơn đã vào đủ với mã cũ thì giữ nguyên, tới khi Pancake sửa đơn đó


@route('POST', GOC + '/nv', quyen=QUYEN)
def noi_nv(x):
    ma, uid, nv = chuoi(x.body.get('id'), 80), doc_int(x.body.get('uid'), 'Nhân viên') or None, pc.ds_nv(x.db)
    if ma not in nv:
        raise Loi('Không tìm thấy nhân viên POS Cake này', 404)
    if uid and not x.db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (uid,)).fetchone():
        raise Loi('Chọn nhân viên đang làm việc')
    nv[ma].update(uid=uid, tay=True)  # người đã chọn tay thì lần sau không tự nối lại
    ghi_cau_hinh(x.db, pc.NGUON + '_nv', nv)
    nhat_ky(x.db, x.user['id'], 'Kết nối POS Cake', f"Nối nhân viên {nv[ma]['ten']}" if uid else f"Bỏ nối nhân viên {nv[ma]['ten']}")
    return {'so_don': pc.ghi_lai(x.db, lambda n: n['nv'] == ma) if uid else 0}


# ---------- Đơn cần xử lý ----------
@route('GET', GOC + '/can', quyen=QUYEN)
def ds_can(x):
    kq = _trang(x, 'nguon_don d LEFT JOIN nguon_cho c USING(nguon,shop,ma_ngoai)', f"nguon=? AND d.loi NOT IN('','{pc.BO_QUA}')", [pc.NGUON],
                'shop,ma_ngoai,d.so,d.loi,d.luc,c.du_lieu', 'd.luc DESC, ma_ngoai')
    for r in kq['ds']:
        n = json.loads(r.pop('du_lieu') or '{}')
        r.update({k: n.get(k) for k in ('ten', 'sdt_goc', 'tong', 'tao', 'tt')}, can_sdt=r['loi'] == pc.CAN_SDT)
    return kq


@route('POST', GOC + '/xu_ly', quyen=QUYEN)
def xu_ly(x):
    """Nhập số thật cho đơn bị che số, hoặc bỏ qua đơn."""
    k = (pc.NGUON, chuoi(x.body.get('shop'), 30), chuoi(x.body.get('ma'), 80))
    d = one(x.db.execute('SELECT d.*, c.du_lieu FROM nguon_don d LEFT JOIN nguon_cho c USING(nguon,shop,ma_ngoai) WHERE nguon=? AND shop=? AND ma_ngoai=?', k))
    if not d or d['loi'] in ('', pc.BO_QUA):
        raise Loi('Đơn này đã được xử lý', 409)
    if x.body.get('bo_qua') is True:
        x.db.execute('UPDATE nguon_don SET loi=? WHERE nguon=? AND shop=? AND ma_ngoai=?', (pc.BO_QUA, *k))
        x.db.execute('DELETE FROM nguon_cho WHERE nguon=? AND shop=? AND ma_ngoai=?', k)
        nhat_ky(x.db, x.user['id'], 'Kết nối POS Cake', f"Bỏ qua đơn {d['so']}")
        return {'ok': True}
    sdt = chuan_sdt(x.body.get('phone'))
    if not sdt:
        raise Loi('Số điện thoại chưa đúng')
    if not d['du_lieu']:
        raise Loi('Đơn này cần sửa ở POS Cake, CRM sẽ tự đọc lại')
    pc.ghi_don(x.db, {**cau_hinh(x.db, pc.NGUON), 'shop': k[1]}, json.loads(d['du_lieu']), lai=True, sdt=sdt)
    nhat_ky(x.db, x.user['id'], 'Kết nối POS Cake', f"Nhập số điện thoại cho đơn {d['so']}")
    return {'ok': True}


# ---------- Đơn có thể trùng với đơn đã nạp từ trước ----------
@route('GET', GOC + '/trung', quyen=QUYEN)
def ds_trung(x):
    moi = min(doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1), 100)
    tong = x.db.execute('SELECT COUNT(*) ' + pk_gop.CON_NGHI).fetchone()[0]
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))
    ds = rows(x.db.execute(f"""SELECT m.id, m.ma_ngoai, m.created, m.total, m.hang, m.status, m.receiver, m.phone, m.customer_id, o.id cu_id, o.created cu_created, o.total cu_total, o.hang cu_hang, o.status cu_status
        {pk_gop.CON_NGHI} ORDER BY m.created DESC, m.id DESC LIMIT ? OFFSET ?""", (moi, (trang - 1) * moi)))
    return {'tong': tong, 'trang': trang, 'ds': ds}


@route('POST', GOC + '/trung', quyen=QUYEN)
def xu_trung(x):
    """gop=true: là một đơn, giữ bản có trước. gop=false: hai đơn khác nhau, giữ cả hai."""
    oid, cu = doc_int(x.body.get('id'), 'Đơn', 1), doc_int(x.body.get('cu_id'), 'Đơn cũ', 1)
    if x.body.get('gop') is True:
        pk_gop.gop(x.db, x.user['id'], oid, cu)
    elif x.body.get('gop') is False:
        if not x.db.execute('DELETE FROM pos_nghi WHERE order_id=? AND cu_id=?', (oid, cu)).rowcount:
            raise Loi('Đơn này đã được xử lý', 409)
        nhat_ky(x.db, x.user['id'], 'Kết nối POS Cake', f'Đơn #{oid} và #{cu} là hai đơn khác nhau')
    else:
        raise Loi('Chọn gộp hoặc giữ cả hai')
    return {'ok': True}


for _m in (pc, *((pk_day, pk_di) if pk_day.cho_phep() else ())):
    threading.Thread(target=_m.vong_lap, daemon=True).start()
