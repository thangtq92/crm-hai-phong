"""Đọc tệp Excel .xlsx: từng trang tính thành các dòng chữ, có hạn mức để tệp lớn, tệp bẫy không làm hỏng máy chủ.
Lớp trong: màn Nhập khách, lịch nội dung và hồ sơ cùng dùng. Phần ghi .xlsx ở tep_xlsx.py."""
import datetime as dt
import io
import posixpath
import re
import unicodedata
import zipfile
from xml.etree import ElementTree as ET

from .core import Loi

TOI_DA_GIAI_NEN = 25 * 1024 * 1024
TOI_DA_DONG = 5000
TOI_DA_COT = 200
TOI_DA_O = 4000
SO_DONG_DO = 10  # tìm dòng tiêu đề trong từng này dòng đầu
HONG = 'Không đọc được tệp Excel này. Hãy mở bằng Excel, lưu lại dạng .xlsx rồi thử lại'


def sach(v, dai=TOI_DA_O):
    s = unicodedata.normalize('NFC', str(v if v is not None else ''))
    s = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufeff\u200b]', '', s.replace('_x000D_', '')).strip()
    if s[:1] == "'" and s[1:2] in tuple('=+-@'):  # dấu ' do chính phần xuất tệp thêm vào
        s = s[1:]
    return s[:dai]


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
