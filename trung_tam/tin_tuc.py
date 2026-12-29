"""Tin tức ngoài giờ ở Trang của tôi: tiêu đề, tóm tắt, ảnh từ RSS của các báo có sẵn (tin_nguon.py) và báo Chủ hệ thống thêm (tin_bao.py), đã bỏ tin có từ tiêu cực (tin_doc.py).
Mặc định tắt vì là đường ra ngoài mới, Chủ hệ thống bật ở Cài đặt hệ thống, mục Trang của tôi. Việc tải chạy nền; mở trang chỉ đọc dữ liệu đã có sẵn. Không bao giờ trả đường dẫn bài báo ra màn."""
import json
import logging
import os
import threading
import time

from . import cai_dat_ht, chan_don, nen, tin_bao, tin_doc, tin_nguon, tin_thich, trao_doi_anh
from . import anh as kho
from . import ns_nen as N
from .nen import Loi, Tep, bay_gio, chuoi, ghi, lui_ngay, nhat_ky, route, rows

NHIP, HIEN, GIU = 1800, 2, 3          # giây giữa hai lượt lấy tin; tin hiện trong bấy nhiêu ngày; quá bấy nhiêu ngày thì xóa
ANH_LUOT, HAN_LUOT, MOI = 60, 300, 7  # ảnh tải mỗi lượt; giây tối đa mỗi lượt; tin mỗi trang
THU_MUC = os.path.join(os.path.dirname(nen.DB_PATH), 'tin-anh')  # ngoài kho ảnh chính nên không vào bản sao lưu
KHOA_TU, TU_TOI_DA = 'tin_tuc_tu', 300
SCHEMA = """
CREATE TABLE IF NOT EXISTS tin_tuc(
  ma TEXT PRIMARY KEY, bao TEXT NOT NULL, chu_de TEXT NOT NULL, tieu TEXT NOT NULL, tom TEXT NOT NULL, anh TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL, bo TEXT NOT NULL DEFAULT '') WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tin_luc ON tin_tuc(luc);
CREATE TABLE IF NOT EXISTS tin_chon(tai_khoan_id INTEGER PRIMARY KEY REFERENCES tai_khoan(id), chu_de TEXT NOT NULL, bao TEXT NOT NULL, luc TEXT NOT NULL);
"""  # bo: từ tiêu cực làm tin bị lọc, trống là được hiện
_kho = kho._m.Kho(Loi)
_khoa, _tt = threading.Lock(), {'luc': '', 'bao': {}}  # một lượt lấy tin tại một lúc; kết quả lượt gần nhất theo báo


def bat():
    return bool(cai_dat_ht.lay()['tin_tuc'])


def tu_loc():
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA_TU,)).fetchone()
    return json.loads(r[0]) if r else list(tin_doc.TU_SAN)


# ---------- Lấy tin, chạy nền ----------
def lay_tin(chi=''):
    """Một lượt qua mọi báo đang bật. Báo nào hỏng thì bỏ qua, tin cũ còn hạn vẫn giữ. Trả False nếu đang có lượt khác chạy. chi: chỉ lấy một báo vừa thêm, đang có lượt khác thì chờ."""
    if not _khoa.acquire(blocking=bool(chi)):
        return False
    try:
        het, bao = time.monotonic() + HAN_LUOT, {}
        for b, n in tin_bao.dung().items():
            if chi in ('', b):
                bao[b] = _mot_bao(b, n, het)
        _tt.update({'bao': _tt['bao'] | bao} if chi else {'luc': bay_gio(), 'bao': bao})
        _lay_anh(het)
        return True
    finally:
        _khoa.release()


def _mot_bao(b, n, het):
    so, loi, hong, mat = 0, '', 0, 0
    for cd, kenh in n['kenh'].items():
        for duong in kenh:
            if mat >= 2 or time.monotonic() > het or not bat():  # báo không trả lời thì thôi, không chờ từng kênh
                break
            try:
                ds = tin_doc.doc_rss(tin_nguon.tai(duong if n['them'] else f"https://{n['may']}{duong}", (n['may'],), tin_nguon.RSS_NANG))
                _luu(b, cd, ds, n['anh'])
                so += len(ds)
            except (tin_nguon.Hong, tin_doc.XmlLa) as e:
                hong, mat, loi = hong + 1, mat + isinstance(e, tin_nguon.MatNoi), str(e) if isinstance(e, tin_nguon.Hong) else 'Tin của báo không đọc được'
    return {'so': so, 'hong': hong, 'loi': loi}


def _luu(b, cd, ds, may):
    """Ảnh mới chỉ ghi địa chỉ (bắt đầu bằng https), tải sau. Tin đã có thì giữ chủ đề và ảnh cũ. Hai báo khai trùng mã tin thì tin là của báo có trước. may: các máy được lấy ảnh."""
    loc, tu, den = tin_doc.may_loc(tu_loc()), lui_ngay(HIEN), lui_ngay(-1 / 24)
    with ghi() as d:
        d.executemany('INSERT INTO tin_tuc(ma,bao,chu_de,tieu,tom,anh,luc,bo) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(ma) DO UPDATE SET tieu=excluded.tieu,tom=excluded.tom,bo=excluded.bo WHERE bao=excluded.bao',
                      [(t['ma'], b, cd, t['tieu'], t['tom'], t['anh'] if tin_nguon.hop_le(t['anh'], may) else '', t['luc'], loc(f"{t['tieu']} . {t['tom']}")) for t in ds if tu <= t['luc'] <= den])


def _lay_anh(het):
    ds = rows(nen.db().execute("SELECT ma,bao,anh FROM tin_tuc WHERE bo='' AND anh LIKE 'https:%' ORDER BY luc DESC LIMIT ?", (ANH_LUOT,)))
    co = tin_bao.dung()
    for t in ds:
        if time.monotonic() > het or not bat():
            return
        ma = ''
        try:
            d = tin_nguon.tai(t['anh'], co[t['bao']]['anh'], tin_nguon.ANH_NANG) if t['bao'] in co else b''
            if kho._m.loai(d) and chan_don.anh_an_toan(d):
                ma = _kho.ghi_anh(THU_MUC, d, '', 'tin', 5000)
                os.utime(os.path.join(THU_MUC, ma))
        except tin_nguon.MatNoi:  # đang mất mạng: giữ địa chỉ, lượt sau tải lại
            continue
        except (tin_nguon.Hong, Loi, OSError):  # không có ảnh thì tin vẫn hiện, chỉ là không hình
            pass
        nen.db().execute('UPDATE tin_tuc SET anh=? WHERE ma=?', (ma, t['ma']))


def don():
    """Xóa tin quá hạn và ảnh không còn tin nào dùng."""
    nen.db().execute('DELETE FROM tin_tuc WHERE luc<?', (lui_ngay(GIU),))
    return trao_doi_anh.don(THU_MUC, lambda: {r[0] for r in nen.db().execute("SELECT DISTINCT anh FROM tin_tuc WHERE anh<>''")})


def _vong():
    lan = 0.0
    while True:
        nen.nghi(60)
        try:
            if time.monotonic() - lan >= NHIP or not lan:
                lan = time.monotonic()
                don()
                if bat():
                    lay_tin()
        except Exception:
            logging.exception('Lấy tin tức bị lỗi')


def lay_ngay(chi=''):
    def lam():
        try:
            lay_tin(chi)
        except Exception:
            logging.exception('Lấy tin tức bị lỗi')
        finally:
            nen.nha()
    threading.Thread(target=lam, daemon=True, name='tin-tuc-ngay').start()


def khoi_tao():
    nen.db().executescript(SCHEMA + tin_bao.SCHEMA + tin_thich.SCHEMA)
    threading.Thread(target=_vong, daemon=True, name='tin-tuc').start()


# ---------- Giờ làm ----------
def gio_lam(u, luc):
    """(đang trong giờ làm, số phút tới lúc đổi). Theo ca của người đó; chưa có hồ sơ hay chưa gán ca thì theo ca đầu tiên. Nghỉ trưa, ngày nghỉ, ngày lễ, buổi nghỉ có đơn đã duyệt là ngoài giờ."""
    n, d, p = N.cua(u), luc.date().isoformat(), luc.hour * 60 + luc.minute
    lich = N.lich_ngay(N.ca_cua(n or {'ca_id': None}), d)
    if not lich or N.db().execute('SELECT 1 FROM ngay_le WHERE ngay=?', (d,)).fetchone():
        return False, 1440 - p
    nghi = [i for i in rows(N.db().execute("SELECT loai,buoi FROM don WHERE nv_id=? AND trang_thai='duyet' AND tu<=? AND den>=?", (n['id'], d, d))) if N.LOAI_DON[i['loai']].get('nghi')] if n else []
    buoi = [(a, b) for ten, a, b, _ in N.buoi_cua(lich) if not any(i['buoi'] in ('', ten) for i in nghi)]
    if trong := next((b for a, b in buoi if a <= p < b), 0):
        return True, trong - p
    return False, min((a for a, _ in buoi if a > p), default=1440) - p


# ---------- Xem và chọn ----------
def chon_cua(uid):
    r = nen.db().execute('SELECT chu_de,bao FROM tin_chon WHERE tai_khoan_id=?', (uid,)).fetchone()
    return {'chu_de': [c for c in json.loads(r['chu_de']) if c in tin_nguon.CHU_DE], 'bao': [b for b in json.loads(r['bao']) if b in tin_bao.dung()]} if r else None


def cho(uid):
    """Tin hợp với lựa chọn của người này, đã xếp. Báo đã tắt, đã bỏ thì tin cũ của báo đó cũng thôi hiện."""
    c = chon_cua(uid) or {}
    cd, bao = c.get('chu_de') or list(tin_nguon.GOI_Y), c.get('bao') or list(tin_bao.dung())
    o = lambda ds: ','.join('?' * len(ds))  # noqa: E731
    return tin_doc.xep(rows(nen.db().execute(f"SELECT ma,bao,chu_de,tieu,tom,anh,luc FROM tin_tuc WHERE bo='' AND luc>=? AND chu_de IN({o(cd)}) AND bao IN({o(bao)}) ORDER BY luc DESC LIMIT 300", (lui_ngay(HIEN), *cd, *bao))), tin_thich.cua(uid))


@route('GET', '/tt/api/tin-tuc')
def xem(x):
    """?trang= . Trong giờ làm, đang tắt hoặc chưa có tin: {hien: false}. doi: số phút tới lúc phải hỏi lại vì vào ca, tan ca."""
    trang = int(t) if (t := x.q.get('trang') or '1').isdecimal() and len(t) < 4 else 1
    if not bat():
        return {'hien': False}
    trong, doi = gio_lam(x.user, N.gio())
    ds = [] if trong else cho(x.user['id'])
    kq = {'hien': bool(ds), 'doi': doi}
    if trong or not ds and not chon_cua(x.user['id']):
        return kq
    dau, bao = max(trang - 1, 0) * MOI, tin_bao.dung()
    return kq | {'hien': True, 'ds': [t | {'anh': t['anh'] if not t['anh'].startswith('https') else '', 'bao': bao[t['bao']]['ten'], 'chu_de': tin_nguon.CHU_DE[t['chu_de']]} for t in ds[dau:dau + MOI]],
                 'tong': len(ds), 'trang': trang, 'moi': MOI, 'chon': chon_cua(x.user['id']), 'thich': tin_thich.cua(x.user['id']), 'goi_y': tin_nguon.GOI_Y, 'chu_de': list(tin_nguon.CHU_DE.items()), 'bao': [(k, b['ten']) for k, b in bao.items()]}


@route('POST', '/tt/api/tin-tuc/chon')
def chon(x):
    """{chu_de: [mã], bao: [mã]}, mỗi bên ít nhất một."""
    v = []
    for k, co, ten in (('chu_de', tin_nguon.CHU_DE, 'chủ đề'), ('bao', tin_bao.dung(), 'báo')):
        ds = x.body.get(k)
        if not isinstance(ds, list) or not ds or len(ds) > len(co) or not all(isinstance(i, str) and i in co for i in ds):
            raise Loi(f'Chọn ít nhất một {ten}')
        v.append(json.dumps(sorted(set(ds), key=list(co).index)))
    luu_chon(x.user['id'], *v)
    tin_thich.giu(x.user['id'], x.body['chu_de'])


def luu_chon(uid, chu_de, bao):
    nen.db().execute('INSERT OR REPLACE INTO tin_chon VALUES(?,?,?,?)', (uid, chu_de, bao, bay_gio()))


def co_anh(ma):
    return bool(nen.db().execute("SELECT 1 FROM tin_tuc WHERE anh=? AND bo='' LIMIT 1", (ma,)).fetchone()) if bat() and ma else False


@route('GET', '/tt/api/tin-tuc/anh')
def anh(x):
    ma = x.q.get('ma') or ''
    if not co_anh(ma):
        raise Loi('Không có ảnh', 404)
    d = _kho.doc_anh(THU_MUC, ma, True)
    f = Tep(f'tin-{ma[:8]}', kho._m.loai(d), d, xem=True)
    f.giu = 'private, max-age=86400'
    return f


@route('POST', '/tt/api/tin-tuc/anh', vai=('chu',), raw=400_000)
def anh_nho(x):
    """?ma= : bản thu nhỏ do trình duyệt của Chủ hệ thống nén (máy chủ không có bộ nén ảnh). Phải đúng tỷ lệ và nhẹ hơn bản gốc."""
    ma = x.q.get('ma') or ''
    if not co_anh(ma):
        raise Loi('Không có ảnh', 404)
    cu = _kho.doc_anh(THU_MUC, ma)
    a, b = chan_don.kich_thuoc(cu), chan_don.kich_thuoc(x.raw) if kho._m.loai(x.raw) and chan_don.anh_an_toan(x.raw) else None
    if not a or not b or len(x.raw) >= len(cu) or abs(a[0] * b[1] - a[1] * b[0]) > max(a) * 2:
        raise Loi('Bản thu nhỏ chưa đúng, giữ ảnh cũ')
    _kho.ghi_anh(THU_MUC, x.raw, ma, 'tin', 5000)


# ---------- Cài đặt của Chủ hệ thống ----------
@route('GET', '/tt/api/tin-tuc/cai-dat', vai=('chu',))
def cai_dat(x):
    return tinh_trang()


def tinh_trang():
    dem = {r['bao']: r for r in nen.db().execute("SELECT bao,COUNT(*) so,SUM(bo<>'') bo FROM tin_tuc GROUP BY bao")}
    het = tin_bao.tat_ca()
    return {'bat': bat(), 'tu': tu_loc(), 'san': tu_loc() == tin_doc.TU_SAN, 'toi_da': TU_TOI_DA, 'dang': _khoa.locked(), 'luc': _tt['luc'],
            'chu_de': list(tin_nguon.CHU_DE.items()), 'kenh_toi_da': tin_bao.KENH, 'bao_toi_da': tin_bao.TOI_DA,
            'bao': [{'ma': k, 'ten': b['ten'], 'may': b['may'], 'bat': b['bat'], 'them': b['them'], 'kenh': [[c, l] for c, ds in b['kenh'].items() for l in ds] if b['them'] else [], 'so': dem[k]['so'] if k in dem else 0, 'bo': dem[k]['bo'] if k in dem else 0, **{i: _tt['bao'].get(k, {}).get(i, v) for i, v in (('hong', 0), ('loi', ''))}} for k, b in het.items()],
            'da_bo': [r | {'bao': het.get(r['bao'], {}).get('ten', '')} for r in rows(nen.db().execute("SELECT tieu,bao,bo,luc FROM tin_tuc WHERE bo<>'' ORDER BY luc DESC LIMIT 20"))]}


def _doc_tu(v):
    if not isinstance(v, list) or len(v) > TU_TOI_DA:
        raise Loi(f'Tối đa {TU_TOI_DA} từ')
    kq = []
    for t in v:
        t = ' '.join(chuoi(t, 41).lower().split()) if isinstance(t, str) else ''
        if not 2 <= len(t) <= 40:
            raise Loi('Mỗi từ dài từ 2 đến 40 ký tự')
        if t not in kq:
            kq.append(t)
    return kq


def dat_tu(tu):
    """Đổi danh sách từ và lọc lại ngay các tin đang giữ. None: về danh sách có sẵn."""
    with ghi() as d:
        if tu is None:
            d.execute('DELETE FROM rieng WHERE khoa=?', (KHOA_TU,))
        else:
            d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA_TU, json.dumps(tu, ensure_ascii=False)))
        loc = tin_doc.may_loc(tu_loc())
        d.executemany('UPDATE tin_tuc SET bo=? WHERE ma=?', [(loc(f"{r['tieu']} . {r['tom']}"), r['ma']) for r in d.execute('SELECT ma,tieu,tom FROM tin_tuc').fetchall()])


@route('POST', '/tt/api/tin-tuc/cai-dat', vai=('chu',))
def luu_cai_dat(x):
    """Mỗi lần một việc: {bat: true|false} | {tu: [từ]} | {san: true} | {lay: true}. Trả tình trạng mới."""
    b = x.body
    if isinstance(b.get('bat'), bool):
        if b['bat'] != bat():
            cai_dat_ht.dat('tin_tuc', int(b['bat']))
            nhat_ky(x.user['id'], cai_dat_ht.VIEC, f"Tin tức ngoài giờ: {'bật' if b['bat'] else 'tắt'}")
    elif 'tu' in b or b.get('san') is True:
        tu = _doc_tu(b['tu']) if 'tu' in b else None
        dat_tu(tu)
        nhat_ky(x.user['id'], cai_dat_ht.VIEC, f'Từ lọc tin tức: {len(tu)} từ' if tu is not None else 'Từ lọc tin tức: dùng lại danh sách có sẵn')
    elif b.get('lay') is not True:
        raise Loi('Việc cần làm chưa đúng')
    if bat() and (b.get('bat') or b.get('lay')):
        if b.get('lay') and _tt['luc'] > lui_ngay(1 / 1440):
            raise Loi('Vừa lấy tin xong. Chờ một phút rồi bấm lại', 429)
        lay_ngay()
    return tinh_trang()
