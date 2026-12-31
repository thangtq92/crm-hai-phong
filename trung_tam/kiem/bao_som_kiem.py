"""Kiểm phần báo sớm (tệp đang mở, bộ nhớ tăng mãi) và chương trình trông CRM bên ngoài. Mọi thứ giả lập trong thư mục tạm, không đụng dịch vụ nào.
Chạy: python -X utf8 -B trung_tam/kiem/bao_som_kiem.py"""
import datetime as dt
import http.server
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import types

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
tam, sai, so = tempfile.mkdtemp(prefix='bao-som-'), [], 0
os.environ['HP_CANH'] = os.path.join(tam, 'canh', 'tinh-trang.json')
from trung_tam import giam_sat, nen, soi_tien_trinh as st, suc_khoe  # noqa: E402


def kt(ten, dung, them=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[:400])


# ---------- Tệp đang mở ----------
os.makedirs(os.path.join(tam, '7', 'fd'))
for i in range(5):
    open(os.path.join(tam, '7', 'fd', str(i)), 'w').close()
with open(os.path.join(tam, '7', 'limits'), 'w') as f:
    f.write('Limit                     Soft Limit           Hard Limit           Units\nMax open files            1024                 524288               files\n')
kt('đọc đúng số tệp đang mở và mức tối đa', st.tep_mo(7, tam) == [5, 1024], st.tep_mo(7, tam))
kt('tiến trình đã tắt thì không có số', st.tep_mo(8, tam) is None)
kt('không có mức tối đa thì bỏ qua', st.phan_tram(None) is None and st.phan_tram([5, 0]) is None)

# ---------- Bộ nhớ tăng ----------
nay = dt.datetime(2026, 12, 28, 6, 0)
ls = lambda f, phut=180: [((nay - dt.timedelta(minutes=phut - i)).isoformat()[:16], {'x': f(i)}) for i in range(1, phut)]  # noqa: E731
kt('rò đều thì ra đúng số MB đã tăng', 95 <= st.tang(ls(lambda i: 60 + i * 2 // 3), nay)['x'] <= 105, st.tang(ls(lambda i: 60 + i * 2 // 3), nay))
kt('đứng yên thì là 0', st.tang(ls(lambda i: 70), nay)['x'] == 0)
kt('đông người vọt lên rồi xuống thì không báo', st.tang(ls(lambda i: 500 if 60 < i < 130 else 70), nay)['x'] == 0)
kt('vừa mở lại giữa chừng thì không báo', st.tang(ls(lambda i: 60 + i if i < 100 else i - 40), nay)['x'] == 0)
kt('chưa đủ ba giờ số đo thì không báo', st.tang(ls(lambda i: 60 + i * 5, 100), nay)['x'] == 0)
kt('phút không đo được thì bỏ qua', st.tang(ls(lambda i: None if i % 7 == 0 else 60 + i), nay)['x'] > 100)

# ---------- Cảnh báo mở, nâng mức ----------
nen.DU_LIEU = tam
os.makedirs(os.path.join(tam, 'trung-tam'))
nen.DB_PATH = os.path.join(tam, 'trung-tam', 'crm.db')
nen.khoi_tao()
c = suc_khoe.mo()
keu = []
giam_sat._keu = lambda k, tieu, ct, dau: keu.append((k, tieu, ct))
may = lambda tep: dict(cpu=5, ram=30, dia=20, them={'dia_con': 30, 'tep': tep})  # noqa: E731


def vong(tep, n=2):
    for _ in range(n):
        giam_sat.soat(c, *giam_sat.xet(c, may(tep)))
    return {r['khoa']: r['muc'] for r in c.execute("SELECT khoa,muc FROM canh_bao WHERE dong=''")}


kt('mức thường ngày không báo', vong({'trung-tam': [86, 1024], 'msmile': [15, 1024], 'tat': None}) == {}, keu)
kt('quá 40% thì mở cảnh báo, chưa kêu chuông', vong({'trung-tam': [450, 1024]}) == {'tep-trung-tam': 'canh'} and not keu, keu)
kt('quá 60% thì thành nguy và kêu chuông một lần', vong({'trung-tam': [620, 1024]}, 4) == {'tep-trung-tam': 'nguy'} and len(keu) == 1 and '620' in keu[0][1], keu)
kt('ổn lại thì tự đóng', vong({'trung-tam': [80, 1024]}, 3) == {})
luc = dt.datetime.now()
c.executemany('INSERT OR REPLACE INTO may VALUES(?,?,?,?,?,?)', [((luc - dt.timedelta(minutes=180 - i)).isoformat()[:16], 1, 1, 1, 0, json.dumps({'rieng': {'msmile': 100 + i * 2}})) for i in range(1, 180)])
kt('bộ nhớ tăng mãi thì mở cảnh báo', vong({}, 5).get('ram_tang-msmile') in ('canh', 'nguy'), vong({}, 0))

# ---------- Đọc sổ của chương trình trông ----------
os.makedirs(os.path.join(tam, 'pv', '7'))
with open(os.path.join(tam, 'pv', '7', 'maps'), 'w') as f:  # vùng chính, một vùng của luồng (kèm phần chưa dùng), một mảng lớn lệch mốc, một thư viện
    f.write('55d000000000-55d000900000 rw-p 00000000 00:00 0                          [heap]\n7f8c00000000-7f8c01200000 rw-p 00000000 00:00 0 \n7f8c01200000-7f8c04000000 ---p 00000000 00:00 0 \n'
            '7f8c20001000-7f8c20300000 rw-p 00000000 00:00 0 \n7f8c30000000-7f8c30300000 rw-p 00001000 08:01 12 /usr/lib/x.so\n')
kt('đếm đúng vùng RAM riêng của luồng, máy không có /proc thì để trống', st.vung(7, os.path.join(tam, 'pv')) == 1 and st.vung(8, os.path.join(tam, 'pv')) is None)
vr = lambda **v: [m for m in st.muc_kiem(dict(them={'vung': v}), {'a': 'Dự án A'}) if m[1].startswith('Giới hạn RAM')]  # noqa: E731
kt('giới hạn RAM chưa có hiệu lực thì nói rõ ở đâu', vr(a=1, b=2)[0][0] == 'tot' and vr(a=16, b=1)[0][0] == 'canh' and 'Dự án A 16 vùng' in vr(a=16, b=1)[0][2] and not vr(a=None))
kt('máy không cài thì không có mục, không báo gì', st.nguoi_canh() == {} and not [m for m in st.muc_kiem(may({}), {}) if m[1].startswith('Tự mở lại')])
os.makedirs(os.path.join(tam, 'canh'))
gio = lambda phut: (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')  # noqa: E731


def canh(luc, viec):
    with open(os.environ['HP_CANH'], 'w', encoding='utf-8') as f:
        json.dump({'luc': luc, 'so': viec}, f)


canh(gio(1), [])
kt('đang trông thì mục này tốt', st.muc_kiem(may({}), {})[-1][0] == 'tot', st.muc_kiem(may({}), {}))
canh(gio(30), [])
kt('nửa giờ không ghi gì thì báo nên xem', st.muc_kiem(may({}), {})[-1][0] == 'canh')
keu.clear()
canh(gio(0), [{'luc': gio(9000), 'viec': 'cũ', 'vi': ''}, {'luc': gio(2), 'viec': 'CRM vừa được tự mở lại', 'vi': 'x'}])
giam_sat._nguoi_canh(c)
giam_sat._nguoi_canh(c)
kt('CRM vừa được mở lại thì báo đúng một lần, bỏ việc cũ', [k[1] for k in keu] == ['CRM vừa được tự mở lại'], keu)
c.close()

# ---------- Chương trình trông: khi nào mở lại ----------
nguon = os.path.join(os.environ.get('HP_CANH_MA') or os.path.join(GOC, 'ban-cat', 'canh'), 'canh_crm.py')
sp = importlib.util.spec_from_file_location('canh_crm', nguon)
cc = importlib.util.module_from_spec(sp)
sp.loader.exec_module(cc)


def chuoi(ds, tt=None, bay=1_000_000, **k):
    """Chạy nhiều phút liền, trả (danh sách phút có việc, trạng thái cuối)."""
    tt, viec = tt or {}, []
    for i, thay in enumerate(ds):
        v, tt = cc.quyet(tt, thay, bay + i * 60, **k)
        if v:
            viec.append((i, v))
    return viec, tt


kt('khỏe thì không làm gì', chuoi(['tot'] * 60)[0] == [])
kt('chập chờn một, hai phút thì không mở lại', chuoi(['im', 'im', 'tot'] * 20)[0] == [])
kt('không trả lời ba phút liền thì mở lại', chuoi(['im'] * 3)[0] == [(2, 'mo_lai')])
v = chuoi(['im'] * 50)[0]
kt('hỏng mãi thì mở lại ba lần rồi báo hết lượt đúng một lần', [x[1] for x in v] == ['mo_lai'] * 3 + ['het_luot'], v)
v = chuoi(['im'] * 90)[0]
kt('qua một giờ được thử lại', [x[1] for x in v].count('mo_lai') > 3, v)
kt('báo hỏng 503 thì mở lại đúng một lần', chuoi(['hong'] * 200)[0] == [(4, 'mo_lai')], chuoi(['hong'] * 200)[0])
kt('ổn rồi hỏng lại thì được mở lại lần nữa', len(chuoi(['hong'] * 5 + ['tot'] + ['hong'] * 5)[0]) == 2)
kt('đang đưa bản mới lên thì không đụng', chuoi(['im'] * 30, khoa=True)[0] == [])
kt('có người tắt chủ ý thì không tự mở', chuoi(['im'] * 30, chay='inactive')[0] == [])
kt('vừa mở chưa đầy hai phút thì chờ', chuoi(['hong'] * 30, tuoi=60)[0] == [])
kt('dịch vụ hỏng hẳn thì vẫn mở lại', chuoi(['im'] * 3, chay='failed', tuoi=1)[0] == [(2, 'mo_lai')])


class Gia(http.server.BaseHTTPRequestHandler):
    ma = 200

    def do_GET(self):
        self.send_response(Gia.ma)
        self.end_headers()

    def log_message(self, *a):
        pass


m = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Gia)
threading.Thread(target=m.serve_forever, daemon=True).start()
kt('hỏi thật: 200 là tốt', cc.hoi(m.server_port, 3) == 'tot')
Gia.ma = 503
kt('hỏi thật: 503 là báo hỏng', cc.hoi(m.server_port, 3) == 'hong')
m.shutdown()
m.server_close()
kt('hỏi thật: không ai nghe là không trả lời', cc.hoi(m.server_port, 1) == 'im')

# Trọn một vòng với dịch vụ giả
lenh, giu = [], [False]


def flock(*a):
    if giu[0]:
        raise BlockingIOError


sys.modules['fcntl'] = types.SimpleNamespace(flock=flock, LOCK_EX=2, LOCK_NB=4)
cc.NOI, cc.dich_vu, cc.hoi, cc._lenh = os.path.join(tam, 'canh2'), lambda: ('active', 9999, 1), lambda: 'im', lambda *a, **k: lenh.append(a) or ''
os.makedirs(cc.NOI)
giu[0] = True
for _ in range(5):
    cc.mot_vong(None)
kt('gói mới đang lên thì không gọi lệnh nào', lenh == [], lenh)
giu[0] = False
for _ in range(3):
    cc.mot_vong(None)
d = cc.doc()
kt('trọn vòng: mở lại đúng một lần, có ghi sổ', [a[1] for a in lenh] == ['reset-failed', 'restart'] and len(d['so']) == 1 and 'không trả lời 3 phút' in d['so'][0]['vi'], (lenh, d))
with open(cc.NOI + '/tinh-trang.json', 'w') as f:
    f.write('{hỏng')
cc.mot_vong(None)
kt('sổ hỏng thì tự làm lại', cc.doc()['tt']['im'] == 1, cc.doc())
# Đo giúp những chỗ CRM không có quyền đọc: chỉ có tổng byte, mỗi ngày một lần, hai tên cùng một tệp tính một lần
kho = os.path.join(tam, 'kho-dong')
os.makedirs(kho)
with open(os.path.join(kho, 'a'), 'wb') as f:
    f.write(b'x' * 300_000)
os.link(os.path.join(kho, 'a'), os.path.join(kho, 'b'))
cc.NOI_DO, cc.hoi = {'sao_may': kho}, lambda: 'tot'
cc.mot_vong(None)
d1 = cc.doc()['dia']
kt('đo chỗ đóng: tổng byte, không kèm tên tệp', 300_000 <= d1['o']['sao_may'] < 310_000 and set(d1) == {'luc', 'o'}, d1)
os.remove(os.path.join(kho, 'a'))
os.remove(os.path.join(kho, 'b'))
cc.mot_vong(None)
kt('trong ngày thì giữ số cũ, không đọc lại ổ', cc.doc()['dia'] == d1, cc.doc()['dia'])
kt('sang ngày mới thì đo lại', cc.do_dia(d1, dt.datetime.now() + dt.timedelta(days=1))['o'] == {'sao_may': 0})

# ---------- /healthz: tốt thì nhớ 5 giây, chưa sẵn sàng thì hỏi lại ngay ----------
gio, hoi, tt = [100.0], [], ['dang_mo']
giam_sat.time = types.SimpleNamespace(**{k: getattr(time, k) for k in ('strftime', 'time')}, monotonic=lambda: gio[0])
giam_sat.du_an = types.SimpleNamespace(danh_sach=lambda: hoi.append(1) or [{'bat': 1, 'trang_thai': tt[0]}, {'bat': 0, 'trang_thai': 'tat'}])
giam_sat._khoe = (0, True)


def khoe(them=0.0):
    gio[0] += them
    return giam_sat.khoe(), len(hoi)


kt('đang mở thì báo chưa sẵn sàng', khoe() == (False, 1))
kt('hỏi dồn trong nửa giây không đọc lại, người ngoài không làm nặng máy được', [khoe(.1) for _ in range(4)] == [(False, 1)] * 4)
tt[0] = 'chay'
kt('vừa mở xong là báo tốt ngay, không chờ hết 5 giây', khoe(.2) == (True, 2))
tt[0] = 'loi'
kt('câu trả lời tốt vẫn nhớ 5 giây', khoe(4.9) == (True, 2))
kt('quá 5 giây thì thấy dự án đã dừng', khoe(.2) == (False, 3))

if 'trung_tam.noi' in sys.modules:
    sys.modules['trung_tam.noi'].nha()
    sys.modules['trung_tam.noi'].rut()
shutil.rmtree(tam, ignore_errors=True)
print(f'bao_som_kiem.py: {so - len(sai)}/{so} đạt')
sys.stdout.flush()
os._exit(1 if sai else 0)
