"""Nhà cung cấp (nhập tay) và phiếu đặt hàng do CRM soạn, người duyệt. Chỉ ghi trong CRM: không gửi nhà cung cấp, không ghi sang nơi bán."""
import json

from . import core, quyen
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, hom_nay, nhat_ky, one, rows, sua

# nh_ncc.cho_ngay, toi_thieu: NULL = chưa có, khác với 0. toi_thieu tính bằng số món mỗi lần đặt
# nh_phieu.tt: nhap (đang soạn) | duyet | ve (hàng đã về) | bo. ban tăng mỗi lần sửa, để không duyệt nhầm bản người khác vừa đổi
# nh_phieu.nguoi_sua: mã những người đã đổi số lượng, cùng người soạn là người làm phiếu, không tự duyệt khi còn người khác duyệt được
# nh_dong: goi_y, ton, tb, ngay_het là số lúc soạn; gia_von chép lại lúc duyệt
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS nh_ncc(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, cho_ngay INTEGER, toi_thieu INTEGER, ghi_chu TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS nh_ma(ma TEXT PRIMARY KEY, ncc INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS nh_phieu(id INTEGER PRIMARY KEY, ncc INTEGER NOT NULL, tt TEXT NOT NULL DEFAULT 'nhap', cho_ngay INTEGER NOT NULL, toi_thieu INTEGER NOT NULL,
  tao_boi INTEGER, tao_luc TEXT NOT NULL, chot_boi INTEGER, chot_luc TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '', ban INTEGER NOT NULL DEFAULT 1,
  nguoi_sua TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS nh_dong(id INTEGER PRIMARY KEY, phieu INTEGER NOT NULL, ma TEXT NOT NULL, mau TEXT NOT NULL DEFAULT '', size TEXT NOT NULL DEFAULT '',
  goi_y INTEGER NOT NULL, sl INTEGER NOT NULL, ton INTEGER NOT NULL, tb REAL NOT NULL, ngay_het REAL NOT NULL, gia_von INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS nh_mot_nhap ON nh_phieu(ncc) WHERE tt='nhap';
CREATE INDEX IF NOT EXISTS nh_phieu_tt ON nh_phieu(tt, id);
CREATE INDEX IF NOT EXISTS nh_dong_phieu ON nh_dong(phieu);
"""
QUYEN = 'cd_gia'  # sửa và duyệt phiếu
TT = {'nhap': 'Chờ duyệt', 'duyet': 'Đã duyệt', 've': 'Hàng đã về', 'bo': 'Đã bỏ'}


# ---------- Nhà cung cấp ----------
def ncc_ds(db):
    return rows(db.execute("""SELECT n.*, COUNT(m.ma) so_ma, (SELECT id FROM nh_phieu p WHERE p.ncc=n.id AND p.tt='nhap') phieu
        FROM nh_ncc n LEFT JOIN nh_ma m ON m.ncc=n.id GROUP BY n.id ORDER BY n.ten, n.id"""))


def ncc_theo_ma(db):
    return {r['ma']: r for r in rows(db.execute('SELECT m.ma, n.id, n.ten, n.cho_ngay, n.toi_thieu FROM nh_ma m JOIN nh_ncc n ON n.id=m.ncc'))}


def _ncc(db, id_):
    n = one(db.execute('SELECT * FROM nh_ncc WHERE id=?', (id_,)))
    if not n:
        raise Loi('Không tìm thấy nhà cung cấp', 404)
    return n


def luu_ncc(db, uid, id_, d):
    if any(r['id'] != id_ and r['ten'].casefold() == d['ten'].casefold() for r in rows(db.execute('SELECT id,ten FROM nh_ncc'))):
        raise Loi('Đã có nhà cung cấp tên này')
    if id_:
        _ncc(db, id_)
        sua(db, 'nh_ncc', id_, d)
    else:
        id_ = chen(db, 'nh_ncc', d)
    nhat_ky(db, uid, 'Lưu nhà cung cấp', f'Nhà cung cấp số {id_}')  # người xem nhật ký có thể không có quyền giá: không ghi tên, điều kiện
    return id_


def gan(db, uid, ncc, ma):
    """Đặt nhà cung cấp cho các mã. ncc rỗng = bỏ gán."""
    n = _ncc(db, ncc) if ncc else None
    co = {r[0] for r in db.execute(f"SELECT ma FROM san_pham WHERE ma IN({','.join('?' * len(ma))})", ma)}
    if co != set(ma):
        raise Loi('Có mã không còn trong danh mục. Tải lại màn này')
    if n:
        db.executemany('INSERT INTO nh_ma(ma,ncc) VALUES(?,?) ON CONFLICT(ma) DO UPDATE SET ncc=excluded.ncc', [(m, ncc) for m in sorted(co)])
    else:
        db.executemany('DELETE FROM nh_ma WHERE ma=?', [(m,) for m in sorted(co)])
    nhat_ky(db, uid, 'Đặt nhà cung cấp cho mã', f"{f'Nhà cung cấp số {ncc}' if n else 'Bỏ gán'}: {', '.join(sorted(co))}")
    return len(co)


# ---------- Phiếu đặt ----------
def dang_dat(db, them_ngay):
    """{(mã, màu, size): số món} của phiếu đã duyệt mà chưa bấm hàng về, còn trong hạn chờ cộng số ngày dự phòng. Quá hạn thì thôi tính, để không giấu mãi mã cần đặt."""
    kq, nay = {}, hom_nay()
    for r in db.execute("SELECT d.ma,d.mau,d.size,d.sl,p.chot_luc,p.cho_ngay FROM nh_phieu p JOIN nh_dong d ON d.phieu=p.id WHERE p.tt='duyet'"):
        if cong_ngay(r['chot_luc'], r['cho_ngay'] + them_ngay) >= nay:
            k = r['ma'], r['mau'], r['size']
            kq[k] = kq.get(k, 0) + r['sl']
    return kq


def soan(db, uid, ncc, dong):
    """dong = các màu, size cần đặt vừa tính lại ở máy chủ. Mỗi nhà cung cấp chỉ có một phiếu chờ duyệt."""
    n = _ncc(db, ncc)
    if n['cho_ngay'] is None or n['toi_thieu'] is None:
        raise Loi(f"{n['ten']} chưa có số ngày chờ hàng hoặc mức nhập tối thiểu. Nhập trước rồi soạn phiếu")
    if db.execute("SELECT 1 FROM nh_phieu WHERE ncc=? AND tt='nhap'", (ncc,)).fetchone():
        raise Loi(f"{n['ten']} đang có phiếu chờ duyệt. Duyệt hoặc bỏ phiếu đó rồi soạn lại", 409)
    if not dong:
        raise Loi(f"{n['ten']} chưa có mã nào cần đặt")
    pid = chen(db, 'nh_phieu', dict(ncc=ncc, cho_ngay=n['cho_ngay'], toi_thieu=n['toi_thieu'], tao_boi=uid, tao_luc=bay_gio()))
    db.executemany('INSERT INTO nh_dong(phieu,ma,mau,size,goi_y,sl,ton,tb,ngay_het) VALUES(?,?,?,?,?,?,?,?,?)',
                   [(pid, d['ma'], d['mau'], d['size'], d['sl'], d['sl'], d['ban'], d['tb'], d['ngay']) for d in dong])
    nhat_ky(db, uid, 'Soạn phiếu đặt hàng', f"Phiếu {pid}, {len(dong)} màu, size")
    return pid


def _phieu(db, id_, tt, ban=None):
    p = one(db.execute('SELECT p.*, n.ten FROM nh_phieu p JOIN nh_ncc n ON n.id=p.ncc WHERE p.id=?', (id_,)))
    if not p:
        raise Loi('Không tìm thấy phiếu', 404)
    if p['tt'] not in tt:
        raise Loi(f"Phiếu này đang ở trạng thái {TT[p['tt']].lower()}, không làm được việc này. Tải lại để xem", 409)
    if ban is not None and p['ban'] != ban:
        raise Loi('Phiếu vừa được người khác sửa. Tải lại để xem số mới', 409)
    return p


def sua_phieu(db, uid, id_, ban, sl, ghi_chu):
    """sl = {id dòng: số lượng}. Dòng không thuộc phiếu này thì từ chối cả lượt."""
    p, co = _phieu(db, id_, ('nhap',), ban), dict(db.execute('SELECT id,sl FROM nh_dong WHERE phieu=?', (id_,)).fetchall())
    if not set(sl) <= set(co):
        raise Loi('Có dòng không thuộc phiếu này')
    db.executemany('UPDATE nh_dong SET sl=? WHERE id=? AND phieu=?', [(n, d, id_) for d, n in sl.items()])
    nguoi = set(json.loads(p['nguoi_sua'])) | ({uid} if any(n != co[d] for d, n in sl.items()) else set())  # chỉ sửa ghi chú thì không phải người làm
    sua(db, 'nh_phieu', id_, dict(ghi_chu=ghi_chu, ban=ban + 1, nguoi_sua=json.dumps(sorted(nguoi))))
    nhat_ky(db, uid, 'Sửa phiếu đặt hàng', f"Phiếu {id_}")
    return ban + 1


def _nguoi_lam(p):
    return {p['tao_boi'], *json.loads(p['nguoi_sua'])} - {None}


def _cau_chan(db, lam, uid):
    """Vì sao uid chưa duyệt được phiếu do những người `lam` làm, rỗng là duyệt được."""
    if quyen.tu_duyet(db, lam, uid, QUYEN) != 'chan':
        return ''
    return f"Bạn đã soạn hoặc sửa phiếu này nên người khác phải duyệt. Người duyệt được: {quyen.ke_ten(quyen.nguoi_khac(db, lam, QUYEN))}"


def duyet(db, uid, id_, ban):
    p = _phieu(db, id_, ('nhap',), ban)
    lam = _nguoi_lam(p)
    chan = _cau_chan(db, lam, uid)
    if chan:
        raise Loi(chan, 403)
    if not db.execute('SELECT 1 FROM nh_dong WHERE phieu=? AND sl>0', (id_,)).fetchone():
        raise Loi('Phiếu chưa có món nào có số lượng')
    db.execute('UPDATE nh_dong SET gia_von=(SELECT NULLIF(s.gia_von,0) FROM san_pham s WHERE s.ma=nh_dong.ma) WHERE phieu=?', (id_,))
    sua(db, 'nh_phieu', id_, dict(tt='duyet', chot_boi=uid, chot_luc=bay_gio(), ban=ban + 1))
    nhat_ky(db, uid, 'Duyệt phiếu đặt hàng', f"Phiếu {id_}. CRM không gửi cho nhà cung cấp" + (quyen.TU_DUYET if uid in lam else ''))


def bo(db, uid, id_, ban):
    p = _phieu(db, id_, ('nhap', 'duyet'), ban)
    sua(db, 'nh_phieu', id_, dict(tt='bo', ban=p['ban'] + 1))
    nhat_ky(db, uid, 'Bỏ phiếu đặt hàng', f"Phiếu {id_}")


def da_ve(db, uid, id_):
    p = _phieu(db, id_, ('duyet',))
    sua(db, 'nh_phieu', id_, dict(tt='ve', ban=p['ban'] + 1))
    nhat_ky(db, uid, 'Hàng của phiếu đặt đã về', f"Phiếu {id_}")


# Phiếu đã duyệt giữ giá vốn lúc duyệt, phiếu đang soạn theo giá vốn đang khai. tien chỉ cộng món có giá vốn, thieu_von là số mã còn thiếu
_VON = "CASE WHEN p.tt IN('duyet','ve') THEN d.gia_von ELSE NULLIF(s.gia_von,0) END"
_TONG = f"""SELECT p.*, n.ten, COALESCE(u.name,'') nguoi_tao, COALESCE(v.name,'') nguoi_chot, COALESCE(SUM(d.sl),0) sl, COUNT(DISTINCT CASE WHEN d.sl>0 THEN d.ma END) so_ma,
    COALESCE(SUM(d.sl*COALESCE({_VON},0)),0) tien, COUNT(DISTINCT CASE WHEN d.sl>0 AND {_VON} IS NULL THEN d.ma END) thieu_von
    FROM nh_phieu p JOIN nh_ncc n ON n.id=p.ncc LEFT JOIN nh_dong d ON d.phieu=p.id LEFT JOIN san_pham s ON s.ma=d.ma LEFT JOIN users u ON u.id=p.tao_boi LEFT JOIN users v ON v.id=p.chot_boi"""


def phieu_ds(db, tt, trang, moi):
    dk, a = ('WHERE p.tt=?', [tt]) if tt else ('', [])
    dem = {**dict.fromkeys(TT, 0), **{r[0]: r[1] for r in db.execute('SELECT tt,COUNT(*) FROM nh_phieu GROUP BY tt')}}
    tong = dem[tt] if tt else sum(dem.values())
    trang = min(trang, max(1, -(-tong // moi)))
    ds = rows(db.execute(f"{_TONG} {dk} GROUP BY p.id ORDER BY p.tt<>'nhap', p.id DESC LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return {'dem': dem, 'tong': tong, 'trang': trang, 'ds': ds}


def phieu_mot(db, id_, uid=None):
    """uid: người đang xem. Phiếu chờ duyệt kèm duyet_chan (vì sao người đó chưa duyệt được) và sua_chan (câu đó nếu họ đổi số lượng)."""
    p = one(db.execute(f'{_TONG} WHERE p.id=? GROUP BY p.id', (id_,)))
    if not p:
        raise Loi('Không tìm thấy phiếu', 404)
    p['dong'] = rows(db.execute(f"""SELECT d.id,d.ma,d.mau,d.size,d.goi_y,d.sl,d.ton,d.tb,d.ngay_het,{_VON} gia_von,COALESCE(NULLIF(s.ten,''),d.ma) ten
        FROM nh_dong d JOIN nh_phieu p ON p.id=d.phieu LEFT JOIN san_pham s ON s.ma=d.ma WHERE d.phieu=? ORDER BY d.id""", (id_,)))
    if p['tt'] == 'nhap':
        lam = _nguoi_lam(p)
        p['duyet_chan'], p['sua_chan'] = _cau_chan(db, lam, uid), _cau_chan(db, lam | {uid}, uid)
    del p['nguoi_sua']
    return p


def doc_ghi_chu(v):
    return chuoi(v, 500)
