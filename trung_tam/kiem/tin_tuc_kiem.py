"""Kiểm Tin tức ngoài giờ bằng máy báo giả: mặc định tắt, chỉ nối báo đã khai, không vào mạng nội bộ, đọc XML an toàn, lọc tin tiêu cực, chỉ hiện ngoài giờ làm, không lộ đường dẫn bài báo.
Chạy: python -X utf8 -B trung_tam/kiem/tin_tuc_kiem.py"""
import gzip
import json
import os
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tin_gia as G  # noqa: E402

bao = G.Bao()
os.environ['HP_TIN_GIA'] = str(bao.cong)
from ns_chung import GOC, May, Nguoi  # noqa: E402

os.environ['HP_NS_KIEM'] = '1'
sys.path.insert(0, GOC)
from trung_tam import tin_doc as D  # noqa: E402
from trung_tam import tai_ngoai as N  # noqa: E402
from trung_tam import tin_nguon as T  # noqa: E402


def hong(fn, *a):
    """Câu lỗi, '' nếu không hỏng."""
    try:
        fn(*a)
        return ''
    except (T.Hong, D.XmlLa) as e:
        return str(e) or 'hỏng'


A = '/tt/api/tin-tuc'
with May(0) as m:
    kt = m.kt
    # ---------- Đường ra ngoài ----------
    V = ('vtv.vn',)
    kt('chỉ nhận https cổng 443 của máy đã khai', all(T.hop_le(u, V) for u in ('https://vtv.vn/a', 'https://cdn.vtv.vn:443/a.jpg')) and not any(T.hop_le(u, V) for u in (
        'http://vtv.vn/a', 'https://vtv.vn:8443/a', 'https://vtv.vn@127.0.0.1/', 'https://127.0.0.1/', 'https://xvtv.vn/', 'https://vtv.vn.example/', 'file:///etc/passwd', 'https://[::1]/', 'https://vtv.vn\\@x.example/', '', None, 'https://vtv.vn:99999/')))
    cu, socket.getaddrinfo = socket.getaddrinfo, lambda *a, **k: [(2, 1, 6, '', (i, 443)) for i in noi]
    ra = []
    for noi in (['127.0.0.1'], ['10.0.0.5'], ['192.168.1.1'], ['169.254.169.254'], ['100.64.0.1'], ['0.0.0.0'], ['224.0.0.1'], ['8.8.8.8', '10.0.0.5'], []):
        ra.append(bool(hong(T.dia_chi, 'vtv.vn')))
    noi = ['8.8.8.8']
    kt('tên báo trỏ vào mạng nội bộ thì không nối', all(ra) and T.dia_chi('vtv.vn') == '8.8.8.8', ra)
    socket.getaddrinfo = cu
    tai = lambda d, tran=5000, han=5: T.tai('https://vtv.vn' + d, V, tran, han)  # noqa: E731
    bao.tra.update({('vtv.vn', '/ok'): b'abc', ('vtv.vn', '/chuyen'): (302, {'Location': '/ok'}, b''), ('vtv.vn', '/ra'): (302, {'Location': 'http://127.0.0.1:1/'}, b''), ('vtv.vn', '/meta'): (302, {'Location': 'https://169.254.169.254/x'}, b''),
                    ('vtv.vn', '/vong'): (302, {'Location': '/vong'}, b''), ('vtv.vn', '/nang'): b'x' * 6000, ('vtv.vn', '/bom'): (200, {'Content-Encoding': 'gzip'}, gzip.compress(b'0' * 5_000_000)), ('vtv.vn', '/gz'): (200, {'Content-Encoding': 'gzip'}, gzip.compress(b'nen')),
                    ('vtv.vn', '/giot'): G.nho_giot, ('vtv.vn', '/cut'): (200, {'Content-Length': '900'}, b'ngan')})
    kt('tải thường, tải nén, chuyển trong cùng báo', (tai('/ok'), tai('/gz'), tai('/chuyen')) == (b'abc', b'nen', b'abc'))
    kt('chuyển ra ngoài báo, vào mạng nội bộ, chuyển vòng: dừng', 'không thuộc' in hong(tai, '/ra') and 'không thuộc' in hong(tai, '/meta') and 'nhiều lần' in hong(tai, '/vong'))
    kt('quá nặng, gói nén bung to: dừng', 'nặng' in hong(tai, '/nang') and 'nặng' in hong(tai, '/bom'))
    bd = time.monotonic()
    kt('nhỏ giọt thì ngắt đúng hạn, tệp cụt thì bỏ', hong(tai, '/giot', 5000, 1) and time.monotonic() - bd < 3 and hong(tai, '/cut', 5000, 2), time.monotonic() - bd)
    kt('ký tự xuống dòng trong đường dẫn không chèn được tiêu đề', '\r' not in N._duong(N.urlsplit('https://vtv.vn/a b')) and '%20' in N._duong(N.urlsplit('https://vtv.vn/a b')))

    # ---------- Đọc RSS ----------
    xau = '<!DOCTYPE r [<!ENTITY a "aaaa"><!ENTITY b SYSTEM "file:///etc/passwd">]>'
    kt('có thực thể, DOCTYPE, lồng sâu, chữ hỏng: từ chối', all(hong(D.doc_rss, d) for d in (G.rss(G.tin('&b;'), dau=xau), G.rss(dau='<!DOCTYPE rss SYSTEM "http://127.0.0.1/x.dtd">'), b'<a>' * 50 + b'</a>' * 50, b'<rss>', b'', b'<html><p>x</html>')))
    r = D.doc_rss(G.rss(G.tin('Tin &lt;b&gt;đậm&lt;/b&gt; &amp;amp; đủ', 'Câu <script>alert(1)</script>một. ' + 'dài ' * 400, anh='http://cdn.vtv.vn/a.jpg?x=1&amp;y=2'), '<item><title>Không giờ</title></item>',
                        G.tin('Có ảnh kiểu khác', khac='<media:thumbnail url="https://vtv.vn/b.jpg"/>')))
    kt('chữ sạch thẻ, tóm tắt cắt ngắn, tin không giờ thì bỏ, không giữ link', len(r) == 2 and '<' not in r[0]['tieu'] and 'alert' not in r[0]['tom'] and len(r[0]['tom']) <= D.TOM_DAI and r[0]['anh'] == 'https://cdn.vtv.vn/a.jpg?x=1&y=2' and r[1]['anh'].endswith('b.jpg') and 'ngoai.example' not in str(r), r)
    kt('giờ đăng đủ kiểu đều về giờ Việt Nam', [str(D._luc(s)) for s in ('Mon, 28 Dec 2026 03:00:00 GMT', 'Mon, 28 Dec 2026 10:00:00 +0700', 'Mon, 28 Dec 2026 10:00:00 GMT+7', 'Mon, 28 Dec 2026 10:00:00 +07', '2026-12-28T10:00:00+07:00', '12/28/2026 10:00:00 AM')] == ['2026-12-28 10:00:00'] * 6 and D._luc('hôm nay') is None)
    loc = D.may_loc(['chết', 'tai nạn'])
    kt('lọc đúng nguyên từ, không phân biệt hoa thường, dấu viết kiểu khác', (loc('Vụ TAI  NẠN'), loc('bóng chếch'), loc('che\u0302\u0301t'), D.may_loc([])('chết')) == ('tai nạn', '', 'chết', ''))
    RIENG = ['Mùa sen nở rộ', 'Học sinh đạt huy chương vàng', 'Gạo Việt sang thị trường mới', 'Thư viện mở cửa buổi tối', 'Tàu điện chạy thêm chuyến', 'Làng nghề gốm đón khách', 'Vườn quốc gia thả chim quý', 'Cà phê được giá', 'Bảo tàng miễn vé cuối tuần']
    N_ = lambda i, b, tieu, h: dict(ma=str(i), bao=b, chu_de='thoi-su', tieu=tieu, tom='', anh='', luc=f'2026-12-28T{h:02d}:00:00')  # noqa: E731
    kt('chủ đề đã lưu lên trước, tin quá cũ thì không', [t['ma'] for t in D.xep([N_(1, 'mot', 'Khai trương thư viện', 20), N_(2, 'hai', 'Mùa gặt được giá', 15) | {'chu_de': 'cd2'}], ['cd2'])] == ['2', '1'] and [t['ma'] for t in D.xep([N_(1, 'mot', 'Khai trương thư viện', 23), N_(2, 'hai', 'Mùa gặt được giá', 5) | {'chu_de': 'cd2'}], ['cd2'])] == ['1', '2'])
    x_ = D.xep([N_(i, 'mot', RIENG[i], 20) for i in range(6)] + [N_(9, 'hai', 'Khánh thành cầu mới qua sông', 18), N_(10, 'ba', 'Khánh thành cầu mới qua sông Hồng', 17)])
    kt('một báo không chiếm hết, hai báo cùng một việc còn một tin', [t['bao'] for t in x_].index('hai') <= 3 and len(x_) == 7, [t['tieu'] for t in x_])

    # ---------- Bật tắt, quyền ----------
    chu, a, hr, la = (m.nguoi(t) for t in ('chu', 'a', 'hr', 'la'))
    m.gio('2026-12-22T19:00:00')
    kt('mặc định tắt, không gọi ra ngoài', a.get(A)[1] == {'hien': False} and chu.get(A + '/cai-dat')[1]['bat'] is False)
    kt('chỉ Chủ hệ thống xem và đổi cài đặt', [u.get(A + '/cai-dat')[0] for u in (a, hr)] == [403, 403] and a.post(A + '/cai-dat', {'bat': True})[0] == 403 and a.post(A + '/anh?ma=x')[0] == 403 and Nguoi(m.cong).get(A)[0] == 401)
    bao.goi.clear()
    kt('đang tắt mà bấm lấy tin thì cũng không gọi ra ngoài', chu.post(A + '/cai-dat', {'lay': True})[0] == 200 and not time.sleep(.5) and not bao.goi)

    to = G.png(900, 506, (30, 90, 150))
    bao.tra.update({
        ('vtv.vn', '/rss/chinh-tri.rss'): G.rss(G.tin('Khánh thành tuyến đường ven biển', 'Tuyến đường dài 40 km thông xe sáng nay.', 5, 'https://cdn.vtv.vn/a.png'), G.tin('Hai người bị tai nạn trên cao tốc', phut=6, anh='https://cdn.vtv.vn/xau.png'),
                                                G.tin('Ảnh ở nơi lạ', phut=7, anh='https://nguy.example/x.png'), G.tin('Tin đã cũ', phut=60 * 24 * 5), G.tin('Tin của tương lai', phut=-600), G.tin('Lễ hội hoa xuân mở cửa', '<img src=x onerror=alert(1)>Vào cửa tự do', 8)),
        ('cdn.vtv.vn', '/a.png'): to, ('cdn.vtv.vn', '/xau.png'): to,
        ('vnexpress.net', '/rss/thoi-su.rss'): G.rss(G.tin('x &b;'), dau=xau),
        ('vnexpress.net', '/rss/kinh-doanh.rss'): G.rss(*(G.tin(RIENG[i], phut=20 + i, anh='https://i1-vnexpress.vnecdn.net/khong-phai-anh.png') for i in range(9))),
        ('i1-vnexpress.vnecdn.net', '/khong-phai-anh.png'): b'<svg onload=alert(1)>',
        ('tuoitre.vn', '/rss/the-thao.rss'): G.rss(G.tin('Đội tuyển trẻ vào chung kết')), ('tuoitre.vn', '/rss/thoi-su.rss'): (302, {'Location': 'https://127.0.0.1/x'}, b'')})
    kt('bật được, có ghi nhật ký', chu.post(A + '/cai-dat', {'bat': True})[1]['bat'] and 'Tin tức ngoài giờ: bật' in str(chu.get('/tt/api/nhat-ky')[1]))

    def cho_xong():
        for _ in range(150):
            time.sleep(.1)
            t = chu.get(A + '/cai-dat')[1]
            if t['luc'] and not t['dang']:
                return t
        return t
    tt = cho_xong()
    kt('báo hỏng thì báo khác vẫn có tin, màn cài đặt nói rõ vì sao', next(b for b in tt['bao'] if b['ten'] == 'Thanh Niên')['loi'] and next(b for b in tt['bao'] if b['ten'] == 'VTV')['so'] == 4, tt['bao'])
    kt('chỉ gọi các máy đã khai', {h for h, _ in bao.goi} <= {b['may'] for b in T.BAO.values()} | {'cdn.vtv.vn', 'i1-vnexpress.vnecdn.net'}, bao.goi)
    kt('không tải ảnh của tin bị lọc', ('cdn.vtv.vn', '/xau.png') not in bao.goi and ('cdn.vtv.vn', '/a.png') in bao.goi)

    # ---------- Người xem ----------
    s, r = a.get(A)
    tieu = [t['tieu'] for t in r['ds']]
    kt('ngoài giờ thì hiện, tin tiêu cực, tin cũ, tin sai giờ không có', s == 200 and r['hien'] and 'Khánh thành tuyến đường ven biển' in tieu and not any(k in str(tieu) for k in ('tai nạn', 'Tin đã cũ', 'tương lai')), r)
    kt('mỗi tin có tên báo, giờ đăng; không có đường dẫn ra ngoài', all(set(t) == {'ma', 'bao', 'chu_de', 'tieu', 'tom', 'anh', 'luc'} and t['bao'] in ('VTV', 'VnExpress') and t['luc'] for t in r['ds']) and 'http' not in json.dumps(r) and '<img' not in str(r), r['ds'])
    kt('phân trang: đủ tin, không trùng', len(r['ds']) == r['moi'] and r['tong'] == 12 and len({t['ma'] for p in (1, 2) for t in a.get(f'{A}?trang={p}')[1]['ds']}) == 12 and [a.get(f'{A}?trang={p}')[0] for p in ('0', '-1', 'x', '99999', '999')] == [200] * 5, r['tong'])
    ma = next(t['anh'] for t in r['ds'] if t['tieu'].startswith('Khánh thành'))
    kt('ảnh lấy từ máy mình; ảnh nơi lạ, tệp không phải ảnh thì tin không hình', a.get(f'{A}/anh?ma={ma}')[1] == to and sum(bool(t['anh']) for t in r['ds']) == 1 and [a.get(f'{A}/anh?ma={k}')[0] for k in ('', 'f' * 24, '../crm.db', 'https://x')] == [404] * 4)
    kt('chủ đề chưa chọn thì chưa hiện', 'Đội tuyển trẻ vào chung kết' not in str(a.get(A + '?trang=2')[1]) and r['chon'] is None)
    kt('lựa chọn sai bị từ chối', [a.post(A + '/chon', b)[0] for b in ({}, {'chu_de': [], 'bao': ['vtv']}, {'chu_de': ['thoi-su'], 'bao': ['http://127.0.0.1']}, {'chu_de': ['la'], 'bao': ['vtv']}, {'chu_de': 'thoi-su', 'bao': ['vtv']}, {'chu_de': [['x']], 'bao': ['vtv']})] == [400] * 6)
    a.post(A + '/chon', {'chu_de': ['the-thao'], 'bao': ['tuoitre', 'vtv']})
    r2 = a.get(A)[1]
    kt('chọn xong chỉ còn tin theo lựa chọn, người khác không đổi', [t['tieu'] for t in r2['ds']] == ['Đội tuyển trẻ vào chung kết'] and r2['chon'] == {'chu_de': ['the-thao'], 'bao': ['vtv', 'tuoitre']} and la.get(A)[1]['tong'] == 12, r2)
    TH = lambda u, cd, co: u.post(A + '/thich', {'chu_de': cd, 'co': co})  # noqa: E731
    truoc = [t['chu_de'] for t in la.get(A)[1]['ds']]
    s1, r1 = TH(la, 'kinh-te', True)
    r2 = la.get(A)[1]
    kt('lưu chủ đề thì tin chủ đề đó lên đầu, người khác không đổi', (s1, r1, r2['thich']) == (200, {'thich': ['kinh-te']}, ['kinh-te']) and 'Kinh tế' in truoc and r2['ds'][0]['chu_de'] == 'Kinh tế' and hr.get(A)[1]['thich'] == [], (truoc, r2['ds']))
    kt('lưu chủ đề sai bị từ chối, bỏ lưu thì về như cũ', [la.post(A + '/thich', b)[0] for b in ({}, {'chu_de': 'la', 'co': True}, {'chu_de': ['kinh-te'], 'co': True}, {'chu_de': 'kinh-te', 'co': 1})] == [400] * 4 and TH(la, 'kinh-te', False)[1] == {'thich': []} and [t['chu_de'] for t in la.get(A)[1]['ds']] == truoc)
    TH(a, 'the-thao', True)
    a.post(A + '/chon', {'chu_de': ['giao-duc'], 'bao': ['vtv']})
    kt('đổi lựa chọn thì chủ đề không còn chọn cũng thôi lưu', a.get(A)[1]['thich'] == [], a.get(A)[1])
    kt('lựa chọn chưa có tin thì vẫn đổi lại được', (lambda t: t['hien'] and t['ds'] == [] and len(t['chu_de']) == 8)(a.get(A)[1]))

    # ---------- Giờ làm ----------
    hien = {}
    for g in ('22T08:29', '22T08:30', '22T11:59', '22T12:30', '22T13:30', '22T17:29', '22T17:30', '27T10:00'):
        m.gio(f'2026-12-{g}:00')
        v = la.get(A)[1]
        hien[g] = (v['hien'], v['doi'])
    kt('chỉ hiện ngoài ca: trước ca, nghỉ trưa, tan ca, Chủ nhật', hien == {'22T08:29': (True, 1), '22T08:30': (False, 210), '22T11:59': (False, 1), '22T12:30': (True, 60), '22T13:30': (False, 240), '22T17:29': (False, 1), '22T17:30': (True, 390), '27T10:00': (True, 840)}, hien)
    m.gio('2026-12-22T09:00:00')
    kt('trong giờ làm không trả tin nào, kể cả với Chủ', all('ds' not in u.get(A)[1] for u in (chu, a, la)))
    c = m.db()
    with c:
        c.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,trang_thai,tao) VALUES(?,'phep','2026-12-22','2026-12-22','sang','duyet','x')", (m.nv['a'],))
    c.close()
    kt('buổi nghỉ có đơn đã duyệt thì hiện', a.get(A)[1]['hien'] and not la.get(A)[1]['hien'], a.get(A)[1])
    c = m.db()
    with c:
        c.execute("INSERT INTO ngay_le(ngay,ten) VALUES('2026-12-22','Lễ thử')")
    c.close()
    kt('ngày lễ thì hiện', la.get(A)[1]['hien'])

    # ---------- Từ lọc ----------
    kt('từ lọc sai bị từ chối', [chu.post(A + '/cai-dat', b)[0] for b in ({}, {'tu': 'x'}, {'tu': ['a']}, {'tu': [1]}, {'tu': ['x' * 50]}, {'tu': ['từ'] * 301}, {'bat': 1})] == [400] * 7)
    r = chu.post(A + '/cai-dat', {'tu': [' Lễ  Hội ', 'lễ hội']})[1]
    t = [i['tieu'] for i in la.get(A)[1]['ds']]
    kt('đổi từ thì tin đang có lọc lại ngay', r['tu'] == ['lễ hội'] and not r['san'] and 'Lễ hội hoa xuân mở cửa' not in t and any('tai nạn' in i for i in t) and [i['bo'] for i in r['da_bo']] == ['lễ hội'], (r['tu'], t))
    kt('dùng lại danh sách có sẵn', chu.post(A + '/cai-dat', {'san': True})[1]['san'] and not any('tai nạn' in i['tieu'] for i in la.get(A)[1]['ds']))
    kt('lấy tin liền tay thì phải chờ', chu.post(A + '/cai-dat', {'lay': True})[0] == 429)

    # ---------- Ảnh nhỏ, trang chính ----------
    gui = lambda d: chu.goi('POST', f'{A}/anh?ma={ma}', None) if d is None else _gui(d)  # noqa: E731

    def _gui(d):
        import http.client
        k = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
        k.request('POST', f'{A}/anh?ma={ma}', d, {'Cookie': chu.ck, 'X-CRM': '1', 'Content-Type': 'application/octet-stream'})
        s_ = k.getresponse().status
        k.close()
        return s_
    nho = G.png(300, 169, (30, 90, 150))
    kt('ảnh thay phải đúng tỷ lệ, nhẹ hơn', [_gui(d) for d in (b'<svg/>', G.png(100, 100, (1, 2, 3)), to)] == [400] * 3 and a.get(f'{A}/anh?ma={ma}')[1] == to)
    kt('bản nhỏ dùng cho mọi người', _gui(nho) == 200 and a.get(f'{A}/anh?ma={ma}')[1] == nho)
    bao.sv.shutdown()
    bd = time.monotonic()
    kt('mất mạng: Trang của tôi và tin đã có vẫn mở nhanh', a.get('/tt/api/trang-toi')[0] == 200 and la.get(A)[1]['hien'] and time.monotonic() - bd < 3, time.monotonic() - bd)
    kt('tắt là ẩn ngay, ảnh cũng không tải được', not chu.post(A + '/cai-dat', {'bat': False})[1]['bat'] and a.get(A)[1] == {'hien': False} and a.get(f'{A}/anh?ma={ma}')[0] == 404)
