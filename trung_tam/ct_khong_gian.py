"""Số cho cách xem Không gian 5D của thẻ Cấu trúc mã: tệp, bảng, mối nối của một dự án, kèm lượt gọi và tình trạng thật. Hình dựng ở trình duyệt."""
import collections

from . import ct_phan_tich as P, suc_khoe
from .cau_truc import LOP, _co
from .cau_truc_da import NGAY, _ten_do, _tim, cac_du_an, do, gon
from .nen import chuoi, route

TOI_DA_DAY = 1600
MUC = {'im': 0, 'tot': 1, 'cham': 2, 'loi': 3}
KIEU = {'doc': 1, 'ghi': 2}


def dung(d, s, ma, man):
    """Gộp các chức năng của một dự án thành nút và dây. Dây có lượt gọi đứng trước."""
    lop = {k: i for i, (k, _) in enumerate(LOP)}
    ma_do = 'trung-tam' if ma == 'tt' else ma
    goi, muc, dong, cua = collections.Counter(), {}, collections.Counter(), {}
    noi = {(a, b): KIEU.get(k, 0) for a, b, k, _ in sorted(d['day'], key=lambda r: KIEU.get(r[2], 0))}
    for m in man:
        ds = set(m['js'])
        for p in m['duong']:
            nguoi_goi = [t for t, c in m['js'].items() if p in c]
            for k in P.khoa_duong(d, m, p):
                v, r = d['chay'][k], s['duong'].get((ma_do, _ten_do(k)))
                n = r['lan'] if r else 0
                tep = v['tep']
                ds |= {tep, *v['qua'], *v['bang']}
                xau = 0 if not n else 3 if r['hong'] else 2 if n >= 20 and (r['p95'] or 0) > suc_khoe.CHAM else 1
                muc[tep] = max(muc.get(tep, 0), xau)
                for t in (*v['qua'], *v['bang'], *nguoi_goi):
                    goi[t] += n
                    muc[t] = max(muc.get(t, 0), min(xau, 1))
                goi[tep] += n
                for a, b in [(t, tep) for t in nguoi_goi] + [(a, b) for a in (tep, *v['qua']) for b in (*v['qua'], *v['bang']) if a != b and (a, b) in noi]:
                    dong[a, b] += n
        cua[m['id'], m['vung']] = ds
    ten_mang = [*d['mang']['ten']]
    ten_mang += [n for n in dict.fromkeys(m['nhom'] for m in man) if n not in ten_mang]
    nut = sorted({t for ds in cua.values() for t in ds if t in d['tep'] or t in d['bang']})
    so = {t: i for i, t in enumerate(nut)}
    def mot(t):
        x = d['tep'].get(t)
        return [t, lop[x['lop']] if x else 3, d['mang']['cua'].get(t, 0), x['dong'] if x else 0, muc.get(t, 0), goi[t]]
    day = sorted(([so[a], so[b], k, dong[a, b]] for (a, b), k in noi.items() if a in so and b in so), key=lambda r: (-r[3], -r[2]))
    cn = []
    for m in man:
        g = gon(d, s, ma, m)
        cn.append([m['id'], m['ten'], ten_mang.index(m['nhom']), MUC[g['tt']], g['goi'], g['api'], sorted(so[t] for t in cua[m['id'], m['vung']] if t in so)])
    return dict(mang=ten_mang, nut=[mot(t) for t in nut], day=day[:TOI_DA_DAY], tong_day=len(day), cn=cn)


@route('GET', '/tt/api/cau-truc/khong-gian', vai=('chu',))
def xem(x):
    """?ma -> {ds: [[mã, tên]], ma, ten, ngay, mang: [tên], nut: [[tên, lớp 0-3, mảng, dòng, mức 0-3, lượt gọi]], day: [[từ, tới, 0 gọi|1 đọc|2 ghi, lượt]], tong_day, cn: [[mã, tên, mảng, mức, lượt, số API, [nút]]]}"""
    d, _ = _co()
    ds = cac_du_an()
    (ma, ten, _), man = _tim(d, chuoi(x.q.get('ma'), 40) or ds[0][0])
    return dict(ds=[r[:2] for r in ds], ma=ma, ten=ten, ngay=NGAY, **dung(d, do(), ma, man))
