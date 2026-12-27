"""Đếm mọi lượt CRM gọi sang hệ thống khác (POS Cake, Facebook, Pancake, Claude, Google) cho màn Sức khỏe hệ thống.

Bọc quanh opener của từng nguồn: _mo = nhip_api.Cua('facebook', build_opener(...)). Chỉ ghi số lượt, thời gian chờ, mã lỗi;
không bao giờ ghi đường dẫn hay nội dung vì trong đó có khóa và dữ liệu khách. Giữ 24 giờ, chép ra nhip-api.json mỗi phút để mở lại máy không mất."""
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
    return 'Không kết nối được' if not ma else 'Không nhận khóa, hoặc khóa thiếu quyền' if ma in (401, 403) else 'Đang giới hạn số lần gọi' if ma == 429 else f'Máy chủ bên kia gặp sự cố (mã {ma})' if ma >= 500 else f'Từ chối yêu cầu (mã {ma})'


def ghi(he, ms, loi=None):
    """loi: None là trả lời được, 0 là không nối được, còn lại là mã HTTP."""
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
