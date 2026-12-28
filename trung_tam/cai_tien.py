"""Khối Cải tiến mỗi ngày ở màn Sức khỏe hệ thống: so số đo hôm qua với bảy ngày trước đó, chọn ra vài chỗ đáng sửa nhất. Chỉ đọc số đo tốc độ, không đọc dữ liệu của dự án."""
from . import suc_khoe
from .nen import hom_nay, lui_ngay, route

IT, CHAM, LEN, XUONG, NHIEU = 10, 150, 1.5, .7, 5  # dưới 10 lượt thì chưa kết luận; ms coi là đáng để ý; chậm lên, nhanh hơn từ mức này; số việc nêu nhiều nhất


def _so(t):
    n, lan = sum(r['tong'] for r in t['duong']), sum(r['lan'] for r in t['duong'])
    return {'lan': t['lan'], 'hong': t['hong'], 'tb': round(n / lan) if lan else None}


def xet(qua, truoc):
    """(việc nên làm, chỗ đã nhanh hơn) từ hai kết quả suc_khoe._toc. Thứ tự: đang hỏng, chậm lên, tốn thời gian nhất."""
    cu, viec, tot = {(r['ma'], r['duong']): r for r in truoc['duong']}, [], []
    ds = [r for r in qua['duong'] if 'Tệp giao diện' not in r['duong']]
    for r in ds:
        c = cu.get((r['ma'], r['duong']))
        c = c if c and c['lan'] >= IT else None
        d = {'ma': r['ma'], 'duong': r['duong'], 'lan': r['lan'], 'tb': r['tb'], 'truoc': c and c['tb'], 'hong': r['hong'], 'tong': r['tong']}
        if r['hong']:
            viec.append({**d, 'loai': 'hong'})
        elif c and r['lan'] >= IT and r['tb'] >= CHAM and r['tb'] >= c['tb'] * LEN:
            viec.append({**d, 'loai': 'cham_len'})
        elif r['lan'] >= IT and r['tb'] >= CHAM:
            viec.append({**d, 'loai': 'ton'})
        if c and r['lan'] >= IT and c['tb'] >= CHAM and r['tb'] <= c['tb'] * XUONG:
            tot.append(d)
    hang = {'hong': 0, 'cham_len': 1, 'ton': 2}
    viec.sort(key=lambda v: (hang[v['loai']], -v['hong'], -v['tong']))
    tot.sort(key=lambda v: (v['tb'] - v['truoc']) * v['lan'])
    return viec[:NHIEU], tot[:3]


def _doc():
    """(ngày hôm qua, số ngày trước đó có số đo, số đo hôm qua, số đo bảy ngày trước đó)"""
    c = suc_khoe.mo()
    try:
        suc_khoe.ghi(c)
        dau, hom = lui_ngay(8)[:10], lui_ngay(1)[:10]
        so_ngay = c.execute('SELECT COUNT(DISTINCT substr(gio,1,10)) FROM duong WHERE gio>=? AND gio<?', (dau, hom)).fetchone()[0]
        return hom, so_ngay, suc_khoe._toc(c, hom, hom_nay()), suc_khoe._toc(c, dau, hom)
    finally:
        c.close()


def _ten(db):
    return {'trung-tam': 'Trung tâm', **dict(db.execute('SELECT ma,ten FROM du_an').fetchall())}


@route('GET', '/tt/api/suc-khoe/cai-tien', vai=('chu',))
def xem(x):
    hom, so_ngay, qua, truoc = _doc()
    ten, (viec, tot) = _ten(x.db), xet(qua, truoc)
    return {'ngay': hom, 'so_ngay': so_ngay, 'qua': _so(qua), 'truoc': _so(truoc), **{k: [{**v, 'ten': ten.get(v['ma'], v['ma'])} for v in ds] for k, ds in (('viec', viec), ('tot', tot))}}
