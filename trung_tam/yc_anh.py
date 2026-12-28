"""Ảnh của Sổ yêu cầu: lấy ảnh trong tài liệu Google theo đúng câu yêu cầu, và ảnh người giao việc tự thêm vào từng mục.

Chữ vẫn đọc từ bản .txt như cũ (mã YC tính từ chữ nên không đổi), ảnh đọc từ bản .docx rồi ghép vào mục có câu đứng cạnh nó. Tệp .docx nặng nên tải ở luồng nền, ghi ra đĩa, xong là xóa.
Ảnh có thể có tên, số điện thoại khách nên chỉ người trong so_yeu_cau.NGUOI_XEM xem được, và không bao giờ vào kho mã."""
import bisect
import hashlib
import json
import logging
import os
import re
import tempfile
import threading
import zipfile
from xml.etree import ElementTree as ET

from . import anh as kho
from . import chan_don, nen, so_yeu_cau as S
from . import trao_doi_anh as A
from .nen import Loi, bay_gio, ghi, nhat_ky, one, route, rows, so_nguyen

THU_MUC = os.path.join(kho.THU_MUC, 'yeu-cau')  # nằm trong kho ảnh nên bản sao lưu tự có
KIEU_DOCX = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
TEP, XML, ANH = 80_000_000, 5_000_000, 8_000_000  # mức lớn nhất của tệp .docx, của phần chữ, của một ảnh gốc
MOI_MUC = 10  # ảnh mỗi mục
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
BLIP = '{http://schemas.openxmlformats.org/drawingml/2006/main}blip'
EMBED = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed'
_khoa, _tt = threading.Lock(), {'dang': False, 'loi': ''}


def khoi_tao():
    # goc: dấu của ảnh gốc, để lần lấy sau nhận ra ảnh đã có dù ảnh đang giữ là bản nén. an=1: người duyệt đã bỏ, lần sau không lấy lại
    nen.db().executescript("""
CREATE TABLE IF NOT EXISTS yc_anh(
  id INTEGER PRIMARY KEY, khoa TEXT NOT NULL, goc TEXT NOT NULL, ma TEXT NOT NULL, rong INTEGER NOT NULL, cao INTEGER NOT NULL, tu TEXT NOT NULL,
  luc TEXT NOT NULL, an INTEGER NOT NULL DEFAULT 0, UNIQUE(khoa, goc));
CREATE INDEX IF NOT EXISTS yc_anh_ma ON yc_anh(ma);""")


# ---------- Đọc tài liệu ----------
def _sach(dong):
    """Chữ của một dòng để so hai bản xuất: bỏ số thứ tự, dấu đầu dòng, dấu câu, hoa thường."""
    return re.sub(r'\W+', ' ', re.sub(r'^\s*(?:\d+\.|[*•-])\s*', '', dong).lower()).strip()


class _CoKhai(ET.TreeBuilder):
    def doctype(self, *a):
        raise Loi('Tài liệu có phần khai báo lạ nên CRM không đọc ảnh')


def neo(xml):
    """[(mã ảnh trong tệp, dòng chữ của câu yêu cầu)]. Người viết đặt ảnh trước câu yêu cầu, nên ảnh thuộc dòng chữ kế tiếp.
    Ảnh đứng ngay sau chữ trong cùng dòng, hoặc kế tiếp là "Đã hoàn thành" hay hết bài, thì thuộc dòng chữ đứng trước."""
    from .yc_duyet import XONG
    dong, dau = [['', []]], ET.fromstring(xml, parser=ET.XMLParser(target=_CoKhai()))
    for e in dau.iter():
        if e.tag in (W + 'p', W + 'br', W + 'cr'):
            dong.append(['', []])
        elif e.tag == W + 't':
            dong[-1][0] += e.text or ''
        elif e.tag == BLIP and e.get(EMBED):
            dong[-1][1].append((e.get(EMBED), bool(_sach(dong[-1][0]))))
    kq, truoc, cho = [], '', []
    for chu, ds in dong:
        co, xong = bool(_sach(chu)), bool(XONG.match(chu))
        if co and cho:
            kq += [(a, truoc if xong else chu) for a in cho]
            cho = []
        kq += [(a, chu) for a, sau_chu in ds if sau_chu or co]
        cho += [a for a, sau_chu in ds if not (sau_chu or co)]
        truoc = chu if co and not xong else truoc
    return kq + [(a, truoc) for a in cho]


def ghep(xml, khoi):
    """{khóa của mục: [mã ảnh]}. khoi: các mục chưa làm mà yc_duyet.tach trả về. Ảnh của việc đã xong không khớp mục nào nên tự bỏ."""
    from .yc_duyet import _dau
    cho, kq, tu = {}, {}, 0  # cho: {dòng chữ: [thứ tự mục có dòng đó]}
    for i, t in enumerate(khoi):
        for s in {_sach(d) for d in t.split('\n')} - {''}:
            cho.setdefault(s, []).append(i)
    for a, chu in neo(xml):
        if ds := cho.get(_sach(chu)):
            tu = ds[bisect.bisect_left(ds, tu) % len(ds)]  # hai mục trùng một dòng thì lấy mục từ chỗ vừa khớp trở đi
            muc = kq.setdefault(_dau(khoi[tu]), [])
            if a not in muc:
                muc.append(a)
    return {k: v[:MOI_MUC] for k, v in kq.items()}


def _doc_phan(z, ten, tran):
    if z.getinfo(ten).file_size > tran:
        return None
    with z.open(ten) as f:
        d = f.read(tran + 1)
    return d if len(d) <= tran else None


def _duong_anh(z):
    """{mã ảnh: đường dẫn trong tệp}."""
    r = ET.fromstring(_doc_phan(z, 'word/_rels/document.xml.rels', XML) or b'<a/>', parser=ET.XMLParser(target=_CoKhai()))
    return {e.get('Id'): 'word/' + e.get('Target', '') for e in r if e.get('Target', '').startswith('media/')}


def lay(khoi, duoc):
    """Tải .docx, ghép ảnh vào các mục có khóa nằm trong duoc. Trả số ảnh mới."""
    from . import yc_duyet as Y
    os.makedirs(THU_MUC, exist_ok=True)
    with tempfile.TemporaryFile(dir=THU_MUC) as f:  # cạnh kho ảnh, không vào /tmp: trên máy chủ /tmp có thể nằm trong RAM
        Y.lay_tep('docx', KIEU_DOCX, TEP, 120, f.write)
        try:
            with zipfile.ZipFile(f) as z:
                xml = _doc_phan(z, 'word/document.xml', XML)
                if xml is None:
                    raise Loi('Tài liệu quá dài nên CRM không đọc ảnh')
                duong = _duong_anh(z)
                co = ghep(xml, khoi)
                return sum(_ghi_muc(z, duong, k, co.get(k, [])) for k in duoc)  # mục hết ảnh trong tài liệu cũng phải xét, để bỏ ảnh cũ
        except (zipfile.BadZipFile, KeyError, ET.ParseError, EOFError, NotImplementedError, OSError) as e:
            raise Loi('Không đọc được ảnh trong tài liệu. Lát nữa bấm Tổng hợp yêu cầu lần nữa') from e


def _ghi_muc(z, duong, khoa, ds):
    """Đưa ảnh của một mục về đúng như tài liệu. Ảnh tự thêm tay và ảnh đã bỏ thì giữ nguyên."""
    co, goc, moi = {r['goc'] for r in rows(nen.db().execute('SELECT goc FROM yc_anh WHERE khoa=?', (khoa,)))}, [], []
    for a in ds:
        try:
            d = _doc_phan(z, duong[a], ANH)
        except KeyError:
            continue
        if not d or not kho._m.loai(d) or not chan_don.anh_an_toan(d):
            continue
        dau = hashlib.sha256(d).hexdigest()[:24]
        goc.append(dau)
        if dau not in co and dau not in [m[0] for m in moi]:
            moi.append((dau, A._kho.ghi_anh(THU_MUC, d, ai='tai-lieu', muc=500, nang=ANH), *chan_don.kich_thuoc(d)))
    with ghi() as c:
        c.execute("DELETE FROM yc_anh WHERE khoa=? AND tu='doc' AND an=0 AND goc NOT IN(SELECT value FROM json_each(?))", (khoa, json.dumps(goc)))
        c.executemany("INSERT OR IGNORE INTO yc_anh(khoa,goc,ma,rong,cao,tu,luc) VALUES(?,?,?,?,?,'doc',?)", [(khoa, *m, bay_gio()) for m in moi])
    return len(moi)


def _duoc_lay(khoi):
    """Mục đã quyết giữ nguyên như lúc duyệt nên chỉ lấy ảnh cho mục chờ duyệt và lưu tạm. Riêng lần đầu lấy cho mọi mục, vì lúc duyệt CRM chưa biết lấy ảnh."""
    from .yc_duyet import _dau
    d = nen.db()
    lan_dau = not d.execute("SELECT 1 FROM rieng WHERE khoa='yc_anh'").fetchone()
    co = {r['khoa'] for r in d.execute('SELECT khoa,tt FROM yc_muc') if lan_dau or r['tt'] in ('moi', 'tam')}
    return co & {_dau(t) for t in khoi}


def _chay(khoi, duoc):
    try:
        n = lay(khoi, duoc)
        with ghi() as d:
            d.execute("INSERT OR REPLACE INTO rieng VALUES('yc_anh',?)", (bay_gio(),))
        _tt['loi'] = ''
        logging.info('Sổ yêu cầu: lấy %d ảnh mới từ tài liệu', n)
    except Loi as e:
        _tt['loi'] = str(e)
    except Exception:
        logging.exception('Sổ yêu cầu: lấy ảnh từ tài liệu')
        _tt['loi'] = 'Chưa lấy được ảnh trong tài liệu. Lát nữa thử lại'
    finally:
        _tt['dang'] = False
        _khoa.release()


def chay_nen(khoi):
    """Gọi sau khi đã ghi chữ. Danh sách mục được lấy chốt ngay lúc này: duyệt trong lúc đang tải thì ảnh vẫn về đủ."""
    if _khoa.acquire(blocking=False):
        try:
            _tt.update(dang=True, loi='')
            threading.Thread(target=_chay, args=(khoi, _duoc_lay(khoi)), daemon=True, name='anh-yeu-cau').start()
        except BaseException:
            _tt['dang'] = False
            _khoa.release()
            raise


def tinh_trang():
    return dict(_tt)


# ---------- Đọc, thêm, bỏ ----------
def cua(khoa):
    """{khóa: [{id, ma, r, c, tu, nang}]}. nang: chưa có bản nhỏ, trình duyệt sẽ nén giúp."""
    kq = {}
    for r in nen.db().execute('SELECT id,khoa,ma,rong,cao,tu FROM yc_anh WHERE an=0 AND khoa IN(SELECT value FROM json_each(?)) ORDER BY id', (json.dumps(list(khoa)),)):
        kq.setdefault(r['khoa'], []).append({'id': r['id'], 'ma': r['ma'], 'r': r['rong'], 'c': r['cao'], 'tu': r['tu'], 'nang': int(not os.path.isfile(os.path.join(THU_MUC, r['ma'] + '.nho')))})
    return kq


def cho_so(ds):
    """{mã dòng: [ảnh]} cho thẻ Lịch sử: ảnh thêm thẳng vào dòng và ảnh của các mục YC mà dòng đó làm."""
    yc = {int(m[3:]) for d in ds for m in d.get('duyet', [])}
    ten = {r['id']: r['khoa'] for r in nen.db().execute('SELECT id,khoa FROM yc_muc WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(sorted(yc)),))} if yc else {}
    cac = {d['id']: dict.fromkeys(['so:' + d['id'], *(ten[int(m[3:])] for m in d.get('duyet', []) if int(m[3:]) in ten)]) for d in ds}
    co = cua({k for v in cac.values() for k in v})
    return {i: [a for k in v for a in co.get(k, [])] for i, v in cac.items()}


def bo_theo_muc(d, khoa):
    """Mục bị bỏ khỏi danh sách thì ảnh đi theo. Gọi trong khóa ghi."""
    d.executemany('DELETE FROM yc_anh WHERE khoa=?', [(k,) for k in khoa])


def _khoa_cua(b):
    """Khóa của mục (yc: số) hoặc dòng sổ (so: mã dòng) mà người dùng đang mở."""
    if 'yc' in b:
        r = one(nen.db().execute('SELECT khoa FROM yc_muc WHERE id=?', (so_nguyen(b['yc'], 'Mục'),)))
        if r:
            return r['khoa'], f'YC-{b["yc"]}'
    elif any(d['id'] == b.get('so') for d in S.doc()):
        return 'so:' + b['so'], b['so']
    raise Loi('Không thấy mục này. Tải lại rồi thử lại')


def them(uid, b):
    khoa, ten = _khoa_cua(b)
    ds = A.anh_gui(b.get('anh'), THU_MUC, MOI_MUC, 'mục')
    with ghi() as d:
        co = {r['goc'] for r in d.execute('SELECT goc FROM yc_anh WHERE khoa=? AND an=0', (khoa,))}
        if len(co | {a[0] for a in ds}) > MOI_MUC:
            raise Loi(f'Mỗi mục tối đa {MOI_MUC} ảnh')
        d.executemany("INSERT INTO yc_anh(khoa,goc,ma,rong,cao,tu,luc) VALUES(?,?,?,?,?,'tay',?) ON CONFLICT(khoa,goc) DO UPDATE SET an=0", [(khoa, a[0], *a, bay_gio()) for a in ds])
        nhat_ky(uid, 'Sổ yêu cầu', f'Thêm {len(ds)} ảnh vào {ten}')
    return {'so': len(ds)}


def bo(uid, i):
    with ghi() as d:
        r = one(d.execute('SELECT khoa,tu FROM yc_anh WHERE id=? AND an=0', (so_nguyen(i, 'Ảnh'),)))
        if not r:
            raise Loi('Ảnh này đã bỏ rồi')
        d.execute('UPDATE yc_anh SET an=1 WHERE id=?' if r['tu'] == 'doc' else 'DELETE FROM yc_anh WHERE id=?', (i,))
        nhat_ky(uid, 'Sổ yêu cầu', 'Bỏ một ảnh khỏi yêu cầu')
    return {'so': 1}


def _thay(i, ma):
    """Ảnh lấy từ tài liệu còn nguyên cỡ: đổi sang bản trình duyệt vừa nén. Chữ trong ảnh vẫn đọc rõ (nenAnh ở core.js)."""
    with open(os.path.join(THU_MUC, ma), 'rb') as f:
        k = chan_don.kich_thuoc(f.read(262144))
    with ghi() as d:
        r = one(d.execute("SELECT rong,cao FROM yc_anh WHERE id=? AND tu='doc' AND an=0", (i,)))
        if not r or not k or abs(k[0] / k[1] - r['rong'] / r['cao']) > .05:
            raise Loi('Bản nén không khớp ảnh gốc')
        d.execute('UPDATE yc_anh SET ma=?,rong=?,cao=? WHERE id=?', (ma, *k, i))


def _co(ma):
    return nen.db().execute('SELECT 1 FROM yc_anh WHERE ma=? AND an=0 LIMIT 1', (ma,)).fetchone()


def don():
    """Ảnh không mục nào giữ (đã thay bằng bản nén, tải lên rồi bỏ), cũ hơn một ngày thì xóa."""
    return A.don(THU_MUC, lambda: {r[0] for r in nen.db().execute('SELECT DISTINCT ma FROM yc_anh WHERE an=0')})


# ---------- Đường gọi ----------
def _quyen(x):
    if not S.duoc_xem(x.user):
        raise Loi('Màn này chỉ dành cho người giao việc cho Claude', 403)


@route('GET', '/tt/api/so-yeu-cau/anh', vai=('chu',))
def xem(x):
    """?ma=&nho=1&tai=1: tệp ảnh."""
    _quyen(x)
    if not _co(x.q.get('ma') or ''):
        raise Loi('Không có ảnh', 404)
    return A.dua(x, THU_MUC, x.q['ma'])


@route('POST', '/tt/api/so-yeu-cau/anh', vai=('chu',), raw=1_500_000)
def tai_anh(x):
    """Tải một ảnh lên, trả {ma}. ?nho=<mã>: bản nhỏ của ảnh đó. ?thay=<id>: bản nén của ảnh lấy từ tài liệu."""
    _quyen(x)
    thay = so_nguyen(x.q['thay'], 'Ảnh') if x.q.get('thay') else 0
    ma = A.nhan(x, THU_MUC)
    if thay:
        _thay(thay, ma)
    return {'ma': ma}


@route('POST', '/tt/api/so-yeu-cau/anh/sua', vai=('chu',))
def sua(x):
    """{viec:'them', yc: số | so: mã dòng, anh:[[mã, rộng, cao]]} hoặc {viec:'bo', id} -> {so}."""
    _quyen(x)
    if x.body.get('viec') == 'bo':
        return bo(x.user['id'], x.body.get('id'))
    if x.body.get('viec') != 'them' or not x.body.get('anh'):
        raise Loi('Việc cần làm chưa đúng')
    return them(x.user['id'], x.body)
