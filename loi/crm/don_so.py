"""Sổ đơn: mỗi đơn một dòng gọn, trỏ tới một nhóm nhãn. Đơn cùng trạng thái, mục, kênh, Page, thẻ, hạng khách... thì chung một nhóm.

Màn Đơn hàng cộng theo nhóm trong một câu SQL, rồi mọi số đếm, mọi bộ lọc đều lấy từ các nhóm đó. Nhãn do don_xl.phan_loai tính, sổ chỉ giữ lại.
don_so.han là ngày hẹn giao của đơn chưa xong, NULL khi đơn đã xong: trễ hẹn = han trước hôm nay."""
import json
from collections import Counter

from . import core, don_pos, don_xl, hang, muc_don, san_so
from .core import cong_ngay, hom_nay, nho
from .doanh_so import CHO_XN, CHUA_LEN, CON_HIEU_LUC, LA_CHO_RIENG, TINH, TRONG, nhap  # noqa: F401
from .nguon import pancake as pc

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS don_nhom(id INTEGER PRIMARY KEY, khoa TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS don_so(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, user_id INTEGER, cua_hang TEXT, created TEXT NOT NULL, han TEXT, total INTEGER NOT NULL,
  nhom INTEGER NOT NULL, di TEXT, cod INTEGER, so_don INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS ds_moi ON don_so(created, id, nhom, han, total, user_id, customer_id);
CREATE INDEX IF NOT EXISTS ds_nhom ON don_so(nhom, han, total);
CREATE INDEX IF NOT EXISTS ds_khach ON don_so(customer_id, nhom, han, total, created);
CREATE INDEX IF NOT EXISTS ds_di ON don_so(di) WHERE di IS NOT NULL;
"""
BO = ('Hủy đơn', 'Hoàn hàng')
# Lượt khách để lại số chưa lên món thì chưa có gì để thu
_THU = f"o.paid_at='' AND o.cu=0 AND o.status NOT IN('Hủy đơn','Hoàn hàng') AND (o.pay='Chuyển khoản' OR o.status='Giao thành công') AND NOT {CHUA_LEN}"
# Dự án để riêng đơn chờ xác nhận: đơn chưa cộng doanh số thì chưa gọi là cần thu, đứng dòng riêng. Hai điều kiện cộng lại luôn bằng _THU
CHUA_THU = _THU + (f' AND NOT {CHO_XN}' if LA_CHO_RIENG else '')
CHO_CK = f'{_THU} AND {CHO_XN}' if LA_CHO_RIENG else '0'  # chờ xác nhận chuyển khoản
# Nhãn của một nhóm, đúng thứ tự lưu trong don_nhom.khoa
NHAN = ('status', 'muc', 'ban', 'thu', 'tinh', 'trong', 'nhap', 'so_hoan', 'buoc', 'kenh', 'page', 'page_ten', 'goi', 'no', 'the', 'hang', 'canh', 'rui_ro', 'de_so', 'mang')
_COT = ('id', 'customer_id', 'user_id', 'cua_hang', 'created', 'han', 'total', 'nhom', 'di', 'cod', 'so_don')
_LUU = f"""INSERT INTO don_so({','.join(_COT)}) VALUES({','.join('?' * len(_COT))}) ON CONFLICT(id) DO UPDATE SET {','.join(f'{c}=excluded.{c}' for c in _COT[1:])}
    WHERE ({','.join(_COT[1:])}) IS NOT ({','.join('excluded.' + c for c in _COT[1:])})"""


def tinh(db, ids):
    """Ghi lại dòng sổ của mọi đơn thuộc các khách này."""
    ma, trong = json.dumps(ids), 'o.customer_id IN(SELECT value FROM json_each(?))'
    pl = don_xl.phan_loai(db, [trong], [ma], True)
    ch = 'o.cua_hang' if 'cua_hang' in don_xl._cot(db, 'orders') else "''"
    kho, dong = {}, []
    for r in db.execute(f"""SELECT o.id, o.customer_id, o.user_id, {ch} cua_hang, o.created, o.eta, o.total, o.status, o.loai='Bán' ban, o.paid_at, o.pay, o.nguon, o.cu, {muc_don.case()} muc,
          ({_THU}) thu, ({TINH}) tinh, ({TRONG}) trong, {nhap()} nhap, {don_pos.SO_HOAN if don_pos.co() else 0} so_hoan, p.tt_goc, p.order_id co_pos, p.da_tra, p.cod, {don_xl._DI} di
        FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id LEFT JOIN don_xl x ON x.order_id=o.id WHERE {trong}""", (ma,)).fetchall():
        l = pl[r['id']]
        khoa = (r['status'], r['muc'], r['ban'], r['thu'], r['tinh'], r['trong'], r['nhap'], r['so_hoan'], r['tt_goc'] if r['co_pos'] and r['status'] == pc.CHO else None,
                l['kenh'], l['page'], l['page_ten'], l['goi'], int(l['no']), tuple(l['the']), l['hang'], None if l['canh'] is None else 1, l['rui_ro'], int(l['de_so']), l['mang'])
        n = kho.get(khoa)
        if n is None:
            chu = json.dumps(khoa, ensure_ascii=False)
            db.execute('INSERT INTO don_nhom(khoa) VALUES(?) ON CONFLICT(khoa) DO NOTHING', (chu,))
            n = kho[khoa] = db.execute('SELECT id FROM don_nhom WHERE khoa=?', (chu,)).fetchone()[0]
        dong.append((r['id'], r['customer_id'], r['user_id'], r['cua_hang'], r['created'], r['eta'] if r['status'] in ('Chờ giao', 'Đang giao') else None, r['total'], n, r['di'] or None,
                     don_xl.tien_don(r, r['da_tra'], r['cod'])[1], l['so_don']))
    db.execute('DELETE FROM don_so WHERE customer_id IN(SELECT value FROM json_each(?)) AND id NOT IN(SELECT value FROM json_each(?))', (ma, json.dumps([d[0] for d in dong])))
    db.executemany(_LUU, dong)


san_so.PHAN.append(tinh)


# ---------- Đọc ----------
def cac_nhom(db):
    """{số nhóm: {nhãn: giá trị}}."""
    return nho(db, 'don_nhom', (), lambda: {r[0]: dict(zip(NHAN, json.loads(r[1]))) for r in db.execute('SELECT id, khoa FROM don_nhom')})


def bang(dk):
    """Nguồn dòng cho các câu dưới, đặt tên o như bảng orders để dùng chung điều kiện. Chỉ nối bảng khách khi điều kiện cần tới."""
    return f"FROM don_so o{' JOIN customers c ON c.id=o.customer_id' if any('c.' in d for d in dk) else ''} WHERE {' AND '.join(dk)}"


def cong(db, dk, a):
    """[(nhãn, số nhóm, số đơn, tiền, số đơn trễ hẹn, tiền đơn trễ hẹn)] của các đơn khớp dk, mỗi nhóm một dòng."""
    def lam():
        nhom = cac_nhom(db)
        return [(nhom[r[0]], r[0], r[1], r[2], r[3] or 0, r[4] or 0) for r in db.execute(
            f'SELECT o.nhom, COUNT(*), SUM(o.total), SUM(o.han<?), SUM(CASE WHEN o.han<? THEN o.total END) {bang(dk)} GROUP BY o.nhom', [hom_nay(), hom_nay(), *a])]
    return nho(db, 'don_cong', (hom_nay(), *dk, *a), lam, 8)


CUA_KHACH = 'c.owner_id=?'  # danh sách đơn một nhân viên được xem: đơn của khách mình phụ trách
BAN_BOI = 'o.user_id=?'  # số của một nhân viên tính theo người bán đơn, không theo người đang phụ trách khách (YC-210)
CA_SO = ['1=1']  # điều kiện khi không lọc gì. Các màn cùng viết một kiểu thì dùng chung được một kết quả đang nhớ của cong()
TRE = "o.status IN('Chờ giao','Đang giao') AND o.eta<?"  # quá ngày hẹn giao mà chưa xong, cho câu đọc thẳng bảng orders; cột han của sổ theo đúng luật này
LOC_NHOM = {'': lambda p: True, 'tre': lambda p: True, 'chua_thu': lambda p: p['thu'] and p['tinh']}
# Đơn có nhãn thu mà không có nhãn tinh thì chỉ có thể vì còn chờ xác nhận (_THU đã bỏ đơn cũ, lượt để lại số): đúng bằng CHO_CK. Dự án không để riêng thì luôn là 0
LOC_POS = {'cho_ck': lambda p: p['thu'] and not p['tinh'], 'giao_vuong': lambda p: p['muc'] in ('van_de', 've'), 'so_hoan': lambda p: p['so_hoan'], 'de_so': lambda p: p['de_so'],
           **{f'buoc_{k}': (lambda p, k=k: p['buoc'] == k) for k in don_pos.BUOC}, f'buoc_{don_pos.BUOC_KHAC}': lambda p: p['buoc'] is not None and p['buoc'] not in don_pos.BUOC}


def dem_thu(g, loc):
    """{chua_thu, tien_chua_thu} hoặc {cho_ck, tien_cho_ck} cộng từ các nhóm của cong()."""
    chon = [d for d in g if {**LOC_NHOM, **LOC_POS}[loc](d[0])]
    return {loc: sum(d[2] for d in chon), 'tien_' + loc: sum(d[3] for d in chon)}


def theo_ban(dk):
    """Cùng bộ lọc nhưng lấy đơn người đó bán, thay cho đơn của khách người đó phụ trách. Chỉ dùng để đếm và cộng tiền, không dùng để mở danh sách đơn."""
    return [BAN_BOI if i == CUA_KHACH else i for i in dk]


def so_thu(db, dk, a):
    """Cần thu, và dòng chờ xác nhận chuyển khoản ở dự án để riêng, của các đơn khớp dk. Dashboard, hai nút ở màn Đơn hàng cùng gọi."""
    g = cong(db, dk, a)
    return dem_thu(g, 'chua_thu') | (dem_thu(g, 'cho_ck') if LA_CHO_RIENG else {})


def can_lam(db, dk, a, bo_nhap):
    """Đơn cần xử lý ở mọi ngày: chờ giao, trễ hẹn, chưa thu tiền. cho_ck: chờ xác nhận chuyển khoản, chỉ dự án để riêng đơn chờ mới có."""
    g = [d for d in cong(db, dk, a) if not (bo_nhap and d[0]['nhap'])]
    dem = lambda khop, cot=2: sum(d[cot] for d in g if khop(d[0]))
    kq = dict(cho_giao=dem(lambda p: p['status'] == pc.CHO), tre=dem(lambda p: True, 4), **dem_thu(g, 'chua_thu'))
    if don_pos.co():
        if LA_CHO_RIENG:
            kq.update(dem_thu(g, 'cho_ck'))
        kq.update(giao_vuong=dem(LOC_POS['giao_vuong']), so_hoan=dem(LOC_POS['so_hoan']), buoc=don_pos.dem_buoc(db, dk, a, [d[1] for d in g if d[0]['buoc'] is not None]))
    kq['rui_ro'] = dem(lambda p: p['status'] == pc.CHO and not p['de_so'] and p['rui_ro'])
    return kq


def hinh(db, dk, a, bo_nhap):
    """Số cho phần hình đầu màn, mọi ngày, cùng phạm vi với danh sách. ngay: tiền, đơn của 14 ngày gần nhất, đủ cả ngày trống. ket: đơn chưa xong đang ở chặng nào, bao nhiêu trễ hẹn."""
    dau, nhom = cong_ngay(hom_nay(), -13), cac_nhom(db)
    ngay = {cong_ngay(dau, i): [0, 0] for i in range(14)}
    for r in db.execute(f'SELECT substr(o.created,1,10), o.nhom, COUNT(*), SUM(o.total) {bang(dk)} AND o.created>=? AND o.created<? GROUP BY 1,2', [*a, dau, cong_ngay(hom_nay(), 1)]):
        p = nhom[r[1]]
        if p['tinh'] and p['status'] not in BO and not (bo_nhap and p['nhap']):
            ngay[r[0]][0] += r[3]
            ngay[r[0]][1] += r[2] * p['ban']
    ket = {m: [0, 0] for m in muc_don.CHUA_XONG}
    for p, _, n, _, tre, _ in cong(db, dk, a):
        if p['muc'] in ket and not (bo_nhap and p['nhap']):
            ket[p['muc']][0] += n
            ket[p['muc']][1] += tre
    return {'ngay': [{'ngay': n, 'tien': t, 'so': s} for n, (t, s) in ngay.items()], 'ket': [{'muc': m, 'so': s, 'tre': t} for m, (s, t) in ket.items()]}


def dem_tab(g, loc, tt, tach):
    """Số trên các tab và phần tiền của danh sách đang xem, cộng từ các nhóm. tt: trạng thái hoặc mục đang chọn. tach: lượt khách để lại số đứng tab riêng.
    Tab trạng thái đếm theo mọi điều kiện trừ chính trạng thái; số trễ hẹn và chưa thu theo mọi điều kiện trừ chính hai bộ lọc đó."""
    dem, muc = dict.fromkeys(core.DON_TT, 0), dict.fromkeys(muc_don.MUC, 0)
    kq = dict(tong=0, tien=0, tre=0, chua_thu=0, tien_chua_thu=0, cho_ck=0, tien_cho_ck=0, de_so=0)
    tinh_ = dict(so_don=0, doanh_thu=0, doi=0, huy=0, hoan=0, cu=0, tien_cu=0)
    khop, nhom = {**LOC_NHOM, **LOC_POS}[loc], []
    for p, so_nhom, n, t, tre, tien_tre in g:
        giu, dang = not (tach and p['de_so']), not tt or tt in (p['status'], p['muc'])
        so, tien = (tre, tien_tre) if loc == 'tre' else (n, t) if khop(p) else (0, 0)
        tab, tien_tab = ((n, t) if loc == 'de_so' else (so, tien)) if giu else (0, 0)
        dem[p['status']] += tab
        muc[p['muc']] += tab
        ds = n if p['de_so'] and (tach or loc == 'de_so') else 0
        kq['de_so'] += ds
        if not dang:
            continue
        kq['tong'] += ds if loc == 'de_so' else tab
        kq['tien'] += 0 if p['status'] in BO else tien_tab
        kq['tre'] += tre if giu else 0
        if p['thu']:
            o = 'chua_thu' if p['tinh'] else 'cho_ck'
            kq[o] += n
            kq['tien_' + o] += t
        if not so or not (giu or loc == 'de_so'):
            continue
        nhom.append(so_nhom)
        con = p['status'] not in BO
        if p['tinh'] and con:
            tinh_['so_don'] += so * p['ban']
            tinh_['doanh_thu'] += tien
            tinh_['doi'] += so * (not p['ban'])
        elif p['tinh'] and p['ban']:
            tinh_['huy' if p['status'] == 'Hủy đơn' else 'hoan'] += so
        if not p['trong'] and con:
            tinh_['cu'] += so * (not p['nhap'])
            tinh_['tien_cu'] += tien
    return dem, muc, kq, tinh_, nhom


def tien_kenh(kenh, g, tre):
    """Ghi thêm tien, so_don vào từng dòng đếm theo kênh: doanh thu và số đơn bán của các nhóm g, cùng cách tính với doanh_thu, so_don ở dem_tab (trừ đơn hủy, hoàn, đơn cũ)."""
    tien, don = Counter(), Counter()
    for p, _, n, t, n_tre, t_tre in g:
        if p['tinh'] and p['status'] not in BO:
            tien[p['kenh']] += t_tre if tre else t
            don[p['kenh']] += (n_tre if tre else n) * p['ban']
    for k in kenh:
        k.update(tien=tien[k['ma']], so_don=don[k['ma']])


CO_MA = 'o.id IN(SELECT order_id FROM don_dong WHERE ma IN(SELECT value FROM json_each(?)) AND tang=0)'  # đơn có bán một trong các mã này; hàng tặng kèm không tính là chốt
MA_TOI_DA = 300


def ma_ban(db, dk, a, nhom, tre, dang=(), rong=False):
    """[{ma, ten, so, gon?}] số đơn của từng mã sản phẩm trong các đơn khớp dk và thuộc nhom, mã nhiều đơn trước. gon: chữ chỉ có mã, có khi khác ten. dang: các mã đang chọn, luôn có mặt kể cả khi 0 đơn.
    rong: phần lớn đơn trong sổ đều khớp, chỉ đổi đường đọc cho nhanh, không đổi kết quả."""
    def lam():
        dk_, a_ = [*dk, '+o.nhom IN(SELECT value FROM json_each(?))', *(['o.han<?'] if tre else [])], [*a, json.dumps(nhom), *([hom_nay()] if tre else [])]
        # CROSS JOIN: đi từ sổ đơn sang dòng hàng, xem ngắn ngày thì chỉ đọc đơn của ngày đó. Để máy tự chọn thì nó đọc hết bảng dòng hàng
        # Gần như mọi đơn đều khớp thì ngược lại: đọc dòng hàng theo thứ tự (mã, đơn) của d_ma2, khỏi xếp lại cả trăm nghìn dòng để đếm
        noi = 'don_dong d CROSS JOIN don_so o ON o.id=d.order_id AND d.tang=0' if rong else 'don_so o CROSS JOIN don_dong d ON d.order_id=o.id AND d.tang=0'
        nguon = bang(dk_).replace('don_so o', noi, 1)
        return db.execute(f'SELECT d.ma, COUNT(DISTINCT d.order_id) {nguon} GROUP BY d.ma ORDER BY 2 DESC, d.ma LIMIT {MA_TOI_DA}', a_).fetchall()
    ds = nho(db, 'don_ma', (hom_nay(), *dk, *a, tuple(nhom), tre), lam, 8)
    ten = nho(db, 'don_ma_ten', (), lambda: hang.ten_sp(db))
    co = {m for m, _ in ds}
    ds = [*ds, *((m, 0) for m in dang if m not in co)]
    gon = {m: hang.ma_gon(m, ten.get(m)) for m, _ in ds}
    lan = Counter(gon.values())  # hai sản phẩm ra cùng một mã thì giữ tên để phân biệt
    return [dict(ma=m, ten=ten.get(m) or m, so=n, **({'gon': gon[m]} if lan[gon[m]] == 1 and gon[m] != (ten.get(m) or m) else {})) for m, n in ds]


def dem_loc(db, dk, a, g, loc_them, loc, tt, tach, ma_sp):
    """Số đếm cho mọi ô lọc, nút lọc nhanh: theo mọi điều kiện đang lọc (chữ tìm, tab, lọc nhanh, các ô khác) trừ chính ô đó, nên số trên ô bằng số đơn bấm vào thấy.
    dk, a: điều kiện chưa có mã sản phẩm. g: các nhóm (cong) đã lọc mã, chưa lọc loc_them. ma_sp None: không cần ô chọn mã. Giá trị đang chọn ở ô Page, ô mã luôn có mặt."""
    tre = loc == 'tre'

    def con(bo=None):
        khac = [d for d in g if don_xl.khop(d[0], {k: v for k, v in loc_them.items() if k != bo})]
        giu = set(dem_tab(khac, loc, tt, tach)[-1])
        return [d for d in khac if d[1] in giu]

    def so(ds):
        return don_xl.dem((d[0], d[4] if tre else d[2]) for d in ds)
    chung = con()
    rieng = {k: con(k) for k in loc_them}
    kq = so(chung) | {k: so(ds)[k] for k, ds in rieng.items()}
    tien_kenh(kq['kenh'], rieng.get('kenh', chung), tre)
    page, dang = [p for p in kq['page'] if p['so'] or p['ma'] == loc_them.get('page')], loc_them.get('page')
    if dang and all(p['ma'] != dang for p in page):
        page.append(dict(ma=dang, ten=next((n['page_ten'] for n in cac_nhom(db).values() if n['page'] == dang), dang), so=0))
    kq['page'] = page
    if ma_sp is not None:
        chua_ma = cong(db, dk, a) if ma_sp else g
        nhom = dem_tab([d for d in chua_ma if don_xl.khop(d[0], loc_them)], loc, tt, tach)[-1] if ma_sp else [d[1] for d in chung]
        chon = set(nhom)
        rong = not tre and dk == CA_SO and 2 * sum(d[2] for d in chua_ma if d[1] in chon) > sum(d[2] for d in chua_ma)
        kq['ma_sp'] = ma_ban(db, dk, a, nhom, tre, ma_sp, rong)
    return kq


XEP = {'moi': 'o.created', 'di': 'o.di', 'tien': 'o.total', 'cod': 'o.cod', 'so_don': 'o.so_don'}


def lay_trang(db, dk, a, nhom, tong, tre, xep, giam, lay, bo):
    """Số đơn của một trang. Đơn không có số để so thì luôn đứng cuối.
    tong: số đơn khớp. Nhiều đơn khớp thì đi theo ngày lên đơn, đủ trang là dừng (dấu + bảo máy đừng gom theo nhóm rồi xếp lại tất cả)."""
    dk, a = [*dk, ('+' if tong > 2000 else '') + 'o.nhom IN(SELECT value FROM json_each(?))', *(['o.han<?'] if tre else [])], [*a, json.dumps(nhom), *([hom_nay()] if tre else [])]
    if xep:
        cot, chieu = XEP[xep], 'DESC' if giam else 'ASC'
        xep = f'{cot} IS NULL, {cot} {chieu}, CASE WHEN {cot} IS NULL THEN -o.id ELSE {"-" if giam else ""}o.id END'
    else:
        xep = 'o.han, o.id' if tre else 'o.created DESC, o.id DESC'
    return [r[0] for r in db.execute(f'SELECT o.id {bang(dk)} ORDER BY {xep} LIMIT ? OFFSET ?', [*a, lay, bo])]
