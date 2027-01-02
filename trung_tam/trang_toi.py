"""Trang của tôi: màn đầu tiên của mỗi người sau khi đăng nhập. Số của chính mình trong ngày, chấm công, doanh số bảy ngày, câu của ngày.
Việc được giao lấy từ /tt/api/viec/toi, bảng Vinh danh lấy từ /tt/api/vinh-danh, để phần nào xong trước hiện trước."""
from . import cham_ngon, du_an, gom, hoi_tham, nguoi_moi, tai_khoan, toan_canh, vinh_danh
from . import ns_nen as N
from .gom import _cong
from .nen import Loi, bay_gio, hom_nay, route, rows

XEM_CTY = ('chu', 'lanh_dao', 'ke_toan')
SO = (*toan_canh.SO, 'khach_moi')  # khach: khách đang giữ; khach_moi: khách tạo trong kỳ


def _cua_minh(x, tu, den):
    """[(dự án, số của mình trong kỳ hoặc None nếu dự án chưa trả lời)]."""
    noi = {r[0]: r[1] for r in x.db.execute('SELECT d.ma,v.nguoi_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.tai_khoan_id=? AND v.nguoi_id IS NOT NULL', (x.user['id'],))}
    ds = [d for d in tai_khoan.du_an_cua(x.user['id'])]
    so = toan_canh._hoi_het([d['ma'] for d in ds], tu, den) if ds else {}
    kq = []
    for d in ds:
        s = so.get(d['ma'])
        r = next((r for r in s['nguoi'] if r.get('id') == noi[d['ma']]), {}) if isinstance(s, dict) else None
        kq.append((d | {'logo': f"/tt/logo/{d['ma']}" if du_an.logo(d['ma']) else '', 'duong': f"/{d['ma']}/", 'id': noi[d['ma']], 'loi': s if isinstance(s, str) else '',
                   'nguon': toan_canh.nguon_gon(s)}, r))
    return kq


def _bay(cua, den):
    """Doanh số bảy ngày của mình, cộng mọi dự án. Có dự án nào không trả lời thì None, không vẽ thiếu."""
    kq = vinh_danh.hoi_nhieu({d['ma']: f"/noi-bo/bay-ngay?id={d['id']}&den={den}" for d, r in cua if r is not None})
    if not kq or any(v is None for v in kq.values()):
        return None
    ra = {}
    for v in kq.values():
        for n, don, tien in v['ngay']:
            o = ra.setdefault(n, [n, 0, 0])
            o[1], o[2] = o[1] + don, o[2] + tien
    return sorted(ra.values())


def _cong_ty(x, tu, den):
    """Số cả công ty cho quản lý, từ số đã gom sẵn (so_ngay) nên hiện ngay. Lãnh đạo, Kế toán chỉ thấy dự án mình là thành viên."""
    x.q = {**x.q, 'tu': tu, 'den': den}
    tq = gom.tong_quan(x)
    ds = tq['ds']
    if not ds:
        return None
    ids = [r[0] for r in x.db.execute(f"SELECT id FROM du_an WHERE ma IN({','.join('?' * len(ds))})", [d['ma'] for d in ds])]
    nay, trong = hom_nay(), ','.join('?' * len(ids))
    ngay = {r[0]: r[1] for r in x.db.execute(f"SELECT ngay,SUM(gia_tri) FROM so_ngay WHERE khoa='doanh_so' AND ngay BETWEEN ? AND ? AND du_an_id IN({trong}) GROUP BY ngay", (_cong(nay, -6), nay, *ids))}

    # Cùng cách với Tổng quan: cộng phần đã có, dự án chưa gom đủ thì ghi tên. Chỉ để trống (None, không phải 0) khi chưa dự án nào có số
    co = [d for d in ds if 'doanh_so' in d['ky'] or not d['luc']]  # dự án không nộp doanh số thì không tính là thiếu
    bat = [d for d in co if not d['tat']]

    def cua_ngay(n):
        return ngay.get(n, 0) if any(gom.co_phan(d['luc'], n) for d in co) else None

    def tong(o, k):
        v = [d[o][k] for d in ds if d[o].get(k) is not None]
        return sum(v) if v else None
    bay = N.cac_ngay(_cong(nay, -6), nay)
    return {'tien': tong('ky', 'doanh_so'), 'don': tong('ky', 'don_moi'), 'khach': tong('ky', 'khach_moi'), 'tien_truoc': None if any(d['truoc_thieu'] or d['lech_ky'] for d in ds) else tong('truoc', 'doanh_so'),
            'thieu': [f"{d['ten']}: {gom.toi_luc(d['luc'])}" for d in bat if not d['du']], 'da_tat': [d['ten'] for d in co if d['tat'] and not d['du']],
            'bay': [[n, None, cua_ngay(n)] for n in bay], 'bay_thieu': {n: v for n in bay if (v := [d['ten'] for d in bat if not gom.du_toi(d['luc'], n)])},
            'du_an': [{'ma': d['ma'], 'ten': d['ten'], 'logo': d['logo'], 'tien': d['ky'].get('doanh_so'), 'don': d['ky'].get('don_moi'), 'du': d['du'], 'tat': d['tat'], 'nguon': d['nay'].get('nguon')} for d in ds],
            'dv': [{'ma': d['ma'], 'ten': d['ten'], 'logo': d['logo'], 'so': d['so'] and {k: d['so'][k] for k in ('tong', 'xong', 'tre')}} for d in tq['dv']]}


def _cong_cua(u):
    """Công tháng này và chuỗi ngày đi làm đúng giờ của mình. Không phải chấm công thì None.
    cong, chuan: công hưởng lương trên công chuẩn, cùng nghĩa và cùng số với Bảng công.
    Công chuẩn chỉ đếm từ ngày vào làm tới ngày nghỉ việc: tu_vao, toi_nghi là hai ngày đó khi rơi vào giữa tháng, '' là đủ tháng."""
    n, nay = N.cua(u), N.nay()
    if not n or not n['cham'] or not N.dang_lam(n, nay):
        return None
    tu, den = N.dau_cuoi(nay[:7])
    ngay = N.tinh([n], min(tu, _cong(nay, -45)), den).get(n['id'], {})
    thang = {k: v for k, v in ngay.items() if k[:7] == nay[:7]}
    t, chuoi = N.tong(thang), 0
    for k in sorted(ngay, reverse=True):
        v = ngay[k]
        if k > nay or v['tt'] in ('nghi', 'le', 'nghi_don', 'sau') or k == nay and not v['vao']:
            continue
        if v['muon'] or v['vang'] or not v['vao']:
            break
        chuoi += 1
    return {'cong': round(t['luong'], 2), 'chuan': round(N.chuan(n, tu, den), 2), 'tu_vao': n['ngay_vao'] if n['ngay_vao'] > tu else '',
            'toi_nghi': n['ngay_nghi'] if n['nghi_viec'] and n['ngay_nghi'] and n['ngay_nghi'] < den else '', 'muon': t['lan_muon'], 'gio': round(t['lam'] / 60), 'chuoi': chuoi}


@route('GET', '/tt/api/trang-toi')
def xem(x):
    """?tu=&den= , bỏ trống là hôm nay. so: số của mình (None nếu chưa vào dự án nào); mau: luôn False, không còn số mẫu; cty: chỉ quản lý có, ngày chưa gom được trong cty.bay là None."""
    nay = hom_nay()
    tu, den = gom._ngay(x.q.get('tu'), nay), gom._ngay(x.q.get('den'), nay)
    if not tu <= den <= nay or _cong(tu, 92) < den:
        raise Loi('Chọn khoảng ngày trong vòng ba tháng')
    cua = _cua_minh(x, tu, den)
    co = [r for _, r in cua if r is not None]
    so = {k: sum(r.get(k) or 0 for r in co) for k in SO} if co else None
    cty = _cong_ty(x, tu, den) if x.la(*XEM_CTY) else None
    bay = _bay(cua, nay) if co else None
    n = N.cua(x.user)
    phong = rows(N.db().execute('SELECT ten FROM phong WHERE id=?', (n['phong_id'],))) if n and n['phong_id'] else []
    return {'tu': tu, 'den': den, 'luc': bay_gio(), 'ten': x.user['ten'], 'chuc': (n or {}).get('chuc_danh') or '', 'phong': phong[0]['ten'] if phong else '', 'so': so, 'bay': bay, 'mau': False, 'cty': cty, 'cong': _cong_cua(x.user),
            'du_an': [{k: d[k] for k in ('ma', 'ten', 'logo', 'duong', 'loi')} | {'tien': (r or {}).get('tien'), 'don': (r or {}).get('don'), 'nguon': d['nguon']} for d, r in cua], 'cham_ngon': cham_ngon.lay(), 'hoi_tham': hoi_tham.bat(), 'nguoi_moi': nguoi_moi.phan(x.user)}
