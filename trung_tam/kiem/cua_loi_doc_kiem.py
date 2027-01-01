"""Kiểm lối chỉ đọc cho phiên Claude trên cloud: đúng khóa thì qua cửa dù đang chặn máy quét và ngoài Việt Nam; sai khóa, sai đường, đường ghi thì vẫn bị chặn.
Và đúng một đường ghi, báo tiến độ (X-Nhip-Key): khóa đọc không ghi được, khóa ghi không đọc được, không mở thêm đường nào.
Khóa phiên Trợ lý hpa_ qua cửa ở đúng một đường của đúng dự án: tc_cua_kiem.py.
Chạy: python -X utf8 -B trung_tam/kiem/cua_loi_doc_kiem.py"""
import http.client
import json
import os
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

TAM = tempfile.mkdtemp(prefix='cua-loi-doc-')
DAI = os.path.join(TAM, 'dai.dat')
with open(os.path.join(TAM, 'bia.txt'), 'w', encoding='ascii') as f:
    f.write('2|apnic|20261228|2|19830613|20261227|+1000\napnic|*|ipv4|*|2|summary\napnic|VN|ipv4|203.0.113.0|256|20100705|allocated\napnic|CN|ipv4|192.0.2.0|256|20100705|allocated\n')
r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'dai-viet-nam.py'), os.path.join(TAM, 'bia.txt'), '--ra', DAI, '--thu'], capture_output=True, text=True, encoding='utf-8')
assert r.returncode == 0, r.stderr
os.environ |= {'HP_DAI_NUOC': DAI, 'HP_PROXY': '1'}
VN, XA = '203.0.113.5', '45.9.9.9'
YC, ANH, LOI = '/tt/api/so-yeu-cau/tu-xa', '/tt/api/so-yeu-cau/tu-xa/anh?ma=x', '/tt/api/so-loi/tu-xa'
NHIP = '/tt/api/phong-claude/nhip'
TRINH_DUYET = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0'


class Cloud(Nguoi):
    """Máy cloud ở nước ngoài, tự khai tên curl, đi qua máy chủ web."""
    def __init__(self, cong, khoa='', ip=XA):
        super().__init__(cong)
        self.dau = {'X-Forwarded-For': ip, 'X-Forwarded-Proto': 'https', 'Host': 'crm.thu.vn', 'User-Agent': 'curl/8.5.0', **({'Authorization': 'Bearer ' + khoa} if khoa else {})}

    def goi(self, method, d, body=None, dau=None):
        return super().goi(method, d, body, {**self.dau, **(dau or {})})


def nhip(cong, *khoa, ip=XA, d=NHIP, method='POST', may='curl/8.5.0', than=b'{"phien":[{"ma":"p","ten":"Thu","tt":"chay"}]}', dai=None, gui=True):
    """Một lượt báo tiến độ. khoa: các cặp (tên dòng, giá trị), gửi lặp được. gui=False: khai độ dài mà không gửi thân, để biết máy chủ có đợi thân không."""
    c = http.client.HTTPConnection('127.0.0.1', cong, timeout=8)
    try:
        c.putrequest(method, d)
        for k, v in (('X-Forwarded-For', ip), ('X-Forwarded-Proto', 'https'), ('User-Agent', may), ('X-CRM', '1'), *khoa, *((('Content-Length', str(dai or len(than))),) if method == 'POST' else ())):
            c.putheader(k, v)
        c.endheaders(than if gui and method == 'POST' else None)
        return c.getresponse().status
    except TimeoutError:
        return 'chờ thân'
    finally:
        c.close()


with May(8751) as m:
    kt, chu, ma = m.kt, m.nguoi('chu'), lambda khoa, d, ip=XA, method='GET': Cloud(m.cong, khoa, ip).goi(method, d, {} if method == 'POST' else None)[0]
    p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p if os.path.exists(p) else os.path.join(m.tam, 'trung-tam', 'nhan-su.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    tao = lambda d: q.post(d, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']  # noqa: E731
    hpy, hpx = tao('/tt/api/so-yeu-cau/khoa'), tao('/tt/api/so-loi/khoa')
    kt('bật chặn máy quét và chặn ngoài Việt Nam', [q.post('/tt/api/cai-dat-ht', {'khoa': k, 'gia_tri': 2})[0] for k in ('chan_may', 'chan_nuoc')] == [200, 200])
    kt('đúng khóa, đúng đường thì đọc được từ cloud', [ma(hpy, YC), ma(hpx, LOI)] == [200, 200])
    xem_rieng = lambda *k, d=LOI, **kw: nhip(m.cong, *k, d=d, method='GET', **kw)  # noqa: E731
    kt('khóa Sổ lỗi ở dòng X-Xem-Key qua được cửa từ cloud, dù Authorization mang khóa đọc yêu cầu', [xem_rieng(('X-Xem-Key', hpx)), xem_rieng(('X-Xem-Key', hpx), ('Authorization', 'Bearer ' + hpy))] == [200] * 2)
    kt('dòng X-Xem-Key: khóa kia, gửi lặp, đường khác, đường ghi đều bị chặn ở cửa', [xem_rieng(('X-Xem-Key', hpy)), xem_rieng(('X-Xem-Key', hpx), ('X-Xem-Key', hpx)), xem_rieng(('X-Xem-Key', hpx), d=YC), xem_rieng(('X-Xem-Key', hpx), d='/tt/api/so-loi'), nhip(m.cong, ('X-Xem-Key', hpx), d=LOI), nhip(m.cong, ('X-Xem-Key', hpx))] == [403] * 6)
    kt('ảnh không thuộc việc đã duyệt: qua cửa nhưng không trả', ma(hpy, ANH) == 404)
    kt('không khóa, khóa sai dạng, khóa bịa thì bị chặn ở cửa', [ma(k, d) for k in ('', 'hpy_ngan', 'hpy_' + 'a' * 43, 'hpx_' + 'a' * 43) for d in (YC, ANH, LOI)] == [403] * 12)
    kt('khóa này không qua được đường của khóa kia', [ma(hpx, YC), ma(hpx, ANH), ma(hpy, LOI)] == [403] * 3)
    kt('khóa đúng không mở đường nào khác', [ma(hpy, d) for d in ('/', '/admin', '/tt/api/toi', '/tt/api/so-yeu-cau', '/tt/api/so-yeu-cau/khoa', YC + '/', YC + '/khac', '/tt/api/cua-vao')] == [403] * 8)
    kt('khóa đúng không gửi được lệnh ghi', [ma(hpy, d, method='POST') for d in (YC, ANH, '/tt/api/so-yeu-cau/khoa', '/tt/api/so-yeu-cau/duyet')] == [403] * 4)
    kt('khóa báo tiến độ không đọc được, khóa phiên Trợ lý bịa thì không qua cửa', [ma('hpn_' + 'a' * 43, '/tt/api/phong-claude/nhip', method='POST'), ma('hpa_' + 'a' * 43, '/vinalift/api/dv/tc/tu-xa')] == [403] * 2)
    kt('chặn tay một địa chỉ thì khóa đúng cũng không vào', q.post('/tt/api/cua-vao/them', {'loai': 'cam', 'dai': XA, 'ngay': 7, 'ghi': 'thử', 'chac': True})[0] == 200 and ma(hpy, YC) == 403 and ma(hpy, YC, '45.9.8.8') == 200)
    n = c.execute("SELECT COUNT(*) FROM nhat_ky WHERE chi_tiet LIKE 'Được dùng từ ngoài Việt Nam%'").fetchone()[0]
    ma(hpy, YC, '45.9.8.8')
    kt('dùng khóa từ ngoài nước có ghi nhật ký, mỗi nơi mỗi ngày một dòng', n == 3 == c.execute("SELECT COUNT(*) FROM nhat_ky WHERE chi_tiet LIKE 'Được dùng từ ngoài Việt Nam%'").fetchone()[0], n)
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:x','tay','Đã xóa','xoa','2026-12-29T07:00:00')")  # mã nhỏ có thể trùng việc sổ đã ghi xong
    i = q.post('/tt/api/so-yeu-cau/muc', {'viec': 'them', 'hoi': 'Gọi 0912 345 678, thu a.b@vi-du.vn, mật khẩu: Bia123, sửa 2 bảng ngày 29/12/2026', 'uu': 1, 'tt': 'hang'})[1]['id']
    d = Cloud(m.cong, hpy, '45.9.8.8').get(YC)[1]['ds']
    kt('câu gửi ra ngoài đã che số điện thoại, email, mật khẩu, giữ chữ khác', [v['hoi'] for v in d] == ['Gọi [số điện thoại], thu [email], mật khẩu: [đã che] sửa 2 bảng ngày 29/12/2026'], (i, d))
    cu = c.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_tu_xa'").fetchone()[0]
    c.execute("UPDATE rieng SET gia_tri='{hong' WHERE khoa='yc_tu_xa'")
    kt('ô khóa hỏng thì coi như chưa có khóa', ma(hpy, YC, '45.9.8.8') == 403)
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='yc_tu_xa'", (cu,))
    c.execute("UPDATE rieng SET gia_tri=json_set(gia_tri,'$.het','2026-01-01T00:00:00') WHERE khoa='xem_tu_xa'")
    kt('khóa hết hạn thì đóng lại', ma(hpx, LOI, '45.9.8.8') == 403)
    kt('bỏ khóa là đóng ngay', q.post('/tt/api/so-yeu-cau/khoa', {'viec': 'bo', 'mat_khau': m.mk})[0] == 200 and ma(hpy, YC, '45.9.8.8') == 403)

    # ---------- Đường ghi duy nhất: báo tiến độ ----------
    XB, XC = '45.9.8.8', '45.9.7.7'
    q.post('/tt/api/so-yeu-cau/khoa', {'viec': 'bo', 'mat_khau': m.mk})
    hpy, hpn, bia = tao('/tt/api/so-yeu-cau/khoa'), tao('/tt/api/phong-claude/khoa'), 'hpn_' + 'a' * 43
    rieng, doc = lambda k: ('X-Nhip-Key', k), lambda k: ('Authorization', 'Bearer ' + k)  # noqa: E731
    g = lambda *k, ip=XB, **kw: nhip(m.cong, *k, ip=ip, **kw)  # noqa: E731
    so = lambda: c.execute('SELECT COUNT(*) FROM pc_phien').fetchone()[0]  # noqa: E731
    kt('chưa có khóa đúng thì chưa ghi được gì', [g(), g(rieng(bia)), g(doc(bia)), g(rieng('giu-cho'), doc('giu-cho'))] == [403] * 4 and so() == 0)
    kt('đúng khóa ở X-Nhip-Key thì báo được từ cloud, dù Authorization mang khóa đọc', g(rieng(hpn), doc(hpy)) == 200 and so() == 1)
    kt('có chữ Bearer trước khóa cũng nhận; cách cũ qua Authorization vẫn chạy', [g(rieng('Bearer ' + hpn)), g(doc(hpn)), g(rieng('giu-cho'), doc(hpn))] == [200] * 3)
    kt('khóa đọc không ghi được tiến độ, đặt ở dòng nào cũng vậy', [g(rieng(hpy)), g(doc(hpy)), g(rieng(hpy), doc(hpy)), g(rieng(hpx), doc(hpx))] == [403] * 4)
    kt('khóa tiến độ không đọc được gì', [g(*k, d=d, method='GET') for d in (YC, ANH, LOI, NHIP, '/tt/api/phong-claude', '/tt/api/phong-claude/khoa', '/tt/api/toi', '/') for k in ((rieng(hpn),), (doc(hpn),))] == [403] * 16)
    kt('khóa tiến độ không mở đường ghi nào khác', [g(rieng(hpn), doc(hpn), d=d) for d in (NHIP + '/', NHIP + '/x', '/tt/api/phong-claude', '/tt/api/phong-claude/khoa', '/tt/api/vao', '/tt/api/cua-vao/them', YC, LOI, '/vinalift/api/dv/tc/tu-xa', '/')] == [403] * 10)
    kq = [g(rieng(hpn), method=t) for t in ('PUT', 'DELETE', 'PATCH', 'HEAD')]
    kt('phương thức khác bị từ chối', set(kq) <= {403, 405, 501}, kq)
    kt('tiêu đề gửi lặp thì từ chối, kể cả hai khóa đều đúng', [g(rieng(hpn), rieng(hpn)), g(rieng(bia), rieng(hpn)), g(rieng(hpn), rieng(bia)), g(doc(hpn), doc(hpn)), g(rieng(hpn), doc(hpy), doc(hpy)), g(rieng(f'{hpn}, {hpn}'))] == [403] * 6)
    sys.path.insert(0, GOC)
    from trung_tam import cua_vao, may_chu  # noqa: E402,F401 - may_chu nạp mọi tệp có khai lối
    kt('chỉ khai đúng một đường ghi, không đường ghi nào nằm trong lối đọc', list(cua_vao.LOI_GHI) == [('POST', NHIP)] and NHIP not in cua_vao.LOI_DOC)
    kt('chặn tay thì khóa tiến độ đúng cũng không vào', g(rieng(hpn), ip=XA) == 403 and g(rieng(hpn)) == 200)
    kt('dùng từ nước ngoài có ghi nhật ký, mỗi nơi một dòng', g(rieng(hpn), ip=XC) == 200 and g(rieng(hpn), ip=XC) == 200 and c.execute("SELECT COUNT(*) FROM nhat_ky WHERE viec='Khóa báo tiến độ' AND chi_tiet LIKE 'Được dùng từ ngoài Việt Nam%'").fetchone()[0] == 2)
    kt('đúng khóa mà thân quá 64 KB thì từ chối ngay, không nhận thân', g(rieng(hpn), dai=65_537, gui=False) == 413)
    kt('sai khóa mà khai thân lớn thì bị từ chối ngay, không đợi thân', [nhip(m.cong, rieng(bia), ip=i, may=t, dai=60_000, gui=False) for i, t in ((XB, 'curl/8.5.0'), ('203.0.113.77', TRINH_DUYET))] == [403, 401])
    kq = [nhip(m.cong, rieng(bia), ip='203.0.113.88', may=TRINH_DUYET, dai=60_000 if i % 2 else None, gui=not i % 2) for i in range(14)]
    kt('sai khóa nhiều lần thì bị chặn tạm, thân lớn cũng bị đếm', kq[:10] == [401] * 10 and set(kq[10:]) == {429}, kq)
    for i in range(6):
        nhip(m.cong, ip='203.0.113.99', may=TRINH_DUYET, d=f'/wp-admin/{i}.php', method='GET')
    kt('nơi đang bị khóa tạm vì dò phá: sai khóa bị chặn, đúng khóa vẫn báo được', [nhip(m.cong, rieng(k), ip='203.0.113.99', may=TRINH_DUYET) for k in (bia, hpn)] == [429, 200])
    cu = c.execute("SELECT gia_tri FROM rieng WHERE khoa='phong_claude_khoa'").fetchone()[0]
    c.execute("UPDATE rieng SET gia_tri=json_set(gia_tri,'$.het','2026-01-01T00:00:00') WHERE khoa='phong_claude_khoa'")
    kt('khóa tiến độ hết hạn thì đóng lại', g(rieng(hpn)) == 403)
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='phong_claude_khoa'", (cu,))
    kq = [g(rieng(hpn)) for _ in range(35)]
    kt('đúng khóa mà gọi dồn thì bị chặn nhịp', kq[0] == 200 and kq[-1] == 429, kq)
    hpn2 = tao('/tt/api/phong-claude/khoa')
    kt('tạo khóa mới thì khóa cũ hỏng ngay', g(rieng(hpn)) == 403 and g(rieng(hpn2)) in (200, 429))
    kt('bỏ khóa tiến độ là đóng ngay', q.post('/tt/api/phong-claude/khoa', {'viec': 'bo', 'mat_khau': m.mk})[0] == 200 and g(rieng(hpn2)) == 403)
    c.close()
