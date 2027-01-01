"""Cách chấm điểm nhân sự: trọng số, tiêu chí tự thêm, mốc, mức xếp loại, thang bậc, bảng chung, ai không chấm. Chủ hệ thống sửa ở màn Điểm và thứ hạng > Cách chấm.
Số có sẵn là đề xuất ban đầu. Tháng đã chốt giữ trọng số của lúc chốt (ns_diem.py)."""
from . import ns_diem_tc
from . import ns_nen as N
from .nen import Loi, chuoi, nhat_ky

THEM_TOI_DA = 4  # số tiêu chí quản lý tự chấm
MAC_DINH = {'ts': {k: v[2] for k, v in ns_diem_tc.TC.items()}, 'them': [], 'moc': ns_diem_tc.MOC, 'muc': [90, 80, 65, 50], 'bang': 'dau', 'bo': [], 'bac': [
    {'ten': 'Tập sự', 'diem': 0, 'thang': 0, 'mo_ta': 'Đang học việc, làm theo hướng dẫn.'},
    {'ten': 'Vững việc', 'diem': 60, 'thang': 2, 'mo_ta': 'Tự làm trọn phần việc của mình, đúng hạn.'},
    {'ten': 'Chủ động', 'diem': 70, 'thang': 3, 'mo_ta': 'Tự thấy việc cần làm, phối hợp tốt, có góp ý cải tiến.'},
    {'ten': 'Nòng cốt', 'diem': 80, 'thang': 3, 'mo_ta': 'Gánh được việc khó, gỡ vướng cho đồng đội.'},
    {'ten': 'Dẫn dắt', 'diem': 88, 'thang': 6, 'mo_ta': 'Kèm được người khác, cải tiến cách làm của cả nhóm.'}]}


def cai():
    c = N.cai_dat()['danh_gia']
    return MAC_DINH | c | {k: MAC_DINH[k] | (c.get(k) or {}) for k in ('ts', 'moc')}


def tieu_chi(c):
    """[{ma, ten, icon, ts, mo_ta, tay}] các tiêu chí đang dùng, đúng thứ tự trên màn."""
    return [{'ma': k, 'ten': v[0], 'icon': v[1], 'ts': c['ts'][k], 'mo_ta': v[3], 'tay': False} for k, v in ns_diem_tc.TC.items() if c['ts'][k]] + [
        {'ma': t['ma'], 'ten': t['ten'], 'icon': 'diem', 'ts': t['ts'], 'mo_ta': t['mo_ta'] or 'Quản lý tự chấm mỗi tháng.', 'tay': True} for t in c['them'] if t['ts']]


def so(v, ten, a, b):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not a <= v <= b or v != int(v):
        raise Loi(f'{ten} phải là số nguyên từ {a} tới {b}')
    return int(v)


def _dict(v, khoa, ten):
    if not isinstance(v, dict) or set(v) != set(khoa):
        raise Loi(ten + ' chưa đúng')
    return v


def dat_cai(u, b):
    """Kiểm rồi lưu cả bộ cài đặt. Tháng đã chốt không đổi theo."""
    cu = cai()
    ts = {k: so(v, 'Trọng số', 0, 100) for k, v in _dict(b.get('ts'), ns_diem_tc.TC, 'Trọng số').items()}
    moc = {k: so(v, 'Mốc', 1, 500) for k, v in _dict(b.get('moc'), ns_diem_tc.MOC, 'Mốc').items()}
    them, co = [], {t['ma'] for t in cu['them']}
    if not isinstance(b.get('them'), list) or len(b['them']) > THEM_TOI_DA or not all(isinstance(t, dict) for t in b['them']):
        raise Loi(f'Thêm được nhiều nhất {THEM_TOI_DA} tiêu chí')
    cuoi = max([0] + [int(t['ma'][1:]) for t in cu['them']] + [int(r[0][1:]) for r in N.db().execute("SELECT DISTINCT tc FROM dg_chinh WHERE tc GLOB 'r[0-9]*'")])  # không dùng lại mã cũ
    for t in b['them']:
        ten = chuoi(t.get('ten'), 60)
        if len(ten) < 2:
            raise Loi('Tiêu chí thêm phải có tên')
        ma = t.get('ma')
        if not isinstance(ma, str) or ma not in co or ma in {i['ma'] for i in them}:
            cuoi += 1
            ma = f'r{cuoi}'
        them.append({'ma': ma, 'ten': ten, 'mo_ta': chuoi(t.get('mo_ta'), 300), 'ts': so(t.get('ts'), 'Trọng số', 0, 100)})
    ten = [v[0].casefold() for v in ns_diem_tc.TC.values()] + [t['ten'].casefold() for t in them]
    if len(set(ten)) < len(ten):
        raise Loi('Có hai tiêu chí trùng tên')
    tong = sum(ts.values()) + sum(t['ts'] for t in them)
    if tong != 100:
        raise Loi(f'Tổng trọng số đang là {tong}, phải đúng 100')
    muc = [so(v, 'Mức xếp loại', 1, 100) for v in b['muc']] if isinstance(b.get('muc'), list) else []
    if len(muc) != 4 or sorted(set(muc), reverse=True) != muc:
        raise Loi('Bốn mức xếp loại phải giảm dần')
    if not isinstance(b.get('bac'), list) or len(b['bac']) != len(cu['bac']) or not all(isinstance(i, dict) for i in b['bac']):
        raise Loi('Thang bậc chưa đúng')
    bac = [{'ten': chuoi(i.get('ten'), 40), 'mo_ta': chuoi(i.get('mo_ta'), 200), 'diem': so(i.get('diem'), 'Điểm của bậc', 0, 100) if n else 0, 'thang': so(i.get('thang'), 'Số tháng giữ điểm', 1, 24) if n else 0} for n, i in enumerate(b['bac'])]
    if not all(i['ten'] for i in bac) or any(x['diem'] >= y['diem'] for x, y in zip(bac, bac[1:])):
        raise Loi('Mỗi bậc phải có tên, bậc trên phải cần điểm cao hơn bậc dưới')
    if b.get('bang') not in ('dau', 'het', 'khong'):
        raise Loi('Cách hiện bảng chung chưa đúng')
    co_nv = {r[0] for r in N.db().execute('SELECT id FROM nhan_vien')}
    if not isinstance(b.get('bo'), list) or not all(type(i) is int and i in co_nv for i in b['bo']):
        raise Loi('Danh sách người không chấm chưa đúng')
    N.dat_cai('danh_gia', {'ts': ts, 'them': them, 'moc': moc, 'muc': muc, 'bac': bac, 'bang': b['bang'], 'bo': sorted(set(b['bo']))})
    nhat_ky(u['id'], 'Đổi cách chấm điểm nhân sự', f'Trọng số: {ts}, mức: {muc}, bảng chung: {b["bang"]}')
    return cai()
