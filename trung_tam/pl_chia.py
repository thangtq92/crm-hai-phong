"""Chia một loạt việc cho đội agent sao cho tốn ít token nhất. Máy tính thẳng, không gọi AI. Lệnh gọi: ban-cat/chia_viec.py.
Bốn bước: yêu cầu trùng ý nhập làm một, đoán tệp mỗi việc sẽ đụng, gộp hai nhóm khi gộp rẻ hơn để riêng, rồi xếp lượt chạy.
Câu quá ngắn hoặc chỉ hiểu được khi nhìn ảnh thì không đoán: trả ở `chua_ro`, người giao xem ảnh rồi ghi thêm `cho` (tệp hoặc tên màn).
Giá một agent = phần đọc mới + phần đọc lại + phần viết ra, quy về token đọc mới. Càng nhiều lượt gọi, mỗi lượt đọc lại càng dài, nên gộp mãi không rẻ mãi.
Các số ở CO_LUOT và quanh nó lấy từ tám agent chạy ngày 29/12/2026, đo bằng ban-cat/do_token.py. Có số mới thì sửa ở đây."""
import collections
import math
import re
import unicodedata

NEN, MOI_LUOT = 60_000, 9_500       # chữ có sẵn lúc bắt đầu, chữ thêm vào sau mỗi lượt gọi
RA_LUOT = 1_400                     # chữ viết ra mỗi lượt
GIA_LAI, GIA_RA = 0.1, 5            # đọc lại rẻ bằng một phần mười đọc mới, viết ra đắt gấp năm
CO_LUOT = {'nho': 8, 'vua': 13, 'lon': 22}
LAM_QUEN = 5                        # số lượt đầu chỉ để dò mã. Hai việc cùng chỗ thì việc sau khỏi dò lại
TRAN_LUOT, TRAN_CHAY = 30, 3        # một người tối đa bấy nhiêu lượt, bấy nhiêu người viết cùng lúc
TEP_VIEC, CHUNG = 6, 0.15           # số tệp giữ cho mỗi việc, giống từ mức này coi là cùng chỗ
DU_RO = 19                          # tổng độ hiếm của các cụm khớp. Đo trên 39 yêu cầu thật ngày 29/12/2026: câu rõ từ 19,6, câu phải nhìn ảnh tới 18,8
TRUNG, IT_CUM, CAU_MAU = 0.4, 3, 4  # trùng ý: chung từ 40% câu ngắn hơn, ít nhất 3 cụm. Cụm có ở 4 yêu cầu trở lên là lời mẫu, bỏ qua
THEM_TRUNG = 2                      # một yêu cầu trùng thêm bấy nhiêu lượt để đối chiếu đủ ý
MUC = {'gap': 1, 'Gấp': 1, 'cao': 2, 'Cao': 2, 'Thường': 3, 'Khi rảnh': 4}
_CHU = re.compile(r'[^\W_]+')
_THUA = set('tôi bạn là và của cho các những này kia đó thì ở có được không phải để với như một hai trong ra vào lên đi luôn nhé mục phần dự án thêm sửa đổi bên giống khi sẽ hiện tất cả mọi đều'.split())


def tu(chu):
    """Cụm hai tiếng liền nhau, giữ dấu. Một tiếng tiếng Việt đứng riêng quá mơ hồ nên không dùng."""
    v = [t for t in _CHU.findall(unicodedata.normalize('NFC', chu).lower()) if not t.isdigit()]
    return [f'{a} {b}' for a, b in zip(v, v[1:]) if not (a in _THUA and b in _THUA)]


def lap_chi_muc(tep):
    """{đường dẫn: nội dung} -> chỉ mục: mỗi cụm nằm ở tệp nào, mấy lần."""
    o, dai = collections.defaultdict(dict), {}
    for t, chu in tep.items():
        dem = collections.Counter(tu(chu))
        dai[t] = sum(dem.values()) or 1
        for c, n in dem.items():
            o[c][t] = n
    return {'o': o, 'dai': dai, 'tb': sum(dai.values()) / max(len(dai), 1)}


def hiem(cm, c):
    n, o = len(cm['dai']), len(cm['o'].get(c, {}))
    return math.log(1 + (n - o + 0.5) / (o + 0.5))


def doan_tep(cm, chu):
    """{tệp: điểm} của các tệp hợp nhất với câu, tổng bình phương bằng 1. Cụm càng hiếm càng nặng. Khớp quá ít thì trả rỗng, không đoán bừa."""
    diem, khop = collections.Counter(), collections.Counter()
    for c in set(tu(chu)):
        nang = hiem(cm, c)
        for t, f in cm['o'].get(c, {}).items():
            diem[t] += nang * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * cm['dai'][t] / cm['tb']))
            khop[t] += nang
    tot = diem.most_common(TEP_VIEC)
    if not tot or khop[tot[0][0]] < DU_RO:
        return {}
    return chuan({t: d for t, d in tot if d >= tot[0][1] * 0.35})


def chuan(diem):
    dai = math.sqrt(sum(d * d for d in diem.values())) or 1
    return {t: d / dai for t, d in diem.items()}


def trung(cm, viec):
    """Nhập các yêu cầu trùng ý làm một việc: [[việc gốc, việc trùng, ...]]. Người giao ghi `trung` bằng mã việc gốc thì nghe theo."""
    cum = [set(tu(v['hoi'])) for v in viec]
    mau = {c for c, n in collections.Counter(c for ds in cum for c in ds).items() if n >= CAU_MAU}
    nang = lambda ds: sum(hiem(cm, c) ** 2 for c in ds)  # noqa: E731
    cha = list(range(len(viec)))

    def goc(i):
        while cha[i] != i:
            i = cha[i]
        return i
    vi_tri = {v['ma']: i for i, v in enumerate(viec)}
    for i, a in enumerate(cum):
        for j in range(i):
            b, c = cum[j] - mau, (a - mau) & cum[j]
            if len(c) >= IT_CUM and nang(c) >= TRUNG * min(nang(a - mau), nang(b)):
                cha[goc(i)] = goc(j)
        if viec[i].get('trung') in vi_tri:
            cha[goc(i)] = goc(vi_tri[viec[i]['trung']])
    nhom = collections.defaultdict(list)
    for i, v in enumerate(viec):
        nhom[goc(i)].append(v)
    return list(nhom.values())


def giong(a, b):
    return sum(d * b.get(t, 0) for t, d in a.items())


def gia(luot):
    """Giá một agent chạy bấy nhiêu lượt gọi, quy về token đọc mới."""
    return round(NEN + MOI_LUOT * luot + GIA_LAI * (NEN * luot + MOI_LUOT * luot * luot / 2) + GIA_RA * RA_LUOT * luot)


def _luot(ds):
    """Số lượt cho một nhóm: việc nặng nhất tính đủ, việc sau bớt phần dò mã theo độ giống với các việc trước."""
    ds = sorted(ds, key=lambda v: -CO_LUOT[v['co']])
    n = CO_LUOT[ds[0]['co']] + sum(THEM_TRUNG * (len(v['cac_ma']) - 1) for v in ds)
    for i, v in enumerate(ds[1:], 1):
        n += CO_LUOT[v['co']] - LAM_QUEN * max(giong(v['tep'], k['tep']) for k in ds[:i])
    return n


def gop(viec):
    """Gộp tham lam: mỗi vòng gộp cặp nhóm bớt được nhiều nhất. Mức gấp chênh quá một bậc thì không chung nhóm, kẻo việc gấp phải chờ."""
    nhom = [[v] for v in viec]
    while True:
        tot = None
        for i, a in enumerate(nhom):
            for j in range(i + 1, len(nhom)):
                b = nhom[j]
                ab = a + b
                if max(v['muc'] for v in ab) - min(v['muc'] for v in ab) > 1:
                    continue
                if _giong_nhom(a, b) < CHUNG or _luot(ab) > TRAN_LUOT:
                    continue
                bot = gia(_luot(a)) + gia(_luot(b)) - gia(_luot(ab))
                if bot > 0 and (tot is None or bot > tot[0]):
                    tot = (bot, i, j)
        if not tot:
            return nhom
        nhom[tot[1]] += nhom.pop(tot[2])


def _giong_nhom(a, b):
    return sum(giong(x['tep'], y['tep']) for x in a for y in b) / (len(a) * len(b))


def xep(cm, viec):
    """[{ma, hoi, muc: 1..4, co, cho: [tệp] hoặc không có, trung: mã hoặc không có}] -> {luot: [[nhóm]], chua_ro: [mã], gia, gia_rieng}.
    Nhóm Gấp trước, cùng mức thì nhóm nặng trước. Hai nhóm có chung tệp chính không chạy cùng lượt."""
    ro, chua_ro, rieng = [], [], 0
    for ds in trung(cm, viec):
        cho = {t: 1 for v in ds for t in v.get('cho') or ()}
        tep = chuan(cho) if cho else doan_tep(cm, '\n'.join(v['hoi'] for v in ds))
        if not tep:
            chua_ro += [v['ma'] for v in ds]
            continue
        rieng += sum(gia(CO_LUOT[v['co']]) for v in ds)
        ro.append({'cac_ma': [v['ma'] for v in ds], 'muc': min(v['muc'] for v in ds), 'co': max((v['co'] for v in ds), key=CO_LUOT.get), 'tep': tep})
    nhom = []
    for ds in gop(ro):
        diem = collections.Counter()
        for v in ds:
            diem.update(v['tep'])
        n, tep = round(_luot(ds)), [t for t, _ in diem.most_common(TEP_VIEC)]
        nhom.append({'viec': [v['cac_ma'] for v in ds], 'muc': min(v['muc'] for v in ds), 'luot': n, 'gia': gia(n), 'tep': tep, 'chinh': tep[:3],
                     'model': 'sonnet' if all(v['co'] == 'nho' for v in ds) else 'opus', 'lon': any(v['co'] == 'lon' for v in ds)})
    nhom.sort(key=lambda g: (g['muc'], -g['luot']))
    luot = []
    for g in nhom:
        # không được chen lên trước một lượt có việc gấp hơn
        cho = next((lo for i, lo in enumerate(luot) if len(lo) < TRAN_CHAY and not any(set(k['chinh']) & set(g['chinh']) for k in lo)
                    and all(k['muc'] <= g['muc'] for sau in luot[i + 1:] for k in sau)), None)
        luot.append([g]) if cho is None else cho.append(g)
    return {'luot': luot, 'chua_ro': chua_ro, 'gia': sum(g['gia'] for g in nhom), 'gia_rieng': rieng}
