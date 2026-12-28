"""Mẫu quảng cáo: đọc mẫu từ tên bài, gắn tay khi tên không theo quy tắc, và thử mẫu có kết luận.

Chỉ đọc số đã nạp sẵn (fb_qc_ngay, đơn POS Cake), không gọi ra Facebook, không đụng chiến dịch nào.
Quy tắc tên (đề xuất): trong tên bài có <mã hàng>-M<số mẫu>, ví dụ "BD522-M03 mặc thử tại nhà". Cùng một mẫu chạy ở nhiều bài thì giữ nguyên cụm đó.
Lần thử: số đơn cần có đặt trước, bắt đầu rồi thì khóa số đơn, danh sách mẫu và danh sách bài. Kết luận tính đúng một lần, ở ngày đầu tiên đủ số đơn;
đơn về sau ngày đó không làm đổi kết luận, để không phải cứ xem mỗi ngày tới khi thấy chênh là dừng."""
import json
import math
import re
from collections import defaultdict

from crm import core
from crm.core import Loi, bay_gio, bo_dau, cong_ngay, hom_nay, one, rows

from . import ads_that

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS mau_gan(qc_id TEXT PRIMARY KEY, mau TEXT NOT NULL, user_id INTEGER, luc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mau_thu(id INTEGER PRIMARY KEY AUTOINCREMENT, ten TEXT NOT NULL, can_don INTEGER NOT NULL, cac_mau TEXT NOT NULL, tt TEXT NOT NULL DEFAULT 'nhap',
  tu TEXT NOT NULL DEFAULT '', user_id INTEGER, tao_luc TEXT NOT NULL, xong_luc TEXT NOT NULL DEFAULT '', xong_boi INTEGER, ket_qua TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS mau_thu_qc(thu_id INTEGER NOT NULL, qc_id TEXT NOT NULL, mau TEXT NOT NULL, PRIMARY KEY(thu_id, qc_id));
CREATE INDEX IF NOT EXISTS fb_n_qc ON fb_qc_ngay(qc_id, ngay);
"""

TEN_MAU = re.compile(r'(?<![A-Z0-9])(BD\d{3})[-_]M(\d{1,3})(?![A-Z0-9])')
VI_DU = 'BD522-M03'
CAN_DON = (30, 1000)      # số đơn cần có, tính chung các mẫu trong lần thử: ít nhất, nhiều nhất
SO_MAU = (2, 4)
SAI = 0.05                # chênh lệch mà may rủi tạo ra với khả năng dưới mức này thì mới gọi là hơn
PHAN_IT_NHAT = 1 / 3      # mỗi mẫu phải tiêu ít nhất từng này so với phần chia đều, ít hơn thì chưa có cơ hội ra đơn
XEM = 30                  # số ngày nhìn lại khi liệt kê bài


# ---------- Tên mẫu ----------
def mau_tu_ten(ten):
    """'Bản 2 BD522-M3 mặc thử' -> 'BD522-M03'. Không theo quy tắc, hoặc tên nhắc hai mẫu khác nhau -> ''."""
    co = {f'{m[1]}-M{int(m[2]):02d}' for m in TEN_MAU.finditer(bo_dau(ten).upper())}
    return co.pop() if len(co) == 1 else ''


def doc_mau(v):
    s = core.chuoi(v, 60)
    m = TEN_MAU.fullmatch(bo_dau(s).upper())
    if not m:
        raise Loi(f'Tên mẫu gồm mã hàng và số mẫu, ví dụ {VI_DU}')
    return f'{m[1]}-M{int(m[2]):02d}'


def cac_bai(db):
    """Bài có tiêu tiền trong 30 ngày đủ số gần nhất: [{id, ten, camp, tk, ma, chi, mau, nguon: 'ten'|'tay'|''}]. Tên đúng quy tắc thì theo tên, không thì theo gắn tay."""
    nd = ads_that.ngay_du(db)
    if not nd:
        return []
    ds = rows(db.execute("""SELECT n.qc_id id, COALESCE(q.ten,'') ten, c.ten camp, c.tk, c.ma, c.bat, SUM(n.chi) chi, COALESCE(g.mau,'') tay FROM fb_qc_ngay n
        JOIN fb_camp c ON c.id=n.camp_id LEFT JOIN fb_qc q ON q.id=n.qc_id LEFT JOIN mau_gan g ON g.qc_id=n.qc_id
        WHERE n.nguon='fb' AND c.mess=1 AND n.ngay BETWEEN ? AND ? GROUP BY n.qc_id HAVING SUM(n.chi)>0 ORDER BY SUM(n.chi) DESC, n.qc_id""", (cong_ngay(nd, 1 - XEM), nd)))
    for r in ds:
        tay, ten = r.pop('tay'), mau_tu_ten(r['ten'])
        r.update(mau=ten or tay, nguon='ten' if ten else 'tay' if tay else '')
    return ds


def gan(db, qc_id, mau, uid):
    """Gắn tay một bài vào mẫu, mau='' là bỏ gắn. Tên đã theo quy tắc thì không cho gắn, để một bài không mang hai mẫu."""
    r = one(db.execute('SELECT q.ten FROM fb_qc q JOIN fb_camp c ON c.id=q.camp_id WHERE q.id=? AND c.mess=1', (qc_id,)))
    if not r:
        raise Loi('Không thấy bài quảng cáo này, hãy tải lại', 409)
    if mau_tu_ten(r['ten']):
        raise Loi('Tên bài đã ghi rõ mẫu. Muốn đổi thì sửa tên bài trên Facebook')
    db.execute('DELETE FROM mau_gan WHERE qc_id=?', (qc_id,))
    if mau:
        db.execute('INSERT INTO mau_gan(qc_id,mau,user_id,luc) VALUES(?,?,?,?)', (qc_id, mau, uid, bay_gio()))


# ---------- So sánh ----------
def xac_suat(a, b, p):
    """Khả năng may rủi tạo ra mức lệch từ a so với b đơn trở lên, khi hai mẫu ngang nhau và mẫu đầu tiêu phần p số tiền (kiểm nhị thức hai phía)."""
    n = a + b
    if not n or not 0 < p < 1:
        return 1.0
    lp, lq = math.log(p), math.log(1 - p)
    m = [math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * lp + (n - k) * lq) for k in range(n + 1)]
    return min(1.0, sum(x for x in m if x <= m[a] * (1 + 1e-9)))


def nhan_ra(can_don):
    """Với hai mẫu tiêu bằng nhau, mẫu tốt phải ra gấp mấy lần đơn thì lần thử mới dễ nhận ra (khoảng 8 trên 10 lần). None: chưa đủ đơn để nhận ra."""
    d = 1.4 / math.sqrt(can_don)
    return round((.5 + d) / (.5 - d), 1) if d < .5 else None


def ket_luan(tong):
    """tong: {mẫu: {chi, don}}, đã đủ số đơn. -> (kq 'hon'|'hoa', mẫu đứng đầu hoặc '', các mẫu kém hẳn mẫu đứng đầu).
    So bằng số đơn trên cùng số tiền. Nhiều mẫu thì chia mức sai cho số cặp, vì so càng nhiều cặp càng dễ gặp chênh lệch may rủi."""
    thu = sorted(tong, key=lambda m: (-tong[m]['don'] / tong[m]['chi'], m))
    dau, cap = thu[0], len(thu) * (len(thu) - 1) // 2
    kem = [m for m in thu[1:] if xac_suat(tong[dau]['don'], tong[m]['don'], tong[dau]['chi'] / (tong[dau]['chi'] + tong[m]['chi'])) < SAI / cap]
    return ('hon', dau, kem) if len(kem) == len(thu) - 1 else ('hoa', '', kem)


def tinh(can_don, cac_mau, so, ngay_co):
    """so: {mẫu: {ngày: [chi, đơn, doanh thu]}}; ngay_co: các ngày đã có số chi, tăng dần. Ngày chưa có số chi thì bỏ cả chi lẫn đơn của ngày đó.
    -> dict(kq 'chua'|'hoa'|'hon', chu, dau, kem, chot, mau [{mau, chi, don, dt}], don)"""
    tong = {m: dict(chi=0, don=0, dt=0) for m in cac_mau}
    chot = lech = ''
    for n in ngay_co:
        for m in cac_mau:
            v = so.get(m, {}).get(n, (0, 0, 0))
            for k, x in zip(('chi', 'don', 'dt'), v):
                tong[m][k] += x
        chi = sum(t['chi'] for t in tong.values())
        if sum(t['don'] for t in tong.values()) >= can_don and chi:
            it = [m for m in cac_mau if tong[m]['chi'] < chi / len(cac_mau) * PHAN_IT_NHAT]
            lech = it[0] if it else ''
            if not it:
                chot = n
                break
    don = sum(t['don'] for t in tong.values())
    ra = dict(kq='chua', dau='', kem=[], chot=chot, don=don, mau=[dict(mau=m, **tong[m]) for m in cac_mau])
    if not chot:
        return ra | dict(chu=f'{lech} mới được chạy rất ít tiền so với mẫu còn lại, chưa so công bằng được' if lech else f'Có {don} trên {can_don} đơn cần có, còn thiếu {can_don - don}')
    kq, dau, kem = ket_luan(tong)
    chu = f'{dau} ra nhiều đơn hơn trên cùng số tiền, chênh lệch vượt mức may rủi' if kq == 'hon' else 'Chênh lệch nằm trong mức may rủi, chưa mẫu nào hơn hẳn'
    if kq == 'hoa' and kem:
        chu = f"Chưa tách được mẫu đứng đầu. {', '.join(kem)} kém hẳn"
    return ra | dict(kq=kq, dau=dau, kem=kem, chu=chu)


# ---------- Lần thử ----------
def _so_thu(db, ds, nd):
    """{id lần thử: {mẫu: {ngày: [chi, đơn, doanh thu]}}} và các ngày đã có số chi, lấy một lượt cho mọi lần thử."""
    ids, tu = json.dumps([t['id'] for t in ds]), min(t['tu'] for t in ds)
    thuoc = defaultdict(list)
    for t, q, m in db.execute('SELECT thu_id,qc_id,mau FROM mau_thu_qc WHERE thu_id IN(SELECT value FROM json_each(?))', (ids,)):
        thuoc[q].append((t, m))
    qc = json.dumps(list(thuoc))
    ra = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: [0, 0, 0])))
    for q, n, chi in db.execute("SELECT qc_id,ngay,chi FROM fb_qc_ngay WHERE nguon='fb' AND qc_id IN(SELECT value FROM json_each(?)) AND ngay BETWEEN ? AND ?", (qc, tu, nd)):
        for t, m in thuoc[q]:
            ra[t][m][n][0] += chi
    for q, n, don, dt in db.execute(f"""SELECT qc_id,ngay,COUNT(*),SUM(doanh_thu) FROM {ads_that.DON} WHERE chot=1 AND mess=1 AND ngay BETWEEN ? AND ?
            AND qc_id IN(SELECT value FROM json_each(?)) GROUP BY qc_id,ngay""", (tu, nd, qc)):
        for t, m in thuoc[q]:
            ra[t][m][n][1] += don
            ra[t][m][n][2] += dt or 0
    return ra, [r[0] for r in db.execute("SELECT DISTINCT ngay FROM fb_qc_ngay WHERE nguon='fb' AND ngay BETWEEN ? AND ? ORDER BY ngay", (tu, nd))]


def _du_toi(db, ds, nd):
    """{id lần thử: ngày cuối mọi tài khoản của nó đã lấy đủ số}. Một tài khoản hỏng thì đơn vẫn về mà tiền chi thiếu, tính tiếp là kết luận sai."""
    du, ra = ads_that.du_tk(db), {}
    for t, tk in db.execute("""SELECT DISTINCT m.thu_id, c.tk_id FROM mau_thu_qc m JOIN fb_qc q ON q.id=m.qc_id JOIN fb_camp c ON c.id=q.camp_id
            WHERE m.thu_id IN(SELECT value FROM json_each(?))""", (json.dumps([t['id'] for t in ds]),)):
        ra[t] = min(ra.get(t, nd), du.get(tk, nd))
    return ra


def kem_ket_qua(db, ds):
    """Thêm kq cho từng lần thử. Nháp thì chưa có; đã kết thúc thì đọc lại đúng kết quả lúc kết thúc."""
    nd = ads_that.ngay_du(db) or ''
    chay = [t for t in ds if t['tt'] == 'chay' and t['tu'] <= nd]
    so, ngay = _so_thu(db, chay, nd) if chay else ({}, [])
    du = _du_toi(db, chay, nd) if chay else {}
    for t in ds:
        t['cac_mau'] = json.loads(t['cac_mau'])
        cu = json.loads(t.pop('ket_qua') or 'null')
        co = [n for n in ngay if t['tu'] <= n <= du.get(t['id'], nd)]
        t['kq'] = cu or (tinh(t['can_don'], t['cac_mau'], so.get(t['id'], {}), co) if t['tt'] == 'chay' else None)
        t['nhan_ra'] = nhan_ra(t['can_don']) if len(t['cac_mau']) == 2 else None  # công thức chỉ đúng cho hai mẫu
        t['den'] = nd if t['tt'] == 'chay' and t['tu'] <= nd else ''
        t['bo_ngay'] = (core.dt.date.fromisoformat(nd) - core.dt.date.fromisoformat(t['tu'])).days + 1 - len(co) if t['den'] else 0
    return ds


def ds_thu(db, trang, moi):
    ds = rows(db.execute("""SELECT t.*, COALESCE(u.name,'') nguoi, (SELECT COUNT(*) FROM mau_thu_qc q WHERE q.thu_id=t.id) so_bai FROM mau_thu t LEFT JOIN users u ON u.id=t.user_id
        ORDER BY CASE t.tt WHEN 'chay' THEN 0 WHEN 'nhap' THEN 1 ELSE 2 END, t.id DESC LIMIT ? OFFSET ?""", (moi, (trang - 1) * moi)))
    return kem_ket_qua(db, ds), db.execute('SELECT COUNT(*) FROM mau_thu').fetchone()[0]


def mot_thu(db, id_):
    r = one(db.execute('SELECT * FROM mau_thu WHERE id=?', (id_,)))
    if not r:
        raise Loi('Lần thử này không còn, hãy tải lại', 409)
    return r


def luu_nhap(db, cu, d, uid):
    """Tạo hoặc sửa bản nháp. Đã bắt đầu thì mọi thứ đã khóa."""
    d = d | dict(cac_mau=json.dumps(d['cac_mau']))
    if not cu:
        return core.chen(db, 'mau_thu', d | dict(user_id=uid, tao_luc=bay_gio()))
    if cu['tt'] != 'nhap' or not db.execute("UPDATE mau_thu SET ten=?,can_don=?,cac_mau=? WHERE id=? AND tt='nhap'", (d['ten'], d['can_don'], d['cac_mau'], cu['id'])).rowcount:
        raise Loi('Lần thử đã bắt đầu nên không đổi được số đơn hay mẫu nữa. Cần đổi thì kết thúc rồi tạo lần thử mới', 409)
    return cu['id']


def bat_dau(db, t):
    """Khóa số đơn, mẫu và danh sách bài. Tính từ ngày mai để không lẫn số đã nhìn thấy trước đó."""
    if t['tt'] != 'nhap':
        raise Loi('Lần thử này đã bắt đầu rồi', 409)
    cac = json.loads(t['cac_mau'])
    bai = [(t['id'], b['id'], b['mau']) for b in cac_bai(db) if b['mau'] in cac]
    thieu = [m for m in cac if m not in {b[2] for b in bai}]
    if thieu:
        raise Loi(f"Mẫu {', '.join(thieu)} chưa có bài nào trong số liệu {XEM} ngày gần nhất. Bài mới lên thì chờ có số của một ngày, tên không theo quy tắc thì gắn tay trước")
    if not db.execute("UPDATE mau_thu SET tt='chay',tu=? WHERE id=? AND tt='nhap'", (cong_ngay(hom_nay(), 1), t['id'])).rowcount:
        raise Loi('Lần thử này đã bắt đầu rồi', 409)
    db.executemany('INSERT INTO mau_thu_qc(thu_id,qc_id,mau) VALUES(?,?,?)', bai)
    return len(bai)


def ket_thuc(db, t, uid):
    """Cất kết quả lúc này. Chưa đủ đơn thì kết quả cất lại vẫn là chưa kết luận."""
    if t['tt'] != 'chay':
        raise Loi('Lần thử này chưa bắt đầu hoặc đã kết thúc', 409)
    kq = kem_ket_qua(db, [dict(t)])[0]['kq']
    db.execute("UPDATE mau_thu SET tt='xong',xong_luc=?,xong_boi=?,ket_qua=? WHERE id=? AND tt='chay'", (bay_gio(), uid, json.dumps(kq, ensure_ascii=False), t['id']))
    return kq
