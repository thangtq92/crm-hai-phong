"""Ghi hồ sơ công ty, thiết bị khách đang dùng, lần làm việc với khách. Đọc ở kd_360.py. Không giữ số điện thoại, email của người bên khách, theo đúng luật của Khách mục tiêu."""
import re

import da.kd_chung as K
from crm import dv_abm as A, dv_abm_cham as C, dv_mkt as M
from crm.core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, one, sua
from crm.dich_vu import doc_link


def them(x, b):
    """Khách mới do kinh doanh tìm được: vào thẳng danh sách Khách mục tiêu, để hai phòng dùng chung một danh sách."""
    K.can_ghi(x)
    ql = x.co('kd_ql')
    d = {k: b.get(k) for k in ('ten', 'nuoc', 'thi_truong', 'nhom', 'vai', 'nhu_cau', 'hang') if b.get(k)}
    if t := x.db.execute('SELECT ma FROM dv_abm WHERE bo=0 AND bo_dau(ten)=bo_dau(?)', (K.doc_dong(b.get('ten'), 200),)).fetchone():
        raise Loi(f'Đã có khách tên này{f", mã {t[0]}" if K.thay_het(x) else ", do người khác phụ trách. Hỏi quản lý kinh doanh"}', 409)
    return A.luu(K.nho_abm(x, d), d | dict(lam_id=b.get('lam_id') if ql and b.get('lam_id') else x.user['id']), 'Kinh doanh thêm khách')


def ho_so(x, b):
    """{abm_id, ten_qt, ma_thue, web, nganh, quy_mo, me_id, quoc_gia, ngon_ngu, tien_te, thanh_toan, ghi_chu, updated}. Ô không gửi thì giữ nguyên."""
    k, db = K.lay_khach_sua(x, b.get('abm_id')), x.db
    cu = one(db.execute('SELECT * FROM vl_ct WHERE abm_id=?', (k['id'],)))
    M.khop_ban(cu, b, 'Hồ sơ này')
    lay = lambda t: b.get(t, (cu or {}).get(t))  # noqa: E731
    d = {t: K.doc_dong(lay(t), n) for t, n in (('ten_qt', 200), ('ma_thue', 40), ('nganh', 160), ('quy_mo', 160), ('ngon_ngu', 120), ('thanh_toan', 300))}
    d |= dict(web=doc_link(lay('web'), 'Website'), quoc_gia=K.doc_chon(lay('quoc_gia'), K.NUOC, 'Nước'), tien_te=K.doc_chon(lay('tien_te'), K.TIEN_TE, 'Loại tiền'), ghi_chu=chuoi(lay('ghi_chu'), 3000), me_id=doc_int(lay('me_id'), 'Công ty mẹ') or None)
    if d['ma_thue'] and not re.fullmatch(r'[\w./ -]{4,40}', d['ma_thue']):
        raise Loi('Mã số thuế chỉ gồm chữ, số, dấu gạch')
    if C.LIEN_HE.search(d['ghi_chu']):
        raise Loi('Không lưu số điện thoại, email của người bên khách')
    if d['me_id'] and d['me_id'] != (cu or {}).get('me_id'):
        K.lay_khach(x, d['me_id'])
        len_, qua = d['me_id'], {k['id']}
        while len_:
            if len_ in qua:
                raise Loi('Công ty mẹ không được là chính nó hoặc công ty con của nó')
            qua.add(len_)
            r = db.execute('SELECT me_id FROM vl_ct WHERE abm_id=?', (len_,)).fetchone()
            len_ = r and r[0]
    d |= dict(boi=x.user['id'], updated=bay_gio())
    if cu:
        db.execute(f"UPDATE vl_ct SET {','.join(t + '=?' for t in d)} WHERE abm_id=?", [*d.values(), k['id']])
    else:
        chen(db, 'vl_ct', d | dict(abm_id=k['id']))
    K.ghi_nk(x, 'abm', k['id'], 'Sửa hồ sơ công ty')
    return d['updated']


def thiet_bi(x, b):
    """{id | abm_id, ten, hang, cua_minh, seri, tai, noi, ngay, bao_hanh, chu_ky, bao_tri, chung_chi, ghi_chu, ch_id} → mã."""
    db, uid, luc = x.db, x.user['id'], bay_gio()
    cu = one(db.execute('SELECT * FROM vl_tb WHERE id=? AND bo=0', (doc_int(b['id'], 'Mã thiết bị'),))) if b.get('id') else None
    if b.get('id') and not cu:
        raise Loi('Không còn thiết bị này', 404)
    k = K.lay_khach_sua(x, cu['abm_id'] if cu else b.get('abm_id'))
    M.khop_ban(cu, b, 'Thiết bị này')
    d = {t: K.doc_dong(b.get(t), n) for t, n in (('ten', 200), ('hang', 120), ('seri', 80), ('noi', 200), ('chung_chi', 300))}
    d |= dict(cua_minh=int(str(b.get('cua_minh', 1)) not in ('0', 'False', '')), tai=K.doc_so(b.get('tai'), 'Tải trọng', 10**5), chu_ky=doc_int(b.get('chu_ky'), 'Chu kỳ bảo trì', 0, 120) or None, ghi_chu=chuoi(b.get('ghi_chu'), 1000),
              ch_id=doc_int(b.get('ch_id'), 'Cơ hội') or None, **{t: doc_ngay(b.get(t), ten, False) for t, ten in (('ngay', 'Ngày bàn giao'), ('bao_hanh', 'Bảo hành tới'), ('bao_tri', 'Lần bảo trì gần nhất'))})
    if not d['ten']:
        raise Loi('Nhập tên thiết bị')
    if d['ngay'] and any(d[t] and d[t] < d['ngay'] for t in ('bao_hanh', 'bao_tri')):
        raise Loi('Bảo hành, bảo trì phải sau ngày bàn giao')
    if d['chu_ky'] and not (d['bao_tri'] or d['ngay']):
        raise Loi('Có chu kỳ bảo trì thì cần ngày bàn giao hoặc lần bảo trì gần nhất')
    if d['ch_id'] and not db.execute('SELECT 1 FROM vl_ch WHERE id=? AND abm_id=? AND bo=0', (d['ch_id'], k['id'])).fetchone():
        raise Loi('Cơ hội đã chọn không thuộc khách này')
    if cu:
        sua(db, 'vl_tb', cu['id'], d | dict(updated=luc))
    i = cu['id'] if cu else chen(db, 'vl_tb', d | dict(abm_id=k['id'], boi=uid, created=luc, updated=luc))
    K.ghi_nk(x, 'abm', k['id'], 'Sửa thiết bị' if cu else 'Thêm thiết bị khách đang dùng', d['ten'])
    return i


def bo_thiet_bi(x, b):
    r = one(x.db.execute('SELECT * FROM vl_tb WHERE id=? AND bo=0', (doc_int(b.get('id'), 'Mã thiết bị'),)))
    if not r:
        raise Loi('Không còn thiết bị này', 404)
    K.lay_khach_sua(x, r['abm_id'])
    sua(x.db, 'vl_tb', r['id'], dict(bo=1, updated=bay_gio()))
    K.ghi_nk(x, 'abm', r['abm_id'], 'Bỏ thiết bị', r['ten'])


def cham(x, b):
    """Ghi một lần làm việc với khách, vào chung dòng Tiếp cận của marketing. Người bán chỉ ghi phần của mình. Không sửa lần cũ ở đây."""
    k = K.lay_khach_sua(x, b.get('abm_id'))
    d = {t: b.get(t) for t in ('ngay', 'kenh', 'nguoi_id', 'voi', 'nd', 'link', 'phan_hoi', 'tiep', 'tiep_ngay')} | dict(abm_id=k['id'], kh=0, lam_id=x.user['id'], tiep_lam_id=x.user['id'] if b.get('tiep') else None)
    return C.luu_cham(K.nho_abm(x, d), d)


def nguoi(x, b):
    """Thêm, sửa người trong hội đồng mua hàng của khách. Luật và cách chặn số điện thoại nằm ở dv_abm_cham.py."""
    if b.get('id'):
        n = x.db.execute('SELECT abm_id FROM dv_abm_nguoi WHERE id=? AND bo=0', (doc_int(b['id'], 'Mã'),)).fetchone()
        if not n:
            raise Loi('Không còn người này', 404)
        K.lay_khach_sua(x, n[0])
    else:
        K.lay_khach_sua(x, b.get('abm_id'))
    return C.luu_nguoi(K.nho_abm(x, b), b)
