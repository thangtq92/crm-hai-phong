"""API đi đơn: chọn nhà vận chuyển, gửi, theo dõi mã vận đơn. Gửi chỉ là xếp việc; pk_di gửi từng đơn ở nền rồi báo kết quả qua /tt."""
import datetime as dt
import json
import time

from . import api_don, don_chan, don_pos, du_an, rules  # noqa: F401  api_don nạp trước để api_don_loat không bị nạp vòng
from .api_don_loat import _ids
from .api_pos_kho import chua_nhap
from .core import Loi, chuoi, ngoai_khoa, nhat_ky, one, route, rows, tien
from .nguon import cau_hinh, ghi_cau_hinh, lay_khoa, pancake as pc, pk_day, pk_di, pk_len

GOC, QUYEN = '/api/di-don', 'don_tao'


def _hang(x):
    db, ch = x.db, cau_hinh(x.db, pc.NGUON)
    st = cau_hinh(db, pk_di.MA_LUU)
    ds, luc, phan = pk_di.ds_hang(db), st.get('luc', ''), (ch.get('phan') or {}).get(pk_di.MA) or {}
    thu = dt.datetime.fromtimestamp(phan.get('thu', 0)).isoformat(timespec='seconds')
    return {'hang': ds, 'luc': luc, 'loi': st.get('loi') or (phan.get('loi', '') if thu >= luc else ''), 'mac': pk_di.mac_dinh(db, x.user['id'], ds), 'bat': pk_day.bat(db)}


@route('GET', GOC + '/hang', quyen=QUYEN)
def hang(x):
    return _hang(x)


@route('POST', GOC + '/dong_bo', quyen='cd_du_lieu')
def dong_bo(x):
    ch, khoa = cau_hinh(x.db, pc.NGUON), lay_khoa(pc.NGUON)
    if not pk_day.cho_phep() or not ch.get('bat') or not khoa:
        raise Loi('Chưa nối với POS Cake')
    loi = ''
    with ngoai_khoa():
        try:
            d = pk_di.lay(pc.Goi(khoa, 11), ch)
        except pc.LoiPancake as e:
            loi = 'Khóa API chưa được xem nhà vận chuyển' if e.khoa else e.msg
    if cau_hinh(x.db, pc.NGUON).get('lan') != ch.get('lan'):
        raise Loi('Kết nối vừa được đổi, bấm lại lần nữa', 409)
    try:
        if not loi:
            pk_di.ghi(x.db, ch, d)
    except pc.LoiPancake as e:
        loi = e.msg
    if loi:
        ghi_cau_hinh(x.db, pk_di.MA_LUU, {**cau_hinh(x.db, pk_di.MA_LUU), 'loi': loi})
        x.db.commit()  # báo lỗi thì máy chủ bỏ mọi thứ chưa lưu
        raise Loi(loi)
    return _hang(x)


# ---------- Bảng phí ----------
@route('GET', GOC + '/phi', quyen=QUYEN)
def phi(x):
    tb = pk_len.thuc_te(x.db)
    return {'hang': [{**h, 'so_don': tb.get(h['ten'], (0, 0))[0], 'phi_tb': tb.get(h['ten'], (0, 0))[1]} for h in pk_len.hang(x.db)]}


@route('POST', GOC + '/phi', quyen='cd_gia')
def luu_phi(x):
    pk_len.luu_phi(x.db, x.body.get('bang'))
    nhat_ky(x.db, x.user['id'], 'Bảng phí vận chuyển', '; '.join(f"{h['ten']}: " + (', '.join(f"{g['ten']} {tien(g['phi'])}" for g in h['goi']) or 'chưa khai') for h in pk_len.hang(x.db)))
    return phi(x)


def _don(x, oid):
    o = one(x.db.execute('SELECT * FROM orders WHERE id=?', (oid,)))
    if not o:
        raise Loi('Không tìm thấy đơn hàng', 404)
    rules.lay_khach(x.db, o['customer_id'], x.user)
    return o


def _tung_don(x, lam):
    """Chạy lam(o) cho từng đơn đã chọn, đơn nào vướng thì bỏ qua kèm lý do."""
    xong, bo = [], []
    for oid in _ids(x.body.get('ids')):
        o = None
        try:
            o = _don(x, oid)
            xong.append(lam(o))
        except Loi as e:
            bo.append({'id': oid, 'ten': o['receiver'] if o else '', 'vi': e.msg, **({'chan': 1} if isinstance(e, don_chan.Chan) and e.goi else {})})
    return xong, bo


# ---------- Xem trước ----------
def _thieu(db, o, con):
    """Món thiếu hàng ở kho sẽ xuất: kho ghi trên đơn POS Cake, chưa có thì kho đã chọn khi bật đẩy. So với số thật trong kho, vì số bán được có thể đã trừ sẵn chính đơn này.
    con giữ số còn lại qua các đơn trong lượt: hai đơn cùng lấy một cái cuối thì đơn sau báo thiếu. Không có số tồn thì không báo."""
    p = db.execute('SELECT kho_id,tt_goc FROM don_pos WHERE order_id=?', (o['id'],)).fetchone()
    if p and str(p[1]) == '9':  # Chờ chuyển hàng: POS Cake đã trừ kho cho chính đơn này
        return []
    if chua_nhap(db):  # cửa hàng không quản kho ở POS Cake: số 0 không nói lên điều gì
        return []
    kho, luat, kq = p and p[0] or str(cau_hinh(db, pk_day.MA_CH).get('kho') or ''), du_an.luat(), []
    for d in rows(db.execute("SELECT d.ma,d.mau_sac,d.size,SUM(d.so_luong) sl,s.ten,s.mau_sac ds_mau,s.size ds_size FROM don_dong d LEFT JOIN san_pham s ON s.ma=d.ma WHERE order_id=? GROUP BY 1,2,3", (o['id'],))):
        k = kho, d['ma'], d['mau_sac'], d['size']
        if k not in con:
            viet = lambda loai, cot, v: luat.chuan_bien_the(loai, v, json.loads(d[cot] or '[]')) if v else ''
            co = [r for r in rows(db.execute("""SELECT b.mau,b.size,t.ban,t.that,t.an FROM sp_ngoai n JOIN pos_bt b ON b.id=n.ma_ngoai JOIN pos_ton t ON t.bt=b.id
                    WHERE n.nguon=? AND n.ma=? AND t.kho IN(?,'')""", (pc.NGUON, d['ma'], kho)))
                  if (not d['mau_sac'] or viet('mau_sac', 'ds_mau', r['mau']) == d['mau_sac']) and (not d['size'] or viet('size', 'ds_size', r['size']) == d['size'])]
            con[k] = sum(max(r['that'], r['ban'], 0) for r in co) if co and not any(r['an'] for r in co) else None
        if con[k] is not None:
            if con[k] < d['sl']:
                kq.append(' '.join(t for t in (d['ten'] or d['ma'], d['mau_sac'], d['size']) if t) + f": cần {d['sl']}, kho còn {con[k]}")
            con[k] = max(con[k] - d['sl'], 0)
    return kq


@route('POST', GOC + '/xem', quyen=QUYEN)
def xem(x):
    con = {}

    def mot(o):
        pk_di.kiem_don(x.db, o)
        don_pos.kem(x.db, [o])
        return {'so_hoan': o.get('so_hoan'), 'id': o['id'], 'ten': o['receiver'], 'sdt': o['phone'], 'dia_chi': o['address'], 'tong': o['total'], 'thu_ho': o['total'] if o['pay'] == 'COD' and not o['paid_at'] else 0,
                'hang': o['hang'], 'van_chuyen': o['van_chuyen'], 'thieu_hang': _thieu(x.db, o, con)}
    duoc, bo = _tung_don(x, mot)
    return {'duoc': duoc, 'bo_qua': bo}


# ---------- Gửi, theo dõi ----------
@route('POST', GOC + '/gui', quyen=QUYEN)
def gui(x):
    db, uid = x.db, x.user['id']
    hang_, tk = pk_di.chon_hang(db, chuoi(x.body.get('hang'), 40), chuoi(x.body.get('tk'), 40))

    def mot(o):
        pk_di.xep_di(db, o['id'], uid, hang_, tk)
        return o['id']
    xong, bo = _tung_don(x, mot)
    if xong:
        pk_di.nho_mac(db, uid, hang_, tk)
        ten = next(h['ten'] for h in pk_di.ds_hang(db) if h['id'] == hang_)
        nhat_ky(db, uid, 'Đi đơn', f"Gửi {len(xong)} đơn cho {ten}: " + ', '.join(f'#{i}' for i in xong))
        db.commit()  # vòng nền phải thấy việc trước khi được đánh thức
        pk_di.danh_thuc()
    return {'xong': xong, 'bo_qua': bo}


def _cua_minh(x, ids):
    if x.co('xem_het'):
        return ids
    return [r[0] for r in x.db.execute('SELECT o.id FROM json_each(?) i JOIN orders o ON o.id=i.value JOIN customers c ON c.id=o.customer_id WHERE c.owner_id=?', (json.dumps(ids), x.user['id']))]


@route('POST', GOC + '/kiem', quyen=QUYEN)
def kiem(x):
    """Hỏi lại mã vận đơn ngay. Chờ tối đa 8 giây rồi trả tình hình, còn lại màn hình tự hỏi tiếp qua /tt. Chỉ đọc ở POS Cake, không gửi lại."""
    db, ids = x.db, _cua_minh(x, _ids(x.body.get('ids')))
    if not pk_day.bat(db):
        raise Loi('Chưa bật đẩy đơn sang POS Cake')
    a = json.dumps(ids)
    if db.execute("UPDATE pos_di SET tt='cho_ma', hen=0 WHERE gui>0 AND tt IN('cho_ma','loi') AND order_id IN(SELECT value FROM json_each(?))", (a,)).rowcount:
        db.commit()
        pk_di.danh_thuc()
        het = time.monotonic() + 8
        while time.monotonic() < het and db.execute("SELECT 1 FROM pos_di WHERE tt='cho_ma' AND hen=0 AND order_id IN(SELECT value FROM json_each(?))", (a,)).fetchone():
            with ngoai_khoa():
                time.sleep(.15)
    return {'ds': pk_di.tinh_hinh(db, ids)}


@route('GET', GOC + '/tt', quyen=QUYEN)
def tt(x):
    return {'ds': pk_di.tinh_hinh(x.db, _cua_minh(x, _ids([i for i in (x.q.get('ids') or '').split(',') if i])))}
