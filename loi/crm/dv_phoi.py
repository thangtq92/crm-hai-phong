"""Phối hợp hai bên ở dự án Dịch vụ: việc đang chờ bên nào, số ngày chậm do bên nào, người hai bên đang giữ mấy việc, điểm mù phối hợp. API ở api_dv_phoi.py.

"Đang chờ" nghĩa là bóng đang ở chân ai. Mỗi việc chỉ nằm ở một bên tại một lúc:
- Hạng mục: mình đang làm hoặc chờ mình duyệt thì chờ phía mình; chờ khách duyệt hoặc khách làm thì chờ phía khách. Việc chưa tới ngày bắt đầu, hoặc đang đợi việc khác xong, thì chưa chờ ai: tính ở việc phải xong trước.
- Yêu cầu: chưa trả lời thì chờ mình, đang hỏi thêm thì chờ khách.
- Cam kết hợp đồng (luật từng kỳ ở dv_hd_ky.py): kỳ đã qua còn thiếu, kỳ này sắp hết mà chưa đủ, và phần đã giao chờ bên kia nghiệm thu. Riêng điều khoản cả hai bên cùng làm thì hiện ở cả hai cột."""
import datetime as dt
import re
from collections import Counter

from . import dich_vu as dv, dv_cung_lam as cl, dv_hd_ky as K, dv_ht as H, dv_mkt as M, dv_phoi_mang as G, dv_yc
from .core import Loi, bo_dau, chuoi, doc_int, hom_nay, one, rows

MOI = 15           # số dòng mỗi cột một lần tải
TOI_DA = 3000      # số hạng mục đang mở được xét trong một dự án
GAN = 7            # việc chưa có người mà còn chừng này ngày tới hạn thì báo đỏ. Ngưỡng tự đặt
DON = 5            # từ chừng này việc chờ duyệt dồn vào một người thì báo. Ngưỡng tự đặt
LAM_THEM = 3       # số lần làm thêm không tính phí trong 90 ngày thì gợi ý bàn phụ lục. Ngưỡng tự đặt
LOC = {'': lambda r: True, 'qua': lambda r: r['qua'] > 0, 'chan': lambda r: r['chan'] > 0, 'trong': lambda r: r['trong']}


def _ngay(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


# ---------- Đang chờ ai ----------
def _hang_muc(x, nay):
    dk, a = dv.pham_vi(x)
    chan = dict(x.db.execute('SELECT truoc_id,COUNT(*) FROM dv_hm WHERE bo=0 AND tt<3 AND truoc_id IS NOT NULL GROUP BY 1').fetchall())
    ds = rows(x.db.execute(f"""SELECT h.id,h.ten,h.nhom,h.tt,h.ben,h.lam_id,h.lam_ngoai,{G.CHO} duyet_id,h.dt_lam,h.dt_duyet,h.tu,h.han,h.khach_han,h.uu,h.vuong,substr(h.created,1,10) tao,substr(h.gui_luc,1,10) gui,substr(h.duyet_luc,1,10) duyet,p.tt truoc_tt,{cl.COT}
        FROM dv_hm h LEFT JOIN dv_hm p ON p.id=h.truoc_id AND p.bo=0 WHERE {dk} AND h.tt<3 ORDER BY h.id LIMIT ?""", (*a, TOI_DA)))
    ra, chua = [], 0
    for h in ds:
        r = dict(kieu='hm', id=h['id'], ten=h['ten'], u=None, dt=None, ngoai='', han=h['han'], uu=h['uu'], chan=chan.get(h['id'], 0), phu='', nhom=h['nhom'], lq={*(('u', i) for i in cl.nhom(h)), ('u', h['duyet_id']), ('dt', h['dt_lam']), ('dt', h['dt_duyet'])})
        if h['tt'] == dv.LAM and (h['tu'] > nay or h['truoc_tt'] is not None and h['truoc_tt'] < dv.XONG):
            chua += 1
            continue
        if h['tt'] == dv.KHACH:
            r |= dict(ben='khach', viec='Duyệt', dt=h['dt_duyet'], luc=h['duyet'] or h['gui'] or h['tao'], han=h['khach_han'])
        elif h['tt'] == dv.HP:
            r |= dict(ben='hp', viec='Duyệt', u=h['duyet_id'], luc=h['gui'] or h['tao'])
        elif h['ben'] == 'khach':
            r |= dict(ben='khach', viec='Làm', dt=h['dt_lam'], luc=h['tu'] or h['tao'])
        else:
            r |= dict(ben='hp', viec='Làm', u=h['lam_id'], ngoai=h['lam_ngoai'], luc=h['tu'] or h['tao'], phu=h['vuong'] and 'Vướng: ' + h['vuong'])
        ra.append(r | dict(trong=not (r['u'] or r['dt'] or r['ngoai'])))
    return ra, chua


def _yeu_cau(x):
    dk, a = dv_yc.pham_vi(x)
    ra = []
    for y in rows(x.db.execute(f'SELECT y.id,y.ten,y.nhom,y.tt,y.xl_id,y.dt_id,y.uu,y.tra_han,substr(y.updated,1,10) sua,substr(y.tra_luc,1,10) tra,substr(y.created,1,10) tao FROM dv_yc y WHERE {dk} AND y.tt<2 ORDER BY y.id LIMIT ?', (*a, TOI_DA))):
        hoi = y['tt'] == dv_yc.HOI
        ra.append(dict(kieu='yc', id=y['id'], ten=y['ten'], nhom=y['nhom'], lq={('u', y['xl_id']), ('dt', y['dt_id'])}, uu=y['uu'], chan=0, phu='', ngoai='', ben='khach' if hoi else 'hp', viec='Bổ sung' if hoi else 'Trả lời', u=None if hoi else y['xl_id'], dt=y['dt_id'] if hoi else None,
                       luc=(y['tra'] or y['sua']) if hoi else y['tao'], han='' if hoi else y['tra_han'], trong=not (y['dt_id'] if hoi else y['xl_id'])))
    return ra


def _cam_ket(x, nay):
    """Mỗi điều khoản tối đa một dòng mỗi bên: kỳ cũ nhất còn thiếu, kèm số kỳ. Người không được xem hợp đồng chỉ thấy điều khoản mình giữ."""
    ra = []
    for d in K.tat(x.db)[0]:
        if not (x.co('hop-dong') or d['lam_id'] == x.user['id']):
            continue
        thieu = [o for o in d['qua'] if o['tt'] in ('chua_ghi', 'thieu')]
        cho = [o for o in d['qua'] if o['tt'] == 'cho_nt']
        goc = dict(kieu='dk', id=d['id'], ten=d['ten'], nhom='', lq={('u', d['lam_id']), ('dt', d['dt_id'])}, uu=0, chan=0, ngoai='')
        o = thieu[0] if thieu else d['o_nay'] if d['sap'] else None
        if o:
            phu = (H.ten_ky(o['ky']) + ': ' if o['ky'] != 'mot' else '') + o['chu'].lower() + (f', và {len(thieu) - 1} kỳ khác' if len(thieu) > 1 else '')
            for ben in ('hp', 'khach') if d['ben'] == 'hai' else (d['ben'],):
                ra.append(goc | dict(ben=ben, viec='Cam kết', phu=phu, luc=o['a'], han=o['b'] or '', u=d['lam_id'] if ben == 'hp' else None, dt=d['dt_id'] if ben == 'khach' else None))
        if cho:
            ben = 'hp' if d['ben'] == 'khach' else 'khach'
            ra.append(goc | dict(ben=ben, viec='Nghiệm thu', phu=(H.ten_ky(cho[0]['ky']) if cho[0]['ky'] != 'mot' else 'Một lần') + (f', và {len(cho) - 1} kỳ khác' if len(cho) > 1 else ''), luc=(cho[0]['luc'] or cho[0]['b'])[:10], han='', u=d['lam_id'] if ben == 'hp' else None, dt=d['dt_id'] if ben == 'khach' else None))
    return [r | dict(trong=not (r['u'] or r['dt'])) for r in ra]


def _cua(r, ai):
    """Việc của một người ('u', 3) hoặc ('dt', 5): việc đang ở chỗ họ, và việc họ có phần mà đang chờ bên kia."""
    return (r['u'] if ai[0] == 'u' else r['dt']) == ai[1] if (r['ben'] == 'hp') == (ai[0] == 'u') else ai in r['lq']


def _chon(ds):
    """Ô chọn nhóm việc, người: chỉ liệt kê cái đang có việc, kèm số việc đang giữ."""
    nhom, ai = {}, {}
    for r in ds:
        nhom[r['nhom']] = nhom.get(r['nhom'], 0) + bool(r['nhom'])
        if k := f"u-{r['u']}" if r['u'] else f"dt-{r['dt']}" if r['dt'] else '':
            ai[k] = ai.setdefault(k, 0) + 1
    ten = {f"dt-{r['dt']}": r['dt_ten'] for r in ds if r['dt']}
    return {'nhom': [{'ten': t, 'so': n} for t, n in sorted(nhom.items()) if t], 'ai': [{'k': k, 'ten': ten.get(k, ''), 'so': n} for k, n in sorted(ai.items(), key=lambda v: (-v[1], v[0]))]}


def dang_cho(x):
    """?q= &loc=''|qua|chan|trong &ai=toi|u-3|dt-5 &nhom=tên nhóm việc &ben=hp|khach &tu= → {hp: {so, qua, chan, trong, tong, ds}, khach: {...}, chua: số việc chưa tới lượt, cham, chon: {nhom: [{ten, so}], ai: [{k, ten, so}]}}. Có ben thì chỉ trả tiếp cột đó từ dòng tu.
    ds: {kieu hm|yc|dk, id, ten, viec, u: người mình, dt: mã người khách, dt_ten, ngoai, luc: chờ từ ngày, cho: số ngày đã chờ, han, qua: số ngày quá hạn, chan: số việc khác đang đợi, uu, phu, trong: chưa rõ ai}"""
    q, nay = x.q, hom_nay()
    loc, ben = q.get('loc') or '', q.get('ben') or ''
    if loc not in LOC or ben not in ('', *H.BEN):
        raise Loi('Mục lọc không hợp lệ')
    ai, nhom = f"u-{x.user['id']}" if q.get('ai') == 'toi' else q.get('ai') or '', bo_dau(chuoi(q.get('nhom'), 40))
    if ai and not re.fullmatch(r'(u|dt)-[0-9]{1,9}', ai):
        raise Loi('Người cần lọc không hợp lệ')
    tim, tu = bo_dau(chuoi(q.get('q'), 80)), doc_int(q.get('tu') or 0, 'Dòng', 0, 10**5) if ben else 0
    hm, chua = _hang_muc(x, nay)
    ten = {r['id']: r['ten'] for r in x.db.execute('SELECT id,ten FROM dv_dt')}
    ds = [r | dict(dt_ten=ten.get(r['dt'], ''), cho=max(0, _ngay(r['luc'], nay)), qua=max(0, _ngay(r['han'], nay)) if r['han'] else 0) for r in hm + _yeu_cau(x) + _cam_ket(x, nay)]
    if tim:
        ds = [r for r in ds if tim in bo_dau(r['ten']) or tim in bo_dau(r['dt_ten'] or r['ngoai'])]
    chon = _chon(ds)
    if ai:
        ds = [r for r in ds if _cua(r, (ai.split('-')[0], int(ai.split('-')[1])))]
    if nhom:
        ds = [r for r in ds if bo_dau(r['nhom']) == nhom]
    for r in ds:
        del r['lq']
    ds.sort(key=lambda r: (r['qua'] == 0, -r['chan'], -r['uu'], r['han'] or '9999', -r['cho'], r['kieu'], r['id']))  # quá hạn trước, rồi việc đang làm nhiều việc khác phải đợi
    kq = {'chua': chua, 'cham': cham(x, nay), 'chon': chon}
    for b in (ben,) if ben else H.BEN:
        cot = [r for r in ds if r['ben'] == b]
        co = [r for r in cot if LOC[loc](r)]
        kq[b] = {'so': len(cot), **{k: sum(LOC[k](r) for r in cot) for k in ('qua', 'chan', 'trong')}, 'tong': len(co), 'ds': co[tu:tu + MOI]}
    return kq


def cham(x, nay):
    """Số ngày chậm tách theo bên, cộng từ mọi hạng mục: {khach, khach_viec, minh, minh_viec}.
    Do khách: số ngày khách trả lời sau hạn của họ, gồm lần đang quá hạn. Do mình: số ngày phía mình xong sau hạn, đã trừ phần khách trễ ở chính hạng mục đó. Phần của mình so với hạn gốc, nên lùi hạn không làm mất ngày trễ."""
    dk, a = dv.pham_vi(x)
    return one(x.db.execute(f"""SELECT COALESCE(SUM(k),0) khach,COALESCE(SUM(k>0),0) khach_viec,COALESCE(SUM(m),0) minh,COALESCE(SUM(m>0),0) minh_viec FROM(SELECT
        h.tre_khach+CAST(CASE WHEN h.tt=2 AND h.khach_han<>'' THEN MAX(0,julianday(?)-julianday(h.khach_han)) WHEN h.tt=0 AND h.ben='khach' AND h.han<>'' THEN MAX(0,julianday(?)-julianday(h.han)) ELSE 0 END AS INTEGER) k,
        CASE WHEN h.ben='hp' AND {H.HAN_TINH.format(h='h.')}<>'' THEN MAX(0,CAST(julianday(CASE WHEN h.tt<2 THEN ? ELSE substr(COALESCE(NULLIF(h.duyet_luc,''),NULLIF(h.xong_luc,''),?),1,10) END)-julianday({H.HAN_TINH.format(h='h.')}) AS INTEGER)-h.tre_khach) ELSE 0 END m
        FROM dv_hm h WHERE {dk})""", (nay, nay, nay, nay, *a)))


# ---------- Người hai bên ----------
def nguoi(x):
    """{khach: [{id, ten, chuc, vai, ten_vai, y_nghia, phan, updated, duyet_duoc, lam, duyet, yc, qua, dk, tre, mang: [mảng đang có việc]}], minh: [{id, vai, ten_vai, thu, duyet_duoc, lam, duyet, yc, qua, mang}], chua: {lam, duyet} việc phía khách chưa rõ ai, vai, sua}
    Số việc chỉ đếm trong phần người gọi được xem; không xem cả dự án thì phía mình chỉ có chính mình."""
    db, nay, het, (dk, a), (dy, ay) = x.db, hom_nay(), x.co('xem_het'), dv.pham_vi(x), dv_yc.pham_vi(x)
    tre = H.KHACH_TRE.format(h='h.')
    lam = {r['ai']: r for r in rows(db.execute(f"SELECT h.dt_lam ai,COUNT(*) n,SUM({tre}) q FROM dv_hm h WHERE {dk} AND h.ben='khach' AND h.tt=0 GROUP BY 1", (nay, *a)))}
    duyet = {r['ai']: r for r in rows(db.execute(f'SELECT h.dt_duyet ai,SUM(h.tt=2) n,SUM(h.tt=2 AND {tre}) q,SUM(h.tre_khach) tre FROM dv_hm h WHERE {dk} AND h.ben=? GROUP BY 1', (nay, *a, 'hp')))}
    gui = dict(db.execute(f'SELECT y.dt_id,COUNT(*) FROM dv_yc y WHERE {dy} AND y.tt<3 GROUP BY 1', ay).fetchall())
    giu = Counter(d['dt_id'] for d in K.nap(db)[0] if d['hl']) if x.co('hop-dong') else {}  # chỉ điều khoản đang hiệu lực, như Cam kết từng kỳ
    so = lambda d, i, k: (d.get(i) or {}).get(k) or 0  # noqa: E731
    khach = [p | dict(ten_vai=H.VAI[p['vai']][0], y_nghia=H.VAI[p['vai']][1], duyet_duoc=bool(H.VAI[p['vai']][2]), lam=so(lam, p['id'], 'n'), duyet=so(duyet, p['id'], 'n'), qua=so(lam, p['id'], 'q') + so(duyet, p['id'], 'q'), tre=so(duyet, p['id'], 'tre'), yc=gui.get(p['id'], 0), dk=giu.get(p['id'], 0)) for p in H.ds_dt(db)]
    ta = {r['ai']: r for r in rows(db.execute(f"SELECT n.ai,SUM(h.tt=0) n,SUM(h.tt=0 AND h.han<>'' AND h.han<?) q FROM {cl.MOI_NGUOI} n JOIN dv_hm h ON h.id=n.hm WHERE {dk} AND h.ben='hp' AND h.tt<3 GROUP BY 1", (nay, *a)))}
    kiem = {r['ai']: r for r in rows(db.execute(f"SELECT {G.CHO} ai,COUNT(*) n,SUM(h.han<>'' AND h.han<?) q FROM dv_hm h WHERE {dk} AND h.tt=1 GROUP BY 1", (nay, *a)))}
    xl = dict(db.execute(f'SELECT y.xl_id,COUNT(*) FROM dv_yc y WHERE {dy} AND y.tt<3 GROUP BY 1', ay).fetchall())
    co_duyet = dv.nguoi_duyet(db)
    ids = [r[0] for r in db.execute('SELECT id FROM users WHERE active=1 ORDER BY name,id LIMIT 300')] if het else [x.user['id']]
    minh = [dict(id=i, duyet_duoc=i in co_duyet, lam=so(ta, i, 'n'), duyet=so(kiem, i, 'n'), yc=xl.get(i, 0), qua=so(ta, i, 'q') + so(kiem, i, 'q')) for i in ids]
    vai, mang = G.vai_minh(db), G.cua_nguoi(G.mo(x))
    for r in minh:
        r['vai'], r['ten_vai'], r['thu'] = vai.get(r['id'], ('', 'Vai khác', 99))
        r['mang'] = mang.get(f"u-{r['id']}", [])
    for p in khach:
        p['mang'] = mang.get(f"dt-{p['id']}", [])
    minh.sort(key=lambda r: -(r['lam'] + r['duyet'] + r['yc']))
    return {'khach': khach, 'minh': minh, 'chua': {'lam': so(lam, None, 'n'), 'duyet': so(duyet, None, 'n')}, 'vai': [dict(k=k, ten=v[0], y_nghia=v[1], duyet=bool(v[2]), lam=bool(v[3])) for k, v in H.VAI.items()], 'sua': x.co('dt_moi')}


def mot_dt(x, id_):
    """Một người phía khách: hồ sơ, việc họ đang giữ (tối đa 40 dòng, trong phần người gọi được xem), lịch sử."""
    p, (dk, a) = M.lay(x.db, 'dt', id_), dv.pham_vi(x)
    vai = H.VAI[p['vai']]
    return {k: p[k] for k in ('id', 'ten', 'chuc', 'vai', 'phan', 'updated')} | dict(ten_vai=vai[0], y_nghia=vai[1], duyet_duoc=bool(vai[2]), sua=x.co('dt_moi'), viec=rows(x.db.execute(
        f"""SELECT h.id,h.ten,h.tt,CASE WHEN h.tt=2 THEN h.khach_han ELSE h.han END toi,CASE WHEN h.tt=2 THEN 'Duyệt' ELSE 'Làm' END viec FROM dv_hm h
        WHERE {dk} AND (h.tt=2 AND h.dt_duyet=? OR h.tt=0 AND h.ben='khach' AND h.dt_lam=?) ORDER BY toi='',toi,h.id LIMIT 40""", (*a, p['id'], p['id']))))


# ---------- Điểm mù ----------
def diem_mu(db):
    """[{muc: do|cam, chu, duong}]: chỗ phối hợp dễ vỡ mà không ai được báo."""
    ds, nay = [], hom_nay()
    s = one(db.execute(f"""SELECT COALESCE(SUM(h.tt=0 AND h.ben='hp' AND h.lam_id IS NULL AND h.lam_ngoai=''),0) khong,COALESCE(SUM(h.tt=0 AND h.ben='hp' AND h.lam_id IS NULL AND h.lam_ngoai='' AND h.han<>'' AND julianday(h.han)-julianday(?)<={GAN}),0) gap,
        COALESCE(SUM(h.tt=0 AND h.ben='khach' AND h.dt_lam IS NULL),0) k_lam,COALESCE(SUM(h.tt=2 AND h.dt_duyet IS NULL),0) k_duyet,COALESCE(SUM({H.KHACH_TRE.format(h='h.')}),0) k_tre,COALESCE(SUM(h.khach_duyet AND h.ben='hp' AND h.tt<3),0) can_duyet FROM dv_hm h WHERE h.bo=0""", (nay, nay)))
    dem = lambda c, *a: db.execute(c, a).fetchone()[0]  # noqa: E731

    def them(khi, muc, chu, duong):
        if khi:
            ds.append(dict(muc=muc, chu=chu, duong=duong))
    vai, nhac = [r['vai'] for r in H.ds_dt(db)], dv_yc.can_nhac(db)
    duyet = [v for v in vai if H.VAI[v][2]]
    them(s['khong'], 'do' if s['gap'] else 'cam', f"{s['khong']} việc phía mình chưa có người làm" + (f", {s['gap']} việc còn dưới {GAN} ngày" if s['gap'] else ''), '#ke-hoach?tt=chua&ben=hp')
    them(s['k_tre'], 'do', f"{s['k_tre']} việc khách đã quá hạn trả lời. Báo khách và lùi hạn của mình", '#phoi-hop?loc=qua')
    them(s['can_duyet'] and not duyet, 'do', f"{s['can_duyet']} việc cần khách duyệt nhưng chưa ghi ai phía khách được duyệt", '#phoi-hop?tab=nguoi')
    them(vai and 'dau_moi' not in vai, 'cam', 'Phía khách chưa có đầu mối. Yêu cầu dễ đi thẳng tới từng người, không ai nắm hết', '#phoi-hop?tab=nguoi')
    them(duyet and (s['k_lam'] or s['k_duyet']), 'cam', f"{s['k_lam'] + s['k_duyet']} việc đang chờ khách mà chưa rõ ai bên khách", '#phoi-hop?loc=trong')
    them(len(duyet) == 1 and s['can_duyet'] >= DON, 'cam', f"{s['can_duyet']} việc đều chờ một người phía khách duyệt. Người này bận là dự án dừng, xin thêm người duyệt thay", '#phoi-hop?tab=nguoi')
    nguoi_dang, giu = dem('SELECT COUNT(*) FROM users WHERE active=1'), rows(db.execute('SELECT duyet_id,COUNT(*) n FROM dv_hm WHERE bo=0 AND tt<3 AND duyet_id IS NOT NULL GROUP BY 1 ORDER BY 2 DESC'))
    them(nguoi_dang > 1 and (len(dv.nguoi_duyet(db)) == 1 or len(giu) == 1 and giu[0]['n'] >= DON), 'cam', 'Mọi việc duyệt phía mình dồn vào một người. Người này nghỉ thì không ai duyệt thay', '#phoi-hop?tab=nguoi')
    them(nhac['qua'], 'do', f"{len(nhac['qua'])} yêu cầu của khách quá hạn trả lời", '#phoi-hop?tab=yc&tt=qua')
    them(nhac['hen'], 'do', f"{len(nhac['hen'])} yêu cầu đã nhận, qua ngày hẹn mà chưa xong", '#phoi-hop?tab=yc&tt=hen')
    them(nhac['bao'], 'cam', f"{len(nhac['bao'])} yêu cầu làm xong mà chưa báo lại khách", '#phoi-hop?tab=yc&tt=bao')
    them(nhac['im'], 'cam', f"{len(nhac['im'])} yêu cầu chờ khách bổ sung quá {dv_yc.CHO_BO_SUNG} ngày làm việc", '#phoi-hop?tab=yc&tt=1')
    them((n := dv_yc.lam_them(db)) >= LAM_THEM, 'cam', f'{n} yêu cầu ngoài phạm vi làm thêm không tính phí trong 90 ngày. Nên bàn phụ lục', '#phoi-hop?tab=yc&tt=ngoai90')
    them(n := dem("SELECT COUNT(*) FROM dv_yc WHERE bo=0 AND tt=2 AND pham_vi='trong' AND dk_id IS NULL"), 'cam', f'{n} yêu cầu ghi trong phạm vi mà không chỉ ra điều khoản nào', '#phoi-hop?tab=yc&tt=khong_dk')
    them(vai and not dem("SELECT COUNT(*) FROM settings WHERE key='_dv_ma_tran' AND value LIKE '%\"ten\"%'"), 'cam', 'Chưa thống nhất vai nào làm, vai nào duyệt từng nhóm việc', '#phoi-hop?tab=ma-tran')
    return ds
