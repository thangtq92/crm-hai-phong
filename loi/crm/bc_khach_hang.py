"""Báo cáo Khách hàng, và danh sách khách đứng sau mỗi con số (dùng chung với bc_hieu_qua.py).

Khách tính theo người phụ trách. Khách mới, chốt, lý do chưa mua: giống bao_cao() trong api_bao_cao.py.
"Đã mua", số lần mua, giá trị vòng đời: đơn Giao thành công, gồm đơn cũ nhập từ tệp và khách cũ chỉ có số gộp, cùng cách đếm với khach_da_mua (khach_mua.py).
"""
import datetime as dt
import json
import re
from collections import Counter
from functools import lru_cache

from . import ho_so, khach_mua, quy_trinh
from .bc_chung import _co_nhu_cau
from .bc_chung import MUA, Ky
from .cham_lai import DA_NOI, NGUOI
from .core import NGOAI_LE, NGUON, PIPELINE, Loi, cong_ngay, doc_int, hom_nay, route, rows
from .doanh_so import DON_DAU, KHACH, TINH
from .khach_so import LAN_MUA
from .rules import DUNG_HAN

IT_MAU = 20  # dưới số khách này thì chỉ nói số đếm, không nói tỷ lệ
TIEN_CAO = 2_000_000  # tổng đã mua từ mức này thì coi như khách tốt dù mới mua một lần
MAT = 180  # quá số ngày này từ lần nhận hàng gần nhất thì là đã nguội
LAU = ((30, '30–59 ngày'), (60, '60–89 ngày'), (90, '90–179 ngày'), (180, 'Từ 180 ngày'))
TUOI = ((0, 'Dưới 30'), (30, '30–39'), (40, '40–49'), (50, '50–59'), (60, 'Từ 60'))
GIOI = {'Chị': 'Nữ', 'Cô': 'Nữ', 'Bà': 'Nữ', 'Anh': 'Nam', 'Chú': 'Nam', 'Ông': 'Nam'}
QUAY_LAI = (30, 60, 90, 120, 150, 180)
TT_NHOM = (('Mới', PIPELINE[:1]), ('Đang tư vấn', [*PIPELINE[1:5], 'Không nghe máy']), ('Đang giao', PIPELINE[5:7]), ('Đã mua', PIPELINE[7:]),
           ('Có vướng mắc', ['Hủy đơn', 'Hoàn hàng', 'Khiếu nại']), ('Đã dừng chăm', ['Sai số', 'Không nhu cầu', 'Từ chối liên hệ']))
CHUA = 'Chưa rõ'


# ---------- Đọc ----------
def khach_moi(db, k, truoc=False):
    """Khách tạo trong kỳ kèm các mốc đã đi qua. Điều kiện giữ đúng như bao_cao()."""
    tg, a = k.trong('c.created', truoc)
    s, b = k.cua('c.owner_id')
    return rows(db.execute(f"""SELECT c.id, c.created, COALESCE(NULLIF(TRIM(c.source),''),'{CHUA}') nguon, TRIM(COALESCE(c.lost_reason,'')) ly_do,
          {'c.' + ho_so.O_NHOM['khoa'] if ho_so.O_NHOM else 'NULL'} nhom_khach, c.wish, c.age, c.area, c.xung_ho, {_co_nhu_cau()} nhu_cau,
          (SELECT MIN(created) FROM activities WHERE customer_id=c.id AND type='lien_he') goi_dau,
          EXISTS(SELECT 1 FROM activities WHERE customer_id=c.id AND type='lien_he' AND {DA_NOI}) noi_chuyen,
          (SELECT COUNT(DISTINCT substr(o.created,1,10)) FROM orders o WHERE o.customer_id=c.id AND {MUA}) so_don,
          EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {TINH} AND o.loai='Bán' AND o.status='Giao thành công') nhan
        FROM customers c WHERE {KHACH} AND {tg}{s}""", [*a, *b]))


def _da_mua(db, k, den):
    """Khách đã nhận hàng tính tới hết ngày den: {id, ngay: [ngày nhận, tăng dần], tien, lan: số lần mua, cuoi: lần cuối}.
    Nhiều đơn lên cùng một ngày là một lần mua, như màn Chăm lại khách hàng; tiền vẫn cộng đủ từng đơn. Khách chỉ có số gộp thì ngay rỗng, cuoi có thể rỗng."""
    s, b = k.cua('c.owner_id')
    kq, truoc = [], None
    # Đi theo từng khách trên chỉ mục, khỏi xếp lại mọi đơn theo ngày
    for i, ngay, tien, ban, len_ in db.execute(f"""SELECT o.customer_id, substr({khach_mua.NGAY_NHAN},1,10), o.total, o.loai='Bán', substr(o.created,1,10) FROM orders o{' JOIN customers c ON c.id=o.customer_id' if s else ''}
        WHERE o.status='Giao thành công' AND {khach_mua.NGAY_NHAN}<?{s} ORDER BY o.customer_id, o.delivered, o.id""", [cong_ngay(den, 1), *b]):
        if i != truoc:
            d, truoc, da = dict(id=i, ngay=[], tien=0), i, set()
            kq.append(d)
        if ban and len_ not in da:  # đơn đổi hàng chỉ góp tiền thu thêm, không phải một lần mua
            da.add(len_)
            d['ngay'].append(ngay)
        d['tien'] += tien
    kq = [d for d in kq if d['ngay']]
    for d in kq:
        d['ngay'].sort()  # đơn không ghi ngày nhận đứng trước theo chỉ mục
        d.update(lan=len(d['ngay']), cuoi=d['ngay'][-1])
    return kq + [dict(id=i, ngay=[], tien=tien, lan=n, cuoi=cuoi) for i, n, tien, cuoi in khach_mua.chi_so_gop(db, den, '1' + s, b)]


def _tong_da_mua(db, k, den):
    """(số khách, tổng tiền) của _da_mua(), để so kỳ trước mà không phải đọc từng đơn."""
    s, b = k.cua('c.owner_id')
    so, tien = db.execute(f"""SELECT COUNT(*), COALESCE(SUM(t),0) FROM (SELECT SUM(o.total) t FROM orders o{' JOIN customers c ON c.id=o.customer_id' if s else ''}
        WHERE o.status='Giao thành công' AND {khach_mua.NGAY_NHAN}<?{s} GROUP BY o.customer_id HAVING SUM(o.loai='Bán')>0)""", [cong_ngay(den, 1), *b]).fetchone()
    gop = khach_mua.chi_so_gop(db, den, '1' + s, b)
    return so + len(gop), tien + sum(g[2] for g in gop)


def _lau(db, k, dem=False):
    """Khách còn chăm được mà từ NGUOI ngày trở lên không ai liên hệ, tính tới hôm nay. dem: chỉ cần {số ngày: số khách}."""
    s, b = k.cua('c.owner_id')
    nay = hom_nay()
    ds = db.execute(f"""SELECT {'substr(cuoi,1,10), COUNT(*)' if dem else 'id, cuoi'} FROM (SELECT c.id, COALESCE((SELECT MAX(created) FROM activities WHERE customer_id=c.id AND type='lien_he'), c.created) cuoi
        FROM customers c WHERE c.dnc=0 AND c.trong_kho=0 AND c.status NOT IN(?,?){s}) WHERE cuoi<?{' GROUP BY 1' if dem else ''}""", [*DUNG_HAN, *b, cong_ngay(nay, 1 - NGUOI)])
    if dem:
        return {_cach(r[0], nay): r[1] for r in ds}
    return [dict(id=r['id'], ngay=_cach(r['cuoi'], nay)) for r in ds]


# ---------- Xếp nhóm ----------
def _nguong():
    """(tới kỳ mua lại, sắp mất): số ngày từ lần nhận hàng gần nhất, theo quy trình chăm lại đang dùng."""
    n = quy_trinh.ngung()
    return min(quy_trinh.mua_lai(), n - 1), n


def ten_nhom():
    lai, het = _nguong()
    return {'tot': ('Khách tốt', f'Mua trong {het} ngày, từ 2 lần hoặc từ 2 triệu'), 'moi': ('Mới mua', f'Lần đầu, trong {lai} ngày'),
            'nhac': ('Nên nhắc mua lại', f'Mua lần đầu {lai + 1}–{het} ngày trước'), 'sap': ('Sắp mất', f'{het + 1}–{MAT} ngày chưa mua lại'),
            'nguoi': ('Đã nguội', f'Hơn {MAT} ngày chưa mua lại')}


@lru_cache(4000)
def _so(ngay):
    return dt.date.fromisoformat(ngay).toordinal()


def _cach(a, b):
    return _so(b[:10]) - _so(a[:10])


def _bac(n, moc):
    return next(t for m, t in reversed(moc) if n >= m)


def nhom_mua(d, den, nguong=None):
    if not d['cuoi']:
        return ''  # sổ cũ không ghi ngày mua: không đoán, để riêng
    n, (lai, het) = _cach(d['cuoi'], den), nguong or _nguong()  # xếp cả nghìn khách thì nơi gọi tính ngưỡng một lần rồi đưa vào
    if n > MAT:
        return 'nguoi'
    if n > het:
        return 'sap'
    if d['lan'] > 1 or d['tien'] >= TIEN_CAO:
        return 'tot'
    return 'moi' if n <= lai else 'nhac'


def _tuoi(c):
    """Ô tuổi gõ tự do: '45', '45 tuổi', '1980'."""
    m = re.search(r'\d+', c['age'] or '')
    n = int(m[0]) if m else 0
    n = int(c['created'][:4]) - n if n > 1900 else n
    return _bac(n, TUOI) if 0 < n < 120 else CHUA


def _tinh(c):
    """'Đông Anh, Hà Nội' -> 'Hà Nội'; 'TP. Bắc Giang' -> 'Bắc Giang'."""
    s = re.sub(r'^(TP\.?|Thành phố|Tỉnh)\s+', '', (c['area'] or '').split(',')[-1].strip(), flags=re.I)
    return {'Hồ Chí Minh': 'TP.HCM', 'HCM': 'TP.HCM'}.get(s, s) or CHUA


def _nhom_khach(c):
    return ho_so.nhan(ho_so.O_NHOM, c['nhom_khach']) or ['Chưa hỏi']


def _muon(c):
    s = ' '.join((c['wish'] or '').split())
    return [s[:1].upper() + s[1:60] if s else 'Chưa hỏi']


# Mỗi cách chia trả danh sách nhãn của một khách mới (ô chọn nhiều thì có thể nhiều nhãn)
CHIA = {'nguon': lambda c: [c['nguon']], 'tuoi': lambda c: [_tuoi(c)], 'gioi': lambda c: [GIOI.get(c['xung_ho'], CHUA)], 'khu_vuc': lambda c: [_tinh(c)],
        **({'nhom_khach': _nhom_khach} if ho_so.O_NHOM else {}), 'mong_muon': _muon, 'ly_do': lambda c: [c['ly_do']] if c['ly_do'] and not c['so_don'] else []}
CUOI = {CHUA, 'Chưa hỏi'}


def chia(ds, loai, thu_tu=None):
    """[{ten, so, chot}] theo cách chia; nhiều trước, "Chưa rõ" cuối. thu_tu: giữ đúng thứ tự này."""
    kho = {}
    for c in ds:
        for t in CHIA[loai](c):
            d = kho.setdefault(t, dict(ten=t, so=0, chot=0))
            d['so'] += 1
            d['chot'] += c['so_don'] > 0
    vt = {t: i for i, t in enumerate(thu_tu or ())}
    return sorted(kho.values(), key=lambda d: (d['ten'] in CUOI, vt.get(d['ten'], 0), -d['so'], d['ten']))


# Phễu: (tên, điều kiện). Năm bước giữa giống pheu của bao_cao()
PHEU = (('Khách mới', lambda c: True), ('Đã gọi, nhắn', lambda c: c['goi_dau']), ('Đã nói chuyện', lambda c: c['noi_chuyen']),
        ('Có nhu cầu', lambda c: c['nhu_cau']), ('Chốt đơn', lambda c: c['so_don']), ('Đã nhận hàng', lambda c: c['nhan']),
        ('Mua lại', lambda c: c['nhan'] and c['so_don'] > 1))


# ---------- Báo cáo ----------
def _theo_thoi_gian(k, ds):
    """Chia kỳ theo ngày, tuần hoặc tháng cho vừa mắt; mỗi nguồn một loạt, nguồn lạ gộp vào Khác."""
    if k.so_ngay <= 31:
        dau = k.ngay()
    elif k.so_ngay <= 120:
        dau = k.ngay()[::7]
    else:
        dau = sorted({max(n[:8] + '01', k.tu) for n in k.ngay()})
    kieu = 'ngay' if k.so_ngay <= 31 else 'tuan' if k.so_ngay <= 120 else 'thang'
    so = {n: [0] * len(dau) for n in NGUON}
    for c in ds:
        n = c['created'][:10]
        i = sum(d <= n for d in dau) - 1
        so[c['nguon'] if c['nguon'] in so else 'Khác'][i] += 1
    return dict(kieu=kieu, dau=dau, loat=[dict(ten=t, so=v) for t, v in so.items()])


def _quay_lai(mua, den):
    """Theo tháng mua đầu: trong số khách đã đủ N ngày kể từ lần đầu, bao nhiêu người đã mua lần hai trong N ngày đó."""
    thang = {}
    for d in (d for d in mua if d['ngay']):  # chỉ có số gộp thì không biết lần đầu, lần hai cách nhau bao lâu
        thang.setdefault(d['ngay'][0][:7], []).append(d)
    kq = []
    for t in sorted(thang)[-9:]:
        o = []
        for n in QUAY_LAI:
            du = [d for d in thang[t] if _cach(d['ngay'][0], den) >= n]
            o.append([len(du), sum(len(d['ngay']) > 1 and _cach(d['ngay'][0], d['ngay'][1]) <= n for d in du)])
        kq.append(dict(thang=t, so=len(thang[t]), o=o))
    return kq


def _so_lan(d):
    return min(d['lan'], 3)


@route('GET', '/api/bao_cao/khach_hang', quyen='bc_khach_hang', nho_ca=True)
def khach_hang(x):
    k = Ky(x)
    s, b = k.cua('c.owner_id')

    def tong(truoc):
        ds, den = khach_moi(x.db, k, truoc), k.truoc[1] if truoc else k.den
        mua = [] if truoc else _da_mua(x.db, k, den)
        so, tien = _tong_da_mua(x.db, k, den) if truoc else (len(mua), sum(d['tien'] for d in mua))
        tg, a = k.trong('o.created', truoc)
        # Mua vào ngày khác lần đầu mới là mua lại, như khối Số lần mua: nhiều đơn lên cùng một ngày là một lần
        lai = x.db.execute(f"""SELECT COUNT(DISTINCT o.customer_id) FROM orders o JOIN customers c ON c.id=o.customer_id WHERE {MUA} AND {tg}{s}
            AND substr(o.created,1,10)>(SELECT substr(d.created,1,10) FROM orders d WHERE d.id={DON_DAU})""", [*a, *b]).fetchone()[0]
        return ds, mua, dict(moi=len(ds), chot=sum(c['so_don'] > 0 for c in ds), mua_lai=lai, da_mua=so,
                             vong_doi=round(tien / so) if so else 0)
    ds, mua, nay = tong(False)
    lau, bac = _lau(x.db, k, True), Counter()
    for n, so in lau.items():
        bac[_bac(n, LAU)] += so
    nhom = {n: dict(khoa=n, ten=t, mo=m, so=0, tien=0) for n, (t, m) in ten_nhom().items()}
    nhom[''] = dict(so=0, tien=0)  # đã mua nhưng sổ cũ không ghi ngày
    lan = {n: dict(khoa=n, ten=t, so=0, tien=0) for n, t in ((1, 'Mua 1 lần'), (2, 'Mua 2 lần'), (3, 'Từ 3 lần'))}
    ng = _nguong()
    for d in mua:
        for o in (nhom[nhom_mua(d, k.den, ng)], lan[_so_lan(d)]):
            o['so'] += 1
            o['tien'] += d['tien']
    tt = dict(x.db.execute(f'SELECT c.status, COUNT(*) FROM customers c WHERE {KHACH}{s} GROUP BY 1', b).fetchall())
    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'it_mau': IT_MAU, 'nay': {**nay, 'lau': sum(lau.values())}, 'cu': tong(True)[2],
            'thoi_gian': _theo_thoi_gian(k, ds),
            'chia': {n: chia(ds, n, [t for _, t in TUOI] if n == 'tuoi' else None) for n in CHIA},
            'chua_ro_ngay': nhom.pop('')['so'], 'nhom': list(nhom.values()), 'so_lan': list(lan.values()), 'quay_lai': dict(moc=QUAY_LAI, hang=_quay_lai(mua, k.den)),
            'lau': [dict(khoa=m, ten=t, so=bac[t]) for m, t in LAU],
            'trang_thai': [dict(ten=t, ds=[[n, tt[n]] for n in ds_ if tt.get(n)]) for t, ds_ in TT_NHOM]}


# ---------- Danh sách khách sau mỗi con số ----------
@route('GET', '/api/bao_cao/khach_hang/ds', quyen=('bc_khach_hang', 'bc_hieu_qua'))
def ds_sau_so(x):
    """loai = một khóa của CHIA, 'nhom', 'so_lan', 'lau' hoặc 'pheu' (khoa = số thứ tự bước: khách dừng ngay trước bước đó)."""
    if not x.co('khach'):
        raise Loi('Bạn chưa có quyền xem danh sách khách', 403)
    k, loai, khoa = Ky(x), x.q.get('loai') or '', x.q.get('khoa') or ''
    if loai in CHIA:
        ids = [c['id'] for c in khach_moi(x.db, k) if khoa in CHIA[loai](c)]
    elif loai == 'pheu':
        i = doc_int(khoa, 'Bước', 1, len(PHEU) - 1)
        ids = [c['id'] for c in khach_moi(x.db, k) if PHEU[i - 1][1](c) and not PHEU[i][1](c)]
    elif loai == 'nhom':
        ng = _nguong()
        ids = [d['id'] for d in _da_mua(x.db, k, k.den) if nhom_mua(d, k.den, ng) == khoa]
    elif loai == 'so_lan':
        ids = [d['id'] for d in _da_mua(x.db, k, k.den) if str(_so_lan(d)) == khoa]
    elif loai == 'lau':
        ten = dict(LAU).get(doc_int(khoa, 'Số ngày'))
        ids = [d['id'] for d in _lau(x.db, k) if _bac(d['ngay'], LAU) == ten]
    else:
        raise Loi('Không có danh sách này')
    return dong_khach(x, ids, {'lau': 'lien_he', 'nhom': 'tien DESC', 'so_lan': 'tien DESC'}.get(loai, 'c.created DESC'))


def dong_khach(x, ids, xep):
    """Một trang danh sách khách, dùng chung cho mọi báo cáo có bấm vào con số. xep là câu xếp viết sẵn trong mã, không lấy từ người dùng."""
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100)
    gop = khach_mua.co_cot(x.db, 'customers', 'so_don_mua')  # khách cũ chỉ có số gộp
    lon = lambda cau, cot: f'MAX({cau},c.{cot})' if gop else cau
    return {'tong': len(ids), 'ds': rows(x.db.execute(f"""SELECT c.id, c.name, c.phone, c.dnc, c.status, c.anh, c.xung_ho, u.name owner_name, c.created,
          (SELECT MAX(created) FROM activities WHERE customer_id=c.id AND type='lien_he') lien_he,
          COALESCE(NULLIF((SELECT COUNT(DISTINCT substr(created,1,10)) FROM orders WHERE customer_id=c.id AND loai='Bán' AND status='Giao thành công'),0),{'c.so_don_mua' if gop else 0}) so_lan,
          (SELECT COUNT(*) FROM orders o WHERE o.customer_id=c.id AND {LAN_MUA} AND o.status<>'Giao thành công') dang_di,
          {lon("(SELECT COALESCE(SUM(total),0) FROM orders WHERE customer_id=c.id AND status='Giao thành công')", 'tien_mua')} tien
        FROM customers c LEFT JOIN users u ON u.id=c.owner_id WHERE c.id IN(SELECT value FROM json_each(?))
        ORDER BY {xep}, c.id DESC LIMIT ? OFFSET ?""", (json.dumps(ids), moi, (trang - 1) * moi)))}


assert {n for _, ds_ in TT_NHOM for n in ds_} == {*PIPELINE, *NGOAI_LE}  # thêm trạng thái mới thì xếp vào một nhóm ở TT_NHOM
