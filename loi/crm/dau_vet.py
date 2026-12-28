"""Dấu vết trên tệp Excel tải xuống: ai xuất, lúc nào, bao nhiêu dòng. Đóng ở một chỗ lúc trả tệp, nên báo cáo mới thêm sau này cũng tự có.
Nằm ở một trang tính riêng tên "Nguồn tệp" và trong thông tin tệp (File, Info), không chen vào bảng số nên lọc, cộng, nạp lại đều như cũ.
Trung tâm nạp thẳng tệp này (trung_tam/may_chu.py), nên không import gì của lõi."""
import datetime as dt
import io
import re
import zipfile

XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
_G, _GOI, _M = 'http://schemas.openxmlformats.org/', 'application/vnd.openxmlformats-package.', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
_XAU = re.compile(r'[\x00-\x1f\ufffe\uffff\ud800-\udfff]')


def _sach(v):
    return _XAU.sub('', str(v))[:200].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def _trang(dong):
    o = ''.join('<row>' + ''.join(f'<c t="inlineStr"><is><t>{_sach(v)}</t></is></c>' for v in d) + '</row>' for d in dong)
    return f'{_M}<worksheet xmlns="{_G}spreadsheetml/2006/main"><cols><col min="1" max="1" width="16" customWidth="1"/><col min="2" max="2" width="60" customWidth="1"/></cols><sheetData>{o}</sheetData></worksheet>'


def _them(s, dau, chen):
    """Chèn trước thẻ đóng `dau`. Tệp lạ không có thẻ đó thì báo lỗi để trả tệp gốc."""
    i = s.rindex(dau)
    return s[:i] + chen + s[i:]


def dong(data, ten, noi=''):
    """(tệp đã có dấu vết, số dòng dữ liệu của trang đầu). Tệp không đúng dạng CRM hay làm ra thì trả nguyên."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as vao:
            phan = [(i.filename, vao.read(i)) for i in vao.infolist()]
        so = max(0, next(d for t, d in phan if t.endswith('/sheet1.xml')).count(b'<row') - 1)
        luc = dt.datetime.now()
        nguon = _trang([('Người xuất', ten), ('Lúc', f'{luc:%H:%M ngày %d/%m/%Y}'), *([('Nơi', noi)] if noi else []), ('Số dòng', so), ('Lưu ý', 'Tài liệu nội bộ. Mỗi lần xuất đều được ghi vào nhật ký')])
        sua = {
            '[Content_Types].xml': lambda s: _them(s, '</Types>', f'<Override PartName="/xl/worksheets/nguon-tep.xml" ContentType="{XLSX.removesuffix(".sheet")}.worksheet+xml"/><Override PartName="/docProps/core.xml" ContentType="{_GOI}core-properties+xml"/>'),
            '_rels/.rels': lambda s: _them(s, '</Relationships>', f'<Relationship Id="rNguon" Type="{_G}package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'),
            'xl/_rels/workbook.xml.rels': lambda s: _them(s, '</Relationships>', f'<Relationship Id="rNguon" Type="{_G}officeDocument/2006/relationships/worksheet" Target="worksheets/nguon-tep.xml"/>'),
            'xl/workbook.xml': lambda s: _them(s, '</sheets>', '<sheet name="Nguồn tệp" sheetId="99" r:id="rNguon"/>'),
        }
        if len([t for t, _ in phan if t in sua]) != len(sua) or any(t == 'docProps/core.xml' for t, _ in phan):
            return data, so
        phan = [(t, sua[t](d.decode()).encode() if t in sua else d) for t, d in phan]
    except (zipfile.BadZipFile, ValueError, StopIteration, KeyError):
        return data, 0
    f = io.BytesIO()
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for t, d in phan:
            z.writestr(t, d)
        z.writestr('xl/worksheets/nguon-tep.xml', nguon)
        z.writestr('docProps/core.xml', f'{_M}<cp:coreProperties xmlns:cp="{_G}package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
                   f'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:creator>{_sach(ten)}</dc:creator><dc:description>{_sach(ten)} xuất lúc {luc:%H:%M %d/%m/%Y}</dc:description>'
                   f'<dcterms:created xsi:type="dcterms:W3CDTF">{luc.astimezone(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}</dcterms:created></cp:coreProperties>')
    return f.getvalue(), so
