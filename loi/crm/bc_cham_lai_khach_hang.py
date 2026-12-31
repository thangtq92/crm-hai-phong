"""Chăm lại khách hàng: gom khách theo tháng mua đầu, xem về sau bao nhiêu người quay lại mua, mang về bao nhiêu tiền.

Một lần mua = đơn Bán còn hiệu lực, đã lên món. Gồm cả đơn cũ (orders.cu=1) mà màn Báo cáo không tính doanh số, vì đó vẫn là lần khách mua thật;
bỏ đi thì khách cũ thành khách mới. Nhiều đơn cùng ngày là một lần mua. Quay lại = mua vào một ngày khác, kể cả trong cùng tháng.
Theo tuổi khách: chỉ tính người đã đủ N ngày kể từ lần đầu, người chưa đủ thì chưa biết chứ không phải là không quay lại."""
import datetime as dt
import json
import math
import sys
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from itertools import accumulate

from . import hang, quyen
from .bc_chung import _nguoi
from .ban_do import CHUA_RO, CHUA_RO_KENH, TEN_TINH, _kenh, _phieu, tinh_cua
from .bc_khach_hang import IT_MAU, dong_khach
from .bc_san_pham import _giua
from .core import DaCan, Loi, chuoi, co_byte, doc_int, hom_nay, nho, route
from .rules import DUNG_HAN

MOC = (30, 60, 90, 120, 180, 270, 365)
MOC_CHINH = (90, 60, 30)  # mốc của tỷ lệ chính: lấy mốc dài nhất mà dữ liệu đã đủ
KHONG_LAI, KHONG_MON = (0,) * len(MOC), {}  # khách mới mua một lần: chưa có tiền quay lại ở mốc nào, chưa có món lần hai. Dùng chung, không được sửa
SO_THANG = (6, 12, 24)
CUA_SO = 90          # so 90 ngày gần nhất với 90 ngày liền trước
TOI_DA_SP, TOI_DA_NHOM, TOI_DA_TIEP = 100, 40, 8
KHONG_TEN = 'Chưa rõ'
CHIEU = ('nguon', 'sp', 'tinh', 'gia_tri', 'nguoi')
KY_MD = (30, 60)     # chưa đủ khách quay lại để đo thì tạm coi 30 tới 60 ngày là tới kỳ


def _so(ngay):
    return dt.date.fromisoformat(ngay).toordinal()


def _vi_tri(ds, p):
    """Số đứng ở phần p của dãy đã xếp."""
    return ds[min(len(ds) - 1, int(len(ds) * p))]


# ---------- Đọc ----------
def doc(db, ai):
    """[khách], mỗi khách: id, lan = [[ngày dạng số, 'YYYY-MM', tiền]] tăng dần, dau và sau = {mã: số món} của lần một, lần hai, kèm các nhãn để chia nhóm.
    Lấy từ sổ khách (khach_so.lan), chỉ phần đổi theo người giữ khách, khu vực, kênh của gian hàng mới tính ở đây."""
    s, a = ('', []) if ai is None else (' AND COALESCE(c.owner_id,0)=?', [ai])
    ql = quyen.ds_quan_ly(db)  # cấp quản lý gom một nhóm
    phieu, kq, so, kenh = _phieu(db), DaCan(), lru_cache(None)(lambda n: (_so(n), n[:7])), {}
    kho, chung = {}, lambda d: kho.setdefault((*d.items(),), d)  # nhiều khách mua cùng ngày, cùng món: dùng chung một chỗ nhớ. Không được sửa các phần này
    ds = db.execute(f"""SELECT c.id, s.lan, c.area, c.source, COALESCE(c.owner_id,0) nguoi, c.dnc, c.status FROM khach_so s JOIN customers c ON c.id=s.id
            WHERE s.lan<>''{s} ORDER BY s.lan_luc, s.lan_don""", a).fetchall()
    for r, (lan, dau, sau, t, goc) in zip(ds, json.loads(f"[{','.join(r['lan'] for r in ds)}]")):  # giải mã một mẻ nhanh hơn gọi json.loads cho từng dòng
        if t is None:
            t = tinh_cua(r['area']) if r['area'] else CHUA_RO
        o = (r['source'], *goc)
        if o not in kenh:
            kenh[o] = _kenh(dict(zip(('source', 'page_id', 'utm_nguon', 'cua_hang', 'co_pos'), o)), phieu)
        lan = [(*so(n), tien) for n, tien in lan]
        k = dict(id=r['id'], lan=lan, dau=chung(dau), sau=chung(sau) if sau else KHONG_MON, nguon=kenh[o], tinh=TEN_TINH[t] if t != CHUA_RO else KHONG_TEN,
                 nguoi='ql' if r['nguoi'] in ql else str(r['nguoi']), goi_duoc=not r['dnc'] and r['status'] not in DUNG_HAN, cach=lan[1][0] - lan[0][0] if len(lan) > 1 else None)
        k['sau_n'] = _tien_moc(lan) if len(lan) > 1 else KHONG_LAI
        kq.append(k)
    mau = kq[::max(1, len(kq) // 200)]
    kq.nang = sys.getsizeof(kq) + co_byte(list(kho.values()), 200) + sum(sys.getsizeof(k) + co_byte(k['lan']) + (0 if k['sau_n'] is KHONG_LAI else co_byte(k['sau_n'])) for k in mau) * len(kq) // max(1, len(mau))
    return kq


def _muc_tien(ds):
    """Ba mốc chia giá trị đơn đầu thành bốn nhóm gần đều nhau, làm tròn cho dễ đọc."""
    t = sorted(k['lan'][0][2] for k in ds)
    return sorted({m for p in (.25, .5, .75) if (m := round(_vi_tri(t, p) / 50000) * 50000) > t[0]}) if t else []


def _tien(n):
    return f'{n / 1e6:.2f}'.rstrip('0').rstrip('.').replace('.', ',') + ' triệu' if n >= 1e6 else f'{round(n / 1000)}k'


def _xep_nhom(ds):
    """Ghi k['gia_tri'], k['so_mon'] cho từng khách. Trả tên các mức giá trị."""
    muc = _muc_tien(ds)
    ten = [f'Dưới {_tien(muc[0])}', *(f'{_tien(a)} tới dưới {_tien(b)}' for a, b in zip(muc, muc[1:])), f'Từ {_tien(muc[-1])}'] if muc else ['Mọi mức']
    for k in ds:
        k['gia_tri'] = str(sum(k['lan'][0][2] >= m for m in muc))
        n = sum(k['dau'].values())
        k['so_mon'] = 'Chưa ghi món' if not n else f'{n} món' if n < 4 else 'Từ 4 món'
    return {str(i): t for i, t in enumerate(ten)}


def _loc(ds, chieu, gt):
    if not chieu:
        return ds
    return [k for k in ds if (gt in k['dau'] if chieu == 'sp' else k[chieu] == gt)]


def _vao(x):
    """Đọc bộ lọc: (khách sau khi lọc, mọi khách, chieu, gt, tên các mức giá trị)."""
    chieu, gt = chuoi(x.q.get('chieu'), 20), chuoi(x.q.get('gt'), 200)
    if chieu and chieu not in CHIEU:
        raise Loi('Không có cách lọc này')
    ai = _nguoi(x)

    def tinh():
        ds = doc(x.db, ai)
        return ds, _xep_nhom(ds)
    moi, ten = nho(x.db, 'cham_lai_khach_hang', ai, tinh)  # đổi bộ lọc, mở danh sách khách thì khỏi đọc lại mọi đơn
    return _loc(moi, chieu, gt), moi, chieu, gt, ten


# ---------- Tính ----------
def _lai_trong(k, n):
    return k['cach'] is not None and k['cach'] <= n


def _tien_moc(lan):
    """Tiền từ lần hai trở đi, trong n ngày kể từ lần đầu, lần lượt cho từng mốc trong MOC. lan xếp theo ngày nên đi một lượt là đủ."""
    kq, tong, i = [], 0, 1
    for n in MOC:
        while i < len(lan) and lan[i][0] <= lan[0][0] + n:
            tong += lan[i][2]
            i += 1
        kq.append(tong)
    return tuple(kq) if tong else KHONG_LAI


def _du_ngay(ds, nay):
    """Hàm n -> (số khách đã đủ n ngày, tổng tiền lần đầu của họ). Xếp một lần rồi tra, khỏi đi lại cả danh sách ở mỗi mốc."""
    t = sorted((k['lan'][0][0], k['lan'][0][2]) for k in ds)
    ngay, cong = [d for d, _ in t], [0, *accumulate(v for _, v in t)]

    def tra(n):
        i = bisect_right(ngay, nay - n)
        return i, cong[i]
    return tra


def khac_ro(a, na, b, nb, z=1.96):
    """Hai tỷ lệ có khác nhau thật không, hay chỉ do ít khách. 1.96: khoảng 5% nhầm; so nhiều nhóm một lúc thì dùng mức chặt hơn."""
    if min(na, nb) < IT_MAU:
        return False
    p = (a + b) / (na + nb)
    if min(na, nb) * min(p, 1 - p) < 5:  # quá ít người quay lại (hoặc quá ít người không quay lại) để so
        return False
    s = math.sqrt(p * (1 - p) * (1 / na + 1 / nb))
    return s > 0 and abs(a / na - b / nb) / s >= z


def _dem(ds, n, nay):
    """(đã đủ n ngày, quay lại trong n ngày, tiền sau n ngày kể cả lần đầu)."""
    du = lai = tien = 0
    m = MOC.index(n)
    for k in ds:
        ngay, _, dau = k['lan'][0]
        if nay - ngay >= n:
            du += 1
            tien += dau + k['sau_n'][m]
            lai += k['cach'] is not None and k['cach'] <= n
    return du, lai, tien


def _dot_vua_du(ds, n, nay, lui):
    """Khách vừa đủ n ngày trong 90 ngày qua (lui=0) hoặc 90 ngày trước đó (lui=1)."""
    den = nay - n - lui * CUA_SO
    return [k for k in ds if den - CUA_SO < k['lan'][0][0] <= den]


def _kpi(ds, nay):
    dau = min((k['lan'][0][0] for k in ds), default=nay)
    n = next((m for m in MOC_CHINH[:-1] if nay - dau >= m + 30 and len(_dot_vua_du(ds, m, nay, 0)) >= IT_MAU), MOC_CHINH[-1])
    a, b = (_dot_vua_du(ds, n, nay, i) for i in (0, 1))
    (da, la, ta), (db_, lb, tb) = _dem(a, n, nay), _dem(b, n, nay)
    ty = []
    for i in (0, 1):
        lan = [(j, t) for k in ds for j, (d, _, t) in enumerate(k['lan']) if nay - 30 * (i + 1) < d <= nay - 30 * i]
        ty.append([sum(t for j, t in lan if j), sum(t for _, t in lan)])
    cach = sorted(k['cach'] for k in ds if k['cach'] is not None)
    return dict(n=n, tl=dict(nay=[la, da], truoc=[lb, db_], chac=khac_ro(la, da, lb, db_)),
                ltv=dict(nay=round(ta / da) if da else 0, truoc=round(tb / db_) if db_ else None, dau=round(sum(k['lan'][0][2] for k in a) / da) if da else 0),
                ty_trong=dict(nay=ty[0], truoc=ty[1]), cach=dict(giua=_giua(cach), p80=_vi_tri(cach, .8) if cach else None, so=len(cach)))


def _khoang_ky(ds):
    """(từ, đến, đo được): nửa giữa của các lần quay lại rơi vào khoảng ngày này sau lần mua liền trước."""
    c = sorted(b[0] - a[0] for k in ds for a, b in zip(k['lan'], k['lan'][1:]))
    if len(c) < IT_MAU:
        return *KY_MD, False
    tu = max(7, _vi_tri(c, .25))
    return tu, max(tu + 7, _vi_tri(c, .75)), True


def _ky_cua(ngay, tu, den):
    """Lần mua gần nhất cách đây `ngay` ngày thì đang ở nhóm nào."""
    return 'dung' if tu <= ngay <= den else 'sap' if max(1, tu - 14) <= ngay < tu else 'qua' if den < ngay <= den + 60 else ''


def _toi_ky(ds, nay, khoang):
    tu, den, do = khoang
    kq = {'sap': ['Sắp tới kỳ', f'Mua cách đây {max(1, tu - 14)} tới {tu - 1} ngày'],
          'dung': ['Đúng kỳ nên gọi', f'Mua cách đây {tu} tới {den} ngày, là lúc khách hay mua tiếp' if do else f'Mua cách đây {tu} tới {den} ngày, tạm tính vì còn ít khách quay lại'],
          'qua': ['Vừa quá kỳ', f'Mua cách đây {den + 1} tới {den + 60} ngày, chưa mua lại']}
    dem = {o: [0, 0] for o in kq}
    for k in ds:
        o = k['goi_duoc'] and _ky_cua(nay - k['lan'][-1][0], tu, den)
        if o:
            dem[o][0] += 1
            dem[o][1] += round(sum(t for *_, t in k['lan']) / len(k['lan']))
    return [dict(khoa=o, ten=t, mo=m, so=dem[o][0], tien=dem[o][1]) for o, (t, m) in kq.items()]


def _lui_thang(t, n):
    v = int(t[:4]) * 12 + int(t[5:]) - 1 - n
    return f'{v // 12:04d}-{v % 12 + 1:02d}'


def _dot(ds, thang, nay):
    kho, vt = {t: [] for t in thang}, {t: i for i, t in enumerate(thang)}
    tong = [dict(thang=t, khach=0, tien=0, tien_thang=0, khach_thang=0) for t in thang]
    for k in ds:
        if k['lan'][0][1] in kho:
            kho[k['lan'][0][1]].append(k)
        if len(k['lan']) == 1:  # đa số khách mới mua một lần
            _, t, tien = k['lan'][0]
            if t in vt:
                tong[vt[t]]['tien_thang'] += tien
                tong[vt[t]]['khach_thang'] += 1
            continue
        co, lai = set(), set()
        for j, (_, t, tien) in enumerate(k['lan']):
            if t in vt:
                g = tong[vt[t]]
                g['tien_thang'] += tien
                co.add(t)
                if j:
                    g['tien'] += tien
                    lai.add(t)
        for t in co:
            tong[vt[t]]['khach_thang'] += 1
        for t in lai:
            tong[vt[t]]['khach'] += 1
    kq = []
    for i, t in enumerate(thang):
        g, o = kho[t], [[0, 0, 0] if m >= t else None for m in thang]
        for k in g:
            if k['cach'] is None:
                continue
            for m in {l[1] for l in k['lan'][1:]} & vt.keys():
                o[vt[m]][0] += 1
            for _, m, tien in k['lan'][1:]:
                if m in vt:
                    o[vt[m]][1] += tien
                    o[vt[m]][2] += 1
        tuoi, du_ngay, co_lai = [], _du_ngay(g, nay), [k for k in g if k['cach'] is not None]
        for m, n in enumerate(MOC):
            so, tien_dau = du_ngay(n)
            lai = [k for k in co_lai if k['cach'] <= n and nay - k['lan'][0][0] >= n]
            tuoi.append([so, len(lai), sum(k['sau_n'][m] for k in lai), tien_dau])
        kq.append(dict(thang=t, so=len(g), tien_dau=sum(k['lan'][0][2] for k in g), lai=sum(len(k['lan']) > 1 for k in g), dang=not i,
                       tien_lai=sum(l[2] for k in g for l in k['lan'][1:]), don_lai=sum(len(k['lan']) - 1 for k in g), o=o, tuoi=tuoi))
    return kq, tong


def _tb_tuoi(ds, nay):
    """Đường trung bình theo tuổi: [phần khách đã quay lại, doanh thu quay lại so với tiền lần đầu, doanh thu quay lại mỗi khách], None khi còn ít khách.
    Nối từng chặng: mỗi chặng chỉ đo phần tăng thêm, trên những khách đã đi hết chặng đó. Chia thẳng ở từng mốc thì mỗi mốc là một nhóm khách khác nhau,
    đường cộng dồn có thể đi xuống dù không ai "thôi quay lại"."""
    kq, truoc, con, ty, moi = [], 0, 1.0, 0.0, 0.0
    du_ngay, lai = _du_ngay(ds, nay), [k for k in ds if k['cach'] is not None]
    for i, n in enumerate(MOC):
        so, tien_dau = du_ngay(n)
        if so < IT_MAU or kq and kq[-1] is None:
            kq.append(None)
            continue
        lai = [k for k in lai if nay - k['lan'][0][0] >= n]
        a, b = (sum(_lai_trong(k, m) for k in lai) if m else 0 for m in (truoc, n))
        them = sum(k['sau_n'][i] - (k['sau_n'][i - 1] if i else 0) for k in lai)
        con *= 1 - (b - a) / (so - a) if so > a else 1
        ty += them / (tien_dau or 1)
        moi += them / so
        kq.append([round(1 - con, 4), round(ty, 4), round(moi)])
        truoc = n
    return kq


def _so_nhom(g, n, nay, chung):
    """Số của một nhóm; chac: cao hay thấp hơn phần khách còn lại một cách rõ ràng (mức chặt, vì so nhiều nhóm một lúc)."""
    du, lai, tien = _dem(g, n, nay)
    con, lai_con = chung[0] - du, chung[1] - lai
    ro = khac_ro(lai, du, lai_con, con, 2.58)
    return dict(so=len(g), du=du, lai=lai, ltv=round(tien / du) if du else 0, chac='' if not ro else 'cao' if lai / du > lai_con / con else 'thap')


def _theo_nhom(ds, khoa, ten, n, nay, chung, giu_thu_tu=False):
    kho = {}
    for k in ds:
        kho.setdefault(k[khoa], []).append(k)
    kq = [dict(khoa=v, ten=ten.get(v, v), **_so_nhom(g, n, nay, chung)) for v, g in kho.items()]
    return sorted(kq, key=lambda d: d['khoa'] if giu_thu_tu else (-d['so'], d['ten']))[:TOI_DA_NHOM]


def _san_pham(ds, ten, n, nay, chung):
    kho = {}
    for k in ds:
        for m in k['dau']:
            kho.setdefault(m, []).append(k)
    kq = []
    for m, g in sorted(kho.items(), key=lambda v: (-len(v[1]), v[0]))[:TOI_DA_SP]:
        lai = [k for k in g if k['sau']]
        sau = Counter(s for k in lai for s in k['sau'])
        kq.append(dict(ma=m, ten=ten.get(m, m), **_so_nhom(g, n, nay, chung), cach=_giua([k['cach'] for k in g if k['cach'] is not None]),
                       sau=[[ten.get(s, s), c] for s, c in sau.most_common(3)], cung=[sau[m], len(lai)]))
    dem = Counter(m for k in ds if k['sau'] for m in k['dau'])
    ma = [m for m, _ in sorted(dem.items(), key=lambda v: (-v[1], v[0]))[:TOI_DA_TIEP]]
    cap = Counter((a, b) for k in ds if k['sau'] for a in k['dau'] for b in k['sau'])
    return kq, dict(ma=ma, ten=[ten.get(m, m) for m in ma], tong=[dem[m] for m in ma], so=[[cap[a, b] for b in ma] for a in ma])


def _pt(a, b):
    v = a / b * 100
    return (f'{v:.1f}'.replace('.', ',') if 0 < v < 10 else str(round(v))) + '%'


def _nhan_dinh(kpi, sp, nhom, tb, ky, som):
    """Tối đa bốn câu. Chỉ nói hơn, kém khi chênh lệch đủ tin."""
    kq, n = [], kpi['n']
    (a, na), (b, nb) = kpi['tl']['nay'], kpi['tl']['truoc']
    if na >= IT_MAU:
        if kpi['tl']['chac']:
            tang = a / na > b / nb
            kq.append(dict(loai='tot' if tang else 'canh_bao', tab='bang', chu=f"Khách mới gần đây quay lại {'nhiều' if tang else 'ít'} hơn: {_pt(a, na)} trong {n} ngày, trước đó {_pt(b, nb)}."))
        elif nb >= IT_MAU:
            kq.append(dict(loai='viec', tab='bang', chu=f'{_pt(a, na)} khách quay lại trong {n} ngày, chưa khác rõ so với trước đó ({_pt(b, nb)}).'))
    if tb[1]:
        cao = max((d for d in sp if d['chac'] == 'cao'), key=lambda d: d['lai'] / d['du'], default=None)
        if cao:
            kq.append(dict(loai='tot', tab='san-pham', chu=f"Khách mua {cao['ten']} ở lần đầu quay lại {_pt(cao['lai'], cao['du'])}, mức chung là {_pt(*tb)}."))
        thap = max((d for d in nhom['nguon'] if d['chac'] == 'thap' and d['khoa'] != CHUA_RO_KENH), key=lambda d: d['du'], default=None)
        if thap:
            kq.append(dict(loai='canh_bao', tab='nhom', chu=f"Khách từ {thap['ten']} chỉ quay lại {_pt(thap['lai'], thap['du'])}, mức chung là {_pt(*tb)}."))
    dung = next(d for d in ky if d['khoa'] == 'dung')
    if dung['so']:
        kq.insert(min(len(kq), 3), dict(loai='viec', tab='toi-ky', chu=f"{f'{dung["so"]:,}'.replace(',', '.')} khách đang đúng kỳ mua lại, nên gọi trước."))
    if som and len(kq) < 4:
        kq.append(dict(loai='canh_bao', tab='bang', chu=f'CRM có đơn từ {som[8:]}/{som[5:7]}/{som[:4]}. Vài tháng đầu có thể lẫn khách đã mua từ trước.'))
    return kq[:4]


@route('GET', '/api/cham_lai_khach_hang', quyen='bc_khach_hang', nho_ca=True)
def cham_lai_khach_hang(x):
    st = doc_int(x.q.get('so_thang') or 12, 'Số tháng', 1, 24)
    if st not in SO_THANG:
        raise Loi('Chỉ xem được 6, 12 hoặc 24 tháng')
    ds, moi, chieu, gt, muc = _vao(x)
    hn = hom_nay()
    nay, dau = _so(hn), min((k['lan'][0][0] for k in moi), default=None)
    bat_dau = dt.date.fromordinal(dau).isoformat() if dau else ''
    thang = [t for i in range(st) if (t := _lui_thang(hn[:7], i)) >= (bat_dau or hn)[:7]]
    ten_sp = {d['ma']: d['ten'] or d['ma'] for d in hang.danh_muc(x.db, True)}
    ten_ng = {'0': 'Chưa giao', 'ql': 'Quản lý', **{str(i): t for i, t in x.db.execute('SELECT id,name FROM users')}}
    khung = [k for k in ds if k['lan'][0][1] >= thang[-1]] if thang else []
    dot, tong = _dot(ds, thang, nay)
    kpi, ky = _kpi(ds, nay), _toi_ky(ds, nay, _khoang_ky(moi))
    kpi['toi_ky'] = next(d['so'] for d in ky if d['khoa'] == 'dung')
    n = kpi['n']
    chung = _dem(khung, n, nay)
    sp, tiep = _san_pham(khung, ten_sp, n, nay, chung)
    nhom = {'nguon': _theo_nhom(khung, 'nguon', {}, n, nay, chung), 'tinh': _theo_nhom(khung, 'tinh', {}, n, nay, chung), 'gia_tri': _theo_nhom(khung, 'gia_tri', muc, n, nay, chung, True),
            'so_mon': _theo_nhom(khung, 'so_mon', {}, n, nay, chung, True), 'nguoi': _theo_nhom(khung, 'nguoi', ten_ng, n, nay, chung)}

    def chon(khoa, ten, xep=False):
        dem = Counter(m for k in moi for m in k['dau']) if khoa == 'sp' else Counter([k[khoa] for k in moi])
        return [[v, ten.get(v, v), c] for v, c in sorted(dem.items(), key=lambda d: d[0] if xep else (-d[1], d[0]))][:200]
    tb = [chung[1], chung[0]]
    return {'nay': hn, 'bat_dau': bat_dau, 'so_thang': st, 'it_mau': IT_MAU, 'khach': len(ds), 'loc': {'chieu': chieu, 'gt': gt if chieu else ''},
            'lua_chon': {'nguon': chon('nguon', {}), 'sp': chon('sp', ten_sp), 'tinh': chon('tinh', {}), 'gia_tri': chon('gia_tri', muc, True), 'nguoi': chon('nguoi', ten_ng)},
            'moc': MOC, 'kpi': kpi, 'nhan_dinh': _nhan_dinh(kpi, sp, nhom, tb, ky, bat_dau if thang and bat_dau[:7] == thang[-1] else '') if ds else [],
            'thang': thang, 'dot': dot, 'tb_tuoi': _tb_tuoi(khung, nay), 'tong_thang': tong, 'sp': sp, 'sp_tiep': tiep, 'nhom': nhom, 'tb': tb, 'toi_ky': ky}


@route('GET', '/api/cham_lai_khach_hang/ds', quyen='bc_khach_hang', nho_ca=True)
def ds_cham_lai_khach_hang(x):
    """Khách đứng sau một ô. loai=o: dot, thang (trống = cả đợt, 'lai' = đã quay lại), dot trống = mọi đợt; loai=tuoi: dot, n; loai=toi_ky: khoa."""
    if not x.co('khach'):
        raise Loi('Bạn chưa có quyền xem danh sách khách', 403)
    ds, moi, *_ = _vao(x)
    nay, loai, dot, thang = _so(hom_nay()), x.q.get('loai') or '', x.q.get('dot') or '', x.q.get('thang') or ''
    if dot:
        ds = [k for k in ds if k['lan'][0][1] == dot]
    if loai == 'o':
        if thang == 'lai':
            ds = [k for k in ds if len(k['lan']) > 1]
        elif thang:
            ds = [k for k in ds if any(l[1] == thang for l in k['lan'][1:])]
    elif loai == 'tuoi':
        n = doc_int(x.q.get('n'), 'Số ngày', 1, 3650)
        ds = [k for k in ds if nay - k['lan'][0][0] >= n and _lai_trong(k, n)]
    elif loai == 'toi_ky':
        tu, den, _ = _khoang_ky(moi)
        ds = [k for k in ds if k['goi_duoc'] and _ky_cua(nay - k['lan'][-1][0], tu, den) == (x.q.get('khoa') or 'dung')]
    else:
        raise Loi('Không có danh sách này')
    kq, cuoi = dong_khach(x, [k['id'] for k in ds], 'tien DESC'), {k['id']: k['lan'][-1][0] for k in ds}
    for d in kq['ds']:
        d['cuoi'] = dt.date.fromordinal(cuoi[d['id']]).isoformat()
    return kq
