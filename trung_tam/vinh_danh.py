"""Bảng Vinh danh: năm người đứng đầu ở năm mặt (doanh số, chi phí quảng cáo, chuyên cần, trả lời khách, việc đúng hẹn).
Ai cũng xem được tên, hạng và danh hiệu. Số tiền của một người chỉ hiện cho chính họ, cho quản lý, và cho người có mặt ở mọi dự án đã góp vào số tiền đó.
Mặt nào chưa có nguồn (`co` là False) hoặc chưa ai đủ mức tối thiểu thì để trống, màn ghi Chưa có số. Không có người mẫu, số mẫu."""
import datetime as dt
import threading
import time

from . import du_an, nen, phan_luong, tai_khoan, toan_canh, viec_han
from . import ns_bang_cong as BC
from . import ns_nen as N
from .nen import Loi, hom_nay, route, rows

NHO, CHO, DAU = 120, 6, 5  # giây nhớ kết quả chung; giây chờ mỗi dự án; số người lên bảng
IT_LUOT, IT_VIEC, IT_CHI, IT_DON = 20, 10, 1_000_000, 10  # dưới mức này thì chưa đủ để nói ai nhanh, ai đúng hẹn, quảng cáo nào tối ưu
MAT = ('sale', 'ads', 'cong', 'tra_loi', 'viec')
KY = ('tuan', 'thang', 'thang_truoc')
XEM_TIEN = ('chu', 'lanh_dao', 'ke_toan')
_kho, _khoa = {}, {}  # _khoa: mỗi kỳ một khóa, kỳ này đang hỏi dự án thì người xem kỳ khác không phải chờ


def khoang(ky):
    nay = dt.date.fromisoformat(hom_nay())
    if ky == 'tuan':
        return (nay - dt.timedelta(nay.weekday())).isoformat(), nay.isoformat()
    if ky == 'thang_truoc':
        cuoi = nay.replace(day=1) - dt.timedelta(1)
        return cuoi.replace(day=1).isoformat(), cuoi.isoformat()
    return nay.replace(day=1).isoformat(), nay.isoformat()


def hoi_nhieu(cac, cho=CHO):
    """cac {mã: đường nội bộ}. Hỏi cùng lúc, dự án nào hỏng thì None. Dùng chung cho Trang của tôi."""
    kq = phan_luong.hoi(cac, lambda ma: du_an.goi(ma, 'GET', cac[ma], cho=cho), cho, 'Vinh danh')
    return {ma: v if isinstance(v, dict) else None for ma, v in kq.items()}


class _Nguoi:
    """Gộp một người ở nhiều dự án theo tài khoản. Chưa nối thì tìm theo họ tên, chỉ nhận khi đúng một tài khoản trùng tên."""
    def __init__(self, db):
        phong = {r['tai_khoan_id']: r for r in rows(N.db().execute('SELECT n.tai_khoan_id,n.gioi,n.chuc_danh,p.ten phong FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id WHERE n.tai_khoan_id IS NOT NULL'))}
        self.tk, self.ten = {}, {}
        for t in rows(db.execute('SELECT id,ten,anh,gioi,hoat_dong FROM tai_khoan WHERE ai=\'\'')):
            n = phong.get(t['id'], {})
            self.tk[t['id']] = {'tk': t['id'], 'ten': t['ten'], 'anh': t['anh'], 'gioi': n.get('gioi') or t['gioi'], 'phong': n.get('phong') or n.get('chuc_danh') or '', 'mo': t['hoat_dong']}
            self.ten.setdefault(toan_canh._khoa_ten(t['ten']), []).append(t['id'])
        self.noi = {(r[0], r[1]): r[2] for r in db.execute('SELECT d.ma,v.nguoi_id,v.tai_khoan_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.nguoi_id IS NOT NULL')}

    def tim(self, ma, id_, ten):
        """(khóa, thông tin) hoặc None nếu không rõ ai, hoặc người đã nghỉ."""
        i = self.noi.get((ma, id_)) if id_ else None
        if i is None:
            cung = self.ten.get(toan_canh._khoa_ten(ten), []) if ten else []
            i = cung[0] if len(cung) == 1 else None
        if i in self.tk:
            return (i, self.tk[i]) if self.tk[i]['mo'] else None
        return (toan_canh._khoa_ten(ten), {'tk': None, 'ten': ten, 'anh': '', 'gioi': '', 'phong': '', 'mo': 1}) if ten else None


def _cong_don(ai, dong):
    """dong [(mã dự án, mã người, tên, [số...])] -> [(thông tin người, [tổng...], {dự án đã góp})]."""
    kq = {}
    for ma, id_, ten, so in dong:
        p = ai.tim(ma, id_, ten)
        if p:
            o = kq.setdefault(p[0], (p[1], [0] * len(so), set()))
            o[1][:] = [a + (b or 0) for a, b in zip(o[1], so)]
            if any(so):
                o[2].add(ma)
    return list(kq.values())


def _chuyen_can(ai, tu, den):
    """Người đi đủ công theo lịch, không vắng, không muộn, không ngày nào Thiếu giờ (bấm thiếu giờ vào hoặc giờ ra). (có ai chấm công không, danh sách). Số công lấy từ Bảng công: tháng đã chốt thì theo bản chốt."""
    d = N.db()
    if not d.execute('SELECT 1 FROM cham WHERE bo=0 AND ngay BETWEEN ? AND ? LIMIT 1', (tu, den)).fetchone():
        return False, []
    bang, _, _ = BC._khoang(tu, den, den, None, 0)
    ra = []
    for n in rows(d.execute('SELECT * FROM nhan_vien')):
        r = bang.get(n['id'])
        if not r or not r['nv'].get('cham', n['cham']) or not N.dang_lam(n, den):  # có phải chấm công không cũng theo bảng công của tháng đó
            continue
        k = N.tong(r['ngay'])
        if k['cong'] > 0 and not k['vang'] and not k['lan_muon'] and not k['thieu']:
            p = ai.tk.get(n['tai_khoan_id']) or {'tk': None, 'ten': n['ten'], 'anh': '', 'gioi': n['gioi'], 'phong': '', 'mo': 1}
            if p['mo']:
                ra.append((p, [k['cong'], k['lam']], set()))
    return True, sorted(ra, key=lambda r: (-r[1][0], -r[1][1], r[0]['ten']))


def _viec_giao(ai, db, tu, den):
    """Việc được giao ở Trung tâm có hạn trong kỳ, cùng một phép đếm với Điểm nhân sự và Văn phòng (viec_han.toi_han)."""
    if den < viec_han.GOC_TU:  # kỳ trước ngày đổi luật giữ nguyên số đã công bố: còn tính việc tự giao, chưa tính việc trong chat, việc thiếu ngày nộp tính đúng hạn
        cu = db.execute(f"""SELECT v.ai,COUNT(*),SUM(COALESCE({viec_han.DUNG},1)) FROM giao_viec v
            WHERE v.bo=0 AND v.han BETWEEN ? AND ? AND (v.tt>=2 OR v.han<?) AND v.id NOT IN(SELECT phieu_id FROM viec_ngay_vuong) GROUP BY v.ai""", (tu, den, hom_nay()))
        so = {r[0]: [r[1], r[2]] for r in cu if r[0] in ai.tk}
    else:
        so = {i: r[:2] for i, r in viec_han.toi_han(db, ai.tk, tu, den, hom_nay()).items()}
    return [('', None, ai.tk[i]['ten'], r, i) for i, r in so.items()]


def _tinh(db, ky):
    tu, den = khoang(ky)
    ma = [d['ma'] for d in du_an.danh_sach() if d['bat'] and d['trang_thai'] == 'chay']
    so, tt, ai = {}, {}, _Nguoi(db)

    def ban():
        so.update(toan_canh._hoi_het(ma, tu, den))
    t = threading.Thread(target=ban, daemon=True)
    t.start()
    tt.update(hoi_nhieu({m: f'/noi-bo/thanh-tich?tu={tu}&den={den}' for m in ma}))
    t.join(toan_canh.CHO + 2)
    so = dict(so)

    def gom(khoa):
        return [(m, *r) for m, d in tt.items() if d for r in d.get(khoa) or []]
    sale = _cong_don(ai, [(m, r.get('id'), r.get('ten'), [r.get('tien'), r.get('don')]) for m, d in so.items() if isinstance(d, dict) for r in d['nguoi'] if not r.get('ql') and not (r.get('mau') and (m, r.get('id')) not in ai.noi)])  # cấp quản lý không xếp hạng cùng sale; nhân viên mẫu chưa nối với ai thì không phải người thật
    ads = _cong_don(ai, [(m, i, ten, s) for m, i, ten, *s in gom('ads')])
    viec_da = [(m, i, '', s) for m, i, *s in gom('viec')]
    viec = _cong_don(ai, viec_da)
    theo_tk = {p['tk']: s for p, s, _ in viec if p['tk']}
    for *_, s, i in _viec_giao(ai, db, tu, den):
        if i in theo_tk:
            theo_tk[i][:] = [a + b for a, b in zip(theo_tk[i], s)]
        elif ai.tk[i]['mo']:
            viec.append((ai.tk[i], s, set()))
    # Tốc độ: người làm ở nhiều dự án thì lấy số giữa của nơi trả lời nhiều nhất, không cộng hai số giữa với nhau
    nhanh = {}
    for m, i, ten, phut, luot in gom('tra_loi'):
        p = ai.tim(m, i, ten)
        if p and luot >= IT_LUOT and (p[0] not in nhanh or luot > nhanh[p[0]][1][1]):
            nhanh[p[0]] = (p[1], [phut, luot], {m})
    co_cong, cong = _chuyen_can(ai, tu, den)
    ten = {d['ma']: d['ten'] for d in du_an.danh_sach()}
    nguon = [{'ma': m, 'ten': ten[m], 'nguon': g} for m, d in so.items() if (g := toan_canh.nguon_gon(d))]
    thieu = sum(1 for d in du_an.danh_sach() if d['bat'] and d['loai'] == 'ban_le' and not isinstance(so.get(d['ma']), dict))  # đang bật mà chưa trả số: xếp hạng thiếu phần này
    return {'tu': tu, 'den': den, 'luc': nen.bay_gio(), 'nguon': nguon, 'thieu': thieu, 'mat': {
        'sale': (bool([s for s in sale if s[1][0] > 0]), sorted((s for s in sale if s[1][0] > 0), key=lambda r: -r[1][0])),
        'ads': (bool(ads), sorted((a for a in ads if a[1][0] >= IT_CHI and a[1][2] >= IT_DON and a[1][1] > 0), key=lambda r: r[1][0] / r[1][1])),
        'cong': (co_cong, cong),
        'tra_loi': (bool(gom('tra_loi')), sorted(nhanh.values(), key=lambda r: (r[1][0], -r[1][1]))),
        'viec': (bool(viec), sorted((v for v in viec if v[1][0] >= IT_VIEC), key=lambda r: (-r[1][1] / r[1][0], -r[1][0])))}}


def tinh(db, ky):
    """Kết quả chung cả công ty, nhớ 2 phút. Chỉ đọc: phần che số tiền theo người xem nằm ở cua()."""
    k = (ky, hom_nay())
    co = lambda: (o := _kho.get(k)) and o[0] > time.monotonic() and o[1]  # noqa: E731
    if kq := co():  # còn nhớ thì trả luôn, không qua khóa
        return kq
    with _khoa.setdefault(ky, threading.Lock()):
        if kq := co():  # người trước vừa tính xong
            return kq
        kq = _tinh(db, ky)
        _kho.clear() if len(_kho) > 6 else None
        _kho[k] = (time.monotonic() + NHO, kq)
        return kq


def _dong(mat, p, so, thay, hang):
    """Một dòng gửi cho trình duyệt. so gửi dạng số để màn tự viết; tiền bị che thì None."""
    o = {'hang': hang, 'tk': p['tk'], 'ten': p['ten'], 'anh': p['anh'], 'gioi': p['gioi'], 'phong': p['phong']}
    if mat == 'sale':
        return o | {'tien': so[0], 'don': so[1]} if thay else o | {'tien': None, 'don': None}
    if mat == 'ads':
        return o | {'pt': round(so[0] * 100 / so[1], 1), 'don': so[2] if thay else None, 'moi_don': round(so[0] / so[2]) if thay else None}
    if mat == 'cong':
        return o | {'cong': round(so[0], 1), 'gio': round(so[1] / 60)}
    if mat == 'tra_loi':
        return o | {'phut': so[0], 'luot': so[1]}
    return o | {'pt': round(so[1] * 100 / so[0]), 'dung': so[1], 'tong': so[0]}


def cua(u, kq):
    """Bảng dưới mắt một người xem: năm hạng đầu mỗi mặt và hạng của chính họ."""
    het, minh = u['vai_he_thong'] in XEM_TIEN, {d['ma'] for d in tai_khoan.du_an_cua(u['id'])}
    if u['vai_he_thong'] != 'chu' and het:
        het = False  # Lãnh đạo, Kế toán: chỉ dự án mình là thành viên, như Tổng quan
        minh = {r[0] for r in nen.db().execute('SELECT d.ma FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.tai_khoan_id=?', (u['id'],))}
    ra = {}
    for mat in MAT:
        co, ds = kq['mat'][mat]
        dong = [_dong(mat, p, so, het or p['tk'] == u['id'] or cac <= minh, i + 1) for i, (p, so, cac) in enumerate(ds) if i < DAU or p['tk'] == u['id']]
        ra[mat] = {'mau': False, 'co': co, 'ds': dong[:DAU], 'toi': next((d for d in dong if d['tk'] == u['id']), None), 'tong': len(ds)}
    return ra


@route('GET', '/tt/api/vinh-danh')
def xem(x):
    """?ky=tuan|thang|thang_truoc. thieu: số dự án đang bật mà chưa trả số, xếp hạng chưa gồm phần đó."""
    ky = x.q.get('ky') or 'thang'
    if ky not in KY:
        raise Loi('Khoảng thời gian chưa đúng')
    kq = tinh(x.db, ky)
    minh = {d['ma'] for d in tai_khoan.du_an_cua(x.user['id'])}
    return {'ky': ky, 'tu': kq['tu'], 'den': kq['den'], 'luc': kq['luc'], 'thieu': kq['thieu'], 'nguon': [n for n in kq['nguon'] if n['ma'] in minh or x.la('chu')], 'mat': cua(x.user, kq)}
