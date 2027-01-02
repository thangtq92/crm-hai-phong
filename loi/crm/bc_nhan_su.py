"""Báo cáo Nhân sự. Khách tính theo người phụ trách, đơn theo người bán, việc theo người được giao, liên hệ theo người gọi (như api_bao_cao).

Công bằng: tỷ lệ chốt và doanh thu mỗi khách chỉ tính trên khách nhận trong kỳ, nên người nhận nhiều khách không tự nhiên đứng đầu.
Kín: người không có quyền xem_het chỉ nhận số của mình và trung bình đội. Trung bình chỉ gửi khi có từ KIN người góp số, để không
suy ngược ra số của một đồng nghiệp; tên và số của người khác không bao giờ rời máy chủ.
"""
import datetime as dt

from . import quyen, rules
from .diem import CHUA_DU
from .bc_chung import DON, MUA, Ky
from .cham_lai import DA_NOI
from .core import Loi, cong_ngay, hom_nay, route, rows
from .doanh_so import KHACH
from .luat import bo_mau

KIN = 3
SO_THANG = 6
SO_THANG_NGUOI = ('doanh_thu', 'so_don', 'lien_he', 'viec_xong', 'nhan', 'chot')
SO_TUAN = 12
NGAY_DOI = 14
SO = ('nhan', 'chot', 'dt_nhan', 'so_don', 'doanh_thu', 'lien_he', 'noi', 'ngay_lam', 'viec_xong', 'viec_han', 'dung_hen',
      'so_phieu', 'diem_tong', 'vi_pham', 'xin_lan', 'xin_tien', 'xin_duyet', 'xin_tu_choi', 'xin_cho')
# chỉ số chia: tên -> (tử, mẫu, nhân)
TY = {'ty_le': ('chot', 'nhan', 100), 'dt_khach': ('dt_nhan', 'nhan', 1), 'tb_don': ('doanh_thu', 'so_don', 1), 'lh_ngay': ('lien_he', 'ngay_lam', 1),
      'noi_pt': ('noi', 'lien_he', 100), 'dung': ('dung_hen', 'viec_han', 100), 'diem': ('diem_tong', 'so_phieu', 1)}
MOI_NGUOI = ('doanh_thu', 'so_don', 'nhan', 'viec_xong', 'lien_he', 'qua_han')  # trung bình chia theo đầu người
TEN_GOM = {-2: 'Người khác', -1: 'Quản lý', 0: 'Chưa rõ người bán'}  # dòng không phải một người ở biểu đồ 6 tháng
TIEN = ('dt_khach', 'tb_don', 'doanh_thu')

_KHACH = f"""SELECT c.owner_id, c.created, (SELECT SUM(o.total) FROM orders o WHERE o.customer_id=c.id AND {DON}) dt,
      EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {MUA}) chot
    FROM customers c WHERE {KHACH} AND c.created>=? AND c.created<?"""


def _chia(a, b, nhan=1, tien=False):
    return None if not b else round(a * nhan / b) if tien else round(a * nhan / b, 1)


# Tham số: từ ngày, tới ngày, hôm nay
DUNG_HEN = """SELECT COALESCE(owner_id,0) ai, COUNT(*) viec_han, SUM(status='xong' AND substr(done_at,1,10)<=due AND tre=0) dung_hen
        FROM tasks WHERE +status IN('xong','cho','huy') AND due>=? AND due<=? AND kind IN('goi','follow','cskh','khac') AND NOT (kind='cskh' AND milestone=0)
        AND (+status='xong' OR (+status='cho' AND due<?) OR (+status='huy' AND (tre=1 OR result='Gộp vào mốc sau')))"""


def _so(db, tu, den, ca_mau=True):
    """ca_mau=False: bỏ khách mẫu, cho số nộp Trung tâm. ({id nhân viên: số thô trong kỳ}, đơn chưa rõ người bán {so_don, doanh_thu}). Chỉ phần đơn của id 0 được giữ, để tổng đội bằng Dashboard."""
    k, kq = (tu, cong_ngay(den, 1)), {}
    chua = dict(so_don=0, doanh_thu=0)
    kh, don, viec = ('1', '1', '1') if ca_mau else (bo_mau(db, 'c.id'), bo_mau(db), bo_mau(db, 'customer_id'))

    def cong(sql, a):
        for r in db.execute(sql, a):
            if r['ai']:
                kq.setdefault(r['ai'], dict.fromkeys(SO, 0)).update({c: r[c] or 0 for c in r.keys() if c != 'ai'})
            elif 'doanh_thu' in r.keys():
                chua.update({c: r[c] or 0 for c in chua})
    cong(f'SELECT COALESCE(owner_id,0) ai, COUNT(*) nhan, SUM(chot) chot, SUM(dt) dt_nhan FROM ({_KHACH} AND {kh}) GROUP BY 1', k)
    cong(f"SELECT COALESCE(o.user_id,0) ai, SUM(o.loai='Bán') so_don, SUM(o.total) doanh_thu FROM orders o WHERE {DON} AND {don} AND o.created>=? AND o.created<? GROUP BY 1", k)
    cong(f"""SELECT COALESCE(user_id,0) ai, COUNT(*) lien_he, SUM{DA_NOI} noi, COUNT(DISTINCT substr(created,1,10)) ngay_lam
        FROM activities WHERE type='lien_he' AND {viec} AND created>=? AND created<? GROUP BY 1""", k)
    cong(f"SELECT COALESCE(owner_id,0) ai, COUNT(*) viec_xong FROM tasks WHERE +status='xong' AND {viec} AND done_at>=? AND done_at<? GROUP BY 1", k)
    # Đúng hẹn: cùng cách tính với Hiệu quả chăm lại (việc hẹn hôm nay chưa làm thì chưa tính)
    nay = hom_nay()
    cong(f'{DUNG_HEN} AND {viec} GROUP BY 1', (tu, min(den, nay), nay))
    cong("""SELECT user_id ai, COUNT(*) so_phieu, SUM(total) diem_tong, SUM(violation='Có') vi_pham
        FROM scores WHERE rank<>? AND call_date>=? AND call_date<=? GROUP BY 1""", (CHUA_DU, tu, den))
    cong("""SELECT user_id ai, COUNT(*) xin_lan, SUM(discount) xin_tien, SUM(status IN('duyet','da_dung')) xin_duyet, SUM(status='tu_choi') xin_tu_choi,
        SUM(status='cho') xin_cho FROM xin_giam WHERE status<>'huy' AND created>=? AND created<? GROUP BY 1""", k)
    return kq, chua


def _ty_le(d):
    return {t: _chia(d[a], d[b], n, t in TIEN) for t, (a, b, n) in TY.items()}


def _trung_binh(ds, kin):
    """Trung bình đội. kin: chỉ số có dưới KIN người góp số thì để trống."""
    du = KIN if kin else 1
    kq = {}
    for t, (a, b, n) in TY.items():
        co = [d for d in ds if d[b]]
        kq[t] = _chia(sum(d[a] for d in co), sum(d[b] for d in co), n, t in TIEN) if len(co) >= du else None
    for t in MOI_NGUOI:
        co = [d for d in ds if d.get(t)]
        kq[t] = _chia(sum(d[t] for d in co), len(ds), 1, t in TIEN) if len(co) >= du else None
    return kq


def _co_lam(d):
    return bool(d['nhan'] or d['so_don'] or d['lien_he'] or d['viec_xong'])


def _cac_thang(den):
    y, m = int(den[:4]), int(den[5:7])
    ds = [divmod(y * 12 + m - 1 - i, 12) for i in range(SO_THANG - 1, -1, -1)]
    return [f'{a}-{b + 1:02d}' for a, b in ds]


def _theo_thang(db, den):
    """{tháng: {id: {doanh_thu, so_don, lien_he, viec_xong, nhan, chot}}} của SO_THANG tháng, tháng cuối tính tới ngày den. id 0 = chưa rõ người bán, chưa giao cho ai."""
    thang = _cac_thang(den)
    k, kq = (thang[0] + '-01', cong_ngay(den, 1)), {t: {} for t in thang}
    for sql in (f"SELECT COALESCE(o.user_id,0) ai, substr(o.created,1,7) t, SUM(o.loai='Bán') so_don, SUM(o.total) doanh_thu FROM orders o WHERE {DON} AND o.created>=? AND o.created<? GROUP BY 1,2",
                "SELECT COALESCE(user_id,0) ai, substr(created,1,7) t, COUNT(*) lien_he FROM activities WHERE type='lien_he' AND created>=? AND created<? GROUP BY 1,2",
                "SELECT COALESCE(owner_id,0) ai, substr(done_at,1,7) t, COUNT(*) viec_xong FROM tasks WHERE +status='xong' AND done_at>=? AND done_at<? GROUP BY 1,2",
                f'SELECT COALESCE(owner_id,0) ai, substr(created,1,7) t, COUNT(*) nhan, SUM(chot) chot FROM ({_KHACH}) GROUP BY 1,2'):
        for r in db.execute(sql, k):
            kq[r['t']].setdefault(r['ai'], dict.fromkeys(SO_THANG_NGUOI, 0)).update({c: r[c] or 0 for c in r.keys() if c not in ('ai', 't')})
    return kq


@route('GET', '/api/bao_cao/nhan_su', quyen='bc_nhan_su', nho_ca=True)
def nhan_su(x):
    k = Ky(x)
    db, het = x.db, x.co('xem_het')
    (nay, chua), (truoc, chua_truoc) = _so(db, k.tu, k.den), _so(db, *k.truoc)
    ten = {r['id']: r for r in db.execute('SELECT u.id,u.name,u.role,u.active,v.ten vai FROM users u LEFT JOIN vai_tro v ON v.id=u.role')}
    qua_han = {r[0]: r[1] for r in db.execute(f"SELECT owner_id, COUNT(*) FROM tasks WHERE status='cho' AND due<? AND owner_id IS NOT NULL AND NOT ({rules.MOC_GOP}) GROUP BY 1", (hom_nay(),) * 3)}
    giu = {r['id']: r for r in db.execute("""SELECT owner_id id, COUNT(*) giu, SUM(dnc=0 AND status NOT IN('Sai số','Không nhu cầu')) dang_cham
        FROM customers WHERE owner_id IS NOT NULL AND trong_kho=0 GROUP BY 1""")}
    for i, d in nay.items():
        d['qua_han'] = qua_han.get(i, 0)
    doi = {i for i, u in ten.items() if quyen.la_sale(db, u['role'])}  # trung bình chỉ tính người bán hàng, quản lý làm thay vài việc thì không kéo số xuống
    lam, lam_truoc = ([d for i, d in ds.items() if i in doi and _co_lam(d)] for ds in (nay, truoc))

    def nguoi(i):
        d = nay.get(i) or {**dict.fromkeys(SO, 0), 'qua_han': qua_han.get(i, 0)}
        g = giu.get(i)
        return dict(id=i, name=ten[i]['name'] if i in ten else 'Không rõ', giu=g['giu'] if g else 0, dang_cham=g['dang_cham'] if g else 0, **d, **_ty_le(d))
    ra = dict(tu=k.tu, den=k.den, truoc_tu=k.truoc[0], truoc_den=k.truoc[1], so_ngay=k.so_ngay)
    if k.ai:
        return {**ra, **_mot_nguoi(db, k, nguoi(k.ai), truoc.get(k.ai), ten[k.ai], _trung_binh(lam, not het), doi, not het)}

    if not het:  # _nguoi() đã khóa về chính mình; chặn thêm một lớp phòng khi phần chung đổi
        raise Loi('Bạn chỉ xem được số của mình', 403)
    ban = {i for i in doi if ten[i]['active']}
    ds = [dict(nguoi(i), ban=i in ban) for i in {*ban, *qua_han, *(i for i, d in nay.items() if _co_lam(d) or d['doanh_thu'] or d['so_phieu'] or d['xin_lan'])}]
    # Cấp quản lý không đứng cùng sale: gom một dòng riêng, để các dòng cộng lại vẫn bằng tổng cả đội
    ql = quyen.ds_quan_ly(db)
    gom, ds = [d for d in ds if d['id'] in ql], [d for d in ds if d['id'] not in ql]
    quan_ly = None
    if gom:
        g = {c: sum(d[c] or 0 for d in gom) for c in (*SO, 'qua_han', 'giu', 'dang_cham')}
        quan_ly = dict(id=-1, name='Quản lý', nguoi=len(gom), **g, **_ty_le(g))
    ds.sort(key=lambda d: (-d['doanh_thu'], -d['chot'], -d['nhan'], d['name']))
    dau = cong_ngay(k.den, 1 - NGAY_DOI)
    nhip = {}
    for r in db.execute("""SELECT user_id ai, substr(created,1,10) ngay, COUNT(*) n FROM activities
            WHERE type='lien_he' AND created>=? AND created<? AND user_id IS NOT NULL GROUP BY 1,2""", (dau, cong_ngay(k.den, 1))):
        nhip.setdefault(r['ai'], {})[r['ngay']] = r['n']
    ngay = [cong_ngay(dau, i) for i in range(NGAY_DOI)]

    def tong(ds, chua):
        d = {c: sum(d[c] for d in ds.values()) + chua[c] for c in chua}
        return {**d, 'tb_don': _chia(d['doanh_thu'], d['so_don'], 1, True) or 0}
    co = [d['id'] for d in ds if d['id'] in nhip or d['ban']]
    thang = _theo_thang(db, k.den)
    dau_bang = [d['id'] for d in ds if d['id'] in ten and any(m.get(d['id'], {}).get('doanh_thu') for m in thang.values())][:5]
    for m in thang.values():  # -2: mọi người còn lại, để các cột cộng lại bằng doanh thu của tháng
        if khac := sum(d['doanh_thu'] for i, d in m.items() if i > 0 and i not in ql and i not in dau_bang):
            m[-2] = dict(doanh_thu=khac)
        if co_ql := sum(m.get(i, {}).get('doanh_thu', 0) for i in ql):
            m[-1] = dict(doanh_thu=co_ql)
    dau_bang += [i for i in (-2, -1, 0) if any(m.get(i, {}).get('doanh_thu') for m in thang.values())]
    return {**ra, 'ds': ds, 'quan_ly': quan_ly, 'so_nguoi': len(lam), 'doi': _trung_binh(lam, False), 'doi_truoc': _trung_binh(lam_truoc, False),
            'tong': tong(nay, chua), 'tong_truoc': tong(truoc, chua_truoc), 'chua_ro': {**chua, 'tb_don': _chia(chua['doanh_thu'], chua['so_don'], 1, True)},
            'nhip': dict(ngay=ngay, ds=[dict(id=i, name=ten[i]['name'] if i in ten else 'Không rõ', so=[nhip.get(i, {}).get(n, 0) for n in ngay]) for i in co]),
            'thang': dict(ds=list(thang), nguoi=[dict(id=i, name=ten[i]['name'] if i > 0 else TEN_GOM[i], so=[m.get(i, {}).get('doanh_thu', 0) for m in thang.values()])
                                                 for i in dau_bang])}


def _mot_nguoi(db, k, nay, truoc, u, tb, doi, kin):
    truoc = {**dict.fromkeys(SO, 0), **(truoc or {})}
    thang = []
    for t, m in _theo_thang(db, k.den).items():
        d, ds = m.get(nay['id']) or dict.fromkeys(SO_THANG_NGUOI, 0), [e for i, e in m.items() if i in doi and _co_lam(e)]
        dong = dict(thang=t, doanh_thu=d['doanh_thu'], lien_he=d['lien_he'], nhan=d['nhan'], ty_le=_chia(d['chot'], d['nhan'], 100))
        for c in ('doanh_thu', 'lien_he'):
            du = sum(e[c] > 0 for e in ds) >= (KIN if kin else 1)
            dong['tb_' + c] = _chia(sum(e[c] for e in ds), len(ds), 1, c == 'doanh_thu') if du else None
        co = [e for e in ds if e['nhan']]
        dong['tb_ty_le'] = _chia(sum(e['chot'] for e in co), sum(e['nhan'] for e in co), 100) if len(co) >= (KIN if kin else 1) else None
        thang.append(dong)
    cuoi = dt.date.fromisoformat(k.den)
    dau = (cuoi - dt.timedelta(days=cuoi.weekday() + 7 * (SO_TUAN - 1))).isoformat()
    lich = {r[0]: r[1] for r in db.execute("""SELECT substr(created,1,10), COUNT(*) FROM activities
        WHERE type='lien_he' AND created>=? AND created<? AND user_id=? GROUP BY 1""", (dau, cong_ngay(k.den, 1), nay['id']))}
    # Khách đã chuyển cho người khác thì người không xem hết không được thấy tên
    xin = rows(db.execute("""SELECT x.id, x.discount, x.ly_do, x.status, x.created, CASE WHEN ?=0 OR c.owner_id=x.user_id THEN c.id END customer_id,
            CASE WHEN ?=0 OR c.owner_id=x.user_id THEN c.name ELSE 'Khách đã chuyển người' END name
        FROM xin_giam x JOIN customers c ON c.id=x.customer_id WHERE x.user_id=? AND x.status<>'huy' AND x.created>=? AND x.created<?
        ORDER BY x.created DESC LIMIT 200""", (kin, kin, nay['id'], k.tu, cong_ngay(k.den, 1))))
    return dict(nguoi=dict(id=nay['id'], name=u['name'], vai=u['vai'] or '', active=u['active']), nay=nay, truoc={**truoc, **_ty_le(truoc)},
                tb=tb, kin=kin and all(v is None for v in tb.values()), thang=thang, lich=dict(tu=dau, so_tuan=SO_TUAN, ngay=lich), xin=xin)
