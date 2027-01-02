"""Kiểm Lộ trình phần mềm: ai được xem, gom giai đoạn không sót, đoán mảng, việc có ở cả sổ và Duyệt việc chỉ đếm một lần, lọc, phân trang.
Chạy: python -X utf8 -B trung_tam/kiem/lo_trinh_kiem.py"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import golive, lo_trinh as L, nen, so_yeu_cau as S, yc_duyet as Y  # noqa: E402

D = '/tt/api/lo-trinh'


def dong(id_, tt, hoi, **k):
    return {'id': id_, 'tt': tt, 'hoi': hoi, 'kieu': 'yeu_cau', 'luc': '2026-12-20T08:00', **k}


with May(8747) as m:
    kt = m.kt
    p = os.path.join(m.tam, 'trung-tam', 'crm.db')

    def sql(s, *t):
        c = sqlite3.connect(p, timeout=10)
        r = c.execute(s, t).fetchall()
        c.commit()
        c.close()
        return r

    # ---------- Quyền ----------
    DUONG = (D, D + '/viec?nhom=xong', D + '/giai-doan?gd=3-8')
    kt('chưa đăng nhập, nhân viên, giám đốc, nhân sự đều bị chặn', [n.get(d)[0] for n in [m.nguoi(t) for t in ('a', 'gd', 'hr')] for d in DUONG] == [403] * 9)
    chu = m.nguoi('chu')
    kt('Chủ hệ thống không có tên xem sổ cũng bị chặn, không thấy menu', [chu.get(d)[0] for d in DUONG] == [403] * 3 and 'lo-trinh' not in chu.get('/tt/api/toi')[1]['user']['quyen'])
    sql("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    kt('người xem được sổ thì xem được, có menu', [q.get(d)[0] for d in DUONG] == [200] * 3 and 'lo-trinh' in q.get('/tt/api/toi')[1]['user']['quyen'])

    # ---------- Đã làm: đọc từ lịch sử thật ----------
    with open(golive.tep_nguon(), encoding='utf-8') as f:
        ban = golive.doc_chu(f.read())
    r = q.get(D)[1]
    kt('đủ mọi bản, không sót không trùng', r['so']['ban'] == len(ban) == sum(g['so_ban'] for g in r['giai_doan']) and r['nay']['so'] == ban[0]['so'], r['so'])
    kt('tổng theo mảng bằng tổng cập nhật và lỗi đã sửa', sum(x['xong'] for x in r['mang']) == r['so']['moi'] + r['so']['sua'] == sum(sum(g['mang'].values()) for g in r['giai_doan']))
    kt('giai đoạn mới nhất đứng đầu', [g['k'] for g in r['giai_doan']] == [g['k'] for g in sorted(r['giai_doan'], key=lambda g: tuple(map(int, g['k'].split('-'))), reverse=True)])
    v = q.get(f"{D}/giai-doan?gd={r['giai_doan'][0]['k']}")[1]['ds']
    kt('mở giai đoạn ra đúng số bản', len(v) == r['giai_doan'][0]['so_ban'] and v[0]['so'] == ban[0]['so'])
    het = q.get(D + '/viec?nhom=xong&moi=100')[1]
    kt('từng việc đã làm khớp tổng, mỗi trang có giới hạn', het['tong'] == r['so']['moi'] + r['so']['sua'] and len(het['ds']) == min(100, het['tong']))
    k = r['mang'][0]
    kt('lọc mảng khớp số trên bảng mảng', q.get(f"{D}/viec?nhom=xong&mang={k['k']}")[1]['tong'] == k['xong'])
    a, b = (q.get(f'{D}/viec?nhom=xong&moi=5&trang={t}')[1]['ds'] for t in (1, 2))
    kt('phân trang không lặp', a + b == het['ds'][:10])
    kt('tìm không dấu ra như có dấu', q.get(D + '/viec?nhom=xong&tim=don%20hang')[1]['tong'] == q.get(D + '/viec?nhom=xong&tim=%C4%91%C6%A1n%20h%C3%A0ng')[1]['tong'] > 0)
    kt('tham số sai thì báo, không hỏng', [q.get(D + '/viec?' + s)[0] for s in ('', 'nhom=la', 'nhom=xong&mang=la', 'nhom=xong&trang=0', 'nhom=xong&trang=x', 'nhom=xong&moi=101', 'nhom=xong&trang=99999999')] == [400] * 7 and q.get(D + '/giai-doan?gd=99-9')[0] == 404)

    # Tệp lịch sử gửi lên dở, có byte hỏng: phần đọc được vẫn hiện, không khóa cả màn
    tep = os.path.join(m.tam, 'trung-tam', 'lich-su-golive.md')
    with open(tep, 'wb') as f:
        f.write('## 3.84, 28/12/2026 09:00\n- Đơn hàng có thêm ô lọc\n- Báo cáo đ'.encode()[:-1])
    hong = q.get(D)
    os.remove(tep)
    kt('tệp lịch sử có byte hỏng thì màn vẫn mở', hong[0] == 200 and hong[1]['so']['moi'] == 2, hong)

    # ---------- Gom giai đoạn, đoán mảng ----------
    mau = [{'so': s, 'luc': l_, 'tom': 'Đơn hàng', 'moi': n, 'sua': [], 'ton': [], 'nguy': []} for s, l_, n in (('3.10', '05/01/2026 09:00', ['Chat nội bộ có ghim tin.']), ('3.9', 'khoảng 02/01/2026', ['Không có tính năng mới.']), ('3.2', '01/01/2026 08:00', ['Câu không nhận ra.']))]
    g = L.gom(mau)
    kt('bản 3.10 sang giai đoạn sau 3.9, ngày đầu và cuối đúng', [(x['k'], x['ten'], x['tu'], x['den']) for x in g][:1] == [('3-1', 'Bản 3.10', '2026-01-05', '2026-01-05')] and g[1]['ten'] == 'Bản 3.2 đến 3.9' and g[1]['tu'] == '2026-01-01', g)
    kt('câu báo không có gì mới thì không đếm; câu không rõ mảng theo tên bản', g[1]['moi'] == 1 and dict(g[1]['mang']) == {'don': 1}, g[1])
    lap = L.gom([{**mau[0], 'moi': [*mau[0]['moi'], *mau[2]['moi']]}, *mau[1:]])
    kt('việc chép lại từ bản trước chỉ đếm ở bản đầu tiên', [x['moi'] for x in lap] == [1, 1], lap)
    kt('mảng theo chữ đứng trước', [L.mang(c) for c in ('Chat nội bộ: nút Giao việc', 'Báo cáo thiếu đơn hàng', 'Nút Lưu trên điện thoại ở màn Bảng lương', 'xyz')] == ['tin', 'bao', 'nhan_su', L.KHAC])

    # ---------- Đang làm, sắp làm ----------
    nen.DB_PATH = p
    sql('DELETE FROM yc_muc')
    for i, khoa, hoi, tt, doi in ((1, 'doc:1', 'Đã duyệt sau', 'hang', '2026-12-22T09:00'), (2, 'doc:2', 'Đã duyệt trước', 'hang', '2026-12-21T09:00'), (3, 'doc:3', 'Đã gửi', 'gui', ''), (4, 'doc:4', 'Làm xong rồi', 'gui', ''), (5, 'so:cho-1', 'Chờ bạn đã lấy sang', 'moi', ''),
                                  (6, 'doc:6', 'Bỏ', 'loai', ''), (7, 'doc:7', 'Để sau', 'tam', ''), (8, 'doc:8', 'Đang có người làm', 'gui', ''), (9, 'so:cho-3', 'Chờ bạn đã loại', 'loai', '')):
        sql('INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,gui) VALUES(?,?,?,?,?,?,?,?)', i, khoa, 'doc', hoi, tt, '2026-12-20T08:00', doi, '')
    so = [dong('d-1', 'dang', 'Dòng đang làm', duyet=['YC-8']) | {'luc': nen.bay_gio()}, dong('x-1', 'xong', 'Dòng xong', duyet=['YC-4']), dong('cho-1', 'cho_ban', 'Chờ bạn đã lấy sang'), dong('cho-2', 'cho_ban', 'Chờ bạn chưa lấy'), dong('cho-3', 'cho_ban', 'Chờ bạn đã loại'), dong('h-1', 'dang', 'Tự học', kieu='tu_hoc'), dong('v-1', 'vuong', 'Dòng vướng')]
    that, S.doc = S.doc, lambda: so
    try:
        ds = L._mo()
        ten = lambda n: [d['chu'] for d in ds if d['nhom'] == n]  # noqa: E731
        kt('đang làm: sổ và việc đã gửi, việc có ở cả hai nơi chỉ một dòng', ten('dang') == ['Dòng đang làm', 'Dòng vướng', 'Đã gửi'], ten('dang'))
        kt('sắp làm: duyệt trước đứng trước, rồi chờ duyệt, chờ bạn, để sau; việc loại không hiện', ten('sap') == ['Đã duyệt trước', 'Đã duyệt sau', 'Chờ bạn đã lấy sang', 'Chờ bạn chưa lấy', 'Để sau'], ten('sap'))
        t = L.tong()
        kt('việc giao lâu mà không ai làm thì đứng ở Sắp làm, chữ Chưa ai làm', [(d['chu'], d['ten_tt']) for d in L.viec('sap', '', '', '', 1, 20)['ds'] if d['tt'] == 'bo'] == [('Đã gửi', 'Chưa ai làm')] and {'k': 'bo', 'ten': 'Chưa ai làm', 'so': 1} in t['tt'], t['tt'])
        kt('số tổng khớp danh sách', (t['so']['dang'], t['so']['sap']) == (2, 6) == (sum(x['dang'] for x in t['mang']), sum(x['sap'] for x in t['mang'])) and sum(x['so'] for x in t['tt']) == 8, t['so'])
    finally:
        S.doc = that
    # ---------- Một yêu cầu một dòng ----------
    cau = 'Tài khoản 3 đang ít việc, phân bổ lại thêm việc cho hợp lý'
    v = lambda ma, tt, chu, noi='so', **k: {'ma': ma, 'tt': tt, 'chu': chu, 'noi': noi, 'luc': '2026-12-31T19:30', **k}  # noqa: E731
    g = L._gop([v('p-1', 'dang', cau, kq='Phiếu một'), v('p-2', 'vuong', cau.upper(), kq='Phiếu hai', cac_ma=['YC-44']), v('p-3', 'dang', 'Câu khác hẳn', cac_ma=['YC-44']), v('YC-9', 'gui', 'Thêm tính năng\n- ' + cau, 'duyet', phien='cse_1')])
    kt('một câu chia nhiều phiếu, chung mã YC, gửi lại có thêm tiêu đề: một dòng, đủ các phần', len(g) == 1 and [p['ma'] for p in g[0]['phan']] == ['p-1', 'p-2', 'p-3', 'YC-9'] and g[0]['cac_ma'] == ['YC-44', 'YC-9'], g)
    kt('dòng gộp không che chỗ vướng, giữ phiên đang làm', (g[0]['tt'], g[0]['ma'], sorted(g[0]['cac_dong']), g[0].get('phien')) == ('vuong', 'p-2', ['YC-9', 'p-1', 'p-3'], 'cse_1'), g)
    kt('câu ngắn giống nhau, việc theo mẫu khác dự án, việc chờ quyết: không gộp', len(L._gop([v('a-1', 'dang', 'Đồng ý'), v('a-2', 'dang', 'Đồng ý'), v('YC-1', 'gui', 'Sửa chỗ đang hỏng của Vinalift. 7 chức năng đang lỗi', 'duyet'), v('YC-2', 'gui', 'Sửa chỗ đang hỏng của An Cung. 7 chức năng đang lỗi', 'duyet'), v('YC-3', 'moi', cau, 'duyet'), v('YC-4', 'moi', cau, 'duyet')])) == 6)
    for a, b in (('Đổi cách tính phí giao của dự án msmile tháng 1', 'Đổi cách tính phí giao của dự án msmile tháng 12'), ('Đổi màu nút Lưu ở màn Đơn hàng sang xanh lá', 'Không đổi màu nút Lưu ở màn Đơn hàng sang xanh lá'),
                 ('Thêm nút xuất tệp đơn hàng cho quản lý', 'Thêm nút xuất tệp đơn hàng cho quản lý và sale'), ('Sửa màn báo cáo doanh số theo tháng', 'Đợt 2: sửa màn báo cáo doanh số theo tháng'), ('Gửi thông báo đơn mới cho quản lý dự án', 'Tắt gửi thông báo đơn mới cho quản lý dự án'), ('Tặng quà cho đơn > 500000 của dự án', 'Tặng quà cho đơn < 500000 của dự án'), ('Đổi giá bán của mẫu túi da mới về', 'Đổi giá bàn của mẫu túi da mới về')):
        kt(f'hai việc khác nhau không gộp: {b}', [d['ma'] for d in L._gop([v('YC-1', 'gui', a, 'duyet'), v('YC-2', 'gui', b, 'duyet')])] == ['YC-1', 'YC-2'])
    kt('chỉ đọc: không đổi mục nào ở Duyệt việc', len(sql('SELECT id FROM yc_muc')) == 9 and Y.ma(3) == 'YC-3')
