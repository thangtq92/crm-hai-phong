"""Bài kiểm mảng 3: đơn từ, phép, ngày lễ. Chạy: python -X utf8 -B trung_tam/kiem/ns_don_tu_kiem.py
Giờ giả bắt đầu thứ Ba 22/12/2026 08:30. Ca mẫu: thứ Hai tới thứ Bảy, 08:30 tới 17:30."""
import datetime as dt
import json
import threading

from ns_chung import May

U = '/tt/api/ns/'
with May(8723) as m:
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    nv = m.nv

    def gui(ai, loai, tu, den='', **k):
        return ai.post(U + 'don/gui', {'loai': loai, 'tu': tu, 'den': den or tu, 'ly_do': 'Việc nhà', **k})

    def duyet(ai, *ids, dong_y=True, **k):
        return ai.post(U + 'don/duyet', {'ids': list(ids), 'dong_y': dong_y, **k})

    def ds(ai, q=''):
        return ai.get(U + 'don?' + q)

    def loi(ten, kq, ma=400, chu_=''):
        m.kt(ten, kq[0] == ma and chu_ in str(kq[1].get('loi', '')), kq)

    def xem(sql, *t):
        k = m.db()
        try:
            return [dict(r) for r in k.execute(sql, t)]
        finally:
            k.close()

    def ghi_kho(sql, *t):
        k = m.db()
        k.execute(sql, t)
        k.commit()
        k.close()

    def phep(ai=a, nam=2026):
        return [p for p in chu.get(U + f'phep?nam={nam}&moi=50')[1]['ds'] if p['nv']['id'] == nv[ai]][0] if isinstance(ai, str) else None

    # ----- Gửi, duyệt đường đúng
    ma, k = a.get(U + 'don/chuan-bi')
    m.kt('chuẩn bị: phép 12, ngày kế là ngày làm', ma == 200 and k['phep']['con'] == 12 and k['ngay_ke'] == '2026-12-23' and k['nay'] == '2026-12-22', k)
    ma, k = a.get(U + 'don/tinh?loai=phep&tu=2026-12-26&den=2026-12-28')
    m.kt('xem trước: bỏ Chủ nhật, phép còn 10', k['so'] == 2 and k['phep'][0]['con'] == 10 and not k['loi'], k)
    ma, k = gui(a, 'phep', '2026-12-26', '2026-12-28', ly_do='')
    d1 = k.get('id')
    m.kt('gửi phép không cần lý do', ma == 200 and k['trang_thai'] == 'cho', k)
    m.kt('màn của tôi đếm đúng số đơn đang chờ', a.get(U + 'don/chuan-bi')[1]['don_cho'] == 1)
    m.kt('đơn chờ đã giữ chỗ phép', phep('a')['con'] == 10 and phep('a')['cho'] == 2)
    m.kt('trưởng phòng có 1 đơn chờ', tn.get(U + 'dem')[1]['don'] == 1)
    m.kt('người gửi không đếm đơn của mình', a.get(U + 'dem')[1]['don'] == 0)
    m.kt('phòng khác không đếm', c.get(U + 'dem')[1]['don'] == 0)
    ma, k = ds(tn, 'xem=duyet')
    m.kt('thẻ duyệt có ngữ cảnh', k['tong'] == 1 and k['ds'][0]['duyet_duoc'] and k['ds'][0]['phep'] == [{'nam': 2026, 'con': 10, 'du': True}] and k['ds'][0]['cung'] == [], k)
    m.kt('danh sách không lộ hồ sơ riêng', not {'sdt', 'dia_chi', 'ngay_sinh'} & set(k['ds'][0]['nv']))
    m.kt('đồng nghiệp cùng phòng thấy ai cũng nghỉ, không thấy loại', b.get(U + 'don/tinh?loai=phep&tu=2026-12-26')[1]['cung'] == [{'ten': 'Người a', 'tu': '2026-12-26', 'den': '2026-12-28', 'buoi': '', 'trang_thai': 'cho'}])
    m.kt('phòng khác không thấy', c.get(U + 'don/tinh?loai=phep&tu=2026-12-26')[1]['cung'] == [])

    # ----- Quyền
    loi('không tự duyệt', duyet(a, d1), 403)
    loi('đồng nghiệp duyệt: không thấy đơn', duyet(b, d1), 404)
    loi('người không hồ sơ duyệt', duyet(la, d1), 404)
    loi('đồng nghiệp rút hộ', b.post(U + 'don/rut', {'id': d1}), 404)
    loi('trưởng phòng không rút hộ', tn.post(U + 'don/rut', {'id': d1, 'ly_do': 'x'}), 403)
    loi('gửi hộ khi không phải nhân sự', gui(tn, 'phep', '2026-12-24', nv_id=nv['a']), 404)
    loi('tính hộ khi không phải nhân sự', a.get(U + f"don/tinh?nv={nv['b']}&loai=phep&tu=2026-12-24"), 404)
    loi('lọc theo người ngoài quyền', ds(a, f"xem=tat-ca&nv={nv['b']}"), 404)
    k = ds(a, 'xem=tat-ca')[1]
    m.kt('nhân viên xem tất cả: rỗng, số để vẽ cũng rỗng', k['ds'] == [] and k['tong'] == 0 and not any(k['dem']['tt'].values()) and not k['dem']['loai'] and not any(i['ds'] for i in k['tuan']), k)
    m.kt('người không hồ sơ: rỗng, không hỏng', ds(la)[1] == {'ds': [], 'tong': 0})
    loi('người không hồ sơ gửi đơn', gui(la, 'phep', '2026-12-24'))
    m.kt('lãnh đạo xem hết', ds(gd, 'xem=tat-ca')[1]['tong'] == 1)
    ma, k = gui(hr, 'phep', '2026-12-24')
    d_hr = k['id']
    m.kt('lãnh đạo không có đơn hr để duyệt', d_hr not in [i['id'] for i in ds(gd, 'xem=duyet')[1]['ds']])
    loi('lãnh đạo không duyệt người ngoài quyền', duyet(gd, d_hr), 403)
    loi('nhân sự không tự duyệt', duyet(hr, d_hr), 403)
    m.kt('nhân sự không thấy đơn mình trong chờ duyệt', d_hr not in [i['id'] for i in ds(hr, 'xem=duyet')[1]['ds']])
    m.kt('chủ duyệt đơn của nhân sự', duyet(chu, d_hr)[0] == 200)
    for ten, ai in (('nhân viên', a), ('trưởng phòng', tn), ('lãnh đạo', gd)):
        for duong in ('le', 'phep'):
            loi(f'{ten} xem {duong}', ai.get(U + duong), 403)
            loi(f'{ten} sửa {duong}', ai.post(U + duong, {'viec': 'dien', 'nam': 2026}), 403)
    m.kt('chưa đăng nhập', type(a)(m.cong).get(U + 'don')[0] == 401)

    # ----- Duyệt
    loi('từ chối thiếu lý do', duyet(tn, d1, dong_y=False))
    kq = []
    ts = [threading.Thread(target=lambda ai=ai: kq.append(duyet(ai, d1))) for ai in (tn, hr, chu, gd)]
    [t.start() for t in ts], [t.join() for t in ts]
    m.kt('bốn người duyệt cùng lúc: một được, ba báo đã xử lý', sorted(i[0] for i in kq) == [200, 409, 409, 409] and all('đã được xử lý' in i[1]['loi'] for i in kq if i[0] == 409), kq)
    m.kt('duyệt xong không còn đơn chờ', a.get(U + 'don/chuan-bi')[1]['don_cho'] == len(xem("SELECT id FROM don WHERE nv_id=? AND trang_thai='cho'", nv['a'])))
    m.kt('duyệt xong phép đã dùng 2', phep('a')['dung'] == 2 and phep('a')['cho'] == 0)
    m.kt('nhật ký một dòng', sum(i['viec'] == 'Duyệt đơn' and 'Người a' in i['chi_tiet'] for i in chu.get('/tt/api/nhat-ky?moi=50')[1]['ds']) == 1)

    # ----- Trùng, ngày nghỉ, giới hạn ngày
    loi('trùng ngày', gui(a, 'khong_luong', '2026-12-28'), chu_='Trùng')
    loi('làm ngoài chồng ngày nghỉ', gui(a, 'ngoai', '2026-12-28'), chu_='Trùng')
    loi('đi muộn vào ngày đã nghỉ', gui(a, 'muon', '2026-12-28'))
    m.kt('sáng', gui(a, 'phep', '2026-12-30', buoi='sang')[0] == 200)
    loi('trùng cùng buổi', gui(a, 'che_do', '2026-12-30', buoi='sang'), chu_='Trùng')
    loi('cả ngày chồng nửa buổi', gui(a, 'phep', '2026-12-30'), chu_='Trùng')
    m.kt('chiều khác buổi', gui(a, 'khong_luong', '2026-12-30', buoi='chieu')[0] == 200)
    loi('nửa buổi nhiều ngày', gui(a, 'phep', '2026-12-31', '2027-01-02', buoi='sang'))
    loi('Chủ nhật', gui(a, 'phep', '2026-12-27'), chu_='ngày nghỉ')
    loi('làm ngoài Chủ nhật', gui(b, 'ngoai', '2026-12-27'), chu_='Làm thêm giờ')
    m.kt('làm thêm Chủ nhật được', gui(b, 'them_gio', '2026-12-27', phut=120)[0] == 200)
    loi('làm thêm trùng ngày', gui(b, 'them_gio', '2026-12-27', phut=60), chu_='Trùng')
    loi('đến trước từ', gui(a, 'phep', '2026-12-29', '2026-12-24'))
    loi('lùi quá 7 ngày', gui(b, 'phep', '2026-12-14'), chu_='7 ngày')
    m.kt('lùi 7 ngày', gui(b, 'khong_luong', '2026-12-15')[0] == 200)
    loi('quá dài', gui(b, 'khong_luong', '2027-01-04', '2027-12-01'))
    loi('quá xa', gui(b, 'phep', '2028-01-04'))
    loi('trước ngày vào làm', gui(hr, 'khong_luong', '2024-12-30', nv_id=nv['b']))
    loi('phép không đủ', gui(b, 'phep', '2026-12-28', '2027-01-20'), chu_='không lương')
    loi('không lương thiếu lý do', gui(b, 'khong_luong', '2026-12-31', ly_do=' '))
    for phut in (14, 241, 'abc', None, -30, 1e400):
        loi(f'làm thêm {phut}', b.post(U + 'don/gui', {'loai': 'them_gio', 'tu': '2026-12-23', 'phut': phut, 'ly_do': 'x'}))
    loi('muộn sớm hơn giờ vào ca', gui(b, 'muon', '2026-12-23', gio_vao='08:00'))
    ma, k = gui(b, 'muon', '2026-12-23', gio_vao='09:15')
    d_muon = k['id']
    m.kt('đi muộn', ma == 200)
    m.kt('về sớm cùng ngày được', gui(b, 'som', '2026-12-23', gio_ra='16:00')[0] == 200)
    # hai lần bấm gửi cùng lúc
    kq = []
    ts = [threading.Thread(target=lambda: kq.append(gui(c, 'phep', '2026-12-29')[0])) for _ in range(4)]
    [t.start() for t in ts], [t.join() for t in ts]
    m.kt('bấm gửi nhiều lần chỉ một đơn', sorted(kq) == [200, 400, 400, 400], kq)

    # ----- Rút
    m.kt('rút đơn chờ', b.post(U + 'don/rut', {'id': d_muon})[0] == 200)
    loi('rút lần hai', b.post(U + 'don/rut', {'id': d_muon}), 409)
    loi('duyệt đơn đã rút', duyet(tn, d_muon), 409)
    m.kt('rút xong gửi lại được', gui(b, 'muon', '2026-12-23')[0] == 200)
    m.kt('rút đơn duyệt chưa tới ngày', a.post(U + 'don/rut', {'id': d1})[0] == 200 and phep('a')['dung'] == 0)
    m.kt('không xóa đơn', xem('SELECT trang_thai FROM don WHERE id=?', d1) == [{'trang_thai': 'huy'}])
    ma, k = gui(a, 'phep', '2026-12-22', buoi='chieu')
    d2 = k['id']
    duyet(tn, d2)
    loi('đã tới ngày thì không tự rút', a.post(U + 'don/rut', {'id': d2}), chu_='Quản trị nhân sự')
    loi('nhân sự hủy thiếu lý do', hr.post(U + 'don/rut', {'id': d2}), chu_='lý do')
    m.kt('nhân sự hủy', hr.post(U + 'don/rut', {'id': d2, 'ly_do': 'Đi làm lại'})[0] == 200)
    r = [i for i in ds(a, 'moi=50')[1]['ds'] if i['id'] == d2][0]
    m.kt('người gửi thấy ai hủy, vì sao', r['trang_thai'] == 'huy' and r['duyet_ten'] == 'Người hr' and r['tra_loi'] == 'Đi làm lại', r)

    # ----- Bổ sung giờ công
    loi('bổ sung ngày mai', gui(a, 'sua_cong', '2026-12-23', gio_vao='08:30', gio_ra='17:30'))
    loi('bổ sung quá 45 ngày', gui(a, 'sua_cong', '2026-11-06', gio_vao='08:30', gio_ra='17:30'), chu_='45')
    loi('bổ sung không giờ', gui(a, 'sua_cong', '2026-12-21'))
    loi('bổ sung thiếu một bên', gui(a, 'sua_cong', '2026-12-21', gio_ra='17:30'), chu_='giờ vào')
    loi('ra trước vào', gui(a, 'sua_cong', '2026-12-21', gio_vao='17:30', gio_ra='08:30'))
    loi('giờ tương lai', gui(a, 'sua_cong', '2026-12-22', gio_vao='08:00', gio_ra='17:30'), chu_='tương lai')
    loi('giờ bậy', gui(a, 'sua_cong', '2026-12-21', gio_vao='25:00', gio_ra='17:30'))
    m.kt('ghi thử không để lại gì', xem('SELECT COUNT(*) n FROM cham')[0]['n'] == 0)
    ma, k = gui(a, 'sua_cong', '2026-12-21', gio_vao='08:25', gio_ra='17:35')
    d3 = k['id']
    m.kt('gửi bổ sung', ma == 200, k)
    loi('trùng bổ sung đang chờ', gui(a, 'sua_cong', '2026-12-21', gio_ra='18:00', gio_vao='08:00'), chu_='Trùng')
    m.kt('chờ thì chưa ghi công', xem('SELECT COUNT(*) n FROM cham')[0]['n'] == 0)
    m.kt('duyệt bổ sung', duyet(tn, d3)[0] == 200)
    ch = xem('SELECT loai,luc,nguon,don_id,ngay FROM cham WHERE nv_id=? AND bo=0 ORDER BY luc', nv['a'])
    m.kt('công có giờ từ đơn', [(i['loai'], i['luc'], i['nguon'], i['don_id']) for i in ch] == [('vao', '2026-12-21T08:25:00', 'don', d3), ('ra', '2026-12-21T17:35:00', 'don', d3)], ch)
    loi('không hủy bổ sung đã duyệt', hr.post(U + 'don/rut', {'id': d3, 'ly_do': 'x'}), chu_='Bảng công')
    m.kt('xem trước thấy giờ đang có', a.get(U + 'don/tinh?loai=sua_cong&tu=2026-12-21')[1]['gio'] == {'vao': '08:25', 'ra': '17:35'})
    ma, k = gui(a, 'sua_cong', '2026-12-21', gio_ra='19:00')
    m.kt('bổ sung thêm một bên khi đã có bên kia', ma == 200 and duyet(tn, k['id'])[0] == 200)
    m.kt('dòng cũ giữ lại', xem("SELECT bo,luc FROM cham WHERE nv_id=? AND loai='ra' ORDER BY id", nv['a']) == [{'bo': 1, 'luc': '2026-12-21T17:35:00'}, {'bo': 0, 'luc': '2026-12-21T19:00:00'}])

    # ----- Chủ tự duyệt, nhân sự gửi hộ
    ma, k = gui(chu, 'phep', '2026-12-24')
    m.kt('đơn của chủ duyệt ngay', k.get('trang_thai') == 'duyet', k)
    m.kt('gửi hộ, chờ duyệt', gui(hr, 'ngoai', '2026-12-24', nv_id=nv['c'])[1].get('trang_thai') == 'cho')
    m.kt('gửi hộ, duyệt luôn, lùi quá 7 ngày', gui(hr, 'che_do', '2026-12-01', nv_id=nv['c'], duyet_luon=True)[1].get('trang_thai') == 'duyet')
    ma, k = gui(hr, 'khong_luong', '2026-12-31', duyet_luon=True)
    m.kt('nhân sự không tự duyệt luôn đơn mình', k.get('trang_thai') == 'cho', k)

    # ----- Duyệt nhiều đơn, kiểm lại phép lúc duyệt
    i1, i2 = gui(b, 'phep', '2027-01-05', '2027-01-09')[1]['id'], gui(b, 'phep', '2027-01-12', '2027-01-16')[1]['id']
    ghi_kho('UPDATE nhan_vien SET phep_nam=6 WHERE id=?', nv['b'])
    ma, k = duyet(tn, i1, i2, i1, 99999)
    m.kt('duyệt nhiều: đơn đủ phép qua, đơn thiếu và đơn lạ báo riêng', ma == 200 and k['xong'] == [i1] and [i['id'] for i in k['loi']] == [i2, 99999] and 'ngày phép' in k['loi'][0]['loi'], k)
    m.kt('từ chối có lý do', duyet(tn, i2, dong_y=False, tra_loi='Hết phép')[0] == 200)
    ghi_kho('UPDATE nhan_vien SET phep_nam=NULL WHERE id=?', nv['b'])
    for ids in ([], None, 'abc', ['x'], [-1], list(range(1, 102)), [None], {'a': 1}):
        loi(f'ids bậy {str(ids)[:12]}', tn.post(U + 'don/duyet', {'ids': ids, 'dong_y': True}))
    loi('dong_y không phải đúng sai', tn.post(U + 'don/duyet', {'ids': [i1], 'dong_y': 'có'}))

    # ----- Vắt qua hai năm
    ghi_kho('UPDATE nhan_vien SET phep_nam=3 WHERE id=?', nv['tn'])
    ma, k = tn.get(U + 'don/tinh?loai=phep&tu=2026-12-30&den=2027-01-04')
    m.kt('phép tách theo năm', [(p['nam'], p['can'], p['con']) for p in k['phep']] == [(2026, 2, 1), (2027, 3, 0)], k)
    loi('năm sau thiếu dù năm nay đủ', gui(tn, 'phep', '2026-12-30', '2027-01-05'), chu_='2027')
    ma, k = gui(tn, 'phep', '2026-12-30', '2027-01-04')
    d_nam = k['id']
    m.kt('gửi vắt năm', ma == 200)

    # ----- Ngày lễ
    ma, k = hr.post(U + 'le', {'viec': 'dien', 'nam': 2027})
    m.kt('điền sẵn 4 ngày', k == {'them': 4, 'khoa': 0}, k)
    m.kt('điền lại không trùng', hr.post(U + 'le', {'viec': 'dien', 'nam': 2027})[1]['them'] == 0)
    m.kt('đơn chạm ngày lễ được tính lại, trả phép', xem('SELECT so_ngay FROM don WHERE id=?', d_nam)[0]['so_ngay'] == 4 and phep('tn', 2027)['cho'] == 2)
    ma, k = hr.get(U + 'le?nam=2027')
    m.kt('nhắc Tết, Giỗ Tổ, Quốc khánh', len(k['ds']) == 4 and len(k['nhac']) == 3 and k['thieu'] == 0, k)
    m.kt('thêm Tết 5 ngày', hr.post(U + 'le', {'viec': 'them', 'ngay': '2027-02-05', 'den': '2027-02-09', 'ten': 'Tết Nguyên đán'})[1]['them'] == 5)
    loi('thêm trùng', hr.post(U + 'le', {'viec': 'them', 'ngay': '2027-02-09', 'ten': 'X'}))
    loi('thêm quá dài', hr.post(U + 'le', {'viec': 'them', 'ngay': '2027-03-01', 'den': '2027-06-01', 'ten': 'X'}))
    loi('thêm thiếu tên', hr.post(U + 'le', {'viec': 'them', 'ngay': '2027-03-01'}))
    loi('việc lạ', hr.post(U + 'le', {'viec': 'xóa', 'ngay': '2027-03-01'}))
    m.kt('bỏ ngày lễ', hr.post(U + 'le', {'viec': 'bo', 'ngay': '2027-02-09'})[0] == 200)
    loi('bỏ lần hai', hr.post(U + 'le', {'viec': 'bo', 'ngay': '2027-02-09'}), 404)
    loi('xin nghỉ ngày lễ', gui(c, 'phep', '2027-01-01'), chu_='ngày nghỉ')

    # ----- Phép
    truoc = phep('c')['con']
    m.kt('cộng phép', hr.post(U + 'phep', {'viec': 'sua', 'nv_id': nv['c'], 'nam': 2026, 'so': '1,5', 'ly_do': 'Thưởng'})[0] == 200 and phep('c')['con'] == truoc + 1.5 and phep('c')['lich_su'][0]['boi'] == 'Người hr')
    loi('trừ quá số còn', hr.post(U + 'phep', {'viec': 'sua', 'nv_id': nv['c'], 'nam': 2026, 'so': -40, 'ly_do': 'x'}))
    loi('cộng thiếu lý do', hr.post(U + 'phep', {'viec': 'sua', 'nv_id': nv['c'], 'nam': 2026, 'so': 1}))
    loi('nhân sự tự cộng phép', hr.post(U + 'phep', {'viec': 'sua', 'nv_id': nv['hr'], 'nam': 2026, 'so': 1, 'ly_do': 'x'}), 403)
    for so in (0, .3, 'nan', 'inf', 'x', None, 99, [1]):
        loi(f'cộng {so}', hr.post(U + 'phep', {'viec': 'sua', 'nv_id': nv['c'], 'nam': 2026, 'so': so, 'ly_do': 'x'}))
    m.kt('phép riêng', hr.post(U + 'phep', {'viec': 'rieng', 'nv_id': nv['c'], 'phep_nam': 14})[0] == 200 and phep('c')['quyen'] == 14)
    m.kt('về mức chung', hr.post(U + 'phep', {'viec': 'rieng', 'nv_id': nv['c'], 'phep_nam': ''})[0] == 200 and phep('c')['quyen'] == 12)
    m.kt('phép chuẩn', hr.post(U + 'phep', {'viec': 'chuan', 'phep_nam': 13, 'tham_nien': 5})[0] == 200 and phep('c')['quyen'] == 13)
    loi('thâm niên bậy', hr.post(U + 'phep', {'viec': 'chuan', 'phep_nam': 13, 'tham_nien': 'x'}))
    m.kt('phân trang phép', len(hr.get(U + 'phep?moi=10&trang=2')[1]['ds']) == 0 and hr.get(U + 'phep')[1]['tong'] == 7)

    # ----- Tháng đã chốt
    m.gio('2027-01-04T09:00:00')
    c1, c2 = gui(c, 'khong_luong', '2026-12-31')[1]['id'], gui(c, 'ngoai', '2026-12-30')[1]['id']
    duyet(gd, c1)
    ghi_kho('INSERT INTO chot VALUES(?,?,?,?)', '2026-12', '2027-01-04T09:00:00', 1, '{}')
    loi('gửi vào tháng chốt', gui(c, 'muon', '2026-12-31'), chu_='đã chốt')
    loi('gửi vắt vào tháng chốt', gui(hr, 'khong_luong', '2026-12-31', '2027-01-06', nv_id=nv['gd']), chu_='đã chốt')
    loi('duyệt đơn tháng chốt', duyet(hr, c2), chu_='đã chốt')
    loi('hủy đơn tháng chốt', hr.post(U + 'don/rut', {'id': c1, 'ly_do': 'x'}), chu_='đã chốt')
    loi('chủ cũng không sửa ngày lễ tháng chốt', chu.post(U + 'le', {'viec': 'them', 'ngay': '2026-12-25', 'ten': 'X'}), chu_='đã chốt')
    m.kt('từ chối đơn tháng chốt vẫn được', duyet(hr, c2, dong_y=False, tra_loi='Đã chốt công')[0] == 200)
    ma, k = hr.get(U + 'le?nam=2027')
    ghi_kho("INSERT INTO chot VALUES('2027-04','x',1,'{}')")
    hr.post(U + 'le', {'viec': 'bo', 'ngay': '2027-05-01'})
    ghi_kho("DELETE FROM ngay_le WHERE ngay='2027-04-30'")
    m.kt('điền sẵn bỏ qua tháng chốt', hr.post(U + 'le', {'viec': 'dien', 'nam': 2027})[1] == {'them': 1, 'khoa': 1})

    # ----- Người đã nghỉ việc, ca liền buổi
    ghi_kho("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2027-01-05' WHERE id=?", nv['c'])
    loi('nghỉ việc rồi không gửi đơn sau ngày nghỉ', gui(c, 'khong_luong', '2027-01-07'))
    ghi_kho('INSERT INTO ca(id,ten,lich) VALUES(9,?,?)', 'Ca liền', json.dumps({str(i): {'vao': '08:00', 'ra': '14:00', 'nghi_tu': '', 'nghi_den': '', 'cong': 1} for i in range(1, 7)}))
    ghi_kho('UPDATE nhan_vien SET ca_id=9 WHERE id=?', nv['a'])
    i = gui(a, 'khong_luong', '2027-01-07', buoi='sang')[1]['id']
    m.kt('ca liền: nửa buổi thành cả ngày', xem('SELECT buoi,so_ngay FROM don WHERE id=?', i) == [{'buoi': '', 'so_ngay': 1}])

    # ----- Lọc, phân trang, dữ liệu bậy
    ma, k = ds(hr, 'xem=tat-ca&moi=10&trang=2')
    ma2, k2 = ds(hr, 'xem=tat-ca&moi=100')
    m.kt('phân trang', k['tong'] == k2['tong'] == len(k2['ds']) and [i['id'] for i in k['ds']] == [i['id'] for i in k2['ds'][10:20]])
    ma, k = ds(hr, 'xem=tat-ca&moi=100&tu=2026-12-24&den=2026-12-24&tt=duyet')
    m.kt('lọc theo ngày và trạng thái', k['tong'] and all(i['tu'] <= '2026-12-24' <= i['den'] and i['trang_thai'] == 'duyet' for i in k['ds']), k)
    for q in ('xem=abc', 'tt=abc', 'loai=x%27', 'tu=2026-13-01', 'xem=tat-ca&nv=abc'):
        m.kt('lọc bậy ' + q, ds(hr, q)[0] == 400)
    m.kt('trang bậy không hỏng', ds(hr, 'trang=-5&moi=9999')[0] == 200 and ds(hr, 'trang=²&moi=x'.replace('²', '%C2%B2'))[0] == 200)
    for than in ({}, {'loai': 'phep'}, {'loai': [], 'tu': {}}, {'loai': 'x', 'tu': '2027-01-06'}, {'loai': 'phep', 'tu': '2027-02-30'}, {'loai': 'phep', 'tu': '2027-01-06', 'buoi': 'toi'}):
        m.kt(f'gửi bậy {than}', b.post(U + 'don/gui', than)[0] == 400)
    for than in ({}, {'id': 'x'}, {'id': []}):
        m.kt(f'rút bậy {than}', b.post(U + 'don/rut', than)[0] == 400)
    loi('rút đơn không có', b.post(U + 'don/rut', {'id': 99999}), 404)
    # ----- Đổi ca sau khi đơn đã duyệt (YC-219)
    don_ = lambda i: xem('SELECT so_ngay,trang_thai FROM don WHERE id=?', i)[0]['so_ngay']  # noqa: E731
    lich = json.loads(xem('SELECT lich FROM ca ORDER BY id LIMIT 1')[0]['lich'])
    nua = {k: o for k, o in lich.items() if k != '6'}  # ca không làm thứ Bảy
    k = m.db()
    cac = {}
    for ten, tt, tu, den in (('duyet', 'duyet', '2027-03-05', '2027-03-08'), ('cho', 'cho', '2027-03-12', '2027-03-15'), ('khoa', 'duyet', '2026-08-07', '2026-08-10')):
        cac[ten] = k.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,so_ngay,ly_do,trang_thai,tao) VALUES(?,'phep',?,?,'',3,'',?,'x')", (nv['a'], tu, den, tt)).lastrowid
    cac['khac'] = k.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,so_ngay,ly_do,trang_thai,tao) VALUES(?,'phep','2027-03-05','2027-03-08','',3,'','duyet','x')", (nv['b'],)).lastrowid
    k.execute("INSERT INTO chot VALUES('2026-08','x',1,'{}')")
    k.commit()
    k.close()
    con_truoc = phep('a', 2027)['con']
    ca_ = lambda **o: chu.post(U + 'cong/cai-dat', {'viec': 'ca', 'muon_cho': 5, **o})  # noqa: E731
    ma, ca5 = ca_(ten='Ca năm ngày', lich=nua, nv=[nv['a']])
    m.kt('chuyển sang ca nghỉ thứ Bảy: đơn đã duyệt, đơn chờ tính lại', ma == 200 and (don_(cac['duyet']), don_(cac['cho'])) == (2, 2), (ma, ca5, don_(cac['duyet']), don_(cac['cho'])))
    m.kt('đơn ở tháng đã chốt công và đơn của người khác giữ nguyên', (don_(cac['khoa']), don_(cac['khac'])) == (3, 3))
    m.kt('số phép còn lại khớp đơn', phep('a', 2027)['con'] == con_truoc + 2, (con_truoc, phep('a', 2027)))
    tin = lambda: [t for t in a.get('/tt/api/tb?moi=50')[1]['ds'] if 'tính lại theo ca mới' in t['tieu']]  # noqa: E731
    m.kt('người có đơn được báo số cũ, số mới, đơn chờ không báo', len(tin()) == 1 and 'từ 3 thành 2' in tin()[0]['nd'], tin())
    ca_(id=ca5['id'], ten='Ca năm ngày', lich=nua)
    m.kt('lưu ca không đổi giờ thì không báo thêm', len(tin()) == 1)
    ca_(id=ca5['id'], ten='Ca năm ngày', lich=lich)
    m.kt('sửa giờ của ca thì người đang làm ca đó cũng được tính lại', don_(cac['duyet']) == 3 and don_(cac['khac']) == 3)
    ca_(id=ca5['id'], ten='Ca năm ngày', lich=nua)
    r = hr.post(U + 'ho-so/luu', {'id': nv['b'], 'ca_id': ca5['id']})
    m.kt('đổi ca trong Hồ sơ cũng tính lại', r[0] == 200 and don_(cac['khac']) == 2, r)
    ghi_kho("DELETE FROM don WHERE id IN(SELECT value FROM json_each(?))", json.dumps(list(cac.values())))
    ghi_kho("DELETE FROM chot WHERE thang='2026-08'")
    # Người kiểm tìm ra 02/01/2027: phép còn lại phải khớp công đã chốt, mở chốt sau khi sửa ca cũng phải tính lại
    chu.post(U + 'ho-so/luu', {'id': nv['b'], 'ca_id': None})
    chu.post(U + 'cong/cai-dat', {'viec': 'ca', 'muon_cho': 5, 'id': ca5['id'], 'ten': 'Ca năm ngày', 'lich': lich})
    goc_ = phep('a', 2026)['dung']
    k = m.db()
    them_ = lambda tu, den, so, buoi='': k.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,so_ngay,ly_do,trang_thai,tao) VALUES(?,'phep',?,?,?,?,'','duyet','x')", (nv['a'], tu, den, buoi, so)).lastrowid  # noqa: E731
    cac = [them_('2026-08-07', '2026-08-10', 3), them_('2026-08-29', '2026-09-05', 7), them_('2026-08-12', '2026-08-12', .5, 'sang'), them_('2026-08-12', '2026-08-12', .5, 'chieu')]
    ngay_ = {i: {'phep': 1} for i in ('2026-08-07', '2026-08-08', '2026-08-10', '2026-08-12', '2026-08-29', '2026-08-31')}
    k.execute("INSERT INTO chot VALUES('2026-08','y',1,?)", (json.dumps({'nv': {str(nv['a']): {'ngay': ngay_}}}),))
    k.commit()
    k.close()
    truoc = phep('a', 2026)['dung'] - goc_
    so_tin = len(tin())
    ca_(id=ca5['id'], ten='Ca năm ngày', lich=nua)
    sau = phep('a', 2026)['dung'] - goc_
    m.kt('sửa ca thì phép của tháng đã chốt giữ nguyên, đơn vắt tháng chỉ đổi phần chưa chốt', (don_(cac[0]), don_(cac[1]), don_(cac[2])) == (3, don_(cac[1]), .5) and sau == 4 + don_(cac[1]) == truoc - 1, (truoc, sau, [don_(i) for i in cac]))
    r = chu.post(U + 'bang/mo-chot', {'thang': '2026-08', 'ly_do': 'Tính theo ca mới'})
    m.kt('mở chốt sau khi sửa ca: đơn tính lại theo ca mới, khớp phép đã dùng', r[0] == 200 and don_(cac[0]) == 2 and phep('a', 2026)['dung'] - goc_ == sum(don_(i) for i in cac), (r, [don_(i) for i in cac]))
    m.kt('nhiều đơn đổi một lần thì một tin', len(tin()) == so_tin + 2 and '2 đơn nghỉ' in tin()[0]['tieu'] and '29/08' in tin()[0]['nd'], tin()[:3])
    ghi_kho("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2027-12-31' WHERE id=?", nv['a'])
    ghi_kho("UPDATE don SET so_ngay=9 WHERE id=?", cac[0])
    ca_(id=ca5['id'], ten='Ca năm ngày', lich=lich)
    m.kt('người đã ghi nghỉ việc mà ngày cuối chưa tới cũng được tính lại', don_(cac[0]) == 3)
    ghi_kho("UPDATE nhan_vien SET nghi_viec=0,ngay_nghi='',ca_id=NULL WHERE id=?", nv['a'])
    ghi_kho("DELETE FROM don WHERE id IN(SELECT value FROM json_each(?))", json.dumps(cac))
    # ----- Số để vẽ: ô trạng thái, loại đơn, ai nghỉ 7 ngày tới
    d = ds(hr, 'xem=tat-ca')[1]
    m.kt('ô trạng thái, loại đơn cộng lại bằng tổng', sum(d['dem']['tt'].values()) == sum(d['dem']['loai'].values()) == d['tong'], d['dem'])
    m.kt('bấm ô nào ra đúng số ô đó', all(ds(hr, f'xem=tat-ca&tt={t}')[1]['tong'] == n for t, n in d['dem']['tt'].items()) and all(ds(hr, f'xem=tat-ca&loai={k}')[1]['tong'] == n for k, n in d['dem']['loai'].items()), d['dem'])
    k = ds(hr, 'xem=tat-ca&tt=duyet&loai=phep')[1]
    m.kt('lọc hai điều kiện vẫn khớp', k['tong'] == k['dem']['tt']['duyet'] == k['dem']['loai'].get('phep', 0), k['dem'])
    hom = '2027-01-04'
    ngay_co = next(i for i in (str(dt.date.fromisoformat(hom) + dt.timedelta(days=n)) for n in range(7)) if dt.date.fromisoformat(i).weekday() < 5 and not xem('SELECT 1 FROM ngay_le WHERE ngay=?', i))
    ghi_kho("INSERT INTO don(nv_id,loai,tu,den,buoi,so_ngay,ly_do,trang_thai,tao) VALUES(?,'khong_luong',?,?,'',1,'Việc nhà','cho',?)", nv['b'], ngay_co, ngay_co, hom)
    t = ds(hr, 'xem=tat-ca')[1]['tuan']
    m.kt('ai nghỉ: đủ 7 ngày từ hôm nay, có người vừa xin', [i['ngay'] for i in t][0] == hom and len(t) == 7 and any(x['nv']['id'] == nv['b'] for i in t if i['ngay'] == ngay_co for x in i['ds']), t)
    m.kt('ai nghỉ: không lộ lý do, không trả cho danh sách của mình', 'Việc nhà' not in json.dumps(t, ensure_ascii=False) and 'tuan' not in ds(b, 'xem=toi')[1] and 'dem' not in ds(b, 'xem=toi')[1])
    ma, k = ds(c, 'xem=tat-ca')
    m.kt('ai nghỉ: người thường không thấy người khác', ma != 200 or all(x['nv']['id'] == nv['c'] for i in k['tuan'] for x in i['ds']), k)
