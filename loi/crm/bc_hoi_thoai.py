"""Báo cáo Hội thoại: cuộc gọi và tin nhắn đã ghi lại (activities 'lien_he'), ghi chú, phiếu chấm, sự cố.

Lần liên hệ tính theo người gọi, sự cố theo người phụ trách khách. Hệ thống chưa ghi độ dài cuộc gọi, tin khách nhắn tới và bản ghi âm nên không báo cáo.
"""
import json
import re
import unicodedata
from functools import lru_cache

from . import quyen
from .diem import CHUA_DU, TOI_DA
from .bc_chung import MUA, Ky
from .cham_lai import DA_NOI
from .core import KENH, KET_QUA, LY_DO, cong_ngay, kich_ban, route, rows

TU_RO = 5       # ghi chú từ ngần này từ thì coi là đủ ý
TU_DAI = 15
NGAY_TUAN = 62  # kỳ dài hơn thì gộp theo tuần
KHO_CHIU = 'Khó chịu, kích ứng'

# Chủ đề đếm trong ghi chú: (tên, các từ khóa có dấu). Dự án thêm, hoặc thay chủ đề cùng tên, ở kich_ban.json: "chu_de": [{"ten", "tu": []}]
CHU_DE = [
    ('Giá, ưu đãi', r'(?<!đánh )giá(?! trị)', 'đắt', 'mắc tiền', 'giảm giá', 'khuyến mãi', 'ưu đãi', 'phí giao', 'phí ship', 'chi phí', 'ngân sách'),
    ('Cách dùng', 'cách dùng', 'lượng dùng', 'dùng thế nào', 'dùng sao'),
    ('Thành phần, giấy tờ', 'thành phần', 'nguồn gốc', 'xuất xứ', 'giấy tờ', 'chứng nhận', 'hóa chất', 'hoá chất', 'hàng giả'),
    ('Mùi hương', 'mùi', 'thơm'),
    ('Đang dùng loại khác', 'loại khác', 'hãng khác'),
    ('Hỏi người nhà', 'người nhà', 'gia đình', 'hỏi chồng', 'hỏi vợ', 'chồng', 'vợ'),
    ('Sắp hết, mua thêm', 'sắp hết', 'dùng hết', 'mua thêm', 'đặt thêm', 'mua lại'),
    ('Giao hàng', 'giao hàng', 'nhận hàng', 'giao chậm', 'ship', 'bưu tá', 'đổi trả'),
    ('Đang bận', 'bận', 'gọi lại', 'hôm khác', 'đang đi đường'),
    ('Còn phân vân', 'suy nghĩ', 'băn khoăn', 'phân vân', 'cân nhắc', 'chưa quyết', 'xem thêm', 'thêm thời gian'),
    ('Khen, hài lòng', 'hài lòng', 'khen', 'thích', 'ưng', 'thấy hợp', 'cảm ơn'),
    (KHO_CHIU, 'kích ứng', 'dị ứng', 'mẩn', 'mẩn đỏ', 'đỏ rát', 'rát', 'châm chích', 'nổi mụn', 'sưng'),
]
_RIENG = {c['ten']: [re.escape(t.lower()) for t in c['tu']] for c in kich_ban().get('chu_de') or () if c.get('tu')}
CHU_DE = [(ten, *_RIENG.pop(ten, tu)) for ten, *tu in CHU_DE] + [(ten, *tu) for ten, tu in _RIENG.items()]
_MAU = [(ten, re.compile(r'(?<!\w)(?:' + '|'.join(tu) + r')(?!\w)')) for ten, *tu in CHU_DE]
_PHU_DINH = re.compile(r'(?<!\w)(?:không|chưa|hết|khỏi)(?: còn| bị| thấy| hề| có)? $')
_TU_MAY = re.compile(r'Chốt đơn #\d+$')  # phần mềm tự ghi khi lên đơn


@lru_cache(3000)
def doc_ghi_chu(s):
    """(ghi chú đã bỏ phần phần mềm tự thêm, số từ, các chủ đề). Từ khóa bị phủ định ("không ngứa") thì không đếm."""
    s = re.sub(r'\s*\(Lý do: [^)]*\)$', '', re.sub(r'^\[[^\]]*\]\s*', '', s or '')).strip()
    t = unicodedata.normalize('NFC', s).lower()
    return s, len(re.findall(r'\w+', t)), tuple(n for n, m in _MAU if any(not _PHU_DINH.search(t[:k.start()]) for k in m.finditer(t)))


def _tong(db, k, truoc=False):
    s, a = k.trong('created', truoc)
    s2, a2 = k.cua('user_id')
    return {c: v or 0 for c, v in dict(db.execute(f"""SELECT COUNT(*) lan, COUNT(DISTINCT customer_id) khach, SUM{DA_NOI} noi, SUM(result LIKE 'Gọi điện:%') goi,
        SUM(result LIKE 'Gọi điện:%' AND result NOT LIKE '%: Không nghe máy') nghe FROM activities WHERE type='lien_he' AND {s}{s2}""", a + a2).fetchone()).items()}


def _ghi_chu(db, k, truoc=False):
    """Ghi chú của lần liên hệ và ghi chú rời trong kỳ, mới trước."""
    s, a = k.trong('a.created', truoc)
    s2, a2 = k.cua('a.user_id')
    lay = f"""SELECT a.customer_id kh, COALESCE(a.user_id,0) nv, a.content, a.created, {{}} noi FROM activities a WHERE a.type='{{}}' AND {s}{s2}"""
    ds = rows(db.execute(lay.format(DA_NOI.replace('result', 'a.result'), 'lien_he'), a + a2)) + rows(db.execute(lay.format('NULL', 'ghi_chu'), a + a2))
    for d in ds:
        d['chu'], d['tu'], d['cd'] = doc_ghi_chu(d.pop('content'))
        d['tinh'] = bool(d['noi']) and not _TU_MAY.match(d['chu'])  # chỉ đòi ghi chú ở lần đã nói chuyện
    return sorted(ds, key=lambda d: d['created'], reverse=True)


def _do_day_du(ds):
    t = [d['tu'] for d in ds if d['tinh']]
    return dict(can=len(t), trong=sum(n == 0 for n in t), ngan=sum(0 < n < TU_RO for n in t), vua=sum(TU_RO <= n < TU_DAI for n in t), dai=sum(n >= TU_DAI for n in t))


def _tieu_chi(db, k, truoc=False):
    tu, den = k.truoc if truoc else (k.tu, k.den)
    s, a = k.cua('user_id')
    ds = [json.loads(r[0]) for r in db.execute(f'SELECT points FROM scores WHERE rank<>? AND call_date>=? AND call_date<=?{s}', [CHUA_DU, tu, den, *a])]
    return len(ds), [round(sum(p.get(str(i), 0) for p in ds) / (m * len(ds)) * 100, 1) if ds else None for i, m in enumerate(TOI_DA)]


@route('GET', '/api/bao_cao/hoi_thoai', quyen='bc_hoi_thoai', nho_ca=True)
def hoi_thoai(x):
    k = Ky(x)
    db, het = x.db, x.co('xem_het')
    s, a = k.trong('created')
    s2, a2 = k.cua('user_id')
    dk, ts = f"FROM activities WHERE type='lien_he' AND {s}{s2}", a + a2

    theo = {r['ngay']: r for r in db.execute(f'SELECT substr(created,1,10) ngay, COUNT(*) lan, SUM{DA_NOI} noi {dk} GROUP BY 1', ts)}
    buoc, ngay = (7 if k.so_ngay > NGAY_TUAN else 1), k.ngay()
    theo_ngay = []
    for i in range(0, len(ngay), buoc):
        o = [theo[n] for n in ngay[i:i + buoc] if n in theo]
        theo_ngay.append(dict(tu=ngay[i], lan=sum(r['lan'] for r in o), noi=sum(r['noi'] for r in o)))

    kenh = {(c, q): 0 for c in KENH for q in KET_QUA}
    for r in db.execute(f'SELECT result, COUNT(*) n {dk} GROUP BY 1', ts):
        c, _, q = (r['result'] or '').partition(': ')
        c = c if c in KENH else 'Khác'
        kenh[c, q or 'Không rõ'] = kenh.get((c, q or 'Không rõ'), 0) + r['n']

    gio = rows(db.execute(f"""SELECT (CAST(strftime('%w',created) AS INTEGER)+6)%7 thu, CAST(substr(created,12,2) AS INTEGER) gio, COUNT(*) lan,
        SUM(result LIKE 'Gọi điện:%') goi, SUM(result LIKE 'Gọi điện:%' AND result NOT LIKE '%: Không nghe máy') nghe {dk} GROUP BY 1,2""", ts))

    # Lý do: khách được liên hệ trong kỳ, lý do chưa mua trong hồ sơ, thiếu thì lấy điều băn khoăn (như Hiệu quả chăm lại)
    ly_do, chua_ghi = [], 0
    for r in db.execute(f"""SELECT COALESCE(NULLIF(TRIM(c.lost_reason),''), CASE WHEN TRIM(c.concern) IN({','.join('?' * len(LY_DO))}) THEN TRIM(c.concern) END, '') ten,
            COUNT(*) khach, SUM(EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {MUA})) chot
            FROM customers c WHERE c.id IN(SELECT customer_id {dk}) GROUP BY 1 ORDER BY 2 DESC, 1""", LY_DO + ts):
        if r['ten']:
            ly_do.append(dict(r))
        else:
            chua_ghi = r['khach'] - r['chot']

    gc, gc_truoc = _ghi_chu(db, k), _ghi_chu(db, k, True)
    dem, dem_truoc, vi_du = {}, {}, {}
    for kho, ds in ((dem, gc), (dem_truoc, gc_truoc)):
        for d in ds:
            for c in d['cd']:
                kho.setdefault(c, set()).add(d['kh'])
    ten_kh = {r['id']: r for r in db.execute(f"SELECT id,name,owner_id FROM customers WHERE id IN(SELECT customer_id FROM activities WHERE type IN('lien_he','ghi_chu') AND {s}{s2})", ts)}

    def duoc_xem(i):
        """Khách đã chuyển cho người khác thì không lộ tên và ghi chú."""
        return i in ten_kh and (het or ten_kh[i]['owner_id'] == x.user['id'])
    for d in gc:
        for c in d['cd']:
            v = vi_du.setdefault(c, [])
            if len(v) < 6 and duoc_xem(d['kh']) and all(d['chu'] != e['chu'] and d['kh'] != e['id'] for e in v):
                v.append(dict(id=d['kh'], name=ten_kh[d['kh']]['name'], chu=d['chu'][:300], created=d['created']))
    chu_de = sorted((dict(ten=c, khach=len(v), truoc=len(dem_truoc.get(c, ())), vi_du=vi_du.get(c, [])) for c, v in dem.items()), key=lambda d: (-d['khach'], d['ten']))

    # Sự cố: theo người phụ trách khách
    s3, a3 = k.trong('i.created')
    s4, a4 = k.cua('c.owner_id')
    su_co = rows(db.execute(f"""SELECT i.id, i.customer_id, c.name, i.product, i.severity, i.description, i.status, i.created FROM incidents i
        JOIN customers c ON c.id=i.customer_id WHERE {s3}{s4} ORDER BY i.status='Đang xử lý' DESC, i.created DESC LIMIT 500""", a3 + a4))
    s3, a3 = k.trong('i.created', True)
    su_co_truoc = db.execute(f'SELECT COUNT(*) FROM incidents i JOIN customers c ON c.id=i.customer_id WHERE {s3}{s4}', a3 + a4).fetchone()[0]
    # Ghi chú có nhắc khó chịu mà quanh ngày đó chưa có phiếu sự cố
    kho = {}
    for d in gc:
        if KHO_CHIU in d['cd'] and len(kho) < 500 and duoc_xem(d['kh']):
            kho.setdefault(d['kh'], d)
    phieu = {}
    if kho:
        for r in db.execute(f"SELECT customer_id, created FROM incidents WHERE customer_id IN({','.join('?' * len(kho))})", list(kho)):
            phieu.setdefault(r[0], []).append(r[1])
    chua_phieu = [dict(id=i, name=ten_kh[i]['name'], chu=d['chu'][:300], created=d['created']) for i, d in kho.items()
                  if not any(p >= cong_ngay(d['created'], -7) for p in phieu.get(i, ()))][:50]

    nv = []
    if het and k.ai is None:
        ro = {}
        for d in gc:
            if d['tinh']:
                r = ro.setdefault(d['nv'], [0, 0])
                r[0] += 1
                r[1] += d['tu'] >= TU_RO
        nv = [dict(r, ghi_can=ro.get(r['id'], (0, 0))[0], ghi_ro=ro.get(r['id'], (0, 0))[1]) for r in rows(db.execute(
            f"""SELECT COALESCE(a.user_id,0) id, COALESCE(u.name,'Không rõ') name, a.lan, a.noi, a.goi, a.nghe FROM (SELECT user_id, COUNT(*) lan, SUM{DA_NOI} noi,
                SUM(result LIKE 'Gọi điện:%') goi, SUM(result LIKE 'Gọi điện:%' AND result NOT LIKE '%: Không nghe máy') nghe {dk} GROUP BY 1) a
                LEFT JOIN users u ON u.id=a.user_id ORDER BY a.lan DESC, u.name""", ts))]
        ql = quyen.ds_quan_ly(db)
        if gom := [r for r in nv if r['id'] in ql]:  # cấp quản lý gom một dòng đứng cuối
            nv = [r for r in nv if r['id'] not in ql] + [{'id': 'ql', 'name': 'Quản lý', **{c: sum(r[c] or 0 for r in gom) for c in gom[0] if c not in ('id', 'name')}}]
    so_phieu, tc = _tieu_chi(db, k)
    phieu_truoc, tc_truoc = _tieu_chi(db, k, True)
    return {'tu': k.tu, 'den': k.den, 'truoc_tu': k.truoc[0], 'truoc_den': k.truoc[1], 'buoc': buoc,
            'nay': {**_tong(db, k), 'su_co': len(su_co)}, 'truoc': {**_tong(db, k, True), 'su_co': su_co_truoc},
            'theo_ngay': theo_ngay, 'kenh': [dict(kenh=c, kq=q, n=n) for (c, q), n in kenh.items() if n], 'gio': gio,
            'ly_do': ly_do, 'chua_ghi_ly_do': chua_ghi, 'ghi_chu': {**_do_day_du(gc), 'tu_ro': TU_RO, 'tu_dai': TU_DAI}, 'ghi_chu_truoc': _do_day_du(gc_truoc),
            'tieu_chi': dict(so=so_phieu, so_truoc=phieu_truoc, pt=tc, truoc=tc_truoc), 'chu_de': chu_de, 'su_co': su_co, 'chua_phieu': chua_phieu, 'nv': nv}
