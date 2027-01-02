"""API việc cần làm: danh sách, việc hôm nay, lịch tháng, dời / thêm / hủy việc."""
import calendar
import re

from . import du_an, ho_so, ngay_dau, nhip_chung, nhom_khach, phieu_giam, quyen, rules, sao_luu
from .core import (Loi, bay_gio, chuoi, cong_ngay, doc_gio, doc_int, doc_ngay, hom_nay, ngay_vn, one, phien_ban_cai_dat, route, rows,
                   sua)
from .quyen import MAN_KHACH
if du_an.DV:
    from . import dich_vu

LOAI = ('goi', 'follow', 'cskh', 'khac', 'giao', 'su_co')
HUY_DUOC = ('goi', 'follow', 'cskh', 'khac')
TRANG_THAI = ('cho', 'tam_dung', 'xong', 'huy')
BANG = ' FROM tasks t JOIN customers c ON c.id=t.customer_id LEFT JOIN users u ON u.id=t.owner_id WHERE '
COT = f"""SELECT t.*, c.name, c.phone, c.xung_ho, c.anh, c.status c_status, c.dnc, c.wish, c.solution, c.current_product,
  c.consent, c.consent_channel, c.consent_time, u.name owner_name{ho_so.COT_O},
  (SELECT severity FROM incidents i WHERE i.id=t.incident_id) muc"""


def _loc(x, owner=None, kind=None):
    """Điều kiện chung: phạm vi được xem của người đăng nhập + lọc người phụ trách, loại việc. Gọi sau rules.quet."""
    dk, a = rules.bo_doi(x.db)
    dk.append('1=1')
    if not x.co('xem_het'):
        # Khách đã giao người khác thì chỉ còn thấy việc chưa xong mà chính mình đang giữ
        dk.append("(c.owner_id=? OR (t.owner_id=? AND t.status IN('cho','tam_dung')))")
        a += [x.user['id']] * 2
    if owner == 'ql':
        s, t = quyen.loc_quan_ly(x.db, 't.owner_id')
        dk.append(s)
        a += t
    elif owner not in (None, ''):
        n = doc_int(owner, 'Người phụ trách')
        dk.append('t.owner_id=?' if n else 't.owner_id IS NULL')
        a += [n] if n else []
    if kind:
        if kind not in LOAI:
            raise Loi('Loại việc không hợp lệ')
        dk.append('t.kind=?')
        a.append(kind)
    return dk, a


def _loc_loai(loai, dk, a):
    """Loại theo cách gộp của Lịch: giao hàng, sự cố nằm trong "khac"."""
    if not loai:
        return
    if loai not in ('follow', 'cskh', 'goi', 'khac'):
        raise Loi('Loại việc không hợp lệ')
    dk.append("t.kind NOT IN('follow','cskh','goi')" if loai == 'khac' else 't.kind=?')
    a += [] if loai == 'khac' else [loai]


def _ds(x, dk, a, duoi=''):
    ds = rows(x.db.execute(COT + BANG + ' AND '.join(dk) + " ORDER BY t.due,t.gio='',t.gio,t.id" + duoi, a))
    for v in ds:
        ho_so.tach(v)
    return ds


def _lay_viec(x):
    """Lấy việc theo id gửi lên, kiểm quyền."""
    dk, a = _loc(x)
    v = one(x.db.execute('SELECT t.*' + BANG + ' AND '.join(dk) + ' AND t.id=?', [*a, doc_int(x.body.get('id'), 'Mã việc')]))
    if not v:
        raise Loi('Không tìm thấy việc, hoặc việc do người khác phụ trách', 404)
    return v


def _ngay_toi(v):
    d = doc_ngay(v, 'Ngày hẹn')
    if d < hom_nay():
        raise Loi('Ngày hẹn phải từ hôm nay trở đi')
    return d


@route('GET', '/api/viec', quyen=('viec', 'lich'))
def danh_sach(x):
    rules.quet(x.db)
    if x.q.get('muc'):
        ngay_dau.da_xem_viec(x)
        return _man_viec(x)
    dk, a = _loc(x, x.q.get('owner'), x.q.get('kind'))
    _loc_loai(x.q.get('loai'), dk, a)
    tt = x.q.get('tt') or 'cho'
    if tt not in TRANG_THAI:
        raise Loi('Trạng thái việc không hợp lệ')
    dk.append('t.status=?')
    a.append(tt)
    for khoa, dau, ten in (('tu', '>=', 'Từ ngày'), ('den', '<=', 'Đến ngày')):
        d = doc_ngay(x.q.get(khoa), ten, False)
        if d:
            dk.append(f't.due{dau}?')
            a.append(d)
    if x.q.get('trang'):
        trang, moi = doc_int(x.q['trang'], 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 200)
        tong = x.db.execute('SELECT COUNT(*)' + BANG + ' AND '.join(dk), a).fetchone()[0]
        trang = min(trang, max(1, -(-tong // moi)))
        return {'ds': _ds(x, dk, a, f' LIMIT {moi} OFFSET {(trang - 1) * moi}'), 'tong': tong, 'trang': trang}
    return {'ds': _ds(x, dk, a, ' LIMIT 1000')}


# Màn Việc hôm nay: mỗi mục gồm những nhóm ngày nào
MUC = {'can_lam': ('qua_han', 'hom_nay'), 'qua_han': ('qua_han',), 'sap_toi': ('sap_toi',), 'xong': ('xong',)}


def _man_viec(x):
    """Một trang việc đã xếp thứ tự nên làm trước, kèm số đếm đủ theo ngày và loại (không phụ thuộc trang, loại đang lọc)."""
    du_an.luat()  # dự án tự khai nhóm khách khi nạp luật
    muc, loai, nhom = x.q['muc'], x.q.get('kind') or '', nhom_khach.lay(x.q.get('nhom'))
    if muc not in MUC:
        raise Loi('Mục việc không hợp lệ')
    nay, gio = hom_nay(), bay_gio()[11:16]
    het = x.co('xem_het')
    ai = x.q.get('owner') if het else x.user['id']
    dk, a = _loc(x, ai)
    _loc(x, None, loai)  # kiểm tên loại
    # Khách đã tới giờ hẹn, sự cố, quá hạn, rồi việc còn lại trong hôm nay. Giá trị do máy chủ đặt, không lấy từ người dùng
    uu = f"""CASE WHEN t.kind='su_co' THEN 'su_co' WHEN t.due='{nay}' AND t.gio<>'' AND t.gio<='{gio}' THEN 'den_gio'
      WHEN t.due<'{nay}' THEN 'qua_han' WHEN t.due='{nay}' THEN 'hom_nay' ELSE 'sap_toi' END"""
    ngay = f"CASE WHEN t.due<'{nay}' THEN 'qua_han' WHEN t.due='{nay}' THEN 'hom_nay' ELSE 'sap_toi' END"
    so, uu_so, qua_nv = {k: {} for k in ('qua_han', 'hom_nay', 'sap_toi', 'xong')}, {}, {}
    for r in x.db.execute(f'SELECT {ngay} ngay,{uu} uu,t.kind,t.owner_id,u.name,COUNT(*) n' + BANG + ' AND '.join([*dk, "t.status='cho'", 't.due<=?'])
                          + ' GROUP BY 1,2,3,4', [*a, cong_ngay(nay, 3)]):
        so[r['ngay']][r['kind']] = so[r['ngay']].get(r['kind'], 0) + r['n']
        if r['ngay'] in MUC[muc] and loai in ('', r['kind']):
            uu_so[r['uu']] = uu_so.get(r['uu'], 0) + r['n']
        if het and r['ngay'] == 'qua_han' and r['owner_id']:
            qua_nv.setdefault(r['owner_id'], dict(id=r['owner_id'], name=r['name'], n=0))['n'] += r['n']
    # Dấu + để SQLite dùng chỉ mục theo ngày xong thay vì đọc mọi việc đã xong
    dk_xong = [*dk, "+t.status='xong'", 't.done_at>=?']
    for r in x.db.execute('SELECT t.kind,COUNT(*) n' + BANG + ' AND '.join(dk_xong) + ' GROUP BY 1', [*a, nay]):
        so['xong'][r['kind']] = r['n']

    NGAY = {'can_lam': ('t.due<=?', [nay]), 'qua_han': ('t.due<?', [nay]), 'sap_toi': ('t.due>? AND t.due<=?', [nay, cong_ngay(nay, 3)])}
    goc, ngay_dk, ts = (dk_xong, '1', []) if muc == 'xong' else ([*dk, "t.status='cho'"], *NGAY[muc])
    a_goc = [*a, nay] if muc == 'xong' else a
    nhom_kh = nhom_khach.dem(x.db, BANG, goc, a_goc, muc, ngay_dk, ts)
    dk, a = [*goc, nhom_khach.dk_ngay(nhom, muc, ngay_dk) if nhom else ngay_dk], [*a_goc, *ts]
    if loai:
        dk, a = [*dk, 't.kind=?'], [*a, loai]
    if nhom:
        dk.append(nhom['dk'](nay))
        uu_so = dict(x.db.execute(f'SELECT {uu} uu,COUNT(*)' + BANG + ' AND '.join(dk) + ' GROUP BY 1', a).fetchall())
        tong = sum(uu_so.values())
    else:
        tong = sum(n for k in MUC[muc] for loai_, n in so[k].items() if loai in ('', loai_))
    moi = doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 200)
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))  # vừa làm xong việc cuối của trang cuối thì lùi về trang trước
    if muc == 'xong':
        xep = 't.done_at DESC,t.id DESC'
    else:
        xep = "t.due,t.gio='',t.gio,t.id"
        if muc != 'sap_toi':
            xep = "CASE uu WHEN 'den_gio' THEN 0 WHEN 'su_co' THEN 1 WHEN 'qua_han' THEN 2 ELSE 3 END,CASE muc WHEN 'Nặng' THEN 0 WHEN 'Vừa' THEN 1 ELSE 2 END," + xep
    ds = rows(x.db.execute(f'{COT},{uu} uu{nhom_khach.cot(nay)}' + BANG + ' AND '.join(dk) + f' ORDER BY {xep} LIMIT {moi} OFFSET {(trang - 1) * moi}', a)) if tong else []
    for v in ds:
        ho_so.tach(v)
        if 'nhom_kh' in v:
            v['nhom_kh'] = v['nhom_kh'].split(',')[:-1]
    n = None if ai in (None, '', 'ql') else doc_int(ai, 'Người phụ trách')
    s, ac = quyen.loc_quan_ly(x.db, 'c.owner_id') if ai == 'ql' else ('', [])
    dc, ac = (f' AND {s}' if s else '', ac) if n is None else (' AND c.owner_id=?', [n]) if n else (' AND c.owner_id IS NULL', [])
    return {'ds': ds, 'tong': tong, 'trang': trang, 'so': so, 'uu': uu_so, **({'nhom_kh': nhom_kh} if nhom_kh else {}), 'qua_nv': sorted(qua_nv.values(), key=lambda v: -v['n']),
            'chua_lich': x.db.execute(f'SELECT COUNT(*) FROM customers c WHERE {rules.CHUA_LICH}{dc}', ac).fetchone()[0],
            'chua_giao': x.db.execute('SELECT COUNT(*) FROM customers WHERE owner_id IS NULL AND trong_kho=0').fetchone()[0] if x.co('khach_giao') else 0,
            'sao_luu_loi': sao_luu.loi_gan_nhat if x.co('cd_du_lieu') else ''}


@route('GET', '/api/nhip')
def nhip(x):
    """Nhịp hỏi chung của trang đang mở, 20 giây một lần: {v: dấu dữ liệu, ban: bản phần mềm, viec: số trên thanh bên, chat: khách cần làm}. Xem nhip_chung.py."""
    return nhip_chung.tong(x)


@route('GET', '/api/viec/dem')
def dem(x):
    if du_an.DV:
        return dich_vu.dem(x) | dict(cd_v=phien_ban_cai_dat(x.db), hom_nay=hom_nay())
    nay = hom_nay()
    # Chỉ đọc: mốc bị dồn thì trừ ra chứ không gộp ở đây, để số trên menu bằng số sau khi mở màn
    r = one(x.db.execute(f"""SELECT COUNT(*) can_lam, COALESCE(SUM(due<?),0) qua_han FROM tasks
      WHERE (? OR owner_id=?) AND status='cho' AND due<=? AND NOT ({rules.MOC_GOP})""", (nay, int(x.co('xem_het')), x.user['id'], *[nay] * 3)))
    r.update(cd_v=phien_ban_cai_dat(x.db), hom_nay=nay)
    if x.co('don_giam'):
        r['xin_giam'] = phieu_giam.dem(x)
    if x.co('cd_du_lieu'):
        r['sao_luu_loi'] = sao_luu.loi_gan_nhat
    if not x.co('xem_het', 'diem_cham'):
        r['diem_moi'] = x.db.execute("SELECT COUNT(*) FROM scores WHERE user_id=? AND seen_at='' AND rank<>'Chưa chấm đủ'", (x.user['id'],)).fetchone()[0]
    return r


def _hang_goi(x):
    """Khách chờ gọi cho Trợ lý cuộc gọi: mỗi khách một dòng, quá hạn trước, hẹn giờ chưa tới (sau=1) xếp cuối.
    loc = qua_han | hom_nay | hen_sau: chỉ danh sách và tong_loc đổi theo, các số đếm khác luôn đủ."""
    nay, gio = hom_nay(), bay_gio()[11:16]
    dk, a = _loc(x, x.q.get('owner') if x.co('xem_het') else x.user['id'])
    xong = x.db.execute('SELECT COUNT(*)' + BANG + ' AND '.join([*dk, "+t.status='xong'", 't.done_at>=?', "+t.kind IN('goi','follow','cskh','khac')"]), [*a, nay]).fetchone()[0]
    dk += ["t.status='cho'", 't.due<=?', "t.kind IN('goi','follow','cskh','khac')", 'c.dnc=0']
    a = [nay, gio, nay, gio, *a, nay]
    muc = x.q.get('loc') or ''
    if muc not in ('', 'qua_han', 'hom_nay', 'hen_sau'):
        raise Loi('Mục lọc không hợp lệ')
    hang = """WITH v AS (SELECT t.id,t.customer_id,t.owner_id,t.kind,t.title,t.due,t.gio,c.name,c.phone,c.xung_ho,c.anh,c.status c_status,u.name owner_name,
        CASE WHEN t.due<? THEN 'qua_han' WHEN t.gio>? THEN 'hen_sau' ELSE 'hom_nay' END muc,(t.due=? AND t.gio>?) sau""" + BANG + ' AND '.join(dk) + """), k AS (SELECT *,
        ROW_NUMBER() OVER(PARTITION BY customer_id ORDER BY sau,due,gio='',gio,id) stt FROM v) """
    dem = one(x.db.execute(hang + "SELECT COUNT(*) tong,COALESCE(SUM(muc='qua_han'),0) qua_han,COALESCE(SUM(muc='hom_nay'),0) hom_nay,COALESCE(SUM(sau),0) hen_sau FROM k WHERE stt=1", a))
    dem['tong_loc'] = dem[muc or 'tong']
    moi = doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 200)
    trang = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    ds = rows(x.db.execute(hang + "SELECT * FROM k WHERE stt=1 AND ? IN('',muc) ORDER BY sau,due,gio='',gio,id LIMIT ? OFFSET ?", [*a, muc, moi, (trang - 1) * moi]))
    return {'ds': ds, **dem, 'xong': xong}


@route('GET', '/api/viec/hom_nay', quyen=('viec', 'tro-ly'))
def viec_hom_nay(x):
    rules.quet(x.db)
    if x.q.get('goi'):
        return _hang_goi(x)
    nay = hom_nay()
    dk, a = _loc(x, x.q.get('owner') if x.co('xem_het') else x.user['id'])
    lay = doc_int(x.q.get('lay') or 300, 'Số dòng', 1, 5000)
    # Danh sách dài thì chỉ trả phần đầu mỗi nhóm; số đếm luôn đủ
    NHOM = (('qua_han', 't.due<?', [nay]), ('hom_nay', 't.due=?', [nay]), ('sap_toi', 't.due>? AND t.due<=?', [nay, cong_ngay(nay, 3)]))
    dl, al = _loc(x, x.q.get('owner') if x.co('xem_het') else x.user['id'], x.q.get('kind'))
    ds, so, qua_nv = {}, {}, {}
    for ten, d_, a_ in NHOM:
        dk_nhom = [*dl, "t.status='cho'", d_]
        ds[ten] = _ds(x, [*dk_nhom, "t.kind='su_co'"], [*al, *a_]) + _ds(x, [*dk_nhom, "t.kind<>'su_co'"], [*al, *a_], f' LIMIT {lay}')
        ds[ten].sort(key=lambda v: (v['due'], v['gio'] == '', v['gio'], v['id']))
        so[ten] = {}
        for r in x.db.execute('SELECT t.kind,t.owner_id,u.name,COUNT(*) n' + BANG + ' AND '.join([*dk, "t.status='cho'", d_]) + ' GROUP BY 1,2', [*a, *a_]):
            so[ten][r['kind']] = so[ten].get(r['kind'], 0) + r['n']
            if ten == 'qua_han' and r['owner_id']:
                qua_nv.setdefault(r['owner_id'], dict(id=r['owner_id'], name=r['name'], n=0))['n'] += r['n']
    # Dấu + để SQLite dùng chỉ mục theo ngày xong thay vì đọc mọi việc đã xong
    xong = x.db.execute('SELECT COUNT(*) n' + BANG + ' AND '.join([*dk, "+t.status='xong'", 't.done_at>=?']), [*a, nay]).fetchone()['n']
    chua = x.db.execute('SELECT COUNT(*) n FROM customers WHERE owner_id IS NULL AND trong_kho=0').fetchone()['n'] if x.co('xem_het') else 0
    ai = x.q.get('owner') if x.co('xem_het') else x.user['id']
    n = None if ai in (None, '', 'ql') else doc_int(ai, 'Người phụ trách')
    s, ac = quyen.loc_quan_ly(x.db, 'c.owner_id') if ai == 'ql' else ('', [])
    dc, ac = (f' AND {s}' if s else '', ac) if n is None else (' AND c.owner_id=?', [n]) if n else (' AND c.owner_id IS NULL', [])
    chua_lich = x.db.execute(f'SELECT COUNT(*) FROM customers c WHERE {rules.CHUA_LICH}{dc}', ac).fetchone()[0]
    xin = phieu_giam.cho(x) if x.co('don_giam') else []
    return {**ds, 'so': so, 'qua_nv': list(qua_nv.values()), 'chua_lich': chua_lich, 'xin_giam': xin, 'xong': xong, 'chua_giao': chua}


@route('GET', '/api/viec/thang', quyen='lich')
def thang(x):
    """Số việc chờ theo ngày và loại, trong một tháng (thang) hoặc từ tu đến den; qua_han = mọi việc trước hôm nay,
    hom_nay, sap_toi (7 ngày sau hôm nay): ba số này không theo khoảng."""
    if x.q.get('tu') or x.q.get('den'):
        tu, den = doc_ngay(x.q.get('tu'), 'Từ ngày'), doc_ngay(x.q.get('den'), 'Đến ngày')
        if not tu <= den <= cong_ngay(tu, 61):
            raise Loi('Khoảng ngày chưa đúng, xem tối đa 62 ngày')
    else:
        th = x.q.get('thang') or hom_nay()[:7]
        if not re.fullmatch(r'[1-9][0-9]{3}-(0[1-9]|1[0-2])', th):
            raise Loi('Tháng chưa đúng')
        tu, den = f'{th}-01', f'{th}-{calendar.monthrange(int(th[:4]), int(th[5:]))[1]}'
    rules.quet(x.db)
    dk, a = _loc(x, x.q.get('owner'), x.q.get('kind'))
    dk.append("t.status='cho'")

    def dem(cot, dieu_kien, ts):
        kq = {}
        for r in x.db.execute(f'SELECT {cot} khoa,t.kind,COUNT(*) n' + BANG + ' AND '.join([*dk, dieu_kien]) + ' GROUP BY 1,2 ORDER BY 1', [*a, *ts]):
            o = kq.setdefault(r['khoa'], dict(tong=0, follow=0, cskh=0, goi=0, khac=0))
            o['tong'] += r['n']
            # Giao hàng và sự cố gộp vào "khac"
            o[r['kind'] if r['kind'] in ('follow', 'cskh', 'goi') else 'khac'] += r['n']
        return kq
    nay, trong = hom_nay(), lambda dieu_kien, *ts: dem("'x'", dieu_kien, ts).get('x') or dict(tong=0, follow=0, cskh=0, goi=0, khac=0)
    return {'ngay': dem('t.due', 't.due BETWEEN ? AND ?', [tu, den]), 'qua_han': trong('t.due<?', nay), 'hom_nay': trong('t.due=?', nay),
            'sap_toi': trong('t.due>? AND t.due<=?', nay, cong_ngay(nay, 7))}


def _duoc_doi(x, v):
    """Việc này người gọi có được dời không; không được thì báo lý do. Dùng chung cho dời một việc và dời nhiều việc."""
    if v['status'] == 'tam_dung':
        raise Loi('Việc đang tạm dừng vì khách có sự cố chưa xử lý xong')
    if v['status'] != 'cho':
        raise Loi('Việc này đã được xử lý hoặc đã hủy')
    if v['kind'] == 'su_co' and not x.co('su_co_xong') and v['owner_id'] != x.user['id']:
        raise Loi('Việc xử lý sự cố do quản lý dời ngày', 403)


def _ghi_doi(x, v, due, gio):
    if gio != v['gio']:
        sua(x.db, 'tasks', v['id'], dict(gio=gio))
    if due != v['due']:
        sua(x.db, 'tasks', v['id'], dict(due=due, so_lan_doi=v['so_lan_doi'] + 1))
        rules.ghi(x.db, v['customer_id'], x.user['id'], 'he_thong', f"Dời việc [{v['title']}]: {ngay_vn(v['due'])} → {ngay_vn(due)}")


@route('POST', '/api/viec/doi', quyen=MAN_KHACH)
def doi(x):
    v = _lay_viec(x)
    _duoc_doi(x, v)
    due = _ngay_toi(x.body.get('due'))
    _ghi_doi(x, v, due, doc_gio(x.body.get('gio')) if 'gio' in x.body else v['gio'])
    return {'ok': True}


@route('POST', '/api/viec/them', quyen=MAN_KHACH)
def them(x):
    c = rules.lay_khach(x.db, doc_int(x.body.get('customer_id'), 'Mã khách'), x.user)
    if c['dnc']:
        raise Loi('Khách đã từ chối liên hệ, không đặt thêm lịch')
    if c['status'] in rules.DUNG_HAN:
        raise Loi(f'Khách đang "{c["status"]}". Đổi trạng thái trước khi đặt lịch')
    ten = chuoi(x.body.get('title'), 200)
    if not ten:
        raise Loi('Nhập tên việc')
    due = _ngay_toi(x.body.get('due'))
    # Khách chưa giao cho ai: việc thuộc người tạo để không bị bỏ quên
    vid = rules.tao_viec(x.db, c, 'khac', ten, due, owner_id=c['owner_id'] or x.user['id'], gio=doc_gio(x.body.get('gio')))
    rules.ghi(x.db, c['id'], x.user['id'], 'he_thong', f'Thêm việc [{ten}] ngày {ngay_vn(due)}')
    return {'id': vid}


@route('POST', '/api/viec/huy', quyen=MAN_KHACH)
def huy(x):
    v = _lay_viec(x)
    if v['kind'] not in HUY_DUOC:
        raise Loi('Việc này hoàn tất từ đơn hàng hoặc phiếu sự cố, không hủy tay')
    if v['status'] not in ('cho', 'tam_dung'):
        raise Loi('Việc này đã được xử lý hoặc đã hủy')
    sua(x.db, 'tasks', v['id'], dict(status='huy'))
    rules.ghi(x.db, v['customer_id'], x.user['id'], 'he_thong', f"Hủy việc [{v['title']}] ngày {ngay_vn(v['due'])}")
    return {'ok': True}
