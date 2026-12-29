"""Các câu đọc của Khách mục tiêu: danh sách, theo giai đoạn, theo thị trường, phễu, một khách. Gọi từ api_dv_abm.py."""
import json

from . import dv_abm as A, dv_abm_cham as C, dv_abm_tra as T, dv_ben_khach as bk, dv_cd_doc, dv_loc_ky, dv_mkt as M
from .core import Loi, bo_dau, chuoi, cong_ngay, doc_int, hom_nay, one, rows

COT = f"""SELECT k.id,k.ma,k.ten,k.nuoc,k.thi_truong,k.hang,k.nhom,k.vai,k.avl,k.avl_chu,k.lam_id,k.dt_chu,k.gd,k.gd_ngay,k.ly_do,{','.join('k.d_' + t for t in A.TIEU_CHI)},substr(k.created,1,10) tao,k.updated,(SELECT ten FROM dv_dt WHERE id=k.dt_id) dt_ten FROM dv_abm k"""
XEP = " ORDER BY k.gd>=5, k.hang='', k.hang, k.ma, k.id"
MOI_COT, NHOM, CA_TRANG, LAU = 20, 60, 200, 30  # một cột, số nhóm thị trường, số khách gửi kèm lần đầu, số ngày coi là lâu chưa chạm
MO = f'k.gd<{A.THANG}'
_CUOI = '(SELECT MAX(c.ngay) FROM dv_abm_cham c WHERE c.abm_id=k.id AND c.bo=0 AND c.kh=0)'
_HAN = "CASE WHEN c.den<>'' THEN c.den ELSE c.ngay END"
_QUA = f"(c.kh=1 AND {_HAN}<? OR c.kh=0 AND c.tiep<>'' AND c.tiep_xong=0 AND c.tiep_ngay<?)"


def _o():
    """{ô: (điều kiện, tham số)} của các ô số đầu màn."""
    nay = hom_nay()
    return {'': ('1', []), 'dang': ('k.gd IN(1,2)', []), 'bao_gia': ('k.gd IN(3,4)', []), 'qua': (f'{MO} AND EXISTS(SELECT 1 FROM dv_abm_cham c WHERE c.abm_id=k.id AND c.bo=0 AND {_QUA})', [nay, nay]),
            'lau': (f'{MO} AND COALESCE({_CUOI},substr(k.created,1,10))<?', [cong_ngay(nay, -LAU)]),
            'thieu': (f"{MO} AND k.hang IN('A','B') AND (SELECT COUNT(DISTINCT n.vai) FROM dv_abm_nguoi n WHERE n.abm_id=k.id AND n.bo=0)<{C.DU_VAI}", []), 'chua': (f'{MO} AND k.lam_id IS NULL', [])}


def _dk(x):
    """Bộ lọc chung của mọi cách xem. '-' là chưa ghi."""
    q, (dk, a) = x.q, A.pham_vi(x)
    if t := chuoi(q.get('q'), 80):
        dk += f" AND ({' OR '.join(f'instr(bo_dau(k.{c}),bo_dau(?))>0' for c in ('ten', 'ma', 'nuoc', 'nhu_cau', 'tieu_chuan'))})"
        a += [t] * 5
    for cot, ds in (('hang', A.HANG), ('avl', A.AVL)):
        if v := q.get(cot):
            dk += f' AND k.{cot}=?'
            a.append('' if v == '-' else M.doc_chon(v, ds, A.TEN[cot]))
    for cot, ngan in (('thi_truong', ' & '), ('nhom', ', ')):  # một ô có thể ghi nhiều giá trị
        if v := chuoi(q.get(cot), 160):
            dk += f" AND k.{cot}=''" if v == '-' else f" AND instr('{ngan}'||bo_dau(k.{cot})||'{ngan}','{ngan}'||bo_dau(?)||'{ngan}')>0"
            a += [] if v == '-' else [v]
    if q.get('gd'):
        dk += ' AND k.gd=?'
        a.append(doc_int(q['gd'], 'Giai đoạn', 0, len(A.GD) - 1))
    if v := q.get('ai'):
        dk += ' AND k.lam_id IS NULL' if v == '-' else ' AND k.lam_id=?'
        a += [] if v == '-' else [x.user['id'] if v == 'toi' else doc_int(v, 'Người phụ trách')]
    return dk, a


def _so(x, dk, a):
    o = {k or 'tong': v for k, v in _o().items()}
    return one(x.db.execute(f"SELECT {','.join(f'COALESCE(SUM({c}),0) {k}' for k, (c, _) in o.items())} FROM dv_abm k WHERE {dk}", [t for _, p in o.values() for t in p] + a))


def _them(x, ds):
    """Ghép điểm, số vai, lần chạm cuối, việc sắp tới cho cả lô bằng ba câu hỏi."""
    ma, nay, uid, ql = json.dumps([k['id'] for k in ds]), hom_nay(), x.user['id'], x.co('ghi') and x.co('hm_giao')
    nguoi = {r[0]: (r[1], r[2]) for r in x.db.execute('SELECT abm_id,COUNT(*),COUNT(DISTINCT vai) FROM dv_abm_nguoi WHERE bo=0 AND abm_id IN(SELECT value FROM json_each(?)) GROUP BY 1', (ma,))}
    cuoi = dict(x.db.execute('SELECT abm_id,MAX(ngay) FROM dv_abm_cham WHERE bo=0 AND kh=0 AND abm_id IN(SELECT value FROM json_each(?)) GROUP BY 1', (ma,)).fetchall())
    tiep = {}
    for r in rows(x.db.execute(f"SELECT c.abm_id,CASE WHEN c.kh=1 THEN {_HAN} ELSE c.tiep_ngay END ngay,CASE WHEN c.kh=1 THEN c.nd ELSE c.tiep END nd,CASE WHEN c.kh=1 THEN c.lam_id ELSE c.tiep_lam_id END lam_id FROM dv_abm_cham c WHERE c.bo=0 AND (c.kh=1 OR c.tiep<>'' AND c.tiep_xong=0) AND c.abm_id IN(SELECT value FROM json_each(?)) ORDER BY 2,c.id", (ma,))):
        tiep.setdefault(r.pop('abm_id'), r | {'nd': r['nd'][:160], 'qua': r['ngay'] < nay})
    for k in ds:
        mo = k['gd'] < A.THANG
        k['diem'] = A.tong_diem(k)
        for t in A.TIEU_CHI:
            k.pop('d_' + t)
        k['so_nguoi'], k['so_vai'] = nguoi.get(k['id'], (0, 0))
        k['thieu'] = mo and k['hang'] in ('A', 'B') and k['so_vai'] < C.DU_VAI
        k['cham_cuoi'], k['tiep'] = cuoi.get(k['id'], ''), tiep.get(k['id']) if mo else None
        k['lau'] = mo and (k['cham_cuoi'] or k['tao']) < cong_ngay(nay, -LAU)
        k['sua'] = ql or x.co('ghi') and k['lam_id'] == uid
    return ds


def ds(x):
    """→ {ds, tong, trang, moi, so {tong, dang, bao_gia, qua, lau, thieu, chua}}. ?tt= lọc theo ô số."""
    (dk, a), o = _dk(x), _o()
    so, tt = _so(x, dk, a), x.q.get('tt') or ''
    if tt not in o:
        raise Loi('Ô lọc không hợp lệ')
    dk, a = f'{dk} AND {o[tt][0]}', a + o[tt][1]
    moi, trang = M.trang(x.q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_abm k WHERE {dk}', a).fetchone()[0]
    return {'ds': _them(x, rows(x.db.execute(f'{COT} WHERE {dk}{XEP} LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi)))), 'tong': n, 'trang': trang, 'moi': moi, 'so': so}


def bang(x):
    """Mỗi giai đoạn một cột, mỗi cột 20 khách. ?cot=&tu= lấy tiếp một cột."""
    (dk, a), cot, kq = _dk(x), x.q.get('cot'), {}
    so = dict(x.db.execute(f'SELECT k.gd,COUNT(*) FROM dv_abm k WHERE {dk} GROUP BY 1', a).fetchall())
    tu = doc_int(x.q.get('tu') or 0, 'Dòng', 0, 10**5) if cot else 0
    cac = [i for i in range(len(A.GD)) if cot in (None, '', str(i))]
    if not cac:
        raise Loi('Cột không hợp lệ')
    r = rows(x.db.execute(f'SELECT * FROM({COT.replace("SELECT k.id", "SELECT ROW_NUMBER() OVER(PARTITION BY k.gd" + XEP + ") stt,k.id", 1)} WHERE {dk} AND k.gd IN(SELECT value FROM json_each(?))) WHERE stt>? AND stt<=? ORDER BY gd,stt', (*a, json.dumps(cac), tu, tu + MOI_COT)))
    for k in _them(x, r):
        kq.setdefault(k['gd'], []).append(k)
    return {'cot': {str(i): {'so': so.get(i, 0), 'ds': kq.get(i, [])} for i in cac}, 'so': _so(x, dk, a)}


def theo_tt(x):
    """Gom theo cụm thị trường đúng như đã ghi → {gom [{khoa, ten, tong, a, bao_gia, thang, ds}], con, so}. ?cum=&tu= lấy tiếp một cụm."""
    (dk, a), tu, gom, con_cho = _dk(x), doc_int(x.q.get('tu') or 0, 'Dòng', 0, 10**5), {}, CA_TRANG
    so = _so(x, dk, a)
    for i, t, hang, gd in x.db.execute(f'SELECT k.id,k.thi_truong,k.hang,k.gd FROM dv_abm k WHERE {dk}{XEP}', a):
        g = gom.setdefault(bo_dau(t) or '-', dict(ten=t, tong=0, a=0, bao_gia=0, thang=0, ma=[]))
        g['tong'], g['a'], g['bao_gia'], g['thang'] = g['tong'] + 1, g['a'] + (hang == 'A'), g['bao_gia'] + (gd in (3, 4)), g['thang'] + (gd == A.THANG)
        g['ma'].append(i)
    cac, lay = [k for k in sorted(gom, key=lambda k: (k == '-', -gom[k]['tong'], k)) if x.q.get('cum') in (None, '', k)], []
    for k in cac[:NHOM]:
        gom[k]['ma'] = gom[k]['ma'][tu:tu + min(MOI_COT, con_cho)]
        con_cho -= len(gom[k]['ma'])
        lay += gom[k]['ma']
    d = {k['id']: k for k in _them(x, rows(x.db.execute(f'{COT} WHERE k.id IN(SELECT value FROM json_each(?))', (json.dumps(lay),))))}
    return {'gom': [{'khoa': k, **{t: v for t, v in gom[k].items() if t != 'ma'}, 'ds': [d[i] for i in gom[k]['ma']]} for k in cac[:NHOM]], 'con': max(0, len(cac) - NHOM), 'so': so}


def pheu(x):
    """Đếm khách, mỗi khách một lần ở mỗi mốc, theo việc xảy ra trong kỳ ?tg=. → {ds [{khoa, ten, so}], tong, so}"""
    (dk, a), kq = _dk(x), []
    cham = 'EXISTS(SELECT 1 FROM dv_abm_cham c WHERE c.abm_id=k.id AND c.bo=0 AND c.kh=0{them}{ky})'
    MOC = [('nguoi', 'Có người quyết định', 'EXISTS(SELECT 1 FROM dv_abm_nguoi n WHERE n.abm_id=k.id AND n.bo=0{ky})', 'n.created'), ('cham', 'Đã chạm', cham.replace('{them}', ''), 'c.ngay'), ('phan_hoi', 'Có phản hồi', cham.replace('{them}', " AND c.phan_hoi<>''"), 'c.ngay'),
           ('hop', 'Đã họp', cham.replace('{them}', " AND c.kenh IN('gap','hop')"), 'c.ngay'), ('bao_gia', 'Có báo giá', 'EXISTS(SELECT 1 FROM (SELECT MIN(g.ngay) ngay FROM dv_abm_gd g WHERE g.abm_id=k.id AND g.gd IN(3,4,5)) m WHERE m.ngay IS NOT NULL{ky})', 'm.ngay'),
           ('thang', 'Thắng', 'k.gd=5{ky}', 'k.gd_ngay')]
    ts = []
    for khoa, _, cau, cot in MOC:
        ky, p = dv_loc_ky.loc(x.q, cot)
        kq.append(f"COALESCE(SUM({cau.replace('{ky}', ky)}),0) {khoa}")
        ts += p
    r = one(x.db.execute(f"SELECT COUNT(*) tong,{','.join(kq)} FROM dv_abm k WHERE {dk}", ts + a))
    return {'ds': [{'khoa': k, 'ten': t, 'so': r[k]} for k, t, _, _ in MOC], 'tong': r['tong'], 'so': _so(x, dk, a)}


def mot(x):
    """Một khách kèm hội đồng, thông điệp đúng vai, dòng tiếp cận, các giai đoạn đã qua, lịch sử."""
    db, k, nay = x.db, A.lay(x, x.q.get('id')), hom_nay()
    k['diem_phan'] = {t: k['d_' + t] for t in A.TIEU_CHI}
    k['tao'] = k['created'][:10]
    _them(x, [k])
    k['nguoi'] = rows(db.execute('SELECT id,ten,chuc,vai,link,qh,ghi_chu FROM dv_abm_nguoi WHERE abm_id=? AND bo=0 ORDER BY id', (k['id'],)))
    k['cham'] = rows(db.execute(f"SELECT c.id,c.kh,c.ngay,c.den,c.kenh,c.nguoi_id,c.voi,c.nd,c.link,c.phan_hoi,c.lam_id,c.tiep,c.tiep_ngay,c.tiep_lam_id,c.tiep_xong,c.chuoi,c.updated,(SELECT ten FROM dv_abm_nguoi WHERE id=c.nguoi_id) nguoi FROM dv_abm_cham c WHERE c.abm_id=? AND c.bo=0 ORDER BY c.kh DESC,CASE WHEN c.kh=1 THEN {_HAN} END,c.ngay DESC,c.id DESC LIMIT 200", (k['id'],)))
    for c in k['cham']:
        c['qua'] = k['gd'] < A.THANG and bool(c['kh'] and (c['den'] or c['ngay']) < nay or not c['kh'] and c['tiep'] and not c['tiep_xong'] and c['tiep_ngay'] < nay)
        c['nut'] = C.cham_duoc(x, k, c)
    gd = rows(db.execute('SELECT gd,ngay,ly_do,boi FROM dv_abm_gd WHERE abm_id=? ORDER BY id', (k['id'],)))
    for g, sau in zip(gd, [*(s['ngay'] for s in gd[1:]), None]):
        g['ngay_o'] = _cach(g['ngay'], sau or nay)
    for ten, bang, cot in (('dt_ten', 'dv_dt', 'dt_id'), ('cd_ten', 'dv_cd', 'cd_id')):
        k[ten] = (one(db.execute(f'SELECT ten FROM {bang} WHERE id=?', (k[cot],))) or {}).get('ten')
    k.pop('bo')
    return k | {'gd_ls': gd, 'thong_diep': T.theo_vai(db, {n['vai'] for n in k['nguoi']}), 'lich_su': M.ds_nk(db, 'abm', k['id'])}


def _cach(a, b):
    import datetime as dt
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def khai(x):
    """Danh mục cho màn, kèm các thị trường, nhóm sản phẩm đang dùng trong phần người này thấy."""
    dk, a = A.pham_vi(x)
    dung = {'thi_truong': {}, 'nhom': {}}
    for cot, ngan in (('thi_truong', ' & '), ('nhom', ', ')):
        for t, n in x.db.execute(f"SELECT k.{cot},COUNT(*) FROM dv_abm k WHERE {dk} AND k.{cot}<>'' GROUP BY 1 ORDER BY 2 DESC,1", a):
            for p in t.split(ngan):
                g = dung[cot].setdefault(bo_dau(p), dict(ten=p, so=0))
                g['so'] += n
    ql = x.co('hm_giao') and x.co('ghi')
    return {'gd': A.GD, 'hang': A.HANG, 'avl': A.AVL, 'vai': C.VAI, 'qh': C.QH, 'kenh': C.KENH, 'phan_hoi': C.PHAN_HOI, 'tieu_chi': [dict(ma=k, ten=t, cao=c) for k, (t, c) in A.TIEU_CHI.items()], 'cot_td': T.COT['td'], 'cot_tc': T.COT['tc'],
            **{c: sorted(v.values(), key=lambda g: bo_dau(g['ten']))[:200] for c, v in dung.items()}, 'dt': bk.chon(x) if ql else [], 'cd': dv_cd_doc.chon(x)['ds'] if ql else []}
