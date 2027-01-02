"""Kiểm đội đã đọc việc vừa giao chưa: quá giờ không đọc thì về Chờ đội nhận kèm đúng một chuông, đúng phiên đọc thì có giờ, không chắc thì chỉ báo.
api.anthropic.com là máy giả trên máy này, không gọi thật. Giả quá giờ bằng cách lùi cột gui trong kho tạm. Chạy: python -X utf8 -B trung_tam/kiem/yc_nhan_kiem.py"""
import datetime as dt
import json
import logging
import os
import sqlite3
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PHIEN = []  # mã phiên trả lần lượt cho từng lần giao


class Gia(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))
        than = json.dumps({'type': 'routine_fire', 'claude_code_session_id': PHIEN.pop(0)}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(than)))
        self.end_headers()
        self.wfile.write(than)


gia = ThreadingHTTPServer(('127.0.0.1', 0), Gia)
threading.Thread(target=gia.serve_forever, daemon=True).start()
# Vòng nền của máy chủ thử không tự soi: bài này gọi soi() đúng lúc cần
os.environ.update(HP_GIAO_DOI_GOC=f'http://127.0.0.1:{gia.server_port}', HP_NS_KIEM='1', HP_TB_NHIP='3600')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
G, D, X = '/tt/api/so-yeu-cau/giao-doi', '/tt/api/so-yeu-cau/duyet', '/tt/api/so-yeu-cau/tu-xa'
CHUNG = 'https://claude.ai/code'

with May(8763) as m:
    kt = m.kt
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'))
    from trung_tam import goi_thue, nen, thong_bao, yc_duyet as Y, yc_nhan as N  # noqa: E402
    nen.DB_PATH = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(nen.DB_PATH, timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q, a = m.nguoi('quyetthang'), m.nguoi('a')
    q.post(G, {'viec': 'luu', 'dia_chi': 'https://api.anthropic.com/v1/claude_code/routines/trig_01ThuNghiem234/fire', 'khoa': 'sk-ant-' + 'oat01-' + 'KhoaGiaDeKiem_-7788', 'mat_khau': m.mk})
    khoa = q.post('/tt/api/so-yeu-cau/khoa', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    CU = '2026-12-22T08:00:00'

    def them(*ids):
        for i in ids:
            c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi) VALUES(?,?,'tay',?,'hang',?,?)", (i, f'nh{i}', f'Việc thử {i}', CU, CU))

    def giao(phien, *ids):
        them(*ids)
        PHIEN.append(phien)
        ma, r = q.post(G, {'viec': 'giao', 'ids': list(ids)})
        assert ma == 200, r
        return r['phien']

    def lui(phut, *ids):
        for i in ids:
            c.execute('UPDATE yc_muc SET gui=? WHERE id=?', ((dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds'), i))

    def doc(noi=None, k=None):
        """Một máy đọc việc bằng khóa k, tự khai noi."""
        return q.goi('GET', X, dau={'Authorization': 'Bearer ' + (k or khoa), **({'X-CRM-Noi': noi} if noi is not None else {})})

    dong = lambda i: q.get(f'{D}?ma=YC-{i}')[1]['ds'][0]  # noqa: E731
    o = lambda i: (lambda r: (r['tt'], r['nhan']))(dong(i))  # noqa: E731
    chuong = lambda ai=q: [t for t in ai.get('/tt/api/tb?moi=100')[1]['ds'] if t['loai'] == 'yc_giao']  # noqa: E731
    la_gio = lambda v: v[:2] == '20' and len(v) == 19  # noqa: E731

    # ---------- Không ai đọc ----------
    giao('session_01Khong1', 90001, 90002)
    kt('vừa giao thì chờ đội đọc', o(90001) == ('gui', ''), o(90001))
    lui(14, 90001, 90002)
    N.soi()
    kt('dưới 15 phút thì giữ nguyên', o(90001) == ('gui', '') and not chuong())
    lui(16, 90001, 90002)
    for _ in range(3):
        N.soi()
    r, t = dong(90001), chuong()
    kt('quá 15 phút không ai đọc: về Chờ đội nhận, hết link, giữ chỗ trong hàng', (r['tt'], r['gui'], r['phien'], r['nhan'], r['doi']) == ('hang', '', '', '', CU), r)
    kt('đúng một chuông cho cả hai việc dù soi nhiều lần', len(t) == 1 and '2 việc' in t[0]['tieu'] and 'YC-90001, YC-90002' in t[0]['tieu'] and t[0]['duong'] == 'so-yeu-cau?tab=duyet&ngan=hang', t)
    kt('chưa từng bị từ chối khóa thì nói phiên không đọc việc', 'quá 15 phút không đọc việc' in t[0]['nd'], t)
    kt('người khác không có chuông', not chuong(a))
    ls = [x for x in q.get(D + '/lich-su?moi=100&ngan=hang')[1]['ds'] if x['ma'] == 'YC-90001']
    kt('lịch sử có đúng một dòng, không tên người', len(ls) == 1 and (ls[0]['tu'], ls[0]['den'], ls[0]['boi'], ls[0]['boi_ten']) == ('gui', 'hang', None, None), ls)
    kt('nhật ký có dòng tự đưa về', c.execute("SELECT COUNT(*) FROM nhat_ky WHERE tai_khoan_id IS NULL AND chi_tiet LIKE 'Quá 15 phút%YC-90001, YC-90002'").fetchone()[0] == 1)

    # ---------- Bị từ chối khóa ----------
    giao('session_01Cam12345', 90003)
    sai, khoa = khoa, q.post('/tt/api/so-yeu-cau/khoa', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']  # máy còn cầm khóa cũ
    kt('khóa sai thì không đọc được', doc('lc|cloud|session_01Cam12345|May', sai)[0] == 401 and doc('lc|cloud||May', 'giu-cho')[0] == 401)
    kt('khóa sai thì không tính là đã đọc', o(90003) == ('gui', ''), o(90003))
    lui(16, 90003)
    N.soi()
    t = chuong()[0]
    kt('bị từ chối khóa: về hàng, chuông chỉ sang Kết nối và khóa', o(90003)[0] == 'hang' and 'YC-90003' in t['tieu'] and 'từ chối khóa đọc' in t['nd'] and 'Kết nối và khóa' in t['nd'], t)

    # ---------- Đúng phiên đọc ----------
    n = len(chuong())
    giao('cse_01Dung12345', 90010, 90011)
    giao('session_01Dung67890', 90012)
    dang = set(doc('lc|cloud|session_01LaLa9999|May')[1])
    kt('phiên khác đọc thì không đổi gì', [o(i) for i in (90010, 90012)] == [('gui', '')] * 2)
    kt('máy của người đọc thì không đổi gì', doc('lc|may||May')[0] == 200 and o(90010) == ('gui', ''))
    doc('lc|cloud|session_01Dung12345|May')
    doc('lc|cloud|cse_01Dung67890|May')
    kt('khai cse_ hay session_ đều khớp, cả lượt giao có giờ đọc', all(o(i)[0] == 'gui' and la_gio(o(i)[1]) for i in (90010, 90011, 90012)), [o(i) for i in (90010, 90011, 90012)])
    kt('đường đọc việc không đổi dạng trả về', dang == {'luc', 'tong', 'tu_giao_cho', 'chuyen', 'thu_tu', 'quyet', 'ds'} and 'nhan' not in json.dumps([list(v) for v in doc('lc|may||May')[1]['ds']]))
    gio = o(90010)[1]
    c.execute("UPDATE yc_muc SET nhan='2026-12-22T09:00:00' WHERE id=90010")
    doc('lc|cloud|session_01Dung12345|May')
    kt('đọc lại thì giữ giờ đọc đầu tiên', o(90010)[1] == '2026-12-22T09:00:00' and gio)
    lui(600, 90010, 90011, 90012)
    N.soi()
    kt('đã đọc thì không bao giờ bị đưa về', [o(i)[0] for i in (90010, 90011, 90012)] == ['gui'] * 3 and len(chuong()) == n)

    # ---------- Không chắc ----------
    giao('session_01Mo123456', 90020)
    giao('ma-la', 90021)
    kt('Claude không cho mã phiên thì link chung', dong(90021)['phien'] == CHUNG)
    doc()
    kt('máy không khai phiên đọc thì là chưa rõ', o(90020) == ('gui', 'mo'), o(90020))
    c.execute("UPDATE yc_muc SET nhan='' WHERE id=90021")  # như khi chưa máy nào đọc
    lui(16, 90020, 90021)
    for _ in range(3):
        N.soi()
    t = chuong()
    kt('chưa rõ thì giữ ngăn, báo đúng một lần, dặn xem phiên trước', [o(i) for i in (90020, 90021)] == [('gui', 'la')] * 2 and len(t) == n + 1 and t[0]['duong'].endswith('ngan=gui') and 'YC-90020, YC-90021' in t[0]['tieu'] and 'trước khi giao lại' in t[0]['nd'], t[:1])
    doc('sai|mau')
    kt('khai sai mẫu không xóa dấu đã báo', o(90020) == ('gui', 'la'))
    doc('lc|cloud|session_01Mo123456|May')
    kt('sau đó đúng phiên đọc thì có giờ', la_gio(o(90020)[1]), o(90020))
    # Phiên đọc trước lúc CRM ghi xong link: dấu chỉ còn ở nơi dùng khóa
    giao('session_01Som123456', 90022)
    doc('lc|cloud|session_01Som123456|MaySom')
    c.execute("UPDATE yc_muc SET nhan='' WHERE id=90022")
    lui(16, 90022)
    N.soi()
    kt('phiên đã dùng được khóa thì không đưa về, chỉ báo chưa rõ', o(90022) == ('gui', 'la'), o(90022))
    # Phiên đã báo tiến độ
    for i, ma in ((90023, 'session_01Bao12345'), (90024, 'cse_01Bao67890')):
        giao(ma, i)
        c.execute("INSERT INTO pc_phien VALUES(?,'x','chay',1,0,1,?,?)", (ma, nen.bay_gio(), nen.bay_gio()))
        lui(16, i)
    n = len(chuong())
    N.soi()
    kt('phiên đã báo tiến độ thì coi là đã đọc, không chuông', all(o(i)[0] == 'gui' and la_gio(o(i)[1]) for i in (90023, 90024)) and len(chuong()) == n, [o(i) for i in (90023, 90024)])

    # ---------- Không theo dõi ----------
    them(90030)
    q.post(D, {'viec': 'gui', 'ids': [90030]})
    giao('session_01Xong12345', 90031)
    giao('session_01Nguoi1234', 90032)
    kt('chép lệnh tay thì không theo dõi', o(90030) == ('gui', 'bo'))
    lui(600, 90030, 90031, 90032)
    that, Y._da_xong = Y._da_xong, lambda: that() | {90031}
    cu = N._qua_han
    lan = []

    def chen(d, xong):  # người đổi ngăn đúng lúc máy vừa xem xong, chưa kịp giữ khóa ghi
        kq = cu(d, xong)
        lan.append(len(kq))
        if len(lan) == 1:
            q.post(D, {'viec': 'dat', 'ids': [90032], 'tt': 'tam'})
        return kq
    N._qua_han = chen
    N.soi()
    N._qua_han, Y._da_xong = cu, that
    kt('người vừa đổi ngăn thì máy không đè', lan == [1, 0] and o(90032)[0] == 'tam', (lan, o(90032)))
    kt('việc chép tay, việc sổ đã ghi xong giữ nguyên, không chuông', o(90030) == ('gui', 'bo') and c.execute('SELECT tt,nhan FROM yc_muc WHERE id=90031').fetchone() == ('gui', '') and len(chuong()) == n)
    goi_thue.LA_KHACH = True
    N.soi()
    goi_thue.LA_KHACH = False
    kt('máy khách thuê bỏ qua', o(90031) == ('gui', ''))
    N.soi()
    kt('bật lại thì soi như thường', o(90031)[0] == 'hang')

    # ---------- Giao lại, ghi hỏng, màn tự làm mới ----------
    PHIEN.append('session_01Lai1234567')
    q.post(G, {'viec': 'giao', 'ids': [90001]})
    c.execute("UPDATE yc_muc SET nhan='la' WHERE id=90001")
    q.post(D, {'viec': 'dat', 'ids': [90001], 'tt': 'hang'})
    kt('đưa lại vào hàng thì hết dấu cũ', o(90001) == ('hang', ''))
    c.execute("UPDATE yc_muc SET nhan='la' WHERE id=90001")
    kt('ghi tay đã thấy phiên thì theo dõi lại từ đầu', q.post(G, {'viec': 'da_giao', 'ids': [90001]})[0] == 200 and o(90001) == ('gui', ''))
    nhip = lambda: q.get('/tt/api/phong-lap-trinh/duyet/nhip')[1]['dau']  # noqa: E731
    dau = nhip()
    c.execute("UPDATE yc_muc SET nhan='la' WHERE id=90001")
    kt('dấu đọc việc đổi thì màn Duyệt việc tự làm mới', nhip() != dau)
    ghi, N.ghi = N.ghi, lambda: (_ for _ in ()).throw(sqlite3.OperationalError('database is locked'))
    c.execute("UPDATE yc_muc SET nhan='' WHERE id=90001")
    logging.disable(logging.CRITICAL)
    try:
        N.da_doc({}, [90001])
        kt('kho bận thì lượt đọc việc vẫn chạy', True)
    except sqlite3.Error as e:
        kt('kho bận thì lượt đọc việc vẫn chạy', False, e)
    logging.disable(logging.NOTSET)
    N.ghi = ghi

    # ---------- Nâng từ bản trước ----------
    c.execute('ALTER TABLE yc_muc DROP COLUMN nhan')
    lui(600, 90001)
    Y.khoi_tao()
    nhan = dict(c.execute("SELECT id,nhan FROM yc_muc WHERE id IN(90001,90032)"))
    kt('việc giao từ bản trước không bị theo dõi', nhan == {90001: 'bo', 90032: ''}, nhan)
    c.execute("UPDATE yc_muc SET nhan='' WHERE id=90001")
    Y.khoi_tao()
    kt('chỉ đặt một lần, lúc vừa thêm cột', o(90001) == ('gui', ''))

    # ---------- Đã cắm vào vòng chuông, câu trên màn khớp số ----------
    class Dung(Exception):
        pass
    da, lan = [], []

    def nghi(_):
        lan.append(1)
        if len(lan) > 1:
            raise Dung
    thong_bao._thu, nen.nghi = da.append, nghi
    try:
        thong_bao._vong()
    except Dung:
        pass
    kt('vòng chuông có gọi soi', N.soi in da)
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'yc-giao-doi.js'), encoding='utf-8') as f:
        man = f.read()
    kt('hộp sau khi giao không nói đội đã nhận, ghi đúng số phút', 'Đã mở phiên cho' in man and 'Đội đã nhận ${' not in man and f'Quá {N.HAN} phút' in man and f'sau {N.HAN} phút' in man)
    c.close()
