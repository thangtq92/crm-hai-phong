"""Chạy sau https (HP_PROXY=1): địa chỉ thật của người dùng, cookie Secure, người ngoài không tạo được Chủ hệ thống.
Chạy: python -X utf8 -B trung_tam/kiem/sau_proxy.py"""
import http.client, json, os, secrets, socket, subprocess, sys, tempfile, time
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
hong = 0


def kt(ten, dung, them=''):
    global hong
    hong += not dung
    print(('  đạt  ' if dung else '  HỎNG ') + ten, '' if dung else them)


def thu(proxy):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as T, socket.socket() as s:
        s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
        os.makedirs(os.path.join(T, 'da'))
        p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(H, 'chay.py')], cwd=H, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env={**os.environ, 'HP_PORT': str(port), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': os.path.join(T, 'dl'), 'HP_DU_AN': os.path.join(T, 'da'), 'HP_PROXY': proxy})

        def goi(m, d, b=None, **h):
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
            c.request(m, d, json.dumps(b) if b is not None else None, {'X-CRM': '1', 'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0', **{k.replace('_', '-'): v for k, v in h.items()}})
            r = c.getresponse(); t = json.loads(r.read()); c.close()
            return r.status, t, (r.headers.get_all('Set-Cookie') or [''])[-1]  # cookie phiên luôn đứng cuối, trước nó là cookie nhận ra máy
        try:
            for _ in range(150):
                try: goi('GET', '/tt/api/toi'); break
                except (OSError, http.client.HTTPException): time.sleep(.1)  # máy chủ chưa mở mà cổng nằm trong dải cổng tạm thì có lúc máy tự nối vào chính nó
            ngoai = dict(X_Forwarded_For='203.0.113.9', X_Forwarded_Proto='https')
            mk, cai = secrets.token_urlsafe(16), None
            cai = {'ten': 'Chủ thử', 'ten_dang_nhap': 'chuthu@thu.vn', 'mat_khau': mk}
            if proxy == '1':
                kt('Người ngoài không được mời tạo Chủ, kể cả khi giả tên máy', not goi('GET', '/tt/api/toi', **ngoai, Host='localhost')[1]['tai_may_chu'])
                kt('Giả thêm 127.0.0.1 vào đầu chuỗi địa chỉ cũng không được', not goi('GET', '/tt/api/toi', X_Forwarded_For='127.0.0.1, 203.0.113.9', Host='localhost')[1]['tai_may_chu'])
                st = goi('POST', '/tt/api/cai', cai, **ngoai, Host='localhost'); kt('Người ngoài gọi thẳng lệnh tạo Chủ: bị từ chối', st[0] == 403, st[:2])
            kt('Trên chính máy chủ thì tạo được Chủ', goi('GET', '/tt/api/toi')[1]['tai_may_chu'] and goi('POST', '/tt/api/cai', cai)[0] == 200)
            vao = goi('POST', '/tt/api/vao', {'ten_dang_nhap': 'chuthu@thu.vn', 'mat_khau': mk}, **ngoai)
            kt('Đăng nhập qua https: cookie ' + ('chỉ đi qua https' if proxy == '1' else 'như cũ vì không khai proxy'), vao[0] == 200 and ('; Secure' in vao[2]) == (proxy == '1'), vao)
            if proxy == '1':
                kt('Đăng nhập trên máy chủ: cookie không buộc https', 'Secure' not in goi('POST', '/tt/api/vao', {'ten_dang_nhap': 'chuthu@thu.vn', 'mat_khau': mk})[2])
            for _ in range(40): sai = goi('POST', '/tt/api/vao', {'ten_dang_nhap': 'nguoila', 'mat_khau': 'sai'}, **ngoai)
            khac = goi('POST', '/tt/api/vao', {'ten_dang_nhap': 'chuthu@thu.vn', 'mat_khau': mk}, X_Forwarded_For='198.51.100.7', X_Forwarded_Proto='https')
            if proxy == '1': kt('Một nơi dò mật khẩu 40 lần: nơi đó bị chặn, người ở nơi khác vẫn vào được', sai[0] == 429 and khac[0] == 200, (sai[:2], khac[:2]))
            if proxy == '1':  # nhiều nơi cùng dò một tài khoản
                tu = lambda ip, mk_, ten='chuthu@thu.vn': goi('POST', '/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk_}, X_Forwarded_For=ip, X_Forwarded_Proto='https')
                def don(ten): return [tu(f'192.0.2.{i % 5 + 1}', 'sai', ten)[0] for i in range(25)]
                r = don('chuthu@thu.vn'); kt('Dò một tên từ 5 nơi: quá 20 lần sai thì các nơi đó bị chặn', r == [401] * 20 + [429] * 5, r)
                r = [tu('192.0.2.50', 'sai')[0] for _ in range(3)]; kt('Nơi lạ mới tới chỉ còn một lần thử', r == [401, 429, 429], r)
                r = [tu('198.51.100.7', 'sai')[0], tu('198.51.100.7', 'sai')[0], tu('198.51.100.7', mk)[0]]; kt('Nơi Chủ từng đăng nhập vẫn vào như thường, gõ nhầm vẫn thử lại được', r == [401, 401, 200], r)
                r = tu('192.0.2.77', mk); kt('Người ngoài dò không khóa được Chủ: đúng mật khẩu thì nơi mới cũng vào được', r[0] == 200, r[:2])
                r = [tu(f'2001:db8:5:6::{i}', 'sai', 'tenv6')[0] for i in range(1, 11)]; kt('Đổi địa chỉ trong một dải IPv6 vẫn tính là một nơi', r == [401] * 8 + [429] * 2, r)
                r = don('ten-khong-co'), tu('192.0.2.1', 'sai', 'ten-khong-co')[1], tu('192.0.2.1', 'sai')[1]; kt('Tên không có thật cũng bị chặn y như vậy, câu báo giống nhau', 429 in r[0] and r[1] == r[2], r)
                ck = vao[2].split(';')[0]
                r = [goi('POST', '/tt/api/doi-mk', {'cu': mk, 'moi': mk + 'x'}, Cookie=ck, X_Forwarded_For='198.51.100.8', X_Forwarded_Proto='https')[0], tu('198.51.100.7', mk + 'x')[0]]; kt('Đang bị dò, Chủ vẫn đổi được mật khẩu', r == [200, 200], r)
        finally:
            p.terminate(); p.wait(15)


thu('1'); thu('')
print('Đạt hết' if not hong else f'{hong} phép hỏng'); sys.exit(bool(hong))
