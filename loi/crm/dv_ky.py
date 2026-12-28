"""Chỉ số theo tuần, tháng, quý, năm của dự án Dịch vụ, tính từ đúng một nguồn là số tuần đã nhập (dv_kpi_so) và bài đã đăng. API ở api_dv_ky.py, kỳ và ô ở dv_ky_o.py, hồ sơ chỉ số ở dv_cs.py.

Cộng dồn thì cộng mọi ô; số mới nhất thì lấy ô cuối có số; trung bình thì tính lại từ mọi ô, không lấy trung bình của trung bình tháng.
Mục tiêu tuần suy từ mục tiêu tháng theo số ngày. Mục tiêu quý, năm đặt riêng (dv_cs_muc); chưa đặt mà mọi tháng đều có mục tiêu thì cộng lại, ghi rõ là cộng từ tháng."""
import datetime as dt
import re
from urllib.parse import quote

from . import dv_cs, dv_kpi as K
from .core import Loi, bo_dau, hom_nay, rows
from .dv_ky_o import LOAI_KY, cac_thang, doc_ky, ke, khoang, loai_cua, ma_ky, ngay_o, o_cua, ten  # noqa: F401 doc_ky, khoang, ten để nơi khác gọi qua dv_ky

SO_KY = {'tuan': 8, 'thang': 6, 'quy': 5, 'nam': 3}  # số kỳ gần đây để vẽ xu hướng. Quý lấy 5 để thấy cùng quý năm trước
LECH = .005  # tổng mục tiêu tháng khác mục tiêu quý từ 0,5% mới báo, dưới mức đó là do làm tròn
# Đoán loại chỉ số từ tên, chỉ để nhắc: kết quả là thứ đến sau, dẫn dắt là thứ báo trước
KET_QUA, DAN_DAT = re.compile(r'\b(khach|don|doanh|hop dong|cuoc hen|dang ky)\b'), re.compile(r'\b(truy cap|tiep can|tuong tac|hien thi|bai|tu khoa|cuoc goi|mo mail|mo email)\b')
TY_LE = re.compile(r'^(ty le|chi phi (moi|tren)|trung binh)\b')


# ---------- Đọc và gộp ----------
def doc(db, thangs, nay):
    """{tên bỏ dấu: {tháng: chỉ số kèm so {tuần: số}}}, đọc một lượt cho mọi tháng."""
    a, b, so, kq = min(thangs), max(thangs), {}, {}
    for i, t, s in db.execute('SELECT s.kpi_id,s.tuan,s.so FROM dv_kpi_so s JOIN dv_kpi k ON k.id=s.kpi_id WHERE k.bo=0 AND k.thang>=? AND k.thang<=?', (a, b)):
        so.setdefault(i, {})[t] = s
    ds = rows(db.execute('SELECT id,thang,ten,don_vi,cach,nguoc,muc,nhap_id,thu_tu FROM dv_kpi WHERE bo=0 AND thang>=? AND thang<=? ORDER BY thang,thu_tu,id LIMIT ?', (a, b, K.TOI_DA * len(thangs))))
    dem = K.dem_bai(db, thangs) if any(k['cach'] in K.TU_DEM for k in ds) else {}
    for k in ds:
        th = k['thang']
        toi = min(K.so_tuan(th), K.tuan_xong(th, nay) + 1) if th <= nay[:7] else 0
        k['so'] = {t: dem.get((th, k['cach'], t), 0) for t in range(1, toi + 1)} if k['cach'] in K.TU_DEM else so.get(k['id'], {})
        kq.setdefault(bo_dau(k['ten']), {})[th] = k
    return kq


def gop(kt, o):
    """Kết quả của các ô. Các tháng khác cách tính hoặc đơn vị thì không cộng: trả None."""
    co = [kt[th] for th in dict.fromkeys(th for th, _ in o) if th in kt]
    if len({(k['cach'], bo_dau(k['don_vi'])) for k in co}) != 1:
        return None
    return K.gop(co[0]['cach'], {(th, t): kt[th]['so'][t] for th, t in o if th in kt and t in kt[th]['so']})


def _tron(n):
    return round(n) if n >= 100 else round(n, 1)


def muc_tieu(kt, muc, ky):
    """(mục tiêu, lấy từ đâu). dat: người dùng đặt cho chính kỳ này; suy: chia mục tiêu tháng theo số ngày; thang: dùng thẳng mục tiêu tháng (chỉ số không cộng dồn); cong: cộng các tháng; '': chưa có."""
    loai, o = loai_cua(ky), o_cua(ky)
    if loai == 'thang':
        m = kt[ky]['muc'] if ky in kt else None
        return (m, 'dat') if m else (None, '')
    if loai == 'tuan':
        if any(th not in kt or not kt[th]['muc'] for th, _ in o):
            return None, ''
        if kt[o[-1][0]]['cach'] not in K.CONG:
            return kt[o[-1][0]]['muc'], 'thang'
        return _tron(sum(kt[th]['muc'] * _so_ngay(th, t) / K.so_ngay(th) for th, t in o)), 'suy'
    if muc.get(ky):
        return muc[ky], 'dat'
    co = [kt[th] for th in cac_thang(ky) if th in kt]
    if co and all(k['cach'] == co[-1]['cach'] and bo_dau(k['don_vi']) == bo_dau(co[-1]['don_vi']) for k in co) and co[-1]['cach'] not in K.CONG:
        # số mới nhất: đích của tháng cuối kỳ cũng là đích của kỳ. Trung bình: chỉ dùng khi mọi tháng cùng một mức
        chung = kt[o[-1][0]]['muc'] if co[-1]['cach'] == 'cuoi' and o[-1][0] in kt else co[-1]['muc'] if co[-1]['cach'] == 'tb' and len({k['muc'] for k in co}) == 1 else None
        return (chung, 'thang') if chung else (None, '')
    con = [muc_tieu(kt, muc, k)[0] for k in ky_con(ky)]
    return (round(sum(con), 2), 'cong') if all(con) and _cong_het(kt, ky) else (None, '')


def _so_ngay(th, t):
    a, b = ngay_o(th, t)
    return int(b[8:]) - int(a[8:]) + 1


def _cong_het(kt, ky):
    ds = [kt[th] for th in cac_thang(ky) if th in kt]
    return bool(ds) and all(k['cach'] in K.CONG for k in ds) and len({bo_dau(k['don_vi']) for k in ds}) == 1


def ky_con(ky):
    """Quý gồm các tháng, năm gồm các quý, tháng gồm các tuần."""
    loai = loai_cua(ky)
    return cac_thang(ky) if loai == 'quy' else [f'{ky}-Q{q}' for q in (1, 2, 3, 4)] if loai == 'nam' else [f'{ky}-T{t}' for _, t in o_cua(ky)] if loai == 'thang' else []


def phai_dat(kt, o, nay, ke_hoach):
    """Phần đáng ra đã đạt tới nay, 0 tới 1. Đếm từ tháng đầu tiên trong kỳ có chỉ số này: dự án bắt đầu giữa năm thì không tính như chạy từ tháng 1. Tính tới hết tuần vừa qua, tuần đang chạy đã có số thì tính tới hôm nay.
    ke_hoach: mọi tháng đều có mục tiêu thì theo đúng tỷ trọng từng tháng, không chia đều theo ngày."""
    nang = {th: kt[th]['muc'] / K.so_ngay(th) if ke_hoach else 1 for th in {th for th, _ in o}}
    tong, qua, dau = 0, 0, min((th for th, _ in o if th in kt), default='')
    for th, t in o:
        if th < dau:
            continue
        (a, b), n = ngay_o(th, t), _so_ngay(th, t)
        tong += n * nang[th]
        if b < nay:
            qua += n * nang[th]
        elif a <= nay and th in kt and t in kt[th]['so'] and kt[th]['cach'] not in K.TU_DEM:
            qua += (int(nay[8:10]) - int(a[8:]) + 1) * nang[th]
    return qua / tong


def tinh(kt, hs, muc, ky, nay):
    """Một chỉ số trong một kỳ: thuc, muc, muc_tu, dat, can, muc_do, chu, thieu [{thang, tuan}], vang [tháng đã tới mà chưa có chỉ số này]."""
    loai, o, ths = loai_cua(ky), o_cua(ky), cac_thang(ky) if loai_cua(ky) != 'tuan' else []
    cuoi = kt[max(th for th in kt if th <= o[-1][0])] if any(th <= o[-1][0] for th in kt) else kt[min(kt)]
    co = [(th, t) for th, t in o if th in kt]
    k = {c: cuoi[c] for c in ('ten', 'don_vi', 'cach', 'nguoc', 'nhap_id', 'thu_tu')} | {'loai': hs['loai'] if hs else 'muc_tieu', 'tu_dem': cuoi['cach'] in K.TU_DEM}
    k['thuc'], (k['muc'], k['muc_tu']) = gop(kt, co) if co else None, muc_tieu(kt, muc, ky)
    xong, het = [x for x in o if ngay_o(*x)[1] < nay], ngay_o(*o[-1])[1] < nay
    k['thieu'] = [] if k['tu_dem'] else [{'thang': th, 'tuan': t} for th, t in xong if th in kt and t not in kt[th]['so']]
    k['vang'] = [th for th in ths if th <= nay[:7] and th not in kt]
    if k['thuc'] is None and len({(kt[th]['cach'], bo_dau(kt[th]['don_vi'])) for th, _ in co}) > 1:
        return k | {'dat': None, 'can': None, 'muc_do': 'xam', 'chu': 'Các tháng khác cách tính hoặc đơn vị, chưa cộng được'}
    phan, chu = 1, LOAI_KY[loai]
    if k['cach'] in K.CONG and not het:
        phan = phai_dat(kt, o, nay, loai in ('quy', 'nam') and all(th in kt and kt[th]['muc'] for th in ths))
    if loai == 'tuan' and k['muc_tu'] == 'thang' and k['cach'] == 'cuoi':  # số cộng dồn tới cuối tháng: giữa tháng chưa tới mục tiêu thì chưa phải là chậm
        chu, het = 'tháng', het and o[-1][1] == K.so_tuan(o[-1][0])
    if ngay_o(*o[0])[0] > nay:
        k |= {'dat': None, 'can': None, 'muc_do': 'xam', 'chu': 'Chưa tới kỳ này'}
        return k
    return K.cham(k, phan or 1, bool(xong), het, chu)


def lech(kt, muc, ky):
    """Mục tiêu quý, năm đặt riêng so với tổng các kỳ con. None khi khớp hoặc chưa đủ để so. Chỉ báo, không tự sửa."""
    if not muc.get(ky) or not _cong_het(kt, ky):
        return None
    con = [muc_tieu(kt, muc, k)[0] for k in ky_con(ky)]
    tong, chua = round(sum(m or 0 for m in con), 2), sum(not m for m in con)
    if chua and tong <= muc[ky] or abs(tong - muc[ky]) <= muc[ky] * LECH:
        return None
    return {'tong': tong, 'muc': muc[ky], 'chua': chua}


def tong_hop(db, loai_ky, ky, nay=None):
    """Mọi chỉ số trong một kỳ, dùng cho màn và báo cáo → {loai, ky, ten, tu, den, so_ngay, ngay_qua, ky_ds [{ky, ten}], ds}.
    Mỗi chỉ số ngoài phần ở tinh() còn có khoa, loai, xu_huong, phan [{ky, ten, thuc, muc}] với quý và năm, lech, do_lien (số kỳ chậm liền nhau, tới 2), hs (hồ sơ, None nếu chưa lập)."""
    nay = nay or hom_nay()
    if loai_cua(ky) != loai_ky:
        raise Loi('Kỳ không hợp lệ')
    kys = [ky]
    while len(kys) < SO_KY[loai_ky]:
        kys.insert(0, ke(kys[0]))
    o, dau = {k: o_cua(k) for k in kys}, o_cua(kys[0])[0][0]
    n = (int(o[ky][-1][0][:4]) - int(dau[:4])) * 12 + int(o[ky][-1][0][5:]) - int(dau[5:])
    thangs = [K.lui_thang(o[ky][-1][0], i) for i in range(n, -1, -1)]
    dl, hs, tat_ca = doc(db, thangs, nay), dv_cs.ho_so(db), dv_cs.muc_ky(db, dau[:4], ky[:4])
    trong, tu, den = {th for th, _ in o[ky]}, *khoang(ky)
    gan = max((th for kt in dl.values() for th in kt), default='')
    ds = []
    for khoa, kt in dl.items():
        h = hs.get(khoa)
        muc = {k: m for (i, k), m in tat_ca.items() if h and i == h['id']}
        if not trong & set(kt) and not muc.get(ky) and not (tu > nay and gan in kt):  # kỳ chưa tới thì vẫn hiện bộ chỉ số gần nhất để đặt mục tiêu trước
            continue
        k = tinh(kt, h, muc, ky, nay)
        cung = {(kt[th]['cach'], bo_dau(kt[th]['don_vi'])) for th in trong & set(kt)}
        k['khoa'], k['hs'], k['lech'] = khoa, h, lech(kt, muc, ky)
        k['xu_huong'] = [gop(kt, [x for x in o[q] if x[0] in kt and (kt[x[0]]['cach'], bo_dau(kt[x[0]]['don_vi'])) in cung]) for q in kys]
        k['phan'] = [{'ky': q, 'ten': ten(q, True), 'thuc': gop(kt, [x for x in o_cua(q) if x[0] in kt]), 'muc': muc_tieu(kt, muc, q)[0]} for q in ky_con(ky)] if loai_ky in ('quy', 'nam') else []
        truoc = kys[-2]
        k['do_lien'] = 0 if k['muc_do'] != 'do' else 1 + (any(th in kt for th, _ in o[truoc]) and tinh(kt, h, muc, truoc, nay)['muc_do'] == 'do')
        ds.append(k)
    ds.sort(key=lambda k: (list(dv_cs.LOAI).index(k['loai']), k['thu_tu'], k['khoa']))
    qua = 0 if nay < tu else (dt.date.fromisoformat(min(nay, den)) - dt.date.fromisoformat(tu)).days + 1
    return {'loai': loai_ky, 'ky': ky, 'ten': ten(ky), 'tu': tu, 'den': den, 'so_ngay': (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days + 1, 'ngay_qua': qua, 'ky_ds': [{'ky': q, 'ten': ten(q, True)} for q in kys], 'ds': ds}


def cham_truoc(db, thang, nay):
    """{tên bỏ dấu: mức của tháng liền trước}, để màn tháng biết chỉ số nào chậm hai tháng liền."""
    return {bo_dau(k['ten']): k['muc_do'] for k in K.thang(db, K.lui_thang(thang, 1), nay)}


def cho_chia(db, loai_ky, ky):
    """Phần đưa ra cổng đối tác: chỉ chỉ số đã bật chia, chỉ năm cột. Còn thiếu số tuần nào thì không nói là chậm, vì chưa đủ để kết luận."""
    return [{'ten': k['ten'], 'don_vi': k['don_vi'], 'muc': k['muc'], 'thuc': k['thuc'], 'muc_do': 'xam' if k['thieu'] and k['muc_do'] in ('cam', 'do') else k['muc_do']} for k in tong_hop(db, loai_ky, ky)['ds'] if k['hs'] and k['hs']['chia']]


def diem_mu(db, nay=None):
    """Chỗ hở của bộ chỉ số, để màn điểm mù gom lại → [{muc: 'do'|'cam', chu, duong}]. Mỗi loại một dòng, nêu tên tối đa ba chỉ số."""
    nay, kq = nay or hom_nay(), []
    ds = tong_hop(db, 'thang', nay[:7], nay)['ds']
    if not ds:
        return [{'muc': 'cam', 'chu': 'Tháng này chưa có chỉ số nào, nên không biết dự án đang đạt hay chậm', 'duong': '#kpi'}]

    def them(muc, co, chu, ky=''):
        if co:
            q = [*([f'ky={ky}'] if ky else []), *([f"chon={quote(co[0]['ten'])}"] if len(co) == 1 else [])]
            kq.append({'muc': muc, 'chu': f"{len(co)} chỉ số {chu}: {', '.join(k['ten'] for k in co[:3])}" + (f' và {len(co) - 3} chỉ số khác' if len(co) > 3 else ''), 'duong': '#kpi' + ('?' + '&'.join(q) if q else '')})

    hs, cham = lambda k, c: (k['hs'] or {}).get(c), [k for k in ds if k['loai'] != 'theo_doi']  # noqa: E731
    them('do', [k for k in ds if k['loai'] == 'cam_ket' and not (hs(k, 'dk_id') and hs(k, 'dk_con'))], 'ghi là cam kết mà chưa gắn điều khoản đang hiệu lực')
    them('do', [k for k in ds if hs(k, 'chia') and k['thieu']], 'đang chia cho khách mà thiếu số tuần đã qua')
    them('do', [k for k in ds if k['cach'] == 'cong' and (k['don_vi'] == '%' or TY_LE.match(k['khoa']))], 'là tỷ lệ hoặc mức trung bình mà đang cộng các tuần, số cả tháng sẽ sai')
    them('cam', [k for k in ds if k['thieu'] and not hs(k, 'chia')], 'chưa nhập đủ các tuần đã qua')
    them('cam', [k for k in cham if not k['muc']], 'chưa đặt mục tiêu tháng này')
    them('cam', [k for k in ds if not k['tu_dem'] and not k['nhap_id']], 'chưa có người nhập số')
    them('cam', [k for k in ds if not hs(k, 'cong_thuc')], 'chưa ghi cách tính, mỗi người có thể hiểu một kiểu')
    them('cam', [k for k in ds if not k['tu_dem'] and not hs(k, 'nguon')], 'chưa ghi lấy số từ đâu')
    for loai in ('quy', 'nam'):
        them('cam', [k for k in tong_hop(db, loai, ma_ky(loai, nay), nay)['ds'] if k['lech']], f'có tổng mục tiêu các {"tháng" if loai == "quy" else "quý"} lệch mục tiêu {LOAI_KY[loai]}', loai)
    nguoi = {k['nhap_id'] for k in ds if not k['tu_dem']}
    if len(nguoi) == 1 and None not in nguoi and sum(not k['tu_dem'] for k in ds) >= 3:
        kq.append({'muc': 'cam', 'chu': 'Mọi chỉ số do một người nhập. Người đó nghỉ là mất số, và không ai soát lại', 'duong': '#kpi'})
    if any(KET_QUA.search(k['khoa']) for k in cham) and not any(DAN_DAT.search(k['khoa']) for k in ds):
        kq.append({'muc': 'cam', 'chu': 'Chỉ có chỉ số kết quả (khách, đơn, doanh thu), chưa có chỉ số báo trước như lượt truy cập, bài đăng. Khi thấy chậm thì đã muộn', 'duong': '#kpi'})
    noi = [r['nd'] for r in rows(db.execute("SELECT n.nd FROM dv_nk n WHERE n.loai IN('kpi','cs') AND n.viec=? AND n.luc>=? ORDER BY n.id DESC LIMIT 50", (dv_cs.NOI, nay[:7])))]
    if noi:
        kq.append({'muc': 'cam', 'chu': f'Mục tiêu đã được nới {len(noi)} lần trong tháng này ({noi[0]}). Nới khi đang chạy thì con số đạt không còn đúng nghĩa', 'duong': '#kpi'})
    return kq
