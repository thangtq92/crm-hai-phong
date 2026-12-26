"""Báo cáo Nguồn bán: cửa hàng, Page, nguồn đơn, chiến dịch, quảng cáo, bài viết, marketer nào ra đơn và ra tiền.

Tính từ orders nối don_pos, cùng định nghĩa với bc_doanh_so.py nên tổng khớp báo cáo Doanh số: đơn lên trong kỳ, trừ hủy và hoàn; đơn đổi hàng chỉ góp tiền thu thêm.
Đơn không qua POS Cake vẫn nằm trong bảng (một dòng riêng) để cộng các dòng lại đúng bằng tổng. Đơn trước lúc nối: dự án lấy POS Cake làm gốc thì luôn tính; dự án có sẵn lịch sử đơn thì chỉ tính khi ca_cu=1. Xem doanh_so.py.
Tỷ lệ hủy, hoàn: trên mọi đơn lên trong kỳ, kể cả đơn đã hủy, hoàn; khác tỷ lệ hoàn ở Hàng hoàn, tính trên đơn đã xong. Khách chỉ để lại số rồi bị hủy khi chưa lên hàng thì không phải đơn hủy."""
import datetime as dt
import json
import re

from .bc_chung import Ky
from .doanh_so import CHUA_LEN, CON_HIEU_LUC, DE_SO, LUC_XONG, TRONG, han_truoc, nhap
from .core import Loi, cong_ngay, doc_int, hom_nay, one, route, rows
from .nguon import cau_hinh, pancake as pc, pk_ban

QUYEN = 'bc_hieu_qua'
KHONG_POS = '\x02'  # nhóm "Đơn không qua POS Cake"
QC = '\x01'         # khóa nhóm tạm: chiến dịch suy ra từ mã quảng cáo
_pos = lambda cot: f"CASE WHEN p.order_id IS NULL THEN '{KHONG_POS}' ELSE {cot} END"
# mã chiều: (biểu thức nhóm, tên khi trống)
CHIEU = {
    'cua_hang': ('o.cua_hang', 'Chưa rõ cửa hàng'),
    'page': (_pos("COALESCE(NULLIF(p.page_id,''),p.page)"), 'Không qua Page'),
    'nguon': (_pos('p.nguon'), 'Chưa rõ nguồn'),
    'camp': (_pos(f"CASE WHEN p.utm_camp<>'' THEN p.utm_camp WHEN p.quang_cao<>'' THEN '{QC}'||p.quang_cao ELSE '' END"), 'Không từ chiến dịch nào'),
    'quang_cao': (_pos('p.quang_cao'), 'Không từ quảng cáo'),
    'bai_viet': (_pos('p.bai_viet'), 'Không gắn bài viết'),
    'marketer': (_pos('p.marketer'), 'Chưa có marketer'),
}
SO = ('so_don', 'tien', 'giao_so', 'giao_tien', 'huy', 'hoan')
XEP = {'tien': lambda r: (-r['tien'], -r['truoc_tien']), 'so_don': lambda r: (-r['so_don'], -r['tien']), 'bo': lambda r: (-r['huy'] - r['hoan'], -r['tien'])}


def _ca_cu(x):
    return x.q.get('ca_cu') == '1'


def _dk(x):
    return '' if _ca_cu(x) else f' AND {TRONG}'


def _nhom(x, k, cot):
    """[{k, so_don, tien, giao_so, giao_tien, huy, hoan, và truoc_* của kỳ trước}]. Hàng đã giao của kỳ trước chỉ tính tới cùng thời điểm như hôm nay, như báo cáo Doanh số."""
    s, a = k.cua('o.user_id')
    han = han_truoc(k.tu, k.truoc[0])
    (w1, b1), (w2, b2) = k.trong('o.created'), k.trong('o.created', True)

    def tinh(ky, ten):
        return f"""SUM({ky} AND ban AND con) {ten}so_don, SUM(CASE WHEN {ky} AND con THEN total ELSE 0 END) {ten}tien, SUM({ky} AND ban AND giao) {ten}giao_so,
            SUM(CASE WHEN {ky} AND giao THEN total ELSE 0 END) {ten}giao_tien, SUM({ky} AND ban AND status='Hủy đơn' AND NOT de_so) {ten}huy, SUM({ky} AND ban AND status='Hoàn hàng') {ten}hoan"""
    return rows(x.db.execute(f"""SELECT k, {tinh('nay', '')}, {tinh('NOT nay', 'truoc_')} FROM (
          SELECT {cot} k, o.created>=? nay, {DE_SO} de_so, o.total, o.status, o.loai='Bán' ban, o.{CON_HIEU_LUC} AND NOT {nhap()} con,
            o.status='Giao thành công' AND (o.created>=? OR {LUC_XONG}<?) giao
          FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id WHERE (({w1}) OR ({w2})){_dk(x)}{s}) GROUP BY k""", [k.tu, k.tu, han, *b1, *b2, *a]))


def _camp(db, shop):
    """(mọi chiến dịch, {mã quảng cáo: chiến dịch}, {mã hoặc tên: chiến dịch})."""
    ds = rows(db.execute('SELECT * FROM pos_camp WHERE shop=?', (shop,)))
    return ds, {q: c for c in ds for q in json.loads(c['qc'])}, {**{c['ten']: c for c in ds}, **{c['id']: c for c in ds}}


def _dat_ten(db, shop, chieu, ds):
    """Đổi mã nhóm thành tên đọc được, gộp các nhóm về cùng một tên chiến dịch. trong=1: nhóm chưa rõ, luôn xếp cuối."""
    rong = CHIEU[chieu][1]
    nguon = pk_ban.ten_nguon(db, shop) if chieu in ('page', 'bai_viet') else {}
    _, theo_qc, theo_ma = _camp(db, shop) if chieu in ('camp', 'quang_cao') else ([], {}, {})
    kq = {}
    page = {r[0]: r[1] for r in db.execute("SELECT page_id, MAX(page) FROM don_pos WHERE page_id<>'' GROUP BY 1")} if chieu in ('page', 'bai_viet') else {}
    bai = {r[0]: r[1] for r in db.execute("SELECT bai_viet, MAX(page_id) FROM don_pos WHERE bai_viet<>'' GROUP BY 1")} if chieu == 'bai_viet' else {}
    ten_page = lambda i: page.get(i) or nguon.get(i) or (f'Page {i}' if i else '')
    for r in ds:
        k, phu, link = r.pop('k') or '', '', ''
        if k == KHONG_POS:
            ten = 'Đơn không qua POS Cake'
        elif not k:
            ten = rong
        elif chieu == 'page':
            ten = ten_page(k)
        elif chieu == 'camp':
            c = theo_qc.get(k[1:]) if k[0] == QC else theo_ma.get(k)
            ten, phu = (c['ten'], c['tk']) if c else ('Quảng cáo chưa rõ chiến dịch', '') if k[0] == QC else (k, '')
        elif chieu == 'quang_cao':
            c = theo_qc.get(k)
            ten, phu = f'Quảng cáo {k}', c['ten'] if c else ''
        elif chieu == 'bai_viet':
            ten, phu = f"Bài {k.split('_')[-1]}", ten_page(bai.get(k, ''))
            ma = k if '_' in k else f"{bai.get(k, '')}_{k}"
            link = 'https://www.facebook.com/' + ma if re.fullmatch(r'\d+_\d+', ma) else ''
        else:
            ten = k
        khoa = (ten, phu, k if chieu in ('page', 'quang_cao', 'bai_viet') else '')
        g = kq.setdefault(khoa, dict(ten=ten, phu=phu, link=link, trong=int(k in ('', KHONG_POS)), **{t + c: 0 for t in ('', 'truoc_') for c in SO}))
        for c, v in r.items():
            g[c] += v or 0
    return [g for g in kq.values() if any(g[c] for c in g if c in SO or c.startswith('truoc_'))]


@route('GET', '/api/pos/ban', quyen=QUYEN)
def tong_quan(x):
    db, k, ch = x.db, Ky(x), cau_hinh(x.db, pc.NGUON)
    tong = (_nhom(x, k, "''") or [{}])[0]
    s, a = k.cua('o.user_id')
    w, b = k.trong('o.created')
    gio = k.so_ngay == 1
    moc = [f'{h:02d}' for h in range(24)] if gio else k.ngay()
    vi, cot = {m: i for i, m in enumerate(moc)}, {}
    for r in db.execute(f"""SELECT o.cua_hang, substr(o.created,{'12,2' if gio else '1,10'}), SUM(o.total) FROM orders o WHERE o.{CON_HIEU_LUC}{_dk(x)} AND {w}{s} GROUP BY 1,2""", [*b, *a]):
        cot.setdefault(r[0] or CHIEU['cua_hang'][1], [0] * len(moc))[vi[r[1]]] += r[2]
    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'theo_gio': gio, 'moc': moc, 'tong': {c: tong.get(c) or 0 for c in (t + c for t in ('', 'truoc_') for c in SO)},
            'duong': sorted(([t, v] for t, v in cot.items()), key=lambda c: (-sum(c[1]), c[0])),
            'don_cu': db.execute(f"SELECT COUNT(*) FROM orders o WHERE NOT {TRONG} AND NOT {CHUA_LEN} AND o.loai='Bán' AND {w}{s}", [*b, *a]).fetchone()[0],
            'ca_cu': _ca_cu(x), 'noi': bool(ch.get('shop')), 'moc_bat': ch.get('moc_bat', ''),
            'doi': _doi_chieu(x, k, ch) if x.co('xem_het') and k.ai is None else None, 'qc': _quang_cao(x, k, ch)}


@route('GET', '/api/pos/ban/bang', quyen=QUYEN)
def bang(x):
    """chieu (một khóa của CHIEU), xep (tien, so_don, bo), trang, moi_trang, cùng tu, den, owner, ca_cu."""
    chieu, xep = x.q.get('chieu') or 'cua_hang', x.q.get('xep') or 'tien'
    if chieu not in CHIEU or xep not in XEP:
        raise Loi('Không có cách xem này')
    moi, trang = doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    ds = _dat_ten(x.db, cau_hinh(x.db, pc.NGUON).get('shop', ''), chieu, _nhom(x, Ky(x), CHIEU[chieu][0]))
    ds.sort(key=lambda r: (r['trong'], *XEP[xep](r), r['ten']))
    trang = max(1, min(trang, -(-len(ds) // moi)))
    return {'tong': len(ds), 'trang': trang, 'ds': ds[(trang - 1) * moi:trang * moi]}


def _doi_chieu(x, k, ch):
    """Tiền hàng sau giảm giá theo ngày lên đơn, đơn đã chốt, trừ đơn hoàn: thống kê POS Cake và CRM. Cả cửa hàng, gồm đơn trước lúc nối."""
    if not ch.get('shop'):
        return None
    nho = cau_hinh(x.db, pk_ban.NHO)
    nho = nho if nho.get('shop') == ch['shop'] else {}
    loi = nho.get('loi', {}).get('ngay') or ((ch.get('phan') or {}).get(pk_ban.MA) or {}).get('loi', '')
    w, b = k.trong('o.created')
    chua = ','.join(map(str, pk_ban.CHUA_CHOT))
    crm = {r['ngay']: r for r in x.db.execute(f"""SELECT substr(o.created,1,10) ngay, SUM(p.tt_goc NOT IN({chua})) so, SUM(CASE WHEN p.tt_goc NOT IN({chua}) THEN o.subtotal-o.discount ELSE 0 END) tien,
          SUM(p.tt_goc IN({chua})) chua FROM orders o JOIN don_pos p ON p.order_id=o.id WHERE p.shop=? AND o.{CON_HIEU_LUC} AND {w} GROUP BY 1""", [ch['shop'], *b])}
    ds = []
    for r in x.db.execute('SELECT * FROM pos_ban_ngay WHERE shop=? AND ngay>=? AND ngay<=? ORDER BY ngay DESC', (ch['shop'], max(k.tu, ch.get('tu_ngay', '')), k.den)):
        c = crm.get(r['ngay'])
        d = dict(ngay=r['ngay'], so_pos=r['so'] - r['hoan_so'], tien_pos=r['hang'] - r['giam'] - r['hoan_hang'] + r['hoan_giam'],
                 so_crm=c['so'] if c else 0, tien_crm=c['tien'] if c else 0, chua=c['chua'] if c else 0, dang=r['ngay'] == hom_nay())
        ds.append({**d, 'lech': (d['so_pos'], d['tien_pos']) != (d['so_crm'], d['tien_crm'])})
    return {'ds': ds, 'luc': nho.get('luc', {}).get('ngay', ''), 'loi': loi}


@route('GET', '/api/pos/ban/qc', quyen='mkt_tien')
def quang_cao(x):
    """Chiến dịch lấy từ POS Cake, cho màn Quảng cáo. qc=None: chưa có hoặc không được xem."""
    return {'qc': _quang_cao(x, None, cau_hinh(x.db, pc.NGUON))}


def _quang_cao(x, k, ch):
    """Chi và đơn của từng chiến dịch trong 7 ngày gần nhất, không theo kỳ đang xem vì POS Cake trả tiền chi gộp cả khoảng."""
    if not (ch.get('shop') and (k is None or k.ai is None) and x.co('xem_het') and x.co('mkt_tien')):
        return None
    nho = cau_hinh(x.db, pk_ban.NHO)
    if nho.get('shop') != ch['shop'] or not nho.get('qc_tu'):
        return None
    ds, theo_qc, theo_ma = _camp(x.db, ch['shop'])
    ban = {}
    for r in x.db.execute(f"""SELECT p.quang_cao, p.utm_camp, SUM(o.loai='Bán') so, SUM(o.total) tien FROM orders o JOIN don_pos p ON p.order_id=o.id
          WHERE p.shop=? AND o.{CON_HIEU_LUC} AND NOT {nhap()} AND o.created>=? AND o.created<=? AND (p.quang_cao<>'' OR p.utm_camp<>'') GROUP BY 1,2""", (ch['shop'], nho['qc_tu'], nho['qc_luc'])):
        c = theo_ma.get(r['utm_camp']) or theo_qc.get(r['quang_cao'])
        if c:
            g = ban.setdefault(c['id'], [0, 0])
            g[0] += r['so']
            g[1] += r['tien']
    kq = [dict(ten=c['ten'], tk=c['tk'], tien_te=c['tien_te'] or 'VND', chi=round(c['chi'], 2), so_don=ban.get(c['id'], (0, 0))[0], tien=ban.get(c['id'], (0, 0))[1]) for c in ds if c['chi'] or c['id'] in ban]
    dung = one(x.db.execute('SELECT COUNT(*) so FROM pos_tk_qc WHERE shop=? AND tt NOT IN(0,1,201)', (ch['shop'],)))['so']
    return {'tu': nho['qc_tu'], 'luc': nho['qc_luc'], 'tk_dung': dung, 'ds': sorted(kq, key=lambda c: (-c['chi'], -c['tien'], c['ten']))}
