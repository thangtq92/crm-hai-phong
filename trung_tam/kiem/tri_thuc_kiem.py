"""Kiểm tab Tri thức hỏi AI: đúng người xem, đếm đủ mọi câu, gộp đúng, không lộ số điện thoại, email, khóa, tên khách, không kết luận khi thiếu số, đề xuất chỉ vào ngăn chờ duyệt, chuông báo một lần.
Chạy: python3 -X utf8 -B trung_tam/kiem/tri_thuc_kiem.py"""
import json
import os
import re
import sqlite3
import sys
from urllib.parse import quote

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.dirname(os.path.abspath(__file__))]
from ns_chung import May  # noqa: E402

A, MUC = '/tt/api/suc-khoe/tri-thuc', '/tt/api/so-yeu-cau/muc'
PHAN = ('', '?phan=lenh', '?phan=bai', '?phan=de-xuat')

with May(1) as m:
    from trung_tam import goi_thue, so_yeu_cau as S, tri_thuc as T, tri_thuc_bai as B
    kt = m.kt
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    chu = m.nguoi('chu')
    kt('chưa đăng nhập, vai khác, Chủ hệ thống không giao việc cho AI: đều bị chặn ở máy chủ', [type(chu)(m.cong).get(A + p)[0] for p in PHAN] == [401] * 4 and [m.nguoi(t).get(A + p)[0] for t in ('gd', 'hr', 'a', 'chu') for p in PHAN] == [403] * 16)
    kt('bản của khách thuê không gọi được', A.startswith(goi_thue.CAM_API))
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    lay = lambda d='': q.get(A + d)[1]  # noqa: E731

    d = lay()
    so = [x for x in S.doc() if T._cua_chu(x)]
    kt('đếm đủ, mỗi câu đúng một chủ đề, câu chưa xếp vẫn hiện số', d['tong'] == len(so) == sum(x['so'] for x in d['cd']) and d['cd'][-1]['ma'] == 'chua' and d['cd'][-1]['so'] > 0, (d['tong'], len(so)))
    kt('phần lớn câu xếp được chủ đề', d['cd'][-1]['so'] < d['tong'] * .15, d['cd'][-1])
    for x in d['cd']:
        co, trang, het = [], 1, None
        while het is None or trang <= -(-het // 100):
            r = lay(f"?cd={x['ma']}&moi=100&trang={trang}")
            co, trang, het = co + r['ds'], trang + 1, r['cum']
        kt(f"{x['ten']}: gộp xong vẫn đủ câu, không mất câu nào", len(co) == het and sum(k['so'] for k in co) == x['so'], (len(co), het))
        kt(f"{x['ten']}: mỗi mục có câu trả lời, ngày, link về một dòng thật", all(k['dap'] and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d', k['luc']) and k['link'].startswith('#so-yeu-cau?') for k in co))
    ma = lay()['ds'][0]['link'].split('ma=')[1]
    kt('link mở đúng một dòng trong Sổ', q.get('/tt/api/so-yeu-cau?ma=' + ma)[1]['tong'] == 1)
    kt('ô tìm và ô tháng lọc thật', 0 < lay('?tim=phan+quyen')['tong'] < d['tong'] and lay('?thang=2001-01')['tong'] == 0)
    kt('tìm có dấu và không dấu ra như nhau', lay('?tim=' + quote('phân quyền'))['tong'] == lay('?tim=phan+quyen')['tong'])
    kt('mọi tháng cộng lại đủ', sum(lay('?thang=' + t)['tong'] for t in d['thang']) == d['tong'])
    kt('tham số lạ bị từ chối hoặc về mặc định, không hỏng', [q.get(A + s)[0] for s in ('?thang=2026-13', '?thang=x', '?phan=la', '?trang=x', '?trang=-4', '?moi=0', '?moi=9999')] == [400] * 7 and [q.get(A + s)[0] for s in ('?cd=la', '?trang=99999', '?tim=' + 'a' * 500)] == [200] * 3)

    # Việc gõ trong CRM: có mặt, che thông tin riêng, việc nhân viên gửi thì không
    bay = [('tay:a', 'tay', 'Khách Nguyễn Thị Bưởi số 0912 345 678, thu.bi@vidu.vn, mật khẩu: Abc12345 báo lỗi màn khách hàng', 'moi'), ('tay:b', 'tay', '<img src=x onerror=alert(1)> đổi giao diện màn khách', 'moi'), ('nv:c', 'nv', 'Nhân viên gửi góp ý zzz', 'moi'), ('tay:d', 'tay', 'Việc đã xóa zzz', 'xoa')]
    for i, (k, n, h, t) in enumerate(bay):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(?,?,?,?,?,'2027-01-02T08:00:00')", (90000 + i, k, n, h, t))
    kt('thêm đúng hai việc chủ dự án gõ', lay()['tong'] == d['tong'] + 2 and lay('?tim=zzz')['tong'] == 0)
    r = json.dumps(lay('?tim=bao+loi+man+khach+hang&thang=2027-01'), ensure_ascii=False)
    kt('che số điện thoại, email, mật khẩu, tên khách', 'YC-90000' in r and not re.search(r'0912|345 678|thu\.bi|Abc12345|Bưởi|Nguyễn', r), r[:600])
    kt('không dò lại được bằng ô tìm', lay('?tim=0912')['tong'] == 0 and lay('?tim=buoi+nguyen+thi')['tong'] == 0)
    het = json.dumps([lay(p) for p in PHAN] + [lay(f"?cd={x['ma']}&moi=100") for x in d['cd']], ensure_ascii=False)
    kt('không phần nào lộ email, số điện thoại, khóa', not re.search(r'[\w.+-]+@[\w-]+\.\w+|(?<![\w.])(?:\+84|0)\d{9}(?!\d)|\bsk-[\w-]{16,}', het))

    # Ra lệnh tốt hơn
    l = lay('?phan=lenh')
    kt('số việc khớp, không việc nào vừa xong ngay vừa hiểu sai', l['so']['tot'] + l['so']['sai'] + l['so']['cho'] <= l['so']['viec'] and sum(v['so'] for v in l['vi_sao']) == l['so']['sai'])
    kt('mỗi ví dụ là dòng thật, có câu viết lại', l['vi_du'] and len(l['vi_du']) == len(B.VI_DU) and all(v['hoi'] and v['vi'] and v['sau'] for v in l['vi_du']))
    kt('đủ mẫu câu theo loại việc', len(l['mau']) == len(B.MAU) and all('[' in x['chu'] for x in l['mau']))
    co, khong = {'hoi': 'màn Đơn hàng bị lệch'}, {'hoi': 'sửa đi'}
    ket = lambda a, b: next(y['ket'] for y in T.so_sanh(a, b) if y['ma'] == 'man')  # noqa: E731
    kt('ít số thì nói chưa đủ, không kết luận', ket([co] * 300, [khong] * (T.DU - 1)) == 'it' and ket([], []) == 'it')
    kt('chênh rõ mới kết luận, chênh ít thì không', ket([co] * 30, [khong] * 30) == 'thieu' and ket([khong] * 30, [co] * 30) == 'nguoc' and ket([co] * 11 + [khong] * 19, [co] * 9 + [khong] * 21) == 'chua')

    # Bài và đề xuất
    b = lay('?phan=bai')['ds']
    kt('bài nào cũng có câu đã hỏi và chỗ thật', len(b) == len(B.BAI) and all(x['so'] and x['ds'] and x['y'] and x['thu'] for x in b))
    kt('tệp nêu trong bài có thật', not (thieu := [t for x in B.BAI for _, t in x['cho'] if not t.startswith('#') and not os.path.exists(os.path.join(GOC, t))]), thieu)
    from trung_tam import nen, tai_khoan
    nen.DB_PATH, nen.DU_LIEU = os.path.join(m.tam, 'trung-tam', 'crm.db'), m.tam
    man = set(tai_khoan.man_tt(nen.one(nen.db().execute("SELECT * FROM tai_khoan WHERE ten_dang_nhap='quyetthang'"))))
    kt('màn nêu trong bài mở được', not (la := [t for x in B.BAI for _, t in x['cho'] if t.startswith('#') and re.match(r'#([\w-]+)', t)[1] not in man]), la)
    x = lay('?phan=de-xuat')['ds']
    kt('đề xuất nào cũng có căn cứ từ hai câu trở lên, nhiều trước', x and all(r['so'] >= 2 and r['ds'] and r['duoc'] and r['cong'] for r in x) and [r['so'] for r in x] == sorted((r['so'] for r in x), reverse=True))
    ma_, r = q.post(MUC, {'viec': 'them', 'tieu': x[0]['ten'], 'mo': x[0]['lam'], 'loai': 'de_xuat', 'uu': 3, 'tt': 'moi'})
    kt('đưa vào Sổ thì nằm ngăn Chờ duyệt, không tự giao', ma_ == 200 and c.execute('SELECT tt,gui FROM yc_muc WHERE id=?', (r['id'],)).fetchone() == ('moi', ''), r)
    kt('đã đưa rồi thì hiện mã, không mời đưa lần nữa', next(y['da'] for y in lay('?phan=de-xuat')['ds'] if y['ma'] == x[0]['ma']) == r['ma'])
    truoc = c.execute('SELECT count(*) FROM yc_muc').fetchone()
    [lay(p) for p in PHAN]
    kt('mở xem không ghi thêm gì', truoc == c.execute('SELECT count(*) FROM yc_muc').fetchone())

    kt('các tiêu đề đề xuất vừa ô tiêu đề của Sổ', all(3 <= len(r['ten']) <= 120 for r in B.DE_XUAT))
    kt('tệp giao diện tải được khi đã đăng nhập', [q.get('/tt/' + t)[0] for t in ('js/tri-thuc.js', 'css/tri-thuc.css')] == [200, 200])
    kt('chuông báo một lần, tới đúng người, có nút mở tab', T.bao_da_len() == 1 and T.bao_da_len() == 0 and c.execute("SELECT duong,nut FROM tb_tin WHERE khoa='tri-thuc-da-len'").fetchall() == [('suc-khoe?the=tri-thuc', 'Mở tab')])
