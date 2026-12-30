"""Số cho cách xem Lõi và dự án của thẻ Cấu trúc mã: phần nào là lõi dùng chung, mỗi dự án dùng bao nhiêu chức năng của lõi, viết riêng bao nhiêu, nối với lõi mấy chỗ."""
import collections

from .cau_truc import _co
from .cau_truc_da import cac_du_an, cua
from .nen import route


def _khu(d):
    """{vùng: {tep, dong, man, api, trong, bang}} và số mối nối giữa hai vùng khác nhau."""
    o, noi = collections.defaultdict(lambda: dict(tep=0, dong=0, man=0, api=0, trong=0, bang=0)), collections.Counter()
    vung = {t: x['vung'] for t, x in d['tep'].items()} | {b: d['tep'][t]['vung'] for b, t in d['bang'].items() if t in d['tep']}
    for x in d['tep'].values():
        r = o[x['vung']]
        r['tep'] += 1
        r['dong'] += x['dong']
        r[x['lop']] += 1
    for b, t in d['bang'].items():
        if t in d['tep']:
            o[vung[b]]['bang'] += 1
    for a, b, *_ in d['day']:
        a, b = vung.get(a), vung.get(b)
        if a and b and a != b:
            noi[a, b] += 1
    return o, noi


def dung(d, ds):
    """ds: [[mã, tên, khai]] như cac_du_an(). Trung tâm là phần dùng chung, không tính là dự án."""
    o, noi = _khu(d)
    da = []
    for ma, ten, khai in ds:
        if ma == 'tt':
            continue
        cn = cua(d, ma, khai)
        rieng = [m['ten'] for m in cn if m['vung'] == ma]
        da.append(dict(ma=ma, ten=ten, loai='Dịch vụ' if khai.get('loai') == 'dich_vu' else 'Bán hàng', chung=len(cn) - len(rieng), rieng=rieng, **o.get(ma, dict(tep=0, dong=0, man=0, api=0, trong=0, bang=0)),
                       noi=noi[ma, 'loi'], nguoc=noi['loi', ma], cheo=sum(n for (a, b), n in noi.items() if a == ma and b not in ('loi', 'tt'))))
    return dict(loi=o['loi'], tt=o['tt'], tt_noi=noi['tt', 'loi'], du_an=da)


@route('GET', '/tt/api/cau-truc/loi', vai=('chu',))
def xem(x):
    """-> {loi, tt: {tep, dong, man, api, trong, bang}, tt_noi, du_an: [{ma, ten, loai, chung: số chức năng của lõi, rieng: [tên chức năng riêng], tep, dong, ..., noi, nguoc, cheo}]}"""
    return dung(_co()[0], cac_du_an())
