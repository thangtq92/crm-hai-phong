"""Bản đồ bộ não từng dự án (màn #bo-nao): tri thức đã có, đang đề xuất, còn trống; mỗi mục nối với các mục liên quan.
Nguồn là các trang "Bản đồ bộ não" trên Claude của chủ công ty. Các trang đó để riêng tư nên máy chủ này không tự đọc được:
bấm Cập nhật thì ghi yêu cầu, lịch chạy ở máy có Claude (ban-cat/bo-nao/dong_bo.py) đọc bản mới rồi nạp lên bằng lệnh dưới đây.
  python -m trung_tam.bo_nao xem          in yêu cầu đang chờ và phiên bản từng bản đồ
  python -m trung_tam.bo_nao nap <tệp>    nạp {"ban": [bản đồ, ...]}; danh sách rỗng nghĩa là đã xem, không có gì mới
Nội dung là tri thức nội bộ: Chủ hệ thống xem hết, Giám đốc chỉ xem dự án mình ở; số tiền, số điện thoại, địa chỉ máy bị che trước khi lưu."""
import json
import re
import sys

from . import du_an, nen, tai_khoan
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, route

SCHEMA = """
CREATE TABLE IF NOT EXISTS bo_nao(ma TEXT PRIMARY KEY, ten TEXT NOT NULL, thu_tu INTEGER NOT NULL, ban TEXT NOT NULL, link TEXT NOT NULL, luc TEXT NOT NULL, nd TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS bo_nao_lan(id INTEGER PRIMARY KEY, ma TEXT NOT NULL, luc TEXT NOT NULL, them INTEGER NOT NULL, doi INTEGER NOT NULL, bot INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS bnl_ma ON bo_nao_lan(ma, id);
"""
KHOA_YC, KHOA_XEM = 'bo_nao_yc', 'bo_nao_xem'
VUNG_TOI_DA, MUC_TOI_DA, BAN_TOI_DA, GIU_LAN = 14, 150, 30, 30
TT = ('c', 'd', 't')  # đã có, đề xuất chờ duyệt, chưa chốt hoặc còn trống
_CHE = ((re.compile(r'(?<![\w.])\d[\d.,]*\s*(?:triệu|tỷ(?!\s*lệ)|tỉ|nghìn|ngàn|USD|VNĐ|VND|đồng|đ|tr|k)(?!\w)', re.I), '[số tiền]'),
        (re.compile(r'(?<!\d)(?:\+?84|0)[\s.]?\d(?:[\s.]?\d){8}(?!\d)'), '[số điện thoại]'), (re.compile(r'(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])'), '[địa chỉ máy]'))


# ---------- Làm sạch bản đồ gửi lên ----------
def _chu(v, dai):
    if not isinstance(v, str):
        raise Loi('Bản đồ có ô không phải chữ')
    v = chuoi(v, dai)
    for mau, thay in _CHE:
        v = mau.sub(thay, v)
    return v


def _link(v):
    return v if isinstance(v, str) and len(v) <= 400 and re.fullmatch(r'https://[a-z0-9.-]+\.[a-z]{2,}(?:/[^\s"<>\\]*)?', v) else ''


def _ma(v):
    if not isinstance(v, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,30}', v):
        raise Loi('Bản đồ có mã chưa đúng')
    return v


def _ngay(mo, nay):
    """Ngày gần nhất ghi trong lời mô tả mà đã qua, để xem bộ não lớn dần theo thời gian. Không ghi thì ''."""
    nam, ds = int(nay[:4]), []
    for d, m, y in re.findall(r'(?<![\d/.,])(\d{1,2})/(\d{1,2})(?:/(20\d\d))?(?![\d/%])', mo):
        if 0 < int(d) < 32 and 0 < int(m) < 13:
            ds += [f'{n}-{int(m):02d}-{int(d):02d}' for n in ([int(y)] if y else [nam, nam - 1])][:2]  # không ghi năm thì lấy lần gần nhất đã qua
    return max((d for d in ds if d <= nay), default='')


def lam_sach(b, nay):
    """Bản đồ đã kiểm: chỉ giữ ô biết trước, đúng kiểu, đúng độ dài. Mục nối tới mã không có thì bỏ nối."""
    if not isinstance(b, dict) or not isinstance(b.get('vung'), list) or not 1 <= len(b['vung']) <= VUNG_TOI_DA:
        raise Loi('Bản đồ chưa đúng dạng')
    vung, het = [], set()
    for v in b['vung']:
        if not isinstance(v, dict) or not isinstance(v.get('muc'), list) or not all(isinstance(v.get(k), (int, float)) and 0 <= v[k] <= 1 for k in 'xy'):
            raise Loi('Bản đồ có vùng chưa đúng dạng')
        muc = []
        for m in v['muc']:
            if not isinstance(m, dict) or m.get('tt') not in TT or not isinstance(m.get('noi'), list):
                raise Loi('Bản đồ có mục chưa đúng dạng')
            i, mo = _ma(m.get('id')), _chu(m.get('mo'), 900)
            if i in het:
                raise Loi('Bản đồ có hai mục trùng mã')
            het.add(i)
            muc.append({'id': i, 'tt': m['tt'], 'ten': _chu(m.get('ten'), 160), 'mo': mo, 'noi': [n for n in m['noi'][:12] if isinstance(n, str)], 'link': _link(m.get('link')), 'ngay': _ngay(mo, nay)})
        vung.append({'id': _ma(v.get('id')), 'ten': _chu(v.get('ten'), 80), 'mo': _chu(v.get('mo'), 300), 'x': round(v['x'], 3), 'y': round(v['y'], 3), 'muc': muc})
    if len({v['id'] for v in vung}) != len(vung) or not 1 <= len(het) <= MUC_TOI_DA:
        raise Loi('Bản đồ trùng vùng hoặc quá nhiều mục')
    for v in vung:
        for m in v['muc']:
            m['noi'] = [n for n in dict.fromkeys(m['noi']) if n in het and n != m['id']]
    quyet = [{'hoi': _chu(q.get('hoi'), 300), 'cham': _chu(q.get('cham'), 500), 'khuyen': _chu(q.get('khuyen'), 500), 'han': _chu(q.get('han'), 20), 'muc': q.get('muc') if q.get('muc') in het else ''}
             for q in (b.get('quyet') or [])[:12] if isinstance(q, dict)]
    return {'vung': vung, 'quyet': quyet, 'chan': _chu(b.get('chan') or '', 400), 'chang': _chang(b.get('chang'))}


def _chang(ds):
    """Các chặng đề xuất đi kèm bản đồ: [{quy: '2027-1', ten, dich}]. Người dùng sửa trong CRM thì bản sửa đứng trên."""
    kq = {}
    for c in ds if isinstance(ds, list) else []:
        if not isinstance(c, dict) or not re.fullmatch(r'20\d\d-[1-4]', str(c.get('quy'))):
            raise Loi('Bản đồ có chặng chưa đúng dạng')
        kq[c['quy']] = {'quy': c['quy'], 'ten': _chu(c.get('ten'), 80), 'dich': _chu(c.get('dich'), 500)}
    return list(kq.values())[:12]


def so_doi(cu, moi, luc):
    """Ghi vào từng mục lúc nó được thêm hoặc đổi so với bản trước. Trả (thêm, đổi, bớt). Lần nạp đầu thì không coi mục nào là mới."""
    truoc = {m['id']: m for v in cu['vung'] for m in v['muc']} if cu else {}
    them = doi = 0
    for v in moi['vung']:
        for m in v['muc']:
            t = truoc.pop(m['id'], None)
            if t is None:
                if cu:
                    them += 1
                    m['them_luc'] = luc
            elif any(t[k] != m[k] for k in ('tt', 'ten', 'mo')):
                doi += 1
                m['doi_luc'] = luc
                if t['tt'] != m['tt']:
                    m['tt_cu'] = t['tt']
            else:
                m.update({k: t[k] for k in ('them_luc', 'doi_luc', 'tt_cu') if k in t})
    return them, doi, len(truoc)


# ---------- Lưu, đọc ----------
def khoi_tao():
    nen.db().executescript(SCHEMA)


def _rieng(khoa):
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (khoa,)).fetchone()
    return json.loads(r[0]) if r else {}


def _ghi_rieng(c, khoa, v):
    c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (khoa, json.dumps(v, ensure_ascii=False)))


def cat(c, ma, ten, thu_tu, ban, link, nd, luc):
    """Ghi một bản đồ đã làm sạch, kèm một dòng lịch sử. Gọi trong khóa ghi. Trả (thêm, đổi, bớt)."""
    r = c.execute('SELECT nd FROM bo_nao WHERE ma=?', (ma,)).fetchone()
    t, d, b = so_doi(json.loads(r['nd']) if r else None, nd, luc)
    c.execute('INSERT INTO bo_nao VALUES(?,?,?,?,?,?,?) ON CONFLICT(ma) DO UPDATE SET ten=excluded.ten,ban=excluded.ban,link=excluded.link,luc=excluded.luc,nd=excluded.nd',
              (ma, ten, thu_tu, ban, link, luc, json.dumps(nd, ensure_ascii=False)))
    c.execute('INSERT INTO bo_nao_lan(ma,luc,them,doi,bot) VALUES(?,?,?,?,?)', (ma, luc, t, d, b))
    c.execute('DELETE FROM bo_nao_lan WHERE ma=? AND id NOT IN(SELECT id FROM bo_nao_lan WHERE ma=? ORDER BY id DESC LIMIT ?)', (ma, ma, GIU_LAN))
    return t, d, b


def nap(goi):
    """Nạp các bản đồ gửi lên trong một lần, sai một bản thì bỏ cả lượt. Trả [{ma, them, doi, bot}]."""
    ds = goi.get('ban') if isinstance(goi, dict) else None
    if not isinstance(ds, list) or len(ds) > BAN_TOI_DA:
        raise Loi('Gói bản đồ chưa đúng dạng')
    luc, kq = bay_gio(), []
    sach = [(_ma(b.get('ma')), _chu(b.get('ten'), 80), chuoi(b.get('ban'), 60), _link(b.get('link')), lam_sach(b, luc[:10])) for b in ds if isinstance(b, dict)]
    if len(sach) != len(ds) or len({s[0] for s in sach}) != len(sach):
        raise Loi('Gói bản đồ trùng mã hoặc sai dạng')
    with ghi() as c:
        co = c.execute('SELECT COUNT(*) FROM bo_nao').fetchone()[0]
        for i, (ma, ten, ban, link, nd) in enumerate(sach):
            t, d, b = cat(c, ma, ten, co + i, ban, link, nd, luc)
            kq.append({'ma': ma, 'them': t, 'doi': d, 'bot': b})
        _ghi_rieng(c, KHOA_XEM, {'luc': luc})
        if kq:
            nhat_ky(None, 'Cập nhật bản đồ bộ não', ', '.join(s[1] for s in sach))
    return kq


def tinh_trang():
    yc, xem = _rieng(KHOA_YC), _rieng(KHOA_XEM)
    cho = bool(yc) and yc['luc'] > xem.get('luc', '')
    return {'cho': cho, 'yc_luc': yc.get('luc', '') if cho else '', 'yc_ai': yc.get('ten', '') if cho else '', 'xem_luc': xem.get('luc', '')}


# ---------- API ----------
def _duoc(x):
    """Hàm lọc: mã bản đồ nào người này được xem. Bản đồ không thuộc dự án nào (công ty, Phòng IT) chỉ Chủ hệ thống xem."""
    return (lambda ma: True) if x.la('chu') else (lambda ma: tai_khoan.la_thanh_vien(x.user['id'], ma))


def giau_goc(b):
    """Trang gốc trên Claude để riêng tư: người không phải Chủ hệ thống không nhận địa chỉ, kể cả ở từng mục."""
    goc = b['link']
    for m in (m for v in b['vung'] for m in v['muc']):
        if goc and (m.get('link') or '').startswith(goc):
            m['link'] = ''
    b['link'] = ''
    return b


@route('GET', '/tt/api/bo-nao', vai=('lanh_dao',))
def danh_sach(x):
    duoc, ds = _duoc(x), []
    for r in x.db.execute('SELECT * FROM bo_nao ORDER BY thu_tu,ma'):
        if duoc(r['ma']):
            muc = [m for v in json.loads(r['nd'])['vung'] for m in v['muc']]
            ds.append({'ma': r['ma'], 'ten': r['ten'], 'luc': r['luc'], 'logo': f"/tt/logo/{r['ma']}" if du_an.logo(r['ma']) else '', 'dem': {t: sum(m['tt'] == t for m in muc) for t in TT}})
    return {'ds': ds, **tinh_trang()}


@route('GET', '/tt/api/bo-nao/xem', vai=('lanh_dao',))
def xem(x):
    ma = x.q.get('ma') or ''
    r = x.db.execute('SELECT * FROM bo_nao WHERE ma=?', (ma,)).fetchone() if _duoc(x)(ma) else None
    if not r:  # không có và không được xem trả như nhau
        raise Loi('Không tìm thấy bản đồ này', 404)
    b = {'link': r['link'], **json.loads(r['nd'])}
    return {'ma': ma, 'ten': r['ten'], 'luc': r['luc'], **(b if x.la('chu') else giau_goc(b)), 'lan': nen.rows(x.db.execute('SELECT luc,them,doi,bot FROM bo_nao_lan WHERE ma=? ORDER BY id DESC LIMIT 12', (ma,)))}


@route('POST', '/tt/api/bo-nao/cap-nhat', vai=('lanh_dao',))
def cap_nhat(x):
    """Ghi yêu cầu đọc lại từ Claude. Đang có yêu cầu chờ thì giữ nguyên, không ghi thêm."""
    if not tinh_trang()['cho']:
        with ghi() as c:
            _ghi_rieng(c, KHOA_YC, {'luc': bay_gio(), 'ten': x.user['ten']})
            nhat_ky(x.user['id'], 'Yêu cầu cập nhật bản đồ bộ não')
    return tinh_trang()


def lenh(a):
    khoi_tao()
    try:
        if a == ['xem']:
            print(json.dumps({**tinh_trang(), 'ban': {r['ma']: r['ban'] for r in nen.db().execute('SELECT ma,ban FROM bo_nao')}}, ensure_ascii=False))
        elif len(a) == 2 and a[0] == 'nap':
            with open(a[1], encoding='utf-8') as f:
                print(json.dumps(nap(json.load(f)), ensure_ascii=False))
        else:
            print(__doc__)
            return 2
    except Loi as e:
        print(e.msg)
        return 1
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(lenh(sys.argv[1:]))
