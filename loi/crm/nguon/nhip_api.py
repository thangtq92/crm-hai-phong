"""Đếm mọi lượt CRM gọi sang hệ thống khác (POS Cake, Facebook, Pancake, Claude, Google) cho màn Sức khỏe hệ thống.

Bọc quanh opener của từng nguồn: _mo = nhip_api.Cua('facebook', build_opener(...)). Chỉ ghi số lượt, thời gian chờ, mã lỗi;
không bao giờ ghi đường dẫn hay nội dung vì trong đó có khóa và dữ liệu khách. Giữ 24 giờ, chép ra nhip-api.json mỗi phút để mở lại máy không mất."""
import contextlib
import datetime as dt
import json
import logging
import os
import threading
import time
import urllib.error

from .. import core

GIU, GHI = 24, 60  # giờ giữ lại; giây giữa hai lần chép ra tệp
_khoa = threading.Lock()
_so = {}  # {mã hệ thống: {'gio': {'2026-12-27T09': [lượt, hỏng, tổng ms]}, 'tot': lúc trả lời được gần nhất, 'xau': {luc, chu}, 'tong': lượt từ khi mở máy}}
_tep_nho = {'nap': '', 'ghi': 0.0}
KHONG_NHAN = 'Không nhận khóa, hoặc khóa thiếu quyền'
_thu = threading.local()  # .dang: luồng này đang thử một khóa chưa lưu


def _tep():
    return os.path.join(os.path.dirname(core.DB_PATH), 'nhip-api.json')


def _nap():
    """Gọi khi đang giữ khóa. Đọc số của lần chạy trước, một lần cho mỗi nơi để dữ liệu."""
    t = _tep()
    if _tep_nho['nap'] == t:
        return
    _tep_nho['nap'] = t
    _so.clear()
    try:
        with open(t, encoding='utf-8') as f:
            for ma, r in json.load(f).items():
                _so[ma] = dict(gio={str(g): [int(v) for v in b][:3] for g, b in r['gio'].items()}, tot=str(r['tot']), xau=r['xau'], tong=0)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        _so.clear()  # chưa có tệp, hoặc tệp hỏng: đếm lại từ đầu


def _chep():
    """Gọi khi đang giữ khóa."""
    if time.monotonic() - _tep_nho['ghi'] < GHI and _tep_nho['ghi']:
        return
    _tep_nho['ghi'] = time.monotonic()
    tam = _tep() + '.tam'
    try:
        with open(tam, 'w', encoding='utf-8') as f:
            json.dump(_so, f, ensure_ascii=False)
        os.replace(tam, _tep())
    except OSError:
        logging.warning('Chưa chép được số lượt gọi API ra tệp')


def _loi(ma):
    return 'Không kết nối được' if not ma else KHONG_NHAN if ma in (401, 403) else 'Đang giới hạn số lần gọi' if ma == 429 else f'Máy chủ bên kia gặp sự cố (mã {ma})' if ma >= 500 else f'Từ chối yêu cầu (mã {ma})'


def ghi(he, ms, loi=None):
    """loi: None là trả lời được, 0 là không nối được, còn lại là mã HTTP. Lượt thử khóa mới không tính: nó không nói gì về khóa đang dùng."""
    if getattr(_thu, 'dang', False):
        return
    nay = dt.datetime.now()
    with _khoa:
        _nap()
        r = _so.setdefault(he, dict(gio={}, tot='', xau=None, tong=0))
        o = r['gio'].setdefault(nay.isoformat()[:13], [0, 0, 0])
        o[0] += 1
        o[1] += loi is not None
        o[2] += round(ms)
        r['tong'] += 1
        if loi is None:
            r['tot'] = nay.isoformat(timespec='seconds')
        else:
            r['xau'] = dict(luc=nay.isoformat(timespec='seconds'), chu=_loi(loi))
        if len(r['gio']) > GIU + 1:
            han = (nay - dt.timedelta(hours=GIU)).isoformat()[:13]
            r['gio'] = {g: v for g, v in r['gio'].items() if g > han}
        _chep()


@contextlib.contextmanager
def thu_khoa_moi():
    """Bọc quanh lượt hỏi thử một khóa chưa lưu: khóa dán sai không được làm khóa đang tốt bị báo hỏng."""
    cu, _thu.dang = getattr(_thu, 'dang', False), True
    try:
        yield
    finally:
        _thu.dang = cu


def khoa_moi(he, da_thu=True):
    """Vừa lưu một khóa mới: lỗi của khóa cũ không còn nghĩa. da_thu: khóa mới đã thử được, nên lần trả lời gần nhất là lúc này."""
    with _khoa:
        _nap()
        r = _so.setdefault(he, dict(gio={}, tot='', xau=None, tong=0))
        r.update(tot=dt.datetime.now().isoformat(timespec='seconds') if da_thu else '', xau=None)
        _tep_nho['ghi'] = 0.0  # chép ngay, mở lại máy không thấy lại lỗi cũ
        _chep()


def khoa_hong(he):
    """Bên kia báo khóa hỏng bằng mã khác 401, 403 (Gemini trả 400): sửa lý do của lượt vừa ghi."""
    with _khoa:
        if not getattr(_thu, 'dang', False) and he in _so and _so[he]['xau']:
            _so[he]['xau']['chu'] = KHONG_NHAN


def chua_ro(he):
    """Lượt vừa ghi không biết bên kia đã nhận chưa: không tính là hỏng."""
    with _khoa:
        if he in _so:
            _so[he]['xau'] = None


def xem(he):
    """Số 24 giờ qua của một hệ thống: lượt, hỏng, thời gian chờ trung bình, cột từng giờ (cũ tới mới), lỗi gần nhất."""
    nay = dt.datetime.now()
    with _khoa:
        _nap()
        r = _so.get(he) or dict(gio={}, tot='', xau=None, tong=0)
        cot = [list(r['gio'].get((nay - dt.timedelta(hours=i)).isoformat()[:13], (0, 0, 0))) for i in range(GIU - 1, -1, -1)]
        lan, hong, ms = (sum(c[i] for c in cot) for i in range(3))
        return dict(lan=lan, hong=hong, ms=round(ms / lan) if lan else None, cot=[c[:2] for c in cot], tot=r['tot'], xau=dict(r['xau']) if r['xau'] else None, tong=r['tong'])


class Cua:
    """Thay cho opener: open() như cũ, có đếm. tho: opener gốc, dùng khi tải ảnh từ kho ảnh để không lẫn vào số lượt gọi API."""
    def __init__(self, he, tho):
        self.he, self.tho = he, tho

    def open(self, yc, *a, **k):
        t = time.monotonic()
        try:
            r = self.tho.open(yc, *a, **k)
        except urllib.error.HTTPError as e:
            ghi(self.he, (time.monotonic() - t) * 1000, e.code)
            raise
        except Exception:
            ghi(self.he, (time.monotonic() - t) * 1000, 0)
            raise
        ghi(self.he, (time.monotonic() - t) * 1000)
        return r
