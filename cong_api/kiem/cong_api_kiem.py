"""Cổng API đối tác, chạy thật cả chuỗi: đối tác -> cổng FastAPI -> Trung tâm -> hai dự án, trên bản chép tạm của CRM đã áp de-xuat-cua-crm.patch. Dữ liệu bịa, không gọi ra ngoài.
Máy không có fastapi thì in BỎ QUA và thoát mã 77, không báo đạt. Chạy: <python có fastapi> -X utf8 -B cong_api/kiem/cong_api_kiem.py"""
import hashlib
import hmac
import http.client
import importlib.util
import json
import os
import re
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if thieu := [x for x in ('fastapi', 'uvicorn') if not importlib.util.find_spec(x)]:
    print(f"BỎ QUA cong_api_kiem: máy thiếu {', '.join(thieu)}, CHƯA KIỂM gì. Cài: pip install -r cong_api/requirements.txt")
    sys.exit(77)

TAM = tempfile.mkdtemp(prefix='cong-api-kiem-')
CRM, VA = os.path.join(TAM, 'crm'), os.path.join(GOC, 'cong_api', 'de-xuat-cua-crm.patch')
A, B = 'thezela', 'an-cung'
bo = shutil.ignore_patterns('__pycache__', 'lich-su')
for x in ('loi', 'trung_tam', *(f'du_an/{x}' for x in (A, B, '_mau'))):
    shutil.copytree(os.path.join(GOC, x), os.path.join(CRM, x), ignore=bo)
shutil.copy(os.path.join(GOC, 'chay.py'), CRM)
shutil.copy(os.path.join(GOC, '.gitignore'), CRM)
if not os.path.exists(os.path.join(CRM, 'trung_tam', 'cua_cong_api.py')):  # bản vá đã được duyệt, gộp vào kho thì thôi áp
    r = subprocess.run(['git', 'apply', VA], cwd=CRM, env={**os.environ, 'GIT_CEILING_DIRECTORIES': TAM}, capture_output=True, text=True)
    if r.returncode:
        print('HỎNG: bản vá không còn khớp CRM:', r.stderr[:500])
        sys.exit(1)
sys.path.insert(0, os.path.join(CRM, 'trung_tam', 'kiem'))
from ns_chung import May  # noqa: E402

KHOA, GOC_WH = secrets.token_hex(32), secrets.token_hex(32)
os.environ['HP_CONG_API_KHOA'] = KHOA


class MayDuAn(May):
    def gio(self, s):
        for x in (A, B, '_mau'):
            d = os.path.join(self.tam, 'du_an', x)
            if not os.path.isdir(d):
                shutil.copytree(os.path.join(CRM, 'du_an', x), d)
        return super().gio(s)


def cong_trong():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def chay(ds, mt, het=20):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-m', *ds], cwd=GOC, env=mt, capture_output=True, text=True, timeout=het)
    return r.returncode, r.stdout + r.stderr


def goi(cong, method, duong, than=None, dau=None):
    c = http.client.HTTPConnection('127.0.0.1', cong, timeout=30)
    try:
        c.request(method, duong, than, dau or {})
        r = c.getresponse()
        data = r.read()
        try:
            return r.status, json.loads(data), dict(r.getheaders())
        except ValueError:
            return r.status, data, dict(r.getheaders())
    finally:
        c.close()


def mo(mt, log):
    p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', '-m', 'cong_api.chay'], cwd=GOC, env=mt, stdout=log, stderr=log)
    for _ in range(150):
        try:
            if goi(int(mt['HP_CONG_API_PORT']), 'GET', '/v1/song')[0] == 200:
                return p
        except OSError:
            time.sleep(.1)
    p.kill()
    raise SystemExit('HỎNG: cổng không mở được')


def thu(m):
    kt, cong = m.kt, cong_trong()
    chu = m.nguoi('chu')
    for x in (A, B):
        chu.post('/tt/api/du-an/bat', {'ma': x, 'bat': True})
    nen = {k: v for k, v in os.environ.items() if not k.startswith('HP_CONG_API')}
    mt = nen | {'HP_CONG_API': '1', 'HP_CONG_API_KHOA': KHOA, 'HP_CONG_API_WEBHOOK': GOC_WH, 'HP_CONG_API_DU_LIEU': os.path.join(TAM, 'kho'), 'HP_CONG_API_CRM': f'http://127.0.0.1:{m.cong}', 'HP_CONG_API_PORT': str(cong)}
    # ---------- Bật, tắt ----------
    r = chay(['cong_api.chay'], {k: v for k, v in mt.items() if k != 'HP_CONG_API'})
    kt('không có biến bật thì không khởi động', r[0] == 3 and 'TẮT' in r[1] and not os.path.exists(mt['HP_CONG_API_DU_LIEU']), r)
    kt('thiếu khóa nối, hay trỏ CRM ra ngoài máy, thì không khởi động', [chay(['cong_api.chay'], mt | x)[0] for x in ({'HP_CONG_API_KHOA': ''}, {'HP_CONG_API_CRM': 'http://203.0.113.5:80'})] == [2, 2])
    # ---------- Khai đối tác ----------
    ql = lambda *a: chay(['cong_api.quan_ly', *a], mt)  # noqa: E731

    def them(ten, da, *a):
        r = ql('them', '--ten', ten, '--du-an', da, *a)
        assert r[0] == 0, r
        return re.search(r'đối tác ([0-9a-f]{12})', r[1])[1], re.search(r'hpd_\S+', r[1])[0]
    kt('dự án không có thì không khai được đối tác', ql('them', '--ten', 'Lạ', '--du-an', 'khong-co')[0] == 2)
    ia, ka = them('Đại lý A', A)
    ib, kb = them('Đại lý B', B)
    ic, kc = them('Đại lý C', A, '--tran-phut', '3')
    id_, kd = them('Đại lý D', A, '--tran-ngay', '1')
    with open(os.path.join(mt['HP_CONG_API_DU_LIEU'], 'cong-api.db'), 'rb') as f:
        kho = f.read()
    kt('kho không giữ khóa gốc', all(k.encode() not in kho and k.split('_', 2)[2].encode() not in kho for k in (ka, kb)))
    log = open(os.path.join(TAM, 'cong.log'), 'wb')
    p = mo(mt, log)
    try:
        duong_goi(kt, m, cong, mt, ql, chu, them, (ia, ka), (ib, kb), kc, (id_, kd))
    finally:
        p.kill()
        p.wait()
        log.close()
    with open(os.path.join(TAM, 'cong.log'), encoding='utf-8') as f:
        vet = f.read()
    kt('nhật ký chạy không có khóa, số khách, không có lỗi lập trình', not re.search(r'09770|hpd_|Lỗi lập trình|Traceback', vet), vet[-800:])
    c = sqlite3.connect(os.path.join(mt['HP_CONG_API_DU_LIEU'], 'cong-api.db'))
    kt('kho của cổng không có tên, số khách', not re.search(r'09770|Khách Bịa', '\n'.join(c.iterdump())))
    kt('nhật ký ghi việc, đối tác, mã trả lời', {('gui', 201), ('gui', 422), ('xem', 404), ('webhook', 201), ('gui', 401)} <= set(c.execute('SELECT viec,http FROM nhat_ky')))
    c.close()
    # Đổi khóa nối: lượt gửi lại cũ vẫn khớp, không 409
    doi = mt | {'HP_CONG_API_KHOA': secrets.token_hex(32), 'HP_CONG_API_PORT': str(cong_trong())}
    with open(os.devnull, 'wb') as bo_di:
        p = mo(doi, bo_di)
        lai = lambda sdt: goi(int(doi['HP_CONG_API_PORT']), 'POST', '/v1/khach', json.dumps({'ten': 'Khách Bịa', 'sdt': sdt, 'dong_y': True}).encode(), {'Authorization': 'Bearer ' + kb, 'Idempotency-Key': 'don-hang-0001'})[0]  # noqa: E731
        kt('đổi khóa nối xong, gửi lại khách cũ vẫn nhận ra; khác khách thì vẫn 409', [lai('0977000204'), lai('0977000205')] == [200, 409])
        p.kill()
        p.wait()
    thu_docs = mt | {'HP_CONG_API_THU': '1', 'HP_CONG_API_PORT': str(cong_trong())}
    with open(os.devnull, 'wb') as bo_di:
        p = mo(thu_docs, bo_di)
        kt('máy thử bật thì mới có /docs', goi(int(thu_docs['HP_CONG_API_PORT']), 'GET', '/docs')[0] == 200)
        p.kill()
        p.wait()


def duong_goi(kt, m, cong, mt, ql, chu, them, a, b, kc, d):
    (ia, ka), (ib, kb), (_, kd) = a, b, d
    so = iter(range(1, 999))
    ban = lambda da, s, *t: sqlite3.connect(os.path.join(m.tam, da, 'crm.db'), timeout=10).execute(s, t).fetchall()  # noqa: E731
    dem = lambda da, sdt: ban(da, 'SELECT COUNT(*) FROM customers WHERE phone=?', sdt)[0][0]  # noqa: E731
    khach = lambda sdt, **k: {'ten': 'Khách Bịa', 'sdt': sdt, 'dong_y': True, **k}  # noqa: E731

    def gui(khoa, than, lan=None, **dau):
        than = than if isinstance(than, bytes) else json.dumps(than).encode()
        return goi(cong, 'POST', '/v1/khach', than, {'Authorization': 'Bearer ' + khoa, 'Idempotency-Key': lan or f'lan-thu-{next(so):04}', **dau})
    xem = lambda khoa, ma: goi(cong, 'GET', '/v1/khach/' + ma, None, {'Authorization': 'Bearer ' + khoa})  # noqa: E731

    # ---------- Gửi, chống trùng ----------
    r1 = gui(ka, khach('0977000201', nhu_cau='Cần giá', chien_dich='camp'), 'don-hang-0001')
    kt('gửi khách mới: 201, trả mã, không kể gì về CRM', r1[0] == 201 and set(r1[1]) == {'ma', 'trang_thai'} and dem(A, '0977000201') == 1, r1)
    r2 = gui(ka, khach('0977000201', nhu_cau='Cần giá', chien_dich='camp'), 'don-hang-0001')
    kt('gửi lại cùng mã: trả kết quả lần một, vẫn một khách, một dòng ghi chú', r2[0] == 200 and r2[1] == r1[1] and dem(A, '0977000201') == 1 and ban(A, "SELECT COUNT(*) FROM activities WHERE content LIKE '%Đối tác Đại lý A%'") == [(1,)], r2)
    kt('cùng mã, khác khách: 409', gui(ka, khach('0977000202'), 'don-hang-0001')[0] == 409 and dem(A, '0977000202') == 0)
    kq, th = [], [threading.Thread(target=lambda: kq.append(gui(ka, khach('0977000203'), 'cung-luc-0001'))) for _ in range(6)]
    [t.start() for t in th]
    [t.join() for t in th]
    kt('sáu lượt cùng lúc cùng mã: một khách, một mã', {r[0] for r in kq} <= {200, 201} and len({r[1].get('ma') for r in kq}) == 1 and dem(A, '0977000203') == 1 and ban(A, "SELECT COUNT(*) FROM activities a JOIN customers c ON c.id=a.customer_id WHERE c.phone='0977000203' AND a.content LIKE '%Đối tác%'") == [(1,)], kq)
    # ---------- Cách ly dự án ----------
    rb = gui(kb, khach('0977000204'), 'don-hang-0001')
    kt('khóa của dự án nào vào đúng dự án đó, mã chống trùng không lẫn nhau', rb[0] == 201 and (dem(A, '0977000204'), dem(B, '0977000204')) == (0, 1), rb)
    kt('gửi kèm mã dự án khác: từ chối, không ghi vào đâu', all(gui(ka, khach('0977000205', **{t: B}))[0] == 422 for t in ('du_an', 'ma', 'project')) and dem(A, '0977000205') + dem(B, '0977000205') == 0)
    gui(ka, khach('0977000206'), None, **{'X-Du-An': B})
    kt('mã dự án ở tiêu đề không có tác dụng', (dem(A, '0977000206'), dem(B, '0977000206')) == (1, 0))
    kt('đối tác khác không xem được lượt của mình, cùng câu với mã bịa', xem(kb, r1[1]['ma'])[:2] == xem(kb, 'f' * 24)[:2] == (404, {'loi': 'Không có lượt gửi này'}))
    # ---------- Tình trạng ----------
    def ghi(da, cau, *t):
        c = sqlite3.connect(os.path.join(m.tam, da, 'crm.db'), timeout=10)
        with c:
            c.execute(cau, t)
        c.close()

    def mat_ma(r):
        """Câu trả lời bỏ mã lượt và giờ: mã HTTP, mọi tiêu đề, thân. Hai khách khác nhau phải ra đúng một kết quả."""
        return r[0], {k.lower(): v for k, v in r[2].items() if k.lower() != 'date'}, {k: v if k != 'ma' else len(v) for k, v in r[1].items()}

    def do_giay(ham):
        bd = time.monotonic()
        r = ham()
        return r, time.monotonic() - bd
    ghi(A, "INSERT INTO customers(name,phone,created,updated) VALUES('Khách Cũ Bịa','0977000231','2026-01-01T00:00:00','2026-01-01T00:00:00')")
    ghi(A, "INSERT INTO chan_so(phone,created) VALUES('0977000233','2026-01-01')")
    ba = {k: do_giay(lambda sdt=sdt: gui(ka, khach(sdt))) for k, sdt in (('cũ', '0977000231'), ('mới', '0977000232'), ('từ chối', '0977000233'))}
    gui_ra = [mat_ma(r) for r, _ in ba.values()]
    kt('lúc gửi: khách mới, số đã có, số đã từ chối liên hệ trả lời giống hệt nhau', gui_ra[0] == gui_ra[1] == gui_ra[2] and gui_ra[0][0] == 201, gui_ra)
    ma3 = {k: r[1]['ma'] for k, (r, _) in ba.items()}
    don = "INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created) SELECT id,1,1,'a','0','a','COD','','Giao thành công','2999-01-01T00:00:00' FROM customers WHERE phone=?"
    don = don.replace('2999-01-01', time.strftime('%Y-%m-%d', time.localtime(time.time() + 86400)))
    ghi(A, don, '0977000231')  # khách cũ mua tiếp: không phải đơn do đối tác này đưa vào
    ghi(A, "UPDATE customers SET status='Đã liên hệ' WHERE phone='0977000232'")
    xem3 = {k: do_giay(lambda v=v: xem(ka, v)) for k, v in ma3.items()}
    ra = [mat_ma(r) for r, _ in xem3.values()]
    kt('lúc xem: ba loại vẫn giống hệt nhau, kể cả khi khách cũ mua tiếp hay khách mới đã được gọi', ra[0] == ra[1] == ra[2] and ra[0][2] == {'ma': 24, 'trang_thai': 'da_nhan', 'don': None}, ra)
    le = [g % .5 for _, g in (*ba.values(), *xem3.values())]
    kt('chỉ trả lời ở mốc nửa giây, không đo giờ mà đoán được', all(g < .25 for g in le), [g for _, g in (*ba.values(), *xem3.values())])
    kt('số từ chối không vào CRM, lý do nằm ở nội bộ', dem(A, '0977000233') == 0 and '1 số đã từ chối liên hệ' in ql('ds')[1], ql('ds')[1])
    ghi(A, don, '0977000232')
    x = xem(ka, ma3['mới'])
    kt('khách mình đưa vào đã mua: số đơn theo trạng thái, không tên, không tiền', x[:2] == (200, {'ma': ma3['mới'], 'trang_thai': 'da_mua', 'don': {'cho_giao': 0, 'dang_giao': 0, 'thanh_cong': 1, 'huy': 0, 'hoan': 0}}), x)
    kt('không có đường đọc danh sách', [goi(cong, 'GET', p, None, {'Authorization': 'Bearer ' + ka})[0] for p in ('/v1/khach', '/v1/khach/', '/v1/don', '/docs', '/redoc', '/openapi.json')] == [405, 404, 404, 404, 404, 404])
    # ---------- Khóa ----------
    sai = [goi(cong, 'POST', '/v1/khach', json.dumps(khach('0977000207')).encode(), {'Idempotency-Key': 'sai-khoa-01', **h}) for h in ({}, {'Authorization': 'Bearer ' + ka[:-1] + ('A' if ka[-1] != 'A' else 'B')}, {'Authorization': 'Bearer hpd_' + '0' * 12 + '_' + 'x' * 43}, {'Authorization': ka})]
    kt('thiếu khóa, sai khóa: 401 cùng một câu, không ghi khách', {(r[0], r[1]['loi']) for r in sai} == {(401, 'Khóa chưa đúng, đã hết hạn hoặc đã bị thu')} and dem(A, '0977000207') == 0, sai)
    # ---------- Dữ liệu hỏng ----------
    hong = [gui(ka, x) for x in (b'', b'{', b'[]', b'{"ten":"\\ud800x"}', khach('12'), khach('0977000208', ten='x'), khach('0977000208', ten=['a', 'b']), khach('0977000208', dong_y=False), khach('0977000208', dong_y='true'), khach('0977000208', nhu_cau='a\x00b'), khach('0977000208', nhu_cau='x' * 1001))]
    kt('dữ liệu hỏng: 422, câu dễ hiểu, không lộ hệ thống', all(r[0] == 422 and set(r[1]) == {'loi'} and not re.search(r'pydantic|Traceback|type=', r[1]['loi']) for r in hong) and dem(A, '0977000208') == 0, hong)
    kt('thiếu hoặc sai Idempotency-Key: 422', [gui(ka, khach('0977000208'), x)[0] for x in ('ngan', 'x' * 65, 'co dau cach')] == [422] * 3)
    kt('thân quá 10 KB: 413', gui(ka, khach('0977000208', nhu_cau='x' * 11_000))[0] == 413)
    c = http.client.HTTPConnection('127.0.0.1', cong, timeout=20)
    c.request('POST', '/v1/khach', iter([b'x' * 6000] * 3), {'Authorization': 'Bearer ' + ka}, encode_chunked=True)
    kt('gửi từng khúc không khai độ dài cũng bị chặn cỡ', c.getresponse().status == 413)
    c.close()
    # ---------- Webhook ----------
    bi_mat = ql('webhook', ia)[1].strip().splitlines()[-1]

    def wh(sdt, lan, lech=0, bm=bi_mat, dt=ia, sua=None, lan_ky=None):
        than, luc = json.dumps(khach(sdt)).encode(), str(int(time.time()) + lech)
        ky = 'v1=' + hmac.new(bm.encode(), f'{luc}.{lan_ky or lan}.'.encode() + than, hashlib.sha256).hexdigest()
        return goi(cong, 'POST', '/v1/webhook/khach', sua or than, {'X-Doi-Tac': dt, 'X-Thoi-Gian': luc, 'X-Chu-Ky': ky, 'Idempotency-Key': lan})
    kt('webhook đúng chữ ký: nhận, gửi lại không thêm', [wh('0977000211', 'hook-0001')[0], wh('0977000211', 'hook-0001')[0]] == [201, 200] and dem(A, '0977000211') == 1)
    kt('webhook quá hạn, giờ tương lai, sai bí mật, thân bị sửa, đổi mã chống trùng, đối tác chưa bật: 401', [wh('0977000212', 'hook-0002', **x)[0] for x in (
        {'lech': -310}, {'lech': 310}, {'bm': 'sai'}, {'sua': json.dumps(khach('0977000213')).encode()}, {'lan_ky': 'hook-0009'}, {'dt': ib})] == [401] * 6 and dem(A, '0977000212') + dem(A, '0977000213') + dem(B, '0977000212') == 0)
    # ---------- CRM không nhận, dự án tắt ----------
    r = gui(ka, khach('00000000'), 'tu-choi-0001')
    kt('CRM báo số sai: 422, câu dễ hiểu', r[0] == 422 and set(r[1]) == {'loi'}, r)
    kt('sửa xong gửi lại được cùng mã', gui(ka, khach('0977000215'), 'tu-choi-0001')[0] == 201)
    chu.post('/tt/api/du-an/bat', {'ma': B, 'bat': False})
    r = gui(kb, khach('0977000216'), 'du-an-tat-01')
    chu.post('/tt/api/du-an/bat', {'ma': B, 'bat': True})
    het = time.time() + 20
    while (r2 := gui(kb, khach('0977000216'), 'du-an-tat-01'))[0] == 503 and time.time() < het:
        time.sleep(.5)
    kt('dự án tắt: 503 kèm giờ chờ; mở lại thì gửi lại cùng mã ra đúng một khách', r[0] == 503 and 'retry-after' in {k.lower() for k in r[2]} and r2[0] == 201 and dem(B, '0977000216') == 1, (r, r2))
    # ---------- Trần, thu khóa ----------
    kt('trần mỗi phút theo đối tác, không ảnh hưởng đối tác khác', [xem(kc, 'f' * 24)[0] for _ in range(4)] == [404, 404, 404, 429] and xem(ka, 'f' * 24)[0] == 404)
    kt('trần mỗi ngày, gửi lại khách cũ không tính', [gui(kd, khach('0977000221'), 'ngay-0001')[0], gui(kd, khach('0977000222'), 'ngay-0002')[0], gui(kd, khach('0977000221'), 'ngay-0001')[0]] == [201, 429, 200] and dem(A, '0977000222') == 0)
    ie, ke = them('Đại lý E', A, '--tran-ngay', '3')
    kt('gửi lại sau khi bị từ chối vẫn tính vào trần ngày', [gui(ke, khach('0000000' + str(i)), 'lap-lai-01')[0] for i in range(4)] == [422, 422, 422, 429])
    sl = ql('sao-luu', TAM)
    c = sqlite3.connect(sl[1].split(': ')[1].strip())
    kt('sao lưu kho lúc cổng đang chạy: đủ đối tác, khóa, lượt gửi', sl[0] == 0 and [c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] > 3 for t in ('doi_tac', 'khoa', 'luot')] == [True] * 3, sl)
    c.close()
    moi = re.search(r'hpd_\S+', ql('khoa-moi', ia, '--giu-cu-gio', '1')[1])[0]
    kt('đổi khóa có thời gian chuyển: cả hai dùng được', [xem(k, r1[1]['ma'])[0] for k in (ka, moi)] == [200, 200])
    ql('thu-hoi', ka.split('_')[1])
    kt('thu khóa có hiệu lực ngay, khóa mới vẫn chạy', [xem(k, r1[1]['ma'])[0] for k in (ka, moi)] == [401, 200])
    ql('tat', ia)
    kt('tắt đối tác: cả khóa lẫn webhook ngừng', xem(moi, r1[1]['ma'])[0] == 401 and wh('0977000223', 'hook-0010')[0] == 401)
    ql('bat', ia)
    do = [goi(cong, 'GET', '/v1/khach/' + 'f' * 24, None, {'Authorization': 'Bearer x'})[0] for _ in range(25)]
    kt('dò khóa dồn dập: 429, khóa đúng vẫn vào được', do[-1] == 429 and xem(moi, r1[1]['ma'])[0] == 200, do)


import atexit  # noqa: E402

atexit.register(shutil.rmtree, TAM, True)
with MayDuAn(1) as m:
    try:
        thu(m)
    finally:
        shutil.rmtree(TAM, ignore_errors=True)
