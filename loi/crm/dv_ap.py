"""Xưởng ấn phẩm của dự án Dịch vụ: đặt làm ảnh, landing page, slide, báo cáo. API ở api_dv_ap.py, câu đọc ở dv_ap_doc.py.

Đặt xong là có hạng mục trong Kế hoạch (dv_ap_ke_hoach.py); AI điền giúp phiếu ở dv_ap_goi_y.py. Xưởng không tự gọi AI để làm. Mỗi đơn mở một lượt ở Trợ lý chuyên môn (dv_tc_luot.py) với skill thợ của loại đó: thợ làm, hai người soát chéo, chốt, rồi người có quyền duyệt. Trạng thái đơn đọc từ lượt, không cất riêng.
Thợ trả sản phẩm thật (link mở được) ở mục "Sản phẩm" của bản chốt. Đơn đã đạt có thể đánh dấu làm khuôn để đơn sau làm theo; khuôn làm ngoài xưởng thì thêm bằng link, không có lượt."""
import json
import re
import unicodedata

from . import core, dv_ap_ke_hoach as KH, dv_mkt as M, dv_tc as T, dv_tc_luot as LU, dv_tc_mo
from .core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, ngay_vn, nhat_ky, one, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_ap(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, ten TEXT NOT NULL, de TEXT NOT NULL DEFAULT '', luot_id INTEGER, khuon_id INTEGER, phu_id INTEGER, han TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '[]',
  la_khuon INTEGER NOT NULL DEFAULT 0, giu TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS dvap_loai ON dv_ap(bo, loai, id);
CREATE INDEX IF NOT EXISTS dvap_phu ON dv_ap(phu_id);
CREATE UNIQUE INDEX IF NOT EXISTS dvap_luot ON dv_ap(luot_id) WHERE luot_id IS NOT NULL;
"""
M.BANG['ap'] = ('dv_ap', 'ấn phẩm')
# loại: (tên, mã skill của thợ, thợ giao gì)
LOAI = {
    'anh': ('Ảnh', 'media-lam-anh', 'Ảnh bài đăng, ảnh quảng cáo, ảnh bìa, đủ cỡ cho từng kênh'),
    'landing': ('Landing page', 'media-lam-landing', 'Trang một mục tiêu, có form để lại tin, xem đẹp trên điện thoại'),
    'bao_cao': ('Báo cáo', 'media-lam-bao-cao', 'Bảng số trực quan có bộ lọc, so mục tiêu, việc cần làm tiếp'),
    'slide': ('Slide', 'media-lam-slide', 'Bộ trình chiếu theo nhận diện của công ty'),
}
DAI_DE, DAI_LENH, SO_LINK, SO_KHUON = 2500, 4000, 30, 60  # DAI_LENH: trần yêu cầu của một lượt ở dv_tc_luot.py
_MUC = re.compile(r'^(?:#{1,4}[ \t]*(?:\d+[.)][ \t]*)?\**|\*\*)sản phẩm\b[^\n]{0,60}$(.*?)(?=^#{1,4}[ \t]|\Z)', re.M | re.S | re.I)
# Địa chỉ được có cặp ngoặc tròn. Dài quá trần thì bỏ cả link, không cắt ngang thành link hỏng
_DC = r'https://(?:[^\s()<>"\'%s]|\([^\s()<>"\']{0,200}\)){4,1500}'
_LINK = re.compile(r'\[([^\[\]\n]{1,300})\]\((' + _DC % '' + r')\)|(' + _DC % r'\]|,' + r')(?![^\s()<>"\'\]|,])')
_TRANG = 'https://claude.ai/artifact/'


# ---------- Đọc sản phẩm trong bài ----------
def san_pham(md):
    """Link sản phẩm thợ nộp: [{ten, url}]. Ưu tiên mục "Sản phẩm"; bài không có mục đó thì chỉ nhận link trang Claude, để link nguồn tham khảo không bị coi là sản phẩm."""
    md, ra = unicodedata.normalize('NFC', md or ''), {}
    m = _MUC.search(md)
    for ten, a, b in _LINK.findall(m[1] if m else md):
        url = (a or b).rstrip('.;:!?*_')
        if m or url.startswith(_TRANG):
            ra.setdefault(url, ten.strip(' *_`')[:150] or 'Bản xem')
    return [dict(ten=t, url=u) for u, t in list(ra.items())[:SO_LINK]]


def doc_link(v):
    """[{ten, url}] người dùng tự thêm."""
    from .dich_vu import doc_link as mot
    if not isinstance(v, list) or len(v) > SO_LINK or not all(isinstance(d, dict) for d in v):
        raise Loi(f'Danh sách link không đúng dạng, tối đa {SO_LINK} link')
    ra = [dict(ten=chuoi(d.get('ten'), 150) or 'Bản xem', url=u) for d in v if (u := mot(d.get('url')))]
    if any(not d['url'].startswith('https://') or '@' in d['url'].split('/')[2] for d in ra):
        raise Loi('Link phải bắt đầu bằng https:// và là địa chỉ thật của trang')
    return ra


# ---------- Quyền trên từng đơn ----------
def pham_vi(x):
    """Người duyệt, quản lý, người xem cả dự án thấy mọi đơn; người khác thấy đơn mình đặt hoặc mình đứng tên. Khuôn thì cả đội thấy."""
    if LU.thay_het(x):
        return 'a.bo=0', []
    return 'a.bo=0 AND (a.la_khuon=1 OR ? IN(a.boi,a.phu_id))', [x.user['id']]


def pham_vi_hoc(x):
    """Đơn được lấy đề bài, góp ý để học: hẹp hơn pham_vi, vì khuôn cho cả đội xem sản phẩm chứ không cho đọc đề bài, góp ý của người khác."""
    return ('a.bo=0', []) if LU.thay_het(x) else ('a.bo=0 AND ? IN(a.boi,a.phu_id)', [x.user['id']])


def lay(x, v):
    dk, a = pham_vi(x)
    r = one(x.db.execute(f'SELECT a.* FROM dv_ap a WHERE a.id=? AND {dk}', (doc_int(v, 'Mã đơn'), *a)))
    if not r:
        raise Loi('Không có đơn này, hoặc bạn không được xem', 404)
    return r


def sua_duoc(x, a):
    return x.co('ghi') and (x.user['id'] in (a['boi'], a['phu_id']) or x.co('hm_giao') or T.la_ql(x))


def _can_sua(x, a):
    if not sua_duoc(x, a):
        raise Loi('Chỉ người đặt, người đứng tên hoặc quản lý dự án làm được', 403)


def _can_khuon(x):
    if not (x.co('hm_duyet') and x.co('ghi')):
        raise Loi('Chỉ người có quyền duyệt mới đặt được khuôn', 403)


def _phu(x, v, cu=None):
    """Người đứng tên. Không có quyền giao việc thì chỉ tự đứng tên."""
    i = M.doc_nguoi(x.db, v, 'Người đứng tên', cu) or cu or x.user['id']
    if i not in (cu, x.user['id']) and not x.co('hm_giao'):
        raise Loi('Bạn chưa có quyền giao việc cho người khác', 403)
    return i


def _ten(v):
    if not (s := ' '.join(chuoi(v, 150).split())):
        raise Loi('Đặt tên cho ấn phẩm')
    return s


def doc_loai(v):
    return M.doc_chon(v, LOAI, 'Loại ấn phẩm')


# ---------- Ghi ----------
def khuon(db, loai, v):
    """Khuôn đang dùng được của đúng loại, hoặc None khi không chọn."""
    if not (i := doc_int(v, 'Khuôn') or None):
        return None
    r = one(db.execute('SELECT id,ten,luot_id,link,giu FROM dv_ap WHERE id=? AND loai=? AND la_khuon=1 AND bo=0', (i, loai)))
    if not r:
        raise Loi('Khuôn đã chọn không còn, chọn lại')
    return r


def dat(x, b):
    """{loai, ten, de, dau_vao, khuon_id, phu_id, han, ma_gui} -> {id, luot_id, hm_id}. Mở luôn một lượt; đã nối Claude thì tự gửi, chưa nối thì chờ chép tay."""
    from .dv_ap_doc import link_cua
    db, loai, ten, de = x.db, doc_loai(b.get('loai')), _ten(b.get('ten')), T.doc_dai(b.get('de'), 'Đề bài', DAI_DE)
    if len(de) < 10:
        raise Loi('Ghi đề bài: ai xem, xem xong phải làm gì')
    skill = LOAI[loai][1]
    if not db.execute('SELECT 1 FROM dv_tc_skill WHERE ma=? AND bat=1', (skill,)).fetchone():
        raise Loi(f'Thợ {LOAI[loai][0].lower()} chưa có trong dự án hoặc đang tắt. Vào Trợ lý chuyên môn, Kho bối cảnh, bấm Nhập gói', 409)
    k, phu, han = khuon(db, loai, b.get('khuon_id')), _phu(x, b.get('phu_id')), doc_ngay(b.get('han'), 'Hạn', False)
    phan = [ten]  # hạn và khuôn đứng trước đề bài, để đề dài không đẩy mất điều phải giữ
    if han:
        phan.append(f'Cần xong trước ngày {ngay_vn(han)}')
    if k:
        lk = link_cua(db, [k])[k['id']]
        phan.append(f"Làm theo khuôn: {k['ten']}" + ''.join(f"\n- {d['ten']}: {d['url']}" for d in lk[:3]) + (f"\nPhải giữ: {k['giu']}" if k['giu'] else ''))
    lenh = '\n\n'.join([*phan, de])
    hoc = [' '.join(c.split())[:200] for c in KH.tra_lai(db, loai, *pham_vi_hoc(x), 3)]
    if hoc and len(dai := lenh + '\n\nCác đơn trước bị trả lại vì, đừng lặp lại:\n' + '\n'.join('- ' + c for c in hoc)) <= DAI_LENH:
        lenh = dai
    if len(lenh) > DAI_LENH:
        raise Loi('Đề bài cộng với khuôn dài quá. Rút gọn đề bài, hoặc chọn khuôn có link ngắn hơn')
    cong = 'chep' if dv_tc_mo.ly_do(db) else 'phien'
    i = LU.tao(x, dict(skill=skill, de=lenh, dau_vao=b.get('dau_vao'), so_luong=3, cong_lam=cong, cong_kiem=cong))['id']
    a = chen(db, 'dv_ap', dict(loai=loai, ten=ten, de=de, luot_id=i, khuon_id=k and k['id'], phu_id=phu, han=han, boi=x.user['id'], created=bay_gio(), updated=bay_gio()))
    hm = KH.them(x, dict(id=a, ten=ten, de=de, phu_id=phu, han=han), LOAI[loai][0])
    KH.khop(db, i)
    return dict(id=a, luot_id=i, hm_id=hm)


def sua_don(x, b):
    """{id, updated, ten?, phu_id?, han?, link?, giu?}: ô không gửi thì giữ nguyên."""
    a = lay(x, b.get('id'))
    _can_sua(x, a)
    M.khop_ban(a, b, 'Đơn này')
    d = {}
    if 'ten' in b:
        d['ten'] = _ten(b['ten'])
    if 'phu_id' in b:
        d['phu_id'] = _phu(x, b['phu_id'], a['phu_id'])
    if 'han' in b:
        d['han'] = doc_ngay(b['han'], 'Hạn', False)
    if 'link' in b:
        d['link'] = T.gon(doc_link(b['link']))
        if d['link'] != a['link'] and not x.co('hm_duyet') and x.db.execute("SELECT 1 FROM dv_tc_luot WHERE id=? AND tt='dat'", (a['luot_id'],)).fetchone():
            raise Loi('Đơn đã duyệt Đạt, chỉ người có quyền duyệt mới thêm bớt link', 403)
    if 'giu' in b:
        _can_khuon(x)
        d['giu'] = T.doc_dai(b['giu'], 'Điều phải giữ', 500)
    if a['la_khuon'] and d:  # khuôn là bài mẫu chung của cả đội
        _can_khuon(x)
    if d := {k: v for k, v in d.items() if v != a[k]}:
        sua(x.db, 'dv_ap', a['id'], d | dict(updated=bay_gio()))
        KH.doi(x, a, d, LOAI[a['loai']][0])
        nhat_ky(x.db, x.user['id'], 'Sửa ấn phẩm', a['ten'])


def _du_khuon(db):
    if db.execute('SELECT COUNT(*) FROM dv_ap WHERE la_khuon=1 AND bo=0').fetchone()[0] >= SO_KHUON:
        raise Loi(f'Đã đủ {SO_KHUON} khuôn. Bỏ bớt khuôn ít dùng')


def dat_khuon(x, b):
    """{id, bat, giu}: lấy đơn đã đạt làm khuôn, hoặc thôi không dùng nữa. {loai, ten, url, giu}: thêm khuôn có sẵn bằng link. -> {id}"""
    _can_khuon(x)
    db, giu = x.db, T.doc_dai(b.get('giu'), 'Điều phải giữ', 500)
    if not b.get('id'):
        lk = doc_link([dict(ten='Khuôn', url=b.get('url'))])
        if not lk:
            raise Loi('Dán link của khuôn')
        _du_khuon(db)
        i = chen(db, 'dv_ap', dict(loai=doc_loai(b.get('loai')), ten=_ten(b.get('ten')), link=T.gon(lk), la_khuon=1, giu=giu, boi=x.user['id'], phu_id=x.user['id'], created=bay_gio(), updated=bay_gio()))
        nhat_ky(db, x.user['id'], 'Thêm khuôn ấn phẩm', _ten(b.get('ten')))
        return dict(id=i)
    a = lay(x, b['id'])
    if not isinstance(b.get('bat'), bool):
        raise Loi('Chọn dùng làm khuôn hay không')
    if b['bat']:
        if not a['luot_id'] or not db.execute("SELECT 1 FROM dv_tc_luot WHERE id=? AND tt='dat'", (a['luot_id'],)).fetchone():
            raise Loi('Chỉ ấn phẩm đã duyệt Đạt mới làm khuôn được', 409)
        if not a['la_khuon']:
            _du_khuon(db)
    elif not a['luot_id']:  # khuôn thêm bằng link không có gì khác để giữ lại
        M.bo(x, 'ap')
        return dict(id=a['id'])
    sua(db, 'dv_ap', a['id'], dict(la_khuon=int(b['bat']), updated=bay_gio()) | (dict(giu=giu) if b['bat'] else {}))
    nhat_ky(db, x.user['id'], 'Lấy ấn phẩm làm khuôn' if b['bat'] else 'Thôi dùng khuôn', a['ten'])
    return dict(id=a['id'])


def bo(x, b):
    """{id}: bỏ đơn khỏi xưởng. Lượt còn đang làm thì hủy luôn; lượt đã có bài vẫn nằm trong lịch sử của Trợ lý."""
    a, db = lay(x, b.get('id')), x.db
    _can_sua(x, a)
    if a['la_khuon']:
        raise Loi('Đang là khuôn cho đơn khác. Bấm Thôi dùng làm khuôn trước', 409)
    l = a['luot_id'] and one(db.execute('SELECT id,nguoi,tt FROM dv_tc_luot WHERE id=?', (a['luot_id'],)))
    if l and l['tt'] not in ('dat', 'huy'):
        LU.huy(x, dict(id=l['id']))
    M.bo(x, 'ap')
    KH.tha(db, a['id'])


def dang_link(s):
    return json.loads(s or '[]')
