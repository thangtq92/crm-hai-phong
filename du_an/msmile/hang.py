"""Mã hàng, màu, size, Page, tài khoản: chuẩn hóa một chỗ, mọi nơi dùng chung. Không phụ thuộc dữ liệu."""
import json
import re
import unicodedata

from crm.core import bo_dau

SIZE = ['S', 'M', 'L', 'XL', '2XL', '3XL']
# ký hiệu trong nội dung đặt (không dấu, viết hoa) -> tên màu. Dài đứng trước ngắn khi so
KY_HIEU_MAU = {'XANH THAN': 'Xanh than', 'X THAN': 'Xanh than', 'XTHAN': 'Xanh than', 'XANH': 'Xanh', 'XT': 'Xanh than', 'XA': 'Xanh', 'THAN': 'Xanh than',
               'DEN': 'Đen', 'DE': 'Đen', 'DO': 'Đỏ', 'HONG': 'Hồng', 'HO': 'Hồng', 'CAM': 'Cam', 'CA': 'Cam', 'NAU': 'Nâu', 'NA': 'Nâu',
               'GHI': 'Ghi', 'GH': 'Ghi', 'GI': 'Ghi', 'TIM': 'Tím', 'TI': 'Tím', 'TM': 'Tím', 'VANG': 'Vàng', 'VA': 'Vàng',
               'COM': 'Cốm', 'CO': 'Cốm', 'TRANG': 'Trắng', 'TR': 'Trắng', 'BE': 'Be'}
MAU_SAC = ['Xanh', 'Xanh than', 'Đen', 'Đỏ', 'Hồng', 'Cam', 'Nâu', 'Ghi', 'Tím', 'Vàng', 'Cốm', 'Trắng', 'Be']
KHOA_MAU = {bo_dau(m).replace(' ', '-'): m for m in MAU_SAC}  # ô Màu thích trong hồ sơ lưu JSON các khóa này
_KH = '|'.join(sorted(KY_HIEU_MAU, key=len, reverse=True))
_SZ = r'3XL|XXXL|2XL|XXL|XL|L|M|S'
_MA = re.compile(r'(?:MBD|MDB|BD|DB|B|D)?\s*(\d{3})(?!\d|K\b|\.\d)')
_MAU_SZ = re.compile(rf'(?:(\d)\s*)?({_KH})(?:\s*[(\-]?\s*({_SZ})(?![A-Z]))?')
_SZ_RE = re.compile(rf'(?<![A-Z0-9])({_SZ})(?![A-Z0-9])')
_BO = re.compile(r'LKM|SUA TAM|LAN KHU MUI|\d+\s*LAN\b|-?\s*\d+\s*%|DOI SIZE|DOI MAU')


def chuan_size(s):
    s = re.sub(r'\s', '', str(s or '').upper())
    s = {'XXL': '2XL', 'XXXL': '3XL'}.get(s, s)
    return s if s in SIZE else ''


def chuan_mau(s):
    """'XA', 'xanh', 'Đen' -> tên màu chuẩn; lạ thì ''."""
    k = bo_dau(s).upper().replace('.', ' ').strip()
    return KY_HIEU_MAU.get(k) or next((m for m in MAU_SAC if bo_dau(m).upper() == k), '')


def khoa_mau(ds):
    """['Xanh than', 'đen', 'lạ'] -> ['xanh-than', 'den']."""
    return list(dict.fromkeys(bo_dau(m).replace(' ', '-') for m in map(chuan_mau, ds) if m))


def ten_mau(v):
    """Ô Màu thích (JSON) -> ['Xanh than', 'Đen']."""
    return [KHOA_MAU[k] for k in json.loads(v or '[]') if k in KHOA_MAU]


def chuan_ma(s):
    """'mbd522', '522', 'DB 522' -> 'BD522'; không ra mã thì ''."""
    m = _MA.search(bo_dau(s).upper())
    return 'BD' + m[1] if m else ''


_MA_NGOAI = re.compile(r'(?<![A-Z])(?:MBD|MDB|BD|DB)[\s-]?(\d{3})(?!\d)')


def ma_ngoai(ds, ten):
    """Mã BD### từ mã và tên hàng ở POS Cake. Chặt hơn chuan_ma: số trơ chỉ nhận khi cả mã đúng 3 chữ số, tên nhắc nhiều mã thì không đoán."""
    for s in ds:
        k = bo_dau(s).upper().strip()
        m = re.fullmatch(r'\d{3}', k) or _MA_NGOAI.match(k)
        if m:
            return 'BD' + m[m.re.groups]
    co = set(_MA_NGOAI.findall(bo_dau(ten).upper()))
    return 'BD' + co.pop() if len(co) == 1 else ''


def co_ma_bd(s):
    return bool(_MA_NGOAI.search(_gon(s)))


def ds_ma(s):
    """'BD358, BD360' -> ['BD358', 'BD360'] (giữ thứ tự, bỏ trùng)."""
    return list(dict.fromkeys('BD' + x for x in _MA.findall(bo_dau(s).upper())))


_THU = re.compile(r'(?<!GIA )(?<![A-Z])THU(?: LAI| VE| BO)*(?=\s*(?:[(:]|M?BD|MDB|DB|\d))')


def _gon(s):
    return bo_dau(unicodedata.normalize('NFC', str(s or '')).replace('ð', 'đ').replace('Ð', 'Đ')).upper()


def doc_thu_ve(s):
    """Món thu về trong đơn đổi: 'BD524NAM / THU BD398XTS' -> [BD398 Xanh than S]. Không có -> []."""
    p = _THU.split(_gon(s), maxsplit=1)
    return _doc(p[1]) if len(p) > 1 else []


def doc_noi_dung(s):
    """'BD522XAL + BD522DOL -10%' -> [{'ma':'BD522','mau_sac':'Xanh','size':'L','so_luong':1}, ...].
    Không đọc được gì -> []. Thiếu mã/màu/size thì để '' (size, mã được điền theo món bên cạnh khi chắc chắn). Phần 'thu về' không tính."""
    return _doc(_THU.split(_gon(s), maxsplit=1)[0])


def _doc(t):
    if ' SANG ' in t:  # "đổi 376 vàng sang 390 đỏ": chỉ món mới
        t = t.split(' SANG ')[-1]
    t = _BO.sub(' ', re.sub(r'(?<=X)\.(?=\s*THAN)', ' ', t))
    t = re.sub(r'(?<![A-Z0-9])([2-9])\s*X\s*(M?BD|MDB|DB)\s*(\d{3})', r'\2\3\1', t)  # '2xBD361XA' -> 'BD3612XA'
    t = re.sub(r'(BD|DB)(\d{3})([2-9])(?=[A-Z])', r'\1\2 \3', t)
    ra, ma = [], ''
    for doan in re.split(r'[+,;&\n]| VA (?=\d|BD|MBD)', t):
        vi = [(m.start(), m.end(), 'BD' + m[1]) for m in _MA.finditer(doan)]
        khuc = [(ma, doan)] if not vi else [(x[2], doan[x[1]:vi[i + 1][0] if i + 1 < len(vi) else None]) for i, x in enumerate(vi)]
        for m, k in khuc:
            co = bool(vi)
            k = re.sub(r'\bMAU\b', ' ', k)
            mon, cuoi = [], 0
            for x in _MAU_SZ.finditer(k):
                truoc = k[cuoi:x.start()]
                if x.start() and k[x.start() - 1].isalpha():  # nằm giữa một chữ khác
                    continue
                if not x[3] and x.end() < len(k) and k[x.end()].isalpha() and not re.match(rf'({_SZ})', k[x.end():]):
                    continue
                mon.append(dict(ma=m, mau_sac=KY_HIEU_MAU[x[2]], size=chuan_size(x[3]), so_luong=int(x[1] or 1)))
                cuoi = x.end()
                del truoc
            con = _SZ_RE.findall(_MAU_SZ.sub(' ', k))
            if con and mon:  # size viết chung ở cuối: "2Đen + 2Xanh (L)"
                for d in mon:
                    d['size'] = d['size'] or chuan_size(con[0])
            if not mon and co:
                mon = [dict(ma=m, mau_sac='', size=chuan_size(con[0]) if con else '', so_luong=1)]
            n = re.search(r'(?:X|SL)\s*(\d)\b(?!\s*XL)|\b(\d)\s*BO\b', k)
            if n and len(mon) == 1 and mon[0]['so_luong'] == 1:
                mon[0]['so_luong'] = int(n[1] or n[2]) or 1
            if m:
                ra += mon
                ma = m
    for i in range(len(ra) - 2, -1, -1):  # size chỉ ghi ở món cuối
        ra[i]['size'] = ra[i]['size'] or ra[i + 1]['size']
    gop = {}
    for d in ra:
        k = (d['ma'], d['mau_sac'], d['size'])
        if k in gop:
            gop[k]['so_luong'] += d['so_luong']
        else:
            gop[k] = d
    return list(gop.values())


def mo_ta(dong):
    """Các dòng món -> 'BD522 Xanh L, BD522 Đỏ L x2'."""
    return ', '.join(' '.join(x for x in (d['ma'], d.get('mau_sac'), d.get('size')) if x) + (f" x{d['so_luong']}" if d['so_luong'] > 1 else '')
                     for d in dong)


def chuan_page(s):
    """'Page 1 - Đồ Lụa' -> 'Page 1'; 'zalo' -> 'Zalo'; trống, '-' -> 'Chưa rõ'."""
    s = ' '.join(str(s or '').split())
    m = re.match(r'page\s*(\d+)', s, re.I)
    if m:
        return 'Page ' + m[1]
    return 'Chưa rõ' if s in ('', '-') or bo_dau(s) == 'chua ro' else s[0].upper() + s[1:]


def ten_page(s):
    """'Page 1 - Đồ Lụa' -> ('Page 1', 'Đồ Lụa'). Không có tên đi kèm thì None."""
    m = re.match(r'page\s*(\d+)\s*[-–—:|._(\[]+\s*(.*\w)', ' '.join(str(s or '').split()), re.I)
    return ('Page ' + m[1], m[2][:80]) if m and re.search(r'[^\W\d_]', m[2]) else None


def chuan_tk(s):
    """Tên tài khoản quảng cáo: 'TK2 - MSmile - Thẻ GBM' -> 'TK 2'; 'VIA01 -MSmile' -> 'VIA 1'; '1. Shopee - MSmile' -> 'Shopee'. Trống, '-' -> ''."""
    s = ' '.join(str(s or '').split())
    m = re.match(r'(tk|via)\s*0*(\d+)', s, re.I)
    return f'{m[1].upper()} {m[2]}' if m else 'Shopee' if 'shopee' in s.lower() else '' if s == '-' else s


def la_mess(tk):
    """Tài khoản Shopee không bán qua tin nhắn: không tính vào ROAS mess."""
    return 'shopee' not in bo_dau(tk)
