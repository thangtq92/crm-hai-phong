"""Nhân sự, mảng 5: bảng lương hằng tháng. Hợp đồng: NHAN-SU.md
Công lấy nguyên từ bảng công (ns_bang_cong.bang_thang), không tính lại. Lương đã chốt đọc từ luong_chot.du_lieu, không tính lại.
Số tiền là số nguyên đồng. Nhật ký KHÔNG ghi số tiền: người đọc được nhật ký chưa chắc được xem lương.
Ba người ba việc: HR đặt mức lương theo hợp đồng, Kế toán tính và trình, Giám đốc duyệt. Không ai tự sửa lương của mình, trừ Chủ hệ thống."""
import json

from . import nen, thong_bao
from . import ns_bang_cong as BC
from . import ns_luong_luat as LL
from . import ns_luong_soat as S
from . import ns_nen as N
from .nen import Loi, one, route, rows

# Mức theo luật, có hiệu lực từ tháng nào. Công ty sửa thì lưu ở quy_dinh_luong, chỉ lưu khóa đã đổi, và đè lên từ tháng đó.
# Luật thuế 109/2025/QH15, Nghị định 253/2026, 161/2026 (lương cơ sở 2.530.000), 293/2025 và 399/2026 (lương tối thiểu vùng I)
QUY_DINH = [
    ('2026-01', {'xh': 8, 'yt': 1.5, 'tn': 1, 'dn_xh': 17.5, 'dn_yt': 3, 'dn_tn': 1, 'kpcd': 2, 'tran_xh': 46_800_000, 'toi_thieu_vung': 5_310_000,
                 'ban_than': 15_500_000, 'phu_thuoc': 6_200_000, 'an_ca': 1_200_000, 'vang_lai': 5_000_000, 'tl_thuong': 150, 'tl_nghi': 200, 'tl_le': 300}),
    ('2026-07', {'tran_xh': 50_600_000}),
    ('2027-01', {'toi_thieu_vung': 5_700_000}),
]
PHAN_TRAM = {'xh', 'yt', 'tn', 'dn_xh', 'dn_yt', 'dn_tn', 'kpcd'}
BAC_THUE = ((10_000_000, .05), (30_000_000, .10), (60_000_000, .20), (100_000_000, .30), (None, .35))  # thu nhập tính thuế mỗi tháng
THUE = ('luy_tien', 'muoi_pt', 'khong')
LOAI_PC = ('chiu_thue', 'an_ca', 'mien_thue')
# dau: 1 cộng vào lương, -1 trừ sau thuế. thue: có tính thuế
XEM, LAP, DUYET, MUC = ('lanh_dao', 'ke_toan'), ('ke_toan',), ('lanh_dao',), ('nhan_su',)  # Chủ hệ thống luôn qua
KHOAN = {'hoa_hong': ('Hoa hồng', 1, 1), 'thuong': ('Thưởng', 1, 1), 'cong': ('Cộng khác', 1, 1), 'cong_mien': ('Cộng, không tính thuế', 1, 0), 'tam_ung': ('Đã tạm ứng', -1, 0), 'tru': ('Trừ khác', -1, 0)}
TOI_DA = 2_000_000_000

SCHEMA = """
-- Mức lương có hiệu lực từ ngày tu. Đổi lương = thêm dòng mới; nhập sai thì bo=1, không xóa. pc: JSON [{ten, tien, loai, theo_cong}]
CREATE TABLE IF NOT EXISTS muc_luong(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), tu TEXT NOT NULL, luong INTEGER NOT NULL, pc TEXT NOT NULL DEFAULT '[]',
  bh INTEGER NOT NULL DEFAULT 0, luong_bh INTEGER NOT NULL DEFAULT 0, npt INTEGER NOT NULL DEFAULT 0, thue TEXT NOT NULL DEFAULT 'luy_tien', ghi_chu TEXT NOT NULL DEFAULT '', bo INTEGER NOT NULL DEFAULT 0, boi INTEGER, tao TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS ml_nv ON muc_luong(nv_id, tu) WHERE bo=0;
CREATE TABLE IF NOT EXISTS khoan_luong(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), thang TEXT NOT NULL, loai TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', tien INTEGER NOT NULL, bo INTEGER NOT NULL DEFAULT 0, boi INTEGER, tao TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS kl_thang ON khoan_luong(thang, nv_id);
CREATE TABLE IF NOT EXISTS quy_dinh_luong(tu TEXT PRIMARY KEY, du_lieu TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS luong_chot(thang TEXT PRIMARY KEY, luc TEXT NOT NULL, boi INTEGER, du_lieu TEXT NOT NULL, tra TEXT NOT NULL DEFAULT '') WITHOUT ROWID;
-- tong: số thực lĩnh lúc trình; dau (ns_luong_luat.py thêm): dấu từng người lúc trình. Một người đổi sau đó thì phải trình lại. tra_lai: lý do Giám đốc trả lại
CREATE TABLE IF NOT EXISTS luong_trinh(thang TEXT PRIMARY KEY, luc TEXT NOT NULL, boi INTEGER, tong INTEGER NOT NULL, tra_lai TEXT NOT NULL DEFAULT '') WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS luong_chot_cu(id INTEGER PRIMARY KEY, thang TEXT NOT NULL, luc TEXT NOT NULL, boi INTEGER, du_lieu TEXT NOT NULL, tra TEXT NOT NULL, mo_luc TEXT NOT NULL, mo_boi INTEGER, ly_do TEXT NOT NULL);
"""


def khoi_tao():
    N.db().executescript(SCHEMA)
    LL.khoi_tao()
    S.khoi_tao(N.db())
    N.DEM['luong'] = lambda x: N.db().execute("SELECT COUNT(*) FROM luong_trinh WHERE tra_lai=''").fetchone()[0] if x.la('chu', *DUYET) else 0


# ---------- Luật tính (hàm thuần, không đụng dữ liệu) ----------
def tron(v):
    return int(v + .5) if v >= 0 else -int(-v + .5)


def thue_luy_tien(tn):
    """Thuế của một tháng trên thu nhập tính thuế, theo từng phần."""
    t, duoi = 0, 0
    for tren, ts in BAC_THUE:
        if tn > duoi:
            t += ((tn if tren is None else min(tn, tren)) - duoi) * ts
        duoi = tren
    return tron(t)


def tinh_luong(muc, ngay, chuan, gio, qd, khoan=(), con_lai=0):
    """Lương một người một tháng.
    muc [mức lương, tu tăng dần]; ngay {ngày: kết quả tinh_ngay}; chuan công chuẩn cả tháng theo lịch ca (kể cả trước khi vào làm);
    gio số giờ làm bình thường của tháng; khoan [{loai, ten, tien}]; con_lai số công các ngày chưa tới (tháng đang chạy)."""
    dung = [m for m in muc if ngay and m['tu'] <= max(ngay)]
    if not dung:
        return None

    def cua(d):
        return next((m for m in reversed(dung) if m['tu'] <= d), None)
    m = dung[-1]
    doan, lam_them, cong = {}, {}, 0
    for d, k in ngay.items():
        x = cua(d)
        cong += k['luong']
        if x:  # ngày trước mức lương đầu tiên thì không có gì để tính, báo ở cảnh báo
            doan[x['id']] = doan.get(x['id'], 0) + k['luong']
            if k['them']:
                hs = LL.he_so(k, qd)
                lam_them[x['id'], hs] = lam_them.get((x['id'], hs), 0) + k['them']
    theo = {x['id']: x for x in dung}
    luong = [{'luong': theo[i]['luong'], 'cong': c, 'tien': tron(theo[i]['luong'] * c / chuan) if chuan else 0} for i, c in doan.items()]
    pc = {}
    for x in dung:
        for p in x['pc']:
            if p['theo_cong']:
                c = doan.get(x['id'], 0)
                o = pc.setdefault((p['ten'], p['loai'], 1), {'ten': p['ten'], 'loai': p['loai'], 'theo_cong': 1, 'muc': p['tien'], 'cong': 0, 'tien': 0})
                o.update(muc=p['tien'], cong=o['cong'] + c, tien=o['tien'] + (tron(p['tien'] * c / chuan) if chuan else 0))
            elif x is m:
                pc[p['ten'], p['loai'], 0] = {'ten': p['ten'], 'loai': p['loai'], 'theo_cong': 0, 'muc': p['tien'], 'cong': 0, 'tien': p['tien'] if cong else 0}
    pc = [p for p in pc.values() if p['tien']]
    gio_tinh = min(gio, 208)  # luật: giờ bình thường mỗi tháng để tính làm thêm không quá 208
    them = [{'he_so': hs, 'phut': p, 'luong': theo[i]['luong'], 'gia_gio': tron(theo[i]['luong'] / gio_tinh), 'tien': tron(theo[i]['luong'] / gio_tinh * p / 60 * hs / 100)} for (i, hs), p in sorted(lam_them.items())] if gio_tinh else []
    kh = [k | {'ten': k['ten'] or KHOAN[k['loai']][0], 'dau': KHOAN[k['loai']][1]} for k in khoan]

    t_luong, t_pc, t_them = (sum(i['tien'] for i in ds) for ds in (luong, pc, them))
    t_khoan = sum(k['tien'] for k in kh if k['dau'] > 0)
    tong = t_luong + t_pc + t_them + t_khoan
    an_ca = sum(p['tien'] for p in pc if p['loai'] == 'an_ca')
    mien = t_them + min(an_ca, qd['an_ca']) + sum(p['tien'] for p in pc if p['loai'] == 'mien_thue') + sum(k['tien'] for k in kh if k['dau'] > 0 and not KHOAN[k['loai']][2])
    chiu = tong - mien

    khong_luong = max(0, chuan - cong - con_lai)
    nghi14 = bool(m['bh'] and khong_luong >= 14)
    bh = {'nen': 0, 'xh': 0, 'yt': 0, 'tn': 0, 'tong': 0, 'dn': 0, 'kpcd': 0, 'nghi14': nghi14}
    if m['bh'] and not nghi14:
        goc = m['luong_bh'] or m['luong']
        nen_xh, nen_tn = min(goc, qd['tran_xh']), min(goc, qd['toi_thieu_vung'] * 20)
        pt = lambda v, ty: tron(v * ty / 100)
        bh.update(nen=nen_xh, xh=pt(nen_xh, qd['xh']), yt=pt(nen_xh, qd['yt']), tn=pt(nen_tn, qd['tn']), dn=pt(nen_xh, qd['dn_xh']) + pt(nen_xh, qd['dn_yt']) + pt(nen_tn, qd['dn_tn']), kpcd=pt(nen_xh, qd['kpcd']))
        bh['tong'] = bh['xh'] + bh['yt'] + bh['tn']

    giam = {'ban_than': 0, 'npt': 0, 'so_npt': m['npt']}
    tinh_thue = thue = 0
    if m['thue'] == 'luy_tien':
        giam.update(ban_than=qd['ban_than'], npt=qd['phu_thuoc'] * m['npt'])
        tinh_thue = max(0, chiu - bh['tong'] - giam['ban_than'] - giam['npt'])
        thue = thue_luy_tien(tinh_thue)
    elif m['thue'] == 'muoi_pt' and chiu >= qd['vang_lai']:
        tinh_thue, thue = chiu, tron(chiu * .1)
    ung, tru = (sum(k['tien'] for k in kh if k['loai'] == i) for i in ('tam_ung', 'tru'))
    return {'chuan': chuan, 'cong': cong, 'gio': gio_tinh, 'luong': luong, 'pc': pc, 'them': them, 'khoan': kh, 't_luong': t_luong, 't_pc': t_pc, 't_them': t_them, 't_khoan': t_khoan, 'tong': tong, 'mien': mien, 'chiu': chiu,
            'bh': bh, 'giam': giam, 'kieu_thue': m['thue'], 'tinh_thue': tinh_thue, 'thue': thue, 'tam_ung': ung, 'tru': tru, 'thuc_linh': tong - bh['tong'] - thue - ung - tru, 'chi_phi': tong + bh['dn'] + bh['kpcd'],
            'chua_muc': sum(k['luong'] for d, k in ngay.items() if not cua(d))}


# ---------- Lấy dữ liệu ----------
def _muc(r):
    return r | {'pc': json.loads(r['pc'])}


def quy_dinh(t):
    kq = {}
    rieng = [(r['tu'], 1, json.loads(r['du_lieu'])) for r in N.db().execute('SELECT * FROM quy_dinh_luong')]
    for tu, _, o in sorted([(tu, 0, o) for tu, o in QUY_DINH] + rieng, key=lambda x: x[:2]):
        if tu <= t or not kq:
            kq |= o
    return kq | {LL.LE_TRUNG_NGHI: LL.ap_dung(t)}


def _chot(t):
    r = one(N.db().execute('SELECT * FROM luong_chot WHERE thang=?', (t,)))
    return r and r | {'du_lieu': json.loads(r['du_lieu'])}


def _chan(t):
    """Gọi TRONG ghi(), trước mọi thay đổi chạm tới lương tháng t."""
    if N.db().execute('SELECT 1 FROM luong_chot WHERE thang=?', (t,)).fetchone():
        raise Loi(f'Lương tháng {BC._thang_vn(t)} đã duyệt. Nhờ Giám đốc mở lại nếu cần sửa')


def bang(t, nv=0, het=False):
    """(danh sách {nv, k, canh_bao, chan}, dòng chốt hoặc None, đã chốt công chưa). het: lúc chốt, tính lại dù thế nào."""
    c = None if het else _chot(t)
    if c:
        return [r for r in c['du_lieu']['nv'] if not nv or r['nv']['id'] == nv], c, True
    ds, _, cong_chot = BC.bang_thang(t, nv=nv, phep=False)
    d, nay, (tu, den), qd, ca = N.db(), N.nay(), N.dau_cuoi(t), quy_dinh(t), N.lich_ca()
    muc, khoan = {}, {}
    for r in rows(d.execute('SELECT * FROM muc_luong WHERE bo=0 ORDER BY tu')):
        muc.setdefault(r['nv_id'], []).append(_muc(r))
    for r in rows(d.execute('SELECT id,nv_id,loai,ten,tien FROM khoan_luong WHERE thang=? AND bo=0 ORDER BY id', (t,))):
        khoan.setdefault(r.pop('nv_id'), []).append(r)
    ho_so = {r['id']: r for r in rows(d.execute('SELECT * FROM nhan_vien'))}
    phep_nghi = N.phep_nhieu([n for n in ho_so.values() if n['nghi_viec'] and n['ngay_nghi'][:7] == t], int(t[:4]))
    kq = []
    for r in ds:
        i, n = r['nv']['id'], ho_so[r['nv']['id']]
        c_ = N.ca_cua(n, ca)
        lich = {x: (N.lich_ngay(c_, x) or {'cong': 0})['cong'] for x in N.cac_ngay(tu, den)}
        tron_thang = n['ngay_vao'] <= tu and not (n['nghi_viec'] and n['ngay_nghi'] and n['ngay_nghi'] < den)
        luu = cong_chot['du_lieu'].get('lich', {}).get(str(i)) if cong_chot else None
        ky = luu or BC.lich_thang(c_, tu, den)  # đã chốt công thì lấy lịch lúc chốt; tháng chốt trước bản có phần này thì chưa lưu, tính theo ca đang dùng
        chuan = r['chuan'] if tron_thang and not luu else ky['cong']
        con_lai = 0 if cong_chot else sum(max(0, lich[x] - k['luong']) for x, k in r['ngay'].items() if x >= nay)
        if i in muc and not khoan.get(i) and not any(m['luong'] for m in muc[i] if m['tu'] <= max(r['ngay'], default=den)):
            continue
        k = tinh_luong(muc.get(i, []), r['ngay'], chuan, ky['gio'], qd, khoan.get(i, []), con_lai)
        cb, chan, sot = [], [], None
        if not k:
            chan.append('Chưa nhập mức lương')
        else:
            if k['thuc_linh'] < 0:
                chan.append('Các khoản trừ lớn hơn tiền lương')
            if k['chua_muc']:
                chan.append(f"{k['chua_muc']:g} công đầu tháng chưa có mức lương".replace('.', ','))
            if any(m['tu'][:7] == t for m in muc[i]):
                cb.append('Mức lương mới từ ' + ', '.join(BC._ngay_vn(m['tu']) for m in muc[i] if m['tu'][:7] == t))
            if k['bh']['nghi14']:
                cb.append('Từ 14 ngày làm việc không hưởng lương nên tháng này không đóng bảo hiểm')
            if r['tong']['che_do']:
                cb.append(f"{r['tong']['che_do']:g} công nghỉ chế độ chưa tính lương. Nghỉ cưới, tang thì công ty trả đủ, hãy cộng thêm".replace('.', ','))
            if not qd[LL.LE_TRUNG_NGHI] and any(o['them'] and LL.trung(o) for o in r['ngay'].values()):
                cb.append(f"Có làm thêm ngày lễ trùng ngày nghỉ tuần, đang tính {qd['tl_nghi']:g}% như ngày nghỉ. Chờ kế toán xác nhận mức ngày lễ {qd['tl_le']:g}%")
            if not cong_chot and r['tong']['thieu']:
                cb.append(f"{r['tong']['thieu']} ngày thiếu giờ, chưa tính công")
            if i in phep_nghi and (con := phep_nghi[i]['con']):
                so = f'{abs(con):g}'.replace('.', ',')
                cb.append(f'Nghỉ việc còn {so} ngày phép chưa nghỉ, cần trả tiền các ngày này' if con > 0
                          else f'Nghỉ việc mà phép đang âm {so} ngày, tức là đã xin nghỉ nhiều hơn số được hưởng. Phần mềm không tự trừ tiền, Kế toán xem lại trước khi trả')
            if cong_chot and (thieu := S.ngay_thieu(n, r['ngay'], lich)):
                sot = {'ngay': len(thieu), 'cau': S.cau_ngay_thieu(thieu)}
                cb.append(sot['cau'])
        kq.append({'nv': r['nv'], 'k': k, 'canh_bao': cb, 'chan': chan} | ({'ngay_thieu': sot} if sot else {}))
    ngoai = [g for g in S.thieu_cong(t, cong_chot, nv) if g['id'] not in muc or khoan.get(g['id']) or any(m['luong'] for m in muc[g['id']] if m['tu'] <= den)] if cong_chot else []  # người không nhận lương thì không báo
    roi = S.roi_khoan(t, {i for i in khoan if not nv or i == nv} - {r['nv']['id'] for r in kq} - {g['id'] for g in ngoai}, ho_so, khoan)
    if ngoai or roi:
        kq = sorted(kq + [{'nv': g, 'k': None, 'canh_bao': [], 'chan': [S.THIEU_CONG], 'thieu_cong': 1} for g in ngoai] + roi, key=lambda r: (r['nv']['phong'], r['nv']['ma']))
    return kq, None, bool(cong_chot)


COT_TONG = ('t_luong', 't_pc', 't_them', 't_khoan', 'tong', 'thue', 'tam_ung', 'tru', 'thuc_linh', 'chi_phi')


def _tong(ds):
    co = [r['k'] for r in ds if r['k']]
    return {c: sum(k[c] for k in co) for c in COT_TONG} | {'bh': sum(k['bh']['tong'] for k in co), 'bh_dn': sum(k['bh']['dn'] + k['bh']['kpcd'] for k in co)}


def _minh(x, nv):
    n = N.cua(x.user)
    return bool(n and n['id'] == nv and not x.la('chu'))


def _bo_qua(t, c):
    """Người ghi không tính lương: tháng đã duyệt đọc từ bản duyệt."""
    return c['du_lieu'].get('khong_tinh', []) if c else S.khong_tinh(t)


def _trinh(t, ds, bo_qua=()):
    """lech: bảng đang có khác bảng đã trình, phải trình lại. doi: tới 5 người khác với lúc trình, so_doi: đủ số người. chua_dau: trình từ bản CRM cũ, không biết ai đã đổi nên cũng phải trình lại."""
    r = one(N.db().execute('SELECT * FROM luong_trinh WHERE thang=?', (t,)))
    if not r:
        return None
    co, doi = LL.so_dau(r['dau'], S.de_so(ds, bo_qua))
    return {'luc': r['luc'], 'boi': BC._ten_tk().get(r['boi'], ''), 'tra_lai': r['tra_lai'], 'lech': not co or bool(doi) or r['tong'] != _tong(ds)['thuc_linh'], 'chua_dau': not co, 'doi': doi[:5], 'so_doi': len(doi)}


def _chot_gon(c):
    return c and {'luc': c['luc'], 'boi': BC._ten_tk().get(c['boi'], ''), 'tra': c['tra']}


def _theo_phong(ds):
    """Chi phí công ty theo phòng chính, mỗi người một lần nên cộng lại bằng cả công ty."""
    kq = {}
    for r in ds:
        if r['k']:
            o = kq.setdefault(r['nv']['phong_id'], {'id': r['nv']['phong_id'], 'ten': r['nv']['phong'], 'nguoi': 0, 'chi_phi': 0})
            o['nguoi'] += 1
            o['chi_phi'] += r['k']['chi_phi']
    return sorted(kq.values(), key=lambda p: -p['chi_phi'])


def _thang_truoc(t, phong, nhieu=5):
    """Thực lĩnh, số người của các tháng đã duyệt ngay trước t, đọc từ bản chốt."""
    kq = []
    for r in N.db().execute('SELECT thang,du_lieu FROM luong_chot WHERE thang<? ORDER BY thang DESC LIMIT ?', (t, nhieu)):
        co = [i['k'] for i in json.loads(r['du_lieu'])['nv'] if i['k'] and (not phong or i['nv']['phong_id'] == phong)]
        kq.append({'thang': r['thang'], 'thuc_linh': sum(k['thuc_linh'] for k in co), 'nguoi': len(co)})
    return kq[::-1]


# ---------- Bảng lương của quản lý ----------
@route('GET', '/tt/api/ns/luong/thang', vai=XEM + MUC)
def theo_thang(x):
    nay = N.nay()
    t = N.thang(x.q.get('thang') or nay[:7])
    if t > nay[:7]:
        raise Loi('Chưa tới tháng này')
    phong = BC._loc(x)
    if x.la(*MUC):  # HR: chỉ mức lương trong hợp đồng, không có hoa hồng, thuế, thực lĩnh
        muc = {r['nv_id']: r for r in rows(N.db().execute('SELECT nv_id,tu,luong,bh,npt FROM muc_luong WHERE bo=0 AND tu<=? ORDER BY tu', (N.dau_cuoi(t)[1],)))}
        gon = [{'nv': n, 'muc': muc.get(n['id'])} for n in sorted(N.gon(BC._nhan_vien(*N.dau_cuoi(t))), key=lambda n: (n['phong'], n['ma'])) if not phong or n['phong_id'] == phong]
        return {'thang': t, 'nay': nay, 'chi_muc': True, 'ds': BC._trang(x, gon), 'tong': len(gon), 'thieu': sum(not r['muc'] for r in gon)}
    ca_ct, c, cong_chot = bang(t)
    ds = [r for r in ca_ct if not phong or r['nv']['phong_id'] == phong]
    viec = [{'nv': r['nv']['id'], 'ten': r['nv']['ten'], 'viec': v} for r in ca_ct for v in r['chan']]
    bo_qua = _bo_qua(t, c)
    tr = None if c else _trinh(t, ca_ct, bo_qua)
    san = not c and cong_chot and not viec and bool(ca_ct)
    cho = bool(tr and not tr['tra_lai'] and not tr['lech'])
    gon = [{'nv': r['nv'], 'canh_bao': r['canh_bao'], 'chan': r['chan'], 'thieu_cong': r.get('thieu_cong', 0), 'roi_khoan': r.get('roi_khoan', 0), 'k': r['k'] and {i: r['k'][i] for i in ('chuan', 'cong', *COT_TONG)} | {'bh': r['k']['bh']['tong']}} for r in ds]
    return {'thang': t, 'nay': nay, 'ds': BC._trang(x, gon), 'tong': len(gon), 'cong_tien': _tong(ds), 'viec': viec, 'cong_chot': cong_chot, 'chot': _chot_gon(c),
            'tong_ct': _tong(ca_ct)['thuc_linh'], 'dau': '' if c else LL.dau_bang(S.de_so(ca_ct, bo_qua)), 'khong_tinh': bo_qua, 'chua_tinh': S.chua_tinh(ca_ct), 'trinh': tr, 'co_luong': sum(bool(r['k']) for r in ds), 'theo_phong': _theo_phong(ca_ct), 'truoc': _thang_truoc(t, phong),
            'duoc': {'trinh': x.la('chu', *LAP) and san and not cho, 'chot': san and (x.la('chu') or x.la(*DUYET) and cho), 'tra_lai': x.la('chu', *DUYET) and cho, 'mo': x.la('chu', *DUYET) and bool(c), 'tra': x.la('chu', *LAP) and bool(c), 'qd': x.la('chu', *LAP)}}


@route('GET', '/tt/api/ns/luong/nguoi', vai=XEM + MUC)
def mot_nguoi(x):
    t, n = N.thang(x.q.get('thang') or N.nay()[:7]), N.nhan_vien(x.q.get('nv'))
    ds, c, cong_chot = ([], None, False) if x.la(*MUC) else bang(t, n['id'])
    ten = BC._ten_tk()
    muc = [_muc(r) | {'boi': ten.get(r['boi'], '')} for r in rows(N.db().execute('SELECT * FROM muc_luong WHERE nv_id=? AND bo=0 ORDER BY tu DESC', (n['id'],)))]
    minh = _minh(x, n['id'])
    bo_qua = None if x.la(*MUC) or ds else next((r for r in S.khong_tinh(t) if r['nv'] == n['id']), None)
    thieu, lap = bool(ds and ds[0].get('thieu_cong')), x.la('chu', *LAP) and not minh and not c
    return {'thang': t, 'nv': N.gon([n])[0] | {'ngay_vao': n['ngay_vao']}, 'dong': ds[0] if ds else None, 'muc': muc, 'chot': _chot_gon(c), 'cong_chot': cong_chot, 'qd': (c['du_lieu']['qd'] if c else quy_dinh(t)),
            'chi_muc': x.la(*MUC), 'tu_minh': minh, 'sua_muc': x.la('chu', *MUC) and not minh, 'sua_khoan': lap and bool(ds),
            'khoan_cho': S.con_khoan(t, n['id']) if thieu or ds and ds[0].get('roi_khoan') else [], 'khong_tinh': bo_qua, 'ghi_khong_tinh': lap and (thieu or bool(bo_qua))}


def _tien(v, ten, am=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v != int(v) or not (0 <= v <= TOI_DA):
        raise Loi(ten + ' chưa đúng')
    return int(v)


def _nguoi_sua(x):
    n = N.nhan_vien(x.body.get('nv'))
    if _minh(x, n['id']):
        raise Loi('Bạn không tự nhập lương của mình được, nhờ Chủ hệ thống nhập', 403)
    return n


@route('POST', '/tt/api/ns/luong/muc', vai=('nhan_su',))
def luu_muc(x):
    b, n = x.body, _nguoi_sua(x)
    if b.get('khong_nhan') is True:  # chủ, cổ đông: không có tên trong bảng lương
        b = {**b, 'luong': 0, 'pc': [], 'bh': False, 'npt': 0, 'thue': 'khong'}
    tu, luong = N.ngay(b.get('tu'), 'Ngày áp dụng'), _tien(b.get('luong'), 'Lương tháng')
    if not luong and b.get('khong_nhan') is not True:
        raise Loi('Nhập lương tháng')
    if tu < n['ngay_vao']:
        raise Loi(f"Ngày áp dụng phải từ ngày vào làm {BC._ngay_vn(n['ngay_vao'])}")
    pc = []
    for p in b.get('pc') if isinstance(b.get('pc'), list) else []:
        if not isinstance(p, dict) or p.get('loai') not in LOAI_PC:
            raise Loi('Phụ cấp chưa đúng')
        ten, tien = nen.chuoi(p.get('ten'), 60), _tien(p.get('tien'), 'Tiền phụ cấp')
        if not ten and not tien:
            continue
        if not ten or not tien:
            raise Loi('Mỗi phụ cấp cần có tên và số tiền')
        pc.append({'ten': ten, 'tien': tien, 'loai': p['loai'], 'theo_cong': int(p.get('theo_cong') is True)})
    if len(pc) > 12 or len({p['ten'].lower() for p in pc}) < len(pc):
        raise Loi('Phụ cấp bị trùng tên hoặc quá nhiều dòng')
    npt, thue = b.get('npt') or 0, b.get('thue')
    if isinstance(npt, bool) or not isinstance(npt, int) or not 0 <= npt <= 20:
        raise Loi('Số người phụ thuộc chưa đúng')
    if thue not in THUE:
        raise Loi('Cách tính thuế chưa đúng')
    bh = int(b.get('bh') is True)
    o = {'nv_id': n['id'], 'tu': tu, 'luong': luong, 'pc': json.dumps(pc, ensure_ascii=False), 'bh': bh, 'luong_bh': _tien(b.get('luong_bh') or 0, 'Lương đóng bảo hiểm') if bh else 0, 'npt': npt, 'thue': thue,
         'ghi_chu': nen.chuoi(b.get('ghi_chu'), 300), 'boi': x.user['id'], 'tao': N.gio().isoformat()}
    with N.ghi() as d:
        r = d.execute('SELECT MAX(thang) FROM luong_chot WHERE thang>=?', (tu[:7],)).fetchone()[0]
        if r:
            raise Loi(f'Lương tháng {BC._thang_vn(r)} đã chốt nên ngày áp dụng phải từ tháng sau đó')
        d.execute('UPDATE muc_luong SET bo=1 WHERE nv_id=? AND tu=? AND bo=0', (n['id'], tu))
        id_ = nen.chen(d, 'muc_luong', o)
    nen.nhat_ky(x.user['id'], 'Nhập mức lương', f"{n['ten']}, áp dụng từ {BC._ngay_vn(tu)}")
    return {'id': id_}


@route('POST', '/tt/api/ns/luong/muc-bo', vai=('nhan_su',))
def bo_muc(x):
    n, id_ = _nguoi_sua(x), nen.so_nguyen(x.body.get('id'), 'Mức lương')
    with N.ghi() as d:
        r = one(d.execute('SELECT * FROM muc_luong WHERE id=? AND nv_id=? AND bo=0', (id_, n['id'])))
        if not r:
            raise Loi('Mức lương này không còn', 404)
        c = d.execute('SELECT MAX(thang) FROM luong_chot WHERE thang>=?', (r['tu'][:7],)).fetchone()[0]
        if c:
            raise Loi(f'Mức này đã dùng cho lương tháng {BC._thang_vn(c)} đã chốt nên không bỏ được')
        d.execute('UPDATE muc_luong SET bo=1 WHERE id=?', (id_,))
    nen.nhat_ky(x.user['id'], 'Bỏ mức lương', f"{n['ten']}, mức áp dụng từ {BC._ngay_vn(r['tu'])}")


@route('POST', '/tt/api/ns/luong/khoan', vai=LAP)
def them_khoan(x):
    b, n, t = x.body, _nguoi_sua(x), N.thang(x.body.get('thang'))
    if b.get('loai') not in KHOAN:
        raise Loi('Chọn loại khoản')
    tien, ten = _tien(b.get('tien'), 'Số tiền'), nen.chuoi(b.get('ten'), 120)
    if not tien:
        raise Loi('Nhập số tiền')
    if b['loai'] in ('cong', 'cong_mien', 'tru') and len(ten) < 2:
        raise Loi('Ghi nội dung để người nhận hiểu khoản này là gì')
    if t > N.nay()[:7]:
        raise Loi('Chưa tới tháng này')
    tu, den = N.dau_cuoi(t)
    if n['ngay_vao'] > den or n['nghi_viec'] and n['ngay_nghi'] and n['ngay_nghi'] < tu:
        raise Loi('Tháng này người đó không làm việc')
    with N.ghi() as d:
        _chan(t)
        S.chan_khoan(t, n['id'])
        id_ = nen.chen(d, 'khoan_luong', {'nv_id': n['id'], 'thang': t, 'loai': b['loai'], 'ten': ten, 'tien': tien, 'boi': x.user['id'], 'tao': N.gio().isoformat()})
    nen.nhat_ky(x.user['id'], 'Thêm khoản lương', f"{n['ten']}, tháng {BC._thang_vn(t)}: {KHOAN[b['loai']][0]}")
    return {'id': id_}


@route('POST', '/tt/api/ns/luong/khoan-bo', vai=LAP)
def bo_khoan(x):
    n, id_ = _nguoi_sua(x), nen.so_nguyen(x.body.get('id'), 'Khoản')
    with N.ghi() as d:
        r = one(d.execute('SELECT * FROM khoan_luong WHERE id=? AND nv_id=? AND bo=0', (id_, n['id'])))
        if not r:
            raise Loi('Khoản này không còn', 404)
        _chan(r['thang'])
        d.execute('UPDATE khoan_luong SET bo=1 WHERE id=?', (id_,))
    nen.nhat_ky(x.user['id'], 'Bỏ khoản lương', f"{n['ten']}, tháng {BC._thang_vn(r['thang'])}: {KHOAN[r['loai']][0]}")


@route('POST', '/tt/api/ns/luong/khong-tinh', vai=LAP)
def khong_tinh(x):
    """Người có ngày làm trong tháng mà bảng công đã chốt không có: ghi rõ không tính lương tháng đó, kèm lý do. bo: true là bỏ ghi chú này, false hoặc không gửi là ghi. Còn khoản trong tháng thì 400."""
    b, n, t = x.body, _nguoi_sua(x), N.thang(x.body.get('thang'))
    bo, ly_do = b.get('bo', False), b.get('ly_do')
    if not isinstance(bo, bool):
        raise Loi('Chọn ghi hoặc bỏ ghi không tính lương')
    ly_do = nen.chuoi(ly_do, 301) if isinstance(ly_do, str) else ''
    if not bo and len(ly_do) < 3:
        raise Loi('Ghi lý do vì sao không tính lương tháng này')
    if not bo and len(ly_do) > 300:
        raise Loi('Lý do dài quá 300 ký tự, hãy viết ngắn lại')
    with N.ghi() as d:
        _chan(t)
        S.ghi_khong_tinh(d, t, n, ly_do, x.user['id'], bo)
    nen.nhat_ky(x.user['id'], 'Bỏ ghi không tính lương' if bo else 'Ghi không tính lương', f"{n['ten']}, tháng {BC._thang_vn(t)}" + ('' if bo else f'. Lý do: {ly_do}'))


# ---------- Mức đóng, mức thuế ----------
@route('GET', '/tt/api/ns/luong/quy-dinh', vai=XEM)
def xem_quy_dinh(x):
    t = N.thang(x.q.get('thang') or N.nay()[:7])
    return {'thang': t, 'qd': {k: v for k, v in quy_dinh(t).items() if k != LL.LE_TRUNG_NGHI}, 'bac': [[tren, round(ts * 100)] for tren, ts in BAC_THUE], 'sua': x.la('chu', *LAP), 'le_nghi': LL.trang_thai(QUY_DINH[0][0])}


@route('POST', '/tt/api/ns/luong/le-nghi', vai=LAP)
def xac_nhan_le_nghi(x):
    """{xac_nhan: true | false, tu}: làm thêm ngày lễ trùng ngày nghỉ tuần tính theo mức ngày lễ từ tháng tu, trống là tháng đang chạy. Tháng đã duyệt lương giữ nguyên."""
    co = x.body.get('xac_nhan')
    if not isinstance(co, bool):
        raise Loi('Chọn xác nhận hoặc bỏ xác nhận')
    tu = LL.dat(x.user['id'], co, QUY_DINH[0][0], N.thang(x.body['tu']) if co and x.body.get('tu') else '')
    if not tu:
        return {'doi': 0}
    nen.nhat_ky(x.user['id'], ('Xác nhận' if co else 'Bỏ xác nhận') + ' mức làm thêm ngày lễ trùng ngày nghỉ', f"{'Tính theo mức ngày lễ' if co else 'Trở lại mức ngày nghỉ'} từ tháng {BC._thang_vn(tu)}")
    return {'doi': 1, 'tu': tu}


@route('POST', '/tt/api/ns/luong/quy-dinh', vai=LAP)
def luu_quy_dinh(x):
    t, v = N.thang(x.body.get('thang')), x.body.get('qd')
    if not isinstance(v, dict) or set(v) - set(QUY_DINH[0][1]):
        raise Loi('Mức đóng chưa đúng')
    for k, s in v.items():
        if isinstance(s, bool) or not isinstance(s, (int, float)) or s != s or not 0 <= s <= (100 if k in PHAN_TRAM else TOI_DA):
            raise Loi('Có ô chưa đúng, hãy xem lại')
        if k.startswith('tl_') and not {'tl_thuong': 150, 'tl_nghi': 200, 'tl_le': 300}[k] <= s <= 1000:
            raise Loi('Tiền làm thêm giờ theo luật ít nhất 150% ngày thường, 200% ngày nghỉ, 300% ngày lễ')
    with N.ghi() as d:
        r = d.execute('SELECT MAX(thang) FROM luong_chot WHERE thang>=?', (t,)).fetchone()[0]
        if r:
            raise Loi(f'Lương tháng {BC._thang_vn(r)} đã chốt nên phải áp dụng từ tháng sau đó')
        nay = quy_dinh(t)
        doi = {k: s for k, s in v.items() if s != nay[k]}
        if not doi:
            return {'doi': 0}
        cu = d.execute('SELECT du_lieu FROM quy_dinh_luong WHERE tu=?', (t,)).fetchone()
        d.execute('INSERT OR REPLACE INTO quy_dinh_luong VALUES(?,?,?,?)', (t, json.dumps((json.loads(cu[0]) if cu else {}) | doi), x.user['id'], N.gio().isoformat()))
    nen.nhat_ky(x.user['id'], 'Đổi mức đóng, mức thuế', f'Áp dụng từ tháng {BC._thang_vn(t)}: ' + ', '.join(f'{k} {nay[k]:g} thành {s:g}' for k, s in doi.items()))
    return {'doi': len(doi)}


# ---------- Trình, duyệt, trả lương ----------
def _san_sang(x, t):
    """Gọi trong ghi(). body.tong, body.dau là tổng thực lĩnh và dấu của bảng người bấm đang nhìn thấy; lệch là có người vừa sửa, phải xem lại.
    Trả (các dòng, tổng thực lĩnh, người ghi không tính lương)."""
    if _chot(t):
        raise Loi(f'Lương tháng {BC._thang_vn(t)} đã duyệt rồi', 409)
    ds, _, cong_chot = bang(t, het=True)
    if not cong_chot:
        raise Loi(f'Chốt công tháng {BC._thang_vn(t)} trước đã')
    chan = [f"{r['nv']['ten']}: {v}" for r in ds for v in r['chan']]
    if chan or not ds:
        raise Loi('Còn việc chưa xong. ' + '. '.join(chan[:3]))
    tong = _tong(ds)['thuc_linh']
    bo_qua = S.khong_tinh(t)
    if x.body.get('tong') != tong or x.body.get('dau') is not None and x.body['dau'] != LL.dau_bang(S.de_so(ds, bo_qua)):
        raise Loi('Bảng lương vừa có thay đổi. Tải lại trang, xem lại rồi bấm', 409)
    return ds, tong, bo_qua


@route('POST', '/tt/api/ns/luong/trinh', vai=LAP)
def trinh(x):
    t = N.thang(x.body.get('thang'))
    with N.ghi() as d:
        ds, tong, bo_qua = _san_sang(x, t)
        d.execute('INSERT OR REPLACE INTO luong_trinh(thang,luc,boi,tong,dau) VALUES(?,?,?,?,?)', (t, N.gio().isoformat(), x.user['id'], tong, json.dumps(LL.dau_nguoi(S.de_so(ds, bo_qua)))))
    nen.nhat_ky(x.user['id'], 'Trình bảng lương', f'Tháng {BC._thang_vn(t)}')
    thong_bao.bao('luong_cho', set(thong_bao.vai('lanh_dao') or thong_bao.vai('chu')) - {x.user['id']}, f'Bảng lương tháng {BC._thang_vn(t)} chờ bạn duyệt', f"{x.user['ten']} vừa trình.", f'bang-luong?thang={t}', 'Mở bảng lương', 'Nhân sự')


@route('POST', '/tt/api/ns/luong/tra-lai', vai=DUYET)
def tra_lai(x):
    t, ly_do = N.thang(x.body.get('thang')), nen.chuoi(x.body.get('ly_do'), 300)
    if len(ly_do) < 3:
        raise Loi('Ghi lý do để Kế toán biết cần sửa gì')
    with N.ghi() as d:
        boi = (d.execute('SELECT boi FROM luong_trinh WHERE thang=?', (t,)).fetchone() or [None])[0]
        if not d.execute("UPDATE luong_trinh SET tra_lai=? WHERE thang=? AND tra_lai=''", (ly_do, t)).rowcount:
            raise Loi('Tháng này không có bảng lương đang chờ duyệt', 409)
    nen.nhat_ky(x.user['id'], 'Trả lại bảng lương', f'Tháng {BC._thang_vn(t)}')
    thong_bao.xong(thong_bao.vai(*DUYET, 'chu'), 'luong_cho')
    thong_bao.bao('luong_cho', [boi], f'Bảng lương tháng {BC._thang_vn(t)} bị trả lại', f'Lý do: {ly_do}', f'bang-luong?thang={t}', 'Mở bảng lương', 'Nhân sự')


@route('POST', '/tt/api/ns/luong/chot', vai=DUYET)
def chot(x):
    """Giám đốc duyệt bản Kế toán đã trình. Chủ hệ thống duyệt thẳng được."""
    t = N.thang(x.body.get('thang'))
    with N.ghi() as d:
        ds, _, bo_qua = _san_sang(x, t)
        r = _trinh(t, ds, bo_qua)
        if (not r or r['tra_lai'] or r['lech']) and not x.la('chu'):
            raise Loi('Kế toán chưa trình bảng lương này, hoặc đã sửa sau khi trình')
        d.execute('DELETE FROM luong_trinh WHERE thang=?', (t,))
        d.execute('INSERT INTO luong_chot(thang,luc,boi,du_lieu) VALUES(?,?,?,?)', (t, N.gio().isoformat(), x.user['id'], json.dumps({'nv': ds, 'qd': quy_dinh(t), 'khong_tinh': bo_qua}, ensure_ascii=False, separators=(',', ':'))))
    nen.nhat_ky(x.user['id'], 'Duyệt bảng lương', f'Tháng {BC._thang_vn(t)}, {len(ds)} người')
    thong_bao.xong(thong_bao.vai(*DUYET, *LAP, 'chu'), 'luong_cho')
    ids = [r['nv']['id'] for r in ds]
    tk = [r[0] for r in N.db().execute(f"SELECT tai_khoan_id FROM nhan_vien WHERE tai_khoan_id IS NOT NULL AND id IN({','.join('?' * len(ids))})", ids)]
    thong_bao.bao('phieu_luong', tk, f'Có phiếu lương tháng {BC._thang_vn(t)}', 'Mở ra xem chi tiết công, thưởng và các khoản trừ.', f'phieu-luong?thang={t}', 'Xem phiếu lương', 'Nhân sự')
    return {'nguoi': len(ds)}


@route('POST', '/tt/api/ns/luong/mo-chot', vai=DUYET)
def mo_chot(x):
    t, ly_do = N.thang(x.body.get('thang')), nen.chuoi(x.body.get('ly_do'), 300)
    if len(ly_do) < 3:
        raise Loi('Ghi lý do mở lại')
    with N.ghi() as d:
        r = one(d.execute('SELECT * FROM luong_chot WHERE thang=?', (t,)))
        if not r:
            raise Loi(f'Lương tháng {BC._thang_vn(t)} chưa duyệt', 409)
        nen.chen(d, 'luong_chot_cu', r | {'mo_luc': N.gio().isoformat(), 'mo_boi': x.user['id'], 'ly_do': ly_do})
        d.execute('DELETE FROM luong_chot WHERE thang=?', (t,))
    nen.nhat_ky(x.user['id'], 'Mở lại bảng lương', f'Tháng {BC._thang_vn(t)}. Lý do: {ly_do}')


@route('POST', '/tt/api/ns/luong/tra', vai=LAP)
def da_tra(x):
    """Ghi ngày đã trả lương. ngay trống = bỏ đánh dấu. Phần mềm không chuyển tiền."""
    t, ngay = N.thang(x.body.get('thang')), N.ngay(x.body.get('ngay'), 'Ngày trả', True)
    if ngay > N.nay():
        raise Loi('Ngày trả không được ở tương lai')
    with N.ghi() as d:
        if not d.execute('UPDATE luong_chot SET tra=? WHERE thang=?', (ngay, t)).rowcount:
            raise Loi('Bảng lương được duyệt rồi mới ghi ngày trả', 409)
    nen.nhat_ky(x.user['id'], 'Ghi ngày trả lương', f'Tháng {BC._thang_vn(t)}: ' + (BC._ngay_vn(ngay) if ngay else 'bỏ đánh dấu'))


# ---------- Phiếu lương của tôi ----------
@route('GET', '/tt/api/ns/luong/toi')
def cua_toi(x):
    """Chỉ phiếu của chính mình, chỉ tháng đã chốt."""
    n = N.cua(x.user)
    if not n:
        raise Loi('Tài khoản của bạn chưa có hồ sơ nhân viên', 404)
    co = {}
    for r in N.db().execute('SELECT thang,tra,du_lieu FROM luong_chot ORDER BY thang DESC LIMIT 24'):
        dl = json.loads(r['du_lieu'])
        d = next((i for i in dl['nv'] if i['nv']['id'] == n['id']), None)
        if d:
            co[r['thang']] = {'thang': r['thang'], 'tra': r['tra'], 'dong': {'nv': d['nv'], 'k': d['k']}, 'qd': dl['qd']}
    t = N.thang(x.q['thang']) if x.q.get('thang') else next(iter(co), '')
    if t and t not in co and co:
        raise Loi('Chưa có phiếu lương tháng này', 404)
    return {'thang': [{'thang': i, 'thuc_linh': v['dong']['k']['thuc_linh'], 'tra': v['tra']} for i, v in co.items()], 'phieu': co.get(t)}


# ---------- Excel ----------
def _ten_phong(id_):
    p = one(N.db().execute('SELECT ten FROM phong WHERE id=?', (id_,)))
    if not p:
        raise Loi('Không tìm thấy phòng này', 404)
    return p['ten']


@route('GET', '/tt/api/ns/luong/excel', vai=XEM)
def excel(x):
    t = N.thang(x.q.get('thang') or N.nay()[:7])
    phong = BC._loc(x)
    ten_phong = _ten_phong(phong) if phong else ''
    ds, c, _ = bang(t)
    ds = [r for r in ds if not phong or r['nv']['phong_id'] == phong]  # đúng những người đang hiện trên màn
    cot = [('Mã', 9), ('Họ tên', 24), ('Phòng', 13), ('Lương tháng', 14), ('Công chuẩn cả tháng', 20), ('Công hưởng lương', 17), ('Lương theo công', 16), ('Phụ cấp', 13), ('Làm thêm', 13), ('Hoa hồng', 13), ('Thưởng, cộng khác', 17), ('Tổng thu nhập', 15),
           ('Thu nhập chịu thuế', 18), ('BHXH 8%', 12), ('BHYT 1,5%', 12), ('BHTN 1%', 12), ('Giảm trừ gia cảnh', 17), ('Thu nhập tính thuế', 18), ('Thuế TNCN', 12), ('Tạm ứng', 12), ('Trừ khác', 12), ('Thực lĩnh', 15), ('Công ty đóng BH, công đoàn', 26), ('Tổng chi phí', 15), ('Ghi chú', 50), ('Kiêm nhiệm', 30)]
    qd = c['du_lieu']['qd'] if c else quy_dinh(t)
    ten = {'BHXH 8%': f"BHXH {qd['xh']:g}%", 'BHYT 1,5%': f"BHYT {qd['yt']:g}%".replace('.', ','), 'BHTN 1%': f"BHTN {qd['tn']:g}%"}
    dong, tong = [[ten.get(i, i) for i, _ in cot]], ['', 'Tổng cộng', ''] + [0] * 21 + ['', '']
    for r in ds:
        k = r['k']
        if not k:
            dong.append([r['nv']['ma'], r['nv']['ten'], r['nv']['phong'], *[''] * 21, '. '.join(r['chan']), N.chu_kiem(r['nv'])])
            continue
        hh = sum(i['tien'] for i in k['khoan'] if i['loai'] == 'hoa_hong')
        so = [k['luong'][-1]['luong'] if k['luong'] else 0, k['chuan'], k['cong'], k['t_luong'], k['t_pc'], k['t_them'], hh, k['t_khoan'] - hh, k['tong'], k['chiu'], k['bh']['xh'], k['bh']['yt'], k['bh']['tn'], k['giam']['ban_than'] + k['giam']['npt'], k['tinh_thue'], k['thue'], k['tam_ung'], k['tru'],
              k['thuc_linh'], k['bh']['dn'] + k['bh']['kpcd'], k['chi_phi']]
        dong.append([r['nv']['ma'], r['nv']['ten'], r['nv']['phong'], *so, '. '.join(r['chan'] + r['canh_bao']), N.chu_kiem(r['nv'])])
        for i, v in enumerate(so):
            tong[3 + i] += v
    for r in _bo_qua(t, c):
        if not phong or r.get('phong_id') == phong:
            dong.append([r.get('ma', ''), r['ten'], r.get('phong', ''), *[''] * 21, f"Không tính lương tháng này: {r['ly_do']}" + (f" ({r['boi']} ghi)" if r['boi'] else ''), r.get('kiem', '')])
    if len(dong) > 1:
        dong.append(tong)
    tep = N.xlsx(f'Bảng lương {t[5:]}-{t[:4]}' + (f', phòng {ten_phong}' if phong else '') + ('' if c else ' (tạm tính)'), dong, [w for _, w in cot])
    BC.ghi_tai(x, 'Tải bảng lương', t, phong, len(ds), '' if c else ' (tạm tính)')
    return tep
