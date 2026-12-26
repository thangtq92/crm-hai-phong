"""Nhập khách từ Excel/CSV hoặc Google Sheet, xuất danh sách khách. Tệp tải lên coi là không tin cậy."""
import csv
import datetime as dt
import hashlib
import io
import lzma
import os
import posixpath
import re
import struct
import unicodedata
import zipfile
import zlib
from xml.etree import ElementTree as ET

from . import core, du_an, google_sheet, ho_so, quyen, rules
from .api_khach import _trong_tt, loc_khach
from .core import (NGUON, Ctx, Loi, Tep, bay_gio, chen, chuan_sdt, chuoi, cong_ngay, doc_int, hom_nay, nhat_ky, one,
                   route)

TOI_DA_GIAI_NEN = 25 * 1024 * 1024
TOI_DA_DONG = 5000
TOI_DA_DONG_SHEET = 20000  # Sheet ghi lâu ngày thường dài hơn một tệp
TOI_DA_COT = 200
TOI_DA_O = 4000
SO_DONG_DO = 10  # tìm dòng tiêu đề trong từng này dòng đầu
QUA_DONG = f'Tệp có hơn {TOI_DA_DONG:,} dòng. Hãy tách thành nhiều tệp nhỏ rồi nhập lần lượt'.replace(',', '.')
HONG = 'Không đọc được tệp Excel này. Hãy mở bằng Excel, lưu lại dạng .xlsx rồi thử lại'

# Tên cột đã bỏ dấu, viết thường. Đứng trước thì được ưu tiên khi nhiều cột cùng nghĩa.
COT = {
    'phone': ['sdt', 'so dien thoai', 'dien thoai', 'so dt', 'dt', 'phone number', 'phone', 'mobile', 'mobile phone',
              'so di dong', 'di dong', 'so phone', 'tel', 'telephone', 'so lien he', 'lien he', 'so zalo', 'zalo',
              'whatsapp number'],
    'name': ['ho ten', 'ho va ten', 'ten khach hang', 'ten khach', 'ho ten khach hang', 'ho ten khach', 'full name',
             'fullname', 'customer name', 'khach hang', 'ten', 'ten kh', 'name', 'khach', 'first name', 'ten nguoi nhan',
             'nguoi nhan', 'ten zalo', 'ten facebook'],
    'ho': ['ho', 'last name', 'ho dem', 'ho va ten dem'],
    'area': ['khu vuc', 'tinh', 'tinh thanh', 'tinh thanh pho', 'thanh pho', 'tinh tp', 'tp', 'province', 'city', 'state',
             'area', 'region', 'vung', 'noi o', 'dia ban', 'dia chi', 'address', 'street address', 'quan huyen'],
    'age': ['tuoi', 'do tuoi', 'age', 'nam sinh'],
    'source': ['nguon', 'nguon khach', 'nguon data', 'nguon khach hang', 'source', 'kenh', 'platform', 'nen tang'],
    'campaign': ['chien dich', 'ten chien dich', 'campaign', 'campaign name', 'camp'],
    'ad_content': ['noi dung quang cao', 'quang cao', 'mau quang cao', 'ten quang cao', 'ad content', 'ad name', 'ad',
                   'bai quang cao'],
    'note': ['ghi chu', 'note', 'notes', 'nhu cau', 'noi dung', 'van de', 'loi nhan', 'message',
             'comment'],
    'xung_ho': ['xung ho', 'danh xung', 'gioi tinh', 'gender'],
    'consent': ['dong y cskh', 'dong y cham soc', 'dong y', 'consent'],
    'status': ['trang thai', 'tinh trang', 'ket qua', 'status'],
    'delivered': ['ngay nhan', 'ngay nhan hang', 'ngay khach nhan', 'ngay mua', 'ngay giao', 'ngay giao hang', 'don gan nhat'],
    'mua': ['san pham da mua', 'san pham', 'da mua', 'don hang'],
    'tien': ['tong tien', 'thanh tien', 'gia tri don', 'so tien'],
}
TRA_COT = {a: (f, i) for f, ds in COT.items() for i, a in enumerate(ds)}
CHUA_COT = [('phone', r'so dien thoai|dien thoai|sdt|phone|so dt'), ('name', r'ho va ten|ho ten|ten khach'),
            ('area', r'khu vuc|tinh thanh|thanh pho'), ('campaign', r'chien dich'), ('ad_content', r'quang cao'),
            ('note', r'ghi chu'), ('source', r'nguon'), ('age', r'tuoi')]
TU_CHOI = re.compile(r'\b(tu choi|khong dong y|dung goi|khong goi|dnc)\b')
KHONG_PHAI = re.compile(r'\b(nhan vien|nv|sale|sales|telesale|phu trach|gioi thieu|cong ty|id|ma|ngay|verified)\b')
DAI = {'name': 120, 'area': 200, 'age': 40, 'source': 100, 'campaign': 200, 'ad_content': 500, 'note': 2000, 'xung_ho': 20}
DAI_THEM = {'consent': 100, 'status': 100, 'delivered': 40, 'mua': 300, 'tien': 40}
XUNG_HO = {'anh': 'Anh', 'chi': 'Chị', 'co': 'Cô', 'chu': 'Chú', 'bac': 'Bác', 'em': 'Em', 'ong': 'Ông', 'ba': 'Bà',
           'nam': 'Anh', 'male': 'Anh', 'mr': 'Anh', 'nu': 'Chị', 'female': 'Chị', 'ms': 'Chị', 'mrs': 'Chị'}
NGUON_TAT = {'fb': 'Facebook Ads', 'ig': 'Facebook Ads', 'facebook': 'Facebook Ads', 'instagram': 'Facebook Ads',
             'facebook ad': 'Facebook Ads', 'quang cao facebook': 'Facebook Ads', 'fb ads': 'Facebook Ads',
             'tik tok': 'TikTok', 'tiktok ads': 'TikTok', 'web': 'Website'}


def bo_dau(s):
    s = unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd'))
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


# Ô của dự án có "nhap": nhận cột theo đúng tên ô (chỉ nhường tên chung khi tên đó là của cột khác ngoài ghi chú)
for _t in ho_so.NHAP:
    if TRA_COT.get(bo_dau(_t['ten']), ('note',))[0] == 'note':
        TRA_COT[bo_dau(_t['ten'])] = ('o_' + _t['khoa'], 0)
NGUON_CHUAN = {**NGUON_TAT, **{bo_dau(n): n for n in NGUON}}


def sach(v, dai=TOI_DA_O):
    s = unicodedata.normalize('NFC', str(v if v is not None else ''))
    s = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufeff\u200b]', '', s.replace('_x000D_', '')).strip()
    if s[:1] == "'" and s[1:2] in tuple('=+-@'):  # dấu ' do chính phần xuất tệp thêm vào
        s = s[1:]
    return s[:dai]


# ---------- Số điện thoại ----------
def mot_sdt(s):
    s = str(s or '').strip()
    d = re.sub(r'\D', '', s)
    if len(d) == 10 and d[0] == '2' and not s.startswith('+'):
        s = '0' + d  # số bàn 11 số bị Excel bỏ mất số 0
    p = chuan_sdt(s)
    # Số 11 chữ số chỉ còn ở số bàn (02x); di động 11 số là gõ thừa
    return '' if len(p) == 11 and not p.startswith('02') else p


def cac_sdt(s):
    """Mọi số hợp lệ trong một ô, giữ thứ tự ('0912... / 0987...')."""
    s = str(s or '')
    p = mot_sdt(s)
    if p:
        return [p]
    ds = [mot_sdt(m) for m in re.split(r'[/,;|&\n]|\s-\s|\s+(?:hoặc|và)\s+', s)]
    if not any(ds):
        ds = [mot_sdt(m) for m in re.findall(r'(?<!\d)\d{9,11}(?!\d)', s)]
    return list(dict.fromkeys(m for m in ds if m))


# ---------- Đọc .xlsx ----------
class _Dung(Exception):
    pass


def _ten(tag):
    return tag.rsplit('}', 1)[-1]


class _Goc:
    """Bộ nhận của ElementTree, không dựng cây để tệp lớn không ngốn bộ nhớ."""
    def start(self, tag, attrib): pass
    def end(self, tag): pass
    def data(self, s): pass
    def close(self): return self

    def doctype(self, *a):
        raise Loi(HONG)


class _Rels(_Goc):
    def __init__(self):
        self.ds = []

    def start(self, tag, a):
        if _ten(tag) == 'Relationship':
            self.ds.append((a.get('Id', ''), a.get('Type', '').rsplit('/', 1)[-1], a.get('Target', '')))


class _Workbook(_Goc):
    def __init__(self):
        self.ds = []

    def start(self, tag, a):
        if _ten(tag) == 'sheet':
            rid = next((v for k, v in a.items() if _ten(k) == 'id' and k != 'id'), '')
            self.ds.append((a.get('state', 'visible') != 'visible', rid))


class _CoChu(_Goc):
    """Gom chữ trong <t>, bỏ phần phiên âm <rPh>."""
    def __init__(self):
        self.chu, self.dai, self.nghe, self.bo = [], 0, False, 0

    def moi(self):
        self.chu, self.dai = [], 0

    def data(self, s):
        if self.nghe and not self.bo and self.dai < TOI_DA_O:
            self.chu.append(s[:TOI_DA_O - self.dai])
            self.dai += len(self.chu[-1])


class _ChuChung(_CoChu):
    def __init__(self):
        super().__init__()
        self.ds = []

    def start(self, tag, a):
        t = _ten(tag)
        if t == 'si':
            self.moi()
        elif t == 't':
            self.nghe = True
        elif t == 'rPh':
            self.bo += 1

    def end(self, tag):
        t = _ten(tag)
        if t == 'si':
            self.ds.append(''.join(self.chu))
        elif t == 't':
            self.nghe = False
        elif t == 'rPh':
            self.bo -= 1


def _so_cot(ref):
    n = 0
    for ch in ref:
        if not 'A' <= ch <= 'Z':
            break
        n = n * 26 + ord(ch) - 64
        if n > 20000:
            break
    return n - 1  # -1 nếu tọa độ không có chữ cột


class _Sheet(_CoChu):
    def __init__(self, chung, toi_da):
        super().__init__()
        self.toi_da = toi_da
        self.chung, self.dong, self.o = chung, [], {}
        self.hang = self.cot = 0
        self.cot = -1
        self.kieu = 'n'

    def start(self, tag, a):
        t = _ten(tag)
        if t == 'row':
            r = a.get('r', '')
            self.hang = int(r) if r.isdecimal() and len(r) < 9 else self.hang + 1
            self.o, self.cot = {}, -1
        elif t == 'c':
            c = _so_cot(a.get('r', ''))
            self.cot = c if c >= 0 else self.cot + 1
            self.kieu = a.get('t', 'n')
            self.moi()
        elif t in ('v', 't'):
            self.nghe = True
        elif t == 'rPh':
            self.bo += 1

    def end(self, tag):
        t = _ten(tag)
        if t in ('v', 't'):
            self.nghe = False
        elif t == 'rPh':
            self.bo -= 1
        elif t == 'c':
            v = sach(self.gia_tri(''.join(self.chu)))
            if v and self.cot < TOI_DA_COT:
                self.o[self.cot] = v
        elif t == 'row' and self.o:
            self.dong.append((self.hang, self.o))
            self.o = {}
            if len(self.dong) > self.toi_da + SO_DONG_DO:
                raise _Dung

    def gia_tri(self, v):
        if self.kieu == 's':
            v = v.strip()
            return self.chung[int(v)] if v.isdecimal() and len(v) < 10 and int(v) < len(self.chung) else ''
        if self.kieu == 'e':
            return ''
        if self.kieu == 'n' and v:
            try:  # 9.12345678E8 hoặc 912345678.0 -> 912345678
                f = float(v)
                if f.is_integer() and abs(f) < 1e15:
                    return str(int(f))
            except (ValueError, OverflowError):
                pass
        return v


class _Goi:
    """Tệp zip có hạn mức giải nén chung cho mọi phần được đọc."""
    def __init__(self, raw):
        self.z = zipfile.ZipFile(io.BytesIO(raw))
        self.con = TOI_DA_GIAI_NEN

    def co(self, ten):
        return ten in self.z.NameToInfo

    def doc(self, ten, nhan):
        i = self.z.getinfo(ten)
        if i.flag_bits & 1:
            raise Loi('Tệp đang đặt mật khẩu. Hãy bỏ mật khẩu rồi thử lại')
        if i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise Loi(HONG)
        with self.z.open(i) as f:
            b = f.read(self.con + 1)
        self.con -= len(b)
        if self.con < 0:
            raise Loi('Tệp Excel quá lớn sau khi mở ra (tối đa 25 MB). Hãy tách nhỏ hoặc xóa bớt trang tính')
        s = b.decode('utf-16' if b[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
        del b
        if '<!DOCTYPE' in s or '<!ENTITY' in s:
            raise Loi('Tệp Excel có nội dung không an toàn nên không được nhập')
        p = ET.XMLParser(target=nhan)
        try:
            for k in range(0, len(s), 65536):  # đưa vào dạng chuỗi nên khai báo encoding trong tệp không có tác dụng
                p.feed(s[k:k + 65536])
            p.close()
        except _Dung:
            pass
        return nhan


def _rels(g, tep):
    """rels của một phần: [(id, loại, đường dẫn đầy đủ)]"""
    d, f = posixpath.split(tep)
    r = posixpath.join(d, '_rels', f + '.rels')
    if not g.co(r):
        return []
    return [(i, loai, posixpath.normpath(posixpath.join('/' + d, dich)).lstrip('/')) for i, loai, dich in g.doc(r, _Rels()).ds]


def cac_bang_xlsx(raw, toi_da=TOI_DA_DONG):
    g = _Goi(raw)
    g.con *= toi_da // TOI_DA_DONG
    wb = next((d for _, loai, d in _rels(g, '') if loai == 'officeDocument'), 'xl/workbook.xml')
    if not g.co(wb):
        raise Loi(HONG)
    rel = _rels(g, wb)
    dich = {i: d for i, loai, d in rel if loai == 'worksheet'}
    ss = next((d for _, loai, d in rel if loai == 'sharedStrings'), 'xl/sharedStrings.xml')
    chung = g.doc(ss, _ChuChung()).ds if g.co(ss) else []
    # Trang đang ẩn xét sau cùng
    for _, rid in sorted(g.doc(wb, _Workbook()).ds, key=lambda t: t[0])[:50]:
        if g.co(dich.get(rid, '')):
            d = g.doc(dich[rid], _Sheet(chung, toi_da)).dong
            if d:
                yield d


# ---------- Đọc .csv ----------
def giai_ma(raw):
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return raw.decode('utf-16', 'replace')
    dau = raw[:400]
    if dau.count(0) > len(dau) // 5:  # UTF-16 không có BOM
        return raw.decode('utf-16-le' if dau[1::2].count(0) >= dau[::2].count(0) else 'utf-16-be', 'replace')
    if b'\0' in dau:
        raise Loi('Đây không phải tệp Excel hoặc CSV')
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('cp1258', 'replace')


def bang_csv(raw):
    s = giai_ma(raw)
    m = re.match(r'sep=(.)\r?\n', s)
    lech = 0
    if m:
        s, lech = s[m.end():], 1

    def doc(dau, toi_da):
        kq = []
        for i, r in enumerate(csv.reader(io.StringIO(s, newline=''), delimiter=dau), 1 + lech):
            o = {k: v for k, v in enumerate(map(sach, r[:TOI_DA_COT])) if v}
            if o:
                kq.append((i, o))
                if len(kq) >= toi_da:
                    break
        return kq

    def diem(dau):
        d = doc(dau, SO_DONG_DO)
        return tim_tieu_de(d)[0], max((len(o) for _, o in d), default=0)

    return doc(max([m[1]] if m else [',', ';', '\t'], key=diem), TOI_DA_DONG + SO_DONG_DO + 1)


# ---------- Hiểu nội dung ----------
def nhan_cot(o):
    """{cột: chữ} của dòng tiêu đề -> (điểm, {trường: [cột theo thứ tự ưu tiên]})"""
    diem, kq = 0, {}
    for c, v in o.items():
        h = bo_dau(v[:200])
        if h in TRA_COT:
            f, i = TRA_COT[h]
            diem += 2
        else:
            if KHONG_PHAI.search(h):
                continue
            f, i = next((f for f, mau in CHUA_COT if re.search(rf'\b(?:{mau})\b', h)), None), 100
            if not f:
                continue
            diem += 1
        kq.setdefault(f, []).append((i, c))
    return diem, {f: [c for _, c in sorted(ds)] for f, ds in kq.items()}


def tim_tieu_de(dong):
    """(điểm, vị trí, cột) của dòng giống tiêu đề nhất; điểm 0 nếu không có cột số điện thoại."""
    tot = (0, -1, {})
    for i, (_, o) in enumerate(dong[:SO_DONG_DO]):
        d, cot = nhan_cot(o)
        if 'phone' in cot and d > tot[0]:
            tot = (d, i, cot)
    return tot


def chuan_nguon(s):
    return NGUON_CHUAN.get(bo_dau(s), s)


def chuan_tuoi(s):
    if re.fullmatch(r'(19|20)\d\d', s):
        n = dt.date.today().year - int(s)
        return str(n) if 0 < n < 110 else ''
    n = doc_ngay_o(s)  # ngày sinh đầy đủ
    return str(dt.date.today().year - int(n[:4])) if n and int(n[:4]) > 1900 and dt.date.today().year - int(n[:4]) < 110 else s


def doc_ngay_o(s):
    """Ngày trong ô Excel: 25/12/2026, 2026-12-25 hoặc số thứ tự ngày của Excel. Sai thì ''."""
    s = str(s or '').strip()
    try:
        if re.fullmatch(r'\d{5}(\.\d+)?', s):
            return (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(s)))).isoformat()
        m = re.match(r'(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})', s)
        if m:
            return dt.date(int(m[1]), int(m[2]), int(m[3])).isoformat()
        m = re.match(r'(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})', s)
        return dt.date(int(m[3]), int(m[2]), int(m[1])).isoformat() if m else ''
    except (ValueError, OverflowError):
        return ''


def doc_tep(raw, ten, toi_da=TOI_DA_DONG):
    duoi = os.path.splitext(ten)[1].lower()
    if not raw:
        raise Loi('Tệp trống')
    if raw[:4] == b'\xd0\xcf\x11\xe0':
        raise Loi('Tệp dạng Excel cũ (.xls) hoặc có mật khẩu. Hãy mở bằng Excel, lưu lại dạng .xlsx không mật khẩu')
    if duoi not in ('', '.xlsx', '.xlsm', '.csv', '.tsv', '.txt'):
        raise Loi('Chỉ nhận tệp .xlsx hoặc .csv')
    if raw[:2] == b'PK' or duoi in ('.xlsx', '.xlsm'):
        co = False
        try:
            for dong in cac_bang_xlsx(raw, toi_da):
                co = True
                d = tim_tieu_de(dong)
                if d[0]:
                    return dong, d
        except (zipfile.BadZipFile, zipfile.LargeZipFile, ET.ParseError, zlib.error, lzma.LZMAError, struct.error, KeyError,
                IndexError, ValueError, EOFError, OSError, RuntimeError):
            raise Loi(HONG)
    else:
        try:
            dong = bang_csv(raw)
        except csv.Error:
            raise Loi('Không đọc được tệp CSV này. Hãy mở bằng Excel, lưu lại dạng .xlsx rồi thử lại')
        co, d = bool(dong), tim_tieu_de(dong)
        if d[0]:
            return dong, d
    if not co:
        raise Loi('Tệp không có dữ liệu')
    raise Loi('Không tìm thấy cột số điện thoại. Hãy đặt tên cột là "SĐT" ở một trong 10 dòng đầu')


def da_co(db, sdt, user):
    """{số: 'tên, do ai phụ trách'} của các số đã có trong phần mềm. Sale không thấy tên khách của người khác."""
    kq, sdt = {}, list(sdt)
    for i in range(0, len(sdt), 500):
        nhom = sdt[i:i + 500]
        for r in db.execute(f"""SELECT c.phone, c.name, c.owner_id, u.name AS nv FROM customers c LEFT JOIN users u ON u.id=c.owner_id
                WHERE c.phone IN({','.join('?' * len(nhom))})""", nhom):
            kq[r['phone']] = (f"{r['name']}, " if quyen.co(user, 'xem_het') or r['owner_id'] == user['id'] else 'khách khác, ') + (f"do {r['nv']} phụ trách" if r['nv'] else 'chưa giao ai')
        for r in db.execute(f"SELECT phone FROM chan_so WHERE phone IN({','.join('?' * len(nhom))})", nhom):
            kq.setdefault(r['phone'], 'số này đã từ chối liên hệ')
    return kq


@route('POST', '/api/nhap/xem', quyen='khach_nhap', raw=True)
def xem(x):
    dong, dau = doc_tep(x.raw, chuoi(x.q.get('ten'), 300))
    if len(dong) - dau[1] - 1 > TOI_DA_DONG:
        raise Loi(QUA_DONG)
    return _xem(x.db, x.user, dong, dau)


def _xem(db, user, dong, dau):
    """Từng dòng đã chuẩn hóa kèm kết quả: moi, trung, loi."""
    _, vt, cot = dau
    tieu_de = dong[vt][1]
    # Câu hỏi riêng trong biểu mẫu Facebook: giữ câu trả lời vào ghi chú
    da_dung = {c for ds in cot.values() for c in ds}
    cau_hoi = [(c, v.replace('_', ' ')[:150]) for c, v in sorted(tieu_de.items()) if '?' in v and c not in da_dung]
    kq = []
    for hang, o in dong[vt + 1:]:
        lay = {f: [o[c] for c in ds if c in o] for f, ds in cot.items()}
        if not any(lay.values()):
            continue
        d = {f: (lay.get(f) or [''])[0][:n] for f, n in {**DAI, **DAI_THEM}.items()}
        if lay.get('ho') and bo_dau(tieu_de[cot['name'][0]] if 'name' in cot else 'ten') in ('ten', 'first name', 'name'):
            d['name'] = f"{lay['ho'][0]} {d['name']}".strip()[:DAI['name']]
        so = list(dict.fromkeys(p for v in lay.get('phone', []) for p in cac_sdt(v)))
        ghi = lay.get('note', []) + [f'{h} {o[c]}' for c, h in cau_hoi if c in o]
        d['o'] = {}
        for t in ho_so.NHAP:
            s = (lay.get('o_' + t['khoa']) or [''])[0]
            v, het = ho_so.tu_tep(t, s) if s else (None, True)
            if v is not None:
                d['o'][t['khoa']] = v
            if not het:  # chữ không khớp lựa chọn nào thì giữ vào ghi chú, không để mất
                ghi.append(f"{t['ten']}: {s}")
        if so[1:]:
            ghi.append('Số khác: ' + ', '.join(so[1:]))
        d['delivered'] = doc_ngay_o(d['delivered'])
        d['tu_choi'] = bool(TU_CHOI.search(bo_dau(d['status'])) or bo_dau(d['consent']) in ('khong', 'no', 'tu choi'))
        d.update(hang=hang, note='\n'.join(ghi)[:DAI['note']], source=chuan_nguon(d['source']), age=chuan_tuoi(d['age']),
                 xung_ho=XUNG_HO.get(bo_dau(d['xung_ho']), 'Chị'))
        if so:
            d.update(phone=so[0], name=d['name'] or 'Khách ' + so[0][-4:], tt='moi', ly_do='')
        else:
            goc = (lay.get('phone') or [''])[0][:60]
            d.update(phone=goc, tt='loi', ly_do='Số điện thoại chưa đúng' if goc else 'Thiếu số điện thoại')
        kq.append(d)
    if not kq:
        raise Loi('Tệp chỉ có dòng tiêu đề, chưa có khách nào')
    cu, thay = da_co(db, {d['phone'] for d in kq if d['tt'] == 'moi'}, user), {}
    for d in kq:
        if d['tt'] == 'moi':
            p = d['phone']
            if p in cu:
                d.update(tt='trung', ly_do='Đã có: ' + cu[p])
            elif p in thay:
                d.update(tt='trung', ly_do=f'Trùng với dòng {thay[p]} trong tệp')
            else:
                thay[p] = d['hang']
    dem = {'moi': 0, 'trung': 0, 'loi': 0}
    for d in kq:
        dem[d['tt']] += 1
    dung = da_dung | {c for c, _ in cau_hoi}
    return {'cot': [tieu_de[c] for c in sorted(tieu_de)], 'bo_cot': [v for c, v in sorted(tieu_de.items()) if c not in dung], 'dong': kq, 'dem': dem}


@route('POST', '/api/nhap/luu', quyen='khach_nhap')
def luu(x):
    dong, chia = x.body.get('dong'), x.body.get('chia_deu') or []
    if not isinstance(dong, list) or not dong or not all(isinstance(d, dict) for d in dong):
        raise Loi('Chưa có khách nào để nhập')
    if len(dong) > TOI_DA_DONG:
        raise Loi(QUA_DONG)
    if not isinstance(chia, list):
        raise Loi('Chọn nhân viên phụ trách')
    if x.co('khach_giao'):  # để trống = chưa giao cho ai
        chia = list(dict.fromkeys(doc_int(i, 'Nhân viên') for i in chia))
        for i in chia:
            if not one(x.db.execute('SELECT id FROM users WHERE id=? AND active=1', (i,))):
                raise Loi('Nhân viên được chọn không còn làm việc. Hãy chọn lại')
    else:
        chia = [x.user['id']]
    nguon = chuan_nguon(sach(x.body.get('source'), DAI['source']))
    ds = [((cac_sdt(sach(d.get('phone'), 200)) or [''])[0], d) for d in dong]
    co = set(da_co(x.db, {p for p, _ in ds if p}, x.user))
    so, nay = 0, bay_gio()
    moi_ngay = doc_int(x.body.get('moi_ngay'), 'Số khách gọi mỗi ngày', 0, 1000)  # 0 = gọi hết hôm nay
    dem = {i: x.db.execute('SELECT COUNT(*) FROM customers WHERE owner_id=? AND dnc=0 AND trong_kho=0', (i,)).fetchone()[0] for i in chia}
    # Đếm cả khách mới đã xếp từ các lần nhập trước, để nhập nhiều tệp hay nhiều gói vẫn không vượt mức mỗi ngày
    da_xep = {(r['owner_id'], r['due']): r['n'] for r in x.db.execute(
        "SELECT owner_id, due, COUNT(*) n FROM tasks WHERE status='cho' AND title='Gọi lần đầu' AND due>=? GROUP BY owner_id, due", (hom_nay(),))}
    ngay = dict.fromkeys(chia, hom_nay())
    for p, d in ds:
        if not p or p in co:
            continue
        co.add(p)
        c = {f: sach(d.get(f), n) for f, n in DAI.items()}
        c.update(phone=p, name=c['name'] or 'Khách ' + p[-4:], source=chuan_nguon(c['source']) or nguon,
                 xung_ho=XUNG_HO.get(bo_dau(c['xung_ho']), 'Chị'), owner_id=min(chia, key=lambda i: dem[i]) if chia else None,
                 created=nay, updated=nay)
        o = d.get('o') if isinstance(d.get('o'), dict) else {}
        c.update(du_an.luat().kiem_ho_so(x.db, None, ho_so.doc_het({t['khoa']: o[t['khoa']] for t in ho_so.NHAP if t['khoa'] in o})))
        c['id'] = chen(x.db, 'customers', c)
        ai, goi = c['owner_id'], hom_nay()
        if ai:
            dem[ai] += 1
            if moi_ngay and not _khong_goi(d):
                while da_xep.get((ai, ngay[ai]), 0) >= moi_ngay:
                    ngay[ai] = cong_ngay(ngay[ai], 1)
                goi = ngay[ai]
                da_xep[ai, goi] = da_xep.get((ai, goi), 0) + 1
        _them_khach(x, rules.lay_khach(x.db, c['id']), d, goi)
        so += 1
    if so:
        nhat_ky(x.db, x.user['id'], 'Nhập khách từ tệp', f'{so} khách')
    return {'so': so, 'bo_qua': len(dong) - so}


def _khong_goi(d):
    """Dòng không cần gọi lần đầu: khách từ chối, hoặc đã nhận hàng."""
    return d.get('tu_choi') is True or '' < (doc_ngay_o(d.get('delivered')) or '') <= hom_nay()


def _them_khach(x, c, d, ngay_goi):
    """Việc đầu tiên của khách nhập: khách từ chối thì chặn, khách đã nhận hàng thì vào lịch CSKH, còn lại gọi lần đầu."""
    uid, nhan = x.user['id'], doc_ngay_o(d.get('delivered'))
    if d.get('tu_choi') is True:
        rules.ghi(x.db, c['id'], uid, 'he_thong', 'Nhập từ tệp')
        return rules.chan_lien_he(x.db, c, uid, 'Tệp nhập ghi khách từ chối')
    if not nhan or nhan > hom_nay():
        return rules.khoi_tao_khach(x.db, c, uid, ngay_goi)
    tien = min(int(re.sub(r'\D', '', sach(d.get('tien'), 40).split('.0')[0]) or 0), 10**10)
    oid = chen(x.db, 'orders', dict(customer_id=c['id'], user_id=c['owner_id'], created_by=uid, hang=sach(d.get('mua'), 300), subtotal=tien,
                                    total=tien, receiver=c['name'], phone=c['phone'], address=c['area'] or '(đơn cũ)', pay='COD', eta=nhan,
                                    note=sach(d.get('mua'), 300) or 'Đơn cũ nhập từ tệp', status='Giao thành công', created=nhan + 'T00:00:00',
                                    delivered=nhan, paid_at=nhan, closed_at=nhan, cu=1))
    rules.ghi(x.db, c['id'], uid, 'he_thong', f'Nhập từ tệp, khách đã mua (đơn cũ #{oid})')
    rules._dat(x.db, c, rules.tt_tu_don(x.db, c['id']), uid)
    rules.lich_cskh(x.db, c, oid, nhan)


# ---------- Google Sheet ----------
def _sheet_doc(nguon):
    if not isinstance(nguon, dict):
        dong, dau = doc_tep(nguon, 'sheet.xlsx', TOI_DA_DONG_SHEET)
    else:
        for b in nguon.values():
            dong = [(i, o) for i, d in enumerate(b[:TOI_DA_DONG_SHEET + SO_DONG_DO + 1], 1) if (o := {c: s for c, v in enumerate(d[:TOI_DA_COT]) if (s := sach(v))})]
            dau = tim_tieu_de(dong)
            if dau[0]:
                break
        else:
            raise Loi('Không tìm thấy cột số điện thoại. Hãy đặt tên cột là "SĐT" ở một trong 10 dòng đầu của Sheet')
    if len(dong) - dau[1] - 1 > TOI_DA_DONG_SHEET:
        raise Loi(f'Sheet có hơn {TOI_DA_DONG_SHEET:,} dòng. Hãy tách bớt sang Sheet khác'.replace(',', '.'))
    return dong, dau


def _dau_so(p):
    return hashlib.sha1(p.encode()).hexdigest()[:12]


def _sheet_loc(db, user, dl, k):
    """Như xem trước tệp, thêm: số lần trước đã nạp mà nay không còn là có người đã xóa, không tạo lại."""
    kq, thay = _xem(db, user, *dl), set((k.get('the') or {}).get('da_thay', ()))
    for d in kq['dong']:
        if thay and d['tt'] == 'moi' and _dau_so(d['phone']) in thay:
            d.update(tt='trung', ly_do='Đã xóa trong CRM')
            kq['dem']['moi'] -= 1
            kq['dem']['trung'] += 1
    kq['muc'] = [dict(ten='Khách hàng', moi=kq['dem']['moi'], doi=0, giu=kq['dem']['trung'], bo=kq['dem']['loi'],
                      canh_bao=[f"{kq['dem']['loi']} dòng thiếu hoặc sai số điện thoại"] if kq['dem']['loi'] else [])]
    return kq


def _sheet_nap(viet, user, dl, k):
    """Chỉ thêm khách mới, khách đã có thì giữ nguyên. k['tuy'] = {chia_deu, moi_ngay, source} chọn lúc nối."""
    with core.doc() as db:
        kq = _sheet_loc(db, user, dl, k)
    moi, tuy, so = [d for d in kq['dong'] if d['tt'] == 'moi'], k.get('tuy') or {}, 0
    for i in range(0, len(moi), 200):
        with viet() as db:
            so += luu(Ctx(db, user, {**{c: tuy.get(c) for c in ('chia_deu', 'moi_ngay', 'source')}, 'dong': moi[i:i + 200]}, {}, b'', ''))['so']
    kq['muc'][0]['moi'] = so
    thay = {_dau_so(d['phone']) for d in kq['dong'] if d['tt'] != 'loi'}
    return kq['muc'], {'da_thay': sorted(thay | set((k.get('the') or {}).get('da_thay', ())))}


google_sheet.dang_ky('khach', 'khach_nhap', _sheet_doc, _sheet_loc, _sheet_nap, quyen_lich='khach_giao')


# ---------- Xuất ----------
XUAT = [('id', 'Mã'), ('xung_ho', 'Xưng hô'), ('name', 'Họ tên'), ('phone', 'SĐT'), ('area', 'Khu vực'), ('age', 'Tuổi'),
        ('source', 'Nguồn'), ('campaign', 'Chiến dịch'), ('ad_content', 'Nội dung quảng cáo'), ('status', 'Trạng thái'),
        ('nv', 'Người phụ trách'), *((t['khoa'], t['ten']) for t in ho_so.HIEN), ('wish', 'Mong muốn'),
        ('current_product', 'Đang dùng'), ('budget', 'Ngân sách'), ('solution', 'Giải pháp tư vấn'),
        ('concern', 'Băn khoăn'), ('lost_reason', 'Lý do chưa mua'), ('consent', 'Đồng ý CSKH'),
        ('consent_channel', 'Kênh CSKH'), ('consent_time', 'Giờ liên hệ'), ('runout', 'Dự kiến hết sản phẩm'),
        ('so_don', 'Số đơn đã nhận'), ('nhan', 'Ngày nhận hàng'), ('gioi_thieu', 'Người giới thiệu'), ('note', 'Ghi chú'), ('created', 'Ngày tạo'), ('updated', 'Cập nhật')]


def bang_xlsx(dong):
    """Tệp .xlsx một trang tính, mọi ô là chữ: không mất số 0 đầu SĐT, không chạy công thức."""
    xau = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]')  # ký tự Excel không đọc được

    def chu(v):
        v = str(v if v is not None else '')
        v = v if len(v) <= 32000 else xau.sub('', v)[:32000]
        return v.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    # Lọc ký tự xấu một lượt trên cả trang tính: nhanh hơn nhiều so với từng ô
    sheet = xau.sub('', ''.join('<row>' + ''.join(f'<c t="inlineStr"><is><t xml:space="preserve">{chu(v)}</t></is></c>' for v in r) + '</row>' for r in dong))
    g, m = 'http://schemas.openxmlformats.org/', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f = io.BytesIO()
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', f'{m}<Types xmlns="{g}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels', f'{m}<Relationships xmlns="{g}package/2006/relationships"><Relationship Id="r1" Type="{g}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', f'{m}<workbook xmlns="{g}spreadsheetml/2006/main" xmlns:r="{g}officeDocument/2006/relationships"><sheets><sheet name="Khach hang" sheetId="1" r:id="r1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', f'{m}<Relationships xmlns="{g}package/2006/relationships"><Relationship Id="r1" Type="{g}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml', f'{m}<worksheet xmlns="{g}spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" state="frozen"/></sheetView></sheetViews><sheetData>{sheet}</sheetData></worksheet>')
    return f.getvalue()


@route('GET', '/api/nhap/mau', quyen='khach_nhap')
def tep_mau(x):
    """Tệp trống có sẵn tên cột để điền."""
    cot = ['Họ tên', 'Số điện thoại', 'Xưng hô', 'Khu vực', 'Tuổi', 'Nguồn', 'Chiến dịch', 'Nội dung quảng cáo',
           *(t['ten'] for t in ho_so.NHAP), 'Ghi chú', 'Trạng thái', 'Ngày nhận hàng', 'Sản phẩm đã mua', 'Tổng tiền']
    return Tep('mau-nhap-khach.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', bang_xlsx([cot]))


@route('GET', '/api/xuat/khach', quyen='khach_xuat')
def xuat(x):
    dk, ts, tt = loc_khach(x, 'kho' not in x.q)  # không gửi bộ lọc thì xuất hết, gồm cả khách cũ chưa chăm
    dong = [[t for _, t in XUAT]]
    for r in x.db.execute(f"""SELECT c.*, u.name AS nv, (SELECT COUNT(*) FROM orders o WHERE o.customer_id=c.id
            AND o.status='Giao thành công' AND o.loai='Bán') AS so_don, (SELECT MAX(delivered) FROM orders o WHERE o.customer_id=c.id
            AND o.status='Giao thành công') AS nhan FROM customers c LEFT JOIN users u ON u.id=c.owner_id
            WHERE {dk}{_trong_tt(tt)} ORDER BY c.id""", [*ts, *(tt or [])]):
        d = dict(r)
        d.update((t['khoa'], ho_so.chu(t, d[t['khoa']])) for t in ho_so.HIEN)
        d['created'], d['updated'] = d['created'].replace('T', ' '), d['updated'].replace('T', ' ')
        dong.append([d[k] for k, _ in XUAT])
    nhat_ky(x.db, x.user['id'], 'Xuất danh sách khách', f'{len(dong) - 1} khách')
    return Tep(f'khach-{du_an.MA}-{hom_nay()}.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', bang_xlsx(dong))
