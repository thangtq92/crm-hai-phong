"""API hồ sơ dự án Dịch vụ: Master Context, gói, kênh, mục tiêu. Luật ở dv_mc.py, dv_ho_so.py, dv_dich.py.

Cả đội đọc được hồ sơ vì đây là hiểu biết chung. Điểm mù, lời đánh giá kênh, số bài và chiến dịch cả dự án chỉ trả cho người xem cả dự án."""
from . import dv_dich as dich
from . import dv_ho_so as hs
from . import dv_ht as ht
from . import dv_mc as mc
from . import dv_mc_nap as nap
from . import dv_mkt as M
from .core import route


def _kem(x, d, mu):
    """Phần chung của mọi tab: số trên tab, điểm mù (đỏ lên trước), quyền sửa."""
    return d | {'tab': hs.tab(x.db), 'mu': sorted(mu(x.db), key=lambda m: m['muc'] != 'do') if x.co('xem_het') else [], 'sua': x.co('hs_sua'), 'chia': x.co('dt_moi')}


# ---------- Master Context ----------
@route('GET', '/api/dv/mc', quyen='ho-so-da')
def ds_mc(x):
    """→ {ds [14 phần: id, ten, hoi, bat, nd, tt, nguon, giu_id, chot_*, ra_lai, pb, chot_cu, qua_ra, chia, updated], so, tri {cam, dung, cho}, chot, ...chung}"""
    d = mc.ds(x.db)
    return _kem(x, {'ds': d, 'so': mc.dem(d), 'tri': mc.tri(x.db), 'chot': x.co('hs_chot')}, mc.diem_mu)


@route('GET', '/api/dv/mc/mot', quyen='ho-so-da')
def mot_mc(x):
    """?id=khóa phần → một phần, kèm ban [{pb, tt, nguon, ly_do, boi, luc}], lich_su, khach [tên người phía khách], khach_chot [{id, ten, vai}: người phía khách chọn được khi chốt], tu_chot {duoc, mot_minh, ai [mã người chốt được]}"""
    r = mc.mot(x.db, x.q.get('id'))
    return r | {'tu_chot': mc.tu_chot(x.db, r['boi'], x.user['id']), 'khach_chot': mc.khach_chot(x.db) if x.co('hs_chot') else [], 'sua': x.co('hs_sua'), 'chot': x.co('hs_chot'), 'duoc_chia': x.co('dt_moi'), 'khach': [d['ten'] for d in ht.ds_dt(x.db)] if x.co('hs_chot') else []}


@route('GET', '/api/dv/mc/khac', quyen='ho-so-da')
def khac(x):
    """?id=khóa phần &a= &b= hai số bản → {a, b, doan [[-1|0|1, chữ]], nd_cu, nguon [cũ, mới]}"""
    return mc.khac(x.db, x.q.get('id'), x.q.get('a'), x.q.get('b'))


@route('GET', '/api/dv/mc/ai', quyen='ho-so-da')
def ai(x):
    """?phan=dn,khach (trống là mọi phần) → {chu}: ngữ cảnh sẵn để dán vào lệnh cho AI. CRM không gửi đi đâu."""
    return {'chu': mc.cho_ai(x.db, x.q.get('phan'))}


@route('POST', '/api/dv/mc', quyen='hs_sua')
def luu_mc(x):
    return M.mot_lan(x, 'mc', lambda: {'id': mc.luu(x, x.body)})


@route('POST', '/api/dv/mc/nap/xem', quyen='hs_sua')
def xem_nap(x):
    """{chu: cả tài liệu} → {ds [{id, ten, nd, nguon, pb, viec: moi|thay|giu|chot|hong|thieu, vi}]}. Chưa ghi gì."""
    return nap.xem(x.db, x.body)


@route('POST', '/api/dv/mc/nap', quyen='hs_sua')
def nap_mc(x):
    """{chu, chon {khóa phần: pb lúc xem}, ma_gui} → {so}"""
    return M.mot_lan(x, 'mc_nap', lambda: nap.nhap(x, x.body))


@route('POST', '/api/dv/mc/chot', quyen='hs_chot')
def chot(x):
    mc.chot(x, x.body)


@route('POST', '/api/dv/mc/loi', quyen='hs_sua')
def loi_mc(x):
    mc.ghi_chu(x, x.body)


# ---------- Gói ----------
@route('GET', '/api/dv/goi', quyen='ho-so-da')
def ds_goi(x):
    """?q= &tt=0..2|thieu &mo_hinh= &trang= &moi_trang= → {ds, tong, trang, moi, so {het, ban, soan, ngung, thieu}, ...chung}. Mỗi gói có du, can, thieu [], nen []"""
    return _kem(x, hs.ds_goi(x), hs.mu_goi)


@route('GET', '/api/dv/goi/mot', quyen='ho-so-da')
def mot_goi(x):
    return hs.mot_goi(x) | {'sua': x.co('hs_sua'), 'duoc_chia': x.co('dt_moi')}


@route('POST', '/api/dv/goi', quyen='hs_sua')
def luu_goi(x):
    return M.mot_lan(x, 'goi', lambda: {'id': hs.luu_goi(x, x.body)})


@route('POST', '/api/dv/goi/loi', quyen='hs_sua')
def loi_goi(x):
    M.loi_ghi(x, 'goi', M.lay(x.db, 'goi', x.body.get('id'))['id'])


@route('POST', '/api/dv/goi/bo', quyen='hs_sua')
def bo_goi(x):
    M.bo(x, 'goi')


# ---------- Kênh ----------
@route('GET', '/api/dv/kenh', quyen='ho-so-da')
def ds_kenh(x):
    """?q= &tt=0..3|tk|giu &mo_hinh= &chang= &trang= &moi_trang= → {ds, tong, trang, moi, so {het, chay, cb, tk, giu}, luoi [{id, ten, mo_hinh, chang, tt}], ...chung}. bai, cd: số 30 ngày qua, null là không đếm được"""
    return _kem(x, hs.ds_kenh(x), hs.mu_kenh)


@route('GET', '/api/dv/kenh/mot', quyen='ho-so-da')
def mot_kenh(x):
    return hs.mot_kenh(x) | {'sua': x.co('hs_sua'), 'duoc_chia': x.co('dt_moi')}


@route('GET', '/api/dv/kenh/chon', quyen='hs_sua')
def chon_kenh(x):
    """Danh sách để chọn khi thêm, sửa kênh: người phía khách, đơn vị thuê ngoài."""
    return {'dt': [{'id': d['id'], 'ten': d['ten']} for d in ht.ds_dt(x.db)], 'ag': hs.ds_ag(x.db)}


@route('POST', '/api/dv/kenh', quyen='hs_sua')
def luu_kenh(x):
    return M.mot_lan(x, 'kenh', lambda: {'id': hs.luu_kenh(x, x.body)})


@route('POST', '/api/dv/kenh/loi', quyen='hs_sua')
def loi_kenh(x):
    M.loi_ghi(x, 'kenh', M.lay(x.db, 'kenh', x.body.get('id'))['id'])


@route('POST', '/api/dv/kenh/bo', quyen='hs_sua')
def bo_kenh(x):
    M.bo(x, 'kenh')


# ---------- Mục tiêu ----------
@route('GET', '/api/dv/dich', quyen='ho-so-da')
def ds_dich(x):
    """?q= &tt=dai|ngan|cham|roi|chua &trang= &moi_trang= → {ds, tong, trang, moi, cay, so, ...chung}. cay=true: dòng xếp theo cây, bac là độ sâu, phân trang theo mục tiêu gốc"""
    return _kem(x, dich.ds(x), dich.diem_mu)


@route('GET', '/api/dv/dich/mot', quyen='ho-so-da')
def mot_dich(x):
    return dich.mot(x) | {'sua': x.co('hs_sua'), 'duoc_chia': x.co('dt_moi')}


@route('GET', '/api/dv/dich/chon', quyen='hs_sua')
def chon_dich(x):
    """Danh sách để chọn: mục tiêu lớn hơn, hồ sơ chỉ số."""
    return {'cha': dich.cha_duoc(x.db), 'cs': dich.ds_cs(x.db)}


@route('POST', '/api/dv/dich', quyen='hs_sua')
def luu_dich(x):
    return M.mot_lan(x, 'dich', lambda: {'id': dich.luu(x, x.body)})


@route('POST', '/api/dv/dich/so', quyen='ho-so-da')
def so_dich(x):
    """{id, nay_so, nay_luc}: người chịu trách nhiệm tự ghi số hiện tại, không cần quyền sửa hồ sơ."""
    dich.ghi_so(x, x.body)


@route('POST', '/api/dv/dich/loi', quyen='hs_sua')
def loi_dich(x):
    M.loi_ghi(x, 'dich', M.lay(x.db, 'dich', x.body.get('id'))['id'])


@route('POST', '/api/dv/dich/bo', quyen='hs_sua')
def bo_dich(x):
    dich.bo(x)


# ---------- Chung ----------
@route('POST', '/api/dv/hs/chia', quyen='dt_moi')
def chia(x):
    """{loai: mc|goi|kenh|dich, id, chia: 0|1}"""
    hs.chia(x, x.body)
