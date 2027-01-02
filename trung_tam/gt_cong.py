"""Đối tác giới thiệu ở cổng đối tác: họ thấy gì, và tài khoản của họ (link mời, thu hồi do doi_tac_moi.py làm).

Mọi hàm xem nhận mã đối tác lấy từ phiên ở máy chủ, không nhận từ trình duyệt. Khai rõ từng cột: không đưa ghi chú, số phiếu thu, lý do hoàn, tên nhân viên, khách của người khác ra ngoài."""
from . import doi_tac as D, doi_tac_moi as M, gioi_thieu as G, gt_tien as T, nen
from .nen import Loi, nhat_ky, one, rows

MOI = 20


# ---------- Đối tác xem ----------
def cua_phien(u):
    """Hồ sơ đối tác của người đang đăng nhập ở cổng. Thu hồi là mất ngay."""
    p = one(nen.db().execute("SELECT g.* FROM dt_noi n JOIN gt_dt g ON g.id=n.dt_id AND g.tao=n.moc WHERE n.tk_id=? AND n.du_an_id=? AND n.bo=''", (u['id'], D.GT)))
    if not p:
        raise Loi('Tài khoản của bạn chưa mở phần giới thiệu', 403)
    return p


def _loc(p, q):
    thang = T.thang_dung(q.get('thang'))
    return ('n.dt_id=? AND n.ngay BETWEEN ? AND ?', (p['id'], thang + '-01', thang + '-31')) if thang else ('n.dt_id=?', (p['id'],))


def tong(p, q):
    """?thang= : doanh số, hoa hồng của tháng thu tiền đó, bỏ trống là từ đầu tới nay."""
    d, m = nen.db(), G.muc(nen.db(), nen.hom_nay())
    t = T.tong(d, *_loc(p, q))
    return {'ten': p['ten'], 'hd': {'so': p['so_hd'], 'ngay_ky': p['ngay_ky'], 'tt': p['tt_hd'], 'ngay_het': p['ngay_het'], 'ten_tt': G.HD[p['tt_hd']]}, 'muc': m, 'so': {k: t[k] for k in ('doanh_so', 'hoa_hong', 'thue', 'thuc_nhan', 'da_tra', 'con_lai', 'khong_tinh')},
            'khach': d.execute('SELECT COUNT(*) FROM gt_khach WHERE dt_id=?', (p['id'],)).fetchone()[0], 'thang': [r[0] for r in d.execute('SELECT DISTINCT substr(ngay,1,7) t FROM gt_khoan WHERE dt_id=? ORDER BY t DESC LIMIT 60', (p['id'],))]}


def khach(p, q):
    """?thang=&trang= : khách của đối tác này, kèm tiền ký và từng lần gia hạn. Chọn tháng thì chỉ khách có khoản trong tháng."""
    d, trang, (dk, ts) = nen.db(), G.so_trang(q), _loc(p, q)
    co = f'AND EXISTS(SELECT 1 FROM gt_khoan n WHERE n.khach_id=k.id AND {dk})' if q.get('thang') else ''
    loc, tl = f'FROM gt_khach k WHERE k.dt_id=? {co}', (p['id'], *(ts if co else ()))
    ds = rows(d.execute(f'SELECT k.id,k.ten,k.ngay {loc} ORDER BY k.ngay DESC,k.id DESC LIMIT ? OFFSET ?', (*tl, MOI, (trang - 1) * MOI)))
    khoan = {}
    for r in rows(d.execute(f"SELECT n.khach_id,n.loai,n.ngay,n.truoc_vat,n.ty_le,n.hoa_hong,n.thue,n.thuc_nhan,n.tt,n.tra_ngay,{G.KHONG_TINH} kt FROM gt_khoan n WHERE {dk} AND n.khach_id IN({','.join('?' * len(ds))}) ORDER BY n.ngay,n.id", (*ts, *(k['id'] for k in ds)))):
        khoan.setdefault(r.pop('khach_id'), []).append(r | {'ten_loai': T.LOAI[r['loai']], 'ten_tt': T.KHONG if r.pop('kt') else T.TT[r['tt']]})
    return {'moi': MOI, 'trang': trang, 'tong': d.execute('SELECT COUNT(*) ' + loc, tl).fetchone()[0], 'ds': [{'ten': k['ten'], 'ngay': k['ngay'], 'khoan': khoan.get(k['id'], [])} for k in ds]}


def chinh_sach(p, q):
    c = G.chinh_sach(nen.db())
    return {'tu_ngay': c['tu_ngay'], 'nd': c['nd'], 'muc': G.muc(nen.db(), nen.hom_nay())}


VIEC = {'tong': tong, 'khach': khach, 'chinh_sach': chinh_sach}


def xem(p, viec, q):
    if viec not in VIEC:
        raise Loi('Không có chức năng này', 404)
    return VIEC[viec](p, q)


def cua_toi(u, q):
    D.nhip('xem', u['id'])
    return xem(cua_phien(u), q.get('viec'), q)


# ---------- Chủ hệ thống: tài khoản của đối tác ----------
def _nguoi(p):
    return {'id': p['id'], 'moc': p['tao'], 'ten': p['ten']}


def tai_khoan(d, dt_id):
    p = G.mot_dt(d, dt_id)
    return {'mo': D.dang_mo()} | M.vao_moi(D.GT, p['id'], p['tao'])


def moi(uid, dt_id):
    """Link mời, hoặc link đặt lại mật khẩu nếu đã có tài khoản. CRM không tự gửi link đi đâu."""
    p = G.mot_dt(nen.db(), dt_id)
    M.phai_mo()
    n = one(nen.db().execute("SELECT tk_id FROM dt_noi WHERE du_an_id=? AND dt_id=? AND bo=''", (D.GT, p['id'])))
    ma = M.tao_link(uid, D.GT, _nguoi(p), n and n['tk_id'])
    nhat_ky(uid, 'Tạo link đặt lại mật khẩu cổng đối tác' if n else 'Tạo link mời đối tác', f"{p['ten']}, đối tác giới thiệu")
    return {'ma': ma, 'gio': M.HAN_MOI, 'dat_lai': bool(n)}


def thu_hoi(uid, dt_id):
    p = G.mot_dt(nen.db(), dt_id)
    with nen.ghi() as d:
        M.dong(d, D.GT, p['id'], uid)
    nhat_ky(uid, 'Thu hồi cổng đối tác', f"{p['ten']}, đối tác giới thiệu")
