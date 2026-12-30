"""Hồ sơ một khách nhìn từ mọi phía: công ty, người quyết định, dòng việc chung của marketing và kinh doanh, cơ hội, thiết bị, công ty cùng nhóm, và việc nên làm tiếp."""
import json

import da.kd_chung as K
import da.kd_doc as D
import da.kd_giao as G
from crm import dv_abm as A, dv_abm_cham as C, dv_mkt as M
from crm.core import chuoi, cong_ngay, hom_nay, one, rows

SAP = 60  # số ngày trước khi hết bảo hành, tới kỳ bảo trì thì nhắc


def thiet_bi(ds):
    nay = hom_nay()
    for t in ds:
        t['toi_ky'] = K.cong_thang(t['bao_tri'] or t['ngay'], t['chu_ky']) if t['chu_ky'] and (t['bao_tri'] or t['ngay']) else ''
        t['nhac'] = [c for c in (('Quá kỳ bảo trì' if t['toi_ky'] < nay else 'Sắp tới kỳ bảo trì') if t['toi_ky'] and t['toi_ky'] <= cong_ngay(nay, SAP) else '',
                                 'Sắp hết bảo hành' if t['bao_hanh'] and nay <= t['bao_hanh'] <= cong_ngay(nay, SAP) else '') if c]
    return ds


def ds(x):
    """?q= &nuoc=trong|ngoai &loc=dang_ban|da_mua|chua &trang= &moi_trang= → {ds, tong, trang, moi}. Danh sách khách kèm số cơ hội, thiết bị, lần làm việc cuối."""
    dk, a = K.pv_khach(x)
    if t := chuoi(x.q.get('q'), 80):
        dk += " AND (instr(bo_dau(k.ten),bo_dau(?))>0 OR instr(bo_dau(k.ma),bo_dau(?))>0 OR instr(bo_dau(k.nuoc),bo_dau(?))>0 OR EXISTS(SELECT 1 FROM vl_ct c WHERE c.abm_id=k.id AND (instr(bo_dau(c.ten_qt),bo_dau(?))>0 OR c.ma_thue=?)))"
        a = a + [t] * 5
    if v := x.q.get('nuoc'):
        trong = "(COALESCE((SELECT quoc_gia FROM vl_ct WHERE abm_id=k.id),'')='VN' OR COALESCE((SELECT quoc_gia FROM vl_ct WHERE abm_id=k.id),'')='' AND bo_dau(k.nuoc) IN(bo_dau('Việt Nam'),'vn'))"
        dk += f' AND {trong}' if M.doc_chon(v, ('trong', 'ngoai'), 'Thị trường') == 'trong' else f" AND NOT {trong} AND (k.nuoc<>'' OR EXISTS(SELECT 1 FROM vl_ct WHERE abm_id=k.id AND quoc_gia<>''))"
    co = lambda d: f'EXISTS(SELECT 1 FROM vl_ch h WHERE h.abm_id=k.id AND h.bo=0 AND {d})'  # noqa: E731
    mua = f"({co(f'h.buoc={K.THANG}')} OR k.gd={A.THANG} OR EXISTS(SELECT 1 FROM vl_tb t WHERE t.abm_id=k.id AND t.bo=0 AND t.cua_minh=1))"
    LOC = {'dang_ban': co(D.MO), 'da_mua': mua, 'chua': f'NOT {co("1")} AND NOT {mua}'}
    if v := x.q.get('loc'):
        dk += ' AND ' + LOC[M.doc_chon(v, LOC, 'Bộ lọc')]
    moi, trang = M.trang(x.q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_abm k WHERE {dk}', a).fetchone()[0]
    r = rows(x.db.execute(f"""SELECT k.id,k.ma,k.ten,k.hang,k.nuoc,k.nhom,k.gd,k.lam_id,(SELECT quoc_gia FROM vl_ct WHERE abm_id=k.id) quoc_gia,(SELECT COUNT(*) FROM vl_ch h WHERE h.abm_id=k.id AND h.bo=0 AND {D.MO}) mo,
      (SELECT COUNT(*) FROM vl_ch h WHERE h.abm_id=k.id AND h.bo=0 AND h.buoc={K.THANG}) thang,(SELECT COUNT(*) FROM vl_tb t WHERE t.abm_id=k.id AND t.bo=0) tb,(SELECT COUNT(DISTINCT vai) FROM dv_abm_nguoi WHERE abm_id=k.id AND bo=0) vai,
      COALESCE((SELECT MAX(ngay) FROM dv_abm_cham WHERE abm_id=k.id AND bo=0 AND kh=0),'') cuoi FROM dv_abm k WHERE {dk} ORDER BY mo DESC,k.hang='',k.hang,k.ten LIMIT ? OFFSET ?""", (*a, moi, (trang - 1) * moi)))
    return {'ds': r, 'tong': n, 'trang': trang, 'moi': moi}


def _dong(x, k, ch):
    """Dòng việc chung, mới nhất trước: marketing chạm, bàn giao, cơ hội đổi bước, báo giá gửi, bàn giao thiết bị."""
    db, r, ma = x.db, [], json.dumps([h['id'] for h in ch])
    for c in rows(db.execute('SELECT c.ngay,c.kenh,c.nd,c.phan_hoi,c.link,c.lam_id,(SELECT ten FROM dv_abm_nguoi WHERE id=c.nguoi_id) nguoi,c.voi FROM dv_abm_cham c WHERE c.abm_id=? AND c.bo=0 AND c.kh=0 ORDER BY c.ngay DESC,c.id DESC LIMIT 60', (k['id'],))):
        voi = ', '.join(t for t in (c['nguoi'], c['voi']) if t)
        r.append(dict(k='cham', ngay=c['ngay'], ten=C.KENH[c['kenh']] + (f', với {voi}' if voi else ''), nd=c['nd'], phan_hoi=c['phan_hoi'], ai=c['lam_id'], link=c['link']))
    for g in rows(db.execute('SELECT ten,tt,ma_tra,ly_do,created,xong_luc,boi,xong_boi FROM vl_giao WHERE abm_id=? ORDER BY id DESC LIMIT 20', (k['id'],))):
        r.append(dict(k='giao', luc=g['created'], ngay=g['created'][:10], ten='Marketing bàn giao', nd=g['ten'], ai=g['boi']))
        if g['tt'] in (1, 2):
            r.append(dict(k='giao', luc=g['xong_luc'] + '~', ngay=g['xong_luc'][:10], ten='Kinh doanh nhận' if g['tt'] == 1 else 'Kinh doanh trả lại: ' + K.TRA[g['ma_tra']], nd=g['ly_do'] or g['ten'], ai=g['xong_boi']))
    for b in rows(db.execute('SELECT b.buoc,b.ngay,b.ly_do,b.boi,h.ma,h.ten FROM vl_buoc b JOIN vl_ch h ON h.id=b.ch_id WHERE b.ch_id IN(SELECT value FROM json_each(?)) ORDER BY b.id DESC LIMIT 60', (ma,))):
        r.append(dict(k='buoc', ngay=b['ngay'], ten=f"{b['ma']} sang {K.BUOC[b['buoc']]}" if b['buoc'] else f"Mở cơ hội {b['ma']}", nd=b['ly_do'] or b['ten'], ai=b['boi']))
    if x.co('kd_tien'):
        for b in rows(db.execute('SELECT b.ban,b.gia,b.tien_te,b.gui_ngay,b.boi,h.ma FROM vl_bg b JOIN vl_ch h ON h.id=b.ch_id WHERE b.tt=3 AND b.ch_id IN(SELECT value FROM json_each(?)) ORDER BY b.id DESC LIMIT 30', (ma,))):
            r.append(dict(k='gia', ngay=b['gui_ngay'], ten=f"Gửi báo giá bản {b['ban']}, {b['ma']}", gia=b['gia'], tien_te=b['tien_te'], nd='', ai=b['boi']))
    bac = {'cham': 0, 'giao': 1, 'buoc': 2, 'gia': 3}  # cùng ngày thì việc của chặng sau nằm trên
    return sorted(r, key=lambda d: (d['ngay'], bac[d['k']], d.pop('luc', '')), reverse=True)[:80]


def _nen(x, k, ch, tb, vai):
    """Việc nên làm tiếp, mỗi dòng kèm căn cứ. Chỉ dựa vào số liệu đã ghi, không đoán."""
    r, mo = [], [h for h in ch if h['buoc'] < K.THANG]
    for h in mo:
        r += [dict(m=c['m'], t=f"{h['ma']}: {c['t'][0].lower()}{c['t'][1:]}", ch_id=h['id']) for c in h['canh'][:2]]
    if (thieu := [t for v, t in C.VAI.items() if v != 'khac' and v not in vai]) and k['hang'] in ('A', 'B'):
        r.append(dict(m='cam', t='Chưa biết ai ở vai ' + ', '.join(t.lower() for t in thieu), nguoi=1))
    for t in tb:
        r += [dict(m='do' if n.startswith('Quá') else 'cam', t=f"{t['ten']}: {n.lower()}{', chào gói bảo trì, phụ tùng' if t['cua_minh'] else ', dịp để chào dịch vụ của mình'}", tb=1) for n in t['nhac']]
    if not mo and k['gd'] < A.THANG and not G.chin(x.db, [k])[k['id']]:
        r.append(dict(m='la', t='Khách đã đủ chín, bàn giao cho kinh doanh được', giao=1))
    if thang := [h for h in ch if h['buoc'] == K.THANG]:
        if not x.db.execute("SELECT 1 FROM vl_yc WHERE bo=0 AND loai='case' AND ch_id IN(SELECT value FROM json_each(?))", (json.dumps([h['id'] for h in thang]),)).fetchone():
            r.append(dict(m='la', t='Đã thắng mà chưa có bài dự án đã làm, nhờ marketing viết', ch_id=thang[0]['id']))
    return sorted(r, key=lambda c: ['do', 'cam', 'la'].index(c['m']))[:8]


def mot(x):
    db, k = x.db, K.lay_khach(x, x.q.get('id'))
    dk, a = K.pv_ch(x)
    ch = D.gan(x, rows(db.execute(f'{D.COT} WHERE h.abm_id=? AND {dk} ORDER BY h.buoc>={K.THANG},h.id DESC', (k['id'], *a))))
    tb = thiet_bi(rows(db.execute('SELECT id,ten,hang,cua_minh,seri,tai,noi,ngay,bao_hanh,chu_ky,bao_tri,chung_chi,ghi_chu,ch_id,updated FROM vl_tb WHERE abm_id=? AND bo=0 ORDER BY cua_minh DESC,ngay DESC,id', (k['id'],))))
    ng = rows(db.execute('SELECT id,ten,chuc,vai,link,qh,ghi_chu FROM dv_abm_nguoi WHERE abm_id=? AND bo=0 ORDER BY id', (k['id'],)))
    ct = one(db.execute('SELECT * FROM vl_ct WHERE abm_id=?', (k['id'],))) or {}
    pk, ak = K.pv_khach(x)
    nhom = rows(db.execute(f'SELECT k.id,k.ten,k.nuoc,k.id=? me FROM dv_abm k LEFT JOIN vl_ct c ON c.abm_id=k.id WHERE {pk} AND k.id<>? AND (k.id=? OR c.me_id=? OR c.me_id=?) ORDER BY me DESC,k.ten LIMIT 40', (ct.get('me_id'), *ak, k['id'], ct.get('me_id'), k['id'], ct.get('me_id')))) if ct.get('me_id') or db.execute('SELECT 1 FROM vl_ct WHERE me_id=?', (k['id'],)).fetchone() else []
    cd = one(db.execute('SELECT ten FROM dv_cd WHERE id=? AND bo=0', (k['cd_id'],)))
    r = {t: k[t] for t in ('id', 'ma', 'ten', 'nuoc', 'thi_truong', 'hang', 'nhom', 'vai', 'nhu_cau', 'tieu_chuan', 'avl', 'avl_chu', 'bang_chung', 'lam_id', 'gd', 'gd_ngay')}
    r |= dict(diem=A.tong_diem(k), chien_dich=(cd or {}).get('ten'), ct=ct, nguoi=ng, ch=ch, tb=tb, nhom_ct=nhom, nen=_nen(x, k, ch, tb, {n['vai'] for n in ng}), dong=_dong(x, k, ch), sua=K.sua_khach(x, k), giao=G.duoc_giao(x, k),
              cho=bool(db.execute('SELECT 1 FROM vl_giao WHERE abm_id=? AND tt=0', (k['id'],)).fetchone()), thieu=[G.CHIN[t] for t in G.chin(db, [k])[k['id']]], abm=x.co('chien-dich'))
    if x.co('kd_tien'):
        mo, thang = [h for h in ch if h['buoc'] < K.THANG], [h for h in ch if h['buoc'] == K.THANG]
        r['tien'] = {t: dict(vnd=sum(h['vnd'] or 0 for h in ds_), chua=sum(h['vnd'] is None for h in ds_)) for t, ds_ in (('mo', mo), ('thang', thang))}
    return r
