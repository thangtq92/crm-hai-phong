"""Báo cáo Hiệu quả: phễu, tốc độ, số lần chạm, tỷ lệ chốt, giờ gọi, đúng hẹn, mốc chăm sau bán.

Phễu và tỷ lệ chốt tính trên khách tạo trong kỳ (như bao_cao()). Đến đơn đầu và số lần chạm tính trên đơn đầu tiên tạo trong kỳ.
Cuộc gọi theo người gọi, việc theo người được giao. Mốc sau bán lấy từ api_cham_lai.py để khớp màn Hiệu quả chăm lại.
"""
import datetime as dt

from . import quy_trinh
from .api_cham_lai import _bang, _doc
from .bc_chung import DON, Ky
from .bc_khach_hang import CHIA, IT_MAU, PHEU, chia, khach_moi
from .core import MOC_CSKH, hom_nay, route
from .doanh_so import DON_DAU

GIO = ((1, 'Trong 1 giờ'), (4, '1–4 giờ'), (24, '4–24 giờ'), (72, '1–3 ngày'), (1e9, 'Sau 3 ngày'))  # giờ, cận trên
NGAY = ((1, 'Trong ngày đầu'), (4, '1–3 ngày'), (8, '4–7 ngày'), (16, '8–15 ngày'), (31, '16–30 ngày'), (1e9, 'Sau 30 ngày'))
CHAM = ((2, '1 lần'), (3, '2 lần'), (4, '3 lần'), (6, '4–5 lần'), (10, '6–9 lần'), (1e9, 'Từ 10 lần'))
LOAI = (('goi', 'Gọi khách'), ('follow', 'Theo sau tư vấn'), ('cskh', 'Chăm sau bán'), ('khac', 'Việc khác'))


def _gio(a, b):
    return max(0, (dt.datetime.fromisoformat(b) - dt.datetime.fromisoformat(a)).total_seconds() / 3600)


def _giua(ds):
    """Số đứng giữa khi xếp từ nhỏ tới lớn: không bị vài ca quá lâu kéo lệch. Cùng cách với gio_phan_hoi của bao_cao()."""
    ds = sorted(ds)
    return round(ds[len(ds) // 2], 1) if ds else None


def _dem(ds, moc):
    kq = [dict(ten=t, so=0) for _, t in moc]
    for v in ds:
        kq[next(i for i, (m, _) in enumerate(moc) if v < m)]['so'] += 1
    return kq


def _don_dau(db, k, truoc):
    """[(số giờ từ lúc có khách tới đơn đầu, số lần liên hệ tính cả lần chốt)]."""
    tg, a = k.trong('o.created', truoc)
    s, b = k.cua('c.owner_id')
    return [(_gio(r['co'], r['chot']), max(1, r['lan'])) for r in db.execute(f"""SELECT c.created co, o.created chot, (SELECT COUNT(*) FROM activities
          WHERE customer_id=c.id AND type='lien_he' AND (created<=o.created OR content LIKE '%Chốt đơn #'||o.id)) lan
        FROM orders o JOIN customers c ON c.id=o.customer_id WHERE {DON} AND {tg}{s}
        AND o.id={DON_DAU}""", [*a, *b])]


def _cuoc_goi(db, k, truoc):
    """[(thứ 0=CN, giờ, kết quả, số cuộc)]."""
    tg, a = k.trong('created', truoc)
    s, b = k.cua('user_id')
    return [tuple(r) for r in db.execute(f"""SELECT CAST(strftime('%w',created) AS INTEGER), CAST(substr(created,12,2) AS INTEGER), substr(result,11), COUNT(*)
        FROM activities WHERE type='lien_he' AND {tg} AND result LIKE 'Gọi điện:%'{s} GROUP BY 1,2,3""", [*a, *b])]


def _hen(db, k, truoc):
    """Việc tới hạn trong kỳ theo loại: đúng hẹn, làm trễ, chưa làm hoặc bỏ. Cùng luật với màn Hiệu quả chăm lại: việc hẹn hôm nay
    chưa làm thì chưa tính, quá hạn rồi mới dời, hủy hoặc gộp là không đúng hẹn."""
    tu, den = k.truoc if truoc else (k.tu, k.den)
    nay = hom_nay()
    s, b = k.cua('owner_id')
    kq = {n: dict(ten=t, viec=0, dung=0, tre=0) for n, t in LOAI}
    for r in db.execute(f"""SELECT kind, COUNT(*) viec, SUM(status='xong' AND tre=0 AND substr(done_at,1,10)<=due) dung, SUM(status='xong') xong FROM tasks
        WHERE due BETWEEN ? AND ? AND kind IN('goi','follow','cskh','khac') AND NOT (kind='cskh' AND COALESCE(milestone,-1)=0)
        AND (+status='xong' OR (+status='cho' AND due<?) OR (+status='huy' AND (tre=1 OR result='Gộp vào mốc sau'))){s} GROUP BY 1""", [tu, min(den, nay), nay, *b]):
        kq[r['kind']].update(viec=r['viec'], dung=r['dung'], tre=r['xong'] - r['dung'])
    return list(kq.values())


@route('GET', '/api/bao_cao/hieu_qua', quyen='bc_hieu_qua')
def hieu_qua(x):
    k = Ky(x)

    def tinh(truoc):
        ds, don, goi, hen = khach_moi(x.db, k, truoc), _don_dau(x.db, k, truoc), _cuoc_goi(x.db, k, truoc), _hen(x.db, k, truoc)
        cho = [_gio(c['created'], c['goi_dau']) for c in ds if c['goi_dau']]
        cuoc = sum(g[3] for g in goi)
        return ds, don, goi, hen, cho, dict(
            moi=len(ds), chot=sum(c['so_don'] > 0 for c in ds), gio_goi=_giua(cho), da_goi=len(cho), gio_don=_giua([d[0] for d in don]), don_dau=len(don),
            lan_cham=_giua([d[1] for d in don]), cuoc=cuoc, nghe=cuoc - sum(g[3] for g in goi if g[2] == 'Không nghe máy'),
            viec=sum(h['viec'] for h in hen), dung=sum(h['dung'] for h in hen), pheu=[sum(bool(f(c)) for c in ds) for _, f in PHEU])
    ds, don, goi, hen, cho, nay = tinh(False)
    kq_goi, luoi = {}, {}
    for thu, gio, kq, n in goi:
        kq_goi[kq] = kq_goi.get(kq, 0) + n
        o = luoi.setdefault((thu, gio // 2 * 2), [0, 0])
        o[0] += n
        o[1] += n if kq != 'Không nghe máy' else 0
    cs = [a for a in _doc(x.db, k.tu, k.den, 'C') if k.ai in (None, a['nv'])]
    return {'tu': k.tu, 'den': k.den, 'truoc': k.truoc, 'it_mau': IT_MAU, 'nay': nay, 'cu': tinh(True)[5], 'pheu': [t for t, _ in PHEU],
            'chot': {n: chia(ds, n) for n in ('nguon', 'nhom_khach') if n in CHIA},
            'goi_dau': [*_dem(cho, GIO), dict(ten='Chưa gọi', so=len(ds) - len(cho))],
            'don_dau': _dem([d[0] / 24 for d in don], NGAY), 'cham': _dem([d[1] for d in don], CHAM),
            'gio': [[*o, *v] for o, v in sorted(luoi.items())],  # [thứ, giờ đầu của khung 2 giờ, số cuộc, nghe máy]
            'ket_qua': [dict(ten=t, so=n) for t, n in sorted(kq_goi.items(), key=lambda o: -o[1])], 'hen': hen,
            'moc': _bang(cs, lambda a: a['moc'], lambda n: 'Ngoài các mốc' if n is None else f'Ngày {n}: {quy_trinh.ten_moc("cskh", n)}'.rstrip(': '), [*(n for n in sorted(MOC_CSKH) if n), None])}
