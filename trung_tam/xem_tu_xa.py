"""Khóa chỉ đọc cho phiên Claude trên cloud: xem Sổ lỗi và số đo máy chủ khi máy của chủ dự án tắt.
Khóa chỉ mở đúng một đường GET. Không đọc được khách, đơn, tài khoản, nhân sự; không sửa được gì. CRM chỉ giữ dấu băm, tạo khóa mới thì khóa cũ hỏng ngay.
Chỉ người trong so_yeu_cau.NGUOI_XEM tạo, bỏ được khóa, phải nhập lại mật khẩu."""
import datetime as dt
import hashlib
import json
import re
import secrets
import time

from . import chan_don, cua_vao, goi_thue, khoa_noi_dung, nen, so_loi, suc_khoe
from .len_ban import dung_mk
from .nen import Loi, bay_gio, lui_ngay, nhat_ky, route, tu_gio
from .so_yeu_cau import duoc_xem

HAN = 90  # ngày dùng của một khóa
SO_LOI, SO_DUONG = 100, 20
COT = ('id', 'ma', 'nguon', 'muc', 'loai', 'dau_tien', 'cuoi', 'lan', 'nay', 'nguoi', 'ban', 'tt', 'sua_ban')
_chan = chan_don._m.ChongDon(Loi)


class Khoa:
    """Một khóa riêng cho máy gọi vào, mỗi khóa chỉ mở đúng đường gọi kiem(). o: ô trong bảng rieng; dau: chữ đầu của khóa; ten: tên ghi nhật ký; moi_phut: số lượt mỗi phút.
    dong: tên dòng tiêu đề riêng được mang khóa, ngoài dòng Authorization."""
    def __init__(self, o, dau, ten, moi_phut, dong=''):
        self.o, self.dau, self.ten, self.moi_phut, self.dong, self._ghi_dung = o, dau, ten, moi_phut, dong, 0.0

    def doc(self):
        r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (self.o,)).fetchone()
        try:
            k = json.loads(r[0]) if r else {}
        except ValueError:  # ô hỏng thì coi như chưa có khóa
            return {}
        return k if isinstance(k, dict) and {'bam', 'het'} <= k.keys() else {}

    def _luu(self, d, k):
        if k:
            d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (self.o, json.dumps(k)))
        else:
            d.execute('DELETE FROM rieng WHERE khoa=?', (self.o,))

    def tao(self, uid):
        khoa = self.dau + secrets.token_urlsafe(32)
        with nen.ghi() as d:
            truoc = self.doc()  # giữ dấu băm của ba khóa trước, chỉ để nói được "nơi này còn cầm khóa cũ"
            self._luu(d, {'bam': hashlib.sha256(khoa.encode()).hexdigest(), 'tao': bay_gio(), 'het': (dt.datetime.now() + dt.timedelta(days=HAN)).isoformat(timespec='seconds'), 'dung': '', 'cu': [b for b in (truoc.get('bam'), *(truoc.get('cu') or [])) if b][:3]})
        nhat_ky(uid, self.ten, f'Tạo khóa mới, dùng {HAN} ngày')
        return khoa

    def bo(self, uid):
        with nen.ghi() as d:
            self._luu(d, None)
        nhat_ky(uid, self.ten, 'Bỏ khóa')

    def khop(self, tho):
        """tho: nguyên dòng Authorization."""
        if not (m := re.fullmatch(r'Bearer (' + self.dau + r'[\w-]{43})', str(tho or ''), re.A)):  # sai dạng thì khỏi đọc kho
            return False
        k = self.doc()
        return con_han(k) and secrets.compare_digest(hashlib.sha256(m[1].encode()).hexdigest(), k['bam'])

    def khop_dau(self, h):
        """h: các dòng tiêu đề. Khóa ở dòng riêng (chỉ khóa, hoặc Bearer <khóa>) hoặc ở Authorization. Dòng nào gửi lặp thì từ chối, không đoán lấy dòng nào."""
        rieng, chung = h.get_all(self.dong) or [], h.get_all('Authorization') or []
        if len(rieng) > 1 or len(chung) > 1:
            return False
        return any(self.khop(v) for v in ('Bearer ' + rieng[0].removeprefix('Bearer ') if rieng else '', *chung))

    def _sai(self, ip):
        _chan.qua(ip, 'sai', [(60, 10, 'Sai khóa nhiều lần, chờ một phút rồi thử lại')])
        raise Loi('Khóa chưa đúng hoặc đã hết hạn', 401)

    def chan_som(self, h, ip):
        """may_chu gọi trước khi nhận thân lớn của đường khai ở loi_ghi: sai khóa thì dừng ở đây, có đếm lần sai."""
        if not self.khop_dau(h):
            self._sai(ip)

    def _danh_dau_dung(self):
        """Ghi lần dùng gần nhất, mỗi phút nhiều nhất một lần."""
        if time.monotonic() - self._ghi_dung < 60 and self._ghi_dung:
            return
        self._ghi_dung = time.monotonic()
        with nen.ghi() as d:
            r = d.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (self.o,)).fetchone()
            if r:
                self._luu(d, json.loads(r[0]) | {'dung': bay_gio()})

    def kiem(self, x):
        """Đường mở cho máy gọi: sai khóa thì 401, dò nhiều hay gọi dồn thì 429."""
        if goi_thue.LA_KHACH:
            raise Loi('Không có chức năng này', 404)
        if not (self.khop_dau(x.tieu_de) if self.dong else self.khop(x.khoa)):
            self._sai(x.ip)
        _chan.qua(self.o, 'dung', [(60, self.moi_phut, 'Gọi nhanh quá, chờ một phút rồi gọi tiếp')])
        self._danh_dau_dung()
        if cua_vao.la_ngoai(x.ip) and cua_vao._lan_dau(f'{self.o}:{cua_vao.mang(x.ip)}:{nen.hom_nay()}'):  # mỗi nơi mỗi ngày một dòng, để thấy khi khóa bị dùng từ nơi lạ
            nhat_ky(None, self.ten, f'Được dùng từ ngoài Việt Nam, địa chỉ {x.ip}')

    def loi_doc(self, *duong):
        """Khai các đường GET chỉ đọc mà đúng khóa này thì cửa vào cho qua, kể cả từ máy cloud ở nước ngoài. Không khai đường ghi. Chủ dự án duyệt 29/12/2026."""
        if not goi_thue.LA_KHACH:
            cua_vao.LOI_DOC.update(dict.fromkeys(duong, self.khop_dau))
            cua_vao.THEO.update({('GET', d): lambda h: khoa_noi_dung.ghi_lai(self, h) for d in duong})

    def loi_ghi(self, duong):
        """Khai một đường POST mà đúng khóa này thì cửa vào cho qua. Khóa phải có dòng tiêu đề riêng. Chủ dự án duyệt 29/12/2026 cho đúng đường báo tiến độ."""
        if not goi_thue.LA_KHACH:
            cua_vao.LOI_GHI['POST', duong] = self
            cua_vao.THEO['POST', duong] = lambda h: khoa_noi_dung.ghi_lai(self, h)

    def tinh_trang(self, x):
        """-> {duoc, co, tao, het, dung}. Không bao giờ trả khóa hay dấu băm."""
        if goi_thue.LA_KHACH or not duoc_xem(x.user):
            return {'duoc': False}
        k = self.doc()
        return {'duoc': True, 'co': con_han(k), **{c: k.get(c, '') for c in ('tao', 'het', 'dung')}}

    def dat(self, x):
        """{viec: tao|bo, mat_khau} -> {khoa?}. Khóa chỉ hiện một lần này."""
        if goi_thue.LA_KHACH or not duoc_xem(x.user):
            raise Loi('Chỉ người duyệt bản mới dùng được phần này', 403)
        if x.body.get('viec') not in ('tao', 'bo'):
            raise Loi('Yêu cầu chưa đúng')
        if not dung_mk(x):
            raise Loi('Mật khẩu chưa đúng')
        if x.body['viec'] == 'bo':
            return self.bo(x.user['id'])
        return {'khoa': self.tao(x.user['id'])}


def con_han(k):
    return bool(k) and bay_gio() < k['het']


XEM = Khoa('xem_tu_xa', 'hpx_', 'Khóa xem từ xa', 30, 'X-Xem-Key')  # dòng riêng: cổng mạng của máy cloud đã dùng Authorization cho khóa đọc yêu cầu
XEM.loi_doc('/tt/api/so-loi/tu-xa')


def loi_dang_mo():
    """Lỗi chưa sửa. Không trả thiết bị, ghi chú, người gặp là ai. Ai đăng nhập cũng gửi được chữ lên Sổ lỗi, mà nơi đọc là máy làm theo chữ: câu lỗi (loi) luôn để trống, phần còn lại chỉ có thứ đối chiếu được với mã."""
    from . import kd_soan  # tệp đó cần các tệp nạp sau tệp này
    that, co = kd_soan.ma_that(), so_loi.cac_ma()
    c = so_loi.mo()
    try:
        return [{**{k: r[k] for k in COT}, 'ma': r['ma'] if r['ma'] in co else 'không rõ', 'loi': '', **kd_soan.sach(r, that)} for r in so_loi.ds_loi(c)[:SO_LOI]]
    finally:
        c.close()


def so_do():
    """Số đo máy chủ lần gần nhất và tốc độ 24 giờ qua."""
    c = suc_khoe.mo()
    try:
        m = c.execute('SELECT luc,cpu,ram,dia,them FROM may ORDER BY luc DESC LIMIT 1').fetchone()
        t = suc_khoe._toc(c, tu_gio(1))
    finally:
        c.close()
    may = m and {**{k: m[k] for k in ('luc', 'cpu', 'ram', 'dia')}, **{k: json.loads(m['them']).get(k) for k in ('ram_tong', 'dia_con')}}
    gon = lambda v: {k: v[k] for k in ('lan', 'hong', 'p50', 'p95', 'lau')}  # noqa: E731
    return {'may': may or None, 'lan': t['lan'], 'hong': t['hong'], 'theo_ma': {k: gon(v) for k, v in t['theo_ma'].items()},
            'duong': [{'ma': r['ma'], 'duong': so_loi.che(r['duong']), **gon(r)} for r in t['duong'][:SO_DUONG]]}


@route('GET', '/tt/api/so-loi/khoa', vai=('chu',))
def tinh_trang(x):
    """-> {duoc, co, tao, het, dung}."""
    return XEM.tinh_trang(x)


@route('POST', '/tt/api/so-loi/khoa', vai=('chu',))
def dat(x):
    """{viec: tao|bo, mat_khau} -> {khoa?}."""
    return XEM.dat(x)


@route('GET', '/tt/api/so-loi/tu-xa', mo=True)
def tu_xa(x):
    """Cần dòng X-Xem-Key: <khóa>, hoặc Authorization: Bearer <khóa>. -> {ban, luc, loi: [...], suc_khoe}"""
    XEM.kiem(x)
    return {'ban': so_loi.BAN, 'luc': bay_gio(), 'loi': loi_dang_mo(), 'suc_khoe': so_do()}
