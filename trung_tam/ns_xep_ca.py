"""Gợi ý xếp ca: so số tin khách nhắn tới theo thứ và giờ (dự án đếm sẵn, /noi-bo/gio-nhan) với số người trực theo bảng ca đang đặt.
CHỈ GỢI Ý: tệp này chỉ đọc. Không ghi vào ca, chấm công, đơn hay lương; muốn đổi ca thì người có quyền tự sửa ở màn Ca làm việc.
Không trả tên ai: chỉ có số người trực. Dự án chỉ gửi số đếm, không có nội dung tin."""
import threading
import time

from . import du_an, nen, phan_luong, tai_khoan
from . import ns_nen as N
from .nen import Loi, route, rows

CHO, NHO = 20, 600  # giây chờ dự án đếm; giây giữ số (số tính tới hết hôm qua nên đổi rất chậm)
TIN_IT = 3          # giờ có ít hơn chừng này tin thì không đòi phải có người trực
MUC_IT = 1          # trung bình một người trực chưa tới một tin mỗi giờ: quá ít để so, chia ra thành đòi thêm cả trăm người
LAU_NHIEU = .2      # một phần năm số khách phải chờ lâu thì không coi giờ đó là thừa người
_kho, _khoa = {}, threading.Lock()


# ---------- Luật gợi ý (hàm thuần) ----------
def so_truc(cac_ca):
    """{(thứ, giờ): số người} theo lịch của từng người trực. Nửa giờ tính nửa người, nghỉ trưa không tính."""
    kq = {}
    for ca in cac_ca:
        for thu, l in ca['lich'].items():
            for _, a, b, _ in N.buoi_cua(l):
                for g in range(a // 60, (b + 59) // 60):
                    kq[int(thu), g] = kq.get((int(thu), g), 0) + (min(b, g * 60 + 60) - max(a, g * 60)) / 60
    return {k: round(v, 2) for k, v in kq.items() if v > 0}


def muc_chung(tin, truc):
    """Số tin một người trực phải lo trong một giờ, tính trên mọi giờ có người trực. Đây là mức để so, không phải định mức."""
    nguoi = sum(truc.values())
    return sum(v for k, v in tin.items() if truc.get(k)) / nguoi if nguoi else 0


def xet(tin, truc, muc, cho, lau):
    """(loại, số người) của một giờ: 'thieu' cần thêm, 'thua' bớt được, '' là vừa. Lệch từ một người trở lên mới nói."""
    if muc < MUC_IT:  # chỉ còn nói được giờ có khách mà chưa ai trực
        return ('thieu', 1) if not truc and tin >= TIN_IT else ('', 0)
    can = tin / muc
    if not truc:
        return ('thieu', max(1, round(can))) if tin >= TIN_IT else ('', 0)
    if can - truc >= 1:
        return 'thieu', int(can - truc)
    if truc - max(1, can) >= 1 and not (cho and lau / cho >= LAU_NHIEU):
        return 'thua', int(truc - max(1, can))
    return '', 0


def gom(o):
    """Các giờ liền nhau cùng loại thành một khung; khung giống nhau ở nhiều thứ thành một dòng. Thiếu người lên trước, chưa có ai trực lên đầu, rồi nhiều tin hơn lên trước."""
    khung = []
    for c in sorted((c for c in o if c['loai']), key=lambda c: (c['thu'], c['gio'])):
        k = khung[-1] if khung else None
        if k and (k['thu'], k['loai'], k['trong'], k['den']) == (c['thu'], c['loai'], not c['truc'], c['gio']):
            k['den'] += 1
            k['o'].append(c)
        else:
            khung.append({'thu': c['thu'], 'loai': c['loai'], 'trong': not c['truc'], 'tu': c['gio'], 'den': c['gio'] + 1, 'o': [c]})
    dong = {}
    for k in khung:
        dong.setdefault((k['loai'], k['trong'], k['tu'], k['den']), []).append(k)
    ra = []
    for (loai, trong, tu, den), ds in dong.items():
        cac = [c for k in ds for c in k['o']]
        ra.append({'loai': loai, 'trong': trong, 'tu': tu, 'den': den, 'thu': [k['thu'] for k in ds], 'it': min(c['nguoi'] for c in cac), 'nguoi': (max if loai == 'thieu' else min)(c['nguoi'] for c in cac),
                   'tin': round(sum(c['tin'] for c in cac) / len(cac), 1), 'truc': round(sum(c['truc'] for c in cac) / len(cac), 1), 'cho': sum(c['cho'] for c in cac), 'lau': sum(c['lau'] for c in cac)})
    return sorted(ra, key=lambda d: (d['loai'] != 'thieu', not d['trong'], -d['tin'] * (d['den'] - d['tu']) * len(d['thu']), d['tu']))


def so_sanh(o_tin, cac_ca):
    """o_tin: [[thứ, giờ, tin, chờ, chờ lâu]] từ dự án. Trả {muc, it_tin: khách nhắn quá ít nên chưa so được, o: từng giờ, goi_y}. Chưa ai có ca thì không có gì để so."""
    truc = so_truc(cac_ca)
    tin = {(t, g): v for t, g, v, _, _ in o_tin}
    cho = {(t, g): (c, l) for t, g, _, c, l in o_tin}
    muc, o = muc_chung(tin, truc), []
    for k in sorted({*tin, *truc}):
        c, l = cho.get(k, (0, 0))
        loai, nguoi = xet(tin.get(k, 0), truc.get(k, 0), muc, c, l) if truc else ('', 0)
        o.append({'thu': k[0], 'gio': k[1], 'tin': tin.get(k, 0), 'truc': round(truc.get(k, 0), 1), 'cho': c, 'lau': l, 'loai': loai, 'nguoi': nguoi})
    return {'muc': round(muc, 1), 'it_tin': bool(truc) and muc < MUC_IT, 'o': o, 'goi_y': gom(o)}


# ---------- Quyền ----------
def _nguoi_cua(ma):
    """{mã người trong dự án: hồ sơ nhân viên đang làm} của các tài khoản đang được vào dự án."""
    tk = {r['tai_khoan_id']: r['nguoi_id'] for r in nen.db().execute('SELECT v.tai_khoan_id,v.nguoi_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE d.ma=? AND v.mo=1 AND v.nguoi_id IS NOT NULL', (ma,))}
    return {tk[n['tai_khoan_id']]: n for n in rows(N.db().execute('SELECT * FROM nhan_vien WHERE tai_khoan_id IS NOT NULL')) if n['tai_khoan_id'] in tk and N.dang_lam(n, N.nay())}


def cac_du_an(u):
    """Dự án có tin nhắn khách mà người này đang xem được bảng ca. Nhân sự xem ca mọi người nên thấy đủ; Lãnh đạo, Kế toán phải được giao dự án;
    quản lý phải ở trong dự án và có người dưới quyền làm ở đó."""
    xem = N.duoc_xem(u)
    if xem is not None and not xem:
        return []
    ds = [d for d in du_an.danh_sach() if d['chat'] and d['trang_thai'] not in ('thieu', 'tat') and d['loai'] != 'dich_vu']
    if N.la_hr(u):
        return ds
    ds = [d for d in ds if tai_khoan.la_thanh_vien(u['id'], d['ma'])]
    return ds if xem is None else [d for d in ds if any(n['id'] in xem for n in _nguoi_cua(d['ma']).values())]


def man(u):
    """Màn trên menu: chỉ hiện khi có ít nhất một dự án để xem."""
    return ['xep-ca'] if cac_du_an(u) else []


# ---------- Lấy số ----------
def _so(ma):
    """Số đếm của dự án, giữ 10 phút."""
    k = (ma, N.nay())
    with _khoa:
        luc, kq = _kho.get(k, (0, None))
    if kq is None or time.monotonic() - luc > NHO:
        kq = phan_luong.gop(('xep-ca', *k), lambda: _lay(ma))
        with _khoa:
            for c in [c for c in _kho if c[1] != k[1]]:
                del _kho[c]
            _kho[k] = (time.monotonic(), kq)
    return kq


def _lay(ma):
    try:
        kq = du_an.goi(ma, 'GET', '/noi-bo/gio-nhan', cho=CHO)
    except Loi as e:
        raise Loi('Dự án đang chạy bản cũ, chưa đếm được tin theo giờ. Mở lại dự án để dùng bản mới', 404) if e.code == 404 else e
    if not isinstance(kq, dict) or 'tuan' not in kq:
        raise Loi('Dự án trả số chưa đúng dạng', 502)
    return kq


def _ca_truc(ma, ids):
    """(lịch ca của từng người trực, số người chưa có hồ sơ nhân viên, số người còn làm ở dự án khác)."""
    cua, ca = _nguoi_cua(ma), N.lich_ca()
    nv = [cua[i] for i in ids if i in cua]
    tk = [n['tai_khoan_id'] for n in nv]
    chung = nen.db().execute(f"SELECT COUNT(*) FROM (SELECT tai_khoan_id FROM thanh_vien WHERE mo=1 AND tai_khoan_id IN({','.join('?' * len(tk))}) GROUP BY 1 HAVING COUNT(*)>1)", tk).fetchone()[0]
    return [N.ca_cua(n, ca) for n in nv], len(ids) - len(nv), chung


@route('GET', '/tt/api/ns/xep-ca')
def xem(x):
    """?ma= dự án, bỏ trống là dự án đầu tiên được xem."""
    ds = cac_du_an(x.user)
    if not ds:
        raise Loi('Bạn chưa có dự án nào để xem bảng ca', 403)
    ma = x.q.get('ma') or ds[0]['ma']
    if ma not in {d['ma'] for d in ds}:
        raise Loi('Không tìm thấy dự án này', 404)
    kq = {'ma': ma, 'du_an': [{'ma': d['ma'], 'ten': d['ten']} for d in ds], 'sua_ca': N.la_hr(x.user), 'loi': '', 'du': False}
    try:
        so = _so(ma)
    except Loi as e:  # một dự án hỏng vẫn phải chọn được dự án khác
        return kq | {'loi': e.msg}
    kq |= {**{k: so.get(k) for k in ('co', 'tuan', 'tuan_it', 'phut_lau', 'page_loi')}}
    if 'o' not in so:
        return kq
    ca, thieu_hs, chung = _ca_truc(ma, so['nguoi'])
    return kq | {'du': True, 'tu': so['tu'], 'den': so['den'], 'bo': so['bo'], 'truc': len(ca), 'thieu_hs': thieu_hs, 'chung': chung, **so_sanh(so['o'], ca)}
