"""API sản phẩm: danh mục, ảnh, duyệt giá, combo và khuyến mại. Sửa cần cd_gia, người lên đơn chỉ xem."""
import json
import os
import re

from . import api_anh, du_an, hang, quyen, san_pham
from .core import Loi, bay_gio, bo_dau, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, route, sua, tien
from .doanh_so import DON

LOC_SP = {'': '1', 'ngoai_pos': "dang_ban=1 AND ma NOT IN(SELECT ma FROM sp_ngoai WHERE ma<>'')", 'ban': 'dang_ban=1', 'chua_duyet': 'dang_ban=1 AND (gia_duyet=0 OR gia_cho IS NOT NULL)', 'thieu_anh': "dang_ban=1 AND anh IN('','[]')", 'ngung': 'dang_ban=0'}
ANH_TOI_DA = 8
TON = None  # hàm(db) -> ({mã: {ban, no, tt, muc}}, {bat, luc, cu}) hoặc None; api_pos_kho.py gắn vào khi dự án có nối nơi bán
XEM = ('cd_gia', 'don')  # người lên đơn được xem danh mục, chỉ cd_gia mới sửa và thấy giá vốn


def _bat_tat(v, ten):
    if v not in (True, False):  # nhận cả 1/0
        raise Loi(f'{ten} chưa đúng')
    return bool(v)


def _thuoc_tinh(v):
    """[[tên, giá trị], ...]: bỏ dòng trống, tên không trùng nhau."""
    if not isinstance(v, list) or len(v) > 30 or any(not isinstance(d, list) or len(d) != 2 for d in v):
        raise Loi('Danh sách thuộc tính chưa đúng')
    ds = [[chuoi(a, 40), chuoi(b, 200)] for a, b in v]
    ds = [d for d in ds if d[0] or d[1]]
    if any(not a or not b for a, b in ds):
        raise Loi('Mỗi thuộc tính cần cả tên và giá trị')
    if len({a.lower() for a, _ in ds}) < len(ds):
        raise Loi('Có hai thuộc tính trùng tên')
    return json.dumps(ds, ensure_ascii=False)


def _sp(db, ma):
    s = one(db.execute('SELECT * FROM san_pham WHERE ma=?', (chuoi(ma, 40),)))
    if not s:
        raise Loi('Không tìm thấy sản phẩm', 404)
    return s


def _ds_bien_the(v, ten):
    """Danh sách màu hoặc size: bỏ dòng trống, bỏ trùng, giữ thứ tự nhập."""
    if not isinstance(v, list) or len(v) > 60 or any(not isinstance(t, str) for t in v):
        raise Loi(f'Danh sách {ten} chưa đúng')
    return json.dumps(list(dict.fromkeys(t for t in (chuoi(t, 40) for t in v) if t)), ensure_ascii=False)


def _ds_anh(v, cu=()):
    """Danh sách mã ảnh của sản phẩm, ảnh đầu là ảnh đại diện: bỏ trùng, tối đa 8. Ảnh mới phải có thật trong kho của dự án."""
    if not isinstance(v, list) or len(v) > 200 or any(not isinstance(a, str) for a in v):
        raise Loi('Danh sách ảnh chưa đúng')
    ds = list(dict.fromkeys(a for a in v if a))
    for a in ds:
        if a.startswith('tt:') or not (api_anh.ma_hop_le(a) in cu or os.path.isfile(os.path.join(api_anh.thu_muc(), a))):
            raise Loi('Ảnh không hợp lệ, chọn lại ảnh')
    if len(ds) > ANH_TOI_DA:
        raise Loi(f'Mỗi sản phẩm tối đa {ANH_TOI_DA} ảnh')
    return ds


def _ban_chay(x, ds):
    """Số món bán ra trong 14 ngày gần nhất, trừ món khách trả, chỉ đơn được tính doanh thu như Báo cáo Sản phẩm: theo ngày (đủ cả ngày trống) và 8 mã nhiều nhất trong ds. Người không xem cả đội thì chỉ tính khách mình phụ trách."""
    dau, het = cong_ngay(hom_nay(), -13), x.co('xem_het')
    ngay, ma = {cong_ngay(dau, i): 0 for i in range(14)}, {}
    for m, n, so in x.db.execute(f"""SELECT d.ma, substr(o.created,1,10), SUM(d.so_luong-d.tra) FROM orders o JOIN don_dong d ON d.order_id=o.id {'' if het else 'JOIN customers c ON c.id=o.customer_id'}
            WHERE o.created>=? AND o.created<? AND {DON} {'' if het else 'AND c.owner_id=?'} GROUP BY 1,2""", (dau, cong_ngay(hom_nay(), 1), *(() if het else (x.user['id'],)))):
        ngay[n] += so
        ma[m] = ma.get(m, 0) + so
    co = sorted((d for d in ds if ma.get(d['ma'], 0) > 0), key=lambda d: (-ma[d['ma']], d['ma']))
    return {'tong': sum(ngay.values()), 'so_ma': len(co), 'ngay': [{'ngay': n, 'so': s} for n, s in ngay.items()], 'top': [{'ma': d['ma'], 'ten': d['ten'], 'so': ma[d['ma']], **({'ton': d['ton']} if d.get('ton') else {})} for d in co[:8]]}


@route('GET', '/api/san_pham', quyen=XEM)
def ds_san_pham(x):
    """q (mã, tên), loc ('' | ban | chua_duyet | thieu_anh | ngung | con | het), nhom, trang, moi_trang. Mỗi mã kèm vi_tri (thứ tự trong cả danh mục).
    Có số tồn từ nơi bán thì mỗi mã kèm ton {ban, no, tt}, lọc được còn hàng, hết hàng.
    Người không quản lý giá chỉ thấy mã đang bán, không thấy giá vốn và ghi chú nội bộ.
    Người quản lý giá thấy thêm: gia_cho (giá mới chờ duyệt, trong lúc chờ vẫn bán theo gia), gia_toi (mình là người đặt giá đang chờ), và nguoi_duyet (tên những người khác duyệt được)."""
    loc = x.q.get('loc') or ''
    if loc not in (*LOC_SP, 'con', 'het'):
        raise Loi('Bộ lọc không hợp lệ')
    moi, trang = doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 200), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    sua_duoc, nhom = x.co('cd_gia'), chuoi(x.q.get('nhom'), 60)
    ds = hang.danh_muc(x.db, sua_duoc)
    cho_gia = hang.gia_cho(x.db)
    dem = dict(tat_ca=len(ds), ban=sum(d['dang_ban'] for d in ds), chua_duyet=sum(d['dang_ban'] and d['ma'] in cho_gia for d in ds),
               thieu_anh=sum(d['dang_ban'] and not d['anh'] for d in ds), ngung=sum(not d['dang_ban'] for d in ds))
    ton, luc = TON and TON(x.db) or (None, None)
    if ton is not None:
        dem.update({k: sum(k in ton[d['ma']]['muc'] for d in ds if d['ma'] in ton) for k in ('con', 'het')})
        dem['ngoai_pos'] = x.db.execute(f"SELECT COUNT(*) FROM san_pham WHERE {LOC_SP['ngoai_pos']}").fetchone()[0]
    for i, d in enumerate(ds, 1):
        d['vi_tri'] = i
        if ton is not None:
            d['ton'] = {k: ton[d['ma']][k] for k in ('ban', 'no', 'tt')} if d['ma'] in ton else None
        if not sua_duoc:
            del d['ghi_chu']
    hinh = {'hinh': _ban_chay(x, ds)} if x.q.get('hinh') == '1' else {}
    giu = {m for m, t in (ton or {}).items() if loc in t['muc']} if loc in ('con', 'het') else {r[0] for r in x.db.execute(f'SELECT ma FROM san_pham WHERE {LOC_SP[loc]}')}
    tim = bo_dau(x.q.get('q') or '').split()
    cac_nhom = sorted({d['nhom'] for d in ds if d['nhom']})
    ds = [d for d in ds if d['ma'] in giu and nhom in ('', d['nhom']) and all(t in bo_dau(f"{d['ma']} {d['ten']} {d['ngan']} {d['nhom']}") for t in tim)]
    trang = min(trang, max(1, -(-len(ds) // moi)))
    kq = ds[(trang - 1) * moi:trang * moi]
    if sua_duoc:
        von = hang.gia_von(x.db)
        for d in kq:
            d['gia_von'] = von.get(d['ma'])
            d['gia_cho'], boi = cho_gia.get(d['ma'], (None, None))
            d['gia_toi'] = boi == x.user['id']
        hinh['nguoi_duyet'] = [n['name'] for n in quyen.nguoi_khac(x.db, {x.user['id']}, 'cd_gia')]
    return {'ds': kq, 'tong': len(ds), 'trang': trang, 'dem': dem, 'nhom': cac_nhom, 'ton': luc, **hinh}


@route('GET', '/api/san_pham/ma', quyen='cd_gia')
def ma_san_pham(x):
    """Mọi mã, cả mã đã ngừng bán: khớp tên tệp khi tải ảnh hàng loạt, chọn món cho combo và khuyến mại."""
    von = hang.gia_von(x.db)
    return {'ds': [{**{k: d[k] for k in ('ma', 'ten', 'anh', 'dang_ban', 'gia')}, 'gia_von': von.get(d['ma'])} for d in hang.danh_muc(x.db, True)]}


@route('POST', '/api/san_pham/anh', quyen='cd_gia')
def anh_hang_loat(x):
    """ds: [{ma, anh[]}]. thay=true: bỏ ảnh cũ, ngược lại nối vào sau ảnh đang có. bo = số ảnh không nhận vì đã đủ 8 ảnh."""
    ds, thay = x.body.get('ds'), _bat_tat(x.body.get('thay', False), 'Cách lưu ảnh')
    if not isinstance(ds, list) or not 0 < len(ds) <= 1000 or any(not isinstance(d, dict) for d in ds):
        raise Loi('Chọn ảnh cần lưu')
    ma, so, bo = [], 0, 0
    for d in ds:
        s, moi = _sp(x.db, d.get('ma')), _ds_anh(d.get('anh'))
        if not moi:
            continue
        truoc = json.loads(s['anh'] or '[]')
        cu = [] if thay else truoc
        het = list(dict.fromkeys([*cu, *moi]))
        bo += max(0, len(het) - ANH_TOI_DA)
        het = het[:ANH_TOI_DA]
        if het != truoc:
            x.db.execute('UPDATE san_pham SET anh=? WHERE ma=?', (json.dumps(het), s['ma']))
            ma.append(s['ma'])
            so += len(het) - len(cu)
    if ma:
        nhat_ky(x.db, x.user['id'], 'Thay ảnh sản phẩm' if thay else 'Thêm ảnh sản phẩm', f'{so} ảnh, {len(ma)} mã: ' + ', '.join(ma[:40]) + (' và các mã khác' if len(ma) > 40 else ''))
    return {'so_ma': len(ma), 'so_anh': so, 'bo': bo}


def _chan_tu_duyet(db, lam, uid):
    """Người đặt giá không tự duyệt khi còn người khác duyệt được. Trả câu ghi thêm vào nhật ký: rỗng, hoặc nói rõ vì sao tự duyệt."""
    kq = quyen.tu_duyet(db, lam, uid, 'cd_gia')
    if kq == 'chan':
        raise Loi(f"Bạn là người đặt giá này nên người khác phải duyệt. Người duyệt được: {quyen.ke_ten(quyen.nguoi_khac(db, lam, 'cd_gia'))}", 403)
    return quyen.TU_DUYET if kq else ''


def _xet_gia(db, goc, gia, duyet, uid):
    """Giá và dấu duyệt sau khi lưu. gia: giá gửi lên, None là không đổi; duyet: True, False, hoặc None khi không gửi.
    Mã đã duyệt mà đổi giá: giá cũ vẫn bán, giá mới nằm ở gia_cho tới khi được duyệt. Trả ({gia, gia_duyet, gia_cho, gia_boi}, câu tự duyệt)."""
    dang, boi = goc['gia_cho'] if goc['gia_cho'] is not None else goc['gia'], goc['gia_boi']
    moi = dang if gia is None else gia
    if moi != dang:
        boi = uid
    if duyet is False or not (duyet or goc['gia_duyet']):  # chưa duyệt hoặc vừa bỏ duyệt: chỉ còn một giá
        return dict(gia=moi, gia_duyet=0, gia_cho=None, gia_boi=boi), ''
    if moi == goc['gia'] and goc['gia_duyet']:  # giữ giá đang bán, kể cả khi bỏ giá đang chờ
        return dict(gia=moi, gia_duyet=1, gia_cho=None, gia_boi=boi), ''
    if not moi:
        raise Loi('Chưa có giá thì chưa duyệt được' if duyet else 'Mã đang bán thì giá phải lớn hơn 0. Muốn thôi bán thì chọn ngừng bán')
    if not duyet:
        return dict(gia=goc['gia'], gia_duyet=1, gia_cho=moi, gia_boi=boi), ''
    return dict(gia=moi, gia_duyet=1, gia_cho=None, gia_boi=boi), _chan_tu_duyet(db, {boi}, uid)


@route('POST', '/api/san_pham/luu', quyen='cd_gia')
def luu_san_pham(x):
    """moi=true: thêm mã mới. Sửa: trường nào không gửi thì giữ nguyên, mã không đổi được.
    Đổi giá của mã đã duyệt: giá cũ vẫn bán, giá mới chờ duyệt ở gia_cho. duyet=true là duyệt luôn, chỉ được khi không phải người đặt giá hoặc không còn ai khác duyệt được.
    Trả gia_duyet: giá vừa lưu đã được duyệt chưa; còn giá chờ thì kèm gia_cho."""
    b, db = x.body, x.db
    if b.get('moi') is True:
        ma = chuoi(b.get('ma'), 60)
        if not re.fullmatch(r'[\w.-]{1,40}', ma):
            raise Loi('Mã sản phẩm từ 1 đến 40 ký tự, chỉ gồm chữ, số và . _ -')
        trung = hang.tim_ma(db, ma)
        if trung:
            raise Loi(f"Mã {trung['ma']} đã có: {trung['ten']}")
        cu = None
        goc = dict(ten='', ngan='', gia=0, gia_duyet=0, gia_cho=None, gia_boi=None, mau_sac='[]', size='[]', dang_ban=1, ngay_ve='', ghi_chu='', anh='[]', nhom='', thuoc_tinh='[]', gia_von=None)
    else:
        cu = goc = _sp(db, b.get('ma'))
        ma = cu['ma']
    d = dict(ten=chuoi(b.get('ten', goc['ten']), 100), ngan=chuoi(b.get('ngan', goc['ngan']), 40),
             dang_ban=int(_bat_tat(b.get('dang_ban', goc['dang_ban']), 'Trạng thái bán')), ngay_ve=doc_ngay(b.get('ngay_ve', goc['ngay_ve']), 'Ngày hàng về', False) or '',
             ghi_chu=chuoi(b.get('ghi_chu', goc['ghi_chu']), 500), nhom=chuoi(b.get('nhom', goc['nhom']), 60),
             thuoc_tinh=_thuoc_tinh(b['thuoc_tinh']) if 'thuoc_tinh' in b else goc['thuoc_tinh'],
             gia_von=None if b.get('gia_von', goc['gia_von']) in (None, '') else doc_int(b.get('gia_von', goc['gia_von']), 'Giá vốn', 0, 10**9))
    if not d['ten']:
        raise Loi('Nhập tên sản phẩm')
    for k, ten in (('mau_sac', 'màu'), ('size', 'size')):
        d[k] = _ds_bien_the(b[k], ten) if k in b and k in du_an.D['bien_the'] else goc[k]
    d['anh'] = json.dumps(_ds_anh(b['anh'], json.loads(goc['anh'] or '[]'))) if 'anh' in b else goc['anh']
    gia, tu = _xet_gia(db, goc, doc_int(b['gia'], 'Giá bán', 0, 10**9) if 'gia' in b else None, _bat_tat(b['duyet'], 'Mục duyệt giá') if 'duyet' in b else None, x.user['id'])
    d.update(gia)
    if cu:
        doi = {k: v for k, v in d.items() if v != goc[k]}
        if doi:
            db.execute(f"UPDATE san_pham SET {','.join(k + '=?' for k in doi)} WHERE ma=?", [*doi.values(), ma])
            chu = {'ten': 'tên', 'ngan': 'tên ngắn', 'mau_sac': 'màu', 'size': 'size', 'ngay_ve': 'ngày hàng về', 'ghi_chu': 'ghi chú', 'anh': 'ảnh', 'nhom': 'nhóm hàng', 'thuoc_tinh': 'thuộc tính', 'gia_von': 'giá vốn'}
            doi.pop('gia_boi', None)
            nhat_ky(db, x.user['id'], 'Sửa sản phẩm', f'{ma}: ' + '; '.join(
                f"giá {tien(goc['gia'])} → {tien(d['gia'])}" if k == 'gia' else ('duyệt giá' if v else 'giá chưa duyệt') if k == 'gia_duyet'
                else (f'giá mới {tien(v)} chờ duyệt' if v is not None else 'hết giá chờ duyệt') if k == 'gia_cho'
                else ('bán lại' if v else 'ngừng bán') if k == 'dang_ban' else f'sửa {chu[k]}' for k, v in doi.items()) + tu)
    else:
        d['thu_tu'] = db.execute('SELECT COALESCE(MAX(thu_tu),-1)+1 FROM san_pham').fetchone()[0]
        db.execute(f"INSERT INTO san_pham(ma,{','.join(d)}) VALUES(?{',?' * len(d)})", [ma, *d.values()])
        nhat_ky(db, x.user['id'], 'Thêm sản phẩm', f"{ma}: {d['ten']}, {tien(d['gia'])}{tu}")
    return {'ma': ma, 'gia_duyet': int(bool(d['gia_duyet']) and d['gia_cho'] is None), **({'gia_cho': d['gia_cho']} if d['gia_cho'] is not None else {})}


@route('POST', '/api/san_pham/duyet', quyen='cd_gia')
def duyet_gia(x):
    """ds: [{ma, gia}], giá là số quản lý đang nhìn thấy; giá đã bị người khác đổi thì không duyệt nhầm.
    Giá đang chờ là gia_cho nếu có, không thì gia. Người đặt giá không tự duyệt khi còn người khác duyệt được."""
    ds = x.body.get('ds')
    if not isinstance(ds, list) or not 0 < len(ds) <= 1000 or any(not isinstance(d, dict) for d in ds):
        raise Loi('Chọn sản phẩm cần duyệt giá')
    xong = []
    for d in ds:
        s = _sp(x.db, d.get('ma'))
        dang = s['gia_cho'] if s['gia_cho'] is not None else s['gia']
        if not dang:
            raise Loi(f"{s['ten']} chưa có giá, nhập giá trước khi duyệt")
        if doc_int(d.get('gia'), 'Giá') != dang:
            raise Loi(f"Giá {s['ten']} vừa được đổi thành {tien(dang)}. Tải lại rồi duyệt", 409)
        if not s['gia_duyet'] or s['gia_cho'] is not None:
            xong.append({**s, 'gia': dang})
    cua_toi = [s['ma'] for s in xong if s['gia_boi'] == x.user['id']]
    tu = _chan_tu_duyet(x.db, {x.user['id']}, x.user['id']) if cua_toi else ''
    x.db.executemany('UPDATE san_pham SET gia=?, gia_duyet=1, gia_cho=NULL WHERE ma=?', [(s['gia'], s['ma']) for s in xong])
    if xong:
        nhat_ky(x.db, x.user['id'], 'Duyệt giá', f'{len(xong)} mã: ' + ', '.join(f"{s['ma']} {tien(s['gia'])}" for s in xong[:20]) + (' và các mã khác' if len(xong) > 20 else '')
                + (f". {', '.join(cua_toi[:20])}{tu}" if tu else ''))
    return {'so': len(xong)}


@route('POST', '/api/san_pham/xep', quyen='cd_gia')
def xep_san_pham(x):
    """Đưa một mã tới vi_tri (từ 1) trong cả danh mục."""
    s, vt = _sp(x.db, x.body.get('ma')), doc_int(x.body.get('vi_tri'), 'Vị trí', 1, 10**5)
    ds = [d['ma'] for d in hang.danh_muc(x.db, True) if d['ma'] != s['ma']]
    ds.insert(vt - 1, s['ma'])
    x.db.executemany('UPDATE san_pham SET thu_tu=? WHERE ma=? AND thu_tu<>?', [(i, m, i) for i, m in enumerate(ds)])
    return {'vi_tri': ds.index(s['ma']) + 1}


@route('POST', '/api/san_pham/xoa', quyen='cd_gia')
def xoa_san_pham(x):
    """Chỉ xóa được mã nhập nhầm, chưa dính tới đơn nào. Mã đã bán thì ngừng bán."""
    s = _sp(x.db, x.body.get('ma'))
    if x.db.execute('SELECT 1 FROM don_dong WHERE ma=? UNION ALL SELECT 1 FROM sp_ngoai WHERE ma=?', (s['ma'], s['ma'])).fetchone():
        raise Loi(f"{s['ten']} đã có trong đơn hàng nên không xóa được. Hãy chuyển sang ngừng bán")
    dung = san_pham.co_ma(x.db, s['ma'])
    if dung:
        raise Loi(f"{s['ten']} đang nằm trong {', '.join(dung[:3])}. Bỏ khỏi đó trước")
    x.db.execute('DELETE FROM san_pham WHERE ma=?', (s['ma'],))
    nhat_ky(x.db, x.user['id'], 'Xóa sản phẩm', f"{s['ma']}: {s['ten']}")
    return {'ok': True}


# ---------- Combo và khuyến mại ----------
KIEU = {'combo': ('gia', 'tien', 'pt'), 'km': ('tien', 'pt', 'ship', 'tang')}
TEN_LOAI = {'combo': 'combo', 'km': 'khuyến mại'}


def _uu_dai(db, i):
    r = one(db.execute('SELECT * FROM uu_dai WHERE id=?', (doc_int(i, 'Chương trình'),)))
    if not r:
        raise Loi('Không tìm thấy chương trình', 404)
    return san_pham.doc(r)


@route('GET', '/api/uu_dai', quyen=XEM)
def ds_uu_dai(x):
    """loai (combo | km), loc ('' | chay | sap | het | tat), q, trang, moi_trang. Người không quản lý giá chỉ thấy chương trình đang và sắp chạy."""
    loai, loc, sua_duoc = x.q.get('loai'), x.q.get('loc') or '', x.co('cd_gia')
    if loai not in san_pham.LOAI or loc not in ('', 'chay', 'sap', 'het', 'tat'):
        raise Loi('Bộ lọc không hợp lệ')
    moi, trang = doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 200), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    ds = [san_pham.doc(r) for r in x.db.execute('SELECT * FROM uu_dai WHERE loai=? ORDER BY id DESC', (loai,))]
    for d in ds:
        d['tinh_trang'] = san_pham.tinh_trang(d)
    ds = [d for d in ds if sua_duoc or d['tinh_trang'] in ('chay', 'sap')]
    dem = {'': len(ds), **{k: sum(d['tinh_trang'] == k for d in ds) for k in ('chay', 'sap', 'het', 'tat')}}
    tim = bo_dau(x.q.get('q') or '').split()
    ds = [d for d in ds if loc in ('', d['tinh_trang']) and all(t in bo_dau(f"{d['ten']} {' '.join(d['dong'])} {' '.join(d['ma'])}") for t in tim)]
    ds.sort(key=lambda d: ('chay', 'sap', 'tat', 'het').index(d['tinh_trang']))
    trang = min(trang, max(1, -(-len(ds) // moi)))
    kho, von = {s['ma']: s for s in hang.danh_muc(x.db, True)}, hang.gia_von(x.db) if sua_duoc else {}
    dung, kq = san_pham.da_dung(x.db) if sua_duoc else {}, ds[(trang - 1) * moi:trang * moi]
    gia = {m: s['gia'] for m, s in kho.items()}
    for d in kq:
        d['mon'] = [dict(ma=m, so_luong=n, ten=kho[m]['ten'] if m in kho else m) for m, n in d['dong'].items()]
        d['ten_ma'] = [kho[m]['ten'] if m in kho else m for m in d['ma']]
        ngung = [m['ten'] for m in d['mon'] if not kho.get(m['ma'], {}).get('dang_ban')]
        d['canh'] = f"{', '.join(ngung)} đã ngừng bán nên chưa áp dụng được" if ngung else ''
        if loai == 'combo':
            d['gia_le'], bot = san_pham.giam_combo(d, gia)
            d['gia_ban'] = d['gia_le'] - bot
            if not ngung and not bot:
                d['canh'] = 'Giá combo không còn rẻ hơn mua lẻ, sửa lại giá'
            elif not ngung and von and all(m in von for m in d['dong']) and d['gia_ban'] < sum(von[m] * n for m, n in d['dong'].items()):
                d['canh'] = 'Đang bán thấp hơn giá vốn'
        if sua_duoc:
            d['so_don'], d['da_giam'] = dung.get(d['id'], (0, 0))
        for k in ('dong', 'created_by'):
            del d[k]
    return {'ds': kq, 'tong': len(ds), 'trang': trang, 'dem': dem}


def _mon(db, v, ten):
    """[{ma, so_luong}] gửi lên thành {mã: số lượng}, mã phải có trong danh mục."""
    if not isinstance(v, list) or not 0 < len(v) <= 30 or any(not isinstance(d, dict) for d in v):
        raise Loi(f'Chọn sản phẩm cho {ten}')
    kq = {}
    for d in v:
        ma = _sp(db, d.get('ma'))['ma']
        kq[ma] = kq.get(ma, 0) + doc_int(d.get('so_luong'), 'Số lượng', 1, 100)
    return kq


@route('POST', '/api/uu_dai/luu', quyen='cd_gia')
def luu_uu_dai(x):
    """Có id = sửa (trường không gửi thì giữ nguyên). Đơn đã lên giữ mức ưu đãi lúc đó, không đổi theo."""
    b, db = x.body, x.db
    cu = _uu_dai(db, b['id']) if b.get('id') else None
    loai = cu['loai'] if cu else b.get('loai')
    if loai not in san_pham.LOAI:
        raise Loi('Loại chương trình không hợp lệ')
    goc = cu or dict(ten='', bat=1, tu='', den='', kieu='', gia_tri=0, toi_da=0, dong={}, ma=[], tu_tien=0, tu_mon=0, khach='', cong=0)
    def lay(k):
        return b.get(k, goc[k])
    d = dict(ten=chuoi(lay('ten'), 80), bat=int(_bat_tat(lay('bat'), 'Bật tắt')), tu=doc_ngay(lay('tu'), 'Ngày bắt đầu', False), den=doc_ngay(lay('den'), 'Ngày kết thúc', False), kieu=lay('kieu'))
    if not d['ten']:
        raise Loi(f'Nhập tên {TEN_LOAI[loai]}')
    if d['kieu'] not in KIEU[loai]:
        raise Loi('Chọn kiểu ưu đãi')
    if d['tu'] and d['den'] and d['den'] < d['tu']:
        raise Loi('Ngày kết thúc phải sau ngày bắt đầu')
    d['gia_tri'] = doc_int(lay('gia_tri'), 'Phần trăm giảm', 1, 100) if d['kieu'] == 'pt' else doc_int(lay('gia_tri'), 'Giá trọn gói' if d['kieu'] == 'gia' else 'Tiền giảm', 1000, 10**9) if d['kieu'] in ('gia', 'tien') else 0
    d['toi_da'] = doc_int(lay('toi_da'), 'Mức giảm tối đa', 0, 10**9) if d['kieu'] in ('pt', 'ship') else 0
    d['dong'] = {} if loai == 'km' and d['kieu'] != 'tang' else _mon(db, b['dong'], 'combo' if loai == 'combo' else 'quà tặng') if 'dong' in b else goc['dong']
    if loai == 'combo':
        if sum(d['dong'].values()) < 2:
            raise Loi('Combo cần ít nhất 2 món')
        gia = {s['ma']: s['gia'] for s in hang.danh_muc(db, True)}
        le = sum(gia.get(m, 0) * n for m, n in d['dong'].items())
        if d['kieu'] != 'pt' and d['gia_tri'] >= le:
            raise Loi(f"{'Giá trọn gói' if d['kieu'] == 'gia' else 'Tiền giảm'} phải thấp hơn giá mua lẻ {tien(le)}")
    else:
        if d['kieu'] == 'tang' and not d['dong']:
            raise Loi('Chọn quà tặng')
        ma = lay('ma')
        if not isinstance(ma, list) or len(ma) > 500:
            raise Loi('Danh sách mã chưa đúng')
        d.update(ma=list(dict.fromkeys(ma if cu and ma == cu['ma'] else [_sp(db, m)['ma'] for m in ma])), tu_tien=doc_int(lay('tu_tien'), 'Đơn từ', 0, 10**9), tu_mon=doc_int(lay('tu_mon'), 'Mua từ', 0, 1000),
                 khach=lay('khach') or '', cong=int(_bat_tat(lay('cong'), 'Cộng với combo')))
        if d['khach'] not in ('', 'moi', 'cu'):
            raise Loi('Chọn khách được áp dụng')
    ghi = {k: json.dumps(v, ensure_ascii=False) if k in ('dong', 'ma') else v for k, v in d.items()}
    if cu:
        sua(db, 'uu_dai', cu['id'], ghi)
        i = cu['id']
    else:
        i = chen(db, 'uu_dai', dict(ghi, loai=loai, created=bay_gio(), created_by=x.user['id']))
    muc = {'gia': 'trọn gói ' + tien(d['gia_tri']), 'tien': 'giảm ' + tien(d['gia_tri']), 'pt': f"giảm {d['gia_tri']}%" + (f", tối đa {tien(d['toi_da'])}" if d['toi_da'] else ''),
           'ship': 'miễn phí giao', 'tang': 'tặng ' + ', '.join(f'{m} x{n}' for m, n in d['dong'].items())}[d['kieu']]
    nhat_ky(db, x.user['id'], f"{'Sửa' if cu else 'Thêm'} {TEN_LOAI[loai]}", f"{d['ten']}: {muc}, {'bật' if d['bat'] else 'tắt'}" + ''.join(f', {t} {ngay_vn(d[k])}' for k, t in (('tu', 'từ'), ('den', 'đến')) if d[k]))
    return {'id': i}


@route('POST', '/api/uu_dai/bat', quyen='cd_gia')
def bat_uu_dai(x):
    d, bat = _uu_dai(x.db, x.body.get('id')), int(_bat_tat(x.body.get('bat'), 'Bật tắt'))
    if bat != d['bat']:
        sua(x.db, 'uu_dai', d['id'], dict(bat=bat))
        nhat_ky(x.db, x.user['id'], f"{'Bật' if bat else 'Tắt'} {TEN_LOAI[d['loai']]}", d['ten'])
    return {'ok': True}


@route('POST', '/api/uu_dai/xoa', quyen='cd_gia')
def xoa_uu_dai(x):
    """Chỉ xóa chương trình chưa có đơn nào dùng, để số liệu cũ còn chỗ tra."""
    d = _uu_dai(x.db, x.body.get('id'))
    if x.db.execute("SELECT 1 FROM orders o, json_each(o.uu_dai_ct) j WHERE o.uu_dai_ct<>'' AND json_extract(j.value,'$.id')=? LIMIT 1", (d['id'],)).fetchone():
        raise Loi(f"{d['ten']} đã dùng trong đơn hàng nên không xóa được. Hãy tắt đi")
    x.db.execute('DELETE FROM uu_dai WHERE id=?', (d['id'],))
    nhat_ky(x.db, x.user['id'], f"Xóa {TEN_LOAI[d['loai']]}", d['ten'])
    return {'ok': True}
