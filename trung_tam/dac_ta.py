"""Hồ sơ sản phẩm (màn #dac-ta): đặc tả sản phẩm và kế hoạch CRM Hải Phong Core, chia từng phần để chủ dự án sửa, duyệt, yêu cầu sửa. Chủ dự án yêu cầu 01/01/2027.

Bản gốc đội viết nằm ở ho-so-san-pham/ trong kho mã. Người duyệt sửa trên màn thì phần sửa nằm ở bảng dt_phan và đứng trên bản gốc, không mất khi lên bản mới.
Duyệt gắn với dấu của đúng nội dung đã đọc: nội dung đổi, dù sửa trên màn hay do bản mới, thì phần đó tự về Chờ duyệt.
Giao việc: việc trong kế hoạch đã duyệt thì thành một yêu cầu ở Duyệt việc kèm phiếu lệnh chuẩn. Tiến độ đọc lại từ Duyệt việc và Sổ, không ai phải nhập."""
import datetime as dt
import functools
import hashlib
import json
import os
import re

from . import nen, so_yeu_cau as S, yc_duyet as Y, yc_phieu, yc_sua
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, one, route, rows

NOI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ho-so-san-pham')
CO = ('Nhỏ', 'Vừa', 'Lớn')
DAI = {'ten': 160, 'chu': 8000, 'ai': 80, 'kiem': 120}  # trường chữ và số ký tự tối đa
CAU, DAI_CAU, LS, GOP = 12, 300, 30, 1000


def khoi_tao():
    nen.db().executescript("""
CREATE TABLE IF NOT EXISTS dt_phan(
  ma TEXT PRIMARY KEY, du TEXT NOT NULL DEFAULT '', goc TEXT NOT NULL DEFAULT '', duyet TEXT NOT NULL DEFAULT '', duyet_luc TEXT NOT NULL DEFAULT '',
  gop TEXT NOT NULL DEFAULT '', gop_dau TEXT NOT NULL DEFAULT '', gop_yc TEXT NOT NULL DEFAULT '', yc TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS dt_ls(id INTEGER PRIMARY KEY, ma TEXT NOT NULL, viec TEXT NOT NULL, du TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL, boi INTEGER);
CREATE INDEX IF NOT EXISTS dt_ls_ma ON dt_ls(ma, id);""")


# ---------- Bản gốc trong kho mã ----------
@functools.lru_cache(1)
def goc():
    """({mã: phần}, [chặng]). Tệp chỉ đổi khi lên bản mới nên đọc một lần."""
    with open(os.path.join(NOI, 'dac-ta.md'), encoding='utf-8') as f:
        khoi = re.split(r'(?m)^## (?=SP-)', f.read())[1:]
    ra = {}
    for k in khoi:
        dau_, chu = k.split('\n', 1)
        ma, nhom, ten = (t.strip() for t in dau_.split('|'))
        ra[ma] = {'nhom': nhom, 'ten': ten, 'chu': chu.strip()}
    with open(os.path.join(NOI, 'ke-hoach.json'), encoding='utf-8') as f:
        d = json.load(f)
    return ra | {v['ma']: {k: t for k, t in v.items() if k != 'ma'} for v in d['viec']}, d['chang']


def dau(p):
    return hashlib.sha256(json.dumps(p, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:24]


def _co_dinh(p):
    """Trường người duyệt không đổi trên màn: nhóm, chặng, loại việc, phần đặc tả liên quan, việc phải xong trước."""
    return {k: v for k, v in p.items() if k in ('nhom', 'loai', 'sp', 'sau')}


def _dang(ma, r):
    """Nội dung đang dùng: bản người duyệt sửa nếu có, không thì bản gốc."""
    g = goc()[0][ma]
    return {**g, **json.loads(r['du']), **_co_dinh(g)} if r and r['du'] else g


# ---------- Đọc ----------
def gon(t):
    """Chữ để so một câu có còn nằm trong phần đó không: bỏ dấu in đậm, dồn khoảng trắng."""
    return ' '.join(t.replace('**', '').split())


def _tien_do(yc):
    """{khóa: (mã, ngăn, tên ngăn)} của các việc đã giao."""
    xong = Y._da_xong()
    ds = rows(nen.db().execute("SELECT id,khoa,tt FROM yc_muc WHERE tt<>'xoa' AND khoa IN(SELECT value FROM json_each(?))", (json.dumps([k for k in yc if k]),)))
    return {r['khoa']: (Y.ma(r['id']), tt := 'xong' if r['id'] in xong and r['tt'] in ('hang', 'gui') else r['tt'], Y.TT[tt]) for r in ds}


def tat_ca():
    co = {r['ma']: r for r in rows(nen.db().execute('SELECT * FROM dt_phan'))}
    td, (g, chang), ra = _tien_do({r['yc'] for r in co.values()}), goc(), []
    for ma, ban in g.items():
        r = co.get(ma)
        p, d_goc = _dang(ma, r), dau(ban)
        d = dau(p)
        o = {**p, 'ma': ma, 'dau': d, 'tt': 'cho', 'sua': bool(r and r['du']), 'goc_moi': bool(r and r['du'] and r['goc'] != d_goc), 'duyet_luc': '', 'doi_sau': False, 'gop': '', 'yc': None, 'xong': '', **({'xong_khi': p['xong']} if 'xong' in p else {})}
        if r:
            o['tt'] = 'duyet' if r['duyet'] == d else 'sua' if r['gop'] and r['gop_dau'] == d else 'cho'
            o |= {'duyet_luc': r['duyet_luc'] if o['tt'] == 'duyet' else '', 'doi_sau': bool(r['duyet']) and o['tt'] != 'duyet', 'gop': r['gop'] if o['tt'] == 'sua' else '', 'xong': r['xong']}
            if t := td.get(r['yc']):
                o['yc'] = {'ma': t[0], 'tt': t[1], 'ten': t[2]}
        o['can'] = ma.startswith('SP-') and 'CẦN CHỐT' in p['chu']
        ra.append(o)
    return ra, chang


def lich_su(ma):
    return rows(nen.db().execute('SELECT l.id,l.viec,l.du,l.luc,t.ten FROM dt_ls l LEFT JOIN tai_khoan t ON t.id=l.boi WHERE l.ma=? ORDER BY l.id DESC LIMIT ?', (ma, LS)))


def _mot(d, ma, dau_):
    """(dòng đã lưu hoặc None, nội dung đang dùng). Nội dung khác bản người bấm đang đọc thì không làm."""
    if not isinstance(ma, str) or ma not in goc()[0]:
        raise Loi('Không có phần này', 404)
    r = one(d.execute('SELECT * FROM dt_phan WHERE ma=?', (ma,)))
    p = _dang(ma, r)
    if dau_ != dau(p):
        raise Loi(f'{ma} vừa đổi nội dung. Tải lại rồi đọc lại trước khi bấm', 409)
    return r, p


def _ghi(d, uid, ma, viec, ban='', **cot):
    """cot: tên cột là hằng số trong tệp này, không lấy từ trình duyệt."""
    d.execute('INSERT OR IGNORE INTO dt_phan(ma) VALUES(?)', (ma,))
    if cot:
        d.execute(f"UPDATE dt_phan SET {','.join(k + '=?' for k in cot)} WHERE ma=?", (*cot.values(), ma))
    d.execute('INSERT INTO dt_ls(ma,viec,du,luc,boi) VALUES(?,?,?,?,?)', (ma, viec, ban, bay_gio(), uid))


# ---------- Việc làm ----------
def _ngay(t):
    try:
        return dt.date.fromisoformat(t).isoformat() == t
    except ValueError:
        return False


def _doc(ma, v):
    """Kiểm phần người duyệt gửi lên. Trả đúng các trường được sửa của loại phần đó."""
    g = goc()[0][ma]
    if not isinstance(v, dict):
        raise Loi('Nội dung chưa đúng')
    p = {}
    for k in ('ten', 'chu') if ma.startswith('SP-') else ('ten', 'chu', 'ai', 'kiem'):
        t = v.get(k)
        if not isinstance(t, str) or len(t.replace('\r', '').strip()) > DAI[k]:
            raise Loi(f'Nội dung dài quá {DAI[k]} ký tự' if isinstance(t, str) else 'Nội dung chưa đúng')
        p[k] = chuoi(t.replace('\r', '') if k == 'chu' else ' '.join(t.split()), DAI[k])
        if len(p[k]) < 2:
            raise Loi('Tên, nội dung, người làm không được để trống')
    if ma.startswith('SP-'):
        return p
    for k in ('phai', 'khong', 'xong'):
        ds = v.get(k)
        if not isinstance(ds, list) or len(ds) > CAU or any(not isinstance(c, str) or len(c) > DAI_CAU for c in ds):
            raise Loi(f'Mỗi mục tối đa {CAU} dòng, mỗi dòng {DAI_CAU} ký tự')
        p[k] = [c for c in (chuoi(' '.join(c.split()), DAI_CAU) for c in ds) if c]
        if not p[k]:
            raise Loi('Phải làm, Không được làm, Xong khi đều cần ít nhất một dòng')
    if v.get('co') not in CO or not isinstance(v.get('chang'), str) or v['chang'] not in {c['k'] for c in goc()[1]}:
        raise Loi('Chọn cỡ việc và chặng')
    den = v.get('den')
    if not isinstance(den, str) or den and not _ngay(den):
        raise Loi('Ngày chưa đúng')
    return p | {'co': v['co'], 'chang': v['chang'], 'den': den} if set(g) >= {'co', 'chang', 'den'} else p


def sua(uid, ma, dau_, v, duyet):
    p = _doc(ma, v)
    with ghi() as d:
        r, _ = _mot(d, ma, dau_)
        moi, g = {**goc()[0][ma], **p}, goc()[0][ma]
        du = '' if moi == g else json.dumps(p, ensure_ascii=False)
        _ghi(d, uid, ma, 'sua', json.dumps(p, ensure_ascii=False), du=du, goc=dau(g), gop='', gop_dau='', **({'duyet': dau(moi), 'duyet_luc': bay_gio()} if duyet else {}))
        if duyet:
            _ghi(d, uid, ma, 'duyet')
        nhat_ky(uid, 'Hồ sơ sản phẩm', f"Sửa {'và duyệt ' if duyet else ''}{ma}")
    return {'dau': dau(moi)}


def ve_goc(uid, ma, dau_):
    """Bỏ phần đã sửa trên màn, lấy bản đội viết. Bản đã sửa vẫn còn trong lịch sử."""
    with ghi() as d:
        r, _ = _mot(d, ma, dau_)
        if not r or not r['du']:
            raise Loi('Phần này đang là bản của đội')
        _ghi(d, uid, ma, 'goc', r['du'], du='', goc='', gop='', gop_dau='')
        nhat_ky(uid, 'Hồ sơ sản phẩm', f'Lấy lại bản của đội cho {ma}')
    return {}


def duyet(uid, ds):
    """ds: [{ma, dau}]. Cả loạt cùng một lần ghi: một phần vừa đổi thì không duyệt phần nào."""
    if not isinstance(ds, list) or not 1 <= len(ds) <= 100 or any(not isinstance(v, dict) for v in ds):
        raise Loi('Chọn phần cần duyệt')
    with ghi() as d:
        for v in ds:
            _mot(d, v.get('ma'), v.get('dau'))
        for v in ds:
            _ghi(d, uid, v['ma'], 'duyet', duyet=v['dau'], duyet_luc=bay_gio(), gop='', gop_dau='')
        nhat_ky(uid, 'Hồ sơ sản phẩm', 'Duyệt ' + ', '.join(v['ma'] for v in ds))
    return {'so': len(ds)}


def bo_duyet(uid, ma, dau_):
    with ghi() as d:
        _mot(d, ma, dau_)
        _ghi(d, uid, ma, 'bo', duyet='', duyet_luc='')
        nhat_ky(uid, 'Hồ sơ sản phẩm', f'Bỏ duyệt {ma}')
    return {}


def gop_y(uid, ma, dau_, chu):
    """Yêu cầu đội sửa một phần: phần đó sang Cần sửa, đội nhận một việc ở Duyệt việc, vì người bấm chính là người duyệt."""
    chu = chuoi(chu.replace('\r', '') if isinstance(chu, str) else '', GOP + 1)
    if not 5 <= len(chu) <= GOP:
        raise Loi(f'Ghi muốn sửa gì, từ 5 tới {GOP} ký tự')
    _, p = _mot(nen.db(), ma, dau_)  # kiểm lại lần nữa trong lúc ghi ở dưới
    tieu = f"Sửa phần {ma} của hồ sơ sản phẩm: {p['ten']}"[:yc_sua.TIEU]
    hoi = Y.ghep(tieu, f'{chu}\nTệp: trung_tam/ho-so-san-pham/. Nội dung đang dùng:\n{p["chu"]}')[:Y.DAI]
    phieu = {'muc_tieu': f'Sửa phần {ma} theo góp ý của User', 'pham_vi': f'Chỉ phần {ma} trong trung_tam/ho-so-san-pham/', 'vi_du': '', 'phai': [chu[i:i + 300] for i in range(0, len(chu), 300)],
             'khong': ['Đổi phần khác', 'Ghi giá, tên khách, khóa vào tệp này'], 'xong': [f'Màn Hồ sơ sản phẩm hiện bản mới của {ma}, trạng thái Chờ duyệt']}
    with ghi() as d:
        r, _ = _mot(d, ma, dau_)
        if r and r['gop_dau'] == dau_ and (t := _tien_do([r['gop_yc']]).get(r['gop_yc'])) and t[1] not in ('loai', 'xong'):
            raise Loi(f'Phần này đã nhờ đội sửa rồi, muốn ghi thêm thì sửa {t[0]} ở Duyệt việc', 409)
        k = _tao(d, uid, hoi, tieu, 'sua', phieu)
        _ghi(d, uid, ma, 'gop', chu, gop=chu, gop_dau=dau_, gop_yc=k['khoa'], duyet='', duyet_luc='')
    return {'ma': k['ma']}


def _tao(d, uid, hoi, tieu, loai, phieu, uu=3):
    """Một yêu cầu đã duyệt, kèm phiếu lệnh chuẩn. Nằm trong lần ghi của nơi gọi: hỏng giữa chừng thì không để lại gì."""
    k = yc_sua.them(uid, hoi, uu, 'hang', tieu=tieu, loai=loai)
    yc_phieu.ghi_phieu(d, k['id'], hoi, phieu, uid)
    return k | {'khoa': d.execute('SELECT khoa FROM yc_muc WHERE id=?', (k['id'],)).fetchone()[0]}


def phieu_cua(ma, p):
    """Phiếu lệnh chuẩn của một việc trong kế hoạch. Giữ trong mức của phieu_lenh.py."""
    return {'muc_tieu': f"{p['ten']}. {p['chu']}"[:600], 'pham_vi': f"{ma}, theo đặc tả {', '.join(p['sp'])}", 'vi_du': '', 'phai': p['phai'], 'khong': p['khong'], 'xong': p['xong']}


def giao(uid, ma, dau_, uu):
    """Việc đã duyệt trong kế hoạch thành việc cho đội. Mỗi việc chỉ giao một lần, bị xóa hay loại trừ ở Duyệt việc thì giao lại được."""
    uu = Y.uu_dung(uu)
    with ghi() as d:
        r, p = _mot(d, ma, dau_)
        if p.get('loai') != 'ma':
            raise Loi('Việc này do người làm, không giao cho đội được')
        if not r or r['duyet'] != dau_:
            raise Loi('Duyệt việc này trước rồi mới giao đội')
        if (t := _tien_do([r['yc']]).get(r['yc'])) and t[1] != 'loai':
            raise Loi(f'Việc này đã giao rồi, xem {t[0]}', 409)
        g = goc()[0]
        lien = '\n'.join(f'- {s}: {g[s]["ten"]}' for s in p['sp'] if s in g)
        tieu = f"{ma}: {p['ten']}"[:yc_sua.TIEU]
        muc = lambda t, k: t + ':\n' + '\n'.join('- ' + c for c in p[k])  # noqa: E731
        hoi = Y.ghep(tieu, f"{p['chu']}\nNgười làm: {p['ai']}. Người kiểm: {p['kiem']}. Cỡ: {p['co']}." + (f" Hẹn: {dt.date.fromisoformat(p['den']):%d/%m/%Y}." if p['den'] else '')
                     + f"\n{muc('Phải', 'phai')}\n{muc('Không được', 'khong')}\n{muc('Xong khi', 'xong')}\nĐặc tả liên quan, đọc ở trung_tam/ho-so-san-pham/dac-ta.md:\n{lien}")[:Y.DAI]
        k = _tao(d, uid, hoi, tieu, 'de_xuat', phieu_cua(ma, p), uu)
        _ghi(d, uid, ma, 'giao', k['ma'], yc=k['khoa'])
    return {'ma': k['ma']}


def xong(uid, ma, dau_, co):
    """Việc do người làm: người duyệt tự đánh dấu xong. Việc giao đội thì đọc từ Sổ, không đánh tay."""
    with ghi() as d:
        _, p = _mot(d, ma, dau_)
        if p.get('loai') != 'nguoi':
            raise Loi('Việc của đội tự chuyển Đã xong khi Sổ ghi xong')
        _ghi(d, uid, ma, 'xong' if co else 'mo_lai', xong=bay_gio() if co else '')
        nhat_ky(uid, 'Hồ sơ sản phẩm', f"{'Xong' if co else 'Mở lại'} {ma}")
    return {}


# ---------- Đường gọi, nằm dưới /tt/api/lo-trinh nên bản khách thuê đã bị chặn sẵn ----------
@route('GET', '/tt/api/lo-trinh/dac-ta', vai=('chu',))
def xem(x):
    """-> {ds:[{ma, nhom | chang, ten, chu, dau, tt: cho|duyet|sua, sua, goc_moi, doi_sau, duyet_luc, gop, can, yc:{ma,tt,ten}|null, xong: giờ tự đánh dấu, xong_khi: [tiêu chí], ...}], chang:[{k, ten, tu, den, dich}], co, nay, uu}. ?ma= : thêm ls của phần đó."""
    Y._quyen(x)
    if ma := x.q.get('ma'):
        if ma not in goc()[0]:
            raise Loi('Không có phần này', 404)
        return {'ls': lich_su(ma)}
    ds, chang = tat_ca()
    return {'ds': ds, 'chang': chang, 'co': CO, 'nay': nen.hom_nay(), 'uu': Y.UU}


@route('POST', '/tt/api/lo-trinh/dac-ta', vai=('chu',))
def lam(x):
    """{viec:'sua', ma, dau, du, duyet} -> {dau}; 'goc' | 'bo' | 'xong' | 'mo_lai' {ma, dau} -> {}; 'duyet' {ds:[{ma, dau}]} -> {so}; 'gop' {ma, dau, chu} -> {ma}; 'giao' {ma, dau, uu} -> {ma}. Nội dung vừa đổi thì 409."""
    Y._quyen(x)
    b, uid = x.body, x.user['id']
    viec, ma, d = b.get('viec'), b.get('ma'), b.get('dau')
    if viec == 'duyet':
        return duyet(uid, b.get('ds'))
    if not isinstance(ma, str) or ma not in goc()[0]:
        raise Loi('Không có phần này', 404)
    if viec == 'sua':
        return sua(uid, ma, d, b.get('du'), b.get('duyet') is True)
    if viec == 'goc':
        return ve_goc(uid, ma, d)
    if viec == 'bo':
        return bo_duyet(uid, ma, d)
    if viec == 'gop':
        return gop_y(uid, ma, d, b.get('chu'))
    if viec == 'giao':
        return giao(uid, ma, d, b.get('uu'))
    if viec in ('xong', 'mo_lai'):
        return xong(uid, ma, d, viec == 'xong')
    raise Loi('Việc cần làm chưa đúng')
