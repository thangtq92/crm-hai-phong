"""Kiểm mảng Hồ sơ nhân viên. Chạy: python -X utf8 -B trung_tam/kiem/ns_ho_so_kiem.py"""
import json
import os
import sqlite3
import threading

from ns_chung import May

A = '/tt/api/ns/ho-so'

with May(8721) as m:
    chu, hr, gd, tn, a, b, la = (m.nguoi(i) for i in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'la'))
    nv, kt = m.nv, m.kt

    def ok(ten, kq, them=True):
        kt(ten, kq[0] == 200 and them, kq)
        return kq[1]

    def loi(ten, kq, chu_='', ma=400):
        kt(ten, kq[0] == ma and chu_.lower() in str(kq[1].get('loi', '')).lower(), kq)

    def mot(id_, ai=hr):
        return ai.get(f'{A}/mot?id={id_}')[1]

    def cung_luc(*viec):
        kq = [None] * len(viec)

        def chay(i):
            kq[i] = viec[i]()
        ds = [threading.Thread(target=chay, args=(i,)) for i in range(len(viec))]
        [t.start() for t in ds]
        [t.join() for t in ds]
        return kq

    def sql(cau, *ts):
        c = m.db()
        try:
            r = [dict(i) for i in c.execute(cau, ts)]
            c.commit()
            return r
        finally:
            c.close()

    # ---------- Cột Dự án phụ trách ----------
    tk = sql('SELECT tai_khoan_id t FROM nhan_vien WHERE id=?', nv['b'])[0]['t']
    crm = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    for i, (ten, bat, mo) in enumerate((('Dự án thử một', 1, 1), ('Dự án thử tắt', 0, 1), ('Dự án thử đã rút', 1, 0))):
        crm.execute('INSERT INTO du_an(id,ma,ten,bat) VALUES(?,?,?,?)', (9001 + i, f'thu-{i}', ten, bat))
        crm.execute('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,1,?)', (tk, 9001 + i, mo))
    crm.commit()
    pt = {n['id']: n['du_an'] for n in hr.get(A + '?moi=100')[1]['ds']}
    kt('cột dự án phụ trách: chỉ dự án đang chạy và còn được mở', pt[nv['b']] == ['Dự án thử một'] and pt[nv['a']] == [], pt)
    crm.executescript('DELETE FROM thanh_vien WHERE du_an_id>9000; DELETE FROM du_an WHERE id>9000')
    crm.close()

    # ---------- Quyền ----------
    POST = ('luu', 'tu-tai-khoan', 'nghi-viec', 'di-lam-lai', 'hop-dong', 'hop-dong/bo', 'tai-san', 'tai-san/tra', 'viec', 'viec/xong', 'phong')
    for ten, ai in (('lãnh đạo', gd), ('trưởng phòng', tn), ('nhân viên', a), ('chưa có hồ sơ', la)):
        loi(ten + ' không xem được danh sách', ai.get(A), ma=403)
        loi(ten + ' không xem được phòng ban', ai.get(A + '/phong'), ma=403)
        for p in POST:
            loi(f'{ten} không gọi được {p}', ai.post(f'{A}/{p}', {'id': nv['b'], 'nv_id': nv['b'], 'ten': 'x'}), ma=403)
        loi(ten + ' không xem hồ sơ người khác', ai.get(f"{A}/mot?id={nv['b']}"), ma=404)
        kt(ten + ' không thấy số việc hồ sơ', ai.get('/tt/api/ns/dem')[1]['ho_so'] == 0)
    kt('trả lời 404 không lộ tên', 'Người' not in str(a.get(f"{A}/mot?id={nv['b']}")[1]))
    loi('chưa có hồ sơ thì chỉ cách', la.get(A + '/mot'), 'Nhờ Quản trị', 404)
    loi('chưa có hồ sơ không tự sửa', la.post(A + '/toi', {'sdt': '0900000001'}), 'Nhờ', 404)

    # ---------- Danh sách ----------
    d = ok('HR xem danh sách', hr.get(A))
    kt('đủ 7 người', d['tong'] == 7 and d['dem'] == {'lam': 7, 'thu_viec': 0, 'nghi': 0, 'sap_het': 0}, d['dem'])
    kt('gợi mã kế tiếp', d['ma_moi'] == 'NV8', d['ma_moi'])
    kt('tài khoản chưa có hồ sơ', [t['ten_dang_nhap'] for t in d['nhac']['tai_khoan']] == ['la'], d['nhac']['tai_khoan'])
    kt('tìm không dấu', hr.get(A + '?tim=nguoi%20TN')[1]['tong'] == 1)
    kt('trang quá lớn thì về trang cuối', hr.get(A + '?trang=99')[1]['trang'] == 1)
    ok('chủ cũng xem được', chu.get(A))
    for q in ('tt=xyz', 'trang=0', 'trang=a', 'moi=7', 'moi=9999', 'phong=abc'):
        loi('tham số bậy ' + q, hr.get(f'{A}?{q}'))
    loi('mã hồ sơ bậy', hr.get(A + '/mot?id=abc'))
    loi('hồ sơ không có', hr.get(A + '/mot?id=9999'), ma=404)

    # ---------- Tạo, sửa ----------
    ph = {p['ten']: p['id'] for p in hr.get(A + '/phong')[1]['ds']}
    d = ok('thêm nhân viên', hr.post(A + '/luu', {'ten': '  Lê   Thị Đào ', 'ngay_vao': '2026-12-01', 'phong_id': ph['Media'], 'loai': 'thu_viec', 'sdt': '+84 900 000 111', 'ngay_sinh': '2000-12-25', 'quan_ly_id': nv['c']}))
    dao = d['id']
    h = mot(dao)
    kt('mã tự sinh, tên và SĐT gọn', (h['nv']['ma'], h['nv']['ten'], h['nv']['sdt']) == ('NV8', 'Lê Thị Đào', '0900000111'), h['nv'])
    kt('có 5 việc nhận người', len(h['viec']) == 5 and not any(v['xong_luc'] for v in h['viec']), h['viec'])
    kt('có số phép', h['phep']['quyen'] == 1, h['phep'])
    kt('tìm bằng chữ không dấu có đ', hr.get(A + '?tim=dao')[1]['tong'] == 1)
    kt('tìm bằng SĐT', hr.get(A + '?tim=0900%20000%20111')[1]['tong'] == 1)
    kt('tab thử việc', hr.get(A + '?tt=thu_viec')[1]['tong'] == 1)
    kt('sinh nhật chỉ có ngày tháng', [(i['nv'], i['ngay'], i['con']) for i in hr.get(A)[1]['nhac']['sinh_nhat']] == [(dao, '25/12', 3)])
    co = {'ten': 'Thử Lỗi', 'ngay_vao': '2026-12-01'}
    for ten, o, chu_ in (('thiếu tên', {'ten': ''}, 'họ tên'), ('thiếu ngày vào', {'ngay_vao': ''}, 'Ngày vào'), ('ngày không có thật', {'ngay_vao': '2026-02-30'}, 'Ngày vào'), ('ngày vào quá xa', {'ngay_vao': '2062-01-01'}, 'một năm'),
                          ('loại lạ', {'loai': 'xep'}, 'loại'), ('loại là danh sách', {'loai': []}, ''), ('loại kiểu lạ', {'loai': {'a': 1}}, ''), ('SĐT sai', {'sdt': '123'}, '10 số'), ('email sai', {'email': 'abc'}, 'Email'),
                          ('mã có dấu', {'ma': 'Mã 1'}, 'Mã'), ('mã trùng', {'ma': 'nv1'}, 'đã có người dùng'), ('phòng lạ', {'phong_id': 999}, 'phòng'), ('phòng bậy', {'phong_id': 'x'}, 'Phòng'), ('quản lý lạ', {'quan_ly_id': 999}, ''),
                          ('ca lạ', {'ca_id': 99}, 'ca'), ('tài khoản lạ', {'tai_khoan_id': 99}, 'tài khoản'), ('tài khoản đã nối', {'tai_khoan_id': 5}, 'đã nối'), ('còn nhỏ tuổi', {'ngay_sinh': '2020-01-01'}, '15 tuổi'),
                          ('chính thức trước ngày vào', {'ngay_chinh': '2026-11-01'}, 'chính thức'), ('giới tính lạ', {'gioi': 'x'}, 'Giới'), ('tên là đối tượng', {'ten': {'a': 1}}, '')):
        kq = hr.post(A + '/luu', {**co, **o})
        kt('từ chối ' + ten, kq[0] in (400, 404) and chu_.lower() in kq[1]['loi'].lower(), kq)
    kt('lỗi thì không tạo gì', hr.get(A)[1]['dem']['lam'] == 8)
    kq = cung_luc(*[lambda: hr.post(A + '/luu', {**co, 'ten': 'Hai Người', 'tai_khoan_id': 8, 'viec': False}), lambda: chu.post(A + '/luu', {**co, 'ten': 'Hai Người', 'tai_khoan_id': 8, 'viec': False})])
    kt('hai người nối cùng một tài khoản: một người được', sorted(k[0] for k in kq) == [200, 400], kq)
    la_id = next(k[1]['id'] for k in kq if k[0] == 200)
    kt('không sinh việc khi người đã làm lâu', mot(la_id)['viec'] == [])
    ok('gỡ tài khoản', hr.post(A + '/luu', {'id': la_id, 'tai_khoan_id': ''}))
    kq = cung_luc(*[lambda i=i: hr.post(A + '/luu', {**co, 'ten': f'Song Song {i}', 'viec': False}) for i in range(5)])
    kt('năm người thêm cùng lúc: mã không trùng', all(k[0] == 200 for k in kq) and len({k[1]['ma'] for k in kq}) == 5, kq)
    sql("DELETE FROM nhan_vien WHERE ten LIKE 'Song Song%'")

    m.gio('2026-12-22T08:31:00')
    cu = mot(dao)['nv']
    ok('khai chức danh', hr.post(A + '/chuc-danh', {'ten': 'Quay phim', 'cap': 4}))
    ok('sửa một ô', hr.post(A + '/luu', {'id': dao, 'sua': cu['sua'], 'chuc_danh': 'Quay phim'}))
    kt('ô khác giữ nguyên', mot(dao)['nv']['sdt'] == '0900000111' and mot(dao)['nv']['chuc_danh'] == 'Quay phim')
    loi('sửa trên bản cũ thì báo', chu.post(A + '/luu', {'id': dao, 'sua': cu['sua'], 'chuc_danh': 'Khác'}), 'người khác sửa', 409)
    loi('tự làm quản lý của mình', hr.post(A + '/luu', {'id': nv['a'], 'quan_ly_id': nv['a']}), 'của mình')
    loi('vòng tròn hai cấp', hr.post(A + '/luu', {'id': nv['gd'], 'quan_ly_id': nv['a']}), 'dưới quyền')
    loi('đổi mã trùng', hr.post(A + '/luu', {'id': nv['a'], 'ma': 'NV1'}), 'đã có')
    loi('sửa người không có', hr.post(A + '/luu', {'id': 999, 'ten': 'Ma Nào'}), ma=404)
    kq = cung_luc(lambda: hr.post(A + '/luu', {'id': nv['a'], 'quan_ly_id': nv['c']}), lambda: chu.post(A + '/luu', {'id': nv['c'], 'quan_ly_id': nv['a']}))
    kt('hai người cùng tạo vòng tròn: một người bị chặn', sorted(k[0] for k in kq) == [200, 400], kq)
    hr.post(A + '/luu', {'id': nv['c'], 'quan_ly_id': nv['gd']})
    hr.post(A + '/luu', {'id': nv['a'], 'quan_ly_id': nv['tn']})
    kt('trả lại quản lý cũ', mot(nv['a'])['quan_ly'] == 'Người tn' and mot(nv['c'])['quan_ly'] == 'Người gd')
    d = ok('trưởng phòng đổi phòng thì được nhắc', hr.post(A + '/luu', {'id': nv['tn'], 'phong_id': ph['IT']}))
    kt('câu nhắc nói phòng nào', 'Sale' in ' '.join(d['bao']), d)
    hr.post(A + '/luu', {'id': nv['tn'], 'phong_id': ph['Sale']})

    # HR không tự đổi thứ chạm tới công của mình
    for o in ({'cham': False}, {'ngay_vao': '2020-01-01'}, {'tai_khoan_id': ''}, {'ghi_chu': 'x'}):
        loi(f'HR không tự đổi {list(o)[0]}', hr.post(A + '/luu', {'id': nv['hr'], **o}), 'Chủ hệ thống', 403)
    loi('HR không tự ghi nghỉ việc', hr.post(A + '/nghi-viec', {'id': nv['hr'], 'ngay': '2026-12-31', 'ly_do': 'x'}), ma=403)
    ok('HR tự sửa ô thường của mình', hr.post(A + '/luu', {'id': nv['hr'], 'email': 'hr@example.com', 'cham': True}))
    ok('Chủ đổi được cho HR', chu.post(A + '/luu', {'id': nv['hr'], 'ghi_chu': 'Ghi chú kín'}))
    kt('HR không thấy ghi chú về mình', 'ghi_chu' not in mot(nv['hr'])['nv'])
    kt('Chủ thấy', mot(nv['hr'], chu)['nv']['ghi_chu'] == 'Ghi chú kín')

    # ---------- Của mình ----------
    ok('HR ghi chú cho a', hr.post(A + '/luu', {'id': nv['a'], 'ghi_chu': 'Bí mật'}))
    ok('tự sửa liên hệ', a.post(A + '/toi', {'sdt': '0911 222 333', 'dia_chi': 'Số 1 đường Mẫu', 'khan_ten': 'Mẹ', 'khan_sdt': '0911222334', 'ten': 'Đổi Tên', 'phep_nam': 99, 'quan_ly_id': None, 'ghi_chu': 'x'}))
    d = ok('xem của mình', a.get(A + '/mot'))
    kt('chỉ đổi ô được phép', d['nv']['sdt'] == '0911222333' and d['nv']['ten'] == 'Người a' and d['nv']['phep_nam'] is None and d['nv']['quan_ly_id'] == nv['tn'], d['nv'])
    kt('không lộ ghi chú', 'Bí mật' not in json.dumps(d, ensure_ascii=False) and mot(nv['a'])['nv']['ghi_chu'] == 'Bí mật')
    ok('xem của mình bằng id', a.get(f"{A}/mot?id={nv['a']}"))
    loi('tự sửa SĐT sai', a.post(A + '/toi', {'sdt': 'abc'}), '10 số')
    loi('SĐT là danh sách', a.post(A + '/toi', {'sdt': [1]}))
    nk = str(chu.get('/tt/api/nhat-ky?ky=nam')[1])
    kt('nhật ký không có SĐT, địa chỉ', '0911222333' not in nk and 'đường Mẫu' not in nk and '0900000111' not in nk)

    # ---------- Hợp đồng ----------
    HD = A + '/hop-dong'
    kt('chưa có hợp đồng thì không nhắc a', not hr.get(A)[1]['nhac']['hop_dong'])
    ok('thêm hợp đồng', hr.post(HD, {'nv_id': nv['a'], 'loai': 'Xác định thời hạn', 'tu': '2026-01-01', 'den': '2027-01-10', 'link': 'https://example.com/a'}))
    d = hr.get(A)[1]['nhac']['hop_dong']
    kt('nhắc trước hạn', [(i['nv'], i['con']) for i in d] == [(nv['a'], 19)], d)
    truoc = hr.get('/tt/api/ns/dem')[1]['ho_so']
    kt('đếm = hợp đồng tới hạn + việc chưa xong', truoc == 1 + 5, truoc)
    for ten, o, chu_ in (('loại lạ', {'loai': 'Miệng'}, 'loại'), ('ngày hết trước ngày đầu', {'den': '2026-12-01'}, 'sau ngày'), ('thiếu ngày hết', {'den': ''}, 'hết hạn'), ('đường dẫn javascript', {'link': 'javascript:alert(1)'}, 'https'), ('người lạ', {'nv_id': 999}, '')):
        kq = hr.post(HD, {'nv_id': nv['a'], 'loai': 'Xác định thời hạn', 'tu': '2027-01-11', 'den': '2028-01-10', **o})
        kt('hợp đồng từ chối ' + ten, kq[0] in (400, 404) and chu_.lower() in kq[1]['loi'].lower(), kq)
    moi = {'nv_id': nv['a'], 'loai': 'Xác định thời hạn', 'tu': '2027-01-11', 'den': '2028-01-10'}
    kq = cung_luc(lambda: hr.post(HD, moi), lambda: chu.post(HD, moi))
    kt('bấm hai lần chỉ thêm một bản', sorted(k[0] for k in kq) == [200, 400], kq)
    kt('có bản mới thì thôi nhắc', not hr.get(A)[1]['nhac']['hop_dong'])
    ds = mot(nv['a'])['hop_dong']
    ok('sửa số hợp đồng', hr.post(HD, {'id': ds[0]['id'], 'so': 'HD-9', 'tu': '2000-01-01', 'loai': 'x'}))
    kt('sửa không đổi được ngày', (lambda i: (i['so'], i['tu']))(mot(nv['a'])['hop_dong'][0]) == ('HD-9', '2027-01-11'))
    kq = cung_luc(lambda: hr.post(HD + '/bo', {'id': ds[0]['id']}), lambda: chu.post(HD + '/bo', {'id': ds[0]['id']}))
    kt('bỏ hai lần: lần sau được báo', sorted(k[0] for k in kq) == [200, 400], kq)
    kt('bỏ vẫn giữ dòng, HR thấy, người đó không thấy', sum(i['bo'] for i in mot(nv['a'])['hop_dong']) == 1 and len(a.get(A + '/mot')[1]['hop_dong']) == 1)
    kt('bỏ bản mới thì nhắc lại', len(hr.get(A)[1]['nhac']['hop_dong']) == 1)
    m.gio('2027-01-12T09:00:00')
    kt('quá hạn vẫn nhắc', hr.get(A)[1]['nhac']['hop_dong'][0]['con'] == -2)
    ok('ký không thời hạn', hr.post(HD, {'nv_id': nv['a'], 'loai': 'Không xác định thời hạn', 'tu': '2027-01-11', 'den': '2027-01-12'}))
    kt('không thời hạn thì hết nhắc', not hr.get(A)[1]['nhac']['hop_dong'] and mot(nv['a'])['hop_dong'][0]['den'] == '')
    m.gio('2026-12-22T09:00:00')

    # ---------- Thử việc ----------
    kt('thử việc chưa tới hạn', not hr.get(A)[1]['nhac']['thu_viec'])
    ok('hợp đồng thử việc', hr.post(HD, {'nv_id': dao, 'loai': 'Thử việc', 'tu': '2026-12-01', 'den': '2026-12-31'}))
    kt('ký hợp đồng thì việc tự xong', [v['ten'] for v in mot(dao)['viec'] if v['xong_luc']] == ['Ký hợp đồng'])
    d = hr.get(A)[1]['nhac']
    kt('nhắc thử việc, không nhắc đôi', [(i['nv'], i['con']) for i in d['thu_viec']] == [(dao, 9)] and not d['hop_dong'], d)
    ok('chuyển chính thức', hr.post(A + '/luu', {'id': dao, 'loai': 'chinh_thuc', 'ngay_chinh': '2027-01-01'}))
    d = hr.get(A)[1]['nhac']
    kt('chính thức rồi thì nhắc ký hợp đồng mới', not d['thu_viec'] and [i['nv'] for i in d['hop_dong']] == [dao], d)

    # ---------- Tài sản, việc ----------
    TS = A + '/tai-san'
    ok('giao laptop', hr.post(TS, {'nv_id': dao, 'ten': 'Laptop', 'ma': 'ts-1', 'giao': '2026-12-02'}))
    loi('thiết bị đang có người giữ', hr.post(TS, {'nv_id': nv['a'], 'ten': 'Laptop', 'ma': 'TS-1'}), 'Lê Thị Đào giữ')
    loi('thiếu tên thiết bị', hr.post(TS, {'nv_id': dao}), 'tên thiết bị')
    loi('giao ở tương lai', hr.post(TS, {'nv_id': dao, 'ten': 'Chuột', 'giao': '2027-02-01'}), 'tương lai')
    ts = mot(dao)['tai_san'][0]['id']
    loi('trả trước ngày giao', hr.post(TS + '/tra', {'id': ts, 'tra': '2026-12-01'}), 'từ ngày giao')
    V = A + '/viec'
    ok('thêm việc', hr.post(V, {'nv_id': dao, 'nhom': 'vao', 'ten': 'Làm thẻ xe'}))
    loi('thêm việc trùng', hr.post(V, {'nv_id': dao, 'nhom': 'vao', 'ten': 'Làm thẻ xe'}), 'đã có')
    loi('việc nghỉ cho người đang làm', hr.post(V, {'nv_id': dao, 'nhom': 'nghi', 'ten': 'x'}), 'chưa nghỉ')
    loi('nhóm việc lạ', hr.post(V, {'nv_id': dao, 'nhom': ['vao'], 'ten': 'x'}), 'Chọn')
    v = next(i['id'] for i in mot(dao)['viec'] if i['ten'] == 'Làm thẻ xe')
    ok('đánh dấu xong', hr.post(V + '/xong', {'id': v}))
    ok('người thứ hai bấm lại', chu.post(V + '/xong', {'id': v}))
    kt('giữ tên người làm trước', next(i['ai'] for i in mot(dao)['viec'] if i['id'] == v) == 'Người hr')
    ok('mở lại việc', hr.post(V + '/xong', {'id': v, 'xong': False}))
    loi('việc không có', hr.post(V + '/xong', {'id': 9999}), ma=404)

    # ---------- Nghỉ việc ----------
    NG = A + '/nghi-viec'
    loi('nghỉ thiếu lý do', hr.post(NG, {'id': nv['tn'], 'ngay': '2026-12-25'}), 'lý do')
    loi('chưa chọn người quản lý thay', hr.post(NG, {'id': nv['tn'], 'ngay': '2026-12-25', 'ly_do': 'Chuyển việc'}), '2 người dưới quyền')
    loi('giao cho chính người nghỉ', hr.post(NG, {'id': nv['tn'], 'ngay': '2026-12-25', 'ly_do': 'x', 'giao_cho': nv['tn']}), 'khác')
    loi('nghỉ trước ngày vào', hr.post(NG, {'id': nv['tn'], 'ngay': '2024-12-25', 'ly_do': 'x', 'giao_cho': 0}), 'ngày vào')
    sql("INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,'2026-12-22','2026-12-22T08:30:00','vao','x')", nv['tn'])
    loi('còn công sau ngày nghỉ', hr.post(NG, {'id': nv['tn'], 'ngay': '2026-12-20', 'ly_do': 'x', 'giao_cho': 0}), '22/12/2026')
    loi('ngày vào làm sau công đã có', hr.post(A + '/luu', {'id': nv['tn'], 'ngay_vao': '2026-12-23'}), 'đã có công')
    sql("INSERT INTO don(nv_id,loai,tu,den,tao) VALUES(?,'phep','2026-12-28','2026-12-28','x')", nv['tn'])
    kq = cung_luc(*[lambda ai=ai: ai.post(NG, {'id': nv['tn'], 'ngay': '2026-12-25', 'ly_do': 'Chuyển việc', 'giao_cho': nv['a']}) for ai in (hr, chu)])
    kt('hai người ghi nghỉ cùng lúc: một lần', sorted(k[0] for k in kq) == [200, 400], kq)
    d = next(k[1] for k in kq if k[0] == 200)
    kt('nhắc phòng trống trưởng, rút đơn chờ', 'Sale' in str(d['bao']) and 'Đã rút 1 đơn' in str(d['bao']), d)
    kt('cấp dưới lên thay báo cáo cho cấp trên cũ', mot(nv['a'])['quan_ly'] == 'Người gd' and mot(nv['b'])['quan_ly'] == 'Người a')
    kt('trưởng phòng bỏ trống', next(p for p in hr.get(A + '/phong')[1]['ds'] if p['ten'] == 'Sale')['truong_id'] is None)
    h = mot(nv['tn'])
    kt('sinh 5 việc nghỉ', len([i for i in h['viec'] if i['nhom'] == 'nghi']) == 5)
    kt('chưa tới ngày cuối thì vẫn đang làm', not h['da_nghi'] and hr.get(A)[1]['dem']['nghi'] == 0 and tn.get('/tt/api/toi')[1]['user']['ns']['cham'])
    kt('không tự khóa tài khoản', h['tai_khoan']['hoat_dong'] == 1 and tn.get('/tt/api/toi')[1]['user'] is not None)
    kt('người đó không thấy lý do và việc nghỉ', (lambda i: 'ly_do_nghi' not in i['nv'] and not i['viec'])(tn.get(A + '/mot')[1]))
    khoa = next(i['id'] for i in h['viec'] if i['ten'].startswith('Khóa tài khoản'))
    loi('chưa khóa tài khoản thì chưa xong việc', hr.post(V + '/xong', {'id': khoa}), 'vẫn đang mở')
    ok('khóa tài khoản', chu.post('/tt/api/nhan-su/khoa', {'id': 4, 'giao_cho': {}}))
    ok('khóa rồi thì xong được', hr.post(V + '/xong', {'id': khoa}))
    loi('không chọn người đã nghỉ làm quản lý', hr.post(A + '/luu', {'id': nv['b'], 'quan_ly_id': nv['tn']}), 'đã nghỉ việc')
    loi('không giao thiết bị cho người đã nghỉ', hr.post(TS, {'nv_id': nv['tn'], 'ten': 'x'}), 'đã nghỉ')
    m.gio('2026-12-26T09:00:00')
    kt('qua ngày cuối thì sang tab Đã nghỉ', hr.get(A + '?tt=nghi')[1]['ds'][0]['id'] == nv['tn'])

    # đi làm lại: ghi nhầm
    L = A + '/di-lam-lai'
    loi('người đang làm không cần ghi', hr.post(L, {'id': nv['a']}), 'đang làm')
    d = ok('ghi nhầm thì quay lại', hr.post(L, {'id': nv['tn'], 'ngay': '2026-12-26'}))
    h = mot(nv['tn'])
    kt('như chưa nghỉ, việc đã xong vẫn giữ', d['kieu'] == 'lien' and h['nv']['ngay_vao'] == '2025-01-01' and not h['nv']['ngay_nghi'] and [i['ten'][:4] for i in h['viec'] if i['nhom'] == 'nghi'] == ['Khóa'], h['viec'])
    # nghỉ ngắn
    ok('nghỉ lần nữa', hr.post(NG, {'id': nv['tn'], 'ngay': '2026-12-25', 'ly_do': 'Việc nhà'}))
    kt('việc vừa làm xong không phải làm lại', len([i for i in mot(nv['tn'])['viec'] if i['nhom'] == 'nghi']) == 5)
    m.gio('2027-01-05T09:00:00')
    d = ok('nghỉ ngắn rồi quay lại', hr.post(L, {'id': nv['tn'], 'ngay': '2027-01-05'}))
    dn = sql("SELECT * FROM don WHERE nv_id=? AND loai='khong_luong'", nv['tn'])
    kt('khoảng giữa thành nghỉ không lương', d['kieu'] == 'ngan' and [(i['tu'], i['den'], i['trang_thai']) for i in dn] == [('2026-12-26', '2027-01-04', 'duyet')], dn)
    # nghỉ lâu
    ok('nghỉ lần ba', hr.post(NG, {'id': nv['tn'], 'ngay': '2027-01-05', 'ly_do': 'Nghỉ hẳn'}))
    m.gio('2027-04-01T09:00:00')
    loi('nghỉ lâu mà tháng cũ chưa chốt', hr.post(L, {'id': nv['tn'], 'ngay': '2027-04-01'}), 'chưa chốt')
    sql("INSERT INTO chot(thang,luc,du_lieu) VALUES('2026-12','x','{}'),('2027-03','x','{}')")
    loi('ngày đi làm lại rơi vào tháng đã chốt', hr.post(L, {'id': nv['tn'], 'ngay': '2027-03-20'}), 'đã chốt')
    d = ok('nghỉ lâu thành đợt mới', hr.post(L, {'id': nv['tn'], 'ngay': '2027-04-01'}))
    h = mot(nv['tn'])['nv']
    kt('ngày vào làm mới, ghi lại đợt trước', d['kieu'] == 'moi' and h['ngay_vao'] == '2027-04-01' and '01/01/2025 tới 05/01/2027' in h['ghi_chu'], h)
    loi('ngày nghỉ chạm tháng đã chốt', hr.post(NG, {'id': nv['b'], 'ngay': '2027-03-10', 'ly_do': 'x'}), 'đã chốt')

    # Thu thiết bị trước khi xong việc
    ok('Đào nghỉ', hr.post(NG, {'id': dao, 'ngay': '2027-04-01', 'ly_do': 'x'}))
    thu = next(i['id'] for i in mot(dao)['viec'] if i['ten'] == 'Thu hồi thiết bị')
    loi('còn thiết bị chưa trả', hr.post(V + '/xong', {'id': thu}), 'Laptop')
    kq = cung_luc(lambda: hr.post(TS + '/tra', {'id': ts, 'ghi_chu': 'Còn tốt'}), lambda: chu.post(TS + '/tra', {'id': ts}))
    kt('ghi trả hai lần: một lần được', sorted(k[0] for k in kq) == [200, 400], kq)
    ok('trả rồi thì xong được', hr.post(V + '/xong', {'id': thu}))
    kt('việc nhận người của người đã nghỉ không bị đếm', not [i for i in hr.get(A)[1]['nhac']['viec'] if i['nv'] == dao and i['nhom'] == 'vao'])

    # ---------- Phòng ban ----------
    P = A + '/phong'
    loi('phòng còn người không ẩn được', hr.post(P, {'id': ph['Marketing'], 'an': True}), 'còn 1 người')
    ok('ẩn phòng trống', hr.post(P, {'id': ph['IT'], 'an': True}))
    loi('không xếp vào phòng ẩn', hr.post(A + '/luu', {'id': nv['b'], 'phong_id': ph['IT']}), 'đã ẩn')
    loi('phòng trùng tên', hr.post(P, {'ten': 'sale'}), 'Đã có')
    loi('phòng thiếu tên', hr.post(P, {'ten': '  '}), 'tên phòng')
    loi('trưởng phòng đã nghỉ', hr.post(P, {'id': ph['Sale'], 'truong_id': dao}), 'đã nghỉ')
    ok('đặt trưởng phòng', hr.post(P, {'id': ph['Sale'], 'truong_id': nv['a']}))
    ok('đổi tên phòng', hr.post(P, {'id': ph['Sale'], 'ten': 'Kinh doanh'}))
    kt('đổi tên không mất trưởng phòng', next(p for p in hr.get(P)[1]['ds'] if p['id'] == ph['Sale'])['truong_id'] == nv['a'])
    kq = cung_luc(lambda: hr.post(P, {'ten': 'Kế toán'}), lambda: chu.post(P, {'ten': 'kế toán'}))
    kt('hai người thêm cùng phòng: một được', sorted(k[0] for k in kq) == [200, 400], kq)

    # ---------- Tạo từ tài khoản ----------
    T = A + '/tu-tai-khoan'
    for ten, o in (('rỗng', {}), ('không phải danh sách', {'ds': 'x'}), ('phần tử lạ', {'ds': [1]}), ('thiếu phòng', {'ds': [{'tai_khoan_id': 8, 'ngay_vao': '2026-01-01'}]}), ('thiếu ngày', {'ds': [{'tai_khoan_id': 8, 'phong_id': ph['Media']}]}),
                   ('một người đã có hồ sơ thì bỏ cả lượt', {'ds': [{'tai_khoan_id': 8, 'phong_id': ph['Media'], 'ngay_vao': '2026-01-01'}, {'tai_khoan_id': 5, 'phong_id': ph['Media'], 'ngay_vao': '2026-01-01'}]})):
        loi('tạo hàng loạt từ chối ' + ten, hr.post(T, o))
    kt('không tạo dở', [t['id'] for t in hr.get(A)[1]['nhac']['tai_khoan']] == [8])
    ok('chưa có hồ sơ vẫn lưu được email, ngày sinh', la.post('/tt/api/toi/ho-so', {'email': 'la@thu.vn', 'ngay_sinh': '1998-03-04'}))
    ok('tạo từ tài khoản', hr.post(T, {'ds': [{'tai_khoan_id': 8, 'phong_id': ph['Media'], 'ngay_vao': '2026-01-01'}]}))
    kt('email, ngày sinh đã khai ở tài khoản đi theo vào hồ sơ', (la.get(A + '/mot')[1]['nv']['email'], la.get(A + '/mot')[1]['nv']['ngay_sinh']) == ('la@thu.vn', '1998-03-04'))
    ok('có hồ sơ rồi thì tự sửa vào hồ sơ', la.post('/tt/api/toi/ho-so', {'email': 'la2@thu.vn'}))
    kt('một nguồn: hồ sơ và hộp Thông tin của tôi khớp nhau', la.get(A + '/mot')[1]['nv']['email'] == la.get('/tt/api/toi/ho-so')[1]['email'] == 'la2@thu.vn')
    ok('nhân viên tự sửa ngày sinh ở Hồ sơ của tôi', la.post(A + '/toi', {'ngay_sinh': '1998-03-05'}))
    kt('nhân sự thấy ngày sinh mới', la.get('/tt/api/toi/ho-so')[1]['ngay_sinh'] == '1998-03-05' == next(t for t in hr.get('/tt/api/nhan-su')[1]['ds'] if t['id'] == 8)['ngay_sinh'])
    kt('người đó vào được hồ sơ của mình', la.get(A + '/mot')[0] == 200 and not hr.get(A)[1]['nhac']['tai_khoan'])

    # ---------- Tài khoản mới tự có hồ sơ ----------
    def tk(ten, vai='thanh_vien', u=None, **k):
        return (u or chu).post('/tt/api/nhan-su/luu', {'ten': ten, 'ten_dang_nhap': k.pop('dn', _khong(ten)), 'vai_he_thong': vai, 'mat_khau': m.mk, **k})

    def _khong(ten):
        return 'tk' + str(abs(sum(map(ord, ten)) * 7 + len(ten))) + '@thu.vn'

    def ho_so(i):
        c = m.db()
        r = c.execute('SELECT * FROM nhan_vien WHERE tai_khoan_id=?', (i,)).fetchall()
        c.close()
        return [dict(i) for i in r]
    ma, d = tk('Có Thư', u=hr, dn='0987 654 321', email='cothu@thu.vn', ngay_sinh='1997-07-07')
    kt('hồ sơ tự tạo giữ email, ngày sinh, số điện thoại vừa nhập', [(r['email'], r['ngay_sinh'], r['sdt']) for r in ho_so(d['id'])] == [('cothu@thu.vn', '1997-07-07', '0987654321')], (d, ho_so(d['id'])))
    tk('Có Thư', u=hr, id=d['id'], dn='0987654321', email='doi@thu.vn')
    kt('sửa email ở màn Tài khoản thì vào hồ sơ, nơi thư nhắc lấy địa chỉ', ho_so(d['id'])[0]['email'] == 'doi@thu.vn')
    ma, d = tk('Mới Thử', u=hr, gioi='nu')
    r = ho_so(d['id'])
    kt('tên đăng nhập là email thì hồ sơ có luôn email', r[0]['email'] == _khong('Mới Thử'))
    kt('tài khoản mới có hồ sơ, phải chấm công', ma == 200 and len(r) == 1 and r[0]['cham'] == 1 and r[0]['gioi'] == 'nu' and r[0]['ngay_vao'] == r[0]['tao'][:10] and r[0]['ma'] in ' '.join(d['bao']) and not d['loi'], (d, r))
    i = d['id']
    ma, d = tk('Mới Thử', 'chu', id=i)
    kt('lên Chủ hệ thống thì thôi chấm công', ma == 200 and ho_so(i)[0]['cham'] == 0 and 'không phải chấm công' in ' '.join(d['bao']), d)
    hr.post(A + '/luu', {'id': ho_so(i)[0]['id'], 'cham': True})
    ma, d = tk('Mới Thử Hai', 'chu', id=i, dn=_khong('Mới Thử'))
    kt('không đổi vai thì giữ nguyên lựa chọn chấm công', ma == 200 and ho_so(i)[0]['cham'] == 1 and not d['bao'], d)
    hr.post(A + '/luu', {'id': ho_so(i)[0]['id'], 'cham': False})
    tk('Mới Thử', 'thanh_vien', id=i)
    kt('rời vai Chủ thì phải chấm công lại', ho_so(i)[0]['cham'] == 1)
    ma, d = tk('Chủ Thử', 'chu')
    kt('tài khoản Chủ mới: có hồ sơ, không phải chấm công', ma == 200 and [r['cham'] for r in ho_so(d['id'])] == [0], d)
    ok('nhân sự lập hồ sơ trước', hr.post(A + '/luu', {'ten': 'Lập Trước', 'ngay_vao': '2026-01-01'}))
    ma, d = tk('Lập Trước')
    kt('trùng tên hồ sơ chưa nối thì báo, không tạo thêm', ma == 200 and not ho_so(d['id']) and 'cùng tên' in ' '.join(d['bao']), d)
    kt('tạo tài khoản hỏng thì không có hồ sơ thừa', tk('Trùng Tên', dn=_khong('Mới Thử'))[0] == 400 and not hr.get(A + '?tim=trung%20ten')[1]['ds'])

    # 29/2 và phân trang
    ok('sinh 29/2', hr.post(A + '/luu', {'id': nv['b'], 'ngay_sinh': '2000-02-29'}))
    m.gio('2027-02-25T09:00:00')
    kt('năm thường nhắc sinh nhật 29/2 vào 28/2', [i['ngay'] for i in hr.get(A)[1]['nhac']['sinh_nhat'] if i['nv'] == nv['b']] == ['28/02'])
    m.gio('2028-02-25T09:00:00')
    kt('năm nhuận nhắc đúng 29/2', [i['ngay'] for i in hr.get(A)[1]['nhac']['sinh_nhat'] if i['nv'] == nv['b']] == ['29/02'])
    c = m.db()
    c.executemany("INSERT INTO nhan_vien(ma,ten,ngay_vao) VALUES(?,?,'2026-01-01')", [(f'ZZ{i}', f'Đông Người {i:02d}') for i in range(25)])
    c.commit()
    c.close()
    d1, d2 = hr.get(A + '?tim=dong%20nguoi&trang=1')[1], hr.get(A + '?tim=dong%20nguoi&trang=3')[1]
    kt('phân trang', d1['tong'] == 25 and len(d1['ds']) == 10 and len(d2['ds']) == 5 and not {i['id'] for i in d1['ds']} & {i['id'] for i in d2['ds']})
    # ---------- Số để vẽ đầu màn ----------
    d = hr.get(A)[1]
    h, q = d['hinh'], d['hinh']['quan_so']
    kt('các phòng cộng lại đúng bằng số đang làm, không đếm hai lần người kiêm nhiệm', sum(p['so'] for p in h['phong']) == d['dem']['lam'], h)
    kt('quân số: 12 tháng, tháng cuối bằng số đang làm', len(q) == 12 and q[-1]['thang'] == '2028-02' and q[-1]['so'] == d['dem']['lam'], q)
    kt('vào trừ nghỉ bằng mức tăng giảm', q[-1]['so'] - q[0]['so'] == h['vao'] - h['nghi'], h)
    s = hr.get(A + '?tt=sap_het&moi=100')[1]
    kt('ô sắp hết hạn: số bằng danh sách, khớp phần nhắc', s['tong'] == s['dem']['sap_het'] == len({i['nv'] for i in s['nhac']['hop_dong'] + s['nhac']['thu_viec']}) == len(s['ds']), s['dem'])
