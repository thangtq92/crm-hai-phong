"""Website WordPress giả ở 127.0.0.1 cho kiem/dv_web*.py: bài viết, kho Media, chuyên mục, tài khoản, Rank Math, vài trang công khai để đo. Ghi lại mọi lượt gọi kèm khóa để soi có lọt gì không.

Các kiểu hỏng, đặt vào gia.hong = {(cách, đầu đường dẫn): kiểu}: 'dut' làm xong mới cắt mạng, 'dut_truoc' cắt mà không làm, số là trả mã đó, 'rac' in chữ lạ trước JSON, 'chuyen' chuyển hướng."""
import base64
import datetime as dt
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, unquote, urlsplit

MAY, TK, KHOA = 'web-gia.example', 'crm-gia', 'Ab12' * 6  # bịa, chỉ đúng dạng
TRANG = '<html><head><title>{t}</title><meta name="description" content="Mô tả"><script type="application/ld+json">{{}}</script></head><body><h1>Một</h1><img src="/anh/nho.jpg" alt="a"></body></html>'


class Gia:
    def __init__(self):
        self.media = {}
        self.bai, self.goi, self.hong, self.meta, self.giu, self.rank, self.quyen = {}, [], {}, {}, None, True, {'publish_posts': True}
        self.trang = {'/': TRANG.format(t='Trang chủ giả'), '/robots.txt': 'User-agent: *\nDisallow: /wp-admin/\n\nUser-agent: GPTBot\nDisallow: /\n',
                      '/sitemap_index.xml': f'<x><loc>https://{MAY}/page-sitemap.xml</loc><loc>https://noi-khac.example/a.xml</loc></x>',
                      '/page-sitemap.xml': f'<x><loc>https://{MAY}/</loc><loc>https://{MAY}/dich-vu/</loc><loc>https://{MAY}/mat/</loc><loc>https://noi-khac.example/x</loc></x>',
                      '/dich-vu/': '<title></title><h1>a</h1><h1>b</h1><img src="/anh/to.jpg"><img src="http://127.0.0.1/x.jpg">' + 'x' * 600_000, '/anh/to.jpg': 'j' * 300_000, '/anh/nho.jpg': 'j' * 100}
        self.khoa = threading.Lock()
        gia = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def ra(self, ma, d, **dau):
                b = d.encode() if isinstance(d, str) else json.dumps(d).encode()
                self.send_response(ma)
                for k, v in dau.items():
                    self.send_header(k.replace('_', '-'), v)
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                self.lam('GET')

            def do_POST(self):
                self.lam('POST')

            def lam(self, cach):
                u = urlsplit(self.path)
                p, q = unquote(u.path), dict(parse_qsl(u.query))
                tho = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                than = {'tep': tho, 'kieu': self.headers.get('Content-Type'), 'ten': self.headers.get('Content-Disposition')} if (self.headers.get('Content-Type') or '').startswith('image/') else json.loads(tho or b'{}')
                gia.goi.append((cach, p, q, than, self.headers.get('Authorization'), self.headers.get('Host')))
                kieu = next((v for (c, d), v in gia.hong.items() if c == cach and p.startswith(d)), None)
                if kieu == 'chuyen':
                    return self.ra(301, '', Location='https://noi-khac.example' + p)
                if kieu == 'dut_truoc':
                    return self.connection.close()
                if isinstance(kieu, int):
                    return self.ra(kieu, {'code': 'loi_gia', 'message': 'CHU-LA-CUA-WEBSITE'})
                if not p.startswith('/wp-json/'):
                    return self.ra(200, gia.trang[p], Content_Type='text/html') if p in gia.trang else self.ra(404, 'khong co')
                if gia.giu and cach == 'POST':
                    gia.giu.wait(20)
                kq = gia.api(cach, p.removeprefix('/wp-json/'), q, than, self.headers.get('Authorization'))
                if kieu == 'dut':
                    return self.connection.close()
                if kieu == 'rac':
                    return self.ra(200, 'Warning: x' + json.dumps(kq[1]))
                self.ra(kq[0], kq[1], X_WP_TotalPages='1')
        self.sv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.sv.daemon_threads = True
        bao = self.sv.handle_error
        self.sv.handle_error = lambda *k: None if isinstance(sys.exc_info()[1], OSError) else bao(*k)  # bên gọi bỏ đi giữa chừng là chuyện cố ý
        self.cong = self.sv.server_address[1]
        threading.Thread(target=self.sv.serve_forever, daemon=True).start()

    def tat(self):
        self.sv.shutdown()
        self.sv.server_close()

    def api(self, cach, p, q, than, ai):
        if ai != 'Basic ' + base64.b64encode(f'{TK}:{KHOA}'.encode()).decode():
            return 401, {'code': 'incorrect_password', 'message': 'x'}
        if p == 'wp/v2/users/me':
            return 200, {'id': 7, 'roles': ['editor'], 'capabilities': self.quyen}
        if p == 'wp/v2/categories':
            return 200, [{'id': 3, 'name': 'Tin &amp; bài', 'count': 4}]
        if p == 'rankmath/v1/updateMeta':
            if not self.rank:
                return 404, {'code': 'rest_no_route'}
            self.meta[than['objectID']] = than['meta']
            return 200, True
        if p.startswith('wp/v2/media'):
            return self.api_media(cach, p, q, than)
        with self.khoa:
            if p == 'wp/v2/posts' and cach == 'GET':
                co = q['status'].split(',')
                return 200, [self.xem(b) for b in self.bai.values() if b['status'] in co and (b['slug'] == q['slug'] if 'slug' in q else q['search'] in b['content'])]
            if p == 'wp/v2/posts':
                i = 100 + len(self.bai)
                self.bai[i] = dict(id=i, status='draft', slug='', title='', content='', excerpt='', date_gmt='', categories=[1], featured_media=0)
            elif m := re.fullmatch(r'wp/v2/posts/(\d+)', p):
                i = int(m[1])
                if i not in self.bai:
                    return 404, {'code': 'rest_post_invalid_id'}
            else:
                return 404, {'code': 'rest_no_route'}
            b = self.bai[i]
            if cach == 'POST':
                if than.get('featured_media') and than['featured_media'] not in self.media:
                    return 400, {'code': 'rest_invalid_param'}
                b.update(than)
                if b['status'] in ('publish', 'future'):  # như WordPress: ngày ở tương lai thì thành hẹn giờ, đã qua thì đăng luôn
                    nay = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
                    b['date_gmt'] = b['date_gmt'] or nay
                    b['status'] = 'future' if b['date_gmt'] > nay else 'publish'
                    while any(k['slug'] == b['slug'] and k is not b for k in self.bai.values()):
                        b['slug'] += '-2'
            return 200, self.xem(b)

    def api_media(self, cach, p, q, than):
        """Như WordPress: tệp gửi nguyên trong thân, các ô khác ở phần ?...; đường dẫn trùng thì tự thêm đuôi."""
        xem = lambda m: {k: m[k] for k in ('id', 'slug', 'source_url')} | {'description': {'raw': m['description']}}  # noqa: E731
        with self.khoa:
            if p == 'wp/v2/media' and cach == 'GET':
                return 200, [xem(m) for m in self.media.values() if (str(m['id']) in q['include'].split(',') if 'include' in q else m['slug'] == q['slug'] if 'slug' in q else q['search'] in m['description'])]
            if p == 'wp/v2/media':
                if not than.get('tep'):
                    return 400, {'code': 'rest_upload_no_data'}
                i = 500 + len(self.media)
                slug = q.get('slug', 'anh')
                while any(m['slug'] == slug for m in self.media.values()):
                    slug += '-2'
                self.media[i] = dict(id=i, slug=slug, source_url=f'http://{MAY}/wp-content/uploads/{slug}.jpg', title=q.get('title', ''), alt_text=q.get('alt_text', ''), description=q.get('description', ''), **than)
                return 201, xem(self.media[i])
            i = int(p.rsplit('/', 1)[1])
            if i not in self.media:
                return 404, {'code': 'rest_post_invalid_id'}
            self.media[i].update(than)
            return 200, xem(self.media[i])

    def xem(self, b):
        return b | {k: {'raw': b[k], 'rendered': b[k]} for k in ('title', 'content', 'excerpt')} | {'link': f"http://{MAY}/{b['slug']}/" if b['status'] == 'publish' else f"https://{MAY}/?p={b['id']}"}

    def dem(self, cach, p):
        return sum(g[0] == cach and g[1].startswith('/wp-json/' + p) for g in self.goi)


def kiem(t):
    """Website giả không nhận khóa lạ, cắt mạng sau khi tạo thì bài vẫn còn."""
    import http.client
    g = Gia()

    def goi(cach, p, khoa=KHOA, **b):
        c = http.client.HTTPConnection('127.0.0.1', g.cong, timeout=5)
        c.request(cach, '/wp-json/' + p, json.dumps(b), {'Authorization': 'Basic ' + base64.b64encode(f'{TK}:{khoa}'.encode()).decode()})
        try:
            return c.getresponse().status
        except (OSError, http.client.HTTPException):
            return 0
    try:
        t.ok('website giả chặn khóa lạ', goi('GET', 'wp/v2/users/me') == 200 and goi('GET', 'wp/v2/users/me', 'x') == 401)
        g.hong = {('POST', '/wp-json/wp/v2/posts'): 'dut'}
        t.ok('website giả cắt mạng sau khi đã tạo', goi('POST', 'wp/v2/posts', slug='a') == 0 and len(g.bai) == 1)
    finally:
        g.tat()


kiem.dich_vu = True
