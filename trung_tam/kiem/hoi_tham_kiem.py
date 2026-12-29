"""Kiểm Hỏi thăm hằng tháng: đọc thẳng mọi tệp dữ liệu, nhật ký để chắc không còn dấu người trả lời; dưới 5 người thì không có kết quả; quyền; việc sẽ đổi.
Chạy: python -X utf8 -B trung_tam/kiem/hoi_tham_kiem.py"""
import fnmatch
import glob
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

os.environ['HP_TB_NHIP'] = '1'
T = '/tt/api/hoi-tham'
VAI = ('hr', 'tn', 'a', 'b', 'c', 'la')  # sáu nhân viên; chu, gd là người đọc kết quả
MA = {'chu': 1, 'hr': 2, 'gd': 3, 'tn': 4, 'a': 5, 'b': 6, 'c': 7, 'la': 8}
chu_ky = lambda ten, dot: f'GOPY{dot}x{ten.upper()}x7391'  # noqa: E731 - chữ lạ để tìm trong byte của tệp

# Chạy riêng trong tiến trình con: ghi 40 lô, xem vị trí góp ý trong tệp có đi theo thứ tự gửi không
XAO = f"""
import os, sys, sqlite3; sys.path.insert(0, {GOC!r})
from trung_tam import nen, hoi_tham as h
nen.khoi_tao(); h.khoi_tao()
nen.db().execute("INSERT INTO hoi_tham_dot(thang,mo,den) VALUES('2099-01','2099-01-01','2099-01-07')")
dau, hang = [], []
for lan in range(40):
    for i in range(5):
        h.nhan_phieu(1000 + lan * 10 + (7 * i + 3) % 5, [i + 1] * 3, f'lo{{lan:02d}}nguoi{{i}}het')
    b = open(h._tep(), 'rb').read()
    dau.append(sorted(range(5), key=lambda i: b.find(f'lo{{lan:02d}}nguoi{{i}}het'.encode()))); assert not h._cho.ai and not h._cho.gop
    hang.append([r[0] for r in sqlite3.connect(h._tep()).execute('SELECT chu FROM gop WHERE chu LIKE ? ORDER BY ma', (f'lo{{lan:02d}}%',))])
dong = set()  # đóng 40 đợt, mỗi đợt 6 phiếu gửi theo cùng một thứ tự: một lô 5 và một phiếu lẻ
for lan in range(40):
    nen.db().execute('UPDATE hoi_tham_dot SET dong=1')
    ma = nen.db().execute("INSERT INTO hoi_tham_dot(thang,mo,den) VALUES(?,'2099-01-01','2099-01-07')", (f'2098-{{lan}}',)).lastrowid
    for i in range(6):
        h.nhan_phieu(i + 1, [3] * 3, f'g{{i}}')
    nen.db().execute("UPDATE hoi_tham_dot SET den='2000-01-01' WHERE id=?", (ma,))
    h.dong_neu_het()
    dong.add(nen.db().execute('SELECT gop FROM hoi_tham_dot WHERE id=? AND so=6', (ma,)).fetchone()[0])
print(len(set(map(tuple, dau))), len({{tuple(c[9:10] for c in x) for x in hang}}), len(dong))
"""


def cac_tep(m):
    kq = {}
    for t in glob.glob(os.path.join(m.tam, '**'), recursive=True):
        if os.path.isfile(t):
            with open(t, 'rb') as f:
                kq[os.path.relpath(t, m.tam)] = f.read()
    return kq


def co_chu(m, chu):
    """Các tệp có chuỗi này trong byte thô, kể cả chỗ đã xóa, WAL, nhật ký."""
    return [t for t, b in cac_tep(m).items() if chu.encode() in b]


def doc(m, ten, lenh, *a):
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', ten), timeout=10)
    try:
        return c.execute(lenh, a).fetchall()
    finally:
        c.close()


def bang(m, ten='crm.db'):
    """Mọi dòng của mọi bảng."""
    return {t: doc(m, ten, f'SELECT * FROM "{t}"') for (t,) in doc(m, ten, "SELECT name FROM sqlite_master WHERE type='table'")}


def dem_tam(m):
    return [doc(m, 'hoi-tham.tam', f'SELECT COUNT(*) FROM {b}')[0][0] for b in ('da', 'dem', 'gop')]


def mo_lai(m):
    """Tắt máy chủ rồi mở lại trên cùng dữ liệu, như lúc lên bản mới."""
    m.p.terminate()
    m.p.wait(30)
    m.p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'chay.py')], stdout=m.log, stderr=m.log, env={
        **os.environ, 'HP_PORT': str(m.cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an'), 'HP_NS_KIEM': '1'})
    for _ in range(150):
        try:
            if Nguoi(m.cong).get('/tt/api/toi')[0] == 200:
                return
        except OSError:
            pass
        time.sleep(.1)
    raise SystemExit('Không mở lại được')


def cho(ham, giay=12):
    het = time.time() + giay
    while time.time() < het:
        if kq := ham():
            return kq
        time.sleep(.2)
    return ham()


with tempfile.TemporaryDirectory(prefix='ht-xao-') as tam:
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', XAO], env={**os.environ, 'HP_DU_LIEU': tam}, capture_output=True, text=True, encoding='utf-8')
    so_dau = [int(i) for i in r.stdout.split()] or [0]

with May(0) as m:
    kt = m.kt
    kt('Thứ tự góp ý trong tệp không theo thứ tự gửi: 40 lô, 40 lần đóng đợt ra nhiều kiểu xếp khác nhau', len(so_dau) == 3 and min(so_dau) >= 15, (so_dau, r.stderr[-600:]))
    ng = {t: m.nguoi(t) for t in MA}
    chu, gd, a = ng['chu'], ng['gd'], ng['a']
    gui = lambda t, diem=(3, 4, 5), dot=1: ng[t].post(T + '/gui', {'diem': list(diem), 'gop_y': chu_ky(t, dot)})  # noqa: E731
    m.gio('2026-12-22T09:00:00')

    # ---------- Mặc định tắt, quyền ----------
    kt('Mặc định tắt: ai hỏi cũng chỉ biết là tắt', all(n.get(T)[1] == {'bat': False} for n in ng.values()) and a.get('/tt/api/trang-toi')[1]['hoi_tham'] is False)
    kt('Đang tắt: không mở đợt, không gửi được', [gd.post(T + '/mo')[0], gui('a')[0]] == [400, 400])
    kt('Chỉ Chủ hệ thống bật được', [ng[t].post(T + '/bat', {'bat': True})[0] for t in ('a', 'hr', 'gd')] == [403] * 3 and chu.post(T + '/bat', {'bat': 'x'})[0] == 400 and chu.post(T + '/bat', {'bat': True})[0] == 200)
    kt('Bật rồi thì lãnh đạo thấy loại thông báo này ở Cách nhận, tự tắt được; nhân viên không thấy', ['hoi_tham' in {i['loai'] for i in ng[t].get('/tt/api/tb/cach')[1]['ds']} for t in ('chu', 'gd', 'a', 'hr')] == [True, True, False, False])
    kt('Chưa có đợt thì không gửi được', gui('a')[0] == 400)
    kt('Nhân viên, nhân sự không mở được đợt, không đọc được góp ý, không đăng việc', [ng[t].goi(*g)[0] for t in ('a', 'hr') for g in (('POST', T + '/mo'), ('GET', T + '/gop-y?dot=1'), ('POST', T + '/viec', {'dot': 1, 'viec': 'x' * 20}))] == [403] * 6)
    kt('Giám đốc mở được đợt, mở hai lần thì không', [gd.post(T + '/mo')[0], chu.post(T + '/mo')[0]] == [200, 400])
    kt('Người đọc kết quả không trả lời', [gui('chu')[0], gui('gd')[0]] == [400, 400])
    kt('Mức chấm sai bị từ chối', [a.post(T + '/gui', {'diem': d})[0] for d in ([1, 2], [1, 2, 6], [0, 1, 2], ['1', 2, 3], [True, 2, 3], [1.5, 2, 3], 'abc', None)] == [400] * 8)
    s, r = a.get(T)
    kt('Nhân viên thấy ba câu, ngày đóng', s == 200 and len(r['cau']) == 3 and r['dot'] == {'thang': '2026-12', 'den': '2026-12-28', 'da': False}, r)

    # ---------- Một người trả lời: không tệp nào đổi theo ----------
    truoc, tam_truoc, xem_truoc = bang(m), cac_tep(m)[os.path.join('trung-tam', 'hoi-tham.tam')], (gd.get(T)[1], chu.get(T)[1], ng['b'].get(T)[1])
    kt('Nhân viên gửi được', gui('a', (1, 1, 1))[0] == 200)
    kt('Gửi một phiếu: crm.db không thêm, không đổi dòng nào ở bảng nào', bang(m) == truoc, [t for t, d in bang(m).items() if d != truoc[t]])
    kt('Gửi một phiếu: tệp tạm giữ nguyên từng byte', cac_tep(m)[os.path.join('trung-tam', 'hoi-tham.tam')] == tam_truoc and dem_tam(m) == [0, 0, 0])
    kt('Góp ý chưa đủ lô không nằm ở tệp nào, kể cả nhật ký, WAL', co_chu(m, chu_ky('a', 1)) == [], co_chu(m, chu_ky('a', 1)))
    kt('Gửi lần hai bị chặn khi phiếu còn trong bộ nhớ', gui('a')[0] == 409 and a.get(T)[1]['dot']['da'] is True)
    for t in ('b', 'c', 'hr'):
        gui(t, (2, 3, 4))
    kt('Bốn phiếu: vẫn chưa ghi gì', dem_tam(m) == [0, 0, 0] and bang(m) == truoc)
    kt('Người khác, Giám đốc, Chủ hệ thống không thấy gì đổi khi có người trả lời', (gd.get(T)[1], chu.get(T)[1]) == xem_truoc[:2] and ng['la'].get(T)[1] == xem_truoc[2])
    kt('Đang mở thì không có kết quả, góp ý', gd.get(T + '/ds')[1]['ds'] == [] and gd.get(T + '/gop-y?dot=1')[0] == 404 and chu.get(T + '/gop-y?dot=1')[0] == 404)

    # ---------- Đủ năm: ghi một lô ----------
    gui('tn', (5, 5, 5))
    kt('Đủ năm phiếu thì ghi cả lô', dem_tam(m)[0] == 5 and dem_tam(m)[2] == 5, dem_tam(m))
    cot = {b: [r[1] for r in doc(m, 'hoi-tham.tam', f'PRAGMA table_info({b})')] for (b,) in doc(m, 'hoi-tham.tam', "SELECT name FROM sqlite_master WHERE type='table'")}
    kt('Tệp tạm chỉ có ba bảng rời, không cột giờ, không cột nối người với phiếu', cot == {'da': ['dot', 'tk'], 'dem': ['dot', 'cau', 'diem', 'so'], 'gop': ['dot', 'ma', 'chu']}, cot)
    kt('Không bảng nào có số dòng tăng dần', all('WITHOUT ROWID' in r[0] for r in doc(m, 'hoi-tham.tam', "SELECT sql FROM sqlite_master WHERE type='table'")))
    ma = [r[0] for r in doc(m, 'hoi-tham.tam', 'SELECT ma FROM gop')]
    kt('Khóa góp ý là chuỗi ngẫu nhiên', all(re.fullmatch('[0-9a-f]{16}', i) for i in ma) and len(set(ma)) == 5)
    kt('Điểm chỉ còn là số đếm cộng dồn, đúng số', sorted(doc(m, 'hoi-tham.tam', 'SELECT cau,diem,so FROM dem')) == [(0, 1, 1), (0, 2, 3), (0, 5, 1), (1, 1, 1), (1, 3, 3), (1, 5, 1), (2, 1, 1), (2, 4, 3), (2, 5, 1)])
    kt('Góp ý chỉ nằm ở tệp tạm', all(co_chu(m, chu_ky(t, 1)) == [os.path.join('trung-tam', 'hoi-tham.tam')] for t in ('a', 'b', 'c', 'hr', 'tn')))
    kt('Tệp tạm không để lại WAL, tệp phụ', [t for t in cac_tep(m) if 'hoi-tham' in t] == [os.path.join('trung-tam', 'hoi-tham.tam')])
    kt('crm.db vẫn không đổi dòng nào', bang(m) == truoc)
    kt('Gửi lần hai bị chặn khi đã ghi lô', gui('b')[0] == 409)
    lan = lambda diem: ng['la'].goi('POST', T + '/gui', {'diem': diem, 'gop_y': chu_ky('la', 1)}, {'X-Lan': 'kiemlan12345'})[0]  # noqa: E731 - mã lượt như trình duyệt gửi
    kt('Bộ nhớ chống ghi trùng không giữ dấu nội dung phiếu: cùng mã lượt, điểm khác vẫn là lượt cũ', [lan([4, 4, 4]), lan([1, 1, 1])] == [200, 200])
    kt('Người thứ sáu chờ lô sau, không ghi lẻ một mình', dem_tam(m)[0] == 5 and co_chu(m, chu_ky('la', 1)) == [])

    # ---------- Nhật ký, số đo, Sổ lỗi ----------
    gd.get(T + '/ds')
    chu.get('/tt/api/suc-khoe/cai-tien')  # màn này ghi ngay số đo tốc độ đang nằm trong bộ nhớ ra tệp
    do = doc(m, 'suc-khoe.db', "SELECT duong,lan,hong,gio FROM duong WHERE duong LIKE '%hoi-tham%'")
    kt('Số đo tốc độ có ghi các đường khác của phần này', any(r[0].endswith('/hoi-tham/ds') for r in do), do)
    kt('Số lượt xem phiếu không được đếm, để không trừ ra được số người gửi theo giờ', not any(r[0].endswith('/hoi-tham') for r in do), do)
    kt('Lượt gửi thành công không vào số đo: chỉ còn lượt bị từ chối vì gửi lại, không kèm tên', sum(r[1] for r in do if r[0].endswith('/gui')) == 2, do)
    kt('Không tài khoản nào bị ghi kèm đường gửi phiếu', doc(m, 'suc-khoe.db', "SELECT * FROM tu_choi WHERE duong LIKE '%hoi-tham/gui%'") == [])
    a.post('/tt/api/su-co', {'ma': 'tt', 'loai': 'Chậm', 'loi': 'Quá thời gian chờ', 'dau': [], 'duong': T + '/gui', 'lan': 1, 'man': 'trang-toi'})
    a.post('/tt/api/su-co', {'ma': 'tt', 'loai': 'Chậm', 'loi': 'Quá thời gian chờ', 'dau': [], 'duong': '/tt/api/viec/toi', 'lan': 1, 'man': 'trang-toi'})
    so = cho(lambda: doc(m, 'so-loi.db', 'SELECT * FROM su_co'))
    kt('Sổ lỗi ghi đường khác nhưng không ghi đường hỏi thăm', len(so) == 1 and 'hoi-tham' not in str(so), so)
    with open(os.path.join(GOC, 'loi', 'web', 'js', 'theo-doi.js'), encoding='utf-8') as f:
        tu_gui = re.search(r'TU_GUI = /(.+?)/, cu', f.read())[1]
    kt('Thống kê sử dụng không đếm lượt gửi phiếu là một lần lưu', re.search(tu_gui, T + '/gui') and not re.search(tu_gui, '/tt/api/viec/luu'))
    kt('Nhật ký chỉ có việc của lãnh đạo', {r[0] for r in doc(m, 'crm.db', "SELECT tai_khoan_id FROM nhat_ky WHERE viec LIKE '%ỏi thăm%' OR chi_tiet LIKE '%ỏi thăm%'")} == {MA['chu'], MA['gd']})
    kt('Bản sao lưu không lấy tệp tạm', not any(fnmatch.fnmatch('hoi-tham.tam', k) for k in ('*.db', 'crm.db', 'nhan-su.db', 'crm-*')) and re.search(r"BO = .*tam\)\$", open(os.path.join(GOC, 'ban-cat', 'khach', 'goi_du_lieu.py'), encoding='utf-8').read()) if os.path.isdir(os.path.join(GOC, 'ban-cat', 'khach')) else True)

    # ---------- Đóng đợt ----------
    m.gio('2026-12-28T23:00:00')
    kt('Ngày cuối vẫn chưa đóng', gd.get(T)[1]['dot'] is not None and gd.get(T + '/ds')[1]['ds'] == [])
    m.gio('2026-12-29T08:30:00')
    s, r = a.get(T)
    c = r['cuoi']
    kt('Hết hạn thì tự đóng, có kết quả gồm cả phiếu lẻ cuối', r['dot'] is None and c['so'] == 6 and c['tb'] == [2.7, 3.2, 3.7], r)
    kt('Kết quả công khai không kèm góp ý hay tên', set(c) == {'id', 'thang', 'den', 'so', 'tb', 'viec', 'viec_ngay', 'han'} and a.get(T + '/gop-y?dot=1')[0] == 403)
    kt('Danh sách kết quả nói đúng ai được đọc góp ý', [ng[t].get(T + '/ds')[1]['ql'] for t in ('a', 'hr', 'gd', 'chu')] == [False, False, True, True])
    s, g = gd.get(T + '/gop-y?dot=1')
    kt('Lãnh đạo đọc đủ góp ý', s == 200 and g['tong'] == 6 and sorted(g['ds']) == sorted(chu_ky(t, 1) for t in VAI), g)
    kt('Đóng xong: danh sách người đã gửi, số đếm, góp ý trong tệp tạm đều hết, kể cả byte thô', dem_tam(m) == [0, 0, 0] and all(os.path.join('trung-tam', 'hoi-tham.tam') not in co_chu(m, chu_ky(t, 1)) for t in VAI))
    dot = doc(m, 'crm.db', 'SELECT * FROM hoi_tham_dot')
    kt('crm.db chỉ giữ một dòng cho cả đợt', len(dot) == 1 and [r[1] for r in doc(m, 'crm.db', 'PRAGMA table_info(hoi_tham_dot)')] == ['id', 'thang', 'mo', 'den', 'dong', 'so', 'tb', 'gop', 'viec', 'viec_ngay'])
    kt('Không bảng nào khác có góp ý', [t for t, d in bang(m).items() if 'GOPY' in str(d)] == ['hoi_tham_dot'])
    tin = cho(lambda: doc(m, 'crm.db', "SELECT tai_khoan_id,tieu,nd FROM tb_tin WHERE loai='hoi_tham'"))
    kt('Chỉ lãnh đạo được báo có kết quả, tin không nói ai trả lời', {r[0] for r in tin} == {MA['chu'], MA['gd']} and 'Người' not in str(tin), tin)

    # ---------- Một việc sẽ đổi ----------
    m.gio('2027-01-04T09:00:00')
    kt('Chưa đăng việc thì không mở được đợt sau', gd.post(T + '/mo')[0] == 400 and 'đăng một việc' in gd.get(T)[1]['chua_mo'])
    time.sleep(2.5)
    nhac = lambda: doc(m, 'crm.db', "SELECT tai_khoan_id FROM tb_tin WHERE khoa LIKE 'hoi-tham-han:%'")  # noqa: E731
    kt('Còn hạn thì chưa nhắc', nhac() == [])
    m.gio('2027-01-05T09:00:00')
    kt('Quá 7 ngày thì nhắc lãnh đạo', {r[0] for r in cho(nhac)} == {MA['chu'], MA['gd']}, nhac())
    time.sleep(2.5)
    kt('Mỗi ngày nhắc một lần', len(nhac()) == 2, nhac())
    kt('Việc quá ngắn, đợt không có thật: từ chối', [gd.post(T + '/viec', b)[0] for b in ({'dot': 1, 'viec': 'ngắn'}, {'dot': 99, 'viec': 'x' * 20}, {'dot': 'x', 'viec': 'x' * 20})] == [400] * 3)
    kt('Đăng được, đăng lần hai thì không', [gd.post(T + '/viec', {'dot': 1, 'viec': 'Đơn gấp có một người trực tới 18 giờ'})[0], chu.post(T + '/viec', {'dot': 1, 'viec': 'Đổi sang câu khác'})[0]] == [200, 400])
    kt('Mọi người thấy việc sẽ đổi', a.get(T)[1]['cuoi']['viec'].startswith('Đơn gấp') and a.get(T + '/ds')[1]['ds'][0]['viec'].startswith('Đơn gấp'))

    # ---------- Đợt hai: mở lại máy chủ giữa chừng, chỉ có bốn người ----------
    kt('Đăng rồi thì mở được đợt mới', gd.post(T + '/mo')[0] == 200)
    for t in ('a', 'b', 'c', 'hr'):
        kt(f'Đợt mới {t} gửi được', gui(t, dot=2)[0] == 200)
    mo_lai(m)
    kt('Mở lại máy chủ: phiếu chờ mất hẳn, không sót ở tệp nào', dem_tam(m) == [0, 0, 0] and not any(co_chu(m, chu_ky(t, 2)) for t in VAI))
    kt('Người mất phiếu thấy lại lời mời và gửi lại được', a.get(T)[1]['dot']['da'] is False and [gui(t, dot=3)[0] for t in ('a', 'b', 'c', 'hr')] == [200] * 4)
    m.gio('2027-01-13T09:00:00')
    s, r = gd.get(T)
    kt('Bốn người trả lời: không số người, không điểm', r['cuoi']['so'] == 0 and r['cuoi']['tb'] == [] and r['cuoi']['han'] == '', r)
    kt('Bốn người trả lời: không góp ý cho ai, kể cả Chủ hệ thống', [gd.get(T + '/gop-y?dot=2')[0], chu.get(T + '/gop-y?dot=2')[0]] == [404, 404])
    kt('Bốn phiếu bị bỏ hẳn, không sót ở tệp nào', dem_tam(m) == [0, 0, 0] and not any(co_chu(m, chu_ky(t, 3)) for t in VAI))
    kt('Mỗi tháng một đợt', gd.post(T + '/mo')[0] == 400 and 'Tháng này' in gd.get(T)[1]['chua_mo'])
    m.gio('2027-02-01T09:00:00')
    kt('Đợt không đủ người không đòi đăng việc', gd.post(T + '/mo')[0] == 200)

    # ---------- Ít nhân viên, tắt đi ----------
    m.gio('2027-03-01T09:00:00')
    gd.get(T)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    c.execute('UPDATE tai_khoan SET hoat_dong=0 WHERE id IN(?,?)', (MA['c'], MA['la']))
    c.commit()
    c.close()
    kt('Dưới năm nhân viên thì không cho mở', gd.post(T + '/mo')[0] == 400 and 'ít nhất 5' in gd.get(T)[1]['chua_mo'])
    chu.post(T + '/bat', {'bat': False})
    kt('Tắt đi thì mọi người lại chỉ biết là tắt', a.get(T)[1] == {'bat': False} and a.get(T + '/ds')[1]['ds'] == [])
