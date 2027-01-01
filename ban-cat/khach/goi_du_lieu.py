"""Đụng vào tệp của người khác thì chạy bằng chính tài khoản của người đó, không bao giờ bằng quyền quản trị (khach-crm gọi qua runuser).
  lay <thư mục>   in các yêu cầu đang chờ rồi xóa tệp, mỗi dòng một JSON (tài khoản crm)
  dem <thư mục>   {nguoi, byte, lan_dung, dung_7, ai}: chỉ số đếm, ngày và tiền của một khách, không tên người, không nội dung (tài khoản của khách)
  sao <thư mục>   gói cả kho của khách thành .tgz ra stdout, tệp dữ liệu chép bằng cách an toàn khi đang chạy
  thu <thư mục>   nhận một gói .tgz ở stdin, mở ở chỗ tạm, so với kho đang chạy rồi xóa chỗ tạm. In {dat, vi, bang, lech}, không in số liệu của khách"""
import contextlib
import datetime as dt
import glob
import gzip
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tarfile
import tempfile
import time
import zlib

viec, goc = sys.argv[1], os.path.abspath(sys.argv[2])
BO = re.compile(r'\.(db-wal|db-shm|db-journal|log(\.\d+)?|tam)$|[\\/]noi-rieng\.db$')  # noi-rieng.db: ghi chú chỉ hai người đọc, không vào gói nào


def lay():
    for t in sorted(os.listdir(goc))[:50] if os.path.isdir(goc) else ():
        f = os.path.join(goc, t)
        if not re.fullmatch(r'\d{14}-[0-9a-f]{8}\.json', t) or os.path.islink(f) or not os.path.isfile(f):
            continue
        if os.path.getsize(f) <= 8192:
            with open(f, encoding='utf-8') as h:
                chu = h.read()
            try:
                print(json.dumps(json.loads(chu)))
            except ValueError:
                pass
        os.remove(f)


def cac_tep():
    for d, con, tep in os.walk(goc):
        con[:] = sorted(c for c in con if not os.path.islink(os.path.join(d, c)) and c not in ('sao-luu', '__pycache__'))
        for t in sorted(tep):
            f = os.path.join(d, t)
            if not os.path.islink(f) and os.path.isfile(f):
                yield f


def mo_doc(tep):
    return sqlite3.connect('file:' + tep.replace('\\', '/') + '?mode=ro', uri=True, timeout=5)


def nguoi_dung(tt, c, nay):
    """Ngày dùng gần nhất ('' là chưa ai vào) và số người đang mở tài khoản có dùng trong 7 ngày, tính cả hôm nay.
    su-dung.db ghi lúc dùng thật; vao_luc chỉ có lúc đăng nhập, nên người vào một lần rồi dùng cả tuần phải xem ở su-dung.db."""
    cuoi = {i: (luc or '', mo) for i, luc, mo in c.execute('SELECT id,vao_luc,hoat_dong FROM tai_khoan')}
    sd = os.path.join(tt, 'su-dung.db')
    if os.path.isfile(sd):
        s = mo_doc(sd)
        try:
            for i, luc in s.execute('SELECT tk_id,MAX(cuoi) FROM phien GROUP BY tk_id'):
                if i in cuoi:
                    cuoi[i] = max(cuoi[i][0], luc or ''), cuoi[i][1]
        except sqlite3.DatabaseError:
            pass  # tệp thống kê chưa tạo xong hay hỏng: còn giờ đăng nhập
        finally:
            s.close()
    tu = (nay - dt.timedelta(days=6)).isoformat()
    return {'lan_dung': max((l for l, _ in cuoi.values()), default='')[:10], 'dung_7': sum(bool(mo) and luc[:10] >= tu for luc, mo in cuoi.values())}


# Các sổ đếm AI trong dữ liệu một dự án: bảng, nơi đặt trần, trần mặc định (như ai_chat.MAC_DINH, dv_tc.MAC_DINH), câu lấy từng ngày (ngày, lượt, token vào, token ra, USD, lần gọi chưa có giá).
# dv_tc_goi: một vòng của một lượt là một lượt như màn của khách; từ mã 900000000 là lần nhờ AI điền phiếu, không ăn vào trần lượt nhưng vẫn là một lần dùng
SO_AI = (
    ('chat_ai_ngay', 'nguon_chat', 'ai', (300, 3), 'SELECT ngay,lan,0,vao,ra,usd,0 FROM chat_ai_ngay WHERE ngay>=? AND ngay<=?'),
    ('dv_tc_goi', 'dv_tc', '', (40, 5), """SELECT ngay,COUNT(DISTINCT CASE WHEN luot_id<900000000 THEN luot_id*100+vong END),COUNT(DISTINCT CASE WHEN luot_id>=900000000 THEN luot_id END),
        SUM(vao),SUM(ra),COALESCE(SUM(usd),0),SUM(usd IS NULL) FROM dv_tc_goi WHERE ngay>=? AND ngay<=? GROUP BY ngay"""),
)


def dem_ai(nay):
    """Lượt, token, tiền AI từ đầu tháng của mọi dự án. pt: phần trăm trần ngày cao nhất hôm nay; ngay_80: số ngày trong tháng có nơi dùng từ 80% trần. Trần là trần đang đặt, chỉ đọc."""
    o, ngay80, goc_dl = dict(thang=nay.isoformat()[:7], ngay=nay.isoformat(), lan=0, vao=0, ra=0, usd=0.0, thieu=0, hong=0, pt=0), set(), os.path.join(goc, 'du-lieu')
    for ma in sorted(os.listdir(goc_dl)) if os.path.isdir(goc_dl) else ():
        tep = os.path.join(goc_dl, ma, 'crm.db')
        if ma == 'trung-tam' or os.path.islink(os.path.dirname(tep)) or os.path.islink(tep) or not os.path.isfile(tep):
            continue
        try:
            c = mo_doc(tep)
            try:
                co, mot = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}, []
                for bang, khoa, con, tran, cau in SO_AI:
                    if bang not in co:
                        continue
                    r = c.execute('SELECT value FROM settings WHERE key=?', (khoa,)).fetchone()
                    d = json.loads(r[0]) if r else {}
                    d = (d.get(con) or {}) if con else d
                    tl, tu = float(d.get('tran_lan', tran[0])), float(d.get('tran_usd', tran[1]))
                    for ngay, lan, le, vao, ra, usd, thieu in c.execute(cau, (o['thang'] + '-01', o['ngay'])):
                        ty = [x / t if t > 0 else float(x > 0) for x, t in ((lan, tl), (usd, tu))]
                        mot.append((ngay, int(lan + le), int(vao), int(ra), float(usd), int(thieu), int(max(ty) * 100 + 1e-6)))
            finally:
                c.close()
        except (sqlite3.DatabaseError, ValueError, TypeError, AttributeError, OverflowError):
            o['hong'] += 1  # dự án không đọc được thì nói ra, không lặng lẽ thiếu tiền
            continue
        for ngay, lan, vao, ra, usd, thieu, pt in mot:
            for k, v in (('lan', lan), ('vao', vao), ('ra', ra), ('usd', usd), ('thieu', thieu)):
                o[k] += v
            if pt >= 80:
                ngay80.add(ngay)
            if ngay == o['ngay']:
                o['pt'] = max(o['pt'], min(pt, 999))
    return o | {'usd': round(o['usd'], 4), 'ngay_80': len(ngay80)}


def dem():
    tt = os.path.join(goc, 'du-lieu', 'trung-tam')
    db, nay = os.path.join(tt, 'crm.db'), dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()  # máy chủ có thể để giờ quốc tế, sổ của khách ghi giờ Việt Nam
    o = {'nguoi': 0, 'byte': sum(os.path.getsize(f) for f in cac_tep())}
    if os.path.isfile(db):
        c = mo_doc(db)
        try:
            o['nguoi'] = c.execute('SELECT COUNT(*) FROM tai_khoan WHERE hoat_dong=1').fetchone()[0]
            o |= nguoi_dung(tt, c, nay)
        except sqlite3.OperationalError:
            pass  # vừa mở, chưa tạo xong bảng
        finally:
            c.close()
    print(json.dumps(o | {'ai': dem_ai(nay)}))


def sao():
    with tarfile.open(fileobj=sys.stdout.buffer, mode='w|gz') as goi, tempfile.TemporaryDirectory() as tam:
        so, dem_ = 0, {}
        for f in cac_tep():
            ten = os.path.relpath(f, goc).replace(os.sep, '/')
            if BO.search(f):
                continue
            if f.endswith('.db'):
                b_tep = os.path.join(tam, 'b.db')
                a, b = sqlite3.connect('file:' + f.replace('\\', '/') + '?mode=ro', uri=True, timeout=30), sqlite3.connect(b_tep)
                try:
                    a.backup(b)
                    if b.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
                        raise SystemExit(f'{ten} bị hỏng')
                    if ten.endswith('/crm.db'):
                        dem_[ten] = dem_bang(b)
                finally:
                    a.close()
                    b.close()
                goi.add(b_tep, ten)
                os.remove(b_tep)
                so += 1
            else:
                goi.add(f, ten, recursive=False)
        chu = json.dumps({'so_db': so, 'dem': dem_}).encode()  # dem: để lần thử khôi phục biết gói mở ra có đúng như lúc gói không
        t = tarfile.TarInfo('KIEM.json')
        t.size = len(chu)
        goi.addfile(t, io.BytesIO(chu))  # có tệp này ở cuối là gói đã ghi trọn


# ---------- Thử khôi phục ----------
# Bản sao luôn cũ hơn bản đang chạy, nên ÍT DÒNG HƠN LÀ BÌNH THƯỜNG, và bản đang chạy ít dòng hơn (khách đã xóa bớt) cũng bình thường. Chỉ tính là hỏng khi:
#   1. Gói không mở trọn, thiếu tệp dữ liệu, hoặc tệp dữ liệu không lành.
#   2. Mở ra mà số dòng, tổng tiền khác số ghi trong gói lúc sao lưu. So đúng từng số vì cùng một bản. Gói cũ chưa ghi số thì bỏ qua bước này.
#   3. Dòng có TRƯỚC lúc sao lưu đang nằm trong bản đang chạy mà bản sao không có.
#      Nhật ký chỉ ghi thêm và luôn đúng giờ thật: thiếu một dòng cũng là lệch. Nhờ vậy bản sao rỗng hay cũ hơn ngày ghi trên gói cũng bị bắt.
#      Khách, đơn có thể nhập lùi ngày: chỉ xét số nhỏ hơn số lớn nhất trong bản sao, và cho phép thiếu vài dòng vì đơn đã xóa có thể được khôi phục.
#   4. Đơn đã khép từ trước, khép đúng giờ cũ, mà tổng tiền hai bên khác nhau. Đơn còn mở thì sửa tiền là việc thường ngày, không xét.
# Dữ liệu mẫu bị bỏ ra ở cả hai bên: nó ghi lùi ngày, xóa rồi tạo lại lúc nào cũng được.
LUI = 1800  # giây lùi lại từ lúc gói ghi xong: gói được ghi tối đa 15 phút (khach_nen.giup), cộng phần việc đang ghi dở đúng lúc chép
TIEN = {'orders': 'total', 'don_dong': 'so_luong*gia'}
SO_BANG = ('tai_khoan', 'nhan_vien', 'du_an', 'nhat_ky', 'customers', 'orders', 'don_dong', 'activities', 'tasks', 'incidents', 'san_pham', 'users')
GIO = {'nhat_ky': ('luc', 'created'), 'tai_khoan': ('tao',), 'customers': ('created',), 'orders': ('created',), 'activities': ('created',), 'tasks': ('created',), 'incidents': ('created',)}


def cac_cot(c, kho, bang):
    return {r[1] for r in c.execute(f'PRAGMA {kho}.table_info({bang})')}


def dem_bang(c):
    """{bảng: [số dòng, tổng tiền]} của các bảng chính có trong tệp."""
    return {b: list(c.execute(f'SELECT COUNT(*),COALESCE(SUM({TIEN.get(b, 0)}),0) FROM main.{b}').fetchone()) for b in SO_BANG if cac_cot(c, 'main', b)}


def nhieu(thieu, tong):
    return thieu > max(3, tong // 100)


def lech_song(c, moc):
    """Các bảng mà bản sao (main) thiếu hoặc sai so với bản đang chạy (song). moc: giờ Việt Nam, trước đó thì bản sao phải có."""
    lech = set()
    for b in GIO:
        song, sao_ = cac_cot(c, 'song', b), cac_cot(c, 'main', b)
        g = next((x for x in GIO[b] if x in song), None)
        if not g:
            continue
        if g not in sao_:
            lech.add(b)
            continue
        that = {k: 'mau=0' if b == 'customers' and 'mau' in song & sao_ else f'COALESCE(customer_id,0) NOT IN (SELECT id FROM {k}.customers WHERE mau=1)' if 'customer_id' in song & sao_ and 'mau' in cac_cot(c, k, 'customers') else '1' for k in ('main', 'song')}
        tran = '' if b == 'nhat_ky' else f'AND s.id<(SELECT MAX(id) FROM main.{b} WHERE {that["main"]})'
        tong, thieu = c.execute(f"""SELECT COUNT(*),COALESCE(SUM(NOT EXISTS(SELECT 1 FROM main.{b} m WHERE m.id=s.id AND m.{g}=s.{g})),0)
            FROM song.{b} s WHERE s.{g}<? AND {that['song']} {tran}""", (moc,)).fetchone()
        if thieu and (b == 'nhat_ky' or nhieu(thieu, tong)):
            lech.add(b)
    if {'closed_at', 'total'} <= cac_cot(c, 'song', 'orders') & cac_cot(c, 'main', 'orders'):
        tong, khac = c.execute("""SELECT COUNT(*),COALESCE(SUM(m.total<>s.total),0) FROM main.orders m JOIN song.orders s ON s.id=m.id AND s.created=m.created
            AND s.closed_at=m.closed_at AND s.status=m.status WHERE m.closed_at<>'' AND m.closed_at<?""", (moc,)).fetchone()
        if nhieu(khac, tong):
            lech.add('orders')
    return lech


@contextlib.contextmanager
def noi(tep, them=None, tam=True):
    """Chỉ đọc. tam: tệp ở chỗ tạm, không ai ghi, nên không để lại tệp phụ nào cạnh nó."""
    duong = lambda t, o: 'file:' + t.replace('\\', '/').replace('%', '%25').replace('?', '%3f').replace('#', '%23') + '?mode=ro' + '&immutable=1' * o
    c = sqlite3.connect(duong(tep, tam), uri=True, timeout=30)
    try:
        if them:
            c.execute('ATTACH ? AS song', (duong(them, False),))
        yield c
    finally:
        c.close()


@contextlib.contextmanager
def doc_song():
    """Bản đang chạy bận hoặc trục trặc thì nói là chưa so được, không đổ cho bản sao."""
    try:
        yield
    except sqlite3.Error:
        raise SystemExit('chưa đọc được dữ liệu đang chạy để so, thử lại sau') from None


def mo_goi(tam, doc):
    """Đọc trọn gói, từng tệp dữ liệu một: ra chỗ tạm, xem xong xóa ngay nên chỗ tạm không bao giờ lớn hơn tệp lớn nhất. doc(tên, đường dẫn). Trả (tệp KIEM.json, số tệp dữ liệu)."""
    b_tep, so, kiem_, cuoi = os.path.join(tam, 'b.db'), 0, None, ''
    with gzip.GzipFile(fileobj=sys.stdin.buffer) as nen, tarfile.open(fileobj=nen, mode='r|') as goi:  # tarfile tự giải nén thì không kiểm mã CRC của gói
        for t in goi:
            cuoi = t.name
            if not t.isfile():
                continue
            f = goi.extractfile(t)
            if t.name == 'KIEM.json':
                kiem_ = json.loads(f.read(1_000_000))
            elif t.name.endswith('.db'):
                if t.size + 200_000_000 > shutil.disk_usage(tam).free:
                    raise SystemExit('ổ đĩa không đủ chỗ để mở thử bản sao')
                with open(b_tep, 'wb') as h:
                    shutil.copyfileobj(f, h, 1 << 20)
                doc(t.name, b_tep)
                os.remove(b_tep)
                so += 1
        while nen.read(1 << 20):  # tới tận cuối thì mã CRC mới được so
            pass
    if cuoi != 'KIEM.json' or not isinstance(kiem_, dict) or not isinstance(kiem_.get('dem', {}), dict) or not all(isinstance(b, dict) for b in kiem_.get('dem', {}).values()):
        raise tarfile.ReadError('gói ghi dở')
    return kiem_, so


def thu():
    ten_tam = f'khach-thu-{os.path.basename(goc)}-'
    for cu in glob.glob(os.path.join(glob.escape(tempfile.gettempdir()), ten_tam + '*')):  # lần trước bị ngắt giữa chừng
        shutil.rmtree(cu, ignore_errors=True)
    dem_, lech, loi, tep_song = {}, set(), [], lambda ten: os.path.join(goc, *ten.split('/'))
    moc = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(int(sys.argv[3]) - LUI + 7 * 3600))  # giờ ghi trong kho là giờ Việt Nam, máy chủ đặt múi giờ nào cũng vậy
    co = {os.path.relpath(f, goc).replace(os.sep, '/') for f in cac_tep() if f.endswith(os.sep + 'crm.db')}

    def doc(ten, tep):
        with noi(tep) as c:
            if c.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
                raise sqlite3.DatabaseError(ten)
            if ten.endswith('/crm.db'):
                dem_[ten] = dem_bang(c)
        if ten in co:
            with doc_song(), noi(tep, tep_song(ten)) as c:
                lech.update((ten, b) for b in lech_song(c, moc))

    with tempfile.TemporaryDirectory(prefix=ten_tam) as tam:
        try:
            k, so = mo_goi(tam, doc)
            if k.get('so_db') != so or 'du-lieu/trung-tam/crm.db' in co and 'du-lieu/trung-tam/crm.db' not in dem_:
                loi.append('thieu')
            for ten, b in (k.get('dem') or {}).items():
                lech.update((ten, x) for x in {*b, *dem_.get(ten, {})} if b.get(x) != dem_.get(ten, {}).get(x))
        except (tarfile.TarError, zlib.error, EOFError, ValueError):
            loi.append('goi')
        except sqlite3.DatabaseError:
            loi.append('tep')
        except OSError as e:
            if e.errno:  # ổ đĩa, quyền: lỗi của máy, chưa kết luận gì về bản sao
                raise SystemExit('máy chủ không mở được chỗ tạm để thử') from None
            loi.append('goi')
    for ten in () if loi else co - set(dem_):  # dự án mở sau lúc sao lưu thì chưa có trong gói là đúng
        with doc_song(), noi(tep_song(ten), tam=False) as c:
            g = next((x for x in GIO['nhat_ky'] if x in cac_cot(c, 'main', 'nhat_ky')), None)
            if g and c.execute(f'SELECT 1 FROM nhat_ky WHERE {g}<? LIMIT 1', (moc,)).fetchone():
                loi.append('thieu')
    print(json.dumps({'dat': not loi and not lech, 'vi': loi[0] if loi else 'lech' if lech else '', 'bang': sum(map(len, dem_.values())), 'lech': len(lech)}))


{'lay': lay, 'dem': dem, 'sao': sao, 'thu': thu}[viec]()
