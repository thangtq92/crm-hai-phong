"""Ba nhà AI giả ở 127.0.0.1 cho kiem/dv_tc.py: Claude, OpenAI, Gemini, trả đúng dạng câu trả lời của từng nhà. Ghi lại mọi gói nhận được để soi có lọt gì không."""
import json
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KHOA = {'claude': 'sk-ant-' + 'k' * 40, 'gpt': 'sk-' + 'g' * 40, 'gemini': 'AIza' + 'm' * 35}  # chuỗi bịa, chỉ đúng dạng
VAI = (('kiểm độc lập: Kiểm số liệu và nguồn', 'soi_so'), ('kiểm độc lập: Kiểm giọng', 'soi_loi'), ('kiểm độc lập: Kiểm số liệu, giọng', 'soi'), ('Bạn đã viết <ban_nhap>', 'chot'))
NHAP = 'BANNHAP Cầu trục 50 tấn, bảo hành 24 tháng.'
CHOT = 'BANCHOT Cầu trục 50 tấn, tốc độ 777 m/phút. [CẦN XÁC NHẬN]\n=== ĐÃ SỬA GÌ ===\n- Sửa một câu'


def bai_kiem(diem=92, *nang):
    return json.dumps({'diem': diem, 'nhan_xet': 'NHANXET' + str(diem), 'loi': [{'muc': 'nang', 'cho': c, 'ly_do': 'sai', 'sua': 'bỏ'} for c in nang]}, ensure_ascii=False)


class Gia:
    def __init__(self):
        self.nhan, self.tra, self.loi, self.giu, self.cat, self.mo, self.tra_mo = [], {}, {}, {}, set(), [], None  # mo: [(đường, khóa, câu)] các lần mở phiên; tra_mo: (mã, thân) khi không muốn trả lời bình thường; nhan: [(nhà, luồng, chữ cả gói)]; tra: {luồng: chữ}; loi: {luồng: (mã, thân)}; giu: {luồng: Event}
        gia = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _ra(self, ma, d):
                b = json.dumps(d).encode()
                self.send_response(ma)
                self.send_header('Content-Length', str(len(b)))
                try:
                    self.end_headers()
                    self.wfile.write(b)
                except ConnectionError:  # máy chủ thử vừa được mở lại giữa chừng, không còn ai nhận
                    pass

            def _nha(self):
                h = self.headers
                return 'claude' if h.get('x-api-key') == KHOA['claude'] else 'gpt' if h.get('authorization') == 'Bearer ' + KHOA['gpt'] else 'gemini' if h.get('x-goog-api-key') == KHOA['gemini'] else ''

            def do_GET(self):
                n = self._nha()
                if not n:
                    return self._ra(401, {'error': {'message': 'bad key'}})
                self._ra(200, {'claude': {'id': 'x'}, 'gpt': {'data': [{'id': 'mau-chu-1'}, {'id': 'mau-embedding-1'}]}, 'gemini': {'models': [{'name': 'models/mau-g-1', 'displayName': 'Mẫu G', 'supportedGenerationMethods': ['generateContent']}, {'name': 'models/mau-g-2', 'supportedGenerationMethods': ['embedContent']}]}}[n])

            def do_POST(self):
                tho = self.rfile.read(int(self.headers['Content-Length'])).decode()
                if self.path.endswith('/fire'):
                    gia.mo.append((self.path, self.headers.get('Authorization'), json.loads(tho)))
                    return self._ra(*(gia.tra_mo or (200, {'type': 'routine_fire', 'claude_code_session_id': f'session_01Thu{len(gia.mo)}abc'})))
                n, chu = self._nha(), json.dumps(json.loads(tho), ensure_ascii=False)
                k = next((v for c, v in VAI if c in chu), 'lam')
                gia.nhan.append((n, k, chu, json.loads(tho)))
                if k in gia.giu:
                    gia.giu[k].wait(20)
                if not n:
                    return self._ra(401, {'error': {}})
                if k in gia.loi:
                    return self._ra(*gia.loi[k])
                s, cat = gia.tra.get(k) or {'lam': NHAP, 'chot': CHOT}.get(k) or bai_kiem(), k in gia.cat
                self._ra(200, {'claude': {'content': [{'type': 'thinking', 'thinking': ''}, {'type': 'text', 'text': s}], 'stop_reason': 'max_tokens' if cat else 'end_turn', 'usage': {'input_tokens': 1000, 'output_tokens': 500}},
                               'gpt': {'status': 'incomplete' if cat else 'completed', 'incomplete_details': {'reason': 'max_output_tokens'} if cat else None, 'output': [{'type': 'reasoning'}, {'type': 'message', 'content': [{'type': 'output_text', 'text': s}]}], 'usage': {'input_tokens': 1000, 'output_tokens': 500}},
                               'gemini': {'candidates': [{'content': {'parts': [{'text': 'nghĩ', 'thought': True}, {'text': s}]}, 'finishReason': 'MAX_TOKENS' if cat else 'STOP'}], 'usageMetadata': {'promptTokenCount': 1000, 'candidatesTokenCount': 300, 'thoughtsTokenCount': 200}}}[n])
        self.sv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.goc = f'http://127.0.0.1:{self.sv.server_address[1]}'
        threading.Thread(target=self.sv.serve_forever, daemon=True).start()

    def cua(self, k):
        return [g for g in self.nhan if g[1] == k]

    def tat(self):
        self.sv.shutdown()
        self.sv.server_close()


def kieu_goi(nha, d):
    """Gói gửi đi đúng dạng tài liệu từng nhà, không nhờ họ giữ lại câu trả lời."""
    if nha == 'claude':
        return set(d) == {'model', 'max_tokens', 'system', 'output_config', 'messages'} and d['system'][0]['cache_control'] == {'type': 'ephemeral'}
    if nha == 'gpt':
        return d['store'] is False and isinstance(d['input'], str) and d['max_output_tokens'] > 0
    return d['store'] is False and d['contents'][0]['role'] == 'user' and re.fullmatch(r'\d+', str(d['generationConfig']['maxOutputTokens'])) is not None


MAT = 'BIMAT' + secrets.token_hex(6)


def kiem(t):
    """Máy giả nhận đúng nhà theo khóa, khóa lạ thì từ chối."""
    import urllib.error
    import urllib.request
    g = Gia()
    try:
        def goi(**dau):
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(g.goc + '/v1/x', b'{}', {k.replace('_', '-'): v for k, v in dau.items()}), timeout=5) as r:
                    return set(json.loads(r.read()))
            except urllib.error.HTTPError as e:
                return e.code
        t.ok('máy AI giả phân biệt ba nhà, khóa lạ bị từ chối', 'content' in goi(x_api_key=KHOA['claude']) and 'output' in goi(authorization='Bearer ' + KHOA['gpt']) and 'candidates' in goi(x_goog_api_key=KHOA['gemini']) and goi(x_api_key='la') == 401)
    finally:
        g.tat()


kiem.dich_vu = True
