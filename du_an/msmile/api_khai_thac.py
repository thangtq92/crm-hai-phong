"""API khai thác khách: nên gọi ai hôm nay, hàng mới về nên gọi ai, kéo khách mua lần 2, lên việc hàng loạt.
Các danh sách đọc gộp một lượt rồi chấm điểm trong Python, không truy vấn từng khách."""
import datetime as dt
import json
from functools import lru_cache
from itertools import groupby

from crm import quyen, rules
from crm.core import Loi, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nho, one, route, rows

from . import ads_that, api_phan_tich, gop, hang
from .gop import HANG_KHACH, NHOM_MUA

quyen.MAN_KHACH.append('ms_khai_thac')  # màn này mở hồ sơ và ghi kết quả gọi của khách
NGHI_GOI = 7     # vừa liên hệ trong ngần này ngày thì chưa gọi lại
KEO = (5, 75)    # mua đúng 1 đơn, cách đây từng này ngày: lúc nên kéo mua lần 2. Hơn nửa khách quay lại là trong 15 ngày đầu
CUA_SO = 90      # "mua lại" = có đơn thứ hai trong ngần này ngày kể từ lần mua đầu
IT_MAU = 20      # dưới ngần này khách thì tỷ lệ chưa đáng tin
MOI_VE = 30      # hàng về trong ngần này ngày thì gọi là mới
LECH_GIA = 0.15  # cùng tầm giá = chênh không quá 15%
SO_MAU_MOI = 3
DIEM_HANG = {'VIP': 30, 'Thân thiết': 24, 'Quen': 16, 'Mới': 8}
TIEN_TOI_DA = 5_000_000  # mua từ mức này trở lên được trọn 30 điểm tiền

COT_GON = """c.id,c.xung_ho,c.anh,c.name,c.phone,c.area,c.source,c.page,c.size,c.mau_thich,c.ma_hay_mua,c.hang,c.so_don_mua,c.so_bo,c.tien_mua,
  c.mua_cuoi,c.so_hoan,c.xac_minh,c.trong_kho,c.sale_cu,c.status,c.owner_id,u.name owner_name,c.dnc,c.consent,c.created,c.updated,
  (SELECT due FROM tasks t WHERE t.customer_id=c.id AND t.status='cho' ORDER BY t.due,t.id LIMIT 1) next_due,
  (SELECT title FROM tasks t WHERE t.customer_id=c.id AND t.status='cho' ORDER BY t.due,t.id LIMIT 1) next_title,
  (SELECT COUNT(*) FROM orders o WHERE o.customer_id=c.id AND o.status='Giao thành công') so_don"""
COT_CHAM = 'c.id,c.hang,c.so_don_mua,c.tien_mua,c.mua_cuoi,c.so_hoan,c.xac_minh,c.ma_quan_tam,c.size,c.owner_id,c.so_doi,c.so_bo'  # đọc cho mọi khách nên lấy ít cột
COT_THEM = 'c.so_doi,c.canh_bao,c.mau_hay_mua,c.ma_quan_tam'
# Gọi được: chưa từ chối, không dừng chăm, không vướng đơn đang đi hay khiếu nại, chưa ai liên hệ mấy ngày nay. Tham số: ngày
GOI_DUOC = """c.dnc=0 AND c.status NOT IN('Sai số','Không nhu cầu','Từ chối liên hệ')
  AND c.id NOT IN(SELECT customer_id FROM orders WHERE status IN('Chờ giao','Đang giao'))
  AND c.id NOT IN(SELECT customer_id FROM incidents WHERE status='Đang xử lý')
  AND c.id NOT IN(SELECT customer_id FROM activities WHERE type='lien_he' AND created>=?)"""
NGAY_MUA = "CASE WHEN o.cu=1 OR COALESCE(o.delivered,'')='' THEN substr(o.created,1,10) ELSE substr(o.delivered,1,10) END"


# ---------- Đọc và chấm điểm ----------
def _pham_vi(x):
    """Sale chỉ thấy khách của mình; quản lý lọc theo người phụ trách (0 = chưa giao)."""
    if not x.co('xem_het'):
        return 'c.owner_id=?', [x.user['id']]
    if not x.q.get('owner'):
        return '1=1', []
    o = doc_int(x.q['owner'], 'Người phụ trách')
    return ('c.owner_id=?', [o]) if o else ('c.owner_id IS NULL', [])


def _goi_duoc(x, them='', ts=()):
    dk, a = _pham_vi(x)
    return rows(x.db.execute(f'SELECT {COT_CHAM} FROM customers c WHERE {dk}{them} AND {GOI_DUOC}',
                             [*a, *ts, cong_ngay(hom_nay(), -NGHI_GOI)]))


@lru_cache(5000)  # hàng nghìn khách nhưng chỉ vài trăm ngày mua khác nhau
def _cach(ngay, nay):
    return (nay - dt.date.fromisoformat(ngay[:10])).days


@lru_cache(5000)
def _nhom(mua_cuoi, nay):
    return gop.nhom_mua(mua_cuoi, nay.isoformat())


def _diem_nhip(n):
    """0-40 điểm theo số ngày từ lần mua cuối: cao nhất lúc 5-90 ngày, chưa nhận hàng thì khoan mời, để lâu thì nguội dần."""
    if n < KEO[0]:
        return 0
    if n <= 90:
        return 40
    if n <= 180:
        return 40 - (n - 90) * 20 / 90
    return max(5, 20 - (n - 180) * 15 / 185)


def _cham(c, nay):
    """Điểm 0-100 = nhịp mua 40 + hạng 30 + tiền đã mua 30, trừ tới 40 theo tỷ lệ hoàn."""
    d = _diem_nhip(_cach(c['mua_cuoi'], nay)) if c['mua_cuoi'] else 5 if c['ma_quan_tam'] else 0
    d += DIEM_HANG.get(c['hang'], 0)
    if not c['xac_minh']:  # tiền ghi ở tab VIP chưa chắc, không lấy để chấm
        d += min(c['tien_mua'] / TIEN_TOI_DA, 1) * 30
    if c['so_hoan']:
        d -= 40 * c['so_hoan'] / (c['so_hoan'] + c['so_don_mua'])
    return max(0, round(d))


def _gon_tien(n):
    return f'{n / 1e6:.1f}'.replace('.', ',').removesuffix(',0') + ' triệu' if n >= 1_000_000 else f'{n // 1000} nghìn'


def _ly_do(c, nay):
    r = []
    if c['mua_cuoi']:
        n = _cach(c['mua_cuoi'], nay)
        r.append(f'Mua {n} ngày trước, ' + ('vừa mua xong' if n < KEO[0] else 'đúng lúc mời lại' if n <= 90
                                             else 'đang nguội dần' if n <= 180 else 'lâu rồi chưa mua'))
    if c['so_don_mua']:
        r.append(f"Đã mua {c['so_don_mua']} đơn"
                 + (f", {_gon_tien(c['tien_mua'])}" if c['tien_mua'] and not c['xac_minh'] else ''))
    if c['ma_hay_mua']:
        r.append(f"{'Hay mua' if c['so_don_mua'] > 1 else 'Đã mua'} {c['ma_hay_mua']}")
    if not c['so_don_mua'] and c['ma_quan_tam']:
        r.append(f"Từng hỏi {c['ma_quan_tam']}")
    return r or ['Chưa mua lần nào']


def _canh_bao(c):
    # Đọc từ số gộp có sẵn
    r = [f"Từng hoàn {c['so_hoan']} đơn"] if c['so_hoan'] else []
    if c['so_doi']:
        r.append(f"Từng đổi {c['so_doi']} lần")
    if c['xac_minh']:
        r.append('Số đơn, số tiền cũ chưa chắc, hỏi lại khách')
    return r + ([c['canh_bao']] if c['canh_bao'] else [])


def _hoi(ds):
    return ','.join('?' * len(ds))


def _gon(db, ids, nay):
    """{id: khách gọn + COT_THEM}. Chỉ gọi cho các khách sẽ trả về, sau khi đã xếp hạng."""
    ds = rows(db.execute(f'SELECT {COT_GON},{COT_THEM} FROM customers c LEFT JOIN users u ON u.id=c.owner_id WHERE c.id IN({_hoi(ids)})', ids))
    return {c['id']: {**c, 'nhom_mua': _nhom(c['mua_cuoi'], nay)} for c in ds}


@lru_cache(5000)
def _tach(s, chuan):
    """'Xanh, đen' -> ['Xanh', 'Đen'] theo hàm chuẩn hóa; chữ lạ thì bỏ."""
    return list(dict.fromkeys(m for m in map(chuan, (s or '').replace('/', ',').replace(';', ',').split(',')) if m))


def _goi_y_mau(db, khach, nay):
    """{id khách: [{ma, mau_sac, ly_do}]}. Chỉ gợi ý màu khách từng mua hoặc nói thích; không biết màu nào thì để trống."""
    ids = [c['id'] for c in khach]
    if not ids:
        return {}
    ngay30 = cong_ngay(nay.isoformat(), -MOI_VE)
    ban = {(r[0], r[1]): r[2] for r in db.execute("""SELECT d.ma,d.mau_sac,SUM(d.so_luong) FROM orders o JOIN don_dong d ON d.order_id=o.id
        WHERE o.created>=? AND o.status NOT IN('Hủy đơn','Hoàn hàng') GROUP BY 1,2""", (ngay30,))}
    theo_mau = {}
    for s in rows(db.execute("SELECT ma,mau_sac,size,ngay_ve FROM san_pham WHERE dang_ban=1 AND gia_duyet=1 AND gia>0")):
        s['size'], s['moi'] = json.loads(s['size']), ngay30 <= s['ngay_ve'] <= nay.isoformat()
        for m in json.loads(s['mau_sac']):
            theo_mau.setdefault(m, []).append(s)
    for m, ds in theo_mau.items():
        ds.sort(key=lambda s: (not s['moi'], -ban.get((s['ma'], m), 0), s['ma']))
    # Đã từng đặt (kể cả trả lại, hoàn) thì không mời lại. Đơn cũ không rõ màu thì tránh cả mã
    da = {}
    for r in db.execute(f"""SELECT o.customer_id,d.ma,d.mau_sac FROM orders o JOIN don_dong d ON d.order_id=o.id
        WHERE o.customer_id IN({_hoi(ids)}) AND o.status<>'Hủy đơn'""", ids):
        da.setdefault(r[0], set()).add((r[1], r[2]))
    ra = {}
    for c in khach:
        co, sz, chon = da.get(c['id'], set()), _tach(c['size'], hang.chuan_size), {}
        mua = _tach(c['mau_hay_mua'], hang.chuan_mau)
        for m in list(dict.fromkeys(mua + hang.ten_mau(c['mau_thich']))):
            vi = (f'Khách hay mua màu {m}' if c['so_bo'] > 1 else f'Khách từng mua màu {m}') if m in mua else f'Khách thích màu {m}'
            for s in theo_mau.get(m, ()):
                if len(chon) == SO_MAU_MOI:
                    break
                if s['ma'] in chon or (s['ma'], m) in co or (s['ma'], '') in co or (sz and s['size'] and not set(sz) & set(s['size'])):
                    continue
                chon[s['ma']] = dict(ma=s['ma'], mau_sac=m, ly_do=vi + (', mẫu mới về' if s['moi'] else ''))
        ra[c['id']] = list(chon.values())
    return ra


def _xep(ds, nay):
    for c in ds:
        c['diem'] = _cham(c, nay)
    ds.sort(key=lambda c: c['id'])
    ds.sort(key=lambda c: (c['diem'], c['tien_mua'], c['mua_cuoi']), reverse=True)
    return ds


def _tra_ve(db, ds, nay):
    gon = _gon(db, [c['id'] for c in ds], nay)
    mau = _goi_y_mau(db, list(gon.values()), nay)
    return [{**g, 'mau_thich': ', '.join(hang.ten_mau(g['mau_thich'])), 'diem': c['diem'], 'ly_do': _ly_do(g, nay), 'mau_nen_moi': mau[g['id']], 'canh_bao': _canh_bao(g)}
            for c in ds for g in [gon[c['id']]]]


def _trang(x, ds):
    """Cắt một trang của danh sách đã xếp: (trang, moi). moi tới 1000 để lấy cả danh sách khi chép hoặc chọn hết. Trang quá số có thì về trang cuối."""
    moi = doc_int(x.q.get('moi') or 10, 'Số dòng', 1, 1000)
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-len(ds) // moi)))
    return trang, ds[(trang - 1) * moi:trang * moi]


# ---------- Thống kê nhanh của nhóm khách đang lọc ----------
KY_MON = (30, 90, 365)  # chỉ xét món mua trong ngần này ngày; bỏ trống = mọi lúc
CHIEU = ('size', 'mau_sac', 'ma')


def _mon(db):
    """Mọi món đã giao: (khách, ngày, (size, màu, mã), số bộ khách đang giữ, tiền). Nhớ tới khi dữ liệu đổi.
    Đang giữ = đã trừ món trả, có món đổi về, nên đúng size khách mặc. Tiền không trừ, để cộng lại bằng "Đã mua" của khách."""
    return nho(db, 'kt_mon', None, lambda: [(r[0], r[1], (r[2], r[3], r[4]), r[5], r[6]) for r in db.execute(
        f"""SELECT o.customer_id,{NGAY_MUA},d.size,d.mau_sac,d.ma,d.so_luong-d.tra,d.so_luong*d.gia
            FROM don_dong d JOIN orders o ON o.id=d.order_id WHERE o.status='Giao thành công'""")])


def _loc_mon(q):
    """Điều kiện "khách đang giữ món nào": ((size, màu, mã), từ ngày). Ba điều kiện phải nằm trên cùng một món."""
    loc = []
    for k, chuan, ten in zip(CHIEU, (hang.chuan_size, hang.chuan_mau, hang.chuan_ma), ('Size', 'Màu', 'Mã hàng')):
        loc.append(chuan(q[k]) if q.get(k) else '')
        if q.get(k) and not loc[-1]:
            raise Loi(f'{ten} chưa đúng')
    ky = doc_int(q.get('ky_mon') or 0, 'Khoảng thời gian')
    if ky and ky not in KY_MON:
        raise Loi('Khoảng thời gian không hợp lệ')
    return tuple(loc), cong_ngay(hom_nay(), -ky) if ky else ''


def _khop_mon(db, loc, tu):
    return {cid for cid, ngay, mon, con, _ in _mon(db) if con > 0 and ngay >= tu and all(not v or v == m for v, m in zip(loc, mon))}


def _thong_ke(db, ds, loc, tu, nay):
    """Số gộp của đúng các khách trong ds. Mỗi thẻ size, màu, mã bỏ qua điều kiện của chính nó để còn chỗ so và đổi lựa chọn.
    12 tháng không theo tu."""
    ids, co_mon = {c['id'] for c in ds}, set()
    n = nay.year * 12 + nay.month - 12
    thang = {f'{t // 12}-{t % 12 + 1:02d}': [0, 0, set()] for t in range(n, n + 12)}
    gom = {}, {}, {}

    def cong(d, khoa, con, tien, cid):
        g = d.get(khoa) or d.setdefault(khoa, [0, 0, set()])
        g[0] += con
        g[1] += tien
        if con > 0:
            g[2].add(cid)
    for cid, ngay, mon, con, tien in _mon(db):
        if cid not in ids:
            continue
        co_mon.add(cid)
        lech = [i for i in (0, 1, 2) if loc[i] and loc[i] != mon[i]]
        if not lech and ngay[:7] in thang:
            cong(thang, ngay[:7], con, tien, cid)
        if ngay < tu:
            continue
        for i in lech if len(lech) == 1 else () if lech else (0, 1, 2):
            cong(gom[i], mon[i], con, tien, cid)

    def gon(g):
        return dict(bo=g[0], tien=g[1], khach=len(g[2]))
    chac = [c for c in ds if c['so_don_mua'] and not c['xac_minh']]  # số đơn, số tiền cũ chưa chắc thì không lấy trung bình
    mua = [c for c in ds if c['so_don_mua']]
    don = sum(c['so_don_mua'] for c in chac)
    return dict(
        khach=len(ds), chua_giao=sum(c['owner_id'] is None for c in ds), da_mua=len(mua), tien=sum(c['tien_mua'] for c in ds),
        moi_don=round(sum(c['tien_mua'] for c in chac) / don) if don else None, bo_don=round(sum(c['so_bo'] for c in chac) / don, 2) if don else None,
        mua_lai=sum(c['so_don_mua'] > 1 for c in mua), hoan_doi=sum(bool(c['so_hoan'] or c['so_doi']) for c in mua),
        khong_mon=sum(c['id'] not in co_mon for c in mua),
        **{k: [dict(ten=t, **gon(g)) for t, g in sorted(d.items(), key=lambda x: (-x[1][0], x[0])) if g[0] > 0 or g[1]] for k, d in zip(CHIEU, gom)},
        thang=[dict(thang=t, **gon(g)) for t, g in thang.items()])


def _so_page(db):
    """{tên Page thật: 'Page 2'}. Đơn từ POS Cake ghi tên thật, sổ cũ ghi "Page 2": cùng một Page."""
    return {ten: so for so, ten in ads_that.ten_page(db).items()}


# ---------- API ----------
@route('GET', '/api/khai_thac/goi_hom_nay', quyen='ms_khai_thac')
def goi_hom_nay(x):
    nay, dk, ts = dt.date.today(), '', []
    nhom = x.q.get('nhom_mua')
    if nhom and nhom not in NHOM_MUA:
        raise Loi('Nhóm khách không hợp lệ')
    if x.q.get('hang') and x.q['hang'] not in HANG_KHACH:
        raise Loi('Hạng khách không hợp lệ')
    if x.q.get('hang'):
        dk += ' AND c.hang=?'
        ts.append(x.q['hang'])
    if x.q.get('page'):
        so = _so_page(x.db)
        goc = so.get(x.q['page'], x.q['page'])
        cung = [goc, *(t for t, s in so.items() if s == goc)]
        dk += f' AND c.page IN({_hoi(cung)})'
        ts += cung
    loc, tu = _loc_mon(x.q)
    ds, dem = _goi_duoc(x, dk, ts), {k: dict(so=0, tien=0) for k in NHOM_MUA}
    if any(loc):
        khop = _khop_mon(x.db, loc, tu)
        ds = [c for c in ds if c['id'] in khop]
    for c in ds:
        c['nhom'] = _nhom(c['mua_cuoi'], nay)
        o = dem.setdefault(c['nhom'], dict(so=0, tien=0))
        o['so'] += 1
        o['tien'] += c['tien_mua']
    if nhom:
        ds = [c for c in ds if c['nhom'] == nhom]
    khoa = (*_pham_vi(x)[1], x.co('xem_het'), x.q.get('owner'), nhom, *ts, x.q.get('hang'), loc, tu, nay)  # lật trang thì khỏi tính lại
    trang, hien = _trang(x, _xep(ds, nay))
    return {'ds': _tra_ve(x.db, hien, nay), 'tong': len(ds), 'trang': trang, 'dem_nhom': dem,
            'thong_ke': nho(x.db, 'kt_tk', khoa, lambda: _thong_ke(x.db, ds, loc, tu, nay))}


@route('GET', '/api/khai_thac/hang_moi', quyen='ms_khai_thac')
def hang_moi(x):
    db, nay = x.db, dt.date.today()
    ma, mau, size = (f(x.q.get(k)) for k, f in (('ma', hang.chuan_ma), ('mau_sac', hang.chuan_mau), ('size', hang.chuan_size)))
    for k, v, ten in (('ma', ma, 'Mã hàng'), ('mau_sac', mau, 'Màu'), ('size', size, 'Size')):
        if x.q.get(k) and not v:
            raise Loi(f'{ten} chưa đúng')
    if not (ma or mau or size):
        return {'ds': [], 'tong': 0, 'trang': 1, 'luu_y': 'Chọn mã, màu hoặc size vừa về'}
    sp = {s['ma']: s for s in rows(db.execute('SELECT * FROM san_pham'))}
    luu_y, mon = '', sp.get(ma)
    if ma and not mon:
        raise Loi(f'Chưa có mã {ma} trong Mã hàng')
    if ma and not (mon['dang_ban'] and mon['gia_duyet']):
        luu_y = f"Mã {ma} {'chưa được duyệt giá' if mon['dang_ban'] else 'đang ngừng bán'}, chưa chốt đơn được"
    mau_mon = {mau} if mau else set(json.loads(mon['mau_sac'])) if mon else set()
    gia = mon['gia'] if mon else 0
    cung_gia = {m for m, s in sp.items() if gia and s['gia'] and m != ma and abs(s['gia'] - gia) <= gia * LECH_GIA}

    ds = {c['id']: c for c in _goi_duoc(x)}  # đã đúng phạm vi người xem; món của khách ngoài danh sách bị bỏ ngay bên dưới
    da_size, da_mau, da_gia, giu = {}, {}, {}, {}  # {id khách: tập giá trị khớp}
    cua = {o: cid for o, cid in db.execute("SELECT id,customer_id FROM orders WHERE status='Giao thành công'") if cid in ds}
    for oid, m, s, z, con in db.execute('SELECT order_id,ma,mau_sac,size,so_luong-tra FROM don_dong'):  # ghép ở đây nhanh hơn JOIN
        cid = cua.get(oid)
        if cid is None:
            continue
        if size and z:
            da_size.setdefault(cid, set()).add(z)
        if s in mau_mon:
            da_mau.setdefault(cid, set()).add(s)
        if m in cung_gia:
            da_gia.setdefault(cid, set()).add(m)
        if m == ma and con > 0:
            giu.setdefault(cid, set()).add(s)
    ra = []
    for cid, c in ds.items():
        mac = da_size.get(cid, set()) | set(_tach(c['size'], hang.chuan_size)) if size else ()
        diem = 3 * (size in mac) + 2 * (cid in da_mau) + (cid in da_gia)
        if diem or cid in giu:
            lech = bool(mac) and size not in mac  # chỉ về size này mà khách mặc size khác: để dưới
            ra.append((cid in giu and mau_mon <= giu[cid], 3 * lech - diem, -_cham(c, nay), -c['tien_mua'], cid, mac if lech else ()))
    ra.sort(key=lambda r: r[:5])

    def ly_do(da_co, cid, lech):
        r = [f'Đã có đúng {ma}' + (f' màu {mau}' if mau else '')] if da_co else []
        if size and (size in da_size.get(cid, ()) or size in _tach(ds[cid]['size'], hang.chuan_size)):
            r.append(f"{'Từng mua' if size in da_size.get(cid, ()) else 'Mặc'} size {size}")
        if cid in da_mau:
            r.append(f"Từng mua màu {', '.join(sorted(da_mau[cid])[:3])}")
        if cid in da_gia:
            r.append(f"Từng mua {', '.join(sorted(da_gia[cid])[:3])} cùng tầm giá")
        if cid in giu and not da_co:
            ten_mau = ', '.join(sorted(m for m in giu[cid] if m))
            r.append(f'Đã có {ma}' + (f' màu {ten_mau}' if ten_mau else ', chưa rõ màu'))
        return r + ([f"Khách mặc size {', '.join(z for z in hang.SIZE if z in lech)}"] if lech else [])
    trang, chon = _trang(x, ra)
    gon = _gon(db, [r[4] for r in chon], nay)
    return {'ds': [{**gon[cid], 'mau_thich': ', '.join(hang.ten_mau(gon[cid]['mau_thich'])), 'ly_do': ly_do(co, cid, lech), 'da_co': co, 'canh_bao': _canh_bao(gon[cid])} for co, _, _, _, cid, lech in chon],
            'tong': len(ra), 'trang': trang, 'da_co': sum(r[0] for r in ra), 'luu_y': luu_y}


def _ty_le(khach, mua_lai):
    return dict(khach=khach, mua_lai=mua_lai, pt=round(mua_lai * 100 / khach, 1) if khach else None, it_mau=khach < IT_MAU)


@route('GET', '/api/khai_thac/lan_2', quyen='ms_khai_thac')
def lan_2(x):
    """Xếp khách theo tháng của lần mua ĐẦU. Mua lại = có đơn Bán đã giao vào một ngày khác, trong CUA_SO ngày kể từ lần đầu
    (hai đơn cùng ngày là tách đơn). Tỷ lệ chung, theo mã, theo Page chỉ tính khách đã đủ CUA_SO ngày theo dõi."""
    db, nay = x.db, dt.date.today()
    so_thang = doc_int(x.q.get('thang') or 6, 'Số tháng', 1, 36)
    n = nay.year * 12 + nay.month - so_thang
    thang = {f'{t // 12}-{t % 12 + 1:02d}': dict(khach=0, lai=0, ngay=0) for t in range(n, n + so_thang)}
    tu, den = next(iter(thang)) + '-01', cong_ngay(nay.isoformat(), -CUA_SO)
    dk, a = _pham_vi(x)
    don = db.execute(f"""SELECT o.customer_id,{NGAY_MUA} ngay,o.id,o.page FROM orders o JOIN customers c ON c.id=o.customer_id
        WHERE o.loai='Bán' AND o.status='Giao thành công' AND {dk} ORDER BY 1,2,3""", a).fetchall()
    ma_don = {}
    for r in db.execute("SELECT order_id,ma FROM don_dong WHERE ma<>''"):
        ma_don.setdefault(r[0], set()).add(r[1])
    chung, theo_ma, theo_page, so_page = [0, 0], {}, {}, _so_page(db)
    for _, ds in groupby(don, key=lambda r: r[0]):
        ds = list(ds)
        dau = ds[0]
        o = thang.get(dau['ngay'][:7])
        if not o:
            continue
        sau = next((r['ngay'] for r in ds if r['ngay'] > dau['ngay']), None)
        cach = (dt.date.fromisoformat(sau) - dt.date.fromisoformat(dau['ngay'])).days if sau else None
        lai = int(cach is not None and cach <= CUA_SO)
        o['khach'] += 1
        o['lai'] += lai
        o['ngay'] += cach if lai else 0
        if dau['ngay'] <= den:
            for g in [chung, theo_page.setdefault(so_page.get(dau['page'], dau['page']) or 'Chưa rõ', [0, 0]),
                      *(theo_ma.setdefault(m, [0, 0]) for m in ma_don.get(dau['id'], ()))]:
                g[0] += 1
                g[1] += lai

    def bang(d, ten):
        return [{ten: k, **_ty_le(*v)} for k, v in sorted(d.items(), key=lambda kv: (-kv[1][0], kv[0]))]
    t = _ty_le(*chung)
    keo = _xep(_goi_duoc(x, ' AND c.so_don_mua=1 AND c.mua_cuoi BETWEEN ? AND ?',
                         [cong_ngay(nay.isoformat(), -KEO[1]), cong_ngay(nay.isoformat(), -KEO[0])]), nay)
    trang, hien = _trang(x, keo)
    return {
        'ty_le': dict(khach_1=t['khach'], khach_2=t['mua_lai'], pt=t['pt'], it_mau=t['it_mau']),
        'cua_so': dict(ngay=CUA_SO, tu=tu, den=den, mo_ta=(
            f'Khách mua lần đầu từ {ngay_vn(tu)} đến {ngay_vn(den)}, mua thêm trong {CUA_SO} ngày sau đó' if den >= tu
            else f'Chưa có khách nào đủ {CUA_SO} ngày theo dõi. Chọn nhiều tháng hơn')),
        # du_ngay = False: cả tháng chưa qua đủ 90 ngày, tỷ lệ còn tăng, đừng so với tháng cũ
        'theo_thang': [dict(thang=k, khach_moi=o['khach'], mua_lai=o['lai'], pt=_ty_le(o['khach'], o['lai'])['pt'],
                            ngay_tb=round(o['ngay'] / o['lai']) if o['lai'] else None, it_mau=o['khach'] < IT_MAU,
                            du_ngay=_cuoi_thang(k) <= den) for k, o in thang.items()],
        'keo': KEO, 'can_keo': _tra_ve(db, hien, nay), 'tong_keo': len(keo), 'trang': trang,
        'theo_ma': bang(theo_ma, 'ma'), 'theo_page': bang(theo_page, 'page')}


def _cuoi_thang(t):
    return cong_ngay(cong_ngay(t + '-28', 4)[:7] + '-01', -1)


@route('POST', '/api/khai_thac/len_viec', quyen='ms_khai_thac')
def len_viec(x):
    """chia_ngay = số ngày để rải đều việc, bắt đầu từ `due`. Rải riêng từng người phụ trách, khách đứng trước trong ids được gọi trước."""
    db, uid, b = x.db, x.user['id'], x.body
    if not isinstance(b.get('ids'), list) or not b['ids']:
        raise Loi('Chọn khách cần lên việc')
    ids = list(dict.fromkeys(doc_int(i, 'Mã khách', 1) for i in b['ids']))
    if len(ids) > 2000:
        raise Loi('Mỗi lần lên việc cho tối đa 2.000 khách')
    ten, due = chuoi(b.get('title'), 200), doc_ngay(b.get('due'), 'Ngày làm')
    if not ten:
        raise Loi('Nhập tên việc')
    if due < hom_nay():
        raise Loi('Ngày làm phải từ hôm nay trở đi')
    so_ngay = doc_int(b.get('chia_ngay') or 1, 'Số ngày chia', 1, 60)
    khach = {c['id']: c for c in rows(db.execute(f'SELECT * FROM customers WHERE id IN({_hoi(ids)})', ids))}
    if len(khach) < len(ids) or not x.co('xem_het') and any(c['owner_id'] != uid for c in khach.values()):
        raise Loi('Có khách không tìm thấy hoặc do người khác phụ trách. Tải lại danh sách', 404)
    da_co = {r[0] for r in db.execute(f"SELECT customer_id FROM tasks WHERE status IN('cho','tam_dung') AND title=? AND customer_id IN({_hoi(ids)})",
                                      [ten, *ids])}
    theo_nv = {}
    for i in ids:
        c = khach[i]
        # Bấm hai lần không sinh việc đôi
        if not c['dnc'] and c['status'] not in (*rules.DUNG_HAN, 'Từ chối liên hệ') and i not in da_co:
            theo_nv.setdefault(c['owner_id'] or uid, []).append(c)
    for nv, ds in theo_nv.items():
        for i, c in enumerate(ds):
            ngay = cong_ngay(due, i * so_ngay // len(ds) if len(ds) > so_ngay else i)
            if c['trong_kho']:
                rules.ra_kho(db, c, uid)  # gọi trước tao_viec để lịch sử ghi đúng người bấm
            rules.tao_viec(db, c, 'khac', ten, ngay, owner_id=nv)
            rules.ghi(db, c['id'], uid, 'he_thong', f'Thêm việc [{ten}] ngày {ngay_vn(ngay)}')
    so = sum(map(len, theo_nv.values()))
    return {'so': so, 'bo_qua': len(ids) - so}


@route('GET', '/api/khai_thac/loc', quyen='ms_khai_thac')
def loc(x):
    """Các Page đang có khách, cho ô lọc. Một Page ghi hai kiểu thì gộp một dòng, kèm tên thật."""
    dk, a = _pham_vi(x)
    so, dem = _so_page(x.db), {}
    for p, n in x.db.execute(f"SELECT c.page,COUNT(*) FROM customers c WHERE c.page<>'' AND {dk} GROUP BY 1", a):
        dem[so.get(p, p)] = dem.get(so.get(p, p), 0) + n
    return {'page': sorted(dem, key=lambda p: (-dem[p], p)), 'ten_page': api_phan_tich.ten_goi(x.db, api_phan_tich.THAT)['page']}
