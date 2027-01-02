"""Sổ yêu cầu cho mọi nhân viên (màn #yeu-cau ở trang làm việc): gửi góp ý, báo lỗi, đề xuất vào ngăn Chờ duyệt của người giao việc và theo dõi tình trạng.

Chỉ trả các mục do nhân viên gửi (nguon='nv'). Mục người giao việc tự ghi, lấy từ tài liệu, sổ lịch sử của Claude, lệnh, khóa đọc đều không đi qua tệp này.
Không đường nào ở đây đổi được ngăn duyệt. Ảnh có thể có thông tin khách nên chỉ người gửi và người giao việc mở được, người khác chỉ thấy số ảnh.
Chữ nhân viên gửi là lời đề nghị: chỉ tới Claude sau khi người giao việc duyệt (yc_duyet.lenh, yc_tu_xa)."""
import json
import secrets
import unicodedata

from . import chan_don, goi_thue, nen, so_yeu_cau as S, trao_doi_anh, yc_anh as A, yc_bao, yc_duyet as Y, yc_ls_ghi as G, yc_phien_mo
from .nen import Loi, bay_gio, chuoi, ghi, hom_nay, nhat_ky, one, route, rows, so_nguyen

TT = {'cho': 'Chờ duyệt', 'duyet': 'Đã duyệt', 'dang': 'Đang làm', 'xong': 'Đã xong', 'khong': 'Không làm'}
MOI_NGAY, TIEU, MO, ANH = 10, 120, 1800, 5  # số yêu cầu một người gửi mỗi ngày, độ dài tiêu đề, mô tả, số ảnh
# Lưu tạm với người gửi vẫn là chờ duyệt. Tham số: mã việc sổ ghi xong, mã việc sổ ghi đang làm
_NHOM = """CASE WHEN m.tt IN('hang','gui') AND m.id IN(SELECT value FROM json_each(?)) THEN 'xong' WHEN m.tt='gui' OR m.tt='hang' AND m.id IN(SELECT value FROM json_each(?)) THEN 'dang'
 WHEN m.tt='hang' THEN 'duyet' WHEN m.tt='loai' THEN 'khong' ELSE 'cho' END"""


# ---------- Đọc ----------
def _dang():
    """Việc sổ đã ghi mà chưa xong."""
    return {int(m[3:]) for d in map(S.da_len, S.doc()) if d['tt'] not in ('xong', 'cho_ban') for m in d.get('duyet', [])}


CHAT = 'nv:chat:'  # khóa của việc giao trong nhóm chat riêng: chỉ người gửi và người duyệt đọc được, đồng nghiệp ngoài nhóm thì không


def danh_sach(uid, cua, loai, tt, trang, moi, mot=0):
    d, dk, a = nen.db(), "m.nguon='nv' AND m.tt<>'xoa' AND (m.nguoi=? OR m.khoa NOT LIKE 'nv:chat:%')", [json.dumps(sorted(Y._da_xong())), json.dumps(sorted(_dang())), uid]
    if cua:
        dk, a = dk + ' AND m.nguoi=?', [*a, uid]
    if mot:  # một yêu cầu của chính mình
        dk, a = dk + ' AND m.id=? AND m.nguoi=?', [*a, mot, uid]
    if loai:
        dk, a = dk + ' AND m.loai=?', [*a, loai]
    bang = f'WITH b AS (SELECT m.id,m.khoa,m.hoi,m.tieu,m.loai,m.uu,m.xin,m.ly,m.luc,m.doi,m.sua,m.nguoi,{_NHOM} nhom FROM yc_muc m WHERE {dk})'
    dem = {r['nhom']: r['n'] for r in d.execute(f'{bang} SELECT nhom,COUNT(*) n FROM b GROUP BY nhom', a)}
    ds = rows(d.execute(f"""{bang} SELECT b.*,t.ten,t.anh avt,t.gioi,(SELECT COUNT(*) FROM yc_anh y WHERE y.khoa=b.khoa AND y.an=0) so_anh
        FROM b LEFT JOIN tai_khoan t ON t.id=b.nguoi WHERE ?='' OR b.nhom=? ORDER BY b.id DESC LIMIT ? OFFSET ?""", (*a, tt, tt, moi, (trang - 1) * moi)))
    anh = A.cua([r['khoa'] for r in ds if r['nguoi'] == uid])
    return {'ds': [_dong(r, uid, anh) for r in ds], 'tong': dem.get(tt, 0) if tt else sum(dem.values()), 'dem': {k: dem.get(k, 0) for k in TT}, 'trang': trang, 'moi': moi,
            'ten': {'tt': TT, 'loai': Y.LOAI, 'uu': Y.UU}, 'con': max(0, MOI_NGAY - _hom_nay(d, uid)), 'muc': {'tieu': TIEU, 'mo': MO, 'anh': ANH}}


def _dong(r, uid, anh):
    toi = r['nguoi'] == uid
    return {'id': r['id'], 'ma': Y.ma(r['id']), 'tieu': r['tieu'], 'mo': Y.mo_ta(r), 'loai': r['loai'], 'uu': r['uu'], 'tt': r['nhom'], 'ly': r['ly'], 'luc': r['luc'], 'doi': r['doi'] if r['nhom'] != 'cho' else '', 'sua': r['sua'],
            'nguoi': {'ten': r['ten'] or 'Đã nghỉ', 'anh': r['avt'] or '', 'gioi': r['gioi'] or ''}, 'toi': toi, 'so_anh': r['so_anh'],
            'anh': [{k: a[k] for k in ('id', 'ma', 'r', 'c')} for a in anh.get(r['khoa'], [])] if toi else [], **({'xin': r['xin']} if toi else {}), 'sua_duoc': toi and r['nhom'] == 'cho'}


def _hom_nay(d, uid):
    """Tính cả yêu cầu đã rút, để không gửi rồi rút liên tục."""
    return d.execute("SELECT COUNT(*) FROM yc_muc WHERE nguon='nv' AND nguoi=? AND luc>=?", (uid, hom_nay())).fetchone()[0]


# ---------- Gửi, sửa, rút ----------
def _chu(v, ten, it, tran, dong=False):
    """Bỏ ký tự ẩn: người duyệt phải thấy đúng những gì Claude sẽ đọc."""
    if not isinstance(v, str):
        raise Loi(f'{ten} chưa đúng')
    t = ''.join(c for c in v[:tran * 4].replace('\r\n', '\n').replace('\r', '\n') if c in '\n\t' or unicodedata.category(c) not in ('Cc', 'Cf', 'Cs', 'Co', 'Cn'))
    t = chuoi(t if dong else ' '.join(t.split()), tran + 1)
    if not it <= len(t) <= tran:
        raise Loi(f'{ten} dài từ {it} tới {tran} ký tự' if it else f'{ten} tối đa {tran} ký tự')
    return t


def kiem(b):
    """Dữ liệu form, đã kiểm: {tieu, hoi, loai, uu, anh}."""
    tieu, mo = _chu(b.get('tieu'), 'Tiêu đề', 3, TIEU), _chu(b.get('mo', ''), 'Mô tả', 0, MO, True)
    return {'tieu': tieu, 'hoi': Y.ghep(tieu, mo), 'loai': Y.loai_dung(b.get('loai')), 'uu': Y.uu_dung(b.get('uu')), 'anh': trao_doi_anh.anh_gui(b.get('anh', []), A.THU_MUC, ANH, 'yêu cầu')}


def _them_anh(d, khoa, anh):
    if len({r['goc'] for r in d.execute('SELECT goc FROM yc_anh WHERE khoa=? AND an=0', (khoa,))} | {a[0] for a in anh}) > ANH:
        raise Loi(f'Mỗi yêu cầu tối đa {ANH} ảnh')
    d.executemany("INSERT INTO yc_anh(khoa,goc,ma,rong,cao,tu,luc) VALUES(?,?,?,?,?,'tay',?) ON CONFLICT(khoa,goc) DO UPDATE SET an=0", [(khoa, a[0], *a, bay_gio()) for a in anh])


def gui(u, o, dau='nv:'):
    """Luôn vào ngăn Chờ duyệt, kể cả khi người gửi là người giao việc."""
    khoa = dau + secrets.token_hex(12)
    with ghi() as d:
        luc = bay_gio()
        if _hom_nay(d, u['id']) >= MOI_NGAY:
            raise Loi(f'Hôm nay bạn đã gửi đủ {MOI_NGAY} yêu cầu. Mai gửi tiếp, hoặc sửa yêu cầu đang chờ duyệt', 429)
        i = d.execute("INSERT INTO yc_muc(khoa,nguon,hoi,tieu,loai,uu,xin,nguoi,tt,luc) VALUES(?,'nv',?,?,?,?,?,?,'moi',?)", (khoa, o['hoi'], o['tieu'], o['loai'], o['uu'], o['uu'], u['id'], luc)).lastrowid
        G.ghi_doi(d, [{'id': i, 'khoa': khoa, 'nguon': 'nv', 'tt': G.THEM}], 'moi', u['id'], luc)
        _them_anh(d, khoa, o['anh'])
        nhat_ky(u['id'], 'Sổ yêu cầu', f'Gửi {Y.ma(i)}')
    yc_bao.moi(u, o['tieu'], Y.LOAI[o['loai']])
    return {'id': i, 'ma': Y.ma(i)}


def _cua_toi(d, uid, i):
    """Mục của chính người này, còn chờ duyệt. Gọi trong ghi() để không sửa trúng lúc vừa được duyệt."""
    r = one(d.execute("SELECT id,khoa,nguon,tt FROM yc_muc WHERE id=? AND nguon='nv' AND nguoi=? AND tt<>'xoa'", (i, uid)))
    if not r:
        raise Loi('Không thấy yêu cầu này trong các yêu cầu của bạn', 404)
    if r['tt'] not in ('moi', 'tam'):
        raise Loi('Yêu cầu này đã được quyết định nên không sửa, không rút được nữa')
    return r


def sua(uid, i, o, bo):
    """Mức người giao việc đã đổi thì giữ nguyên. lan tăng: bản người giao việc đang xem đã cũ, phải xem lại mới duyệt được."""
    with ghi() as d:
        r = _cua_toi(d, uid, i)
        d.execute('DELETE FROM yc_anh WHERE khoa=? AND id IN(SELECT value FROM json_each(?))', (r['khoa'], json.dumps(bo)))
        _them_anh(d, r['khoa'], o['anh'])
        d.execute('UPDATE yc_muc SET hoi=?,tieu=?,loai=?,uu=CASE WHEN uu=xin THEN ? ELSE uu END,xin=?,sua=?,lan=lan+1 WHERE id=?', (o['hoi'], o['tieu'], o['loai'], o['uu'], o['uu'], bay_gio(), i))
        nhat_ky(uid, 'Sổ yêu cầu', f'Người gửi sửa {Y.ma(i)}')
    return {'id': i, 'ma': Y.ma(i)}


def rut(uid, i):
    with ghi() as d:
        r, luc = _cua_toi(d, uid, i), bay_gio()
        d.execute("UPDATE yc_muc SET tt='xoa',hoi='',tieu='',ly='',doi=?,doi_boi=? WHERE id=?", (luc, uid, i))
        G.ghi_doi(d, [r], 'xoa', uid, luc)
        A.bo_theo_muc(d, [r['khoa']])
        yc_phien_mo.bo_chu([i])
        nhat_ky(uid, 'Sổ yêu cầu', f'Người gửi rút {Y.ma(i)}')
    yc_bao.het_cho()
    return {'id': i}


def anh_cua(uid, ma):
    """Ảnh này có nằm trong yêu cầu của chính người đó không."""
    return nen.db().execute("SELECT 1 FROM yc_anh y JOIN yc_muc m ON m.khoa=y.khoa WHERE y.ma=? AND y.an=0 AND m.nguon='nv' AND m.nguoi=? AND m.tt<>'xoa' LIMIT 1", (ma, uid)).fetchone()


CHUA_BAO = "WHERE nguon='nv' AND bao='' AND tt IN('hang','gui') AND id IN(SELECT value FROM json_each(?))"
MAN_CUA_TOI = yc_bao.MAN_NV


def bao_xong():
    """Sổ ghi việc đã xong thì báo người gửi, mỗi việc một lần. Vòng thông báo gọi (thong_bao._vong). Vừa lên bản thì để ban_len.py báo kèm số bản."""
    from . import ban_len, len_ban
    if ban_len.con_cho(len_ban.tinh_trang()):
        return 0
    with ghi() as d:
        ds = rows(d.execute(f'SELECT id,tieu,nguoi FROM yc_muc {CHUA_BAO} LIMIT 200', (json.dumps(sorted(Y._da_xong())),)))
        d.executemany('UPDATE yc_muc SET bao=? WHERE id=?', [(bay_gio(), r['id']) for r in ds])
    yc_bao.ket_qua([{**r, 'ma': Y.ma(r['id'])} for r in ds], 'xong')
    return len(ds)


# ---------- Đường gọi ----------
# Không khai vai: mọi tài khoản nội bộ đang mở. Đối tác có cửa vào và sổ tài khoản riêng (cong_dt.py), người bị khóa không còn phiên
def _quyen(x):
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)


@route('GET', '/tt/api/so-yeu-cau/nv')
def xem(x):
    """?cua=toi&loai=&tt=&trang=&moi= -> {ds, tong, dem, trang, moi, ten, con, muc}. Xem DOC.md."""
    _quyen(x)
    cua, loai, tt = (x.q.get(k) or '' for k in ('cua', 'loai', 'tt'))
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if cua not in ('', 'toi') or loai and loai not in Y.LOAI or tt and tt not in TT or trang > 10_000 or moi > S.MOI_TOI_DA:
        raise Loi('Bộ lọc, trang hoặc số dòng chưa đúng')
    return danh_sach(x.user['id'], cua, loai, tt, trang, moi, so_nguyen(x.q['id'], 'Yêu cầu') if x.q.get('id') else 0)


@route('POST', '/tt/api/so-yeu-cau/nv')
def lam(x):
    """{viec:'gui', tieu, mo, loai, uu, anh:[[mã, rộng, cao]]} -> {id, ma}; {viec:'sua', id, ...như trên, bo:[id ảnh]} -> {id, ma}; {viec:'rut', id} -> {id}."""
    _quyen(x)
    b, viec = x.body, x.body.get('viec')
    if viec not in ('gui', 'sua', 'rut'):
        raise Loi('Việc cần làm chưa đúng')
    chan_don.qua(x.user['id'], 'yc')
    if viec == 'gui':
        return gui(x.user, kiem(b))
    i = so_nguyen(b.get('id'), 'Yêu cầu')
    if viec == 'rut':
        return rut(x.user['id'], i)
    bo = b.get('bo', [])
    if not isinstance(bo, list) or len(bo) > A.MOI_MUC or any(type(n) is not int or not 0 < n < 2**53 for n in bo):
        raise Loi('Ảnh cần bỏ chưa đúng')
    return sua(x.user['id'], i, kiem(b), bo)


@route('GET', '/tt/api/so-yeu-cau/nv/anh')
def xem_anh(x):
    """?ma=&nho=1&tai=1: tệp ảnh trong yêu cầu của chính mình."""
    _quyen(x)
    ma = x.q.get('ma') or ''
    if not anh_cua(x.user['id'], ma):
        raise Loi('Không có ảnh', 404)
    return trao_doi_anh.dua(x, A.THU_MUC, ma)


@route('POST', '/tt/api/so-yeu-cau/nv/anh', raw=1_500_000)
def tai_anh(x):
    """Tải một ảnh lên, trả {ma}. ?nho=<mã>: bản nhỏ của ảnh đó. Ảnh chỉ thành của yêu cầu khi gửi kèm ở đường trên."""
    _quyen(x)
    return {'ma': trao_doi_anh.nhan(x, A.THU_MUC)}
