"""Khóa chỉ đọc cho phiên Claude trên cloud: xem Sổ lỗi và số đo máy chủ khi máy của chủ dự án tắt.
Khóa chỉ mở đúng một đường GET. Không đọc được khách, đơn, tài khoản, nhân sự; không sửa được gì. CRM chỉ giữ dấu băm, tạo khóa mới thì khóa cũ hỏng ngay.
Chỉ người trong so_yeu_cau.NGUOI_XEM tạo, bỏ được khóa, phải nhập lại mật khẩu."""
import datetime as dt
import hashlib
import json
import re
import secrets
import time

from . import chan_don, goi_thue, nen, so_loi, suc_khoe
from .len_ban import dung_mk
from .nen import Loi, bay_gio, lui_ngay, nhat_ky, route
from .so_yeu_cau import duoc_xem

HAN, DAU = 90, 'hpx_'  # ngày dùng của một khóa; chữ đầu để Sổ lỗi, máy soi mã nhận ra là khóa
SO_LOI, SO_DUONG = 100, 20
MUC = {'dung': [(60, 30, 'Gọi nhanh quá, chờ một phút rồi gọi tiếp')], 'sai': [(60, 10, 'Sai khóa nhiều lần, chờ một phút rồi thử lại')]}
COT = ('id', 'ma', 'nguon', 'muc', 'loai', 'dau_tien', 'cuoi', 'lan', 'nay', 'nguoi', 'ban', 'tt', 'sua_ban')
_chan = chan_don._m.ChongDon(Loi)
_ghi_dung = 0.0


def doc():
    r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'").fetchone()
    return json.loads(r[0]) if r else {}


def _luu(d, k):
    if k:
        d.execute("INSERT OR REPLACE INTO rieng VALUES('xem_tu_xa',?)", (json.dumps(k),))
    else:
        d.execute("DELETE FROM rieng WHERE khoa='xem_tu_xa'")


def con_han(k):
    return bool(k) and bay_gio() < k['het']


def tao(uid):
    khoa = DAU + secrets.token_urlsafe(32)
    with nen.ghi() as d:
        _luu(d, {'bam': hashlib.sha256(khoa.encode()).hexdigest(), 'tao': bay_gio(), 'het': (dt.datetime.now() + dt.timedelta(days=HAN)).isoformat(timespec='seconds'), 'dung': ''})
    nhat_ky(uid, 'Khóa xem từ xa', f'Tạo khóa mới, dùng {HAN} ngày')
    return khoa


def bo(uid):
    with nen.ghi() as d:
        _luu(d, None)
    nhat_ky(uid, 'Khóa xem từ xa', 'Bỏ khóa')


def khop(tho):
    """tho: nguyên dòng Authorization."""
    m, k = re.fullmatch(r'Bearer (' + DAU + r'[\w-]{43})', str(tho or ''), re.A), doc()
    return bool(m) and con_han(k) and secrets.compare_digest(hashlib.sha256(m[1].encode()).hexdigest(), k['bam'])


def _danh_dau_dung():
    """Ghi lần dùng gần nhất, mỗi phút nhiều nhất một lần."""
    global _ghi_dung
    if time.monotonic() - _ghi_dung < 60 and _ghi_dung:
        return
    _ghi_dung = time.monotonic()
    with nen.ghi() as d:
        r = d.execute("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'").fetchone()
        if r:
            _luu(d, json.loads(r[0]) | {'dung': bay_gio()})


def loi_dang_mo():
    """Lỗi chưa sửa. Chữ đã che lúc ghi, che thêm lần nữa trước khi ra ngoài. Không trả thiết bị, ghi chú, người gặp là ai."""
    c = so_loi.mo()
    try:
        return [{**{k: r[k] for k in COT}, 'noi': so_loi.che(r['noi']), 'loi': so_loi.che(r['loi']), 'dau': [so_loi.che(v) for v in r['dau']][:14]} for r in so_loi.ds_loi(c)[:SO_LOI]]
    finally:
        c.close()


def so_do():
    """Số đo máy chủ lần gần nhất và tốc độ 24 giờ qua."""
    c = suc_khoe.mo()
    try:
        m = c.execute('SELECT luc,cpu,ram,dia,them FROM may ORDER BY luc DESC LIMIT 1').fetchone()
        t = suc_khoe._toc(c, lui_ngay(1)[:13])
    finally:
        c.close()
    may = m and {**{k: m[k] for k in ('luc', 'cpu', 'ram', 'dia')}, **{k: json.loads(m['them']).get(k) for k in ('ram_tong', 'dia_con')}}
    gon = lambda v: {k: v[k] for k in ('lan', 'hong', 'p50', 'p95', 'lau')}  # noqa: E731
    return {'may': may or None, 'lan': t['lan'], 'hong': t['hong'], 'theo_ma': {k: gon(v) for k, v in t['theo_ma'].items()},
            'duong': [{'ma': r['ma'], 'duong': so_loi.che(r['duong']), **gon(r)} for r in t['duong'][:SO_DUONG]]}


def _chu(x):
    if goi_thue.LA_KHACH or not duoc_xem(x.user):
        raise Loi('Chỉ người duyệt bản mới dùng được phần này', 403)


@route('GET', '/tt/api/so-loi/khoa', vai=('chu',))
def tinh_trang(x):
    """-> {duoc, co, tao, het, dung}. Không bao giờ trả khóa hay dấu băm."""
    if goi_thue.LA_KHACH or not duoc_xem(x.user):
        return {'duoc': False}
    k = doc()
    return {'duoc': True, 'co': con_han(k), **{c: k.get(c, '') for c in ('tao', 'het', 'dung')}}


@route('POST', '/tt/api/so-loi/khoa', vai=('chu',))
def dat(x):
    """{viec: tao|bo, mat_khau} -> {khoa?}. Khóa chỉ hiện một lần này."""
    _chu(x)
    if x.body.get('viec') not in ('tao', 'bo'):
        raise Loi('Yêu cầu chưa đúng')
    if not dung_mk(x):
        raise Loi('Mật khẩu chưa đúng')
    if x.body['viec'] == 'bo':
        return bo(x.user['id'])
    return {'khoa': tao(x.user['id'])}


@route('GET', '/tt/api/so-loi/tu-xa', mo=True)
def tu_xa(x):
    """Cần dòng Authorization: Bearer <khóa>. -> {ban, luc, loi: [...], suc_khoe}"""
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)
    if not khop(x.khoa):
        _chan.qua(x.ip, 'sai', MUC['sai'])
        raise Loi('Khóa chưa đúng hoặc đã hết hạn', 401)
    _chan.qua('khoa', 'dung', MUC['dung'])
    _danh_dau_dung()
    return {'ban': so_loi.BAN, 'luc': bay_gio(), 'loi': loi_dang_mo(), 'suc_khoe': so_do()}
