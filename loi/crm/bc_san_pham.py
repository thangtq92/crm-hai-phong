"""Báo cáo Sản phẩm, tính từ dòng đơn. Chỉ tính đơn hiệu lực tạo trong kỳ, không tính đơn cũ nhập từ tệp (đơn cũ không ghi mã hàng).

Tiền từng sản phẩm: tiền hàng sau giảm giá, phần giảm chia theo giá trị từng dòng trong đơn. Phí giao không tính vào sản phẩm nào.
Vậy tổng tiền các sản phẩm + phí giao = doanh thu.
Món POS Cake chưa khớp mã: phần tiền của món đó nằm ở dòng "Chưa ghi mã", không dồn sang món đã khớp.
Đơn đổi hàng: món khách trả lại đã trừ khỏi số món (don_dong.tra), món đổi lấy được cộng vào; tiền thu thêm tính cho món đổi lấy; không đếm vào số đơn.
"""
import json
from collections import Counter
from itertools import combinations

from . import don_pos, du_an, hang
from .bc_chung import TOP_SP
from .bc_chung import DON, MUA, Ky
from .core import bo_dau, route, rows
from .doanh_so import MUA_LAI

KHOANG = ((15, 'Tới 15 ngày'), (30, '16–30 ngày'), (45, '31–45 ngày'), (60, '46–60 ngày'), (90, '61–90 ngày'), (10**6, 'Trên 90 ngày'))
SO_MAU = 5      # biểu đồ có 5 màu: nhiều mã hơn thì 4 mã bán chạy và "Khác"
KHAC = '*'
TOI_DA_BANG = 300


def chia_tien(gia_tri, con):
    """Chia số tiền con theo tỉ lệ gia_tri, cộng lại đúng bằng con, không lệch đồng nào."""
    tong = sum(gia_tri)
    if not tong:
        gia_tri, tong = [1] * len(gia_tri), len(gia_tri)
    kq, da, cong = [], 0, 0
    for g in gia_tri:
        cong += g
        toi = round(con * cong / tong)
        kq.append(toi - da)
        da = toi
    return kq


def _giua(ds):
    ds = sorted(ds)
    n = len(ds)
    return None if not n else ds[n // 2] if n % 2 else round((ds[n // 2 - 1] + ds[n // 2]) / 2)


def tien_la(db, dk, a):
    """{mã đơn: tiền các món chưa khớp mã}, đọc từ bản đơn POS Cake đang chờ khớp. Món cố ý không theo dõi thì không tính. dk, a: điều kiện trên orders o."""
    if not don_pos.co():
        return {}
    # CROSS JOIN: lọc đơn theo ngày trước, đừng đọc hết nguon_cho. IN chứ không JOIN sp_ngoai: thiếu thống kê thì SQLite đi từ mã, tách lại JSON cho từng mã
    return dict(tuple(r) for r in db.execute(f"""SELECT o.id, SUM(json_extract(j.value,'$.so_luong')*json_extract(j.value,'$.gia')) FROM orders o CROSS JOIN don_pos p ON p.order_id=o.id
          CROSS JOIN nguon_cho n ON n.nguon='pancake' AND n.shop=p.shop AND n.ma_ngoai=p.ma CROSS JOIN json_each(n.du_lieu,'$.dong') j
          WHERE {dk} AND json_extract(j.value,'$.ma_ngoai') IN(SELECT ma_ngoai FROM sp_ngoai WHERE nguon='pancake' AND ma='') GROUP BY 1""", a))


def _lay(db, k, truoc):
    """[đơn], mỗi đơn có dong = [[mã, màu, size, số món, tiền]] và ma = tập mã."""
    w, a = k.trong('o.created', truoc)
    s, b = k.cua('o.user_id')
    nk = du_an.D['nhom_khach']
    nhom = f"c.{nk['khoa']}" if nk and not truoc else "''"
    ds = {r['id']: dict(r, dong=[]) for r in db.execute(f"""SELECT o.id, substr(o.created,1,10) ngay, o.subtotal, o.subtotal-o.discount con, o.ship, o.loai='Bán' ban,
          {'0' if truoc else MUA_LAI} mua_lai, {nhom} nhom FROM orders o{' LEFT JOIN customers c ON c.id=o.customer_id' if nk and not truoc else ''}
        WHERE {DON} AND {w}{s} ORDER BY o.id""", [*a, *b])}
    for oid, *d in db.execute(f"""SELECT d.order_id, d.ma, d.mau_sac, d.size, d.so_luong-d.tra, d.so_luong*d.gia FROM orders o JOIN don_dong d ON d.order_id=o.id
            WHERE {DON} AND {w}{s} ORDER BY d.id""", [*a, *b]):
        ds[oid]['dong'].append(d)
    la = tien_la(db, f'{DON} AND {w}{s}', [*a, *b])
    for d in ds.values():
        if not d['dong']:  # đơn không ghi món nào: giữ tiền ở dòng "Chưa ghi mã" để tổng vẫn khớp doanh thu
            d['dong'] = [['', '', '', 0, 0]]
        # Không vượt phần tiền hàng còn ngoài các dòng đã khớp: có người sửa món trong CRM thì bản chờ khớp đã cũ
        elif (them := min(la.get(d['id']) or 0, d['subtotal'] - sum(g[4] for g in d['dong']))) > 0:
            d['dong'].append(['', '', '', 0, them])
        for g, t in zip(d['dong'], [d['con']] if len(d['dong']) == 1 else chia_tien([g[4] for g in d['dong']], d['con'])):
            g[4] = t
        d['ma'] = frozenset(g[0] for g in d['dong'] if g[0])
    return list(ds.values())


def _theo_ma(ds):
    kq = {}
    for d in ds:
        for ma, _, _, n, t in d['dong']:
            g = kq.get(ma) or kq.setdefault(ma, dict(mon=0, tien=0, don=0))
            g['mon'] += n
            g['tien'] += t
        if d['ban']:
            for ma in d['ma']:
                kq[ma]['don'] += 1
    return kq


def _bo():
    """(tên, tập mã) của combo nhiều món nhất; dự án không có combo thì None."""
    c = max(du_an.D['combo'], key=lambda c: len(c['dong']), default=None)
    return (c['ten'], frozenset(c['dong'])) if c and len(c['dong']) > 1 else None


def _tong(ds, sp, bo):
    mua = [d for d in ds if d['ban']]
    return dict(so_don=len(mua), so_doi=len(ds) - len(mua), mon=sum(g['mon'] for g in sp.values()), tien=sum(d['con'] for d in ds), ship=sum(d['ship'] for d in ds),
                bo=sum(bo[1] <= d['ma'] if bo else len(d['ma']) > 1 for d in mua))


def _mua_cung(mua, nhieu, ngan):
    """Ít mã: từng tổ hợp mua trong một đơn. Nhiều mã: các cặp hay đi cùng nhau và các combo. Tổ hợp trùng combo thì lấy tên combo."""
    combo, dem, tien = {frozenset(c['dong']): c['ten'] for c in reversed(du_an.D['combo']) if len(c['dong']) > 1}, Counter(), Counter()
    lon = [c for c in combo if len(c) > 2]
    for d in mua:
        if nhieu:
            nhom = [frozenset(c) for c in combinations(sorted(d['ma']), 2)] + [c for c in lon if c <= d['ma']]
        else:
            nhom = [d['ma']] if d['ma'] else []
        for m in nhom:
            dem[m] += 1
            tien[m] += d['con']
    kq = [dict(mon=[m for m in ngan if m in b], so_don=n, tien=tien[b], combo=combo.get(b, '')) for b, n in dem.items()]
    for g in kq:
        g['ten'] = g['combo'] or ('Chỉ ' if len(g['mon']) == 1 else '') + ', '.join(ngan[m] for m in g['mon'])
    return sorted(kq, key=lambda g: (-g['so_don'], -g['tien'], g['ten']))[:10]


def _co_mon(ds, cot):
    dem = Counter(m for d in ds for m in d['ma'])
    return dict(so_don=len(ds), co={m: dem[m] for m in cot})


def _theo_nhom(mua, cot):
    """Khách nhóm nào mua món nào, theo ô dự án chọn để chia nhóm khách. Khách thuộc hai nhóm thì đơn được tính ở cả hai dòng."""
    nk = du_an.D['nhom_khach']
    if not nk:
        return None
    o, kho = du_an.O[nk['khoa']], {}
    lc = o.get('lua_chon')
    for d in mua:
        v = d['nhom']
        for t in json.loads(v or '[]') if o['kieu'] == 'nhieu' else [v] if v not in (None, '') else []:
            if o['kieu'] != 'nhieu' or t in lc:
                kho.setdefault(t, []).append(d)
    ds = sorted((dict(ten=lc[t] if o['kieu'] == 'nhieu' else str(t), **_co_mon(g, cot)) for t, g in kho.items()), key=lambda g: (-g['so_don'], g['ten']))
    return dict(ten=nk.get('ten') or o['ten'], ds=ds[:12])


def _bien_the(ds, i):
    kho = {}
    for d in ds:
        for g in d['dong']:
            if g[0]:
                o = kho.setdefault(g[i], [0, 0])
                o[0] += g[3]
                o[1] += g[4]
    kq = [dict(ten=t or 'Chưa ghi', mon=n, tien=v) for t, (n, v) in sorted(kho.items(), key=lambda g: (-g[1][0], g[0])) if n or v]
    con = kq[10:]
    return kq[:10] + ([dict(ten=f'{len(con)} loại khác', mon=sum(g['mon'] for g in con), tien=sum(g['tien'] for g in con))] if con else [])


@route('GET', '/api/bao_cao/san_pham', quyen='bc_san_pham')
def san_pham(x):
    k, dm = Ky(x), hang.danh_muc(x.db, True)
    ten, ngan = {d['ma']: d['ten'] or d['ma'] for d in dm}, {d['ma']: d['ngan'] for d in dm}
    nhieu, bo = len(dm) > TOP_SP, _bo()
    nay, truoc = _lay(x.db, k, False), _lay(x.db, k, True)
    sp, sp0, su_co, su_co0 = _theo_ma(nay), _theo_ma(truoc), _su_co(x, k, ten), _su_co(x, k, ten, True)
    for m in {*sp, *sp0}:
        ten.setdefault(m, m or 'Chưa ghi mã')
        ngan.setdefault(m, ten[m])

    # Bảng đủ các mã: ít mã thì theo thứ tự danh mục, nhiều thì mã bán chạy trước
    ban = {d['ma'] for d in dm if d['dang_ban']} if not nhieu else set()
    ma = [m for m in ten if m in sp or m in sp0 or m in ban or m in su_co]
    if nhieu:
        ma.sort(key=lambda m: (-sp.get(m, {}).get('mon', 0), -sp.get(m, {}).get('tien', 0), m))
    khong = dict(mon=0, tien=0, don=0)
    bang = [dict(ma=m, ten=ten[m], **sp.get(m, khong), truoc=sp0.get(m, khong)['mon'], su_co=su_co.get(m, dict(so=0, nang=0, dang_mo=0))) for m in ma]

    # Cột của biểu đồ
    co = [m for m in ma if m]
    la = '' in sp  # tiền chưa ghi mã cũng phải có cột, để cộng biểu đồ bằng ô tổng
    cot = co if len(co) + la <= SO_MAU else sorted((m for m in co if m in sp), key=lambda m: (-sp[m]['mon'], m))[:SO_MAU - 1]
    con = len(co) > len(cot)
    gop = con or la
    vt = {m: i for i, m in enumerate(cot)}
    ngay = {n: [[0, 0] for _ in range(len(cot) + gop)] for n in k.ngay()}
    for d in nay:
        o = ngay[d['ngay']]
        for m, _, _, n, t in d['dong']:
            if m in vt or gop:
                g = o[vt.get(m, -1)]
                g[0] += n
                g[1] += t

    mua, mua0, kieu = [d for d in nay if d['ban']], [d for d in truoc if d['ban']], []
    for i, chu in ((3, 'Từ 3 loại'), (2, 'Hai loại'), (1, 'Một loại'), (0, 'Chưa ghi mã')):
        g, g0 = ([d for d in ds if min(len(d['ma']), 3) == i] for ds in (mua, mua0))
        if not i and not g and not g0:
            continue
        kieu.append(dict(ten=chu, so_don=len(g), mon=sum(x[3] for d in g for x in d['dong']), tien=sum(d['con'] for d in g), truoc=len(g0)))

    def tong(ds, sp, sc):
        return {**_tong(ds, sp, bo), 'su_co': sum(g['so'] for g in sc.values())}
    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'nhieu_ma': nhieu, 'sp': [[m, ten[m], ngan[m]] for m in cot] + ([[KHAC, 'Khác', 'khác'] if con else [KHAC, 'Chưa ghi mã', 'chưa ghi mã']] if gop else []),
            'tong': {'nay': tong(nay, sp, su_co), 'truoc': tong(truoc, sp0, su_co0)}, 'ten_bo': f'Đơn mua {bo[0]}' if bo else 'Đơn từ 2 mã',
            'bang': bang[:TOI_DA_BANG], 'so_ma': len(bang), 'ma_ban': sum(bool(m) and g['mon'] > 0 for m, g in sp.items()), 'su_co_nhieu': su_co.get('', dict(so=0, nang=0, dang_mo=0)),
            'ngay': [[n, *v] for n, v in ngay.items()], 'kieu': kieu, 'to_hop': _mua_cung(mua, nhieu, ngan),
            'nhom': _theo_nhom(mua, cot), 'dau': _co_mon([d for d in mua if not d['mua_lai']], cot), 'lai': _co_mon([d for d in mua if d['mua_lai']], cot),
            'bien_the': {b: _bien_the(nay, i) for b, i in (('mau_sac', 1), ('size', 2)) if b in du_an.D['bien_the']}, 'dung': _dung(x, k, cot, ten)}


def _dung(x, k, cot, ten):
    """Từ ngày khách nhận đơn trước tới ngày đặt đơn sau, với các đơn mua lại trong kỳ. Đơn trước chưa giao xong lúc đặt thêm thì bỏ, vì chưa dùng."""
    w, b = k.trong('o.created')
    s, a = k.cua('o.user_id')
    ds = rows(x.db.execute(f"""SELECT CAST(julianday(substr(o.created,1,10))-julianday(t.delivered) AS INTEGER) ngay, t.id
        FROM orders o JOIN orders t ON t.id=(SELECT p.id FROM orders p WHERE p.customer_id=o.customer_id AND p.id<>o.id AND p.loai='Bán' AND p.status='Giao thành công'
          AND p.delivered<>'' AND p.created<o.created AND p.delivered<substr(o.created,1,10) ORDER BY p.delivered DESC, p.id DESC LIMIT 1)
        WHERE {MUA} AND {w}{s}""", [*b, *a]))
    khoang, thap = [], -1
    for n, chu in KHOANG:
        khoang.append(dict(ten=chu, so=sum(thap < d['ngay'] <= n for d in ds)))
        thap = n
    co = {}
    for oid, m in x.db.execute('SELECT DISTINCT order_id,ma FROM don_dong WHERE order_id IN(SELECT value FROM json_each(?))', (json.dumps([d['id'] for d in ds]),)):
        co.setdefault(oid, set()).add(m)
    sp = []
    for m in cot:
        g = [d['ngay'] for d in ds if m in co.get(d['id'], ())]
        sp.append(dict(ten=ten[m], so=len(g), ngay=_giua(g)))
    return dict(so=len(ds), ngay=_giua([d['ngay'] for d in ds]), khoang=khoang, sp=sp)


def _su_co(x, k, ten, truoc=False):
    """{mã: số sự cố} xảy ra trong kỳ, theo người phụ trách khách. Chữ ghi không chỉ đúng một sản phẩm thì vào mã ''."""
    w, b = k.trong('i.occurred', truoc)
    s, a = k.cua('c.owner_id')
    kq, ghep = {}, hang.ghep_ten(ten)
    for r in x.db.execute(f"""SELECT i.product, i.ma, i.severity='Nặng' nang, i.status='Đang xử lý' mo FROM incidents i JOIN customers c ON c.id=i.customer_id
        WHERE {w}{s}""", [*b, *a]):
        g = kq.setdefault(ghep(r['ma'] or r['product']), dict(so=0, nang=0, dang_mo=0))
        g['so'] += 1
        g['nang'] += r['nang']
        g['dang_mo'] += r['mo']
    return kq
