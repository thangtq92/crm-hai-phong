"""Cây mục tiêu: năm, quý, dự án hoặc phòng, người, việc. Cả đường xuống lẫn đường lên, phần chia con so với cha, và những điều cần xử lý.
Tổng phần con chỉ hiện khi người xem thấy đủ mọi con số trong đó: thấy tổng mà thiếu một phần là suy ra được phần bị giấu."""
from . import giao_viec, mt_duyet, mt_luu, mt_nhip, mt_ra, mt_so, mt_soi, nen
from . import muc_tieu as T
from . import ns_nen as N
from .nen import route, rows

TEN_CON = {'cty': 'các quý', 'da': 'dự án', 'ph': 'phòng', 'ng': 'từng người'}


def chia(goc, u):
    """{id kết quả cha: [{cap, ten, dv, dich, so, tong, thieu, an}]}. Mỗi cách chia một dòng, không cộng lẫn phần của dự án với phần của phòng vì hai cách cùng nói về một số tiền."""
    cha, thay = {k['id']: k for k in goc if not k['giu'] and mt_nhip.cong_duoc(k)}, T.xem_so(u)
    if not cha:
        return {}
    kq = {}
    for r in rows(nen.db().execute(f"{T.COT} AND k.gop IN({','.join('?' * len(cha))})", list(cha))):
        c = kq.setdefault(r['gop'], {}).setdefault(r['cap'], {'so': 0, 'tong': 0, 'an': False})
        c['so'], c['tong'], c['an'] = c['so'] + 1, c['tong'] + r['dich'], c['an'] or not thay(r)
    ra = {}
    for i, theo in kq.items():
        k = cha[i]
        for cap, c in theo.items():
            an = c['an'] or not thay(k)
            ra.setdefault(i, []).append({'cap': cap, 'ten': TEN_CON[cap], 'dv': k['dv'], 'so': c['so'], 'an': an, 'dich': None if an else k['dich'], 'tong': None if an else round(c['tong'], 1),
                                         'thieu': None if an else round(max(0, k['dich'] - c['tong']), 1)})
    return ra


def _cua(m, u, duoi, phong, viec_toi):
    """Mục tiêu này liên quan gì tới người xem: 'toi', 'phong' hay ''."""
    if m['ai_id'] == u['id'] or any((k['ai'] or {}).get('id') == u['id'] or k['id'] in viec_toi for k in m['kq']):
        return 'toi'
    return 'phong' if m['phong_id'] in phong or m['ai_id'] in duoi or any((k['ai'] or {}).get('id') in duoi for k in m['kq']) else ''


def _viec_toi(u):
    """{kết quả: số việc đang mở của mình}"""
    return dict(nen.db().execute('SELECT kq_id,COUNT(*) FROM giao_viec WHERE bo=0 AND tt<3 AND ai=? AND kq_id IS NOT NULL GROUP BY 1', (u['id'],)).fetchall())


def _can(mt, theo_goc, u, sua, con, ra, thay_so):
    """Những điều cần xử lý, nặng trước. Chỉ gồm việc người xem làm được gì đó với nó."""
    ds = []
    for m in mt:
        cua_toi, nay = m['cua'] == 'toi', m['quy'] == mt_so.quy_cua(N.nay())
        dat = {'mt': m['id'], 'ten': m['ten']}
        thay = [k for k in theo_goc.get(m['id'], []) if thay_so(k)]
        if (sua or m['ai_id'] == u['id']) and len(thay) == len(m['kq']):  # thiếu một số thì không soi, câu nhắc sẽ làm lộ
            kem = {'viec': sum(k['viec']['mo'] + k['viec']['xong'] for k in m['kq']) + con.get(m['id'], 0) if m['muc'] != 'sau' else None, 'chia': [c for k in m['kq'] for c in k.get('chia') or () if not c['an']]}
            for c in mt_soi.soi({'ten': m['ten'], 'cap': m['cap'], 'quy': m['quy']}, thay, kem):
                if c['muc'] == mt_soi.CAN:
                    ds.append(dat | c | {'nang': 3 if c['khoa'] in ('don_vi', 'ten_so', 'trung') else 1, 'kq': thay[c['kq']]['id'] if c['kq'] is not None else None, 'viec': c['viec'] if sua or c['viec'] == 'giao' else 'xem'})
        if nay and m['muc'] == 'nguy' and (sua or m['cua']):
            ds.append(dat | {'khoa': 'cham', 'muc': 'can', 'nang': 2, 'chu': f'"{m["ten"]}" chậm nhiều so với nhịp', 'vi': 'Mở ra xem mắt xích nào hụt và mỗi ngày còn cần bao nhiêu.', 'viec': 'xem', 'kq': None})
        if nay and cua_toi and m['ai_id'] == u['id'] and ra['han'] and m['id'] in ra['thieu']:
            ds.append(dat | {'khoa': 'ra', 'muc': 'can', 'nang': 4 if ra['qua'] else 1.5, 'chu': f'Bạn chưa rà "{m["ten"]}" tuần này', 'vi': 'Ba câu: tự tin tới đâu, vướng gì, tuần tới làm gì.', 'viec': 'ra', 'kq': None})
    return sorted(ds, key=lambda i: -i['nang'])[:20]


def _de_xuat(u, quy, sua):
    """Đề xuất đang chờ duyệt (người duyệt thấy hết) và đề xuất của chính mình. Con số vẫn giấu với người ngoài dự án."""
    dk, ts = ('m.bo IN(2,3)', ()) if sua else ('m.bo IN(2,3) AND m.tao_boi=?', (u['id'],))
    o = ','.join('?' * len(quy))
    mt = [m for m in rows(nen.db().execute(f'SELECT m.* FROM muc_tieu m WHERE {dk} AND m.quy IN({o}) ORDER BY m.id DESC LIMIT 60', (*ts, *quy))) if m['bo'] == mt_luu.CHO or m['tao_boi'] == u['id']]
    if not mt:
        return []
    ids = [m['id'] for m in mt]
    kq = rows(nen.db().execute(T.COT.replace('m.bo=0', 'm.bo IN(2,3)') + f" AND m.id IN({','.join('?' * len(ids))}) ORDER BY k.thu_tu", ids))
    ng = T.nguoi({m['ai'] for m in mt} | {m['tao_boi'] for m in mt} | {k['ai'] for k in kq})
    hienra, phong = T.hien(kq, u, ng), {r[0]: r[1] for r in N.db().execute('SELECT id,ten FROM phong')}
    co = {m['id'] for m in mt}
    ds = [{'id': m['id'], 'ten': m['ten'], 'quy': m['quy'], 'cap': m['cap'], 'phong': phong.get(m['phong_id'], ''), 'phong_id': m['phong_id'], 'ma': m['ma'], 'cha_id': m['cha_id'], 'ai': ng.get(m['ai']), 'gui': ng.get(m['tao_boi']), 'tra': m['tra'], 'ban': m['ban'], 'vi_sao': m['vi_sao'],
           'tt': 'cho' if m['bo'] == mt_luu.CHO else 'tra', 'cua_toi': m['tao_boi'] == u['id'], 'duyet': sua and m['tao_boi'] != u['id'] and m['bo'] == mt_luu.CHO, 'kq': [k for k in hienra if k['muc_tieu_id'] == m['id']]} for m in mt]
    return [d | {'con': [c for c in ds if c['cha_id'] == d['id']]} for d in ds if d['cha_id'] not in co]


def cay(x, quy):
    """Mọi mục tiêu của quý và của năm chứa nó, đủ để vẽ cây."""
    u, sua = x.user, x.la('chu', *T.DAT)
    ky = (quy, quy[:4] + '-0') if not mt_so.la_nam(quy) else (quy,)
    mt, _, goc = T.day_du(u, ky)
    duoi, duoc = giao_viec.duoi(u), mt_duyet.de_xuat_duoc(u)
    viec, phong, thay = _viec_toi(u), set(duoc['phong']) if duoc else set(), T.xem_so(u)
    chia_, ra, theo, con = chia(goc, u), mt_ra.tuan_nay(mt), {}, {}
    for k in goc:
        theo.setdefault(k['muc_tieu_id'], []).append(k)
    for m in mt:
        con[m['cha_id']] = con.get(m['cha_id'], 0) + 1
    for m in mt:
        for k in m['kq']:
            k['chia'], k['viec_toi'] = chia_.get(k['id'], []), viec.get(k['id'], 0)
        m['cua'], m['ra'] = _cua(m, u, duoi, phong, viec), ra['phieu'].get(m['id'])
    can, co = _can(mt, theo, u, sua, con, ra, thay), {m['id'] for m in mt}
    ds = [{k: m[k] for k in (*T.CHO_MAN, 'cua', 'ra')} | {'cha_id': m['cha_id'] if m['cha_id'] in co else None, 'chua_ra': m['id'] in ra['thieu']} for m in mt]
    tu, den = mt_so.khoang(quy)
    return {'quy': quy, 'nay': mt_so.quy_cua(N.nay()), 'tu': tu, 'den': den, 'nhip': mt_so.nhip(quy), 'ds': ds, 'sua': sua, 'de_xuat': duoc is not None and not sua, 'vai': 'het' if sua else 'phong' if duoc else 'toi',
            'can': can, 'cho': _de_xuat(u, ky, sua), 'ra': {'tuan': ra['tuan'], 'han': ra['han'], 'qua': ra['qua']}}


@route('GET', '/tt/api/muc-tieu/cay')
def xem(x):
    """?quy= : {quy, nay, tu, den, nhip, ds, sua, de_xuat, vai: het|phong|toi, can, cho, ra}. ds như GET /tt/api/muc-tieu, thêm cha_id, cua: toi|phong|'', ra, chua_ra; mỗi kết quả thêm chia, viec_toi."""
    return cay(x, T.quy_mo(x.q.get('quy')))


def _phong():
    return [{'id': r[0], 'ten': r[1], 'truong': r[2]} for r in N.db().execute('SELECT p.id,p.ten,n.tai_khoan_id FROM phong p LEFT JOIN nhan_vien n ON n.id=p.truong_id WHERE p.an=0 ORDER BY p.thu_tu,p.id')]


@route('GET', '/tt/api/muc-tieu/dat')
def dat(x):
    """?quy= : dữ liệu cho trình đặt mục tiêu: người, dự án, phòng, nguồn số, mục tiêu cha chọn được, ngày lễ. Người đề xuất chỉ có phòng mình, người mình."""
    mt_duyet.can_dat(x)
    quy = T.quy_mo(x.q.get('quy'))
    sua, duoc = x.la('chu', *T.DAT), mt_duyet.de_xuat_duoc(x.user)
    kq, phong = T.de_dat(x), _phong()
    if not sua:
        kq['nguoi'], phong = [n for n in kq['nguoi'] if n['id'] in duoc['nguoi']], [p for p in phong if p['id'] in duoc['phong']]
    ky = (quy, quy[:4] + '-0') if not mt_so.la_nam(quy) else (quy,)
    cha = [{k: m[k] for k in ('id', 'ten', 'quy', 'cap', 'ma', 'phong_id')} | {'kq': [{i: k[i] for i in ('id', 'ten', 'nguon', 'ma', 'dv', 'dich', 'an')} for k in m['kq']]} for m in T.day_du(x.user, ky)[0]]
    return kq | {'quy': quy, 'sua': sua, 'phong': phong, 'cha': cha, 'cha_moc': _moc_nam(cha, quy), 'theo_phong': _theo_phong(kq['nguoi']), 'le': sorted(mt_nhip.ngay_le(*mt_so.khoang(quy))), 'moc_ngay': mt_nhip.chia_ngay(quy)}


def _theo_phong(ng):
    """{tài khoản: mã phòng} của những người chọn được, để chia đích cho đúng phòng."""
    co = {n['id'] for n in ng}
    return {r[0]: r[1] for r in N.db().execute('SELECT tai_khoan_id,phong_id FROM nhan_vien WHERE tai_khoan_id IS NOT NULL AND phong_id IS NOT NULL') if r[0] in co}


def _moc_nam(cha, quy):
    """Theo mốc của mục tiêu năm, quý này phải được bao nhiêu: {id kết quả năm: số}. Chỉ những số người xem thấy."""
    nam = {k['id']: k for m in cha if mt_so.la_nam(m['quy']) for k in m['kq'] if not k['an']}
    if not nam or mt_so.la_nam(quy):
        return {}
    return {i: m[quy] for i, m in mt_nhip.cac_moc(nam).items() if quy in m}


@route('GET', '/tt/api/muc-tieu/mot')
def mot(x):
    """?id= : chi tiết theo sát của một mục tiêu: từng kết quả có {id, can, con, moi, du, du_p}, đường {ngay, ke, that}, dải mốc; phiếu rà gần đây; việc đang mở (viec tối đa 12, viec_tong, viec_khac). Kết quả bị giấu số thì không có ở đây."""
    return _chi_tiet(x.user, T.mot_mt(x.user, x.q.get('id')))


def _chi_tiet(u, m):
    id_, thay = m['id'], T.xem_so(u)
    het = rows(nen.db().execute(f'{T.COT} AND m.id=? ORDER BY k.thu_tu,k.id', (id_,)))
    kq = [k for k in het if thay(k)]
    moc, bao = mt_nhip.cac_moc([k['id'] for k in kq]), mt_nhip.du_bao(kq)
    return {'id': id_, 'kq': [{'id': k['id'], 'bao': bao.get(k['id']), 'duong': mt_nhip.chuoi(k, moc.get(k['id'])), 'dai': mt_nhip.dai(k, moc.get(k['id'])), 'moc': moc.get(k['id']),
                               'xich': k['nguon'] in ('doanh_so', 'don', 'khach_moi', 'tien_cu') and bool(k['ma']) and not k['rieng'] and mt_so.khoang(k['quy'])[0] < N.nay()} for k in kq],
            'ra': mt_ra.cua_mt(id_, u, len(kq) == len(het)), 'nguoc': m['nguoc'] if len(kq) == len(het) else '', **_viec(u, id_)}


def _viec(u, id_):
    """Việc đang mở của mục tiêu này. viec: 12 việc đầu người xem được thấy, việc của mình trước; viec_tong: số việc họ được thấy; viec_khac: số việc còn lại, của người khác."""
    dk, ts = giao_viec._loc(u)
    cua = 'v.tt<3 AND v.kq_id IN(SELECT id FROM ket_qua WHERE muc_tieu_id=? AND bo=0)'
    ds = rows(nen.db().execute(f'{giao_viec.COT} WHERE {dk} AND {cua} ORDER BY v.ai<>?,v.han,v.id LIMIT 12', (*ts, id_, u['id'])))
    tong = nen.db().execute(f'SELECT COUNT(*) FROM giao_viec v WHERE {dk} AND {cua}', (*ts, id_)).fetchone()[0]
    het = nen.db().execute(f'SELECT COUNT(*) FROM giao_viec v WHERE v.bo=0 AND {cua}', (id_,)).fetchone()[0]
    return {'viec': giao_viec.hien(ds, u), 'viec_tong': tong, 'viec_khac': het - tong}


def duong_len(ds, m):
    """Tên các mục tiêu từ gần tới xa mà m góp vào."""
    theo, kq = {i['id']: i for i in ds}, []
    while m.get('cha_id') in theo and len(kq) < 6:
        m = theo[m['cha_id']]
        kq.append({'id': m['id'], 'ten': m['ten'], 'quy': m['quy'], 'cap': m['cap']})
    return kq


@route('GET', '/tt/api/muc-tieu/cua-toi')
def cua_toi(x):
    """Mục tiêu của tôi trong quý đang chạy: {quy, nhip, ds: [{id, ten, vi_sao, duong: [mục tiêu bên trên], kq: [kết quả mình giữ hoặc có việc], can: {id kết quả: {can, con, moi}}, chua_ra}], ra}. Trang của tôi và tab Việc của tôi dùng."""
    quy = mt_so.quy_cua(N.nay())
    d = cay(x, quy)
    minh = [m for m in d['ds'] if m['cua'] == 'toi' and m['quy'] == quy][:12]
    ids = {k['id'] for m in minh for k in m['kq'] if (k['ai'] or {}).get('id') == x.user['id'] and not k['an']}
    bao = mt_nhip.du_bao(rows(nen.db().execute(f"{T.COT} AND k.id IN({','.join('?' * len(ids))})", list(ids)))) if ids else {}
    return {'quy': quy, 'nhip': d['nhip'], 'ra': d['ra'], 'ds': [{k: m[k] for k in ('id', 'ten', 'vi_sao', 'cap', 'p', 'muc', 'chua_ra', 'ra')} | {'chinh': m['ai'] and m['ai']['id'] == x.user['id'], 'duong': duong_len(d['ds'], m),
            'kq': [k | {'bao': bao.get(k['id'])} for k in m['kq'] if (k['ai'] or {}).get('id') == x.user['id'] or k['viec_toi']]} for m in minh]}
