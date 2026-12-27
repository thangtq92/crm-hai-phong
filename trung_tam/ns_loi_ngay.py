"""Nhân sự: lịch sử lỗi theo ngày (đi trễ, về sớm, vắng, quên bấm giờ, trượt điểm danh) và phần đếm hiện diện để sau này tính KPI.
Chỉ đọc: không tự tính tiền, không đổi công hay lương. Lượt điểm danh do ns_diem_danh.py ghi. Hợp đồng: NHAN-SU.md"""
import json

from . import nen
from . import ns_bang_cong as B
from . import ns_nen as N
from .nen import Loi, route, rows

GT_NGAY = 7  # gửi giải trình trong bấy nhiêu ngày
LOAI = {'muon': 'Đi trễ', 'som': 'Về sớm', 'vang': 'Vắng', 'quen': 'Quên bấm giờ', 'dd': 'Trượt điểm danh'}


def _gom(ds_nv, tu, den):
    """({nv: {ngày: kết quả tính công}}, [lượt điểm danh đã xong]). Tháng đã chốt công thì lấy đúng bản đã chốt."""
    cong, ids = N.tinh(ds_nv, tu, den), [n['id'] for n in ds_nv]
    for r in N.db().execute('SELECT thang,du_lieu FROM chot WHERE thang BETWEEN ? AND ?', (tu[:7], den[:7])).fetchall() if ids else ():
        cu = json.loads(r['du_lieu'])['nv']
        for i in ids:
            cong[i] = {k: v for k, v in cong[i].items() if k[:7] != r['thang']} | {k: v for k, v in (cu.get(str(i)) or {'ngay': {}})['ngay'].items() if tu <= k <= den}
    o = ','.join('?' * len(ids))
    return cong, rows(N.db().execute(f"""SELECT id,nv_id,ngay,goi,het,luc,tt,giai_trinh,gt_luc,bo,bo_boi,bo_ly_do,bo_luc FROM diem_danh
        WHERE ngay BETWEEN ? AND ? AND tt IN('dat','lo') AND nv_id IN({o})""", (tu, den, *ids))) if ids else []


def _loi(cong, dd):
    """Đi trễ, trượt điểm danh tính cả hôm nay; về sớm, vắng, quên bấm giờ chỉ tính ngày đã qua vì hôm nay còn đổi được."""
    hom, kq = N.nay(), []
    for nv, ngay in cong.items():
        for i, k in ngay.items():
            qua = i < hom
            for loai, co, them in (('muon', k['muon'], {'phut': k['muon']}), ('som', qua and k['som'], {'phut': k['som']}), ('vang', qua and k['vang'], {'cong': k['vang']}), ('quen', qua and k['thieu'], {'thieu': 'ra' if k['vao'] else 'vao'})):
                if co:
                    kq.append({'nv_id': nv, 'ngay': i, 'loai': loai, 'vao': k['vao'], 'ra': k['ra'], **them})
    return kq + [{'loai': 'dd', **{k: v for k, v in r.items() if k not in ('tt', 'luc')}} for r in dd if r['tt'] == 'lo']


def _dem(ds_nv, cong, dd, loi):
    hom, kq = N.nay(), {}
    for n in ds_nv:
        lam = [k for i, k in cong[n['id']].items() if i < hom and k['tt'] not in ('le', 'nghi', 'sau', 'nghi_don')]
        kq[n['id']] = {'so_ngay_phai_lam': len(lam), 'ngay_du': sum(not k['vang'] and not k['thieu'] for k in lam), **dict.fromkeys(('lan_muon', 'phut_muon', 'lan_som', 'vang', 'quen', 'dd_goi', 'dd_dat', 'dd_lo', 'dd_bo'), 0)}
    for r in loi:
        o = kq[r['nv_id']]
        if r['loai'] == 'muon':
            o['phut_muon'] += r['phut']
        if r['loai'] != 'dd':
            o[{'muon': 'lan_muon', 'som': 'lan_som'}.get(r['loai'], r['loai'])] += r.get('cong', 1)
    for r in dd:
        kq[r['nv_id']]['dd_goi'] += 1
        kq[r['nv_id']]['dd_dat' if r['tt'] == 'dat' else 'dd_bo' if r['bo'] else 'dd_lo'] += 1
    return kq


def loi_ngay(nv, tu, den):
    """Lỗi của một người (dòng nhan_vien đủ cột) trong khoảng ngày, mới nhất trước: [{nv_id, ngay, loai, vao, ra, phut | cong | thieu}],
    loai 'dd' thì có {id, goi, het, giai_trinh, gt_luc, bo, bo_boi, bo_ly_do, bo_luc}. Lỗi đã bỏ vẫn nằm trong danh sách với bo=1."""
    return sorted(_loi(*_gom([nv], tu, den)), key=lambda r: (r['ngay'], r['loai']), reverse=True)


def hien_dien(ds_nv, tu, den):
    """Nền cho KPI hiện diện: {nv_id: {so_ngay_phai_lam, ngay_du, lan_muon, phut_muon, lan_som, vang, quen, dd_goi, dd_dat, dd_lo, dd_bo}}.
    so_ngay_phai_lam, ngay_du: chỉ ngày đã qua, trừ ngày nghỉ, ngày lễ, ngày nghỉ có đơn. vang tính bằng công. dd_lo không gồm lỗi đã bỏ (dd_bo)."""
    cong, dd = _gom(ds_nv, tu, den)
    return _dem(ds_nv, cong, dd, _loi(cong, dd))


def ngay_lo(ids, tu, den):
    """{(nv_id, ngày)} những ngày trượt điểm danh chưa được bỏ, để bảng công đánh dấu."""
    o = ','.join('?' * len(ids))
    return {tuple(r) for r in N.db().execute(f"SELECT nv_id,ngay FROM diem_danh WHERE ngay BETWEEN ? AND ? AND tt='lo' AND bo=0 AND nv_id IN({o})", (tu, den, *ids))} if ids else set()


@route('GET', '/tt/api/ns/dd/loi')
def ds_loi(x):
    """nv: id hoặc 'toi'. loai: một khóa của LOAI, hoặc 'cho' (giải trình chờ xem). Người thường chỉ thấy của mình, quản lý thấy thêm người dưới quyền."""
    toi, xem, hom, loai = N.cua(x.user), N.duoc_xem(x.user), N.nay(), x.q.get('loai') or ''
    if loai not in ('', 'cho', *LOAI):
        raise Loi('Loại lỗi chưa đúng')
    t = N.thang(x.q.get('thang') or hom[:7])
    tu, den = N.dau_cuoi(t)
    nguoi = [n for n in B._nhan_vien(tu, den) if xem is None or n['id'] in xem or toi and n['id'] == toi['id']]
    if x.q.get('nv'):
        nv = (toi or {'id': 0})['id'] if x.q['nv'] == 'toi' else nen.so_nguyen(x.q['nv'], 'Nhân viên')
        if x.q['nv'] != 'toi' and nv not in {n['id'] for n in nguoi}:
            raise Loi('Không tìm thấy nhân viên này trong tháng', 404)
        nguoi = [n for n in nguoi if n['id'] == nv]
    cong, dd = _gom(nguoi, tu, min(den, hom))
    het = _loi(cong, dd)
    dem, gon = _dem(nguoi, cong, dd, het), {g['id']: g for g in N.gon(nguoi)}

    def cho(r):
        return r['loai'] == 'dd' and bool(r['gt_luc']) and not r['bo_luc']
    so = {k: sum(r['loai'] == k for r in het) for k in LOAI} | {'cho': sum(map(cho, het))}
    ds = sorted((r for r in het if not loai or (cho(r) if loai == 'cho' else r['loai'] == loai)), key=lambda r: (r['ngay'], gon[r['nv_id']]['ten'], r['loai']), reverse=True)
    trang, ten = B._trang(x, ds), B._ten_tk()
    hr, duoi = N.la_hr(x.user), N.cap_duoi(toi['id']) if toi else set()
    for r in trang:
        r['nv'] = gon[r['nv_id']]
        if r['loai'] == 'dd':
            minh = bool(toi) and r['nv_id'] == toi['id']
            r['bo_ten'] = ten.get(r.pop('bo_boi'), '')
            r['duoc_xet'] = x.la('chu') if minh else hr or r['nv_id'] in duoi
            r['duoc_gt'] = minh and not r['gt_luc'] and not r['bo_luc'] and r['ngay'] >= nen.lui_ngay(GT_NGAY, hom)[:10]
    tom = [{'nv': gon[i], **o} for i, o in dem.items()]
    tom.sort(key=lambda r: (-(r['vang'] * 3 + r['dd_lo'] * 2 + r['lan_muon'] + r['lan_som'] + r['quen']), r['nv']['ten']))
    return {'thang': t, 'nay': hom, 'loai': LOAI, 'ds': trang, 'tong': len(ds), 'so': so, 'tom': tom, 'bat': bool(N.cai_dat()['dd_bat']), 'gt_ngay': GT_NGAY}
