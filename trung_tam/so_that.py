"""Số thật mỗi ngày để biết máy chủ còn cách ngưỡng bao xa: đơn nhiều nhất trong giờ, trong phút, lượt ghi, RAM, cỡ dữ liệu từng dự án.

Thay cho phần giả định ở mục 4 của MO-RONG.md. Chỉ đếm, không đọc tên, số điện thoại, tiền. Chạy mỗi đêm một lần cùng lượt kiểm dữ liệu, mở màn mà thiếu thì đo bù.
Ô để trống (None) là chưa đo được, khác với 0. Lượt ghi theo giờ chỉ còn trong chín ngày gần nhất (suc_khoe.gop_ngay), cỡ dữ liệu chỉ biết từ ngày bắt đầu đo."""
import datetime as dt
import json
import logging
import os
import sqlite3
import threading

from . import nen, noi
from .nen import lui_ngay, route

NGAY, LAI = 14, 3
CHIU = 400_000  # đơn một ngày mà một dự án chịu được, theo lần đo thử ở MO-RONG.md mục 4
SCHEMA = """
CREATE TABLE IF NOT EXISTS so_that(ngay TEXT NOT NULL, ma TEXT NOT NULL, don INTEGER, don_gio INTEGER, don_phut INTEGER, ghi_gio INTEGER, ram INTEGER, mb REAL, PRIMARY KEY(ngay, ma)) WITHOUT ROWID;
"""
_khoa = threading.Lock()


def _don(tep, tu, den):
    """{ngày: [đơn, giờ nhiều nhất, phút nhiều nhất]}. Bỏ đơn cũ nhập một lần. None: dữ liệu không đọc được hoặc dự án không có bảng đơn."""
    from .suc_khoe import _mo_doc
    kq = {}
    try:
        with noi.nen_tep.mo(tep, os.path.dirname(tep)) as goc:
            c = _mo_doc(goc)
            try:
                for dai, o in ((10, 0), (13, 1), (16, 2)):
                    for n, so in c.execute(f'SELECT substr(k,1,10),MAX(n) FROM (SELECT substr(created,1,{dai}) k,COUNT(*) n FROM orders WHERE created>=? AND created<? AND cu=0 AND length(created)>={dai} GROUP BY 1) GROUP BY 1', (tu, den)):
                        kq.setdefault(n, [0, None, None])[o] = so
            finally:
                c.close()
    except (sqlite3.Error, *noi.nen_tep.HONG):
        return None
    return kq


def _ram(c, tu, den):
    """{(ngày, mã): MB cao nhất trong ngày}."""
    kq = {}
    for luc, them in c.execute('SELECT luc,them FROM may WHERE luc>=? AND luc<?', (tu, den)):
        for ma, mb in (json.loads(them).get('rieng') or {}).items():
            if mb:
                kq[luc[:10], ma] = max(mb, kq.get((luc[:10], ma), 0))
    return kq


def _ghi_gio(c, tu, den):
    """{(ngày, mã): số lượt gửi dữ liệu vào ở giờ nhiều nhất}. Ngày đã gộp thành một dòng thì không còn biết theo giờ."""
    tu = max(tu, lui_ngay(8)[:10])
    return {(r[0], r[1]): r[2] for r in c.execute("SELECT substr(gio,1,10),ma,MAX(n) FROM (SELECT gio,ma,SUM(CASE WHEN duong LIKE 'GET %' THEN 0 ELSE lan END) n FROM duong WHERE gio>=? AND gio<? GROUP BY gio,ma) GROUP BY 1,2", (tu, den))}


def do(c):
    """Đo bù mọi ngày đã qua còn thiếu, tối đa NGAY ngày. Ngày đo rồi thì giữ nguyên, riêng số đơn của LAI ngày gần nhất đếm lại vì đơn từ sàn có thể về trễ."""
    from .suc_khoe import luu_kiem
    nay, dau = nen.hom_nay(), lui_ngay(NGAY)[:10]
    cac_ngay, qua = [lui_ngay(i)[:10] for i in range(NGAY, 0, -1)], lui_ngay(1)[:10]
    moi = cac_ngay[-LAI:]
    co = {(r[0], r[1]) for r in c.execute('SELECT ngay,ma FROM so_that WHERE ngay>=?', (dau,))}
    ram, ghi_, dong = _ram(c, dau, nay), _ghi_gio(c, dau, nay), []
    for e in sorted(os.scandir(nen.DU_LIEU), key=lambda e: e.name):
        tep = os.path.join(e.path, 'crm.db')
        if not e.is_dir() or not os.path.isfile(tep) or not (thieu := [n for n in cac_ngay if (n, e.name) not in co or n in moi]):
            continue
        don, mb = _don(tep, thieu[0], nay), round(os.path.getsize(tep) / 2**20, 1)  # không cộng tệp ghi tạm -wal: nó phình rồi co
        if don is None and e.name != 'trung-tam':
            continue  # mai đo lại, không ghi ô trống thành số
        for n in thieu:
            v = (don or {}).get(n, [0, 0, 0] if don is not None else [None] * 3)
            dong.append((n, e.name, *v, ghi_.get((n, e.name)), ram.get((n, e.name)), mb if n == qua else None))
    c.executemany('INSERT INTO so_that VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(ngay,ma) DO UPDATE SET don=COALESCE(excluded.don,don),don_gio=COALESCE(excluded.don_gio,don_gio),don_phut=COALESCE(excluded.don_phut,don_phut),mb=COALESCE(mb,excluded.mb)', dong)
    c.execute('DELETE FROM so_that WHERE ngay<?', (lui_ngay(400)[:10],))
    luu_kiem(c, 'so_that', {'ngay': nay})
    return len(dong)


def _nhat(ds, k):
    return max((r[k] for r in ds if r[k] is not None), default=None)


def tong(c, ten):
    """Mỗi dự án một dòng: số cao nhất trong NGAY ngày, kèm đơn từng ngày để vẽ hình."""
    ngay, ds = [lui_ngay(i)[:10] for i in range(NGAY, 0, -1)], {}
    for r in c.execute('SELECT * FROM so_that WHERE ngay>=? ORDER BY ngay', (ngay[0],)):
        ds.setdefault(r['ma'], []).append(dict(r))
    ra = []
    for ma, v in ds.items():
        mb, theo = [(r['ngay'], r['mb']) for r in v if r['mb'] is not None], {r['ngay']: r['don'] for r in v}
        cao = max((r for r in v if r['don']), key=lambda r: r['don'], default=None)
        ra.append({'ma': ma, 'ten': ten.get(ma, ma), **{k: _nhat(v, k) for k in ('don', 'don_gio', 'don_phut', 'ghi_gio', 'ram')}, 'mb': mb[-1][1] if mb else None,
                   'tang': round((mb[-1][1] - mb[0][1]) / (dt.date.fromisoformat(mb[-1][0]) - dt.date.fromisoformat(mb[0][0])).days, 1) if len(mb) > 1 else None, 'gap': round(cao['don_gio'] * 24 / cao['don'], 1) if cao and cao['don_gio'] else None, 'theo': [theo.get(n) for n in ngay]})
    return {'ngay': ngay, 'ds': sorted(ra, key=lambda r: (-(r['don'] or 0), r['ten'])), 'chiu': CHIU}


def _ten(d):
    return {'trung-tam': 'Trung tâm', **dict(d.execute('SELECT ma,ten FROM du_an').fetchall())}


def _do_nen():
    """Lần đầu có thể mất vài giây vì đếm 14 ngày của mọi dự án, nên không bắt người mở màn chờ."""
    from . import suc_khoe
    c = None
    try:
        c = suc_khoe.mo()
        suc_khoe.ghi(c)
        do(c)
    except (OSError, sqlite3.Error):
        logging.warning('Chưa đo được số thật của ngày', exc_info=True)
    finally:
        c and c.close()
        _khoa.release()


@route('GET', '/tt/api/suc-khoe/so-that', vai=('chu',))
def xem(x):
    from . import suc_khoe
    c = suc_khoe.mo()
    try:
        if suc_khoe.doc_kiem(c, 'so_that')[1].get('ngay') != nen.hom_nay() and _khoa.acquire(blocking=False):
            threading.Thread(target=_do_nen, daemon=True, name='so-that').start()
        return tong(c, _ten(x.db)) | {'dang': _khoa.locked()}
    finally:
        c.close()
