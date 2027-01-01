"""Ba kiểu xem thêm của Kế hoạch dự án Dịch vụ: Thẻ, Cây việc, Theo người. Chỉ đọc. API ở api_dv_kieu.py.

cot: câu chọn cột của api_dich_vu. dk, a: phạm vi được xem kèm bộ lọc đang chọn. goc, b: phạm vi được xem, chưa lọc.
Mọi con số đếm trên đủ dữ liệu, còn số dòng gửi đi thì có giới hạn và luôn nói còn thiếu bao nhiêu."""
from . import dich_vu as dv, dv_ai_doi, dv_ben_khach as bk, dv_cung_lam as cl, dv_danh_muc, dv_ht as H, dv_quan_ly
from .core import Loi, cong_ngay, hom_nay, rows

TU = 'FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0'
TRE = "h.tt<2 AND h.ben='hp' AND h.han<>'' AND h.han<?"
CAY, NGUOI = 500, 600  # số dòng gửi đi tối đa của Cây việc và Theo người
NHANH = ('nhom', 'gd')


def _hoi(ds):
    return ','.join('?' * len(ds))


def the(db, cot, dk, a, goc, b, trang, moi):
    """{ds, tong, trang, moi}: một trang thẻ, việc gấp và sắp tới hạn trước, việc xong sau cùng. con, con_xong: số việc con trực tiếp người xem được thấy."""
    tong = db.execute(f'SELECT COUNT(*) {TU} WHERE {dk}', a).fetchone()[0]
    trang = min(trang, max(1, -(-tong // moi)))
    ds = rows(db.execute(f"{cot} WHERE {dk} ORDER BY h.tt=3,h.uu DESC,h.han='',h.han,h.id LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    ids = [h['id'] for h in ds]
    con = {i: (n, x) for i, n, x in db.execute(f'SELECT h.cha_id,COUNT(*),SUM(h.tt=3) FROM dv_hm h WHERE {goc} AND h.cha_id IN({_hoi(ids)}) GROUP BY 1', (*b, *ids))} if ids else {}
    for h in ds:
        h['con'], h['con_xong'] = con.get(h['id'], (0, 0))
    return dict(ds=ds, tong=tong, trang=trang, moi=moi)


def _nhanh(db, theo):
    """[{id, ten, cha}] các nhánh gốc theo đúng thứ tự người lập kế hoạch đã xếp."""
    if theo == 'gd':
        return [dict(id=r['id'], ten=r['ten'], cha='') for r in rows(db.execute('SELECT id,ten FROM dv_gd WHERE bo=0 ORDER BY thu_tu,id'))]
    dm = dv_danh_muc.doc(db)
    ten = {d['id']: d['ten'] for d in dm}
    return [dict(id=d['ten'], ten=d['ten'], cha=ten.get(d['cha_id'], '')) for d in dm]


def cay(db, cot, dk, a, goc, b, theo):
    """{theo, nhanh [{id, ten, cha, tong, xong, tre}], ds, tong, thieu}. ds xếp sẵn theo thứ tự cây, mỗi dòng có bac (tầng, từ 1), ng (nhánh gốc), con, con_xong (mọi việc khớp nằm dưới nó).
    Cả nhánh đi theo danh mục, giai đoạn của việc trên cùng. Việc phía trên không khớp bộ lọc vẫn hiện làm nền (nen), không đếm."""
    if theo not in NHANH:
        raise Loi('Cách chia nhánh không hợp lệ')
    khop = {r[0] for r in db.execute(f'SELECT h.id {TU} WHERE {dk}', a)}
    het = {h['id']: h for h in rows(db.execute(f"SELECT h.id,h.cha_id,h.nhom,COALESCE(g.id,0) gd,h.tt,{TRE} tre {TU} WHERE {goc} ORDER BY h.han='',h.han,h.id", (hom_nay(), *b)))}
    hien = set()
    for i in khop:  # thêm các việc phía trên, dừng khi gặp việc đã có nên dữ liệu lỡ thành vòng vẫn dừng
        while i in het and i not in hien:
            hien.add(i)
            i = het[i]['cha_id']
    con, dau = {}, []
    for i, h in het.items():
        if i in hien:
            (con.setdefault(h['cha_id'], []) if h['cha_id'] in hien else dau).append(i)
    xep, qua = {}, set()

    def di(i, bac, ds):
        """Xếp việc i và mọi việc dưới nó vào ds. Trả (tổng, xong, trễ) của cả cụm, chỉ tính việc khớp."""
        qua.add(i)
        dong = dict(id=i, bac=bac)
        ds.append(dong)
        so = [sum(k) for k in zip((0, 0, 0), *(di(c, bac + 1, ds) for c in con.get(i, ()) if c not in qua))]
        dong.update(con=so[0], con_xong=so[1])
        return [n + (i in khop) * m for n, m in zip(so, (1, het[i]['tt'] == dv.XONG, het[i]['tre']))]
    for i in (*dau, *sorted(hien)):  # vòng khép kín không có việc nào trên cùng thì lấy việc nhỏ mã nhất
        if i in qua:
            continue
        n = xep.setdefault(het[i][theo], dict(ds=[], so=[0, 0, 0]))
        n['so'] = [p + q for p, q in zip(n['so'], di(i, 1, n['ds']))]
    biet = {n['id']: (k, n) for k, n in enumerate(_nhanh(db, theo))}
    nhanh, dong = [], []
    for k in sorted(xep, key=lambda k: (not k, biet.get(k, (999,))[0], str(k))):
        n = biet[k][1] if k in biet else dict(id=k, ten=k or '', cha='')
        nhanh.append(n | dict(zip(('tong', 'xong', 'tre'), xep[k]['so'])))
        dong += [d | {'ng': k} for d in xep[k]['ds']]
    gui = dong[:CAY]
    day = {h['id']: h for h in rows(db.execute(f'{cot} WHERE h.id IN({_hoi(gui)})', [d['id'] for d in gui]))} if gui else {}
    return dict(theo=theo, nhanh=nhanh, ds=[day[d['id']] | d | {'nen': d['id'] not in khop} for d in gui], tong=len(khop), thieu=sum(d['id'] in khop for d in dong[CAY:]))


def _ai(h, cung):
    """Các hàng mà việc này nằm vào: từng người làm, hoặc 0 chưa giao, n đội ngoài công ty, k phía khách chưa rõ ai, k<mã> từng người phía khách.
    cung: người phía khách cùng tham gia. Việc đang chờ khách duyệt thì nằm cả ở hàng của người duyệt phía khách."""
    khach = [f'k{i}' for i in dict.fromkeys((h['dt_lam'] if h['ben'] == 'khach' else None, h['dt_duyet'] if h['tt'] == dv.KHACH else None, *cung)) if i]
    if h['ben'] == 'khach':
        return khach if h['dt_lam'] else ['k', *khach]
    return ([f'u{i}' for i in sorted(cl.nhom(h))] or ['a' + h['ai'] if h['ai'] else 'n' if h['lam_ngoai'] else '0']) + khach


def nguoi(db, cot, dk, a, ma, chi=None, het=True):
    """{ky, ten, tu, den, truoc, sau, nay, cot [7 ngày], nguoi, ds, tong, thieu}: việc của từng người trong một tuần, cộng việc trễ từ trước tuần đó và việc chưa có hạn.
    nguoi: [{id, ten, mo, tre, nhieu, o: {ngày|tre|khong: {so, xong, ids}}}], id: 0 chưa giao, u<mã>, n đội ngoài, a<mã> nhân sự AI (kèm ten), k phía khách chưa rõ ai, k<mã> người phía khách (kèm ten). mo: việc chưa xong trong tuần; tre: mọi việc đang trễ.
    chi: chỉ hàng này (u<mã>, k<mã>), vì hàng của người cùng làm sẽ thiếu việc. het: người xem thấy cả dự án thì luôn có hàng Chưa giao."""
    nay = hom_nay()
    if ma and not ma.startswith('20'):
        raise Loi('Chọn một tuần')
    tu, den = H.khoang(ma) if ma else H.khoang(H.ma_ky('tuan', nay))
    if cong_ngay(tu, 6) != den:
        raise Loi('Chọn một tuần')
    dks = f"{dk} AND (h.han>=? AND h.han<=? OR {TRE} OR h.tt<3 AND h.han='')"
    ts = (*a, tu, den, nay)
    gon = rows(db.execute(f"SELECT h.id,h.han,h.tt,h.ben,h.dt_lam,h.dt_duyet,h.lam_id,h.lam_ngoai,h.ai,{cl.COT} {TU} WHERE {dks} ORDER BY h.han NOT BETWEEN ? AND ?,h.han='',h.han,h.tt=3,h.uu DESC,h.id", (*ts, tu, den)))
    gui = {h['id'] for h in gon[:NGUOI]}
    hang = {'0': {}} if het and not chi else {}
    dem, cung = {}, bk.cua_viec(db, [h['id'] for h in gon])
    for h in gon:
        tre = h['tt'] < dv.KHACH and h['ben'] == 'hp' and bool(h['han']) and h['han'] < nay
        o = 'khong' if not h['han'] else h['han'] if tu <= h['han'] <= den else 'tre' if h['han'] < tu else ''
        for k in _ai(h, cung.get(h['id'], ())):
            if chi and k != chi:
                continue
            n = dem.setdefault(k, [0, 0])
            n[0] += h['tt'] < dv.XONG and tu <= h['han'] <= den
            n[1] += tre
            cac = hang.setdefault(k, {})
            if o:
                c = cac.setdefault(o, dict(so=0, xong=0, ids=[]))
                c['so'] += 1
                c['xong'] += h['tt'] == dv.XONG
                c['ids'] += [h['id']] if h['id'] in gui else []
    ten = dict(db.execute(f"SELECT id,ten FROM dv_dt WHERE id IN({_hoi(ma_k)})", ma_k).fetchall()) if (ma_k := [int(k[1:]) for k in hang if k[0] == 'k' and k[1:]]) else {}
    ds = [dict(id=k, ten=dv_ai_doi.ten(k[1:]) if k[0] == 'a' else ten.get(int(k[1:]), '') if k[0] == 'k' and k[1:] else '', mo=(n := dem.get(k, (0, 0)))[0], tre=n[1], nhieu=k[0] == 'u' and n[0] > dv_quan_ly.NHIEU, o=o) for k, o in hang.items()]
    ds.sort(key=lambda r: ('0uank'.index(r['id'][0]), -r['mo'] - r['tre'], r['id']))
    ma = H.ma_ky('tuan', tu)
    return dict(ky=ma, ten=H.ten_ky(ma), tu=tu, den=den, truoc=H.ma_ky('tuan', cong_ngay(tu, -1)), sau=H.ma_ky('tuan', cong_ngay(den, 1)), nay=H.ma_ky('tuan', nay), cot=[cong_ngay(tu, i) for i in range(7)],
                nguoi=ds, tong=len(gon), thieu=len(gon) - len(gui), ds=rows(db.execute(f'{cot} WHERE h.id IN({_hoi(gui)})', list(gui))) if gui else [])
