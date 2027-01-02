"""Kiểm việc chạy nền và cảnh báo: một chỗ hỏng không kéo chỗ khác, mất bản sao lưu thì kêu, Sổ lỗi không đếm đôi, hai việc nền không hỏi GitHub quá lượt.
Chạy: python -X utf8 -B trung_tam/kiem/chay_nen_kiem.py. Mọi thứ trong thư mục tạm, không gọi ra ngoài."""
import datetime as dt
import json
import logging
import os
import sqlite3
import sys
import tempfile
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAM = tempfile.mkdtemp(prefix='chay-nen-')
os.environ.update(HP_DU_LIEU=TAM, HP_DU_AN=os.path.join(TAM, 'du_an'))
os.makedirs(os.path.join(TAM, 'trung-tam'))
os.makedirs(os.path.join(TAM, 'du_an'))
sys.path.insert(0, GOC)
from trung_tam import may_chu  # noqa: E402,F401 - nạp đủ mọi phần
from trung_tam import du_an, giam_sat, gom, kho_sao, nen, phong_claude, pl_git, pl_github, so_loi, suc_khoe, tai_khoan, thong_bao, toan_canh  # noqa: E402

logging.disable(50)
sai, so = [], 0


def kt(ten, dung, them=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[:400])


class Het(BaseException):
    """Dừng vòng lặp vô tận sau số lượt cần kiểm."""


def chay_vong(ham, luot):
    """Chạy một vòng nền đúng số lượt, không nghỉ thật."""
    dem = [0]

    def nghi(_):
        dem[0] += 1
        if dem[0] > luot:
            raise Het
    giu, nen.nghi = nen.nghi, nghi
    try:
        ham()
    except Het:
        pass
    finally:
        nen.nghi = giu


nen.khoi_tao()
phong_claude.khoi_tao()
db = nen.db()
MA = ('mot', 'hai', 'ba')
for i, ma in enumerate(MA):
    nen.chen(db, 'du_an', {'ma': ma, 'ten': 'Dự án ' + ma, 'bat': 1, **({'thu_tu': i} if 'thu_tu' in {r['name'] for r in db.execute('PRAGMA table_info(du_an)')} else {})})
May = type('May', (), {'doi': 1, 'cong': 1})
giu_chay, du_an.dang_chay = du_an.dang_chay, lambda ma: May
lo = []


def hong(*a, **k):
    raise OSError('ổ đĩa đầy')


# ---------- Sao lưu Trung tâm hỏng, số vẫn phải lấy ----------
gom.NHIP = 0  # lượt nào cũng là lượt tới giờ sao lưu
gom.sao_luu, gom.lay, tai_khoan.khoa_bu = hong, lambda ma, tu: lo.append(ma), lambda ma: None
chay_vong(gom._vong, 0)
kt('sao lưu Trung tâm báo đầy ổ thì lượt đó vẫn lấy số mọi dự án', lo == list(MA), lo)

# ---------- Một dự án trả lỗi, các dự án sau vẫn được tính sẵn ----------
lo.clear()


def hoi(ma, *a):
    lo.append(ma)
    if ma == 'mot':
        raise nen.Loi('Dự án đang bận', 502)
    if ma == 'hai':
        raise ValueError('số lạ')


toan_canh._hoi = hoi
chay_vong(toan_canh._vong, 1)
kt('dự án trả lỗi không chặn lượt tính sẵn của dự án sau', lo == list(MA), lo)
du_an.dang_chay = giu_chay

# ---------- Cộng sẵn số hỏng không làm kẹt bộ đếm lượt ----------
giu_vong = {n: getattr(suc_khoe, n) for n in ('nho_san', 'kiem_du_lieu', 'kiem_https', 'do_may', '_do_ma_nen', 'ghi')}
giu_gs = {n: getattr(giam_sat, n) for n in ('phut', 'dung_luong')}
luot, nho, nghi = [], [], []


def nho_hong(_):
    nho.append(1)
    raise ValueError('số lạ trong bảng đường')


suc_khoe.nho_san, suc_khoe.kiem_du_lieu, suc_khoe.kiem_https, suc_khoe._do_ma_nen, suc_khoe.ghi = nho_hong, dict, lambda _: {}, lambda: None, lambda _: None
suc_khoe.do_may = lambda: {'cpu': 1, 'ram': 1, 'dia': 1, 'trao': 0, 'them': {}}
giam_sat.phut, giam_sat.dung_luong = lambda c, m, lan: luot.append(lan), dict
chay_vong(suc_khoe._vong, 4)
kt('cộng sẵn số hỏng: cảnh báo vẫn chạy đủ, bộ đếm lượt vẫn tăng', luot == [0, 1, 2, 3, 4], luot)
kt('không thử lại mãi mỗi lượt', len(nho) == 1, nho)
for n, f in giu_vong.items():
    setattr(suc_khoe, n, f)
for n, f in giu_gs.items():
    setattr(giam_sat, n, f)

# ---------- Cảnh báo ----------
c = suc_khoe.mo()
trang_thai = {ma: 'chay' for ma in MA}
du_an.danh_sach = lambda *a, **k: [{'ma': ma, 'ten': 'Dự án ' + ma, 'bat': 1, 'trang_thai': trang_thai[ma]} for ma in MA]
keu = []
thong_bao.bao = lambda *a, **k: keu.append(a[2])
m = {'cpu': 1, 'ram': 1, 'dia': 1, 'dia_con': 50, 'them': {}}
xet = lambda: giam_sat.xet(c, {**m, **{k: m.get(k) for k in ('hang', 'bo_nho', 'luong')}})[0]  # noqa: E731
tot = {'chinh': 'ok', 'sao': 'ok'}
giam_sat.luu(c, 'du_lieu', {'mot': {**tot, 'sao': ''}, 'hai': {**tot, 'sao': ''}})
kq = xet()
kt('dự án vừa mở trong ngày thì chưa báo thiếu bản sao', not [k for k in kq if k.startswith('sao-')], kq)
if giam_sat.doc(c, 'chua_sao')[1]:
    giam_sat.luu(c, 'chua_sao', {'mot': nen.lui_ngay(2), 'hai': nen.bay_gio()})
kq = xet()
kt('quá một ngày vẫn không có bản sao nào thì báo mức nguy, chỉ nơi đó', [(k, v[0]) for k, v in kq.items() if k.startswith('sao-')] == [('sao-mot', 'nguy')], kq)
for _ in range(3):
    giam_sat.soat(c, {k: v for k, v in kq.items() if k == 'sao-mot'})
kt('thiếu bản sao thì chuông kêu đúng một lần', len([t for t in keu if 'chưa có bản sao lưu nào' in t]) == 1, keu)
giam_sat.luu(c, 'du_lieu', {'ba': tot})
kq = [xet(), giam_sat.luu(c, 'du_lieu', {'ba': {**tot, 'sao': ''}}), xet()]
kt('từng có bản sao nay không còn thì báo ngay, lượt sau vẫn báo', 'sao-ba' in kq[0] and 'sao-ba' in kq[2], kq)
giam_sat.luu(c, 'du_lieu', {})

giam_sat._hong_web = True
giam_sat.luu(c, 'web', {'ma': 0, 'loi': 'Không nối được'})
kt('mọi dự án chạy mà trang không mở được thì báo', 'web' in xet())
trang_thai['hai'] = 'dung'
kq = xet()
kt('một dự án dừng không che cảnh báo trang không mở được', 'web' in kq and 'tat' in kq, kq)
giam_sat.luu(c, 'web', {'ma': 503, 'loi': 'Trang trả mã 503'})
kq = xet()
kt('trang báo 503 chỉ vì có dự án dừng thì không báo hai lần', 'web' not in kq and 'tat' in kq, kq)
trang_thai['hai'] = 'chay'
kt('503 mà mọi dự án đang chạy thì vẫn báo trang', 'web' in xet())
giam_sat._hong_web = False


# ---------- Sao lưu ra ngoài hỏng nhiều ngày ----------
def gui(*a):
    raise kho_sao.Hong('Nơi nhận đã hết chỗ.')


kho_sao.san_sang, kho_sao.nen_cu, kho_sao.don, kho_sao.gui = lambda: True, lambda: 0, lambda *a: (0, 0), gui
kho_sao.main(14, 12)
kt('mới hỏng lượt đầu thì chưa kêu', 'sao-ngoai' not in xet())
d = kho_sao.doc(kho_sao.SO)
kho_sao.ghi(kho_sao.SO, d | {'hong_tu': (dt.datetime.now() - dt.timedelta(days=2, hours=1)).isoformat(timespec='seconds')})
kho_sao.main(14, 12)
kq = xet()
kt('hỏng liền quá hai ngày thì báo mức nguy, nói rõ vì sao', kq.get('sao-ngoai', [''])[0] == 'nguy' and 'hết chỗ' in kq['sao-ngoai'][2], kq)
kho_sao.gui = lambda *a: None
kho_sao.main(14, 12)
kt('gửi được thì hết báo', 'sao-ngoai' not in xet())
c.close()

# ---------- Sổ lỗi ----------
os.makedirs(os.path.join(TAM, 'mot'), exist_ok=True)
tep = os.path.join(TAM, 'mot', 'su-co.jsonl')


def viet(*ten):
    with open(tep, 'w', encoding='utf-8') as f:
        for t in ten:
            f.write(json.dumps({'nguon': 'may', 'muc': 'loi', 'loai': 'KeyError', 'noi': 'GET /x', 'loi': t, 'van': t, 'luc': nen.bay_gio(), 'lan': 1, 'dau': []}) + '\n')


s = so_loi.mo()
lan = lambda: {r['loi']: r['lan'] for r in s.execute('SELECT loi,lan FROM su_co')}  # noqa: E731
viet('a', 'b', 'c')


class Ban:
    """Kho báo bận ở lần thêm lỗi thứ ba."""
    def __init__(self, c):
        self.c, self.n = c, 0

    def execute(self, q, *a):
        if q.startswith('INSERT INTO su_co('):
            self.n += 1
            if self.n == 3:
                raise sqlite3.OperationalError('database is locked')
        return self.c.execute(q, *a)


try:
    so_loi.gom(Ban(s))
except sqlite3.OperationalError:
    pass
so_loi.gom(s)
kt('kho bận giữa lúc gom thì lượt sau không đếm đôi', lan() == {'a': 1, 'b': 1, 'c': 1}, lan())
viet('a', 'd')
xoa, os.remove = os.remove, hong
try:
    so_loi.gom(s)
finally:
    os.remove = xoa
so_loi.gom(s)
kt('đọc xong mà chưa kịp xóa tệp thì lượt sau không đếm đôi', lan() == {'a': 2, 'b': 1, 'c': 1, 'd': 1} and not os.path.exists(tep + '.doc'), lan())
with open(tep, 'w', encoding='utf-8') as f:
    f.write('hỏng{\n[]\n' + json.dumps({'nguon': 'may', 'muc': 'loi', 'loai': 'x', 'noi': 'y', 'loi': 'nửa chữ \ud800', 'van': 'e', 'luc': nen.bay_gio(), 'lan': 'x'}) + '\n' + json.dumps({'nguon': 'may', 'muc': 'loi', 'loai': 'x', 'noi': 'y', 'loi': 'nửa \ud800', 'van': 'g', 'luc': nen.bay_gio(), 'lan': 1}) + '\n')
so_loi.gom(s)
kt('dòng hỏng không chặn dòng tốt', len(lan()) == 5 and not os.path.exists(tep + '.doc'), lan())
so_loi.TOI_DA = 5
viet('moi-tinh', 'a')
so_loi.gom(s)
X = type('X', (), {'q': {}, 'db': db, 'user': {'id': 1}, 'la': lambda self, *v: True})
kt('sổ đủ trần: lỗi cũ vẫn đếm, không xóa lỗi nào, màn Sổ lỗi nói rõ là đã đầy', lan()['a'] == 3 and len(lan()) == 5 and so_loi.xem(X()).get('day') == 5)
so_loi.TOI_DA = 3000
kt('chưa đầy thì không báo', so_loi.xem(X()).get('day') == 0)
s.close()

# ---------- Lượt hỏi GitHub ----------
goi = []


def tai(u):
    goi.append(u)
    if 'info/refs' in u:  # lần nào cũng có nhánh mới đẩy, cả hai việc đều muốn hỏi
        return ''.join(f'003f{(len(goi) * 100 + i):040x} refs/heads/{t}\n' for i, t in enumerate(['main', *(f'viec/lc-nhanh-{k}' for k in range(8))])).encode()
    if '/compare/' in u:
        luc = {'commit': {'committer': {'date': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}}}
        return json.dumps({'ahead_by': 1, 'commits': [luc], 'merge_base_commit': luc, 'files': []}).encode()
    return b'{"workflow_runs": []}'


pl_git.TAI = pl_github.TAI = tai
for _ in range(3600 // pl_git.NHIP):  # một giờ
    pl_git.mot_lan()
    for _ in range(6):
        pl_github._hoi_kiem[0] = -1e9
        pl_github.mot_lan()
api = [u for u in goi if 'api.github.com' in u]
kt('một giờ dồn dập: hai việc cộng lại không quá 60 lượt', 30 < len(api) <= 60, len(api))
kt('hết lượt thì giữ phần đã biết, không báo hỏng', pl_git.mot_lan() is False and pl_git.da_biet()['nhanh'] and not pl_git.da_biet()['loi'], pl_git.da_biet()['loi'])

nen.nha()
print(f'chay_nen_kiem.py: {so - len(sai)}/{so} đạt', flush=True)  # os._exit không tự đẩy chữ ra tệp
time.sleep(.1)
os._exit(1 if sai else 0)
