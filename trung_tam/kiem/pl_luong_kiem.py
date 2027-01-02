"""Kiểm dòng chảy của thẻ Đầu vào: mỗi việc đúng một ngăn, số trên thẻ bằng số dòng khi bấm vào, đi trọn thêm > duyệt > giao > nhịp báo > vướng > chờ lên > đã lên, dấu chỉ đổi khi có gì đổi.
Máy Claude là máy giả trên máy này. Chạy: python -X utf8 -B trung_tam/kiem/pl_luong_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Gia(BaseHTTPRequestHandler):
    so = 0

    def log_message(self, *a):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))
        Gia.so += 1
        than = json.dumps({'claude_code_session_id': f'session_01Luong{Gia.so}'}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(than)))
        self.end_headers()
        self.wfile.write(than)


gia = ThreadingHTTPServer(('127.0.0.1', 0), Gia)
threading.Thread(target=gia.serve_forever, daemon=True).start()
os.environ.update(HP_GIAO_DOI_GOC=f'http://127.0.0.1:{gia.server_port}', HP_NS_KIEM='1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import lo_trinh as LT, nen, pl_chia, pl_dau_vao as V, pl_luong as L, pl_nhom as N, pl_nhom_quet as Q, so_loi, so_yeu_cau as S  # noqa: E402

P, D, G = '/tt/api/phong-lap-trinh', '/tt/api/so-yeu-cau/duyet', '/tt/api/so-yeu-cau/giao-doi'
CHINH = ['duyet', 'san', 'chep', 'dang', 'vuong', 'len']


def luc(phut=0):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def dong(ma, tt, hoi, duyet=(), phut=600):
    buoc = [{'ten': 'Nhận việc', 'luc': luc(phut)[:16]}, {'ten': 'Làm', 'luc': luc(phut - 60)[:16]}, {'ten': 'Lên bản', 'luc': luc(phut - 60)[:16] if tt == 'xong' else ''}]
    return {'id': ma, 'tt': tt, 'kieu': 'yeu_cau', 'hoi': hoi, 'luc': luc(phut)[:16], 'duyet': list(duyet), 'tien_trinh': buoc, 'xong_luc': luc(phut - 60)[:16] if tt == 'xong' else ''}


with May(0) as m:
    kt = m.kt
    p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p, timeout=10, isolation_level=None)
    a, chu = m.nguoi('a'), m.nguoi('chu')
    kt('người không giao việc cho Claude không hỏi dấu, không xem nhóm được', [n.get(P + d)[0] for n in (a, chu) for d in ('/dau-vao/nhip', '/nhom?ids=1', '/duyet/nhip')] == [403] * 6)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    q.post('/tt/api/so-yeu-cau/khoa', {'viec': 'tao', 'mat_khau': m.mk})
    q.post(G, {'viec': 'luu', 'dia_chi': 'https://api.anthropic.com/v1/claude_code/routines/trig_01ThuNghiem234/fire', 'khoa': 'sk-ant-' + 'oat01-' + 'KhoaGiaDeKiem_-7788', 'mat_khau': m.mk})
    khoa = q.post('/tt/api/phong-claude/khoa', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']

    def lat_het(duong):
        """Danh sách Đầu vào đủ mọi trang: một trang tối đa 100 dòng, sổ thật dài hơn thì phải lật hết."""
        r, t = q.get(duong)[1], 2
        while len(r['ds']) < r['tong'] and (them_ := q.get(f'{duong}&trang={t}')[1]['ds']):
            r['ds'], t = r['ds'] + them_, t + 1
        return r

    def xem(ngan='', them=''):
        return lat_het(f'{P}/dau-vao?ngan={ngan}&moi=100{them}')

    def khop(r):
        """Ba điều: mỗi việc một ngăn, tổng ngăn bằng tổng việc, số trên thẻ bằng số dòng khi bấm vào."""
        dem = {n['k']: n['so'] for n in r['ngan']}
        return len({v['ma'] for v in r['ds']}) == len(r['ds']) == r['tong'] == sum(dem.values()) and all(xem(k)['tong'] == n == len(xem(k)['ds']) for k, n in dem.items())

    def o(ma):
        return next((v for v in xem()['ds'] if v['ma'] == ma), None)

    # ---------- Trọn luồng, đi qua API thật ----------
    kt('chặng theo đúng thứ tự một chiều, các ngăn phụ đứng riêng', [n['k'] for n in xem()['ngan'] if n['chinh']] == CHINH and [n['k'] for n in xem()['ngan'] if not n['chinh']] == ['bo', 'sau', 'ma'])
    kt('bản đầu: ba điều đều đúng với sổ thật', khop(xem()))
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(77001,'pl77001','tay','Thêm nút tải ở bảng đơn hàng','moi',?)", (luc(5),))
    YC = 'YC-77001'
    kt('thêm: ở Chờ bạn duyệt', o(YC)['ngan'] == 'duyet' and khop(xem()))
    d0 = q.get(P + '/dau-vao/nhip')[1]['dau']
    q.post(D, {'viec': 'dat', 'ids': [77001], 'tt': 'hang', 'ly': '', 'lan': {}})
    kt('duyệt: sang Sẵn sàng giao, dấu đổi, màn mới mở đứng ở ngăn này', o(YC)['ngan'] == 'san' and q.get(P + '/dau-vao/nhip')[1]['dau'] != d0 and xem('tu')['dang_xem'] == 'san' and khop(xem()))
    kt('đánh dấu còn giao được thì trả lại, việc khác thì bỏ', xem('duyet', '&chon=77001,5,99')['chon'] == [77001])
    c.executemany("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(?,?,?,?,'moi',?)", [(i, f'pl{i}', n, f'Việc thử duyệt nhiều {i}', luc(4)) for i, n in ((77002, 'tay'), (77003, 'tay'), (77004, 'nv'))])
    kt('duyệt hàng loạt: chỉ giữ dấu việc còn chờ duyệt, bỏ việc đã duyệt và yêu cầu của nhân viên', sorted(xem('duyet', '&chon=77001,77002,77003,77004')['chon_duyet']) == [77002, 77003])
    kt('duyệt hàng loạt: người không có quyền bị từ chối', a.post(D, {'viec': 'dat', 'ids': [77002, 77003], 'tt': 'hang', 'ly': '', 'lan': {}})[0] == 403 and o('YC-77002')['ngan'] == 'duyet')
    kt('duyệt hàng loạt: một lần duyệt cả hai việc', q.post(D, {'viec': 'dat', 'ids': [77002, 77003], 'tt': 'hang', 'ly': '', 'lan': {}})[1]['so'] == 2 and {o('YC-77002')['ngan'], o('YC-77003')['ngan']} == {'san'} and khop(xem()))
    kt('duyệt hàng loạt: không duyệt trúng yêu cầu nhân viên chưa đọc', q.post(D, {'viec': 'dat', 'ids': [77004], 'tt': 'hang', 'ly': '', 'lan': {}})[0] == 400)
    c.execute('UPDATE yc_muc SET tt=\'loai\' WHERE id IN(77002,77003,77004)')
    ma, r = q.post(G, {'viec': 'giao', 'ids': [77001]})
    v = o(YC)
    kt('giao: sang Đội đang làm ngay, vừa giao nên tính là có tin, chưa có nhịp thì không bịa ai đang giữ', ma == 200 and (v['ngan'], v['song'], v['lam'], v['phien']) == ('dang', True, None, r['phien']) and khop(xem()), v)
    phien = r['phien'].rsplit('/', 1)[1]

    def bao(buoc, ten='[kiem-thu] Chạy bộ kiểm', ghi='', phut=0, tu=''):
        b = {'phien': [{'ma': phien, 'ten': 'Phiên thử', 'tt': 'chay', 'luc': luc()}], 'luong': [{'ma': 'l1', 'phien': phien, 'ten': ten, 'buoc': buoc, 'tu': tu or luc(phut), 'luc': tu or luc(phut), 'ghi': ghi}]}
        return q.goi('POST', '/tt/api/phong-claude/nhip', b, {'X-Nhip-Key': khoa})[0]
    kt('nhịp báo bước: hiện đúng agent và bước theo nhịp', bao('kiem') == 200 and o(YC)['lam'] == {'buoc': 'kiem', 'viec': 'Chạy bộ kiểm', 'ai': 'kiem-thu'} and o(YC)['song'] and xem()['song'] == 1, o(YC))
    tu = luc()  # giờ luồng đổi lần cuối: việc không đổi thì các nhịp sau vẫn báo giờ này
    bao('viet', 'Viết nút tải', tu=tu)
    kt('nhịp không ghi thẻ agent: có bước nhưng để trống người, không đoán', o(YC)['lam'] == {'buoc': 'viet', 'viec': 'Viết nút tải'}, o(YC))
    d1 = q.get(P + '/dau-vao/nhip')[1]['dau']
    time.sleep(1.1)  # qua giây khác: giờ phiên báo đổi, việc không đổi
    bao('viet', 'Viết nút tải', tu=tu)
    kt('nhịp báo lại y như cũ: dấu không đổi', q.get(P + '/dau-vao/nhip')[1]['dau'] == d1)
    bao('cho', ghi='Chờ bạn chọn màu')
    kt('vướng: sang Đang vướng, kèm câu đội báo', (o(YC)['ngan'], o(YC)['ghi']) == ('vuong', 'Chờ bạn chọn màu') and khop(xem()), o(YC))
    bao('xong')
    kt('đội làm xong: sang Chờ đưa lên', o(YC)['ngan'] == 'len' and khop(xem()), o(YC))
    bao('viet')
    c.execute('UPDATE pc_phien SET nhan=?', (luc(20),))
    c.execute('UPDATE yc_muc SET gui=? WHERE id=77001', (luc(25),))
    v = o(YC)
    kt('phiên im 20 phút: vẫn ở Đội đang làm nhưng không tính là có tin, có giờ tin cuối', (v['ngan'], v['song'], v['lam']) == ('dang', False, None) and v['tin'] <= luc(19) and xem()['song'] == 0 and q.get(P + '/dau-vao/nhip')[1]['dau'] != d1, v)

    # ---------- Chưa ai làm: quá 3 giờ không có phần mã hay tin mới ----------
    from trung_tam import pl_git  # noqa: E402
    ma_co = lambda nhanh, loi='', phut=1: json.dumps({'nhanh': nhanh, 'loi': loi, 'luc': luc(phut)})  # noqa: E731
    dat_ma = lambda **k: c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (pl_git.KHOA, ma_co(**k)))  # noqa: E731
    cu_ma = c.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (pl_git.KHOA,)).fetchone()
    c.execute('UPDATE yc_muc SET gui=? WHERE id=77001', (luc(26 * 60),))
    c.execute('UPDATE pc_phien SET nhan=?', (luc(25 * 60),))
    c.execute('UPDATE pc_luong SET luc=?,tu=?', (luc(25 * 60), luc(25 * 60)))
    dat_ma(nhanh={}, loi='Chưa đọc được')
    kt('từng có tin mà chưa đọc được kho mã thì không kết luận là không ai làm', o(YC)['ngan'] == 'dang', o(YC))
    dat_ma(nhanh={})
    v = o(YC)
    kt('im quá 3 giờ, không có phần mã: sang Chưa ai làm, tách khỏi Đội đang làm', (v['ngan'], v['ten_tt']) == ('bo', 'Chưa ai làm') and '3 giờ' in v['ghi'] and khop(xem()), v)
    dat_ma(nhanh={'viec/qt-nut-tai-yc-77001': {'sha': 'a', 'hon': 1, 'luc': (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M:%SZ')}})
    kt('nhánh của việc có phần mã 2 giờ trước: vẫn là Đội đang làm', o(YC)['ngan'] == 'dang', o(YC))
    dat_ma(nhanh={'viec/qt-nut-tai-yc-7700': {'sha': 'a', 'hon': 1, 'luc': '2026-12-31T00:00:00Z'}})
    kt('nhánh của mã khác gần giống thì không tính', o(YC)['ngan'] == 'bo', o(YC))
    # Ca thật sáng 02/01/2027: 69 việc ghi Đội đang làm, 27 việc Đã chép lệnh, không việc nào có người làm
    for i, tt, ph, ph_gui, nhan in ((77101, 'gui', 'https://claude.ai/code/session_01KhongAiLam', 120, 'bo'), (77102, 'gui', '', 120, 'bo'), (77103, 'gui', 'https://claude.ai/code/session_01DaDoc', 120, luc(60)), (77104, 'gui', '', 26 * 60, 'bo'), (77105, 'gui', 'https://claude.ai/code/session_01VuaGiao', 2, '')):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,gui,phien,nhan,theo) VALUES(?,?,'tay',?,?,?,?,?,?,?,?)", (i, f'pl{i}', f'Việc ảo {i}', tt, luc(3000), luc(2900), luc(ph_gui), ph, nhan, ph))
    dat_ma(nhanh={}, loi='Chưa đọc được')
    nay = {i: o(f'YC-{i}')['ngan'] for i in range(77101, 77106)}
    kt('giao hai giờ mà không có dấu vết nào thì không được đếm là đội đang làm, kể cả khi chưa đọc được kho mã', nay == {77101: 'bo', 77102: 'chep', 77103: 'dang', 77104: 'bo', 77105: 'dang'} and khop(xem()), nay)
    kt('màn nhận đúng các việc đưa về được', sorted(i for i in xem()['bo'] if i > 77100) == [77101, 77104], xem()['bo'])
    kt('đưa về Sẵn sàng giao: người không có quyền bị từ chối, việc còn người làm thì không đụng tới', a.post(P + '/dau-vao', {'viec': 've', 'ids': [77101]})[0] == 403 and q.post(P + '/dau-vao', {'viec': 've', 'ids': [77103, 77105]})[0] == 409 and o('YC-77103')['ngan'] == 'dang')
    truoc = Gia.so
    kt('đưa về Sẵn sàng giao: đúng việc, không tự mở phiên mới', q.post(P + '/dau-vao', {'viec': 've', 'ids': [77101, 77104, 77103]})[1] == {'so': 2} and {o('YC-77101')['ngan'], o('YC-77104')['ngan']} == {'san'} and o('YC-77103')['ngan'] == 'dang' and Gia.so == truoc and khop(xem()))
    c.execute('DELETE FROM yc_muc WHERE id BETWEEN 77101 AND 77105')
    # Người kiểm tìm ra 02/01/2027: dán nhãn sớm hơn hạn đọc, đưa về không nhả phiên cũ, màn không tự đổi khi đội đọc việc
    from trung_tam import yc_nhan, yc_phien_mo  # noqa: E402
    PH = 'https://claude.ai/code/session_01Thu'

    def them(i, phut, nhan='', cau='', ph=None):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,gui,phien,nhan,theo) VALUES(?,?,'tay',?,'gui',?,?,?,?,?,?)", (i, f'pl{i}', cau or f'Việc hạn {i}', luc(3000), luc(2900), luc(phut), PH + str(i) if ph is None else ph, nhan, PH + str(i)))
    for i, phut, nhan in ((77111, 14, ''), (77112, 20, ''), (77113, 30, 'mo'), (77114, 30, 'la'), (77115, 26 * 60, 'la')):
        them(i, phut, nhan)
    dat_ma(nhanh={})
    nay = {i: o(f'YC-{i}')['ngan'] for i in range(77111, 77116)}
    kt('còn trong hạn đội đọc việc, hoặc chưa rõ đội đã đọc chưa, thì chưa ghi là không ai làm', nay == {77111: 'dang', 77112: 'bo', 77113: 'dang', 77114: 'dang', 77115: 'bo'}, nay)
    nhip_ = lambda: q.get(P + '/dau-vao/nhip')[1]['dau']  # noqa: E731
    d2 = nhip_()
    c.execute('UPDATE yc_muc SET nhan=? WHERE id=77112', (luc(),))
    d3 = nhip_()
    dat_ma(nhanh={}, phut=2)
    d4 = nhip_()
    dat_ma(nhanh={'viec/qt-han-yc-77115': {'sha': 'a', 'hon': 1, 'luc': '2026-12-31T00:00:00Z'}})
    kt('đội đọc việc hoặc nhánh có phần mới thì màn tự đổi; đọc lại kho mã mà không có gì mới thì không', d2 != d3 == d4 != nhip_() and o('YC-77112')['ngan'] == 'dang', (d2, d3, d4))
    dat_ma(nhanh={})
    c.execute("UPDATE yc_muc SET nhan='' WHERE id=77112")
    nen.DB_PATH = p
    with nen.ghi():
        yc_phien_mo.them(PH + '77112', luc(20), [{'id': 77112, 'hoi': 'x', 'uu': 3}])
    kt('đưa về: nhả chỗ phiên cũ và nhớ phiên đó để nhận ra khi nó đọc trễ', q.post(P + '/dau-vao', {'viec': 've', 'ids': [77112]})[1] == {'so': 1} and not [x for x in yc_phien_mo.doc() if x['phien'] == PH + '77112'] and c.execute('SELECT tt,substr(ve,21) FROM yc_muc WHERE id=77112').fetchone() == ('hang', PH + '77112'))
    yc_nhan.da_doc({'phien': 'session_01Thu77112'}, [77112])
    kt('phiên cũ đọc trễ thì nhận lại việc, không thành hai phiên', c.execute('SELECT tt,phien FROM yc_muc WHERE id=77112').fetchone() == ('gui', PH + '77112'))
    cu_ = {77115: c.execute('SELECT gui,phien,nhan FROM yc_muc WHERE id=77115').fetchone()}
    c.execute("UPDATE yc_muc SET phien=?,gui=? WHERE id=77115", (PH + 'moi', luc()))
    kt('vừa có người giao lại thì bấm đưa về không xóa phiên mới', yc_nhan.rut(1, [77115], cu_) == 0 and c.execute('SELECT phien FROM yc_muc WHERE id=77115').fetchone()[0] == PH + 'moi')
    c.execute('DELETE FROM yc_muc WHERE id BETWEEN 77111 AND 77115')
    cau = 'Sửa cột ngày của bảng thử gộp hai việc trùng câu cho dễ đọc hơn'
    them(77121, 26 * 60, 'bo', cau, '')
    them(77122, 120, luc(50), cau)
    kt('hai việc trùng câu: một việc có đội đọc thì cả dòng là đang làm', next(v for v in xem()['ds'] if 'YC-77122' in v['cac_ma'])['ngan'] == 'dang')
    c.execute("UPDATE yc_muc SET nhan='',gui=? WHERE id=77122", (luc(600),))
    c.execute('UPDATE yc_muc SET gui=? WHERE id=77121', (luc(2),))
    kt('hai việc trùng câu, một việc vừa giao: cả dòng chưa phải Chưa ai làm, bấm đưa về không rút phiên mới', next(v for v in xem()['ds'] if 'YC-77122' in v['cac_ma'])['ngan'] != 'bo' and q.post(P + '/dau-vao', {'viec': 've', 'ids': [77121, 77122]})[0] == 409)
    c.execute('UPDATE yc_muc SET gui=? WHERE id=77121', (luc(60),))
    kt('hai việc trùng câu, một việc mới chép lệnh một giờ: còn trong hạn 3 giờ', next(v for v in xem()['ds'] if 'YC-77122' in v['cac_ma'])['ngan'] != 'bo')
    c.execute('UPDATE yc_muc SET gui=? WHERE id=77121', (luc(26 * 60),))
    day_ = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M:%SZ')
    kq = []
    for i in (77121, 77122):
        dat_ma(nhanh={f'viec/lc-x-yc-{i}': {'sha': 'a', 'hon': 1, 'luc': day_}})
        kq.append(next(v for v in xem()['ds'] if 'YC-77122' in v['cac_ma'])['ngan'])
    kt('hai việc trùng câu: nhánh của việc nào vừa đẩy mã thì cả dòng cũng là đang làm', kq == ['dang'] * 2, kq)
    ghi_ = lambda: next(v for v in xem()['ds'] if 'YC-77122' in v['cac_ma'])['ghi']  # noqa: E731
    phien_ = lambda t: c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (pl_git.KHOA, json.dumps(json.loads(ma_co(nhanh={})) | {'phien': {t: {'sha': 'x', 'luc': luc(5)}}})))  # noqa: E731
    phien_('claude/sua-yc-5-abc')
    co_ma = ghi_()
    phien_('claude/ten-bat-ky')
    kt('phiên Claude không ghi mã việc thì nhắc mở xem; phiên ghi mã việc khác thì không nhắc', 'mở phiên xem' in ghi_() and 'mở phiên xem' not in co_ma, (co_ma, ghi_()))
    kt('hai việc trùng câu mà không ai làm: bấm một lần thì cả hai cùng về', q.post(P + '/dau-vao', {'viec': 've', 'ids': xem()['bo']})[1]['so'] >= 2 and [r[0] for r in c.execute('SELECT tt FROM yc_muc WHERE id IN(77121,77122)')] == ['hang'] * 2)
    c.execute('DELETE FROM yc_muc WHERE id IN(77121,77122)')
    nen.nha()
    so_that = S.doc
    d_ = lambda ma, phut, nh='': dong(ma, 'dang', 'Việc thử ' + ma, phut=phut) | {'ma': nh, 'nguon': 'crm', 'van_de': '', 'giai_phap': ''}  # noqa: E731
    nen.DB_PATH = p
    S.doc = lambda: [d_('qt-cu-lau', 40 * 60), d_('lc-phien', 40 * 60, 'claude/phien-dang-lam'), d_('lc-phien-cu', 40 * 60, 'claude/phien-cu'), d_('qt-moi-day', 90), d_('qt-co-nhanh', 40 * 60, 'viec/qt-co-nhanh')]
    c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (pl_git.KHOA, json.dumps(json.loads(ma_co(nhanh={'viec/qt-co-nhanh': {'sha': 'a', 'hon': 1, 'luc': (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ')}})) | {'phien': {'claude/phien-dang-lam': {'sha': 'b', 'luc': luc(30)}, 'claude/phien-cu': {'sha': 'b', 'luc': ''}}})))
    kq = {v['ma']: v['ngan'] for v in L.gan(LT._mo()) if v['noi'] == 'so'}
    S.doc = lambda: [d_('qt-thay-yc', 40 * 60) | {'duyet': ['YC-77130']}]
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,gui,phien) VALUES(77130,'pl77130','tay','Việc sổ làm thay','gui',?,?,'https://claude.ai/code/session_01Thay')", (luc(3000), luc(2)))
    thay_ = [L.gan(LT._mo())[0]['ngan']]
    c.execute('UPDATE yc_muc SET gui=? WHERE id=77130', (luc(900),))
    thay_.append(L.gan(LT._mo())[0]['ngan'])
    c.execute('UPDATE yc_muc SET nhan=? WHERE id=77130', (luc(5),))
    thay_.append(L.gan(LT._mo())[0]['ngan'])
    c.execute('DELETE FROM yc_muc WHERE id=77130')
    kt('dòng sổ làm cho một yêu cầu: tính cả lúc giao, lúc đội đọc của yêu cầu đó', thay_ == ['dang', 'bo', 'dang'], thay_)
    S.doc = so_that
    nen.nha()
    kt('dòng sổ đang làm: cũ thì Chưa ai làm, mới có tin hoặc nhánh còn đẩy mã thì vẫn đang làm', kq == {'qt-cu-lau': 'bo', 'lc-phien': 'dang', 'lc-phien-cu': 'bo', 'qt-moi-day': 'dang', 'qt-co-nhanh': 'dang'}, kq)
    c.execute('DELETE FROM rieng WHERE khoa=?', (pl_git.KHOA,))
    if cu_ma:
        c.execute('INSERT INTO rieng VALUES(?,?)', (pl_git.KHOA, cu_ma[0]))
    c.execute('UPDATE yc_muc SET gui=? WHERE id=77001', (luc(25),))
    c.execute('UPDATE pc_phien SET nhan=?', (luc(20),))

    # ---------- Dấu: nhẹ, 304 khi không đổi ----------
    q.get(P + '/dau-vao/nhip')
    ma = q.goi('GET', P + '/dau-vao/nhip', dau={'If-None-Match': q.td['etag']})
    kt('không có gì đổi thì chỉ trả 304, không có thân', ma == (304, b''), ma)

    def hoi(_):
        t = time.perf_counter()
        q_ = type(q)(q.cong)
        q_.ck = q.ck
        q_.get(P + '/dau-vao/nhip')
        return time.perf_counter() - t
    ds = sorted(hoi(0) for _ in range(60))
    print(f'  Một màn hỏi: giữa {ds[30] * 1000:.1f} ms cả đường mạng')
    with ThreadPoolExecutor(10) as nhieu:
        ds = sorted(nhieu.map(hoi, range(200)))
    print(f'  10 màn cùng hỏi 200 lượt: giữa {ds[100] * 1000:.1f} ms, chậm nhất {ds[-1] * 1000:.1f} ms (cả đường mạng)')
    kt('đọc danh sách sai kiểu bị từ chối', [q.get(P + d)[0] for d in ('/dau-vao?chon=a', '/dau-vao?chon=' + '1,' * 101, '/nhom?ids=x', '/nhom?ids=' + ','.join(map(str, range(1, 32))))] == [400] * 4)

    # ---------- Thẻ Duyệt việc: dấu đổi đúng khi số trên màn đổi ----------
    q.get(P + '/duyet/nhip')
    kt('Duyệt việc: không đổi thì 304', q.goi('GET', P + '/duyet/nhip', dau={'If-None-Match': q.td['etag']}) == (304, b''))
    sot, cu = [], q.get(P + '/duyet/nhip')[1]['dau']
    for ten, cau in (('thêm', "INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,lan) VALUES(77021,'pl77021','nv','Xin thêm cột','moi','2026-12-01T08:00:00',1)"), ('người gửi sửa', "UPDATE yc_muc SET hoi='Xin hai cột',lan=2 WHERE id=77021"),
                     ('đổi mức', 'UPDATE yc_muc SET uu=1 WHERE id=77021'), ('loại trừ', "UPDATE yc_muc SET tt='loai',doi='2026-12-02T08:00:00' WHERE id=77021"), ('đổi mức ở ngăn Loại trừ', 'UPDATE yc_muc SET uu=2 WHERE id=77021'),
                     ('lấy tài liệu xong', "INSERT OR REPLACE INTO rieng(khoa,gia_tri) VALUES('yc_gom','2026-12-03T08:00:00')"), ('ảnh', "INSERT INTO yc_anh(khoa,goc,ma,rong,cao,tu,luc) VALUES('pl77021','g','m',9,9,'doc','')"), ('xóa', 'DELETE FROM yc_muc WHERE id=77021')):
        c.execute(cau)
        moi = q.get(P + '/duyet/nhip')[1]['dau']
        if moi == cu:
            sot.append(ten)
        cu = moi
    kt('Duyệt việc: thêm, sửa, đổi mức, đổi ngăn, lấy tài liệu, ảnh, xóa đều đổi dấu', not sot, sot)
    r = q.get(D)[1]
    kt('Duyệt việc: ô đếm bằng số việc trong dữ liệu', r['dem']['moi'] == c.execute("SELECT COUNT(*) FROM yc_muc WHERE tt='moi'").fetchone()[0] and r['gom_luc'] == '2026-12-03T08:00:00', r['dem'])

    # ---------- Hộp Giao: gộp việc ----------
    for i, h in ((77011, 'Lộ trình phần mềm: thêm bộ lọc theo tháng'), (77012, 'Lộ trình phần mềm cần thêm bộ lọc theo tháng và theo mảng'), (77013, 'Làm đẹp hơn')):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi) VALUES(?,?,'tay',?,'hang',?,?)", (i, f'pl{i}', h, luc(), luc()))
    het = time.monotonic() + 60
    while (r := q.get(P + '/nhom?ids=77011,77012,77013')[1]).get('cho') and time.monotonic() < het:
        time.sleep(.3)
    t = time.perf_counter()
    r = q.get(P + '/nhom?ids=77011,77012,77013')[1]
    lau = time.perf_counter() - t
    cap = [ds for g in r['nhom'] for ds in g] + r['chua_ro']
    kt('hai yêu cầu cùng ý đi chung, việc chưa rõ chỗ sửa được nói ra, không sót việc nào', ['YC-77011', 'YC-77012'] in cap and ['YC-77013'] in r['chua_ro'] and sorted(x for ds in cap for x in ds) == ['YC-77011', 'YC-77012', 'YC-77013'], r)
    kt('đã có chỉ mục thì nhóm trả về dưới một giây', lau < 1, lau)
    kt('việc không còn thì báo, không hỏng', q.get(P + '/nhom?ids=99999999')[0] == 400)
    goc = pl_chia.lap_chi_muc({'a.py': 'thêm bộ lọc theo tháng', 'b.js': 'nút lưu nút lưu khách hàng'})
    tho = Q.nen_lai(goc)
    nen_ = N.mo_nen(tho)
    kt('chỉ mục nén tra ra y như bản gốc, thiếu dữ liệu thì từ chối', all(nen_['o'].get(x) == y for x, y in goc['o'].items()) and nen_['o'].get('không có', {}) == {} and (nen_['dai'], nen_['tb']) == (goc['dai'], goc['tb']))
    try:
        N.mo_nen(tho[:-4])
        kt('chỉ mục cụt bị từ chối', False)
    except ValueError:
        pass

    # ---------- Ghép sổ với Duyệt việc, thay sổ bằng dòng bịa ----------
    nen.DB_PATH = p
    c.execute('DELETE FROM yc_muc')
    c.execute('DELETE FROM pc_phien')
    c.execute('DELETE FROM pc_luong')
    for i, tt, gui in ((1, 'gui', luc(30)), (2, 'gui', luc(30)), (3, 'gui', luc(30)), (4, 'hang', ''), (5, 'gui', luc(30)), (6, 'tam', ''), (7, 'gui', luc(700)), (8, 'hang', '')):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,gui) VALUES(?,?,'tay',?,?,?,?,?)", (i, f'g{i}', f'Việc {i}', tt, luc(800), luc(700), gui))
    so = [dong('lc-1-hai', 'dang', 'Một dòng làm cho hai yêu cầu', ['YC-1', 'YC-2']), dong('lc-1-hoi', 'cho_ban', 'Đội hỏi lại', ['YC-3']), dong('lc-1-lai', 'cho_ban', 'Đã duyệt lại', ['YC-4']), dong('lc-1-len', 'cho_len', 'Chờ lên', ['YC-7']),
          dong('lc-1-vuong', 'vuong', 'Đang vướng'), dong('lc-1-xong', 'xong', 'Đã xong', ['YC-8'])]
    that, S.doc, ban = S.doc, lambda: so, so_loi.BAN
    try:
        so_loi.BAN = ''
        ds = {v['ma']: v for v in V.gom() if v['ngan'] != 'ma'}
        kt('có ở cả sổ lẫn Duyệt việc thì một dòng; một dòng làm cho hai yêu cầu có đủ mã', set(ds) == {'lc-1-hai', 'lc-1-hoi', 'YC-4', 'lc-1-len', 'lc-1-vuong', 'YC-5', 'YC-6'} and ds['lc-1-hai']['cac_ma'] == ['YC-1', 'YC-2'], set(ds))
        kt('mỗi việc đúng ngăn của nó', {k: v['ngan'] for k, v in ds.items()} == {'lc-1-hai': 'dang', 'lc-1-hoi': 'duyet', 'YC-4': 'san', 'lc-1-len': 'len', 'lc-1-vuong': 'vuong', 'YC-5': 'chep', 'YC-6': 'sau'}, {k: v['ngan'] for k, v in ds.items()})
        kt('sổ ghi đang làm mà không có nhịp thì không tính là có tin', not ds['lc-1-hai']['song'] and ds['lc-1-hai']['tin'] and luc(543)[:16] <= ds['lc-1-hai']['tu'] <= luc(540)[:16], ds['lc-1-hai'])
        c.execute("INSERT INTO pc_phien VALUES('px','x','chay',1,0,1,?,?)", (luc(), luc()))
        c.executemany("INSERT INTO pc_luong VALUES('px',?,?,'viet',?,?,'')", [('a', 'Làm YC-2', luc(3), luc(3)), ('b', 'Làm YC-50', luc(3), luc(3)), ('lc-1-vuong', 'Gỡ vướng', luc(3), luc(3)), ('d', 'Đội tự nhận YC-4', luc(3), luc(3)), ('e', 'Lượt cũ của YC-5', luc(600), luc(600))])
        ds = {v['ma']: v for v in V.gom()}
        kt('nhịp nhắc mã nào thì đúng việc đó: gỡ vướng, đội tự nhận đều sang Đội đang làm; YC-50 không lẫn sang YC-5; nhịp của lượt trước không tính', [(ds[k]['ngan'], ds[k]['song']) for k in ('lc-1-hai', 'lc-1-vuong', 'YC-4', 'YC-5')] == [('dang', True)] * 3 + [('chep', False)], [(k, v['ngan']) for k, v in ds.items()])
        cu = L.dau()
        so_loi.BAN = 'abc'
        ds = {v['ma']: v for v in V.gom()}
        kt('lên bản mới: việc chờ lên thành đã lên, rời danh sách, dấu đổi', 'lc-1-len' not in ds and L.dau() != cu and L.da_xong() == 2)
        kt('lộ trình vẫn đọc được danh sách chung', LT.tong()['so']['dang'] > 0)
        t = time.perf_counter()
        for _ in range(100):
            L.dau()
        moi = (time.perf_counter() - t) * 10
        print(f'  Tính dấu: {moi:.2f} ms một lần')
        kt('tính dấu dưới 5 ms', moi < 5, moi)
        V._doc_ma, cu_doc, V._tu_ma, cu_ma = (lambda: None), V._doc_ma, (lambda _: [{'nguon': 'ma', 'tt': 'ma', 'ten_tt': 'Máy đề xuất', 'chu': 'Tái cấu trúc đợt 1', 'luc': '', 'ma': 'dot-1', 'mang': 'may', 'dich': '#cau-truc', 'pv': None, 'doi': V.doi('x', '')}]), V._tu_ma
        r = V.danh_sach('ma', '', 1, 20)
        V._doc_ma, V._tu_ma = cu_doc, cu_ma
        kt('đợt tái cấu trúc nằm riêng ở ngăn của nó, không có chặng', [(v['ma'], v['ngan'], v['tu'], v['phien']) for v in r['ds']] == [('dot-1', 'ma', '', '')], r['ds'])
    finally:
        S.doc, so_loi.BAN = that, ban
