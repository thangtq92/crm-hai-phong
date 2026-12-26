"""Bạn tự chạy một lần: tạo khóa, cấp quyền Google Drive, gửi thử bản đầu tiên.

Chạy lại được: bước nào xong rồi thì bỏ qua (khóa), quyền Drive thì cấp lại.
"""
import base64
import glob
import hashlib
import http.server
import json
import os
import secrets
import subprocess
import sys
import urllib.parse
import urllib.request
import webbrowser

DAY = os.path.dirname(os.path.abspath(__file__))
NHA = os.path.expanduser('~')
KHOA = os.path.join(NHA, 'Documents', 'Khoa sao luu CRM')
QUYEN = 'https://www.googleapis.com/auth/drive.file'
SSH = ['ssh', '-i', os.path.join(NHA, '.ssh', 'vps-hpg.pem'), '-o', 'IdentitiesOnly=yes',
       '-o', 'BatchMode=yes', 'root@150.95.105.189']


def may_chu(lenh, vao=None):
    return subprocess.run(SSH + [lenh], input=vao, check=True)


def tim_ung_dung():
    """Tệp client_secret_….json tải từ Google, mặc định nằm ở Downloads."""
    ds = sys.argv[1:] or sorted(glob.glob(os.path.join(NHA, 'Downloads', 'client_secret*.json')),
                                key=os.path.getmtime)
    if not ds:
        sys.exit('Chưa thấy tệp client_secret….json trong Downloads. Làm bước 1 trong HUONG-DAN.md trước.')
    d = json.load(open(ds[-1], encoding='utf-8')).get('installed')
    if not d:
        sys.exit('Tệp này không phải loại "Desktop app". Tạo lại đúng loại rồi chạy lại.')
    print('Dùng tệp ứng dụng:', ds[-1])
    return d


def xin_quyen(ud):
    ma_kiem, trang_thai, kq = secrets.token_urlsafe(64), secrets.token_urlsafe(24), {}

    class Nhan(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            dung = secrets.compare_digest(q.get('state', ''), trang_thai)
            if dung:
                kq.update(q)
            self.send_response(200 if dung else 400)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write('Xong, bạn quay lại cửa sổ lệnh nhé.'.encode() if dung else b'')

        def log_message(self, *a):
            pass

    with http.server.HTTPServer(('127.0.0.1', 0), Nhan) as m:
        ve = f'http://127.0.0.1:{m.server_port}'
        url = 'https://accounts.google.com/o/oauth2/v2/auth?' + urllib.parse.urlencode({
            'client_id': ud['client_id'], 'redirect_uri': ve, 'response_type': 'code', 'scope': QUYEN,
            'access_type': 'offline', 'prompt': 'consent select_account', 'state': trang_thai,
            'code_challenge_method': 'S256', 'code_challenge': base64.urlsafe_b64encode(
                hashlib.sha256(ma_kiem.encode()).digest()).rstrip(b'=').decode()})
        print('\nTrình duyệt sẽ mở. Chọn tài khoản Google của CÔNG TY rồi bấm đồng ý.')
        print('Nếu không tự mở, dán địa chỉ này vào trình duyệt:\n' + url + '\n')
        webbrowser.open(url)
        while not kq:
            m.handle_request()
    if 'code' not in kq:
        sys.exit('Chưa được cấp quyền: ' + kq.get('error', '?'))
    than = urllib.parse.urlencode({
        'client_id': ud['client_id'], 'client_secret': ud['client_secret'], 'code': kq['code'],
        'code_verifier': ma_kiem, 'grant_type': 'authorization_code', 'redirect_uri': ve}).encode()
    t = json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token', than, timeout=60))
    if QUYEN not in t.get('scope', '').split() or not t.get('refresh_token'):
        sys.exit('Google chưa cấp đủ quyền. Chạy lại và nhớ tích ô Google Drive.')
    y = urllib.request.Request('https://www.googleapis.com/drive/v3/about?fields=user(emailAddress)',
                               headers={'Authorization': 'Bearer ' + t['access_token']})
    return t['refresh_token'], json.load(urllib.request.urlopen(y, timeout=60))['user']['emailAddress']


def main():
    ud = tim_ung_dung()
    if not os.path.exists(os.path.join(KHOA, 'khoa-mo.pfx')):
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        os.path.join(DAY, 'tao-khoa.ps1'), '-ThuMuc', KHOA], check=True)
    ma, thu = xin_quyen(ud)
    if input(f'Bản sao lưu sẽ gửi vào Drive của {thu}. Đúng thì gõ c rồi Enter: ').strip().lower() != 'c':
        sys.exit('Đã dừng, chưa gửi gì. Chạy lại để chọn tài khoản khác.')
    pem = open(os.path.join(KHOA, 'khoa-cong-khai.pem'), 'rb').read()
    cau_hinh = json.dumps({'client_id': ud['client_id'], 'client_secret': ud['client_secret'],
                           'refresh_token': ma}).encode()
    dat = 'umask 077; mkdir -p /etc/crm-sao-luu; cat > /etc/crm-sao-luu/'
    may_chu(dat + 'khoa-cong-khai.pem', pem)
    may_chu(dat + 'drive.json', cau_hinh)
    print('\nĐang gửi thử bản đầu tiên...')
    may_chu('/usr/local/sbin/sao-luu-crm && /usr/local/sbin/gui-drive-crm')
    print(f'\nXong. Chép thư mục "{KHOA}" ra USB và cất mật khẩu ở nơi khác.')
    print('Mất khóa hoặc quên mật khẩu thì không ai mở được bản sao lưu nữa.')


if __name__ == '__main__':
    main()
