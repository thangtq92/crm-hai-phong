"""Bộ ghi .xlsx dùng chung: một hay nhiều trang tính, ghi dần từng khúc ra tệp nên nhiều dòng cũng không tốn bộ nhớ.
Chữ luôn ghi dạng chữ nên không ô nào chạy thành công thức, số điện thoại không mất số 0 đầu. Trang quá dài thì tự sang trang kế.
Trung tâm nạp thẳng tệp này (trung_tam/goi_roi_di.py), nên không import gì của lõi."""
import datetime as dt
import itertools
import math
import re
import zipfile

MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
TOI_DA_TRANG = 1_000_000  # dòng dữ liệu mỗi trang; Excel chỉ mở được 1.048.576 dòng
TOI_DA_BYTE = 1_500_000_000  # mỗi trang chưa nén. Trên 2 GB phải dùng zip64, Excel mở ra sẽ đòi sửa tệp
KIEU = {'chu': 0, 'so': 2, 'ngay': 3, 'gio': 4, 'ma': 0}  # dạng cột -> số thứ tự trong cellXfs. 'ma' là số để nhận biết, không chấm ngăn nghìn
RONG = {'so': 14, 'ngay': 12, 'gio': 17, 'ma': 11}
_XAU = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]')  # ký tự Excel không đọc được
_MOC = dt.datetime(1899, 12, 30)
_G, _M = 'http://schemas.openxmlformats.org/', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
_VND = 'application/vnd.openxmlformats-officedocument.spreadsheetml'


def _sach(v):
    return _XAU.sub('', str(v))[:32000].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def _chu(v, kieu=0):
    return f'<c s="{kieu}" t="inlineStr"><is><t xml:space="preserve">{_sach(v)}</t></is></c>'


def _ngay(v):
    """Chữ 'YYYY-MM-DD' hay 'YYYY-MM-DDTHH:MM' thành số ngày của Excel; không đọc được thì None."""
    try:
        d = dt.datetime.fromisoformat(str(v)) - _MOC
    except (ValueError, TypeError):
        return None
    return round(d.days + d.seconds / 86400, 6)


def _o(v, kieu):
    if v is None or v == '':
        return '<c/>'
    if kieu in ('ngay', 'gio'):
        n = _ngay(v)
        return _chu(v) if n is None else f'<c s="{KIEU[kieu]}"><v>{int(n) if kieu == "ngay" else n}</v></c>'
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and abs(v) < 10**15:
        s = KIEU.get(kieu, 0) or (0 if kieu == 'ma' else 2 if float(v).is_integer() else 5)
        return f'<c s="{s if float(v).is_integer() or s != 2 else 5}"><v>{v}</v></c>'
    return _chu(v)


_KIEU_TEP = (f'{_M}<styleSheet xmlns="{_G}spreadsheetml/2006/main"><numFmts count="3"><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/><numFmt numFmtId="165" formatCode="dd/mm/yyyy hh:mm"/><numFmt numFmtId="166" formatCode="#,##0.##"/></numFmts>'
              '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FF1B3A6B"/><name val="Calibri"/></font></fonts>'
              '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFEAF1F9"/></patternFill></fill></fills>'
              '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>'
              '<cellXfs count="6"><xf/><xf fontId="1" fillId="2" applyFont="1" applyFill="1"/><xf numFmtId="3" applyNumberFormat="1"/><xf numFmtId="164" applyNumberFormat="1"/><xf numFmtId="165" applyNumberFormat="1"/><xf numFmtId="166" applyNumberFormat="1"/></cellXfs></styleSheet>')


def _dau(cot):
    rong = ''.join(f'<col min="{i}" max="{i}" width="{max(RONG.get(k, 18), min(len(t) + 4, 40))}" customWidth="1"/>' for i, (t, k) in enumerate(cot, 1))
    return (f'{_M}<worksheet xmlns="{_G}spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>{rong}</cols><sheetData>'
            f'<row>{"".join(_chu(t, 1) for t, _ in cot)}</row>').encode()


def _mot_trang(z, so, cot, dong):
    """Ghi dãy `dong` vào một trang tới khi hết hoặc đầy trang. Trả (số dòng đã ghi, trang đã đầy)."""
    n, khuc, byte, day = 0, [], 0, False
    with z.open(f'xl/worksheets/sheet{so}.xml', 'w') as s:
        s.write(_dau(cot))
        for d in dong:
            khuc.append('<row>' + ''.join(_o(v, k) for v, (_, k) in zip(d, cot)) + '</row>')
            n += 1
            if len(khuc) >= 500:
                byte += s.write(''.join(khuc).encode())
                khuc = []
            if day := n >= TOI_DA_TRANG or byte >= TOI_DA_BYTE:
                break
        s.write((''.join(khuc) + f'</sheetData><autoFilter ref="A1:{_cot(len(cot))}{n + 1}"/></worksheet>').encode())
    return n, day


def _ten_trang(ten, so):
    duoi = f' ({so})' if so > 1 else ''
    return re.sub(r'[][*?/:\\]', ' ', ten)[:31 - len(duoi)] + duoi


def ghi(tep, trang):
    """tep: đường dẫn hoặc tệp đang mở. trang: dãy (tên trang, [(tên cột, dạng)], dãy các dòng), đọc lần lượt nên đưa generator cũng được. Trả {tên trang: số dòng}."""
    ten, dem = [], {}
    with zipfile.ZipFile(tep, 'w', zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for goc, cot, dong in trang:
            dong, dem[goc], lan = iter(dong), 0, 1
            while True:
                n, day = _mot_trang(z, len(ten) + 1, cot, dong)
                ten.append(_ten_trang(goc, lan))
                dem[goc] += n
                if not day or (ke := next(dong, None)) is None:
                    break
                dong, lan = itertools.chain([ke], dong), lan + 1
        so = range(1, len(ten) + 1)
        z.writestr('[Content_Types].xml', f'{_M}<Types xmlns="{_G}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{_VND}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="{_VND}.styles+xml"/>'
                   + ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{_VND}.worksheet+xml"/>' for i in so) + '</Types>')
        z.writestr('_rels/.rels', f'{_M}<Relationships xmlns="{_G}package/2006/relationships"><Relationship Id="r1" Type="{_G}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', f'{_M}<workbook xmlns="{_G}spreadsheetml/2006/main" xmlns:r="{_G}officeDocument/2006/relationships"><sheets>' + ''.join(f'<sheet name="{_sach(t)}" sheetId="{i}" r:id="r{i}"/>' for i, t in zip(so, ten)) + '</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', f'{_M}<Relationships xmlns="{_G}package/2006/relationships">' + ''.join(f'<Relationship Id="r{i}" Type="{_G}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in so)
                   + f'<Relationship Id="rKieu" Type="{_G}officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr('xl/styles.xml', _KIEU_TEP)
    return dem


def _cot(n):
    """Số thứ tự cột thành chữ: 1 -> A, 27 -> AA."""
    kq = ''
    while n:
        n, d = divmod(n - 1, 26)
        kq = chr(65 + d) + kq
    return kq
