"""Máy chủ của một dự án CRM. Thường do Trung tâm (chay.py) mở; chạy riêng: đặt CRM_DU_AN rồi python server.py"""
import datetime as dt
import contextlib
import importlib.util
import json
import logging
import logging.handlers
import os
import re
import secrets
import socket
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, quote, unquote, urlsplit

import su_co
from crm import cham_lai, core, dau_vet, don_may, du_an, giao_dien, hang, kho_mau, kiem_so, man_hay, ngay_dau, noi_bo, page_so, quy_trinh, quyen, sao_luu, tu_lam
from crm import nguon
from crm.ban_do import tinh_cua
from crm.mot_lan import MotLan
from crm.san import dau, san_gui
from crm.core import LOCK, ROUTES, Ctx, Loi, Tep, bam_mk, chen, chuoi, dung_mk, ngoai_khoa, nhat_ky, one, route, rows, sua

BAN_LE = not du_an.DV
for m in ('anh', 'ghim', 'viec', 'cai_dat', 'quyen', 'mau', 'dich_vu', 'dv_quan_ly', 'dv_cd', 'dv_bai', 'dv_kpi', 'dv_rr', 'dv_ke_mau', 'tri_thuc', 'dv_hd', 'dv_ky', 'dv_yc', 'dv_phoi', 'dv_ho_so', 'dv_tep', 'dv_luc', 'dv_skill', 'dv_diem_mu', 'dv_bct', 'dv_sx', 'dv_nh', 'dv_nhap', 'dv_ke_ky', 'dv_kieu', 'dv_roadmap', 'dv_ket_qua', 'dv_bc', 'dv_ls_duyet', 'dv_abm', 'dv_tc', 'dv_ap', 'dv_ai', 'dv_web', 'dv_mau', 'media', 'media_lam', 'nhan_dien') if du_an.DV else ('anh', 'ghim', 'khach', 'khach_360', 'viec', 'lich', 'don', 'nhap', 'su_co', 'ban_giao', 'diem', 'bao_cao', 'quan_tri', 'cham_lai', 'ban_do', 'cai_dat', 'quy_trinh', 'chia_khach', 'quyen', 'mau', 'san_pham', 'marketing', 'media', 'media_lam', 'ban_kem', 'sau_mua', 'nhan_dien'):
    importlib.import_module('crm.api_' + m)
api_ghim = sys.modules['crm.api_ghim']
for m in ('doanh_so', 'khach_hang', 'san_pham', 'hieu_qua', 'nhan_su', 'hoi_thoai', 'mat_khach', 'cham_lai_khach_hang') if BAN_LE else ():
    importlib.import_module('crm.bc_' + m)
if du_an.D['ket_noi']:
    importlib.import_module('crm.api_nguon')
if BAN_LE:
    importlib.import_module('crm.api_mot_san_pham')
    importlib.import_module('crm.api_ngay_dau')
if BAN_LE and 'pancake' in du_an.D['ket_noi']:
    importlib.import_module('crm.api_media_don')  # đơn mang mã quảng cáo chỉ có ở POS Cake
if 'chat' in du_an.D['ket_noi']:
    importlib.import_module('crm.api_chat')
    importlib.import_module('crm.api_cho_khach')
    importlib.import_module('crm.api_cau_chot')
du_an.nap_api()
if BAN_LE:
    importlib.import_module('crm.api_tu_lam')
    importlib.import_module('crm.api_kiem_so')  # sau cùng: phép kiểm gọi lại hàm của các phần trên

PORT = int(os.environ.get('CRM_PORT') or 8686)
CONG_KHAI = os.environ.get('CRM_CONG_KHAI', '')  # bản cho team thử qua mạng: tên header mang IP thật, vd CF-Connecting-IP
KHOA_THU = {'/api/setup', '/api/mau/xoa', '/api/nhan_vien/luu', '/api/password', '/api/vai_tro/luu', '/api/vai_tro/xoa'} if CONG_KHAI else set()
GIU_DANG_NHAP = 12  # giờ, tính từ lần dùng gần nhất
MAY_NAY = ('127.0.0.1', '::1')
KHONG_GHI = {'/api/chat/da_xem', '/api/chat/anh', '/api/logout', '/api/password', '/api/login', '/api/setup', '/api/tuy_chon', '/api/tuy_chon/ghim', '/api/xuat/bang', '/api/xuat/cot', '/api/dv/mau'}  # lệnh gửi lên mà người chỉ xem vẫn dùng được
MO = {('GET', '/api/me'), ('POST', '/api/setup'), ('POST', '/api/login')}  # dùng được khi chưa đăng nhập
MO_KHOA = {}  # {đường mở nhận gói lớn: (hàm kiểm khóa gọi trước khi đọc gói, số byte tối đa)}
CHI_DOC = {'/api/chat/anh', '/api/nhap/xem', '/api/dv/nhap/xem', '/api/xuat/bang', '/api/anh/gon', '/api/dv/mau', '/api/dv/mc/nap/xem', '/api/dv/tc/goi/xem', '/api/dv/tc/uoc', '/api/nhan_dien/tinh', '/api/nhan_dien/doc'}  # lệnh gửi lên nhưng không ghi cơ sở dữ liệu: không bắt người khác chờ trong lúc phân tích tệp
LON = core.LON
HOI_LAP = {'/api/nhip', '/api/viec/dem', '/api/chat/dem'}  # trình duyệt tự hỏi khi để yên, không phải người bấm
MOT_LAN, CHO_GHI = MotLan(Loi), 12  # chờ tới lượt ghi tối đa ngần này giây, ngắn hơn 15 giây trình duyệt chờ: quá thì báo rõ là chưa lưu
NANG = ('/api/bao_cao', '/api/cham_lai', '/api/ban_do', '/api/lai/don', '/api/xuat', '/api/don/xuat')  # báo cáo, xuất Excel đọc nhiều: chạy lần lượt, vì chạy cùng lúc vừa chậm hơn vừa chiếm hết lượt đọc của việc nhẹ
_luot_nang, _KHONG_CHO, _nang_cua = threading.BoundedSemaphore(1), contextlib.nullcontext(), {}


@contextlib.contextmanager
def _xep_nang(ai):
    """Mỗi người chỉ đứng một chỗ trong hàng việc nặng: một người mở dồn nhiều báo cáo thì tự chờ mình, không đẩy người khác xuống cuối."""
    with _nang_cua.setdefault(ai, threading.Lock()), _luot_nang:
        yield


_sai = {}  # (ip, tên đăng nhập) hoặc ip -> [thời điểm nhập sai]
_BAM_GIA = bam_mk(secrets.token_hex(8))  # tên không tồn tại vẫn tốn thời gian như thật


def chua_cai(db):
    return db.execute('SELECT 1 FROM users WHERE pw IS NOT NULL').fetchone() is None


def mat_khau(v):
    v = str(v or '')
    if not 8 <= len(v) <= 200:
        raise Loi('Mật khẩu cần ít nhất 8 ký tự')
    with ngoai_khoa():
        return bam_mk(v)


def kiem_mk(ip, ten, pw, luu):
    """Kiểm mật khẩu, chặn dò: 8 lần sai mỗi (máy, tên), 30 lần sai mỗi máy trong 5 phút."""
    nay = time.time()
    for k in [k for k, v in _sai.items() if nay - v[-1] >= 300]:
        del _sai[k]
    if any(len([t for t in _sai.get(k, ()) if nay - t < 300]) >= n for k, n in (((ip, ten), 8), (ip, 30))):
        raise Loi('Nhập sai quá nhiều lần. Thử lại sau 5 phút', 429)
    for k in ((ip, ten), ip):  # ghi trước khi băm để gửi dồn cùng lúc cũng bị đếm
        _sai.setdefault(k, []).append(nay)
    with ngoai_khoa():
        dung = dung_mk(str(pw or '')[:200], luu or _BAM_GIA) and bool(luu)
    if dung:
        _sai.pop((ip, ten), None)
        if _sai.get(ip):
            _sai[ip].pop()
            if not _sai[ip]:
                del _sai[ip]
    return dung


def han_moi():
    return (dt.datetime.now() + dt.timedelta(hours=GIU_DANG_NHAP)).isoformat(timespec='seconds')


def tao_phien(db, uid):
    tk = secrets.token_urlsafe(32)
    db.execute('DELETE FROM sessions WHERE het_han<?', (core.bay_gio(),))
    chen(db, 'sessions', dict(token=tk, user_id=uid, het_han=han_moi()))
    return {'_cookie': tk}


@route('GET', '/api/me')
def me(x):
    if not x.user:
        cai = chua_cai(x.db)
        tai = x.ip in MAY_NAY and not CONG_KHAI
        return {'user': None, 'trung_tam': noi_bo.CO, 'du_an': {'ma': du_an.MA, 'ten': du_an.TEN, 'logo': du_an.D['logo']}, 'can_cai': cai, 'tai_may_chu': tai, 'co_ban_sao': cai and tai and sao_luu.co_ban_dung_duoc()}
    vt = one(x.db.execute('SELECT ten FROM vai_tro WHERE id=?', (x.user['role'],)))
    return {'trung_tam': noi_bo.CO, 've_trung_tam': bool(x.user.get('tt')), 'user': {**{k: x.user[k] for k in ('id', 'name', 'username', 'role', 'anh', 'gioi')}, 'chu': x.user.get('chu') is True, 'tuy_chon': json.loads(x.user.get('tuy_chon') or '{}'), 'ghim_vai': api_ghim.theo_vai(x.db).get(x.user['role']) or [], 'vai_tro': vt['ten'] if vt else '', 'quyen': sorted(x.user['quyen'])}}


@route('POST', '/api/setup')
def setup(x):
    if x.ip not in MAY_NAY:
        raise Loi('Tài khoản quản lý đầu tiên phải tạo trên máy chủ', 403)
    ten, un = chuoi(x.body.get('name'), 80), chuoi(x.body.get('username'), 40).lower()
    if not ten or not re.fullmatch(r'[a-z0-9._-]{3,40}', un):
        raise Loi('Nhập tên, và tên đăng nhập từ 3 ký tự, không dấu')
    pw = mat_khau(x.body.get('password'))
    if not chua_cai(x.db):  # kiểm sau khi băm: hai người bấm cùng lúc chỉ một người được tạo
        raise Loi('Phần mềm đã có tài khoản quản lý', 403)
    uid = chen(x.db, 'users', dict(name=ten, username=un, role='quanly', pw=pw))
    nhat_ky(x.db, uid, 'Tạo tài khoản quản lý đầu tiên', ten)
    return tao_phien(x.db, uid)


@route('POST', '/api/login')
def login(x):
    ten = chuoi(x.body.get('username'), 100).lower()
    u = one(x.db.execute('SELECT * FROM users WHERE username=? AND active=1', (ten,)))
    if not kiem_mk(x.ip, ten, x.body.get('password'), u and u['pw']):
        raise Loi('Tên đăng nhập hoặc mật khẩu chưa đúng', 401)
    nhat_ky(x.db, u['id'], 'Đăng nhập', f'Từ máy {x.ip}')
    return tao_phien(x.db, u['id'])


@route('POST', '/api/logout')
def logout(x):
    x.db.execute('DELETE FROM sessions WHERE token=?', (x.user['token'],))
    return {'_cookie': ''}


@route('POST', '/api/password')
def password(x):
    if not kiem_mk(x.ip, x.user['username'], x.body.get('old'), x.user['pw']):
        raise Loi('Mật khẩu hiện tại chưa đúng')
    sua(x.db, 'users', x.user['id'], dict(pw=mat_khau(x.body.get('new'))))
    x.db.execute('DELETE FROM sessions WHERE user_id=? AND token<>?', (x.user['id'], x.user['token']))
    nhat_ky(x.db, x.user['id'], 'Đổi mật khẩu')
    return {'ok': True}


@route('GET', '/api/meta')
def meta(x):
    us = rows(x.db.execute('SELECT id,name,role,active,mau,anh,gioi FROM users ORDER BY active DESC,name'))
    for u in us:
        u['sale'] = quyen.la_sale(x.db, u['role'])  # được chia khách
        u['ql'] = quyen.la_quan_ly(x.db, u['role'])  # cấp quản lý: không đứng trong danh sách sale
    sp = hang.danh_muc(x.db)
    if not x.co('cd_gia'):  # ghi chú nội bộ (nơi nhập, giá nhập) chỉ cho người quản lý giá, như ở api_san_pham.py
        for s in sp:
            s.pop('ghi_chu', None)
    return {'users': us, 'man_khach': quyen.MAN_KHACH, 'vai_tro': rows(x.db.execute('SELECT id,ten,mo_ta FROM vai_tro ORDER BY thu_tu,ten')),
            'settings': core.cai_dat(x.db), 'cd_v': core.phien_ban_cai_dat(x.db), 'kich_ban': nguon.kich_ban(x.db),
            'pipeline': core.PIPELINE, 'ngoai_le': core.NGOAI_LE, 'tu_dong': core.TU_DONG, 'du_an': du_an.cho_giao_dien() | ({'ngay_dau': True} if ngay_dau.cua(x.user) else {}), 'san_pham': sp,
            'ket_qua': core.KET_QUA, 'kenh': core.KENH, 'ly_do': core.LY_DO, 'nguon': core.NGUON, 'xung_ho': core.XUNG_HO,
            'checklist': core.CHECKLIST, 'don_tt': core.DON_TT, 'moc_follow': core.MOC_FOLLOW, 'moc_cskh': core.MOC_CSKH, 'quy_trinh': quy_trinh.cho_giao_dien(),
            'hom_nay': core.hom_nay(), 'page_so': [] if du_an.DV else page_so.cho_giao_dien(x.db), **(nguon.cho_giao_dien(x.db) if du_an.D['ket_noi'] else {})}


nguon.kiem_mk = None if noi_bo.CO else kiem_mk
if du_an.DV:
    from crm import dv_tc_phien
    MO |= {(m, '/api/dv/tc/tu-xa') for m in ('GET', 'POST')}  # tự kiểm khóa hpa_, chỉ đọc và nộp bước đang chờ ở cổng phiên
    MO_KHOA['/api/dv/tc/tu-xa'] = dv_tc_phien.chan_sai, dv_tc_phien.THAN
dong_goi = core.dong_goi


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'CRM'
    sys_version = ''
    timeout = 30
    wbufsize = 65536  # tiêu đề và nội dung đi chung một gói
    disable_nagle_algorithm = True
    mau = False  # yêu cầu đang xử lý là của trang đang xem dữ liệu mẫu (kho_mau.py)

    def log_message(self, *a):
        pass

    def nen(self):
        return 'gzip' in (self.headers.get('Accept-Encoding') or '')

    def tra(self, code, data, mime='application/json; charset=utf-8', extra=(), cache='no-store'):
        extra = list(extra)
        if mime.startswith('application/json'):
            if code == 200 and self.command == 'GET':
                the = ('ETag', getattr(data, 'the', '') or dau(data))
                if self.headers.get('If-None-Match') == the[1]:
                    return self.nhu_cu([the, *extra], cache)
                extra.append(the)
            data, them = san_gui(data, self.nen())
            extra += them
        extra = [*extra, ('X-Mau', '1')] if self.mau else extra  # trang kiểm dấu này để chắc chắn mình đang ở kho mẫu
        self.send_response(code)
        for k, v in [('Content-Type', mime), ('Content-Length', str(len(data))), ('X-Content-Type-Options', 'nosniff'),
                     ('X-Frame-Options', 'DENY'), ('X-Robots-Tag', 'noindex, nofollow'), ('Referrer-Policy', 'no-referrer'), ('Cache-Control', cache),
                     ('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"), *extra]:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def nhu_cu(self, extra, cache):
        """Trình duyệt đang giữ đúng nội dung này rồi: chỉ báo không đổi."""
        self.send_response(304)
        for k, v in [*extra, ('Cache-Control', cache)]:
            self.send_header(k, v)
        self.end_headers()

    def loi(self, code, msg, them=None):
        self.close_connection = True
        self.tra(code, json.dumps({**(them or {}), 'loi': msg}, ensure_ascii=False).encode(), extra=[('Connection', 'close')])

    def do_GET(self):
        self.xu_ly('GET')

    def do_POST(self):
        self.xu_ly('POST')

    def nguoi_dung(self, db, tk):
        if noi_bo.CO:  # danh tính do Trung tâm ký, tk = {n, ip, tt...}
            u = one(db.execute('SELECT * FROM users WHERE id=? AND active=1', (tk['n'],))) if tk else None
            if u:
                u.update(quyen=quyen.cua_nguoi(db, u['role'], tk.get('chu') is True), token='', het_han='9', tt=tk.get('tt'), chu=tk.get('chu') is True, mk=tk.get('mk') is True, cs=tk.get('cs'))
            return u
        u = one(db.execute("""SELECT u.*, s.token, s.het_han FROM sessions s JOIN users u ON u.id=s.user_id
            WHERE s.token=? AND s.het_han>? AND u.active=1""", (tk, core.bay_gio()))) if tk else None
        if u:
            u.update(quyen=quyen.cua_nguoi(db, u['role'], u['role'] == 'quanly'), chu=u['role'] == 'quanly')  # chạy riêng, không có Trung tâm: quản lý là chủ
        return u

    def gia_han(self, db, us, tk):
        """Phiên còn dùng thì dời giờ hết hạn. Trả tiêu đề phải gửi kèm."""
        if us and us['het_han'] < (dt.datetime.now() + dt.timedelta(hours=GIU_DANG_NHAP - 1)).isoformat():
            lenh = 'UPDATE sessions SET het_han=? WHERE token=?', (han_moi(), tk)
            if isinstance(db, core.KetNoiDoc):
                db.cho_ghi.append(lenh)
            else:
                db.execute(*lenh)
                db.commit()  # chức năng báo lỗi thì phiên vẫn được gia hạn
            return [self.cookie(tk)]
        return []

    def chay(self, db, tk, method, duong, fn, can, mo, body, q, data, ip):
        """Kiểm quyền rồi chạy một chức năng trên kết nối db. Trả (kết quả, tiêu đề thêm)."""
        us = self.duoc_goi(db, tk, method, duong, can, mo)
        extra = self.gia_han(db, us, tk)
        tinh = lambda: fn(Ctx(db, us, body, q, data, ip, self.headers.get('Authorization') or ''))
        if method != 'GET' or duong not in core.NHO_CA or not isinstance(db, core.KetNoiDoc):
            kq = tinh()
            if us and isinstance(kq, Tep):
                kq.ai = us['name']
            return kq, extra
        man_hay.dem(duong, us['id'], q)
        khoa = us['id'], us['role'], tuple(sorted(us['quyen'])), core.hom_nay(), tuple(sorted(q.items()))
        return core.nho(db, duong, khoa, lambda: core.San.goi(dong_goi(tinh())), 12), extra

    def chay_mau(self, tk, method, duong, fn, can, body, q, data, ip):
        """Trang đang xem dữ liệu mẫu: người và quyền lấy từ kho thật, chức năng chạy trên kho mẫu của người đó. Không giữ khóa ghi của kho thật."""
        with core.doc() as db:
            us = self.duoc_goi(db, tk, method, duong, can, False)
            extra, cho_ghi = self.gia_han(db, us, tk), db.cho_ghi
        core.ghi_sau(cho_ghi)
        kho_mau.kiem(method, duong)
        with kho_mau.muon(us, method) as db:
            return fn(Ctx(db, us, body, q, data, ip)), extra

    def duoc_goi(self, db, tk, method, duong, can, mo):
        us = self.nguoi_dung(db, tk)
        if not us and not mo:
            raise Loi('Hãy đăng nhập lại', 401)
        if can and not quyen.co(us, *can):
            raise Loi('Tài khoản của bạn chưa được mở chức năng này', 403)
        if method == 'POST' and not mo and duong not in KHONG_GHI and not quyen.co(us, 'ghi'):
            raise Loi('Tài khoản của bạn chỉ được xem, không sửa được dữ liệu', 403)
        return us

    def xu_ly(self, method):
        self.mau = False  # một kết nối phục vụ nhiều yêu cầu
        try:
            if self.headers.get('Transfer-Encoding') or (method == 'GET' and self.headers.get('Content-Length', '0') != '0'):
                return self.loi(400, 'Yêu cầu không hợp lệ')
            u = urlsplit(self.path)
            if u.path not in HOI_LAP and not u.path.startswith('/noi-bo/'):
                don_may.RANH.lam()  # có người dùng thật; các lượt trình duyệt tự hỏi thì không tính
            if u.path.startswith('/noi-bo/'):
                return self.noi_bo(method, u)
            if noi_bo.CO and not u.path.startswith('/api/') and not noi_bo.doc_danh_tinh(self.headers.get('X-HP-Danh-Tinh'), method, self.path):
                return self.loi(401, 'Hãy đăng nhập lại')
            if not u.path.startswith('/api/'):
                return self.tinh(unquote(u.path), u.query) if method == 'GET' else self.loi(404, 'Không có')
            dt_ = noi_bo.doc_danh_tinh(self.headers.get('X-HP-Danh-Tinh'), method, self.path) if noi_bo.CO else None
            if noi_bo.CO and not dt_:
                return self.loi(401, 'Hãy đăng nhập lại')
            if noi_bo.CO and u.path in ('/api/login', '/api/logout', '/api/setup', '/api/password'):
                return self.loi(403, 'Đăng nhập và mật khẩu quản lý ở Trung tâm')
            self.mau = du_an.DV and self.headers.get('X-Mau') == '1'
            r = ROUTES.get((method, u.path))
            if not r:
                return self.loi(404, 'Không có chức năng này')
            fn, can, raw = r
            if u.path in KHOA_THU:
                return self.loi(403, 'Bản dùng thử đã khóa chức năng này')
            mo = (method, u.path) in MO
            tk = dict(p.strip().split('=', 1) for p in (self.headers.get('Cookie') or '').split(';') if '=' in p).get('crm', '') if not noi_bo.CO else dt_
            body, data = {}, b''
            if method == 'POST':
                # Buộc header riêng để trang web khác không gửi lệnh thay người dùng
                n = self.headers.get('Content-Length') or '0'
                if not n.isdecimal() or len(n) > 12:
                    return self.loi(400, 'Dữ liệu gửi lên chưa đúng')
                # Gói nhỏ thì đọc hết trước khi từ chối: đóng kết nối lúc còn dữ liệu chưa đọc, Windows cắt ngang và người dùng không thấy câu báo
                data = self.rfile.read(int(n)) if int(n) <= 10_000 else None
                if self.headers.get('X-CRM') != '1':
                    return self.loi(403, 'Yêu cầu không hợp lệ')
                kiem_khoa, tran_mo = MO_KHOA.get(u.path, (None, 10_000)) if mo else (None, 0)
                if int(n) > (tran_mo if mo else 12_000_000 if u.path in LON else 1_000_000):
                    return self.loi(413, 'Tệp quá lớn (tối đa 12 MB)' if u.path in LON else 'Nội dung gửi lên quá dài')
                if not mo:  # người lạ, người không có quyền không được bắt máy chủ đọc dữ liệu lớn
                    with core.doc() as db:
                        self.duoc_goi(db, tk, method, u.path, can, mo)
                if data is None and kiem_khoa:
                    with core.doc() as db:
                        kiem_khoa(db, self.headers.get('Authorization'), (dt_ or {}).get('ip') or (CONG_KHAI and self.headers.get(CONG_KHAI)) or self.client_address[0])
                if data is None:
                    data = self.rfile.read(int(n))
                if not raw:
                    body = json.loads(data or b'{}')
                    if not isinstance(body, dict):
                        return self.loi(400, 'Dữ liệu gửi lên chưa đúng')
            q, ip = dict(parse_qsl(u.query)), (dt_ or {}).get('ip') or (CONG_KHAI and self.headers.get(CONG_KHAI)) or self.client_address[0]
            chay = lambda db: self.chay(db, tk, method, u.path, fn, can, mo, body, q, data, ip)
            xong = False
            if self.mau and (method, u.path) not in kho_mau.NGOAI:
                kq, extra = self.chay_mau(tk, method, u.path, fn, can, body, q, data, ip)
                xong = True
            elif method == 'GET' or u.path in CHI_DOC:
                try:
                    with _xep_nang((dt_ or {}).get('n') or 0) if method == 'GET' and u.path.startswith(NANG) else _KHONG_CHO, core.doc() as db:
                        db.nguoi_mo = True
                        kq, extra = chay(db)
                        cho_ghi = db.cho_ghi
                    core.ghi_sau(cho_ghi)
                    xong = True
                except sqlite3.OperationalError as e:
                    if 'readonly' not in str(e):  # chức năng đọc nhưng lần này cần ghi: chạy lại bằng kết nối ghi
                        raise
            if not xong:
                with MOT_LAN.lan((dt_ or {}).get('n') or tk, u.path, None if mo or method == 'GET' else self.headers.get('X-Lan'), data) as lan:
                    if lan.kq is not None:
                        return self.tra(200, lan.kq)
                    if not LOCK.acquire(timeout=CHO_GHI):
                        raise Loi('Máy chủ đang bận, thao tác chưa được lưu. Chờ vài giây rồi bấm lại', 503)
                    try:
                        db = core.db()
                        try:
                            kq, extra = chay(db)
                            db.commit()
                        except BaseException:
                            db.rollback()
                            raise
                    finally:
                        LOCK.release()
                    if not isinstance(kq, (Tep, core.San)) and '_cookie' not in (kq or {}):
                        lan.kq = dong_goi(kq if kq is not None else {'ok': True})
            if isinstance(kq, Tep) and kq.xem:
                return self.tra(200, kq.data, kq.mime, cache='private, max-age=31536000, immutable')
            if isinstance(kq, Tep):
                them, ten_tep = [], "attachment; filename*=UTF-8''" + quote(kq.name)
                if kq.mime == dau_vet.XLSX and kq.ai and not kq.name.startswith('mau-'):  # tệp mẫu để điền thì không có gì để truy vết
                    kq.data, so = dau_vet.dong(kq.data, kq.ai, du_an.TEN)
                    them = [('X-HP-Dong', str(so))] if noi_bo.CO else []
                return self.tra(200, kq.data, kq.mime, [('Content-Disposition', ten_tep), *them])
            if isinstance(kq, core.San):
                return self.tra(200, kq, extra=extra)
            kq = kq if kq is not None else {'ok': True}
            if '_cookie' in kq:
                extra, kq = [self.cookie(kq['_cookie'])], {'ok': True}
            self.tra(200, dong_goi(kq), extra=extra)
        except Loi as e:
            self.loi(e.code, e.msg, getattr(e, 'them', None))
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except (ValueError, RecursionError):
            self.ghi_loi()
            self.loi(400, 'Dữ liệu gửi lên chưa đúng')
        except sqlite3.OperationalError:
            self.ghi_loi()
            self.loi(500, 'Không ghi được dữ liệu. Kiểm tra ổ đĩa máy chủ còn chỗ trống không, thao tác chưa được lưu')
        except Exception:
            self.ghi_loi()
            self.loi(500, 'Phần này đang gặp lỗi nên chưa đọc được. Dữ liệu không bị ảnh hưởng' if self.command == 'GET' else 'Phần mềm gặp lỗi, thao tác chưa được lưu')

    def noi_bo(self, method, u):
        """API riêng cho Trung tâm (GIAO-KEO.md mục 4)."""
        d = noi_bo.doc_danh_tinh(self.headers.get('X-HP-Danh-Tinh'), method, self.path)
        if not d or d.get('nb') != 1:
            return self.loi(404, 'Không có')
        fn = noi_bo.DUONG.get((method, u.path))
        if not fn:
            return self.loi(404, 'Không có')
        n = self.headers.get('Content-Length') or '0'
        body = json.loads(self.rfile.read(min(int(n), 100_000)) or b'{}') if method == 'POST' else {}
        q = dict(parse_qsl(u.query))
        if method == 'GET':  # chỉ đọc: Trung tâm gom số không chặn người đang lưu
            with core.doc() as db:
                kq = fn(db, body, q)
        else:
            with LOCK:
                db = core.db()
                try:
                    kq = fn(db, body, q)
                    db.commit()
                except BaseException:
                    db.rollback()
                    raise
        self.tra(200, dong_goi(kq))

    def cookie(self, tk):
        return ('Set-Cookie', f'crm={tk}; Path=/; HttpOnly; SameSite=Strict;{" Secure;" if CONG_KHAI else ""} Max-Age={GIU_DANG_NHAP * 3600 if tk else 0}')

    def ghi_loi(self):
        logging.exception('%s %s', self.command, urlsplit(self.path).path)  # không ghi tham số, có thể chứa tên khách

    def tinh(self, p, q):
        kq = giao_dien.lay(p, q)
        if not kq:
            return self.loi(404, 'Không tìm thấy')
        f, giu = kq
        extra = [('ETag', f.the), ('Vary', 'Accept-Encoding')]
        if self.headers.get('If-None-Match') == f.the:
            return self.nhu_cu(extra, giu)
        nen = f.nen and self.nen()
        self.tra(200, f.nen if nen else f.data, f.mime, [*extra, *([('Content-Encoding', 'gzip')] if nen else [])], giu)


class S(ThreadingHTTPServer):
    allow_reuse_address = os.name != 'nt'
    request_queue_size = 128
    daemon_threads = True

    def server_bind(self):  # Windows: không cho mở trùng hai máy chủ trên một cổng
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def ip_mang():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))  # không gửi gì, chỉ hỏi máy dùng địa chỉ nào
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def bao_duong():
    """Gộp sẵn giao diện, rồi 6 giờ một lần cập nhật số liệu chọn chỉ mục."""
    if not giao_dien.GO_LOI:
        giao_dien.trang()
    try:  # dò sẵn tỉnh của các địa chỉ, để người đầu tiên mở Bản đồ, Chăm lại khách hàng khỏi chờ
        with core.doc() as db:
            ds = [r[0] for r in db.execute("SELECT DISTINCT address FROM orders WHERE address<>'' UNION SELECT DISTINCT area FROM customers WHERE area<>'' LIMIT 60000")]
        for i, a in enumerate(ds):
            tinh_cua(a)
            if i % 200 == 0:
                time.sleep(.01)  # nhường người đang dùng
    except sqlite3.Error:
        logging.exception('Dò sẵn tỉnh')
    while True:
        time.sleep(6 * 3600)
        try:
            core.bao_duong()
        except sqlite3.Error:
            logging.exception('Bảo dưỡng dữ liệu')


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    du_an._kiem_luc_mo()
    try:
        sv = S((os.environ.get('CRM_HOST', '0.0.0.0'), PORT), H)
    except OSError:
        print(f'Cổng {PORT} đang được dùng. Có thể CRM đã mở sẵn: http://localhost:{PORT}')
        return 3  # MO-CRM.bat gặp mã 3 thì không mở lại
    os.makedirs(os.path.dirname(core.DB_PATH), exist_ok=True)
    logging.basicConfig(level=logging.WARNING, format='%(asctime)s %(message)s', handlers=[
        logging.StreamHandler(), logging.handlers.RotatingFileHandler(
            os.path.join(os.path.dirname(core.DB_PATH), 'loi.log'), maxBytes=1_000_000, backupCount=3, encoding='utf-8')])
    su_co.gan(os.path.dirname(core.DB_PATH))
    if BAN_LE:
        tu_lam.nap()  # sau khi có sổ lỗi, để tệp khai hỏng còn được ghi lại
    try:
        with LOCK:
            db = core.db()
            if BAN_LE:
                cham_lai.nang_cap(db)
            # Sau Trung tâm thì dự án không giữ mật khẩu, nhìn vào đây lúc nào cũng như chưa cài: bung 5 bản sao ra đọc làm Thezela mở chậm thêm 24 giây (28/12)
            if not noi_bo.CO and chua_cai(db) and sao_luu.co_ban_dung_duoc():
                print('CHÚ Ý: dữ liệu đang trống nhưng có bản sao lưu. Đóng cửa sổ này rồi chạy KHOI-PHUC.bat nếu muốn lấy lại.')
            cuoi = db.execute('SELECT MAX(created) FROM activities').fetchone()[0] or ''
            if cuoi[:10] > core.cong_ngay(core.hom_nay(), 1):
                print(f'CHÚ Ý: đồng hồ máy đang là {core.ngay_vn(core.hom_nay())} nhưng dữ liệu có tới {core.ngay_vn(cuoi)}. Kiểm tra lại ngày giờ.')
    except SystemExit as e:
        print(e)
        return 3
    threading.Thread(target=sao_luu.vong_lap, daemon=True).start()
    threading.Thread(target=bao_duong, daemon=True).start()
    threading.Thread(target=don_may.vong_gon, args=(core.nghi_bot, core.don_nho, core.moi_nhip, float(os.environ.get('HP_NHIP_NEN') or 20)), daemon=True, name='giu-ram-gon').start()
    if BAN_LE:
        threading.Thread(target=kiem_so.vong_lap, daemon=True).start()
        threading.Thread(target=tu_lam.vong_lap, daemon=True, name='tu-lam').start()
    ip = ip_mang()
    print(f'CRM {du_an.TEN} đang chạy.\n  Máy này:       http://localhost:{PORT}')
    if ip:
        print(f'  Máy cùng wifi: http://{ip}:{PORT}')
    print('Đóng cửa sổ này là tắt phần mềm.')
    try:
        sv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
