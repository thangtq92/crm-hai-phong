"""Nút Thử khôi phục: bản sao tốt thì đạt dù bản đang chạy đã đổi nhiều, bản sao hỏng kiểu nào cũng báo hỏng, kho đang chạy không bị đụng, không lộ số liệu của khách.
Chạy: python -X utf8 -B trung_tam/kiem/thu_khoi_phuc_kiem.py. Mọi thứ nằm trong thư mục tạm; bảng lấy đúng từ loi/crm/core.py và trung_tam/nen.py."""
import datetime as dt
import glob
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = tempfile.mkdtemp(prefix='thu-kp-', dir=os.environ.get('HP_TAM'))
if hasattr(os, 'geteuid') and not os.geteuid():  # khach-crm thấy root thì làm trên thư mục thật của máy: bài này tự bỏ quyền root trước khi gọi
    os.chown(T, 65534, 65534)
    os.setgroups([])
    os.setgid(65534)
    os.setuid(65534)
P = lambda *d: os.path.join(T, *d)
os.environ.update(HP_DU_LIEU=P('var/lib/crm-hai-phong/du-lieu'), HP_DU_AN=P('var/lib/crm-hai-phong/du_an'), HP_KHACH_KQ=P('var/lib/crm-khach/_ket-qua'), TMPDIR=P('tam'), TEMP=P('tam'), TMP=P('tam'))
for d in ('tam', 'etc/crm-khach', 'etc/caddy/khach', 'var/lib/crm-khach/_ket-qua', 'var/backups/crm-khach/sen', 'usr/local/lib/crm-khach', 'opt/crm-hai-phong/loi/crm', 'var/lib/crm-hai-phong/du-lieu/trung-tam', 'var/lib/crm-khach/sen/du-lieu/trung-tam', 'var/lib/crm-khach/sen/du-lieu/ban-hang'):
    os.makedirs(P(d))
tempfile.tempdir = None
sys.path.insert(0, H)
from trung_tam import goi_ban, khach_ds, khach_thue as K, nen, so_cuu  # noqa: E402

MAY = os.path.join(H, 'ban-cat', 'khach')
shutil.copy(os.path.join(MAY, 'khach_nen.py'), P('usr/local/lib/crm-khach'))
shutil.copy(os.path.join(MAY, 'goi_du_lieu.py'), P('usr/local/lib/crm-khach/goi-du-lieu.py'))
shutil.copy(os.path.join(H, 'loi/crm/nhan.py'), P('opt/crm-hai-phong/loi/crm'))
SONG, BAN = P('var/lib/crm-khach/sen'), P('var/backups/crm-khach/sen')
TT, BH = os.path.join(SONG, 'du-lieu/trung-tam/crm.db'), os.path.join(SONG, 'du-lieu/ban-hang/crm.db')
so, hong = 0, 0


def kt(ten, dung, them=''):
    global so, hong
    so += 1
    hong += not dung
    if not dung:
        print('  HỎNG ', ten, str(them)[:500])


def bao(fn, *a):
    try:
        fn(*a)
        return ''
    except nen.Loi as e:
        return e.msg


def crm(*lenh):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(MAY, 'khach_crm.py'), *lenh], env={**os.environ, 'KHACH_THU': T}, capture_output=True, text=True, encoding='utf-8')
    return r.stdout + r.stderr


def xx(body=None, **q):
    return nen.Ctx({'id': uid, 'vai_he_thong': 'chu'}, body or {}, q, b'', '127.0.0.1', '', 'crm.thu.vn')


luc = lambda gio=0: (dt.datetime.now(dt.timezone(dt.timedelta(hours=7))) - dt.timedelta(hours=gio)).strftime('%Y-%m-%dT%H:%M:%S')
kq = lambda: json.load(open(P('var/lib/crm-khach/_ket-qua/sen.json'), encoding='utf-8'))
bam = lambda: {f: hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in glob.glob(SONG + '/**/*', recursive=True) if os.path.isfile(f) and not f.endswith('-shm') and not (f.endswith('-wal') and not os.path.getsize(f))}  # SQLite tự tạo tệp -wal rỗng khi mở đọc; có một byte trong đó là tính


def sql(tep, *cau):
    c = sqlite3.connect(tep)
    for x in cau:
        c.execute(*x) if isinstance(x, tuple) else c.executescript(x)
    c.commit()
    c.close()


def khach(i, gio, mau=0):
    return 'INSERT INTO customers(id,name,phone,created,updated,mau) VALUES(?,?,?,?,?,?)', (i, 'Người thử', f'x{i}', luc(gio), luc(gio), mau)


def don(i, kh, tien, gio, khep=''):
    return 'INSERT INTO orders(id,customer_id,subtotal,total,receiver,phone,address,pay,eta,created,status,closed_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)', (i, kh, tien, tien, 'n', 'x', 'd', 'COD', luc()[:10], luc(gio), 'Giao thành công' if khep else 'Chờ giao', khep)


nk = lambda i, gio: ('INSERT INTO nhat_ky(id,viec,created) VALUES(?,?,?)', (i, 'Việc thử', luc(gio)))
LOI = re.search(r'(?m)^SCHEMA = """(.*?)"""', open(os.path.join(H, 'loi/crm/core.py'), encoding='utf-8').read(), re.S)[1]


def dung_kho():
    """Kho của khách lúc sao lưu: 40 khách, 40 đơn (20 đơn đã khép), 30 dòng nhật ký, thêm 10 khách mẫu."""
    for f in glob.glob(SONG + '/du-lieu/*/*'):
        os.remove(f)
    shutil.copy(P('var/lib/crm-hai-phong/du-lieu/trung-tam/goc.db'), TT)
    sql(TT, "INSERT INTO tai_khoan(id,ten,ten_dang_nhap,tao) VALUES(1,'Chủ','a@thu.vn','2026-01-01T00:00:00')", ('INSERT INTO nhat_ky(viec,luc) VALUES(?,?)', ('Việc thử', luc(48))))
    sql(BH, 'PRAGMA journal_mode=WAL', LOI, *[khach(i, 200 - i) for i in range(1, 41)], *[don(i, i, 7_654_321 + i, 200 - i, luc(100) if i <= 20 else '') for i in range(1, 41)], *[nk(i, 100 - i) for i in range(1, 31)],
        *[khach(i, 500 - i, 1) for i in range(41, 51)], *[don(i, i, 1000, 500 - i) for i in range(41, 51)], "INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(1,'A',2,500)")


def goi_lai(tep=None, bo=(), kiem=None, lui=0, them=None):
    """Mở gói vừa sao, cho sửa từng tệp dữ liệu rồi đóng lại y như gói thật. tep: {tên: hàm sửa tệp}; kiem: hàm sửa KIEM.json; lui: gói cũ mấy giờ."""
    g = glob.glob(BAN + '/*.tgz')[0]
    ra = P('tam-goi')
    with tarfile.open(g) as t:
        ds = [(m.name, t.extractfile(m).read()) for m in t if m.isfile() and m.name not in bo]
    with tarfile.open(g, 'w:gz') as t:
        for ten, chu in ds + (them or []):
            if ten in (tep or {}):
                open(ra, 'wb').write(chu)
                tep[ten](ra)
                chu = open(ra, 'rb').read()
            if ten == 'KIEM.json' and kiem:
                chu = json.dumps(kiem(json.loads(chu))).encode()
            m = tarfile.TarInfo(ten)
            m.size = len(chu)
            t.addfile(m, io.BytesIO(chu))
    os.utime(g, (os.path.getmtime(g) - lui * 3600,) * 2)


def sao():
    for f in glob.glob(BAN + '/*'):
        os.remove(f)
    crm('sao', 'sen')


def thu():
    """Bấm nút ở Bàn điều hành rồi để chương trình máy chủ làm. Trả (đạt, số bảng lệch, lỗi, chữ trong nhật ký máy chủ)."""
    K.viec(xx({'id': kid, 'viec': 'thu'}))
    truoc = bam()
    chu = crm('xu-ly')
    k = K.ds(xx())['ds'][0]
    kt('kho đang chạy giữ nguyên từng byte, chỗ tạm sạch', bam() == truoc and not os.listdir(P('tam')), (os.listdir(P('tam')), [(f[len(SONG):], os.path.getsize(f) if os.path.exists(f) else None) for f in truoc.keys() | bam().keys() if truoc.get(f) != bam().get(f)], chu))
    return k['thu_dat'], k['thu_lech'], k['loi'], chu


nen.khoi_tao()
nen.db().execute("VACUUM INTO ?", (P('var/lib/crm-hai-phong/du-lieu/trung-tam/goc.db'),))
K.khoi_tao()
goi_ban.khoi_tao()
uid = nen.chen(nen.db(), 'tai_khoan', dict(ten='Chủ', ten_dang_nhap='chu@thu.vn', vai_he_thong='chu'))
kid = nen.chen(nen.db(), 'khach_thue', dict(ma='sen', ten='Công ty Thử', mien='sen.haiphongglobal.com', goi='toan_dien', so_nguoi=5, het_han='2030-01-01', tao=nen.bay_gio()))
g = {'ma': 'sen', 'ten': 'Công ty Thử', 'mien': 'sen.haiphongglobal.com', 'goi': 'toan_dien', 'so_nguoi': 5, 'het_han': '2030-01-01'}
json.dump(g, open(P('etc/crm-khach/sen.json'), 'w', encoding='utf-8'))
json.dump({'trang_thai': 'chay', 'kich_hoat': True}, open(P('var/lib/crm-khach/_ket-qua/sen.json'), 'w'))
json.dump({'ip': '203.0.113.5', 'duoi': ['haiphongglobal.com']}, open(P('etc/crm-khach/may-chu.json'), 'w'))
BHG, TTG = 'du-lieu/ban-hang/crm.db', 'du-lieu/trung-tam/crm.db'
try:
    dung_kho()
    kt('máy chủ chưa cài phần này thì nói rõ, không gửi yêu cầu', 'Máy chủ chưa cài' in bao(K.viec, xx({'id': kid, 'viec': 'thu'})))
    crm('cap-nhat')
    kt('chưa có bản sao thì nói rõ', 'chưa có bản sao' in bao(K.viec, xx({'id': kid, 'viec': 'thu'})) and K.ds(xx())['may']['thu'])
    kt('chỉ Chủ hệ thống bấm được; id lạ, việc lạ bị từ chối', nen.ROUTES['POST', '/tt/api/khach-thue/viec'][1] == ('chu',) and 'Không có khách' in bao(K.viec, xx({'id': 999, 'viec': 'thu'})) and 'chưa đúng' in bao(K.viec, xx({'id': kid, 'viec': 'thu-het'})))

    # ---------- Bản tốt ----------
    sao()
    r = thu()
    kt('bản tốt: đạt, không bảng nào lệch, có số bảng đã so', r[:3] == (True, 0, '') and kq()['thu_bang'] >= 12 and kq()['thu_ban'] == dt.date.today().isoformat() and kq()['thu_luc'][:10] == dt.date.today().isoformat(), (r, kq()))
    kt('không đưa số dòng, số tiền, tên khách ra ngoài kho của khách', set(kq()) <= {'luc', 'yc', 'trang_thai', 'loi', 'kich_hoat', 'sao_luc', 'nguoi', 'byte', 'ram', 'thu_luc', 'thu_ban', 'thu_dat', 'thu_bang', 'thu_lech', 'lan_dung', 'dung_7', 'ai'} and set(kq()['ai'] or {}) <= {'lan', 'vao', 'ra', 'usd', 'thieu', 'hong', 'pt', 'ngay_80', 'ngay'} and not re.search(r'7654|Người thử|x1\b', json.dumps(kq(), ensure_ascii=False) + r[3]), (kq(), r))
    kt('bản tốt thì không nằm trong Cần xem', not K.ds(xx())['ds'][0]['can'])
    goi_lai(lui=5)
    sql(BH, *[khach(i, 0) for i in range(51, 90)], *[don(i, 1, 5, 0) for i in range(51, 90)], 'DELETE FROM orders WHERE id BETWEEN 21 AND 30', 'DELETE FROM customers WHERE id BETWEEN 30 AND 35', 'UPDATE orders SET total=1 WHERE id>30', *[nk(i, 0) for i in range(31, 60)])
    r = thu()
    kt('bản sao cũ hơn: khách thêm, xóa, sửa đơn đang mở sau đó vẫn là đạt', r[:3] == (True, 0, ''), r)
    sql(BH, 'DELETE FROM customers WHERE mau=1', 'DELETE FROM orders WHERE customer_id BETWEEN 41 AND 50', *[khach(i, 900 - i) for i in range(41, 51)], *[don(i, i, 9, 900 - i) for i in range(41, 51)])
    r = thu()
    kt('xóa dữ liệu mẫu rồi nhập đơn cũ lùi ngày, trùng số với dòng mẫu: vẫn đạt', r[:3] == (True, 0, ''), r)
    os.makedirs(os.path.join(SONG, 'du-lieu/moi'), exist_ok=True)
    sql(os.path.join(SONG, 'du-lieu/moi/crm.db'), LOI, nk(1, 0))
    r = thu()
    kt('dự án mở sau lúc sao lưu: vẫn đạt', r[:3] == (True, 0, ''), r)
    sql(os.path.join(SONG, 'du-lieu/moi/crm.db'), nk(2, 90))
    r = thu()
    kt('dự án có từ trước mà bản sao không có: hỏng', r[0] is False and 'thiếu tệp dữ liệu' in r[3], r)
    sc = so_cuu.cua(xx(id=kid))
    kt('Sơ cứu đọc đúng kết quả thử hỏng vừa ghi', [(v['muc'], 'Thử khôi phục' in v['nut']) for v in sc['van_de'] if v['k'] == 'thu'] == [('gap', True)] and ': hỏng' in next(s['chu'] for s in sc['so'] if s['ten'] == 'Thử khôi phục'), sc)
    kt('bản hỏng thì vào Cần xem', any('Thử khôi phục bị hỏng' in c for c in K.ds(xx())['ds'][0]['can']) and K.ds(xx(loc='xem'))['tong'] == 1)
    shutil.rmtree(os.path.join(SONG, 'du-lieu/moi'))

    # ---------- Gói cũ, ghi trước khi có nút này: chưa có số đếm trong gói ----------
    cu = lambda k: {'so_db': k['so_db']}
    dung_kho()
    sql(BH, ('DELETE FROM orders WHERE id IN(5,6)'))
    sao()
    sql(BH, don(5, 5, 9, 195), don(6, 6, 9, 194))
    goi_lai(kiem=cu, lui=1)
    r = thu()
    kt('gói cũ, hai đơn đã xóa được khôi phục lại: vẫn đạt', r[:3] == (True, 0, ''), r)
    for ten, ban, cau in (('mất khách cũ', 1, 'DELETE FROM customers WHERE id<=12'), ('tiền đơn đã khép khác đi', 1, 'UPDATE orders SET total=total+1 WHERE id<=20'), ('nhật ký mất một dòng cuối', 1, 'DELETE FROM nhat_ky WHERE id=30'),
                          ('bản rỗng', 4, 'DELETE FROM customers;DELETE FROM orders;DELETE FROM nhat_ky'), ('mất hẳn bảng đơn', 1, 'DROP TABLE orders')):
        dung_kho()
        sao()
        goi_lai({BHG: lambda f, c=cau: sql(f, c)}, kiem=cu, lui=1)
        r = thu()
        kt(f'gói cũ, {ten}: báo hỏng, đếm đúng bảng lệch', r[0] is False and 1 <= r[1] <= ban and not r[2], r)

    # ---------- Làm hỏng bản sao ----------
    dung_kho()
    for ten, sua in (('mất đúng một đơn', 'DELETE FROM orders WHERE id=40'), ('tổng tiền lệch một đồng', 'UPDATE orders SET total=total+1 WHERE id=40'), ('mất dòng hàng', 'DELETE FROM don_dong')):
        sao()
        goi_lai({BHG: lambda f, c=sua: sql(f, c)})
        r = thu()
        kt(f'{ten} so với lúc sao lưu: hỏng, một bảng lệch', r[:2] == (False, 1), r)
    f = glob.glob(BAN + '/*.tgz')[0]

    def byte(f, o=None):
        b = bytearray(open(f, 'rb').read())
        for i in range(len(b) // 2, len(b) // 2 + 40) if o is None else (o,):
            b[i] ^= 255
        open(f, 'wb').write(b)

    def cat(f):
        b = open(f, 'rb').read()
        open(f, 'wb').write(b[:len(b) * 2 // 3])

    for ten, lam in (('đổi 40 byte ở giữa', lambda: byte(f)), ('đổi một byte ở mã kiểm cuối gói', lambda: byte(f, -6)), ('cụt đuôi', lambda: cat(f)), ('rỗng', lambda: open(f, 'wb').close()), ('không phải gói', lambda: open(f, 'wb').write(b'abc' * 999)),
                     ('thiếu dấu ghi trọn', lambda: goi_lai(bo=('KIEM.json',))), ('thiếu cả một dự án', lambda: goi_lai(bo=(BHG,))), ('dấu ghi trọn lạ', lambda: goi_lai(kiem=lambda k: {**k, 'dem': [1]})),
                     ('tệp dữ liệu hỏng ruột', lambda: goi_lai({BHG: lambda t: byte(t)})), ('tệp dữ liệu không phải dữ liệu', lambda: goi_lai({TTG: lambda t: open(t, 'wb').write(b'x' * 5000)}))):
        sao()
        lam()
        r = thu()
        kt(f'gói {ten}: báo hỏng', r[0] is False and not r[2] and 'HỎNG' in r[3], r)
    sao()
    goi_lai(them=[('../../../thoat.db', b''), ('/tmp/thoat-kp.db', b'')], kiem=lambda k: {**k, 'so_db': k['so_db'] + 2})
    r = thu()
    kt('tên tệp trong gói trỏ ra ngoài: không ghi ra đâu cả', not glob.glob(T + '/**/thoat*', recursive=True) and not os.path.exists('/tmp/thoat-kp.db'), r)

    # ---------- Máy trục trặc thì không đổ cho bản sao ----------
    sao()
    kt('bản sao mới tốt thì đạt lại', thu()[:3] == (True, 0, ''))
    sc = so_cuu.cua(xx(id=kid))
    kt('Sơ cứu: thử đạt thì hết cảnh báo, ghi đạt', not [v for v in sc['van_de'] if v['k'] == 'thu'] and ': đạt' in next(s['chu'] for s in sc['so'] if s['ten'] == 'Thử khôi phục'), sc)
    giu = open(BH, 'rb').read()
    os.makedirs(P('tam', 'khach-thu-sen-cu'))
    open(BH, 'wb').write(b'x' * 9000)
    r = thu()
    kt('bản đang chạy không đọc được: báo lỗi, giữ kết quả lần trước, dọn chỗ tạm bỏ dở', r[0] is True and 'chưa đọc được dữ liệu đang chạy' in r[2], r)
    open(BH, 'wb').write(giu)
    for t in glob.glob(BAN + '/*'):
        os.remove(t)
    r = thu()
    kt('mất hết bản sao: nói rõ', 'chưa có bản sao nào' in r[2], r)
    y = {'yc': '20260101000000-00000001', 'viec': 'thu', **g, 'ma': 'la', 'mien': 'la.haiphongglobal.com'}
    json.dump(y, open(os.path.join(K.YC, y['yc'] + '.json'), 'w', encoding='utf-8'))
    kt('yêu cầu giả cho khách chưa khởi tạo: máy chủ từ chối', 'chưa khởi tạo' in crm('xu-ly'))
    kt('nhật ký Trung tâm có ghi người bấm', nen.db().execute("SELECT COUNT(*) FROM nhat_ky WHERE viec='Thử khôi phục bản sao khách thuê' AND tai_khoan_id=?", (uid,)).fetchone()[0] > 5)

    # ---------- Màn ----------
    MAN = r"""const vm = require('vm'), ma = require('fs').readFileSync(0, 'utf8'); let man, menu, ra = ''; const gui = [];
const dong = { ten: 'A', mien: 'a.b', het_han: '2030-01-01', con: 9, so_nguoi: 1, tinh_nang: [], can: [], tt: 'chay', kich_hoat: true, sao_luc: '2027-01-01T03:20:00' };
const S = { san_sang: true, may: { thu: true }, dem: {}, linh_vuc: [], mo_hinh: [], tong: 2, tinh_nang: [], co: true, ds: [{ ...dong, id: 1, thu_luc: '2027-01-02T09:05:00', thu_dat: true, thu_bang: 14, thu_lech: 0 }, { ...dong, id: 2, thu_luc: '2027-01-02T09:05:00', thu_dat: false, thu_bang: 14, thu_lech: 2 }, { ...dong, id: 3 }, { ...dong, id: 4, cho: true, yc_viec: 'thu', thu_luc: '2026-12-02T08:00:00', thu_dat: true, thu_bang: 11, thu_lech: 0 }] };
const noi = x => Array.isArray(x) ? x.join('') : x, w = { document: {}, html: (s, ...v) => String.raw({ raw: s }, ...v.map(noi)), icon: () => '', ve: (e, h) => { ra = h; }, on() { }, trong: () => '', phanTrang: () => '', fmt: { so: String }, Tam: { nhom: () => '' }, $: () => null, setTimeout() { }, URLSearchParams, chon: () => '', api: { get: async () => S, post: async (d, b) => { gui.push(b); return {}; } } };
w.App = { page: (i, x) => { man = x; }, menu: (b, ds) => { menu = ds; }, lam: async (b, f) => f(), lamMoi() { }, toast() { } }; vm.createContext(w); vm.runInContext(ma, w);
(async () => { const el = { querySelectorAll: () => [] }, mo = async q => { await man.render(el, q); const b = { dataset: {}, matches: s => s === '[data-them]', closest: s => s === 'button' ? b : { dataset: { id: 1 } } }; await el.onclick({ target: b }); return menu.find(m => m && m.ten === 'Thử khôi phục'); };
  const co = await mo({}), chu = ra; await co.lam(); const chua = chu.split('Chưa thử khôi phục').length === 2; S.may.thu = undefined; console.log(JSON.stringify([gui, chu.includes('Thử khôi phục 02/01 09:05: đạt, so 14 bảng, lệch 0'), chu.includes('09:05: hỏng, so 14 bảng, lệch 2') && chu.split('Đang thử khôi phục').length === 2 && chu.includes('Lần trước 02/12 08:00: đạt, so 11 bảng') && !chu.includes('Thử khôi phục 02/12'), chua, !!await mo({})])); })();"""
    r = subprocess.run(['node', '-e', MAN], input=open(os.path.join(H, 'trung_tam/web/js/khach-thue.js'), encoding='utf-8').read(), capture_output=True, text=True, encoding='utf-8', timeout=60)
    kt('màn: có nút, hiện đạt hay hỏng, chưa thử thì nói chưa thử, đang thử lại thì kết quả cũ ghi là lần trước; máy chủ chưa cài thì không có nút', r.returncode == 0 and json.loads(r.stdout) == [[{'id': 1, 'viec': 'thu'}], True, True, True, False], r.stdout + r.stderr[-400:])
    nhac = lambda thu_, tao, sao_='2027-01-01T03:20:00': any('30 ngày chưa thử khôi phục' in c for c in khach_ds.can_xem({'tao': tao}, dict(loi='', lau=False, tt='khoa', kich_hoat=True, sao_luc=sao_, thu_luc=thu_, thu_dat=True if thu_ else None)))
    lui = lambda n: (dt.date.today() - dt.timedelta(days=n)).isoformat() + 'T08:00:00'  # noqa: E731
    kt('nhắc thử mỗi tháng: đúng 30 ngày thì chưa nhắc, 31 ngày thì nhắc', [nhac(lui(30), lui(400)), nhac(lui(31), lui(400)), nhac(None, lui(30)), nhac(None, lui(31)), nhac(None, lui(31), None)] == [False, True, False, True, False])
    kt('số cũ chưa có phần thử thì danh sách vẫn chạy', khach_ds.tinh({'het_han': '2030-01-01'}, {'trang_thai': 'chay', 'kich_hoat': True})['can'] == [])
finally:
    nen.db().close()
    shutil.rmtree(T, ignore_errors=True)
print(f'{so - hong}/{so} đạt' if hong else f'Đạt hết {so} phép kiểm thử khôi phục')
raise SystemExit(bool(hong))
