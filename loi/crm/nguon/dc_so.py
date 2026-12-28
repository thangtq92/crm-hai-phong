"""Đối chiếu POS, phần so: hai bản của một đơn khác nhau ở mục nào, mục nào lệch thật, mục nào khác nhưng đúng luật. Chỉ tính, không đọc CSDL, không gọi mạng.

Luật bên nào giữ số nào lấy từ chỗ đang ghi đơn, không đặt thêm: pancake._don_cu (POS Cake quyết), pk_gop.cap_nhat (đơn có sẵn giữ số CRM), pk_day.giu (đơn CRM đẩy sang)."""
from .. import du_an
from . import pancake as pc, pk_gop
from .dc_doc import CHUA_RO, che, cua, khoa_mon

LOAI = ('thieu_crm', 'thieu_pos', 'tien', 'tt', 'vd', 'mon', 'chua_sang', 'chua_doc')  # tính là lệch
KEM = ('cho', 'giu')  # nêu riêng, không tính là lệch: đang chờ đồng bộ; đơn có sẵn được giữ số của CRM (pk_gop)
THEM = ('phu', 'luat')  # cũng nêu riêng: khác người phụ trách, quảng cáo; khác nhưng đúng luật
RIENG = ('xoa', 'huy_khong_so', 'bo_qua', 'truoc_noi')
MUC = (('tien_hang', 'Tiền hàng', 'tien'), ('giam', 'Giảm giá', 'tien'), ('ship', 'Phí giao', 'tien'), ('tong', 'Tổng tiền đơn', 'tien'), ('tra_truoc', 'Khách trả trước', 'tien'), ('thu_ho', 'Tiền thu hộ', 'tien'),
       ('tt', 'Trạng thái', 'tt'), ('vd', 'Mã vận đơn', 'vd'),
       ('sl_mon', 'Tổng số món', 'mon'), ('ma_hang', 'Mã hàng', 'mon'), ('phan_loai', 'Màu, size', 'mon'), ('sl', 'Số lượng từng món', 'mon'), ('gia', 'Đơn giá', 'mon'), ('tra', 'Số món khách trả', 'mon'),
       ('nv', 'Người phụ trách', 'phu'), ('qc', 'Mã quảng cáo', 'phu'), ('ngay_tao', 'Ngày tạo đơn', 'phu'))
TEN_MUC, NHOM = {k: t for k, t, _ in MUC}, {k: g for k, _, g in MUC}
CHUA_SO = ('tên', 'số điện thoại', 'địa chỉ người nhận', 'ghi chú', 'đơn vị vận chuyển', 'cửa hàng')  # nói rõ trên màn, để không ai tưởng đã so
KHONG_TINH = (pc.HUY, pc.HOAN)


def muc_so():
    """Các mục dự án này so được. Dự án không khai màu, size thì không có mục đó."""
    return [m for m in MUC if m[0] != 'phan_loai' or du_an.D['bien_the']]


def ben_pos(n):
    return {k: n[k] for k in ('tt', 'tong', 'ship', 'ma_vd', 'so_mon', 'tien_hang', 'giam', 'tra_truoc', 'thu_ho')}


def ben_crm(o):
    biet = lambda v: v if v is not None and v >= 0 else None  # -1: đơn vào CRM trước khi CRM ghi mục này
    return dict(tt=o['status'], tong=o['total'], ship=o['ship'], ma_vd=o['ma_vd'], so_mon=o['so_luong'], tien_hang=o['subtotal'], giam=o['discount'], tra_truoc=biet(o['da_tra']), thu_ho=biet(o['cod']))


# ---------- Từng món ----------
def _gop(ds):
    kq = {}
    for m in ds:
        g = kq.setdefault(khoa_mon(m), dict(k=khoa_mon(m), ma=m.ma, ten=m.ten, mau=m.mau, size=m.size, tang=m.tang, sl=0, tien=0, tra=0, gia=set()))
        g['sl'] += m.sl
        g['tien'] += m.sl * m.gia
        g['tra'] += m.tra
        g['gia'].add(m.gia)
    return kq


def _ra(g):
    return g and dict(sl=g['sl'], gia=g['tien'] // g['sl'] if g['sl'] else 0, tra=g['tra'], loai=', '.join(x for x in (g['mau'], g['size']) if x), tang=g['tang'])


def so_mon(ds_pos, ds_crm):
    """So từng món của một đơn. Trả (các mục khác nhau, [dòng hai bên đặt cạnh nhau], còn món chưa ghép mã không).
    Món chưa ghép mã không vào don_dong của CRM nên không nói được là thiếu: chỉ so tổng số món, như pk_day._so_mon."""
    pos, crm = _gop(m for m in ds_pos if m.ma not in ('', pc.KHONG_THEO)), _gop(ds_crm)
    la = [m for m in ds_pos if m.ma in ('', pc.KHONG_THEO)]
    chua, khac, cap = any(not m.ma for m in la), set(), [(pos[k], crm[k]) for k in pos if k in crm]
    le_p, le_c = [g for k, g in pos.items() if k not in crm], [g for k, g in crm.items() if k not in pos]
    for giong in (lambda a, b: a[:3] == b[:3], lambda a, b: (a[0], a[3]) == (b[0], b[3])):  # cùng mã: chỉ khác quà tặng với hàng bán, rồi tới chỉ khác màu, size
        for a in list(le_p):
            b = next((x for x in le_c if giong(a['k'], x['k'])), None)
            if b:
                le_p.remove(a)
                le_c.remove(b)
                cap.append((a, b))
    dong, tach = [], any(m.tach for m in ds_pos) and sum(g['tien'] for g in pos.values()) == sum(g['tien'] for g in crm.values())
    for a, b in cap:
        o = [k for k, x in (('phan_loai', a['k'][1:3] != b['k'][1:3]), ('sl', a['sl'] != b['sl']), ('gia', a['tang'] != b['tang'] or not tach and (a['gia'] != b['gia'] if a['sl'] != b['sl'] else a['tien'] != b['tien'])), ('tra', b['tra'] < a['tra'])) if x]
        khac.update(o)
        dong.append(dict(ma=a['ma'], ten=a['ten'], pos=_ra(a), crm=_ra(b), khac=o, ghi='CRM ghi thêm hàng khách trả' if b['tra'] > a['tra'] else ''))
    for g, ben in (*((g, 'pos') for g in le_p), *((g, 'crm') for g in le_c)):
        o = [] if chua else ['ma_hang']
        khac.update(o)
        dong.append(dict(ma=g['ma'], ten=g['ten'], pos=_ra(g) if ben == 'pos' else None, crm=_ra(g) if ben == 'crm' else None, khac=o, ghi='Chưa so được vì đơn còn món chưa ghép mã' if chua else ''))
    dong += [dict(ma='', ten=m.ten, pos=_ra(next(iter(_gop([m]).values()))), crm=None, khac=[], ghi='CRM không theo dõi món này' if m.ma else 'Món chưa ghép mã với CRM') for m in la]
    return khac, sorted(dong, key=lambda d: not d['khac']), chua


def ban_theo_ma(n, o, ds_pos, ds_crm, ten):
    """{khóa mã hàng: (số bán ở POS Cake, số bán ở CRM)} của một đơn. Đơn hủy, hoàn không tính. Thêm tên hiện ra vào ten."""
    kq, tinh = {}, (n and n['tt'] not in KHONG_TINH, o and o['status'] not in KHONG_TINH)

    def them(k, chu, ben, sl):
        k = ten.setdefault(k, (k, *chu))[0]
        cu = kq.get(k, (0, 0))
        kq[k] = (cu[0] + sl, cu[1]) if ben == 0 else (cu[0], cu[1] + sl)
    du = max(o['so_luong'] - sum(m.sl for m in ds_crm), 0) if o else 0  # món chưa ghép mã chỉ nằm trong tổng số món của đơn CRM
    for m in ds_pos:
        la = m.ma in ('', pc.KHONG_THEO)
        k, chu = ((m.ma, m.ten, ''), (m.ten, '')) if la else (khoa_mon(m)[:3], (m.ten, ', '.join(x for x in (m.mau, m.size) if x)))
        if tinh[0]:
            them(k, chu, 0, m.sl)
        if la and tinh[1] and min(du, m.sl):
            them(k, chu, 1, min(du, m.sl))
        du -= min(du, m.sl) if la else 0
    if tinh[1]:
        for m in ds_crm:
            them(khoa_mon(m)[:3], (m.ten, ', '.join(x for x in (m.mau, m.size) if x)), 1, m.sl)
        if du:
            them(('', 'Món không rõ mã trong CRM', ''), ('Món không rõ mã trong CRM', ''), 1, du)
    return kq


# ---------- Một đơn ----------
def giu_so(n, o):
    """Các nhóm lệch mà CRM chủ ý giữ, với đơn có sẵn từ trước khi nối (xem pk_gop.cap_nhat): tiền, món; trạng thái khi đơn đã xong; mã vận đơn khi POS Cake để trống."""
    if o['nguon'] == pc.NGUON or not pk_gop.bat():
        return set()
    return {'tien', 'mon', 'phu', *(() if o['status'] in (pc.CHO, pc.DANG) and n['tt'] != pc.CHO else ('tt',)), *(() if n['ma_vd'] else ('vd',))}


def cac_muc(n, o, mon, uid):
    """(mục khác nhau, mục khác nhưng đúng luật, mục không so được). mon = kết quả so_mon. uid = nhân viên CRM ứng với người bán ở POS Cake, None nếu chưa nối."""
    a, b, khong = ben_pos(n), ben_crm(o), set()
    khac = {k for k in ('tt', 'tong', 'ship') if a[k] != b[k]} | {k for k, x in (('vd', a['ma_vd'] != b['ma_vd']), ('sl_mon', a['so_mon'] != b['so_mon'])) if x} | mon[0]
    for k in ('tien_hang', 'giam', 'tra_truoc', 'thu_ho'):
        if n['mo_tien'] or b[k] is None:  # POS Cake ghi các phần tiền không cộng khớp nhau: chỉ tổng là chắc
            khong.add(k)
        elif a[k] != b[k]:
            khac.add(k)
    if mon[2]:
        khong |= {'ma_hang', 'phan_loai'} - khac
    if not n['nv'] or uid is None:
        khong.add('nv')
    elif uid != o['user_id']:
        khac.add('nv')
    if o['quang_cao'] is None:
        khong.add('qc')
    elif n['qc'] != o['quang_cao']:
        khac.add('qc')
    if n['ngay'] != o['created'][:10]:
        khac.add('ngay_tao')
    giu = giu_so(n, o)
    luat = {k for k in khac if NHOM[k] in giu} | khac & {'ngay_tao'}  # CRM ghi lúc sale lên đơn, POS Cake ghi lúc nhận đơn
    if (a['tong'], a['ship']) == (b['tong'], b['ship']) and (o['sinh'] or o['uu_dai_ct']):  # pk_day.giu: tổng đã khớp thì giữ cách tách của CRM
        luat |= khac & {'tien_hang', 'giam'}
    return khac, luat, khong


def con_viec(o):
    return bool(o['viec_tt']) and o['viec_tt'] != 'xong'


def cho_gui(o):
    ten = {'tao': 'Đơn mới', 'sua': 'Lần sửa đơn', 'huy': 'Lệnh hủy đơn'}.get(o['viec'], 'Đơn')
    return che(o['viec_loi']) or f"{ten} đang {'được gửi' if o['viec_tt'] == 'dang' else 'chờ gửi'} sang POS Cake"


def _nhom(muc):
    return [g for g in ('tien', 'tt', 'vd', 'mon', 'phu') if any(NHOM[k] == g for k in muc)]


def mot(n, o, so_noi, moi_tu, tu_ngay, mon, uid):
    """(loại [..], nhóm khác [..], lý do, mục lệch thật, mục đúng luật, mục không so được) của một đơn có ở POS Cake; loại là chuỗi trong RIENG nếu đơn để riêng.
    o = đơn CRM hoặc None, so_noi = dòng sổ nối hoặc None."""
    noi_loi, vua_doi, khong = (so_noi or {}).get('noi_loi') or '', n['cap_nhat'] >= moi_tu, (set(), set(), set())
    if not o:
        if noi_loi == pc.BO_QUA:
            return 'bo_qua', [], '', *khong
        if n['loi']:
            return ['chua_doc'], [], n['loi'], *khong
        if n['tt_goc'] == 7:
            return 'xoa', [], '', *khong
        if n['tt'] == pc.HUY and not n['co_sdt']:
            return 'huy_khong_so', [], '', *khong
        if noi_loi:
            return ['chua_doc'], [], che(noi_loi), *khong
        if vua_doi:
            return ['cho'], [], 'Đơn vừa lên ở POS Cake, CRM lấy về trong ít phút', *khong
        return ('truoc_noi' if n['ngay'] < tu_ngay else ['thieu_crm']), [], '', *khong
    if n['loi']:
        return ['chua_doc'], [], n['loi'], *khong
    khac, luat, khong = cac_muc(n, o, mon, uid)
    that = khac - luat
    nhom = [g for g in _nhom(khac) if g != 'phu' or _nhom(that) == ['phu']]
    if con_viec(o):
        return ['chua_sang'], [g for g in nhom if g != 'phu'], cho_gui(o), that, luat, khong
    if not that:
        if giu_so(n, o) and (giu := _nhom(luat - {'ngay_tao', 'nv', 'qc'})):
            return ['giu'], giu, 'Đơn có sẵn từ trước khi nối, CRM giữ số cũ', that, luat, khong
        return ([] if not noi_loi or vua_doi else ['chua_doc']), [], '' if not noi_loi or vua_doi else che(noi_loi), that, luat, khong
    if vua_doi or (o['cap_nhat'] or '') > n['cap_nhat']:  # vế sau: CRM vừa lấy bản mới hơn trong lúc đang so
        return ['cho'], nhom, 'Đơn vừa đổi, CRM cập nhật trong ít phút', that, luat, khong
    loai = [g for g in _nhom(that) if g != 'phu'] or ['phu']
    return [*loai, *(['chua_doc'] if noi_loi else [])], nhom, che(noi_loi) or ('Đơn đã bị xóa ở POS Cake' if n['tt_goc'] == 7 and 'tt' in loai else ''), that, luat, khong


# ---------- Cả danh sách ----------
def _dong(ngay, n, o, ket, mon=None, uid=None, ca=False):
    loai, khac, ly_do, that, luat, khong = ket
    pos, crm = ben_pos(n) if n else None, ben_crm(o) if o else None
    rieng, da_nap = isinstance(loai, str), o and o.get('ma_ngoai')
    can = ca or bool(loai) or bool(luat)  # chỉ đơn có chuyện mới giữ phần chi tiết, đơn khớp thì đọc lại khi bấm xem
    return dict(khoa='p' + n['ma'] if n else 'p' + da_nap if da_nap else f"c{o['id']}", id=o['id'] if o else None, ma_pos=n['so'] if n else o.get('so') or '', ngay=ngay, loai=[] if rieng else loai, khac=khac, ly_do=ly_do,
                pos=pos, crm=pos if crm == pos else crm, lay=bool(n and da_nap and khac and not {'cho', 'giu', 'chua_sang', 'chua_doc'} & set(loai)), rieng=loai if rieng else '',
                muc=sorted(that, key=list(TEN_MUC).index), luat=sorted(luat, key=list(TEN_MUC).index), khong=sorted(khong), hai=bool(n and o and not n['loi']), lech_ngay=bool(n and o and o['created'][:10] != n['ngay']), kh=o['customer_id'] if o else None,
                mon=mon[1] if mon and can else None, goc=dict(n=_goc_pos(n, uid), o=_goc_crm(o)) if can else None)


def _goc_pos(n, uid):
    return n and {**{k: n[k] for k in ('cap_nhat', 'tt_goc', 'qc', 'nv_ten', 'mo_tien')}, 'uid': uid}


def _goc_crm(o):
    return o and {**{k: o[k] for k in ('cap_nhat', 'noi_luc', 'noi_loi', 'user_id', 'nguon', 'viec', 'viec_tt', 'giu_tong', 'giu_ship')}, 'qc': o['quang_cao'], 'ngay_tao': o['created'][:10], 'sinh': bool(o['sinh'])}


def so_het(pos, noi, custom, ky, tim, mon, nv, moi_tu, tu_ngay, ca=False):
    """Mỗi đơn một dòng, mỗi đơn CRM chỉ dùng một lần. Trả (các dòng, {khóa mã hàng: (khóa, tên, loại)}).
    pos: {system_id: đơn gọn đã có 'mon'}. ky: đơn CRM trong khoảng. tim: kết quả tim_vang. mon: {id: [Mon]}. nv: {người bán POS: id nhân viên}. ca: giữ chi tiết cả khi khớp."""
    dong, da, ten, trong = [], set(), {}, (set(), set(), set())

    def them(ngay, n, o, ket, so, uid=None):
        cua_crm = mon.get(o['id'], []) if o else []
        dong.append({**_dong(ngay, n, o, ket, so, uid, ca), 'sp': ban_theo_ma(n, o, n['mon'] if n else [], cua_crm, ten)})
    for ma, n in pos.items():
        o, uid = cua(n, noi, custom), nv.get(n['nv'])
        if o and o['id'] in da:  # hai đơn POS Cake cùng trỏ về một đơn CRM: đơn sau coi như chưa có bản riêng
            them(n['ngay'], n, None, (['thieu_crm'], [], f"Trỏ cùng về đơn #{o['id']} của CRM với một đơn khác", *trong), so_mon(n['mon'], []))
            continue
        so = so_mon(n['mon'], mon.get(o['id'], []) if o and not n['loi'] else [])
        if o:
            da.add(o['id'])
        them(n['ngay'], n, o, mot(n, o, noi.get(ma), moi_tu, tu_ngay, so, uid), so, uid)
    for o in ky:
        if o['id'] in da:
            continue
        if o['ma_ngoai']:
            loi = tim.get(o['id'])
            ket = ('khac_ngay', [], '', *trong) if loi is None else (['chua_doc'] if loi else ['thieu_pos'], [], loi, *trong)  # None: có ở POS Cake nhưng ngày khác, ngoài khoảng đang xem
        else:
            ket = (['chua_sang'], [], cho_gui(o), *trong) if con_viec(o) else ('thuan', [], '', *trong)
        them(o['created'][:10], None, o, ket, so_mon([], mon.get(o['id'], [])))
    return dong, ten


def lech(r):
    return bool(set(r['loai']) & set(LOAI))


__all__ = ['CHUA_RO', 'CHUA_SO', 'KEM', 'KHONG_TINH', 'LOAI', 'MUC', 'NHOM', 'RIENG', 'TEN_MUC', 'THEM', 'lech', 'muc_so', 'so_het']
