"""Kế hoạch theo cả hợp đồng, năm, quý, tháng, tuần, ngày của dự án Dịch vụ, và đối chiếu kỳ đó với điều khoản hợp đồng. API ở api_dv_ke_ky.py.

Hạng mục thuộc kỳ chứa ngày hạn, nên cộng các kỳ con luôn bằng kỳ lớn. Hạng mục đã bắt đầu mà hạn ở sau kỳ thì liệt kê riêng (keo), không cộng vào số của kỳ.
Việc nằm trong nhau nhiều tầng: tổ tiên có hạn ngoài kỳ mà có việc trong kỳ thì vẫn hiện làm dòng đầu (nen), không đếm. Danh mục tính theo tổ tiên cao nhất mà người xem thấy.
Cả hợp đồng: mọi việc của dự án tới hạn trong thời hạn hợp đồng, chia theo quý, đối chiếu điều khoản của riêng hợp đồng đó. Xem dv_ky_hd.py.
Số cam kết, đã giao, nghiệm thu đọc thẳng từ dv_hd_ky, không tính lại ở đây. Không có số tiền nào."""
import datetime as dt

from . import dich_vu as dv, dv_danh_muc, dv_hd_ky as K, dv_ht as H, dv_ky_hd as HD, dv_mkt as M
from .core import cong_ngay, doc_ngay, hom_nay, rows

LOAI = {'nam': 'Năm', 'quy': 'Quý', 'thang': 'Tháng', 'tuan': 'Tuần', 'ngay': 'Ngày'}
CON = {'nam': 'quy', 'quy': 'thang', 'thang': 'tuan'}
THU = ('Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật')
DONG, KEO = 400, 60  # số dòng trả về tối đa trong kỳ, và kéo qua kỳ
TU = 'FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0'


def _ten_ngay(n):
    return f'{THU[dt.date.fromisoformat(n).weekday()]}, {n[8:]}/{n[5:7]}'


def _con(loai, tu, den):
    """Các kỳ con. Tuần nằm vắt hai tháng thì cắt theo tháng, để không đếm một việc hai lần. Ngày thì không chia nữa."""
    if loai == 'ngay':
        return [dict(ma=tu, ten=_ten_ngay(tu), tu=tu, den=den)]
    if loai == 'tuan':
        return [dict(ma=(n := cong_ngay(tu, i)), ten=_ten_ngay(n), tu=n, den=n) for i in range(7)]
    ra, ngay = [], tu
    while ngay <= den:
        ma = H.ma_ky(CON[loai], ngay)
        cuoi = min(H.khoang(ma)[1], den)
        ra.append(dict(ma=ma, ten=f'Tuần {int(ma[6:])} ({ngay[8:]}/{ngay[5:7]} đến {cuoi[8:]}/{cuoi[5:7]})' if loai == 'thang' else H.ten_ky(ma), tu=ngay, den=cuoi))
        ngay = cong_ngay(cuoi, 1)
    return ra


def _dem(ds):
    return dict(tong=len(ds), xong=sum(h['tt'] == dv.XONG for h in ds), tre=sum(h['tre'] for h in ds))


def _khung(db, loai, ma):
    """Khung của kỳ: loai, ky, ten, tu, den, truoc, sau, nay, con_loai, con. Cả hợp đồng thì thêm cac_hd, thieu_den; chưa có hợp đồng hiệu lực thì ky là ''."""
    if loai == 'hd':
        cac = HD.ds(db)
        k = dict(loai='hd', ky='', ten='Cả hợp đồng', tu='', den='', truoc='', sau='', nay='', con_loai='quy', con=[], thieu_den=False, cac_hd=[dict(ma=h['ma'], ten=h['ten']) for h in cac])
        if not cac and not ma:
            return k
        h = HD.tim(cac, ma)
        con_loai, con = HD.chia(h['tu'], h['den'])
        return k | dict(ky=h['ma'], nay=h['ma'], ten=h['ten'], tu=h['tu'], den=h['den'], con_loai=con_loai, con=con, thieu_den=h['thieu'])
    if loai == 'ngay':
        n = doc_ngay(ma or hom_nay(), 'Ngày')
        return dict(loai=loai, ky=n, ten=f'{_ten_ngay(n)}/{n[:4]}', tu=n, den=n, truoc=cong_ngay(n, -1), sau=cong_ngay(n, 1), nay=hom_nay(), con_loai='ngay', con=_con(loai, n, n))
    ma = H.ma_ky(loai, H.khoang(ma)[0] if ma else hom_nay())
    tu, den = H.khoang(ma)
    return dict(loai=loai, ky=ma, ten=H.ten_ky(ma), tu=tu, den=den, truoc=H.ma_ky(loai, cong_ngay(tu, -1)), sau=H.ma_ky(loai, cong_ngay(den, 1)), nay=H.ma_ky(loai, hom_nay()), con_loai=CON.get(loai, 'ngay'), con=_con(loai, tu, den))


def _cha(db, dk, a, goc, b, tu, den):
    """{mã: (việc cha, danh mục)} của mọi tổ tiên mà các việc trong kỳ có và người xem được thấy. UNION bỏ dòng trùng nên dữ liệu lỡ thành vòng vẫn dừng."""
    return {i: (c, n) for i, c, n in db.execute(f"""SELECT h.id,h.cha_id,h.nhom FROM dv_hm h WHERE {goc} AND h.id IN(
        WITH RECURSIVE t(i) AS (SELECT h.cha_id {TU} WHERE {dk} AND h.han>=? AND h.han<=? AND h.cha_id IS NOT NULL UNION SELECT p.cha_id FROM t JOIN dv_hm p ON p.id=t.i WHERE p.bo=0 AND p.cha_id IS NOT NULL) SELECT i FROM t)""", (*b, *a, tu, den))}


def _to_tien(h, cha):
    """Mã các tổ tiên, gần trước xa sau. Gặp vòng thì dừng."""
    ra, i = [], h['cha_id']
    while i in cha and i not in ra and i != h['id']:
        ra.append(i)
        i = cha[i][0]
    return ra


def ky(db, cot, dk, a, goc, b, loai, ma):
    """Một kỳ: số chung, từng kỳ con, từng danh mục, và các dòng việc. cot, dk, a: câu chọn cột và bộ lọc của api_dich_vu; goc, b: phạm vi được xem, chưa lọc."""
    nay, k = hom_nay(), _khung(db, M.doc_chon(loai or 'thang', {'hd', *LOAI}, 'Loại kỳ'), ma)
    tu, den = k['tu'], k['den']
    if not k['ky']:
        return k | dict(nhom=[], so=_dem([]), ds=[], thieu=0, keo=[], khong_han=0)
    gon = rows(db.execute(f"SELECT h.id,h.han,h.tt,h.ben,h.nhom,h.cha_id,h.tt<2 AND h.ben='hp' AND h.han<? tre {TU} WHERE {dk} AND h.han>=? AND h.han<=?", (nay, *a, tu, den)))
    for c in k['con']:
        c.update(_dem([h for h in gon if c['tu'] <= h['han'] <= c['den']]), nay=c['tu'] <= nay <= c['den'])
    dm = dv_danh_muc.doc(db)
    ten_cha = {d['id']: d['ten'] for d in dm}
    vt = {d['ten']: (i, ten_cha.get(d['cha_id'], '')) for i, d in enumerate(dm)}
    cha = _cha(db, dk, a, goc, b, tu, den)
    theo = {}
    for h in gon:  # việc con đi theo danh mục của tổ tiên cao nhất, để một nhánh không bị tách ra nhiều nơi
        tren = _to_tien(h, cha)
        theo.setdefault(cha[tren[-1]][1] if tren else h['nhom'], []).append(h)
    nhom = [dict(ten=t, cha=vt.get(t, (0, ''))[1]) | _dem(ds) for t, ds in sorted(theo.items(), key=lambda r: (not r[0], vt.get(r[0], (999,))[0], r[0]))]
    ds = rows(db.execute(f"{cot} WHERE {dk} AND h.han>=? AND h.han<=? ORDER BY h.han,h.uu DESC,h.id LIMIT {DONG}", (*a, tu, den)))
    ngoai = sorted({i for h in ds for i in _to_tien(h, cha)} - {h['id'] for h in ds})
    nen = [h | {'nen': True} for h in rows(db.execute(f"{cot} WHERE h.id IN({','.join('?' * len(ngoai))})", ngoai))] if ngoai else []
    return k | dict(nhom=nhom, so=_dem(gon), ds=ds + nen, thieu=max(0, len(gon) - len(ds)),
                keo=rows(db.execute(f"{cot} WHERE {dk} AND h.tu<>'' AND h.tu<=? AND h.han>? AND h.tt<3 ORDER BY h.han,h.id LIMIT {KEO}", (*a, den, den))),
                khong_han=db.execute(f"SELECT COUNT(*) {TU} WHERE {dk} AND h.han='' AND h.tt<3", a).fetchone()[0])


def _o(d, theo, ghi, nay, tu, den):
    """Cam kết của điều khoản trong khoảng này: cộng các kỳ của điều khoản chạm vào khoảng. None khi không có kỳ nào."""
    if not K.cam_ket(d) or not d['chu_ky'] and not (d['han'] and tu <= d['han'] <= den):
        return None
    ch = K.chuoi_ban(d, theo)
    # hỏi từng năm một, vì cac_ky chỉ trả 60 kỳ gần nhất, hợp đồng dài theo tuần thì thiếu
    cac = dict.fromkeys(k for n in range(int(tu[:4]), int(den[:4]) + 1) for k in K.cac_ky(d['chu_ky'], max(tu, f'{n}-01-01'), min(den, f'{n}-12-31')))
    o = [v for k in cac if (v := K.lay_o(ch, k, ghi, nay)) and v['tt'] != 'khong']
    if not o:
        return None
    cong = lambda k: None if all(v[k] is None for v in o) else round(sum(v[k] or 0 for v in o), 2)  # noqa: E731
    return dict(thieu=sum(v['giao'] is None and v['a'] <= nay for v in o), so_ky=len(o), ten=H.ten_ky(o[0]['ky']) if len(o) == 1 else f'{len(o)} kỳ', cam=None if any(v['cam'] is None for v in o) else cong('cam'), giao=cong('giao'), nhan=cong('nhan'), chu=o[0]['chu'] if len(o) == 1 else '', muc=o[0]['muc'] if len(o) == 1 else 'xam')


def dieu_khoan(db, tu, den, goc=None):
    """[(điều khoản, dòng đối chiếu)] phải làm trong khoảng này, theo thứ tự hợp đồng. Bỏ nhóm thanh toán và phần khách làm. goc: chỉ hợp đồng gốc này và phụ lục của nó."""
    nay, (tat, theo, ghi) = hom_nay(), K.tat(db)
    viec = {}
    for i, tt in db.execute("SELECT dk_id,tt FROM dv_hm WHERE bo=0 AND dk_id IS NOT NULL AND han>=? AND han<=?", (tu, den)):
        viec.setdefault(i, []).append(tt)
    ra = []
    for d in tat:
        if goc and d['goc_id'] != goc or d['ben'] == 'khach' or d['nhom'] == 'thanh_toan' or not (K.cam_ket(d) or d['nhom'] == 'pham_vi') or d['bd'] > den or d['kt'] and d['kt'] < tu:
            continue
        tts = [t for c in K.chuoi_ban(d, theo, True) for t in viec.get(c['id'], ())]
        o = _o(d, theo, ghi, nay, tu, den)
        if not tts and not o and (d['chu_ky'] or d['han']):  # việc một lần có hạn ở kỳ khác, hoặc kỳ này thỏa thuận không làm
            continue
        ra.append((d, dict(id=d['id'], so=d['so'], ten=d['ten'], hd=d['hd_so'] or d['hd_ten'], don_vi=d['don_vi'], chu_ky=H.CHU_KY[d['chu_ky']] if d['chu_ky'] else '', tong=len(tts), xong=sum(t == dv.XONG for t in tts), o=o)))
    return ra


def doi_chieu(db, tu, den, goc=None):
    """{co, dk [...], chua_viec, chua_gan, ngoai [...]} của cả dự án, không theo bộ lọc đang chọn, để không báo thiếu oan. goc: điều khoản của riêng hợp đồng này."""
    ra = [v for _, v in dieu_khoan(db, tu, den, goc)]
    dk = "bo=0 AND ben='hp' AND dk_id IS NULL AND han>=? AND han<=?"
    ra.sort(key=lambda d: d['tong'] > 0)
    return dict(co=bool(ra) or any(d['hl'] for d in K.nap(db)[0]), dk=ra[:100], tong=len(ra), chua_viec=sum(not d['tong'] for d in ra), chua_gan=db.execute(f'SELECT COUNT(*) FROM dv_hm WHERE {dk}', (tu, den)).fetchone()[0],
                ngoai=rows(db.execute(f'SELECT id,ten,han FROM dv_hm WHERE {dk} ORDER BY han,id LIMIT 8', (tu, den))))
