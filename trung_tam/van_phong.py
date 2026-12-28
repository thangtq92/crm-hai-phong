"""Màn Văn phòng: ai đang có mặt, đang mở màn nào, vừa làm việc gì trong ngày.
Người, chức danh, phòng, trạng thái dùng lại toan_canh; việc trong ngày do từng dự án trả (/noi-bo/van-phong). Chưa có nguồn thì để trống, không đoán.
Lịch sử mở màn chỉ Chủ hệ thống xem được; Lãnh đạo, Kế toán chỉ thấy dự án mình là thành viên."""
import threading
import time

from . import du_an, gom, phan_luong, su_dung, toan_canh, viec_nhac, vp_phong
from . import ns_nen as N
from .nen import Loi, bay_gio, hom_nay, route

CHO, NHO, CU, TOI_DA = 6, 15, 60, 60  # giây chờ, giây coi là mới, giây còn dùng tạm được, số kết quả giữ
_kho, _khoa, _dang = {}, threading.Lock(), set()


def _viec(ma, ngay):
    """Việc trong ngày của một dự án, nhớ 15 giây vì màn này hỏi lại liên tục; cũ hơn mà dưới 1 phút thì trả ngay rồi tính lại ở nền. Kết quả dùng chung: chỉ đọc."""
    k = (ma, ngay)
    with _khoa:
        luc, kq = _kho.get(k, (0, None))
    tuoi = time.monotonic() - luc
    if kq is None or tuoi > CU:
        return phan_luong.gop(('van-phong', *k), lambda: _lay(*k))
    if tuoi > NHO:
        with _khoa:
            moi = k not in _dang
            _dang.add(k)
        if moi:
            threading.Thread(target=_lai, args=k, daemon=True).start()
    return kq


def _lai(*k):
    try:
        phan_luong.gop(('van-phong', *k), lambda: _lay(*k))
    except Loi:  # dự án tắt hay báo lỗi: bỏ số cũ để lượt sau thấy đúng tình trạng
        with _khoa:
            _kho.pop(k, None)
    finally:
        with _khoa:
            _dang.discard(k)


def _lay(ma, ngay):
    try:
        kq = du_an.goi(ma, 'GET', f'/noi-bo/van-phong?ngay={ngay}', cho=CHO)
    except Loi as e:
        raise Loi('Dự án đang chạy bản cũ, chưa có số cho màn này. Mở lại dự án để dùng bản mới', 404) if e.code == 404 else e
    if not isinstance(kq, dict):
        raise Loi('Dự án trả số chưa đúng dạng', 502)
    with _khoa:
        _kho.pop((ma, ngay), None)
        while len(_kho) >= TOI_DA:
            _kho.pop(next(iter(_kho)))
        _kho[ma, ngay] = (time.monotonic(), kq)
    return kq


def _viec_het(cac_ma, ngay):
    return phan_luong.hoi(cac_ma, lambda ma: _viec(ma, ngay), CHO, 'Văn phòng')


def _co_mat(ngay, xem_man, ten):
    """{tài khoản: ([[vào, ra]] các lượt dùng CRM, [[giờ, màn, dự án, mã màn]])} trong ngày. ten: {mã dự án: tên} người xem được biết."""
    c, luot, man = su_dung.mo(), {}, {}
    try:
        for r in c.execute('SELECT tk_id,dau,cuoi FROM phien WHERE dau<=? AND cuoi>=? ORDER BY dau', (ngay + 'T23:59:59', ngay)):
            dau, cuoi = max(r['dau'], ngay + 'T00:00:00'), min(r['cuoi'], ngay + 'T23:59:59')
            luot.setdefault(r['tk_id'], []).append([dau[11:16], cuoi[11:16]])
        if xem_man:
            for r in c.execute('SELECT luc,tk_id,ma,man FROM mo WHERE luc>=? AND luc<=? ORDER BY id LIMIT 4000', (ngay, ngay + 'T23:59:59')):
                man.setdefault(r['tk_id'], []).append([r['luc'][11:19], su_dung._goi_ten(r['ma'], r['man']), ten.get(r['ma'], ''), r['man'] if r['ma'] in ten else ''])
    finally:
        c.close()
    return luot, man


def _cong_ngay(ngay):
    """{tài khoản hoặc ('nv', id): (giờ vào, giờ ra, đang tạm dừng)} theo chấm công ngày đó."""
    nv = [dict(r) for r in N.db().execute('SELECT * FROM nhan_vien')]
    nv = [n for n in nv if N.dang_lam(n, ngay)]
    theo = {n['id']: n for n in nv}
    return {theo[i]['tai_khoan_id'] or ('nv', i): (k[ngay]['vao'], k[ngay]['ra'], bool(k[ngay]['dang_dung'])) for i, k in (N.tinh(nv, ngay, ngay) if nv else {}).items()}


@route('GET', '/tt/api/van-phong', vai=('lanh_dao', 'ke_toan'))
def xem(x):
    """?ngay= , bỏ trống là hôm nay."""
    ngay = gom._ngay(x.q.get('ngay'), hom_nay())
    x.q = {**x.q, 'tu': ngay, 'den': ngay}
    ids = {r[0]: r[1] for r in x.db.execute('SELECT ma,id FROM du_an')}
    tq = gom.tong_quan(x, cho=0)  # chỉ lấy danh sách dự án; số của dự án lấy ở dòng dưới
    ds = [d | {'id': ids[d['ma']], 'ky': d.get('ky', {})} for d in [*tq['ds'], *tq['dv']]]
    ma = [d['ma'] for d in ds]
    dang = []  # màn tự hỏi lại đều đặn: đưa ngay số đang có rồi tính lại ở nền, không để người xem chờ dự án chậm nhất
    so_da, viec = toan_canh._hoi_het(ma, ngay, ngay, dang), _viec_het(ma, ngay)
    ten = {'tt': 'Trung tâm', **{d['ma']: d['ten'] for d in ds}}
    nguoi, quan_so = toan_canh._nguoi(x, ds, so_da, ten)
    luot, man = _co_mat(ngay, x.la('chu'), ten)
    cong, nay, cho, ra = _cong_ngay(ngay), ngay == hom_nay(), {}, []
    for p in nguoi:
        if p['tt'] == 'khoa' and not p['tien']:
            continue
        for c in p['cua']:
            cho[c['ma'], c['id']] = len(ra)
        c = cong.get(p['tk'], (None, None, False)) if p['tk'] else (None, None, False)
        ra.append({k: p[k] for k in ('tk', 'ten', 'anh', 'gioi', 'phong', 'chuc', 'viec_nay', 'qua_han', 'khach')} | {
            'tt': p['tt'] if nay else '', 'dang_o': p['dang_o'] if nay else '', 'o_man': p['o_man'] if nay else '', 'cuoi': p['cuoi'][11:16] if nay and p['cuoi'][:10] == ngay else '', 'kiem': [k['phong'] for k in p['kiem']], 'ly_do': (p['cong'] or {}).get('ly_do', '') if nay else '', 'dung': nay and c[2],
            'vao': c[0], 'ra': c[1], 'luot': luot.get(p['tk'], []), 'man': man.get(p['tk'], []), 'cua': [i for i, m in enumerate(ma) if any(k['ma'] == m for k in p['cua'])]})
    sk, khong_gio = [], []
    for p in ra:
        p['lam'] = {}
    for i, d in enumerate(ds):
        v = viec[d['ma']]
        if isinstance(v, dict):
            sk += [[luc, cho.get((d['ma'], ai), -1), loai, i, tien] for loai, dong in v.items() if loai not in ('khong_gio', 'tung_nguoi') for luc, ai, tien in dong]
            khong_gio += [[cho.get((d['ma'], ai), -1), i, don, tien] for ai, don, tien in v.get('khong_gio', [])]
            for ai, so in v.get('tung_nguoi', []):
                if (d['ma'], ai) in cho:
                    ra[cho[d['ma'], ai]]['lam'][i] = so
    if nay:  # mục tiêu, việc được giao là của lúc này, xem lại ngày cũ thì không có
        giao = viec_nhac.cho_van_phong(x.user, [p['tk'] for p in ra])
        for p in ra:
            p['giao'] = giao.get(p['tk'])
    xong = vp_phong.viec_xong(x.user, [p['tk'] for p in ra], ngay)
    for p in ra:
        p['giao_xong'] = xong.get(p['tk'])
    sk.sort(key=lambda s: s[0])
    return {'ngay': ngay, 'nay': nay, 'luc': bay_gio(), 'quan_so': quan_so if nay else None, 'nguoi': ra, 'viec': sk, 'khong_gio': khong_gio,
            'phong': [r[0] for r in N.db().execute('SELECT ten FROM phong ORDER BY id')], 'mo_ta': vp_phong.mo_ta(), 'chung': vp_phong.so_chung(x) if nay else None,
            'du_an': [{'ma': d['ma'], 'ten': d['ten'], 'loi': viec[d['ma']] if isinstance(viec[d['ma']], str) else '', 'nguon': so_da[d['ma']].get('nguon') if isinstance(so_da[d['ma']], dict) else None, 'so': vp_phong.so_du_an(so_da[d['ma']], nay)} for d in ds]}
