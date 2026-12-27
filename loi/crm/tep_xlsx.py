"""Ghi tệp .xlsx một trang tính: hàng đầu là tên cột (đậm, đứng yên khi cuộn, có nút lọc), tiền và số là số thật, ngày là ngày thật để Excel cộng, xếp, lọc được.

Chữ luôn ghi dạng chữ nên không ô nào chạy thành công thức, số điện thoại không mất số 0 đầu. Ghi từng khúc nên tệp nhiều dòng không chiếm nhiều bộ nhớ."""
import datetime as dt
import io
import math
import re
import zipfile

from .core import Tep

MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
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


def tep(ten, cot, dong, trang='Báo cáo'):
    """ten: tên tệp chưa có đuôi. cot: [(tên cột, dạng)]. dong: dãy các dòng, đọc lần lượt nên đưa generator cũng được."""
    f = io.BytesIO()
    cuoi, n = _cot(len(cot)), 1
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        z.writestr('[Content_Types].xml', f'{_M}<Types xmlns="{_G}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{_VND}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="{_VND}.styles+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="{_VND}.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels', f'{_M}<Relationships xmlns="{_G}package/2006/relationships"><Relationship Id="r1" Type="{_G}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', f'{_M}<workbook xmlns="{_G}spreadsheetml/2006/main" xmlns:r="{_G}officeDocument/2006/relationships"><sheets><sheet name="{_sach(re.sub(r"[][*?/:]", " ", trang)[:31])}" sheetId="1" r:id="r1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', f'{_M}<Relationships xmlns="{_G}package/2006/relationships"><Relationship Id="r1" Type="{_G}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="r2" Type="{_G}officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr('xl/styles.xml', f'{_M}<styleSheet xmlns="{_G}spreadsheetml/2006/main"><numFmts count="3"><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/><numFmt numFmtId="165" formatCode="dd/mm/yyyy hh:mm"/><numFmt numFmtId="166" formatCode="#,##0.##"/></numFmts>'
                   '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FF1B3A6B"/><name val="Calibri"/></font></fonts>'
                   '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFEAF1F9"/></patternFill></fill></fills>'
                   '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>'
                   '<cellXfs count="6"><xf/><xf fontId="1" fillId="2" applyFont="1" applyFill="1"/><xf numFmtId="3" applyNumberFormat="1"/><xf numFmtId="164" applyNumberFormat="1"/><xf numFmtId="165" applyNumberFormat="1"/><xf numFmtId="166" applyNumberFormat="1"/></cellXfs></styleSheet>')
        with z.open('xl/worksheets/sheet1.xml', 'w') as s:
            rong = ''.join(f'<col min="{i}" max="{i}" width="{max(RONG.get(k, 18), min(len(t) + 4, 40))}" customWidth="1"/>' for i, (t, k) in enumerate(cot, 1))
            s.write(f'{_M}<worksheet xmlns="{_G}spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>{rong}</cols><sheetData>'
                    f'<row>{"".join(_chu(t, 1) for t, _ in cot)}</row>'.encode())
            khuc = []
            for d in dong:
                khuc.append('<row>' + ''.join(_o(v, k) for v, (_, k) in zip(d, cot)) + '</row>')
                n += 1
                if len(khuc) >= 500:
                    s.write(''.join(khuc).encode())
                    khuc = []
            s.write((''.join(khuc) + f'</sheetData><autoFilter ref="A1:{cuoi}{n}"/></worksheet>').encode())
    return Tep(ten + '.xlsx', MIME, f.getvalue())


def _cot(n):
    """Số thứ tự cột thành chữ: 1 -> A, 27 -> AA."""
    kq = ''
    while n:
        n, d = divmod(n - 1, 26)
        kq = chr(65 + d) + kq
    return kq
