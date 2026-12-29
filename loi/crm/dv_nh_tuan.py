"""Ma trận tuần của kênh LinkedIn lãnh đạo (trục chủ đề, góc nhìn từng kênh, tạo bài từ ô) và kết quả bài đã đăng. Bảng khai ở dv_nh.py."""
import datetime as dt

from . import core, dv_mkt as M, dv_nh as nh, quyen
from .core import Loi, bay_gio, bo_dau_cau, chuoi, cong_ngay, doc_ngay, hom_nay, one, rows

SO = {'hien': 'Lượt hiển thị', 'tuong': 'Tương tác', 'binh': 'Bình luận', 'chia': 'Chia sẻ', 'bam': 'Bấm link'}


def dau_tuan(ngay):
    d = dt.date.fromisoformat(ngay)
    return (d - dt.timedelta(days=d.weekday())).isoformat()


# ---------- Ma trận tuần ----------
def _tuan(v):
    return dau_tuan(doc_ngay(v, 'Tuần'))


def _con_dung(b, dang_co):
    if 'cu' in b and chuoi(b['cu']) != dang_co:
        raise Loi('Ô này vừa được người khác sửa. Mở lại để xem bản mới', 409)


def luu_truc(x, b):
    """{tuan, truc, cu?}: trục chủ đề của một tuần. Để trống là xóa."""
    nh.can_giao(x)
    t, truc = _tuan(b.get('tuan')), chuoi(b.get('truc'), 300)
    r = one(x.db.execute('SELECT truc FROM dv_nh_tuan WHERE tuan=?', (t,)))
    _con_dung(b, r['truc'] if r else '')
    if not truc:
        x.db.execute('DELETE FROM dv_nh_tuan WHERE tuan=?', (t,))
    else:
        x.db.execute('INSERT INTO dv_nh_tuan(tuan,truc,boi,updated) VALUES(?,?,?,?) ON CONFLICT(tuan) DO UPDATE SET truc=excluded.truc,boi=excluded.boi,updated=excluded.updated,mau=0', (t, truc, x.user['id'], bay_gio()))


def luu_o(x, b):
    """{tuan, nh_id, goc, cu?}: góc nhìn của một kênh trong tuần đó."""
    nh.can_giao(x)
    t, k, goc = _tuan(b.get('tuan')), nh.lay(x, b.get('nh_id')), chuoi(b.get('goc'), 1000)
    r = one(x.db.execute('SELECT goc FROM dv_nh_o WHERE tuan=? AND nh_id=?', (t, k['id'])))
    cu = r['goc'] if r else ''
    _con_dung(b, cu)
    if goc == cu:
        return
    if not goc:
        x.db.execute('DELETE FROM dv_nh_o WHERE tuan=? AND nh_id=?', (t, k['id']))
    else:  # góc nhìn mới thì được tạo bài mới từ ô
        x.db.execute('INSERT INTO dv_nh_o(tuan,nh_id,goc,boi,updated) VALUES(?,?,?,?,?) ON CONFLICT(tuan,nh_id) DO UPDATE SET goc=excluded.goc,bai_id=NULL,boi=excluded.boi,updated=excluded.updated', (t, k['id'], goc, x.user['id'], bay_gio()))
    M.nk(x.db, 'nh', k['id'], x.user['id'], f'Góc nhìn tuần {core.ngay_vn(t)}', goc or 'Đã xóa')


def ngay_theo_lich(k, tuan, ban):
    """Ngày đăng trong tuần: ngày theo lịch kênh còn trống, chưa qua; hết thì ngày theo lịch đầu tiên chưa qua, không có nữa thì ngày làm việc đầu tiên còn lại. ban: các ngày đã có bài."""
    nay = hom_nay()
    lich = [n for i in k['thu'].split(',') if i and (n := cong_ngay(tuan, int(i))) >= nay]
    return next((n for n in lich if n not in ban), None) or (lich[0] if lich else max(tuan, nay))


def bai_tu_o(x, b):
    """Tạo bài từ góc nhìn của ô: dòng đầu là tên bài, cả đoạn vào ghi chú. Bấm lại trả đúng bài đã tạo."""
    from . import dich_vu, dv_bai
    nh.can_giao(x)
    db, t, k = x.db, _tuan(b.get('tuan')), nh.lay(x, b.get('nh_id'))
    o = one(db.execute('SELECT goc,bai_id FROM dv_nh_o WHERE tuan=? AND nh_id=?', (t, k['id'])))
    if not o:
        raise Loi('Ô này chưa có góc nhìn. Ghi góc nhìn trước rồi hãy tạo bài')
    if k['tt'] == nh.DUNG:
        raise Loi('Kênh đang tạm dừng. Mở lại kênh trước')
    cuoi, ten = cong_ngay(t, 6), chuoi(o['goc'].splitlines()[0].lstrip('•-– '), 200) or k['ten']
    co = rows(db.execute("SELECT id,ten,CASE WHEN tt=5 THEN dang_ngay ELSE ngay END ngay FROM dv_bai WHERE bo=0 AND nh_id=? AND (id=? OR CASE WHEN tt=5 THEN dang_ngay ELSE ngay END BETWEEN ? AND ?)", (k['id'], o['bai_id'] or 0, t, cuoi)))
    cu = next((r['id'] for r in co if r['id'] == o['bai_id'] or bo_dau_cau(r['ten']) == bo_dau_cau(ten)), None)
    if cu:
        return dict(id=cu, moi=False)
    if cuoi < hom_nay():
        raise Loi('Tuần này đã qua, không tạo bài lùi ngày')
    i = M.ghi(db, 'bai', None, dict(ten=ten, kenh='in', nh_id=k['id'], ghi_chu=o['goc'], viet_id=k['viet_id'], duyet_id=k['duyet_id'] if k['duyet_id'] in dich_vu.nguoi_duyet(db) else None, ngay=ngay_theo_lich(k, t, {r['ngay'] for r in co}), gio=k['gio'], tt=dv_bai.Y), x.user['id'])
    M.nk(db, 'bai', i, x.user['id'], 'Tạo bài', f"Từ ma trận tuần, kênh {k['ma']}")
    db.execute('UPDATE dv_nh_o SET bai_id=? WHERE tuan=? AND nh_id=?', (i, t, k['id']))
    return dict(id=i, moi=True)


# ---------- Kết quả bài đã đăng ----------
def duoc_nhap(b, user):
    return b['tt'] == 5 and bool(b['nh_id']) and quyen.co(user, 'ghi') and (quyen.co(user, 'hm_giao') or b['viet_id'] == user['id'])


def luu_so(x, b):
    """{id, hien, tuong, binh, chia, bam, ngay, updated?, van_ghi?}: giữ một bộ số mới nhất. Ô trống là chưa nhập, không phải 0."""
    from . import dv_bai
    h, db = dv_bai.lay(x, b.get('id')), x.db
    if h['tt'] != dv_bai.DANG or not h['nh_id']:
        raise Loi('Chỉ nhập kết quả cho bài đã đăng của một kênh lãnh đạo')
    if not duoc_nhap(h, x.user):
        raise Loi('Chỉ người viết bài hoặc người lập kế hoạch nhập được kết quả', 403)
    so = {k: M.doc_tien(b.get(k), t) for k, t in SO.items()}
    if all(v is None for v in so.values()):
        raise Loi('Nhập ít nhất một con số')
    ngay = doc_ngay(b.get('ngay') or hom_nay(), 'Ngày lấy số')
    if ngay > hom_nay() or ngay < h['dang_ngay']:
        raise Loi('Ngày lấy số phải từ ngày đăng bài tới hôm nay')
    cu = one(db.execute('SELECT * FROM dv_nh_so WHERE bai_id=?', (h['id'],)))
    M.khop_ban(cu, b, 'Kết quả')
    if cu and ngay < cu['ngay'] and b.get('van_ghi') is not True:
        raise Loi(f"Đã có số lấy ngày {core.ngay_vn(cu['ngay'])}, mới hơn ngày bạn chọn", 409)
    db.execute(f"INSERT OR REPLACE INTO dv_nh_so(bai_id,{','.join(SO)},ngay,boi,updated) VALUES(?,?,?,?,?,?,?,?,?)", (h['id'], *so.values(), ngay, x.user['id'], bay_gio()))
    M.nk(db, 'bai', h['id'], x.user['id'], 'Nhập kết quả', f'Số lấy ngày {core.ngay_vn(ngay)}: ' + ', '.join(f'{SO[k].lower()} {v}' for k, v in so.items() if v is not None))
