"""Tài khoản, phiên đăng nhập, người trong từng dự án, nhật ký.

Quản trị nhân sự chỉ quản tài khoản Thành viên, và không cấp, không đụng tới (mật khẩu, tên đăng nhập, khóa, đổi vai, rút) người giữ vai Quản lý
hay vai xem được khách cả đội ở một dự án (vai_nhay): đặt lại mật khẩu của ai là vào được dữ liệu của người đó. Chủ hệ thống làm được mọi việc.
"""
import datetime as dt
import hashlib
import hmac
import ipaddress
import re
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from . import anh, cai_dat_ht, du_an, goi_thue, mk_yeu, nen, noi_rieng, ns_ho_so, ns_nen, ns_nghi_khoa, ns_tu_ho_so, thong_bao
from .nen import VAI, Loi, bam_mk, bay_gio, chen, chuoi, dung_mk, ghi, mk_can_doi, nhat_ky, one, route, rows, so_nguyen, sua

MAY_NAY = ('127.0.0.1', '::1')
SAI_TEN, CUA_SO_TEN = 20, 900  # một tên bị nhập sai chừng này lần trong 15 phút, từ mọi nơi cộng lại, thì siết
GIU_QUEN = 90  # ngày nhớ một địa chỉ đã đăng nhập đúng
QL = ('nhan_su',)  # Chủ luôn được
XEM = '__xem'  # thay cho vai trò trong dự án: Lãnh đạo chỉ xem tổng quan
GIOI = ('', 'nam', 'nu')
_sai, _sai_ten, _da_bao, _khoa_sai = {}, {}, {}, threading.Lock()
_BAM_GIA = bam_mk(secrets.token_hex(8), True)  # tên không tồn tại vẫn tốn thời gian như thật
_bam_la = threading.BoundedSemaphore(1)  # nơi lạ băm mật khẩu lần lượt từng người
CHO_LA = 5  # giây chờ tới lượt
_lam = threading.Lock()  # thêm, nối, rút người: làm lần lượt để không tạo hai hồ sơ cho một người
kho = ThreadPoolExecutor(8, thread_name_prefix='goi')


# ---------- Phiên ----------
def bam_tk(tk):
    return hashlib.sha256(tk.encode()).hexdigest()


def gio_giu():
    """Số giờ không dùng thì tự đăng xuất, tính từ lần dùng gần nhất. Mặc định 12, đổi ở Cài đặt hệ thống."""
    return cai_dat_ht.lay()['phien_gio']


def ngay_toi_da():
    """Số ngày tính từ lúc đăng nhập: dùng đều vẫn phải vào lại. Mặc định 7."""
    return cai_dat_ht.lay()['phien_ngay']


def _han(gio=None):
    gio = gio_giu() if gio is None else gio
    return (dt.datetime.now() + dt.timedelta(hours=gio)).isoformat(timespec='seconds')


def theo_phien(tk, giu=True):
    """(tài khoản hoặc None, có vừa gia hạn không). giu=False: chuông của thẻ đang ẩn tự hỏi, không phải người đang dùng, nên không gia hạn phiên."""
    if not tk or len(tk) > 100:
        return None, False
    b = bam_tk(tk)
    u = one(nen.db().execute("""SELECT t.id,t.ten,t.ten_dang_nhap,t.vai_he_thong,t.anh,t.gioi,p.het_han,p.vao FROM phien p JOIN tai_khoan t ON t.id=p.tai_khoan_id
        WHERE p.ma_bam=? AND p.het_han>? AND p.vao>? AND t.hoat_dong=1""", (b, bay_gio(), nen.lui_ngay(ngay_toi_da()))))
    if u and ns_nghi_khoa.dang_khoa(u):  # đã qua ngày làm cuối: thoát ngay, không đợi vòng nền khóa
        return None, False
    if not u or not giu or u['het_han'] > _han(gio_giu() - 1):
        return u, False
    han = min(_han(), nen.lui_ngay(-ngay_toi_da(), u['vao']))
    if han <= u['het_han']:  # đã chạm hạn phải đăng nhập lại
        return u, False
    nen.db().execute('UPDATE phien SET het_han=? WHERE ma_bam=?', (han, b))
    return u, True


def tao_phien(x, uid):
    tk = secrets.token_urlsafe(32)
    with ghi() as d:
        d.execute('DELETE FROM phien WHERE het_han<?', (bay_gio(),))
        chen(d, 'phien', dict(ma_bam=bam_tk(tk), tai_khoan_id=uid, het_han=_han(), ip=x.ip, vao=bay_gio(), may=x.may))
        nho_dia_chi(d, uid, x.ip)
        nho_may(x, d, uid)
        d.execute('UPDATE tai_khoan SET vao_luc=? WHERE id=?', (bay_gio(), uid))
    x.cookie = tk


def nho_may(x, d, uid):
    v = x.dau_may if re.fullmatch(r'[A-Za-z0-9_-]{43}', x.dau_may) else secrets.token_urlsafe(32)
    d.execute('INSERT INTO may_quen(tai_khoan_id,dau,luc) VALUES(?,?,?) ON CONFLICT(tai_khoan_id,dau) DO UPDATE SET luc=excluded.luc', (uid, bam_tk(v), bay_gio()))
    d.execute('DELETE FROM may_quen WHERE tai_khoan_id=? AND dau NOT IN(SELECT dau FROM may_quen WHERE tai_khoan_id=? ORDER BY luc DESC LIMIT 50)', (uid, uid))
    x.dat_may = v


def _may_la(x, uid):
    """Vừa là trình duyệt chưa từng vào, vừa ở mạng chưa từng vào. Tài khoản đăng nhập lần đầu thì không tính. Gọi TRƯỚC tao_phien."""
    if _la_quen(uid, x.ip) or x.dau_may and x.db.execute('SELECT 1 FROM may_quen WHERE tai_khoan_id=? AND dau=?', (uid, bam_tk(x.dau_may))).fetchone():
        return False
    return x.db.execute('SELECT 1 FROM dia_chi_quen WHERE tai_khoan_id=? LIMIT 1', (uid,)).fetchone() is not None


def _mang(ip):
    """IPv6 tính theo dải /64: một nhà mạng cấp cả dải cho một máy, đổi địa chỉ trong dải thì vẫn là một nơi."""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if a.version == 6 and a.ipv4_mapped:
        return str(a.ipv4_mapped)
    return str(a) if a.version == 4 or a.is_loopback else str(ipaddress.ip_network((a, 64), strict=False).network_address)


def _dau(ip):
    return hmac.new(nen.khoa_rieng(), _mang(ip).encode(), hashlib.sha256).hexdigest()[:32]


def _la_quen(uid, ip):
    """Nơi này từng đăng nhập đúng tài khoản uid, hoặc chính là máy chủ."""
    return ip in MAY_NAY or bool(uid) and nen.db().execute('SELECT 1 FROM dia_chi_quen WHERE tai_khoan_id=? AND dau=? AND luc>?', (uid, _dau(ip), nen.lui_ngay(GIU_QUEN))).fetchone() is not None


def nho_dia_chi(d, uid, ip):
    d.execute('INSERT INTO dia_chi_quen(tai_khoan_id,dau,luc) VALUES(?,?,?) ON CONFLICT(tai_khoan_id,dau) DO UPDATE SET luc=excluded.luc', (uid, _dau(ip), bay_gio()))
    d.execute('DELETE FROM dia_chi_quen WHERE luc<?', (nen.lui_ngay(GIU_QUEN),))
    d.execute('DELETE FROM dia_chi_quen WHERE tai_khoan_id=? AND dau NOT IN(SELECT dau FROM dia_chi_quen WHERE tai_khoan_id=? ORDER BY luc DESC LIMIT 50)', (uid, uid))


def _bao_do(khoa, uid, ten, ip, nay):
    """Một dòng nhật ký cho mỗi đợt bị chặn. Tên không có trong hệ thống thì không chép lại: người dùng hay gõ nhầm mật khẩu vào ô tên."""
    with _khoa_sai:
        for k in [k for k, t in _da_bao.items() if nay - t >= CUA_SO_TEN]:
            del _da_bao[k]
        if khoa in _da_bao:
            return
        _da_bao[khoa] = nay
    nhat_ky(None, 'Chặn đăng nhập sai nhiều lần', f"Tài khoản {ten if uid else 'không có trong hệ thống'}, từ máy {ip}")


def kiem_mk(ip, ten, pw, luu, uid=None, da_vao=False):
    """Nơi chưa quen phải xếp hàng, mỗi lúc một lần băm: nhiều nơi cùng gửi mật khẩu bừa không chiếm hết máy của người đang làm."""
    if da_vao or _la_quen(uid, ip):
        return _kiem_mk(ip, ten, pw, luu, uid, da_vao)
    if not _bam_la.acquire(timeout=CHO_LA):
        raise Loi('Đang có quá nhiều lượt đăng nhập, thử lại sau ít phút', 429)
    try:
        return _kiem_mk(ip, ten, pw, luu, uid, da_vao)
    finally:
        _bam_la.release()


def _kiem_mk(ip, ten, pw, luu, uid, da_vao):
    """Chặn dò: 8 lần sai mỗi (máy, tên), 30 lần sai mỗi máy trong 5 phút. Thêm: một tên bị sai SAI_TEN lần trong 15 phút từ nhiều nơi thì nơi chưa từng
    đăng nhập đúng chỉ còn được thử một lần; nơi quen vẫn như thường. Không khóa hẳn, để người ngoài không cố ý khóa được Chủ hệ thống.
    da_vao: đang đăng nhập và gõ lại mật khẩu (đổi mật khẩu), đếm riêng để người ngoài không làm ảnh hưởng."""
    nay, noi, kt = time.time(), _mang(ip), ('trong', uid) if da_vao else ten
    chan = None
    quen = not da_vao and _la_quen(uid, ip)
    with _khoa_sai:
        for bang, giu, moc in ((_sai, 300, lambda v: v[-1]), (_sai_ten, CUA_SO_TEN, lambda v: v[-1][0])):
            for k in [k for k, v in bang.items() if nay - moc(v) >= giu]:
                del bang[k]
        _sai_ten[kt] = [v for v in _sai_ten.get(kt, ()) if nay - v[0] < CUA_SO_TEN]
        if any(len([t for t in _sai.get(k, ()) if nay - t < 300]) >= n for k, n in (((noi, ten), 8), (noi, 30))):
            chan = (noi, ten), 'Nhập sai quá nhiều lần. Thử lại sau 5 phút'
        elif len(_sai_ten[kt]) >= SAI_TEN and not quen and (da_vao or any(v[1] == noi for v in _sai_ten[kt])):
            chan = kt, 'Tên đăng nhập này bị nhập sai quá nhiều lần. Thử lại sau 15 phút, hoặc vào từ nơi bạn vẫn hay đăng nhập'
        else:
            lan = nay, noi
            _sai_ten[kt].append(lan)
            for k in ((noi, ten), noi):  # ghi trước khi băm để gửi dồn cùng lúc cũng bị đếm
                _sai.setdefault(k, []).append(nay)
        if not _sai_ten[kt]:
            del _sai_ten[kt]
    if chan:
        _bao_do(chan[0], uid, ten, ip, nay)
        raise Loi(chan[1], 429)
    dung = dung_mk(str(pw or '')[:200], luu or _BAM_GIA) and bool(luu)
    if dung:
        ip = noi
        with _khoa_sai:
            if lan in _sai_ten.get(kt, ()):
                _sai_ten[kt].remove(lan)
                if not _sai_ten[kt]:
                    del _sai_ten[kt]
            _sai.pop((ip, ten), None)
            if _sai.get(ip):
                _sai[ip].pop()
                if not _sai[ip]:
                    del _sai[ip]
    return dung


def mat_khau(v, vai='thanh_vien', *ten):
    v, it = str(v or ''), cai_dat_ht.mk_it(vai)
    if not it <= len(v) <= 200:
        raise Loi(f'Mật khẩu cần ít nhất {it} ký tự')
    if cau := mk_yeu.ly_do(v, *ten):
        raise Loi(cau)
    return bam_mk(v)


def _so_dt(v):
    """Đưa về 0xxxxxxxxx dù gõ có dấu cách, dấu chấm hay +84. Không phải số điện thoại thì trả ''."""
    v = re.sub(r'^(\+84|84(?=\d{9}$))', '0', re.sub(r'[\s.()-]', '', v))
    return v if re.fullmatch(r'0\d{9,10}', v) else ''


def ten_dn(v, cu=''):
    """Tên đăng nhập là email hoặc số điện thoại. cu = tên đang dùng: tên kiểu cũ (đặt trước 27/12/2026) để nguyên thì vẫn được."""
    v = chuoi(v, 101).lower()
    if cu and v == cu:
        return cu
    if len(v) <= 100 and re.fullmatch(r'[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+', v):
        return v
    if not _so_dt(v):
        raise Loi('Tên đăng nhập phải là email hoặc số điện thoại, ví dụ ten@gmail.com hoặc 0912345678')
    return _so_dt(v)


def kieu_cu(dn):
    return '@' not in dn and not _so_dt(dn)


def chua_cai():
    return nen.db().execute('SELECT 1 FROM tai_khoan WHERE ai=\'\' LIMIT 1').fetchone() is None


def tai_may(x):
    """Đang mở ngay trên máy chủ, bằng tên máy này (trang lạ trỏ tên miền về 127.0.0.1 không qua được)."""
    return x.ip in MAY_NAY and x.host.rsplit(':', 1)[0] in ('localhost', '127.0.0.1', '[::1]')


# ---------- Quyền vào dự án ----------
def vao_du_an(u, ma):
    """{nguoi_id, tt} nếu được vào; tt = có việc để về Trung tâm (tổng quan, nhân sự, hoặc nhiều dự án)."""
    return one(nen.db().execute("""SELECT v.nguoi_id, (? OR (SELECT COUNT(*) FROM thanh_vien v2 JOIN du_an d2 ON d2.id=v2.du_an_id
          WHERE v2.tai_khoan_id=v.tai_khoan_id AND v2.mo=1 AND d2.bat=1)>1) tt
        FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.tai_khoan_id=? AND d.ma=? AND v.mo=1 AND v.nguoi_id IS NOT NULL""",
                                (u['vai_he_thong'] != 'thanh_vien', u['id'], ma)))


def la_thanh_vien(uid, ma):
    return nen.db().execute('SELECT 1 FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.tai_khoan_id=? AND d.ma=? AND v.mo>0', (uid, ma)).fetchone()


def du_an_cua(uid):
    return rows(nen.db().execute("""SELECT d.ma,d.ten FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id
        WHERE v.tai_khoan_id=? AND v.mo=1 AND v.nguoi_id IS NOT NULL AND d.bat=1 ORDER BY d.thu_tu,d.id""", (uid,)))


def ten_du_an():
    """{tài khoản: [tên dự án đang được mở]}, để hiện cả danh sách người mà không hỏi từng người."""
    kq = {}
    for tk, ten in nen.db().execute("""SELECT v.tai_khoan_id,d.ten FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id
            WHERE v.mo=1 AND v.nguoi_id IS NOT NULL AND d.bat=1 ORDER BY d.thu_tu,d.id"""):
        kq.setdefault(tk, []).append(ten)
    return kq


# ---------- Đăng nhập ----------
def _ns_toi(u):
    n = ns_nen.cua_toi(u)
    return n if goi_thue.loc_man(['cham-cong']) else n | {'cham': False}


def man_tt(u):
    """Các màn của Trung tâm người này mở được. Menu và trang Hướng dẫn (huong_dan_quyen.py) cùng dùng."""
    from . import khach_web, noi_chuyen, ns_xep_ca, so_yeu_cau
    v = u['vai_he_thong']
    man = {'chu': ['dieu-hanh', 'tong-quan', 'bao-sang', 'van-phong', 'van-phong-ai', 'bo-nao', 'ban-do', 'du-an', 'nhan-su', 'phong-marketing', 'phong-media', 'phong-quang-cao', 'khach-thue', 'gioi-thieu', 'nhat-ky', 'so-loi', 'khoa-ket-noi', 'suc-khoe', 'cau-truc', 'kiem-so', 'gui-tb', 'cai-dat-ht'], 'lanh_dao': ['tong-quan', 'bao-sang', 'van-phong', 'bo-nao', 'ban-do', 'suc-khoe', 'kiem-so', 'gui-tb'], 'ke_toan': ['tong-quan', 'van-phong', 'ban-do'], 'nhan_su': ['nhan-su', 'nhat-ky', 'gui-tb'], 'thanh_vien': []}[v]
    man = [*man, 'van-hanh', 'phong-lap-trinh', 'so-yeu-cau', 'dac-ta', 'lo-trinh', 'phong-claude'] if so_yeu_cau.duoc_xem(u) else man
    return goi_thue.loc_man([*man, 'trang-toi', 'yeu-cau', 'chon', 'muc-tieu', 'chat-nb', 'thong-bao', *khach_web.man(u), *noi_chuyen.man(u), *ns_nen.man(u), *ns_xep_ca.man(u)])


@route('GET', '/tt/api/toi', mo=True)
def toi(x):
    if not x.user:
        return {'user': None, 'can_cai': chua_cai(), 'tai_may_chu': tai_may(x), 'cong_ty': cai_dat_ht.lay()['ten_cty']} | ({'khach': True} if goi_thue.LA_KHACH else {})
    from . import boi_canh, ghim, tro_ly
    v = x.user['vai_he_thong']
    nhac = goi_thue.cau_nhac() if goi_thue.LA_KHACH and (v == 'chu' or goi_thue.goi()['chi_xem']) else ''
    return {'user': {k: x.user[k] for k in ('id', 'ten', 'ten_dang_nhap', 'anh', 'gioi')} | {'vai': v, 'ten_vai': VAI[v], 'quyen': man_tt(x.user), 'ns': _ns_toi(x.user), 'mk_it': cai_dat_ht.mk_it(v), 'tro_ly': tro_ly.la_bat(x.user['id']), 'canh': boi_canh.cua(x.user['id']), 'khach': goi_thue.LA_KHACH, 'ghim': ghim.cua(x.user)}, 'nhac': nhac, 'cong_ty': cai_dat_ht.lay()['ten_cty']}


@route('GET', '/tt/api/cua-toi')
def cua_toi(x):
    return {'ten': x.user['ten'], 'tong_quan': x.la('chu', 'lanh_dao', 'ke_toan'), 'nhan_su': x.la('chu', 'nhan_su'), 'ns': goi_thue.loc_man(ns_nen.man(x.user)), 'viec': bool(goi_thue.loc_man(['muc-tieu'])), 'ds': [
        {**d, 'logo': f"/tt/logo/{d['ma']}" if du_an.logo(d['ma']) else '', 'duong': f"/{d['ma']}/"} for d in du_an_cua(x.user['id'])]}


@route('POST', '/tt/api/cai', mo=True)
def cai(x):
    if goi_thue.LA_KHACH:
        if not goi_thue.dung_link(x.body.get('link')):
            raise Loi('Link kích hoạt không đúng hoặc đã hết hạn. Hãy xin link mới từ đơn vị cung cấp phần mềm', 403)
    elif not tai_may(x):
        raise Loi('Tài khoản Chủ hệ thống phải tạo ngay trên máy chủ, mở bằng http://localhost', 403)
    if not chua_cai():
        raise Loi('Phần mềm đã có tài khoản', 403)
    ten, dn = chuoi(x.body.get('ten'), 80), ten_dn(x.body.get('ten_dang_nhap'))
    if not ten:
        raise Loi('Nhập tên của bạn')
    mk = mat_khau(x.body.get('mat_khau'), 'chu', dn, ten)
    with ghi() as d:
        if not chua_cai():  # kiểm lại trong khóa: hai người bấm cùng lúc chỉ một người được tạo
            raise Loi('Phần mềm đã có tài khoản', 403)
        uid = chen(d, 'tai_khoan', dict(ten=ten, ten_dang_nhap=dn, mk=mk, vai_he_thong='chu', tao=bay_gio(), email=dn if '@' in dn else ''))
        nhat_ky(uid, f"Tạo tài khoản {VAI['chu']} đầu tiên", ten)
    tao_phien(x, uid)
    if goi_thue.LA_KHACH:
        from . import tao_nhanh
        return {'vao': tao_nhanh.dau_tien(uid)}


def _sai_noi(ip):
    """Ở nơi đang bị chặn thì sai mật khẩu hay đúng mà chưa được mở đều nghe cùng một câu: kẻ dò không biết mình đã đoán đúng."""
    from . import cua_vao
    ngoai = cua_vao.muc() == cua_vao.CHAN and cua_vao.la_ngoai(ip)
    return 'Tên đăng nhập hoặc mật khẩu chưa đúng' + (', hoặc tài khoản chưa được mở để dùng ở nơi này' if ngoai else '')


def _noi_duoc(x, uid):
    """Đúng mật khẩu nhưng ở nước ngoài và chưa được mở: không cho vào, báo ngay vì có người đang cầm mật khẩu."""
    from . import cua_vao
    if cua_vao.vao_duoc(x.ip, uid):
        return True
    cua_vao.bao_lo_mk(uid, x.ip)
    return False


@route('POST', '/tt/api/vao', mo=True)
def vao(x):
    ten = chuoi(x.body.get('ten_dang_nhap'), 100).lower()
    tim = lambda t: one(x.db.execute('SELECT id,mk,vai_he_thong FROM tai_khoan WHERE ten_dang_nhap=? AND hoat_dong=1', (t,)))
    u = tim(ten)
    if not u and _so_dt(ten):  # 0912 345 678 và +84912345678 là một; đếm lần sai cũng chung một tên
        ten = _so_dt(ten)
        u = tim(ten)
    if not kiem_mk(x.ip, ten, x.body.get('mat_khau'), u and u['mk'], u and u['id']):
        raise Loi(_sai_noi(x.ip), 401)
    if not _noi_duoc(x, u['id']):
        raise Loi(_sai_noi(x.ip), 401)
    if ns_nghi_khoa.dang_khoa(u):
        raise Loi('Đã qua ngày làm việc cuối cùng nên tài khoản này đã khóa. Nếu chưa đúng, nhờ Quản trị nhân sự kiểm tra hồ sơ', 403)
    if mk_can_doi(u['mk']):  # nâng cách băm lên mức mới, người dùng không phải làm gì. Đang có người đổi mật khẩu thì thôi
        x.db.execute('UPDATE tai_khoan SET mk=? WHERE id=? AND mk=?', (bam_mk(str(x.body['mat_khau'])[:200]), u['id'], u['mk']))
    nhat_ky(u['id'], 'Đăng nhập', f'Từ máy {x.ip}')
    la = _may_la(x, u['id'])
    tao_phien(x, u['id'])
    if la:
        thong_bao.bao('may_la', [u['id']], 'Tài khoản vừa đăng nhập ở máy lạ', f"{x.may or 'Máy chưa rõ'}, lúc {bay_gio()[11:16]}. Không phải bạn thì đăng xuất máy đó rồi đổi mật khẩu ngay.",
                      'thong-bao?may=1', 'Xem máy đang vào', 'Tài khoản')


@route('POST', '/tt/api/ra')
def ra(x):
    x.db.execute('DELETE FROM phien WHERE ma_bam=?', (bam_tk(x.tk),))
    x.cookie = ''


@route('POST', '/tt/api/doi-mk')
def doi_mk(x):
    luu = x.db.execute('SELECT mk FROM tai_khoan WHERE id=?', (x.user['id'],)).fetchone()[0]
    if not kiem_mk(x.ip, x.user['ten_dang_nhap'], x.body.get('cu'), luu, x.user['id'], da_vao=True):
        raise Loi('Mật khẩu hiện tại chưa đúng')
    mk = mat_khau(x.body.get('moi'), x.user['vai_he_thong'], x.user['ten_dang_nhap'], x.user['ten'])
    with ghi() as d:
        sua(d, 'tai_khoan', x.user['id'], dict(mk=mk))
        d.execute('DELETE FROM phien WHERE tai_khoan_id=? AND ma_bam<>?', (x.user['id'], bam_tk(x.tk)))
        nhat_ky(x.user['id'], 'Đổi mật khẩu')


def _anh_gioi(b):
    """Phần avatar, giới tính có gửi lên, đã kiểm."""
    o = {}
    if 'anh' in b:
        o['anh'] = anh.hop_le(b['anh'])
    if 'gioi' in b:
        if b['gioi'] not in GIOI:
            raise Loi('Giới tính chưa đúng')
        o['gioi'] = b['gioi']
    return o


@route('GET', '/tt/api/toi/ho-so')
def ho_so_toi(x):
    u = x.user
    return {k: u[k] for k in ('ten', 'ten_dang_nhap', 'anh', 'gioi')} | ns_ho_so.ca_nhan(u['id'])[u['id']] | {'mk_it': cai_dat_ht.mk_it(u['vai_he_thong'])}


@route('POST', '/tt/api/toi/anh')  # trang mở từ trước bản này còn gọi
@route('POST', '/tt/api/toi/ho-so')
def luu_ho_so_toi(x):
    """Mỗi người tự đổi avatar, giới tính, email, ngày sinh của chính mình. Tên và tên đăng nhập thì không."""
    if 'ten_dang_nhap' in x.body and x.body['ten_dang_nhap'] != x.user['ten_dang_nhap']:
        raise Loi('Không tự đổi được tên đăng nhập. Cần đổi thì nhờ quản trị nhân sự', 403)
    o, rieng = _anh_gioi(x.body), ns_ho_so.doc_ca_nhan(x.body)
    if not o and not rieng:
        raise Loi('Chưa có gì để lưu')
    o = {k: v for k, v in o.items() if v != x.user[k]}
    if o:
        sua(x.db, 'tai_khoan', x.user['id'], o)
    doi = [{'anh': 'avatar', 'gioi': 'giới tính'}[k] for k in o] + ns_ho_so.luu_ca_nhan(x.user['id'], rieng)
    if doi:
        nhat_ky(x.user['id'], 'Tự sửa thông tin', ', '.join(doi))
    return {'loi': [l for v in cho_trong(x.user['id']) if o and v['mo'] == 1 for l in _dat(v, o)]}


# ---------- Nhân sự ----------
def nguoi_cua(ma):
    """Người trong dự án: {'ds': {id: người}, 'vai_tro': [...]}; dự án tắt thì {'loi': câu báo}."""
    try:
        d = du_an.goi(ma, 'GET', '/noi-bo/nguoi', cho=5)
        return {'ds': {n['id']: n for n in d.get('ds', [])}, 'vai_tro': d.get('vai_tro', [])}
    except Loi as e:
        return {'loi': e.msg}


def lay_tk(x, id_, dung_minh=True):
    """Tài khoản sẽ bị sửa, đã kiểm người gọi có quyền sửa."""
    t = one(x.db.execute('SELECT id,ten,ten_dang_nhap,vai_he_thong,hoat_dong,anh,gioi FROM tai_khoan WHERE id=? AND ai=\'\'', (so_nguyen(id_, 'Tài khoản'),)))  # nhân sự AI không sửa, không mở khóa, không đặt mật khẩu được
    if not t:
        raise Loi('Không có tài khoản này', 404)
    if not x.la('chu') and t['vai_he_thong'] != 'thanh_vien':
        raise Loi('Chỉ Chủ hệ thống sửa được tài khoản này', 403)
    if not dung_minh and t['id'] == x.user['id']:
        raise Loi('Không tự làm việc này với tài khoản của mình')
    return t


def cho_trong(uid, mo=1):
    return rows(nen.db().execute("""SELECT v.du_an_id,v.nguoi_id,v.mo,v.cho_khoa,d.ma,d.ten,d.bat FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id
        WHERE v.tai_khoan_id=? AND v.mo>=? ORDER BY d.thu_tu,d.id""", (uid, mo)))


def vai_nhay(n, vai):
    """Vai chỉ Chủ hệ thống được cấp hay đụng tới: Quản lý, hoặc xem được khách cả đội. Dự án chưa trả cờ xem_het thì coi là có."""
    return vai == 'quanly' or next((v for v in n['vai_tro'] if v['id'] == vai), {}).get('xem_het') is not False


def chan_vai_nhay(x, n, vai, ai, viec, o=''):
    if vai_nhay(n, vai) and not x.la('chu'):
        ten = next((v['ten'] for v in n['vai_tro'] if v['id'] == vai), vai)
        raise Loi(f"{ai} là {ten}{o}, xem được khách cả đội. Chỉ Chủ hệ thống {viec}", 403)


def chan_quan_ly(x, t, viec):
    """Người của nhân sự không được làm `viec` với ai đang giữ vai nhạy ở một dự án. Dự án tắt thì không biết chắc nên cũng chặn."""
    if x.la('chu'):
        return
    for v in cho_trong(t['id'], 0):
        if v['nguoi_id']:
            n = nguoi_cua(v['ma'])
            if 'loi' in n:
                raise Loi(f"{n['loi']}, chưa kiểm được vai trò của người này. Thử lại khi dự án mở, hoặc nhờ Chủ hệ thống", 503)
            if v['nguoi_id'] in n['ds']:
                chan_vai_nhay(x, n, n['ds'][v['nguoi_id']]['role'], t['ten'], viec, f" ở dự án {v['ten']}")


def ho_so_chu(ma):
    """Mã hồ sơ trong dự án của mọi Chủ hệ thống."""
    return [r[0] for r in nen.db().execute("""SELECT v.nguoi_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id JOIN tai_khoan t ON t.id=v.tai_khoan_id
        WHERE d.ma=? AND t.vai_he_thong='chu' AND v.nguoi_id IS NOT NULL""", (ma,))]


def con_chu(d, tru):
    if not d.execute("SELECT 1 FROM tai_khoan WHERE vai_he_thong='chu' AND hoat_dong=1 AND id<>?", (tru,)).fetchone():
        raise Loi('Phải còn ít nhất một Chủ hệ thống đang hoạt động')


@route('GET', '/tt/api/nhan-su', vai=QL)
def nhan_su(x):
    da = [d for d in du_an.danh_sach() if d['trang_thai'] != 'thieu']
    trong = dict(zip([d['ma'] for d in da], kho.map(nguoi_cua, [d['ma'] for d in da])))
    tv = {}
    for v in rows(x.db.execute('SELECT v.tai_khoan_id,v.nguoi_id,v.mo,d.ma FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.mo>0 ORDER BY d.thu_tu,d.id')):
        n = trong.get(v['ma'], {})
        ng = n.get('ds', {}).get(v['nguoi_id']) if v['mo'] == 1 else None
        tv.setdefault(v['tai_khoan_id'], []).append({
            'ma': v['ma'], 'nguoi_id': v['nguoi_id'], 'chi_xem': v['mo'] == 2, 'vai_tro': ng['role'] if ng else '', 'so_khach': ng.get('so_khach', 0) if ng else None,
            'khoa': bool(ng) and not ng['active'], 'chi_chu': bool(ng) and not x.la('chu') and vai_nhay(n, ng['role'])})
    da_noi = {(r[0], r[1]) for r in x.db.execute('SELECT d.ma,v.nguoi_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.nguoi_id IS NOT NULL')}
    tk = rows(x.db.execute('SELECT id,ten,ten_dang_nhap,vai_he_thong,hoat_dong,vao_luc,anh,gioi FROM tai_khoan WHERE ai=\'\' ORDER BY hoat_dong DESC,ten'))
    rieng = ns_ho_so.ca_nhan()
    for t in tk:
        t['du_an'] = tv.get(t['id'], [])
        t |= {k: rieng[t['id']][k] for k in ns_ho_so.CA_NHAN}
        t['kieu_cu'] = kieu_cu(t['ten_dang_nhap'])
        t['sua'] = x.la('chu') or t['vai_he_thong'] == 'thanh_vien'
    return {'ds': tk, 'vai': [[k, v] for k, v in VAI.items() if x.la('chu') or k == 'thanh_vien'], 'du_an': [
        {'ma': d['ma'], 'ten': d['ten'], 'logo': f"/tt/logo/{d['ma']}" if du_an.logo(d['ma']) else '', 'loi': trong[d['ma']].get('loi', ''), 'vai_tro': [v for v in trong[d['ma']].get('vai_tro', []) if x.la('chu') or not vai_nhay(trong[d['ma']], v['id'])],
         'ten_vai_tro': {v['id']: v['ten'] for v in trong[d['ma']].get('vai_tro', [])},
         'chua_noi': sum(1 for i, n in trong[d['ma']].get('ds', {}).items() if n['active'] and not n.get('mau') and (d['ma'], i) not in da_noi)} for d in da]}


@route('POST', '/tt/api/nhan-su/luu', vai=QL)
def luu(x):
    """Thêm hoặc sửa một người, một lần cho mọi thứ: {id?, ten, ten_dang_nhap, vai_he_thong, mat_khau (khi thêm), anh?, gioi?, email?, ngay_sinh?,
    du_an?: {ma: vai trò | '__xem' | '' (rút)}, giao_cho?: {ma: hồ sơ nhận khách, 0 = chia sau}}. du_an chỉ cần nêu dự án có đổi.
    Kiểm hết quyền và dữ liệu ở mọi dự án rồi mới ghi. Lúc ghi mà một dự án hỏng thì các phần khác vẫn lưu:
    trả {id, da_luu: [...], loi: [...], bao: [...]}. Tài khoản mới có luôn hồ sơ nhân viên, vai Chủ thì không phải chấm công (ns_tu_ho_so). Dự án đang tắt thì nhận tên, avatar mới khi mở lại (khoa_bu)."""
    b, t = x.body, None
    if b.get('id'):
        t = lay_tk(x, b['id'])
    ten, dn, vai = chuoi(b.get('ten'), 80), ten_dn(b.get('ten_dang_nhap'), t['ten_dang_nhap'] if t else ''), b.get('vai_he_thong') or 'thanh_vien'
    if not ten:
        raise Loi('Nhập tên nhân viên')
    if t and dn != t['ten_dang_nhap']:
        if t['id'] == x.user['id'] and not (x.la('chu') and kieu_cu(t['ten_dang_nhap'])):  # Chủ được đổi đúng một lần, từ tên kiểu cũ
            raise Loi('Không tự đổi được tên đăng nhập của mình', 403)
        chan_quan_ly(x, t, 'đổi được tên đăng nhập')
    if vai not in VAI or (vai != 'thanh_vien' and not x.la('chu')):
        raise Loi('Chỉ Chủ hệ thống cấp được vai này', 403)
    o, rieng = dict(ten=ten, ten_dang_nhap=dn, vai_he_thong=vai, **_anh_gioi(b)), ns_ho_so.doc_ca_nhan(b)
    if not t and '@' in dn and not rieng.get('email'):
        rieng['email'] = dn
    muon = b.get('du_an') or {}
    if not isinstance(muon, dict) or len(muon) > 200:
        raise Loi('Danh sách dự án chưa đúng')
    mk = mat_khau(b.get('mat_khau'), vai, dn, ten) if not t else None
    with _lam:
        buoc = []
        for ma, v in muon.items():
            da = du_an.theo_ma(ma)
            try:
                lam = _du_tinh(x, t, vai, da, str(v or ''), b.get('giao_cho'))
            except Loi as e:
                raise Loi(f"{da['ten']}: {e.msg}. Chưa lưu gì", e.code) from None
            if lam:
                buoc.append((da, lam))
        with ghi() as d:
            if d.execute('SELECT 1 FROM tai_khoan WHERE ten_dang_nhap=? AND id<>?', (dn, t['id'] if t else 0)).fetchone():
                raise Loi('Tên đăng nhập này đã có người dùng')
            if t:
                if t['vai_he_thong'] == 'chu' and vai != 'chu' and t['hoat_dong']:
                    con_chu(d, t['id'])
                sua(d, 'tai_khoan', t['id'], o)
                doi = [f'{ten_cot}: {t[k]} thành {o[k]}' for k, ten_cot in (('ten', 'Tên'), ('ten_dang_nhap', 'Tên đăng nhập'), ('vai_he_thong', 'Vai')) if t[k] != o[k]]
                doi += [chu for k, chu in (('anh', 'Đổi avatar'), ('gioi', 'Đổi giới tính')) if k in o and t[k] != o[k]]
                if doi:
                    nhat_ky(x.user['id'], 'Sửa tài khoản', f"{ten}. {'; '.join(doi)}")
                uid = t['id']
            else:
                goi_thue.con_cho(d)
                uid = chen(d, 'tai_khoan', {**o, 'mk': mk, 'tao': bay_gio()})
                nhat_ky(x.user['id'], 'Thêm tài khoản', f'{ten} ({dn}), {VAI[vai]}')
        doi = ns_ho_so.luu_ca_nhan(uid, rieng)
        if t and doi:
            nhat_ky(x.user['id'], 'Sửa tài khoản', f"{ten}. Đổi {', '.join(doi)}")
        if t and dn != t['ten_dang_nhap'] and uid != x.user['id']:
            thong_bao.bao('cong_ty', [uid], 'Tên đăng nhập của bạn đã đổi', f'Lần đăng nhập sau, dùng {dn}. Mật khẩu giữ nguyên.', '', '', 'Tài khoản')
        moi = {'anh': '', 'gioi': '', **(t or {}), **o, 'id': uid}
        da_luu, xong, loi = ['Tài khoản'], set(), []
        for da, lam in buoc:
            try:
                kq = lam(moi)
            except Loi as e:
                kq = [f"{da['ten']}: {e.msg}"]
            loi += kq
            if all(isinstance(l, Bao) for l in kq):
                da_luu.append(da['ten'])
                xong.add(da['ma'])
    loi += [Bao(c) for c in ns_tu_ho_so.theo_tai_khoan(x.user['id'], moi, t and t['vai_he_thong'])]
    if t:  # tên, avatar, giới tính trong từng dự án đi theo; dự án vừa đổi vai trò đã nhận rồi
        doi = {k2: moi[k] for k, k2 in (('ten', 'name'), ('anh', 'anh'), ('gioi', 'gioi')) if t[k] != moi[k]}
        for v in cho_trong(uid):
            if doi and v['mo'] == 1 and v['ma'] not in xong:
                loi += _dat(v, doi)
    return {'id': uid, 'da_luu': da_luu, 'loi': [l for l in loi if not isinstance(l, Bao)], 'bao': [l for l in loi if isinstance(l, Bao)]}


@route('POST', '/tt/api/nhan-su/mk', vai=QL)
def dat_lai_mk(x):
    t = lay_tk(x, x.body.get('id'), dung_minh=False)
    chan_quan_ly(x, t, 'đặt lại được mật khẩu')
    mk = mat_khau(x.body.get('mat_khau'), t['vai_he_thong'], t['ten_dang_nhap'], t['ten'])
    with ghi() as d:
        sua(d, 'tai_khoan', t['id'], dict(mk=mk))
        noi_rieng.khoa_lai(d, t['id'])  # ghi chú nói chuyện riêng cũ chờ người kia xác nhận
        d.execute('DELETE FROM phien WHERE tai_khoan_id=?', (t['id'],))
        nhat_ky(x.user['id'], 'Đặt lại mật khẩu', t['ten'])


class Bao(str):
    """Câu báo cho biết, không phải lỗi cần làm lại."""


def _dat(v, doi, ds=None):
    """Sửa hồ sơ người trong dự án v, giữ nguyên các mục không nêu. Trả [] hoặc [câu báo lỗi]."""
    try:
        if ds is None:
            n = nguoi_cua(v['ma'])
            if 'loi' in n:
                raise Loi(n['loi'], 503)
            ds = n['ds']
        cu = ds.get(v['nguoi_id'])
        if not cu:
            raise Loi('Hồ sơ người này không còn trong dự án')
        kq = du_an.goi(v['ma'], 'POST', '/noi-bo/nguoi', {'id': cu['id'], 'name': cu['name'], 'role': cu['role'], 'active': cu['active'], **doi})
        return [Bao(f"{v['ten']}: hồ sơ do dự án khóa nên vẫn khóa. Mở ở Cài đặt, Nhân viên của dự án đó")] if (kq or {}).get('giu_khoa') else []
    except Loi as e:
        if doi.get('active') == 0 and e.code >= 500:  # dự án tắt: khóa bù khi nó mở lại
            nen.db().execute('UPDATE thanh_vien SET cho_khoa=1 WHERE du_an_id=? AND nguoi_id=?', (v['du_an_id'], v['nguoi_id']))
            return [Bao(f"{v['ten']}: đang tắt, hồ sơ sẽ tự khóa khi dự án mở lại. Người này đã không vào được nữa")]
        if 'active' not in doi and e.code >= 500:
            nen.db().execute('UPDATE thanh_vien SET cho_gui=1 WHERE du_an_id=? AND nguoi_id=?', (v['du_an_id'], v['nguoi_id']))
            return [Bao(f"{v['ten']}: đang tắt, tên và avatar mới sẽ tự sang khi dự án mở lại")]
        return [f"{v['ten']}: {e.msg}"]


def khoa_bu(ma):
    """Dự án vừa mở: khóa nốt hồ sơ của những người bị khóa lúc nó đang tắt, gửi nốt tên và avatar đổi lúc đó.
    Lúc khóa không đếm được khách nên chưa hỏi giao cho ai: còn khách đứng tên thì báo người quản tài khoản."""
    for v in rows(nen.db().execute("""SELECT v.du_an_id,v.nguoi_id,d.ma,d.ten,t.ten ten_nguoi,t.anh,t.gioi FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id
            JOIN tai_khoan t ON t.id=v.tai_khoan_id WHERE d.ma=? AND v.cho_gui=1""", (ma,))):
        if not _dat(v, {'name': v['ten_nguoi'], 'anh': v['anh'], 'gioi': v['gioi']}):
            nen.db().execute('UPDATE thanh_vien SET cho_gui=0 WHERE du_an_id=? AND nguoi_id=?', (v['du_an_id'], v['nguoi_id']))
    ds = rows(nen.db().execute("""SELECT v.du_an_id,v.nguoi_id,v.tai_khoan_id,d.ma,d.ten,t.ten ten_nguoi FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id JOIN tai_khoan t ON t.id=v.tai_khoan_id WHERE d.ma=? AND v.cho_khoa=1""", (ma,)))
    n = nguoi_cua(ma) if ds else {}
    if 'loi' in n:  # chưa trả lời: lượt gom số sau thử lại
        return
    for v in ds:
        if not _dat(v, {'active': 0}, n['ds']):
            nen.db().execute('UPDATE thanh_vien SET cho_khoa=0 WHERE du_an_id=? AND nguoi_id=?', (v['du_an_id'], v['nguoi_id']))
            if so := n['ds'][v['nguoi_id']].get('so_khach'):
                thong_bao.bao('cong_ty', thong_bao.vai('chu', *QL), f"{v['ten']}: còn {so} khách đứng tên người đã khóa", f"{v['ten_nguoi']} bị khóa lúc dự án đang tắt nên chưa chọn được người nhận khách. Chia lại để khách có người chăm.", 'nhan-su', 'Mở Tài khoản', 'Tài khoản', khoa=f"khach-khoa:{v['du_an_id']}:{v['nguoi_id']}:{nen.hom_nay()}", muc='lam')


def _con_khach(v):
    """Khách đang giữ ở một dự án và những người nhận thay được."""
    n = nguoi_cua(v['ma'])
    ng = n.get('ds', {}).get(v['nguoi_id'], {})
    return {'ma': v['ma'], 'ten': v['ten'], 'loi': n.get('loi', ''), 'so_khach': ng.get('so_khach') or 0, 'nguoi': [
        {'id': i, 'ten': k['name']} for i, k in n.get('ds', {}).items() if k['active'] and i != v['nguoi_id'] and not k.get('mau')]}


def _nguoi_nhan(ds, giao):
    """{ma: users.id nhận khách}. Còn khách mà chưa trả lời thì báo; trả lời 0 = để nguyên, chia sau."""
    if not isinstance(giao, dict):
        giao = {}
    kq = {}
    for k in ds:
        if not k['so_khach']:
            continue
        if k['ma'] not in giao:
            raise Loi(f"Còn {k['so_khach']} khách ở {k['ten']}. Chọn người nhận trước", 409)
        if giao[k['ma']]:
            n = so_nguyen(giao[k['ma']], 'Người nhận')
            if n not in [g['id'] for g in k['nguoi']]:
                raise Loi(f"Người nhận khách ở {k['ten']} chưa đúng")
            kq[k['ma']] = n
    return kq


@route('GET', '/tt/api/nhan-su/khach', vai=QL)
def con_khach(x):
    """?id=&ma= : số khách người này đang giữ, theo dự án (bỏ trống ma = mọi dự án)."""
    t = lay_tk(x, x.q.get('id'))
    return {'ds': list(kho.map(_con_khach, [v for v in cho_trong(t['id']) if v['mo'] == 1 and x.q.get('ma') in (None, '', v['ma'])]))}


@route('POST', '/tt/api/nhan-su/khoa', vai=QL)
def khoa(x):
    t = lay_tk(x, x.body.get('id'), dung_minh=False)
    chan_quan_ly(x, t, 'khóa được')
    vs = [v for v in cho_trong(t['id']) if v['mo'] == 1]
    giao = _nguoi_nhan(list(kho.map(_con_khach, vs)), x.body.get('giao_cho'))
    with ghi() as d:  # khóa ở Trung tâm trước: mất quyền vào mọi nơi ngay, dù dự án có trả lời hay không
        if t['vai_he_thong'] == 'chu':
            con_chu(d, t['id'])
        sua(d, 'tai_khoan', t['id'], dict(hoat_dong=0))
        d.execute('DELETE FROM phien WHERE tai_khoan_id=?', (t['id'],))
        nhat_ky(x.user['id'], 'Khóa tài khoản', t['ten'])
    loi = []
    for v in vs:
        loi += _dat(v, {'active': 0, **({'giao_cho': giao[v['ma']]} if v['ma'] in giao else {})})
        if v['ma'] in giao:
            nhat_ky(x.user['id'], 'Chuyển khách khi khóa', f"{t['ten']}, hồ sơ nhận số {giao[v['ma']]}", v['ma'])
    return {'loi': loi}


@route('POST', '/tt/api/nhan-su/chia-khach', vai=QL)
def chia_khach(x):
    """{id, giao_cho: {mã dự án: người nhận, 0 là để sau}}: chia khách còn đứng tên một tài khoản đã khóa. Trả {loi, con: số khách còn lại}."""
    t = lay_tk(x, x.body.get('id'), dung_minh=False)
    if t['hoat_dong']:
        raise Loi('Tài khoản này đang dùng. Chia khách của người đang làm thì làm trong dự án', 409)
    chan_quan_ly(x, t, 'chia khách được')
    with _lam:  # hai người cùng bấm: người sau đếm lại, không còn khách thì dừng
        vs = {v['ma']: v for v in cho_trong(t['id']) if v['mo'] == 1}
        ds = list(kho.map(_con_khach, vs.values()))
        giao, loi = _nguoi_nhan(ds, x.body.get('giao_cho')), [f"{k['ten']}: {k['loi']}, chưa chia được khách ở đó" for k in ds if k['loi']]
        if not giao:
            raise Loi('. '.join(loi) or ('Chọn người nhận khách' if any(k['so_khach'] for k in ds) else 'Người này không còn khách nào cần chia'), 409)
        con = {k['ma']: k['so_khach'] for k in ds}
        for ma, nhan in giao.items():
            if _dat(vs[ma], {'active': 0, 'giao_cho': nhan}):
                loi.append(f"{vs[ma]['ten']}: chưa chia được khách, thử lại sau ít phút")
                continue
            nhat_ky(x.user['id'], 'Chia khách của người đã khóa', f"{t['ten']}, {con[ma]} khách, hồ sơ nhận số {nhan}", ma)
            con[ma] = 0
    return {'loi': loi, 'con': sum(con.values())}


@route('POST', '/tt/api/nhan-su/mo', vai=QL)
def mo(x):
    t = lay_tk(x, x.body.get('id'), dung_minh=False)
    chan_quan_ly(x, t, 'mở khóa được')
    if ngay := ns_nghi_khoa.da_nghi(t['id']):
        raise Loi(f"{t['ten']} đã ghi nghỉ việc, ngày cuối {'/'.join(reversed(ngay.split('-')))}. Vào hồ sơ nhân viên bấm Ghi đi làm lại trước, rồi mới mở khóa", 409)
    with ghi() as d:
        if not t['hoat_dong']:
            goi_thue.con_cho(d)
        sua(d, 'tai_khoan', t['id'], dict(hoat_dong=1))
        d.execute('UPDATE thanh_vien SET cho_khoa=0 WHERE tai_khoan_id=? AND mo=1', (t['id'],))
        nhat_ky(x.user['id'], 'Mở khóa tài khoản', t['ten'])
    loi = []
    for v in cho_trong(t['id']):
        if v['mo'] == 1:
            loi += _dat(v, {'active': 1, 'mo_lai': True})
    return {'loi': [l for l in loi if not isinstance(l, Bao)], 'bao': [l for l in loi if isinstance(l, Bao)]}


def _vai_hop_le(x, n, vai):
    if vai not in [v['id'] for v in n['vai_tro']]:
        raise Loi('Chọn vai trò trong dự án')
    if vai_nhay(n, vai) and not x.la('chu'):
        raise Loi('Vai trò này xem được khách cả đội. Chỉ Chủ hệ thống cấp được', 403)


def _nguoi_mo(ma):
    n = nguoi_cua(ma)
    if 'loi' in n:
        raise Loi(n['loi'], 503)
    return n


def _du_tinh(x, t, vai_ht, da, vai, giao, ep=False):
    """Kiểm trước việc đặt vai trò của t (None = tài khoản sắp tạo) ở dự án da. vai: mã vai trò, XEM, hoặc '' = rút.
    Không có gì đổi thì trả None; được phép thì trả hàm lam(tài khoản) để ghi, hàm này trả danh sách câu báo hoặc ném Loi."""
    v = next((v for v in cho_trong(t['id'], 0) if v['ma'] == da['ma']), None) if t else None
    mo_ = v['mo'] if v else 0
    if vai and t and not t['hoat_dong']:
        raise Loi('Tài khoản đang khóa. Mở khóa trước')
    if vai in ('', XEM):
        if vai and vai_ht not in ('lanh_dao', 'ke_toan'):
            raise Loi('Chọn vai trò trong dự án')
        muc = 2 if vai else 0
        if mo_ == muc:
            return None
        if mo_ == 1 and not x.la('chu'):
            n = _nguoi_mo(da['ma'])
            if v['nguoi_id'] in n['ds']:
                chan_vai_nhay(x, n, n['ds'][v['nguoi_id']]['role'], t['ten'], 'rút được')
        nhan = _nguoi_nhan([_con_khach(v)], giao) if mo_ == 1 else {}

        def lam(tk):  # đóng cửa vào trước rồi mới khóa hồ sơ: dự án có trả lời hay không cũng mất quyền ngay
            _ghi_tv(tk['id'], da['id'], v and v['nguoi_id'], muc)
            if mo_ == 1:
                nhat_ky(x.user['id'], 'Rút khỏi dự án', tk['ten'] + (f", khách giao cho hồ sơ số {nhan[da['ma']]}" if nhan else ''), da['ma'])
            if muc or mo_ == 2:
                nhat_ky(x.user['id'], 'Cho xem tổng quan' if muc else 'Rút khỏi dự án', tk['ten'], da['ma'])
            return _dat(v, {'active': 0, **({'giao_cho': nhan[da['ma']]} if nhan else {})}) if mo_ == 1 else []
        return lam
    n = _nguoi_mo(da['ma'])
    cu = n['ds'].get(v['nguoi_id']) if v and v['nguoi_id'] else None
    if mo_ == 1 and cu and cu['role'] == vai and not ep:
        return None
    _vai_hop_le(x, n, vai)
    if cu:
        chan_vai_nhay(x, n, cu['role'], 'Người này', 'đổi được')
    ten_vai = next(r['ten'] for r in n['vai_tro'] if r['id'] == vai)

    def lam(tk):
        o = {'name': tk['ten'], 'role': vai, 'active': 1, 'anh': tk['anh'], 'gioi': tk['gioi'], **({'id': cu['id']} if cu else {})}
        nid = du_an.goi(da['ma'], 'POST', '/noi-bo/nguoi', o).get('id') or (cu and cu['id'])
        _ghi_tv(tk['id'], da['id'], so_nguyen(nid, 'Hồ sơ dự án trả về'), 1)
        nhat_ky(x.user['id'], 'Đổi vai trò trong dự án' if mo_ == 1 else 'Thêm vào dự án', f"{tk['ten']}: {ten_vai}", da['ma'])
        return []
    return lam


@route('POST', '/tt/api/nhan-su/du-an', vai=QL)
def vao_ra(x):
    """Thêm vào dự án hoặc đổi vai trò. {id, ma, vai_tro}; vai_tro='' chỉ dùng cho Lãnh đạo: xem tổng quan, không vào dự án."""
    t, da, vai = lay_tk(x, x.body.get('id')), du_an.theo_ma(x.body.get('ma')), str(x.body.get('vai_tro') or '')
    with _lam:
        if not vai and any(v['ma'] == da['ma'] and v['mo'] == 1 for v in cho_trong(t['id'])):
            raise Loi('Rút người này khỏi dự án trước, rồi cấp lại chỉ xem tổng quan')
        lam = _du_tinh(x, t, t['vai_he_thong'], da, vai or XEM, {}, ep=True)
        if lam:
            lam(t)


def _ghi_tv(tid, did, nid, mo_):
    nen.db().execute("""INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,?)
        ON CONFLICT(tai_khoan_id,du_an_id) DO UPDATE SET nguoi_id=excluded.nguoi_id, mo=excluded.mo, cho_khoa=0""", (tid, did, nid, mo_))


@route('POST', '/tt/api/nhan-su/rut', vai=QL)
def rut(x):
    t, da = lay_tk(x, x.body.get('id')), du_an.theo_ma(x.body.get('ma'))
    with _lam:
        lam = _du_tinh(x, t, t['vai_he_thong'], da, '', x.body.get('giao_cho'))
        if not lam:
            raise Loi('Người này không ở trong dự án')
        return {'loi': lam(t)}


# ---------- Nối tài khoản cũ của dự án ----------
def _chua_noi(da):
    n = _nguoi_mo(da['ma'])
    noi = {r[0] for r in nen.db().execute('SELECT nguoi_id FROM thanh_vien WHERE du_an_id=? AND nguoi_id IS NOT NULL', (da['id'],))}
    return n, {i: k for i, k in n['ds'].items() if i not in noi and k['active'] and not k.get('mau')}


@route('GET', '/tt/api/nhan-su/cu', vai=QL)
def cu(x):
    da = du_an.theo_ma(x.q.get('ma'))
    n, ds = _chua_noi(da)
    ten = {v['id']: v['ten'] for v in n['vai_tro']}
    co = {r[0] for r in x.db.execute('SELECT ten_dang_nhap FROM tai_khoan')}
    return {'ds': [{'id': i, 'ten': k['name'], 'ten_dang_nhap': k.get('username') or '', 'vai_tro': ten.get(k['role'], k['role']), 'so_khach': k.get('so_khach', 0),
                    'anh': k.get('anh', ''), 'gioi': k.get('gioi', ''), 'co_mk': bool(k.get('co_mk')), 'trung': (k.get('username') or '') in co, 'chi_chu': vai_nhay(n, k['role']) and not x.la('chu')} for i, k in ds.items()],
            'tai_khoan': _tk_noi(x, da, n, ten)}


def _tk_noi(x, da, n, ten):
    """Tài khoản có thể là chủ của hồ sơ cũ. Người đã có hồ sơ ở dự án này thì phải gộp, chỉ Chủ thấy; ho_so = hồ sơ đang dùng."""
    kq = []
    for t in rows(x.db.execute("""SELECT t.id,t.ten,t.ten_dang_nhap,t.anh,t.gioi,v.nguoi_id,v.mo FROM tai_khoan t LEFT JOIN thanh_vien v ON v.tai_khoan_id=t.id AND v.du_an_id=?
            WHERE t.hoat_dong=1 AND (? OR (t.vai_he_thong='thanh_vien' AND v.nguoi_id IS NULL)) ORDER BY t.ten""", (da['id'], x.la('chu')))):
        nid, mo_ = t.pop('nguoi_id'), t.pop('mo')
        h = n['ds'].get(nid)
        t['ho_so'] = {'vai_tro': ten.get(h['role'], h['role']), 'so_khach': h.get('so_khach') or 0, 'dung': mo_ == 1 and bool(h['active'])} if h else None
        kq.append(t)
    return kq


@route('POST', '/tt/api/nhan-su/gop', vai=('chu',))
def gop(x):
    """{ma, nguoi_id, tai_khoan_id}: hồ sơ cũ chưa nối và hồ sơ đang dùng của tài khoản là một người.
    Khách, việc dang dở sang hồ sơ đang dùng, hồ sơ cũ bị khóa, lịch sử giữ nguyên."""
    t, da = lay_tk(x, x.body.get('tai_khoan_id')), du_an.theo_ma(x.body.get('ma'))
    with _lam:
        n, ds = _chua_noi(da)
        cu_ = ds.get(so_nguyen(x.body.get('nguoi_id'), 'Hồ sơ'))
        if not cu_:
            raise Loi('Hồ sơ này đã được nối hoặc đang khóa trong dự án')
        v = next((v for v in cho_trong(t['id']) if v['ma'] == da['ma'] and v['mo'] == 1), None)
        if not v or not n['ds'].get(v['nguoi_id'], {}).get('active'):
            raise Loi(f"{t['ten']} chưa có hồ sơ đang dùng ở {da['ten']}. Thêm vào dự án trước rồi gộp")
        du_an.goi(da['ma'], 'POST', '/noi-bo/nguoi', {'id': cu_['id'], 'name': cu_['name'], 'role': cu_['role'], 'active': 0, 'giao_cho': v['nguoi_id'], 'gop': True}, cho=60)
        nhat_ky(x.user['id'], 'Gộp hồ sơ trùng', f"{cu_['name']} (hồ sơ số {cu_['id']}, {cu_.get('so_khach') or 0} khách) vào {t['ten']} (hồ sơ số {v['nguoi_id']})", da['ma'])


@route('POST', '/tt/api/nhan-su/noi', vai=QL)
def noi(x):
    """{ma, nguoi_id, tai_khoan_id} nối vào tài khoản đã có; hoặc {ma, nguoi_id, ten, ten_dang_nhap, giu_mk | mat_khau} tạo tài khoản mới."""
    b, da = x.body, du_an.theo_ma(x.body.get('ma'))
    with _lam:
        n, ds = _chua_noi(da)
        ng = ds.get(so_nguyen(b.get('nguoi_id'), 'Hồ sơ'))
        if not ng:
            raise Loi('Hồ sơ này đã được nối hoặc đang khóa trong dự án')
        chan_vai_nhay(x, n, ng['role'], ng['name'], 'nối được')
        if b.get('tai_khoan_id'):
            t = lay_tk(x, b['tai_khoan_id'])
            if not t['hoat_dong']:
                raise Loi('Tài khoản đang khóa')
            v = one(x.db.execute('SELECT nguoi_id FROM thanh_vien WHERE tai_khoan_id=? AND du_an_id=?', (t['id'], da['id'])))
            if v and v['nguoi_id']:
                raise Loi(f"{t['ten']} đã có hồ sơ khác trong dự án này" + ('. Nếu là cùng một người, hãy gộp hồ sơ' if x.la('chu') else ''))
            if t['anh'] or t['gioi']:
                du_an.goi(da['ma'], 'POST', '/noi-bo/nguoi', {**{k: ng[k] for k in ('id', 'name', 'role', 'active')}, **{k: t[k] for k in ('anh', 'gioi') if t[k]}})
            _ghi_tv(t['id'], da['id'], ng['id'], 1)
            nhat_ky(x.user['id'], 'Nối hồ sơ cũ', f"{ng['name']} vào tài khoản {t['ten']}", da['ma'])
            return {'id': t['id']}
        ten, dn = chuoi(b.get('ten'), 80), ten_dn(b.get('ten_dang_nhap'))
        if not ten:
            raise Loi('Nhập tên nhân viên')
        if b.get('giu_mk'):
            mk = du_an.goi(da['ma'], 'GET', f"/noi-bo/mk?id={ng['id']}").get('pw') or ''
            if not re.fullmatch(r'[0-9a-f]{32}\$[0-9a-f]{128}', mk):
                raise Loi('Không lấy được mật khẩu cũ. Hãy đặt mật khẩu mới')
        else:
            mk = mat_khau(b.get('mat_khau'), 'thanh_vien', dn, ten)
        with ghi() as d:
            if d.execute('SELECT 1 FROM tai_khoan WHERE ten_dang_nhap=?', (dn,)).fetchone():
                raise Loi('Tên đăng nhập này đã có. Nếu là cùng một người, chọn nối vào tài khoản đã có')
            goi_thue.con_cho(d)
            uid = chen(d, 'tai_khoan', dict(ten=ten, ten_dang_nhap=dn, mk=mk, tao=bay_gio(), email=dn if '@' in dn else ''))
            _ghi_tv(uid, da['id'], ng['id'], 1)
            nhat_ky(x.user['id'], 'Nối hồ sơ cũ', f"{ng['name']}, tạo tài khoản {dn}, {'giữ mật khẩu cũ' if b.get('giu_mk') else 'mật khẩu mới'}", da['ma'])
        return {'id': uid}


# ---------- Nhật ký ----------
TIM_NGAY = 90


@route('GET', '/tt/api/nhat-ky', vai=QL)
def xem_nhat_ky(x):
    try:
        trang, moi = min(100_000, max(1, int(x.q.get('trang') or 1))), min(100, max(10, int(x.q.get('moi') or 10)))
    except ValueError:
        raise Loi('Số trang chưa đúng') from None
    dk, a, tim_tu = ['1'], [], ''
    if x.q.get('ma'):
        dk.append('d.ma=?')
        a.append(x.q['ma'])
    if x.q.get('q'):
        x.db.create_function('thap', 1, str.casefold, deterministic=True)  # LIKE của SQLite không hiểu chữ hoa có dấu, lại coi % và _ là ký tự thay thế
        dk.append("instr(thap(n.viec||char(10)||COALESCE(n.chi_tiet,'')||char(10)||COALESCE(t.ten,'')),?)")
        a.append(chuoi(x.q['q'], 60).casefold())
    for k, so in (('tu', '>='), ('den', '<')):
        if x.q.get(k):
            try:
                ngay = dt.date.fromisoformat(x.q[k]) + dt.timedelta(days=k == 'den')
            except (ValueError, OverflowError):
                raise Loi('Ngày chưa đúng') from None
            dk.append(f'n.luc{so}?')
            a.append(ngay.isoformat())
    if x.q.get('q') and not x.q.get('tu'):  # so chữ phải đọc từng dòng: không chọn ngày bắt đầu thì chỉ tìm trong TIM_NGAY ngày gần nhất, màn nói rõ
        den = dt.date.fromisoformat(x.q.get('den') or dt.date.today().isoformat())
        tim_tu = (den - dt.timedelta(min(TIM_NGAY, den.toordinal() - 1))).isoformat()
        dk.append('n.luc>=?')
        a.append(tim_tu)
    tu = f"FROM nhat_ky n LEFT JOIN tai_khoan t ON t.id=n.tai_khoan_id LEFT JOIN du_an d ON d.id=n.du_an_id WHERE {' AND '.join(dk)}"
    return {'tong': x.db.execute('SELECT COUNT(*) ' + tu, a).fetchone()[0], 'tim_tu': tim_tu, 'du_an': rows(x.db.execute('SELECT ma,ten FROM du_an ORDER BY thu_tu,id')),
            'ds': rows(x.db.execute(f'SELECT n.id,n.viec,n.chi_tiet,n.luc,t.ten nguoi,d.ten du_an {tu} ORDER BY n.id DESC LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi)))}
