"""Quản trị marketing của dự án Dịch vụ: bảng dữ liệu và hàm dùng chung cho chiến dịch (dv_cd.py), bài nội dung (dv_bai.py), chỉ số tháng (dv_kpi.py), rủi ro và cuộc họp (dv_rr.py), sức khỏe dự án (dv_suc.py).
Số tiền, chỉ tiêu, kết quả đều do người dùng nhập. Chưa nhập thì cột để NULL và màn ghi "Chưa nhập", không tự điền số."""
import datetime as dt
import json
import re

from . import core
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, hom_nay, one, rows, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_cd(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, muc_tieu TEXT NOT NULL DEFAULT '', kenh TEXT NOT NULL DEFAULT '', tu TEXT NOT NULL DEFAULT '', den TEXT NOT NULL DEFAULT '', lam_id INTEGER,
  tt INTEGER NOT NULL DEFAULT 0, ngan_sach INTEGER, da_chi INTEGER, ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_cd_kpi(id INTEGER PRIMARY KEY, cd_id INTEGER NOT NULL, ten TEXT NOT NULL, don_vi TEXT NOT NULL DEFAULT '', muc REAL, thuc REAL);
CREATE TABLE IF NOT EXISTS dv_bai(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, kenh TEXT NOT NULL, cd_id INTEGER, hm_id INTEGER, nd TEXT NOT NULL DEFAULT '', thiet_ke TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '',
  viet_id INTEGER, duyet_id INTEGER, ngay TEXT NOT NULL DEFAULT '', gio TEXT NOT NULL DEFAULT '', tt INTEGER NOT NULL DEFAULT 0, tra TEXT NOT NULL DEFAULT '', gui_luc TEXT NOT NULL DEFAULT '', dang_ngay TEXT NOT NULL DEFAULT '', goc_id INTEGER, dt TEXT NOT NULL DEFAULT '{}', nh_id INTEGER, tuyen_id INTEGER,
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0, soan TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS dv_kpi(id INTEGER PRIMARY KEY, thang TEXT NOT NULL, ten TEXT NOT NULL, don_vi TEXT NOT NULL DEFAULT '', cach TEXT NOT NULL DEFAULT 'cong', nguoc INTEGER NOT NULL DEFAULT 0, muc REAL, nhap_id INTEGER, thu_tu INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_kpi_so(kpi_id INTEGER NOT NULL, tuan INTEGER NOT NULL, so REAL NOT NULL, boi INTEGER, luc TEXT NOT NULL, PRIMARY KEY(kpi_id, tuan)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS dv_rr(id INTEGER PRIMARY KEY, loai TEXT NOT NULL DEFAULT 'rr', ten TEXT NOT NULL, mo_ta TEXT NOT NULL DEFAULT '', kha INTEGER NOT NULL DEFAULT 3, anh INTEGER NOT NULL DEFAULT 3, cach TEXT NOT NULL DEFAULT '', xl_id INTEGER, han TEXT NOT NULL DEFAULT '',
  tt INTEGER NOT NULL DEFAULT 0, cd_id INTEGER, kq TEXT NOT NULL DEFAULT '', xong_luc TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_hop(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, ngay TEXT NOT NULL, gio TEXT NOT NULL DEFAULT '', du TEXT NOT NULL DEFAULT '', nd TEXT NOT NULL DEFAULT '', quyet TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_nk(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, doi_id INTEGER NOT NULL, user_id INTEGER, viec TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dv_gui(ma TEXT PRIMARY KEY, kq TEXT NOT NULL, luc TEXT NOT NULL) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS dvcd_tt ON dv_cd(bo, tt, den);
CREATE INDEX IF NOT EXISTS dvck_cd ON dv_cd_kpi(cd_id, id);
CREATE INDEX IF NOT EXISTS dvba_ngay ON dv_bai(bo, ngay);
CREATE INDEX IF NOT EXISTS dvba_tt ON dv_bai(bo, tt, ngay);
CREATE INDEX IF NOT EXISTS dvba_cd ON dv_bai(cd_id);
CREATE INDEX IF NOT EXISTS dvba_hm ON dv_bai(hm_id) WHERE hm_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvba_viet ON dv_bai(viet_id);
CREATE INDEX IF NOT EXISTS dvba_dang ON dv_bai(dang_ngay) WHERE tt=5;
CREATE INDEX IF NOT EXISTS dvkp_thang ON dv_kpi(thang, bo, thu_tu);
CREATE INDEX IF NOT EXISTS dvrr_tt ON dv_rr(bo, loai, tt);
CREATE INDEX IF NOT EXISTS dvho_ngay ON dv_hop(bo, ngay);
CREATE INDEX IF NOT EXISTS dvnk_doi ON dv_nk(loai, doi_id, id);
CREATE INDEX IF NOT EXISTS dvnk_tu_ve ON dv_nk(loai, doi_id, id) WHERE viec='Thôi cho khách xem, tự về nội bộ';
"""
# cột thêm vào bảng cũ thì chỉ mục phải tạo sau khi đã thêm cột, xem core.mo_db
core.CHI_MUC += """
CREATE INDEX IF NOT EXISTS dvh_cd ON dv_hm(cd_id) WHERE cd_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvh_hop ON dv_hm(hop_id) WHERE hop_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS dvh_truoc ON dv_hm(truoc_id) WHERE truoc_id IS NOT NULL;
"""
KENH = {'web': 'Website, SEO', 'fb': 'Facebook', 'in': 'LinkedIn', 'yt': 'YouTube', 'tt': 'TikTok', 'zalo': 'Zalo', 'mail': 'Email', 'sk': 'Sự kiện', 'khac': 'Khác'}
BANG = {'cd': ('dv_cd', 'chiến dịch'), 'bai': ('dv_bai', 'bài'), 'kpi': ('dv_kpi', 'chỉ số'), 'rr': ('dv_rr', 'mục'), 'hop': ('dv_hop', 'cuộc họp')}
DAT, GAN = 1, .8  # so với phần phải đạt tới hôm nay: từ 100% là đúng tiến độ, từ 80% là hơi chậm, dưới nữa là chậm


def muc_do(ti_le):
    return 'la' if ti_le >= DAT else 'cam' if ti_le >= GAN else 'do'


# ---------- Đọc dữ liệu vào ----------
def so_thuc(v, ten, cao=10**12):
    """Số không âm hoặc None khi để trống. Nhận '1.200.000', '2,5', 2.5."""
    s = str(v if v is not None else '').strip().replace(' ', '')
    if not s:
        return None
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+', s) and not isinstance(v, float):
        s = s.replace('.', '')
    if isinstance(v, bool) or not re.fullmatch(r'\d{1,13}(\.\d+)?', s) or float(s) > cao:
        raise Loi(f'{ten} phải là số không âm')
    return round(float(s), 2)


def doc_tien(v, ten):
    n = so_thuc(v, ten)
    return None if n is None else int(n)


def doc_chon(v, ds, ten):
    if not isinstance(v, str) or v not in ds:
        raise Loi(f'{ten} không hợp lệ')
    return v


def doc_nguoi(db, v, ten, cu=None):
    from .dich_vu import _nguoi
    return _nguoi(db, v, ten, cu)


def nguoi_goi(db, uid, *can):
    """Dựng người gọi cho việc không qua @route (Trung tâm gọi sang, CRM tự nối bước). @route kiểm quyền hộ, ở đây thì không: phải nêu đủ mọi quyền cần có."""
    from . import quyen
    u = one(db.execute('SELECT * FROM users WHERE id=? AND active=1', (doc_int(uid, 'Mã người'),)))
    if not u:
        raise Loi('Người này chưa có tên, hoặc đã nghỉ, trong dự án', 403)
    u['quyen'] = quyen.cua(db, u['role'])
    if any(not quyen.co(u, k) for k in can):
        raise Loi('Người này chưa được mở quyền làm việc đó trong dự án', 403)
    return core.Ctx(db, u, {}, {}, None, '')


def doc_gan(db, loai, v, cu=None):
    """Mã chiến dịch, hạng mục được gắn vào. Không đổi thì không kiểm lại."""
    bang, ten = ('dv_hm', 'hạng mục') if loai == 'hm' else BANG[loai]
    i = doc_int(v, ten.capitalize()) or None
    if i and i != cu and not db.execute(f'SELECT 1 FROM {bang} WHERE id=? AND bo=0', (i,)).fetchone():
        raise Loi(f'{ten.capitalize()} đã chọn không còn, chọn lại')
    return i


def trang(q, macdinh=20):
    return doc_int(q.get('moi_trang') or macdinh, 'Số dòng', 1, 100), doc_int(q.get('trang') or 1, 'Trang', 1, 10**5)


def lay(db, loai, id_, dk='bo=0', a=()):
    bang, ten = BANG[loai]
    r = one(db.execute(f'SELECT * FROM {bang} WHERE id=? AND {dk}', (doc_int(id_, 'Mã'), *a)))
    if not r:
        raise Loi(f'Không có {ten} này, hoặc bạn không được xem', 404)
    return r


# ---------- Ghi ----------
def ghi(db, loai, cu, d, uid):
    """Thêm khi cu là None, còn lại chỉ ghi cột đổi. Trả mã."""
    luc = bay_gio()
    if cu:
        doi = {k: v for k, v in d.items() if v != cu[k]}
        if doi:
            sua(db, BANG[loai][0], cu['id'], doi | dict(updated=luc_sau(cu)))
        return cu['id']
    return chen(db, BANG[loai][0], d | dict(boi=uid, updated=luc) | ({} if loai == 'kpi' else dict(created=luc)))


def luc_sau(cu):
    """Giờ sửa cho lần lưu này, luôn muộn hơn lần trước ít nhất một giây: giờ sửa cũng là dấu bản, hai lần lưu trong cùng một giây phải khác dấu."""
    luc = bay_gio()
    if cu and cu['updated'] >= luc:
        luc = (dt.datetime.fromisoformat(cu['updated']) + dt.timedelta(seconds=1)).isoformat(timespec='seconds')
    return luc


def khop_ban(cu, b, ten):
    if cu and b.get('updated') and b['updated'] != cu['updated']:
        raise Loi(f'{ten} vừa được người khác sửa. Mở lại để xem bản mới', 409)


def nk(db, loai, id_, uid, viec, nd=''):
    chen(db, 'dv_nk', dict(loai=loai, doi_id=id_, user_id=uid, viec=viec, nd=nd, luc=bay_gio()))


def ds_nk(db, loai, id_):
    return rows(db.execute('SELECT user_id,viec,nd,luc FROM dv_nk WHERE loai=? AND doi_id=? ORDER BY id DESC LIMIT 100', (loai, id_)))


def loi_ghi(x, loai, id_):
    nd = x.body.get('nd')
    nd = nd.strip() if isinstance(nd, str) else ''
    if not nd:
        raise Loi('Chưa nhập ghi chú')
    if len(nd) > 2000:
        raise Loi(f'Ghi chú dài {len(nd)} chữ, tối đa 2000. Rút gọn hoặc tách làm hai')
    nk(x.db, loai, id_, x.user['id'], 'Ghi chú', nd)


def mot_lan(x, loai, lam):
    """Bấm hai lần hoặc mạng chậm gửi lại: cùng ma_gui thì trả đúng kết quả lần đầu, không ghi thêm. lam() trả dict."""
    ma = chuoi(x.body.get('ma_gui'), 60)
    if not ma:
        return lam()
    khoa = f"{x.user['id']}:{loai}:{ma}"
    r = x.db.execute('SELECT kq FROM dv_gui WHERE ma=?', (khoa,)).fetchone()
    if r:
        return json.loads(r[0])
    kq = lam()
    x.db.execute('DELETE FROM dv_gui WHERE luc<?', (cong_ngay(hom_nay(), -7),))
    chen(x.db, 'dv_gui', dict(ma=khoa, kq=json.dumps(kq), luc=bay_gio()))
    return kq


def bo(x, loai):
    """{id, updated}: bỏ một mục. updated là bản màn đang hiện, lệch với kho thì 409 và nói ai vừa sửa."""
    r, ten = lay(x.db, loai, x.body.get('id')), BANG[loai][1].capitalize()
    if x.body.get('updated') and x.body['updated'] != r['updated']:
        ai = x.db.execute('SELECT u.name FROM dv_nk k JOIN users u ON u.id=k.user_id WHERE k.loai=? AND k.doi_id=? AND k.luc>=? ORDER BY k.id DESC LIMIT 1', (loai, r['id'], r['updated'])).fetchone()
        raise Loi(f"{ten} vừa được {ai[0] if ai else 'người khác'} sửa. Mở lại để xem bản mới rồi hãy bỏ", 409)
    sua(x.db, BANG[loai][0], r['id'], dict(bo=1, updated=bay_gio()))
    core.nhat_ky(x.db, x.user['id'], f'Bỏ {BANG[loai][1]}', r['ten'])
    return r


def go_kenh(x, cot, id_, viec, ten):
    """Người phía khách, đơn vị thuê ngoài vừa bị bỏ: kênh họ giữ về chưa ai giữ, để màn Hồ sơ dự án nhắc giao lại. cot là hằng số nội bộ."""
    luc = bay_gio()
    x.db.execute(f"INSERT INTO dv_nk(loai,doi_id,user_id,viec,nd,luc) SELECT 'kenh',id,?,?,?,? FROM dv_kenh WHERE {cot}=? AND bo=0", (x.user['id'], viec, f'{ten} không còn trong danh sách', luc, id_))
    x.db.execute(f'UPDATE dv_kenh SET {cot}=NULL,updated=? WHERE {cot}=?', (luc, id_))


def nghi(db, cu, moi):
    """Người nghỉ: phần chưa xong chuyển cho người nhận, không có người nhận thì để trống. Bảng riêng của dự án khai ở CHUYEN_NGHI trong du_lieu.py: [(bảng, cột người, điều kiện còn phải làm)]."""
    from .du_an import du_lieu
    luc = bay_gio()
    for bang, cot, dk in (*getattr(du_lieu(), 'CHUYEN_NGHI', ()), ('dv_cd', 'lam_id', 'tt<3'), ('dv_bai', 'viet_id', 'tt<5'), ('dv_rr', 'xl_id', 'tt<2'), ('dv_sx', 'lam_id', 'xong=0'), ('dv_sx', 'lam2_id', 'xong=0'), ('dv_sx', 'dang_id', 'xong=0'), ('dv_kpi', 'nhap_id', 'bo=0'), ('dv_yc', 'xl_id', 'tt<4'), ('dv_dk', 'lam_id', 'bo=0'), ('dv_hd', 'lam_id', 'bo=0'), ('dv_kenh', 'lam_id', 'bo=0'), ('dv_dich', 'lam_id', 'bo=0'), ('dv_ag', 'lam_id', 'bo=0'), ('dv_mc', 'giu_id', '1'), ('dv_sk', 'giu_id', 'bo=0'), ('dv_bh', 'doi_id', 'doi=0'), ('dv_nh', 'viet_id', 'bo=0'), ('dv_abm', 'lam_id', 'gd NOT IN(5,6)'), ('dv_abm_cham', 'lam_id', 'kh=1'), ('dv_abm_cham', 'tiep_lam_id', 'tiep_xong=0'), ('dv_tc_luot', 'nguoi', "tt NOT IN('dat','huy')"), ('dv_tc_chuoi', 'nguoi', "tt='chay'"), ('dv_ap', 'phu_id', 'bo=0')):
        db.execute(f'UPDATE {bang} SET {cot}=?,updated=? WHERE {cot}=? AND ({dk})', (moi, luc, cu))
    db.execute('UPDATE dv_bai SET duyet_id=NULL WHERE duyet_id=? AND tt<4', (cu,))
    db.execute('UPDATE dv_nh SET duyet_id=NULL WHERE duyet_id IN(?,viet_id)', (cu,))
    db.execute('UPDATE dv_nh SET chu_ten=COALESCE((SELECT name FROM users WHERE id=chu_id),chu_ten),chu_id=NULL WHERE chu_id=?', (cu,))
    db.execute('UPDATE dv_sx SET duyet_id=NULL WHERE xong=0 AND (duyet_id=? OR duyet_id IN(lam_id,lam2_id,dang_id))', (cu,))
    db.execute("DELETE FROM dv_ph WHERE loai IN('u','gs') AND ai=?", (cu,))
