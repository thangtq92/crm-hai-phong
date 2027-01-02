"""Lời khen gắn với giá trị công ty: khen một tin nhắn trong Chat nội bộ hoặc một việc đã xong, kèm một câu nói rõ việc gì.
Chủ hệ thống tự nhập 4 tới 5 giá trị; chưa nhập thì tắt hẳn, máy chủ cũng từ chối. Không quy ra tiền, không đếm hơn kém giữa người với người: đừng thêm bảng xếp hạng vào đây.
Người được khen thấy ở Trang của tôi. Nhóm chat chung chỉ nhận tên hai người, giá trị và câu người khen viết: không bao giờ kèm nội dung, tên nhóm hay link của tin, việc gốc, vì bản gốc có thể ở nơi kín."""
import json

from . import nen, thong_bao
from . import trao_doi as T
from .nen import Loi, bay_gio, chen, chuoi, ghi, hom_nay, nhat_ky, one, route, rows, so_nguyen

MOI_NGAY = 3        # lời khen mỗi người mỗi ngày
IT, NHIEU = 4, 5    # số giá trị công ty
CAU = (10, 300)     # chữ một câu khen, ít nhất và nhiều nhất
MOI = 5             # lời khen mỗi lần lấy ở Trang của tôi
SCHEMA = """
-- loai tin: ma là tc_tin.id (tin nhắn, hoặc việc giao trong chat); phieu: ma là giao_viec.id. gia_tri: chép lại chữ lúc khen, đổi cài đặt về sau không sửa lời khen cũ
CREATE TABLE IF NOT EXISTS loi_khen(id INTEGER PRIMARY KEY, boi INTEGER NOT NULL REFERENCES tai_khoan(id), ai INTEGER NOT NULL REFERENCES tai_khoan(id), loai TEXT NOT NULL, ma INTEGER NOT NULL,
  gia_tri TEXT NOT NULL, cau TEXT NOT NULL, luc TEXT NOT NULL, UNIQUE(boi, loai, ma, ai), CHECK(boi<>ai));
CREATE INDEX IF NOT EXISTS lk_ai ON loi_khen(ai, id);
CREATE INDEX IF NOT EXISTS lk_boi ON loi_khen(boi, luc);
"""


def khoi_tao():
    nen.db().executescript(SCHEMA)


# ---------- Cài đặt ----------
def cai():
    """{gia_tri: [chữ], phong: mã nhóm chat chung, 0 là không đăng}. Mặc định trống."""
    r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='loi_khen'").fetchone()
    return {'gia_tri': [], 'phong': 0} | (json.loads(r[0]) if r else {})


def _dat(gia_tri, pid):
    with ghi() as d:
        d.execute("INSERT OR REPLACE INTO rieng VALUES('loi_khen',?)", (json.dumps({'gia_tri': gia_tri, 'phong': pid}, ensure_ascii=False),))


def bat():
    return IT <= len(cai()['gia_tri']) <= NHIEU


def _nhom_chung(pid):
    """Nhóm còn mở, không thuộc dự án nào, không có người ngoài công ty. Xét lại mỗi lần đăng vì trưởng nhóm có thể vừa gắn dự án."""
    return bool(pid) and bool(nen.db().execute("SELECT 1 FROM tc_phong WHERE id=? AND kieu='nhom' AND da='' AND ngoai=0 AND an=0", (pid,)).fetchone())


def _sach(s, dai):
    """Một dòng chữ thường: mã nhắc tên gõ tay thành tên, để câu khen không gọi được cả nhóm."""
    return ' '.join(T.chu_thuong(chuoi(s, dai)).replace('<@', '@').split())


def _nhom_chon(uid):
    """Các nhóm chung mà chính người đang cài đặt ở trong."""
    return rows(nen.db().execute("""SELECT p.id,p.ten FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.tk_id=? AND v.ra='' WHERE p.kieu='nhom' AND p.da='' AND p.ngoai=0 AND p.an=0 ORDER BY p.ten,p.id LIMIT 200""", (uid,)))


@route('GET', '/tt/api/khen/cai-dat', vai=('chu',))
def xem_cai(x):
    """hong: nhóm đang chọn đã đóng hoặc đã thành nhóm của dự án, nên lời khen không còn được đăng."""
    c = cai()
    return c | {'nhom': _nhom_chon(x.user['id']), 'hong': bool(c['phong']) and not _nhom_chung(c['phong']), 'it': IT, 'nhieu': NHIEU}


@route('POST', '/tt/api/khen/cai-dat', vai=('chu',))
def luu_cai(x):
    """{gia_tri: [4 tới 5 chữ, hoặc rỗng để tắt], phong: mã nhóm hoặc 0}"""
    v, cu = x.body.get('gia_tri'), cai()
    if not isinstance(v, list) or len(v) > NHIEU or any(not isinstance(i, str) for i in v):
        raise Loi(f'Nhập từ {IT} tới {NHIEU} giá trị')
    v = [_sach(i, 40) for i in v]
    if v and (len(v) < IT or any(len(i) < 2 for i in v)):
        raise Loi(f'Nhập từ {IT} tới {NHIEU} giá trị, hoặc để trống hết để tắt lời khen')
    if len({i.lower() for i in v}) != len(v):
        raise Loi('Có hai giá trị giống nhau')
    pid = so_nguyen(x.body['phong'], 'Nhóm chat') if x.body.get('phong') else 0
    if pid and pid != cu['phong'] and pid not in {n['id'] for n in _nhom_chon(x.user['id'])}:
        raise Loi('Chọn một nhóm chung mà bạn đang ở trong, không thuộc dự án nào')
    if pid and not _nhom_chung(pid):
        raise Loi('Nhóm này đã đóng hoặc đã thành nhóm của dự án. Chọn nhóm khác')
    _dat(v, pid)
    nhat_ky(x.user['id'], 'Cài đặt hệ thống', f"Lời khen: {', '.join(v) or 'tắt'}. {'Có' if pid else 'Không'} đăng vào nhóm chat chung")
    return xem_cai(x)


# ---------- Khen ----------
def _cua_tin(uid, ma, ai):
    """Id người được khen từ một tin người này đang xem được: người viết tin, hoặc người đã làm xong việc giao trong chat."""
    t, _ = T.tin_cua(uid, ma)
    if t['xoa'] or nen.db().execute('SELECT 1 FROM tc_an WHERE tk_id=? AND tin_id=?', (uid, ma)).fetchone():
        raise Loi('Tin này đã thu hồi hoặc bạn đã xóa ở phía mình', 404)
    if t['kieu'] == 'viec':
        xong = [r[0] for r in nen.db().execute("SELECT tk_id FROM tc_viec WHERE tin_id=? AND xong<>'' AND dong=0 ORDER BY tk_id", (ma,))]
        if not xong:
            raise Loi('Việc này chưa xong. Xong rồi hãy khen')
        if ai is None and len(xong) == 1:
            return xong[0]
        if ai not in xong:
            raise Loi('Chọn một người đã làm xong việc này')
        return ai
    if t['kieu'] != 'tin' or t['chuyen'] or not t['tk_id']:
        raise Loi('Chỉ khen được tin do một người viết, không phải tin chuyển tiếp hay tin của hệ thống')
    return t['tk_id']


def _cua_phieu(x, ma):
    from . import giao_viec
    v = giao_viec._mot(x, ma)  # người không được xem việc nhận 404
    if v['tt'] != giao_viec.XONG:
        raise Loi('Việc này chưa xong. Xong rồi hãy khen')
    return v['ai']


def con_lai(uid):
    return max(0, MOI_NGAY - nen.db().execute('SELECT COUNT(*) FROM loi_khen WHERE boi=? AND luc>=?', (uid, hom_nay())).fetchone()[0])


def khen_phieu_duoc(uid, v):
    """Phiếu v (người gọi đã được xem) có hiện nút Khen cho uid không: đã xong, không phải việc của mình, chưa khen."""
    return v['tt'] == 3 and v['ai'] != uid and bat() and not nen.db().execute("SELECT 1 FROM loi_khen WHERE boi=? AND loai='phieu' AND ma=? AND ai=?", (uid, v['id'], v['ai'])).fetchone()


def _dang(d, pid, boi, ai, gia_tri, cau):
    """Đăng vào nhóm chung. Chỉ nhận đúng những thứ được phép công khai, không nhận mã tin hay mã việc."""
    T.ghi_tin(d, pid, None, f"{_sach(boi, 200)} khen <@{ai}>: {gia_tri}\n{cau}", 'ht', chuyen=json.dumps({'noi': 'Lời khen'}, ensure_ascii=False))


def ghi_khen(x, loai, ma, ai, gia_tri, cau):
    """Kiểm và ghi trong cùng một khóa ghi: nhiều lượt bấm cùng lúc vẫn không vượt mức mỗi ngày. Trả (người được khen, nhóm đã đăng hoặc 0)."""
    uid = x.user['id']
    with ghi() as d:
        c = cai()
        if gia_tri not in c['gia_tri']:
            raise Loi('Giá trị này không còn trong danh sách của công ty. Tải lại trang rồi chọn lại')
        ai = _cua_tin(uid, ma, ai) if loai == 'tin' else _cua_phieu(x, ma)
        if ai == uid:
            raise Loi('Không tự khen mình được')
        if not one(d.execute('SELECT id FROM tai_khoan WHERE id=? AND hoat_dong=1', (ai,))):
            raise Loi('Người này không còn dùng CRM')
        if d.execute('SELECT 1 FROM loi_khen WHERE boi=? AND loai=? AND ma=? AND ai=?', (uid, loai, ma, ai)).fetchone():
            raise Loi('Bạn đã khen việc này rồi', 409)
        if not con_lai(uid):
            raise Loi(f'Hôm nay bạn đã khen đủ {MOI_NGAY} lần. Mai khen tiếp', 429)
        chen(d, 'loi_khen', {'boi': uid, 'ai': ai, 'loai': loai, 'ma': ma, 'gia_tri': gia_tri, 'cau': cau, 'luc': bay_gio()})
        pid = c['phong'] if _nhom_chung(c['phong']) else 0
        if pid:
            _dang(d, pid, x.user['ten'], ai, gia_tri, cau)
    return ai, pid


@route('POST', '/tt/api/khen')
def khen(x):
    """{tin: mã tin} hoặc {viec: mã phiếu}, gia_tri, cau, ai?: người được khen khi việc trong chat có nhiều người làm xong. Trả {con, nhom}."""
    b = x.body
    if not bat():
        raise Loi('Công ty chưa bật lời khen', 409)
    if bool(b.get('tin')) == bool(b.get('viec')):
        raise Loi('Chọn một tin nhắn hoặc một việc để khen')
    if not isinstance(b.get('gia_tri'), str) or not isinstance(b.get('cau'), str):
        raise Loi('Chọn giá trị và viết một câu')
    cau = _sach(b['cau'], CAU[1] + 1)
    if len(cau) < CAU[0]:
        raise Loi('Viết một câu nói rõ người đó đã làm việc gì')
    if len(cau) > CAU[1]:
        raise Loi(f'Câu khen dài quá {CAU[1]} chữ')
    loai, ma = ('tin', b['tin']) if b.get('tin') else ('phieu', b['viec'])
    ma = so_nguyen(ma, 'Tin' if loai == 'tin' else 'Việc')
    ai, pid = ghi_khen(x, loai, ma, so_nguyen(b['ai'], 'Người') if b.get('ai') else None, b['gia_tri'], cau)
    if pid:
        T.danh_thuc(T.nguoi_trong(pid))
    thong_bao.bao('khen', [ai], f"{x.user['ten']} khen bạn: {b['gia_tri']}", cau, 'trang-toi', 'Xem lời khen', 'Lời khen')
    return {'con': con_lai(x.user['id']), 'nhom': bool(pid)}


# ---------- Trang của tôi ----------
def _duong(uid, ds):
    """{(loại, mã): đường mở bản gốc}, chỉ những bản gốc chính người được khen còn xem được."""
    d, tin, ph = nen.db(), [r['ma'] for r in ds if r['loai'] == 'tin'], [r['ma'] for r in ds if r['loai'] == 'phieu']
    kq = {('tin', r[0]): f'#chat-nb?p={r[1]}&tin={r[0]}' for r in d.execute(f"""SELECT t.id,t.phong_id FROM tc_tin t JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
        WHERE t.xoa='' AND {T.CON} AND t.id IN({T.dau_hoi(tin)})""", (uid, *tin))} if tin else {}
    if ph:
        kq |= {('phieu', r[0]): f'#muc-tieu?tab=toi&viec={r[0]}' for r in d.execute(f'SELECT id FROM giao_viec WHERE bo=0 AND ai=? AND id IN({T.dau_hoi(ph)})', (uid, *ph))}
    return kq


def cua_toi(uid, trang=1):
    """Lời khen một người nhận được, mới nhất trước."""
    d = nen.db()
    ds = rows(d.execute('SELECT k.id,k.loai,k.ma,k.gia_tri,k.cau,k.luc,k.boi,t.ten,t.anh,t.gioi FROM loi_khen k JOIN tai_khoan t ON t.id=k.boi WHERE k.ai=? ORDER BY k.id DESC LIMIT ? OFFSET ?', (uid, MOI + 1, (trang - 1) * MOI)))
    con, ds = len(ds) > MOI, ds[:MOI]
    mo = _duong(uid, ds)
    return {'them': con, 'ds': [{k: r[k] for k in ('id', 'gia_tri', 'cau', 'luc')} | {'boi': {'id': r['boi'], 'ten': r['ten'], 'anh': r['anh'], 'gioi': r['gioi']}, 'mo': mo.get((r['loai'], r['ma']), '')} for r in ds]}


@route('GET', '/tt/api/khen')
def xem(x):
    """?trang=. {bat, gia_tri, con: số lời khen còn lại hôm nay, nhom: có đăng vào nhóm chung không, dai, ds, them}. ds chỉ gồm lời khen chính người gọi nhận được."""
    c, b = cai(), bat()
    return {'bat': b, 'gia_tri': c['gia_tri'] if b else [], 'con': con_lai(x.user['id']) if b else 0, 'nhom': b and _nhom_chung(c['phong']), 'moi_ngay': MOI_NGAY, 'dai': CAU[1]} | cua_toi(x.user['id'], thong_bao.trang(x.q)[1])
