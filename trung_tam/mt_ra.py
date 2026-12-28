"""Phiếu rà mục tiêu hằng tuần: người đứng tên trả lời ba câu, mức tự tin, vướng gì, tuần tới làm gì. Quá hạn chưa rà thì chuông báo một tin gộp mỗi tuần.
Lời viết trong phiếu có thể nhắc tới số của dự án, nên người không thấy hết số của mục tiêu chỉ thấy màu tự tin."""
import datetime as dt

from . import mt_nhip, mt_so, nen, thong_bao, tin_du_an
from . import muc_tieu as T
from . import ns_nen as N
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, route, rows

HAN_THU, HAN_GIO = 4, 12  # hạn rà: 12 giờ trưa thứ Sáu
SO_TUAN, TOI_DA = 4, 12
_da_nhac = ['']


def thu_hai(ngay):
    d = dt.date.fromisoformat(ngay)
    return (d - dt.timedelta(days=d.weekday())).isoformat()


def _lui(tuan, n):
    return (dt.date.fromisoformat(tuan) - dt.timedelta(days=n)).isoformat()


def han():
    """(thứ Hai tuần này, đã tới hạn rà chưa, câu ghi hạn)."""
    luc = N.gio()
    return thu_hai(N.nay()), (luc.weekday(), luc.hour) >= (HAN_THU, HAN_GIO), f'{HAN_GIO} giờ thứ Sáu'


def can_ra(mt, tuan):
    """Mục tiêu phải rà: quý đang chạy, đặt từ trước tuần này."""
    quy = mt_so.quy_cua(N.nay())
    return [m for m in mt if m['quy'] == quy and m['tao'][:10] < tuan]


def tuan_nay(mt):
    """Cho cây: {tuan, han, qua, phieu: {mục tiêu: [mức tự tin 4 tuần, cũ trước, 0 là không rà]}, thieu: các mục tiêu người đứng tên chưa rà}."""
    tuan, qua, chu = han()
    cac = [_lui(tuan, 7 * i) for i in range(SO_TUAN - 1, -1, -1)]
    theo = {}
    for r in nen.db().execute('SELECT r.muc_tieu_id,r.tuan,r.tin,r.ai=m.ai FROM mt_ra r JOIN muc_tieu m ON m.id=r.muc_tieu_id WHERE r.tuan>=? AND m.bo=0 ORDER BY r.ai=m.ai', (cac[0],)):
        theo.setdefault(r[0], {})[r[1]] = (r[2], r[3])
    phieu = {i: [(t.get(c) or (0,))[0] for c in cac] for i, t in theo.items()}
    return {'tuan': tuan, 'han': chu, 'qua': qua, 'phieu': phieu, 'thieu': {m['id'] for m in can_ra(mt, tuan) if not (theo.get(m['id'], {}).get(tuan) or (0, 0))[1]}}


def cua_mt(id_, u, du):
    """8 phiếu gần nhất của một mục tiêu. du: người xem thấy hết số; không thấy hết thì lời trong phiếu được giấu."""
    ds = rows(nen.db().execute('SELECT * FROM mt_ra WHERE muc_tieu_id=? ORDER BY tuan DESC,luc DESC LIMIT 8', (id_,)))
    ng = T.nguoi({r['ai'] for r in ds}) if ds else {}
    return [{'tuan': r['tuan'], 'tin': r['tin'], 'luc': r['luc'], 'ai': ng.get(r['ai'])} | ({'vuong': r['vuong'], 'toi': r['toi'], 'an': False} if du or r['ai'] == u['id'] else {'vuong': '', 'toi': '', 'an': True}) for r in ds]


# ---------- Ghi phiếu ----------
def _cua_toi(u, quy):
    """Các mục tiêu mình chịu trách nhiệm, hoặc đứng tên một kết quả, trong quý."""
    return rows(nen.db().execute('SELECT m.id,m.ten,m.quy,m.tao,m.ai FROM muc_tieu m WHERE m.bo=0 AND m.quy=? AND (m.ai=? OR m.id IN(SELECT muc_tieu_id FROM ket_qua WHERE ai=? AND bo=0)) ORDER BY m.ai<>?,m.id LIMIT 24', (quy, u['id'], u['id'], u['id'])))


def _phieu_cu(u, tuan):
    theo = {}
    for r in rows(nen.db().execute('SELECT muc_tieu_id,tuan,tin,vuong,toi FROM mt_ra WHERE ai=? AND tuan>=? ORDER BY tuan DESC', (u['id'], _lui(tuan, 35)))):
        theo.setdefault(r['muc_tieu_id'], []).append(r)
    return theo


@route('GET', '/tt/api/muc-tieu/ra')
def xem(x):
    """Phiếu tuần này của tôi: {tuan, han, qua, ds: [{id, ten, chinh, can: phải rà, nay: {tin, vuong, toi}|null, truoc: phiếu gần nhất trước đó|null}]}."""
    u, (tuan, qua, chu) = x.user, han()
    mt = _cua_toi(u, mt_so.quy_cua(N.nay()))
    can, theo, ds = {m['id'] for m in can_ra(mt, tuan) if m['ai'] == u['id']}, _phieu_cu(u, tuan), []
    for m in mt:
        cu = theo.get(m['id'], [])
        ds.append({'id': m['id'], 'ten': m['ten'], 'chinh': m['ai'] == u['id'], 'can': m['id'] in can, 'nay': next((r for r in cu if r['tuan'] == tuan), None), 'truoc': next((r for r in cu if r['tuan'] < tuan), None)})
    return {'tuan': tuan, 'han': chu, 'qua': qua, 'ds': ds}


def _doc(b, duoc):
    ds = b.get('ds')
    if not isinstance(ds, list) or not 1 <= len(ds) <= TOI_DA or any(not isinstance(i, dict) for i in ds):
        raise Loi('Phiếu rà chưa đúng')
    kq = []
    for i in ds:
        if type(i.get('id')) is not int or i['id'] not in duoc:
            raise Loi('Chỉ người đứng tên mục tiêu rà được', 403)
        if type(i.get('tin')) is not int or i['tin'] not in (1, 2, 3):
            raise Loi('Chọn mức tự tin cho từng mục tiêu')
        vuong, toi = chuoi(i.get('vuong'), 500), chuoi(i.get('toi'), 500)
        if i['tin'] < 3 and len(vuong) < 3:
            raise Loi('Mức vàng, đỏ thì ghi đang vướng gì để người khác gỡ giúp')
        if len(toi) < 3:
            raise Loi('Ghi tuần tới sẽ làm gì')
        kq.append((i['id'], i['tin'], vuong, toi))
    if len({i[0] for i in kq}) < len(kq):
        raise Loi('Một mục tiêu gửi hai phiếu, tải lại màn')
    return kq


def _luu(u, tuan, ds):
    with ghi() as d:
        d.executemany('INSERT OR REPLACE INTO mt_ra(muc_tieu_id,tuan,ai,tin,vuong,toi,luc) VALUES(?,?,?,?,?,?,?)', [(i, tuan, u['id'], t, v, s, bay_gio()) for i, t, v, s in ds])


@route('POST', '/tt/api/muc-tieu/ra')
def luu(x):
    """{ds: [{id, tin: 1 đỏ|2 vàng|3 xanh, vuong, toi}]}: phiếu tuần này. Rà lại trong tuần thì thay phiếu cũ."""
    u, tuan = x.user, han()[0]
    mt = _cua_toi(u, mt_so.quy_cua(N.nay()))
    ds = _doc(x.body, {m['id'] for m in mt})
    _luu(u, tuan, ds)
    ten = {m['id']: m['ten'] for m in mt}
    nhat_ky(u['id'], 'Rà mục tiêu', '; '.join(f"{ten[i]}: {('', 'đỏ', 'vàng', 'xanh')[t]}" for i, t, _, _ in ds)[:300])
    if not _con_thieu(tuan, u['id']):
        thong_bao.xong([u['id']], khoa=f'mt-ra:{tuan}')
    _bao_do(u, [(i, ten[i], v) for i, t, v, _ in ds if t == 1])
    return {'con': len(_con_thieu(tuan, u['id']))}


def _bao_do(u, ds):
    """Báo đỏ là đang xin giúp: quản lý trực tiếp và người giữ mục tiêu cha biết ngay, một tin cho mỗi mục tiêu mỗi tuần."""
    if not ds:
        return
    n = N.cua(u)
    r = n and n['quan_ly_id'] and N.db().execute('SELECT tai_khoan_id FROM nhan_vien WHERE id=?', (n['quan_ly_id'],)).fetchone()
    cha = {i[0]: i[1] for i in nen.db().execute(f"SELECT m.id,c.ai FROM muc_tieu m JOIN muc_tieu c ON c.id=m.cha_id WHERE c.bo=0 AND m.id IN({','.join('?' * len(ds))})", [i[0] for i in ds])}
    thay = {t['id']: T.xem_so(t) for t in rows(nen.db().execute(f"SELECT id,vai_he_thong FROM tai_khoan WHERE id IN({','.join('?' * (len(cha) + 1))})", [(r and r[0]) or 0, *cha.values()]))}
    kq = {}
    for k in rows(nen.db().execute(f"{T.COT} AND m.id IN({','.join('?' * len(ds))})", [i[0] for i in ds])):
        kq.setdefault(k['muc_tieu_id'], []).append(k)
    for id_, ten, vuong in ds:
        for ai in {r and r[0], cha.get(id_)} - {None, 0, u['id']}:
            duoc = ai in thay and all(thay[ai](k) for k in kq.get(id_, ()))
            thong_bao.bao('mt_tin', [ai], f"{u['ten']} báo đỏ một mục tiêu", f'{ten}: {vuong}' if duoc else ten, f'muc-tieu?tab=muc-tieu&mt={id_}', 'Xem mục tiêu', 'Mục tiêu', khoa=f'mt-do:{id_}:{han()[0]}')


# ---------- Nhắc ----------
def _con_thieu(tuan, ai=None):
    """[(người, số mục tiêu chưa rà tuần này)], chỉ tính người chịu trách nhiệm mục tiêu."""
    quy = mt_so.quy_cua(N.nay())
    return nen.db().execute(f"""SELECT m.ai,COUNT(*) FROM muc_tieu m WHERE m.bo=0 AND m.quy=? AND substr(m.tao,1,10)<? AND NOT EXISTS(SELECT 1 FROM mt_ra r WHERE r.muc_tieu_id=m.id AND r.tuan=? AND r.ai=m.ai)
        {'AND m.ai=?' if ai else ''} GROUP BY 1""", (quy, tuan, tuan, *([ai] if ai else []))).fetchall()


def soi():
    """Vòng nền gọi mỗi phút. Quá hạn rà thì mỗi người một tin mỗi tuần, vào ngày người đó đi làm."""
    tuan, qua, _ = han()
    nay = N.nay()
    if not qua or _da_nhac[0] == nay:
        return
    for ai, so in _con_thieu(tuan):
        if tin_du_an.di_lam(nay, ai):
            thong_bao.bao('mt_ra', [ai], f'Bạn còn {so} mục tiêu chưa rà tuần này', 'Ba câu ngắn: tự tin tới đâu, vướng gì, tuần tới làm gì.', 'muc-tieu?tab=muc-tieu&ra=1', 'Rà ngay', 'Mục tiêu', khoa=f'mt-ra:{tuan}')
    _da_nhac[0] = nay


# ---------- Bảng theo sát ----------
def _phieu_moi(quy, tuan):
    """Phiếu tuần này và tuần trước của mọi mục tiêu trong quý; phiếu mới nhất, của người chịu trách nhiệm, đứng sau cùng."""
    return rows(nen.db().execute('SELECT r.*,m.ai chinh FROM mt_ra r JOIN muc_tieu m ON m.id=r.muc_tieu_id WHERE m.quy=? AND m.bo=0 AND r.tuan>=? ORDER BY r.tuan,r.ai=m.ai', (quy, _lui(tuan, 7))))


@route('GET', '/tt/api/muc-tieu/theo-sat')
def theo_sat(x):
    """?quy= : bảng họp đầu tuần. {tuan, han, qua, ds: [{id, bao: {id kết quả: {can, con, moi, du, du_p}}, phieu: {tin, vuong, toi, luc, ai, an}|null}]}, ghép với cây theo id."""
    quy, u = T.quy_mo(x.q.get('quy')), x.user
    mt, ng, goc = T.day_du(u, (quy,))
    thay, theo, kin = T.xem_so(u), {}, {}
    for k in goc:
        kin[k['muc_tieu_id']] = kin.get(k['muc_tieu_id'], False) or not thay(k)
    bao = mt_nhip.du_bao([k for k in goc if thay(k)])
    tuan, qua, chu = han()
    for r in _phieu_moi(quy, tuan):
        an = kin.get(r['muc_tieu_id']) and r['ai'] != u['id']
        theo[r['muc_tieu_id']] = {'tuan': r['tuan'], 'tin': r['tin'], 'luc': r['luc'], 'an': bool(an), 'vuong': '' if an else r['vuong'], 'toi': '' if an else r['toi'], 'ai': (ng.get(r['ai']) or {}).get('ten', '')}
    return {'quy': quy, 'tuan': tuan, 'han': chu, 'qua': qua, 'ds': [{'id': m['id'], 'phieu': theo.get(m['id']), 'bao': {k['id']: bao[k['id']] for k in m['kq'] if k['id'] in bao}} for m in mt]}
