"""Cơ sở dữ liệu nhìn cùng mã nguồn: bảng nào chính, bảng nào nhớ đệm, bảng nào chưa thấy nơi đọc, nặng bao nhiêu ở từng dự án (Cấu trúc mã, thẻ Phòng phát triển hệ thống).

Đo kích thước phải đọc hết tệp dữ liệu nên chạy nền, mỗi ngày một lần cùng lượt kiểm dữ liệu, hoặc khi bấm Đo lại. Chỉ đếm dòng và cộng dung lượng, không đọc nội dung dòng nào."""
import collections
import contextlib
import glob
import json
import logging
import os
import sqlite3
import threading
import time

from . import cau_truc_da, nen
from .cau_truc import _co, noi_bo
from .ct_db_loai import VAI, vai
from .ghi_dia import _ghi_tep
from .nen import Loi, bay_gio, hom_nay, route

TEP = os.path.join(os.path.dirname(nen.DB_PATH), 'do-du-lieu.json')
CHO_TEP, CHO_DEM, GIU = 60, 3, 90  # giây tối đa cho một tệp, cho đếm dòng một bảng; số ngày giữ dung lượng
_dang = threading.Lock()


def _tung_bang(c):
    """[(bảng, loại, byte)]. Bản sqlite không kèm dbstat (Python trên Windows) thì trả rỗng: thiếu dung lượng từng bảng, không phải tệp hỏng."""
    try:
        return c.execute("SELECT COALESCE(m.tbl_name,s.name),COALESCE(m.type,'table'),SUM(s.pgsize) FROM dbstat s LEFT JOIN sqlite_schema m ON m.name=s.name WHERE s.aggregate=1 GROUP BY 1,2").fetchall()
    except sqlite3.OperationalError as e:
        if 'no such table: dbstat' not in str(e):
            raise
        return []


def do_tep(tep):
    """Một tệp: {ten, byte, trong, wal, loi, bang: {tên: [số dòng hoặc None, byte cả chỉ mục, byte chỉ mục]}}. Mở chỉ đọc, quá giờ thì dừng."""
    nang = lambda t: os.path.getsize(t) if os.path.exists(t) else 0  # noqa: E731
    o = dict(ten=os.path.basename(tep), byte=nang(tep), trong=0, wal=nang(tep + '-wal'), loi='', bang={})
    het = [time.monotonic() + CHO_TEP]
    try:
        with contextlib.closing(sqlite3.connect('file:' + tep.replace('\\', '/').replace('%', '%25').replace('?', '%3f').replace('#', '%23') + '?mode=ro', uri=True, timeout=5)) as c:
            c.set_progress_handler(lambda: time.monotonic() > het[0], 20000)
            o['trong'] = c.execute('PRAGMA freelist_count').fetchone()[0] * c.execute('PRAGMA page_size').fetchone()[0]
            bang = {b for b, in c.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite!_%' ESCAPE '!'")}
            for b, loai, n in _tung_bang(c):
                if b in bang:
                    r = o['bang'].setdefault(b, [None, 0, 0])
                    r[1] += n
                    r[2] += n if loai == 'index' else 0
            for b in bang:  # bản sqlite không kèm dbstat, hoặc bảng ảo: vẫn đếm dòng, dung lượng để 0
                o['bang'].setdefault(b, [None, 0, 0])
            for b, r in o['bang'].items():
                het[0] = time.monotonic() + CHO_DEM
                try:
                    r[0] = c.execute('SELECT COUNT(*) FROM "' + b.replace('"', '""') + '"').fetchone()[0]
                except sqlite3.Error:  # bảng quá lớn hoặc bảng ảo thiếu phần mở rộng: chỉ thiếu số dòng
                    pass
    except (OSError, sqlite3.Error) as e:
        o['loi'] = 'Đo quá lâu nên dừng' if 'interrupt' in str(e) else 'Chưa đọc được tệp này'
        logging.warning('Chưa đo được %s', o['ten'], exc_info=True)
    return o


def da_do():
    try:
        with open(TEP, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {'luc': '', 'noi': {}, 'lich': {}}


def do_het():
    """Đo mọi tệp .db của Trung tâm và từng dự án, giữ thêm một dòng dung lượng cho hôm nay. Trả False khi đang có lượt khác."""
    if not _dang.acquire(blocking=False):
        return False
    try:
        noi = {}
        for e in sorted(os.scandir(nen.DU_LIEU), key=lambda e: e.name):
            if e.is_dir() and (ds := sorted(glob.glob(os.path.join(glob.escape(e.path), '*.db')))):
                noi[e.name] = [do_tep(t) for t in ds]
        lich = da_do().get('lich') or {}
        lich[hom_nay()] = {ma: sum(t['byte'] for t in ds) for ma, ds in noi.items()}
        _ghi_tep(TEP, json.dumps(dict(luc=bay_gio(), noi=noi, lich=dict(sorted(lich.items())[-GIU:])), ensure_ascii=False, separators=(',', ':')).encode())
        return True
    finally:
        _dang.release()


def _ma(d, tep_nang):
    """Mã nguồn gộp theo vùng, mảng việc, lớp."""
    o = collections.defaultdict(lambda: [0, 0, 0])
    for t, x in d['tep'].items():
        r = o[x['vung'], d['mang']['cua'].get(t), x['lop']]
        r[0] += 1
        r[1] += x['dong']
        r[2] += tep_nang(t)
    return [dict(vung=v, mang=m, lop=lop, tep=r[0], dong=r[1], byte=r[2]) for (v, m, lop), r in o.items()]


def _thua(d):
    """Phần nghi thừa của từng vùng, lấy từ các phép soi đã có ở Nên tối ưu."""
    o = {}
    for p in d['phep']:
        k = {'ham_thua': 'ham', 'css_thua': 'css', 'api_thua': 'api', 'mo_coi': 'tep'}.get(p['k'])
        for r in p['ds'] if k else ():
            v = o.setdefault(r['tep'].split('/')[1] if r['tep'].startswith('du_an/') else 'tt' if r['tep'].startswith('trung_tam/') else 'loi', dict(ham=0, css=0, api=0, tep=0, dong=0))
            v[k] += r['so'] if k == 'css' else 1
            v['dong'] += r['so'] if k in ('ham', 'tep') else 0
    return o


def _api(d, goi):
    """{vùng: [số đường API, số đường 7 ngày qua có người gọi]}. goi: {(mã dự án, 'GET /api/x'): số đo}"""
    o, co = collections.defaultdict(lambda: [0, 0]), {(ma == 'trung-tam', duong) for ma, duong in goi}
    for k in d['chay']:
        v = k.split(' ', 1)[0]
        o[v][0] += 1
        o[v][1] += (v == 'tt', cau_truc_da._ten_do(k)) in co
    return o


def dung(d, do, ds_da, goi, tep_nang, dang=False):
    """Ghép bản đọc mã với bản đo dữ liệu. ds_da: [[mã, tên, khai]] như cac_du_an()."""
    doc, ghi = collections.Counter(), collections.Counter()
    for a, b, loai, _ in d['day']:
        if loai in ('doc', 'ghi'):
            (doc if loai == 'doc' else ghi)[b] += 1
    ten, chu, bang = {'trung-tam': 'Trung tâm'} | {m: t for m, t, _ in ds_da if m != 'tt'}, set(d.get('chu') or ()), {}
    for khoa, tep in d['bang'].items():
        kho, b = ('tt', khoa[3:]) if khoa.startswith('tt:') else ('da', khoa)
        x = d['tep'].get(tep) or {}
        bang[kho, b] = dict(b=b, kho=kho, tep=tep, vung=x.get('vung') or 'loi', mang=d['mang']['cua'].get(khoa), vai=vai(kho, b), doc=doc[khoa], ghi=ghi[khoa], nhac=b in chu, tinh='dung' if doc[khoa] else 'im', o={})
    noi = []
    for ma, cac in do['noi'].items():
        if ma not in ten:
            continue  # thư mục của dự án đã gỡ hoặc nơi thử
        kho = 'tt' if ma == 'trung-tam' else 'da'
        noi.append(dict(ma=ma, ten=ten[ma], tep=[{k: v for k, v in t.items() if k != 'bang'} for t in cac], byte=sum(t['byte'] for t in cac), trong=sum(t['trong'] for t in cac)))
        for t in cac:
            for b, (dong, byte, muc) in t['bang'].items():
                r = bang.setdefault((kho, b), dict(b=b, kho=kho, tep='', vung='tt' if kho == 'tt' else 'loi', mang=None, vai=vai(kho, b), doc=0, ghi=0, nhac=False, tinh='la', o={}))
                cu = r['o'].get(ma)
                r['o'][ma] = [dong, byte, muc] if not cu else [None if dong is None or cu[0] is None else cu[0] + dong, cu[1] + byte, cu[2] + muc]
    return dict(do=dict(luc=do['luc'], dang=dang), noi=noi, vai=VAI, mang=d['mang']['ten'], vung=[['loi', 'Lõi HPG'], ['tt', 'Trung tâm'], *([m, t] for m, t, _ in ds_da if m != 'tt')],
                bang=sorted(bang.values(), key=lambda r: (-sum(v[1] for v in r['o'].values()), r['b'])), ma=_ma(d, tep_nang), thua=_thua(d), api=_api(d, goi), lich=[[n, v] for n, v in sorted((do.get('lich') or {}).items())])


def _nang(t):
    try:
        return os.path.getsize(os.path.join(os.path.dirname(nen.LOI), t))
    except OSError:
        return 0


@route('GET', '/tt/api/cau-truc/db', vai=('chu',))
def xem(x):
    """-> {do: {luc, dang}, noi, vai, mang, vung, bang: [{b, kho, tep, vung, mang, vai, doc, ghi, nhac, tinh: dung|im|la, o: {mã: [dòng, byte, byte chỉ mục]}}], ma, thua, api, lich}"""
    return dung(_co()[0], da_do(), cau_truc_da.cac_du_an(), cau_truc_da.do()['duong'], _nang, _dang.locked())


@route('GET', '/tt/api/cau-truc/db/ram', vai=('chu',))
def ram(x):
    """-> {ds: [{ma, ten, byte, muc, trung, tinh}]}: nhớ đệm trong RAM của Trung tâm và các dự án đang chạy, tính từ lúc mở máy."""
    noi_bo()
    from . import suc_khoe
    return {'ds': [dict(ma=r['ma'], ten=r['ten'], byte=round(r['nho_mb'] * 2**20) if 'nho_mb' in r else None, muc=r['muc'] + r['ham_muc'], trung=r['trung'] + r['ham_trung'], tinh=r['tinh'] + r['ham_tinh'])
                   for r in suc_khoe.bo_nho({'trung-tam': 'Trung tâm'})]}


@route('POST', '/tt/api/cau-truc/db/do', vai=('chu',))
def do_lai(x):
    """Đo lại ngay, chạy nền. Mỗi phút tối đa một lượt."""
    noi_bo()
    luc = da_do()['luc']
    if _dang.locked():
        return {'dang': True}
    if luc and luc > nen.lui_ngay(1 / 1440):
        raise Loi('Vừa đo xong chưa đầy một phút')
    threading.Thread(target=_im, daemon=True, name='do-du-lieu').start()
    return {'dang': True}


def _im():
    try:
        do_het()
    except Exception:  # noqa: BLE001 - đo hỏng thì giữ số lần trước
        logging.warning('Chưa đo được dữ liệu', exc_info=True)
