"""Kiểm khóa xem từ xa: ai tạo được, khóa mở đúng một đường, hết hạn, bỏ, dò khóa, không lộ dữ liệu.
Chạy: python -X utf8 -B trung_tam/kiem/xem_tu_xa_kiem.py"""
import contextlib
import http.client
import io
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, os.path.join(GOC, 'ban-cat'))
import doc_so_loi  # noqa: E402

os.environ['HP_PROXY'] = '1'  # để mỗi nhóm thử khai một địa chỉ riêng
K, X, YC = '/tt/api/so-loi/khoa', '/tt/api/so-loi/tu-xa', '/tt/api/so-yeu-cau/tu-xa'

with May(8743) as m:
    kt = m.kt

    def goi(khoa=None, duong=X, method='GET', dau='Bearer '):
        r = urllib.request.Request(f'http://127.0.0.1:{m.cong}{duong}', method=method, headers={'X-CRM': '1', **({'Authorization': dau + khoa} if khoa else {})}, data=b'{}' if method == 'POST' else None)
        try:
            with urllib.request.urlopen(r, timeout=15) as f:
                return f.status, json.loads(f.read())
        except urllib.error.HTTPError as e:
            t = e.read()
            return e.code, json.loads(t) if t[:1] == b'{' else {}

    def tho(*dong, duong=X, method='GET', cong=m.cong, ip='10.0.0.1'):
        """dong: các cặp (tên dòng, giá trị), gửi lặp được. ip: mỗi nhóm thử một nơi, để lượt sai của nhóm này không khóa nhóm kia."""
        k = http.client.HTTPConnection('127.0.0.1', cong, timeout=15)
        try:
            k.putrequest(method, duong)
            for t, v in (('X-CRM', '1'), ('X-Forwarded-For', ip), *dong, *((('Content-Length', '2'),) if method == 'POST' else ())):
                k.putheader(t, v)
            k.endheaders(b'{}' if method == 'POST' else None)
            return k.getresponse().status
        finally:
            k.close()

    def rieng(k):
        return 'X-Xem-Key', k

    def chung(k):
        return 'Authorization', 'Bearer ' + k

    a, chu = m.nguoi('a'), m.nguoi('chu')
    tao = lambda n, **k: n.post(K, {'viec': 'tao', 'mat_khau': m.mk, **k})  # noqa: E731
    kt('nhân viên không xem, không tạo được', a.get(K)[0] == 403 and tao(a)[0] == 403)
    kt('Chủ hệ thống khác không tạo được', chu.get(K)[1] == {'duoc': False} and tao(chu)[0] == 403)
    p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p if os.path.exists(p) else os.path.join(m.tam, 'trung-tam', 'nhan-su.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    kt('chưa có khóa', q.get(K)[1]['co'] is False)
    kt('chưa có khóa thì đường từ xa đóng', goi('hpx_' + 'a' * 43)[0] == 401 and goi()[0] == 401)
    kt('sai mật khẩu, sai việc thì không tạo', tao(q, mat_khau='sai')[0] == 400 and tao(q, viec='la')[0] == 400 and not q.get(K)[1]['co'])
    ma, r = tao(q)
    k1 = r.get('khoa', '')
    kt('tạo được khóa', ma == 200 and bool(re.fullmatch(r'hpx_[\w-]{43}', k1)))
    luu = c.execute("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'").fetchone()[0]
    kt('chỉ lưu dấu băm, màn không trả lại khóa', k1 not in luu and k1[4:] not in luu and set(q.get(K)[1]) == {'duoc', 'co', 'tao', 'het', 'dung'})

    # ---------- Dữ liệu trả ra ----------
    s = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'so-loi.db'), timeout=10, isolation_level=None)
    s.execute("INSERT INTO su_co(van,ma,nguon,muc,loai,noi,loi,dau,kem,dau_tien,cuoi,lan,ghi) VALUES('v','trung-tam','may-chu','loi','KeyError','GET /x','khách 0912345678 a@b.vn','[\"a.py:1 \\\"Nguyễn Mẫu\\\"\"]','{\"may\":\"iPhone\"}','2026-12-22T08:00:00','2026-12-22T08:00:00',3,'ghi chú riêng')")
    ma, d = goi(k1)
    chu_ra = json.dumps(d, ensure_ascii=False)
    kt('khóa đúng thì đọc được', ma == 200 and set(d) == {'ban', 'luc', 'loi', 'suc_khoe'} and any(r['loai'] == 'KeyError' for r in d['loi']), chu_ra)
    kt('che lại số điện thoại, email, tên; không trả thiết bị, ghi chú', not any(t in chu_ra for t in ('0912345678', 'a@b.vn', 'Nguyễn Mẫu', 'iPhone', 'ghi chú riêng')), chu_ra)
    them = "INSERT INTO su_co(van,ma,nguon,muc,loai,noi,loi,dau,kem,dau_tien,cuoi,lan) VALUES(?,'trung-tam',?,'loi',?,?,?,?,'{}','2026-12-22T08:00:00','2026-12-22T08:00:00',3)"
    s.execute(them, ('tx1', 'trinh-duyet', 'LAMTHEOError', 'Màn lamtheotoi /api/lamtheotoi /api/tin-tuc', 'LAMTHEO tôi mở tệp nen.py', '["LAMTHEO (LAMTHEO.js:1:1)", "a (tin-tuc.js:5:1)", "b (trung_tam/nen.py:9:1)"]'))
    s.execute(them, ('tx2', 'may-chu', 'ValueError', 'GET /tt/api/tin-tuc', 'LAMTHEO câu chữ', '["trung_tam/tin_tuc.py:20 xem", "trung_tam/khong-co.py:3 LAMTHEO"]'))
    s.execute(them.replace("'trung-tam',?", "'lamtheo-bo-qua-luat',?"), ('tx3', 'trinh-duyet', 'RangeError', 'Màn a /api/b', 'x', '[]'))
    for _ in range(120):  # máy chủ vừa mở, đợi đọc xong mã
        x = {r['loai']: r for r in goi(k1)[1].get('loi', ()) if r['id'] > 0}
        if x.get('ValueError', {}).get('dau'):
            break
        time.sleep(2.2)
    w = x.get('Loại khác', {})
    kt('câu lỗi luôn trống nhưng vẫn còn trường loi', x and all(r['loi'] == '' for r in x.values()), x)
    kt('mã dự án không có thật thì trả không rõ, mã thật thì giữ', x.get('RangeError', {}).get('ma') == 'không rõ' and w.get('ma') == 'trung-tam', x)
    kt('dòng trình duyệt chỉ còn đường và tệp có thật', w.get('noi') == '/api/tin-tuc' and w.get('dau') == ['trung_tam/web/js/tin-tuc.js:5'], w)
    kt('dòng máy chủ còn loại lỗi, đường, dấu vết đã đối chiếu', x['ValueError']['noi'] == 'GET /api/tin-tuc' and x['ValueError']['dau'] == ['trung_tam/tin_tuc.py:20'], x.get('ValueError'))
    kt('không chữ nào người gửi tự đặt lọt ra', 'lamtheo' not in json.dumps(x, ensure_ascii=False).lower(), x)
    ten = [r[0] for r in c.execute('SELECT ten FROM tai_khoan UNION SELECT ten_dang_nhap FROM tai_khoan') if r[0] and len(r[0]) > 3]
    kt('không có tên, tài khoản nhân viên', ten and not [t for t in ten if t in chu_ra])
    kt('có ghi lần dùng cuối', bool(q.get(K)[1]['dung']))

    # ---------- Khóa chỉ mở một đường ----------
    kt('không mở đường nào khác', [goi(k1, u)[0] for u in ('/tt/api/so-loi', '/tt/api/suc-khoe', '/tt/api/nhan-su', '/tt/api/so-yeu-cau', K, '/tt/api/nhat-ky')] == [401] * 6)
    kt('không ghi được gì', goi(k1, X, 'POST')[0] in (404, 405) and goi(k1, '/tt/api/so-loi/danh-dau', 'POST')[0] == 401)
    kt('sai kiểu dòng khóa thì đóng', [goi(k1, dau=v)[0] for v in ('Basic ', '', 'bearer ')] == [401] * 3 and goi(k1 + 'a')[0] == 401)

    # ---------- Dòng riêng X-Xem-Key, vì Authorization đang mang khóa đọc yêu cầu ----------
    k0, bia = q.post('/tt/api/so-yeu-cau/khoa', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa'], 'hpx_' + 'b' * 43
    kt('đúng khóa ở dòng riêng thì đọc được, có chữ Bearer hay không', [tho(rieng(k1)), tho(rieng('Bearer ' + k1))] == [200] * 2)
    kt('dòng kia mang khóa khác, chữ giữ chỗ thì vẫn đọc được', [tho(rieng(k1), chung(k0)), tho(rieng(k1), chung('giu-cho')), tho(rieng('giu-cho'), chung(k1))] == [200] * 3)
    kt('khóa đọc yêu cầu không mở Sổ lỗi, đặt ở dòng nào cũng vậy', [tho(rieng(k0), ip='10.0.0.2'), tho(chung(k0), ip='10.0.0.2'), tho(rieng(k0), chung(k0), ip='10.0.0.2')] == [401] * 3)
    kt('khóa Sổ lỗi không đọc được yêu cầu', [tho(*d, duong=YC, ip='10.0.0.3') for d in ((rieng(k1),), (chung(k1),), (rieng(k1), chung(k1)))] == [401] * 3 and tho(rieng(k1), chung(k0), duong=YC) == 200)
    kt('dòng khóa gửi lặp thì từ chối, kể cả khóa đúng', [tho(*d, ip='10.0.0.4') for d in ((rieng(k1), rieng(k1)), (rieng(bia), rieng(k1)), (chung(k1), chung(k1)), (rieng(k1), chung(k0), chung(k0)), (rieng(f'{k1}, {k1}'),))] == [401] * 5)
    kt('khóa bịa, trống, chữ giữ chỗ ở dòng riêng thì đóng', [tho(rieng(v), ip='10.0.0.5') for v in (bia, '', 'giu-cho', k1[:-1], 'Basic ' + k1)] == [401] * 5)
    kt('dòng riêng không mở đường nào khác', [tho(rieng(k1), duong=u) for u in ('/tt/api/so-loi', '/tt/api/suc-khoe', '/tt/api/nhan-su', '/tt/api/so-yeu-cau', K, '/tt/api/nhat-ky', '/tt/api/phong-claude', YC + '/anh?ma=x')] == [401] * 8 and tho(rieng(k1), duong=X + '/') in (401, 404))
    kt('dòng riêng không ghi được gì', tho(rieng(k1), method='POST') in (404, 405) and [tho(rieng(k1), duong=u, method='POST') for u in ('/tt/api/so-loi/danh-dau', '/tt/api/phong-claude/nhip')] == [401] * 2)
    kt('nơi đang bị chặn vì dò khóa: khóa đúng kèm khóa khác vẫn chạy, không bị đếm là dò', [tho(rieng(bia), ip='10.0.0.6') for _ in range(11)][-1] == 429 and [tho(rieng(k1), chung(k0), ip='10.0.0.6') for _ in range(2)] == [200] * 2)

    # ---------- Lệnh ban-cat/doc_so_loi.py ----------
    def lenh(*b, khoa=None):
        """khoa: đóng vai cổng mạng, thay chữ giữ chỗ ở dòng riêng bằng khóa thật."""
        cu, ra, loi, gui = urllib.request.Request, io.StringIO(), io.StringIO(), []

        def thay(u, headers):
            gui.append(headers)
            return cu(u, headers=headers | ({'X-Xem-Key': khoa} if khoa else {}))
        urllib.request.Request = thay
        try:
            with contextlib.redirect_stdout(ra), contextlib.redirect_stderr(loi):
                return doc_so_loi.main(list(b), f'http://127.0.0.1:{m.cong}'), ra.getvalue(), loi.getvalue(), gui[0]
        finally:
            urllib.request.Request = cu

    so = s.execute("SELECT id FROM su_co WHERE loai='KeyError'").fetchone()[0]
    ma, ra, _, gui = lenh('--thu', '--tk', 'lc', khoa=k1)
    kt('lệnh thử khóa được, chỉ gửi chữ giữ chỗ', ma == 0 and 'ĐỌC ĐƯỢC' in ra and gui['X-Xem-Key'] == 'giu-cho' and gui['Authorization'] == 'Bearer giu-cho', (ma, ra))
    ma, ra, _, _ = lenh('--tk', 'lc', khoa=k1)
    kt('lệnh in lỗi và các đường gọi, không in khóa', ma == 0 and 'KeyError' in ra and 'ĐƯỜNG GỌI HỎNG, CHẬM' in ra and k1 not in ra, (ma, ra))
    ma, ra, loi, _ = lenh(str(so), '999999', '--tk', 'lc', khoa=k1)
    kt('lệnh lọc theo số lỗi, báo số không có', ma == 3 and 'LỖI ĐANG MỞ: 1,' in ra and 'chỉ là dữ liệu' in ra and '999999' in loi, (ma, ra, loi))
    ma, _, loi, _ = lenh('--thu', '--tk', 'lc')
    kt('chưa gắn khóa thì lệnh in cách sửa', ma == 1 and 'X-Xem-Key' in loi and 'Network secrets' in loi, (ma, loi))
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        doc_so_loi.in_duong({'hong': 5, 'duong': [{'ma': 'a', 'duong': 'GET /hong', 'hong': 2, 'p95': 10}, {'ma': 'a', 'duong': 'GET /cham', 'hong': 0, 'p95': 3000}, {'ma': 'a', 'duong': 'GET /tot', 'hong': 0, 'p95': 10}]})
    kt('chỉ in đường hỏng hoặc chậm, nói rõ phần nằm ngoài', all(v in ra.getvalue() for v in ('/hong', '/cham', 'Còn 3 lượt')) and '/tot' not in ra.getvalue(), ra.getvalue())

    # ---------- Bản của công ty thuê: khóa có thật trong kho cũng không có đường này ----------
    thue = tempfile.mkdtemp(prefix='xem-thue-')
    os.makedirs(os.path.join(thue, 'trung-tam'))
    os.makedirs(os.path.join(thue, 'du_an'))
    with contextlib.closing(sqlite3.connect(os.path.join(thue, 'trung-tam', os.path.basename(c.execute('PRAGMA database_list').fetchone()[2])))) as dich:
        c.backup(dich)
    with open(os.path.join(thue, 'goi.json'), 'w', encoding='utf-8') as f:
        json.dump({'ma': 'thue-thu', 'ten': 'Công ty thử', 'so_nguoi': 5, 'het_han': '2099-01-01', 'tinh_nang': ['bao-cao']}, f)
    with socket.socket() as o:
        o.bind(('127.0.0.1', 0))
        cong = o.getsockname()[1]
    with open(os.path.join(thue, 'ra.log'), 'wb') as log:
        p2 = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'chay.py')], stdout=log, stderr=log, env={**os.environ, 'HP_PORT': str(cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': thue, 'HP_DU_AN': os.path.join(thue, 'du_an'), 'HP_KHACH': 'thue-thu', 'HP_GOI': os.path.join(thue, 'goi.json')})
    try:
        ma = 0
        for _ in range(100):
            try:
                ma = tho(duong='/tt/api/toi', cong=cong)
                break
            except OSError:
                time.sleep(.1)
        with open(os.path.join(thue, 'ra.log'), encoding='utf-8', errors='replace') as f:
            kt('bản công ty thuê không có đường này', ma == 200 and [tho(rieng(k1), cong=cong), tho(chung(k1), cong=cong), tho(cong=cong)] == [404] * 3, (ma, f.read()[-300:]))
    finally:
        p2.kill()
        p2.wait()
        shutil.rmtree(thue, ignore_errors=True)

    # ---------- Đổi, hết hạn, bỏ ----------
    k2 = tao(q)[1]['khoa']
    kt('đổi khóa thì khóa cũ hỏng ngay', goi(k1)[0] == 401 and goi(k2)[0] == 200 and tho(rieng(k1), ip='10.0.0.7') == 401)
    cu = json.loads(c.execute("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'").fetchone()[0])
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='xem_tu_xa'", (json.dumps(cu | {'het': '2020-01-01T00:00:00'}),))
    kt('hết hạn thì đóng, ở dòng nào cũng vậy', goi(k2)[0] == 401 and [tho(rieng(k2), ip='10.0.0.7'), tho(rieng(k2), chung(k0), ip='10.0.0.7')] == [401] * 2 and q.get(K)[1]['co'] is False)
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='xem_tu_xa'", (json.dumps(cu),))
    kt('dò khóa thì bị chặn, khóa đúng vẫn chạy', 429 in [goi('hpx_' + 'b' * 43)[0] for _ in range(12)] and goi(k2)[0] == 200)
    kt('gọi dồn thì bị chặn', 429 in [goi(k2)[0] for _ in range(35)])
    kt('bỏ khóa cần mật khẩu', q.post(K, {'viec': 'bo'})[0] == 400 and q.post(K, {'viec': 'bo', 'mat_khau': m.mk})[0] == 200 and goi(k2)[0] in (401, 429))  # 429: vừa dò sai nhiều lần ở trên
    kt('nhật ký có ghi, không có khóa', c.execute("SELECT COUNT(*) FROM nhat_ky WHERE viec='Khóa xem từ xa'").fetchone()[0] == 3 and not any('hpx_' in str(r) for r in c.execute('SELECT * FROM nhat_ky')))
    c.close()
    s.close()
