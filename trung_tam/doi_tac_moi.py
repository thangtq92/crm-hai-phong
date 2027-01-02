"""Cổng đối tác: link mời, đặt lại mật khẩu, thu hồi, và phần người quản lý xem như khách.

Link chỉ lưu mã băm, dùng một lần, hết hạn sau HAN_MOI giờ, tạo link mới thì link cũ chết. Thu hồi: đóng quyền, hủy link, xóa mọi phiên trong cùng một lần ghi.
Phần mềm không gửi link đi đâu: người quản lý tự chép rồi gửi. Mã bí mật nằm sau dấu # của link nên không vào nhật ký máy chủ web."""
import secrets
import sqlite3

from . import cai_dat_ht, doi_tac as D, du_an, nen, tai_khoan, thong_bao
from .nen import Loi, bay_gio, chen, ghi, nhat_ky, one

HAN_MOI = 72  # giờ
MOI_SAI = 'Link không còn dùng được: đã dùng rồi, hết hạn, hoặc đã bị thu hồi. Nhờ người gửi link tạo lại giúp bạn'


# ---------- Người phía khách mở link ----------
def _loi_moi(ma):
    """Link còn dùng được, hoặc báo cùng một câu cho mọi lý do hỏng: người cầm link hỏng không dò được là link nào."""
    m = one(nen.db().execute("SELECT m.*,COALESCE(d.ten,'Đối tác giới thiệu') du_an FROM dt_moi m LEFT JOIN du_an d ON d.id=m.du_an_id AND d.bat=1 WHERE m.ma_bam=? AND m.dung='' AND m.huy='' AND m.het_han>? AND (d.id IS NOT NULL OR m.du_an_id=?)", (tai_khoan.bam_tk(ma), bay_gio(), D.GT))) if isinstance(ma, str) and 20 <= len(ma) <= 100 else None
    if not m:
        raise Loi(MOI_SAI, 404)
    return m


def xem_moi(x):
    D.nhip('moi', x.ip)
    m = _loi_moi(x.body.get('ma'))
    dn = one(nen.db().execute('SELECT ten_dang_nhap FROM dt_tk WHERE id=?', (m['tk_id'],))) if m['tk_id'] else None
    return {'ten': m['ten'], 'du_an': m['du_an'], 'het_han': m['het_han'], 'dat_lai': dn['ten_dang_nhap'] if dn else '', 'it': cai_dat_ht.mk_it('thanh_vien')} | ({'gt': True} if m['du_an_id'] == D.GT else {})


def _dung_link(d, m):
    """Đánh dấu đã dùng ngay trong khóa ghi: hai người cùng bấm thì chỉ một người được."""
    if not d.execute("UPDATE dt_moi SET dung=? WHERE id=? AND dung='' AND huy='' AND het_han>?", (bay_gio(), m['id'], bay_gio())).rowcount:
        raise Loi(MOI_SAI, 404)


def nhan_moi(x):
    """{ma, ten_dang_nhap, mat_khau}. Tên đã có tài khoản ở cổng thì phải nhập đúng mật khẩu đang dùng để thêm dự án: link mời không bao giờ đổi được mật khẩu của tài khoản có sẵn."""
    D.nhip('moi', x.ip)
    m, mk = _loi_moi(x.body.get('ma')), x.body.get('mat_khau')
    if m['tk_id']:
        return _dat_lai(x, m, mk)
    ten = tai_khoan.ten_dn(x.body.get('ten_dang_nhap'))
    u = D.tim(ten)
    if u and not D.dung_mk(x, ten, mk, u):
        raise Loi('Tên này đã có tài khoản ở cổng. Nhập đúng mật khẩu đang dùng để thêm dự án mới, hoặc dùng tên đăng nhập khác', 409)
    bam = None if u else tai_khoan.mat_khau(mk, 'thanh_vien', m['ten'], ten)
    try:
        with ghi() as d:
            _dung_link(d, m)
            tk = u['id'] if u else chen(d, 'dt_tk', dict(ten=m['ten'], ten_dang_nhap=ten, mk=bam, tao=bay_gio()))
            chen(d, 'dt_noi', dict(tk_id=tk, du_an_id=m['du_an_id'], dt_id=m['dt_id'], moc=m['moc'], ten=m['ten'], boi=m['boi'], tao=bay_gio()))
            D.mo_phien(d, x, tk)
    except sqlite3.IntegrityError:
        raise Loi('Tài khoản này đã có trong dự án, hoặc người này đã nhận lời mời rồi. Đăng nhập như bình thường', 409) from None
    nhat_ky(None, 'Đối tác nhận lời mời', f"{m['ten']}, dự án {m['du_an']}, từ máy {x.ip}")
    thong_bao.bao('dv_doi_tac', [m['boi']], 'Người phía khách đã vào cổng đối tác', m['ten'], noi=m['du_an'])


def _dat_lai(x, m, mk):
    u = one(nen.db().execute('SELECT ten,ten_dang_nhap FROM dt_tk WHERE id=?', (m['tk_id'],)))
    bam = tai_khoan.mat_khau(mk, 'thanh_vien', u['ten'], u['ten_dang_nhap'])
    with ghi() as d:
        _dung_link(d, m)
        d.execute('UPDATE dt_tk SET mk=? WHERE id=?', (bam, m['tk_id']))
        d.execute('DELETE FROM dt_phien WHERE tk_id=?', (m['tk_id'],))
        D.mo_phien(d, x, m['tk_id'])
    nhat_ky(None, 'Đối tác đặt lại mật khẩu bằng link', f"{u['ten']}, từ máy {x.ip}")


# ---------- Phía nhân viên ----------
def quan_ly(x, ma, dt_id):
    """(dự án, câu trả lời của dự án). Chỉ Chủ hệ thống hoặc vai Quản lý dự án của chính dự án đó; người khác nhận {'duoc': False}, không kèm tên ai."""
    da = one(nen.db().execute('SELECT id,ma,ten FROM du_an WHERE ma=? AND bat=1', (ma,))) if isinstance(ma, str) else None
    chu, v = x.la('chu'), da and tai_khoan.vao_du_an(x.user, ma)
    if not da or du_an.loai(ma) != 'dich_vu' or not chu and not v:
        raise Loi('Không có dự án này', 404)
    return da, du_an.goi(ma, 'GET', f"/noi-bo/dv/cong-quyen?nguoi={v['nguoi_id'] if v else 0}&chu={int(chu)}&dt={nen.so_nguyen(dt_id, 'Người')}")


def _phai_duoc(x, ma, dt_id):
    da, kq = quan_ly(x, ma, dt_id)
    if not kq['duoc']:
        raise Loi('Chỉ Chủ hệ thống hoặc Quản lý dự án làm được việc này', 403)
    return da, kq


def tinh_trang(x, ma, dt_id):
    da, kq = quan_ly(x, ma, dt_id)
    if not kq['duoc']:
        return {'duoc': False}
    p = kq['dt']
    return {'duoc': True, 'mo': D.dang_mo(), 'chu': x.la('chu'), 'mau': bool(p['mau']), 'ten_vai': p['ten_vai'], 'chia': kq['chia'], 'tien': kq['tien'], 'tien_doi': kq.get('tien_doi') or []} | vao_moi(da['id'], p['id'], p['moc'])


def vao_moi(da_id, dt_id, moc):
    """Tài khoản đang mở và link còn hạn của một người."""
    n = one(nen.db().execute("SELECT t.ten_dang_nhap,t.vao_luc,n.tao FROM dt_noi n JOIN dt_tk t ON t.id=n.tk_id WHERE n.du_an_id=? AND n.dt_id=? AND n.moc=? AND n.bo=''", (da_id, dt_id, moc)))
    m = one(nen.db().execute("SELECT m.het_han,m.tk_id IS NOT NULL dat_lai,t.ten boi FROM dt_moi m LEFT JOIN tai_khoan t ON t.id=m.boi WHERE m.du_an_id=? AND m.dt_id=? AND m.dung='' AND m.huy='' AND m.het_han>? ORDER BY m.id DESC LIMIT 1", (da_id, dt_id, bay_gio())))
    return {'vao': n, 'moi': m}


def moi(x, ma, dt_id):
    """Tạo link. Người đã có tài khoản thì link này để đặt lại mật khẩu. Link cũ còn treo thì hủy, mỗi người chỉ có một link sống."""
    da, kq = _phai_duoc(x, ma, dt_id)
    p, tk = kq['dt'], None
    phai_mo()
    if p['mau']:
        raise Loi('Đây là người mẫu, không mời được. Thêm người thật trong danh sách phía khách rồi mời')
    n = one(nen.db().execute("SELECT id,tk_id,moc FROM dt_noi WHERE du_an_id=? AND dt_id=? AND bo=''", (da['id'], p['id'])))
    if n and n['moc'] == p['moc']:
        tk = n['tk_id']
        # Tài khoản còn ở dự án khác mà quản lý dự án này đặt lại được mật khẩu thì họ vào được cả dự án kia
        if not x.la('chu') and nen.db().execute("SELECT 1 FROM dt_noi WHERE tk_id=? AND du_an_id<>? AND bo=''", (tk, da['id'])).fetchone():
            raise Loi('Người này còn ở dự án khác, nên chỉ Chủ hệ thống tạo được link đặt lại mật khẩu', 403)
    bi_mat = tao_link(x.user['id'], da['id'], p, tk, dong_cu=bool(n and not tk))  # dong_cu: mã số này từng là của người khác đã bị xóa
    nhat_ky(x.user['id'], 'Tạo link đặt lại mật khẩu cổng đối tác' if tk else 'Tạo link mời đối tác', f"{p['ten']}, dự án {da['ten']}", ma)
    return {'ma': bi_mat, 'gio': HAN_MOI, 'dat_lai': bool(tk)}


def phai_mo():
    if not D.dang_mo():
        raise Loi('Cổng đối tác đang tắt. Chủ hệ thống bật cổng trước rồi mới tạo link', 409)


def tao_link(boi, da_id, p, tk, dong_cu=False):
    """Hủy link cũ, ghi link mới cho p {id, moc, ten}, trả mã bí mật. Mã chỉ có ở đây một lần."""
    bi_mat, nay = secrets.token_urlsafe(32), bay_gio()
    with ghi() as d:
        if dong_cu:
            dong(d, da_id, p['id'], boi)
        d.execute("UPDATE dt_moi SET huy=? WHERE du_an_id=? AND dt_id=? AND dung='' AND huy=''", (nay, da_id, p['id']))
        chen(d, 'dt_moi', dict(ma_bam=tai_khoan.bam_tk(bi_mat), du_an_id=da_id, dt_id=p['id'], moc=p['moc'], ten=p['ten'], tk_id=tk, boi=boi, tao=nay, het_han=D.sau_gio(HAN_MOI)))
    return bi_mat


def dong(d, da_id, dt_id, boi):
    """Đóng quyền, hủy link, xóa mọi phiên của tài khoản đó. Gọi trong khóa ghi."""
    nay = bay_gio()
    tk = [r[0] for r in d.execute("SELECT tk_id FROM dt_noi WHERE du_an_id=? AND dt_id=? AND bo=''", (da_id, dt_id))]
    d.execute("UPDATE dt_noi SET bo=?,bo_boi=? WHERE du_an_id=? AND dt_id=? AND bo=''", (nay, boi, da_id, dt_id))
    d.execute("UPDATE dt_moi SET huy=? WHERE du_an_id=? AND dt_id=? AND dung='' AND huy=''", (nay, da_id, dt_id))
    d.execute(f"DELETE FROM dt_phien WHERE tk_id IN({','.join('?' * len(tk))})", tk)
    return len(tk)


def thu_hoi(x, ma, dt_id):
    da, kq = _phai_duoc(x, ma, dt_id)
    with ghi() as d:
        dong(d, da['id'], kq['dt']['id'], x.user['id'])
    nhat_ky(x.user['id'], 'Thu hồi cổng đối tác', f"{kq['dt']['ten']}, dự án {da['ten']}", ma)


def dat_tien(x, ma, dt_id, bat, xac_nhan=None):
    da, _ = _phai_duoc(x, ma, dt_id)
    v = tai_khoan.vao_du_an(x.user, ma)
    kq = du_an.goi(ma, 'POST', '/noi-bo/dv/cong-tien', {'nguoi': v['nguoi_id'] if v else 0, 'chu': x.la('chu'), 'bat': bat is True, 'xac_nhan': xac_nhan})
    nhat_ky(x.user['id'], 'Đổi phần tiền ở cổng đối tác', f"Dự án {da['ten']}: {'cho xem' if kq['tien'] else 'không cho xem'}", ma)
    return kq


def xem_nhu(x, ma, dt_id, viec, b):
    """Người quản lý xem đúng thứ khách sẽ thấy: cùng một cửa, cùng một câu trả lời, chỉ đọc."""
    da, kq = _phai_duoc(x, ma, dt_id)
    return du_an.goi(ma, 'GET', D.duong_xem({'dt_id': kq['dt']['id'], 'moc': kq['dt']['moc']}, viec, b))['kq'] | {'_ten_da': da['ten']}


def dat_cong(uid, bat):
    """Đóng thì mọi người phía khách bị đăng xuất ngay; link chưa dùng vẫn giữ tới hết hạn, bật lại dùng được."""
    cai_dat_ht.dat('cong_dt', int(bat))
    if not bat:
        nen.db().execute('DELETE FROM dt_phien')
    nhat_ky(uid, cai_dat_ht.VIEC, 'Mở cổng đối tác' if bat else 'Đóng cổng đối tác, đăng xuất mọi người phía khách')
    return {'mo': bat}
