"""Báo cáo quý, năm, cả hợp đồng gửi khách của dự án Dịch vụ. Luật an toàn, sửa, duyệt, giữ nguyên văn: dv_bct.py, cùng bảng dv_bct (cột tuan là YYYY-Qn, YYYY, HD-<mã hợp đồng gốc>). Thư và ghi đã gửi: dv_bct_thang.py.

Quý chia theo tháng dương lịch, năm và hợp đồng chia theo quý (hợp đồng cắt theo thời hạn). Báo cáo tháng chia theo tuần nên việc xong ngày đầu, ngày cuối tháng có thể nằm ở tháng bên cạnh.
Cam kết hợp đồng: chỉ hợp đồng và điều khoản đã bật cho khách xem, không có thanh toán, không có số tiền. Người soạn không có quyền Hợp đồng thì mục này để trống."""
import re

from . import dv_bct as R, dv_bct_thang as T, dv_cong, dv_ht as H, dv_ke_ky as KK, dv_ky, dv_ky_hd as HD, dv_mkt as M, nhan
from .core import Loi, cong_ngay, hom_nay, ngay_vn, rows

LOAI = {'quy': 'Quý', 'nam': 'Năm', 'hd': 'Cả hợp đồng'}
TOI = {'quy': ('Kế hoạch quý tới', 'Tới hết quý sau'), 'nam': ('Kế hoạch năm tới', 'Tới hết năm sau'), 'hd': ('Phần còn lại của hợp đồng', 'Tới hết hợp đồng')}
TRONG = R.TRONG | {'xong': 'Kỳ này chưa có hạng mục nào xong.', 'bai': 'Kỳ này chưa có bài nào đăng.'}
DONG = {'quy': 20, 'nam': 12, 'hd': 12}  # dòng mỗi kỳ con, còn lại ghi "Và N mục khác"
KY_SO = 8  # báo cáo cả hợp đồng: số kỳ con gần nhất có chỉ số


def _gon(ds, dong=40, chu=5500):
    """Cắt bớt cho vừa số dòng và độ dài một mục, gộp mọi dòng "Và N mục khác" thành một dòng cuối."""
    ra, con, dai = [], 0, 0
    for d in (' '.join(d.split()) for d in ds):
        if m := re.fullmatch(r'Và (\d+) mục khác', d):
            con += int(m[1])
        elif len(ra) < dong and dai + len(d) < chu:
            ra.append(d)
            dai += len(d) + 1
        else:
            con += 1
    return ra + ([f'Và {con} mục khác'] if con else [])


# ---------- Các phần ----------
def phan(ky, nd=None):
    """Kỳ con lấy theo bản đang có (nd), để hợp đồng đổi thời hạn sau khi soạn thì bản cũ vẫn mở, sửa được."""
    goc, loai = {p[0]: p for p in R.PHAN}, R.loai_ky(ky)
    con = [k[5:] for k in nd if k.startswith('xong_')] if nd else [] if loai == 'hd' else [c['ma'] for c in KK._con(loai, *H.khoang(ky))]
    ds = [goc['mo'], ('hd', 'Cam kết hợp đồng', 6000, 'Chỉ gồm điều khoản đã bật cho khách xem, không ghi tiền'), goc['so']]
    for c in con:
        ds += [(f'xong_{c}', f'{H.ten_ky(c)}: việc đã xong', 6000, 'Mỗi dòng một việc'), (f'bai_{c}', f'{H.ten_ky(c)}: bài đã đăng', 6000, 'Mỗi dòng một bài')]
    return [*ds, goc['cho'], ('toi', TOI[loai][0], 6000, TOI[loai][1]), goc['nhan']]


def _viec(db, con, dong):
    """Việc đã xong, bài đã đăng của từng kỳ con. Hai câu hỏi cho cả kỳ. Kỳ con chưa tới thì để trống, không ghi "chưa có" vì chưa biết."""
    tu, den, nay = con[0]['tu'], con[-1]['den'], hom_nay()
    xong = rows(db.execute(f'SELECT h.ten,substr(h.xong_luc,1,10) ngay FROM dv_hm h WHERE {R.KHACH} AND h.tt=3 AND h.xong_luc>=? AND h.xong_luc<? ORDER BY h.xong_luc,h.id', (tu, cong_ngay(den, 1))))
    bai = rows(db.execute('SELECT ten,kenh,dang_ngay ngay FROM dv_bai WHERE bo=0 AND tt=5 AND dang_ngay>=? AND dang_ngay<=? ORDER BY dang_ngay,id', (tu, den)))
    ra = {}
    for c in con:
        trong = lambda ds: [r for r in ds if c['tu'] <= r['ngay'] <= c['den']]  # noqa: B023, E731
        ra |= {f"xong_{c['ma']}": _gon([r['ten'] for r in trong(xong)], dong), f"bai_{c['ma']}": _gon([f"{R._kenh(r)}, {R._ngay(r['ngay'])}" for r in trong(bai)], dong)}
    return ra, {f"xong_{c['ma']}": TRONG['xong'] for c in con if c['tu'] <= nay}


def cam_ket(db, tu, den, goc=None):
    """Mỗi điều khoản đã chia một dòng: cam kết, đã giao, nghiệm thu của cả kỳ. Lượng tính bằng tiền thì bỏ cả dòng."""
    chia = {r[0] for r in db.execute('SELECT d.id FROM dv_dk d JOIN dv_hd h ON h.id=d.hd_id WHERE d.bo=0 AND d.chia=1 AND h.bo=0 AND h.chia=1')}
    ra = []
    for d, v in KK.dieu_khoan(db, tu, den, goc) if chia else ():
        if d['id'] not in chia or dv_cong._TIEN.search(f"1 {d['don_vi']}"):
            continue
        ten, o = dv_cong._TIEN.sub('(số tiền, xem ở bản ký)', ' '.join(t for t in (d['so'], d['ten']) if t)), v['o']
        so = lambda n: 'chưa có số' if n is None else f"{R._so(n) or 0} {d['don_vi']}".strip()  # noqa: B023, E731
        ra.append(f"{ten}: " + (f"cam kết {so(o['cam'])}, đã giao {so(o['giao'])}, đã nghiệm thu {so(o['nhan'])}" + (', chưa đủ số các kỳ' if o['thieu'] and o['giao'] is not None else '') if o else 'chưa có số'))
    return ra


def _pham_vi(db, ky):
    """(loại, hợp đồng hoặc None, từ, đến, các kỳ con, đến ngày của phần kế hoạch)"""
    loai = R.loai_ky(ky)
    if loai == 'hd':
        h = HD.tim(HD.ds(db), ky)
        return loai, h, h['tu'], h['den'], HD.chia(h['tu'], h['den'])[1], '9999-12-31' if h['thieu'] else h['den']
    tu, den = H.khoang(ky)
    return loai, None, tu, den, KK._con(loai, tu, den), H.khoang(H.ma_ky(loai, cong_ngay(den, 1)))[1]


def soan(db, ky, hop):
    """hop: người soạn có quyền Hợp đồng."""
    loai, h, tu, den, con, toi = _pham_vi(db, ky)
    nay = hom_nay()
    ds, trong = _viec(db, con, DONG[loai])
    so = [d for c in [c for c in con if c['tu'] <= nay][-KY_SO:] for d in R._chi_so(db, c['ma'], R.loai_ky(c['ma']))] if h else R._chi_so(db, ky, loai)
    ds |= {'hd': _gon(cam_ket(db, tu, den, h and h['id'])) if hop else [], 'so': _gon(so, 40, 3800), 'cho': _gon(R.cho_khach(db)), 'toi': _gon(R.sap_toi(db, max(tu if h else cong_ngay(den, 1), nay), toi))}
    return R._che(db, R.ghep(ds, {k: TRONG[k] for k in ('so', 'cho', 'toi')} | trong))


def ten(ky, h=None):
    """Tên kỳ khách đọc. Tên hợp đồng chỉ có khi hợp đồng đã bật cho khách xem."""
    if R.loai_ky(ky) != 'hd':
        return H.ten_ky(ky)[0].lower() + H.ten_ky(ky)[1:]
    return 'cả hợp đồng' + (f" {dv_cong._TIEN.sub('(số tiền)', h['ten'])}" if h and h['chia'] else '')


def _viet(db, ky, lay, nd):
    h = next((h for h in HD.ds(db, True) if h['ma'] == ky), None) if R.loai_ky(ky) == 'hd' else None
    han = f", từ {ngay_vn(h['tu'])}" + ('' if h['thieu'] else f" đến {ngay_vn(h['den'])}") if h else ''
    return R.viet_khoi(f'Báo cáo {ten(ky, h)}{han}', lay, nd, phan(ky, nd), TRONG)


R.KY |= {k: dict(soan=soan, phan=phan, viet=_viet, ten=lambda ky: ten(ky) + (f', mã {ky}' if ky[:2] == 'HD' else '')) for k in LOAI}


# ---------- Đọc, soạn ----------
def _doc(x, loai, ky):
    """(loại, mã kỳ, hợp đồng, các hợp đồng). Mã '' khi chưa có hợp đồng nào."""
    M.doc_chon(loai, LOAI, 'Loại báo cáo')
    if not isinstance(ky, str | None) or ky and R.loai_ky(ky) != loai:
        raise Loi('Kỳ không hợp lệ')
    if loai == 'hd':
        HD.can(x)
        cac = HD.ds(x.db, True)
        h = HD.tim(cac, ky) if cac or ky else None
        return loai, h['ma'] if h else '', h, cac
    ky = ky or H.ma_ky(loai, hom_nay())
    if ky < '2000' or H.khoang(ky)[0] > hom_nay():
        raise Loi('Kỳ này chưa tới' if ky >= '2000' else 'Kỳ không hợp lệ')
    return loai, ky, None, None


def xem(x, loai, ky):
    """Như dv_bct_thang.xem, thêm loai, ky, ten, tu, den, truoc, sau ('' khi không có), và với loại hd: cac_hd, thieu_den."""
    loai, ky, h, cac = _doc(x, loai, ky)
    kq = dict(loai=loai, ky=ky, ten=LOAI[loai], nay=hom_nay(), truoc='', sau='')
    if h:
        kq |= dict(ten=h['ten'], tu=h['tu'], den=h['den'], thieu_den=h['thieu'])
    elif ky:
        tu, den = H.khoang(ky)
        sau = cong_ngay(den, 1)
        kq |= dict(ten=H.ten_ky(ky), tu=tu, den=den, truoc=H.ma_ky(loai, cong_ngay(tu, -1)), sau=H.ma_ky(loai, sau) if sau <= hom_nay() else '')
    if cac is not None:
        kq['cac_hd'] = [dict(ma=c['ma'], ten=c['ten'] + ('' if c['tt'] == 1 else ' (không còn hiệu lực)')) for c in cac]
    if not ky:
        return kq | dict(phan=[], bc=None, duyet=None, cu=[], lich_su=[], soan=False, da_gui=[])
    return T.kem_thu(x, kq | R.xem_ky(x, ky), f'[{nhan.TEN}] Báo cáo {ten(ky, h)}')


def tao(x, b):
    """{loai, ky}"""
    _, ky, _, _ = _doc(x, b.get('loai'), b.get('ky'))
    if not ky:
        raise Loi('Chưa có hợp đồng nào đang hiệu lực')
    return R.tao_ky(x, ky)
