"""Kiểm logic của một mục tiêu: nói rõ vấn đề là gì, vì sao đáng lo, sửa thế nào. Chỉ nhắc, không chặn: số sai kiểu thì mt_luu.py chặn lúc lưu.
soi() là hàm thuần, không đọc dữ liệu: nơi gọi đưa sẵn lịch sử, số việc, phần chia con. Người không được thấy số thì không được đưa số vào đây."""
from . import mt_duyet, mt_nhip, mt_so, mt_tien, nen
from . import muc_tieu as T
from . import ns_nen as N
from .nen import Loi, khong_dau, route

NHIEU_MT, NHIEU_KQ = 3, 5  # một người đứng tên quá từng này mục tiêu, kết quả trong một quý là quá nhiều
KHO, DE = 1.5, 1.0  # gấp rưỡi quý tốt nhất là khó tin; không hơn nhịp đang chạy là quá dễ
CAN, GOI = 'can', 'goi'  # nên sửa; gợi ý


def _d(khoa, muc, chu, vi, kq=None, viec='', **k):
    return {'khoa': khoa, 'muc': muc, 'chu': chu, 'vi': vi, 'kq': kq, 'viec': viec, **k}


def _tien(k):
    return mt_tien.la_tien(k['dv'])


def _don_vi(kq):
    for i, k in enumerate(kq):
        if mt_tien.nham_dong(k['dich'], k['dv']) or mt_tien.nham_dong(k['dau'], k['dv']):
            v = mt_tien.sua(k['dich'], k['dv'])
            yield _d('don_vi', CAN, f'"{k["ten"]}" đang ghi {mt_tien.viet(k["dich"])} triệu', f'Có vẻ số này gõ đủ đồng vào ô tính bằng triệu. Đúng ra là {mt_tien.chu(v)}.', i, 'sua_dv', dung=v)
        elif _tien(k) and k['dich'] >= mt_tien.NGHI:
            yield _d('don_vi', GOI, f'"{k["ten"]}" là {mt_tien.chu(k["dich"])}', 'Số rất lớn, xem lại có thừa số 0 không.', i, 'sua')


def _ten_so(ten, kq):
    trong_ten = mt_tien.trong_ten(ten)
    so = [(i, mt_tien.sua(k['dich'], k['dv'])) for i, k in enumerate(kq) if _tien(k) and not k['giu'] and k['nguon'] in ('doanh_so', '')]
    if trong_ten and so and not any(abs(v - t) <= max(t, 1) * .01 for _, v in so for t in trong_ten):
        cac = ' và '.join(dict.fromkeys(mt_tien.chu(v) for _, v in so))
        yield _d('ten_so', CAN, f'Tên ghi {mt_tien.chu(trong_ten[0])}, kết quả ghi {cac}', 'Người đọc không biết đâu mới là đích thật. Chọn một con số rồi sửa cho khớp.', so[0][0], 'sua', dung=trong_ten[0])


def _trung(kq):
    co = {}
    for i, k in enumerate(kq):
        khoa = (k['nguon'], k['ma'], k.get('rieng') or 0) if k['nguon'] else ('', khong_dau(k['ten']).strip(), k['dv'])
        if khoa in co:
            a, b = kq[co[khoa]], k
            khac = a['dich'] != b['dich']
            yield _d('trung', CAN, f'Hai kết quả cùng đo một thứ: "{k["ten"]}"', (f'Một bên đích {T_so(a)}, một bên {T_so(b)}: chỉ một số đúng. ' if khac else '') + 'Bỏ một, thay bằng một chỉ số dẫn tới kết quả hoặc một giới hạn chất lượng.', i, 'sua')
        co.setdefault(khoa, i)


def T_so(k):
    v = mt_tien.sua(k['dich'], k['dv'])
    return mt_tien.chu(v) if _tien(k) else f"{mt_tien.viet(v, 2)}{'' if k['dv'] == '%' else ' '}{k['dv']}"


def _can_bang(cap, kq):
    """Có kết quả cuối thì cần thứ dẫn tới nó, và thứ giữ cho nó không tăng bằng mọi giá."""
    nhom = {('giu' if k['giu'] else mt_so.NHOM.get(k['nguon'], 'dan')) if k['nguon'] or k['giu'] else 'tay' for k in kq}
    co = {k['nguon'] for k in kq}
    if cap == 'ng' or 'chinh' not in nhom:
        return
    dv = co & set(mt_so.DV)
    if not nhom & {'dan', 'tay'}:
        yield _d('thieu_dan', CAN, 'Chỉ có con số cuối, chưa có việc nào dẫn tới nó', 'Tới lúc số cuối chậm thì đã muộn. Thêm một số thay đổi được ngay trong tuần, như ' + ('hạng mục làm đúng hạn.' if dv else 'khách mới, việc chăm khách đúng hẹn.'), None, 'them', them='hm_han' if dv else 'khach_moi')
    if 'giu' not in nhom:
        yield _d('thieu_giu', CAN, 'Chưa có giới hạn giữ chất lượng', 'Hạng mục nhiều mà bị trả lại nhiều thì khách vẫn không hài lòng. Đặt mức duyệt ngay lần đầu không thấp hơn bao nhiêu.' if dv else 'Tăng doanh số mà không chặn tỷ lệ hoàn, tiền quảng cáo thì dễ bán nhiều mà lỗ.', None, 'them', them='hm_lan_dau' if dv else 'hoan', giu=2 if dv else 1)


def _suc(kq, quy, lich, da, le):
    """So đích với nhịp đang chạy và quý tốt nhất từng có."""
    tu, den = mt_so.khoang(quy)
    nay = N.nay()
    for i, k in enumerate(kq):
        l = lich.get((k['nguon'], k['ma']))
        if not l or k['giu'] or k.get('rieng') or mt_tien.nham_dong(k['dich'], k['dv']):
            continue
        ngay, co = mt_nhip.ngay_lam(max(tu, nay), den, le), da.get((k['nguon'], k['ma'])) or 0
        toi, dv = co + l['nhip'] * ngay, {'dv': k['dv'], 'dau': 0}
        if toi > 0 and k['dich'] <= toi * DE:
            yield _d('de', CAN, f'Đích "{k["ten"]}" thấp hơn nhịp đang chạy', f'Giữ nguyên như {min(90, l["ngay"])} ngày qua thì cuối kỳ đã được khoảng {T_so({"dich": round(toi, 1), **dv})}. Đặt cao hơn thì mục tiêu mới có nghĩa.', i, 'sua')
        elif l['tot'] and not mt_so.la_nam(quy) and k['dich'] > l['tot'] * KHO:
            yield _d('kho', CAN, f'Đích "{k["ten"]}" gấp {mt_tien.viet(k["dich"] / l["tot"])} lần quý tốt nhất', f'Quý tốt nhất từng có là {T_so({"dich": l["tot"], **dv})}, {mt_so.chu_ky(l["tot_quy"]).lower()}. Cần nói được điều gì sẽ khác đi, không thì hạ đích.', i, 'sua')
        elif not l['tot'] and toi > 0 and k['dich'] > toi * 3:
            yield _d('kho', GOI, f'Đích "{k["ten"]}" gấp {mt_tien.viet(k["dich"] / toi)} lần nhịp đang chạy', 'Dự án chưa có trọn một quý nào để so. Xem lại bước Cần bao nhiêu trước khi chốt.', i, 'sua')


def _kem(kem):
    """Việc, phần chia con, người đứng tên: những điều chỉ biết khi mục tiêu đã có."""
    if kem.get('viec') == 0:
        yield _d('khong_viec', CAN, 'Chưa có việc nào cho mục tiêu này', 'Mục tiêu không có việc thì tới cuối kỳ vẫn chỉ là con số. Giao ít nhất một việc cho tuần này.', None, 'giao')
    for c in kem.get('chia') or ():
        if c['thieu'] and c['thieu'] > c['dich'] * .02:
            yield _d('con_thieu', CAN, f'Phần chia cho {c["ten"]} còn thiếu {T_so({"dich": c["thieu"], "dv": c["dv"]})}', f'Các phần con cộng lại {T_so({"dich": c["tong"], "dv": c["dv"]})} trên {T_so({"dich": c["dich"], "dv": c["dv"]})}. Ai cũng đạt mà công ty vẫn không đạt.', None, 'chia')
    for ten, mt, so in kem.get('nguoi') or ():
        if mt > NHIEU_MT or so > NHIEU_KQ:
            yield _d('nguoi', GOI, f'{ten} đang đứng tên {mt} mục tiêu, {so} kết quả', 'Một người giữ quá nhiều thứ thì không thứ nào được dồn sức. Chia bớt cho người khác.', None, 'sua')


def _lich_nghi(quy, le):
    """Quý 1 có Tết. Chưa khai ngày nghỉ thì CRM chia đích cả vào những ngày cả nước nghỉ."""
    if quy[5] == '1' and sum(n[5:7] in ('01', '02') and n[5:] != '01-01' for n in le) < 3:
        yield _d('tet', GOI, 'Chưa khai ngày nghỉ Tết của quý này', 'CRM đang chia đích đều cho cả những ngày nghỉ. Khai ngày lễ ở màn Đơn từ, mục Ngày lễ, thì mốc từng tháng sẽ đúng hơn.', None, '')


def soi(m, kq, kem=None):
    """m: {ten, cap, quy}. kq: [{ten, nguon, ma, dv, dau, dich, giu, rieng}]. kem: {lich, da, le, viec, chia, nguoi}, có gì soi nấy."""
    kem = kem or {}
    ds = [*_don_vi(kq), *_ten_so(m['ten'], kq), *_trung(kq), *_can_bang(m['cap'], kq)]
    if kem.get('lich'):
        ds += _suc(kq, m['quy'], kem['lich'], kem.get('da') or {}, kem.get('le') or set())
    ds += _kem(kem)
    if 'le' in kem and kem.get('moi'):
        ds += _lich_nghi(m['quy'], kem['le'])
    return sorted(ds, key=lambda i: i['muc'] != CAN)


def dung_ten(ids, quy):
    """[(tên, số mục tiêu, số kết quả)] những người này đang đứng tên trong kỳ, chỉ mục tiêu đang có hiệu lực."""
    ids = sorted({i for i in ids if i})
    o = ','.join('?' * len(ids))
    mt = dict(nen.db().execute(f'SELECT ai,COUNT(*) FROM muc_tieu WHERE bo=0 AND quy=? AND ai IN({o}) GROUP BY 1', (quy, *ids)).fetchall())
    kq = dict(nen.db().execute(f'SELECT k.ai,COUNT(*) FROM ket_qua k JOIN muc_tieu m ON m.id=k.muc_tieu_id WHERE m.bo=0 AND k.bo=0 AND m.quy=? AND k.ai IN({o}) GROUP BY 1', (quy, *ids)).fetchall())
    ten = {r[0]: r[1] for r in nen.db().execute(f'SELECT id,ten FROM tai_khoan WHERE id IN({o})', ids)}
    return ten, mt, kq


def _ma(v):
    return v if type(v) is int and 0 < v < 1 << 53 else 0


def _nhap_kq(k):
    """Một dòng của bản nháp. Chưa nhập xong số thì bỏ qua, không báo lỗi."""
    if not isinstance(k, dict) or any(type(k.get(i)) not in (int, float) or not abs(k[i]) <= 1e12 for i in ('dau', 'dich')) or type(k.get('giu', 0)) is not int or k.get('giu', 0) not in (0, 1, 2):
        return None
    nguon = str(k.get('nguon') or '')
    if nguon and nguon not in mt_so.NGUON:
        return None
    return {'ten': str(k.get('ten') or '')[:120], 'nguon': nguon, 'ma': str(k.get('ma') or ''), 'dv': mt_so.NGUON[nguon][1] if nguon else str(k.get('dv') or '')[:16], 'dau': float(k['dau']), 'dich': float(k['dich']), 'giu': k.get('giu', 0),
            'rieng': int(bool(k.get('rieng'))), 'ai': _ma(k.get('ai'))}


def _nen_nhap(x, kq, quy, b):
    """Lịch sử, số đã đạt cho các dòng của bản nháp, chỉ lấy ở dự án người gọi được xem."""
    ds, het = T.du_an_dat(x)
    duoc = {d['ma'] for d in ds} | ({''} if het else set())
    cap = {(k['nguon'], k['ma']) for k in kq if k['nguon'] and k['ma'] in duoc and mt_so.NGUON[k['nguon']][4]}
    tu, den = mt_so.khoang(quy)
    da = {c: mt_so.tinh(*c, tu, min(den, N.nay()))[0] for c in cap} if tu <= N.nay() else {}
    ids = {_ma(b.get('ai')), *(k['ai'] for k in kq)}
    ten, mt, so = dung_ten(ids if x.la('chu', *T.DAT) else ids & mt_duyet.de_xuat_duoc(x.user)['nguoi'], quy)  # người đề xuất chỉ biết về người của mình
    moi = not b.get('id')
    them = {}
    for k in kq:
        them[k['ai']] = them.get(k['ai'], 0) + 1
    nguoi = [(t, mt.get(i, 0) + (moi and i == b.get('ai')), so.get(i, 0) + (them.get(i, 0) if moi else 0)) for i, t in ten.items()]
    return {'lich': {c: mt_nhip.lich_su(*c) for c in cap}, 'da': da, 'le': mt_nhip.ngay_le(tu, den), 'nguoi': nguoi, 'moi': moi}


@route('POST', '/tt/api/muc-tieu/kiem')
def kiem(x):
    """Bản nháp như POST /tt/api/muc-tieu: {ds: [{khoa, muc: can|goi, chu, vi, kq: thứ tự kết quả|null, viec, dung?, them?}]}. Không ghi gì."""
    mt_duyet.can_dat(x)
    b, quy = x.body, mt_so.doc_ky(x.body.get('quy'))
    if not isinstance(b.get('kq'), list) or len(b['kq']) > 8:
        raise Loi('Kết quả chưa đúng')
    kq = [k for k in map(_nhap_kq, b['kq']) if k]
    cap = b['cap'] if isinstance(b.get('cap'), str) and b['cap'] in T.CAP else 'cty'
    return {'ds': soi({'ten': str(b.get('ten') or '')[:200], 'cap': cap, 'quy': quy}, kq, _nen_nhap(x, kq, quy, b))}
