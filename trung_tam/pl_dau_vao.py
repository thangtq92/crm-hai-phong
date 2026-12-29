"""Đầu vào của Phòng Lập Trình (màn #phong-lap-trinh?the=dau-vao): mọi việc chưa xong từ Sổ yêu cầu, Lộ trình và Cấu trúc mã trên một danh sách, kèm đội đề xuất.
Không có bảng riêng: việc lấy từ lo_trinh._mo, đợt tái cấu trúc lấy từ ct_ke_hoach, phạm vi mã lấy từ bản đọc mã của cau_truc.
Đội đề xuất đoán theo chữ trong câu và theo số tệp của chức năng được nhắc tên. Đó là gợi ý cho trưởng dự án, không phải lời duyệt."""
import re

from . import cau_truc, ct_ke_hoach as KH, ct_phan_tich as P, ct_sua as X, doi_lap_trinh as DOI, goi_thue, lo_trinh as LT, so_yeu_cau as S, yc_duyet as Y
from .nen import Loi, route, so_nguyen

# (mã ngăn, tên, các trạng thái gốc). Thứ tự này cũng là thứ tự việc nên xem trước
NGAN = (('san', 'Sẵn sàng giao', ('hang',)), ('duyet', 'Chờ bạn duyệt', ('moi', 'cho_ban')), ('ma', 'Từ cấu trúc mã', ('ma',)), ('chep', 'Đã chép lệnh', ()), ('dang', 'Đội đang làm', ('gui', 'dang', 'vuong', 'cho_len')), ('sau', 'Để sau', ('tam',)))
CUA = {t: k for k, _, ts in NGAN for t in ts}  # riêng 'gui' chưa có phiên nào nhận thì sang 'chep', xem _ngan
CO = {'nho': 'Nhỏ', 'vua': 'Vừa', 'lon': 'Lớn'}
NHIEU_TEP, GIAO_TOI_DA = 12, 30
_HOI = re.compile(r'\b(gia|gia ban|luong|quyen|phan quyen|xoa du lieu|khai bao du an|mo cong|hoa hong|thanh toan)\b')
_KHOA = re.compile(r'\b(bao mat|quyen|phan quyen|mat khau|khoa|dang nhap|tai khoan|du lieu khach|so dien thoai|doi tac|luong|xoa)\b')
_MAN = re.compile(r'\b(giao dien|man|man hinh|nut|bang|bo loc|loc|mau|icon|chu|menu|the|tab|dien thoai|trai nghiem|ux|ui|hien thi|bo cuc|3d|5d|layout)\b')
_MAY = re.compile(r'\b(tinh|so lieu|du lieu|dong bo|api|bao cao|nhap|xuat|tai ve|excel|tu dong|ket noi|luu|toc do|cham|thong bao|canh bao|tich hop)\b')
_NHO = re.compile(r'^\s*(sua|doi|chinh|them) (chu|mau|ten|icon|tieu de|loi chinh ta|nhan|cau)\b')
_LON = re.compile(r'\b(xay dung|thiet lap|toan bo|tat ca|he thong|tinh nang moi|dung lai|tai cau truc|gom|nhieu man)\b')
_nho = {}


def _gon(chu):
    """Chữ không dấu, chỉ còn chữ và số. "công việc" gộp thành "viec" để "bảng công việc" không bị hiểu là màn Bảng công."""
    return re.sub(r'[^a-z0-9]+', ' ', S._khong_dau(chu)).strip().replace('cong viec', 'viec')


def _man(d):
    """[(tên không dấu, tên, vùng, mã, tệp)] của mọi chức năng, tên dài đứng trước. Tên một chữ như Chat, Đơn thì bỏ, vì chữ đó có ở khắp nơi."""
    if _nho.get('d') is not d:
        ds = {}
        for m in d['man']:
            k = _gon(m['ten'])
            if len(k.split()) > 1:
                ds.setdefault(k, [m['ten'], m['vung'], m['id'], set()])[3].update(P.tep_cua(d, m))
        _nho.update(d=d, man=sorted(((k, *v) for k, v in ds.items()), key=lambda r: -len(r[0])))
    return _nho['man']


def pham_vi(d, chu):
    """Chức năng được nhắc tên trong câu và số tệp chạy qua: {cn: [{ten, vung, id}], tep, goc, thu}. Không nhắc tên nào thì None."""
    if not d:
        return None
    c, cn, teps = f' {_gon(chu)} ', [], set()
    for k, ten, vung, id_, ts in _man(d):
        if f' {k} ' in c and len(cn) < 3:
            c = c.replace(f' {k} ', ' ')  # "Lộ trình phần mềm" đã trúng thì không tính thêm tên ngắn nằm trong nó
            cn.append({'ten': ten, 'vung': vung, 'id': id_})
            teps |= ts
    teps &= set(d['tep'])
    return {'cn': cn, 'tep': len(teps), 'goc': sum(d['tep'][t]['noi'] >= P.NHIEU_NOI for t in teps)} if cn else None


def doi(chu, mang, pv=None):
    """{co, ten_co, vai: [mã agent theo thứ tự làm], vi: [lý do], hoi: có phải hỏi riêng trước khi lên không}."""
    c = S._khong_dau(chu)
    y = max(len(re.findall(r'(?m)^\s*(?:[-*+•]|\d+[.)])\s', chu)), len([v for v in chu.split('\n') if len(v.strip()) > 25]) - 1)
    vi, khoa, hoi = [], bool(_KHOA.search(c)), bool(_HOI.search(c))
    man, may = bool(_MAN.search(c)) or mang == 'giao_dien', bool(_MAY.search(c))
    if y >= 3:
        vi.append(f'Có {y} ý trong một yêu cầu')
    if _LON.search(c):
        vi.append('Đụng nhiều phần cùng lúc')
    lon = bool(vi)
    if pv and pv['tep'] > NHIEU_TEP:
        vi.append(f"Chức năng được nhắc chạy qua {pv['tep']} tệp")
    co = 'lon' if lon else 'nho' if _NHO.search(c) and not khoa else 'vua'
    code = ['lap-trinh-may'] * (may or not man) + ['lap-trinh-man'] * man
    if co == 'lon':
        vai = [v['ma'] for v in DOI.VAI if v['so']]
    elif co == 'nho':
        vai = code[-1:] + ['kiem-thu', 'dua-len']
    else:
        vai = ['kien-truc'] + ['thiet-ke'] * man + code + ['kiem-thu'] + ['bao-mat'] * khoa + ['dua-len']
    if khoa:
        vi.append('Có chữ về quyền, khóa hoặc dữ liệu riêng')
    return {'co': co, 'ten_co': CO[co], 'vai': vai, 'vi': vi or ['Sửa gọn ở một chỗ' if co == 'nho' else 'Một việc rõ ràng'], 'hoi': hoi}


def _doc_ma():
    """Bản đọc mã, hoặc None khi máy đang đọc lần đầu."""
    return cau_truc.doc()[0]


def _tu_ma(d):
    """Các đợt tái cấu trúc chưa giao. Đã giao thì nằm trong Duyệt việc, không đếm hai lần."""
    if not d:
        return []
    da = X.da_giao()
    return [{'nguon': 'ma', 'tt': 'ma', 'ten_tt': 'Máy đề xuất', 'chu': f"Tái cấu trúc đợt {t['so']}: {t['ten']}. {t['dich']}", 'luc': '', 'ma': f"dot-{t['ma']}", 'mang': 'may', 'dich': '#cau-truc?xem=ke-hoach',
             'pv': {'cn': [], 'tep': t['tep'], 'goc': len(t['goc'])}, 'doi': {'co': 'lon' if t['rui'] == 'cao' else 'vua', 'ten_co': CO['lon' if t['rui'] == 'cao' else 'vua'], 'vai': ['kien-truc', 'lap-trinh-may', 'kiem-thu'] + ['bao-mat'] * bool(t['hoi']) + ['dua-len'],
             'vi': [f"{t['tep']} tệp, {t['man']} chức năng chịu ảnh hưởng"], 'hoi': bool(t['hoi'])}} for t in KH.lap(d)['dot'] if da.get('ke:' + t['ma'], {'tt': 'xong'})['tt'] == 'xong']


def _ngan(v):
    return 'chep' if v['tt'] == 'gui' and not v.get('phien') else CUA[v['tt']]


def gom():
    """Mọi việc chưa xong, xếp theo ngăn. Mỗi việc một lần, dù nó có mặt ở nhiều màn."""
    tu_ct = {v['id'] for v in X.da_giao().values()}
    ds = []
    for v in LT._mo():
        so = int(v['ma'][3:]) if v['noi'] == 'duyet' else None
        ds.append({'nguon': 'ma' if so in tu_ct else 'so', 'tt': v['tt'], 'ten_tt': v['ten_tt'], 'chu': v['chu'], 'luc': v['luc'], 'ma': v['ma'], 'mang': v['mang'],
                   'id': so, 'nv': bool(v.get('nv')), 'phien': v.get('phien', ''), 'dich': f"#so-yeu-cau?{'tab=duyet&' if so else ''}ma={v['ma']}"})
    xep = [k for k, *_ in NGAN]
    ds += _tu_ma(_doc_ma())
    return sorted(({'ngan': _ngan(v), **v} for v in ds), key=lambda v: (xep.index(v['ngan']), not v.get('phien')))  # việc vừa có phiên nhận đứng đầu ngăn để mở xem ngay


def danh_sach(ngan, mang, trang, moi):
    ds, d = gom(), _doc_ma()
    dem = {k: sum(v['ngan'] == k for v in ds) for k, *_ in NGAN}
    trong_ngan = [v for v in ds if not ngan or v['ngan'] == ngan]
    cac = [{'k': k, 'ten': t, 'so': n} for k, t in LT.TEN.items() if (n := sum(v['mang'] == k for v in trong_ngan))]
    loc = [v for v in trong_ngan if not mang or v['mang'] == mang]
    ra = []
    for v in loc[(trang - 1) * moi:trang * moi]:
        if 'doi' not in v:
            v['pv'] = pham_vi(d, v['chu'])
            v['doi'] = doi(v['chu'], v['mang'], v['pv'])
        ra.append(v | {'ten_mang': LT.TEN[v['mang']], 'chu': v['chu'][:400]})
    return {'ds': ra, 'tong': len(loc), 'trang': trang, 'moi': moi, 'ngan': [{'k': k, 'ten': t, 'so': dem[k]} for k, t, _ in NGAN], 'mang': cac, 'doc_ma': bool(d),
            'vai': {v['ma']: {'so': v['so'], 'ten': v['ten'], 'ngan': v['ngan'], 'buoc': v['buoc'][0]} for v in DOI.VAI if v['so']}}


def giao(u, ids):
    """Chép lệnh, cách phụ khi chưa nối (giao thẳng: yc_giao_doi.py): lệnh của Duyệt việc cộng phần đội đề xuất từng việc. Chỉ việc đã duyệt mới ra lệnh được (yc_duyet.gui tự chặn)."""
    r, d = Y.gui(u, ids), _doc_ma()
    cua = {v['ma']: v for v in LT._mo() if v['noi'] == 'duyet'}
    dong = []
    for m in (Y.ma(i) for i in ids):
        if v := cua.get(m):
            pv = pham_vi(d, v['chu'])
            t = doi(v['chu'], v['mang'], pv)
            dong.append(f"- {m}: cỡ {t['ten_co'].lower()}, {', '.join(t['vai'])}." + (f" Chức năng liên quan: {', '.join(c['ten'] for c in pv['cn'])}, {pv['tep']} tệp." if pv else '') + (' Hỏi chủ dự án trước khi đưa lên.' if t['hoi'] else ''))
    return r | {'chu': r['chu'] + '\n\nLàm theo .claude/commands/doi-ky-thuat.md. Đội máy gợi ý, trưởng dự án đổi được nếu có lý do:\n' + '\n'.join(dong)}


def _quyen(x):
    if goi_thue.LA_KHACH or not S.duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)


@route('GET', '/tt/api/phong-lap-trinh/dau-vao', vai=('chu',))
def xem(x):
    """?ngan=&mang=&trang=&moi= -> {ds, tong, trang, moi, ngan, mang, doc_ma, vai}, xem DOC.md."""
    _quyen(x)
    ngan, mang = x.q.get('ngan') or '', x.q.get('mang') or ''
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if ngan and ngan not in {k for k, *_ in NGAN} or mang and mang not in LT.TEN or not 1 <= trang <= 10_000 or not 1 <= moi <= S.MOI_TOI_DA:
        raise Loi('Ngăn, mảng, trang hoặc số dòng chưa đúng')
    return danh_sach(ngan, mang, trang, moi)


@route('POST', '/tt/api/phong-lap-trinh/dau-vao', vai=('chu',))
def lam(x):
    """{ids} -> {chu, so}: lệnh để tự dán, các việc chuyển sang Đã chép lệnh."""
    _quyen(x)
    return giao(x.user, Y.cac_ma(x.body.get('ids'), GIAO_TOI_DA))
