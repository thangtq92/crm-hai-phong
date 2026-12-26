"""Chia khách cũ cho sale theo đợt, và xếp chuỗi việc chăm sau mua cho từng khách.

- Chỉ chia khách chưa giao ai mà gọi được (GOI_DUOC). Khách đang có người phụ trách không bị đụng tới.
- Xem trước và lưu cùng chạy ke_hoach(). Lưu phải gửi kèm `dau` của lần xem trước: danh sách đã đổi, hoặc bấm hai lần, thì báo xem lại.
- Chuỗi việc dùng lịch CSKH của lõi (MOC_CSKH) tính từ đơn nhận gần nhất: ngày được gọi làm mốc đang tới hạn, các mốc sau giữ đúng ngày.
- Thu hồi một đợt: chỉ trả lại khách chưa ai đụng tới."""
import datetime as dt
import hashlib
from collections import Counter

from crm import quyen, rules
from crm.core import MOC_CSKH, Loi, bay_gio, bo_dau, chen, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, route, rows, sua
from crm.doanh_so import CON_HIEU_LUC, nhap

from .api_khai_thac import COT_CHAM, GOI_DUOC, NGHI_GOI, _cach, _cham
from .gop import HANG_KHACH

TOI_DA = 2000    # khách mỗi đợt
NHAN_HANG = 5    # mua chưa tới ngần này ngày thì coi như chưa nhận hàng, chưa gọi
GAN = 3          # mốc chăm rơi vào ngần này ngày sau cuộc gọi đầu thì gộp vào cuộc đó
HET_CHUOI = 120  # mua quá ngần này ngày thì thôi hỏi thăm theo đơn cũ, chuyển sang mời quay lại
# khóa, tên, giải thích, chọn sẵn. Thứ tự này cũng là thứ tự được gọi trước
NHOM = (('vua_mua', 'Vừa mua lần đầu', f'1 đơn, cách đây {NHAN_HANG} đến 19 ngày', 1),
        ('keo', 'Nên kéo mua lần 2', '1 đơn, cách đây 20 đến 90 ngày', 1),
        ('quen', 'Khách quen', f'Từ 2 đơn, cách đây {NHAN_HANG} đến 180 ngày', 1),
        ('nguoi', 'Đang nguội', '1 đơn, cách đây 91 đến 180 ngày', 0),
        ('lau', 'Lâu chưa mua', 'Lần mua cuối hơn 180 ngày trước', 0),
        ('xac_minh', 'VIP cũ cần hỏi lại', 'Chỉ có ở danh sách VIP, chưa thấy đơn', 0),
        ('chua_mua', 'Chưa mua', 'Từng hỏi, hoặc đơn bị hoàn, hủy', 0))
TEN = {k: t for k, t, *_ in NHOM}
VIEC = {'lau': 'Mời khách cũ quay lại', 'xac_minh': 'Hỏi lại khách VIP cũ: từng mua gì, size, màu', 'chua_mua': 'Hỏi lại nhu cầu, size, mẫu thích'}
_LIEN_HE = ','.join(f"'{k}'" for k in rules.LIEN_HE)


def nhom(c, nay):
    """Nhóm của một khách; 'cho' = vừa mua, đợi nhận hàng."""
    if not c['so_don_mua']:
        return 'chua_mua'
    if not c['mua_cuoi']:
        return 'xac_minh'
    n = _cach(c['mua_cuoi'], nay)
    if n < NHAN_HANG:
        return 'cho'
    if n > 180:
        return 'lau'
    if c['so_don_mua'] > 1:
        return 'quen'
    return 'vua_mua' if n < 20 else 'keo' if n <= 90 else 'nguoi'


def _khach(db):
    return rows(db.execute(f"SELECT {COT_CHAM},c.sale_cu FROM customers c WHERE c.owner_id IS NULL AND {GOI_DUOC}", (cong_ngay(hom_nay(), -NGHI_GOI),)))


def _nguoi_nhan(db):
    """Người được nhận khách. chinh = chỉ thấy khách của mình (sale, CSKH), chọn sẵn; trưởng nhóm thì để quản lý tự chọn."""
    ra = []
    for u in rows(db.execute('SELECT id,name,role FROM users WHERE active=1 ORDER BY name')):
        if quyen.la_sale(db, u['role']):
            ra.append(dict(id=u['id'], name=u['name'], chinh='xem_het' not in quyen.cua(db, u['role'])))
    return ra


def _doc(db, b):
    """Đọc, kiểm lựa chọn của quản lý."""
    def ds(k, ten, co):
        v = b.get(k)
        if not isinstance(v, list) or not v:
            raise Loi(f'Chọn {ten}')
        if any(i not in co for i in v):
            raise Loi(f'{ten[0].upper() + ten[1:]} không hợp lệ. Tải lại trang rồi chọn lại')
        return [i for i in co if i in v]
    nguoi = {u['id']: u for u in _nguoi_nhan(db)}
    d = dict(nhom=ds('nhom', 'nhóm khách', list(TEN)), nguoi=[nguoi[i] for i in ds('nguoi', 'người nhận khách', list(nguoi))],
             hang=ds('hang', 'hạng khách', HANG_KHACH) if b.get('hang') else [], moi_ngay=doc_int(b.get('moi_ngay'), 'Số khách mỗi ngày', 1, 100),
             so_ngay=doc_int(b.get('so_ngay'), 'Số ngày', 1, 30), tu=doc_ngay(b.get('tu'), 'Ngày bắt đầu'), ve_sale_cu=bool(b.get('ve_sale_cu')))
    if d['tu'] < hom_nay():
        raise Loi('Ngày bắt đầu phải từ hôm nay trở đi')
    if d['tu'] > cong_ngay(hom_nay(), 60):
        raise Loi('Ngày bắt đầu cách hôm nay không quá 60 ngày')
    d['ngay'], n = [], d['tu']
    while len(d['ngay']) < d['so_ngay']:
        if b.get('ca_chu_nhat') or dt.date.fromisoformat(n).weekday() != 6:
            d['ngay'].append(n)
        n = cong_ngay(n, 1)
    return d


def _sale_cu(nguoi):
    """{tên không dấu: id}: tên đủ hoặc chữ cuối của tên. Hai người trùng chữ cuối thì chữ đó không dùng."""
    ra, trung = {}, set()
    for u in nguoi:
        for t in {bo_dau(u['name']).strip(), bo_dau(u['name']).split()[-1] if u['name'].split() else ''} - {''}:
            trung |= {t} if t in ra else set()
            ra[t] = u['id']
    return {t: i for t, i in ra.items() if t not in trung}


def chuoi_viec(k, don, xong, ngay):
    """Việc của một khách bắt đầu từ `ngay`: [(loại, tên, ngày, mốc, id đơn)]. don = (id, ngày nhận) của đơn gần nhất hoặc None."""
    if don and k in ('vua_mua', 'keo', 'quen', 'nguoi') and _cach(don[1], dt.date.fromisoformat(ngay)) <= HET_CHUOI:
        moc = [(m, cong_ngay(don[1], m)) for m in sorted(MOC_CSKH)]
        gan = cong_ngay(ngay, GAN)
        toi, sau = [m for m, d in moc if d <= gan and m not in xong], [x for x in moc if x[1] > gan]
        ds = [('cskh', MOC_CSKH[toi[-1]], ngay, toi[-1], don[0])] if toi else [('goi', 'Hỏi thăm, gợi ý mẫu hợp size', ngay, None, None)]
        return ds + [('cskh', MOC_CSKH[m], d, m, don[0]) for m, d in sau]
    return [('goi', VIEC.get(k, 'Mời khách cũ quay lại'), ngay, None, None)]


def ke_hoach(db, d):
    """Xếp khách cho từng người, từng ngày. Trả (các dòng, số khách hợp lệ). Không ghi gì."""
    nay, thu_tu = dt.date.today(), {k: i for i, k in enumerate(d['nhom'])}
    ds = []
    for c in _khach(db):
        c['nhom'] = nhom(c, nay)
        if c['nhom'] in thu_tu and (not d['hang'] or c['hang'] in d['hang']):
            c['diem'] = _cham(c, nay)
            ds.append(c)
    ds.sort(key=lambda c: (thu_tu[c['nhom']], -c['diem'], -c['tien_mua'], c['id']))
    don = {r[0]: (r[1], r[2]) for r in db.execute("""SELECT customer_id,id,CASE WHEN cu=1 OR COALESCE(delivered,'')='' THEN substr(created,1,10) ELSE substr(delivered,1,10) END n
        FROM orders WHERE status='Giao thành công' AND loai<>'Đổi' ORDER BY n,id""")}
    xong = {}
    for r in db.execute("SELECT order_id,milestone FROM tasks WHERE kind='cskh' AND status='xong' AND order_id IS NOT NULL"):
        xong.setdefault(r[0], set()).add(r[1])
    # Việc đang có của từng người: quá hạn thì dồn vào ngày đầu
    ids, dau, cuoi = [u['id'] for u in d['nguoi']], d['ngay'][0], d['ngay'][-1]
    tai = {i: Counter() for i in ids}
    for r in db.execute(f"SELECT owner_id,due,COUNT(*) FROM tasks WHERE status='cho' AND kind IN({_LIEN_HE}) AND due<=? GROUP BY 1,2", (cuoi,)):
        if r[0] in tai:
            tai[r[0]][max(r[1], dau)] += r[2]
    cu, nhan, vi_tri, ra = _sale_cu(d['nguoi']) if d['ve_sale_cu'] else {}, dict.fromkeys(ids, 0), dict.fromkeys(ids, 0), []

    def con_cho(i):
        while vi_tri[i] < len(d['ngay']) and tai[i][d['ngay'][vi_tri[i]]] >= d['moi_ngay']:
            vi_tri[i] += 1
        return vi_tri[i] < len(d['ngay'])
    for c in ds:
        ranh = [i for i in ids if con_cho(i)]
        if not ranh or len(ra) == TOI_DA:
            break
        quen_mat = cu.get(bo_dau(c['sale_cu']).strip()) if c['sale_cu'] else None
        ai = quen_mat if quen_mat in ranh else min(ranh, key=lambda i: (nhan[i], vi_tri[i]))
        ngay, o = d['ngay'][vi_tri[ai]], don.get(c['id'])
        viec = chuoi_viec(c['nhom'], o, xong.get(o[0], ()) if o else (), ngay)
        for v in viec:
            tai[ai][v[2]] += 1
        nhan[ai] += 1
        ra.append(dict(id=c['id'], nhom=c['nhom'], hang=c['hang'], nv=ai, ngay=ngay, viec=viec, ve_cu=quen_mat == ai))
    return ra, len(ds)


def _dau(kh):
    return hashlib.sha1(repr([(r['id'], r['nv'], r['viec']) for r in kh]).encode()).hexdigest()


def _duoc(x):
    if not x.co('ms_khai_thac'):
        raise Loi('Bạn chưa có quyền Khai thác khách', 403)


@route('GET', '/api/chia_khach', quyen='khach_giao')
def tong(x):
    _duoc(x)
    db, nay = x.db, dt.date.today()
    dem, hang = {k: dict(so=0, tien=0) for k in [*TEN, 'cho']}, Counter()
    for c in _khach(db):
        o = dem[nhom(c, nay)]
        o['so'] += 1
        o['tien'] += 0 if c['xac_minh'] else c['tien_mua']
        hang[c['hang']] += 1
    giu = dict(db.execute('SELECT owner_id,COUNT(*) FROM customers WHERE owner_id IS NOT NULL AND trong_kho=0 AND dnc=0 GROUP BY 1').fetchall())
    viec = dict(db.execute(f"SELECT owner_id,COUNT(*) FROM tasks WHERE status='cho' AND kind IN({_LIEN_HE}) AND due<=? GROUP BY 1", (hom_nay(),)).fetchall())
    # Kết quả từng đợt chỉ tính việc xảy ra sau lúc chia; khách đã chuyển người vẫn tính cho đợt
    dot = rows(db.execute(f"""SELECT d.id,d.luc,d.moi_ngay,d.tu,d.den,u.name nguoi_chia,COUNT(k.customer_id) so,COALESCE(SUM(k.thu_hoi),0) thu_hoi,
          COALESCE(SUM(k.thu_hoi=0 AND EXISTS(SELECT 1 FROM activities a WHERE a.customer_id=k.customer_id AND a.type='lien_he' AND a.created>=d.luc)),0) da_goi,
          COALESCE(SUM(k.thu_hoi=0 AND EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=k.customer_id AND o.loai<>'Đổi' AND o.{CON_HIEU_LUC} AND NOT {nhap()} AND o.created>=d.luc)),0) da_mua,
          COALESCE(SUM((SELECT SUM(o.total) FROM orders o WHERE k.thu_hoi=0 AND o.customer_id=k.customer_id AND o.loai<>'Đổi' AND o.status NOT IN('Hủy đơn','Hoàn hàng') AND o.created>=d.luc)),0) tien
        FROM chia_dot d LEFT JOIN users u ON u.id=d.user_id LEFT JOIN chia_khach k ON k.dot=d.id GROUP BY d.id ORDER BY d.id DESC LIMIT 100"""))
    return {'nhom': [dict(khoa=k, ten=t, mo_ta=m, san=bool(s), **dem[k]) for k, t, m, s in NHOM], 'cho': dem['cho']['so'], 'hang': {h: hang[h] for h in HANG_KHACH},
            'nguoi': [u | dict(giu=giu.get(u['id'], 0), viec=viec.get(u['id'], 0)) for u in _nguoi_nhan(db)], 'dot': dot, 'toi_da': TOI_DA,
            'chua_duyet_gia': db.execute('SELECT COUNT(*) FROM san_pham WHERE dang_ban=1 AND gia_duyet=0').fetchone()[0]}


@route('POST', '/api/chia_khach/xem', quyen='khach_giao')
def xem(x):
    _duoc(x)
    d = _doc(x.db, x.body)
    kh, co = ke_hoach(x.db, d)
    ten = {u['id']: u['name'] for u in d['nguoi']}
    khach = {r['id']: r for r in rows(x.db.execute(f"SELECT id,name,phone,anh,xung_ho FROM customers WHERE id IN({','.join('?' * len(kh[:10]))})", [r['id'] for r in kh[:10]]))}
    theo = lambda f: Counter(f(r) for r in kh)  # noqa: E731
    so_nv, so_cu, so_ngay, so_nhom = theo(lambda r: r['nv']), Counter(r['nv'] for r in kh if r['ve_cu']), theo(lambda r: r['ngay']), theo(lambda r: r['nhom'])
    return {'dau': _dau(kh), 'so': len(kh), 'co': co, 'viec_sau': sum(len(r['viec']) - 1 for r in kh),
            'nguoi': [dict(id=i, name=t, so=so_nv[i], ve_cu=so_cu[i]) for i, t in ten.items()],
            'nhom': [dict(ten=TEN[k], so=so_nhom[k]) for k in d['nhom'] if so_nhom[k]], 'ngay': [dict(ngay=n, so=so_ngay[n]) for n in d['ngay'] if so_ngay[n]],
            'dau_ds': [khach[r['id']] | dict(nv=ten[r['nv']], nv_id=r['nv'], nhom=TEN[r['nhom']], hang=r['hang'], ngay=r['ngay'], viec=r['viec'][0][1], sau=len(r['viec']) - 1) for r in kh[:10]]}


@route('POST', '/api/chia_khach/luu', quyen='khach_giao')
def luu(x):
    _duoc(x)
    db, uid, d = x.db, x.user['id'], _doc(x.db, x.body)
    kh, _ = ke_hoach(db, d)
    if not kh:
        raise Loi('Không còn khách nào để chia theo lựa chọn này')
    if x.body.get('dau') != _dau(kh):
        raise Loi('Danh sách khách vừa thay đổi. Bấm Xem trước lại rồi hãy chia', 409)
    ten = {u['id']: u['name'] for u in d['nguoi']}
    dot = chen(db, 'chia_dot', dict(luc=bay_gio(), user_id=uid, moi_ngay=d['moi_ngay'], tu=kh[0]['ngay'], den=max(r['ngay'] for r in kh)))
    for r in kh:
        c = one(db.execute('SELECT * FROM customers WHERE id=?', (r['id'],)))
        sua(db, 'customers', c['id'], dict(owner_id=r['nv'], updated=bay_gio()))
        c['owner_id'] = r['nv']
        db.execute("UPDATE tasks SET owner_id=? WHERE customer_id=? AND status IN('cho','tam_dung') AND kind<>'su_co'", (r['nv'], c['id']))
        rules.ghi(db, c['id'], uid, 'he_thong', f"Giao cho {ten[r['nv']]}, gọi ngày {ngay_vn(r['ngay'])} (chia khách đợt {dot})")
        rules.ra_kho(db, c, uid)
        for kind, t, ngay, moc, don in r['viec']:
            rules.tao_viec(db, c, kind, t, ngay, milestone=moc, order_id=don)
        chen(db, 'chia_khach', dict(dot=dot, customer_id=c['id'], owner_id=r['nv'], nhom=r['nhom'], ngay=r['ngay']))
    sua(db, 'chia_dot', dot, dict(luc=bay_gio()))  # mốc lúc chia xong: việc, đơn sau mốc này là do người làm
    nhat_ky(db, uid, 'Chia khách', f"Đợt {dot}: {len(kh)} khách cho " + ', '.join(ten.values()))
    return {'dot': dot, 'so': len(kh)}


@route('POST', '/api/chia_khach/thu_hoi', quyen='khach_giao')
def thu_hoi(x):
    """Trả khách về chưa giao ai. Giữ lại khách đã được liên hệ, đã có đơn, có việc thêm tay, có sự cố hoặc đã chuyển cho người khác."""
    _duoc(x)
    db, uid = x.db, x.user['id']
    d = one(db.execute('SELECT * FROM chia_dot WHERE id=?', (doc_int(x.body.get('dot'), 'Đợt chia', 1),)))
    if not d:
        raise Loi('Không tìm thấy đợt chia này', 404)
    ds = [r[0] for r in db.execute("""SELECT k.customer_id FROM chia_khach k JOIN customers c ON c.id=k.customer_id WHERE k.dot=? AND k.thu_hoi=0 AND c.owner_id=k.owner_id AND c.dnc=0
        AND NOT EXISTS(SELECT 1 FROM activities a WHERE a.customer_id=c.id AND a.type<>'he_thong' AND a.created>?)
        AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND (o.created>? OR o.status IN('Chờ giao','Đang giao')))
        AND NOT EXISTS(SELECT 1 FROM tasks t WHERE t.customer_id=c.id AND (t.created>? OR t.done_at>?))
        AND NOT EXISTS(SELECT 1 FROM incidents i WHERE i.customer_id=c.id AND i.status='Đang xử lý')""", (d['id'], *[d['luc']] * 4))]
    for cid in ds:
        rules.huy_viec(db, cid, rules.LIEN_HE)
        sua(db, 'customers', cid, dict(owner_id=None, trong_kho=1, updated=bay_gio()))
        rules.ghi(db, cid, uid, 'he_thong', f"Thu hồi, trả về chưa giao ai (chia khách đợt {d['id']})")
    db.executemany('UPDATE chia_khach SET thu_hoi=1 WHERE dot=? AND customer_id=?', [(d['id'], c) for c in ds])
    giu = db.execute('SELECT COUNT(*) FROM chia_khach WHERE dot=? AND thu_hoi=0', (d['id'],)).fetchone()[0]
    nhat_ky(db, uid, 'Thu hồi khách đã chia', f"Đợt {d['id']}: thu {len(ds)}, giữ {giu}")
    return {'so': len(ds), 'giu': giu}
