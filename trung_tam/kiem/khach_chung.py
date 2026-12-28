"""Dùng chung cho bài kiểm khách thuê: người bấm giả và cách mở CRM của khách y như dịch vụ trên máy chủ."""
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import time


class Nguoi:
    def __init__(self, cong):
        self.cong, self.ck = cong, ''

    def goi(self, m, d, b=None, tho=False, **h):
        c = http.client.HTTPConnection('127.0.0.1', self.cong, timeout=60)
        c.request(m, d, json.dumps(b or {}) if m == 'POST' else None, {'X-CRM': '1', 'Cookie': self.ck, 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0', 'X-Forwarded-For': '203.0.113.9', 'X-Forwarded-Proto': 'https', **h})
        r = c.getresponse()
        chu = r.read()
        for v in r.headers.get_all('Set-Cookie') or []:
            if re.match(r'hp\d*=', v):
                self.ck = v.split(';')[0]
        self.mime = r.headers.get('Content-Type') or ''
        c.close()
        return (r.status, chu) if tho else (r.status, json.loads(chu))

    get = lambda s, d, **k: s.goi('GET', d, **k)
    post = lambda s, d, b=None, **k: s.goi('POST', d, b, **k)


def mo_khach(ma, H, T, DV):
    """Chạy đúng như crm-khach@.service: biến môi trường lấy từ tệp dịch vụ và tệp khach-crm vừa ghi."""
    mt = {k: v for k, v in os.environ.items() if not k.startswith(('HP_', 'CRM_'))}
    dv = DV.replace('%i', ma)
    for dong in re.findall(r'(?m)^Environment=(.*)$', dv):
        mt |= {k: (T + v if v.startswith('/') else v) for k, v in (x.split('=', 1) for x in dong.split())}
    with socket.socket() as s:  # cổng 88xx trên máy phát triển có thể đang bận
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
    mt['HP_PORT'] = str(cong)
    if os.name == 'nt':
        del mt['TZ']  # Windows đọc tên múi giờ này thành UTC
    f = open(os.path.join(T, ma + '.log'), 'wb')
    p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(H, 'chay.py')], cwd=H, env=mt, stdout=f, stderr=f)
    n = Nguoi(cong)
    for _ in range(200):
        try:
            if n.get('/healthz')[1].get('khach') == ma:
                return p, cong
        except (OSError, http.client.HTTPException, ValueError):
            pass
        time.sleep(.1)
    raise SystemExit(f'Khách {ma} không mở được: ' + open(os.path.join(T, ma + '.log'), encoding='utf-8', errors='replace').read()[-1500:])
