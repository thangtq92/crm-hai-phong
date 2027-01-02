"""Đổi hàng: khách trả món đã nhận, lấy món khác. Đơn đổi (loai='Đổi') đi các bước giao như đơn bán, tiền chỉ gồm phần thu thêm và phí giao.

Món đã trả ghi ở don_dong.tra của đơn gốc. Bảng settings, khóa 'doi_<id đơn đổi>', nhớ đã trừ món nào để hủy thì trả lại đúng món."""
import copy
import json
from collections import Counter

from crm import hang as san_pham
from crm import nguon, phieu_giam, rules
from crm.api_don import BO, THANH_TOAN, _eta, _nguoi_nhan, loc_don
from crm.core import Loi, bay_gio, chen, chuoi, doc_int, hom_nay, nhat_ky, one, route, rows, sua, tien

from . import chenh_giam, hang

DI = ('Chờ giao', 'Đang giao')


def _doc_nho(db, oid):
    r = db.execute('SELECT value FROM settings WHERE key=?', (f'doi_{oid}',)).fetchone()
    return json.loads(r[0]) if r else {}


def _nho(db, o):
    d = _doc_nho(db, o['id'])
    # so cả đơn gốc và giờ tạo: phòng số đơn được dùng lại sau khi xóa dữ liệu mẫu
    return d if d and (d['goc_id'], d['created']) == (o['goc_id'], o['created']) else {}


def _ghi_nho(db, oid, d):
    db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', (f'doi_{oid}', json.dumps(d)))


def _tru(db, goc_id, tra):
    """Tăng `tra` ở các món của đơn gốc; quá số bộ khách còn giữ thì báo lỗi."""
    for did, n in tra.items():
        d = one(db.execute('SELECT * FROM don_dong WHERE id=? AND order_id=?', (int(did), goc_id)))
        if not d:
            raise Loi(f'Món khách trả không thuộc đơn #{goc_id}')
        con, ten = d['so_luong'] - d['tra'], hang.mo_ta([{**d, 'so_luong': 1}])
        if n > con:
            raise Loi(f'{ten}: khách chỉ còn {con} bộ để đổi' if con > 0 else f'{ten} đã được đổi hết trước đó')
        db.execute('UPDATE don_dong SET tra=tra+? WHERE id=?', (n, d['id']))


def dong_bo(db, cid):
    """Gọi sau mỗi lần đơn đổi bước. Đơn đổi bị hủy, hoàn khi chưa giao xong: khách vẫn giữ món cũ nên trả lại số đã trừ; mở lại đơn đổi thì trừ lại.
    Đơn gốc còn đơn đổi thì chưa hoàn, chưa lùi bước được, trừ khi bước đó do POS Cake báo về."""
    phieu_giam.theo_don(db, cid)
    for o in rows(db.execute("""SELECT o.id,o.goc_id,o.created,o.status,o.delivered,g.status goc_tt,EXISTS(SELECT 1 FROM nguon_don n WHERE n.order_id=g.id) theo_pos FROM orders o JOIN orders g ON g.id=o.goc_id
            WHERE o.customer_id=? AND o.loai='Đổi' AND o.cu=0""", (cid,))):
        d = _nho(db, o)
        if not d:
            continue
        con = o['status'] not in BO
        if not o['theo_pos'] and o['goc_tt'] != 'Giao thành công' and (o['status'] in DI or con and o['goc_tt'] in DI):
            raise Loi(f"Đơn #{o['goc_id']} đang có đơn đổi #{o['id']}. Xử lý đơn đổi trước")
        if con and d.get('da_tra_lai'):
            _tru(db, o['goc_id'], d['tra'])
        elif not con and not o['delivered'] and not d.get('da_tra_lai'):
            for did, n in d['tra'].items():
                db.execute('UPDATE don_dong SET tra=MAX(tra-?,0) WHERE id=? AND order_id=?', (n, int(did), o['goc_id']))
        else:
            continue
        _ghi_nho(db, o['id'], d | {'da_tra_lai': not con})


def _doc_mon(x, v):
    """Các món mới: viết chuẩn mã, màu, size, so với danh mục. Người không có quyền sửa giá thì chỉ đổi sang mã đang bán, đã duyệt giá."""
    if not isinstance(v, list) or not v or len(v) > 20 or not all(isinstance(d, dict) for d in v):
        raise Loi('Chọn từ 1 đến 20 món mới')
    kho, ra = {s['ma']: s for s in san_pham.danh_muc(x.db, True)}, []
    for d in v:
        ma = hang.chuan_ma(chuoi(d.get('ma'), 40)) or chuoi(d.get('ma'), 40)
        s = kho.get(ma)
        if not s:
            raise Loi(f'Chưa có mã {ma} trong danh sách sản phẩm' if ma else 'Chọn mã hàng cho từng món')
        if not x.co('cd_gia') and not (s['dang_ban'] and s['gia_duyet']):
            raise Loi(f"Mã {ma} {'chưa được duyệt giá' if s['dang_ban'] else 'đã ngừng bán'}")
        mau, sz = chuoi(d.get('mau_sac'), 40), chuoi(d.get('size'), 10)
        mon = dict(ma=ma, mau_sac=hang.chuan_mau(mau) or mau, size=hang.chuan_size(sz) or sz, so_luong=doc_int(d.get('so_luong'), 'Số lượng', 1, 50), gia=s['gia'])
        for k, ten in (('mau_sac', 'màu'), ('size', 'size')):
            if s[k] and not mon[k]:
                raise Loi(f'Chọn {ten} cho {ma}')
            if s[k] and mon[k] not in s[k]:
                raise Loi(f'{ma} không có {ten} {mon[k]}. Đang có: ' + ', '.join(s[k]))
        ra.append(mon)
    return ra


def _khoa(dong):
    kq = Counter()
    for d in dong:  # một món có thể nằm ở hai dòng vì tiền thu thêm chia lẻ
        kq[d['ma'], d['mau_sac'], d['size']] += d['so_luong']
    return kq


def _chenh(goc, tra, dong, la_don_doi=False):
    """Món mới đắt hơn món trả bao nhiêu. Đổi màu, size cùng mã thì giữ giá đã mua, nên không chênh. None: chưa so được giá. Cùng luật với tinhChenh ở doi-hang.js."""
    kho, chenh, ro = {}, 0, True
    for i, n in tra.items():
        kho.setdefault(goc[i]['ma'], []).append([goc[i]['gia'], n])
        chenh -= goc[i]['gia'] * n
    for d in dong:
        con = d['so_luong']
        for g in kho.get(d['ma'], []):
            n = min(con, g[1])
            chenh, con, g[1] = chenh + g[0] * n, con - n, g[1] - n
        chenh += d['gia'] * con
        ro = ro and (d['gia'] > 0 or not con)
    du = [g for ds in kho.values() for g in ds if g[1]]
    # giá dòng của đơn đổi chỉ là phần thu thêm nên không so được, trừ khi đổi cùng mã
    if any(not g[0] for g in du) or la_don_doi and (du or chenh):
        ro = False
    return chenh if ro else None


def _chia_thu(dong, thu, khop):
    """Tiền thu thêm chia đều theo bộ, để cộng dòng không vượt tiền thu thật. khop: phần lẻ dồn vào vài bộ cho cộng dòng đúng bằng tiền thu, nơi bán mới nhận."""
    gia, le = divmod(thu, sum(d['so_luong'] for d in dong))
    ra = []
    for d in dong:
        n = min(le, d['so_luong']) if khop else 0
        le -= n
        ra += [d | {'gia': g, 'so_luong': sl} for g, sl in ((gia + 1, n), (gia, d['so_luong'] - n)) if sl]
    return ra


def _don_goc(x, goc_id):
    g = one(x.db.execute('SELECT * FROM orders WHERE id=?', (goc_id,)))
    if not g:
        raise Loi('Không tìm thấy đơn gốc', 404)
    return g, rules.lay_khach(x.db, g['customer_id'], x.user)


def _gia_tra(g, dong):
    """Đơn mua có ưu đãi: món trả tính theo tiền khách thật sự trả sau ưu đãi, chia theo giá từng món. Không ưu đãi thì giữ giá trên đơn."""
    le = sum(d['gia'] * d['so_luong'] for d in dong)
    if g['uu_dai_ct'] and le:
        for d in dong:
            d['gia'] = round(d['gia'] * g['subtotal'] / le)
    return dong


def _vi_sao_chan(db):
    """Vì sao chưa tạo đơn đổi ở CRM được, rỗng là được. Đơn đổi lên cả hai nơi là trùng."""
    try:
        nguon.chan_tao(db, day=nguon.doi_bat(db))
    except Loi as e:
        return e.msg
    return ''


@route('GET', '/api/don/chenh_giam', quyen='don', nho_ca=True)
def xem_chenh_giam(x):
    """Tỷ lệ giảm giá vượt quy định của các đơn đang lọc ở màn Đơn hàng. Nhận đúng bộ lọc của /api/don.
    luy_ke: cùng bộ lọc, cùng phạm vi người xem, chỉ thay khoảng ngày bằng từ đầu kỳ tới ngày cuối đang xem."""
    x.q = {**x.q, 'chi_id': '1'}  # khỏi đếm cho các ô lọc
    nay = chenh_giam.tinh(x.db, loc_don(x))  # đọc bộ lọc trước: ngày gõ sai thì báo ở đây
    k, y = chenh_giam.ky_xem(x.q.get('den'), hom_nay()), copy.copy(x)
    y.q = {**x.q, 'tu': k['tu'], 'den': k['den']}
    return {**nay, 'luy_ke': {**k, **chenh_giam.tinh(x.db, loc_don(y))}}


@route('GET', '/api/don/doi', quyen='don_tao')
def xem(x):
    """Dữ liệu cho hộp đổi hàng: món còn đổi được của đơn gốc, khách, điều cần nhắc."""
    g, c = _don_goc(x, doc_int(x.q.get('goc_id'), 'Đơn gốc'))
    return {'chan': _vi_sao_chan(x.db), 'goc': {k: g[k] for k in ('id', 'status', 'loai', 'receiver', 'phone', 'address', 'discount')}, 'khach': {k: c[k] for k in ('id', 'name', 'phone', 'dia_chi', 'size', 'anh', 'xung_ho')},
            'dong': [d for d in _gia_tra(g, san_pham.dong_cua(x.db, [g['id']]).get(g['id'], [])) if d['so_luong'] > d['tra']]}


@route('POST', '/api/don/doi', quyen='don_tao')
def doi_hang(x):
    """Đang có sự cố vẫn đổi được, vì đổi hàng thường là cách xử lý sự cố.
    Thu thấp hơn tiền chênh: bắt buộc có ly_do_thu. Người không có quyền don_giam thì đơn bị giữ tới khi có người duyệt (phieu_giam), trả thêm cho_duyet."""
    b, db, uid = x.body, x.db, x.user['id']
    g, c = _don_goc(x, doc_int(b.get('goc_id'), 'Đơn gốc'))
    dong, tra = _doc_mon(x, b.get('dong')), {}
    if not isinstance(b.get('tra'), list) or not b['tra'] or not all(isinstance(t, dict) for t in b['tra']):
        raise Loi('Chọn món khách trả lại')
    for t in b['tra']:  # một món gửi hai lần thì cộng lại rồi mới so với số đã mua
        did = str(doc_int(t.get('dong_id'), 'Món trả'))
        tra[did] = tra.get(did, 0) + doc_int(t.get('so_luong'), 'Số bộ trả', 1, 1000)
    thu_them = doc_int(b.get('thu_them'), 'Tiền thu thêm', 0, 10**8)
    if b.get('ship') in (None, ''):
        raise Loi('Nhập phí giao, hoặc chọn miễn phí giao')
    ship = doc_int(b['ship'], 'Phí giao', 0, 10**7)
    nhan = _nguoi_nhan({k: b.get(k, g[k]) for k in ('receiver', 'phone', 'address')})

    ma = chuoi(b.get('ma_gui'), 60) or None
    cu = ma and one(db.execute('SELECT * FROM orders WHERE ma_gui=?', (ma,)))
    if cu:  # bấm hai lần hoặc mạng chậm gửi lại
        if (cu['customer_id'], cu['loai'], cu['goc_id'], cu['total'], cu['address'], _khoa(san_pham.dong_cua(db, [cu['id']])[cu['id']]), _nho(db, cu).get('tra')) != (
                c['id'], 'Đổi', g['id'], thu_them + ship, nhan['address'], _khoa(dong), tra):
            raise Loi(f"Đơn #{cu['id']} đã được tạo ở lần bấm trước. Đóng hộp này rồi sửa ở đơn đó", 409)
        return {'id': cu['id'], **({'cho_duyet': True} if phieu_giam.dang_giu(db, [cu['id']]) else {})}

    chan, sang_pos = _vi_sao_chan(db), nguon.doi_bat(db)
    if chan:
        raise Loi(chan)
    if g['status'] != 'Giao thành công':
        raise Loi(f"Chỉ đổi được khi khách đã nhận hàng. Đơn #{g['id']} đang \"{g['status']}\"", 409)
    ly_do = chuoi(b.get('ly_do'), 500)
    if not ly_do:
        raise Loi('Chọn lý do đổi hàng')
    pay = b.get('pay') or 'COD'
    if pay not in THANH_TOAN:
        raise Loi('Chọn cách thanh toán')
    eta = _eta(b.get('eta'))
    if sang_pos:
        nguon.kiem_dong(db, dong)
    _tru(db, g['id'], tra)

    goc = {str(d['id']): d for d in _gia_tra(g, san_pham.dong_cua(db, [g['id']])[g['id']])}
    mon_tra, mon_moi = hang.mo_ta([{**goc[i], 'so_luong': n} for i, n in tra.items()]), hang.mo_ta(dong)
    chenh = _chenh(goc, tra, dong, g['loai'] == 'Đổi')
    thieu, ly_do_thu = max((chenh or 0) - thu_them, 0), chuoi(b.get('ly_do_thu'), 300)
    if thieu and not ly_do_thu:
        raise Loi(f'Món mới đắt hơn {tien(chenh)}, đang thu thêm {tien(thu_them)}. Ghi lý do thu thiếu {tien(thieu)}')
    giu = thieu and not x.co('don_giam')
    luc = bay_gio()
    oid = chen(db, 'orders', dict(
        customer_id=c['id'], user_id=c['owner_id'] or uid, created_by=uid, loai='Đổi', goc_id=g['id'], page=g['page'],
        subtotal=thu_them, ship=ship, total=thu_them + ship, **nhan, pay=pay, eta=eta, note=chuoi(b.get('note')) or f'Đổi hàng: {ly_do}', ma_gui=ma, duyet_boi=uid if thieu and not giu else None, created=luc))
    san_pham.ghi_dong(db, oid, _chia_thu(dong, thu_them, sang_pos))
    _ghi_nho(db, oid, {'goc_id': g['id'], 'created': luc, 'tra': tra})
    mo_ta = f"Đổi hàng đơn #{g['id']}, tạo đơn #{oid}: trả {mon_tra}, lấy {mon_moi}. Lý do: {ly_do}. Thu {tien(thu_them + ship)}"
    if giu:
        phieu_giam.giu_don(db, oid, c['id'], uid, thieu, f'Đổi hàng đơn #{oid}, thu thêm {tien(thu_them)} thay vì {tien(chenh)}: {ly_do_thu}')
    thu_chu = f". Món mới đắt hơn {tien(chenh)}, chỉ thu thêm {tien(thu_them)}. Lý do thu thiếu: {ly_do_thu}. {'Chờ duyệt' if giu else 'Người tạo đơn tự duyệt được mức này'}" if thieu else '. Chưa so được giá món trả và món mới' if chenh is None else ''
    rules.ghi(db, c['id'], uid, 'don', mo_ta + thu_chu, 'Chờ giao')
    nhat_ky(db, uid, 'Đổi hàng', mo_ta + thu_chu, c['id'])
    sua(db, 'customers', c['id'], dict(updated=luc))
    rules.chot_don(db, c, uid, oid, eta, doc_int(b.get('task_id'), 'Mã việc') or None)
    if sang_pos:
        nguon.xep_day(db, {'id': oid, 'nguon': ''}, uid, 'tao')
    return {'id': oid, **({'cho_duyet': True} if giu else {})}
