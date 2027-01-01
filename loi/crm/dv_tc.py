"""Trợ lý chuyên môn của dự án Dịch vụ: bảng dữ liệu, bộ skill, kho bối cảnh, mức trần. API ở api_dv_tc.py.

Tệp khác trong phần này: dv_tc_goi (nhập gói), dv_tc_lenh (soạn lệnh, nơi duy nhất đọc bối cảnh để gửi ra AI), dv_tc_cong (các cổng), dv_tc_chay (chạy các luồng),
dv_tc_luot (lượt làm, duyệt), dv_tc_may (CRM tự soi), dv_tc_phien (khóa cho phiên Claude Code), dv_tc_mo (tự mở phiên khi có việc), dv_tc_chuoi và dv_tc_bang (nối bước giữa các vai), dv_tc_noi (Trung tâm giao việc sang). Nội dung skill, bối cảnh do quản lý nhập vào CSDL, không nằm trong mã.
Bối cảnh mat=1 là nội bộ: không gửi ra AI ở bất kỳ cổng nào, trừ khi quản lý bật cho_ai cho đúng tệp đó."""
import json
import re

from . import core, dv_mkt as M, quyen
from .core import Loi, bay_gio, chen, chuoi, doc_int, nhat_ky, one, rows, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_tc_skill(id INTEGER PRIMARY KEY, ma TEXT NOT NULL, ten TEXT NOT NULL, tang TEXT NOT NULL DEFAULT 'lam', vai_tro TEXT NOT NULL DEFAULT '', viec_mau TEXT NOT NULL DEFAULT '[]', dau_vao TEXT NOT NULL DEFAULT '[]',
  huong_dan TEXT NOT NULL DEFAULT '', dau_ra TEXT NOT NULL DEFAULT '', ctx TEXT NOT NULL DEFAULT '[]', ban INTEGER NOT NULL DEFAULT 1, bat INTEGER NOT NULL DEFAULT 1, boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_tc_ctx(id INTEGER PRIMARY KEY, ma TEXT NOT NULL, ten TEXT NOT NULL, noi_dung TEXT NOT NULL DEFAULT '', mat INTEGER NOT NULL DEFAULT 1, cho_ai INTEGER NOT NULL DEFAULT 0, ghi_chu TEXT NOT NULL DEFAULT '',
  ban INTEGER NOT NULL DEFAULT 1, boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_tc_ban(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, doi_id INTEGER NOT NULL, ban INTEGER NOT NULL, nd TEXT NOT NULL, boi INTEGER, luc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dv_tc_luot(id INTEGER PRIMARY KEY, skill_id INTEGER NOT NULL, skill_ban INTEGER NOT NULL, de TEXT NOT NULL, dau_vao TEXT NOT NULL DEFAULT '{}', so_luong INTEGER NOT NULL DEFAULT 3, cong_lam TEXT NOT NULL, cong_kiem TEXT NOT NULL, hm_id INTEGER,
  tt TEXT NOT NULL DEFAULT 'cho_ai', vong INTEGER NOT NULL DEFAULT 1, diem INTEGER, loi_nang INTEGER NOT NULL DEFAULT 0, lech INTEGER NOT NULL DEFAULT 0, nguoi INTEGER, duyet_id INTEGER, bai_id INTEGER, tri_id INTEGER, chuoi_id INTEGER, chuoi_buoc INTEGER, truoc_id INTEGER,
  created TEXT NOT NULL, updated TEXT NOT NULL, xong TEXT NOT NULL DEFAULT '', mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_tc_vong(luot_id INTEGER NOT NULL, so INTEGER NOT NULL, gop_y TEXT NOT NULL DEFAULT '', khach INTEGER NOT NULL DEFAULT 0, may TEXT NOT NULL DEFAULT '', mo TEXT NOT NULL DEFAULT '', PRIMARY KEY(luot_id, so)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_tc_buoc(id INTEGER PRIMARY KEY, luot_id INTEGER NOT NULL, vong INTEGER NOT NULL, k TEXT NOT NULL, cong TEXT NOT NULL, model TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT 'cho', bat_dau TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '',
  loi TEXT NOT NULL DEFAULT '', md TEXT NOT NULL DEFAULT '', sua_gi TEXT NOT NULL DEFAULT '', kiem TEXT NOT NULL DEFAULT '', goi_id INTEGER, thu INTEGER NOT NULL DEFAULT 0, thu_luc TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS dv_tc_goi(id INTEGER PRIMARY KEY, buoc_id INTEGER NOT NULL, luot_id INTEGER NOT NULL, vong INTEGER NOT NULL, ngay TEXT NOT NULL, cong TEXT NOT NULL, model TEXT NOT NULL, tt TEXT NOT NULL DEFAULT 'dang', vao INTEGER NOT NULL DEFAULT 0, ra INTEGER NOT NULL DEFAULT 0,
  usd REAL, luc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dv_tc_chuoi(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, dau INTEGER NOT NULL DEFAULT 0, buoc INTEGER NOT NULL DEFAULT 0, luot_id INTEGER, de TEXT NOT NULL, vao TEXT NOT NULL DEFAULT '{}',
  tt TEXT NOT NULL DEFAULT 'chay', ly TEXT NOT NULL DEFAULT '', nguoi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dv_tc_yc(ma_gui TEXT PRIMARY KEY, bam TEXT NOT NULL, luot_id INTEGER NOT NULL, chuoi_id INTEGER, kq TEXT NOT NULL, luc TEXT NOT NULL) WITHOUT ROWID;
CREATE UNIQUE INDEX IF NOT EXISTS dvtcs_ma ON dv_tc_skill(ma);
CREATE UNIQUE INDEX IF NOT EXISTS dvtcx_ma ON dv_tc_ctx(ma);
CREATE INDEX IF NOT EXISTS dvtcb_doi ON dv_tc_ban(loai, doi_id, ban);
CREATE INDEX IF NOT EXISTS dvtcl_tt ON dv_tc_luot(tt, id);
CREATE INDEX IF NOT EXISTS dvtcl_nguoi ON dv_tc_luot(nguoi, id);
CREATE INDEX IF NOT EXISTS dvtcl_skill ON dv_tc_luot(skill_id, id);
CREATE INDEX IF NOT EXISTS dvtcu_luot ON dv_tc_buoc(luot_id, vong, id);
CREATE INDEX IF NOT EXISTS dvtcu_tt ON dv_tc_buoc(tt, cong);
CREATE INDEX IF NOT EXISTS dvtcg_ngay ON dv_tc_goi(ngay);
CREATE INDEX IF NOT EXISTS dvtcg_luot ON dv_tc_goi(luot_id);
CREATE INDEX IF NOT EXISTS dvtcc_tt ON dv_tc_chuoi(tt, id);
"""
# cột thêm vào bảng cũ nên chỉ mục tạo sau, xem core.mo_db. Một bước của chuỗi chỉ có đúng một lượt, dù hai luồng cùng mở
core.CHI_MUC += """
CREATE UNIQUE INDEX IF NOT EXISTS dvtcl_chuoi ON dv_tc_luot(chuoi_id, chuoi_buoc) WHERE chuoi_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvtcu_thu ON dv_tc_buoc(thu_luc) WHERE thu_luc<>'';
"""
TANG = {'dieu_phoi': 'Điều phối', 'lam': 'Thực thi', 'kiem': 'Kiểm duyệt'}
DAI_CTX, DAI_HD, SO_MUC = 60_000, 60_000, 200  # chữ cái một tệp bối cảnh, một phần hướng dẫn; số skill, số tệp tối đa
MA = re.compile(r'[a-z0-9][a-z0-9_-]{0,59}')
O_SKILL = ('ten', 'tang', 'vai_tro', 'viec_mau', 'dau_vao', 'huong_dan', 'dau_ra', 'ctx')  # đổi một trong các ô này là lên phiên bản mới
O_CTX = ('ten', 'noi_dung', 'mat', 'ghi_chu')
JS = ('viec_mau', 'dau_vao', 'ctx')
MAC_DINH = {'tran_lan': 40, 'tran_usd': 5, 'nguong': 85, 'cong': {}}
gon = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))  # noqa: E731


def la_ql(x):
    """Sửa skill, bối cảnh, khóa, trần chi: chỉ vai Quản lý dự án."""
    return x.user['role'] == 'quanly'


def can_ql(x):
    if not la_ql(x):
        raise Loi('Chỉ quản lý dự án làm được việc này', 403)


# ---------- Mức trần, cổng: một dòng trong settings, không có khóa ----------
def cai(db):
    r = db.execute("SELECT value FROM settings WHERE key='dv_tc'").fetchone()
    return MAC_DINH | (json.loads(r[0]) if r else {})


def luu_cai(db, **moi):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('dv_tc',?)", (gon(cai(db) | moi),))


def dat_tran(x, b):
    """{tran_lan, tran_usd, nguong}"""
    can_ql(x)
    c = cai(x.db)
    usd = M.so_thuc(b.get('tran_usd', c['tran_usd']), 'Trần USD mỗi ngày', 500)
    d = dict(tran_lan=doc_int(b.get('tran_lan', c['tran_lan']), 'Số lượt mỗi ngày', 0, 1000), tran_usd=usd or 0, nguong=doc_int(b.get('nguong', c['nguong']), 'Điểm đạt', 50, 100))
    if (d['tran_lan'], d['tran_usd']) != (c['tran_lan'], c['tran_usd']):  # điểm đạt thì quản lý vẫn tự đặt
        quyen.can_tien(x)
    luu_cai(x.db, **d)
    nhat_ky(x.db, x.user['id'], 'Sửa mức dùng Trợ lý chuyên môn', f"{d['tran_lan']} lượt, {d['tran_usd']} USD mỗi ngày, đạt từ {d['nguong']} điểm")


# ---------- Đọc dữ liệu vào ----------
def doc_ma(v, ten='Mã'):
    if not isinstance(v, str) or not MA.fullmatch(v):
        raise Loi(f'{ten} chỉ gồm chữ thường không dấu, số, gạch nối, tối đa 60 ký tự')
    return v


def doc_dai(v, ten, dai):
    if v is not None and not isinstance(v, str):
        raise Loi(f'{ten} phải là chữ')
    s = (v or '').replace('\r\n', '\n').replace('\0', '').strip()
    if len(s) > dai:
        raise Loi(f'{ten} dài {len(s):,} chữ, tối đa {dai:,}'.replace(',', '.'))
    return s


def _ds(v, ten, cao):
    if not isinstance(v or [], list) or len(v or []) > cao:
        raise Loi(f'{ten} phải là danh sách, tối đa {cao} dòng')
    return v or []


def doc_skill(b):
    """Các ô của một skill, đã kiểm kiểu và độ dài. Ô không gửi thì trống."""
    vao = []
    for o in _ds(b.get('dau_vao'), 'Đầu vào', 20):
        if not isinstance(o, dict) or not isinstance(o.get('k'), str) or not re.fullmatch(r'\w{1,40}', o['k'], re.A):
            raise Loi('Mỗi ô đầu vào cần một khóa không dấu, tối đa 40 ký tự')
        vao.append(dict(k=o['k'], ten=doc_dai(o.get('ten'), 'Tên ô đầu vào', 120) or o['k'], goi_y=doc_dai(o.get('goi_y'), 'Gợi ý', 500), bat_buoc=bool(o.get('bat_buoc'))))
    if len({o['k'] for o in vao}) != len(vao):
        raise Loi('Có hai ô đầu vào trùng khóa')
    d = dict(ten=doc_dai(b.get('ten'), 'Tên skill', 120), tang=M.doc_chon(b.get('tang') or 'lam', TANG, 'Tầng'), vai_tro=doc_dai(b.get('vai_tro'), 'Vai trò', 1000), huong_dan=doc_dai(b.get('huong_dan'), 'Hướng dẫn', DAI_HD), dau_ra=doc_dai(b.get('dau_ra'), 'Đầu ra', 8000),
             viec_mau=[s for v in _ds(b.get('viec_mau'), 'Việc mẫu', 20) if (s := doc_dai(v, 'Việc mẫu', 500))], dau_vao=vao, ctx=list(dict.fromkeys(doc_ma(m, 'Mã bối cảnh') for m in _ds(b.get('ctx'), 'Bối cảnh', 60))))
    if not d['ten'] or not d['huong_dan']:
        raise Loi('Skill phải có tên và phần hướng dẫn')
    return d | {k: gon(d[k]) for k in JS}


def _co(v):
    return int(v in (True, 1, '1'))


def doc_ctx(b, mat=1):
    """mat: dùng khi không gửi ô mat. Không rõ thì coi là nội bộ."""
    d = dict(ten=doc_dai(b.get('ten'), 'Tên tệp', 160), noi_dung=doc_dai(b.get('noi_dung'), 'Nội dung', DAI_CTX), mat=_co(b['mat']) if b.get('mat') is not None else mat, ghi_chu=doc_dai(b.get('ghi_chu'), 'Ghi chú', 1000))
    if not d['ten'] or not d['noi_dung']:
        raise Loi('Tệp bối cảnh phải có tên và nội dung')
    return d


# ---------- Ghi, có phiên bản ----------
def ghi(db, loai, cu, ma, d, uid, them=None):
    """Thêm, hoặc sửa thành phiên bản mới và cất bản cũ. them: ô không tính vào phiên bản (bat, cho_ai). -> (id, 'them'|'sua'|'giu')."""
    bang, o, luc = ('dv_tc_skill', O_SKILL, bay_gio()) if loai == 'skill' else ('dv_tc_ctx', O_CTX, bay_gio())
    if not cu:
        if db.execute(f'SELECT COUNT(*) FROM {bang}').fetchone()[0] >= SO_MUC:
            raise Loi(f'Đã đủ {SO_MUC} mục. Sửa mục đang có thay vì thêm mới')
        return chen(db, bang, d | (them or {}) | dict(ma=ma, boi=uid, created=luc, updated=luc)), 'them'
    doi = {k: v for k, v in (d | (them or {})).items() if v != cu[k]}
    if not doi:
        return cu['id'], 'giu'
    if set(doi) & set(o):
        chen(db, 'dv_tc_ban', dict(loai=loai, doi_id=cu['id'], ban=cu['ban'], nd=gon({k: cu[k] for k in o}), boi=cu['boi'], luc=cu['updated']))
        doi |= dict(ban=cu['ban'] + 1, boi=uid)
    sua(db, bang, cu['id'], doi | dict(updated=luc))
    return cu['id'], 'sua'


def lay(db, loai, ma):
    bang, ten = ('dv_tc_skill', 'skill') if loai == 'skill' else ('dv_tc_ctx', 'tệp bối cảnh')
    r = one(db.execute(f'SELECT * FROM {bang} WHERE ma=?', (chuoi(ma, 60),)))
    if not r:
        raise Loi(f'Không có {ten} này', 404)
    return r


def _tim(x, loai, b):
    """Bản đang có (None là thêm mới), sau khi kiểm hai người sửa cùng lúc."""
    can_ql(x)
    ma = doc_ma(b.get('ma'))
    cu = one(x.db.execute(f"SELECT * FROM {'dv_tc_skill' if loai == 'skill' else 'dv_tc_ctx'} WHERE ma=?", (ma,)))
    if cu and b.get('ban') is not None and doc_int(b['ban'], 'Phiên bản') != cu['ban']:
        raise Loi('Mục này vừa có bản mới. Mở lại để xem', 409)
    return ma, cu


def _tron(cu, b, o):
    """Ô không gửi thì giữ như bản đang có."""
    return {k: json.loads(cu[k]) if k in JS else cu[k] for k in o} | {k: b[k] for k in o if k in b} if cu else b


def luu_skill(x, b):
    """{ma, ten, tang, vai_tro, viec_mau, dau_vao, huong_dan, dau_ra, ctx, bat, ban?} -> {ma, ban}. Chỉ gửi {ma, bat} là bật, tắt."""
    ma, cu = _tim(x, 'skill', b)
    if x.db.execute('SELECT 1 FROM dv_tc_skill WHERE ma<>? AND bo_dau(ten)=bo_dau(?)', (ma, chuoi(b.get('ten'), 120))).fetchone():
        raise Loi('Đã có skill tên này. Mở ra sửa, đừng thêm bản thứ hai')
    ghi(x.db, 'skill', cu, ma, doc_skill(_tron(cu, b, O_SKILL)), x.user['id'], dict(bat=_co(b.get('bat', cu['bat'] if cu else 1))))
    r = lay(x.db, 'skill', ma)
    nhat_ky(x.db, x.user['id'], 'Sửa skill trợ lý' if cu else 'Thêm skill trợ lý', f"{r['ten']}, bản {r['ban']}")
    return dict(ma=ma, ban=r['ban'])


def luu_ctx(x, b):
    """{ma, ten, noi_dung, mat, ghi_chu, cho_ai, ban?} -> {ma, ban}. Tệp vừa thành nội bộ mà không nói rõ cho_ai thì thôi cho AI đọc."""
    ma, cu = _tim(x, 'ctx', b)
    d = doc_ctx(_tron(cu, b, O_CTX))
    giu = cu['cho_ai'] if cu and cu['mat'] and d['mat'] else 0
    cho = _co(b.get('cho_ai', giu)) if d['mat'] else 0
    ghi(x.db, 'ctx', cu, ma, d, x.user['id'], dict(cho_ai=cho))
    r = lay(x.db, 'ctx', ma)
    nhat_ky(x.db, x.user['id'], 'Sửa bối cảnh trợ lý' if cu else 'Thêm bối cảnh trợ lý', f"{r['ten']}, bản {r['ban']}" + (', nội bộ' + (', đang cho AI đọc' if cho else '') if r['mat'] else ''))
    return dict(ma=ma, ban=r['ban'])


# ---------- Đọc ----------
def _ban_cu(db, loai, id_):
    return rows(db.execute("SELECT b.ban,b.luc,COALESCE(u.name,'') ten_nguoi FROM dv_tc_ban b LEFT JOIN users u ON u.id=b.boi WHERE b.loai=? AND b.doi_id=? ORDER BY b.ban DESC LIMIT 100", (loai, id_)))


def mot(x, loai):
    """?ma= &ban=<bản cũ>. Tệp nội bộ chỉ quản lý đọc được nội dung."""
    db, r = x.db, lay(x.db, loai, x.q.get('ma'))
    if x.q.get('ban') and doc_int(x.q['ban'], 'Phiên bản') != r['ban']:
        cu = one(db.execute('SELECT ban,nd,luc FROM dv_tc_ban WHERE loai=? AND doi_id=? AND ban=?', (loai, r['id'], doc_int(x.q['ban'], 'Phiên bản'))))
        if not cu:
            raise Loi('Không có phiên bản này', 404)
        kin = loai == 'ctx' and r['mat']  # nay là nội bộ thì bản cũ cũng là nội bộ
        r |= json.loads(cu['nd']) | dict(ban=cu['ban'], updated=cu['luc'])
        if kin:
            r['mat'] = 1
    if loai == 'skill':
        r |= {k: json.loads(r[k]) for k in JS}
    elif r['mat'] and not la_ql(x):
        raise Loi('Đây là tệp nội bộ, chỉ quản lý dự án xem được', 403)
    return r | dict(ban_cu=_ban_cu(db, loai, r['id']))


def ds_ctx(x):
    """Danh sách tệp, không kèm nội dung. dai: số chữ; dung: số skill đang dùng."""
    ql = la_ql(x)
    ds = rows(x.db.execute("""SELECT c.ma,c.ten,c.mat,c.cho_ai,c.ghi_chu,c.ban,c.updated,length(c.noi_dung) dai,(SELECT COUNT(*) FROM dv_tc_skill s WHERE EXISTS(SELECT 1 FROM json_each(s.ctx) j WHERE j.value=c.ma)) dung
        FROM dv_tc_ctx c ORDER BY c.ten,c.id LIMIT ?""", (SO_MUC,)))
    return {'ds': [r if ql or not r['mat'] else r | {'ghi_chu': ''} for r in ds], 'sua': ql}


def ds_skill(x):
    """Người dùng thường chỉ thấy skill đang bật."""
    db, ctx = x.db, {r['ma']: dict(r) for r in x.db.execute('SELECT ma,ten,mat,cho_ai FROM dv_tc_ctx')}
    dem = dict(db.execute('SELECT skill_id,COUNT(*) FROM dv_tc_luot GROUP BY 1').fetchall())
    ra = []
    for r in rows(db.execute(f"SELECT id,ma,ten,tang,vai_tro,viec_mau,dau_vao,dau_ra,ctx,ban,bat FROM dv_tc_skill{'' if la_ql(x) else ' WHERE bat=1'} ORDER BY CASE tang WHEN 'dieu_phoi' THEN 0 WHEN 'lam' THEN 1 ELSE 2 END,ten,id")):
        r |= {k: json.loads(r[k]) for k in JS} | dict(dem=dem.get(r['id'], 0))
        r['ctx'] = [ctx[m] for m in r['ctx'] if m in ctx]
        del r['id']
        ra.append(r)
    return ra
