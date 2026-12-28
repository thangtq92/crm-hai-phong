"""So hãng vận chuyển theo tỉnh, phần đầu các báo cáo Giao hàng ở mục Phân tích: tỉnh nào nên dùng hãng nào. Chỉ đọc và gợi ý, không đổi hãng của đơn nào.

Tính theo ngày đơn có kết quả (giao xong hoặc hoàn), nên đơn đang đi không lẫn vào. Tỷ lệ hoàn, đơn hoàn, đơn đã giao, số ngày giao lấy đúng cách tính của bc_tuy_chinh;
tỉnh gộp theo 34 tỉnh mới như Bản đồ giao hàng (ban_do). Ngưỡng đủ đơn và mức lệch ngẫu nhiên dùng chung với đề xuất tự động (bc_de_xuat)."""
import json
from statistics import mean, median

from . import ban_do
from .bc_chung import Ky
from .bc_de_xuat import DU_XONG, Z, _lech, _pt
from .bc_tuy_chinh import CS, QUYEN, VT, _duoc, _nap, _so_don
from .core import bo_dau, cong_ngay, route
from .doanh_so import TINH

SO_NGAY = 90      # chia theo tỉnh rồi theo hãng thì vài tuần không đủ đơn: kỳ ngắn hơn thì lấy đủ chừng này ngày
CHENH = 4         # điểm phần trăm, như đề xuất tự động: lệch ít hơn thì đổi hãng không đáng
CHENH_NGAY, CHENH_PHI = 1, .1  # hãng được gợi ý chậm hơn hoặc đắt hơn chừng này thì phải nói ra


def _tinh(db, ds):
    """{id đơn: số thứ tự tỉnh}. Ô tỉnh đọc được thì thôi, không thì mới tìm địa chỉ, một câu cho mọi đơn còn lại."""
    kq = {d['id']: ban_do.tinh_cua(d['r']['tinh'] or '') for d in ds}
    thieu = json.dumps([i for i, t in kq.items() if t == ban_do.CHUA_RO])
    for r in db.execute("SELECT o.id, '' tinh, o.address, c.area FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.id IN(SELECT value FROM json_each(?))", (thieu,)):
        kq[r['id']] = ban_do.tinh_don(r)
    return kq


def _o(o, xem_phi):
    """Số của một ô (tỉnh, hãng). Chưa đủ đơn thì không đưa tỷ lệ, ngày, phí; thiếu phí thì None, không phải 0."""
    n, du = o['giao_het'] + o['hoan'], o['giao_het'] + o['hoan'] >= DU_XONG
    kq = dict(ten=o['ten'], don=n, hoan=o['hoan'], du=int(du), tl=CS['tl_hoan'][3](o) if du else None, ngay=None, ngay_tb=None, ngay_n=len(o['ngay']), phi=None, phi_n=len(o['phi']) if xem_phi else 0)
    if du and o['ngay']:
        kq.update(ngay=round(median(o['ngay']), 1), ngay_tb=round(mean(o['ngay']), 1))
    if du and xem_phi and o['phi']:
        kq['phi'] = round(median(o['phi']))
    return kq


def _hon(a, b):
    """Hãng a hoàn thấp hơn hãng b rõ rệt, vượt mức dao động của mẫu."""
    d, z = _lech(b['hoan'], b['don'], a['hoan'], a['don'])
    return d >= CHENH and z >= Z


def ket_luan(hang, xem_phi):
    """Các ô của một tỉnh → {kl, nen, kem, luu_y}. nen: hãng nên dùng, hoặc các hãng tương đương; kem: hãng hoàn cao hơn rõ."""
    du = [h for h in hang if h['du']]
    if len(du) < 2:
        return dict(kl='mot_hang' if du else 'chua_du', nen=[], kem=[], luu_y=[])
    kem = [h for h in du if any(_hon(k, h) for k in du)]
    con = [h for h in du if h not in kem]
    # Gợi ý một hãng chỉ khi nó hơn rõ TỪNG hãng còn lại, không suy bắc cầu
    if len(con) > 1 or not all(_hon(con[0], h) for h in kem):
        return dict(kl='tuong_duong', nen=[h['ten'] for h in con], kem=[h['ten'] for h in kem], luu_y=[])
    a, luu_y = con[0], [f"Hoàn {_pt(con[0]['hoan'], con[0]['don'])}, " + ', '.join(f"{h['ten']} {_pt(h['hoan'], h['don'])}" for h in kem)]
    cham = [h['ten'] for h in kem if a['ngay'] is not None and h['ngay'] is not None and a['ngay'] - h['ngay'] >= CHENH_NGAY]
    if cham:
        luu_y.append(f"Giao chậm hơn {', '.join(cham)}")
    if xem_phi:
        dat = [h['ten'] for h in kem if a['phi'] and h['phi'] and a['phi'] > h['phi'] * (1 + CHENH_PHI)]
        thieu = [h['ten'] for h in (a, *kem) if not h['phi']]
        luu_y += [f"Phí cao hơn {', '.join(dat)}"] * bool(dat) + [f"Thiếu phí của {', '.join(thieu)} nên chưa so được phí"] * bool(thieu)
    return dict(kl='goi_y', nen=[a['ten']], kem=[h['ten'] for h in kem], luu_y=luu_y)


def so_sanh(x, k, xem_phi):
    """Mọi đơn Bán có kết quả trong kỳ, gom theo tỉnh rồi theo hãng."""
    ds = [d for d in _nap(x, k, moc='xong') if d['r']['ban'] and d['r']['tt'] in ('Giao thành công', 'Hoàn hàng') and not d['r']['de_so']]
    tinh, bang, thieu = _tinh(x.db, ds), {}, dict(khong_hang=0, khong_tinh=0)
    for d in ds:
        g, ten, t = _so_don(d, {}), (d['r']['van_chuyen'] or '').strip(), tinh[d['id']]
        thieu['khong_hang'] += not ten
        thieu['khong_tinh'] += bool(ten) and t == ban_do.CHUA_RO  # mỗi đơn chỉ nằm ở một ô thiếu
        if not ten or t == ban_do.CHUA_RO:
            continue
        o = bang.setdefault(t, {}).setdefault(bo_dau(ten), dict(ten=ten, giao_het=0, hoan=0, ngay=[], phi=[]))
        o['giao_het'] += g[VT['giao_het']]
        o['hoan'] += g[VT['hoan']]
        if g[VT['giao_n']]:
            o['ngay'].append(g[VT['giao_ngay']])
        if g[VT['don_phi']]:
            o['phi'].append(g[VT['phi']])
    dong = []
    for t, cac in bang.items():
        hang = sorted((_o(o, xem_phi) for o in cac.values()), key=lambda h: (-h['du'], -h['don'], h['ten']))
        dong.append(dict(tinh=ban_do.TEN_TINH[t], don=sum(h['don'] for h in hang), hang=hang, **ket_luan(hang, xem_phi)))
    thu = ('goi_y', 'tuong_duong', 'mot_hang', 'chua_du')
    return dict(thieu, tong=len(ds), ds=sorted(dong, key=lambda r: (thu.index(r['kl']), -r['don'], r['tinh'])))


def dang_di(x, k):
    """Đơn còn trên đường lúc này: chưa có kết quả nên không nằm trong bảng, chỉ nêu số."""
    s, a = k.cua('o.user_id')
    return x.db.execute(f"SELECT COUNT(*) FROM orders o WHERE {TINH} AND o.loai='Bán' AND o.status='Đang giao'{s}", a).fetchone()[0]


@route('GET', '/api/bao_cao/tuy_chinh/hang_tinh', quyen=QUYEN, nho_ca=True)
def hang_tinh(x):
    k, doi = Ky(x), 0
    if k.so_ngay < SO_NGAY:
        x.q = {**x.q, 'tu': cong_ngay(k.den, 1 - SO_NGAY), 'den': k.den}
        k, doi = Ky(x), 1
    phi = _duoc(x, CS['phi_don'][6])
    return dict(tu=k.tu, den=k.den, doi=doi, du=DU_XONG, chenh=CHENH, phi=int(phi), dang=dang_di(x, k), **so_sanh(x, k, phi))
