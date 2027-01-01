"""Đọc Xưởng ấn phẩm: danh sách đơn, một đơn, tình hình từng thợ, số của dự án để đưa vào báo cáo. Luật ở dv_ap.py."""
import csv
import io
import json

from . import dv_ap as A, dv_kpi, dv_mkt as M, dv_tc as T, dv_tc_chay as R, dv_tc_luot as LU, dv_tc_mo
from .core import Loi, bay_gio, chuoi, cong_ngay, doc_int, hom_nay, one, rows

NGAY_DO = 90  # ngày: kỳ tính tỷ lệ đạt ngay, số vòng
LOC = {'dang': "l.tt IN('cho_ai','dang')", 'cho': "l.tt='cho_duyet'", 'dat': "l.tt='dat'", 'hong': "l.tt='hong'", 'khuon': 'a.la_khuon=1', 'tre': "a.han<>'' AND a.han<? AND l.tt NOT IN('dat','huy')"}
_TU = 'dv_ap a LEFT JOIN dv_tc_luot l ON l.id=a.luot_id LEFT JOIN users p ON p.id=a.phu_id'
_COT = "a.id,a.loai,a.ten,a.luot_id,a.khuon_id,a.phu_id,a.han,a.link,a.la_khuon,a.giu,a.boi,a.created tao,a.updated,COALESCE(l.tt,'') tt,COALESCE(l.vong,0) vong,l.diem,COALESCE(l.loi_nang,0) loi_nang,COALESCE(l.xong,'') xong,COALESCE(p.name,'') ten_phu"


def _bai(db, luot):
    """{mã lượt: bản chốt mới nhất đã xong}. Đang làm lại thì vẫn là bản của vòng trước."""
    return {r[0]: r[1] for r in db.execute("SELECT b.luot_id,b.md FROM dv_tc_buoc b WHERE b.k='chot' AND b.tt='xong' AND b.luot_id IN(SELECT value FROM json_each(?)) AND b.vong=(SELECT MAX(c.vong) FROM dv_tc_buoc c WHERE c.luot_id=b.luot_id AND c.k='chot' AND c.tt='xong')", (json.dumps(luot),))}


def link_cua(db, ds):
    """{mã đơn: [{ten, url, tay}]}: link thợ nộp, rồi link người dùng tự thêm."""
    bai, ra = _bai(db, [a['luot_id'] for a in ds if a['luot_id']]), {}
    for a in ds:
        may = A.san_pham(bai.get(a['luot_id'], ''))
        co = {d['url'] for d in may}
        ra[a['id']] = [d | dict(tay=0) for d in may] + [d | dict(tay=1) for d in A.dang_link(a['link']) if d['url'] not in co]
    return ra


def _them(db, ds):
    lk, nay = link_cua(db, ds), hom_nay()
    for a in ds:
        a['link'] = lk[a['id']]
        a['tre'] = bool(a['han']) and a['han'] < nay and a['tt'] not in ('', 'dat', 'huy')
    return ds


def ds(x):
    """?loai= &tt=dang|cho|dat|hong|tre|khuon &cua=toi &q= &trang= &moi_trang="""
    q, db = x.q, x.db
    R.don_treo(db)
    dk, a = A.pham_vi(x)
    if q.get('loai'):
        dk, a = dk + ' AND a.loai=?', [*a, A.doc_loai(q['loai'])]
    if q.get('cua') == 'toi':
        dk, a = dk + ' AND ? IN(a.boi,a.phu_id)', [*a, x.user['id']]
    if t := chuoi(q.get('q'), 80):
        dk, a = dk + ' AND instr(bo_dau(a.ten),bo_dau(?))>0', [*a, t]
    so = _dem(db, dk, a)
    if t := q.get('tt'):
        if t not in LOC:
            raise Loi('Mục lọc không hợp lệ')
        dk, a = f'{dk} AND {LOC[t]}', [*a, *([hom_nay()] if t == 'tre' else [])]
    moi, trang = M.trang(q)
    r = rows(db.execute(f'SELECT {_COT} FROM {_TU} WHERE {dk} ORDER BY a.id DESC LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi)))
    return dict(ds=_them(db, r), tong=db.execute(f'SELECT COUNT(*) FROM {_TU} WHERE {dk}', a).fetchone()[0], trang=trang, moi_trang=moi, so=so)


def _dem(db, dk, a):
    o = ','.join(f'COALESCE(SUM({c}),0) {k}' for k, c in LOC.items())
    return one(db.execute(f'SELECT COUNT(*) tong,{o} FROM {_TU} WHERE {dk}', (hom_nay(), *a)))


def _so_tho(db):
    """{loại: {dang, cho, hong, dat, ngay1, vong, gio}} trong NGAY_DO ngày, mọi đơn của dự án. ngay1: đạt ngay vòng đầu; gio: giờ từ lúc đặt tới lúc duyệt đạt."""
    tu = cong_ngay(hom_nay(), -NGAY_DO)
    return {r.pop('loai'): r for r in rows(db.execute("""SELECT a.loai,SUM(l.tt IN('cho_ai','dang')) dang,SUM(l.tt='cho_duyet') cho,SUM(l.tt='hong') hong,SUM(l.tt='dat' AND l.xong>=?) dat,SUM(l.tt='dat' AND l.xong>=? AND l.vong=1) ngay1,
        ROUND(AVG(CASE WHEN l.tt='dat' AND l.xong>=? THEN l.vong END),1) vong,ROUND(AVG(CASE WHEN l.tt='dat' AND l.xong>=? THEN (julianday(l.xong)-julianday(l.created))*24 END),1) gio
        FROM dv_ap a JOIN dv_tc_luot l ON l.id=a.luot_id WHERE a.bo=0 GROUP BY a.loai""", (tu,) * 4))}


def tong(x):
    """Cho đầu màn: bốn thợ với việc đang giữ, số đo, khuôn, các ô đề bài riêng; đã nối Claude chưa; người này làm được gì."""
    db = x.db
    sk = {r['ma']: r for r in rows(db.execute(f"SELECT ma,ten,vai_tro,viec_mau,dau_vao,bat FROM dv_tc_skill WHERE ma IN({','.join('?' * len(A.LOAI))})", [v[1] for v in A.LOAI.values()]))}
    so, kh = _so_tho(db), rows(db.execute('SELECT id,loai,ten,luot_id,link,giu FROM dv_ap WHERE la_khuon=1 AND bo=0 ORDER BY id DESC LIMIT ?', (A.SO_KHUON,)))
    lk, trong_ = link_cua(db, kh), dict(dang=0, cho=0, hong=0, dat=0, ngay1=0, vong=None, gio=None)
    ra = []
    for k, (ten, ma, ta) in A.LOAI.items():
        s = sk.get(ma)
        ra.append(dict(ma=k, ten=ten, ta=ta, skill=ma, co=bool(s and s['bat']), tho=s['ten'] if s else '', viec_mau=json.loads(s['viec_mau']) if s else [], dau_vao=json.loads(s['dau_vao']) if s else [], so=so.get(k, trong_),
                       khuon=[dict(id=d['id'], ten=d['ten'], giu=d['giu'], link=lk[d['id']][:1]) for d in kh if d['loai'] == k]))
    ly = dv_tc_mo.ly_do(db)
    nguoi = rows(db.execute('SELECT id,name,active FROM users ORDER BY name'))  # Trung tâm mở màn này không có danh sách người của dự án
    return dict(loai=ra, toi=x.user['id'], nguoi=nguoi, ngay=NGAY_DO, tu_gui=not ly, ly_do=ly, quyen=dict(dat=x.co('ghi'), giao=x.co('hm_giao'), khuon=x.co('hm_duyet') and x.co('ghi'), ql=T.la_ql(x), so=x.co('kpi')))


def mot(x):
    """?id= -> đơn, sản phẩm, bản chốt, kết quả soát, việc người này bấm được."""
    db, i = x.db, A.lay(x, x.q.get('id'))['id']
    a = one(db.execute(f"SELECT {_COT},COALESCE(u.name,'') ten_dat,COALESCE(k.ten,'') ten_khuon FROM {_TU} LEFT JOIN users u ON u.id=a.boi LEFT JOIN dv_ap k ON k.id=a.khuon_id WHERE a.id=?", (i,)))
    l = a['luot_id'] and one(db.execute('SELECT * FROM dv_tc_luot WHERE id=?', (a['luot_id'],)))
    _them(db, [a])
    a['hm_id'] = (db.execute('SELECT id FROM dv_hm WHERE ap_id=? AND bo=0', (i,)).fetchone() or [None])[0]
    sua, ra = A.sua_duoc(x, a), dict(don=a, de='', de_goc='', dau_vao=[], bai='', sua_gi='', soat=[], gop_y='', buoc=[], gui=None)
    thay = LU.thay_het(x) or x.user['id'] in (a['boi'], a['phu_id'])
    if l and thay:  # khuôn thì cả đội xem được sản phẩm, còn đề bài, số liệu và bản chốt chỉ người trong cuộc đọc
        R.don_treo(db, l['id'])
        l = one(db.execute('SELECT * FROM dv_tc_luot WHERE id=?', (l['id'],)))
        a |= {k: l[k] for k in ('tt', 'vong', 'diem', 'loi_nang', 'xong')} | dict(dau=LU.dau(db, l['id']))
        ten = {o['k']: o['ten'] for o in json.loads((db.execute('SELECT dau_vao FROM dv_tc_skill WHERE id=?', (l['skill_id'],)).fetchone() or ['[]'])[0])}
        bs = R.cac_buoc(db, l)
        c = db.execute("SELECT md,sua_gi FROM dv_tc_buoc WHERE luot_id=? AND k='chot' AND tt='xong' ORDER BY vong DESC LIMIT 1", (l['id'],)).fetchone() or ('', '')
        ra |= dict(de=l['de'], de_goc=db.execute('SELECT de FROM dv_ap WHERE id=?', (i,)).fetchone()[0], dau_vao=[dict(k=k, ten=ten.get(k, k), nd=v) for k, v in json.loads(l['dau_vao']).items()], bai=c[0], sua_gi=c[1], gui=dv_tc_mo.xem(db, l),
                   buoc=[dict(k=b['k'], tt=b['tt'], loi=b['loi']) for b in bs], soat=[json.loads(b['kiem']) | dict(ten=R.L.TEN[b['k']]) for b in bs if b['kiem']],
                   gop_y=db.execute('SELECT gop_y FROM dv_tc_vong WHERE luot_id=? AND so=?', (l['id'], l['vong'])).fetchone()[0])
    minh = thay and bool(l) and (l['nguoi'] == x.user['id'] or T.la_ql(x))
    return ra | dict(quyen=dict(sua=sua and (not a['la_khuon'] or x.co('hm_duyet')), duyet=bool(l) and LU.duoc_duyet(x, l), chay=minh and x.co('ghi') and a['tt'] in ('hong', 'cho_ai'), gui=minh and x.co('ghi') and a['tt'] in ('cho_ai', 'dang'), bo=sua and not a['la_khuon'] and (not l or a['tt'] in ('dat', 'huy') or minh),
                                khuon=x.co('hm_duyet') and x.co('ghi') and (bool(a['la_khuon']) or a['tt'] == 'dat'), xem_luot=bool(l) and (l['nguoi'] == x.user['id'] or LU.thay_het(x))))


def so(x):
    """?thang=1..12 -> {chu, dong}: chỉ số các tháng gần đây của dự án thành bảng CSV để dán vào đề bài báo cáo. Chỉ tên chỉ số và con số, không có tên người, tên khách. Chưa nhập thì để trống, không thay bằng 0."""
    n, nay, o, dong = doc_int(x.q.get('thang') or 6, 'Số tháng', 1, 12), hom_nay(), io.StringIO(), 0
    w = csv.writer(o, lineterminator='\n')
    w.writerow(['Tháng', 'Chỉ số', 'Đơn vị', 'Mục tiêu', 'Kết quả', 'Càng thấp càng tốt'])
    trong_ = lambda v: '' if v is None else f'{v:g}' if abs(v) < 1e6 else str(round(v))  # noqa: E731
    for i in range(n - 1, -1, -1):
        th = dv_kpi.lui_thang(nay[:7], i)
        for k in dv_kpi.thang(x.db, th, nay):
            w.writerow([th, k['ten'], k['don_vi'], trong_(k['muc']), trong_(k['thuc']), 'có' if k['nguoc'] else ''])
            dong += 1
    return dict(chu=o.getvalue() if dong else '', dong=dong, luc=bay_gio())
