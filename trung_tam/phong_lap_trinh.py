"""Phòng Công nghệ 5D (màn #phong-lap-trinh): đội 12 agent và Trưởng dự án theo năm bước và hai cổng duyệt, ai đang giữ việc gì, kẹt ở đâu.

Không có nguồn số riêng: việc đang chạy lấy từ phần Claude báo (phong_claude.py), cổng duyệt lấy từ Duyệt việc và bản đang chờ lên.
Tên luồng bắt đầu bằng [mã agent], ví dụ "[kiem-thu] Soát bảng lương", thì tính đúng agent đó; vai có nhiều người thì thêm số, ví dụ "[lap-trinh-may 2]". Không có thì suy từ bước và chữ trong tên, trả suy=True để màn nói rõ.
Việc đang chờ mà không ghi ai thì là việc chưa giao cho ai, không dồn cho Trưởng dự án. Phiên quá lâu không gửi tin là đã im, việc dở của nó là mất tin; phiên vừa báo là đang nghỉ thì việc dở của nó là đang chờ.
Agent chạy thật do máy tự ghi (pl_bang_chung.py), không trông vào người viết nhớ gắn thẻ."""
import collections
import datetime as dt
import re
from urllib.parse import quote

from . import doi_lap_trinh as DOI, goi_thue, nen, nv_ai_ca_cn as CN, phong_claude as P, pl_bang_chung as BC, pl_dau_vao as V, pl_dinh_bien as B, pl_hang as H, so_yeu_cau as S, yc_duyet as Y
from .nen import Loi, lui_ngay, route, rows

MA = {v['ma'] for v in DOI.VAI}
THE = re.compile(r'\s*\[([a-z-]{3,30})(?:\s+(\d{1,2}))?\]\s*')
MAN, KHOA, DUNG = (re.compile(m, re.I) for m in (r'giao diện|\bmàn\b|\bnút\b|\bui\b|\bcss\b|bố cục|hướng dẫn', r'bảo mật|quyền|khóa|tấn công', r'trải nghiệm|\bux\b|dùng thử'))
CHUA = 40  # số việc chưa giao trả ra, nhiều hơn thì màn nói còn bao nhiêu
TRAN, LAU, DON = 6, 90, B.MOI  # việc mỗi agent trả ra; quá chừng này phút không nhúc nhích là đứng lâu; giữ hơn chừng này việc là dồn


def cua_ai(r):
    """(mã agent, tên việc đã bỏ thẻ, có phải suy ra không) của một luồng. Mã '' là chưa giao cho ai."""
    t = THE.match(r['ten'])
    if t and t.group(1) in MA:
        return t.group(1), r['ten'][t.end():] or r['ten'], False
    ten, b = r['ten'], r['buoc']
    if b == 'soat':
        ma = 'bao-mat' if KHOA.search(ten) else 'trai-nghiem' if DUNG.search(ten) else 'kiem-thu'
    elif b in ('viet', 'xong', 'loi'):
        ma = 'lap-trinh-man' if MAN.search(ten) else 'lap-trinh-may'
    else:
        ma = {'doc': 'phan-tich-nghiep-vu', 'kiem': 'kiem-thu', 'day': 'dua-len', 'ghep': 'pho-xay-dung'}.get(b, '')
    return ma, ten, True


def _phut(luc):
    return max(0, int((dt.datetime.now() - dt.datetime.fromisoformat(luc)).total_seconds() // 60))


def con_bao(cu):
    """{mã phiên: có đang chạy không} của các phiên còn gửi tin trong IM phút. Tính theo giờ nhận tin cuối, không theo tình trạng: phiên đang nghỉ vẫn là còn báo."""
    im = (dt.datetime.now() - dt.timedelta(minutes=P.IM)).isoformat(timespec='seconds')
    return {} if cu else {r['ma']: r['tt'] == 'chay' for r in rows(nen.db().execute('SELECT ma,tt FROM pc_phien WHERE nhan>=? LIMIT ?', (im, P.GIU_PHIEN)))}


def ghi_im(luong, song):
    """Thêm cho từng luồng: im là phiên của nó quá lâu không báo, nghi là phiên còn báo nhưng đang nghỉ."""
    return [r | {'im': r['phien'] not in song, 'nghi': song.get(r['phien']) is False} for r in luong]


def _dang(r):
    """Luồng ở bước làm của phiên đang chạy."""
    return r['buoc'] in P.LAM and not r['im'] and not r['nghi']


def theo_vai(luong):
    """{mã: {dang, doan, may, cho, hong, xong, im, suy, ds:[{ten, buoc, loai, tu, luc, ghi, phut, suy, may}]}}. im: phiên im giữa chừng, mất tin. suy: bao nhiêu việc chưa xong là suy ra người làm.
    Trong dang: doan là đoán người làm, may là lượt máy ghi chưa có tin xong; phần còn lại mới là chắc đang làm."""
    kq = {m: {'dang': 0, 'doan': 0, 'may': 0, 'cho': 0, 'hong': 0, 'xong': 0, 'im': 0, 'suy': 0, 'ds': []} for m in MA}
    for r in luong:
        ma, ten, suy = cua_ai(r)
        if not ma:
            continue
        o, b = kq[ma], r['buoc']
        loai = 'xong' if b in P.XONG else 'hong' if b == 'loi' else 'cho' if b == 'cho' else 'im' if r['im'] else 'cho' if r['nghi'] else 'dang'
        o[loai] += 1
        o['suy'] += suy and loai != 'xong'
        o['may' if r.get('may') else 'doan'] += loai == 'dang' and (suy or r.get('may', False))
        if loai != 'xong':
            o['ds'].append({'ten': ten, 'buoc': b, 'loai': loai, 'tu': r['tu'], 'luc': r['luc'], 'ghi': r['ghi'], 'phut': _phut(r['tu']), 'suy': suy, 'may': r.get('may', False)})
    for o in kq.values():  # việc hỏng, việc chắc đang làm đứng trước để không bị cắt mất
        o['ds'] = sorted(o['ds'], key=lambda r: (r['loai'] != 'hong', r['loai'] != 'dang' or r['suy'] or r['may']))[:TRAN]
    return kq


def chua_giao(luong, phien):
    """Việc Claude báo là đang chờ mà không ghi agent nào: {so, im: bao nhiêu việc của phiên đã im, ds}, mới nhất trước."""
    ten = {p['ma']: p['ten'] for p in phien}
    ds = sorted((r for r in luong if not cua_ai(r)[0]), key=lambda r: r['luc'], reverse=True)
    return {'so': len(ds), 'im': sum(r['im'] for r in ds), 'ds': [{'ten': r['ten'], 'phien': ten.get(r['phien'], ''), 'dich': '#phong-claude?phien=' + quote(r['phien'], safe=''), 'tu': r['tu'], 'luc': r['luc'], 'ghi': r['ghi'], 'im': r['im']} for r in ds[:CHUA]]}


def bang_chung(luong):
    """(luồng kèm lượt máy ghi đang chạy, {mã: bằng chứng}, số của cả đội). Chỉ luồng có thẻ mới là bằng chứng, luồng suy ra thì không."""
    may, khong_ro = BC.luot()
    the, bao = collections.Counter(), {}
    for r in luong:
        ma, _ten, suy = cua_ai(r)
        if not suy and r['buoc'] != 'cho':
            bao[ma] = max(bao.get(ma, ''), r['luc'])
            the[ma] += _dang(r)
    that, tong_ = BC.tinh(map(S.da_len, S.doc()), may, bao)
    return luong + [r | {'im': False, 'nghi': False} for r in BC.dang_chay(may, the)], that, tong_ | {'luot': sum(r['n'] for r in may.values()) + khong_ro, 'khong_ro': khong_ro}


def _dang_co(luong):
    """{mã: số người của vai đó đang chạy}. Hai luồng cùng thẻ là một người, "[lap-trinh-may 2]" là người thứ hai, mỗi lượt máy ghi là một người riêng."""
    co = collections.defaultdict(set)
    for i, r in enumerate(luong):
        if _dang(r):
            t = THE.match(r['ten'])
            co[cua_ai(r)[0]].add(f'may {i}' if r.get('may') else t.group(2) or '1' if t else '1')
    return {m: len(s) for m, s in co.items()}


def quan_so(vai, luong):
    """Mỗi vai cần mấy người: việc đang giữ (thật) cộng việc đã duyệt, sẵn sàng giao mà đội đề xuất có vai đó."""
    san = [v for v in V.gom() if v['ngan'] == 'san']
    ma_ = V._doc_ma() if san else None
    sap = [V.doi(v['chu'], v['mang'])['vai'] for v in san]
    viec, co = B.dem(sap), _dang_co(luong)
    # đang viết thì mỗi luồng đã là một chỗ riêng; việc sắp giao thì theo chức năng được nhắc tên
    nhom = sum(vai[m]['dang'] for m in B.VIET) + B.tach([V.cho_sua(ma_, v['chu']) for v in san])
    phut = collections.defaultdict(list)
    for r in luong:  # chỉ tính luồng ghi rõ [mã agent], suy ra thì không đủ chắc để lấy làm số đo
        if r['buoc'] in P.XONG and not (a := cua_ai(r))[2]:
            phut[a[0]].append((dt.datetime.fromisoformat(r['luc']) - dt.datetime.fromisoformat(r['tu'])).total_seconds() / 60)
    for m, o in vai.items():
        viec[m] += o['dang'] + o['hong'] + o['cho']
    return {m: r | {'co': co.get(m, 0)} for m, r in B.tinh(viec, nhom, B.moi_viec(phut)).items()}, len(sap)


def bay_ngay():
    """Số thật của 7 ngày: lượt kiểm đạt, hỏng; phần ghép. Chưa từng báo thì trả None, không thay bằng 0."""
    r = rows(nen.db().execute("SELECT COALESCE(SUM(kieu='kiem'),0) dat,COALESCE(SUM(kieu='loi' AND chu GLOB 'Kiểm *: hỏng'),0) hong,COALESCE(SUM(kieu='ghep'),0) ghep,COUNT(*) n FROM pc_vua WHERE luc>=?", (lui_ngay(7),)))[0]
    return {k: r[k] if r['n'] else None for k in ('dat', 'hong', 'ghep')}


def nghen(vai, yc, gl, vuong, cu):
    """Tối đa 5 chỗ kẹt và cách gỡ, nặng trước. Chỉ nói điều có số chứng minh."""
    ten = {v['ma']: f"{v['nguoi']} ({v['ten']})" for v in DOI.VAI}
    chac = {m: o['dang'] - o['doan'] - o['may'] for m, o in vai.items()}  # mỗi lượt máy ghi là một người riêng, không cộng thành việc của một người
    ds = [('do', f'Bản mới chưa lên được: {vuong}', 'Mở Sức khỏe hệ thống để xem chỗ vướng', P.O_GOLIVE)] if gl['tt'] == 'vuong' else []
    ds += [('do', f"{ten[m]}: {r['ten']} đang hỏng", 'Trả lại đúng người làm, sửa xong mới soát tiếp', '#phong-claude') for m in ten for r in vai[m]['ds'] if r['loai'] == 'hong']
    ds += [('do', f"{yc['gap']} việc gấp chưa làm", 'Duyệt trước để đội nhận ngay', P.O_DUYET)] if yc['gap'] else []
    ds += [('vang', f"Bản {gl['cho']} đang chờ ở cổng 2", 'Bấm Duyệt đưa lên thì bản mới chạy thật', P.O_GOLIVE)] if gl['cho'] else []
    ds += [('vang', f"{yc['moi']} yêu cầu đang chờ ở cổng 1", 'Duyệt thì đội mới bắt đầu làm', P.O_DUYET)] if yc['moi'] else []
    if not cu:
        ds += [('vang', f'{ten[m]} đang giữ {chac[m]} việc cùng lúc', f'Thêm người hoặc giãn việc, mỗi người tối đa {DON} việc một lúc', '#phong-claude') for m in ten if chac[m] > DON]
        ds += [('vang', f"{ten[m]}: {r['ten']} chưa đổi bước hơn {LAU} phút", 'Hỏi lại xem kẹt gì, hoặc chia nhỏ việc', '#phong-claude') for m in ten for r in vai[m]['ds'] if r['loai'] == 'dang' and not r['may'] and _phut(r['luc']) > LAU]
    ds += [('', f'{yc["duyet"]} việc đã duyệt, chưa ai nhận', 'Bấm vào đây, chọn việc rồi bấm Giao cho đội', P.O_DUYET + '&ngan=hang')] if yc['duyet'] else []
    ds.sort(key=lambda r: ('do', 'vang', '').index(r[0]))
    return [{'muc': m, 'chu': c[:200], 'cach': g, 'dich': o} for m, c, g, o in ds[:5]]


def tong():
    bao_luc, ds_ban, yc = P._bao(nen.db()).get('bao_luc', ''), P.cac_ban(), P.yeu_cau()
    cu, (phien, luong, _t), (gl, vuong) = P.da_cu(bao_luc), P.phien_luong(), P.golive_nay(ds_ban)
    luong, that, ca_doi = bang_chung(ghi_im(luong, con_bao(cu)))
    vai, tuan = theo_vai(luong), lui_ngay(7)
    quan, sap = quan_so(vai, luong)
    hs, ca = H.ho_so(), {} if goi_thue.LA_KHACH else CN.so_ca()
    bay = bay_ngay() | {'ban': sum(b['luc'] >= tuan for b in ds_ban) if ds_ban else None}
    buoc = collections.Counter()
    for v in DOI.VAI:
        if v['buoc']:
            buoc[v['buoc'][-1] if v['ma'] == 'trai-nghiem' else v['buoc'][0]] += vai[v['ma']]['dang']
    return {'luc': nen.bay_gio(), 'bao_luc': bao_luc, 'cu': cu, 'vai': [v | {'nay': vai[v['ma']], 'quan': quan[v['ma']], 'ho_so': hs.get(v['ma']), 'that': that.get(v['ma']), 'ca': ca.get(v['ma'])} for v in DOI.VAI], 'luat_hang': H.luat(), 'yc': {'loai': Y.LOAI, 'uu': Y.UU}, 'quan_so': {'nguoi': sum(r['nguoi'] for r in quan.values()), 'sap': sap, 'moi': B.MOI},
            'buoc': [{'so': s, 'ten': t, 'phong': p, 'ra': r, 'dang': buoc[s]} for s, t, p, r in DOI.BUOC],
            'cong': [{'so': s, 'ten': t, 'phong': p, 'sau': sau, 'mo_ta': m, 'cho': yc['moi'] if s == 1 else int(bool(gl['cho'])), 'dich': P.O_DUYET if s == 1 else P.O_GOLIVE} for s, t, p, sau, m in DOI.CONG],
            'golive': gl, 'bay_ngay': bay, 'nghen': nghen(vai, yc, gl, vuong, cu), 'chua_giao': chua_giao(luong, phien), 'bang_chung': ca_doi}


@route('GET', '/tt/api/phong-lap-trinh', vai=('chu',))
def xem(x):
    """-> {luc, bao_luc, cu, vai, luat_hang, buoc, cong, golive, bay_ngay, nghen, chua_giao, bang_chung}, xem DOC.md."""
    if goi_thue.LA_KHACH or not S.duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)
    return tong()
