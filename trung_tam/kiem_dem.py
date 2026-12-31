"""Kiểm soát lỗi ban đêm (màn #phong-lap-trinh?the=kiem-dem): từng dự án được soi hai lượt trong khung 0h tới 5h, vấn đề đã soát kỹ thì CRM tự giao cho đội hoặc nằm chờ chủ dự án duyệt. Chủ dự án yêu cầu 30/12/2026.

Bốn chặng, không nhảy bước: agent kiểm soát thu thập (lượt 1), Trưởng dự án soát lại năm điều ở lượt 2 cách ít nhất CACH phút, rồi mới thành việc ở Duyệt việc: lỗi ở đường khai sẵn trong kd_soan.TRANG thì kd_tu_giao.py tự giao (31/12/2026, tắt được), còn lại chờ chủ dự án duyệt trên màn.
Chỉ đọc số đo. Không sửa mã, không bấm Tự sửa ở Sổ lỗi, không mở lại dự án, không đổi trạng thái lỗi, trừ lỗi của việc tự giao đã xong ba ngày không gặp lại. Phần thu thập và soát ở kd_soi.py.
Mỗi nửa phút tối đa một dự án một lượt; máy đang bận thì chờ. Ngoài khung giờ không soi, kể cả khi đêm đó chưa xong."""
import datetime as dt
import json
import logging
import threading

from . import du_an, goi_thue, kd_chac, kd_soan, kd_soi as K, kd_tu_giao as T, nen, so_loi, so_yeu_cau as S, suc_khoe, thong_bao, yc_bao, yc_duyet as Y, yc_sua
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen

TU, DEN, CHUONG = 0, 5, 7  # giờ mở, giờ đóng khung soi; giờ bắt đầu báo chuông
SOAT_TU, CACH = 3, 30  # lượt 2 từ 3h, sau lần kiểm dữ liệu lúc 2h; cách lượt 1 ít nhất chừng này phút
BAN_CPU, BAN_RAM = 70, 85  # phần trăm: máy đang dùng tới mức này thì nhường, nửa phút sau thử lại
TRE = dt.time(4, 30)  # từ giờ này không đợi dự án soi dở nữa, giao phần đã đủ hai lượt
GIU, GOP = 90, 30  # ngày giữ đêm và vấn đề đã hết; số việc duyệt một lần
TT = {'chu': 'Chờ duyệt', 'thu': 'Chờ soát', 'theo_doi': 'Đang theo dõi', 'viec': 'Đã tạo việc', 'bo': 'Đã bỏ qua', 'het': 'Đã tự hết'}


def khoi_tao():
    nen.db().executescript("""
CREATE TABLE IF NOT EXISTS kd_luot(ngay TEXT NOT NULL, ma TEXT NOT NULL, luot INTEGER NOT NULL, luc TEXT NOT NULL, so INTEGER NOT NULL, loi TEXT NOT NULL DEFAULT '', PRIMARY KEY(ngay, ma, luot)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS kd_muc(
  id INTEGER PRIMARY KEY, khoa TEXT NOT NULL UNIQUE, ma TEXT NOT NULL, loai TEXT NOT NULL, muc TEXT NOT NULL, tieu TEXT NOT NULL, bang TEXT NOT NULL, cho TEXT NOT NULL DEFAULT '{}',
  tt TEXT NOT NULL DEFAULT 'thu', dau TEXT NOT NULL, cuoi TEXT NOT NULL, dem INTEGER NOT NULL DEFAULT 1, soat TEXT NOT NULL DEFAULT '[]', soat_luc TEXT NOT NULL DEFAULT '',
  ly TEXT NOT NULL DEFAULT '', doi TEXT NOT NULL DEFAULT '', doi_boi INTEGER, yc INTEGER, bo_muc TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS kd_tt ON kd_muc(tt, id);""")
    T.khoi_tao()
    if T.duoc_chay():  # chỉ máy chủ thật của nhà mình; máy thử, bài kiểm, khách thuê không tự chạy
        threading.Thread(target=_vong, daemon=True, name='kiem-dem').start()


# ---------- Khung giờ ----------
def trong_khung(nay):
    return TU <= nay.hour < DEN


def _cac_du_an():
    return {'trung-tam': 'Trung tâm', **{d['ma']: d['ten'] for d in du_an.danh_sach() if d['bat']}}


def viec_ke(nay, ds, da):
    """(mã dự án, lượt) phải làm lúc này, None là chưa tới hoặc đã xong. ds: mã dự án theo thứ tự; da: {(mã, lượt): lúc}. Lượt 1 của mọi dự án xong rồi mới tới lượt 2."""
    if not trong_khung(nay):
        return None
    if con := [m for m in ds if (m, 1) not in da]:
        return con[0], 1
    cho = nay - dt.timedelta(minutes=CACH)
    return next(((m, 2) for m in ds if nay.hour >= SOAT_TU and (m, 2) not in da and dt.datetime.fromisoformat(da[m, 1]) <= cho), None)


def _da(ngay):
    return {(r['ma'], r['luot']): r['luc'] for r in nen.db().execute('SELECT ma,luot,luc FROM kd_luot WHERE ngay=?', (ngay,))}


def _ban(c):
    """Máy đang bận hoặc chưa đo được: để lượt sau."""
    r = c.execute('SELECT cpu,ram FROM may ORDER BY luc DESC LIMIT 1').fetchone()
    return not r or (r['cpu'] or 0) >= BAN_CPU or (r['ram'] or 0) >= BAN_RAM


# ---------- Ghi kết quả ----------
def ghi_thu(d, ma, thay, luc):
    """Lượt 1. Vấn đề mới vào ngăn chờ soát. Vấn đề chủ dự án đã bỏ qua chỉ trở lại khi nặng hơn lúc bỏ; việc đã tạo chỉ trở lại khi việc đó đã xong mà vẫn gặp."""
    xong = Y._da_xong()
    for v in thay:
        cu = one(d.execute('SELECT * FROM kd_muc WHERE khoa=?', (v['khoa'],)))
        than = (v['muc'], v['tieu'], json.dumps(v['bang'], ensure_ascii=False), json.dumps(v['cho'], ensure_ascii=False))
        if not cu:
            d.execute('INSERT INTO kd_muc(khoa,ma,loai,muc,tieu,bang,cho,dau,cuoi) VALUES(?,?,?,?,?,?,?,?,?)', (v['khoa'], ma, v['loai'], *than, luc, luc))
            continue
        # số đo có từ trước lúc việc xong thì chưa phải là gặp lại
        lai = cu['tt'] == 'viec' and cu['yc'] in xong and T.gap_lai(v['luc'], v['goi'], cu['xong'])
        nang = cu['tt'] == 'bo' and v['muc'] == 'nguy' and cu['bo_muc'] != 'nguy'
        tt = 'thu' if lai or nang or cu['tt'] in ('thu', 'theo_doi', 'het') else cu['tt']  # đang chờ duyệt thì ở yên, không biến mất khỏi màn giữa đêm
        ly = f"{Y.ma(cu['yc'])} đã xong mà đêm nay vẫn gặp" if lai else 'Bạn từng bỏ qua, nay nặng hơn' if nang else cu['ly'] if tt in ('viec', 'bo', 'chu') else ''
        d.execute('UPDATE kd_muc SET muc=?,tieu=?,bang=?,cho=?,cuoi=?,dem=dem+(substr(cuoi,1,10)<>?),tt=?,ly=? WHERE id=?', (*than, luc, luc[:10], tt, ly, cu['id']))


def ghi_soat(d, ma, thay, luc):
    """Lượt 2: xét từng vấn đề còn mở của dự án theo năm điều. Trả số vấn đề đưa lên chủ dự án."""
    co, so = {v['khoa']: v for v in thay}, 0
    mo = T.viec_mo(d)
    for r in rows(d.execute("SELECT * FROM kd_muc WHERE ma=? AND tt IN('thu','theo_doi','chu')", (ma,))):
        v = co.get(r['khoa'])
        mot = r['cuoi'][:10] == luc[:10]  # lượt 1 đêm nay có thấy
        if mot and v:
            tt, soat, ly = K.xet(v, mo)
        elif mot or v:
            tt, soat, ly = 'theo_doi', [], 'Hai lượt trong đêm chỉ một lượt thấy, đợi đêm sau đo lại'
        else:
            tt, soat, ly = 'het', [], 'Cả hai lượt trong đêm đều không còn thấy'
        if v:
            d.execute('UPDATE kd_muc SET muc=?,tieu=?,bang=?,cho=? WHERE id=?', (v['muc'], v['tieu'], json.dumps(v['bang'], ensure_ascii=False), json.dumps(v['cho'], ensure_ascii=False), r['id']))
        d.execute('UPDATE kd_muc SET tt=?,soat=?,soat_luc=?,ly=? WHERE id=?', (tt, json.dumps(soat, ensure_ascii=False), luc, r['ly'] if tt == 'chu' and r['ly'] else ly, r['id']))
        so += tt == 'chu'
    return so


def mot_luot(ma, ten, luot):
    """Soi một dự án một lượt. Soi hỏng thì ghi rõ là chưa soi được, không coi là không có lỗi."""
    luc, thay, loi = bay_gio(), [], ''
    try:
        thay = K.thu(ma, ten)
    except Exception:  # noqa: BLE001 - một dự án hỏng thì vẫn phải soi các dự án khác
        logging.exception('Kiểm soát lỗi ban đêm: chưa soi được %s', ma)
        loi = 'Chưa soi được, chi tiết ở Sổ lỗi'
    with ghi() as d:
        so, dau = len(thay), one(d.execute('SELECT loi FROM kd_luot WHERE ngay=? AND ma=? AND luot=1', (luc[:10], ma)))
        if luot == 2 and dau and dau['loi']:
            loi = 'Lượt một chưa soi được nên chưa kết luận, đợi đêm sau'
        if not loi and luot == 1:
            ghi_thu(d, ma, thay, luc)
        elif not loi:
            so = ghi_soat(d, ma, thay, luc)
        d.execute('INSERT OR REPLACE INTO kd_luot VALUES(?,?,?,?,?,?)', (luc[:10], ma, luot, luc, so, loi))


def _don(d):
    d.execute('DELETE FROM kd_luot WHERE ngay<?', (nen.lui_ngay(GIU)[:10],))
    d.execute("DELETE FROM kd_muc WHERE tt='het' AND cuoi<?", (nen.lui_ngay(GIU),))


def bao_sang(nay):
    """Mỗi sáng một tin, chỉ khi có vấn đề chờ duyệt hoặc đêm qua soi chưa đủ."""
    ngay, da, ds = nay.date().isoformat(), _da(nay.date().isoformat()), _cac_du_an()
    if not nen.db().execute('SELECT 1 FROM kd_luot LIMIT 1').fetchone():
        return  # vừa lên bản có phần này, chưa qua đêm nào
    n = one(nen.db().execute("SELECT COUNT(*) n FROM kd_muc WHERE tt='chu'"))['n']
    thieu = sum((m, 2) not in da for m in ds)
    dem = T.dem_qua()
    tu = len(dem['viec']) if dem['ngay'] == ngay else 0
    if n or thieu or tu:
        tieu = f'CRM đã tự giao {tu} lỗi, ' + (f'còn {n} việc cần bạn duyệt' if n else 'không có việc nào cần bạn duyệt') if tu else f'{n} vấn đề của dự án chờ bạn duyệt' if n else f'Đêm qua còn {thieu} dự án chưa soi xong'
        thong_bao.bao('he_thong', yc_bao.nguoi_giao(), tieu, 'Trưởng dự án đã soát. Bạn duyệt thì mới thành việc.' if n else 'Đội sẽ tự nhận việc, bạn không phải làm gì.' if tu else 'Đêm nay soi tiếp.', 'phong-lap-trinh?the=kiem-dem' + '&tt=chu' * bool(n), 'Mở để duyệt' if n else 'Mở xem', 'Phòng phát triển hệ thống', khoa=f'kd:{ngay}')


def _nhip(nay):
    if nay.hour >= CHUONG:
        return bao_sang(nay)
    ds = _cac_du_an()
    ke = viec_ke(nay, list(ds), _da(nay.date().isoformat()))
    if not ke:
        return _tu_giao(nay, ds)
    c = suc_khoe.mo()
    try:
        if _ban(c):
            return _tu_giao(nay, ds)
    finally:
        c.close()
    mot_luot(ke[0], ds[ke[0]], ke[1])
    with ghi() as d:
        _don(d)
    return _tu_giao(nay, ds)


def _tu_giao(nay, ds):
    """Mọi dự án đủ hai lượt thì tới phần tự giao; từ TRE thì giao cho dự án nào đã đủ, một dự án kẹt không làm cả đêm mất lượt. Gọi nhiều lần trong đêm cũng chỉ giao một lần."""
    ngay = nay.date().isoformat()
    da = _da(ngay)
    du = {m for m in ds if (m, 2) in da}
    if trong_khung(nay) and du and (len(du) == len(ds) or nay.time() >= TRE):
        T.chay(ngay, du)


def _vong():
    da_bao = ''
    try:
        T.ghi_xong()
    except Exception:  # noqa: BLE001 - lượt tự giao trong đêm còn ghi lại lần nữa
        logging.exception('Kiểm soát lỗi ban đêm: chưa ghi được việc đã xong')
    while True:
        nen.nghi(30)
        nay = dt.datetime.now()
        if nay.hour >= CHUONG and da_bao == nay.date().isoformat() or DEN <= nay.hour < CHUONG:
            continue
        try:
            _nhip(nay)
            da_bao = nay.date().isoformat() if nay.hour >= CHUONG else da_bao
        except Exception:  # noqa: BLE001
            logging.exception('Kiểm soát lỗi ban đêm bị lỗi')


# ---------- Màn duyệt ----------
def _lay(d, ids, tt):
    ds = rows(d.execute('SELECT * FROM kd_muc WHERE id IN(SELECT value FROM json_each(?)) ORDER BY id', (json.dumps(ids),)))
    if len(ds) != len(ids) or any(r['tt'] not in tt for r in ds):
        raise Loi('Danh sách vừa đổi. Tải lại rồi chọn lại')
    return ds


def duyet(uid, ids):
    """Chỉ mục trưởng dự án đã soát đạt. Các mục cùng một đường thành một việc. Tạo việc và đổi ngăn trong cùng một lần ghi: bấm hai lần không ra hai việc."""
    ds = _lay(nen.db(), ids, ('chu',))
    that, so, ra = kd_soan.ma_that(), kd_soan.so_lieu(ds), []
    if not that[0]:  # chưa có mã để đối chiếu thì câu việc không nêu được chỗ sửa
        raise Loi('CRM đang đọc mã đang chạy nên chưa soạn được việc. Chờ một phút rồi bấm lại')
    viec = [(n, kd_soan.soan_duyet(n, that, so, all(kd_chac.chac(r, that, so) for r in n))) for n in kd_soan.nhom(ds, that, so)]
    with ghi() as d:
        _lay(d, ids, ('chu',))
        for (r, *cung), cau in viec:
            ra.append(T.tao_viec(d, r, uid, *cau, cung=cung)['ma'])
        nhat_ky(uid, 'Kiểm soát lỗi ban đêm', 'Duyệt tạo việc: ' + ', '.join(ra))
    return {'ma': ra}


def bo(uid, ids, ly):
    if len(ly) < 3:
        raise Loi('Ghi lý do bỏ qua để đêm sau không báo lại')
    with ghi() as d:
        ds = _lay(d, ids, ('chu', 'theo_doi'))
        d.executemany("UPDATE kd_muc SET tt='bo',bo_muc=muc,ly=?,doi=?,doi_boi=? WHERE id=?", [(ly, bay_gio(), uid, r['id']) for r in ds])
        nhat_ky(uid, 'Kiểm soát lỗi ban đêm', f"Bỏ qua mục {', '.join(str(r['id']) for r in ds)}")
    return {'so': len(ds)}


def mo_lai(uid, ids):
    """Bỏ qua nhầm: về ngăn theo dõi, đêm sau soát lại từ đầu chứ không vào thẳng ngăn chờ duyệt."""
    with ghi() as d:
        ds = _lay(d, ids, ('bo',))
        d.executemany("UPDATE kd_muc SET tt='theo_doi',bo_muc='',ly='Bạn mở lại, đêm sau soát lại',doi=?,doi_boi=? WHERE id=?", [(bay_gio(), uid, r['id']) for r in ds])
        nhat_ky(uid, 'Kiểm soát lỗi ban đêm', f"Mở lại mục {', '.join(str(r['id']) for r in ds)}")
    return {'so': len(ds)}


def danh_sach(tt, ma, trang, moi):
    """Một trang của ngăn tt, kèm tình trạng soi của từng dự án trong đêm gần nhất."""
    d, ten = nen.db(), _cac_du_an()
    dem = dict(d.execute("SELECT tt,COUNT(*) FROM kd_muc WHERE ?='' OR ma=? GROUP BY tt", (ma, ma)).fetchall())
    cho = dict(d.execute("SELECT ma,COUNT(*) FROM kd_muc WHERE tt='chu' GROUP BY ma").fetchall())
    ngay = one(d.execute('SELECT MAX(ngay) n FROM kd_luot'))['n'] or ''
    luot = {(r['ma'], r['luot']): r for r in rows(d.execute('SELECT * FROM kd_luot WHERE ngay=?', (ngay,)))}
    muc = rows(d.execute("SELECT * FROM kd_muc WHERE tt=? AND (?='' OR ma=?) ORDER BY muc='nguy' DESC,cuoi DESC,id DESC LIMIT ? OFFSET ?", (tt, ma, ma, moi, (trang - 1) * moi)))
    ds, that, so = [], kd_soan.ma_that() if tt == 'chu' else ({}, {}), kd_soan.so_lieu(muc) if tt == 'chu' and muc else None
    ly_len = T.len_duoc(d, [r['id'] for r in muc]) if tt == 'viec' else {}
    for r in muc:
        ds.append({k: r[k] for k in ('id', 'ma', 'loai', 'muc', 'tieu', 'dau', 'cuoi', 'dem', 'soat_luc', 'ly', 'tu_ly', 'doi')} | {'ten': ten.get(r['ma'], r['ma']), 'bang': json.loads(r['bang']), 'cho': json.loads(r['cho']), 'soat': json.loads(r['soat']), 'pa': K.phuong_an(r['loai']), 'yc': Y.ma(r['yc']) if r['yc'] else '', 'tu': bool(r['tu_khoa']), 'len_luc': r['len_luc'], 'chac': tt == 'chu' and kd_chac.chac(r, that, so), 'len_ly': ly_len.get(r['id'], '')})
    lay = lambda m, n: luot.get((m, n)) or {}  # noqa: E731
    return {'luc': bay_gio(), 'khung': [TU, DEN], 'ngay': ngay, 'dem': {k: dem.get(k, 0) for k in TT}, 'ten_tt': TT, 'tt': tt, 'tong': dem.get(tt, 0), 'trang': trang, 'moi': moi, 'ds': ds, 'doc_ma': bool(that[0]), 'tu_giao': T.tinh_trang(),
            'du_an': [{'ma': m, 'ten': t, 'luot1': lay(m, 1).get('luc', ''), 'luot2': lay(m, 2).get('luc', ''), 'loi': lay(m, 2).get('loi') or lay(m, 1).get('loi') or '', 'cho': cho.get(m, 0)} for m, t in ten.items()]}


@route('GET', '/tt/api/phong-lap-trinh/kiem-dem', vai=('chu',))
def xem(x):
    """?tt=&ma=&trang=&moi= -> {luc, khung, dem, ten_tt, tt, du_an:[{ma, ten, luot1, luot2, loi, cho}], ds, tong, trang, moi, tu_giao}, xem DOC.md."""
    Y._quyen(x)
    tt, ma = x.q.get('tt') or 'chu', chuoi(x.q.get('ma'), 31)
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if tt not in TT or not 1 <= trang <= 10_000 or not 1 <= moi <= S.MOI_TOI_DA:
        raise Loi('Trang, số dòng hoặc ngăn chưa đúng')
    return danh_sach(tt, ma, trang, moi)


@route('POST', '/tt/api/phong-lap-trinh/kiem-dem', vai=('chu',))
def lam(x):
    """{viec:'duyet', ids} -> {ma:[YC-số]}; {viec:'bo', ids, ly} -> {so}; {viec:'mo_lai', ids}, {viec:'len_ban', ids} -> {so}; {viec:'tu_giao', bat} -> {bat}."""
    Y._quyen(x)
    viec = x.body.get('viec')
    if viec == 'tu_giao':
        return T.dat(x.user['id'], x.body.get('bat'))
    ids = Y.cac_ma(x.body.get('ids'), GOP)
    if viec == 'duyet':
        return duyet(x.user['id'], ids)
    if viec == 'bo':
        return bo(x.user['id'], ids, chuoi(x.body.get('ly'), Y.LY))
    if viec == 'len_ban':
        return T.cho_len(x.user['id'], ids)
    if viec == 'mo_lai':
        return mo_lai(x.user['id'], ids)
    raise Loi('Việc cần làm chưa đúng')
