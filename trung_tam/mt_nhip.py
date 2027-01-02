"""Nhịp của từng kết quả: mốc tháng, đáng lẽ hôm nay phải tới đâu, mỗi ngày cần thêm bao nhiêu, ước tính cuối kỳ, chuỗi số vẽ đường.
Ngày lễ đã khai ở Nhân sự không tính là ngày phải có số. Ước tính chỉ lấy nhịp 28 ngày gần nhất nhân ngày còn lại, không đoán gì thêm."""
import datetime as dt

from . import mt_so, nen
from . import ns_nen as N
from .nen import Loi

TUAN_NHIP, IT_NGAY = 28, 7  # nhịp lấy 28 ngày gần nhất; dưới 7 ngày có số thì chưa ước tính


def la_cong(k):
    """Chỉ số cộng dồn: đầu kỳ luôn là 0, số kỳ trước chỉ để so."""
    return k['nguon'] in mt_so.NGUON and mt_so.NGUON[k['nguon']][2]


def cong_duoc(k):
    """Cộng các phần con lại có nghĩa: số cộng dồn, số nhập tay không phải phần trăm."""
    return la_cong(k) or not k['nguon'] and k['dv'] != '%'


def cong(ngay, n):
    return (dt.date.fromisoformat(ngay) + dt.timedelta(days=n)).isoformat()


def so_ngay(a, b):
    return max(0, (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1)


def ngay_le(tu, den):
    return {r[0] for r in N.db().execute('SELECT ngay FROM ngay_le WHERE ngay BETWEEN ? AND ?', (tu, den))}


def ngay_lam(a, b, le):
    """Số ngày từ a tới b, bỏ ngày lễ."""
    return so_ngay(a, b) - sum(a <= n <= b for n in le) if a <= b else 0


# ---------- Mốc ----------
def cac_ky(quy):
    """Các mốc của một kỳ: ba tháng của quý, bốn quý của năm."""
    return [f'{quy[:4]}-{i}' for i in range(1, 5)] if mt_so.la_nam(quy) else [f'{quy[:4]}-{int(quy[5]) * 3 - 2 + i:02d}' for i in range(3)]


def _khoang(ky):
    if len(ky) == 6:
        return mt_so.khoang(ky)
    return N.dau_cuoi(ky)


def chia_ngay(quy):
    """{mốc: số ngày làm} của một kỳ, ngày lễ không tính."""
    le = ngay_le(*mt_so.khoang(quy))
    return {k: ngay_lam(*_khoang(k), le) or 1 for k in cac_ky(quy)}


def chia_deu(quy, dich):
    """Chia đích theo số ngày làm của từng mốc, mốc cuối nhận phần lẻ để cộng lại đúng bằng đích. Bản cho trình duyệt: MT.chiaMoc ở js/mt-chung.js."""
    ngay = chia_ngay(quy)
    kq = {k: round(dich * n / sum(ngay.values()), 0 if dich >= 100 else 1) for k, n in ngay.items()}
    cuoi = list(kq)[-1]
    kq[cuoi] = round(dich - sum(v for k, v in kq.items() if k != cuoi), 3)
    return kq


def doc_moc(b, quy, dich, ten):
    """{kỳ: số} từ trình duyệt, đủ mọi mốc và cộng lại đúng bằng đích. None: không đặt mốc, coi như chia đều."""
    if b is None:
        return None
    ky = cac_ky(quy)
    if not isinstance(b, dict) or set(b) != set(ky) or any(type(v) not in (int, float) or not 0 <= v <= 1e12 for v in b.values()):
        raise Loi(f'Mốc của "{ten}" chưa đúng, nhập lại từng {"quý" if len(ky) == 4 else "tháng"}')
    if abs(sum(b.values()) - dich) > max(.5, dich * .002):
        raise Loi(f'Các mốc của "{ten}" cộng lại chưa bằng đích. Sửa mốc hoặc sửa đích')
    return {k: round(float(b[k]), 3) for k in ky}


def ghi_moc(d, kq_id, moc):
    d.execute('DELETE FROM mt_moc WHERE kq_id=?', (kq_id,))
    d.executemany('INSERT INTO mt_moc VALUES(?,?,?)', [(kq_id, k, v) for k, v in (moc or {}).items()])


def cac_moc(ids):
    """{id kết quả: {kỳ: số}}"""
    kq, ids = {}, list(ids)
    for r in nen.db().execute(f"SELECT kq_id,ky,dich FROM mt_moc WHERE kq_id IN({','.join('?' * len(ids))}) ORDER BY ky", ids):
        kq.setdefault(r[0], {})[r[1]] = r[2]
    return kq


def ke_hoach(quy, dich, moc, le, ngay):
    """Đáng lẽ hết ngày này phải được bao nhiêu."""
    tu, den = mt_so.khoang(quy)
    doan = [(*_khoang(k), v) for k, v in moc.items()] if moc and sum(moc.values()) else [(tu, den, dich)]
    tong = 0
    for a, b, v in doan:
        tong += v * min(1, ngay_lam(a, min(b, ngay), le) / (ngay_lam(a, b, le) or 1)) if ngay >= a else 0
    return tong


def nhip(ds, moc=None):
    """{id: phần trăm đáng lẽ phải đạt tới hết hôm qua}. Chỉ số cộng dồn theo mốc và ngày lễ, chỉ số khác theo thời gian đã qua của kỳ."""
    ds = list(ds)
    cong_don = [k for k in ds if la_cong(k) and k['dich'] > 0]
    if not cong_don:
        return {k['id']: mt_so.nhip(k['quy']) for k in ds}
    moc = cac_moc([k['id'] for k in cong_don]) if moc is None else moc
    le = {q: ngay_le(*mt_so.khoang(q)) for q in {k['quy'] for k in cong_don}}  # nhiều nhất hai kỳ: năm và quý
    qua, co = cong(N.nay(), -1), {k['id'] for k in cong_don}
    return {k['id']: max(0, min(100, round(ke_hoach(k['quy'], k['dich'], moc.get(k['id']), le[k['quy']], qua) * 100 / k['dich']))) if k['id'] in co else mt_so.nhip(k['quy']) for k in ds}


# ---------- Nhịp chạy, ước tính ----------
def _theo_ngay(ds, tu, den):
    """{(mã, cột): {ngày: số}} từ so_ngay cho các kết quả cộng thẳng được, một câu truy vấn."""
    cot = sorted({mt_so.NGUON[k['nguon']][4] for k in ds})
    if not cot:
        return {}
    kq = {}
    for r in nen.db().execute(f"SELECT d.ma,s.khoa,s.ngay,s.gia_tri FROM so_ngay s JOIN du_an d ON d.id=s.du_an_id WHERE s.khoa IN({','.join('?' * len(cot))}) AND s.ngay BETWEEN ? AND ?", (*cot, tu, den)):
        kq.setdefault((r[0], r[1]), {})[r[2]] = r[3]
    return kq


def _gop(k, so):
    """Số từng ngày của một kết quả (một hoặc mọi dự án), đã đổi sang đơn vị của nó."""
    cot, kq = mt_so.NGUON[k['nguon']][4], {}
    for ma in ([k['ma']] if k['ma'] else mt_so.cac_du_an('')):
        for n, v in so.get((ma, cot), {}).items():
            kq[n] = kq.get(n, 0) + (v / 1e6 if cot == 'doanh_so' else v)
    return kq


def _thang_duoc(k):
    return la_cong(k) and not k['rieng'] and bool(mt_so.NGUON[k['nguon']][4])


def du_bao(ds):
    """{id: {can, con, moi, du, du_p}} cho các kết quả cộng dồn và nhập tay có đích tăng dần.
    can: mỗi ngày còn lại phải thêm bao nhiêu. moi: 28 ngày qua mỗi ngày được bao nhiêu. du: ước tính cuối kỳ nếu giữ nhịp đó, hôm nay không tính hai lần."""
    nay, kq = N.nay(), {}
    ds = [k for k in ds if not k['giu'] and k['dich'] > 0 and (la_cong(k) or not k['nguon'] and k['dv'] != '%' and k['dich'] > k['dau'])]
    if not ds:
        return kq
    qua, xa = cong(nay, -1), cong(nay, -TUAN_NHIP)
    so, le = _theo_ngay([k for k in ds if _thang_duoc(k)], xa, nay), ngay_le(min(xa, nay), max(mt_so.khoang(k['quy'])[1] for k in ds))
    cu = {}
    for r in nen.db().execute(f"SELECT kq_id,ngay,gia_tri FROM ket_qua_so WHERE ngay>=? AND kq_id IN({','.join('?' * len(ds))}) ORDER BY ngay", (xa, *[k['id'] for k in ds])):
        cu.setdefault(r[0], []).append((r[1], r[2]))
    for k in ds:
        tu, den = mt_so.khoang(k['quy'])
        da, con = k['nay'] or 0, ngay_lam(max(nay, tu), den, le)
        moi, hom = None, 0  # hom: phần của hôm nay đã nằm trong da, None là hôm nay đã chốt số
        if _thang_duoc(k):
            ngay = _gop(k, so)
            hom = ngay.pop(nay, 0)
            if ngay and so_ngay(min(ngay), qua) >= IT_NGAY:
                moi = sum(ngay.values()) / (ngay_lam(min(ngay), qua, le) or 1)
        elif len(cu.get(k['id'], ())) > 1:
            (a, x), (b, y) = cu[k['id']][0], cu[k['id']][-1]
            if so_ngay(a, b) > IT_NGAY:
                moi = max(0, y - x) / (ngay_lam(cong(a, 1), b, le) or 1)
            hom = None if b == nay else 0
        mai = ngay_lam(max(cong(nay, 1), tu), den, le)  # hôm nay chỉ cộng phần còn thiếu so với nhịp, không cộng thêm cả ngày
        du = round(da + moi * mai + (max(0, moi - hom) if con > mai and hom is not None else 0), 1) if moi is not None and nay >= tu else None
        kq[k['id']] = {'con': con, 'can': round(max(0, k['dich'] - da) / con, 2) if con else None, 'moi': None if moi is None else round(moi, 2),
                       'du': du, 'du_p': None if du is None else round(du * 100 / k['dich'])}
    return kq


def chuoi(k, moc=None):
    """Điểm cuối từng tuần của kỳ để vẽ: {ngay, ke, that}. that None ở những tuần chưa tới."""
    tu, den = mt_so.khoang(k['quy'])
    nay, le = N.nay(), ngay_le(tu, den)
    diem = [cong(tu, i) for i in range(6, so_ngay(tu, den), 7 if not mt_so.la_nam(k['quy']) else 28)]
    diem = sorted({*diem, den, *([nay] if tu <= nay <= den else [])})
    if la_cong(k) and _thang_duoc(k):
        so, that, tong = _gop(k, _theo_ngay([k], tu, min(den, nay))), {}, 0
        for i in range(so_ngay(tu, min(den, nay))):
            tong += so.get(cong(tu, i), 0)
            that[cong(tu, i)] = round(tong, 1)
    else:
        that = {r[0]: r[1] for r in nen.db().execute('SELECT ngay,gia_tri FROM ket_qua_so WHERE kq_id=? AND ngay BETWEEN ? AND ?', (k['id'], tu, den))}
    co, kq = sorted(that), {'ngay': diem, 'that': [], 'ke': []}
    dau = 0 if la_cong(k) else k['dau']
    for d in diem:
        truoc = [n for n in co if n <= d]
        kq['that'].append(that[truoc[-1]] if truoc and d <= max(nay, co[-1]) else None)
        kq['ke'].append(round(ke_hoach(k['quy'], k['dich'], moc, le, d), 1) if la_cong(k) else k['dich'] if k['giu'] else round(dau + (k['dich'] - dau) * so_ngay(tu, d) / so_ngay(tu, den), 1))
    return kq


def dai(k, moc=None):
    """Dải mốc: từng tháng (hoặc từng quý của năm) đặt bao nhiêu, đã được bao nhiêu. Chỉ có ở chỉ số cộng dồn lấy được theo ngày."""
    if not la_cong(k):
        return []
    tu, den = mt_so.khoang(k['quy'])
    nay, moc = N.nay(), moc or chia_deu(k['quy'], k['dich'])
    so = _gop(k, _theo_ngay([k], tu, min(den, nay))) if _thang_duoc(k) else None
    kq = []
    for ky, v in moc.items():
        a, b = _khoang(ky)
        kq.append({'ky': ky, 'dich': v, 'tt': 'sau' if nay < a else 'qua' if nay > b else 'nay', 'da': None if so is None or nay < a else round(sum(x for n, x in so.items() if a <= n <= b), 1)})
    return kq


def lich_su(nguon, ma):
    """{nhip: mỗi ngày của 90 ngày qua, tot, tot_quy: quý trọn vẹn cao nhất, truoc, truoc_quy, ngay}: nền để nói đích dễ hay khó. None nếu chỉ số không cộng được từ so_ngay."""
    if not (nguon in mt_so.NGUON and mt_so.NGUON[nguon][4]):
        return None
    k, nay = {'nguon': nguon, 'ma': ma}, N.nay()
    so = _gop(k, _theo_ngay([k], cong(nay, -800), cong(nay, -1)))
    if not so:
        return None
    dau, gan, quy = min(so), cong(nay, -90), {}
    for n, v in so.items():
        quy[mt_so.quy_cua(n)] = quy.get(mt_so.quy_cua(n), 0) + v
    tron = {q: v for q, v in quy.items() if mt_so.khoang(q)[0] >= dau and mt_so.khoang(q)[1] < nay}
    tu = max(dau, gan)
    tot, truoc = max(tron, key=tron.get, default=''), max(tron, default='')
    return {'nhip': round(sum(v for n, v in so.items() if n >= tu) / (so_ngay(tu, cong(nay, -1)) or 1), 3), 'ngay': so_ngay(dau, cong(nay, -1)), 'tot': round(tron[tot], 1) if tot else None, 'tot_quy': tot,
            'truoc': round(tron[truoc], 1) if truoc else None, 'truoc_quy': truoc}
