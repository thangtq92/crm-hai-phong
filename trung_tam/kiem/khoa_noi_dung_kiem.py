"""Kiểm phần ghi nơi đang dùng khóa CRM cấp: đúng lý do bị từ chối, không lưu khóa, chữ lạ bị bỏ, có trần, đúng người xem; và lệnh ban-cat/doc_yeu_cau.py.
Chạy: python -X utf8 -B trung_tam/kiem/khoa_noi_dung_kiem.py"""
import contextlib
import io
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, os.path.join(GOC, 'ban-cat'))
import doc_yeu_cau  # noqa: E402

D, G, K, X = '/tt/api/khoa-ket-noi/noi', '/tt/api/so-yeu-cau/giao-doi', '/tt/api/so-yeu-cau/khoa', '/tt/api/so-yeu-cau/tu-xa'

with May(8769) as m:
    kt = m.kt
    p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p if os.path.exists(p) else os.path.join(m.tam, 'trung-tam', 'nhan-su.db'), timeout=10, isolation_level=None)

    def goi(khoa=None, noi=None, duong=X):
        y = urllib.request.Request(f'http://127.0.0.1:{m.cong}{duong}', headers={**({'Authorization': 'Bearer ' + khoa} if khoa else {}), **({'X-CRM-Noi': noi} if noi else {})})
        try:
            with urllib.request.urlopen(y, timeout=15) as f:
                return f.status
        except urllib.error.HTTPError as e:
            return e.code

    a, chu = m.nguoi('a'), m.nguoi('chu')
    kt('nhân viên, Chủ không duyệt bản thì không xem được', [a.get(D)[0], chu.get(D)[0]] == [403, 403])
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')

    def xem():
        return next(k for k in q.get(D)[1]['cap'] if k['ma'] == 'yc_tu_xa')

    def dau():
        time.sleep(.15)  # ghi sau khi đã trả lời
        return (xem()['noi'] or [{}])[0]

    kt('chưa ai gọi thì trống', xem()['noi'] == [] and xem()['vuong'] is None)
    goi('hpy_' + 'a' * 43, 'qt|cloud||A0')
    kt('CRM chưa có khóa', dau().get('kq') == 'chua', dau())
    k1 = q.post(K, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    kt('đúng khóa', goi(k1, 'qt|cloud|cse_abcdef123|%C4%90%E1%BB%99i') == 200 and {k: dau().get(k) for k in ('kq', 'tk', 'may', 'phien', 'ten')} == {'kq': 'tot', 'tk': 'qt', 'may': 'cloud', 'phien': 'session_abcdef123', 'ten': 'Đội'}, dau())
    kt('dùng được thì không còn chỗ vướng', xem()['vuong'] is None and q.get(G)[1]['chan'] is None)
    time.sleep(1.1)  # giờ ghi tới giây: lượt sau phải mới hơn hẳn
    k2 = q.post(K, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    for ten, khoa, can in (('A1', k1, 'cu'), ('A2', 'giu-cho', 'giu_cho'), ('A3', None, 'khong'), ('A4', 'hpx_' + 'a' * 43, 'nham'), ('A5', k2[:-3], 'dang'), ('A6', 'hpy_' + 'b' * 43, 'la')):
        ma = goi(khoa, f'lc|cloud|cse_nguoila123|{ten}')
        r = next((r for r in (dau(), *xem()['noi']) if r.get('ten') == ten), {})
        kt(f'bị từ chối vì {can}', ma == 401 and r.get('kq') == can and r.get('tk') == 'lc' and r['la'] is (can != 'cu') and bool(r.get('phien')) is (can == 'cu'), (ma, r))
    kt('có chỗ vướng ở màn và ở hộp giao việc', (xem()['vuong'] or {}).get('ten') in ('A1', 'A2') and (q.get(G)[1]['chan'] or {}).get('tk') == 'lc')
    time.sleep(1.1)
    goi('giu-cho', 'lc|cloud||A9')  # máy chưa xác minh gọi sau cùng
    dau()
    kt('máy lạ gọi sau không che máy thật đang bị từ chối, khóa vẫn ở Cần làm ngay', ((xem()['vuong'] or {}).get('ten'), xem()['vuong']['la'], xem()['nhom']) == ('A1', False, 'lam') and (q.get(G)[1]['chan'] or {}).get('ten') == 'A1', xem()['vuong'])
    c.execute("UPDATE rieng SET gia_tri=json_set(gia_tri,'$.het','2020-01-01T00:00:00') WHERE khoa='yc_tu_xa'")
    kt('khóa hết hạn', goi(k2, 'th|may||A7') == 401 and dau().get('kq') in ('het', 'la') and any(r.get('ten') == 'A7' and r['kq'] == 'het' for r in xem()['noi']), xem()['noi'])
    luu = c.execute("SELECT gia_tri FROM rieng WHERE khoa='khoa_noi_dung'").fetchone()[0]
    kt('không lưu khóa hay dấu băm', not any(k[4:20] in luu for k in (k1, k2)) and json.loads(c.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_tu_xa'").fetchone()[0])['bam'] not in luu)
    kt('đường xem khóa cũ không lộ dấu băm', set(q.get(K)[1]) == {'duoc', 'co', 'tao', 'het', 'dung'})

    # ---------- Lệnh đọc việc ----------
    k3 = q.post(K, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:x','tay','Đã xóa','xoa','2026-12-29T07:00:00')")  # mã nhỏ trùng việc sổ đã ghi xong
    i = q.post('/tt/api/so-yeu-cau/muc', {'viec': 'them', 'hoi': 'Việc thử', 'uu': 3, 'tt': 'hang'})[1]['ma']
    goc = f'http://127.0.0.1:{m.cong}'

    def lenh(*b, khoa=None):
        cu, ra, loi = urllib.request.Request, io.StringIO(), io.StringIO()
        if khoa:  # đóng vai cổng mạng: thay chữ giữ chỗ bằng khóa thật
            doc_yeu_cau.urllib.request.Request = lambda u, headers: cu(u, headers=headers | {'Authorization': 'Bearer ' + khoa})
        try:
            with contextlib.redirect_stdout(ra), contextlib.redirect_stderr(loi):
                return doc_yeu_cau.main(list(b), goc), ra.getvalue(), loi.getvalue()
        finally:
            doc_yeu_cau.urllib.request.Request = cu
    ma, ra, _ = lenh(i, 'YC-99999', '--tk', 'qt', '--json', khoa=k3)
    kt('lệnh in đúng việc, báo việc không có', ma == 3 and [v['hoi'] for v in json.loads(ra)] == ['Việc thử'], ra)
    ma, ra, _ = lenh(i, '--tk', 'qt', khoa=k3)
    kt('mặc định in phiếu lệnh chuẩn, mục trống ghi rõ MISSING', ma == 0 and '# ROLE' in ra and f'<task id="{i}">' in ra and 'GOAL: Việc thử\n</draft>' in ra and '**[MISSING]**' in ra and '<|endoftext|>' in ra, ra[-700:])
    kt('thử khóa', lenh('--thu', '--tk', 'qt', khoa=k3)[0] == 0)
    ma, _, loi = lenh('--thu', '--tk', 'qt')
    kt('chưa gắn khóa thì in cách sửa', ma == 1 and 'Network secrets' in loi and 'Kết nối và khóa' in loi, loi)
    # Claude chỉ cho một bí mật mỗi địa chỉ (02/01/2027): chỉ bảo Add secret là người đã có một khóa CRM mất khóa đang dùng
    thieu = []
    for t in ('ban-cat/doc_yeu_cau.py', 'ban-cat/doc_so_loi.py', 'trung_tam/web/js/khoa-ket-noi-noi.js', 'trung_tam/web/js/pl-dieu-phoi.js', 'trung_tam/web/js/xem-tu-xa.js', 'trung_tam/web/js/phong-claude.js'):
        with open(os.path.join(GOC, t), encoding='utf-8') as f:
            chu = f.read()
        if ('Add secret' in chu and 'bút chì' not in chu) or 'ô bảo mật Claude mở ra' in chu or (t.endswith(('pl-dieu-phoi.js', 'xem-tu-xa.js')) and 'kknGan()' not in chu):
            thieu.append(t)
    kt('chỗ nào dạy gắn khóa cũng nói cách thêm khóa thứ hai', not thieu, thieu)
    os.environ['CRM_NOI'] = 'Đội <làm> việc.vn'
    kt('tên môi trường được làm sạch, tài khoản sai mẫu thì bỏ', doc_yeu_cau.noi('qtx').split('|')[0] == '' and '%3C' not in doc_yeu_cau.noi('qt') and '.' not in doc_yeu_cau.noi('qt'))

    # ---------- Khóa có dòng riêng: Authorization cầm khóa loại này đã cũ thì vẫn nói đúng lý do; cầm khóa khác thì là chưa gửi khóa ----------
    KX, LX = '/tt/api/so-loi/khoa', '/tt/api/so-loi/tu-xa'
    x1 = q.post(KX, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    q.post(KX, {'viec': 'tao', 'mat_khau': m.mk})
    goi(x1, 'lc|cloud||X1', LX)
    goi(k2, 'lc|cloud||X2', LX)
    time.sleep(.15)
    kq = {r.get('ten'): r['kq'] for k in q.get(D)[1]['cap'] if k['ma'] == 'xem_tu_xa' for r in k['noi']}
    kt('khóa Sổ lỗi: lý do đúng theo từng dòng tiêu đề', kq == {'X1': 'cu', 'X2': 'khong'}, kq)

    # ---------- Người lạ ----------
    truoc = len(xem()['noi'])
    for v in ('qt|cloud||<b>x</b>', 'qt|cloud||vao%20xau.vn', 'QT|cloud||x', 'qt|la||x', 'qt|cloud|session_<x>|x', 'x' * 900):
        goi('giu-cho', v)
    dau()
    het = json.dumps(xem()['noi'], ensure_ascii=False)
    kt('chữ lạ không lọt vào màn', not any(s in het for s in ('<b>', 'xau.vn', 'QT', '<x>')), het)
    for i in range(40):
        goi(None, f'qt|cloud||N{i}')
    dau()
    kt('có trần số nơi bị từ chối', len([r for r in xem()['noi'] if r['kq'] != 'tot']) <= 6, len(xem()['noi']))
    kt('lượt hỏng dồn dập không đẩy mất nơi dùng được', any(r.get('ten') == 'Đội' for r in xem()['noi']), truoc)
