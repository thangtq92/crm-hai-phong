"""Kiểm khóa đọc yêu cầu: chỉ người giao việc tạo được, chỉ trả việc đã duyệt và ảnh của việc đó, không mở đường khác, không đổi gì.
Chạy: python -X utf8 -B trung_tam/kiem/yc_tu_xa_kiem.py"""
import http.client
import json
import os
import re
import sqlite3
import struct
import sys
import urllib.error
import urllib.request
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)

K, X, D = '/tt/api/so-yeu-cau/khoa', '/tt/api/so-yeu-cau/tu-xa', '/tt/api/so-yeu-cau/duyet'


def png(r, c, mau):
    khuc = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))  # noqa: E731
    return b'\x89PNG\r\n\x1a\n' + khuc(b'IHDR', struct.pack('>IIBBBBB', r, c, 8, 2, 0, 0, 0)) + khuc(b'IDAT', zlib.compress((b'\0' + bytes(mau) * r) * c)) + khuc(b'IEND', b'')


with May(8747) as m:
    kt = m.kt

    def tho(khoa, duong=X, method='GET'):
        r = urllib.request.Request(f'http://127.0.0.1:{m.cong}{duong}', method=method, headers={'X-CRM': '1', **({'Authorization': 'Bearer ' + khoa} if khoa else {})}, data=b'{}' if method == 'POST' else None)
        try:
            with urllib.request.urlopen(r, timeout=15) as f:
                return f.status, f.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    doc = lambda k: json.loads(tho(k)[1])  # noqa: E731

    p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p if os.path.exists(p) else os.path.join(m.tam, 'trung-tam', 'nhan-su.db'), timeout=10, isolation_level=None)
    a, chu = m.nguoi('a'), m.nguoi('chu')
    kt('nhân viên, Chủ hệ thống khác không tạo được khóa', a.get(K)[0] == 403 and chu.get(K)[1] == {'duoc': False} and chu.post(K, {'viec': 'tao', 'mat_khau': m.mk})[0] == 403)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    kt('chưa có khóa thì đóng', [tho(k, u)[0] for k in ('', 'hpy_' + 'a' * 43) for u in (X, X + '/anh?ma=x')] == [401] * 4)
    kt('sai mật khẩu thì không tạo', q.post(K, {'viec': 'tao', 'mat_khau': 'sai'})[0] == 400)
    khoa = q.post(K, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    kt('khóa có dấu riêng, máy chỉ giữ dấu băm', bool(re.fullmatch(r'hpy_[\w-]{43}', khoa)) and khoa[4:] not in c.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_tu_xa'").fetchone()[0])
    kt('chưa duyệt việc nào thì danh sách trống', doc(khoa)['ds'] == [] and doc(khoa)['tong'] == 0)

    # ---------- Chỉ việc đã duyệt ----------
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:x','tay','Đã xóa','xoa','2026-12-29T07:00:00')")  # mã nhỏ có thể trùng việc sổ đã ghi xong
    them = lambda hoi, uu, tt: q.post('/tt/api/so-yeu-cau/muc', {'viec': 'them', 'hoi': hoi, 'uu': uu, 'tt': tt})[1]['id']  # noqa: E731
    thuong, gap, cho, tam, loai, gui = (them(*v) for v in (('Việc thường', 3, 'hang'), ('Việc gấp', 1, 'hang'), ('Việc chờ duyệt', 1, 'moi'), ('Việc lưu tạm', 1, 'hang'), ('Việc loại trừ', 1, 'hang'), ('Việc đã gửi', 2, 'hang')))
    for i, tt in ((tam, 'tam'), (loai, 'loai')):
        q.post(D, {'viec': 'dat', 'ids': [i], 'tt': tt})
    q.post(D, {'viec': 'gui', 'ids': [gui]})
    r = doc(khoa)
    kt('chỉ trả việc đã duyệt, việc gấp trước', [(d['hoi'], d['muc'], d['tt']) for d in r['ds']] == [('Việc gấp', 'Gấp', 'hang'), ('Việc đã gửi', 'Cao', 'gui'), ('Việc thường', 'Thường', 'hang')], r)
    kt('đọc xong việc vẫn ở nguyên ngăn', doc(khoa)['ds'] == r['ds'] and q.get(D + '?tt=hang')[1]['tong'] == 2)
    kt('việc người giao tạo không phải việc tự giao', r['tu_giao_cho'] == [] and [d['tu_giao'] for d in r['ds']] == [False] * 3)
    cu = c.execute('SELECT khoa FROM yc_muc WHERE id=?', (gui,)).fetchone()[0]
    c.execute("UPDATE yc_muc SET khoa='tay:kd#thu' WHERE id=?", (gui,))
    r2 = doc(khoa)
    kt('việc CRM tự giao được đánh dấu, nằm trong danh sách chờ cho lên', [d['tu_giao'] for d in r2['ds']] == [False, True, False] and r2['tu_giao_cho'] == [f'YC-{gui}'], r2)
    c.execute('UPDATE yc_muc SET khoa=? WHERE id=?', (cu, gui))
    q.post('/tt/api/so-yeu-cau/muc', {'viec': 'xoa', 'ids': [thuong]})
    kt('việc đã xóa thì thôi trả', [d['hoi'] for d in doc(khoa)['ds']] == ['Việc gấp', 'Việc đã gửi'])

    # ---------- Ảnh ----------
    def gan(i, mau):
        b = png(40, 20, mau)
        h = http.client.HTTPConnection('127.0.0.1', q.cong, timeout=20)
        h.request('POST', '/tt/api/so-yeu-cau/anh', b, {'Cookie': q.ck, 'Content-Type': 'application/octet-stream', 'X-CRM': '1'})
        ma = json.loads(h.getresponse().read())['ma']
        h.close()
        return ma, b, q.post('/tt/api/so-yeu-cau/anh/sua', {'viec': 'them', 'yc': i, 'anh': [[ma, 40, 20]]})[0]
    (co, byte_co, t1), (kin, _, t2) = gan(gap, (9, 9, 9)), gan(cho, (200, 9, 9))
    kt('việc đã duyệt có kèm ảnh, tên ảnh theo mã việc', t1 == t2 == 200 and doc(khoa)['ds'][0]['anh'] == [{'ten': f'YC-{gap}-1.jpg', 'ma': co}], doc(khoa))
    kt('lấy được đúng tệp ảnh', tho(khoa, f'{X}/anh?ma={co}') == (200, byte_co))
    kt('ảnh của việc chưa duyệt, mã lạ thì không có', [tho(khoa, f'{X}/anh?ma={v}')[0] for v in (kin, '', '../crm.db', '0' * 24)] == [404] * 4)

    # ---------- Khóa không mở gì khác ----------
    kt('không mở đường nào khác', [tho(khoa, u)[0] for u in (D, '/tt/api/so-yeu-cau', f'/tt/api/so-yeu-cau/anh?ma={co}', K, '/tt/api/so-loi/tu-xa', '/tt/api/nhan-su', '/tt/api/nhat-ky')] == [401] * 7)
    kt('không ghi được gì', tho(khoa, X, 'POST')[0] in (404, 405) and tho(khoa, D, 'POST')[0] == 401)
    khac = q.post('/tt/api/so-loi/khoa', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    kt('khóa xem Sổ lỗi không đọc được yêu cầu', tho(khac)[0] == 401)
    kt('gọi dồn thì bị chặn', 429 in [tho(khoa)[0] for _ in range(65)])
    kt('bỏ khóa thì hỏng ngay', q.post(K, {'viec': 'bo', 'mat_khau': m.mk})[0] == 200 and tho(khoa)[0] == 401 and q.get(K)[1]['co'] is False)
    kt('nhật ký không có khóa', not any('hpy_' in str(v) for v in c.execute('SELECT * FROM nhat_ky')))
    # ---------- Che mật khẩu, không che lời yêu cầu ----------
    from trung_tam import yc_tu_xa
    thuong = ['Đổi mật khẩu: nút to hơn', 'Đổi mật khẩu: Nút to hơn', 'Quên mật khẩu: gửi mã qua email', 'Mật khẩu: tối thiểu 8 ký tự', 'Mật khẩu là bắt buộc', 'Mật khẩu phải có ít nhất 8 ký tự là đủ', 'Màn đổi mật khẩu cho nhân viên: Admin bấm', 'đổi mật khẩu: nhân viên phải đổi, nhân sự xem']
    thuong += ['mật khẩu: 8 ký tự', 'Mật khẩu: 8-20 ký tự', 'Đổi mật khẩu: nút to hơn ở iPhone', 'Đổi mật khẩu: cho người dùng xem 30 ngày']
    lo = [x for t in ('mật khẩu: tối 1234', 'mật khẩu: cho anh 1234', 'mật khẩu là cho anh 1234', 'Đổi mật khẩu: nút to1234 hơn', 'mật khẩu: của admin HoaSen', 'mật khẩu: 8 ký tự 4321') if any(w in (x := yc_tu_xa.che(t)) for w in ('1234', 'HoaSen', '4321', 'tối'))]
    kt('mật khẩu lẫn sau vài chữ thường cũng bị che', not lo, lo)
    kt('lời yêu cầu đứng sau nhãn thì giữ nguyên', [yc_tu_xa.che(t) for t in thuong] == thuong, [t for t in thuong if yc_tu_xa.che(t) != t])
    lo = [x for t in ('mật khẩu quản trị là Hoa Sen', 'mật khẩu quản trị là hoa sen trắng', 'mật khẩu máy chủ là Hoa Sen Trắng nhé', 'mật khẩu máy chủ là HoaSenTrắng', 'mật khẩu: Hoa Sen 2027', 'Đổi mật khẩu: HoaSen Trắng', 'mk là HoaSen', 'mật khẩu là "hoa sen trắng"', 'mật khẩu HoaSenTrắng') if any(w in (x := yc_tu_xa.che(t)).lower() for w in ('hoa', 'sen', 'trắng', '2027'))]
    kt('mật khẩu nhiều từ, không dấu hai chấm cũng bị che hết', not lo, lo)
    v = {'tieu': 'Vào bằng Hoa Sen Trang bị lỗi', 'hoi': 'mật khẩu quản trị là Hoa Sen Trang', 'tra': 'Dùng Hoa Sen Trang'}
    kt('mật khẩu nhiều từ nhắc lại không có nhãn cũng bị che', 'Sen' not in str([yc_tu_xa.che(v[k], yc_tu_xa.lo_ra(v, None)) for k in v]))
    c.close()
