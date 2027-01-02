"""Hợp tác hai bên của dự án Dịch vụ: bảng dữ liệu và hàm dùng chung cho người phía khách, yêu cầu (dv_yc.py), hợp đồng và điều khoản (dv_hd.py), chỉ số nhiều kỳ (dv_ky.py), cổng đối tác (dv_cong.py).

Hai bên: 'hp' là công ty mình, 'khach' là doanh nghiệp thuê. Người phía khách nằm ở dv_dt, KHÔNG phải users: họ không đăng nhập được vào dự án, chỉ vào cổng đối tác.
chia=1: khách thấy ở cổng đối tác. Mặc định 0, phải bấm chia từng mục. Mọi thứ trả cho khách đi qua dv_cong.py, nơi khai rõ từng cột được trả."""
import datetime as dt

from . import core, dv_ben_khach, dv_mkt as M
from .core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, hom_nay, one, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_dt(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, chuc TEXT NOT NULL DEFAULT '', vai TEXT NOT NULL DEFAULT 'xem', phan TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL,
  bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_ph(hm_id INTEGER NOT NULL, loai TEXT NOT NULL, ai INTEGER NOT NULL, PRIMARY KEY(hm_id, loai, ai)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_yc(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', nhom TEXT NOT NULL DEFAULT '', mong TEXT NOT NULL DEFAULT '', hen TEXT NOT NULL DEFAULT '', uu INTEGER NOT NULL DEFAULT 0,
  dt_id INTEGER, xl_id INTEGER, tt INTEGER NOT NULL DEFAULT 0, pham_vi TEXT NOT NULL DEFAULT '', dk_id INTEGER, hm_id INTEGER, tra_loi TEXT NOT NULL DEFAULT '', tra_han TEXT NOT NULL DEFAULT '', tra_luc TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_hd(id INTEGER PRIMARY KEY, loai TEXT NOT NULL DEFAULT 'hd', cha_id INTEGER, so TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL, ky TEXT NOT NULL DEFAULT '', tu TEXT NOT NULL DEFAULT '', den TEXT NOT NULL DEFAULT '',
  bao_truoc INTEGER NOT NULL DEFAULT 30, tt INTEGER NOT NULL DEFAULT 0, tien INTEGER, link TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', lam_id INTEGER, chia INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_dk(id INTEGER PRIMARY KEY, hd_id INTEGER NOT NULL, so TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', nhom TEXT NOT NULL DEFAULT 'khac', ben TEXT NOT NULL DEFAULT 'hp', lam_id INTEGER, dt_id INTEGER,
  chu_ky TEXT NOT NULL DEFAULT '', han TEXT NOT NULL DEFAULT '', sl REAL, don_vi TEXT NOT NULL DEFAULT '', thay_id INTEGER, chia INTEGER NOT NULL DEFAULT 0, thu_tu INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_dk_ky(dk_id INTEGER NOT NULL, ky TEXT NOT NULL, cam REAL, giao REAL, nhan REAL, bang TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER, dt_id INTEGER, luc TEXT NOT NULL, nhan_luc TEXT NOT NULL DEFAULT '', PRIMARY KEY(dk_id, ky)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_dot(id INTEGER PRIMARY KEY, hd_id INTEGER NOT NULL, ten TEXT NOT NULL, tien INTEGER, han TEXT NOT NULL DEFAULT '', can TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_cs(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, loai TEXT NOT NULL DEFAULT 'muc_tieu', cong_thuc TEXT NOT NULL DEFAULT '', nguon TEXT NOT NULL DEFAULT '', ben TEXT NOT NULL DEFAULT 'hp', dk_id INTEGER, chia INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_cs_muc(cs_id INTEGER NOT NULL, ky TEXT NOT NULL, muc REAL NOT NULL, boi INTEGER, luc TEXT NOT NULL, PRIMARY KEY(cs_id, ky)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_nhac(id INTEGER PRIMARY KEY, dot_id INTEGER NOT NULL, ngay TEXT NOT NULL, cach TEXT NOT NULL, dt_id INTEGER, hen TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER, luc TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_vuot(loai TEXT NOT NULL, doi_id INTEGER NOT NULL, ky TEXT NOT NULL DEFAULT '', quyet TEXT NOT NULL, ly_do TEXT NOT NULL, so REAL NOT NULL DEFAULT 0, boi INTEGER, luc TEXT NOT NULL, PRIMARY KEY(loai, doi_id, ky)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS dvnh_dot ON dv_nhac(dot_id, id);
CREATE INDEX IF NOT EXISTS dvyc_tt ON dv_yc(bo, tt, id);
CREATE INDEX IF NOT EXISTS dvhd_cha ON dv_hd(cha_id, id);
CREATE INDEX IF NOT EXISTS dvdk_hd ON dv_dk(hd_id, bo, thu_tu);
CREATE INDEX IF NOT EXISTS dvdo_hd ON dv_dot(hd_id, han);
CREATE INDEX IF NOT EXISTS dvph_ai ON dv_ph(loai, ai);
"""
core.CHI_MUC += """
CREATE INDEX IF NOT EXISTS dvh_dtlam ON dv_hm(dt_lam) WHERE dt_lam IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvh_dtduyet ON dv_hm(dt_duyet) WHERE dt_duyet IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvh_dk ON dv_hm(dk_id) WHERE dk_id IS NOT NULL;
"""
M.BANG |= {'dt': ('dv_dt', 'người phía khách'), 'yc': ('dv_yc', 'yêu cầu'), 'hd': ('dv_hd', 'hợp đồng'), 'dk': ('dv_dk', 'điều khoản'), 'dot': ('dv_dot', 'đợt thanh toán'), 'cs': ('dv_cs', 'chỉ số')}

BEN = ('hp', 'khach')
# Vai phía khách: (tên, giải thích, được duyệt, được làm việc và gửi yêu cầu)
VAI = {'quyet': ('Người quyết định', 'Duyệt mọi hạng mục chia cho khách, xem hợp đồng', 1, 1), 'dau_moi': ('Đầu mối', 'Gửi yêu cầu, duyệt, phân việc phía khách', 1, 1),
       'duyet': ('Người duyệt chuyên môn', 'Chỉ duyệt hạng mục có tên mình', 1, 0), 'lam': ('Đội nội bộ của khách', 'Làm việc được giao, gửi yêu cầu', 0, 1), 'xem': ('Chỉ xem', 'Xem phần đã chia, không bấm được gì', 0, 0)}
# Kỳ: tuần ISO 2026-W52, tháng 2026-12, quý 2026-Q4, năm 2026
CHU_KY = {'': 'Một lần', 'tuan': 'Hằng tuần', 'thang': 'Hằng tháng', 'quy': 'Hằng quý', 'nam': 'Hằng năm'}


def ma_ky(loai, ngay):
    """Kỳ chứa ngày này. Kỳ '' là việc một lần, mã 'mot'."""
    d = dt.date.fromisoformat(ngay)
    if loai == 'tuan':
        y, w, _ = d.isocalendar()
        return f'{y}-W{w:02d}'
    return {'thang': f'{d:%Y-%m}', 'quy': f'{d.year}-Q{(d.month + 2) // 3}', 'nam': str(d.year), '': 'mot'}[loai]


def khoang(ky):
    """(ngày đầu, ngày cuối) của một mã kỳ. Mã sai thì ném Loi."""
    try:
        if '-W' in ky:
            a = dt.date.fromisocalendar(int(ky[:4]), int(ky[6:]), 1)
            b = a + dt.timedelta(6)
        elif '-Q' in ky:
            q = int(ky[6:])
            a = dt.date(int(ky[:4]), q * 3 - 2, 1)
            b = (dt.date(a.year + 1, 1, 1) if q == 4 else dt.date(a.year, q * 3 + 1, 1)) - dt.timedelta(1)
        elif len(ky) == 7:
            a = dt.date.fromisoformat(ky + '-01')
            b = (a.replace(day=28) + dt.timedelta(4)).replace(day=1) - dt.timedelta(1)
        elif len(ky) == 4:
            a, b = dt.date(int(ky), 1, 1), dt.date(int(ky), 12, 31)
        else:
            raise ValueError
        if ky != ma_ky('tuan' if '-W' in ky else 'quy' if '-Q' in ky else 'thang' if len(ky) == 7 else 'nam', a.isoformat()):
            raise ValueError
    except (TypeError, ValueError, AttributeError):
        raise Loi('Kỳ không hợp lệ') from None
    return a.isoformat(), b.isoformat()


def ten_ky(ky):
    if ky == 'mot':
        return 'Một lần'
    if '-W' in ky:
        a, b = khoang(ky)
        return f'Tuần {int(ky[6:])} ({a[8:]}/{a[5:7]} đến {b[8:]}/{b[5:7]})'
    return f'Quý {ky[6:]}/{ky[:4]}' if '-Q' in ky else f'Tháng {int(ky[5:])}/{ky[:4]}' if len(ky) == 7 else f'Năm {ky}'



# ---------- Phần hai bên của một hạng mục ----------
HAN_KHACH = 2  # số ngày làm việc khách có để duyệt, khi người gửi không đặt ngày khác
SO_VONG = 2  # số vòng khách được yêu cầu sửa trong phạm vi. Quá thì chỉ báo, không chặn
# Hạn đang thuộc về khách: chờ họ duyệt, hoặc việc họ làm. Dùng với một dấu ?, trống thì không bao giờ trễ
KHACH_TRE = "COALESCE(NULLIF(CASE WHEN {h}tt=2 THEN {h}khach_han WHEN {h}tt=0 AND {h}ben='khach' THEN {h}han ELSE '' END,''),'9999')<?"


def lam_viec(ngay, n):
    """n ngày làm việc sau `ngay`, bỏ thứ Bảy, Chủ nhật. Chưa trừ ngày lễ."""
    d = dt.date.fromisoformat(ngay)
    while n:
        d += dt.timedelta(1)
        n -= d.weekday() < 5
    return d.isoformat()


def doc_hm(db, user, cu, b, ten_khach):
    """Phần hai bên gửi kèm hạng mục. Không gửi mục nào thì giữ nguyên mục đó. Chia cho khách và giao việc cho khách cần quyền dt_moi."""
    from . import quyen
    giu, d = cu or {'ben': 'hp', 'chia': 0, 'dt_lam': None, 'dt_duyet': None, 'dk_id': None, 'khach_han': ''}, {}
    if 'ben' in b:
        d['ben'] = M.doc_chon(b['ben'] or 'hp', BEN, 'Bên làm')
    if 'chia' in b:
        d['chia'] = int(b['chia'] in (1, True))
    if 'dt_lam' in b:
        d['dt_lam'] = doc_dt(db, b['dt_lam'], 'Người làm phía khách', giu['dt_lam'], 3)
    if 'dt_duyet' in b:
        d['dt_duyet'] = doc_dt(db, b['dt_duyet'], 'Người duyệt phía khách', giu['dt_duyet'], 2)
    if 'dk_id' in b:
        d['dk_id'] = M.doc_gan(db, 'dk', b['dk_id'], giu['dk_id'])
    if 'khach_han' in b:
        d['khach_han'] = doc_ngay(b['khach_han'], 'Hạn khách trả lời', False)
    moi = giu | d
    if moi['ben'] == 'khach':
        if not moi['chia']:
            raise Loi('Việc khách làm thì phải chia cho khách thấy')
        r = one(db.execute('SELECT ten FROM dv_dt WHERE id=?', (moi['dt_lam'],)))
        d |= dict(lam_id=None, lam_ngoai=(r or {}).get('ten') or ten_khach, khach_duyet=0)  # mình là bên kiểm phần khách làm
    elif 'dt_lam' in d or moi['dt_lam']:
        d['dt_lam'] = None
        if cu and cu['ben'] == 'khach' and b.get('lam_ngoai') == cu['lam_ngoai']:
            d['lam_ngoai'] = ''
    if any(k in d and d[k] != giu[k] for k in ('ben', 'chia', 'dt_lam', 'dt_duyet')) and not quyen.co(user, 'dt_moi'):
        raise Loi('Chia cho khách và giao việc cho khách cần quyền Quản lý người phía khách', 403)
    return d


def doi_han(cu, moi):
    """Các cột đổi theo khi hạn đổi. Lùi hoặc bỏ hạn thì giữ hạn gốc và đếm số lần lùi; kéo về bằng hoặc sớm hơn hạn gốc thì hạn mới là hạn gốc."""
    goc = cu['han_goc'] or cu['han']
    if not goc or cu['tt'] == 3:
        return {}
    if moi and moi <= goc:
        return dict(han_goc='', lui=0)
    if cu['han'] and (not moi or moi > cu['han']):
        return dict(han_goc=goc, lui=cu['lui'] + 1)
    return {}


# Hạn dùng để tính đúng hạn, số ngày trễ ở mọi màn: hạn gốc nếu đã lùi (chủ dự án chốt 02/01/2027). Việc cũ không lưu hạn gốc thì han_goc trống, tính theo hạn hiện tại. {h} là 'h.' hoặc trống
HAN_TINH = "COALESCE(NULLIF({h}han_goc,''),{h}han)"
# 1 khi đội nộp không muộn hơn hạn trên: tính theo lần gửi duyệt cuối, khách trả lời chậm không phải lỗi của đội. Việc nhập từ bảng cũ không có giờ gửi thì lấy ngày xong
DUNG_HAN = "({h}tt>0 AND substr(CASE WHEN {h}gui_luc<>'' THEN {h}gui_luc ELSE {h}xong_luc END,1,10) BETWEEN '1' AND " + HAN_TINH + ')'
HOAN_CU = 'Bảng cũ ghi hoãn hoặc dừng'  # lý do hoãn của việc nhập từ bảng cũ: không ai hẹn ngày làm lại nên không tự hết hoãn


def tre_ngay(h, nay):
    """Số ngày phía mình trễ so với hạn gốc, đã trừ số ngày khách trễ. Việc khách làm, việc không có hạn thì 0."""
    goc, het = h['han_goc'] or h['han'], nay if h['tt'] < 2 else (h['duyet_luc'] or h['xong_luc'] or nay)[:10]
    if h['ben'] == 'khach' or not goc:
        return 0
    return max(0, (dt.date.fromisoformat(het) - dt.date.fromisoformat(goc)).days - h['tre_khach'])


def ten_hai_ben(db, h, xem_hd):
    """Tên người phía khách và điều khoản của một hạng mục. Người không xem được hợp đồng thì không có điều khoản."""
    ten = dict(db.execute('SELECT id,ten FROM dv_dt WHERE id IN(?,?)', (h['dt_lam'], h['dt_duyet'])).fetchall())
    dk = one(db.execute('SELECT id,so,ten FROM dv_dk WHERE id=? AND bo=0', (h['dk_id'],))) if xem_hd else None
    return {'dt_lam_ten': ten.get(h['dt_lam'], ''), 'dt_duyet_ten': ten.get(h['dt_duyet'], ''), 'dk': dk, 'so_vong': SO_VONG}


def chon_hm(db, xem_hd):
    """Người phía khách và điều khoản để chọn ở hộp Sửa hạng mục."""
    return {'dt': [{'id': r['id'], 'ten': r['ten'], 'chuc': r['chuc'], 'duyet': bool(VAI[r['vai']][2]), 'lam': bool(VAI[r['vai']][3])} for r in ds_dt(db)], 'dk': ds_dk(db) if xem_hd else []}


def ds_dk(db, dang_dung=False):
    """Điều khoản còn dùng, tối đa 300. dang_dung: chỉ điều khoản đã gắn với hạng mục, cho bộ lọc."""
    return rows(db.execute(f"""SELECT k.id,k.so,k.ten,k.ben FROM dv_dk k JOIN dv_hd c ON c.id=k.hd_id AND c.bo=0 WHERE k.bo=0
        {'AND k.id IN(SELECT dk_id FROM dv_hm WHERE bo=0 AND dk_id IS NOT NULL)' if dang_dung else ''} ORDER BY k.hd_id,k.thu_tu,k.id LIMIT 300"""))


# ---------- Gom danh sách hạng mục ----------
# loại: (khóa của dòng, thứ tự các nhóm, tên nhóm). Tên trống thì màn tự đặt
GOM = {'1': ('COALESCE(g.id,0)', 'g.id IS NULL, g.thu_tu, g.id', "''"),
       'nguoi': ("CASE WHEN h.lam_id IS NOT NULL THEN 'u'||h.lam_id WHEN h.ben='khach' THEN 'k'||COALESCE(h.dt_lam,0) WHEN h.ai<>'' THEN 'a'||h.ai WHEN h.lam_ngoai<>'' THEN 'n' ELSE '0' END", '', "MAX(CASE WHEN h.lam_id IS NULL THEN h.lam_ngoai ELSE '' END)"),
       'ben': ('h.ben', '', "''"), 'nhom': ("CASE h.nhom WHEN '' THEN '0' ELSE h.nhom END", '', 'h.nhom'),
       'cha': ('COALESCE(h.cha_id,0)', '', 'MAX((SELECT k.ten FROM dv_hm k WHERE k.id=h.cha_id AND k.bo=0))'),
       'dk': ('COALESCE(h.dk_id,0)', '', "MAX((SELECT trim(k.so||' '||k.ten) FROM dv_dk k WHERE k.id=h.dk_id AND k.bo=0))")}


def doc_gom(loai, xem_hd):
    """(khóa, thứ tự, tên) của cách gom. Nhóm chưa có gì luôn ở cuối."""
    if loai not in GOM or loai == 'dk' and not xem_hd:
        raise Loi('Cách gom không hợp lệ')
    khoa, xep, ten = GOM[loai]
    return khoa, xep or f"{khoa} IN(0,'0'), {khoa}", ten


def sang_khach(h, b):
    """Các cột đổi khi chuyển sang chờ khách duyệt."""
    nay = hom_nay()
    han = doc_ngay(b.get('khach_han'), 'Hạn khách trả lời', False) or (h['khach_han'] if h['khach_han'] >= nay else '') or lam_viec(nay, HAN_KHACH)
    if han < nay:
        raise Loi('Hạn khách trả lời phải từ hôm nay')
    return dict(khach_han=han)


def khach_tra_loi(h, tra):
    """Khách vừa trả lời: cộng số ngày khách trễ, đếm vòng sửa."""
    tre = (dt.date.fromisoformat(hom_nay()) - dt.date.fromisoformat(h['khach_han'])).days if h['khach_han'] else 0
    return dict(khach_han='', tre_khach=h['tre_khach'] + max(0, tre), khach_lan=h['khach_lan'] + tra)


# ---------- Người phía khách ----------
def ds_dt(db):
    """Mọi người phía khách còn dùng, để chọn người làm, người duyệt và hiện tên."""
    return rows(db.execute('SELECT id,ten,chuc,vai,phan,updated FROM dv_dt WHERE bo=0 ORDER BY ten,id LIMIT 200'))


def doc_dt(db, v, ten, cu=None, can=None):
    """Mã người phía khách, hoặc None. can: 2 phải duyệt được, 3 phải làm được (vị trí trong VAI)."""
    i = doc_int(v, ten) or None
    if i and i != cu:
        r = one(db.execute('SELECT vai FROM dv_dt WHERE id=? AND bo=0', (i,)))
        if not r:
            raise Loi(f'{ten} không còn trong danh sách phía khách, chọn người khác')
        if can and not VAI[r['vai']][can]:
            raise Loi(f'{ten} đang là "{VAI[r["vai"]][0]}", chưa {"duyệt" if can == 2 else "nhận việc"} được. Đổi vai của họ trước')
    return i


def luu_dt(db, user, b):
    cu = M.lay(db, 'dt', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Người này')
    d = dict(ten=chuoi(b.get('ten'), 80), chuc=chuoi(b.get('chuc'), 80), vai=M.doc_chon(b.get('vai') or 'xem', VAI, 'Vai trò'), phan=chuoi(b.get('phan'), 200))
    if not d['ten']:
        raise Loi('Nhập tên người phía khách')
    if not cu and db.execute('SELECT COUNT(*) FROM dv_dt WHERE bo=0').fetchone()[0] >= 200:
        raise Loi('Tối đa 200 người phía khách')
    core.nhat_ky(db, user['id'], 'Sửa người phía khách' if cu else 'Thêm người phía khách', f"{d['ten']}, {VAI[d['vai']][0]}")
    return M.ghi(db, 'dt', cu, d, user['id'])


def bo_dt(x, ten_khach):
    """Bỏ một người phía khách: việc đang chờ họ về chưa có người, cổng đối tác hết vào được ngay vì mọi lượt đọc đều kiểm bo=0."""
    r = M.bo(x, 'dt')
    x.db.execute('UPDATE dv_hm SET lam_ngoai=? WHERE dt_lam=? AND tt<3', (ten_khach, r['id']))
    for cot in ('dt_lam', 'dt_duyet'):
        x.db.execute(f'UPDATE dv_hm SET {cot}=NULL,updated=?,v=(SELECT COALESCE(MAX(v),0)+1 FROM dv_hm) WHERE {cot}=? AND tt<3', (bay_gio(), r['id']))
    dv_ben_khach.go(x.db, r['id'])
    x.db.execute("DELETE FROM dv_ph WHERE loai='dt' AND ai=?", (r['id'],))
    x.db.execute('UPDATE dv_dk SET dt_id=NULL WHERE dt_id=?', (r['id'],))
    M.go_kenh(x, 'dt_id', r['id'], 'Gỡ người phía khách', r['ten'])


def chung(db, hm, viec, nd='', link='', uid=None, dt_id=None):
    """Ghi một dòng lịch sử mà cả hai bên cùng thấy."""
    chen(db, 'dv_buoc', dict(hm_id=hm, user_id=uid, viec=viec, nd=nd, link=link, luc=bay_gio(), chung=1, dt_id=dt_id))
