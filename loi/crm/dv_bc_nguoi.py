"""Báo cáo công việc nội bộ theo từng người, theo ngày, tuần, tháng, quý, năm: đã xong, gửi duyệt, đang làm, trễ, vướng, việc kỳ sau, và lời tự ghi của người đó. API ở api_dv_bc.py.

Gộp ba nguồn: hạng mục, bảng sản xuất, bài mạng xã hội. Không xem cả dự án thì chỉ có phần của chính mình.
Đã xong, đã gửi duyệt tính trong kỳ. Đang làm, trễ, vướng là tình trạng lúc này, vì CRM không lưu lại trạng thái từng ngày."""
import datetime as dt

from . import core, dv_bai, dv_cung_lam as cl, dv_ht as H, dv_mkt as M, dv_suc, dv_sx
from .core import Loi, bay_gio, chuoi, cong_ngay, doc_ngay, hom_nay, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_bc_ghi(user_id INTEGER NOT NULL, ky TEXT NOT NULL, ngay TEXT NOT NULL, nd TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY(ngay, ky, user_id)) WITHOUT ROWID;
"""
KY = {'ngay': 'Ngày', 'tuan': 'Tuần', 'thang': 'Tháng', 'quy': 'Quý', 'nam': 'Năm'}
PHAN = ('xong', 'gui', 'lam', 'tre', 'vuong', 'toi')
DAI, NGUOI, LUI = 40, 100, 31  # dòng mỗi mục, số người, số ngày được ghi bù


def khoang(ky, ngay):
    """(từ, đến, đến của kỳ sau). Kỳ sau của thứ Sáu, thứ Bảy là tới hết thứ Hai."""
    ky, ngay = M.doc_chon(ky or 'ngay', KY, 'Kỳ'), doc_ngay(ngay, 'Ngày', False) or hom_nay()
    if ky == 'tuan':
        tu, den = dv_suc._tuan(ngay)
        sau = cong_ngay(den, 7)
    elif ky != 'ngay':
        tu, den = H.khoang(H.ma_ky(ky, ngay))
        sau = H.khoang(H.ma_ky(ky, cong_ngay(den, 1)))[1]
    else:
        tu = den = ngay
        thu = dt.date.fromisoformat(ngay).weekday()
        sau = cong_ngay(ngay, 7 - thu if thu >= 4 else 1)
    if tu > hom_nay():
        raise Loi('Kỳ này chưa tới')
    return ky, tu, den, sau


def _xep(tt_xong, ngay_xong, cho, gui_luc, han, tu_ngay, vuong, K):
    """Một mục nằm ở những phần nào."""
    tu, den, sau, nay = K
    if tt_xong:
        return ['xong'] if tu <= ngay_xong[:10] <= den else []
    if cho:
        return ['gui'] if tu <= gui_luc[:10] <= den else []
    ra = ['vuong'] if vuong else []
    if han and han < nay:
        return [*ra, 'tre']
    if han and den < han <= sau:
        return [*ra, 'toi']
    return ra or (['lam'] if not tu_ngay or tu_ngay <= max(den, nay) else [])


def _ai_sx(s):
    """Người giữ mục sản xuất ở bước này: người đăng sau lần duyệt cuối, người làm bản dựng từ sau lần duyệt đầu, còn lại là người viết."""
    b = [k for _, k, _ in dv_sx.LOAI[s['loai']]['buoc']]
    qua = b[:s['tt']].count('duyet')
    if s['xong']:
        return [i for i in dict.fromkeys((s['lam_id'], s['lam2_id'], s['dang_id'])) if i]
    giu = s['dang_id'] if qua and qua == b.count('duyet') and s['dang_id'] else s['lam2_id'] if qua and s['lam2_id'] else s['lam_id'] or s['lam2_id']
    return [giu] if giu else []


def _nguon(db, uid, K):
    """(người, loại, mã, tên, phụ, các phần). Ba câu hỏi cho cả đội, không hỏi từng người."""
    tu, den = K[0], K[1]
    loc = lambda *cot: (f" AND ({' OR '.join(c + '=?' for c in cot)})", [uid] * len(cot)) if uid else ('', [])  # noqa: E731
    dk, a = (f' AND {cl.LAM}', [uid, uid]) if uid else ('', [])
    for h in rows(db.execute(f"SELECT id,ten,tt,tu,han,vuong,hoan,lam_id,gui_luc,xong_luc,{cl.COT} FROM dv_hm h WHERE bo=0 AND lam_id IS NOT NULL AND (tt<3 OR xong_luc>=? AND xong_luc<?){dk} ORDER BY han='',han,id", (tu, cong_ngay(den, 1), *a))):
        p = _xep(h['tt'] == 3, h['xong_luc'], h['tt'] in (1, 2), h['gui_luc'], h['han'], h['tu'], h['vuong'], K)
        yield [h['lam_id'], *cl.cung(h)], 'hm', h, h['vuong'] or (f"Đang hoãn: {h['hoan']}" if h['hoan'] else ''), p
    dk, a = loc('lam_id', 'lam2_id', 'dang_id')
    for s in rows(db.execute(f"SELECT id,loai,ten,tt,xong,tu,han,ngay,gui_luc,xong_ngay,lam_id,lam2_id,dang_id FROM dv_sx WHERE bo=0 AND (xong=0 OR xong_ngay>=? AND xong_ngay<=?){dk} ORDER BY han='',han,id", (tu, den, *a))):
        L = dv_sx.LOAI[s['loai']]
        p = _xep(s['xong'], s['xong_ngay'], L['buoc'][s['tt']][1] == 'duyet', s['gui_luc'], s['han'] or s['ngay'], s['tu'], '', K)
        yield _ai_sx(s), 'sx', s, f"{L['ten']}, {L['buoc'][s['tt']][0].lower()}", p
    dk, a = loc('viet_id')
    for b in rows(db.execute(f"SELECT id,ten,kenh,tt,ngay,gui_luc,dang_ngay,viet_id FROM dv_bai WHERE bo=0 AND viet_id IS NOT NULL AND (tt<5 OR dang_ngay>=? AND dang_ngay<=?){dk} ORDER BY ngay='',ngay,id", (tu, den, *a))):
        p = _xep(b['tt'] == 5, b['dang_ngay'], b['tt'] == 3, b['gui_luc'], b['ngay'], '', '', K)
        yield [b['viet_id']], 'bai', b | {'han': b['ngay']}, f"Bài {M.KENH.get(b['kenh'], 'Khác')}, {dv_bai.TT[b['tt']].lower()}", p


def xem(x):
    """?ky=ngay|tuan|thang|quy|nam &ngay= → {ky, tu, den, sau, nay, het, ghi, nguoi [{id, phan {tên: {so, ds}}, ghi}]}"""
    db, q, het = x.db, x.q, x.co('xem_het')
    ky, tu, den, sau = khoang(q.get('ky'), q.get('ngay'))
    dk, a = ('1', []) if het else ('id=?', [x.user['id']])
    kq = {r[0]: {'id': r[0], 'phan': {p: {'so': 0, 'ds': []} for p in PHAN}, 'ghi': ''} for r in db.execute(f'SELECT id FROM users WHERE active=1 AND {dk} ORDER BY name LIMIT {NGUOI}', a)}
    for ai, loai, r, phu, phan in _nguon(db, None if het else x.user['id'], (tu, den, sau, hom_nay())):
        for u in ai:
            for p in phan if u in kq else ():
                o = kq[u]['phan'][p]
                o['so'] += 1
                if len(o['ds']) < DAI:
                    o['ds'].append({'m': loai, 'id': r['id'], 'ten': r['ten'], 'phu': phu, 'han': r['han'] if p in ('lam', 'tre', 'toi', 'vuong') else ''})
    for r in db.execute('SELECT user_id,nd FROM dv_bc_ghi WHERE ngay=? AND ky=?', (tu, ky)):
        if r[0] in kq:
            kq[r[0]]['ghi'] = r[1]
    return {'ky': ky, 'tu': tu, 'den': den, 'sau': sau, 'nay': hom_nay(), 'het': het, 'ghi': x.co('ghi') and den >= cong_ngay(hom_nay(), -LUI), 'nguoi': list(kq.values())}


def ghi(x):
    """{ky, ngay, nd}: lời tự ghi của chính người đang dùng. Trống thì xóa."""
    if not x.co('ghi'):
        raise Loi('Bạn chỉ được xem, không ghi được', 403)
    ky, tu, den, _ = khoang(x.body.get('ky'), x.body.get('ngay'))
    if den < cong_ngay(hom_nay(), -LUI):
        raise Loi(f'Chỉ ghi bù được trong {LUI} ngày gần đây')
    nd = chuoi(x.body.get('nd'), 2001)
    if len(nd) > 2000:
        raise Loi('Nhận xét tối đa 2.000 chữ cái')
    khoa = (tu, ky, x.user['id'])
    if nd:
        x.db.execute('INSERT INTO dv_bc_ghi(ngay,ky,user_id,nd,updated) VALUES(?,?,?,?,?) ON CONFLICT(ngay,ky,user_id) DO UPDATE SET nd=excluded.nd,updated=excluded.updated', (*khoa, nd, bay_gio()))
    else:
        x.db.execute('DELETE FROM dv_bc_ghi WHERE ngay=? AND ky=? AND user_id=?', khoa)
