"""Kiểm khóa xem từ xa: ai tạo được, khóa mở đúng một đường, hết hạn, bỏ, dò khóa, không lộ dữ liệu.
Chạy: python -X utf8 -B trung_tam/kiem/xem_tu_xa_kiem.py"""
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

K, X = '/tt/api/so-loi/khoa', '/tt/api/so-loi/tu-xa'

with May(8743) as m:
    kt = m.kt

    def goi(khoa=None, duong=X, method='GET', dau='Bearer '):
        r = urllib.request.Request(f'http://127.0.0.1:{m.cong}{duong}', method=method, headers={'X-CRM': '1', **({'Authorization': dau + khoa} if khoa else {})}, data=b'{}' if method == 'POST' else None)
        try:
            with urllib.request.urlopen(r, timeout=15) as f:
                return f.status, json.loads(f.read())
        except urllib.error.HTTPError as e:
            t = e.read()
            return e.code, json.loads(t) if t[:1] == b'{' else {}

    a, chu = m.nguoi('a'), m.nguoi('chu')
    tao = lambda n, **k: n.post(K, {'viec': 'tao', 'mat_khau': m.mk, **k})  # noqa: E731
    kt('nhân viên không xem, không tạo được', a.get(K)[0] == 403 and tao(a)[0] == 403)
    kt('Chủ hệ thống khác không tạo được', chu.get(K)[1] == {'duoc': False} and tao(chu)[0] == 403)
    p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p if os.path.exists(p) else os.path.join(m.tam, 'trung-tam', 'nhan-su.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    kt('chưa có khóa', q.get(K)[1]['co'] is False)
    kt('chưa có khóa thì đường từ xa đóng', goi('hpx_' + 'a' * 43)[0] == 401 and goi()[0] == 401)
    kt('sai mật khẩu, sai việc thì không tạo', tao(q, mat_khau='sai')[0] == 400 and tao(q, viec='la')[0] == 400 and not q.get(K)[1]['co'])
    ma, r = tao(q)
    k1 = r.get('khoa', '')
    kt('tạo được khóa', ma == 200 and bool(re.fullmatch(r'hpx_[\w-]{43}', k1)))
    luu = c.execute("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'").fetchone()[0]
    kt('chỉ lưu dấu băm, màn không trả lại khóa', k1 not in luu and k1[4:] not in luu and set(q.get(K)[1]) == {'duoc', 'co', 'tao', 'het', 'dung'})

    # ---------- Dữ liệu trả ra ----------
    s = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'so-loi.db'), timeout=10, isolation_level=None)
    s.execute("INSERT INTO su_co(van,ma,nguon,muc,loai,noi,loi,dau,kem,dau_tien,cuoi,lan,ghi) VALUES('v','trung-tam','may-chu','loi','KeyError','GET /x','khách 0912345678 a@b.vn','[\"a.py:1 \\\"Nguyễn Mẫu\\\"\"]','{\"may\":\"iPhone\"}','2026-12-22T08:00:00','2026-12-22T08:00:00',3,'ghi chú riêng')")
    ma, d = goi(k1)
    chu_ra = json.dumps(d, ensure_ascii=False)
    kt('khóa đúng thì đọc được', ma == 200 and set(d) == {'ban', 'luc', 'loi', 'suc_khoe'} and any(r['loai'] == 'KeyError' for r in d['loi']), chu_ra)
    kt('che lại số điện thoại, email, tên; không trả thiết bị, ghi chú', not any(t in chu_ra for t in ('0912345678', 'a@b.vn', 'Nguyễn Mẫu', 'iPhone', 'ghi chú riêng')), chu_ra)
    ten = [r[0] for r in c.execute('SELECT ten FROM tai_khoan UNION SELECT ten_dang_nhap FROM tai_khoan') if r[0] and len(r[0]) > 3]
    kt('không có tên, tài khoản nhân viên', ten and not [t for t in ten if t in chu_ra])
    kt('có ghi lần dùng cuối', bool(q.get(K)[1]['dung']))

    # ---------- Khóa chỉ mở một đường ----------
    kt('không mở đường nào khác', [goi(k1, u)[0] for u in ('/tt/api/so-loi', '/tt/api/suc-khoe', '/tt/api/nhan-su', '/tt/api/so-yeu-cau', K, '/tt/api/nhat-ky')] == [401] * 6)
    kt('không ghi được gì', goi(k1, X, 'POST')[0] in (404, 405) and goi(k1, '/tt/api/so-loi/danh-dau', 'POST')[0] == 401)
    kt('sai kiểu dòng khóa thì đóng', [goi(k1, dau=v)[0] for v in ('Basic ', '', 'bearer ')] == [401] * 3 and goi(k1 + 'a')[0] == 401)

    # ---------- Đổi, hết hạn, bỏ ----------
    k2 = tao(q)[1]['khoa']
    kt('đổi khóa thì khóa cũ hỏng ngay', goi(k1)[0] == 401 and goi(k2)[0] == 200)
    cu = json.loads(c.execute("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'").fetchone()[0])
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='xem_tu_xa'", (json.dumps(cu | {'het': '2020-01-01T00:00:00'}),))
    kt('hết hạn thì đóng', goi(k2)[0] == 401 and q.get(K)[1]['co'] is False)
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='xem_tu_xa'", (json.dumps(cu),))
    kt('dò khóa thì bị chặn, khóa đúng vẫn chạy', 429 in [goi('hpx_' + 'b' * 43)[0] for _ in range(12)] and goi(k2)[0] == 200)
    kt('gọi dồn thì bị chặn', 429 in [goi(k2)[0] for _ in range(35)])
    kt('bỏ khóa cần mật khẩu', q.post(K, {'viec': 'bo'})[0] == 400 and q.post(K, {'viec': 'bo', 'mat_khau': m.mk})[0] == 200 and goi(k2)[0] in (401, 429))  # 429: vừa dò sai nhiều lần ở trên
    kt('nhật ký có ghi, không có khóa', c.execute("SELECT COUNT(*) FROM nhat_ky WHERE viec='Khóa xem từ xa'").fetchone()[0] == 3 and not any('hpx_' in str(r) for r in c.execute('SELECT * FROM nhat_ky')))
    c.close()
    s.close()
