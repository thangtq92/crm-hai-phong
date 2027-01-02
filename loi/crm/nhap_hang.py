"""Gợi ý nhập hàng: màu, size nào sắp hết trước khi hàng mới kịp về, nên đặt bao nhiêu. Chỉ tính, không đặt.

Ngày hết = số bán được / mức bán trung bình một ngày. Mức bán lấy 14 ngày đã trọn trước hôm nay, bỏ những ngày CRM biết chắc là hết hàng.
Cần đặt khi ngày hết <= số ngày chờ hàng của nhà cung cấp + số ngày dự phòng.
Ngày chưa rõ còn hay hết thì vẫn nằm trong mẫu, nên mức bán khi đó chỉ có thể thấp hơn thật. Vì vậy "cần đặt" vẫn đúng, còn "chưa cần" thì phải ghi là chưa rõ.
"""
import json
import math

from . import du_an, nhap_phieu
from .core import bo_dau, cong_ngay, hom_nay, rows
from .nguon import cau_hinh, ghi_cau_hinh
from .ton_ngay import LichSu

NGAY_BAN = 14  # ngày lấy mức bán
IT_NHAT = 3    # ít hơn ngần này ngày có hàng để bán thì chưa tính
LUU = 'nhap_hang'
MAC_DINH = {'du_phong': 5, 'ban_them': 14}  # ngày dự phòng; hàng đặt về thì đủ bán thêm mấy ngày
# Một mã có nhiều màu, size: lấy tình trạng đứng trước làm tình trạng chung
THU_TU = ('can', 'thieu_ncc', 'dang_ve', 'chua_ro', 'it_ngay', 'it_don', 'an', 'du', 'khong_ban')
CHUA_RO = {'chua_ro', 'it_ngay', 'it_don', 'an'}
CON_HIEU_LUC = "o.status NOT IN('Hủy đơn','Hoàn hàng')"


def luat(db):
    return {**MAC_DINH, **cau_hinh(db, LUU)}


def luu_luat(db, d):
    ghi_cau_hinh(db, LUU, d)


# ---------- Đọc số ----------
def gop_mau(db, bts, ca_ngung=False):
    """{(mã, màu, size): [mẫu hàng ở nơi bán]}, màu và size viết giống trên đơn. ca_ngung: gồm cả mã, mẫu đã ngừng bán."""
    khai = {r['ma']: {k: json.loads(r[k] or '[]') for k in ('mau_sac', 'size')} for r in db.execute(f"SELECT ma,mau_sac,size FROM san_pham {'' if ca_ngung else 'WHERE dang_ban=1'}")}
    lu, co, kq = du_an.luat(), du_an.D['bien_the'], {}
    for b in bts:
        if b['crm'] in khai and (ca_ngung or not b['ngung']):
            k = khai[b['crm']]
            viet = lambda loai, v: lu.chuan_bien_the(loai, v, k[loai]) if v and loai in co else ''  # noqa: B023  gọi ngay trong vòng này
            kq.setdefault((b['crm'], viet('mau_sac', b['mau']), viet('size', b['size'])), []).append(b)
    return kq


def ban_theo_ngay(db, tu, den):
    """{(mã, màu, size): {ngày: số món}} từ ngày tu tới trước ngày den, trừ đơn hủy, đơn hoàn, món khách trả."""
    kq = {}
    for r in db.execute(f"""SELECT d.ma, d.mau_sac, d.size, substr(o.created,1,10) ngay, SUM(d.so_luong-d.tra) sl FROM orders o JOIN don_dong d ON d.order_id=o.id
            WHERE o.created>=? AND o.created<? AND {CON_HIEU_LUC} GROUP BY 1,2,3,4""", (tu, den)):
        kq.setdefault((r['ma'], r['mau_sac'], r['size']), {})[r['ngay']] = r['sl']
    return kq


# ---------- Tính ----------
def muc_ban(ban, tt_ngay):
    """(mức bán mỗi ngày hoặc None, số ngày hết hàng đã bỏ, số ngày chưa rõ). ban = {ngày: món}, tt_ngay = {ngày: con | het | la}."""
    mau = [n for n, t in tt_ngay.items() if t != 'het']
    la = sum(t == 'la' for t in tt_ngay.values())
    tb = max(sum(ban.get(n, 0) for n in mau), 0) / len(mau) if len(mau) >= IT_NHAT else None
    return tb, len(tt_ngay) - len(mau), la


def _mot(ds, ban, tt_ngay, ncc, dat_crm, lu, thieu_mon, giau):
    """Một màu, size: tồn, mức bán, ngày hết, tình trạng, số nên đặt. giau = có kho không xem được số, tồn đang thấy là thiếu."""
    tb, bo, la = muc_ban(ban, tt_ngay)
    con, no = sum(b['ban'] for b in ds), sum(b['no'] for b in ds)
    ve = max(sum(b['dat'] for b in ds), dat_crm)  # phiếu đã duyệt thường được nhập lại vào nơi bán: lấy số lớn hơn, không cộng hai lần
    r = {'ban': con, 'no': no, 'dang_dat': ve, 'tb': None if tb is None else round(tb, 2), 'ngay': None, 'bo': bo, 'la': la, 'sl': 0}
    if giau or not all(b['biet'] for b in ds):
        return {**r, 'tt': 'an'}
    if tb is None:
        return {**r, 'tt': 'it_don' if len(tt_ngay) < IT_NHAT else 'it_ngay'}
    mo = la or thieu_mon
    if not tb:
        return {**r, 'tt': 'chua_ro' if mo else 'khong_ban'}
    r['ngay'] = round(con / tb, 1)
    if not ncc or ncc['cho_ngay'] is None or ncc['toi_thieu'] is None:
        return {**r, 'tt': 'thieu_ncc'}
    han = ncc['cho_ngay'] + lu['du_phong']
    if con / tb > han:
        return {**r, 'tt': 'chua_ro' if mo else 'du'}
    if (con + ve) / tb > han:
        return {**r, 'tt': 'dang_ve'}
    return {**r, 'tt': 'can', 'sl': max(1, math.ceil(round(tb * (han + lu['ban_them']) + no - con - ve, 6)))}


def _mau(tu_ngay):
    """Các ngày lấy mức bán: NGAY_BAN ngày đã trọn trước hôm nay, không lùi quá ngày CRM bắt đầu có đơn của nơi bán."""
    nay = hom_nay()
    dau = max(cong_ngay(nay, -NGAY_BAN), tu_ngay)
    return dau, nay, [cong_ngay(dau, i) for i in range(NGAY_BAN) if cong_ngay(dau, i) < nay]


def _thieu(ds):
    """ds = [(mức bán, số còn bán được)] từng màu, size. Có size còn hàng mà chưa biết mức bán thì cả mã chưa có số; size đã hết sạch thì không ảnh hưởng."""
    return any(tb is None and con > 0 for tb, con in ds)


def toc_do(db, bts, tu_ngay):
    """{mã: số món bán mỗi ngày} cho Tồn kho, Hàng chậm bán: tổng mức bán từng màu, size như tinh(). None: chưa đủ ngày có hàng để tính, kể cả khi chỉ một màu, size còn hàng chưa đủ (bỏ size đó ra thì số ngày còn bán dài hơn thật). Rỗng: CRM chưa đủ ngày có đơn.
    Món bán ra mà không khớp màu, size nào ở nơi bán thì chia đều các ngày trong mẫu, vì không biết ngày nào món đó hết."""
    dau, nay, cac_ngay = _mau(tu_ngay)
    if len(cac_ngay) < IT_NHAT:
        return {}
    ls, ban, nhom, kq = LichSu(db, dau, nay), ban_theo_ngay(db, dau, nay), gop_mau(db, bts, True), {}
    dang_ban = {k[0] for k, ds in nhom.items() if not all(b['ngung'] for b in ds)}
    for k, ds in nhom.items():
        ds = [b for b in ds if not b['ngung']] if k[0] in dang_ban else ds  # mẫu đã ngừng không cộng vào tồn thì cũng không cộng mức bán
        if ds:
            ids = [b['id'] for b in ds]
            kq.setdefault(k[0], []).append((muc_ban(ban.get(k, {}), {n: ls.xem(ids, n) for n in cac_ngay})[0], sum(b['ban'] for b in ds)))
    for k, n in ban.items():
        if k not in nhom and k[0] in kq and (so := sum(n.values())) > 0:
            kq[k[0]].append((so / len(cac_ngay), 0))
    return {ma: None if all(tb is None for tb, _ in ds) or _thieu(ds) else sum(tb or 0 for tb, _ in ds) for ma, ds in kq.items()}


def tinh(db, bts, tu_ngay):
    """({mã: gợi ý}, số ngày trong mẫu, số ngày biết đủ còn hay hết). bts = tồn theo mẫu của màn Tồn kho; tu_ngay = CRM có đơn của nơi bán từ ngày nào."""
    dau, nay, cac_ngay = _mau(tu_ngay)
    ls, ban, nhom, lu = LichSu(db, dau, nay), ban_theo_ngay(db, dau, nay), gop_mau(db, bts), luat(db)
    theo_ma, dat, ten = nhap_phieu.ncc_theo_ma(db), nhap_phieu.dang_dat(db, lu['du_phong']), {r[0]: r[1] or r[0] for r in db.execute('SELECT ma,ten FROM san_pham')}
    co_mau, lac = set(gop_mau(db, bts, True)), {}  # món bán ra mà nơi bán không có màu, size đó: không biết tính vào đâu
    for k, n in ban.items():
        if k not in co_mau:
            lac[k[0]] = lac.get(k[0], 0) + sum(n.values())
    kq, giau = {}, {r[0] for r in db.execute('SELECT DISTINCT bt FROM pos_ton WHERE an=1')}
    for (ma, mau, size), ds in nhom.items():
        ncc, ids = theo_ma.get(ma), [b['id'] for b in ds]
        m = kq.setdefault(ma, {'ma': ma, 'ten': ten[ma], 'ncc': ncc and {k: ncc[k] for k in ('id', 'ten', 'cho_ngay', 'toi_thieu')}, 'lac': max(lac.get(ma, 0), 0), 'bt': [],
                               'thieu': ['ncc'] if not ncc else [k for k in ('cho_ngay', 'toi_thieu') if ncc[k] is None]})
        m['bt'].append({'mau': mau, 'size': size, **_mot(ds, ban.get((ma, mau, size), {}), {n: ls.xem(ids, n) for n in cac_ngay}, ncc, dat.get((ma, mau, size), 0), lu, m['lac'], bool(giau & set(ids)))})
    for m in kq.values():
        co = {b['tt'] for b in m['bt']}
        thieu = _thieu([(b['tb'], b['ban']) for b in m['bt']])
        ngay = [] if thieu else [b['ngay'] for b in m['bt'] if b['ngay'] is not None]
        m.update(tt=next(t for t in THU_TU if t in co), ban=sum(b['ban'] for b in m['bt']), tb=None if thieu else round(sum(b['tb'] or 0 for b in m['bt']), 2), sl=sum(b['sl'] for b in m['bt']), ngay=min(ngay, default=None))
        m['muc'] = {'', *(['can'] if 'can' in co else []), *(['dang_ve'] if 'dang_ve' in co else []), *(['chua_ro'] if co & CHUA_RO else []), *(['thieu_ncc'] if m['thieu'] else [])}
    return kq, len(cac_ngay), len(ls.du)


def loc(kq, tt, q):
    """Cần đặt lên trước, mã hết sớm hơn đứng trước; còn lại theo mức bán."""
    tim = bo_dau(q).split()
    ds = [m for m in kq.values() if tt in m['muc'] and all(t in bo_dau(f"{m['ma']} {m['ten']} {(m['ncc'] or {}).get('ten', '')}") for t in tim)]
    return sorted(ds, key=lambda m: (m['tt'] != 'can', min((b['ngay'] for b in m['bt'] if b['tt'] == 'can'), default=0), -(m['tb'] or 0), m['ma']))


def dong_can(kq, ncc):
    """Các màu, size cần đặt của một nhà cung cấp, để soạn phiếu."""
    return [{'ma': m['ma'], **b} for m in sorted(kq.values(), key=lambda m: m['ma']) if m['ncc'] and m['ncc']['id'] == ncc for b in m['bt'] if b['tt'] == 'can']


# ---------- Tiền: chỉ gọi khi người xem có quyền xem giá vốn ----------
def kem_tien(ds, von):
    """Gắn tiền dự kiến vào từng mã cần đặt. None = thiếu giá vốn."""
    return [{**m, 'tien': m['sl'] * von[m['ma']] if von.get(m['ma']) else None} if m['sl'] else m for m in ds]


def theo_ncc(kq, von):
    """Mỗi nhà cung cấp cần đặt bao nhiêu. tien chỉ cộng mã có giá vốn, thieu_von là số mã còn thiếu."""
    g = {}
    for m in kq.values():
        if m['sl']:
            n = g.setdefault(m['ncc']['id'], {**m['ncc'], 'so_ma': 0, 'sl': 0, 'tien': 0, 'thieu_von': 0})
            n['so_ma'] += 1
            n['sl'] += m['sl']
            n['tien'] += m['sl'] * (von.get(m['ma']) or 0)
            n['thieu_von'] += not von.get(m['ma'])
    return sorted(g.values(), key=lambda n: (-n['sl'], n['ten']))


# ---------- Số đo ----------
def do_het_hang(db, bts, tu_ngay, so_ma=10, so_ngay=30):
    """Mã bán chạy 30 ngày qua: mấy ngày hết sạch, mấy ngày thiếu ít nhất một màu, size đang bán. Chỉ đếm ngày biết đủ mọi màu, size."""
    nay = hom_nay()
    dau = max(cong_ngay(nay, -so_ngay), tu_ngay)
    ls, tong, nhom = LichSu(db, dau, nay), {}, {}
    ban = ban_theo_ngay(db, dau, nay)
    for (ma, mau, size), ds in gop_mau(db, bts).items():
        nhom.setdefault(ma, []).append(([b['id'] for b in ds], sum(ban.get((ma, mau, size), {}).values()) > 0))
    for k, n in ban.items():
        if k[0] in nhom:
            tong[k[0]] = tong.get(k[0], 0) + sum(n.values())
    ten, kq = {r[0]: r[1] or r[0] for r in db.execute('SELECT ma,ten FROM san_pham')}, []
    for ma in sorted((m for m, n in tong.items() if n > 0), key=lambda m: (-tong[m], m))[:so_ma]:
        r = {'ma': ma, 'ten': ten[ma], 'so': tong[ma], 'biet': 0, 'het': 0, 'thieu': 0}
        for i in range(so_ngay):
            n = cong_ngay(dau, i)
            tt = [(ls.xem(ids, n), chay) for ids, chay in nhom[ma]]
            if n < nay and all(t != 'la' for t, _ in tt):
                r['biet'] += 1
                r['het'] += all(t == 'het' for t, _ in tt)
                r['thieu'] += any(t == 'het' and chay for t, chay in tt)
        kq.append(r)
    return {'ngay': so_ngay, 'ds': kq}


def do_nam_lau(db, bts, tu_ngay, von, so_ngay=60, toi_da=10):
    """Hàng có thật trong kho mà màu, size đó quá 60 ngày chưa bán. von=None: người xem không có quyền giá vốn nên không kèm tiền.
    Mã chưa từng bán trước mốc đó, hay mới ghi ngày hàng về, thì có thể là hàng mới: chỉ đếm riêng."""
    moc = cong_ngay(hom_nay(), -so_ngay)
    if tu_ngay > moc:
        return {'du': False, 'ngay': so_ngay, 'tu_ngay': tu_ngay}
    ban, nhom = ban_theo_ngay(db, moc, cong_ngay(hom_nay(), 1)), gop_mau(db, bts, True)
    cu = {r['ma']: r['ten'] or r['ma'] for r in rows(db.execute(f"""SELECT s.ma,s.ten FROM san_pham s WHERE s.ngay_ve<? AND EXISTS(SELECT 1 FROM don_dong d JOIN orders o ON o.id=d.order_id
        WHERE d.ma=s.ma AND o.created<? AND {CON_HIEU_LUC})""", (moc, moc)))}
    lac, kq, moi = {k[0] for k, n in ban.items() if k not in nhom and sum(n.values()) > 0}, {}, set()
    for k, ds in nhom.items():
        that = sum(max(b['that'], 0) for b in ds)
        if that and sum(ban.get(k, {}).values()) <= 0:
            if k[0] in cu and k[0] not in lac:
                kq[k[0]] = kq.get(k[0], 0) + that
            else:
                moi.add(k[0])
    ds = [{'ma': m, 'ten': cu[m], 'so': n, **({} if von is None else {'tien': n * von[m] if von.get(m) else None})} for m, n in kq.items()]
    ds.sort(key=lambda r: (-(r.get('tien') or 0), -r['so'], r['ma']))
    tien = {} if von is None else {'tien': sum(r['tien'] or 0 for r in ds), 'thieu_von': sum(r['tien'] is None for r in ds)}
    return {'du': True, 'ngay': so_ngay, 'so_ma': len(ds), 'so': sum(kq.values()), 'chua_ro': len(moi), **tien, 'ds': ds[:toi_da]}
