"""Nhân sự, mảng 4: bảng công của quản lý (theo ngày, theo tháng), sửa công, chốt công, Excel. Hợp đồng: NHAN-SU.md
Tháng đã chốt luôn đọc từ chot.du_lieu, không tính lại: đổi ca, đổi ngày lễ về sau không làm lệch bảng đã trả lương."""
import datetime as dt
import json

from . import nen
from . import ns_nen as N
from .nen import Loi, one, route, rows

NHOM = ('vang', 'chua', 'thieu', 'tre', 'nghi', 'dang')
THU = ('T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN')
SO_LOI = 100  # chỉ kèm chừng này việc cần xử lý khi chốt, còn lại báo bằng số đếm


def khoi_tao():
    # Mở chốt thì bản đã chốt chuyển sang đây, không mất: còn đối chiếu được với lương đã trả
    N.db().execute('CREATE TABLE IF NOT EXISTS chot_cu(id INTEGER PRIMARY KEY, thang TEXT NOT NULL, luc TEXT NOT NULL, boi INTEGER, du_lieu TEXT NOT NULL, mo_luc TEXT NOT NULL, mo_boi INTEGER, ly_do TEXT NOT NULL)')


# ---------- Lấy số liệu ----------
def _xem(x):
    xem = N.duoc_xem(x.user)
    if xem is not None and not xem:
        raise Loi('Bảng công dành cho người quản lý. Xem công của bạn ở màn Chấm công', 403)
    return xem


def _loc(x):
    return nen.so_nguyen(x.q['phong'], 'Phòng') if x.q.get('phong') else 0


def _trang(x, ds):
    trang = nen.so_nguyen(x.q.get('trang') or 1, 'Trang')
    moi = nen.so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if moi not in (10, 20, 50, 100):
        raise Loi('Số dòng chưa đúng')
    return ds[(trang - 1) * moi:trang * moi]


def _ten_tk():
    return {r['id']: r['ten'] for r in nen.db().execute('SELECT id,ten FROM tai_khoan')}


def _ngay_vn(i):
    return f'{i[8:]}/{i[5:7]}/{i[:4]}'


def _thang_vn(t):
    return f'{t[5:]}/{t[:4]}'


def _chot(t):
    r = one(N.db().execute('SELECT * FROM chot WHERE thang=?', (t,)))
    return r and r | {'du_lieu': json.loads(r['du_lieu'])}


def _nhan_vien(tu, den):
    """Người có ít nhất một ngày làm trong khoảng."""
    return rows(N.db().execute("SELECT * FROM nhan_vien WHERE ngay_vao<=? AND NOT(nghi_viec=1 AND ngay_nghi<>'' AND ngay_nghi<?)", (den, tu)))


def bang_thang(t, xem=None, phong=0, nv=0, phep=True):
    """(danh sách {nv, ngay, tong, chuan, phep}, {ngày lễ: tên}, dòng chốt hoặc None). Đã chốt thì lấy nguyên bản đã lưu."""
    tu, den = N.dau_cuoi(t)
    c = _chot(t)

    def giu(i, p):
        return (xem is None or i in xem) and (not nv or i == nv) and (not phong or p == phong)
    if c:
        le, ds = c['du_lieu']['le'], [r for r in c['du_lieu']['nv'].values() if giu(r['nv']['id'], r['nv']['phong_id'])]
    else:
        le = {r['ngay']: r['ten'] for r in N.db().execute('SELECT * FROM ngay_le WHERE ngay BETWEEN ? AND ?', (tu, den))}
        nguoi = [n for n in _nhan_vien(tu, den) if giu(n['id'], n['phong_id'])]
        k = N.tinh(nguoi, tu, den)
        ds = [{'nv': g, 'ngay': k[n['id']], 'tong': N.tong(k[n['id']]), 'chuan': N.chuan(n, tu, den), 'phep': N.phep(n, int(t[:4])) if phep else None} for n, g in zip(nguoi, N.gon(nguoi))]
    return sorted(ds, key=lambda r: (r['nv']['phong'], r['nv']['ma'])), le, c


def _can_xem(k, d, nay):
    """Ngày đã qua mà còn thiếu giờ hoặc vắng không đơn."""
    return d < nay and bool(k['thieu'] or k['vang'])


def _don_ngay(tu, den, ids, tt):
    o = lambda ds: ','.join('?' * len(ds))
    return rows(N.db().execute(f"SELECT * FROM don WHERE trang_thai IN({o(tt)}) AND tu<=? AND den>=? AND nv_id IN({o(ids)}) ORDER BY tu,id", (*tt, den, tu, *ids))) if ids else []


def _don_gon(r):
    return {k: r[k] for k in ('id', 'loai', 'tu', 'den', 'buoi', 'gio_vao', 'gio_ra', 'phut', 'ly_do', 'trang_thai')}


# ---------- Một ngày ----------
def _nhom(n, k):
    """Nhóm để đếm và lọc. 'khong': ngày nghỉ, ngày lễ, chưa tới. 'mien': người không phải chấm công."""
    tt = k['tt']
    if tt in ('le', 'nghi', 'sau'):
        return 'khong'
    if tt == 'nghi_don':
        return 'nghi'
    if tt in ('vang', 'thieu', 'chua'):
        return tt
    if not n['cham'] and not k['vao']:
        return 'mien'
    if tt == 'nua':
        if k['vang']:
            return 'vang'
        if not k['vao'] and k['phep'] + k['che_do'] + k['khong_luong']:
            return 'nghi'
    return 'dang'


def _hang(r):
    if r['nhom'] == 'dang':
        return 3 if r['kq']['muon'] else 4 if r['kq']['som'] else 6
    return {'vang': 0, 'chua': 1, 'thieu': 2, 'nghi': 5, 'mien': 7, 'khong': 8}[r['nhom']]


@route('GET', '/tt/api/ns/bang/ngay')
def theo_ngay(x):
    xem, nay = _xem(x), N.nay()
    d = N.ngay(x.q.get('ngay') or nay)
    phong, nhom = _loc(x), x.q.get('nhom') or ''
    if nhom and nhom not in NHOM:
        raise Loi('Nhóm lọc chưa đúng')
    c = _chot(d[:7])
    if c:
        ds, le, _ = bang_thang(d[:7], xem, phong)
        ds = [{'nv': r['nv'], 'kq': r['ngay'][d]} for r in ds if d in r['ngay']]
        ten_le, ca = le.get(d, ''), {}
    else:
        nguoi = [n for n in _nhan_vien(d, d) if (xem is None or n['id'] in xem) and (not phong or n['phong_id'] == phong)]
        k = N.tinh(nguoi, d, d)
        ds = [{'nv': g, 'kq': k[n['id']][d]} for n, g in zip(nguoi, N.gon(nguoi)) if d in k[n['id']]]
        r = N.db().execute('SELECT ten FROM ngay_le WHERE ngay=?', (d,)).fetchone()
        lc = N.lich_ca()
        ten_le, ca = r['ten'] if r else '', {n['id']: (N.lich_ngay(N.ca_cua(n, lc), d) or {}).get('vao', '') for n in nguoi}
    dn = {}
    for r in _don_ngay(d, d, [r['nv']['id'] for r in ds], ('cho', 'duyet')):
        dn.setdefault(r['nv_id'], []).append(_don_gon(r))
    for r in ds:
        r.update(nhom=_nhom(r['nv'], r['kq']), don=dn.get(r['nv']['id'], []), ca_vao=ca.get(r['nv']['id'], ''))
    dem = {n: sum(r['nhom'] == n for r in ds) for n in NHOM} | {'tre': sum(r['kq']['muon'] > 0 for r in ds)}
    loc = sorted((r for r in ds if not nhom or r['nhom'] == nhom or nhom == 'tre' and r['kq']['muon'] > 0), key=lambda r: (_hang(r), -r['kq']['muon'], r['nv']['phong'], r['nv']['ma']))
    return {'ngay': d, 'nay': nay, 'le': ten_le, 'chot': bool(c), 'dem': dem, 'moi_nguoi': len(ds), 'ds': _trang(x, loc), 'tong': len(loc)}


# ---------- Cả tháng ----------
@route('GET', '/tt/api/ns/bang/thang')
def theo_thang(x):
    """nv=<id>: chỉ một người, kèm phép còn (để vẽ lịch của người đó)."""
    xem, nay = _xem(x), N.nay()
    t = N.thang(x.q.get('thang') or nay[:7])
    nv = N.nhan_vien(x.q['nv'], xem)['id'] if x.q.get('nv') else 0
    ds, le, c = bang_thang(t, xem, _loc(x), nv, phep=bool(nv))
    tong, ds = len(ds), _trang(x, ds)
    for r in ds:
        r['can_xem'] = sum(_can_xem(k, d, nay) for d, k in r['ngay'].items())
        r['ngay'] = {d: {i: k[i] for i in ('tt', 'hieu', 'vao', 'ra', 'muon', 'som', 'cong', 'vang', 'ngoai_vp')} for d, k in r['ngay'].items()}
        if not nv:
            r['phep'] = None
    truoc = (dt.date.fromisoformat(nay[:7] + '-01') - dt.timedelta(1)).isoformat()[:7]
    hr = N.la_hr(x.user)
    return {'thang': t, 'nay': nay, 'cac_ngay': N.cac_ngay(*N.dau_cuoi(t)), 'le': le, 'ds': ds, 'tong': tong,
            'chot': c and {'luc': c['luc'], 'boi': _ten_tk().get(c['boi'], ''), 'ly_do': c['du_lieu'].get('ly_do', ''), 'con': len(c['du_lieu'].get('canh_bao', []))},
            'duoc': {'chot': hr and not c and t < nay[:7], 'mo': bool(c) and x.la('chu'), 'excel': hr or x.la('lanh_dao', 'ke_toan')},
            'nhac_chot': truoc if hr and t == nay[:7] and not N.da_chot(truoc) and _nhan_vien(*N.dau_cuoi(truoc)) else ''}


# ---------- Một ô: xem và sửa ----------
def _moc(nv, d):
    """Dấu của giờ đang hiện: người khác vừa sửa thì khác đi."""
    return N.db().execute('SELECT COALESCE(MAX(id),0) FROM cham WHERE nv_id=? AND ngay=?', (nv, d)).fetchone()[0]


def _ket_qua(n, d):
    c = _chot(d[:7])
    r = (c['du_lieu']['nv'].get(str(n['id'])) or {'ngay': {}})['ngay'] if c else N.tinh([n], d, d)[n['id']]
    return r.get(d), c


@route('GET', '/tt/api/ns/bang/o')
def mot_o(x):
    n, d = N.nhan_vien(x.q.get('nv'), _xem(x)), N.ngay(x.q.get('ngay'))
    kq, c = _ket_qua(n, d)
    if not kq:
        raise Loi('Ngày này người đó chưa vào làm hoặc đã nghỉ việc', 404)
    ten = _ten_tk()
    cham = [{**{k: r[k] for k in ('id', 'luc', 'loai', 'nguon', 'vp', 'may', 'ly_do', 'bo', 'tao')}, 'boi': ten.get(r['boi'], '')}
            for r in N.db().execute('SELECT * FROM cham WHERE nv_id=? AND ngay=? ORDER BY tao,id', (n['id'], d))]
    don = [_don_gon(r) | {'duyet_boi': ten.get(r['duyet_boi'], ''), 'tra_loi': r['tra_loi']} for r in _don_ngay(d, d, [n['id']], ('cho', 'duyet', 'tu_choi'))]
    duoc = N.duoc_duyet(x.user, n['id'])
    minh = N.cua(x.user)
    vi_sao = ('Tháng này đã chốt công' if c else 'Chưa tới ngày này' if d > N.nay() else '' if duoc
              else 'Bạn không tự sửa công của mình được. Hãy gửi đơn Bổ sung giờ công' if minh and minh['id'] == n['id'] else 'Bạn chỉ xem được, quản lý trực tiếp hoặc nhân sự sửa')
    lich = N.lich_ngay(N.ca_cua(n), d)
    return {'nv': N.gon([n])[0], 'ngay': d, 'kq': kq, 'ca': {k: lich[k] for k in ('vao', 'ra')} if lich else None, 'cham': cham, 'dung': rows(N.db().execute('SELECT tu,den FROM tam_dung WHERE nv_id=? AND ngay=? ORDER BY tu', (n['id'], d))), 'don': don, 'sua': not vi_sao, 'vi_sao': vi_sao, 'duyet': duoc, 'moc': _moc(n['id'], d)}


@route('POST', '/tt/api/ns/bang/sua')
def sua(x):
    b, minh = x.body, N.cua(x.user)
    nv = nen.so_nguyen(b.get('nv'), 'Nhân viên')
    if minh and minh['id'] == nv and not N.duoc_duyet(x.user, nv):
        raise Loi('Bạn không tự sửa công của mình được. Hãy gửi đơn Bổ sung giờ công', 403)
    n = N.nhan_vien(nv, _xem(x))
    if not N.duoc_duyet(x.user, nv):
        raise Loi('Bạn chỉ xem được công của người này', 403)
    d = N.ngay(b.get('ngay'))
    vao, ra, ly_do = N.hh(b.get('vao'), 'Giờ vào', True), N.hh(b.get('ra'), 'Giờ ra', True), nen.chuoi(b.get('ly_do'), 300)
    if d > N.nay():
        raise Loi('Chưa tới ngày này nên chưa sửa công được')
    if not N.dang_lam(n, d):
        raise Loi('Ngày này người đó chưa vào làm hoặc đã nghỉ việc')
    if len(ly_do) < 3:
        raise Loi('Ghi lý do sửa công, ví dụ: quên bấm kết thúc')
    with N.ghi() as g:
        N.chan_chot(d)
        if b.get('moc') is not None and b['moc'] != _moc(nv, d):
            raise Loi('Giờ của ngày này vừa được cập nhật. Đóng ô này, mở lại rồi sửa', 409)
        cu = N.tinh([n], d, d)[nv][d]
        # Ô không đổi thì giữ dòng gốc người đó đã bấm
        vao, ra = '' if vao == cu['vao'] else vao, '' if ra == cu['ra'] else ra
        if not vao and not ra:
            raise Loi('Giờ chưa đổi. Nhập giờ vào hoặc giờ ra cần sửa')
        N.dat_gio(g, nv, d, vao, ra, 'tay', x.user['id'], ly_do)
        kq = N.tinh([n], d, d)[nv][d]
    doi = ', '.join(f'{ten} {cu[k] or "trống"} thành {kq[k]}' for ten, k in (('giờ vào', 'vao'), ('giờ ra', 'ra')) if cu[k] != kq[k])
    nen.nhat_ky(x.user['id'], 'Sửa công', f'{n["ten"]} ngày {_ngay_vn(d)}: {doi}. Lý do: {ly_do}')
    return {'kq': kq}


# ---------- Chốt công ----------
def _viec_con(t, ds):
    """Việc nên xử lý trước khi chốt: đơn chờ duyệt, ngày thiếu giờ. Vắng không đơn chỉ đếm để người chốt nhìn lại."""
    tu, den = N.dau_cuoi(t)
    ten = {r['nv']['id']: r['nv']['ten'] for r in ds}
    don = [{'loai': 'don', 'id': r['id'], 'nv': r['nv_id'], 'ten': ten[r['nv_id']], 'ngay': max(r['tu'], tu), 'den': min(r['den'], den), 'don': r['loai']} for r in _don_ngay(tu, den, list(ten), ('cho',))]
    thieu, vang = ([{'loai': loai, 'nv': r['nv']['id'], 'ten': r['nv']['ten'], 'ngay': d, 'vao': k['vao'], 'ra': k['ra']} for r in ds for d, k in r['ngay'].items() if k[loai]] for loai in ('thieu', 'vang'))
    return don, thieu, vang


def _duoc_chot(x, t):
    N.can_hr(x)
    if t >= N.nay()[:7]:
        raise Loi('Hết tháng mới chốt công được')
    if N.da_chot(t):
        raise Loi(f'Công tháng {_thang_vn(t)} đã chốt rồi', 409)


@route('GET', '/tt/api/ns/bang/truoc-chot')
def truoc_chot(x):
    """Xem trước khi bấm chốt: bao nhiêu người, bao nhiêu công, còn vướng gì."""
    t = N.thang(x.q.get('thang'))
    _duoc_chot(x, t)
    ds, _, _ = bang_thang(t, phep=False)
    don, thieu, vang = _viec_con(t, ds)
    return {'thang': t, 'nguoi': len(ds), 'luong': sum(r['tong']['luong'] for r in ds), 'so': {'don': len(don), 'thieu': len(thieu), 'vang': len(vang)}, 'don': don[:SO_LOI], 'thieu': thieu[:SO_LOI], 'vang': vang[:SO_LOI]}


@route('POST', '/tt/api/ns/bang/chot')
def chot(x):
    """Còn vướng thì trả {ok: false, don, thieu} và chưa chốt gì."""
    t, van, ly_do = N.thang(x.body.get('thang')), x.body.get('van_chot') is True, nen.chuoi(x.body.get('ly_do'), 300)
    N.can_hr(x)
    with N.ghi() as d:
        _duoc_chot(x, t)
        ds, le, _ = bang_thang(t)
        if not ds:
            raise Loi('Tháng này chưa có ai trong bảng công')
        don, thieu, _ = _viec_con(t, ds)
        con = don + thieu
        if con and not van:
            return {'ok': False, 'so': {'don': len(don), 'thieu': len(thieu)}, 'don': don[:SO_LOI], 'thieu': thieu[:SO_LOI]}
        if con and len(ly_do) < 3:
            raise Loi('Ghi lý do vì sao vẫn chốt khi còn việc chưa xử lý')
        du_lieu = {'thang': t, 'nv': {str(r['nv']['id']): r for r in ds}, 'le': le, 'canh_bao': con, 'ly_do': ly_do if con else ''}
        d.execute('INSERT INTO chot VALUES(?,?,?,?)', (t, N.gio().isoformat(), x.user['id'], json.dumps(du_lieu, ensure_ascii=False, separators=(',', ':'))))
    nen.nhat_ky(x.user['id'], 'Chốt công', f'Tháng {_thang_vn(t)}, {len(ds)} người' + (f'. Vẫn chốt khi còn {len(don)} đơn chờ, {len(thieu)} ngày thiếu giờ. Lý do: {ly_do}' if con else ''))
    return {'ok': True, 'nguoi': len(ds)}


@route('POST', '/tt/api/ns/bang/mo-chot', vai=('chu',))
def mo_chot(x):
    t, ly_do = N.thang(x.body.get('thang')), nen.chuoi(x.body.get('ly_do'), 300)
    if len(ly_do) < 3:
        raise Loi('Ghi lý do mở chốt')
    with N.ghi() as d:
        r = one(d.execute('SELECT * FROM chot WHERE thang=?', (t,)))
        if not r:
            raise Loi(f'Công tháng {_thang_vn(t)} chưa chốt', 409)
        if d.execute('SELECT 1 FROM luong_chot WHERE thang=?', (t,)).fetchone():
            raise Loi(f'Lương tháng {_thang_vn(t)} đã duyệt. Mở lại lương trước rồi mới mở chốt công')
        d.execute('DELETE FROM luong_trinh WHERE thang=?', (t,))
        nen.chen(d, 'chot_cu', r | {'mo_luc': N.gio().isoformat(), 'mo_boi': x.user['id'], 'ly_do': ly_do})
        d.execute('DELETE FROM chot WHERE thang=?', (t,))
    nen.nhat_ky(x.user['id'], 'Mở chốt công', f'Tháng {_thang_vn(t)}. Lý do: {ly_do}')


# ---------- Excel ----------
@route('GET', '/tt/api/ns/bang/excel', vai=('nhan_su', 'lanh_dao', 'ke_toan'))
def excel(x):
    t = N.thang(x.q.get('thang') or N.nay()[:7])
    ds, _, c = bang_thang(t, phong=_loc(x), phep=False)
    ngay = N.cac_ngay(*N.dau_cuoi(t))
    so = lambda v: round(v, 2)
    cot = [('Mã', 9), ('Họ tên', 24), ('Phòng', 13), ('Công chuẩn', 11), ('Công làm', 10), ('Nghỉ phép', 10), ('Ngày lễ', 9), ('Công hưởng lương', 17), ('Nghỉ chế độ', 12), ('Nghỉ không lương', 17), ('Vắng không đơn', 15), ('Ngày thiếu giờ', 14),
           ('Số lần trễ', 11), ('Phút trễ', 9), ('Số lần về sớm', 14), ('Phút về sớm', 12), ('Làm thêm (phút)', 16)] + [(f'{i[8:]} {THU[dt.date.fromisoformat(i).weekday()]}', 7) for i in ngay]
    dong = [[c_[0] for c_ in cot]]
    for r in ds:
        g = r['tong']
        dong.append([r['nv']['ma'], r['nv']['ten'], r['nv']['phong'], so(r['chuan']), *(so(g[k]) for k in ('cong', 'phep', 'le', 'luong', 'che_do', 'khong_luong', 'vang', 'thieu', 'lan_muon', 'muon', 'lan_som', 'som', 'them')),
                     *(r['ngay'].get(i, {}).get('hieu', '') for i in ngay)])
    return N.xlsx(f'Bảng công {t[5:]}-{t[:4]}' + ('' if c else ' (chưa chốt)'), dong, [w for _, w in cot])
