"""Máy chủ Trung tâm: cổng duy nhất mở ra mạng nội bộ. Kiểm phiên, phục vụ màn Trung tâm, chuyển tiếp yêu cầu sang từng dự án."""
import http.client
import importlib
import json
import logging
import logging.handlers
import os
import re
import signal
import socket
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, quote, unquote

from . import anh, api_sao_luu, bat_thuong, cho_mo, cong_dt, cua_vao, du_an, giam_sat, goi_thue, golive, gom, huong_dan, len_ban, man_hinh, nen, nhan_khach, nhip_song, ns_diem_danh, ns_khong_dung, so_loi, so_yeu_cau, su_dung, suc_khoe, tai_khoan, tc_tu_xa, tep, thong_bao, toan_canh, trao_doi, viec_dv, yc_tu_giao
from .chan_don import MOT_LAN
from .nen import ROUTES, Ctx, Loi, Tep
from .noi import don_may, rut, san

PORT = int(os.environ.get('HP_PORT') or 8686)
HOST = os.environ.get('HP_HOST') or '0.0.0.0'
PROXY = os.environ.get('HP_PROXY') == '1'  # đứng sau máy chủ web https trên cùng máy: tin địa chỉ do nó ghi
COOKIE = 'hp' if PORT == 8686 else f'hp{PORT}'  # trình duyệt không tách cookie theo cổng
LON_NHAT = 12_000_000
GOI_LON, NHAN_NGUOI, NHAN_HET = 200_000, 8, 24  # gói từ mức này phải giữ chỗ: mỗi người, cả máy chủ
_dang_nhan, _khoa_nhan = {}, threading.Lock()
# Chỉ những tiêu đề này của trình duyệt được sang dự án. X-HP-*, Cookie và mọi thứ khác đều bị bỏ
CHO_QUA = ('accept', 'accept-encoding', 'accept-language', 'content-type', 'if-none-match', 'if-modified-since', 'range', 'user-agent', 'x-crm', 'x-lan', 'x-mau')
KHONG_TRA = {'connection', 'keep-alive', 'transfer-encoding', 'upgrade', 'trailer', 'proxy-authenticate', 'set-cookie', 'content-length', 'server', 'date'}
CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
KHONG_DO = (nhip_song.DUONG, trao_doi.DUONG, '/tt/api/tb/dem', '/tt/api/hoi-tham', '/tt/api/hoi-tham/gui', '/tt/api/phong-lap-trinh/dau-vao/nhip', '/tt/api/phong-lap-trinh/duyet/nhip', '/tt/api/phong-lap-trinh/github/nhip', '/tt/api/phong-lap-trinh/dieu-phoi/nhip', '/tt/api/phong-lap-trinh/ban-do/nhip')  # sa bàn tự hỏi 5 giây một lần, thẻ Đầu vào và Duyệt việc 3 giây một lần, chat chờ tin tới 25 giây một lượt: tính vào thì hệ thống yên cũng thành đông, thành chậm. Phiếu hỏi thăm: không để lại giờ có người gửi, kể cả lượt màn tự tải lại sau khi gửi
THEM = []  # mô-đun viết thêm (api_du_an.py)
for _m in ('api_du_an', 'api_da_tinh_nang', 'api_doi_tac', 'api_gioi_thieu', 'tao_nhanh', 'bo_nao', 'api_ban_do', 'van_phong', 'boi_canh', 'cai_dat_ht', 'api_cua_vao', 'ghim', 'khach_thue', 'goi_ban', 'khach_mau', 'so_cuu', 'api_sao_luu', 'thong_bao', 'cho_khach', 'gui_tin', 'theo_doi_tin', 'tra_loi_tin', 'ns_nen', 'ns_nghi_khoa', 'ns_ho_so', 'ns_ca_de_nghi', 'ns_cham_cong', 'ns_don_tu', 'ns_bang_cong', 'ns_xep_ca', 'ngoai_gio', 'ns_luong', 'kiem_so', 'giao_viec', 'viec_them', 'viec_nguoi', 'viec_phan_hoi', 'viec_bang', 'viec_mau', 'noi_chuyen', 'viec_ngay', 'muc_tieu', 'mt_luu', 'mt_duyet', 'mt_nguoc', 'mt_bo', 'mt_soi', 'mt_ra', 'mt_cay', 'viec_nhac', 'vinh_danh', 'cham_ngon', 'yc_duyet', 'yc_quyet', 'yc_sua', 'yc_lich_su', 'yc_nv', 'xem_tu_xa', 'yc_tu_xa', 'yc_giao_doi', 'yc_tu_gom', 'yc_tu_giao', 'yc_phieu', 'lo_trinh', 'dac_ta', 'hoi_dong', 'phong_claude', 'phong_lap_trinh', 'phong_marketing', 'pl_git', 'pl_dau_vao', 'pl_github', 'pl_ban_do', 'pl_dieu_phoi', 'pl_doi_nguoi', 'pl_bao_cao', 'van_hanh', 'dieu_hanh', 'tri_thuc', 'dx_xep', 'pl_nhom', 'kiem_dem', 'hoi_tham', 'nguoi_moi', 'trang_toi', 'loi_khen', 'hieu_nang', 'cai_tien', 'ns_diem_danh', 'ns_khong_dung', 'api_ns_diem', 'gui_thu', 'day_may', 'trao_doi', 'trao_doi_phong', 'trao_doi_ghim', 'trao_doi_tin', 'trao_doi_viec', 'viec_ket', 'trao_doi_ht', 'trao_doi_cho', 'trao_doi_link', 'nv_ai', 'nv_ai_chat', 'nv_ai_bc', 'nv_ai_phu_trach', 'nv_ai_nhan', 'bo_nao_ke', 'tro_ly', 'tro_ly_nhac', 'tro_ly_bao_cao', 'tro_ly_hoi', 'bao_cao_sang', 'tang_toc', 'suc_khoe_so', 'tin_tuc', 'api_tin_bao', 'tin_thich', 'cau_truc', 'cau_truc_da', 'ct_sua', 'ct_ke_hoach', 'on_dinh', 'ct_khong_gian', 'ct_loi', 'ct_db', 'khoa_ket_noi', 'cau_hinh', 'api_khach_web', 'goi_roi_di', 'chi_phi', 'ct_tinh_nang', 'tim_chuc_nang'):
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), _m + '.py')):
        THEM.append(importlib.import_module('.' + _m, __package__))


def duong_sach(p):
    """Đường dẫn đã giải mã, hoặc None nếu lạ: '..', '//', gạch ngược, ký tự điều khiển, mã hóa hai lần."""
    if not p.startswith('/') or re.search(r'%(?![0-9a-fA-F]{2})', p):
        return None
    d = unquote(p, errors='strict')
    if re.search(r'%[0-9a-fA-F]{2}|[\x00-\x1f\x7f\\#?]|//', d) or any(x in ('.', '..') for x in d.split('/')):
        return None
    return d


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    timeout = 30
    wbufsize = 65536
    disable_nagle_algorithm = True
    con_du = 0  # số byte thân lệnh chưa đọc

    def log_message(self, *a):
        pass

    def finish(self):
        """Từ chối lúc lệnh lớn còn đang tới: gửi trọn câu trả lời, đọc bỏ phần còn lại tối đa 2 giây rồi mới đóng. Đóng ngay thì máy người gửi bị cắt nối, chỉ thấy mất mạng."""
        if self.con_du:
            try:
                self.wfile.flush()
                self.connection.shutdown(socket.SHUT_WR)
                han = time.monotonic() + 2
                while (cho := han - time.monotonic()) > 0:
                    self.connection.settimeout(cho)
                    if not self.connection.recv(65536):
                        break
            except OSError:
                pass
        super().finish()

    def do_GET(self):
        self.phuc_vu('GET')

    def do_POST(self):
        self.phuc_vu('POST')

    def do_HEAD(self):
        """Chỉ cho nơi theo dõi bên ngoài hỏi còn sống không."""
        self.phien_moi = []
        self.close_connection = True
        self.song() if self.path == '/healthz' else self.tra(405, b'', extra=[('Allow', 'GET, POST'), ('Connection', 'close')])

    def song(self):
        tot = giam_sat.khoe()
        khach = b',"khach":"' + goi_thue.MA.encode() + b'"' if goi_thue.LA_KHACH else b''  # Bàn điều hành hỏi để biết tên miền trỏ đúng công ty
        self.tra(200 if tot else 503, (b'{"ok":true' if tot else b'{"ok":false') + khach + b'}')

    def phuc_vu(self, method):
        """Đo từ lúc nhận đủ yêu cầu tới lúc bắt đầu trả lời, để mạng của người dùng chậm không bị tính cho máy chủ."""
        self.dau, self.xong, self.ma_tra, self.sach, self.co_nguoi, self.so_byte, self.sau = time.perf_counter(), 0, 0, None, None, 0, []
        self.ly_do, self.ngoai, self.nghi = '', False, ''
        try:
            self.xu_ly(method)
        finally:
            try:
                if self.ma_tra:
                    cua_vao.sau(self, method)
            finally:
                nen.nha()  # trình duyệt giữ đường nối thêm 30 giây; kết nối dữ liệu thì trả ngay cho luồng khác
            if self.nghi:
                cho_mo.dem(self.nghi)
            elif self.ma_tra and not (self.sach in KHONG_DO and self.ma_tra == 200):
                ms = (self.xong - self.dau) * 1000
                nhip_song.dem(self.sach, self.ma_tra, ms, self.so_byte)
                suc_khoe.do(method, self.sach, self.ma_tra, ms, self.ip(), self.co_nguoi, self.so_byte, self.ly_do)
            if self.sau:
                self.lam_sau()

    def lam_sau(self):
        """Việc hàm @route để lại (x.sau): đẩy câu trả lời ra trước rồi mới làm, để người gọi không phải chờ."""
        try:
            self.wfile.flush()
        except OSError:  # người gọi vừa rớt mạng: việc đã ghi rồi nên vẫn phải báo cho người khác
            self.close_connection = True
        for fn in self.sau:
            try:
                fn()
            except Exception:
                logging.exception('Việc làm sau khi trả lời bị lỗi')

    def send_response(self, code, message=None):
        self.ma_tra, self.xong = code, time.perf_counter()
        self.send_response_only(code, message)  # như bản gốc nhưng không gửi tiêu đề Server: đừng nói cho người ngoài biết đang chạy bằng gì
        self.send_header('Date', self.date_time_string())

    # ---------- Trả lời ----------
    def nen_duoc(self):
        return 'gzip' in (self.headers.get('Accept-Encoding') or '')

    def tra(self, code, data, mime='application/json; charset=utf-8', extra=(), cache='no-store'):
        extra = list(extra)
        if mime.startswith('application/json') and code == 200 and self.command == 'GET':
            the = ('ETag', san.dau(data))
            if self.headers.get('If-None-Match') == the[1]:
                return self.nhu_cu([the, *self.phien_moi, *extra], cache)
            extra.append(the)
        if mime.startswith(('application/json', 'text/html')) and all(k != 'Content-Encoding' for k, _ in extra):
            data, them = san.san_gui(data, self.nen_duoc())
            extra += them
        self.send_response(code)
        for k, v in [('Content-Type', mime), ('Content-Length', str(len(data))), ('X-Content-Type-Options', 'nosniff'), ('X-Frame-Options', 'DENY'),
                     ('X-Robots-Tag', 'noindex, nofollow'), ('Referrer-Policy', 'no-referrer'), ('Cache-Control', cache),
                     ('Content-Security-Policy', CSP), *self.phien_moi, *extra]:
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)
            self.so_byte = len(data)

    def nhu_cu(self, extra, cache):
        """Trình duyệt đang giữ đúng nội dung này rồi: chỉ báo không đổi."""
        self.send_response(304)
        for k, v in [*extra, ('Cache-Control', cache)]:
            self.send_header(k, v)
        self.end_headers()

    def loi(self, code, msg, dong=True):
        if dong:
            self.close_connection = True
        self.tra(code, json.dumps({'loi': tep.nhan.doi(msg)}, ensure_ascii=False).encode(), extra=[('Connection', 'close')] if dong else [])

    def sang(self, noi):
        self.tra(302, b'', 'text/plain; charset=utf-8', [('Location', noi)])

    def trang_bao(self, code, tieu, mo, nut=('/', 'Về trang chính'), tu_lai=0):
        self.tra(code, tep.trang_bao(tieu, mo, nut, tu_lai), 'text/html; charset=utf-8')

    # ---------- Phiên ----------
    def qua_web(self):
        return PROXY and self.client_address[0] in tai_khoan.MAY_NAY and 'X-Forwarded-For' in self.headers

    def ip(self):
        """Địa chỉ thật của người dùng. Lấy mục cuối vì chỉ mục đó do máy chủ web ghi, phần trước người dùng tự bịa được."""
        return (self.headers.get_all('X-Forwarded-For')[-1].rsplit(',', 1)[-1].strip()[:45] or '?') if self.qua_web() else self.client_address[0]

    def cookie(self, tk):
        return ('Set-Cookie', f'{COOKIE}={tk}; Path=/; HttpOnly; SameSite=Strict; Max-Age={tai_khoan.gio_giu() * 3600 if tk else 0}' + ('; Secure' if self.qua_web() and self.headers.get('X-Forwarded-Proto') == 'https' else ''))

    def cookie_may(self, v):
        """Để lần sau nhận ra máy này. Không cho vào được gì, chỉ dùng để khỏi báo nhầm "máy lạ"."""
        return ('Set-Cookie', f'{COOKIE}may={v}; Path=/tt/api/; HttpOnly; SameSite=Strict; Max-Age=34560000' + ('; Secure' if self.qua_web() and self.headers.get('X-Forwarded-Proto') == 'https' else ''))

    def nguoi(self):
        """Tài khoản đang đăng nhập hoặc None. Tự gia hạn phiên khi đang dùng."""
        ck = dict(p.strip().split('=', 1) for p in (self.headers.get('Cookie') or '').split(';') if '=' in p)
        self.tk, self.dau_may = ck.get(COOKIE, ''), ck.get(COOKIE + 'may', '')[:100]
        u, gia_han = tai_khoan.theo_phien(self.tk, not (self.sach == '/tt/api/tb/day' or self.sach == '/tt/api/tb/dem' and 'an=1' in self.path))
        if u and not cua_vao.giu_phien(u, self.tk, self.ip()):
            u = gia_han = None
        self.co_nguoi = u and u['id']
        if gia_han:
            self.phien_moi = [self.cookie(self.tk)]
        return u

    # ---------- Phân đường ----------
    def xu_ly(self, method):
        self.phien_moi = []
        try:
            n = self.headers.get('Content-Length') or '0'
            if self.headers.get('Transfer-Encoding') or not n.isdecimal() or len(n) > 12 or (method == 'GET' and n != '0') or len(self.headers.get_all('Content-Length') or ()) > 1:
                return self.loi(400, 'Yêu cầu không hợp lệ')
            self.con_du = int(n)
            tho, _, q = self.path.partition('?')
            try:
                d = self.sach = duong_sach(tho)
            except UnicodeDecodeError:
                d = None
            if d is None or not q.isascii() or not q.isprintable():
                return self.loi(400, 'Đường dẫn không hợp lệ')
            if method == 'GET' and d == '/healthz':
                return self.song()
            if kq := cua_vao.xet(self, method, d):
                return self.xem_truoc(d) if kq == 'xem_truoc' and method == 'GET' else self.chan_cua(method, d, int(n), *(kq if kq != 'xem_truoc' else (403, 'may_quet', 0)))
            if cam := goi_thue.bi_chan(method, d):
                if int(n) <= 10_000:
                    self.doc_het(int(n))
                return self.loi(*cam)
            if d.startswith('/dt/'):  # cổng đối tác: phiên, cookie, sổ đường riêng, không bao giờ xuống tới phần của nhân viên bên dưới
                return cong_dt.phuc_vu(self, method, d, q, int(n))
            if d.startswith(nhan_khach.DUONG):  # landing page gửi khách vào: chỉ ghi, tự xét trang và mã form
                return nhan_khach.nhan(self, method, d, int(n))
            if d.startswith('/tt/api/'):
                return self.api(method, d, q, int(n))
            if method == 'GET' and d == '/':
                return self.khung('/')  # màn đầu của mọi người là Trang của tôi, kể cả người chỉ có một dự án
            if method == 'GET' and d in ('/admin', '/admin/'):
                return self.quan_tri(d)
            if method == 'GET' and d in cua_vao.TRANG_DT:
                return self.tra(200, cong_dt.trang(), 'text/html; charset=utf-8')
            if method == 'GET' and d == '/robots.txt':
                return self.tra(200, man_hinh.ROBOTS.encode(), 'text/plain; charset=utf-8', cache='public, max-age=86400')
            if method == 'GET' and (m := man_hinh.tach(d, du_an.CAM)):
                return self.xem_man(*m, d, q)
            if method == 'GET' and d.startswith('/tt/logo/'):
                return self.logo(d[9:])
            if method == 'GET' and d == '/tt/anh':
                return self.anh(dict(parse_qsl(q)))
            if method == 'GET' and (d.startswith('/tt/') or d in ('/favicon.ico', '/sw.js')):
                if not tep.cong_khai(d) and not self.nguoi():
                    return self.loi(401, 'Hãy đăng nhập lại', dong=False)
                return self.tinh(tep.lay(d, q))
            if method == 'GET' and (d == '/huong-dan' or d.startswith('/huong-dan/')):
                return self.huong_dan(d[11:])
            self.chuyen(method, tho, d, q, int(n))
        except Loi as e:
            self.loi(e.code, e.msg)
        except (ConnectionError, TimeoutError):
            self.close_connection, self.con_du = True, 0
        except (ValueError, RecursionError):
            self.ghi_loi()
            self.loi(400, 'Dữ liệu gửi lên chưa đúng')
        except sqlite3.OperationalError:
            self.ghi_loi()
            self.loi(500, 'Không ghi được dữ liệu. Kiểm tra ổ đĩa máy chủ còn chỗ trống không, thao tác chưa được lưu')
        except Exception:
            self.ghi_loi()
            self.loi(500, 'Phần này đang gặp lỗi nên chưa đọc được. Dữ liệu không bị ảnh hưởng' if self.command == 'GET' else 'Phần mềm gặp lỗi, thao tác chưa được lưu')

    # ---------- Cửa vào ----------
    def chan_cua(self, method, d, n, ma, ly_do, cho):
        """Từ chối ở cửa: không nói lý do, không tên công ty, chỉ có mã để báo quản trị."""
        self.ly_do = ly_do
        if n and n <= 10_000:
            self.doc_het(n)
        bao = cua_vao.ma_bao(self.ip())
        them = [('Retry-After', str(cho))] if cho else []
        self.close_connection = True
        if method == 'GET' and not d.startswith('/tt/') and '/api/' not in d:
            return self.tra(ma, tep.trang_chan(bao, cho), 'text/html; charset=utf-8', [*them, ('Connection', 'close')])
        self.tra(ma, json.dumps({'loi': f'Chưa mở được từ nơi này. Báo mã {bao} cho {"người phụ trách dự án" if d.startswith("/dt/") else "người quản trị"}'}, ensure_ascii=False).encode(), extra=[*them, ('Connection', 'close')])

    def khach_dt(self):
        return cong_dt.nguoi(self)

    def xem_truoc(self, d):
        """Máy của Facebook, Slack... đọc tên và ảnh của link. Không có mã giao diện, không có dữ liệu."""
        if d in cua_vao.TRANG_DT:
            return self.tra(200, cong_dt.trang(), 'text/html; charset=utf-8')
        if d.startswith('/tt/img/xem-') or d in ('/favicon.ico', '/robots.txt'):
            return self.tra(200, man_hinh.ROBOTS.encode(), 'text/plain; charset=utf-8') if d == '/robots.txt' else self.tinh(tep.lay(d, self.path.partition('?')[2]))
        m = man_hinh.tach(d, du_an.CAM) if d not in ('/', '/admin', '/admin/') else ('', 'tong-quan' if d != '/' else '')
        if not m:
            return self.chan_cua('GET', d, 0, 403, 'may_quet', 0)
        https = self.qua_web() and self.headers.get('X-Forwarded-Proto') == 'https'
        self.tra(200, tep.trang_the(m[1], man_hinh.goc(self.headers.get('Host'), https), d), 'text/html; charset=utf-8')

    def la_cong_khai(self, d):
        """Phần người chưa đăng nhập cần để mở được trang đăng nhập."""
        return d in ('/', '/admin', '/admin/', '/robots.txt') or bool(man_hinh.tach(d, du_an.CAM)) or tep.cong_khai(d)

    def ghi_loi(self):
        logging.exception('%s %s', self.command, self.path.partition('?')[0][:200])

    def khung(self, duong, man=''):
        """Chưa đăng nhập: trang đăng nhập nhỏ. Đăng nhập rồi mới gửi khung đủ các màn."""
        https = self.qua_web() and self.headers.get('X-Forwarded-Proto') == 'https'
        ham = tep.trang if self.co_nguoi or self.co_nguoi is None and self.nguoi() else tep.trang_vao
        self.tra(200, ham(man, man_hinh.goc(self.headers.get('Host'), https), duong), 'text/html; charset=utf-8')

    def xem_man(self, khu, man, d, q):
        """Link gửi cho nhau của một màn. Đã đăng nhập: vào thẳng màn, quyền do màn đó tự kiểm. Chưa: khung đăng nhập kèm tên, ảnh của màn, dự án nào cũng trả y như nhau."""
        if self.nguoi():
            return self.sang(man_hinh.dich(khu, man, q))
        self.khung(d, man)

    def quan_tri(self, d):
        """Khu quản trị: cùng khung với trang chính, trình duyệt nhìn đường dẫn để chọn menu. Nhân viên thường bị chặn ngay ở đây; dữ liệu vẫn do từng API tự kiểm vai."""
        u = self.nguoi()
        if u and u['vai_he_thong'] == 'thanh_vien':
            return self.trang_bao(403, 'Khu này dành cho quản trị', 'Tài khoản của bạn không có quyền quản trị.', ('/', 'Về trang làm việc'))
        if d != '/admin':
            return self.sang('/admin')
        self.khung('/admin', 'tong-quan')

    def huong_dan(self, ten):
        """Tài liệu hướng dẫn, phải đăng nhập, chỉ các bài người đó đọc được. ten: tên tệp, bỏ trống là mục lục, man/<mã màn> là bài của màn đó."""
        u = self.nguoi()
        if not u:
            return self.trang_bao(401, 'Đăng nhập để xem hướng dẫn', 'Tài liệu này dành cho người đang dùng CRM. Đăng nhập xong, mở lại trang này.', ('/', 'Đăng nhập'))
        if self.path.partition('?')[0] == '/huong-dan':  # thiếu gạch cuối thì ảnh, kiểu chữ sẽ gọi sai chỗ
            return self.sang('/huong-dan/')
        if ten.startswith('man/'):
            return self.sang('/huong-dan/' + huong_dan.bai_cua(ten[4:], u))
        kq = huong_dan.cho(ten or 'index.html', u)
        if not kq:
            return self.trang_bao(404, 'Chưa có bài này', 'Bài đã đổi tên, hoặc thuộc màn bạn chưa được mở. Mở mục lục để tìm lại.', ('/huong-dan/', 'Mở mục lục'))
        self.tinh(kq)

    def tinh(self, kq):
        """kq: (Phan, cách giữ) hoặc None."""
        if not kq:
            return self.loi(404, 'Không tìm thấy', dong=False)
        f, giu = kq
        the = f.the
        if self.headers.get('If-None-Match') == the:
            return self.nhu_cu([('ETag', the)], giu)
        nen_ = f.nen and self.nen_duoc() and not f.mime.startswith('text/html')  # trang html thì tra() tự nén
        self.tra(200, f.nen if nen_ else f.data, f.mime, [('ETag', the), ('Vary', 'Accept-Encoding'), *([('Content-Encoding', 'gzip')] if nen_ else [])], giu)

    def logo(self, ma):
        u = self.nguoi()
        if not u:
            return self.loi(401, 'Hãy đăng nhập lại')
        tep_ = du_an.logo(ma) if re.fullmatch(r'[a-z][a-z0-9-]{1,30}', ma) and (u['vai_he_thong'] in ('chu', 'nhan_su') or tai_khoan.la_thanh_vien(u['id'], ma)) else None
        if not tep_:
            return self.loi(404, 'Không có logo', dong=False)
        with open(tep_, 'rb') as f:
            self.tra(200, f.read(), tep.MIME[os.path.splitext(tep_)[1].lower()], cache='private, max-age=300')

    def anh(self, q):
        if not self.nguoi():
            return self.loi(401, 'Hãy đăng nhập lại')
        data, mime = anh.doc(q.get('ma'), q.get('nho') == '1')
        self.tra(200, data, mime, cache='private, max-age=31536000, immutable')

    # ---------- API của Trung tâm ----------
    def doc_het(self, n):
        """Đọc đủ n byte trong hạn tổng 15 giây cộng 1 giây mỗi 10 KB. Hạn của ổ nối tính lại sau mỗi byte nên gửi nhỏ giọt giữ chỗ mãi được."""
        han, kq = time.monotonic() + 15 + n / 10_000, []
        while n:
            k = self.rfile.read1(min(n, 65536)) if time.monotonic() < han else b''
            if not k:
                raise TimeoutError
            kq.append(k)
            n -= len(k)
        self.con_du = 0
        return b''.join(kq)

    def doc_lon(self, n):
        """Đọc gói lớn, có giữ chỗ: nhiều tệp nặng tới cùng lúc thì báo chờ thay vì để máy chủ hết bộ nhớ."""
        if n <= GOI_LON:
            return self.doc_het(n)
        with _khoa_nhan:
            if _dang_nhan.get(self.tk, 0) >= NHAN_NGUOI or sum(_dang_nhan.values()) >= NHAN_HET:
                raise Loi('Đang có nhiều tệp tải lên cùng lúc. Chờ vài giây rồi gửi lại', 429)
            _dang_nhan[self.tk] = _dang_nhan.get(self.tk, 0) + 1
        try:
            return self.doc_het(n)
        finally:
            with _khoa_nhan:
                _dang_nhan[self.tk] -= 1
                if not _dang_nhan[self.tk]:
                    del _dang_nhan[self.tk]

    def doc_than(self, n, tran, u_can):
        """Gói nhỏ đọc hết trước khi từ chối, để Windows không cắt ngang câu báo lỗi."""
        data = self.doc_het(n) if n <= 10_000 else None
        if self.headers.get('X-CRM') != '1':
            raise Loi('Yêu cầu không hợp lệ', 403)
        if u_can:
            u_can()
        if n > tran:
            raise Loi('Tệp quá lớn (tối đa 12 MB)' if tran == LON_NHAT else 'Nội dung gửi lên quá dài', 413)
        data = self.doc_lon(n) if data is None else data
        self.dau = time.perf_counter()
        return data

    def api(self, method, d, q, n):
        r = ROUTES.get((method, d))
        u = self.nguoi()

        def duoc():
            if not r:
                raise Loi('Không có chức năng này', 404)
            if not u and not r[3]:
                raise Loi('Hãy đăng nhập lại', 401)
            if r[1] and u['vai_he_thong'] != 'chu' and u['vai_he_thong'] not in r[1]:
                raise Loi('Tài khoản của bạn chưa được mở chức năng này', 403)
            if khoa := cua_vao.LOI_GHI.get((method, d)):  # đường ghi mở cho máy cloud: khóa sai thì không nhận thân lớn
                khoa.chan_som(self.headers, self.ip())
        body, data = {}, b''
        if method == 'POST':
            data = self.doc_than(n, (LON_NHAT if r[2] is True else r[2]) if r and r[2] else 10_000 if r and r[3] else 1_000_000, duoc)
            if not r[2]:
                try:
                    body = json.loads(data.decode() or '{}')  # tự giải mã: đưa thẳng byte thì json nhận cả UTF-16 và nửa ký tự viết bằng byte thô
                    if b'\\ud' in data.lower():  # nửa ký tự lẻ: đọc được nhưng băm, ghi vào kho đều hỏng
                        # Đường mở cho người ngoài thì từ chối; người đã đăng nhập thì bỏ nửa ký tự đó, đừng bắt họ gõ lại
                        body = json.loads(json.dumps(body, ensure_ascii=False).encode('utf-8', 'strict' if r[3] else 'ignore'))
                except (ValueError, RecursionError):  # người ngoài gửi bừa: không ghi vết lỗi, kẻo đẩy mất lỗi thật
                    raise Loi('Dữ liệu gửi lên chưa đúng') from None
                if not isinstance(body, dict):
                    raise Loi('Dữ liệu gửi lên chưa đúng')
        else:
            duoc()
        x = Ctx(u, body, dict(parse_qsl(q)), data, self.ip(), self.tk, self.headers.get('Host') or '')
        x.sau, x.khoa, x.tieu_de = self.sau, self.headers.get('Authorization') or '', self.headers  # hai mục sau chỉ xem_tu_xa.Khoa đọc
        x.di_dong, x.may, x.dau_may = nen.di_dong(self.headers), nen.ten_may(self.headers.get('User-Agent')), self.dau_may
        # Phiếu hỏi thăm: nơi chống ghi trùng nhớ ai gửi kèm dấu băm nội dung, chỉ có 125 cách chấm nên dò ra được điểm. Đường này không đưa nội dung vào
        with MOT_LAN.lan((u or {}).get('id'), d, self.headers.get('X-Lan') if u and method == 'POST' else None, b'' if d == '/tt/api/hoi-tham/gui' else data) as lan:
            if lan.kq is not None:
                return self.tra(200, lan.kq)
            kq = r[0](x)
            if x.cookie is None and not x.dat_may and not isinstance(kq, Tep):
                lan.kq = json.dumps(kq if kq is not None else {'ok': True}, ensure_ascii=False, separators=(',', ':')).encode()
        if x.cookie is not None:
            self.phien_moi = [self.cookie(x.cookie)]
        if x.dat_may:
            self.phien_moi = [self.cookie_may(x.dat_may), *self.phien_moi]
        if isinstance(kq, Tep):
            if hasattr(kq, 'duong'):
                return self.gui_tep(kq)
            if kq.mime == tep.dau_vet.XLSX and u:
                kq.data, so = tep.dau_vet.dong(kq.data, u['ten'], 'Trung tâm')
                bat_thuong.xuat(u['id'], so)
            kieu = 'inline' if kq.xem else 'attachment'
            return self.tra(200, kq.data, kq.mime, [('Content-Disposition', f"{kieu}; filename*=UTF-8''" + quote(kq.name))], kq.giu)
        self.tra(200, json.dumps(kq if kq is not None else {'ok': True}, ensure_ascii=False, separators=(',', ':')).encode())

    def gui_tep(self, t):
        """Gửi tệp lớn nằm trên đĩa (t.duong) từng khúc, không đọc hết vào RAM và không giữ kết nối dữ liệu trong lúc người dùng tải chậm."""
        nen.nha()
        with open(t.duong, 'rb') as f:
            dai = os.fstat(f.fileno()).st_size
            self.send_response(200)
            for k, v in [('Content-Type', t.mime), ('Content-Length', str(dai)), ('X-Content-Type-Options', 'nosniff'), ('Cache-Control', 'no-store'),
                         ('Content-Disposition', "attachment; filename*=UTF-8''" + quote(t.name)), *self.phien_moi]:
                self.send_header(k, v)
            self.end_headers()
            while khuc := f.read(262144):
                self.wfile.write(khuc)
                self.so_byte += len(khuc)

    # ---------- Chuyển tiếp sang dự án ----------
    def chuyen(self, method, tho, d, q, n):
        ma, _, sau = d[1:].partition('/')
        sau = '/' + sau
        la_trang = method == 'GET' and sau == '/'
        if not tho.startswith('/' + ma) or not re.fullmatch(r'[a-z][a-z0-9-]{1,30}', ma) or ma in du_an.CAM:
            return self.trang_bao(404, 'Không tìm thấy trang', 'Đường dẫn này không có trong CRM.') if method == 'GET' else self.loi(404, 'Không có')
        if sau.lower().startswith('/noi-bo'):
            return self.loi(404, 'Không có')
        if sau == tc_tu_xa.DUONG:
            return tc_tu_xa.phuc_vu(self, method, ma, n, q)
        u = self.nguoi()

        def duoc():
            if not u:
                raise Loi('Hãy đăng nhập lại', 401)
            tv = tai_khoan.vao_du_an(u, ma)
            if not tv:
                raise Loi('Bạn chưa được cấp vào dự án này', 403)
            return tv
        if la_trang and not u:
            return self.sang(f'/?ve=/{ma}/')
        if d == '/' + ma:  # thiếu gạch cuối thì tệp tĩnh sẽ gọi sai chỗ
            return self.sang(f'/{ma}/' + ('?' + q if q else ''))
        try:
            than = self.doc_than(n, LON_NHAT, duoc) if method == 'POST' else None
            tv = duoc()
        except Loi as e:
            if la_trang and e.code == 403:
                chu = u['vai_he_thong'] == 'chu'
                return self.trang_bao(403, 'Bạn chưa vào được dự án này', 'Tài khoản của bạn chưa có hồ sơ trong dự án. Mở Tài khoản để thêm chính mình vào.' if chu else
                                      'Nhờ quản trị nhân sự cấp quyền, rồi mở lại trang.', (f"/admin#nhan-su?id={u['id']}", 'Mở Tài khoản') if chu else ('/?toi=chon', 'Về trang chính'))
            raise
        m = du_an.dang_chay(ma)
        if not m:
            self.nghi = ma if du_an.nghi_theo_lenh(ma) else ''  # đếm riêng, không tính là hỏng
            return self.dang_tat(ma, la_trang)
        duong, mk = tho[len(ma) + 1:] + ('?' + q if q else ''), False
        if method == 'POST' and sau in tc_tu_xa.DOI_KHOA:
            than, mk = tc_tu_xa.doi_mk(self, u, than)
        td = [('Host', '127.0.0.1')]
        for k in CHO_QUA:
            v = self.headers.get(k)
            if v and v.isprintable():
                td.append((k, v.encode('latin-1', 'ignore').decode('latin-1')))
        td.append(('X-HP-Danh-Tinh', du_an.the(m, tv['nguoi_id'], method, duong, self.ip(), bool(tv['tt']), chu=u['vai_he_thong'] == 'chu', mk=mk, cs=tai_khoan.ho_so_chu(ma) if sau.startswith('/api/nhan_vien') else None)))
        nen.nha()  # dự án có thể tính lâu: không giữ kết nối dữ liệu của Trung tâm trong lúc chờ
        with m.dem:
            m.dang += 1
        c = None
        try:
            try:
                c, r = du_an.gui(m, method, duong, td, than, cho=120)
            except TimeoutError:
                return self.loi(504, 'Dự án trả lời quá lâu, thử lại sau')
            except (OSError, http.client.HTTPException):
                return self.dang_tat(ma, la_trang, method == 'POST')
            dong = r.headers.get('X-HP-Dong') or ''
            if r.status == 200 and (method == 'GET' or dong):
                bat_thuong.qua(u['id'], ma, sau, q, int(dong) if dong.isdecimal() else 0)
            self.tra_tiep(m, c, r)
            if method == 'POST' and r.status == 200 and sau.startswith(('/api/dv/hm', '/api/nhan_vien')) and du_an.loai(ma) == 'dich_vu':
                viec_dv.thu(ma, u['id'])  # hạng mục vừa đổi thì phiếu giao việc theo ngay, không đợi vòng nền
        finally:
            with m.dem:
                m.dang -= 1

    def tra_tiep(self, m, c, r):
        dai = r.length
        dau = None
        try:
            if dai is None or dai <= 65536:  # đọc trọn trước: dự án chết giữa chừng thì còn báo lỗi được
                dau = r.read()
        except (OSError, http.client.HTTPException):
            c.close()
            return self.loi(502, 'Dự án vừa ngắt kết nối, thử lại sau ít giây')
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in KHONG_TRA and not k.lower().startswith('x-hp-'):
                self.send_header(k, v)
        for k, v in self.phien_moi:
            self.send_header(k, v)
        if r.status not in (204, 304):
            self.send_header('Content-Length', str(len(dau) if dau is not None else dai))
        self.end_headers()
        self.so_byte = len(dau) if dau is not None else dai or 0
        if dau is not None:
            self.wfile.write(dau)
            return du_an.tra(m, c, r)
        try:
            while dai > 0:
                khuc = r.read(min(dai, 262144))
                if not khuc:
                    raise ConnectionError
                self.wfile.write(khuc)
                dai -= len(khuc)
        except (OSError, http.client.HTTPException):
            c.close()
            self.close_connection = True
            return
        du_an.tra(m, c, r)

    def dang_tat(self, ma, la_trang, da_gui=False):
        tt = next((x for x in du_an.danh_sach() if x['ma'] == ma), {})
        mo = tt.get('trang_thai') in ('dang_mo', 'loi', 'chay')
        if la_trang:
            return self.trang_bao(503, f"{tt.get('ten', ma)} {'đang mở' if mo else 'đang tắt'}", 'Trang sẽ tự tải lại sau ít giây.' if mo else 'Nhờ Chủ hệ thống bật lại dự án.',
                                  ('/?toi=chon', 'Về trang chính'), 3 if mo else 0)
        self.loi(503, 'Dự án vừa ngắt kết nối. Kiểm tra lại xem thao tác đã được lưu chưa' if da_gui else
                 'Dự án đang mở lại, thử lại sau ít giây' if mo else 'Dự án đang tắt')


class S(ThreadingHTTPServer):
    allow_reuse_address = os.name != 'nt'
    request_queue_size = 256
    daemon_threads = True

    def server_bind(self):  # Windows: không cho mở trùng hai máy chủ trên một cổng
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        if self.allow_reuse_address:  # Linux: vừa tắt xong mở lại được ngay, không phải đợi cổng nguội
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind(self.server_address)  # bỏ bước tra tên máy của HTTPServer, có máy mất vài giây
        self.server_address = self.socket.getsockname()
        self.server_name, self.server_port = self.server_address[:2]

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            logging.exception('Kết nối từ %s', client_address[0])


def ip_mang():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('10.255.255.255', 1))  # không gửi gì, chỉ hỏi máy dùng địa chỉ nào
            return s.getsockname()[0]
        except OSError:
            return None


def main():
    don_may.dat_cap_phat()  # trước khi mở luồng nào
    sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    try:
        sv = S((HOST, PORT), H)
    except OSError:
        print(f'Cổng {PORT} đang được dùng. Có thể CRM đã mở sẵn: http://localhost:{PORT}')
        return 3
    os.makedirs(os.path.dirname(nen.DB_PATH), exist_ok=True)
    logging.basicConfig(level=logging.WARNING, format='%(asctime)s %(message)s', handlers=[
        logging.StreamHandler(), logging.handlers.RotatingFileHandler(
            os.path.join(os.path.dirname(nen.DB_PATH), 'loi.log'), maxBytes=1_000_000, backupCount=3, encoding='utf-8')])
    so_loi.chay()
    try:
        nen.khoi_tao()
        for m in THEM:
            if hasattr(m, 'khoi_tao'):
                m.khoi_tao()
    except SystemExit as e:
        print(e)
        return 3
    du_an.mo_het()
    gom.chay()
    suc_khoe.chay()
    threading.Thread(target=don_may.vong_gon, args=(rut, rut), daemon=True, name='giu-ram-gon').start()
    thong_bao.chay()
    yc_tu_giao.chay()  # đọc bảng của nhiều phần nên phải sau vòng khoi_tao
    ns_diem_danh.BAO_NGAY.append(trao_doi.danh_thuc)  # màn hình đổi ngay qua đường chờ tin của chat
    ns_diem_danh.chay()
    su_dung.chay()  # trước ns_khong_dung: nơi đó đọc tệp thống kê này
    ns_khong_dung.chay()
    toan_canh.chay()
    viec_dv.chay()
    if not goi_thue.LA_KHACH:  # bản của khách thuê do máy chủ sao lưu
        api_sao_luu.chay()
    print(f'CRM {tep.nhan.TEN} đang chạy.\n  Máy này:       http://localhost:{PORT}')
    if HOST == '0.0.0.0' and ip_mang():
        print(f'  Máy cùng wifi: http://{ip_mang()}:{PORT}')
    print('Dự án: ' + (', '.join(x['ten'] for x in du_an.danh_sach() if x['bat']) or 'chưa có'))
    print('Đóng cửa sổ này là tắt phần mềm.')

    def dung(*_):
        raise KeyboardInterrupt
    for s in ('SIGTERM', 'SIGBREAK'):
        if hasattr(signal, s):
            signal.signal(getattr(signal, s), dung)
    # Chạy ở luồng phụ để luồng chính nhận được lệnh tắt ngay
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    threading.Thread(target=tep.trang, daemon=True).start()  # gộp sẵn giao diện, người đầu tiên khỏi chờ
    try:
        while True:
            time.sleep(.5)
    except KeyboardInterrupt:
        pass
    print('Đang tắt các dự án...')
    sv.shutdown()
    du_an.tat_het()
    return 0
