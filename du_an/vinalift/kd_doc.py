"""Các câu đọc của Kinh doanh: luồng chung, danh sách và bảng cơ hội, một cơ hội kèm phân tích rủi ro. Tiền chỉ trả cho người có quyền 'kd_tien'."""
import json

import da.kd_chung as K
import da.kd_bang_chung as C
import da.kd_giao as G
import da.kd_phieu as T
from crm import dv_abm as A, dv_mkt as M
from crm.core import Loi, chuoi, cong_ngay, doc_int, hom_nay, one, rows

COT = """SELECT h.id,h.ma,h.abm_id,h.ten,h.buoc,h.buoc_ngay,h.lam_id,h.thiet_bi,h.tai,h.khau_do,h.so_luong,h.noi,h.kieu_mua,h.han_nop,h.chot_ngay,h.gia_tri,h.tien_te,h.ty_gia,h.xac_suat,h.incoterms,h.noi_giao,h.thanh_toan,h.chung_chi,h.doi_thu,h.dg,
  h.tiep,h.tiep_ngay,h.ma_ly_do,h.ly_do,h.dong_ngay,h.created,h.updated,k.ten khach,k.hang,k.nuoc,k.lam_id mkt_id,(SELECT quoc_gia FROM vl_ct WHERE abm_id=k.id) quoc_gia FROM vl_ch h JOIN dv_abm k ON k.id=h.abm_id"""
MO = f'h.buoc<{K.THANG}'
CUOI = '(SELECT MAX(c.ngay) FROM dv_abm_cham c WHERE c.abm_id=h.abm_id AND c.bo=0 AND c.kh=0)'


def nuoc_ngoai(h):
    """Bán ra nước ngoài thì hồ sơ phải đủ thêm bốn mục. Chưa ghi nước thì chưa kết luận."""
    return h['quoc_gia'] != 'VN' if h.get('quoc_gia') else bool(h['nuoc']) and h['nuoc'].strip().lower() not in ('việt nam', 'viet nam', 'vn')


def canh(h, cuoi, so_nguoi, bg):
    """[{m: do|cam, t}] những chỗ dễ mất cơ hội, tính từ số liệu đã ghi. bg: báo giá đã gửi gần nhất, som là ngày gửi bản đầu tiên."""
    nay, r = hom_nay(), []
    if h['buoc'] >= K.THANG:
        return r
    them = lambda m, t: r.append(dict(m=m, t=t))  # noqa: E731
    if h['han_nop'] and h['buoc'] <= K.THAU and not (bg and bg['som'] <= h['han_nop']):
        n = K.cach(nay, h['han_nop'])
        if n < 0:
            them('do', f'Quá hạn nộp hồ sơ {-n} ngày mà chưa ghi đã gửi báo giá')
        elif n <= 5:
            them('do', 'Hạn nộp hồ sơ là hôm nay' if not n else f'Còn {n} ngày tới hạn nộp hồ sơ')
    if h['chot_ngay'] and h['chot_ngay'] < nay:
        them('cam', 'Qua ngày dự kiến chốt, cần hẹn lại')
    if not h['tiep']:
        them('cam', 'Chưa có việc tiếp theo')
    elif h['tiep_ngay'] < nay:
        them('do', f"Việc tiếp theo quá hạn {K.cach(h['tiep_ngay'], nay)} ngày")
    if (n := K.cach(h['buoc_ngay'], nay)) > K.DUNG_LAU:
        them('cam', f'Đứng ở bước này {n} ngày')
    if (n := K.cach(cuoi or h['created'], nay)) > K.IM_LANG:
        them('cam', f'{n} ngày chưa làm việc với khách')
    if so_nguoi < 2:
        them('cam', 'Chưa biết ai bên khách' if not so_nguoi else 'Mới biết một người bên khách, người đó nghỉ là mất mối')
    if bg and bg['hieu_luc'] and bg['hieu_luc'] < nay:
        them('cam', f"Báo giá bản {bg['ban']} đã hết hiệu lực")
    if h['buoc'] >= K.BAO_GIA:
        dg = json.loads(h['dg'])
        if ro := [K.HOI[k][0].lower() for k in ('ns', 'qd', 'tc') if dg.get(k, {}).get('m', 0) == 0]:
            them('do', 'Đã báo giá mà chưa rõ ' + ', '.join(ro))
        if nuoc_ngoai(h) and (thieu := [t for c, t in (('incoterms', 'Incoterms'), ('noi_giao', 'nơi giao'), ('thanh_toan', 'cách thanh toán'), ('chung_chi', 'chứng chỉ')) if not h[c]]):
            them('do', 'Bán ra nước ngoài mà chưa ghi ' + ', '.join(thieu))
    return sorted(r, key=lambda c: c['m'] != 'do')


def gan(x, ds):
    """Ghép cảnh báo, giá quy đổi, điểm đánh giá cho cả lô bằng ba câu hỏi, rồi bỏ tiền nếu không có quyền."""
    ma, ma_k = json.dumps([h['id'] for h in ds]), json.dumps([h['abm_id'] for h in ds])
    cuoi = dict(x.db.execute('SELECT abm_id,MAX(ngay) FROM dv_abm_cham WHERE bo=0 AND kh=0 AND abm_id IN(SELECT value FROM json_each(?)) GROUP BY 1', (ma_k,)).fetchall())
    nguoi = dict(x.db.execute('SELECT abm_id,COUNT(*) FROM dv_abm_nguoi WHERE bo=0 AND abm_id IN(SELECT value FROM json_each(?)) GROUP BY 1', (ma_k,)).fetchall())
    bg = {b['ch_id']: b for b in rows(x.db.execute('SELECT ch_id,ban,gui_ngay,hieu_luc,MIN(gui_ngay) OVER(PARTITION BY ch_id) som FROM vl_bg WHERE tt=3 AND ch_id IN(SELECT value FROM json_each(?)) ORDER BY ban', (ma,)))}
    tien, pts = x.co('kd_tien'), T.theo_lo(x.db, ds)
    for h in ds:
        h['canh'], h['cham_cuoi'], h['so_nguoi'] = canh(h, cuoi.get(h['abm_id'], ''), nguoi.get(h['abm_id'], 0), bg.get(h['id'])), cuoi.get(h['abm_id'], ''), nguoi.get(h['abm_id'], 0)
        h['canh'], h['pts'] = sorted(h['canh'] + T.canh(h, pts[h['id']]), key=lambda c: c['m'] != 'do'), pts[h['id']]
        h['ngoai'], h['dg'] = nuoc_ngoai(h), json.loads(h['dg'])
        h['diem'], h['vnd'], h['sua'] = sum(o['m'] for o in h['dg'].values()), K.quy_doi(h), K.sua_ch(x, h)
        if not tien:
            for c in ('gia_tri', 'ty_gia', 'vnd', 'tien_te'):
                h.pop(c)
    return ds


def _dk(x):
    q, (dk, a) = x.q, K.pv_ch(x)
    if t := chuoi(q.get('q'), 80):
        dk += f" AND ({' OR '.join(f'instr(bo_dau({c}),bo_dau(?))>0' for c in ('h.ten', 'h.ma', 'k.ten', 'h.thiet_bi', 'h.noi', 'h.doi_thu'))})"
        a = a + [t] * 6
    if v := q.get('ai'):
        o, ts = K.vo_chu(x.db, 'h.lam_id') if v == '-' else ('h.lam_id=?', [x.user['id'] if v == 'toi' else doc_int(v, 'Người phụ trách')])
        dk, a = f'{dk} AND {o}', a + ts
    if v := q.get('kieu_mua'):
        dk, a = dk + ' AND h.kieu_mua=?', a + [M.doc_chon(v, K.KIEU_MUA, 'Cách mua')]
    return dk, a


def _o():
    nay = hom_nay()
    return {'mo': (MO, []), 'nop': (f"{MO} AND h.han_nop<>'' AND h.han_nop<=? AND NOT EXISTS(SELECT 1 FROM vl_bg b WHERE b.ch_id=h.id AND b.tt=3 AND b.gui_ngay<=h.han_nop)", [cong_ngay(nay, 5)]), 'viec': (f"{MO} AND (h.tiep='' OR h.tiep_ngay<?)", [nay]),
            'im': (f'{MO} AND COALESCE({CUOI},substr(h.created,1,10))<?', [cong_ngay(nay, -K.IM_LANG)]), 'thang': (f'h.buoc={K.THANG}', []), 'thua': (f'h.buoc={K.THUA}', []), 'het': ('1', [])}


def ds(x):
    """?q= &ai=<id>|toi|- &kieu_mua= &tt=mo|nop|viec|im|thang|thua|het &trang= &moi_trang= → {ds, tong, trang, moi, so}."""
    (dk, a), o, tt = _dk(x), _o(), x.q.get('tt') or 'mo'
    if tt not in o:
        raise Loi('Ô lọc không hợp lệ')
    so = one(x.db.execute(f"SELECT {','.join(f'COALESCE(SUM({c}),0) {k}' for k, (c, _) in o.items())} FROM vl_ch h JOIN dv_abm k ON k.id=h.abm_id WHERE {dk}", [t for _, p in o.values() for t in p] + a))
    moi, trang = M.trang(x.q)
    r = rows(x.db.execute(f"{COT} WHERE {dk} AND {o[tt][0]} ORDER BY h.buoc>={K.THANG}, h.dong_ngay DESC, CASE WHEN h.han_nop<>'' THEN h.han_nop WHEN h.chot_ngay<>'' THEN h.chot_ngay ELSE '9999' END, h.id DESC LIMIT ? OFFSET ?", (*a, *o[tt][1], moi, (trang - 1) * moi)))
    return {'ds': gan(x, r), 'tong': so[tt], 'trang': trang, 'moi': moi, 'so': so}


def bang(x):
    """Bốn bước đang mở, mỗi cột tới 60 cơ hội, kèm tổng giá trị quy đổi của cả cột."""
    dk, a = _dk(x)
    cot = {i: dict(so=0, vnd=0, chua=0, ds=[]) for i in range(K.THANG)}
    for h in rows(x.db.execute(f'SELECT h.buoc,h.gia_tri,h.tien_te,h.ty_gia FROM vl_ch h JOIN dv_abm k ON k.id=h.abm_id WHERE {dk} AND {MO}', a)):
        c, v = cot[h['buoc']], K.quy_doi(h)
        c['so'], c['vnd'], c['chua'] = c['so'] + 1, c['vnd'] + (v or 0), c['chua'] + (v is None)
    dem = COT.replace('SELECT h.id', "SELECT ROW_NUMBER() OVER(PARTITION BY h.buoc ORDER BY h.chot_ngay='',h.chot_ngay,h.id) stt,h.id", 1)
    r = rows(x.db.execute(f'SELECT * FROM({dem} WHERE {dk} AND {MO}) WHERE stt<=60 ORDER BY stt', a))
    for h in gan(x, r):
        cot[h['buoc']]['ds'].append(h)
    if not x.co('kd_tien'):
        for c in cot.values():
            c.pop('vnd'), c.pop('chua')
    return {'cot': [cot[i] for i in range(K.THANG)]}


def mot(x):
    """Một cơ hội: thông số, cảnh báo, tám câu hỏi, báo giá, tài liệu nhờ marketing, các bước đã qua, người bên khách, lịch sử."""
    db, uid = x.db, x.user['id']
    h = K.lay_ch(x, x.q.get('id'))
    r = one(db.execute(f'{COT} WHERE h.id=?', (h['id'],)))
    gan(x, [r])
    r |= {k: h[k] for k in ('ghi_chu', 'giao_id')}
    r['buoc_ls'] = rows(db.execute('SELECT buoc,ngay,ly_do,boi FROM vl_buoc WHERE ch_id=? ORDER BY id', (h['id'],)))
    for b, sau in zip(r['buoc_ls'], [*(s['ngay'] for s in r['buoc_ls'][1:]), None]):
        b['ngay_o'] = K.cach(b['ngay'], sau or hom_nay())
    duyet = x.co('kd_duyet') and x.co('ghi')
    r['bg'] = rows(db.execute('SELECT id,ban,gia,tien_te,ngay,hieu_luc,link,ghi_chu,tt,duyet_id,duyet_luc,tra,gui_ngay,boi FROM vl_bg WHERE ch_id=? ORDER BY ban DESC', (h['id'],))) if x.co('kd_tien') else None
    for b in r['bg'] or ():
        b['nut'] = [*(['duyet', 'tra'] if b['tt'] == 1 and duyet and b['boi'] != uid else []), *(['gui'] if b['tt'] == 2 and r['sua'] and h['buoc'] < K.THANG else [])]
    r['yc'] = rows(db.execute('SELECT id,loai,nd,han,lam_id,tt,link,kq,boi FROM vl_yc WHERE ch_id=? AND bo=0 ORDER BY tt=2,id DESC', (h['id'],)))
    from da.kd_co_hoi import lam_yc
    for y in r['yc']:
        y['nut'] = [] if y['tt'] == 2 else [*(['lam'] if not y['tt'] and lam_yc(x, y | {'mkt_id': h['mkt_id']}) else []), *(['xong'] if lam_yc(x, y | {'mkt_id': h['mkt_id']}) else []), *(['bo'] if r['sua'] else [])]
    r['nguoi'] = rows(db.execute('SELECT id,ten,chuc,vai,link,qh FROM dv_abm_nguoi WHERE abm_id=? AND bo=0 ORDER BY id', (h['abm_id'],)))
    r['quyen'] = dict(ql=K.la_ql(x), tien=x.co('kd_tien'))
    r['lich_su'] = M.ds_nk(db, 'vl_ch', h['id'])
    return r


def luong(x):
    """Cả đường đi từ marketing tới sau bán, và việc đang chờ chính người xem. → {chang [{khoa, so, phu}], viec [...], giao [...], so_giao}"""
    db, nay, uid = x.db, hom_nay(), x.user['id']
    (dk, a), (dh, b) = K.pv_khach(x), K.pv_ch(x)
    mkt = db.execute(f"SELECT COUNT(*) FROM dv_abm k WHERE {dk} AND k.gd<{A.THANG} AND NOT EXISTS(SELECT 1 FROM vl_giao g WHERE g.abm_id=k.id AND g.tt=0) AND NOT EXISTS(SELECT 1 FROM vl_ch h WHERE h.abm_id=k.id AND h.bo=0 AND h.buoc<{K.THANG})", a).fetchone()[0]
    giao = G.ds(x)
    nam = nay[:4] + '-01-01'
    h = one(db.execute(f'SELECT COALESCE(SUM({MO}),0) mo,COALESCE(SUM(h.buoc>={K.BAO_GIA} AND {MO}),0) bg,COALESCE(SUM(h.buoc={K.THANG} AND h.dong_ngay>=?),0) thang,COALESCE(SUM(h.buoc={K.THUA} AND h.dong_ngay>=?),0) thua FROM vl_ch h JOIN dv_abm k ON k.id=h.abm_id WHERE {dh}', (nam, nam, *b)))
    tb = one(db.execute(f'SELECT COUNT(*) n,COUNT(DISTINCT t.abm_id) k FROM vl_tb t JOIN dv_abm k ON k.id=t.abm_id WHERE t.bo=0 AND t.cua_minh=1 AND {dk}', a))
    dk_g, a_g = G.pv(x)
    qua = db.execute(f'SELECT COUNT(*) FROM vl_giao g JOIN dv_abm k ON k.id=g.abm_id AND k.bo=0 WHERE g.tt=0 AND g.han<? AND {dk_g}', (nay, *a_g)).fetchone()[0]
    chang = [dict(khoa='nuoi', so=mkt, phu=f"{giao['so_chin']} khách đủ chín, chưa bàn giao"), dict(khoa='giao', so=giao['so'][0], phu=f'{qua} phiếu quá hạn trả lời'),
             dict(khoa='ban', so=h['mo'], phu=f"{h['bg']} đã tới bước báo giá"), dict(khoa='chot', so=h['thang'], phu=f"thắng trong năm, thua {h['thua']}"), dict(khoa='sau', so=tb['n'], phu=f"thiết bị ở {tb['k']} khách")]
    return {'chang': chang, 'viec': viec(x, uid, nay)}


def viec(x, uid, nay):
    """Việc chờ chính người này, gấp trước: [{loai, m, ten, nd, ngay, ch_id|abm_id|giao_id}] tới 30 dòng."""
    db, r, ql = x.db, [], K.la_ql(x)
    vo = {c: K.vo_chu(db, c) for c in ('g.den_id', 'h.lam_id', 'y.lam_id')} if ql else {}  # người giữ đã nghỉ hoặc không mở được màn này thì cấp quản lý phải chia
    dg, ag = vo.get('g.den_id', ('0', []))
    for g in rows(db.execute('SELECT g.id,g.ten,g.han,g.abm_id,g.den_id,k.ten khach FROM vl_giao g JOIN dv_abm k ON k.id=g.abm_id AND k.bo=0 WHERE g.tt=0 AND (g.den_id=? OR ' + dg + ')', (uid, *ag))):
        r.append(dict(loai='Nhận bàn giao' if g['den_id'] == uid else 'Chia người nhận', m='do' if g['han'] < nay else 'cam', ten=g['khach'], nd=g['ten'], ngay=g['han'], giao=1))
    for h in rows(db.execute(f"SELECT h.id,h.ten,h.tiep,h.tiep_ngay,k.ten khach FROM vl_ch h JOIN dv_abm k ON k.id=h.abm_id AND k.bo=0 WHERE h.bo=0 AND {MO} AND h.lam_id=? AND (h.tiep='' OR h.tiep_ngay<=?)", (uid, cong_ngay(nay, 7)))):
        r.append(dict(loai='Việc tiếp theo', m='do' if h['tiep'] and h['tiep_ngay'] < nay else 'cam' if not h['tiep'] else 'xam', ten=h['khach'], nd=h['tiep'] or f"{h['ten']}: chưa có việc tiếp theo", ngay=h['tiep_ngay'], ch_id=h['id']))
    if x.co('kd_duyet') and x.co('kd_tien') and x.co('ghi'):
        dk, a = K.pv_ch(x)
        for b in rows(db.execute(f'SELECT b.ban,b.ngay,h.id,h.ten,k.ten khach FROM vl_bg b JOIN vl_ch h ON h.id=b.ch_id JOIN dv_abm k ON k.id=h.abm_id WHERE b.tt=1 AND b.boi<>? AND {dk}', (uid, *a))):
            r.append(dict(loai='Duyệt báo giá', m='cam', ten=b['khach'], nd=f"{b['ten']}, bản {b['ban']}", ngay=b['ngay'], ch_id=b['id']))
    for y in rows(db.execute('SELECT y.loai,y.nd,y.han,h.id,k.ten khach FROM vl_yc y JOIN vl_ch h ON h.id=y.ch_id AND h.bo=0 JOIN dv_abm k ON k.id=h.abm_id AND k.bo=0 WHERE y.bo=0 AND y.tt<2 AND y.lam_id=?', (uid,))):
        r.append(dict(loai='Làm ' + K.YC[y['loai']].lower(), m='do' if y['han'] and y['han'] < nay else 'xam', ten=y['khach'], nd=y['nd'][:160], ngay=y['han'], ch_id=y['id'], yc=1))
    if ql:
        for h in rows(db.execute(f"SELECT h.id,h.ten,h.tiep_ngay,k.ten khach FROM vl_ch h JOIN dv_abm k ON k.id=h.abm_id AND k.bo=0 WHERE h.bo=0 AND {MO} AND {vo['h.lam_id'][0]} ORDER BY h.id LIMIT 30", vo['h.lam_id'][1])):
            r.append(dict(loai='Chia người phụ trách', m='cam', ten=h['khach'], nd=h['ten'], ngay=h['tiep_ngay'], ch_id=h['id']))
        for y in rows(db.execute(f"SELECT y.loai,y.nd,y.han,h.id,k.ten khach FROM vl_yc y JOIN vl_ch h ON h.id=y.ch_id AND h.bo=0 JOIN dv_abm k ON k.id=h.abm_id AND k.bo=0 WHERE y.bo=0 AND y.tt<2 AND {vo['y.lam_id'][0]} ORDER BY y.id LIMIT 30", vo['y.lam_id'][1])):
            r.append(dict(loai='Chưa ai làm ' + K.YC[y['loai']].lower(), m='do' if y['han'] and y['han'] < nay else 'cam', ten=y['khach'], nd=y['nd'][:160], ngay=y['han'], ch_id=y['id'], yc=1))
    r += C.viec(x)
    return sorted(r, key=lambda v: (['do', 'cam', 'xam'].index(v['m']), v['ngay'] or '9999'))[:30]
