"""API màn Kết nối: khóa, chọn cửa hàng, xem trước, bật tắt, khớp sản phẩm và nhân viên, đơn cần xử lý. Khóa không bao giờ được trả ra."""
import json
import re
import threading
import time
from collections import Counter

from . import core
from .core import Loi, chuan_sdt, chuoi, doc_int, ngoai_khoa, nhat_ky, one, route, rows
from .nguon import cau_hinh, ghi_cau_hinh, lay_khoa, luu_khoa, pancake as pc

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


def _ngay(x):
    return doc_int(x.body.get('ngay'), 'Số ngày lấy lùi', 0, 365)


@route('GET', GOC, quyen=QUYEN)
def xem(x):
    db, ch, khoa = x.db, cau_hinh(x.db, pc.NGUON), lay_khoa(pc.NGUON)
    dem = lambda s: db.execute(s, (pc.NGUON,)).fetchone()[0]
    return {'khoa': khoa[-4:] if khoa else '', 'bat': bool(ch.get('bat')), 'shop': ch.get('shop', ''), 'ten_shop': ch.get('ten_shop', ''), 'moc_bat': ch.get('moc_bat', ''),
            'ngay': ch.get('ngay', 30), 'dung': ch.get('dung', ''), 'chay': dict(pc.TRANG_THAI), 'nhip': pc.NHIP // 60,
            'lan': rows(db.execute('SELECT id,bat_dau,xong,so_moi,so_sua,so_loi,loi FROM nguon_chay WHERE nguon=? ORDER BY id DESC LIMIT 100', (pc.NGUON,))),
            'nv': sorted(({'id': k, **v} for k, v in pc.ds_nv(db).items()), key=lambda v: (bool(v['uid']), v['ten'])),
            'so_don': dem('SELECT COUNT(*) FROM nguon_don WHERE nguon=? AND order_id IS NOT NULL'),
            'so_can': dem(f"SELECT COUNT(*) FROM nguon_don WHERE nguon=? AND loi NOT IN('','{pc.BO_QUA}')"),
            'so_sp': dem("SELECT COUNT(*) FROM sp_ngoai WHERE nguon=? AND ma=''")}


@route('POST', GOC + '/khoa', quyen=QUYEN)
def dat_khoa(x):
    k = str(x.body.get('khoa') or '').strip()
    if not re.fullmatch(r'[\x21-\x7e]{16,1000}', k):
        raise Loi('Khóa chưa đúng. Chép lại nguyên khóa từ Pancake, không có dấu cách')
    luu_khoa(pc.NGUON, k)
    ch = cau_hinh(x.db, pc.NGUON)
    if ch:
        ghi_cau_hinh(x.db, pc.NGUON, {**ch, 'dung': ''})
    nhat_ky(x.db, x.user['id'], 'Kết nối Pancake', 'Lưu khóa API')
    return {'ok': True}


def _tat(x, viec):
    ch = cau_hinh(x.db, pc.NGUON)
    if ch.get('bat'):
        ghi_cau_hinh(x.db, pc.NGUON, {**ch, 'bat': False, 'dung': ''})
    nhat_ky(x.db, x.user['id'], 'Kết nối Pancake', viec)
    return {'ok': True}


@route('POST', GOC + '/xoa_khoa', quyen=QUYEN)
def xoa_khoa(x):
    luu_khoa(pc.NGUON, '')
    return _tat(x, 'Xóa khóa API, tắt kết nối')


@route('POST', GOC + '/tat', quyen=QUYEN)
def tat(x):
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
            don.append(pc.doc_don(o, pc.TIEN_TE[s['tien_te']]))
        except (ValueError, KeyError, TypeError, AttributeError):
            hong += 1
    sp, nv = {}, pc.ds_nv(x.db)
    for d in (d for n in don for d in n['dong']):
        g = sp.setdefault(d['ma_ngoai'], {'ten': d['ten'], 'so': 0, 'ma': None})
        g['so'] += d['so_luong']
        if g['ma'] is None:
            g['ma'] = pc.tim_sp(x.db, d)
    chua = sorted((g for g in sp.values() if not g['ma']), key=lambda g: -g['so'])
    tt = Counter(n['tt'] for n in don)
    return {'tong': max(tong, len(tho)), 'doc': len(tho), 'hong': hong, 'tt': [[k, tt[k]] for k in core.DON_TT if tt[k]], 'so_sp': len(sp), 'sp_chua': [[g['ten'], g['so']] for g in chua[:20]], 'so_sp_chua': len(chua),
            'che': sum(not n['sdt'] and n['tt'] != pc.HUY for n in don), 'nv_chua': sorted({n['nv_ten'] or 'Không tên' for n in don if n['nv'] and not nv.get(n['nv'], {}).get('uid')}),
            'mau': [{k: n[k] for k in ('ma', 'tao', 'tong', 'tt')} for n in don[:5]]}


@route('POST', GOC + '/bat', quyen=QUYEN)
def bat(x):
    shop, ngay = chuoi(x.body.get('shop'), 30), _ngay(x)
    s = _hoi(lambda g: _chon_cua_hang(g, shop))
    ghi_cau_hinh(x.db, pc.NGUON, pc.cau_hinh_bat(cau_hinh(x.db, pc.NGUON), s, ngay))
    nhat_ky(x.db, x.user['id'], 'Kết nối Pancake', f"Bật với cửa hàng {s['ten']}, lấy lùi {ngay} ngày")
    x.db.commit()  # vòng kéo phải thấy cấu hình mới trước khi được đánh thức
    pc.danh_thuc()
    return {'ok': True}


@route('POST', GOC + '/ngay', quyen=QUYEN)
def lay_ngay(x):
    if not cau_hinh(x.db, pc.NGUON).get('bat'):
        raise Loi('Kết nối đang tắt')
    _khoa()
    pc.danh_thuc()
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
        raise Loi('Không tìm thấy sản phẩm Pancake này', 404)
    x.db.execute('UPDATE sp_ngoai SET ma=? WHERE nguon=? AND ma_ngoai=?', (ma, pc.NGUON, ngoai))
    n = pc.ghi_lai(x.db, lambda n: any(d['ma_ngoai'] == ngoai for d in n['dong'])) if ma else 0
    nhat_ky(x.db, x.user['id'], 'Kết nối Pancake', f"Khớp {cu['ten']} với {ma or '(bỏ khớp)'}")
    return {'so_don': n, 'giu_cu': bool(cu['ma']) and cu['ma'] != ma}  # đơn đã vào với mã cũ thì giữ nguyên, tới khi Pancake sửa đơn đó


@route('POST', GOC + '/nv', quyen=QUYEN)
def noi_nv(x):
    ma, uid, nv = chuoi(x.body.get('id'), 80), doc_int(x.body.get('uid'), 'Nhân viên') or None, pc.ds_nv(x.db)
    if ma not in nv:
        raise Loi('Không tìm thấy nhân viên Pancake này', 404)
    if uid and not x.db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (uid,)).fetchone():
        raise Loi('Chọn nhân viên đang làm việc')
    nv[ma]['uid'] = uid
    ghi_cau_hinh(x.db, pc.NGUON + '_nv', nv)
    nhat_ky(x.db, x.user['id'], 'Kết nối Pancake', f"Nối nhân viên {nv[ma]['ten']}" if uid else f"Bỏ nối nhân viên {nv[ma]['ten']}")
    return {'so_don': pc.ghi_lai(x.db, lambda n: n['nv'] == ma) if uid else 0}


# ---------- Đơn cần xử lý ----------
@route('GET', GOC + '/can', quyen=QUYEN)
def ds_can(x):
    kq = _trang(x, 'nguon_don d LEFT JOIN nguon_cho c USING(nguon,shop,ma_ngoai)', f"nguon=? AND d.loi NOT IN('','{pc.BO_QUA}')", [pc.NGUON],
                'shop,ma_ngoai,d.loi,d.luc,c.du_lieu', 'd.luc DESC, ma_ngoai')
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
        nhat_ky(x.db, x.user['id'], 'Kết nối Pancake', f'Bỏ qua đơn {k[2]}')
        return {'ok': True}
    sdt = chuan_sdt(x.body.get('phone'))
    if not sdt:
        raise Loi('Số điện thoại chưa đúng')
    if not d['du_lieu']:
        raise Loi('Đơn này cần sửa ở Pancake, CRM sẽ tự đọc lại')
    pc.ghi_don(x.db, {**cau_hinh(x.db, pc.NGUON), 'shop': k[1]}, json.loads(d['du_lieu']), lai=True, sdt=sdt)
    nhat_ky(x.db, x.user['id'], 'Kết nối Pancake', f'Nhập số điện thoại cho đơn {k[2]}')
    return {'ok': True}


threading.Thread(target=pc.vong_lap, daemon=True).start()
