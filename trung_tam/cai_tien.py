"""Khối Cải tiến mỗi ngày ở màn Sức khỏe hệ thống: so số đo hôm qua với bảy ngày trước đó, chọn ra vài chỗ đáng sửa nhất, và RAM theo giờ chạy để thấy sớm chỗ giữ lại không nhả. Chỉ đọc số đo, không đọc dữ liệu của dự án."""
import json

from . import suc_khoe
from .nen import bay_gio, hom_nay, lui_ngay, route

IT, CHAM, LEN, XUONG, NHIEU = 10, 150, 1.5, .7, 5  # dưới 10 lượt thì chưa kết luận; ms coi là đáng để ý; chậm lên, nhanh hơn từ mức này; số việc nêu nhiều nhất
_nho = None  # (khóa, kết quả) của _hai_ky
LUC_MO, DU_GIO, TANG = bay_gio(), 4, 3  # lúc Trung tâm mở; chạy đủ ngần này giờ mới kết luận; MB mỗi giờ coi là tăng dần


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


def _hai_ky(c, dau, hom):
    """(số ngày có số đo, số đo hôm qua, số đo bảy ngày trước đó). Ngày đã qua thì số đứng yên, nên nhớ tới khi có dòng đổi. Không sửa kết quả nhận về."""
    global _nho
    dem = tuple(c.execute('SELECT COUNT(DISTINCT CASE WHEN gio<? THEN substr(gio,1,10) END),COUNT(*),SUM(lan),SUM(tong),SUM(hong) FROM duong WHERE gio>=? AND gio<?', (hom, dau, hom_nay())).fetchone())
    khoa = dau, hom_nay(), dem
    if not _nho or _nho[0] != khoa:
        _nho = khoa, (dem[0], suc_khoe._toc(c, hom, hom_nay()), suc_khoe._toc(c, dau, hom))
    return _nho[1]


def _doc():
    """(ngày hôm qua, số ngày trước đó có số đo, số đo hôm qua, số đo bảy ngày trước đó, RAM theo giờ)"""
    c = suc_khoe.mo()
    try:
        suc_khoe.ghi(c)
        dau, hom = lui_ngay(8)[:10], lui_ngay(1)[:10]
        return hom, *_hai_ky(c, dau, hom), ram_gio(c)
    finally:
        c.close()


def ram_gio(c, mo=LUC_MO):
    """RAM thấp nhất của từng giờ trong 24 giờ qua: {gio, crm, may (MB), mo, tang: MB mỗi giờ từ lúc mở, None nếu chưa đủ giờ để kết luận}.
    Lấy mức thấp nhất vì lúc đông người RAM vọt lên rồi xuống là bình thường; chỉ mức đáy dâng dần mới là giữ lại không nhả."""
    o = {}
    for luc, ram, them in c.execute('SELECT luc,ram,them FROM may WHERE luc>=? ORDER BY luc', (lui_ngay(1)[:16],)):
        t = json.loads(them)
        rieng = [v for v in (t.get('rieng') or {}).values() if v]
        crm, may = sum(rieng) or None, round(ram * t['ram_tong'] / 100) if ram and t.get('ram_tong') else None
        cu = o.get(luc[:13])
        o[luc[:13]] = (crm, may) if not cu else tuple(min((v for v in p if v), default=None) for p in zip(cu, (crm, may)))
    gio = sorted(o)
    # Bỏ giờ đầu sau khi mở: lúc đó RAM lên vì đang nạp, không phải vì giữ lại
    chay = [(i, o[g][0]) for i, g in enumerate(gio) if g > mo[:13] and o[g][0]]
    tang = None
    if len(chay) > DU_GIO:
        n, tx, ty = len(chay), sum(i for i, _ in chay), sum(v for _, v in chay)
        tang = round((n * sum(i * v for i, v in chay) - tx * ty) / (n * sum(i * i for i, _ in chay) - tx * tx), 1)
    return {'gio': gio, 'crm': [o[g][0] for g in gio], 'may': [o[g][1] for g in gio], 'mo': mo, 'tang': tang, 'dan': tang is not None and tang >= TANG}


def _ten(db):
    return {'trung-tam': 'Trung tâm', **dict(db.execute('SELECT ma,ten FROM du_an').fetchall())}


@route('GET', '/tt/api/suc-khoe/cai-tien', vai=('chu',))
def xem(x):
    hom, so_ngay, qua, truoc, ram = _doc()
    ten, (viec, tot) = _ten(x.db), xet(qua, truoc)
    return {'ngay': hom, 'so_ngay': so_ngay, 'ram': ram, 'qua': _so(qua), 'truoc': _so(truoc), **{k: [{**v, 'ten': ten.get(v['ma'], v['ma'])} for v in ds] for k, ds in (('viec', viec), ('tot', tot))}}
