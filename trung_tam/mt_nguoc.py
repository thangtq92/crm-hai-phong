"""Tính ngược: muốn đạt đích này thì cần bao nhiêu đơn, bao nhiêu khách, bao nhiêu tiền quảng cáo, dựa trên số thật 90 ngày qua của chính dự án đó.
Chỉ có một công thức, ở đây; trình duyệt chỉ gửi các mức thử lên. Số nào dự án chưa có thì để None và ghi tên vào `thieu`, không đoán.

Bán lẻ: doanh số = khách mới x tỷ lệ chốt x (1 - tỷ lệ hoàn) x giá đơn mới  +  đơn khách cũ x giá đơn khách cũ.
Tỷ lệ chốt tính trên đơn chốt được, trước khi hoàn, để thanh hoàn và thanh chốt không trừ hai lần."""
import json
import math

from . import mt_duyet, mt_nhip, mt_so, nen, toan_canh
from . import muc_tieu as T
from . import ns_nen as N
from .nen import Loi, route, so_nguyen

NGAY, IT_MAU = 90, 20  # lấy 90 ngày gần nhất; dưới 20 đơn hay 20 khách thì tỷ lệ chưa đáng tin
# khóa: (tên, đơn vị). Tiền của một đơn, một khách tính bằng đồng
CHINH = {'ty_cu': ('Doanh số từ khách mua lại', '%'), 'gia_moi': ('Giá trị một đơn khách mới', 'đ'), 'gia_cu': ('Giá trị một đơn khách cũ', 'đ'), 'chot': ('Khách mới thành đơn', '%'),
         'hoan': ('Đơn hoàn, hủy', '%'), 'cp_khach': ('Tiền quảng cáo cho một khách mới', 'đ'),
         'nt_tuan': ('Hạng mục nghiệm thu mỗi tuần', 'hạng mục'), 'lan_dau': ('Duyệt ngay lần đầu', '%'), 'nguoi': ('Người đang làm', 'người')}
BAN_LE, DICH_VU = ('ty_cu', 'gia_moi', 'gia_cu', 'chot', 'hoan', 'cp_khach'), ('nt_tuan', 'lan_dau', 'nguoi')


def _chia(a, b, nhan=1, le=2):
    return None if a is None or not b else round(a * nhan / b, le)


# ---------- Số thật ----------
def _khach_moi(ma, tu, den):
    r = nen.db().execute("SELECT SUM(s.gia_tri),MIN(s.ngay) FROM so_ngay s JOIN du_an d ON d.id=s.du_an_id WHERE d.ma=? AND s.khoa='khach_moi' AND s.ngay BETWEEN ? AND ?", (ma, tu, den)).fetchone()
    return r[0], r[1] or tu


def _ban_le(ma, k, tu, den):
    """Các mức của một dự án bán lẻ trong kỳ, từ đúng số ở Tổng quan 360."""
    n, ads = k['nay'], k['nay'].get('ads') or {}
    dem = n.get('don_dem') if n.get('don_dem') is not None else n.get('don')
    cu, tien_cu = n.get('don_cu'), n.get('tien_cu')
    moi = None if dem is None or cu is None else max(0, dem - cu)
    hoan = toan_canh._hong(n)[0]
    chot_duoc = None if moi is None else moi / (1 - (hoan or 0) / 100) if (hoan or 0) < 100 else None
    khach, dau = _khach_moi(ma, tu, den)
    ngay = mt_nhip.so_ngay(max(tu, dau), den) if khach else mt_nhip.so_ngay(tu, den)
    tien, du = n.get('tien'), (dem or 0) >= IT_MAU
    return {'ty_cu': _chia(tien_cu, tien, 100, 1) if du else None, 'gia_moi': _chia(None if tien_cu is None or tien is None else max(0, tien - tien_cu), moi, 1, 0), 'gia_cu': _chia(tien_cu, cu, 1, 0),
            'chot': min(100, _chia(chot_duoc, khach, 100, 1)) if khach and khach >= IT_MAU and chot_duoc is not None else None, 'hoan': None if hoan is None else round(hoan, 1), 'cp_khach': _chia(ads.get('chi'), khach, 1, 0),
            'ads_ty': _chia(ads.get('chi'), tien, 100, 1), 'gia_don': _chia(tien, n.get('don'), 1, 0), 'tien': tien, 'don': dem, 'don_cu': cu, 'don_moi': moi, 'khach': khach, 'chi': ads.get('chi'), 'ngay': ngay}


def _dich_vu(k, tu, den):
    d = (k.get('dich_vu') or {}).get('ky')
    if not d:
        return {'ngay': NGAY}
    ngay = mt_nhip.so_ngay(tu, den)
    return {'nt_tuan': round(d['nghiem_thu'] * 7 / ngay, 1), 'lan_dau': _chia(d['lan_dau'], d['nghiem_thu'], 100, 0) if d['nghiem_thu'] >= 5 else None, 'nguoi': d['nguoi'] or None, 'con': d['con'],
            'dung_han': _chia(d['dung_han'], d['den_han'], 100, 0), 'nghiem_thu': d['nghiem_thu'], 'ngay': ngay}


def he_so(ma, tu=None, den=None):
    """(các mức của dự án trong kỳ, câu báo khi chưa đọc được). Mặc định 90 ngày tới hết hôm qua. toan_canh giữ sẵn kết quả nên kéo thanh trượt không hỏi lại dự án."""
    qua = mt_nhip.cong(N.nay(), -1)
    tu, den = tu or mt_nhip.cong(qua, 1 - NGAY), den or qua
    dv = not mt_so.cac_du_an(ma)
    k = toan_canh._hoi_het([ma], tu, den, [])[ma]
    if isinstance(k, str):
        return {}, k
    return (_dich_vu(k, tu, den) if dv else _ban_le(ma, k, tu, den)), ''


# ---------- Công thức ----------
def _tron(v):
    return None if v is None else math.ceil(round(v, 6))


def tinh_ban_le(h, dich, ngay):
    """dich: triệu. Trả các bước từ doanh số xuống từng ngày. Thiếu mức nào thì những bước cần mức đó là None."""
    tien = dich * 1e6
    cu = None if h.get('ty_cu') is None else tien * h['ty_cu'] / 100
    moi = None if cu is None else tien - cu
    don_cu = 0 if cu == 0 else _chia(cu, h.get('gia_cu'), 1, 6)
    don_moi = 0 if moi == 0 else _chia(moi, h.get('gia_moi'), 1, 6)
    con = None if h.get('hoan') is None or h['hoan'] >= 100 else 1 - h['hoan'] / 100
    chot = None if don_moi is None or not con else don_moi / con
    khach = None if chot is None else _chia(chot, h.get('chot'), 100, 6)
    chi = None if khach is None or h.get('cp_khach') is None else khach * h['cp_khach']
    don = None if don_moi is None or don_cu is None else don_moi + don_cu
    b = {'tien_cu': cu and round(cu / 1e6, 1), 'tien_moi': moi and round(moi / 1e6, 1), 'don_cu': _tron(don_cu), 'don_moi': _tron(don_moi), 'don': _tron(don), 'chot': _tron(None if chot is None or don_cu is None else chot + don_cu / con),
         'khach': _tron(khach), 'chi': None if chi is None else round(chi / 1e6, 1), 'ads_ty': None if chi is None else round(chi * 100 / tien, 1)}
    ngay = max(1, ngay)
    b['ngay'] = {'tien': round(dich / ngay, 2), 'don': _chia(don, ngay, 1, 1), 'khach': _chia(khach, ngay, 1, 1), 'chi': None if chi is None else round(chi / 1e6 / ngay, 2)}
    return b


def tinh_dich_vu(h, dich, ngay):
    """dich: số hạng mục cần nghiệm thu trong kỳ."""
    tuan = max(1, ngay / 7)
    gui = _chia(dich, h.get('lan_dau'), 100, 6)
    return {'gui': _tron(gui), 'tuan': round(dich / tuan, 1), 'moi_nguoi': None if gui is None or not h.get('nguoi') else round(gui / tuan / h['nguoi'], 1), 'gap': _chia(dich / tuan, h.get('nt_tuan'), 1, 1)}


def _muc_thu(b, that, khoa):
    """Mức người dùng đang thử đè lên số thật."""
    thu = b.get('thu') or {}
    if not isinstance(thu, dict) or any(k not in CHINH or type(v) not in (int, float) or not 0 <= v <= (100 if CHINH[k][1] == '%' else 1e12) for k, v in thu.items()):
        raise Loi('Mức đang thử chưa đúng')
    return {k: thu.get(k, that.get(k)) for k in khoa}


@route('POST', '/tt/api/muc-tieu/tinh')
def tinh(x):
    """{ma, quy, dich, thu?: {mức: số}}: tính ngược từ đích. dich: triệu (bán lẻ) hoặc số hạng mục (dịch vụ). Trả {loai, that, dung, thieu, buoc, cu, ngay, ten, loi}."""
    mt_duyet.can_dat(x)
    b, quy = x.body, mt_so.doc_ky(x.body.get('quy'))
    ma, dv = str(b.get('ma') or ''), None
    for la_dv in (False, True):
        if ma in {d['ma'] for d in T.du_an_dat(x, la_dv)[0]}:
            dv = la_dv
    if dv is None:
        raise Loi('Chọn một dự án bạn được xem số')
    dich = T.so(b.get('dich'), 'Đích')
    if not 0 < dich < 1e6:
        raise Loi('Đích phải lớn hơn 0 và dưới một nghìn tỷ')
    that, loi = he_so(ma)
    khoa = DICH_VU if dv else BAN_LE
    dung, (tu, den) = _muc_thu(b, that, khoa), mt_so.khoang(quy)
    con = mt_nhip.ngay_lam(max(tu, N.nay()), den, mt_nhip.ngay_le(tu, den)) or 1
    # Kỳ đang chạy thì chỉ còn phải làm phần còn thiếu trong những ngày còn lại
    da, chua = mt_so.tinh('hm_nt' if dv else 'doanh_so', ma, tu, min(den, N.nay())) if tu <= N.nay() else (0, '')
    loi = loi or chua  # chưa lấy được phần đã làm: da là None kèm lý do, các bước tính trên cả đích
    thieu = max(dich - (da or 0), 0)
    kq = (tinh_dich_vu if dv else tinh_ban_le)(dung, thieu or dich * 1e-9, con)
    return {'loai': 'dich_vu' if dv else 'ban_le', 'that': that, 'dung': dung, 'thieu': [k for k in khoa if dung[k] is None], 'buoc': kq, 'da': da, 'con': con, 'du': not thieu, 'loi': loi,
            'ten': {k: CHINH[k] for k in khoa}, 'nhip': _nhip_cu(that, dv)}


def _nhip_cu(h, dv):
    """Mỗi ngày của 90 ngày qua, đặt cạnh số cần để thấy phải tăng mấy lần."""
    n = h.get('ngay') or NGAY
    return {'tuan': h.get('nt_tuan')} if dv else {'tien': _chia(h.get('tien'), n, 1e-6, 2), 'don': _chia(h.get('don'), n, 1, 1), 'khach': _chia(h.get('khach'), n, 1, 1), 'chi': _chia(h.get('chi'), n, 1e-6, 2)}


# ---------- Mắt xích nào hụt ----------
def soi_mat_xich(ke, that):
    """So từng mắt xích của kỳ này với mức đã định. ke, that: {khach_ngay, chot, gia_moi, hoan, cu_ngay, gia_cu}. Trả các dòng, dòng hụt nhiều nhất đứng đầu.
    lech: phần trăm so với mức định, đã đổi dấu cho hoàn (hoàn tăng là xấu)."""
    ten = {'khach_ngay': ('Khách mới mỗi ngày', 'khách'), 'chot': ('Khách mới thành đơn', '%'), 'gia_moi': ('Giá trị một đơn khách mới', 'đ'), 'hoan': ('Đơn hoàn, hủy', '%'), 'cu_ngay': ('Đơn khách cũ mỗi ngày', 'đơn'), 'gia_cu': ('Giá trị một đơn khách cũ', 'đ')}
    ds = []
    for k, (t, dv) in ten.items():
        a, b = ke.get(k), that.get(k)
        if a is None or b is None or not a and k != 'hoan':
            continue
        lech = ((100 - b) / (100 - a) - 1) * 100 if k == 'hoan' and a < 100 else (b / a - 1) * 100
        ds.append({'khoa': k, 'ten': t, 'dv': dv, 'ke': round(a, 1), 'that': round(b, 1), 'lech': round(lech)})
    return sorted(ds, key=lambda i: i['lech'])


def _ty(h):
    n = h.get('ngay') or 1
    return {'khach_ngay': _chia(h.get('khach'), n, 1, 2), 'chot': h.get('chot'), 'gia_moi': h.get('gia_moi'), 'hoan': h.get('hoan'), 'cu_ngay': _chia(h.get('don_cu'), n, 1, 2), 'gia_cu': h.get('gia_cu')}


def _ke(k):
    """Mức đã định lúc đặt mục tiêu; không có thì lấy 90 ngày trước kỳ này làm mốc. Trả (mức, 'dinh' | 'truoc', câu báo)."""
    tu, den = mt_so.khoang(k['quy'])
    g = json.loads(nen.db().execute('SELECT nguoc FROM muc_tieu WHERE id=?', (k['muc_tieu_id'],)).fetchone()[0] or '{}')
    if g and k['nguon'] == 'doanh_so':
        b, ngay = tinh_ban_le(g, k['dich'], mt_nhip.ngay_lam(tu, den, mt_nhip.ngay_le(tu, den))), mt_nhip.ngay_lam(tu, den, mt_nhip.ngay_le(tu, den)) or 1
        return {'khach_ngay': _chia(b['khach'], ngay), 'cu_ngay': _chia(b['don_cu'], ngay), **{i: g.get(i) for i in ('chot', 'gia_moi', 'hoan', 'gia_cu')}}, 'dinh', ''
    h, loi = he_so(k['ma'], mt_nhip.cong(tu, -NGAY), mt_nhip.cong(tu, -1))
    return _ty(h), 'truoc', loi


@route('GET', '/tt/api/muc-tieu/mat-xich')
def mat_xich(x):
    """?id= mã kết quả: chậm nằm ở mắt xích nào. Chỉ có ở kết quả bán hàng của một dự án bán lẻ, và chỉ cho người thấy số của dự án đó."""
    k = T.mot_kq(x.user, so_nguyen(x.q.get('id'), 'Kết quả'))
    if not T.xem_so(x.user)(k) or not k['ma']:
        raise Loi('Chỉ người của dự án xem được phần này', 403)
    if k['nguon'] not in ('doanh_so', 'don', 'khach_moi', 'tien_cu') or k['rieng']:
        raise Loi('Phần này chỉ có ở kết quả bán hàng của cả dự án')
    tu, den = mt_so.khoang(k['quy'])
    if N.nay() <= tu:
        raise Loi('Quý chưa bắt đầu nên chưa có gì để so')
    ke, moc, loi = _ke(k)
    that, loi2 = he_so(k['ma'], tu, min(den, mt_nhip.cong(N.nay(), -1)))
    return {'ds': soi_mat_xich(ke, _ty(that)), 'moc': moc, 'loi': loi or loi2, 'tu': tu}
