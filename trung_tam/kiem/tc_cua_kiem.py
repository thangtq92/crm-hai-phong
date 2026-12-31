"""Khóa hpa_ của Trợ lý chuyên môn qua cửa vào từ máy cloud ở nước ngoài khi đang chặn máy quét và chặn ngoài Việt Nam. Chủ dự án duyệt 01/01/2027.
Chỉ đúng khóa, đúng dự án, đúng một đường, GET và POST. Mọi thứ khác vẫn bị chặn ở cửa. Chạy: python -X utf8 -B trung_tam/kiem/tc_cua_kiem.py"""
import datetime as dt
import http.client
import json
import os
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

TAM = tempfile.mkdtemp(prefix='tc-cua-')
DAI = os.path.join(TAM, 'dai.dat')
with open(os.path.join(TAM, 'bia.txt'), 'w', encoding='ascii') as f:
    f.write('2|apnic|20261228|2|19830613|20261227|+1000\napnic|*|ipv4|*|2|summary\napnic|VN|ipv4|203.0.113.0|256|20100705|allocated\napnic|CN|ipv4|192.0.2.0|256|20100705|allocated\n')
r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'dai-viet-nam.py'), os.path.join(TAM, 'bia.txt'), '--ra', DAI, '--thu'], capture_output=True, text=True, encoding='utf-8')
assert r.returncode == 0, r.stderr
os.environ |= {'HP_DAI_NUOC': DAI, 'HP_PROXY': '1'}
X, P, R = '/api/dv/tc/tu-xa', '/api/dv/tc/cong/phien', 'X-Tro-Ly-Key'
ng = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()  # noqa: E731


def cloud(cong, d, *dau, method='GET', than=None, ip='45.9.9.9'):
    """Máy cloud tự khai tên curl. dau: các cặp (tên dòng, giá trị), gửi lặp được. -> (mã, dữ liệu)"""
    c = http.client.HTTPConnection('127.0.0.1', cong, timeout=15)
    b = json.dumps(than).encode() if than is not None else b''
    try:
        c.putrequest(method, d)
        for k, v in (('X-Forwarded-For', ip), ('X-Forwarded-Proto', 'https'), ('User-Agent', 'curl/8.5.0'), *((('X-CRM', '1'), ('Content-Type', 'application/json'), ('Content-Length', str(len(b)))) if method == 'POST' else ()), *dau):
            c.putheader(k, v)
        c.endheaders(b or None)
        r = c.getresponse()
        s = r.read()
        try:
            return r.status, json.loads(s)
        except ValueError:
            return r.status, None
    finally:
        c.close()


with May(8763) as m:
    kt, chu = m.kt, m.nguoi('chu')
    for ma in ('khach-a', 'khach-b'):
        r = chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': ma, 'ten': f'Dự án {ma}', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': chu.get('/tt/api/toi')[1]['user']['id'], 'kem_toi': True,
                                           'giai_doan': [{'ten': 'Nền tảng', 'tu': ng(-9), 'den': ng(60)}], 'hang_muc': [{'ten': 'Việc mẫu', 'gd': 0}], 'cau_cam': [], 'nguoi': []})
        kt('tạo dự án ' + ma, r[0] == 200, r)
    tao = lambda ma: chu.post(f'/{ma}{P}', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']  # noqa: E731
    k, k2 = tao('khach-a'), tao('khach-b')
    kt('nối lịch qua Trung tâm: phải đúng mật khẩu', [chu.post(f'/khach-a{P}', {'viec': 'noi', 'mat_khau': mk, 'dia_chi': 'https://api.anthropic.com/v1/claude_code/routines/trig_01Thu234/fire', 'khoa': 'sk-ant-' + 'a' * 30})[0] for mk in ('sai', m.mk)] == [400, 200])
    kt('bỏ nối', chu.post(f'/khach-a{P}', {'viec': 'cat', 'mat_khau': m.mk})[0] == 200)
    chu.post('/khach-a/api/dv/tc/skill', {'ma': 'viet', 'ten': 'Viết', 'huong_dan': 'Viết ngắn', 'ctx': []})
    i = [chu.post('/khach-a/api/dv/tc/luot', {'skill': 'viet', 'de': f'Bài {n}', 'dau_vao': {}, 'so_luong': 2, 'cong_lam': 'phien', 'cong_kiem': 'phien'})[1]['id'] for n in (1, 2)]
    p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p if os.path.exists(p) else os.path.join(m.tam, 'trung-tam', 'nhan-su.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    kt('bật chặn máy quét và chặn ngoài Việt Nam', [q.post('/tt/api/cai-dat-ht', {'khoa': o, 'gia_tri': 2})[0] for o in ('chan_may', 'chan_nuoc')] == [200, 200])

    A, B = f'/khach-a{X}', f'/khach-b{X}'
    g = lambda d, *dau, **kw: cloud(m.cong, d, *dau, **kw)  # noqa: E731
    r = g(A + f'?luot={i[1]}', (R, k), ('Authorization', 'Bearer hpy_' + 'a' * 43))
    kt('đúng khóa ở dòng riêng thì qua cửa, dù Authorization mang khóa khác', r[0] == 200 and [v['id'] for v in r[1]['ds']] == [i[1]], r)
    kt('mã lượt sai dạng thì báo, không trả việc của lượt khác', g(A + '?luot=abc', (R, k))[0] == 400)
    kt('đúng khóa ở Authorization cũng qua', g(A, ('Authorization', 'Bearer ' + k))[0] == 200)
    kt('nộp được kết quả từ cloud', g(A, (R, k), method='POST', than={'id': i[1], 'buoc': r[1]['ds'][0]['buoc'], 'ket_qua': 'Bài làm. ' * 3000}) == (200, {'ok': True}))
    kt('nộp vào bước không chờ thì dự án từ chối', g(A, (R, k), method='POST', than={'id': i[1], 'buoc': r[1]['ds'][0]['buoc'], 'ket_qua': 'Đè'})[0] == 404)
    kt('khóa dự án này không mở dự án kia', [g(B, (R, k))[0], g(A, (R, k2))[0], g(B, (R, k2))[0]] == [403, 403, 200])
    kt('gửi lặp dòng khóa thì chặn', [g(A, (R, k), (R, k))[0], g(A, ('Authorization', 'Bearer ' + k), ('Authorization', 'Bearer ' + k))[0]] == [403] * 2)
    kt('đường khác, dự án lạ vẫn bị chặn ở cửa', [g(d, (R, k), ('Authorization', 'Bearer ' + k))[0] for d in ('/', '/admin', '/khach-a/', '/khach-a/api/me', '/khach-a/api/dv/tc/tong', '/khach-a/api/dv/tc/cong/phien', A + '/', A + '/x', '/khong-co' + X, X, '/tt/api/toi', '/tt/api/so-yeu-cau/tu-xa')] == [403] * 12)
    kt('lệnh ghi ở đường khác vẫn bị chặn', [g(d, (R, k), method='POST', than={})[0] for d in ('/khach-a/api/dv/tc/luot/duyet', '/khach-a/api/dv/tc/cong/phien', '/tt/api/vao')] == [403] * 3)
    kt('không khóa, khóa sai dạng thì chặn ở cửa', [g(A)[0], g(A, (R, 'hpa_ngan'))[0], g(A, method='POST', than={})[0]] == [403] * 3)
    kt('dò khóa bịa thì luôn bị chặn', {g(A, (R, 'hpa_' + 'q' * 43), ip='45.9.8.8')[0] for _ in range(14)} <= {403, 429})
    kt('cùng địa chỉ đó, khóa đúng đã dùng vẫn vào được', g(A, (R, k), ip='45.9.8.8')[0] == 200)
    n = c.execute("SELECT COUNT(*) FROM nhat_ky WHERE viec='Khóa phiên trợ lý'").fetchone()[0]
    kt('dùng từ ngoài nước có ghi nhật ký, mỗi dự án mỗi nơi mỗi ngày một dòng', n == 3, n)
    kt('bỏ khóa thì cửa đóng ngay', q.post(f'/khach-a{P}', {'viec': 'bo', 'mat_khau': m.mk})[0] == 200 and g(A, (R, k))[0] == 403)
    kt('chặn tay một địa chỉ thì khóa đúng cũng không vào', q.post('/tt/api/cua-vao/them', {'loai': 'cam', 'dai': '45.9.9.9', 'ngay': 7, 'ghi': 'thử', 'chac': True})[0] == 200 and g(B, (R, k2))[0] == 403 and g(B, (R, k2), ip='45.9.7.7')[0] == 200)
