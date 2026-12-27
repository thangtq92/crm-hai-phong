"""API đơn hàng. Mỗi đơn có nhiều dòng sản phẩm (don_dong). Giá và tổng tiền luôn do máy chủ tính. Đơn tính doanh thu cho người phụ trách khách (user_id)."""
import copy
import hashlib
import json

from . import don_pos, don_xl, du_an, hang, muc_don, nguon, quy_trinh, rules, san_pham
from .api_khach import CONSENT, _kiem_so, luu as luu_khach
from .core import (CHECKLIST, DON_TT, Loi, bay_gio, cai_dat, chen, chuan_sdt, chuoi, cong_ngay, dk_tim, doc_int, doc_ngay, hom_nay,
                   ngay_vn, nhat_ky, nho, one, route, rows, sua, tien)
from .doanh_so import CON_HIEU_LUC, DON, MUA, TINH, TRONG, nhap

THANH_TOAN = ('COD', 'Chuyển khoản')
BO = ('Hủy đơn', 'Hoàn hàng')
BUOC = {'Chờ giao': ('Đang giao', 'Giao thành công', 'Hủy đơn'),
        'Đang giao': ('Giao thành công', 'Hủy đơn', 'Hoàn hàng'),
        'Giao thành công': ('Hoàn hàng',)}
LUI = {'Đang giao': 'Chờ giao', 'Giao thành công': 'Đang giao', 'Hủy đơn': 'Chờ giao', 'Hoàn hàng': 'Đang giao'}
ETA_TOI_DA = 60  # ngày
# Đáng lẽ đã có tiền mà chưa ghi nhận: chuyển khoản chưa vào, hoặc COD đã giao mà chưa thu về
CHUA_THU = "o.paid_at='' AND o.cu=0 AND o.status NOT IN('Hủy đơn','Hoàn hàng') AND (o.pay='Chuyển khoản' OR o.status='Giao thành công')"
TRE = "o.status IN('Chờ giao','Đang giao') AND o.eta<?"  # quá ngày hẹn giao mà chưa xong
LOC = {'': '1', 'tre': f'({TRE})', 'chua_thu': f'({CHUA_THU})'}
LOC_POS = {'giao_vuong': don_pos.GIAO_VUONG, 'so_hoan': don_pos.SO_HOAN, 'de_so': don_pos.CHUA_LEN, **don_pos.LOC_BUOC}  # chỉ dự án nối POS Cake
TEN_O = {'receiver': 'Người nhận', 'phone': 'SĐT nhận', 'address': 'Địa chỉ', 'eta': 'Ngày giao dự kiến', 'note': 'Ghi chú', 'delivered': 'Ngày nhận',
         'hang': 'Sản phẩm', 'subtotal': 'Tiền hàng', 'discount': 'Giảm giá', 'ship': 'Phí giao', 'total': 'Tổng tiền', 'pay': 'Thanh toán', 'van_chuyen': 'Hãng vận chuyển'}


def _can_lam(db, dk, a):
    """Đơn cần xử lý ở mọi ngày: chờ giao, trễ hẹn, chưa thu tiền."""
    noi = ' JOIN customers c ON c.id=o.customer_id' if any('c.' in d for d in dk) else ''
    kq = one(db.execute(f"""SELECT COALESCE(SUM(o.status='Chờ giao'),0) cho_giao, COALESCE(SUM({TRE}),0) tre, COALESCE(SUM({CHUA_THU}),0) chua_thu,
        COALESCE(SUM(CASE WHEN {CHUA_THU} THEN o.total ELSE 0 END),0) tien_chua_thu FROM orders o{noi}
        WHERE {' AND '.join(dk)} AND (o.paid_at='' OR o.status IN('Chờ giao','Đang giao'))""", [hom_nay(), *a]))
    if don_pos.co():  # dò từng đơn nên chỉ dò đơn chưa xong
        kq.update(one(db.execute(f"""SELECT COALESCE(SUM({don_pos.GIAO_VUONG}),0) giao_vuong, COALESCE(SUM({don_pos.SO_HOAN}),0) so_hoan FROM orders o{noi}
            WHERE {' AND '.join(dk)} AND o.status IN('Chờ giao','Đang giao')""", a)), buoc=don_pos.dem_buoc(db, dk, a))
    kq['rui_ro'] = don_xl.dem_rui_ro(db, dk, a)
    return kq


def _hinh(db, dk, a):
    """Số cho phần hình đầu màn, mọi ngày, cùng phạm vi với danh sách. ngay: tiền, đơn của 14 ngày gần nhất, đủ cả ngày trống. ket: đơn chưa xong đang ở chặng nào, bao nhiêu trễ hẹn."""
    noi = f"FROM orders o{' JOIN customers c ON c.id=o.customer_id' if any('c.' in d for d in dk) else ''} WHERE {' AND '.join(dk)}"
    dau = cong_ngay(hom_nay(), -13)
    ban = {r[0]: r for r in db.execute(f"SELECT substr(o.created,1,10), COALESCE(SUM(CASE WHEN {DON} THEN o.total END),0), COALESCE(SUM({MUA}),0) {noi} AND o.created>=? AND o.created<? GROUP BY 1", [*a, dau, cong_ngay(hom_nay(), 1)])}
    ket = {r[0]: r for r in db.execute(f"SELECT {muc_don.case()}, COUNT(*), SUM({TRE}) {noi} AND o.status IN('Chờ giao','Đang giao') GROUP BY 1", [hom_nay(), *a])}
    return {'ngay': [{'ngay': n, 'tien': ban[n][1] if n in ban else 0, 'so': ban[n][2] if n in ban else 0} for n in (cong_ngay(dau, i) for i in range(14))],
            'ket': [{'muc': m, 'so': ket[m][1] if m in ket else 0, 'tre': ket[m][2] if m in ket else 0} for m in muc_don.CHUA_XONG]}


def _kem_anh(db, dong):
    """Gắn ảnh đại diện sản phẩm vào từng dòng đơn, kể cả mã đã ngừng bán."""
    ma = list({s['ma'] for s in dong})
    anh = {r['ma']: json.loads(r['anh'] or '[]')[:1] for r in db.execute(
        'SELECT ma,anh FROM san_pham WHERE ma IN(SELECT value FROM json_each(?))', (json.dumps(ma),))} if ma else {}
    for s in dong:
        s['anh'] = anh.get(s['ma'], [])


@route('GET', '/api/don', quyen='don', nho_ca=True)
def ds_don(x):
    dk, a = ['1=1'], []
    if not x.co('xem_het'):
        dk.append('c.owner_id=?')
        a.append(x.user['id'])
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
    dk_viec = [*dk, f'NOT {nhap()}'] if don_pos.co() and not khach else dk  # khách mới để lại số chưa phải đơn cần giao, đã có tab riêng
    can_lam = nho(x.db, 'don_can_lam', (hom_nay(), *dk_viec, *a), lambda: _can_lam(x.db, dk_viec, a), 4)  # trước khi lọc ngày: đơn cần xử lý không được khuất vì đang xem hôm nay
    hinh = nho(x.db, 'don_hinh', (hom_nay(), *dk_viec, *a), lambda: _hinh(x.db, dk_viec, a), 4) if x.q.get('hinh') == '1' else None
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
    loc_them = don_xl.doc_loc(x.q)
    dang_de_so = x.q.get('loc') == 'de_so'
    pl, loc_moi = None, None
    if loc_them or not x.q.get('chi_id'):
        pl = nho(x.db, 'don_phan_loai', (*dk, *a), lambda: don_xl.phan_loai(x.db, dk, a), 3)
        # Đếm đúng những đơn bấm vào sẽ thấy: lượt khách để lại số đứng tab riêng (xem tach bên dưới)
        loc_moi = don_xl.dem(p for p in pl.values() if khach or x.q.get('q') or not don_pos.co() or p['de_so'] == dang_de_so)
    if loc_them:
        a, dk = [json.dumps([i for i, p in pl.items() if don_xl.khop(p, loc_them)])], ['o.id IN(SELECT value FROM json_each(?))']
    if x.q.get('q'):  # tìm chữ tốn công: dò một lần, rồi đếm và lấy trang trên kết quả
        tim, t = dk_tim(x.q['q'], ('c.name', 'o.receiver'), ('c.phone', 'o.phone'), 'o.id')
        if du_an.D['ket_noi']:  # nhân viên quen gọi đơn bằng mã ở nơi bán, mã vận đơn
            tim, t = f'({tim} OR o.ma_ngoai=? OR (o.ma_vd<>\'\' AND o.ma_vd=?))', [*t, *[chuoi(x.q['q'], 60).lstrip('#')] * 2]
        a = [json.dumps([r[0] for r in x.db.execute(f"SELECT o.id FROM orders o JOIN customers c ON c.id=o.customer_id WHERE {' AND '.join([*dk, tim])}", [*a, *t])])]
        dk = ['o.id IN(SELECT value FROM json_each(?))']
    loc, tt = x.q.get('loc') or '', x.q.get('status') or ''
    cac_loc = {**LOC, **LOC_POS} if don_pos.co() else LOC
    if loc not in cac_loc:
        raise Loi('Bộ lọc đơn không hợp lệ')
    if tt and tt not in DON_TT and tt not in muc_don.MUC:
        raise Loi('Trạng thái đơn không hợp lệ')
    ma_muc = muc_don.case()
    dk_tt = '' if not tt else 'AND o.status=?' if tt in DON_TT else f"AND o.status='{muc_don.MUC[tt]}' AND {ma_muc}=?"
    nay, tu_bang = hom_nay(), f"FROM orders o JOIN customers c ON c.id=o.customer_id WHERE {' AND '.join(dk)}"
    # Đơn nào cũng có khách, nên chỉ nối bảng khách khi điều kiện cần tới
    dem_bang = tu_bang if any('c.' in d for d in dk) else f"FROM orders o WHERE {' AND '.join(dk)}"
    dk_loc, a_loc = cac_loc[loc], [nay] * cac_loc[loc].count('?')
    # Lượt khách để lại số đứng tab riêng; tìm chữ hay xem đơn của một khách thì vẫn thấy hết
    tach = don_pos.co() and not x.q.get('q') and not khach
    dk_tab = '1' if loc == 'de_so' else dk_loc
    if tach:
        dk_tab = f'({dk_tab} AND NOT {don_pos.CHUA_LEN})'
        dk_loc = dk_loc if loc == 'de_so' else dk_tab

    # Tab trạng thái đếm theo mọi điều kiện trừ chính trạng thái; số trễ hẹn và chưa thu theo mọi điều kiện trừ chính hai bộ lọc đó
    dem, muc, tong_tt, tien_loc = dict.fromkeys(DON_TT, 0), dict.fromkeys(muc_don.MUC, 0), 0, 0
    tre = chua_thu = tien_chua_thu = 0
    de_so, that = dict.fromkeys(DON_TT, 0), f' AND NOT {don_pos.CHUA_LEN}' if tach else ''
    lenh, ts = f"""SELECT o.status, {ma_muc} muc, SUM({dk_tab}) n, {f'SUM({don_pos.CHUA_LEN})' if tach or loc == 'de_so' else '0'} ds, SUM(CASE WHEN {dk_tab} THEN o.total ELSE 0 END) t, SUM({TRE}{that}) tre, SUM({CHUA_THU}) ct,
              SUM(CASE WHEN {CHUA_THU} THEN o.total ELSE 0 END) tct {dem_bang} GROUP BY 1,2""", [*a_loc, *a_loc, nay, *a]
    for r in nho(x.db, 'don_tab', (lenh, *ts), lambda: x.db.execute(lenh, ts).fetchall(), 8):
        dem[r['status']] += r['n']
        muc[r['muc']] += r['n']
        de_so[r['status']] += r['ds']
        if not tt or tt in (r['status'], r['muc']):
            tong_tt += r['ds'] if loc == 'de_so' else r['n']
            tien_loc += r['t'] if r['status'] not in BO else 0
            tre, chua_thu, tien_chua_thu = tre + r['tre'], chua_thu + r['ct'], tien_chua_thu + r['tct']
    if x.q.get('chi_id'):  # chọn mọi đơn đang lọc để xử lý hàng loạt
        return {'ds': rows(x.db.execute(f"SELECT o.id,o.status {tu_bang} AND {dk_loc} {dk_tt} ORDER BY o.created DESC, o.id DESC LIMIT 500",
                                        [*a, *a_loc, *([tt] if tt else [])]))}
    # Phần được tính doanh thu trong các đơn đang xem, cùng định nghĩa với Dashboard: số đơn và tiền luôn đi thành cặp
    lenh2, ts2 = f"""SELECT COALESCE(SUM({MUA}),0) so_don, COALESCE(SUM(CASE WHEN {DON} THEN o.total END),0) doanh_thu, COALESCE(SUM({DON} AND o.loai<>'Bán'),0) doi,
        COALESCE(SUM({TINH} AND o.loai='Bán' AND o.status='Hủy đơn'),0) huy, COALESCE(SUM({TINH} AND o.loai='Bán' AND o.status='Hoàn hàng'),0) hoan,
        COALESCE(SUM(NOT {TRONG} AND o.{CON_HIEU_LUC} AND NOT {nhap()}),0) cu, COALESCE(SUM(CASE WHEN NOT {TRONG} AND o.{CON_HIEU_LUC} THEN o.total END),0) tien_cu
        {dem_bang} AND {dk_loc} {dk_tt}""", [*a, *a_loc, *([tt] if tt else [])]
    tinh = nho(x.db, 'don_tinh', (lenh2, *ts2), lambda: one(x.db.execute(lenh2, ts2)), 8)
    tong = tong_tt

    moi = min(doc_int(x.q.get('moi_trang') or 50, 'Số dòng', 1), 200)
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))  # quá trang cuối thì về trang cuối
    xep, a_loc_tt = x.q.get('xep') or '', [*a_loc, *([tt] if tt else [])]
    if xep and tong:  # xếp theo cột: tính thứ tự trên mọi đơn đang lọc rồi mới cắt trang
        ids = [r[0] for r in x.db.execute(f"SELECT o.id {dem_bang} AND {dk_loc} {dk_tt}", [*a, *a_loc_tt])]
        ids = don_xl.sap_xep(x.db, ids, xep, x.q.get('giam') != '0', pl)[(trang - 1) * moi:trang * moi]
        tu_bang, a, dk_loc, a_loc_tt = 'FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.id IN(SELECT value FROM json_each(?))', [json.dumps(ids)], '1', []
    ds = rows(x.db.execute(
        f"""SELECT o.*, {ma_muc} muc, c.name, c.dnc, c.anh, c.xung_ho, (SELECT name FROM users u WHERE u.id=o.user_id) user_name,
          (SELECT name FROM users u WHERE u.id=o.created_by) nguoi_tao {tu_bang} AND {dk_loc}
        {dk_tt if not xep else ''} ORDER BY {'o.eta, o.id' if loc == 'tre' else 'o.created DESC, o.id DESC'} LIMIT ? OFFSET ?""",
        [*a, *a_loc_tt, moi, 0 if xep else (trang - 1) * moi])) if tong else []
    if xep:
        ds.sort(key=lambda d: ids.index(d['id']))
    hang.kem_dong(x.db, ds)
    _kem_anh(x.db, [s for d in ds for s in d['dong']])
    don_pos.kem(x.db, ds, x.co('xem_het'))
    nguon.kem(x.db, ds)
    don_xl.kem(x.db, ds, pl)
    return {'ds': ds, 'loc_moi': loc_moi, 'tong': tong, 'trang': trang, 'tien': 0 if loc == 'de_so' else tien_loc, 'dem': dem, 'muc': muc, 'tinh': tinh,
            'tre': tre, 'chua_thu': chua_thu, 'tien_chua_thu': tien_chua_thu, 'khach': khach, 'can_lam': can_lam, **({'hinh': hinh} if hinh else {}), **({'de_so': sum(de_so.values())} if tach or loc == 'de_so' else {})}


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
    return {'dong': dong, 'muc': x.db.execute(f'SELECT {muc_don.case()} FROM orders o WHERE o.id=?', (o['id'],)).fetchone()[0], **{k: o[k] for k in don_xl.COT_KEM}, **{k: o[k] for k in ('day', 'di') if k in o}, **({'pos': o['pos'], 'note': o['note'], 'lich_mua': don_pos.lich_mua(x.db, o['customer_id']), 'nhan_hoan': don_pos.nhan_hoan(x.db, c['phone'], c['id'])} if 'pos' in o else {}),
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
    p = one(x.db.execute("SELECT * FROM xin_giam WHERE customer_id=? AND status='duyet' AND discount>=? ORDER BY discount,id LIMIT 1", (c['id'], giam)))
    if not p:
        raise Loi(f'Bạn được giảm tối đa {tien(toi_da)} mỗi khách một ngày. Bấm "Xin duyệt giảm giá" để quản lý duyệt mức này')
    return p


@route('GET', '/api/don/len', quyen='don_tao')
def de_len_don(x):
    """Cho màn Lên đơn: khách khớp số hoặc tên (kèm địa chỉ, đơn gần nhất), câu báo nếu số không thêm mới được, và mã bán chạy 90 ngày."""
    q, het = chuoi(x.q.get('q'), 100), x.co('xem_het')
    tim, a = dk_tim(q, ('c.name',), ('c.phone',))
    ds = rows(x.db.execute(f"""SELECT c.id,c.name,c.phone,c.xung_ho,c.anh,c.status,c.dnc,o.id don_id,o.hang,o.address,o.created don_ngay,o.total
        FROM (SELECT * FROM customers c WHERE {tim}{'' if het else ' AND c.owner_id=?'} ORDER BY c.updated DESC LIMIT 8) c
        LEFT JOIN orders o ON o.id=(SELECT MAX(id) FROM orders WHERE customer_id=c.id AND loai<>'Đổi') ORDER BY c.updated DESC""", [*a, *([] if het else [x.user['id']])]))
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


def _so_moi(db):
    """Đơn mới không lấy lại số của đơn đã xóa."""
    r = db.execute("SELECT value FROM settings WHERE key='don_so_xoa'").fetchone()
    return {'id': max(int(r[0]), db.execute('SELECT COALESCE(MAX(id),0) FROM orders').fetchone()[0]) + 1} if r else {}


@route('POST', '/api/don/tao', quyen='don_tao')
def tao_don(x):
    b, db = x.body, x.db
    nguon.chan_tao(db, day=True)
    c = _khach_cua_don(x)
    ma = chuoi(b.get('ma_gui'), 60) or None
    if ma:  # bấm hai lần hoặc mạng chậm gửi lại: trả về đơn đã tạo
        cu = one(db.execute('SELECT id,customer_id,total,address,pay FROM orders WHERE ma_gui=?', (ma,)))
        if cu and cu['customer_id'] != c['id']:
            raise Loi('Lần gửi này đã dùng cho đơn của khách khác. Đóng hộp rồi tạo lại đơn', 409)
        if cu:
            if (doc_int(b.get('tong') or cu['total'], 'Tổng tiền'), chuoi(b.get('address')), b.get('pay')) != (cu['total'], cu['address'], cu['pay']):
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
        db.execute("UPDATE xin_giam SET status='huy' WHERE customer_id=? AND status='cho'", (c['id'],))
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


def _lay_don(x, viec='khac'):
    """viec: xem nguon.chan_sua."""
    o = one(x.db.execute('SELECT * FROM orders WHERE id=?', (doc_int(x.body.get('id'), 'Mã đơn'),)))
    if not o:
        raise Loi('Không tìm thấy đơn hàng', 404)
    c = rules.lay_khach(x.db, o['customer_id'], x.user)
    nguon.chan_sua(x.db, o, viec)
    return o, c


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
        db.execute("UPDATE xin_giam SET status='huy' WHERE customer_id=? AND status='cho'", (c['id'],))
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
    x.db.execute("UPDATE xin_giam SET status='huy' WHERE customer_id=? AND status='cho'", (c['id'],))
    gid = chen(x.db, 'xin_giam', dict(customer_id=c['id'], user_id=x.user['id'], discount=giam, ly_do=ly_do, created=bay_gio()))
    rules.ghi(x.db, c['id'], x.user['id'], 'don', f'Xin duyệt giảm {tien(giam)}: {ly_do}', 'Chờ duyệt')
    return {'id': gid}


@route('GET', '/api/giam', quyen=('don_tao', 'don_giam'))
def phieu_giam(x):
    """Phiếu của một khách để sale biết đã được duyệt chưa: đang chờ, rồi tới đã duyệt chưa dùng, rồi tới phiếu mới nhất.
    Không nói khách nào thì là mọi phiếu đang chờ, cho người có quyền duyệt."""
    if not x.q.get('customer_id'):
        if not x.co('don_giam'):
            raise Loi('Bạn không có quyền duyệt giảm giá', 403)
        return {'ds': rows(x.db.execute("""SELECT g.id,g.customer_id,g.discount,g.ly_do,g.created,c.name,u.name user_name,
            (SELECT COUNT(*) FROM orders o WHERE o.customer_id=c.id AND o.status='Giao thành công' AND o.loai='Bán') so_don
            FROM xin_giam g JOIN customers c ON c.id=g.customer_id LEFT JOIN users u ON u.id=g.user_id WHERE g.status='cho' ORDER BY g.id"""))}
    c = rules.lay_khach(x.db, doc_int(x.q.get('customer_id'), 'Khách'), x.user)
    return {'phieu': one(x.db.execute("SELECT * FROM xin_giam WHERE customer_id=? AND status<>'huy' ORDER BY status='cho' DESC, status='duyet' DESC, id DESC LIMIT 1", (c['id'],)))}


@route('POST', '/api/giam/duyet', quyen='don_giam')
def duyet(x):
    g = one(x.db.execute('SELECT * FROM xin_giam WHERE id=?', (doc_int(x.body.get('id'), 'Mã phiếu'),)))
    if not g or g['status'] != 'cho':
        raise Loi('Phiếu này đã được xử lý', 409)
    ok = x.body.get('ok') is True
    sua(x.db, 'xin_giam', g['id'], dict(status='duyet' if ok else 'tu_choi', reviewer_id=x.user['id'], decided_at=bay_gio()))
    kq = 'Đồng ý' if ok else 'Không đồng ý'
    rules.ghi(x.db, g['customer_id'], x.user['id'], 'don', f"{kq} giảm {tien(g['discount'])}", kq)
    nhat_ky(x.db, x.user['id'], 'Duyệt giảm giá', f"{kq} {tien(g['discount'])}", g['customer_id'])
    return {'ok': True}


from . import api_don_loat, api_don_xl  # noqa: E402,F401  xử lý hàng loạt, dùng lại các hàm ở trên
