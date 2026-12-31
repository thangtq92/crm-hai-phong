"""Phân tích chiều sâu: từ marketing tới chốt rơi ở đâu, thắng thua vì gì, hàng nào, thị trường nào, chiến dịch nào ra khách, tiền dự kiến về tháng nào.
Tỷ lệ chỉ tính khi có từ MAU_IT cơ hội đã chốt trở lên. Ít hơn thì trả số đếm, không trả phần trăm."""
import json

import da.kd_chung as K
import da.kd_doc as D
from crm import dv_abm as A, dv_mkt as M
from crm.core import cong_ngay, hom_nay, rows

MAU_IT = 5
KY = {'90': 90, '365': 365, 'het': None}


def _gom(ds, lay, tien):
    """Gom cơ hội theo một mục → [{ten, mo, thang, thua, vnd}] nhiều trước."""
    g = {}
    for h in ds:
        for ten in lay(h) or ['Chưa ghi']:
            o = g.setdefault(ten, dict(ten=ten, mo=0, thang=0, thua=0, vnd=0))
            if h['buoc'] < K.THANG:
                o['mo'] += 1
            elif h['buoc'] == K.THANG:
                o['thang'], o['vnd'] = o['thang'] + 1, o['vnd'] + (K.quy_doi(h) or 0)
            elif h['buoc'] == K.THUA:
                o['thua'] += 1
    for o in g.values():
        o['du'] = o['thang'] + o['thua'] >= MAU_IT
        if not tien:
            o.pop('vnd')
    return sorted(g.values(), key=lambda o: (o['ten'] == 'Chưa ghi', -(o['thang'] + o['thua'] + o['mo']), o['ten']))[:12]


def xem(x):
    """?ky=90|365|het: lấy phiếu bàn giao, cơ hội mở trong kỳ. Dự báo và cơ hội đang mở luôn tính tới hôm nay."""
    db, tien, nay = x.db, x.co('kd_tien'), hom_nay()
    n = KY[M.doc_chon(x.q.get('ky') or '365', KY, 'Kỳ')]
    tu = cong_ngay(nay, -n) if n else '0000'
    dk, a = K.pv_ch(x)
    het = rows(db.execute(f"SELECT h.*,k.thi_truong,k.nuoc,k.ten khach,(SELECT ten FROM dv_cd WHERE id=k.cd_id AND bo=0) cd FROM vl_ch h JOIN dv_abm k ON k.id=h.abm_id WHERE {dk}", a))
    ds = [h for h in het if h['created'][:10] >= tu]
    ma = {h['id'] for h in ds}
    qua = {}
    for i, b, ngay in db.execute('SELECT ch_id,buoc,ngay FROM vl_buoc WHERE ch_id IN(SELECT value FROM json_each(?)) ORDER BY id', (json.dumps(sorted(ma)),)):
        qua.setdefault(i, []).append((b, ngay))
    dk_g, a_g = ('1', []) if K.thay_het(x) else ('(g.den_id=? OR g.boi=? OR k.lam_id=?)', [x.user['id']] * 3)
    giao = rows(db.execute(f'SELECT g.tt,g.han,g.ma_tra,g.created,g.xong_luc FROM vl_giao g JOIN dv_abm k ON k.id=g.abm_id AND k.bo=0 WHERE {dk_g} AND substr(g.created,1,10)>=?', (*a_g, tu)))
    xong = [g for g in giao if g['tt'] in (1, 2)]
    pheu = [dict(ten='Marketing bàn giao', so=len(giao)), dict(ten='Kinh doanh nhận', so=sum(g['tt'] == 1 for g in giao)), dict(ten='Tới bước báo giá', so=0), dict(ten='Thắng', so=0)]
    tu_mkt = [h for h in ds if h['giao_id']]
    pheu[2]['so'] = sum(1 for h in tu_mkt if any(K.BAO_GIA <= b <= K.THANG for b, _ in qua.get(h['id'], [])))
    pheu[3]['so'] = sum(h['buoc'] == K.THANG for h in tu_mkt)
    o_buoc = {i: [] for i in range(K.THANG)}
    for ls in qua.values():
        for (b, ngay), sau in zip(ls, [*ls[1:], None]):
            if b < K.THANG:
                o_buoc[b].append(K.cach(ngay, sau[1] if sau else nay))
    chot = [h for h in ds if h['buoc'] in (K.THANG, K.THUA)]
    thang = [h for h in chot if h['buoc'] == K.THANG]
    r = dict(ky=x.q.get('ky') or '365', mau_it=MAU_IT, pheu=pheu, giao=dict(tong=len(giao), tra_loi=len(xong), dung_han=sum(g['xong_luc'][:10] <= g['han'] for g in xong), tra=_dem([K.TRA[g['ma_tra']] for g in giao if g['tt'] == 2])),
             nguon=dict(mkt=dict(so=len(tu_mkt), thang=pheu[3]['so']), kd=dict(so=len(ds) - len(tu_mkt), thang=len(thang) - pheu[3]['so'])),
             buoc=[dict(ten=K.BUOC[i], so=sum(h['buoc'] == i for h in het), tb=round(sum(v) / len(v)) if v else None) for i, v in o_buoc.items()],
             chot=dict(thang=len(thang), thua=len(chot) - len(thang), du=len(chot) >= MAU_IT, ngay=round(sum(K.cach(h['created'], h['dong_ngay']) for h in thang) / len(thang)) if thang else None),
             ly_thang=_dem([K.LY_DO[h['ma_ly_do']] for h in thang if h['ma_ly_do']]), ly_thua=_dem([K.LY_DO[h['ma_ly_do']] for h in chot if h['buoc'] == K.THUA and h['ma_ly_do']]), doi_thu=_dem([t.strip() for h in chot if h['buoc'] == K.THUA for t in h['doi_thu'].split(',') if t.strip()]),
             thi_truong=_gom(ds, lambda h: [t for t in h['thi_truong'].split(' & ') if t] or ([h['nuoc']] if h['nuoc'] else []), tien), thiet_bi=_gom(ds, lambda h: [h['thiet_bi']] if h['thiet_bi'] else [], tien), chien_dich=_gom(ds, lambda h: [h['cd']] if h['cd'] else ['Không gắn chiến dịch'], tien),
             kieu_mua=_gom(ds, lambda h: [K.KIEU_MUA[h['kieu_mua']]] if h['kieu_mua'] else [], tien))
    r['avl'] = _avl(x)
    if tien:
        r |= _tien([h for h in het if h['buoc'] < K.THANG], nay)
    return r


def _avl(x):
    """Đang ở đâu trong danh sách nhà cung cấp của khách, theo hạng: [{hang, tong, chua, nop, duyet, tu_choi, trong}]. trong: chưa ai ghi."""
    dk, a = K.pv_khach(x)
    g = {}
    for hang, avl, n in x.db.execute(f'SELECT k.hang,k.avl,COUNT(*) FROM dv_abm k WHERE {dk} GROUP BY 1,2', a):
        o = g.setdefault(hang, dict(hang=hang, tong=0, trong=0, **{m: 0 for m in A.AVL}))
        m = avl if avl in A.AVL else 'trong'
        o['tong'], o[m] = o['tong'] + n, o[m] + n
    return [g[h] for h in sorted(g, key=lambda h: (not h, h))]


def _dem(ds):
    g = {}
    for t in ds:
        g[t] = g.get(t, 0) + 1
    return [dict(ten=t, so=n) for t, n in sorted(g.items(), key=lambda o: (-o[1], o[0]))]


def _tien(mo, nay):
    """Dự báo theo tháng dự kiến chốt. Có nhân khả năng thắng chỉ với cơ hội đã được người phụ trách ghi khả năng; phần thiếu số được đếm riêng, không đoán hộ."""
    thang, te, thieu = {}, {}, dict(gia=0, ty_gia=0, ngay=0, xac_suat=0)
    for h in mo:
        v = K.quy_doi(h)
        if h['gia_tri'] is None:
            thieu['gia'] += 1
            continue
        t = te.setdefault(h['tien_te'], dict(ma=h['tien_te'], so=0, tong=0))
        t['so'], t['tong'] = t['so'] + 1, t['tong'] + h['gia_tri']
        thieu['ty_gia'] += v is None
        thieu['ngay'] += not h['chot_ngay']
        thieu['xac_suat'] += h['xac_suat'] is None
        if v is not None and h['chot_ngay']:
            m = 'qua' if h['chot_ngay'] < nay else h['chot_ngay'][:7]
            o = thang.setdefault(m, dict(thang=m, so=0, vnd=0, can=0))
            o['so'], o['vnd'], o['can'] = o['so'] + 1, o['vnd'] + v, o['can'] + round(v * (h['xac_suat'] or 0) / 100)
    return dict(du_bao=[thang[m] for m in sorted(thang, key=lambda m: (m != 'qua', m))][:13], tien_te=sorted(te.values(), key=lambda t: -t['so']), thieu_so=thieu, mo=dict(so=len(mo), vnd=sum(K.quy_doi(h) or 0 for h in mo)))
