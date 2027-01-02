"""Số của dự án cho màn Tổng quan 360 ở Trung tâm (GET /noi-bo/toan-canh), xem GIAO-KEO.md mục 5. Chỉ đọc, không danh tính khách.

Tiền, số đơn, đã giao, đã thu lấy từ so_ngay nên luôn khớp các màn khác. Phần chưa có nguồn thì None, không trả 0.
Không số nào gồm khách mẫu (luat.bo_mau). Dự án mới chỉ có khách mẫu thì số bán hàng, khách, tồn là None.
Tỷ lệ quay lại (don_dem, don_cu, tien_cu) đếm đúng các đơn đã tính vào doanh số. Riêng kỳ có doanh số lấy từ bảng ngoài thì đếm trên mọi đơn CRM có, nên don_dem không bằng số đơn của kỳ."""
from . import don_pos, du_an, quyen, rules
from .core import bo_dau, cong_ngay, hom_nay, nho
from .doanh_so import CHO_XN, CON_HIEU_LUC, DON, DON_DAU, HONG, KHACH, LA_CHO_RIENG, MUA, nhap
from .luat import bo_mau, chi_mau

NGU = 90  # đã mua mà quá từng này ngày chưa mua lại
SO_NGUOI = ('tien', 'don', 'tien_truoc', 'lai', 'khach', 'lien_he', 'viec_nay', 'qua_han', 'sap', 'xong')
CO_VIEC = ('tien', 'don', 'tien_truoc', 'viec_nay', 'qua_han', 'sap', 'xong')  # người đã khóa còn một trong các số này thì vẫn hiện
BAN = f"o.loai='Bán' AND o.{CON_HIEU_LUC} AND NOT {nhap()}" + (f' AND NOT {CHO_XN}' if LA_CHO_RIENG else '')  # một lần mua, kể cả đơn cũ


def co_cot(db, bang, cot):
    return any(r[1] == cot for r in db.execute(f'PRAGMA table_info({bang})'))


def khach_cu(db):
    """Điều kiện: đơn o là của khách đã có đơn trước đó, trong bảng đơn hoặc trong danh sách khách cũ dự án mang sang."""
    them = " OR EXISTS(SELECT 1 FROM customers k WHERE k.id=o.customer_id AND k.mua_dau<>'' AND substr(k.mua_dau,1,10)<substr(o.created,1,10))" if co_cot(db, 'customers', 'mua_dau') else ''
    return f"(o.loai='Bán' AND (o.id<>{DON_DAU}{them}))"


def _ky(db, luat, tu, den):
    so = luat.so_ngay(db, tu, den)
    tong = lambda k: sum(n[k] for n in so['ngay'].values())  # noqa: E731
    k, t = (tu, cong_ngay(den, 1)), bo_mau(db)
    d = dict(don=tong('don_moi'), tien=tong('doanh_so'), da_giao=tong('tien_giao'), da_thu=tong('tien_thu'))
    d.update(dict.fromkeys(('hoan', 'tien_hoan', 'huy', 'tien_huy'), 0))
    for r in db.execute(f"SELECT o.status, SUM(o.loai='Bán') so, SUM(o.total) tien FROM orders o WHERE {HONG} AND {t} AND o.closed_at>=? AND o.closed_at<? GROUP BY 1", k):
        ten = 'huy' if r['status'] == 'Hủy đơn' else 'hoan'
        d[ten], d['tien_' + ten] = r['so'], r['tien']
    d['giam'] = db.execute(f'SELECT COALESCE(SUM(o.discount),0) FROM orders o WHERE {DON} AND {t} AND o.created>=? AND o.created<?', k).fetchone()[0]
    if so.get('tu_nguon') and 'CRM' not in so['tu_nguon']:  # doanh số cả kỳ lấy từ bảng ngoài, bảng đó không ghi tiền giảm
        d['giam'] = None
    if 'Bảng Doanh số' in (so.get('tu_nguon') or ''):  # những ngày ở bảng cũ không biết đơn nào đã giao, thu hay hoàn: cộng phần còn lại sẽ thành số thiếu
        d.update(dict.fromkeys(('da_giao', 'da_thu', 'hoan', 'tien_hoan', 'huy', 'tien_huy')))
    elif _pos(db):  # POS Cake không báo lúc thu tiền
        d['da_thu'] = None
    d['phi_vc'] = (db.execute(f'SELECT SUM(p.phi_vc) FROM orders o JOIN don_pos p ON p.order_id=o.id WHERE {t} AND o.created>=? AND o.created<? AND p.phi_vc>0', k).fetchone()[0]
                   if don_pos.co() else None)
    mua = BAN if 'Bảng Doanh số' in (so.get('tu_nguon') or '') else MUA
    r = db.execute(f"""SELECT COUNT(*), COUNT(DISTINCT kh), COALESCE(SUM(cu),0), COALESCE(SUM(cu*total),0)
        FROM (SELECT o.customer_id kh, o.total, {khach_cu(db)} cu FROM orders o WHERE {mua} AND {t} AND o.created>=? AND o.created<?)""", k).fetchone()
    d.update(don_dem=r[0], khach_mua=r[1], don_cu=r[2], tien_cu=r[3])
    qc = luat.quang_cao(db, tu, den)
    if so.get('chi_mau'):
        d = dict.fromkeys(d)
    d.update(ads=qc['ads'], hoa_hong=qc['hoa_hong'])
    return d, qc['nguon']


def _nguoi(db, luat, ky, truoc):
    """(danh sách người, phần chưa gán). Tiền của người cộng chưa gán luôn bằng doanh số của kỳ."""
    k, nay, t = (ky[0], cong_ngay(ky[1], 1)), hom_nay(), bo_mau(db, 'customer_id')
    us = {r['id']: r for r in db.execute('SELECT id,name,role,active,mau FROM users')}
    ql, ds, chua = quyen.ds_quan_ly(db), {}, dict(don=0, tien=0, viec=0)  # ql: cấp quản lý, bảng xếp hạng sale bỏ qua

    def cua(i, ten=''):
        return ds.setdefault(i or bo_dau(ten), dict(id=i, ten=us[i]['name'] if i else ten, ql=i in ql, khach_moi=0, **({'mau': 1} if i and us[i]['mau'] else {}), **dict.fromkeys(SO_NGUOI, 0)))
    for r in luat.ban_theo_nguoi(db, *ky):
        i = r['id'] if r['id'] in us else None
        d = cua(i, r['ten']) if i or r['ten'] else chua
        for c in ('don', 'tien') if d is chua else ('don', 'tien', 'lai'):
            d[c] += r[c] or 0
    for r in luat.ban_theo_nguoi(db, *truoc):
        i = r['id'] if r['id'] in us else None
        if i or r['ten']:
            cua(i, r['ten'])['tien_truoc'] += r['tien'] or 0

    def cong(lenh, *a):
        for r in db.execute(lenh, a):
            if r['ai'] in us:
                cua(r['ai']).update({c: r[c] for c in r.keys() if c != 'ai'})
    for r in db.execute(f"SELECT owner_id ai, SUM(due=?) viec_nay, SUM(due<?) qua_han, SUM(due>?) sap FROM tasks WHERE status='cho' AND NOT ({rules.MOC_GOP}) AND {t} GROUP BY 1", (nay,) * 5):
        so = {c: r[c] for c in ('viec_nay', 'qua_han', 'sap')}
        if r['ai'] in us:
            cua(r['ai']).update(so)
        else:
            chua['viec'] += sum(so.values())
    cong('SELECT owner_id ai, COUNT(*) khach FROM customers WHERE owner_id IS NOT NULL AND trong_kho=0 AND mau=0 GROUP BY 1')
    # khach: đang giữ lúc này. khach_moi: tạo trong kỳ, cùng cách đếm với so_ngay
    cong(f'SELECT c.owner_id ai, COUNT(*) khach_moi FROM customers c WHERE c.owner_id IS NOT NULL AND c.mau=0 AND {KHACH} AND c.created>=? AND c.created<? GROUP BY 1', *k)
    cong(f"SELECT user_id ai, COUNT(*) lien_he FROM activities WHERE type='lien_he' AND {t} AND created>=? AND created<? GROUP BY 1", *k)
    cong(f"SELECT owner_id ai, COUNT(*) xong FROM tasks WHERE +status='xong' AND {t} AND done_at>=? AND done_at<? GROUP BY 1", *k)
    for i, u in us.items():
        if u['active'] and not u['mau'] and quyen.la_sale(db, u['role']):
            cua(i)
    # Người mẫu chỉ còn khi đang đứng tên việc, đơn thật, và mang dấu mau để Trung tâm không đưa lên bảng vinh danh
    giu = [d for d in ds.values() if not d['id'] or (us[d['id']]['active'] and not us[d['id']]['mau'] and quyen.la_sale(db, us[d['id']]['role']))
           or any(d[c] for c in (SO_NGUOI if us[d['id']]['active'] else CO_VIEC))]
    return sorted(giu, key=lambda d: (-d['tien'], -d['tien_truoc'], d['ten'])), chua


def _khach(db):
    """Đã mua = có đơn Bán giao thành công, gồm đơn cũ. Dự án giữ sẵn số gộp (danh sách khách cũ không có trong bảng đơn) thì lấy số lớn hơn."""
    mua = f"""WITH m AS (SELECT o.customer_id kh, COUNT(*) n, substr(MAX(CASE WHEN o.closed_at<>'' THEN o.closed_at WHEN o.delivered<>'' THEN o.delivered ELSE o.created END),1,10) cuoi
        FROM orders o WHERE o.loai='Bán' AND o.status='Giao thành công' AND {bo_mau(db)} GROUP BY 1)"""
    if co_cot(db, 'customers', 'so_don_mua'):
        mua += """, g AS MATERIALIZED (SELECT MAX(COALESCE(m.n,0),c.so_don_mua) n, MAX(COALESCE(m.cuoi,''),substr(c.mua_cuoi,1,10)) cuoi FROM customers c LEFT JOIN m ON m.kh=c.id WHERE c.mau=0)"""
    else:
        mua += ', g AS (SELECT n, cuoi FROM m)'
    r = db.execute(f"""{mua} SELECT COALESCE(SUM(n>0),0) da_mua, COALESCE(SUM(n>1),0) mua_lai, COALESCE(SUM(n>0 AND cuoi<>'' AND cuoi<?),0) ngu,
        (SELECT COUNT(*) FROM customers WHERE mau=0) tong, (SELECT COUNT(*) FROM customers WHERE owner_id IS NULL AND trong_kho=0 AND mau=0) chua_giao FROM g""", (cong_ngay(hom_nay(), -NGU),)).fetchone()
    return dict(r)


def _ton(db):
    from .don_so import CHO_CK, CHUA_THU  # muộn để khỏi vòng
    t = bo_mau(db)
    don = {r['status']: dict(so=r['so'], tien=r['tien']) for r in db.execute(
        f"SELECT o.status, COUNT(*) so, SUM(o.total) tien FROM orders o WHERE o.status IN('Chờ giao','Đang giao') AND {t} AND NOT {nhap()} GROUP BY 1")}
    khong = dict(so=0, tien=0)
    return dict(cho_giao=don.get('Chờ giao', khong), dang_giao=don.get('Đang giao', khong),
                chua_thu=dict(db.execute(f'SELECT COUNT(*) so, COALESCE(SUM(o.total),0) tien FROM orders o WHERE {CHUA_THU} AND {t}').fetchone()),
                **({'cho_ck': dict(db.execute(f'SELECT COUNT(*) so, COALESCE(SUM(o.total),0) tien FROM orders o WHERE {CHO_CK} AND {t}').fetchone())} if LA_CHO_RIENG else {}),
                su_co=db.execute(f"SELECT COUNT(*) FROM incidents WHERE status='Đang xử lý' AND {bo_mau(db, 'customer_id')}").fetchone()[0])


def _pos(db):
    """Lượt lấy đơn gần nhất chạy trọn vẹn, và lỗi đang có. Chưa nối thì None."""
    from .nguon import cau_hinh, pancake as pc
    ch = cau_hinh(db, pc.NGUON) if don_pos.co() else {}
    if not ch.get('bat'):
        return None
    luc = db.execute("SELECT MAX(xong) FROM nguon_chay WHERE nguon=? AND xong<>'' AND loi=''", (pc.NGUON,)).fetchone()[0]
    r = db.execute("SELECT loi FROM nguon_chay WHERE nguon=? AND xong<>'' ORDER BY id DESC LIMIT 1", (pc.NGUON,)).fetchone()
    return dict(luc=luc or '', loi=ch.get('dung') or (r['loi'] if r else ''))


def _dung_hen(db, tu, den):
    """Việc tới hạn và việc làm đúng hẹn của cả đội trong kỳ, cùng câu tính với báo cáo Nhân sự (việc chưa có người giữ không tính)."""
    from .bc_nhan_su import DUNG_HEN  # muộn để khỏi vòng
    nay = hom_nay()
    r = db.execute(f'SELECT COALESCE(SUM(viec_han),0) viec_han, COALESCE(SUM(dung_hen),0) dung_hen FROM ({DUNG_HEN} AND owner_id>0 AND {bo_mau(db, 'customer_id')} GROUP BY 1)', (tu, min(den, nay), nay)).fetchone()
    return dict(r)


def _tinh(db, ky, truoc):
    luat = du_an.luat()
    (nay, nguon), (cu, nguon_cu) = _ky(db, luat, *ky), _ky(db, luat, *truoc)
    if nguon and nguon_cu and nguon.split(',')[0] != nguon_cu.split(',')[0]:
        nguon += f". Kỳ trước: {nguon_cu.split(',')[0]}"
    nay.update(_dung_hen(db, *ky))
    nguoi, chua = _nguoi(db, luat, ky, truoc)
    return dict(nay=nay, truoc=cu, nguoi=nguoi, chua_gan=chua, ads_nguon=nguon)


def du_lieu(db, ky, truoc):
    """ky, truoc: (từ ngày, đến ngày)."""
    nay = hom_nay()
    from . import nguon_so  # muộn để khỏi vòng
    g = nguon_so.goc(db)
    return {**({'nguon': g | {'cho': nguon_so.cho_xac_nhan(db, *ky)}} if g else {}), **nho(db, 'toan_canh', (ky, truoc, nay), lambda: _tinh(db, ky, truoc)),
            **nho(db, 'toan_canh_nay', nay, lambda: dict(khach=None if chi_mau(db) else _khach(db), ton=None if chi_mau(db) else _ton(db), pos=_pos(db),
                                                                    mau=int(db.execute('SELECT EXISTS(SELECT 1 FROM customers WHERE mau=1)').fetchone()[0])))}  # lúc này, đổi kỳ xem khỏi tính lại
