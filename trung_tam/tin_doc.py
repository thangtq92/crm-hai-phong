"""Tin tức, phần đọc: RSS thành tin gọn, lọc từ tiêu cực, chọn và xếp tin cho một người. Chỉ tính toán, không đụng mạng hay dữ liệu."""
import datetime as dt
import hashlib
import re
import unicodedata
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from xml.parsers import expat

from .nen import khong_dau

VN = dt.timezone(dt.timedelta(hours=7))
TIEU_DAI, TOM_DAI, MOI_KENH = 200, 1200, 40
UU_TIEN = 12  # giờ: tin thuộc chủ đề người xem đã lưu được xếp như mới hơn chừng này
ATOM = {'summary': 'description', 'published': 'pubdate', 'updated': 'sau', 'date': 'sau', 'id': 'guid'}  # tên thẻ kiểu Atom -> kiểu RSS
TU_SAN = """tử vong, tử nạn, thiệt mạng, qua đời, chết, thương vong, bị thương, nguy kịch, thi thể, nạn nhân, mất tích, đuối nước, tai nạn, va chạm, tông xe, lật xe, cháy, hỏa hoạn, nổ lớn, sập, sạt lở, lũ quét, động đất,
giết, sát hại, án mạng, đâm, hành hung, đánh nhau, bạo lực, bạo hành, xâm hại, hiếp dâm, dâm ô, mại dâm, cướp, trộm, lừa đảo, ma túy, đánh bạc, cờ bạc, hàng giả, buôn lậu, truy nã, bắt giữ, bắt giam, bắt tạm giam, tạm giữ, khởi tố, truy tố, bị can, bị cáo, xét xử, tuyên án, án tù, tử hình,
tham nhũng, hối lộ, nhận hối lộ, bị kỷ luật, sai phạm, bê bối, tố cáo, khủng bố, chiến sự, giao tranh, xung đột, không kích, tấn công, tên lửa, phá sản, vỡ nợ, tự tử, tự sát, ngộ độc, ổ dịch, tang lễ, thảm kịch, thảm họa"""
TU_SAN = [' '.join(t.split()) for t in TU_SAN.split(',')]


# ---------- Đọc RSS ----------
class XmlLa(ValueError):
    """Tệp không phải RSS bình thường: có khai báo thực thể, lồng quá sâu, hoặc hỏng."""


def _soi(d):
    """Đi qua một lượt trước khi dựng cây. Có DOCTYPE là bỏ: RSS không cần, còn thực thể thì dùng để đọc trộm tệp hoặc làm cạn bộ nhớ."""
    p, sau = expat.ParserCreate(), [0]

    def cam(*_):
        raise XmlLa('Có khai báo lạ')

    def mo(*_):
        sau[0] += 1
        if sau[0] > 30:
            raise XmlLa('Lồng quá sâu')

    def dong(*_):
        sau[0] -= 1
    p.StartDoctypeDeclHandler = p.EntityDeclHandler = p.ExternalEntityRefHandler = cam
    p.StartElementHandler, p.EndElementHandler = mo, dong
    p.Parse(d, True)


class _Chu(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chu, self.anh, self.bo = [], '', 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.bo += 1
        elif tag == 'img' and not self.anh:
            self.anh = dict(attrs).get('src') or ''
        self.chu.append(' ')

    def handle_endtag(self, tag):
        self.bo -= tag in ('script', 'style') and self.bo > 0

    def handle_data(self, d):
        if not self.bo:
            self.chu.append(d)


def _sach(s):
    """(chữ trơn, địa chỉ ảnh đầu tiên) từ một đoạn HTML."""
    p = _Chu()
    p.feed((s or '')[:20000])
    p.close()
    chu = re.sub(r'https?://\S+', ' ', ''.join(c for c in ' '.join(''.join(p.chu).split()) if c.isprintable()))
    return unicodedata.normalize('NFC', ' '.join(chu.split())), p.anh


def _cat(s, dai):
    return s if len(s) <= dai else s[:dai - 1].rsplit(' ', 1)[0].rstrip(' ,.;:') + '…'


def _luc(s):
    """Giờ đăng theo giờ Việt Nam, None nếu không đọc được. Không ghi múi giờ thì là giờ Việt Nam."""
    s = re.sub(r'(?:GMT|UTC)?\s*([+-]\d{1,2})$', lambda m: f' {m[1][0]}{int(m[1][1:]):02d}00', (s or '').strip())
    for doc in (parsedate_to_datetime, dt.datetime.fromisoformat, lambda v: dt.datetime.strptime(v, '%m/%d/%Y %I:%M:%S %p')):
        try:
            t = doc(s)
            return (t.astimezone(VN) if t.tzinfo else t).replace(tzinfo=None, microsecond=0)
        except (ValueError, TypeError, IndexError, OverflowError):
            pass
    return None


def doc_rss(d):
    """[{ma, tieu, tom, anh, luc}] từ tệp RSS hoặc Atom. Không giữ đường dẫn bài báo. Tin thiếu tiêu đề hoặc giờ đăng thì bỏ."""
    try:
        _soi(d)
        goc = ET.fromstring(d)
    except (ET.ParseError, expat.ExpatError, ValueError, LookupError) as e:
        raise XmlLa(str(e)) from None
    kq = []
    for m in [m for m in goc.iter() if m.tag.rsplit('}', 1)[-1] in ('item', 'entry')][:MOI_KENH]:
        o, anh = {}, ''
        for c in m:
            ten = c.tag.rsplit('}', 1)[-1].lower()
            ten = ATOM.get(ten, ten)
            if ten in ('title', 'description', 'pubdate', 'sau', 'guid', 'link'):
                o.setdefault(ten, c.text or '')
            elif not anh and (ten == 'thumbnail' or ten in ('enclosure', 'content') and (c.get('type') or c.get('medium') or 'image').startswith('image')):
                anh = c.get('url') or ''
            elif not anh and ten == 'image':
                anh = (c.text or c.findtext('url') or '').strip()
        tieu, (tom, trong) = _sach(o.get('title'))[0], _sach(o.get('description'))
        luc = _luc(o.get('pubdate') or o.get('sau'))
        if tieu and luc:
            khoa = (o.get('guid') or o.get('link') or tieu).strip()
            kq.append({'ma': hashlib.sha256(khoa.encode('utf-8', 'replace')).hexdigest()[:24], 'tieu': _cat(tieu, TIEU_DAI), 'tom': _cat(tom, TOM_DAI), 'anh': re.sub(r'^http://', 'https://', (anh or trong).strip()), 'luc': luc.isoformat()})
    return kq


# ---------- Lọc ----------
def may_loc(tu):
    """Hàm (chữ) -> từ tiêu cực đầu tiên gặp, '' nếu không có. So nguyên từ, có dấu: "chết" không dính "chếch"."""
    if not tu:
        return lambda s: ''
    mau = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(t) for t in sorted({unicodedata.normalize('NFC', t).lower() for t in tu}, key=len, reverse=True)) + r')(?!\w)')

    def loc(s):
        m = mau.search(' '.join(unicodedata.normalize('NFC', s).lower().split()))
        return m[0] if m else ''
    return loc


# ---------- Chọn cho một người ----------
def xep(ds, thich=(), tran=40):
    """Mới trước, nhưng tin thứ hai, thứ ba của cùng báo hoặc cùng chủ đề lùi dần để không báo nào chiếm cả khối. Hai báo đưa cùng một việc thì giữ một tin. thich: các chủ đề được ưu tiên."""
    ds, giu, dem, kq = sorted(ds, key=lambda t: t['luc'], reverse=True), [], {}, []
    if not ds:
        return []
    moi = dt.datetime.fromisoformat(ds[0]['luc'])
    for t in ds:
        chu = {w for w in re.findall(r'\w+', khong_dau(t['tieu'])) if len(w) > 1}
        if any(len(chu & c) >= .6 * len(chu | c) for c in giu):
            continue
        giu.append(chu)
        b, c = dem.get(('b', t['bao']), 0), dem.get(('c', t['chu_de']), 0)
        dem['b', t['bao']], dem['c', t['chu_de']] = b + 1, c + 1
        kq.append(((moi - dt.datetime.fromisoformat(t['luc'])).total_seconds() / 3600 + 1.5 * b + .5 * c - UU_TIEN * (t['chu_de'] in thich), len(kq), t))
    return [t for _, _, t in sorted(kq, key=lambda k: k[:2])[:tran]]
