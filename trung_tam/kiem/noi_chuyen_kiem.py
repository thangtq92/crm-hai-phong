"""Kiểm Nói chuyện riêng: lịch, phần soạn sẵn, và trên hết là không ai ngoài hai người trong buổi đọc được ghi chú, lời hứa, qua bất cứ đường nào của phần mềm.
Cách soát lộ: gài DAU vào ghi chú và lời hứa, rồi gọi MỌI đường GET của Trung tâm bằng từng người ngoài cuộc, và dò DAU trong MỌI tệp máy chủ ghi ra trừ noi-rieng.db.
Chạy: python -X utf8 -B trung_tam/kiem/noi_chuyen_kiem.py"""
import glob
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time

os.environ['HP_TB_NHIP'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

U, DAU, DAU2 = '/tt/api/noi-chuyen', 'KINQZXGHI', 'KINQZXHUA'
ID = {'chu': 1, 'hr': 2, 'gd': 3, 'tn': 4, 'a': 5, 'b': 6, 'c': 7, 'la': 8}


def lo(v):
    """Có chữ gài trong v không."""
    b = v if isinstance(v, bytes) else json.dumps(v, ensure_ascii=False).encode()
    return DAU.encode() in b or DAU2.encode() in b


def cac_duong():
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"import sys,json;sys.path.insert(0,{GOC!r})\nfrom trung_tam import may_chu,nen,trao_doi\nprint(json.dumps([d for k,d in nen.ROUTES if k=='GET' and d!=trao_doi.DUONG]))"], capture_output=True, text=True, check=True)
    return json.loads(r.stdout.splitlines()[-1])


with May(8751) as m:
    kt, ng = m.kt, {k: m.nguoi(k) for k in ID}
    chu, hr, gd, tn, a, b, c, la = ng.values()
    ngoai = {k: ng[k] for k in ('chu', 'hr', 'gd', 'b', 'c', 'la')}
    cs = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    kin = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'noi-rieng.db'), timeout=10, isolation_level=None)
    buoi = lambda n, ma: n.get(f'{U}/buoi?ma={ma}')  # noqa: E731
    tin = lambda n: [t for t in n.get('/tt/api/tb?moi=100')[1]['ds'] if t['loai'] == 'noi_chuyen']  # noqa: E731

    # ---------- Hẹn ----------
    kt('màn theo người', ['noi-chuyen' in n.get('/tt/api/toi')[1]['user']['quyen'] for n in ng.values()] == [True] * 7 + [False])
    d = tn.get(U)[1]
    kt('quản lý thấy đúng người trực tiếp, và quản lý của mình', d['tong'] == 2 and [i['nguoi']['id'] for i in d['ds']] == [5, 6] and d['ql']['nguoi']['id'] == 3, d)
    kt('nhân viên chỉ thấy quản lý của mình', (lambda d: d['tong'] == 0 and d['ql']['nguoi']['id'] == 4 and not d['chu'])(a.get(U)[1]))
    kt('không hồ sơ thì trống', (lambda d: d['tong'] == 0 and d['ql'] is None)(la.get(U)[1]))
    h = {'nv': 5, 'ngay': '2026-12-22', 'gio': '10:00'}
    kt('chỉ quản lý trực tiếp hẹn được, Chủ và cấp trên nữa cũng không', [ng[k].post(U + '/hen', h)[0] for k in ('chu', 'hr', 'gd', 'a', 'b', 'la')] == [403] * 6)
    kt('ngày, giờ, người sai', [tn.post(U + '/hen', h | s)[0] for s in ({'ngay': '2026-12-21'}, {'ngay': '2027-06-01'}, {'gio': '25:00'}, {'nv': 'x'}, {'nv': 4})] == [400, 400, 400, 400, 403])
    ma = tn.post(U + '/hen', h)[1]['ma']
    kt('mã buổi không đoán được', bool(re.fullmatch('[0-9a-f]{16}', ma)))
    kt('mỗi cặp một buổi đang hẹn', tn.post(U + '/hen', h)[0] == 409)
    kt('người kia có chuông', any('lịch nói chuyện riêng' in t['tieu'] for t in tin(a)), tin(a))
    kt('nhân viên dời được', a.post(U + '/hen', {'ma': ma, 'ngay': '2026-12-22', 'gio': '10:30'})[0] == 200 and buoi(tn, ma)[1]['gio'] == '10:30')

    # ---------- Soạn sẵn khi chưa có bảng của lời khen, chỗ vướng ----------
    co = {r[0] for r in cs.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    s = buoi(tn, ma)[1]['soan']
    kt('chưa có phần của luồng khác thì None, màn vẫn mở', all((s[k] is None) == (t not in co) for k, t in (('khen', 'loi_khen'), ('vuong', 'viec_ngay_vuong'))), s)
    if 'loi_khen' not in co:
        cs.execute('CREATE TABLE loi_khen(id INTEGER PRIMARY KEY,boi INTEGER,ai INTEGER,loai TEXT,ma INTEGER,gia_tri TEXT,cau TEXT,luc TEXT)')
    if 'viec_ngay_vuong' not in co:
        cs.execute('CREATE TABLE viec_ngay_vuong(id INTEGER PRIMARY KEY,ai INTEGER,ngay TEXT,nd TEXT,viec_id INTEGER,phieu_id INTEGER,go INTEGER,truong INTEGER,luc TEXT,han TEXT)')
    viec = lambda ten, ai, tt, xong: cs.execute("INSERT INTO giao_viec(ten,giao,ai,han,tt,tao,xong_luc) VALUES(?,4,?,'2026-12-25',?,'2026-12-01',?)", (ten, ai, tt, xong)).lastrowid  # noqa: E731
    viec('Gọi lại 20 khách', 5, 3, '2026-12-20T10:00:00'), viec('Việc quá cũ', 5, 3, '2026-11-01T10:00:00'), viec('Còn đang làm', 5, 1, ''), viec('Việc của b', 6, 3, '2026-12-20T10:00:00')
    p = viec('Gỡ vướng: thiếu mẫu', 4, 0, '')
    cs.execute("INSERT INTO viec_ngay_vuong(ai,ngay,nd,phieu_id,go,luc,han) VALUES(5,'2026-12-20','Thiếu mẫu cho khách xem',?,4,'2026-12-20T17:00:00','2026-12-21T17:00:00')", (p,))
    cs.execute("INSERT INTO loi_khen(boi,ai,loai,ma,gia_tri,cau,luc) VALUES(6,5,'phieu',1,'Tận tâm','Giúp mình đóng hàng tối thứ sáu','2026-12-19T09:00:00')")
    s = buoi(tn, ma)[1]['soan']
    kt('soạn đúng việc xong từ hai tuần qua của đúng người', [v['ten'] for v in s['viec']] == ['Gọi lại 20 khách'] and s['so_viec'] == 1, s)
    kt('có chỗ vướng, lời khen khi đã có bảng', s['vuong'][0]['nd'] == 'Thiếu mẫu cho khách xem' and not s['vuong'][0]['go'] and s['khen'][0]['cau'].startswith('Giúp mình'), s)
    kt('nhân viên thấy cùng phần soạn', buoi(a, ma)[1]['soan'] == s)

    # ---------- Ghi chú ----------
    g = {'ma': ma, 'nd': f'Chuyện nhà {DAU}', 'ban': 0, 'hua': [{'ai': 5, 'nd': f'Học kịch bản {DAU2}'}, {'ai': 4, 'nd': f'Xin thêm mẫu {DAU2}'}]}
    r = tn.goi('POST', U + '/ghi', g, {'X-Lan': 'lan-ghi-thu-01'})
    kt('lưu được, câu trả lời không kèm chữ', r == (200, {'ban': 1}), r)
    d = buoi(a, ma)[1]
    kt('hai người cùng đọc được', DAU in d['nd'] and len(d['hua']) == 2 and DAU in buoi(tn, ma)[1]['nd'])
    kt('người lưu sau không đè người lưu trước', a.post(U + '/ghi', g | {'nd': 'đè'})[0] == 409 and DAU in buoi(a, ma)[1]['nd'])
    kt('dữ liệu sai bị từ chối, câu báo không nhắc lại chữ', all(k == 400 and not lo(v) for k, v in (tn.post(U + '/ghi', g | s) for s in ({'nd': DAU * 900}, {'nd': 5}, {'hua': 'x'}, {'hua': [{'ai': 7, 'nd': DAU}]}, {'ban': 'x'}, {'hua': [{'ai': 5, 'nd': DAU}] * 11}))))
    kt('chữ có nửa ký tự lẻ vẫn lưu', a.post(U + '/ghi', g | {'nd': f'{DAU} \ud83d xong', 'ban': 1, 'hua': [i | {'nd': i['nd'] + ' '} for i in d['hua']]})[0] == 200)
    ids = [i['id'] for i in d['hua']]
    kt('điều hứa giữ mã khi sửa', [i['id'] for i in buoi(tn, ma)[1]['hua']] == ids)

    # ---------- Người ngoài, kể cả Chủ hệ thống, gọi thẳng API ----------
    for k, n in ngoai.items():
        kq = [buoi(n, ma), n.post(U + '/ghi', g | {'ban': 2, 'nd': 'chen'}), n.post(U + '/hua', {'id': ids[0], 'xong': True}), n.post(U + '/xong', {'ma': ma}), n.post(U + '/hen', {'ma': ma, 'ngay': '2026-12-23', 'gio': '09:00'}), n.post(U + '/mo-khoa', {'ma': ma})]
        kt(k + ' không đọc, không ghi, không bấm được gì', [i[0] for i in kq] == [404] * 6 and not lo(kq), kq)
        kt(k + ' nhận cùng câu với mã bịa', kq[0] == buoi(n, 'f' * 16), kq[0])
    kt('chưa đăng nhập thì 401', type(a)(m.cong).get(f'{U}/buoi?ma={ma}')[0] == 401)
    so = chu.get(U + '/so')
    kt('Chủ chỉ thấy có hay chưa', so[1]['tong'] == 6 and all(set(i) == {'ten', 'phong', 'ten_ql', 'gan', 'co'} for i in so[1]['ds']) and not any(i['co'] for i in so[1]['ds']), so)
    kt('bảng cả công ty chỉ Chủ mở được', [ng[k].get(U + '/so')[0] for k in ('hr', 'gd', 'tn', 'a')] == [403] * 4)

    # ---------- Xong, hẹn tiếp ----------
    kt('buổi sau phải từ ngày mai', tn.post(U + '/xong', {'ma': ma, 'ngay': '2026-12-22', 'gio': '10:00'})[0] == 400)
    kt('gợi ý hai tuần sau', buoi(tn, ma)[1]['ke'] == '2027-01-05', buoi(tn, ma)[1]['ke'])
    ma2 = tn.post(U + '/xong', {'ma': ma, 'ngay': '2027-01-05', 'gio': '10:00'})[1]['ma']
    kt('bấm lần hai thì báo đã xong', a.post(U + '/xong', {'ma': ma})[0] == 409)
    kt('Chủ thấy đã nói chuyện', [i for i in chu.get(U + '/so')[1]['ds'] if i['ten'] == 'Người a'] == [{'ten': 'Người a', 'phong': 'Sale', 'ten_ql': 'Người tn', 'gan': '2026-12-22', 'co': True}])
    d = buoi(a, ma2)[1]
    kt('buổi sau nhắc điều đã hứa lần trước', [i['id'] for i in d['truoc']] == ids[::-1] and d['nd'] == '', d)
    kt('đánh dấu đã làm', a.post(U + '/hua', {'id': ids[0], 'xong': True})[0] == 200 and [i['xong'] for i in buoi(tn, ma2)[1]['truoc']] == [False, True])
    kt('danh sách buổi cũ chỉ của hai người', [n.get(U + '/cu')[1]['tong'] for n in (tn, a, chu, hr, gd, b)] == [1, 1, 0, 0, 0, 0] and not lo(tn.get(U + '/cu')))

    # ---------- Nhắc: không kèm chữ của ghi chú ----------
    tn.post(U + '/ghi', {'ma': ma2, 'nd': DAU, 'ban': 0, 'hua': []})
    m.gio('2027-01-05T08:10:00')
    for _ in range(150):  # máy kiểm bận thì vòng nhắc tới chậm; hai người được báo lần lượt nên phải chờ đủ cả hai
        if all(any('10:00 hôm nay nói chuyện riêng' in t['tieu'] for t in tin(n)) for n in (tn, a)):
            break
        time.sleep(.2)
    kt('sáng ngày hẹn cả hai được nhắc', all(any('10:00 hôm nay nói chuyện riêng' in t['tieu'] for t in tin(n)) for n in (tn, a)), tin(a))
    m.gio('2027-01-06T08:10:00')
    for _ in range(60):
        if any('chưa?' in t['tieu'] for t in tin(tn)):
            break
        time.sleep(.2)
    time.sleep(2.5)
    kt('qua lịch thì hỏi quản lý đúng một lần', sum('chưa?' in t['tieu'] for t in tin(tn)) == 1 and not any('chưa?' in t['tieu'] for t in tin(a)))
    kt('không ai ngoài hai người có chuông này', not any(tin(n) for n in ngoai.values()))

    # ---------- Đổi quản lý ----------
    nsu = m.db()
    nsu.execute('UPDATE nhan_vien SET quan_ly_id=? WHERE id=?', (m.nv['chu'], m.nv['a']))
    nsu.commit()
    d = chu.get(U)[1]
    kt('quản lý mới (là Chủ) thấy người, không thấy buổi cũ', [(i['nguoi']['id'], i['gan'], i['hen']) for i in d['ds'] if i['nguoi']['id'] == 5] == [(5, '', None)] and chu.get(U + '/cu')[1]['tong'] == 0, d)
    kt('quản lý mới vẫn không mở được ghi chú cũ', [buoi(chu, i)[0] for i in (ma, ma2)] == [404, 404])
    ma3 = chu.post(U + '/hen', {'nv': 5, 'ngay': '2027-01-08', 'gio': '09:00'})[1]['ma']
    d = buoi(chu, ma3)[1]
    kt('buổi đầu với quản lý mới: không có lời hứa cũ', d['truoc'] == [] and d['nd'] == '' and not lo(d), d)
    kt('điều hứa cũ không kéo sang buổi mới được', chu.post(U + '/ghi', {'ma': ma3, 'nd': '', 'ban': 0, 'hua': [{'id': ids[0], 'ai': 5, 'nd': 'x'}]})[0] == 409 and chu.post(U + '/hua', {'id': ids[1], 'xong': True})[0] == 404)
    d = buoi(tn, ma2)[1]
    kt('quản lý cũ đọc phần của mình, không còn phần soạn sẵn, không bấm tiếp được', DAU in d['nd'] and d['soan'] is None and tn.post(U + '/xong', {'ma': ma2})[0] == 409, d)
    kt('buổi cũ vẫn mở được cho hai người cũ', DAU in buoi(tn, ma)[1]['nd'] and DAU in buoi(a, ma)[1]['nd'])
    nsu.execute('UPDATE nhan_vien SET quan_ly_id=? WHERE id=?', (m.nv['tn'], m.nv['a']))
    nsu.commit()
    cs.execute('UPDATE nc_cuoc SET ql=1 WHERE ma=?', (ma,))
    kt('sửa tay người trong lịch thì ghi chú vẫn không ra', (lambda d: d['nd'] == '' and d['hua'] == [])(buoi(chu, ma)[1]))
    cs.execute('UPDATE nc_cuoc SET ql=4 WHERE ma=?', (ma,))

    # ---------- Vào thay người khác bằng cách đặt lại mật khẩu ----------
    mk = 'moi-' + m.mk
    kt('Chủ đặt lại mật khẩu của a', chu.post('/tt/api/nhan-su/mk', {'id': 5, 'mat_khau': mk})[0] == 200)
    gia = type(a)(m.cong)
    kt('vào được bằng mật khẩu mới', gia.post('/tt/api/vao', {'ten_dang_nhap': 'a', 'mat_khau': mk})[0] == 200)
    d = [buoi(gia, i)[1] for i in (ma, ma2)]
    kt('nhưng ghi chú, lời hứa cũ khóa lại', all(i['khoa'] == 'minh' and i['nd'] is None and i['hua'] is None and i['truoc'] is None for i in d) and not lo(d), d)
    kt('không ghi, không đánh dấu, không tự mở', [gia.post(U + '/ghi', g | {'ban': 2})[0], gia.post(U + '/hua', {'id': ids[1], 'xong': True})[0], gia.post(U + '/mo-khoa', {'ma': ma})[0]] == [409, 404, 409])
    kt('người kia vẫn đọc được và thấy lời nhắc', (lambda d: d['khoa'] == 'kia' and DAU in d['nd'])(buoi(tn, ma)[1]))
    chu.post('/tt/api/nhan-su/mk', {'id': 4, 'mat_khau': mk})
    gia2 = type(a)(m.cong)
    gia2.post('/tt/api/vao', {'ten_dang_nhap': 'tn', 'mat_khau': mk})
    kt('đặt lại cả hai thì không ai mở được cho ai', [n.post(U + '/mo-khoa', {'ma': ma})[0] for n in (gia, gia2)] == [409, 409] and not lo([buoi(gia, ma), buoi(gia2, ma)]))
    cs.execute('DELETE FROM nc_khoa WHERE tk=4')
    kt('người kia xác nhận thì mở lại', gia2.post(U + '/mo-khoa', {'ma': ma})[0] == 200 and DAU in buoi(gia, ma)[1]['nd'])
    kt('tự đổi mật khẩu thì không khóa', gia.post('/tt/api/doi-mk', {'cu': mk, 'moi': mk + 'x'})[0] == 200 and DAU in buoi(gia, ma)[1]['nd'])

    # ---------- Mọi đường GET của Trung tâm, bằng từng người ngoài cuộc ----------
    ds, hong = cac_duong(), []
    tham = f'?ma={ma}&id=5&nguoi=5&ai=5&nv=5&tk=5&q={DAU[:5]}&tim=KINQ&tu=2026-12-01&den=2027-01-31&thang=2026-12&viec=1&ngay=2026-12-22&trang=1&moi=100'
    for k in ('chu', 'hr', 'gd', 'b'):
        for d in ds:
            for t in ('', tham):
                if lo(ng[k].get(d + t)[1]):
                    hong.append((k, d))
    kt('không đường nào trả ghi chú (%d đường: tìm kiếm chat, nhật ký, sổ lỗi, thống kê, sức khỏe, trợ lý, xuất tệp, thông báo...)' % len(ds), len(ds) > 100 and not hong, hong)
    kt('các đường quan trọng có trong lượt soát', {'/tt/api/' + i for i in ('tc/tim', 'nhat-ky', 'so-loi', 'so-loi/tu-xa', 'dung/tong', 'dung/excel', 'tro-ly/hoi', 'tb', 'suc-khoe', 'sao-luu', 'noi-chuyen/buoi')} <= set(ds), ds)

    # ---------- Mọi tệp máy chủ ghi ra ----------
    time.sleep(1)
    thay, dem = [], 0
    for goc, _, tep in os.walk(m.tam):
        for f in tep:
            with open(os.path.join(goc, f), 'rb') as h_:
                nd = h_.read()
            dem += 1
            if lo(nd):
                thay.append(f)
    kt('phép dò tệp bắt được chỗ có thật', any(f.startswith('noi-rieng.db') for f in thay), thay)
    kt(f'ngoài noi-rieng.db không tệp nào có chữ của ghi chú ({dem} tệp: dữ liệu, thông báo, nhật ký, sổ lỗi, thống kê, loi.log, sao lưu)', all(re.fullmatch(r'noi-rieng\.db(-wal|-shm)?', f) for f in thay) and dem > 5, thay)
    kt('nhật ký thao tác không nhắc tới buổi nào', not cs.execute("SELECT 1 FROM nhat_ky WHERE viec LIKE '%nói chuyện%' OR chi_tiet LIKE '%nói chuyện%'").fetchone())

    # ---------- Ba nơi gói bản sao ----------
    moi = {**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an')}
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f'import sys;sys.path.insert(0,{GOC!r})\nfrom trung_tam import kho_sao\nkho_sao.goi_du_lieu({t!r})'], env=moi, check=True)
        with open(t + '/a.tgz', 'rb') as f:
            goi = {'Google Drive': f.read()}
        goi['khách thuê'] = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'khach', 'goi_du_lieu.py'), 'sao', m.tam], stdout=subprocess.PIPE, check=True).stdout
        for ten, nd in goi.items():
            with tarfile.open(fileobj=io.BytesIO(nd)) as q:
                trong = {i.name: q.extractfile(i).read() for i in q if i.isfile()}
            kt(f'gói {ten} có crm.db, không có ghi chú', any('trung-tam' in i and i.endswith('.db') for i in trong) and not any('noi-rieng' in i or lo(v) for i, v in trong.items()), list(trong))
        with open(os.path.join(GOC, 'ban-cat', 'sao-luu', 'sao-luu-crm'), encoding='utf-8') as f:
            ma_py = re.search(r"<<'PY'\n(.*?)\nPY\n", f.read(), re.S)[1]
        os.mkdir(t + '/may')
        subprocess.run([sys.executable, '-I', '-', m.tam, t + '/may'], input=ma_py.encode(), check=True)
        tep = glob.glob(t + '/may/*')
        kt('gói hằng đêm trên máy chủ không có ghi chú', any('trung-tam' in f for f in tep) and not any('noi-rieng' in f or lo(open(f, 'rb').read()) for f in tep), tep)

    # ---------- Không đường nào khác trong mã chạm tới kho ghi chú, kể cả chỗ gọi AI ----------
    ai = set()
    for f in [*glob.glob(os.path.join(GOC, 'trung_tam', '*.py')), *glob.glob(os.path.join(GOC, 'loi', '**', '*.py'), recursive=True), *glob.glob(os.path.join(GOC, 'du_an', '**', '*.py'), recursive=True)]:
        with open(f, encoding='utf-8-sig') as h_:
            if re.search(r'noi_rieng|noi-rieng', h_.read()):
                ai.add(os.path.basename(f))
    kt('chỉ ba tệp biết tới kho ghi chú', ai == {'noi_rieng.py', 'noi_chuyen.py', 'tai_khoan.py'}, ai)
    with open(os.path.join(GOC, 'trung_tam', 'noi_rieng.py'), encoding='utf-8') as f:
        nd = f.read()
    kt('kho ghi chú không ghi vết, không gửi đi đâu', not re.search(r'logging|print\(|nhat_ky\(|urllib|requests|socket|thong_bao\.', nd))

    # ---------- Lời hứa trên màn, và lưu hai lần liền ----------
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'noi-chuyen.js'), encoding='utf-8') as f:
        js = f.read()
    with open(os.path.join(GOC, 'huong-dan', 'bai', 'chung', 'noi-chuyen-rieng.md'), encoding='utf-8') as f:
        bai = f.read()
    kt('không nói chữ nằm ở máy chủ của công ty: công ty thuê phần mềm thì máy chủ là của đơn vị cung cấp', all('máy chủ của công ty' not in i and 'người quản lý máy chủ' in i for i in (js, bai)))
    kt('mật khẩu vừa đặt lại thì người đặt còn biết: màn nhắc tự đổi trước khi mở lại', js.count('tự đổi mật khẩu') == 3)
    kt('lưu xong thì màn giữ số bản mới, lưu tiếp không bị báo oan là người kia vừa lưu', re.search(r"D\.ban = \(await api\.post\(U \+ '/ghi'", js))
    kin.close(), cs.close(), nsu.close()
