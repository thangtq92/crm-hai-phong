"""API đơn hàng. Mỗi đơn có nhiều dòng sản phẩm (don_dong). Giá và tổng tiền luôn do máy chủ tính. Đơn tính doanh thu cho người phụ trách khách (user_id)."""
import copy
import hashlib
import json
from types import SimpleNamespace

from . import don_chan, don_pos, don_so, don_xl, du_an, khach_so, san_so, hang, muc_don, nguon, phieu_giam, quyen, quy_trinh, rules, san_pham
from .api_khach import CONSENT, _kiem_so, luu as luu_khach
from .core import (CHECKLIST, DON_TT, KetNoiDoc, Loi, bay_gio, cai_dat, chen, chuan_sdt, chuoi, cong_ngay, dk_tim, doc_int, doc_ngay, hom_nay,
                   ngay_vn, nhat_ky, nho, one, route, rows, sua, tien)
from .doanh_so import CON_HIEU_LUC, DON, MUA, TINH, TRONG, nhap
from .don_kho import _lay_don, _so_moi
from .don_so import CHUA_THU  # noqa: F401  các nơi khác lấy từ đây

THANH_TOAN = ('COD', 'Chuyển khoản')
BO = ('Hủy đơn', 'Hoàn hàng')
BUOC = {'Chờ giao': ('Đang giao', 'Giao thành công', 'Hủy đơn'),
        'Đang giao': ('Giao thành công', 'Hủy đơn', 'Hoàn hàng'),
        'Giao thành công': ('Hoàn hàng',)}
LUI = {'Đang giao': 'Chờ giao', 'Giao thành công': 'Đang giao', 'Hủy đơn': 'Chờ giao', 'Hoàn hàng': 'Đang giao'}
ETA_TOI_DA = 60  # ngày
TEN_O = {'receiver': 'Người nhận', 'phone': 'SĐT nhận', 'address': 'Địa chỉ', 'eta': 'Ngày giao dự kiến', 'note': 'Ghi chú', 'delivered': 'Ngày nhận',
         'hang': 'Sản phẩm', 'subtotal': 'Tiền hàng', 'discount': 'Giảm giá', 'ship': 'Phí giao', 'total': 'Tổng tiền', 'pay': 'Thanh toán', 'van_chuyen': 'Hãng vận chuyển'}


def _kem_anh(db, dong):
    """Gắn ảnh đại diện sản phẩm vào từng dòng đơn, kể cả mã đã ngừng bán."""
    ma = list({s['ma'] for s in dong})
    anh = {r['ma']: json.loads(r['anh'] or '[]')[:1] for r in db.execute(
        'SELECT ma,anh FROM san_pham WHERE ma IN(SELECT value FROM json_each(?))', (json.dumps(ma),))} if ma else {}
    for s in dong:
        s['anh'] = anh.get(s['ma'], [])


def _tim(x, dk, a):
    """Số các đơn khớp chữ đang tìm, trong phạm vi dk: tên khách, người nhận, số điện thoại, mã đơn, mã ở nơi bán, mã vận đơn."""
    cua_khach = 'o.customer_id IN(SELECT id FROM {} WHERE {{}})'
    tim, t = dk_tim(x.q['q'], (cua_khach.format('khach_so'), khach_so.TIM_NHAN), (cua_khach.format('customers'), khach_so.TIM_NHAN), 'o.id')
    if du_an.D['ket_noi']:  # nhân viên quen gọi đơn bằng mã ở nơi bán, mã vận đơn
        ma = chuoi(x.q['q'], 60).lstrip('#')
        tim, t = f"({tim} OR o.id IN(SELECT id FROM orders WHERE ma_ngoai=? AND ma_ngoai<>'' UNION ALL SELECT id FROM orders WHERE ma_vd=? AND ma_vd<>''))", [*t, ma, ma]
    return [r[0] for r in x.db.execute(f'SELECT o.id {don_so.bang([*dk, tim])}', [*a, *t])]


def loc_don(x):
    """Đọc bộ lọc trên đường dẫn, kiểm phạm vi người gọi. Màn Đơn hàng và tệp xuất ra dùng chung nên luôn cùng một tập đơn."""
    dk, a = [*don_so.CA_SO], []
    rieng = not x.co('xem_het')
    if rieng:
        dk.append(don_so.CUA_KHACH)
        a.append(x.user['id'])
    elif x.q.get('owner') == 'ql':  # đơn của mọi người cấp quản lý
        s, t = quyen.loc_quan_ly(x.db, 'o.user_id')
        dk.append(s)
        a += t
    elif x.q.get('owner') not in (None, ''):  # quản lý lọc theo người được tính doanh thu
        dk.append('COALESCE(o.user_id,0)=?')
        a.append(doc_int(x.q['owner'], 'Nhân viên'))
    if x.q.get('cua_hang'):
        dk.append('o.cua_hang=?')
        a.append(chuoi(x.q['cua_hang'], 100))
    khach = None
    if x.q.get('khach'):  # đơn của đúng một khách
        c = rules.lay_khach(x.db, doc_int(x.q['khach'], 'Khách'), x.user)
        khach = {k: c[k] for k in ('id', 'name', 'dnc')}
        dk.append('o.customer_id=?')
        a.append(c['id'])
    if not isinstance(x.db, KetNoiDoc):  # đang trên kết nối ghi: có thể có thay đổi chưa lưu, sổ chưa kịp tính
        san_so.lam_moi(x.db)
    bo_nhap = don_pos.co() and not khach  # khách mới để lại số chưa phải đơn cần giao, đã có tab riêng
    goc = list(dk), list(a), bo_nhap  # trước khi lọc ngày: đơn cần xử lý không được khuất vì đang xem hôm nay
    tu, den = doc_ngay(x.q.get('tu'), 'Từ ngày', False), doc_ngay(x.q.get('den'), 'Đến ngày', False)
    if x.q.get('ngay_theo') not in (None, '', 'len', 'di') or x.q.get('xep') not in (None, '', *don_xl.XEP):
        raise Loi('Cách lọc ngày hoặc sắp xếp không hợp lệ')
    if x.q.get('ngay_theo') == 'di' and (tu or den):
        s, t = don_xl.dk_ngay_di(tu, den)
        dk.append(s)
        a += t
    else:
        if tu:
            dk.append('o.created>=?')
            a.append(tu)
        if den:
            dk.append('o.created<?')
            a.append(cong_ngay(den, 1))
    loc_them, loc, tt = don_xl.doc_loc(x.q), x.q.get('loc') or '', x.q.get('status') or ''
    if loc not in ({**don_so.LOC_NHOM, **don_so.LOC_POS} if don_pos.co() else don_so.LOC_NHOM):
        raise Loi('Bộ lọc đơn không hợp lệ')
    if tt and tt not in DON_TT and tt not in muc_don.MUC:
        raise Loi('Trạng thái đơn không hợp lệ')
    ma_sp = list(dict.fromkeys(m for m in (m.strip() for m in str(x.q.get('ma_sp') or '').split(',')) if m))  # nhiều mã cách nhau dấu phẩy: đơn có một trong các mã
    if len(ma_sp) > don_so.MA_TOI_DA or any(len(m) > 40 for m in ma_sp):
        raise Loi(f'Chọn tối đa {don_so.MA_TOI_DA} mã sản phẩm')
    theo_ma = lambda d, t: ([*d, don_so.CO_MA], [*t, json.dumps(ma_sp)]) if ma_sp else (d, t)
    dk0, a0 = dk, a  # chưa lọc mã sản phẩm: để đếm cho chính ô chọn mã
    dk, a = theo_ma(dk0, a0)
    nhom = don_so.cong(x.db, dk, a)
    if x.q.get('q'):  # tìm chữ tốn công: dò một lần, rồi đếm và lấy trang trên kết quả
        dk0, a0 = ['o.id IN(SELECT value FROM json_each(?))'], [json.dumps(_tim(x, dk0, a0))]
        dk, a = theo_ma(dk0, a0)
        nhom = don_so.cong(x.db, dk, a)
    chua_loc = nhom
    if loc_them:
        nhom = [d for d in nhom if don_xl.khop(d[0], loc_them)]
    # Lượt khách để lại số đứng tab riêng; tìm chữ hay xem đơn của một khách thì vẫn thấy hết
    tach = don_pos.co() and not x.q.get('q') and not khach
    dem, muc, so, tinh, ds_nhom = don_so.dem_tab(nhom, loc, tt, tach)
    # Danh sách theo khách mình được xem, còn tiền và đơn chưa thu là số của người bán, như Dashboard (YC-210).
    # Đang tìm chữ hay xem một khách thì cộng đúng các đơn đang hiện: tìm trong đơn của khách đã chuyển đi là dò được khách không còn của mình
    theo_ban, ban = rieng and not khach and not x.q.get('q'), None
    if theo_ban:
        loc_ban = lambda d, t: don_so.dem_tab([n for n in don_so.cong(x.db, d, t) if not loc_them or don_xl.khop(n[0], loc_them)], loc, tt, tach)  # noqa: E731
        s, tinh = loc_ban(don_so.theo_ban(dk), a)[2:4]
        so = {**so, **{k: s[k] for k in ('chua_thu', 'tien_chua_thu', 'cho_ck', 'tien_cho_ck')}}
        if loc in ('chua_thu', 'cho_ck'):  # số đơn mình bán = tong của danh sách - nguoi_khac + khac. Chỉ đưa ra số đếm, không mở đơn
            di = loc_ban([*don_so.theo_ban(dk), 'COALESCE(c.owner_id,0)<>?'], [*a, x.user['id']])[2]
            ban = dict(so=s[loc], tien=s['tien_' + loc], khac=di[loc], tien_khac=di['tien_' + loc], nguoi_khac=loc_ban([*dk, 'COALESCE(o.user_id,0)<>?'], [*a, x.user['id']])[2][loc])
    loc_moi = None if x.q.get('chi_id') else don_so.dem_loc(x.db, dk0, a0, chua_loc, loc_them, loc, tt, tach, None if khach else ma_sp)
    return SimpleNamespace(dk=dk, a=a, goc=goc, goc_ban=(don_so.theo_ban(goc[0]), *goc[1:]), theo_ban=theo_ban, ban=ban, khach=khach, loc=loc, loc_moi=loc_moi, tach=tach, dem=dem, muc=muc, so=so, tinh=tinh, nhom=ds_nhom, moi_muc=nhom)  # moi_muc: các nhóm chưa lọc trạng thái


def dong_don(db, ids, ca_doi, canh=True):
    """Các đơn theo đúng thứ tự ids, kèm dòng hàng, phần POS Cake, nguồn, thẻ, hạng khách."""
    dong = {d['id']: d for d in rows(db.execute(f"""SELECT o.*, {muc_don.case()} muc, c.name, c.dnc, c.anh, c.xung_ho, (SELECT name FROM users u WHERE u.id=o.user_id) user_name,
          (SELECT name FROM users u WHERE u.id=o.created_by) nguoi_tao FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.id IN(SELECT value FROM json_each(?))""", (json.dumps(ids),)))}
    ds = [dong[i] for i in ids if i in dong]
    hang.kem_dong(db, ds)
    don_pos.kem(db, ds, ca_doi, canh=canh)
    don_xl.kem(db, ds)
    don_chan.kem(db, ds)
    return ds


@route('GET', '/api/don', quyen='don', nho_ca=True)
def ds_don(x):
    l = loc_don(x)
    dk, a, loc, so, ds_nhom, tach = l.dk, l.a, l.loc, l.so, l.nhom, l.tach
    can_lam = don_so.can_lam(x.db, *l.goc)
    if not x.co('xem_het') and not l.khach:
        can_lam.update(don_so.so_thu(x.db, *l.goc_ban[:2]))
    hinh = don_so.hinh(x.db, *l.goc) | ({} if x.co('xem_het') or l.khach else {'ngay': don_so.hinh(x.db, *l.goc_ban)['ngay']}) if x.q.get('hinh') == '1' else None
    if x.q.get('chi_id'):  # chọn mọi đơn đang lọc để xử lý hàng loạt
        ids = don_so.lay_trang(x.db, dk, a, ds_nhom, so['tong'], loc == 'tre', x.q.get('xep') or '', x.q.get('giam') != '0', 500, 0)  # đúng thứ tự bảng đang xếp
        tt_don = dict(x.db.execute('SELECT id,status FROM orders WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(ids),)).fetchall())
        return {'ds': [{'id': i, 'status': tt_don[i]} for i in ids]}
    tong = so['tong']
    moi = min(doc_int(x.q.get('moi_trang') or 50, 'Số dòng', 1), 200)
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))  # quá trang cuối thì về trang cuối
    ids = don_so.lay_trang(x.db, dk, a, ds_nhom, tong, loc == 'tre', x.q.get('xep') or '', x.q.get('giam') != '0', moi, (trang - 1) * moi) if tong else []
    ds = dong_don(x.db, ids, x.co('xem_het'))
    _kem_anh(x.db, [s for d in ds for s in d['dong']])
    nguon.kem(x.db, ds)
    return {'ds': ds, 'loc_moi': l.loc_moi, 'tong': tong, 'trang': trang, 'tien': 0 if loc == 'de_so' else so['tien'], 'dem': l.dem, 'muc': l.muc, 'tinh': l.tinh,
            'tre': so['tre'], 'chua_thu': so['chua_thu'], 'tien_chua_thu': so['tien_chua_thu'], **({k: so[k] for k in ('cho_ck', 'tien_cho_ck')} if don_so.LA_CHO_RIENG else {}), 'khach': l.khach, 'can_lam': can_lam, 'tinh_theo': 'ban' if l.theo_ban else 'ds', **({'chua_thu_ban': l.ban} if l.ban else {}), **({'hinh': hinh} if hinh else {}), **({'de_so': so['de_so']} if tach or loc == 'de_so' else {})}


@route('GET', '/api/don/xem', quyen='don')
def xem_don(x):
    """Dòng sản phẩm của một đơn, và các đơn đổi hàng của nó."""
    o = one(x.db.execute('SELECT * FROM orders WHERE id=?', (doc_int(x.q.get('id'), 'Mã đơn'),)))
    if not o:
        raise Loi('Không tìm thấy đơn hàng', 404)
    c = rules.lay_khach(x.db, o['customer_id'], x.user)
    dong = hang.dong_cua(x.db, [o['id']]).get(o['id'], [])
    _kem_anh(x.db, dong)
    don_pos.kem(x.db, [o], x.co('xem_het'), True)
    nguon.kem(x.db, [o])
    don_xl.kem(x.db, [o])
    don_chan.kem(x.db, [o])
    return {'dong': dong, 'muc': muc_don.cua(x.db, o['id']), **{k: o[k] for k in don_xl.COT_KEM}, **{k: o[k] for k in ('day', 'di', 'xn', 'rui_ro_gui', 'giu') if k in o}, **({'pos': o['pos'], 'note': o['note'], 'lich_mua': don_pos.lich_mua(x.db, o['customer_id']), 'nhan_hoan': don_pos.nhan_hoan(x.db, c['phone'], c['id'])} if 'pos' in o else {}),
            'doi': rows(x.db.execute("SELECT id,hang,total,status,created FROM orders WHERE goc_id=? AND loai='Đổi' ORDER BY id", (o['id'],)))}


def _nguoi_nhan(b):
    d = dict(receiver=chuoi(b.get('receiver'), 100), phone=chuan_sdt(b.get('phone')), address=chuoi(b.get('address'), 500))
    if not d['receiver']:
        raise Loi('Nhập tên người nhận')
    if not d['phone']:
        raise Loi('Số điện thoại người nhận chưa đúng')
    if not d['address']:
        raise Loi('Nhập địa chỉ giao hàng')
    return d


def _eta(v):
    eta = doc_ngay(v, 'Ngày giao dự kiến')
    if not hom_nay() <= eta <= cong_ngay(hom_nay(), ETA_TOI_DA):
        raise Loi(f'Ngày giao dự kiến phải từ hôm nay đến {ETA_TOI_DA} ngày tới')
    return eta


def _kiem_giam(x, c, giam, toi_da, sua_don=None):
    """Sale giảm quá mức phải có quản lý duyệt. Cộng cả các đơn trong ngày để không tách đơn lách mức. Trả phiếu duyệt đã dùng.
    sua_don = đơn đang sửa: mức nó đã có thì giữ được, không tính nó hai lần."""
    if x.co('don_giam') or giam <= (sua_don['discount'] if sua_don else 0):
        return None
    da_giam = x.db.execute("SELECT COALESCE(SUM(discount),0) FROM orders WHERE customer_id=? AND created>=? AND duyet_boi IS NULL AND status<>'Hủy đơn' AND id<>?",
                           (c['id'], hom_nay(), sua_don['id'] if sua_don else 0)).fetchone()[0]
    if giam + da_giam <= toi_da:
        return None
    p = one(x.db.execute("SELECT * FROM xin_giam WHERE customer_id=? AND status='duyet' AND don_id IS NULL AND discount>=? ORDER BY discount,id LIMIT 1", (c['id'], giam)))
    if not p:
        raise Loi(f'Bạn được giảm tối đa {tien(toi_da)} mỗi khách một ngày. Bấm "Xin duyệt giảm giá" để quản lý duyệt mức này')
    return p


@route('GET', '/api/don/len', quyen='don_tao')
def de_len_don(x):
    """Cho màn Lên đơn: khách khớp số hoặc tên (kèm địa chỉ, đơn gần nhất), câu báo nếu số không thêm mới được, và mã bán chạy 90 ngày."""
    q, het = chuoi(x.q.get('q'), 100), x.co('xem_het')
    tim, a = dk_tim(q, (khach_so.TIM_TEN,), ('c.phone',))
    ds = rows(x.db.execute(f"""SELECT c.id,c.name,c.phone,c.xung_ho,c.anh,c.status,c.dnc,o.id don_id,o.hang,o.address,o.created don_ngay,o.total
        FROM (SELECT * FROM customers c WHERE {tim}{'' if het else ' AND c.owner_id=?'} ORDER BY c.updated DESC, c.id DESC LIMIT 8) c
        LEFT JOIN orders o ON o.id=(SELECT MAX(id) FROM orders WHERE customer_id=c.id AND loai<>'Đổi') ORDER BY c.updated DESC, c.id DESC""", [*a, *([] if het else [x.user['id']])]))
    so, bao = chuan_sdt(q), ''
    if so and not any(c['phone'] == so for c in ds):
        try:
            _kiem_so(x, so)
        except Loi as e:
            bao = e.msg
    kq = {'ds': ds, 'so': so or '', 'bao': bao}
    if x.q.get('chay'):
        kq['chay'] = [r[0] for r in x.db.execute("""SELECT d.ma FROM orders o JOIN don_dong d ON d.order_id=o.id WHERE o.created>=? AND o.status NOT IN('Hủy đơn','Hoàn hàng')
            GROUP BY d.ma ORDER BY SUM(d.so_luong) DESC, d.ma LIMIT 60""", (cong_ngay(hom_nay(), -90),))]
        # Phí giao điền sẵn theo đơn gần nhất của chính người này, chưa có thì theo đơn mới nhất
        cua_crm = "(nguon='' OR EXISTS(SELECT 1 FROM pos_day p WHERE p.order_id=orders.id AND p.sinh=1))" if nguon.day_bat(x.db) else "nguon=''"  # đơn CRM lên rồi sang nơi bán thì cũng mang tên nơi đó
        r = x.db.execute(f"SELECT ship,uu_dai_ct FROM orders WHERE cu=0 AND loai='Bán' AND {cua_crm} ORDER BY created_by=? DESC, id DESC LIMIT 1", (x.user['id'],)).fetchone()
        kq['ship'] = r[0] + sum(d['ship'] for d in json.loads(r[1] or '[]')) if r else None  # phí trước khi được miễn
        chay, gia = san_pham.dang_chay(x.db), {s['ma']: s['gia'] for s in hang.danh_muc(x.db)}
        kq['uu_dai'] = bool(chay)
        kq['combo'] = [dict(ten=c['ten'], dong=c['dong'], gia=le - bot, bot=bot) for c in chay if c['loai'] == 'combo' and all(m in gia for m in c['dong'])
                       for le, bot in [san_pham.giam_combo(c, gia)] if bot]
        kq.update(nguon.len_don(x.db, x.user['id']))
        if not x.co('cd_gia'):
            kq.pop('combo_bo', None)
    return kq


@route('GET', '/api/don/uu_dai', quyen='don_tao')
def uu_dai(x):
    """Ưu đãi của đơn đang soạn, chỉ để hiện trước: tạo đơn vẫn tính lại. dong = JSON [{ma, so_luong}], ship, customer_id hoặc moi=1 (khách mới), sua = đơn đang sửa."""
    try:
        dong = json.loads(x.q.get('dong') or '[]')
    except ValueError:
        raise Loi('Danh sách sản phẩm chưa đúng')
    cid, oid, cu = doc_int(x.q.get('customer_id'), 'Khách'), doc_int(x.q.get('sua'), 'Mã đơn'), None
    if oid:
        o, c, cu, _ = _mo_sua(x, oid)
        cid = c['id']
    khach = san_pham.loai_khach(x.db, rules.lay_khach(x.db, cid, x.user)['id'], oid) if cid else 'moi' if x.q.get('moi') else None
    return san_pham.tinh(x.db, hang.doc_dong(x.db, dong, True, cu), doc_int(x.q.get('ship'), 'Phí giao', 0, 10**7), khach)


def _khach_cua_don(x):
    """Khách có sẵn, hoặc khách mới nhập ngay trên đơn: tạo trong cùng giao dịch nên đơn hỏng thì cũng không có khách."""
    b, m = x.body, x.body.get('khach_moi')
    if b.get('customer_id') or not isinstance(m, dict):
        return rules.lay_khach(x.db, doc_int(b.get('customer_id'), 'Khách'), x.user)
    cu = one(x.db.execute('SELECT c.id FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.ma_gui=? AND c.phone=?',
                          (chuoi(b.get('ma_gui'), 60), chuan_sdt(m.get('phone')))))
    if not cu:  # chưa phải lần gửi lại
        y = copy.copy(x)
        y.body = {'name': m.get('name'), 'phone': m.get('phone'), 'xung_ho': m.get('xung_ho') or 'Chị', 'owner_id': x.user['id']}
        cu = luu_khach(y)
    return rules.lay_khach(x.db, cu['id'], x.user)


def _khac_lan_truoc(db, cu, b):
    """Lần bấm trước đã lưu đơn cu nhưng mất trả lời, người bán sửa đơn rồi bấm lại: có ô nào khác không. Khác mà báo đã tạo thì phần vừa sửa mất lặng lẽ."""
    def mon(ds):
        kq = {}
        for d in ds:
            k = chuoi(d.get('ma'), 40), *(chuoi(d.get(k), 40) if k in du_an.D['bien_the'] else '' for k in ('mau_sac', 'size'))
            kq[k] = kq.get(k, 0) + doc_int(d.get('so_luong'), 'Số lượng')
        return {k: n for k, n in kq.items() if n}
    dong = b.get('dong') if isinstance(b.get('dong'), list) else []
    moi = {'total': doc_int(b.get('tong') or cu['total'], 'Tổng tiền'), 'receiver': chuoi(b.get('receiver'), 100), 'phone': chuan_sdt(b.get('phone')), 'address': chuoi(b.get('address'), 500),
           'pay': b.get('pay'), 'note': chuoi(b.get('note')), 'eta': doc_ngay(b.get('eta'), 'Ngày giao dự kiến', False)}
    return any(v != cu[k] for k, v in moi.items()) or mon(d for d in dong if isinstance(d, dict)) != mon(rows(db.execute('SELECT * FROM don_dong WHERE order_id=? AND tang=0', (cu['id'],))))


@route('POST', '/api/don/tao', quyen='don_tao')
def tao_don(x):
    b, db = x.body, x.db
    nguon.chan_tao(db, day=True)
    c = _khach_cua_don(x)
    ma = chuoi(b.get('ma_gui'), 60) or None
    if ma:  # bấm hai lần hoặc mạng chậm gửi lại: trả về đơn đã tạo
        cu = one(db.execute('SELECT * FROM orders WHERE ma_gui=?', (ma,)))
        if cu and cu['customer_id'] != c['id']:
            raise Loi('Lần gửi này đã dùng cho đơn của khách khác. Đóng hộp rồi tạo lại đơn', 409)
        if cu:
            if _khac_lan_truoc(db, cu, b):
                raise Loi(f"Đơn #{cu['id']} đã được tạo ở lần bấm trước. Đóng hộp này rồi sửa ở đơn đó")
            return {'id': cu['id']}
    chan = rules.ly_do_chan_ban(db, c)
    if chan:
        raise Loi('Chưa thể chốt đơn. ' + '. '.join(chan))
    dang = rules.don_dang_di(db, c['id'])
    if dang and b.get('them_don') is not True:
        raise Loi(f"Khách đã có đơn #{dang['id']} {dang['status'].lower()}. Đánh dấu \"Khách muốn đặt thêm đơn nữa\" nếu đúng là đơn mới", 409)

    cd = cai_dat(db)
    dong = hang.doc_dong(db, b.get('dong'), x.co('cd_gia'))
    tam_tinh = sum(d['so_luong'] * d['gia'] for d in dong)
    giam = doc_int(b.get('discount'), 'Tiền giảm')
    if b.get('ship') in (None, ''):
        raise Loi('Nhập phí giao, hoặc chọn miễn phí giao')
    ship = doc_int(b.get('ship'), 'Phí giao', 0, 10**7)
    ud = nguon.tinh_combo(db, dong, ship, b.get('combo')) or san_pham.tinh(db, dong, ship, san_pham.loai_khach(db, c['id']))  # sale đã chọn combo thì không cộng thêm ưu đãi tự động
    van_chuyen = nguon.ten_hang(db, b.get('hang'))
    ship -= ud['ship']
    tam_tinh -= ud['tien']  # từ đây là tiền hàng sau ưu đãi, để tiền hàng - giảm tay + phí giao = tổng ở mọi báo cáo
    if giam > tam_tinh:
        raise Loi('Tiền giảm không được lớn hơn tiền hàng')
    phieu = _kiem_giam(x, c, giam, int(cd['giam_toi_da_sale']))
    tong = tam_tinh - giam + ship
    if b.get('tong') not in (None, '') and doc_int(b['tong'], 'Tổng tiền') != tong:
        raise Loi(f'Giá hoặc ưu đãi vừa thay đổi. Tổng tiền đúng là {tien(tong)}, hãy đọc lại với khách', 409)
    if ud['tang']:
        dong += hang.dong_tang(db, ud['tang'], b.get('qua'))
    nguon.kiem_dong(db, dong)

    nhan = _nguoi_nhan(b)
    if b.get('pay') not in THANH_TOAN:
        raise Loi('Chọn cách thanh toán')
    eta = _eta(b.get('eta'))
    ck = b.get('checklist')
    ck = ck if isinstance(ck, list) else []
    thieu = [ten for i, ten in enumerate(CHECKLIST) if i >= len(ck) or ck[i] is not True]
    if thieu:
        raise Loi('Chưa xác nhận với khách: ' + '; '.join(thieu))

    oid = chen(db, 'orders', dict(
        **_so_moi(db), customer_id=c['id'], user_id=c['owner_id'] or x.user['id'], created_by=x.user['id'],
        subtotal=tam_tinh, discount=giam, ship=ship, total=tong, uu_dai=ud['tien'] + ud['ship'], uu_dai_ct=json.dumps(ud['ds'], ensure_ascii=False) if ud['ds'] else '', **nhan, pay=b['pay'], eta=eta, note=chuoi(b.get('note')), van_chuyen=van_chuyen,
        ma_gui=ma, duyet_boi=phieu['reviewer_id'] if phieu else x.user['id'] if giam and x.co('don_giam') else None, created=bay_gio()))
    if phieu:
        sua(db, 'xin_giam', phieu['id'], dict(status='da_dung'))
    elif giam and x.co('don_giam'):  # quản lý tự giảm thì phiếu đang chờ của khách này không cần duyệt nữa
        db.execute("UPDATE xin_giam SET status='huy' WHERE customer_id=? AND status='cho' AND don_id IS NULL", (c['id'],))
    mo_ta = hang.ghi_dong(db, oid, dong)
    rules.ghi(db, c['id'], x.user['id'], 'don', f'Tạo đơn #{oid}: {mo_ta}. ' + ''.join(f"Ưu đãi {d['ten']}{', giảm ' + tien(d['tien'] + d['ship']) if d['tien'] + d['ship'] else ''}. " for d in ud['ds'])
              + (f'Giảm {tien(giam)}. ' if giam else '')
              + f'Tổng {tien(tong)}, {b["pay"]}' + (f". Gửi {', '.join(t for t in (van_chuyen, chuoi(b.get('dich_vu'), 60)) if t)}, phí giao {tien(ship)}" if van_chuyen else ''), 'Chờ giao')
    hs = {} if c['solution'] else {'solution': mo_ta}
    if b.get('consent') in CONSENT[1:2]:  # khách đồng ý kênh và giờ chăm sóc ngay khi chốt
        hs.update(consent=b['consent'], consent_channel=chuoi(b.get('consent_channel'), 300), consent_time=chuoi(b.get('consent_time'), 300))
    sua(db, 'customers', c['id'], dict(updated=bay_gio(), **hs))
    rules.chot_don(db, c, x.user['id'], oid, eta, doc_int(b.get('task_id'), 'Mã việc') or None)
    nguon.noi_chat(x, b.get('chat_id'), oid)
    nguon.xep_day(db, {'id': oid, 'nguon': ''}, x.user['id'], 'tao')
    return {'id': oid}


def _ngay_nhan(v, o):
    d = doc_ngay(v, 'Ngày khách nhận')
    if not o['created'][:10] <= d <= hom_nay():
        raise Loi('Ngày khách nhận phải từ ngày tạo đơn đến hôm nay')
    return d


@route('POST', '/api/don/trang_thai', quyen='don_tao')
def doi_trang_thai(x):
    b, db, uid = x.body, x.db, x.user['id']
    moi = b.get('status')
    o, c = _lay_don(x, {'Hủy đơn': 'huy', 'Đang giao': 'gui'}.get(moi, 'khac') if isinstance(moi, str) else 'khac')
    if moi not in DON_TT:
        raise Loi('Trạng thái đơn không hợp lệ')
    if b.get('tu_trang_thai') and b['tu_trang_thai'] != o['status']:
        raise Loi(f"Đơn đã được người khác chuyển sang \"{o['status']}\". Tải lại để xem", 409)
    if moi not in BUOC.get(o['status'], ()):
        raise Loi(f'Đơn đang "{o["status"]}", không chuyển sang "{moi}" được')

    if moi in ('Đang giao', 'Giao thành công'):
        don_chan.kiem_giu(db, o['id'])
    if moi == 'Đang giao' and not getattr(x, 'da_gui', False):
        don_chan.qua_cua(db, o['id'], uid)
    d, them = {'status': moi, 'buoc_giao': ''}, ''
    if moi == 'Giao thành công':
        d['delivered'] = _ngay_nhan(b.get('ngay'), o)
        them = f", khách nhận ngày {ngay_vn(d['delivered'])}"
    elif moi in BO:
        d['reason'] = chuoi(b.get('reason'), 500)
        if not d['reason']:
            raise Loi('Nhập lý do ' + ('hủy đơn' if moi == 'Hủy đơn' else 'hoàn hàng'))
        them = f": {d['reason']}"
    if moi != 'Đang giao':
        d['closed_at'] = bay_gio()
    sua(db, 'orders', o['id'], d)
    if moi == 'Đang giao':
        don_xl.ghi(db, o['id'], di_luc=bay_gio())
    sua(db, 'customers', c['id'], dict(updated=bay_gio()))
    rules.ghi(db, c['id'], uid, 'don', f"Đơn #{o['id']}: {o['status']} → {moi}{them}", moi)
    if moi == 'Giao thành công':
        rules.giao_thanh_cong(db, c, o['id'], d['delivered'], uid)
    elif moi == 'Đang giao':
        rules.dat_tu_dong(db, c, rules.tt_tu_don(db, c['id']), uid, f"Đơn #{o['id']}")
    else:
        rules.huy_hoan(db, c, o['id'], moi, uid, f"{moi} #{o['id']}, {d['reason']}")
        if moi == 'Hủy đơn':
            nguon.xep_day(db, o, uid, 'huy')
    return {'ok': True}


@route('POST', '/api/don/sua', quyen='don_tao')
def sua_don(x):
    """Sửa người nhận, địa chỉ, ngày giao khi đơn chưa xong; quản lý sửa ngày nhận của đơn đã giao."""
    b, db = x.body, x.db
    o, c = _lay_don(x, 'sua')
    if o['status'] in ('Chờ giao', 'Đang giao'):
        d = {**_nguoi_nhan({**o, **b}), 'note': chuoi(b.get('note', o['note']))}
        if b.get('eta') and b['eta'] != o['eta']:
            d['eta'] = _eta(b['eta'])
    elif o['status'] == 'Giao thành công' and x.co('don_lui') and b.get('delivered'):
        d = {'delivered': _ngay_nhan(b['delivered'], o)}
    else:
        raise Loi('Đơn đã xong, chỉ quản lý sửa được ngày khách nhận' if not x.co('don_lui') else 'Đơn này không sửa được nữa')
    d = {k: v for k, v in d.items() if v != o[k]}
    if not d:
        return {'ok': True}
    sua(db, 'orders', o['id'], d)
    mo_ta = rules.mo_ta_doi(o, d, TEN_O)
    rules.ghi(db, c['id'], x.user['id'], 'don', f"Sửa đơn #{o['id']}. {mo_ta}", o['status'])
    nhat_ky(db, x.user['id'], 'Sửa đơn', f"#{o['id']}: {mo_ta}", c['id'])
    if 'eta' in d:
        db.execute("UPDATE tasks SET due=? WHERE order_id=? AND kind='giao' AND status='cho'", (d['eta'], o['id']))
    if 'delivered' in d and rules.don_cuoi(db, c['id'])['id'] == o['id']:
        if c['status'] == 'Đến kỳ Resale' and cong_ngay(d['delivered'], quy_trinh.mua_lai()) > hom_nay():
            rules.dat_tu_dong(db, c, rules.tt_tu_don(db, c['id']), x.user['id'], 'Sửa ngày nhận')
        rules.lich_cskh(db, c, o['id'], d['delivered'])
    if d.keys() & {'receiver', 'phone', 'address', 'note'}:  # ngày hẹn giao chỉ CRM có
        nguon.xep_day(db, o, x.user['id'], 'sua')
    return {'ok': True}


# ---------- Sửa món, giá, tiền của đơn chưa gửi ----------
def _mo_sua(x, oid):
    """(đơn, khách, các dòng đang có, vì sao chưa sửa được món và tiền)."""
    db = x.db
    o = one(db.execute('SELECT * FROM orders WHERE id=?', (oid,)))
    if not o:
        raise Loi('Không tìm thấy đơn hàng', 404)
    c = rules.lay_khach(db, o['customer_id'], x.user)
    nguon.chan_sua(db, o, 'sua')
    dong, vi = rows(db.execute('SELECT ma,mau_sac,size,so_luong,gia,tra,tang FROM don_dong WHERE order_id=? ORDER BY id', (oid,))), ''
    if o['status'] != 'Chờ giao':
        vi = f'Đơn đang "{o["status"]}", món và tiền chỉ sửa được khi còn Chờ giao'
    elif o['loai'] != 'Bán' or o['cu']:
        vi = 'Đơn đổi hàng, đơn cũ không sửa món và tiền ở đây được'
    elif not any(not d['tang'] for d in dong) or sum(d['so_luong'] for d in dong) != o['so_luong']:
        vi = 'Đơn có sản phẩm chưa khớp với danh mục của CRM. Khớp sản phẩm ở màn Kết nối, hoặc sửa đơn này ở nơi bán'
    elif any(d['tra'] for d in dong):
        vi = 'Đơn đã có món trả lại, không sửa món và tiền được nữa'
    return o, c, dong, vi


def _dau(o, dong):
    """Khác đi nghĩa là đơn vừa đổi sau khi người dùng mở hộp sửa."""
    return hashlib.sha256(json.dumps([[o[k] for k in ('status', 'subtotal', 'discount', 'ship', 'total', 'pay', 'paid_at', 'uu_dai_ct', *TEN_O) if k in o], [list(d.values()) for d in dong]], ensure_ascii=False).encode()).hexdigest()[:16]


def _dem_ma(dong):
    kq = {}
    for d in dong:
        kq[d['ma']] = kq.get(d['ma'], 0) + d['so_luong']
    return kq


@route('GET', '/api/don/sua_xem', quyen='don_tao')
def sua_xem(x):
    """Đơn đang có, để mở hộp Sửa đơn. vi khác rỗng: chỉ sửa được người nhận, địa chỉ, ngày giao, ghi chú."""
    o, c, dong, vi = _mo_sua(x, doc_int(x.q.get('id'), 'Mã đơn'))
    d = {k: o[k] for k in ('id', 'customer_id', 'status', 'loai', 'cu', 'created', 'receiver', 'phone', 'address', 'eta', 'delivered', 'note', 'hang', 'pay', 'total')}
    don_pos.kem(x.db, [d], x.co('xem_het'), True)
    nguon.kem(x.db, [d])
    if vi:
        return {'id': o['id'], 'vi': vi, 'd': d}
    ct, ma = json.loads(o['uu_dai_ct'] or '[]'), {d['ma'] for d in dong}
    return {'id': o['id'], 'vi': '', 'd': d, 'dau': _dau(o, dong), 'don': {k: o[k] for k in ('receiver', 'phone', 'address', 'eta', 'note', 'pay', 'van_chuyen', 'discount', 'ship', 'total', 'paid_at')},
            'phi': o['ship'] + sum(u['ship'] for u in ct), 'dong': [d for d in dong if not d['tang']], 'qua': [d for d in dong if d['tang']], 'ud': ct,
            'sp': [s for s in hang.danh_muc(x.db, True) if s['ma'] in ma], 'khoa_tra': nguon.tra_o_ngoai(x.db, o)}


@route('POST', '/api/don/sua_hang', quyen='don_tao')
def sua_hang(x):
    """Sửa món, số lượng, giá, giảm giá, phí giao, cách thanh toán, người nhận của đơn còn Chờ giao. Tiền do máy chủ tính, cùng luật với lúc lên đơn.
    giu_ud: món không đổi số lượng thì giữ nguyên ưu đãi đã báo khách, kể cả khi chương trình đã hết."""
    b, db, uid = x.body, x.db, x.user['id']
    o, c, cu, vi = _mo_sua(x, doc_int(b.get('id'), 'Mã đơn'))
    if vi:
        raise Loi(vi)
    if b.get('dau') != _dau(o, cu):
        raise Loi('Đơn vừa được đổi sau khi bạn mở. Đóng hộp này rồi mở lại để sửa trên bản mới', 409)
    ban_cu, qua_cu, ct = [d for d in cu if not d['tang']], [d for d in cu if d['tang']], json.loads(o['uu_dai_ct'] or '[]')
    dong = hang.doc_dong(db, b.get('dong'), x.co('cd_gia'), ban_cu, x.co('don_giam'))
    tam_tinh, giam = sum(d['so_luong'] * d['gia'] for d in dong), doc_int(b.get('discount'), 'Tiền giảm')
    if b.get('ship') in (None, ''):
        raise Loi('Nhập phí giao, hoặc chọn miễn phí giao')
    ship = doc_int(b.get('ship'), 'Phí giao', 0, 10**7)
    if b.get('giu_ud') is True and _dem_ma(dong) == _dem_ma(ban_cu):
        mien = sum(u['ship'] for u in ct)
        mien = 0 if not mien else ship if not o['ship'] else min(mien, ship)
        dau_mien = next((i for i, u in enumerate(ct) if u['ship']), None)
        ud = {'tien': sum(u['tien'] for u in ct), 'ship': mien, 'ds': [{**u, 'ship': mien if i == dau_mien else 0} for i, u in enumerate(ct)]}
        qua = [] if b.get('giu_qua') is False and not any(u['tang'] for u in ct) else qua_cu
    else:
        gia = {s['ma']: s['gia'] for s in hang.danh_muc(db, True)}
        ud = nguon.tinh_combo(db, dong, ship, b.get('combo')) or san_pham.tinh(db, [{**d, 'gia': gia[d['ma']]} for d in dong], ship, san_pham.loai_khach(db, c['id'], o['id']))
        qua = hang.dong_tang(db, ud['tang'], b.get('qua')) + (qua_cu if b.get('giu_qua') is not False and not any(u['tang'] for u in ct) else [])
    if ud['tien'] > tam_tinh:
        raise Loi('Ưu đãi lớn hơn tiền hàng. Sửa lại giá hoặc bỏ combo')
    ship -= ud['ship']
    tam_tinh -= ud['tien']
    if giam > tam_tinh:
        raise Loi('Tiền giảm không được lớn hơn tiền hàng')
    phieu = _kiem_giam(x, c, giam, int(cai_dat(db)['giam_toi_da_sale']), o)
    tong = tam_tinh - giam + ship
    if b.get('tong') not in (None, '') and doc_int(b['tong'], 'Tổng tiền') != tong:
        raise Loi(f'Giá hoặc ưu đãi vừa thay đổi. Tổng tiền đúng là {tien(tong)}, hãy xem lại rồi lưu', 409)
    pay = b.get('pay')
    if pay != o['pay']:
        if pay not in THANH_TOAN:
            raise Loi('Chọn cách thanh toán')
        if nguon.tra_o_ngoai(db, o):
            raise Loi('Đơn này lên từ nơi bán. Khách đã chuyển khoản thì ghi tiền ở nơi bán, CRM tự cập nhật')
    if o['paid_at'] and (tong != o['total'] or pay != o['pay']):
        raise Loi(f"Đơn đã ghi thu {tien(o['total'])}. Bỏ ghi nhận thu tiền trước rồi sửa tổng tiền, cách thanh toán")
    dong += qua
    d = {**_nguoi_nhan(b), 'note': chuoi(b.get('note')), 'eta': o['eta'] if b.get('eta') == o['eta'] else _eta(b.get('eta')), 'subtotal': tam_tinh, 'discount': giam, 'ship': ship, 'total': tong, 'pay': pay,
         'uu_dai': ud['tien'] + ud['ship'], 'uu_dai_ct': json.dumps(ud['ds'], ensure_ascii=False) if ud['ds'] else '',
         'duyet_boi': phieu['reviewer_id'] if phieu else None if not giam else o['duyet_boi'] if giam <= o['discount'] else uid if x.co('don_giam') else None}
    if b.get('hang'):
        d['van_chuyen'] = nguon.ten_hang(db, b['hang'])
    if ud['ds'] == ct:
        d['uu_dai_ct'] = o['uu_dai_ct']
    d = {k: v for k, v in d.items() if v != o[k]}
    khoa = lambda ds: sorted((s['ma'], s['mau_sac'] or '', s['size'] or '', s['gia'], s.get('tang') or 0, s['so_luong']) for s in ds)
    doi_mon = khoa(dong) != khoa(cu)
    if not d and not doi_mon:
        return {'id': o['id'], 'doi': False}
    if doi_mon:
        nguon.kiem_dong(db, dong)
        moi = hang.ghi_dong(db, o['id'], dong)
    if d:
        sua(db, 'orders', o['id'], d)
    if phieu:
        sua(db, 'xin_giam', phieu['id'], dict(status='da_dung'))
    elif giam > o['discount'] and x.co('don_giam'):
        db.execute("UPDATE xin_giam SET status='huy' WHERE customer_id=? AND status='cho' AND don_id IS NULL", (c['id'],))
    gia_chu = lambda ds: ', '.join(f"{hang.mo_ta([s], ten)} giá {tien(s['gia'])}" for s in ds if not s.get('tang'))
    ten, ghi = hang.ten_sp(db), {k: tien(v) if k in ('subtotal', 'discount', 'ship', 'total') else v for k, v in d.items() if k in TEN_O}
    cu_chu = {k: tien(o[k]) if k in ('subtotal', 'discount', 'ship', 'total') else o[k] for k in ghi}
    if doi_mon:
        cu_chu['hang'], ghi['hang'] = (o['hang'], moi) if o['hang'] != moi else (gia_chu(cu), gia_chu(dong))
    mo_ta = rules.mo_ta_doi(cu_chu, ghi, TEN_O)
    rules.ghi(db, c['id'], uid, 'don', f"Sửa đơn #{o['id']}. {mo_ta}", o['status'])
    nhat_ky(db, uid, 'Sửa đơn', f"#{o['id']}: {mo_ta}", c['id'])
    if 'eta' in d:
        db.execute("UPDATE tasks SET due=? WHERE order_id=? AND kind='giao' AND status='cho'", (d['eta'], o['id']))
    sua(db, 'customers', c['id'], dict(updated=bay_gio()))
    doi_tien = doi_mon or bool(d.keys() & {'subtotal', 'discount', 'ship', 'total'})
    if doi_tien:
        du_an.luat().sau_don(db, c['id'])
    if doi_tien or d.keys() & {'receiver', 'phone', 'address', 'note', 'pay'}:
        nguon.xep_day(db, o, uid, 'sua', cu if doi_tien else None)
    return {'id': o['id'], 'doi': True, 'tong': tong}


@route('POST', '/api/don/lui', quyen='don_lui')
def lui(x):
    """Bấm nhầm bước: quản lý đưa đơn về bước trước, có ghi lý do."""
    o, c = _lay_don(x)
    ve, ly_do = LUI.get(o['status']), chuoi(x.body.get('ly_do'), 500)
    if x.body.get('tu_trang_thai') and x.body['tu_trang_thai'] != o['status']:
        raise Loi(f"Đơn đã được người khác chuyển sang \"{o['status']}\". Tải lại để xem", 409)
    if not ve:
        raise Loi('Đơn đang ở bước đầu tiên')
    if not ly_do:
        raise Loi('Ghi lý do sửa lại đơn')
    sua(x.db, 'orders', o['id'], dict(status=ve, delivered='', reason='', closed_at='', buoc_giao=''))
    if ve == 'Chờ giao':
        don_xl.ghi(x.db, o['id'], di_luc='')
    rules.ghi(x.db, c['id'], x.user['id'], 'don', f"Sửa lại đơn #{o['id']}: {o['status']} → {ve}: {ly_do}", ve)
    nhat_ky(x.db, x.user['id'], 'Sửa bước đơn', f"#{o['id']}: {o['status']} → {ve}. {ly_do}", c['id'])
    rules.lui_don(x.db, c, o, ve, x.user['id'], ly_do)
    return {'ok': True}


@route('POST', '/api/don/thu_tien', quyen='don_tao')
def thu_tien(x):
    da = x.body.get('da_thu') is not False
    o, c = _lay_don(x, 'thu' if da else 'bo_thu')
    if o['status'] in BO and da:
        raise Loi('Đơn đã hủy hoặc hoàn, không ghi nhận thu tiền')
    if not da and not x.co('don_lui'):
        raise Loi('Chỉ quản lý được bỏ ghi nhận đã thu tiền', 403)
    if bool(o['paid_at']) != da:
        sua(x.db, 'orders', o['id'], dict(paid_at=bay_gio() if da else ''))
        rules.ghi(x.db, c['id'], x.user['id'], 'don', f"Đơn #{o['id']}: " + (f"đã thu {tien(o['total'])}" if da else 'bỏ ghi nhận đã thu tiền'), o['status'])
        nhat_ky(x.db, x.user['id'], 'Thu tiền', f"#{o['id']}: {'đã thu' if da else 'bỏ ghi nhận'}", c['id'])
        nguon.xep_day(x.db, o, x.user['id'], 'sua')
    return {'ok': True}


# ---------- Xin duyệt giảm giá ----------
@route('POST', '/api/giam/xin', quyen='don_tao')
def xin(x):
    c = rules.lay_khach(x.db, doc_int(x.body.get('customer_id'), 'Khách'), x.user)
    giam, ly_do = doc_int(x.body.get('discount'), 'Tiền giảm', 1000), chuoi(x.body.get('ly_do'), 500)
    if not ly_do:
        raise Loi('Ghi lý do xin giảm giá')
    x.db.execute("UPDATE xin_giam SET status='huy' WHERE customer_id=? AND status='cho' AND don_id IS NULL", (c['id'],))
    gid = chen(x.db, 'xin_giam', dict(customer_id=c['id'], user_id=x.user['id'], discount=giam, ly_do=ly_do, created=bay_gio()))
    rules.ghi(x.db, c['id'], x.user['id'], 'don', f'Xin duyệt giảm {tien(giam)}: {ly_do}', 'Chờ duyệt')
    return {'id': gid}


@route('GET', '/api/giam', quyen=('don_tao', 'don_giam'))
def xem_giam(x):
    """Phiếu của một khách để sale biết đã được duyệt chưa: đang chờ, rồi tới đã duyệt chưa dùng, rồi tới phiếu mới nhất.
    Không nói khách nào thì là mọi phiếu đang chờ của khách mình được mở, cho người có quyền duyệt."""
    if not x.q.get('customer_id'):
        if not x.co('don_giam'):
            raise Loi('Bạn không có quyền duyệt giảm giá', 403)
        return {'ds': [{k: v for k, v in g.items() if k not in ('user_id', 'status', 'phone')} for g in phieu_giam.cho(x)]}
    c = rules.lay_khach(x.db, doc_int(x.q.get('customer_id'), 'Khách'), x.user)
    return {'phieu': one(x.db.execute("SELECT * FROM xin_giam WHERE customer_id=? AND don_id IS NULL AND status<>'huy' ORDER BY status='cho' DESC, status='duyet' DESC, id DESC LIMIT 1", (c['id'],)))}


@route('POST', '/api/giam/duyet', quyen='don_giam')
def duyet(x):
    g = phieu_giam.lay_cho(x, doc_int(x.body.get('id'), 'Mã phiếu'))
    ok = x.body.get('ok') is True
    kq, viec = 'Đồng ý' if ok else 'Không đồng ý', 'giảm'
    if g['don_id']:  # đơn đổi hàng thu thiếu đang giữ
        phieu_giam.duyet_don(x.db, g, x.user['id'], ok)
        viec = f"đơn đổi #{g['don_id']} thu thiếu"
        if ok:
            don_chan.tha_giu(x.db, g['don_id'])
    else:
        sua(x.db, 'xin_giam', g['id'], dict(status='duyet' if ok else 'tu_choi', reviewer_id=x.user['id'], decided_at=bay_gio()))
    rules.ghi(x.db, g['customer_id'], x.user['id'], 'don', f"{kq} {viec} {tien(g['discount'])}", kq)
    nhat_ky(x.db, x.user['id'], 'Duyệt giảm giá', f"{kq} {viec + ' ' if g['don_id'] else ''}{tien(g['discount'])}", g['customer_id'])
    return {'ok': True}


from . import api_don_loat, api_don_xl, api_don_chan, api_don_no, api_xuat  # noqa: E402,F401  xử lý hàng loạt, xuất tệp, dùng lại các hàm ở trên
