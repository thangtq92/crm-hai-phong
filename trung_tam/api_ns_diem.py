"""API điểm, thứ hạng, bậc nhân sự. Chỉ nhận, kiểm quyền và cắt dữ liệu theo người xem; luật ở ns_diem.py, ns_diem_ghi.py, ns_diem_cai.py. Hợp đồng: NHAN-SU.md mảng 8."""
from . import ns_diem as D_
from . import ns_diem_cai as C
from . import ns_diem_ghi as G
from . import ns_diem_tc, trao_doi
from . import ns_nen as N
from .nen import route

API = '/tt/api/ns/diem'
DAU = 3  # số người hiện ở bảng chung khi để mặc định


def khoi_tao():
    D_.khoi_tao()


def _gon(r, b, c):
    """Dòng trên bảng chung: tên, hạng, điểm tổng, bậc. Không kèm điểm từng mặt."""
    return {'nv': {k: r['nv'][k] for k in ('id', 'ten', 'anh', 'gioi', 'phong', 'chuc_danh')}, 'hang': r['hang'], 'tong': r['tong'], 'xep': r['xep'], 'bac': b['bac'], 'bac_ten': c['bac'][b['bac'] - 1]['ten']}


@route('GET', API)
def xem(x):
    """?thang=. Trả điểm của mình, bảng chung theo cài đặt, và danh sách người mình được xem kèm cờ được chấm."""
    u, t, c = x.user, N.thang(x.q.get('thang') or N.nay()[:7]), C.cai()
    D, toi, thay = D_.thang(t), N.cua(u), D_.duoc_xem(u)
    bac, su, ph = D_.bac_cua([r['nv']['id'] for r in D['ds']]), D_.lich_su(), G.phieu_thang(t)
    duoi = N.cap_duoi(toi['id']) if toi else set()
    truoc = dict(su).get(D_.thang_sau(t, -1), {})

    def day(r):
        i, p = r['nv']['id'], ph.get(r['nv']['id'])
        return {k: r[k] for k in ('nv', 'tc', 'tong', 'du', 'phan', 'xep', 'hang')} | {
            'bac': bac[i], 'len': D_.len_bac(i, bac[i], su, c), 'truoc': (truoc.get(i) or {}).get('tong'), 'nx': bool(p and p['nx']), 'hoi': bool(p and p['hoi'] and not p['tra']), 'cham': D_.duoc_cham(u, i, duoi)}
    ds = [day(r) for r in D['ds'] if thay is None or r['nv']['id'] in thay]
    minh = next((r for r in D['ds'] if toi and r['nv']['id'] == toi['id']), None)
    hang = [r for r in D['ds'] if r['du']] if minh or thay is None or thay else []  # người ngoài diện chấm không xem bảng chung
    return {'thang': t, 'nay': N.nay(), 'chot': D['chot'] and {'luc': D['chot']['luc'], 'ten': trao_doi.ten_nguoi([D['chot']['boi']]).get(D['chot']['boi'], '')}, 'tc': D['tc'], 'trong': D['trong'], 'muc': D['muc'], 'xep_loai': D_.XEP, 'bac': c['bac'],
            'so_hang': D['so_hang'], 'bang': c['bang'], 'top': [_gon(r, bac[r['nv']['id']], c) for r in (hang if c['bang'] == 'het' else [r for r in hang if r['hang'] <= DAU][:DAU * 2] if c['bang'] == 'dau' else [])],
            'toi': minh and day(minh), 'ds': ds, 'chu': u['vai_he_thong'] == 'chu'}


@route('GET', API + '/phieu')
def phieu(x):
    """?thang=&nv= (trống là của mình). Một phiếu đầy đủ: từng tiêu chí, nhận xét, đề nghị xem lại, các tháng đã chốt, các lần đổi bậc."""
    t = N.thang(x.q.get('thang') or N.nay()[:7])
    nv = x.q.get('nv') or (N.cua(x.user) or {'id': 0})['id']
    return G.phieu_day(x.user, t, nv)


@route('POST', API + '/chinh')
def chinh(x):
    """{thang, nv, tc, diem: số hoặc null để bỏ, ly_do}"""
    b = x.body
    G.chinh(x.user, N.thang(b.get('thang')), b.get('nv'), b.get('tc'), b.get('diem'), b.get('ly_do'))
    return {'ok': 1}


@route('POST', API + '/nhan-xet')
def nhan_xet(x):
    """{thang, nv, nd}"""
    G.nhan_xet(x.user, N.thang(x.body.get('thang')), x.body.get('nv'), x.body.get('nd'))
    return {'ok': 1}


@route('POST', API + '/hoi')
def hoi(x):
    """{thang, nd}: nhân viên đề nghị xem lại điểm của chính mình."""
    G.hoi(x.user, N.thang(x.body.get('thang')), x.body.get('nd'))
    return {'ok': 1}


@route('POST', API + '/tra')
def tra(x):
    """{thang, nv, nd}: trả lời đề nghị."""
    G.tra(x.user, N.thang(x.body.get('thang')), x.body.get('nv'), x.body.get('nd'))
    return {'ok': 1}


@route('POST', API + '/chot', vai=('chu',))
def chot(x):
    """{thang, mo?: true, ly_do?}: chốt tháng, hoặc mở chốt kèm lý do."""
    t = N.thang(x.body.get('thang'))
    G.mo_chot(x.user, t, x.body.get('ly_do')) if x.body.get('mo') is True else G.chot(x.user, t)
    return {'ok': 1}


@route('POST', API + '/bac', vai=('chu',))
def bac(x):
    """{nv, bac, ly_do}"""
    G.dat_bac(x.user, x.body.get('nv'), x.body.get('bac'), x.body.get('ly_do'))
    return {'ok': 1}


@route('GET', API + '/cai-dat', vai=('chu',))
def xem_cai(x):
    """Cả bộ cài đặt, bộ đề xuất ban đầu, tên tiêu chí, và người đang thuộc diện chấm."""
    nay = N.nay()
    return {'cai': C.cai(), 'goc': C.MAC_DINH, 'them_toi_da': C.THEM_TOI_DA, 'xep_loai': D_.XEP, 'nguoi': [{k: n[k] for k in ('id', 'ten', 'chuc_danh')} for n in D_.nguoi(nay, nay)],
            'tc': [{'ma': k, 'ten': v[0], 'icon': v[1], 'mo_ta': v[3]} for k, v in ns_diem_tc.TC.items()]}


@route('POST', API + '/cai-dat', vai=('chu',))
def luu_cai(x):
    """Cả bộ: {ts, them, moc, muc, bac, bang, bo}."""
    kq = C.dat_cai(x.user, x.body)
    D_.xoa_nho()
    return {'cai': kq}
