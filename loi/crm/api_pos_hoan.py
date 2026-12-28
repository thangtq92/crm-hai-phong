"""API Hàng hoàn: đơn cần cứu, đang hoàn về, đã hoàn, phiếu đổi trả, và báo cáo hoàn.

Tỷ lệ hoàn = đơn hoàn / (đơn giao xong + đơn hoàn), theo ngày kết thúc (closed_at). Đơn hoàn một phần tính là giao xong và đếm riêng.
Số đơn chỉ đếm loại Bán, tiền gồm cả đơn đổi (như doanh_so.py); số đơn đổi bị hoàn nêu riêng.
Khác các báo cáo doanh số: đơn cũ (cu=1) vẫn được tính, vì đó cũng là hàng đã gửi đi thật.
"""
import json

from .bc_chung import Ky
from . import cuu_don, don_pos, quyen, rules
from .core import Loi, bo_dau, chuan_sdt, chuoi, cong_ngay, dk_tim, doc_int, hom_nay, route, rows
from .api_pos_xnt import _ngoai_khoa
from .nguon import cau_hinh, lay_khoa, pancake as pc, pk_hanh_trinh as ht
from .nguon.pk_hanh_trinh import CUU, LAI, VE

DOI_HANG = 10  # hoàn về quá số ngày này thì đòi đơn vị vận chuyển
IT = 5         # dưới số đơn này thì không xếp hạng
TOI_DA = 300
CHUA_RO = 'Chưa rõ'

BANG = 'FROM don_pos d JOIN orders o ON o.id=d.order_id JOIN customers c ON c.id=o.customer_id'
HOAN = "o.status='Hoàn hàng'"
BAN = "o.loai='Bán'"
MOT_PHAN = "d.tt_goc=15 AND o.status='Giao thành công'"
NGAY_VE = f"CASE WHEN {HOAN} THEN o.closed_at ELSE d.hoan_luc END"
DA = f"(({HOAN}) OR ({MOT_PHAN}))"
TAB = {'cuu': (CUU, 'd.lan_giao DESC, d.loi_giao, o.id'), 'lai': (LAI, 'd.hang_luc DESC, o.id'), 've': (VE, 'd.ve_luc, o.id'), 'da': (DA, f'{NGAY_VE} DESC, o.id DESC')}
# Lý do chung CRM tự điền khi POS Cake không ghi gì thì coi như chưa ghi
LY_DO = """COALESCE(NULLIF(TRIM(d.ly_do_hoan),''), CASE WHEN o.reason IN('','POS Cake báo hoàn','Đang hoàn về') OR o.reason LIKE 'Giao chưa được%' THEN NULL ELSE o.reason END,
    (SELECT NULLIF(p.ly_do,'') FROM pos_phieu_tra p WHERE p.shop=d.shop AND p.goc_ma=d.ma AND p.tt<>4 ORDER BY p.tao DESC LIMIT 1), '')"""
TRA = '(SELECT COALESCE(SUM(t.tra*t.gia),0) FROM don_dong t WHERE t.order_id=o.id)'


def _pham_vi(x):
    """Cùng cách lọc với màn Đơn hàng: không xem cả đội thì chỉ thấy đơn của khách mình phụ trách."""
    dk, a = ['1=1'], []
    if not x.co('xem_het'):
        dk.append('c.owner_id=?')
        a.append(x.user['id'])
    elif x.q.get('owner') == 'ql':
        s, a = quyen.loc_quan_ly(x.db, 'o.user_id')
        dk.append(s)
    elif x.q.get('owner') not in (None, ''):
        dk.append('COALESCE(o.user_id,0)=?')
        a.append(doc_int(x.q['owner'], 'Nhân viên'))
    if x.q.get('cua_hang'):
        dk.append('o.cua_hang=?')
        a.append(chuoi(x.q['cua_hang'], 100))
    return ' AND '.join(dk), a


def _tim(x, them, cot_ten, cot_sdt):
    """them: các cột mã phải khớp trọn."""
    q = chuoi(x.q.get('q'), 60).lstrip('#').strip()
    if not q:
        return '', []
    s, a = dk_tim(q, cot_ten, cot_sdt)
    return f" AND ({s}{''.join(f' OR upper({c})=?' for c in them)})", [*a, *[q.upper()] * len(them)]


def _mot_trang(x, tong):
    moi = min(doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1), 100)
    trang = min(doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), max(1, -(-tong // moi)))
    return trang, [moi, (trang - 1) * moi]


def _so(x, ky, dk, a):
    """Số đơn và tiền ở từng bước. Hai bước đầu là việc đang chờ nên không theo kỳ."""
    db, trong = x.db, 'o.closed_at>=? AND o.closed_at<?'
    r = dict(db.execute(f"""SELECT COALESCE(SUM({CUU}),0) cuu, COALESCE(SUM(CASE WHEN {CUU} THEN o.total END),0) cuu_tien, COALESCE(SUM({LAI}),0) lai, COALESCE(SUM({VE}),0) ve, COALESCE(SUM(CASE WHEN {VE} THEN o.total END),0) ve_tien,
        COALESCE(SUM({VE} AND substr(d.ve_luc,1,10)<?),0) ve_lau {BANG} WHERE d.tt_goc IN(2,4) AND {dk}""", [cong_ngay(hom_nay(), -DOI_HANG), *a]).fetchone())
    r.update(db.execute(f"""SELECT COALESCE(SUM({HOAN} AND {BAN}),0) hoan, COALESCE(SUM(CASE WHEN {HOAN} THEN o.total END),0) hoan_tien, COALESCE(SUM({HOAN} AND NOT {BAN}),0) hoan_doi,
        COALESCE(SUM(o.status='Giao thành công' AND {BAN}),0) xong, COALESCE(SUM(o.cu AND {BAN}),0) don_cu
        {BANG} WHERE o.status IN('Giao thành công','Hoàn hàng') AND {trong} AND {dk}""", [*ky, *a]).fetchone())
    r.update(db.execute(f"SELECT COALESCE(SUM({BAN}),0) phan, COALESCE(SUM(NOT {BAN}),0) phan_doi, COALESCE(SUM({TRA}),0) phan_tien {BANG} WHERE {MOT_PHAN} AND d.hoan_luc>=? AND d.hoan_luc<? AND {dk}", [*ky, *a]).fetchone())
    return r


def _hinh(db, dk, a):
    """Số cho phần hình đầu màn, cùng phạm vi với danh sách. cho: đơn đang về theo số ngày đã chờ, cộng lại bằng so.ve, nhóm cuối bằng so.ve_lau.
    ly_do: vì sao đơn cần cứu giao hụt, cộng lại bằng so.cuu. tuan: 8 tuần gần nhất, tuần cuối kết thúc hôm nay, đếm như so.hoan và so.xong."""
    nay = hom_nay()
    moc = [cong_ngay(nay, -n) for n in (3, 7, DOI_HANG)]
    r = db.execute(f"""SELECT COUNT(*), {','.join(['COALESCE(SUM(substr(d.ve_luc,1,10)>=?),0)'] * 3)} {BANG} WHERE {VE} AND {dk}""", [*moc, *a]).fetchone()
    ly_do = [[t, n] for t, n in db.execute(f"SELECT COALESCE(NULLIF(TRIM(d.hut_ly_do),''),'Chưa ghi lý do'), COUNT(*) {BANG} WHERE {CUU} AND {dk} GROUP BY 1 ORDER BY 2 DESC, 1", a)]
    tuan = {t[0]: t for t in db.execute(f"""SELECT CAST((julianday(?)-julianday(substr(o.closed_at,1,10)))/7 AS INTEGER), SUM({HOAN}), SUM(o.status='Giao thành công') {BANG}
        WHERE o.status IN('Giao thành công','Hoàn hàng') AND {BAN} AND o.closed_at>=? AND o.closed_at<? AND {dk} GROUP BY 1""", [nay, cong_ngay(nay, -55), cong_ngay(nay, 1), *a])}
    return {'cho': [r[1], r[2] - r[1], r[3] - r[2], r[0] - r[3]],
            'ly_do': [{'ten': t, 'so': n} for t, n in ly_do[:5]] + ([{'ten': 'Lý do khác', 'so': sum(n for _, n in ly_do[5:])}] if ly_do[5:] else []),
            'tuan': [{'tu': cong_ngay(nay, -7 * w - 6), 'den': cong_ngay(nay, -7 * w), 'hoan': tuan[w][1] if w in tuan else 0, 'xong': tuan[w][2] if w in tuan else 0} for w in range(7, -1, -1)]}


def _bang_phieu(dk):
    return f"""FROM pos_phieu_tra p LEFT JOIN nguon_don g ON g.nguon='{pc.NGUON}' AND g.shop=p.shop AND g.ma_ngoai=p.goc_ma AND p.goc_ma<>''
        LEFT JOIN nguon_don h ON h.nguon='{pc.NGUON}' AND h.shop=p.shop AND h.ma_ngoai=p.doi_ma AND p.doi_ma<>''
        LEFT JOIN orders o ON o.id=COALESCE(g.order_id,h.order_id) LEFT JOIN customers c ON c.id=o.customer_id WHERE {dk}"""


def _phieu(x, ky, dk, a):
    """Phiếu đổi trả của cửa hàng. Đơn gốc (không có thì đơn đổi) trong CRM quyết định ai được xem; phiếu chưa nối được đơn nào thì chỉ người xem cả đội thấy."""
    tim, b = _tim(x, ('p.so', 'p.goc_so', 'p.doi_so', 'o.ma_vd'), ('p.ten', "COALESCE(c.name,'')"), ('p.sdt', "COALESCE(o.phone,'')"))
    bang = _bang_phieu(dk) + tim
    a = [*a, *b]
    if not tim:
        bang, a = bang + ' AND p.tao>=? AND p.tao<?', [*a, *ky]
    tong = x.db.execute(f'SELECT COUNT(*) {bang}', a).fetchone()[0]
    trang, gh = _mot_trang(x, tong)
    ds = rows(x.db.execute(f"""SELECT p.ma, p.so, p.tt, p.goc_so, p.doi_so, p.ly_do, p.hang, p.so_mon, p.tien, p.phi, p.tao, p.xong, g.order_id goc_id, h.order_id doi_id, o.customer_id, o.cua_hang,
        COALESCE(c.name,p.ten) name, COALESCE(NULLIF(o.phone,''),p.sdt) phone,
        (COALESCE(c.dnc,0)=1 OR EXISTS(SELECT 1 FROM chan_so s WHERE s.phone=COALESCE(NULLIF(o.phone,''),p.sdt))) dnc {bang} ORDER BY p.tao DESC, p.ma DESC LIMIT ? OFFSET ?""", [*a, *gh]))
    return tong, trang, ds


def _san(x, ky, dk, a):
    """Yêu cầu trả hàng trên sàn. original_order khớp theo số nội bộ của đơn; không có thì theo mã nhìn thấy, chỉ trong đơn của đúng sàn đó."""
    tim, b = _tim(x, ('p.don_san', 'p.goc', 'p.ma_vd', 'o.ma_ngoai'), ("COALESCE(c.name,'')",), ("COALESCE(o.phone,'')",))
    bang = f"""FROM pos_hoan_san p LEFT JOIN orders o ON o.id=COALESCE((SELECT g.order_id FROM nguon_don g WHERE g.nguon='{pc.NGUON}' AND g.shop=p.shop AND g.ma_ngoai=p.goc AND p.goc<>''),
          (SELECT d.order_id FROM orders t JOIN don_pos d ON d.order_id=t.id WHERE p.goc<>'' AND p.san<>'' AND t.ma_ngoai=p.goc AND d.shop=p.shop AND d.san=p.san LIMIT 1))
        LEFT JOIN customers c ON c.id=o.customer_id WHERE {dk}{tim}"""
    a = [*a, *b]
    if not tim:
        bang, a = bang + ' AND p.tao>=? AND p.tao<?', [*a, *ky]
    tong = x.db.execute(f'SELECT COUNT(*) {bang}', a).fetchone()[0]
    trang, gh = _mot_trang(x, tong)
    ds = rows(x.db.execute(f"""SELECT p.ma, p.tt, p.goc goc_so, p.don_san, p.ten_san, p.ly_do, p.ghi_chu, p.hang, p.tien, p.ma_vd, p.tao, o.id goc_id, o.customer_id, o.cua_hang, o.ma_ngoai,
        c.name, o.phone, COALESCE(c.dnc,0) dnc {bang} ORDER BY p.tao DESC, p.ma DESC LIMIT ? OFFSET ?""", [*a, *gh]))
    return tong, trang, ds


@route('GET', '/api/pos/hoan', quyen='don')
def ds_hoan(x):
    tab = x.q.get('tab') or 'cuu'
    if tab not in (*TAB, 'phieu', 'san'):
        raise Loi('Mục xem không hợp lệ')
    k = Ky(x, gom=True)
    ky, (dk, a) = [k.tu, cong_ngay(k.den, 1)], _pham_vi(x)
    ch, nho = cau_hinh(x.db, pc.NGUON), cau_hinh(x.db, pc.NGUON + '_hoan')
    kq = {'tu': k.tu, 'den': k.den, 'bat': bool(ch.get('bat')), 'loi': ((ch.get('phan') or {}).get('hoan') or {}).get('loi', ''), 'san_loi': nho.get('san_loi', ''), 'doi_hang': DOI_HANG,
          'co_san': x.db.execute('SELECT EXISTS(SELECT 1 FROM pos_hoan_san)').fetchone()[0], 'so': _so(x, ky, dk, a)}
    kq['so']['phieu'] = x.db.execute(f'SELECT COUNT(*) {_bang_phieu(dk)} AND p.tao>=? AND p.tao<?', [*a, *ky]).fetchone()[0]
    if x.q.get('hinh') == '1':
        kq['hinh'] = _hinh(x.db, dk, a) | {'cuu': cuu_don.ket_qua(x.db, BANG, dk, a)}
    if tab in TAB:
        loc, xep = TAB[tab]
        tim, b = _tim(x, ('o.ma_ngoai', 'o.ma_vd'), ('c.name', 'o.receiver'), ('c.phone', 'o.phone'))
        dk, a = f'{loc} AND {dk}{tim}', [*a, *b]
        if tab == 'da' and not tim:  # tìm một đơn thì tìm ở mọi ngày
            dk, a = f'{dk} AND {NGAY_VE}>=? AND {NGAY_VE}<?', [*a, *ky]
        tong = x.db.execute(f'SELECT COUNT(*) {BANG} WHERE {dk}', a).fetchone()[0]
        trang, gh = _mot_trang(x, tong)
        chon = None
        if tab == 'cuu':  # thứ tự gọi tính ngoài SQL, rồi chỉ đọc đủ cột cho một trang
            chon = cuu_don.xep(x.db, BANG, dk, a)[gh[1]:gh[1] + gh[0]]
            dk, a, gh = f"o.id IN({','.join('?' * len(chon))})", chon, [len(chon), 0]
        ds = rows(x.db.execute(f"""SELECT o.id, o.customer_id, o.ma_ngoai, o.ma_vd, o.van_chuyen, o.phone, o.hang, o.total, o.cua_hang, o.cu, o.created, c.name, c.dnc, c.anh, c.xung_ho,
            (SELECT name FROM users u WHERE u.id=o.user_id) user_name, d.tt_goc, d.gui_luc, d.ve_luc, d.loi_giao, d.lan_giao, d.hut_luc, d.hut_ly_do, d.buu_ta, d.buu_ta_sdt, d.hang_luc, d.hang_chu, d.hang_noi, {NGAY_VE} hoan_luc, {LY_DO} ly_do, {TRA} tien_tra, {cuu_don.THU} thu
            {BANG} WHERE {dk} ORDER BY {xep} LIMIT ? OFFSET ?""", [*a, *gh]))
        if chon is not None:
            ds = cuu_don.them(x.db, sorted(ds, key=lambda r: chon.index(r['id'])))
    else:
        tong, trang, ds = (_phieu if tab == 'phieu' else _san)(x, ky, dk, a)
        for r in ds:
            r['hang'] = json.loads(r['hang'])
    return {**kq, 'tong': tong, 'trang': trang, 'ds': ds}


@route('GET', '/api/pos/nhan_hoan', quyen='don_tao')
def nhan_hoan(x):
    """Khách này (customer_id) hoặc số mới (sdt) đã nhận, hoàn mấy đơn. Chỉ để nhắc lúc lên đơn, không chặn."""
    if x.q.get('customer_id'):
        c = rules.lay_khach(x.db, doc_int(x.q['customer_id'], 'Khách'), x.user)
        return {'kq': don_pos.nhan_hoan(x.db, c['phone'], c['id'], _hoi_pos(x, c['phone']))}
    sdt = chuan_sdt(x.q.get('sdt'))
    return {'kq': don_pos.nhan_hoan(x.db, sdt, None, _hoi_pos(x, sdt))}


def _hoi_pos(x, sdt):
    """Số mới nhất ở POS Cake; tắt kết nối hay hỏi hỏng thì None, nơi gọi dùng số đã lưu."""
    ch, khoa = cau_hinh(x.db, pc.NGUON), lay_khoa(pc.NGUON)
    if not sdt or not ch.get('bat') or not khoa:
        return None
    kq = ht.da_hoi(ch['shop'], sdt)
    if kq is None:
        with _ngoai_khoa(x.db):
            kq = ht.hoi_so(khoa, ch['shop'], sdt)
    return kq


# ---------- Báo cáo ----------
def _tinh(dia_chi, khu_vuc):
    """Tỉnh nằm cuối địa chỉ giao đầy đủ; địa chỉ viết tắt thì lấy khu vực trong hồ sơ khách."""
    p = [s.strip(' .') for s in (dia_chi or '').split(',') if s.strip(' .')]
    t = p[-1] if len(p) > 2 and not any(ch.isdigit() for ch in p[-1]) else (khu_vuc or '').strip()
    for dau in ('Thành phố ', 'Tỉnh ', 'TP. ', 'TP.', 'TP '):
        if t.lower().startswith(dau.lower()):
            return t[len(dau):].strip()
    return t


def _xep(kho):
    """{khóa: [tên, đơn, hoàn, ...]} thành các dòng: đủ mẫu xếp theo tỷ lệ hoàn, ít đơn nằm sau, không xếp hạng."""
    ds = [dict(ten=t, don=n, hoan=h, it=n < IT, **them) for t, n, h, them in kho.values()]
    ds.sort(key=lambda r: (r['it'], 0 if r['it'] else -r['hoan'] / r['don'], -r['don'], r['ten']))
    return ds[:TOI_DA]


def _gom(ds, ten):
    kho = {}
    for r in ds:
        t = ten(r) or CHUA_RO
        g = kho.setdefault(bo_dau(t), [t, 0, 0, {'tien': 0}])
        g[1] += r['ban']
        if r['hoan']:
            g[2] += r['ban']
            g[3]['tien'] += r['total']
    return _xep(kho)


@route('GET', '/api/pos/hoan/bao_cao', quyen='bc_doanh_so')
def bao_cao(x):
    k = Ky(x, gom=True)
    s, b = k.cua('o.user_id')

    def lay(truoc=False):
        w, a = k.trong('o.closed_at', truoc)
        return f"o.status IN('Giao thành công','Hoàn hàng') AND {w}{s}", [*a, *b]
    w, a = lay()
    don = rows(x.db.execute(f"""SELECT o.id, o.total, o.cu, o.cua_hang, o.van_chuyen, o.address, c.area, d.tinh, {BAN} ban, {HOAN} hoan, {MOT_PHAN} phan, d.phi_vc, CASE WHEN {HOAN} THEN {LY_DO} ELSE '' END ly_do,
        COALESCE((SELECT name FROM users u WHERE u.id=o.user_id),'Chưa giao') nv, o.user_id {BANG} WHERE {w}""", a))
    ql = quyen.ds_quan_ly(x.db) if k.ai in (None, 'ql') and not getattr(x, 'tung_nguoi', False) else ()  # cấp quản lý gom một dòng, trừ khi phép soi gọi để tìm đúng người
    ve = [r for r in don if r['hoan']]
    ly_do = {}
    for r in ve:
        t = r['ly_do'] or 'Chưa ghi lý do'
        g = ly_do.setdefault(bo_dau(t), dict(ten=t, hoan=0, tien=0))
        g['hoan'] += r['ban']
        g['tien'] += r['total']

    # Sản phẩm: đếm theo đơn có món đó; đơn hoàn một phần thì chỉ món khách trả mới tính là hoàn
    ho = {r['id']: r for r in don}
    ma, bien = {}, {}
    for r in x.db.execute(f"""SELECT t.order_id, t.ma, COALESCE(NULLIF(p.ten,''),t.ma) ten, t.mau_sac, t.size, SUM(t.so_luong) mon, SUM(t.tra) tra {BANG}
            JOIN don_dong t ON t.order_id=o.id LEFT JOIN san_pham p ON p.ma=t.ma WHERE {w} AND {BAN} AND t.tang=0 GROUP BY t.order_id, t.ma, t.mau_sac, t.size""", a):
        mon = r['mon'] if ho[r['order_id']]['hoan'] else r['tra']
        for kho, khoa, them in ((ma, (r['ma'],), {}), (bien, (r['ma'], r['mau_sac'], r['size']), {'mau_sac': r['mau_sac'], 'size': r['size']})):
            g = kho.setdefault(khoa, [r['ten'], set(), set(), {'ma': r['ma'], **them, 'mon': 0}])
            g[1].add(r['order_id'])
            if mon:
                g[2].add(r['order_id'])
                g[3]['mon'] += mon
    san_pham, bien_the = (_xep({i: [g[0], len(g[1]), len(g[2]), g[3]] for i, g in kho.items()}) for kho in (ma, bien))
    w0, a0 = lay(True)
    truoc = x.db.execute(f'SELECT COUNT(*) don, COALESCE(SUM({HOAN}),0) hoan {BANG} WHERE {w0} AND {BAN}', a0).fetchone()
    return {'tu': k.tu, 'den': k.den, 'truoc': {'ky': k.truoc, **dict(truoc)}, 'it': IT,
            'tong': dict(don=sum(r['ban'] for r in don), hoan=sum(r['ban'] for r in ve), phan=sum(r['phan'] and r['ban'] for r in don), tien=sum(r['total'] for r in ve), phi=sum(r['phi_vc'] for r in ve) if x.co('xem_het') else 0, cu=sum(r['cu'] and r['ban'] for r in don)),
            'doi': dict(so=sum(not r['ban'] for r in ve), tien=sum(r['total'] for r in ve if not r['ban'])),
            'ly_do': sorted(ly_do.values(), key=lambda r: (-r['hoan'], r['ten'])), 'san_pham': san_pham, 'bien_the': bien_the, 'cua_hang': _gom(don, lambda r: r['cua_hang']),
            'van_chuyen': _gom(don, lambda r: r['van_chuyen']), 'tinh': _gom(don, lambda r: r['tinh'] or _tinh(r['address'], r['area'])), 'nhan_vien': _gom(don, lambda r: 'Quản lý' if r['user_id'] in ql else r['nv'])}
