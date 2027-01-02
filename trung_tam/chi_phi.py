"""Chi phí AI và GitHub theo tháng (YC-173), thẻ Chi phí của Phòng Công nghệ. Tiền chỉ từ số hóa đơn người nhập; CRM đem chia cho số việc đã xong trong Sổ yêu cầu và số lượt kiểm trên GitHub.
Thiếu một trong hai vế thì không chia, không ước: trả null và màn ghi Chưa có số."""
import re

from . import chi_phi_dem, nen, so_loi, so_yeu_cau
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen
from .pl_dau_vao import _quyen

TRAN, MOI_TOI_DA, SOM = 10_000_000_000, 60, '2024-01'  # tiền tối đa một ô; số tháng mỗi trang; tháng sớm nhất nhập được
THANG = re.compile(r'20\d\d-(0[1-9]|1[0-2])')


def khoi_tao():
    nen.db().executescript("""CREATE TABLE IF NOT EXISTS cp_thang(thang TEXT PRIMARY KEY, ai INTEGER, github INTEGER, ghi_chu TEXT NOT NULL DEFAULT '', phien INTEGER NOT NULL DEFAULT 1,
  luc TEXT NOT NULL, boi INTEGER NOT NULL) WITHOUT ROWID;""")


def viec_xong():
    """({tháng: số việc đã xong}, ngày Sổ bắt đầu ghi). Chỉ đếm yêu cầu, không đếm câu hỏi, điều tự học. Dòng chờ lên bản mà bản đã lên thì tính theo bước cuối có giờ."""
    ds, ra = so_yeu_cau.doc(), {}
    for d in ds:
        luc = d['xong_luc'] or (max((b['luc'] for b in d['tien_trinh'] if b.get('luc')), default='') if d['tt'] == 'cho_len' and so_loi.BAN else '')
        if d['kieu'] == 'yeu_cau' and luc:
            ra[luc[:7]] = ra.get(luc[:7], 0) + 1
    return ra, min((d['luc'] for d in ds), default='')[:10]


def chia(tien, so):
    """Tiền chia đều, làm tròn tới đồng. None khi thiếu tiền hoặc không có gì để chia."""
    return None if tien is None or not so else (2 * tien + so) // (2 * so)


def _sau(th):
    n, t = map(int, th.split('-'))
    return f'{n + t // 12}-{t % 12 + 1:02d}'


def _vi_sao(h, th, viec, tu, n, m, du_dau, du_cuoi):
    """Vì sao tháng này chưa chia được: (mỗi việc, mỗi lượt kiểm). '' khi chia được."""
    gio = lambda t: f'{t[11:16]} {t[8:10]}/{t[5:7]}/{t[:4]}'  # noqa: E731
    thieu = [ten for k, ten in (('ai', 'tiền AI'), ('github', 'tiền GitHub')) if h[k] is None]
    so = f'{tu[8:10]}/{tu[5:7]}/{tu[:4]}'
    viec_ = ('Chưa đọc được Sổ yêu cầu' if not tu else f'Sổ yêu cầu chỉ ghi từ {so}, tháng này chưa có Sổ' if th < tu[:7] else f'Sổ yêu cầu chỉ ghi từ {so}, chưa đủ cả tháng nên không chia' if th == tu[:7] and tu[8:10] != '01'
             else 'Chưa nhập ' + ' và '.join(thieu) if thieu else '' if viec else 'Tháng này chưa có việc nào xong')
    luot = ('Chưa nhập tiền GitHub' if h['github'] is None else 'Chưa đọc được lượt kiểm từ GitHub' if not m else f"Mới đếm được lượt kiểm từ {gio(m['tu'])}, chưa đủ từ đầu tháng" if not du_dau
            else f"Mới đọc GitHub tới {gio(m['doc'])}, chưa qua hết tháng" if not du_cuoi else '' if n else 'Tháng này không có lượt kiểm nào')
    return viec_, luot


def mot_thang(th, h, viec, tu, luot, m, nay):
    """Một dòng của bảng. viec null: tháng trước khi có Sổ. viec_tu, luot_toi: có khi số đếm chỉ gồm một phần tháng, khi đó không đem chia."""
    h = h or {'ai': None, 'github': None, 'ghi_chu': '', 'phien': 0, 'luc': ''}
    v = viec.get(th, 0) if tu and th >= tu[:7] else None
    dau, du_viec = th + '-01T00:00:00', bool(tu) and tu <= th + '-01'
    du_dau, du_cuoi = bool(m) and m['tu'] <= dau, bool(m) and m['doc'] >= _sau(th) + '-01T00:00:00'
    k = luot.get(th, {'dat': 0, 'hong': 0}) if du_dau and m['doc'] > dau else None
    n = k and k['dat'] + k['hong']
    tong = None if h['ai'] is None or h['github'] is None else h['ai'] + h['github']
    chia_v = v if du_viec else None
    vi_viec, vi_luot = _vi_sao(h, th, v, tu, n, m, du_dau, du_cuoi)
    return {x: h[x] for x in ('ai', 'github', 'ghi_chu', 'phien', 'luc')} | {
        'thang': th, 'dang': th == nay[:7], 'tong': tong, 'viec': v, 'viec_tu': tu if v is not None and not du_viec else '', 'kiem': k, 'luot': n, 'luot_toi': m['doc'] if k and not du_cuoi else '',
        'moi_viec': chia(tong, chia_v), 'ai_viec': chia(h['ai'], chia_v), 'gh_viec': chia(h['github'], chia_v), 'moi_luot': chia(h['github'], n) if du_cuoi else None, 'vi_viec': vi_viec, 'vi_luot': vi_luot}


def bang(nay):
    """Mọi tháng từ tháng đầu có dữ liệu tới tháng này, mới nhất trước, và nguồn của từng con số."""
    nhap, (viec, tu), luot, m = {r['thang']: r for r in rows(nen.db().execute('SELECT * FROM cp_thang'))}, viec_xong(), chi_phi_dem.theo_thang(), _moc()
    dau, cac = min([nay[:7], *nhap, *viec, *luot]), []
    while dau <= nay[:7]:
        cac.append(dau)
        dau = _sau(dau)
    het = bool(m) and m['tu'] == chi_phi_dem.DAU
    return [mot_thang(th, nhap.get(th), viec, tu, luot, m, nay) for th in reversed(cac)], {'viec_tu': tu, 'kiem_tu': '' if not m or het else m['tu'], 'kiem_co': bool(m), 'kiem_het': het, 'kiem_toi': m['doc'] if m else ''}


def _moc():
    m = chi_phi_dem.moc()
    return m and {**m, 'doc': m.get('doc') or m['cuoi']}


def _thang(th):
    if not isinstance(th, str) or not THANG.fullmatch(th) or not SOM <= th <= nen.hom_nay()[:7]:
        raise Loi(f'Chọn tháng từ {SOM[5:]}/{SOM[:4]} tới tháng này')
    return th


def dang_luu(th):
    """Số hóa đơn đang lưu của một tháng; chưa nhập thì trống, phiên 0."""
    return one(nen.db().execute('SELECT thang,ai,github,ghi_chu,phien FROM cp_thang WHERE thang=?', (th,))) or {'thang': th, 'ai': None, 'github': None, 'ghi_chu': '', 'phien': 0}


@route('GET', '/tt/api/phong-lap-trinh/chi-phi', vai=('chu',))
def xem(x):
    """?trang&moi (12, tối đa 60 tháng) -> {ds: [tháng], dau: tháng mới nhất có số hóa đơn, không theo trang, tong, trang, moi, nay, som, nguon}, xem DOC.md. Số nào thiếu thì null.
    ?thang=YYYY-MM -> {thang: số hóa đơn đang lưu của đúng tháng đó}, để nạp vào ô trước khi cho sửa."""
    _quyen(x)
    if x.q.get('thang') is not None:
        return {'thang': dang_luu(_thang(x.q['thang']))}
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 12, 'Số tháng')
    if moi > MOI_TOI_DA:
        raise Loi(f'Mỗi trang tối đa {MOI_TOI_DA} tháng')
    nay = nen.hom_nay()
    ds, nguon = bang(nay)
    dau = next((r for r in ds if r['tong'] is not None), None) or next((r for r in ds if r['phien']), ds[0])
    return {'ds': ds[(trang - 1) * moi:trang * moi], 'dau': dau, 'tong': len(ds), 'trang': trang, 'moi': moi, 'nay': nay[:7], 'som': SOM, 'nguon': nguon}


def _tien(v, ten):
    if v is None or v == '':
        return None
    if type(v) is not int or not 0 <= v <= TRAN:
        raise Loi(f'{ten} phải là số tiền Việt, từ 0 tới 10 tỷ đồng. Chưa có hóa đơn thì để trống')
    return v


def luu(uid, th, ai, github, ghi_chu, phien):
    """Ghi số của một tháng, trả phiên mới. Gửi lại đúng số đã lưu thì coi như xong; người khác vừa sửa thì báo, không đè."""
    with ghi() as d:
        cu = one(d.execute('SELECT * FROM cp_thang WHERE thang=?', (th,)))
        if cu and (cu['ai'], cu['github'], cu['ghi_chu']) == (ai, github, ghi_chu):
            return cu['phien']
        if (cu['phien'] if cu else 0) != phien:
            raise Loi('Số tháng này vừa được sửa ở nơi khác. Mở lại để xem số mới rồi sửa', 409)
        if not cu and ai is None and github is None:
            raise Loi('Nhập ít nhất một số hóa đơn')
        d.execute('INSERT INTO cp_thang(thang,ai,github,ghi_chu,phien,luc,boi) VALUES(?,?,?,?,?,?,?) ON CONFLICT(thang) DO UPDATE SET ai=excluded.ai, github=excluded.github, ghi_chu=excluded.ghi_chu, phien=excluded.phien, luc=excluded.luc, boi=excluded.boi',
                  (th, ai, github, ghi_chu, phien + 1, bay_gio(), uid))
        nhat_ky(uid, 'Sửa chi phí AI, GitHub' if cu else 'Nhập chi phí AI, GitHub', f'Tháng {th[5:]}/{th[:4]}')  # không ghi số tiền: người khác cũng đọc được nhật ký
    return phien + 1


@route('POST', '/tt/api/phong-lap-trinh/chi-phi', vai=('chu',))
def nhap(x):
    """{thang: 'YYYY-MM', ai, github: số đồng hoặc null, ghi_chu, phien: phiên đang xem, chưa nhập là 0} -> {phien}"""
    _quyen(x)
    b = x.body if isinstance(x.body, dict) else {}
    th, phien, ghi_chu = b.get('thang'), b.get('phien'), '' if b.get('ghi_chu') is None else b['ghi_chu']
    _thang(th)
    if phien is None:
        raise Loi('Chưa rõ bạn đang sửa bản nào của tháng này. Mở lại màn để nạp số đang có rồi sửa', 409)
    if type(phien) is not int or phien < 0 or not isinstance(ghi_chu, str) or len(ghi_chu) > 300:
        raise Loi('Ghi chú tối đa 300 chữ cái' if isinstance(ghi_chu, str) and len(ghi_chu) > 300 else 'Dữ liệu gửi lên chưa đúng, mở lại màn rồi nhập')
    return {'phien': luu(x.user['id'], th, _tien(b.get('ai'), 'Tiền AI'), _tien(b.get('github'), 'Tiền GitHub'), chuoi(ghi_chu, 300), phien)}
