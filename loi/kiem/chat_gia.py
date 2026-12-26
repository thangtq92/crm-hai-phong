"""Pancake chat giả và Claude giả trên máy này, dùng cho bài kiểm chat.py và cho bản xem thử. Không bao giờ gọi ra ngoài."""
import datetime as dt
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, unquote, urlsplit

KHOA_PAGE, KHOA_TK, KHOA_AI = 'khoa-page-gia-0123456789-PGPG', 'khoa-tai-khoan-gia-0123456789-TKTK', 'sk-ant-gia-0123456789-abcdef-AIAI'


def utc(phut=0):
    """Giờ UTC không ghi múi giờ, như Pancake trả. phut: âm là trước đây."""
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=phut)).strftime('%Y-%m-%dT%H:%M:%S.%f')


class ChatGia:
    def __init__(self):
        self.page = {'p1': ('Page Một', KHOA_PAGE), 'p2': ('Page Hai', '')}
        self.kin, self.tao_kem = False, True  # kin: danh sách chỉ kèm khóa khi hỏi đích danh; tao_kem: lệnh tạo khóa trả luôn khóa
        self.hoi, self.tin, self.nguoi = [], {}, [{'id': 'nv-1', 'name': 'sale1'}, {'id': 'nv-2', 'name': 'Người Lạ'}]
        self.the = {'p1': [{'id': 1, 'text': 'Đã đặt hàng', 'color': '#1fa35b'}, {'id': 2, 'text': 'HỦY ĐƠN', 'color': '#b01217'}, {'id': 3, 'text': 'Lần 1', 'color': '#4e63c9'}]}
        self.mau, self.ghi, self.anh, self.gui_hong = [], [], {}, None  # mau: tin mẫu; ghi: (đường, thân) lệnh ghi đã nhận; anh: {mã khách: bytes}; gui_hong: thân trả về khi gửi tin
        self.goi, self.ai, self.hong_ai, self.tra_ai, self.khoa_hong = [], [], None, None, False  # goi: đường đã gọi; ai: thân lệnh Claude nhận; hong_ai: (mã, thân); tra_ai: hàm(chữ gửi) -> kết quả
        gia = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def tra(self, ma, d):
                b = json.dumps(d).encode()
                self.send_response(ma)
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                u = urlsplit(self.path)
                gia.goi.append(u.path)
                if '/avatar/' in u.path or u.path.startswith('/anh/'):
                    b = gia.anh.get(u.path.split('/')[-1])
                    self.send_response(302 if '/avatar/' in u.path and b else 200 if b else 404)
                    if b and '/avatar/' in u.path:
                        self.send_header('Location', gia.goc + '/anh/' + u.path.split('/')[-1])
                        b = b''
                    self.send_header('Content-Length', str(len(b or b'')))
                    self.end_headers()
                    return self.wfile.write(b or b'')
                if u.path.startswith('/v1/models/'):
                    return self.tra(*((200, {'id': u.path.split('/')[-1]}) if self.headers.get('x-api-key') == KHOA_AI else (401, {'error': {'message': 'invalid x-api-key'}})))
                self.tra(*gia.doc(unquote(u.path), dict(parse_qsl(u.query))))

            def do_POST(self):
                u, than = urlsplit(self.path), self.rfile.read(int(self.headers['Content-Length']))
                gia.goi.append('POST ' + u.path)
                self.tra(*(gia.claude(json.loads(than), self.headers) if u.path == '/v1/messages' else gia.nhan(unquote(u.path), dict(parse_qsl(u.query)), than)))
        self.sv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.sv.daemon_threads = True
        self.goc = f'http://127.0.0.1:{self.sv.server_port}'
        threading.Thread(target=self.sv.serve_forever, daemon=True).start()

    def doc(self, p, q):
        if p == '/v1/pages':
            if q.get('access_token') != KHOA_TK:
                return 200, {'success': False, 'message': 'Invalid access_token ' + str(q.get('access_token'))}
            return 200, {'success': True, 'categorized': {'activated': [{'id': i, 'name': t, 'settings': {'page_access_token': k} if k and (not self.kin or 'page_access_token' in q.get('fields', '')) else {}} for i, (t, k) in self.page.items()]}}
        ph = p.split('/')  # /public_api/v?/pages/<id>/...
        pid = ph[4] if len(ph) > 4 else ''
        if self.khoa_hong or pid not in self.page or q.get('page_access_token') != KHOA_PAGE:
            return 200, {'success': False, 'message': 'Invalid page_access_token ' + str(q.get('page_access_token'))}
        if p.endswith('/users'):
            return 200, {'success': True, 'users': self.nguoi}
        if p.endswith('/tags'):
            return 200, {'success': True, 'tags': self.the.get(pid, [])}
        if p.endswith('/quick_replies'):
            return 200, {'success': True, 'quick_replies': [{'id': str(i), 'shortcut': k, 'messages': [{'message': c, 'photos': [{'id': a, 'url': self.goc + '/anh/' + a} for a in anh], 'files': []}]} for i, (k, c, *anh) in enumerate(self.mau)]}
        if p.endswith('/messages'):
            ds = sorted(self.tin.get('/'.join(ph[6:-1]), []), key=lambda m: m['inserted_at'])
            da = int(q.get('current_count') or 0)
            het = len(ds) - da
            return 200, {'success': True, 'messages': ds[max(0, het - 30):max(0, het)]}
        ds = sorted((c for c in self.hoi if c['page_id'] == pid), key=lambda c: c['updated_at'], reverse=True)
        sau = next((i + 1 for i, c in enumerate(ds) if c['id'] == q.get('last_conversation_id')), 0)
        return 200, {'success': True, 'conversations': ds[sau:sau + 60]}

    def nhan(self, p, q, than):
        ph = p.split('/')
        if p.endswith('/generate_page_access_token'):
            if q.get('access_token') != KHOA_TK or ph[3] not in self.page or 'khach' in ph[3]:
                return 200, {'success': False, 'message': 'No permission'}
            self.page[ph[3]] = (self.page[ph[3]][0], KHOA_PAGE)
            return 200, {'success': True, **({'page_access_token': KHOA_PAGE} if self.tao_kem else {})}
        pid = ph[4] if len(ph) > 4 else ''
        if pid not in self.page or q.get('page_access_token') != KHOA_PAGE:
            return 200, {'success': False, 'message': 'Invalid page_access_token'}
        if p.endswith('/upload_contents'):
            self.ghi.append((p, than))
            return 200, {'success': True, 'id': f"nd-{sum(q.endswith('/upload_contents') for q, _ in self.ghi)}", 'attachment_type': 'PHOTO'}
        b = json.loads(than)
        self.ghi.append((p, b))
        if p.endswith('/notes'):
            return 200, {'success': True}
        c = next((c for c in self.hoi if c['id'] == '/'.join(ph[6:-1])), None)
        if not c:
            return 404, {'success': False}
        if p.endswith('/messages'):
            if self.gui_hong:
                return 200, self.gui_hong
            ds = self.tin[c['id']]
            ds.append({'id': f"{c['id']}-g{len(ds) + 1}", 'conversation_id': c['id'], 'inserted_at': utc(), 'message': b.get('message', ''), 'original_message': b.get('message', ''), 'attachments': [{'type': 'photo', 'url': self.goc + '/anh/gui'} for _ in b.get('content_ids') or []],
                       'from': {'id': pid, 'name': 'Page', 'is_automated': True}})
            c.update(updated_at=ds[-1]['inserted_at'], snippet=b.get('message', ''), seen=True, last_sent_by={'id': pid})
            return 200, {'success': True, 'id': 'khac-' + ds[-1]['id']}  # mã trả về khác mã trong danh sách, để thử việc không nhân đôi tin
        if p.endswith('/tags'):
            muc = next(t for t in self.the[pid] if str(t['id']) == str(b['tag_id']))
            c['tags'] = [t for t in c['tags'] if t.get('id') != muc['id']] + ([muc] if b['action'] == 'add' else [])
        else:
            c['seen'] = p.endswith('/read')
        return 200, {'success': True}

    def claude(self, than, dau):
        if dau.get('x-api-key') != KHOA_AI:
            return 401, {'type': 'error', 'error': {'type': 'authentication_error', 'message': 'invalid x-api-key'}}
        self.ai.append(than)
        if self.hong_ai:
            return self.hong_ai
        kq = {'muc': 'am', 'tom_tat': 'Khách đang hỏi hàng.', 'chot': False, 'mon': [], 'thieu': [], 'ban_khoan': None, 'goi_y': 'Dạ mình cho em xin chiều cao, cân nặng để em tư vấn size ạ', 'tin_chung': [1], 'tin_dia_chi': [], 'gia_bao': None,
              **(self.tra_ai(than['messages'][0]['content']) if self.tra_ai else {})}
        return 200, {'type': 'message', 'model': than['model'], 'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': json.dumps(kq, ensure_ascii=False)}],
                     'usage': {'input_tokens': 1000, 'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 2000, 'output_tokens': 500}}

    def noi(self, hid, ten, *loi, page='p1', loai='INBOX', giao='', ad='', the=(), so=()):
        """Thêm tin vào một hội thoại. loi: (phút so với bây giờ, 'k' khách | 's' cửa hàng | 'm' tự động, chữ[, đính kèm])."""
        c = next((c for c in self.hoi if c['id'] == hid), None)
        if not c:
            c = {'id': hid, 'page_id': page, 'type': loai, 'from': {'id': 'k-' + hid, 'name': ten}, 'inserted_at': utc(loi[0][0]), 'recent_phone_numbers': [], 'tags': [], 'ad_ids': [], 'snippet': ''}
            self.hoi.append(c)
        ds = self.tin.setdefault(hid, [])
        for phut, ai, chu, *dinh in loi:
            ds.append({'id': f'{hid}-m{len(ds) + 1}', 'conversation_id': hid, 'inserted_at': utc(phut), 'message': f'<div>{chu}</div>', 'original_message': chu, 'attachments': list(dinh),
                       'from': {'id': 'k-' + hid, 'name': ten} if ai == 'k' else {'id': page, 'name': 'Page', 'admin_name': 'Chị Page', 'is_automated': ai == 'm'}})
        c.update(updated_at=max(m['inserted_at'] for m in ds), snippet=ds[-1]['original_message'], current_assign_users=[{'id': giao}] if giao else c.get('current_assign_users', []), ad_ids=[ad] if ad else c['ad_ids'], seen=loi[-1][1] != 'k', last_sent_by={'id': page if loi[-1][1] != 'k' else 'k-' + hid}, customers=[{'id': 'kh-' + hid, 'fb_id': 'k-' + hid, 'name': ten}],
                 tags=[next((m for m in self.the.get(page, []) if m['text'] == t), {'text': t}) for t in the] or c['tags'], recent_phone_numbers=[{'phone_number': s} for s in so] or c['recent_phone_numbers'])
        return c


def kiem(t):
    """Máy giả phải phân trang như Pancake, để bài chat.py thử đúng việc lật trang."""
    g = ChatGia()
    for i in range(65):
        g.noi(f'c{i}', 'Khách', (-i, 'k', 'Chào'))
    q = {'page_access_token': KHOA_PAGE}
    d1 = g.doc('/public_api/v2/pages/p1/conversations', q)[1]['conversations']
    d2 = g.doc('/public_api/v2/pages/p1/conversations', {**q, 'last_conversation_id': d1[-1]['id']})[1]['conversations']
    t.ok('máy giả phân trang 60 rồi 5', (len(d1), len(d2)) == (60, 5), (len(d1), len(d2)))
