"""Giám sát: thời gian web chạy, lượng truy cập, dung lượng, mã có bị sửa không, và cảnh báo có mở, nhận, đóng. Số nằm chung tệp suc-khoe.db.

Mỗi phút một vòng (suc_khoe._vong gọi phut()). Cảnh báo chỉ mở khi vượt mức nhiều phút liền, tự đóng khi ba phút liền ổn lại.
Mức nguy mới kêu chuông Chủ hệ thống; mức nên xem chỉ hiện ở màn Sức khỏe. Thêm loại cảnh báo: thêm vào xet()."""
import collections
import datetime as dt
import glob
import hashlib
import http.client
import json
import os
import socket
import sqlite3
import ssl
import threading
import time

from . import cai_dat_ht, du_an, goi_thue, kho_sao, nen, soi_tien_trinh, thong_bao
from .nen import Loi, bay_gio, chuoi, lui_ngay, nhat_ky, route
from .noi import nen_tep

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIU_CB = 365  # ngày giữ cảnh báo đã đóng và các lần web dừng
IM = 30  # phút: vừa đóng mà bị lại thì mở lại cảnh báo cũ, không kêu chuông lần nữa
ON = 3  # số phút liền ổn lại thì tự đóng
SCHEMA = """
CREATE TABLE IF NOT EXISTS luu_luong(gio TEXT PRIMARY KEY, c2 INTEGER NOT NULL, c3 INTEGER NOT NULL, c4 INTEGER NOT NULL, c5 INTEGER NOT NULL, byte INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS sap(tu TEXT PRIMARY KEY, den TEXT NOT NULL, vi TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS canh_bao(id INTEGER PRIMARY KEY, khoa TEXT NOT NULL, muc TEXT NOT NULL, tieu TEXT NOT NULL, ct TEXT NOT NULL, mo TEXT NOT NULL, cuoi TEXT NOT NULL, dong TEXT NOT NULL DEFAULT '',
  nhan TEXT NOT NULL DEFAULT '', nhan_luc TEXT NOT NULL DEFAULT '', ghi TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS canh_bao_mo ON canh_bao(dong, mo);
"""
# khóa: (tên, đơn vị, nên xem, nguy, thấp nhất, cao nhất, số phút liền). nên xem > nguy nghĩa là càng nhỏ càng nguy
NGUONG = {
    'cpu': ('CPU', '%', 75, 90, 30, 99, 5), 'ram': ('RAM', '%', 80, 92, 30, 99, 5), 'dia': ('Ổ đĩa', '%', 75, 90, 30, 99, 2), 'inode': ('Số tệp trên ổ', '%', 75, 90, 30, 99, 2),
    'ssl': ('Chứng chỉ https còn', 'ngày', 20, 7, 1, 60, 1), 'sao': ('Sao lưu gần nhất', 'giờ trước', 27, 30, 2, 240, 2), 'loi': ('Lượt mở hỏng trong 5 phút', 'lượt', 5, 20, 1, 1000, 2),
    'mk': ('Sai mật khẩu trong một giờ', 'lượt', 30, 100, 3, 10000, 1), 'tep': ('Tệp đang mở của một phần, so với tối đa', '%', 40, 60, 10, 95, 2),
    'ram_tang': ('Bộ nhớ một phần tăng đều trong ba giờ', 'MB', 100, 300, 30, 1000, 5)}
_khoa = threading.Lock()
_luu = {}  # giờ -> [c2, c3, c4, c5, byte]
_loi5 = collections.deque(maxlen=5)  # số lượt hỏng của năm phút gần nhất
_hong = 0  # số lượt hỏng từ vòng trước
_dem = {}  # khóa -> [số phút liền xấu, số phút liền nguy, số phút liền ổn]
_hong_web = 0  # số lần liền không mở được web


def nguong():
    """{khóa: (nên xem, nguy)}"""
    rieng = cai_dat_ht.lay().get('nguong') or {}
    return {k: tuple(rieng.get(k) or v[2:4]) for k, v in NGUONG.items()}


def muc(khoa, so, ng=None):
    c, n = (ng or nguong())[khoa]
    return 'nguy' if (so <= n if c > n else so >= n) else 'canh' if (so <= c if c > n else so >= c) else 'tot'


# ---------- Đo ----------
def dem(code, byte):
    """Gọi sau mỗi yêu cầu, chỉ cộng vào bộ nhớ."""
    global _hong
    gio = time.strftime('%Y-%m-%dT%H')
    with _khoa:
        _hong += code >= 500
        r = _luu.setdefault(gio, [0, 0, 0, 0, 0])
        r[min(max(code // 100, 2), 5) - 2] += 1
        r[4] += byte


def ghi(c):
    with _khoa:
        d = dict(_luu)
        _luu.clear()
    for k, r in d.items():
        c.execute('INSERT INTO luu_luong VALUES(?,?,?,?,?,?) ON CONFLICT DO UPDATE SET c2=c2+excluded.c2,c3=c3+excluded.c3,c4=c4+excluded.c4,c5=c5+excluded.c5,byte=byte+excluded.byte', (k, *r))


def inode():
    try:
        s = os.statvfs(nen.DU_LIEU)
        return round(100 - s.f_favail * 100 / s.f_files, 1) if s.f_files else None
    except (AttributeError, OSError):  # Windows không có
        return None


# ---------- Mở thử web ----------
_khoe = (0, True)


def khoe():
    """Cho /healthz: đọc được dữ liệu và mọi dự án đang bật đều chạy. Ai cũng gọi được nên phải nhớ câu trả lời: tốt thì nhớ 5 giây, chưa sẵn sàng chỉ nhớ nửa giây để vừa mở xong là báo được ngay."""
    global _khoe
    if not _khoe[0] or time.monotonic() - _khoe[0] > (5 if _khoe[1] else .5):
        try:
            nen.db().execute('SELECT 1 FROM tai_khoan LIMIT 1').fetchone()
            tot = all(d['trang_thai'] == 'chay' for d in du_an.danh_sach() if d['bat'])
        except sqlite3.Error:
            tot = False
        _khoe = (time.monotonic(), tot)
    return _khoe[1]


def mo_thu(ten):
    """Mở /healthz đúng đường người dùng đi: qua máy chủ web, có https. (mã trả lời hoặc 0, tiêu đề, lỗi)"""
    from . import may_chu
    c = None
    try:
        if ten:
            c = http.client.HTTPConnection('127.0.0.1', 443, timeout=10)
            c.sock = ssl.create_default_context().wrap_socket(socket.create_connection(('127.0.0.1', 443), 10), server_hostname=ten)
        else:
            c = http.client.HTTPConnection('127.0.0.1', may_chu.PORT, timeout=10)
        c.request('GET', '/healthz', headers={'Host': ten or '127.0.0.1'})
        r = c.getresponse()
        r.read()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, ''
    except (OSError, http.client.HTTPException) as e:
        return 0, {}, str(e)[:120]
    finally:
        c and c.close()


TIEU_DE = (('strict-transport-security', 'HSTS', 'Luôn mở bằng https'), ('content-security-policy', 'CSP', 'Không chạy mã lạ'), ('x-frame-options', 'X-Frame-Options', 'Trang khác không nhúng được CRM'),
           ('x-content-type-options', 'X-Content-Type-Options', 'Trình duyệt không đoán kiểu tệp'), ('referrer-policy', 'Referrer-Policy', 'Không lộ địa chỉ trang đang xem'))


def _ghi_sap(c, tu, den, vi):
    """Nối vào lần dừng gần nhất nếu liền nhau."""
    r = c.execute('SELECT * FROM sap ORDER BY tu DESC LIMIT 1').fetchone()
    if r and r['den'] >= tu:
        c.execute('UPDATE sap SET den=max(den,?) WHERE tu=?', (den, r['tu']))
    else:
        c.execute('INSERT OR REPLACE INTO sap VALUES(?,?,?)', (tu, den, vi))


def thoi_gian_chay(c, ngay):
    """Phần trăm thời gian web chạy, tính từ lúc bắt đầu đo. Máy tắt hẳn cũng tính là dừng."""
    dau = c.execute("SELECT luc FROM kiem WHERE ten='bat_dau_do'").fetchone()
    if not dau:
        return None
    tu = max(dau[0], lui_ngay(ngay))
    nay = dt.datetime.now()
    tong = (nay - dt.datetime.fromisoformat(tu)).total_seconds()
    ds = [dict(r) for r in c.execute('SELECT * FROM sap WHERE den>? ORDER BY tu DESC', (tu,))]
    dung = sum((dt.datetime.fromisoformat(r['den']) - dt.datetime.fromisoformat(max(r['tu'], tu))).total_seconds() for r in ds)
    return dict(pt=round(100 - dung * 100 / tong, 3) if tong > 60 else 100, tu=tu, lan=len(ds), phut=round(dung / 60), ds=ds[:50])


# ---------- Dung lượng, mã ----------
def _nang(d):
    kq, da = 0, set()
    for g, _, f in os.walk(d):
        for t in f:
            try:
                s = os.stat(os.path.join(g, t))
                if s.st_nlink < 2 or (s.st_dev, s.st_ino) not in da:  # hai tên cùng một tệp thì chỉ tính một lần
                    kq += s.st_size
                    da.add((s.st_dev, s.st_ino))
            except OSError:
                pass
    return kq


def dung_luong(cho=None):
    """Mỗi nơi nặng bao nhiêu, bảng nào nặng nhất, bản sao lưu mới nhất kèm mã kiểm. Đọc nhiều nên chỉ chạy mỗi ngày một lần, hoặc khi bấm Kiểm lại ngay."""
    noi, bang = [], []
    for e in sorted(os.scandir(nen.DU_LIEU), key=lambda e: e.name):
        if not e.is_dir():
            continue
        o = dict(ma=e.name, db=0, media=0, sao=0, log=0)
        for t in os.scandir(e.path):
            loai = 'sao' if t.name.startswith('sao-luu') else 'log' if '.log' in t.name else 'db' if '.db' in t.name else 'media'
            o[loai] += _nang(t.path) if t.is_dir() else t.stat().st_size
        ds = nen_tep.ds_ban(os.path.join(e.path, 'sao-luu'))
        if ds:
            with open(ds[-1], 'rb') as f:
                ma = hashlib.file_digest(f, 'sha256').hexdigest()
            o['ban_sao'] = dict(so=len(ds), luc=dt.datetime.fromtimestamp(os.path.getmtime(ds[-1])).isoformat(timespec='seconds'), byte=os.path.getsize(ds[-1]), sha=ma)
        noi.append(o)
        chinh = os.path.join(e.path, 'crm.db')
        if os.path.isfile(chinh):
            try:
                c = sqlite3.connect('file:' + chinh.replace('\\', '/').replace('?', '%3f').replace('#', '%23') + '?mode=ro', uri=True, timeout=5)
                try:
                    # chỉ mục tính vào bảng của nó
                    bang += [dict(ma=e.name, bang=b, byte=n) for b, n in c.execute("""SELECT COALESCE(m.tbl_name,s.name),SUM(s.pgsize) FROM dbstat s LEFT JOIN sqlite_schema m ON m.name=s.name
                        WHERE s.aggregate=1 GROUP BY 1 ORDER BY 2 DESC LIMIT 5""")]
                finally:
                    c.close()
            except sqlite3.Error:  # bản sqlite không kèm dbstat thì chỉ thiếu bảng này
                pass
    from . import may_o_dau  # tệp đó cần suc_khoe, suc_khoe cần tệp này
    return dict(noi=noi, bang=sorted(bang, key=lambda r: -r['byte'])[:10], ma=_nang(GOC) if os.name != 'nt' else 0, ngoai=may_o_dau.ngoai_crm(cho))


def dau_ma():
    """Dấu của từng tệp mã đang chạy, để biết có tệp nào bị sửa, thêm, xóa mà không qua cập nhật bản mới."""
    kq = {}
    for g in ('chay.py', 'loi', 'trung_tam'):
        for t in [os.path.join(GOC, g)] if g.endswith('.py') else [os.path.join(d, x) for d, _, f in os.walk(os.path.join(GOC, g)) if '__pycache__' not in d for x in f]:
            with open(t, 'rb') as f:
                kq[os.path.relpath(t, GOC).replace(os.sep, '/')] = hashlib.file_digest(f, 'sha256').hexdigest()
    return kq


_ma_dau, _ma_sai, _ma_luc = None, [], ''
TEP_KHOA = ('bi-mat*.json', 'bi-mat*.pem', 'khoa-*.pem', 'ket-noi-sheet.json')


def soi_ma():
    global _ma_dau, _ma_sai, _ma_luc
    nay = dau_ma()
    _ma_dau = _ma_dau or nay
    _ma_sai, _ma_luc = sorted(k for k in nay.keys() | _ma_dau.keys() if nay.get(k) != _ma_dau.get(k)), bay_gio()


def soi_khoa():
    """[(nơi, tệp, vì sao)] các tệp giữ khóa đang hỏng hoặc tài khoản khác trên máy đọc được. Chỉ nói tên tệp, không bao giờ mang nội dung."""
    ra = []
    for g in sorted(glob.glob(os.path.join(nen.DU_LIEU, '*', ''))):
        noi = os.path.basename(os.path.dirname(g))
        for t in sorted({t for m in TEP_KHOA for t in glob.glob(os.path.join(g, m))}):
            ten = os.path.basename(t)
            try:
                if os.name != 'nt' and ten != 'khoa-sao-luu.pem' and os.stat(t).st_mode & 0o077:  # khoa-sao-luu.pem là phần công khai, chỉ khóa được chứ không mở được
                    ra.append((noi, ten, 'tài khoản khác trên máy chủ đọc được'))
                with open(t, 'rb') as f:
                    d = f.read(1_000_000)
                if ten.endswith('.json') and not isinstance(json.loads(d), dict) or ten.endswith('.pem') and b'-----BEGIN' not in d:
                    raise ValueError
            except FileNotFoundError:  # vừa bỏ khóa đúng lúc soi
                continue
            except OSError:
                ra.append((noi, ten, 'CRM không đọc được'))
            except ValueError:
                ra.append((noi, ten, 'nội dung hỏng'))
    return ra


# ---------- Cảnh báo ----------
def xet(c, m):
    """({khóa: (mức, tiêu đề, chi tiết, số phút liền phải thấy)}, {khóa chưa đo được}). m: số đo máy phút này."""
    from . import suc_khoe as sk
    ng, kq, chua = nguong(), {}, set()

    def them(k, loai, so, tieu, ct):
        if so is None:
            return chua.add(k)
        r = muc(loai, so, ng)
        if r != 'tot':
            kq[k] = (r, tieu, ct, NGUONG[loai][6])
    ds = du_an.danh_sach()
    ten = {'trung-tam': 'Trung tâm', **{d['ma']: d['ten'] for d in ds}}
    tat = [d['ten'] for d in ds if d['bat'] and d['trang_thai'] != 'chay']
    if tat:
        kq['tat'] = ('nguy', f"{', '.join(tat)} đang không chạy", 'Người trong dự án chưa vào được.', 2)
    loi_web = doc(c, 'web')[1] if _hong_web else {}
    if _hong_web and not (tat and loi_web.get('ma') == 503):  # 503: trang vẫn mở được, chỉ báo có dự án dừng, đã nói ở dòng trên
        kq['web'] = ('nguy', 'Không mở được trang CRM', loi_web.get('loi') or 'Trang trả lời chậm quá 10 giây hoặc báo lỗi.', 2)
    con = f"{m['them'].get('dia_con') or 0:g}".replace('.', ',')
    them('cpu', 'cpu', m['cpu'], f"CPU máy chủ đang dùng {m['cpu'] or 0:.0f}%", 'Mọi màn có thể mở chậm.')
    them('ram', 'ram', m['ram'], f"RAM máy chủ đang dùng {m['ram'] or 0:.0f}%", 'Hết RAM thì dự án có thể tự dừng.')
    them('dia', 'dia', m['dia'], f"Ổ đĩa máy chủ đã dùng {m['dia'] or 0:.0f}%", f'Còn {con} GB. Đầy ổ là không lưu được đơn.')
    n = m['them'].get('inode')
    if n is not None:
        them('inode', 'inode', n, f'Số tệp trên ổ đã dùng {n:.0f}%', 'Hết chỗ cho tệp mới dù ổ còn trống.')
    soi_tien_trinh.xet(c, m, ten, them)
    n = sum(_loi5)
    them('loi', 'loi', n, f'{n} lượt mở bị hỏng trong 5 phút', 'Mở Sổ lỗi để biết hỏng ở đâu.')
    n = c.execute("SELECT COALESCE(SUM(lan),0) FROM an_ninh WHERE loai IN('sai_mk','bi_chan') AND gio=?", (time.strftime('%Y-%m-%dT%H'),)).fetchone()[0]
    them('mk', 'mk', n, f'{n} lượt sai mật khẩu trong giờ này', 'Có thể ai đó đang dò mật khẩu. Mở nhóm Bảo mật để xem.')
    het = doc(c, 'https')[1].get('het')
    if het:
        n = (dt.date.fromisoformat(het) - dt.date.today()).days
        them('ssl', 'ssl', n, f'Chứng chỉ https còn {n} ngày', 'Hết hạn là không ai mở được CRM.')
    dl, khong_sao, bat = doc(c, 'du_lieu')[1], {}, {'trung-tam', *(d['ma'] for d in ds if d['bat'])}
    for ma, r in dl.items():
        hong, gio = sk._sao_cua(ma, r)
        if hong:
            kq[f'hong-{ma}'] = ('nguy', f'{ten.get(ma, ma)}: {hong[0].lower()}{hong[1:]}', 'Dừng nhập liệu và gọi kỹ thuật ngay.', 2)
        elif gio and ma in ten:
            them(f'sao-{ma}', 'sao', gio, f'Sao lưu {ten[ma]} chưa chạy', f'Bản gần nhất từ {gio:.0f} giờ trước.')
        elif ma in bat:
            khong_sao[ma] = bool(r.get('sao'))
    for ma in _mat_sao(c, khong_sao):
        kq[f'sao-{ma}'] = ('nguy', f'{ten[ma]} chưa có bản sao lưu nào', 'Hỏng ổ là mất hết dữ liệu. Kiểm ổ đĩa còn chỗ, rồi mở lại dự án để nó tự sao lưu.', 2)
    if ngoai := kho_sao.hong_lau():
        kq['sao-ngoai'] = ('nguy', f'Sao lưu ra ngoài máy chủ hỏng {ngoai[0]} ngày liền', f'{ngoai[1]}. Mở Cài đặt hệ thống, mục Sao lưu, xử lý rồi bấm Sao lưu ngay.', 2)
    for noi, tep, vi in soi_khoa():
        kq[f'khoa-{noi}-{tep}'] = ('nguy', f'Tệp giữ khóa của {ten.get(noi, noi)} có vấn đề', f'{tep}: {vi}. Kết nối có thể dừng. Mở Kết nối và khóa bấm Thử, hỏng thì dán lại khóa.', 2)
    if _ma_sai:
        kq['ma'] = ('nguy', f'{len(_ma_sai)} tệp mã phần mềm bị sửa', 'Không qua cập nhật bản mới: ' + ', '.join(_ma_sai[:3]), 1)
    return kq, chua


def _mat_sao(c, khong):
    """Các nơi trong khong {mã: lần kiểm gần nhất từng thấy bản sao} phải báo vì không còn bản sao lưu nào. Nơi vừa mở trong ngày thì chưa báo: bản đầu tiên chưa kịp có."""
    cu = doc(c, 'chua_sao')[1]
    moi = {ma: cu[ma] if ma in cu else '' if tung else bay_gio() for ma, tung in khong.items()}  # '': từng có bản sao nay mất, báo ngay
    if moi != cu:
        luu(c, 'chua_sao', moi)
    return [ma for ma, tu in moi.items() if tu < lui_ngay(1)]


def _keu(k, tieu, ct, dau):
    if goi_thue.LA_KHACH:  # máy chủ do đơn vị vận hành trông, khách thuê không phải lo
        return
    thong_bao.bao('he_thong', thong_bao.vai('chu'), tieu, ct, 'suc-khoe', 'Xem sức khỏe', 'Hệ thống', khoa=f'cb:{dau}')


def _nguoi_canh(c):
    """Chương trình trông CRM bên ngoài vừa làm gì thì báo Chủ hệ thống. Lần đầu chỉ lấy mốc một giờ trước."""
    d = soi_tien_trinh.nguoi_canh()
    if not d:
        return
    moi = soi_tien_trinh.viec_moi(d, doc(c, 'nguoi_canh')[1].get('toi') or lui_ngay(1 / 24))
    for v in moi[-3:]:
        _keu('canh', str(v.get('viec', ''))[:120], str(v.get('vi', ''))[:300], 'ngoai:' + v['luc'])
    if moi:
        luu(c, 'nguoi_canh', {'toi': moi[-1]['luc']})


def soat(c, kq, chua=()):
    """Mở, nâng mức, đóng cảnh báo theo kết quả một vòng xet()."""
    nay = bay_gio()
    mo = {r['khoa']: r for r in c.execute("SELECT * FROM canh_bao WHERE dong=''")}
    for k, (mu, tieu, ct, can) in kq.items():
        d = _dem.setdefault(k, [0, 0, 0])
        d[0], d[1], d[2] = d[0] + 1, d[1] + 1 if mu == 'nguy' else 0, 0
        cu = mo.get(k)
        that = 'nguy' if d[1] >= can else 'canh'  # vọt lên mức nguy một phút thì chưa tính là nguy
        if cu:
            len_ = that == 'nguy' and cu['muc'] == 'canh'
            c.execute('UPDATE canh_bao SET muc=?,tieu=?,ct=?,cuoi=? WHERE id=?', ('nguy' if len_ else cu['muc'], tieu, ct, nay, cu['id']))
            if len_:
                _keu(k, tieu, ct, f"{cu['id']}:nguy")
        elif d[0] >= can:
            vua = c.execute('SELECT * FROM canh_bao WHERE khoa=? AND dong>=? ORDER BY id DESC LIMIT 1', (k, lui_ngay(IM / 1440))).fetchone()
            if vua:
                i, nang = vua['id'], that == 'nguy' and vua['muc'] == 'canh'
                c.execute("UPDATE canh_bao SET dong='',muc=?,tieu=?,ct=?,cuoi=? WHERE id=?", ('nguy' if nang else vua['muc'], tieu, ct, nay, i))
            else:
                i, nang = c.execute('INSERT INTO canh_bao(khoa,muc,tieu,ct,mo,cuoi) VALUES(?,?,?,?,?,?)', (k, that, tieu, ct, nay, nay)).lastrowid, that == 'nguy'
            if nang:
                _keu(k, tieu, ct, f'{i}:nguy')
    for k, cu in mo.items():
        if k in kq or k in chua:
            continue
        d = _dem.setdefault(k, [0, 0, 0])
        d[0], d[1], d[2] = 0, 0, d[2] + 1
        if d[2] >= ON:
            c.execute('UPDATE canh_bao SET dong=? WHERE id=?', (nay, cu['id']))
            if cu['muc'] == 'nguy':
                thong_bao.xong(thong_bao.vai('chu'), khoa=f"cb:{cu['id']}:nguy")
                _keu(k, 'Đã ổn lại: ' + cu['tieu'], f"Kéo dài từ {cu['mo'][11:16]} ngày {cu['mo'][8:10]}/{cu['mo'][5:7]}.", f"{cu['id']}:on:{nay[:13]}")
            del _dem[k]
    for k in [k for k in _dem if k not in kq and k not in mo and k not in chua]:
        del _dem[k]


def doc(c, ten):
    r = c.execute('SELECT luc,kq FROM kiem WHERE ten=?', (ten,)).fetchone()
    return (r['luc'], json.loads(r['kq'])) if r else ('', {})


def luu(c, ten, kq):
    c.execute('INSERT OR REPLACE INTO kiem VALUES(?,?,?)', (ten, bay_gio(), json.dumps(kq, ensure_ascii=False)))


def phut(c, m, lan):
    """Một vòng mỗi phút. Phần nào hỏng thì ghi sổ lỗi, phần sau vẫn chạy."""
    global _hong_web, _hong
    nay = bay_gio()
    c.execute("INSERT OR IGNORE INTO kiem VALUES('bat_dau_do',?,'{}')", (nay,))
    truoc = doc(c, 'nhip')[0]
    if truoc and lan == 0 and (dt.datetime.now() - dt.datetime.fromisoformat(truoc)).total_seconds() > 180:  # dưới ba phút là khởi động lại khi cập nhật
        _ghi_sap(c, truoc, nay, 'CRM hoặc máy chủ tắt')
    luu(c, 'nhip', {})
    with _khoa:
        _loi5.append(_hong)
        _hong = 0
    from . import may_chu
    ten = doc(c, 'https')[1].get('ten', '') if may_chu.PROXY else ''
    if lan and (ten or not may_chu.PROXY):
        ma, td, loi = mo_thu(ten)
        _hong_web = 0 if ma == 200 else _hong_web + 1
        if ma:
            luu(c, 'tieu_de', {k: k in td for k, _, _ in TIEU_DE})
        luu(c, 'web', {'ma': ma, 'loi': loi})
        if _hong_web >= 2:
            _ghi_sap(c, truoc or nay, nay, 'Mở trang không được' if not ma else 'Có dự án không chạy')
    if _ma_dau is None or lan % 60 == 0:
        soi_ma()
    if lan >= 2:  # vừa mở máy, dự án còn đang bật
        soat(c, *xet(c, m))
    _nguoi_canh(c)


def don(c):
    """Số từng phút giữ 2 ngày, cũ hơn gộp thành một dòng mỗi giờ."""
    moc = lui_ngay(2)[:13]
    c.execute('BEGIN IMMEDIATE')
    try:
        c.execute("""CREATE TEMP TABLE IF NOT EXISTS gop_may AS SELECT * FROM may WHERE 0""")
        c.execute('DELETE FROM gop_may')
        c.execute("INSERT INTO gop_may SELECT substr(luc,1,13)||':00',ROUND(AVG(cpu),1),ROUND(AVG(ram),1),ROUND(AVG(dia),1),ROUND(AVG(trao),1),MAX(them) FROM may WHERE luc<? GROUP BY substr(luc,1,13) HAVING COUNT(*)>1", (moc,))
        c.execute('DELETE FROM may WHERE luc<? AND substr(luc,1,13) IN(SELECT substr(luc,1,13) FROM gop_may)', (moc,))
        c.execute('INSERT OR REPLACE INTO may SELECT * FROM gop_may')
        c.execute("DELETE FROM canh_bao WHERE dong<>'' AND dong<?", (lui_ngay(GIU_CB),))
        c.execute('DELETE FROM sap WHERE den<?', (lui_ngay(GIU_CB),))
        c.execute('COMMIT')
    except BaseException:
        c.execute('ROLLBACK')
        raise


# ---------- Cho màn hình ----------
def xem(c, tu):
    """Phần giám sát gộp vào /tt/api/suc-khoe."""
    luc_dl, dl = doc(c, 'dung_luong')
    td = doc(c, 'tieu_de')[1]
    return dict(chay=thoi_gian_chay(c, 30), cb=[dict(r) for r in c.execute("SELECT * FROM canh_bao WHERE dong='' OR mo>=? ORDER BY dong<>'',muc='nguy' DESC,mo DESC LIMIT 200", (tu,))],
                luu={r['gio']: [r['c2'], r['c3'], r['c4'], r['c5'], r['byte']] for r in c.execute('SELECT * FROM luu_luong WHERE gio>=?', (tu[:13],))},
                nang={**dl, 'luc': luc_dl} if dl else None, tieu_de=[dict(ten=t, y=y, co=td[k]) for k, t, y in TIEU_DE if k in td], ma=dict(luc=_ma_luc, sai=_ma_sai[:20], tong=len(_ma_dau or ())),
                nguong=[dict(khoa=k, ten=v[0], don=v[1], canh=a, nguy=b, it=v[4], nhieu=v[5], phut=v[6], goc=list(v[2:4])) for k, v in NGUONG.items() for a, b in [nguong()[k]]])


@route('POST', '/tt/api/suc-khoe/nhan', vai=('chu',))
def nhan(x):
    """{id, ghi}: có người đang lo cảnh báo này. Ghi tên, giờ, ghi chú."""
    from . import suc_khoe
    i, g = nen.so_nguyen(x.body.get('id')), chuoi(x.body.get('ghi') or '', 300)
    c = suc_khoe.mo()
    try:
        r = c.execute('SELECT tieu FROM canh_bao WHERE id=?', (i,)).fetchone()
        if not r:
            raise Loi('Không thấy cảnh báo này', 404)
        c.execute('UPDATE canh_bao SET nhan=?,nhan_luc=?,ghi=? WHERE id=?', (x.user['ten'], bay_gio(), g, i))
    finally:
        c.close()
    nhat_ky(x.user['id'], 'Nhận xử lý cảnh báo', r['tieu'])


@route('POST', '/tt/api/suc-khoe/nguong', vai=('chu',))
def dat_nguong(x):
    """{khoa: [nên xem, nguy]}; gửi đủ các mức muốn đổi."""
    moi, doi, nay = dict(cai_dat_ht.lay().get('nguong') or {}), [], nguong()
    for k, v in x.body.items():
        g = NGUONG.get(k)
        if not g or not isinstance(v, list) or len(v) != 2 or any(type(i) is not int for i in v):
            raise Loi('Mức cảnh báo chưa đúng')
        if any(not g[4] <= i <= g[5] for i in v):
            raise Loi(f'{g[0]}: nhập từ {g[4]} tới {g[5]} {g[1]}')
        if v[0] == v[1] or (v[0] > v[1]) != (g[2] > g[3]):
            raise Loi(f"{g[0]}: mức nguy phải {'nhỏ' if g[2] > g[3] else 'lớn'} hơn mức nên xem")
        if tuple(v) != nay[k]:
            doi.append(f'{g[0]}: {nay[k][0]}, {nay[k][1]} thành {v[0]}, {v[1]} {g[1]}')
            moi[k] = v
    if doi:
        cai_dat_ht.dat('nguong', moi)
        nhat_ky(x.user['id'], cai_dat_ht.VIEC, 'Mức cảnh báo. ' + '; '.join(doi))
