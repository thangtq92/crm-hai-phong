"""Kế hoạch theo năm, quý, tháng, tuần của dự án Dịch vụ, và đối chiếu kỳ đó với điều khoản hợp đồng. API ở api_dv_ke_ky.py.

Hạng mục thuộc kỳ chứa ngày hạn, nên cộng các kỳ con luôn bằng kỳ lớn. Hạng mục đã bắt đầu mà hạn ở sau kỳ thì liệt kê riêng (keo), không cộng vào số của kỳ.
Việc cha có hạn ngoài kỳ mà có việc con trong kỳ thì vẫn hiện làm dòng đầu (nen), không đếm.
Số cam kết, đã giao, nghiệm thu đọc thẳng từ dv_hd_ky, không tính lại ở đây. Không có số tiền nào."""
from . import dich_vu as dv, dv_danh_muc, dv_hd_ky as K, dv_ht as H, dv_mkt as M
from .core import cong_ngay, hom_nay, rows

LOAI = {'nam': 'Năm', 'quy': 'Quý', 'thang': 'Tháng', 'tuan': 'Tuần'}
CON = {'nam': 'quy', 'quy': 'thang', 'thang': 'tuan'}
THU = ('Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật')
DONG, KEO = 400, 60  # số dòng trả về tối đa trong kỳ, và kéo qua kỳ
TU = 'FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0'


def _con(loai, tu, den):
    """Các kỳ con. Tuần nằm vắt hai tháng thì cắt theo tháng, để không đếm một việc hai lần."""
    if loai == 'tuan':
        return [dict(ma=(n := cong_ngay(tu, i)), ten=f'{THU[i]}, {n[8:]}/{n[5:7]}', tu=n, den=n) for i in range(7)]
    ra, ngay = [], tu
    while ngay <= den:
        ma = H.ma_ky(CON[loai], ngay)
        cuoi = min(H.khoang(ma)[1], den)
        ra.append(dict(ma=ma, ten=f'Tuần {int(ma[6:])} ({ngay[8:]}/{ngay[5:7]} đến {cuoi[8:]}/{cuoi[5:7]})' if loai == 'thang' else H.ten_ky(ma), tu=ngay, den=cuoi))
        ngay = cong_ngay(cuoi, 1)
    return ra


def _dem(ds):
    return dict(tong=len(ds), xong=sum(h['tt'] == dv.XONG for h in ds), tre=sum(h['tre'] for h in ds))


def ky(db, cot, dk, a, goc, b, loai, ma):
    """Một kỳ: số chung, từng kỳ con, từng danh mục, và các dòng việc. cot, dk, a: câu chọn cột và bộ lọc của api_dich_vu; goc, b: phạm vi được xem, chưa lọc."""
    loai, nay = M.doc_chon(loai or 'thang', LOAI, 'Loại kỳ'), hom_nay()
    tu, den = H.khoang(ma) if ma else H.khoang(H.ma_ky(loai, nay))
    ma = H.ma_ky(loai, tu)
    tu, den = H.khoang(ma)
    gon = rows(db.execute(f"SELECT h.id,h.han,h.tt,h.ben,h.nhom,h.cha_id,h.tt<2 AND h.ben='hp' AND h.han<? tre {TU} WHERE {dk} AND h.han>=? AND h.han<=?", (nay, *a, tu, den)))
    con = _con(loai, tu, den)
    for c in con:
        c.update(_dem([h for h in gon if c['tu'] <= h['han'] <= c['den']]), nay=c['tu'] <= nay <= c['den'])
    dm = dv_danh_muc.doc(db)
    ten_cha = {d['id']: d['ten'] for d in dm}
    vt = {d['ten']: (i, ten_cha.get(d['cha_id'], '')) for i, d in enumerate(dm)}
    cha = dict(db.execute(f'SELECT h.id,h.nhom FROM dv_hm h WHERE {goc} AND h.id IN(SELECT cha_id FROM dv_hm WHERE bo=0)', b).fetchall())
    theo = {}
    for h in gon:  # việc con đi theo danh mục của việc cha, để hai cấp không bị tách ra hai nơi
        theo.setdefault(cha.get(h['cha_id'], h['nhom']), []).append(h)
    nhom = [dict(ten=t, cha=vt.get(t, (0, ''))[1]) | _dem(ds) for t, ds in sorted(theo.items(), key=lambda r: (not r[0], vt.get(r[0], (999,))[0], r[0]))]
    ds = rows(db.execute(f"{cot} WHERE {dk} AND h.han>=? AND h.han<=? ORDER BY h.han,h.uu DESC,h.id LIMIT {DONG}", (*a, tu, den)))
    ngoai = sorted({h['cha_id'] for h in ds if h['cha_id'] in cha} - {h['id'] for h in ds})
    nen = [h | {'nen': True} for h in rows(db.execute(f"{cot} WHERE h.id IN({','.join('?' * len(ngoai))})", ngoai))] if ngoai else []
    return dict(loai=loai, ky=ma, ten=H.ten_ky(ma), tu=tu, den=den, truoc=H.ma_ky(loai, cong_ngay(tu, -1)), sau=H.ma_ky(loai, cong_ngay(den, 1)), nay=H.ma_ky(loai, nay), con_loai=CON.get(loai, 'ngay'), con=con, nhom=nhom,
                so=_dem(gon), ds=ds + nen, thieu=max(0, len(gon) - len(ds)),
                keo=rows(db.execute(f"{cot} WHERE {dk} AND h.tu<>'' AND h.tu<=? AND h.han>? AND h.tt<3 ORDER BY h.han,h.id LIMIT {KEO}", (*a, den, den))),
                khong_han=db.execute(f"SELECT COUNT(*) {TU} WHERE {dk} AND h.han='' AND h.tt<3", a).fetchone()[0])


def _o(d, theo, ghi, nay, tu, den):
    """Cam kết của điều khoản trong khoảng này: cộng các kỳ của điều khoản chạm vào khoảng. None khi không có kỳ nào."""
    if not K.cam_ket(d) or not d['chu_ky'] and not (d['han'] and tu <= d['han'] <= den):
        return None
    ch = K.chuoi_ban(d, theo)
    o = [v for k in K.cac_ky(d['chu_ky'], tu, den) if (v := K.lay_o(ch, k, ghi, nay)) and v['tt'] != 'khong']
    if not o:
        return None
    cong = lambda k: None if all(v[k] is None for v in o) else round(sum(v[k] or 0 for v in o), 2)  # noqa: E731
    return dict(so_ky=len(o), ten=H.ten_ky(o[0]['ky']) if len(o) == 1 else f'{len(o)} kỳ', cam=None if any(v['cam'] is None for v in o) else cong('cam'), giao=cong('giao'), nhan=cong('nhan'), chu=o[0]['chu'] if len(o) == 1 else '', muc=o[0]['muc'] if len(o) == 1 else 'xam')


def doi_chieu(db, tu, den):
    """{dk [...], chua_viec, chua_gan, ngoai [...]} của cả dự án, không theo bộ lọc đang chọn, để không báo thiếu oan. Bỏ nhóm thanh toán và phần khách làm."""
    nay, (tat, theo, ghi) = hom_nay(), K.tat(db)
    viec = {}
    for i, tt in db.execute("SELECT dk_id,tt FROM dv_hm WHERE bo=0 AND dk_id IS NOT NULL AND han>=? AND han<=?", (tu, den)):
        viec.setdefault(i, []).append(tt)
    ra = []
    for d in tat:
        if d['ben'] == 'khach' or d['nhom'] == 'thanh_toan' or not (K.cam_ket(d) or d['nhom'] == 'pham_vi') or d['bd'] > den or d['kt'] and d['kt'] < tu:
            continue
        tts = [t for c in K.chuoi_ban(d, theo, True) for t in viec.get(c['id'], ())]
        o = _o(d, theo, ghi, nay, tu, den)
        if not tts and not o and (d['chu_ky'] or d['han']):  # việc một lần có hạn ở kỳ khác, hoặc kỳ này thỏa thuận không làm
            continue
        ra.append(dict(id=d['id'], so=d['so'], ten=d['ten'], hd=d['hd_so'] or d['hd_ten'], don_vi=d['don_vi'], chu_ky=H.CHU_KY[d['chu_ky']] if d['chu_ky'] else '', tong=len(tts), xong=sum(t == dv.XONG for t in tts), o=o))
    dk = "bo=0 AND ben='hp' AND dk_id IS NULL AND han>=? AND han<=?"
    ra.sort(key=lambda d: d['tong'] > 0)
    return dict(co=bool(tat), dk=ra[:100], tong=len(ra), chua_viec=sum(not d['tong'] for d in ra), chua_gan=db.execute(f'SELECT COUNT(*) FROM dv_hm WHERE {dk}', (tu, den)).fetchone()[0],
                ngoai=rows(db.execute(f'SELECT id,ten,han FROM dv_hm WHERE {dk} ORDER BY han,id LIMIT 8', (tu, den))))
