"""Phòng Media, phần nghề: chọn dạng video và skill hợp nhất cho một đề bài, chia khung cảnh theo thời lượng.

Không mạng, không CSDL. Dữ liệu ở media_dang (dạng), media_nganh (ngành), media_skill (skill chung); phần riêng dự án đọc bằng media_rieng.
Điểm gợi ý: ngành 40, mục tiêu 18, nguyên liệu đang có 20, kênh và độ dài 8, skill 10, riêng dự án cộng trừ tối đa 15, kết quả đã đăng cộng trừ tối đa 8.
Các mức này là mức tự đặt.
"""
import math

from .media_nganh import HOP, LUU_Y, NGANH
from .media_rieng import DANG, NGUYEN_LIEU, doc_rieng, nap_rieng, rieng_cua
from .media_skill import SKILL

__all__ = ['DANG', 'KENH', 'KHO', 'LUU_Y', 'MUC_TIEU', 'NGANH', 'NGUYEN_LIEU', 'SKILL', 'TEN', 'doc_rieng', 'nap_rieng', 'rieng_cua', 'goi_y', 'khung', 'soi_bai', 'chon_skill']

MUC_TIEU = [('nhan_biet', 'Nhiều người biết tới'), ('tin_nhan', 'Có tin nhắn hỏi mua'), ('don_hang', 'Ra đơn hàng'), ('khach_dn', 'Khách doanh nghiệp để lại thông tin'), ('huong_dan', 'Hướng dẫn cách dùng')]


def _k(ten, kho, dai, vung, nen):
    return dict(ten=ten, kho=kho, dai=dai, vung_an=dict(zip(('tren', 'duoi', 'trai', 'phai'), vung, strict=True)), nen=nen)


# vung_an: phần trăm khung hình không đặt chữ vì nút, chú thích của ứng dụng che. Mức tự đặt, xem trước trên trình quảng cáo trước khi chạy
KENH = {'tiktok': _k('TikTok', ['9:16'], [15, 60], (10, 22, 4, 13), 'tiktok'), 'reels': _k('Reels (Facebook, Instagram)', ['9:16'], [15, 60], (12, 24, 4, 10), 'facebook'),
        'fb_tin': _k('Facebook bảng tin, quảng cáo tin nhắn', ['4:5', '1:1', '9:16'], [15, 60], (6, 8, 4, 4), 'facebook'), 'shorts': _k('YouTube Shorts', ['9:16'], [15, 60], (10, 22, 4, 13), 'youtube'),
        'youtube': _k('YouTube ngang', ['16:9'], [60, 600], (4, 10, 4, 4), 'youtube'), 'linkedin': _k('LinkedIn', ['16:9', '1:1', '4:5'], [30, 180], (4, 8, 4, 4), 'khac'),
        'zalo': _k('Zalo', ['9:16', '16:9', '1:1'], [15, 90], (8, 12, 4, 4), 'khac'), 'web': _k('Trang web, trang bán hàng', ['16:9', '9:16'], [20, 180], (4, 10, 4, 4), 'khac'),
        'trinh_chieu': _k('Trình chiếu, gửi riêng khách', ['16:9'], [60, 300], (4, 6, 4, 4), 'khac')}
KHO = {'9:16': 'Dọc 9:16', '4:5': 'Gần vuông 4:5', '1:1': 'Vuông 1:1', '16:9': 'Ngang 16:9'}
TEN = {**dict(NGANH), **dict(MUC_TIEU), **dict(NGUYEN_LIEU)}
DU_VIDEO, DU_XEM = 5, 100  # dưới 5 video thì chưa so; video dưới 100 lượt xem không tính


# ---------- Đọc đề bài ----------
def so(v):
    """Số không âm, None nếu để trống hoặc không phải số."""
    if isinstance(v, bool) or v in (None, ''):
        return None
    try:
        n = float(v)
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) and n >= 0 else None


def lieu(bai):
    v = bai.get('nguyen_lieu')
    return [n for n in (v if isinstance(v, (list, tuple)) else [v]) if isinstance(n, str) and n in TEN]


def nganh_cua(bai, r):
    return next((n for n in (bai.get('nganh'), r['nganh']) if isinstance(n, str) and n in LUU_Y), 'khac')


def cac_dau(chu):
    """Tách ô nỗi đau thành từng nỗi đau: xuống dòng, chấm phẩy, dấu phẩy, dấu cộng."""
    s = str(chu or '')
    for d in (';', '+', ',', ' và '):
        s = s.replace(d, '\n')
    return [x.strip(' .-') for x in s.split('\n') if x.strip(' .-')]


def soi_bai(bai, rieng=None):
    """Đề bài còn thiếu gì trước khi viết kịch bản. Dùng chung cho mọi dạng nên để riêng, không lặp trong từng gợi ý."""
    r = rieng_cua(rieng)
    n, kq = nganh_cua(bai, r), []
    for o, cau in (('san_pham', 'Chưa chọn sản phẩm hoặc gói'), ('khach', 'Chưa ghi khách là ai: tuổi, đang làm gì, xem video lúc nào'), ('noi_dau', 'Chưa có nỗi đau. Lấy một câu khách hay than, giữ nguyên lời họ'),
                   ('bang_chung', f"Chưa có bằng chứng. Ngành này khách tin: {LUU_Y[n]['bang_chung']}"), ('kenh', 'Chưa chọn kênh đăng'), ('muc_tieu', 'Chưa chọn mục tiêu')):
        if not str(bai.get(o) or '').strip():
            kq.append(cau)
    if len(dau := cac_dau(bai.get('noi_dau'))) > 1:
        kq.append(f'Đề bài có {len(dau)} nỗi đau. Giữ "{dau[0][:60]}" cho video này, các nỗi đau còn lại mỗi cái một video')
    if not lieu(bai):
        kq.append('Chưa ghi đang có nguyên liệu gì, nên gợi ý cách làm còn thô')
    return kq


# ---------- Kết quả đã đăng ----------
def _do(x, muc_tieu):
    """Một video đạt bao nhiêu theo mục tiêu. None khi chưa đủ số để tính."""
    xem, dem = so(x.get('xem')), so(x.get({'nhan_biet': 'giu3', 'huong_dan': 'giu3', 'don_hang': 'don'}.get(muc_tieu, 'tin')))
    if xem is None or xem < DU_XEM or dem is None:
        return None
    return dem if muc_tieu in ('nhan_biet', 'huong_dan') else dem / xem * 1000


def _tb(ds):
    """Trung bình sau khi bỏ video cao nhất và thấp nhất, để một video nổi bất thường không kéo cả dạng."""
    ds = sorted(ds)[1:-1]
    return sum(ds) / len(ds)


def _lich_su(ls, muc_tieu, dang):
    """(điểm cộng trừ, câu giải thích) của một dạng theo các video đã đăng."""
    dong = [x for x in (ls or []) if isinstance(x, dict) and x.get('dang')]
    cua = [v for x in dong if x['dang'] == dang and (v := _do(x, muc_tieu)) is not None]
    khac = [v for x in dong if x['dang'] != dang and (v := _do(x, muc_tieu)) is not None]
    if not any(x['dang'] == dang for x in dong):
        return 0, ''
    if len(cua) < DU_VIDEO:
        return 0, f'Mới có {len(cua)} video dạng này đủ số để so, chưa tới {DU_VIDEO} nên chưa kết luận'
    if len(khac) < DU_VIDEO:
        return 0, f'Đã có {len(cua)} video dạng này nhưng chưa đủ {DU_VIDEO} video dạng khác để so'
    a, b = _tb(cua), _tb(khac)
    ten = {'nhan_biet': '% còn xem sau 3 giây', 'huong_dan': '% còn xem sau 3 giây', 'don_hang': 'đơn trên 1.000 lượt xem'}.get(muc_tieu, 'tin nhắn trên 1.000 lượt xem')
    d = 0 if a == b == 0 else max(-8, min(8, 6 * math.log2(max(a, 1e-9) / max(b, 1e-9))))
    d = round(d * len(cua) / (len(cua) + 5))  # càng nhiều video càng tin
    dau = lambda v: f'{v:.1f}'.replace('.', ',')
    return d, f"{len(cua)} video dạng này đạt {dau(a)} {ten}, dạng khác {dau(b)}: {'cộng' if d > 0 else 'trừ' if d < 0 else 'không cộng trừ'}{f' {abs(d)} điểm' if d else ''}"


# ---------- Chọn skill ----------
def _diem_skill(k, s, dang, nganh, co, tran):
    if dang not in s['dang'] or s.get('chi_nganh') and nganh not in s['nganh'] and dang not in s.get('moi_nganh', ()):
        return None
    if k == 'tu_lam':
        return 2 + 2 * (dang in s['manh']) + (1 if co & set(s['lieu']) else 0)
    d = 3 + 2 * (dang in s['manh']) + 2 * (nganh in s['nganh']) + 3 * bool(s.get('rieng'))
    if s['lieu']:
        d += 2 if co & set(s['lieu']) else -6
    if s['chi'] == 2:
        d -= 6 * (tran == 0) + 2 * bool(co & {'canh_that', 'nguoi_noi'})  # có cảnh thật thì dựng từ cảnh thật trước, vừa rẻ vừa đáng tin
    return max(0, min(10, d))


def chon_skill(viec, dang, bai, rieng=None):
    """[(khóa, điểm)] các skill làm được việc này cho dạng này, hợp nhất đứng đầu. Luôn có ít nhất 'tu_lam'."""
    r = rieng_cua(rieng)
    co, n, tran = set(lieu(bai)) or {'chua_co'}, nganh_cua(bai, r), so(bai.get('tran_chi'))
    ds = [(k, d) for k, s in r['skill'].items() if viec in s['viec'] and (d := _diem_skill(k, s, dang, n, co, tran)) is not None]
    return sorted(ds, key=lambda x: (-x[1], r['skill'][x[0]]['chi'], x[0])) or [('tu_lam', 0)]


def _ghep(ds):
    return ds[0] if len(ds) == 1 else ', '.join(ds[:-1]) + ' và ' + ds[-1]


def _thuong(s):
    return s[:1].lower() + s[1:]


def _cham_dang(k, d, bai, r, ls):
    n, co, co_ghi = nganh_cua(bai, r), set(lieu(bai)) - {'chua_co'}, bool(lieu(bai))
    ly, thieu = [], []
    h, vs = HOP[n].get(k, (0, ''))
    diem = h * 4 or -15  # dạng lạc ngành thì đẩy xuống hẳn
    if vs:
        ly.append(vs)
    if (mt := bai.get('muc_tieu')) in d['muc_tieu']:
        i = d['muc_tieu'].index(mt)
        diem += (18, 14, 11, 8)[min(i, 3)]
        if i < 2:
            ly.append(f"Hợp mục tiêu {_thuong(TEN[mt])}: cảnh cuối {_thuong(d['canh'][-1]['viec'])}")
    dung = [x for x in d['nguyen_lieu'] if x in co]
    if dung:
        diem += 10 + 5 * (dung[0] == d['nguyen_lieu'][0]) + 5 * (len(dung) > 1)
        bc = [c['ten'] for c in d['canh'] if c['vai'] in (('bang_chung',) if dung[0] in ('loi_khach', 'ho_so') else ('giai_phap',))]
        ly.append(f"Đang có {_ghep([_thuong(TEN[x]) for x in dung[:3]])}, dùng ngay được cho cảnh {_thuong(bc[0])}")
    elif co_ghi:
        diem += d['tu_dung']
    else:
        diem += 5
    for can_mot, cau in d['phai_co']:
        if co_ghi and not co & set(can_mot):
            diem -= 14
            thieu.append(cau)
    if (kenh := KENH.get(bai.get('kenh'))) and not set(kenh['kho']) & set(d['kho']):
        diem -= 8
        thieu.append(f"{kenh['ten']} dùng khổ {_ghep(kenh['kho'])}, dạng này thường làm khổ {_ghep(d['kho'])}")
    elif kenh:
        diem += 4
    giay, (it, nhieu) = so(bai.get('giay')), d['dai']
    if giay and it <= giay <= nhieu:
        diem += 4
    elif giay:
        diem -= min(12, round(8 * abs(math.log2(giay / (it if giay < it else nhieu)))) + 2)
        thieu.append(f'Dạng này hợp {it} đến {nhieu} giây, đề bài đang đặt {giay:g} giây')
    ty = sum(c['ty_le'] for c in d['canh'] if c['vai'] == 'bang_chung')
    if ty >= 25 and not str(bai.get('bang_chung') or '').strip():
        diem -= 3
        thieu.append(f"{ty}% thời lượng là bằng chứng mà đề bài chưa có. Ngành này khách tin: {LUU_Y[n]['bang_chung']}")
    if c := r['cong'].get(k):
        diem += c['diem']
        (ly if c['diem'] >= 0 else thieu).append(c['vi_sao']) if c['vi_sao'] else None
    cong, cau = _lich_su(ls, mt, k)
    return diem + cong, ly, thieu, cau


def goi_y(bai, rieng=None, lich_su=None):
    """Tối đa 5 cách làm hợp nhất, giảm dần. Mỗi dạng đi với skill hợp nhất của nó."""
    r, kq = rieng_cua(rieng), []
    for k, d in r['dang'].items():
        diem, ly, thieu, cau = _cham_dang(k, d, bai, r, lich_su)
        co_viec = {}
        for w in ('dung', 'kich_ban'):
            for ma, p in chon_skill(w, k, bai, r):
                co_viec[ma] = max(p, co_viec.get(ma, 0))
        sk = min(co_viec, key=lambda m: (-co_viec[m], r['skill'][m]['chi'], m))
        s = r['skill'][sk]
        dung = sk if 'dung' in s['viec'] else chon_skill('dung', k, bai, r)[0][0]
        kem = [m for m in dict.fromkeys([*r['kem'].get('kich_ban', []), *([dung] if dung != sk else [])]) if m != sk and (m == dung or k in r['skill'][m]['dang'])]
        ly.append(f"{s['ten']}: {_thuong(s['uu_diem'])}")
        if so(bai.get('tran_chi')) == 0 and s['ton_tien']:
            thieu.append(f"{s['ten']} có bước tốn tiền mà đề bài đặt trần chi 0 đồng")
        elif s['ton_tien'] and so(bai.get('tran_chi')) is None:
            thieu.append('Chưa đặt trần chi. Cách này có bước tốn tiền, phải có người duyệt chi trước khi làm')
        kho = next((x for x in [bai.get('kho'), *(KENH.get(bai.get('kenh')) or {'kho': []})['kho']] if x in d['kho']), d['kho'][0])
        giay = so(bai.get('giay')) or round((d['dai'][0] + min(d['dai'][1], (KENH.get(bai.get('kenh')) or {'dai': d['dai']})['dai'][1])) / 2)
        kq.append(dict(dang=k, ten_dang=d['ten'], skill=sk, ten_skill=s['ten'], skill_dung=dung, kem=kem, diem=max(0, min(100, round(diem + co_viec[sk]))), ly_do=ly, can=list(dict.fromkeys([*d['can'], *s['can'][:2]])),
                       thieu=thieu, kho=kho, giay=giay, chi=s['chi'], lich_su=cau))
    return sorted(kq, key=lambda x: (-x['diem'], len(x['thieu']), x['dang']))[:5]


# ---------- Khung cảnh ----------
def khung(dang, giay, rieng=None):
    """Chia cảnh của một dạng cho vừa đúng số giây. Ngắn quá thì bỏ bớt cảnh giữa, dài quá thì câu móc và lời mời vẫn giữ ngắn."""
    d = rieng_cua(rieng)['dang'].get(dang) if isinstance(dang, str) else dang
    if not d:
        raise ValueError(f'Không có dạng video {dang}')
    giay = max(5, min(1200, so(giay) or sum(d['dai']) / 2))
    canh = list(d['canh'])
    while len(canh) > 3 and giay / len(canh) < 2:
        canh.remove(min(canh[1:-1], key=lambda c: c['ty_le']))
    dai, khoa = {}, set()
    while True:
        con, tong = giay - sum(dai[i] for i in khoa), sum(c['ty_le'] for i, c in enumerate(canh) if i not in khoa)
        dai.update({i: c['ty_le'] / tong * con for i, c in enumerate(canh) if i not in khoa})
        if not (vuot := [i for i, c in enumerate(canh) if i not in khoa and c['tran'] and dai[i] > c['tran']]):
            break
        dai.update({i: canh[i]['tran'] for i in vuot})
        khoa |= set(vuot)
    buoc, kq, chay, truoc = .5 if giay <= 60 else 1, [], 0, 0
    for i, c in enumerate(canh):
        chay += dai[i]
        den = giay if i == len(canh) - 1 else max(truoc + 1, round(chay / buoc) * buoc)
        kq.append(dict(ten=c['ten'], vai=c['vai'], tu=_gon_so(truoc), den=_gon_so(den), viec=c['viec'], meo=c['meo']))
        truoc = den
    return kq


def _gon_so(x):
    return int(x) if x == int(x) else round(x, 1)
