"""Nói chuyện với Trung tâm: kiểm danh tính Trung tâm ký trên từng yêu cầu, và API nội bộ. Xem GIAO-KEO.md mục 4 và 5."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import sqlite3
import time

from . import anh, ban_do, bao_tin, cho_khach, core, du_an, giao_dien, gio_nhan, ket_noi_api, khach_web, khoa_ket_noi, kiem_so, mau_kho, nguon_so, quyen, rules, sao_luu, tang_toc, thanh_tich, toan_canh, van_phong, viec_sang
from .core import Loi, chen, chuoi, doc_int, doc_ngay, nhat_ky, one, rows, sua
if du_an.DV:
    from . import dich_vu, dv_noi_bo

_KHOA = bytes.fromhex(os.environ.get('CRM_KHOA', ''))
CO = bool(_KHOA)  # đang chạy sau Trung tâm
if CO and len(_KHOA) < 32:
    raise SystemExit('Khóa nối với Trung tâm quá ngắn')


def doc_danh_tinh(the, method, duong):
    """Nội dung danh tính nếu chữ ký, hạn, lệnh và đường dẫn đều khớp; sai bất cứ điều gì thì None."""
    if not CO or not the or the.count('.') != 1:
        return None
    noi_dung, ky = the.split('.')
    if not hmac.compare_digest(hmac.new(_KHOA, noi_dung.encode('latin-1', 'replace'), hashlib.sha256).hexdigest().encode(), ky.encode('latin-1', 'replace')):
        return None
    try:
        d = json.loads(base64.urlsafe_b64decode(noi_dung + '=' * (-len(noi_dung) % 4)))
        return d if d['m'] == method and d['p'] == duong and time.time() < d['h'] else None
    except (ValueError, KeyError, TypeError):
        return None


# Phần một người đang giữ, phải có người nhận khi họ nghỉ: khách, hoặc hạng mục chưa xong ở dự án Dịch vụ
DANG_GIU = '(SELECT COUNT(*) FROM dv_hm c WHERE c.lam_id=u.id AND c.bo=0 AND c.tt<3)' if du_an.DV else '(SELECT COUNT(*) FROM customers c WHERE c.owner_id=u.id)'


def song(db, b, q):
    return {'ma': du_an.MA, 'ten': du_an.TEN, 'phien_ban': core.phien_ban_cai_dat(db)}


def nguoi(db, b, q):
    ds = rows(db.execute(f"""SELECT id,name,username,role,active,mau,anh,gioi,pw IS NOT NULL co_mk,
        {DANG_GIU} so_khach FROM users u ORDER BY active DESC, role='quanly' DESC, name, id"""))
    vt = rows(db.execute('SELECT id,ten,mo_ta FROM vai_tro ORDER BY thu_tu,ten'))
    for v in vt:  # vai đọc hoặc tải được khách cả đội: ở Trung tâm chỉ Chủ hệ thống cấp được
        v['xem_het'] = quyen.nhay(db, v['id'])
    return {'ds': ds, 'vai_tro': vt}


def quyen_nguoi(db, b, q):
    """Quyền đang có hiệu lực của từng người đang làm, để trang Hướng dẫn ở Trung tâm chỉ hiện bài của màn họ mở được."""
    ds = db.execute('SELECT id,role FROM users WHERE active=1').fetchall()
    return {'loai': 'dv' if du_an.DV else 'bl', 'tat': du_an.D['tat_man'], 'vai': {str(r[0]): r[1] for r in ds}, 'quyen': {v: sorted(quyen.cua(db, v)) for v in {r[1] for r in ds}}}


def mk(db, b, q):
    r = one(db.execute('SELECT pw FROM users WHERE id=?', (doc_int(q.get('id'), 'Mã người'),)))
    if not r or not r['pw']:
        raise Loi('Tài khoản này chưa có mật khẩu', 404)
    return {'pw': r['pw']}


def gop(db, cu, moi):
    """Hai hồ sơ là một người: chuyển khách và mọi việc còn dang dở từ cu sang moi. Lịch sử, đơn đã lên giữ tên hồ sơ cũ."""
    if not db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (moi,)).fetchone():
        raise Loi('Hồ sơ nhận đang khóa. Mở lại hồ sơ đó trước')
    if cu['role'] == 'quanly' and not db.execute("SELECT 1 FROM users WHERE role='quanly' AND active=1 AND id<>?", (cu['id'],)).fetchone():
        raise Loi('Đây là Quản lý duy nhất của dự án. Cho hồ sơ đang dùng vai trò Quản lý trước rồi gộp')
    db.execute('UPDATE customers SET owner_id=? WHERE owner_id=? AND trong_kho=1', (moi, cu['id']))  # khách trong kho chưa ai chăm: chỉ đổi người, không gọi ra khỏi kho
    for r in db.execute('SELECT * FROM customers WHERE owner_id=?', (cu['id'],)).fetchall():
        rules.giao_khach(db, dict(r), moi, None)
    db.execute("UPDATE tasks SET owner_id=? WHERE owner_id=? AND status IN('cho','tam_dung')", (moi, cu['id']))  # việc ở khách của người khác, việc xử lý sự cố
    db.execute("UPDATE incidents SET assignee_id=? WHERE assignee_id=? AND status='Đang xử lý'", (moi, cu['id']))


def luu_nguoi(db, b, q):
    """Trung tâm đã kiểm người gọi có quyền hay không; ở đây chỉ giữ dữ liệu dự án luôn hợp lệ. Trường nào không gửi thì giữ nguyên.
    mo_lai: Trung tâm mở khóa tài khoản, chỉ mở hồ sơ do chính Trung tâm khóa; dự án đã khóa thì giữ nguyên và trả giu_khoa.
    Khóa (active=0) kèm giao_cho: chuyển khách. Thêm gop=true: hai hồ sơ là một người, chuyển cả việc."""
    cu = one(db.execute('SELECT * FROM users WHERE id=?', (doc_int(b['id'], 'Mã người'),))) if b.get('id') else None
    if b.get('id') and not cu:
        raise Loi('Không tìm thấy người này trong dự án', 404)
    if cu and b.get('mo_lai') is True and not cu['active'] and cu['khoa_boi'] != 'tt':
        return {'id': cu['id'], 'giu_khoa': True}
    goc = cu or {'name': '', 'role': quyen.VAI_MOI, 'active': 1}
    d = dict(name=chuoi(b.get('name', goc['name']), 80), role=b.get('role', goc['role']), active=int(bool(b.get('active', goc['active']))))
    if not d['name']:
        raise Loi('Nhập tên')
    if not isinstance(d['role'], str) or not db.execute('SELECT 1 FROM vai_tro WHERE id=?', (d['role'],)).fetchone():
        raise Loi('Chọn vai trò')
    if 'anh' in b:
        d['anh'] = anh.ma_hop_le(b['anh'])
    if 'gioi' in b:
        if b['gioi'] not in ('', 'nam', 'nu'):
            raise Loi('Giới tính chưa đúng')
        d['gioi'] = b['gioi']
    if cu and d['active'] != cu['active']:
        d['khoa_boi'] = '' if d['active'] else 'tt'
    giao = doc_int(b.get('giao_cho'), 'Người nhận khách') or None
    if giao and (not cu or giao == cu['id']):
        raise Loi('Chọn người khác để nhận khách')
    if b.get('gop') and (not giao or d['active']):
        raise Loi('Thiếu hồ sơ nhận')
    if cu:
        uid = cu['id']
        if b.get('gop'):
            gop(db, cu, giao)
        sua(db, 'users', uid, d)
        if not d['active'] and du_an.DV:
            dich_vu.nghi(db, uid, giao)
        if not d['active']:
            db.execute('DELETE FROM sessions WHERE user_id=?', (uid,))
            if giao and not b.get('gop'):
                for r in db.execute('SELECT * FROM customers WHERE owner_id=?', (uid,)).fetchall():
                    rules.giao_khach(db, dict(r), giao, None)
        if d != {k: cu[k] for k in d}:
            nhat_ky(db, None, 'Gộp hồ sơ trùng từ Trung tâm' if b.get('gop') else 'Sửa nhân viên từ Trung tâm', d['name'])
    else:
        uid = chen(db, 'users', d)
        nhat_ky(db, None, 'Thêm nhân viên từ Trung tâm', d['name'])
    return {'id': uid}


def so_ngay(db, b, q):
    tu, den = doc_ngay(q.get('tu'), 'Từ ngày'), doc_ngay(q.get('den'), 'Đến ngày')
    if not tu <= den or core.cong_ngay(tu, 1100) < den:
        raise Loi('Khoảng ngày chưa đúng')
    kq = du_an.luat().so_ngay(db, tu, den)
    if not du_an.DV and (g := nguon_so.goc(db)):
        kq['nay']['nguon'] = g | {'cho': nguon_so.cho_xac_nhan(db, core.hom_nay(), core.hom_nay())}
    xoa = db.execute('SELECT value FROM settings WHERE key=?', (mau_kho.XOA_LUC,)).fetchone()
    return kq | ({'dich_vu': dv_noi_bo.toan_canh(db)} if du_an.DV else {}) | ({'mau_xoa_luc': xoa[0]} if xoa else {})


def so_ban_do(db, b, q):
    tu, den = doc_ngay(q.get('tu'), 'Từ ngày'), doc_ngay(q.get('den'), 'Đến ngày')
    if not tu <= den or core.cong_ngay(tu, 370) < den:
        raise Loi('Khoảng ngày chưa đúng')
    return ban_do.du_lieu(db, tu, den, ca_mau=False)


def so_toan_canh(db, b, q):
    """Số cho Tổng quan 360. ttu, tden: kỳ trước, bỏ trống thì lấy khoảng dài bằng thế ngay trước đó."""
    def khoang(a, b):
        tu, den = doc_ngay(a, 'Từ ngày'), doc_ngay(b, 'Đến ngày')
        if not tu <= den or core.cong_ngay(tu, 370) < den:
            raise Loi('Khoảng ngày chưa đúng')
        return tu, den
    ky = khoang(q.get('tu'), q.get('den'))
    dai = (dt.date.fromisoformat(ky[1]) - dt.date.fromisoformat(ky[0])).days
    truoc = khoang(q.get('ttu'), q.get('tden')) if q.get('ttu') or q.get('tden') else (core.cong_ngay(ky[0], -dai - 1), core.cong_ngay(ky[0], -1))
    kq = toan_canh.du_lieu(db, ky, truoc)
    return kq | {'dich_vu': dv_noi_bo.toan_canh(db, ky), 'nguoi': dv_noi_bo.nguoi(db, ky)} if du_an.DV else kq


SO_CU = 3  # ngày: tiền chi cũ hơn mức này thì Trung tâm không khuyên theo số


def so_quang_cao(db, b, q):
    """Cho Phòng Quảng cáo ở Trung tâm: 7 ngày tới ngày cuối đã có tiền chi, 7 ngày trước đó, và việc của camp đang chạy. Cùng số với Tổng quan 360.
    du, du_truoc: số ngày đã có tiền chi trong mỗi kỳ, dưới 7 thì chưa so được với hòa vốn. Không tên camp, không tên người."""
    luat, qua = du_an.luat(), core.cong_ngay(core.hom_nay(), -1)
    chi = luat.ngay_chi(db, core.cong_ngay(qua, -40), qua)
    den = max(chi, default=qua)
    tu = core.cong_ngay(den, -6)
    ttu, tden = core.cong_ngay(tu, -7), core.cong_ngay(tu, -1)
    nay = luat.quang_cao(db, tu, den)
    return {'tu': tu, 'den': den, 'cu': den < core.cong_ngay(core.hom_nay(), -SO_CU), 'nay': nay['ads'], 'nguon': nay['nguon'], 'du': sum(tu <= n for n in chi),
            'truoc': luat.quang_cao(db, ttu, tden)['ads'], 'du_truoc': sum(ttu <= n <= tden for n in chi), 'viec': luat.ads_viec(db)}


def so_thanh_tich(db, b, q):
    """Số để vinh danh trong khoảng ngày, tối đa 92 ngày."""
    tu, den = doc_ngay(q.get('tu'), 'Từ ngày'), doc_ngay(q.get('den'), 'Đến ngày')
    if not tu <= den or core.cong_ngay(tu, 92) < den:
        raise Loi('Khoảng ngày chưa đúng')
    return thanh_tich.du_lieu(db, tu, den)


def so_bay_ngay(db, b, q):
    return {'ngay': thanh_tich.bay_ngay(db, doc_int(q.get('id'), 'Mã người'), doc_ngay(q.get('den'), 'Đến ngày'))}


def so_gio_nhan(db, b, q):
    return gio_nhan.du_lieu(db)


def viec_van_phong(db, b, q):
    return van_phong.du_lieu(db, doc_ngay(q.get('ngay'), 'Ngày'))


def tin(db, b, q):
    if du_an.DV:
        return dv_noi_bo.tin(db)
    try:
        moc = json.loads(q.get('moc') or '{}')
    except ValueError:
        moc = {}
    return bao_tin.tat_ca(db, moc if isinstance(moc, dict) else {})


def cho_tra_loi(db, b, q):
    """Các lượt khách nhắn chờ trả lời, để Trung tâm tính theo ca. Tối đa 31 ngày."""
    tu, den = doc_ngay(q.get('tu'), 'Từ ngày'), doc_ngay(q.get('den'), 'Đến ngày')
    if not tu <= den or core.cong_ngay(tu, 31) < den:
        raise Loi('Khoảng ngày chưa đúng')
    return {'ds': cho_khach.luot(db, tu, den) if 'chat' in du_an.D['ket_noi'] else []}


def so_kiem(db, b, q):
    """Kết quả Kiểm tra dữ liệu, chỉ số đếm: không có tên dòng, mã đơn hay tên người. Chưa kiểm được thì so, tien là None.
    Phép đòi quyền xem giá vốn, chi phí thì không gửi tiền sang: Trung tâm không biết người xem có quyền đó ở dự án này không.
    bo: {mã phép: số dòng đang bỏ qua} của phép đã kiểm được, để Trung tâm phân biệt đã hết lệch với đang bỏ qua."""
    if du_an.DV:  # phép kiểm nói về đơn, tiền, khách: dự án Dịch vụ không có
        return {'luc': '', 'dang': False, 'ds': [], 'bo': {}}
    kiem_so.nap()
    ds = kiem_so.tom_tat(db)
    kin = {m for m, p in kiem_so.SO.items() if set(p.quyen) - {'don', 'xem_het'}}
    return {'luc': max((d['luc'] for d in ds), default=''), 'dang': bool(kiem_so.dang()), 'bo': {d['ma']: d['bo'] or 0 for d in ds if d['so'] is not None},
            'ds': [{k: d[k] for k in ('ma', 'ten', 'nhom', 'muc', 'tt', 'so', 'tien', 'loi', 'vi_sao', 'cach_sua')} | ({'tien': None} if d['ma'] in kin else {}) for d in ds]}


def chay_kiem(db, b, q):
    """Kiểm lại ngay, chạy nền. Trả {dang}: Trung tâm hỏi lại GET /noi-bo/kiem-so tới khi xong."""
    if du_an.DV:
        return {'dang': False}
    kiem_so.nap()
    kiem_so.chay_nen()
    return {'dang': True}


def ket_noi(db, b, q):
    """Tình trạng từng kết nối với hệ thống khác và số lượt gọi 24 giờ qua."""
    return {'ds': ket_noi_api.tinh_trang(db)}


def bo_nho(db, b, q):
    return core.bo_nho() | giao_dien.so_lieu()


def noi_goc(db, b, q):
    """d='<gói>.js:120,...' -> {'<gói>.js:120': 'don.js:35'}. Mã gửi đi không còn tên tệp nên Sổ lỗi phải hỏi."""
    ds = [(x, *x.split(':', 1)) for x in str(q.get('d', '')).split(',')[:14] if x.count(':') == 1 and x.rsplit(':', 1)[1].isdecimal()]
    return {x: '%s:%d' % kq for x, g, d in ds if (kq := giao_dien.noi_goc(g, int(d)))}


def xoa_nho(db, b, q):
    core.xoa_nho()
    giao_dien.xoa_nho()
    return {}


def tu_sua(db, b, q):
    """Trung tâm hỏi một cảnh báo đã hết chưa. Phần nào tự xử lý được thì khai ở core.TU_SUA: {đầu câu cảnh báo: hàm(db, lúc gặp)} -> (xong | doi, lý do)."""
    noi = chuoi(b.get('noi'), 400)
    ham = next((f for k, f in core.TU_SUA.items() if noi.startswith(k)), None)
    if not ham:
        return {'kq': ''}
    kq, ly = ham(db, chuoi(b.get('cuoi'), 19))
    return {'kq': kq, 'ly': ly}


def mau(db, b, q):
    return mau_kho.se_xoa(db)


def mau_tao(db, b, q):
    """Chủ hệ thống chọn nhập dữ liệu mẫu lúc tạo dự án. nguoi: người quản lý của dự án, đứng tên phần quản lý trong dữ liệu mẫu."""
    ql = one(db.execute("SELECT * FROM users WHERE id=? AND active=1", (doc_int(b.get('nguoi'), 'Mã người'),)))
    if not ql:
        raise Loi('Chưa có người quản lý trong dự án')
    so = mau_kho.tao_moi(db, ql)
    nhat_ky(db, None, 'Nhập dữ liệu mẫu từ Trung tâm', f"{so} {'hạng mục' if du_an.DV else 'khách'} mẫu")
    return {'so': so}


def mau_xoa(db, b, q):
    """Chủ hệ thống xóa mọi dữ liệu mẫu để chạy thật. giu: nhân viên đang nối với tài khoản, không xóa."""
    return mau_kho.xoa_an_toan(db, None, 'Xóa dữ liệu mẫu từ Trung tâm', [doc_int(i, 'Mã người') for i in b.get('giu') or []])


def sao_luu_ngay(db, b, q):
    core.LOCK.release()  # đọc bằng kết nối riêng, không bắt người đang lưu phải chờ
    try:
        sao_luu.tao()
    except (OSError, sqlite3.Error):
        raise Loi(sao_luu.loi_gan_nhat) from None
    finally:
        core.LOCK.acquire()
    return {}


def tang_toc_chay(db, b, q):
    return tang_toc.chay_nen()


def tang_toc_xem(db, b, q):
    return tang_toc.tinh_trang()


DUONG = {('POST', '/noi-bo/tang-toc'): tang_toc_chay, ('GET', '/noi-bo/tang-toc'): tang_toc_xem, ('GET', '/noi-bo/mau'): mau, ('POST', '/noi-bo/mau/tao'): mau_tao, ('POST', '/noi-bo/mau/xoa'): mau_xoa, ('POST', '/noi-bo/sao-luu'): sao_luu_ngay, ('POST', '/noi-bo/khach-web'): khach_web.nhan, ('POST', '/noi-bo/tu-sua'): tu_sua, ('GET', '/noi-bo/bo-nho'): bo_nho, ('GET', '/noi-bo/noi-goc'): noi_goc, ('POST', '/noi-bo/bo-nho'): xoa_nho, ('GET', '/noi-bo/ket-noi'): ket_noi, ('GET', '/noi-bo/song'): song, ('GET', '/noi-bo/nguoi'): nguoi, ('GET', '/noi-bo/quyen'): quyen_nguoi, ('GET', '/noi-bo/mk'): mk,
         ('POST', '/noi-bo/nguoi'): luu_nguoi, ('GET', '/noi-bo/so-ngay'): so_ngay, ('GET', '/noi-bo/ban-do'): so_ban_do, ('GET', '/noi-bo/bao-tin'): tin, ('GET', '/noi-bo/cho-tra-loi'): cho_tra_loi,
         ('GET', '/noi-bo/khoa'): khoa_ket_noi.xem, ('POST', '/noi-bo/khoa'): khoa_ket_noi.dat, ('GET', '/noi-bo/toan-canh'): so_toan_canh, ('GET', '/noi-bo/quang-cao'): so_quang_cao, ('GET', '/noi-bo/van-phong'): viec_van_phong, ('GET', '/noi-bo/thanh-tich'): so_thanh_tich, ('GET', '/noi-bo/gio-nhan'): so_gio_nhan, ('GET', '/noi-bo/bay-ngay'): so_bay_ngay, ('GET', '/noi-bo/kiem-so'): so_kiem, ('POST', '/noi-bo/kiem-so'): chay_kiem, ('GET', '/noi-bo/viec-sang'): viec_sang.du_lieu}
if du_an.DV:
    from . import dv_cong, dv_cong_bam, dv_mkt_so, dv_tc_noi
    DUONG |= {('GET', '/noi-bo/dv/cong'): dv_cong.xem, ('POST', '/noi-bo/dv/cong'): dv_cong_bam.goi, ('GET', '/noi-bo/dv/cong-quyen'): dv_cong.quyen_moi, ('POST', '/noi-bo/dv/cong-tien'): dv_cong_bam.dat_tien,
              ('GET', '/noi-bo/dv/doi'): dv_noi_bo.doi, ('GET', '/noi-bo/dv/marketing'): dv_mkt_so.so, ('POST', '/noi-bo/dv/buoc'): dv_noi_bo.buoc,
              ('POST', '/noi-bo/dv/tro-ly'): dv_tc_noi.mo, ('GET', '/noi-bo/dv/tro-ly'): dv_tc_noi.trang_thai, ('GET', '/noi-bo/dv/tro-ly/o'): dv_tc_noi.o_can}
