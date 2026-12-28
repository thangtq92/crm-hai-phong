"""Bảng theo dõi nhận, xem, xử lý: mỗi dòng là một người với một tin hoặc một việc. Nhắc người chậm, và tự báo người gửi khi tin gấp còn người chưa xem.
Bốn mức: cho (chưa tới máy), nhan (tới máy, chưa mở), xem (đã xem, chưa xử lý), lam (đang làm việc, chờ duyệt), xong."""
import datetime as dt

from . import cai_dat_ht, giao_viec, gio_nghi, nen, thong_bao
from . import ns_nen as N
from .gui_tin import GUI, ban_tin
from .nen import Loi, bay_gio, ghi, lui_ngay, one, route, rows
from .thong_bao import trang

MUC = ('cho', 'nhan', 'xem', 'lam', 'xong')
CHAM = 30  # phút: tin gấp quá ngần này mà còn người chưa xem thì báo người gửi
# Việc nối qua khóa 'viec-moi:<id>' của tin; tin thường nối qua ban_tin_id
_TU = """FROM tb_tin i LEFT JOIN tb_ban_tin b ON b.id=i.ban_tin_id LEFT JOIN giao_viec v ON i.khoa GLOB 'viec-moi:*' AND v.id=CAST(SUBSTR(i.khoa,10) AS INTEGER)"""
_MUC = """CASE WHEN v.id IS NOT NULL AND v.tt=3 OR v.id IS NULL AND i.doc<>'' THEN 'xong' WHEN v.tt IN(1,2) THEN 'lam' WHEN i.xem<>'' OR i.doc<>'' THEN 'xem' WHEN i.nhan<>'' THEN 'nhan' ELSE 'cho' END"""


def _loc(x):
    """(điều kiện, tham số). Chủ hệ thống thấy hết; người khác thấy tin mình gửi và việc mình được thấy theo luật giao việc."""
    q, u, nay = x.q, x.user, N.nay()
    tu, den = (N.ngay(q[k], 'Ngày') if q.get(k) else nay for k in ('tu', 'den'))
    if q.get('id'):  # xem đúng một lần gửi thì không cần chọn ngày
        tu, den = '2020-01-01', '2100-01-01'
    if tu > den:
        raise Loi('Ngày bắt đầu phải trước ngày kết thúc')
    dk, ts = "(i.khoa GLOB 'viec-moi:*' OR i.ban_tin_id IS NOT NULL) AND i.gui BETWEEN ? AND ? AND (v.id IS NULL OR v.bo=0) AND NOT(v.id IS NULL AND i.khoa IS NOT NULL)", [tu, den + 'T99']
    if not x.la('chu'):
        cap = [] if giao_viec.het(u) else sorted(giao_viec.duoi(u))
        viec = 'v.id IS NOT NULL' if giao_viec.het(u) else f"(v.giao=? OR v.ai IN({','.join('?' * len(cap))}))"
        dk += f' AND (b.nguoi_gui=? OR {viec})'
        ts += [u['id']] + ([] if giao_viec.het(u) else [u['id'], *cap])
    if q.get('kieu') in ('tin', 'viec'):
        dk += ' AND v.id IS ' + ('NULL' if q['kieu'] == 'tin' else 'NOT NULL')
    for k, cot in (('ai', 'i.tai_khoan_id'), ('id', 'i.ban_tin_id')):
        if q.get(k):
            dk, ts = f'{dk} AND {cot}=?', ts + [nen.so_nguyen(q[k])]
    if q.get('phong'):
        ai = [r[0] for r in N.db().execute('SELECT tai_khoan_id FROM nhan_vien WHERE tai_khoan_id IS NOT NULL AND phong_id=?', (nen.so_nguyen(q['phong'], 'Phòng'),))]
        dk, ts = f"{dk} AND i.tai_khoan_id IN({','.join('?' * len(ai))})", ts + ai
    return dk, ts, nay


# Các con đếm dùng chung cho ô số, theo người, theo phòng
_DEM = f"""COUNT(*) tong,SUM({_MUC}='cho') cho,SUM({_MUC}='nhan') nhan,SUM({_MUC}='xem') xem,SUM({_MUC}='lam') lam,SUM({_MUC}='xong') xong,COALESCE(SUM(v.tt<2 AND v.han<?),0) tre,
    SUM(i.xem<>'') co_xem,COALESCE(SUM(CASE WHEN i.xem<>'' THEN (julianday(i.xem)-julianday(i.gui))*1440 END),0) phut_xem,COALESCE(SUM(v.tt=3),0) viec_xong,COALESCE(SUM(v.tt=3 AND SUBSTR(v.xong_luc,1,10)<=v.han),0) dung_han"""


@route('GET', '/tt/api/gui-tb/theo-doi', vai=GUI)
def theo_doi(x):
    """?tu=&den= (ngày gửi, mặc định hôm nay) &kieu=tin|viec &muc= &tre=1 &phong= &ai= &id= bản tin &trang=&moi=. Trả ô số, từng dòng, theo người, theo phòng."""
    dk, ts, nay = _loc(x)
    nguoi = {r['ai']: r for r in rows(x.db.execute(f'SELECT i.tai_khoan_id ai,{_DEM} {_TU} WHERE {dk} GROUP BY 1', (nay, *ts)))}
    khoa = ('tong', *MUC, 'tre', 'co_xem', 'phut_xem', 'viec_xong', 'dung_han')
    cong = lambda ds: {k: sum(r[k] for r in ds) for k in khoa}  # noqa: E731
    tong = cong(nguoi.values())
    loc, them = dk, []
    if x.q.get('muc') in MUC:
        loc, them = f'{loc} AND {_MUC}=?', [x.q['muc']]
    elif x.q.get('muc') == 'chua_xem':
        loc += f" AND {_MUC} IN('cho','nhan')"
    if x.q.get('tre') == '1':
        loc, them = f'{loc} AND v.tt<2 AND v.han<?', them + [nay]
    moi, t = trang(x.q)
    dem = x.db.execute(f'SELECT COUNT(*) {_TU} WHERE {loc}', (*ts, *them)).fetchone()[0]
    ds = rows(x.db.execute(f"""SELECT i.id,i.tai_khoan_id ai,COALESCE(b.tieu,v.ten,i.tieu) tieu,i.muc gap,i.gui,i.luc,i.nhan,i.xem,i.doc,i.xac_nhan,i.ban_tin_id,{_MUC} muc,v.id viec,v.tt,v.han,v.xong_luc,COALESCE(v.tt<2 AND v.han<?,0) tre,
        (SELECT MIN(luc) FROM giao_viec_buoc g WHERE g.viec_id=v.id AND g.viec='nhan') lam_luc,t.ten,t.anh,t.gioi,g.ten nguoi_gui,(SELECT COUNT(*) FROM tb_hoi h WHERE h.tra_luc='' AND h.xu='' AND h.ai=i.tai_khoan_id AND (h.viec_id=v.id OR h.ban_tin_id=b.id)) hoi
        {_TU} JOIN tai_khoan t ON t.id=i.tai_khoan_id LEFT JOIN tai_khoan g ON g.id=COALESCE(b.nguoi_gui,v.giao) WHERE {loc}
        ORDER BY tre DESC,CASE {_MUC} WHEN 'cho' THEN 0 WHEN 'nhan' THEN 1 WHEN 'xem' THEN 2 WHEN 'lam' THEN 3 ELSE 4 END,i.gui DESC,i.id DESC LIMIT ? OFFSET ?""", (nay, *ts, *them, moi, (t - 1) * moi)))
    ten = {r['id']: r for r in rows(x.db.execute('SELECT id,ten,anh,gioi FROM tai_khoan'))}
    cua = dict(N.db().execute('SELECT tai_khoan_id,phong_id FROM nhan_vien WHERE tai_khoan_id IS NOT NULL').fetchall())
    ph = {}
    for i, r in nguoi.items():
        ph.setdefault(cua.get(i), []).append(r)
    ten_ph = dict(N.db().execute('SELECT id,ten FROM phong').fetchall())
    mot = one(x.db.execute('SELECT tieu FROM tb_ban_tin WHERE id=? AND (nguoi_gui=? OR ?)', (nen.so_nguyen(x.q['id']), x.user['id'], int(x.la('chu'))))) if x.q.get('id') else None
    return {'mot': mot['tieu'] if mot else '', 'tong': tong, 'ds': ds, 'dem': dem, 'nguoi': sorted((ten[i] | r for i, r in nguoi.items() if i in ten), key=lambda r: (-r['tre'], -(r['cho'] + r['nhan']), -(r['xem'] + r['lam']), r['ten'])),
            'phong': sorted(({'id': p, 'ten': ten_ph.get(p, 'Chưa xếp phòng'), 'nguoi': len(v)} | cong(v) for p, v in ph.items()), key=lambda r: -r['tong']),
            'cac_phong': rows(N.db().execute('SELECT id,ten FROM phong WHERE an=0 ORDER BY thu_tu,ten')), 'giu': cai_dat_ht.lay()['giu'], 'nay': nay}


@route('GET', '/tt/api/gui-tb/ai', vai=GUI)
def ai_doc(x):
    b = ban_tin(x)
    return {'tieu': b['tieu'], 'nd': b['nd'], 'link': b['link'], 'ds': rows(x.db.execute(
        "SELECT t.ten,t.anh,t.gioi,i.doc FROM tb_tin i JOIN tai_khoan t ON t.id=i.tai_khoan_id WHERE i.ban_tin_id=? ORDER BY i.doc<>'',t.ten", (b['id'],)))}


# ---------- Nhắc ----------
def _truoc(phut):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def _day_len(d, ids, noi):
    """Tin chưa đọc: đưa lên đầu chuông và báo lại như tin mới. Vẫn giữ mốc đã xem để bảng theo dõi không quay ngược."""
    o = ','.join('?' * len(ids))
    n = d.execute(f"UPDATE tb_tin SET luc=?,noi=? WHERE doc='' AND id IN({o})", (bay_gio(), noi, *ids)).rowcount
    gio_nghi.dat_lai(d, ids)
    return n


def _nhac_viec(ds, u):
    """Việc đã xem mà chưa xong: tin cũ có thể đã đọc nên gửi một tin nhắc mới, mười phút một lần là nhiều nhất."""
    so, nhip = 0, bay_gio()[:15]
    for v in ds:
        tre = v['han'] < N.nay()
        so += thong_bao.bao('viec_han', [v['ai']], f"{u['ten']} nhắc: việc {'đã trễ hạn' if tre else 'hạn'} {giao_viec._ngay(v['han'])}", v['ten'], f"muc-tieu?tab=toi&viec={v['id']}", 'Xem việc', 'Nhắc việc', khoa=f"viec-nhac:{v['id']}:{nhip}", muc='gap' if tre else 'lam')
    return so


@route('POST', '/tt/api/gui-tb/nhac', vai=GUI)
def nhac(x):
    """{id: bản tin} nhắc mọi người chưa xong; {dong: [id dòng ở bảng theo dõi]} nhắc đúng những dòng đó. Trả số người được nhắc."""
    dong = x.body.get('dong')
    if dong is None:
        b = ban_tin(x)
        if b['nhac_luc'] > _truoc(10):
            raise Loi('Vừa nhắc rồi, chờ 10 phút nữa hãy nhắc lại')
        dk, ts = 'i.ban_tin_id=?', [b['id']]
    else:
        if not isinstance(dong, list) or not 0 < len(dong) <= 200 or any(type(i) is not int for i in dong):
            raise Loi('Chọn dòng cần nhắc')
        b, u = None, x.user
        dk, ts = f"i.id IN({','.join('?' * len(dong))})", list(dong)
        if not x.la('chu'):
            cap = [] if giao_viec.het(u) else sorted(giao_viec.duoi(u))
            dk += ' AND (b.nguoi_gui=? OR v.giao=?' + (' OR v.id IS NOT NULL)' if giao_viec.het(u) else f" OR v.ai IN({','.join('?' * len(cap))}))")
            ts += [u['id'], u['id'], *cap]
    ds = rows(x.db.execute(f'SELECT i.id tin,i.luc,i.gui,i.doc,v.id,v.ai,v.ten,v.han,v.tt {_TU} WHERE {dk} AND (v.id IS NULL OR v.bo=0)', ts))
    tin = [r['tin'] for r in ds if r['id'] is None and not r['doc'] and (b or r['luc'] == r['gui'] or r['luc'] < _truoc(10))]
    with ghi() as d:
        n = _day_len(d, tin, 'Công ty, nhắc lại') if tin else 0
        if b:
            d.execute('UPDATE tb_ban_tin SET nhac_luc=? WHERE id=?', (bay_gio(), b['id']))
    n += _nhac_viec([r for r in ds if r['id'] is not None and r['tt'] < giao_viec.DUYET], x.user)
    if not n:
        raise Loi('Vừa nhắc rồi, hoặc mọi người đã làm xong')
    return {'nguoi': n}


# ---------- Vòng nền ----------
def soi_cham():
    """Tin gấp sau 30 phút còn người chưa xem: nhắc lại người đó, báo người gửi một lần. Chỉ trong giờ làm, để không đánh thức ai."""
    if not 8 <= dt.datetime.now().hour < 18 and thong_bao.NHIP >= 10:
        return
    for b in rows(nen.db().execute("""SELECT b.id,b.nguoi_gui,b.tieu,COUNT(*) con FROM tb_ban_tin b JOIN tb_tin i ON i.ban_tin_id=b.id WHERE b.muc='gap' AND b.nhac_luc='' AND b.gui_luc BETWEEN ? AND ? AND i.xem='' AND i.doc='' GROUP BY b.id""", (lui_ngay(1), _truoc(CHAM)))):
        with ghi() as d:
            if not d.execute("UPDATE tb_ban_tin SET nhac_luc=? WHERE id=? AND nhac_luc=''", (bay_gio(), b['id'])).rowcount:
                continue
            _day_len(d, [r[0] for r in d.execute("SELECT id FROM tb_tin WHERE ban_tin_id=? AND xem='' AND doc=''", (b['id'],))], 'Tin gấp, tự nhắc lại')
        thong_bao.bao('gui_cham', [b['nguoi_gui']], f"Còn {b['con']} người chưa xem tin gấp", f"{b['tieu']}\nCRM vừa tự nhắc lại. Việc cần ngay thì nên gọi điện.", f"gui-tb?tab=theo-doi&id={b['id']}", 'Xem ai chưa xem', 'Theo dõi', khoa=f"cham:{b['id']}")
