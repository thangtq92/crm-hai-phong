"""Phòng phát triển hệ thống 5D (màn #phong-lap-trinh): đội 12 agent và Trưởng dự án theo năm bước và hai cổng duyệt, ai đang giữ việc gì, kẹt ở đâu.

Không có nguồn số riêng: việc đang chạy lấy từ phần Claude báo (phong_claude.py), cổng duyệt lấy từ Duyệt việc và bản đang chờ lên.
Tên luồng bắt đầu bằng [mã agent], ví dụ "[kiem-thu] Soát bảng lương", thì tính đúng agent đó; vai có nhiều người thì thêm số, ví dụ "[lap-trinh-may 2]". Không có thì suy từ bước và chữ trong tên, trả suy=True để màn nói rõ."""
import collections
import datetime as dt
import re

from . import doi_lap_trinh as DOI, goi_thue, nen, phong_claude as P, pl_dau_vao as V, pl_dinh_bien as B, pl_hang as H, so_yeu_cau as S, yc_duyet as Y
from .nen import Loi, lui_ngay, route, rows

MA = {v['ma'] for v in DOI.VAI}
THE = re.compile(r'\s*\[([a-z-]{3,30})(?:\s+(\d{1,2}))?\]\s*')
MAN, KHOA, DUNG = (re.compile(m, re.I) for m in (r'giao diện|\bmàn\b|\bnút\b|\bui\b|\bcss\b|bố cục|hướng dẫn', r'bảo mật|quyền|khóa|tấn công', r'trải nghiệm|\bux\b|dùng thử'))
TRAN, LAU, DON = 6, 90, B.MOI  # việc mỗi agent trả ra; quá chừng này phút không nhúc nhích là đứng lâu; giữ hơn chừng này việc là dồn


def cua_ai(r):
    """(mã agent, tên việc đã bỏ thẻ, có phải suy ra không) của một luồng."""
    t = THE.match(r['ten'])
    if t and t.group(1) in MA:
        return t.group(1), r['ten'][t.end():] or r['ten'], False
    ten, b = r['ten'], r['buoc']
    if b == 'soat':
        ma = 'bao-mat' if KHOA.search(ten) else 'trai-nghiem' if DUNG.search(ten) else 'kiem-thu'
    elif b in ('viet', 'xong', 'loi'):
        ma = 'lap-trinh-man' if MAN.search(ten) else 'lap-trinh-may'
    else:
        ma = {'doc': 'phan-tich-nghiep-vu', 'kiem': 'kiem-thu', 'day': 'dua-len', 'ghep': 'pho-xay-dung'}.get(b, 'truong')
    return ma, ten, True


def _phut(luc):
    return max(0, int((dt.datetime.now() - dt.datetime.fromisoformat(luc)).total_seconds() // 60))


def theo_vai(luong, cu):
    """{mã: {dang, cho, hong, xong, ds:[{ten, buoc, tu, luc, ghi, phut, suy}]}}. Claude im quá lâu thì việc đang chạy không còn tính là đang làm."""
    kq = {m: {'dang': 0, 'cho': 0, 'hong': 0, 'xong': 0, 'ds': []} for m in MA}
    for r in luong:
        ma, ten, suy = cua_ai(r)
        o, b = kq[ma], r['buoc']
        loai = 'xong' if b in P.XONG else 'hong' if b == 'loi' else 'cho' if b == 'cho' or cu else 'dang'
        o[loai] += 1
        if loai != 'xong' and len(o['ds']) < TRAN:
            o['ds'].append({'ten': ten, 'buoc': b, 'loai': loai, 'tu': r['tu'], 'luc': r['luc'], 'ghi': r['ghi'], 'phut': _phut(r['tu']), 'suy': suy})
    return kq


def _dang_co(luong, cu):
    """{mã: số người của vai đó đang chạy}. Hai luồng cùng thẻ là một người, "[lap-trinh-may 2]" là người thứ hai."""
    co = collections.defaultdict(set)
    for r in luong:
        if not cu and r['buoc'] in P.LAM:
            t = THE.match(r['ten'])
            co[cua_ai(r)[0]].add(t.group(2) or '1' if t else '1')
    return {m: len(s) for m, s in co.items()}


def quan_so(vai, luong, cu):
    """Mỗi vai cần mấy người: việc đang giữ (thật) cộng việc đã duyệt, sẵn sàng giao mà đội đề xuất có vai đó."""
    san = [v for v in V.gom() if v['ngan'] == 'san']
    ma_ = V._doc_ma() if san else None
    sap = [V.doi(v['chu'], v['mang'])['vai'] for v in san]
    viec, co = B.dem(sap), _dang_co(luong, cu)
    # đang viết thì mỗi luồng đã là một chỗ riêng; việc sắp giao thì theo chức năng được nhắc tên
    nhom = sum(vai[m]['dang'] for m in B.VIET) + B.tach([V.cho_sua(ma_, v['chu']) for v in san])
    phut = collections.defaultdict(list)
    for r in luong:  # chỉ tính luồng ghi rõ [mã agent], suy ra thì không đủ chắc để lấy làm số đo
        if r['buoc'] in P.XONG and not (a := cua_ai(r))[2]:
            phut[a[0]].append((dt.datetime.fromisoformat(r['luc']) - dt.datetime.fromisoformat(r['tu'])).total_seconds() / 60)
    for m, o in vai.items():
        viec[m] += o['dang'] + o['hong'] + (0 if cu else o['cho'])
    return {m: r | {'co': co.get(m, 0)} for m, r in B.tinh(viec, nhom, B.moi_viec(phut)).items()}, len(sap)


def bay_ngay():
    """Số thật của 7 ngày: lượt kiểm đạt, hỏng; phần ghép. Chưa từng báo thì trả None, không thay bằng 0."""
    r = rows(nen.db().execute("SELECT COALESCE(SUM(kieu='kiem'),0) dat,COALESCE(SUM(kieu='loi' AND chu GLOB 'Kiểm *: hỏng'),0) hong,COALESCE(SUM(kieu='ghep'),0) ghep,COUNT(*) n FROM pc_vua WHERE luc>=?", (lui_ngay(7),)))[0]
    return {k: r[k] if r['n'] else None for k in ('dat', 'hong', 'ghep')}


def nghen(vai, yc, gl, vuong, cu):
    """Tối đa 5 chỗ kẹt và cách gỡ, nặng trước. Chỉ nói điều có số chứng minh."""
    ten = {v['ma']: v['ten'] for v in DOI.VAI}
    ds = [('do', f'Bản mới chưa lên được: {vuong}', 'Mở Sức khỏe hệ thống để xem chỗ vướng', P.O_GOLIVE)] if gl['tt'] == 'vuong' else []
    ds += [('do', f"{ten[m]}: {r['ten']} đang hỏng", 'Trả lại đúng người làm, sửa xong mới soát tiếp', '#phong-claude') for m in ten for r in vai[m]['ds'] if r['loai'] == 'hong']
    ds += [('do', f"{yc['gap']} việc gấp chưa làm", 'Duyệt trước để đội nhận ngay', P.O_DUYET)] if yc['gap'] else []
    ds += [('vang', f"Bản {gl['cho']} đang chờ ở cổng 2", 'Bấm Duyệt đưa lên thì bản mới chạy thật', P.O_GOLIVE)] if gl['cho'] else []
    ds += [('vang', f"{yc['moi']} yêu cầu đang chờ ở cổng 1", 'Duyệt thì đội mới bắt đầu làm', P.O_DUYET)] if yc['moi'] else []
    if not cu:
        ds += [('vang', f'{ten[m]} đang giữ {vai[m]["dang"]} việc cùng lúc', f'Thêm người hoặc giãn việc, mỗi người tối đa {DON} việc một lúc', '#phong-claude') for m in ten if vai[m]['dang'] > DON]
        ds += [('vang', f"{ten[m]}: {r['ten']} chưa đổi bước hơn {LAU} phút", 'Hỏi lại xem kẹt gì, hoặc chia nhỏ việc', '#phong-claude') for m in ten for r in vai[m]['ds'] if r['loai'] == 'dang' and _phut(r['luc']) > LAU]
    ds += [('', f'{yc["duyet"]} việc đã duyệt, chưa ai nhận', 'Bấm vào đây, chọn việc rồi bấm Giao cho đội', P.O_DUYET + '&ngan=hang')] if yc['duyet'] else []
    ds.sort(key=lambda r: ('do', 'vang', '').index(r[0]))
    return [{'muc': m, 'chu': c[:200], 'cach': g, 'dich': o} for m, c, g, o in ds[:5]]


def tong():
    bao_luc, ds_ban, yc = P._bao(nen.db()).get('bao_luc', ''), P.cac_ban(), P.yeu_cau()
    cu, (_, luong, _t), (gl, vuong) = P.da_cu(bao_luc), P.phien_luong(), P.golive_nay(ds_ban)
    vai, tuan = theo_vai(luong, cu), lui_ngay(7)
    quan, sap = quan_so(vai, luong, cu)
    hs = H.ho_so()
    bay = bay_ngay() | {'ban': sum(b['luc'] >= tuan for b in ds_ban) if ds_ban else None}
    buoc = collections.Counter()
    for v in DOI.VAI:
        if v['buoc']:
            buoc[v['buoc'][-1] if v['ma'] == 'trai-nghiem' else v['buoc'][0]] += vai[v['ma']]['dang']
    return {'luc': nen.bay_gio(), 'bao_luc': bao_luc, 'cu': cu, 'vai': [v | {'nay': vai[v['ma']], 'quan': quan[v['ma']], 'ho_so': hs.get(v['ma'])} for v in DOI.VAI], 'luat_hang': H.luat(), 'yc': {'loai': Y.LOAI, 'uu': Y.UU}, 'quan_so': {'nguoi': sum(r['nguoi'] for r in quan.values()), 'sap': sap, 'moi': B.MOI},
            'buoc': [{'so': s, 'ten': t, 'phong': p, 'ra': r, 'dang': buoc[s]} for s, t, p, r in DOI.BUOC],
            'cong': [{'so': s, 'ten': t, 'phong': p, 'sau': sau, 'mo_ta': m, 'cho': yc['moi'] if s == 1 else int(bool(gl['cho'])), 'dich': P.O_DUYET if s == 1 else P.O_GOLIVE} for s, t, p, sau, m in DOI.CONG],
            'golive': gl, 'bay_ngay': bay, 'nghen': nghen(vai, yc, gl, vuong, cu)}


@route('GET', '/tt/api/phong-lap-trinh', vai=('chu',))
def xem(x):
    """-> {luc, bao_luc, cu, vai, luat_hang, buoc, cong, golive, bay_ngay, nghen}, xem DOC.md."""
    if goi_thue.LA_KHACH or not S.duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)
    return tong()
