"""Các câu đọc của kênh LinkedIn lãnh đạo: danh sách, ma trận tuần, nhịp đăng, kết quả. Gọi từ api_dv_nh.py, dv_bai_doc.py.

Nhịp đăng đếm mọi bài của kênh, kể cả bài người đang xem không mở được, để không báo thiếu sai; tên bài thì chỉ gửi bài người đó được xem.
Tuần tính trọn từ thứ Hai tới Chủ nhật, thuộc kỳ có ngày thứ Năm của tuần đó, nên một tuần không bị đếm ở hai tháng."""
import json
from collections import Counter, defaultdict

from . import dv_bai, dv_loc_ky, dv_mkt as M, dv_nh as nh, dv_nh_tuan as T
from .core import Loi, cong_ngay, doc_int, doc_ngay, hom_nay, one, rows

NGAY = 'CASE WHEN b.tt=5 THEN b.dang_ngay ELSE b.ngay END'
IM, SAP = 14, 14  # im: số ngày không có bài thì báo; sap: nhìn trước bao nhiêu ngày để tìm ngày trống
DU_BAI = 4        # dưới từng này bài đã đăng thì chưa so cơ cấu
TUAN_TOI_DA = 53


def _o(ds):
    return json.dumps(list(ds))


def _them(db, ds):
    """Thêm chu (tên chủ kênh), thu dạng danh sách, tuyen [{id, ten, tl}]."""
    ten = dict(db.execute('SELECT id,ten FROM dv_dt WHERE id IN(SELECT value FROM json_each(?))', (_o({k['chu_dt'] for k in ds if k['chu_dt']}),)).fetchall())
    tuyen = defaultdict(list)
    for t in rows(db.execute('SELECT id,nh_id,ten,tl FROM dv_nh_tuyen WHERE bo=0 AND nh_id IN(SELECT value FROM json_each(?)) ORDER BY thu_tu,id', (_o(k['id'] for k in ds),))):
        tuyen[t.pop('nh_id')].append(t)
    for k in ds:
        k['chu'] = ten.get(k['chu_dt'], '') if k['chu_dt'] else k['chu_ten']
        k['thu'] = [int(i) for i in k['thu'].split(',') if i]
        k['tuyen'] = tuyen[k['id']]
    return ds


def _kenh(x, id_=None):
    dk, a = nh.pham_vi(x)
    return _them(x.db, rows(x.db.execute(f"SELECT k.* FROM dv_nh k WHERE {dk}{' AND k.id=?' if id_ else ''} ORDER BY k.lop,k.ma,k.id LIMIT {nh.TOI_DA}", (*a, *([id_] if id_ else [])))))


def ds(x):
    """Mọi kênh người này thấy (tối đa 60), kèm nhịp tuần này và cảnh báo → {ds, lop, tt, so}"""
    d = _kenh(x)
    nhip = {k['id']: k for k in _nhip(x.db, d, *_tuan_nay())}
    for k in d:
        n = nhip[k['id']]
        k |= dict(nut=nh.duoc_lam(k, x.user), dang=n['tuan'][0]['dang'], lich=n['tuan'][0]['lich'], canh=n['canh'], cho=n['cho'], tre=n['tre'])
        for cot in ('bo', 'mau', 'created', 'ky_nd', 'ky_link'):
            k.pop(cot)
    so = Counter(k['tt'] for k in d)
    return {'ds': d, 'lop': nh.LOP, 'tt': nh.TT, 'so': dict(tong=len(d), soan=so[nh.SOAN], cho=so[nh.CHO], duyet=so[nh.DUYET], dung=so[nh.DUNG], canh=sum(bool(k['canh']) for k in d))}


def _tuan_nay():
    t = T.dau_tuan(hom_nay())
    return [t], t, cong_ngay(t, 6)


def mot(x):
    k = _kenh(x, nh.lay(x, x.q.get('id'))['id'])[0]
    dk, a = dv_bai.pham_vi(x)
    k |= dict(nut=nh.duoc_lam(k, x.user), nhip=_nhip(x.db, [k], *_ky({}))[0], lich_su=M.ds_nk(x.db, 'nh', k['id']),
              bai=rows(x.db.execute(f"SELECT b.id,b.ten,b.kenh,b.tt,{NGAY} ngay FROM dv_bai b WHERE {dk} AND b.nh_id=? ORDER BY {NGAY}='' DESC,{NGAY} DESC,b.id DESC LIMIT 10", (*a, k['id']))))
    k.pop('bo')
    return k


# ---------- Cho hộp soạn và chi tiết bài ----------
def chon(x):
    """Kênh để chọn trong hộp soạn bài, để lọc Lịch nội dung."""
    return [{c: k[c] for c in ('id', 'ma', 'ten', 'tt', 'giong', 'rao', 'viet_id', 'duyet_id', 'gio', 'tuyen')} for k in _kenh(x)]


def cua_bai(db, b):
    """Kênh lãnh đạo của một bài. Người thấy bài thì thấy giọng điệu, rào chắn để viết, duyệt cho đúng."""
    if not b['nh_id']:
        return None
    k = one(db.execute('SELECT id,ma,ten,tt,giong,rao,bo FROM dv_nh WHERE id=?', (b['nh_id'],)))
    if not k or k.pop('bo'):
        return None
    t = one(db.execute('SELECT ten FROM dv_nh_tuyen WHERE id=?', (b['tuyen_id'],))) if b['tuyen_id'] else None
    return k | {'tuyen': t['ten'] if t else ''}


# ---------- Ma trận tuần ----------
def ma_tran(x):
    """?tu=<một ngày trong tuần đầu> &so=1..8 (mặc định 4) → {tu, den, kenh, tuan [{tu, den, truc, qua, o {mã kênh: {goc, da_tao, bai [{id, ten, tt, ngay}], khac, trong}}}]}
    khac: số bài của kênh mà người này không mở được. trong: tuần sắp tới mà kênh chưa có bài."""
    db, nay = x.db, hom_nay()
    tu, so = T.dau_tuan(doc_ngay(x.q.get('tu') or nay, 'Tuần')), doc_int(x.q.get('so') or 4, 'Số tuần', 1, 8)
    den, kenh = cong_ngay(tu, so * 7 - 1), _kenh(x)
    ma = _o(k['id'] for k in kenh)
    truc = dict(db.execute('SELECT tuan,truc FROM dv_nh_tuan WHERE tuan BETWEEN ? AND ?', (tu, den)).fetchall())
    goc = {(r[0], r[1]): (r[2], bool(r[3])) for r in db.execute('SELECT tuan,nh_id,goc,EXISTS(SELECT 1 FROM dv_bai b WHERE b.id=bai_id AND b.bo=0) FROM dv_nh_o WHERE tuan BETWEEN ? AND ? AND nh_id IN(SELECT value FROM json_each(?))', (tu, den, ma))}
    dk, a = dv_bai.pham_vi(x)
    bai, khac = defaultdict(list), Counter()
    for b in rows(db.execute(f'SELECT b.id,b.ten,b.tt,b.nh_id,{NGAY} ngay,({dk}) thay FROM dv_bai b WHERE b.bo=0 AND b.nh_id IN(SELECT value FROM json_each(?)) AND {NGAY} BETWEEN ? AND ? ORDER BY 5,b.id LIMIT 1000', (*a, ma, tu, den))):
        o = (T.dau_tuan(b['ngay']), b.pop('nh_id'))
        if b.pop('thay'):
            bai[o].append(b)
        else:
            khac[o] += 1
    kq = []
    for i in range(so):
        t = cong_ngay(tu, i * 7)
        sap = cong_ngay(t, 6) >= nay and t <= cong_ngay(nay, SAP)
        kq.append(dict(tu=t, den=cong_ngay(t, 6), truc=truc.get(t, ''), qua=cong_ngay(t, 6) < nay, o={
            k['id']: dict(goc=goc.get((t, k['id']), ('',))[0], da_tao=goc.get((t, k['id']), ('', False))[1], bai=bai[t, k['id']], khac=khac[t, k['id']], trong=bool(sap and k['tu_bai'] and k['tt'] != nh.DUNG and not bai[t, k['id']] and not khac[t, k['id']])) for k in kenh}))
    return {'tu': tu, 'den': den, 'kenh': [{c: k[c] for c in ('id', 'ma', 'ten', 'lop', 'tt', 'tu_bai', 'den_bai')} for k in kenh], 'tuan': kq, 'sua': x.co('hm_giao') and x.co('ghi')}


# ---------- Nhịp đăng ----------
def _ky(q):
    """(các tuần của kỳ, ngày đầu, ngày cuối). Không gửi tg thì là tháng này."""
    a, b = dv_loc_ky.doc(q if q.get('tg') else {'tg': hom_nay()[:7]})
    t = T.dau_tuan(a)
    if cong_ngay(t, 3) < a:
        t = cong_ngay(t, 7)
    ds_tuan = []
    while cong_ngay(t, 3) <= b:
        ds_tuan.append(t)
        t = cong_ngay(t, 7)
        if len(ds_tuan) > TUAN_TOI_DA:
            raise Loi('Chọn kỳ dài nhất là một năm')
    ds_tuan = ds_tuan or [T.dau_tuan(a)]
    return ds_tuan, ds_tuan[0], cong_ngay(ds_tuan[-1], 6)


def _nhip(db, kenh, tuan, tu, den):
    nay = hom_nay()
    im, sap = cong_ngay(nay, -IM + 1), cong_ngay(nay, SAP)
    dang, tuyen, lich, coi, cho, tre, moi = Counter(), Counter(), Counter(), set(), Counter(), Counter(), set()
    ma = _o(k['id'] for k in kenh)
    for r in rows(db.execute('SELECT nh_id,tuyen_id,dang_ngay ngay,COUNT(*) n FROM dv_bai WHERE bo=0 AND tt=5 AND nh_id IN(SELECT value FROM json_each(?)) AND dang_ngay BETWEEN ? AND ? GROUP BY 1,2,3', (ma, min(tu, im), max(den, nay)))):
        coi.add((r['nh_id'], r['ngay']))
        if r['ngay'] >= im:
            moi.add(r['nh_id'])
        if tu <= r['ngay'] <= den:
            dang[r['nh_id'], T.dau_tuan(r['ngay'])] += r['n']
            tuyen[r['nh_id'], r['tuyen_id']] += r['n']
    for r in rows(db.execute('SELECT nh_id,tt,ngay,COUNT(*) n FROM dv_bai WHERE bo=0 AND tt<5 AND nh_id IN(SELECT value FROM json_each(?)) GROUP BY 1,2,3', (ma,))):
        cho[r['nh_id']] += r['n'] if r['tt'] == dv_bai.CHO else 0
        if r['ngay']:
            coi.add((r['nh_id'], r['ngay']))
            lich[r['nh_id'], T.dau_tuan(r['ngay'])] += r['n'] if r['ngay'] >= nay else 0
            tre[r['nh_id']] += r['n'] if r['ngay'] < nay else 0
    kq = []
    for k in kenh:
        i, mo = k['id'], T.dau_tuan(k['created'][:10])
        w = []
        for t in tuan:
            n, cuoi = dang[i, t], cong_ngay(t, 6)
            tt = 'du' if n and n >= k['tu_bai'] else 'chua_mo' if t < mo and not n else 'nghi' if k['tt'] == nh.DUNG or not k['tu_bai'] else 'thieu' if cuoi < nay else 'dang' if t <= nay else 'toi'
            w.append(dict(tu=t, den=cuoi, dang=n, lich=lich[i, t], tt=tt))
        co_cau = [dict(t, so=tuyen[i, t['id']]) for t in k['tuyen']]
        gan = sum(t['so'] for t in co_cau)
        for t in co_cau:
            t['thuc'] = round(t['so'] / gan * 100) if gan else 0
        tong, qua = sum(v['dang'] for v in w), [v for v in w if v['tt'] in ('du', 'thieu')]
        trong = [n for j in range(SAP) if (n := cong_ngay(nay, j)) <= sap and (i, n) not in coi and str(_thu(n)) in _lich(k)] if k['tt'] != nh.DUNG else []
        canh = []
        if k['tt'] in (nh.SOAN, nh.CHO):
            canh.append(dict(loai='ho_so', nd='Hồ sơ kênh chưa được chủ kênh duyệt'))
        if k['tt'] != nh.DUNG:
            if k['tu_bai'] and i not in moi and k['created'][:10] <= im:
                canh.append(dict(loai='im', nd='Hai tuần nay chưa đăng bài nào'))
            if tre[i]:
                canh.append(dict(loai='tre', nd=f'{tre[i]} bài đã quá ngày đăng'))
        kq.append(dict(id=i, ma=k['ma'], ten=k['ten'], lop=k['lop'], tt=k['tt'], tu_bai=k['tu_bai'], den_bai=k['den_bai'], tuan=w, dang=tong, dat=sum(v['tt'] == 'du' for v in qua), qua=len(qua), co_cau=co_cau, du=gan >= DU_BAI, gan=gan, chua_tuyen=tong - gan, cho=cho[i], tre=tre[i], trong=trong[:4], canh=canh))
    return kq


def _thu(ngay):
    return (T.dt.date.fromisoformat(ngay)).weekday()


def _lich(k):
    return {str(i) for i in k['thu']}


def nhip(x):
    """?tg=<kỳ> (mặc định tháng này) → {tu, den, ds [{id, ma, ten, tuan [{tu, den, dang, lich, tt}], dang, dat, qua, co_cau [{id, ten, tl, so, thuc}], du, cho, tre, trong, canh}]}"""
    tuan, tu, den = _ky(x.q)
    return {'tu': tu, 'den': den, 'du_bai': DU_BAI, 'ds': _nhip(x.db, _kenh(x), tuan, tu, den)}


# ---------- Kết quả ----------
_TONG = """COUNT(*) bai, COUNT(s.bai_id) da_nhap, SUM(s.hien) hien, SUM(s.tuong) tuong, SUM(s.binh) binh, SUM(s.chia) chia, SUM(s.bam) bam,
    SUM(CASE WHEN s.hien>0 AND s.tuong IS NOT NULL THEN s.tuong END)*100.0/SUM(CASE WHEN s.tuong IS NOT NULL AND s.hien>0 THEN s.hien END) tl"""


def ket_qua(x):
    """?tg= &nh= &trang= &moi_trang= → {ds, tong, trang, moi, so, theo_kenh, theo_tuyen}. Chỉ gồm bài người này được xem. Số chưa nhập là null."""
    db, q, (dk, a), (dkk, ak) = x.db, x.q, dv_bai.pham_vi(x), nh.pham_vi(x)
    k, akk = dv_loc_ky.loc(q, 'b.dang_ngay')
    tu = f'FROM dv_bai b JOIN dv_nh k ON k.id=b.nh_id LEFT JOIN dv_nh_so s ON s.bai_id=b.id LEFT JOIN dv_nh_tuyen t ON t.id=b.tuyen_id WHERE {dk} AND {dkk} AND b.tt=5{k}'
    a = [*a, *ak, *akk]
    if q.get('nh'):
        tu += ' AND b.nh_id=?'
        a.append(doc_int(q['nh'], 'Kênh'))
    moi, trang = M.trang(q)
    so = one(db.execute(f'SELECT {_TONG} {tu}', a))
    d = rows(db.execute(f"""SELECT b.id,b.ten,b.tt,b.link,b.dang_ngay,b.viet_id,b.nh_id,k.ma,k.ten nh,COALESCE(t.ten,'') tuyen,s.hien,s.tuong,s.binh,s.chia,s.bam,s.ngay so_ngay,s.updated so_updated,
        CASE WHEN s.hien>0 THEN s.tuong*100.0/s.hien END tl {tu} ORDER BY s.tuong IS NULL,s.tuong DESC,s.bai_id IS NULL,b.dang_ngay DESC,b.id DESC LIMIT ? OFFSET ?""", (*a, moi, (trang - 1) * moi)))
    for b in d:
        b['nhap'] = T.duoc_nhap(b, x.user)
    return {'ds': d, 'tong': so['bai'], 'trang': trang, 'moi': moi, 'so': so,
            'theo_kenh': rows(db.execute(f'SELECT b.nh_id id,k.ma,k.ten,{_TONG} {tu} GROUP BY b.nh_id ORDER BY SUM(s.tuong) IS NULL,SUM(s.tuong) DESC,k.ma LIMIT {nh.TOI_DA}', a)),
            'theo_tuyen': rows(db.execute(f"SELECT b.tuyen_id id,k.ma,COALESCE(t.ten,'') ten,{_TONG} {tu} GROUP BY b.nh_id,b.tuyen_id ORDER BY SUM(s.tuong) IS NULL,SUM(s.tuong) DESC,k.ma LIMIT 100", a))}
