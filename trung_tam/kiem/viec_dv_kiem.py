"""Tạo dự án Dịch vụ bằng màn hình, hạng mục thành phiếu giao việc và ngược lại, với lõi thật.
Chạy: python -X utf8 -B trung_tam/kiem/viec_dv_kiem.py"""
import datetime as dt
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


with May(8729) as m:
    kt, chu, tn, a, b, c = m.kt, *(m.nguoi(t) for t in ('chu', 'tn', 'a', 'b', 'c'))
    I = {t: n.get('/tt/api/toi')[1]['user']['id'] for t, n in (('chu', chu), ('tn', tn), ('a', a), ('b', b), ('c', c))}

    def viec(n, i):
        return n.get(f'/tt/api/viec/mot?id={i}')

    def cua(ten, bo=0):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'trung-tam.db') if os.path.exists(os.path.join(m.tam, 'trung-tam', 'trung-tam.db')) else os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
        d.row_factory = sqlite3.Row
        kq = [dict(r) for r in d.execute('SELECT * FROM giao_viec WHERE ten=? AND bo=? AND hm_id IS NOT NULL ORDER BY id', (ten, bo))]
        d.close()
        return kq

    # Tạo
    khung = chu.get('/tt/api/du-an/khung?loai=dich_vu')[1]['khung']
    kt('khung dịch vụ có giai đoạn, vai', khung['loai'] == 'dich_vu' and khung['giai_doan'] and {'pho_ql', 'nv', 'ke_toan', 'cmo'} <= {v[0] for v in khung['vai']} and 'quanly' not in [v[0] for v in khung['vai']], khung)
    goc = {'loai': 'dich_vu', 'ma': 'khach-a', 'ten': 'Dự án Khách A', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': I['chu'], 'giai_doan': [{'ten': 'Nền tảng', 'tu': ng(-9), 'den': ng(60)}],
           'hang_muc': [{'ten': 'Hồ sơ', 'gd': 0, 'nhom': 'Tài liệu', 'han': ng(5)}, {'ten': 'Trang chủ', 'gd': 0, 'khach_duyet': False}], 'cau_cam': ['vượt trội'],
           'nguoi': [{'id': I['tn'], 'vai': 'pho_ql'}, {'id': I['a'], 'vai': 'nv'}, {'id': I['b'], 'vai': 'nv'}]}
    for ten, doi in (('thiếu khách', {'khach': ''}), ('vai lạ', {'nguoi': [{'id': I['a'], 'vai': 'quanly'}]}), ('người không có', {'nguoi': [{'id': 9999, 'vai': 'nv'}]}), ('giai đoạn sai', {'hang_muc': [{'ten': 'x', 'gd': 7}]}),
                     ('hạn sai', {'hang_muc': [{'ten': 'x', 'han': '2026-02-31'}]}), ('loại lạ', {'loai': 'khac'}), ('người gửi sai dạng', {'nguoi': 'x'}), ('nhóm sai dạng', {'nhom': 'x'})):
        r = chu.post('/tt/api/du-an/tao', {**goc, **doi})
        kt('tạo bị chặn: ' + ten, r[0] == 400 and 'loi' in r[1], r)
    kt('người thường không tạo được dự án', tn.post('/tt/api/du-an/tao', goc)[0] == 403)
    r = chu.post('/tt/api/du-an/tao', goc)
    kt('tạo được', r[0] == 200, r)
    ds = chu.get('/tt/api/du-an/ds')[1]['ds']
    kt('danh sách ghi đúng loại', ds[0]['loai'] == 'dich_vu', ds)
    kt('danh sách có số người vào được, việc cần xử lý, giờ gom số', ds[0]['nguoi'] == 4 and isinstance(ds[0]['viec'], dict) and isinstance(ds[0]['luc'], str), ds)
    kt('không dùng dự án dịch vụ làm khung bán lẻ', chu.get('/tt/api/du-an/khung?ma=khach-a')[0] == 400)
    P = '/khach-a/api/'
    kh = chu.get(P + 'dv/hm')[1]
    kt('kế hoạch nạp đủ', kh['tong'] == 2 and kh['gd'][0]['ten'] == 'Nền tảng', kh)
    H = {h['ten']: h for h in kh['ds']}
    N = {n['name']: n['id'] for n in chu.get(P + 'nhan_vien')[1]['ds']}
    kt('đủ người theo vai đã chọn', set(N) == {'Người chu', 'Người tn', 'Người a', 'Người b'}, N)
    kt('chưa giao ai thì chưa có phiếu', not cua('Hồ sơ') and not cua('Trang chủ'))
    kt('người ngoài dự án không vào được', c.get(P + 'dv/hm')[0] in (401, 403, 404))

    # Giao
    def luu(n, ten, **k):
        h = n.get(P + f"dv/hm/mot?id={H[ten]['id']}")[1]
        h = h.get('hm') or h
        r = n.post(P + 'dv/hm', {**{x: h.get(x) for x in ('id', 'ten', 'gd_id', 'nhom', 'mo_ta', 'xong_khi', 'link', 'lam_id', 'duyet_id', 'tu', 'han', 'updated')}, 'khach_duyet': bool(h.get('khach_duyet')), **k})
        kt('lưu hạng mục ' + ten, r[0] == 200, r)

    luu(tn, 'Hồ sơ', lam_id=N['Người a'], duyet_id=N['Người tn'], xong_khi='Có bản PDF')
    v = cua('Hồ sơ')
    kt('giao người làm thì có ngay một phiếu', len(v) == 1 and v[0]['ai'] == I['a'] and v[0]['giao'] == I['tn'] and v[0]['tt'] == 0 and v[0]['han'] == ng(5) and v[0]['xong_khi'] == 'Có bản PDF', v)
    i = v[0]['id']
    s, d = viec(a, i)
    kt('phiếu nói rõ dự án, chỉ có nút Nhận việc', s == 200 and d['viec']['da']['ma'] == 'khach-a' and d['viec']['lam'] == ['nhan'], d)
    kt('người giao không sửa, không hủy ở phiếu', not {'sua', 'bo'} & set(viec(tn, i)[1]['viec']['lam']))
    kt('máy chủ cũng chặn hủy ở phiếu', chu.post('/tt/api/viec/buoc', {'id': i, 'viec': 'bo'})[0] == 409)
    r = chu.post('/tt/api/viec', {'id': i, 'ten': 'Đổi trộm', 'ai': I['b'], 'han': ng(9), 'xong_khi': 'x'})
    kt('máy chủ cũng chặn sửa ở phiếu', r[0] == 409, r)
    kt('không xin lùi hạn ở phiếu', a.post('/tt/api/viec/lui', {'viec': i, 'han': ng(20), 'ly_do': 'bận quá'})[0] == 409)
    tb = a.get('/tt/api/tb')[1]
    kt('người làm có chuông việc mới', 'Hồ sơ' in str(tb), str(tb)[:300])
    kt('nhận việc', a.post('/tt/api/viec/buoc', {'id': i, 'viec': 'nhan'})[0] == 200 and cua('Hồ sơ')[0]['tt'] == 1)
    kt('người khác không bấm được', b.post('/tt/api/viec/buoc', {'id': i, 'viec': 'xong', 'ly_do': 'xong'})[0] in (403, 404))

    # Gửi duyệt ở phiếu, trả lại ở dự án
    r = a.post('/tt/api/viec/buoc', {'id': i, 'viec': 'xong', 'ly_do': 'Đã xong bản 1', 'link': [{'url': 'https://vidu.vn/ho-so'}]})
    kt('gửi duyệt ở phiếu', r[0] == 200, r)
    h = chu.get(P + f"dv/hm/mot?id={H['Hồ sơ']['id']}")[1]
    h = h.get('hm') or h
    kt('dự án sang chờ Hải Phong duyệt, có link', h['tt'] == 1 and h['link'] == 'https://vidu.vn/ho-so' and cua('Hồ sơ')[0]['tt'] == 2, h)
    kt('kết quả hiện ở phiếu', 'Đã xong bản 1' in str(viec(tn, i)[1]))
    kt('bấm lại lần nữa thì báo đã đổi bước', a.post('/tt/api/viec/buoc', {'id': i, 'viec': 'xong', 'ly_do': 'x y z'})[0] in (400, 403, 409), a.post('/tt/api/viec/buoc', {'id': i, 'viec': 'xong', 'ly_do': 'x y z'}))
    r = tn.post(P + 'dv/hm/buoc', {'id': H['Hồ sơ']['id'], 'viec': 'tra', 'nd': 'Thiếu trang năng lực'})
    v = cua('Hồ sơ')
    kt('trả lại ở dự án thì phiếu mở lại, có lý do', r[0] == 200 and len(v) == 1 and v[0]['tt'] == 1 and v[0]['tra'] == 'Thiếu trang năng lực', (r, v))
    # Gửi ở dự án, duyệt ở phiếu
    r = a.post(P + 'dv/hm/buoc', {'id': H['Hồ sơ']['id'], 'viec': 'gui', 'nd': 'Đã thêm trang'})
    kt('gửi ở dự án thì phiếu sang chờ duyệt', r[0] == 200 and cua('Hồ sơ')[0]['tt'] == 2, r)
    kt('người làm không có nút duyệt', viec(a, i)[1]['viec']['lam'] == [])
    kt('người duyệt có nút Duyệt, Trả lại', viec(tn, i)[1]['viec']['lam'] == ['duyet', 'tra'], viec(tn, i))
    # Người khác có quyền duyệt cũng bấm được, không riêng người được ghi tên
    cho = lambda n: [v['id'] for v in n.get('/tt/api/viec/toi')[1]['cho_duyet']]  # noqa: E731
    kt('Chủ không được ghi tên duyệt vẫn thấy nút, có trong danh sách chờ mình duyệt', viec(chu, i)[1]['viec']['lam'] == ['duyet', 'tra'] and i in cho(chu) and i in cho(tn), viec(chu, i))
    kt('không có quyền duyệt thì không thấy phiếu, gọi thẳng cũng không được', viec(b, i)[0] == 404 and i not in cho(b) and b.post('/tt/api/viec/buoc', {'id': i, 'viec': 'duyet'})[0] == 404)
    kt('người làm gọi thẳng lệnh duyệt bị chặn, phiếu còn chờ', a.post('/tt/api/viec/buoc', {'id': i, 'viec': 'duyet'})[0] == 403 and i not in cho(a) and cua('Hồ sơ')[0]['tt'] == 2)
    vai_b = lambda v: chu.post(P + 'nhan_vien/luu', {'id': N['Người b'], 'role': v})[0]  # noqa: E731
    kt('đổi vai trò cho b', vai_b('pho_ql') == 200)
    luu(chu, 'Hồ sơ', mo_ta='Thêm một dòng')
    kt('vừa được cấp quyền duyệt thì thấy nút', viec(b, i)[0] == 200 and viec(b, i)[1]['viec']['lam'] == ['duyet', 'tra'] and i in cho(b), viec(b, i))
    r = b.post('/tt/api/viec/buoc', {'id': i, 'viec': 'tra', 'ly_do': 'Thiếu số trang'})
    kt('người đó trả lại được, xem lại được phiếu mình đã xử lý', r[0] == 200 and cua('Hồ sơ')[0]['tt'] == 1 and viec(b, i)[0] == 200 and viec(b, i)[1]['viec']['lam'] == [], r)
    a.post(P + 'dv/hm/buoc', {'id': H['Hồ sơ']['id'], 'viec': 'gui', 'nd': 'Đã đánh số trang'})
    kt('gửi lại', viec(b, i)[1]['viec']['lam'] == ['duyet', 'tra'])
    vai_b('nv')
    r = b.post('/tt/api/viec/buoc', {'id': i, 'viec': 'duyet'})
    kt('vừa mất quyền thì nút cũ bấm không ăn, dự án chặn', r[0] in (403, 404) and cua('Hồ sơ')[0]['tt'] == 2 and viec(b, i)[1].get('viec', {}).get('lam', []) == [], (r, viec(b, i)))
    r = tn.post('/tt/api/viec/buoc', {'id': i, 'viec': 'duyet'})
    h = chu.get(P + 'dv/hm')[1]['ds']
    kt('duyệt ở phiếu: phiếu xong, dự án chờ khách', r[0] == 200 and cua('Hồ sơ')[0]['tt'] == 3 and next(x for x in h if x['ten'] == 'Hồ sơ')['tt'] == 2, (r, h))
    r = tn.post(P + 'dv/hm/buoc', {'id': H['Hồ sơ']['id'], 'viec': 'khach_tra', 'nd': 'Khách muốn đổi bìa'})
    kt('khách yêu cầu sửa thì phiếu mở lại', r[0] == 200 and cua('Hồ sơ')[0]['tt'] == 1 and cua('Hồ sơ')[0]['tra'] == 'Khách muốn đổi bìa', (r, cua('Hồ sơ')))

    # Đổi người, đổi hạn, bỏ
    r = tn.post(P + 'dv/hm', {'id': H['Hồ sơ']['id'], 'ten': 'Hồ sơ', 'han': ng(12)})
    kt('lùi hạn mà không ghi lý do thì bị chặn', r[0] == 400 and 'lý do' in r[1]['loi'], r)
    luu(tn, 'Hồ sơ', han=ng(12), ly_do_han='Khách gửi ảnh muộn')
    kt('đổi hạn thì phiếu đổi theo', cua('Hồ sơ')[0]['han'] == ng(12) and len(cua('Hồ sơ')) == 1)
    luu(tn, 'Hồ sơ', lam_id=N['Người b'])
    v, cu = cua('Hồ sơ'), cua('Hồ sơ', 1)
    kt('đổi người: phiếu cũ hủy, phiếu mới cho người mới', len(v) == 1 and v[0]['ai'] == I['b'] and len(cu) == 1 and cu[0]['ai'] == I['a'], (v, cu))
    r = tn.post(P + 'dv/hm/bo', {'id': H['Hồ sơ']['id'], 'ly_do': 'Khách thôi làm', 'nd': 'Khách thôi làm'})
    kt('bỏ hạng mục thì phiếu hủy theo', r[0] == 200 and not cua('Hồ sơ'), r)

    # Giao cả loạt: một chuông, không tính hạn phản hồi từng việc
    ids = [tn.post(P + 'dv/hm', {'ten': f'Loạt {k}'})[1]['id'] for k in range(4)]
    r = tn.post(P + 'dv/hm/loat', {'ids': ids, 'dat': {'lam_id': N['Người b'], 'han': ng(7)}})
    for _ in range(60):
        if all(cua(f'Loạt {k}') for k in range(4)):
            break
        time.sleep(.25)
    d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db') if not os.path.exists(os.path.join(m.tam, 'trung-tam', 'trung-tam.db')) else os.path.join(m.tam, 'trung-tam', 'trung-tam.db'), timeout=10)
    cho = d.execute("SELECT COUNT(*) FROM viec_phan_hoi WHERE loai='phieu' AND ma IN(SELECT id FROM giao_viec WHERE ten LIKE 'Loạt %')").fetchone()[0]
    d.close()
    tb = [t for t in b.get('/tt/api/tb')[1]['ds'] if t['loai'] == 'viec_moi' and 'Loạt' in t['tieu'] + t['nd']]
    kt('giao loạt: đủ phiếu, một chuông chung, không đếm 30 phút từng việc', r[0] == 200 and all(len(cua(f'Loạt {k}')) == 1 for k in range(4)) and cho == 0 and [t['tieu'] for t in tb] == ['Bạn có 4 việc mới'], (r, cho, tb))
    for i in ids:
        tn.post(P + 'dv/hm/bo', {'id': i})

    # Không cần khách duyệt; tự giao cho mình
    luu(tn, 'Trang chủ', lam_id=N['Người tn'], duyet_id=None, han=ng(3))
    v = cua('Trang chủ')
    kt('tự giao cho mình thì vào thẳng Đang làm', v and v[0]['tt'] == 1 and v[0]['ai'] == I['tn'], v)
    kt('gửi rồi Chủ duyệt là xong hẳn', tn.post('/tt/api/viec/buoc', {'id': v[0]['id'], 'viec': 'xong', 'ly_do': 'Đã lên trang'})[0] == 200
       and chu.post('/tt/api/viec/buoc', {'id': v[0]['id'], 'viec': 'duyet'})[0] == 200 and cua('Trang chủ')[0]['tt'] == 3)

    # Tạo kèm dữ liệu mẫu, rồi xóa trong lúc một hạng mục mẫu đã giao cho người thật
    r = chu.post('/tt/api/du-an/tao', {**goc, 'ma': 'khach-mau', 'ten': 'Khách mẫu', 'mau': True})
    kt('tạo dự án dịch vụ kèm mẫu', r[0] == 200 and r[1].get('mau') == 57, r)
    kh = chu.get('/khach-mau/api/dv/hm?moi_trang=100')[1]
    hm = next(h for h in kh['ds'] if h['ten'] == 'Báo cáo giữa kỳ (mẫu)')
    nv = {n['name']: n['id'] for n in chu.get('/khach-mau/api/nhan_vien')[1]['ds']}
    h = chu.get(f"/khach-mau/api/dv/hm/mot?id={hm['id']}")[1]
    h = h.get('hm') or h
    r = chu.post('/khach-mau/api/dv/hm', {**{x: h.get(x) for x in ('id', 'ten', 'gd_id', 'nhom', 'mo_ta', 'xong_khi', 'link', 'tu', 'han', 'updated')}, 'lam_id': nv['Người a'], 'duyet_id': None, 'khach_duyet': True})
    kt('giao hạng mục mẫu cho người thật thì có phiếu', r[0] == 200 and len(cua('Báo cáo giữa kỳ (mẫu)')) == 1, r)
    r = next(r for r in chu.get('/tt/api/mau')[1]['ds'] if r['ma'] == 'khach-mau')
    kt('đếm được hạng mục mẫu', r['hang_muc'] == 57 and r['nv'] == 6, r)
    r = chu.post('/tt/api/mau/xoa', {'ma': 'khach-mau', 'go': 'XÓA'})
    kh = chu.get('/khach-mau/api/dv/hm')[1]
    kt('xóa mẫu giữ hạng mục đã nhập', r[0] == 200 and kh['tong'] == 2, (r, kh['tong']))
    for _ in range(90):  # nhịp kéo hạng mục về phiếu là 60 giây
        if not cua('Báo cáo giữa kỳ (mẫu)'):
            break
        time.sleep(1)
    kt('phiếu của hạng mục mẫu được hủy theo', not cua('Báo cáo giữa kỳ (mẫu)'), cua('Báo cáo giữa kỳ (mẫu)'))

    # Dự án tắt thì không bấm được, bật lại thì bấm được
    r = chu.post(P + 'dv/hm', {'ten': 'Bài viết', 'lam_id': N['Người a'], 'han': ng(4), 'khach_duyet': False})
    v = cua('Bài viết')
    kt('thêm hạng mục có người làm thì có phiếu', r[0] == 200 and len(v) == 1, r)
    kt('chưa nhận việc thì chưa gửi được', a.post('/tt/api/viec/buoc', {'id': v[0]['id'], 'viec': 'xong', 'ly_do': 'xong rồi'})[0] == 409)
    a.post('/tt/api/viec/buoc', {'id': v[0]['id'], 'viec': 'nhan'})
    chu.post('/tt/api/du-an/bat', {'ma': 'khach-a', 'bat': False})
    r = a.post('/tt/api/viec/buoc', {'id': v[0]['id'], 'viec': 'xong', 'ly_do': 'xong rồi'})
    kt('dự án tắt thì gửi duyệt báo thử lại, phiếu giữ nguyên', r[0] == 503 and cua('Bài viết')[0]['tt'] == 1, (r, cua('Bài viết')))
    kt('dự án tắt vẫn xem được phiếu', viec(a, v[0]['id'])[0] == 200)
    chu.post('/tt/api/du-an/bat', {'ma': 'khach-a', 'bat': True})
    r = a.post('/tt/api/viec/buoc', {'id': v[0]['id'], 'viec': 'xong', 'ly_do': 'xong rồi'})
    kt('bật lại thì gửi được', r[0] == 200, r)

    # Thiết lập
    x = chu.get('/tt/api/du-an/xem?ma=khach-a')[1]
    kt('mở thiết lập loại dịch vụ', x['loai'] == 'dich_vu' and x['khach'] == 'Khách A' and x['nhom'] == ['Video', 'Tài liệu'], x)
    r = chu.post('/tt/api/du-an/sua', {'ma': 'khach-a', 'phien': x['phien'], 'ten': 'Dự án A', 'khach': 'Khách A mới', 'doi_lam': 'Đội A', 'nhom': ['Video', 'Website']})
    kt('sửa thiết lập', r[0] == 200 and r[1]['doi'], r)
    kt('sửa không nạp lại kế hoạch', chu.get(P + 'dv/hm')[1]['tong'] == 2)

    # Tổng quan công ty
    for _ in range(40):  # vòng nền lấy số ngay sau khi dự án mở lại
        q = chu.get('/tt/api/tong-quan')[1]
        if (q['dv'][0]['so'] or {}).get('khach') == 'Khách A mới':
            break
        time.sleep(.25)
    kt('Tổng quan có tiến độ, không lẫn vào doanh số', q['ds'] == [] and q['dv'][0]['so']['tong'] == 2 and q['dv'][0]['so']['khach'] == 'Khách A mới', q)
    for d in ('/tt/api/trang-toi', '/tt/api/toan-canh', '/tt/api/van-phong', '/tt/api/viec/toi', '/tt/api/viec', '/tt/api/ban-do', '/tt/api/kiem-so', '/tt/api/vinh-danh', '/tt/api/muc-tieu'):
        s, r = chu.get(d)
        kt('màn chung không lỗi: ' + d, s == 200, (s, str(r)[:200]))
    for _ in range(40):
        t = chu.get('/tt/api/toan-canh')[1]
        if not t.get('dang_moi') and any(n['cua'] for n in t['nguoi']):
            break
        time.sleep(.25)
    ng_ = {n['ten']: n for n in t['nguoi']}
    kt('Từng người thấy việc dự án dịch vụ, không ghi doanh số 0', ng_['Người a']['cua'] and ng_['Người a']['tien'] is None and all(ng_['Người a'][k] is not None for k in ('qua_han', 'viec_nay', 'sap', 'xong')), ng_['Người a'])
    kt('người ngoài dự án không dính dự án dịch vụ', ng_['Người c']['cua'] == [], ng_['Người c'])
