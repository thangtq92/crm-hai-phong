"""Cách băm mật khẩu: dạng cũ vẫn vào được, tự nâng lên mức OWASP ở lần đăng nhập đúng kế tiếp, chưa tới ngày thì chưa nâng, không ai bị khóa ngoài.
Chạy: python -X utf8 -B trung_tam/kiem/mat_khau_kiem.py"""
import http.client
import os
import re
import sqlite3
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

with May(8743) as m:
    kt = m.kt
    tep = os.path.join(m.tam, 'trung-tam', 'crm.db')

    def db(sql, *a):
        c = sqlite3.connect(tep, timeout=10)
        try:
            r = c.execute(sql, a).fetchall()
            c.commit()
            return r
        finally:
            c.close()

    def vao(ten, mk):
        return Nguoi(m.cong).post('/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': mk})[0]

    def trong(ma):
        """Chạy một đoạn mã trong đúng bộ mã, đúng dữ liệu của máy thử. Mật khẩu đi qua biến môi trường."""
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f'import os,sys; sys.path.insert(0,{GOC!r}); from trung_tam import nen; mk=os.environ["NS_MK"]; ' + ma], capture_output=True, text=True, encoding='utf-8',
                           env={**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an'), 'NS_MK': m.mk})
        assert r.returncode == 0, r.stderr[-600:]
        return r.stdout.strip()
    mk = lambda ten: db('SELECT mk FROM tai_khoan WHERE ten_dang_nhap=?', ten)[0][0]  # noqa: E731
    MOI, CU = re.compile(r's14\.8\.5\$[0-9a-f]{32}\$[0-9a-f]{128}'), re.compile(r'[0-9a-f]{32}\$[0-9a-f]{128}')

    cu = trong('print(nen.bam_mk(mk, False))')
    kt('dạng cũ vẫn đọc được, đúng dạng của bản phần mềm trước', CU.fullmatch(cu), cu[:20])
    db("UPDATE tai_khoan SET mk=? WHERE ten_dang_nhap IN ('a','b','tn')", cu)
    # Nơi đang chạy vừa nhận bản mới: chưa tới ngày
    db("INSERT OR REPLACE INTO rieng VALUES('mk_nang_tu','2099-01-01T00:00:00')")
    kt('chưa tới ngày: mật khẩu cũ vào được', vao('a', m.mk) == 200)
    kt('chưa tới ngày: giữ dạng cũ để còn quay về bản trước được', mk('a') == cu)
    kt('chưa tới ngày: đổi mật khẩu cũng ghi dạng cũ', trong('print(nen.bam_mk(mk))')[:4] != 's14.')
    # Tới ngày
    db("UPDATE rieng SET gia_tri='2020-01-01T00:00:00' WHERE khoa='mk_nang_tu'")
    kt('gõ sai thì không vào được, không nâng', vao('a', m.mk + 'x') == 401 and mk('a') == cu)
    kt('gõ đúng thì vào được và tự nâng', vao('a', m.mk) == 200 and MOI.fullmatch(mk('a')), mk('a')[:12])
    sau = mk('a')
    kt('sau khi nâng: vẫn vào được bằng đúng mật khẩu cũ, sai vẫn bị từ chối, không băm lại lần nữa', vao('a', m.mk) == 200 and vao('a', 'x' + m.mk) == 401 and mk('a') == sau)
    kt('người chưa đăng nhập lại thì chưa đổi gì', mk('b') == cu)
    kt('hai người cùng mật khẩu, muối khác nhau', vao('tn', m.mk) == 200 and mk('tn') != sau)
    # Chuỗi băm lạ, hỏng
    lot = trong("""
h = nen.bam_mk(mk, True); o = h.split('$'); lot = []
for x in ('', None, '$', '$$', 's14.8.5$$', 's14.8.5$zz$zz', 'x$' + o[1] + '$' + o[2], 's1.1.1$' + o[1] + '$' + o[2], o[1] + '$' + o[2], h[:-1], h + '0'):
    try:
        if nen.dung_mk(mk, x): lot.append(x)
    except ValueError: pass
print(lot, nen.dung_mk(mk, h))""")
    kt('chuỗi băm bị cắt, bị sửa, bị hạ độ khó: không cho vào', lot == '[] True', lot[:200])

    # Người ngoài gửi nửa ký tự lẻ: từ chối gọn, không ghi vết lỗi (May tự hỏng khi nhật ký có Traceback). Biểu tượng đủ hai nửa thì vẫn đọc được
    kt('nửa ký tự lẻ ở tên hay mật khẩu: báo dữ liệu chưa đúng', [vao('\ud800', 'x'), vao('khong-co-ai', '\ud800'), vao('khong-co-ai', '\U0001f600')] == [400, 400, 401])

    def tho(than):
        """Gửi đúng dãy byte này: người ngoài không bị buộc viết JSON như trình duyệt."""
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=30)
        c.request('POST', '/tt/api/vao', than, {'X-CRM': '1'})
        ma = c.getresponse().status
        c.close()
        return ma
    le = '{"ten_dang_nhap":"x","mat_khau":"%s"}'
    kt('nửa ký tự lẻ viết bằng byte thô hay UTF-16: cũng từ chối gọn', [tho((le % '\ud800').encode('utf-8', 'surrogatepass')), tho((le % r'\ud800').encode('utf-16-le')), tho((le % 'x').encode())] == [400, 400, 401])

    # Đo thời gian không đoán được tên nào có thật, tài khoản nào chưa nâng
    db("UPDATE tai_khoan SET mk=? WHERE ten_dang_nhap='b'", cu)
    g = {k: [] for k in ('a', 'b', 'khong-co-ai')}
    for _ in range(6):
        for k in g:
            t = time.perf_counter()
            vao(k, 'sai-mat-khau')
            g[k].append(time.perf_counter() - t)
    tb = {k: statistics.median(v) for k, v in g.items()}
    print('  Một lần đăng nhập sai (giây): ' + ', '.join(f'{k} {v:.2f}' for k, v in tb.items()))
    kt('tên đã nâng, chưa nâng, không có thật: mất thời gian gần như nhau', max(tb.values()) < min(tb.values()) * 1.6, tb)
