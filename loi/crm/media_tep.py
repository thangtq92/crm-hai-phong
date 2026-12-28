"""Phòng Media: đọc tệp kịch bản (.txt, .srt, .docx) và giữ ảnh nhỏ (khung hình mẫu, ảnh bìa).
Ảnh nằm ở thư mục riêng, không chung với avatar: chỉ người mở được màn Phòng Media đọc được. Tệp kịch bản đọc xong là bỏ, không lưu."""
import base64
import binascii
import io
import os
import re
import zipfile
import zlib
from xml.etree import ElementTree as ET

from . import core, doc_xlsx, kho_anh
from .core import Loi

_kho = kho_anh.Kho(Loi)
CHU_TOI_DA = 30000  # chữ một kịch bản
TEP_TOI_DA = 2_000_000  # byte một tệp kịch bản
XML_TOI_DA = 8 * 1024 * 1024  # phần chữ của tệp Word sau giải nén
ANH_MAU, SO_ANH, ANH_BIA = 500_000, 12, 400_000  # tổng byte khung hình một mẫu; số khung; byte một ảnh bìa
MOI_NGAY = 600  # ảnh mới một người gửi mỗi ngày
HONG = 'Không đọc được tệp Word này. Hãy mở bằng Word, lưu lại dạng .docx, hoặc chép chữ rồi dán vào ô'
_GIO = r'(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})'
_MOC = re.compile(rf'{_GIO}\s*-->\s*{_GIO}')


def thu_muc():
    return os.path.join(os.path.dirname(core.DB_PATH), 'anh', 'media')  # nằm trong anh/ để sao lưu ảnh có sẵn tự gom; /api/anh không đọc được vào thư mục con


def ghi_anh(d, ai, nang=ANH_BIA):
    return _kho.ghi_anh(thu_muc(), d, ai=f'media:{ai}', muc=MOI_NGAY, nang=nang)


def doc_anh(ma):
    return _kho.doc_anh(thu_muc(), ma)


def giai_ma(v, ten='Ảnh'):
    """Ảnh gửi kèm JSON dạng base64 (có hoặc không có đầu data:). Trả bytes đã kiểm đúng là ảnh."""
    if not isinstance(v, str):
        raise Loi(f'{ten} chưa đúng')
    try:
        d = base64.b64decode(v.split(',', 1)[1] if v.startswith('data:') and ',' in v[:60] else v, validate=True)
    except (binascii.Error, ValueError):
        raise Loi(f'{ten} chưa đúng, chọn lại ảnh') from None
    if not kho_anh.loai(d):
        raise Loi('Chỉ nhận ảnh JPG, PNG hoặc WebP')
    return d


def bo_khung(ds, ai):
    """[{giay, anh}] -> [{giay, ma}]. Kiểm hết rồi mới ghi, để không lưu dở nửa bộ."""
    if not isinstance(ds, list) or len(ds) > SO_ANH:
        raise Loi(f'Mỗi mẫu giữ tối đa {SO_ANH} khung hình')
    anh = []
    for k in ds:
        if not isinstance(k, dict):
            raise Loi('Khung hình chưa đúng')
        t = k.get('giay')
        if isinstance(t, bool) or not isinstance(t, (int, float)) or not 0 <= t <= 36000:
            raise Loi('Mốc giây của khung hình chưa đúng')
        anh.append((round(float(t), 2), giai_ma(k.get('anh'), 'Khung hình')))
    if sum(len(d) for _, d in anh) > ANH_MAU:
        raise Loi(f'Khung hình nặng quá, tổng tối đa {ANH_MAU // 1000} KB. Tải lại trang rồi soi lại video')
    return [{'giay': t, 'ma': ghi_anh(d, ai, ANH_MAU)} for t, d in anh]


# ---------- Kịch bản ----------
def _giay(g):
    return int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3].ljust(3, '0')) / 1000


def tach(chu):
    """Chữ kịch bản -> [{tu, den, loi}]. Có mốc giờ kiểu .srt thì theo mốc; không thì mỗi dòng một câu, tu và den là None."""
    chu = doc_xlsx.sach(chu, CHU_TOI_DA)
    moc = [(m, _giay(m.groups()[:4]), _giay(m.groups()[4:])) for m in _MOC.finditer(chu)]
    if moc:
        ra = []
        for i, (m, a, b) in enumerate(moc):
            than = chu[m.end():moc[i + 1][0].start() if i + 1 < len(moc) else len(chu)]
            dong = [re.sub(r'<[^>]{1,40}>', '', d).strip() for d in than.splitlines()]
            if i + 1 < len(moc) and dong and re.fullmatch(r'\d+', next((d for d in reversed(dong) if d), '')):
                while dong and not re.fullmatch(r'\d+', dong[-1]):
                    dong.pop()
                dong = dong[:-1]  # số thứ tự của câu sau
            loi = ' '.join(d for d in dong if d)
            if loi and b >= a:
                ra.append({'tu': round(a, 2), 'den': round(b, 2), 'loi': loi[:1000]})
        return ra[:400]
    return [{'tu': None, 'den': None, 'loi': d[:1000]} for d in (x.strip() for x in chu.splitlines()) if d][:400]


def _docx(raw):
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            t = z.getinfo('word/document.xml')
            if t.file_size > XML_TOI_DA:
                raise Loi('Tệp Word này quá lớn. Chép riêng phần lời rồi dán vào ô')
            with z.open(t) as f:
                xml = f.read(XML_TOI_DA + 1)
    except (zipfile.BadZipFile, KeyError, OSError, RuntimeError, NotImplementedError, EOFError, ValueError, zlib.error):
        raise Loi(HONG) from None
    if len(xml) > XML_TOI_DA:  # cỡ khai trong tệp nén có thể nói dối, nên đếm lại phần đã đọc
        raise Loi('Tệp Word này quá lớn. Chép riêng phần lời rồi dán vào ô')
    if b'<!DOCTYPE' in xml[:2000].upper() or b'<!ENTITY' in xml.upper():
        raise Loi(HONG)
    try:
        goc = ET.fromstring(xml)
    except ET.ParseError:
        raise Loi(HONG) from None
    ra = []
    for p in goc.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'):
        s = ''.join((n.text or '') if n.tag.endswith('}t') else '\n' if n.tag.endswith('}br') else ' ' if n.tag.endswith('}tab') else '' for n in p.iter())
        ra.append(s.strip())
    return '\n'.join(s for s in ra if s)


def doc_kich_ban(raw):
    """Chữ trong tệp .txt, .srt hoặc .docx người dùng chọn. Nhìn nội dung, không tin đuôi tệp."""
    if not raw:
        raise Loi('Tệp trống')
    if len(raw) > TEP_TOI_DA:
        raise Loi('Tệp kịch bản tối đa 2 MB')
    if raw[:4] == b'PK\x03\x04':
        chu = _docx(raw)
    elif raw[:4] == b'\xd0\xcf\x11\xe0':
        raise Loi('Đây là tệp .doc đời cũ. Mở bằng Word, chọn Lưu thành .docx rồi thử lại')
    else:
        try:
            chu = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
        except UnicodeDecodeError:
            raise Loi('Không đọc được chữ trong tệp. Lưu lại dạng UTF-8, hoặc chép chữ rồi dán vào ô') from None
        if '\x00' in chu:
            raise Loi('Tệp này không phải tệp chữ. Dùng .txt, .srt hoặc .docx')
    chu = doc_xlsx.sach(chu, CHU_TOI_DA)
    if not tach(chu):  # tệp .srt chỉ có mốc giờ cũng là không có chữ
        raise Loi('Tệp không có chữ nào')
    return chu
