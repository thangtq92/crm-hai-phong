"""Người phụ trách của bốn đội AI: mỗi đội, mỗi dự án một người thật, để chỗ đang kẹt có người làm. Chủ dự án yêu cầu 02/01/2027.

Chỉ Chủ hệ thống chọn, ở Báo cáo đội AI. Không tự đoán người, không tự cấp quyền, không tự thêm ai vào nhóm.
Lúc giao thì hỏi lại (duoc): tài khoản còn mở, còn trong dự án, còn mở được màn của việc. Dự án không trả lời là chưa biết, khác với không có quyền."""
import logging

from . import du_an, goi_thue, huong_dan_quyen as HQ, nen, nv_ai_ca as CA, nv_ai_chat as CHAT, phan_luong, tai_khoan
from .nen import Loi, bay_gio, ghi, route, rows, so_nguyen

CHO = 4  # giây chờ một dự án trả lời quyền
TEN = {'cn': 'Phòng Công nghệ', 'mkt': 'Phòng Marketing', 'media': 'Phòng Media', 'qc': 'Phòng Quảng cáo'}
CHUNG = 'Việc chung của đội'


def khoi_tao():
    # da trống: việc chung của đội. vuong: lượt đo gần nhất có mấy việc mà người này chưa mở được màn
    nen.db().execute("""CREATE TABLE IF NOT EXISTS ai_phu_trach(doi TEXT NOT NULL, da TEXT NOT NULL DEFAULT '', tk INTEGER NOT NULL REFERENCES tai_khoan(id), boi INTEGER NOT NULL, luc TEXT NOT NULL,
        vuong INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(doi,da)) WITHOUT ROWID""")


def ho_so(d=None):
    """{mã dự án: {tài khoản: mã hồ sơ}}: người thật đang hoạt động, vào được dự án đang bật."""
    kq = {}
    for ma, tk, ng in (d or nen.db()).execute("""SELECT d.ma,v.tai_khoan_id,v.nguoi_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id JOIN tai_khoan k ON k.id=v.tai_khoan_id
            WHERE v.mo=1 AND v.nguoi_id IS NOT NULL AND d.bat=1 AND k.hoat_dong=1 AND k.ai=''"""):
        kq.setdefault(ma, {})[tk] = ng
    return kq


def noi_cua():
    """{đội: [(mã dự án, tên)]}: những nơi đội này có việc, cùng nguồn với nv_ai_ca.do."""
    nha = CA.nha()
    nha = [(nha['ma'], nha['ten'])] if nha else [('', CHUNG)]
    return {'cn': [('', CHUNG)], 'mkt': nha, 'media': nha, 'qc': nha + [(i['ma'], i['ten']) for i in du_an.danh_sach() if i['loai'] != 'dich_vu' and i['trang_thai'] != 'thieu' and i['bat']]}


def dang_chon(doi):
    return {r[0]: r[1] for r in nen.db().execute('SELECT da,tk FROM ai_phu_trach WHERE doi=?', (doi,))}


def con_lam():
    """Tài khoản người thật còn dùng được: chưa khóa, chưa nghỉ việc. Kiểm ngay ở Trung tâm, không cần dự án trả lời."""
    from . import ns_nen as N
    nay, nv = nen.hom_nay(), {}
    for n in rows(N.db().execute('SELECT tai_khoan_id,ngay_vao,nghi_viec,ngay_nghi FROM nhan_vien WHERE nghi_viec=1 AND tai_khoan_id IS NOT NULL')):
        nv[n['tai_khoan_id']] = bool(n['ngay_nghi']) and nay <= n['ngay_nghi']
    return {r[0] for r in nen.db().execute("SELECT id FROM tai_khoan WHERE ai='' AND hoat_dong=1") if nv.get(r[0], True)}


# ---------- Người này làm được việc này không ----------
def _man(dich):
    """('admin' hoặc mã dự án, mã màn) của đường mở."""
    truoc, _, sau = dich.partition('#')
    return truoc.strip('/'), sau.partition('?')[0]


def duoc(cap):
    """cap: {(tài khoản, dự án, đường mở)} -> {bộ ba: True | False | None}. None: dự án không trả lời nên chưa biết. Gọi NGOÀI ghi()."""
    if not cap:
        return {}
    vao, bang, con = ho_so(), HQ.bang(), con_lam()
    ids = sorted({c[0] for c in cap} & con)
    nguoi = {u['id']: u for u in rows(nen.db().execute(f"SELECT * FROM tai_khoan WHERE hoat_dong=1 AND ai='' AND id IN({','.join('?' * len(ids))})", ids))}
    noi = {c: _man(c[2]) for c in cap}
    can = {(c[0], noi[c][0]) for c in cap if c[0] in nguoi and noi[c][0] != 'admin' and c[0] in vao.get(noi[c][0], {})}
    if can and not bang['man']:
        logging.warning('Đội AI: thiếu bảng quyền màn (quyen-bai.json), chưa giao việc ở dự án cho ai')
    hoi = phan_luong.hoi(sorted({da for _, da in can}), lambda ma: du_an.goi(ma, 'GET', '/noi-bo/quyen', cho=CHO), CHO, 'Người phụ trách đội AI') if can and bang['man'] else {}
    man = {(tk, da): HQ.man_ho_so(vao[da][tk], da, hoi[da], bang) if isinstance(hoi.get(da), dict) else None for tk, da in can}
    man |= {(tk, 'admin'): set(tai_khoan.man_tt(u)) for tk, u in nguoi.items()}  # mỗi người một lần, chỉ gồm người đã được chọn

    def mot(c):
        tk, da, _ = c
        if tk not in nguoi or da and tk not in vao.get(da, {}):
            return False
        co = man.get((tk, noi[c][0]), set())
        return None if co is None else noi[c][1] in co
    return {c: mot(c) for c in cap}


def ghi_vuong(d, doi, dem):
    """dem: {dự án: số việc người được chọn chưa mở được màn} của lượt đo này. Gọi trong ghi()."""
    for da, n in d.execute('SELECT da,vuong FROM ai_phu_trach WHERE doi=?', (doi,)).fetchall():
        if n != dem.get(da, 0):
            d.execute('UPDATE ai_phu_trach SET vuong=? WHERE doi=? AND da=?', (dem.get(da, 0), doi, da))


# ---------- Màn chọn ----------
def bang_chon():
    d, vao, lam = nen.db(), ho_so(), con_lam()
    tk = {r['id']: r for r in rows(d.execute("SELECT id,ten,ten_dang_nhap,hoat_dong FROM tai_khoan WHERE ai='' ORDER BY ten,id"))}
    trung = [r['ten'] for r in tk.values()]
    ten = {i: r['ten'] + (f" ({r['ten_dang_nhap']})" if trung.count(r['ten']) > 1 else '') for i, r in tk.items()}
    dang = {(r['doi'], r['da']): r for r in rows(d.execute('SELECT * FROM ai_phu_trach'))}
    con = [i for i in tk if i in lam]

    def mot(doi, da, ten_da):
        r, chon = dang.get((doi, da)), [i for i in con if not da or i in vao.get(da, {})]
        loi = '' if not r or r['tk'] in chon else 'Tài khoản đã khóa hoặc đã nghỉ việc' if r['tk'] not in con else 'Không còn vào được dự án này'
        return {'da': da, 'ten': ten_da, 'tk': r['tk'] if r else 0, 'loi': loi, 'vuong': r['vuong'] if r else 0, 'chon': chon}
    ds = [{'ma': k, 'ten': TEN[k], 'noi': [mot(k, *n) for n in v]} for k, v in noi_cua().items()]
    return {'doi': ds, 'nguoi': {i: ten[i] for i in {i for o in ds for n in o['noi'] for i in (*n['chon'], n['tk']) if i in ten}}}


def dat(uid, doi, da, tk):
    """tk = 0 là bỏ chọn. Trả lời bằng bảng mới."""
    noi = dict(noi_cua().get(doi, ()))
    if da not in noi:
        raise Loi('Đội này không có việc ở dự án đó')
    con = con_lam() & set(ho_so().get(da, ())) if da else con_lam()
    if tk and tk not in con:
        raise Loi('Chỉ chọn được người đang làm và đang vào được dự án này')
    with ghi() as d:
        cu = d.execute('SELECT tk FROM ai_phu_trach WHERE doi=? AND da=?', (doi, da)).fetchone()
        if (cu[0] if cu else 0) == tk:
            return
        if tk:
            d.execute('INSERT INTO ai_phu_trach(doi,da,tk,boi,luc) VALUES(?,?,?,?,?) ON CONFLICT(doi,da) DO UPDATE SET tk=excluded.tk,boi=excluded.boi,luc=excluded.luc,vuong=0', (doi, da, tk, uid, bay_gio()))
        else:
            d.execute('DELETE FROM ai_phu_trach WHERE doi=? AND da=?', (doi, da))
        nen.nhat_ky(uid, 'Đội AI', f"{'Chọn' if tk else 'Bỏ'} người phụ trách {TEN[doi]}, {noi[da]}", da or None)


def _quyen(x):
    CHAT._quyen(x)
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)


@route('GET', '/tt/api/doi-ai/phu-trach', vai=('chu',))
def xem(x):
    """{doi: [{ma, ten, noi: [{da, ten, tk: 0 là chưa chọn, loi, vuong, chon: [mã người]}]}], nguoi: {mã: tên}}."""
    _quyen(x)
    return bang_chon()


@route('POST', '/tt/api/doi-ai/phu-trach', vai=('chu',))
def luu(x):
    """{doi, da, tk} -> như GET."""
    _quyen(x)
    doi, da, tk = x.body.get('doi'), x.body.get('da'), x.body.get('tk')
    if not isinstance(doi, str) or doi not in TEN or not isinstance(da, str):
        raise Loi('Đội hoặc dự án chưa đúng')
    dat(x.user['id'], doi, da, so_nguyen(tk, 'Người phụ trách') if tk else 0)
    return bang_chon()
