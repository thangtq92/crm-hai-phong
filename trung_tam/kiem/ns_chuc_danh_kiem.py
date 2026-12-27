"""Kiểm danh sách chức danh: cấp bậc, ngừng dùng, đổi tên kéo theo hồ sơ, xếp tên gõ tay, không đụng quyền. Chạy: python -X utf8 -B trung_tam/kiem/ns_chuc_danh_kiem.py"""
import json
import os
import sqlite3

from ns_bang_cong_doc import cung_luc
from ns_chung import May

A, C = '/tt/api/ns/ho-so', '/tt/api/ns/ho-so/chuc-danh'

with May(8734) as m:
    v, kt = m.nv, m.kt
    chu, hr, gd, tn, a, la = (m.nguoi(i) for i in ('chu', 'hr', 'gd', 'tn', 'a', 'la'))
    db = m.db()
    db.isolation_level = None
    ph = {r['ten']: r['id'] for r in db.execute('SELECT id,ten FROM phong')}
    SALE, MKT = ph['Sale'], ph['Marketing']

    def loi(ten, kq, chu_='', ma=400):
        kt(ten, kq[0] == ma and chu_.lower() in str(kq[1].get('loi', '')).lower(), kq)

    def ds():
        return hr.get(C)[1]

    def theo(ten):
        return next((i for i in ds()['ds'] if i['ten'] == ten), None)

    def chuc(nv):
        return db.execute('SELECT chuc_danh FROM nhan_vien WHERE id=?', (v[nv],)).fetchone()[0]

    def dat(nv, ten, ai=None, **k):
        return (ai or hr).post(A + '/luu', {'id': v[nv], 'chuc_danh': ten, **k})

    # ---------- Danh sách sẵn, quyền ----------
    d = ds()
    kt('bảy chức danh có sẵn, đúng thứ tự cấp', [i['ten'] for i in d['ds']] == ['Giám đốc', 'Trưởng dự án', 'Trưởng phòng', 'Trưởng nhóm', 'Nhân viên', 'Thử việc', 'Cộng tác viên'], d['ds'])
    kt('năm cấp bậc', [i[0] for i in d['cap']] == [1, 2, 3, 4, 5])
    kt('chưa ai có chức danh', d['chua'] == d['tong'] == 7 and d['la'] == [], d)
    for t, u in (('giám đốc', gd), ('trưởng phòng', tn), ('nhân viên', a), ('không hồ sơ', la)):
        kt(f'{t} không xem, không sửa được danh sách', [u.get(C)[0], u.post(C, {'ten': 'Lạ', 'cap': 1})[0], u.post(C + '/gom', {'ds': [{'ten': 'x', 'sang': 1}]})[0]] == [403] * 3)
    kt('danh mục chỉ kèm chức danh cho nhân sự', len(hr.get('/tt/api/ns/chung')[1]['chuc_danh']) == 7 and a.get('/tt/api/ns/chung')[1]['chuc_danh'] == [])

    # ---------- Thêm, sửa, dữ liệu bậy ----------
    r = hr.post(C, {'ten': '  Quay   phim ', 'cap': 4, 'phong_id': MKT})
    qp = r[1].get('id')
    kt('thêm chức danh riêng một phòng', r[0] == 200 and theo('Quay phim')['phong'] == 'Marketing', r)
    loi('trùng tên, khác hoa thường', hr.post(C, {'ten': 'quay PHIM', 'cap': 4}), 'đã có chức danh')
    for t, o in (('tên trống', {'ten': ' '}), ('tên là danh sách', {'ten': ['a']}), ('cấp lạ', {'cap': 9}), ('cấp trống', {'cap': ''}), ('cấp là chữ', {'cap': 'x'}), ('phòng không có', {'phong_id': 999}), ('id lạ', {'id': 999}), ('id bậy', {'id': "1' OR 1=1"})):
        r = hr.post(C, {'ten': 'Thử chặn', 'cap': 4, **o})
        kt('chặn ' + t, r[0] in (400, 404) and r[1].get('loi') and not theo('Thử chặn'), r)
    kq = cung_luc(*[lambda: hr.post(C, {'ten': 'Bấm đúp', 'cap': 4})] * 4)
    kt('bốn lần bấm cùng lúc chỉ được một', sorted(i[0] for i in kq) == [200, 400, 400, 400], kq)

    # ---------- Chọn từ hồ sơ ----------
    kt('chọn chức danh trong danh sách', dat('a', 'nhân viên')[0] == 200 and chuc('a') == 'Nhân viên')
    loi('gõ tên ngoài danh sách thì từ chối', dat('a', 'Tên bịa'), 'chưa có trong danh sách')
    kt('bỏ trống được', dat('b', '')[0] == 200)
    loi('kiêm nhiệm cũng phải chọn trong danh sách', hr.post(A + '/kiem-nhiem', {'nv_id': v['a'], 'phong_id': MKT, 'chuc_danh': 'Tên bịa'}), 'chưa có trong danh sách')
    kt('kiêm nhiệm chọn trong danh sách', hr.post(A + '/kiem-nhiem', {'nv_id': v['a'], 'phong_id': MKT, 'chuc_danh': 'Quay phim'})[0] == 200)
    so = db.execute('SELECT COUNT(*) FROM nhan_vien').fetchone()[0]
    loi('thêm người mới với tên ngoài danh sách', hr.post(A + '/luu', {'ten': 'Người mới', 'phong_id': SALE, 'chuc_danh': 'Tên bịa', 'ngay_vao': '2026-12-01'}), 'chưa có')
    kt('không để lại hồ sơ dở', db.execute('SELECT COUNT(*) FROM nhan_vien').fetchone()[0] == so)
    i = theo('Quay phim')
    kt('đếm đúng người giữ và kiêm nhiệm', (i['so'], i['kiem'], theo('Nhân viên')['so'], theo('Nhân viên')['nguoi']) == (0, 1, 1, ['Người a']), i)

    # ---------- Ngừng dùng ----------
    kt('ngừng dùng khi còn người giữ', hr.post(C, {'id': qp, 'an': True})[0] == 200)
    loi('đã ngừng thì không chọn mới được', dat('b', 'Quay phim'), 'đã ngừng dùng')
    k = db.execute('SELECT id FROM kiem_nhiem WHERE nv_id=?', (v['a'],)).fetchone()[0]
    kt('người đang giữ vẫn sửa ngày được', hr.post(A + '/kiem-nhiem', {'id': k, 'den': '2027-06-30'})[0] == 200)
    kt('mở dùng lại', hr.post(C, {'id': qp, 'an': False})[0] == 200 and dat('c', 'Quay phim')[0] == 200)

    # ---------- Tên gõ tay từ trước ----------
    for n, t in (('b', 'Trưởng phòng Sale'), ('tn', 'trưởng phòng sale'), ('gd', 'Kế toán')):
        db.execute('UPDATE nhan_vien SET chuc_danh=? WHERE id=?', (t, v[n]))
    d = ds()
    la_ = {i['ten'].casefold(): i for i in d['la']}
    kt('gom tên khác hoa thường thành một dòng', set(la_) == {'trưởng phòng sale', 'kế toán'} and la_['trưởng phòng sale']['so'] == 2, d['la'])
    kt('gợi ý đổi khi tên chỉ hơn tên chuẩn ở tên phòng', la_['trưởng phòng sale']['goi_y'] == theo('Trưởng phòng')['id'] and la_['kế toán']['goi_y'] is None)
    kt('cộng lại bằng số người đang làm', sum(i['so'] for i in d['ds'] + d['la']) + d['chua'] == d['tong'], d)
    kt('chỉ xem thì chưa hồ sơ nào đổi', chuc('b') == 'Trưởng phòng Sale')
    kt('sửa ô khác vẫn giữ tên cũ', hr.post(A + '/luu', {'id': v['gd'], 'chuc_danh': 'Kế toán', 'sdt': '0900000111'})[0] == 200 and chuc('gd') == 'Kế toán')
    vai = [tuple(r) for r in m.db().execute('SELECT id,tai_khoan_id,quan_ly_id,phong_id FROM nhan_vien ORDER BY id')]

    def quyen():
        c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'))
        kq = c.execute('SELECT id,vai_he_thong,hoat_dong FROM tai_khoan ORDER BY id').fetchall()
        c.close()
        return kq

    q0 = quyen()
    for t, o in (('không phải danh sách', {'ds': 'x'}), ('rỗng', {'ds': []}), ('phần tử lạ', {'ds': [1]}), ('tên trống', {'ds': [{'ten': '', 'sang': 'moi'}]}), ('đích không có', {'ds': [{'ten': 'Kế toán', 'sang': 999}]}), ('đích là chữ', {'ds': [{'ten': 'Kế toán', 'sang': 'x'}]})):
        r = hr.post(C + '/gom', o)
        kt('xếp tên, chặn ' + t, r[0] == 400 and chuc('gd') == 'Kế toán', r)
    loi('một dòng sai thì không dòng nào đổi', hr.post(C + '/gom', {'ds': [{'ten': 'Trưởng phòng Sale', 'sang': theo('Trưởng phòng')['id']}, {'ten': 'Kế toán', 'sang': 999}]}), 'không còn dùng')
    kt('đã trả lại như cũ', chuc('b') == 'Trưởng phòng Sale')
    r = hr.post(C + '/gom', {'ds': [{'ten': 'Trưởng phòng Sale', 'sang': theo('Trưởng phòng')['id']}, {'ten': 'Kế toán', 'sang': 'moi'}]})
    kt('xếp xong: đổi sang tên chuẩn, thêm tên mới', r[0] == 200 and r[1]['so'] == 3 and (chuc('b'), chuc('tn'), chuc('gd')) == ('Trưởng phòng', 'Trưởng phòng', 'Kế toán'), r)
    kt('không còn tên gõ tay, tên mới vào danh sách', ds()['la'] == [] and theo('Kế toán')['cap'] == 4 and theo('Kế toán')['so'] == 1)
    loi('xếp lại lần nữa thì báo', hr.post(C + '/gom', {'ds': [{'ten': 'Kế toán', 'sang': 'moi'}]}), 'vừa được xếp', 409)

    # ---------- Đổi tên ----------
    cu = hr.get(f"{A}/mot?id={v['b']}")[1]['nv']['sua']
    m.gio('2026-12-22T08:31:00')
    r = hr.post(C, {'id': theo('Trưởng phòng')['id'], 'ten': 'Trưởng bộ phận'})
    kt('đổi tên thì mọi hồ sơ đổi theo', r[0] == 200 and r[1]['doi'] == 2 and chuc('b') == chuc('tn') == 'Trưởng bộ phận', r)
    loi('hồ sơ mở từ trước không lưu đè', dat('b', 'Nhân viên', sua=cu), 'người khác sửa', 409)
    db.execute("UPDATE kiem_nhiem SET phong_id=?,den='' WHERE id=?", (SALE, k))
    db.execute("UPDATE nhan_vien SET chuc_danh='Quay chụp' WHERE id=?", (v['a'],))
    loi('đổi tên làm một người có hai vị trí giống nhau thì từ chối', hr.post(C, {'id': qp, 'ten': 'Quay chụp'}), 'hai vị trí')
    kt('từ chối thì giữ nguyên cả danh sách lẫn hồ sơ', theo('Quay phim') and not theo('Quay chụp') and chuc('c') == 'Quay phim')

    # ---------- Không đụng quyền ----------
    kt('đổi chức danh không đổi vai, quản lý, phòng', [tuple(r) for r in m.db().execute('SELECT id,tai_khoan_id,quan_ly_id,phong_id FROM nhan_vien ORDER BY id')] == vai and len(q0) > 6 and quyen() == q0)
    kt('đặt Giám đốc cho nhân viên cũng không mở thêm quyền', dat('a', 'Giám đốc')[0] == 200 and a.get(C)[0] == 403 and a.get(A)[0] == 403)
    nk = json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False)
    kt('mọi thay đổi có trong nhật ký', all(i in nk for i in ('Thêm chức danh', 'Sửa chức danh', 'Xếp chức danh', 'Trưởng phòng thành Trưởng bộ phận, 2 hồ sơ', 'ngừng dùng')))
