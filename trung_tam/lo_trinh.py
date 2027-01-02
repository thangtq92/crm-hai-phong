"""Lộ trình phần mềm (màn #lo-trinh): cả hành trình làm CRM trên một màn, đã làm, đang làm, sắp làm. Không có bảng riêng, không ai phải nhập lại:
- Đã làm: lịch sử Golive (golive.py), gom mười số bản một giai đoạn.
- Đang làm: dòng Đang làm, Đang vướng, Chờ lên bản trong Sổ yêu cầu; việc đã giao đội ở Duyệt việc.
- Sắp làm: việc đã duyệt chờ đội nhận, chờ duyệt, lưu tạm ở Duyệt việc; dòng Chờ bạn trong sổ chưa có ở Duyệt việc.
Mảng tính năng đoán theo chữ trong câu (MANG). Chỉ người xem được Sổ yêu cầu mới xem được màn này."""
import collections
import functools
import os
import re
import unicodedata

from . import golive, nen, so_yeu_cau as S, yc_duyet as Y, yc_tl_ghi
from .nen import Loi, chuoi, route, rows, so_nguyen

# (mã, tên, các chữ nhận ra mảng, không dấu). Câu trúng nhiều mảng thì theo chữ đứng trước nhất, vì câu thường mở đầu bằng tên màn.
# Giao diện chỉ nhận câu không nói tới mảng nào khác: chữ nút, menu có ở khắp nơi
MANG = (('don', 'Đơn hàng, POS, kho', 'don hang|len don|di don|don nhap|don xoa|don may|sua don|loc don|day don|pos|ton kho|san pham|combo|hoan hang|ty le hoan|giao hang|hang van chuyen|phi giao|hang giao|chuyen hoan|ma san pham'),
        ('khach', 'Khách hàng, chăm khách', 'khach hang|cham khach|cham lai|chia khach|khach cu|khai thac khach|hoi quy|ho so khach|tim khach|khach roi|khach moi|nha mang|quy trinh cham|so dien thoai|hang khach'),
        ('tin', 'Tin nhắn, chat', 'tin nhan|chat|pancake|nhan tin|cuoc goi|zalo'),
        ('mkt', 'Quảng cáo, marketing', 'ads|quang cao|camp|chien dich|facebook|marketing|media|roas|nhan ban|fanpage|video'),
        ('bao', 'Báo cáo, số liệu', 'bao cao|tong quan|dashboard|doanh so|phan tich|bieu do|excel|google sheet|thong ke|ban do giao'),
        ('nhan_su', 'Nhân sự, công, lương', 'nhan su|cham cong|bang cong|luong|don tu|diem danh|ho so nhan vien|chuc danh|kiem nhiem|ca lam|nghi phep'),
        ('viec', 'Giao việc, mục tiêu', 'giao viec|muc tieu|okr|viec cua toi|van phong|trang cua toi|vinh danh|phieu viec|viec can lam|thong bao|chuong|theo doi viec'),
        ('dich_vu', 'Dự án dịch vụ, đối tác', 'dich vu|doi tac|vinalift|eia|ke hoach|hang muc|hop dong|phoi hop|nguon luc|hai ben|du an'),
        ('ai', 'Trợ lý, bộ não', 'bo nao|tro ly|roadmap|lo trinh|ai soan|claude'),
        ('may', 'Vận hành, bảo mật', 'suc khoe|sao luu|bao mat|so loi|golive|may chu|dang nhap|mat khau|tai khoan|phan quyen|ram|toc do|tang toc|nhanh hon|ban moi|so yeu cau|khach thue|kiem so|cua vao|truy cap|tan cong|may quet|dong bo|ket noi|luu trung'),
        ('giao_dien', 'Giao diện, hướng dẫn', 'giao dien|huong dan|dien thoai|menu|bo loc|o loc|tieu de|mau sac|icon|nut|man hinh|iphone|popup|cai dat|cuon|the trinh duyet'))
KHAC = 'khac'
TEN = {k: t for k, t, _ in MANG} | {KHAC: 'Việc khác'}
_DO = [(k, re.compile(rf'\b(?:{c})\b')) for k, _, c in MANG]
# Trạng thái của việc chưa xong: (nhóm, câu hiện trên màn)
DANG = {'dang': 'Đang làm', 'vuong': 'Đang vướng', 'cho_len': 'Chờ lên bản', 'gui': 'Đã giao đội'}
BO = 'Chưa ai làm'
SAP = {'hang': 'Đã duyệt, chờ làm', 'moi': 'Chờ duyệt', 'cho_ban': 'Chờ bạn', 'tam': 'Để sau'}
CHEP = 'Đã chép lệnh'  # ở ngăn Đã giao đội nhưng chưa có phiên nào nhận
NHOM = ('xong', 'dang', 'sap')
TOI_DA_MUC = 2000
_nho = [None, None]  # dấu của tệp lịch sử -> dữ liệu đã gom


@functools.lru_cache(4096)
def mang(chu):
    """Mã mảng của một câu, KHAC nếu không nhận ra."""
    c = S._khong_dau(chu)
    thay = [(k == 'giao_dien', m.start(), -len(m[0]), k) for k, r in _DO if (m := r.search(c))]
    return min(thay)[3] if thay else KHAC


# ---------- Đã làm ----------
def giai_doan(so):
    """'3.84' -> (3, 8): mười số bản một giai đoạn, nên giai đoạn cũ không bao giờ đổi khi lên bản mới."""
    a, b = so.split('.')
    return int(a), int(b) // 10


def _ngay(luc):
    m = re.match(r'(\d\d)/(\d\d)/(\d{4})', luc)
    return f'{m[3]}-{m[2]}-{m[1]}' if m else ''


def gom(ds):
    """Mỗi việc chỉ tính ở bản đầu tiên có nó. Các bản (mới nhất trước) thành giai đoạn, mới nhất trước: [{k, ten, tu, den, ban: [..], so_ban, moi, sua, mang: {mã: số cập nhật}}]."""
    kq = {}
    for b, dau in zip(ds, golive.lan_dau(ds)):
        g = giai_doan(b['so'])
        d = kq.setdefault(g, {'k': f'{g[0]}-{g[1]}', 'ten': '', 'tu': '', 'den': _ngay(b['luc']), 'ban': [], 'moi': 0, 'sua': 0, 'mang': collections.Counter()})
        du_phong = mang(b['tom'])
        viec = [{'chu': t, 'loai': loai, 'mang': m if (m := mang(t)) != KHAC else du_phong} for loai in ('moi', 'sua') for t in (b[loai][i] for i in dau[loai]) if not S._khong_dau(t).startswith('khong co tinh nang')]
        d['ban'].append({'so': b['so'], 'luc': b['luc'], 'tom': b['tom'], 'viec': viec, 'mang': [m for m, _ in collections.Counter(v['mang'] for v in viec).most_common(3)] or [du_phong]})
        d['tu'] = _ngay(b['luc']) or d['tu']
        for loai in ('moi', 'sua'):
            d[loai] += sum(v['loai'] == loai for v in viec)
        d['mang'].update(v['mang'] for v in viec)
    for d in kq.values():
        dau, cuoi = d['ban'][-1]['so'], d['ban'][0]['so']
        d['ten'] = f'Bản {dau} đến {cuoi}' if dau != cuoi else f'Bản {dau}'
    return [kq[g] for g in sorted(kq, reverse=True)]


def da_lam():
    """Đọc lại chỉ khi tệp lịch sử đổi: tệp được gửi riêng sau mỗi lần lên bản, phần mềm không mở lại."""
    p = golive.tep_nguon()
    if not p:
        return []
    s = os.stat(p)
    dau = (p, s.st_mtime_ns, s.st_size)
    if _nho[0] != dau:
        with open(p, encoding='utf-8', errors='replace') as f:  # tệp gửi lên dở có thể đứt giữa một chữ: vẫn hiện phần đọc được
            _nho[:] = [dau, gom(golive.doc_chu(f.read()))]
    return _nho[1]


# ---------- Đang làm, sắp làm ----------
GOP_TU = 30  # câu ngắn hơn bấy nhiêu chữ cái ("Đồng ý", "Làm tiếp đi") giống nhau vẫn có thể là hai việc
UU_TIEN = ('vuong', 'dang', 'cho_len', 'gui')  # việc gộp lấy trạng thái đứng trước nhất, để chỗ vướng không bị che
NHAN_DAU = re.compile(r'^(?:phiếu \w+ giao \w+|thêm tính năng|sửa lỗi) (?=\w)')  # nhãn phiếu chia, đơn gửi lại thêm vào đầu câu, không đổi nghĩa


def _cau(chu):
    """Câu để so trùng: bỏ hoa thường, dấu câu, gạch đầu dòng và nhãn đầu câu. Giữ dấu tiếng Việt và ký hiệu có nghĩa (giá bán khác giá bàn, > khác <, 10% khác 10). Câu quá ngắn thì '' (không so).
    Chỉ câu giống hệt mới là một việc: gộp nhầm là mất việc, sót một dòng trùng thì không."""
    chu = re.sub(r'(?m)^\s*[-*•]\s+|[.,;:!?…"“”]+(?=\s|$)|(?<!\S)["“”]+', ' ', unicodedata.normalize('NFC', chu).casefold())
    c = NHAN_DAU.sub('', ' '.join(chu.split()))
    return c if len(c) >= GOP_TU else ''


def _gop(ds):
    """Việc đang làm cùng một câu hoặc cùng mã YC là một dòng, dù sổ chia nhiều phiếu hay yêu cầu gửi hai lần. Việc chờ người quyết thì giữ riêng vì mỗi mục phải bấm riêng.
    Dòng gộp có thêm: cac_ma đủ mọi mã YC, cac_dong mã các phần còn lại, phan: [{ma, noi, chu, luc, ten_tt}] đủ các phần, kể cả phần đứng đầu; luc_moi: lúc mới nhất trong các phần, để một phần vừa giao thì cả dòng không bị coi là bỏ; co_chep: có phần là lệnh chép tay."""
    nhom, ra = [], []
    for d in ds:
        if d['tt'] not in DANG:
            ra.append(d)
            continue
        cau = {c} if (c := _cau(d['chu'])) else set()
        yc = set(d.get('cac_ma', [])) | ({d['ma']} if d['noi'] == 'duyet' else set())
        trung = [g for g in nhom if g['yc'] & yc or g['cau'] & cau]
        moi = {'yc': yc.union(*(g['yc'] for g in trung)), 'cau': cau.union(*(g['cau'] for g in trung)), 'ds': [*(x for g in trung for x in g['ds']), d]}
        nhom = [g for g in nhom if g not in trung] + [moi]
    for g in nhom:
        d = min(g['ds'], key=lambda x: UU_TIEN.index(x['tt']))
        if len(g['ds']) > 1:
            co = max((x for x in g['ds'] if x.get('phien')), key=lambda x: (x.get('nhan', '')[:1].isdigit(), x.get('nhan', '')), default={})  # phiên đã đọc việc gần nhất, để cả nhóm không bị coi là chưa ai làm
            d = {**d, 'luc_moi': max(max(x['luc'], x.get('tu', ''), x.get('luc_moi', '')) for x in g['ds']), 'co_chep': any(x['tt'] == 'gui' and not x.get('phien') for x in g['ds']), 'cac_ma': sorted(g['yc']), 'cac_dong': [x['ma'] for x in g['ds'] if x is not d], **({'phien': co['phien'], 'nhan': co.get('nhan', '')} if co else {}),
                 'phan': [{'ma': x['ma'], 'noi': x['noi'], 'chu': (x.get('kq') or x['chu'])[:200], 'luc': x['luc'], 'ten_tt': x.get('ten_tt') or DANG[x['tt']]} for x in g['ds']]}
        ra.append(d)
    return [{k: v for k, v in d.items() if k != 'kq'} for d in ra]


def _mo():
    """Việc chưa xong từ Sổ yêu cầu và Duyệt việc, mỗi việc một dòng: [{nhom, tt, ten_tt, chu, luc, noi, ma, mang, tu?, cac_ma?, cac_dong?, phan?}], ba mục cuối xem _gop.
    Một việc có ở cả hai nơi thì lấy một: đã có người làm thì theo sổ, còn chờ quyết thì theo Duyệt việc.
    cac_ma: mã YC ghi trong dòng sổ, một dòng làm cho nhiều yêu cầu thì có đủ. tu: lúc bước cuối của dòng sổ xong, tức là lúc vào chặng đang đứng."""
    so = [d for d in map(S.da_len, S.doc()) if d['tt'] != 'xong' and d['kieu'] == 'yeu_cau']
    dang_lam = {int(m[3:]) for d in so if d['tt'] in DANG for m in d.get('duyet', [])}
    muc = rows(nen.db().execute("SELECT id,khoa,nguon,hoi,luc,doi,gui,phien,nhan,tt FROM yc_muc WHERE tt IN('moi','hang','gui','tam') ORDER BY CASE WHEN tt='hang' THEN doi ELSE '' END,id DESC LIMIT ?", (TOI_DA_MUC,)))
    het = Y._da_xong() | dang_lam
    o_du_an = yc_tl_ghi.ids()  # đã duyệt thì nhân sự AI làm ở dự án, không vào hàng của đội phần mềm
    vet = {r['id']: max(r['gui'], r['nhan'] if r['nhan'][:1].isdigit() else '') for r in muc if r['tt'] == 'gui'}  # lúc giao, lúc đội đọc của yêu cầu, kể cả yêu cầu không hiện vì dòng sổ đã đại diện
    muc = [r for r in muc if r['id'] not in het and not (r['tt'] in ('hang', 'gui') and r['id'] in o_du_an)]
    # dòng Chờ bạn làm cho một yêu cầu còn mở ở Duyệt việc: đội đang cầm mà hỏi lại thì giữ dòng sổ, còn lại quyết định nằm ở Duyệt việc
    cua, bo_so, bo_muc = {r['id']: r['tt'] for r in muc}, set(), set()
    for d in so:
        if d['tt'] == 'cho_ban' and (co := {i for m in d.get('duyet', []) if (i := int(m[3:])) in cua}):
            hoi = {i for i in co if cua[i] == 'gui'}
            bo_muc |= {i for i in co if cua[i] in ('hang', 'gui')} if hoi else set()
            bo_so |= set() if hoi else {d['id']}
    muc = [r for r in muc if r['id'] not in bo_muc]
    # dòng Chờ bạn đã lấy sang Duyệt việc, kể cả đã loại trừ, thì quyết định nằm ở đó
    da_co = {r['khoa'][3:] for r in nen.db().execute("SELECT khoa FROM yc_muc WHERE khoa LIKE 'so:%' LIMIT ?", (TOI_DA_MUC,))}
    ds = [{'tt': d['tt'], 'chu': d['hoi'], 'kq': d.get('ket_qua'), 'luc': d['luc'], 'noi': 'so', 'ma': d['id'], 'cac_ma': d.get('duyet', []), 'tu': max([d['luc'], *(b['luc'] for b in d.get('tien_trinh', []) if b.get('luc'))]),
           **({'luc_moi': m} if (m := max((vet.get(int(i[3:]), '') for i in d.get('duyet', [])), default='')) else {})}
          for d in so if d['tt'] in DANG or d['id'] not in da_co and d['id'] not in bo_so]
    ds += [{'tt': r['tt'], 'chu': r['hoi'], 'luc': r['gui'] or r['doi'] or r['luc'], 'noi': 'duyet', 'ma': Y.ma(r['id']), **({'nv': 1} if r['nguon'] == 'nv' else {}), **({'phien': r['phien'], 'nhan': r['nhan']} if r['phien'] else {'ten_tt': CHEP} if r['tt'] == 'gui' else {})} for r in muc]
    ds, xep = _gop(ds), list(DANG) + list(SAP)
    ds.sort(key=lambda d: xep.index(d['tt']))  # trong một trạng thái giữ thứ tự có sẵn: việc duyệt trước đứng trước
    return [{'nhom': 'dang' if d['tt'] in DANG else 'sap', 'ten_tt': (DANG | SAP)[d['tt']], 'mang': mang(d['chu']), **d} for d in ds]


def mo():
    """Như _mo(), nhưng việc đã giao mà không dấu vết ai làm thì vào Sắp làm với chữ Chưa ai làm, cùng cách đếm với Đầu vào và Phòng AI."""
    from . import pl_luong  # tệp đó đọc việc ở đây
    ds = _mo()
    return [d | {'nhom': 'sap', 'tt': 'bo', 'ten_tt': BO} if v['ngan'] == 'bo' else d for d, v in zip(ds, pl_luong.gan(ds))]


# ---------- Cho màn ----------
def tong():
    gd, mo_ = da_lam(), mo()
    dem = {n: collections.Counter(d['mang'] for d in mo_ if d['nhom'] == n) for n in ('dang', 'sap')}
    xong = sum((g['mang'] for g in gd), collections.Counter())
    moi_nhat = {}
    for g in gd:
        for b in g['ban']:
            for v in b['viec']:
                moi_nhat.setdefault(v['mang'], b['so'])
    tt = collections.Counter(d['tt'] for d in mo_)
    return {'giai_doan': [{k: v for k, v in g.items() if k != 'ban'} | {'so_ban': len(g['ban'])} for g in gd],
            'nay': {k: gd[0]['ban'][0][k] for k in ('so', 'luc', 'tom')} if gd else None,
            'so': {'ban': sum(len(g['ban']) for g in gd), 'moi': sum(g['moi'] for g in gd), 'sua': sum(g['sua'] for g in gd), 'dang': sum(dem['dang'].values()), 'sap': sum(dem['sap'].values())},
            'mang': [{'k': k, 'ten': t, 'xong': xong[k], 'dang': dem['dang'][k], 'sap': dem['sap'][k], 'ban': moi_nhat.get(k, '')} for k, t in TEN.items() if xong[k] or dem['dang'][k] or dem['sap'][k]],
            'tt': [{'k': k, 'ten': t, 'so': tt[k]} for k, t in (DANG | {'bo': BO} | SAP).items() if tt[k]]}


def viec(nhom, mang_, gd, tim, trang, moi):
    """Từng việc của một nhóm, mới nhất trước (đã làm) hoặc theo thứ tự sẽ làm."""
    if nhom == 'xong':
        ds = [{**v, 'ban': b['so'], 'luc': b['luc']} for g in da_lam() if not gd or g['k'] == gd for b in g['ban'] for v in b['viec']]
    else:
        ds = [d for d in mo() if d['nhom'] == nhom]
    tu = S._khong_dau(tim).split()
    ds = [d for d in ds if (not mang_ or d['mang'] == mang_) and (not tu or all(t in S._khong_dau(d['chu']) for t in tu))]
    return {'ds': ds[(trang - 1) * moi:trang * moi], 'tong': len(ds), 'trang': trang, 'moi': moi}


def _quyen(x):
    if not S.duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)


@route('GET', '/tt/api/lo-trinh', vai=('chu',))
def xem(x):
    """-> {giai_doan, nay, so, mang, tt}, xem DOC.md."""
    _quyen(x)
    return tong()


@route('GET', '/tt/api/lo-trinh/viec', vai=('chu',))
def xem_viec(x):
    """?nhom=xong|dang|sap&mang=&gd=&tim=&trang=&moi= -> {ds, tong, trang, moi}."""
    _quyen(x)
    nhom, m = x.q.get('nhom'), x.q.get('mang') or ''
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if nhom not in NHOM or m and m not in TEN or not 1 <= trang <= 10_000 or not 1 <= moi <= S.MOI_TOI_DA:
        raise Loi('Nhóm, mảng, trang hoặc số dòng chưa đúng')
    return viec(nhom, m, chuoi(x.q.get('gd') or '', 10), chuoi(x.q.get('tim') or '', 80), trang, moi)


@route('GET', '/tt/api/lo-trinh/giai-doan', vai=('chu',))
def xem_gd(x):
    """?gd=3-8 -> {ds: [{so, luc, tom, mang, moi, sua}]} các bản của một giai đoạn, mới nhất trước."""
    _quyen(x)
    g = next((g for g in da_lam() if g['k'] == x.q.get('gd')), None)
    if not g:
        raise Loi('Không có giai đoạn này', 404)
    return {'ds': [{k: b[k] for k in ('so', 'luc', 'tom', 'mang')} | {'moi': sum(v['loai'] == 'moi' for v in b['viec']), 'sua': sum(v['loai'] == 'sua' for v in b['viec'])} for b in g['ban']]}
