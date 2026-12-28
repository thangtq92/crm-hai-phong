"""Báo cáo sáng, phần chọn việc: gom số đã có ở Tổng quan 360, mục tiêu tháng, đề xuất tự động và Kiểm tra dữ liệu, xếp theo số tiền, lấy nhiều nhất SO_VIEC việc.

Chỉ so các ngày đã trọn (tới hết hôm qua). Câu chỉ nói chuyện gì đang lệch, không nói vì sao. Việc dưới mức TOI_THIEU thì không đưa vào, ít việc thì hiện ít, không độn.
Mỗi việc: {da, ten_da, loai, cau, tien, chu (số tiền đó là gì), duong, nut, chua_chot (câu, '' nếu số đã chốt), can (quyền phải có trong dự án, để kiểm lại lúc mở)}."""
import datetime as dt

from . import du_an, goi_thue, gom, kiem_so, nen, phan_luong, su_dung, tai_khoan
from . import toan_canh as tc
from .nen import rows

SO_VIEC, SO_NGAY, TOI_THIEU = 3, 7, 1_000_000
CHO_DX, CHO_QUYEN = 25, 4  # giây chờ dự án tính đề xuất, chờ dự án trả lời quyền
# Phép Kiểm tra dữ liệu nói cùng chuyện với đề xuất đơn để lâu: chỉ giữ một
CHU_DE_KIEM = {'don_dung_yen': 'treo:cho', 'thieu_hang': 'treo:cho', 'giao_vuong': 'treo:giao', 'don_tre': 'treo:giao'}


def _lui(ngay, n):
    return (dt.date.fromisoformat(ngay) - dt.timedelta(days=n)).isoformat()


def ngay_ngan(s):
    return f'{int(s[8:10])}/{int(s[5:7])}'


# ---------- Ai được xem dự án nào ----------
def cac_du_an(tat=()):
    """Dự án bán hàng đang bật, chưa bị tắt riêng ở báo cáo sáng."""
    return [d for d in du_an.danh_sach() if d['bat'] and d['trang_thai'] != 'thieu' and d['loai'] != 'dich_vu' and d['ma'] not in tat]


def duoc_xem(u, tat=()):
    """{mã: tên} những dự án người này được xem số lúc này. Chủ hệ thống xem hết, Giám đốc chỉ xem dự án của mình."""
    return {d['ma']: d['ten'] for d in cac_du_an(tat) if u['vai_he_thong'] == 'chu' or u['vai_he_thong'] == 'lanh_dao' and tai_khoan.la_thanh_vien(u['id'], d['ma'])}


def _ho_so(uids):
    """{mã dự án: {tài khoản: id người trong dự án đó}}, chỉ người đang vào được dự án."""
    kq = {}
    if uids:
        for ma, tk, ng in nen.db().execute(f"""SELECT d.ma,v.tai_khoan_id,v.nguoi_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id
                WHERE v.mo=1 AND v.nguoi_id IS NOT NULL AND d.bat=1 AND v.tai_khoan_id IN({','.join('?' * len(uids))})""", list(uids)):
            kq.setdefault(ma, {})[tk] = ng
    return kq


def _hoi_quyen(ho_so, uid, cac_ma):
    """{mã: tập quyền của người này ở dự án}, None nếu dự án không trả lời. Không có hồ sơ trong dự án thì không có quyền gì."""
    can = [ma for ma in cac_ma if uid in ho_so.get(ma, {})]
    kq = phan_luong.hoi(can, lambda ma: du_an.goi(ma, 'GET', f'/noi-bo/viec-sang?ai={ho_so[ma][uid]}&quyen=1', cho=CHO_QUYEN), CHO_QUYEN, 'Báo cáo sáng')
    return {ma: set() if ma not in can else None if isinstance(kq[ma], str) else set((kq[ma]['nguoi'].get(str(ho_so[ma][uid])) or {}).get('quyen', ())) for ma in cac_ma}


def loc(u, viec, tat=()):
    """Kiểm lại quyền ngay lúc này: ([(số thứ tự, việc)] còn được xem, số việc đang ẩn vì chưa hỏi được quyền ở dự án)."""
    cua, con, an = duoc_xem(u, tat), [], 0
    hoi = sorted({v['da'] for v in viec if v['can'] and v['da'] in cua})
    quyen = _hoi_quyen(_ho_so([u['id']]), u['id'], hoi) if hoi else {}
    for i, v in enumerate(viec):
        if v['da'] not in cua:
            continue
        q = quyen.get(v['da']) if v['can'] else ()
        if q is None:
            an += 1
        elif all(set(n) & set(q) for n in v['can']):
            con.append((i, v))
    return con, an


# ---------- Hỏi số một lượt, dùng chung cho mọi người nhận ----------
def lay_chung(uids, hom, tat=()):
    """{so, kiem, dx: {mã: kết quả hoặc câu báo lỗi (chữ)}}. Mỗi dự án chỉ bị hỏi một lần dù có bao nhiêu người nhận."""
    cac, tu, den, ho_so = [d['ma'] for d in cac_du_an(tat)], _lui(hom, SO_NGAY), _lui(hom, 1), _ho_so(uids)
    co_kiem = bool(goi_thue.loc_man(['kiem-so']))
    hoi_dx = lambda ma: du_an.goi(ma, 'GET', f"/noi-bo/viec-sang?ai={','.join(map(str, ho_so[ma].values()))}&den={den}", cho=CHO_DX)  # noqa: E731
    return {'so': tc._hoi_het(cac, tu, den), 'kiem': kiem_so._hoi_het(cac) if co_kiem else {}, 'ho_so': ho_so,
            'dx': phan_luong.hoi([ma for ma in cac if ma in ho_so], hoi_dx, CHO_DX, 'Báo cáo sáng')}


# ---------- Số đã chốt chưa ----------
def _luc_may(luc):
    """Mốc giờ của dự án đổi về giờ máy này, '' nếu trống hoặc hỏng."""
    try:
        t = dt.datetime.fromisoformat(str(luc))
    except ValueError:
        return ''
    return (t.astimezone().replace(tzinfo=None) if t.tzinfo else t).isoformat(timespec='seconds')


def chua_chot(hom, luc_gom, s):
    """Vì sao số tới hết hôm qua chưa chốt, '' nếu đã chốt. Lấy lần cuối trước 0 giờ hôm nay thì hôm qua còn thiếu đơn; đơn chờ xác nhận thì chưa cộng doanh số."""
    pos, cho = s.get('pos'), ((s.get('nguon') or {}).get('cho') or {}).get('so') or 0
    moc = [luc_gom or ''] + ([_luc_may(pos.get('luc'))] if pos else [])
    if min(moc) < hom:
        return f'số mới lấy tới {min(moc)[11:16]} ngày {ngay_ngan(min(moc))}' if min(moc) else 'chưa lấy đủ số hôm qua'
    return f'còn {cho} đơn chờ xác nhận' if cho else ''


# ---------- Chọn ----------
def _tu_so(d, s, sosanh, thang, qua_thang, ky, man):
    """Việc thấy được từ Tổng quan 360 và mục tiêu tháng: doanh số giảm, quảng cáo dưới hòa vốn, dự báo thiếu mục tiêu. Ngưỡng giống mục Cần chú ý của Tổng quan."""
    a, ma, o_tq = (s.get('nay') or {}).get('ads') or {}, d['ma'], f'#tong-quan?{ky}'
    mau = a['don'] if a.get('don') is not None else (s.get('nay') or {}).get('don') or 0
    if a.get('chi') and a.get('roas') is not None and a.get('hoa_von') and mau >= tc.MAU and a['roas'] < a['hoa_von']:
        n = a.get('ngay')
        yield 'ads', 'Quảng cáo 7 ngày qua chưa đủ hòa vốn', a['chi'] * (1 - a['roas'] / a['hoa_von']), 'chi quá mức hòa vốn', man(ma, ky, 'dao-ads', 'ads-pos', 'mkt-quang-cao') or o_tq, 'Xem quảng cáo', \
            f'mới có số của {n} trên {SO_NGAY} ngày' if n is not None and n < SO_NGAY else ''
    if ma in sosanh:
        moi, cu, don_cu, _ = sosanh[ma]
        if don_cu >= tc.MAU and moi <= cu * .7:
            yield 'doanh_so', 'Doanh số 7 ngày qua thấp hơn hẳn kỳ trước', cu - moi, 'thấp hơn kỳ trước', o_tq, 'Xem doanh số', ''
    if thang and thang['muc_tieu'] and thang['du_bao'] is not None and qua_thang >= 3 and thang['du_bao'] < thang['muc_tieu'] * .95:
        yield 'doanh_so', 'Giữ nhịp này thì tháng này chưa đạt mục tiêu', thang['muc_tieu'] - thang['du_bao'], 'còn thiếu, theo dự báo', '#tong-quan?ky=thang', 'Xem tiến độ', ''


def _tu_de_xuat(ma, dx, man):
    ky = f"ky=chon&tu={dx['tu']}&den={dx['den']}"
    for v in dx['ds']:
        duong = man(ma, 'muc=tuy-chinh&' + ky, 'bao-cao') or (man(ma, 'status=' + ('cho' if v['treo'] == 'cho' else 'van_chuyen'), 'don') if v['treo'] else '')
        if duong:  # dự án tắt màn Báo cáo thì không có chỗ mở ra xem, nên không nêu
            yield 'treo:' + v['treo'] if v['treo'] else 'doanh_so' if v['loai'] == 'doi' else v['loai'], v['cau'], v['tien'], v['chu'], duong, 'Xem đơn' if v['treo'] else 'Xem báo cáo', v['can']


def _tu_kiem(ma, k, hom):
    cu = '' if (k.get('luc') or '')[:10] >= hom else f"kiểm lần cuối ngày {ngay_ngan(k['luc'])}" if k.get('luc') else 'chưa kiểm sáng nay'
    for p in k['ds']:
        if p.get('muc') == 'nguy' and p.get('tt') == 'co' and p.get('tien'):
            yield CHU_DE_KIEM.get(p['ma'], 'kiem:' + p['ma']), p['ten'], abs(p['tien']), 'liên quan', f"#kiem-so?da={ma}&ma={p['ma']}", 'Xem từng dòng', cu


def xep(viec):
    """Mỗi chuyện của một dự án giữ một dòng nặng nhất, bỏ khoản nhỏ, xếp theo tiền, lấy nhiều nhất SO_VIEC."""
    ra, da = [], set()
    for v in sorted(viec, key=lambda v: (-v['tien'], v['da'], v['loai'], v['cau'])):
        if v['tien'] >= TOI_THIEU and (v['da'], v['loai']) not in da:
            da.add((v['da'], v['loai']))
            ra.append(v)
    return ra[:SO_VIEC]


def cua_nguoi(u, hom, chung, tat=()):
    """(các việc của người này, tên những dự án chưa lấy đủ số). Chỉ đụng tới dự án người này được xem."""
    tu, den = _lui(hom, SO_NGAY), _lui(hom, 1)
    x = nen.Ctx(u, {}, {'tu': tu, 'den': den}, b'', '')
    cua, ids = duoc_xem(u, tat), {r['ma']: r['id'] for r in rows(nen.db().execute('SELECT id,ma FROM du_an'))}
    ds = [d | {'id': ids[d['ma']]} for d in gom.tong_quan(x, cho=0)['ds'] if d['ma'] in cua]
    dat, co_man, ky = tc._dat(), su_dung.ten_man(), f'ky=chon&tu={tu}&den={den}'
    sosanh = tc._so_sanh(x, [d for d in ds if not d['truoc_thieu']], tu, den)
    thang = {t['ma']: t for t in tc._thang(x, ds, lambda ma: tc.DAT0 | dat.get(ma, {}))['theo']}
    viec, thieu = [], []
    for d in ds:
        ma, ten = d['ma'], d['ten']
        s, dx, k = (chung[i].get(ma, {}) for i in ('so', 'dx', 'kiem'))
        vao = u['id'] in chung['ho_so'].get(ma, {})

        def man(ma, q, *cac, vao=vao):
            m = next((m for m in cac if m in co_man.get(ma, {})), '') if vao else ''
            return m and f'/{ma}/#{m}?{q}'

        def them(loai, cau, tien, chu, duong, nut, can=(), chot='', ma=ma, ten=ten):
            viec.append({'da': ma, 'ten_da': ten, 'loai': loai, 'cau': cau, 'tien': round(tien), 'chu': chu, 'duong': duong, 'nut': nut, 'can': list(can), 'chua_chot': chot})
        if any(isinstance(i, str) for i in (s, k)) or vao and isinstance(dx, str) or d['luc'][:10] < hom:
            thieu.append(ten)
        chot = chua_chot(hom, d['luc'], s if isinstance(s, dict) else {})
        for loai, cau, tien, chu, duong, nut, rieng in _tu_so(d, s if isinstance(s, dict) else {}, sosanh, thang.get(ma), int(hom[8:]) - 1, ky, man):
            them(loai, cau, tien, chu, duong, nut, chot=', '.join(c for c in (rieng, chot) if c))
        cua_toi = dx['nguoi'].get(str(chung['ho_so'][ma][u['id']])) if vao and isinstance(dx, dict) and dx else None
        if cua_toi and 'ds' in cua_toi:
            for loai, cau, tien, chu, duong, nut, can in _tu_de_xuat(ma, cua_toi, man):
                them(loai, cau, tien, chu, duong, nut, can, chot)
        if isinstance(k, dict) and k:
            for loai, cau, tien, chu, duong, nut, cu in _tu_kiem(ma, k, hom):
                them(loai, cau, tien, chu, duong, nut, chot=cu)
    return xep(viec), thieu
