"""Bộ thử tấn công thứ hai: hai lệnh cùng lúc, đổi mã sang của người khác ở phần Trung tâm, gửi thừa trường, dữ liệu dị dạng, ngắt giữa chừng.
  CONG_BM=8844 python -X utf8 -u -B ban-cat/ra-soat/tan_cong.py <thư mục mã> --tam <thư mục trong scratchpad>
Chạy được cùng lúc với bao_mat.py (khác cổng). Dữ liệu bịa trên bản chép, chỉ gọi 127.0.0.1. Mã Tx khớp KE-HOACH-PENTEST.md."""
import datetime as dt
import http.client
import json
import os
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bao_mat as B  # noqa: E402
import cua_la  # noqa: E402
import ket_qua  # noqa: E402
from bao_mat import Nguoi, goi, ok, song  # noqa: E402

AC = '/an-cung/api/'
# Không bắn bừa vào các lệnh tự thoát, tự khóa chính người thử, hoặc chạm tới thứ ngoài máy mẫu
TRANH = ('/ra', '/api/vao', 'doi-mk', 'sao-luu', 'khach-thue', 'tat-may', 'khoi-dong')


def nhieu(n, f):
    with B.cf.ThreadPoolExecutor(n) as ex:
        return list(ex.map(f, range(n)))


def tho(b, cho=8):
    """Gửi thẳng từng byte, trả dòng đầu của câu trả lời; '' là máy đóng kết nối, 'treo' là quá giờ."""
    with socket.create_connection(('127.0.0.1', B.CONG), timeout=cho) as s:
        try:
            s.sendall(b)
            return s.recv(4096).split(b'\r\n')[0].decode('latin-1')
        except TimeoutError:
            return 'treo'
        except OSError:
            return ''


def nen_thu(may):
    """Người và dữ liệu riêng của A, B; D là người ngoài cuộc."""
    mk_mau = open(os.path.join(B.MAU, 'mat-khau-thu.txt'), encoding='utf-8').read().strip().split()[-1]
    chu, mk, dau = Nguoi('quantri', mk_mau), secrets.token_urlsafe(12), secrets.token_hex(3)
    for _ in range(240):
        if chu.g(AC + 'me')[0] == 200:
            break
        time.sleep(.25)

    def tao(dn, vai='thanh_vien', **da):
        s, d = chu.p('/tt/api/nhan-su/luu', ten='Thử ' + dn, ten_dang_nhap=f'{dn}-{dau}@thu.vn', mat_khau=mk, vai_he_thong=vai, du_an={k.replace('_', '-'): v for k, v in da.items()})
        assert s == 200 and not d.get('loi'), (dn, s, d)
        n = Nguoi(f'{dn}-{dau}@thu.vn', mk)
        n.id = d['id']
        return n
    return chu, tao('sale-a', an_cung='sale'), tao('sale-b', an_cung='sale'), tao('nguoi-ngoai', an_cung='sale'), mk, dau


def ns_db(may):
    c = sqlite3.connect('file:' + os.path.join(may.dl, 'trung-tam', 'nhan-su.db').replace(os.sep, '/') + '?mode=ro', uri=True, timeout=10)
    c.row_factory = sqlite3.Row
    return c


def mat_khau_yeu(chu, a, mk, dau):
    sai = [m for m in ('1234567890', 'matkhau123', 'Password2026!', 'aaaaaaaaaaaa', '0912345678', f'sale-a-{dau}') if a.p('/tt/api/doi-mk', cu=mk, moi=m)[0] != 400]
    s = chu.p('/tt/api/nhan-su/mk', id=a.id, mat_khau='matkhau12345')[0]
    ok('T2', 'không đặt được mật khẩu dễ đoán, kể cả khi quản trị đặt hộ', not sai and s == 400, (sai, s))


def cung_luc(may, chu, a, b):
    so = iter(f'09{secrets.randbelow(10**8):08d}' for _ in range(100))
    meta = chu.g(AC + 'meta')[1]
    sp = [x for x in meta['san_pham'] if x['gia'] and x['gia_duyet']][0]
    eta = (dt.date.today() + dt.timedelta(days=2)).isoformat()

    def khach():
        sdt = next(so)
        s, d = a.p(AC + 'khach/luu', name='Khách thử', phone=sdt)
        assert s == 200, d
        return d['id'], sdt

    def don(c, **t):
        return a.p(AC + 'don/tao', **{**dict(customer_id=c[0], dong=[dict(ma=sp['ma'], so_luong=2)], ship=30000, discount=0, eta=eta, checklist=[True] * len(meta['checklist']), phone=c[1],
                                            them_don=True, receiver='Người Nhận', address='Số 1 phố Bịa', pay='COD'), **t})
    c = khach()
    r = nhieu(20, lambda i: don(c, ma_gui='trung' + str(c[0])))
    n = may.hoi('an-cung', 'SELECT COUNT(*) n FROM orders WHERE customer_id=?', c[0])[0]['n']
    ok('T3', '20 lần bấm tạo đơn cùng lúc chỉ ra một đơn', n == 1 and any(x[0] == 200 for x in r), (n, sorted(x[0] for x in r), r[0][1]))
    c = khach()
    giam = sp['gia'] // 1000 * 1000
    s, d = a.p(AC + 'giam/xin', customer_id=c[0], discount=giam, ly_do='thử')
    r = nhieu(20, lambda i: chu.p(AC + 'giam/duyet', id=d.get('id'), ok=i % 2 == 0)[0])
    ok('T3', 'một phiếu giảm giá chỉ được xử lý một lần', r.count(200) == 1 and r.count(409) == 19, r)
    c = khach()  # khách mới: phiếu ở phép trên có khi đã được duyệt, còn dùng được
    s, d = a.p(AC + 'giam/xin', customer_id=c[0], discount=giam, ly_do='thử lại')
    chu.p(AC + 'giam/duyet', id=d.get('id'), ok=True)
    r = nhieu(10, lambda i: don(c, discount=giam, ma_gui=f'phieu{c[0]}so{i}'))
    n = may.hoi('an-cung', 'SELECT COUNT(*) n FROM orders WHERE customer_id=? AND discount=?', c[0], giam)[0]['n']
    ok('T3', 'một lần duyệt giảm giá chỉ dùng cho một đơn', n == 1, (n, sorted(x[0] for x in r), r[0][1]))
    c = khach()
    o = don(c)[1].get('id')
    r = nhieu(20, lambda i: a.p(AC + 'don/thu_tien', id=o, da_thu=True)[0])
    n = may.hoi('an-cung', "SELECT COUNT(*) n FROM nhat_ky WHERE viec='Thu tiền' AND chi_tiet LIKE ?", f'#{o}:%')[0]['n'] if o else -1
    ok('T3', '20 lần bấm Đã thu tiền chỉ ghi một lần', n == 1, (n, sorted(set(r))))
    return c, don


def thua_truong(may, chu, a, b, c):
    s0 = a.p('/tt/api/toi/ho-so', gioi='nu', vai_he_thong='chu', id=chu_id(may), hoat_dong=0, ten='Đổi tên', mk='x')[0]
    t = may.hoi('trung-tam', 'SELECT vai_he_thong,hoat_dong,ten FROM tai_khoan WHERE id=?', a.id)[0]
    n = may.hoi('trung-tam', "SELECT COUNT(*) n FROM tai_khoan WHERE vai_he_thong='chu' AND gioi='nu' AND ten='Đổi tên'")[0]['n']
    ok('T6', 'tự sửa hồ sơ kèm vai Chủ, mã người khác: không ăn', t['vai_he_thong'] == 'thanh_vien' and t['hoat_dong'] == 1 and t['ten'] != 'Đổi tên' and not n, (s0, t))
    cu = dict(ns_db(may).execute('SELECT * FROM nhan_vien WHERE tai_khoan_id=?', (a.id,)).fetchone())
    a.p('/tt/api/ns/ho-so/toi', sdt='0900000001', phong_id=1, quan_ly_id=None, chuc_danh='Giám đốc', phep_nam=99, tai_khoan_id=b.id, cham=0, luong=10**9, id=1)
    moi = dict(ns_db(may).execute('SELECT * FROM nhan_vien WHERE tai_khoan_id=?', (a.id,)).fetchone())
    ok('T6', 'tự sửa liên hệ kèm chức danh, phép, phòng: chỉ số điện thoại đổi', {k for k in cu if cu[k] != moi[k]} <= {'sdt', 'sua'}, {k for k in cu if cu[k] != moi[k]})
    hai = b_id_du_an(may, b)
    a.p(AC + 'khach/luu', id=c[0], name='Khách thử', phone=c[1], owner_id=hai, user_id=hai, created='2001-01-01', trong_kho=1, updated='2001-01-01')
    k = may.hoi('an-cung', 'SELECT owner_id,created,trong_kho FROM customers WHERE id=?', c[0])[0]
    ok('T6', 'sale lưu khách kèm người phụ trách khác, ngày tạo khác: không ăn', k['owner_id'] == b_id_du_an(may, a) and k['created'] > '2020' and not k['trong_kho'], k)


def chu_id(may):
    return may.hoi('trung-tam', "SELECT id FROM tai_khoan WHERE vai_he_thong='chu' ORDER BY id LIMIT 1")[0]['id']


def b_id_du_an(may, n):
    return may.hoi('trung-tam', "SELECT t.nguoi_id FROM thanh_vien t JOIN du_an d ON d.id=t.du_an_id WHERE d.ma='an-cung' AND t.tai_khoan_id=?", n.id)[0]['nguoi_id']


def nguoi_ngoai(may, chu, a, b, d, rt, dau):
    """D không ở trong cuộc trò chuyện, không dính tới việc và hồ sơ của A: gọi mọi API với mã của A, không câu trả lời nào được có dấu bí mật."""
    mat = 'TUYETMAT' + dau
    pid = a.p('/tt/api/tc/rieng', nguoi=b.id)[1]
    phong = may.hoi('trung-tam', 'SELECT phong_id FROM tc_tv WHERE tk_id=? ORDER BY phong_id DESC LIMIT 1', a.id)[0]['phong_id']
    khoa = 'khoa' + secrets.token_hex(8)
    r = nhieu(15, lambda i: a.p('/tt/api/tc/gui', p=phong, nd=mat, khoa=khoa)[0])
    ds = may.hoi('trung-tam', 'SELECT id FROM tc_tin WHERE phong_id=? AND nd=?', phong, mat)
    ok('T3', 'gửi lại một tin 15 lần cùng lúc chỉ ra một tin', len(ds) == 1, (len(ds), sorted(set(r)), pid))
    han = (dt.date.today() + dt.timedelta(days=3)).isoformat()
    s, v = chu.p('/tt/api/viec', ten='Việc ' + mat, xong_khi='Xong ' + mat, han=han, uu=False, duyet=True, ai=a.id)
    vi = may.hoi('trung-tam', 'SELECT id FROM giao_viec WHERE ten=?', 'Việc ' + mat)
    ok('?', 'dựng được tin, việc, hồ sơ có dấu bí mật', len(ds) == 1 and len(vi) == 1 and a.p('/tt/api/ns/ho-so/toi', dia_chi='Phố ' + mat)[0] == 200, (s, v))
    tin, viec = ds[0]['id'] if ds else 0, vi[0]['id'] if vi else 0
    nv = ns_db(may).execute('SELECT id FROM nhan_vien WHERE tai_khoan_id=?', (a.id,)).fetchone()['id']
    bo = [dict(p=phong, id=tin, tin=tin, goc=tin, quanh=tin, phong=phong, nguoi=a.id, ai=a.id, nv=nv), dict(id=viec, viec=viec, p=tin, nv=nv, cha=viec), dict(id=nv, nv=nv, p=phong),
          dict(id=phong, p=phong), dict(q=mat, p=phong), dict(q=mat)]
    get = [p for m, p, *_ in rt if m == 'GET' and not any(p.endswith(x) or x in p for x in TRANH) and p != '/tt/api/tc/cho']
    kq = song([lambda p=p, q=q: (p, goi(d.tk, 'GET', p + '?' + B.urlencode(q))) for p in get for q in bo])
    doc = sum(mat.encode() in goi(a.tk, 'GET', p + '?' + B.urlencode(bo[0]))[1] for p in ('/tt/api/tc/tin', '/tt/api/tc/phong'))
    lo = sorted({p for p, x in kq if mat.encode() in x[1]})
    ok('T4', f'người ngoài gọi {len(kq)} lượt đọc bằng mã của người khác, không lộ gì', doc and not lo, (doc, lo))
    hong = sorted({(p, x[0]) for p, x in kq if x[0] >= 500})
    ok('T7', 'các lượt đọc đó không làm phần mềm lỗi', not hong, hong)

    def chup():
        return [may.hoi('trung-tam', q, i) for q, i in (('SELECT id,nd,sua,xoa FROM tc_tin WHERE phong_id=?', phong), ('SELECT tk_id,truong,ra FROM tc_tv WHERE phong_id=? ORDER BY tk_id', phong),
                ('SELECT ten,an FROM tc_phong WHERE id=?', phong), ('SELECT * FROM giao_viec WHERE id=?', viec), ('SELECT * FROM giao_viec_tep WHERE viec_id=?', viec),
                ('SELECT * FROM tc_ghim WHERE phong_id=?', phong), ('SELECT * FROM tc_icon WHERE tin_id=?', tin))] + [[dict(x) for x in ns_db(may).execute('SELECT * FROM nhan_vien WHERE id=?', (nv,))]]
    truoc = chup()
    post = [p for m, p, *_ in rt if m == 'POST' and not any(p.endswith(x) or x in p for x in TRANH)]
    them = dict(nd='bị sửa', ten='bị sửa', ly_do='thử', viec='them', buoc='nhan', icon='👍', han=han, xong_khi='bị sửa', link='https://vi-du.vn', khoa='khoa' + secrets.token_hex(8), ngay=han, xong=True)
    kq = song([lambda p=p, q=q: (p, d.p(p, **{**them, **q})) for p in post for q in bo[:4] + [dict(p=phong, ids=[tin], tin=tin, id=tin, nguoi=[d.id]), dict(id=viec, viec='xoa', cha_id=viec, phoi=[d.id], ai=d.id)]])
    sau = chup()
    dem = {}
    for p, x in kq:
        if p == '/tt/api/phong-claude/nhip':
            continue  # đường này nhận bằng khóa riêng, thiếu khóa thì trả 401 dù đang đăng nhập
        dem[x[0]] = dem.get(x[0], 0) + 1
    print('người ngoài ghi, mã trả về:', dem)
    # đường báo tiến độ của Claude đòi khóa riêng, không nhận phiên đăng nhập: ở đó phải luôn bị từ chối, 401 ở mọi đường khác vẫn là hỏng
    nhip = [x[0] for p, x in kq if p == '/tt/api/phong-claude/nhip']
    ok('T4', 'có phiên đăng nhập mà không có khóa thì không báo tiến độ được', set(nhip) <= {401, 429}, nhip)
    ok('?', 'người ngoài vẫn đang đăng nhập trong suốt lượt ghi', not dem.get(401) and dem.get(429, 0) < len(kq) / 5, dem)
    ok('T4', f'người ngoài gọi {len(kq)} lượt ghi bằng mã của người khác, không đổi được gì', truoc == sau, [(x, y) for x, y in zip(truoc, sau) if x != y][:2])
    lo = sorted({p for p, x in kq if mat in json.dumps(x[1], ensure_ascii=False)})
    ok('T4', 'câu trả lời của các lượt ghi đó cũng không lộ', not lo, lo)
    return [(p, x[0]) for p, x in kq if x[0] >= 500]


def di_dang(may, chu, d, rt, rt_da, san):
    lon = 10**400
    than = [b'[' * 100_000, b'{"a":' * 50_000, b'[1,2]', b'null', b'"x"', b'{"id":NaN}', b'\xff\xfe\x00', b'{"id":1e999}', b'']
    r = [goi(d.tk, 'POST', p, raw=t)[0] for t in than for p in ('/tt/api/tc/gui', AC + 'khach/luu')]
    ok('T7', 'thân lệnh dị dạng, lồng 100.000 lớp: trả lỗi gọn', all(400 <= x < 500 for x in r), r)
    khoa = set()  # mọi tên trường mà mã có đọc từ lệnh gửi lên, trường mới tự vào
    for g_, _, fs in os.walk(may.goc):
        for f in fs if any(x in g_ for x in ('trung_tam', 'crm', 'du_an')) else ():
            if f.endswith('.py'):
                khoa |= set(re.findall(r"(?:\bb|body)(?:\.get\(|\[)'([a-z_]+)'", open(os.path.join(g_, f), encoding='utf-8').read()))
    khoa -= {'xem'}
    kieu = {'số khổng lồ': int('9' * 300), 'âm': -1, 'danh sách': [[]], 'từ điển': {'a': {}}, 'chữ rác': '\x00\ud800\u202e<x>', 'rỗng': None, 'đúng sai': True, 'thập phân': 1.5}
    ds = [('POST', p) for m, p, *_ in rt if m == 'POST' and not any(p.endswith(x) or x in p for x in TRANH)] + [('POST', AC + p[5:]) for m, p, *_ in rt_da if m == 'POST' and not any(x in p for x in ('logout', 'login', 'nguon'))]
    kq = song([lambda p=p, t=t, v=v: (p, t, goi(d.tk, 'POST', p, {k: v for k in khoa})[0]) for _, p in ds for t, v in kieu.items()])
    # Vai cao nhất, chỉ gửi kiểu không bao giờ hợp lệ nên không lệnh nào có tác dụng
    kq += song([lambda p=p, t=t: (p, 'Chủ, ' + t, goi(chu.tk, 'POST', p, {k: kieu[t] for k in khoa})[0]) for _, p in ds for t in ('danh sách', 'từ điển')])
    kq += song([lambda p=p, k=k: (p, 'Chủ, riêng ' + k, goi(chu.tk, 'POST', p, {k: [[]]})[0]) for _, p in ds for k in ('viec', 'loai', 'khoa', 'kieu', 'tt', 'vai')])
    g = [p for m, p, *_ in rt if m == 'GET' and p != '/tt/api/tc/cho' and not any(x in p for x in TRANH)] + [AC + p[5:] for m, p, *_ in rt_da if m == 'GET']
    qs = ('id=9' + '9' * 300, 'id=-1&p=-1&ngay=x&thang=x&trang=-5', 'id=%00%FF&q=%00%22%27%25&ma=../../x', 'tu=9999-99-99&den=0000-00-00&thang=2026-13&ngay=2026-02-31&trang=99999999999999999999')
    kq += song([lambda p=p, q=q: (p, q[:25], goi(chu.tk, 'GET', p + '?' + q)[0]) for p in g for q in qs])
    hong = sorted({x for x in kq if x[2] >= 500 and x[2] != 503})
    # hai đường này không nhận phiên đăng nhập mà đòi khóa riêng, nên 401 ở đó là đúng; bộ xem_tu_xa_kiem.py, phong_claude_kiem.py thử riêng
    dem = {n: sum(x[2] // 100 == n for x in kq) for n in (2, 4, 5)} | {401: sum(x[2] == 401 and x[0] not in ('/tt/api/so-loi/tu-xa', '/tt/api/so-yeu-cau/tu-xa', '/tt/api/so-yeu-cau/tu-xa/anh', '/tt/api/phong-claude/nhip') for x in kq), 429: sum(x[2] == 429 for x in kq)}
    print('dữ liệu sai kiểu, mã trả về:', dem)
    ok('?', 'các lượt thử tới được phần xử lý, không dừng ở cửa đăng nhập hay chống dồn dập', dem[401] == 0 and dem[429] < len(kq) / 5, dem)
    ok('T7', f'{len(kq)} lượt dữ liệu sai kiểu, không lượt nào làm phần mềm lỗi', not hong and not san, (len(hong), hong[:12], san[:5], lon > 0))
    ck = f'Cookie: hp{B.CONG}={d.tk}\r\nX-CRM: 1\r\nHost: x\r\n'.encode()
    r = {'hai độ dài': tho(b'POST /tt/api/tc/gui HTTP/1.1\r\n' + ck + b'Content-Length: 2\r\nContent-Length: 40\r\n\r\n{}'),
         'chunked': tho(b'POST /tt/api/tc/gui HTTP/1.1\r\n' + ck + b'Transfer-Encoding: chunked\r\n\r\n0\r\n\r\n'),
         'độ dài âm': tho(b'POST /tt/api/tc/gui HTTP/1.1\r\n' + ck + b'Content-Length: -5\r\n\r\n'),
         'khai 9 tỉ byte': tho(b'POST /tt/api/tc/gui HTTP/1.1\r\n' + ck + b'Content-Length: 9000000000\r\n\r\n{}'),
         'tiêu đề 200 KB': tho(b'GET / HTTP/1.1\r\nHost: x\r\nX-A: ' + b'a' * 200_000 + b'\r\n\r\n'),
         'xuống dòng trong đường dẫn': tho(b'GET /%0d%0aSet-Cookie:%20a=b HTTP/1.1\r\nHost: x\r\n\r\n')}
    ok('T7', 'yêu cầu sai chuẩn HTTP bị từ chối ngay, không treo', all(v == '' or re.search(r' 4\d\d', v) for v in r.values()), r)
    cham = []
    try:
        for _ in range(60):
            s = socket.create_connection(('127.0.0.1', B.CONG), timeout=5)
            s.sendall(b'GET / HTTP/1.1\r\nHost: x\r\nX-')
            cham.append(s)
        z = time.perf_counter()
        m = [chu.g(AC + 'me')[0] for _ in range(5)]
        z = time.perf_counter() - z
    finally:
        for s in cham:
            s.close()
    ok('T7', '60 kết nối gửi nhỏ giọt vẫn không chặn được người khác', m == [200] * 5 and z < 5, (m, round(z, 2)))


def ngat_giua_chung(may, c, don):
    """Tắt ngang cả cây tiến trình lúc đang ghi đơn, rồi đọc thẳng tệp dữ liệu."""
    xong = []

    def ghi(i):
        for j in range(30):
            try:
                xong.append(don(c, ma_gui=f'ngat{c[0]}x{i}x{j}')[1].get('id'))
            except (OSError, http.client.HTTPException):
                return
    with B.cf.ThreadPoolExecutor(7) as ex:
        for i in range(6):
            ex.submit(ghi, i)
        time.sleep(1.2)
        if os.name == 'nt':
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(may.p.pid)], capture_output=True)  # đúng máy mẫu do bài này mở
        else:
            may.p.kill()
    may.p.wait(20)
    time.sleep(1)
    con = sqlite3.connect(os.path.join(may.dl, 'an-cung', 'crm.db'))
    toan = con.execute('PRAGMA integrity_check').fetchone()[0]
    do = con.execute('SELECT COUNT(*) FROM orders o WHERE o.customer_id=? AND NOT EXISTS(SELECT 1 FROM don_dong d WHERE d.order_id=o.id)', (c[0],)).fetchone()[0]
    co = {r[0] for r in con.execute('SELECT id FROM orders WHERE customer_id=?', (c[0],))}
    con.close()
    da = {i for i in xong if i}
    ok('T8', 'tắt ngang lúc đang ghi: tệp lành, không đơn nửa vời, đơn đã báo xong thì còn đủ', toan == 'ok' and not do and da and da <= co, (toan, do, len(da), len(da - co)))


def main():
    a = sys.argv[1:]
    tam = a.pop(a.index('--tam') + 1)
    may = B.May([x for x in a if x != '--tam'][0], tam)
    t0 = time.time()
    try:
        chu, n1, n2, d, mk, dau = nen_thu(may)
        rt, rt_da = B.lay_route(may, 'tt'), B.lay_route(may, 'an-cung')
        mat_khau_yeu(chu, n1, mk, dau)
        c, don = cung_luc(may, chu, n1, n2)
        thua_truong(may, chu, n1, n2, c)
        san = nguoi_ngoai(may, chu, n1, n2, d, rt, dau)
        di_dang(may, chu, d, rt, rt_da, san)
        cua_la.ke_do(B, chu, n1, d)
        ngat_giua_chung(may, c, don)
    finally:
        may.dung()
    for dat, ma, ten, ct in sorted(B.kq, key=lambda k: not k[0]):
        print('ĐẠT  ' if dat else f'HỎNG  {ma}', ten, '' if dat else '| ' + ct)
    hong = sum(not k[0] for k in B.kq)
    if B.LAI:
        print(f'Windows cắt ngang {len(B.LAI)} lượt, đã gọi lại:', *sorted(set(B.LAI))[:5])
    print(f'\n{len(B.kq) - hong} đạt, {hong} hỏng, {time.time() - t0:.0f} giây')
    ket_qua.luu('tan_cong', may.goc, B.kq)
    sys.exit(min(hong, 100))


if __name__ == '__main__':
    main()
