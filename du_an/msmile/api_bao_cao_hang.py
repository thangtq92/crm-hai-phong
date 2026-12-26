"""Báo cáo theo mã, size, màu, Page, sale. Gồm cả đơn cũ. Không có chi phí quảng cáo nên sale xem được.

- Đơn tính theo ngày tạo, bỏ đơn hủy. `don`, `bo`, `khach` chỉ từ đơn Bán còn hiệu lực; đơn nhiều mã đếm một lần ở mỗi mã,
  nên cộng cột `don` các dòng có thể lớn hơn tong.don. Tiền thì chia theo dòng món, cộng lại luôn đúng bằng tổng đơn.
- `doi` = số đơn Đổi có món này (món khách đổi sang), tiền chênh cộng vào `tien`. `tra` = số bộ khách đã trả hoặc đổi đi.
- Khách quay lại = mua khóa này trong kỳ rồi có đơn Bán khác vào ngày sau đó (mã nào cũng tính, tới hôm nay).
- `pt_hoan` = hoàn / (đã giao + hoàn), chỉ tính trên đơn có ghi hoàn đủ. None = chưa đủ dữ liệu, KHÔNG phải 0%.
"""
from functools import lru_cache

from crm.core import Loi, bo_dau, cong_ngay, doc_ngay, hom_nay, route
from crm.doanh_so import nhap

from .hang import chuan_page

CHIEU = ('ma', 'size', 'mau_sac', 'page', 'sale')
CHUA_RO = 'Chưa rõ'
IT_MAU = 20  # dưới 20 khách thì tỷ lệ chưa nói lên gì
HOAN_DU = 5  # đơn cũ: kỳ có tỷ lệ hoàn dưới mức này (%) coi như tệp cũ không ghi đủ hoàn
_page = lru_cache(1000)(chuan_page)


def chia_tien(tong, dong):
    """Chia tiền đơn cho từng dòng (giá, số bộ) theo giá trị món; không có giá thì theo số bộ. Số nguyên, cộng lại đúng bằng tổng."""
    nang = [g * n for g, n in dong]
    het = sum(nang)
    if not het:
        nang = [n for _, n in dong]
        het = sum(nang)
    if not het:
        nang = [1] * len(dong)
        het = len(dong)
    ra, cong, truoc = [], 0, 0
    for n in nang:
        cong += n
        den = tong * cong // het
        ra.append(den - truoc)
        truoc = den
    return ra


def _pt(a, b):
    return round(a * 100 / b, 1) if b else None


def _ten_sale(db):
    """Trả hàm (người bán, tên sale trong đơn cũ) -> tên sale. Tên ghi trong đơn cũ trùng tên một nhân viên thì gộp về người đó."""
    us = db.execute('SELECT id,name,username FROM users').fetchall()
    dem = {}
    for u in us:
        dem.setdefault(bo_dau(u['name']), []).append(u['id'])
    ten = {u['id']: u['name'] if len(dem[bo_dau(u['name'])]) == 1 else f"{u['name']} ({u['username']})" for u in us}
    cu = {k: ten[v[0]] for k, v in dem.items() if len(v) == 1}

    @lru_cache(None)
    def f(uid, sale_cu):
        s = ' '.join(sale_cu.split())
        return ten.get(uid, CHUA_RO) if s in ('', '-') else cu.setdefault(bo_dau(s), s)
    return f


@lru_cache(5000)
def _ky_cua(ngay):
    """Kỳ chạy từ ngày 15 tới 14 tháng sau, gọi theo tháng bắt đầu: '2026-07-14' -> '2026-06'."""
    return cong_ngay(ngay, -14)[:7]


def _ky_du_hoan(db):
    """Các kỳ mà đơn cũ có ghi hoàn đủ để tính tỷ lệ."""
    ky = {}
    for ngay, n, h in db.execute(f"""SELECT substr(created,1,10), COUNT(*), SUM(status='Hoàn hàng') FROM orders
            WHERE cu=1 AND {BAN} AND status IN('Giao thành công','Hoàn hàng') GROUP BY 1"""):
        k = ky.setdefault(_ky_cua(ngay), [0, 0])
        k[0] += n
        k[1] += h
    return {k for k, (n, h) in ky.items() if h * 100 >= HOAN_DU * n}


def _ghi_chu(du, thieu, ky):
    """(mức, câu báo) về độ đủ của số hoàn."""
    if not du and not thieu:
        return 'chua_co', 'Chưa có đơn nào giao xong trong khoảng này nên chưa có tỷ lệ hoàn.'
    if not thieu:
        return 'du', ''
    if not du:
        return 'thieu', 'Đơn cũ trong khoảng này không ghi đủ hàng hoàn nên chưa tính được tỷ lệ hoàn. Trống không có nghĩa là không hoàn.'
    ten = ', '.join(f'15/{k[5:]}/{k[:4]}' for k in sorted(ky))
    return 'mot_phan', (f'Tỷ lệ hoàn chỉ tính trên {du} đơn có ghi hoàn đủ'
                        + (f' (đơn cũ thuộc kỳ bắt đầu {ten})' if ten else '') + f', bỏ ra {thieu} đơn cũ không ghi đủ.')


CON_HIEU_LUC = f"status NOT IN('Hủy đơn','Hoàn hàng') AND NOT {nhap('')}"
BAN = "loai<>'Đổi'"


def _ky(q):
    den = doc_ngay(q.get('den'), 'Đến ngày', False) or hom_nay()
    tu = doc_ngay(q.get('tu'), 'Từ ngày', False) or den[:8] + '01'
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    return tu, den


@route('GET', '/api/bao_cao_hang', quyen='ms_bc_hang')
def bao_cao_hang(x):
    """co = {hoan:'du'|'mot_phan'|'thieu'|'chua_co', hoan_du:bool, ghi_chu, tu, den (khoảng ngày đang có đơn), khong_dong (đơn không rõ món), co_mau}"""
    chieu = x.q.get('chieu') or 'ma'
    if chieu not in CHIEU:
        raise Loi('Chọn xem theo mã, size, màu, Page hoặc sale')
    tu, den = _ky(x.q)
    dk, ts = f"created>=? AND created<? AND status<>'Hủy đơn' AND NOT {nhap('')}", [tu, cong_ngay(den, 1)]
    if x.q.get('gom_cu') == '0':
        dk += ' AND cu=0'

    db = x.db.cursor()
    db.row_factory = None  # chục nghìn dòng: đọc thẳng tuple cho nhanh
    theo_mon = chieu in ('ma', 'size', 'mau_sac')
    dong = {}  # đơn -> [(đơn, khóa, bộ, giá, đã trả)]
    for d in db.execute(f"""SELECT order_id,{chieu if theo_mon else "''"},so_luong,gia,tra FROM don_dong
            WHERE order_id IN (SELECT id FROM orders WHERE {dk}) ORDER BY id""", ts):
        if d[0] in dong:
            dong[d[0]].append(d)
        else:
            dong[d[0]] = [d]
    cuoi = dict(db.execute(f'SELECT customer_id, substr(MAX(created),1,10) FROM orders WHERE {BAN} AND {CON_HIEU_LUC} GROUP BY 1'))
    ky_du = _ky_du_hoan(x.db)
    ten_sale = _ten_sale(x.db)

    def moi():  # đơn, bộ, tiền, hoàn, đổi, trả, đơn xong tin được, hoàn tin được, {khách: ngày mua đầu trong kỳ}
        return [0, 0, 0, 0, 0, 0, 0, 0, {}]

    ds, tong = {}, moi()
    khong_dong, du, thieu, ky_dung = 0, 0, 0, set()
    for oid, cid, uid, sale_cu, page, cu, total, so_bo, tt, ban, ngay in db.execute(
            f"""SELECT id,customer_id,user_id,sale_cu,page,cu,total,so_luong,status,{BAN},substr(created,1,10)
            FROM orders WHERE {dk} ORDER BY created,id""", ts):
        mon = dong.get(oid)
        if not mon:
            khong_dong += 1
            mon = ((oid, '', so_bo, 0, 0),)
        if len(mon) == 1:
            _, k, bo, _, tra = mon[0]
        else:
            bo, tra = sum([m[2] for m in mon]), sum([m[4] for m in mon])
        # phan: [(khóa, bộ, tiền, bộ đã trả)] của đơn này, mỗi khóa một lần
        if not theo_mon:
            phan = ((_page(page) if chieu == 'page' else ten_sale(uid, sale_cu if cu else ''), bo, total, tra),)
        elif len(mon) == 1:
            phan = ((k.strip() or CHUA_RO, bo, total, tra),)
        else:
            gop = {}
            for (_, k, n, _, r), v in zip(mon, chia_tien(total, [(m[3], m[2]) for m in mon])):
                k = k.strip() or CHUA_RO
                a = gop.get(k)
                gop[k] = (k, n, v, r) if a is None else (k, a[1] + n, a[2] + v, a[3] + r)
            phan = gop.values()
        hoan = tt == 'Hoàn hàng'
        tin = False  # đơn Bán đã xong (giao hoặc hoàn) mà số hoàn tin được
        if ban and (hoan or tt == 'Giao thành công'):
            tin = not cu or _ky_cua(ngay) in ky_du
            if not tin:
                thieu += 1
            else:
                du += 1
                if cu:
                    ky_dung.add(_ky_cua(ngay))
        for k, n, v, r in (('', bo, total, tra), *phan):
            if not k:
                g = tong
            elif k in ds:
                g = ds[k]
            else:
                g = ds[k] = moi()
            if tin:
                g[6] += 1
                g[7] += hoan
            if hoan:
                g[3] += ban
                continue
            g[2] += v
            if not ban:
                g[4] += 1
                continue
            g[0] += 1
            g[1] += n
            g[5] += r
            if cid not in g[8]:
                g[8][cid] = ngay

    def ra(g):
        don, bo, tien, hoan, doi, tra, xong, tin, dau = g
        lai = sum([cuoi[c] > n for c, n in dau.items()])
        return dict(don=don, bo=bo, tien=tien, hoan=hoan, pt_hoan=_pt(tin, xong), don_tinh_hoan=xong, doi=doi, tra=tra, khach=len(dau),
                    khach_quay_lai=lai, pt_quay_lai=_pt(lai, len(dau)), it_mau=len(dau) < IT_MAU)

    muc, chu = _ghi_chu(du, thieu, ky_dung)
    r = x.db.execute(f'SELECT substr(MIN(created),1,10) tu, substr(MAX(created),1,10) den FROM orders{" WHERE cu=0" if x.q.get("gom_cu") == "0" else ""}').fetchone()
    mau = x.db.execute(f'SELECT EXISTS(SELECT 1 FROM orders WHERE {dk} AND customer_id IN (SELECT id FROM customers WHERE mau=1))', ts).fetchone()[0]
    return {'ds': sorted((dict(khoa=k, **ra(g)) for k, g in ds.items()), key=lambda d: (d['khoa'] == CHUA_RO, -d['tien'], -d['don'], d['khoa'])),
            'tong': ra(tong), 'tu': tu, 'den': den,
            'co': dict(hoan=muc, hoan_du=muc == 'du', ghi_chu=chu, tu=r['tu'] or '', den=r['den'] or '', khong_dong=khong_dong, co_mau=bool(mau))}
