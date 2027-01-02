"""Ai hay làm ngoài giờ trong tháng, để người quản lý chia lại việc. Lấy từ giờ Bắt đầu, Kết thúc đã có trong Bảng công, không đo thêm gì.
Xếp theo tên, không xếp hạng. Chỉ để xem: không tính công, không tính lương, không thay đơn Làm thêm giờ."""
from . import nen
from . import ns_bang_cong as BC
from . import ns_nen as N
from .nen import Loi, route, rows

TU = 30  # phút: đến sớm, về muộn dưới mức này trong một ngày thì bỏ qua


def mot_ngay(k, lich):
    """(số phút ngoài ca, có phải ngày nghỉ không) của một ngày. k: kết quả N.tinh_ngay; lich: giờ ca ngày đó, None nếu là ngày nghỉ. Chưa đủ giờ vào, giờ ra thì chưa tính."""
    if not k['vao'] or not k['ra']:
        return 0, False
    vao, ra = N.phut(k['vao']), N.phut(k['ra'])
    ra += 1440 if ra < vao else 0
    if not lich or k['le'] or k['tt'] == 'nghi_don':
        n = ra - vao - k.get('dung', 0)
        return (n, True) if n >= TU else (0, False)
    n = max(0, N.phut(lich['vao']) - vao) + max(0, ra - max(vao, N.phut(lich['ra'])))
    return (n, False) if n >= TU else (0, False)


def thang_nay(t, xem):
    """[{nv, phut, so_ngay, ngay_nghi, them, ngay: [{ngay, vao, ra, phut, nghi}]}] của người có làm ngoài giờ trong tháng, tổng số người được xem, và có đang dùng ca hiện nay cho một tháng đã chốt hay không.
    Tháng đã chốt công thì đọc giờ và ca lúc chốt, sửa ca về sau không đổi số nữa."""
    tu, den = N.dau_cuoi(t)
    if N.da_chot(t):
        return _da_chot(t, xem)
    den = min(den, N.nay())
    if tu > den:
        return [], 0, False
    ds = [n for n in rows(N.db().execute("SELECT * FROM nhan_vien WHERE cham=1 AND ngay_vao<=? AND NOT(nghi_viec=1 AND ngay_nghi<>'' AND ngay_nghi<?)", (den, tu))) if xem is None or n['id'] in xem]
    ca, so = N.lich_ca(), N.tinh(ds, tu, den)
    gon = {g['id']: g for g in N.gon(ds, N.kiem_nhiem(tu, den))}
    return _gop([(gon[n['id']], so[n['id']], N.ca_cua(n, ca)) for n in ds]), len(ds), False


def _da_chot(t, xem):
    ds, _, c = BC.bang_thang(t, xem, phep=False)
    ds = [r for r in ds if r['nv'].get('cham', 1)]
    luc_chot = {r['nv']['id']: BC.lich_luc_chot(c, r['nv']['id']) for r in ds}
    if all(luc_chot.values()):
        return _gop([(r['nv'], r['ngay'], luc_chot[r['nv']['id']]) for r in ds]), len(ds), False
    # Chốt từ trước khi phần mềm giữ giờ ca: giờ vào, ra lấy từ bản chốt, giờ ca đành theo ca đang dùng và báo cho người xem
    ca, ho_so = N.lich_ca(), {n['id']: n for n in rows(N.db().execute('SELECT id,ca_id FROM nhan_vien'))}
    return _gop([(r['nv'], r['ngay'], N.ca_cua(ho_so.get(r['nv']['id'], {'ca_id': None}), ca)) for r in ds]), len(ds), True


def _gop(nguoi):
    """nguoi: [(nhân viên gọn, {ngày: kết quả}, ca)]."""
    kq = []
    for nv, so, c in nguoi:
        ngay = []
        for d, k in so.items():
            p, nghi = mot_ngay(k, N.lich_ngay(c, d))
            if p:
                ngay.append({'ngay': d, 'vao': k['vao'], 'ra': k['ra'], 'phut': p, 'nghi': int(nghi)})
        if ngay:
            kq.append({'nv': nv, 'phut': sum(i['phut'] for i in ngay), 'so_ngay': len(ngay), 'ngay_nghi': sum(i['nghi'] for i in ngay),
                       'them': sum(k['them'] for k in so.values()), 'ngay': ngay})
    kq.sort(key=lambda i: (i['nv']['ten'].split()[-1].casefold(), i['nv']['ten'].casefold(), i['nv']['id']))
    return kq


@route('GET', '/tt/api/ns/ngoai-gio')
def xem(x):
    """?thang=YYYY-MM&trang=&moi=. Quyền như Bảng công: quản lý chỉ thấy người dưới quyền."""
    duoc = N.duoc_xem(x.user)
    if duoc is not None and not duoc:
        raise Loi('Phần này dành cho người quản lý', 403)
    t = N.thang(x.q.get('thang') or N.nay()[:7])
    trang, moi = nen.so_nguyen(x.q.get('trang') or 1, 'Trang'), nen.so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if moi not in (10, 20, 50, 100):
        raise Loi('Số dòng chưa đúng')
    ds, nguoi, ca_nay = thang_nay(t, duoc)
    return {'thang': t, 'nay': N.nay(), 'tu': TU, 'tong': len(ds), 'nguoi': nguoi, 'ca_nay': ca_nay, 'ds': ds[(trang - 1) * moi:trang * moi]}
