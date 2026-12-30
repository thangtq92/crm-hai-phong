"""Kiểm "RAM, ổ đĩa đang nằm ở đâu" và bốn dòng của nút Tăng tốc, trên một máy Linux giả bằng tệp. Chạy: python -X utf8 -B trung_tam/kiem/may_o_dau_kiem.py"""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import types

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), GOC]
tam = tempfile.mkdtemp(prefix='hp-odau-')
os.environ['HP_DU_LIEU'] = os.path.join(tam, 'du-lieu')
os.makedirs(os.path.join(tam, 'du-lieu', 'trung-tam'))
import may_gia  # noqa: E402

os.environ['HP_PROC'], os.environ['HP_CG'] = may_gia.dung(tam + '/may', {os.getpid(): 71, 7001: 130, 7002: 57})
from trung_tam import cai_tien, du_an, goi_thue, may_o_dau as m, nen, soi_tien_trinh, suc_khoe  # noqa: E402

so, sai = 0, []


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('SAI ', ten, ct)


# ---------- RAM ----------
du_an._may.clear()
for ma, pid in (('mot', 7001), ('hai', 7002)):
    du_an._may[ma] = types.SimpleNamespace(ma=ma, p=types.SimpleNamespace(pid=pid, poll=lambda: None))
TEN = {'trung-tam': 'Trung tâm', 'mot': 'Dự án Một', 'hai': 'Dự án Hai'}
r = m.ram(TEN)
o = {x['ten']: x['mb'] for x in r['o']}
kt('tổng, đang dùng, trống, bộ đệm đúng số của máy', (r['tong'], r['dung'], r['trong'], r['dem']) == (1962, 1031, 231, 700), r)
kt('đang dùng + bộ đệm + trống = tổng', r['dung'] + r['dem'] + r['trong'] == r['tong'], r)
kt('từng chương trình CRM một dòng, đúng tên', (o['Trung tâm'], o['Dự án Một'], o['Dự án Hai']) == (71, 130, 57), o)
kt('các phần cộng lại đúng bằng phần đang dùng', abs(sum(o.values()) - r['dung']) <= len(o), (sum(o.values()), r['dung']))
kt('không tính CRM hai lần, bộ đệm tệp không tính vào dịch vụ', max(o.values()) < 600 and not any(v == 380 for v in o.values()), o)
kt('trang dùng thử, khách thuê, dịch vụ lớn có tên dễ hiểu', o['Trang dùng thử'] == 185 and o['Khách thuê'] == 64 and o['Chặn dò mật khẩu'] == 38, o)
kt('dịch vụ nhỏ gộp vào phần còn lại, xếp nặng trước', [x['k'] for x in r['o']].count('con') == 1 and 'cron' not in json.dumps(r) and [x['mb'] for x in r['o']] == sorted((x['mb'] for x in r['o']), reverse=True), r['o'])
kt('không lộ tên dịch vụ, đường dẫn', not any(s in json.dumps(r) for s in ('.service', '/', 'fail2ban', 'crm-khach@')), r)
goi_thue.LA_KHACH = True
r = m.ram(TEN)
kt('khách thuê chỉ thấy phần của mình', {x['k'] for x in r['o']} == {'crm'}, r)
goi_thue.LA_KHACH = False
shutil.move(tam + '/may/proc/7002', tam + '/may/proc/7002x')
kt('dự án vừa tắt giữa chừng thì bỏ qua, không lỗi', 'Dự án Hai' not in {x['ten'] for x in m.ram(TEN)['o']})
shutil.move(tam + '/may/proc/7002x', tam + '/may/proc/7002')

# ---------- Ổ đĩa ----------
kho = os.path.join(tam, 'kho')
os.makedirs(kho + '/trong')
with open(kho + '/trong/a', 'wb') as f:
    f.write(b'x' * 400_000)
os.link(kho + '/trong/a', kho + '/b')
kt('hai tên cùng một tệp tính một lần', 400_000 <= m._nang([kho, tam + '/khong-co']) < 410_000, m._nang([kho]))
kt('không có thư mục thì là 0', m._nang([tam + '/khong-co']) == 0)
that_, dem_ = m._nang, []
m._nang = lambda *t: dem_.append(1) or time.sleep(.15) or 7
m._ngoai[:] = 0, {}
os_ = m.os
m.os = types.SimpleNamespace(name='posix')  # máy Windows cũng thử được phần chờ này: đo thật đã thay bằng số giả
luc_ = time.monotonic()
som = [m.ngoai_crm(.05), m.ngoai_crm(.05)]
lau = time.monotonic() - luc_
m._luot[0].join(10)
kt('ổ đĩa đọc lâu: người bấm Kiểm lại không phải chờ, hai lần bấm chỉ đo một lượt, lần sau có đủ số', lau < .6 and som == [{}, {}] and len(dem_) == len(m.NOI) and all(m.ngoai_crm(.05).get(k) == 7 for k, *_ in m.NOI), (lau, som, len(dem_)))
m._nang, m._ngoai[:], m.os = that_, (0, {}), os_
MB = 2**20
do = dict(noi=[dict(ma='mot', db=40 * MB, media=70 * MB, sao=90 * MB, log=MB)], ma=30 * MB, bang=[], ngoai={'he': 3000 * MB, 'goi': 111 * MB, 'nhat_ky': 77 * MB, 'demo': None, 'khach': 0, 'sao_may': None, 'quay_lai': None, 'trao': 3998 * MB})
canh = soi_tien_trinh.nguoi_canh
soi_tien_trinh.nguoi_canh = lambda: {'dia': {'luc': '2026-12-28T03:00:00', 'o': {'demo': 50 * MB, 'quay_lai': 1100 * MB}}}
m.shutil = types.SimpleNamespace(disk_usage=lambda _: types.SimpleNamespace(total=50 * 1024 * MB, free=40 * 1024 * MB))
r = m.dia(do)
o = {x['ten']: x['byte'] // MB for x in r['o']}
kt('chỗ CRM không đọc được thì lấy số của chương trình trông', o['Trang dùng thử'] == 50 and o['Điểm quay lại trước mỗi lần cập nhật'] == 1100, o)
con = [x for x in r['o'] if x['k'] == 'con']
kt('chưa ai đo được thì nói rõ, không đoán', len(con) == 1 and 'Chưa đo được: bản sao lưu của máy chủ' == con[0]['ten'], con)
kt('các phần cộng lại đúng bằng chỗ đã dùng', sum(x['byte'] for x in r['o']) == r['dung'], (sum(x['byte'] for x in r['o']), r['dung']))
kt('xếp nặng trước, phần trống không thì bỏ', [x['byte'] for x in r['o']] == sorted((x['byte'] for x in r['o']), reverse=True) and 'Khách thuê' not in o, o)
kt('chưa đo lần nào thì không có dòng nào', m.dia({})['o'] == [])
soi_tien_trinh.nguoi_canh = canh

# ---------- Bốn dòng của nút Tăng tốc ----------
c = suc_khoe.mo()
gio = nen.hom_nay()
cot = [x[1] for x in c.execute('PRAGMA table_info(luu_luong)')]
dong = lambda **k: c.execute(f"INSERT INTO luu_luong({','.join(k)}) VALUES({','.join('?' * len(k))})", list(k.values()))  # noqa: E731
dong(gio=nen.lui_ngay(2)[:13], c2=100, c3=0, c4=0, c5=0, byte=100 * 8192)
dong(gio=gio + 'T00', c2=50, c3=50, c4=0, c5=0, byte=100 * 2048)
c.commit()
kq = [dict(ma='trung-tam', ten='T', man=3, truoc=900, sau=30), dict(ma='mot', ten='M', man=10, truoc=4100, sau=120), dict(ma='hai', ten='H', loi='x')]
a, b = dict(may=1100, crm=300, dia=500 * MB), dict(may=1020, crm=240, dia=430 * MB)
d = {x['k']: x for x in m.bon(a, b, kq, 60 * MB, {'lan': 7, 'mb': 210})}
kt('đủ bốn dòng đúng thứ tự', list(d) == ['thoi_gian', 'ram', 'dia', 'truyen'])
kt('thời gian: cộng các màn, bỏ nơi bị lỗi', (d['thoi_gian']['truoc'], d['thoi_gian']['sau']) == ('5,0 giây', '150 ms') and d['thoi_gian']['giam'], d['thoi_gian'])
kt('RAM: có số trước, sau và số MB đã trả', (d['ram']['truoc'], d['ram']['sau']) == ('300 MB', '240 MB') and '60 MB' in d['ram']['ct'] and '210 MB' in d['ram']['ct'], d['ram'])
kt('ổ đĩa: nói rõ bớt nhờ nén bản sao lưu', d['dia']['giam'] and '70 MB' in d['dia']['ct'] and '60 MB' in d['dia']['ct'], d['dia'])
kt('truyền nhận: so bảy ngày trước với hôm nay', (d['truyen']['truoc'], d['truyen']['sau']) == ('8,0 KB', '2,0 KB') and '50%' in d['truyen']['ct'] and d['truyen']['giam'], d['truyen'])
d = {x['k']: x for x in m.bon(a, dict(a), kq[2:], 0, {'lan': 0, 'mb': 0})}
kt('không giảm thì không khoe, có lý do', not any(d[k]['giam'] for k in ('thoi_gian', 'ram', 'dia')) and all('Không giảm' in d[k]['ct'] for k in ('ram', 'dia')), d)
d = {x['k']: x for x in m.bon(a | {'crm': None}, a | {'crm': None}, kq, 0, {'lan': 0, 'mb': 0})}
kt('máy không đo được RAM thì để trống, nói rõ', d['ram']['sau'] == '' and 'không đo được' in d['ram']['ct'] and not d['ram']['giam'], d['ram'])

# ---------- RAM theo giờ chạy ----------
import datetime as dt  # noqa: E402


def nap(tinh, mo_truoc=8):
    c.execute('DELETE FROM may')
    nay = dt.datetime.now().replace(minute=30, second=0, microsecond=0)
    for g in range(12, -1, -1):
        for ph in (0, 20):
            luc = nay - dt.timedelta(hours=g, minutes=ph)
            c.execute('INSERT OR REPLACE INTO may VALUES(?,?,?,?,?,?)', (luc.isoformat()[:16], 5, 50, 20, 0, json.dumps({'ram_tong': 1962, 'rieng': {'trung-tam': 70, 'mot': tinh(12 - g) + (80 if ph else 0)}})))
    c.commit()
    return cai_tien.ram_gio(c, (nay - dt.timedelta(hours=mo_truoc)).isoformat(timespec='seconds'))


r = nap(lambda g: 100 + 6 * g)
kt('đáy từng giờ dâng đều: đo đúng 6 MB mỗi giờ, báo tăng dần', r['tang'] == 6 and r['dan'], r)
kt('lúc cao điểm vọt lên rồi xuống không bị tính', min(r['crm']) == 170 and max(r['crm']) == 242, r['crm'])
r = nap(lambda g: 100 + g % 2)
kt('đứng yên thì không báo', abs(r['tang']) < 1 and not r['dan'], r)
r = nap(lambda g: 100 + 40 * (g > 4), 2)
kt('vừa mở lại vài giờ thì chưa kết luận', r['tang'] is None and not r['dan'], r)
c.close()

sys.modules['trung_tam.noi'].nha()
sys.modules['trung_tam.noi'].rut()
shutil.rmtree(tam, ignore_errors=True)
print(f'may_o_dau_kiem.py: {so - len(sai)}/{so} đạt')
sys.stdout.flush()
os._exit(1 if sai else 0)
