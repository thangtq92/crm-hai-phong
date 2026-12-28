"""Bộ chỉ số nên theo dõi của từng dự án: kết quả cuối, việc dẫn tới kết quả, và giới hạn giữ chất lượng.
CRM suy kiểu dự án từ số thật (giá đơn, phần doanh số khách cũ, tiền quảng cáo, hoàn), nói rõ vì sao; người đặt mục tiêu chọn lại hoặc sửa được. Không có tên dự án nào trong mã."""
import json

from . import mt_duyet, mt_nguoc, mt_so, nen
from . import muc_tieu as T
from .nen import Loi, chuoi, ghi, nhat_ky, route

# khóa: (tên, khi nào hợp, các chỉ số). giu: 1 không vượt quá, 2 không thấp hơn
KIEU = {
    'mua_lai': ('Khách mua đi mua lại', 'Hàng dùng hết lại mua, khách cũ mang về nhiều tiền', (('doanh_so', 0), ('tien_cu', 0), ('dung_hen', 0), ('hoan', 1))),
    'quang_cao': ('Bán nhờ quảng cáo', 'Khách mới liên tục, dễ hoàn, tiền quảng cáo lớn', (('doanh_so', 0), ('khach_moi', 0), ('hoan', 1), ('ads_ty', 1))),
    'lon': ('Đơn giá trị lớn', 'Khách cân nhắc lâu, mỗi đơn đều đáng theo sát', (('doanh_so', 0), ('khach_moi', 0), ('dung_hen', 0), ('hoan', 1))),
    'chung': ('Bán lẻ chung', 'Chưa đủ số để xếp kiểu, theo bốn số cơ bản', (('doanh_so', 0), ('khach_moi', 0), ('dung_hen', 0), ('hoan', 1))),
    'dich_vu': ('Làm dịch vụ cho khách', 'Giao đúng hạn, khách nghiệm thu, đạt chỉ số đã hứa', (('hm_nt', 0), ('hm_han', 0), ('kpi_dat', 0), ('hm_lan_dau', 2))),
}
GIA_LON, CU_NHIEU, ADS_NHIEU, HOAN_NHIEU = 5_000_000, 30, 20, 12  # đồng một đơn; phần trăm doanh số khách cũ; quảng cáo trên doanh số; hoàn
TOI_DA = 8


def suy(h, dv):
    """(kiểu, vì sao) từ các mức thật của dự án."""
    if dv:
        return 'dich_vu', 'Dự án làm cho khách hàng là công ty khác'
    if h.get('gia_don') and h['gia_don'] >= GIA_LON:
        return 'lon', f"Mỗi đơn trung bình {h['gia_don'] / 1e6:.1f} triệu".replace('.', ',')
    cu, ads, hoan = h.get('ty_cu'), h.get('ads_ty'), h.get('hoan')
    if cu is not None and cu >= CU_NHIEU:
        return 'mua_lai', f'{round(cu)}% doanh số đến từ khách mua lại'
    if ads is not None and ads >= ADS_NHIEU or hoan is not None and hoan >= HOAN_NHIEU:
        return 'quang_cao', ', '.join([f'Tiền quảng cáo bằng {round(ads)}% doanh số'] * (ads is not None and ads >= ADS_NHIEU) + [f'{round(hoan)}% đơn hoàn, hủy'] * (hoan is not None and hoan >= HOAN_NHIEU))
    return 'chung', 'Số 90 ngày qua chưa nghiêng về kiểu nào' if cu is not None else 'Chưa đủ số để xếp kiểu'


def _da_chon():
    r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='mt_bo'").fetchone()
    return json.loads(r[0]) if r else {}


def _bay(ds):
    kq = []
    for i in ds:
        n = mt_so.NGUON.get(i.get('nguon'))
        kq.append({'nguon': i.get('nguon', ''), 'ten': n[0] if n else i['ten'], 'dv': n[1] if n else i.get('dv', ''), 'giu': i['giu'], 'nhom': mt_so.NHOM.get(i.get('nguon'), 'dan') if n else 'giu' if i['giu'] else 'dan'})
    return kq


def cua(ma, h, dv):
    """Bộ chỉ số của một dự án: đã chọn tay thì theo đó, chưa thì CRM suy."""
    chon, (kieu, vi) = _da_chon().get(ma), suy(h, dv)
    if chon:
        return {'kieu': chon['kieu'], 'tay': True, 'vi': '', 'kq': _bay(chon['kq'])}
    return {'kieu': kieu, 'tay': False, 'vi': vi, 'kq': _bay([{'nguon': n, 'giu': g} for n, g in KIEU[kieu][2]])}


def _du_an(x, ma):
    """True nếu là dự án dịch vụ. Dự án người gọi không xem được số thì báo lỗi."""
    for dv in (False, True):
        if ma in {d['ma'] for d in T.du_an_dat(x, dv)[0]}:
            return dv
    raise Loi('Chọn một dự án bạn được xem số')


@route('GET', '/tt/api/muc-tieu/bo-so')
def xem(x):
    """?ma= : {ma, bo: {kieu, tay, vi, kq:[{nguon, ten, dv, giu, nhom}]}, kieu: [{k, ten, mo, kq}], that, loi, sua}. that: các mức 90 ngày qua, xem mt_nguoc."""
    mt_duyet.can_dat(x)
    ma = str(x.q.get('ma') or '')
    dv = _du_an(x, ma)
    h, loi = mt_nguoc.he_so(ma)
    return {'ma': ma, 'bo': cua(ma, h, dv), 'that': h, 'loi': loi, 'sua': x.la('chu', *T.DAT),
            'kieu': [{'k': k, 'ten': t, 'mo': m, 'kq': _bay([{'nguon': n, 'giu': g} for n, g in ds])} for k, (t, m, ds) in KIEU.items() if (k == 'dich_vu') == dv]}


def _doc(b, dv):
    kieu, ds = b.get('kieu'), b.get('kq')
    if not isinstance(kieu, str) or kieu not in KIEU or (kieu == 'dich_vu') != dv:
        raise Loi('Chọn kiểu dự án')
    if not isinstance(ds, list) or not 1 <= len(ds) <= TOI_DA or any(not isinstance(i, dict) for i in ds):
        raise Loi(f'Chọn từ 1 tới {TOI_DA} chỉ số')
    kq = []
    for i in ds:
        nguon, ten, giu = str(i.get('nguon') or ''), chuoi(i.get('ten'), 120), i.get('giu', 0)
        if nguon and (nguon not in mt_so.NGUON or (nguon in mt_so.DV) != dv) or not nguon and len(ten) < 3 or giu not in (0, 1, 2) or type(giu) is not int:
            raise Loi('Chỉ số chưa đúng, chọn lại')
        kq.append({'nguon': nguon, 'giu': giu} if nguon else {'ten': ten, 'dv': chuoi(i.get('dv'), 16), 'giu': giu})
    if len({i.get('nguon') or i['ten'].lower() for i in kq}) < len(kq):
        raise Loi('Có hai chỉ số trùng nhau')
    return {'kieu': kieu, 'kq': kq}


def _luu(ma, moi):
    with ghi() as d:
        het = _da_chon()
        het.pop(ma, None)
        if moi:
            het[ma] = moi
        d.execute("INSERT OR REPLACE INTO rieng VALUES('mt_bo',?)", (json.dumps(het, ensure_ascii=False),))


@route('POST', '/tt/api/muc-tieu/bo-so', vai=T.DAT)
def luu(x):
    """{ma, kieu, kq:[{nguon | ten, dv, giu}]} chọn bộ chỉ số cho dự án; {ma, kieu: ''} trả về để CRM tự suy."""
    ma = str(x.body.get('ma') or '')
    dv = _du_an(x, ma)
    _luu(ma, _doc(x.body, dv) if x.body.get('kieu') else None)
    nhat_ky(x.user['id'], 'Chọn bộ chỉ số mục tiêu', KIEU[x.body['kieu']][0] if x.body.get('kieu') else 'Để CRM tự chọn', ma)
    return {'bo': cua(ma, mt_nguoc.he_so(ma)[0], dv)}
