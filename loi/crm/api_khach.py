"""API khách hàng và bảng tiến trình."""
import json

from . import api_anh, cho_hang, don_pos, du_an, hang, ho_so, khach_360, khach_cu, khach_so, khach_vang, mat_khach, nguon, quyen, rules
from .core import (NGOAI_LE, PIPELINE, XUNG_HO, Loi, bay_gio, chen, chuan_sdt, chuoi, cong_ngay, dk_tim, doc_int, doc_ngay,
                   hom_nay, nhat_ky, one, route, rows, sua)
from .doanh_so import CHUA_LEN, KHACH
from .quyen import MAN_KHACH

CONSENT = ('Chưa hỏi', 'Đồng ý', 'Từ chối')
# Ô có ở mọi dự án; ô riêng khai trong du_an.json, đọc qua ho_so.py
O_NGAN = ('area', 'age', 'source', 'campaign', 'ad_content', 'current_product', 'budget', 'lost_reason', 'consent_channel', 'consent_time', 'remaining', 'gioi_thieu')
O_DAI = ('wish', 'solution', 'concern', 'note')
TEN_O = {'name': 'Tên', 'phone': 'SĐT', 'xung_ho': 'Xưng hô', 'area': 'Khu vực', 'age': 'Tuổi', 'source': 'Nguồn', 'campaign': 'Chiến dịch',
         'ad_content': 'Nội dung quảng cáo', 'wish': 'Mong muốn',
         'current_product': 'Đang dùng', 'budget': 'Ngân sách',
         'solution': 'Giải pháp', 'concern': 'Băn khoăn', 'lost_reason': 'Lý do chưa mua', 'consent': 'Đồng ý chăm sóc',
         'consent_channel': 'Kênh', 'consent_time': 'Giờ liên hệ', 'remaining': 'Lượng còn', 'runout': 'Dự kiến hết', 'note': 'Ghi chú',
         'gioi_thieu': 'Người giới thiệu', 'anh': 'Ảnh đại diện', 'link_fb': 'Link Facebook', **ho_so.TEN}

TU_BANG = ' FROM customers c LEFT JOIN users u ON u.id=c.owner_id'


def _id(v, ten='Mã khách'):
    return doc_int(v, ten, 1)


def _loc(x):
    """Điều kiện lọc dùng chung cho danh sách và bảng: (điều kiện SQL, tham số). Sale luôn bị giới hạn ở khách của mình."""
    dk, ts = ['1=1'], []
    if not x.co('xem_het'):
        dk.append('c.owner_id=?')
        ts.append(x.user['id'])
    elif x.q.get('owner') == 'ql':
        s, ts = quyen.loc_quan_ly(x.db, 'c.owner_id')
        dk.append(s)
    elif x.q.get('owner'):
        o = doc_int(x.q['owner'], 'Nhân viên')
        dk.append('c.owner_id=?' if o else 'c.owner_id IS NULL')
        if o:
            ts.append(o)
    tim, t = dk_tim(x.q.get('q'), (khach_so.TIM_TEN,), ('c.phone',))
    dk.append(tim)
    ts += t
    return ' AND '.join(dk), ts


# ---------- Danh sách khách ----------
# Nhóm lọc nhanh: (khóa, tên, các trạng thái). Mỗi trạng thái nằm đúng một nhóm
NHOM_TT = (('moi', 'Mới', ('Data mới', 'Không nghe máy')),
           ('tu_van', 'Đang tư vấn', ('Đã liên hệ', 'Đã khai thác nhu cầu', 'Đã tư vấn giải pháp', 'Đang Follow')),
           ('giao', 'Chờ nhận hàng', ('Đã chốt đơn', 'Đang giao hàng')),
           ('mua', 'Đã mua', ('Giao hàng thành công', 'Đang CSKH', 'Đến kỳ Resale', 'Khách mua lại', 'Khách trung thành')),
           ('xu_ly', 'Cần xử lý', ('Khiếu nại', 'Hủy đơn', 'Hoàn hàng')),
           ('dung', 'Ngừng chăm', ('Không nhu cầu', 'Sai số', 'Từ chối liên hệ')))
# Cách xếp: (bảng nối thêm để xếp, thứ tự)
XEP = {'': ('', ''),
       'moi': ('', 'c.created DESC,'),
       'viec': ('', "COALESCE((SELECT MIN(due) FROM tasks t WHERE t.customer_id=c.id AND t.status='cho'),'9'),"),
       'gia_tri': (" LEFT JOIN(SELECT customer_id,SUM(total) tien FROM orders WHERE status='Giao thành công' GROUP BY customer_id) m"
                   " ON m.customer_id=c.id", 'COALESCE(m.tien,0) DESC,')}
# Cột của một dòng. Phần tính thêm chỉ chạy cho các khách của trang đang xem
COT_DS = f"""c.id,c.xung_ho,c.anh,c.name,c.phone,c.area,c.source,c.status,c.owner_id,u.name owner_name,c.dnc,c.consent,c.created,c.updated,c.trong_kho{ho_so.COT_O},
  (SELECT due FROM tasks t WHERE t.customer_id=c.id AND t.status='cho' ORDER BY t.due,t.id LIMIT 1) next_due,
  (SELECT title FROM tasks t WHERE t.customer_id=c.id AND t.status='cho' ORDER BY t.due,t.id LIMIT 1) next_title,
  EXISTS(SELECT 1 FROM tasks t WHERE t.customer_id=c.id AND t.status='tam_dung') tam_dung,
  (SELECT COUNT(*) FROM orders o WHERE o.customer_id=c.id AND o.status='Giao thành công' AND o.loai='Bán') so_don,
  (SELECT COALESCE(SUM(total),0) FROM orders o WHERE o.customer_id=c.id AND o.status='Giao thành công') gia_tri"""
# Khách để lại số mà chưa mua lần nào: mọi đơn đều chưa có món. Khách đã báo sai số, không nhu cầu thì thôi
DE_SO = (f"c.dnc=0 AND c.status NOT IN('Sai số','Không nhu cầu') AND c.id IN(SELECT o.customer_id FROM orders o WHERE o.hang='' AND {CHUA_LEN})"
         f" AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND NOT {CHUA_LEN})")  # o.hang='' viết riêng để máy dùng chỉ mục o_trong
LUC_DE_SO = '(SELECT MAX(o.created) FROM orders o WHERE o.customer_id=c.id)'
TOI_DA_CHON = 2000  # số khách chọn một lượt để giao


def _dem_khach(x, loc):
    """Danh sách chung đếm như Tổng khách, Khách mới (doanh_so.KHACH). Lọc theo người, theo việc thì chỉ khách đang chăm, như các ô đếm mở ra đó."""
    return KHACH if x.co('xem_het') and not x.q.get('owner') and not loc else 'c.trong_kho=0'


def loc_khach(x, ca_kho=False, loc=None):
    """Bộ lọc của danh sách khách, dùng cả khi xuất tệp: (điều kiện, tham số, các trạng thái được chọn hoặc None).
    ca_kho: lấy cả khách cũ chưa chăm. loc: đếm cho một lối lọc khác lối đang chọn."""
    loc = x.q.get('loc') if loc is None else loc
    dk, ts = _loc(x)
    if x.q.get('source'):
        dk += ' AND c.source=?'
        ts.append(x.q['source'])
    tu, den = (doc_ngay(x.q.get(k), ten, False) for k, ten in (('tu', 'Từ ngày'), ('den', 'Đến ngày')))  # ngày thêm khách
    if tu:
        dk += ' AND c.created>=?'
        ts.append(tu)
    if den:
        dk += ' AND c.created<?'
        ts.append(den + 'T99')
    o_dk, o_ts = ho_so.loc(x.q)
    dk = ' AND '.join([dk, *o_dk])
    ts += o_ts
    # Khách cũ chưa đem ra chăm chỉ hiện khi chọn mục đó (kho=1) hoặc khi tìm theo tên, số
    if ca_kho:
        pass
    elif x.q.get('kho') == '1':
        dk += ' AND c.trong_kho=1'
    elif not x.q.get('q') and loc not in ('de_so', 'su_co', 'tre_lien_he', 'tre_lau'):  # khách để lại số từ trước khi nối cũng phải lọc ra, giao được; đang có sự cố, trễ hẹn thì ô đếm tính mọi khách
        dk += f' AND {_dem_khach(x, loc)}'
    han = f"EXISTS(SELECT 1 FROM tasks WHERE customer_id=c.id AND status='cho' AND due{{}}? AND NOT ({rules.MOC_GOP}))"  # mốc dồn sắp gộp thì không tính, như ô đếm
    if loc == 'khong_lich':
        dk += ' AND ' + rules.CHUA_LICH
    elif loc == 'trong_lich':  # ba lối này mở từ ô "Khách đang rơi khỏi quy trình" và từ Kiểm số, điều kiện giữ đúng như nơi đếm
        dk += f' AND {rules.CHUA_LICH} AND c.owner_id IS NOT NULL'
    elif loc in ('tre_lien_he', 'tre_lau'):
        dk += f" AND EXISTS(SELECT 1 FROM tasks t WHERE t.customer_id=c.id AND t.status='cho' AND t.kind IN({khach_cu.LIEN_HE}) AND t.due<?)"
        ts.append(hom_nay() if loc == 'tre_lien_he' else cong_ngay(hom_nay(), -rules.TRE_LAU))
    elif loc == 'qua_han':
        dk += ' AND ' + han.format('<')
        ts += [hom_nay()] * 3
    elif loc == 'hom_nay':  # việc gần nhất rơi vào hôm nay
        dk += f" AND {han.format('=')} AND NOT {han.format('<')}"
        ts += [hom_nay()] * 6
    elif loc == 'de_so':
        dk += ' AND ' + DE_SO
    elif loc == 'su_co':
        dk += ' AND ' + rules.CO_SU_CO
    tt = None
    if x.q.get('nhom'):
        tt = next((ds for k, _, ds in NHOM_TT if k == x.q['nhom']), None)
        if tt is None:
            raise Loi('Nhóm trạng thái không hợp lệ')
    if x.q.get('status'):
        tt = [s for s in (tt or [x.q['status']]) if s == x.q['status']]
    return dk, ts, tt


def _trong_tt(tt):
    return '' if tt is None else f" AND c.status IN({','.join('?' * len(tt))})"


@route('GET', '/api/khach', quyen=MAN_KHACH)
def ds_khach(x):
    dk, ts, tt = loc_khach(x)
    if x.q.get('xep', '') not in XEP:
        raise Loi('Cách sắp xếp không hợp lệ')
    noi, xep = XEP[x.q.get('xep', '')]
    de_so = x.q.get('loc') == 'de_so'
    if de_so and not xep:
        xep = LUC_DE_SO + ' DESC,'
    trang = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6)
    moi_trang = doc_int(x.q.get('moi_trang') or 50, 'Số dòng', 1, 200)
    if x.q.get('q') or x.q.get('loc'):  # điều kiện tốn công: dò một lần, rồi đếm và lấy trang trên kết quả
        ts = [json.dumps([r[0] for r in x.db.execute(f'SELECT c.id FROM customers c WHERE {dk}', ts)])]
        dk = 'c.id IN(SELECT value FROM json_each(?))'
    dk_tt, ts_tt = dk + _trong_tt(tt), [*ts, *(tt or [])]
    kq = {}
    if x.q.get('dem'):  # đếm từng nhóm theo bộ lọc đang bật, tổng lấy luôn từ đây
        dk_k, ts_k, _ = loc_khach(x, True)
        kq['kho'] = x.db.execute(f'SELECT COUNT(*) FROM customers c WHERE {dk_k} AND c.trong_kho=1', ts_k).fetchone()[0]
        if don_pos.co():
            dk_d, ts_d, _ = loc_khach(x, True, 'de_so')
            kq['de_so'] = x.db.execute(f'SELECT COUNT(*) FROM customers c WHERE {dk_d}', ts_d).fetchone()[0]
        n = dict(x.db.execute(f'SELECT c.status,COUNT(*) FROM customers c WHERE {dk} GROUP BY c.status', ts).fetchall())
        kq['nhom'] = [{'khoa': k, 'ten': ten, 'status': ds, 'tong': sum(n.get(s, 0) for s in ds)} for k, ten, ds in NHOM_TT]
        kq['tt'] = n
        if x.co('xem_het'):  # người trùng tên: kèm số khách đang giữ để bộ lọc phân biệt được
            kq['nv'] = dict(x.db.execute("""SELECT owner_id,COUNT(*) FROM customers WHERE trong_kho=0 AND owner_id IN(SELECT id FROM users
                WHERE bo_dau(name) IN(SELECT bo_dau(name) FROM users GROUP BY 1 HAVING COUNT(*)>1)) GROUP BY owner_id""").fetchall())
        tong = sum(n.values())
        kq['tat_ca'] = x.db.execute(f'SELECT COUNT(*) FROM customers c WHERE {dk_k} AND {_dem_khach(x, '')}', ts_k).fetchone()[0] if x.q.get('kho') == '1' else tong
        kq['tong'] = tong if tt is None else sum(n.get(s, 0) for s in tt)
    else:
        kq['tong'] = x.db.execute(f'SELECT COUNT(*) FROM customers c WHERE {dk_tt}', ts_tt).fetchone()[0]
    chi_id = bool(x.q.get('chi_id'))
    if chi_id:  # chọn mọi khách đang lọc để giao
        if not x.co('khach_giao'):
            raise Loi('Bạn không có quyền giao khách', 403)
        trang, moi_trang = 1, TOI_DA_CHON
    ids = [r[0] for r in x.db.execute(f'SELECT c.id FROM customers c{noi} WHERE {dk_tt} ORDER BY {xep}c.updated DESC,c.id DESC LIMIT ? OFFSET ?',
                                      [*ts_tt, moi_trang, (trang - 1) * moi_trang])]
    if chi_id:
        return {**kq, 'ids': ids}
    d = {r['id']: ho_so.tach(r) for r in rows(x.db.execute(f"SELECT {COT_DS}{f',{LUC_DE_SO} de_so_luc' if de_so else ''}{TU_BANG} WHERE c.id IN({','.join('?' * len(ids))})", ids))}
    hoan = don_pos.ty_le(x.db, ids)
    return {**kq, 'ds': [{**d[i], 'ty_le_hoan': hoan.get(i)} for i in ids]}


@route('GET', '/api/bang', quyen='tien-trinh')
def bang(x):
    """Số khách và giá trị của mọi cột; thẻ thì chỉ trả phần đầu của các cột đang xem.
    tu, den: chỉ khách mới vào hoặc có cập nhật (dòng lịch sử) trong khoảng đó, mỗi cột kèm ngoai = số khách ngoài khoảng; trống = mọi ngày.
    q: owner, q, giai_doan (0 tư vấn, 1 đơn hàng, 2 chăm sóc, 3 ngoại lệ; trống = mọi cột), xep (viec|lau|moi), moi_trang.
    Tải thêm một cột: status + bo_qua, chỉ trả cột đó."""
    tat, mot, gd = PIPELINE + NGOAI_LE, x.q.get('status'), x.q.get('giai_doan')
    if mot and mot not in tat:
        raise Loi('Trạng thái không hợp lệ')
    if mot:
        tat = xem = [mot]
    else:
        rules.quet(x.db)
        xem = (PIPELINE[:5], PIPELINE[5:8], PIPELINE[8:], NGOAI_LE)[doc_int(gd, 'Giai đoạn', 0, 3)] if gd else tat
    # due rỗng (chưa có lịch) xuống cuối; vào cột = lần đổi trạng thái gần nhất, chưa đổi lần nào thì là ngày tạo
    vao = "COALESCE((SELECT MAX(a.created) FROM activities a WHERE a.customer_id=c.id AND a.type='trang_thai'),c.created)"
    xep = {'viec': "COALESCE((SELECT MIN(t.due) FROM tasks t WHERE t.customer_id=c.id AND t.status='cho'),'9999'),", 'lau': vao + ',', 'moi': ''}.get(x.q.get('xep') or 'viec')
    if xep is None:
        raise Loi('Cách xếp không hợp lệ')
    bo, moi = doc_int(x.q.get('bo_qua'), 'Vị trí'), doc_int(x.q.get('moi_trang') or 20, 'Số thẻ', 1, 200)
    # Giá trị: cột đang có đơn đi thì tính các đơn chưa giao xong, cột khác tính tiền khách đã mua
    don = "CASE WHEN c.status IN('Đã chốt đơn','Đang giao hàng') THEN o.status IN('Chờ giao','Đang giao') ELSE o.status='Giao thành công' END"
    dk, ts = _loc(x)
    dk += ' AND c.trong_kho=0'
    hoi = ','.join('?' * len(tat))
    het = None
    if x.q.get('tu') or x.q.get('den'):
        tu, den = doc_ngay(x.q.get('tu'), 'Từ ngày'), doc_ngay(x.q.get('den'), 'Đến ngày')
        if tu > den:
            raise Loi('Từ ngày phải trước đến ngày')
        if not mot:
            het = dict(x.db.execute(f'SELECT c.status,COUNT(*) FROM customers c WHERE {dk} GROUP BY c.status', ts).fetchall())
        # Khoảng ngắn: tìm theo ngày rồi ra khách. Khoảng dài gần như trúng hết: dò từng khách, gặp một dòng là dừng, nhanh hơn
        ngay = ("(c.created>=? AND c.created<? OR EXISTS(SELECT 1 FROM activities a WHERE a.customer_id=c.id AND a.created>=? AND a.created<?))" if cong_ngay(tu, 92) < den else
                "c.id IN(SELECT id FROM customers WHERE created>=? AND created<? UNION ALL SELECT customer_id FROM activities WHERE created>=? AND created<?)")
        # Dò một lần, các câu dưới dùng lại kết quả
        ids = [r[0] for r in x.db.execute(f'SELECT c.id FROM customers c WHERE {dk} AND c.status IN({hoi}) AND {ngay}', [*ts, *tat, *[tu, cong_ngay(den, 1)] * 2])]
        dk, ts = 'c.id IN(SELECT value FROM json_each(?))', [json.dumps(ids)]
    dem = {r[0]: r[1] for r in x.db.execute(f'SELECT c.status,COUNT(*) FROM customers c WHERE {dk} AND c.status IN({hoi}) GROUP BY c.status', [*ts, *tat])}
    tien = {r[0]: r[1] for r in x.db.execute(f"""SELECT c.status,SUM(o.total) FROM orders o JOIN customers c ON c.id=o.customer_id
        WHERE {dk} AND c.status IN({hoi}) AND {don} GROUP BY c.status""", [*ts, *tat])}
    cot = {s: {'status': s, 'tong': dem.get(s, 0), 'gia_tri': tien.get(s, 0), 'ds': [], **({} if het is None else {'ngoai': het.get(s, 0) - dem.get(s, 0)})} for s in tat}
    for d in rows(x.db.execute(f"""WITH k AS (SELECT c.id,ROW_NUMBER() OVER(PARTITION BY c.status ORDER BY {xep}c.updated DESC,c.id DESC) stt
            FROM customers c WHERE {dk} AND c.status IN({','.join('?' * len(xem))}))
          SELECT c.id,c.name,c.xung_ho,c.anh,c.phone,c.status,c.dnc,c.lost_reason,c.owner_id,u.name owner_name,v.due next_due,v.title next_title,{vao} vao_cot,
            (SELECT COUNT(*) FROM orders o WHERE o.customer_id=c.id AND o.status='Giao thành công' AND o.loai='Bán') so_don,
            (SELECT COALESCE(SUM(o.total),0) FROM orders o WHERE o.customer_id=c.id AND {don}) gia_tri
          FROM k JOIN customers c ON c.id=k.id LEFT JOIN users u ON u.id=c.owner_id
            LEFT JOIN tasks v ON v.id=(SELECT t.id FROM tasks t WHERE t.customer_id=c.id AND t.status='cho' ORDER BY t.due,t.id LIMIT 1)
          WHERE k.stt>? AND k.stt<=? ORDER BY k.stt""", [*ts, *xem, bo, bo + moi])):
        cot[d['status']]['ds'].append(d)
    if mot:
        return {'cot': list(cot.values())}
    # Mỗi cột bao nhiêu khách đang trễ việc, đếm trên mọi khách chứ không riêng các thẻ đã trả
    tre = {r[0]: r[1] for r in x.db.execute(f"""SELECT c.status,COUNT(*) FROM customers c WHERE {dk}
        AND c.id IN(SELECT customer_id FROM tasks WHERE status='cho' AND due<?) GROUP BY c.status""", [*ts, hom_nay()])}
    return {'cot': list(cot.values()), 'tre': tre}


LS_DAU = 20  # số dòng lịch sử trả kèm hồ sơ
LS_LOAI = ('lien_he', 'ghi_chu', 'don', 'trang_thai', 'su_co', 'he_thong')


def _lich_su(db, cid, lay, bo=0, loai=()):
    dk = f" AND a.type IN({','.join('?' * len(loai))})" if loai else ''
    return rows(db.execute(f"""SELECT a.*,u.name user_name FROM activities a LEFT JOIN users u ON u.id=a.user_id
        WHERE a.customer_id=?{dk} ORDER BY a.created DESC,a.id DESC LIMIT ? OFFSET ?""", (cid, *loai, lay, bo)))


@route('GET', '/api/khach/lich_su', quyen=MAN_KHACH)
def lich_su(x):
    """Lịch sử của một khách theo trang. loai = 'lien_he,ghi_chu' để lọc, trống = tất cả."""
    cid = rules.lay_khach(x.db, _id(x.q.get('id')), x.user)['id']
    loai = tuple(k for k in (x.q.get('loai') or '').split(',') if k)
    if any(k not in LS_LOAI for k in loai):
        raise Loi('Loại lịch sử không hợp lệ')
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or LS_DAU, 'Số dòng', 1, 100)
    dk = f" AND type IN({','.join('?' * len(loai))})" if loai else ''
    return {'ds': _lich_su(x.db, cid, moi, (trang - 1) * moi, loai),
            'tong': x.db.execute(f'SELECT COUNT(*) FROM activities WHERE customer_id=?{dk}', (cid, *loai)).fetchone()[0]}


@route('GET', '/api/khach/xem', quyen=MAN_KHACH)
def xem(x):
    c = rules.lay_khach(x.db, _id(x.q.get('id')), x.user)
    cid = c['id']
    chan, can = rules.ly_do_chan_ban(x.db, c), rules.tam_dung_ban(c)  # cần ô ở dạng lưu, gọi trước ho_so.giai
    if x.co('xem_het') and x.user['id'] != c['owner_id']:
        nhat_ky(x.db, x.user['id'], 'Xem hồ sơ', c['name'], cid)
    mua = one(x.db.execute("""SELECT COALESCE(SUM(loai='Bán'),0) so_lan, COALESCE(SUM(total),0) tong, COALESCE(MAX(delivered),'') gan_nhat FROM orders
        WHERE customer_id=? AND status='Giao thành công'""", (cid,)))
    o = one(x.db.execute('SELECT name FROM users WHERE id=?', (c['owner_id'],)))
    c['owner_name'] = o['name'] if o else None
    don = rows(x.db.execute("""SELECT o.*,c.name,u.name user_name,a.created cham_luc FROM orders o JOIN customers c ON c.id=o.customer_id
            LEFT JOIN users u ON u.id=o.user_id LEFT JOIN activities a ON a.id=o.cham_id AND a.nhom IN('A','B','C') WHERE o.customer_id=? ORDER BY o.id DESC""", (cid,)))
    hang.kem_dong(x.db, don)
    don_pos.kem(x.db, don, x.co('xem_het'))
    nguon.kem(x.db, don)
    return {
        'khach': ho_so.giai(c), 'ty_le_hoan': don_pos.ty_le(x.db, [cid]).get(cid),
        # Chỉ phần mới nhất; xem tiếp bằng /api/khach/lich_su
        'lich_su': _lich_su(x.db, cid, LS_DAU), 'lich_su_tong': x.db.execute('SELECT COUNT(*) FROM activities WHERE customer_id=?', (cid,)).fetchone()[0],
        'lien_he_cuoi': next(iter(_lich_su(x.db, cid, 1, loai=('lien_he',))), None),
        'viec': [ho_so.tach(d) for d in rows(x.db.execute(f"""SELECT t.*,c.name,c.phone,c.xung_ho,c.status c_status,c.dnc,
            c.wish,c.solution,c.current_product,c.consent,c.consent_channel,c.consent_time,u.name owner_name{ho_so.COT_O}
            FROM tasks t JOIN customers c ON c.id=t.customer_id LEFT JOIN users u ON u.id=t.owner_id
            WHERE t.customer_id=? AND t.status IN('cho','tam_dung') ORDER BY t.due,t.gio='',t.gio,t.id""", (cid,)))],
        'don': don, 'cho_hang': cho_hang.cua_khach(x.db, cid),
        'su_co': rows(x.db.execute("""SELECT i.*,c.name,c.phone,u.name user_name,a.name assignee_name FROM incidents i
            JOIN customers c ON c.id=i.customer_id LEFT JOIN users u ON u.id=i.user_id LEFT JOIN users a ON a.id=i.assignee_id
            WHERE i.customer_id=? ORDER BY i.id DESC""", (cid,))),
        'mua': mua, 'tam_dung_ban': can, 'chan_ban': chan, 'goi_y': khach_vang.cua_khach(x.db, c) if du_an.D['ket_noi'] else None,
        'hoi': khach_360.hoi_moi(x, c), 'giu_chat': nguon.giu_chat()}  # giu_chat: số ngày giữ hội thoại Page, để hộp xóa khách nói rõ


def _doc_ho_so(b, cu=False):
    """Chỉ lấy các cột hồ sơ được phép sửa, và chỉ cột có gửi lên. cu: giá trị đang có, không báo lỗi ở ô riêng của dự án."""
    d = {k: chuoi(b[k], 300) for k in O_NGAN if k in b}
    d.update({k: chuoi(b[k]) for k in O_DAI if k in b})
    if 'name' in b:
        d['name'] = chuoi(b['name'], 120)
        if not d['name']:
            raise Loi('Nhập tên khách')
    if 'phone' in b:
        d['phone'] = chuan_sdt(b['phone'])
        if not d['phone']:
            raise Loi('Số điện thoại chưa đúng')
    if 'xung_ho' in b:
        if b['xung_ho'] not in XUNG_HO:
            raise Loi('Chọn xưng hô')
        d['xung_ho'] = b['xung_ho']
    if 'anh' in b:
        d['anh'] = api_anh.ma_hop_le(b['anh'])
    if 'link_fb' in b:
        d['link_fb'] = ho_so.link_fb(b['link_fb'])
    if 'consent' in b:
        if b['consent'] not in CONSENT:
            raise Loi('Chọn khách có đồng ý nhận chăm sóc hay không')
        d['consent'] = b['consent']
    d.update(ho_so.doc_het(b, cu))
    if 'runout' in b:
        d['runout'] = doc_ngay(b['runout'], 'Ngày dự kiến hết sản phẩm', False)
    return d


def _kiem_so(x, phone, cid=0):
    """Số trùng hoặc số từng từ chối thì không cho thêm. Sale không thấy tên khách của người khác."""
    t = one(x.db.execute(f'SELECT c.name,c.owner_id,u.name owner_name{TU_BANG} WHERE c.phone=? AND c.id<>?', (phone, cid)))
    if t:
        ai = f"do {t['owner_name']} phụ trách" if t['owner_name'] else 'chưa giao cho ai'
        raise Loi(f"Số này đã có: {t['name']}, {ai}" if x.co('xem_het') or t['owner_id'] == x.user['id'] else f'Số này đã có trong phần mềm, {ai}')
    if x.db.execute('SELECT 1 FROM chan_so WHERE phone=?', (phone,)).fetchone():
        raise Loi('Khách dùng số này đã từ chối liên hệ, không thêm lại')


def _mo_ta(c, d):
    """Nhật ký sửa: ô riêng của dự án ghi bằng chữ người dùng thấy, không ghi mã."""
    def chu(x):
        return {k: ho_so.chu(ho_so.O[k], x[k]) if k in ho_so.O else x[k] for k in d}
    cu, moi = chu(c), chu(d)
    if 'anh' in d:
        cu['anh'], moi['anh'] = 'ảnh cũ' if c['anh'] else '', 'ảnh mới' if d['anh'] else ''
    return rules.mo_ta_doi(cu, moi, TEN_O)


def _sua_khach(x, c, d, goc=None):
    """Sửa hồ sơ. goc = giá trị người dùng nhìn thấy lúc mở form; ô nào đã bị người khác đổi trong lúc đó thì báo, không ghi đè."""
    db, uid, mat = x.db, x.user['id'], d.get('lost_reason')
    if c['dnc'] and d.get('consent', 'Từ chối') != 'Từ chối':
        raise Loi('Khách đã từ chối liên hệ. Quản lý mở lại bằng cách đổi trạng thái và ghi lý do')
    goc = _doc_ho_so(goc, True) if isinstance(goc, dict) else {}
    if goc:
        d = {k: v for k, v in d.items() if k not in goc or v != goc[k]}
        cu = {**c, **ho_so.doc_het(ho_so.giai({k: c[k] for k in ho_so.O}), True)}  # hồ sơ cũ có thể lưu các lựa chọn khác thứ tự
        lech = [TEN_O.get(k, k) for k in d if k in goc and goc[k] != cu[k] and d[k] != cu[k]]
        if lech:
            raise Loi('Có người vừa sửa hồ sơ này: ' + ', '.join(lech) + '. Mở lại hồ sơ để xem bản mới rồi sửa tiếp', 409)
    d = {k: v for k, v in d.items() if v != c[k]}
    if d.get('phone'):
        if c['dnc'] and not x.co('khach_mo_lai'):
            raise Loi('Khách đã từ chối liên hệ, chỉ quản lý được đổi số điện thoại', 403)
        _kiem_so(x, d['phone'], c['id'])
        rules.ghi(db, c['id'], uid, 'he_thong', f"Đổi số điện thoại {c['phone']} → {d['phone']}")
        if c['dnc']:  # khách đã từ chối: số mới cũng phải bị chặn
            db.execute('INSERT OR IGNORE INTO chan_so(phone,created) VALUES(?,?)', (d['phone'], bay_gio()))
    truoc, tu_choi = rules.tam_dung_ban(c), d.get('consent') == 'Từ chối' and not c['dnc']
    if tu_choi:
        del d['consent']
    elif 'lost_reason' in d and c['status'] in mat_khach.DONG:  # khách đã đóng: đổi được lý do, không xóa được
        mat_khach.doc(d['lost_reason'])
    if d:
        d = {k: v for k, v in du_an.luat().kiem_ho_so(db, c, d).items() if v != c[k]}
    if d:
        nhat_ky(db, uid, 'Sửa hồ sơ', _mo_ta(c, d), c['id'])
        sua(db, 'customers', c['id'], {**d, **({'dong_ghi': ''} if 'lost_reason' in d else {}), 'updated': bay_gio()})  # chữ ghi thêm chỉ đi với lý do cũ
        c.update(d)
    rules.doi_tam_dung(db, c, truoc, uid)
    if 'runout' in d:
        rules.viec_runout(db, c, d['runout'])
        rules.giu_lich(db, c, 'Quyết định bước tiếp với khách')
    if tu_choi:
        rules.chan_lien_he(db, c, uid, 'Khách không đồng ý nhận chăm sóc', mat, x.body.get('lost_note'))


@route('POST', '/api/khach/luu', quyen=(*MAN_KHACH, 'don_tao'))
def luu(x):
    b, uid = x.body, x.user['id']
    d = _doc_ho_so(b)
    chu = doc_int(b.get('owner_id'), 'Nhân viên phụ trách') or None
    if b.get('id'):
        c = rules.lay_khach(x.db, _id(b['id']), x.user)
        doi_chu = 'owner_id' in b and chu != c['owner_id']
        if doi_chu and not x.co('khach_giao'):
            raise Loi('Chỉ quản lý được đổi người phụ trách', 403)
        _sua_khach(x, c, d, b.get('goc'))
        if doi_chu:
            rules.giao_khach(x.db, c, chu, uid)
        return {'id': c['id']}
    if not d.get('name') or not d.get('phone'):
        raise Loi('Nhập tên và số điện thoại khách')
    _kiem_so(x, d['phone'])
    if not x.co('khach_giao'):
        chu = uid
    elif chu and not x.db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (chu,)).fetchone():
        raise Loi('Chọn nhân viên phụ trách')
    tu_choi = d.pop('consent', None) if d.get('consent') == 'Từ chối' else None
    nay = bay_gio()
    cid = chen(x.db, 'customers', {**du_an.luat().kiem_ho_so(x.db, None, d), 'owner_id': chu, 'created': nay, 'updated': nay})
    c = rules.lay_khach(x.db, cid)
    rules.khoi_tao_khach(x.db, c, uid)
    if d.get('runout'):
        rules.viec_runout(x.db, c, d['runout'])
    if tu_choi:
        rules.chan_lien_he(x.db, c, uid, 'Khách không đồng ý nhận chăm sóc', d.get('lost_reason'), b.get('lost_note'))
    return {'id': cid}


@route('POST', '/api/khach/trang_thai', quyen=MAN_KHACH)
def trang_thai(x):
    c = rules.lay_khach(x.db, _id(x.body.get('id')), x.user)
    rules.doi_trang_thai(x.db, c, chuoi(x.body.get('status')), x.user, chuoi(x.body.get('ly_do'), 500), x.body.get('lost_reason'), x.body.get('lost_note'))
    return {'ok': True}


@route('POST', '/api/khach/ghi_nhan', quyen=MAN_KHACH)
def ghi_nhan(x):
    d = {**x.body, 'customer_id': _id(x.body.get('customer_id'))}
    if d.get('task_id'):
        d['task_id'] = _id(d['task_id'], 'Mã việc')
    # Thông tin hỏi được trong cuộc gọi (kênh và giờ đồng ý chăm sóc, lượng còn...) lưu luôn vào hồ sơ
    hs = _doc_ho_so({k: d[k] for k in ('consent', 'consent_channel', 'consent_time', 'concern', 'remaining', 'runout', 'solution') if k in d})
    if hs.get('consent') == 'Từ chối':
        raise Loi('Chọn kết quả "Từ chối liên hệ" để dừng chăm sóc')
    if hs:
        c = rules.lay_khach(x.db, d['customer_id'], x.user)
        if not c['dnc']:
            _sua_khach(x, c, hs)
    rules.ghi_ket_qua(x.db, x.user, d)
    return {'ok': True}


@route('POST', '/api/khach/ghi_chu', quyen=MAN_KHACH)
def ghi_chu(x):
    c = rules.lay_khach(x.db, _id(x.body.get('id')), x.user)
    note = chuoi(x.body.get('note'))
    if not note:
        raise Loi('Nhập nội dung ghi chú')
    rules.ghi(x.db, c['id'], x.user['id'], 'ghi_chu', note)
    sua(x.db, 'customers', c['id'], dict(updated=bay_gio()))
    return {'ok': True}


@route('POST', '/api/khach/giao', quyen='khach_giao')
def giao(x):
    ids, chia = x.body.get('ids'), x.body.get('chia_deu')
    if not isinstance(ids, list) or not ids:
        raise Loi('Chọn khách cần giao')
    if chia is not None and not isinstance(chia, list):
        raise Loi('Chọn nhân viên phụ trách')
    nguoi = list(dict.fromkeys(_id(i, 'Nhân viên') for i in (chia or [x.body.get('owner_id') or 0]) if i))
    if not nguoi:
        raise Loi('Chọn nhân viên phụ trách')
    ids = list(dict.fromkeys(_id(i) for i in ids))
    if len(ids) > TOI_DA_CHON:
        raise Loi(f'Mỗi lần giao tối đa {TOI_DA_CHON:,} khách'.replace(',', '.'))
    ks = {}
    for i in range(0, len(ids), 500):
        nhom = ids[i:i + 500]
        ks.update((c['id'], c) for c in rows(x.db.execute(f"SELECT * FROM customers WHERE id IN({','.join('?' * len(nhom))})", nhom)))
    if len(ks) < len(ids):
        raise Loi('Có khách vừa bị xóa. Tải lại danh sách rồi chọn lại', 404)
    dem = {n: x.db.execute('SELECT COUNT(*) FROM customers WHERE owner_id=? AND dnc=0 AND trong_kho=0', (n,)).fetchone()[0] for n in nguoi}
    for c in ks.values():  # khách đang đem chia thì không tính là khách sẵn có, nếu không người giữ chúng sẽ bị dồn hết sang người khác
        if c['owner_id'] in dem and not c['dnc'] and not c['trong_kho']:
            dem[c['owner_id']] -= 1
    doi, nhan = 0, dict.fromkeys(nguoi, 0)
    for cid in ids:
        ai, c = min(nguoi, key=lambda n: (dem[n], nhan[n])), ks[cid]  # người đang ít khách nhất nhận trước
        dem[ai] += not c['dnc']
        nhan[ai] += 1
        doi += c['owner_id'] != ai
        rules.giao_khach(x.db, c, ai, x.user['id'])
    return {'so': len(ids), 'doi': doi}


@route('POST', '/api/khach/xoa', quyen='khach_xoa')
def xoa(x):
    c = rules.lay_khach(x.db, _id(x.body.get('id')), x.user)
    cid = c['id']
    if x.db.execute('SELECT 1 FROM orders WHERE customer_id=?', (cid,)).fetchone():
        raise Loi('Khách đã có đơn hàng nên không xóa được')
    for b in ('activities', 'tasks', 'incidents', 'chia_khach', 'cho_hang'):
        x.db.execute(f'DELETE FROM {b} WHERE customer_id=?', (cid,))
    x.db.execute('DELETE FROM xin_giam WHERE customer_id=?', (cid,))
    x.db.execute('DELETE FROM ban_giao_muc WHERE customer_id=?', (cid,))
    # Bản lưu để hoàn tác đơn đã xóa có tên, số, địa chỉ khách: đi theo khách
    x.db.execute("DELETE FROM settings WHERE key LIKE 'don_xoa_%' AND json_extract(value,'$.don.customer_id')=?", (cid,))
    x.db.execute('DELETE FROM customers WHERE id=?', (cid,))
    # Nhật ký cũ giữ việc gì, ai làm, lúc nào; tên và số của khách thì thay bằng mã khách
    ma, so = f'khách số {cid}', f"số đuôi {c['phone'][-3:]}"
    x.db.execute("UPDATE nhat_ky SET chi_tiet=replace(replace(chi_tiet,?,?),?,?) WHERE customer_id=? AND chi_tiet<>''", (c['phone'], so, c['name'], ma, cid))
    nhat_ky(x.db, x.user['id'], 'Xóa khách', f'{ma[0].upper()}{ma[1:]}, {so}')
    return {'ok': True}
