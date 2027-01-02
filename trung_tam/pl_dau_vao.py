"""Đầu vào của Phòng phát triển hệ thống (màn #phong-lap-trinh?the=dau-vao): mọi việc chưa xong từ Sổ yêu cầu, Lộ trình và Cấu trúc mã trên một danh sách, kèm đội đề xuất.
Không có bảng riêng: việc lấy từ lo_trinh._mo, ngăn và người đang giữ xếp ở pl_luong, đợt tái cấu trúc lấy từ ct_ke_hoach, phạm vi mã lấy từ bản đọc mã của cau_truc.
Màn hỏi `/nhip` vài giây một lần, chỉ nhận về dấu; dấu đổi mới lấy lại danh sách.
Đội đề xuất đoán theo chữ trong câu và theo số tệp của chức năng được nhắc tên. Đó là gợi ý cho Leader dự án, không phải lời duyệt."""
import json
import re
import time

from . import cau_truc, ct_ke_hoach as KH, ct_phan_tich as P, ct_sua as X, doi_lap_trinh as DOI, goi_thue, lo_trinh as LT, nen, pl_dinh_bien as B, pl_luong as L, so_yeu_cau as S, yc_duyet as Y, yc_nhan, yc_quyet as Q
from .kd_tu_giao import lo_giao
from .nen import Loi, bay_gio, route, so_nguyen

NGAN = [k for k, *_ in L.NGAN]
CO = {'nho': 'Nhỏ', 'vua': 'Vừa', 'lon': 'Lớn'}
NHIEU_TEP, GIAO_TOI_DA = 12, 30
DOC_LAI = 60  # giây giữa hai lần thử đọc mã khi chưa có bản nào
_HOI = re.compile(r'\b(gia|gia ban|luong|quyen|phan quyen|xoa du lieu|khai bao du an|mo cong|hoa hong|thanh toan)\b')
_KHOA = re.compile(r'\b(bao mat|quyen|phan quyen|mat khau|khoa|dang nhap|tai khoan|du lieu khach|so dien thoai|doi tac|luong|xoa)\b')
_MAN = re.compile(r'\b(giao dien|man|man hinh|nut|bang|bo loc|loc|mau|icon|chu|menu|the|tab|dien thoai|trai nghiem|ux|ui|hien thi|bo cuc|3d|5d|layout)\b')
_MAY = re.compile(r'\b(tinh|so lieu|du lieu|dong bo|api|bao cao|nhap|xuat|tai ve|excel|tu dong|ket noi|luu|toc do|cham|thong bao|canh bao|tich hop)\b')
_NHO = re.compile(r'^\s*(sua|doi|chinh|them) (chu|mau|ten|icon|tieu de|loi chinh ta|nhan|cau)\b')
_LON = re.compile(r'\b(xay dung|thiet lap|toan bo|tat ca|he thong|tinh nang moi|dung lai|tai cau truc|gom|nhieu man)\b')
_nho, _thu = {}, [0.0]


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


def cho_sua(d, chu):
    """{mã chức năng được nhắc tên}, rỗng là chưa rõ sửa ở đâu."""
    return {(c['vung'], c['id']) for c in (pham_vi(d, chu) or {'cn': ()})['cn']}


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
        vai = [v['ma'] for v in DOI.VAI if v['so'] and v['ma'] not in DOI.VAN_HANH]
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


def gom():
    """Mọi việc chưa xong, xếp theo ngăn. Mỗi việc một lần, dù nó có mặt ở nhiều màn."""
    tu_ct = {v['id'] for v in X.da_giao().values()}
    ds = []
    for v in L.gan(LT._mo()):
        so = int(v['ma'][3:]) if v['noi'] == 'duyet' else None
        ds.append({'nguon': 'ma' if so in tu_ct else 'so', **{k: v[k] for k in ('tt', 'ten_tt', 'chu', 'luc', 'ma', 'mang', 'ngan', 'tu', 'song', 'tin', 'lam', 'ghi')}, 'cac_ma': v.get('cac_ma') or [],
                   'id': so, 'nv': bool(v.get('nv')), 'phien': v.get('phien', ''), 'dich': f"#so-yeu-cau?{'tab=duyet&' if so else ''}ma={v['ma']}"})
    ds += [v | {'ngan': 'ma', 'tu': '', 'song': False, 'tin': '', 'lam': None, 'ghi': '', 'cac_ma': [], 'phien': ''} for v in _tu_ma(_doc_ma())]
    dau = Q.dau_cua([v['id'] for v in ds if v['ngan'] == 'duyet' and v.get('id')])
    for v in ds:
        v['dau_hoi'] = dau.get(v.get('id'), '')
    return sorted(ds, key=lambda v: (NGAN.index(v['ngan']), not v['song'], not v['phien']))  # việc đang có tin đứng đầu ngăn để mở xem ngay


def _duyet_duoc(v):
    """Duyệt được ngay ở màn này. Yêu cầu của nhân viên, câu đội đang hỏi phải mở ra đọc nên không duyệt ở đây."""
    return bool(v['ngan'] == 'duyet' and v['tt'] == 'moi' and v['id'] and not v['nv'] and not v['dau_hoi'])


def danh_sach(ngan, mang, trang, moi, chon=()):
    """ngan 'tu': Sẵn sàng giao, trống thì Chờ bạn duyệt, trống nữa thì mọi việc. chon: các việc đang đánh dấu trên màn, trả về việc còn giao được (chon) và còn duyệt được (chon_duyet)."""
    dau = L.dau()  # lấy trước khi đọc: có gì đổi giữa chừng thì lần hỏi sau thấy dấu khác
    ds, d = gom(), _doc_ma()
    dem = {k: sum(v['ngan'] == k for v in ds) for k in NGAN}
    if ngan == 'tu':
        ngan = next((k for k in ('san', 'duyet') if any(v['ngan'] == k and mang in ('', v['mang']) for v in ds)), '')
    trong_ngan = [v for v in ds if not ngan or v['ngan'] == ngan]
    cac = [{'k': k, 'ten': t, 'so': n} for k, t in LT.TEN.items() if (n := sum(v['mang'] == k for v in trong_ngan))]
    loc = [v for v in trong_ngan if not mang or v['mang'] == mang]
    ra = []
    for v in loc[(trang - 1) * moi:trang * moi]:
        if 'doi' not in v:
            v['pv'] = pham_vi(d, v['chu'])
            v['doi'] = doi(v['chu'], v['mang'], v['pv'])
        ra.append(v | {'ten_mang': LT.TEN[v['mang']], 'chu': v['chu'][:400]})
    lo, rieng = lo_giao([v['id'] for v in ds if v['ngan'] == 'san' and v['id']])
    return {'lo': lo, 'rieng': [Y.ma(i) for i in rieng], 'ds': ra, 'tong': len(loc), 'trang': trang, 'moi': moi, 'dang_xem': ngan, 'ngan': [{'k': k, 'ten': t, 'so': dem[k], 'chinh': c, 'lau': L.LAU.get(k, 0)} for k, t, c in L.NGAN],
            'song': sum(v['song'] for v in ds if v['ngan'] == 'dang'), 'xong': {'so': L.da_xong(), 'ngay': L.XONG_NGAY}, 'mang': cac, 'doc_ma': bool(d), 'dau': dau, 'luc': bay_gio(),
            'chon': [v['id'] for v in ds if v['ngan'] == 'san' and v['id'] in chon], 'chon_duyet': [v['id'] for v in ds if _duyet_duoc(v) and v['id'] in chon],
            'bo': [v['id'] for v in ds if v['ngan'] == 'bo' and v['id']][:S.MOI_TOI_DA], 'bo_so': sum(v['ngan'] == 'bo' and not v['id'] for v in ds),
            'vai': {v['ma']: {'so': v['so'], 'ten': v['ten'], 'ngan': v['ngan'], 'nguoi': v['nguoi'], 'buoc': v['buoc'][0]} for v in DOI.VAI if v['so']}}


def giao(u, ids):
    """Chép lệnh, cách phụ khi chưa nối (giao thẳng: yc_giao_doi.py): lệnh của Duyệt việc cộng phần đội đề xuất từng việc. Chỉ việc đã duyệt mới ra lệnh được (yc_duyet.gui tự chặn)."""
    r, d = Y.gui(u, ids), _doc_ma()
    # đọc thẳng từng việc, không qua danh sách đã gộp: hai việc trùng câu vẫn mỗi việc một dòng chỉ dẫn
    cua = {Y.ma(v['id']): v['hoi'] for v in nen.db().execute(f"SELECT id,hoi FROM yc_muc WHERE id IN({','.join('?' * len(ids))})", tuple(ids))}
    dong, doi_, cho = [], [], []
    for m in (Y.ma(i) for i in ids):
        if chu := cua.get(m):
            pv = pham_vi(d, chu)
            t = doi(chu, LT.mang(chu), pv)
            doi_.append(t['vai'])
            cho.append(cho_sua(d, chu))
            dong.append(f"- {m}: cỡ {t['ten_co'].lower()}, {', '.join(t['vai'])}." + (f" Chức năng liên quan: {', '.join(c['ten'] for c in pv['cn'])}, {pv['tep']} tệp." if pv else '') + (' Hỏi chủ dự án trước khi đưa lên.' if t['hoi'] else ''))
    return r | {'chu': r['chu'] + '\n\nLàm theo .claude/commands/doi-ky-thuat.md. Đội máy gợi ý, Leader dự án đổi được nếu có lý do:\n' + '\n'.join(dong) + f"\nQuân số cho cả lượt: {B.cau(B.tinh(B.dem(doi_), B.tach(cho)))}."}


def ve_hang(uid, ids):
    """Đưa việc đã giao mà chưa ai làm về Sẵn sàng giao. Chỉ nhận việc đang ở đúng ngăn đó lúc bấm. Không tự giao lại, vì mỗi lần giao mở một phiên."""
    thay = {r['id']: (r['gui'], r['phien'], r['nhan']) for r in nen.db().execute("SELECT id,gui,phien,nhan FROM yc_muc WHERE tt='gui'")}  # lấy trước khi xét ngăn, để biết dòng nào đổi giữa chừng
    con = {v['id']: [v['id'], *(int(m[3:]) for m in v['cac_ma'])] for v in gom() if v['ngan'] == 'bo' and v['id']}  # việc gộp vì trùng câu thì về cùng nhau
    so = yc_nhan.rut(uid, sorted({i for k in ids for i in con.get(k, ())}), thay)
    if not so:
        raise Loi('Các việc này không còn ở Chưa ai làm. Tải lại màn', 409)
    return {'so': so}


def _quyen(x):
    if goi_thue.LA_KHACH or not S.duoc_xem(x.user):
        ten = [] if goi_thue.LA_KHACH or x.user['vai_he_thong'] != 'chu' else S.ai_xem()  # tên người chỉ nói với Chủ hệ thống
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude' + (f", hiện là {', '.join(ten)}" if ten else ''), 403)


def _cac_so(chu):
    """'1,2,3' -> {1, 2, 3}, tối đa S.MOI_TOI_DA số."""
    ds = [c for c in chu.split(',') if c]
    if len(ds) > S.MOI_TOI_DA or not all(c.isascii() and c.isdigit() and len(c) < 10 for c in ds):
        raise Loi('Danh sách việc chưa đúng')
    return {int(c) for c in ds}


@route('GET', '/tt/api/phong-lap-trinh/dau-vao', vai=('chu',))
def xem(x):
    """?ngan=&mang=&trang=&moi=&chon= -> {ds, tong, trang, moi, dang_xem, ngan, song, xong, mang, doc_ma, dau, luc, chon, vai}, xem DOC.md."""
    _quyen(x)
    ngan, mang = x.q.get('ngan') or '', x.q.get('mang') or ''
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if ngan not in ('', 'tu', *NGAN) or mang and mang not in LT.TEN or not 1 <= trang <= 10_000 or not 1 <= moi <= S.MOI_TOI_DA:
        raise Loi('Ngăn, mảng, trang hoặc số dòng chưa đúng')
    return danh_sach(ngan, mang, trang, moi, _cac_so(x.q.get('chon') or ''))


@route('GET', '/tt/api/phong-lap-trinh/dau-vao/nhip', vai=('chu',))
def nhip(x):
    """-> {dau}. Màn hỏi 3 giây một lần nên không dựng danh sách ở đây; dấu y như cũ thì máy chủ chỉ trả 304."""
    _quyen(x)
    if time.monotonic() - _thu[0] > DOC_LAI:  # lần đọc mã đầu có thể hỏng: có người đang chờ thì thử lại, thưa thôi
        _thu[0] = time.monotonic()
        if not _nho.get('d'):
            _doc_ma()
    return {'dau': L.dau()}


@route('POST', '/tt/api/phong-lap-trinh/dau-vao', vai=('chu',))
def lam(x):
    """{ids} -> {chu, so}: lệnh để tự dán, các việc chuyển sang Đã chép lệnh. {viec: 've', ids} -> {so}: việc ở Chưa ai làm về lại Sẵn sàng giao."""
    _quyen(x)
    if x.body.get('viec') == 've':
        return ve_hang(x.user['id'], Y.cac_ma(x.body.get('ids'), S.MOI_TOI_DA))
    return giao(x.user, Y.cac_ma(x.body.get('ids'), GIAO_TOI_DA))
