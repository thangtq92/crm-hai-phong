"""Chat nội bộ, phần nền: bảng dữ liệu, ai ở phòng nào, ghi một tin, báo thay đổi tức thời. Phần gọi từ giao diện ở trao_doi_phong, trao_doi_tin, trao_doi_viec, trao_doi_ht.

Mọi thay đổi (tin mới, sửa, thu hồi, icon, đã nhận, đã xem, thành viên) đều mang số tăng dần stt. Trình duyệt giữ số cuối, hỏi GET /tt/api/tc/cho?tu=<số>:
có gì mới thì trả ngay, chưa có thì chờ tới khi có (tối đa CHO giây). Ghi xong gọi danh_thuc([id tài khoản]) SAU khi ra khỏi ghi() (trao_doi_bao).
Riêng dấu đã nhận, đã xem ghi vào tc_tv.xem_stt: người gửi tin được báo ngay, người khác nhận kèm lần có tin kế tiếp, để một tin gửi cho 40 người không thành hàng trăm lượt hỏi.
Tin chỉ người đang ở trong phòng đọc được, Chủ hệ thống cũng không đọc được phòng mình không ở trong. Không ghi nội dung tin vào nhật ký hay sổ lỗi."""
import re
import unicodedata

from . import nen, xem_link
from .nen import Loi, bay_gio, chen, one, rows
from .trao_doi_bao import can_xem, dang_mo, danh_thuc, dau, ngu, thay  # noqa: F401  phần báo tức thời, nơi khác gọi T.danh_thuc như cũ

CHO = 25          # giây một lượt chờ dài nhất, dưới hạn 30 giây của ổ nối
DUONG = '/tt/api/tc/cho'
DAI = 20000       # chữ một tin; giao diện thu gọn tin dài, bấm Xem thêm
NHAC = re.compile(r'<@(\d{1,9}|all)>')
CHINH = "(t.goc_id IS NULL OR t.ca_nhom=1)"  # tin nằm ở dòng chính của phòng, không chỉ trong chủ đề
# Tin t người này không được thấy: gửi trước lúc họ vào nhóm (tc_tv.tu_id, trừ việc chính họ giao hoặc nhận), hoặc đã xóa ở phía mình. MỌI câu đọc tin đều phải mang CON, CON_ hoặc MOI
TRUOC = '({0}.tu_id>=t.id AND NOT EXISTS(SELECT 1 FROM tc_viec zw WHERE zw.tin_id=t.id AND {0}.tk_id IN(zw.tk_id,zw.boi)))'
AN = f'EXISTS(SELECT 1 FROM tc_tv z WHERE z.tk_id={{}} AND z.phong_id=t.phong_id AND ({TRUOC.format("z")} OR EXISTS(SELECT 1 FROM tc_an a WHERE a.tk_id=z.tk_id AND a.tin_id=t.id)))'
MOI = 'NOT ' + TRUOC.format('v')     # chỉ xét mốc vào nhóm của dòng thành viên v, không xét tin đã xóa ở phía mình
# Phiếu việc, lượt chia sẻ vào nhóm: dòng thành viên t chỉ thấy cái có từ lúc vào, là lúc của tin đầu tiên họ thấy được
TU_LUC = '(t.tu_id=0 OR {}>=(SELECT zt.luc FROM tc_tin zt WHERE zt.phong_id=t.phong_id AND zt.id>t.tu_id ORDER BY zt.id LIMIT 1))'
CON = 'NOT ' + AN.format('v.tk_id')  # câu có dòng thành viên v
CON_ = 'NOT ' + AN.format('?')       # câu không có, thêm một tham số là id người xem
# Đếm chưa đọc từ đâu, câu có p, v: người bỏ lâu không đọc nhóm đông thì chỉ đếm trong 200 tin cuối (màn hình hiện 99+), không đọc lại hàng chục nghìn tin ở mỗi lượt hỏi
DOC = '(CASE WHEN p.cuoi_id-v.doc_den>500 THEN MAX(v.doc_den,COALESCE((SELECT z.id FROM tc_tin z WHERE z.phong_id=v.phong_id ORDER BY z.id DESC LIMIT 1 OFFSET 200),0)) ELSE v.doc_den END)'

SCHEMA = """
CREATE TABLE IF NOT EXISTS tc_dem(id INTEGER PRIMARY KEY CHECK(id=1), n INTEGER NOT NULL);
INSERT OR IGNORE INTO tc_dem VALUES(1,0);
-- kieu: nhom | rieng. cap: 'id nhỏ:id lớn' của cuộc nhắn riêng, để hai người chỉ có một phòng. an=1: nhóm đã đóng
CREATE TABLE IF NOT EXISTS tc_phong(
  id INTEGER PRIMARY KEY, kieu TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', mo_ta TEXT NOT NULL DEFAULT '', cap TEXT UNIQUE, tao_boi INTEGER, tao TEXT NOT NULL,
  cuoi_id INTEGER NOT NULL DEFAULT 0, cuoi_luc TEXT NOT NULL DEFAULT '', an INTEGER NOT NULL DEFAULT 0, stt INTEGER NOT NULL);
-- nhan_den, doc_den: máy người đó đã nhận, đã xem tới tin nào. ra<>'': đã rời, giữ dòng để vào lại
CREATE TABLE IF NOT EXISTS tc_tv(
  phong_id INTEGER NOT NULL REFERENCES tc_phong(id), tk_id INTEGER NOT NULL REFERENCES tai_khoan(id), truong INTEGER NOT NULL DEFAULT 0, nhan_den INTEGER NOT NULL DEFAULT 0,
  doc_den INTEGER NOT NULL DEFAULT 0, tat INTEGER NOT NULL DEFAULT 0, ghim INTEGER NOT NULL DEFAULT 0, vao TEXT NOT NULL, ra TEXT NOT NULL DEFAULT '', stt INTEGER NOT NULL,
  PRIMARY KEY(phong_id, tk_id)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tc_tv_tk ON tc_tv(tk_id);
CREATE INDEX IF NOT EXISTS tc_tv_stt ON tc_tv(stt);
-- kieu: tin | viec | dong (vào, rời nhóm: không tính chưa đọc) | ht (hệ thống gửi, tk_id trống). goc_id: tin gốc của chủ đề. chuyen: JSON nơi lấy tin chuyển tiếp hoặc nút của tin hệ thống
CREATE TABLE IF NOT EXISTS tc_tin(
  id INTEGER PRIMARY KEY AUTOINCREMENT, phong_id INTEGER NOT NULL REFERENCES tc_phong(id), tk_id INTEGER, kieu TEXT NOT NULL DEFAULT 'tin', nd TEXT NOT NULL, goc_id INTEGER,
  ca_nhom INTEGER NOT NULL DEFAULT 0, chuyen TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL, sua TEXT NOT NULL DEFAULT '', xoa TEXT NOT NULL DEFAULT '', khoa TEXT, tim TEXT NOT NULL DEFAULT '', stt INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS tc_tin_phong ON tc_tin(phong_id, id);
CREATE INDEX IF NOT EXISTS tc_tin_stt ON tc_tin(stt);
CREATE INDEX IF NOT EXISTS tc_tin_goc ON tc_tin(goc_id, id) WHERE goc_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS tc_tin_khoa ON tc_tin(tk_id, khoa) WHERE khoa IS NOT NULL;
CREATE TABLE IF NOT EXISTS tc_anh(tin_id INTEGER NOT NULL, so INTEGER NOT NULL, ma TEXT NOT NULL, rong INTEGER NOT NULL, cao INTEGER NOT NULL, PRIMARY KEY(tin_id, so)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tc_anh_ma ON tc_anh(ma);
CREATE TABLE IF NOT EXISTS tc_icon(tin_id INTEGER NOT NULL, icon TEXT NOT NULL, tk_id INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(tin_id, icon, tk_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS tc_nhac(tin_id INTEGER NOT NULL, tk_id INTEGER NOT NULL, PRIMARY KEY(tin_id, tk_id)) WITHOUT ROWID;
-- Người theo dõi một chủ đề, đã đọc tới đâu
CREATE TABLE IF NOT EXISTS tc_chu_de(goc_id INTEGER NOT NULL, tk_id INTEGER NOT NULL, doc_den INTEGER NOT NULL, PRIMARY KEY(goc_id, tk_id)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tc_cd_tk ON tc_chu_de(tk_id);
-- Việc giao trong chat: mỗi người nhận một dòng. nhac: 0 chưa nhắc, 1 đã nhắc trước hạn, 2 đã nhắc quá hạn
CREATE TABLE IF NOT EXISTS tc_viec(
  tin_id INTEGER NOT NULL, tk_id INTEGER NOT NULL, boi INTEGER NOT NULL, han TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '', xong_boi INTEGER, nhac INTEGER NOT NULL DEFAULT 0, lo TEXT NOT NULL DEFAULT '', viec_id INTEGER, PRIMARY KEY(tin_id, tk_id)) WITHOUT ROWID;  -- viec_id: phiếu chi tiết ở giao_viec. lo: mã lần gửi khi một việc giao cho nhiều người ở nhiều cuộc trò chuyện
CREATE INDEX IF NOT EXISTS tc_viec_lo ON tc_viec(lo) WHERE lo<>'';
CREATE INDEX IF NOT EXISTS tc_viec_tk ON tc_viec(tk_id, xong);
CREATE INDEX IF NOT EXISTS tc_viec_han ON tc_viec(han) WHERE xong='' AND nhac<2 AND han<>'';
-- Tin hệ thống nhóm này nhận: ma = mã dự án. ids, luc: việc đã báo và lần báo gần nhất
CREATE TABLE IF NOT EXISTS tc_ht(phong_id INTEGER NOT NULL, ma TEXT NOT NULL, loai TEXT NOT NULL, boi INTEGER NOT NULL, ids TEXT NOT NULL DEFAULT '[]', luc TEXT NOT NULL DEFAULT '', PRIMARY KEY(phong_id, ma, loai)) WITHOUT ROWID;
-- Xóa ở phía mình: chỉ người này thôi thấy tin. stt: để các máy khác của chính người đó cùng ẩn
CREATE TABLE IF NOT EXISTS tc_an(tk_id INTEGER NOT NULL, tin_id INTEGER NOT NULL, stt INTEGER NOT NULL, PRIMARY KEY(tk_id, tin_id)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tc_an_stt ON tc_an(tk_id, stt);
-- Tin ghim đầu phòng, cả phòng cùng thấy. tk_id: người ghim
CREATE TABLE IF NOT EXISTS tc_ghim(tin_id INTEGER PRIMARY KEY, phong_id INTEGER NOT NULL, tk_id INTEGER NOT NULL, luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS tc_ghim_phong ON tc_ghim(phong_id);
"""


def khoi_tao():
    d = nen.db()
    d.executescript(SCHEMA)
    # Cột thêm sau. kq: kết quả ghi lúc đánh dấu xong. dong=1: việc không còn ai theo nên được đóng (viec_ket.py), không phải làm xong, không tính vào điểm. tu_id: chỉ thấy tin có id lớn hơn số này, 0 là thấy hết (người vào từ bản trước). da: mã dự án của nhóm, trống là nhóm chung.
    # moc: tin cuối trước lần gỡ hay đổi dự án gần nhất, người thêm sau đó không bao giờ thấy tin tới mốc này. xem_stt: số thay đổi của dấu đã nhận, đã xem. trich_id: tin được trả lời kèm trích dẫn.
    # khan: tin đánh dấu Khẩn, kêu cả khi người nhận ngoài ca (gio_nghi.py)
    # ngoai: 0 chỉ người trong công ty, 1 có người ngoài, 2 hỗ trợ phần mềm. Mới chuẩn bị chỗ, chưa đường nào đặt khác 0 (xem DOC.md)
    for bang, cot, kieu in (('viec', 'viec_id', 'INTEGER'), ('viec', 'kq', "TEXT NOT NULL DEFAULT ''"), ('viec', 'dong', 'INTEGER NOT NULL DEFAULT 0'), ('tv', 'tu_id', 'INTEGER NOT NULL DEFAULT 0'), ('phong', 'da', "TEXT NOT NULL DEFAULT ''"), ('phong', 'moc', 'INTEGER NOT NULL DEFAULT 0'),
                           ('tv', 'xem_stt', 'INTEGER NOT NULL DEFAULT 0'), ('tin', 'trich_id', 'INTEGER'), ('phong', 'ngoai', 'INTEGER NOT NULL DEFAULT 0'), ('tin', 'khan', 'INTEGER NOT NULL DEFAULT 0'),
                           ('tv', 'doc_stt', 'INTEGER NOT NULL DEFAULT 0'), ('chu_de', 'doc_stt', 'INTEGER NOT NULL DEFAULT 0')):  # doc_stt: số thay đổi của lần xem gần nhất, nhỏ hơn là xem trước
        if cot not in {r['name'] for r in d.execute(f'PRAGMA table_info(tc_{bang})')}:
            d.execute(f'ALTER TABLE tc_{bang} ADD COLUMN {cot} {kieu}')
            if (bang, cot) == ('tv', 'doc_stt'):
                d.execute('UPDATE tc_tv SET doc_stt=xem_stt')  # trước đây chỉ có số chung cho đã nhận, đã xem
    from . import trao_doi_du_an
    trao_doi_du_an.khoi_tao(d)
    d.executescript(xem_link.SCHEMA)
    d.execute('CREATE INDEX IF NOT EXISTS tc_viec_phieu ON tc_viec(viec_id) WHERE viec_id IS NOT NULL')
    d.execute('CREATE INDEX IF NOT EXISTS tc_tv_xem ON tc_tv(xem_stt)')
    d.execute('CREATE INDEX IF NOT EXISTS tc_nhac_tk ON tc_nhac(tk_id,tin_id)')


# ---------- Dùng chung ----------
def stt(d):
    return d.execute('UPDATE tc_dem SET n=n+1 RETURNING n').fetchall()[0][0]


def bo_dau(s):
    s = unicodedata.normalize('NFD', str(s).lower()).replace('đ', 'd')
    return ''.join(c for c in s if not unicodedata.combining(c))


def dau_hoi(ds):
    return ','.join('?' * len(ds))


def trong_phong(uid, pid):
    """Dòng thành viên kèm phòng. Không ở trong phòng thì báo không thấy, để không lộ phòng nào đang có."""
    r = one(nen.db().execute("""SELECT p.id,p.kieu,p.ten,p.cap,p.da,p.moc,p.ngoai,v.truong,v.doc_den,v.nhan_den,v.tu_id FROM tc_tv v JOIN tc_phong p ON p.id=v.phong_id
        WHERE v.phong_id=? AND v.tk_id=? AND v.ra='' AND p.an=0""", (pid, uid)))
    if not r:
        raise Loi('Không thấy cuộc trò chuyện này, hoặc bạn không còn ở trong đó', 404)
    return r


def tin_cua(uid, tid, goc=False):
    """Một tin mà người này xem được. goc=True: nhận cả tin gốc có trước lúc vào nhóm khi họ thấy được ít nhất một trả lời; nội dung gốc vẫn do xep_tin che."""
    r = one(nen.db().execute('SELECT * FROM tc_tin WHERE id=?', (tid,)))
    if not r:
        raise Loi('Không thấy tin này', 404)
    p = trong_phong(uid, r['phong_id'])
    if bi_che(uid, p, [tid]) and not (goc and nen.db().execute(f'SELECT 1 FROM tc_tin t WHERE t.goc_id=? AND {CON_}', (tid, uid)).fetchone()):
        raise Loi('Không thấy tin này', 404)
    return r, p


def bi_che(uid, p, ids):
    """Những tin trong ids có trước lúc người này vào phòng p và không phải việc của chính họ."""
    cu = {i for i in ids if i <= p['tu_id']}
    return cu - {r[0] for r in nen.db().execute(f'SELECT tin_id FROM tc_viec WHERE ? IN(tk_id,boi) AND tin_id IN({dau_hoi(cu)})', (uid, *cu))} if cu else cu


def nguoi_trong(pid, d=None):
    return [r[0] for r in (d or nen.db()).execute("SELECT tk_id FROM tc_tv WHERE phong_id=? AND ra=''", (pid,))]


def ten_nguoi(ids):
    return {r[0]: r[1] for r in nen.db().execute(f'SELECT id,ten FROM tai_khoan WHERE id IN({dau_hoi(ids)})', list(ids))} if ids else {}


def chu_thuong(nd, ten=None):
    """Đổi mã nhắc tên trong tin thành tên người. ten: {id: tên} đã hỏi sẵn khi đổi cả danh sách."""
    ten = ten if ten is not None else ten_nguoi({int(i) for i in NHAC.findall(nd) if i != 'all'})
    return NHAC.sub(lambda m: '@Tất cả' if m[1] == 'all' else '@' + ten.get(int(m[1]), 'người đã xóa'), nd)


def ghi_tin(d, pid, uid, nd, kieu='tin', goc=None, ca_nhom=0, chuyen='', anh=(), khoa=None, trich=None, khan=False):
    """Ghi một tin, gọi bên trong ghi(). trich: id tin được trả lời kèm trích dẫn, người viết tin đó được báo như nhắc tên. Trả (id tin, id những người được nhắc tên)."""
    trong, luc = nguoi_trong(pid, d), bay_gio()
    tid = chen(d, 'tc_tin', dict(phong_id=pid, tk_id=uid, kieu=kieu, nd=nd, goc_id=goc, ca_nhom=int(bool(ca_nhom)), chuyen=chuyen, luc=luc, khoa=khoa, tim=bo_dau(chu_thuong(nd)), stt=stt(d), **({'trich_id': trich} if trich else {}), **({'khan': 1} if khan else {})))
    d.executemany('INSERT INTO tc_anh VALUES(?,?,?,?,?)', [(tid, i, *a) for i, a in enumerate(anh)])
    nhac = ghi_nhac(d, tid, nd, trong, uid, trich)
    if uid:
        from . import viec_phan_hoi
        viec_phan_hoi.tra_loi_chat(d, uid, pid, goc or trich)
    if goc is None or ca_nhom:
        d.execute('UPDATE tc_phong SET cuoi_id=?,cuoi_luc=? WHERE id=?', (tid, luc, pid))
    if uid and kieu != 'dong' and (goc is None or ca_nhom):  # đã trả lời thì coi như đã đọc tới đây
        d.execute('UPDATE tc_tv SET doc_den=?,nhan_den=MAX(nhan_den,?),doc_stt=(SELECT n FROM tc_dem) WHERE phong_id=? AND tk_id=?', (tid, tid, pid, uid))
    if goc:
        chu = d.execute('SELECT tk_id FROM tc_tin WHERE id=?', (goc,)).fetchone()[0]
        d.executemany('INSERT OR IGNORE INTO tc_chu_de(goc_id,tk_id,doc_den) VALUES(?,?,?)', [(goc, i, tid - 1) for i in ({chu} | set(nhac)) - {uid, None}])
        d.execute('INSERT INTO tc_chu_de(goc_id,tk_id,doc_den,doc_stt) VALUES(?,?,?,(SELECT n FROM tc_dem)) ON CONFLICT(goc_id,tk_id) DO UPDATE SET doc_den=excluded.doc_den,doc_stt=excluded.doc_stt', (goc, uid, tid))
        d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (stt(d), goc))
    return tid, nhac


def ghi_nhac(d, tid, nd, trong, uid, trich=None):
    ma = set(NHAC.findall(nd))
    cua = d.execute('SELECT tk_id FROM tc_tin WHERE id=?', (trich,)).fetchone()[0] if trich else None
    ai = sorted((set(trong) if 'all' in ma else set(trong) & ({int(i) for i in ma} | {cua})) - {uid})
    d.execute('DELETE FROM tc_nhac WHERE tin_id=?', (tid,))
    d.executemany('INSERT INTO tc_nhac VALUES(?,?)', [(tid, i) for i in ai])
    return ai


# ---------- Dữ liệu trả về ----------
def xep_tin(ds, uid=0):
    """Dòng tc_tin thành gói gửi cho giao diện, kèm ảnh, icon, chủ đề, việc. Tin đã thu hồi, hoặc uid đã xóa ở phía mình (an=1), không trả nội dung."""
    ids = [r['id'] for r in ds]
    if not ids:
        return []
    d, o = nen.db(), dau_hoi(ids)
    anh, icon, tl, viec = {}, {}, {}, {}
    # an: 1 đã xóa ở phía mình, 2 có trước lúc vào nhóm
    an = {r[0]: r[1] for r in d.execute(f'SELECT t.id,2-EXISTS(SELECT 1 FROM tc_an a WHERE a.tk_id=? AND a.tin_id=t.id) FROM tc_tin t WHERE t.id IN({o}) AND {AN.format("?")}', (uid, *ids, uid))} if uid else {}
    for r in d.execute(f'SELECT tin_id,ma,rong,cao FROM tc_anh WHERE tin_id IN({o}) ORDER BY tin_id,so', ids):
        anh.setdefault(r[0], []).append([r[1], r[2], r[3]])
    # mỗi người một icon trên một tin; tin cũ từng thả nhiều icon thì lấy cái sau cùng
    for r in d.execute(f'SELECT tin_id,icon,tk_id FROM (SELECT *,ROW_NUMBER() OVER(PARTITION BY tin_id,tk_id ORDER BY luc DESC,icon) thu FROM tc_icon WHERE tin_id IN({o})) WHERE thu=1 ORDER BY luc', ids):
        icon.setdefault(r[0], {}).setdefault(r[1], []).append(r[2])
    for r in d.execute(f"SELECT goc_id,COUNT(*),MAX(luc),GROUP_CONCAT(DISTINCT tk_id),MAX(id) FROM tc_tin t WHERE goc_id IN({o}) AND xoa='' AND {CON_} GROUP BY goc_id", (*ids, uid)):
        tl[r[0]] = {'n': r[1], 'luc': r[2], 'ai': [int(i) for i in (r[3] or '').split(',') if i], 'cuoi': r[4], 'doc': {}, 'thu': []}  # thu: mã người theo thứ tự xem, ai xem trước đứng trước
    if tl:
        for r in d.execute(f'SELECT goc_id,tk_id,doc_den FROM tc_chu_de WHERE goc_id IN({dau_hoi(tl)}) ORDER BY doc_stt,tk_id', list(tl)):
            tl[r[0]]['doc'][r[1]] = r[2]
            tl[r[0]]['thu'].append(r[1])
    # mỗi người: [id, lúc xong, ai đánh dấu, mã phiếu, hạn phản hồi nếu còn chờ, kết quả]
    for r in d.execute(f"SELECT w.tin_id,w.tk_id,w.boi,w.han,w.xong,w.xong_boi,w.viec_id,COALESCE(h.han,''),w.kq FROM tc_viec w LEFT JOIN viec_phan_hoi h ON h.loai='chat' AND h.ma=w.tin_id AND h.ai=w.tk_id AND h.tra='' WHERE w.tin_id IN({o}) ORDER BY w.tk_id", ids):
        viec.setdefault(r[0], {'boi': r[2], 'han': r[3], 'ai': []})['ai'].append([r[1], r[4], r[5], r[6], r[7], r[8]])
    if viec:  # người phối hợp và hạn trên phiếu của việc
        for r in d.execute(f"SELECT DISTINCT w.tin_id,n.ma FROM tc_viec w JOIN giao_viec_nguoi n ON n.viec_id=w.viec_id AND n.loai='phoi' WHERE w.tin_id IN({dau_hoi(viec)}) ORDER BY n.ma", list(viec)):
            viec[r[0]].setdefault('phoi', []).append(r[1])
        for r in d.execute(f"SELECT w.tin_id,MAX(v.han) FROM tc_viec w JOIN giao_viec v ON v.id=w.viec_id AND v.bo=0 WHERE w.tin_id IN({dau_hoi(viec)}) GROUP BY 1", list(viec)):
            viec[r[0]]['han_phieu'] = r[1]
    if any('"chu": 1' in (r['chuyen'] or '') for r in ds):  # nút chỉ dành cho Chủ hệ thống, ví dụ Chọn người: người khác không nhận được
        from . import so_yeu_cau
        if not so_yeu_cau.duoc_xem(nen.one(d.execute('SELECT * FROM tai_khoan WHERE id=?', (uid,)))):
            ds = [{**r, 'chuyen': ''} if '"chu": 1' in (r['chuyen'] or '') else r for r in ds]
    trich, link = _trich(d, uid, {r['trich_id'] for r in ds if r['trich_id']}), xem_link.cua_tin(ds, uid)
    kq = []
    for r in ds:
        i = {k: r[k] for k in ('id', 'tk_id', 'kieu', 'nd', 'luc', 'chuyen', 'sua', 'goc_id', 'ca_nhom', 'khoa', 'stt', 'khan') if r[k]} | {'p': r['phong_id'], 'tk_id': r['tk_id']}
        if r['xoa'] or r['id'] in an:
            i = {k: v for k, v in i.items() if k not in ('nd', 'chuyen', 'sua', 'khoa', 'khan')} | ({'xoa': 1} if r['xoa'] else {}) | ({'an': an[r['id']]} if r['id'] in an else {})
        else:
            i |= {k: v[r['id']] for k, v in (('anh', anh), ('icon', icon), ('viec', viec), ('lk', link)) if r['id'] in v} | ({'trich': trich[r['trich_id']]} if r['trich_id'] in trich else {})
        kq.append(i | ({'tl': tl[r['id']]} if r['id'] in tl else {}))
    return kq


def _trich(d, uid, ids):
    """{id: đoạn trích} của các tin được trả lời. Tin đã thu hồi (xoa), người xem đã xóa hoặc có trước lúc họ vào nhóm (an) thì không có nội dung."""
    if not ids:
        return {}
    ds = d.execute(f"""SELECT t.id,t.tk_id,t.kieu,SUBSTR(t.nd,1,200) nd,t.xoa,{AN.format('?')} an,(SELECT COUNT(*) FROM tc_anh a WHERE a.tin_id=t.id) so,(SELECT a.ma FROM tc_anh a WHERE a.tin_id=t.id ORDER BY a.so LIMIT 1) ma
        FROM tc_tin t WHERE t.id IN({dau_hoi(ids)})""", (uid, *ids))
    return {r['id']: {'id': r['id']} | ({'an': 1} if r['an'] else {'tk_id': r['tk_id'], 'xoa': 1} if r['xoa'] else {'tk_id': r['tk_id'], 'kieu': r['kieu'], 'nd': r['nd'], 'so': r['so'], 'ma': r['ma'] or ''}) for r in ds}


def xep_phong(uid, ids=None):
    """Các phòng của một người (hoặc chỉ những phòng trong ids): tin cuối, số chưa đọc, ai đã nhận, đã xem tới đâu."""
    d = nen.db()
    ds = rows(d.execute(f"""SELECT p.id,p.kieu,p.ten,p.mo_ta,p.da,(SELECT ten FROM du_an WHERE ma=p.da) da_ten,p.tao_boi,p.cuoi_id,p.cuoi_luc,p.tao,p.ngoai,v.truong,v.tat,v.ghim,v.doc_den FROM tc_tv v JOIN tc_phong p ON p.id=v.phong_id
        WHERE v.tk_id=? AND v.ra='' AND p.an=0 {'' if ids is None else f'AND p.id IN({dau_hoi(ids)})'}""", (uid, *(ids or ()))))
    if not ds:
        return []
    from .trao_doi_du_an import du_an_ten, nhac_toi
    da = du_an_ten()
    for p in ds:
        if p['kieu'] == 'nhom' and not p['da'] and (n := nhac_toi(p['ten'], da)):
            p['nen'] = n
    pid = [p['id'] for p in ds]
    o = dau_hoi(pid)
    tv, chua, cuoi, ht, ghim = {}, {}, {}, {}, {}
    for r in d.execute(f"SELECT phong_id,tk_id,truong,nhan_den,doc_den,doc_stt FROM tc_tv WHERE phong_id IN({o}) AND ra=''", pid):
        tv.setdefault(r[0], []).append([r[1], r[2], r[3], r[4], r[5]])
    for r in d.execute(f"""SELECT t.phong_id,COUNT(*) FROM tc_tv v JOIN tc_phong p ON p.id=v.phong_id JOIN tc_tin t ON t.phong_id=v.phong_id AND t.id>{DOC}
            WHERE v.tk_id=? AND v.phong_id IN({o}) AND t.xoa='' AND t.kieu<>'dong' AND t.tk_id IS NOT v.tk_id AND {CHINH} AND {CON} GROUP BY 1""", (uid, *pid)):
        chua[r[0]] = r[1]
    nhac = {p: n for p, n, _ in _nhac_chua(d, uid)}
    for r in d.execute(f"""SELECT t.phong_id,t.id,t.tk_id,t.kieu,SUBSTR(t.nd,1,160) nd,t.luc,t.xoa,(SELECT COUNT(*) FROM tc_anh a WHERE a.tin_id=t.id) anh
            FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.tk_id=? JOIN tc_tin t ON t.id=CASE WHEN p.cuoi_id<=v.tu_id OR EXISTS(SELECT 1 FROM tc_an a WHERE a.tk_id=v.tk_id AND a.tin_id=p.cuoi_id)
                THEN (SELECT t.id FROM tc_tin t WHERE t.phong_id=p.id AND {CHINH} AND {CON} ORDER BY t.id DESC LIMIT 1) ELSE p.cuoi_id END WHERE p.id IN({o})""", (uid, *pid)):
        cuoi[r[0]] = {'id': r[1], 'tk_id': r[2], 'kieu': r[3], 'nd': '' if r[6] else r[4], 'luc': r[5], 'xoa': int(bool(r[6])), 'anh': r[7]}
    for r in d.execute(f'SELECT phong_id,ma,loai FROM tc_ht WHERE phong_id IN({o})', pid):
        ht.setdefault(r[0], []).append([r[1], r[2]])
    for r in d.execute(f"""SELECT g.phong_id,t.id,t.tk_id,t.kieu,SUBSTR(t.nd,1,160),t.luc,(SELECT COUNT(*) FROM tc_anh a WHERE a.tin_id=t.id),g.tk_id FROM tc_ghim g JOIN tc_tin t ON t.id=g.tin_id AND t.xoa=''
            WHERE g.phong_id IN({o}) AND {CON_} ORDER BY g.luc DESC,t.id DESC""", (*pid, uid)):
        ghim.setdefault(r[0], []).append({'id': r[1], 'tk_id': r[2], 'kieu': r[3], 'nd': r[4], 'luc': r[5], 'anh': r[6], 'boi': r[7]})
    return [p | {'tv': tv.get(p['id'], []), 'chua': chua.get(p['id'], 0), 'nhac': nhac.get(p['id'], 0), 'cuoi': cuoi.get(p['id']), 'ht': ht.get(p['id'], []), 'tin_ghim': ghim.get(p['id'], [])} for p in ds]


def _nhac_chua(d, uid):
    """[(phòng, số tin nhắc tên chưa đọc, phòng có tắt báo)]: đi từ các lần được nhắc nên không bỏ sót dù nhóm đã trôi rất xa."""
    return d.execute(f"""SELECT t.phong_id,COUNT(*),v.tat FROM tc_nhac n CROSS JOIN tc_tin t ON t.id=n.tin_id JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=n.tk_id AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
        WHERE n.tk_id=? AND n.tin_id>(SELECT COALESCE(MIN(m.doc_den),0) FROM tc_tv m WHERE m.tk_id=n.tk_id AND m.ra='') AND t.id>v.doc_den AND t.xoa='' AND {CHINH} AND {CON} GROUP BY 1""", (uid,)).fetchall()


def so_chua(uid):
    """CROSS JOIN: đi từ chủ đề, việc của người này, không để SQLite đọc hết tin trong phòng. Số hiện trên menu: tin chưa đọc ở phòng không tắt báo, thêm tin nhắc tên ở phòng đã tắt; và số chủ đề có trả lời mới."""
    d = nen.db()
    a = d.execute(f"""SELECT COUNT(*) FROM tc_tv v JOIN tc_phong p ON p.id=v.phong_id AND p.an=0 JOIN tc_tin t ON t.phong_id=v.phong_id AND t.id>{DOC}
        WHERE v.tk_id=? AND v.ra='' AND v.tat=0 AND t.xoa='' AND t.kieu<>'dong' AND t.tk_id IS NOT v.tk_id AND {CHINH} AND {CON}""", (uid,)).fetchone()
    b = d.execute(f"""SELECT COUNT(DISTINCT c.goc_id) FROM tc_chu_de c CROSS JOIN tc_tin t ON t.goc_id=c.goc_id AND t.id>c.doc_den AND t.xoa='' AND t.tk_id IS NOT c.tk_id
        JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=c.tk_id AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0 WHERE c.tk_id=? AND {CON}""", (uid,)).fetchone()
    c = d.execute("SELECT COUNT(*) FROM tc_viec w CROSS JOIN tc_tin t ON t.id=w.tin_id AND t.xoa='' JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=w.tk_id AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0 WHERE w.tk_id=? AND w.xong='' AND w.viec_id IS NULL", (uid,)).fetchone()
    m = _nhac_chua(d, uid)
    return {'chua': a[0] + sum(n for _, n, tat in m if tat), 'nhac': sum(n for _, n, _ in m), 'chu_de': b[0], 'viec': c[0]}
