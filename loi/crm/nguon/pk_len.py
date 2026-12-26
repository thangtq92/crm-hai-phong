"""Cho màn Lên đơn: combo của POS Cake để sale tự chọn, hãng vận chuyển đang nối và bảng phí quản lý khai.

Combo không tự áp: POS Cake giữ cả combo giá cũ lẫn giá mới của cùng một món, máy tự lấy mức rẻ nhất là bán nhầm giá cũ.
POS Cake không có lệnh hỏi phí giao theo hãng, nên bảng phí nằm ở CRM.
"""
import datetime as dt
import json

from .. import du_an, hang as hang_
from ..core import Loi, chuoi, doc_int, rows
from . import cau_hinh, ghi_cau_hinh, pancake as pc, pk_day, pk_di

MA_PHI = 'pancake_phi'  # {id hãng: [{ten, phi, mien_tu}]}
GOI_TOI_DA = 20


# ---------- Combo ----------
def _danh_muc(db):
    """({mã: sản phẩm đang bán}, {id biến thể: dòng}, {id sản phẩm POS: {mã}})."""
    kho, bt, sp = {s['ma']: s for s in hang_.danh_muc(db)}, {}, {}
    for r in rows(db.execute('SELECT b.id,b.sp,b.mau,b.size,s.ma FROM pos_bt b JOIN sp_ngoai s ON s.ma_ngoai=b.id AND s.nguon=? WHERE b.ngung=0', (pc.NGUON,))):
        if r['ma'] in kho:
            bt[r['id']] = r
            sp.setdefault(r['sp'], set()).add(r['ma'])
    return kho, bt, sp


def _mon(m, kho, bt, sp):
    """Món của combo → {ma, mau_sac, size, sl}, None nếu CRM không biết chắc là hàng nào. Màu, size để trống là loại nào cũng được."""
    d = {'ma': '', 'mau_sac': '', 'size': '', 'sl': m['sl']}
    if m['loai'] == 'sp' and len(sp.get(m['id'], ())) == 1:
        d['ma'] = next(iter(sp[m['id']]))
    elif m['loai'] == 'bt' and m['id'] in bt:
        r = bt[m['id']]
        d['ma'] = r['ma']
        for loai, cot in (('mau_sac', 'mau'), ('size', 'size')):
            if loai in du_an.D['bien_the'] and r[cot]:
                d[loai] = du_an.luat().chuan_bien_the(loai, r[cot], kho[r['ma']][loai])
    return d if d['ma'] else None


def _doc(d, kho, bt, sp):
    """(combo dùng được, '') hoặc (None, vì sao không)."""
    mon, tang = ([_mon(m, kho, bt, sp) for m in d[k]] for k in ('mon', 'tang'))
    if not mon:
        return None, 'chưa có sản phẩm nào'
    if d['so_mon'] != len(mon) or None in mon or None in tang:
        return None, 'có món đã ngừng bán hoặc chọn theo nhóm hàng'
    le, bot = sum(kho[m['ma']]['gia'] * m['sl'] for m in mon), d.get('bot') or {}
    if any(kho[m['ma']]['gia'] <= 0 for m in mon):
        return None, 'có món chưa có giá bán lẻ'
    if d['gia']:
        gia = d['gia']
    elif bot.get('pt'):
        giam = round(le * bot['pt'] / 100)
        gia = le - (min(giam, bot['toi_da']) if bot.get('toi_da') else giam)
    else:
        gia = le - bot.get('tien', 0) if bot.get('tien') else 0
    if gia <= 0:
        return None, 'chưa có giá'
    if gia > le:
        return None, 'giá cao hơn mua lẻ'
    return {'ten': d['ten'], 'gia': gia, 'le': le, 'bot': le - gia, 'mon': mon, 'tang': tang, 'ship': bool(d['ship']), 'den': d['den'][:10], 'dk': d['dk']}, ''


def combo(db):
    """(combo đang chạy dùng được, [{ten, vi}] combo đang chạy mà CRM không dùng được)."""
    nay, (kho, bt, sp) = dt.datetime.now(pc.VN).strftime('%Y-%m-%dT%H:%M:%S'), _danh_muc(db)
    ds, bo, kho_xuat = [], [], str(cau_hinh(db, pk_day.MA_CH).get('kho') or '')
    for r in db.execute("SELECT id,du_lieu FROM pos_uu_dai WHERE loai='combo' ORDER BY id"):
        d = json.loads(r['du_lieu'])
        if not d['bat'] or (d['den'] and d['den'] < nay) or d['tu'] > nay:
            continue
        c, vi = _doc(d, kho, bt, sp) if not d['kho'] or not kho_xuat or kho_xuat in d['kho'] else (None, 'chỉ áp dụng ở kho khác')
        if c:
            ds.append({'id': r['id'], **c})
        else:
            bo.append({'ten': d['ten'], 'vi': vi})
    return ds, bo


def _lay_mon(kho, m, can):
    """Rút `can` món đúng loại m khỏi phần còn lại của đơn. Trả số còn thiếu."""
    for d in kho:
        if can and d['ma'] == m['ma'] and all(not m[k] or d[k] == m[k] for k in ('mau_sac', 'size')):
            n = min(can, d['so_luong'])
            d['so_luong'] -= n
            can -= n
    return can


def tinh(db, dong, ship, chon):
    """Ưu đãi của các combo sale đã chọn, cùng dạng với san_pham.tinh. chon = [{id, so_luong}]; giá lấy ở CRM, không tin số trình duyệt gửi."""
    if not isinstance(chon, list) or len(chon) > 30 or not all(isinstance(c, dict) for c in chon):
        raise Loi('Danh sách combo chưa đúng')
    co, bo = {c['id']: c for c in combo(db)[0]}, {}
    for c in chon:
        k = chuoi(c.get('id'), 80)
        if k not in co:
            raise Loi('Có combo vừa hết hạn hoặc đổi ở POS Cake. Chọn lại combo', 409)
        bo[k] = bo.get(k, 0) + doc_int(c.get('so_luong'), 'Số bộ combo', 1, 99)
    con = [dict(d) for d in dong]
    can = [(co[k], m, m['sl'] * n) for k, n in bo.items() for m in co[k]['mon']]
    for c, m, n in sorted(can, key=lambda x: not (x[1]['mau_sac'] or x[1]['size'])):  # món đòi đúng loại lấy trước
        if _lay_mon(con, m, n):
            raise Loi(f"Đơn chưa đủ món của {c['ten']}. Bỏ combo rồi chọn lại")
    ds = [{'id': f'pos-{k}', 'loai': 'combo', 'ten': co[k]['ten'] + (f' x{n}' if n > 1 else ''), 'so_luong': n, 'tien': co[k]['bot'] * n, 'ship': 0,
           'tang': [{'ma': t['ma'], 'so_luong': t['sl'] * n} for t in co[k]['tang']]} for k, n in bo.items()]
    mien = next((d for d, k in zip(ds, bo) if co[k]['ship']), None)
    if mien:
        mien['ship'] = ship
    return {'tien': sum(d['tien'] for d in ds), 'ship': ship if mien else 0, 'tang': [t for d in ds for t in d['tang']], 'ds': ds}


# ---------- Hãng vận chuyển, bảng phí ----------
def hang(db):
    """Hãng đã nối tài khoản ở POS Cake kèm bảng phí."""
    phi = cau_hinh(db, MA_PHI)
    return [{'id': h['id'], 'ten': h['ten'], 'goi': phi.get(h['id'], [])} for h in pk_di.ds_hang(db) if h['tk']]


def ten_hang(db, k):
    """Tên hãng sale chọn cho đơn, '' nếu không chọn."""
    k = chuoi(k, 40)
    ten = next((h['ten'] for h in hang(db) if h['id'] == k), '')
    if k and not ten:
        raise Loi('Hãng vận chuyển này không còn nối ở POS Cake. Chọn hãng khác', 409)
    return ten


def thuc_te(db):
    """{tên hãng: (số đơn, phí hãng thu trung bình)} của các đơn đã có phí, để quản lý khai bảng phí cho sát."""
    return {r[0]: (r[1], round(r[2])) for r in db.execute("""SELECT o.van_chuyen, COUNT(*), AVG(p.phi_vc) FROM orders o JOIN don_pos p ON p.order_id=o.id
        WHERE p.phi_vc>0 AND o.van_chuyen<>'' GROUP BY 1""")}


def luu_phi(db, bang):
    """bang = {id hãng: [{ten, phi, mien_tu}]}. Hãng không gửi lên thì giữ nguyên."""
    if not isinstance(bang, dict):
        raise Loi('Bảng phí chưa đúng')
    ten, moi = {h['id']: h['ten'] for h in hang(db)}, cau_hinh(db, MA_PHI)
    for k, ds in bang.items():
        if k not in ten or not isinstance(ds, list) or len(ds) > GOI_TOI_DA:
            raise Loi('Bảng phí chưa đúng')
        goi = []
        for g in ds:
            g = g if isinstance(g, dict) else {}
            t = chuoi(g.get('ten'), 60)
            if not t:
                raise Loi(f'{ten[k]}: có dòng chưa ghi tên dịch vụ')
            if t.lower() in {x['ten'].lower() for x in goi}:
                raise Loi(f'{ten[k]}: dịch vụ {t} bị ghi hai lần')
            if g.get('phi') in (None, ''):
                raise Loi(f'{ten[k]}: nhập phí của {t}, miễn phí thì ghi 0')
            goi.append({'ten': t, 'phi': doc_int(g['phi'], f'Phí {t}', 0, 10**7), 'mien_tu': doc_int(g.get('mien_tu') or 0, 'Miễn phí từ', 0, 10**9)})
        moi[k] = goi
    ghi_cau_hinh(db, MA_PHI, moi)
