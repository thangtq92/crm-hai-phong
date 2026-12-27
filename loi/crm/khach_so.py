"""Sổ khách: mỗi khách một dòng số liệu tính từ mọi đơn của khách đó. Dùng cho tìm tên, báo cáo Khách vắng, Chăm lại khách hàng.

Chỉ giữ thứ không phụ thuộc ngày hôm nay và không phụ thuộc bộ lọc. Người giữ khách, khu vực, trạng thái khách đọc thẳng từ customers lúc xem."""
import json

from . import core, khach_vang as kv, san_so
from .core import bo_dau
from .doanh_so import CHUA_LEN, CON_HIEU_LUC, MUA

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS khach_so(id INTEGER PRIMARY KEY, ten TEXT NOT NULL DEFAULT '', kv TEXT NOT NULL DEFAULT '', kv_moc TEXT NOT NULL DEFAULT '', ban_dau TEXT NOT NULL DEFAULT '',
  ban_huy INTEGER NOT NULL DEFAULT 0, ban_sau INTEGER NOT NULL DEFAULT 0, mua_dau TEXT NOT NULL DEFAULT '', mua_sau TEXT NOT NULL DEFAULT '', mon_lai INTEGER NOT NULL DEFAULT 0,
  lan_luc TEXT NOT NULL DEFAULT '', lan_don INTEGER NOT NULL DEFAULT 0, lan TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS khach_mon(id INTEGER NOT NULL, ma TEXT NOT NULL, dau INTEGER NOT NULL, PRIMARY KEY(id, ma)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS don_tim(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, ten TEXT NOT NULL, phone TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS dt_khach ON don_tim(customer_id);
CREATE INDEX IF NOT EXISTS dt_sdt ON don_tim(phone);
"""
# Một lần mua, tính cả đơn cũ. Xem bc_cham_lai_khach_hang.py
LAN_MUA = f"o.loai='Bán' AND o.{CON_HIEU_LUC} AND NOT {CHUA_LEN}"
_COT = ('id', 'ten', 'kv', 'kv_moc', 'ban_dau', 'ban_huy', 'ban_sau', 'mua_dau', 'mua_sau', 'mon_lai', 'lan_luc', 'lan_don', 'lan')
_LUU = f"""INSERT INTO khach_so({','.join(_COT)}) VALUES({','.join('?' * len(_COT))}) ON CONFLICT(id) DO UPDATE SET {','.join(f'{c}=excluded.{c}' for c in _COT[1:])}
    WHERE ({','.join(_COT[1:])}) IS NOT ({','.join('excluded.' + c for c in _COT[1:])})"""
TRONG = 'o.customer_id IN(SELECT value FROM json_each(?))'
# Mẫu tìm cho core.dk_tim: tên khách, và người nhận khi khác tên hoặc khác số của khách
TIM_TEN, TIM_NHAN = 'c.id IN(SELECT id FROM khach_so WHERE {})', 'o.id IN(SELECT id FROM don_tim WHERE {})'


def _vang(don):
    """Phần của báo cáo Khách vắng: nhóm chăm và mốc ngày, lượt đặt đầu, lần mua đầu và lần mua vào ngày khác liền sau."""
    loai, moc = kv.goc(don)
    ban = [d for d in don if d['ban']]
    mua = [d['created'][:10] for d in ban if d['con']]
    return (loai, moc, ban[0]['created'][:10] if ban else '', int(bool(ban) and ban[0]['tt'] == 'Hủy đơn'), int(any(d['con'] for d in ban[1:])),
            mua[0] if mua else '', next((m for m in mua if m > mua[0]), '') if mua else '')


def _lan_mua(db, ma):
    """{khách: [giờ lần đầu, số đơn đầu, [[ngày, tiền]], món lần một, món lần hai, tỉnh đọc từ đơn, phần để đọc ra kênh]}."""
    from .ban_do import CHUA_RO, tinh_cua
    kh, ve = {}, {}
    for r in db.execute(f"""SELECT o.id, o.customer_id kid, o.created, o.total, o.address, o.cua_hang, p.order_id co_pos, COALESCE(p.utm_nguon,'') utm_nguon, COALESCE(p.page_id,'') page_id, COALESCE(p.tinh,'') tinh
            FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id WHERE {TRONG} AND {LAN_MUA} ORDER BY o.created, o.id""", (ma,)):
        k, n = kh.get(r['kid']), r['created'][:10]
        if not k:
            t = next((i for i in (tinh_cua(r[c]) for c in ('tinh', 'address') if r[c]) if i != CHUA_RO), None)
            k = kh[r['kid']] = [r['created'], r['id'], [], {}, {}, t, [r['page_id'], r['utm_nguon'], r['cua_hang'], int(bool(r['co_pos']))]]
        if k[2] and k[2][-1][0] == n:
            k[2][-1][1] += r['total']
        else:
            k[2].append([n, r['total']])
        if len(k[2]) < 3:
            ve[r['id']] = k[2 + len(k[2])]
    for oid, m, n in db.execute(f"""SELECT d.order_id, d.ma, d.so_luong-d.tra FROM orders o JOIN don_dong d ON d.order_id=o.id
            WHERE {TRONG} AND {LAN_MUA} AND d.tang=0 AND d.ma<>'' ORDER BY o.id, d.id""", (ma,)):
        if oid in ve and n > 0:
            ve[oid][m] = ve[oid].get(m, 0) + n
    return kh


def _mon(db, ma):
    """{khách: ({mã: có ở lần mua đầu}, có mua vào ngày khác)}, chỉ đơn được tính là một lần mua."""
    kh = {}
    for kid, oid, ngay, m in db.execute(f"""SELECT o.customer_id, o.id, substr(o.created,1,10), d.ma FROM orders o JOIN don_dong d ON d.order_id=o.id
            WHERE {TRONG} AND {MUA} ORDER BY o.created, o.id""", (ma,)):
        k = kh.setdefault(kid, [oid, ngay, {}, 0])
        k[2][m] = k[2].get(m) or int(oid == k[0])
        k[3] = int(ngay > k[1])
    return kh


def tinh(db, ids):
    """Ghi lại dòng sổ của các khách này."""
    ma, don, tim = json.dumps(ids), {}, []
    ten = {r[0]: (bo_dau(r[1]), r[2]) for r in db.execute('SELECT id, name, phone FROM customers WHERE id IN(SELECT value FROM json_each(?))', (ma,))}
    for r in db.execute(f'SELECT {kv.COT}, o.receiver, o.phone FROM orders o WHERE {TRONG} ORDER BY o.created, o.id', (ma,)):
        don.setdefault(r['kh'], []).append(r)
        nhan = (bo_dau(r['receiver']), r['phone'])
        if nhan != ten.get(r['kh']):
            tim.append((r['id'], r['kh'], *nhan))
    lan, mon = _lan_mua(db, ma), _mon(db, ma)
    dong = []
    for i, (t, _) in ten.items():
        l = lan.get(i)
        dong.append((i, t, *_vang(don.get(i, [])), mon[i][3] if i in mon else 0, *((l[0], l[1], json.dumps(l[2:], ensure_ascii=False, separators=(',', ':'))) if l else ('', 0, ''))))
    db.execute('DELETE FROM khach_so WHERE id IN(SELECT value FROM json_each(?)) AND id NOT IN(SELECT value FROM json_each(?))', (ma, json.dumps(list(ten))))
    db.executemany(_LUU, dong)
    cu = {tuple(r) for r in db.execute('SELECT id, ma, dau FROM khach_mon WHERE id IN(SELECT value FROM json_each(?))', (ma,))}
    moi = {(i, m, d) for i, k in mon.items() if i in ten for m, d in k[2].items()}
    db.executemany('DELETE FROM khach_mon WHERE id=? AND ma=?', [d[:2] for d in cu - moi])
    db.executemany('INSERT INTO khach_mon(id,ma,dau) VALUES(?,?,?)', sorted(moi - cu))
    cu, moi = {tuple(r) for r in db.execute('SELECT id, customer_id, ten, phone FROM don_tim WHERE customer_id IN(SELECT value FROM json_each(?))', (ma,))}, set(tim)
    db.executemany('DELETE FROM don_tim WHERE id=?', [d[:1] for d in cu - moi])
    db.executemany('INSERT INTO don_tim(id,customer_id,ten,phone) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET customer_id=excluded.customer_id, ten=excluded.ten, phone=excluded.phone', sorted(moi - cu))


san_so.PHAN.append(tinh)
