"""Khóa hpa_ của cổng Phiên Claude Code: mặc định đóng, tạo và bỏ bằng mật khẩu, chỉ đọc lệnh và nộp kết quả của đúng bước đang chờ ở cổng phiên. Không đọc lượt cổng khác, không sửa gì khác."""
import http.client
import json
import re

from kiem.dich_vu import sua_khai
from kiem.dv_tc import CHOT, CTX, NHAP, buoc, goi, gui
from kiem.tc_gia import MAT, bai_kiem

P = '/api/dv/tc/tu-xa'


def chi_dau(cong, khoa, dai, duong=P):
    """Gửi mỗi phần đầu, khai gói dài mà không gửi thân: máy chủ trả lời được nghĩa là đã từ chối trước khi đọc."""
    c = http.client.HTTPConnection('127.0.0.1', cong, timeout=10)
    try:
        c.putrequest('POST', duong)
        for k, v in (('X-CRM', '1'), ('Authorization', 'Bearer ' + khoa), ('Content-Length', str(dai))):
            c.putheader(k, v)
        c.endheaders()
        return c.getresponse().status
    finally:
        c.close()


def kiem(t):
    ok, ql, a, la = t.ok, t.ql, t.s1, t.la
    lay = lambda k, duong=P, method='GET', **b: la.goi(method, duong, b, dau={'Authorization': 'Bearer ' + k} if k else {})  # noqa: E731
    nop = lambda k, **b: lay(k, P, 'POST', **b)  # noqa: E731
    # Dấu nội dung mọi bảng trừ ba bảng được phép đổi khi nộp kết quả, và nhật ký
    bang = [r[0] for r in t.sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'") if r[0] not in ('sessions', 'nhip_bang', 'nhat_ky', 'settings', 'dv_tc_buoc', 'dv_tc_luot', 'dv_tc_vong', 'so_cho')]
    chup = lambda: {b: t.sql(f'SELECT * FROM "{b}"') for b in bang}  # noqa: E731

    ql.post('dv/tc/goi/nhap', goi=goi())
    ql.post('dv/tc/ctx', ma='mo-kin', cho_ai=1)
    ok('chưa tạo khóa thì cổng đóng', [lay(k)[0] for k in ('', 'hpa_' + 'a' * 43, 'x')] == [401] * 3 and gui(a, 'phien')[0] == 409)
    ok('sai mật khẩu thì không tạo', ql.post('dv/tc/cong/phien', viec='tao', mat_khau='sai')[0] == 400 and not ql.get('dv/tc/cong/phien')[1]['co'])
    r = ql.post('dv/tc/cong/phien', viec='tao', mat_khau=t.mk)[1]
    k = r['khoa']
    luu = t.sql("SELECT value FROM settings WHERE key='dv_tc_phien'")[0][0]
    ok('khóa đủ dài, máy chỉ giữ dấu băm, có hạn', re.fullmatch(r'hpa_[\w-]{43}', k) and k not in luu and k[4:] not in luu and r['han'], luu)
    ok('không đọc lại được khóa hay dấu băm', not any(c in json.dumps([ql.get('dv/tc/cong')[1], ql.get('dv/tc/cong/phien')[1], ql.get('nhat_ky')[1], ql.get('meta')[1]]) for c in (k, json.loads(luu)['bam'])))
    ok('chưa có việc thì danh sách trống', lay(k) == (200, {'ds': []}), lay(k))

    # Chỉ thấy bước cổng phiên đã tới lượt
    chep, i, hon = gui(a, 'chep', de='VIECCHEP')[1]['id'], gui(a, 'phien', de='Việc cho phiên')[1]['id'], gui(a, 'chep', 'phien', de='VIECHONHOP')[1]['id']
    d = lay(k)[1]['ds']
    ok('chỉ trả bước của cổng phiên đã tới lượt', [(x['id'], x['ten']) for x in d] == [(i, 'Người làm')], d)
    ok('KHÔNG ĐỌC ĐƯỢC lượt cổng khác', 'VIECCHEP' not in json.dumps(d) and 'VIECHONHOP' not in json.dumps(d) and set(d[0]) == {'id', 'de', 'buoc', 'dau', 'ten', 'lenh'}, d)
    ok('CỔNG PHIÊN: lệnh có bối cảnh thường, không có tệp nội bộ', 'Tải trọng 50 tấn' in d[0]['lenh'] and 'MOKIN' in d[0]['lenh'] and MAT not in d[0]['lenh'] and CTX[1]['ten'] not in d[0]['lenh'])
    ma = lambda v, k_: buoc(ql.get('dv/tc/luot/mot', id=v)[1], k_)['id']  # noqa: E731
    truoc, luot = chup(), t.sql('SELECT * FROM dv_tc_buoc ORDER BY id')
    xau = [dict(id=chep, buoc=ma(chep, 'lam')), dict(id=hon, buoc=ma(hon, 'lam')), dict(id=hon, buoc=ma(hon, 'soi_so')), dict(id=i, buoc=ma(chep, 'lam')), dict(id=chep, buoc=ma(i, 'lam')), dict(id=i, buoc=ma(i, 'chot')), dict(id=i, buoc=ma(i, 'may')), dict(id=99999, buoc=1), dict(id=i, buoc=99999)]
    kq = [nop(k, ket_qua='LEN LUT', **b) for b in xau]
    ok('KHÔNG NỘP ĐƯỢC vào lượt cổng khác, bước chưa tới, mã lạ; câu báo giống nhau', all(r_ == (404, {'loi': 'Không có bước này đang chờ'}) for r_ in kq), kq)
    ok('mã không phải số thì báo lỗi, không hỏng', nop(k, id='1 OR 1=1', buoc='x', ket_qua='x')[0] == 400 and nop(k, id=[1], buoc={}, ket_qua=1)[0] == 400 and nop(k)[0] == 404)
    ok('nộp sai không đổi gì trong dữ liệu', chup() == truoc and t.sql('SELECT * FROM dv_tc_buoc ORDER BY id') == luot)
    ok('không có khóa thì không nộp được', nop('', id=i, buoc=d[0]['buoc'], ket_qua='x')[0] == 401 and la.goi('POST', P, {}, dau={'Authorization': 'Bearer ' + k, 'X-CRM': '0'})[0] == 403)

    # Khóa không mở đường nào khác
    from crm.api_dv_tc import MAN  # noqa: F401 - nạp mọi đường của phần này
    from crm.core import ROUTES
    duong = sorted({(m, p) for m, p in ROUTES if p.startswith('/api/dv/') and p != P} | {('GET', '/api/meta'), ('GET', '/api/nhan_vien'), ('POST', '/api/nhan_vien/luu'), ('GET', '/api/nhat_ky'), ('GET', '/api/sao_luu')})
    ok('KHÓA KHÔNG MỞ đường nào khác của dự án', len(duong) > 20 and all(lay(k, p, m)[0] in (401, 404) for m, p in duong), [(m, p, lay(k, p, m)[0]) for m, p in duong if lay(k, p, m)[0] not in (401, 404)][:5])
    ok('chỉ dấu Authorization mới tính là khóa', la.goi('GET', P + '?khoa=' + k)[0] == 401 and la.goi('GET', P, dau={'Cookie': 'crm=' + k})[0] == 401 and la.goi('GET', P, dau={'Authorization': 'Bearer ' + k, 'X-Mau': '1'})[0] == 401)

    # Làm trọn một lượt qua khóa
    dai = NHAP + '\n' + 'Câu dài thêm cho đủ. ' * 4000
    ok('nhận kết quả dài hơn mức của đường mở thường', len(dai.encode()) > 60_000 and nop(k, id=i, buoc=d[0]['buoc'], ket_qua=dai) == (200, {'ok': True}))
    ok('khóa sai thì gói dài bị từ chối trước khi đọc', chi_dau(t.port, 'hpa_' + 'b' * 43, 50_000) == 401)
    ok('gói quá cỡ', chi_dau(t.port, k, 700_000) == 413)
    ok('nộp lần hai vào bước đã xong thì không ghi đè', nop(k, id=i, buoc=d[0]['buoc'], ket_qua='ĐÈ')[0] == 404 and buoc(ql.get('dv/tc/luot/mot', id=i)[1], 'lam')['md'].startswith('BANNHAP'))
    d = {x['ten']: x for x in lay(k)[1]['ds']}
    ok('hai người kiểm cùng tới lượt', set(d) == {'Kiểm số liệu và nguồn', 'Kiểm giọng, từ cấm, bảo mật'}, list(d))
    ok('kết quả kiểm sai dạng thì không nhận', nop(k, id=i, buoc=d['Kiểm số liệu và nguồn']['buoc'], ket_qua='tốt')[0] == 400)
    nop(k, id=i, buoc=d['Kiểm số liệu và nguồn']['buoc'], ket_qua=bai_kiem(96))
    con = lay(k)[1]['ds']
    ok('người kiểm còn lại không thấy bài của người kia', len(con) == 1 and 'NHANXET96' not in con[0]['lenh'])
    nop(k, id=i, buoc=con[0]['buoc'], ket_qua=bai_kiem(91))
    con = lay(k)[1]['ds']
    nop(k, id=i, buoc=con[0]['buoc'], ket_qua=CHOT)
    x = ql.get('dv/tc/luot/mot', id=i)[1]['luot']
    ok('làm xong thì chờ người duyệt, khóa không duyệt được', x['tt'] == 'cho_duyet' and x['diem'] == 91 and lay(k)[1]['ds'] == [], x)
    ok('trọn lượt chỉ đổi bảng của lượt đó', chup() == truoc and t.sql('SELECT COUNT(*) FROM dv_tc_buoc WHERE luot_id=? AND md<>?', chep, '') == [(0,)])

    # Hạn, đổi, bỏ, giới hạn
    t.sql("UPDATE settings SET value=json_set(value,'$.het','2026-01-01T00:00:00') WHERE key='dv_tc_phien'")
    ok('hết hạn thì đóng', lay(k)[0] == 401 and not next(c for c in ql.get('dv/tc/tong')[1]['cong'] if c['ma'] == 'phien')['san'])
    k2 = ql.post('dv/tc/cong/phien', viec='tao', mat_khau=t.mk)[1]['khoa']
    ok('tạo khóa mới thì khóa cũ hỏng', lay(k2)[0] == 200 and lay(k)[0] == 401)
    ok('gọi dồn thì bị chặn', 429 in [lay(k2)[0] for _ in range(70)])
    ok('bỏ khóa phải có mật khẩu, bỏ rồi thì đóng', ql.post('dv/tc/cong/phien', viec='bo', mat_khau='x')[0] == 400 and ql.post('dv/tc/cong/phien', viec='bo', mat_khau=t.mk)[0] == 200 and lay(k2)[0] in (401, 429))
    ma_ = [lay('hpa_' + 'c' * 43)[0] for _ in range(15)]
    ok('dò khóa thì bị chặn', set(ma_) <= {401, 429} and 429 in ma_, ma_)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
