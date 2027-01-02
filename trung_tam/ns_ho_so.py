"""Nhân sự, mảng Hồ sơ: nhân viên, hợp đồng, tài sản, việc nhận và nghỉ việc, phòng ban. Hợp đồng chung: NHAN-SU.md
Hồ sơ riêng (SĐT, địa chỉ, ngày sinh, hợp đồng) chỉ Chủ hệ thống, Quản trị nhân sự và chính người đó xem được."""
import datetime as dt
import re
import unicodedata

from . import nen
from . import ns_don_tu as DT, ns_nen as N, ns_nghi_khoa as NK
from .nen import Loi, one, route, rows

HR = ('nhan_su',)  # Chủ hệ thống luôn qua
LOAI_HD = ('Thử việc', 'Xác định thời hạn', 'Không xác định thời hạn', 'Cộng tác viên', 'Thực tập')
VO_HAN = 'Không xác định thời hạn'
V_TAI_KHOAN, V_THIET_BI, V_KHOA = 'Tạo tài khoản CRM và cấp quyền', 'Thu hồi thiết bị', 'Khóa tài khoản CRM và giao lại khách'
VIEC = {'vao': ('Ký hợp đồng', V_TAI_KHOAN, 'Bàn giao thiết bị', 'Giới thiệu quy trình phòng', 'Hướng dẫn chấm công và xin nghỉ'),
        'nghi': (V_THIET_BI, V_KHOA, 'Bàn giao công việc', 'Chốt công và phép còn lại', 'Rút quyền Drive, Slack, trang bán hàng')}
THU_VIEC = 60    # ngày, dùng khi hồ sơ thử việc chưa có hợp đồng hay ngày chính thức
NGHI_NGAN = 30   # nghỉ việc rồi quay lại trong ngần này ngày: coi như nghỉ không lương, giữ ngày vào làm
LIEN_HE = {'sdt': 'số điện thoại', 'email': 'email', 'dia_chi': 'địa chỉ', 'khan_ten': 'người liên hệ khẩn', 'khan_sdt': 'SĐT người liên hệ khẩn'}
TEN_COT = LIEN_HE | {'ma': 'mã', 'ten': 'họ tên', 'tai_khoan_id': 'tài khoản CRM', 'phong_id': 'phòng', 'chuc_danh': 'chức danh', 'quan_ly_id': 'quản lý', 'ca_id': 'ca làm', 'loai': 'loại nhân viên',
                     'ngay_vao': 'ngày vào làm', 'ngay_chinh': 'ngày chính thức', 'ngay_sinh': 'ngày sinh', 'gioi': 'giới tính', 'cham': 'chấm công', 'ghi_chu': 'ghi chú'}


# ---------- Kiểm dữ liệu ----------
def _chu(v, dai=200, dong=False):
    """Chữ người dùng nhập; dong=True giữ xuống dòng."""
    if isinstance(v, (dict, list)):
        raise Loi('Dữ liệu gửi lên chưa đúng')
    v = nen.chuoi(v, dai * 2).encode('utf-8', 'ignore').decode()
    return (v if dong else ' '.join(v.split()))[:dai].strip()


def _ma(v, ten):
    """Mã tùy chọn: trống hoặc 0 là không chọn."""
    return None if v in (None, '', 0, '0') else nen.so_nguyen(v, ten)


def _sdt(v, ten='Số điện thoại'):
    v = re.sub(r'[\s.()-]', '', _chu(v, 30))
    v = '0' + v[3:] if v.startswith('+84') else v
    if v and not re.fullmatch(r'0\d{9,10}|\+\d{8,14}', v):
        raise Loi(ten + ' chưa đúng. Nhập 10 số, bắt đầu bằng 0')
    return v


def _lien_he(b):
    kq = {}
    for k in LIEN_HE:
        if k in b:
            kq[k] = _sdt(b[k], 'SĐT người liên hệ khẩn' if k == 'khan_sdt' else 'Số điện thoại') if k.endswith('sdt') else _chu(b[k], 300 if k == 'dia_chi' else 100)
    if kq.get('email') and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', kq['email']):
        raise Loi('Email chưa đúng, ví dụ ten@gmail.com')
    return kq


def _ngay_sinh(v):
    v = N.ngay(v, 'Ngày sinh', rong=True)
    if v and int(N.nay()[:4]) - int(v[:4]) < 15:
        raise Loi('Ngày sinh chưa đúng, nhân viên phải từ 15 tuổi')
    return v


# Email, ngày sinh nằm ở hồ sơ nhân viên; tài khoản chưa có hồ sơ (như Chủ hệ thống) thì nằm tạm ở bảng tài khoản, có hồ sơ là chuyển sang
CA_NHAN = {'email': 'email', 'ngay_sinh': 'ngày sinh'}


def ca_nhan(uid=None):
    """{tài khoản: {email, ngay_sinh, co_ho_so}} của mọi người, hoặc chỉ của uid."""
    dk, a = (' WHERE id=?', (uid,)) if uid else ('', ())
    kq = {r['id']: {'email': r['email'], 'ngay_sinh': r['ngay_sinh'], 'co_ho_so': False} for r in nen.db().execute('SELECT id,email,ngay_sinh FROM tai_khoan' + dk, a)}
    for r in N.db().execute('SELECT tai_khoan_id,email,ngay_sinh FROM nhan_vien WHERE tai_khoan_id' + ('=?' if uid else ' IS NOT NULL'), a):
        if r['tai_khoan_id'] in kq:
            kq[r['tai_khoan_id']] = {'email': r['email'], 'ngay_sinh': r['ngay_sinh'], 'co_ho_so': True}
    return kq


def doc_ca_nhan(b):
    """Phần email, ngày sinh có gửi lên, đã kiểm."""
    o = _lien_he({'email': b['email']}) if 'email' in b else {}
    return o | ({'ngay_sinh': _ngay_sinh(b['ngay_sinh'])} if 'ngay_sinh' in b else {})


def luu_ca_nhan(uid, o):
    """o từ doc_ca_nhan. Trả tên các mục thật sự đổi."""
    cu = ca_nhan(uid)[uid]
    o = {k: v for k, v in o.items() if v != cu[k]}
    if o and cu['co_ho_so']:
        with N.ghi() as d:
            d.execute(f"UPDATE nhan_vien SET {','.join(k + '=?' for k in o)},sua=? WHERE tai_khoan_id=?", (*o.values(), N.gio().isoformat(), uid))
    elif o:
        with nen.ghi() as d:
            nen.sua(d, 'tai_khoan', uid, o)
    return [CA_NHAN[k] for k in o]


def _tu_tk(o, cu=None):
    """Vừa nối tài khoản: ô email, ngày sinh, SĐT còn trống thì lấy từ tài khoản, khỏi nhập lại."""
    t = one(nen.db().execute('SELECT ten_dang_nhap,email,ngay_sinh FROM tai_khoan WHERE id=?', (o['tai_khoan_id'],))) if o.get('tai_khoan_id') else None
    if t:
        dn = t['ten_dang_nhap']
        for k, v in (('email', t['email'] or (dn if '@' in dn else '')), ('ngay_sinh', t['ngay_sinh']), ('sdt', dn if re.fullmatch(r'0\d{9,10}', dn) else '')):
            if v and not (o.get(k) or cu and cu[k]):
                o[k] = v


def _khong_dau(s):
    return ''.join(c for c in unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd')) if not unicodedata.combining(c))


def _vn(d):
    return '/'.join(reversed(d[:10].split('-')))


def _cong(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(n)).isoformat()


def _cach(d, nay):
    return (dt.date.fromisoformat(d) - dt.date.fromisoformat(nay)).days


def _ai(n):
    return f"{n['ten']} ({n['ma']})"


def _dong_ma(bang, id_, ten):
    r = one(N.db().execute(f'SELECT * FROM {bang} WHERE id=?', (nen.so_nguyen(id_, ten),)))
    if not r:
        raise Loi(f'Không tìm thấy {ten.lower()} này', 404)
    return r


def _da_nghi(n, nay):
    """Đã qua ngày làm cuối. Người báo nghỉ trước mà chưa tới ngày thì vẫn đang làm."""
    return bool(n['nghi_viec'] and n['ngay_nghi'] < nay)


def _con_lam(id_, ten):
    n = N.nhan_vien(id_)
    if n['nghi_viec']:
        raise Loi(f"{n['ten']} đã nghỉ việc, chọn {ten} khác")
    return n


def _chan_tu(x, n, viec):
    """Những thứ đổi được công của chính mình (không phải chấm công, ca làm, ngày vào...) thì phải người khác làm, trừ Chủ hệ thống."""
    if n['tai_khoan_id'] == x.user['id'] and not x.la('chu'):
        raise Loi(f'Bạn không tự {viec} cho mình được. Nhờ Chủ hệ thống làm', 403)


def _ma_moi():
    ds = [m for r in N.db().execute('SELECT ma FROM nhan_vien ORDER BY id DESC') if (m := re.fullmatch(r'(\D*)(\d{1,9})', r['ma']))]
    if not ds:
        return 'HP01'
    dau = ds[0][1]
    so = max((m[2] for m in ds if m[1] == dau), key=int)
    return f'{dau}{int(so) + 1:0{len(so)}d}'


# ---------- Việc cần nhắc ----------
def _hd_cuoi():
    """{nv_id: hợp đồng còn hiệu lực dài nhất}. Gia hạn là thêm bản mới, nên bản cũ hết hạn không còn bị nhắc."""
    return {r['nv_id']: r for r in rows(N.db().execute("SELECT * FROM hop_dong WHERE bo=0 ORDER BY CASE den WHEN '' THEN '9999' ELSE den END, id"))}


def _nhac_hd(ds, nay, hd):
    """Hai nhóm: hợp đồng tới hạn, thử việc tới hạn. Người đã báo nghỉ thì không nhắc."""
    toi, a, b = _cong(nay, int(N.cai_dat()['nhac_hd'])), [], []
    for n in ds:
        if n['nghi_viec']:
            continue
        h = hd.get(n['id'])
        if n['loai'] == 'thu_viec':
            het = n['ngay_chinh'] or (h['den'] if h else '') or _cong(n['ngay_vao'], THU_VIEC)
            nhom = b
        else:
            het, nhom = h['den'] if h else '', a
        if het and het <= toi:
            nhom.append({'nv': n['id'], 'het': het, 'con': _cach(het, nay), 'loai': h['loai'] if h else ''})
    return sorted(a, key=lambda i: i['het']), sorted(b, key=lambda i: i['het'])


def _viec_mo():
    """{(nv_id, nhóm): số việc chưa xong}. Việc nhận người của người đã nghỉ thì thôi không nhắc."""
    return {(r[0], r[1]): r[2] for r in N.db().execute("SELECT v.nv_id,v.nhom,COUNT(*) FROM viec_nv v JOIN nhan_vien n ON n.id=v.nv_id WHERE v.xong_luc='' AND (v.nhom='nghi' OR n.nghi_viec=0) GROUP BY 1,2")}


def _sinh_nhat(ds, nay):
    a, kq = dt.date.fromisoformat(nay), []
    for i in range(8):
        d = a + dt.timedelta(i)
        md = {d.strftime('%m-%d')} | ({'02-29'} if d.month == 2 and d.day == 28 and (d + dt.timedelta(1)).month == 3 else set())
        kq += [{'nv': n['id'], 'ngay': d.strftime('%d/%m'), 'con': i} for n in ds if n['ngay_sinh'][5:] in md and not _da_nghi(n, nay)]
    return kq


def _tk_trong():
    """Tài khoản đang hoạt động mà chưa có hồ sơ nhân viên."""
    co = {r[0] for r in N.db().execute('SELECT tai_khoan_id FROM nhan_vien WHERE tai_khoan_id IS NOT NULL')}
    return [r for r in rows(nen.db().execute('SELECT id,ten,ten_dang_nhap,anh,gioi,vai_he_thong,substr(tao,1,10) tao FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten')) if r['id'] not in co]


def _dem(x):
    if not N.la_hr(x.user):
        return 0
    return sum(map(len, _nhac_hd(rows(N.db().execute('SELECT * FROM nhan_vien WHERE nghi_viec=0')), N.nay(), _hd_cuoi()))) + sum(_viec_mo().values())


N.DEM['ho_so'] = _dem


def _hinh(het, lam, gon, nay):
    """Số để vẽ đầu màn Nhân viên. Người kiêm nhiệm chỉ đếm ở phòng chính nên cộng các phòng bằng số đang làm.
    Quân số cuối tháng của 12 tháng gần nhất, cột cuối là hôm nay; tăng giảm = vào - nghỉ trong đúng khoảng đó."""
    phong = {}
    for n in lam:
        g = gon[n['id']]
        phong.setdefault(g['phong_id'], {'id': g['phong_id'], 'ten': g['phong'], 'so': 0})['so'] += 1
    nam, thang = int(nay[:4]), int(nay[5:7])
    moc = [f'{(k := nam * 12 + thang - 1 - i) // 12}-{k % 12 + 1:02d}' for i in range(11, 0, -1)]
    cuoi = [N.dau_cuoi(t)[1] for t in moc] + [nay]
    return {'phong': sorted(phong.values(), key=lambda p: (not p['id'], -p['so'], p['ten'])), 'quan_so': [{'thang': t, 'so': sum(N.dang_lam(n, d) for n in het)} for t, d in zip([*moc, nay[:7]], cuoi)],
            'vao': sum(cuoi[0] < n['ngay_vao'] <= nay for n in het), 'nghi': sum(n['ngay_vao'] <= nay and _da_nghi(n, nay) and n['ngay_nghi'] >= cuoi[0] for n in het),
            'tham_nien': round(sum(_cach(nay, n['ngay_vao']) for n in lam) / len(lam) / 30.4375) if lam else 0}


# ---------- Xem ----------
@route('GET', '/tt/api/ns/ho-so', vai=HR)
def ds_ho_so(x):
    nay, tt = N.nay(), x.q.get('tt') or 'lam'
    from . import nv_ai
    if tt not in ('lam', 'sap_vao', 'nghi', 'thu_viec', 'sap_het', 'ai'):
        raise Loi('Trạng thái chưa đúng')
    phong, trang, moi = _ma(x.q.get('phong'), 'Phòng'), nen.so_nguyen(x.q.get('trang') or 1, 'Trang'), nen.so_nguyen(x.q.get('moi') or 10, 'Số dòng')
    if moi not in (10, 20, 50, 100):
        raise Loi('Số dòng chưa đúng')
    het = rows(N.db().execute('SELECT * FROM nhan_vien'))
    gon = {g['id']: g for g in N.gon(het)}
    chua_nghi = [n for n in het if not _da_nghi(n, nay)]
    nhom = {'lam': [n for n in chua_nghi if n['ngay_vao'] <= nay], 'nghi': [n for n in het if _da_nghi(n, nay)]}
    sap_vao = [n for n in chua_nghi if n['ngay_vao'] > nay]  # có hồ sơ mà chưa tới ngày vào: chưa tính là đang làm
    nhom['thu_viec'] = [n for n in nhom['lam'] if n['loai'] == 'thu_viec']
    hd = _hd_cuoi()
    a, b = _nhac_hd(het, nay, hd)
    han = {i['nv']: i['het'] for i in a + b}
    nhom['sap_het'] = [n for n in chua_nghi if n['id'] in han]
    tim = _khong_dau(_chu(x.q.get('tim'), 80))
    loc = [n for n in (sap_vao if tt == 'sap_vao' else nhom.get(tt, ())) if N.o_phong(gon[n['id']], phong)
           and (not tim or tim in _khong_dau(' '.join((n['ten'], n['ma'], n['chuc_danh'], n['email'], gon[n['id']]['dang_nhap'], *(k['chuc_danh'] for k in gon[n['id']]['kiem'])))) or len(tim) > 3 and tim.replace(' ', '') in n['sdt'])]
    loc.sort(key=(lambda n: n['ngay_nghi']) if tt == 'nghi' else (lambda n: _khong_dau(n['ten'])), reverse=tt == 'nghi')
    if tt == 'sap_het':
        loc.sort(key=lambda n: han[n['id']])
    if phong:  # người của phòng lên trước, người kiêm nhiệm ở sau
        loc.sort(key=lambda n: n['phong_id'] != phong)
    trang = min(trang, max(1, -(-len(loc) // moi)))
    viec = _viec_mo()
    ten = {n['id']: n['ten'] for n in het}
    from . import tai_khoan  # để trong hàm: tai_khoan có dùng lại phần nhân sự
    phu_trach = tai_khoan.ten_du_an()
    ds = [gon[n['id']] | {k: n[k] for k in ('sdt', 'ngay_vao', 'ngay_nghi')} | {'quan_ly': ten.get(n['quan_ly_id'], ''), 'du_an': phu_trach.get(n['tai_khoan_id'], []), 'viec': viec.get((n['id'], 'vao'), 0) + viec.get((n['id'], 'nghi'), 0),
          'hd': {'loai': h['loai'], 'den': h['den'], 'con': _cach(h['den'], nay) if h['den'] else None} if (h := hd.get(n['id'])) else None} for n in loc[(trang - 1) * moi:trang * moi]]

    def kem(i):
        return i | {'nguoi': gon[i['nv']]}
    return {'ds': ds, 'tong': len(loc), 'kiem': sum(n['phong_id'] != phong for n in loc) if phong else 0, 'trang': trang, 'nay': nay, 'dem': {k: len(v) for k, v in nhom.items()}, 'sap_vao': len(sap_vao), 'so_ai': nv_ai.so(), 'ai': nv_ai.ho_so() if tt == 'ai' else [], 'ma_moi': _ma_moi(), 'loai_hd': LOAI_HD, 'hinh': _hinh(het, nhom['lam'], gon, nay),
            'nhac': {'hop_dong': [kem(i) for i in a], 'thu_viec': [kem(i) for i in b], 'sinh_nhat': [kem(i) for i in _sinh_nhat(het, nay)],
                     'viec': [kem({'nv': k[0], 'nhom': k[1], 'so': v}) for k, v in sorted(viec.items(), key=lambda i: (i[0][1] != 'nghi', i[0][0]))], 'tai_khoan': _tk_trong()}}


@route('GET', '/tt/api/ns/ho-so/mot')
def mot(x):
    minh = N.cua(x.user)
    if x.q.get('id'):
        n = N.nhan_vien(x.q['id'], None if N.la_hr(x.user) else {minh['id']} if minh else set())
    elif minh:
        n = minh
    else:
        raise Loi('Tài khoản của bạn chưa có hồ sơ nhân viên. Nhờ Quản trị nhân sự tạo hồ sơ', 404)
    d, nay, cua_minh = N.db(), N.nay(), bool(minh) and minh['id'] == n['id']
    kin = cua_minh and not x.la('chu')  # ghi chú của người quản lý nhân sự viết về mình thì không hiện
    hr = N.la_hr(x.user) and not (cua_minh and not x.q.get('id'))
    nv = {k: v for k, v in n.items() if not (kin and k in ('ghi_chu', 'ly_do_nghi'))}
    tk = one(nen.db().execute('SELECT id,ten,ten_dang_nhap,hoat_dong FROM tai_khoan WHERE id=?', (n['tai_khoan_id'],))) if n['tai_khoan_id'] else None
    hd = rows(d.execute("SELECT * FROM hop_dong WHERE nv_id=? AND (bo=0 OR ?) ORDER BY bo,tu DESC,id DESC", (n['id'], hr)))
    for h in hd:
        h['con'] = _cach(h['den'], nay) if h['den'] else None
        if kin:
            h.pop('ghi_chu')
    viec = rows(d.execute("SELECT * FROM viec_nv WHERE nv_id=? AND (nhom='vao' OR ?) ORDER BY nhom='vao',id", (n['id'], hr)))
    ten = {r['id']: r['ten'] for r in nen.db().execute('SELECT id,ten FROM tai_khoan')} if viec else {}
    for v in viec:
        v['ai'] = ten.get(v.pop('xong_boi'), '')
    ql = one(d.execute('SELECT ten FROM nhan_vien WHERE id=?', (n['quan_ly_id'],))) if n['quan_ly_id'] else None
    kq = {'nv': nv, 'nguoi': N.gon([n])[0], 'nay': nay, 'da_nghi': _da_nghi(n, nay), 'minh': cua_minh, 'quan_ly': ql['ten'] if ql else '', 'ca': N.ca_cua(n)['ten'], 'tai_khoan': tk,
          'hop_dong': hd, 'tai_san': rows(d.execute("SELECT * FROM tai_san WHERE nv_id=? ORDER BY tra<>'',giao DESC,id DESC", (n['id'],))), 'viec': viec, 'nam': int(nay[:4]), 'phep': N.phep(n, int(nay[:4])), 'kiem_nhiem': KN.vi_tri(d, n['id'], hr), 'tep': TEP.gan(d, x, n, hd, hr)}
    if hr:
        a, b = _nhac_hd([n], nay, _hd_cuoi())
        kq |= {'nhac_hd': a[0] if a else None, 'nhac_tv': b[0] if b else None, 'loai_hd': LOAI_HD,
               'cap_duoi': [r['ten'] for r in d.execute('SELECT ten FROM nhan_vien WHERE quan_ly_id=? AND nghi_viec=0 ORDER BY ten', (n['id'],))],
               'truong': [r['ten'] for r in d.execute('SELECT ten FROM phong WHERE truong_id=?', (n['id'],))]}
    return kq


# ---------- Tạo, sửa hồ sơ ----------
def _doc_ho_so(b, cu):
    """Đọc các ô có gửi lên, kiểm từng ô. Ô không gửi thì giữ nguyên."""
    o = _lien_he(b)
    if 'ten' in b or not cu:
        o['ten'] = _chu(b.get('ten'), 80)
        if len(o['ten']) < 2:
            raise Loi('Nhập họ tên nhân viên')
    if b.get('ma'):
        o['ma'] = _chu(b['ma'], 30).upper()
        if not re.fullmatch(r'[A-Z0-9][A-Z0-9._-]{0,19}', o['ma']):
            raise Loi('Mã nhân viên chỉ gồm chữ không dấu, số và dấu chấm, gạch, ví dụ HP12')
    if 'chuc_danh' in b:
        o['chuc_danh'] = _chu(b['chuc_danh'], 80)
    if 'ghi_chu' in b:
        o['ghi_chu'] = _chu(b['ghi_chu'], 1000, dong=True)
    if 'loai' in b or not cu:
        o['loai'] = b.get('loai', 'chinh_thuc')
        if not isinstance(o['loai'], str) or o['loai'] not in N.LOAI_NV:
            raise Loi('Chọn loại nhân viên')
    if 'gioi' in b:
        o['gioi'] = b['gioi'] or ''
        if o['gioi'] not in ('', 'nam', 'nu'):
            raise Loi('Giới tính chưa đúng')
    if 'cham' in b:
        o['cham'] = int(bool(b['cham']))
    nay = N.nay()
    if 'ngay_vao' in b or not cu:
        o['ngay_vao'] = N.ngay(b.get('ngay_vao'), 'Ngày vào làm')
        if o['ngay_vao'] > _cong(nay, 366):
            raise Loi('Ngày vào làm xa quá một năm, kiểm tra lại năm')
    if 'ngay_chinh' in b:
        o['ngay_chinh'] = N.ngay(b['ngay_chinh'], 'Ngày chính thức', rong=True)
    if 'ngay_sinh' in b:
        o['ngay_sinh'] = _ngay_sinh(b['ngay_sinh'])
    for k, ten in (('phong_id', 'Phòng'), ('quan_ly_id', 'Quản lý'), ('ca_id', 'Ca làm'), ('tai_khoan_id', 'Tài khoản')):
        if k in b:
            o[k] = _ma(b[k], ten)
    vao, chinh = o.get('ngay_vao') or cu['ngay_vao'], o.get('ngay_chinh', cu['ngay_chinh'] if cu else '')
    if chinh and chinh < vao:
        raise Loi('Ngày chính thức phải từ ngày vào làm trở đi')
    return o


def _kiem_noi(d, o, id_):
    """Kiểm những ô trỏ sang chỗ khác. Gọi trong ghi() để hai người bấm cùng lúc không lọt."""
    if 'ma' in o and d.execute('SELECT 1 FROM nhan_vien WHERE ma=? AND id<>?', (o['ma'], id_ or 0)).fetchone():
        raise Loi(f"Mã {o['ma']} đã có người dùng. Để trống ô này để phần mềm tự đặt" if not id_ else f"Mã {o['ma']} đã có người dùng")
    if o.get('phong_id') and _dong_ma('phong', o['phong_id'], 'Phòng')['an']:
        raise Loi('Phòng này đã ẩn, chọn phòng khác')
    if o.get('ca_id') and _dong_ma('ca', o['ca_id'], 'Ca làm')['an']:
        raise Loi('Ca này đã ẩn, chọn ca khác')
    if o.get('tai_khoan_id'):
        t = one(nen.db().execute("SELECT ten FROM tai_khoan WHERE id=? AND ai=''", (o['tai_khoan_id'],)))
        if not t:
            raise Loi('Không tìm thấy tài khoản này', 404)
        r = one(d.execute('SELECT ten,ma FROM nhan_vien WHERE tai_khoan_id=? AND id<>?', (o['tai_khoan_id'], id_ or 0)))
        if r:
            raise Loi(f"Tài khoản {t['ten']} đã nối với hồ sơ {_ai(r)}")
    if o.get('quan_ly_id'):
        i, qua = _con_lam(o['quan_ly_id'], 'người quản lý')['id'], set()
        while i and i not in qua:
            if i == id_:
                raise Loi('Không tự làm quản lý của mình được' if not qua else 'Người này đang ở dưới quyền nhân viên này nên không làm quản lý được. Đổi quản lý của người đó trước')
            qua.add(i)
            i = d.execute('SELECT quan_ly_id FROM nhan_vien WHERE id=?', (i,)).fetchone()[0]


def _them_viec(d, nv_id, nhom, xong=(), boi=None):
    luc = N.gio().isoformat()
    for t in VIEC[nhom]:
        nen.chen(d, 'viec_nv', {'nv_id': nv_id, 'nhom': nhom, 'ten': t, **({'xong_luc': luc, 'xong_boi': boi} if t in xong else {})})


@route('POST', '/tt/api/ns/ho-so/luu', vai=HR)
def luu(x):
    """Có id: sửa những ô gửi lên. Không id: tạo mới, viec=false thì không sinh việc nhận người (người đã làm lâu); kiem = [{phong_id, chuc_danh, tu}] là các vị trí kiêm nhiệm."""
    b, id_, bao, luc, kiem, lai = x.body, _ma(x.body.get('id'), 'Nhân viên'), [], N.gio().isoformat(), [], []
    with N.ghi() as d:
        cu = N.nhan_vien(id_) if id_ else None
        o = _doc_ho_so(b, cu)
        if cu:
            if 'sua' in b and (b['sua'] or '') != (cu['sua'] or ''):
                raise Loi('Hồ sơ vừa có người khác sửa. Đóng lại, mở lên rồi sửa tiếp', 409)
            if 'chuc_danh' in o:
                o['chuc_danh'] = CD.chuan(d, o['chuc_danh'], cu['chuc_danh'])
            o = {k: v for k, v in o.items() if v != cu[k]}
            if 'tai_khoan_id' in o and cu['nghi_viec']:
                raise Loi('Người này đã ghi nghỉ việc nên không đổi tài khoản CRM được. Ghi đi làm lại trước')
            if o.keys() & {'cham', 'ca_id', 'ngay_vao', 'tai_khoan_id', 'ghi_chu', 'loai', 'ngay_chinh'}:
                _chan_tu(x, cu, 'đổi ' + ', '.join(TEN_COT[k] for k in ('cham', 'ca_id', 'ngay_vao', 'tai_khoan_id', 'loai', 'ngay_chinh', 'ghi_chu') if k in o))
            if not o:
                return {'id': id_, 'bao': []}
        else:
            o['chuc_danh'] = CD.chuan(d, o.get('chuc_danh', ''))
            if o.get('tai_khoan_id') == x.user['id'] and not o.get('cham', 1):
                _chan_tu(x, o, 'bỏ chấm công')
        _kiem_noi(d, o, id_)
        _tu_tk(o, cu)
        if cu:
            if o.keys() & {'phong_id', 'chuc_danh'}:
                KN.chan_doi_chinh(d, cu, o.get('phong_id', cu['phong_id']), o.get('chuc_danh', cu['chuc_danh']))
            if 'ngay_vao' in o:
                r = d.execute('SELECT MIN(ngay) FROM cham WHERE nv_id=? AND bo=0', (id_,)).fetchone()[0]
                if r and r < o['ngay_vao']:
                    raise Loi(f'Người này đã có công từ {_vn(r)}. Ngày vào làm phải từ ngày đó trở về trước')
                if cu['nghi_viec'] and o['ngay_vao'] > cu['ngay_nghi']:
                    raise Loi('Ngày vào làm phải trước ngày nghỉ việc')
            nen.sua(d, 'nhan_vien', id_, o | {'sua': luc})
            if 'ca_id' in o:
                lai = DT.tinh_lai_ca(d, {id_})
            if 'phong_id' in o:
                bao = [f"{cu['ten']} vẫn là trưởng phòng {r['ten']}. Vào Phòng ban nếu cần đổi" for r in d.execute('SELECT ten FROM phong WHERE truong_id=? AND id<>?', (id_, o['phong_id'] or 0))]
        else:
            o.setdefault('ma', _ma_moi())
            id_ = nen.chen(d, 'nhan_vien', o | {'tao': luc, 'sua': luc})
            if b.get('viec', True):
                _them_viec(d, id_, 'vao', (V_TAI_KHOAN,) if o.get('tai_khoan_id') else (), x.user['id'])
            if b.get('kiem'):
                kiem = KN.them_nhieu(d, N.nhan_vien(id_), b['kiem'])
        n = N.nhan_vien(id_)
    DT.bao_tinh_lai(x, lai)
    if not cu or 'ngay_vao' in o:
        bao += SO.nhac_chot(n)
    nen.nhat_ky(x.user['id'], 'Sửa hồ sơ nhân viên' if cu else 'Thêm nhân viên', _ai(n) + (': ' + ', '.join(TEN_COT[k] for k in o) if cu else f". Kiêm nhiệm {'; '.join(kiem)}" if kiem else ''))
    return {'id': id_, 'ma': n['ma'], 'bao': bao}


@route('POST', '/tt/api/ns/ho-so/toi')
def sua_toi(x):
    n = N.cua(x.user)
    if not n:
        raise Loi('Tài khoản của bạn chưa có hồ sơ nhân viên. Nhờ Quản trị nhân sự tạo hồ sơ', 404)
    o = {k: v for k, v in (_lien_he(x.body) | doc_ca_nhan(x.body)).items() if v != n[k]}
    if o:
        with N.ghi() as d:
            nen.sua(d, 'nhan_vien', n['id'], o | {'sua': N.gio().isoformat()})
        nen.nhat_ky(x.user['id'], 'Tự sửa hồ sơ', ', '.join(TEN_COT[k] for k in o))


@route('POST', '/tt/api/ns/ho-so/tu-tai-khoan', vai=HR)
def tu_tai_khoan(x):
    """{ds: [{tai_khoan_id, phong_id, ngay_vao}]}. Không sinh việc nhận người vì những người này đang làm sẵn rồi."""
    ds, luc, ten, moi = x.body.get('ds'), N.gio().isoformat(), [], []  # moi: [(tên, ngày vào)]
    if not isinstance(ds, list) or not ds or len(ds) > 200 or not all(isinstance(i, dict) for i in ds):
        raise Loi('Chọn ít nhất một tài khoản')
    with N.ghi() as d:
        for i in ds:
            t = one(nen.db().execute('SELECT * FROM tai_khoan WHERE id=? AND hoat_dong=1', (nen.so_nguyen(i.get('tai_khoan_id'), 'Tài khoản'),)))
            if not t:
                raise Loi('Có tài khoản không còn hoạt động. Tải lại trang rồi chọn lại')
            try:
                o = _doc_ho_so({'ten': t['ten'], 'phong_id': i.get('phong_id'), 'ngay_vao': i.get('ngay_vao'), 'tai_khoan_id': t['id'], 'gioi': t['gioi'], 'cham': t['vai_he_thong'] != 'chu'}, None)
                if not o['phong_id']:
                    raise Loi('chưa chọn phòng')
                _kiem_noi(d, o, None)
                _tu_tk(o)
            except Loi as e:
                raise Loi(f"{t['ten']}: {e.msg[0].lower()}{e.msg[1:]}", e.code) from None
            nen.chen(d, 'nhan_vien', o | {'ma': _ma_moi(), 'tao': luc, 'sua': luc})
            moi.append((t['ten'], o['ngay_vao']))
            ten.append(t['ten'])
    nen.nhat_ky(x.user['id'], 'Tạo hồ sơ từ tài khoản', f"{len(ten)} người: {', '.join(ten)}")
    chot = N.db().execute('SELECT MAX(thang) FROM chot').fetchone()[0] or ''
    vuong = [t for t, vao in moi if vao[:7] <= chot]
    return {'so': len(ten), 'bao': [f"{len(vuong)} người có ngày vào làm thuộc tháng đã chốt công: {', '.join(vuong[:5])}. Xem dòng báo thiếu công ở Bảng lương"] if vuong else []}


# ---------- Nghỉ việc, đi làm lại ----------
def _bao_khoa(tk, giu, ngay, nay):
    """Câu nói rõ tài khoản CRM của người vừa ghi nghỉ sẽ ra sao."""
    if not tk:
        return []
    if giu or tk['vai_he_thong'] == 'chu' and not NK.chu_khac(tk['id']):
        return ['Đây là tài khoản Chủ hệ thống nên không tự khóa' + (', chỉ Chủ hệ thống khóa được' if giu else ' vì không còn Chủ hệ thống nào khác')]
    return [f'Tài khoản CRM tự khóa từ 0 giờ ngày {_vn(_cong(ngay, 1))}' if ngay >= nay else 'Đã qua ngày làm cuối nên tài khoản CRM bị khóa ngay']


@route('POST', '/tt/api/ns/ho-so/nghi-viec', vai=HR)
def nghi_viec(x):
    """ngay = ngày làm việc cuối cùng. giao_cho: người nhận cấp dưới, 0 = để trống. Qua ngày đó thì tài khoản CRM tự khóa, xem ns_nghi_khoa.py."""
    b, nay = x.body, N.nay()
    ngay, ly_do = N.ngay(b.get('ngay'), 'Ngày làm việc cuối'), _chu(b.get('ly_do'), 300)
    if not ly_do:
        raise Loi('Nhập lý do nghỉ việc')
    if ngay > _cong(nay, 366):
        raise Loi('Ngày làm việc cuối xa quá một năm, kiểm tra lại năm')
    with N.ghi() as d:
        n = N.nhan_vien(b.get('id'))
        _chan_tu(x, n, 'ghi nghỉ việc')
        if n['nghi_viec']:
            raise Loi(f"{n['ten']} đã được ghi nghỉ việc, ngày cuối {_vn(n['ngay_nghi'])}")
        if ngay < n['ngay_vao']:
            raise Loi(f"Ngày làm việc cuối phải từ ngày vào làm {_vn(n['ngay_vao'])} trở đi")
        N.chan_chot(_cong(ngay, 1), '9999-12-31')
        r = d.execute('SELECT MAX(ngay) FROM cham WHERE nv_id=? AND bo=0', (n['id'],)).fetchone()[0]
        if r and r > ngay:
            raise Loi(f'Người này còn chấm công ngày {_vn(r)}. Chọn ngày làm việc cuối từ ngày đó trở đi')
        duoi, nhan = [r['id'] for r in d.execute('SELECT id FROM nhan_vien WHERE quan_ly_id=? AND nghi_viec=0', (n['id'],))], None
        if duoi:
            if b.get('giao_cho') in (None, ''):
                raise Loi(f'Chọn người quản lý thay cho {len(duoi)} người dưới quyền')
            if _ma(b['giao_cho'], 'Người quản lý thay'):
                nhan = _con_lam(b['giao_cho'], 'người quản lý thay')
                if nhan['id'] == n['id']:
                    raise Loi('Chọn người quản lý thay khác với người nghỉ')
                # người nhận đang ở dưới quyền người nghỉ (kể cả nhiều cấp) thì lên thay, báo cáo cho cấp trên của người nghỉ
                i, qua = nhan['quan_ly_id'], set()
                while i and i not in qua:
                    if i == n['id']:
                        nen.sua(d, 'nhan_vien', nhan['id'], {'quan_ly_id': n['quan_ly_id']})
                        break
                    qua.add(i)
                    i = d.execute('SELECT quan_ly_id FROM nhan_vien WHERE id=?', (i,)).fetchone()[0]
            d.execute('UPDATE nhan_vien SET quan_ly_id=? WHERE quan_ly_id=? AND nghi_viec=0 AND id<>?', (nhan and nhan['id'], n['id'], nhan['id'] if nhan else 0))
        phong = [r['ten'] for r in d.execute('SELECT ten FROM phong WHERE truong_id=?', (n['id'],))]
        d.execute('UPDATE phong SET truong_id=NULL WHERE truong_id=?', (n['id'],))
        don = d.execute("UPDATE don SET trang_thai='huy',tra_loi='Đã nghỉ việc',duyet_boi=?,duyet_luc=? WHERE nv_id=? AND trang_thai='cho' AND tu>?", (x.user['id'], N.gio().isoformat(), n['id'], ngay)).rowcount
        nen.sua(d, 'nhan_vien', n['id'], {'nghi_viec': 1, 'ngay_nghi': ngay, 'ly_do_nghi': ly_do, 'sua': N.gio().isoformat()})
        thoi = KN.ket_thuc(d, n['id'], ngay)
        tk = one(nen.db().execute('SELECT id,vai_he_thong FROM tai_khoan WHERE id=? AND hoat_dong=1', (n['tai_khoan_id'],))) if n['tai_khoan_id'] else None
        giu = bool(tk) and tk['vai_he_thong'] == 'chu' and not x.la('chu')  # Quản trị nhân sự không khóa được Chủ hệ thống, kể cả qua đường ghi nghỉ việc
        NK.dat(d, n['id'], ngay, x.user['id'], giu)
        moi_xong = {r['ten'] for r in d.execute("SELECT ten FROM viec_nv WHERE nv_id=? AND nhom='nghi' AND xong_luc>=?", (n['id'], _cong(nay, -30)))}  # ghi nhầm rồi ghi lại: việc vừa làm xong không phải làm lại
        for t in VIEC['nghi']:
            if t not in moi_xong:
                nen.chen(d, 'viec_nv', {'nv_id': n['id'], 'nhom': 'nghi', 'ten': t})
    nen.nhat_ky(x.user['id'], 'Ghi nghỉ việc', f"{_ai(n)}, ngày cuối {_vn(ngay)}" + (f". {len(duoi)} người dưới quyền chuyển cho {nhan['ten'] if nhan else 'chưa ai'}" if duoi else '') + (f'. Kết thúc {thoi} vị trí kiêm nhiệm' if thoi else ''))
    return {'bao': _bao_khoa(tk, giu, ngay, nay) + [f'Phòng {t} chưa có trưởng phòng mới' for t in phong] + ([f'Đã rút {don} đơn đang chờ sau ngày nghỉ'] if don else []) + ([f'{thoi} vị trí kiêm nhiệm kết thúc theo ngày nghỉ'] if thoi else [])}


@route('POST', '/tt/api/ns/ho-so/di-lam-lai', vai=HR)
def di_lam_lai(x):
    """ngay = ngày đi làm lại. Trống hoặc liền sau ngày cuối: bỏ ghi nghỉ việc. Nghỉ ngắn: khoảng trống thành đơn nghỉ không lương.
    Nghỉ lâu: tính là đợt làm mới, ngày vào làm đổi theo để phép và thâm niên đúng."""
    luc = N.gio().isoformat()
    with N.ghi() as d:
        n = N.nhan_vien(x.body.get('id'))
        _chan_tu(x, n, 'ghi đi làm lại')
        if not n['nghi_viec']:
            raise Loi(f"{n['ten']} đang làm việc, không cần ghi đi làm lại")
        ngay = N.ngay(x.body.get('ngay') or _cong(n['ngay_nghi'], 1), 'Ngày đi làm lại')
        if ngay > _cong(N.nay(), 366):
            raise Loi('Ngày đi làm lại xa quá một năm, kiểm tra lại năm')
        dau = _cong(n['ngay_nghi'], 1)
        trong = _cach(ngay, dau)
        N.chan_chot(ngay if trong > 0 else dau, '9999-12-31')
        thoi = d.execute('SELECT COUNT(*) FROM kiem_nhiem WHERE nv_id=? AND den=?', (n['id'], n['ngay_nghi'])).fetchone()[0]
        o, kieu = {'nghi_viec': 0, 'ngay_nghi': '', 'ly_do_nghi': '', 'sua': luc}, 'lien'
        if trong > NGHI_NGAN:
            r = d.execute('SELECT MAX(ngay) FROM cham WHERE nv_id=? AND bo=0 AND substr(ngay,1,7) NOT IN(SELECT thang FROM chot)', (n['id'],)).fetchone()[0]
            if r:
                raise Loi(f'Công tháng {r[5:7]}/{r[:4]} của người này chưa chốt. Vào Bảng công chốt tháng đó trước, rồi ghi đi làm lại')
            o |= {'ngay_vao': ngay, 'ngay_chinh': '', 'ghi_chu': (f"Đợt trước làm từ {_vn(n['ngay_vao'])} tới {_vn(n['ngay_nghi'])}.\n" + n['ghi_chu'])[:1000]}
            kieu = 'moi'
        nen.sua(d, 'nhan_vien', n['id'], o)
        NK.bo(d, n['id'])
        d.execute("DELETE FROM viec_nv WHERE nv_id=? AND nhom='nghi' AND xong_luc=''", (n['id'],))
        if kieu == 'lien' and trong > 0:
            ho = [i for i in N.cac_ngay(dau, _cong(ngay, -1)) if not N.da_chot(i)]  # tháng đã chốt giữ nguyên, chỉ ghi phần chưa chốt
            if ho:
                nen.chen(d, 'don', {'nv_id': n['id'], 'loai': 'khong_luong', 'tu': ho[0], 'den': ho[-1], 'so_ngay': N.so_cong_nghi(N.nhan_vien(n['id']), ho[0], ho[-1]), 'ly_do': 'Khoảng nghỉ việc trước khi đi làm lại',
                                    'trang_thai': 'duyet', 'duyet_boi': x.user['id'], 'duyet_luc': luc, 'tao': luc})
            kieu = 'ngan'
    nen.nhat_ky(x.user['id'], 'Ghi đi làm lại', f'{_ai(n)}, từ {_vn(ngay)}')
    khoa = n['tai_khoan_id'] and nen.db().execute("SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=0 AND ai=''", (n['tai_khoan_id'],)).fetchone()
    return {'kieu': kieu, 'bao': ([f'{thoi} vị trí kiêm nhiệm đã kết thúc lúc nghỉ, còn làm thì thêm lại'] if thoi else []) + (['Tài khoản CRM đang khóa. Vào Tài khoản bấm Mở khóa để người này đăng nhập được'] if khoa else [])}


# ---------- Hợp đồng ----------
def _link(v):
    v = _chu(v, 500)
    if v and not re.fullmatch(r'https?://[^\s"<>]+', v):
        raise Loi('Đường dẫn bản ký phải bắt đầu bằng https://')
    return v


@route('POST', '/tt/api/ns/ho-so/hop-dong', vai=HR)
def hop_dong(x):
    """Không id: thêm mới hoặc gia hạn (bản mới). Có id: chỉ sửa số, đường dẫn bản ký, ghi chú; sai loại hay ngày thì bỏ bản đó rồi thêm lại."""
    b = x.body
    o = {'so': _chu(b.get('so'), 60), 'link': _link(b.get('link')), 'ghi_chu': _chu(b.get('ghi_chu'), 500, dong=True)}
    with N.ghi() as d:
        if b.get('id'):
            h = _dong_ma('hop_dong', b['id'], 'Hợp đồng')
            if h['bo']:
                raise Loi('Hợp đồng này đã bỏ')
            n = N.nhan_vien(h['nv_id'])
            nen.sua(d, 'hop_dong', h['id'], o)
        else:
            n = _con_lam(b.get('nv_id'), 'người')
            o |= {'loai': b.get('loai'), 'tu': N.ngay(b.get('tu'), 'Ngày bắt đầu')}
            if o['loai'] not in LOAI_HD:
                raise Loi('Chọn loại hợp đồng')
            o['den'] = '' if o['loai'] == VO_HAN else N.ngay(b.get('den'), 'Ngày hết hạn')
            if o['den'] and o['den'] <= o['tu']:
                raise Loi('Ngày hết hạn phải sau ngày bắt đầu')
            if d.execute('SELECT 1 FROM hop_dong WHERE nv_id=? AND bo=0 AND loai=? AND tu=?', (n['id'], o['loai'], o['tu'])).fetchone():
                raise Loi(f"Đã có hợp đồng {o['loai'].lower()} bắt đầu từ {_vn(o['tu'])}")
            nen.chen(d, 'hop_dong', o | {'nv_id': n['id'], 'tao': N.gio().isoformat()})
            d.execute("UPDATE viec_nv SET xong_luc=?,xong_boi=? WHERE nv_id=? AND nhom='vao' AND ten='Ký hợp đồng' AND xong_luc=''", (N.gio().isoformat(), x.user['id'], n['id']))
    nen.nhat_ky(x.user['id'], 'Sửa hợp đồng' if b.get('id') else 'Thêm hợp đồng', _ai(n) + ('' if b.get('id') else f": {o['loai']}, từ {_vn(o['tu'])}" + (f" tới {_vn(o['den'])}" if o['den'] else '')))


@route('POST', '/tt/api/ns/ho-so/hop-dong/bo', vai=HR)
def bo_hop_dong(x):
    with N.ghi() as d:
        h = _dong_ma('hop_dong', x.body.get('id'), 'Hợp đồng')
        if h['bo']:
            raise Loi('Hợp đồng này đã bỏ rồi')
        nen.sua(d, 'hop_dong', h['id'], {'bo': 1})
        n = N.nhan_vien(h['nv_id'])
    nen.nhat_ky(x.user['id'], 'Bỏ hợp đồng', f"{_ai(n)}: {h['loai']}, từ {_vn(h['tu'])}")


# ---------- Tài sản ----------
@route('POST', '/tt/api/ns/ho-so/tai-san', vai=HR)
def giao_tai_san(x):
    b, nay = x.body, N.nay()
    o = {'ten': _chu(b.get('ten'), 100), 'ma': _chu(b.get('ma'), 40).upper(), 'giao': N.ngay(b.get('giao') or nay, 'Ngày giao'), 'ghi_chu': _chu(b.get('ghi_chu'), 300)}
    if not o['ten']:
        raise Loi('Nhập tên thiết bị, ví dụ Laptop Dell')
    if o['giao'] > nay:
        raise Loi('Ngày giao không được ở tương lai')
    with N.ghi() as d:
        n = _con_lam(b.get('nv_id'), 'người')
        r = o['ma'] and one(d.execute("SELECT n.ten FROM tai_san t JOIN nhan_vien n ON n.id=t.nv_id WHERE t.ma=? AND t.tra=''", (o['ma'],)))
        if r:
            raise Loi(f"Thiết bị {o['ma']} đang do {r['ten']} giữ. Ghi trả trước rồi giao lại")
        nen.chen(d, 'tai_san', o | {'nv_id': n['id']})
        d.execute("UPDATE viec_nv SET xong_luc=?,xong_boi=? WHERE nv_id=? AND nhom='vao' AND ten='Bàn giao thiết bị' AND xong_luc=''", (N.gio().isoformat(), x.user['id'], n['id']))
    nen.nhat_ky(x.user['id'], 'Giao thiết bị', f"{_ai(n)}: {o['ten']}" + (f" ({o['ma']})" if o['ma'] else ''))


@route('POST', '/tt/api/ns/ho-so/tai-san/tra', vai=HR)
def tra_tai_san(x):
    nay = N.nay()
    tra, ghi = N.ngay(x.body.get('tra') or nay, 'Ngày trả'), _chu(x.body.get('ghi_chu'), 300)
    with N.ghi() as d:
        t = _dong_ma('tai_san', x.body.get('id'), 'Thiết bị')
        if t['tra']:
            raise Loi(f"Thiết bị này đã trả ngày {_vn(t['tra'])}")
        if not t['giao'] <= tra <= nay:
            raise Loi(f"Ngày trả phải từ ngày giao {_vn(t['giao'])} tới hôm nay")
        nen.sua(d, 'tai_san', t['id'], {'tra': tra, **({'ghi_chu': '. '.join(i for i in (t['ghi_chu'], ghi) if i)[:600]} if ghi else {})})
        n = N.nhan_vien(t['nv_id'])
    nen.nhat_ky(x.user['id'], 'Nhận lại thiết bị', f"{_ai(n)}: {t['ten']}")


# ---------- Việc nhận người, nghỉ việc ----------
@route('POST', '/tt/api/ns/ho-so/viec', vai=HR)
def them_viec(x):
    ten, nhom = _chu(x.body.get('ten'), 150), x.body.get('nhom')
    if nhom not in ('vao', 'nghi'):
        raise Loi('Chọn việc nhận người hay việc nghỉ việc')
    if not ten:
        raise Loi('Nhập tên việc')
    with N.ghi() as d:
        n = N.nhan_vien(x.body.get('nv_id'))
        if (nhom == 'nghi') != bool(n['nghi_viec']):
            raise Loi('Người này đã nghỉ, chỉ thêm được việc nghỉ việc' if n['nghi_viec'] else 'Người này chưa nghỉ việc')
        if d.execute("SELECT 1 FROM viec_nv WHERE nv_id=? AND nhom=? AND ten=? AND xong_luc=''", (n['id'], nhom, ten)).fetchone():
            raise Loi('Việc này đã có trong danh sách')
        nen.chen(d, 'viec_nv', {'nv_id': n['id'], 'nhom': nhom, 'ten': ten})
    nen.nhat_ky(x.user['id'], 'Thêm việc hồ sơ', f'{_ai(n)}: {ten}')


@route('POST', '/tt/api/ns/ho-so/viec/xong', vai=HR)
def viec_xong(x):
    xong = x.body.get('xong', True) is not False
    with N.ghi() as d:
        v = _dong_ma('viec_nv', x.body.get('id'), 'Việc')
        n = N.nhan_vien(v['nv_id'])
        if xong == bool(v['xong_luc']):  # người khác vừa đánh dấu rồi: giữ tên người làm trước
            return
        if xong and v['ten'] == V_THIET_BI and (con := [r['ten'] for r in d.execute("SELECT ten FROM tai_san WHERE nv_id=? AND tra=''", (n['id'],))]):
            raise Loi(f"Còn thiết bị chưa trả: {', '.join(con)}. Vào tab Tài sản ghi trả trước")
        if xong and v['ten'] == V_KHOA and n['tai_khoan_id'] and nen.db().execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (n['tai_khoan_id'],)).fetchone():
            raise Loi('Tài khoản CRM của người này vẫn đang mở. Bấm Mở tài khoản để khóa và giao lại khách trước')
        nen.sua(d, 'viec_nv', v['id'], {'xong_luc': N.gio().isoformat() if xong else '', 'xong_boi': x.user['id'] if xong else None})
    nen.nhat_ky(x.user['id'], 'Xong việc hồ sơ' if xong else 'Mở lại việc hồ sơ', f"{_ai(n)}: {v['ten']}")


# ---------- Phòng ban ----------
@route('GET', '/tt/api/ns/ho-so/phong', vai=HR)
def ds_phong(x):
    return {'ds': rows(N.db().execute("SELECT p.id,p.ten,p.truong_id,p.an,(SELECT COUNT(*) FROM nhan_vien n WHERE n.phong_id=p.id AND NOT(n.nghi_viec=1 AND n.ngay_nghi<?1)) so,(SELECT COUNT(*) FROM nhan_vien n WHERE n.phong_id=p.id AND n.ngay_vao>?1 AND NOT(n.nghi_viec=1 AND n.ngay_nghi<?1)) sap,(SELECT COUNT(DISTINCT k.nv_id) FROM kiem_nhiem k JOIN nhan_vien n ON n.id=k.nv_id WHERE k.phong_id=p.id AND n.phong_id<>p.id AND k.tu<=?1 AND (k.den='' OR k.den>=?1) AND NOT(n.nghi_viec=1 AND n.ngay_nghi<?1)) kiem,(SELECT ten FROM nhan_vien WHERE id=p.truong_id) truong FROM phong p ORDER BY p.an,p.thu_tu,p.ten", (N.nay(),)))}


@route('POST', '/tt/api/ns/ho-so/phong', vai=HR)
def luu_phong(x):
    """Có id: đổi những ô gửi lên (ten, truong_id, an). Không id: thêm phòng."""
    b, id_, o = x.body, _ma(x.body.get('id'), 'Phòng'), {}
    if 'ten' in b or not id_:
        o['ten'] = _chu(b.get('ten'), 60)
        if not o['ten']:
            raise Loi('Nhập tên phòng')
    if 'truong_id' in b:
        o['truong_id'] = _ma(b['truong_id'], 'Trưởng phòng')
    if 'an' in b:
        o['an'] = int(bool(b['an']))
    with N.ghi() as d:
        cu = _dong_ma('phong', id_, 'Phòng') if id_ else None
        if 'ten' in o and any(r['ten'].lower() == o['ten'].lower() for r in d.execute('SELECT ten FROM phong WHERE id<>?', (id_ or 0,))):
            raise Loi(f"Đã có phòng {o['ten']}" + ('' if cu else '. Nếu đang ẩn thì mở lại phòng đó'))
        if o.get('truong_id') and o['truong_id'] != (cu or {}).get('truong_id'):
            _con_lam(o['truong_id'], 'trưởng phòng')
        if o.get('an'):
            so = d.execute('SELECT COUNT(*) FROM nhan_vien WHERE phong_id=? AND NOT(nghi_viec=1 AND ngay_nghi<?)', (id_ or 0, N.nay())).fetchone()[0]
            kiem = KN.dem_phong(d, id_ or 0)
            if so or kiem:
                raise Loi(f"Phòng {cu['ten']} còn " + ', '.join(i for i in (so and f'{so} người', kiem and f'{kiem} người kiêm nhiệm') if i) + '. Chuyển họ sang phòng khác rồi ẩn')
            o['truong_id'] = None
        if cu:
            nen.sua(d, 'phong', id_, o)
        else:
            id_ = nen.chen(d, 'phong', o | {'an': 0, 'thu_tu': d.execute('SELECT COALESCE(MAX(thu_tu),0)+1 FROM phong').fetchone()[0]})
    nen.nhat_ky(x.user['id'], 'Sửa phòng ban' if cu else 'Thêm phòng ban', o.get('ten') or cu['ten'])
    return {'id': id_}


from . import ns_chuc_danh as CD  # noqa: E402
from . import ns_kiem_nhiem as KN  # noqa: E402
from . import ns_luong_soat as SO  # noqa: E402
from . import ns_tep as TEP  # noqa: E402  để cuối vì ba tệp này dùng lại các hàm kiểm dữ liệu ở trên
