"""Chặn truy cập lạ: theo nước, máy quét, khóa tạm vì dò phá, người đi công tác, phiên nhảy nước, danh sách cho qua. Bảng địa chỉ ở đây là bịa, từ các dải dành riêng cho tài liệu.
Chạy: python -X utf8 -B trung_tam/kiem/cua_vao_kiem.py"""
import hashlib
import http.client
import json
import os
import re
import secrets
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

TAM = tempfile.mkdtemp(prefix='cua-vao-')
DAI = os.path.join(TAM, 'dai.dat')
with open(os.path.join(TAM, 'bia.txt'), 'w', encoding='ascii') as f:
    f.write('2|apnic|20261228|9|19830613|20261227|+1000\napnic|*|ipv4|*|3|summary\napnic|VN|ipv4|203.0.113.0|256|20100705|allocated\napnic|VN|ipv4|198.51.100.0|256|20100705|allocated\n'
            'apnic|CN|ipv4|192.0.2.0|256|20100705|allocated\napnic|VN|ipv6|2001:db8::|33|20081128|allocated\napnic|CN|ipv6|2001:db8:8000::|33|20081128|allocated\n')
r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.environ.get('HP_DAI_MA') or os.path.join(GOC, 'ban-cat', 'dai-viet-nam.py'), os.path.join(TAM, 'bia.txt'), '--ra', DAI, '--thu'], capture_output=True, text=True, encoding='utf-8')
assert r.returncode == 0, r.stderr
os.environ |= {'HP_DAI_NUOC': DAI, 'HP_PROXY': '1'}
sys.path.insert(0, GOC)
from trung_tam import dai_nuoc  # noqa: E402

VN, VN2, CN, XA = '203.0.113.5', '198.51.100.7', '192.0.2.9', '45.9.9.9'
MAY = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36'


class Tu(Nguoi):
    """Người gọi từ một địa chỉ, qua máy chủ web."""
    def __init__(self, cong, ip, may=MAY):
        super().__init__(cong)
        self.dau = {'X-Forwarded-For': ip, 'X-Forwarded-Proto': 'https', 'Host': 'crm.thu.vn', **({'User-Agent': may} if may else {})}

    def goi(self, method, d, body=None, dau=None):
        return super().goi(method, d, body, {**self.dau, **(dau or {})})


with May(8741) as m:
    kt = m.kt
    tu = lambda ip, may=MAY: Tu(m.cong, ip, may)  # noqa: E731
    vao = lambda n, ten, mk=None: n.post('/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk or m.mk})  # noqa: E731
    chu = m.nguoi('chu')  # ngay trên máy chủ
    ID = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
    cd = lambda k, v, ai=None: (ai or chu).post('/tt/api/cai-dat-ht', {'khoa': k, 'gia_tri': v})  # noqa: E731
    them = lambda ai=None, **o: (ai or chu).post('/tt/api/cua-vao/them', {'ngay': 7, 'ghi': 'thử', **o})  # noqa: E731
    xem = lambda: chu.get('/tt/api/cua-vao')[1]  # noqa: E731
    dem = lambda: chu.get('/tt/api/cua-vao/hom-nay')[1]  # noqa: E731

    # ---------- Bảng địa chỉ ----------
    kt('bảng địa chỉ nhận đúng nước', [dai_nuoc.nuoc(i) for i in (VN, '::ffff:203.0.113.5', CN, '2001:db8::1', '2001:db8:8000::1', XA, '10.0.0.3', '100.64.1.1', '', '0.0.0.0', '240.0.0.1', '::')] ==
       [('trong', 'VN')] * 2 + [('ngoai', 'CN'), ('trong', 'VN'), ('ngoai', 'CN'), ('ngoai', ''), ('nha', ''), ('nha', '')] + [('ngoai', '')] * 4)
    dai_nuoc.nap(os.path.join(TAM, 'khong-co.dat'))
    kt('thiếu tệp thì phần này tự tắt và nói rõ', dai_nuoc.CO is None and 'Chưa có tệp' in dai_nuoc.LOI)
    with open(DAI, 'rb') as f, open(os.path.join(TAM, 'hong.dat'), 'wb') as g:
        g.write(f.read()[:-9])
    dai_nuoc.nap(os.path.join(TAM, 'hong.dat'))
    kt('tệp hỏng thì tự tắt, không chặn nhầm', dai_nuoc.CO is None and 'hỏng' in dai_nuoc.LOI)
    dai_nuoc.nap(DAI)

    # ---------- Mức mặc định: chỉ ghi lại ----------
    kt('mặc định chỉ ghi lại: nước ngoài vẫn vào được', tu(CN).get('/tt/api/toi')[0] == 200 and tu(XA).get('/')[0] == 200)
    d = dem()
    kt('có đếm lượt từ ngoài Việt Nam, chưa tính là đã chặn', d['muc'] == 1 and d['dem']['nuoc_ghi'] == 2 and d['chan'] == 0, d)
    kt('chỉ Chủ hệ thống xem và đổi được', all(n.get('/tt/api/cua-vao')[0] == 403 and n.get('/tt/api/cua-vao/hom-nay')[0] == 403 and cd('chan_nuoc', 2, n)[0] == 403 and them(n, loai='cho', dai=CN)[0] == 403 for n in (m.nguoi('hr'), m.nguoi('gd'), m.nguoi('a')))
       and Nguoi(m.cong).get('/tt/api/cua-vao')[0] == 401)
    kt('mặc định máy quét, máy AI, máy xem trước link vẫn vào như thường', [tu(VN2, t).get('/')[0] for t in ('curl/8.7.1', 'GPTBot/1.2', 'sqlmap/1.8', 'facebookexternalhit/1.1', '')] == [200] * 5)
    do = tu('203.0.113.88')
    r = [do.get(d_)[0] for d_ in ('/.env', '/.git/config', '/wp-login.php', '/x.php', '/', '/tt/api/toi')]
    kt('mặc định nơi dò phá không bị khóa', r[4:] == [200, 200] and 429 not in r, r)
    b = tu(VN2)
    vao(b, 'b')
    di = tu(CN)
    di.ck = b.ck
    kt('mặc định phiên nhảy ra nước ngoài không bị đăng xuất, không báo chuông', [n.get('/tt/js/core.js')[0] for n in (di, di, b)] == [200] * 3 and 'từ ngoài Việt Nam' not in json.dumps(b.get('/tt/api/tb')[1], ensure_ascii=False))
    d, nk = dem(), json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False)
    kt('mặc định không chặn một lượt nào, chỉ đếm và ghi nhật ký', d['chan'] == 0 and d['khoa'] == 0 and d['muc_may'] == 1 and d['dem']['may_ghi'] == 4 and d['dem']['khoa_ghi'] >= 1 and dict(d['nuoc']).get('Trung Quốc')
       and nk.count('Mới ghi lại, chưa đăng xuất') == 1 and 'Địa chỉ dò phá, mới ghi lại' in nk, (d, nk[:900]))
    kt('mức lạ của máy quét bị từ chối', [cd('chan_may', v)[0] for v in (3, -1, True, '1')] == [400] * 4)
    kt('bật chặn máy quét: nơi vừa bị khóa trên giấy không thành khóa thật', cd('chan_may', 2)[0] == 200 and do.get('/')[0] == 200)

    # ---------- Bật chặn ----------
    xa = tu(CN)
    kt('đang đứng ở nước ngoài thì vẫn đăng nhập được ở mức ghi lại', vao(xa, 'chu')[0] == 200)
    ma, kq = cd('chan_nuoc', 2, xa)
    kt('người bấm ở nước ngoài thì từ chối bật chặn, nói rõ vì sao', ma == 400 and 'Trung Quốc' in kq['loi'], kq)
    kt('mức lạ bị từ chối', [cd('chan_nuoc', v)[0] for v in (3, -1, '2', None, True)] == [400] * 5)
    nha = tu(VN)
    vao(nha, 'chu')
    kt('ở Việt Nam thì bật được', cd('chan_nuoc', 2, nha)[0] == 200)
    ma, trang = tu(CN).get('/')
    chu_ = trang.decode() if isinstance(trang, bytes) else str(trang)
    kt('nước ngoài bị chặn ở mọi đường', [tu(CN).get(d_)[0] for d_ in ('/', '/admin', '/tt/api/toi', '/tt/css/vao.css', '/huong-dan', '/robots.txt')] == [403] * 6 and vao(tu(CN), 'a')[0] == 403)
    kt('trang từ chối có mã, không tên công ty, không nói lý do, không tệp nào khác', re.search(r'<b>[0-9A-F]{8}</b>', chu_) and not re.search(r'Hải Phong|CRM|nước|Việt Nam|VPN|<script|<link|src=', chu_), chu_[:300])
    kt('trong nước, mạng nội bộ, ngay trên máy chủ vẫn vào', [tu(i).get('/tt/api/toi')[0] for i in (VN, VN2, '2001:db8:1::5', '::ffff:203.0.113.8', '10.1.2.3')] == [200] * 5 and Nguoi(m.cong).get('/')[0] == 200)
    kt('IPv6 và nước không có trong bảng cũng bị chặn', [tu(i).get('/')[0] for i in ('2001:db8:8000::7', XA, 'khong-phai-dia-chi')] == [403] * 3)
    kt('bịa thêm địa chỉ Việt Nam vào đầu chuỗi không qua được', [tu(i).get('/')[0] for i in (f'{VN}, {CN}', f'127.0.0.1, {CN}', f'{VN},{VN2}, {CN}')] == [403] * 3 and tu(f'{CN}, {VN}').get('/')[0] == 200)
    kt('các tiêu đề giả khác không có tác dụng', tu(CN).goi('GET', '/', None, {'X-Real-IP': VN, 'Forwarded': f'for={VN}', 'CF-Connecting-IP': VN, 'True-Client-IP': VN, 'X-Client-IP': VN})[0] == 403)
    kt('/healthz luôn trả lời, kể cả từ nước ngoài', tu(CN, 'UptimeRobot/2.0').get('/healthz') == (200, {'ok': True}) and tu(XA, 'curl/8.0').get('/healthz')[0] == 200)

    # ---------- Xem trước link ----------
    fb = tu(XA, 'facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)')
    ma, the = fb.get('/admin')
    the = the.decode()
    kt('Facebook đọc được thẻ xem trước, trong đó không có mã giao diện', ma == 200 and 'og:title' in the and 'og:image' in the and '<script' not in the and '/tt/goi/' not in the, the[:300])
    kt('ảnh xem trước tải được, mọi thứ khác thì không', fb.get('/tt/img/xem-chung.jpg')[0] == 200 and [fb.get(d_)[0] for d_ in ('/tt/api/toi', '/tt/css/vao.css', '/tt/js/core.js', '/huong-dan', '/an-cung/api/me')] == [403] * 5 and fb.post('/tt/api/vao', {})[0] == 403)

    # ---------- Máy quét, máy AI ----------
    TEN = ('Mozilla/5.0 AppleWebKit/537.36 (compatible; GPTBot/1.2; +https://openai.com/gptbot)', 'ChatGPT-User/1.0', 'OAI-SearchBot/1.0', 'ClaudeBot/1.0', 'Claude-User/1.0', 'anthropic-ai', 'CCBot/2.0', 'Bytespider', 'PerplexityBot/1.0', 'Amazonbot/0.1', 'Applebot-Extended/0.1',
           'meta-externalagent/1.1', 'cohere-ai', 'Diffbot/0.1', 'ImagesiftBot', 'omgili/0.5', 'Timpibot/0.9', 'YouBot/1.0', 'curl/8.7.1', 'Wget/1.21', 'python-requests/2.32', 'Python-urllib/3.13', 'Scrapy/2.11', 'python-httpx/0.27', 'Go-http-client/1.1', 'Nikto/2.5', 'sqlmap/1.8',
           'Mozilla/5.0 (compatible; Nmap Scripting Engine)', 'Mozilla/5.0 zgrab/0.x', 'masscan/1.3', 'Nuclei - Open-source project', 'HeadlessChrome/120', '')
    lot = [t for t in TEN if tu(VN2, t).get('/')[0] != 403]
    kt('máy quét, máy AI tự khai tên bị chặn dù ở Việt Nam', not lot, lot)
    kt('gọi thẳng trên máy chủ bằng curl thì không chặn: canh CRM và đưa bản mới lên cần đường này', Nguoi(m.cong).goi('GET', '/tt/api/toi', None, {'User-Agent': 'curl/8.7.1'})[0] == 200)
    THAT = ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1', 'Mozilla/5.0 (Linux; Android 14; SM-A155F) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36 Zalo android/24120001',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Safari/605.1.15', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0', MAY + ' Edg/143.0', MAY + ' coc_coc_browser/130.0',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 [FBAN/FBIOS;FBAV/480.0]')
    nham = [t for t in THAT if b'/tt/goi/vao-' not in (tu(VN2, t).get('/')[1] or b'')]
    kt('trình duyệt thật, cả bên trong Zalo và Facebook, vẫn mở được trang đăng nhập', not nham, nham)
    for v, ten in ((0, 'tắt chặn máy quét'), (1, 'đưa về chỉ ghi lại')):
        cd('chan_may', v)
        kt(ten + ' thì curl vào lại được, Facebook ở nước ngoài vẫn đọc được thẻ', tu(VN2, 'curl/8.7.1').get('/')[0] == 200 and b'og:title' in fb.get('/admin')[1])
    cd('chan_may', 2)

    # ---------- Danh sách cho qua ----------
    kt('dải quá rộng, địa chỉ sai, số ngày sai đều bị từ chối', [them(loai='cho', **o)[0] for o in ({'dai': '0.0.0.0/0'}, {'dai': '8.0.0.0/8'}, {'dai': '::/0'}, {'dai': 'abc'}, {'dai': ''}, {'dai': '127.0.0.1'}, {'dai': CN, 'ngay': 0}, {'dai': CN, 'ngay': 9999}, {'dai': ['x']})] == [400] * 9
       and [them(loai=k, dai=CN)[0] for k in ('la', ['cho'], {}, None)] == [400] * 4 and xem()['cho'] == [])
    kt('thêm dải cho qua thì vào được ngay', them(loai='cho', dai='192.0.2.0/24')[0] == 200 and tu(CN).get('/')[0] == 200 and tu(XA).get('/')[0] == 403)
    i = xem()['cho'][0]
    kt('có người thêm, ghi chú, hạn dùng', i['ai'] == 'Người chu' and i['ghi'] == 'thử' and i['con'] and i['dai'] == '192.0.2.0/24', i)
    kt('bỏ ra thì bị chặn lại', chu.post('/tt/api/cua-vao/bo', {'loai': 'cho', 'id': i['id']})[0] == 200 and tu(CN).get('/')[0] == 403 and chu.post('/tt/api/cua-vao/bo', {'loai': 'cho', 'id': i['id']})[0] == 404)

    # ---------- Đi công tác ----------
    kt('chưa mở cho ai: nước ngoài không thấy cả trang đăng nhập', tu(CN).get('/')[0] == 403)
    kt('mở cho một người trong 3 ngày', chu.post('/tt/api/cua-vao/cong-tac', {'tk': ID['a'], 'ngay': 3})[0] == 200 and [chu.post('/tt/api/cua-vao/cong-tac', o)[0] for o in ({'tk': 999, 'ngay': 3}, {'tk': ID['a'], 'ngay': 61}, {'tk': 'x', 'ngay': 3})] == [404, 400, 400])
    di = tu(CN)
    kt('lúc đó nước ngoài mở được đúng trang đăng nhập, không hơn', di.get('/')[0] == 200 and di.get('/tt/css/vao.css')[0] == 200 and [di.get(d_)[0] for d_ in ('/tt/js/core.js', '/tt/api/nhan-su', '/huong-dan', '/an-cung/')] == [403] * 4)
    kt('người đi công tác đăng nhập và dùng được', vao(di, 'a')[0] == 200 and di.get('/tt/api/toi')[1].get('toi', di.get('/tt/api/toi')[1]) and di.get('/tt/js/core.js')[0] == 200)
    b = tu(CN)
    sai, dung = vao(b, 'b', 'sai-mat-khau'), vao(b, 'b')
    kt('người chưa được mở: đúng hay sai mật khẩu đều nghe một câu', sai == dung and dung[0] == 401 and 'ở nơi này' in dung[1]['loi'] and b.get('/tt/api/nhan-su')[0] == 403, (sai, dung))
    nk = json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False)
    kt('có người cầm đúng mật khẩu ở nước ngoài thì ghi nhật ký, báo người đó và Chủ hệ thống', 'Đúng mật khẩu từ ngoài Việt Nam' in nk and all('gõ đúng mật khẩu' in json.dumps(n.get('/tt/api/tb')[1], ensure_ascii=False) for n in (chu, m.nguoi('b'))), nk[:300])
    ct = xem()['ct'][0]
    chu.post('/tt/api/cua-vao/bo', {'loai': 'ct', 'id': ct['id']})
    kt('đóng lại thì phiên đang mở ở nước ngoài cũng hết hiệu lực', di.get('/tt/api/nhan-su')[0] in (401, 403) and di.get('/')[0] == 403)

    # ---------- Cổng đối tác: khách của dự án có thể ở nước ngoài ----------
    CONG = ('/doi-tac', '/tt/js/doi-tac.js', '/tt/css/doi-tac.css', '/tt/img/logo-trang.png', '/dt/api/toi')
    KHAC = ('/', '/admin', '/tt/api/toi', '/tt/js/core.js', '/tt/js/doi-tac-man.js', '/tt/css/vao.css', '/doi-tac/x', '/dt', '/an-cung/api/me')
    ma_cua = lambda ds, ip=CN, may=MAY: [tu(ip, may).get(d_)[0] for d_ in ds]  # noqa: E731
    kt('cổng đang tắt thì theo mức chung, nước ngoài không thấy gì', ma_cua(CONG) == [403] * 5, ma_cua(CONG))
    chu.post('/tt/api/doi-tac/cong', {'bat': True})
    kt('cổng mở: khách ở nước ngoài mở được đúng cổng, phần của nhân viên vẫn chặn', ma_cua(CONG) == [200] * 5 and ma_cua(KHAC) == [403] * 9, (ma_cua(CONG), ma_cua(KHAC)))
    tt = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=20)
    MA_KHACH = 'khach-thu-' + 'x' * 30
    tt.execute("INSERT INTO dt_tk(id,ten,ten_dang_nhap,mk,tao) VALUES(1,'Khách Thử','khach@thu.test','x','2026-12-01')")
    tt.execute("INSERT INTO dt_phien VALUES(?,1,'2099-01-01T00:00:00','2026-12-28T00:00:00','x','x')", (hashlib.sha256(MA_KHACH.encode()).hexdigest(),))
    tt.commit()
    truoc, k = dem()['dem'], tu(CN)
    kt('mã các màn của cổng: chưa đăng nhập, hoặc đem phiên nhân viên sang, đều không tải được', k.get('/dt/man.js')[0] == 401 and k.goi('GET', '/dt/man.js', None, {'Cookie': f"dt{m.cong}={chu.ck.split('=', 1)[1]}"})[0] == 401)
    k.ck = f'dt{m.cong}={MA_KHACH}'
    r = [k.get(d_) for d_ in ('/dt/man.js', '/dt/api/toi', '/dt/api/toi')]
    kt('khách đã đăng nhập thì tải được, phiên đó không mở được phần nhân viên', [i[0] for i in r] == [200] * 3 and b'Cong.chay' in r[0][1] and r[1][1]['user'] and [k.get(d_)[0] for d_ in KHAC] == [403] * 9)
    d, x = dem(), xem()
    kt('lượt của khách đếm riêng, ghi một dòng tên và nước cho mỗi nơi mỗi ngày, không tính là đáng ngờ', d['dem']['nuoc_dt'] >= truoc['nuoc_dt'] + 3 and dict(d['nuoc_dt'])['Trung Quốc'] == d['dem']['nuoc_dt'] and len(x['khach']) == 1 and 'Khách Thử' in x['khach'][0] and 'Trung Quốc' in x['khach'][0], (d['nuoc_dt'], x['khach']))
    do = tu('203.0.113.95')
    [do.get(d_) for d_ in ('/.env', '/.git/config', '/wp-login.php')]
    k2 = tu('203.0.113.95')
    k2.ck = k.ck
    kt('nơi bị khóa vì dò phá: khách đang đăng nhập vẫn dùng cổng, nhưng không gỡ được khóa cho phần còn lại', [k2.get('/dt/api/toi')[0], do.get('/')[0], do.get('/dt/api/toi')[0]] == [200, 429, 429])
    kt('máy quét, máy AI cũng không vào được cổng; Facebook chỉ được khung trang', [ma_cua(('/doi-tac', '/dt/api/toi'), VN2, t) for t in ('GPTBot/1.2', 'curl/8.7.1')] == [[403, 403]] * 2 and ma_cua(('/doi-tac', '/dt/api/toi', '/dt/man.js'), XA, 'facebookexternalhit/1.1') == [200, 403, 403])
    cd('chan_nuoc_dt', 2)
    r = k.get('/dt/api/toi')
    kt('chọn chặn cả khách ở nước ngoài thì cổng đóng với họ, trong nước vẫn mở', r[0] == 403 and 'người phụ trách dự án' in r[1]['loi'] and ma_cua(CONG) == [403] * 5 and ma_cua(CONG, VN2) == [200] * 5, r)
    cd('chan_nuoc_dt', 1)
    chu.post('/tt/api/doi-tac/cong', {'bat': False})
    them(loai='cam', dai=CN, chac=True)
    kt('nơi theo dõi bên ngoài luôn hỏi được /healthz: nước ngoài, bị chặn tay, hỏi bằng HEAD', [tu(i, 'Mozilla/5.0+(compatible; UptimeRobot/2.0; http://www.uptimerobot.com/)').goi(g, '/healthz')[0] for i in (CN, XA) for g in ('GET', 'HEAD')] == [200] * 4 and tu(CN).get('/')[0] == 403)
    chu.post('/tt/api/cua-vao/bo', {'loai': 'cam', 'id': xem()['cam'][0]['id']})

    # ---------- Phiên nhảy sang nước khác ----------
    a = tu(VN2)
    vao(a, 'a')
    ck = a.ck
    kt('đang dùng ở Việt Nam bình thường', a.get('/tt/js/core.js')[0] == 200)
    trom = tu(CN)
    trom.ck = ck
    kt('đem phiên đó sang nước ngoài: bị chặn', trom.get('/tt/js/core.js')[0] == 403)
    kt('phiên bị bỏ hẳn, ở Việt Nam cũng phải đăng nhập lại', a.get('/tt/js/core.js')[0] == 401)
    kt('báo chuông cho người đó và Chủ hệ thống', all('ngoài Việt Nam' in json.dumps(n.get('/tt/api/tb')[1], ensure_ascii=False) for n in (chu, m.nguoi('a'))))
    di2 = [tu(VN), tu('203.0.113.77'), tu(VN2)]
    vao(di2[0], 'a')
    for n in di2[1:]:
        n.ck = di2[0].ck
    kt('đổi mạng trong nước, bật 4G thì không phải đăng nhập lại', [n.get('/tt/js/core.js')[0] for n in di2] == [200] * 3)

    # ---------- Khóa tạm vì dò phá ----------
    do = tu('203.0.113.90')
    r = [do.get(d_)[0] for d_ in ('/.env', '/.git/config', '/wp-login.php', '/', '/tt/api/toi')]
    kt('dò ba đường lạ thì bị khóa tạm', r[3:] == [429, 429] and all(c in (400, 401, 404) for c in r[:3]), r)
    kt('có báo chờ bao lâu, địa chỉ khác không bị vạ lây', do.td.get('retry-after', '').isdigit() and tu('203.0.113.91').get('/')[0] == 200)
    ma_bao = re.search(r'<b>([0-9A-F]{8})</b>', do.get('/')[1].decode())[1]
    tim = chu.get('/tt/api/cua-vao/hom-nay?ma=' + ma_bao)[1]['tim']
    kt('quản trị gõ mã thì ra đúng địa chỉ', tim and tim['ip'] == '203.0.113.90', tim)
    kt('mở khóa ngay từ màn Sức khỏe', chu.post('/tt/api/cua-vao/mo-khoa', {'ip': '203.0.113.90'})[0] == 200 and do.get('/')[0] == 200)
    q = tu('203.0.113.92')
    r = [q.get(f'/an-cung/api/don/{i}')[0] for i in range(1, 75)]
    kt('quét tuần tự theo số thứ tự khi chưa đăng nhập thì bị khóa', r[-1] == 429 and 429 not in r[:55], r)
    q, het_phien = tu('203.0.113.93'), tu('203.0.113.94')
    r = [q.get('/a' + secrets.token_hex(4))[0] for _ in range(30)], [het_phien.get('/an-cung/')[0] for _ in range(40)]
    kt('đoán tên dự án thì bị khóa; người hết phiên mở lại một dự án nhiều lần thì không', r[0][-1] == 429 and set(r[1]) == {302}, r)
    vp = tu(VN)  # văn phòng: Chủ hệ thống đang đăng nhập ở đây từ trước
    nha.get('/tt/api/toi')
    r = [vp.get(d_)[0] for d_ in ('/.env', '/.git/config', '/wp-login.php', '/x.php', '/y.php', '/')]
    kt('văn phòng có người đang đăng nhập thì không bị khóa cả phòng', r[-1] == 200 and 429 not in r, r)

    # ---------- Chặn tay ----------
    kt('không tự chặn địa chỉ mình đang dùng', them(nha, loai='cam', dai=VN)[0] == 400 and them(nha, loai='cam', dai='203.0.113.0/24')[0] == 400)
    kt('chặn cả một dải thì luôn hỏi lại', them(loai='cam', dai='192.0.2.0/24')[0] == 409 and '256 địa chỉ' in them(loai='cam', dai='192.0.2.0/24')[1]['loi'] and '65.536 địa chỉ, có' in them(loai='cam', dai='45.9.0.0/16')[1]['loi'])
    kt('nơi từng có người của mình đăng nhập thì hỏi lại', them(loai='cam', dai=VN2)[0] == 409 and them(loai='cam', dai=VN2, chac=True)[0] == 200 and tu(VN2).get('/')[0] == 403)
    chu.post('/tt/api/cua-vao/bo', {'loai': 'cam', 'id': xem()['cam'][0]['id']})
    kt('bỏ chặn tay thì vào lại được', tu(VN2).get('/')[0] == 200)

    # ---------- Số cho khối Bảo mật ----------
    d = dem()
    kt('khối Bảo mật: đếm theo lý do, theo nước, có địa chỉ đáng ngờ', d['chan'] == sum(d['dem'][k] for k in ('nuoc', 'may_quet', 'khoa', 'cam_tay', 'bi_chan')) and d['dem']['nuoc'] > 10 and d['dem']['may_quet'] >= len(TEN) and dict(d['nuoc']).get('Trung Quốc') and 0 < len(d['dia']) <= 10, d)
    kt('địa chỉ có người của mình nằm cuối danh sách', [i['quen'] for i in d['dia']] == sorted(i['quen'] for i in d['dia']), d['dia'])
    kt('nhật ký ghi đủ các lần đổi', all(t in json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False) for t in ('Cho qua một địa chỉ', 'Chặn một địa chỉ', 'Cho dùng từ nước ngoài', 'Mở khóa một địa chỉ', 'Khóa tạm một địa chỉ', 'Chỉ ghi lại thành Chặn')))
    kt('không khai đang chạy bằng gì', all('server' not in n.td for n in (chu, do, vp)))
    cd('chan_nuoc', 0)
    kt('tắt thì nước ngoài vào lại bình thường, không đếm', tu(XA).get('/')[0] == 200)

    # ---------- Thời gian thêm vào mỗi lượt ----------
    def do_ms(n, lan=80):
        c, kq_ = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20), []
        for _ in range(lan):
            t = time.perf_counter()
            c.request('GET', '/tt/api/toi', None, {**n.dau, 'Cookie': n.ck})
            c.getresponse().read()
            kq_.append((time.perf_counter() - t) * 1000)
        c.close()
        return kq_
    n, so = tu(VN), {0: [], 1: []}
    vao(n, 'c')
    for v in (0, 1) * 4:  # đo xen kẽ để máy bận lúc nào thì cả hai bên cùng chịu
        cd('chan_nuoc', v)
        so[v] += do_ms(n)
    tat, bat = (statistics.median(so[v]) for v in (0, 1))
    print(f'  Một lượt gọi qua cửa: tắt {tat:.2f} ms, bật {bat:.2f} ms')
    kt('phần xét theo nước thêm dưới 1 ms mỗi lượt', bat - tat < 1, (tat, bat))
