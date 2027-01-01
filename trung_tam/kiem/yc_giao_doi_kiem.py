"""Kiểm giao việc cho đội qua lịch chạy của Claude: ai dán khóa được, chỉ gọi đúng địa chỉ, chỉ gửi mã YC, lỗi thì việc ở nguyên ngăn, bấm hai lần chỉ mở một phiên, khóa không lộ ở đâu.
api.anthropic.com là máy giả trên máy này, không gọi thật. Chạy: python -X utf8 -B trung_tam/kiem/yc_giao_doi_kiem.py"""
import json
import os
import re
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LUOT, KIEU = [], {'k': 'tot'}
DANG_MA = {'cse': {'claude_code_session_id': 'cse_01Moi234'}, 'chi_link': {'claude_code_session_url': 'https://claude.ai/code/session_01Link567'}, 'khong_ma': {'claude_code_session_id': '../x', 'claude_code_session_url': 'https://la.vn/x'}}


class Gia(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def tra(self, ma, than=b'{}', **dau):
        self.send_response(ma)
        for k, v in {'Content-Length': str(len(than)), **dau}.items():
            self.send_header(k.replace('_', '-'), v)
        self.end_headers()
        self.wfile.write(than)

    def do_GET(self):
        LUOT.append((self.path, dict(self.headers), b'GET'))
        self.tra(200)

    def do_POST(self):
        LUOT.append((self.path, dict(self.headers), self.rfile.read(int(self.headers.get('Content-Length') or 0))))
        k = KIEU['k']
        if k == 'cham':
            time.sleep(1.2)
        if k == 'treo':
            time.sleep(4)
            return
        if k == 'dut':
            self.close_connection = True
            return
        if k == 'chuyen':
            return self.tra(307, Location=f'http://127.0.0.1:{self.server.server_port}/noi-khac')
        if k == 'la':
            return self.tra(200, b'{"claude_code_session_url": "https://la.vn/x", "claude_code_session_id": "../x"}')
        if k in DANG_MA:
            return self.tra(200, json.dumps({'type': 'routine_fire'} | DANG_MA[k]).encode())
        if isinstance(k, tuple):
            return self.tra(k[0], json.dumps({'type': 'error', 'error': {'type': 'x', 'message': k[1] + ' ' + (self.headers.get('Authorization') or '')}}).encode(), **({'Retry_After': '1500'} if k[0] == 429 else {}))
        n = len(LUOT)
        self.tra(200, json.dumps({'type': 'routine_fire', 'claude_code_session_id': f'session_01Thu{n}', 'claude_code_session_url': f'https://claude.ai/code/session_01Thu{n}'}).encode())


gia = ThreadingHTTPServer(('127.0.0.1', 0), Gia)
threading.Thread(target=gia.serve_forever, daemon=True).start()
os.environ.update(HP_GIAO_DOI_GOC=f'http://127.0.0.1:{gia.server_port}', HP_NS_KIEM='1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import yc_giao_doi as M  # noqa: E402

G, D, V = '/tt/api/so-yeu-cau/giao-doi', '/tt/api/so-yeu-cau/duyet', '/tt/api/phong-lap-trinh/dau-vao'
URL = 'https://api.anthropic.com/v1/claude_code/routines/trig_01ThuNghiem234/fire'
KHOA = 'sk-ant-' + 'oat01-' + 'KhoaGiaDeKiem_-7788'

with May(8761) as m:
    kt = m.kt
    p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p, timeout=10, isolation_level=None)
    a, chu = m.nguoi('a'), m.nguoi('chu')
    dan = lambda ai, **k: ai.post(G, {'viec': 'luu', 'dia_chi': URL, 'khoa': KHOA, 'mat_khau': m.mk} | k)  # noqa: E731
    kt('nhân viên, Chủ hệ thống khác không xem, không dán, không giao được', [n.get(G)[0] for n in (a, chu)] + [dan(n)[0] for n in (a, chu)] + [n.post(G, {'viec': 'giao', 'ids': [901]})[0] for n in (a, chu)] == [403] * 6)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')

    def them(i, tt='hang', uu=3):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,uu) VALUES(?,?,'tay',?,?,?,?,?)", (i, f'gd{i}', f'Câu bí mật số {i}', tt, '2026-12-22T08:00:00', '2026-12-22T08:00:00', uu))
    for i in (*range(901, 912), 920):
        them(i, 'moi' if i == 920 else 'hang', 1 if i == 902 else 3)
    for i in (930, 931, 932):
        them(i)
    giao = lambda *ids: q.post(G, {'viec': 'giao', 'ids': list(ids)})  # noqa: E731
    ngan = lambda i: q.get(f'{D}?ma=YC-{i}')[1]['tt']  # noqa: E731

    # ---------- Chưa nối ----------
    kt('mặc định tắt', q.get(G)[1] == {'noi': False, 'doc': False, 'luc': '', 'duoi': '', 'chan': None}, q.get(G))
    kt('chưa nối thì không gọi, việc ở nguyên', giao(901)[0] == 409 and ngan(901) == 'hang' and not LUOT)

    # ---------- Dán khóa ----------
    LA = (URL.replace('https', 'http'), URL.replace('api.anthropic.com', 'api.anthropic.com.la.vn'), URL.replace('api.', 'a@api.'), URL.replace('.com', '.com:444'), URL + '?x=1', URL + '/', URL.replace('trig_01', 'trig_../'), URL.replace('/fire', ''), URL + '\nx', 'http://127.0.0.1/fire', '', None, [URL])
    kt('địa chỉ lạ đều bị từ chối', [dan(q, dia_chi=u)[0] for u in LA] == [400] * len(LA))
    kt('khóa sai dạng bị từ chối', [dan(q, khoa=k)[0] for k in ('', 'abc', KHOA + ' x', KHOA + '\r\nX: 1', 'sk-ant-' + 'a' * 500, None)] == [400] * 6)
    ma, r = dan(q, mat_khau='sai')
    kt('sai mật khẩu thì không lưu', ma == 400 and not q.get(G)[1]['noi'], r)
    ma, r = dan(q, dia_chi=f'  {URL}\n')
    kt('dán được, chỉ thấy 4 chữ cuối của mã lịch', ma == 200 and r['noi'] and r['duoi'] == URL[-9:-5] and KHOA not in json.dumps(r) and set(r) == {'noi', 'doc', 'luc', 'duoi', 'chan'}, r)
    kt('khóa đọc yêu cầu chưa có thì không giao', giao(901)[0] == 409 and not LUOT)
    q.post('/tt/api/so-yeu-cau/khoa', {'viec': 'tao', 'mat_khau': m.mk})
    kt('có khóa đọc thì báo đọc được', q.get(G)[1]['doc'] is True)

    # ---------- Giao được ----------
    ma, r = giao(901, 902)
    kt('giao được, trả link phiên', ma == 200 and r == {'so': 2, 'phien': 'https://claude.ai/code/session_01Thu1'}, r)
    d, h, than = LUOT[0]
    h = {k.lower(): v for k, v in h.items()}
    kt('gọi đúng đường, đúng khóa, đúng bản', d == '/v1/claude_code/routines/trig_01ThuNghiem234/fire' and h['authorization'] == 'Bearer ' + KHOA and h['anthropic-version'] == '2023-06-01' and h['anthropic-beta'] == 'experimental-cc-routine-2026-04-01', d)
    kt('thân chỉ có mã YC, việc gấp trước', json.loads(than) == {'text': 'YC-902, YC-901'}, than)
    x = q.get(D + '?ma=YC-901')[1]['ds'][0]
    kt('việc sang Đã giao đội, có link và giờ', x['tt'] == 'gui' and x['phien'] == r['phien'] and x['gui'], x)
    def lat_het(duong):
        """Danh sách Đầu vào đủ mọi trang: một trang tối đa 100 dòng, sổ thật dài hơn thì phải lật hết."""
        r, t = q.get(duong)[1], 2
        while len(r['ds']) < r['tong'] and (them_ := q.get(f'{duong}&trang={t}')[1]['ds']):
            r['ds'], t = r['ds'] + them_, t + 1
        return r

    dv = {v['id']: v for v in lat_het(V + '?moi=100')['ds'] if v.get('id')}
    kt('Đầu vào: có phiên nhận mới tính là Đội đang làm', dv[901]['ngan'] == 'dang' and dv[901]['phien'] == r['phien'] and dv[903]['ngan'] == 'san')
    kt('giao lại việc đã giao thì từ chối, không gọi thêm', giao(901)[0] == 409 and len(LUOT) == 1)
    kt('việc chưa duyệt, mã sai kiểu, mã không có thì từ chối', [q.post(G, {'viec': 'giao', 'ids': i})[0] for i in ([920], [], 'x', [903, 903], [True], [99999], list(range(1, 32)))] == [400] * 7 and len(LUOT) == 1)
    q.post(V, {'ids': [903]})
    dv = {v['id']: v for v in lat_het(V + '?moi=100')['ds'] if v.get('id')}
    kt('mới chép lệnh thì nói là Đã chép lệnh, không tính là đội đang làm', (dv[903]['ngan'], dv[903]['ten_tt'], dv[903]['phien']) == ('chep', 'Đã chép lệnh', ''), dv[903])
    n = len(LUOT)
    ma, r = giao(903)
    x = q.get(D + '?ma=YC-903')[1]['ds'][0]
    kt('việc mới chép lệnh thì giao thẳng được, có link phiên', ma == 200 and x['tt'] == 'gui' and x['phien'] == r['phien'] and len(LUOT) == n + 1 and json.loads(LUOT[-1][2]) == {'text': 'YC-903'}, (ma, r))
    kt('đã có phiên rồi thì giao lại bị chặn, kể cả chép lệnh lại', giao(903)[0] == 409 and q.post(D, {'viec': 'gui', 'ids': [903]})[0] == 200 and giao(903)[0] == 409 and len(LUOT) == n + 1)
    them(940)
    them(941)
    q.post(D, {'viec': 'gui', 'ids': [940, 941]})
    ds_chep = q.get(D + '?tt=gui')[1]['chep']
    kt('ngăn Đã giao đội nói rõ việc nào mới chép lệnh', set(ds_chep) == {940, 941} and q.get(D + '?tt=hang')[1]['chep'] == [], ds_chep)
    KIEU['k'], n, kq, ai2 = 'cham', len(LUOT), [], m.nguoi('quyetthang')
    ds = [threading.Thread(target=lambda n_: kq.append(n_.post(G, {'viec': 'giao', 'ids': [940]})[0]), args=(n_,)) for n_ in (q, ai2, q, ai2)]
    [t.start() for t in ds]
    [t.join() for t in ds]
    KIEU['k'] = 'tot'
    kt('hai người cùng bấm giao việc mới chép lệnh: một phiên', sorted(kq) == [200, 409, 409, 409] and len(LUOT) == n + 1, kq)
    KIEU['k'], n = 'dut', len(LUOT)
    ma = giao(941)[0]
    KIEU['k'] = 'tot'
    kt('mạng đứt giữa chừng: việc mới chép lệnh ở nguyên, bấm lại không mở thêm', ma == 424 and giao(941)[0] == 424 and len(LUOT) == n + 1 and q.get(D + '?ma=YC-941')[1]['ds'][0]['phien'] == '')
    M.nen.DB_PATH = p
    kt('chưa rõ kết quả thì để lại dấu trong dữ liệu, giao được thì gỡ', set(M.treo()) == {941}, M.treo())
    cu_ = {k: getattr(M, k) for k in ('_doc', '_goi')}
    # tiến trình này chưa từng gọi nên bộ nhớ trống, giống CRM vừa mở lại
    M._doc, M._goi = (lambda: {'x': 1}), (lambda *a: kq.append('gọi') or 'x')
    try:
        M.giao(1, [941])
        loai = ''
    except M.LoiGiao as e:
        loai = e.loai
    for k, v in cu_.items():
        setattr(M, k, v)
    kt('CRM mở lại ngay sau lúc đứt mạng: vẫn không gọi lại', loai == 'chua_ro' and 'gọi' not in kq, loai)
    q.post(D, {'viec': 'dat', 'ids': [901], 'tt': 'hang'})
    kt('đưa lại vào hàng thì hết link phiên cũ', q.get(D + '?ma=YC-901')[1]['ds'][0]['phien'] == '')
    kt('sửa chữ việc đã giao thì về hàng và hết link', q.post('/tt/api/so-yeu-cau/muc', {'viec': 'sua', 'id': 902, 'hoi': 'Câu mới', 'uu': 1})[1] == {'ve_hang': True} and q.get(D + '?ma=YC-902')[1]['ds'][0]['phien'] == '')

    # ---------- Bấm hai lần ----------
    KIEU['k'], n, kq = 'cham', len(LUOT), []
    ds = [threading.Thread(target=lambda: kq.append(giao(904)[0])) for _ in range(5)]
    [t.start() for t in ds]
    [t.join() for t in ds]
    kt('bấm năm lần cùng lúc chỉ mở một phiên', sorted(kq) == [200, 409, 409, 409, 409] and len(LUOT) == n + 1, kq)

    # ---------- Lỗi ----------
    cau = {}
    for ten, k in (('401', (401, 'invalid')), ('403', (403, 'x')), ('404', (404, 'x')), ('429', (429, 'hourly fire limit')), ('het', (429, 'usage limit reached')), ('400', (400, 'paused')), ('503', (503, 'x')), ('chuyen', 'chuyen')):
        KIEU['k'], n = k, len(LUOT)
        ma, r = giao(905)
        cau[ten] = r.get('loi', '')
        kt(f'lỗi {ten}: báo rõ, việc ở nguyên ngăn, gọi đúng một lần', ma == 400 and ngan(905) == 'hang' and len(LUOT) == n + 1, (ma, r))
    kt('mỗi lỗi một lý do dễ hiểu', all(w in cau[k] for k, w in {'401': 'Khóa sai', '404': 'Không còn lịch', '429': '25 phút', 'het': 'hết lượt dùng', '400': 'tạm dừng', '503': 'sự cố', 'chuyen': 'địa chỉ lạ'}.items()), cau)
    kt('không đi theo chuyển hướng', not any(x[0] == '/noi-khac' for x in LUOT))
    ly = []
    for i, k in ((906, 'dut'), (907, 'la'), (908, (504, 'x')), (909, (524, 'x')), (910, (500, 'x'))):
        KIEU['k'] = k
        ma, r = giao(i)
        ly.append(r.get('loi', '').split('.')[0])
        KIEU['k'], n = 'tot', len(LUOT)
        ma2, r2 = giao(i)
        kt(f'chưa rõ kết quả ({k}): việc ở nguyên, bấm lại không mở phiên thứ hai', [ma, ma2] == [424, 424] and r == r2 and 'claude.ai/code' in r['loi'] and ngan(i) == 'hang' and len(LUOT) == n, (ma, r, ma2, r2))
    kt('chưa rõ kết quả thì nói vì sao', ly == ['Mạng đứt giữa chừng', 'Claude trả lời mà không kèm mã phiên', 'Máy chủ trung gian báo mã 504', 'Máy chủ trung gian báo mã 524', 'Claude báo lỗi mã 500'], ly)
    # Claude báo đã chạy thì luôn là đã giao, dù mã phiên đổi dạng
    for i, k, link in ((930, 'cse', 'https://claude.ai/code/session_01Moi234'), (931, 'chi_link', 'https://claude.ai/code/session_01Link567'), (932, 'khong_ma', 'https://claude.ai/code')):
        KIEU['k'] = k
        ma, r = giao(i)
        kt(f'mã phiên dạng {k}: ghi là đã giao, link không lấy từ nơi lạ', ma == 200 and r['phien'] == link and ngan(i) == 'gui', (ma, r))
    dv = {v['id']: v['ngan'] for v in lat_het(V + '?moi=100')['ds'] if v.get('id')}
    kt('không rõ mã phiên vẫn tính là Đội đang làm, không phải mới chép lệnh', dv[932] == 'dang', dv[932])
    # Chưa rõ, người giao đã thấy phiên: ghi tay, không gọi Claude
    KIEU['k'], n = 'tot', len(LUOT)
    dg = lambda ai, ids: ai.post(G, {'viec': 'da_giao', 'ids': ids})  # noqa: E731
    kt('ghi tay: người khác không làm được, việc chưa duyệt không được', [dg(a, [906])[0], dg(q, [920])[0]] == [403, 400] and ngan(906) == 'hang')
    ma, r = dg(q, [906])
    kt('ghi tay: việc sang Đã giao đội, không mở thêm phiên', ma == 200 and r == {'so': 1, 'phien': 'https://claude.ai/code'} and ngan(906) == 'gui' and len(LUOT) == n, r)
    kt('ghi tay hai lần thì từ chối', dg(q, [906])[0] == 409)
    kt('hết lỗi thì giao lại được ngay', giao(905)[0] == 200 and ngan(905) == 'gui')

    # Hết giờ, mất mạng: chạy thẳng hàm, hạn chờ rút ngắn
    M.CHO, KIEU['k'] = 1, 'treo'
    moc = time.monotonic()
    try:
        M._goi({'dia_chi': URL, 'khoa': KHOA}, 'YC-901')
        kt('Claude im thì dừng chờ', False)
    except M.ChuaRo as e:
        kt('Claude im thì dừng chờ, coi là chưa rõ', time.monotonic() - moc < 3 and 'không trả lời trong' in str(e), str(e))
    os.environ['HP_GIAO_DOI_GOC'] = 'http://127.0.0.1:9'
    try:
        M._goi({'dia_chi': URL, 'khoa': KHOA}, 'YC-901')
        kt('mất mạng thì báo', False)
    except M.Loi as e:
        kt('mất mạng thì báo dễ hiểu, không lộ khóa', 'mạng' in e.msg and KHOA not in e.msg, e.msg)
    lech = []
    for g in ('http://127.0.0.1.la.vn:80', 'http://la.vn', 'https://127.0.0.1:80', 'http://127.0.0.1:80/x'):
        os.environ['HP_GIAO_DOI_GOC'] = g
        lech.append(M._goc())
    kt('máy kiểm khai sai nơi giả cũng không gọi Claude thật', lech == ['http://127.0.0.1:1'] * 4, lech)
    os.environ['HP_NS_KIEM'] = ''
    kt('máy chạy thật luôn gọi Claude, không đổi được nơi gọi', M._goc() == M.MAY)
    os.environ['HP_NS_KIEM'] = '1'

    # Phiên đã mở mà CRM không ghi được: vẫn đưa link và không gọi thêm phiên
    M.nen.DB_PATH = p
    goi, cu = [], {k: getattr(M, k) for k in ('_doc', 'doc_duoc', '_viec', '_goi', '_ghi_giao')}

    def hong(*a):
        raise sqlite3.OperationalError('database is locked')
    M._doc, M.doc_duoc, M._viec, M._ghi_giao = lambda: {'x': 1}, lambda: True, lambda ids: [{'id': i, 'doi': ''} for i in ids], hong
    M._goi = lambda d, chu: goi.append(chu) or 'https://claude.ai/code/session_thu123'
    loi = []
    for _ in range(2):
        try:
            M.giao(1, [990])
        except M.Loi as e:
            loi.append(e.msg)
    for k, v in cu.items():
        setattr(M, k, v)
    kt('mở được phiên mà không ghi được: báo kèm link, bấm lại không mở thêm', len(loi) == 2 and len(goi) == 1 and all('session_thu123' in x for x in loi), (loi, goi))

    # ---------- Hộp nối đội: trình duyệt không điền tên đăng nhập vào ô địa chỉ ----------
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'yc-giao-doi.js'), encoding='utf-8') as f:
        man = f.read()
    o_ = {re.search(r'name="(\w+)"|autocomplete="(username)"', x).group(1) or 'ten': x for x in re.findall(r'<input[^>]*>', man)}
    kt('hộp nối đội chỉ có một ô mật khẩu, trình quản lý mật khẩu nhận ra', [k for k, x in o_.items() if 'type="password"' in x] == ['mat_khau'] and 'autocomplete="current-password"' in o_['mat_khau'], o_)
    kt('ô địa chỉ, ô khóa không nhận tự điền, khóa vẫn che bằng chấm', all('autocomplete="off"' in o_[k] and 'data-1p-ignore' in o_[k] for k in ('dia_chi', 'khoa')) and 'class="o-khoa"' in o_['khoa'], o_)
    kt('có ô tên đăng nhập ẩn ngay trước ô mật khẩu, không gửi đi', 'an-chu' in o_['ten'] and 'name=' not in o_['ten'] and list(o_).index('mat_khau') == list(o_).index('ten') + 1, o_)

    # ---------- Khóa không lộ, trần lượt, bỏ ----------
    KIEU['k'] = 'tot'
    tep = os.path.join(m.tam, 'trung-tam', 'bi-mat-giao-doi.json')
    co = [os.path.join(r_, f) for r_, _, fs in os.walk(m.tam) for f in fs if KHOA.encode() in open(os.path.join(r_, f), 'rb').read()]
    kt('khóa chỉ nằm trong tệp bí mật, chỉ máy chủ đọc được', co == [tep] and (os.name == 'nt' or os.stat(tep).st_mode & 0o77 == 0), co)
    kt('nhật ký, API không có khóa hay địa chỉ gọi', not any('sk-ant' in str(v) or 'trig_' in str(v) for v in c.execute('SELECT * FROM nhat_ky')) and not any(s in json.dumps([q.get(u)[1] for u in (G, D + '?tt=gui', V, '/tt/api/nhat-ky?moi=100')]) for s in (KHOA, 'trig_')))
    kt('nhật ký có dòng giao', c.execute("SELECT COUNT(*) FROM nhat_ky WHERE chi_tiet LIKE 'Giao đội trên cloud: YC-%'").fetchone()[0] == 9)
    ra = []
    for i in range(1000, 1031):
        them(i)
        ra.append(giao(i)[0])
    kt('có trần 30 lượt mỗi giờ', ra[-1] == 429 and len(LUOT) <= 35 and ngan(1030) == 'hang', (ra, len(LUOT)))
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump({'dia_chi': 'https://la.vn/v1/claude_code/routines/trig_01ThuNghiem234/fire', 'khoa': KHOA}, f)
    kt('tệp bị sửa sang địa chỉ khác thì coi như chưa nối', q.get(G)[1]['noi'] is False and giao(909)[0] == 409)
    dan(q)
    kt('bỏ khóa phải đúng mật khẩu, bỏ xong là hết', q.post(G, {'viec': 'bo', 'mat_khau': 'sai'})[0] == 400 and q.get(G)[1]['noi'] and q.post(G, {'viec': 'bo', 'mat_khau': m.mk})[1]['noi'] is False and not os.path.exists(tep) and giao(909)[0] == 409)
    c.close()
