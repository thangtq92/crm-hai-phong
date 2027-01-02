"""Hồ sơ dự án Dịch vụ: Master Context có phiên bản và người chốt, ngữ cảnh cho AI, gói đủ để bán, kênh và tài khoản đứng tên ai, mục tiêu nối thành cây, quyền xem và quyền chia."""
from kiem.dich_vu import ng, sua_khai


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la
    A, B, nam = t.id1, t.id2, int(ng(0)[:4])
    from crm import dv_dich as D, dv_mc as MC

    def moi(m, duong, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    def phan(m, k):
        return m.get('dv/mc/mot', id=k)[1]

    # ---------- Master Context ----------
    # Người viết không tự chốt khi còn người khác, nên có thêm một người chốt được và một người phía khách trong danh sách
    t.sql("UPDATE users SET role='cmo' WHERE id=?", B)
    t.sql("INSERT INTO dv_dt(ten,vai,created,updated) VALUES('Chị Mẫu','quyet','2026-01-01','2026-01-01')")
    KH = t.sql("SELECT id FROM dv_dt WHERE ten='Chị Mẫu'")[0][0]
    d = ql.get('dv/mc')[1]
    ok('dự án mới có đủ các phần, tất cả đều trống, không tự điền', len(d['ds']) == len(MC.PHAN) == d['so']['trong'] and not any(r['nd'] for r in d['ds']), d['so'])
    ok('phần bắt buộc còn trống là điểm mù đỏ', any(m['muc'] == 'do' and 'bắt buộc còn trống' in m['chu'] for m in d['mu']), d['mu'])
    ko('không chốt được phần trống', ql.post('dv/mc/chot', id='dn', pb=0, nguon='x'), (400,))
    ko('khóa phần lạ', ql.post('dv/mc', id='la_lung', nd='x'), (404,))
    moi(ql, 'dv/mc', id='dn', nd='Bán máy lọc nước cho nhà hàng', giu_id=A)
    r = phan(ql, 'dn')
    ok('viết xong mới là đề xuất, bản 1', r['tt'] == 1 and r['pb'] == 1 and r['ban'][0]['pb'] == 1, r)
    ko('không có nguồn thì không chốt', ql.post('dv/mc/chot', id='dn', pb=1), (400,))
    ko('người viết không tự chốt một mình', ql.post('dv/mc/chot', id='dn', pb=1, nguon='Buổi họp đầu'), (400,))
    ko('nhân viên không sửa, không chốt được', a.post('dv/mc', id='dn', nd='x'), (403,))
    ko('nhân viên không chốt được', a.post('dv/mc/chot', id='dn', pb=1, nguon='x', chot_dt=KH), (403,))
    ok('chốt khi có nguồn và người phía khách', b.post('dv/mc/chot', id='dn', pb=1, nguon='Buổi họp đầu', chot_dt=KH)[0] == 200)
    r = phan(ql, 'dn')
    ok('ghi đủ ai chốt, ngày chốt, ngày rà lại', r['tt'] == 2 and r['chot_ten'] == 'Chị Mẫu' and r['chot_ngay'] == ng(0) and r['ra_lai'] == ng(MC.RA_LAI) and r['chot_boi'], r)
    ko('người viết không tự rà lại bài mình khi còn người khác chốt được', ql.post('dv/mc/chot', id='dn', pb=r['pb']), (400,))
    ok('khách xác nhận lại thì rà được, nhật ký ghi tên', b.post('dv/mc/chot', id='dn', pb=r['pb'], chot_dt=KH)[0] == 200 and 'Chị Mẫu' in str(phan(ql, 'dn')['lich_su'][0]), phan(ql, 'dn')['lich_su'][:2])
    ko('sửa phần đã chốt phải có lý do', ql.post('dv/mc', id='dn', nd='Bán máy lọc nước cho quán ăn', nguon='Buổi họp đầu', pb=1), (400,))
    ql.post('dv/hs/chia', loai='mc', id='dn', chia=1, pb=phan(ql, 'dn')['pb'])
    ok('chia cho khách bật được', phan(ql, 'dn')['chia'] == 1)
    ok('sửa có lý do thì thành bản 2, về đề xuất', ql.post('dv/mc', id='dn', nd='Bán máy lọc nước cho quán ăn', nguon='Buổi họp đầu', pb=1, giu_id=A, ly_do='Khách đổi hướng')[0] == 200)
    r = phan(ql, 'dn')
    ok('bản cũ đã chốt vẫn còn trong lịch sử', r['tt'] == 1 and r['pb'] == 2 and r['chot_cu'] == 1 and not r['chot_ten'] and [p['pb'] for p in r['ban']] == [2, 1] and r['ban'][0]['ly_do'] == 'Khách đổi hướng', r)
    k = ql.get('dv/mc/khac', id='dn', a=1, b=2)[1]
    ok('so hai bản thấy đúng chữ đổi', [-1, 'nhà hàng'] in k['doan'] and [1, 'quán ăn'] in k['doan'] and ''.join(c for v, c in k['doan'] if v < 1) == k['nd_cu'], k)
    ko('so bản không có', ql.get('dv/mc/khac', id='dn', a=1, b=9), (400,))
    ko('hai người cùng sửa: người sau phải xem bản mới', ql.post('dv/mc', id='dn', nd='Khác nữa', pb=1), (409,))
    ko('chốt bản cũ khi đã có bản mới', ql.post('dv/mc/chot', id='dn', pb=1, nguon='x', chot_dt=KH), (409,))
    ko('mật khẩu không được nằm trong hồ sơ', ql.post('dv/mc', id='tai_khoan', nd='Page chính, mật khẩu: abc12345'), (400,))
    ko('nội dung quá dài thì báo, không cắt', ql.post('dv/mc', id='loi', nd='a' * (MC.DAI + 1)), (400,))
    n = len(phan(ql, 'dn')['ban'])
    ql.post('dv/mc', id='dn', nd='Bán máy lọc nước cho quán ăn', nguon='Buổi họp đầu', pb=2, giu_id=A)
    ok('lưu mà không đổi gì thì không sinh bản mới', len(phan(ql, 'dn')['ban']) == n)
    ok('ghi chú vào phần còn trống được', ql.post('dv/mc/loi', id='phap_ly', nd='Hỏi khách giấy phép')[0] == 200 and phan(ql, 'phap_ly')['tt'] == 0 and any(s['nd'] == 'Hỏi khách giấy phép' for s in phan(ql, 'phap_ly')['lich_su']))

    # ---------- Nạp một lần ----------
    from crm import dv_mc_nap as NAP
    bai = """# Tài liệu mẫu\n\n## 1. Doanh nghiệp là ai\nBản khác của phần đã có\nNguồn: Buổi họp hai\n\n### 9. Giọng nói và thuật ngữ\n**Đội lắp đặt:** có 3 thợ\n#### Máy móc\n* Xe tải\nChưa có ảnh. Nguồn: Bảng A, Bảng B
## 10. Đối thủ và cách khách đang làm tạm\n| Người | Vai trò | Sợ nhất |\n|---|---|---|\n| Chủ quán | Ký | Nước đục |\n| Bếp trưởng | Dùng | |\n\n## Phần khác\nKhông được lẫn vào\n"""
    co, hai, bo, _ = NAP.tach(bai)
    ok('chia đúng phần, đề mục lạ thì dừng, đề mục con giữ lại', set(co) == {'dn', 'giong', 'doi_thu'} and not hai and 'lẫn vào' not in str(co) and 'Máy móc\n- Xe tải' in co['giong'][0] and '**' not in co['giong'][0], co)
    ok('đoạn không thuộc phần nào thì báo, không bỏ lặng lẽ', bo == [{'de': 'Phần khác', 'dai': 18}], bo)
    ok('nguồn ở cuối câu, cuối đoạn đều sang ô Nguồn', co['dn'] == ('Bản khác của phần đã có', 'Buổi họp hai') and co['giong'][1] == 'Bảng A, Bảng B' and co['giong'][0].endswith('Chưa có ảnh.'), co)
    ok('bảng thành chữ, giữ tên cột', co['doi_thu'][0] == '- Người: Chủ quán; Vai trò: Ký; Sợ nhất: Nước đục\n- Người: Bếp trưởng; Vai trò: Dùng', co['doi_thu'])
    ok('đề mục không có dấu #, thiếu số vẫn nhận; tên phần trong gạch đầu dòng thì không', set(NAP.tach('Định vị:\nKhác\n- Bằng chứng\n14) Điều chưa biết\nHỏi giá')[0]) == {'dinh_vi', 'chua_biet'})
    import time
    tu = lambda c: NAP.tach(c)[0]  # noqa: E731
    ok('nhận nhiều kiểu đề mục', all('khach' in tu(f'{d}\nChủ quán') for d in ('3 Khách mục tiêu', '## 3. Khách mục tiêu (B2B)', '**3. Khách mục tiêu (B2B)**', 'Phần 3 – Khách mục tiêu', 'III. Khách mục tiêu', '**Mục 3.** Khách mục tiêu:', 'KHÁCH MỤC TIÊU')))
    c, _, _, nghi = NAP.tach('6. Định vị\nA\n12. Quy trình bán\n1. Gọi\n2. Định vị\n3. Ký')
    ok('dòng nội dung trùng tên phần không cắt ngang, có báo', c['quy_trinh'][0] == '1. Gọi\n2. Định vị\n3. Ký' and nghi == ['2. Định vị'], (c, nghi))
    c, _, _, nghi = NAP.tach('## Quy trình bán\n1. Gọi\n2. Định vị\n3. Ký')
    ok('tài liệu có đề mục # thì chỉ tin đề mục #', list(c) == ['quy_trinh'] and nghi == ['2. Định vị'], (c, nghi))
    ok('dòng Nguồn để trống không kéo nội dung bên dưới đi', tu('Bằng chứng\nNguồn:\nDự án A')['bang_chung'] == ('Dự án A', ''))
    ok('nguồn giữa đoạn, trong gạch đầu dòng thì để nguyên; nguồn xuống dòng thì lấy đủ', tu('Vấn đề của khách\nPhèn. Nguồn: giếng. Mất 3 triệu.\n- Nguồn: nước giếng\nNguồn:\n- Bảng A\n- Bảng B')['van_de'] == ('Phèn. Nguồn: giếng. Mất 3 triệu.\n- Nguồn: nước giếng', 'Bảng A; Bảng B'))
    ok('bảng không có hàng tiêu đề không mất ô nào', tu('Định vị\n| Trụ sở | Hải Phòng |\n| Nhân sự | 20 |')['dinh_vi'][0] == '- Trụ sở: Hải Phòng\n- Nhân sự: 20')
    luc = time.time()
    for c in ('|' + '-' * 140000 + 'x|', '| ' * 70000, '*' * 140000, 'Nguồn: ' * 20000, '# ' * 70000, '.\n' * 70000, 'a. Nguồn: b' * 12000, '( ' * 70000, '#' * 140000, '**a' * 46000, ' ' * 140000 + 'x', '|---|\n' * 23000):
        NAP.tach('Định vị\n' + c)
    ok('chữ cố ý làm chậm không treo máy chủ', time.time() - luc < 8, time.time() - luc)
    ko('dán chữ không có phần nào', ql.post('dv/mc/nap/xem', chu='Xin chào'), (400,))
    ko('một phần hai lần thì hỏi lại', ql.post('dv/mc/nap/xem', chu='Định vị\nA\nĐịnh vị\nB'), (400,))
    ko('dán quá dài', ql.post('dv/mc/nap/xem', chu='a' * (NAP.TOI_DA + 1)), (400,))
    ko('nhân viên không xem trước, không nạp được', a.post('dv/mc/nap/xem', chu=bai), (403,))
    ko('nhân viên không nạp được', a.post('dv/mc/nap', chu=bai, chon={'giong': 0}), (403,))
    d = {r['id']: r for r in ql.post('dv/mc/nap/xem', chu=bai)[1]['ds']}
    ok('xem trước nói rõ phần nào mới, phần nào thay, chưa ghi gì', len(d) == len(MC.PHAN) and (d['dn']['viec'], d['giong']['viec'], d['khach']['viec']) == ('thay', 'moi', 'thieu') and not phan(ql, 'giong')['nd'], d)
    ko('bản đã đổi sau lúc xem thì cả lượt không ghi', ql.post('dv/mc/nap', chu=bai, chon={'giong': 0, 'dn': 1}), (409,))
    ok('một phần lỗi thì phần trước đó cũng không ghi', not phan(ql, 'giong')['nd'] and phan(ql, 'dn')['pb'] == 2)
    ok('nguồn cũ sắp bị bỏ thì nói rõ', any(r['id'] == 'dn' and r['viec'] == 'thay' and 'Buổi họp đầu' in r['vi'] for r in ql.post('dv/mc/nap/xem', chu='Doanh nghiệp là ai\nBản khác')[1]['ds']))
    ko('phần tài liệu không có thì không nạp', ql.post('dv/mc/nap', chu=bai, chon={'khach': 0}), (409,))
    ok('nạp hai phần, bấm hai lần không ghi thêm', [ql.post('dv/mc/nap', chu=bai, chon={'giong': 0, 'doi_thu': 0}, ma_gui='nap-1')[1].get('so') for _ in '12'] == [2, 2])
    r = phan(ql, 'giong')
    ok('nạp xong là đề xuất, bản 1, có nguồn, chưa ai chốt', r['tt'] == 1 and r['pb'] == 1 and r['nguon'] == 'Bảng A, Bảng B' and not r['chot_ten'] and phan(ql, 'dn')['pb'] == 2, r)
    ok('nạp lại đúng tài liệu cũ thì không có gì để ghi', {r['id']: r['viec'] for r in ql.post('dv/mc/nap/xem', chu=bai)[1]['ds']}['giong'] == 'giu')
    b.post('dv/mc/chot', id='giong', pb=1, nguon='Bảng A', chot_dt=KH)
    ok('phần đã chốt thì không đụng', {r['id']: r['viec'] for r in ql.post('dv/mc/nap/xem', chu=bai)[1]['ds']}['giong'] == 'chot' and ql.post('dv/mc/nap', chu=bai, chon={'giong': 1})[0] == 409 and phan(ql, 'giong')['tt'] == 2)
    r = next(r for r in ql.post('dv/mc/nap/xem', chu='Vấn đề của khách\nPage, mật khẩu: abc12345')[1]['ds'] if r['id'] == 'van_de')
    ok('phần có mật khẩu thì báo ngay lúc xem', r['viec'] == 'hong' and 'mật khẩu' in r['vi'], r)

    # ---------- Ngữ cảnh cho AI ----------
    b.post('dv/mc/chot', id='dn', pb=2, nguon='Buổi họp đầu', chot_dt=KH)
    t.sql("UPDATE users SET role='nv' WHERE id=?", B)
    moi(ql, 'dv/mc', id='khach', nd='Chủ quán ăn, gọi 0912 345 678 hoặc mail chu.quan@example.com')
    moi(ql, 'dv/mc', id='tai_khoan', nd='Page chính do doanh nghiệp giữ')
    ql.post('dv/tri', loai='so', ten='Số quán đang dùng', nd='120 quán', nguon='Sổ bán hàng', tt='dung')
    ql.post('dv/tri', loai='so', ten='Số quán hài lòng', nd='98%', tt='cho')
    ql.post('dv/tri', loai='cam', ten='chữa khỏi bệnh', nd='nước sạch hơn')
    s = ql.get('dv/mc/ai')[1]['chu']
    chot, _, sau = s.partition('ĐỀ XUẤT, CHƯA CHỐT')
    ok('phần đã chốt là sự thật, phần đề xuất ghi rõ chưa chốt', 'quán ăn' in chot and 'Chủ quán ăn' in sau and 'CHƯA CHỐT' in sau, s)
    ok('phần trống liệt kê để không tự bịa', 'KHÔNG ĐƯỢC TỰ BỊA' in s and MC.KHOA['loi'][1] in s.split('KHÔNG ĐƯỢC TỰ BỊA')[1])
    ok('không lộ số điện thoại, email', '0912' not in s and 'example.com' not in s and 'đã ẩn' in s, s)
    ok('số chưa có bằng chứng chỉ nêu tên, không nêu giá trị', '120 quán' in s and '98%' not in s and 'Số quán hài lòng' in s)
    ok('kèm câu cấm', 'chữa khỏi bệnh' in s)
    ok('phần tài khoản không tự đưa cho AI, phải chọn đích danh', 'do doanh nghiệp giữ' not in s and 'do doanh nghiệp giữ' in ql.get('dv/mc/ai', phan='tai_khoan')[1]['chu'])
    s = ql.get('dv/mc/ai', phan='dn')[1]['chu']
    ok('chọn phần thì chỉ có phần đó, vẫn kèm câu cấm', 'máy lọc nước' in s and 'Chủ quán ăn' not in s and 'chữa khỏi bệnh' in s)
    ql.post('dv/mc', id='thong_diep', nd='Máy tốt nhất, chữa khỏi bệnh')
    ok('thông điệp chứa câu cấm thì báo đỏ', any(m['muc'] == 'do' and 'chữa khỏi bệnh' in m['chu'] for m in ql.get('dv/mc')[1]['mu']))

    # ---------- Gói ----------
    goi = dict(ten='Gói khởi đầu', cho_ai='Quán nhỏ', van_de='Nước đục', gom='Một máy, lắp đặt', ket_qua='Nước trong', bac='vao', mo_hinh='b2b', tt=1)
    g = moi(ql, 'dv/goi', **goi, ma_gui='g-1')
    ok('bấm hai lần chỉ ra một gói', ql.post('dv/goi', **goi, ma_gui='g-1')[1]['id'] == g and ql.get('dv/goi')[1]['tong'] == 1)
    d = ql.get('dv/goi')[1]
    x = d['ds'][0]
    ok('chấm đủ để bán, nói rõ thiếu gì', x['du'] == 4 and x['can'] == 5 and x['thieu'] == ['bằng chứng'] and 'giá hoặc cách báo giá' in x['nen'] and d['so']['thieu'] == 1 == ql.get('dv/goi', tt='thieu')[1]['tong'], x)
    ok('đang bán mà thiếu là điểm mù đỏ', any(m['muc'] == 'do' and 'bằng chứng' in m['chu'] for m in d['mu']), d['mu'])
    ko('trùng tên gói, khác dấu cũng tính', ql.post('dv/goi', ten='goi khoi dau', tt=0), (400,))
    ko('nhóm khách lạ', ql.post('dv/goi', ten='x', mo_hinh='la', tt=0), (400,))
    ko('link không phải http', ql.post('dv/goi', ten='x', link='javascript:alert(1)', tt=0), (400,))
    x = ql.get('dv/goi/mot', id=g)[1]
    ok('sửa gói đủ bằng chứng', ql.post('dv/goi', **{**goi, 'bang_chung': 'Ảnh lắp đặt'}, id=g, updated=x['updated'])[0] == 200 and ql.get('dv/goi/mot', id=g)[1]['du'] == 5)
    ko('sửa trên bản cũ', ql.post('dv/goi', **goi, id=g, updated='2020-01-01T00:00:00'), (409,))
    ok('gói đang bán vào ngữ cảnh AI, không kèm giá', (ql.post('dv/goi', **{**goi, 'bang_chung': 'Ảnh', 'gia': 'từ 7 triệu'}, id=g)[0], 'Gói khởi đầu' in (s := ql.get('dv/mc/ai')[1]['chu']), '7 triệu' in s) == (200, True, False), s)

    # ---------- Kênh ----------
    ag = ql.post('dv/ag', ten='Đơn vị thử')[1].get('id') if ql.get('dv/ag')[0] == 200 else None
    kc = dict(ten='Page chính', kenh='fb', mo_hinh='b2b', chang='biet', vai_tro='Cho khách biết', do_bang='Tin nhắn', ben='hp', lam_id=A, chu_tk='hp', tt=1, danh_gia='Đang yếu', ag_id=ag)
    k1 = moi(ql, 'dv/kenh', **kc, ma_gui='k-1')
    d = ql.get('dv/kenh')[1]
    x = d['ds'][0]
    ok('tài khoản không đứng tên doanh nghiệp là đỏ', x['tk_sai'] and d['so']['tk'] == 1 == ql.get('dv/kenh', tt='tk')[1]['tong'] and any(m['muc'] == 'do' and 'đứng tên' in m['chu'] for m in d['mu']), d)
    ok('lưới phễu có kênh đúng chặng, điểm mù nêu chặng trống', d['luoi'][0]['chang'] == 'biet' and any('chưa kênh nào lo chặng' in m['chu'] for m in d['mu']), d['mu'])
    ok('chưa đăng bài nào thì đếm 0', x['bai'] == 0 and x['cd'] == 0, x)
    bai = ql.post('dv/bai', ten='Bài kênh', kenh='fb', nd='Chữ', viet_id=A, ngay=ng(0))[1]['id']
    t.sql('UPDATE dv_bai SET tt=5,dang_ngay=? WHERE id=?', ng(-3), bai)
    ql.post('dv/cd', ten='Đợt kênh', muc_tieu='x', kenh=['fb', 'web'], tu=ng(-5), den=ng(5), lam_id=A, tt=1)
    x = ql.get('dv/kenh/mot', id=k1)[1]
    ok('số bài, chiến dịch 30 ngày lấy từ dữ liệu thật', x['bai'] == 1 and x['cd'] == 1 and x['danh_gia'] == 'Đang yếu', x)
    x = a.get('dv/kenh/mot', id=k1)[1]
    ok('nhân viên không thấy đánh giá, số cả dự án, điểm mù', 'danh_gia' not in x and x['bai'] is None and x['cd'] is None and a.get('dv/kenh')[1]['mu'] == [] and 'danh_gia' not in a.get('dv/kenh')[1]['ds'][0], x)
    k2 = moi(ql, 'dv/kenh', ten='Hội chợ', kenh='khac', mo_hinh='b2c', chang='mua', ben='khach', lam_id=A, tt=0)
    x = ql.get('dv/kenh/mot', id=k2)[1]
    ok('kênh khách giữ thì không ghi người nội bộ, kênh khác không đếm được là trống', x['lam_id'] is None and x['bai'] is None, x)
    ko('đơn vị thuê ngoài không có', ql.post('dv/kenh', **{**kc, 'ten': 'K3', 'ag_id': 9999}), (400, 403, 404))
    ko('trạng thái lạ', ql.post('dv/kenh', **{**kc, 'ten': 'K3', 'tt': 9}), (400,))
    ok('quá ngày xét thì nhắc', ql.post('dv/kenh', **{**kc, 'xet': ng(-1), 'dung_khi': 'Không có tin nhắn'}, id=k1)[0] == 200 and any('quá ngày xét' in m['chu'] for m in ql.get('dv/kenh')[1]['mu']))

    # ---------- Mục tiêu ----------
    n1 = moi(ql, 'dv/dich', tam='nam', ky=str(nam), ten='Có 100 quán', tu_so='20', den_so='100', nay_so='20', don_vi='quán', lam_id=A, tt=0, ma_gui='d-1')
    q1, q2 = f'{nam}-Q{(int(ng(0)[5:7]) + 2) // 3}', f'{nam + 1}-Q1'
    ko('mục tiêu quý ngoài năm của mục tiêu lớn', ql.post('dv/dich', tam='quy', ky=q2, ten='Lạc', cha_id=n1, tt=0), (400,))
    ko('kỳ không khớp tầm', ql.post('dv/dich', tam='quy', ky=str(nam), ten='Lạc', tt=0), (400,))
    ko('số đầu bằng số đích', ql.post('dv/dich', tam='nam', ky=str(nam), ten='Lạc', tu_so='5', den_so='5', tt=0), (400,))
    c1 = moi(ql, 'dv/dich', tam='quy', ky=q1, ten='Thêm 20 quán', cha_id=n1, tu_so='0', den_so='20', lam_id=B, tt=0)
    m1 = moi(ql, 'dv/dich', tam='thang', ky=ng(0)[:7], ten='Mồ côi', tt=0)
    d = ql.get('dv/dich')[1]
    x = {r['id']: r for r in d['ds']}
    ok('cây: con nằm dưới cha, biết đã nối hay chưa', d['cay'] and x[c1]['bac'] == 1 and x[c1]['noi'] and x[c1]['cha'] == 'Có 100 quán' and not x[m1]['noi'] and d['tong'] == 2, d)
    ok('mục tiêu ngắn hạn chưa nối thì cảnh báo và lọc được', d['so']['roi'] == 1 == ql.get('dv/dich', tt='roi')[1]['tong'] and any('chưa nối lên' in m['chu'] for m in d['mu']), d['mu'])
    ok('thiếu số thì ghi chưa đo được, không coi là ổn', x[c1]['dat'] is None and x[c1]['chu'] == 'Chưa đo được' and x[n1]['dat'] == 0, x)
    ok('người chịu trách nhiệm tự ghi số', b.post('dv/dich/so', id=c1, nay_so='10', nay_luc=ng(0))[0] == 200 and (x := ql.get('dv/dich/mot', id=c1)[1])['dat'] == 50 and any('10' in s['nd'] for s in x['lich_su']), x)
    ko('người khác không ghi số hộ', a.post('dv/dich/so', id=c1, nay_so='11'), (403,))
    ko('số của ngày mai', b.post('dv/dich/so', id=c1, nay_so='11', nay_luc=ng(1)), (400,))
    ko('số là chữ', b.post('dv/dich/so', id=c1, nay_so='nhiều'), (400,))
    ko('đổi kỳ làm mục tiêu con rơi ra ngoài', ql.post('dv/dich', id=n1, tam='nam', ky=str(nam + 1), ten='Có 100 quán', tt=0), (400,))
    ko('không tự làm cha của mình', ql.post('dv/dich', id=n1, tam='nam', ky=str(nam), ten='Có 100 quán', cha_id=n1, tt=0), (400,))
    y = dict(tam='nam', ky=str(nam), tu_so=0, den_so=100, nay_so=30, nay_luc=f'{nam}-07-01', tt=0)
    ok('nửa năm mới được 30% là chậm, đủ số thì chờ người xác nhận', D.tinh(dict(y), f'{nam}-07-02')['muc'] == 'do' and 'chờ xác nhận' in D.tinh(y | dict(nay_so=100), f'{nam}-07-02')['chu'] and D.tinh(dict(y), f'{nam}-01-15')['chu'] == 'Mới bắt đầu')
    ok('mục tiêu giảm số cũng tính đúng', D.tinh(y | dict(tu_so=50, den_so=10, nay_so=30), f'{nam}-07-02')['dat'] == 50)
    ok('bỏ mục tiêu lớn thì mục tiêu con còn, thành chưa nối', ql.post('dv/dich/bo', id=n1)[0] == 200 and (x := ql.get('dv/dich')[1])['so']['roi'] == 2 and x['tong'] == 2, x)

    # ---------- Chia cho khách ----------
    ok('mọi mục mới đều là nội bộ', not any(r['chia'] for r in ql.get('dv/goi')[1]['ds'] + ql.get('dv/kenh')[1]['ds'] + ql.get('dv/dich')[1]['ds']))
    t.sql("UPDATE users SET role='cmo' WHERE id=?", B)
    ok('CMO sửa, chốt được hồ sơ nhưng không bật chia', b.get('dv/mc')[1]['sua'] and b.get('dv/mc')[1]['chot'] and not b.get('dv/mc')[1]['chia'] and b.post('dv/hs/chia', loai='goi', id=g, chia=1)[0] == 403)
    t.sql('UPDATE dv_goi SET chia=1 WHERE id=?', g)  # dấu chia ghi từ trước: nay máy chủ không nhận bật chia cho gói, xem dv_bo_muc
    ql.post('dv/mc', id='loi', nd='Nước sạch', nguon='Họp')
    ok('CMO chốt bài người khác viết thì không cần tên phía khách', b.post('dv/mc/chot', id='loi', pb=1)[0] == 200 and phan(ql, 'loi')['tt'] == 2)
    ok('người không quản lý phần chia mà đổi chữ thì mục về nội bộ', b.post('dv/goi', **{**goi, 'ket_qua': 'Nước rất trong'}, id=g)[0] == 200 and ql.get('dv/goi/mot', id=g)[1]['chia'] == 0)
    ok('gửi chia sai kiểu không nhầm thành bật', ql.post('dv/hs/chia', loai='goi', id=g, chia='0')[0] == 200 and ql.get('dv/goi/mot', id=g)[1]['chia'] == 0)

    # ---------- Quyền ----------
    GET = ('mc', 'mc/mot', 'mc/khac', 'mc/ai', 'goi', 'goi/mot', 'kenh', 'kenh/mot', 'kenh/chon', 'dich', 'dich/mot', 'dich/chon')
    POST = ('mc', 'mc/nap', 'mc/nap/xem', 'mc/chot', 'mc/loi', 'goi', 'goi/loi', 'goi/bo', 'kenh', 'kenh/loi', 'kenh/bo', 'dich', 'dich/so', 'dich/loi', 'dich/bo', 'hs/chia')
    ok('chưa đăng nhập thì không vào được đường nào', all(la.get('dv/' + p)[0] == 401 for p in GET) and all(la.post('dv/' + p)[0] in (401, 403) for p in POST))
    ok('nhân viên đọc hồ sơ, không ghi được phần nào', all(a.get('dv/' + p)[0] == 200 for p in ('mc', 'mc/ai', 'goi', 'kenh', 'dich')) and all(a.post('dv/' + p, id=1)[0] in (403, 404) for p in POST), [(p, a.post('dv/' + p, id=1)[0]) for p in POST])
    t.sql("UPDATE users SET role='ke_toan' WHERE id=?", B)
    ok('kế toán không vào được hồ sơ', all(b.get('dv/' + p)[0] == 403 for p in GET) and all(b.post('dv/' + p, id=1)[0] == 403 for p in POST), [(p, b.get('dv/' + p)[0]) for p in GET])
    sai = [(p, v) for p in POST for v in ('x', -1, None, [], {}, True, 10 ** 30) if ql.post('dv/' + p, **{k: v for k in ('id', 'ten', 'nd', 'nguon', 'pb', 'giu_id', 'ra_lai', 'loai', 'chia', 'tt', 'mo_hinh', 'bac', 'kenh', 'chang', 'ben', 'dt_id', 'ag_id', 'tam', 'ky', 'cha_id', 'tu_so', 'nay_so', 'nay_luc', 'updated', 'xet', 'chu', 'chon')})[0] >= 500]
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai)
    sai = [(p, v) for p in GET for v in ('x', '-1', '[]', '9' * 30, '') if ql.get('dv/' + p, id=v, a=v, b=v, tt=v, trang=v, moi_trang=v, mo_hinh=v, chang=v, phan=v)[0] >= 500]
    ok('lọc sai kiểu không làm hỏng máy chủ', not sai, sai)
    sai = [ql.post('dv/dich', tam='quy', ky=v, ten='x', tt=0) for v in ('0000', '2026-Q9', '2026-13', '99999', '2026-Q', 'abcd', '0002', '10000-Q1')]
    ok('kỳ viết sai bị chặn', all(r[0] == 400 for r in sai), sai)
    ok('mục tiêu 3 năm lưu và hiện đúng khoảng', (i := moi(ql, 'dv/dich', tam='3nam', ky=str(nam + 2), ten='Ba năm', tt=0)) and ql.get('dv/dich/mot', id=i)[1]['ten_ky'] == f'{nam} đến {nam + 2}')
    moi(ql, 'dv/dich', tam='3nam', ky=str(nam + 1), ten='Đi chậm', tu_so='0', den_so='100', nay_so='1', nay_luc=ng(0), tt=0)
    x = ql.get('dv/dich')[1]['mu']
    ok('mục tiêu chậm so với thời gian là điểm mù đỏ', any(m['muc'] == 'do' and 'chậm so với thời gian' in m['chu'] and 'Đi chậm' in m['chu'] for m in x), x)
    x = {p: [m['muc'] for m in ql.get('dv/' + p)[1]['mu']] for p in ('mc', 'goi', 'kenh', 'dich')}
    ok('điểm mù đỏ luôn đứng trên điểm mù cam ở mọi tab', x['dich'] and all(m == sorted(m, key=lambda c: c != 'do') for m in x.values()), x)

    # ---------- Dữ liệu mẫu ----------
    import sqlite3
    from crm import core, mau_dv_hs as MAU
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.executescript(core.SCHEMA)
    MAU.tao(db, 1, [2, 3])
    dem = lambda: [db.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('dv_mc', 'dv_mc_pb', 'dv_goi', 'dv_kenh', 'dv_dich', 'dv_nk')]  # noqa: E731
    co = dem()
    MAU.tao(db, 1, [2, 3])
    ok('dữ liệu mẫu có đủ bốn phần, chạy lại không nhân đôi', all(co[:5]) and dem() == co, (co, dem()))
    ok('mẫu có chữ (mẫu) và mặc định nội bộ', all('(mẫu)' in r[0] and not r[1] for bang in ('dv_goi', 'dv_kenh', 'dv_dich') for r in db.execute(f'SELECT ten,chia FROM {bang}')))
    db.execute("INSERT INTO dv_goi(ten,created,updated) VALUES('Gói thật','x','x')")
    MAU.xoa(db)
    ok('xóa mẫu sạch, giữ dữ liệu thật', dem() == [0, 0, 1, 0, 0, 0], dem())


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
