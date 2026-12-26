"""Nạp khách từ Google Sheet, với máy chủ Google giả trên 127.0.0.1 và Sheet bịa. Không gọi ra internet."""
import datetime as dt
import io
import json
import os
import subprocess
import sys
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote

from crm import google_sheet as gs
from crm.api_nhap import bang_xlsx
from crm.core import Loi

ID = '1' + 'a' * 43
LINK = f'https://docs.google.com/spreadsheets/d/{ID}/edit#gid=0'
APPS = f'https://script.google.com/macros/s/{"b" * 40}/exec'


def xlsx(tab):
    """{tên tab: [dòng]} -> .xlsx nhiều tab, ghép từ các tệp một tab."""
    ra, g = io.BytesIO(), 'http://schemas.openxmlformats.org/'
    with zipfile.ZipFile(ra, 'w', zipfile.ZIP_DEFLATED) as z:
        for i, dong in enumerate(tab.values(), 1):
            z.writestr(f'xl/worksheets/sheet{i}.xml', zipfile.ZipFile(io.BytesIO(bang_xlsx(dong))).read('xl/worksheets/sheet1.xml'))
        z.writestr('xl/workbook.xml', f'<workbook xmlns="{g}spreadsheetml/2006/main" xmlns:r="{g}officeDocument/2006/relationships"><sheets>'
                   + ''.join(f'<sheet name="{t}" sheetId="{i}" r:id="r{i}"/>' for i, t in enumerate(tab, 1)) + '</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', f'<Relationships xmlns="{g}package/2006/relationships">'
                   + ''.join(f'<Relationship Id="r{i}" Type="{g}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(tab) + 1)) + '</Relationships>')
    return ra.getvalue()


class Google:
    """Trả .bang (list dòng, hoặc {tên tab: list dòng}) dạng xlsx, hoặc JSON nếu gửi đúng .khoa. .kieu: '' | 'khoa' (chưa chia sẻ) | 'la' (chuyển hướng ra ngoài) | 500."""
    def __init__(self, bang=()):
        self.bang, self.khoa, self.kieu, self.nhan, self.khoa_nhan = bang, '', '', [], []
        g = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def tra(self, ma, than=b'', **dau):
                self.send_response(ma)
                for k, v in dau.items():
                    self.send_header(k.replace('_', '-'), v)
                self.send_header('Content-Length', str(len(than)))
                self.end_headers()
                self.wfile.write(than)

            def do_GET(self):
                g.nhan.append(self.path)
                if g.kieu == 'khoa':
                    return self.tra(302, Location='https://accounts.google.com/ServiceLogin')
                if g.kieu == 'la':
                    return self.tra(302, Location=f'http://127.0.0.1:{g.cong + 1}/bi-mat')
                if g.kieu:
                    return self.tra(g.kieu)
                if '/tep/' not in self.path:  # Google thật cũng chuyển sang máy chủ tệp
                    return self.tra(302, Location=f'http://127.0.0.1:{g.cong}/tep/x')
                self.tra(200, xlsx(g.bang) if isinstance(g.bang, dict) else bang_xlsx(g.bang), Content_Disposition="attachment; filename*=UTF-8''" + quote('Khách cũ thử.xlsx'))

            def do_POST(self):
                q = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                g.nhan.append(self.path)
                g.khoa_nhan.append(q.get('khoa'))
                dung = q.get('khoa') == g.khoa
                tab = g.bang if isinstance(g.bang, dict) else {'Khách': g.bang}
                self.tra(200, json.dumps({'ten': 'Sheet kín', 'bang': {k: {'dong': v} for k, v in tab.items()}} if dung else {'loi': 'khoa'}).encode())
        self.sv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.cong = self.sv.server_address[1]
        self.url = f'http://127.0.0.1:{self.cong}'
        threading.Thread(target=self.sv.serve_forever, daemon=True).start()


def mo_lai(t, **env):
    """Mở lại máy chủ của nhóm với biến môi trường thêm."""
    t.sv.terminate()
    t.sv.wait()
    t.sv = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'server.py')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env={**os.environ, 'CRM_DB': t.db_path, 'CRM_PORT': str(t.port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1', **env})
    for _ in range(100):
        try:
            return t.la.get('me')
        except OSError:
            time.sleep(.1)


def kiem(t):
    ok, ql = t.ok, t.ql
    # Link
    ok('nhận link Sheet, dựng lại từ mã', gs.doc_link(LINK)[1] == f'https://docs.google.com/spreadsheets/d/{ID}/export?format=xlsx' == gs.doc_link(LINK.replace('/d/', '/u/0/d/'))[1])
    ok('nhận link Apps Script', gs.doc_link(APPS) == ('rieng', APPS))
    la = ['http://docs.google.com/spreadsheets/d/' + ID, f'https://docs.google.com.xau.vn/spreadsheets/d/{ID}', f'https://docs.google.com@127.0.0.1/spreadsheets/d/{ID}', f'https://docs.google.com:8080/spreadsheets/d/{ID}',
          'http://127.0.0.1:8686/', 'http://169.254.169.254/latest', 'file:///C:/Windows/win.ini', f'https://xau.vn/?u=https://docs.google.com/spreadsheets/d/{ID}', 'https://script.google.com/macros/s/../../x/exec', '', 'abc']
    lot = []
    for s in la:
        try:
            lot.append(gs.doc_link(s))
        except Loi:
            pass
    ok('link lạ bị từ chối', not lot, lot)
    chuyen, lot = gs._Chuyen(), []
    y = gs.urllib.request.Request('https://docs.google.com/x')
    for u in ('http://127.0.0.1/', 'https://127.0.0.1/', 'http://doc.googleusercontent.com/', 'https://googleusercontent.com.xau.vn/', 'https://a@doc.googleusercontent.com/', 'https://doc.googleusercontent.com:22/', 'https://xaugoogleusercontent.com/', 'file:///c:/x'):
        try:
            lot.append(chuyen.redirect_request(y, None, 302, '', {}, u))
        except Loi:
            pass
    ok('chỉ chuyển hướng sang googleusercontent.com', not lot and chuyen.redirect_request(y, None, 302, '', {}, 'https://doc-0s-sheets.googleusercontent.com/export/x'), lot)
    ok('bài kiểm không dùng được máy giả trên dữ liệu thật', not gs.THU)

    g = Google([['Họ tên', 'SĐT', 'Khu vực'], ['An', '0913000001', 'Hà Nội'], ['Bình', '913000002', ''], ['Sai', '12', ''], ['An lặp', '0913000001', '']])
    mo_lai(t, HP_THU_SHEET=g.url)
    tep = os.path.join(os.path.dirname(t.db_path), 'ket-noi-sheet.json')
    kn = lambda: json.load(open(tep, encoding='utf-8'))['khach']  # noqa: E731
    dem = lambda: t.sql('SELECT COUNT(*) FROM customers')[0][0]  # noqa: E731
    p = lambda viec, m=ql, **b: m.post('nhap_sheet/' + viec, loai='khach', **b)  # noqa: E731

    ok('link lạ qua API bị từ chối, không gọi đi đâu', p('xem', link='http://127.0.0.1:8686/')[0] == 400 and not g.nhan)
    g.kieu = 'khoa'
    st, d = p('xem', link=LINK)
    ok('Sheet chưa chia sẻ thì nói rõ cách mở', st == 400 and 'Chia sẻ' in d['loi'] and 'riêng tư' in d['loi'], d)
    g.kieu = 'la'
    st, d = p('xem', link=LINK)
    ok('chuyển hướng vào mạng nội bộ bị chặn', st == 400 and 'không phải của Google' in d['loi'], d)
    g.kieu = ''
    st, d = p('xem', link=LINK)
    ok('xem trước', st == 200 and d['dem'] == {'moi': 2, 'trung': 1, 'loi': 1} and d['ten'] == 'Khách cũ thử' and d['muc'][0]['moi'] == 2, d)
    ok('xem trước không ghi gì', dem() == 0 and not os.path.exists(tep))
    tuy = dict(chia_deu=[t.id1], moi_ngay=0, source='Zalo')
    ok('sale không nối, không đặt lịch được', p('nap', t.s1, link=LINK, tuy=tuy, bat='gio')[0] == 403 and p('ma', t.s1)[0] == 403 and p('lich', t.s1, bat='gio')[0] == 403)
    st, d = p('nap', link=LINK, tuy=tuy, bat='gio')
    ok('nạp', st == 200 and d['vua_nap'][0]['moi'] == 2 and dem() == 2 and d['bat'] == 'gio', d)
    ok('chia đúng người, lấy nguồn đã chọn', t.sql('SELECT DISTINCT owner_id,source FROM customers') == [(t.id1, 'Zalo')])
    t.sql("UPDATE customers SET name='An đã sửa', area='Huế' WHERE phone='0913000001'")
    st, d = p('nap')
    ok('nạp hai lần không nhân đôi', st == 200 and d['vua_nap'][0]['moi'] == 0 and dem() == 2, d)
    ok('không đè chỗ đã sửa tay', t.sql("SELECT name,area FROM customers WHERE phone='0913000001'") == [('An đã sửa', 'Huế')])
    ok('không trả link ra giao diện', ID not in json.dumps(ql.get('nhap_sheet', loai='khach')[1]))

    # Tự lấy trong nền: dòng mới vào, khách đã xóa không quay lại, lỗi thì hiện rồi lần sau tự khỏi
    def toi_luot(xong, **moi):
        k = json.load(open(tep, encoding='utf-8'))
        k['khach'].update({'kiem_luc': (dt.datetime.now() - dt.timedelta(hours=2)).isoformat(timespec='seconds'), **moi})
        with open(tep, 'w', encoding='utf-8') as f:
            json.dump(k, f, ensure_ascii=False)
        for _ in range(100):
            time.sleep(.1)
            try:
                if kn()['kiem_luc'] > k['khach']['kiem_luc'] and xong():
                    return True
            except (OSError, ValueError):
                pass
        return False
    ql.post('khach/xoa', id=t.sql("SELECT id FROM customers WHERE phone='0913000002'")[0][0])
    g.bang.insert(1, ['Cúc', '0913000003', ''])
    ok('tự lấy chạy nền', toi_luot(lambda: dem() == 2), dem())
    ok('chỉ thêm khách mới, khách đã xóa không quay lại', sorted(r[0] for r in t.sql('SELECT phone FROM customers')) == ['0913000001', '0913000003'])
    ok('ghi lại có gì mới', kn()['muc'][0]['moi'] == 1 and kn()['doi_luc'] == kn()['kiem_luc'], kn())
    g.kieu = 500
    ok('lỗi thì hiện rõ', toi_luot(lambda: kn().get('loi')) and 'Google' in ql.get('nhap_sheet', loai='khach')[1]['loi'])
    g.kieu = ''
    ok('lần sau tự thử lại', toi_luot(lambda: not kn()['loi']))
    t.sql('UPDATE users SET active=0 WHERE id=?', t.id1)
    g.bang.append(['Dậu', '0913000004', ''])
    ok('người nhận khách đã nghỉ thì báo, không đoán', toi_luot(lambda: 'không còn làm việc' in kn().get('loi', '')) and dem() == 2)
    t.sql('UPDATE users SET active=1 WHERE id=?', t.id1)

    # Đường riêng tư: khóa
    ma = p('ma')[1]['ma']
    khoa = ma.split("KHOA = '")[1].split("'")[0]
    g.khoa = 'khoa-khac'
    st, d = p('xem', link=APPS)
    ok('sai khóa thì báo', st == 400 and 'Khóa không khớp' in d['loi'], d)
    g.khoa = khoa
    st, d = p('xem', link=APPS)
    ok('Apps Script đọc được', st == 200 and d['kieu'] == 'rieng' and d['ten'] == 'Sheet kín' and d['dem']['moi'] == 1, d)
    st, d = p('nap', link=APPS, tuy=tuy, bat='ngay')
    ok('nối riêng tư', st == 200 and d['kieu'] == 'rieng' and d['bat'] == 'ngay', d)
    ok('đã lưu khóa đang dùng', kn()['khoa'] == khoa)
    ma2 = p('ma')[1]['ma']
    lo = json.dumps([ql.get('nhap_sheet', loai='khach')[1], p('nap')[1], ma2, ql.get('nhat_ky')[1], ql.get('meta')[1], t.sql('SELECT viec,chi_tiet FROM nhat_ky')], ensure_ascii=False)
    nk = os.path.join(os.path.dirname(t.db_path), 'loi.log')
    lo += open(nk, encoding='utf-8').read() if os.path.exists(nk) else ''
    ok('khóa không hiện lại, không vào nhật ký', khoa not in lo and 'b' * 40 not in lo and ID not in lo)
    ok('khóa không nằm trên link gửi đi', not any(khoa in n for n in g.nhan))
    # Khóa đang dùng chỉ tới đúng link đã nối; link khác của người khác dán vào thì không
    g.khoa_nhan.clear()
    la_ = APPS.replace('b' * 40, 'c' * 40)
    ok('link Apps Script khác không nhận được khóa đang dùng', p('xem', link=la_)[0] == 400 and p('nap', link=la_, tuy=tuy, bat='')[0] == 400 and khoa not in g.khoa_nhan and g.khoa_nhan, g.khoa_nhan and len(g.khoa_nhan))
    ok('link cũ vẫn dùng khóa cũ', p('xem', link=APPS)[0] == 200 and kn()['khoa'] == khoa)
    ok('đổi lịch', p('lich', bat='')[1]['bat'] == '' and p('lich', bat='phut')[0] == 400)
    ok('ngắt thì xóa cả link, khóa', p('ngat')[1]['da_noi'] is False and khoa not in open(tep, encoding='utf-8').read())

    # Lịch
    k, luc = {'link': 'x', 'bat': 'ngay', 'kiem_luc': '2026-05-01T09:00:00'}, dt.datetime
    ok('mỗi ngày một lần, sau 5 giờ sáng', not gs.den_luot(k, luc(2026, 5, 1, 23)) and not gs.den_luot(k, luc(2026, 5, 2, 4)) and gs.den_luot(k, luc(2026, 5, 2, 5)))
    k['bat'] = 'gio'
    ok('mỗi giờ; lỗi thì 15 phút thử lại', not gs.den_luot(k, luc(2026, 5, 1, 9, 50)) and gs.den_luot(k, luc(2026, 5, 1, 10)) and gs.den_luot({**k, 'loi': 'x'}, luc(2026, 5, 1, 9, 15)))
    ok('tắt thì thôi', not gs.den_luot({**k, 'bat': ''}, luc(2026, 6, 1)))
    g.sv.shutdown()
