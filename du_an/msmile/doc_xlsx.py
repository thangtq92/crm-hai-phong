"""Đọc tệp .xlsx lớn bằng thư viện chuẩn. Dùng: with So(bytes hoặc đường dẫn) as s: s.ten_tab; for dong in s.dong('Tab'): ..."""
import datetime as dt
import io
import re
import struct
import zipfile
import zlib
from xml.etree.ElementTree import ParseError, iterparse

from crm.core import Loi, bo_dau

M = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
TOI_DA_GIAI_NEN = 600_000_000
HONG = (zipfile.BadZipFile, ParseError, zlib.error, struct.error, KeyError, IndexError, ValueError, EOFError, NotImplementedError, RuntimeError)  # tệp cụt, mất phần, hỏng phần nén
CHU_HONG = 'Không đọc được tệp Excel này. Hãy mở bằng Excel, lưu lại dạng .xlsx rồi thử lại'
SO_LON = 10**15  # quá mức này là dán nhầm, và SQLite không chứa nổi


def _cot(ref):
    n = 0
    for ch in ref:
        if not ch.isalpha():
            break
        n = n * 26 + ord(ch) - 64
    return n - 1


class So:
    def __init__(self, nguon):
        try:
            self.z = zipfile.ZipFile(io.BytesIO(nguon) if isinstance(nguon, (bytes, bytearray)) else nguon)
            if sum(i.file_size for i in self.z.infolist()) > TOI_DA_GIAI_NEN:
                raise Loi('Tệp quá lớn sau khi mở ra')
            lk = {}
            for _, e in iterparse(self.z.open('xl/_rels/workbook.xml.rels')):
                if e.tag.endswith('Relationship'):
                    lk[e.get('Id')] = e.get('Target')
            self._tep = {}
            for _, e in iterparse(self.z.open('xl/workbook.xml')):
                if e.tag == M + 'sheet':
                    t = lk.get(e.get(R + 'id'), '')
                    self._tep[e.get('name')] = t.lstrip('/') if t.startswith('/') else 'xl/' + t
            self._chu = None
        except (zipfile.BadZipFile, KeyError, ParseError):
            raise Loi('Tệp không phải Excel (.xlsx) hoặc đã hỏng')

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.z.close()

    @property
    def ten_tab(self):
        return list(self._tep)

    def tim_tab(self, *ten):
        """Tên tab thật khớp một trong các tên đưa vào (không phân biệt hoa, dấu, khoảng trắng thừa). Không có thì None."""
        for t in ten:
            for that in self._tep:
                if bo_dau(that) == bo_dau(t):
                    return that
        return None

    def _chuoi(self):
        if self._chu is None:
            self._chu = []
            if 'xl/sharedStrings.xml' in self.z.namelist():
                for _, e in iterparse(self.z.open('xl/sharedStrings.xml')):
                    if e.tag == M + 'si':
                        self._chu.append(''.join(t.text or '' for t in self._t(e)))
                        e.clear()
        return self._chu

    @staticmethod
    def _t(e):
        """Các đoạn chữ, bỏ phần chú âm (rPh)."""
        for c in e:
            if c.tag == M + 't':
                yield c
            elif c.tag == M + 'r':
                yield from c.findall(M + 't')

    def dong(self, tab):
        """Sinh từng dòng = list[str]; ô trống = ''. Số giữ nguyên dạng '1161000' hoặc '45972.5' (ngày = số thứ tự Excel, dùng ngay())."""
        chu, truoc = self._chuoi(), 0
        for _, e in iterparse(self.z.open(self._tep[tab])):
            if e.tag != M + 'row':
                continue
            so, d = int(e.get('r') or truoc + 1), []
            while truoc + 1 < so and so - truoc < 5000:  # giữ đúng số dòng
                truoc += 1
                yield []
            truoc = so
            for c in e.findall(M + 'c'):
                i = _cot(c.get('r') or '') if c.get('r') else len(d)
                if i > 400:
                    break
                k, v = c.get('t'), c.find(M + 'v')
                if k == 's':
                    s = chu[int(v.text)] if v is not None and v.text else ''
                elif k == 'inlineStr':
                    h = c.find(M + 'is')
                    s = ''.join(t.text or '' for t in self._t(h)) if h is not None else ''
                elif k == 'e':
                    s = ''
                else:
                    s = (v.text or '') if v is not None else ''
                    if k in (None, 'n') and s:
                        s = so_gon(s)
                d += [''] * (i - len(d))
                d.append(s.strip())
            e.clear()
            yield d

    def bang(self, tab, *can):
        """Sinh dict {tiêu đề: giá trị} kèm '_dong' (số dòng). Tự tìm dòng tiêu đề trong 15 dòng đầu: dòng có đủ các cột `can`."""
        dau, can = None, [bo_dau(c) for c in can]
        for i, d in enumerate(self.dong(tab), 1):
            if dau is None:
                ten = [bo_dau(c) for c in d]
                if can and all(c in ten for c in can):
                    dau = [' '.join(c.split()) for c in d]
                elif i > 15:
                    raise Loi(f'Tab "{tab}" không có dòng tiêu đề như mong đợi')
                continue
            if any(d):
                yield {**{t: (d[j] if j < len(d) else '') for j, t in enumerate(dau) if t}, '_dong': i}
        if dau is None:
            raise Loi(f'Tab "{tab}" không có dòng tiêu đề như mong đợi')


class SoBang(So):
    """Các tab đã có sẵn dạng {tên: [dòng]} (Apps Script gửi về), dùng y như So."""
    def __init__(self, tab):
        self._tep = tab

    def __exit__(self, *a):
        pass

    def dong(self, tab):
        for d in self._tep[tab]:
            yield [str(o).strip() for o in d]


def mo(nguon):
    return SoBang(nguon) if isinstance(nguon, dict) else So(nguon)


def so_gon(s):
    """'1.161E6' -> '1161000'; '45972.0' -> '45972'."""
    try:
        f = float(s)
        return str(int(f)) if f == int(f) and abs(f) < 1e15 else repr(f)
    except (ValueError, OverflowError):
        return s


def so(v):
    """Tiền, số: '1.161.000' / '1161000' / '1.161.000 đ' / '12,5' -> số. Trống hoặc chữ -> 0. Số lớn vô lý thì báo Loi."""
    s = re.sub(r'[^\d.,\-]', '', str(v or ''))
    if re.fullmatch(r'-?\d{1,3}([.,]\d{3})+', s):
        s = re.sub(r'[.,]', '', s)
    else:
        s = s.replace('.', '').replace(',', '.') if ',' in s else s
    try:
        f = float(s)
    except ValueError:
        return 0
    if abs(f) >= SO_LON:
        raise Loi(f'Có ô số quá lớn: {s[:20]}{"…" if len(s) > 20 else ""}. Kiểm tra lại ô này trong tệp')
    return int(f) if f == int(f) else f


def ngay(v):
    """Số thứ tự Excel, 'dd/mm/yyyy[ HH:MM]' hoặc 'yyyy-mm-dd' -> 'YYYY-MM-DD'. Không đọc được -> ''."""
    s = str(v or '').strip()
    try:
        if re.fullmatch(r'\d{5}(\.\d+)?', s):
            return (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(s)))).isoformat()
        m = re.match(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', s)
        if m:
            return dt.date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        return dt.date.fromisoformat(s[:10]).isoformat()
    except ValueError:
        return ''
