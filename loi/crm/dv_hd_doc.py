"""Các câu đọc của màn Hợp đồng: cây hợp đồng, điều khoản đang hiệu lực, bảng cam kết từng kỳ, đợt thanh toán. Gọi từ api_dv_hd.py."""
from . import dich_vu, dv_chia_lai, dv_cong, dv_hd as D, dv_hd_ky as K, dv_ht as H, dv_loc_ky, dv_mkt as M, dv_tep, dv_thu, dv_vuot
from .core import Loi, bo_dau, chuoi, cong_ngay, doc_int, hom_nay, one, rows

KY_XEM = 13  # số kỳ hiện trong ngăn chi tiết của một điều khoản
LOC = ('sap', 'thieu', 'cho_nt', 'vuot', 'khong_giu', 'chua_viec')


def _cat(ds, q, macdinh=20):
    moi, trang = M.trang(q, macdinh)
    return {'ds': ds[(trang - 1) * moi:trang * moi], 'tong': len(ds), 'trang': trang, 'moi': moi}


def _hop(x, h, nay, cha_tt=None):
    h['cha_tt'] = cha_tt
    h['con'], h['con_het'], h['nhac'] = D.con_ngay(h, nay)
    h.pop('bo', None), h.pop('cha_tt')
    if not x.co('hd_tien'):
        h.pop('tien', None)
    return h


def _co(q, *chu):
    return not q or any(bo_dau(q) in bo_dau(c) for c in chu)


def ds(x):
    q, nay, loc = x.q, hom_nay(), x.q.get('loc') or ''
    if loc not in ('', 'hl', 'sap', 'nhap', 'het'):
        raise Loi('Bộ lọc không hợp lệ')
    tat = rows(x.db.execute('SELECT h.id,h.loai,h.cha_id,h.so,h.ten,h.ky,h.tu,h.den,h.bao_truoc,h.tt,h.tien,h.link,h.lam_id,h.chia,h.updated,(SELECT COUNT(*) FROM dv_dk d WHERE d.hd_id=h.id AND d.bo=0) dk FROM dv_hd h WHERE h.bo=0 ORDER BY h.tt=3,h.tt=0,h.tu DESC,h.id DESC LIMIT ?', (D.TOI_DA,)))
    goc = {h['id']: h['tt'] for h in tat}
    tat = [_hop(x, h, nay, goc.get(h['cha_id'])) for h in tat]
    khop = {'': lambda h: True, 'hl': lambda h: h['tt'] == K.HIEU_LUC, 'sap': lambda h: h['nhac'] is not None, 'nhap': lambda h: h['tt'] == K.NHAP, 'het': lambda h: h['tt'] in (K.DUNG, K.HET)}
    t, cay = chuoi(q.get('q'), 80), {}
    for h in tat:
        cay.setdefault(h['cha_id'], []).append(h)
    ra = []
    for g in cay.get(None, []):
        g['con_ds'] = sorted(cay.get(g['id'], []), key=lambda h: (h['tt'] == K.HET, h['tt'] == K.NHAP, h['tu'], h['id']))
        if any(khop[loc](h) and _co(t, h['ten'], h['so']) for h in (g, *g['con_ds'])):
            ra.append(g)
    return _cat(ra, q) | {'so': {k: sum(map(f, tat)) for k, f in khop.items()}, 'mu': D.diem_mu(x.db, x.co('hd_tien'))}


def mot(x):
    db, nay = x.db, hom_nay()
    dau = dv_chia_lai.dau_ban(db, 'hd', doc_int(x.q.get('id'), 'Mã'))
    h = M.lay(db, 'hd', x.q.get('id'))
    h = _hop(x, h, nay, (one(db.execute('SELECT tt FROM dv_hd WHERE id=? AND bo=0', (h['cha_id'],))) or {}).get('tt'))
    ho = rows(db.execute('SELECT id,loai,so,ten,tt,tu,cha_id FROM dv_hd WHERE bo=0 AND (cha_id=? OR id=?) ORDER BY tu,id LIMIT 200', (h['id'], h['cha_id'])))
    _, theo = K.nap(db)
    h['dk'] = rows(db.execute('SELECT d.id,d.so,d.ten,d.nhom,d.ben,d.lam_id,d.dt_id,t.ten dt_ten,d.chu_ky,d.han,d.sl,d.don_vi,d.thay_id,d.chia,g.ten thay_ten,g.so thay_so FROM dv_dk d LEFT JOIN dv_dt t ON t.id=d.dt_id LEFT JOIN dv_dk g ON g.id=d.thay_id WHERE d.hd_id=? AND d.bo=0 ORDER BY d.thu_tu,d.id LIMIT ?', (h['id'], D.TOI_DA)))
    for d in h['dk']:
        d['hl'], d['bi_thay'] = bool(theo.get(d['id'], {}).get('hl')), bool(theo.get(d['id'], {}).get('thay_boi'))
    h['cha'], h['con_ds'], h['lich_su'] = next((c for c in ho if c['id'] == h['cha_id']), None), [c for c in ho if c['cha_id'] == h['id']], M.ds_nk(db, 'hd', h['id'])
    theo_goc = {tt: K.phu_luc_theo(db, h, tt) for tt in (K.NHAP, K.DUNG, K.HET)}
    h['pl_theo'], h['pl_ma'] = ({tt: [c[k] for c in ds] for tt, ds in theo_goc.items()} for k in ('ten', 'id'))
    if x.co('hd_tien'):
        h['dot'] = rows(db.execute('SELECT id,ten,tien,han,can,xong,updated FROM dv_dot WHERE hd_id=? AND bo=0 ORDER BY han=\'\',han,id LIMIT 100', (h['id'],)))
    h['gia_han'] = dv_vuot.gia_han(db, h) if h['loai'] == 'hd' and h['con_het'] is not None and h['con_het'] <= D.GIA_HAN else None
    if h['loai'] == 'pl':
        thay = {d['thay_id'] for d in h['dk']}
        h['ra'] = {'luc': next((n['luc'] for n in h['lich_su'] if n['viec'] == D.DA_RA), ''), 'ds': [_gon(d) | {'thay': d['id'] in thay} for d in theo.values() if d['goc_id'] == h['cha_id'] and d['hd_id'] != h['id'] and (d['hl'] or d['id'] in thay)]}
    h['tep'] = dv_tep.cua_hd(x, h['id'])
    return h | _chia_lai(db, 'hd', h) | {'dau_ban': dau, 'ghi_dk': x.co('hd_sua') and h['tt'] != K.HET}


def _chia_lai(db, loai, r):
    """Đang chia cho khách thì kèm khach_thay [cột khách thấy, sửa vào là về nội bộ] và ai_chia [mã người chia lại được], để màn báo trước khi lưu."""
    return {'khach_thay': dv_cong.khach_thay(db, loai, r), 'ai_chia': sorted(dich_vu.nguoi_duyet(db, 'dt_moi') & dich_vu.nguoi_duyet(db, 'hd_tien' if loai == 'hd' else 'hop-dong'))} if r['chia'] else {}


def _gon(d):
    return {k: d[k] for k in ('id', 'hd_id', 'so', 'ten', 'nhom', 'ben', 'lam_id', 'dt_id', 'dt_ten', 'chu_ky', 'han', 'sl', 'don_vi', 'chia', 'thay_id', 'hd_so', 'hd_ten', 'hd_loai', 'updated')}


def chon(x):
    return {'hd': rows(x.db.execute('SELECT id,loai,cha_id,so,ten,tt FROM dv_hd WHERE bo=0 AND tt<3 ORDER BY loai,id LIMIT ?', (D.TOI_DA,))), 'dt': H.ds_dt(x.db)}


def _loc_dk(x, ds):
    """Lọc theo ô tìm, bên, nhóm, hợp đồng gốc. Chưa gồm bộ lọc tình trạng."""
    q = x.q
    ben, nhom, hd, t = q.get('ben') or '', q.get('nhom') or '', doc_int(q.get('hd_id'), 'Hợp đồng'), chuoi(q.get('q'), 80)
    if ben:
        M.doc_chon(ben, K.BEN, 'Bên làm')
    if nhom:
        M.doc_chon(nhom, K.NHOM, 'Nhóm điều khoản')
    return [d for d in ds if (not ben or d['ben'] in (ben, 'hai')) and (not nhom or d['nhom'] == nhom) and (not hd or hd in (d['goc_id'], d['hd_id'])) and _co(t, d['ten'], d['so'], d['nd'])]


def _tinh_trang(db, ds, theo):
    """{mã bộ lọc: hàm thử một điều khoản}. Số trên ô và danh sách sau khi bấm cùng đọc từ đây nên luôn khớp nhau."""
    viec = {i for (i,) in db.execute('SELECT DISTINCT dk_id FROM dv_hm WHERE bo=0 AND dk_id IS NOT NULL')}
    return {'sap': lambda d: d['sap'], 'thieu': lambda d: d['thieu'] + d['chua_ghi'] > 0, 'cho_nt': lambda d: d['cho_nt'] > 0, 'vuot': lambda d: d['vuot'] > 0, 'khong_giu': lambda d: K.cam_ket(d) and K.thieu_nguoi(d),
            'chua_viec': lambda d: d['nhom'] == 'pham_vi' and d['ben'] != 'khach' and not viec & {c['id'] for c in K.chuoi_ban(d, theo, True)}}


def ds_dk(x):
    tat, theo, _ = K.tat(x.db)
    ky, ds = dv_loc_ky.doc(x.q), _loc_dk(x, tat)
    if ky:  # ?tg=: theo hạn của điều khoản
        ds = [d for d in ds if ky[0] <= d['han'] <= ky[1]]
    thu, loc = _tinh_trang(x.db, tat, theo), x.q.get('loc') or ''
    if loc and loc not in LOC:
        raise Loi('Bộ lọc không hợp lệ')
    so = {k: sum(map(f, ds)) for k, f in thu.items()} | {'tat_ca': len(ds)}
    kq = _cat([d for d in ds if not loc or thu[loc](d)], x.q)
    kq['ds'] = [_gon(d) | {k: d[k] for k in ('o_nay', 'thieu', 'chua_ghi', 'cho_nt', 'vuot', 'lau', 'sap')} | {'ghi': K.duoc_ghi(x, d)} for d in kq['ds']]
    return kq | {'so': so, 'co': bool(tat)}


def mot_dk(x):
    """Một điều khoản: các bản cũ, từng kỳ, cả thời hạn hợp đồng, hạng mục đang gắn."""
    db, nay = x.db, hom_nay()
    dau = dv_chia_lai.dau_ban(db, 'dk', doc_int(x.q.get('id'), 'Mã'))
    r = M.lay(db, 'dk', x.q.get('id'))
    r.pop('bo')
    h = one(db.execute('SELECT id,loai,so,ten,tt,tu,den,cha_id FROM dv_hd WHERE id=?', (r['hd_id'],)))
    _, theo = K.nap(db)
    d = theo.get(r['id'])
    kq = r | _chia_lai(db, 'dk', r) | {'dau_ban': dau, 'hd': h, 'dt_ten': (one(db.execute('SELECT ten FROM dv_dt WHERE id=?', (r['dt_id'],))) or {}).get('ten'), 'hl': bool(d and d['hl']), 'moi': None, 'cu': [], 'ky': [], 'ca_hd': None, 'cam_ket': K.cam_ket(r), 'sua': x.co('hd_sua') and h['tt'] != K.HET,
              'ghi': False, 'lich_su': M.ds_nk(db, 'dk', r['id'])}
    ma = [r['id']]
    if d:
        het = K.chuoi_ban(d, theo, True)
        ma, kq['cu'], kq['moi'] = [c['id'] for c in het], [_gon(c) | {'nd': c['nd'], 'bd': c['bd']} for c in het[1:]], d['thay_boi'] and _gon(theo[d['thay_boi']])
        if K.cam_ket(d) and K.la_dau(d, theo):
            ch, kq['ghi'] = K.chuoi_ban(d, theo), K.duoc_ghi(x, d)
            ghi = K.so_da_ghi(db, [c['id'] for c in ch])
            toi = d['kt'] if d['kt'] and d['chu_ky'] else nay
            o = [v for ky in K.cac_ky(d['chu_ky'], ch[-1]['bd'], max(toi, nay)) if (v := K.lay_o(ch, ky, ghi, nay))]
            kq['ky'] = [v | {'ten': H.ten_ky(v['ky'])} for v in o if v['a'] <= nay or v['luc']][::-1][:KY_XEM]
            if d['kt'] and len(o) > 1 and d['kt'] >= nay and len(o) < K.TOI_DA_KY and all(v['cam'] is not None for v in o):  # đủ mọi kỳ mới so cả hợp đồng, thiếu thì không ước
                cam, giao, (a, b) = sum(v['cam'] for v in o), sum(v['giao'] or 0 for v in o), (ch[-1]['bd'], d['kt'])
                kq['ca_hd'] = {'cam': cam, 'giao': giao, 'nhan': sum(v['nhan'] or 0 for v in o), 'dung': round(giao / cam * 100) if cam else None, 'tg': round(((K._d(nay) - K._d(a)).days + 1) / ((K._d(b) - K._d(a)).days + 1) * 100), 'tu': a, 'den': b}
    dk = f"bo=0 AND dk_id IN({','.join('?' * len(ma))})"
    kq['hm'] = one(db.execute(f'SELECT COUNT(*) so,COALESCE(SUM(tt=3),0) xong FROM dv_hm WHERE {dk}', ma)) | {'ds': rows(db.execute(f'SELECT id,ten,tt,lam_id,lam_ngoai,han,xong_luc FROM dv_hm WHERE {dk} ORDER BY tt=3,han=\'\',han,id LIMIT 50', ma))}
    dem = {}
    for (luc,) in db.execute(f'SELECT xong_luc FROM dv_hm WHERE {dk} AND tt=3 AND xong_luc<>\'\' LIMIT 5000', ma) if r['chu_ky'] else ():
        ky = H.ma_ky(r['chu_ky'], luc[:10])
        dem[ky] = dem.get(ky, 0) + 1
    for v in kq['ky']:  # gợi ý để đối chiếu khi ghi số, không tự điền
        v['hm_xong'] = dem.get(v['ky'], 0) if r['chu_ky'] else kq['hm']['xong']
    return kq


def bang_ky(x):
    """Bảng cam kết nhân kỳ. Một lần chỉ xem một loại chu kỳ, các kỳ liền nhau."""
    nay, tat = hom_nay(), K.tat(x.db, True)
    ds, theo, ghi = _loc_dk(x, [d for d in tat[0] if K.cam_ket(d)]), tat[1], tat[2]
    loai = {k: sum(d['chu_ky'] == k for d in ds) for k in H.CHU_KY}
    ck, lui, loc = x.q.get('chu_ky') or 'tu', doc_int(x.q.get('lui'), 'Số kỳ lùi', 0, 200), x.q.get('loc') or ''
    if loc and loc not in LOC:
        raise Loi('Bộ lọc không hợp lệ')
    thu = _tinh_trang(x.db, ds, theo)
    if ck == 'tu':  # chưa chọn chu kỳ: mở chu kỳ đang có mục cần xem
        co = {d['chu_ky'] for d in ds if not loc or thu[loc](d)}
        ck = next((k for k in ('thang', 'quy', 'tuan', 'nam', '') if k in co), 'thang')
    ck = '' if ck == 'mot' else M.doc_chon(ck, H.CHU_KY, 'Chu kỳ')
    ds = [d for d in ds if d['chu_ky'] == ck]
    so = {k: sum(map(thu[k], ds)) for k in ('thieu', 'cho_nt', 'vuot', 'sap')} | {'tat_ca': len(ds)}
    cot = _cot(ck, lui, nay)
    o = {}
    for d in (hien := [d for d in ds if not loc or thu[loc](d)]):
        ch = K.chuoi_ban(d, theo)
        o[d['id']] = [K.lay_o(ch, c['ky'], ghi, nay) for c in cot]
    for i, c in enumerate(cot):
        c['thieu'] = sum(bool(v[i]) and v[i]['tt'] in ('thieu', 'chua_ghi') for v in o.values())
    kq = _cat(hien, x.q)
    kq['ds'] = [_gon(d) | {'o': o[d['id']], 'ghi': K.duoc_ghi(x, d), 'hl': d['hl']} for d in kq['ds']]
    return kq | {'cot': cot, 'chu_ky': ck or 'mot', 'loai': {k or 'mot': n for k, n in loai.items() if n}, 'so': so, 'lui': lui, 'co': bool(tat[0])}


def _cot(ck, lui, nay):
    """Các cột kỳ: từ kỳ cũ tới một kỳ sau kỳ này, để chốt trước khối lượng tháng tới."""
    if not ck:
        return [{'ky': 'mot', 'ten': 'Một lần', 'nay': True}]
    ky = [H.ma_ky(ck, cong_ngay(H.khoang(H.ma_ky(ck, nay))[1], 1))]
    while len(ky) < K.SO_COT[ck] + lui:
        ky.append(H.ma_ky(ck, cong_ngay(H.khoang(ky[-1])[0], -1)))
    return [{'ky': k, 'ten': H.ten_ky(k), 'nay': k == H.ma_ky(ck, nay)} for k in ky[lui:][::-1]]


def ky_mot(x):
    d, o = K.tim(x.db, x.q.get('id'), x.q.get('ky'))
    return _gon(d) | {'o': o, 'ten_ky': H.ten_ky(o['ky']), 'ghi': K.duoc_ghi(x, d), 'chot': x.co('hd_sua'), 'dt': H.ds_dt(x.db)}


def ds_dot(x):
    q, nay, loc, hd = x.q, hom_nay(), x.q.get('loc') or '', doc_int(x.q.get('hd_id'), 'Hợp đồng')
    KHOA = {'mo': "d.xong=''", 'qua': dv_thu.QUA, 'sap': "d.xong='' AND d.han>=:nay AND d.han<=:sap", 'xong': "d.xong<>''", 'chua_nhac': dv_thu.CHUA_NHAC}
    KHOA = {'': '1', 'nhap': 'h.tt=0'} | {k: f'h.tt>0 AND {dk}' for k, dk in KHOA.items()}  # bản nháp chưa phải nợ, như chuông: đứng mục riêng, không cộng vào ô nào khác
    M.doc_chon(loc, KHOA, 'Bộ lọc')
    tu, a = 'FROM dv_dot d JOIN dv_hd h ON h.id=d.hd_id AND h.bo=0 WHERE d.bo=0 AND (:hd=0 OR h.id=:hd)', dict(nay=nay, sap=cong_ngay(nay, D.MUC_NHAC[1]), hd=hd)
    if ky := dv_loc_ky.doc(q):  # ?tg=: theo hạn thanh toán
        tu, a = tu + ' AND d.han>=:k1 AND d.han<=:k2', a | dict(k1=ky[0], k2=ky[1])
    so = one(x.db.execute('SELECT ' + ','.join(f'COALESCE(SUM({dk}),0) so_{k or "tat_ca"},COALESCE(SUM(CASE WHEN {dk} THEN d.tien END),0) tien_{k or "tat_ca"},COALESCE(SUM({dk} AND d.tien IS NULL),0) trong_{k or "tat_ca"}' for k, dk in KHOA.items()) + f',COALESCE(SUM(d.tien IS NULL),0) chua_nhap {tu}', a))
    moi, trang = M.trang(q)
    d = rows(x.db.execute(f"SELECT d.id,d.hd_id,d.ten,d.tien,d.han,d.can,d.xong,d.updated,h.ten hd_ten,h.so hd_so,h.loai hd_loai,h.tt hd_tt,COALESCE(h.cha_id,h.id) goc_id {tu} AND {KHOA[loc]} ORDER BY d.xong<>'',d.han='',d.han,d.id LIMIT :moi OFFSET :bo", a | dict(moi=moi, bo=(trang - 1) * moi)))
    cho = {}
    for k in K.tat(x.db)[0] if any(not r['xong'] for r in d) else ():
        if k['ben'] != 'khach':
            cho[k['goc_id']] = cho.get(k['goc_id'], 0) + k['cho_nt'] + k['thieu'] + k['chua_ghi']
    for r in d:  # số kỳ của cả cây hợp đồng còn chưa nghiệm thu xong, khách dễ dựa vào đó để giữ tiền
        r['cho_nt'] = 0 if r['xong'] else cho.get(r.pop('goc_id'), 0)
        r['tre'] = r['hd_tt'] > 0 and not r['xong'] and bool(r['han']) and r['han'] < nay
    dv_thu.them(x.db, d, nay)
    return {'ds': d, 'tong': so[f'so_{loc or "tat_ca"}'], 'trang': trang, 'moi': moi, 'so': so, 'sua': x.co('hd_sua')}
